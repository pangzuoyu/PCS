# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **96** 轮 · **批 S2d**
> = **TODO-128 的 record-scoped 第四部分**：`util` 族 **3** + `heat` 族 **2** +
> `checklist` 族 **1** + `supplier` 族 **6**）
> ⇒ 台账还开 **57** 条 · 已关闭 **190** 条 · ⚠️ **批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 + 批 S2c 两个 + 批 S2d 两个 commit 未 push**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 96 轮 · 批 S2d · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2d-1 · 覆盖 12 个端点** | `util` 族 **3**（`/util/summary` · `/util/energy-consumption` · `/util/water-balance`）· `heat` 族 **2**（`GET /heat/{heat_id}` · `POST /heat/{heat_id}/weight-estimate`）· `checklist` 族 **1**（`PUT /checklist/items/{checklist_id}`）· `supplier` 族 **6**（`actual-data` 读/写 · `deviation-report` · `deviation-report/export` · `actual-data/confirm` · `actual-data/check`）⇒ ⇒ ⇒ **3 组新 ORM 种子**（`HeatResult` / `ProjectInputChecklist` / `EquipmentList`）|
| **S2d-2 · 守卫端点不变** | 本批**无工具改动** ⇒ 守卫端点仍 **186**（`role_only` 132 · `none` 11）⇒ ⇒ ⇒ S2 已覆盖 **42 → 54** · S2 剩余台账 **38 → 26** ⇒ ⇒ ⇒ **186 = 106 + 26 + 54**（无一遗漏）|
| **S2d-3 · 三个新坑** | ① 记录 id 在 **query** 里且**可选**（`util` 族）⇒ ⇒ ⇒ 不传就走「最新一条」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**行上 ⇒ ⇒ ⇒ 新增 `query_from_pk` ② 「零写入」的断法按 **HTTP 方法**枚举 ⇒ ⇒ ⇒ **漏了 `PUT`** ⇒ ⇒ ⇒ checklist / equipment 的 PUT 写痕没人管 ⇒ ⇒ ⇒ 补 `"PUT"` ③ 同族端点的**角色闸**不同（supplier 的 `check` 要 REVIEWER+）⇒ ⇒ ⇒ 403 会**盖住** 404 ⇒ ⇒ ⇒ 靠**运行时角色探测**换人|
| **变异自证 7 处** | M1「删一条 spec」⇒ 覆盖 + 台账棘轮 **2 红** · M2「给无权者授权」⇒ 负向 **54 红** · M3「撤授权」⇒ 正向 **54 红** · M4「heat 族守卫码改 `HTTP_404`」⇒ **2 红** · M5「`query_from_pk` 换随机 UUID」⇒ **3 红** · M6「让 checklist PUT 真写进去」⇒ 「零写入」快照 **1 红** · M7「拿掉 REVIEWER/APPROVER」⇒ **2 红** ⇒ ⇒ ⇒ 还原后 **293 passed / 40 skipped**|
| **QA（5 车道 + 8 闸门 + 前端）** | 见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-09-batch-s2d.md` |
| **文档** | CHANGELOG 批 S2d 条目（**无对外行为变化** · 无契约变更）· 解法文档 `docs/solutions/testing-issues/optional-query-record-id-and-put-zero-write-gap.md` · 台账 **TODO-128 补 S2d 段**（**仍开着**）· cerebrum §C 补 3 条 ⇒ ⇒ ⇒ **无新增 buglog 条目**（生产端点侧本批**没发现缺陷**）|
| **提交（⚠️ 未 push）** | `test(backend)` + `docs(wolf)` 两个 commit |

**更早**：第 95 轮批 S2c = **TODO-128 的 record-scoped 第三部分**（`records/piping` 6 + `change-impact` 3）· 第 94 轮批 S2b = 第二部分（`records/{module}` 14 + 审计工具跨模块盲区 · bug-2328）· 第 93 轮批 S2 = 第一部分（19）· 第 92 轮批 S1（S1 一半 + 工具盲区）· 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 轮批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 S2（第五部分）—— 剩 26 个 record-scoped 端点**（TODO-128 未闭）⇒ **按模块分批**：
   `deliverables` 8 · `cost-est` 4 · `imports` 3 · `report` 3 · `flash` 3 ·
   `workspaces` 2 · `sep-equip` 1 · `workflow-progress` 1 · `equipment-list` 1。
   ⚠️ 已知要处理的坑：`PATCH /workspaces/{id}/archive` **要求 SYSTEM_ADMIN** ⇒ ⇒ ⇒ **bypass** 项目守卫 ⇒ ⇒ ⇒ 须进**显式豁免清单**（带理由）· `deliverables` 的 `matrix_id` **NOT NULL + FK** ⇒ ⇒ ⇒ 须先造 `SignatureMatrix` · `cost-est` / `equipment-list` / `flash` 都要**别的记录**做种子（`EquipmentList` / `Stream`）。
2. ⏭ **TODO-129 的后半**：「逐个判 `role_only` / `none` 是不是真缺口」**没做完** ⇒ 守卫端点现在 **186** 个 ⇒ 余 **143**（`role_only` **132** + `none` **11**）待判（守卫可能在 service 层 ⇒ **候选缺口 ≠ 真缺口**）。
3. ⏭ **TODO-272**（`POST /cv/calculate` 对缺省 `SG`/`dP_bar` 抛 TypeError ⇒ **500** —— 非守卫缺陷）· **TODO-273**（审计工具**看不见跨模块 service 层守卫** ⇒ `report-builder` 4 个端点被误判 ⇒ 靠显式差集清单兜住；⚠️ 批 S2b 修的是 **api 层**跨模块，**service 层**盲区仍在）。
4. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
5. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⏭ **push 需另行授权**（批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 + 批 S2c 两个 + 批 S2d 两个 = **17 个 commit** 待 push · `origin/main` = `d38ddf57`）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q + R + S1 + S2 + S2b + S2c + S2d 的 commit 全部未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出文件 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈17 分钟）必须带这个参数。⚠️ **别用 `ps` 判后台任务死活** ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ 计数恒 0 ⇒ **假「没跑」** ⇒ ⇒ ⇒ 判据用**车道脚本自己的锁**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 2 条假红 ⇒ 隔离复跑 14 passed）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。
- ⚠️ `.env` 口令不要写命令行（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**（批 S1 M2 · 批 S2 M5 · 批 S2b M3/M4 · 批 S2c M2/M3 · 批 S2d M2/M3/M6 都是这个口径）。
- ⚠️ **「整条断言有牙」≠「每一层都在承重」** ⇒ ⇒ ⇒ 批 S2c / S2d 补了**逐层**变异 ⇒ ⇒ ⇒ 红在**上一层**时别当成「这一层有牙」（批 S2d M6 第一次就红在「码」层 ⇒ 要把 404 断言**和**码断言**一起**跳过）。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ 修盲区时要问「有没有**反向用例**钉住它」。
- ⚠️ **「台账/上一批报告里的规模」不可信 ⇒ 动手前先量**。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到 ⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
