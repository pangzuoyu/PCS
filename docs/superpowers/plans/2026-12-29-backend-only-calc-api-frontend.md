# 后端-only 计算接 API + 落库 + 前端（三批）

## Context

- 起因：024 normal/thermal 结果要接到呼吸阀选型；盘点发现 **16 个模块 / 25 个入口只有后端、没有 HTTP 也没有前端**（flare 的 KOD/水封已有前端，除外）。
- 用户四条要求：① AS 1210 容量合并由用户在 UI 三选一；② 所需流量进结果；③ PSV 四个服务加前端；④ 盘出的非 PSV 模块接 API / 前端。
- 已裁决：**全部落库** · **分三批全做** · **每模块一页，同类可并入现有页** · AS 1210 **三选一 sizing / fire_case / 取大** · 表用**平铺 typed 列** · **按入口一表** · 管道 6 个**并入现有管道计算页** · 记录用**每模块 GET 列表 + 页内表格** · 位号**唯一 + UI 自动建议** · 串联管线**每行一条记录**。
- 上一版未决 1 / 2 / 3 / 4 / 6 **全部折入本批**；仅剩执行期待核实项与批间验收。
- 产出：**23 张结果表** + 迁移 + **69 个计算端点 + 1 个参考表端点** + 13 个前端页（PSV 4 · 管道 1 个 6-Tab 面板 · 其余 8）。

## 通用做法（每个入口照做一遍）

**服务层**：只在批 A 改（三个组合入口 + 三个结果字段 + `FireCaseResult.formula_ref` 类型注解），批 B/C 不动服务函数（补充派生值在端点/persist 层调既有辅助函数）。

**后端**
1. schema `app/schemas/<domain>.py`：`XRequest`（`BaseModel` + `ConfigDict(extra="forbid", protected_namespaces=())`，每字段 `Field(..., description=…)`，含 `project_id`）+ `XResponse`（手写镜像，字段名与 dataclass 1:1）。dict 字段写带类型的值（`dict[str, str]` / `dict[str, float]` / `dict[str, str | float | bool | None]`）—— `dict[str, Any]` 会被 OpenAPI 门禁记为裸字段（基线 27）。
2. ORM `app/models/calc.py`（照 `HeatingValueResult` :1205）：**每个入口一张表**，`class XResult(TaggedRecordMixin, RecordMixin, Base)`；`<x>_id` PK；`calc_type String(32)`；**入参与结果的标量字段各一列**（`Float`/`Boolean`/`String`/`Integer`，入参列 nullable）；非标量（`formula_ref` / `imperial_conversion` / `limits_checklist` / `warnings` / `instrument_spacing` / `fittings`）用 `JSONB`；另保留 `input_json` / `output_json` 完整快照；`__table_args__` = `Index(created_at)` + `UniqueConstraint(project_id, tag_number)`。`flow_pattern` 是真枚举（`Enum(FlowPattern, name="flow_pattern_enum", native_enum=True)`，迁移 `create_type=False`）。
3. 位号：`(project_id, tag_number)` 唯一。前端位号默认值 `<PREFIX>-001`（按已有列表顺延），后端撞号返回 409（`<DOMAIN>_TAG_CONFLICT`），不静默改号。串联管线每行位号 = 用户位号 + `-01`、`-02`…（`tag_number` 仍满足唯一）。
4. 迁移 `alembic/versions/p10_04{3,4,5}_*.py`（模板 `p10_040_heating_value_results.py`；当前 head `p10_042`），每批一个文件（批 A 5 表 / 批 B 12 表 / 批 C 6 表）。
5. persist `app/services/<domain>/<x>_persist.py`（照 `app/services/heating_value_persist_service.py:38-102`）：`add` → **`await session.flush()`** → `await finalize_calc_record(session, record, source_stream_ids=[], formula_version=…)` → commit → refresh。**不许**照 `restriction_persist.py:187`（自己算 hash）。
6. 每个入口 3 个端点，加到现有域 router：`POST /{prefix}/{calc}/calculate`（200 只算）· `POST /{prefix}/{calc}/results`（201 落库）· `GET /{prefix}/{calc}/results?project_id=&skip=&limit=`。每个都 `require_roles(user, "DESIGNER","PROCESS_CONTROLLER","SYSTEM_ADMIN")` + `await check_project_access_or_404(...)`（否则 `test_project_scope_forward_ratchet.py` 红）。实际前缀：`/psv` · `/pipe` · `/pipe-net` · `/sep-equip` · `/cv` · `/restriction` · `/cool-tower`。
7. `RECORD_TYPE_REGISTRY`（`app/services/calc_lineage.py:141-189`）每个入口加一个键 ⇒ 送审流转可用。

