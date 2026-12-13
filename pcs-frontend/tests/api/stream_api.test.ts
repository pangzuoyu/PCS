/**
 * streamApi 真跑测试（P5 frontend 全栈收口 / OPEN-6 · TODO-109 收口后）。
 *
 * 覆盖：
 * 1. `list` 路径正确（/projects/{projectId}/streams）
 * 2. 响应 `StreamResponse[]` 直接 resolve（不包 envelope）
 *
 * ⚠️ **响应形状按契约**（`StreamResponse`）⇒ ⇒ ⇒ fixture 里**没有** `tag_number`
 * —— 物流是**流量**不是设备，位号是**计算记录**的字段
 * ⇒ ⇒ ⇒ 前端标签读 `stream_name`（契约叫它「管段物流号」）。
 */
import { describe, it, expect, beforeAll, afterAll, afterEach } from 'vitest';
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

import { streamApi } from '../../src/api/stream';

const PROJECT = '00000000-0000-0000-0000-000000000001';

/** 契约 `StreamResponse` 的**必填**字段（缺一个就与真后端不符）。 */
const seedStreams = [
  {
    stream_id: 's-101',
    stream_name: 'S-101',
    case_type: 'NORMAL',
    data_mode: 'CHEMICAL',
    source_type: 'MANUAL',
    sign_status: 'CHECKED',
    approval_depth: 2,
    record_hash: 'a1b2c3d4e5f6789',
    created_at: '2026-09-15T08:00:00Z',
    phase: 'LIQUID',
  },
  {
    stream_id: 's-102',
    stream_name: 'S-102',
    case_type: 'NORMAL',
    data_mode: 'CHEMICAL',
    source_type: 'MANUAL',
    sign_status: 'CHECKED',
    approval_depth: 2,
    record_hash: 'b2c3d4e5f678901',
    created_at: '2026-09-15T08:00:00Z',
    phase: 'VAPOR',
  },
];

// axios baseURL = '/api/v1' → 相对路径，由 MSW 拦截
const server = setupServer(
  http.get(`/api/v1/projects/${PROJECT}/streams`, () => HttpResponse.json(seedStreams)),
);

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe('streamApi (P5 frontend / OPEN-6)', () => {
  it('list 命中 /projects/{projectId}/streams', async () => {
    const list = await streamApi.list(PROJECT);
    expect(Array.isArray(list)).toBe(true);
    expect(list).toHaveLength(2);
    expect(list[0].stream_id).toBe('s-101');
    // ⚠️ 标签取 `stream_name`（契约叫它「管段物流号」）
    expect(list[0].stream_name).toBe('S-101');
    expect(list[1].phase).toBe('VAPOR');
  });

  it('四项筛选**透传给后端**（SPEC §7.7.1 · 后端按 AND 组合）', async () => {
    const seen = new URLSearchParams();
    const s2 = setupServer(
      http.get(`/api/v1/projects/${PROJECT}/streams`, ({ request }) => {
        const q = new URL(request.url).searchParams;
        seen.set('case_type', q.get('case_type') ?? '');
        seen.set('phase', q.get('phase') ?? '');
        seen.set('sign_status', q.get('sign_status') ?? '');
        seen.set('source', q.get('source') ?? '');
        return HttpResponse.json([]);
      }),
    );
    s2.listen({ onUnhandledRequest: 'bypass' });
    try {
      await streamApi.list(PROJECT, {
        case_type: 'NORMAL',
        phase: 'LIQUID',
        sign_status: 'CHECKED',
        source: 'MANUAL',
      });
    } finally {
      s2.close();
    }
    expect(seen.get('case_type')).toBe('NORMAL');
    expect(seen.get('phase')).toBe('LIQUID');
    expect(seen.get('sign_status')).toBe('CHECKED');
    expect(seen.get('source')).toBe('MANUAL');
  });
});
