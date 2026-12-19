# 批 4（载荷债 + 数据展开 + 类型迁移 + 图形层）· 实施计划

> **For agentic workers:** 逐 Task 执行；每个 Step 一个可验证结果。
> 风格照 `2026-12-19-cleanup-batch3-implementation.md`（批 3 已落地 · 全绿）。

**Goal**: 收掉「完全清理」总纲最后一批的 4 条债：`TODO-039`（后端载荷）· `TODO-026`（12 类 `data_sheet_json`）· `TODO-289`（85 个同名手写类型）· `TODO-040`（PIPE_NET 图形层）。

**Architecture**: **拆成 4 个子批（4a/4b/4c/4d），每子批独立闸门 + 独立提交** ⇒ 某一环卡住不拖累其余三环。
**顺序不可换**：`4a`（补契约）→ `4b`（加契约字段）→ `4c`（前端类型迁契约）→ `4d`（图形层）。
理由：`TODO-289` 判定「能否 re-export」依赖**契约最终形状** ⇒ 契约一动，85 条的分类就要重算。

**Tech Stack**: FastAPI + Pydantic v2 + SQLAlchemy 2.0 async（后端）· React 18 + antd 5 + zustand + TS 5 + vitest（前端）· alembic（迁移）· reactflow + dagre（仅 4d 新增）。

**Spec**: 总纲 `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`「批 4」段（§234~266）· 载荷口径 `spec/PCS-DICT-007：计算模块输入输出JSON字典（V3.0完整整合版）.md` + `spec/PCS-DICT-007-SUP-*.md` · 裁决 `docs/ce-decisions/2026-12-17-open-item-rulings.md`。

---

## 人裁（2026-12-19 · `pangzy`）⇒ **已定，别再问**

| # | 裁 | 内容 |
|---|---|---|
| **B4-1** | **批 4 拆 4 个子批** | 4a / 4b / 4c / 4d ⇒ 每子批独立闸门 + 独立提交 |
| **B4-2** | **`TODO-289` ③ 45 条本批逐条核完** | 逐条给结论（改契约派生 / 确认不可改并登记理由）⇒ 清单落仓内 ⇒ MANUAL 档归零 |
| **B4-3** | **`TODO-026` 先试点 4~6 类** | 用 `CoolingTowerResult` 的 14 子结构当模板 ⇒ 先试点验证模板与迁移形状 ⇒ 再机械铺开剩余 |

---

## Global Constraints

- ⚠️ **口径只认「总纲 + 本计划」**：总纲「批 4」段写「8 个端点」「68 个同名类型」—— **实测已过期**（见 §勘察实测）⇒ **以本计划的实测数为准**，并在台账里把旧数订正。
- ⚠️ **裸载荷字段棘轮 = 71**（`pcs-backend/scripts/check_openapi_payload_coverage.py`）⇒ **只许减不许涨**；涨了必须逐条登记豁免。
- ⚠️ **手写类型棘轮 = 85**（`pcs-frontend/scripts/handwritten-types-baseline.json`）⇒ **只许减不许涨**；`npm run api:audit-types`（`--ratchet`）必须 exit 0。
- ⚠️ **改 `alembic/versions/*` ⇒ 必须手动核对 ORM 列同步**（bug-137 同族）⇒ **裸字段漂移单测照绿、真库会炸**。
- ⚠️ **一库一个进程**跑 `alembic check`（退出码 **255** 不是 1）⇒ **直查 `alembic_version`** ⇒ 永不用 `Config.set_main_option('sqlalchemy.url', …)` ⇒ `.env` 口令**不上命令行**。
- ⚠️ **PG 车道与 E2E 车道绝不并发**；**判退出码不接管道**；**跑测途中改源 ⇒ 证据作废**；**不 push**；**不改 `spec/` 原件**（另出 `docs/PCS-NOTE-SPEC-*.md`）。
- ⚠️ **SPEC 修订一律走 NOTE**（`docs/PCS-NOTE-SPEC-*.md`）⇒ UI-SPEC / DICT 原件**只读**。
- ⚠️ **改了 import ⇒ `docs/architecture/module-dependencies.md` 是生成物 ⇒ 必须重生成**（`uv run python scripts/gen_module_dependencies.py`）⇒ 否则文档闸红。

---

## 勘察实测（2026-12-19 · 计划前实测，**不是估算**）

