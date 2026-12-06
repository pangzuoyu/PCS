"""**真库专属**：`get_source_sign_statuses` 在**真 PG** 上的枚举语义。

## 为什么必须真 PG（而不是默认车道的内存 SQLite）

`pump_results.sign_status` 是 **PG 原生枚举**列
（`Enum(RecordSignStatus9, name="recordsignstatus", native_enum=True)`）：

- **PG** ⇒ 取出来是 **枚举成员**（`RecordSignStatus9.STALE`）；
- **SQLite** ⇒ 原生枚举降级成 VARCHAR ⇒ 取出来是 **裸字符串**（`'STALE'`）。

⇒ ⇒ ⇒ 这就是 **bug-116** 的形状（跨库 enum/str dual-format）⇒ ⇒ ⇒
`get_source_sign_statuses` 必须把两者**都**归一成裸值（过 `to_value()`）。

⚠️ **默认车道测不到这一点** —— 内存 SQLite 里它**永远是字符串**
⇒ ⇒ ⇒ 「PG 上取到枚举成员」这条分支**默认车道永远绿**（测的是另一条分支）
⇒ ⇒ ⇒ 只能**上真 PG**。

⚠️ 另有一条**反向**风险：`select(orm_cls.sign_status)` 在 PG 上返回枚举成员
⇒ ⇒ ⇒ 若代码忘了过 `to_value()`，前端拿到的会是 `"RecordSignStatus9.STALE"`
而不是 `"STALE"` ⇒ ⇒ ⇒ 前端的 `SYNCING_SOURCE_STATES.includes(...)` 永远不命中
⇒ ⇒ ⇒ **「同步中」标记永不出现**（而**没有任何报错**）。

## 车道归属

`_ONLY_PCS_TEST` = `lane_guards.pcs_test_only` ⇒ skipif（默认车道绝不碰真库）
+ `pcs_test` marker（`scripts/pytest_pcs_test.sh` 才选得到它）—— 两件事绑在一起。
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy import delete, update

from app.db.session import dispose_engines_async, get_async_session_factory
from app.models.calc import PumpResult
from app.models.enums import RecordSignStatus9
from app.models.project import Project, Workspace
from app.services.equip_list.source_resolver import get_source_sign_statuses
from tests.lane_guards import pcs_test_only

_ONLY_PCS_TEST = pcs_test_only(
    "真库专属用例（要真 PG 的原生枚举列）；跑法：bash scripts/pytest_pcs_test.sh"
)


@pytest_asyncio.fixture(autouse=True)
async def _reset_async_engine() -> AsyncIterator[None]:
    """每个用例 reset 全局 async engine（它绑定创建时的 event loop）。"""
    await dispose_engines_async()
    yield
    await dispose_engines_async()


@pytest_asyncio.fixture
async def pg_pump() -> AsyncIterator[dict]:
    """在**真 PG** 里造两条泵结果（一条 STALE、一条 CHECKED）。"""
    factory = get_async_session_factory()
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    stale_id = uuid.uuid4()
    checked_id = uuid.uuid4()

    async with factory() as session:
        session.add(
            Workspace(workspace_id=workspace_id, workspace_type="FORMAL", name="t")
        )
        await session.commit()
        session.add(
            Project(
                project_id=project_id,
                project_no=f"P-{project_id.hex[:8]}",
                project_name="t",
                owner_company="t",
                location="t",
                project_type="test",
                design_phase="BASIC",
                unit_system="SI",
                status="ACTIVE",
                workspace_id=workspace_id,
            )
        )
        await session.commit()
        await session.execute(
            update(Workspace)
            .where(Workspace.workspace_id == workspace_id)
            .values(project_id=project_id)
        )
        for pump_id, status in (
            (stale_id, RecordSignStatus9.STALE),
            (checked_id, RecordSignStatus9.CHECKED),
        ):
            session.add(
                PumpResult(
                    pump_id=pump_id,
                    project_id=project_id,
                    workspace_id=workspace_id,
                    tag_number=f"P-{pump_id.hex[:6]}",
                    sign_status=status,
                    approval_depth=2,
                    basic_info_json={},
                    fluid_properties_json={},
                    flow_rates_json={},
                    suction_calculation_json={},
                    discharge_calculation_json={},
                    differential_pressure_json={},
                    design_pressure_json={},
                    power_consumption_json={},
                )
            )
        await session.commit()

    yield {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "stale_id": stale_id,
        "checked_id": checked_id,
    }

    async with factory() as session:
        await session.execute(
            delete(PumpResult).where(PumpResult.pump_id.in_([stale_id, checked_id]))
        )
        await session.execute(
            update(Workspace)
            .where(Workspace.workspace_id == workspace_id)
            .values(project_id=None)
        )
        await session.execute(delete(Project).where(Project.project_id == project_id))
        await session.execute(
            delete(Workspace).where(Workspace.workspace_id == workspace_id)
        )
        await session.commit()


@_ONLY_PCS_TEST
async def test_source_sign_statuses_returns_bare_value_on_pg(pg_pump):
    """真 PG 上取回的 `sign_status` 必须是**裸字符串**（不是枚举 repr）。

    ⚠️ 断言用**裸值** `"STALE"` ⇒ ⇒ ⇒ 若忘了 `to_value()`，这里会得到
    `"RecordSignStatus9.STALE"` ⇒ ⇒ ⇒ 用例红（bug-2105：别把错值锁进基线）。
    """
    factory = get_async_session_factory()
    async with factory() as session:
        result = await get_source_sign_statuses(
            session,
            [("PUMP", pg_pump["stale_id"]), ("PUMP", pg_pump["checked_id"])],
        )

    assert result[("PUMP", pg_pump["stale_id"])] == "STALE"
    assert result[("PUMP", pg_pump["checked_id"])] == "CHECKED"
    # ⚠️ **不能**是枚举 repr —— 前端的词表比对靠裸值
    assert "RecordSignStatus9" not in result[("PUMP", pg_pump["stale_id"])]


@_ONLY_PCS_TEST
async def test_source_sign_statuses_missing_and_unsupported_on_pg(pg_pump):
    """真 PG 上：源行不存在 / 模块不支持 ⇒ **不进 dict**（调用方按「未知」处理）。"""
    factory = get_async_session_factory()
    async with factory() as session:
        result = await get_source_sign_statuses(
            session,
            [
                ("PUMP", uuid.uuid4()),  # 源行不存在
                ("PIPING", uuid.uuid4()),  # 模块不在 dispatch 表内
            ],
        )

    assert result == {}
