"""批 S2j —— TODO-271：`merkel_integral` 的**落库口径**（用户裁决 D1-A / D2-乙 / D3-甲）。

## 这批在守什么

裁决之前，`cooling_tower_results.merkel_integral` 是**客户端手填**的一列
⇒ ⇒ ⇒ 库里既没有**入参**（`t1_c` / `t2_c` / `ia_kj_kg` / `l_g_ratio`），
也没有**基准来源** ⇒ ⇒ ⇒ 事后没人能答
「这一行的 KaV/L 是拿哪组入参、哪个基准算出来的」。

⇒ **用户裁决（2026-12-10）**：

| 裁决点 | 选定 | 落地 |
|---|---|---|
| **D1** 落库形态 | **A · 加 4 列存入参** | `cooling_tower_results` 加 4 列 |
| **D2** 手填路径 | **乙 · 先算后填** | 服务端**重算 + 校验**（不一致 ⇒ **409**） |
| **D3** 基准来源 | **甲 · 一起落** | 两张表各加 `atmosphere_source` |

⇒ ⇒ ⇒ **落库的值 = 服务端重算值** ⇒ ⇒ ⇒ **客户端传值改不了它**。

## ⚠️ 本文件钉的七件事

1. **入参齐 ⇒ 服务端重算**（落库值 = 手算值）；
2. ⚠️ **客户端传 `merkel_integral=999` ⇒ 409 且**不落库；
3. 客户端传值与重算值**一致** ⇒ 接受（先算后填的正常路径）；
4. ⚠️ **只传 `merkel_integral` 不传入参 ⇒ 422**（无法校验 ⇒ 等于放行手填）；
5. **4 个入参落库**（行**自解释**）；
6. **`atmosphere_source` 落库**（PROJECT_BEDD / STANDARD 各一例 · 两张表）；
7. ⚠️ **PATCH 改了入参 ⇒ 重算**；PATCH 传冲突值 ⇒ 409。

## ⚠️ 变异自证（**测试侧观察点** · 不削弱任何控制）

第 8 条把 **服务端的重算函数**换成哨兵值 ⇒ ⇒ ⇒ 落库值跟着变
⇒ ⇒ ⇒ 证明落库值**来自服务端计算路径** ⇒ ⇒ ⇒ 而**不是**客户端传值。
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calc import CoolingTowerResult
from app.models.project import Project, Workspace
from app.services.cool_tower.cool_tower_persist_service import (
    CoolTowerMerkelMismatchError,
    CoolTowerPersistInputError,
    save_cool_tower_result,
    update_cool_tower_result,
)
from app.services.psychro.psychro_persist_service import save_psychro_result
from tests.merkel_inputs import MERKEL_INPUTS, MERKEL_KAV_L

pytestmark = pytest.mark.asyncio

#: ⚠️ 4 个入参 + 服务端重算值**收敛到一处**（`tests/merkel_inputs.py`）
#: ⇒ ⇒ ⇒ 别的测试文件（含老测试）也用同一组 ⇒ ⇒ ⇒ 改一处不会漏。
_MERKEL_INPUTS = MERKEL_INPUTS
_SERVER_KAV_L = MERKEL_KAV_L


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
            project_name="批 S2j Merkel 落库口径测试",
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


async def _cool_tower(session: AsyncSession, project: Project, **over):
    payload = over.pop("payload", None)
    if payload is None:
        payload = {"duty_kw": 100.0, **_MERKEL_INPUTS}
    return await save_cool_tower_result(
        session,
        project_id=project.project_id,
        workspace_id=project.workspace_id,
        tag_number=over.pop("tag_number", "CT-S2J-001"),
        standard_profile_code="CTI_ATC_105",
        calc_type=over.pop("calc_type", "MERKEL"),
        payload=payload,
    )


# ---------------------------------------------------------------------------
# 1. 入参齐 ⇒ 服务端重算
# ---------------------------------------------------------------------------


async def test_merkel_value_is_recomputed_server_side(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 落库的 `merkel_integral` = **服务端重算值**（不是客户端传的）。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    assert record.merkel_integral == pytest.approx(_SERVER_KAV_L, rel=1e-9)


# ---------------------------------------------------------------------------
# 2. 客户端传值改不了它（不一致 ⇒ 409 ⇒ 不落库）
# ---------------------------------------------------------------------------


async def test_client_merkel_value_cannot_override_the_server_value(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **验收口径**：客户端传 `merkel_integral=999` ⇒ 库里**不是** 999。

    ⇒ 这里更严：直接 **409** 且**一行都不落**（D2-乙「先算后填」⇒
    值必须**可复算**，否则等于放行手填）。
    """
    project = await make_project(pressure_kpa=None)
    with pytest.raises(CoolTowerMerkelMismatchError) as exc:
        await _cool_tower(
            db_session,
            project,
            payload={"duty_kw": 100.0, **_MERKEL_INPUTS, "merkel_integral": 999.0},
        )
    assert exc.value.status == 409
    assert exc.value.code == "COOL_TOWER_MERKEL_MISMATCH"

    rows = (
        await db_session.execute(
            select(CoolingTowerResult).where(
                CoolingTowerResult.project_id == project.project_id
            )
        )
    ).scalars().all()
    assert rows == [], f"409 之后不该落库，却落了 {len(rows)} 行"


