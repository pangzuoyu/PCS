/**
 * PSV 批 A 计算 API 客户端（5 个入口 × 3 端点）。
 *
 * 每个入口：
 * - `POST /psv/<entry>/calculate`（200 只算）
 * - `POST /psv/<entry>/results`（201 落库）
 * - `GET  /psv/<entry>/results?project_id=&skip=&limit=`（列表）
 *
 * 错误走统一 PcsError envelope（见 `./errors`）。
 */
import { api } from './client';
import type {
  Api2000EmergencyCalcResponse,
  Api2000EmergencyRequest,
  Api2000EmergencyResultListResponse,
  Api2000EmergencyResultResponse,
  Api2000NormalVentingCalcResponse,
  Api2000NormalVentingRequest,
  Api2000NormalVentingResultListResponse,
  Api2000NormalVentingResultResponse,
  Api2000WettedAreaCalcResponse,
  Api2000WettedAreaRequest,
  Api2000WettedAreaResultListResponse,
  Api2000WettedAreaResultResponse,
  As1210OverpressureCalcResponse,
  As1210OverpressureRequest,
  As1210OverpressureResultListResponse,
  As1210OverpressureResultResponse,
  BreathingValveCalcResponse,
  BreathingValveRequest,
  BreathingValveResultListResponse,
  BreathingValveResultResponse,
} from './psvCalcTypes';

export interface ListParams {
  skip?: number;
  limit?: number;
}

export const psvCalcApi = {
  // 1. 呼吸阀选型
  calculateBreathingValve: (
    req: BreathingValveRequest,
  ): Promise<BreathingValveCalcResponse> =>
    api
      .post<BreathingValveCalcResponse>('/psv/breathing-valve/calculate', req)
      .then((r) => r.data),
  saveBreathingValve: (
    req: BreathingValveRequest,
  ): Promise<BreathingValveResultResponse> =>
    api
      .post<BreathingValveResultResponse>('/psv/breathing-valve/results', req)
      .then((r) => r.data),
  listBreathingValve: (
    projectId: string,
    params?: ListParams,
  ): Promise<BreathingValveResultListResponse> =>
    api
      .get<BreathingValveResultListResponse>('/psv/breathing-valve/results', {
        params: { project_id: projectId, ...params },
      })
      .then((r) => r.data),

  // 2. API 2000 正常/热呼吸
  calculateApi2000NormalVenting: (
    req: Api2000NormalVentingRequest,
  ): Promise<Api2000NormalVentingCalcResponse> =>
    api
      .post<Api2000NormalVentingCalcResponse>(
        '/psv/api2000-normal-venting/calculate',
        req,
      )
      .then((r) => r.data),
  saveApi2000NormalVenting: (
    req: Api2000NormalVentingRequest,
  ): Promise<Api2000NormalVentingResultResponse> =>
    api
      .post<Api2000NormalVentingResultResponse>(
        '/psv/api2000-normal-venting/results',
        req,
      )
      .then((r) => r.data),
  listApi2000NormalVenting: (
    projectId: string,
    params?: ListParams,
  ): Promise<Api2000NormalVentingResultListResponse> =>
    api
      .get<Api2000NormalVentingResultListResponse>(
        '/psv/api2000-normal-venting/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),

  // 3. API 2000 润湿面积
  calculateApi2000WettedArea: (
    req: Api2000WettedAreaRequest,
  ): Promise<Api2000WettedAreaCalcResponse> =>
    api
      .post<Api2000WettedAreaCalcResponse>(
        '/psv/api2000-wetted-area/calculate',
        req,
      )
      .then((r) => r.data),
  saveApi2000WettedArea: (
    req: Api2000WettedAreaRequest,
  ): Promise<Api2000WettedAreaResultResponse> =>
    api
      .post<Api2000WettedAreaResultResponse>(
        '/psv/api2000-wetted-area/results',
        req,
      )
      .then((r) => r.data),
  listApi2000WettedArea: (
    projectId: string,
    params?: ListParams,
  ): Promise<Api2000WettedAreaResultListResponse> =>
    api
      .get<Api2000WettedAreaResultListResponse>(
        '/psv/api2000-wetted-area/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),

  // 4. API 2000 紧急泄放
  calculateApi2000Emergency: (
    req: Api2000EmergencyRequest,
  ): Promise<Api2000EmergencyCalcResponse> =>
    api
      .post<Api2000EmergencyCalcResponse>(
        '/psv/api2000-emergency/calculate',
        req,
      )
      .then((r) => r.data),
  saveApi2000Emergency: (
    req: Api2000EmergencyRequest,
  ): Promise<Api2000EmergencyResultResponse> =>
    api
      .post<Api2000EmergencyResultResponse>(
        '/psv/api2000-emergency/results',
        req,
      )
      .then((r) => r.data),
  listApi2000Emergency: (
    projectId: string,
    params?: ListParams,
  ): Promise<Api2000EmergencyResultListResponse> =>
    api
      .get<Api2000EmergencyResultListResponse>(
        '/psv/api2000-emergency/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),

  // 5. AS 1210/1797 超压
  calculateAs1210Overpressure: (
    req: As1210OverpressureRequest,
  ): Promise<As1210OverpressureCalcResponse> =>
    api
      .post<As1210OverpressureCalcResponse>(
        '/psv/as1210-overpressure/calculate',
        req,
      )
      .then((r) => r.data),
  saveAs1210Overpressure: (
    req: As1210OverpressureRequest,
  ): Promise<As1210OverpressureResultResponse> =>
    api
      .post<As1210OverpressureResultResponse>(
        '/psv/as1210-overpressure/results',
        req,
      )
      .then((r) => r.data),
  listAs1210Overpressure: (
    projectId: string,
    params?: ListParams,
  ): Promise<As1210OverpressureResultListResponse> =>
    api
      .get<As1210OverpressureResultListResponse>(
        '/psv/as1210-overpressure/results',
        { params: { project_id: projectId, ...params } },
      )
      .then((r) => r.data),
};
