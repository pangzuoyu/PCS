/**
 * SurgePressurePage —— 参考表 + 计算 / 保存 / 提交校审 / 409 撞号。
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

import { SurgePressurePage } from '../../../src/pages/pipe_net/SurgePressurePage';

const reference = {
  liquids: [
    {
      liquid: 'Water',
      bulk_modulus_mn_m2: [2193, 2193],
      density_kg_m3: [998, 998],
      sonic_velocity_m_s: [1482, 1482],
    },
  ],
  materials: [
    {
      material: 'Steel',
      youngs_modulus_gn_m2: [200, 210],
      poisson_ratio: [0.28, 0.3],
    },
  ],
};

const calcOk = {
  wave_speed_m_s: 1234.5,
  surge_pressure_pa: 2469000,
  critical_close_time_s: 1.62,
  is_joukowsky_applicable: true,
  formula_ref: { wave_speed: 'JOUKOWSKY_WAVE_SPEED' },
  anchor_coefficient_b: null,
  is_thin_walled: false,
  is_slow_closing: false,
  warning: null,
};

const saved = {
  id: 'sp-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'SP-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-sp-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...calcOk,
};

function routeGet(url: string) {
  if (url === '/pipe-net/surge-pressure/reference') {
    return Promise.resolve({ data: reference });
  }
  return Promise.resolve({
    data: { items: [], total: 0, skip: 0, limit: 50 },
  });
}

describe('SurgePressurePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockImplementation(routeGet);
  });

  it('计算只算不落库；保存 POST /results 并刷新列表；提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockResolvedValueOnce({ data: saved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<SurgePressurePage projectId="proj-1" workspaceId="ws-1" />);

    await waitFor(() =>
      expect(apiMocks.get).toHaveBeenCalledWith('/pipe-net/surge-pressure/reference'),
    );

    fireEvent.click(screen.getByTestId('surge-pressure-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('surge-pressure-result-card').textContent,
      ).toContain('JOUKOWSKY_WAVE_SPEED'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/pipe-net/surge-pressure/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'SURGE-001',
    });

    fireEvent.click(screen.getByTestId('surge-pressure-save'));
    await waitFor(() =>
      expect(screen.getByTestId('surge-pressure-save-status').textContent).toContain(
        '已保存',
      ),
    );
    expect(apiMocks.post.mock.calls[1][0]).toBe('/pipe-net/surge-pressure/results');
    expect(screen.getByTestId('surge-pressure-saved-info').textContent).toContain(
      'hash-sp-1',
    );

    fireEvent.click(screen.getByTestId('surge-pressure-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/SurgePressureResult/sp-1/submit-approval',
    );
    await waitFor(() =>
      expect(screen.getByTestId('surge-pressure-save-status').textContent).toContain(
        '已提交校审',
      ),
    );
  });

  it('缺工作区时报错且不发请求；409 撞号展示后端 message', async () => {
    const { unmount } = render(
      <SurgePressurePage projectId="proj-1" workspaceId={null} />,
    );
    fireEvent.click(screen.getByTestId('surge-pressure-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('surge-pressure-error').textContent).toContain(
        '请先选择项目和工作区',
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
    unmount();

    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: { code: 'SURGE_PRESSURE_TAG_CONFLICT', message: '位号已存在' },
      },
    });
    const { unmount: unmount2 } = render(
      <SurgePressurePage projectId="proj-1" workspaceId="ws-1" />,
    );
    await waitFor(() => expect(apiMocks.get).toHaveBeenCalled());
    fireEvent.click(screen.getByTestId('surge-pressure-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('surge-pressure-result-card').textContent).toContain(
        'JOUKOWSKY',
      ),
    );
    fireEvent.click(screen.getByTestId('surge-pressure-save'));
    await waitFor(() =>
      expect(screen.getByTestId('surge-pressure-error').textContent).toContain(
        '位号已存在',
      ),
    );
    unmount2();
  });
});
