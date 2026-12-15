"""共享真相源 `source_modules` 的守卫（2026-12-15 · 裁决实施批 C · `TODO-238`）。

## 为什么有这个文件

`_MODULE_DISPATCH`（8 个 source_module → ORM 类 + id 列）原先**只**住在
`app/services/equip_list/source_resolver.py` ⇒ ⇒ ⇒ CIA 引擎想按
**记录类名**反查模块（设备联动要）就**只能复制一张表** ⇒ ⇒ ⇒ 两张表必然漂移。

⇒ 本文件钉住「真相源」的三件事：

1. **每个 spec 的 `id_col` 必须真在 ORM 类上**
   —— ⚠️ `HEAT` 原先写的是 `heat_id`，而 `HeatResult` 的主键是
   **`heat_exchanger_id`** ⇒ ⇒ ⇒ `get_source_record("HEAT", …)` 抛
   `AttributeError` ⇒ ⇒ ⇒ **HEAT 设备同步一直是坏的**（`heat_id` 只是
   `app/api/v1/heat.py` 里的**路径参数名**，不是列）。
2. **`auto_sync` 集合 == SPEC P7 §4.3 的词表**
   （C-16 甘醇脱水塔「默认不自动进设备表」；§4.1 数据流只列 PUMP/VESSEL/HEAT/PSV/CV）。
3. **按类名反查**（`find_spec_by_record_type`）拿得到模块 ⇒ 设备联动靠它路由。
"""

from __future__ import annotations

import uuid

import pytest

from app.models.calc import HeatResult, PumpResult
from app.services.equip_list.source_modules import (
    SOURCE_MODULE_SPECS,
    UnsupportedSourceModuleError,
    find_spec_by_record_type,
    get_source_spec,
)

#: SPEC P7 §4.3 + §4.1：参与「自动同步（CHECKED 触发）」的模块。
SPEC_AUTO_SYNC_MODULES = frozenset(
    {"PUMP", "VESSEL", "HEAT", "PSV", "CV", "COOL_TOWER"}
)

#: 全部 8 个模块（dispatcher 覆盖范围）。
ALL_MODULES = frozenset(
    {
        "PUMP",
        "VESSEL",
        "HEAT",
        "PSV",
        "CV",
        "COOL_TOWER",
        "PSYCHRO",
        "OPEN_CHANNEL",
    }
)


def test_真相源覆盖_8_个模块():
    assert {s.module for s in SOURCE_MODULE_SPECS} == ALL_MODULES


def test_每个模块的_id_col_真在_ORM_类上():
    """⚠️ **钉死 HEAT 那类错**：id_col 写错 ⇒ 运行期 `AttributeError` ⇒ 同步整条路断。"""
    for spec in SOURCE_MODULE_SPECS:
        assert hasattr(spec.orm_cls, spec.id_col), (
            f"{spec.module}: {spec.orm_cls.__name__} 没有列 {spec.id_col!r}"
            " ⇒ ⇒ ⇒ 取来源记录会抛 AttributeError"
        )


def test_HEAT_的_id_col_是_heat_exchanger_id():
    """`HeatResult` 的主键是 `heat_exchanger_id`；`heat_id` 只是路径参数名（不是列）。"""
    spec = get_source_spec("HEAT")
    assert spec.id_col == "heat_exchanger_id"
    assert not hasattr(HeatResult, "heat_id"), (
        "HeatResult 上不该有 heat_id 列（若哪天有了，本 guard 要重新裁决）"
    )


def test_auto_sync_模块集合_等于_SPEC_词表():
    """C-16 甘醇脱水塔（PSYCHRO）默认**不**自动进设备表；OPEN_CHANNEL 也不在 §4.1 数据流里。"""
    got = {s.module for s in SOURCE_MODULE_SPECS if s.auto_sync}
    assert got == SPEC_AUTO_SYNC_MODULES


def test_find_spec_by_record_type_按类名反查():
    assert find_spec_by_record_type("PumpResult").module == "PUMP"
    assert find_spec_by_record_type("HeatResult").module == "HEAT"
    # 不在 dispatcher 内的类型 ⇒ None（不抛）
    assert find_spec_by_record_type("FlashResult") is None
    assert find_spec_by_record_type("不存在的类") is None


def test_不支持的模块抛_UnsupportedSourceModuleError():
    with pytest.raises(UnsupportedSourceModuleError):
        get_source_spec("PIPING")


@pytest.mark.asyncio
async def test_HEAT_来源记录能取到(db_session):
    """RED（改代码前）：`AttributeError: type object 'HeatResult' has no attribute 'heat_id'`。"""
    from app.services.equip_list.source_resolver import get_source_record

    heat_id = uuid.uuid4()
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    db_session.add(
        HeatResult(
            heat_exchanger_id=heat_id,
            project_id=project_id,
            workspace_id=workspace_id,
            tag_number="E-1001",
            exchanger_category="PLATE",
            design_conditions_json={},
            input_json={},
            output_json={},
        )
    )
    await db_session.commit()

    got = await get_source_record("HEAT", heat_id, db_session)
    assert got is not None
    assert got.heat_exchanger_id == heat_id


@pytest.mark.asyncio
async def test_HEAT_来源签署状态能批量取到(db_session):
    """`get_source_sign_statuses` 对 HEAT 此前同样抛 `AttributeError`（同一处错）。"""
    from app.core.enums import RecordSignStatus9
    from app.services.equip_list.source_resolver import get_source_sign_statuses

    heat_id = uuid.uuid4()
    db_session.add(
        HeatResult(
            heat_exchanger_id=heat_id,
            project_id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            tag_number="E-1002",
            exchanger_category="PLATE",
            design_conditions_json={},
            input_json={},
            output_json={},
            sign_status=RecordSignStatus9.CHECKED,
        )
    )
    await db_session.commit()

    got = await get_source_sign_statuses(db_session, [("HEAT", heat_id)])
    assert got[("HEAT", heat_id)] == "CHECKED"


def test_PUMP_的_id_col_是_pump_id():
    """顺带钉住一条「本来就对」的（防止整张表被改坏）。"""
    spec = get_source_spec("PUMP")
    assert spec.id_col == "pump_id"
    assert spec.orm_cls is PumpResult
