"""`get_source_sign_statuses` 的 `IN (…)` 分块（评审 I5）。

⚠️ 设备量上来后，一个 `IN` 塞进几千个 id ⇒ ⇒ ⇒ 参数个数触顶（PG 65535 /
老 SQLite 999）⇒ ⇒ ⇒ **整轮清扫炸掉** ⇒ ⇒ ⇒ 必须分块。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import event

from app.core.enums import RecordSignStatus9
from app.models.calc import PumpResult
from app.services.equip_list.source_resolver import get_source_sign_statuses

pytestmark = pytest.mark.asyncio


async def test_大批id_分块查询_结果仍完整(db_session):
    """1200 个 id ⇒ 查询被切成多批（≤500/批）⇒ 结果一个不少。"""
    ids = []
    for _ in range(1200):
        pid = uuid.uuid4()
        ids.append(pid)
        db_session.add(
            PumpResult(
                pump_id=pid,
                project_id=uuid.uuid4(),
                workspace_id=uuid.uuid4(),
                tag_number=f"T-{pid.hex[:8]}",
                sign_status=RecordSignStatus9.CHECKED,
                approval_depth=1,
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
    await db_session.flush()

    statements: list[str] = []

    @event.listens_for(db_session.bind.sync_engine, "before_cursor_execute")
    def _record(conn, cursor, statement, parameters, context, executemany):
        if "pump_results" in statement and "IN" in statement:
            statements.append(statement)

    try:
        result = await get_source_sign_statuses(
            db_session, [("PUMP", pid) for pid in ids]
        )
    finally:
        event.remove(db_session.bind.sync_engine, "before_cursor_execute", _record)

    assert len(result) == 1200
    # 1200 个 id ⇒ 至少 3 批（500 + 500 + 200）⇒ ⇒ ⇒ 证明**分块**了
    assert len(statements) >= 3
