/**
 * HeatCalcPanel 测试：换热器工艺计算（含空冷器）表单与结果渲染。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { HeatCalcPanel } from '../../../src/pages/heat/HeatCalcPanel';
import type { HeatCalcResponse } from '../../../src/api/heat';

const calculateMock = vi.fn();
vi.mock('../../../src/api/heat', () => ({
  heatApi: {
    calculate: (...args: unknown[]) => calculateMock(...args),
    importHtri: vi.fn(),
    get: vi.fn(),
    estimateWeight: vi.fn(),
  },
}));

const MOCK_RESULT: HeatCalcResponse = {
  method: 'RATING',
  arrangement: 'air_cooler',
  hot_inlet_c: 120,
  hot_outlet_c: 92.46,
  cold_inlet_c: 25,
  cold_outlet_c: 49.11,
  duty_w: 242344.5,
  q_hot_w: 242344.5,
  q_cold_w: 242344.5,
  energy_balance_error_percent: 0,
  c_hot_w_k: 8800,
  c_cold_w_k: 10050,
  c_min_w_k: 8800,
  c_max_w_k: 10050,
  cr: 0.8756,
  lmtd_k: 60.1,
  ft_correction: 1,
  mtd_k: 60.1,
  effectiveness: 0.393,
  ntu: 1.25,
  u_service_w_m2_k: 512.3,
  u_clean_w_m2_k: 580.2,
  h_tube_w_m2_k: 2200,
  h_tube_outer_w_m2_k: 1732,
  h_air_w_m2_k: 45.6,
  tube_pressure_drop_pa: 12000,
  air_pressure_drop_pa: 85.2,
  area_available_m2: 180.5,
  tube_count: 80,
  air_side_area_m2: 920,
  air_min_flow_area_m2: 8.5,
  air_face_area_m2: 22.3,
  air_area_increase_ratio: 5.1,
  air_velocity_m_s: 2.4,
  reynolds_air: 4200,
  prandtl_air: 0.71,
  warnings: [],
  formula_ref: 'ht==1.2.0',
};

beforeEach(() => {
  calculateMock.mockReset();
});

describe('HeatCalcPanel', () => {
  it('渲染工艺计算表单与四种流动布置（含空冷器）', () => {
    render(<HeatCalcPanel projectId="00000000-0000-0000-0000-000000000001" />);
    expect(screen.getByTestId('heat-calc-panel')).toBeTruthy();
    expect(screen.getByText(/换热器工艺计算/)).toBeTruthy();
    expect(screen.getByText('逆流（counterflow）')).toBeTruthy();
    expect(screen.getByText('并流（parallel）')).toBeTruthy();
    expect(screen.getByText('管壳式（shell_and_tube）')).toBeTruthy();
    expect(screen.getByText('空冷器（air_cooler）')).toBeTruthy();
  });

  it('选择空冷器后显示翅片管束几何，载入示例并提交 calculation', async () => {
    calculateMock.mockResolvedValue(MOCK_RESULT);
    const user = userEvent.setup();
    render(<HeatCalcPanel projectId="00000000-0000-0000-0000-000000000099" />);

    await user.click(screen.getByText('空冷器（air_cooler）'));
    await waitFor(() => {
      expect(screen.getByText('载入空冷器示例')).toBeTruthy();
    });
    expect(screen.getByText(/空冷器翅片管束几何/)).toBeTruthy();

    await user.click(screen.getByRole('button', { name: '载入空冷器示例' }));
    await user.click(screen.getByRole('button', { name: '开始计算' }));

    await waitFor(() => {
      expect(calculateMock).toHaveBeenCalledTimes(1);
    });
    const payload = calculateMock.mock.calls[0][0] as Record<string, unknown>;
    expect(payload.project_id).toBe('00000000-0000-0000-0000-000000000099');
    expect(payload.method).toBe('RATING');
    expect(payload.arrangement).toBe('air_cooler');
    expect(payload.air_cooler).toBeTruthy();
    expect(payload.geometry).toBeUndefined();
    expect(payload.hot_inlet_c).toBe(120);
    expect(payload.cold_inlet_c).toBe(25);

    await waitFor(() => {
      expect(screen.getByText('工艺计算结果')).toBeTruthy();
      expect(screen.getByText(/Q = /)).toBeTruthy();
    });
  });

  it('未提供项目作用域时点击计算给出警告且不请求', async () => {
    const user = userEvent.setup();
    render(<HeatCalcPanel projectId={null} />);
    await user.click(screen.getByRole('button', { name: '开始计算' }));
    await waitFor(() => {
      expect(calculateMock).not.toHaveBeenCalled();
    });
  });
});
