"""载荷结构契约 · A2/A3/A4/A5/A7 簇（批 4a）与 A6 簇（批 4 收口 · `TODO-039`）。

⚠️ **与 A1 的关系**：`tests/api/v1/test_open_channel_payload_schema.py` 钉的是
明渠断面那 11 个 schema；本文件钉**其余**已补结构的簇。

⚠️ **断言的是「有结构」，不是「某一种写法」**（同 A1 的口径）：
FastAPI 从 `response_model=` 装饰器**或**返回类型注解都能推出 ⇒
只撤装饰器它仍绿（正确的，契约没破）⇒ **两个都撤才转红**。

⚠️ **两条「不许变行为」的断言**（本文件比 A1 更严）：
① **未知键必须保留** —— 载荷 dict 原样落库并计入 `record_hash`
   ⇒ ⇒ ⇒ 一旦被静默丢掉 ⇒ 落库内容变 ⇒ 哈希变。
② **None 键不许出现** —— 客户端没传的键之前**根本不存在**
   ⇒ ⇒ ⇒ 模型化之后若多出 `xxx: null` ⇒ 落库 dict 变了 ⇒ 哈希变了
   ⇒ ⇒ ⇒ `changed_fields` 的 diff 也被 null 噪声污染。
"""
from __future__ import annotations

from typing import Any

import pytest

from app.main import app
from app.schemas.common import FlueGasComposition
from app.schemas.cool_tower import ExchangerCategories
from app.schemas.heat import HeatResultInput, HeatResultOutput, WeightSegments
from app.schemas.pipe_class import DnSeries

# ── OpenAPI 工具 ────────────────────────────────────────────────────────────


def _schemas() -> dict[str, Any]:
    return app.openapi()["components"]["schemas"]


def _resolve(node: Any, schemas: dict[str, Any]) -> dict[str, Any]:
    """把 OpenAPI 的 ``$ref`` / ``anyOf`` 展开成实际带 properties 的节点。

    ⚠️ **为什么还要展开 `anyOf`**：可选字段（`| None`）在 OpenAPI 里是
    `anyOf: [$ref, {type: null}]` ⇒ 只跟 `$ref` 会拿到一个没有 properties 的壳。
    """
    seen = 0
    while isinstance(node, dict) and seen < 10:
        seen += 1
        ref = node.get("$ref")
        if ref:
            node = schemas[ref.split("/")[-1]]
            continue
        branches = node.get("anyOf") or node.get("oneOf")
        if branches:
            picked = None
            for branch in branches:
                candidate = _resolve(branch, schemas)
                if candidate.get("properties"):
                    picked = candidate
                    break
            if picked is None:
                # 没有带 properties 的分支 ⇒ 取第一个非 null 分支
                for branch in branches:
                    if branch.get("type") != "null":
                        picked = _resolve(branch, schemas)
                        break
            if picked is not None:
                node = picked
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
    typed_map = isinstance(ap, dict) and bool(
        ap.get("type")
        or ap.get("properties")
        or ap.get("items")
        or any(k in ap for k in ("$ref", "allOf", "oneOf", "anyOf", "prefixItems"))
    )
    return not typed_map


# ── A2/A3/A4/A5/A7 与 A6 的「不再是裸 object」 ─────────────────────────────

_CLUSTERS: list[tuple[str, str, str]] = [
    # (簇, schema, 字段)
    ("A2", "HeatResultResponse", "input_json"),
    ("A2", "HeatResultResponse", "output_json"),
    ("A2", "ImportHtriResponse", "output_json"),
    ("A3", "WeightEstimateResponse", "segments"),
    ("A3", "WeightEstimateResponse", "formula_ref"),
    ("A3", "WeightEstimateResponse", "output_json"),
    ("A4", "HeatLoadAggregatorResponse", "per_exchanger_category"),
    ("A5", "HeatingValueCalcResponse", "flue_gas_composition"),
    ("A7", "PipeClassCreate", "dn_series_json"),
    ("A7", "PipeClassResponse", "dn_series_json"),
    ("A7", "PipeClassUpdate", "dn_series_json"),
    ("A6", "app__api__v1__pump__CalcChainResponse", "result"),
    ("A6", "app__api__v1__pipe__CalcChainResponse", "result"),
    ("A6", "app__api__v1__flash__CalculateResponse", "result"),
    ("A6", "app__api__v1__psv__CalculateResponse", "result"),
    ("A6", "app__api__v1__sep_equip__CalculateResponse", "result"),
    ("A6", "app__api__v1__vessel__CalculateResponse", "result"),
]


