# 批 M —— 批 L 的 4 条残余（TODO-264 + 遗留 1/2/3）

## Context

批 L 落地后留 4 条（`.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-l.md` §六）：
**TODO-264**（基准大气压事后可改 ⇒ 历史存量 `MPaG` 含义**静默漂移**）+ 遗留-1（其它模块写死 `101325 Pa`）·
遗留-2（**两套 BEDD 形状并存**）+ 遗留-3（core 风格错误的 `message` 从空串变真消息 ⇒ **发布说明要提一句**）。

⚠️ **动手前实测推翻了三个前提**（台账的描述不可信 ⇒ 先量）：

| 台账说的 | 实测 |
|---|---|
| ① 加快照列 ⇒ **存量行的 `record_hash` 全漂移**（409 编辑锁 / 签署基线失效）| **不成立** —— `streams` / `stream_state_points` 的 `record_hash` **恒为空串**（无任何生产代码计算它；`state_machine.py:287` 明说「空哈希 = 没有哈希追踪」）⇒ ⇒ ⇒ `compute_record_hash` 只用于 7 张**计算结果表** ⇒ ⇒ ⇒ **加列不碰任何 hash** |
| ② 遗留-2 = 「两套形状并存 ⇒ 照注释写会静默回落」| **半错** —— BEDD 组模型是 `ConfigDict(extra="forbid")` ⇒ ⇒ ⇒ **扁平形状进不了 `bedd_json`**（API 会 422）⇒ ⇒ ⇒ 扁平只存在于 `project_templates.bedd_defaults_json`（模板**输入**）且 `_apply_bedd_defaults` 会**展开成嵌套** ⇒ ⇒ ⇒ 真问题 = **注释误导**（`config_domain.py` 把模板输入的形状写成了 `bedd_json` 的形状） |
| ③ 遗留-1 = 四个模块写死 `101325 Pa` | **只有一处是缺陷** —— `psychro/schemas`（**入参默认值** · 调用方可传项目气压）· `flash/saturation_helper`（**已参数化** + **零生产调用方**）· `physical_semantics` 的 `"atm"`（**单位定义**）⇒ ⇒ ⇒ 三处**平反**；真缺陷 = `cool_tower/merkel.py::_P_ATM_PA`（**公式内**写死 + 零生产调用方）|

---

## 裁决（批 M 自行裁决 · 依据台账 TODO-264 的三个候选）

| 候选 | 取舍 |
|---|---|
| ① **写入时钉死基准**（快照列）| ✅ **选它** —— 台账自己评「最准确」；**不限制用户**（BEDD 气压仍可改）；**顺带闭掉**批 L 遗留 #2（预览/提交用不同基准）|
| ② 禁止改 BEDD 气压 | ❌ —— **限制用户**（改不了 = 错值永远改不掉）；**闭不掉**预览/提交竞态；仍可作后续**策略补充** |
| ③ 改气压时全量重算存量 | ❌ —— 代价最大，且会**静默改写历史数值**（比漂移更危险）|

⇒ **M-1 = ①**：给 `streams` / `stream_state_points` 加 `atmosphere_pa`（Float · nullable）**快照列**。

---

## 工作项

