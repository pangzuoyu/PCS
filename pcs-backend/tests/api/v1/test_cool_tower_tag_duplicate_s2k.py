"""批 S2k · D5 —— `cooling_tower_results.tag_number` 重复 ⇒ **409**（不是 500）。

## 背景（⚠️ 别再走错方向）

DB 上**已经有**唯一约束 `uq_cooling_tower_results_tag_per_project
(project_id, tag_number)`（迁移 `p6_2_001` 建 ⇒ 两库都在 ⇒ **不需要新迁移**）
⇒ ⇒ ⇒ 重复位号**写不进第二行**。

⚠️ **真正的缺口**：`save_cool_tower_result` **没有前置查重** ⇒ 撞约束时
`flush()` 抛 `IntegrityError` ⇒ 端点上没人接 ⇒ ⇒ ⇒ **HTTP 500**
⇒ ⇒ ⇒ 用户只看到「服务器错误」⇒ ⇒ ⇒ 不知道是**位号重复了**。

⇒ ⇒ ⇒ 本批补：**前置查重**（⇒ 409 + 可读文案 ⇒ **一行都不落**）
+ `IntegrityError` **兜底**（并发窗口：两个请求同时用同一位号 ⇒ 前置查重
都还没看到对方 ⇒ DB 约束兜住 ⇒ 兜底翻成**同一个 409**）。

## 覆盖

- API：同项目同位号 ⇒ **409 `COOL_TOWER_RESULT_TAG_DUPLICATE`** + **只有一行**
- API：不同项目同位号 ⇒ **201**（唯一性是「项目内」）
- service：`save_cool_tower_result` ⇒ 抛 `CoolTowerTagDuplicateError`（**不落行**）
- `_is_tag_unique_violation`：PG 判据 / SQLite 判据 / **别的约束不算**
"""
from __future__ import annotations

import uuid
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from app.services.cool_tower.cool_tower_persist_service import (
    CoolTowerTagDuplicateError,
    _is_tag_unique_violation,
    save_cool_tower_result,
)
from tests.merkel_inputs import MERKEL_INPUTS, MERKEL_KAV_L


def _body(project_id: str, tag_number: str) -> dict[str, Any]:
    """构造 POST /cool-tower/results 合法 body（值取自批 S2j 的共享常量）。"""
    return {
        "project_id": project_id,
        "workspace_id": str(uuid.uuid4()),
        "tag_number": tag_number,
        "standard_profile_code": "CTI_ATC_105",
        "calc_type": "MERKEL",
        "sign_status": "DRAFT",
        "duty_kw": 1500.0,
        "merkel_integral": MERKEL_KAV_L,
        **MERKEL_INPUTS,
    }


# ============================================================================
# 1. API 层
# ============================================================================


async def test_duplicate_tag_returns_409_not_500(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """同项目 + 同位号第二次创建 ⇒ **409**（**不是** 500）+ 错误码可读。"""
    project_id = str(uuid.uuid4())
    await grant_actor_project("test-user", uuid.UUID(project_id))
    headers = {"Authorization": f"Bearer {sample_user_token}"}

    first = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(project_id, "CT-DUP-001"),
        headers=headers,
    )
    assert first.status_code == 201, f"got {first.status_code}: {first.text}"

    second = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(project_id, "CT-DUP-001"),
        headers=headers,
    )
    assert second.status_code == 409, f"got {second.status_code}: {second.text}"
    data = second.json()
    assert data["code"] == "COOL_TOWER_RESULT_TAG_DUPLICATE", data
    assert "CT-DUP-001" in data["message"], data

    # ⚠️ **只落了一行**（409 时一行都不落 ⇒ 不能有第二行）
    listed = await strict_client.get(
        "/api/v1/cool-tower/results",
        params={"project_id": project_id},
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert len([i for i in items if i["tag_number"] == "CT-DUP-001"]) == 1, items


async def test_same_tag_different_project_is_allowed(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """**不同项目** + 同位号 ⇒ **201**（唯一性是「项目内」的）。"""
    headers = {"Authorization": f"Bearer {sample_user_token}"}
    project_a = uuid.uuid4()
    project_b = uuid.uuid4()
    await grant_actor_project("test-user", project_a)
    await grant_actor_project("test-user", project_b)
    a = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(str(project_a), "CT-SAME-TAG"),
        headers=headers,
    )
    assert a.status_code == 201, f"got {a.status_code}: {a.text}"
    b = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(str(project_b), "CT-SAME-TAG"),
        headers=headers,
    )
    assert b.status_code == 201, f"got {b.status_code}: {b.text}"


