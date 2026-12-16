/**
 * MSW mock —— **角色判定**（`TODO-325` · 裁决实施批 H · Task 3）。
 *
 * ## 为什么要有这个文件
 *
 * dev 的 mock 只认「有没有 Bearer」⇒ ⇒ ⇒ 治理 / ADMIN 端点（后端
 * `SYSTEM_ADMIN` 专属）在 dev 里**对 DESIGNER 也返数据**
 * ⇒ ⇒ ⇒ 「**替身比被测物更宽容**」⇒ ⇒ ⇒ dev 与生产**表现不一致**
 * （生产 403 错误页 · dev 完整治理表）。
 *
 * ⇒ ⇒ ⇒ 这里钉住三件事：
 * ① `mock-login` 签发的 token **带用户名** ⇒ `/auth/me` 返回**本人**
 *    （原先硬编码 alice ⇒ dev 里「dan 登录却显示 alice」）；
 * ② ADMIN 端点**角色不够 ⇒ 403 `ROLE_FORBIDDEN`**（照后端 `require_roles`）；
 * ③ 无 Bearer ⇒ **401 `MISSING_BEARER`**（域码与后端同形）。
 */
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { setupServer } from 'msw/node';

import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { signFlowHandlers } from '../../src/mocks/signFlow';

const server = setupServer(...handlers, ...devOnlyMockHandlers, ...signFlowHandlers);

/** 以某个 mock 用户发起请求（token 里带用户名 ⇒ 请求侧能认出 actor）。 */
function as(username: string, path: string, init: RequestInit = {}): Promise<Response> {
  return fetch(path, {
    ...init,
    headers: { Authorization: `Bearer mock-jwt-token:${username}`, ...(init.headers ?? {}) },
  });
}

describe('mock 认角色（TODO-325）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());

  it('mock-login 的 token **带用户名** ⇒ /auth/me 返回**本人**（不再硬编码 alice）', async () => {
    const login = await fetch('/api/v1/auth/mock-login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'dan' }),
    });
    const body = await login.json();
    expect(body.username).toBe('dan');
    expect(body.role).toBe('SYSTEM_ADMIN');
    expect(body.access_token).toBe('mock-jwt-token:dan');

    const me = await fetch('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${body.access_token}` },
    });
    const meBody = await me.json();
    expect(meBody.username).toBe('dan');
    expect(meBody.role).toBe('SYSTEM_ADMIN');
  });

  it('ADMIN 端点：DESIGNER ⇒ **403 ROLE_FORBIDDEN**；SYSTEM_ADMIN ⇒ 200', async () => {
    const denied = await as('alice', '/api/v1/admin/users');
    expect(denied.status).toBe(403);
    const deniedBody = await denied.json();
    expect(deniedBody.code).toBe('ROLE_FORBIDDEN');
    // ⇒ ⇒ ⇒ 信封仍是四件套（后端全局 handler 的形状）
    expect(Object.keys(deniedBody).sort()).toEqual(['code', 'detail', 'message', 'trace_id']);

    const allowed = await as('dan', '/api/v1/admin/users');
    expect(allowed.status).toBe(200);
  });

  it('无 Bearer ⇒ **401 MISSING_BEARER**（域码与后端同形，不是 HTTP_401）', async () => {
    const resp = await fetch('/api/v1/admin/users');
    expect(resp.status).toBe(401);
    expect((await resp.json()).code).toBe('MISSING_BEARER');
  });
});
