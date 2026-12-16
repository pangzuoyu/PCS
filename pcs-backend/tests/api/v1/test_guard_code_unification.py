"""**守卫码统一**（TODO-192 #9）+ **守卫参数形状修复**（D12-C）
· 2026-12-12 · 清理计划 §1.2。

## 要治的病

「无权」这件事，在本仓**三层**能报出**三种**码（TODO-192 #9）：

| 层 | 改前 |
|---|---|
| ① API 守卫**默认分支** | `HTTPException(404)` ⇒ 信封 `code="HTTP_404"` |
| ② API 守卫 `not_found_message` 分支 | `HTTPException(404)` ⇒ 信封 `code="HTTP_404"` |
| ③ **服务层** `require_project_access_or_404` | `PcsError(code="PROJECT_NOT_FOUND")` ⇒ **码不同** · 文案**中文** |

⇒ ⇒ ⇒ 前端**按 `code` 分流** ⇒ ⇒ ⇒ 「无权」与「不存在」在**码**这一层
⇒ ⇒ ⇒ **仍能区分** ⇒ ⇒ ⇒ 存在性可枚举。

## 本批做了什么（计划 §1.2 的动作 1 / 2 / 3 / 6）

1. **默认分支改抛** `PcsError(code="PROJECT_NOT_FOUND", message="Project not found: {id}")`
   ⇒ ⇒ **默认文案一个字都不改**（112 处调用依赖它）⇒ ⇒ 只改**信封的码**；
2. **服务层 message 改英文同形** ⇒ ⇒ 与 ① **逐字相同**（码 + 文案）；
3. **端点自抛族**已经是 `PROJECT_NOT_FOUND` + 同一句英文（`projects.py` / `pms.py` / `bedd.py`）
   ⇒ ⇒ 与 ① **逐字同形**；
4. ⚠️ **`not_found_message` 分支不动**（38 处 · 记录级端点自己的文案）
   ⇒ ⇒ 那是「**记录**不存在」的文案 ⇒ ⇒ 端点自己抛的就是同一条 ⇒ ⇒ 端点内**逐字同形**已经成立。

## D12-C · 守卫参数**形状**

`sim_imports_query.py` 的 3 处把 `not_found_message` 传成 **dict**
⇒ ⇒ 信封的 `message` 成了 **Python 字面量**（`"{'code': …}"`）⇒ ⇒ **机器挡住复发**：
守卫入口加断言 ⇒ 传 dict **当场报错**。
"""
from __future__ import annotations

import uuid

import pytest

from app.core.security import create_access_token


def _auth(subject: str, role: str = "DESIGNER", *, user_id: uuid.UUID | None = None):
    extra = {"user_id": str(user_id)} if user_id else None
    token = create_access_token(subject=subject, role=role, extra=extra)
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# ① 默认分支：码 = `PROJECT_NOT_FOUND` · 文案一个字都不改
# ---------------------------------------------------------------------------


async def test_默认分支的码是PROJECT_NOT_FOUND(db_session):
    """⚠️ **默认分支的码必须 == `PROJECT_NOT_FOUND`**（D9-A 的钉子）。

    ⇒ ⇒ 有人把它改回 `HTTP_404` ⇒ ⇒ **前端按 code 分流 ⇒ 存在性又可枚举**。
    """
    from app.api.v1._guard import check_project_access_or_404
    from app.services.exceptions import PcsError

    project_id = uuid.uuid4()
    with pytest.raises(PcsError) as exc:
        await check_project_access_or_404(
            db_session, user_id=uuid.uuid4(), project_id=project_id,
        )
    assert exc.value.status == 404
    assert exc.value.code == "PROJECT_NOT_FOUND"
    # ⚠️ **文案一个字都不改**（112 处调用依赖它）
    assert exc.value.message == f"Project not found: {project_id}"


async def test_默认分支不再抛HTTPException(db_session):
    """⚠️ `PcsError` **不是** `HTTPException` 子类 ⇒ ⇒ 断言**类型**本身就能挡住回退。"""
    from fastapi import HTTPException

    from app.api.v1._guard import check_project_access_or_404
    from app.services.exceptions import PcsError

    with pytest.raises(PcsError) as exc:
        await check_project_access_or_404(
            db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
        )
    assert not isinstance(exc.value, HTTPException)


