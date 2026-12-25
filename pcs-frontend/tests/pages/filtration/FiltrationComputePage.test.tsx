/** FiltrationComputePage — 三种过滤计算 + 保存 + 提交校审。 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { FiltrationComputePage } from '../../../src/pages/filtration/FiltrationComputePage';

const calcResponse = {
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'FILTER-01',
  media_type: 'SAND',
  area: 10,
  cycle_time: 30,
  pressure_drop: 50000,
  filter_velocity: 0.001,
};
const savedResponse = {
  result_id: 'filt-1',
  record_hash: 'hash-fi1',
  tag_number: 'FILTER-01',
  sign_status: 'DRAFT',
  filter_type: 'RUTH_CONST_PRESSURE',
};

describe('FiltrationComputePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('Ruth 恒压：计算 → 保存 → 提交校审', async () => {
    apiMocks.post
      .mockResolvedValueOnce({ data: calcResponse })
      .mockResolvedValueOnce({ data: savedResponse })
      .mockResolvedValueOnce({
        data: { record_type: 'FiltrationResult', record_id: 'filt-1' },
      });
    render(<FiltrationComputePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('filtration-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('filtration-result-card').textContent).toContain('SAND'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/filtration/ruth-constant-pressure/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'FILTER-01',
      media_type: 'SAND',
    });

    fireEvent.click(screen.getByTestId('filtration-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/filtration/results');
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'FILTER-01',
      filter_type: 'RUTH_CONST_PRESSURE',
      media_type: 'SAND',
      area: 10,
      cycle_time: 30,
      pressure_drop: 50000,
      filter_velocity: 0.001,
    });

    fireEvent.click(screen.getByTestId('filtration-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/FiltrationResult/filt-1/submit-approval',
    );
  });

  it('Ruth 恒速 tab 调用对应计算端点，保存 filter_type=RUTH_CONST_RATE', async () => {
    apiMocks.post
      .mockResolvedValueOnce({ data: { ...calcResponse, filter_velocity: null } })
      .mockResolvedValueOnce({
        data: { ...savedResponse, filter_type: 'RUTH_CONST_RATE' },
      });
    render(<FiltrationComputePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('Ruth 恒速'));
    fireEvent.click(screen.getByTestId('filtration-calculate'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/filtration/ruth-constant-rate/calculate',
    );
    fireEvent.click(screen.getByTestId('filtration-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      filter_type: 'RUTH_CONST_RATE',
    });
  });
});