| 总纲原文 | 实测 | 出处 |
|---|---|---|
| 「8 个裸类型端点」 | **52 个端点 / 71 个裸字段**（含 `pipe-net/solve` **已修**：`edge_flows` 有 `items` · `check_result` 已是 enum）⇒ 总纲的「8」是 2026-10 旧框 | `app.openapi()` 全扫 |
| 「68 个同名手写类型」 | **85 个**：`DEAD` 0 · `REEXPORT` **23** · `CONTRACT` **17** · `MANUAL` **45** | `collectInventory()` |
| ③ 45 条的原因分布 | `required-set-differs` **26** · `alias-not-comparable` **18** · `fields-not-in-contract` **1** | 同上 |
| ③ 45 条按文件 | open-channel 9 · cost-est 7 · psychro 7 · filtration 7 · flare 5 · heat 4 · checklist 2 · cool_tower 2 · records 1 · workspace 1 | 同上 |
| **被裸契约字段卡住的类型** | **14 个**（12 MANUAL + 1 CONTRACT + 1 REEXPORT）⇒ 集中在 **5 个裸字段簇** | 库存 × 契约 join |
| `TODO-026` 的 12 类 | `calc.py` 行号：Flash 54 · Pump 184 · PipeNetwork 139 · Flare 400 · Vessel 424 · TwoPhase 643 · SepEquip 677 · Heat 703 · Cv 831 · Restriction 943 · Psychro 1148 · Thermosiphon 1309 | `app/models/calc.py` |
| `CoolingTowerResult` 模板 | 平铺 Float + `data_sheet_json`（14 子结构：`general/performance/construction/structure_details/fan_driver/fan_data/speed_reducer/coupling/filling/piping_connection/nozzles/sound/test_inspection/remarks`）+ `input_json` + `output_json` | `calc.py:1000-1080` · `spec/PCS-DICT-007-SUP-012.md` §2 |

### 裸字段簇（**4a 的作用域** · 按「阻塞 TODO-289 的类型」排优先级）

| 簇 | 裸字段 | 阻塞的类型 | 服务端点 |
|---|---|---|---|
| **A1** | `cross_section_json` | open-channel **9** 个（`CriticalCalcRequest/Response` · `JumpCalcRequest/Response` · `ManningCalcRequest/Response` · `SectionCalcRequest/Response` · `OpenChannelCreateRequest`）| `/open-channel/{critical,jump,manning,section}/calculate` · `/open-channel/results*` |
| **A2** | `input_json` · `output_json` | heat **2** 个（`HeatResultResponse` · `ImportHtriResponse`）| `/heat/{heat_id}` · `/heat/import-htri` |
| **A3** | `segments` · `formula_ref` · `output_json` | `WeightEstimateResponse`（13 消费方）| `/heat/{heat_id}/weight-estimate` |
| **A4** | `per_exchanger_category` | `HeatLoadAggregatorResponse` | `/cool-tower/heat-load-aggregator` |
| **A5** | `flue_gas_composition` · `formula_ref` | `HeatingValueCalcResponse`（**已是契约派生 ⇒ 不阻塞** ⇒ 最低优先）| `/common/heating-value/calculate` |
| **A6** | `result`（裸 object）| —（总纲「8 端点」的心：pipe/flash/pump 的 calc-chain）| `/pipe/calc-chain` · `/flash/calculate` · `/pump/calc-chain` |
| **A7** | `allowable_stress_json` · `dn_series_json` · `sch_series_json` · `segments` | —（pipe-classes / pipe-codes）| `/pipe-classes*` · `/pipe-codes/validate` |

⚠️ **A1 是 9/14 的阻塞源 ⇒ 4a 先做 A1**。

---

## Task 1 · 子批 4a · 后端载荷债（`TODO-039`）

**Files**:
- Modify: `pcs-backend/app/api/v1/open_channel.py`（A1 响应模型）· `pcs-backend/app/api/v1/heat.py`（A2/A3）· `pcs-backend/app/api/v1/cool_tower.py`（A4）· `pcs-backend/app/api/v1/common.py`（A5）· `pcs-backend/app/api/v1/pipe.py` / `flash.py` / `pump.py`（A6）· `pcs-backend/app/api/v1/equip_list.py`?（A7 在 `pipe_class.py`）
- Create: `pcs-backend/app/schemas/open_channel.py`（A1 断面 schema）· `pcs-backend/app/schemas/heat.py`（A2/A3）
- Test: `pcs-backend/tests/api/test_open_channel_payload_schema.py`（新）

**Interfaces**:
- 产出：`OpenChannelCrossSection`（A1）· `HeatResultInput` / `HeatResultOutput`（A2）· `WeightSegment`（A3）· `ExchangerCategory`（A4）· `FlueGasComposition`（A5）—— 全部落在 `pcs-backend/app/schemas/` 下，**`response_model` 引用它们** ⇒ ⇒ ⇒ OpenAPI 里裸字段消失 ⇒ ⇒ ⇒ 前端 `api.d.ts` 拿到结构。
- 消费：子批 4c（`TODO-289` 的 14 个类型解除阻塞）。

- [x] **Step 1: 写失败测试**（A1）

`pcs-backend/tests/api/test_open_channel_payload_schema.py`：
- 断言 `app.openapi()['components']['schemas']['OpenChannelResultResponse']['properties']['cross_section_json']` **不再是裸 object**（有 `$ref` 或 `properties`）；
- 断言 `CrossSectionRequest` / `CrossSectionResponse`（critical/jump/manning/section 四组 × Request/Response 共 8 个 schema）的 `cross_section_json` 同样有结构；
- ⚠️ 断言的是「**有结构**」不是「某一种写法」（同 `tests/test_schema.py` 的口径：只撤 `response_model=` 仍绿是对的，契约没破）。

