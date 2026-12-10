"""批 S2j —— TODO-271：`atmosphere_source` 的**回填口径**（幂等 + 哈希兜底）。

## 这批在守什么

迁移 `p10_016` 给 `psychro_results` / `cooling_tower_results` 加了
`atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ **新写入的行**
自带来源 ⇒ ⇒ ⇒ **存量行**是 `NULL` ⇒ ⇒ ⇒ 要靠脚本补齐。

⇒ ⇒ ⇒ 两条断言：

1. ⚠️ **NULL 行补齐成「项目当前来源」** + **重算 `record_hash`**；
2. ⚠️ **重复跑无害**（幂等）。

## ⚠️ 为什么必须重算 `record_hash`

`compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒ 存量行的
哈希载荷变了 ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED 会**误报**
`hash_changed` ⇒ ⇒ ⇒ 回填函数里必须一并重算。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Workspace
from app.services.atmosphere import backfill_calc_results_atmosphere_source
from app.services.calc_lineage import compute_record_hash
from app.services.cool_tower.cool_tower_persist_service import (
    save_cool_tower_result,
)
from app.services.psychro.psychro_persist_service import save_psychro_result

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
            project_name="批 S2j 基准来源回填测试",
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


async def test_backfill_fills_source_and_recomputes_hash(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ NULL 行补齐成**项目当前来源** + **重算 record_hash**。"""
    bedd_project = await make_project(pressure_kpa=90.0)
    std_project = await make_project(pressure_kpa=None)

    ps = await save_psychro_result(
        db_session,
        project_id=bedd_project.project_id,
        workspace_id=bedd_project.workspace_id,
        tag_number="PS-S2J-BF",
        standard_profile_code="ASHRAE_FUND_2021",
        calc_type="SATURATION_W_CALC",
        payload={"saturation_w_kg_kg": 0.0123},
    )
    ct = await save_cool_tower_result(
        db_session,
        project_id=std_project.project_id,
        workspace_id=std_project.workspace_id,
        tag_number="CT-S2J-BF",
        standard_profile_code="CTI_ATC_105",
        calc_type="MERKEL",
        payload={"duty_kw": 100.0},
    )
    # 模拟「存量行」：来源列空 + 哈希是加列**之前**算的（过期）
    ps.atmosphere_source = None
    ct.atmosphere_source = None
    ps.record_hash = "deadbeefdeadbeef"
    ct.record_hash = "deadbeefdeadbeef"
    await db_session.commit()

    result = await backfill_calc_results_atmosphere_source(db_session)
    assert result["psychro_results"] == 1
    assert result["cooling_tower_results"] == 1
    assert result["psychro_results_hashes"] >= 1
    assert result["cooling_tower_results_hashes"] >= 1

    await db_session.refresh(ps)
    await db_session.refresh(ct)
    assert ps.atmosphere_source == "PROJECT_BEDD"
    assert ct.atmosphere_source == "STANDARD"
    assert ps.record_hash != "deadbeefdeadbeef"
    assert ps.record_hash == compute_record_hash(ps)
    assert ct.record_hash == compute_record_hash(ct)


async def test_backfill_is_idempotent(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **重复跑无害**（只填 NULL ⇒ 第二次填 0 行）。"""
    project = await make_project(pressure_kpa=90.0)
    ps = await save_psychro_result(
        db_session,
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        tag_number="PS-S2J-IDEM",
        standard_profile_code="ASHRAE_FUND_2021",
        calc_type="SATURATION_W_CALC",
        payload={"saturation_w_kg_kg": 0.0123},
    )
    ps.atmosphere_source = None
    await db_session.commit()

    first = await backfill_calc_results_atmosphere_source(db_session)
    second = await backfill_calc_results_atmosphere_source(db_session)
    assert first["psychro_results"] == 1
    assert second["psychro_results"] == 0


async def test_backfill_reports_unrecomputable_merkel_rows(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 存量行的 `merkel_integral` **没有入参 ⇒ 复算不了** ⇒ ⇒ ⇒ 报告它。

    ⇒ ⇒ ⇒ 这是**已知的口径差**（与批 M / 批 Q 同族）⇒ ⇒ ⇒ 不是缺陷，
    但**不许悄悄吞掉** ⇒ ⇒ ⇒ 必须出现在回填报告里。
    """
    project = await make_project(pressure_kpa=None)
    ct = await save_cool_tower_result(
        db_session,
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        tag_number="CT-S2J-LEGACY",
        standard_profile_code="CTI_ATC_105",
        calc_type="MERKEL",
        payload={"duty_kw": 100.0},
    )
    # 模拟「加列之前的老行」：有值、无入参
    ct.merkel_integral = 0.9811
    ct.merkel_t1_c = None
    ct.atmosphere_source = None
    await db_session.commit()

    result = await backfill_calc_results_atmosphere_source(db_session)
    assert result["merkel_integral_unrecomputable"] == 1
