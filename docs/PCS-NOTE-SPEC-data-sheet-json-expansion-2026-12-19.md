# PCS-NOTE-SPEC · `data_sheet_json` 展开（批 4b · `TODO-026`）

> **本文件是 DICT-007 的**增补登记**，不是 DICT-007 原件。**
> `spec/PCS-DICT-007*.md` **一个字都没改**（改原件是禁区）⇒ 本文件是它的
> **落地映射 + 逐模块判定 + 差异说明**。

**日期**：2026-12-19 · **批次**：批 4b（`TODO-026` · 裁决 B4-3「先试点后铺开」）
**范围**：结果表的 `data_sheet_json` 列（**客户端透传容器** ⇒ 服务端**不组装**、只落库）

---

## 1. 语义（先钉死，否则后面全是误会）

| 事实 | 证据 |
|---|---|
| ① `data_sheet_json` 是**客户端透传容器** —— 客户端送什么，服务端**逐字**落什么 | 全仓唯一的既有实现（`cooling_tower_results.data_sheet_json`）是**逐字落库**（ORM → schema → 白名单 → API `model_dump`）⇒ **零处服务端组装器** |
| ② 因此本批的**形状** = **可空 JSONB 列 + 契约字段 + 白名单** | ⇒ **不做「服务端按 DICT 组装」**（那是另一个功能：会造值）⇒ **不在本批** |
| ③ 列**可空** ⇒ 存量行 = `NULL` = 「该行**没带**数据表」 | 存量行本来就没有「这张数据表」这个事实 ⇒ 硬填一个值就是**编造历史** |
| ④ 加列 ⇒ 存量行的 `record_hash` **过期** ⇒ 必须回填 | `compute_record_hash` 遍历**全部**列 ⇒ 载荷多了 `"data_sheet_json": None` ⇒ ⇒ ⇒ 首次 `STALE_RESOLVED` 会**误报** `hash_changed` ⇒ ⇒ ⇒ 回填脚本（**幂等** · `--dry-run`）|

---

## 2. 逐模块判定表

✅ = 本批做了（列 + 契约 + 透传）· ❌ = 残留（**不硬造**）+ 理由

| 模块 / 结果表 | 判定 | 结构名 | 顶层键 | 载体端点 | 理由 |
|---|---|---|---|---|---|
| FILTRATION `filtration_results` | ✅ | `filtration_data_sheet_json`（DICT §9.1）| 7 | `POST/PATCH /filtration/results` | DICT 有完整键集 + 有**结果行 CRUD** 载体 |
| COST_EST `cost_est_results` | ✅ | `cost_estimate_json`（SUP-014 §2.1）| 7 | `POST/PATCH /cost-est/results` | 同上 |
| SEP_EQUIP `sep_equip_results` | ✅ | `sep_equip_data_sheet_json`（DICT 第八部分）| 6 | `POST /sep-equip/calculate` | DICT 有键集 + calculate 载体 |
| VESSEL `vessel_results` | ✅ **4 变体** | `vessel_data_sheet_json`（§2.2）/ `tray_column_data_sheet_json`（§2.3）/ `spherical_tank_data_sheet_json`（§2.4）/ `reactor_data_sheet_json`（§2.5）| 9 / 15 / 8 / 9 | `POST /vessel/calculate` | DICT §2.1 设备类型枚举 → 结构映射 ⇒ 一列多结构 ⇒ 契约里是**并集** |
| RESTRICTION `restriction_results` | ✅ | `restriction_orifice_datasheet_json`（SUP-013 §2.1）| 7 | `POST /restriction/calculate` | SUP-013 有完整键集 + calculate 载体 |
| CV `cv_results` | ✅ | `valve_data_sheet_json`（SUP-004 §2.1）| 19 | `POST /cv/calculate` | SUP-004 有完整键集 + **叶子全是标量** ⇒ 可精确建模 |
| PUMP `pump_results` | ✅ | `turbine_data_sheet_json`（SUP-006 §2.1）| 18 | `POST /pump/calc-chain` | ALL-003 V3.3 §3.1 把**液力透平**数据表映射到 `pump_results` 这一列（DICT V3.0 §12.1 指同一份）|
| VESSEL 填料塔 `PACKED_COLUMN` | ❌ | （`packed_column_data_sheet_json`）| — | — | ⚠️ **§2.1 枚举里有，但 V2.0/V3.0 正文没有对应结构章节** ⇒ **枚举有、结构无** ⇒ 不硬造 ⇒ 下一批候选 |
| HEAT `heat_results` | ❌ | `ache_data_sheet_json`（DICT-005-SUP-002）| 12 / 13 | ❌ 无 | 结构**有**（DICT-007 §3.1 列 **12** 键 · SUP-002 §2.1 的完整 JSON **13** 键 —— 多一个 `sketch_ref` ⇒ 两处口径差 1 ⇒ 登记），但 heat **没有透传载体**：结果行写入只有 `POST /import-htri`（HTRI 文件 → 39 标量 + 3 JSONB 平铺列）与 `POST /{heat_id}/weight-estimate`（只写重量），**均不接收 `ache_data_sheet_json` 嵌套结构** ⇒ 加列前无载体把该结构送进契约 ⇒ 下一批候选 |
| FLASH `flash_results` | ❌ | — | — | — | DICT 第四部分 = 8 种 `calc_type` 的 `input_json`/`output_json`（**已在列**）⇒ 非数据表 |
| PIPE_NET `pipe_network_results` | ❌ | — | — | — | DICT 第五部分 = `topology_json` / `convergence_log_json` / `flow_distribution_json`（**已在列**）|
| FLARE_SYS `flare_system_results` | ❌ | — | — | — | DICT 第六部分 = `radiation_check_json`（**已在列**）|
| PSYCHRO `psychro_results` | ❌ | — | — | — | DICT 第七部分 = 6 种 `calc_type` 的 `input_json`/`output_json`（**已在列**）⇒ 非数据表 |
| OPEN_CHANNEL `open_channel_results` | ❌ | — | — | — | DICT 第八部分 = `cross_section_json`（**已在列**）|
| TWO_PHASE `two_phase_results` | ❌ | — | — | — | DICT-007 **无对应章节** ⇒ 无键清单 ⇒ 不硬造 |
| THERMOSIPHON `thermosiphon_circulation_results` | ❌ | — | — | — | DICT-007 **无对应章节** ⇒ 无键清单 ⇒ 不硬造 |
| PSV `psv_results` | ❌（下一批候选）| `psv_data_sheet_json`（DICT-009 第三部分）| 10 | 有 | 结构**有**（10 键）+ `psv_results` 有 `data_sheet_json`/`calc_sheet_json` 的**规格**（spec 紧凑字典）⇒ 但 **`TODO-026` 的 12 类里不含 PSV** ⇒ 本批不做 |
| COOLING_TOWER `cooling_tower_results` | ⏭️ 已有 | `cooling_tower_data_sheet_json`（SUP-012，14 子结构）| 14 | 有 | **既有实现**（本批的模板来源）⇒ 不动 |