Run: `cd pcs-backend && uv run pytest tests/api/test_open_channel_payload_schema.py -v`
Expected: **FAIL**（现在是裸 object）

- [x] **Step 2: 定义 A1 的断面 schema**

新建 `pcs-backend/app/schemas/open_channel.py`：
```python
class OpenChannelCrossSection(BaseModel):
    """明渠断面（PCS-DICT-007 第八部分 · 3 种断面）。"""
    section_type: str          # RECTANGULAR / TRAPEZOIDAL / ...
    bottom_width_m: float | None = None
    depth_m: float | None = None
    side_slope: float | None = None
    area_m2: float | None = None
    wetted_perimeter_m: float | None = None
    hydraulic_radius_m: float | None = None
```
⇒ 字段集**照 DICT-007 第八部分**（3 种断面）；**先读 `spec/PCS-DICT-007：计算模块输入输出JSON字典（V3.0完整整合版）.md` 第八部分**确认实际字段再写。

- [x] **Step 3: 让 A1 的 8 个响应模型引用它**

`open_channel.py` 里 `CriticalCalcResponse` / `JumpCalcResponse` / `ManningCalcResponse` / `SectionCalcResponse` / `OpenChannelResultResponse`（及对应 Request）的 `cross_section_json` 字段类型从 `dict` 改成 `OpenChannelCrossSection | None`。
⚠️ **字段名与可空性不许变**（改的是**类型**，不是契约字段集）⇒ ⇒ ⇒ 契约只**收紧**结构，**不加不减字段**。

Run: `uv run pytest tests/api/test_open_channel_payload_schema.py -v`
Expected: **PASS**

- [x] **Step 4: A2/A3/A4/A5 同法各一遍**

`heat.py`：`HeatResultResponse.input_json/output_json` → `HeatResultInput` / `HeatResultOutput`；`ImportHtriResponse.output_json` → 同；`WeightEstimateResponse.{segments,formula_ref,output_json}` → `WeightSegment` / `str` / `HeatResultOutput`。
`cool_tower.py`：`HeatLoadAggregatorResponse.per_exchanger_category` → `ExchangerCategory`。
`common.py`：`HeatingValueCalcResponse.{flue_gas_composition,formula_ref}` → `FlueGasComposition` / `str`。
⚠️ `formula_ref` 现在是**裸 `str`** ⇒ 它**不算**裸 object/array ⇒ **改它不是为了棘轮，是为了可读性** ⇒ 可选，但**做**（B3 口径：真相源在契约里）。

- [x] **Step 5: A6/A7 同法各一遍**

`pipe.py` / `flash.py` / `pump.py` 的 `result: dict` → 各模块的**结果 payload schema**（照 DICT-007 对应章节的 `input_json`/`output_json` 结构）。
`pipe_class.py` 的 `allowable_stress_json` / `dn_series_json` / `sch_series_json` → `dict[str, float]` / `dict[str, int]` / `dict[str, str]`（**现在 `additionalProperties` 已带类型** ⇒ 只差 `properties` ⇒ 加 `additionalProperties` 显式标注即可，**不改语义**）。

- [x] **Step 6: 跑棘轮 + 契约门**

Run: `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py`
Expected: exit 0，且**裸字段数 ≤ 71**（A1 应收敛 **6** 个 ⇒ 期望 ≤ 65；实际以输出为准）
⚠️ 若**涨了** ⇒ 逐条列出来源 + 登记豁免 ⇒ **不许**默默改基线。

- [x] **Step 7: 滚 openapi 基线 + 重生成前端类型**

滚基线 = **cp**（`gate_08_openapi_contract.sh` **没有** `--update-baseline`）：
```bash
cd pcs-backend
uv run python scripts/export_openapi.py          # 重生成 docs/openapi.json
cp docs/openapi.json docs/openapi-baseline.json  # 滚基线
bash scripts/gate_08_openapi_contract.sh         # 契约门（exit 0）
uv run python scripts/gen_compact_orm.py         # 重生成 schema_compact_orm.md（表数变了才需要）
uv run python scripts/gen_module_dependencies.py # 重生成 docs/architecture/module-dependencies.md（新增 import 了 ⇒ 必须）
cd ../pcs-frontend && npm run api:gen            # 重生成 openapi.snapshot.json + src/types/api.d.ts
```
⚠️ **契约变了 ⇒ 前端 `api.d.ts` 必重生成** ⇒ ⇒ ⇒ **契约门 G-08 必须重跑**（`openapi.json` ↔ `openapi.snapshot.json` 一致 + baseline 无漂移）。

- [x] **Step 8: 后端测试全绿 + Commit**

Run: `cd pcs-backend && uv run pytest -q -x`（默认车道）
Expected: 全绿
```bash
git add -A && git commit -m "feat(batch4a): 补后端载荷 schema（TODO-039 · 裸字段 71 → N）"
```

