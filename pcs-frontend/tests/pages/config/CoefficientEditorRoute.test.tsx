/**
 * CoefficientEditorRoute —— 系数表编辑器接入配置资产端点。
 *
 * 覆盖：列表/详情回填、保存追加版本、PUBLISHED 走 fork、新建系数表走 POST /assets。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { CoefficientEditorRoute } from '../../../src/pages/routeWrappers';
import { useAuth } from '../../../src/store/auth';

const ASSET_ID = '00000000-0000-0000-0000-000000000031';
const NEW_ID = '00000000-0000-0000-0000-000000000032';

let status = 'DRAFT';
let versionCalls: unknown[] = [];
let forkCalls: unknown[] = [];
let createCalls: unknown[] = [];

const asset = () => ({
  asset_id: ASSET_ID,
  category: 'CATEGORY_3',
  asset_subtype: null,
  name: '换热器污垢系数表',
  status,
  current_version: 'v2',
});

const detail = () => ({
  asset: asset(),
  versions: [
    {
      version_id: `${ASSET_ID}-v2`,
      asset_id: ASSET_ID,
      version_code: 'v2',
      status,
      content_json: {
        rows: [
          {
            row_id: 'r1',
            condition: 'T 20~150℃',
            factor_a: 1.2,
            factor_b: 0.35,
            source: 'TEMA RGP-T-2.4',
          },
        ],
      },
      parent_version_id: `${ASSET_ID}-v1`,
      change_note: null,
      created_by: 'alice',
      created_at: '2026-12-20T10:00:00',
    },
    {
      version_id: `${ASSET_ID}-v1`,
      asset_id: ASSET_ID,
      version_code: 'v1',
      status: 'PUBLISHED',
      content_json: {
        rows: [
          {
            row_id: 'r1',
            condition: 'T 20~150℃',
            factor_a: 1.1,
            factor_b: 0.3,
            source: 'TEMA RGP-T-2.4',
          },
        ],
      },
      parent_version_id: null,
      change_note: null,
      created_by: 'alice',
      created_at: '2026-12-19T10:00:00',
    },
  ],
  approvals: [],
});

const server = setupServer(
  http.get('/api/v1/config/assets', ({ request }) => {
    const category = new URL(request.url).searchParams.get('category');
    return HttpResponse.json(category === 'CATEGORY_3' ? [asset()] : []);
  }),
  http.get(`/api/v1/config/assets/${ASSET_ID}`, () => HttpResponse.json(detail())),
  http.post(`/api/v1/config/assets/${ASSET_ID}/versions`, async ({ request }) => {
    versionCalls.push(await request.json());
    return HttpResponse.json(
      {
        version_id: `${ASSET_ID}-v3`,
        asset_id: ASSET_ID,
        version_code: 'v3',
        status: 'DRAFT',
        content_json: {},
      },
      { status: 201 },
    );
  }),
  http.post(`/api/v1/config/assets/${ASSET_ID}/fork`, async ({ request }) => {
    forkCalls.push(await request.json());
    return HttpResponse.json(
      {
        version_id: `${ASSET_ID}-v3`,
        asset_id: ASSET_ID,
        version_code: 'v3',
        status: 'DRAFT',
        content_json: {},
      },
      { status: 201 },
    );
  }),
  http.post('/api/v1/config/assets', async ({ request }) => {
    createCalls.push(await request.json());
    return HttpResponse.json(
      {
        asset_id: NEW_ID,
        category: 'CATEGORY_3',
        asset_subtype: null,
        name: '新系数表',
        status: 'DRAFT',
        current_version: 'v1',
      },
      { status: 201 },
    );
  }),
  http.get(`/api/v1/config/assets/${NEW_ID}`, () =>
    HttpResponse.json({
      asset: {
        asset_id: NEW_ID,
        category: 'CATEGORY_3',
        asset_subtype: null,
        name: '新系数表',
        status: 'DRAFT',
        current_version: 'v1',
      },
      versions: [
        {
          version_id: `${NEW_ID}-v1`,
          asset_id: NEW_ID,
          version_code: 'v1',
          status: 'DRAFT',
          content_json: { rows: [] },
        },
      ],
      approvals: [],
    }),
  ),
);

describe('CoefficientEditorRoute', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    status = 'DRAFT';
    versionCalls = [];
    forkCalls = [];
    createCalls = [];
    useAuth.getState().setSession({
      access_token: 'token-alice',
      refresh_token: 'refresh-alice',
      username: 'alice',
      role: 'DESIGNER',
      user_id: '00000000-0000-0000-0000-0000000a11ce',
    });
  });

  it('加载系数表并回填行与版本对比', async () => {
    render(<CoefficientEditorRoute />);
    await waitFor(() =>
      expect(
        (screen.getAllByTestId('coefficient-cond-input')[0] as HTMLInputElement).value,
      ).toBe('T 20~150℃'),
    );
    expect(screen.getByTestId('coefficient-status').textContent).toContain('换热器污垢系数表');
    expect(screen.getByTestId('coefficient-diff-panel')).toBeTruthy();
  });

  it('保存现有系数表追加新版本', async () => {
    render(<CoefficientEditorRoute />);
    await waitFor(() =>
      expect(screen.getAllByTestId('coefficient-cond-input').length).toBeGreaterThan(0),
    );
    fireEvent.change(screen.getAllByTestId('coefficient-cond-input')[0], {
      target: { value: 'T > 150℃' },
    });
    fireEvent.click(screen.getByTestId('coefficient-save-btn'));
    await waitFor(() => expect(versionCalls.length).toBe(1));
    const body = versionCalls[0] as { content_json: { rows: Array<{ condition: string }> } };
    expect(body.content_json.rows[0].condition).toBe('T > 150℃');
    expect(await screen.findByTestId('coefficient-saved-note')).toBeTruthy();
  });

  it('PUBLISHED 系数表保存走 fork', async () => {
    status = 'PUBLISHED';
    render(<CoefficientEditorRoute />);
    await waitFor(() =>
      expect(screen.getAllByTestId('coefficient-cond-input').length).toBeGreaterThan(0),
    );
    fireEvent.click(screen.getByTestId('coefficient-save-btn'));
    await waitFor(() => expect(forkCalls.length).toBe(1));
    expect(versionCalls.length).toBe(0);
  });

  it('新建系数表调用 POST /config/assets', async () => {
    render(<CoefficientEditorRoute />);
    await waitFor(() =>
      expect((screen.getByTestId('coefficient-status') as HTMLElement).textContent).toContain(
        '换热器污垢系数表',
      ),
    );
    fireEvent.click(screen.getByTestId('coefficient-new-btn'));
    fireEvent.change(screen.getByTestId('coefficient-new-name-input'), {
      target: { value: '新系数表' },
    });
    fireEvent.click(screen.getByTestId('coefficient-add-row'));
    fireEvent.change(screen.getAllByTestId('coefficient-cond-input')[0], {
      target: { value: 'P < 1MPa' },
    });
    fireEvent.click(screen.getByTestId('coefficient-save-btn'));
    await waitFor(() => expect(createCalls.length).toBe(1));
    const body = createCalls[0] as {
      category: string;
      name: string;
      content_json: { rows: Array<{ condition: string }> };
    };
    expect(body.category).toBe('CATEGORY_3');
    expect(body.name).toBe('新系数表');
    expect(body.content_json.rows[0].condition).toBe('P < 1MPa');
  });
});
