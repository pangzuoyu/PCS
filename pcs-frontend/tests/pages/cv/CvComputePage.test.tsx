/**
 * CvComputePage 测试（P6-5 前端补课 / 3 计算页之三）。
 *
 * 覆盖 SPEC §7.12 + P6-4 C-24 三新字段：
 * - PageHeader + 源物流 Select + phase 分支字段切换（LIQUID / GAS）
 * - 计算成功（Cv + Masonelian fl 三字段渲染）
 * - 错误路径（未选物流；PcsError envelope）
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { CvComputePage } from '../../../src/pages/cv/CvComputePage';
import type {
  CvCalculateRequest,
  CvCalculateResultResponse,
} from '../../../src/types/cv';

// mock streamApi（CvComputePage 无 streams 注入时自取）
vi.mock('../../../src/api/stream', () => ({
  streamApi: {
    list: vi.fn().mockResolvedValue([
      { stream_id: 's-1', stream_name: 'FEED-101', sign_status: 'CHECKED' },
      { stream_id: 's-2', stream_name: 'OUT-201', sign_status: 'DRAFT' },
    ]),
  },
}));

const saveResultMock = vi.fn().mockResolvedValue({
  cv_result_id: 'cv-1',
  tag_number: 'CV-101',
  record_hash: 'rh-cv-1',
  outlet_stream_id: 'out-cv',
  outlet_stream_name: 'OUT-CV-101',
});
const submitApprovalMock = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../src/api/cv', () => ({
  cvApi: {
    calculate: vi.fn(),
    saveResult: (...args: unknown[]) => saveResultMock(...args),
  },
}));
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: {
    submitApproval: (...args: unknown[]) => submitApprovalMock(...args),
  },
}));

const streams = [
  { stream_id: 's-1', stream_name: 'FEED-101', sign_status: 'CHECKED' },
  { stream_id: 's-2', stream_name: 'OUT-201', sign_status: 'DRAFT' },
];

const liquidResult: CvCalculateResultResponse = {
  fluid_phase: 'LIQUID',
  Cv_calculated: 42.5,
  Cv_selected: 50,
  choked: false,
  cavitation: false,
  flashing: true,
  noise_sil_db: 72.4,
  fl: 0.85,
  flash_steam_rate_kg_s: 0.0042,
  masonelian_model: 'MASONELIAN_1973',
  approximation_note: null,
  standard_profile_code: 'IEC_60534',
  design_stage: 'BASIC',
};

/**当前**打开**的那个下拉（antd 会把关掉的留在 DOM 里 ⇒ 不能取第一个）。*/
function activeDropdown(): HTMLElement {
  const dd = Array.from(document.querySelectorAll('.ant-select-dropdown')).find(
    (d) => !d.className.includes('ant-select-dropdown-hidden'),
  );
  if (!dd) throw new Error('没有打开的下拉');
  return dd as HTMLElement;
}

/**选物流 + 触发计算的小工具（antd Select mouseDown 模式，仿 Vessel 测试）。*/
function selectStreamAndCalculate(label = 'FEED-101') {
  const selector = document.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  const dropdown = activeDropdown();
  const option = within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
  fireEvent.click(screen.getByTestId('cv-calculate'));
}

/**切相态（antd Select mouseDown 模式）。*/
async function selectPhase(label: string) {
  const phaseSelector = screen
    .getByTestId('cv-phase-select')
    .closest('.ant-select')?.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(phaseSelector);
  await waitFor(() => {
    expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
  });
  const dropdown = activeDropdown();
  fireEvent.click(within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement);
}

// ⚠️ **项目作用域**（批 A3 · T1-c）—— 页面现在**真值**取项目/工作区 id
// ⇒ ⇒ ⇒ 拿不到作用域 ⇒ **不发请求** ⇒ ⇒ ⇒ 测试里必须给出作用域。
vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: '00000000-0000-0000-0000-000000000001',
    workspaceId: '00000000-0000-0000-0000-000000000002',
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

