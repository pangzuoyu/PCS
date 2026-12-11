---
module: pcs-backend 鉴权模型（`app/api/v1/config.py::current_actor` · `app/models/project.py::users.roles`）
date: 2026-12-11
problem_type: security_issue
component: acl
severity: high
symptoms:
  - "改了 `users.roles` 列 ⇒ ⇒ ⇒ **用户权限一点没变**（在手 access token 仍按旧角色通过）⇒ ⇒ ⇒ 「改了角色没生效」"
  - "列名 `roles` + 表名 `users` 强烈暗示「它是权限来源」⇒ ⇒ ⇒ 而它**不是**"
  - "`refresh` 沿用 refresh token 里的**旧** `role` claim ⇒ ⇒ ⇒ 管理员改了角色 ⇒ 用户 refresh 出来的**还是旧角色**"
root_cause: two_role_models_with_the_column_never_read_at_request_time
resolution_type: source_fix_and_doc
framework_version: n/a
related_components:
  - acl
  - auth
tags:
  - auth
  - rbac
  - jwt-claim
  - users-roles
  - TODO-092
  - batch-a1
---

# `users.roles` 这一列**不参与请求期鉴权** ⇒ ⇒ ⇒ 列名在骗人

## 现象

`users.roles`（`app/models/project.py` · JSONB 列表）看上去就是「用户的角色」
⇒ ⇒ ⇒ 于是「给某人改角色」的第一反应是 `UPDATE users SET roles = ...`
⇒ ⇒ ⇒ **改完权限没变**。

## 根因：**两套角色模型**，只在「签发令牌那一刻」交汇

| 模型 | 载体 | 谁读它 | 何时生效 |
|---|---|---|---|
| **请求期**（真正管权限）| JWT 的 `role` claim（**单值**）| `current_actor`（`app/api/v1/config.py`）→ `_Actor.role` → `require_roles` | **每请求** |
| **库里** | `users.roles`（**列表**）| 只有 `token_issuer` 在**登录 / 刷新**时读它并写进 claim；另有 `notification_recipients.py` 读它选收件人 | **下次签发** |

⇒ ⇒ ⇒ 列叫 `roles`（复数）而 claim 是**单值** ⇒ ⇒ ⇒ **名实不符**
⇒ ⇒ ⇒ 而**没有任何注释 / 文档**说明「这一列不参与鉴权」⇒ ⇒ ⇒
「改了没生效」的排查成本极高（看起来像缓存、像 bug、像事务没提交）。

⚠️ **在手 access token 永远按旧角色** —— access token **不带** `tv`（`tv` 只进 refresh）
⇒ ⇒ ⇒ 改列**不能立刻收权**（ADR-0046 §④）⇒ ⇒ ⇒
「改角色 ≠ 立刻改权限」是**设计**，不是 bug。

## 修法（批 A1 · TODO-092）

① `POST /auth/refresh` 改成**查库取角色**（`token_issuer.effective_auth_state`
   一次查询取 `token_version` + `roles`）⇒ ⇒ ⇒
   **改 `users.roles` ⇒ 下一次 refresh 出来的 access 才是新角色** ⇒ ⇒ ⇒
   列**终于有了真实效力**。
② 新端点 `PUT /api/v1/admin/users/{user_id}/roles` 写角色时
   **同事务** `roles=[role]` + `token_version += 1` + 审计 ⇒ ⇒ ⇒
   存量 refresh 全部 401 ⇒ ⇒ ⇒ 用户**必须 refresh**。
③ ⚠️ **两条 fail-safe**（少一条就断 mock 路径）：
   **无 `users` 行** ⇒ 沿用旧 claim（mock 登录按定义不落库 · ADR-0046 §③b）；
   `roles` 为空 ⇒ 沿用旧 claim（别把用户锁在外面）。
④ 文档写进 `docs/manual/admin-guide.md` §2.4.1（**三条必须知道的**）：
   会被下次 LDAP 登录覆盖 / 改角色 ≠ 立刻改权限 / 词表 = `ALLOWED_ROLES`。

⚠️ **词表要挑对**：`ALLOWED_ROLES`（7 值，**全局**）与 `ApprovalRole`
（含 `DATA_ADMIN`，**审批链**）是**两套词表** ⇒ ⇒ ⇒ 收下 `DATA_ADMIN`
会让该用户下次 refresh 拿 **403 `INVALID_ROLE`** ⇒ ⇒ ⇒ 端点按 `ALLOWED_ROLES` 校验。

## 关联

- `docs/solutions/security-issues/role-vocabulary-must-have-one-source.md`
  ⇒ 同族：**角色词表必须只有一个真相源**（本批的 `ALLOWED_ROLES` vs `ApprovalRole` 仍未收敛）
- `docs/manual/admin-guide.md` §2.4.1 ⇒ 面向管理员的说明
