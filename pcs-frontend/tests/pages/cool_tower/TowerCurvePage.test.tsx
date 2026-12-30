/**
 * TowerCurvePage —— 计算 / 保存 / 提交校审 / 校验。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { TowerCurvePage } from '../../../src/pages/cool_tower/TowerCurvePage';

const calcOk = {
  kav_l: 3.5 * 1.2 ** 0.6,
  curve_source: 'CTI',
  formula_ref: 'KAV_L_C = c * (L/G)^m',
};

const saved = {
  id: 'tc-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'TC-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-tc-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...calcOk,
};

describe('TowerCurvePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('计算 / 保存 / 提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockResolvedValueOnce({ data: saved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<TowerCurvePage projectId="proj-1" workspaceId="ws-1" />);

    expect(screen.getByTestId('tower-curve-page')).toBeTruthy();
    fireEvent.click(screen.getByTestId('tower-curve-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('tower-curve-result-card').textContent,
      ).toContain('KAV_L_C'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/cool-tower/tower-curve/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'TC-001',
      curve_source: 'CTI',
    });

    fireEvent.click(screen.getByTestId('tower-curve-save'));
    await waitFor(() =>
      expect(apiMocks.post.mock.calls[1][0]).toBe(
        '/cool-tower/tower-curve/results',
      ),
    );
    await waitFor(() =>
      expect(screen.getByTestId('tower-curve-save-status').textContent).toContain(
        '已保存',
      ),
    );

    fireEvent.click(screen.getByTestId('tower-curve-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/TowerCurveResult/tc-1/submit-approval',
    );
    await waitFor(() =>
      expect(screen.getByTestId('tower-curve-save-status').textContent).toContain(
        '已提交校审',
      ),
    );
  });

  it('缺工作区报错不发请求', async () => {
    render(<TowerCurvePage projectId="proj-1" workspaceId={null} />);
    fireEvent.click(screen.getByTestId('tower-curve-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('tower-curve-error').textContent).toContain(
        '请先选择项目和工作区',
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
