# ADR-0055：ADR-0025「**+ 告警**」的**通知通道**（**accepted** · 通道 = 站内信）

> ⚠️ **2026-12-17 更新**：本文 2026-12-16 初版是「**候选 · 待裁**」⇒ ⇒ ⇒
> **候选分析（§背景 / §现状 / §候选通道 / §影响面）原样保留**（那是决策依据）
> ⇒ ⇒ ⇒ **裁决追加在文末「裁决（2026-12-17）」**（ADR-0002：记历史，不重写正文）。

- Status: **accepted**（通道 = **站内信**（现有通道）· 2026-12-17 · 裁决实施批 J · `TODO-305`）
- Date: 2026-12-16（候选）· **2026-12-17（裁决）**
- Deciders: **用户**（2026-12-17：先答「**看板**」⇒ ⇒ ⇒ 随后在三个**可落地形态**
  （Grafana 看板 / 应用内告警看板 / 站内信）中裁定为「**站内信（现有通道）**」）
  · 收件人 / 粒度 / 频次 / kind 由**裁决实施批 J** 代裁（用户授权）
- Consulted: `pcs-backend/app/services/cia_engine.py`（`_record_scan_outcome` 的 WARNING 日志）·
  `pcs-backend/app/services/notifications/`（`channel.py` / `in_app.py` / `notify.py`）·
  `pcs-backend/app/services/notification_recipients.py`（`resolve_role_recipients`）·
  `pcs-backend/app/core/enums.py::NotificationKind`（4 值 · 裁决过的边界）·
  ADR-0025（设备联动最终一致性窗口 ≤ 5 分钟）
- Informed: 运维（设备数据需重算的处置人）· 项目设计师
- Supersedes: —
- Superseded by: —
- Related: ADR-0049（通知与待办数据模型）· ADR-0025 · `TODOS.md` TODO-305

---

## 背景

ADR-0025 承诺「CIA 扫描**连续失败 3 次** ⇒ 设备 `actual_data_status=NEED_RECALC`
⇒ **+ 告警**」⇒ ⇒ ⇒ 但实现里**告警只落了 `logger.warning`**
⇒ ⇒ ⇒ **运维在 UI 上看不到任何东西** ⇒ ⇒ ⇒ 设备数据悄悄停在旧值上
⇒ ⇒ ⇒ 这就是 `TODO-305`。

⚠️ 本 ADR **只列候选与影响面** ⇒ ⇒ ⇒ **不做决策** ⇒ ⇒ ⇒ 通道选型、
收件人定义、频次与去重口径都是**产品裁决** ⇒ ⇒ ⇒ **不代裁**。

---

## 现状（已具备的基础设施）

| 已有件 | 位置 | 备注 |
|---|---|---|
| 通知表 | `app/models/notification.py::Notification` | ADR-0049 建的 |
| 站内信通道 | `app/services/notifications/in_app.py::InAppChannel` | **已实现** |
| 通道协议 | `app/services/notifications/channel.py::NotificationChannel` | `deliver()` → `DeliveryResult` |
| 发信 helper | `app/services/notifications/notify.py::notify` / `notify_role` | `notify` **只写行不推送** ⇒ 推送须在**提交之后** |
| 收件人解析 | `app/services/notification_recipients.py::resolve_role_recipients` | 按**全局角色 + 项目授权** ⇒ `project_id` **必填** |
| kind 词表 | `app/core/enums.py::NotificationKind` | **4 值**（签署类）⇒ 新增触发源**必须**先回 ADR-0049 补记 |

⇒ ⇒ ⇒ **站内信这条路基本是现成的** ⇒ ⇒ ⇒ 真正的成本不在「通道」，
在**「谁该收」**与**「别刷屏」**。

---

## 候选通道

| # | 通道 | 收件人怎么定 | 实现成本 | 代价 |
|---|---|---|---|---|
| **A** | **站内信**（复用 `InAppChannel`） | `notify_role(role=…, project_id=设备所属项目)` ⇒ 项目内持角色的用户 | **最低**（通道已存在 ⇒ 只差「什么时候发」） | 需要用户**主动看**站内信 ⇒ 漏看风险 |
| **B** | **邮件** | 需要**邮箱**来源 ⇒ ⚠️ 本仓 `users` 表**当前没有邮箱列** ⇒ 要么加列（迁移）要么从 LDAP 属性取 | 中（加列 / 接 SMTP / 模板） | 外部依赖（邮件服务器）⇒ 投递失败要有降级 |
| **C** | **看板 / IM 推送**（企业微信 / 钉钉等） | 需**外部系统凭据** + 收件人映射 | 高（凭据运维 + 出网 + 失败重试） | 单人开发 ⇒ 运维成本与收益不成比例（**本仓无 CI** ⇒ 同族取舍） |

---

## 影响面（不论选哪条都要面对）

1. **触发点**：`cia_engine.py::_record_scan_outcome` 达阈值（`SCAN_FAILURE_THRESHOLD`）
   ⇒ ⇒ ⇒ 告警**只在「跨过阈值那一轮」**发 ⇒ ⇒ ⇒ 否则每轮扫描都发 ⇒ **刷屏**。
