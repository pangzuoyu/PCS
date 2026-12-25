/**
 * COST_EST 计算 API 客户端（six-tenths rule / CEPCI adjustment / cost correlation）。
 *
 * calc 端点只算不落库（200）；保存计算结果走 POST /cost-est/results（201）。
 * CostEstResult 不是九态记录（无 sign_status），因此没有提交校审动作。
 */
import { api } from './client';
import type {
  CepciAdjustmentCalcRequest,
  CepciAdjustmentCalcResponse,
  CostCorrelationCalcRequest,
  CostCorrelationCalcResponse,
  CostEstCreateRequest,
  CostEstResultResponse,
  SixTenthsRuleCalcRequest,
  SixTenthsRuleCalcResponse,
} from '../types/cost-est';

export const costEstApi = {
  sixTenthsRule: (req: SixTenthsRuleCalcRequest): Promise<SixTenthsRuleCalcResponse> =>
    api
      .post<SixTenthsRuleCalcResponse>('/cost-est/six-tenths-rule/calculate', req)
      .then((r) => r.data),
  cepciAdjustment: (
    req: CepciAdjustmentCalcRequest,
  ): Promise<CepciAdjustmentCalcResponse> =>
    api
      .post<CepciAdjustmentCalcResponse>('/cost-est/cepci-adjustment/calculate', req)
      .then((r) => r.data),
  costCorrelation: (
    req: CostCorrelationCalcRequest,
  ): Promise<CostCorrelationCalcResponse> =>
    api
      .post<CostCorrelationCalcResponse>('/cost-est/cost-correlation/calculate', req)
      .then((r) => r.data),
  saveResult: (req: CostEstCreateRequest): Promise<CostEstResultResponse> =>
    api.post<CostEstResultResponse>('/cost-est/results', req).then((r) => r.data),
};
