/**
 * HeatCalcPanel 测试：换热器工艺计算（含空冷器）表单与结果渲染。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { HeatCalcPanel } from '../../../src/pages/heat/HeatCalcPanel';
import { streamHeatReadings } from '../../../src/pages/heat/streamHeatProperties';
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

describe('HeatCalcPanel — 物流选择自动填充', () => {
  const STREAMS = [
    {
      stream_id: 's-hot',
      stream_name: '热油',
      sign_status: 'DRAFT',
      phase: 'LIQUID' as const,
      temp: 150,
      mass_flow: 7200,
      liquid_density: 850,
      liquid_viscosity_dynamic: 0.002,
      liquid_specific_heat: 2.2,
      liquid_thermal_conductivity: 0.13,
    },
    {
      stream_id: 's-cold',
      stream_name: '冷却水',
      sign_status: 'CHECKED',
      phase: 'LIQUID' as const,
      temp: 25,
      mass_flow: 10800,
      liquid_density: 1000,
      liquid_viscosity_dynamic: 0.001,
      liquid_specific_heat: 4.18,
      liquid_thermal_conductivity: 0.6,
    },
  ];

  it('选择热侧/冷侧物流后自动带入物性与入口温度', async () => {
    calculateMock.mockResolvedValue(MOCK_RESULT);
    const user = userEvent.setup();
    render(
      <HeatCalcPanel
        projectId="00000000-0000-0000-0000-000000000001"
        streams={STREAMS}
      />,
    );

    const combos = screen.getAllByRole('combobox');
    await user.click(combos[0]);
    await user.click(await screen.findByText('热油（s-hot · LIQUID）'));
    await user.click(combos[1]);
    const coldOptions = await screen.findAllByText('冷却水（s-cold · LIQUID）');
    await user.click(coldOptions[coldOptions.length - 1]);

    await user.click(screen.getByRole('button', { name: '开始计算' }));
    await waitFor(() => expect(calculateMock).toHaveBeenCalledTimes(1));
    const payload = calculateMock.mock.calls[0][0] as {
      hot_inlet_c: number;
      cold_inlet_c: number;
      hot: Record<string, number>;
      cold: Record<string, number>;
    };
    expect(payload.hot_inlet_c).toBe(150);
    expect(payload.cold_inlet_c).toBe(25);
    expect(payload.hot.mass_flow_kg_s).toBeCloseTo(2, 6);
    expect(payload.hot.cp_j_kg_k).toBeCloseTo(2200, 6);
    expect(payload.hot.rho_kg_m3).toBe(850);
    expect(payload.hot.mu_pa_s).toBe(0.002);
    expect(payload.hot.k_w_m_k).toBe(0.13);
    expect(payload.cold.mass_flow_kg_s).toBeCloseTo(3, 6);
    expect(payload.cold.cp_j_kg_k).toBeCloseTo(4180, 6);
    expect(payload.cold.rho_kg_m3).toBe(1000);
    expect(payload.cold.mu_pa_s).toBe(0.001);
    expect(payload.cold.k_w_m_k).toBe(0.6);
  });

  it('streamHeatReadings 按相态取气相物性并换算单位', () => {
    const r = streamHeatReadings({
      stream_id: 's-vap',
      sign_status: 'CHECKED',
      phase: 'VAPOR',
      temp: 200,
      mass_flow: 3600,
      vapor_density: 3.2,
      vapor_viscosity: 0.000012,
      vapor_cp: 2.1,
      vapor_thermal_cond: 0.03,
    });
    expect(r).toEqual({
      temp_c: 200,
      mass_flow_kg_s: 1,
      cp_j_kg_k: 2100,
      rho_kg_m3: 3.2,
      mu_pa_s: 0.000012,
      k_w_m_k: 0.03,
    });
  });
});
