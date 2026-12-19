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
- Modify: `pcs-backend/app/models/calc.py`（试点 4 个结果类加 `data_sheet_json: JSONB`）
- Create: `pcs-backend/app/schemas/data_sheet.py`（**具名** Pydantic 模型 · 每模块一个）
- Create: `pcs-backend/alembic/versions/p10_031_add_data_sheet_json.py`（**幂等**）
- Modify: 各模块的 schema + service（透传 `data_sheet_json`）
- Test: `pcs-backend/tests/models/test_data_sheet_json.py`（新）

**Interfaces**:
- 产出：每个结果类的 `data_sheet_json` 顶层键 = DICT-007 该模块的**子结构名清单**（见下表）⇒ 契约里是**具名模型**。
- 消费：子批 4c（契约新增字段 ⇒ 库存重算）。

- [x] **Step 1: 定试点类清单（B4-3）** ✅ **已核（2026-12-19）· 清单已改**

**原清单（5 类）作废** —— 三条事实推翻它：

| 事实 | 证据 |
|---|---|
| ① `data_sheet_json` **服务端无人组装** —— 冷却塔那列是**客户端透传**（ORM `:1064` → schema `:332/369/438` → 白名单 `:156/221` → API `:317-326` `model_dump` 逐字落库）⇒ 模板 = **可空 JSONB 列 + 契约字段 + 白名单**，不是 builder | 全仓 grep `data_sheet_json` 仅 9 处，**零处赋值** |
| ② DICT-007 **只对 9 个模块**定义了数据表章节 ⇒ **其余模块无键清单 ⇒ 不硬造** | `spec/PCS-DICT-007：…V3.0.整合版.md` §1.2（9 模块）+ §1.3（6 个「已平铺」模块）+ SUP-004/006/013/014 + DICT-009 |
| ③ **有数据表章节** ≠ **能落地** —— 还要有**结果行读写 API** 才能把字段送进契约 | 只有 `cool_tower`/`filtration`/`cost_est`/`flare`/`psychro`/`open_channel` 有 `POST /results`（`grep '"/results' app/api/v1/*.py`）|

⇒ **试点 4 类**（条件 = ① 有 DICT 数据表章节 **且** ② 有 API 载体）：

| 类 | 表 | DICT-007 出处 | 顶层键 | API 载体 |
|---|---|---|---|---|
| `FiltrationResult` | `filtration_results` | §9.1（第十部分）| `general`/`process_conditions`/`construction`/`screen_mesh_table`/`nozzles`/`materials`/`notes`（7）| `POST/PATCH /filtration/results` ✔ |
| `CostEstResult` | `cost_est_results` | SUP-014 §2.1 | `metadata`/`cost_summary`/`cost_categories`/`risk_factors`/`monte_carlo_results`/`contingency_recommendation`/`validation_checks`（7）| `POST/PATCH /cost-est/results` ✔ |
| `SepEquipResult` | `sep_equip_results` | 第八部分 | `equip_type`/`dimensions`/`efficiency_pct`/`pressure_drop_kpa`/`cut_diameter_micron`/`method`（6）| `POST /sep-equip/calculate`（随请求带入）|
| `VesselResult` | `vessel_results` | 第二部分 §2.2 | `general`/`process_design`/`mechanical_design`/`materials`/`fabrication_inspection`/`weights`/`nozzles`/`remarks`/`sketch_ref`（**9**）| `POST /vessel/calculate`（随请求带入）|

⚠️ **`VesselResult` 的 §2.2 只覆盖卧式/立式容器** —— 板式塔/填料塔/球罐/反应器 4 个变体（§2.3~2.5）**结构不同** ⇒ 试点只做 §2.2，变体留铺开批。

