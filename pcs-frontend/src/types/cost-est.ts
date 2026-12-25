/**
 * COST_EST 前端 TypeScript 类型（P6-3 frontend / Task 37）。
 *
 * SPEC §3.2.8 + 后端 OpenAPI（Task 36 commit 5e14a3f）：
 * - 3 calc：POST /cost-est/{six-tenths-rule|cepci-adjustment|cost-correlation}/calculate
 * - CRUD /api/v1/cost-est/results：
 *   - POST → CostEstCreateRequest 201
 *   - GET → CostEstListResponse 200
 *   - GET /{result_id} → CostEstResultResponse 200
 *   - PATCH /{result_id} → CostEstUpdateRequest 200
 *   - DELETE /{result_id} → CostEstDeleteResponse 200
 *
 * 设计要点：
 * - 业务字段与后端 Pydantic schema 1:1（snake_case 字段名）
 * - CostEstBase 公共基础（estimated_cost + currency + cost_index_year 必填；
 *   base_cost / base_year / cepci_index_base / cepci_index_target / scaling_exponent /
 *   equipment_type / scale_parameter / correlation_source 可选）
 * - 3 calc 字段差异：
 *   - SixTenthsRuleCalcRequest: equipment_id + reference_cost + reference_cepci + target_cepci + scaling_exponent + estimated_cost
 *   - CepciAdjustmentCalcRequest: equipment_id + reference_cost + reference_cepci + target_cepci + estimated_cost
 *   - CostCorrelationCalcRequest: equipment_id + equipment_type + scale_parameter + correlation_source + estimated_cost
 * - CostEst 无 sign_status 列 → 不做"锁定态"门禁（区别于 filtration/open_channel）；
 *   所有状态可 PATCH（CostEstUpdateRequest 含全字段 optional）
 * - 物理删除（无 OBSOLETE 态）：CostEstResult 1:1 跟随 equipment；删除后 equipment 可重建 cost_est
 * - CostEstResultResponse 不含 sign_status / record_hash / updated_at（设计：无 sign_status、无 record_hash 反射）
 * - 设备类型枚举：TOWER / VESSEL / HEAT_EXCHANGER / PUMP / COMPRESSOR / PIPING
 * - Task 35 已落地 CostCorrelationLibrary CONFIG 表；本类型层仅透传，不涉及业务计算
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
 * - 错误码：COST_EST_INPUT_ERROR 422 / COST_EST_NOT_FOUND 404 /
 *         COST_EST_PROJECT_MISMATCH 422
 *
 * @migrate-when: P6-3 regen + openapi-typescript 自动替换
 * @target: src/types/api.d.ts
 * @reason: 后端 OpenAPI 已定义 endpoint，但 api.d.ts regen 暂未触发；
 *         P6-3 frontend type 闭环需要手写类型过渡，待 V1.4 regen 替换。
 */

import type { components } from './api';

// ---------------------------------------------------------------------------
// 枚举 / 字面量
// ---------------------------------------------------------------------------

/** COST_EST 设备类型枚举（CostCorrelation 计算维度）：TOWER 塔 / VESSEL 容器 / HEAT_EXCHANGER 换热器 / PUMP 泵 / COMPRESSOR 压缩机 / PIPING 管道。 */
export type EquipmentType = 'TOWER' | 'VESSEL' | 'HEAT_EXCHANGER' | 'PUMP' | 'COMPRESSOR' | 'PIPING';


// ---------------------------------------------------------------------------
// POST /api/v1/cost-est/six-tenths-rule/calculate
// ---------------------------------------------------------------------------

/** POST /cost-est/six-tenths-rule/calculate 请求：六十法则（C₂ = C₁ × (S₂/S₁)^n）+ CEPCI 调整。必填 5 字段。 */
export type SixTenthsRuleCalcRequest = components['schemas']['SixTenthsRuleCalcRequest'];

/** POST /cost-est/six-tenths-rule/calculate 响应：CostEstBase 镜像 + result_id + equipment_id + created_at（201）。 */
export type SixTenthsRuleCalcResponse = components['schemas']['SixTenthsRuleCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/cost-est/cepci-adjustment/calculate
// ---------------------------------------------------------------------------

/** POST /cost-est/cepci-adjustment/calculate 请求：纯 CEPCI 时间/通胀调整（C₂ = C₁ × CEPCI₂/CEPCI₁）。必填 5 字段（无 scaling_exponent）。 */
export type CepciAdjustmentCalcRequest = components['schemas']['CepciAdjustmentCalcRequest'];

/** POST /cost-est/cepci-adjustment/calculate 响应：CostEstBase 镜像（无必填 scaling_exponent）+ result_id + equipment_id + created_at（201）。 */
export type CepciAdjustmentCalcResponse = components['schemas']['CepciAdjustmentCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/cost-est/cost-correlation/calculate
// ---------------------------------------------------------------------------

/** POST /cost-est/cost-correlation/calculate 请求：关联式计算（C = a × S^b；a/b 来自 CostCorrelationLibrary CONFIG 表）。必填 5 字段。 */
export type CostCorrelationCalcRequest = components['schemas']['CostCorrelationCalcRequest'];

/** POST /cost-est/cost-correlation/calculate 响应：estimated_cost + currency + cost_index_year + base_cost + base_year + correlation_source + result_id + equipment_id + created_at（201）。 */
export type CostCorrelationCalcResponse = components['schemas']['CostCorrelationCalcResponse'];

// ---------------------------------------------------------------------------
// CRUD /api/v1/cost-est/results
// ---------------------------------------------------------------------------

/** POST /cost-est/results 请求体：必填 equipment_id + estimated_cost；其余 7 字段 optional。 */
export type CostEstCreateRequest = components['schemas']['CostEstCreateRequest'];

/** DELETE /cost-est/results/{result_id} 响应：物理删除（无 OBSOLETE 态）；含 result_id + equipment_id + deleted_at。 */
export type CostEstDeleteResponse = components['schemas']['CostEstDeleteResponse'];

/** GET/POST /cost-est/results 单条响应（契约 CostEstResultResponse）。 */
export type CostEstResultResponse = components['schemas']['CostEstResultResponse'];