| # | 内容 | 落点 |
|---|---|---|
| **M-1**（TODO-264）| **写入时钉死基准**：① 迁移 `p10_014` 加 `atmosphere_pa` 列（`streams` + `stream_state_points`）⚠️ **只加列、不回填**（迁移不能 import app 代码 ⇒ 回填是**独立幂等脚本** `scripts/backfill_atmosphere_pa.py`，**每环境上线前跑一次**）② ORM 加列（**必须同步** ⇒ 否则 `alembic check` 报漂移）③ **写路径钉死**：create / update（press 变了才重钉）· 状态点 ×2（**继承父物流**）· outlet **继承源流** ④ **读路径**用**行自己的基准**（`api/v1/pipe.py`）⑤ 基准**沿物流链继承**（链内 gauge 同基准）⑥ 导入**预览条目带 `atmosphere_pa`** ⇒ 提交按**预览时的基准**落库（顺带闭批 L 遗留 #2）| `alembic/versions/p10_014_*.py` · `app/models/project.py` · `app/services/stream_service.py` · `app/services/outlet_stream.py` · `app/services/pipe/pipe_chain_persist.py` · `app/api/v1/pipe.py` · `app/services/import_service.py` · `scripts/backfill_atmosphere_pa.py` |
| **M-2**（遗留-1）| `cool_tower/merkel.py`：`_P_ATM_PA` ⇒ `MerkelInput.p_atm_pa`（**缺省 = 标准** ⇒ 向后兼容）⇒ `_iw_sat_kj_kg` 收参 ⇒ **三处平反登记**（`psychro` / `flash` / `physical_semantics` **不是缺陷**）⇒ 并登记 `calc_merkel_kav_l` + flash saturation helpers **零生产调用方** | `app/services/cool_tower/merkel.py` · `docs/solutions/` · NOTE |
| **M-3**（遗留-2）| **注释纠偏 + 守卫**：① `config_domain.py` / `project_template_service.py` 的注释写清「**扁平 = 模板输入** · `bedd_json` = 嵌套」② `atmosphere_pa_from_bedd` 遇到**扁平键**（`{"meteorology.pressure": ...}`）⇒ **不再静默回落** ⇒ **显式告警**（log warning） | `app/models/config_domain.py` · `app/services/atmosphere.py` |
| **M-4**（遗留-3）| **发布说明**：根 `CHANGELOG.md` 加批 L/M 条目 ⇒「core 风格错误的 `message` 从空串变成真消息 ⇒ **前端会开始显示这些内容**」（预期效果 · 非破坏） | `CHANGELOG.md` |

---

## 每批共同验证（**车道逐条列名 + 跑没跑 + 多少 passed**）

```bash
cd pcs-backend
uv run pytest -q                                   # 默认（内存 SQLite）
bash scripts/pytest_pcs_test.sh                    # pcs_test 真库
bash scripts/pytest_pg.sh                          # PG（pcs_pgtest）· ⚠️ 与 E2E 互斥
bash scripts/pytest_e2e.sh                         # E2E
uv run pytest -m visual -q
uv run ruff check app tests
cd .. && uv run python scripts/check_sast.py
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline
uv run python pcs-backend/scripts/check_migration_idempotency.py
bash scripts/check_docs_complete.sh
bash pcs-backend/scripts/check_alert_rules.sh
cd pcs-backend && uv run python scripts/gen_compact_orm.py   # ⚠️ 改了 ORM 列 ⇒ 必须重生成
cd pcs-frontend && npm run typecheck && npm run lint && npm run test
```

- **迁移**：`pcs` / `pcs_test` / `pcs_pgtest` 各**独立进程** `alembic upgrade head` ⇒ **直查库**确认 `p10_014` + 两张表的 `atmosphere_pa` 列 + 回填值（⚠️ 命令输出无法区分连的是哪个库 ⇒ 必须直查）；
- 每条棘轮做一次**变异**看它红（**变异要打在「意图的那个机制」上**）；
- commit（**不 push** —— 批 M 需用户授权）· QA 报告落 `.gstack/qa-reports/`；
- 台账：TODO-264 闭 + 3 条遗留登记（⇒ 还开 **57** 条）；`.wolf/buglog.json` 新增条目（`fix_commit` 7 位短 SHA）。

---

## 尚未解决的问题（执行前就要知道）

1. ⚠️ **快照列不暴露到 API**（本批刻意**不改契约** ⇒ 不滚 baseline、不动前端）⇒ ⇒ ⇒
   **用户看不到每行基准** ⇒ 只能从 DB / 审计日志看 ⇒ 后续可另开一批做「API 暴露 + 前端展示」。
2. ⚠️ **存量回填 = 迁移时刻的项目当前基准** ⇒ 若某项目的 BEDD 气压**在批 L 之后、迁移之前**被改过 ⇒
   那批行的绝对压力含义与当初**换算时用的基准**不一致（差 ≤ 11.25 kPa）⇒ 登记。
