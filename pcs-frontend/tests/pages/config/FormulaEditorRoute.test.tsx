/**
 * FormulaEditorRoute —— 公式编辑器接入配置资产端点。
 *
 * 覆盖：列表/详情回填、保存追加版本、PUBLISHED 走 fork、新建公式走 POST /assets。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { FormulaEditorRoute } from '../../../src/pages/routeWrappers';
import { useAuth } from '../../../src/store/auth';

const ASSET_ID = '00000000-0000-0000-0000-000000000021';
const NEW_ID = '00000000-0000-0000-0000-000000000022';

let status = 'DRAFT';
let versionCalls: unknown[] = [];
let forkCalls: unknown[] = [];
let createCalls: unknown[] = [];

const asset = () => ({
  asset_id: ASSET_ID,
  category: 'CATEGORY_2',
  asset_subtype: null,
  name: 'Antoine 方程',
  status,
  current_version: 'v1',
});

const detail = () => ({
  asset: asset(),
  versions: [
    {
      version_id: `${ASSET_ID}-v1`,
      asset_id: ASSET_ID,
      version_code: 'v1',
      status,
      content_json: {
        name: 'Antoine 方程',
        module: 'FLASH',
        expression: 'P = A - B / (T + C)',
        parameters_json: {
          parameters: [{ name: 'A', unit: 'kPa', default: 101.3 }],
        },
        preconditions: [],
        standard_source: 'Antoine',
        unit_tests_json: { unit_tests: [{ params: { A: 1 }, expected: 1 }] },
      },
      parent_version_id: null,
      change_note: null,
      created_by: 'alice',
      created_at: '2026-12-20T10:00:00',
    },
  ],
  approvals: [],
});

const server = setupServer(
  http.get('/api/v1/config/assets', ({ request }) => {
    const category = new URL(request.url).searchParams.get('category');
    return HttpResponse.json(category === 'CATEGORY_2' ? [asset()] : []);
  }),
  http.get(`/api/v1/config/assets/${ASSET_ID}`, () => HttpResponse.json(detail())),
  http.post(`/api/v1/config/assets/${ASSET_ID}/versions`, async ({ request }) => {
    versionCalls.push(await request.json());
    return HttpResponse.json(
      {
        version_id: `${ASSET_ID}-v2`,
        asset_id: ASSET_ID,
        version_code: 'v2',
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
        version_id: `${ASSET_ID}-v2`,
        asset_id: ASSET_ID,
        version_code: 'v2',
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
        category: 'CATEGORY_2',
        asset_subtype: null,
        name: '新公式',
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
        category: 'CATEGORY_2',
        asset_subtype: null,
        name: '新公式',
        status: 'DRAFT',
        current_version: 'v1',
      },
      versions: [
        {
          version_id: `${NEW_ID}-v1`,
          asset_id: NEW_ID,
          version_code: 'v1',
          status: 'DRAFT',
          content_json: { name: '新公式', expression: 'x + 1' },
        },
      ],
      approvals: [],
    }),
  ),
);

describe('FormulaEditorRoute', () => {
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

  it('加载公式资产并回填表达式', async () => {
    render(<FormulaEditorRoute />);
    await waitFor(() =>
      expect(
        (screen.getByTestId('formula-expression-input') as HTMLTextAreaElement).value,
      ).toBe('P = A - B / (T + C)'),
    );
    expect((screen.getByTestId('formula-name-input') as HTMLInputElement).value).toBe(
      'Antoine 方程',
    );
  });

  it('保存现有公式新增版本', async () => {
    render(<FormulaEditorRoute />);
    await waitFor(() =>
      expect(
        (screen.getByTestId('formula-expression-input') as HTMLTextAreaElement).value,
      ).toContain('P = A'),
    );
    const input = screen.getByTestId('formula-expression-input') as HTMLTextAreaElement;
    fireEvent.change(input, { target: { value: 'P = A + 1' } });
    fireEvent.click(screen.getByTestId('formula-save-btn'));
    await waitFor(() => expect(versionCalls.length).toBe(1));
    const body = versionCalls[0] as { content_json: Record<string, unknown> };
    expect(body.content_json['expression']).toBe('P = A + 1');
    expect(body.content_json['module']).toBe('FLASH');
    expect(await screen.findByTestId('formula-saved-note')).toBeTruthy();
  });

  it('PUBLISHED 公式保存走 fork', async () => {
    status = 'PUBLISHED';
    render(<FormulaEditorRoute />);
    await waitFor(() =>
      expect(
        (screen.getByTestId('formula-expression-input') as HTMLTextAreaElement).value,
      ).toContain('P = A'),
    );
    fireEvent.click(screen.getByTestId('formula-save-btn'));
    await waitFor(() => expect(forkCalls.length).toBe(1));
    expect(versionCalls.length).toBe(0);
  });

  it('新建公式调用 POST /config/assets', async () => {
    render(<FormulaEditorRoute />);
    await waitFor(() =>
      expect(
        (screen.getByTestId('formula-name-input') as HTMLInputElement).value,
      ).toBe('Antoine 方程'),
    );
    fireEvent.click(screen.getByTestId('formula-new-btn'));
    fireEvent.change(screen.getByTestId('formula-name-input'), {
      target: { value: '新公式' },
    });
    fireEvent.change(screen.getByTestId('formula-expression-input'), {
      target: { value: 'x + 1' },
    });
    fireEvent.click(screen.getByTestId('formula-save-btn'));
    await waitFor(() => expect(createCalls.length).toBe(1));
    const body = createCalls[0] as {
      category: string;
      name: string;
      content_json: Record<string, unknown>;
    };
    expect(body.category).toBe('CATEGORY_2');
    expect(body.name).toBe('新公式');
    expect(body.content_json['expression']).toBe('x + 1');
  });
});