---

## 3. 列名 ↔ 结构名（**一列多结构**）

⚠️ **列名统一 = `data_sheet_json`**（与既有 `cooling_tower_results` 同名）
⇒ ⇒ ⇒ **结构名 ≠ 列名** 是常态 ⇒ ⇒ ⇒ 契约里的**模型名**用**结构名**。

| 列 | 该列可承载的结构（ALL-003 V3.3 §3.1 的映射表）|
|---|---|
| `vessel_results.data_sheet_json` | `vessel_data_sheet_json`（卧/立）· `tray_column_data_sheet_json`（板式塔）· `spherical_tank_data_sheet_json`（球罐）· `reactor_data_sheet_json`（反应器）⇒ **4 个** |
| `cv_results.data_sheet_json` | `cv_design_condition_json` · `cv_batch_condition_table_json` · `cv_calc_spec_json` · `control_valve_spec_json` · `valve_data_sheet_json` ⇒ DICT §11.1 列了 **5 个**（本批只做**数据表**那一个）|
| `restriction_results.data_sheet_json` | `restriction_orifice_datasheet_json`（SUP-013）· `flowmeter_condition_table_json`（SUP-011）⇒ **2 个**（本批只做数据表那一个）|
| `pump_results.data_sheet_json` | `turbine_data_sheet_json`（液力透平 · SUP-006）|
| `sep_equip_results.data_sheet_json` | `venturi_scrubber_data_sheet_json`（SUP-013 §3.1，11 键）· 本批做的是 DICT 第八部分那 6 键版 ⇒ **2 个** ⇒ ⚠️ **两版键集不同**，登记在案 |
| `filtration_results.data_sheet_json` | `filter_data_sheet_json`（DICT-010）· 本批做的是 DICT §9.1 那 7 键版 ⇒ **2 个** ⇒ ⚠️ **两版键集不同**，登记在案 |

⚠️ **规格与本批的命名差异（**不改 `spec/`** ⇒ 只登记）**：

| 位置 | 写法 | 本批采用 | 处置 |
|---|---|---|---|
| `spec/schema_compact_dict.md` `restriction_results` | `orifice_datasheet_json` | `data_sheet_json` | **按 ALL-003 V3.3 §3.1**（列名 = `data_sheet_json`，结构名 = `restriction_orifice_datasheet_json`）⇒ 紧凑字典那处是**旧命名** ⇒ 登记差异 |
| `spec/schema_compact_dict.md` `cv_results` / `restriction_results` | `design_condition_json` / `calc_spec_json` / `control_valve_spec_json` | 本批**不加**这些列 | 它们是**别的结构**（设计条件表 / 规格书）⇒ 不属「数据表」⇒ 登记为后续候选 |
| `spec/schema_compact_dict.md` `heat_results` | `ache_data_sheet_json` | 本批**不加** | heat 无载体 ⇒ 见 §2 |

---

## 4. 叶子级建模：**只钉顶层键**（延后项 · 唯一例外 = CV）

⚠️ **本批只钉顶层键集**（DICT 的「顶层结构」JSON）⇒ 叶子多数留 `dict[str, Any] | None` / `list[Any] | None`。

