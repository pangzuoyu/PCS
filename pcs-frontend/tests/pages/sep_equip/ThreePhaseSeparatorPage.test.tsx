/**
 * ThreePhaseSeparatorPage —— 计算 / 仪表间距表 / 保存 / 缺上下文。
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

import { ThreePhaseSeparatorPage } from '../../../src/pages/sep_equip/ThreePhaseSeparatorPage';

const calcOk = {
  oil_vol_rate_m3_d: 117.6,
  water_vol_rate_m3_d: 50,
  gas_vol_rate_m3_d: 1000,
  oil_water_interface_m: 0.4,
  weir_height_required_m: 0.4,
  liquid_residence_time_min: 30.5,
  gas_residence_time_s: 20,
  is_residence_time_ok: true,
  total_volume_m3: 56.5,
  formula_ref: { retention_time: 'API12J_RETENTION_TIME' },
  souders_brown_vmax_m_s: 0.15,
  gas_csa_min_m2: 0.08,
  gas_csa_actual_m2: 3.5,
  gas_flow_warnings: [],
  nozzle_inlet_min_id_m: 0.05,
  nozzle_vapour_outlet_min_id_m: 0.05,
  nozzle_oil_outlet_min_id_m: 0.04,
  nozzle_water_outlet_min_id_m: 0.04,
  instrument_spacing: [
    {
      segment: 'INLET_CONTROL',
      phase: 'LIQUID',
      min_control_height_m: 0.05,
      calc_control_height_m: 0.08,
      cumulative_height_m: 0.08,
    },
  ],
};

const saved = {
  id: 'tps-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'TPS-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-tps-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...calcOk,
};

describe('ThreePhaseSeparatorPage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('计算展示仪表间距表；保存 POST /results', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockResolvedValueOnce({ data: saved });
    render(<ThreePhaseSeparatorPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('three-phase-separator-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('three-phase-separator-spacing-table')).toBeTruthy(),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/sep-equip/three-phase-separator/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'TPS-001',
      vessel_shape: 'HORIZONTAL',
    });

    fireEvent.click(screen.getByTestId('three-phase-separator-save'));
    await waitFor(() =>
      expect(apiMocks.post.mock.calls[1][0]).toBe(
        '/sep-equip/three-phase-separator/results',
      ),
    );
    await waitFor(() =>
      expect(
        screen.getByTestId('three-phase-separator-save-status').textContent,
      ).toContain('已保存'),
    );
    expect(
      screen.getByTestId('three-phase-separator-saved-info').textContent,
    ).toContain('hash-tps-1');
  });

  it('缺工作区报错不发请求', async () => {
    render(<ThreePhaseSeparatorPage projectId="proj-1" workspaceId={null} />);
    fireEvent.click(screen.getByTestId('three-phase-separator-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('three-phase-separator-error').textContent,
      ).toContain('请先选择项目和工作区'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
