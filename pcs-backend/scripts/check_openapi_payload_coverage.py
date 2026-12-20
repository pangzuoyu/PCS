"""API 载荷结构覆盖率闸 —— 前端类型能不能自动生成，就看这里。

## 它做什么

遍历 `app.openapi()` 的 `components.schemas`，找出所有**类型为 `object` 或
`array`、但没有 `properties` / `items`** 的字段 —— 它们在 OpenAPI 契约里
**没有结构定义**。

`pcs-frontend` 的类型靠 `openapi-typescript` 从 OpenAPI 生成
（`src/types/api.d.ts`，由 pre-commit 的 G-08 门禁自动同步）。对这类字段，
生成出来就是个光秃秃的 `object` / `any[]`，前端**只能继续手写类型** ——
那正是 TODO-039/041 想消灭的东西。

## 为什么是「只拦倒退」

同 `check_payload_model_coverage.py` 的理由，但这个闸**不需要登记表** ——
「这个载荷有没有定义」是 OpenAPI 自身的属性，不是人工映射判断，所以全部推导，
零维护。§3.4 那个闸需要登记表是因为它比对的两端（ORM comment ↔ Pydantic
description）都要人工声明对应关系；这里没有这个问题。

- `裸字段数 <= 基线` → 0
- `裸字段数 > 基线` → 1（有人新写了一个没定义的载荷）
- 已定义字段被改成裸的 → 1

基线只允许**往下调**，且下调必须在提交里说明是修好了哪几个。

## 现状

**权威值是下面的 `BASELINE_BARE_FIELDS` 与本脚本的运行输出，不要在别处硬写数字。**
（曾在本 docstring 与 SPEC §3.2.1 各抄一份 `259 schema / 141 字段`，两份都漂成了过期值 ——
schema 数与字段总数会随新增端点自然变化，只有 `BASELINE_BARE_FIELDS` 是闸门真正比较的量。）

跑一次看现状：

    uv run python scripts/check_openapi_payload_coverage.py

这与本体论 §3.4 约束① 是同一笔债的两个观测面：一个在 ORM 侧（JSONB 列无嵌套
Pydantic 模型），一个在 API 侧（本闸量到的裸字段数）。做完 §3.4 约束①，
这边自然下降。
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field

# 裸载荷字段数上限。只允许往下调（修好了就下调），涨了即视为倒退。
#
# ⚠️ **71 → 50 的下调说明**（批 4a · `TODO-039`）：
# 21 个裸字段补上了**具名 Pydantic 模型** ⇒ OpenAPI 里有了 `properties`
# ⇒ ⇒ ⇒ 前端 `openapi-typescript` 能生成结构（不再是 `object` / `any[]`）。
# 补的簇：
#   A1 明渠断面 `cross_section_json`（11 个 schema 共用 1 个模型）
#   A2 HEAT `input_json` / `output_json`（`HeatResultInput` / `HeatResultOutput`）
#   A3 重量估算 `segments` / `formula_ref`（`WeightSegments` / `WeightFormulaRefs`）
#   A4 换热器类别 `per_exchanger_category`（`ExchangerCategories`）
#   A5 烟气组分 `flue_gas_composition`（`FlueGasComposition`）
#   A7 管子系列 `dn_series_json`（`DnSeries`）
#   A6 六个计算链 result（`app/schemas/calc_results.py`）
#      pump / pipe / flash / psv / sep_equip / vessel
#
# ⚠️ **口径修订**（`TODO-356`）：带类型的 map
# （`dict[str, float]` ⇒ `additionalProperties: {type: number}`）已能被
# OpenAPI 工具生成具体类型 ⇒ **不再计成裸字段**；`additionalProperties: true`
# 与无 `additionalProperties` 的无结构 object 仍算裸。
# 实测 50 = 12 个类型化 map + 37 个无类型 map + 1 个无结构 object。
# 修口径后 50 → 38；随后 A6 的 6 个 result 载荷补结构 ⇒ 38 → 32。
#
# ⚠️ **口径修订（ce-code-review #10）**：`additionalProperties.$ref` 必须解析。
# 旧口径把 `$ref` 当成「有类型」⇒ `dict[str, JsonValue]`（`JsonValue: {}`）被误算为
# 类型化 map ⇒ 裸字段假性归零。修正后：
# - 5 个具体值类型 map 仍是类型化 map：util `consumption_json: dict[str,float]` ·
#   audit `orphan_records: dict[str,list[str]]` · stream
#   `composition_json: dict[str,float]` · pipe_codes
#   `input_segments|segments: dict[str,str]`
# - 27 个 `dict[str, JsonValue]` 是**真正的任意 JSON map**（值可为任意 JSON）；
#   无法给具体 schema ⇒ 显式登记为基线欠账（只许降不许涨）：
#   config `content_json` ×2 / `DiffResponse.added|removed|changed` ·
#   deliverable `record_snapshot_json` / `signature_summary_json` ·
#   pipe_codes `format_definition_json` ×3 · pipe_classes
#   `data|override|override_json|effective` · stream_symbols `override` ·
#   psv_standard_profiles `standard_refs_json` ×2 · imports `preview` ·
#   streams `UpdateStreamRequest.payload` · equip_lib `key_dimensions` ·
#   pipe_class `allowable_stress_json` ×3 · psv `scenario_params|sizing_params` ·
#   sep_equip `params` · `ValidationError.ctx`（OpenAPI 后处理）
BASELINE_BARE_FIELDS = 27

# 这些键出现任一即视为「已定义」，不计入裸字段
_TYPED_KEYS = ("$ref", "allOf", "oneOf", "anyOf", "prefixItems")


@dataclass
class Result:
    """一次检查的结论."""

    total_schemas: int = 0
    total_payload_fields: int = 0
    bare_fields: int = 0
    bare_by_schema: dict[str, list[str]] = field(default_factory=dict)

    @property
    def regression(self) -> bool:
        return self.bare_fields > BASELINE_BARE_FIELDS


def _resolve_ref(schema: dict, schemas: dict | None) -> dict:
    """解析本地 `$ref`（只解析 components.schemas）⇒ 空 schema 仍是空。"""
    seen: set[str] = set()
    current = schema
    while isinstance(current, dict) and schemas is not None:
        ref = current.get("$ref")
        if not isinstance(ref, str) or ref in seen:
            break
        if not ref.startswith("#/components/schemas/"):
            break
        seen.add(ref)
        name = ref.rsplit("/", 1)[-1]
        target = schemas.get(name)
        if not isinstance(target, dict):
            break
        current = target
    return current if isinstance(current, dict) else {}


def _has_typed_map(prop: dict, schemas: dict | None = None) -> bool:
    """`additionalProperties` 是否带结构（类型化 map）。

    ⚠️ `$ref` 必须**解析到目标 schema** 再判断 —— `JsonValue: {}` 是空 schema
    ⇒ 任意 JSON ⇒ 不算类型化（ce-code-review #10）。
    """
    ap = prop.get("additionalProperties")
    if not isinstance(ap, dict):
        return False
    resolved = _resolve_ref(ap, schemas)
    if not resolved:
        return False
    return bool(
        resolved.get("type")
        or resolved.get("properties")
        or resolved.get("items")
        or any(k in resolved for k in _TYPED_KEYS)
    )


def _is_bare(prop: dict, schemas: dict | None = None) -> bool:
    """该字段是否是「声明了 object/array 却没有结构」。

    ⚠️ 只看顶层 type 是 object/array —— 带类型的 `additionalProperties`
    （`dict[str, float]` ⇒ `{type: number}`）前端**能**生成类型 ⇒ 不算裸；
    `additionalProperties: true` / 缺省的无结构 object 仍算裸。
    传 `schemas` 时会解析 `additionalProperties.$ref`。
    """
    if any(k in prop for k in _TYPED_KEYS):
        return False
    if prop.get("type") not in ("object", "array"):
        return False
    # 有 properties（object）或 items（array）就是有结构
    if prop.get("properties") or prop.get("items"):
        return False
    return not _has_typed_map(prop, schemas)


def check() -> Result:
    """跑一次全量检查。"""
    from app.main import app

    schemas = app.openapi().get("components", {}).get("schemas", {})
    result = Result(total_schemas=len(schemas))
    for name, schema in sorted(schemas.items()):
        for field_name, prop in (schema.get("properties") or {}).items():
            if not isinstance(prop, dict):
                continue
            if prop.get("type") not in ("object", "array"):
                continue
            result.total_payload_fields += 1
            if _is_bare(prop, schemas):
                result.bare_fields += 1
                result.bare_by_schema.setdefault(name, []).append(field_name)
    return result


def main() -> int:
    r = check()
    pct = (
        0.0
        if r.total_payload_fields == 0
        else round(100.0 * (1 - r.bare_fields / r.total_payload_fields), 1)
    )
    print(
        f"API 载荷结构覆盖: {r.total_payload_fields - r.bare_fields}"
        f"/{r.total_payload_fields} ({pct}%)，基线要求裸字段 <= {BASELINE_BARE_FIELDS}"
    )
    print(
        f"当前: {r.bare_fields} 个裸 object/array（{r.total_schemas} 个 schema 全体扫描）"
    )

    if r.regression:
        print(f"\nFAIL: 裸载荷字段从 {BASELINE_BARE_FIELDS} 涨到 {r.bare_fields}，倒退 "
              f"{r.bare_fields - BASELINE_BARE_FIELDS} 个。")
        print("  闸没有登记表，说不出**是哪几个**新增的（只比总数）。")
        print("  定位方法：git stash 后再跑一次，或 "
              "`git diff HEAD~1 -- app/schemas app/api` 逐个核对新增字段。")
        print("  下面列的是**全部**欠账，不是新增的那几个：")
        _print_top(r, limit=15)
        return 1

    if r.bare_fields < BASELINE_BARE_FIELDS:
        print(
            f"\n提示: 裸字段已从 {BASELINE_BARE_FIELDS} 降到 {r.bare_fields}。"
            f"若是有意修复，请把 BASELINE_BARE_FIELDS 下调到 {r.bare_fields} 并在提交里说明。"
        )

    print(f"\n欠账明细（{r.bare_fields} 个，不阻断；修 §3.4 约束① 时自然下降）:")
    _print_top(r, limit=15)
    return 0


def _print_top(r: Result, limit: int) -> None:
    rows = sorted(r.bare_by_schema.items(), key=lambda kv: -len(kv[1]))
    for name, fields in rows[:limit]:
        shown = ", ".join(fields[:5]) + ("…" if len(fields) > 5 else "")
        print(f"  {name}: {len(fields)}  [{shown}]")
    if len(rows) > limit:
        rest = sum(len(v) for _, v in rows[limit:])
        print(f"  …… 另有 {len(rows) - limit} 个 schema，合计 {rest} 个字段")


if __name__ == "__main__":
    sys.exit(main())