3. ⚠️ **回填是脚本（不是迁移）⇒ ⇒ ⇒ 必须**每个环境上线前跑一次**
   ⇒ ⇒ ⇒ 漏跑 ⇒ 存量行**继续漂移** ⇒ ⇒ ⇒ 已写进 `docs/deploy-prerequisites.md` ⑤。
4. ⚠️ **改 BEDD 气压后，项目内会出现「两种基准的行」**（老行用旧基准 · 新行用新基准）⇒ 这是快照语义的
   **必然结果**（每行自解释、可审计）⇒ 若不接受 ⇒ 须改走「禁止改 BEDD 气压」策略（台账候选②）。
5. ⚠️ **改物流的 `press` ⇒ 该物流**重钉**为当前项目基准 ⇒ ⇒ ⇒ 但它**已存在的状态点**
   仍持有**旧基准** ⇒ ⇒ ⇒ 同一条链上出现两个基准（**已登记 · 本批不静默改写历史**）。
6. ⚠️ **M-2 的 merkel 与 flash helpers 都是零生产调用方** ⇒ 参数化是**为将来接线** ⇒ 本批不接线（不扩大范围）。
7. ⚠️ **快照列不暴露到 API** ⇒ 用户看不到每行基准（见第 1 条）。
8. ✅ **已 push**（2026-12-08 · 用户授权）⇒ `origin/main` = `4c97f7ed`。

---

## 执行结果（2026-12-08）

| # | 落地 |
|---|---|
| **M-1**（TODO-264）| 迁移 `p10_014`（`streams` + `stream_state_points` 加 `atmosphere_pa` Float·可空）+ ORM 同步 + **写路径钉死**（create / update〔`press` 变了才重钉〕/ 状态点 ×2〔继承父物流〕/ 出口流〔继承源流〕/ 管道链〔用源流〕）+ **读路径唯一读法** `row_atmosphere_pa` + **导入预览条目带基准**（提交按预览时基准落库）+ **幂等回填脚本** `scripts/backfill_atmosphere_pa.py`（**不在迁移里**） |
| **M-2**（遗留-1）| `merkel.py`：`_P_ATM_PA` 删除 ⇒ `MerkelInput.p_atm_pa`（缺省 = 标准 ⇒ 向后兼容）· `_iw_sat_kj_kg` 收参 · `p_atm_pa <= 0` ⇒ 422。⚠️ **实测平反三处**（`psychro` / `flash` / `physical_semantics` **不是缺陷**）⇒ 真缺陷只有 merkel 一处 |
| **M-3**（遗留-2）| `config_domain.py` / `project_template_service.py` 的注释纠偏（**扁平 = 模板输入** · `bedd_json` = **嵌套**）+ `atmosphere_pa_from_bedd` 命中扁平键 ⇒ **显式告警**（每键只告警一次）|
| **M-4**（遗留-3）| 根 `CHANGELOG.md` 批 M / 批 L 段 ⇒ ⚠️ 对外可见的行为变化表（含「core 风格错误的 `message` 现在是真消息 ⇒ **前端会开始显示这些内容**」）|
| **迁移落地** | `pcs` / `pcs_test` **各独立进程** `alembic upgrade head` ⇒ 直查库确认 `p10_014` + 两张表 `atmosphere_pa` 在列；两库 `alembic check` **各 rc=0**（`No new upgrade operations detected`）|
| **回填脚本实测** | 开发库 `pcs`：`--dry-run` ⇒ 2 行 ⇒ 真跑 ⇒ 冻结 2 行 ⇒ **复跑 0 行**（幂等 ✅）|
| **测试** | 新增 **28 例**（快照 15 + 迁移棘轮 10 + merkel 3）· 默认车道 **6825 passed**（批 L 6797 ⇒ **+28**）|
| **台账** | TODO-264 **闭**（正文搬 `docs/archives/TODOS-closed.md`）+ **新开 3 条**（TODO-265 快照列不暴露到 API · TODO-266 两种基准的行 · TODO-267 零生产调用方）⇒ **还开 57 / 已闭 184**|
