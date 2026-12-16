/**
 * `RequireRole` —— 治理页的角色闸（裁决实施批 I · T4）。
 *
 * ## 钉住的规则
 *
 * 1. 角色**不够** ⇒ ⇒ ⇒ 出 403 页（文案**逐字**照后端 / mock 的 403 message）
 *    ⇒ ⇒ ⇒ 且**不渲染**子页面（⇒ ⇒ ⇒ 不发任何请求）；
 * 2. 角色**够** ⇒ ⇒ ⇒ 正常渲染子页面；
 * 3. 路由层：`/admin/users` 这类治理路由**已接上**守卫 ⇒ ⇒ ⇒
 *    直接敲 URL 也拿不到治理数据。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

vi.mock('../../src/api/client', () => ({
  // ⚠️ `get` 必须返回 **Promise** —— `MainLayout` 会 `healthApi.get()` 并 `.then`
  //    （返回 undefined ⇒ `undefined.then` 抛 ⇒ 落进 ErrorBoundary）。
  api: {
    get: vi.fn(() => Promise.resolve({ data: [] })),
    post: vi.fn(() => Promise.resolve({ data: {} })),
    put: vi.fn(() => Promise.resolve({ data: {} })),
    patch: vi.fn(() => Promise.resolve({ data: {} })),
  },
  authApi: { mockLogin: vi.fn(), me: vi.fn() },
  handleSessionOver: vi.fn(),
}));

import RequireRole from '../../src/components/RequireRole';
import { useAuth } from '../../src/store/auth';

const ADMIN_ONLY = ['SYSTEM_ADMIN'] as const;

function renderGate(role: string | null) {
  useAuth.setState({ role });
  return render(
    <MemoryRouter initialEntries={['/protected']}>
      <Routes>
        <Route
          path="/protected"
          element={
            <RequireRole roles={ADMIN_ONLY}>
              <div data-testid="children">治理页内容</div>
            </RequireRole>
          }
        />
      </Routes>
    </MemoryRouter>,
  );
}

describe('RequireRole —— 治理页角色闸', () => {
  beforeEach(() => {
    useAuth.setState({
      accessToken: 'mock-jwt-token:dan',
      refreshToken: null,
      username: 'dan',
      role: null,
      userId: null,
    });
  });

  it('角色不够（DESIGNER）⇒ 403 文案 + **不**渲染子页面', async () => {
    renderGate('DESIGNER');
    await waitFor(() =>
      expect(screen.getByText(/需要角色 SYSTEM_ADMIN/)).toBeTruthy(),
    );
    // ⇒ ⇒ ⇒ 文案**逐字**照后端 / mock 的 403 message
    expect(screen.getByText('需要角色 SYSTEM_ADMIN（当前 DESIGNER）')).toBeTruthy();
    expect(screen.queryByTestId('children')).toBeNull();
  });

  it('角色够（SYSTEM_ADMIN）⇒ 渲染子页面', async () => {
    renderGate('SYSTEM_ADMIN');
    await waitFor(() => expect(screen.getByTestId('children')).toBeTruthy());
    expect(screen.queryByText(/需要角色 SYSTEM_ADMIN/)).toBeNull();
  });

  it('没有角色（会话里 role 为空）⇒ 403（不许放行）', async () => {
    renderGate(null);
    await waitFor(() =>
      expect(screen.getByText(/需要角色 SYSTEM_ADMIN/)).toBeTruthy(),
    );
    expect(screen.queryByTestId('children')).toBeNull();
  });

  it('路由层：alice 直接敲 `/admin/users` ⇒ 403 且**不发**治理请求', async () => {
    const { api } = await import('../../src/api/client');
    useAuth.setState({
      accessToken: 'mock-jwt-token:alice',
      refreshToken: null,
      username: 'alice',
      role: 'DESIGNER',
      userId: null,
    });
    // ⚠️ 路由在**模块加载时**创建 ⇒ ⇒ ⇒ 必须在 import 之前改地址
    window.history.pushState({}, '', '/admin/users');
    const { default: App } = await import('../../src/App');
    render(<App />);

    await waitFor(() =>
      expect(screen.getByText(/需要角色 SYSTEM_ADMIN/)).toBeTruthy(),
    );
    // ⇒ ⇒ ⇒ 子页面**没挂载** ⇒ ⇒ ⇒ 一个请求都不该发
    const urls = vi.mocked(api.get).mock.calls.map((c) => String(c[0]));
    expect(urls.some((u) => u.includes('/admin/users'))).toBe(false);
  });
});
