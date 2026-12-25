/**
 * 物流详情页可选块路由接线：
 * - matrix / approvalSteps：由 StreamResponse.approval_depth / approval_step 推导
 * - signatures：从 review-log 当前送审轮次 PASS_CHECK 推导
 * - conflicts：从 /properties.conflict_resolutions + 物性袋推导
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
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
    composition_json: { N2: 0.78 },
    reference_count: 0,
    sign_status: 'IN_APPROVAL',
    approval_step: 2,
    approval_depth: 3,
    record_hash: 'a3f9b2e1c21ed7a8',
    case_type: 'NORMAL',
    data_mode: 'CHEMICAL',
    source_type: 'MANUAL',
    source: 'MANUAL',
    created_at: '2026-09-15 14:00',
    updated_at: '2026-09-15 14:32',
    ...over,
  };
}

let current = makeStream();
let properties: Record<string, unknown> = {};
let reviewLog: Record<string, unknown>[] = [];
let lineageDownstream: Record<string, unknown>[] = [];
let recalcCalls: string[] = [];

const streamUiSchema = {
  schema_version: '1.0',
  resource: 'stream',
  fields: [{ path: 'stream_name', label: '管段物流号', widget: 'Input' }],
};

const server = setupServer(
  http.get('/api/v1/streams/:stream_id', () => HttpResponse.json(current)),
  http.get('/api/v1/meta/ui-schema/stream', () => HttpResponse.json(streamUiSchema)),
  http.get('/api/v1/streams/:stream_id/properties', () => HttpResponse.json(properties)),
  http.get('/api/v1/streams/:stream_id/review-log', () => HttpResponse.json(reviewLog)),
  http.get('/api/v1/lineage/streams/:record_id/graph', () =>
    HttpResponse.json({
      root: {
        lineage_id: '00000000-0000-4000-8000-000000000001',
        record_type: 'streams',
        record_id: 's-1',
        parent_lineage_id: null,
        source: 'MANUAL',
        source_ref_type: null,
        source_ref_id: null,
        actor_user_id: null,
        change_summary: '物流本身（合成根节点）',
        occurred_at: '2026-09-15T14:00:00Z',
      },
      upstream: [],
      downstream: lineageDownstream,
    }),
  ),
  http.post('/api/v1/change-impact/:record_type/:record_id/confirm-recalc', ({ params }) => {
    const recordType = String(params['record_type']);
    const recordId = String(params['record_id']);
    recalcCalls.push(`${recordType}/${recordId}`);
    return HttpResponse.json({
      record_type: recordType,
      record_id: recordId,
      marked_stale: 0,
      propagated: 0,
      equipment_affected: 0,
      latest_lineage: null,
      note: null,
    });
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

describe('StreamDetailRoute —— 可选块接线', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    current = makeStream();
    lineageDownstream = [];
    recalcCalls = [];
    properties = {
      stream_id: 's-1',
      user_provided: { mw: 78 },
      calculated: { mw: 80 },
      conflict_resolutions: {
        mw: { severity: 'WARN', diff_pct: 2.5, message: '偏差' },
      },
    };
    reviewLog = [
      // 上一轮送审（不应混入当前签署结果）
      { transition: 'SUBMIT_FOR_CHECK', operator: 'old-submit', occurred_at: '2026-09-14T08:00:00Z' },
      { transition: 'PASS_CHECK', operator: 'old-checker', occurred_at: '2026-09-14T09:00:00Z' },
      // 当前轮次
      { transition: 'SUBMIT_FOR_CHECK', operator: 'designer-1', occurred_at: '2026-09-15T08:00:00Z' },
      { transition: 'PASS_CHECK', operator: 'checker-2', occurred_at: '2026-09-15T09:00:00Z' },
    ];
  });

  it('由 depth 推导签署矩阵与审批链，并标出当前步骤', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    const matrix = await screen.findByTestId('stream-detail-signature-matrix');
    expect(matrix.querySelectorAll('[data-testid="signature-column"]').length).toBe(3);
    expect(matrix.textContent).toContain('CHECKER');
    expect(matrix.textContent).toContain('REVIEWER');
    expect(matrix.textContent).toContain('APPROVER');

    const bar = screen.getByTestId('approval-step-bar');
    expect(bar.getAttribute('data-total-steps')).toBe('3');
    expect(bar.getAttribute('data-current-step')).toBe('2');
    const steps = bar.querySelectorAll('[data-testid="approval-step"]');
    expect(steps[0].getAttribute('data-kind')).toBe('approved');
    expect(steps[1].getAttribute('data-kind')).toBe('current');
  });

  it('签署记录只取当前送审轮次的 PASS_CHECK', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    await waitFor(() => {
      const names = Array.from(document.querySelectorAll('[data-testid="signer-name"]'));
      expect(names.map((el) => el.textContent)).toEqual(['checker-2']);
    });
    expect(document.body.textContent).not.toContain('old-checker');
  });

  it('/properties 的 conflict_resolutions ⇒ 物性冲突卡片', async () => {
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    const resolver = await screen.findByTestId('stream-detail-conflict-resolver');
    expect(resolver.textContent).toContain('mw');
    expect(resolver.textContent).toContain('78');
    expect(resolver.textContent).toContain('80');
    expect(resolver.textContent).toContain('2.5%');
    expect(resolver.textContent).toContain('WARN');
  });

  it('无冲突时不渲染物性冲突块', async () => {
    properties = {
      stream_id: 's-1',
      user_provided: { mw: 78 },
      calculated: { mw: 78 },
      conflict_resolutions: {},
    };
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());
    await waitFor(() => expect(screen.getByTestId('stream-detail-approval-bar')).toBeTruthy());
    expect(screen.queryByTestId('stream-detail-conflict-resolver')).toBeNull();
  });

  it('变更字段 + 下游血缘 ⇒ 变更影响块，并标出受影响结果', async () => {
    current = makeStream({
      last_change_reason: 'CLIENT_DATA_UPDATE',
      last_changed_at: '2026-09-16T09:00:00Z',
    });
    lineageDownstream = [
      {
        lineage_id: '00000000-0000-4000-8000-000000000101',
        record_type: 'FlashResult',
        record_id: 'r-1',
        parent_lineage_id: null,
        source: 'CALC',
        source_ref_type: 'Stream',
        source_ref_id: 's-1',
        actor_user_id: null,
        change_summary: '闪蒸计算',
        occurred_at: '2026-09-16T09:05:00Z',
      },
      {
        lineage_id: '00000000-0000-4000-8000-000000000102',
        record_type: 'FlashResult',
        record_id: 'r-1',
        parent_lineage_id: '00000000-0000-4000-8000-000000000101',
        source: 'CALC',
        source_ref_type: 'Stream',
        source_ref_id: 's-1',
        actor_user_id: null,
        change_summary: '闪蒸重算',
        occurred_at: '2026-09-16T09:06:00Z',
      },
      {
        lineage_id: '00000000-0000-4000-8000-000000000103',
        record_type: 'PumpResult',
        record_id: 'r-2',
        parent_lineage_id: null,
        source: 'CALC',
        source_ref_type: 'Stream',
        source_ref_id: 's-1',
        actor_user_id: null,
        change_summary: null,
        occurred_at: '2026-09-16T09:07:00Z',
      },
    ];
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());

    const panel = await screen.findByTestId('change-impact-panel');
    expect(panel.textContent).toContain('新鲜进料 · CLIENT_DATA_UPDATE');
    expect(panel.textContent).toContain('变更人：—');
    expect(panel.querySelectorAll('[data-testid="affected-item"]').length).toBe(2);
    expect(panel.textContent).toContain('r-1');
    expect(panel.textContent).toContain('闪蒸计算');
    expect(panel.textContent).toContain('FlashResult');
    expect(panel.textContent).toContain('r-2');
    expect(panel.textContent).toContain('受影响的计算结果');
  });

  it('未记录最近变更 ⇒ 即使有下游血缘也不渲染变更影响块', async () => {
    lineageDownstream = [
      {
        lineage_id: '00000000-0000-4000-8000-000000000101',
        record_type: 'FlashResult',
        record_id: 'r-1',
        parent_lineage_id: null,
        source: 'CALC',
        source_ref_type: 'Stream',
        source_ref_id: 's-1',
        actor_user_id: null,
        change_summary: '闪蒸计算',
        occurred_at: '2026-09-16T09:05:00Z',
      },
    ];
    renderDetail();
    await waitFor(() => expect(screen.getByTestId('stream-detail-page')).toBeTruthy());
    await waitFor(() => expect(screen.getByTestId('stream-detail-approval-bar')).toBeTruthy());
    expect(screen.queryByTestId('change-impact-panel')).toBeNull();
  });

  it('点击 [确认重算] ⇒ POST confirm-recalc（record_type 用注册表键）', async () => {
    current = makeStream({
      last_change_reason: 'CLIENT_DATA_UPDATE',
      last_changed_at: '2026-09-16T09:00:00Z',
    });
    lineageDownstream = [
      {
        lineage_id: '00000000-0000-4000-8000-000000000101',
        record_type: 'FlashResult',
        record_id: 'r-1',
        parent_lineage_id: null,
        source: 'CALC',
        source_ref_type: 'Stream',
        source_ref_id: 's-1',
        actor_user_id: null,
        change_summary: '闪蒸计算',
        occurred_at: '2026-09-16T09:05:00Z',
      },
    ];
    renderDetail();
    const btn = await screen.findByTestId('confirm-single');
    fireEvent.click(btn);
    await waitFor(() => expect(recalcCalls).toEqual(['FlashResult/r-1']));
  });
});
