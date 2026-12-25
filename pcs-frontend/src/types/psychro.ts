/**
 * PSYCHRO 模块类型（P6-2 frontend / Task 27）。
 *
 * SPEC §3.2.5（V1.3 P6-2 闭环后追加）+ 后端 OpenAPI（commit 9218ff4）：
 * - 6 calc：
 *   - POST /api/v1/psychro/humidity-ratio → HumidityRatioResponse 200
 *     （ASHRAE RP-1845 / CoolProp；湿度比 W kg/kg dry air）
 *   - POST /api/v1/psychro/dew-point → DewPointResponse 200
 *     （露点温度 °C；chedl_wrapper 返回 K，本响应减 273.15）
 *   - POST /api/v1/psychro/wet-bulb → WetBulbResponse 200
 *     （湿球温度 °C；等焓饱和温度近似）
 *   - POST /api/v1/psychro/enthalpy → EnthalpyResponse 200
 *     （比焓 kJ/kg dry air；chedl_wrapper 返回 J/kg，本响应 ÷1000）
 *   - POST /api/v1/psychro/specific-volume → SpecificVolumeResponse 200
 *     （比容 m³/kg dry air）
 *   - POST /api/v1/psychro/cooling-coil → CoolingCoilResponse 200
 *     （ASHRAE Handbook Fundamentals 2021 §1.2 显热/潜热拆分）
 * - CRUD /api/v1/psychro/results：
 *   - POST → PsychroResultResponse 201
 *   - GET → PsychroResultListResponse 200
 *   - GET /{record_id} → PsychroResultResponse 200
 *   - PATCH /{record_id} → PsychroResultResponse 200
 *   - DELETE /{record_id} → 204
 *
 * 设计要点：
 * - 业务字段与后端 Pydantic schema 1:1（snake_case 字段名）
 * - 6 calc 公共请求基础字段：t_c / rh / p_pa（5 项 calc 共用单状态点）
 *   + cooling-coil 双状态点（t1_c/rh1 + t2_c/rh2）+ 风量 q_air_m3_s
 * - 公式溯源统一 `ASHRAE_RP-1845_CoolProp` / `ASHRAE_HF2021_§1.2`
 * - coolprop_version 溯源：service 层从 CoolProp.get_global_param_string("version")
 *   自动填入；payload 缺时兜底 "unknown"；record_hash 反射自动包含
 * - 12 业务字段（PsychroResult ORM 排除 PK + mixin）：
 *   coolprop_version + 7 result 字段（humidity_ratio_kg_kg / dew_point_c /
 *   wet_bulb_c / enthalpy_kj_kg / specific_volume_m3_kg / sensible_heat_kw /
 *   latent_heat_kw）+ input_json / output_json
 * - 6 calc_type × 各自 result 字段的 optional 标记：前端仅展示 calc_type
 *   对应字段；schema 不互斥但 UI 渲染逻辑互斥
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
 * - 错误码：PSYCHRO_INPUT_ERROR 422 / PSYCHRO_NOT_FOUND 404 /
 *         PSYCHRO_PERSIST_SIGN_STATUS_LOCKED 422 / PSYCHRO_PROJECT_MISMATCH 422
 *
 * @migrate-when: P6-3 regen + openapi-typescript 自动替换
 * @target: src/types/api.d.ts
 * @reason: 后端 OpenAPI 已定义 endpoint，但 api.d.ts regen 暂未触发；
 *         P6-2 frontend type 闭环需要手写类型过渡，待 V1.4 regen 替换。
 */


// ---------------------------------------------------------------------------
// 枚举 / 字面量
// ---------------------------------------------------------------------------

/** PSYCHRO 计算类型（PsychroResult.calc_type 取值）：HUMIDITY_RATIO / DEW_POINT / WET_BULB / ENTHALPY / SPECIFIC_VOLUME / COOLING_COIL（C-07 String(32) 锁定）。 */
export type PsychroCalcType =
  | 'HUMIDITY_RATIO'
  | 'DEW_POINT'
  | 'WET_BULB'
  | 'ENTHALPY'
  | 'SPECIFIC_VOLUME'
  | 'COOLING_COIL'
  | 'SATURATION_W_CALC';

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/humidity-ratio
// ---------------------------------------------------------------------------

/** POST /psychro/humidity-ratio 请求：干球温度 °C + 相对湿度 0~1 + 大气压力 Pa（默认 101325 海平面）。 */
export type HumidityRatioRequest = components['schemas']['HumidityRatioRequest'];