### ⚠️ Task 1 实际落地与计划草图的差异（2026-12-19）

| # | 计划草图 | 实际落地 | 理由 |
|---|---|---|---|
| 1 | `OpenChannelCrossSection` 有 **7 个字段**（`section_type` / `bottom_width_m` / `depth_m` / `area_m2` / `wetted_perimeter_m` / `hydraulic_radius_m`）| **3 个字段**：`bottom_width` / `side_slope` / `diameter` | 计划自己写了「**先读真实生产者再写**」⇒ ⇒ ⇒ 真相源 = `app/services/open_channel/manning.py`（服务层只读这 3 个键）⇒ ⇒ ⇒ 多写的 4 个是**没人读的死字段** ⇒ ⇒ ⇒ 写进契约 = **给前端发假结构** |
| 2 | A6（6 个 calc-chain `result`）同批做 | **未做** ⇒ 登记 `TODO-355` | ≈120~200 个手写字段 + `pump`/`psv`/`vessel` 内嵌 dataclass ⇒ 每个字段都是一处潜在运行期类型不符（不符 ⇒ 500）⇒ ⇒ ⇒ **且 4c 的 45 条 MANUAL 里没有一条落在这些模块** ⇒ ⇒ ⇒ 不阻塞 4c |
| 3 | A7 的 `allowable_stress_json` / `sch_series_json` 一起做 | **只做 `dn_series_json`** | 这两个的真实形状是**动态键 map**（`{"table": {材料: 应力}}` · DN→Sch）⇒ ⇒ ⇒ **结构化不了** ⇒ ⇒ ⇒ 留作残余 ⇒ 登记 `TODO-357`（ORM 注解不一致）|
| 4 | `formula_ref` 改成 `str` | 改成**具名模型**（`WeightFormulaRefs` 6 键 / `HeatingValueCalcResponse.formula_ref` 保持 `dict[str,str]`）| `WeightEstimateResponse.formula_ref` 的实际形状是 6 键 dict（`weight_estimate_service.py:288-295`）⇒ ⇒ ⇒ **不是 str** ⇒ ⇒ ⇒ 写成 str 会**丢 5 个键** ⇒ ⇒ ⇒ 但它是**动态键 map**（CAS→来源）⇒ ⇒ ⇒ `HeatingValueCalcResponse.formula_ref` 保留 `dict[str, str]` |
| 5 | 棘轮基线「≤ 71」 | **下调到 50** | 闸自己的输出要求：「若是有意修复，请把 `BASELINE_BARE_FIELDS` 下调到 50 并在提交里说明」|
| 6 | 锁文件随 `uv lock` 重生成 | **只改 1 行**（`pydantic` 的 `requires-dist`）| 本机 `uv 0.11.2` 会把 1068 行**纯排序/空白**改动带进来 ⇒ ⇒ ⇒ 只改那一行 ⇒ ⇒ ⇒ `uv lock --check` exit 0（证明与 manifest 一致）|

---

---

## Task 2 · 子批 4b · 12 类 `data_sheet_json` 展开（`TODO-026` · 试点先行）

**Files**:
- Modify: `pcs-backend/app/models/calc.py`（试点 4~6 个结果类加 `data_sheet_json: JSONB`）
- Create: `pcs-backend/alembic/versions/p10_0xx_add_data_sheet_json.py`（**幂等**）
- Modify: 各模块的 service（写入时填 `data_sheet_json`）
- Test: `pcs-backend/tests/models/test_data_sheet_json.py`（新）

**Interfaces**:
- 产出：每个结果类的 `data_sheet_json` 顶层键 = DICT-007 该模块的**子结构名清单**（见下表）。
- 消费：子批 4c（契约新增字段 ⇒ 库存重算）。

- [ ] **Step 1: 定试点类清单（B4-3）**

**试点 5 类**（子结构在 DICT-007 里**已命名**且**服务层已算出这些值** ⇒ 改动可控）：

| 类 | 模块 | `data_sheet_json` 顶层键（DICT-007 出处）|
|---|---|---|
| `FiltrationResult` | FILTRATION | `general` / `process_conditions` / `construction` / `screen_mesh_table` / `nozzles` / `materials` / `notes`（第十部分 §10.1）|
| `SepEquipResult` | SEP_EQUIP | `equip_type` / `dimensions` / `efficiency` / `pressure_drop` / `cut_diameter` / `method`（第九部分）|
| `OpenChannelResult` | OPEN_CHANNEL | `cross_section`（第八部分 · 3 断面）|
| `PsychroResult` | PSYCHRO | 6 种 `calc_type` 各自的键（第七部分）|
| `PipeNetworkResult` | PIPE_NET | `topology_json` / `convergence_log_json` / `flow_distribution_json`（第五部分）|

