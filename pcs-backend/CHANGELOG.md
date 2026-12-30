# PCS Backend Changelog

记录 pcs-backend 服务层的破坏性变更与 API 演进。本文件是 backend 级变更账本，git-ignored 的 SDD ledger（`.superpowers/sdd/...`）记录实施细节。

---

## [Unreleased]

### Features

- **batch C calc API / 落库（批 C）**: 新增 6 个计算入口（`/api/v1/pipe-net/surge-pressure`、`/sep-equip/three-phase-separator`、`/cv/as-2360-limit`、`/cv/as-2360-sizing`、`/restriction/hem`、`/cool-tower/tower-curve`），每入口 `calculate` + `results`（POST 201 / GET 列表）共 18 端点，另加 `GET /pipe-net/surge-pressure/reference` 静态参考表；6 张结果表（迁移 `p10_045_batch_c_calc_results.py`，带 `record_hash`），经 `finalize_calc_record` 收口；`RECORD_TYPE_REGISTRY` 增 6 个入口。
- **pipe calc API / 落库（批 B）**: 新增 12 个管道扩展计算入口（`/api/v1/pipe/line-sizing`、`line-sizing/chain`、`eaton-holdup`、`cunliffe-slug-catcher`、`api14e-erosion-velocity`、`api14e-pressure-drop`、`salama-venkatesh-erosion`、`api14e-pipe-size`、`api14e-pipe-chain`、`beggs-brill`、`wall-thickness-seamless`、`wall-thickness-welded`），每入口 `calculate`（200 只算）+ `results`（POST 201 落库 / GET 列表）共 36 端点；12 张结果表（迁移 `p10_044_pipe_calc_results.py`，平铺 typed 列 + `input_json`/`output_json`），经 `finalize_calc_record` 收口；位号 `(project_id, tag_number)` 唯一，撞号 409 `PIPE_TAG_CONFLICT`；串联管线每段一行（`chain_tag`/`chain_index`，`tag_number = 用户位号-01/-02…`）；`RECORD_TYPE_REGISTRY` 增 12 个入口。
- **as1210_overpressure_service**: 加 `fire_case_standard: Literal["API_521", "AS_1210"]` 枚举（默认 `"API_521"`）；新增 `_resolve_fire_case_coefficient` helper 从 `compound_api521_thresholds` CONFIG 表（5 min TTL）读取 API 521 系数；AS 1210 path (a) 硬编码 7.2e4。**放弃 2.457 系数**（工艺室追溯来源不明）。OPEN-P6-6A-5 真正关闭。
- **flare results**: `POST /flare/results` 现支持 `calc_type=DISPERSION/NOISE`，扩散/噪声输入输出经 `input_json`/`output_json` 持久化，可直接走通用签审流程（无需迁移）。

### Fixes

- **cv_engine**: 液体 `_compute_Cv_liquid` 不再在 `choked` 时提前返回 `cavitation=False, flashing=False`，阻塞流下仍按原有 `Pv/P1`、`ΔP/P1` 判据输出空化/闪蒸；`choked` 与 `flashing` 可同时为真（`WS-CA-PR-028` 液体工况回归测试）。
- **cv 前端类型**: `DEFAULT_STANDARD_PROFILE_CODE` 由 `API-60534` 修正为 `IEC_60534`，与 `CvCalculateRequest` 默认值及 C-07 裁决一致。

### Breaking Changes

- **hydrate_inhibition_service**: 字段名 `hydrate_depression_c` → `hydrate_depression_f`（语义 Bug：原字段值实际是 °F，符合 Hammerschmidt 1934 论文 K °F scale convention）。新增派生字段 `hydrate_depression_c = _f × 5/9`。原字段值保留为 `hydrate_depression_c_legacy` deprecated 标记。OPEN-P6-6A-3 真正关闭。

  - 主输出：`hydrate_depression_f: float`（°F；Hammerschmidt 1934 Eq 直接输出）
  - 派生 °C：`hydrate_depression_c: float`（= `_f × 5/9`）
  - DEPRECATED：`hydrate_depression_c_legacy: float`（== `_f`，向后兼容旧调用方）
  - 受影响调用方：`HydrateInhibitionResult`（frozen dataclass）；迁移方式：把 `result.hydrate_depression_c` 改成 `result.hydrate_depression_f`（若需要 °C，改为 `result.hydrate_depression_c`）。

---