/** POST /psychro/humidity-ratio 响应：湿度比 kg/kg dry air + 公式溯源（ASHRAE_RP-1845_CoolProp）。 */
export type HumidityRatioResponse = components['schemas']['HumidityRatioResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/dew-point
// ---------------------------------------------------------------------------

/** POST /psychro/dew-point 请求：干球温度 °C + 相对湿度 0~1 + 大气压力 Pa（默认 101325）。 */
export type DewPointRequest = components['schemas']['DewPointRequest'];

/** POST /psychro/dew-point 响应：露点温度 °C（chedl_wrapper 返回 K，本响应减 273.15）+ 公式溯源。 */
export type DewPointResponse = components['schemas']['DewPointResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/wet-bulb
// ---------------------------------------------------------------------------

/** POST /psychro/wet-bulb 请求：干球温度 °C + 相对湿度 0~1 + 大气压力 Pa（默认 101325）。 */
export type WetBulbRequest = components['schemas']['WetBulbRequest'];

/** POST /psychro/wet-bulb 响应：湿球温度 °C（等焓饱和温度近似）+ 公式溯源。 */
export type WetBulbResponse = components['schemas']['WetBulbResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/enthalpy
// ---------------------------------------------------------------------------

/** POST /psychro/enthalpy 请求：干球温度 °C + 相对湿度 0~1 + 大气压力 Pa（默认 101325）。 */
export type EnthalpyRequest = components['schemas']['EnthalpyRequest'];

/** POST /psychro/enthalpy 响应：比焓 kJ/kg dry air（chedl_wrapper 返回 J/kg，本响应 ÷1000）+ 公式溯源。 */
export type EnthalpyResponse = components['schemas']['EnthalpyResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/specific-volume
// ---------------------------------------------------------------------------

/** POST /psychro/specific-volume 请求：干球温度 °C + 相对湿度 0~1 + 大气压力 Pa（默认 101325）。 */
export type SpecificVolumeRequest = components['schemas']['SpecificVolumeRequest'];

/** POST /psychro/specific-volume 响应：比容 m³/kg dry air + 公式溯源。 */
export type SpecificVolumeResponse = components['schemas']['SpecificVolumeResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/psychro/cooling-coil（ASHRAE Handbook Fundamentals 2021 §1.2）
// ---------------------------------------------------------------------------

/** POST /psychro/cooling-coil 请求：进/出口干球温度 + 进/出口相对湿度 + 大气压力 Pa + 体积风量 m³/s（双状态点拆分显热/潜热）。 */
export type CoolingCoilRequest = components['schemas']['CoolingCoilRequest'];

/** POST /psychro/cooling-coil 响应：显热 kW（m_dot × Q_sensible / 1000）+ 潜热 kW（m_dot × Q_latent / 1000）+ 公式溯源（ASHRAE_HF2021_§1.2）。 */
export type CoolingCoilResponse = components['schemas']['CoolingCoilResponse'];

// ---------------------------------------------------------------------------
// CRUD /api/v1/psychro/results
// ---------------------------------------------------------------------------

/** POST /psychro/results 请求体：溯源 + 隔离（mixin 必填）+ calc_type + sign_status + 12 业务字段（按 PsychroResult ORM 列名平铺；service ``**payload`` 喂给 ORM）。 */
export type PsychroResultCreateRequest = components['schemas']['PsychroResultCreateRequest'];

/** POST /psychro/results 响应（201）：PsychroResult 行（含 id / record_hash）。 */
export type PsychroResultResponse = components['schemas']['PsychroResultResponse'];

// ---------------------------------------------------------------------------
// 饱和水含量（C-17 / P6-4 T4；POST /psychro/saturation-water-content/calculate）
// api.d.ts 已 regen（P6-5+ G-08 baseline 滚动后），直接 re-export。
// ---------------------------------------------------------------------------

import type { components } from './api';

/** 饱和水含量请求：temperature_c + pressure_kpa + acidic_gas_composition? + units（METRIC/IMPERIAL）。 */
export type SaturationWaterContentRequest = components['schemas']['SaturationWaterContentRequest'];

/** 饱和水含量响应：3 单位水含量 + 越界 warning + ISO 18453 酸性气校正 + formula_ref。 */
export type SaturationWaterContentResponse = components['schemas']['SaturationWaterContentResponse'];