⚠️ **试点清单是本 Step 的产物** ⇒ 动手前**先读** DICT-007 对应章节 + 各 service 现有返回，**确认这 5 类的服务层真能填出这些键** ⇒ ⇒ 若某类服务层**没有**这些值（只能算子集）⇒ **换成该模块 DICT 章节已定义且服务层有的那一类**，**并在本计划里改清单**。

- [ ] **Step 2: 写失败测试**

`pcs-backend/tests/models/test_data_sheet_json.py`：
- 5 个试点类各一例：建记录 ⇒ 跑服务层计算 ⇒ 断言 `data_sheet_json` 非空 ∧ **顶层键集合 == 试点清单的键集合**（不多不少）；
- 断言 `data_sheet_json` 是 **JSONB** 且**可空**（存量行 = NULL ⇒ 不编历史）。

Run: `uv run pytest tests/models/test_data_sheet_json.py -v` ⇒ Expected: **FAIL**（列还没有）

- [ ] **Step 3: 加列（ORM + 幂等迁移）**

`app/models/calc.py` 5 个试点类各加：
```python
data_sheet_json: Mapped[dict | None] = mapped_column(
    JSONB, comment="PCS-DICT-007 §<章节> 的数据表子结构（见 docs/PCS-NOTE-SPEC-*.md）",
)
```
⚠️ 列名 `data_sheet_json` 与 `CoolingTowerResult` **同名同型** ⇒ ⇒ ⇒ 跨表一致。
迁移 `alembic/versions/p10_0xx_add_data_sheet_json.py`：**只加列**（`postgresql.JSONB` + nullable）⇒ 幂等 ⇒ ⇒ ⇒ **不改已有列** ⇒ ⇒ ⇒ **存量行 = NULL**。

⚠️ **改 `alembic/versions/*` ⇒ 必须手动核对 ORM 列同步**（5 个表 × 1 列 ⇒ 逐个核）。

- [ ] **Step 4: 服务层填 `data_sheet_json`**

各试点类的 service 在写记录时**同时**填平铺字段 + `data_sheet_json` ⇒ ⇒ ⇒ ⚠️ **平铺字段不删**（`CoolingTowerResult` 是「双轨」⇒ 试点类照抄这个形状）。

- [ ] **Step 5: 试点闸门（先别铺开）**

Run: `uv run pytest tests/models/test_data_sheet_json.py -v` ⇒ **PASS**
Run: `cd pcs-backend && uv run alembic check` ⇒ exit 0（**在本库**）
Run: 独立进程再跑 `pcs_test` ⇒ exit 0 + **直查 `alembic_version` 真的变了**
Run: `cd pcs-backend && bash scripts/check_migration_idempotency.py` ⇒ exit 0

- [ ] **Step 6: Commit（试点）**

```bash
git add -A && git commit -m "feat(batch4b): 5 个结果类试点 data_sheet_json（TODO-026 · B4-3）"
```

- [ ] **Step 7: 铺开剩余 7 类**

试点绿灯后，把同一模板套到剩余 **7** 类：`FlashResult` · `PumpResult` · `VesselResult` · `HeatResult` · `CvResult` · `RestrictionResult` · `FlareResult`（`TwoPhaseResult` / `ThermosiphonResult` 若 DICT-007 无对应章节 ⇒ **登记残留，不硬造**）。
⇒ 同一测试文件里每类一例，断言顶层键 == DICT-007 该章节的键集合。

- [ ] **Step 8: 契约 + SPEC 修订登记**

