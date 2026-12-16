"""批 Q · TODO-269 —— 计算结果表写入时**服务端钉死**基准大气压。

## 为什么有本文件

批 M 给 `streams` / `stream_state_points` 加了**快照列 `atmosphere_pa`**
（迁移 `p10_014`）⇒ ⇒ ⇒ **写入时钉死基准** ⇒ ⇒ ⇒ 事后改项目 BEDD 气压
**不再让历史行含义静默漂移**。

但 `psychro_results` / `cooling_tower_results`（**P6-2 Task 18 的结果表**）
**没有**这一列 ⇒ ⇒ ⇒ 同一项目改 BEDD 气压前后算出来的两行**基准不同**
⇒ ⇒ ⇒ 行**不自解释**。

⇒ 批 Q 给两张表**同批**加列（迁移 `p10_015`）⇒ ⇒ ⇒ 写入路径
**服务端钉死**（用户裁决「钉的值取服务端」）。

## 本文件钉六件事

1. **项目 BEDD ⇒ 钉项目基准**（两张表各一例）；
2. **项目无 BEDD 气压 ⇒ 钉标准大气压**（两张表各一例）；
3. ⚠️ **客户端传值一律忽略**（`payload` 里塞 `atmosphere_pa` ⇒ 无效）
   —— 请求体**没有**这个字段 ⇒ **无伪造面**；
4. ⚠️ **PATCH 不重钉**（溯源字段 create-only ⇒ 与 `coolprop_version` /
   `standard_profile_code` 同待遇）⇒ ⇒ ⇒ 行自解释；
5. **响应回显** `atmosphere_pa`（契约层可审计）；
6. **回填脚本口径**：NULL 行冻结成**项目当前基准** + **重算 record_hash**
   （加列 ⇒ 存量行哈希过期 ⇒ 不重算会误报 `hash_changed`）。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Workspace
from app.services.atmosphere import backfill_calc_results_atmosphere_pa
from app.services.calc_lineage import compute_record_hash
from app.services.cool_tower.cool_tower_persist_service import (
    save_cool_tower_result,
    update_cool_tower_result,
)
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA
from app.services.psychro.psychro_persist_service import (
    save_psychro_result,
    update_psychro_result,
)
from tests.merkel_inputs import MERKEL_INPUTS

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def make_project(db_session: AsyncSession):
    """造一条**真**项目行（`bedd_json` 形状 = 嵌套 · 批 L 口径）。"""

    async def _make(*, pressure_kpa: float | None) -> Project:
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db_session.add(ws)
        await db_session.flush()
        bedd = (
            {"meteorology": {"pressure": pressure_kpa}}
            if pressure_kpa is not None
            else None
        )
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="批 Q 基准钉死测试",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            bedd_json=bedd,
        )
        db_session.add(proj)
        await db_session.commit()
        return proj

    return _make


async def _psychro(session: AsyncSession, project: Project, **over):
    payload = over.pop("payload", {"saturation_w_kg_kg": 0.0123})
    return await save_psychro_result(
        session,
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        tag_number=over.pop("tag_number", "PSY-Q-001"),
        standard_profile_code="ASHRAE_FUND_2021",
        calc_type=over.pop("calc_type", "SATURATION_W_CALC"),
        payload=payload,
    )


async def _cool_tower(session: AsyncSession, project: Project, **over):
    payload = over.pop("payload", {"duty_kw": 100.0})
    return await save_cool_tower_result(
        session,
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        tag_number=over.pop("tag_number", "CT-Q-001"),
        standard_profile_code="CTI_ATC_105",
        calc_type=over.pop("calc_type", "MERKEL"),
        payload=payload,
    )


# ---------------------------------------------------------------------------
# 1 + 2. 钉什么值（两表各两例）
# ---------------------------------------------------------------------------


async def test_psychro_create_pins_project_bedd_basis(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 项目 BEDD 气压 90 kPa ⇒ 钉 90000 Pa。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _psychro(db_session, project)
    assert record.atmosphere_pa == pytest.approx(90000.0)


async def test_psychro_create_without_bedd_falls_back_to_standard(
    db_session: AsyncSession, make_project
) -> None:
    """项目**没有** BEDD 气压 ⇒ 钉标准大气压（不是 NULL、不是项目猜的值）。"""
    project = await make_project(pressure_kpa=None)
    record = await _psychro(db_session, project)
    assert record.atmosphere_pa == pytest.approx(STANDARD_ATMOSPHERE_PA)


async def test_cool_tower_create_pins_project_bedd_basis(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 冷却塔表**同批**钉（两张表口径必须一致 ⇒ 否则同项目两个基准）。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _cool_tower(db_session, project)
    assert record.atmosphere_pa == pytest.approx(90000.0)


async def test_cool_tower_create_without_bedd_falls_back_to_standard(
    db_session: AsyncSession, make_project
) -> None:
    """冷却塔表：项目无 BEDD 气压 ⇒ 钉标准大气压。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    assert record.atmosphere_pa == pytest.approx(STANDARD_ATMOSPHERE_PA)


# ---------------------------------------------------------------------------
# 3. ⚠️ 客户端传值一律忽略
# ---------------------------------------------------------------------------


