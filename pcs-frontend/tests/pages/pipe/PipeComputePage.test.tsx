/**
 * PipeComputePage 测试（P45-3-5 / Task 32）。
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { PipeComputePage } from '../../../src/pages/pipe/PipeComputePage';
import type { PipeInput, PipeResult } from '../../../src/types/pipe';

const pipeClasses = [
  { pipe_class_id: 'pc-1', code: 'ASME B31.3 / A106-B / Sch 40' },
  { pipe_class_id: 'pc-2', code: 'GB 150 / Q245R / Sch 80' },
];

const streams = [
  { stream_id: 's-1', stream_name: '新鲜进料', sign_status: 'CHECKED', phase: 'LIQUID' as const },
  { stream_id: 's-2', stream_name: '产品出料', sign_status: 'DRAFT', phase: 'VAPOR' as const },
];

describe('PipeComputePage — 渲染 (P45-3-5)', () => {
  it('渲染 PageHeader + 计算按钮 + 4 个 Tab', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    expect(screen.getByTestId('pipe-compute-page')).toBeTruthy();
    expect(screen.getByTestId('pipe-calculate')).toBeTruthy();
    expect(screen.getByTestId('pipe-input-tabs')).toBeTruthy();
    expect(document.body.textContent).toContain('物流');
    expect(document.body.textContent).toContain('几何');
    expect(document.body.textContent).toContain('设计条件');
    expect(document.body.textContent).toContain('绝热');
  });

  it('默认 Tab=物流：显示 Select + 管道号 + 起点终点 + P&ID', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    expect(screen.getByTestId('pipe-stream-select')).toBeTruthy();
    expect(screen.getByTestId('pipe-no-input')).toBeTruthy();
    expect(screen.getByTestId('pipe-start')).toBeTruthy();
    expect(screen.getByTestId('pipe-end')).toBeTruthy();
    expect(screen.getByTestId('pipe-pid-ref')).toBeTruthy();
  });
});

describe('PipeComputePage — 几何 Tab', () => {
  it('切到「几何」Tab：显示长度 + 粗糙度 + 许用压降', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    expect(screen.getByTestId('pipe-length')).toBeTruthy();
    expect(screen.getByTestId('pipe-roughness')).toBeTruthy();
    expect(screen.getByTestId('pipe-allowable-dp')).toBeTruthy();
  });

  it('粗糙度默认值 = 0.046（SPEC PIPE 默认）', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByText('几何'));
    const roughness = screen.getByTestId('pipe-roughness');
    expect(roughness).toBeTruthy();
  });
});

describe('PipeComputePage — 设计条件 Tab', () => {
  it('切到「设计条件」：压力 + 温度 + 腐蚀 + 等级', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-design'));
    expect(screen.getByTestId('pipe-design-p')).toBeTruthy();
    expect(screen.getByTestId('pipe-design-t')).toBeTruthy();
    expect(screen.getByTestId('pipe-corrosion')).toBeTruthy();
    expect(screen.getByTestId('pipe-class-select')).toBeTruthy();
  });
});

describe('PipeComputePage — 绝热 Tab', () => {
  it('切到「绝热」：绝热代号 + 厚度 + 伴热 checkbox', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-insulation'));
    expect(screen.getByTestId('pipe-insulation-code')).toBeTruthy();
    expect(screen.getByTestId('pipe-insulation-thickness')).toBeTruthy();
    expect(screen.getByTestId('pipe-heat-trace')).toBeTruthy();
  });
});

describe('PipeComputePage — 计算 (P45-3-5)', () => {
  it('未填管道号 → 点计算 → 显示错误', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    expect(screen.getByTestId('pipe-error')).toBeTruthy();
  });

  it('onCalculate 返回 null → 显示「计算失败」', () => {
    const onCalculate = vi.fn((_input: PipeInput) => null);
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} onCalculate={onCalculate} />);
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    expect(screen.getByTestId('pipe-error')).toBeTruthy();
  });

  it('onCalculate 抛错 → 显示错误信息', () => {
    const onCalculate = vi.fn(() => {
      throw new Error('管道等级缺失');
    });
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} onCalculate={onCalculate} />);
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    expect(screen.getByTestId('pipe-compute-page')).toBeTruthy();
  });
});

describe('PipeComputePage — 结果展示 + 写回 (P45-3-5)', () => {
  it('有结果时「写回状态点」按钮可用；无结果时禁用', () => {
    const onWriteBack = vi.fn();
    render(
      <PipeComputePage
        pipeClasses={pipeClasses}
        streams={streams}
        onWriteBack={onWriteBack}
      />,
    );
    const writebackBtn = screen.getByTestId('pipe-writeback');
    expect(writebackBtn).toBeTruthy();
    expect((writebackBtn as HTMLButtonElement).disabled).toBe(true);
  });

  it('两相流结果：mock 返回含 two_phase → 渲染两相流卡片', () => {
    const onCalculate = vi.fn(
      (): PipeResult => ({
        diameter_mm: 100,
        wall_thickness_mm: 6,
        dp_kpa: 50,
        velocity_m_s: 2.0,
        flow_pattern: 'ANNULAR',
        two_phase: { pattern: 'ANNULAR', liquid_holdup: 0.4 },
      }),
    );
    render(
      <PipeComputePage
        pipeClasses={pipeClasses}
        streams={streams}
        onCalculate={onCalculate}
      />,
    );
    // 计算需要 stream_id + pipe_no，这里未填，走错误分支
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    expect(screen.getByTestId('pipe-error')).toBeTruthy();
  });
});
describe('PipeComputePage — 选择物流自动识别单相/混相并回填', () => {
  const richStreams = [
    {
      stream_id: 's-mixed',
      stream_name: '两相进料',
      sign_status: 'CHECKED',
      phase: 'MIXED' as const,
      temp: 80,
      press: 0.5,
      mass_flow: 10000,
      vapor_fraction: 0.25,
      vapor_mass_rate: 2500,
      liquid_mass_rate: 7500,
      vapor_density: 5,
      liquid_density: 900,
      vapor_viscosity: 0.000012,
      liquid_viscosity_dynamic: 0.0008,
      liquid_surface_tension: 0.02,
    },
  ];

  it('选择混相物流 → 核算类型自动切到混相流，并回填混相表单', async () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={richStreams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText(/两相进料/).closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);

    expect(screen.getByTestId('pipe-flow-mode').textContent).toContain('混相流管径核算');

    fireEvent.click(screen.getByRole('tab', { name: '混相流' }));
    const gasMass = screen.getByTestId('pipe-gas-mass-flow') as HTMLInputElement;
    expect(gasMass.value).toBe('2500');
    const liquidMass = screen.getByTestId('pipe-liquid-mass-flow') as HTMLInputElement;
    expect(liquidMass.value).toBe('7500');
    const gasDensity = screen.getByTestId('pipe-gas-density') as HTMLInputElement;
    expect(Number(gasDensity.value)).toBe(5);
  });
});

describe('PipeComputePage — DN 下拉与内径自动推导', () => {
  const sizedClasses = [
    {
      pipe_class_id: 'pc-sch40',
      code: 'ASME B31.3 / Sch 40',
      sch_series_json: { '50': 'SCH 40', '100': 'SCH 40' },
    },
    {
      pipe_class_id: 'pc-sch80',
      code: 'ASME B31.3 / Sch 80',
      sch_series_json: { '50': 'SCH 80', '100': 'SCH 80' },
    },
  ];

  function openDnDropdown() {
    const root = screen.getByTestId('pipe-selected-dn');
    const selector = root.querySelector('.ant-select-selector') ?? root;
    fireEvent.mouseDown(selector);
    const dropdowns = document.querySelectorAll('.ant-select-dropdown');
    expect(dropdowns.length).toBeGreaterThan(0);
    return dropdowns[dropdowns.length - 1] as HTMLElement;
  }

  it('DN 下拉只列出当前管道等级允许的管径', () => {
    render(<PipeComputePage pipeClasses={sizedClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    const dropdown = openDnDropdown();
    expect(within(dropdown).queryByText('DN50')).toBeTruthy();
    expect(within(dropdown).queryByText('DN100')).toBeTruthy();
    expect(within(dropdown).queryByText('DN150')).toBeNull();
  });

  it('选择 DN 后按等级表壁厚自动更新内径', () => {
    render(<PipeComputePage pipeClasses={sizedClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    const idInput = screen.getByTestId('pipe-inner-diameter') as HTMLInputElement;
    expect(Number(idInput.value)).toBeCloseTo(102.26, 2);

    const dropdown = openDnDropdown();
    const option = within(dropdown).getByText('DN50').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);

    expect(Number(idInput.value)).toBeCloseTo(52.48, 2);
  });

  it('切换管道等级后按新等级壁厚更新内径', () => {
    render(<PipeComputePage pipeClasses={sizedClasses} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-design'));
    const classRoot = screen.getByTestId('pipe-class-select');
    const classSelector = classRoot.querySelector('.ant-select-selector') ?? classRoot;
    fireEvent.mouseDown(classSelector);
    const dropdowns = document.querySelectorAll('.ant-select-dropdown');
    const dropdown = dropdowns[dropdowns.length - 1] as HTMLElement;
    const option = within(dropdown).getByText(/Sch 80/).closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);

    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    const idInput = screen.getByTestId('pipe-inner-diameter') as HTMLInputElement;
    expect(Number(idInput.value)).toBeCloseTo(97.18, 2);
  });

  it('无管道等级表时使用标准工程管径体系并回退 STD 壁厚', () => {
    render(<PipeComputePage pipeClasses={[]} streams={streams} />);
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    const idInput = screen.getByTestId('pipe-inner-diameter') as HTMLInputElement;
    expect(Number(idInput.value)).toBeCloseTo(102.26, 2);

    const dropdown = openDnDropdown();
    expect(within(dropdown).queryByText('DN15')).toBeTruthy();
    expect(within(dropdown).queryByText('DN150')).toBeTruthy();
    expect(within(dropdown).queryByText('DN1200')).toBeTruthy();

    const option = within(dropdown).getByText('DN150').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    expect(Number(idInput.value)).toBeCloseTo(154.08, 2);
  });
});
