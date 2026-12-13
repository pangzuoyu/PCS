"""`GET /api/v1/equipment-list` 的 `equipment_status` **词表校验**（TODO-239②）。

## 为什么要有这条

前端（TODO-239①）已经把设备状态对齐到后端词表 **N / E / D / M / F**
⇒ ⇒ ⇒ 但**后端**那个过滤参数此前**不校验词表**（只有 `max_length=2`）
⇒ ⇒ ⇒ 传 `"A"`（前端**曾经**用的那套词表）⇒ ⇒ ⇒ 后端**照收不误**
⇒ ⇒ ⇒ 返回**空列表** ⇒ ⇒ ⇒ **不报错** ⇒ ⇒ ⇒ 用户读成「这个状态下没设备」
⇒ ⇒ ⇒ 而真相是「这个状态**不存在**」⇒ ⇒ ⇒ **静默空**比报错更难发现。

⇒ ⇒ ⇒ 这里把过滤参数**枚举化** ⇒ ⇒ ⇒ 非法值 ⇒ ⇒ ⇒ **422**
⇒ ⇒ ⇒ 契约里也**看得见**取值范围（不是裸 `string`）。

## 为什么契约面也要钉

前端生成的类型里，这个参数从 `string` 变成 **5 个字面量的并集**
⇒ ⇒ ⇒ 非法值在**类型层**就传不出去 ⇒ ⇒ ⇒ 但那依赖「契约真的滚过」
⇒ ⇒ ⇒ 所以本文件把契约里的 `enum` 也钉死 ⇒ ⇒ ⇒ **漂移即红**。

## ⚠️ 用 `strict_client` 而不是 `client`（TODO-141 棘轮）

本文件 2026-12-13 从 `client` 迁到 `strict_client` ⇒ ⇒ ⇒
① 「端点**有没有**项目守卫」这个维度**真的**被测到（`client` 会自动补授权
⇒ ⇒ ⇒ 端点缺守卫也照样绿）② `tests/api/v1/` 用 `client` 的文件数回到
棘轮上限（`CLIENT_FILE_BASELINE`）以内 ⇒ ⇒ ⇒ **只许降不许涨**。

⇒ ⇒ ⇒ 用 `strict_client` 时**必须**自己补授权（`grant_project`）⇒ ⇒ ⇒
否则带项目守卫的请求**全 404** —— 那不是 bug，是你没授权。
"""

from __future__ import annotations

from app.core.enums import EquipmentStatus

# ⚠️ **借用** `test_equip_list.py` 的最小 PWS fixture（不复制一份 ⇒ ⇒ ⇒
# 两处 fixture 漂移时不会各说各话）。pytest 会把**导入到模块命名空间**的
# fixture 当成本模块的 fixture 收集。
from tests.api.v1.test_equip_list import pws_setup_with_pump  # noqa: F401

#: 后端词表（`app/core/enums.py::EquipmentStatus`）⇒ ⇒ ⇒ 契约里应一字不差。
_EXPECTED_CODES = ["N", "E", "D", "M", "F"]


def _status_param_schema() -> dict:
    """契约里 `equipment_status` 查询参数的 schema（**解引用 + 摊开可空那一支**）。

    ⚠️ 参数的 schema 形状是 `anyOf: [{"$ref": "#/components/schemas/EquipmentStatus"}, {"type":"null"}]`
    ⇒ ⇒ ⇒ 枚举**不在参数里**，在**具名组件**里 ⇒ ⇒ ⇒ 必须解引用才读得到
    （这正是 bug-2113 要的形状：**契约产出带 enum 的具名组件**）。
    """
    from app.main import create_app

    spec = create_app().openapi()
    op = spec["paths"]["/api/v1/equipment-list"]["get"]
    param = next(
        p
        for p in op.get("parameters", [])
        if p.get("in") == "query" and p.get("name") == "equipment_status"
    )
    schema = param["schema"]
    if "anyOf" in schema:
        branches = [b for b in schema["anyOf"] if b.get("type") != "null"]
        assert len(branches) == 1, f"非预期的 anyOf 形状：{schema}"
        schema = branches[0]
    ref = schema.get("$ref")
    if ref:
        name = ref.rsplit("/", 1)[-1]
        return spec["components"]["schemas"][name]
    return schema


def test_contract_exposes_status_enum() -> None:
    """契约里 `equipment_status` 是**枚举**（不是裸 `string`）。"""
    schema = _status_param_schema()
    assert schema.get("enum") == _EXPECTED_CODES, (
        f"契约里的设备状态词表不对：{schema.get('enum')} ⇒ ⇒ ⇒ "
        f"应是 {_EXPECTED_CODES}（后端 `EquipmentStatus`）"
    )


def test_contract_enum_matches_backend_enum() -> None:
    """契约里的枚举 == 后端 `EquipmentStatus`（两边漂移即红）。"""
    backend = [e.value for e in EquipmentStatus]
    assert _status_param_schema().get("enum") == backend, (
        f"契约枚举 {backend} 与后端枚举不一致 ⇒ ⇒ ⇒ 前端类型会漂"
    )


async def test_illegal_status_is_422(strict_client, sample_user_token):
    """**非法**状态码 ⇒ ⇒ ⇒ 422（不是静默空列表）。"""
    r = await strict_client.get(
        "/api/v1/equipment-list",
        params={"equipment_status": "A"},
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 422, (
        f"非法设备状态码没被拒：{r.status_code} ⇒ ⇒ ⇒ "
        "前端曾用过 A/B/C/D ⇒ ⇒ ⇒ 这类值必须**报错**而不是静默空列表"
    )
    assert r.json().get("code") == "VALIDATION_ERROR", r.json()


async def test_legal_status_is_200(strict_client, sample_user_token):
    """合法状态码 ⇒ ⇒ ⇒ 200（词表校验不许把正常请求也拒了）。"""
    for code in _EXPECTED_CODES:
        r = await strict_client.get(
            "/api/v1/equipment-list",
            params={"equipment_status": code},
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 200, f"{code} 被拒了：{r.status_code} {r.text}"


async def test_status_filter_still_filters(strict_client, db_session, sample_user_token, pws_setup_with_pump, grant_project):
    """过滤**真的**生效（枚举化不许把过滤逻辑改没）。"""
    from app.services.equip_list.sync_service import sync_from_source
    from app.services.token_issuer import derive_user_id

    pws = pws_setup_with_pump
    await grant_project(derive_user_id("test-user"), pws["project_id"])
    await sync_from_source(
        source_module="PUMP",
        source_service="pump_service",
        source_record_id=pws["pump_id"],
        db=db_session,
    )

    r = await strict_client.get(
        "/api/v1/equipment-list",
        params={"equipment_status": "N"},
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["total"] >= 1
    assert all(
        item["equipment_status"] == "N" for item in r.json()["items"]
    ), r.json()["items"]

    r = await strict_client.get(
        "/api/v1/equipment-list",
        params={"equipment_status": "D"},
        headers={"Authorization": f"Bearer {sample_user_token}"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 0, r.json()
