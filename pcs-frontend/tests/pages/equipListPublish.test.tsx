/**
 * EquipListPublishPage 测试（批 3 · `TODO-312` · ADR-0025 · 裁决 B3-1）。
 *
 * ## 本文件钉的规则
 *
 * 1. **无权 ⇒ 入口不渲染 且 一个请求都不发**（B3-1 的前端口径 · 判据 = 请求数 0）
 * 2. **有权 ⇒ 提交体逐字**（`accept_window.window_seconds` / `.reason` · 不是 camelCase）
 * 3. **不声明 ⇒ 请求体里没有 `accept_window`**（ADR-0025 的「**或**」）
 * 4. **409 ⇒ 渲染 4 类计数与 id 样本**（窗口快照 = **真相源**）
 * 5. **预览口径与后端逐字一致**（同步中 / 待重算 / 未签审）
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import { EquipListPublishPage } from '../../src/pages/equip/EquipListPublishPage';
import { EquipmentListPage } from '../../src/pages/equip/EquipmentListPage';
import { equipListApi } from '../../src/api/equipList';
import { useProjectScope } from '../../src/hooks/useProjectScope';
import { useAuth } from '../../src/store/auth';
import type { components } from '../../src/types/api';

type EquipListResponse = components['schemas']['EquipListResponse'];

vi.mock('../../src/api/equipList', () => ({
  equipListApi: { list: vi.fn(), publish: vi.fn() },
}));

vi.mock('../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

const list = vi.mocked(equipListApi.list);
const publish = vi.mocked(equipListApi.publish);
const scope = vi.mocked(useProjectScope);

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';

/** 一行设备（只填必填字段 · 其余按用例覆盖）。 */
function row(overrides: Partial<EquipListResponse>): EquipListResponse {
  return {
    equipment_id: 'eq-1',
    equipment_type_project_id: PROJECT_ID,
    type_code: 'PUMP',
    equipment_name: '泵',
    equipment_status: 'A',
    sign_status: 'CHECKED',
    actual_data_status: 'CONFIRMED',
    project_id: PROJECT_ID,
    workspace_id: 'w1',
    ...overrides,
  };
}

/** 设项目作用域（`roleInProject` = 当前项目里的角色）。 */
function setScope(roleInProject: string | null): void {
  scope.mockReturnValue({
    projectId: PROJECT_ID,
    projects: [{ projectId: PROJECT_ID, name: '演示项目', roleInProject }],
    loading: false,
    error: null,
    workspaceId: 'w1',
    workspaces: [],
    selectWorkspace: vi.fn(),
    selectProject: vi.fn(),
  });
}

beforeEach(() => {
  list.mockReset();
  publish.mockReset();
  scope.mockReset();
  useAuth.setState({ role: null, accessToken: null });
  setScope('PROJECT_LEAD');
  list.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
  publish.mockResolvedValue({
    deliverable_id: 'd-1',
    deliverable_version_id: 'v-1',
    doc_no: 'P-DEMO-EQUIP_LIST-001',
    rev: '1',
    sign_state: 'PENDING',
    window: {
      syncing_count: 0,
      need_recalc_count: 0,
      total_equipment_count: 0,
      not_checked_count: 0,
      unknown_source_count: 0,
      window_age_seconds: 0,
      oldest_change_at: '2026-12-19T01:00:00Z',
    },
  });
});

describe('EquipListPublishPage —— 权限（B3-1）', () => {
  it('有权（全局 VIEWER + **项目内** PROJECT_LEAD）⇒ 页面可见', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 't' });
    setScope('PROJECT_LEAD');
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-page')).toBeTruthy());
    expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy();
  });

  it('⚠️ 无权（全局 VIEWER + 项目 REVIEWER）⇒ **入口不渲染 且 请求数 = 0**', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 't' });
    setScope('REVIEWER');
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-forbidden')).toBeTruthy());
    expect(screen.queryByTestId('equip-list-publish-submit')).toBeNull();
    // ⚠️ **判据 = 请求数 0**（预览也不发 ⇒ 无权的人连读都不触发）
    expect(list).not.toHaveBeenCalled();
    expect(publish).not.toHaveBeenCalled();
  });
});

describe('设备台账页的发布入口 —— 同样按角色隐藏（B3-1）', () => {
  it('有权 ⇒ 入口出现', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 't' });
    setScope('PROJECT_LEAD');
    render(
      <MemoryRouter>
        <EquipmentListPage />
      </MemoryRouter>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('equipment-list-publish-entry')).toBeTruthy(),
    );
  });

  it('⚠️ 无权 ⇒ **入口不渲染**（不是点进去吃 403）', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 't' });
    setScope('REVIEWER');
    render(
      <MemoryRouter>
        <EquipmentListPage />
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByTestId('equipment-list-page')).toBeTruthy());
    expect(screen.queryByTestId('equipment-list-publish-entry')).toBeNull();
  });
});

