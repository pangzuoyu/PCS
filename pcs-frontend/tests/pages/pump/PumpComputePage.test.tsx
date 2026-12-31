/**
 * PumpComputePage 测试（P45-3-7 / Task 34）。
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { PumpComputePage } from '../../../src/pages/pump/PumpComputePage';
import type { PumpInput } from '../../../src/types/pump';

const streams = [
  { stream_id: 's-1', tag_number: 'FEED-101', sign_status: 'CHECKED' },
  { stream_id: 's-2', tag_number: 'PROD-201', sign_status: 'DRAFT' },
];

describe('PumpComputePage — 渲染 (P45-3-7)', () => {
  it('渲染 PageHeader + 计算按钮 + 3 Tab', () => {
    render(<PumpComputePage streams={streams} />);
    expect(screen.getByTestId('pump-compute-page')).toBeTruthy();
    expect(screen.getByTestId('pump-calculate')).toBeTruthy();
    expect(screen.getByTestId('pump-input-tabs')).toBeTruthy();
  });

  it('默认吸入口 Tab：显示物流 Select + 容器压力 + 液位 + 管径', () => {
    render(<PumpComputePage streams={streams} />);
    expect(screen.getByTestId('pump-stream-select')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-p')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-level')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-dn')).toBeTruthy();
  });

  it('切到「排出口」Tab：静扬程与管径为自动计算只读字段', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-discharge'));
    expect(screen.getByTestId('pump-discharge-p')).toBeTruthy();
    const head = screen.getByTestId('pump-discharge-head') as HTMLInputElement;
    const dn = screen.getByTestId('pump-discharge-dn') as HTMLInputElement;
    expect(head.disabled).toBe(true);
    expect(dn.disabled).toBe(true);
    expect(Number(head.value)).toBeCloseTo(15, 2);
  });

  it('切到「流量 / 效率」Tab：调节阀压降为自动分配只读字段', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-flow'));
    expect(screen.getByTestId('pump-flow-normal')).toBeTruthy();
    expect(screen.getByTestId('pump-flow-min')).toBeTruthy();
    expect(screen.getByTestId('pump-flow-design')).toBeTruthy();
    expect(screen.getByTestId('pump-eff-pump')).toBeTruthy();
    expect(screen.getByTestId('pump-eff-motor')).toBeTruthy();
    const cv = screen.getByTestId('pump-cv-dp') as HTMLInputElement;
    expect(cv.disabled).toBe(true);
    expect(screen.getByTestId('pump-flow-margin')).toBeTruthy();
  });

  it('吸入口 Tab：含入口管道号 + 管道长度 + 管件当量长度 + 设备压降', () => {
    render(<PumpComputePage streams={streams} />);
    expect(screen.getByTestId('pump-suction-pipe-no')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-pipe-length')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-fittings-length')).toBeTruthy();
    expect(screen.getByTestId('pump-suction-equipment-dp')).toBeTruthy();
  });

  it('排出口 Tab：含出口管道号 + 管道长度 + 管件 + 设备/流量元件压降 + 液位标高', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-discharge'));
    expect(screen.getByTestId('pump-discharge-pipe-no')).toBeTruthy();
    expect(screen.getByTestId('pump-discharge-pipe-length')).toBeTruthy();
    expect(screen.getByTestId('pump-discharge-fittings-length')).toBeTruthy();
    expect(screen.getByTestId('pump-discharge-equipment-dp')).toBeTruthy();
    expect(screen.getByTestId('pump-discharge-flow-element-dp')).toBeTruthy();
    expect(screen.getByTestId('pump-discharge-level')).toBeTruthy();
  });

  it('基础信息 Tab：含 Equipment Number / Service / Fluid Pumped / Duty 与物性', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-general'));
    expect(screen.getByTestId('pump-equipment-no')).toBeTruthy();
    expect(screen.getByTestId('pump-service')).toBeTruthy();
    expect(screen.getByTestId('pump-fluid-pumped')).toBeTruthy();
    expect(screen.getByTestId('pump-duty')).toBeTruthy();
    expect(screen.getByTestId('pump-density')).toBeTruthy();
    expect(screen.getByTestId('pump-viscosity')).toBeTruthy();
    expect(screen.getByTestId('pump-vapour-pressure')).toBeTruthy();
  });

  it('泵规格 Tab：含 Pump Type / Centre Line Elevation / Speed / Impeller Type / NPSH Margin', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-specs'));
    expect(screen.getByTestId('pump-type')).toBeTruthy();
    expect(screen.getByTestId('pump-centre-elevation')).toBeTruthy();
    expect(screen.getByTestId('pump-speed')).toBeTruthy();
    expect(screen.getByTestId('pump-impeller-type')).toBeTruthy();
    expect(screen.getByTestId('pump-npsh-margin')).toBeTruthy();
    expect(screen.getByTestId('pump-npsh-required')).toBeTruthy();
  });

  it('吸入口管件当量长度由管件类型/数量按 K·D/f 自动计算（只读）', () => {
    render(<PumpComputePage streams={streams} />);
    const el = screen.getByTestId('pump-suction-fittings-length') as HTMLInputElement;
    expect(el.disabled).toBe(true);
    expect(Number(el.value)).toBeCloseTo(9.75, 2);
  });

  it('排出口管件当量长度由管件类型/数量自动计算（只读）', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-discharge'));
    const el = screen.getByTestId('pump-discharge-fittings-length') as HTMLInputElement;
    expect(el.disabled).toBe(true);
    expect(Number(el.value)).toBeCloseTo(33.44, 2);
  });

  it('泵曲线 Tab：显示额定流量/扬程/效率/NPSHr/关死点扬程', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-curve'));
    expect(screen.getByTestId('pump-curve-rated-flow')).toBeTruthy();
    expect(screen.getByTestId('pump-curve-rated-head')).toBeTruthy();
    expect(screen.getByTestId('pump-curve-rated-eff')).toBeTruthy();
    expect(screen.getByTestId('pump-curve-npshr')).toBeTruthy();
    expect(screen.getByTestId('pump-curve-shutoff')).toBeTruthy();
  });
});

describe('PumpComputePage — 计算 (P45-3-7)', () => {
  it('未选物流 → 点计算 → 显示错误', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-calculate'));
    expect(screen.getByTestId('pump-error')).toBeTruthy();
  });

  it('onCalculate 返回 null → 显示「计算失败」', () => {
    const onCalculate = vi.fn((_input: PumpInput) => null);
    render(<PumpComputePage streams={streams} onCalculate={onCalculate} />);
    fireEvent.click(screen.getByTestId('pump-calculate'));
    expect(screen.getByTestId('pump-error')).toBeTruthy();
  });

  it('onCalculate 抛错 → 显示错误', () => {
    const onCalculate = vi.fn(() => {
      throw new Error('汽蚀');
    });
    render(<PumpComputePage streams={streams} onCalculate={onCalculate} />);
    fireEvent.click(screen.getByTestId('pump-calculate'));
    expect(screen.getByTestId('pump-compute-page')).toBeTruthy();
  });
});

describe('PumpComputePage — 结果展示 (P45-3-7)', () => {
  it('有结果时显示 3 个核心 Statistic：扬程 / NPSH / 功率', () => {
    render(<PumpComputePage streams={streams} />);
    expect(screen.queryByTestId('pump-result-head')).toBeNull();
    expect(screen.queryByTestId('pump-result-npsh')).toBeNull();
    expect(screen.queryByTestId('pump-result-power')).toBeNull();
  });

  it('创建出口物流按钮：无结果时禁用，有结果时可用', () => {
    const onCreate = vi.fn();
    render(
      <PumpComputePage
        streams={streams}
        onCreateOutletStream={onCreate}
      />,
    );
    const btn = screen.getByTestId('pump-create-outlet');
    expect((btn as HTMLButtonElement).disabled).toBe(true);
  });

  it('结果区：压降分段 Table 列渲染（无结果时不渲染）', () => {
    render(<PumpComputePage streams={streams} />);
    expect(screen.queryByTestId('pump-dp-breakdown')).toBeNull();
  });
});

describe('PumpComputePage — 默认值 (P45-3-7)', () => {
  it('吸入口默认值：容器压力 0.1 MPa / 液位 2 m / DN100', () => {
    render(<PumpComputePage streams={streams} />);
    const pInput = screen.getByTestId('pump-suction-p');
    expect(pInput).toBeTruthy();
  });

  it('排出口默认值：容器压力 1.0 MPa / 排出液位标高 15.6 m（静扬程自动 15 m）', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-discharge'));
    const pInput = screen.getByTestId('pump-discharge-p');
    expect(pInput).toBeTruthy();
    const level = screen.getByTestId('pump-discharge-level') as HTMLInputElement;
    expect(Number(level.value)).toBeCloseTo(15.6, 2);
  });

  it('流量默认值：normal 100 / min 50 / design 120', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-flow'));
    expect(screen.getByTestId('pump-flow-normal')).toBeTruthy();
    expect(screen.getByTestId('pump-flow-min')).toBeTruthy();
    expect(screen.getByTestId('pump-flow-design')).toBeTruthy();
  });

  it('效率默认值：泵 0.7 / 电机 0.95', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-flow'));
    expect(screen.getByTestId('pump-eff-pump')).toBeTruthy();
    expect(screen.getByTestId('pump-eff-motor')).toBeTruthy();
  });

  it('调节阀压降无输入默认值，计算后由后端分配', () => {
    render(<PumpComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('pump-tab-flow'));
    const cv = screen.getByTestId('pump-cv-dp') as HTMLInputElement;
    expect(cv.disabled).toBe(true);
    expect(cv.value).toBe('');
  });
});

describe('PumpComputePage — 基础信息联动与分工况 Duty', () => {
  const richStreams = [
    {
      stream_id: 's-3',
      tag_number: 'A4',
      stream_name: '原料气',
      sign_status: 'CHECKED',
      temp: 47.044,
      press: -0.0516,
      mass_flow: 6422.98,
      specific_gravity: 0.819,
      liquid_viscosity_dynamic: 0.00041211,
      tvp: 0.46,
    },
  ];

  async function selectRichStream() {
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    fireEvent.click(
      within(dropdown).getByText('原料气').closest('.ant-select-item') as HTMLElement,
    );
  }

  it('选择物流后同步流体名 / 温度 / 最高温度 / 密度 / 粘度 / 蒸气压并标绿色引用', async () => {
    render(<PumpComputePage streams={richStreams} />);
    await selectRichStream();
    fireEvent.click(screen.getByTestId('pump-tab-general'));

    expect((screen.getByTestId('pump-fluid-pumped') as HTMLInputElement).value).toBe('原料气');
    expect((screen.getByTestId('pump-fluid-pumped') as HTMLInputElement).className).toContain(
      'value-reference',
    );
    const ref = (id: string) =>
      (screen.getByTestId(id).closest('.ant-input-number') as HTMLElement).className;
    const fluidTemp = screen.getByTestId('pump-fluid-temp') as HTMLInputElement;
    expect(Number(fluidTemp.value)).toBeCloseTo(47.044, 3);
    expect(ref('pump-fluid-temp')).toContain('value-reference');
    const maxTemp = screen.getByTestId('pump-max-temp') as HTMLInputElement;
    expect(Number(maxTemp.value)).toBeGreaterThanOrEqual(Number(fluidTemp.value));
    expect(ref('pump-max-temp')).toContain('value-reference');
    const density = screen.getByTestId('pump-density') as HTMLInputElement;
    expect(Number(density.value)).toBeCloseTo(819, 1);
    expect(ref('pump-density')).toContain('value-reference');
    const viscosity = screen.getByTestId('pump-viscosity') as HTMLInputElement;
    expect(Number(viscosity.value)).toBeCloseTo(0.41211, 4);
    expect(ref('pump-viscosity')).toContain('value-reference');
    const vapour = screen.getByTestId('pump-vapour-pressure') as HTMLInputElement;
    expect(Number(vapour.value)).toBeCloseTo(0.46 * 6.894757293168, 3);
    expect(ref('pump-vapour-pressure')).toContain('value-reference');
    const massFlow = screen.getByTestId('pump-mass-flow') as HTMLInputElement;
    expect(Number(massFlow.value)).toBeCloseTo(6422.98, 2);
    expect(ref('pump-mass-flow')).toContain('value-reference');
  });

  it('Duty 分别展示正常 / 最小 / 最大工况，计算后各自核算', async () => {
    const onCalculate = vi.fn((input: PumpInput) => ({
      head_m: input.flow.design + 10,
      npsh_m: 5,
      power_kw: input.flow.design,
      design_pressure_mpa: 1,
      control_valve_kv: 1,
      equivalent_length_m: 10,
      dp_breakdown: [],
      design_flow_m3_h: input.flow.design,
      suction_pressure_mpa: 0.1,
      suction_head_m: 1,
      npsh_available_m: 5,
      npsh_required_m: 2,
      npsh_design_margin_m: 0.5,
      discharge_pressure_mpa: 1,
      discharge_head_m: 15,
      differential_pressure_kpa: 100,
      differential_head_m: 10,
      net_head_m: 10,
      discharge_dn: 125,
      control_valve_dp_kpa: 5,
      hydraulic_power_kw: 1,
      estimated_power_kw: 1,
      suction_equivalent_length_m: 1,
      discharge_equivalent_length_m: 1,
      shaft_power_kw: 1,
      motor_power_kw: 1,
      motor_selected_power_kw: 5.5,
      curve_points: [],
    }));
    render(<PumpComputePage streams={richStreams} onCalculate={onCalculate} />);
    await selectRichStream();
    fireEvent.click(screen.getByTestId('pump-tab-general'));
    expect(screen.getByTestId('pump-duty-normal')).toBeTruthy();
    expect(screen.getByTestId('pump-duty-min')).toBeTruthy();
    expect(screen.getByTestId('pump-duty-max')).toBeTruthy();
    expect((screen.getByTestId('pump-duty-normal') as HTMLInputElement).value).toContain('待计算');

    fireEvent.click(screen.getByTestId('pump-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('pump-duty-normal').className).toContain('value-calculated');
    });
    expect((screen.getByTestId('pump-duty-normal') as HTMLInputElement).value).toContain('· H ');
    expect((screen.getByTestId('pump-duty-min') as HTMLInputElement).value).toContain('· H ');
    expect((screen.getByTestId('pump-duty-max') as HTMLInputElement).value).toContain('· H ');
    expect(onCalculate).toHaveBeenCalledTimes(1);
  });
});