**前端**
1. `src/api/<domain>.ts` 三个函数；类型只用生成的 `components['schemas'][…]`。
2. 页面照 `src/pages/common/HeatingValuePage.tsx`：PageHeader 计算/保存/提交校审；`Row` → `Col span={10}` 输入 Card / `Col span={14}` 结果 Card；底部结果表格；`NumericCell` / `UnitLabel`；错误走 `extractPcsError`。同一模块多入口 ⇒ 输入 Card 内 Tabs（照 `FiltrationComputePage.tsx:306`，切 tab 清结果）。
3. `routeWrappers.tsx` + `App.tsx` + `MainLayout.tsx` 菜单（`group('工艺计算','calc',[…])`）；**不包** `RequireRole`。
4. `src/api/records.ts` 的 `RecordActionModule` 加模块名；mock 加 `src/mocks/domains/<domain>.ts` + `handlers.ts` + `tests/mocks/handlers.test.ts` 期望清单；页面测试 `tests/pages/<domain>/…`；`e2e/real_backend_route_sweep.spec.ts` 加路由。
5. `npm run api:gen`（`openapi.snapshot.json` + `src/types/api.d.ts` 入库）→ `npm run api:check`。

**每批同步的棘轮**：`tests/test_schema.py:108` 表数 112 → 117 / 129 / 135；`tests/architecture/test_p5_0_2_heat_extend.py:172` registry 27 → 32 / 44 / 50。

## 批 A · PSV 四个服务（5 表 / 15 端点 / 4 页）

**服务层**
- `breathing_valve_service.py`：`BreathingValveResult` 末尾加 `capacity_sufficient: bool = True`（回落 12" 时 False）、`required_inbreath_m3h` / `required_outbreath_m3h`（= 流量 × factor，默认 0.0）；新 `BreathingValveSelectionResult(venting, valve)` + `calc_breathing_valve_from_normal_venting(venting_input, P_design_pa)`（inbreath ← `total_normal_inbreathing_m3_h`，outbreath ← `total_normal_outbreathing_m3_h`，**factor 固定 1.0** 防双重放大）。
- `api2000_emergency_service.py`：新 `Api2000EmergencyWithAreaResult(wetted_area, relief)` + `calc_api2000_emergency_with_wetted_area(area_input, relief_input)`（`vessel_geometry` 非 None ⇒ `Api2000InputError`；用 `dataclasses.replace(relief_input, wetted_area_m2=area.wetted_area_m2)`）。端点请求里 `wetted_area` 块可选：有则走组合，无则走原函数。
- `as1210_overpressure_service.py`：新 `As1210OverpressureResult(relief, fire_case, capacity_basis, selected_capacity_kg_s)` + `calc_as1210_overpressure(relief_input, fire_input, capacity_basis)`；`capacity_basis: Literal["relief_sizing","fire_case","max"]`，取大 = `max(relief.required_relief_capacity_kg_s, fire_case.required_mass_flow_kg_s)`；两公式**不互相喂数据**。`FireCaseResult.formula_ref` 注解改 `dict[str, str | float | bool | None]`（值不变，避免裸字段）。
- `app/services/psv/__init__.py` 导出新名字；三个服务 docstring 与报告 `docs/reports/worley-standard-calculation-comparison-2026-12-28.md` 的「不接 API」措辞同步。

