/**
 * 限流装置既有端点客户端：
 * - `POST /restriction/calculate`（201 落库，需 source stream）
 * - `POST /restriction/drain-orifice/size`（200 只算）
 */
import { api } from './client';
import type {
  DrainOrificeSizeRequest,
  DrainOrificeSizeResponse,
  RestrictionCalculateRequest,
  RestrictionCalculateResponse,
} from './batchCCalcTypes';

export const restrictionApi = {
  calculate: (
    req: RestrictionCalculateRequest,
  ): Promise<RestrictionCalculateResponse> =>
    api
      .post<RestrictionCalculateResponse>('/restriction/calculate', req)
      .then((r) => r.data),
  drainOrificeSize: (
    req: DrainOrificeSizeRequest,
  ): Promise<DrainOrificeSizeResponse> =>
    api
      .post<DrainOrificeSizeResponse>('/restriction/drain-orifice/size', req)
      .then((r) => r.data),
};
