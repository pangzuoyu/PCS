---
status: accepted
date: 2026-09-01
---

# 设备联动最终一致性窗口 ≤ 5 分钟（CIA 异步传播）

ADR-0005 已规定"来源记录 STALE / CHANGE_PENDING / CHANGED 时设备记录联动进入相同状态"。P1 实施审阅（2026-09-01）发现设备联动归属模糊：若由状态机 Sprint 2 同步执行，则 CIA 扫描（Sprint 3 异步）失去意义；若由 CIA 异步执行，则状态机已 CHECKED 时设备记录仍可能 STALE 存在中间窗口。

决定：**设备联动走 CIA 异步链路，窗口期容忍 ≤ 5 分钟**。具体：

- 来源记录状态变化（如 CHECKED → STALE）触发 CIA 扫描任务（cron 1 分钟扫 `data_lineage.timestamp >= now()-7d` 增量 + 5 分钟兜底扫全量），由 `cia_engine.py` 完成设备记录状态联动。
- 期间存在最终一致性窗口：来源已 STALE / CHANGE_PENDING / CHANGED 但设备记录仍为 CHECKED，**最长 5 分钟**（cron 兜底周期）。
- 设备一览表（EQUIP_LIST）发布时（P1.2 交付物）必须等待 CIA 扫描完成或显式声明接受窗口期。
- **CIA 扫描失败 3 次后**：`equipment_list.actual_data_status` 置为 `NEED_RECALC`（P0 DICT 已定义枚举值，零 Schema 变更）+ `audit_logs.action=CIA_NOTIFIED` + `remarks="SCAN_FAILED"` + 告警。扫描恢复后设备记录按正常状态机路径自然回到 STALE / CHECKED，**不引入新持久状态列**。

此为可接受的最终一致性（vs 强一致）：强一致需在状态机 transition 内同步触发设备联动，导致 transition 跨表事务膨胀、CIA 失去意义。

## Consequences

- 设备联动延迟由 ADR-0005 的"自动同步"修订为"≤ 5 分钟最终一致"。
- `change_impact.py` 提供 `/change-impact/{record_type}/{record_id}/confirm-recalc` 高层动作，内部调用 `StateMachineService.transition`，状态机不暴露 CONFIRM_RECALC 复合动作。
- **零 Schema 变更**：`equipment_list.actual_data_status` 复用 P0 已有 `NEED_RECALC` 枚举值表达"需要重新计算/同步"。
- 前端需展示"设备同步中"标记（Sprint 3 UI；P1.2 通知面板）。
- `audit_logs` 增加 `CIA_NOTIFIED` action 记录每次扫描完成（Issue 6 锁定）。
- 设备一览表发布的 SPEC-P1 V1.3 §3.2.5 需声明窗口期。
- 与 ADR-0005 § 联动状态同步（"自动同步"修订为"≤5分钟最终一致"）；与 ADR-0010 / ADR-0024 无冲突。

## 修订记录

> ⚠️ **ADR 记录历史，不重写历史**（ADR-0002 约定）⇒ ⇒ ⇒ 上面正文**一字不改**
> ⇒ ⇒ ⇒ 下面只记「正文与实现不一致」的三处 ⇒ ⇒ ⇒ **实现口径为准**。

### 2026-12-16 · 三处措辞漂移（`TODO-302` + `TODO-303` + `TODO-310`）

本 ADR 写于 2026-09-01（实施计划尚未落地）⇒ ⇒ ⇒ 落地时有三处与实现对不上
⇒ ⇒ ⇒ **不是实现错，是 ADR 写错了** ⇒ ⇒ ⇒ 订正如下（**三处都不改 schema**）。

#### ① 「`audit_logs` 增加 `CIA_NOTIFIED` action 记录**每次扫描完成**」⇒ 实际只记**失败**与**复位**

**正文原文**：`:25`「`audit_logs` 增加 `CIA_NOTIFIED` action 记录每次扫描完成（Issue 6 锁定）」。

