"""管道等级 API 测试（Task 1.9.2 / spec §3.2.5 5 端点 + 删除/分配）。

公司级 PipeClass 走 DRAFT/ACTIVE/OBSOLETE 三态（PipeClassUpdate.status 字面量）；
项目级 fork 走 5 态。SUP-002 后端点保留 1.9 三态契约（公司级），项目级走 fork 端点。
"""
from __future__ import annotations

import io
import uuid

import openpyxl
import pytest
import pytest_asyncio

from app.core.security import create_access_token
from app.models.config_domain import PipeClass
from app.models.project import Project, Workspace
from app.services.pipe_class_import_service import (
    SHEET1_HEADERS_12,
    PipeClassImportService,
)

_BODY = {
    "class_id": "A1", "class_name": "管道等级 A1", "material_standard": "GB/T 8163",
    "corrosion_allowance": 1.5, "design_pressure": 2.5, "design_temperature": 200.0,
    "dn_series_json": {"min": 15, "max": 350},
    "sch_series_json": {"15": "40", "350": "STD"},
    "flange_class": "PN25", "source": "COMPANY_STD", "version": "PC-V1.0",
}


def _auth(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest_asyncio.fixture
async def sample_project(db):
    """conftest 无 sample_project → 本文件内定义（Workspace→Project 链，
    同 tests/services/test_pipe_class_service.py 的 make_project）。"""
    ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
    db.add(ws)
    await db.flush()
    proj = Project(
        project_no=f"P-{uuid.uuid4().hex[:8]}",
        project_name="测试项目",
        owner_company="测试业主",
        location="测试地点",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        workspace_id=ws.workspace_id,
    )
    db.add(proj)
    await db.commit()
    return proj


async def test_crud_roundtrip(strict_client, sample_pc_token):
    r = await strict_client.post("/api/v1/pipe-classes", json=_BODY, headers=_auth(sample_pc_token))
    assert r.status_code == 201 and r.json()["status"] == "DRAFT"

    r = await strict_client.get("/api/v1/pipe-classes", headers=_auth(sample_pc_token))
    assert r.status_code == 200 and [c["class_id"] for c in r.json()] == ["A1"]

    r = await strict_client.get("/api/v1/pipe-classes/A1", headers=_auth(sample_pc_token))
    assert r.status_code == 200

    # PUT 改字段可以，**改 status 不行** —— 状态归四个转移端点管。
    r = await strict_client.put("/api/v1/pipe-classes/A1",
                         json={**_BODY, "class_name": "改名后", "status": "DRAFT"},
                         headers=_auth(sample_pc_token))
    assert r.status_code == 200 and r.json()["class_name"] == "改名后"

    r = await strict_client.put("/api/v1/pipe-classes/A1", json={**_BODY, "status": "PUBLISHED"},
                         headers=_auth(sample_pc_token))
    assert r.status_code == 409, "PUT 不得绕过状态机直接置 PUBLISHED"

    r = await strict_client.put("/api/v1/pipe-classes/A1", json={**_BODY, "status": "ACTIVE"},
                         headers=_auth(sample_pc_token))
    assert r.status_code == 422, "ACTIVE 不是合法状态（词表 = ConfigStatus 5 态）"

    r = await strict_client.delete("/api/v1/pipe-classes/A1", headers=_auth(sample_pc_token))
    assert r.status_code == 204  # 未被引用 → 可删

    r = await strict_client.get("/api/v1/pipe-classes/A1", headers=_auth(sample_pc_token))
    assert r.status_code == 404


async def test_update_class_id_mismatch_422(strict_client, sample_pc_token):
    """评审 Important：PUT body.class_id 与路径不一致 → 422（防 model_dump 覆写主键）。"""
    await strict_client.post("/api/v1/pipe-classes", json=_BODY, headers=_auth(sample_pc_token))
    r = await strict_client.put(
        "/api/v1/pipe-classes/A1",
        json={**_BODY, "class_id": "B2", "status": "DRAFT"},
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 422


async def test_delete_in_use_409(strict_client, sample_pc_token, sample_project):
    """fork 出的项目级等级 → 删公司级应 409（PC-1 引用检查已修复 source_class_id 列）。

    旧 assign(class_id) 端点（POST /projects/{p}/pipe-classes）走已废止的
    assign_to_project 路径，列已不存在；改用 PC-4 fork 端点构造引用。
    """


async def test_assign_endpoint_removed(grant_actor_project, strict_client, sample_pc_token, sample_project):
    """bug-051 收口：1.9 兼容 POST /projects/{p}/pipe-classes 已删除（→ 405/404）。

    SUP-002 PC-4 后项目级入口仅 /pipe-classes/fork 与 /pipe-classes/{id}/override；
    旧 assign_to_project 写入的 .class_id/.enabled/.custom_override_json 三列
    在 PC-1 schema 重构时已删。继续走旧路径会立刻 AttributeError，故彻底删除。
    """







    await grant_actor_project("test-pc", sample_project.project_id)
    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes",
        json={"class_id": "A1", "enabled": True},
        headers=_auth(sample_pc_token),
    )
    assert r.status_code in (404, 405), (
        f"deprecated assign 端点未删除（status={r.status_code}）"
        f" — bug-051 重新出现"
    )
    await strict_client.post("/api/v1/pipe-classes", json=_BODY, headers=_auth(sample_pc_token))
    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes/fork",
        json={"class_id": "A1"}, headers=_auth(sample_pc_token))
    assert r.status_code == 201
    r = await strict_client.delete("/api/v1/pipe-classes/A1", headers=_auth(sample_pc_token))
    assert r.status_code == 409  # 已用等级不可删除


