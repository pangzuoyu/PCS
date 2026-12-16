/**
 * MSW mock —— **角色判定**（`TODO-325` · 裁决实施批 H · Task 3）。
 *
 * ## 为什么有这个文件
 *
 * dev 的 mock **只认「有没有 Bearer」**（`fixtures.ts::isAuthed`）
 * ⇒ ⇒ ⇒ 治理端点（后端 `SYSTEM_ADMIN` 专属）在 dev 里**对 DESIGNER 也返数据**
 * ⇒ ⇒ ⇒ 「**替身比被测物更宽容**」⇒ ⇒ ⇒ dev 与生产**表现不一致**
 * （生产是 403 错误页 · dev 是完整表格）。
 *
 * ⇒ ⇒ ⇒ 治本 = **让 mock 认角色**（不是给前端路由加守卫 ——
 * 仓内既有约定就是「**前端隐藏菜单 + 后端鉴权**」⇒ ⇒ ⇒ 改路由会破坏它）。
 *
 * ## 机制
 *
 * - mock 通道的 token **把用户名编进去**：`mock-jwt-token:<username>`
 *   （前缀 `mock-jwt-token` **不变** ⇒ ⇒ ⇒ 既有 `mockAuthToken` 用法不破）
 *   ⇒ ⇒ ⇒ 请求侧能认出 actor ⇒ ⇒ ⇒ 角色判定**无状态**（不依赖服务端会话）。
 * - 角色词表 = `ROLE_BY_USER`（`fixtures.ts`）⇒ 与 dev 登录页的角色表**同一份**。
 * - 判定口径**照后端 `require_roles`**：无 token ⇒ **401** `MISSING_BEARER`；
 *   角色不够 ⇒ **403** `ROLE_FORBIDDEN`（码取自后端生成的快照，**不手抄**）。
 *
 * ## 兼容
 *
 * ⚠️ **不带用户名的旧 token**（`Bearer mock-jwt-token`）⇒ 按 **alice**
 * （DESIGNER）解析 ⇒ ⇒ ⇒ 既有测试（用 `mockAuthToken`）**不破**
 * ⇒ ⇒ ⇒ 而「未知 token」也是**最小权限**（DESIGNER）⇒ ⇒ ⇒ 猜错 token 不会**提权**。
 */
import { HttpResponse } from 'msw';

import { CONFIG_ERROR_CODES } from '../constants/configStateMachine';
import { ROLE_BY_USER } from './fixtures';
import { MOCK_TOKEN } from './seed/meta';

/** mock token 的前缀（= `seed/meta.ts::MOCK_TOKEN`，**故意不变**）。 */
export const MOCK_TOKEN_PREFIX = MOCK_TOKEN;

/** 给某用户签发的 mock token（用户名编在 token 里 ⇒ 请求侧能认出 actor）。 */
export function mockTokenFor(username: string): string {
  return `${MOCK_TOKEN_PREFIX}:${username}`;
}

/**
 * 从请求里解析 mock 用户名。
 *
 * - 无 / 空 Bearer ⇒ `null`（⇒ 401）
 * - `mock-jwt-token:<username>` ⇒ `<username>`
 * - 其它 token（旧的 `mock-jwt-token` / 随便什么串）⇒ `alice`（**最小权限**）
 */
export function usernameFromRequest(req: Request): string | null {
  const auth = req.headers.get('Authorization');
  if (!auth || !auth.startsWith('Bearer ') || auth === 'Bearer ') return null;
  const token = auth.slice('Bearer '.length).trim();
  if (!token) return null;
  if (!token.startsWith(`${MOCK_TOKEN_PREFIX}:`)) return 'alice';
  return token.slice(MOCK_TOKEN_PREFIX.length + 1) || 'alice';
}

/** mock 通道里的 actor（= 角色判定的输入）。 */
export interface MockActor {
  username: string;
  role: string;
}

/** 解析 actor（无 token ⇒ `null`）。 */
export function resolveMockActor(req: Request): MockActor | null {
  const username = usernameFromRequest(req);
  if (!username) return null;
  return { username, role: ROLE_BY_USER[username] ?? 'DESIGNER' };
}

/**
 * PCS 错误信封（后端全局 handler 渲染成这个：`ErrorResponse`）。
 *
 * ⚠️ **字段不许省**（`code` / `message` / `detail` / `trace_id`）——
 * 后端恒渲染这 4 个 ⇒ ⇒ ⇒ mock 少字段 ⇒ 信封形状**分叉**。
 */
export function errorEnvelope(code: string, message: string) {
  return { code, message, detail: null, trace_id: '' };
}

/**
 * 角色守卫（照后端 `require_roles`）。
 *
 * @returns 合规 ⇒ `null`（继续处理）；不合规 ⇒ 该返回的**错误响应**。
 */
export function requireMockRole(req: Request, roles: readonly string[]): Response | null {
  const actor = resolveMockActor(req);
  if (!actor) {
    return HttpResponse.json(
      errorEnvelope(CONFIG_ERROR_CODES.unauthorized, 'Authorization: Bearer <token>'),
      { status: 401 },
    );
  }
  if (!roles.includes(actor.role)) {
    return HttpResponse.json(
      errorEnvelope(
        CONFIG_ERROR_CODES.forbidden,
        `需要角色 ${roles.join(' / ')}（当前 ${actor.role}）`,
      ),
      { status: 403 },
    );
  }
  return null;
}
