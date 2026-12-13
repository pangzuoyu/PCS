"""`GET /report/styles` 的 `project_id` **不再是死参数**（TODO-184）。

## 缺陷（原）

`list_styles` 声明了 `project_id` 查询参数，却**从不在查询里用它**
⇒ ⇒ ⇒ **契约里有个「按项目过滤样式」的参数，行为上不存在**
⇒ ⇒ ⇒ 与「契约说有、行为没有」是同一类债（`report_builder.py` 的死字段
`project_id` 同形）。

## 本文件钉的规则

① 不传 `project_id` ⇒ 行为**不变**（全部「看得见的」样式）
② 传 `project_id` ⇒ 只返回「**该项目自己的** + **公司级**」的样式
   （公司级样式对所有项目都适用 ⇒ 不该被过滤掉）
③ ⚠️ **不构成越权面**：`_style_readable` 仍在**后面**过滤 ⇒ 公司级样式
   依旧只有 `SYSTEM_ADMIN` 看得见（见 `test_report_style_read_scope.py`）
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token as _cat
from app.models.report import ReportStyleRow

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def admin_headers() -> dict[str, str]:
    """SYSTEM_ADMIN —— 唯一能看见**公司级**样式的角色。"""
    return {"Authorization": f"Bearer {_cat(subject='u-admin', role='SYSTEM_ADMIN')}"}


async def _style(
    db: AsyncSession, *, project_id: uuid.UUID | None, report_type: str
) -> ReportStyleRow:
    row = ReportStyleRow(
        style_id=uuid.uuid4(),
        report_type=report_type,
        project_id=project_id,
        style_json={"page_size": "A4"},
        version="1.0.0",
        status="ACTIVE",
    )
    db.add(row)
    await db.flush()
    return row


async def _seed(db: AsyncSession) -> dict[str, uuid.UUID]:
    p1, p2 = uuid.uuid4(), uuid.uuid4()
    await _style(db, project_id=p1, report_type="T_P1")
    await _style(db, project_id=p2, report_type="T_P2")
    await _style(db, project_id=None, report_type="T_COMPANY")
    return {"p1": p1, "p2": p2}


async def test_no_project_id_returns_every_visible_style(
    client, db, admin_headers
) -> None:
    """① 不传 `project_id` ⇒ 行为**不变**（三条都可见）。"""
    ids = await _seed(db)

    r = await client.get("/api/v1/report/styles", headers=admin_headers)

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 3, body
    assert {str(i["project_id"]) for i in body["items"]} == {
        str(ids["p1"]),
        str(ids["p2"]),
        "None",
    }, body


async def test_project_id_filters_to_that_project_plus_company_level(
    client, db, admin_headers
) -> None:
    """② 传 `project_id` ⇒ 该项目自己的 + 公司级；**别的项目的**不出现。"""
    ids = await _seed(db)

    r = await client.get(
        f"/api/v1/report/styles?project_id={ids['p1']}", headers=admin_headers
    )

    assert r.status_code == 200, r.text
    body = r.json()
    got = {str(i["project_id"]) for i in body["items"]}
    assert got == {str(ids["p1"]), "None"}, body
    assert body["total"] == 2, body
    # ⚠️ **另一个项目的样式必须在**（那正是「死参数」的原症状）
    assert str(ids["p2"]) not in got


async def test_company_level_style_is_not_readable_by_non_admin(
    client, db, admin_headers
) -> None:
    """③ **不构成越权面**：加了过滤器**不等于**放宽了读面。

    ⚠️ 公司级样式依旧只有 `SYSTEM_ADMIN` 看得见（`_style_readable`）。
    """
    ids = await _seed(db)
    viewer = {"Authorization": f"Bearer {_cat(subject='u-viewer', role='DESIGNER')}"}

    r = await client.get(
        f"/api/v1/report/styles?project_id={ids['p1']}", headers=viewer
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert all(i["project_id"] is not None for i in body["items"]), body
    assert all(i["report_type"] != "T_COMPANY" for i in body["items"]), body
