/**
 * HeatComputePage 测试（P5-4 frontend / Task 4）。
 *
 * 覆盖 V1.3 SPEC §7.11.6：
 * - PageHeader + 导入表单（设备位号 + 业务 tag + 3 选项换热器类型 + 源流可选）
 * - StateBadge module=HEAT（4 态子集扩展验证）
 * - 重量估算折叠面板默认折叠
 * - 导入按钮 + 估算按钮 + 重置按钮存在
 *
 * 注：完整 API 交互（import/get/estimate）由 tests/api/heat_api.test.ts +
 * tests/mocks/test_heat_handlers.ts (Task 6) 覆盖；本页测保持 UI 形态断言。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { HeatComputePage } from '../../../src/pages/heat/HeatComputePage';

// 不需要真实 heatApi（API 行为已被 tests/api/heat_api.test.ts 覆盖）
const importHtriMock = vi.fn();
vi.mock('../../../src/api/heat', () => ({
  heatApi: {
    importHtri: (...args: unknown[]) => importHtriMock(...args),
    get: vi.fn(),
    estimateWeight: vi.fn(),
    calculate: vi.fn(),
  },
}));

const submitApprovalMock = vi.fn();
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: {
    submitApproval: (...args: unknown[]) => submitApprovalMock(...args),
  },
}));

// mock streamApi：避免 useEffect 真发请求（OPEN-6 Select 数据源）
vi.mock('../../../src/api/stream', () => ({
  streamApi: {
    list: vi.fn().mockResolvedValue([
      { stream_id: 's-101', stream_name: '进料物流', phase: 'LIQUID' },
      { stream_id: 's-102', stream_name: '塔顶蒸汽', phase: 'VAPOR' },
    ]),
  },
}));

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

beforeEach(() => {
  importHtriMock.mockReset();
  submitApprovalMock.mockReset();
});

async function renderHtriTab() {
  const user = userEvent.setup();
  const utils = render(<HeatComputePage />);
  await user.click(screen.getByRole('tab', { name: 'HTRI 导入与重量估算' }));
  await screen.findByText('导入 HTRI 文件');
  return { user, ...utils };
}

describe('HeatComputePage — 渲染 (P5-4 frontend)', () => {
  it('渲染 PageHeader + 工艺计算页签 + 导入表单 + 重量估算折叠', async () => {
    await renderHtriTab();
    expect(screen.getByTestId('heat-compute-page')).toBeTruthy();
    // PageHeader title
    expect(screen.getByText('换热器计算')).toBeTruthy();
    // PageHeader 重置按钮（actions 槽）
    expect(screen.getByTestId('page-header-actions')).toBeTruthy();
    expect((screen.getByTestId('page-header-actions').textContent || '').replace(/\s+/g, '')).toContain('重置');
    // 导入 HTRI 按钮
    expect(screen.getByRole('button', { name: '导入 HTRI' })).toBeTruthy();
    // 选择 HTRI .txt 文件 按钮（Upload 触发）
    expect(screen.getByRole('button', { name: /选择 HTRI/ })).toBeTruthy();
  });

  it('换热器类型 Radio：3 选项（SHELL_TUBE / AIR_COOL / PLATE）', async () => {
    await renderHtriTab();
    expect(screen.getByText('SHELL_TUBE（管壳式）')).toBeTruthy();
    expect(screen.getByText('AIR_COOL（空冷）')).toBeTruthy();
    expect(screen.getByText('PLATE（板式）')).toBeTruthy();
  });

  it('未导入时重量估算面板不可见（条件渲染）', async () => {
    await renderHtriTab();
    // heatDetail 为 null → 折叠面板不渲染
    expect(screen.queryByText('TEMA 9th 重量估算')).toBeNull();
    // StateBadge 仅在 heatDetail 存在时渲染
    expect(screen.queryByTestId('state-badge')).toBeNull();
  });

  it('导入按钮在未选择文件时禁用', async () => {
    await renderHtriTab();
    const importBtn = screen.getByRole('button', { name: '导入 HTRI' });
    expect(importBtn).toBeDisabled();
  });

  it('源流 Select 渲染（OPEN-6：Input → Select）', async () => {
    await renderHtriTab();
    // Select 触发器显示 placeholder（mock streamApi 已 resolve）
    expect(screen.getByText(/选择源流/)).toBeTruthy();
    // 旧的 Input placeholder "UUID（可选）" 应不再出现
    expect(screen.queryByPlaceholderText(/^UUID（可选）$/)).toBeNull();
  });

  it('导入后显示草稿并支持提交校审', async () => {
    importHtriMock.mockResolvedValue({
      calc_id: '00000000-0000-0000-0000-000000000101',
      calc_type: 'HEAT',
      record_hash: '0123456789abcdef',
      project_id: '00000000-0000-0000-0000-000000000001',
      equipment_no: 'E-201',
      equipment_name: '换热器',
      tag_number: 'E-201',
      exchanger_category: 'SHELL_TUBE',
      duty_w: 120000,
      output_json: {},
      sign_status: 'DRAFT',
    });
    submitApprovalMock.mockResolvedValue({
      record_type: 'HeatResult',
      record_id: '00000000-0000-0000-0000-000000000101',
      from_status: 'DRAFT',
      to_status: 'IN_APPROVAL',
      approval_step: 1,
      approval_depth: 2,
      approval_role: 'CHECKER',
    });
    const { user, container } = await renderHtriTab();

    // 未导入时提交校审禁用
    expect(screen.getByRole('button', { name: '提交校审' })).toBeDisabled();

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(
      fileInput,
      new File(['duty=120000'], 'htri.txt', { type: 'text/plain' }),
    );
    // 设备位号与业务 tag 都使用 E-201 placeholder
    const inputs = screen.getAllByPlaceholderText('E-201');
    await user.type(inputs[0], 'E-201');
    await user.type(inputs[1], 'E-201');
    await user.click(screen.getByText('SHELL_TUBE（管壳式）'));
    await user.click(screen.getByRole('button', { name: '导入 HTRI' }));

    await waitFor(() => {
      expect(importHtriMock).toHaveBeenCalledTimes(1);
      expect(screen.getByText('草稿')).toBeTruthy();
    });

    const submitBtn = screen.getByRole('button', { name: '提交校审' });
    expect(submitBtn).not.toBeDisabled();
    await user.click(submitBtn);

    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith(
        'HeatResult',
        '00000000-0000-0000-0000-000000000101',
      );
      expect(screen.getAllByText('审批中').length).toBeGreaterThan(0);
    });
  });
});
