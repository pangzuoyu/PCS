/**
 * EquipListPublishPage 测试（批 3 · `TODO-312` · ADR-0025 · 裁决 B3-1）。
 *
 * ## 本文件钉的规则
 *
 * 1. **无权 ⇒ 入口不渲染 且 一个请求都不发**（B3-1 的前端口径 · 判据 = 请求数 0）
 * 2. **有权 ⇒ 提交体逐字**（`accept_window.window_seconds` / `.reason` · 不是 camelCase）
 * 3. **不声明 ⇒ 请求体里没有 `accept_window`**（ADR-0025 的「**或**」）
 * 4. **409 ⇒ 渲染 4 类计数与 id 样本**（窗口快照 = **真相源**）
 * 5. **预览计数来自后端端点**（4 类含来源未知 · 前端不复刻判据）
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import { EquipListPublishPage } from '../../src/pages/equip/EquipListPublishPage';
import { EquipmentListPage } from '../../src/pages/equip/EquipmentListPage';
import { equipListApi } from '../../src/api/equipList';
import { useProjectScope } from '../../src/hooks/useProjectScope';
import { useAuth } from '../../src/store/auth';

vi.mock('../../src/api/equipList', () => ({
  equipListApi: { list: vi.fn(), preview: vi.fn(), publish: vi.fn() },
}));

vi.mock('../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

const list = vi.mocked(equipListApi.list);
const previewApi = vi.mocked(equipListApi.preview);
const publish = vi.mocked(equipListApi.publish);
const scope = vi.mocked(useProjectScope);

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';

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
  previewApi.mockReset();
  publish.mockReset();
  scope.mockReset();
  useAuth.setState({ role: null, accessToken: null });
  setScope('PROJECT_LEAD');
  list.mockResolvedValue({ items: [], total: 0, limit: 500, offset: 0 });
  previewApi.mockResolvedValue({
    syncing_count: 0,
    need_recalc_count: 0,
    syncing_equipment_ids: [],
    need_recalc_equipment_ids: [],
    total_equipment_count: 0,
    not_checked_count: 0,
    not_checked_equipment_ids: [],
    unknown_source_count: 0,
    unknown_source_equipment_ids: [],
    window_age_seconds: null,
    oldest_change_at: null,
  });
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
    expect(previewApi).not.toHaveBeenCalled();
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

describe('EquipListPublishPage —— 预览计数来自后端端点（TODO-353）', () => {
  it('4 类计数（含来源未知）直接显示后端快照，不读设备行', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    previewApi.mockResolvedValue({
      syncing_count: 1,
      need_recalc_count: 2,
      syncing_equipment_ids: ['eq-sync'],
      need_recalc_equipment_ids: ['eq-recalc'],
      total_equipment_count: 4,
      not_checked_count: 1,
      not_checked_equipment_ids: ['eq-draft'],
      unknown_source_count: 3,
      unknown_source_equipment_ids: ['eq-unknown'],
      window_age_seconds: 42,
      oldest_change_at: '2026-12-19T01:00:00Z',
    });
    render(<EquipListPublishPage />);
    await waitFor(() =>
      expect(screen.getByTestId('equip-list-publish-preview-total').textContent).toBe('4'),
    );
    expect(previewApi).toHaveBeenCalledWith(PROJECT_ID);
    expect(list).not.toHaveBeenCalled();
    expect(screen.getByTestId('equip-list-publish-preview-syncing').textContent).toBe('1');
    expect(screen.getByTestId('equip-list-publish-preview-need-recalc').textContent).toBe('2');
    expect(screen.getByTestId('equip-list-publish-preview-not-checked').textContent).toBe('1');
    expect(screen.getByTestId('equip-list-publish-preview-unknown-source').textContent).toBe('3');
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

    expect(failureText).toContain('如需带窗口发布');
  });

  it('硬阻断 DEVICE_NOT_CHECKED ⇒ 不显示「窗口开着」指引，但保留计数表', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    publish.mockRejectedValue({
      response: {
        status: 409,
        data: {
          code: 'EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED',
          message: '存在未签审设备 ⇒ 不许发布',
          detail: {
            syncing_count: 0,
            need_recalc_count: 0,
            not_checked_count: 2,
            not_checked_equipment_ids: ['eq-nc-1', 'eq-nc-2'],
            unknown_source_count: 0,
            total_equipment_count: 5,
          },
        },
      },
    });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());
    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(screen.getByTestId('equip-list-publish-failure')).toBeTruthy());
    const failureText = screen.getByTestId('equip-list-publish-failure').textContent ?? '';
    expect(failureText).toContain('EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED');
    expect(failureText).toContain('硬阻断');
    expect(failureText).not.toContain('如需带窗口发布');
    expect(screen.getByTestId('equip-list-publish-window-not-checked').textContent).toContain('2 台');
  });

  it('窗口超龄 WINDOW_EXPIRED ⇒ 不显示「窗口开着」指引，但保留计数表', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 't' });
    publish.mockRejectedValue({
      response: {
        status: 409,
        data: {
          code: 'EQUIP_LIST_PUBLISH_WINDOW_EXPIRED',
          message: '窗口已经超龄 ⇒ 不许发布',
          detail: {
            syncing_count: 1,
            syncing_equipment_ids: ['eq-syncing'],
            need_recalc_count: 0,
            not_checked_count: 0,
            unknown_source_count: 0,
            total_equipment_count: 1,
            window_age_seconds: 512,
          },
        },
      },
    });
    render(<EquipListPublishPage />);
    await waitFor(() => expect(screen.getByTestId('equip-list-publish-submit')).toBeTruthy());
    fireEvent.click(screen.getByTestId('equip-list-publish-submit'));

    await waitFor(() => expect(screen.getByTestId('equip-list-publish-failure')).toBeTruthy());
    const failureText = screen.getByTestId('equip-list-publish-failure').textContent ?? '';
    expect(failureText).toContain('EQUIP_LIST_PUBLISH_WINDOW_EXPIRED');
    expect(failureText).toContain('超过 300 秒');
    expect(failureText).not.toContain('如需带窗口发布');
    expect(screen.getByTestId('equip-list-publish-window-syncing').textContent).toContain('1 台');
  });
});
