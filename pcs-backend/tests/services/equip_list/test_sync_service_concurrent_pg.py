"""**真 PG 车道专属**：并发 `sync_from_source` 同 tag ⇒ advisory lock 串行化。

## 为什么单独一个文件（2026-12-06 · TODO-032 收尾）

原来的用例挂在 `test_sync_service.py` 里，用的是 `db_engine` / `db_session`
⇒ ⇒ 那是 **SQLite 内存库**（`tests/conftest.py` 的 `db_engine` 写死
`sqlite+aiosqlite:///:memory:` ⇒ ⇒ **任何车道里都是 SQLite**）
⇒ ⇒ 结构上跑不了 `pg_advisory_xact_lock`
⇒ ⇒ 而且它**没有** `pcs_test` marker ⇒ ⇒ **任何车道都收集不到它**
⇒ ⇒ 「收集得到但永远 skip」的死用例。

⇒ ⇒ 现在：**真 PG session 对**（`get_async_session_factory()` ⇒ asyncpg
⇒ ⇒ **两个独立连接**）+ **真 PG 里的 setup 行**（不是 SQLite 里的）
⇒ ⇒ 用例真的在两个连接上竞争同一个 advisory lock key。

## 车道归属

`_ONLY_PCS_TEST` = `lane_guards.pcs_test_only` ⇒ ⇒ 两件事绑在一起：

- **skipif**（安全闸）：当前 `DATABASE_URL` 的库名不是 `pcs_test`
  ⇒ ⇒ 跳过 ⇒ ⇒ **默认车道（库名 = `pcs`）绝不碰真库**；
- **`pcs_test` marker**（可达性）：`scripts/pytest_pcs_test.sh` 靠它选中
  ⇒ ⇒ 否则仍然是「收集得到但永远 skip」。

⚠️ 本车道的 fail-closed ③ **不许出现 skip** ⇒ ⇒ 用例在车道里必须**真跑**。
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import delete, select, text, update

from app.db.session import dispose_engines_async, get_async_session_factory
from app.models.calc import PumpResult
from app.models.enums import RecordSignStatus9
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, Workspace
from app.services.advisory_lock import acquire_equip_list_lock
from app.services.equip_list.sync_service import sync_from_source
from tests.lane_guards import pcs_test_only

_ONLY_PCS_TEST = pcs_test_only(
    "真库专属用例（要真 PG 的 advisory lock）；跑法：bash scripts/pytest_pcs_test.sh"
)


@pytest_asyncio.fixture(autouse=True)
async def _reset_async_engine() -> AsyncIterator[None]:
    """每个用例 reset 全局 async engine（它绑定创建时的 event loop）。

    `get_async_session_factory()` 是模块级单例 ⇒ ⇒ pytest-asyncio 默认
    **function 级** loop ⇒ ⇒ 跨用例复用会触发 "Event loop is closed"。
    """
    await dispose_engines_async()
    yield
    await dispose_engines_async()


@pytest_asyncio.fixture
async def pg_sync_setup() -> AsyncIterator[dict]:
    """在**真 PG** 里造「一条 CHECKED 的泵结果」+ 用例后清理干净。

    ⚠️ **插入顺序有讲究**：`workspaces` ↔ `projects` 是**互相引用**的两个
    外键（`workspaces.project_id` → `projects`；`projects.workspace_id` →
    `workspaces`）⇒ ⇒ 在 PG 里两条都是**立即检查**（非 deferrable）
    ⇒ ⇒ 且 `projects.workspace_id` **NOT NULL**、`workspaces.project_id` 可空
    ⇒ ⇒ 只能：先插 workspace（`project_id` 留空）⇒ ⇒ 再插 project
    ⇒ ⇒ 最后回填 `workspaces.project_id`。

    ⚠️ **不能**复用 `test_sync_service.py` 的 `pws_setup` —— 它写进 SQLite
    ⇒ ⇒ PG 的 session **看不见** ⇒ ⇒ 源记录查不到 ⇒ ⇒ 用例必然红。
    """
    factory = get_async_session_factory()
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    pump_id = uuid.uuid4()

    async with factory() as session:
        session.add(
            Workspace(
                workspace_id=workspace_id,
                workspace_type="FORMAL",
                name="t",
            )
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
        session.add(
            EquipmentTypeCode(
                project_id=project_id,
                type_code="P",
                equipment_description="Pump",
                category="ROTATING",
            )
        )
        session.add(
            PumpResult(
                pump_id=pump_id,
                project_id=project_id,
                workspace_id=workspace_id,
                tag_number="P-1001",
                sign_status=RecordSignStatus9.CHECKED,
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
        "pump_id": pump_id,
    }

    # ⇒ ⇒ 收尾清理（否则 pcs_test 库里会攒垃圾）
    async with factory() as session:
        await session.execute(
            delete(EquipmentList).where(EquipmentList.project_id == project_id)
        )
        await session.execute(
            delete(PumpResult).where(PumpResult.pump_id == pump_id)
        )
        await session.execute(
            delete(EquipmentTypeCode).where(
                EquipmentTypeCode.project_id == project_id
            )
        )
        # ⚠️ **`workspaces` ↔ `projects` 互相引用** ⇒ ⇒ 两个 FK 都是立即检查
        #    ⇒ ⇒ 谁先删都会撞对方的 FK ⇒ ⇒ 必须**先把弱的那侧摘掉**：
        #    `workspaces.project_id` 可空 ⇒ ⇒ 置 NULL ⇒ ⇒ 再删 project
        #    （删 project 不违反 `projects.workspace_id` ⇒ 引用行本身没了）
        #    ⇒ ⇒ 最后删 workspace。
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


@pytest.mark.asyncio
@_ONLY_PCS_TEST
async def test_sync_from_source_concurrent_same_tag_serializes(pg_sync_setup):
    """D2 裁决 2A：两路并发 `sync_from_source` 同 (project_id, tag_number)
    ⇒ ⇒ **一成功一等待**（advisory lock 串行化）⇒ ⇒ 最终**仅一条**设备行。

    ⚠️ **这条断言本身**对「锁没了」**不敏感**（2026-12-06 变异实测）：
    把 `acquire_equip_list_lock` 换成 no-op ⇒ ⇒ 本条**照样绿**
    ⇒ ⇒ 因为两路 SELECT 的**交错**由事件循环决定
    ⇒ ⇒ 常常是「一路先提交、另一路才 SELECT」⇒ ⇒ 看不到第二条行。
    ⇒ ⇒ ⇒ **真正敏感的那条是下面** `test_equip_list_advisory_lock_blocks_second_connection`
    ⇒ ⇒ ⇒ 本条保留的价值 = **端到端**（两路 sync 的**终态**是对的：
    一条行 + 状态 `E`）。
    """
    factory = get_async_session_factory()
    pump_id = pg_sync_setup["pump_id"]

    async def _sync_one() -> str:
        # ⇒ ⇒ **每个任务一个独立 session** ⇒ ⇒ asyncpg 会开**两个独立连接**
        # ⇒ ⇒ 事务级 advisory lock 才真的在「两个连接」之间竞争。
        async with factory() as session:
            try:
                await sync_from_source(
                    source_module="PUMP",
                    source_service="pump_service",
                    source_record_id=pump_id,
                    db=session,
                )
                return "ok"
            except Exception as e:  # noqa: BLE001
                return type(e).__name__

    t1, t2 = asyncio.create_task(_sync_one()), asyncio.create_task(_sync_one())
    r1, r2 = await asyncio.gather(t1, t2)
    assert r1 == "ok", r1
    assert r2 == "ok", r2

    async with factory() as verify_session:
        rows = (
            await verify_session.execute(
                select(EquipmentList).where(
                    EquipmentList.project_id == pg_sync_setup["project_id"],
                    EquipmentList.tag_number == "P-1001",
                )
            )
        ).scalars().all()
        assert len(rows) == 1, f"锁没串行化 ⇒ 同 tag 出现了 {len(rows)} 行"
        # ⇒ ⇒ 后到的那路走 UPDATE 分支 ⇒ ⇒ 落 `E`（Existing）
        # ⇒ ⇒ 「E」= 第二路**看见**了第一路写的行（而不是各自 INSERT）。
        assert rows[0].equipment_status == "E"


@pytest.mark.asyncio
@_ONLY_PCS_TEST
async def test_equip_list_advisory_lock_blocks_second_connection(pg_sync_setup):
    """**两个独立连接**取同一把 advisory lock ⇒ ⇒ 第二个必须**等**。

    ⚠️ **为什么必须有这条**（2026-12-06 · 变异实测）：端到端那条
    （两条并发 `sync_from_source`）**对「锁没了」不敏感** —— 把
    `acquire_equip_list_lock` 换成 no-op ⇒ ⇒ 断言照样绿
    ⇒ ⇒ ⇒ 所以「锁有效」这件事**必须**由这条**直接**证明。

    ⇒ ⇒ 做法：连接 A **显式持锁不提交** ⇒ ⇒ 连接 B 去取同一把锁
    ⇒ ⇒ ⇒ 断言 B **确实被挡住**（`not task.done()`）
    ⇒ ⇒ ⇒ 且 `pg_locks` 里能查到一条 **`granted = false`** 的 advisory lock
    ⇒ ⇒ ⇒ A 提交（= 释放）⇒ ⇒ ⇒ B **立刻**拿到。
    """
    factory = get_async_session_factory()
    project_id = pg_sync_setup["project_id"]

    async def _take_lock() -> str:
        async with factory() as session:
            await acquire_equip_list_lock(
                session, project_id=project_id, tag_number="P-1001"
            )
            return "got"

    async with factory() as holder:
        await holder.begin()
        await acquire_equip_list_lock(
            holder, project_id=project_id, tag_number="P-1001"
        )

        waiter = asyncio.create_task(_take_lock())
        # ⇒ ⇒ 给事件循环 0.5s：足够 B 走到「发锁请求」这一步
        # ⇒ ⇒ （本地 PG 的往返是毫秒级 ⇒ ⇒ 0.5s 是**保守**余量）
        await asyncio.sleep(0.5)
        assert not waiter.done(), (
            "第二个连接**没有被挡住** ⇒ ⇒ advisory lock 没生效"
            "（变异：把 acquire_equip_list_lock 换成 no-op 就会这样）"
        )

        # ⇒ ⇒ PG 自己的账：有一条 advisory lock 处于 **等待中**
        async with factory() as probe:
            waiting = await probe.execute(
                text(
                    "SELECT count(*) FROM pg_locks "
                    "WHERE locktype = 'advisory' AND NOT granted"
                )
            )
            assert waiting.scalar() >= 1, "pg_locks 里没有等待中的 advisory lock"

        # ⇒ ⇒ 释放（事务结束 ⇒ 事务级锁随之释放）
        await holder.commit()
        # ⇒ ⇒ 释放后 B 必须**拿到**（否则说明它卡在别的地方）
        assert await asyncio.wait_for(waiter, timeout=10) == "got"

