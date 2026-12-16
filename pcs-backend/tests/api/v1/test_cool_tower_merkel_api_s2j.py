"""批 S2j —— TODO-271：`merkel_integral` 落库口径的**契约层**断言。

## 为什么有本文件（service 层已有同名断言）

service 层钉的是「**落库的值**」⇒ ⇒ ⇒ 但**HTTP 层**要钉的是
「**错误码对不对**」⇒ ⇒ ⇒ 409 / 422 走的是 `CorePcsError` 信封
⇒ ⇒ ⇒ 码错了客户端就**没法分支处理**（「重新算」vs「改入参」）
⇒ ⇒ ⇒ 必须端到端钉住。

## 三条断言

1. ⚠️ **客户端传 999 ⇒ 409**（`COOL_TOWER_MERKEL_MISMATCH`）；
2. ⚠️ **只传值不传入参 ⇒ 422**（`COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`）；
3. ⚠️ **只传入参 ⇒ 201**，响应回显**服务端重算值** + 4 个入参
   + `atmosphere_source`（契约层可审计）。
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from tests.merkel_inputs import MERKEL_INPUTS, MERKEL_KAV_L

#: ⚠️ 4 个入参 + 服务端重算值**收敛到一处**（见 `tests/merkel_inputs.py`）。
_MERKEL_INPUTS = MERKEL_INPUTS
_SERVER_KAV_L = MERKEL_KAV_L


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "project_id": str(uuid.uuid4()),
        "workspace_id": str(uuid.uuid4()),
        "tag_number": f"CT-S2J-{uuid.uuid4().hex[:8]}",
        "standard_profile_code": "CTI_ATC_105",
        "calc_type": "MERKEL",
        "sign_status": "DRAFT",
        "duty_kw": 1500.0,
        **_MERKEL_INPUTS,
    }
    body.update(overrides)
    return body


async def test_client_merkel_value_conflict_is_409(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """⚠️ 客户端传 999 ⇒ **409**（不是 422 ⇒ 客户端知道「重算一下」）。"""
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(project_id=str(project_id), merkel_integral=999.0),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 409, f"got {r.status_code}: {r.text}"
    body = r.json()
    assert body["code"] == "COOL_TOWER_MERKEL_MISMATCH"
    assert "999" in body["message"]


async def test_merkel_value_without_inputs_is_422(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """⚠️ 只传值不传入参 ⇒ **422**（无法校验 ⇒ 不接受）。"""
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(project_id=str(project_id), merkel_integral=0.9811,
                   merkel_t1_c=None, merkel_t2_c=None,
                   merkel_ia_kj_kg=None, merkel_l_g_ratio=None),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, f"got {r.status_code}: {r.text}"
    assert r.json()["code"] == "COOL_TOWER_MERKEL_INPUTS_INCOMPLETE"


async def test_inputs_only_is_201_with_server_value(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """⚠️ 只传入参 ⇒ **201**，响应回显**服务端重算值** + 入参 + 基准来源。"""
    project_id = uuid.uuid4()
    await grant_actor_project("test-user", project_id)
    r = await strict_client.post(
        "/api/v1/cool-tower/results",
        json=_body(project_id=str(project_id)),
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 201, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["merkel_integral"] == pytest.approx(_SERVER_KAV_L, rel=1e-9)
    assert data["merkel_t1_c"] == pytest.approx(40.0)
    assert data["merkel_t2_c"] == pytest.approx(30.0)
    assert data["merkel_ia_kj_kg"] == pytest.approx(80.0)
    assert data["merkel_l_g_ratio"] == pytest.approx(1.0)
    assert data["atmosphere_source"] == "STANDARD"
