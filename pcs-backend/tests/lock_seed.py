"""`/locks` 端点的**记录种子**（批 S2i · TODO-275）。

## 为什么需要这个文件

批 S2i 起，`/locks/{record_type}/{record_id}/acquire|renew|release`
有了**准入守卫**（查 DB 判这条记录属于哪个项目）
⇒ ⇒ ⇒ **记录不存在 ⇒ 404**（与「无权」**逐字同形**）
⇒ ⇒ ⇒ 端点契约层的老用例（拿**随机 id** 打端点）现在**一律 404**
⇒ ⇒ ⇒ 必须先造一条**真实存在**的记录 ⇒ ⇒ ⇒ 种子在这里收敛到**一处**
⇒ ⇒ ⇒ 免得两个测试文件各抄一份（抄两份 ⇒ 改一处漏一处）。

## ⚠️ 种子**不** grant 权限

守卫走 `check_record_access_or_404` ⇒ ⇒ ⇒ 它查
`UserProjectService.check_user_project_access` ⇒ ⇒ ⇒ 默认 `client`
fixture 把它 monkeypatch 成「永远 True」⇒ ⇒ ⇒ 种子**只需要**把行建出来
⇒ ⇒ ⇒ **权限语义**由 `tests/api/v1/test_locks_guard_s2i.py`
（`strict_client` + 真授权行）守 ⇒ ⇒ ⇒ 两件事**不混**。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

__all__ = ["seed_lock_record"]


async def _seed_cost_est(session: AsyncSession) -> str:
    """`CostEstResult` 行（`cost_est_results` 表）。

    ⚠️ 本表**没有** `workspace_id` / `sign_status`（1:1 跟随设备）⇒ ⇒ ⇒
    必填列只有 `equipment_id` / `project_id` / `estimated_cost` /
    `cost_index_year`。
    """
    from app.models.calc import CostEstResult

    row = CostEstResult(
        equipment_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        estimated_cost=1000.0,
        currency="USD",
        cost_index_year=2019,
        created_at=datetime.now(UTC),
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return str(row.cost_est_id)


async def _seed_psychro(session: AsyncSession) -> str:
    """`PsychroResult` 行（`psychro_results` 表）。"""
    from app.models.calc import PsychroResult

    row = PsychroResult(
        calc_type="S2I",
        tag_number=f"T-{uuid.uuid4().hex[:8]}",
        project_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        created_at=datetime.now(UTC),
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return str(row.psychro_id)


#: `TABLE_CAPABILITIES` 的键 ⇒ 种子函数。
_SEEDERS = {
    "CostEstResult": _seed_cost_est,
    "PsychroResult": _seed_psychro,
}


async def seed_lock_record(session: AsyncSession, record_type: str) -> str:
    """造一条**真实存在**的可编辑记录 ⇒ 返回它的 id（字符串）。

    Args:
        session: AsyncSession（与端点**同一个 engine** ⇒ 端点看得见）。
        record_type: `TABLE_CAPABILITIES` 的键（如 `CostEstResult` /
            `PsychroResult`）—— ⚠️ **不是**表名（是**类名** = 注册表键）
            （词表唯一来源 = `RECORD_TYPE_REGISTRY` 的键 · TODO-060）。

    Returns:
        记录 id 的字符串形式（可直接拼进 `/locks/{record_type}/{record_id}/…`）。

    Raises:
        KeyError: 该 `record_type` 没有登记种子（⇒ ⇒ ⇒ **不许静默跳过**）。
    """
    seeder = _SEEDERS.get(record_type)
    if seeder is None:
        raise KeyError(
            f"record_type={record_type!r} 没有登记种子（已登记："
            f"{sorted(_SEEDERS)}）⇒ ⇒ ⇒ 请补种子，**不许**用随机 id 顶替"
            "（批 S2i 起记录不存在 ⇒ 404）"
        )
    return await seeder(session)
