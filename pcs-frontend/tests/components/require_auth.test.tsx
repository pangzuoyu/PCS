/**
 * `RequireAuth` —— 登录闸 + dev 的 **mock 会话恢复**（2026-12-06）。
 *
 * ## 为什么要有这一组测试
 *
 * 症状「整页刷新 ⇒ 弹回 `/login`」**不报错、不红**（bug-2132 的 e2e 当年
 * 只是**绕开**了它）⇒ ⇒ ⇒ 只能靠测试钉住这条路径的**三个岔口**：
 *
 * 1. **有** mock 标记 ⇒ ⇒ ⇒ 应当**恢复**（打一次 `mock-login` + `/auth/me`）
 *    ⇒ ⇒ ⇒ 而不是弹回登录页；
 * 2. **没有**标记 ⇒ ⇒ ⇒ 照旧弹 `/login`（**不许**卡在白屏）；
 * 3. **恢复失败** ⇒ ⇒ ⇒ 清标记 ⇒ ⇒ ⇒ 弹 `/login`（**不许**无限重试）。
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

vi.mock('../../src/api/client', () => ({
  authApi: {
    mockLogin: vi.fn(),
    me: vi.fn(),
  },
}));

import RequireAuth from '../../src/components/RequireAuth';
import { saveMockSession, useAuth } from '../../src/store/auth';

const { authApi } = await import('../../src/api/client');

function renderGate() {
  return render(
    <MemoryRouter initialEntries={['/protected']}>
      <Routes>
        <Route
          path="/protected"
          element={
            <RequireAuth>
              <div data-testid="protected">受保护内容</div>
            </RequireAuth>
          }
        />
        <Route path="/login" element={<div data-testid="login">登录页</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('RequireAuth —— mock 会话恢复', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.sessionStorage.clear();
    useAuth.setState({
      accessToken: null,
      refreshToken: null,
      username: null,
      role: null,
      userId: null,
    });
    vi.mocked(authApi.mockLogin).mockResolvedValue({
      access_token: 'mock-jwt-token',
      refresh_token: 'mock-jwt-token.refresh',
      token_type: 'bearer',
      role: 'DESIGNER',
      username: 'alice',
    });
    vi.mocked(authApi.me).mockResolvedValue({
      user_id: '00000000-0000-0000-0000-0000000a11ce',
      username: 'alice',
      role: 'DESIGNER',
    } as never);
  });

  afterEach(() => {
    window.sessionStorage.clear();
  });

  it('有标记 ⇒ 恢复会话 ⇒ 渲染受保护内容（**不**弹登录页）', async () => {
    saveMockSession('alice');
    renderGate();

    await waitFor(() => expect(screen.getByTestId('protected')).toBeTruthy());
    expect(authApi.mockLogin).toHaveBeenCalledWith('alice');
    expect(useAuth.getState().accessToken).toBe('mock-jwt-token');
    expect(screen.queryByTestId('login')).toBeNull();
  });

  it('无标记 ⇒ 弹 `/login`（**不**调 mock-login）', async () => {
    renderGate();
    await waitFor(() => expect(screen.getByTestId('login')).toBeTruthy());
    expect(authApi.mockLogin).not.toHaveBeenCalled();
  });

  it('恢复失败 ⇒ 清标记 ⇒ 弹 `/login`（**不**卡白屏、**不**无限重试）', async () => {
    saveMockSession('alice');
    vi.mocked(authApi.mockLogin).mockRejectedValue(new Error('mock 通道没挂'));

    renderGate();

    await waitFor(() => expect(screen.getByTestId('login')).toBeTruthy());
    expect(window.sessionStorage.getItem('pcs.mockSession')).toBeNull();
    // ⇒ ⇒ 只试一次（**不**无限重试）
    expect(authApi.mockLogin).toHaveBeenCalledTimes(1);
  });
});
