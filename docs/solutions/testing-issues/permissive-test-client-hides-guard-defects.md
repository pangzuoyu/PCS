---
module: pcs-backend 测试夹具（tests/conftest.py）
date: 2026-12-11
problem_type: testing_issue
component: testing_framework
severity: critical
symptoms:
  - "默认 `client` fixture 把 `check_user_project_access` **mock 成永远 True** ⇒ ⇒ ⇒ 「端点缺项目守卫」这类缺陷**一个都测不出来**（守卫断言写在它上面 = 恒绿）"
  - "改真跑守卫后**首跑 257 红** ⇒ ⇒ ⇒ 根因是 `projects.workspace_id` **NOT NULL** + `users` 父行缺失 ⇒ ⇒ ⇒ SQLite **不强制 FK**（`PRAGMA foreign_keys` = 0）⇒ ⇒ ⇒ 「本地绿 / PG 炸」的形状"
  - "守卫真跑后每请求**多出常数级**的授权层 SELECT ⇒ ⇒ ⇒ 「禁 N+1」的查询数断言**整体变红** ⇒ ⇒ ⇒ 若直接放宽预算 ⇒ ⇒ ⇒ **N+1 守卫自己被削弱了**"
root_cause: permissive_test_double_masks_the_authorization_control_under_test
resolution_type: test_fixture_fix
related_components:
  - pcs-backend/tests/conftest.py
  - pcs-backend/tests/api/v1/test_client_auto_grant.py
  - pcs-backend/tests/api/v1/test_strict_client_fixture.py
  - pcs-backend/tests/api/v1/test_deliverables_current_version.py
  - pcs-backend/tests/api/v1/test_deliverables_progress_aggregate.py
tags:
  - false-green
  - authorization
  - test-fixture
  - sqlite-vs-postgres
  - TODO-128
  - batch-s2m
---

# 「宽松的测试替身」把**被测的授权控制**藏起来了 ⇒ ⇒ ⇒ 默认 `client` 必须**真跑守卫**

> 批次：2026-12-11 · 批 S2m（T4 · 路线 D）
> 归属：**TODO-128**（收尾半）

---

## 一 · 现象（本仓最贵的假绿）

`tests/conftest.py` 的 `client` fixture 长期把
`UserProjectService.check_user_project_access` **mock 成永远 True**
⇒ ⇒ ⇒ 任何「越权 ⇒ 404」的断言在它上面都是**空断言**
⇒ ⇒ ⇒ 守卫**压根没跑** ⇒ ⇒ ⇒ 端点缺守卫 ⇒ 用例**照样绿**。

⚠️ 这不是「一条用例写得不好」⇒ ⇒ ⇒ 是**整条车道**的默认值
⇒ ⇒ ⇒ 几百个用例共享同一个假阳性来源。

---

## 二 · 修法（路线 D）—— 不是「把守卫 mock 回 False」，而是**让它真跑 + 无权时补授权**

```python
async def _guarded_check(session, *, user_id, project_id, required_role=None):
    ok = await real_check(session, user_id=user_id, project_id=project_id,
                          required_role=required_role)
    if ok or not auto_grant or required_role is not None:
        return ok
    return await _auto_grant_project_access(session, user_id=user_id,
                                            project_id=project_id)
```

三条**必须**：

1. **包装真身**，不是换成常量 ⇒ ⇒ ⇒ 守卫逻辑（不是它的返回值）真的被测了；
2. **`required_role` 不为 None 时不补** ⇒ ⇒ ⇒ 补出来的角色未必对得上
   ⇒ ⇒ ⇒ 那是**假授权** ⇒ ⇒ ⇒ 不如老实拒绝；
3. **已有 `UserProject` 行（含 revoked）一律不动** ⇒ ⇒ ⇒ 撤销语义保住
   ⇒ ⇒ ⇒ （不能用 `grant_project_access` —— 它会**复活 revoked 行** +
   **覆盖 role** + **每次 commit** ⇒ ⇒ ⇒ 在测试车道里连带提交别的 pending 状态）。

⇒ ⇒ ⇒ 配套 **`no_auto_grant` opt-out** ⇒ ⇒ ⇒ 守卫语义用例（断言「无权 ⇒ 404」）
**必须**请求它 ⇒ ⇒ ⇒ 否则自动补授权把 404 变成 200 ⇒ ⇒ ⇒ **假绿**。

---