契约：结果类的响应模型加 `data_sheet_json`（类型 = `dict | None` ⇒ **不是裸 object**？⇒ ⚠️ `dict` 在 OpenAPI 里就是 `additionalProperties: true` 的裸 object ⇒ ⇒ ⇒ **算裸字段** ⇒ ⇒ ⇒ **棘轮会涨** ⇒ ⇒ ⇒ 必须**逐条登记豁免**（`check_openapi_payload_coverage.py` 的豁免机制）⇒ 或给 `data_sheet_json` 一个**具名 schema**（`DataSheetJson`）⇒ ⇒ ⇒ **首选具名 schema**（一个泛型 schema 复用 ⇒ 零新增裸字段）。
⚠️ **`data_sheet_json` 的内容随模块不同 ⇒ 具名 schema 会失真** ⇒ ⇒ ⇒ 处置：**登记豁免 + 在 NOTE 里写明「这是 JSONB 容器列，不是结构化载荷」** ⇒ ⇒ ⇒ 与 §3.4 约束①（载荷模型）**分开记账**。
SPEC：出 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`（**不改 DICT-007 原件**）。

- [ ] **Step 9: 滚基线 + 重生成 + 全量闸门 + Commit**

同 Task 1 Step 6~8；末了跑批末闸门（见 §批末闸门）。

---

## Task 3 · 子批 4c · 85 个同名手写类型迁契约（`TODO-289`）

**Files**:
- Modify: `pcs-frontend/src/types/{cost-est,checklist,psychro,open-channel,filtration,flare,cool_tower,heat,records,workspace}.ts`
- Create: `pcs-frontend/docs/handwritten-types-verdicts.md`（**③ 45 条的逐条结论清单** · 落仓内 ⇒ B4-2）
- Modify: `pcs-frontend/scripts/handwritten-types-baseline.json`（棘轮下调）

**Interfaces**:
- 消费：子批 4a/4b 的最终契约形状 ⇒ ⇒ ⇒ **4c 必须在 4a/4b 之后**。
- 产出：`DEAD` 0（已 0）· `REEXPORT` 23 → 全部改成契约派生 · `CONTRACT` 17（已 17）· `MANUAL` 45 → **0**。

- [ ] **Step 1: 跑库存拿基线**

Run: `cd pcs-frontend && npm run api:audit-types`
Expected: exit 0；输出**当前分档**（4a/4b 改完契约后会变 ⇒ **以这次为准**）。

- [ ] **Step 2: ② 23 条 REEXPORT 机械改**

每条改成 `export type X = components['schemas']['X']` ⇒ ⇒ ⇒ **消费者零改动** ⇒ ⇒ ⇒ 用 `replace_all` 同文件同构替换。
⚠️ **先跑 `npm run typecheck`** 确认 23 条全部 TS 绿 ⇒ 有红的**逐条看**（多半是**必填集差异** ⇒ 归到 ③ 处理，**不许**改契约迁就前端）。

- [ ] **Step 3: ③ 45 条逐条核（B4-2）**

对每条 MANUAL，产出**三选一**的结论并写进 `pcs-frontend/docs/handwritten-types-verdicts.md`（**逐条** ⇒ 45 行 ⇒ 表头：`类型名 | 文件 | 原因 | 结论 | 依据`）：

| 结论 | 含义 | 动作 |
|---|---|---|
| **MIG** | 手写类型应改为契约派生 | 改成 `export type X = components['schemas']['X']` ⇒ **可能需要先补契约字段**（⇒ 回 4a/4b 补 ⇒ **记进台账**）|
| **FIX** | 手写类型**写错了**（字段名/必填集与契约不符）| 改手写类型对齐契约 ⇒ 消费方可能要跟着改 ⇒ **逐个消费方跑 typecheck** |
| **KEEP** | 契约**不该**有它（手写类型是**契约缺的**语义）| 登记理由 ⇒ **改契约**（⇒ 回 4a/4b 补）⇒ 或**明确保留手写**（棘轮基线里标 `KEEP` ⇒ **棘轮不许把它算进 MANUAL**）|

⚠️ **三类结论都要落表** ⇒ ⇒ ⇒ **KEEP 类不许悄悄留着当 MANUAL**（棘轮会一直红）⇒ ⇒ ⇒ 基线文件要支持 `KEEP` 档。
⚠️ **改契约 ⇒ 必须回 4a/4b 补 ⇒ 4c 的末尾要重滚基线 + 重生成 `api.d.ts`**。

- [ ] **Step 4: 改棘轮基线**

`scripts/handwritten-types-baseline.json` 把 85 降到**实际剩余数**（期望 0 + KEEP 数）⇒ ⇒ ⇒ **不许**手改数字骗过棘轮 ⇒ ⇒ ⇒ 用脚本的 `--write-baseline` 入口。

- [ ] **Step 5: 前端三闸 + 棘轮闸**

Run: `cd pcs-frontend && npm run typecheck` ⇒ 0
Run: `npm run lint` ⇒ 0
Run: `npm run test` ⇒ **≥ 上批 165 文件 / 1400 用例**（本批**只加不减**）
Run: `npm run api:audit-types` ⇒ **exit 0** 且 MANUAL 档 **0**

- [ ] **Step 6: Commit**

```bash
git add -A && git commit -m "feat(batch4c): 85 个同名手写类型迁契约（TODO-289 · MANUAL 45 → 0）"
```

---

## Task 4 · 子批 4d · PIPE_NET 完整版（`TODO-040`）

**Files**:
- Modify: `pcs-frontend/package.json`（加 `reactflow` + `dagre`）· `pcs-frontend/src/pages/pipe_net/PipeNetTopologyPage.tsx`（V1 手写 SVG → reactflow）
- Create: `pcs-frontend/src/pages/pipe_net/layout.ts`（dagre 布局）· `pcs-frontend/src/pages/pipe_net/cycleDetection.ts`（环路检测）· `pcs-frontend/src/pages/pipe_net/serialize.ts`（序列化往返）
- Test: `pcs-frontend/tests/pages/pipeNetTopology.test.tsx`（新）

**Interfaces**:
- 产出：`layout(nodes, edges) ⇒ 坐标` · `detectCycle(nodes, edges) ⇒ 环路径 | null` · `serialize(graph) ⇒ JSON` / `deserialize(json) ⇒ graph`。
- ⚠️ **现页 V1 是手写 SVG**（`PipeNetTopologyPage.tsx:8` 注释：「不引入 reactflow（依赖 ~200KB，留 PIPE_NET 完整版）」）⇒ ⇒ ⇒ 本子批**就是**来兑现这句话的。

- [ ] **Step 1: 写失败测试（纯函数）**

`tests/pages/pipeNetTopology.test.tsx`：
- `detectCycle`：菱形图（无环）⇒ `null`；带环图（a→b→c→a）⇒ 返回**含 3 节点的环路径**；
- `serialize`/`deserialize` 往返 ⇒ **深相等**；
- `layout`：给定节点边 ⇒ 每个节点**坐标有限**（非 NaN/Infinity）且**不重叠**（同一层 x 相同 / y 不同）。

Run: `npm run test -- tests/pages/pipeNetTopology.test.tsx` ⇒ Expected: **FAIL**（模块不存在）

- [ ] **Step 2: 装依赖**

Run: `cd pcs-frontend && npm i reactflow dagre && npm i -D @types/dagre`
⚠️ **版本**：reactflow v11（对应 React 18）⇒ ⇒ ⇒ 落地前**先查** reactflow 与 React 18 / antd 5 的兼容矩阵 ⇒ ⇒ ⇒ 装完**必须**跑 `npm run typecheck` + `npm run lint` + 全量 vitest ⇒ ⇒ ⇒ `npm audit` 条数**不许涨**（现 **21** ⇒ 涨了登记 `TODO-351` 的同款棘轮）。

- [ ] **Step 3: 实现三个纯函数**

`cycleDetection.ts`：DFS 三色标记 ⇒ 找环 ⇒ 返回路径数组（**不引第三方图算法库** ⇒ 依赖面最小）。
`layout.ts`：dagre `rankdir: 'LR'` ⇒ 节点坐标。
`serialize.ts`：`{nodes, edges}` ⇄ JSON（**字段名与后端 `topology_json` 对齐** ⇒ DICT-007 第五部分）。

- [ ] **Step 4: 页面改造**

`PipeNetTopologyPage.tsx`：用 reactflow 渲染 + dagre 布局 + 环路段**高亮** + 序列化导出/导入按钮。
⚠️ **保留现有 V1 的业务逻辑**（数据来源 / 现有校验）⇒ ⇒ ⇒ 只换**渲染与拓扑能力** ⇒ ⇒ ⇒ 不要顺手改别的。

- [ ] **Step 5: 前端三闸 + 浏览器回归**

Run: `npm run typecheck` / `npm run lint` / `npm run test` ⇒ 0 / 0 / ≥165 文件
浏览器（`CI=1 ~/.claude/skills/gstack/browse/dist/browse`）：`/pipe-line` 路由**渲染出拓扑图**（节点数 ≥ 1）· 控制台**无** error ⇒ ⇒ ⇒ **截图对比**（改前 vs 改后，报告里贴两条路径）。

- [ ] **Step 6: Commit**

```bash
git add -A && git commit -m "feat(batch4d): PIPE_NET 完整版（reactflow + dagre + 环路检测 + 序列化）（TODO-040）"
```

---

## Task 5 · 批末闸门 + 台账留痕（**每个子批跑一遍**）

- [x] **Step 1: 五条车道（逐条列名 + 跑没跑 + 多少 passed + skip 数）**

`bash scripts/pytest_default.sh`（默认 · 唯一入口）· `bash scripts/pytest_pg.sh`（PG）· `bash scripts/pytest_e2e.sh`（E2E）· `uv run pytest -m visual`（视觉）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` 库）
⚠️ **PG 与 E2E 绝不并发**；⚠️ 默认车道**必须写 skip 数**并与上批（**394**）对比 ⇒ 涨了**必须解释**（不许抬预算了当没事）。

