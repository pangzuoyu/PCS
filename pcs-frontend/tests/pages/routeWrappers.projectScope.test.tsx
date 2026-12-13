/**
 * 「项目作用域」路由层测试（P10-C · T2 · TODO-159）。
 *
 * ## 为什么要有这个文件
 *
 * 三个页面此前调**不存在**的端点，且用的是**占位** project id
 * （`00000000-0000-0000-0000-000000000001`）⇒ ⇒ 真后端下 **404**。
 *
 * ⇒ ⇒ 现在：
 * - `/pipe/line-list` ⇒ ⇒ **先解析真项目 id** ⇒ ⇒ 再按项目取一览表；
 * - `/pms` · `/bedd` ⇒ ⇒ **不发请求**（后端确实没有那两个实体）⇒ ⇒ 占位页。
 *
 * ## 本文件钉的规则
 *
 * 1. **绝不用占位 id 发请求**（⇒ ⇒ 断言 URL 里**不含**那个常量）。
 * 2. `/pipe/line-list` 的请求 URL = `/api/v1/projects/{真 id}/pipe-line-list`。
 * 3. `/pms` · `/bedd` ⇒ ⇒ **零请求**。
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import {
  PipeLineListRoute,
  PmsRoute,
  BeddRoute,
  StreamListRoute,
  StreamManualWizardRoute,
  PsvStandardProfileRoute,
} from '../../src/pages/routeWrappers';
// ⚠️ **占位项目 id 的值**（原 `src/constants/env.ts` 的 `PLACEHOLDER_PROJECT_ID`）
// ⇒ ⇒ ⇒ TODO-167 把那个**零消费者**的导出**删掉**了 ⇒ ⇒ ⇒ 这里**本地**留一份
// ⇒ ⇒ ⇒ 用途 = 「断言 URL 里**不含**它」⇒ ⇒ ⇒ 值必须**逐字**一致。
const PLACEHOLDER_PROJECT_ID = '00000000-0000-0000-0000-000000000001';
import { api } from '../../src/api/client';
import { useProjectScopeStore } from '../../src/store/projectScope';

vi.mock('../../src/api/client', () => ({
  api: { get: vi.fn() },
  handleSessionOver: vi.fn(),
}));

/**
 * ⚠️ **向导页**改成**必填** `projectId` ⇒ ⇒ ⇒ 它自己不再兜底占位
 * ⇒ ⇒ ⇒ 「路由传了哪个 id」**只能**从 props 看 ⇒ ⇒ ⇒ 这里换成桩组件，
 * 把 props 记下来（页面本身另有测试文件覆盖）。
 */
const { wizardProps } = vi.hoisted(() => ({
  wizardProps: [] as { projectId?: string }[],
}));
vi.mock('../../src/pages/sim/StreamManualWizardPage', () => ({
  StreamManualWizardPage: (props: { projectId?: string }) => {
    wizardProps.push(props);
    return <div data-testid="wizard-page-stub" />;
  },
}));

const get = vi.mocked(api.get);

/** `api.get` 被调用过的所有 URL（第一个参数）。 */
function getUrls(): string[] {
  return get.mock.calls.map((c) => String(c[0]));
}

/** `useFetch` 用的全局 `fetch` 桩（记录调用过的 URL）。 */
let fetched: string[] = [];

function stubFetch(): void {
  fetched = [];
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string) => {
      fetched.push(url);
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => [],
      });
    }),
  );
}

/**
 * 「我能看的项目」清单（**授权** ∪ **工作区**）—— P10-H · T1 之后
 * 项目作用域来自 `GET /user-projects/me` ∪ `GET /workspaces`。
 */
let grants: unknown[] = [];
let workspaces: unknown[] = [];

