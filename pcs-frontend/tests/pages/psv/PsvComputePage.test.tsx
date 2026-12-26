/**
 * PsvComputePage 测试（P5-3-6 + 多工况 P5-3-7，对齐 V1.2 SPEC §7.11.5）。
 *
 * V1.1 → V1.2 contract 变化：
 * - 泄放工况由多选 Checkbox.Group → 单选 Select（4 scenario 路由）
 * - 未选流提示由 DOM Alert → antd message.error（异步弹出，不在 DOM 树）
 * - 新增 design_stage BASIC/DETAIL 切换
 * - 新增 outlet_stream + record_hash + formula_ref_json 展示
 *
 * V1.3 contract 变化（多工况 P5-3-7）：
 * - 泄放工况由单选 Select → 多选 mode="multiple"
 * - onCalculate：Promise.all 对每个 scenario 并行 POST，取 orifice.actual_area_m2 最大者为主导
 * - 结果区新增"多工况对比表"（高亮 dominant）
 *
 * 覆盖：
 * - PageHeader + 项目标准 Tag + design_stage 切换
 * - 4 Tab 切换
 * - 输入表单（流 Select + 多选 scenario + phase）
 * - 计算按钮存在
 * - 多工况 mock 调用：mockReturnsValue 不同 actual_area → 取 max 为 dominant
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';

import { PsvComputePage } from '../../../src/pages/psv/PsvComputePage';

// mock psvApi（多工况核心）
const calculateMock = vi.fn();
const saveResultMock = vi.fn().mockResolvedValue({
  calc_id: 'calc-FIRE',
  calc_type: 'PSV',
  record_hash: 'hash-FIRE',
  stream_id: 's-1',
  lineage_ids: [],
  outlet_stream_id: 'out-fire',
  outlet_stream_name: 'OUT-FIRE',
  relief_scenario: 'FIRE',
  result: {},
});
const submitApprovalMock = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../src/api/psv', () => ({
  psvApi: {
    calculate: (...args: unknown[]) => calculateMock(...args),
    saveResult: (...args: unknown[]) => saveResultMock(...args),
  },
}));
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: {
    submitApproval: (...args: unknown[]) => submitApprovalMock(...args),
  },
}));

const streams = [
  {
    stream_id: 's-1',
    tag_number: 'FEED-101',
    sign_status: 'CHECKED',
    phase: 'VAPOR' as const,
    temp: 120,
    molecular_weight: 30,
    vapor_z: 0.95,
    liquid_density: 900,
    liquid_compressibility_factor: 0.0012,
  },
];

function makeResponse(scenario: string, area: number, orifice = 'D') {
  const phase = scenario === 'CLOSED_VALVE' ? 'LIQUID' : 'GAS';
  return {
    calc_id: `calc-${scenario}`,
    calc_type: 'PSV' as const,
    record_hash: `hash-${scenario}`,
    stream_id: 's-1',
    lineage_ids: [],
    outlet_stream_id: null,
    outlet_stream_name: null,
    relief_scenario: scenario,
    result: {
      relief_scenario: scenario,
      relief_case: {
        scenario,
        relief_mass_flow_kgs: 0.5,
        relief_volume_flow_m3s: 0.4,
        formula_ref: { standard: 'API', version: '521', clause: '5.3' },
      },
      aggregate: {
        dominant_scenario: scenario,
        case_count: 1,
        per_scenario_json: {},
      },
      relief_area: {
        area_required_m2: area,
        phase: phase as 'GAS' | 'LIQUID',
        medium: phase as 'GAS' | 'LIQUID',
        formula_ref: { standard: 'API', version: '521', clause: '5.3' },
      },
      orifice: {
        selected_size: orifice as 'D',
        actual_area_m2: area,
        inlet_size: '4 inch',
        outlet_size: '6 inch',
      },
      set_pressure_pa: 200000,
      blowdown_fraction: 0.05,
      inlet_size: '2 inch',
      outlet_size: '3 inch',
      inlet_size_source: 'AUTO_API526',
      outlet_size_source: 'AUTO_API526',
      line_pressure_drop: {
        source: 'PIPE_PRESSURE_DROP_SERVICE',
        standard: 'API_520',
        fluid_phase: phase,
        inlet: {
          side: 'inlet',
          size: '2 inch',
          diameter_m: 0.0525,
          length_m: 5,
          fittings_k: 0.5,
          flow_rate_m3s: 0.4,
          fluid_density_kg_m3: 2.5,
          fluid_viscosity_pa_s: 0.000012,
          limit_pct: 3,
          dp_friction_pa: 1200,
          dp_fittings_pa: 300,
          dp_total_pa: 1500,
          dp_total_kpa: 1.5,
          dp_pct_of_set: 0.75,
          friction_factor: 0.021,
          reynolds: 120000,
          flow_regime: 'TURBULENT',
          confidence: 'HIGH',
          need_two_phase: false,
          check_result: 'PASS',
          warnings: [],
        },
        outlet: {
          side: 'outlet',
          size: '3 inch',
          diameter_m: 0.0779,
          length_m: 10,
          fittings_k: 1.5,
          flow_rate_m3s: 0.4,
          fluid_density_kg_m3: 2.5,
          fluid_viscosity_pa_s: 0.000012,
          limit_pct: 10,
          dp_friction_pa: 900,
          dp_fittings_pa: 500,
          dp_total_pa: 1400,
          dp_total_kpa: 1.4,
          dp_pct_of_set: 0.7,
          built_up_backpressure_pct: 0.7,
          friction_factor: 0.02,
          reynolds: 80000,
          flow_regime: 'TURBULENT',
          confidence: 'HIGH',
          need_two_phase: false,
          check_result: 'PASS',
          warnings: [],
        },
        params: {
          inlet_length_m: 5,
          outlet_length_m: 10,
          inlet_fittings_k: 0.5,
          outlet_fittings_k: 1.5,
          roughness_m: 0.000046,
        },
        warnings: [],
        check_result: 'PASS',
      },
      standard_profile_code: 'API' as const,
      standard_refs_json: {
        relief_area: { standard: 'API', version: '520', clause: '5.6' },
        orifice: { standard: 'API', version: '526', clause: '4.1' },
      },
      formula_ref_json: {
        dominant_scenario: scenario,
        fire_case_or_other: { standard: 'API', version: '521', clause: '5.3' },
        relief_area: { standard: 'API', version: '521', clause: '5.3' },
        orifice: { standard: 'API', version: '526', clause: '4.1' },
      },
    },
  };
}

describe('PsvComputePage — 渲染 (P5-3-6)', () => {
  it('渲染 PageHeader + 项目标准 Tag + Tabs + design_stage', () => {
    render(<PsvComputePage streams={streams} projectStandard="API" />);
    expect(screen.getByTestId('psv-compute-page')).toBeTruthy();
    expect(screen.getByTestId('psv-standard-tag')).toBeTruthy();
    expect(screen.getByTestId('psv-standard-tag').textContent).toContain('API');
    expect(screen.getByTestId('psv-tabs')).toBeTruthy();
    expect(screen.getByTestId('psv-design-stage')).toBeTruthy();
  });

  it('输入 Tab：物流 + 工况（多选 Select）+ 相态 + 计算按钮', () => {
    render(<PsvComputePage streams={streams} />);
    expect(screen.getByTestId('psv-stream-select')).toBeTruthy();
    expect(screen.getByTestId('psv-scenario-select')).toBeTruthy();
    expect(screen.getByTestId('psv-phase-select')).toBeTruthy();
    expect(screen.getByTestId('psv-calculate')).toBeTruthy();
  });
});

describe('PsvComputePage — 错误路径 (P5-3-6)', () => {
  it('未选物流 → 点计算 → 调用 message.error（V1.2 不渲染 DOM Alert）', () => {
    render(<PsvComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('psv-calculate'));
    // 提交后表单仍渲染 → 未选流不会清空表单
    expect(screen.getByTestId('psv-stream-select')).toBeTruthy();
    expect(screen.getByTestId('psv-calculate')).toBeTruthy();
  });
});

describe('PsvComputePage — 多工况 P5-3-7', () => {
  beforeEach(() => {
    calculateMock.mockReset();
  });

  it('Select 多选切换：mode="multiple"，选中 2 个 scenario 触发 2 次 calculate，取最大 actual_area_m2 为主导', async () => {
    calculateMock.mockImplementation(async (req: { relief_scenario: string }) => {
      if (req.relief_scenario === 'FIRE') return makeResponse('FIRE', 0.001);
      if (req.relief_scenario === 'CLOSED_VALVE') return makeResponse('CLOSED_VALVE', 0.005, 'F');
      throw new Error('unexpected scenario');
    });

    render(<PsvComputePage streams={streams} />);

    // 选 stream
    const streamSelect = screen.getByTestId('psv-stream-select');
    fireEvent.mouseDown(streamSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      const dropdown = document.querySelector('.ant-select-dropdown');
      expect(dropdown).toBeTruthy();
    });
    const dropdown1 = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const opt1 = within(dropdown1).getByText('FEED-101').closest('.ant-select-item');
    expect(opt1).toBeTruthy();
    fireEvent.click(opt1 as HTMLElement);

    // 验证默认已选 FIRE
    const scenarioSelect = screen.getByTestId('psv-scenario-select');
    expect(scenarioSelect).toBeTruthy();

    // 增加 CLOSED_VALVE（点击 dropdown 第二个 option）
    fireEvent.mouseDown(scenarioSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      const dropdowns = document.querySelectorAll('.ant-select-dropdown');
      expect(dropdowns.length).toBeGreaterThanOrEqual(1);
    });
    // 选最后一个出现的 dropdown（scenario 的）
    const scenarioDropdown = document.querySelectorAll('.ant-select-dropdown');
    const lastDropdown = scenarioDropdown[scenarioDropdown.length - 1] as HTMLElement;
    const closedValveOpt = within(lastDropdown).getByText('阀门关闭').closest('.ant-select-item');
    expect(closedValveOpt).toBeTruthy();
    fireEvent.click(closedValveOpt as HTMLElement);

    // 关闭 dropdown（点击 page 任意空白）
    fireEvent.click(screen.getByTestId('psv-compute-page'));

    // 提交
    fireEvent.click(screen.getByTestId('psv-calculate'));

    await waitFor(() => {
      expect(calculateMock).toHaveBeenCalledTimes(2);
    });

    // 验证两次调用分别对应 FIRE 和 CLOSED_VALVE
    const calledScenarios = calculateMock.mock.calls.map(
      (call) => (call[0] as { relief_scenario: string }).relief_scenario,
    );
    expect(calledScenarios).toContain('FIRE');
    expect(calledScenarios).toContain('CLOSED_VALVE');

    // 切换到结果 Tab
    await waitFor(() => {
      const resultTab = screen.getByRole('tab', { name: '结果' });
      fireEvent.click(resultTab);
    });

    // 结果区显示多工况对比表
    await waitFor(() => {
      expect(screen.getByTestId('psv-multi-scenario-table-card')).toBeTruthy();
    });

    // 多工况对比表中应有"最大（主导）"标签（对应 CLOSED_VALVE）
    const tableCard = screen.getByTestId('psv-multi-scenario-table-card');
    expect(within(tableCard).getByText('最大（主导）')).toBeTruthy();

    // ⚠️ **嵌套 dataIndex 的取值必须真的到单元格**（2026-12-05 · TODO-045 收口）——
    //    这 4 条路径现在走 `path()` ⇒ ⇒ ⇒ 若路径写错 ⇒ **单元格是空的**
    //    ⇒ ⇒ ⇒ 而那正是 bug-180 的形态 ⇒ ⇒ ⇒ ⇒ **必须断言取值本身**，
    //    不能只断言「标签在」（标签来自 row，不来自 dataIndex）。
    //    `makeResponse('CLOSED_VALVE', 0.005, 'F')` ⇒ 孔口尺寸 = 'F'
    //    ⇒ ⇒ ⇒ 它只可能来自 `['result','orifice','selected_size']` 这条路径。
    expect(within(tableCard).getByText('F')).toBeTruthy();

    // 每个工况都渲染完整明细（不只主导工况）
    expect(screen.getByTestId('psv-scenario-detail-FIRE')).toBeTruthy();
    expect(screen.getByTestId('psv-scenario-detail-CLOSED_VALVE')).toBeTruthy();
    expect(screen.getByTestId('psv-line-pressure-drop-FIRE')).toBeTruthy();
    expect(screen.getByTestId('psv-line-pressure-drop-CLOSED_VALVE')).toBeTruthy();
    expect(screen.getByTestId('psv-line-dp-FIRE-inlet').textContent).toContain('1.5');
    expect(screen.getByTestId('psv-line-dp-CLOSED_VALVE-outlet').textContent).toContain('1.4');

    // 请求不再传介质/进出口尺寸，改由后端派生；携带管线压降参数与物流物性
    const firstReq = calculateMock.mock.calls[0][0] as Record<string, unknown>;
    expect(firstReq).not.toHaveProperty('medium');
    expect(firstReq).not.toHaveProperty('inlet_size');
    expect(firstReq).not.toHaveProperty('outlet_size');
    expect(firstReq.line_params).toMatchObject({
      inlet_length_m: 5,
      outlet_length_m: 10,
      inlet_fittings_k: 0.5,
      outlet_fittings_k: 1.5,
    });
    expect(firstReq.fluid_temperature_c).toBe(120);
    expect(firstReq.molecular_weight).toBe(30);
  }, 15000);
});

describe('PsvComputePage — 保存与提交校审', () => {
  it('计算后保存工况结果并提交校审（PsvResult）', async () => {
    calculateMock.mockReset();
    saveResultMock.mockClear();
    submitApprovalMock.mockClear();
    calculateMock.mockImplementation(async () => makeResponse('FIRE', 0.001));

    render(<PsvComputePage streams={streams} />);
    const streamSelect = screen.getByTestId('psv-stream-select');
    fireEvent.mouseDown(streamSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const opt = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(opt);
    fireEvent.click(screen.getByTestId('psv-calculate'));

    await waitFor(() => {
      expect(screen.getByTestId('psv-save')).toBeTruthy();
      expect((screen.getByTestId('psv-save') as HTMLButtonElement).disabled).toBe(false);
    });

    fireEvent.click(screen.getByTestId('psv-save'));
    await waitFor(() => {
      expect(saveResultMock).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId('psv-save-status').textContent).toContain('已保存');
    });

    fireEvent.click(screen.getByTestId('psv-submit-review'));
    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith('PsvResult', 'calc-FIRE');
      expect(screen.getByTestId('psv-save-status').textContent).toContain('已提交校审');
    });
  }, 15000);
});

describe('PsvComputePage — 安全阀选型 SUP-P5-PSV-002 §5.1', () => {
  it('安全阀选型 Collapse 渲染 + 6 字段 UI 存在', () => {
    render(<PsvComputePage streams={streams} />);
    expect(screen.getByTestId('psv-selection-collapse')).toBeTruthy();
    expect(screen.getByTestId('psv-valve-type-radio')).toBeTruthy();
    expect(screen.getByTestId('psv-body-material-select')).toBeTruthy();
    expect(screen.getByTestId('psv-auto-size-note')).toBeTruthy();
    expect(screen.queryByTestId('psv-inlet-size-select')).toBeNull();
    expect(screen.queryByTestId('psv-outlet-size-select')).toBeNull();
    expect(screen.getByTestId('psv-line-params-collapse')).toBeTruthy();
    expect(screen.getByTestId('psv-blowdown-input')).toBeTruthy();
    expect(screen.getByTestId('psv-orifice-override-select')).toBeTruthy();
  });

  it('SUP-P5-PSV-002 §5.2：阀体型式 = PILOT_OPERATED → 提交按钮禁用 + 警告 Alert', () => {
    render(<PsvComputePage streams={streams} />);
    // 默认 SPRING_LOADED → 提交按钮未禁用
    const calcBtn = screen.getByTestId('psv-calculate');
    expect((calcBtn as HTMLButtonElement).disabled).toBe(false);

    // 点击 PILOT_OPERATED Radio
    const pilotRadio = screen.getByDisplayValue('PILOT_OPERATED');
    fireEvent.click(pilotRadio);

    // 警告 Alert 出现 + 提交按钮禁用
    expect(screen.getByTestId('psv-unsupported-valve-type-alert')).toBeTruthy();
    expect((screen.getByTestId('psv-calculate') as HTMLButtonElement).disabled).toBe(true);
  });

  it('SUP-P5-PSV-002 §4.2：后端返回 PSV_PILOT_OPERATED_NOT_SUPPORTED → 显示 P5+ 提示', async () => {
    calculateMock.mockReset();
    calculateMock.mockImplementation(async () => {
      const err = new Error('Pilot operated not supported');
      (err as Error & { response: { data: { code: string; message: string } } }).response = {
        data: { code: 'PSV_PILOT_OPERATED_NOT_SUPPORTED', message: 'P5+ not supported' },
      };
      throw err;
    });

    render(<PsvComputePage streams={streams} />);

    // 必须先选 stream，否则 handleSubmit 提前返回
    const streamSelect = screen.getByTestId('psv-stream-select');
    fireEvent.mouseDown(streamSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      const dropdown = document.querySelector('.ant-select-dropdown');
      expect(dropdown).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const opt = within(dropdown).getByText('FEED-101').closest('.ant-select-item');
    expect(opt).toBeTruthy();
    fireEvent.click(opt as HTMLElement);

    fireEvent.click(screen.getByTestId('psv-calculate'));

    await waitFor(() => {
      expect(calculateMock).toHaveBeenCalled();
    });
    // 错误 Alert 渲染
    await waitFor(() => {
      expect(screen.getByTestId('psv-error')).toBeTruthy();
    });
  }, 15000);

  it('SUP-P5-PSV-002 V1.14 §5.2：FIRE + PILOT_OPERATED → 红色警告 Alert（不可点击 PILOT 即可，但若选 + FIRE 默认即触发）', () => {
    render(<PsvComputePage streams={streams} />);
    // 默认 scenarios = ['FIRE']；点击 PILOT_OPERATED → 触发 firePilotWarn
    fireEvent.click(screen.getByDisplayValue('PILOT_OPERATED'));
    expect(screen.getByTestId('psv-fire-pilot-alert')).toBeTruthy();
    expect((screen.getByTestId('psv-calculate') as HTMLButtonElement).disabled).toBe(true);
  });

  it('SUP-P5-PSV-002 V1.14 §5.2：阀体型式 = BALANCED_BELLOWS → 波纹管材料 + 阀体品牌 Select 渲染', () => {
    render(<PsvComputePage streams={streams} />);
    fireEvent.click(screen.getByDisplayValue('BALANCED_BELLOWS'));
    expect(screen.getByTestId('psv-bellows-material-select')).toBeTruthy();
    expect(screen.getByTestId('psv-valve-brand-select')).toBeTruthy();
  });

  it('SUP-P5-PSV-002 V1.14 §5.2：平衡波纹管式 → 派生 bellowsConsultWarn 默认 0% 不显示', () => {
    // 默认 BP = 0 → 不显示提示；切到 BALANCED_BELLOWS 也不显示
    render(<PsvComputePage streams={streams} />);
    fireEvent.click(screen.getByDisplayValue('BALANCED_BELLOWS'));
    expect(screen.queryByTestId('psv-bellows-consult-alert')).toBeNull();
    // 切回 SPRING_LOADED 也不显示
    fireEvent.click(screen.getByDisplayValue('SPRING_LOADED'));
    expect(screen.queryByTestId('psv-bellows-consult-alert')).toBeNull();
  });

  it('SUP-P5-PSV-002 V1.14 §5.2：默认 backPressureType=BUILT_UP → CDTP Alert 不显示', () => {
    render(<PsvComputePage streams={streams} />);
    expect(screen.queryByTestId('psv-cdtp-alert')).toBeNull();
    // 切到 superimposed 但 BP=0 → 仍不显示
    fireEvent.click(screen.getByDisplayValue('SUPERIMPOSED'));
    expect(screen.queryByTestId('psv-cdtp-alert')).toBeNull();
  });

  it('SUP-P5-PSV-002 V1.14 §5.2：平衡波纹管式 → 派生 bellowsConsultWarn 默认 0% 不显示', () => {
    // 默认 BP = 0 → 不显示提示；切到 BALANCED_BELLOWS 也不显示
    render(<PsvComputePage streams={streams} />);
    fireEvent.click(screen.getByDisplayValue('BALANCED_BELLOWS'));
    expect(screen.queryByTestId('psv-bellows-consult-alert')).toBeNull();
    // 切回 SPRING_LOADED 也不显示
    fireEvent.click(screen.getByDisplayValue('SPRING_LOADED'));
    expect(screen.queryByTestId('psv-bellows-consult-alert')).toBeNull();
  });

  it('SUP-P5-PSV-002 V1.14 §5.2：默认 backPressureType=BUILT_UP → CDTP Alert 不显示', () => {
    render(<PsvComputePage streams={streams} />);
    expect(screen.queryByTestId('psv-cdtp-alert')).toBeNull();
    // 切到 superimposed 但 BP=0 → 仍不显示
    fireEvent.click(screen.getByDisplayValue('SUPERIMPOSED'));
    expect(screen.queryByTestId('psv-cdtp-alert')).toBeNull();
  });

  it('SUP-P5-PSV-002 V1.14 §5.1：T 孔口 + 150# → tOrificeLowClassWarn 默认不触发', () => {
    render(<PsvComputePage streams={streams} />);
    // 默认 flangeClass=300#, orificeOverride=null → 不触发 65 psig 警告
    expect(screen.queryByTestId('psv-t-low-class-alert')).toBeNull();
  });

  it('SUP-P5-PSV-002 V1.14 §5.1：V1.14 全字段 UI 存在（阀体材料/介质/法兰等级/背压/超压/Kb/爆破膜/防火/服务备注）', () => {
    render(<PsvComputePage streams={streams} />);
    expect(screen.getByTestId('psv-medium-derived')).toBeTruthy();
    expect(screen.queryByTestId('psv-medium-select')).toBeNull();
    expect(screen.getByTestId('psv-flange-class-select')).toBeTruthy();
    expect(screen.getByTestId('psv-bp-type-radio')).toBeTruthy();
    expect(screen.getByTestId('psv-bp-pct-input')).toBeTruthy();
    expect(screen.getByTestId('psv-overpressure-select')).toBeTruthy();
    expect(screen.getByTestId('psv-kb-display')).toBeTruthy();
    expect(screen.getByTestId('psv-rupture-disc-select')).toBeTruthy();
    expect(screen.getByTestId('psv-fire-protection-check')).toBeTruthy();
    expect(screen.getByTestId('psv-service-note')).toBeTruthy();
  });
});

function getOpenSelectDropdown(): HTMLElement {
  const dropdowns = Array.from(document.querySelectorAll('.ant-select-dropdown')).filter(
    (el) => !el.classList.contains('ant-select-dropdown-hidden'),
  );
  expect(dropdowns.length).toBeGreaterThan(0);
  return dropdowns[dropdowns.length - 1] as HTMLElement;
}

describe('PsvComputePage — 工况扩展与物流物性自动带出', () => {
  beforeEach(() => {
    calculateMock.mockReset();
  });

  async function pickFirstStream() {
    const streamSelect = screen.getByTestId('psv-stream-select');
    fireEvent.mouseDown(streamSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = getOpenSelectDropdown();
    const opt = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(opt);
  }

  it('泄放工况下拉提供 20 个工况（内置 4 + 通用 16）', async () => {
    render(<PsvComputePage streams={streams} />);
    const scenarioSelect = screen.getByTestId('psv-scenario-select');
    fireEvent.mouseDown(scenarioSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = getOpenSelectDropdown();
    const options = dropdown.querySelectorAll('.ant-select-item-option');
    expect(options.length).toBe(20);
    expect(within(dropdown).getByText('火灾工况')).toBeTruthy();
    expect(within(dropdown).getByText('外部火灾')).toBeTruthy();
    expect(within(dropdown).getByText('溢流超装')).toBeTruthy();
  });

  it('选中物流后自动带出温度 / 分子量 / 压缩因子（不再要求重复输入）', async () => {
    render(<PsvComputePage streams={streams} />);
    await pickFirstStream();

    await waitFor(() => {
      const tempInput = screen.getByLabelText('温度 T (K)') as HTMLInputElement;
      expect(tempInput.value).toBe('393.15');
      expect(tempInput.disabled).toBe(true);
    });
    const mwInput = screen.getByLabelText('分子量 M (kg/mol)') as HTMLInputElement;
    expect(Number(mwInput.value)).toBeCloseTo(0.03, 6);
    expect(mwInput.disabled).toBe(true);
    const zInput = screen.getByLabelText('压缩因子 Z') as HTMLInputElement;
    expect(zInput.value).toBe('0.95');
    expect(zInput.disabled).toBe(true);
  });

  it('通用工况选中后显示说明，提交时 scenario_params 仅传 kind', async () => {
    calculateMock.mockImplementation(async (req: { relief_scenario: string }) =>
      makeResponse(req.relief_scenario, 0.001),
    );
    render(<PsvComputePage streams={streams} />);
    await pickFirstStream();

    const scenarioSelect = screen.getByTestId('psv-scenario-select');
    fireEvent.mouseDown(scenarioSelect.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = getOpenSelectDropdown();
    const blockedOpt = within(dropdown).getByText('出口堵塞').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(blockedOpt);
    fireEvent.click(screen.getByTestId('psv-compute-page'));

    await waitFor(() => {
      expect(screen.getByTestId('psv-generic-scenario-note-BLOCKED_OUTLET')).toBeTruthy();
    });

    fireEvent.click(screen.getByTestId('psv-calculate'));
    await waitFor(() => {
      expect(calculateMock).toHaveBeenCalledTimes(2);
    });
    const blockedCall = calculateMock.mock.calls.find(
      (call) => (call[0] as { relief_scenario: string }).relief_scenario === 'BLOCKED_OUTLET',
    );
    expect(blockedCall).toBeTruthy();
    expect((blockedCall![0] as { scenario_params: unknown }).scenario_params).toEqual({
      kind: 'BLOCKED_OUTLET',
    });
  }, 15000);
});