@pytest.mark.parametrize(
    ("cluster", "schema_name", "field"),
    _CLUSTERS,
    ids=[f"{c}-{s}-{f}" for c, s, f in _CLUSTERS],
)
def test_payload_field_not_bare(cluster: str, schema_name: str, field: str) -> None:
    """已补结构的载荷字段必须是**有结构**的（不是裸 object）。"""
    node = _field_schema(schema_name, field)
    assert not _is_bare(node), (
        f"[{cluster}] {schema_name}.{field} 仍是裸 object ⇒ "
        f"前端拿不到结构（TODO-039）"
    )


# ── 键集必须暴露（前端要靠它生成类型） ─────────────────────────────────────


def test_heat_output_exposes_the_four_known_keys() -> None:
    """`output_json` 的 4 个已知键必须在契约里（键集来自写入方，不是猜的）。"""
    node = _field_schema("HeatResultResponse", "output_json")
    props = node.get("properties") or {}
    for key in ("status", "total_weight_kg", "weight_segments", "weight_formula_ref"):
        assert key in props, f"output_json 缺 {key}（写入方在写 ⇒ 契约必须有）"


def test_heat_weight_segments_exposes_the_nine_components() -> None:
    """`weight_segments` 的 9 个分量键必须在契约里。"""
    node = _field_schema("HeatResultResponse", "output_json")
    segs = _resolve(node["properties"]["weight_segments"], _schemas())
    props = segs.get("properties") or {}
    for key in (
        "shell_cylinder_kg",
        "shell_heads_kg",
        "shell_flanges_kg",
        "shell_nozzles_kg",
        "shell_saddles_kg",
        "shell_total_kg",
        "tube_kg",
        "baffle_kg",
        "channels_kg",
    ):
        assert key in props, f"weight_segments 缺 {key}"


def test_weight_estimate_segments_exposes_the_nine_segments() -> None:
    """`segments` 的 9 段键必须在契约里（之前是索引签名 dict）。"""
    node = _field_schema("WeightEstimateResponse", "segments")
    props = node.get("properties") or {}
    for key in (
        "shell_cylinder",
        "shell_heads",
        "shell_flanges",
        "shell_nozzles",
        "shell_saddles",
        "shell_total",
        "tube",
        "baffle",
        "channels",
    ):
        assert key in props, f"segments 缺 {key}"


def test_exchanger_categories_exposes_the_three_categories() -> None:
    """换热器类别的值域必须在契约里（ORM 注释 `SHELL_TUBE/AIR_COOL/PLATE`）。"""
    node = _field_schema("HeatLoadAggregatorResponse", "per_exchanger_category")
    props = node.get("properties") or {}
    for key in ("SHELL_TUBE", "AIR_COOL", "PLATE"):
        assert key in props, f"per_exchanger_category 缺 {key}"


def test_flue_gas_composition_exposes_the_five_components() -> None:
    """烟气组分的 5 个键必须在契约里（服务层实际构造的 5 个）。"""
    node = _field_schema("HeatingValueCalcResponse", "flue_gas_composition")
    props = node.get("properties") or {}
    for key in ("CO2", "H2O", "SO2", "N2", "O2"):
        assert key in props, f"flue_gas_composition 缺 {key}"


