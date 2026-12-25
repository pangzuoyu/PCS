/**
 * ApprovalPanelRoute —— 审批面板接入真实配置资产端点。
 *
 * 覆盖：
 * - 只展示 PENDING 资产，并从详情端点拼出版本对比 / 审批记录；
 * - 通过 / 驳回带审批意见打到对应端点；
 * - 操作成功后重新拉列表（批准后资产离开待审批列表）。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { ApprovalPanelRoute } from '../../../src/pages/routeWrappers';
import { useAuth } from '../../../src/store/auth';

const PENDING_ID = '00000000-0000-0000-0000-000000000013';

let status = 'PENDING';
let approveBody: unknown = null;

const asset = () => ({
  asset_id: PENDING_ID,
  category: 'CATEGORY_2',
  asset_subtype: null,
  name: 'Antoine 方程',
  status,
  current_version: 'v2',
});

const detail = () => ({
  asset: asset(),
  versions: [
    {
      version_id: 'v-2',
      asset_id: PENDING_ID,
      version_code: 'v2',
      status,
      content_json: { expression: 'P = 101.325 * exp(...)' },
      parent_version_id: 'v-1',
      change_note: null,
      created_by: 'alice',
      created_at: '2026-12-20T10:00:00',
    },
    {
      version_id: 'v-1',
      asset_id: PENDING_ID,
      version_code: 'v1',
      status: 'APPROVED',
      content_json: { expression: 'P = 101.0 * exp(...)' },
      parent_version_id: null,
      change_note: null,
      created_by: 'alice',
      created_at: '2026-12-19T10:00:00',
    },
  ],
  approvals: [],
});

const server = setupServer(
  http.get('/api/v1/config/assets', () =>
    HttpResponse.json(status === 'PENDING' ? [asset()] : [{ ...asset(), status }]),
  ),
  http.get(`/api/v1/config/assets/${PENDING_ID}`, () => HttpResponse.json(detail())),
  http.post(`/api/v1/config/assets/${PENDING_ID}/approve`, async ({ request }) => {
    approveBody = await request.json().catch(() => null);
    status = 'APPROVED';
    return HttpResponse.json(asset());
  }),
  http.post(`/api/v1/config/assets/${PENDING_ID}/reject`, () => {
    status = 'DRAFT';
    return HttpResponse.json(asset());
  }),
);

describe('ApprovalPanelRoute', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    status = 'PENDING';
    approveBody = null;
    useAuth.getState().setSession({
      access_token: 'token-pc',
      refresh_token: 'refresh-pc',
      username: 'carol',
      role: 'PROCESS_CONTROLLER',
      user_id: '00000000-0000-0000-0000-0000000ca101',
    });
  });

  it('加载待审批资产并展示版本对比', async () => {
    render(<ApprovalPanelRoute />);
    await waitFor(() => expect(screen.getByText('Antoine 方程')).toBeTruthy());
    expect(screen.getByText('公式')).toBeTruthy();
    fireEvent.click(screen.getByTestId('approval-toggle'));
    const diff = screen.getByTestId('approval-diff-panel');
    expect(diff.textContent).toContain('v1 → v2');
    expect(diff.textContent).toContain('101.0');
    expect(diff.textContent).toContain('101.325');
  });

  it('通过时把审批意见发送到 approve 端点，随后离开待审批列表', async () => {
    render(<ApprovalPanelRoute />);
    await waitFor(() => expect(screen.getByText('Antoine 方程')).toBeTruthy());
    fireEvent.click(screen.getByTestId('approval-toggle'));
    fireEvent.change(screen.getByTestId('approval-comment-input'), {
      target: { value: '复核通过' },
    });
    fireEvent.click(screen.getByTestId('approval-approve-btn'));
    await waitFor(() => expect(approveBody).toEqual({ comment: '复核通过' }));
    await waitFor(() => expect(screen.getByTestId('approval-empty')).toBeTruthy());
  });

  it('驳回调用 reject 端点并清空待审批', async () => {
    render(<ApprovalPanelRoute />);
    await waitFor(() => expect(screen.getByText('Antoine 方程')).toBeTruthy());
    fireEvent.click(screen.getByTestId('approval-toggle'));
    fireEvent.click(screen.getByTestId('approval-reject-btn'));
    await waitFor(() => expect(screen.getByTestId('approval-empty')).toBeTruthy());
  });
});