**实现**（`pcs-backend/app/services/cia_engine.py::_record_scan_outcome`）：

- **失败**（扫描连续失败 ⇒ `actual_data_status=NEED_RECALC`）⇒ 写一行
  `detail_json = {…基础键…, "reason": "SCAN_FAILED", "scan_attempts": streak}`；
- **有未复位失败时的成功**（⇒ 设备记录已按状态机路径复位回 STALE / CHECKED）⇒ 写一行
  `detail_json = {…基础键…, "reason": "PROPAGATED"}`；
- **稳态（无失败）** ⇒ **零审计行**。

**为什么要这样**：5 分钟一档 × N 台设备 ⇒ 「每次扫描完成」= 每轮每台一行
⇒ ⇒ ⇒ 审计表**暴涨**（且绝大多数行**零信息量**——没失败）⇒ ⇒ ⇒ 改记**失败**与
**失败后的复位** ⇒ ⇒ ⇒ 审计表只留**有信息量**的行。

**订正后**：**「记录扫描失败与失败后的复位」**（不是「每次扫描完成」）。

#### ② 「`remarks="SCAN_FAILED"`」⇒ `audit_logs` **没有 `remarks` 列** ⇒ 落在 `detail_json.reason`

**正文原文**：`:15`「…+ `audit_logs.action=CIA_NOTIFIED` + `remarks="SCAN_FAILED"` + 告警。」

**实现**：`audit_logs` 的列是 `audit_id` / `user_id` / `action` / `resource_type` /
`resource_id` / `ip` / `user_agent` / `request_id` / `detail_json` / `occurred_at`
⇒ ⇒ ⇒ **没有 `remarks`** ⇒ ⇒ ⇒ 实现落 **`detail_json.reason = "SCAN_FAILED"`**
（另带 `seq`（本轮第几次失败）与 `scan_attempts`（连续失败数）两个新增键）
⇒ ⇒ ⇒ **语义等价**（ADR 当年只是把载荷写在了不存在的列名上）。

**订正后**：**`detail_json.reason="SCAN_FAILED"`**（附 `seq` / `scan_attempts`）。

#### ③ SPEC 引用漂移 + 「声明窗口期上限 300 秒」缺字面出处

**正文原文**：`:26`「设备一览表发布的 **SPEC-P1 V1.3 §3.2.5** 需声明窗口期。」

**实测**（2026-12-15 · 裁决实施批 D 逐条核对）：P1 当前版本是 **V1.2** ·
P1 `:309` = 「**3.2.5 工作区管理**」· 「设备一览」在 P1 里 **0 命中**
⇒ ⇒ ⇒ **正文引的那个章节在仓内不存在**。

**实际对应**：

| 内容 | 真实位置 |
|---|---|
| 设备一览表（XLSX）发布 | SPEC **P8 `:157`** |
| 交付物签署发布 | SPEC **P7 `:189`** / **P8 `:165`** |

⚠️ **另有一处措辞漂移**（评审 H-4 · 2026-12-15）：正文 `:13` 的「**最长 5 分钟
（cron 兜底周期）**」说的是 **CIA 传播窗口的容忍度** ⇒ ⇒ ⇒ 而实施计划 D3 把同一个
「≤5 分钟」当成了「**声明窗口期的长度上限**」⇒ ⇒ ⇒ 实现里
`MAX_WINDOW_SECONDS = 300` 的**依据在 ADR 里没有字面出处** ⇒ ⇒ ⇒ 本次一并补上。

**订正后**：**「设备一览表发布（P8 `:157` 设备一览表 XLSX / P7 `:189`、P8 `:165`
交付物签署发布）需声明窗口期；声明值上限 **300 秒**（= 5 分钟）—— 该上限是
**声明值**的约束，**不**约束实际窗口年龄（实际窗口年龄的闸口径见
`docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md` 与 `TODO-311`）」。**