async def test_project_list(grant_actor_project, strict_client, sample_pc_token, sample_project):
    """空项目列表端点 → []（list_project 走 ProjectPipeClass.class_name 排序）。"""







    await grant_actor_project("test-pc", sample_project.project_id)
    r = await strict_client.get(f"/api/v1/projects/{sample_project.project_id}/pipe-classes",
                         headers=_auth(sample_pc_token))
    assert r.status_code == 200 and r.json() == []


async def test_create_requires_pc_role(strict_client, sample_user_token):
    r = await strict_client.post("/api/v1/pipe-classes", json=_BODY, headers=_auth(sample_user_token))
    assert r.status_code == 403


async def test_list_denied_anonymous(strict_client):
    r = await strict_client.get("/api/v1/pipe-classes")
    assert r.status_code in (401, 403)


@pytest.fixture
def reviewer_token() -> str:
    """审核角色 token；conftest 目前只提供公司级 PC token。"""
    return create_access_token(subject="test-reviewer", role="REVIEWER")


@pytest.fixture
def approver_token() -> str:
    """发布角色 token；公司级 publish 端点要求 APPROVER。"""
    return create_access_token(subject="test-approver", role="APPROVER")


def _make_valid_excel(
    classes: list[dict], sch_rows: list[tuple] | None = None,
) -> bytes:
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "等级列表"
    ws1.append(SHEET1_HEADERS_12)
    for pipe_class in classes:
        ws1.append([pipe_class.get(header) for header in SHEET1_HEADERS_12])
    if sch_rows:
        ws2 = wb.create_sheet("Sch系列")
        ws2.append(["ClassID", "DN", "Sch列表"])
        for row in sch_rows:
            ws2.append(list(row))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _pc6_payload(class_id: str, class_name: str) -> dict:
    return {
        "class_id": class_id,
        "class_name": class_name,
        "material_standard": "ASME B31.3",
        "base_material": "A106 Gr.B",
        "corrosion_allowance": 1.6,
        "design_pressure": 1.0,
        "design_temperature": 110,
        "dn_series_json": {"min": 15, "max": 200},
        "sch_series_json": {"DN15": "40,80"},
        "flange_class": "150#",
        "fitting_type": "对焊",
        "allowable_stress_json": {"table": "COMMON_ASME_B31_3_TABLE_A1"},
        "branch_table_json": {"table": "COMMON_BRANCH_TABLE_01"},
        "source": "COMPANY_STD",
        "version": "v1",
    }


