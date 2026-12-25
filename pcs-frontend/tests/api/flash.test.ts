/**
 * `flashApi` 端点形状与结果映射测试。
 *
 * 后端 `/flash/calculate` 只算不落库（200，无 calc_id/record_hash/outlet），
 * `/flash/results` 才保存（201，返回记录元信息）。这里把收口逻辑钉住：
 * 压力 MPa→Pa、calc_type 映射、泡露点独立端点、K 值推导、保存元信息。
 */
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { flashApi } from '../../src/api/flash';
import { useAuth } from '../../src/store/auth';
import { mockTokenFor } from '../../src/mocks/auth';

const STREAM_ID = '11111111-1111-4111-8111-111111111111';
const server = setupServer();

let lastPath = '';
let lastBody: Record<string, unknown> = {};

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterAll(() => server.close());

beforeEach(() => {
  useAuth.setState({ accessToken: mockTokenFor('alice') });
  lastPath = '';
  lastBody = {};
});

afterEach(() => {
  server.resetHandlers();
  useAuth.getState().clearSession();
});

describe('flashApi.calculate（只算不落库）', () => {
  it('PT：映射 PT_FLASH、MPa→Pa，并把 x/y 数组还原为组分映射与 K 值；不返回保存元信息', async () => {
    server.use(
      http.post('/api/v1/flash/calculate', async ({ request }) => {
        lastPath = new URL(request.url).pathname;
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          calc_type: 'PT_FLASH',
          stream_id: STREAM_ID,
          result: {
            vapor_fraction: 0.4,
            y_vapor: [0.62, 0.38],
            x_liquid: [0.24, 0.76],
          },
        });
      }),
    );

    const result = await flashApi.calculate(
      {
        stream_id: STREAM_ID,
        thermo_method: 'PR',
        calc_type: 'PT',
        t_k: 335,
        p_mpa: 1.2,
      },
      { '74-98-6': 0.3, '106-97-8': 0.7 },
    );

    expect(lastPath).toBe('/api/v1/flash/calculate');
    expect(lastBody).toMatchObject({
      calc_type: 'PT_FLASH',
      stream_id: STREAM_ID,
      T_K: 335,
      P_Pa: 1_200_000,
    });
    expect(result.vapor_fraction).toBe(0.4);
    expect(result.liquid_composition).toEqual({ '74-98-6': 0.24, '106-97-8': 0.76 });
    expect(result.vapor_composition).toEqual({ '74-98-6': 0.62, '106-97-8': 0.38 });
    expect(result.k_values['74-98-6']).toBeCloseTo(0.62 / 0.24, 6);
    expect(result.k_values['106-97-8']).toBeCloseTo(0.38 / 0.76, 6);
    expect(result.calc_id).toBeUndefined();
    expect(result.record_hash).toBeUndefined();
    expect(result.outlet_stream_id).toBeUndefined();
  });

  it('PH：发送 T_K + H_target，结果缺 enthalpy 时回填输入 H', async () => {
    server.use(
      http.post('/api/v1/flash/calculate', async ({ request }) => {
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          calc_type: 'PH_FLASH',
          stream_id: STREAM_ID,
          result: { vapor_fraction: 0.2, y_vapor: [0.1], x_liquid: [0.9] },
        });
      }),
    );

    const result = await flashApi.calculate({
      stream_id: STREAM_ID,
      thermo_method: 'SRK',
      calc_type: 'PH',
      t_k: 300,
      h_kj_kg: 1500,
    });

    expect(lastBody).toMatchObject({ calc_type: 'PH_FLASH', T_K: 300, H_target: 1500 });
    expect(result.h_kj_kg).toBe(1500);
    expect(result.liquid_composition).toEqual({ 组分1: 0.9 });
  });

  it('BUBBLE_POINT：走 /flash/bubble，给 P 时 mode=P 且 MPa→Pa', async () => {
    server.use(
      http.post('/api/v1/flash/bubble', async ({ request }) => {
        lastPath = new URL(request.url).pathname;
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          calc_type: 'BUBBLE_POINT',
          stream_id: STREAM_ID,
          bubble_T_K: null,
          bubble_P_Pa: 1_000_000,
        });
      }),
    );

    const result = await flashApi.calculate({
      stream_id: STREAM_ID,
      thermo_method: 'PR',
      calc_type: 'BUBBLE_POINT',
      p_mpa: 1.1,
    });

    expect(lastPath).toBe('/api/v1/flash/bubble');
    expect(lastBody).toMatchObject({ stream_id: STREAM_ID, mode: 'P', value: 1_100_000 });
    expect(result.vapor_fraction).toBe(0);
    expect(result.saturation_p_pa).toBe(1_000_000);
    expect(result.converged).toBe(true);
    expect(result.calc_id).toBeUndefined();
  });

  it('DEW_POINT：缺 T/P 时本地报错，不发请求', async () => {
    await expect(
      flashApi.calculate({
        stream_id: STREAM_ID,
        thermo_method: 'PR',
        calc_type: 'DEW_POINT',
      }),
    ).rejects.toThrow('泡点/露点计算需填写 T 或 P');
  });

  it('后端 422：错误信封保留，调用方可用 extractPcsError 读取', async () => {
    server.use(
      http.post('/api/v1/flash/calculate', () =>
        HttpResponse.json(
          { code: 'FLASH_INPUT_ERROR', message: 'PT_FLASH 必须给 T_K + P_Pa', detail: null, trace_id: '' },
          { status: 422 },
        ),
      ),
    );

    await expect(
      flashApi.calculate({
        stream_id: STREAM_ID,
        thermo_method: 'PR',
        calc_type: 'PT',
        t_k: 335,
      }),
    ).rejects.toMatchObject({
      response: {
        status: 422,
        data: { code: 'FLASH_INPUT_ERROR', message: 'PT_FLASH 必须给 T_K + P_Pa' },
      },
    });
  });
});