| 档 | 模块 | 为什么 |
|---|---|---|
| **精确建模** | CV（`valve_data_sheet_json`）| SUP-004 §2.2 有**完整叶子类型表**（19 个顶层键 + 2 个嵌套对象）⇒ 逐叶子建模成本可控 |
| **只钉顶层** | FILTRATION / RESTRICTION / COST_EST / SEP_EQUIP / VESSEL / PUMP | DICT 的叶子表很长（FILTRATION §9.1 一张表 40+ 叶子）⇒ 逐叶子建模是**另一个工作量** ⇒ **延后项** |

⚠️ **枚举字段用 `str` 而非 `Literal`**（CV 的 `valve_type` / `flow_rating` / `end_connection` / `seat_leakage`）
⇒ ⇒ ⇒ 理由：这是**客户端透传容器** ⇒ 严格枚举会把客户端的合法新值挡在 422 门外
⇒ ⇒ ⇒ 允许值写进 `description`（SUP-004 §3.1~3.4）⇒ **前端可读、不拦客户端**。

---

## 5. 契约棘轮：**裸字段不涨**（实测）

⚠️ **实测（2026-12-19）**：`data_sheet_json: XxxDataSheet | None` 在 Pydantic v2 出 **`anyOf`**
⇒ ⇒ ⇒ `check_openapi_payload_coverage.py` 的 `_TYPED_KEYS`（含 `anyOf`）命中
⇒ ⇒ ⇒ **不计裸字段** ⇒ ⇒ ⇒ **裸字段棘轮不涨**（50 保持）⇒ ⇒ ⇒ **不需要豁免、不改闸**。

⚠️ **`vessel_results` 那一列是 4 个结构的并集** ⇒ 契约里是 `anyOf[4 个 $ref, null]`
⇒ ⇒ ⇒ 同样**不是裸**。

⚠️ **原草稿写「必须逐条登记豁免（该脚本的豁免机制）」—— 该脚本没有豁免机制** ⇒ 该句作废。

---

## 6. 已知副作用

| 副作用 | 处置 |
|---|---|
| 加列 ⇒ 存量行的 `record_hash` 过期 ⇒ 首次 `STALE_RESOLVED` 误报 `hash_changed` | 回填脚本 `scripts/backfill_data_sheet_json_record_hash.py`（**幂等** · `--dry-run`）⇒ 每个环境上线前跑一次（见 `docs/deploy-prerequisites.md`）|
| `vessel_results` / `cv_results` / `pump_results` 在 CIA 扫描集里 ⇒ 血缘基线也过期 ⇒ 首轮 CIA 扫描**误标 STALE** | 同一个回填脚本**一并刷新基线**（`change_diff_json["hash"]` + `change_diff_json["record_hash"]`）|
| 刷 `record_hash` ⇒ 客户端缓存的旧令牌失效 ⇒ 旧编辑表单保存时 409 `RECORD_EDIT_CONFLICT` | 刷新页面再编辑（与批 Q 的 `atmosphere_pa` 回填同性质）|
| `vessel_results` 一列 4 结构 ⇒ 客户端**填错变体**不会报错（透传容器的固有性质）| 结构名与设备类型的映射写在 §3 ⇒ 前端按设备类型选结构；Pydantic smart union 会挑**最匹配**的那个分支 ⇒ 落库内容仍逐字不变 |

---

## 7. 与 `TODO-026` 的关系（**批 4 收口 · 2026-12-19 关闭**）

`TODO-026` 原文 = **12 个**结果类仍是 `input_json`/`output_json` 纯容器
⇒ ⇒ ⇒ 本批做完 **7 个**（FILTRATION · COST_EST · SEP_EQUIP · VESSEL · RESTRICTION · CV · PUMP）
⇒ ⇒ ⇒ 其余 **8 个**逐条裁决：
- **5 个不做（已有等价列，重复造列无收益）**：FLASH · PIPE_NET · FLARE_SYS · PSYCHRO · OPEN_CHANNEL
  —— DICT 对应章节的数据表即其已在列的 `input_json`/`output_json`/`cross_section_json` 等。
- **2 个不做（无 DICT 章节 ⇒ 无键清单，不硬造）**：TWO_PHASE · THERMOSIPHON。
- **1 个不做（结构有但无透传载体）**：HEAT（`heat_results` 只由 `import-htri` 新建 /
  `weight-estimate` 更新现有列，两者均不接收 `ache_data_sheet_json` 结构；现有 `GET /heat/{id}`
  与报表数据源 `HEAT_RESULTS` 走的是 39 标量 + 3 JSONB 平铺列 ⇒ 换热器数据表可输出，
  但**不是** `data_sheet_json` 客户端透传容器）。

⇒ ⇒ ⇒ **`TODO-026` 关闭**（7 落地 + 8 裁决不做；将来若新增 HEAT 结果行写入端点，
再按 §2 的 `ache_data_sheet_json` 结构评估）。
⇒ ⇒ ⇒ 下一批候选 = **PSV**（结构有 · 不在原 12 类 · `DICT-009` 第三部分 · 10 键）。
