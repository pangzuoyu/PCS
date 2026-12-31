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
import type {
  AaceClass4CalculateRequest,
  AaceClass4CalcResponse,
  AaceClass4DefaultsResponse,
  AaceClass4EstimateCreateRequest,
  AaceClass4EstimateDeleteResponse,
  AaceClass4EstimateListResponse,
  AaceClass4EstimateResponse,
} from '../types/aace-class4';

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

  // ── AACE Class 4 全投资估算 + 风险概率分析 ──
  aaceDefaults: (projectId: string): Promise<AaceClass4DefaultsResponse> =>
    api
      .get<AaceClass4DefaultsResponse>('/cost-est/aace-class4/defaults', {
        params: { project_id: projectId },
      })
      .then((r) => r.data),
  aaceCalculate: (
    req: AaceClass4CalculateRequest,
  ): Promise<AaceClass4CalcResponse> =>
    api
      .post<AaceClass4CalcResponse>('/cost-est/aace-class4/calculate', req)
      .then((r) => r.data),
  aaceCreateEstimate: (
    req: AaceClass4EstimateCreateRequest,
  ): Promise<AaceClass4EstimateResponse> =>
    api
      .post<AaceClass4EstimateResponse>('/cost-est/aace-class4/estimates', req)
      .then((r) => r.data),
  aaceListEstimates: (
    projectId: string,
  ): Promise<AaceClass4EstimateListResponse> =>
    api
      .get<AaceClass4EstimateListResponse>('/cost-est/aace-class4/estimates', {
        params: { project_id: projectId },
      })
      .then((r) => r.data),
  aaceGetEstimate: (estimateId: string): Promise<AaceClass4EstimateResponse> =>
    api
      .get<AaceClass4EstimateResponse>(
        `/cost-est/aace-class4/estimates/${estimateId}`,
      )
      .then((r) => r.data),
  aaceDeleteEstimate: (
    estimateId: string,
  ): Promise<AaceClass4EstimateDeleteResponse> =>
    api
      .delete<AaceClass4EstimateDeleteResponse>(
        `/cost-est/aace-class4/estimates/${estimateId}`,
      )
      .then((r) => r.data),
};
