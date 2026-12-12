"""批 S2h —— TODO-129 后半：**4 条真缺口**的手写守卫断言（`strict_client`）。

## 这批为什么有本文件

TODO-129 逐条判定（判据表 `scripts/guard_candidate_verdicts.py`）后暴露
**4 条真缺口**（此前**一个项目闸都没有**）：

| 端点 | 此前 | 现在（批 S2h） |
|---|---|---|
| `POST /restriction/calculate` | **一个闸都没有**（匿名可落库） | 角色闸 + 项目守卫（404 同形） |
| `GET /projects/{project_id}/imports/excel/template` | **只有角色闸** | + 项目守卫（404 同形） |
| `POST /equip-lib/settle` | **只有角色闸** | + 源设备的**项目归属**守卫 |
| `GET /imports/expired` | **不限项目**（跨项目读） | 按 `user_projects` 过滤 |

⇒ 这 4 条里，**机器能表达的**已经进矩阵（S1 / S2）
⇒ ⇒ ⇒ 本文件补的是**矩阵表达不了**的那部分：

1. **404 的文案**（矩阵只断状态码 ⇒ ⇒ ⇒ 断不了「逐字同形」）；
2. **正向对照**（`POST /restriction/calculate` 需要**物流种子**
   ⇒ ⇒ ⇒ S1 矩阵没有领域种子钩子 ⇒ ⇒ ⇒ 在这里手写）；
3. **过滤器语义**（`GET /imports/expired` 是**按项目过滤**
   ⇒ ⇒ ⇒ 「无权」**不是** 404 ⇒ ⇒ ⇒ 断言是「**别人的行不许出现**」）。

## ⚠️ 必须用 `strict_client`

默认 `client` fixture 把 `UserProjectService.check_user_project_access`
monkeypatch 成「**永远 True**」⇒ ⇒ ⇒ 用它测守卫**恒绿**
⇒ ⇒ ⇒ 什么都测不到（本文件一条 `client` 都不许出现）。

## ⚠️ 「种子必须与请求自洽」

每条负向用例都把**领域种子造在「无权那个项目」里**
⇒ ⇒ ⇒ 「**没有守卫**」时请求会**成功**（201 / 200）
⇒ ⇒ ⇒ 断言有牙（否则种子造在别的项目里 ⇒ ⇒ ⇒ 请求**本来就该失败**
⇒ ⇒ ⇒ 守卫删了也照样绿 ⇒ ⇒ ⇒ 假绿）。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio

_DESIGNER_SUBJECT = "s2h-designer"
_PC_SUBJECT = "s2h-pc"


# ---------------------------------------------------------------------------
# 身份
# ---------------------------------------------------------------------------


@pytest.fixture
def designer_headers() -> dict[str, str]:
    token = create_access_token(subject=_DESIGNER_SUBJECT, role="DESIGNER")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def designer_user_id() -> uuid.UUID:
    """token 无 `user_id` claim ⇒ `current_actor` 按 `uuid5(NAMESPACE_DNS, sub)` 派生。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, _DESIGNER_SUBJECT)


@pytest.fixture
def pc_headers() -> dict[str, str]:
    token = create_access_token(subject=_PC_SUBJECT, role="PROCESS_CONTROLLER")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def pc_user_id() -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, _PC_SUBJECT)


# ---------------------------------------------------------------------------
# 种子
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """造 **FORMAL 工作区 + Project 行** ⇒ ⇒ ⇒ 返回 `(project_id, workspace_id)`。

    ⚠️ **为什么要 Project 行**：端点（`imports/excel/template`）会先
    `_load_project` ⇒ ⇒ ⇒ 没有行就是 404 ⇒ ⇒ ⇒ 「守卫 404」与
    「项目不存在 404」分不开 ⇒ ⇒ ⇒ 断言失真。
    """

    async def _make() -> tuple[uuid.UUID, uuid.UUID]:
        from app.models.project import Project, Workspace

        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="S2H 守卫测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        await db.refresh(proj)
        return proj.project_id, proj.workspace_id

    return _make