async def test_psychro_client_supplied_atmosphere_pa_is_ignored(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ payload 里塞 `atmosphere_pa` ⇒ **无效**（服务端钉的值说了算）。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _psychro(
        db_session,
        project,
        payload={"saturation_w_kg_kg": 0.0123, "atmosphere_pa": 12345.0},
    )
    assert record.atmosphere_pa == pytest.approx(90000.0)
    assert record.atmosphere_pa != pytest.approx(12345.0)


async def test_cool_tower_client_supplied_atmosphere_pa_is_ignored(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 冷却塔表：payload 里塞 `atmosphere_pa` ⇒ **无效**。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _cool_tower(
        db_session,
        project,
        payload={"duty_kw": 100.0, "atmosphere_pa": 12345.0},
    )
    assert record.atmosphere_pa == pytest.approx(90000.0)
    assert record.atmosphere_pa != pytest.approx(12345.0)


# ---------------------------------------------------------------------------
# 4. ⚠️ PATCH 不重钉
# ---------------------------------------------------------------------------


async def test_psychro_patch_does_not_change_atmosphere_pa(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ PATCH **不改**基准（溯源字段 create-only ⇒ 行自解释）。

    ⇒ ⇒ ⇒ 且 PATCH payload 里带 `atmosphere_pa` 也**无效**。
    """
    project = await make_project(pressure_kpa=90.0)
    record = await _psychro(db_session, project)
    updated = await update_psychro_result(
        db_session,
        record_id=record.psychro_id,
        payload={"saturation_w_kg_kg": 0.02, "atmosphere_pa": 12345.0},
        project_id=project.project_id,
    )
    assert updated is not None
    assert updated.atmosphere_pa == pytest.approx(90000.0)


async def test_cool_tower_patch_does_not_change_atmosphere_pa(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 冷却塔表：PATCH 不改基准。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _cool_tower(db_session, project)
    updated = await update_cool_tower_result(
        db_session,
        record_id=record.cooling_tower_id,
        payload={"duty_kw": 120.0, "atmosphere_pa": 12345.0},
        project_id=project.project_id,
    )
    assert updated is not None
    assert updated.atmosphere_pa == pytest.approx(90000.0)


# ---------------------------------------------------------------------------
# 5. 响应回显（契约层可审计）
# ---------------------------------------------------------------------------


async def test_psychro_response_exposes_atmosphere_pa(
    strict_client, db_session: AsyncSession, make_project, sample_user_token,
    grant_actor_project,
) -> None:
    """⚠️ 响应**回显**该列 ⇒ 「每行自解释」在契约层可审计。"""
    project = await make_project(pressure_kpa=90.0)
    # ⚠️ `strict_client` **不补授权** ⇒ ⇒ ⇒ 必须显式给「请求方」授权
    await grant_actor_project("test-user", project.project_id)
    r = await strict_client.post(
        "/api/v1/psychro/results",
        json={
            "project_id": str(project.project_id),
            "workspace_id": str(project.workspace_id),
            "tag_number": "PSY-Q-API",
            "standard_profile_code": "ASHRAE_FUND_2021",
            "calc_type": "SATURATION_W_CALC",
            "saturation_w_kg_kg": 0.0123,
        },
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(90000.0)


async def test_cool_tower_response_exposes_atmosphere_pa(
    strict_client, db_session: AsyncSession, make_project, sample_user_token,
    grant_actor_project,
) -> None:
    """⚠️ 冷却塔响应同样回显。"""
    project = await make_project(pressure_kpa=90.0)
    # ⚠️ `strict_client` **不补授权** ⇒ ⇒ ⇒ 必须显式给「请求方」授权
    await grant_actor_project("test-user", project.project_id)
    r = await strict_client.post(
        "/api/v1/cool-tower/results",
        json={
            "project_id": str(project.project_id),
            "workspace_id": str(project.workspace_id),
            "tag_number": "CT-Q-API",
            "standard_profile_code": "CTI_ATC_105",
            "calc_type": "MERKEL",
            "duty_kw": 100.0,
            # ⚠️ **批 S2j · TODO-271**（裁决 D2-乙）：`merkel_integral` 与 4 个
            # 入参**成组**提交 ⇒ ⇒ ⇒ 服务端才能重算 + 校验 ⇒ 缺一 ⇒ 422。
            **MERKEL_INPUTS,
        },
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["atmosphere_pa"] == pytest.approx(90000.0)


# ---------------------------------------------------------------------------
# 6. 回填口径（脚本的落库逻辑）
# ---------------------------------------------------------------------------


async def test_backfill_fills_null_rows_and_recomputes_hash(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ NULL 行冻结成**项目当前基准** + **重算 record_hash**。

    ⇒ ⇒ ⇒ 「加列 ⇒ 存量行哈希过期」这个坑被填平（否则首次 STALE_RESOLVED
    ⇒ ⇒ ⇒ 误报 `hash_changed`）。
    """
    project = await make_project(pressure_kpa=90.0)
    record = await _psychro(db_session, project)
    # 模拟「存量行」：快照列空 + 哈希是加列**之前**算的（过期）
    record.atmosphere_pa = None
    record.record_hash = "deadbeefdeadbeef"
    await db_session.commit()

    result = await backfill_calc_results_atmosphere_pa(db_session)
    assert result["psychro_results"] == 1
    assert result["psychro_results_hashes"] >= 1

    await db_session.refresh(record)
    assert record.atmosphere_pa == pytest.approx(90000.0)
    assert record.record_hash != "deadbeefdeadbeef"
    assert record.record_hash == compute_record_hash(record)


async def test_backfill_is_idempotent(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **重复跑无害**（只填 NULL ⇒ 第二次填 0 行）。"""
    project = await make_project(pressure_kpa=90.0)
    record = await _psychro(db_session, project)
    record.atmosphere_pa = None
    await db_session.commit()

    first = await backfill_calc_results_atmosphere_pa(db_session)
    second = await backfill_calc_results_atmosphere_pa(db_session)
    assert first["psychro_results"] == 1
    assert second["psychro_results"] == 0
