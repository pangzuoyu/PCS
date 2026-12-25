/**
 * FLARE_SYS 模块类型（P6-2 frontend / Task 27）。
 *
 * SPEC §3.2.3（V1.3 P6-2 闭环后追加）+ 后端 OpenAPI：
 * - 5 calc（header_sizing / kod_sizing / stack_design / flare_tip + 早期合集）：
 *   - POST /api/v1/flare/header-sizing → HeaderSizingResponse 200（commit 8d82649 / 85c00da）
 *   - POST /api/v1/flare/kod-sizing → KodSizingResponse 200（commit 85c00da）
 *   - POST /api/v1/flare/stack-design → StackDesignResponse 200（commit ad7c436，
 *     合并 stack_height + radiation_check；前端按子结果区分渲染）
 *   - POST /api/v1/flare/tip → FlareTipResponse 200（commit ae089cf）
 * - CRUD /api/v1/flare/results（commit ae089cf）：
 *   - POST → FlareResultResponse 201
 *   - GET → FlareResultListResponse 200
 *   - GET /{record_id} → FlareResultResponse 200
 *   - PATCH /{record_id} → FlareResultResponse 200
 *   - DELETE /{record_id} → 204
 *
 * 设计要点：
 * - 业务字段与后端 Pydantic schema 1:1（snake_case 字段名）
 * - stack_design 端点合并输出 stack_height + radiation_check 两个子结果（前端展示分层）
 * - kod_sizing 端点合并输出 kod + water_seal 两个子结果
 * - FlareResultResponse `pass_` 字段：Pydantic 字段名 `pass_`（Python 保留字避让），
 *   序列化别名 `pass`（JSON wire 形态）。前端从 HTTP body 解析时 key 为 `pass`，
 *   使用 `Record<string, unknown>` 透传或 API 客户端层做映射。
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
 * - 错误码：FLARE_INPUT_ERROR 422 / FLARE_NOT_FOUND 404 /
 *         FLARE_PERSIST_SIGN_STATUS_LOCKED 422 / FLARE_PROJECT_MISMATCH 422
 *
 * @migrate-when: P6-3 regen + openapi-typescript 自动替换
 * @target: src/types/api.d.ts
 * @reason: 后端 OpenAPI 已定义 endpoint，但 api.d.ts regen 暂未触发；
 *         P6-2 frontend type 闭环需要手写类型过渡，待 V1.4 regen 替换。
 */

import type { components } from './api';


// ---------------------------------------------------------------------------
// 枚举 / 字面量
// ---------------------------------------------------------------------------

/** FLARE_SYS 计算类型（FlareSystemResult.calc_type 取值）：RELIEF_SUMMARY / HEADER_SIZING / KOD_SIZING / STACK_HEIGHT / RADIATION / FLARE_TIP（C-07 String(32) 锁定）。 */
export type FlareResultCalcType =
  | 'RELIEF_SUMMARY'
  | 'HEADER_SIZING'
  | 'KOD_SIZING'
  | 'STACK_HEIGHT'
  | 'RADIATION'
  | 'FLARE_TIP';

/** Pasquill-Gifford 大气稳定度等级（A–F；默认 D 中性，驱动 dispersion_factor）。 */
export type StabilityClass = 'A' | 'B' | 'C' | 'D' | 'E' | 'F';

// ---------------------------------------------------------------------------
// POST /api/v1/flare/header-sizing（API 521 §5.15.4）
// ---------------------------------------------------------------------------

/** POST /flare/header-sizing 请求：项目 ID + 标准 + 总泄放质量流量 + 管内平均温压 + 气体分子量/比热比 + 目标 Mach 数（默认 0.5 保守）。 */
export type HeaderSizingRequest = components['schemas']['HeaderSizingRequest'];

