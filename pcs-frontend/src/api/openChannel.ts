/**
 * OPEN_CHANNEL 计算 API 客户端（Manning / section / critical / jump）。
 *
 * calc 端点只算不落库（200）；保存计算结果走 POST /open-channel/results（201）。
 */
import { api } from './client';
import type {
  CriticalCalcRequest,
  CriticalCalcResponse,
  JumpCalcRequest,
  JumpCalcResponse,
  ManningCalcRequest,
  ManningCalcResponse,
  OpenChannelCreateRequest,
  OpenChannelResultResponse,
  SectionCalcRequest,
  SectionCalcResponse,
} from '../types/open-channel';

export const openChannelApi = {
  calculateManning: (req: ManningCalcRequest): Promise<ManningCalcResponse> =>
    api.post<ManningCalcResponse>('/open-channel/manning/calculate', req).then((r) => r.data),
  calculateSection: (req: SectionCalcRequest): Promise<SectionCalcResponse> =>
    api.post<SectionCalcResponse>('/open-channel/section/calculate', req).then((r) => r.data),
  calculateCritical: (req: CriticalCalcRequest): Promise<CriticalCalcResponse> =>
    api.post<CriticalCalcResponse>('/open-channel/critical/calculate', req).then((r) => r.data),
  calculateJump: (req: JumpCalcRequest): Promise<JumpCalcResponse> =>
    api.post<JumpCalcResponse>('/open-channel/jump/calculate', req).then((r) => r.data),
  saveResult: (req: OpenChannelCreateRequest): Promise<OpenChannelResultResponse> =>
    api.post<OpenChannelResultResponse>('/open-channel/results', req).then((r) => r.data),
};