## 三 · 「本地绿 / PG 炸」：`SQLite 不强制 FK`

首跑 **257 红** ⇒ ⇒ ⇒ 根因链：

- `user_projects.user_id` / `project_id` 都是 **NOT NULL FK**；
- `projects.workspace_id` 是 **NOT NULL**（ORM 里 `Mapped[uuid.UUID]`，**没有** `| None`）；
- `workspaces.project_id → projects.project_id` 又是 FK ⇒ ⇒ ⇒ **循环**
  ⇒ ⇒ ⇒ 插入顺序必须是：工作区（`project_id=NULL`）→ 项目（`workspace_id=工作区`）
  → 回填 `workspaces.project_id`；
- ⚠️ **SQLite 单测默认不强制 FK**（实测 `PRAGMA foreign_keys` = **0**）
  ⇒ ⇒ ⇒ 缺父行在本地**看不见** ⇒ ⇒ ⇒ PG 车道上**炸**。

⇒ ⇒ ⇒ **补父行是硬要求**：`users` 行用 `ensure_user_row`（生产同款）
⇒ ⇒ ⇒ `projects` 行**仅在 FK 真报错时**补（保持 SQLite 车道「未知项目 ⇒ 404」语义）。

---

## 四 · 「禁 N+1」的断言怎么在真守卫下活下来（**不要放宽预算**）

守卫真跑 ⇒ ⇒ ⇒ 每请求多出**常数级**的授权层 SELECT
（`users.status` 探针 · `user_projects` 真守卫查 · 补授权时取 `users` 行）
⇒ ⇒ ⇒ 「整请求 SELECT ≤ N」的断言整体变红。

⚠️ **错误修法**：把预算从 5 放宽到 8 ⇒ ⇒ ⇒ **N+1 守卫自己被削弱了**
⇒ ⇒ ⇒ 而且行数一多，预算照样会被 N+1 撑破 ⇒ ⇒ ⇒ 断言**失去意义**。

⇒ ⇒ ⇒ **正确修法 = 分两桶**：

| 桶 | 内容 | 预算 |
|---|---|---|
| **业务** | 端点自己的查询 | ≤ 3 / ≤ 5（**不变**） |
| **授权层** | 守卫 + 自动补授权 | ≤ 6（**每请求常数** ⇒ 不随行数增长） |

⇒ ⇒ ⇒ 两桶**分别**断言 ⇒ ⇒ ⇒ 「授权层 N+1」这个洞**也有人拦**
⇒ ⇒ ⇒ 而业务预算**一个数字都没放松**。

⚠️ 匹配要**精确**：`"SELECT users.status"`（整段）⇒ ⇒ ⇒ 用「列里含 `status`」判
⇒ ⇒ ⇒ 会把 ORM 的**整行**取 users 查询（列里有 `users.status AS users_status`）
**误判**成账号状态查询 ⇒ ⇒ ⇒ 计数翻倍 ⇒ ⇒ ⇒ 假红。

---

## 五 · 教训

1. **测试替身不得比被测对象更宽松** ⇒ ⇒ ⇒ 「永远 True」是最危险的一种
   ⇒ ⇒ ⇒ 一旦守卫真跑，**几百个**用例同时变红 ⇒ ⇒ ⇒ 那说明这些用例
   **从来没测过守卫**（不是「守卫有问题」）。
2. **替身真跑之后，破坏面要先量再改** ⇒ ⇒ ⇒ 257 → 2 ⇒ ⇒ ⇒ 远低于
   「>20 例 ⇒ 拆批」的阈值 ⇒ ⇒ ⇒ **不拆批**；先量破坏面能省掉一次计划返工。
3. **「授权层」与「业务层」的查询要分桶** ⇒ ⇒ ⇒ 否则为了变绿而放宽预算
   ⇒ ⇒ ⇒ 等于**把守卫自己关掉**。
4. **替身的语义要有规格测试** ⇒ ⇒ ⇒ `tests/api/v1/test_client_auto_grant.py`
   钉住 4 条：默认补授权 ⇒ 200 · opt-out ⇒ 404 · revoked 不复活 · 不伪造业务实体。
5. ⚠️ **补的行不 commit** ⇒ ⇒ ⇒ 请求结束就回滚 ⇒ ⇒ ⇒ **事后查库看不见**
   ⇒ ⇒ ⇒ 断言只能**当场**监听 SQL（`before_cursor_execute`）。