# ============================================================================
# 2. service 层（不落行）
# ============================================================================


async def test_service_raises_tag_duplicate_and_persists_nothing(
    db_session,
) -> None:
    """service 层前置查重 ⇒ 抛 `CoolTowerTagDuplicateError` ⇒ **不落行**。

    ⚠️ **用 `db_session` fixture**（内存 SQLite）⇒ ⇒ ⇒ 与默认车道同库
    ⇒ ⇒ ⇒ 不用真 PG（真 PG 有 FK ⇒ 随机 project_id 插不进去）。
    """
    from sqlalchemy import select

    from app.models.calc import CoolingTowerResult

    project_id = uuid.uuid4()
    first = await save_cool_tower_result(
        db_session,
        project_id=project_id,
        workspace_id=uuid.uuid4(),
        tag_number="CT-SVC-001",
        standard_profile_code="CTI_ATC_105",
        payload={"duty_kw": 1500.0},
    )
    assert first.tag_number == "CT-SVC-001"

    with pytest.raises(CoolTowerTagDuplicateError) as exc_info:
        await save_cool_tower_result(
            db_session,
            project_id=project_id,
            workspace_id=uuid.uuid4(),
            tag_number="CT-SVC-001",
            standard_profile_code="CTI_ATC_105",
            payload={"duty_kw": 1500.0},
        )
    assert exc_info.value.code == "COOL_TOWER_RESULT_TAG_DUPLICATE"
    assert "CT-SVC-001" in exc_info.value.message
    # ⚠️ **没有**多出来一行（异常在建行之前抛出 ⇒ 一行都不落）
    rows = (
        (
            await db_session.execute(
                select(CoolingTowerResult.cooling_tower_id).where(
                    CoolingTowerResult.project_id == project_id,
                    CoolingTowerResult.tag_number == "CT-SVC-001",
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 1, rows


# ============================================================================
# 3. `_is_tag_unique_violation` —— 只认「位号唯一」这一种约束
# ============================================================================


class _FakeDiag:
    constraint_name = "uq_cooling_tower_results_tag_per_project"


class _FakeOrig:
    diag = _FakeDiag()


def test_is_tag_unique_violation_pg_style() -> None:
    """PG：`orig.diag.constraint_name` 命中 ⇒ True。"""
    exc = IntegrityError("stmt", {}, _FakeOrig())
    assert _is_tag_unique_violation(exc) is True


def test_is_tag_unique_violation_sqlite_style() -> None:
    """SQLite（默认车道）：没有 `diag` ⇒ 只认消息里的 UNIQUE + tag_number。"""
    exc = IntegrityError(
        "stmt",
        {},
        Exception(
            "UNIQUE constraint failed: cooling_tower_results.project_id, "
            "cooling_tower_results.tag_number"
        ),
    )
    assert _is_tag_unique_violation(exc) is True


def test_is_tag_unique_violation_rejects_other_constraints() -> None:
    """⚠️ **别的约束违约不算**（否则用户会被「位号重复」这条假提示引偏）。

    - NOT NULL（消息里也有 `tag_number` ⇒ 但没有 `UNIQUE` ⇒ 不算）
    - 另一个表的唯一约束
    """
    not_null = IntegrityError(
        "stmt",
        {},
        Exception("NOT NULL constraint failed: cooling_tower_results.tag_number"),
    )
    assert _is_tag_unique_violation(not_null) is False

    other = IntegrityError(
        "stmt",
        {},
        Exception("UNIQUE constraint failed: projects.project_no"),
    )
    assert _is_tag_unique_violation(other) is False
