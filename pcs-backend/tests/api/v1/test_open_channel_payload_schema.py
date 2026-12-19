"""OPEN_CHANNEL 载荷结构契约（批 4a · `TODO-039` · A1 簇）。

⚠️ **为什么这文件存在**：`cross_section_json` 之前是 `dict[str, Any]`
⇒ ⇒ ⇒ OpenAPI 里就是**裸 object**（无 `properties`）
⇒ ⇒ ⇒ 前端拿不到任何结构 ⇒ ⇒ ⇒ 只能手写类型（那正是 `TODO-289` 要消灭的东西）。

⚠️ **断言的是「有结构」，不是「某一种写法」**（同 `tests/test_schema.py` 的口径）：
FastAPI 从 `response_model=` 装饰器**或**返回类型注解都能推出 ⇒
只撤装饰器它仍绿（正确的，契约没破）⇒ **两个都撤才转红**。

⚠️ **不许静默丢字段**：`cross_section_json` 是**原样落库**的
（`app/api/v1/open_channel.py` 里 `cross_section_json=req.cross_section_json`）
⇒ ⇒ ⇒ 一旦 schema 用 `extra="ignore"` ⇒ 客户端多传的键会被**悄悄丢掉**
⇒ ⇒ ⇒ 落库内容变 ⇒ **`record_hash` 变** ⇒ ⇒ ⇒ 故本文件钉住「未知键**保留**」。
"""
from __future__ import annotations

import uuid
from typing import Any

import pytest

from app.main import app

# ── OpenAPI 工具 ────────────────────────────────────────────────────────────


def _schemas() -> dict[str, Any]:
    return app.openapi()["components"]["schemas"]


def _resolve(node: Any, schemas: dict[str, Any]) -> dict[str, Any]:
    """把 OpenAPI 的 ``$ref`` / ``allOf`` 展开成实际带 properties 的节点。"""
    seen = 0
    while isinstance(node, dict) and seen < 10:
        seen += 1
        ref = node.get("$ref")
        if ref:
            node = schemas[ref.split("/")[-1]]
            continue
        break
    return node if isinstance(node, dict) else {}


def _field_schema(schema_name: str, field: str) -> dict[str, Any]:
    schemas = _schemas()
    node = schemas[schema_name]
    prop = (node.get("properties") or {}).get(field)
    assert prop is not None, f"{schema_name} 没有字段 {field}"
    return _resolve(prop, schemas)


def _is_bare(node: dict[str, Any]) -> bool:
    """裸 object/array 判定（与 `check_openapi_payload_coverage.py` 同口径）。"""
    if any(k in node for k in ("$ref", "allOf", "oneOf", "anyOf", "prefixItems")):
        return False
    if node.get("type") not in ("object", "array"):
        return False
    if node.get("properties") or node.get("items"):
        return False
    ap = node.get("additionalProperties")
    typed_map = isinstance(ap, dict) and bool(ap.get("type") or ap.get("properties"))
    return not typed_map


# ── 契约断言 ────────────────────────────────────────────────────────────────

# 8 个 schema = 4 组 calc 的 Request/Response（base 类 ⇒ 8 个 schema 各带该字段）
_OPEN_CHANNEL_SCHEMAS = [
    "ManningCalcRequest",
    "ManningCalcResponse",
    "SectionCalcRequest",
    "SectionCalcResponse",
    "CriticalCalcRequest",
    "CriticalCalcResponse",
    "JumpCalcRequest",
    "JumpCalcResponse",
    "OpenChannelCreateRequest",
    "OpenChannelUpdateRequest",
    "OpenChannelResultResponse",
]


@pytest.mark.parametrize("schema_name", _OPEN_CHANNEL_SCHEMAS)
def test_cross_section_json_not_bare(schema_name: str) -> None:
    """`cross_section_json` 必须是**有结构**的（不是裸 object）。"""
    node = _field_schema(schema_name, "cross_section_json")
    assert not _is_bare(node), (
        f"{schema_name}.cross_section_json 仍是裸 object ⇒ "
        f"前端拿不到结构（TODO-039）"
    )


def test_cross_section_schema_exposes_the_three_geometry_keys() -> None:
    """具名 schema 必须暴露服务层真正用到的 3 个几何键（RECT/TRAP/CIRC）。"""
    node = _field_schema("ManningCalcRequest", "cross_section_json")
    props = node.get("properties") or {}
    for key in ("bottom_width", "side_slope", "diameter"):
        assert key in props, f"断面 schema 缺 {key}（服务层在用 ⇒ 契约必须有）"


def test_cross_section_schema_documents_units() -> None:
    """每个几何键的 `description` 必须写**单位**（Review Focus #3）。

    ⚠️ 历史上 `p_mpa` vs `P_Pa` 的单位错是**类型系统发现不了**的
    ⇒ ⇒ ⇒ 单位必须写进契约，靠人读。
    """
    node = _field_schema("ManningCalcRequest", "cross_section_json")
    props = node.get("properties") or {}
    for key in ("bottom_width", "side_slope", "diameter"):
        desc = props[key].get("description") or ""
        assert "m" in desc, f"{key} 的 description 必须写单位（现在：{desc!r}）"


# ── 行为断言（不许因改 schema 而变行为） ───────────────────────────────────


async def test_rect_request_still_accepted_and_extra_keys_preserved(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """RECT 断面仍 201，且**未知键原样保留**（不许静默丢字段 ⇒ 不许改 hash）。"""
    body: dict[str, Any] = {
        "project_id": str(uuid.uuid4()),
        "workspace_id": str(uuid.uuid4()),
        "tag_number": "OC-SCHEMA-001",
        "channel_type": "RECT",
        "cross_section_json": {"bottom_width": 2.0, "vendor_note": "keep-me"},
        "flow_rate": 3.0649,
        "depth": 1.0,
        "velocity": 1.5325,
        "slope": 0.001,
        "manning_n": 0.013,
    }
    await grant_actor_project("test-user", uuid.UUID(body["project_id"]))

    r = await strict_client.post(
        "/api/v1/open-channel/manning/calculate",
        json=body,
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 201, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["cross_section_json"]["bottom_width"] == 2.0
    assert data["cross_section_json"]["vendor_note"] == "keep-me", (
        "未知键被丢 ⇒ 落库内容变 ⇒ record_hash 变 ⇒ 必须保留"
    )


async def test_trap_and_circ_geometry_keys_survive(
    grant_actor_project, strict_client, sample_user_token
) -> None:
    """TRAP（side_slope）/ CIRC（diameter）两个键也能过。"""
    for tag, ch_type, extra in (
        ("OC-SCHEMA-TRAP", "TRAP", {"bottom_width": 2.0, "side_slope": 1.5}),
        ("OC-SCHEMA-CIRC", "CIRC", {"diameter": 2.0}),
    ):
        body: dict[str, Any] = {
            "project_id": str(uuid.uuid4()),
            "workspace_id": str(uuid.uuid4()),
            "tag_number": tag,
            "channel_type": ch_type,
            "cross_section_json": extra,
            "flow_rate": 3.0649,
            "depth": 1.0,
            "velocity": 1.5325,
            "slope": 0.001,
            "manning_n": 0.013,
        }
        await grant_actor_project("test-user", uuid.UUID(body["project_id"]))
        r = await strict_client.post(
            "/api/v1/open-channel/manning/calculate",
            json=body,
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 201, f"{tag} got {r.status_code}: {r.text}"
        assert r.json()["cross_section_json"] == extra
