/**
 * 石油馏分物性估算 API 客户端（PetroleumService 契约）。
 *
 * - POST /petroleum/estimate
 * - POST /petroleum/vapor-pressure
 * - POST /petroleum/pseudo-components/cut
 * - POST /petroleum/streams/{id}/pseudo-components/estimate
 * - POST /petroleum/streams/{id}/pseudo-components/cut
 * - POST /petroleum/streams/{id}/resolve
 *
 * 类型全部契约派生，避免手写副本与后端漂移。
 */
import { api } from './client';
import type { components } from '../types/api';

export type PetroleumEstimateRequest = components['schemas']['PetroleumEstimateRequest'];
export type PetroleumEstimateResponse = components['schemas']['PetroleumEstimateResponse'];
export type PetroleumVaporPressureRequest = components['schemas']['PetroleumVaporPressureRequest'];
export type PetroleumVaporPressureResponse =
  components['schemas']['PetroleumVaporPressureResponse'];
export type PetroleumCutRequest = components['schemas']['PetroleumCutRequest'];
export type PetroleumCutResponse = components['schemas']['PetroleumCutResponse'];
export type PetroleumPseudoComponent = components['schemas']['PetroleumPseudoComponent'];
export type PetroleumPseudoComponentInput =
  components['schemas']['PetroleumPseudoComponentInput'];
export type PetroleumPseudoComponentEstimate =
  components['schemas']['PetroleumPseudoComponentEstimate'];
export type PetroleumMixtureProperties =
  components['schemas']['PetroleumMixtureProperties'];
export type PetroleumStreamEstimateRequest =
  components['schemas']['PetroleumStreamEstimateRequest'];
export type PetroleumStreamCutRequest = components['schemas']['PetroleumStreamCutRequest'];
export type PetroleumStreamEstimateResponse =
  components['schemas']['PetroleumStreamEstimateResponse'];

export const petroleumApi = {
  estimate: async (req: PetroleumEstimateRequest): Promise<PetroleumEstimateResponse> => {
    const { data } = await api.post<PetroleumEstimateResponse>('/petroleum/estimate', req);
    return data;
  },

  vaporPressure: async (
    req: PetroleumVaporPressureRequest,
  ): Promise<PetroleumVaporPressureResponse> => {
    const { data } = await api.post<PetroleumVaporPressureResponse>(
      '/petroleum/vapor-pressure',
      req,
    );
    return data;
  },

  cutPseudoComponents: async (req: PetroleumCutRequest): Promise<PetroleumCutResponse> => {
    const { data } = await api.post<PetroleumCutResponse>(
      '/petroleum/pseudo-components/cut',
      req,
    );
    return data;
  },

  estimateStreamPseudoComponents: async (
    streamId: string,
    req: PetroleumStreamEstimateRequest,
  ): Promise<PetroleumStreamEstimateResponse> => {
    const { data } = await api.post<PetroleumStreamEstimateResponse>(
      `/petroleum/streams/${streamId}/pseudo-components/estimate`,
      req,
    );
    return data;
  },

  cutStreamPseudoComponents: async (
    streamId: string,
    req: PetroleumStreamCutRequest,
  ): Promise<PetroleumStreamEstimateResponse> => {
    const { data } = await api.post<PetroleumStreamEstimateResponse>(
      `/petroleum/streams/${streamId}/pseudo-components/cut`,
      req,
    );
    return data;
  },

  resolveStream: async (
    streamId: string,
    save = false,
  ): Promise<PetroleumStreamEstimateResponse> => {
    const { data } = await api.post<PetroleumStreamEstimateResponse>(
      `/petroleum/streams/${streamId}/resolve`,
      null,
      { params: { save } },
    );
    return data;
  },
};
