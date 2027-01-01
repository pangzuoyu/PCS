import { describe, expect, it, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';

import {
  applyPetroleumMixture,
  needsPetroleumResolution,
  useComputeStreams,
  type ComputeStreamLite,
} from '../../src/hooks/useComputeStreams';
import { streamApi } from '../../src/api/stream';
import { petroleumApi } from '../../src/api/petroleum';

vi.mock('../../src/api/stream', () => ({
  streamApi: { list: vi.fn() },
}));

vi.mock('../../src/api/petroleum', () => ({
  petroleumApi: { resolveStream: vi.fn() },
}));

vi.mock('../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({ projectId: 'p-1', workspaceId: 'w-1' }),
}));

const list = vi.mocked(streamApi.list);
const resolveStream = vi.mocked(petroleumApi.resolveStream);

const MIXTURE = {
  molecular_weight: 103.2,
  critical_temp_k: 548.0,
  critical_press_pa: 2.91e6,
  omega: 0.33,
  nu_20c_cst: 0.62,
  specific_gravity: 0.72,
  liquid_density: 721.3,
  liquid_viscosity_kinematic: 6.2e-7,
  liquid_viscosity_dynamic: 4.47e-4,
};

function petroleumStream(overrides: Record<string, unknown> = {}) {
  return {
    stream_id: 's-petro',
    stream_name: 'PETRO-1',
    sign_status: 'CHECKED',
    data_mode: 'PETROLEUM',
    pseudo_components_json: [{ name: 'Naphtha', tb_c: 100, sg: 0.72 }],
    molecular_weight: null,
    liquid_density: null,
    liquid_viscosity_kinematic: null,
    liquid_viscosity_dynamic: null,
    specific_gravity: null,
    critical_press: null,
    ...overrides,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe('useComputeStreams', () => {
  it('识别需要补齐物性的石油物流', () => {
    const s = {
      stream_id: 's-1',
      sign_status: 'CHECKED',
      data_mode: 'PETROLEUM',
      pseudo_components_json: [{ tb_c: 100 }],
      molecular_weight: null,
    } as unknown as ComputeStreamLite;
    expect(needsPetroleumResolution(s)).toBe(true);
    expect(
      needsPetroleumResolution({
        ...s,
        molecular_weight: 100,
        liquid_density: 700,
        liquid_viscosity_kinematic: 1e-6,
        liquid_viscosity_dynamic: 1e-3,
        specific_gravity: 0.7,
        critical_press: 3e6,
        composition_json: { 'PSEUDO:1': 1 },
      }),
    ).toBe(false);
  });

  it('石油物流缺物性时直接调用 resolve 接口并合并结果', async () => {
    list.mockResolvedValue([petroleumStream()] as never);
    resolveStream.mockResolvedValue({
      mixture: MIXTURE,
      components: [
        { name: 'Naphtha', composition_key: 'PSEUDO:Naphtha', mole_fraction: 0.7 },
        { name: 'Kerosene', composition_key: 'PSEUDO:Kerosene', mole_fraction: 0.3 },
      ],
    } as never);

    const { result } = renderHook(() => useComputeStreams(undefined));

    await waitFor(() => expect(result.current[0]?.molecular_weight).toBe(103.2));
    expect(resolveStream).toHaveBeenCalledWith('s-petro', false);
    expect(result.current[0].liquid_density).toBe(721.3);
    expect(result.current[0].critical_press).toBe(2.91e6);
    expect(result.current[0].composition_json).toEqual({
      'PSEUDO:Naphtha': 0.7,
      'PSEUDO:Kerosene': 0.3,
    });
  });

  it('物性已完整的石油物流不重复调用 resolve', async () => {
    list.mockResolvedValue([
      petroleumStream({
        molecular_weight: 103.2,
        liquid_density: 721.3,
        liquid_viscosity_kinematic: 6.2e-7,
        liquid_viscosity_dynamic: 4.47e-4,
        specific_gravity: 0.72,
        critical_press: 2.91e6,
        composition_json: { 'PSEUDO:Naphtha': 1 },
      }),
    ] as never);

    const { result } = renderHook(() => useComputeStreams(undefined));

    await waitFor(() => expect(result.current).toHaveLength(1));
    expect(resolveStream).not.toHaveBeenCalled();
  });

  it('applyPetroleumMixture 不覆盖已有值', () => {
    const merged = applyPetroleumMixture(
      petroleumStream({ molecular_weight: 50 }) as unknown as ComputeStreamLite,
      MIXTURE,
    );
    expect(merged.molecular_weight).toBe(50);
    expect(merged.liquid_density).toBe(721.3);
  });
});
