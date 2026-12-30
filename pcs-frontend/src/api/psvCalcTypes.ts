/**
 * PSV 批 A 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`），
 * 不手写字段：`npm run api:gen` 后自动带出 5 个入口的请求 / 计算响应 / 结果记录。
 *
 * - `/psv/breathing-valve`         023024 呼吸阀选型
 * - `/psv/api2000-normal-venting`  API 2000 正常/热呼吸
 * - `/psv/api2000-wetted-area`     API 2000 润湿面积
 * - `/psv/api2000-emergency`       API 2000 紧急泄放
 * - `/psv/as1210-overpressure`     AS 1210/1797 超压（容量口径三选一）
 */
import type { components } from '../types/api';

type Schemas = components['schemas'];

// 1. 呼吸阀选型
export type BreathingValveRequest = Schemas['BreathingValveRequest'];
export type BreathingValveCalcResponse = Schemas['BreathingValveCalcResponse'];
export type BreathingValveResultResponse = Schemas['BreathingValveResultResponse'];
export type BreathingValveResultListResponse =
  Schemas['BreathingValveResultListResponse'];

// 2. API 2000 正常/热呼吸
export type Api2000NormalVentingRequest = Schemas['Api2000NormalVentingRequest'];
export type Api2000NormalVentingCalcResponse =
  Schemas['Api2000NormalVentingCalcResponse'];
export type Api2000NormalVentingResultResponse =
  Schemas['Api2000NormalVentingResultResponse'];
export type Api2000NormalVentingResultListResponse =
  Schemas['Api2000NormalVentingResultListResponse'];

// 3. API 2000 润湿面积
export type Api2000WettedAreaBlock = Schemas['Api2000WettedAreaBlock'];
export type Api2000WettedAreaRequest = Schemas['Api2000WettedAreaRequest'];
export type Api2000WettedAreaCalcResponse =
  Schemas['Api2000WettedAreaCalcResponse'];
export type Api2000WettedAreaResultResponse =
  Schemas['Api2000WettedAreaResultResponse'];
export type Api2000WettedAreaResultListResponse =
  Schemas['Api2000WettedAreaResultListResponse'];

// 4. API 2000 紧急泄放
export type Api2000EmergencyRequest = Schemas['Api2000EmergencyRequest'];
export type Api2000EmergencyCalcResponse =
  Schemas['Api2000EmergencyCalcResponse'];
export type Api2000EmergencyResultResponse =
  Schemas['Api2000EmergencyResultResponse'];
export type Api2000EmergencyResultListResponse =
  Schemas['Api2000EmergencyResultListResponse'];

// 5. AS 1210/1797 超压
export type As1210OverpressureRequest = Schemas['As1210OverpressureRequest'];
export type As1210OverpressureCalcResponse =
  Schemas['As1210OverpressureCalcResponse'];
export type As1210OverpressureResultResponse =
  Schemas['As1210OverpressureResultResponse'];
export type As1210OverpressureResultListResponse =
  Schemas['As1210OverpressureResultListResponse'];

/** 容量口径（AS 1210 三选一）。 */
export type CapacityBasis = 'relief_sizing' | 'fire_case' | 'max';
