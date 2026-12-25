/**
 * FILTRATION 前端 TypeScript 类型（P6-3 frontend / Task 37）。
 *
 * SPEC §3.2.7 + 后端 OpenAPI（Task 34 commit 312e1b3 / Task 36 commit 5e14a3f）：
 * - 3 calc：POST /filtration/{ruth-constant-pressure|ruth-constant-rate|ergun}/calculate
 * - CRUD /api/v1/filtration/results：
 *   - POST → FiltrationCreateRequest 201
 *   - GET → FiltrationListResponse 200
 *   - GET /{result_id} → FiltrationResultResponse 200
 *   - PATCH /{result_id} → FiltrationUpdateRequest 200
 *   - DELETE /{result_id} → FiltrationDeleteResponse 200
 *
 * 设计要点：
 * - 业务字段与后端 Pydantic schema 1:1（snake_case 字段名）
 * - FiltrationBase 公共基础（4 必填 + 5 optional：media_type/area/cycle_time/pressure_drop +
 *   cake_resistance_alpha/specific_resistance_r0/permeability_k/porosity_eps/filter_velocity）
 * - 3 calc request 与 CreateRequest 共享 FiltrationBase 主体；
 *   calc request 多 project_id + workspace_id + tag_number 3 字段（Mixin 必填）
 * - 3 calc response 在 calc request 基础上 + result_id + record_hash + sign_status + created_at
 * - filter_type 字段为 RUTH_CONST_PRESSURE/RUTH_CONST_RATE/ERGUN_DEEP_BED
 *   （ResultResponse 中回显，CreateRequest 中必填）
 * - FiltrationUpdateRequest 为 partial update（所有字段 optional；service 层白名单校验）
 * - 软删除：tag_number 后缀加 `__OBSOLETE_<ts>`；sign_status 改为 OBSOLETE
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
 * - 错误码：FILTRATION_INPUT_ERROR 422 / FILTRATION_NOT_FOUND 404 /
 *         FILTRATION_PERSIST_SIGN_STATUS_LOCKED 422 / FILTRATION_PROJECT_MISMATCH 422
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

/** FILTRATION 计算类型：RUTH_CONST_PRESSURE / RUTH_CONST_RATE / ERGUN_DEEP_BED（与 OpenAPI 描述对齐）。 */
export type FilterType = 'RUTH_CONST_PRESSURE' | 'RUTH_CONST_RATE' | 'ERGUN_DEEP_BED';


// ---------------------------------------------------------------------------
// POST /api/v1/filtration/ruth-constant-pressure/calculate
// ---------------------------------------------------------------------------

/** POST /filtration/ruth-constant-pressure/calculate 请求：Ruth 恒压过滤方程（t/V = (μαc/2A²ΔP)V + μRm/AΔP）。 */
export type RuthConstantPressureCalcRequest = components['schemas']['RuthConstantPressureCalcRequest'];

/** POST /filtration/ruth-constant-pressure/calculate 响应：RuthConstantPressureCalcRequest + result_id + record_hash + sign_status + created_at。 */
export type RuthConstantPressureCalcResponse = components['schemas']['RuthConstantPressureCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/filtration/ruth-constant-rate/calculate
// ---------------------------------------------------------------------------

/** POST /filtration/ruth-constant-rate/calculate 请求：Ruth 恒速过滤方程（t/V = ...）。 */
export type RuthConstantRateCalcRequest = components['schemas']['RuthConstantRateCalcRequest'];

/** POST /filtration/ruth-constant-rate/calculate 响应：恒速过滤计算产物。 */
export type RuthConstantRateCalcResponse = components['schemas']['RuthConstantRateCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/filtration/ergun/calculate
// ---------------------------------------------------------------------------

/** POST /filtration/ergun/calculate 请求：Ergun 方程（−ΔP/L = 150μ(1−ε)²/(dp²ε³) × ρv + 1.75(1−ε)/(dpε³) × ρv²）。 */
export type ErgunCalcRequest = components['schemas']['ErgunCalcRequest'];

/** POST /filtration/ergun/calculate 响应：深床过滤计算产物。 */
export type ErgunCalcResponse = components['schemas']['ErgunCalcResponse'];

// ---------------------------------------------------------------------------
// CRUD /api/v1/filtration/results
// ---------------------------------------------------------------------------

/** POST /filtration/results 请求体：FiltrationBase + 隔离 + 位号 + filter_type（必填）。 */
export type FiltrationCreateRequest = components['schemas']['FiltrationCreateRequest'];

/** DELETE /filtration/results/{result_id} 响应：result_id + tag_number（含 __OBSOLETE_<ts> 后缀）+ sign_status（OBSOLETE）+ deleted_at。 */
export type FiltrationDeleteResponse = components['schemas']['FiltrationDeleteResponse'];

/** GET/POST /filtration/results 单条响应（契约 FiltrationResultResponse）。 */
export type FiltrationResultResponse = components['schemas']['FiltrationResultResponse'];