# ---------------------------------------------------------------------------
# 3. 客户端传值**一致** ⇒ 接受
# ---------------------------------------------------------------------------


async def test_client_merkel_value_matching_the_server_is_accepted(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **正常路径**：前端先调 `POST /cool-tower/merkel` 拿到 `kav_l`
    ⇒ 再连 4 个入参一起提交 ⇒ 值一致 ⇒ 接受。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(
        db_session,
        project,
        payload={
            "duty_kw": 100.0,
            **_MERKEL_INPUTS,
            "merkel_integral": _SERVER_KAV_L,
        },
    )
    assert record.merkel_integral == pytest.approx(_SERVER_KAV_L, rel=1e-9)


# ---------------------------------------------------------------------------
# 4. 只传值不传入参 ⇒ 422
# ---------------------------------------------------------------------------


async def test_merkel_value_without_inputs_is_rejected(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **无法校验 ⇒ 不接受**（否则裁决 D2-乙 形同虚设）。"""
    project = await make_project(pressure_kpa=None)
    with pytest.raises(CoolTowerPersistInputError) as exc:
        await _cool_tower(
            db_session,
            project,
            payload={"duty_kw": 100.0, "merkel_integral": 0.9811},
        )
    assert exc.value.status == 422
    assert exc.value.code == "COOL_TOWER_MERKEL_INPUTS_INCOMPLETE"


# ---------------------------------------------------------------------------
# 5. 4 个入参落库（行**自解释**）
# ---------------------------------------------------------------------------


async def test_merkel_inputs_are_persisted(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 行**自带入参** ⇒ 事后能复算 ⇒ 能审计。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    assert record.merkel_t1_c == pytest.approx(40.0)
    assert record.merkel_t2_c == pytest.approx(30.0)
    assert record.merkel_ia_kj_kg == pytest.approx(80.0)
    assert record.merkel_l_g_ratio == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# 6. `atmosphere_source` 落库（两张表 · 两个来源）
# ---------------------------------------------------------------------------


async def test_atmosphere_source_is_stored_for_both_sources(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ 落库行**自带**基准来源（PROJECT_BEDD / STANDARD）。"""
    bedd_project = await make_project(pressure_kpa=90.0)
    standard_project = await make_project(pressure_kpa=None)

    ct_bedd = await _cool_tower(db_session, bedd_project, tag_number="CT-S2J-BEDD")
    ct_std = await _cool_tower(db_session, standard_project, tag_number="CT-S2J-STD")
    assert ct_bedd.atmosphere_source == "PROJECT_BEDD"
    assert ct_std.atmosphere_source == "STANDARD"

    ps_bedd = await save_psychro_result(
        db_session,
        project_id=bedd_project.project_id,
        workspace_id=bedd_project.workspace_id,
        tag_number="PS-S2J-BEDD",
        standard_profile_code="ASHRAE_FUND_2021",
        calc_type="SATURATION_W_CALC",
        payload={"saturation_w_kg_kg": 0.0123},
    )
    ps_std = await save_psychro_result(
        db_session,
        project_id=standard_project.project_id,
        workspace_id=standard_project.workspace_id,
        tag_number="PS-S2J-STD",
        standard_profile_code="ASHRAE_FUND_2021",
        calc_type="SATURATION_W_CALC",
        payload={"saturation_w_kg_kg": 0.0123},
    )
    assert ps_bedd.atmosphere_source == "PROJECT_BEDD"
    assert ps_std.atmosphere_source == "STANDARD"


# ---------------------------------------------------------------------------
# 7. PATCH 规则
# ---------------------------------------------------------------------------


async def test_patch_of_inputs_recomputes_the_merkel_value(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ **改了入参 ⇒ 重算**（否则行里的值与入参不自洽）。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    before = record.merkel_integral

    updated = await update_cool_tower_result(
        db_session,
        record_id=record.cooling_tower_id,
        project_id=project.project_id,
        payload={"merkel_t1_c": 50.0},
    )
    assert updated is not None
    assert updated.merkel_integral != before
    # 重算值 = 用新入参算出来的值（客户端没传值 ⇒ 服务端自己算）
    from app.services.cool_tower.merkel import MerkelInput, calc_merkel_kav_l

    expected = calc_merkel_kav_l(
        MerkelInput(
            t1_c=50.0,
            t2_c=30.0,
            ia_kj_kg=80.0,
            l_g_ratio=1.0,
            p_atm_pa=record.atmosphere_pa,
        )
    ).kav_l
    assert updated.merkel_integral == pytest.approx(expected, rel=1e-9)


async def test_patch_with_a_conflicting_merkel_value_is_rejected(
    db_session: AsyncSession, make_project
) -> None:
    """⚠️ PATCH 传 999 ⇒ 409（同 create 的口径）。"""
    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    with pytest.raises(CoolTowerMerkelMismatchError):
        await update_cool_tower_result(
            db_session,
            record_id=record.cooling_tower_id,
            project_id=project.project_id,
            payload={"merkel_integral": 999.0},
        )


# ---------------------------------------------------------------------------
# 8. ⚠️ 变异自证（**测试侧观察点**）
# ---------------------------------------------------------------------------


async def test_stored_value_comes_from_the_server_computation(
    db_session: AsyncSession, make_project, monkeypatch
) -> None:
    """⚠️ **变异自证**：把**服务端的重算函数**换成哨兵值
    ⇒ ⇒ ⇒ 落库值跟着变 ⇒ ⇒ ⇒ 证明落库值**来自服务端计算路径**
    ⇒ ⇒ ⇒ 而**不是**客户端传值。

    ⚠️ 这里变异的是**计算函数**（不是守卫）⇒ ⇒ ⇒ **不削弱任何授权控制**
    ⇒ ⇒ ⇒ 效果等价。
    """
    import app.services.cool_tower.cool_tower_persist_service as svc

    sentinel = 42.0

    def _fake_calc(_inp):
        from app.services.cool_tower.merkel import MerkelResult

        return MerkelResult(kav_l=sentinel)

    monkeypatch.setattr(svc, "calc_merkel_kav_l", _fake_calc)

    project = await make_project(pressure_kpa=None)
    record = await _cool_tower(db_session, project)
    assert record.merkel_integral == pytest.approx(sentinel, rel=1e-9)
