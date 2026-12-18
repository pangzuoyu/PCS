"""`POST /report/generate` 拦 `EQUIPMENT_LIST`（`TODO-309` · 批 2 Task 5）。

裁决原文（A1 ②）：「`POST /report/generate` 遇 `report_type="EQUIPMENT_LIST"`
⇒ **拦** ⇒ ⇒ ⇒ 设备一览表**只有发布端点一条路**」。

⇒ 设备一览表**不受理**普通报表生成请求 ⇒ ⇒ ⇒ 走
`POST /api/v1/equipment-list/publish`（那条路**先过四道发布闸**）。

## 闸位（两条，别改错）

① **项目访问守卫之前**？—— ❌ 不行 ⇒ ⇒ ⇒ 无权用户会从 404 变成 409
   ⇒ ⇒ ⇒ **既有错误码变了** ⇒ ⇒ ⇒ 契约不再零变化
   ⇒ ⇒ ⇒ 守卫**先**跑（无权 ⇒ 404）· 报告类型闸**后**跑（有权 + 设备一览表 ⇒ 409）。

② **建 PENDING 行之前**？—— ✅ 必须 ⇒ ⇒ ⇒ 否则白占一个队列槽位、
   留一行永远没人跑的 PENDING。

## 判据

- 409 + 码 `REPORT_EQUIPMENT_LIST_BLOCKED`
- **零** PENDING 行（闸在建行之前 ⇒ 库里一行都不该有）
- 其它 report_type ⇒ 202 照旧
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.report import ReportFile


def _auth(username: str, role: str = "PROCESS_CONTROLLER"):
    return {"Authorization": f"Bearer {create_access_token(subject=username, role=role)}"}


@pytest.fixture
def auth_pc():
    """工艺负责人 —— 报表的主要消费者。"""
    return _auth("test-pc")


@pytest.fixture
def fake_arq(monkeypatch):
    """假 ARQ pool —— 只为「其它类型照旧 202」那一条（拦的那条根本走不到 Redis）。"""
    import arq

    captured = {}

    class _Job:
        def __init__(self, job_id):
            self.job_id = job_id

    class _Pool:
        async def enqueue_job(self, fn, **kwargs):
            captured["fn"] = fn
            captured["kwargs"] = kwargs
            return _Job(kwargs.get("_job_id") or "job-abc")

        async def aclose(self):
            captured["closed"] = True

    async def _create_pool(settings):
        captured["settings"] = settings
        return _Pool()

    monkeypatch.setattr(arq, "create_pool", _create_pool)
    return captured


async def _post_generate(client, project_id, *, report_type, headers, output_format="pdf"):
    return await client.post(
        "/api/v1/report/generate",
        json={"report_type": report_type, "project_id": str(project_id),
              "record_ids": [], "output_format": output_format},
        headers=headers,
    )


# --- 拦截 -------------------------------------------------------------------


async def test_设备一览表_生成端点拒_409(
    grant_actor_project, strict_client, auth_pc, project_id
):
    """设备一览表走普通报表生成 ⇒ **409**（明确码，不是 400/404）。"""
    await grant_actor_project("test-pc", project_id)

    r = await _post_generate(strict_client, project_id,
                             report_type="EQUIPMENT_LIST", headers=auth_pc)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "REPORT_EQUIPMENT_LIST_BLOCKED", r.text


async def test_设备一览表_生成端点拒_零PENDING行(
    grant_actor_project, strict_client, auth_pc, project_id, db_session
):
    """⚠️ **零** PENDING 行 —— 闸在**建行之前** ⇒ ⇒ ⇒ 不占队列槽位、
    不留一行永远没人跑的 PENDING。"""
    await grant_actor_project("test-pc", project_id)

    r = await _post_generate(strict_client, project_id,
                             report_type="EQUIPMENT_LIST", headers=auth_pc)
    assert r.status_code == 409, r.text

    rows = (await db_session.execute(
        select(ReportFile).where(ReportFile.project_id == project_id)
    )).scalars().all()
    assert not rows, (
        f"拦下了却留下 {len(rows)} 行（{[x.status for x in rows]}）—— "
        "闸跑在建行之后 ⇒ 白占队列槽位 + 留半截行")


# --- 既有行为不受影响 -------------------------------------------------------


async def test_其它报表类型_照旧202(
    grant_actor_project, strict_client, auth_pc, project_id, fake_arq
):
    """⚠️ **只拦设备一览表** —— 其它 report_type 一行都不受影响。"""
    await grant_actor_project("test-pc", project_id)

    r = await _post_generate(strict_client, project_id,
                             report_type="PUMP_DATA_TABLE", headers=auth_pc)
    assert r.status_code == 202, r.text
    assert r.json()["task_id"]
    assert fake_arq["kwargs"]["report_type"] == "PUMP_DATA_TABLE"


async def test_设备一览表_无权用户仍404(
    strict_client, db_session, grant_project
):
    """⚠️ **闸位**：项目访问守卫**先**跑 ⇒ ⇒ ⇒ 无权用户拿 **404**
    （既有码不变）⇒ ⇒ ⇒ 不是 409。

    ⚠️ **这条是回归钉子**：把报告类型闸提到守卫前面 ⇒ 无权用户的错误码
    从 404 变成 409 ⇒ ⇒ ⇒ 契约零变化那条就破了。

    ⚠️ **正对照**（同一行、末尾）：授权用户 ⇒ ⇒ ⇒ **409** ⇒ ⇒ ⇒ 这一步
    证明「项目行**确实可见**」⇒ ⇒ ⇒ 否则正对照也会 404 ⇒ ⇒ ⇒ ⇒ 本条
    就成了「项目根本没建」的假绿。
    """
    from app.models.project import Project

    proj = Project(
        project_no=f"RPT-{uuid.uuid4().hex[:8]}",
        project_name="别人的项目",
        owner_company="X",
        location="X",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=uuid.uuid4(),
    )
    db_session.add(proj)
    await db_session.flush()

    r = await _post_generate(strict_client, proj.project_id,
                             report_type="EQUIPMENT_LIST",
                             headers=_auth("intruder", role="DESIGNER"))
    assert r.status_code == 404, (
        f"实得 {r.status_code}：{r.text} —— 无权用户的错误码必须是 404"
        "（既有码不变）⇒ ⇒ ⇒ 把报告类型闸提到项目守卫前面会让它变成 409")

    # --- 正对照：有权 ⇒ ⇒ ⇒ 409（证明项目可见 + 闸真的在跑）----------------
    from app.services.token_issuer import derive_user_id

    await grant_project(derive_user_id("test-pc"), proj.project_id, "DESIGNER")

    r2 = await _post_generate(strict_client, proj.project_id,
                              report_type="EQUIPMENT_LIST", headers=_auth("test-pc"))
    assert r2.status_code == 409, (
        f"实得 {r2.status_code}：{r2.text} —— 授权用户拿不到 409 ⇒ ⇒ ⇒ "
        "要么项目行不可见（那条 404 是「项目没建」的假绿）· 要么闸没跑")
