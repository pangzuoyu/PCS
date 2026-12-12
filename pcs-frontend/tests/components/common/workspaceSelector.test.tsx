/**
 * **工作区选择器**测试（批 A3 · T1-b · TODO-167 · SPEC §3.2 TopBar）。
 *
 * ## 为什么要有这组测试
 *
 * 批 A3 之前，前端**拿不到**「别人建的项目」的工作区 ⇒ ⇒ ⇒ 9 个页面只能发
 * **占位 id** ⇒ ⇒ ⇒ 生产上必 404 / MISMATCH。
 *
 * ⇒ ⇒ 现在项目自带的 FORMAL 工作区通过 `GET /projects/{id}` 的 `workspace_id`
 * 暴露出来 ⇒ ⇒ ⇒ **非 admin 也能拿到** ⇒ ⇒ ⇒ 这条链路的每个环节都要钉住：
 *
 * 1. 候选来源 = **项目自带工作区 ∪ 我自己拥有且挂该项目下的工作区**；
 * 2. 没有候选 ⇒ ⇒ **不渲染**下拉（不是渲染空框）；
 * 3. 类型标记（FORMAL / PERSONAL / TEMPORARY）按 SPEC §3.2；
 * 4. 切换 ⇒ ⇒ store 的 `currentWorkspaceId` 跟着变。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

vi.mock('../../../src/api/client', () => ({
  api: { get: vi.fn() },
  handleSessionOver: vi.fn(),
}));

import { ProjectSelector } from '../../../src/components/common/ProjectSelector';
import { useProjectScopeStore } from '../../../src/store/projectScope';
import { api } from '../../../src/api/client';
import { useAuth } from '../../../src/store/auth';

const get = vi.mocked(api.get);

function ok(data: unknown) {
  return { data } as never;
}

/** 授权行（`/user-projects/me`）。 */
function grant(projectId: string) {
  return {
    id: 'grant-1',
    user_id: '00000000-0000-0000-0000-0000000a11ce',
    project_id: projectId,
    role_in_project: 'DESIGNER',
    granted_by: null,
    granted_at: null,
    revoked_at: null,
    revoked_by: null,
  };
}

/**
 * 端点桩。
 *
 * @param projectWorkspaceId 项目自带的 FORMAL 工作区（`ProjectOut.workspace_id`）
 * @param ownWorkspaces 我自己拥有的工作区（`GET /workspaces` 的结果）
 */
function serve(projectWorkspaceId: string | null, ownWorkspaces: unknown[] = []): void {
  get.mockImplementation((url: string) => {
    if (url === '/user-projects/me') return Promise.resolve(ok([grant('proj-a')]));
    if (url === '/workspaces') return Promise.resolve(ok(ownWorkspaces));
    if (url.startsWith('/workspaces/')) {
      const id = url.replace('/workspaces/', '');
      return Promise.resolve(
        ok({
          workspace_id: id,
          workspace_type: 'FORMAL',
          name: '项目正式工作区',
          project_id: 'proj-a',
          owner_id: '00000000-0000-0000-0000-0000000a11ce',
          status: 'ACTIVE',
        }),
      );
    }
    if (url === '/projects/proj-a') {
      return Promise.resolve(
        ok({
          project_id: 'proj-a',
          project_no: 'PRJ-1',
          project_name: '乙烯项目',
          project_type: 'PETROCHEMICAL',
          product_category: 'ETHYLENE',
          electricity_value_type: 'EQUIVALENT_VALUE',
          unit_system: 'SI',
          status: 'ACTIVE',
          // ⚠️ **项目自带的正式工作区**（批 A3 · T1-a）
          workspace_id: projectWorkspaceId,
        }),
      );
    }
    return Promise.reject({ response: { status: 404 } } as never);
  });
}

/** 打开**第二个**下拉（工作区选择器）—— antd popup 挂在 body 上。 */
async function openWorkspaceDropdown(): Promise<HTMLElement> {
  const select = screen.getByTestId('workspace-selector').closest('.ant-select')?.querySelector(
    '.ant-select-selector',
  ) as HTMLElement;
  fireEvent.mouseDown(select);
  await waitFor(() => {
    expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
  });
  return document.querySelector('.ant-select-dropdown') as HTMLElement;
}

