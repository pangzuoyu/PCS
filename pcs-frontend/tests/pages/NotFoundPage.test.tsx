/**
 * 未知路由 404 页（TODO-352）。
 *
 * 钉两件事：
 * 1. 页面本身是中文 404（antd `Result`），不是 React Router 默认开发者错误页；
 * 2. 路由层真的挂了 catch-all（已登录 ⇒ 布局内显示 404 页）。
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

vi.mock('../../src/api/client', () => ({
  api: {
    get: vi.fn(() => Promise.resolve({ data: [] })),
    post: vi.fn(() => Promise.resolve({ data: {} })),
    put: vi.fn(() => Promise.resolve({ data: {} })),
    patch: vi.fn(() => Promise.resolve({ data: {} })),
  },
  authApi: { mockLogin: vi.fn(), me: vi.fn() },
  handleSessionOver: vi.fn(),
}));

import NotFoundPage from '../../src/pages/NotFoundPage';
import { useAuth } from '../../src/store/auth';

describe('NotFoundPage（TODO-352）', () => {
  it('显示中文 404 + 返回首页按钮', () => {
    render(
      <MemoryRouter initialEntries={['/nope']}>
        <NotFoundPage />
      </MemoryRouter>,
    );
    expect(screen.getByTestId('not-found-page')).toBeTruthy();
    expect(screen.getByText('页面不存在或已被移除')).toBeTruthy();
    expect(screen.getByRole('button', { name: /返回首页/ })).toBeTruthy();
    expect(screen.queryByText(/Unexpected Application Error/)).toBeNull();
  });

  it('路由层：未知路径 ⇒ catch-all 渲染 404 页', async () => {
    useAuth.setState({
      accessToken: 'mock-jwt-token:alice',
      refreshToken: null,
      username: 'alice',
      role: 'DESIGNER',
      userId: null,
    });
    // ⚠️ 路由在模块加载时创建 ⇒ 必须在 import App 之前改地址
    window.history.pushState({}, '', '/no-such-route-xyz');
    const { default: App } = await import('../../src/App');
    render(<App />);

    expect(await screen.findByTestId('not-found-page')).toBeTruthy();
    expect(screen.queryByText(/Unexpected Application Error/)).toBeNull();
  });
});