2. **事务边界**：`notify()` 只写行 ⇒ ⇒ ⇒ 推送必须在 `session.commit()` **之后**
   ⇒ ⇒ ⇒ 否则 commit 失败 ⇒ **phantom notification**（看得见点不着）。
3. **去重**：同一台设备连续失败 ⇒ 只会跨阈值一次 ⇒ ⇒ ⇒ 但**多台设备**同时失败
   ⇒ ⇒ ⇒ 要不要**合并成一条**（列出 N 台）？⇒ **口径待裁**。
4. **kind 词表**：`NotificationKind` 现 4 值 ⇒ ⇒ ⇒ 新增触发源 ⇒ **回 ADR-0049 补记**
   （那张表是**裁决过的边界** ⇒ 「顺手再加一个」会让通知流退化成杂烩）。
5. **失败降级**：通知写不进去 ⇒ **不能**让 CIA 扫描轮炸掉 ⇒ ⇒ ⇒ 要 catch + 记日志。

---

## 未决问题（**必须由人裁**）

1. **通道**：A（站内信） / B（邮件） / C（看板）？
2. **收件人**：设备所属项目的哪类人？`DESIGNER`？`SYSTEM_ADMIN`？还是「设备所属
   记录的签署人」？⇒ ⚠️ `resolve_role_recipients` **要求 `project_id`** ⇒
   设备行**有没有**项目维度要先确认。
3. **粒度**：每台设备一条，还是一次扫描一条汇总？
4. **频次**：跨阈值一次就够，还是每次失败都提醒？
5. **kind 值**：新增什么 `NotificationKind` 成员（须回 ADR-0049 补记）？

---

## 结论（2026-12-16 初版 · 已被下节取代）

⇒ ⇒ ⇒ **本文不裁** ⇒ ⇒ ⇒ 裁完之前，ADR-0025 的「告警」**仍是日志级**
⇒ ⇒ ⇒ `TODO-305` **保持开着**（本 ADR 只是把候选与代价摆出来）。

---

## 裁决（2026-12-17 · 裁决实施批 J）

**通道 = 候选 A「站内信」（复用 `InAppChannel`）** ⇒ ⇒ ⇒ **不新增通道实现、
不新增表、不改 openapi 契约**（`notifications.kind` 是 `String(40)`）。

| # | 未决问题 | 裁决 | 依据 |
|---|---|---|---|
| 1 | 通道 | **A 站内信**（`InAppChannel`） | 用户裁定；通道已存在 ⇒ 成本最低 ⇒ 复用既有 `notify_role` 语义 |
| 2 | 收件人 | **项目内全局角色 `DESIGNER`** | `resolve_role_recipients(role, project_id=…)` 只认**全局角色** + 项目授权 ⇒ 设备行的项目维度**有**（`equipment_list` 继承 `RecordMixin.project_id`）⇒ 收件人 = 该项目里能改设备数据的角色 |
| 3 | 粒度 | **每台设备一条** | 触发点本身在设备粒度（`_record_scan_outcome(eq=…)`）⇒ 合并成一条要另造汇总口径 |
| 4 | 频次 | **只在「状态首次进入 `NEED_RECALC`」那一次** | 代码里已有 `already` 判定（未跨过阈值 ⇒ 不发）⇒ ⇒ ⇒ 天然去重 ⇒ ⇒ ⇒ **不刷屏** |
| 5 | kind | 新增 **`EQUIPMENT_NEED_RECALC`** | ⇒ ⇒ ⇒ **已回 ADR-0049 补记**（该词表是**裁决过的边界** ⇒ 「顺手再加一个」会让通知流退化成杂烩） |

### 落地口径（实现时必须遵守）

1. **推送必须在 commit 之后** ⇒ ⇒ ⇒ `notify_role` 只 **flush** ⇒ ⇒ ⇒
   worker 侧 `await session.commit()` 之后才 `publish(...)` ⇒ ⇒ ⇒ 否则
   commit 失败 ⇒ **phantom notification**（看得见、点不着）。
2. **通知写失败不得炸掉扫描轮** ⇒ ⇒ ⇒ catch + `logger` ⇒ ⇒ ⇒ 设备状态与
   审计行照常落库。
3. **通知行与审计行同一次提交** ⇒ ⇒ ⇒ 一个事务 ⇒ ⇒ ⇒ 不会出现
   「状态变了但没人被告知」的窗口。
4. **`logger.warning` 保留** ⇒ ⇒ ⇒ 日志仍是排障线索（看板/站内信都不是日志的替代）。

### 未随之解决（**仍待人裁** · 已登记进 `TODOS.md`）

- **只通知 `DESIGNER`** ⇒ 若该项目的 `SYSTEM_ADMIN` 才在管设备 ⇒ 他收不到。
- **只在首次提醒** ⇒ 设备长期不重算 ⇒ 只提醒一次 ⇒ 是否需要周期重提醒**待裁**。
- **API 触发的扫描路径**（`change_impact`）**不走** `_record_scan_outcome`
  ⇒ ⇒ ⇒ 那条路径**不产生**该通知 ⇒ 是否补**待裁**。