beforeEach(() => {
  get.mockReset();
  useProjectScopeStore.getState().reset();
  useAuth.getState().clearSession();
  useAuth.getState().setSession({
    access_token: 'token-alice',
    refresh_token: 'refresh-alice',
    username: 'alice',
    role: 'DESIGNER',
    user_id: '00000000-0000-0000-0000-0000000a11ce',
  });
});

describe('工作区选择器 — 候选来源', () => {
  it('**非 admin** 也能拿到项目自带的 FORMAL 工作区（`GET /workspaces` 只列自己的）', async () => {
    // ⚠️ `/workspaces` 返**空**（= 我一个工作区都没有）⇒ ⇒ ⇒ 候选只能来自
    //    `GET /projects/{id}` 的 `workspace_id` ⇒ ⇒ ⇒ 非 admin 的唯一入口。
    serve('ws-formal');
    render(<ProjectSelector />);
    await waitFor(() => expect(screen.getByTestId('workspace-selector')).toBeTruthy());
    const dropdown = await openWorkspaceDropdown();
    expect(within(dropdown).getByText('项目正式工作区')).toBeTruthy();
    expect(within(dropdown).getByTestId('workspace-type-formal')).toBeTruthy();
  });

  it('我自己拥有且挂该项目下的工作区 ⇒ 也进候选（PERSONAL 灰标）', async () => {
    serve('ws-formal', [
      {
        workspace_id: 'ws-personal',
        workspace_type: 'PERSONAL',
        name: '我的个人空间',
        project_id: 'proj-a',
        status: 'ACTIVE',
      },
    ]);
    render(<ProjectSelector />);
    await waitFor(() => expect(screen.getByTestId('workspace-selector')).toBeTruthy());
    const dropdown = await openWorkspaceDropdown();
    expect(within(dropdown).getByText('我的个人空间')).toBeTruthy();
    expect(within(dropdown).getByTestId('workspace-type-personal')).toBeTruthy();
  });

  it('没有候选 ⇒ **不渲染**下拉（不是渲染空框）', async () => {
    // ⚠️ 项目没有 workspace_id（`null`）⇒ ⇒ ⇒ 也没有自己的工作区
    serve(null);
    render(<ProjectSelector />);
    await waitFor(() => expect(screen.getByTestId('project-selector')).toBeTruthy());
    expect(screen.queryByTestId('workspace-selector')).toBeNull();
  });
});

describe('工作区选择器 — 切换', () => {
  it('切换工作区 ⇒ store 的 `currentWorkspaceId` 跟着变', async () => {
    serve('ws-formal', [
      {
        workspace_id: 'ws-personal',
        workspace_type: 'PERSONAL',
        name: '我的个人空间',
        project_id: 'proj-a',
        status: 'ACTIVE',
      },
    ]);
    render(<ProjectSelector />);
    await waitFor(() => expect(screen.getByTestId('workspace-selector')).toBeTruthy());
    await waitFor(() =>
      expect(useProjectScopeStore.getState().currentWorkspaceId).toBe('ws-formal'),
    );
    const dropdown = await openWorkspaceDropdown();
    fireEvent.click(within(dropdown).getByText('我的个人空间').closest('.ant-select-item')!);
    await waitFor(() =>
      expect(useProjectScopeStore.getState().currentWorkspaceId).toBe('ws-personal'),
    );
  });

  it('默认选中 = **项目自带的那个**（FORMAL）', async () => {
    serve('ws-formal', [
      {
        workspace_id: 'ws-personal',
        workspace_type: 'PERSONAL',
        name: '我的个人空间',
        project_id: 'proj-a',
        status: 'ACTIVE',
      },
    ]);
    render(<ProjectSelector />);
    await waitFor(() =>
      expect(useProjectScopeStore.getState().currentWorkspaceId).toBe('ws-formal'),
    );
  });
});