**残留判定（不硬造 · 逐条给理由）** ⇒ 落 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`：

| 模块 | 判定 | 理由 |
|---|---|---|
| `OpenChannelResult` | 残留 | DICT 第八部分的数据表**已以 `cross_section_json` 列存在** ⇒ 重复造列 |
| `PsychroResult` | 残留 | 第七部分 = 6 种 `calc_type` 的 `input_json`/`output_json`（已在列）⇒ 非数据表 |
| `PipeNetworkResult` | 残留 | 第五部分 = `topology_json`/`convergence_log_json`/`flow_distribution_json` 三列（已在列）|
| `FlareSystemResult` | 残留 | 第六部分 = `radiation_check_json`（已在列）|
| `FlashResult` | 残留 | 第四部分 = 8 种 `calc_type` 的 input/output（已在列）⇒ 无数据表章节 |
| `HeatResult` | 残留 | 第三部分有 ACHE 数据表（12 键）但 **`spec/` 里只有键名没有叶子字段** ⇒ 且 heat 无结果行 API ⇒ 本批不做 |
| `TwoPhaseResult` / `ThermosiphonCirculationResult` | 残留 | DICT-007 **无对应章节** ⇒ 无键清单 ⇒ 不硬造 |

⚠️ 类名以 ORM 为准：**`ThermosiphonCirculationResult`**（不是 `ThermosiphonResult`）· `VesselResult` / `SepEquipResult` / `FiltrationResult` / `CostEstResult` 均在 `app/models/calc.py`。

- [x] **Step 2: 写失败测试**

`pcs-backend/tests/models/test_data_sheet_json.py`：
- 试点 4 类各一例：建/算一条记录（带 `data_sheet_json`）⇒ 断言落库后 **顶层键集合 == Step 1 清单的键集合**（不多不少）∧ **值逐字往返**（透传语义）；
- 断言 `data_sheet_json` 是 **JSONB** 且**可空**（存量行 = NULL ⇒ 不编历史）；
- 断言**不带**该字段时落库为 NULL（默认路径零行为变化）。

⚠️ **加断言 ORM↔迁移注释逐字一致**（`alembic check` **不比注释** ⇒ 只能手核）。

Run: `uv run pytest tests/models/test_data_sheet_json.py -v` ⇒ Expected: **FAIL**（列还没有）

- [x] **Step 3: 加列（ORM + 幂等迁移）**

`app/models/calc.py` 试点 4 类各加（**同名同型** ⇒ 跨表一致）：
```python
data_sheet_json: Mapped[dict | None] = mapped_column(
    JSONB, comment="PCS-DICT-007 <章节> 的数据表子结构（见 docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md）",
)
```
迁移 `alembic/versions/p10_031_add_data_sheet_json.py`（`down_revision = "p10_030"`）：**只加列**（`postgresql.JSONB` + nullable）⇒ 幂等 ⇒ ⇒ ⇒ **不改已有列** ⇒ ⇒ ⇒ **存量行 = NULL**。

⚠️ **改 `alembic/versions/*` ⇒ 必须手动核对 ORM 列同步**（4 个表 × 1 列 ⇒ 逐个核）。

⚠️ **加列 ⇒ 存量行的 `record_hash` 过期 ⇒ ⇒ ⇒ 必须回填（脚本）**：
`compute_record_hash`（`app/services/calc_lineage.py`）遍历**全部**列
⇒ 加列 ⇒ 哈希载荷多了 `"data_sheet_json": None` ⇒ ⇒ ⇒ 存量行首次
`STALE_RESOLVED` 会**误报** `hash_changed`。
⚠️ **`vessel_results` 还有第二处影响**：`VesselResult` 在 CIA 扫描集里
（`app/services/cia_engine.py::_CIA_SCAN_CLASSES`）⇒ ⇒ ⇒ 比对基准
`data_lineage.change_diff_json["hash"]`（= `_compute_hash(record)`，含全部非
PK 列）⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 基准也过期 ⇒ ⇒ ⇒ **回填脚本一并刷新基线**
（否则首轮 CIA 扫描会把存量行**误标 STALE**）。
⇒ ⇒ ⇒ 脚本 `pcs-backend/scripts/backfill_data_sheet_json_record_hash.py`
（**幂等** · `--dry-run` · 口令只从 `.env` 的 `DATABASE_URL` 读）。
⚠️ **迁移里不能 import app 代码** ⇒ ⇒ ⇒ 回填**只能**放脚本。

- [x] **Step 4: 透传 `data_sheet_json`（不是「服务端算」）**

⚠️ **已核（Step 1 事实①）：服务端无人组装数据表** ⇒ ⇒ ⇒ 试点**照冷却塔透传**：
- **有结果行 CRUD 的 2 类**（`FiltrationResult` / `CostEstResult`）⇒ `Create`/`Update`/**Response** 三个 schema 各加一个字段 + service 白名单各加一项 ⇒ ⇒ ⇒ **逐字往返**。
- **只有 calculate 端点的 2 类**（`SepEquipResult` / `VesselResult`）⇒ **calculate 请求体**加该字段 ⇒ service 落库 ⇒ 与同表 `input_json`/`output_json` 同为「写多读少」（它们的 calculate 响应也不回显容器 ⇒ 一致，不新造例外）。
- ⚠️ **平铺字段不删**（双轨 ⇒ 与冷却塔同形）· ⚠️ **不做「服务端按 DICT 组装」** ⇒ 那是另一个功能（需逐模块设计 + 会造值）⇒ **不在本批**。

- [x] **Step 5: 试点闸门（先别铺开）** ✅ **2026-12-19 全绿**

**试点闸门实测（2026-12-19）**：

| 项 | 结果 |
|---|---|
| `uv run pytest tests/models/test_data_sheet_json.py -v` | **PASS** |
| 默认车道 `bash scripts/pytest_default.sh` | **exit 0** ⇒ `8129 passed, 394 skipped`（4a 基线 8100/394 ⇒ **+29 passed** · **skip 未变** ⇒ 加覆盖非退化）|
| `pcs` 库 `alembic check` | **exit 0** ⇒ `p10_031 (head)` |
| `pcs_test` 库（**独立进程**）`upgrade` + `check` | **exit 0** ⇒ `p10_031 (head)` |
| **直查库**（不信命令输出）| `alembic_version = p10_031` · 4 张试点表 `data_sheet_json` 均 **JSONB · nullable=YES** · 注释逐字一致 |

⚠️ **直查库脚本一度报「3 张表缺列」** —— 那是**预期**（`restriction_results` / `cv_results` / `pump_results` 属**铺开批** `p10_032` ⇒ 试点状态本就没有）⇒ ⇒ ⇒ 该脚本按 7 张表全查 ⇒ 铺开后复跑才应全绿。

Run: `uv run pytest tests/models/test_data_sheet_json.py -v` ⇒ **PASS**
Run: `cd pcs-backend && uv run alembic check` ⇒ exit 0（**在本库**）
Run: 独立进程再跑 `pcs_test` ⇒ exit 0 + **直查 `alembic_version` 真的变了**
Run: `cd pcs-backend && bash scripts/check_migration_idempotency.py` ⇒ exit 0

- [x] **Step 6: Commit（试点）** ✅ `41bad92b`

```bash
git add -A && git commit -m "feat(batch4b): 4 个结果类试点 data_sheet_json（TODO-026 · B4-3）"
```

- [x] **Step 7: 铺开剩余 3 类 + VESSEL 变体**

试点绿灯后，把同一模板套到**仍有 DICT 数据表章节**的模块：

| 类 | DICT 出处 | 顶层键 | API 载体 |
|---|---|---|---|
| `RestrictionResult` | SUP-013 §2.1 | `general`/`process_conditions`/`orifice_plate`/`meter_run`/`options`/`purchase`/`notes`（7）| `POST /restriction/calculate` |
| `CvResult` | SUP-004 §2.1 | 19 键（`item_no`…`data_source`）| `POST /cv/calculate` |
| `PumpResult` | **SUP-006 §2.1** | **18 键**（结构名 `turbine_data_sheet_json` · 液力透平）| `POST /pump/calc-chain` |

⚠️ **`VesselResult` 的 4 个变体**（§2.3 板式塔 / §2.4 球罐 / §2.5 反应器 / 填料塔）⇒ 各自一个具名模型 ⇒ 契约里是**并集**。
⚠️ **`PsvResult`**（DICT-009 第三部分 · 10 键）⇒ **不在 TODO-026 的 12 类里** ⇒ 本批不做，NOTE 里登记为「下一批候选」。
⚠️ 残留模块（Step 1 的表）⇒ **不硬造** ⇒ NOTE 里逐条写理由。

- [x] **Step 8: 契约 + SPEC 修订登记**

#### ⚠️ 铺开批（Step 7~8）实际落地与计划草图的差异（2026-12-19）

| # | 计划草图 | 实际落地 | 理由 |
|---|---|---|---|
| 1 | `PumpResult` = SUP-006 **§12.1** · **17 键** | **§2.1** · **18 键** · 结构名 `turbine_data_sheet_json`（液力透平）| SUP-006 的数据表章节在 **§2.1**；DICT V3.0 §12.1 指**同一份**（ALL-003 V3.3 §3.1 的映射表：`pcs_pump` 行的 `turbine_data_sheet_json` → `pump_results.data_sheet_json`）⇒ 键数逐个数 = **18** |
| 2 | `VesselResult` 变体 = §2.3 / §2.4 / §2.5 / 填料塔（**4 个**）| §2.3 板式塔（15）· §2.4 球罐（8）· §2.5 反应器（9）—— **3 个变体 + §2.2 本体 = 4 个并集分支**；**填料塔不建模** | DICT-007 §2.1 的设备类型枚举**有** `PACKED_COLUMN`，但 V2.0/V3.0 **正文没有对应结构章节** ⇒ ⇒ ⇒ **枚举有、结构无** ⇒ 不硬造（登记在 NOTE §2）|
| 3 | `VesselResult` §2.2 = 8 键 | **9 键** | 逐个核对 DICT-007 第二部分 §2.2 的顶层结构清单 |
| 4 | 「顶层键 = 7 / 19 / 18」等数字**写在 Step 7 草图里** | **以 DICT 原件逐个数 + 测试钉死** | 计划草图的数字**未经核对** ⇒ ⇒ ⇒ 契约层测试对 10 个模型逐个断言「顶层键集合 == 清单」⇒ ⇒ ⇒ 数字错 ⇒ 测试红 |
| 5 | 「叶子级建模延后（除 CV）」 | 同上，但 **CV 的 2 个嵌套对象**（`ValveDesignPressureTemp` / `ValveMaterials`）也**精确建模**了 | SUP-004 §2.2 有完整叶子类型表 ⇒ ⇒ ⇒ 顺带把 2 个嵌套对象建成具名模型 |
| 6 | `VesselDataSheet`（单一模型）| `VesselDataSheetAny`（**4 分支并集**）| 一列可承载 4 个结构 ⇒ ⇒ ⇒ 契约里是 `anyOf[4 个 $ref, null]` ⇒ ⇒ ⇒ **不是裸字段**（棘轮不涨）|

#### 铺开批闸门实测（2026-12-19）

| 项 | 结果 |
|---|---|
| `uv run pytest tests/models/test_data_sheet_json.py -q` | **58 passed** |
| `pcs` 库 `alembic upgrade head` → `current` → `check` | `p10_032 (head)` · **exit 0** |
| `pcs_test` 库（**独立进程**）→ `current` → `check` | `p10_032 (head)` · **exit 0** |
| **直查库**（两库各一次）| `alembic_version = p10_032` · **7 张表**的 `data_sheet_json` 均 **JSONB · nullable=YES** · 注释逐字一致 |
| 契约生成物 | `openapi.json` 462 → **470 schemas**（+8 具名模型）· 裸字段 **50 → 50**（`anyOf` ⇒ 不计裸 ⇒ **棘轮不涨**）|


契约：新增**具名** Pydantic 模型（`app/schemas/data_sheet.py` · 每模块一个）⇒ 字段类型 = `XxxDataSheet | None` ⇒ OpenAPI 里是 `$ref` ⇒ ⇒ ⇒ **不是裸字段**。
⚠️ **实测（2026-12-19）**：`dict | None` 在 Pydantic v2 出 `anyOf` ⇒ 闸的 `_TYPED_KEYS` 命中 ⇒ **也算非裸** ⇒ ⇒ ⇒ **裸字段棘轮不涨**（50 保持）⇒ ⇒ ⇒ **不需要豁免**、**不改闸**（原草稿写「必须逐条登记豁免（该脚本的豁免机制）」—— **该脚本没有豁免机制**，该句作废）。
⚠️ 模型叶子：CV 的 19 个叶子**全是标量**（SUP-004 §2.2 有类型表）⇒ 精确建模；FILTRATION/RESTRICTION/COST_EST/VESSEL 的叶子是**子对象/数组**（DICT 有完整字段表）⇒ 本批只钉**顶层键**，叶子用 `dict[str, Any] | None` / `list[...] | None` ⇒ **叶子级精确建模登记为延后项**。
SPEC：出 `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`（**不改 DICT-007 原件**）⇒ 含：① 逐模块判定表（做了 / 残留 + 理由）② 列名与结构名的对应（`data_sheet_json` 列 ↔ `xxx_data_sheet_json` **结构名**，DICT-007 §2.1 枚举映射证明「一列多结构」）③ 叶子级建模延后说明。

- [x] **Step 9: 滚基线 + 重生成 + 全量闸门 + Commit** ✅ **2026-12-19**

结果：五车道全绿（默认 **8160 passed / 394 skipped**）· 11 闸 exit 0 · 两库 `p10_032` 直查一致 ·
前端 165 文件 / 1400 用例 · 浏览器 56 路由 0 console error · QA 报告
`.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4b.md` · `TODO-026` 不闭（7 做 / 8 残留）。

---

## Task 3 · 子批 4c · 85 个同名手写类型迁契约（`TODO-289`）

**Files**:
- Modify: `pcs-frontend/src/types/{cost-est,checklist,psychro,open-channel,filtration,flare,cool_tower,heat,records,workspace}.ts`
- Create: `pcs-frontend/docs/handwritten-types-verdicts.md`（**③ 45 条的逐条结论清单** · 落仓内 ⇒ B4-2）
- Modify: `pcs-frontend/scripts/handwritten-types-baseline.json`（棘轮下调）

**Interfaces**:
- 消费：子批 4a/4b 的最终契约形状 ⇒ ⇒ ⇒ **4c 必须在 4a/4b 之后**。
- 产出：`DEAD` 0（已 0）· `REEXPORT` 23 → 全部改成契约派生 · `CONTRACT` 17（已 17）· `MANUAL` 45 → **0**。

- [x] **Step 1: 跑库存拿基线** ✅ **2026-12-19**

Run: `cd pcs-frontend && npm run api:audit-types`
Expected: exit 0；输出**当前分档**（4a/4b 改完契约后会变 ⇒ **以这次为准**）。
实测分档：**85 = 0 DEAD · 23 REEXPORT · 17 CONTRACT · 45 MANUAL**（与清理计划一致）。

- [x] **Step 2: ② 23 条 REEXPORT 机械改** ✅ **2026-12-19**

每条改成 `export type X = components['schemas']['X']` ⇒ ⇒ ⇒ **消费者零改动** ⇒ ⇒ ⇒ 用 `replace_all` 同文件同构替换。
⚠️ **先跑 `npm run typecheck`** 确认 23 条全部 TS 绿 ⇒ 有红的**逐条看**（多半是**必填集差异** ⇒ 归到 ③ 处理，**不许**改契约迁就前端）。
实际：23 条与 45 条一并由 `/tmp/convert_4c.mjs` 机械改（每文件补 `import type { components } from './api'`）⇒ 无 REEXPORT 残留。

- [x] **Step 3: ③ 45 条逐条核（B4-2）** ✅ **2026-12-19**

对每条 MANUAL，产出**三选一**的结论并写进 `pcs-frontend/docs/handwritten-types-verdicts.md`（**逐条** ⇒ 45 行 ⇒ 表头：`类型名 | 文件 | 原因 | 结论 | 依据`）：

| 结论 | 含义 | 动作 |
|---|---|---|
| **MIG** | 手写类型应改为契约派生 | 改成 `export type X = components['schemas']['X']` ⇒ **可能需要先补契约字段**（⇒ 回 4a/4b 补 ⇒ **记进台账**）|
| **FIX** | 手写类型**写错了**（字段名/必填集与契约不符）| 改手写类型对齐契约 ⇒ 消费方可能要跟着改 ⇒ **逐个消费方跑 typecheck** |
| **KEEP** | 契约**不该**有它（手写类型是**契约缺的**语义）| 登记理由 ⇒ **改契约**（⇒ 回 4a/4b 补）⇒ 或**明确保留手写**（棘轮基线里标 `KEEP` ⇒ **棘轮不许把它算进 MANUAL**）|

⚠️ **三类结论都要落表** ⇒ ⇒ ⇒ **KEEP 类不许悄悄留着当 MANUAL**（棘轮会一直红）⇒ ⇒ ⇒ 基线文件要支持 `KEEP` 档。
⚠️ **改契约 ⇒ 必须回 4a/4b 补 ⇒ 4c 的末尾要重滚基线 + 重生成 `api.d.ts`**。

实测结论：**45 条 = MIG 44 · FIX 1 · KEEP 0**（`pcs-frontend/docs/handwritten-types-verdicts.md` 逐行 45 行 + 依据）。
唯一 FIX = `FlareResultCreateRequest`（手写 `pass_` vs 契约 `pass`；无消费方读 `pass_`）⇒ 无 `KEEP` ⇒ **契约零改动、无需回 4a/4b**。
顺带清 3 个孤儿基类（`CostEstBase` / `OpenChannelBase` / `FiltrationBase`）+ 5 个未用 import。
消费方小修：`HeatComputePage.tsx`（`WeightSegments` 索引签名 `unknown` 加运行期守卫 · `duty` 可空用 `!= null`）· `tests/api/heat_api.test.ts`（`WeightEstimateRequest` 补全 21 字段：`defaultNonNullable` 让缺省字段在 TS 里必需）。
类型测试同步：`handwritten_types_verdict.test.ts` 变异目标 `REEXPORT` → `CONTRACT`；`no_handwritten_result_types.test.ts` `SAME_NAME_BASELINE` 57 → **0**、`ALLOWED_EXCEPTIONS` 清空。

- [x] **Step 4: 改棘轮基线** ✅ **2026-12-19**

`scripts/handwritten-types-baseline.json` 把 85 降到**实际剩余数**（期望 0 + KEEP 数）⇒ ⇒ ⇒ **不许**手改数字骗过棘轮 ⇒ ⇒ ⇒ 用脚本的 `--write-baseline` 入口。
实际：`npm run api:audit-types -- --write-baseline` ⇒ 清单仍 **85 个名字**（inventory 也收契约派生类型）但 **tiers 全为 `CONTRACT`**、MANUAL 0、REEXPORT 0 ⇒ 棘轮通过（见下方 4c 结论差异 #1）。

- [x] **Step 5: 前端三闸 + 棘轮闸** ✅ **2026-12-19**

Run: `cd pcs-frontend && npm run typecheck` ⇒ 0（clean）
Run: `npm run lint` ⇒ 0（clean）
Run: `npm run test` ⇒ **165 文件 / 1400 用例**（唯一失败 = 已知负载型 flake `ProjectTemplatePage` RF-6，单跑 9/9 绿 ⇒ 见下方 4c 结论差异 #2）
Run: `npm run api:audit-types` ⇒ **exit 0** 且 MANUAL 档 **0**
另跑：`npm run api:check` ⇒ exit 0（snapshot 与 `openapi.json` 一致）· `tests/types` 4 文件 33 用例全绿。

- [x] **Step 6: Commit** ✅ **2026-12-19**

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

- [x] **Step 1: 写失败测试（纯函数）** ✅ **2026-12-19**

`tests/pages/pipeNetTopology.test.tsx`：
- `detectCycle`：菱形图（无环）⇒ `null`；带环图（a→b→c→a）⇒ 返回**含 3 节点的环路径**；
- `serialize`/`deserialize` 往返 ⇒ **深相等**；
- `layout`：给定节点边 ⇒ 每个节点**坐标有限**（非 NaN/Infinity）且**不重叠**（同一层 x 相同 / y 不同）。

Run: `npm run test -- tests/pages/pipeNetTopology.test.tsx` ⇒ Expected: **FAIL**（模块不存在）

- [x] **Step 2: 装依赖** ✅ **2026-12-19**

Run: `cd pcs-frontend && npm i reactflow dagre && npm i -D @types/dagre`
⚠️ **版本**：reactflow v11（对应 React 18）⇒ ⇒ ⇒ 落地前**先查** reactflow 与 React 18 / antd 5 的兼容矩阵 ⇒ ⇒ ⇒ 装完**必须**跑 `npm run typecheck` + `npm run lint` + 全量 vitest ⇒ ⇒ ⇒ `npm audit` 条数**不许涨**（现 **21** ⇒ 涨了登记 `TODO-351` 的同款棘轮）。

- [x] **Step 3: 实现三个纯函数** ✅ **2026-12-19**

`cycleDetection.ts`：DFS 三色标记 ⇒ 找环 ⇒ 返回路径数组（**不引第三方图算法库** ⇒ 依赖面最小）。
`layout.ts`：dagre `rankdir: 'LR'` ⇒ 节点坐标。
`serialize.ts`：`{nodes, edges}` ⇄ JSON（**字段名与后端 `topology_json` 对齐** ⇒ DICT-007 第五部分）。

- [x] **Step 4: 页面改造** ✅ **2026-12-19**

`PipeNetTopologyPage.tsx`：用 reactflow 渲染 + dagre 布局 + 环路段**高亮** + 序列化导出/导入按钮。
⚠️ **保留现有 V1 的业务逻辑**（数据来源 / 现有校验）⇒ ⇒ ⇒ 只换**渲染与拓扑能力** ⇒ ⇒ ⇒ 不要顺手改别的。

- [x] **Step 5: 前端三闸 + 浏览器回归** ✅ **2026-12-19**

Run: `npm run typecheck` / `npm run lint` / `npm run test` ⇒ 0 / 0 / ≥165 文件
浏览器（`CI=1 ~/.claude/skills/gstack/browse/dist/browse`）：`/pipe-line` 路由**渲染出拓扑图**（节点数 ≥ 1）· 控制台**无** error ⇒ ⇒ ⇒ **截图对比**（改前 vs 改后，报告里贴两条路径）。

- [x] **Step 6: Commit** ✅ **2026-12-19**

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

### ⚠️ Task 5 在**子批 4b** 的实际结论（2026-12-19）

| # | 出入 | 事实 |
|---|---|---|
| 1 | **Step 5 说的「闭 4 条」在 4b 做不到** | `TODO-026` 只做了 **7/12 类** ⇒ **不闭**（8 残留：HEAT 缺载体 · 5 个重复 · 2 个无 DICT 章节）⇒ 台账还开 40 / 已闭 291 |
| 2 | **QA 报告路径** | `.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4b.md`（4b 是后端批）|
| 3 | **commit message** | `feat(batch4b): 铺开 3 类 + VESSEL 变体 data_sheet_json（TODO-026）` ⇒ **不是**草图 `chore(batch4): … 闭 4 条` |
| 4 | **Step 4 草图写「裸字段棘轮 ≤ 71」** | 实际基线 4a 已降到 **50** ⇒ 4b 保持 **50 ≤ 50**（`anyOf` 不计裸）|
| 5 | **Test 2 Step 7 写「加豁免」** | 无豁免机制且不需要 ⇒ 见差异表第 6 行 |
| 6 | **无 API 层 HTTP 测试**断言请求体 → 落库透传 | 往返测试走 service 层（与试点同形）⇒ 登记在 QA 报告 §10 |

### ⚠️ Task 5 在**子批 4c** 的实际结论（2026-12-19）

| # | 出入 | 事实 |
|---|---|---|
| 1 | **Step 4 说「把 85 降到实际剩余数（期望 0 + KEEP 数）」** | `--write-baseline` 仍写 **85 个名字**（`collectInventory()` 也收契约派生类型）⇒ 但 tiers **全部 `CONTRACT`**、MANUAL **0**、REEXPORT **0** ⇒ 棘轮通过；**不手改基线数字** |
| 2 | **Step 5 说「≥ 165 文件 / 1400 用例」** | 全量 vitest 两次均 **1 failed / 1399 passed（165 文件 · 1400 用例）** —— 唯一失败 = **已知负载型 flake** `tests/pages/config/ProjectTemplatePage.test.tsx` RF-6（`TODO-347`）⇒ 单跑 **9/9 绿**；**不放宽超时** · 与 4c 改动无关（4c 只改 `src/types/*` + `HeatComputePage` + 类型测试）⇒ `tests/types` 4 文件 33 用例全绿 |
| 3 | **Step 3 说「KEEP 或 FIX 可能牵出契约改动」** | 45 条 = **MIG 44 · FIX 1 · KEEP 0** ⇒ 唯一 FIX `FlareResultCreateRequest`（`pass_` → `pass`，无消费方读 `pass_`）⇒ **契约零改动** ⇒ 无需回 4a/4b · 无需重生成 `api.d.ts`（`api:check` exit 0 已证）|
| 4 | **QA 报告路径** | `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch4c.md`（4c 是纯前端批）|
| 5 | **commit message** | 实际 `feat(batch4c): 85 个同名手写类型迁契约（TODO-289 · MANUAL 45 → 0）`（与 Step 6 一致）|
| 6 | **后端子批 − 本子批零后端改动** | 4c 只动 `pcs-frontend/` + `TODOS.md` + 计划 + NOTE（新 verdicts 文档）⇒ 后端五车道 / 两库 `alembic` 与 4b 批末同一后端树（4b 刚全绿）⇒ 本子批**不重复跑** · 只需跑文档/台账闸 + 前端闸 + 浏览器回归（QA 报告记「未跑 + 原因」）|
| 7 | **`TODO-289` 闭条第 3 步（B4-2 清单）** | 落仓内 `pcs-frontend/docs/handwritten-types-verdicts.md`（45 行 · `类型名 | 文件 | 原因（审计脚本） | 结论 | 依据`）⇒ 另 23 REEXPORT 机械改 + 17 CONTRACT 不动记录在文档头部 |

### ⚠️ Task 5 在**子批 4d** 的实际结论（2026-12-19）

| # | 出入 | 事实 |
|---|---|---|
| 1 | **Step 5 浏览器路由写 `/pipe-line`** | 实际路由 = **`/pipe-net`**；且 `routeWrappers.PipeNetRoute` 传**空图** ⇒ 初始态显示 `无节点`（与 V1 一致）⇒ 浏览器里用新加的「导入」贴样例 JSON ⇒ **4 节点 / 3 边**渲染成功 · 环路样例 ⇒ 警告 `检测到环路 1 个：a → b → c` + 3 条环路边红色高亮 · 0 console error |
| 2 | **Step 3 写「字段名与后端 `topology_json` 对齐 ⇒ DICT-007 第五部分」** | DICT-007 PIPE_NET 在**第四部分**；其 `topology_json` 示例用 `pipes` + `pipe_id/from_node/to_node/length_m` ⇒ 而 V1 `PipeNetGraph` / `PipeNetSolveRequest` 契约用 **`edges`** + `edge_id/from_node_id/to_node_id` ⇒ `serialize` 按 V1/契约形状保持**无损往返**（未硬改字段名）|
| 3 | **Step 1 测试文件只写纯函数** | 实际纯函数 `tests/pages/pipeNetTopology.test.tsx` **12 例** + 既有页面测试补 **4 例**（环路警告/高亮 · 导出 JSON · 导入合法 · 导入非法）⇒ 共 **30 例** |
| 4 | **reactflow v11 jsdom 渲染** | jsdom 无布局/ResizeObserver/DOMMatrixReadOnly ⇒ `tests/setup.ts` 加 ResizeObserver stub（节点 160×48 · 容器 800×600 · 手柄 6×6 · **同步**回调）+ DOMMatrixReadOnly stub（`m22=1`）；未放宽任何断言 |
| 5 | **Step 2 依赖** | `reactflow@^11.11.4` + `dagre@^0.8.5` + `@types/dagre@^0.7.54`；`npm audit` 条数 **21 不变** |
| 6 | **全量 vitest** | 166 文件 / **1416 passed**（两轮均 exit 0）· `typecheck` 0 · `lint` 0 · `api:check` 0 · `api:audit-types` 0 |
| 7 | **后端子批 − 本子批零后端改动** | 4d 只动 `pcs-frontend/` + 计划 + 台账 ⇒ 后端树与 4c 批末一致 ⇒ 后端五车道 / 两库 `alembic` 沿用 4c 结论（QA 报告记「未重跑 + 原因」）；批末重跑文档/台账闸与仓内闸 |

### ⚠️ Task 6 · 批 4 残余清理（2026-12-19 · 收口）

用户裁决范围 = **批 4 全部残余**（不含批 2/3 遗留）；**无新增 TODO**。

| 项 | 结论 | 证据 |
|---|---|---|
| **A6 簇**（`TODO-355`） | ✅ 闭：新增 `app/schemas/calc_results.py` ⇒ 6 个 `result` 具名模型接入 pump / pipe / flash / psv / sep_equip / vessel ⇒ 裸字段 **50 → 38** | 契约测试纳入 A6 六 schema；`gate_08_openapi_contract.sh` exit 0；OpenAPI 三件产物重生成 |
| **路径订正** | 真正裸字段 = `POST /pipe/calc-chain` 的 `result`；`POST /pipe-net/solve` 的 `edge_flows` 早已类型化 | 已写入 `TODO-355` 归档正文与 `TODO-039` 进展 |
| **裸字段闸口径**（`TODO-356`） | ✅ 闭：`_has_typed_map`（具名 `additionalProperties` 不算裸）⇒ **38 → 32**；基线 `BASELINE_BARE_FIELDS = 32` | 实测 146/178（82.0%）· 490 schemas · 32 裸；单测覆盖类型化/无类型 map |
| **ORM 注解**（`TODO-357`） | ✅ 闭：`PipeClass.sch_series_json: Mapped[dict[str, str]]` + `TestSchSeriesAnnotation` | 三处 fixture list → dict |
| **RF-6 flake**（`TODO-347`） | ✅ 闭：先 `waitFor` footer 的「确定」按钮挂载再点击（**不放宽超时**） | 全量 vitest **166 文件 / 1416 passed** 两轮 exit 0 |
| **`TODO-026`** | ✅ 闭：7 落地 + 8 裁决不做（5 等价列 · 2 无 DICT 章节 · 1 HEAT 无透传载体） | NOTE §2/§7；HEAT 口径订正为「有结果行写入但无 `ache_data_sheet_json` 透传载体；`GET /heat/{id}` 与报表 `HEAT_RESULTS` 仍可输出数据表」 |
| **`TODO-039`** | ✅ 闭：残余 32 → 0 裸字段（27 个 `dict[str, JsonValue]` + 5 个具体值 map + `ValidationError.ctx` 后处理）；基线 **32 → 0**；实测 178/178（100.0%）· 491 schemas · 0 裸 | 逐字段回归测试；契约三件产物重生成；台账归档 |
| **台账** | 还开 **32** / 已闭 **299** / 归档正文 **274** | `slim_todos.py --write` + `check_todo_ledger.py` exit 0 |

**验证摘要**：后端五车道逐条绿（默认 8169 passed / skip 394 = 预算 · PG 66 · E2E 56 · pcs_test 104 · visual 4）；
11 条仓内闸门 exit 0；两库 `alembic check` 独立进程各 exit 0 + 直查 `alembic_version = p10_032`；
前端 typecheck / lint / vitest（166 文件 1416 用例）/ `api:check` / `api:audit-types`（MANUAL 0）全 exit 0；
浏览器 login 200 + mock 登录 → dashboard + 8 个相关路由可达 + 0 console error。
QA 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-19-batch4-cleanup.md`。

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

1. ~~**`TODO-039` 仍开**~~ ⇒ ✅ **已闭**（2026-12-19 · 残余 32 → 0；基线 0）。
2. **下一候选 `PsvResult`**：DICT-009 第三部分 · 10 键 · 有 `data_sheet_json` 规格（不在原 `TODO-026` 12 类里）。
3. **HEAT `ache_data_sheet_json`**：当前可经 `GET /heat/{id}` 与报表 `HEAT_RESULTS` 输出换热器数据表；若将来要 `data_sheet_json` 透传容器，需新增接收该结构的端点或给 `import-htri` 加可选字段后再评估。
4. **批 3 遗留**（`TODO-350`~`354`）与批 2 遗留（`TODO-306` / `301`③ / `341` / `338` / `346` / `348` 等）**都不在本批** ⇒ 仍在台账里（`TODO-347` 已闭）。
5. **总纲的两个过期数字已订正**：52 端点 / 85 类型（见总纲文件）。
