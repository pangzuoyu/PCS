/**
 * FLARE 计算 API 客户端（header sizing / KOD + water seal / stack + radiation / tip）。
 *
 * calc 端点只算不落库（200）；保存计算结果走 POST /flare/results（201）。
 */
import { api } from './client';
import type {
  FlareResultCreateRequest,
  FlareResultResponse,
  FlareTipRequest,
  FlareTipResponse,
  HeaderSizingRequest,
  HeaderSizingResponse,
  KodSizingRequest,
  KodSizingResponse,
  StackDesignRequest,
  StackDesignResponse,
} from '../types/flare';

export const flareApi = {
  headerSizing: (req: HeaderSizingRequest): Promise<HeaderSizingResponse> =>
    api.post<HeaderSizingResponse>('/flare/header-sizing', req).then((r) => r.data),
  kodSizing: (req: KodSizingRequest): Promise<KodSizingResponse> =>
    api.post<KodSizingResponse>('/flare/kod-sizing', req).then((r) => r.data),
  stackDesign: (req: StackDesignRequest): Promise<StackDesignResponse> =>
    api.post<StackDesignResponse>('/flare/stack-design', req).then((r) => r.data),
  flareTip: (req: FlareTipRequest): Promise<FlareTipResponse> =>
    api.post<FlareTipResponse>('/flare/tip', req).then((r) => r.data),
  saveResult: (req: FlareResultCreateRequest): Promise<FlareResultResponse> =>
    api.post<FlareResultResponse>('/flare/results', req).then((r) => r.data),
};
