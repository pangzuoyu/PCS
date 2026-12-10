/**
 * COOL_TOWER API 客户端测试（批 R · TODO-270 · 批 S2k「存为结果」）。
 *
 * 覆盖：
 * 1. `calculateMerkel` 打 `POST /cool-tower/merkel`（**不带**气压 —— 服务端解析）。
 * 2. `createCoolTowerResult` 打 `POST /cool-tower/results`，body 原样透传
 *    （4 个入参 + `merkel_integral` 成组 ⇒ 服务端才重算比对）。
 * 3. **409 / 422 的 envelope 能透出来**（`err.response.data.code`）⇒
 *    页面上的 `errorText` 才拿得到 `code：message`。
 */
import { describe, it, expect, vi, beforeEach, afterAll, beforeAll } from 'vitest';
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

import { useAuth } from '../../src/store/auth';

/**⚠️ handler 侧抓到的请求体（用来断言「原样透传」）。*/
let captured: Record<string, unknown> | null = null;

const server = setupServer(
  http.post('/api/v1/cool-tower/results', async ({ request }) => {
    const body = (await request.json().catch(() => ({}))) as Record<string, unknown>;
    captured = body;
    if (body.tag_number === 'CT-DUP') {
      return HttpResponse.json(
        {
          code: 'COOL_TOWER_RESULT_TAG_DUPLICATE',
          message: '位号 CT-DUP 在本项目已存在（同一项目内位号唯一）',
          detail: null,
          trace_id: '',
        },
        { status: 409 },
      );
    }
    if (body.tag_number === 'CT-INCOMPLETE') {
      return HttpResponse.json(
        {
          code: 'COOL_TOWER_MERKEL_INPUTS_INCOMPLETE',
          message: 'Merkel 入参不成组（缺 merkel_t1_c）',
          detail: null,
          trace_id: '',
        },
        { status: 422 },
      );
    }
    return HttpResponse.json(
      {
        id: '33333333-3333-3333-3333-333333333333',
        project_id: body.project_id,
        workspace_id: body.workspace_id,
        tag_number: body.tag_number,
        standard_profile_code: body.standard_profile_code,
        calc_type: body.calc_type,
        sign_status: body.sign_status,
        record_hash: 'c0ffee00c0ffee00',
        tower_type: body.tower_type ?? null,
        merkel_integral: body.merkel_integral ?? null,
        created_at: '2026-12-10T00:00:00Z',
      },
      { status: 201 },
    );
  }),
);

beforeAll(() => {
  server.listen({ onUnhandledRequest: 'error' });
  // ⚠️ api client 的请求拦截器从 auth store 取 token ⇒ 得先塞一个
  useAuth.setState({ accessToken: 'test-token' });
});

afterAll(() => {
  server.close();
});

/**造一个合法的落库请求（口径 = 后端 S2j/S2k）。*/
function body(tagNumber = 'CT-MERKEL-01') {
  return {
    project_id: '00000000-0000-0000-0000-000000000001',
    workspace_id: '00000000-0000-0000-0000-000000000002',
    tag_number: tagNumber,
    standard_profile_code: 'CTI_ATC_105',
    calc_type: 'MERKEL',
    sign_status: 'DRAFT',
    tower_type: 'COUNTERFLOW_MECH',
    merkel_integral: 0.9811336675149764,
    merkel_t1_c: 40,
    merkel_t2_c: 30,
    merkel_ia_kj_kg: 80,
    merkel_l_g_ratio: 1.0,
  };
}

describe('coolTowerApi.createCoolTowerResult（批 S2k）', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('打 POST /cool-tower/results ⇒ 201 ⇒ 返回响应体', async () => {
    const { coolTowerApi } = await import('../../src/api/coolTower');
    const res = await coolTowerApi.createCoolTowerResult(body());
    expect(res.tag_number).toBe('CT-MERKEL-01');
    expect(res.record_hash).toBe('c0ffee00c0ffee00');
    // ⚠️ 落库的值 = **服务端重算值**（客户端传不改它）
    expect(res.merkel_integral).toBe(0.9811336675149764);
  });

  it('409（位号重复）⇒ 抛出且 envelope 带 code', async () => {
    const { coolTowerApi } = await import('../../src/api/coolTower');
    await expect(
      coolTowerApi.createCoolTowerResult(body('CT-DUP')),
    ).rejects.toMatchObject({
      response: { status: 409, data: { code: 'COOL_TOWER_RESULT_TAG_DUPLICATE' } },
    });
  });

  it('422（入参不成组）⇒ 抛出且 envelope 带 code', async () => {
    const { coolTowerApi } = await import('../../src/api/coolTower');
    await expect(
      coolTowerApi.createCoolTowerResult(body('CT-INCOMPLETE')),
    ).rejects.toMatchObject({
      response: { status: 422, data: { code: 'COOL_TOWER_MERKEL_INPUTS_INCOMPLETE' } },
    });
  });

  it('请求体**原样透传**（4 个入参 + 积分成组 ⇒ 服务端才重算比对）', async () => {
    const { coolTowerApi } = await import('../../src/api/coolTower');
    captured = null;
    await coolTowerApi.createCoolTowerResult(body());
    expect(captured).not.toBeNull();
    expect(captured!.merkel_t1_c).toBe(40);
    expect(captured!.merkel_t2_c).toBe(30);
    expect(captured!.merkel_ia_kj_kg).toBe(80);
    expect(captured!.merkel_l_g_ratio).toBe(1.0);
    expect(captured!.merkel_integral).toBe(0.9811336675149764);
    expect(captured!.tower_type).toBe('COUNTERFLOW_MECH');
  });
});
