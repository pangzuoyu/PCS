/**
 * FLASH 计算 API 客户端（P4-1-3 契约 + 只算不落库）。
 *
 * 后端端点：
 * - `POST /api/v1/flash/calculate`：PT/PH/PS/SATURATION 只算不落库（200）
 * - `POST /api/v1/flash/bubble` / `POST /api/v1/flash/dew`：泡露点只算不落库（200）
 * - `POST /api/v1/flash/results` / `bubble/results` / `dew/results`：保存计算结果（201）
 *
 * 契约与前端表单的差异在这里收口：
 * - 前端 calc_type 是 PT / PH / PS / BUBBLE_POINT / DEW_POINT；
 *   后端 calculate 用 PT_FLASH / PH_FLASH / PS_FLASH，泡露点走独立端点。
 * - 前端压力单位 MPa，后端 `P_Pa` 是 Pa。
 * - 后端返回组成数组（x_liquid / y_vapor），前端表格按组分键展示；
 *   K 值由 y / x 逐组分推导，缺少的 H/S 用输入条件或留空。
 */
import { api } from './client';
import type { components } from '../types/api';
import type { FlashInput, FlashResult } from '../types/flash';

type FlashCalculateRequest = components['schemas']['app__api__v1__flash__CalculateRequest'];
type FlashCalculateResponse = components['schemas']['app__api__v1__flash__CalculateResponse'];
type FlashComputeResponse = components['schemas']['FlashComputeResponse'];
type FlashBubbleDewRequest = components['schemas']['BubbleDewRequest'];
type FlashBubbleDewResponse = components['schemas']['BubbleDewResponse'];
type FlashBubbleDewComputeResponse = components['schemas']['BubbleDewComputeResponse'];

const PA_PER_MPA = 1_000_000;

function componentKeys(composition?: Record<string, number> | null): string[] {
  return composition ? Object.keys(composition) : [];
}

function mapArray(values: number[] | null | undefined, keys: string[]): Record<string, number> {
  if (!values || values.length === 0) return {};
  const out: Record<string, number> = {};
  values.forEach((value, idx) => {
    out[keys[idx] ?? `组分${idx + 1}`] = value;
  });
  return out;
}

function deriveKValues(
  liquid: Record<string, number>,
  vapor: Record<string, number>,
): Record<string, number> {
  const keys = new Set([...Object.keys(liquid), ...Object.keys(vapor)]);
  const out: Record<string, number> = {};
  for (const key of keys) {
    const x = liquid[key];
    const y = vapor[key];
    if (typeof x === 'number' && x > 0 && typeof y === 'number') {
      out[key] = y / x;
    }
  }
  return out;
}