| 模块 | 入口 | 表 | 端点前缀 | 页 |
|---|---|---|---|---|
| breathing_valve | `calc_breathing_valve_from_normal_venting` | `breathing_valve_results` | `/psv/breathing-valve` | `pages/psv/BreathingValvePage.tsx` |
| api2000_normal_venting | `calc_api2000_normal_venting` | `api2000_normal_venting_results` | `/psv/api2000-normal-venting` | `pages/psv/Api2000NormalVentingPage.tsx`（Tab 1） |
| api2000_normal_venting | `calc_api2000_wetted_area` | `api2000_wetted_area_results` | `/psv/api2000-wetted-area` | 同上（Tab 2） |
| api2000_emergency | `calc_api2000_emergency_with_wetted_area` | `api2000_emergency_results` | `/psv/api2000-emergency` | `pages/psv/Api2000EmergencyPage.tsx` |
| as1210_overpressure | `calc_as1210_overpressure` | `as1210_overpressure_results`（relief_* 与 fire_case_* 列并存 + `capacity_basis` / `selected_capacity_kg_s`） | `/psv/as1210-overpressure` | `pages/psv/As1210OverpressurePage.tsx`（Radio 三选一 + 显示两个原始值与所选值） |

测试：`tests/services/psv/test_breathing_valve_selection.py`（024 锚点、无双重放大、12" 回落 `capacity_sufficient is False`、`required_*` 值）、`test_api2000_emergency_with_area.py`（`wetted_area_m2 ≈ 1148.6448139687682`、`Q_W ≈ 13955828.84`、互斥 422）、`test_as1210_overpressure_composite.py`（三 basis 各一条）+ `tests/api/v1/test_psv_calc_api.py`（照 `test_restriction_api.py`）。批 A 第一步先跑一条 `calc_fire_case(FireCaseInput())` 确认全零行为。

## 批 B · pipe 六个模块（12 表 / 36 端点 / 1 个面板）

| 入口 | 表 | 端点前缀 |
|---|---|---|
| `calc_line_sizing` | `line_sizing_results` | `/pipe/line-sizing` |
| `calc_linked_lines` | `linked_line_sizing_results`（`chain_index Integer`，每行一条） | `/pipe/line-sizing/chain` |
| `calc_eaton_holdup` | `eaton_holdup_results` | `/pipe/eaton-holdup` |
| `calc_cunliffe_slug_catcher` | `cunliffe_slug_catcher_results` | `/pipe/cunliffe-slug-catcher` |
| `calc_api14e_erosion_velocity` | `api14e_erosion_results` | `/pipe/api14e-erosion-velocity` |
| `calc_api14e_pressure_drop` | `api14e_pressure_drop_results` | `/pipe/api14e-pressure-drop` |
| `calc_salama_venkatesh_erosion_velocity` | `salama_venkatesh_erosion_results` | `/pipe/salama-venkatesh-erosion` |
| `calc_api14e_pipe_size` | `api14e_pipe_size_results` | `/pipe/api14e-pipe-size` |
| `calc_api14e_pipe_chain` | `api14e_pipe_chain_results` | `/pipe/api14e-pipe-chain` |
| `calc_beggs_brill_holdup` | `beggs_brill_holdup_results` | `/pipe/beggs-brill` |
| `calc_wall_thickness_seamless` | `wall_thickness_seamless_results` | `/pipe/wall-thickness-seamless` |
| `calc_wall_thickness_welded` | `wall_thickness_welded_results` | `/pipe/wall-thickness-welded` |

**折入的辅助函数**
- `calc_linked_lines`：端点同上（calculate 200 返回 `list[LineSizingResponse]`；results 201 一次写 N 行 → 每行 flush + `finalize_calc_record`；GET 列表按 `chain_tag` 归组展示）。
- `nominal_thickness` / `round_to_schedule`：不改服务；两个壁厚入口的 response/persist 增加 `t_nominal_mm`、`schedule` 字段（端点调 `nominal_thickness(t_calc, c_mm)`、`round_to_schedule(t_nom, DN_mm)`）。
- `get_allowable_stress`：**不新增端点**；壁厚页材料/温度输入旁「查许用应力」按钮调已有 `GET /api/v1/common/allowable-stress` 填 `S_MPa`。

前端：新建 `src/pages/pipe/PipeExtraPanel.tsx`（6 组 Tab：管线/ Eaton-Cunliffe / 两相冲刷 / 两相尺寸 / Beggs-Brill 持液率 / 壁厚；自带输入 Form + 结果 Card + 保存/列表，切换清结果，照 `FiltrationComputePage.tsx:306`），在 `PipeComputePage.tsx` 输入区挂一个「扩展计算」Tab —— 大文件只改几行。

