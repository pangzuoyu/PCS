/**
 * 物流详情页「弃用」按钮 ⇒ 作废流程（POST /streams/{id}/obsolete）。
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
    sign_status: 'CHECKED',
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
let obsoleteCalls: { id: string; reason: string }[] = [];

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
  http.post('/api/v1/streams/:stream_id/obsolete', async ({ request, params }) => {
    const body = (await request.json()) as { reason?: string };
    if (!body.reason || body.reason.trim().length === 0) {
      return HttpResponse.json(
        { code: 'VALIDATION_ERROR', message: '作废原因必填' },
        { status: 422 },
      );
    }
    const id = String(params['stream_id']);
    obsoleteCalls.push({ id, reason: body.reason });
    current = {
      ...current,
      sign_status: 'IN_APPROVAL',
      approval_step: 1,
      pending_obsolete_reason: body.reason,
    };
    return HttpResponse.json({ stream_id: id, sign_status: 'IN_APPROVAL', approval_step: 1 });
  }),
);

function renderDetail(): void {
  render(
    <MemoryRouter initialEntries={['/sim/streams/s-1']}>
      <Routes>
        <Route path="/sim/streams/:id" element={<StreamDetailRoute />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('StreamDetailRoute —— 弃用 ⇒ 作废', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    current = makeStream();
    obsoleteCalls = [];
  });

  it('点「弃用」⇒ 填原因 ⇒ 提交作废校审 ⇒ 刷新后按钮禁用（状态变 IN_APPROVAL）', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    fireEvent.click(screen.getByTestId('stream-detail-obsolete'));
    await waitFor(() =>
      expect(screen.getByTestId('stream-detail-obsolete-reason')).toBeTruthy(),
    );
    expect(screen.getByTestId('stream-detail-obsolete-confirm')).toBeDisabled();

    fireEvent.change(screen.getByTestId('stream-detail-obsolete-reason'), {
      target: { value: '数据录入错误' },
    });
    await waitFor(() =>
      expect(screen.getByTestId('stream-detail-obsolete-confirm')).not.toBeDisabled(),
    );
    fireEvent.click(screen.getByTestId('stream-detail-obsolete-confirm'));

    await waitFor(() =>
      expect(obsoleteCalls).toEqual([{ id: 's-1', reason: '数据录入错误' }]),
    );
    await waitFor(() =>
      expect(screen.getByTestId('stream-detail-obsolete')).toBeDisabled(),
    );
  });
});