# ---------------------------------------------------------------------------
# ② 服务层与 API 层：**码 + 文案**逐字同形
# ---------------------------------------------------------------------------


async def test_服务层与API层的码和文案逐字同形(db_session):
    """⚠️ 两份实现（API 层 / 服务层）**必须**给出同一个信封。

    ⇒ ⇒ 服务层改前是**中文**（`项目不存在：…`）⇒ ⇒ ⇒ 文本层可区分。
    """
    from app.api.v1._guard import check_project_access_or_404
    from app.services.exceptions import PcsError
    from app.services.user_project_service import require_project_access_or_404

    project_id = uuid.uuid4()
    user_id = uuid.uuid4()

    with pytest.raises(PcsError) as api_exc:
        await check_project_access_or_404(
            db_session, user_id=user_id, project_id=project_id,
        )
    with pytest.raises(PcsError) as svc_exc:
        await require_project_access_or_404(
            db_session, user_id=user_id, project_id=project_id,
        )

    assert api_exc.value.code == svc_exc.value.code == "PROJECT_NOT_FOUND"
    assert api_exc.value.message == svc_exc.value.message == f"Project not found: {project_id}"
    assert api_exc.value.status == svc_exc.value.status == 404


# ---------------------------------------------------------------------------
# ③ D12-C · 守卫参数**形状**（传 dict ⇒ 当场报错）
# ---------------------------------------------------------------------------


async def test_守卫入口拒绝dict形态的not_found_message(db_session):
    """⚠️ 传 dict ⇒ ⇒ 信封的 `message` 会变成 **Python 字面量** ⇒ ⇒ 当场报错。

    ⇒ ⇒ 这是**机器挡住复发**的那道闸（不是靠 review 记得）。
    """
    from app.api.v1._guard import check_project_access_or_404

    with pytest.raises(TypeError):
        await check_project_access_or_404(
            db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
            not_found_message={"code": "X", "message": "y"},
        )


async def test_守卫入口拒绝非str的not_found_code(db_session):
    from app.api.v1._guard import check_project_access_or_404

    with pytest.raises(TypeError):
        await check_project_access_or_404(
            db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
            not_found_code={"code": "X"},
        )


# ---------------------------------------------------------------------------
# ④ 端到端：默认分支端点的 404 信封
# ---------------------------------------------------------------------------


async def _mk_project(db_session, name: str) -> uuid.UUID:
    from app.models.project import Project

    proj = Project(
        project_no=f"RGUARD-{uuid.uuid4().hex[:8]}",
        project_name=name, owner_company="X", location="X",
        project_type="CHEMICAL", design_phase="FEED", unit_system="SI",
        status="ACTIVE", workspace_id=uuid.uuid4(),
    )
    db_session.add(proj)
    await db_session.flush()
    return proj.project_id


async def test_端到端_无权默认分支端点返回PROJECT_NOT_FOUND(
    grant_project, strict_client, db_session,
):
    """⚠️ **端到端**：`GET /projects/{id}/pms` 无权 ⇒ ⇒ 信封码 = `PROJECT_NOT_FOUND`。

    ⇒ ⇒ 改前是 `HTTP_404` ⇒ ⇒ 与「项目不存在」（`PROJECT_NOT_FOUND`）**码不同**
    ⇒ ⇒ ⇒ 前端按 code 分流 ⇒ ⇒ ⇒ 存在性可枚举。
    """
    project_id = await _mk_project(db_session, "守卫码统一 e2e")

    await db_session.commit()

    outsider = uuid.uuid4()
    resp = await strict_client.get(
        f"/api/v1/projects/{project_id}/pms",
        headers=_auth("guard-outsider", "DESIGNER", user_id=outsider),
    )
    assert resp.status_code == 404, resp.text
    body = resp.json()
    assert body["code"] == "PROJECT_NOT_FOUND", body
    assert body["message"] == f"Project not found: {project_id}", body
