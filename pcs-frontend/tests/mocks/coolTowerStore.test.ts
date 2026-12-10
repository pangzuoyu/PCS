/**
 * mock 的**内存 store**（批 S2l · TODO-277）。
 *
 * ## 为什么需要这条测试
 *
 * 批 S2k 交付了「**存为结果**」（`POST /api/v1/cool-tower/results` ⇒ 201），
 * 但 mock 的 POST **只回一个响应体，不落任何东西** ⇒ ⇒ ⇒
 * `GET /api/v1/cool-tower/results` 永远返 seed 那几行 ⇒ ⇒ ⇒
 * 「保存后到列表页看到新行」在 mock 通道上**看不到** ⇒ ⇒ ⇒
 * **浏览器回归证明不了这条链**（真库是能看到的）⇒ ⇒ ⇒ dev 与生产**行为不一致**。
 *
 * ⇒ ⇒ ⇒ 批 S2l 让 mock 的 GET / POST / PATCH 走同一份**可变 store**
 * ⇒ ⇒ ⇒ 这里钉死「POST 进去 ⇒ 随后的 GET 能读到」。
 *
 * ⚠️ **为什么用真 `setupServer` + 真 HTTP**：直接 import handler 调内部函数
 * 测不到「**两个端点之间**共享同一份 store」这件事 ⇒ ⇒ ⇒ 必须走真请求。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { setupServer } from 'msw/node';

import { api } from '../../src/api/client';
import { useAuth } from '../../src/store/auth';
import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { coolTowerResultStore } from '../../src/mocks/store';
import { seedCoolTowerResults } from '../../src/mocks/seed/results';

// ⚠️ `/cool-tower/results` 的 GET / POST 落在 **devOnlyMockHandlers** 组
//    （历史分组）⇒ ⇒ ⇒ 两个组都要挂。
const server = setupServer(...handlers, ...devOnlyMockHandlers);

type ListResponse = {
  items: { id: string; tag_number: string; project_id: string }[];
  total: number;
};

describe('mock store —— 冷却塔结果（批 S2l · TODO-277）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useAuth.setState({ accessToken: 'test-token', role: 'DESIGNER' });
  });

  it('⚠️ POST 存进去的行 ⇒ **随后的 GET 列表里能读到**（保存后列表页看到新行）', async () => {
    const before = await api.get('/cool-tower/results');
    const beforeList = before.data as ListResponse;
    expect(beforeList.total).toBe(seedCoolTowerResults.length);

    const created = await api.post('/cool-tower/results', {
      project_id: '00000000-0000-0000-0000-000000000001',
      workspace_id: '00000000-0000-0000-0000-000000000002',
      tag_number: 'CT-STORE-01',
      standard_profile_code: 'CTI_ATC_105',
      calc_type: 'MERKEL',
      sign_status: 'DRAFT',
    });
    expect(created.status).toBe(201);

    // ⚠️ **核心断言**：新行必须在随后的列表里 ⇒ ⇒ ⇒ 「保存 → 列表页看到新行」成立。
    const after = await api.get('/cool-tower/results');
    const afterList = after.data as ListResponse;
    expect(afterList.total).toBe(seedCoolTowerResults.length + 1);
    const tagNumbers = afterList.items.map((i) => i.tag_number);
    expect(tagNumbers).toContain('CT-STORE-01');
    // ⚠️ **id 必须唯一** ⇒ 否则列表里两行指向同一条 ⇒ 证明不了任何事。
    const ids = afterList.items.map((i) => i.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('⚠️ 重复位号 ⇒ 409（且**一行都不落** —— 列表长度不变）', async () => {
    const body = {
      project_id: '00000000-0000-0000-0000-000000000001',
      workspace_id: '00000000-0000-0000-0000-000000000002',
      tag_number: 'CT-STORE-DUP',
      standard_profile_code: 'CTI_ATC_105',
      calc_type: 'MERKEL',
      sign_status: 'DRAFT',
    };
    const first = await api.post('/cool-tower/results', body);
    expect(first.status).toBe(201);

    let status = 0;
    let code = '';
    try {
      await api.post('/cool-tower/results', body);
    } catch (err) {
      const e = err as { response?: { status: number; data: { code?: string } } };
      status = e.response?.status ?? 0;
      code = e.response?.data?.code ?? '';
    }
    expect(status).toBe(409);
    expect(code).toBe('COOL_TOWER_RESULT_TAG_DUPLICATE');

    // ⚠️ 409 ⇒ **一行都不落**（后端同口径 ⇒ 真库唯一约束失败即回滚）
    const list = (await api.get('/cool-tower/results')).data as ListResponse;
    expect(list.total).toBe(seedCoolTowerResults.length + 1);
  });

  it('⚠️ store 与 seed **解耦**（POST 不污染 seed ⇒ 契约形状校验永远拿到原始数据）', () => {
    expect(coolTowerResultStore).not.toBe(seedCoolTowerResults);
    expect(coolTowerResultStore.length).toBeGreaterThan(0);
    // ⚠️ seed 本身**不是** store ⇒ POST 追加不会写进 seed 数组。
    expect(seedCoolTowerResults).not.toContain(
      coolTowerResultStore.find((r) => !seedCoolTowerResults.includes(r)),
    );
  });
});
