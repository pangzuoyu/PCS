/**
 * VesselComputePage 测试（P5-1-4 / Task 5）。
 *
 * 覆盖 SPEC §7.11.3：
 * - PageHeader + 输入表单 + 结果占位
 * - 容器类型 Radio：3 选项（VERTICAL / HORIZONTAL / WITH_DEMISTER）
 * - 计算按钮触发（未选物流 → 错误）
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { VesselComputePage } from '../../../src/pages/vessel/VesselComputePage';

// mock vesselApi + streamApi（OPEN-4-1：Props 注入 OR 自取两条路都覆盖）
const saveResultMock = vi.fn().mockResolvedValue({
  calc_id: 'v-1',
  calc_type: 'VESSEL',
  record_hash: 'rh-1',
  stream_id: 's-1',
  lineage_ids: [],
  result: {
    V_max_ms: 0.45,
    D_min_m: 1.2,
    liquid_volume_m3: 0.5,
    check_result: 'PASS',
    confidence: 'HIGH',
    Q_orifice_m3_s: 0.04,
    Q_overflow_m3_s: 0.02,
    t_drainage_min: 0.5,
  },
  outlet_stream_id: 'out-v',
  outlet_stream_name: 'OUT-VESSEL-201',
});
const submitApprovalMock = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../src/api/vessel', () => ({
  vesselApi: {
    calculate: vi.fn().mockResolvedValue({
      calc_id: 'v-1',
      calc_type: 'VESSEL',
      record_hash: 'rh-1',
      stream_id: 's-1',
      lineage_ids: [],
      result: {
        V_max_ms: 0.45,
        D_min_m: 1.2,
        liquid_volume_m3: 0.5,
        check_result: 'PASS',
        confidence: 'HIGH',
        Q_orifice_m3_s: 0.04,
        Q_overflow_m3_s: 0.02,
        t_drainage_min: 0.5,
      },
      outlet_stream_id: 'out-v',
      outlet_stream_name: 'OUT-VESSEL-201',
    }),
    saveResult: (...args: unknown[]) => saveResultMock(...args),
  },
}));
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: {
    submitApproval: (...args: unknown[]) => submitApprovalMock(...args),
  },
}));

vi.mock('../../../src/api/stream', () => ({
  streamApi: {
    list: vi.fn().mockResolvedValue([
      // ⚠️ `stream_name` = 契约里的「**管段物流号**」⇒ ⇒ ⇒ 这就是标签
      { stream_id: 's-1', stream_name: 'FEED-101', sign_status: 'CHECKED' },
    ]),
  },
}));

const streams = [
  { stream_id: 's-1', stream_name: 'FEED-101', sign_status: 'CHECKED' },
  { stream_id: 's-2', stream_name: 'PROD-201', sign_status: 'DRAFT' },
];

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

describe('VesselComputePage — 渲染 (P5-1-4)', () => {
  it('渲染 PageHeader + 输入表单 + 结果占位', () => {
    render(<VesselComputePage streams={streams} />);
    expect(screen.getByTestId('vessel-compute-page')).toBeTruthy();
    expect(screen.getByTestId('vessel-stream-select')).toBeTruthy();
    expect(screen.getByTestId('vessel-type')).toBeTruthy();
    expect(screen.getByTestId('vessel-result-card')).toBeTruthy();
  });

  it('容器类型 Radio：3 选项', () => {
    render(<VesselComputePage streams={streams} />);
    expect(document.body.textContent).toContain('立式容器');
    expect(document.body.textContent).toContain('卧式容器');
    expect(document.body.textContent).toContain('带除沫器');
  });

  it('默认 vessel_type=VERTICAL 时 ρ/流量/K 输入可见', () => {
    render(<VesselComputePage streams={streams} />);
    expect(screen.getByTestId('vessel-rho-L')).toBeTruthy();
    expect(screen.getByTestId('vessel-rho-V')).toBeTruthy();
    expect(screen.getByTestId('vessel-q-L')).toBeTruthy();
    expect(screen.getByTestId('vessel-q-V')).toBeTruthy();
    expect(screen.getByTestId('vessel-K')).toBeTruthy();
  });
});

describe('VesselComputePage — 错误路径 (P5-1-4)', () => {
  it('未选物流 → 点计算 → 显示「请选择物流」', () => {
    render(<VesselComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('vessel-calculate'));
    expect(screen.getByTestId('vessel-error')).toBeTruthy();
    expect(screen.getByTestId('vessel-error').textContent).toContain('请选择物流');
  });
});

describe('VesselComputePage — OPEN-4-1: 无 Props 时自取 streams + vesselApi', () => {
  it('未传 streams：渲染后 streamApi.list 触发，Select 显示流', async () => {
    render(<VesselComputePage />);
    // 等 streamApi 解析 + 打开下拉验证 option 文本（仿 WorkspaceSwitcher）
    await waitFor(() => {
      expect(document.querySelector('.ant-select-selector')).toBeTruthy();
    });
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    expect(within(dropdown).getByText('FEED-101')).toBeTruthy();
  });

  it('未传 onCalculate：点计算触发 vesselApi.calculate（异步）', async () => {
    render(<VesselComputePage streams={streams} />);
    // antd Select：mouseDown 内层 .ant-select-selector + 等待 dropdown 出现（仿 WorkspaceSwitcher 测试）
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.click(screen.getByTestId('vessel-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('vessel-v-max')).toBeTruthy();
    });
  });
});

describe('VesselComputePage — DRAFT 可选与签审后自动重算', () => {
  const response = {
    calc_id: 'v-1',
    calc_type: 'VESSEL',
    record_hash: 'rh-1',
    stream_id: 's-2',
    lineage_ids: [],
    result: {
      V_max_ms: 0.45,
      D_min_m: 1.2,
      liquid_volume_m3: 0.5,
      check_result: 'PASS',
      confidence: 'HIGH',
      Q_orifice_m3_s: 0.04,
      Q_overflow_m3_s: 0.02,
      t_drainage_min: 0.5,
    },
    outlet_stream_id: 'out-v',
    outlet_stream_name: 'OUT-VESSEL-201',
  } as never;

  function selectOption(label: string): void {
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
  }

  it('DRAFT 物流出现在可选项中', async () => {
    render(<VesselComputePage streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    expect(within(dropdown).getByText('PROD-201')).toBeTruthy();
  });

  it('所选 DRAFT 物流变为 CHECKED 后自动重算', async () => {
    const onCalculate = vi.fn().mockReturnValue(response);
    const { rerender } = render(
      <VesselComputePage streams={streams} onCalculate={onCalculate} />,
    );
    selectOption('PROD-201');
    fireEvent.click(screen.getByTestId('vessel-calculate'));
    await waitFor(() => expect(onCalculate).toHaveBeenCalledTimes(1));

    const checkedStreams = streams.map((s) =>
      s.stream_id === 's-2' ? { ...s, sign_status: 'CHECKED' } : s,
    );
    rerender(<VesselComputePage streams={checkedStreams} onCalculate={onCalculate} />);
    await waitFor(() => expect(onCalculate).toHaveBeenCalledTimes(2));
  });
});

describe('VesselComputePage — 保存结果与提交校审', () => {
  it('计算后保存并提交校审（VesselResult）', async () => {
    saveResultMock.mockClear();
    submitApprovalMock.mockClear();
    render(<VesselComputePage streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.click(screen.getByTestId('vessel-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('vessel-v-max')).toBeTruthy();
    });

    fireEvent.click(screen.getByTestId('vessel-save'));
    await waitFor(() => {
      expect(saveResultMock).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId('vessel-save-status').textContent).toContain('已保存');
    });

    fireEvent.click(screen.getByTestId('vessel-submit-review'));
    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith('VesselResult', 'v-1');
      expect(screen.getByTestId('vessel-save-status').textContent).toContain('已提交校审');
    });
  });
});