function optionalNumber(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

function mapCalculateResponse(
  resp: FlashComputeResponse | FlashCalculateResponse,
  input: FlashInput,
  keys: string[],
): FlashResult {
  const payload = (resp.result ?? {}) as Record<string, unknown>;
  const liquid = mapArray(
    Array.isArray(payload.x_liquid) ? (payload.x_liquid as number[]) : undefined,
    keys,
  );
  const vapor = mapArray(
    Array.isArray(payload.y_vapor) ? (payload.y_vapor as number[]) : undefined,
    keys,
  );
  const vaporFraction = optionalNumber(payload.vapor_fraction) ?? 0;
  const enthalpy = optionalNumber(payload.enthalpy);
  const entropy = optionalNumber(payload.entropy);
  const saved = 'calc_id' in resp;

  return {
    vapor_fraction: vaporFraction,
    liquid_composition: liquid,
    vapor_composition: vapor,
    h_kj_kg: enthalpy ?? (input.calc_type === 'PH' ? input.h_kj_kg : undefined),
    s_kj_kg_k: entropy ?? (input.calc_type === 'PS' ? input.s_kj_kg_k : undefined),
    k_values: deriveKValues(liquid, vapor),
    converged: true,
    ...(saved
      ? {
          calc_id: resp.calc_id,
          record_hash: resp.record_hash,
          outlet_stream_id: resp.outlet_stream_id ?? null,
        }
      : {}),
    saturation_t_k: optionalNumber(payload.T_sat_K),
    saturation_p_pa: optionalNumber(payload.P_sat_Pa),
  };
}

function mapBubbleDewResponse(
  resp: FlashBubbleDewComputeResponse | FlashBubbleDewResponse,
  kind: 'BUBBLE_POINT' | 'DEW_POINT',
): FlashResult {
  const tSat = kind === 'BUBBLE_POINT' ? resp.bubble_T_K : resp.dew_T_K;
  const pSat = kind === 'BUBBLE_POINT' ? resp.bubble_P_Pa : resp.dew_P_Pa;
  const saved = 'calc_id' in resp;
  return {
    vapor_fraction: kind === 'BUBBLE_POINT' ? 0 : 1,
    liquid_composition: {},
    vapor_composition: {},
    k_values: {},
    converged: true,
    ...(saved
      ? {
          calc_id: resp.calc_id,
          record_hash: resp.record_hash,
          outlet_stream_id: resp.outlet_stream_id ?? null,
        }
      : {}),
    saturation_t_k: tSat ?? undefined,
    saturation_p_pa: pSat ?? undefined,
  };
}

/** 泡露点：根据输入决定 mode 与 value（T 或 P）。 */
function bubbleDewRequest(
  input: FlashInput,
): { kind: 'BUBBLE_POINT' | 'DEW_POINT'; body: FlashBubbleDewRequest } {
  const mode = input.p_mpa != null ? 'P' : input.t_k != null ? 'T' : null;
  if (!mode) {
    throw new Error('泡点/露点计算需填写 T 或 P');
  }
  const value = mode === 'P' ? input.p_mpa! * PA_PER_MPA : input.t_k!;
  const body: FlashBubbleDewRequest = {
    stream_id: input.stream_id,
    mode,
    value,
  };
  return { kind: input.calc_type as 'BUBBLE_POINT' | 'DEW_POINT', body };
}

function calculateRequest(input: FlashInput): FlashCalculateRequest {
  const calcTypeMap: Record<'PT' | 'PH' | 'PS', string> = {
    PT: 'PT_FLASH',
    PH: 'PH_FLASH',
    PS: 'PS_FLASH',
  };
  return {
    calc_type: calcTypeMap[input.calc_type as 'PT' | 'PH' | 'PS'],
    stream_id: input.stream_id,
    T_K: input.t_k,
    P_Pa: input.p_mpa != null ? input.p_mpa * PA_PER_MPA : undefined,
    H_target: input.calc_type === 'PH' ? input.h_kj_kg : undefined,
    S_target: input.calc_type === 'PS' ? input.s_kj_kg_k : undefined,
  };
}

export const flashApi = {
  /**
   * 执行 FLASH 计算（只算不落库）并返回前端结果形状。
   *
   * `composition` 只用于把后端数组还原成「组分 → 分率」映射；缺省时
   * 回退到 `组分1/组分2/...`，不阻塞计算。
   */
  calculate: async (
    input: FlashInput,
    composition?: Record<string, number> | null,
  ): Promise<FlashResult> => {
    const keys = componentKeys(composition);

    if (input.calc_type === 'BUBBLE_POINT' || input.calc_type === 'DEW_POINT') {
      const { kind, body } = bubbleDewRequest(input);
      const path = kind === 'BUBBLE_POINT' ? '/flash/bubble' : '/flash/dew';
      const { data } = await api.post<FlashBubbleDewComputeResponse>(path, body);
      return mapBubbleDewResponse(data, kind);
    }

    const body = calculateRequest(input);
    const { data } = await api.post<FlashComputeResponse>('/flash/calculate', body);
    return mapCalculateResponse(data, input, keys);
  },

  /**
   * 保存 FLASH 计算结果（计算并落库）。
   *
   * 与 `calculate` 共用入参映射；后端返回 calc_id / record_hash / outlet。
   */
  saveResult: async (
    input: FlashInput,
    composition?: Record<string, number> | null,
  ): Promise<FlashResult> => {
    const keys = componentKeys(composition);

    if (input.calc_type === 'BUBBLE_POINT' || input.calc_type === 'DEW_POINT') {
      const { kind, body } = bubbleDewRequest(input);
      const path =
        kind === 'BUBBLE_POINT' ? '/flash/bubble/results' : '/flash/dew/results';
      const { data } = await api.post<FlashBubbleDewResponse>(path, body);
      return mapBubbleDewResponse(data, kind);
    }

    const body = calculateRequest(input);
    const { data } = await api.post<FlashCalculateResponse>('/flash/results', body);
    return mapCalculateResponse(data, input, keys);
  },
};