beforeEach(() => {
  get.mockReset();
  wizardProps.length = 0;
  // ⚠️ **store 是模块级的**（P10-H · T1）⇒ ⇒ 用例之间必须清干净
  //    ⇒ 否则上一个用例加载出来的项目作用域会**漏进**下一个用例。
  useProjectScopeStore.getState().reset();
  grants = [
    {
      id: 'grant-1',
      user_id: '00000000-0000-0000-0000-0000000a11ce',
      project_id: 'proj-real',
      role_in_project: 'PROJECT_LEAD',
      granted_by: null,
      granted_at: null,
      revoked_at: null,
      revoked_by: null,
    },
  ];
  workspaces = [
    { workspace_id: 'ws-formal', workspace_type: 'FORMAL', project_id: 'proj-real' },
  ];
  get.mockImplementation((url: string) => {
    if (url === '/user-projects/me') return Promise.resolve({ data: grants } as never);
    if (url === '/workspaces') return Promise.resolve({ data: workspaces } as never);
    if (url === '/meta/ui-schema/bedd') {
      return Promise.resolve({ data: { schema_version: '1.0.0', resource: 'bedd', fields: [] } } as never);
    }
    if (url === '/projects/proj-real/pms') {
      return Promise.resolve({ data: { items: [], total: 0, limit: 100, offset: 0 } } as never);
    }
    if (url === '/projects/proj-real/bedd') {
      return Promise.resolve({ data: { project_id: 'proj-real', document: {}, updated_at: null } } as never);
    }
    // 物流列表页（`streamApi.list`）
    if (url === '/projects/proj-real/streams') {
      return Promise.resolve({ data: [] } as never);
    }
    // PSV 项目标准配置页（`psvApi.getStandardProfile`）
    if (url === '/projects/proj-real/psv/standard-profile') {
      return Promise.resolve({ data: null } as never);
    }
    // `GET /projects/{id}` ⇒ ⇒ 项目名
    const id = url.replace('/projects/', '');
    return Promise.resolve({
      data: {
        project_id: id,
        project_no: 'PRJ-1',
        project_name: '真项目',
        project_type: 'PETROCHEMICAL',
        product_category: 'OTHER',
        electricity_value_type: 'EQUIVALENT',
      },
    } as never);
  });
  stubFetch();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('PipeLineListRoute — 用**真** project id (P10-C · T2)', () => {
  it('解析出项目作用域 ⇒ 请求 `/api/v1/projects/{真 id}/pipe-line-list`', async () => {
    render(<PipeLineListRoute />);
    await waitFor(() => expect(fetched.length).toBeGreaterThan(0));
    expect(fetched).toContain('/api/v1/projects/proj-real/pipe-line-list');
  });

  it('⚠️ **绝不用占位 project id 发请求**', async () => {
    render(<PipeLineListRoute />);
    await waitFor(() => expect(fetched.length).toBeGreaterThan(0));
    for (const url of fetched) {
      expect(url).not.toContain(PLACEHOLDER_PROJECT_ID);
    }
  });

  it('没有项目作用域 ⇒ 显示说明，**且不发请求**', async () => {
    grants = [];
    workspaces = [];
    render(<PipeLineListRoute />);
    await waitFor(() =>
      expect(screen.getByTestId('pipe-line-list-scope-error')).toBeTruthy(),
    );
    expect(fetched).toEqual([]);
  });
});

describe('物流 / PSV 三个路由 — 用**真** project id（TODO-167）', () => {
  it('StreamListRoute ⇒ 按**真项目**取物流列表（不含占位 id）', async () => {
    render(
      <MemoryRouter>
        <StreamListRoute />
      </MemoryRouter>,
    );
    await waitFor(() => expect(get).toHaveBeenCalledWith('/projects/proj-real/streams', expect.anything()));
    for (const url of getUrls()) {
      expect(url).not.toContain(PLACEHOLDER_PROJECT_ID);
    }
  });

  it('PsvStandardProfileRoute ⇒ 按**真项目**取标准配置（不含占位 id）', async () => {
    render(<PsvStandardProfileRoute />);
    await waitFor(() =>
      expect(get).toHaveBeenCalledWith('/projects/proj-real/psv/standard-profile'),
    );
    for (const url of getUrls()) {
      expect(url).not.toContain(PLACEHOLDER_PROJECT_ID);
    }
  });

  it('StreamManualWizardRoute ⇒ 页面拿到的是**真项目 id**（不是占位）', async () => {
    render(<StreamManualWizardRoute />);
    await waitFor(() => expect(wizardProps.length).toBeGreaterThan(0));
    expect(wizardProps[wizardProps.length - 1].projectId).toBe('proj-real');
    expect(wizardProps[wizardProps.length - 1].projectId).not.toBe(PLACEHOLDER_PROJECT_ID);
  });

  it('没有项目作用域 ⇒ 显示说明，且**不取数**', async () => {
    grants = [];
    workspaces = [];
    render(
      <MemoryRouter>
        <StreamListRoute />
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByTestId('stream-list-scope-error')).toBeTruthy());
    expect(getUrls()).not.toContain('/projects/proj-real/streams');
  });

  it('没有项目作用域 ⇒ PSV 页显示说明，且**不取数**', async () => {
    grants = [];
    workspaces = [];
    render(<PsvStandardProfileRoute />);
    await waitFor(() =>
      expect(screen.getByTestId('psv-standard-profile-scope-error')).toBeTruthy(),
    );
    expect(getUrls()).not.toContain('/projects/proj-real/psv/standard-profile');
  });

  it('没有项目作用域 ⇒ 向导页**根本不渲染**', async () => {
    grants = [];
    workspaces = [];
    render(<StreamManualWizardRoute />);
    await waitFor(() =>
      expect(screen.getByTestId('stream-manual-wizard-scope-error')).toBeTruthy(),
    );
    expect(screen.queryByTestId('wizard-page-stub')).toBeNull();
  });
});

describe('PmsRoute / BeddRoute — 接**真端点**（P10-H · T2 · TODO-195）', () => {
  it('/pms ⇒ 按**当前项目**取数（不再是占位页）', async () => {
    render(<PmsRoute />);
    await waitFor(() => expect(get).toHaveBeenCalledWith('/projects/proj-real/pms'));
    expect(screen.getByTestId('pms-page')).toBeTruthy();
    // ⚠️ **不再有「数据源尚未接入」** ⇒ ⇒ 那是占位期的说法
    expect(screen.queryByTestId('pms-not-wired')).toBeNull();
  });

  it('/bedd ⇒ 取文档 + uiSchema（分组 Tab）', async () => {
    render(<BeddRoute />);
    await waitFor(() => expect(get).toHaveBeenCalledWith('/projects/proj-real/bedd'));
    expect(get).toHaveBeenCalledWith('/meta/ui-schema/bedd');
    expect(screen.getByTestId('bedd-page')).toBeTruthy();
    expect(screen.queryByTestId('bedd-not-wired')).toBeNull();
  });
});
