"""报表样式的**读**面作用域 —— **已收紧**（批 S2m · 用户裁决 2026-12-10）。

## ⏪ 收紧前的历史（留在案，别删）

本文件原先断言的是「**项目级样式对任意已认证用户可读**」——
一条**有意**的越界（评审 P2 #18），理由是「读列表逐行查 `UserProject` = N+1」。

⇒ ⇒ ⇒ **用户裁决（2026-12-10 · TODO-128 收尾）：本批收紧**。
⇒ ⇒ ⇒ 那个 N+1 的顾虑**已经不成立** —— `authorized_project_ids`
（`app/api/v1/_guard.py`）**一次**查询就拿到调用者的**全部**授权项目
⇒ ⇒ ⇒ 逐行判定**不再打 DB** ⇒ ⇒ ⇒ 越界**没有理由继续存在**。

⇒ ⇒ ⇒ 原文件那条「断言一个漏洞」的测试按它**自己的要求**改了（而不是删掉）：
文件头明写「若将来决定收紧（比如加了 project 集合缓存以避开 N+1），
先改这条测试，并在提交信息里写明收紧的理由 —— 而不是删掉它」。
⇒ ⇒ ⇒ **收紧的理由就是本文件头这一段**（N+1 的顾虑已被 `authorized_project_ids` 消掉）。

## 收紧后的语义

| 作用域 | 谁能**读** | 谁能**写** |
|---|---|---|
| 公司级（`project_id IS NULL`）| 仅 `SYSTEM_ADMIN` | 仅 `SYSTEM_ADMIN` |
| 项目级（`project_id = X`）| **X 的成员** | X 的成员 |

⇒ ⇒ ⇒ 读面与写面**终于对称**了 ⇒ ⇒ ⇒ 原来那条「不对称是刻意的」测试
⇒ ⇒ ⇒ 改成断言「**对称**」（对称才是现在的意图）。

⚠️ **「无权」与「不存在」逐字同形**（单条读）：项目级无权 ⇒ **404** +
与「样式不存在」**一模一样的** body ⇒ ⇒ ⇒ 枚举不出样式是否存在。
（公司级无权 ⇒ **403** —— 公司级是**全局**作用域，不泄漏任何存在性。）
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import ReportStyleRow

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# 种子
# ---------------------------------------------------------------------------


async def _project(db: AsyncSession) -> uuid.UUID:
    """造一个**完整**的项目（Project + Workspace）⇒ ⇒ ⇒ FK 齐全。

    ⚠️ `projects.workspace_id` 是 NOT NULL FK ⇒ 只造 Project 行在 PG 车道上会炸
    ⇒ ⇒ ⇒ 两条都造。
    """
    from app.models.project import Project, Workspace

    pid = uuid.uuid4()
    wid = uuid.uuid4()
    db.add(Workspace(
        workspace_id=wid, workspace_type="FORMAL", owner_id=uuid.uuid4(),
        project_id=None, name="style-read-scope-ws"))
    db.add(Project(
        project_id=pid, workspace_id=wid, project_no=f"P-{pid.hex[:8]}",
        project_name="t", owner_company="t", location="t",
        project_type="CHEMICAL", design_phase="DESIGN"))
    await db.flush()
    return pid


def _style(*, project_id, report_type="PUMP_DATA_TABLE", version="1.0.0",
           status="ACTIVE") -> ReportStyleRow:
    return ReportStyleRow(
        style_id=uuid.uuid4(), report_type=report_type, project_id=project_id,
        style_json={"page_size": "A4", "font_size_body": 10},
        version=version, status=status)


def _auth(role: str = "DESIGNER") -> dict:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(subject='u', role=role)}"}


def _uid() -> uuid.UUID:
    """令牌里的 `sub='u'` ⇒ 派生的 `user_id`（与 `current_actor` 同一算法）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, "u")


# ---------------------------------------------------------------------------
# 单条读
# ---------------------------------------------------------------------------


async def test_another_projects_style_is_404_and_shaped_like_not_found(
    grant_actor_project, strict_client, db_session, grant_project
):
    """⚠️ 项目级样式：**非成员读不到**，且「无权」与「不存在」**逐字同形**。

    逐字同形 ⇒ ⇒ ⇒ 拿到 style_id 也**枚举不出**样式是否存在
    ⇒ ⇒ ⇒ 与写面的 404 语义（`_guard.check_project_access_or_404`）一致。
    """
    mine = await _project(db_session)

    theirs = await _project(db_session)
    await grant_project(_uid(), mine)
    their_style = _style(project_id=theirs)
    db_session.add(their_style)
    await db_session.commit()

    denied = await strict_client.get(
        f"/api/v1/report/styles/{their_style.style_id}", headers=_auth())
    missing = await strict_client.get(
        f"/api/v1/report/styles/{uuid.uuid4()}", headers=_auth())

    assert denied.status_code == 404, denied.text
    assert missing.status_code == 404, missing.text
    assert denied.json() == missing.json(), (
        "「无权」与「不存在」的响应体不一样 ⇒ ⇒ ⇒ 存在性可枚举："
        f"{denied.json()} vs {missing.json()}"
    )


async def test_a_member_can_read_their_own_projects_style(
    strict_client, db_session, grant_project
):
    """正向对照 —— 成员**必须**读得到（否则「收紧」就收过头了）。"""
    mine = await _project(db_session)
    await grant_project(_uid(), mine)
    row = _style(project_id=mine)
    db_session.add(row)
    await db_session.commit()

    r = await strict_client.get(
        f"/api/v1/report/styles/{row.style_id}", headers=_auth())
    assert r.status_code == 200, r.text
    assert r.json()["style_id"] == str(row.style_id)


