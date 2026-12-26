import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';

vi.mock('../../../src/api/client', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn() },
  handleSessionOver: vi.fn(),
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

vi.mock('../../../src/components/common/RecordActions', () => ({
  RecordActions: (props: { module: string; recordId: string; signStatus: string }) => (
    <div
      data-testid="record-actions"
      data-module={props.module}
      data-record-id={props.recordId}
    />
  ),
}));

import { PendingApprovalsPage } from '../../../src/pages/records/PendingApprovalsPage';
import { useProjectScope } from '../../../src/hooks/useProjectScope';
import { api } from '../../../src/api/client';

const get = vi.mocked(api.get);
const scope = vi.mocked(useProjectScope);

const ITEM = {
  record_type: 'BeddRevision',
  record_id: '11111111-1111-1111-1111-111111111111',
  project_id: 'p1',
  identifier: 'BEDD v2',
  sign_status: 'IN_APPROVAL',
  approval_role: 'CHECKER',
  approval_step: 1,
  approval_depth: 2,
  created_by: null,
  created_at: '2026-12-26T10:00:00Z',
  updated_at: '2026-12-26T11:00:00Z',
};

beforeEach(() => {
  get.mockReset();
  scope.mockReset();
  scope.mockReturnValue({
    projectId: 'p1',
    projects: [],
    loading: false,
    error: null,
    workspaceId: 'w1',
    workspaces: [],
    selectWorkspace: vi.fn(),
    selectProject: vi.fn(),
  });
});

describe('PendingApprovalsPage', () => {
  it('加载待审核记录并打开审批抽屉', async () => {
    get.mockResolvedValue({ data: { items: [ITEM], total: 1 } } as never);
    render(<PendingApprovalsPage />);

    await waitFor(() => expect(screen.getByText('BEDD v2')).toBeTruthy());
    expect(get).toHaveBeenCalledWith('/records/pending-approvals', {
      params: { project_id: 'p1' },
    });
    expect(screen.getByText('BEDD 版本')).toBeTruthy();
    expect(screen.getByText('1/2')).toBeTruthy();
    expect(screen.getByText('校对')).toBeTruthy();

    fireEvent.click(screen.getByTestId('pending-approval-open'));
    await waitFor(() => expect(screen.getByTestId('record-actions')).toBeTruthy());
    expect(screen.getByTestId('record-actions').getAttribute('data-module')).toBe(
      'BeddRevision',
    );
    expect(screen.getByTestId('record-actions').getAttribute('data-record-id')).toBe(
      ITEM.record_id,
    );
  });

  it('加载失败 ⇒ 显示错误', async () => {
    get.mockRejectedValue(new Error('网络错误'));
    render(<PendingApprovalsPage />);
    await waitFor(() =>
      expect(screen.getByTestId('pending-approvals-error')).toBeTruthy(),
    );
    expect(screen.getByTestId('pending-approvals-error').textContent).toContain('网络错误');
  });
});
