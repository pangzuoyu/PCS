/**
 * OPEN_CHANNEL 前端 TypeScript 类型（P6-3 frontend / Task 37）。
 *
 * SPEC §3.2.6 + 后端 OpenAPI（Task 32 commit ce675a6 / Task 36 commit 5e14a3f）：
 * - 4 calc：POST /open-channel/{manning|section|critical|jump}/calculate
 * - CRUD /api/v1/open-channel/results：
 *   - POST → OpenChannelCreateRequest 201
 *   - GET → OpenChannelListResponse 200
 *   - GET /{result_id} → OpenChannelResultResponse 200
 *   - PATCH /{result_id} → OpenChannelUpdateRequest 200
 *   - DELETE /{result_id} → OpenChannelDeleteResponse 200
 *
 * 设计要点：
 * - 业务字段与后端 Pydantic schema 1:1（snake_case 字段名）
 * - OpenChannelBase 公共基础（15 字段：channel_type + cross_section_json +
 *   flow_rate/depth/velocity/slope + 8 optional 业务字段）
 * - 4 calc request 与 CreateRequest 共享 OpenChannelBase 主体；
 *   calc request 多 project_id + workspace_id + tag_number 3 字段（Mixin 必填）
 * - 4 calc response 在 calc request 基础上 + result_id + sign_status + record_hash + created_at
 * - OpenChannelUpdateRequest 为 partial update（所有字段 optional；service 层白名单校验）
 * - channel_type 字面量 RECT/TRAP/CIRC 与 OpenAPI 描述一致
 * - 软删除：tag_number 后缀加 `__OBSOLETE_<ts>`；sign_status 改为 OBSOLETE
 * - ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
 * - 错误码：OPEN_CHANNEL_INPUT_ERROR 422 / OPEN_CHANNEL_NOT_FOUND 404 /
 *         OPEN_CHANNEL_PERSIST_SIGN_STATUS_LOCKED 422 / OPEN_CHANNEL_PROJECT_MISMATCH 422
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

/** OPEN_CHANNEL 断面类型：RECT 矩形 / TRAP 梯形 / CIRC 圆形（与 OpenAPI 描述对齐）。 */
export type ChannelType = 'RECT' | 'TRAP' | 'CIRC';


// ---------------------------------------------------------------------------
// POST /api/v1/open-channel/manning/calculate
// ---------------------------------------------------------------------------

/** POST /open-channel/manning/calculate 请求：Manning 公式（Q = A/n × R^(2/3) × S^(1/2)）— OpenChannelBase + 隔离 + 位号。 */
export type ManningCalcRequest = components['schemas']['ManningCalcRequest'];

/** POST /open-channel/manning/calculate 响应：ManningCalcRequest + result_id + record_hash + sign_status + created_at。 */
export type ManningCalcResponse = components['schemas']['ManningCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/open-channel/section/calculate
// ---------------------------------------------------------------------------

/** POST /open-channel/section/calculate 请求：断面水力要素计算（v=Q/A, R=A/P）— 与 ManningCalcRequest 同 OpenChannelBase。 */
export type SectionCalcRequest = components['schemas']['SectionCalcRequest'];

/** POST /open-channel/section/calculate 响应：断面水力要素计算产物。 */
export type SectionCalcResponse = components['schemas']['SectionCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/open-channel/critical/calculate
// ---------------------------------------------------------------------------

/** POST /open-channel/critical/calculate 请求：临界水深/Froude 数计算（Fr=1 时 h_c）。 */
export type CriticalCalcRequest = components['schemas']['CriticalCalcRequest'];

/** POST /open-channel/critical/calculate 响应：临界水深 h_c + Froude 数。 */
export type CriticalCalcResponse = components['schemas']['CriticalCalcResponse'];

// ---------------------------------------------------------------------------
// POST /api/v1/open-channel/jump/calculate
// ---------------------------------------------------------------------------

/** POST /open-channel/jump/calculate 请求：水跃共轭水深/能量损失计算（Bélanger 方程）。 */
export type JumpCalcRequest = components['schemas']['JumpCalcRequest'];

/** POST /open-channel/jump/calculate 响应：水跃计算产物（conjugate_depth + energy_loss + jump_type）。 */
export type JumpCalcResponse = components['schemas']['JumpCalcResponse'];

// ---------------------------------------------------------------------------
// CRUD /api/v1/open-channel/results
// ---------------------------------------------------------------------------

/** POST /open-channel/results 请求体：OpenChannelBase 字段子集 + 隔离 + 位号（所有 8 optional 业务字段可填）。 */
export type OpenChannelCreateRequest = components['schemas']['OpenChannelCreateRequest'];

/** DELETE /open-channel/results/{result_id} 响应：result_id + tag_number（含 __OBSOLETE_<ts> 后缀）+ sign_status（OBSOLETE）+ deleted_at。 */
export type OpenChannelDeleteResponse = components['schemas']['OpenChannelDeleteResponse'];

/** GET/POST /open-channel/results 单条响应（契约 OpenChannelResultResponse）。 */
export type OpenChannelResultResponse = components['schemas']['OpenChannelResultResponse'];

/** 明渠断面几何（RECT/TRAP 用 bottom_width/side_slope，CIRC 用 diameter）。 */
export type OpenChannelCrossSection = components['schemas']['OpenChannelCrossSection'];