async def test_company_wide_style_still_requires_system_admin(
    strict_client, db_session
):
    """公司级样式必须卡 `SYSTEM_ADMIN` —— 收紧不能把这条也一起放松了。

    ⚠️ 公司级是**全局**作用域 ⇒ ⇒ ⇒ 「无权」回 **403**（不泄漏任何存在性）。
    """
    row = _style(project_id=None, report_type="COMPANY_WIDE")
    db_session.add(row)
    await db_session.commit()

    denied = await strict_client.get(
        f"/api/v1/report/styles/{row.style_id}", headers=_auth("DESIGNER"))
    assert denied.status_code == 403, denied.text

    allowed = await strict_client.get(
        f"/api/v1/report/styles/{row.style_id}", headers=_auth("SYSTEM_ADMIN"))
    assert allowed.status_code == 200, allowed.text


# ---------------------------------------------------------------------------
# 列表读
# ---------------------------------------------------------------------------


async def test_the_list_does_not_leak_another_projects_styles(
    strict_client, db_session, grant_project
):
    """⚠️ 列表**只列**调用者有权的项目样式（+ 公司级给 ADMIN）。"""
    mine = await _project(db_session)
    theirs = await _project(db_session)
    await grant_project(_uid(), mine)
    my_style = _style(project_id=mine)
    their_style = _style(project_id=theirs)
    db_session.add_all([my_style, their_style])
    await db_session.commit()

    r = await strict_client.get("/api/v1/report/styles", headers=_auth())
    assert r.status_code == 200, r.text
    ids = {s["style_id"] for s in r.json()["items"]}
    assert str(my_style.style_id) in ids, "自己的项目样式不见了"
    assert str(their_style.style_id) not in ids, "别人的项目样式泄漏了"


async def test_the_list_with_an_explicit_project_id_cannot_escape(
    strict_client, db_session, grant_project
):
    """⚠️ 显式传 `project_id=别人的项目` ⇒ ⇒ ⇒ 也**看不到**别人的行。

    `project_id` 是**筛选参数**（不是授权凭据）⇒ ⇒ ⇒ 传了也不给看。
    """
    mine = await _project(db_session)
    theirs = await _project(db_session)
    await grant_project(_uid(), mine)
    their_style = _style(project_id=theirs)
    db_session.add(their_style)
    await db_session.commit()

    r = await strict_client.get(
        "/api/v1/report/styles", headers=_auth(),
        params={"project_id": str(theirs)})
    assert r.status_code == 200, r.text
    assert r.json()["items"] == [], r.text


# ---------------------------------------------------------------------------
# 「收紧」不能顺带引入 N+1
# ---------------------------------------------------------------------------


async def test_the_list_does_not_query_per_row(
    strict_client, db_session, grant_project, db_engine
):
    """⚠️ 收紧的**代价**必须为零 ⇒ ⇒ ⇒ 读列表**不能**逐行查 `UserProject`。

    逐行查 = N+1 ⇒ ⇒ ⇒ 行一多就慢 ⇒ ⇒ ⇒ 那就等于「用性能换安全」，
    而正确的做法是**一次**拿全授权集合（`authorized_project_ids`）。

    ⇒ ⇒ ⇒ 断言：N 个样式 ⇒ **业务** SELECT 数**不随 N 增长**。
    """
    from sqlalchemy import event
    mine = await _project(db_session)
    await grant_project(_uid(), mine)
    for i in range(5):
        db_session.add(_style(project_id=mine, report_type=f"RT-{i}"))
    await db_session.commit()

    statements: list[str] = []

    def _record(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", _record)
    try:
        r = await strict_client.get("/api/v1/report/styles", headers=_auth())
        assert r.status_code == 200, r.text
        assert len(r.json()["items"]) == 5, r.text
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", _record)

    selects = [s for s in statements if s.lstrip().upper().startswith("SELECT")]
    # ⚠️ `users.status` 是 actor 层的**每请求一次**常量（TODO-132）⇒ 不计入。
    is_status = ["users" in s and "status" in s for s in selects]
    business = [s for s, hit in zip(selects, is_status, strict=True) if not hit]
    assert len(business) <= 3, (
        f"业务 SELECT {len(business)} 条（5 行）⇒ ⇒ ⇒ N+1：\n" + "\n".join(business)
    )


# ---------------------------------------------------------------------------
# 读面与写面的对称性
# ---------------------------------------------------------------------------


async def test_the_read_path_uses_the_project_set_and_the_write_path_uses_userproject():
    """读面用**授权集合**，写面用 `UserProject` 判定 —— 两边都要在。

    ⚠️ 断言的是**模块源码**：只扫 docstring 会让这条恒假，而恒假比不写更糟
    （它让人以为这一条被覆盖了）。
    """
    import pathlib

    from app.api.v1 import report as report_api
    from app.services.report import style_service

    read_src = pathlib.Path(report_api.__file__).read_text(encoding="utf-8")
    assert "authorized_project_ids" in read_src, (
        "读面不再用「一次拿全授权集合」⇒ ⇒ ⇒ 要么退回逐行查（N+1）"
        "⇒ ⇒ ⇒ 要么退回「登录即可读」（越界）")
    write_src = pathlib.Path(style_service.__file__).read_text(encoding="utf-8")
    assert "UserProject" in write_src, (
        "写面不再提到 UserProject —— 那是写侧的项目归属判定。")