describe('EquipListPublishPage —— 预览口径（与后端逐字一致）', () => {
  it('同步中 / 待重算 / 未签审 三个计数与后端判据一致', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    list.mockResolvedValue({
      items: [
        // 同步中：来源 CHANGED + 设备 CHECKED + 非 NEED_RECALC
        row({ equipment_id: 'eq-sync', source_sign_status: 'CHANGED' }),
        // 待重算（**同时**也是未签审？—— 不，这行是 CHECKED）
        row({ equipment_id: 'eq-recalc', actual_data_status: 'NEED_RECALC' }),
        // 未签审：DRAFT
        row({ equipment_id: 'eq-draft', sign_status: 'DRAFT' }),
        // 来源已变但设备仍 CHECKED **且** 是 NEED_RECALC ⇒ 只算待重算
        row({ equipment_id: 'eq-both', actual_data_status: 'NEED_RECALC', source_sign_status: 'STALE' }),
      ],
      total: 4,
      limit: 500,
      offset: 0,
    });
    render(<EquipListPublishPage />);
    await waitFor(() =>
      expect(screen.getByTestId('equip-list-publish-preview-total').textContent).toBe('4'),
    );
    expect(screen.getByTestId('equip-list-publish-preview-syncing').textContent).toBe('1');
    expect(screen.getByTestId('equip-list-publish-preview-need-recalc').textContent).toBe('2');
    // ⚠️ 后端 `non_checked_predicate()` **不**排除 NEED_RECALC ⇒ 未签审 = 1（只有 DRAFT 那行）
    expect(screen.getByTestId('equip-list-publish-preview-not-checked').textContent).toBe('1');
    // ⚠️ 「来源未知」客户端**算不出来** ⇒ 不编数字
    expect(screen.getByTestId('equip-list-publish-preview-unknown-source').textContent).toContain('服务端判定');
  });
});

describe('EquipListPublishPage —— 提交', () => {
  it('勾选声明 ⇒ 请求体逐字（`window_seconds` / `reason`）', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());

    fireEvent.click(screen.getByTestId('equip-list-publish-declare-switch'));
    await waitFor(() => expect(screen.getByRole('spinbutton')).toBeTruthy());
    fireEvent.change(screen.getByRole('spinbutton'), { target: { value: '120' } });
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '业主同意带窗口发布' } });
    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(publish).toHaveBeenCalled());
    // ⚠️ **字段名逐字** —— `window_seconds` / `reason`（不是 camelCase）
    expect(publish).toHaveBeenCalledWith({
      project_id: PROJECT_ID,
      accept_window: { window_seconds: 120, reason: '业主同意带窗口发布' },
    });
  });

  it('⚠️ 不声明 ⇒ 请求体里**没有** `accept_window`（ADR-0025 的「或」）', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());

    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(publish).toHaveBeenCalled());
    expect(publish).toHaveBeenCalledWith({ project_id: PROJECT_ID });
  });

  it('成功 ⇒ 显示交付物编号 / 版本 / 签署状态（已发起签署 ⇒ 件还没产出）', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());
    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(screen.getByTestId('equip-list-publish-success')).toBeTruthy());
    expect(screen.getByText('P-DEMO-EQUIP_LIST-001')).toBeTruthy();
    expect(screen.getByText('PENDING')).toBeTruthy();
  });
});

describe('EquipListPublishPage —— 409（窗口快照 = 真相源）', () => {
  it('409 ⇒ 渲染 4 类计数与 id 样本 + 后端 message 原文', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    publish.mockRejectedValue({
      response: {
        status: 409,
        data: {
          code: 'EQUIP_LIST_PUBLISH_WINDOW_OPEN',
          message: '来源已变、设备未跟上 ⇒ 窗口开着',
          detail: {
            syncing_count: 1,
            need_recalc_count: 2,
            syncing_equipment_ids: ['eq-syncing'],
            need_recalc_equipment_ids: ['eq-recalc-1', 'eq-recalc-2'],
            total_equipment_count: 5,
            not_checked_count: 3,
            not_checked_equipment_ids: ['eq-nc-1'],
            unknown_source_count: 4,
            unknown_source_equipment_ids: ['eq-us-1'],
            window_age_seconds: 42,
            oldest_change_at: '2026-12-19T01:00:00Z',
          },
        },
      },
    });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());
    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(screen.getByTestId('equip-list-publish-failure')).toBeTruthy());
    // ⚠️ **后端 message 原文**（前端不拼接、不自造）—— 错误码 + 原文都在信封里
    const failureText = screen.getByTestId('equip-list-publish-failure').textContent ?? '';
    expect(failureText).toContain('EQUIP_LIST_PUBLISH_WINDOW_OPEN');
    expect(failureText).toContain('来源已变、设备未跟上 ⇒ 窗口开着');

    const syncing = screen.getByTestId('equip-list-publish-window-syncing').textContent ?? '';
    expect(syncing).toContain('1 台');
    expect(syncing).toContain('eq-syncing');

    const recalc = screen.getByTestId('equip-list-publish-window-need-recalc').textContent ?? '';
    expect(recalc).toContain('2 台');
    expect(recalc).toContain('eq-recalc-1');

    const notChecked = screen.getByTestId('equip-list-publish-window-not-checked').textContent ?? '';
    expect(notChecked).toContain('3 台');

    const unknown = screen.getByTestId('equip-list-publish-window-unknown-source').textContent ?? '';
    expect(unknown).toContain('4 台');
    expect(unknown).toContain('eq-us-1');
  });
});