describe('CvComputePage — 渲染 (P6-5 前端补课)', () => {
  it('PageHeader + 默认 LIQUID 分支字段可见', () => {
    render(<CvComputePage streams={streams} />);
    expect(screen.getByTestId('cv-compute-page')).toBeTruthy();
    expect(screen.getByTestId('cv-phase-select')).toBeTruthy();
    expect(screen.getByTestId('cv-liquid-fields')).toBeTruthy();
    expect(screen.getByTestId('cv-sg')).toBeTruthy();
    expect(screen.getByTestId('cv-dp-bar')).toBeTruthy();
    expect(screen.queryByTestId('cv-gas-fields')).toBeNull();
  });

  it('phase 切换 GAS → 气相字段替换液相字段', async () => {
    render(<CvComputePage streams={streams} />);
    // phase Select 是页面第二个 Select（第一个是物流）；用 testId 定位后 mouseDown
    await selectPhase('气体 GAS');
    expect(screen.getByTestId('cv-gas-fields')).toBeTruthy();
    expect(screen.getByTestId('cv-m')).toBeTruthy();
    expect(screen.getByTestId('cv-xt')).toBeTruthy();
    expect(screen.queryByTestId('cv-liquid-fields')).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// TODO-274 · 清理计划 §1.4 —— **气体相态经 API 可用**
// ---------------------------------------------------------------------------

describe('CvComputePage — 气体相态载荷（TODO-274）', () => {
  it('GAS 路径 → 请求带 Q_Nm3h（标况流量）且 **不带** Q_m3h', async () => {
    const spy = vi.fn((_req: CvCalculateRequest) => liquidResult);
    render(<CvComputePage streams={streams} onCalculate={spy} />);
    await selectPhase('气体 GAS');
    selectStreamAndCalculate();
    const req = spy.mock.calls[0][0];
    expect(req.Q_Nm3h).toBeGreaterThan(0);
    expect(req.Q_m3h).toBeNull();
  });

  it('LIQUID 路径 → 请求带 Q_m3h 且 **不带** Q_Nm3h', () => {
    const spy = vi.fn((_req: CvCalculateRequest) => liquidResult);
    render(<CvComputePage streams={streams} onCalculate={spy} />);
    selectStreamAndCalculate();
    const req = spy.mock.calls[0][0];
    expect(req.Q_m3h).toBeGreaterThan(0);
    expect(req.Q_Nm3h).toBeNull();
  });

  it('TWO_PHASE → 走**气相**字段（后端同一分支）', async () => {
    render(<CvComputePage streams={streams} />);
    await selectPhase('两相流 TWO_PHASE');
    expect(screen.getByTestId('cv-gas-fields')).toBeTruthy();
    expect(screen.queryByTestId('cv-liquid-fields')).toBeNull();
  });

  it('TWO_PHASE → 结果区显示「近似值」说明', async () => {
    const twoPhaseResponse: CvCalculateResultResponse = {
      ...liquidResult,
      fluid_phase: 'TWO_PHASE',
      approximation_note: '两相流（TWO_PHASE）当前按**气相近似分支**计算 ⇒ 结果为**近似值**',
    };
    render(<CvComputePage streams={streams} onCalculate={() => twoPhaseResponse} />);
    await selectPhase('两相流 TWO_PHASE');
    selectStreamAndCalculate();
    expect(screen.getByTestId('cv-approximation-note').textContent).toContain('近似值');
  });
});

describe('CvComputePage — 物流自动带出（去除重复输入）', () => {
  const liquidStream = {
    stream_id: 'sl-1',
    stream_name: 'L-101',
    sign_status: 'CHECKED',
    phase: 'LIQUID' as const,
    temp: 20,
    press: 0.5,
    liquid_density: 800,
    actual_vol_flow: 12.5,
    tvp: 2.5,
    critical_press: 2.2e7,
  };
  const vaporStream = {
    stream_id: 'sv-1',
    stream_name: 'V-201',
    sign_status: 'CHECKED',
    phase: 'VAPOR' as const,
    temp: 100,
    press: 1.0,
    vapor_normal_m3hr: 2500,
    molecular_weight: 18.02,
    vapor_z: 0.92,
  };

  it('LIQUID 物流 → 相态/温度/压力/流量/物性自动带出并禁用输入', () => {
    const spy = vi.fn((_req: CvCalculateRequest) => liquidResult);
    render(<CvComputePage streams={[liquidStream]} onCalculate={spy} />);
    selectStreamAndCalculate('L-101');

    const p1 = screen.getByTestId('cv-p1') as HTMLInputElement;
    const t1 = screen.getByTestId('cv-t1') as HTMLInputElement;
    const q = screen.getByTestId('cv-q') as HTMLInputElement;
    const sg = screen.getByTestId('cv-sg') as HTMLInputElement;
    expect(p1.disabled).toBe(true);
    expect(t1.disabled).toBe(true);
    expect(q.disabled).toBe(true);
    expect(sg.disabled).toBe(true);
    expect((screen.getByTestId('cv-dp-bar') as HTMLInputElement).disabled).toBe(true);

    const req = spy.mock.calls[0][0];
    expect(req.fluid_phase).toBe('LIQUID');
    expect(req.Q_m3h).toBeCloseTo(12.5);
    expect(req.T1_k).toBeCloseTo(293.15);
    expect(req.P1_pa).toBeCloseTo(601325);
    expect(req.SG).toBeCloseTo(0.8);
    expect(req.Pv).toBeCloseTo(2.5 * 6894.757293168, 2);
    expect(req.Pc).toBeCloseTo(2.2e7);
    expect(req.dP_bar).toBeCloseTo((601325 - 400000) / 1e5, 5);
  });

  it('VAPOR 物流 → 自动切 GAS 相态并带出标况流量/M/Z，压差由 P1−P2 计算', () => {
    const spy = vi.fn((_req: CvCalculateRequest) => liquidResult);
    render(<CvComputePage streams={[vaporStream]} onCalculate={spy} />);
    selectStreamAndCalculate('V-201');

    expect(screen.getByTestId('cv-gas-fields')).toBeTruthy();
    expect((screen.getByTestId('cv-m') as HTMLInputElement).disabled).toBe(true);
    expect((screen.getByTestId('cv-z') as HTMLInputElement).disabled).toBe(true);
    expect((screen.getByTestId('cv-dp-pa') as HTMLInputElement).disabled).toBe(true);

    const req = spy.mock.calls[0][0];
    expect(req.fluid_phase).toBe('GAS');
    expect(req.Q_Nm3h).toBeCloseTo(2500);
    expect(req.Q_m3h).toBeNull();
    expect(req.M).toBeCloseTo(18.02);
    expect(req.Z).toBeCloseTo(0.92);
    expect(req.T1_k).toBeCloseTo(373.15);
    expect(req.P1_pa).toBeCloseTo(1101325);
    expect(req.dP_pa).toBeCloseTo(1101325 - 400000, 2);
  });

  it('P2 ≥ P1 → 显示压差校验错误、不发计算请求', () => {
    const spy = vi.fn((_req: CvCalculateRequest) => liquidResult);
    const lowPressStream = { ...liquidStream, press: 0 };
    render(<CvComputePage streams={[lowPressStream]} onCalculate={spy} />);
    selectStreamAndCalculate('L-101');
    expect(spy).not.toHaveBeenCalled();
    expect(screen.getByTestId('cv-error').textContent).toContain('P2');
  });
});

describe('CvComputePage — 计算路径', () => {
  it('onCalculate 注入成功 → Cv + Masonelian fl 三字段渲染', () => {
    render(<CvComputePage streams={streams} onCalculate={() => liquidResult} />);
    selectStreamAndCalculate();
    expect(screen.getByTestId('cv-result-card')).toBeTruthy();
    expect(screen.getByTestId('cv-masonelian-model').textContent).toContain(
      'MASONELIAN_1973',
    );
    expect(document.body.textContent).toContain('42.5');
  });

  it('未选物流 → 点计算 → 显示「请选择源物流」', () => {
    render(<CvComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('cv-calculate'));
    expect(screen.getByTestId('cv-error').textContent).toContain('请选择源物流');
  });

  it('PcsError envelope → 显示 message', () => {
    const err = { response: { data: { code: 'CV_INPUT_ERROR', message: 'GAS 路径 M/Z/gamma 必填' } } };
    render(
      <CvComputePage
        streams={streams}
        onCalculate={() => {
          throw err;
        }}
      />,
    );
    selectStreamAndCalculate();
    expect(screen.getByTestId('cv-error').textContent).toContain('M/Z/gamma 必填');
  });

  it('GAS 路径 → masonelian_model 为 null → 渲染 N/A 占位', () => {
    const gasResponse: CvCalculateResultResponse = {
      ...liquidResult,
      fluid_phase: 'GAS',
      fl: null,
      flash_steam_rate_kg_s: null,
      masonelian_model: null,
    };
    render(<CvComputePage streams={streams} onCalculate={() => gasResponse} />);
    selectStreamAndCalculate();
    expect(screen.getByTestId('cv-masonelian-model').textContent).toContain('N/A');
  });

  it('计算后保存结果并提交校审（CvResult）', async () => {
    saveResultMock.mockClear();
    submitApprovalMock.mockClear();
    render(<CvComputePage streams={streams} onCalculate={() => liquidResult} />);
    selectStreamAndCalculate();

    fireEvent.click(screen.getByTestId('cv-save'));
    await waitFor(() => {
      expect(saveResultMock).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId('cv-save-status').textContent).toContain('已保存');
    });

    fireEvent.click(screen.getByTestId('cv-submit-review'));
    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith('CvResult', 'cv-1');
      expect(screen.getByTestId('cv-save-status').textContent).toContain('已提交校审');
    });
  });
});