async def _seed_stream(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> Any:
    """造一条物流（`Stream`）⇒ ⇒ ⇒ 返回它。

    ⚠️ `approval_depth` 在 ORM 上 NOT NULL 且无 server_default ⇒ 显式填 1。
    """
    from app.models.project import Stream

    stream = Stream(
        project_id=project_id,
        workspace_id=workspace_id,
        stream_name=f"S-S2H-{project_id.hex[:8]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        approval_depth=1,
    )
    db.add(stream)
    await db.commit()
    await db.refresh(stream)
    return stream


def _orifice_body(
    project_id: uuid.UUID, workspace_id: uuid.UUID, source_stream_id: uuid.UUID
) -> dict[str, Any]:
    """最小孔板工况请求（SPEC §3.2.2.1）。"""
    return {
        "project_id": str(project_id),
        "workspace_id": str(workspace_id),
        "device_type": "ORIFICE",
        "fluid_phase": "LIQUID",
        "D_pipe_m": 0.1,
        "d_solved_m": 0.05,
        "Re_D": 1.0e6,
        "P1_pa": 200_000.0,
        "dP_pa": 10_000.0,
        "rho1": 1000.0,
        "stages": 1,
        "source_stream_id": str(source_stream_id),
    }


# ---------------------------------------------------------------------------
# G1 · POST /restriction/calculate —— 此前**一个闸都没有**
# ---------------------------------------------------------------------------


async def test_restriction_calculate_ungranted_project_is_404(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **无权项目 ⇒ 404**（与「项目不存在」**逐字同形**）。

    ⚠️ **种子造在「无权那个项目」里** ⇒ ⇒ ⇒ 守卫若没了 ⇒ 请求会 **201**
    ⇒ ⇒ ⇒ 这条断言有牙。
    """
    pid, ws_id = await make_project()
    stream = await _seed_stream(db, pid, ws_id)

    r = await strict_client.post(
        "/api/v1/restriction/calculate",
        json=_orifice_body(pid, ws_id, stream.stream_id),
        headers=designer_headers,
    )
    assert r.status_code == 404, r.text
    body = r.json()
    # ⚠️ 码 = `PROJECT_NOT_FOUND`（守卫**默认分支** · 2026-12-12 · §1.2）
    assert body["code"] == "PROJECT_NOT_FOUND"
    assert body["message"] == f"Project not found: {pid}"


async def test_restriction_calculate_granted_project_is_201(
    strict_client, db: AsyncSession, make_project, designer_headers, designer_user_id,
    grant_project,
) -> None:
    """⚠️ **正向对照**：有权 ⇒ **201**（不是「永远拒绝」）。

    ⚠️ **这是矩阵表达不了的那条**：S1 矩阵造不出**物流种子**
    ⇒ ⇒ ⇒ 正向对照只能手写（见 `DEFERRED_POSITIVE` 的登记）。
    """
    pid, ws_id = await make_project()
    stream = await _seed_stream(db, pid, ws_id)
    await grant_project(designer_user_id, pid, username=_DESIGNER_SUBJECT)

    r = await strict_client.post(
        "/api/v1/restriction/calculate",
        json=_orifice_body(pid, ws_id, stream.stream_id),
        headers=designer_headers,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["device_type"] == "ORIFICE"
    assert uuid.UUID(body["outlet_stream_id"])


async def test_restriction_calculate_requires_a_token(
    strict_client, db: AsyncSession, make_project
) -> None:
    """⚠️ **匿名 ⇒ 401**（此前**匿名就能落库**）。

    ⚠️ 这一条钉的是「闸真的存在」⇒ ⇒ ⇒ 守卫被整段删掉 ⇒ ⇒ ⇒ 立刻红。
    """
    pid, ws_id = await make_project()
    stream = await _seed_stream(db, pid, ws_id)

    r = await strict_client.post(
        "/api/v1/restriction/calculate",
        json=_orifice_body(pid, ws_id, stream.stream_id),
    )
    assert r.status_code == 401, r.text


# ---------------------------------------------------------------------------
# G2 · GET /imports/expired —— 此前**不限项目**（跨项目读）
# ---------------------------------------------------------------------------


async def _seed_expired_import(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID, source: str
) -> Any:
    """造一条**已过期**的 `SimImport`。"""
    from app.models.sim_import import SimImport, SimImportStatus, SimImportType

    row = SimImport(
        project_id=project_id,
        workspace_id=workspace_id,
        import_type=SimImportType.PROII,
        status=SimImportStatus.PREVIEW,
        source_file_name=source,
        banner_version="8.5",
        preview_streams_json={},
        warnings_json=[],
        created_by=uuid.uuid4(),
        expires_at=datetime.now(UTC) - timedelta(hours=24),
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def test_imports_expired_only_returns_authorized_projects(
    strict_client, db: AsyncSession, make_project, designer_headers, designer_user_id,
    grant_project,
) -> None:
    """⚠️ **别人的过期导入不许出现**（此前**全库**返回 ⇒ ⇒ ⇒ 跨项目读）。

    ⚠️ 断言的是**过滤**而不是 404 ⇒ ⇒ ⇒ 「无权」的形状是「**看不见**」
    ⇒ ⇒ ⇒ 不是「拒绝」。
    """
    granted_pid, granted_ws = await make_project()
    other_pid, other_ws = await make_project()
    await grant_project(designer_user_id, granted_pid, username=_DESIGNER_SUBJECT)

    mine = await _seed_expired_import(db, granted_pid, granted_ws, "mine.inp")
    theirs = await _seed_expired_import(db, other_pid, other_ws, "theirs.inp")

    r = await strict_client.get("/api/v1/imports/expired", headers=designer_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1, body
    assert [i["import_id"] for i in body["items"]] == [str(mine.import_id)], body
    assert str(theirs.import_id) not in {i["import_id"] for i in body["items"]}


async def test_imports_expired_without_any_grant_is_empty(
    strict_client, db: AsyncSession, make_project, designer_headers
) -> None:
    """⚠️ **一条授权都没有 ⇒ 空列表**（不是 403、也不是全库）。"""
    pid, ws_id = await make_project()
    await _seed_expired_import(db, pid, ws_id, "nobody.inp")

    r = await strict_client.get("/api/v1/imports/expired", headers=designer_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 0, body
    assert body["items"] == [], body


# ---------------------------------------------------------------------------
# G3 · POST /equip-lib/settle —— 此前**只判角色**（跨项目读源设备）
# ---------------------------------------------------------------------------

_SETTLE_BODY: dict[str, Any] = {
    "equipment_name": "原料进料泵",
    "equipment_type": "PUMP",
    "material": "ZG230-450",
    "weight_kg": 850.0,
    "key_dimensions": {"head_m": 120},
    "original_tag": "121-P-101A",
    "commissioning_date": "2015-06-30",
}


async def _seed_equipment(
    db: AsyncSession, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> Any:
    """造一条 `EquipmentList`（源设备）。"""
    from app.models.equipment import EquipmentList

    eq = EquipmentList(
        project_id=project_id,
        workspace_id=workspace_id,
        type_code="P",
        equipment_name="S2H 源泵",
        tag_number=f"P-{uuid.uuid4().hex[:6]}",
    )
    db.add(eq)
    await db.commit()
    await db.refresh(eq)
    return eq


async def test_settle_with_ungranted_source_equipment_is_404(
    strict_client, db: AsyncSession, make_project, pc_headers
) -> None:
    """⚠️ **源设备在别人的项目里 ⇒ 404**（此前**只判角色**⇒ ⇒ ⇒ 谁都能沉淀）。

    ⚠️ 文案 = 「**设备不存在**」⇒ ⇒ ⇒ 枚举不出设备是否存在。
    """
    pid, ws_id = await make_project()
    eq = await _seed_equipment(db, pid, ws_id)

    r = await strict_client.post(
        "/api/v1/equip-lib/settle",
        json={**_SETTLE_BODY, "source_equipment_id": str(eq.equipment_id)},
        headers=pc_headers,
    )
    assert r.status_code == 404, r.text
    body = r.json()
    assert body["code"] == "HTTP_404"
    assert body["message"] == f"EquipmentList not found: {eq.equipment_id}"


async def test_settle_unauthorized_404_is_verbatim_identical_to_not_found(
    strict_client, db: AsyncSession, make_project, pc_headers
) -> None:
    """⚠️ **「无权」与「不存在」的 404 必须逐字同形**。

    ⚠️ **怎么比**：用**同一个 id** 跑两次 ⇒ ⇒ ⇒
    ① 它**存在**但无权 ⇒ 404；
    ② 把它**删掉** ⇒ 再跑一次 ⇒ 404。
    ⇒ ⇒ ⇒ 两次的 `(code, message)` 必须**逐字相同**
    ⇒ ⇒ ⇒ 否则文案不同就能**枚举出设备是否存在**。

    ⚠️ 只比 `(code, message)`（不比整个 body）⇒ ⇒ ⇒ `trace_id` 那种
    **每请求不同**的字段不算「文案」。
    """
    pid, ws_id = await make_project()
    eq = await _seed_equipment(db, pid, ws_id)

    denied = await strict_client.post(
        "/api/v1/equip-lib/settle",
        json={**_SETTLE_BODY, "source_equipment_id": str(eq.equipment_id)},
        headers=pc_headers,
    )
    assert denied.status_code == 404, denied.text

    # ⚠️ 删掉源设备 ⇒ 同一个 id 现在**真的不存在**了。
    await db.delete(eq)
    await db.commit()

    missing = await strict_client.post(
        "/api/v1/equip-lib/settle",
        json={**_SETTLE_BODY, "source_equipment_id": str(eq.equipment_id)},
        headers=pc_headers,
    )
    assert missing.status_code == 404, missing.text
    assert missing.json()["code"] == denied.json()["code"]
    assert missing.json()["message"] == denied.json()["message"]


async def test_settle_with_granted_source_equipment_is_201(
    strict_client, db: AsyncSession, make_project, pc_headers, pc_user_id, grant_project,
) -> None:
    """⚠️ **正向对照**：源设备在**我被授权的项目**里 ⇒ ⇒ ⇒ **201**。

    ⚠️ 这一条是「**永远拒绝**」的解药 ⇒ ⇒ ⇒ 守卫若恒拒 ⇒ ⇒ ⇒ 立刻红。
    """
    pid, ws_id = await make_project()
    eq = await _seed_equipment(db, pid, ws_id)
    await grant_project(pc_user_id, pid, username=_PC_SUBJECT)

    r = await strict_client.post(
        "/api/v1/equip-lib/settle",
        json={**_SETTLE_BODY, "source_equipment_id": str(eq.equipment_id)},
        headers=pc_headers,
    )
    assert r.status_code == 201, r.text
    assert r.json()["category"] == "CATEGORY_6"


# ---------------------------------------------------------------------------
# G4 · GET /projects/{project_id}/imports/excel/template —— 此前**只判角色**
# ---------------------------------------------------------------------------


async def test_excel_template_ungranted_project_is_404(
    strict_client, make_project, designer_headers
) -> None:
    """⚠️ **无权项目 ⇒ 404**（此前任何登录用户都能下**任意项目**的模板）。"""
    pid, _ws_id = await make_project()

    r = await strict_client.get(
        f"/api/v1/projects/{pid}/imports/excel/template", headers=designer_headers
    )
    assert r.status_code == 404, r.text
    body = r.json()
    # ⚠️ 码 = `PROJECT_NOT_FOUND`（守卫**默认分支** · 2026-12-12 · §1.2）
    assert body["code"] == "PROJECT_NOT_FOUND"
    assert body["message"] == f"Project not found: {pid}"


async def test_excel_template_granted_project_is_200(
    strict_client, make_project, designer_headers, designer_user_id, grant_project,
) -> None:
    """⚠️ **正向对照**：有权 ⇒ ⇒ ⇒ **200**（模板真的下得到）。"""
    pid, _ws_id = await make_project()
    await grant_project(designer_user_id, pid, username=_DESIGNER_SUBJECT)

    r = await strict_client.get(
        f"/api/v1/projects/{pid}/imports/excel/template", headers=designer_headers
    )
    assert r.status_code == 200, r.text
    assert r.content  # 模板不是空的
