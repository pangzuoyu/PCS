# PCS-NOTE — `record_type` 词表「键 == 类名」归一的 **SPEC 修订登记**（2026-12-12 · 清理计划 §1.3）

> **日期**: 2026-12-12（清理计划批 1 · §1.3）
> **触发**: `TODOS.md` TODO-046 / TODO-055 / TODO-062（三条合并闭）·
> `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` §1.3
> **代码载体**: `pcs-backend/app/services/calc_lineage.py::RECORD_TYPE_REGISTRY` ·
> `pcs-backend/app/services/cia_engine.py::REGISTRY` ·
> `pcs-backend/app/services/edit_guard.py::TABLE_CAPABILITIES` ·
> 迁移 `pcs-backend/alembic/versions/p10_017_stream_source_vocab_rename.py`（步骤 ⑤⑥）
> **闸门**: `scripts/check_vocab_consistency.py`（C2 / C3 / C4）
> **影响范围**: SPEC §6.7.1 · §6.21（P9A-LCK-001）· §6.9（409 响应示例）·
> ADR-0048 §（编辑锁）· ADR-0050 §（签署职责表）
> **状态**: 已落代码并测试（批 1 · §1.3）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。

---

## 0. 一句话

`record_type` 的**注册表键**过去有 5 个是 snake_case ⇒ ⇒ ⇒ 与**写库那一侧**
（`record.__class__.__name__`，**类名**）**不同形** ⇒ ⇒ ⇒ 那 5 个类型的
**血缘行永远查不到** ⇒ ⇒ ⇒ 「键」这个概念在两处**不是一个东西**。

本次把**键改成类名** ⇒ ⇒ ⇒ 「注册表键 / 类名 / 写库值」三者**逐字同形**。

| 旧键（**已作废**） | 新键 = 类名 |
|---|---|
| `cv_result` | `CvResult` |
| `restriction_result` | `RestrictionResult` |
| `flare_system_result` | `FlareSystemResult` |
| `cooling_tower_result` | `CoolingTowerResult` |
| `psychro_result` | `PsychroResult` |

⚠️ **不留别名** ⇒ ⇒ ⇒ 旧键一律**不被识别** ⇒ ⇒ ⇒ 传旧键 ⇒ **404**。

---

## 1. 已改的 SPEC 行（逐字改）

| 文件 | 行 | 改后 |
|---|---|---|
| `docs/PCS-UI-SPEC.md` | §6.7.1 词表段 | 「键 == 类名」· 5 个旧键标**已作废** |
| `docs/PCS-UI-SPEC.md` | §6.21 P9A-LCK-001 | 取值举例 = 类名（`CoolingTowerResult` / `PsychroResult`）|
| `docs/PCS-UI-SPEC.md` | §6.9 409 响应示例 | `"record_type": "CoolingTowerResult"` |
| `docs/PCS-UI-SPEC.md` | §12.4 修订记录 | 追加 **V2.27** 一行 |
| `docs/adr/0050-…md` | 签署职责表 5 行 + 「键名不一致必须点名」段 | 改成类名 + 换成「**列仍分两类**」的事实表 |
| `docs/adr/0048-edit-lock-storage.md` | 「键 = 类名不成立」条 | 标注**两笔欠账已清**（TODO-055 / TODO-062）|

---

## 2. **没改**的 SPEC 行（**另一族** · 一个字都不许动）

| 位置 | 为什么不动 |
|---|---|
| `docs/PCS-PLAN-P9B-1-*.md` / `docs/PCS-PLAN-P9B-2-*.md` | **历史计划文档**（当时的事实记录）⇒ 改它 = 改历史 |
| `docs/superpowers/plans/2026-11-04-p9b-4-ux-batch.md` | 同上（历史计划）|
| `docs/archives/TODOS-closed.md` | 历史台账 |
| `spec/` 下 4 份文档 | **不含** `record_type` 词表行（已实测 grep ⇒ 0 命中）|
| `audit_logs.resource_type` 的**表名**取值（如 `equipment_list` · `cost_est_results`） | ⚠️ 那是**状态机**按 `__tablename__` 写的**另一种**标签（与注册表键无关）⇒ 改它会打断状态机的审计查询 |

