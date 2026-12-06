import { ReactNode, useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { authApi } from '../api/client';
import { isMockMode } from '../mocks/mode';
import { clearMockSession, readMockSession, useAuth } from '../store/auth';

/**
 * 登录闸：没有 token ⇒ 跳 `/login`。
 *
 * ## dev 的 mock 会话恢复（2026-12-06）
 *
 * token 只存内存 ⇒ ⇒ ⇒ **整页刷新**会把人弹回 `/login`
 * ⇒ ⇒ ⇒ dev 每刷新一次就要重新点一次登录
 * ⇒ ⇒ ⇒ e2e 更惨：`page.goto('/sim/streams')` 落地在 `/login`
 * （bug-2132 ⇒ 当年的处置是「e2e 改走 SPA 菜单点击」⇒ ⇒ ⇒ **绕开**了症状）。
 *
 * ⇒ ⇒ ⇒ 这里在**没有 token** 时先试一次**恢复**：
 * - **只在 mock 通道**（`isMockMode()`）⇒ ⇒ ⇒ 真后端通道（`VITE_ENABLE_MOCK=false`）
 *   **绝不**恢复 ⇒ ⇒ ⇒ 不会把 mock 用户塞进真后端；
 * - 标记里**只有用户名** ⇒ ⇒ ⇒ 恢复 = 重打一次 `POST /auth/mock-login`；
 * - 恢复失败 ⇒ ⇒ ⇒ 清标记 ⇒ ⇒ ⇒ 照旧跳 `/login`（不把用户困在白屏）。
 */
export default function RequireAuth({ children }: { children: ReactNode }) {
  const token = useAuth((s) => s.accessToken);
  const [failed, setFailed] = useState(false);

  // ⚠️ **同步读**（不是 state）⇒ ⇒ ⇒ 首帧就能判断「有没有可恢复的标记」
  //    ⇒ ⇒ ⇒ 否则首帧会先渲染 `<Navigate>` ⇒ ⇒ ⇒ 恢复还没发起就被弹走。
  const mockUser = token ? null : isMockMode() ? readMockSession() : null;

  useEffect(() => {
    if (!mockUser) return;
    let cancelled = false;
    void (async () => {
      try {
        const tokens = await authApi.mockLogin(mockUser);
        // ⚠️ **先** setSession（含 accessToken）**再**调 /auth/me ——
        //    否则 axios 请求拦截器读不到 token ⇒ ⇒ ⇒ /auth/me 401 ⇒ 死循环
        //    （与 `LoginPage` 同款顺序）。
        useAuth.getState().setSession({ ...tokens, user_id: '00000000-0000-0000-0000-000000000001' });
        const me = await authApi.me();
        if (cancelled) return;
        useAuth.getState().setSession({ ...tokens, user_id: me.user_id });
      } catch {
        if (cancelled) return;
        clearMockSession();
        setFailed(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [mockUser]);

  if (!token) {
    if (mockUser && !failed) {
      // ⇒ ⇒ 恢复中 ⇒ ⇒ 先占位（**不跳登录页** ⇒ ⇒ ⇒ 恢复完直接进业务页）
      return <div style={{ padding: 24 }}>正在恢复会话…</div>;
    }
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}
