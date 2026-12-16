import { create } from 'zustand';

/** Zustand auth store 形状（双 token + 用户身份 + setSession 写入 + clear 清理）。

P7-7+ actor 上下文一致性: userId 不再前端派生 (deterministicUuid 自实现
vs backend uuid5 分叉), 而是由 login → /auth/me 拿到权威 user_id.
前后端 user_id 必须 100% 一致, 否则 BLOCKER-3 endpoint guard 校验失败.
 */
export interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  username: string | null;
  role: string | null;
  userId: string | null;
  setSession: (s: {
    access_token: string;
    refresh_token: string;
    username: string;
    role: string;
    user_id: string;
  }) => void;
  clearSession: () => void;
}

/**
 * token 仅存内存（zustand store 不持久化）。
 * 刷新即丢失 → 重新登录；防 XSS / 第三方脚本读取 localStorage。
 *
 * ⚠️ **唯一的例外：dev 的 mock 会话**（见下方 `saveMockSession`）——
 * 存的是**用户名**，**不是** token ⇒ ⇒ ⇒ 泄露不出任何凭据。
 */
export const useAuth = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  username: null,
  role: null,
  userId: null,
  setSession: (s) =>
    set({
      accessToken: s.access_token,
      refreshToken: s.refresh_token,
      username: s.username,
      role: s.role,
      userId: s.user_id,
    }),
  clearSession: () => {
    // ⚠️ **必须连 mock 标记一起清**（登出 / 401 会话结束都走这里）——
    //    否则标记还在 ⇒ ⇒ ⇒ 刷新后 `RequireAuth` 又把会话**恢复回来**
    //    ⇒ ⇒ ⇒ 用户明明登出了，刷新又变成登录态 ⇒ ⇒ ⇒ **登出形同虚设**。
    clearMockSession();
    set({
      accessToken: null,
      refreshToken: null,
      username: null,
      role: null,
      userId: null,
    });
  },
}));

/**
 * dev-only 的 mock 会话标记（**只存用户名**）。
 *
 * ## 为什么需要它
 *
 * token 只存内存 ⇒ ⇒ ⇒ **整页刷新**（F5 / `page.goto`）会清空会话
 * ⇒ ⇒ ⇒ `RequireAuth` 把人弹回 `/login` ⇒ ⇒ ⇒ dev 每刷新一次就要重新点一次登录
 * ⇒ ⇒ ⇒ e2e 更惨：`page.goto('/sim/streams')` 落地在 `/login`
 * （bug-2132 ⇒ 当年的处置是「e2e 改走 SPA 菜单点击」⇒ ⇒ ⇒ **绕开**了症状，
 * 没治它）。
 *
 * ## 为什么这**不违反**「token 只存内存」
 *
 * - 存的是**用户名**（`alice`）⇒ ⇒ ⇒ **不是凭据** ⇒ ⇒ ⇒ XSS 读不到任何可用的东西；
 * - 存的是 **mock** 会话 ⇒ ⇒ ⇒ mock 的 token **不是凭据**（`mock-jwt-token:<用户名>`
 *   · 前缀写死 · 只编码用户名 ⇒ ⇒ ⇒ `TODO-325` 靠它认 actor ⇒ ⇒ ⇒ 泄露了也没用）；
 * - **生产路径完全不受影响** ⇒ ⇒ ⇒ 真实登录（LDAP）**不写**这个标记
 *   ⇒ ⇒ ⇒ 真 token 仍然只存内存。
 *
 * ## 为什么用 `sessionStorage` 而不是 `localStorage`
 *
 * `sessionStorage` **关标签即失效** ⇒ ⇒ ⇒ 生命周期与「内存态」最接近
 * ⇒ ⇒ ⇒ 只解决「刷新」⇒ ⇒ ⇒ 不把会话延长到「关浏览器」。
 */
export const MOCK_SESSION_KEY = 'pcs.mockSession';

/** 隐私模式 / 禁用存储时 `sessionStorage` 会抛 ⇒ ⇒ ⇒ 一律 try/catch 兜底。 */
function safeSessionStorage(): Storage | null {
  try {
    if (typeof window === 'undefined') return null;
    return window.sessionStorage;
  } catch {
    return null;
  }
}

/** 记下 mock 会话的用户名（**只写用户名**）。 */
export function saveMockSession(username: string): void {
  const storage = safeSessionStorage();
  if (!storage) return;
  try {
    storage.setItem(MOCK_SESSION_KEY, username);
  } catch {
    /* 存储不可用 ⇒ 只是刷新要重新登录 ⇒ 不致命 */
  }
}

/** 读回 mock 会话的用户名（没有 ⇒ `null`）。 */
export function readMockSession(): string | null {
  const storage = safeSessionStorage();
  if (!storage) return null;
  try {
    return storage.getItem(MOCK_SESSION_KEY);
  } catch {
    return null;
  }
}

/** 清掉 mock 会话标记（登出 / 会话结束 ⇒ 必须清，否则会被自动恢复）。 */
export function clearMockSession(): void {
  const storage = safeSessionStorage();
  if (!storage) return;
  try {
    storage.removeItem(MOCK_SESSION_KEY);
  } catch {
    /* 同上 */
  }
}
