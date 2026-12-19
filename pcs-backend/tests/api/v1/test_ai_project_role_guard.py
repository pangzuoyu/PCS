"""AI 端点的**项目角色闸**（批 2 Task 11 · `TODO-150`）。

## 为什么要有这个文件

裁决 P4：AI 端点**不是**「登录就能调」⇒ ⇒ ⇒ 它要的是**项目内角色**
⇒ ⇒ ⇒ 放行角色 = `DESIGNER` / `PROJECT_LEAD`，其余 4 个（`CHECKER` /
`APPROVER` / `REVIEWER` / `VIEWER`）⇒ ⇒ ⇒ **403**。

⚠️ **项目内角色 ≠ 全局角色**：`user_projects.role_in_project` 的词表是
**平行职责不是等级** ⇒ ⇒ ⇒ 本闸判的是**授权行上的那一列** ⇒ ⇒ ⇒
JWT 的全局 `role` claim 只用于 `SYSTEM_ADMIN` bypass。

## 三条不变量（每条一个用例钉住）

| 用例 | 钉住什么 |
|---|---|
| `..._allow_designer` / `..._allow_project_lead` | 放行角色 ⇒ **仍是 501** ⇒ **不是** 403 |
| `..._forbid_checker_approver_reviewer_viewer` | 其余 4 角色 ⇒ **403** `AI_PROJECT_ROLE_FORBIDDEN` |
| `..._without_project_context_is_403` | **没有项目上下文** ⇒ 403（无项目 ⇒ 无项目角色）|
| `..._cross_project_user_is_404` | 跨项目 ⇒ **404**（与「不存在」逐字同形）|
| `..._invalid_project_id_is_422` | `projectId` **不是 UUID** ⇒ **422**（不是 403）|
| `..._role_set_is_in_meta_error_codes` | 角色集合**进 `/meta/error-codes`** ⇒ 前端可查 |

## ⚠️ **为什么每个用例只发一个请求**

403 会走 `record_rbac_denial`（**同 IP 5 次 / 60 秒 ⇒ 429** `RBAC_RATE_LIMITED`）
⇒ ⇒ ⇒ 同一个用例里连发 6 个被拒请求 ⇒ ⇒ ⇒ **第 6 个变 429** ⇒ ⇒ ⇒
断言看起来像「角色闸坏了」⇒ ⇒ ⇒ 故：端点**参数化**（一个用例一个请求），
且 `tests/conftest.py` 的 autouse `_clear_rbac_rate_limits` 每个用例前后清窗口。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio

#: 五个 AI 端点 + 各自的**最小**请求体（= SPEC §3.1.2 / §4.1.1 / §4.1.2）。
AI_ENDPOINTS: tuple[tuple[str, dict], ...] = (
    ("/api/v1/ai/intent", {"text": "帮我把泵P-101的流量设为50 m3/h"}),
    ("/api/v1/ai/knowledge/search", {"query": "API 520 火灾工况润湿面积修正系数"}),
    ("/api/v1/ai/equipment/recommend", {"equipment_tag": "P-101"}),
    ("/api/v1/ai/explain", {"text": "把泵的流量改成 50"}),
    ("/api/v1/ai/document/extract", {"document_ref": "STD-API520-2014"}),
)

#: 放行角色（裁决 P4）。
ALLOWED_ROLES: tuple[str, ...] = ("DESIGNER", "PROJECT_LEAD")

#: 被拒角色（其余 4 个项目内角色）。
FORBIDDEN_ROLES: tuple[str, ...] = ("CHECKER", "APPROVER", "REVIEWER", "VIEWER")

#: 演���的 actor 用户名 ⇒ ⇒ ⇒ `grant_actor_project` 派生同一个 `user_id`
#: （`derive_user_id` = `uuid5(NAMESPACE_DNS, username)`）⇒ ⇒ ⇒ 与
#: `current_actor` 从 JWT `sub` 派生的值**逐字一致** ⇒ ⇒ ⇒ 守卫认。
ACTOR = "test-ai-actor"


@pytest.fixture
def actor_headers() -> dict[str, str]:
    """actor 的 JWT（全局角色只用于 `SYSTEM_ADMIN` bypass ⇒ 这里固定 DESIGNER）。"""
    token = create_access_token(subject=ACTOR, role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def ai_project(make_granted_project, grant_actor_project):
    """造一个**真实项目行** + 给 actor 授权（项目内角色可指定）。"""

    async def _make(role_in_project: str = "DESIGNER"):
        proj = await make_granted_project(ACTOR)
        if role_in_project != "DESIGNER":
            # ⚠️ `make_granted_project` 授的是 DESIGNER ⇒ 覆盖它（grant 会改角色）。
            await grant_actor_project(
                ACTOR, proj.project_id, role_in_project=role_in_project
            )
        return proj

    return _make


def _with_project(base: dict, project_id: uuid.UUID | None) -> dict:
    """请求体 + 项目上下文（`context.projectId` = 驼峰别名）。"""
    if project_id is None:
        return dict(base)
    return {**base, "context": {"projectId": str(project_id)}}


# ---------------------------------------------------------------------------
# 放行角色 ⇒ 仍是 501（**不是** 403）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("path", "base"), AI_ENDPOINTS)
async def test_ai_endpoints_allow_designer(
    strict_client, actor_headers, ai_project, path, base
) -> None:
    """项目内角色 = `DESIGNER` ⇒ **放行** ⇒ 仍然 501（AI 未实现）。"""
    proj = await ai_project("DESIGNER")

    resp = await strict_client.post(
        path, json=_with_project(base, proj.project_id), headers=actor_headers
    )

    assert resp.status_code == 501, resp.text
    assert resp.json()["code"] == "AI_NOT_IMPLEMENTED"


@pytest.mark.parametrize(("path", "base"), AI_ENDPOINTS)
async def test_ai_endpoints_allow_project_lead(
    strict_client, actor_headers, ai_project, path, base
) -> None:
    """项目内角色 = `PROJECT_LEAD` ⇒ **放行** ⇒ 仍然 501。"""
    proj = await ai_project("PROJECT_LEAD")

    resp = await strict_client.post(
        path, json=_with_project(base, proj.project_id), headers=actor_headers
    )

    assert resp.status_code == 501, resp.text
    assert resp.json()["code"] == "AI_NOT_IMPLEMENTED"


# ---------------------------------------------------------------------------
# 被拒角色 ⇒ 403
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("path", "base"), AI_ENDPOINTS)
@pytest.mark.parametrize("role_in_project", FORBIDDEN_ROLES)
async def test_ai_endpoints_forbid_checker_approver_reviewer_viewer(
    strict_client, actor_headers, ai_project, path, base, role_in_project
) -> None:
    """其余 4 个项目内角色 ⇒ **403** `AI_PROJECT_ROLE_FORBIDDEN`。"""
    proj = await ai_project(role_in_project)

    resp = await strict_client.post(
        path, json=_with_project(base, proj.project_id), headers=actor_headers
    )

    assert resp.status_code == 403, resp.text
    body = resp.json()
    assert body["code"] == "AI_PROJECT_ROLE_FORBIDDEN", body
    # ⚠️ 文案里**逐字**有允许角色 ⇒ 前端不用猜「AI 允许谁调」。
    assert "DESIGNER" in body["message"], body
    assert "PROJECT_LEAD" in body["message"], body


# ---------------------------------------------------------------------------
# 三条边界
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("path", "base"), AI_ENDPOINTS)
async def test_ai_without_project_context_is_403(
    strict_client, actor_headers, path, base
) -> None:
    """**没有项目上下文** ⇒ 403（无项目 ⇒ 无项目角色 ⇒ 不可调）。

    ⚠️ 这条**不需要**任何授权行 ⇒ ⇒ ⇒ 闸的**第一刀**（缺上下文）就拦下了。
    """
    resp = await strict_client.post(path, json=dict(base), headers=actor_headers)

    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "AI_PROJECT_ROLE_FORBIDDEN", resp.json()


async def test_ai_cross_project_user_is_404(
    strict_client, actor_headers, make_granted_project
) -> None:
    """跨项目 ⇒ **404**（与「不存在」逐字同形 ⇒ 枚举不出 UUID）。

    ⚠️ 授权给**别人**的项目 ⇒ actor 在那边**没有授权行**
    ⇒ ⇒ ⇒ `check_project_access_or_404` 先报 404 ⇒ ⇒ ⇒ **不是** 403。
    """
    other = await make_granted_project("test-ai-other-user")

    resp = await strict_client.post(
        "/api/v1/ai/intent",
        json=_with_project({"text": "x"}, other.project_id),
        headers=actor_headers,
    )

    assert resp.status_code == 404, resp.text
    assert resp.json()["code"] == "PROJECT_NOT_FOUND", resp.json()


async def test_ai_invalid_project_id_is_422(
    strict_client, actor_headers
) -> None:
    """`projectId` **不是 UUID** ⇒ **422**（不是 403）。

    ⚠️ 403 的语义是「你没这个项目的角色」；解析失败 = **请求体坏了**
    ⇒ ⇒ ⇒ 让 422 说话（否则前端会把「参数写错」显示成「你没权限」）。
    """
    resp = await strict_client.post(
        "/api/v1/ai/intent",
        json={"text": "x", "context": {"projectId": "not-a-uuid"}},
        headers=actor_headers,
    )

    assert resp.status_code == 422, resp.text
    assert resp.json()["code"] == "VALIDATION_ERROR", resp.json()


# ---------------------------------------------------------------------------
# 可观测：角色集合进 `/meta/error-codes`
# ---------------------------------------------------------------------------


async def test_ai_role_set_is_in_meta_error_codes(
    strict_client, actor_headers
) -> None:
    """⚠️ AI 用独立码 `AI_PROJECT_ROLE_FORBIDDEN`，文案**含**两个放行角色。

    ⇒ ⇒ ⇒ 前端**按 code 查**就知道「AI 允许谁调」⇒ ⇒ ⇒ 通用
    `PROJECT_ROLE_FORBIDDEN`（矩阵绑定等）文案不被 AI 覆盖。
    """
    resp = await strict_client.get("/api/v1/meta/error-codes", headers=actor_headers)

    assert resp.status_code == 200, resp.text
    codes = {i["code"]: i for i in resp.json()}
    ai = codes.get("AI_PROJECT_ROLE_FORBIDDEN")
    assert ai is not None, "词表里没有 AI_PROJECT_ROLE_FORBIDDEN"
    assert ai["http"] == 403, ai
    assert "DESIGNER" in ai["message"], ai
    assert "PROJECT_LEAD" in ai["message"], ai
    generic = codes.get("PROJECT_ROLE_FORBIDDEN")
    assert generic is not None, "词表里没有 PROJECT_ROLE_FORBIDDEN"
    assert "AI 调用" not in generic["message"], generic