- [x] **Step 2: 11 条仓内闸门（逐条 exit 0）**

`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` · `check_sast.py` · `scan_image_vulns.py`（两镜像；worker 加 `--system-only`）· `check_base_image_pin.py` · `check_alert_rules.sh` · `check_openapi_payload_coverage.py`（后端 venv 解释器）· `check_migration_idempotency.py`（**带 `pcs-backend/` 前缀**）。

- [x] **Step 3: 两库 `alembic check`（独立进程 + 直查库）**

一库一进程 ⇒ exit **255** 是失败 ⇒ **直查 `alembic_version`**（`p10_030` → 本批的新 revision）⇒ ⇒ ⇒ **两个库都要跑**（别拿一个库的 exit 0 推另一个）。

- [x] **Step 4: 前端三闸 + 契约门 + 两个棘轮**

`npm run typecheck` · `npm run lint` · `npm run test`（≥ 上批）· `npm run api:check`（契约漂移）· `npm run api:audit-types`（棘轮）· `check_openapi_payload_coverage.py`（裸字段棘轮 ≤ 71）。

- [x] **Step 5: 台账留痕**

闭 `TODO-039` / `TODO-026` / `TODO-289` / `TODO-040` ⇒ 正文搬 `docs/archives/TODOS-closed.md` ⇒ 新登记残留 ⇒ `python3 scripts/slim_todos.py --write` ⇒ `python3 scripts/check_todo_ledger.py` exit 0。

