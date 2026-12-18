"""`confirm-recalc` 放行 8 个来源模块（批 2 Task 10 · `TODO-307` **仅 M8**）。

## 为什么要有这个文件

`propagate_to_equipment` **早已**按真相源路由（`find_spec_by_record_type`）
⇒ ⇒ ⇒ 8 个来源模块（PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO /
OPEN_CHANNEL）**都能**走到设备联动 ⇒ ⇒ ⇒ 但端点 `confirm-recalc` 的
`record_type` **白名单只放行 `PipingResult`** ⇒ ⇒ ⇒ 8 个模块的请求一律被
**静默降级**成 `note="not in CIA scope"` 的 noop ⇒ ⇒ ⇒ **M8 是死路径**。

⇒ ⇒ ⇒ 本文件**参数化跑 8 个模块** ⇒ ⇒ ⇒ 每个模块各钉一例（谁新增来源模块，
自动多一例 ⇒ ⇒ ⇒ 不手抄第二张表）。

## 两条不变量

| 用例 | 钉住什么 |
|---|---|
| `..._propagates_for_each_source_module`（参数化 8 个） | 8 个模块 ⇒ 设备**真的**被联动标 `STALE` |
| `..._for_unknown_record_type_is_noop` | **不在**那 8 个里的类型 ⇒ **仍是 noop**（**不** 404）|

⚠️ **`PipingResult` 的旧行为不许变**（管网 · **不**在那 8 个里 ⇒ ⇒ ⇒ 显式
并入白名单）⇒ ⇒ ⇒ 由既有文件 `tests/api/v1/test_change_impact_confirm.py`
守着 ⇒ ⇒ ⇒ 本文件**不重复**钉它。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9, to_value
from app.core.security import create_access_token
from app.models.equipment import EquipmentList
from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# 造数据
# ---------------------------------------------------------------------------


def _auth_headers(user_id: uuid.UUID, role: str = "CHECKER") -> dict[str, str]:
    """actor 的 `user_id` = 夹具给的 uuid（**不是** `uuid5(sub)` 派生值）。

    ⇒ ⇒ ⇒ 必须按 uuid 授权（`grant_project`）⇒ ⇒ ⇒ 用 `grant_actor_project`
    会授权给**另一个人** ⇒ ⇒ ⇒ 守卫会把请求判成 404。
    """
    token = create_access_token(
        subject="test-change-impact-all-modules",
        role=role,
        extra={"user_id": str(user_id)},
    )
    return {"Authorization": f"Bearer {token}"}


def _value_for(col, tag: str) -> object:
    """给一个 NOT NULL 且无默认值的列造值。"""
    kind = type(col.type).__name__
    if kind == "JSONB":
        return {"_probe": tag}
    if kind == "Float":
        return 0.0
    if kind == "Integer":
        return 0
    if kind == "Boolean":
        return False
    if kind == "Uuid":
        return uuid.uuid4()
    # String ⇒ 唯一值（`tag_number` 上有唯一约束 ⇒ 不能重）
    return f"{tag}-{col.name}-{uuid.uuid4().hex[:8]}"


def _make_source_row(cls, *, tag: str):
    """造一行「最小但合法」的来源记录（**不硬编码 pk 列名**）。"""
    kwargs = {}
    for col in cls.__table__.columns:
        if col.primary_key or col.default is not None or col.server_default is not None:
            continue
        if not col.nullable:
            kwargs[col.name] = _value_for(col, tag)
    return cls(sign_status=RecordSignStatus9.CHECKED, **kwargs)


def _pk_of(row) -> uuid.UUID:
    return getattr(row, row.__mapper__.primary_key[0].key)


def _make_equipment(spec, row) -> EquipmentList:
    """造一行指向该来源记录的设备行（`source_module` + `source_record_id`）。"""
    return EquipmentList(
        equipment_id=uuid.uuid4(),
        project_id=row.project_id,
        workspace_id=row.workspace_id,
        equipment_type_project_id=row.project_id,
        type_code=spec.module,
        equipment_name=f"E-{spec.module}-{uuid.uuid4().hex[:6]}",
        tag_number=f"E-{spec.module}-{uuid.uuid4().hex[:8]}",
        source_module=spec.module,
        source_record_id=_pk_of(row),
        equipment_status="N",
        sign_status=RecordSignStatus9.CHECKED,
    )


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", SOURCE_MODULE_SPECS, ids=lambda s: s.module)
async def test_confirm_recalc_propagates_for_each_source_module(
    spec, strict_client, db_session, user_id, grant_project
):
    """8 个来源模块 ⇒ `confirm-recalc` **真的**联动设备（不是 noop）。"""
    row = _make_source_row(spec.orm_cls, tag=spec.module)
    db_session.add(row)
    await db_session.flush()

    eq = _make_equipment(spec, row)
    db_session.add(eq)
    await db_session.commit()

    await grant_project(user_id, row.project_id, username="test-change-impact-all-modules")

    r = await strict_client.post(
        f"/api/v1/change-impact/{spec.orm_cls.__name__}/{_pk_of(row)}/confirm-recalc",
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    # ⚠️ **不再**是 noop ⇒ ⇒ ⇒ 设备联动真的发生了
    assert body["equipment_affected"] == 1, body
    assert "not in CIA scope" not in (body.get("note") or ""), body

    await db_session.refresh(eq)
    # 设备确实被标 `STALE`（旧口径 `target_state=None` ⇒ 一律标 `STALE`）
    assert to_value(eq.sign_status) == RecordSignStatus9.STALE.value


async def test_confirm_recalc_for_unknown_record_type_is_noop(
    strict_client, db_session, user_id, grant_project
):
    """**不在**那 8 个模块里的类型 ⇒ 仍是 noop（**不** 404）。"""
    r = await strict_client.post(
        f"/api/v1/change-impact/CostEstResult/{uuid.uuid4()}/confirm-recalc",
        headers=_auth_headers(user_id),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["marked_stale"] == 0
    assert body["propagated"] == 0
    assert body["equipment_affected"] == 0
    assert "not in CIA scope" in body["note"]


