---
module: pcs-backend 测试基础设施（`tests/conftest.py` 的 `client` / `strict_client` fixture）
date: 2026-12-08
problem_type: testing_issue
component: testing_framework
severity: medium
symptoms:
  - "一个**新加**的端点（`POST /api/v1/cool-tower/merkel`）带着**完整**的守卫代码 + 5 条看起来很全的用例 ⇒ ⇒ ⇒ 但守卫**从未被测到** ⇒ ⇒ ⇒ 删掉守卫调用，**5 条用例照样全绿**"
  - "守卫断言**看起来**是对的（断言了 200、断言了 `atmosphere_pa`）⇒ ⇒ ⇒ 审阅者看不出它其实是 **no-op**"
  - "缺的不是「断言」而是「**断言用的 client**」⇒ ⇒ ⇒ 补断言也没用 ⇒ ⇒ ⇒ 必须换 fixture"
root_cause: guard_assertion_written_against_the_permissive_client_fixture
resolution_type: test_and_source_fix
framework_version: pytest 9.1.1 / FastAPI / SQLAlchemy 2.0
related_components:
  - testing_framework
  - authorization
  - security
tags:
  - false-green
  - authorization
  - strict_client
  - mutation-test
  - fixture-choice
---

# 新端点**必须**一出生就用 `strict_client` —— 否则它的守卫**从未被测到**

> **一句话**：`client` fixture 把项目守卫 mock 成永远 True ⇒ ⇒ ⇒
> 写在它上面的「越权被拒」断言**恒绿** ⇒ ⇒ ⇒
> **新端点带着守卫代码出生，却带着恒绿的守卫断言出生**。

## 背景

批 N 新增 `POST /api/v1/cool-tower/merkel`（给 `calc_merkel_kav_l` 一个生产调用方）。
端点**代码里守卫是有的**：

```python
# app/api/v1/cool_tower.py::calculate_merkel
require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
await check_project_access_or_404(
    db, user_id=user.user_id, project_id=req.project_id, actor_roles=user.roles,
)
```

⚠️ 但同批的测试文件 `tests/api/v1/test_cool_tower_merkel_api.py` **5 条用例全部**
用**默认 `client`** ⇒ ⇒ ⇒ 而 `tests/conftest.py` 的 `client` fixture 把
`UserProjectService.check_user_project_access` **mock 成永远 True**
⇒ ⇒ ⇒ **守卫断言是 no-op**。

## 实测证据（批 P · 2026-12-08）

| 实验 | 结果 |
|---|---|
| 把守卫改成「**永远拒绝**」⇒ 旧测试文件 | **5/5 全绿**（⇒ 断言根本不问守卫）|
| 把守卫调用**整段删掉**⇒ 旧测试文件 | **5/5 全绿**（⇒ 断言是 no-op 的直接证据）|
| 换成 `strict_client` + 补「无权 ⇒ 404」+「有权 ⇒ 200」⇒ 再做同样两个变异 | 守卫「永远拒绝」⇒ **正向对照红** · 删守卫 ⇒ **404 用例红** ⇒ ⇒ ⇒ **有牙** |

⚠️ **「永远拒绝」那条尤其重要**：只测「无权 ⇒ 404」的套件，
**一个永远拒绝的守卫也能过** ⇒ ⇒ ⇒ 必须配**正向对照**（有权 ⇒ 200）。

## 处置

### ① 端点用例换 `strict_client` + `grant_project`

```python
async def test_merkel_unauthorized_project_is_404(
    strict_client, db, make_project, actor_user_id, actor_headers
):
    project = await make_project(pressure_kpa=90.0)
    r = await strict_client.post("/api/v1/cool-tower/merkel",
        json={**_BASE_BODY, "project_id": str(project.project_id)},
        headers=actor_headers)
    assert r.status_code == 404
    assert r.json()["code"] == "HTTP_404"
    assert r.json()["message"] == f"Project not found: {project.project_id}"
```

⚠️ **种子数据（工作区 / 项目）用 ORM 直造** ⇒ ⇒ ⇒ **不经 `client`**
（`client` 的 monkeypatch 是**函数级** ⇒ ⇒ ⇒ 混用两套 client 会留
**静默假绿**窗口 ⇒ ⇒ ⇒ `strict_client` 每次请求前都还原真守卫）。

⚠️ **token 要带 `user_id` claim** ⇒ ⇒ ⇒ 否则 `current_actor` 按
`uuid5(NAMESPACE_DNS, sub)` 派生 ⇒ ⇒ ⇒ 授权行的 user_id 与 token 对不上。

### ② 端点进棘轮台账

`tests/conftest.py::AUDITED_PROJECT_SCOPED_ENDPOINTS` 加一条
`"/api/v1/cool-tower/merkel"` ⇒ ⇒ ⇒ `tests/test_strict_client_ratchet.py`
**逐条**查「清单里的每条路径都有一个 `strict_client` 测试提到它」
⇒ ⇒ ⇒ **删掉那条断言 ⇒ 立刻红**。

### ③ 下限取**当前实际数**

`STRICT_CLIENT_TEST_MIN` = 214 → **219**（本批 +5）
⇒ ⇒ ⇒ 「一条条删断言」这种退化**看得见**。

## 复盘（写新端点时照着查）

| 问 | 怎么查 |
|---|---|
| 这条用例问的是**守卫**吗？| 断言里有没有「**无权 ⇒ 404**」|
| 它用的**哪个 client**？| `client` = **假绿** · `strict_client` = 真守卫|
| 有**正向对照**吗？| 没有 ⇒ ⇒ ⇒ 一个「永远拒绝」的守卫也能过|
| 端点进棘轮台账了吗？| `AUDITED_PROJECT_SCOPED_ENDPOINTS` ⇒ ⇒ ⇒ 漏了 ⇒ ⇒ ⇒ 删断言没人发现|
| 断言**对缺陷敏感**吗？| **变异自证**：删守卫 / 改成永远拒绝 ⇒ ⇒ ⇒ 看它红|

## ⚠️ 本条**不是** TODO-128 的终结

台账 **TODO-128**（全测试迁移 `strict_client`）**仍开着** ——
批 P 只销掉**一个实例**（merkel 端点）⇒ ⇒ ⇒ 其余端点**仍未审**。
