/**
 * FILTRATION 计算 API 客户端（Ruth 恒压 / Ruth 恒速 / Ergun）。
 *
 * calc 端点只算不落库（200）；保存计算结果走 POST /filtration/results（201）。
 */
import { api } from './client';
import type {
  ErgunCalcRequest,
  ErgunCalcResponse,
  FiltrationCreateRequest,
  FiltrationResultResponse,
  RuthConstantPressureCalcRequest,
  RuthConstantPressureCalcResponse,
  RuthConstantRateCalcRequest,
  RuthConstantRateCalcResponse,
} from '../types/filtration';

export const filtrationApi = {
  calculateRuthConstantPressure: (
    req: RuthConstantPressureCalcRequest,
  ): Promise<RuthConstantPressureCalcResponse> =>
    api
      .post<RuthConstantPressureCalcResponse>(
        '/filtration/ruth-constant-pressure/calculate',
        req,
      )
      .then((r) => r.data),
  calculateRuthConstantRate: (
    req: RuthConstantRateCalcRequest,
  ): Promise<RuthConstantRateCalcResponse> =>
    api
      .post<RuthConstantRateCalcResponse>(
        '/filtration/ruth-constant-rate/calculate',
        req,
      )
      .then((r) => r.data),
  calculateErgun: (req: ErgunCalcRequest): Promise<ErgunCalcResponse> =>
    api.post<ErgunCalcResponse>('/filtration/ergun/calculate', req).then((r) => r.data),
  saveResult: (req: FiltrationCreateRequest): Promise<FiltrationResultResponse> =>
    api.post<FiltrationResultResponse>('/filtration/results', req).then((r) => r.data),
};