---

## 3. 「**列**分两类」是事实，**不是**漂移

| 列 | 存什么 | 写入方 |
|---|---|---|
| `record_comments.record_type` · `audit_logs.resource_type`（编辑 / 锁那部分）| **注册表键**（= 类名）| 客户端路径参数 / `edit_guard` / `locks` |
| `data_lineage.record_type` · `record_change_snapshots.record_type` · `deliverable_record_bindings.record_type` · `change_notice_details.source_record_type` | **类名** | `lineage.py:109`（`record.__class__.__name__`）|

⇒ 因为**键 == 类名**，两类列现在存的值**逐字相同** ⇒ ⇒ ⇒ 查得到。

⚠️ **迁移只动「存注册表键」的列** —— 动错列 = 把血缘链打断（**静默**）
⇒ ⇒ ⇒ `tests/alembic/test_p10_017_registry_key_backfill.py` 的
`test_回填只动存注册表键的列` **正向钉住**这条。

---

## 4. 上线口径

⚠️ **本次是不兼容改名**（工程评审 **D13-C** 同族口径）⇒ 数据由迁移 `p10_017`
（步骤 ⑤⑥）回填 ⇒ ⇒ ⇒ **后端与前端必须同批上线**
（前端若还用旧键 ⇒ 契约层直接报错 ⇒ **不会静默写坏数据**）。

⚠️ **实测（2026-12-12 · 开发库 `pcs`）**：两库中**没有任何一行**含那 5 个旧键
⇒ ⇒ ⇒ 当前库上回填是 **0 行**（幂等 · 保留它是为了「别的环境确实写过这些行」）。

⚠️ **CIA 侧只改一侧**（`cia_engine.REGISTRY` 的 3 个键 ⇒ `ConfigAsset` /
`ConfigVersion` / `EquipmentList`）⇒ ⇒ ⇒ `data_lineage` 里**不改写**任何行
⇒ ⇒ ⇒ 改完之后，CIA 的路由 `REGISTRY.get(record_type)` **终于**匹配得上
写库那一侧写的类名 ⇒ ⇒ ⇒ 那三类记录**不再被静默跳过**（这是本批修掉的**真缺陷**）。

---

## 5. 闸门（防再漂）

`scripts/check_vocab_consistency.py` 的三条**形状**检查：

| # | 检查 | 含义 |
|---|---|---|
| C1 | `app/models/**` 的 `default` / `server_default` **裸串** ∈ 登记表 | 新增裸串必须登记 ⇒ 不许悄悄长出新词表 |
| C2 | `RECORD_TYPE_REGISTRY` 的键 == 值（类名）| 键与写库值逐字同形 |
| C3 | `cia_engine.REGISTRY` 的键 == 值（类名）| CIA 路由匹配得上 |
| C4 | `TABLE_CAPABILITIES` 的键 == 它引用的注册表键 | 能力表与注册表不分叉 |

⇒ ⇒ ⇒ 风格再漂 ⇒ **闸门直接红** ⇒ ⇒ ⇒ 不再需要「靠人记得」。

⚠️ **C1（裸串词表棘轮）** 也在本批落地：扫 `app/models/**` 的 `default` /
`server_default` **字符串字面量** ⇒ 逐条登记进 `ALLOWED_BARE_VOCAB`
⇒ **新增一个裸串而没登记 ⇒ 当场红** ⇒ ⇒ ⇒ 它是 `TODO-046` 的**闭法**
（「尚未系统排查」⇒ 变成「有清单 + 有棘轮」）。
⚠️ 但「`ACTIVE` 是否该换成 `ConfigStatus`」是**业务语义**问题（子表是否真过
审批链）⇒ **不在本批范围**（已登记在案 ⇒ 不再是盲区）。