## 批 C · 其余五个模块（6 表 / 18 端点 + 1 参考端点 / 6 页）

| 入口 | 表 | 端点前缀 | 页 |
|---|---|---|---|
| `calc_water_hammer_surge` | `surge_pressure_results` | `/pipe-net/surge-pressure` | `pages/pipe_net/SurgePressurePage.tsx` |
| `calc_three_phase_separator` | `three_phase_separator_results`（`instrument_spacing` JSONB） | `/sep-equip/three-phase-separator` | `pages/sep_equip/ThreePhaseSeparatorPage.tsx` |
| `calc_as_2360_1_1_limit` | `as_2360_limit_results` | `/cv/as-2360-limit` | `pages/cv/As2360Page.tsx`（Tab 1） |
| `calc_as_2360_1_1_sizing` | `as_2360_sizing_results` | `/cv/as-2360-sizing` | 同上（Tab 2） |
| `calc_restriction_hem` | `restriction_hem_results` | `/restriction/hem` | `pages/restriction/RestrictionPage.tsx`（Tab 3） |
| `calc_tower_curve_kav_l` | `tower_curve_results` | `/cool-tower/tower-curve` | `pages/cool_tower/TowerCurvePage.tsx` |

**折入的项**
- `calc_restriction_hem` 抛裸 `ValueError` ⇒ 在**端点/persist 层**转 422 `PcsError`；**不改服务函数**（`RestrictionEngine` 靠 `except ValueError` 吞它）。
- `lookup_surge_liquid_reference` / `lookup_surge_material_reference`：`GET /pipe-net/surge-pressure/reference` 返回 `SurgeReferenceResponse{liquids: [{liquid, bulk_modulus_mn_m2: list[float], density_kg_m3: list[float], sonic_velocity_m_s: list[float]}], materials: [{material, youngs_modulus_gn_m2: list[float], poisson_ratio: list[float]}]}`（两元素 `[min, max]` 区间）；浪涌页用下拉选择自动填密度/体积模量/管材参数。
- `restriction` 已有端点补前端：`pages/restriction/RestrictionPage.tsx` 三 Tab —— ①限制装置计算（`POST /restriction/calculate` 201 落库，需选 source stream，含 flash 结果）；②排污孔板 sizing（`POST /restriction/drain-orifice/size` 200 只算）；③HEM（新端点）。菜单加一项「限制装置」。
- flare 不动：`calc_kod` / `calc_water_seal` 已由 `POST /flare/kod-sizing` + `FlareComputePage` 的 KOD tab 覆盖。

## 每批验证（严格串行，不并发）

```bash
cd pcs-backend
uv run pytest tests/services/<域> tests/api/v1 -q
bash scripts/pytest_default.sh        # exit 0 且 skip ≤ 418（变多须解释）
bash scripts/pytest_pg.sh             # 与 E2E 互斥
bash scripts/pytest_e2e.sh
uv run pytest -m visual
# 迁移：pcs / pcs_test 各起独立进程 upgrade → current → check（exit 255 = 漂移）→ 直查库 alembic_version 与目标列
cd .. && bash pcs-backend/scripts/check_migration_idempotency.py
cd pcs-backend && uv run python scripts/export_openapi.py
cd .. && bash pcs-frontend/scripts/gen-api-types.sh && bash pcs-frontend/scripts/check-api-drift.sh
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py
cd .. && bash scripts/check_docs_complete.sh && python scripts/check_claude_md_gate_paths.py \
  && python scripts/check_claude_md_gate_semantics.py && python scripts/check_sast.py \
  && bash pcs-backend/scripts/check_alert_rules.sh
cd pcs-frontend && npm run typecheck && npm run lint && npm run test
# 浏览器：login 200 + 新页可达 + 控制台无 error（gstack-qa）
```

不 commit / push；不动样本 xls 与 `.tmp-psv.png`。

## 尚未解决

1. `calc_fire_case` 对全零 `FireCaseInput` 的行为未核实（批 A 第一步先跑一条）；全零时「取大」= sizing。
2. `tests/guard_matrix_*` 是否要求登记新端点未核实（批 A 执行时确认）。
3. 每批完成后需用户验收再开下一批（体量：批 A 5 表 / 15 端点；批 B 12 表 / 36 端点；批 C 6 表 / 19 端点）。
