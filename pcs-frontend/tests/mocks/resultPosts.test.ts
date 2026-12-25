/**
 * 6 类结果记录的 mock POST（TODO-278）。
 *
 * ## 为什么需要这条测试
 *
 * TODO-277（批 S2l）只把**冷却塔**的 mock POST 变成有状态（落进
 * `src/mocks/store.ts` 的可变 store）⇒ ⇒ ⇒「保存后到列表页看到新行」
 * **只对冷却塔成立**。
 *
 * ⚠️ **契约里 6 类结果记录都有 `POST /{module}/results`**（201）⇒ ⇒ ⇒
 * mock 通道缺这 5 个端点 ⇒ ⇒ ⇒ 前端**一旦**加上「存为结果」就会在 dev
 * 通道撞 404 ⇒ ⇒ ⇒ dev 与生产行为不一致（这正是 TODO-277 的原始问题）。
 *
 * ⇒ ⇒ ⇒ 这里钉死「**POST 进去 ⇒ 随后的 GET 列表里能读到**」，
 * 且 5 个模块**逐个**钉（不是一个共用示例）。
 *
 * ⚠️ **用真 `setupServer` + 真 HTTP**：直接 import handler 调内部函数
 * 测不到「**两个端点之间**共享同一份 store」⇒ ⇒ ⇒ 必须走真请求。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { setupServer } from 'msw/node';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { api } from '../../src/api/client';
import { useAuth } from '../../src/store/auth';
import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { resultPostHandlers } from '../../src/mocks/results';

const server = setupServer(...handlers, ...devOnlyMockHandlers, ...resultPostHandlers);

type ListResponse = {
  items: { id?: string; result_id?: string; tag_number?: string }[];
  total: number;
};

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const WORKSPACE_ID = '00000000-0000-0000-0000-000000000002';

async function listOf(base: string): Promise<ListResponse> {
  return (await api.get(base)).data as ListResponse;
}

async function postOf(base: string, body: unknown): Promise<{ status: number; code: string }> {
  try {
    const res = await api.post(base, body);
    return { status: res.status, code: '' };
  } catch (err) {
    const e = err as { response?: { status: number; data?: { code?: string } } };
    return { status: e.response?.status ?? 0, code: e.response?.data?.code ?? '' };
  }
}

describe('mock 结果记录 POST（TODO-278）—— 5 类模块「保存后看到新行」', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useAuth.setState({ accessToken: 'test-token', role: 'DESIGNER' });
  });

  it('flare：POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行', async () => {
    const before = await listOf('/flare/results');
    const res = await api.post('/flare/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'FL-NEW-01',
      standard_profile_code: 'API_521',
      calc_type: 'RELIEF_SUMMARY',
      sign_status: 'DRAFT',
      total_relief_load_kg_h: 2000,
    });
    expect(res.status).toBe(201);

    const after = await listOf('/flare/results');
    expect(after.total).toBe(before.total + 1);
    expect(after.items.map((i) => i.tag_number)).toContain('FL-NEW-01');
    // ⚠️ **主键必须唯一** ⇒ 否则列表里两行指向同一条 ⇒ 证明不了任何事。
    const ids = after.items.map((i) => i.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('psychro：POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行', async () => {
    const before = await listOf('/psychro/results');
    const res = await api.post('/psychro/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'PS-NEW-01',
      calc_type: 'HUMIDITY_RATIO',
      humidity_ratio_kg_kg: 0.009,
    });
    expect(res.status).toBe(201);

    const after = await listOf('/psychro/results');
    expect(after.total).toBe(before.total + 1);
    expect(after.items.map((i) => i.tag_number)).toContain('PS-NEW-01');
  });

  it('filtration：POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行', async () => {
    const before = await listOf('/filtration/results');
    const res = await api.post('/filtration/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'F-NEW-01',
      filter_type: 'BAG',
      media_type: 'POLYESTER',
      area: 10,
      cycle_time: 20,
      pressure_drop: 150,
    });
    expect(res.status).toBe(201);

    const after = await listOf('/filtration/results');
    expect(after.total).toBe(before.total + 1);
    expect(after.items.map((i) => i.tag_number)).toContain('F-NEW-01');
  });

  it('open-channel：POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行', async () => {
    const before = await listOf('/open-channel/results');
    const res = await api.post('/open-channel/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'CH-NEW-01',
      channel_type: 'RECTANGULAR',
      cross_section_json: { width: 2, depth: 1 },
      flow_rate: 3,
      depth: 0.5,
      velocity: 1.2,
      slope: 0.001,
    });
    expect(res.status).toBe(201);

    const after = await listOf('/open-channel/results');
    expect(after.total).toBe(before.total + 1);
    expect(after.items.map((i) => i.tag_number)).toContain('CH-NEW-01');
  });

  it('cost-est：POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行', async () => {
    const before = await listOf('/cost-est/results');
    const res = await api.post('/cost-est/results', {
      equipment_id: '88888888-8888-8888-8888-888888888888',
      estimated_cost: 400000,
    });
    expect(res.status).toBe(201);

    const after = await listOf('/cost-est/results');
    expect(after.total).toBe(before.total + 1);
  });

  it('flare：缺必填字段 ⇒ 422 VALIDATION_ERROR（且**一行都不落**）', async () => {
    const before = await listOf('/flare/results');
    const { status, code } = await postOf('/flare/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'FL-BAD-01',
      total_relief_load_kg_h: 2000,
    });
    expect(status).toBe(422);
    expect(code).toBe('VALIDATION_ERROR');
    expect((await listOf('/flare/results')).total).toBe(before.total);
  });

  it('flare：没有业务字段 ⇒ 422 FLARE_PERSIST_INPUT_ERROR（后端同口径）', async () => {
    const before = await listOf('/flare/results');
    const { status, code } = await postOf('/flare/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'FL-BAD-02',
      calc_type: 'RELIEF_SUMMARY',
    });
    expect(status).toBe(422);
    expect(code).toBe('FLARE_PERSIST_INPUT_ERROR');
    expect((await listOf('/flare/results')).total).toBe(before.total);
  });

  it('psychro：没有业务字段 ⇒ 422 PSYCHRO_PERSIST_INPUT_ERROR', async () => {
    const before = await listOf('/psychro/results');
    const { status, code } = await postOf('/psychro/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'PS-BAD-01',
      calc_type: 'HUMIDITY_RATIO',
    });
    expect(status).toBe(422);
    expect(code).toBe('PSYCHRO_PERSIST_INPUT_ERROR');
    expect((await listOf('/psychro/results')).total).toBe(before.total);
  });

  it('flare：非法 sign_status ⇒ 422 FLARE_RESULT_SIGN_STATUS_INVALID', async () => {
    const before = await listOf('/flare/results');
    const { status, code } = await postOf('/flare/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'FL-BAD-03',
      calc_type: 'RELIEF_SUMMARY',
      sign_status: 'NOT_A_STATUS',
      total_relief_load_kg_h: 2000,
    });
    expect(status).toBe(422);
    expect(code).toBe('FLARE_RESULT_SIGN_STATUS_INVALID');
    expect((await listOf('/flare/results')).total).toBe(before.total);
  });

  it('无 token ⇒ 401（且**一行都不落**）', async () => {    const before = await listOf('/flare/results');
    useAuth.setState({ accessToken: '', role: 'DESIGNER' });
    const { status, code } = await postOf('/flare/results', {
      project_id: PROJECT_ID,
      workspace_id: WORKSPACE_ID,
      tag_number: 'FL-NO-AUTH',
      calc_type: 'RELIEF_SUMMARY',
      total_relief_load_kg_h: 2000,
    });
    expect(status).toBe(401);
    expect(code).toBe('MISSING_BEARER');
    useAuth.setState({ accessToken: 'test-token', role: 'DESIGNER' });
    expect((await listOf('/flare/results')).total).toBe(before.total);
  });

  it('6 个 handler 的路径都在 OpenAPI 里（防 typo ⇒ 契约漂移可见）', () => {
    const openapi = JSON.parse(
      readFileSync(resolve(process.cwd(), 'openapi.snapshot.json'), 'utf8'),
    );
    expect(resultPostHandlers).toHaveLength(6);
    for (const h of resultPostHandlers) {
      const path = (h as { info?: { path?: string } }).info?.path;
      expect(path, 'handler missing path').toBeDefined();
      const normalized = path!.replace(/:([A-Za-z0-9_]+)/g, '{$1}');
      expect(openapi.paths[normalized], `OpenAPI missing ${normalized}`).toBeDefined();
      // ⚠️ 必须是 **POST**（契约里 6 类结果记录都有 POST /{module}/results）。
      expect(openapi.paths[normalized].post, `${normalized} has no POST`).toBeDefined();
    }
  });
});
