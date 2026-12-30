/**
 * 批 C 计算 API 客户端（6 入口 × 3 端点 + 1 参考表端点）。
 *
 * 每个入口：
 * - `POST /<prefix>/<entry>/calculate`（200 只算）
 * - `POST /<prefix>/<entry>/results`（201 落库）
 * - `GET  /<prefix>/<entry>/results?project_id=&skip=&limit=`（列表）
 */
import { api } from './client';
import type {
  As2360LimitCalcResponse,
  As2360LimitRequest,
  As2360LimitResultListResponse,
  As2360LimitResultResponse,
  As2360SizingCalcResponse,
  As2360SizingRequest,
  As2360SizingResultListResponse,
  As2360SizingResultResponse,
  RestrictionHemCalcResponse,
  RestrictionHemRequest,
  RestrictionHemResultListResponse,
  RestrictionHemResultResponse,
  SurgePressureCalcResponse,
  SurgePressureRequest,
  SurgePressureResultListResponse,
  SurgePressureResultResponse,
  SurgeReferenceResponse,
  ThreePhaseSeparatorCalcResponse,
  ThreePhaseSeparatorRequest,
  ThreePhaseSeparatorResultListResponse,
  ThreePhaseSeparatorResultResponse,
  TowerCurveCalcResponse,
  TowerCurveRequest,
  TowerCurveResultListResponse,
  TowerCurveResultResponse,
} from './batchCCalcTypes';

export interface ListParams {
  skip?: number;
  limit?: number;
}

export const batchCCalcApi = {
  // 1. 浪涌压力
  calculateSurgePressure: (
    req: SurgePressureRequest,
  ): Promise<SurgePressureCalcResponse> =>
    api
      .post<SurgePressureCalcResponse>(
        '/pipe-net/surge-pressure/calculate',
        req,
      )
      .then((r) => r.data),
  saveSurgePressure: (
    req: SurgePressureRequest,
  ): Promise<SurgePressureResultResponse> =>
    api
      .post<SurgePressureResultResponse>(
        '/pipe-net/surge-pressure/results',
        req,
      )
      .then((r) => r.data),
  listSurgePressure: (
    projectId: string,
    params?: ListParams,
  ): Promise<SurgePressureResultListResponse> =>
    api
      .get<SurgePressureResultListResponse>(
        '/pipe-net/surge-pressure/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),
  getSurgeReference: (): Promise<SurgeReferenceResponse> =>
    api
      .get<SurgeReferenceResponse>('/pipe-net/surge-pressure/reference')
      .then((r) => r.data),

  // 2. 三相分离器
  calculateThreePhaseSeparator: (
    req: ThreePhaseSeparatorRequest,
  ): Promise<ThreePhaseSeparatorCalcResponse> =>
    api
      .post<ThreePhaseSeparatorCalcResponse>(
        '/sep-equip/three-phase-separator/calculate',
        req,
      )
      .then((r) => r.data),
  saveThreePhaseSeparator: (
    req: ThreePhaseSeparatorRequest,
  ): Promise<ThreePhaseSeparatorResultResponse> =>
    api
      .post<ThreePhaseSeparatorResultResponse>(
        '/sep-equip/three-phase-separator/results',
        req,
      )
      .then((r) => r.data),
  listThreePhaseSeparator: (
    projectId: string,
    params?: ListParams,
  ): Promise<ThreePhaseSeparatorResultListResponse> =>
    api
      .get<ThreePhaseSeparatorResultListResponse>(
        '/sep-equip/three-phase-separator/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),

  // 3. AS 2360 Limit
  calculateAs2360Limit: (
    req: As2360LimitRequest,
  ): Promise<As2360LimitCalcResponse> =>
    api
      .post<As2360LimitCalcResponse>('/cv/as-2360-limit/calculate', req)
      .then((r) => r.data),
  saveAs2360Limit: (
    req: As2360LimitRequest,
  ): Promise<As2360LimitResultResponse> =>
    api
      .post<As2360LimitResultResponse>('/cv/as-2360-limit/results', req)
      .then((r) => r.data),
  listAs2360Limit: (
    projectId: string,
    params?: ListParams,
  ): Promise<As2360LimitResultListResponse> =>
    api
      .get<As2360LimitResultListResponse>('/cv/as-2360-limit/results', {
        params: { project_id: projectId, ...params },
      })
      .then((r) => r.data),

  // 4. AS 2360 Sizing
  calculateAs2360Sizing: (
    req: As2360SizingRequest,
  ): Promise<As2360SizingCalcResponse> =>
    api
      .post<As2360SizingCalcResponse>('/cv/as-2360-sizing/calculate', req)
      .then((r) => r.data),
  saveAs2360Sizing: (
    req: As2360SizingRequest,
  ): Promise<As2360SizingResultResponse> =>
    api
      .post<As2360SizingResultResponse>('/cv/as-2360-sizing/results', req)
      .then((r) => r.data),
  listAs2360Sizing: (
    projectId: string,
    params?: ListParams,
  ): Promise<As2360SizingResultListResponse> =>
    api
      .get<As2360SizingResultListResponse>('/cv/as-2360-sizing/results', {
        params: { project_id: projectId, ...params },
      })
      .then((r) => r.data),

  // 5. 限制装置 HEM
  calculateRestrictionHem: (
    req: RestrictionHemRequest,
  ): Promise<RestrictionHemCalcResponse> =>
    api
      .post<RestrictionHemCalcResponse>('/restriction/hem/calculate', req)
      .then((r) => r.data),
  saveRestrictionHem: (
    req: RestrictionHemRequest,
  ): Promise<RestrictionHemResultResponse> =>
    api
      .post<RestrictionHemResultResponse>('/restriction/hem/results', req)
      .then((r) => r.data),
  listRestrictionHem: (
    projectId: string,
    params?: ListParams,
  ): Promise<RestrictionHemResultListResponse> =>
    api
      .get<RestrictionHemResultListResponse>('/restriction/hem/results', {
        params: { project_id: projectId, ...params },
      })
      .then((r) => r.data),

  // 6. 冷却塔特性曲线
  calculateTowerCurve: (
    req: TowerCurveRequest,
  ): Promise<TowerCurveCalcResponse> =>
    api
      .post<TowerCurveCalcResponse>('/cool-tower/tower-curve/calculate', req)
      .then((r) => r.data),
  saveTowerCurve: (
    req: TowerCurveRequest,
  ): Promise<TowerCurveResultResponse> =>
    api
      .post<TowerCurveResultResponse>('/cool-tower/tower-curve/results', req)
      .then((r) => r.data),
  listTowerCurve: (
    projectId: string,
    params?: ListParams,
  ): Promise<TowerCurveResultListResponse> =>
    api
      .get<TowerCurveResultListResponse>('/cool-tower/tower-curve/results', {
        params: { project_id: projectId, ...params },
      })
      .then((r) => r.data),
};
