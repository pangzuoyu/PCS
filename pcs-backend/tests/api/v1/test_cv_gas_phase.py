"""Cv 计算的**气体相态**路径（TODO-274 · 清理计划 §1.4 · D8-A）。

## 缺陷是什么

引擎**早已实现** `_compute_Cv_gas`（`app/services/cv/cv_engine.py:205`）
⇒ ⇒ ⇒ 但 **API 恒 422**：

1. 契约里 `Q_m3h` 是**必填**（`CvCalculateRequest.Q_m3h: float = Field(...)`）
   ⇒ ⇒ ⇒ 气体请求**根本不能省掉它**（气相压根不用体积流量）；
2. 契约里**没有** `Q_Nm3h`（标况体积流量）⇒ ⇒ ⇒ 气体路径要的那个量
   **无处可填** ⇒ ⇒ ⇒ 引擎拿到的是默认值 0.0 ⇒ ⇒ ⇒ 「所有参数必须正数」。

⇒ ⇒ ⇒ 这不是「气体不支持」，是**契约与引擎不同形** ⇒ ⇒ ⇒ 缺口在契约侧。

## 本文件断什么

1. **气体请求能跑通**（201 + `Cv_calculated > 0`）—— 不是 422；
2. **缺参数时只点名不合格的那些**（不把 LIQUID 的参数也列出来）；
3. **`TWO_PHASE` 走气相近似分支 ⇒ 响应里明确标注「近似值」**（D8-A 的人裁点
   默认口径①：GAS 放开 + TWO_PHASE 另案并标注近似）；
4. **契约形状**：`Q_Nm3h` 在契约里 + `Q_m3h` 不再是「必填」。
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
from __future__ import annotations

import uuid
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Stream


@pytest_asyncio.fixture
async def source_stream(db: AsyncSession, project_id, workspace_id) -> Stream:
    """源流（DRAFT 状态；cv_persist 仅校验 project_id 一致即可）。"""
    s = Stream(
        project_id=project_id,
        workspace_id=workspace_id,
        stream_name=f"S-CV-GAS-{project_id.hex[:8]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        approval_depth=1,
    )
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return s


def _auth_headers(user_id: uuid.UUID, role: str = "DESIGNER") -> dict[str, str]:
    token = create_access_token(
        subject="test-cv-gas",
        role=role,
        extra={"user_id": str(user_id)},
    )
    return {"Authorization": f"Bearer {token}"}


def _gas_body(
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    source_stream_id: uuid.UUID,
    **overrides: Any,
) -> dict[str, Any]:
    """最小气体工况请求（SPEC §3.2.1.2/3 · IEC 60534-2-1 §6）。"""
    body: dict[str, Any] = {
        "project_id": str(project_id),
        "workspace_id": str(workspace_id),
        "fluid_phase": "GAS",
        "Q_Nm3h": 1000.0,
        "P1_pa": 10.0e5,
        "P2_pa": 9.0e5,
        "T1_k": 300.0,
        "M": 29.0,
        "Z": 1.0,
        "gamma": 1.4,
        "dP_pa": 1.0e5,
        "xT": 0.7,
        "source_stream_id": str(source_stream_id),
    }
    body.update(overrides)
    return body


# ============================================================================
# 1. 气体请求能跑通
# ============================================================================


@pytest.mark.asyncio
async def test_气体相态请求算出Cv而不是恒422(
    client, source_stream, project_id, user_id, workspace_id
):
    """⚠️ **恒 422 是缺口**（TODO-274）—— 引擎早就实现了气相分支。

    ⇒ ⇒ ⇒ 气体请求必须 **201** 且算出正的 Cv。
    """
    body = _gas_body(project_id, workspace_id, source_stream.stream_id)

    r = await client.post("/api/v1/cv/calculate", json=body, headers=_auth_headers(user_id))
    assert r.status_code == 201, r.text
    payload = r.json()
    assert payload["fluid_phase"] == "GAS", payload
    assert payload["Cv_calculated"] > 0, payload


@pytest.mark.asyncio
async def test_气体相态不需要体积流量Q_m3h(
    client, source_stream, project_id, user_id, workspace_id
):
    """⚠️ `Q_m3h` 由**必填**改「**LIQUID 路径必填**」⇒ ⇒ ⇒ 气体请求**不许**被它卡住。"""
    body = _gas_body(project_id, workspace_id, source_stream.stream_id)
    assert "Q_m3h" not in body

    r = await client.post("/api/v1/cv/calculate", json=body, headers=_auth_headers(user_id))
    assert r.status_code == 201, r.text


# ============================================================================
# 2. 缺参数 ⇒ 422 且**只列不合格的那些**
# ============================================================================


@pytest.mark.asyncio
async def test_缺气体必填参数时只点名不合格的那些(
    client, source_stream, project_id, user_id, workspace_id
):
    """⚠️ **错误文案只列不合格的参数**（清理计划 §1.4 · `274`）。

    ⇒ ⇒ ⇒ 缺 `Q_Nm3h` + `M` ⇒ 文案点名这两个
    ⇒ ⇒ ⇒ **不许**把 LIQUID 的参数（`SG` / `dP_bar` / `Q_m3h`）也列进来。
    """
    body = _gas_body(project_id, workspace_id, source_stream.stream_id)
    del body["Q_Nm3h"]
    del body["M"]

    r = await client.post("/api/v1/cv/calculate", json=body, headers=_auth_headers(user_id))
    assert r.status_code == 422, r.text
    payload = r.json()
    assert payload["code"] == "CV_INVALID_INPUT", payload
    message = payload["message"]
    assert "Q_Nm3h" in message, message
    assert "M" in message, message
    # ⚠️ **只列不合格的** —— LIQUID 的参数不许出现
    for liq_only in ("SG", "dP_bar", "Q_m3h"):
        assert liq_only not in message, f"文案混入了 LIQUID 参数 {liq_only}：{message}"


@pytest.mark.asyncio
async def test_缺液体必填参数时只点名不合格的那些(
    client, source_stream, project_id, user_id, workspace_id
):
    """LIQUID 路径同理：`Q_m3h` 现在**可空** ⇒ 缺它要**点名**，而不是 500。"""
    body = _gas_body(project_id, workspace_id, source_stream.stream_id)
    body["fluid_phase"] = "LIQUID"
    body["Q_m3h"] = 100.0
    body["SG"] = 1.0
    body["dP_bar"] = 1.0
    del body["Q_Nm3h"]
    del body["Q_m3h"]

    r = await client.post("/api/v1/cv/calculate", json=body, headers=_auth_headers(user_id))
    assert r.status_code == 422, r.text
    payload = r.json()
    assert payload["code"] == "CV_INVALID_INPUT", payload
    assert "Q_m3h" in payload["message"], payload


# ============================================================================
# 3. TWO_PHASE ⇒ 走气相近似分支 + 响应里标注
# ============================================================================


@pytest.mark.asyncio
async def test_两相流走气相近似分支并在响应里标注(
    client, source_stream, project_id, user_id, workspace_id
):
    """⚠️ **人裁点默认口径①**（计划「尚未解决」10）：`GAS` 放开 +
    `TWO_PHASE` **另案** ⇒ 跑得通，但**必须标注是近似值**。

    ⇒ ⇒ ⇒ 响��里**要有**近似标注 ⇒ ⇒ ⇒ 否则用户会把近似值当精确值用。
    """
    body = _gas_body(project_id, workspace_id, source_stream.stream_id)
    body["fluid_phase"] = "TWO_PHASE"

    r = await client.post("/api/v1/cv/calculate", json=body, headers=_auth_headers(user_id))
    assert r.status_code == 201, r.text
    payload = r.json()
    assert payload["fluid_phase"] == "TWO_PHASE", payload
    note = payload.get("approximation_note")
    assert note, f"TWO_PHASE 响应必须标注近似：{payload}"
    assert "近似" in note, note


# ============================================================================
# 4. 契约形状
# ============================================================================


@pytest.mark.asyncio
async def test_契约里有Q_Nm3h且Q_m3h不再是必填(client):
    """⚠️ **契约补 `Q_Nm3h`** + **`Q_m3h` 不再必填**（`Q_m3h` 改成
    「LIQUID 路径必填」⇒ ⇒ ⇒ 不能留在契约的 `required` 里）。"""
    r = await client.get("/openapi.json")
    assert r.status_code == 200, r.text
    schemas = r.json()["components"]["schemas"]
    req = schemas["CvCalculateRequest"]
    assert "Q_Nm3h" in req["properties"], list(req["properties"])
    assert "Q_m3h" not in req.get("required", []), req.get("required")
    assert "fluid_phase" in req["required"], req.get("required")
