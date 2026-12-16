/**
 * MSW mock —— **认证**（dev-only）。
 *
 * `mock-login` / `auth/me` 两个端点（dev 环境专用，不在 OpenAPI 契约里）。
 */
import { http, HttpResponse } from "msw";

import { MOCK_USER_IDS } from "../seed/ids";
import { MOCK_TOKEN } from "../seed/meta";
import { mockTokenFor, resolveMockActor } from "../auth";
import { ROLE_BY_USER, type MeResponse } from "../fixtures";

export const authHandlers = [
  // === 认证 ===
  // P7-7+ actor 上下文一致性: mock-login 返回 user_id (与 backend /auth/me
  // 派生一致), 让 LoginPage setSession 拿到权威 actor id.
  //
  // ⚠️ **token 里带用户名**（`TODO-325`）：`mock-jwt-token:<username>`
  // ⇒ ⇒ ⇒ 请求侧能认出 actor ⇒ ⇒ ⇒ mock 的角色判定有据可依
  // ⇒ ⇒ ⇒ 「dev 的 mock 比后端更宽容」这个病才治得掉。
  http.post("/api/v1/auth/mock-login", async ({ request }) => {
    const body = (await request.json()) as { username?: string };
    const username = body.username ?? "alice";
    const role = ROLE_BY_USER[username] ?? "DESIGNER";
    const user_id = MOCK_USER_IDS[username] ?? '00000000-0000-0000-0000-000000000001';
    return HttpResponse.json({
      access_token: mockTokenFor(username),
      refresh_token: `${MOCK_TOKEN}.refresh`,
      token_type: "bearer",
      role,
      username,
      user_id,
    });
  }),
  http.get("/api/v1/auth/me", ({ request }) => {
    // ⚠️ **不再硬编码 alice**（`TODO-325`）：真后端 `/auth/me` 返回**请求者本人**
    // ⇒ ⇒ ⇒ mock 硬编码 alice ⇒ dev 里「dan 登录却显示 alice」
    // ⇒ ⇒ ⇒ ⇒ 角色判定与页面显示**对不上号**。
    const actor = resolveMockActor(request);
    if (!actor) {
      return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    }
    const username = actor.username;
    const user_id = MOCK_USER_IDS[username] ?? '00000000-0000-0000-0000-000000000001';
    const body: MeResponse = { username, role: actor.role, user_id };
    return HttpResponse.json(body);
  }),
];
