/**
 * 物流详情页「返回」与「提交批准」路由接线
 * （GET /streams/{id} · POST /streams/{id}/submit）。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

import { StreamDetailRoute } from '../../../src/pages/routeWrappers';
import type { Stream } from '../../../src/types/stream';

function makeStream(over: Partial<Stream> = {}): Stream {
  return {
    stream_id: 's-1',
    stream_name: '新鲜进料',
    phase: 'LIQUID',
    temp: 25,
    press: 0.5,
    mass_flow: 10000,
    molar_flow: 100,
    composition_json: { N2: 0.78, O2: 0.21, H2O: 0.01 },
    reference_count: 0,
    sign_status: 'DRAFT',
    record_hash: 'a3f9b2e1c21ed7a8',
    case_type: 'NORMAL',
    data_mode: 'CHEMICAL',
    source_type: 'MANUAL',
    source: 'MANUAL',
    approval_depth: 2,
    created_at: '2026-09-15 14:00',
    updated_at: '2026-09-15 14:32',
    ...over,
  };
}

let current: Stream = makeStream();
let submitCalls: string[] = [];
let submitShouldFail = false;

const streamUiSchema = {
  schema_version: '1.0',
  resource: 'stream',
  fields: [{ path: 'stream_name', label: '管段物流号', widget: 'Input' }],
};

const server = setupServer(
  http.get('/api/v1/streams/:stream_id', () => HttpResponse.json(current)),
  http.get('/api/v1/meta/ui-schema/stream', () => HttpResponse.json(streamUiSchema)),
  http.get('/api/v1/streams/:stream_id/properties', () =>
    HttpResponse.json({
      stream_id: current.stream_id,
      user_provided: {},
      calculated: {},
      effective: {},
      conflict_resolutions: {},
    }),
  ),
  http.get('/api/v1/streams/:stream_id/review-log', () => HttpResponse.json([])),
  http.get('/api/v1/lineage/streams/:record_id/graph', () =>
    HttpResponse.json({ root: null, upstream: [], downstream: [] }),
  ),
  http.post('/api/v1/streams/:stream_id/submit', ({ params }) => {
    const id = String(params['stream_id']);
    submitCalls.push(id);
    if (submitShouldFail) {
      return HttpResponse.json(
        { code: 'INVALID_STATE', message: '当前状态不可提交' },
        { status: 409 },
      );
    }
    current = { ...current, sign_status: 'IN_APPROVAL', approval_step: 1 };
    return HttpResponse.json({ stream_id: id, sign_status: 'IN_APPROVAL', approval_step: 1 });
  }),
);

function renderDetail(): void {
  render(
    <MemoryRouter initialEntries={['/sim/streams/s-1']}>
      <Routes>
        <Route path="/sim/streams" element={<div data-testid="stream-list-page" />} />
        <Route path="/sim/streams/:id" element={<StreamDetailRoute />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('StreamDetailRoute —— 返回 / 提交批准', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    current = makeStream();
    submitCalls = [];
    submitShouldFail = false;
  });

  it('点「返回」⇒ 回到物流列表', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    fireEvent.click(screen.getByTestId('stream-detail-back'));

    await waitFor(() => expect(screen.getByTestId('stream-list-page')).toBeTruthy());
  });

  it('路由取到 uiSchema ⇒ 详情页渲染只读表单 Schema', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    const card = await screen.findByTestId('stream-detail-schema-form');
    expect(card.textContent).toContain('管段物流号');
  });

  it('点「提交批准」⇒ POST submit ⇒ 刷新后状态变为 IN_APPROVAL', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());
    expect(screen.getByTestId('stream-detail-submit')).not.toBeDisabled();

    fireEvent.click(screen.getByTestId('stream-detail-submit'));

    await waitFor(() => expect(submitCalls).toEqual(['s-1']));
    await waitFor(() => expect(screen.getByTestId('stream-detail-submit')).toBeDisabled());
  });

  it('提交失败 ⇒ 展示错误且按钮仍可用', async () => {
    submitShouldFail = true;
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    fireEvent.click(screen.getByTestId('stream-detail-submit'));

    await waitFor(() =>
      expect(screen.getByTestId('stream-detail-submit-error').textContent).toContain(
        '当前状态不可提交',
      ),
    );
    expect(screen.getByTestId('stream-detail-submit')).not.toBeDisabled();
  });
});
