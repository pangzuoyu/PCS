/**
 * `equipListApi.publish` 的**端点形状**（完全清理批 3 · `TODO-312`）。
 *
 * ## 这组测试抓的是两件事
 *
 * ① **打错端点 / 打错字段** —— `accept_window` 的字段名是
 * `window_seconds` + `reason`（**不是** camelCase）⇒ 改成 `windowSeconds`
 * ⇒ FastAPI **静默忽略** ⇒ 后端拿不到声明 ⇒ 窗口开着 ⇒ 409 ⇒
 * 前端以为「声明了」而后端说「没声明」⇒ ⇒ ⇒ 排查方向直接跑偏。
 *
 * ② **409 的 `detail` 拿不拿得到** —— axios 默认**只收 2xx** ⇒ 409 会
 * 抛异常 ⇒ ⇒ ⇒ `catch` 里必须能读到 `err.response.data.detail`
 * ⇒ ⇒ ⇒ 那才是**窗口快照**（前端靠它渲染「哪几台在窗口里」）。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { equipListApi } from '../../src/api/equipList';

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';

let lastUrl = '';
let lastMethod = '';
let lastBody: unknown = null;

const MOCK_WINDOW = {
  syncing_count: 1,
  need_recalc_count: 0,
  syncing_equipment_ids: ['33333333-3333-4333-8333-333333333334'],
  need_recalc_equipment_ids: [],
  total_equipment_count: 3,
  not_checked_count: 2,
  not_checked_equipment_ids: [
    '33333333-3333-4333-8333-333333333333',
    '33333333-3333-4333-8333-333333333335',
  ],
  unknown_source_count: 0,
  unknown_source_equipment_ids: [],
  window_age_seconds: 42,
  oldest_change_at: '2026-12-19T01:00:00Z',
};

const server = setupServer(
  http.get('/api/v1/equipment-list/publish/preview', ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    return HttpResponse.json(MOCK_WINDOW);
  }),
  http.post('/api/v1/equipment-list/publish', async ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    lastBody = await request.json();
    if ((lastBody as { accept_window?: unknown } | null)?.accept_window) {
      return HttpResponse.json({
        deliverable_id: '44444444-4444-4444-8444-444444444444',
        deliverable_version_id: '55555555-5555-4555-8555-555555555555',
        doc_no: 'P-DEMO-EQUIP_LIST-001',
        rev: '1',
        sign_state: 'PENDING',
        window: MOCK_WINDOW,
        accepted_window: { window_seconds: 120, reason: '业主同意带窗口发布' },
      });
    }
    return HttpResponse.json(
      {
        code: 'EQUIP_LIST_PUBLISH_WINDOW_OPEN',
        message: '来源已变、设备未跟上 ⇒ 窗口开着',
        detail: MOCK_WINDOW,
      },
      { status: 409 },
    );
  }),
  http.patch('/api/v1/equipment-list/:equipmentId/power-reference', async ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    lastBody = await request.json();
    return HttpResponse.json({
      equipment_id: '33333333-3333-4333-8333-333333333333',
      equipment_type_project_id: '00000000-0000-0000-0000-000000000001',
      type_code: 'PUMP',
      equipment_name: 'E2E 种子泵',
      equipment_description: null,
      tag_number: 'P-101A/B',
      vendor: null,
      vendor_model: null,
      source_module: 'PUMP',
      source_service: null,
      source_record_id: null,
      procurement_status: null,
      installation_location: null,
      net_weight: null,
      equipment_status: 'N',
      sign_status: 'DRAFT',
      actual_data_status: 'NOT_ENTERED',
      source_sign_status: null,
      project_id: PROJECT_ID,
      workspace_id: '00000000-0000-0000-0000-000000000002',
      created_at: '2026-11-19T02:00:00Z',
      updated_at: '2026-11-19T02:00:00Z',
      power_reference: {
        electrical_spec_key: 'elec_1',
        load_type: 'MOTOR',
        voltage_v: 380,
        secondary_voltage_v: null,
        phases: 3,
        wires: 3,
        frequency_hz: 50,
        earthing: 'TN-S',
        notes: null,
      },
    });
  }),
);

describe('equipListApi.publish —— 端点形状 + 请求体逐字', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    lastUrl = '';
    lastMethod = '';
    lastBody = null;
  });

  it('publish ⇒ POST /equipment-list/publish + 请求体逐字', async () => {
    const res = await equipListApi.publish({
      project_id: PROJECT_ID,
      accept_window: { window_seconds: 120, reason: '业主同意带窗口发布' },
    });

    expect(lastMethod).toBe('POST');
    expect(lastUrl).toContain('/api/v1/equipment-list/publish');
    // ⚠️ **字段名逐字** —— `window_seconds` / `reason`（不是 camelCase）
    expect(lastBody).toEqual({
      project_id: PROJECT_ID,
      accept_window: { window_seconds: 120, reason: '业主同意带窗口发布' },
    });
    expect(res.sign_state).toBe('PENDING');
    expect(res.window.syncing_count).toBe(1);
  });

  it('不声明窗口 ⇒ 409 ⇒ **detail** 里带窗口快照（前端靠它渲染「哪几台在窗口里」）', async () => {
    await expect(equipListApi.publish({ project_id: PROJECT_ID })).rejects.toThrow();

    // ⚠️ axios 只收 2xx ⇒ 409 是**抛**出来的 ⇒ 必须从 `response.data.detail` 读
    let detail: unknown = null;
    let code: unknown = null;
    try {
      await equipListApi.publish({ project_id: PROJECT_ID });
    } catch (err) {
      const ax = err as { response?: { data?: { detail?: unknown; code?: unknown } } };
      detail = ax.response?.data?.detail ?? null;
      code = ax.response?.data?.code ?? null;
    }
    expect(code).toBe('EQUIP_LIST_PUBLISH_WINDOW_OPEN');
    expect(detail).toMatchObject({
      syncing_count: 1,
      not_checked_count: 2,
      unknown_source_count: 0,
    });
    expect((detail as { syncing_equipment_ids: string[] }).syncing_equipment_ids).toHaveLength(1);
  });
});

describe('equipListApi.preview —— 预览端点形状（TODO-353）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    lastUrl = '';
    lastMethod = '';
    lastBody = null;
  });

  it('preview ⇒ GET /equipment-list/publish/preview?project_id=…', async () => {
    const res = await equipListApi.preview(PROJECT_ID);

    expect(lastMethod).toBe('GET');
    expect(lastUrl).toContain('/api/v1/equipment-list/publish/preview');
    expect(new URL(lastUrl).searchParams.get('project_id')).toBe(PROJECT_ID);
    expect(res.unknown_source_count).toBe(0);
    expect(res.total_equipment_count).toBe(3);
  });
});

describe('equipListApi.setPowerReference —— 电力规格引用端点形状', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    lastUrl = '';
    lastMethod = '';
    lastBody = null;
  });

  it('PATCH /equipment-list/:id/power-reference，请求体为 electrical_spec_key', async () => {
    const res = await equipListApi.setPowerReference(
      '33333333-3333-4333-8333-333333333333',
      { electrical_spec_key: 'elec_1' },
    );

    expect(lastMethod).toBe('PATCH');
    expect(lastUrl).toContain(
      '/api/v1/equipment-list/33333333-3333-4333-8333-333333333333/power-reference',
    );
    expect(lastBody).toEqual({ electrical_spec_key: 'elec_1' });
    expect(res.power_reference?.voltage_v).toBe(380);
  });

  it('清空引用 ⇒ 请求体发送 null', async () => {
    await equipListApi.setPowerReference('33333333-3333-4333-8333-333333333333', {
      electrical_spec_key: null,
    });
    expect(lastBody).toEqual({ electrical_spec_key: null });
  });
});