def test_flue_gas_composition_fields_are_required_numeric_fractions() -> None:
    """五字段必填 `number`（0..1），不是可选 nullable。"""
    import pytest
    from pydantic import ValidationError

    node = _field_schema("HeatingValueCalcResponse", "flue_gas_composition")
    props = node.get("properties") or {}
    assert set(node.get("required") or []) == {"CO2", "H2O", "SO2", "N2", "O2"}
    for key in ("CO2", "H2O", "SO2", "N2", "O2"):
        assert props[key].get("type") == "number"
    with pytest.raises(ValidationError):
        FlueGasComposition(CO2=0.1, H2O=0.1, SO2=0.0, N2=0.8)
    with pytest.raises(ValidationError):
        FlueGasComposition(CO2=1.1, H2O=0.0, SO2=0.0, N2=0.0, O2=0.0)
    composed = FlueGasComposition(CO2=0.1, H2O=0.1, SO2=0.0, N2=0.75, O2=0.05)
    assert composed.model_dump() == {
        "CO2": 0.1, "H2O": 0.1, "SO2": 0.0, "N2": 0.75, "O2": 0.05,
    }


def test_dn_series_exposes_min_and_max() -> None:
    """`dn_series_json` 的键集 = `{min, max}`。"""
    node = _field_schema("PipeClassResponse", "dn_series_json")
    props = node.get("properties") or {}
    for key in ("min", "max"):
        assert key in props, f"dn_series_json 缺 {key}"


def test_a6_result_shapes_expose_known_keys() -> None:
    """A6 六个 result 的关键键必须在契约里（键集来自服务层实际输出）。"""
    cases = {
        ("app__api__v1__pump__CalcChainResponse", "result"): (
            "selection",
            "npsha",
            "operating_point",
            "overall_check_result",
        ),
        ("app__api__v1__pipe__CalcChainResponse", "result"): (
            "total_dp_pa",
            "dp_per_segment_pa",
            "flow_regimes",
            "check_result",
        ),
        ("app__api__v1__flash__CalculateResponse", "result"): (
            "vapor_fraction",
            "y_vapor",
            "x_liquid",
            "T_sat_K",
            "P_sat_Pa",
        ),
        ("app__api__v1__psv__CalculateResponse", "result"): (
            "relief_case",
            "aggregate",
            "relief_area",
            "orifice",
            "formula_ref_json",
            "valve_type",
        ),
        ("app__api__v1__sep_equip__CalculateResponse", "result"): (
            "D_cylinder_m",
            "pad_area_m2",
            "settling_velocity_ms",
        ),
        ("app__api__v1__vessel__CalculateResponse", "result"): (
            "sizing",
            "hydraulics",
            "sizing_spec",
        ),
    }
    for (schema_name, field), keys in cases.items():
        props = _field_schema(schema_name, field).get("properties") or {}
        if schema_name.endswith("sep_equip__CalculateResponse"):
            # 三个分支的键并集（anyOf 中每支各有一组）
            branches = _schemas()[schema_name]["properties"][field]["anyOf"]
            props = {}
            for branch in branches:
                props.update(_resolve(branch, _schemas()).get("properties") or {})
        for key in keys:
            assert key in props, f"{schema_name}.{field} 缺 {key}"


# ── 行为断言：形状与「改 schema 之前」逐字同形 ─────────────────────────────


def test_none_keys_are_absent_from_the_serialized_payload() -> None:
    """没传的键**不存在**（不是 `null`）⇒ 落库 dict 与改 schema 之前逐字同形。"""
    assert HeatResultOutput().model_dump() == {}
    assert HeatResultInput().model_dump() == {}
    assert WeightSegments().model_dump() == {}
    assert ExchangerCategories().model_dump() == {}
    assert DnSeries().model_dump() == {}


def test_unknown_keys_are_preserved() -> None:
    """未知键必须**保留**（落库内容变 ⇒ `record_hash` 变 ⇒ 不许丢）。"""
    dumped = HeatResultOutput(**{"status": "OK", "vendor_note": "keep-me"}).model_dump()
    assert dumped == {"status": "OK", "vendor_note": "keep-me"}


def test_present_values_survive_roundtrip() -> None:
    """已给的键必须原样保留（值不被改写）。"""
    dumped = HeatResultOutput(
        total_weight_kg=1234.5,
        weight_segments={"shell_cylinder_kg": 100.0, "vendor_note": "x"},
    ).model_dump()
    assert dumped == {
        "total_weight_kg": 1234.5,
        "weight_segments": {"shell_cylinder_kg": 100.0, "vendor_note": "x"},
    }
