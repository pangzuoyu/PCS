---
module: pcs-frontend 登录闸（src/components/RequireAuth.tsx · src/store/auth.ts）
date: 2026-12-06
problem_type: frontend_issue
component: frontend / auth
severity: medium
symptoms:
  - "整页刷新（F5 / `page.goto`）后 `/sim/streams`、`/deliverables/progress` **弹回 `/login`**"
  - "**不报错、不红** ⇒ ⇒ ⇒ 单测与既有 e2e 全绿 ⇒ ⇒ ⇒ 缺陷长期隐形"
  - "e2e 只能用「点 SPA 菜单」绕开（bug-2132 当年的处置）⇒ ⇒ ⇒ **症状被绕开、没被治**"
root_cause: session_token_kept_in_memory_only_by_design
resolution_type: test_and_source_fix
framework_version: React 18 / zustand / MSW / Vitest / Playwright
related_components:
  - frontend
  - auth
  - testing
tags:
  - false-green
  - session
  - memory-only
  - mock-mode
  - dev-only
---

# token 只存内存 ⇒ 整页刷新必然掉登录 ⇒ 「恢复」要靠**不是凭据**的东西

## 1. 现象

登录后进 `/sim/streams` ⇒ 页面正常 ⇒ **F5** ⇒ 落地在 `/login`。
⇒ dev 每刷新一次就要重新点一次登录；e2e 的 `page.goto('/sim/streams')` 落地在
`/login`（bug-2132）。

⇒ **这条路径不抛异常、不红** ⇒ ⇒ ⇒ 既有测试**天然绕开**它。

## 2. 根因：这是**刻意为之**的设计

`src/store/auth.ts` 的会话只存 zustand 内存（**不持久化**）⇒ ⇒ ⇒
理由是防 XSS / 第三方脚本读 `localStorage`。⇒ ⇒ ⇒ **整页刷新 = 新进程 =
会话清空** ⇒ ⇒ ⇒ `RequireAuth` 读到无 token ⇒ ⇒ ⇒ `<Navigate to="/login" />`。

⚠️ **不能改成把 token 存 `localStorage`** ⇒ ⇒ ⇒ 那会把「防 XSS」这条
刻意设计直接拆掉。

## 3. 关键判断：**掉登录**本身不是缺陷，**「掉登录后不能自己回来」**才是

dev 的真实需求是「刷新一下别让我重新选账号」⇒ ⇒ ⇒ 而 mock 通道的
凭据本来就是**写死的常量**（`src/mocks/seed/meta.ts::MOCK_TOKEN = "mock-jwt-token"`）
⇒ ⇒ ⇒ **存一个真 token 毫无价值、却要付 XSS 的代价**。

⇒ ⇒ ⇒ 于是另存一个**不是凭据**的标记：**用户名**。

| 存什么 | 刷新后能恢复吗 | XSS 代价 |
|---|---|---|
| token（`localStorage`） | ✅ | ❌ 付了 |
| **用户名**（`sessionStorage`） | ✅（重打一次 mock-login） | ✅ 零（不是凭据） |
| 什么都不存 | ❌ | ✅ 零 |

## 4. 做法（`src/store/auth.ts` · `src/components/RequireAuth.tsx`）

- `saveMockSession(username)` / `readMockSession()` / `clearMockSession()`
  ⇒ 存 `sessionStorage`（**关标签即失效** ⇒ 生命周期最贴近「内存态」
  ⇒ ⇒ ⇒ 只解决「刷新」，不把会话延长到「关浏览器」）；
- `RequireAuth` 无 token 时**同步**读标记 ⇒ ⇒ ⇒ 首帧就能判断
  ⇒ ⇒ ⇒ 否则首帧先渲染 `<Navigate>` ⇒ ⇒ ⇒ 恢复还没发起就被弹走；
- 恢复 = 重打一次 `POST /auth/mock-login` + `GET /auth/me`
  ⇒ ⇒ ⇒ 恢复后 `user_id` 取**权威值**（与 `LoginPage` 同款顺序：
  **先 `setSession`（含 token）再调 `/auth/me`** ⇒ 否则 axios 拦截器读不到
  token ⇒ 401 ⇒ 死循环）。

### 四条必须钉住的不变式

1. **真后端通道绝不恢复** ⇒ ⇒ ⇒ `isMockMode()`（`src/mocks/mode.ts`）
   为假 ⇒ ⇒ ⇒ 一律跳 `/login` ⇒ ⇒ ⇒ 不把 mock 用户塞进真后端。
   ⚠️ 判据要**共用同一个函数** ⇒ ⇒ ⇒ 别在 `main.tsx` 与 `RequireAuth.tsx`
   各写一遍（本批抽 `src/mocks/mode.ts` 就是为这个）。
2. **`clearSession()` 必须连标记一起清** ⇒ ⇒ ⇒ 登出 / 401 会话结束都走它
   ⇒ ⇒ ⇒ 否则「登出后刷新又变登录态」⇒ ⇒ ⇒ **登出形同虚设**。
3. **恢复失败 ⇒ 清标记 ⇒ 弹 `/login`** ⇒ ⇒ ⇒ 不许无限重试、不许困在白屏。
4. **标记里绝不能出现 token** ⇒ ⇒ ⇒ 测试直接断言 `not.toContain('token')`。

## 5. 形状（可复用）

> **「会话只存内存」与「刷新后能自动回来」不矛盾** ⇒ ⇒ ⇒ 关键是
> **分开存「凭据」与「身份线索」** ⇒ ⇒ ⇒ 恢复时**重新换**凭据
> （而不是**保存**凭据）。

⇒ ⇒ ⇒ 这条形状不止适用于 mock：任何「内存态会话 + 想免重登」的需求都适用
⇒ ⇒ ⇒ 但**必须**有一条通道能**重新换**凭据（mock-login / 刷新 token /
重新登录）⇒ ⇒ ⇒ 否则恢复无从谈起。

## 6. 测试（`tests/store/mock_session.test.ts` · `tests/components/require_auth.test.tsx`）

8 例，钉住三个岔口：

1. **有**标记 ⇒ ⇒ ⇒ 恢复（`mockLogin` 被调 + 受保护内容渲染 + **不**弹登录页）；
2. **没有**标记 ⇒ ⇒ ⇒ 弹 `/login`（**不**调 `mock-login`、**不**卡白屏）；
3. **恢复失败** ⇒ ⇒ ⇒ 清标记 + 弹 `/login` + `mockLogin` **恰好调 1 次**
   （⇒ 钉住「不许无限重试」）。

⚠️ 组件测试要 `vi.mock('../../src/api/client')` ⇒ ⇒ ⇒ **spy 的是
`authApi` 的方法** ⇒ ⇒ ⇒ 别去 spy axios 实例（那是另一条通道）。

⚠️ `authApi.mockLogin` 的返回值类型是 `TokenResponse` ⇒ ⇒ ⇒
mock 时**必须给全 `role` / `username`** ⇒ ⇒ ⇒ 否则 `tsc --noEmit` 红
（本次实测踩到 ⇒ ⇒ ⇒ `vitest` 绿但 typecheck 红 ⇒ ⇒ ⇒ **两个门禁都得跑**）。
