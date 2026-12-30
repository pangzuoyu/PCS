/**
 * 批 C 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`）。
 *
 * - `/pipe-net/surge-pressure`          浪涌压力
 * - `/sep-equip/three-phase-separator`  三相分离器
 * - `/cv/as-2360-limit`                 AS 2360.1.1 Limit
 * - `/cv/as-2360-sizing`                AS 2360.1.1 Sizing
 * - `/restriction/hem`                  限流装置 HEM
 * - `/cool-tower/tower-curve`           冷却塔特性曲线
 */
import type { components } from '../types/api';

type Schemas = components['schemas'];

// 1. 浪涌压力
export type SurgePressureRequest = Schemas['SurgePressureRequest'];
export type SurgePressureCalcResponse = Schemas['SurgePressureCalcResponse'];
export type SurgePressureResultResponse = Schemas['SurgePressureResultResponse'];
export type SurgePressureResultListResponse =
  Schemas['SurgePressureResultListResponse'];
export type SurgeLiquidReferenceRow = Schemas['SurgeLiquidReferenceRow'];
export type SurgeMaterialReferenceRow = Schemas['SurgeMaterialReferenceRow'];
export type SurgeReferenceResponse = Schemas['SurgeReferenceResponse'];

// 2. 三相分离器
export type ThreePhaseSeparatorRequest = Schemas['ThreePhaseSeparatorRequest'];
export type ThreePhaseSeparatorCalcResponse =
  Schemas['ThreePhaseSeparatorCalcResponse'];
export type ThreePhaseSeparatorResultResponse =
  Schemas['ThreePhaseSeparatorResultResponse'];
export type ThreePhaseSeparatorResultListResponse =
  Schemas['ThreePhaseSeparatorResultListResponse'];
export type InstrumentSpacingRowResponse = Schemas['InstrumentSpacingRowResponse'];

// 3. AS 2360 Limit
export type As2360LimitRequest = Schemas['As2360LimitRequest'];
export type As2360LimitCalcResponse = Schemas['As2360LimitCalcResponse'];
export type As2360LimitResultResponse = Schemas['As2360LimitResultResponse'];
export type As2360LimitResultListResponse =
  Schemas['As2360LimitResultListResponse'];

// 4. AS 2360 Sizing
export type As2360SizingRequest = Schemas['As2360SizingRequest'];
export type As2360SizingCalcResponse = Schemas['As2360SizingCalcResponse'];
export type As2360SizingResultResponse = Schemas['As2360SizingResultResponse'];
export type As2360SizingResultListResponse =
  Schemas['As2360SizingResultListResponse'];

// 5. 限流装置 HEM
export type RestrictionHemRequest = Schemas['RestrictionHemRequest'];
export type RestrictionHemCalcResponse = Schemas['RestrictionHemCalcResponse'];
export type RestrictionHemResultResponse = Schemas['RestrictionHemResultResponse'];
export type RestrictionHemResultListResponse =
  Schemas['RestrictionHemResultListResponse'];

// 6. 冷却塔特性曲线
export type TowerCurveRequest = Schemas['TowerCurveRequest'];
export type TowerCurveCalcResponse = Schemas['TowerCurveCalcResponse'];
export type TowerCurveResultResponse = Schemas['TowerCurveResultResponse'];
export type TowerCurveResultListResponse =
  Schemas['TowerCurveResultListResponse'];

// 既有 restriction 端点
export type RestrictionCalculateRequest = Schemas['RestrictionCalculateRequest'];
export type RestrictionCalculateResponse = Schemas['RestrictionCalculateResponse'];
export type DrainOrificeSizeRequest = Schemas['DrainOrificeSizeRequest'];
export type DrainOrificeSizeResponse = Schemas['DrainOrificeSizeResponse'];
