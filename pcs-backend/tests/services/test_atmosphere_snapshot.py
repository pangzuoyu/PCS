"""批 M · TODO-264：**基准大气压写入时钉死**（快照列 `atmosphere_pa`）。

## 为什么

批 L 把「基准大气压」接到**项目 BEDD 气压** ⇒ 但 BEDD **事后可改**
⇒ ⇒ ⇒ **历史存量 `streams.press`（MPaG 表压）的含义静默漂移**
（同一个数在改之前 / 之后代表不同的绝对压力）。

⇒ 批 M 选**候选 ①「写入时钉死基准」**：每行自带 `atmosphere_pa`
（该行 `press` 的基准）⇒ ⇒ ⇒ **事后改 BEDD 气压不再改动任何已落库行的含义**。

## 本文件锁住的性质

1. **写入即钉死**：`create` ⇒ 行上带当次用的基准；
2. **事后改 BEDD ⇒ 存量行含义不变**（这才是本批的**目的**）；
3. **存量行（`NULL`）⇒ 回落项目当前基准**（零行为变化）；
4. **`press` 变了才重钉**（没变 ⇒ 沿用 ⇒ 含义不变）；
5. **状态点继承父物流**（链内不出现两个基准）；
6. **出口物流继承源物流**；
7. **回填幂等**（`backfill_atmosphere_pa` 跑两次 ⇒ 第二次 0 行）；
8. **扁平键 ⇒ 显式告警**（遗留-2：不再静默回落）。

## ⚠️ 为什么「哈希」不是本批的担心

`streams` / `stream_state_points` 的 `record_hash` **恒为空串**
（无任何生产代码计算它）⇒ ⇒ ⇒ **加列不碰任何 hash / 基线 / 409 编辑锁**。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, Stream, Workspace
from app.schemas.stream import (
    StreamCreate,
    StreamStatePointCreate,
    StreamStatePointUpdate,
    StreamUpdate,
)
from app.services.atmosphere import (
    atmosphere_pa_from_bedd,
    backfill_atmosphere_pa,
    resolve_atmosphere_pa,
    row_atmosphere_pa,
)
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA
from app.services.stream_service import StreamService

#: 项目 BEDD 气压（**非标准** ⇒ 只有不同才能证明基准真被用上）。
PROJECT_ATMOSPHERE_KPA = 90.0
PROJECT_ATMOSPHERE_PA = PROJECT_ATMOSPHERE_KPA * 1000.0

#: 事后改成的另一个气压（证明「改 BEDD 不影响存量行」）。
CHANGED_ATMOSPHERE_KPA = 101.325


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def make_project(db: AsyncSession):
    """最小 Workspace + Project 工厂（可指定 BEDD 气压）。"""

    async def _make(*, bedd_pressure_kpa: float | None = PROJECT_ATMOSPHERE_KPA):
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="快照测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
            bedd_json=(
                None
                if bedd_pressure_kpa is None
                else {"meteorology": {"pressure": bedd_pressure_kpa}}
            ),
        )
        db.add(proj)
        await db.commit()
        return proj

    return _make


def _stream_payload(proj: Project, **kw) -> StreamCreate:
    base = dict(
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        stream_name=f"S-{uuid.uuid4().hex[:6]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL_ENTRY",
        temp=25.0,
        press=0.2,
        phase="LIQUID",
        mass_flow=1000.0,
    )
    base.update(kw)
    return StreamCreate(**base)


async def _set_bedd_pressure(db: AsyncSession, proj: Project, kpa: float) -> None:
    """把项目的 BEDD 气压改成 `kpa`（= 复现「事后可改」）。"""
    proj.bedd_json = {"meteorology": {"pressure": kpa}}
    await db.commit()


# ---------------------------------------------------------------------------
# ① 写入即钉死
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_pins_the_basis_at_write_time(db, make_project) -> None:
    """⚠️ **写入时钉死** ⇒ ⇒ ⇒ 行上带**当次用的**基准。"""
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    assert stream.atmosphere_pa == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_create_without_bedd_pins_standard_atmosphere(db, make_project) -> None:
    """⚠️ 项目没填 BEDD ⇒ ⇒ ⇒ 钉**标准大气压**（老项目行为不变）。"""
    proj = await make_project(bedd_pressure_kpa=None)
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    assert stream.atmosphere_pa == STANDARD_ATMOSPHERE_PA


# ---------------------------------------------------------------------------
# ② 事后改 BEDD ⇒ 存量行含义不变（**本批的目的**）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_changing_bedd_does_not_change_stored_rows_meaning(db, make_project) -> None:
    """⚠️ **核心行为**：改项目 BEDD 气压 ⇒ ⇒ ⇒ 已落库行的基准**不变**。

    ⇒ ⇒ ⇒ 那一行的 `press`（MPaG）**仍然表示同一个绝对压力**
    ⇒ ⇒ ⇒ 「历史含义静默漂移」这条缺陷被闭掉。
    """
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    pinned = stream.atmosphere_pa
    assert pinned == PROJECT_ATMOSPHERE_PA

    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    # 项目当前基准**已经变了**
    assert await resolve_atmosphere_pa(db, proj.project_id) == (
        CHANGED_ATMOSPHERE_KPA * 1000.0
    )
    # ⚠️ 但**行自带**的基准**没变** ⇒ ⇒ ⇒ 含义不变
    await db.refresh(stream)
    assert stream.atmosphere_pa == pinned
    assert row_atmosphere_pa(stream, 0.0) == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_legacy_row_without_pinned_basis_falls_back(db, make_project) -> None:
    """⚠️ **存量行**（`NULL`）⇒ ⇒ ⇒ 回落「项目当前基准」（零行为变化）。"""
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    # 模拟存量行：快照列是 NULL
    stream.atmosphere_pa = None
    await db.commit()

    assert row_atmosphere_pa(stream, PROJECT_ATMOSPHERE_PA) == PROJECT_ATMOSPHERE_PA
    assert row_atmosphere_pa(stream, 123.0) == 123.0


# ---------------------------------------------------------------------------
# ③ update：`press` 变了才重钉
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update_without_press_change_keeps_pinned_basis(db, make_project) -> None:
    """⚠️ 没改 `press` ⇒ ⇒ ⇒ **沿用**行自带基准 ⇒ ⇒ ⇒ 含义不变。"""
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    updated, _ = await StreamService.update(
        db, stream.stream_id, StreamUpdate(temp=30.0), actor=uuid.uuid4()
    )
    assert updated.atmosphere_pa == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_update_with_press_change_repins_basis(db, make_project) -> None:
    """⚠️ 改了 `press` ⇒ ⇒ ⇒ **重钉**为本次换算用的基准（当前项目基准）。

    ⇒ ⇒ ⇒ 新值按**当前**口径解释（不是旧基准）⇒ ⇒ ⇒ 行的含义不会
    在两次编辑之间**悄悄**变化。
    """
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    updated, _ = await StreamService.update(
        db, stream.stream_id, StreamUpdate(press=0.25), actor=uuid.uuid4()
    )
    assert updated.atmosphere_pa == CHANGED_ATMOSPHERE_KPA * 1000.0


# ---------------------------------------------------------------------------
# ④ 状态点：继承父物流（链内不出现两个基准）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_state_point_inherits_parent_stream_basis(db, make_project) -> None:
    """⚠️ 状态点**继承父物流**的基准 ⇒ ⇒ ⇒ 同一条链上不出现两个基准。

    ⚠️ 为什么重要：SIM-SV 系列冲突检测拿**绝对压力**比较父流与状态点
    ⇒ ⇒ ⇒ 两个基准 ⇒ 比较失去意义（假冲突 / 漏冲突）。
    """
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    # 事后改 BEDD ⇒ 项目当前基准变了 ⇒ 父物流仍是旧基准
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    sp, _ = await StreamService.create_state_point(
        db,
        stream.stream_id,
        StreamStatePointCreate(
            stream_id=stream.stream_id,
            state_label="SP-1",
            case_type="NORMAL",
            temp=25.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"7732-18-5": 1.0},
            source_type="MANUAL_ENTRY",
        ),
        actor=uuid.uuid4(),
    )
    assert sp.atmosphere_pa == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_state_point_press_change_follows_parent_stream(db, make_project) -> None:
    """⚠️ 状态点改了 `press` ⇒ ⇒ ⇒ 基准 = **父物流的**（不是项目当前的）。

    ⇒ ⇒ ⇒ 与父流同基准 ⇒ ⇒ ⇒ 冲突检测的比较仍然成立。
    """
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    sp, _ = await StreamService.create_state_point(
        db,
        stream.stream_id,
        StreamStatePointCreate(
            stream_id=stream.stream_id,
            state_label="SP-1",
            case_type="NORMAL",
            temp=25.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"7732-18-5": 1.0},
            source_type="MANUAL_ENTRY",
        ),
        actor=uuid.uuid4(),
    )
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    updated, _ = await StreamService.update_state_point(
        db, sp.state_point_id, StreamStatePointUpdate(press=0.3), actor=uuid.uuid4()
    )
    assert updated.atmosphere_pa == PROJECT_ATMOSPHERE_PA


# ---------------------------------------------------------------------------
# ⑤ 回填：幂等 + 冻结成项目当前基准
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_backfill_freezes_legacy_rows_and_is_idempotent(db, make_project) -> None:
    """⚠️ 回填把存量行**冻结**成项目当前基准 ⇒ ⇒ ⇒ **重复跑无害**。"""
    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    sp, _ = await StreamService.create_state_point(
        db,
        stream.stream_id,
        StreamStatePointCreate(
            stream_id=stream.stream_id,
            state_label="SP-1",
            case_type="NORMAL",
            temp=25.0,
            press=0.2,
            phase="LIQUID",
            mass_flow=1000.0,
            composition_json={"7732-18-5": 1.0},
            source_type="MANUAL_ENTRY",
        ),
        actor=uuid.uuid4(),
    )
    # 模拟存量行：两列都 NULL
    stream.atmosphere_pa = None
    sp.atmosphere_pa = None
    await db.commit()

    first = await backfill_atmosphere_pa(db)
    assert first == {"streams": 1, "state_points": 1}, first

    await db.refresh(stream)
    await db.refresh(sp)
    assert stream.atmosphere_pa == PROJECT_ATMOSPHERE_PA
    # ⚠️ 状态点**继承物流**的基准（不是各按项目算）
    assert sp.atmosphere_pa == PROJECT_ATMOSPHERE_PA

    # ⚠️ 幂等：再跑一次 ⇒ 0 行
    second = await backfill_atmosphere_pa(db)
    assert second == {"streams": 0, "state_points": 0}, second


# ---------------------------------------------------------------------------
# ⑥ 遗留-2：扁平键 ⇒ 显式告警（不再静默回落）
# ---------------------------------------------------------------------------


def test_flat_pressure_key_warns_instead_of_silently_falling_back(caplog) -> None:
    """⚠️ **扁平**键（模板输入形状）出现在 `bedd_json` 里 ⇒ ⇒ ⇒ **告警**。

    ⚠️ 回落值本身不变（仍 = 标准大气压 ⇒ 行为兼容）⇒ ⇒ ⇒ 本批只加**可见性**。
    """
    from app.services import atmosphere as atmosphere_module

    atmosphere_module._WARNED_FLAT_KEYS.clear()
    with caplog.at_level("WARNING", logger=atmosphere_module.logger.name):
        value = atmosphere_pa_from_bedd({"meteorology.pressure": 90.0})
    assert value == STANDARD_ATMOSPHERE_PA
    assert any(
        "meteorology.pressure" in rec.getMessage() for rec in caplog.records
    ), [r.getMessage() for r in caplog.records]


def test_nested_shape_does_not_warn(caplog) -> None:
    """⚠️ **嵌套**形状（`bedd_json` 的真形状）⇒ ⇒ ⇒ **不告警**。"""
    from app.services import atmosphere as atmosphere_module

    atmosphere_module._WARNED_FLAT_KEYS.clear()
    with caplog.at_level("WARNING", logger=atmosphere_module.logger.name):
        value = atmosphere_pa_from_bedd({"meteorology": {"pressure": 90.0}})
    assert value == PROJECT_ATMOSPHERE_PA
    assert not caplog.records, [r.message for r in caplog.records]


# ---------------------------------------------------------------------------
# ⑦ 出口物流：继承源物流的基准（链内不出现两个基准）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_outlet_stream_inherits_source_basis(db, make_project) -> None:
    """⚠️ 出口物流**继承源物流**的基准 ⇒ ⇒ ⇒ 链内两个基准 ⇒ 口径错位。"""
    from app.services.outlet_stream import create_outlet_stream

    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    outlet = await create_outlet_stream(
        db,
        source_stream_id=stream.stream_id,
        calc_type="FLASH",
        source_type="FLASH_CALCULATED",
        properties={},
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
    )
    assert outlet.atmosphere_pa == PROJECT_ATMOSPHERE_PA


# ---------------------------------------------------------------------------
# ⑧ 导入：预览条目自带基准 ⇒ 提交按**预览时的基准**落库
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_import_commit_uses_the_preview_time_basis(db, make_project) -> None:
    """⚠️ **预览↔提交竞态**：预览之后改了 BEDD 气压 ⇒ ⇒ ⇒ 落库仍按**预览基准**。

    ⇒ ⇒ ⇒ 「预览看到的绝对压力」= 「落库后的绝对压力」⇒ ⇒ ⇒ 同一件事。
    """
    from app.services.import_service import ImportService

    proj = await make_project()
    entries = [
        {
            "stream_name": f"S-IMP-{i}",
            "case_type": "NORMAL",
            "data_mode": "CHEMICAL",
            "source_type": "MANUAL_ENTRY",
            "mass_flow": 1000.0,
            "temp": 25.0,
            "press": 0.2,
            "phase": "LIQUID",
            "atmosphere_pa": PROJECT_ATMOSPHERE_PA,
        }
        for i in range(2)
    ]
    # ⚠️ 预览之后改 BEDD 气压（= 竞态）
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    result = await ImportService.commit_excel(
        db,
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        preview_streams=entries,
        actor=uuid.uuid4(),
    )
    assert result["committed_count"] == 2, result

    rows = (
        await db.execute(
            select(Stream).where(Stream.project_id == proj.project_id)
        )
    ).scalars().all()
    assert len(rows) == 2
    for row in rows:
        assert row.atmosphere_pa == PROJECT_ATMOSPHERE_PA


@pytest.mark.asyncio
async def test_import_entry_basis_is_filtered_out_of_the_payload(db, make_project) -> None:
    """⚠️ 预览私有字段 `atmosphere_pa` ⇒ ⇒ ⇒ **不进** `StreamCreate`（否则 422）。"""
    from app.services.import_service import _entry_to_stream_create

    proj = await make_project()
    entry = {
        "stream_name": "S-IMP-X",
        "case_type": "NORMAL",
        "data_mode": "CHEMICAL",
        "source_type": "MANUAL_ENTRY",
        "mass_flow": 1000.0,
        "temp": 25.0,
        "press": 0.2,
        "phase": "LIQUID",
        "atmosphere_pa": PROJECT_ATMOSPHERE_PA,
    }
    payload = _entry_to_stream_create(
        entry, project_id=proj.project_id, workspace_id=proj.workspace_id
    )
    assert not hasattr(payload, "atmosphere_pa")


# ---------------------------------------------------------------------------
# ⑨ 管道链：链内基准 = **源物流**的基准
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_pipe_chain_basis_follows_the_source_stream(db, make_project) -> None:
    """⚠️ 链内的表压列必须与**源流的 `press` 同基准** ⇒ ⇒ ⇒ 链内两个基准 = 口径错位。

    ⇒ 源流自带基准（旧）· 项目当前基准（新）⇒ ⇒ ⇒ 链必须用**旧的**。
    """
    from app.models.config_domain import PipeClass
    from app.services.pipe.pipe_chain_persist import persist_pipe_chain_result
    from app.services.pipe.pipe_chain_service import (
        PipeChainInput,
        PipeSegmentInput,
        calc_chain,
    )

    proj = await make_project()
    stream, _ = await StreamService.create(
        db, _stream_payload(proj), actor=uuid.uuid4()
    )
    # 链落库要 FK 到 pipe_classes（persist 硬编码 'CS-STD'）
    db.add(
        PipeClass(
            class_id="CS-STD",
            class_name="Carbon Steel Standard",
            material_standard="ASME B36.10",
            base_material="A106-B",
            corrosion_allowance=1.5,
            design_pressure=2.5,
            design_temperature=200.0,
            allowable_stress_json={},
            dn_series_json={"min": 15, "max": 600},
            sch_series_json=["STD", "40", "XS"],
            flange_class="PN25",
            source="COMPANY_STD",
            version="v1",
            status="PUBLISHED",
        )
    )
    await db.commit()

    # ⚠️ 事后改 BEDD ⇒ 项目当前基准变了 ⇒ 源流仍是旧基准
    await _set_bedd_pressure(db, proj, CHANGED_ATMOSPHERE_KPA)

    inp = PipeChainInput(
        project_id=proj.project_id,
        workspace_id=proj.workspace_id,
        source_stream_id=stream.stream_id,
        tag_number="pipe-m-001",
        segments=[
            PipeSegmentInput(
                fluid_phase="LIQUID",
                mass_flow_kg_s=1.0,
                density_kg_m3=800.0,
                viscosity_pa_s=0.001,
                pipe_diameter_m=0.05,
                pipe_roughness_m=0.000045,
                length_m=10.0,
            )
        ],
        inlet_pressure_pa=200_000.0,
    )
    res = calc_chain(inp)

    _row, outlet = await persist_pipe_chain_result(db, inp, res)
    assert outlet.atmosphere_pa == PROJECT_ATMOSPHERE_PA