describe('flashApi.saveResult（保存计算结果）', () => {
  it('PT：POST /flash/results 并映射 calc_id / record_hash / outlet_stream_id', async () => {
    server.use(
      http.post('/api/v1/flash/results', async ({ request }) => {
        lastPath = new URL(request.url).pathname;
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          {
            calc_id: '22222222-2222-4222-8222-222222222222',
            calc_type: 'PT_FLASH',
            record_hash: '0123456789abcdef',
            stream_id: STREAM_ID,
            lineage_ids: [],
            result: {
              vapor_fraction: 0.4,
              y_vapor: [0.62, 0.38],
              x_liquid: [0.24, 0.76],
              enthalpy: 1200,
              entropy: 4.1,
            },
            outlet_stream_id: '33333333-3333-4333-8333-333333333333',
            outlet_stream_name: 'FLASH-OUT-001',
          },
          { status: 201 },
        );
      }),
    );

    const result = await flashApi.saveResult(
      {
        stream_id: STREAM_ID,
        thermo_method: 'PR',
        calc_type: 'PT',
        t_k: 335,
        p_mpa: 1.2,
      },
      { '74-98-6': 0.3, '106-97-8': 0.7 },
    );

    expect(lastPath).toBe('/api/v1/flash/results');
    expect(lastBody).toMatchObject({
      calc_type: 'PT_FLASH',
      stream_id: STREAM_ID,
      T_K: 335,
      P_Pa: 1_200_000,
    });
    expect(result.calc_id).toBe('22222222-2222-4222-8222-222222222222');
    expect(result.record_hash).toBe('0123456789abcdef');
    expect(result.outlet_stream_id).toBe('33333333-3333-4333-8333-333333333333');
    expect(result.h_kj_kg).toBe(1200);
    expect(result.s_kj_kg_k).toBe(4.1);
  });

  it('BUBBLE_POINT：POST /flash/bubble/results', async () => {
    server.use(
      http.post('/api/v1/flash/bubble/results', async ({ request }) => {
        lastPath = new URL(request.url).pathname;
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          {
            calc_id: '44444444-4444-4444-8444-444444444444',
            calc_type: 'BUBBLE_POINT',
            record_hash: 'fedcba9876543210',
            stream_id: STREAM_ID,
            bubble_T_K: 320.5,
            bubble_P_Pa: null,
            outlet_stream_id: null,
          },
          { status: 201 },
        );
      }),
    );

    const result = await flashApi.saveResult({
      stream_id: STREAM_ID,
      thermo_method: 'PR',
      calc_type: 'BUBBLE_POINT',
      p_mpa: 1.1,
    });

    expect(lastPath).toBe('/api/v1/flash/bubble/results');
    expect(lastBody).toMatchObject({ stream_id: STREAM_ID, mode: 'P', value: 1_100_000 });
    expect(result.calc_id).toBe('44444444-4444-4444-8444-444444444444');
    expect(result.record_hash).toBe('fedcba9876543210');
    expect(result.saturation_t_k).toBe(320.5);
  });

  it('DEW_POINT：POST /flash/dew/results', async () => {
    server.use(
      http.post('/api/v1/flash/dew/results', async ({ request }) => {
        lastPath = new URL(request.url).pathname;
        lastBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          {
            calc_id: '55555555-5555-4555-8555-555555555555',
            calc_type: 'DEW_POINT',
            record_hash: '0011223344556677',
            stream_id: STREAM_ID,
            dew_T_K: 330.5,
            dew_P_Pa: null,
            outlet_stream_id: null,
          },
          { status: 201 },
        );
      }),
    );

    const result = await flashApi.saveResult({
      stream_id: STREAM_ID,
      thermo_method: 'PR',
      calc_type: 'DEW_POINT',
      p_mpa: 1.0,
    });

    expect(lastPath).toBe('/api/v1/flash/dew/results');
    expect(lastBody).toMatchObject({ stream_id: STREAM_ID, mode: 'P', value: 1_000_000 });
    expect(result.calc_id).toBe('55555555-5555-4555-8555-555555555555');
    expect(result.saturation_t_k).toBe(330.5);
  });
});
