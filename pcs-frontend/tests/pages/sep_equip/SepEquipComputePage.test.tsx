/**
 * SepEquipComputePage 测试（P5-2-4 / Task 12）。
 *
 * 覆盖 SPEC §7.11.4：
 * - PageHeader + 输入表单 + 结果占位
 * - 设备类型 Radio：5 选项（CYCLONE/MIST_ELIMINATOR/GRAVITY/VANE/FIBER）
 * - 计算按钮触发（未选物流 → 错误）
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { SepEquipComputePage } from '../../../src/pages/sep_equip/SepEquipComputePage';

// mock sepEquipApi + streamApi（OPEN-4-2：Props 注入 OR 自取两条路都覆盖）
const saveResultMock = vi.fn().mockResolvedValue({
  calc_id: 'se-1',
  calc_type: 'CYCLONE',
  record_hash: 'rh-se-1',
  stream_id: 's-1',
  lineage_ids: [],
  result: { pressure_drop_pa: 540, method: 'LAPPLE' },
  outlet_stream_id: 'out-se',
  outlet_stream_name: 'OUT-SEP-301',
});
const submitApprovalMock = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../src/api/sepEquip', () => ({
  sepEquipApi: {
    calculate: vi.fn().mockResolvedValue({
      calc_id: 'se-1',
      calc_type: 'CYCLONE',
      record_hash: 'rh-se-1',
      stream_id: 's-1',
      lineage_ids: [],
      result: { pressure_drop_pa: 540, method: 'LAPPLE' },
      outlet_stream_id: 'out-se',
      outlet_stream_name: 'OUT-SEP-301',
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

describe('SepEquipComputePage — 渲染 (P5-2-4)', () => {
  it('渲染 PageHeader + 输入表单 + 结果占位', () => {
    render(<SepEquipComputePage streams={streams} />);
    expect(screen.getByTestId('sep-equip-compute-page')).toBeTruthy();
    expect(screen.getByTestId('sep-equip-stream-select')).toBeTruthy();
    expect(screen.getByTestId('sep-equip-device-type')).toBeTruthy();
    expect(screen.getByTestId('sep-equip-result-card')).toBeTruthy();
  });

  it('设备类型 Radio：5 选项', () => {
    render(<SepEquipComputePage streams={streams} />);
    expect(document.body.textContent).toContain('旋风分离器');
    expect(document.body.textContent).toContain('丝网除沫器');
    expect(document.body.textContent).toContain('重力沉降器');
    expect(document.body.textContent).toContain('叶片分离器');
    expect(document.body.textContent).toContain('纤维分离器');
  });

  it('默认 CYCLONE 时 Lapple/Swift/Barth Radio 可见', () => {
    render(<SepEquipComputePage streams={streams} />);
    expect(screen.getByTestId('sep-equip-cyclone-method')).toBeTruthy();
    expect(document.body.textContent).toContain('Lapple (GPSA)');
    expect(document.body.textContent).toContain('Swift');
    expect(document.body.textContent).toContain('Barth');
  });
});

describe('SepEquipComputePage — 错误路径 (P5-2-4)', () => {
  it('未选物流 → 点计算 → 显示「请选择物流」', () => {
    render(<SepEquipComputePage streams={streams} />);
    fireEvent.click(screen.getByTestId('sep-equip-calculate'));
    expect(screen.getByTestId('sep-equip-error')).toBeTruthy();
    expect(screen.getByTestId('sep-equip-error').textContent).toContain('请选择物流');
  });
});

describe('SepEquipComputePage — OPEN-4-2: 无 Props 时自取 streams + sepEquipApi', () => {
  it('未传 streams：渲染后 streamApi.list 触发，Select 显示流', async () => {
    render(<SepEquipComputePage />);
    // 等 streamApi 解析 + 打开下拉验证 option 文本（仿 WorkspaceSwitcher / VesselComputePage）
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

  it('未传 onCalculate：点计算触发 sepEquipApi.calculate（异步）', async () => {
    render(<SepEquipComputePage streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.click(screen.getByTestId('sep-equip-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('sep-equip-result-table')).toBeTruthy();
    });
  });

  it('计算后保存结果并提交校审（SepEquipResult）', async () => {
    saveResultMock.mockClear();
    submitApprovalMock.mockClear();
    render(<SepEquipComputePage streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.click(screen.getByTestId('sep-equip-calculate'));
    await waitFor(() => {
      expect(screen.getByTestId('sep-equip-result-table')).toBeTruthy();
    });

    fireEvent.click(screen.getByTestId('sep-equip-save'));
    await waitFor(() => {
      expect(saveResultMock).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId('sep-equip-save-status').textContent).toContain('已保存');
    });

    fireEvent.click(screen.getByTestId('sep-equip-submit-review'));
    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith('SepEquipResult', 'se-1');
      expect(screen.getByTestId('sep-equip-save-status').textContent).toContain('已提交校审');
    });
  });
});