# 批 Q —— TODO-269 裁决 B：计算结果表**写入时钉死基准大气压**

**日期**：2026-12-08 · **台账**：TODO-269（批 O 登记）· **裁决**：用户 2026-12-08 = 候选 **B「钉」**

---

## 1. 背景

批 M 给**落库**的行加了基准快照列（`streams.atmosphere_pa`）⇒ 写入时钉死 ⇒ 改项目 BEDD 气压不影响已落库的行。

但 `psychro_results` / `cooling_tower_results` **没有**这一列 ⇒ 同一项目改 BEDD 气压前后算出来的两行**基准不同** ⇒ 行**不自解释**。

候选：A 不钉 · **B 钉（加列 + 迁移）** · C 只写进 `input_json`（不可索引）。用户裁决 **B**。

## 2. 裁决（4 条）

| # | 内容 |
|---|---|
| Q-1 | **两张表同批加列**（`psychro_results` + `cooling_tower_results`）⇒ 同一族结果表口径一致 |
| Q-2 | **钉的值取服务端**（`resolve_atmosphere_basis`）⇒ 客户端传值一律忽略；**请求体不加该字段** |
| Q-3 | **PATCH 不重钉**（溯源字段 create-only ⇒ 与 `coolprop_version` / `standard_profile_code` 同待遇）|
| Q-4 | **回填在脚本里而不在迁移里**（迁移不得 import app 代码 ⇒ 口径必须走 `app/services/atmosphere.py` 唯一真源）|

## 3. 落地清单

| 项 | 文件 | 要点 |
|---|---|---|
| 迁移 | `alembic/versions/p10_015_calc_results_atmosphere_pa.py` | `down_revision = p10_014` · **两张表** `sa.Column("atmosphere_pa", sa.Float(), nullable=True)` · **comment 与 ORM 逐字一致** · **不用 `op.Column`** |
| ORM | `app/models/calc.py` | `PsychroResult` + `CoolingTowerResult` 各加同名列（**漂移盲区** ⇒ 迁移与 ORM 同批改）|
| 写路径 | `app/services/psychro/psychro_persist_service.py` · `app/services/cool_tower/cool_tower_persist_service.py` | create 时 `pa, _src = await resolve_atmosphere_basis(session, project_id)` |
| 契约 | `app/schemas/psychro.py` · `app/schemas/cool_tower.py` | 响应回显 `atmosphere_pa: float \| None` |
| 回填 | `app/services/atmosphere.py` · `scripts/backfill_calc_results_atmosphere_pa.py` | 幂等 · 只填 NULL · **一并 `backfill_record_hash`（两表全量）** |
| 部署 | `docs/deploy-prerequisites.md` ⑥ | 上线前置：冻结存量行 + 重算哈希 |
| 生成物 | `docs/schema_compact_orm.md` · `docs/architecture/module-dependencies.md` · `docs/openapi.json` · `docs/openapi-baseline.json` · `pcs-frontend/openapi.snapshot.json` · `pcs-frontend/src/types/api.d.ts` | 重生成 / 滚基线 |

## 4. ⚠️ 本批踩到的真坑

`compute_record_hash` 遍历**全部**列 ⇒ **加列 ⇒ 存量行哈希载荷变 ⇒ 库里存的 `record_hash` 过期**
⇒ ⇒ ⇒ 首次 STALE_RESOLVED **误报** `hash_changed` ⇒ ⇒ ⇒ 回填脚本**一并**重算。

⇒ 详见 `docs/solutions/database-issues/adding-column-invalidates-record-hash.md`。

## 5. 已知口径差

存量行**当初算的时候用的基准没落库** ⇒ 无法复原 ⇒ 只能冻结成**当前**基准（≤ 11.25 kPa 常数差 · 与批 M 同口径）。

## 6. 棘轮（**全部做过变异自证**）

| 棘轮 | 变异 | 期望 |
|---|---|---|
| 迁移 ↔ ORM 列一致（列名/类型/可空/comment 逐字）| 改 ORM comment | 红 |
| 写路径钉值（BEDD / STANDARD 各两例 + 客户端传值被忽略两例 + PATCH 不重钉两例）| 去掉 `resolve_atmosphere_basis` 调用 | 红 |
| 回填口径（填 NULL + **重算哈希** + 幂等）| 只填列不重算哈希 | 红 |

## 7. 车道（批末逐条列名 + 跑没跑 + 多少 passed）

见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-q.md`。

## 8. 尚未解决的问题

1. **47 条无 requestBody 的端点**能否通用造出最小合法请求未验（批 S1 实测）。
2. **TODO-128 全量 148** 跨多批（批 S1/S2+）。
3. **merkel 接前端**（独立页面 + 契约补 `atmosphere_source`）= **批 R**。
4. **存量行口径差**（冻结成当前基准）**不可复原** ⇒ 已知限制。
5. **push** 需另行授权（批 Q commit 后停在本地）。