/** POST /flare/header-sizing 响应：总管直径/截面积/实际 Mach + 质量流速/气流速度 + 等温声速 + 气体密度 + 公式溯源 + project_id/standard 回显。 */
export type HeaderSizingResponse = components['schemas']['HeaderSizingResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/flare/kod-sizing（API 521 §5.15.3 Souders-Brown + §5.15.5 Water Seal）
// ---------------------------------------------------------------------------

/** POST /flare/kod-sizing 请求：项目 ID + 标准 + KOD 输入（蒸气/液滴流量密度 + Souders-Brown 系数）+ Water Seal 输入（总管/seal pot 压力 + 水密度 + 重力 + 安全系数 + 浪涌压力）。 */
export type KodSizingRequest = components['schemas']['KodSizingRequest'];

/** KOD 子结果（API 521 §5.15.3 Souders-Brown）：KOD 直径/面积 + 允许/实际蒸气速度 + 极限比（恒等 1.0）+ 公式溯源。 */
export type KodInfo = components['schemas']['KodInfo'];

/** Water Seal 子结果（API 521 §5.15.5）：最小/设计液封高度 + 有效压差 + 公式溯源。 */
export type WaterSealInfo = components['schemas']['WaterSealInfo'];

/** POST /flare/kod-sizing 响应：KOD 子结果 + Water Seal 子结果 + project_id/standard 回显 + 综合公式溯源（API_521_§5.15.3+§5.15.5）。 */
export type KodSizingResponse = components['schemas']['KodSizingResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/flare/stack-design（API 521 §7.4.2.2 + §7.4.2.3 + BEDD）
// ---------------------------------------------------------------------------

/** POST /flare/stack-design 请求：项目 ID + 标准 + Stack Height 输入（总热释放速率 MW + 稳定度等级 + 工程最小高度 + 风速）+ Radiation Check 输入（辐射热释放 + 受体距离 + 火焰长度/倾斜角 + BEDD 限值）。 */
export type StackDesignRequest = components['schemas']['StackDesignRequest'];

/** Stack Height 子结果（API 521 §7.4.2.2）：推荐火炬高度 + 有效高度（含 dispersion_factor）+ 浮升抬升 + Pasquill-Gifford 修正因子 + 公式溯源。 */
export type StackHeightInfo = components['schemas']['StackHeightInfo'];

/** Radiation Check 子结果（API 521 §7.4.2.3 + BEDD）：受体处辐射强度 W/m² 与 kW/m² + BEDD 合规布尔 + BEDD 限值 + 火焰中心高度 + 斜距 R + 公式溯源。 */
export type RadiationCheckInfo = components['schemas']['RadiationCheckInfo'];

/** POST /flare/stack-design 响应：Stack Height 子结果 + Radiation Check 子结果 + project_id/standard 回显 + 综合公式溯源（API_521_§7.4.2.2+§7.4.2.3）。 */
export type StackDesignResponse = components['schemas']['StackDesignResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/flare/tip（API 521 §5.15.6）
// ---------------------------------------------------------------------------

/** POST /flare/tip 请求：项目 ID + 标准 + 总管直径（来自 Task 20）+ 气体分子量/比热比 + 尖端温压 + 目标 Mach 数（默认 0.2 尖端亚音速）。 */
export type FlareTipRequest = components['schemas']['FlareTipRequest'];

/** POST /flare/tip 响应：尖端直径/面积/速度 + 实际 Mach + 等温声速 + 气体密度 + 质量流速 + 公式溯源（API_521_§5.15.6）+ project_id/standard 回显。 */
export type FlareTipResponse = components['schemas']['FlareTipResponse'];

// ---------------------------------------------------------------------------
// CRUD /api/v1/flare/results
// ---------------------------------------------------------------------------

/** POST /flare/results 请求体：溯源 + 隔离（mixin 必填）+ calc_type + sign_status + 18 业务字段（按 FlareSystemResult ORM 列名平铺；service ``**payload`` 喂给 ORM）。 */
export type FlareResultCreateRequest = components['schemas']['FlareResultCreateRequest'];


/** GET/POST /flare/results 单条响应（契约 FlareResultResponse）。 */
export type FlareResultResponse = components['schemas']['FlareResultResponse'];
