"""**真库专属**：发布期闸的**行锁**在**真 PG** 上还生效（`TODO-313`）。

## 为什么必须真 PG

SQLite 把 `SELECT ... FOR UPDATE` 编译成**空串** ⇒ ⇒ ⇒ 默认车道里
「锁真的串行 / 第二个写者被挡住」**证明不了** ⇒ ⇒ ⇒ 只能在真 PG 上用
**两个连接**跑。

⚠️ **`pg` / `pcs_test` marker 的用例平时被静默跳过** ⇒ ⇒ ⇒ 绿灯**证明不了**
它们跑过 ⇒ ⇒ ⇒ **必须**经 `scripts/pytest_pcs_test.sh`（唯一入口）跑。

## 为什么必须有这条（变异实测的教训）

端到端那条（「闸判完 → CIA 联动改状态」）**对「锁没了」不敏感** ——
`assess_publish_window` 是**读**的 ⇒ ⇒ ⇒ 读不读得到锁后的行，
在没有并发写的情况下**结果一样** ⇒ ⇒ ⇒ 断言照样绿。

⇒ ⇒ ⇒ 所以「锁有效」这件事**必须**由一条**直接**证明：
**连接 A 持锁不提交 ⇒ ⇒ 连接 B 改同一批行 ⇒ ⇒ ⇒ B 确实被挡住**。

## `TODO-313` 之后锁的形状变了 ⇒ ⇒ ⇒ 这条用例**跟着变**

旧形状：`SELECT 5 列 FROM equipment_list … FOR UPDATE`（行取回 Python）。
新形状：`SELECT count(*) FROM (SELECT 主键 … FOR UPDATE) AS anon_1`
⇒ ⇒ ⇒ 锁**还在**（子查询里）⇒ ⇒ ⇒ 但**必须重验**（PG 允许 `FOR UPDATE`
与外层聚合共存吗？⇒ 这条用例就是答案）⇒ ⇒ ⇒ 断言打在**真 PG** 上。
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import delete, update

from app.core.enums import ActualDataStatus, RecordSignStatus9
from app.db.session import dispose_engines_async, get_async_session_factory
from app.models.calc import PumpResult
from app.models.equipment import EquipmentList, EquipmentTypeCode
from app.models.project import Project, Workspace
from app.services.equip_list.publish import assess_publish_window
from tests.lane_guards import pcs_test_only

_ONLY_PCS_TEST = pcs_test_only(
    "真库专属用例（要真 PG 的行锁）；跑法：bash scripts/pytest_pcs_test.sh"
)


@pytest_asyncio.fixture(autouse=True)
async def _reset_async_engine() -> AsyncIterator[None]:
    """每个用例 reset 全局 async engine（它绑定创建时的 event loop）。"""
    await dispose_engines_async()
    yield
    await dispose_engines_async()


@pytest_asyncio.fixture
async def pg_publish_setup() -> AsyncIterator[dict]:
    """在**真 PG** 里造「一条泵结果 + 一条设备行」。

    ⚠️ **插入顺序有讲究**：`workspaces` ↔ `projects` 互相引用 ⇒ ⇒ ⇒
    先插 workspace（`project_id` 留空）⇒ ⇒ ⇒ 再插 project
    ⇒ ⇒ ⇒ 最后回填 `workspaces.project_id`。
    """
    factory = get_async_session_factory()
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    pump_id = uuid.uuid4()
    equipment_id = uuid.uuid4()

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
        session.add(
            EquipmentTypeCode(
                project_id=project_id,
                type_code="PUMP",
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

        session.add(
            EquipmentList(
                equipment_id=equipment_id,
                project_id=project_id,
                workspace_id=workspace_id,
                equipment_type_project_id=project_id,
                type_code="PUMP",
                equipment_name="E-P-1001",
                tag_number="E-P-1001",
                source_module="PUMP",
                source_record_id=pump_id,
                sign_status=RecordSignStatus9.CHECKED,
                actual_data_status=ActualDataStatus.NOT_ENTERED,
            )
        )
        await session.commit()

    yield {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "pump_id": pump_id,
        "equipment_id": equipment_id,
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
async def test_闸的行锁挡住第二个连接(pg_publish_setup):
    """连接 A 调闸（持锁不提交）⇒ ⇒ ⇒ 连接 B 改同一批设备行 ⇒ ⇒ ⇒ **B 被挡住**。

    ⚠️ **这条是「锁还在」的**直接**证据** —— `TODO-313` 把锁改成了
    「子查询里 `FOR UPDATE` + 外层 `count(*)`」⇒ ⇒ ⇒ 形状变了
    ⇒ ⇒ ⇒ 锁**必须重验**（PG 允不允许这么写？锁**真的**落在行上吗？）。

    ⇒ ⇒ ⇒ 断言：改状态的那个任务**在 0.5s 后仍未完成**（= 被锁挡住）
    ⇒ ⇒ ⇒ 且 A 一放锁 ⇒ ⇒ ⇒ B **立刻**完成 ⇒ ⇒ ⇒ 证明挡住的**就是那把锁**。
    """
    factory = get_async_session_factory()
    project_id = pg_publish_setup["project_id"]
    equipment_id = pg_publish_setup["equipment_id"]

    async def _flip_sign_status() -> str:
        async with factory() as session:
            await session.execute(
                update(EquipmentList)
                .where(EquipmentList.equipment_id == equipment_id)
                .values(sign_status=RecordSignStatus9.STALE)
            )
            await session.commit()
            return "done"

    async with factory() as holder:
        await holder.begin()
        window = await assess_publish_window(holder, project_id)
        assert window.syncing_count == 0, "夹具状态不对（来源 CHECKED ⇒ 不该同步中）"

        waiter = asyncio.create_task(_flip_sign_status())
        # ⇒ ⇒ 给事件循环 0.5s：足够 B 走到「发 UPDATE」这一步
        # ⇒ ⇒ （本地 PG 往返是毫秒级 ⇒ ⇒ 0.5s 是**保守**余量）
        await asyncio.sleep(0.5)
        assert not waiter.done(), (
            "第二个连接**没有被挡住** ⇒ ⇒ ⇒ 闸的行锁没了"
            "（变异：把锁语句的 FOR UPDATE 去掉就会这样）"
        )

        # ⇒ ⇒ 放锁（事务结束 ⇒ 行锁随之释放）
        await holder.rollback()

    # ⇒ ⇒ A 一放 ⇒ ⇒ ⇒ B **立刻**能改 ⇒ ⇒ ⇒ 证明刚才挡住的**就是那把锁**
    await asyncio.wait_for(waiter, timeout=10)
    assert waiter.result() == "done"