- [x] **Step 6: QA 报告 + Commit（不 push）**

`.gstack/qa-reports/qa-report-pcs-frontend-2026-12-1?-batch4.md`（**车道逐条数字 / 闸门逐条 exit / 两库证据 / 浏览器 / 残留 / 计划偏离**）
```bash
git add -A && git commit -m "chore(batch4): 批末闸门结论 + 台账闭 4 条（TODO-039/026/289/040）"
```
⚠️ **不 push**。

### ⚠️ Task 5 在**子批 4a** 的实际结论（2026-12-19）

Task 5 的措辞是「**每个子批跑一遍**」⇒ ⇒ ⇒ 4a 跑完了全部 6 个 Step，但**结论与草图有出入**：

| # | 出入 | 事实 |
|---|---|---|
| 1 | **Step 5 说的「闭 4 条」在 4a 做不到** | 4a 只碰 `TODO-039` 的**后端载荷债** ⇒ ⇒ ⇒ **A6 簇未做 ⇒ `TODO-039` 不闭**（`TODO-355`）⇒ ⇒ ⇒ `TODO-026`/`289`/`040` 分属 4b/4c/4d ⇒ ⇒ ⇒ **4a 一条不闭** ⇒ 台账**还开 40 / 已闭 291** |
| 2 | **QA 报告路径** | 实际落 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4a.md`（草图写的是 `pcs-frontend-…` ⇒ **4a 是后端批** ⇒ 改名）|
| 3 | **commit message** | 实际 `feat(batch4a): 补后端载荷 schema（TODO-039 · 裸字段 71 → 50）` ⇒ **不是**草图的 `chore(batch4): … 闭 4 条`（因为**一条没闭**）|
| 4 | **前端 vitest 首轮红 1 条** | `ProjectTemplatePage` RF-6 ⇒ ⇒ ⇒ 归因实验（**同一棵树 3 红后 2 绿** + 外部 `bun` 常驻 140% CPU）⇒ ⇒ ⇒ **坐实负载型 flake** ⇒ ⇒ ⇒ **不放宽任何超时** ⇒ ⇒ ⇒ 最终跑**绿** ⇒ 证据回写 `TODO-347` |

---

## Review Focus（**规格暗示、但没有一条测试覆盖** ⇒ 逐条落到所属 Task）

1. **存量行**（`data_sheet_json` 之前就有的结果行）⇒ 读时**不能崩**、不能编造历史（= NULL）⇒ ⇒ ⇒ Task 2 Step 3/4。
2. **`data_sheet_json` 的键集与 DICT-007 章节**不一致时**先改规格还是先改代码** ⇒ ⇒ ⇒ Task 2 Step 8 的 NOTE。
3. **前端把 `p_mpa` 当 Pa 传**（单位错、TS 照样绿）⇒ ⇒ ⇒ Task 1 的 schema 必须带**单位**（`description` 写 Pa/MPa）⇒ ⇒ ⇒ Task 1 Step 2。
4. **`api:audit-types` 的 MANUAL 档**被人工改成 0 而实际还有 ⇒ ⇒ ⇒ Task 3 Step 4（用 `--write-baseline`，不许手改数字）。
5. **reactflow 引入把 `npm audit` 条数抬高** ⇒ ⇒ ⇒ Task 4 Step 2。
6. **环路检测漏判自环 / 二元环** ⇒ ⇒ ⇒ Task 4 Step 1。
7. **`data_sheet_json` 让裸字段棘轮涨**（JSONB 容器列在 OpenAPI 里就是裸 object）⇒ ⇒ ⇒ Task 2 Step 8。
8. **4a 改契约后前端 `api.d.ts` 没重生成** ⇒ ⇒ ⇒ Task 1 Step 7。

---

## 尚未解决的问题

1. **`TODO-289` ③ 45 条的逐条结论依赖 4a/4b 的最终契约** ⇒ ⇒ ⇒ **4c 不能提前**（否则核两遍）。
2. **`TwoPhaseResult` / `ThermosiphonResult` 在 DICT-007 里没有对应章节** ⇒ ⇒ ⇒ **登记残留，不硬造**（Step 7）。
3. **4b 的 `data_sheet_json` 具名 schema vs 豁免** ⇒ ⇒ ⇒ 本计划给的是「登记豁免 + NOTE」⇒ ⇒ ⇒ **若审阅觉得该上具名 schema**，那是 4b Step 8 的一个改动点。
4. **批 3 遗留**（`TODO-350`~`354`）与批 2 遗留（`TODO-306` / `301`③ / `341` / `338` / `346` / `348` / `347`）**都不在本批** ⇒ ⇒ ⇒ 仍在台账里。
5. **总纲的「8 个端点」「68 个同名类型」两个数已过期**（实测 52 端点 / 85 类型）⇒ ⇒ ⇒ 本批收口时**订正总纲**（改总纲文件里的数字 ⇒ 不改 `spec/`）。