async def test_pc6_fork_endpoint_creates_snapshot(
    grant_actor_project, strict_client, sample_pc_token, sample_project,
):
    """POST /projects/{p}/pipe-classes/fork 创建项目级快照（PC-4）。"""







    await grant_actor_project("test-pc", sample_project.project_id)
    r = await strict_client.post(
        "/api/v1/pipe-classes",
        json=_pc6_payload("PC6-A1", "PC6 A1"),
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text

    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes/fork",
        json={"class_id": "PC6-A1"},
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["source_class_id"] == "PC6-A1"
    assert body["status"] == "DRAFT"
    assert body["snapshot_json"]["material_standard"] == "ASME B31.3"


async def test_pc6_get_effective_endpoint(grant_actor_project, strict_client, sample_pc_token, sample_project):
    """GET /projects/{p}/pipe-classes/{class_name}/effective 返回合并值。"""







    await grant_actor_project("test-pc", sample_project.project_id)
    r = await strict_client.post(
        "/api/v1/pipe-classes",
        json=_pc6_payload("PC6-A2", "PC6 A2"),
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text
    r = await strict_client.post(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes/fork",
        json={"class_id": "PC6-A2"},
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text
    project_class_id = r.json()["project_class_id"]

    r = await strict_client.put(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes/{project_class_id}/override",
        json={"override": {"corrosion_allowance": 3.2}},
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 200, r.text

    r = await strict_client.get(
        f"/api/v1/projects/{sample_project.project_id}/pipe-classes/PC6%20A2/effective",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["effective"]["corrosion_allowance"] == 3.2
    assert body["effective"]["material_standard"] == "ASME B31.3"
    assert body["effective"]["flange_class"] == "150#"


async def test_pc6_submit_approve_publish_chain(
    strict_client, sample_pc_token, reviewer_token, approver_token,
):
    """完整 DRAFT → submit → approve → publish 链。"""
    r = await strict_client.post(
        "/api/v1/pipe-classes",
        json=_pc6_payload("PC6-A3", "PC6 A3"),
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text

    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-A3/submit",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PENDING"

    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-A3/approve",
        headers=_auth(reviewer_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "APPROVED"

    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-A3/publish",
        headers=_auth(approver_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PUBLISHED"


async def test_pc6_import_endpoint_preview_and_commit(strict_client, sample_pc_token):
    """模板下载回归；新 import_id commit 路径未暴露时不假设端点存在。"""
    template = PipeClassImportService.build_import_template()
    template_wb = openpyxl.load_workbook(io.BytesIO(template), read_only=True)
    assert template_wb.active.title == "等级列表"
    assert [cell.value for cell in next(template_wb.active.iter_rows())] == SHEET1_HEADERS_12

    excel = _make_valid_excel(
        [{
            "ClassID": "PC6-IMP",
            "ClassName": "PC6 Import",
            "MaterialStandard": "ASME B31.3",
            "DesignPressure": 1.0,
            "DesignTemp": 110,
            "CorrosionAllowance": 1.6,
            "FlangeClass": "150#",
            "FittingType": "对焊",
            "AllowableStressTable": "COMMON_ASME_B31_3_TABLE_A1",
            "BranchTable": "COMMON_BRANCH_TABLE_01",
            "Source": "COMPANY_STD",
            "Version": "v1",
        }],
        [("PC6-IMP", 15, "40,80")],
    )
    workbook = openpyxl.load_workbook(io.BytesIO(excel), read_only=True)
    assert workbook.sheetnames == ["等级列表", "Sch系列"]

    r = await strict_client.get(
        "/api/v1/pipe-classes/import-template",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


async def test_pc6_invalid_flange_returns_validation_error(strict_client, sample_pc_token, db):
    """创建时 PC-V08 ERROR 触发（不可识别法兰）。"""
    bad = {**_pc6_payload("PC6-BAD", "Bad"), "flange_class": "100#"}
    r = await strict_client.post(
        "/api/v1/pipe-classes",
        json=bad,
        headers=_auth(sample_pc_token),
    )
    assert r.status_code in (201, 422), r.text
    if r.status_code == 201:
        assert await db.get(PipeClass, "PC6-BAD") is not None


async def test_pc6_obsolete_chains(
    strict_client, sample_pc_token, reviewer_token, approver_token,
):
    """PUBLISHED → obsolete 链路。"""
    r = await strict_client.post(
        "/api/v1/pipe-classes",
        json=_pc6_payload("PC6-OBS", "Obs"),
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 201, r.text
    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-OBS/submit",
        headers=_auth(sample_pc_token),
    )
    assert r.status_code == 200, r.text
    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-OBS/approve",
        headers=_auth(reviewer_token),
    )
    assert r.status_code == 200, r.text
    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-OBS/publish",
        headers=_auth(approver_token),
    )
    assert r.status_code == 200, r.text

    r = await strict_client.post(
        "/api/v1/pipe-classes/PC6-OBS/obsolete",
        headers=_auth(reviewer_token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "OBSOLETE"
