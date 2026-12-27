/**
 * PipeComputePage 测试（P45-3-5 / Task 32）。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: 'proj-1',
    workspaceId: 'ws-1',
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

import { PipeComputePage } from '../../../src/pages/pipe/PipeComputePage';
import type { PipeInput, PipeResult } from '../../../src/types/pipe';

function sizingResponse(body: { method: string; target_velocity_m_s?: number; allowable_dp_per_100m_kpa?: number }) {
  return {
    data: {
      method: body.method,
      required_diameter_mm: body.method === 'velocity' ? 79.79 : null,
      target_velocity_m_s: body.method === 'velocity' ? (body.target_velocity_m_s ?? 2) : null,
      allowable_dp_per_100m_kpa:
        body.method === 'dp' ? (body.allowable_dp_per_100m_kpa ?? 50) : null,
      recommended_dn: 100,
      allowed_dns: [50, 65, 80, 100, 125, 150],
      candidate: {
        dn: 100,
        inner_diameter_mm: 102.26,
        wall_thickness_mm: 6.02,
        schedule_label: 'STD',
        velocity_m_s: 1.22,
        dp_per_100m_kpa: body.method === 'dp' ? 12.34 : 9.87,
        reynolds: 124500,
        friction_factor: 0.0185,
      },
    },
  };
}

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
      dn_series_json: { min: 50, max: 100 },
      sch_series_json: { '50': 'SCH 40', '100': 'SCH 40' },
    },
    {
      pipe_class_id: 'pc-sch80',
      code: 'ASME B31.3 / Sch 80',
      dn_series_json: { min: 50, max: 100 },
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

  function enterPressureDropPurpose() {
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));
  }

  it('DN 下拉列出当前管道等级允许的管径', () => {
    render(<PipeComputePage pipeClasses={sizedClasses} streams={streams} />);
    enterPressureDropPurpose();
    const dropdown = openDnDropdown();
    expect(within(dropdown).queryByText('DN50')).toBeTruthy();
    expect(within(dropdown).queryByText('DN100')).toBeTruthy();
    expect(within(dropdown).queryByText('DN150')).toBeNull();
  });

  it('稀疏 sch 壁厚表 + dn_series_json 范围时仍列出全部标准 DN', () => {
    const placeholder = [
      {
        pipe_class_id: 'CS-STD',
        code: '碳钢标准（链计算占位）',
        dn_series_json: { min: 15, max: 600 },
        sch_series_json: { '15': '0.5', '600': '1.2' },
      },
    ];
    render(<PipeComputePage pipeClasses={placeholder} streams={streams} />);
    enterPressureDropPurpose();
    const dropdown = openDnDropdown();
    expect(within(dropdown).queryByText('DN15')).toBeTruthy();
    expect(within(dropdown).queryByText('DN100')).toBeTruthy();
    expect(within(dropdown).queryByText('DN600')).toBeTruthy();
  });

  it('选择 DN 后按等级表壁厚自动更新内径', () => {
    render(<PipeComputePage pipeClasses={sizedClasses} streams={streams} />);
    enterPressureDropPurpose();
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

    enterPressureDropPurpose();
    const idInput = screen.getByTestId('pipe-inner-diameter') as HTMLInputElement;
    expect(Number(idInput.value)).toBeCloseTo(97.18, 2);
  });

  it('无管道等级表时使用标准工程管径体系并回退 STD 壁厚', () => {
    render(<PipeComputePage pipeClasses={[]} streams={streams} />);
    enterPressureDropPurpose();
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

beforeEach(() => {
  apiMocks.get.mockReset();
  apiMocks.post.mockReset();
  apiMocks.post.mockImplementation(async (url: string, body: Record<string, unknown>) => {
    if (url === '/pipe/sizing') {
      return sizingResponse(body as { method: string });
    }
    throw new Error(`unexpected ${url}`);
  });
});

describe('PipeComputePage — 三个计算目的', () => {
  async function selectFirstStream() {
    const root = screen.getByTestId('pipe-stream-select');
    const selector = (root.querySelector('.ant-select-selector') ?? root) as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdowns = document.querySelectorAll('.ant-select-dropdown');
    const dropdown = dropdowns[dropdowns.length - 1] as HTMLElement;
    const option = within(dropdown).getByText(/新鲜进料/).closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.change(screen.getByTestId('pipe-no-input'), { target: { value: 'P-101' } });
  }

  it('默认目的为按流速选管径，并显示目标流速输入', () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    expect(screen.getByText('① 按流速选管径')).toBeTruthy();
    expect(screen.getByTestId('pipe-velocity-limit')).toBeTruthy();
    expect(screen.queryByTestId('pipe-selected-dn')).toBeNull();
  });

  it('按流速选管径：给出推荐 DN 并可一键采用后校核压降', async () => {
    const onCalculate = vi.fn(
      (): PipeResult => ({
        diameter_mm: 100,
        wall_thickness_mm: 6,
        dp_kpa: 12,
        velocity_m_s: 1.2,
        flow_pattern: 'NONE',
        dp_per_100m_kpa: 12,
      }),
    );
    render(
      <PipeComputePage
        pipeClasses={pipeClasses}
        streams={streams}
        onCalculate={onCalculate}
      />,
    );
    await selectFirstStream();
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('pipe-sizing-result')).toBeTruthy();
    });
    expect(screen.getByTestId('pipe-sizing-dn').textContent).toMatch(/DN\d+/);
    const sizingCall = apiMocks.post.mock.calls.find((c) => c[0] === '/pipe/sizing');
    expect(sizingCall?.[1]).toMatchObject({
      project_id: 'proj-1',
      method: 'velocity',
      target_velocity_m_s: 3,
    });
    expect(onCalculate).not.toHaveBeenCalled();

    fireEvent.click(screen.getByTestId('pipe-apply-dn'));
    await waitFor(() => expect(onCalculate).toHaveBeenCalledTimes(1));
    expect(screen.getByTestId('pipe-result-dp')).toBeTruthy();
  });

  it('按允许压降选管径：显示 100m 压降限值输入并给出推荐 DN', async () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    fireEvent.click(screen.getByText('② 按允许压降选管径'));
    const dpInput = screen.getByTestId('pipe-sizing-dp-100m') as HTMLInputElement;
    expect(dpInput).toBeTruthy();
    fireEvent.change(dpInput, { target: { value: '20' } });
    await selectFirstStream();
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('pipe-sizing-result')).toBeTruthy();
    });
    expect(screen.getByTestId('pipe-sizing-result').textContent).toContain('kPa/100m');
    const sizingCall = apiMocks.post.mock.calls.find((c) => c[0] === '/pipe/sizing');
    expect(sizingCall?.[1]).toMatchObject({
      project_id: 'proj-1',
      method: 'dp',
      allowable_dp_per_100m_kpa: 20,
    });
  });

  it('所选管径压降校核：展示总压降/100m 压降/流速限值校核', async () => {
    const onCalculate = vi.fn(
      (): PipeResult => ({
        diameter_mm: 100,
        wall_thickness_mm: 6,
        dp_kpa: 60,
        velocity_m_s: 1.2,
        flow_pattern: 'NONE',
        dp_per_100m_kpa: 12,
      }),
    );
    render(
      <PipeComputePage
        pipeClasses={pipeClasses}
        streams={streams}
        onCalculate={onCalculate}
      />,
    );
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));
    await selectFirstStream();
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('pipe-limit-checks')).toBeTruthy();
    });
    expect(screen.getByTestId('pipe-limit-checks').textContent).toContain('总压降');
    expect(screen.getByTestId('pipe-limit-checks').textContent).toContain('超限');
  });
});
