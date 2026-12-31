/**
 * HEAT 模块类型（P5-4 frontend / Task 1）。
 *
 * SPEC §7.11.6（V1.3 P5-4 闭环后追加）+ 后端 OpenAPI（commit 96165e1）：
 * - POST /api/v1/heat/import-htri（multipart/form-data）→ ImportHtriResponse 201
 * - GET /api/v1/heat/{heat_id} → HeatResultResponse 200
 * - POST /api/v1/heat/{heat_id}/weight-estimate → WeightEstimateResponse 200
 *
 * 设计要点：
 * - 设计阶段单层（无 BASIC/DETAIL 分级；HeatResult ORM 无 design_stage 字段）
 * - 出口流 source_type=HEAT_CALCULATED + change_type=HEAT_EXCHANGE
 * - 9 段重量 segments（5 段壳体 + tube/baffle/channels + shell_total）
 * - input_json / output_json 双轨（output_json 含 total_weight_kg / weight_segments，P7 UTIL 消费）
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 psv / vessel 一致）
 * - 错误码：HEAT_INPUT_ERROR 422 / HEAT_NOT_FOUND 404 / HEAT_PROJECT_MISMATCH 422 /
 *         SIM_STREAM_NOT_FOUND 404
 *
 * @migrate-when: P5 全栈收口 + openapi-typescript regen 后
 * @target: src/types/api.d.ts
 * @reason: 后端 OpenAPI commit 96165e1 已定义 endpoint，但 api.d.ts 未 regen；
 *         P5-4 frontend 闭环需要类型对齐，临时手写类型待 V1.4 阶段 regen 替换。
 */

import type { components } from './api';

// ---------------------------------------------------------------------------
// 枚举 / 字面量
// ---------------------------------------------------------------------------

/** 换热器大类：管壳式 SHELL_TUBE / 空冷 AIR_COOL / 板式 PLATE（驱动 HeatResult 字段差异化）。 */
export type ExchangerCategory = 'SHELL_TUBE' | 'AIR_COOL' | 'PLATE';

/** TEMA 代号（6 类管壳式）：BEM / AEM / AEL / NEN / BEM_FIXED / AEM_U_TUBE（前端管板型式）。 */
export type TemaType =
  | 'BEM'
  | 'AEM'
  | 'AEL'
  | 'NEN'
  | 'BEM_FIXED'
  | 'AEM_U_TUBE';

/** 设备材料：碳钢 carbon_steel / SS304 / SS316 / SS316L（重量估算密度因子 dispatch）。 */
export type Material = 'carbon_steel' | 'SS304' | 'SS316' | 'SS316L';

// ---------------------------------------------------------------------------
// POST /api/v1/heat/import-htri 输入（multipart/form-data）
// ---------------------------------------------------------------------------
// Form 字段：file (UploadFile .txt, required) + project_id + workspace_id +
//           equipment_no + tag_number + exchanger_category + equipment_name?
//           + source_stream_id?

// ---------------------------------------------------------------------------
// POST /api/v1/heat/import-htri 输出（201）
// ---------------------------------------------------------------------------

/** POST /heat/import-htri 响应：calc_id + 类型 + record_hash + 项目 ID + 设备号/名 + 业务 tag + 换热器类别 + 热负荷 W + HTRI output 摘录 + 出口流 ID/名（OPEN-7 补足免 get() roundtrip）。 */
export type ImportHtriResponse = components['schemas']['ImportHtriResponse'];

// ---------------------------------------------------------------------------
// GET /api/v1/heat/{heat_id} 输出（200）
// ---------------------------------------------------------------------------

/** GET /heat/{heat_id} 响应：完整 HeatResult 字段（calc_id + 类型 + 项目/工作区 + 业务 tag + 设备号/名 + 类别 + 热负荷 W + record_hash + input/output 双 JSON）。 */
export type HeatResultResponse = components['schemas']['HeatResultResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/heat/{heat_id}/weight-estimate 输入
// ---------------------------------------------------------------------------
// WeightEstimateRequest（19 字段 TEMA 9th 几何参数）

/** POST /heat/{heat_id}/weight-estimate 入参：TEMA 型式 + 壳体几何（ID/长/厚）+ 头/法兰/接管/鞍座/管束/折流板可选字段（共 19 字段，TEMA 9th 几何参数）。 */
export type WeightEstimateRequest = components['schemas']['WeightEstimateRequest'];

// ---------------------------------------------------------------------------
// POST /api/v1/heat/{heat_id}/weight-estimate 输出（200）
// ---------------------------------------------------------------------------

/** 重量估算单段响应：段重 kg + 公式引用 standard/version/clause（9 段 × 1 公式引用，组成 segments dict）。 */
export type WeightSegmentResponse = components['schemas']['WeightSegmentResponse'];

/** POST /heat/{heat_id}/weight-estimate 响应：calc_id + 总重 kg + 壳体 5 段累加 + 9 段明细（壳+管+折+通道）+ 顶层公式引用 + 刷新 record_hash + output_json（OPEN-7 免 get() roundtrip）。 */
export type WeightEstimateResponse = components['schemas']['WeightEstimateResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/heat/calculate（换热器工艺计算，含空冷器）
// ---------------------------------------------------------------------------

/** 计算方法：LMTD / EPSILON_NTU / RATING。 */
export type HeatCalcMethod = components['schemas']['HeatCalcRequest']['method'];

/** 流动布置：counterflow / parallel / shell_and_tube / air_cooler。 */
export type HeatArrangement = components['schemas']['HeatCalcRequest']['arrangement'];

/** 单侧物流参数（质量流量/比热/密度/粘度/导热系数/污垢热阻）。 */
export type HeatSideInput = components['schemas']['HeatSideSchema'];

/** 管壳式几何参数（SI 单位）。 */
export type HeatGeometryInput = components['schemas']['HeatGeometrySchema'];

/** 空冷器翅片管束几何参数；热工艺流体走管程，冷侧为空气。 */
export type HeatAirCoolerGeometryInput = components['schemas']['HeatAirCoolerGeometrySchema'];

/** 空冷器空气侧传热关联式。 */
export type HeatAirSideCorrelation =
  components['schemas']['HeatAirCoolerGeometrySchema']['air_side_correlation'];

