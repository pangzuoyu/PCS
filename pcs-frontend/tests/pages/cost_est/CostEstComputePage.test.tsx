/** CostEstComputePage — 成本估算计算与保存（不支持提交校审）。 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { CostEstComputePage } from '../../../src/pages/cost_est/CostEstComputePage';

const calcResponse = {
  estimated_cost: 133333.33,
  currency: 'USD',
  cost_index_year: 2019,
  base_cost: null,
  base_year: null,
  cepci_index_base: 600,
  cepci_index_target: 800,
  scaling_exponent: 0.6,
  equipment_id: '88888888-8888-8888-8888-888888888888',
};
const savedResponse = {
  result_id: 'ce-1',
  equipment_id: '88888888-8888-8888-8888-888888888888',
  estimated_cost: 133333.33,
  currency: 'USD',
  cost_index_year: 2019,
  record_hash: 'hash-ce1',
  project_id: 'proj-1',
  created_at: '2026-12-25T00:00:00Z',
};

describe('CostEstComputePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('六成法则：计算 → 保存 POST /cost-est/results，且不渲染提交校审', async () => {
    apiMocks.post
      .mockResolvedValueOnce({ data: calcResponse })
      .mockResolvedValueOnce({ data: savedResponse });
    render(<CostEstComputePage />);

    expect(screen.queryByTestId('cost-est-submit-review')).toBeNull();
    fireEvent.click(screen.getByTestId('cost-est-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('cost-est-result-card').textContent).toContain('133,333.33'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/cost-est/six-tenths-rule/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      equipment_id: '88888888-8888-8888-8888-888888888888',
      reference_cost: 100000,
      reference_cepci: 600,
      target_cepci: 800,
      scaling_exponent: 0.6,
      currency: 'USD',
      cost_index_year: 2019,
    });

    fireEvent.click(screen.getByTestId('cost-est-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/cost-est/results');
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      equipment_id: '88888888-8888-8888-8888-888888888888',
      estimated_cost: 133333.33,
      currency: 'USD',
      cost_index_year: 2019,
      cepci_index_base: 600,
      cepci_index_target: 800,
      scaling_exponent: 0.6,
    });
    await waitFor(() =>
      expect(screen.getByTestId('cost-est-save-status').textContent).toContain('已保存'),
    );
    expect(screen.getByTestId('cost-est-save')).toBeDisabled();
  });

  it('成本关联式 tab 调用对应端点', async () => {
    apiMocks.post.mockResolvedValueOnce({
      data: {
        estimated_cost: 100000,
        currency: 'USD',
        cost_index_year: 2019,
        base_cost: null,
        base_year: null,
        correlation_source: 'GUTHRIE',
        equipment_id: '88888888-8888-8888-8888-888888888888',
      },
    });
    render(<CostEstComputePage />);
    fireEvent.click(screen.getByText('成本关联式'));
    fireEvent.click(screen.getByTestId('cost-est-calculate'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0][0]).toBe('/cost-est/cost-correlation/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      equipment_id: '88888888-8888-8888-8888-888888888888',
      equipment_type: 'TOWER',
      correlation_source: 'GUTHRIE',
    });
  });
});
