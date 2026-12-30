"""**泛型守卫矩阵**（批 S1 · TODO-128）。

## 它替代什么

此前「哪些端点有项目守卫」只有**一张人工台账**（`AUDITED_PROJECT_SCOPED_ENDPOINTS`
19 条）⇒ ⇒ ⇒ **新端点不登记就没人知道**（merkel 就是这样漏掉的）。

⇒ ⇒ 本文件把「**每个带项目守卫的端点 ⇒ 无权时必须 404**」做成
⇒ ⇒ **数据驱动的矩阵**（端点集合来自 `docs/openapi.json` + 审计脚本）
⇒ ⇒ ⇒ **新端点自动进矩阵** ⇒ ⇒ ⇒ 漏不掉。

## 两条断言（缺一不可）

1. **无权 ⇒ 404**（与「不存在」逐字同形 ⇒ 枚举不出项目/记录）
2. **有权 ⇒ 不是守卫的 404**（**正向对照**）—— ⚠️ **只测第 1 条的话，
   「永远拒绝」的端点也能过** ⇒ ⇒ ⇒ 第 2 条是第 1 条的**牙齿**。

## 作用域分两个圈（这是本文件最重要的设计）

- **S1 · request-pid** —— **请求里带 `project_id`**（path / query / body）
  ⇒ ⇒ ⇒ 守卫的判据**完全由请求决定** ⇒ ⇒ ⇒ 造个「别人的项目」就能断
  ⇒ ⇒ ⇒ 本批：**全部断言**（无权 404 + 正向对照）
- **S2 · record-scoped** —— 请求里**没有** `project_id`
  ⇒ ⇒ ⇒ 项目是从**记录**里反查的 ⇒ ⇒ ⇒ 断「无权 ⇒ 404」得先造一条
  ⇒ ⇒ ⇒ **别人项目的记录** ⇒ ⇒ ⇒ 否则 404 是「记录不存在」而不是「守卫拒绝」
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **测了等于没测**
  ⇒ ⇒ ⇒ 本批：**登记 + 棘轮**（不许静默消失）⇒ 批 S2 逐模块补种子

⚠️ **为什么 S2 不硬测**：bug-2198 —— 守卫的 404 与「记录不存在」的 404
⇒ ⇒ ⇒ **逐字同形** ⇒ ⇒ ⇒ 只看状态码**分不出**是哪一种 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 「无权 ⇒ 404」在 S2 上**恒真** ⇒ ⇒ ⇒ 只能靠**种子**分 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 所以 S2 的断言必须是「**越权用户访问别人项目的记录 ⇒ 404**」。

## 三条容易踩的坑（都实测踩过）

- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ ⇒ 越权断言**恒绿**
  ⇒ ⇒ ⇒ 必须用 **`strict_client`**。
- ⚠️ **角色闸在项目守卫之前** ⇒ ⇒ 用 `DESIGNER` 打一个只放行
  `APPROVER` 的端点 ⇒ ⇒ ⇒ **403** ⇒ ⇒ ⇒ 连 404 都看不到
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本文件在运行时探测**能过角色闸的角色
  （静态 `require_roles(...)` 抽取**不够用** —— 仓里有
  `require_roles(actor, *_roles_for(StateTransition.X))` 这种**间接**写法）。
- ⚠️ **`SYSTEM_ADMIN` 会 bypass 项目守卫** ⇒ ⇒ ⇒ 用它发「无权」请求
  ⇒ ⇒ ⇒ **永远拿不到 404** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 兜底角色**绝不能**是 SYSTEM_ADMIN
  ⇒ ⇒ ⇒ （2026-12-09 实测：兜底用 SYSTEM_ADMIN ⇒ ⇒ ⇒ 端点返回 200
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 看起来像「守卫没生效」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 其实是**测试自己把守卫关掉了**）。
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from scripts.audit_list_endpoints import enumerate_endpoints
from tests.guard_matrix_common import S2_COVERED

BACKEND = Path(__file__).resolve().parents[3]
OPENAPI = BACKEND / "docs" / "openapi.json"

#: 探测用的角色候选（**不含 SYSTEM_ADMIN** ⇒ 免得 bypass 项目守卫）。
ROLE_CANDIDATES: tuple[str, ...] = (
    "DESIGNER",
    "PROCESS_CONTROLLER",
    "REVIEWER",
    "APPROVER",
    "CHECKER",
    "VIEWER",
)

#: **正向对照**通过（有权 ⇒ 不是守卫 404）的端点集合。
#:
#: ⚠️ **只允许增加**（棘轮 `test_positive_cases_never_shrink`）。
#:
#: ⚠️ 口径：**只要响应不是 404** 就算通过 ⇒ ⇒ ⇒ 因为 422 / 400 / 403（项目内
#: ⇒ ⇒ ⇒ 角色闸）/ 409 / 503 都证明**请求越过了项目守卫** ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ 「永远拒绝」的端点**进不来**。
POSITIVE_CASES: frozenset[tuple[str, str]] = frozenset(
    {
        ("DELETE", "/projects/{project_id}/pipe-code-configs/{config_id}"),
        ("DELETE", "/projects/{project_id}/signature-matrices/{module}"),
        ("GET", "/checklist/projects/{project_id}"),
        ("GET", "/checklist/projects/{project_id}/completeness"),
        ("GET", "/cool-tower/results"),
        # 批 C（2026-12-30）：后端-only 计算接 API 的 6 入口 × 3 端点。
        ("GET", "/cool-tower/tower-curve/results"),
        ("GET", "/cost-est/results"),
        ("GET", "/cv/as-2360-limit/results"),
        ("GET", "/cv/as-2360-sizing/results"),
        ("GET", "/deliverables"),
        ("GET", "/equipment-deletion-audit"),
        ("GET", "/equipment-list"),
        # 批 9（TODO-353）：只读预览端点（项目守卫 + 发布角色闸）⇒ 有权时返回 200 快照。
        ("GET", "/equipment-list/publish/preview"),
        ("GET", "/filtration/results"),
        ("GET", "/flare/results"),
        ("GET", "/open-channel/results"),
        ("GET", "/pipe-net/surge-pressure/results"),
        ("GET", "/projects/{project_id}"),
        ("GET", "/projects/{project_id}/bedd"),
        ("GET", "/projects/{project_id}/bedd/revisions"),
        # ⚠️ 批 S2h（TODO-129 后半）：端点补了项目守卫 ⇒ ⇒ ⇒ 「有权 ⇒ 非 404」
        # ⇒ ⇒ ⇒ 矩阵的**通用**正向对照跑得通（模板下载不需要领域种子）
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 进 `POSITIVE_CASES`（棘轮只许增不减）。
        ("GET", "/projects/{project_id}/imports/excel/template"),
        ("GET", "/projects/{project_id}/pipe-classes"),
        ("GET", "/projects/{project_id}/pipe-code-configs"),
        ("GET", "/projects/{project_id}/pipe-line-list"),
        ("GET", "/projects/{project_id}/pms"),
        ("GET", "/projects/{project_id}/psv/standard-profile"),
        ("GET", "/projects/{project_id}/signature-matrices"),
        ("GET", "/projects/{project_id}/stream-symbols"),
        ("GET", "/projects/{project_id}/streams"),
        ("GET", "/projects/{project_id}/version-sequence"),
        ("GET", "/psychro/results"),
        ("GET", "/restriction/hem/results"),
        ("GET", "/sep-equip/three-phase-separator/results"),
        ("GET", "/util/energy-summary"),
        ("GET", "/util/fuel-gas-items"),
        ("GET", "/util/gas-media-items"),
        ("GET", "/util/heat-exchange-items"),
        ("GET", "/util/low-temp-heat-items"),
        ("GET", "/util/power-items"),
        ("GET", "/util/results"),
        ("POST", "/checklist/projects/{project_id}/seed"),
        ("POST", "/cool-tower/heat-load-aggregator"),
        ("POST", "/cool-tower/merkel"),
        ("POST", "/common/heating-value/results"),
        ("POST", "/cool-tower/results"),
        ("POST", "/cool-tower/tower-curve/calculate"),
        ("POST", "/cool-tower/tower-curve/results"),
        ("POST", "/cv/as-2360-limit/calculate"),
        ("POST", "/cv/as-2360-limit/results"),
        ("POST", "/cv/as-2360-sizing/calculate"),
        ("POST", "/cv/as-2360-sizing/results"),
        ("POST", "/filtration/ergun/calculate"),
        ("POST", "/filtration/results"),
        ("POST", "/filtration/ruth-constant-pressure/calculate"),
        ("POST", "/filtration/ruth-constant-rate/calculate"),
        ("POST", "/flare/header-sizing"),
        ("POST", "/flare/kod-sizing"),
        ("POST", "/flare/results"),
        ("POST", "/flare/stack-design"),
        ("POST", "/flare/tip"),
        # multipart 端点 ⇒ 矩阵发真 multipart（`_send`）⇒ ⇒ ⇒ 可纳入正向对照。
        ("POST", "/heat/import-htri"),
        ("POST", "/open-channel/critical/calculate"),
        ("POST", "/open-channel/jump/calculate"),
        ("POST", "/open-channel/manning/calculate"),
        ("POST", "/open-channel/results"),
        ("POST", "/open-channel/section/calculate"),
        ("POST", "/pipe-codes/generate"),
        ("POST", "/pipe-net/surge-pressure/calculate"),
        ("POST", "/pipe-net/surge-pressure/results"),
        ("POST", "/pipe-codes/validate"),
        ("POST", "/projects/{project_id}/bedd/import/preview"),
        ("POST", "/projects/{project_id}/bedd/revisions"),
        ("POST", "/projects/{project_id}/imports/excel/preview"),
        ("POST", "/projects/{project_id}/imports/proii/preview"),
        ("POST", "/projects/{project_id}/pipe-classes/new"),
        ("POST", "/projects/{project_id}/pipe-code-configs"),
        ("POST", "/projects/{project_id}/pms"),
        ("POST", "/projects/{project_id}/pms/import"),
        ("POST", "/projects/{project_id}/psv/standard-profile"),
        ("POST", "/projects/{project_id}/signature-matrices"),
        ("POST", "/projects/{project_id}/stream-symbols"),
        ("POST", "/projects/{project_id}/stream-symbols/fork"),
        ("POST", "/projects/{project_id}/streams"),
        ("POST", "/projects/{project_id}/streams/validate"),
        ("POST", "/psychro/results"),
        ("POST", "/psychro/saturation-water-content/calculate"),
        ("POST", "/report/generate"),
        ("POST", "/restriction/hem/calculate"),
        ("POST", "/restriction/hem/results"),
        ("POST", "/sep-equip/three-phase-separator/calculate"),
        ("POST", "/sep-equip/three-phase-separator/results"),
        ("POST", "/util/aggregate"),
        ("POST", "/util/energy-summary/aggregate"),
        ("POST", "/util/fuel-gas-items"),
        ("POST", "/util/gas-media-items"),
        ("POST", "/util/heat-exchange-items"),
        ("POST", "/util/low-temp-heat-items"),
        ("POST", "/util/power-items"),
        ("POST", "/util/results"),
        ("POST", "/workspaces"),
        ("PUT", "/projects/{project_id}/bedd"),
    }
)

#: **「无权 ⇒ 404」都跑不了**的 S1 端点 ⇒ ⇒ **每条都要带原因**。
#:
#: ⚠️ **只允许减少**（棘轮 `test_deferred_cases_never_grow`）。
DEFERRED_DENIED: dict[tuple[str, str], str] = {
    # —— **角色闸只放行 SYSTEM_ADMIN** ⇒ ⇒ ⇒ 项目守卫被 **bypass**
    #    ⇒ ⇒ ⇒ 本端点的授权边界是**角色**而不是**项目** ⇒ ⇒ ⇒
    #    ⇒ ⇒ ⇒ 矩阵对它**测不出东西**（用 SYSTEM_ADMIN 请求永远过守卫）。
    (
        "POST",
        "/projects/{project_id}/apply-template",
    ): "角色闸 = 仅 SYSTEM_ADMIN ⇒ 项目守卫被 bypass",
    (
        "PATCH",
        "/projects/{project_id}/product-category",
    ): "角色闸 = 仅 SYSTEM_ADMIN ⇒ 项目守卫被 bypass",
    ("PATCH", "/projects/{project_id}/unit-system"): "角色闸 = 仅 SYSTEM_ADMIN ⇒ 项目守卫被 bypass",
    ("PATCH", "/projects/{project_id}/status"): "角色闸 = 仅 SYSTEM_ADMIN ⇒ 项目守卫被 bypass",
}

#: **正向对照跑不了**的 S1 端点 ⇒ ⇒ **每条都要带原因**。
#:
#: ⚠️ **只允许减少**（棘轮 `test_deferred_positive_never_grow`）。
DEFERRED_POSITIVE: dict[tuple[str, str], str] = {
    # —— **需要领域种子**（记录级）⇒ ⇒ ⇒ 有权时也是 404（「记录不存在」）
    #    ⇒ ⇒ ⇒ 要断「越权访问别人的记录 ⇒ 404」得先造一条**别人项目的记录**
    #    ⇒ ⇒ ⇒ ⇒ 属**批 S2**（record-scoped）的工作。
    ("GET", "/projects/{project_id}/pms/{item_id}"): "需 PMS 项种子（批 S2）",
    ("PATCH", "/projects/{project_id}/pms/{item_id}"): "需 PMS 项种子（批 S2）",
    ("PUT", "/projects/{project_id}/stream-symbols/{project_symbol_id}"): "需项目符号种子（批 S2）",
    (
        "DELETE",
        "/projects/{project_id}/stream-symbols/{project_symbol_id}",
    ): "需项目符号种子（批 S2）",
    ("POST", "/projects/{project_id}/pipe-classes/fork"): "需公司级等级种子（批 S2）",
    (
        "GET",
        "/projects/{project_id}/pipe-classes/{class_name}/effective",
    ): "需公司级等级种子（批 S2）",
    (
        "PUT",
        "/projects/{project_id}/pipe-classes/{project_class_id}/override",
    ): "需项目级等级种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-classes/{project_class_id}/submit",
    ): "需项目级等级种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-classes/{project_class_id}/approve",
    ): "需项目级等级种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-classes/{project_class_id}/reject",
    ): "需项目级等级种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-classes/{project_class_id}/publish",
    ): "需项目级等级种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-classes/{project_class_id}/obsolete",
    ): "需项目级等级种子（批 S2）",
    ("POST", "/projects/{project_id}/pipe-code-configs/fork"): "需管道代码模板种子（批 S2）",
    (
        "PUT",
        "/projects/{project_id}/pipe-code-configs/{config_id}",
    ): "需项目级管道代码配置种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-code-configs/{config_id}/submit",
    ): "需项目级管道代码配置种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-code-configs/{config_id}/approve",
    ): "需项目级管道代码配置种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-code-configs/{config_id}/reject",
    ): "需项目级管道代码配置种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-code-configs/{config_id}/publish",
    ): "需项目级管道代码配置种子（批 S2）",
    (
        "POST",
        "/projects/{project_id}/pipe-code-configs/{config_id}/obsolete",
    ): "需项目级管道代码配置种子（批 S2）",
    ("POST", "/projects/{project_id}/imports/proii/commit"): "需导入记录种子（批 S2）",
    ("POST", "/projects/{project_id}/imports/excel/commit"): "需导入记录种子（批 S2）",
    ("POST", "/pipe/calc-chain"): "需物流（stream）种子（批 S2）",
    ("POST", "/pipe/results"): "需物流（stream）种子（批 S2）",
    ("POST", "/pipe-net/solve"): "需物流（stream）种子（批 S2）",
    ("POST", "/pump/calc-chain"): "需物流（stream）种子（批 S2）",
    ("POST", "/pump/results"): "需物流（stream）种子（批 S2）",
    ("POST", "/report-builder/definitions/{def_id}/execute"): "需报表定义种子（批 S2）",
    # —— ⚠️ **引擎炸了**（不是守卫问题）⇒ ⇒ ⇒ `fluid_phase=LIQUID` 且缺
    #    ⇒ ⇒ ⇒ `SG` / `dP_bar`（契约里是 **可空**）⇒ ⇒ ⇒ `cv_engine.py:107`
    #    ⇒ ⇒ ⇒ `None <= 0` ⇒ ⇒ ⇒ **500**（本该是 422）⇒ ⇒ ⇒ 已登记 TODO。
    ("POST", "/cv/calculate"): "引擎对缺省 SG/dP_bar 抛 TypeError ⇒ 500（非守卫缺陷 · 已登记）",
    # ⚠️ **批 S2h**（TODO-129 后半）：端点补了项目守卫 ⇒ ⇒ ⇒ 变成 S1 端点
    # ⇒ ⇒ ⇒ 但它的**正向对照需要物流（stream）种子**（`source_stream_id`
    # ⇒ ⇒ ⇒ 必须是**真流**⇒ ⇒ ⇒ 否则引擎/落库炸）
    # ⇒ ⇒ ⇒ S1 矩阵**造不出**这个种子 ⇒ ⇒ ⇒ 正向对照**手写**在
    # ⇒ ⇒ ⇒ `tests/api/v1/test_guard_gaps_s2h.py`
    # ⇒ ⇒ ⇒（⇒ ⇒ ⇒ **不是**「没登记」⇒ ⇒ ⇒ 是「**换了地方**」）。
    (
        "POST",
        "/restriction/calculate",
    ): "正向对照需物流（stream）种子 ⇒ 见 test_guard_gaps_s2h.py（批 S2h）",
}


# ---------------------------------------------------------------------------
# 契约读取 + 约束感知的取值
# ---------------------------------------------------------------------------


def _schema_of(spec: dict[str, Any], comps: dict[str, Any], depth: int = 0) -> dict[str, Any]:
    if depth > 8 or not isinstance(spec, dict):
        return {}
    if "$ref" in spec:
        return _schema_of(comps.get(spec["$ref"].split("/")[-1], {}), comps, depth + 1)
    if "allOf" in spec:
        merged: dict[str, Any] = {}
        for sub in spec["allOf"]:
            merged.update(_schema_of(sub, comps, depth + 1))
        for k, v in spec.items():
            if k != "allOf":
                merged.setdefault(k, v)
        return merged
    if "anyOf" in spec:
        # ⚠️ `anyOf: [{type: number}, {type: null}]` ⇒ ⇒ ⇒ 取**第一个非 null**
        # ⇒ ⇒ ⇒ 分支（否则取到 None ⇒ ⇒ ⇒ 引擎拿 None 参与比较 ⇒ ⇒ ⇒ 500）。
        for sub in spec["anyOf"]:
            resolved = _schema_of(sub, comps, depth + 1)
            if resolved.get("type") != "null":
                merged = dict(resolved)
                for k, v in spec.items():
                    if k != "anyOf":
                        merged.setdefault(k, v)
                return merged
    return spec


def _props_of(spec: dict[str, Any], comps: dict[str, Any], depth: int = 0) -> dict[str, Any]:
    s = _schema_of(spec, comps, depth)
    out: dict[str, Any] = dict(s.get("properties") or {})
    for sub in s.get("allOf", []):
        out.update(_props_of(sub, comps, depth + 1))
    return out


def _is_file_prop(prop: dict[str, Any], comps: dict[str, Any], depth: int = 0) -> bool:
    """OpenAPI 里 multipart 的文件字段（`contentMediaType` 标二进制）。"""
    if depth > 8 or not isinstance(prop, dict):
        return False
    if "$ref" in prop:
        return _is_file_prop(comps.get(prop["$ref"].split("/")[-1], {}), comps, depth + 1)
    if prop.get("contentMediaType") == "application/octet-stream":
        return True
    for key in ("anyOf", "oneOf", "allOf"):
        if any(_is_file_prop(sub, comps, depth + 1) for sub in prop.get(key, [])):
            return True
    return False


def _lower_bound(s: dict[str, Any], typ: str) -> float | None:
    """取数值**下限**（含 `minimum` / `exclusiveMinimum` / `gt`）。"""
    lo: float | None = None
    if isinstance(s.get("minimum"), (int, float)):
        lo = float(s["minimum"])
    ex = s.get("exclusiveMinimum")
    if isinstance(ex, bool):
        if ex and lo is not None:
            lo += 1 if typ == "integer" else 0.1
    elif isinstance(ex, (int, float)):
        lo = float(ex) + (1 if typ == "integer" else 0.1)
    if isinstance(s.get("gt"), (int, float)):
        lo = float(s["gt"]) + (1 if typ == "integer" else 0.1)
    return lo


def _pattern_alternative(pattern: str) -> str | None:
    """从 `^(A|B|C)$` 这种**枚举式 pattern** 里取第一个合法值。

    ⚠️ 仓里不少枚举字段用 **pattern**（不是 `enum`）⇒ ⇒ ⇒ 不处理就是
    ⇒ ⇒ ⇒ **422** ⇒ ⇒ ⇒ 422 发生在**框架层** ⇒ ⇒ ⇒ 守卫根本没跑。
    """
    m = re.fullmatch(r"\^\((.+)\)\$", pattern)
    if not m:
        return None
    first = m.group(1).split("|")[0].strip()
    return first or None


def _sample(schema: dict[str, Any], comps: dict[str, Any], depth: int = 0) -> Any:
    """按 schema 造一个**类型正确、且满足约束**的最小值。

    ⚠️ **约束感知**是必须的：契约里的 `minimum` / `minItems` / `minLength`
    ⇒ ⇒ ⇒ 不遵守就是 **422** ⇒ ⇒ ⇒ 422 发生在**框架层**（守卫还没跑）
    ⇒ ⇒ ⇒ 越权断言**根本没执行**。
    """
    s = _schema_of(schema, comps, depth)
    if not s:
        return None
    if s.get("enum"):
        return s["enum"][0]
    if "const" in s:
        return s["const"]
    typ = s.get("type")
    if isinstance(typ, list):
        typ = next((t for t in typ if t != "null"), "string")
    if typ == "string":
        fmt = s.get("format")
        if fmt == "uuid":
            return str(uuid.uuid4())
        if fmt == "date-time":
            return "2026-01-01T00:00:00Z"
        if fmt == "date":
            return "2026-01-01"
        pat = s.get("pattern")
        if isinstance(pat, str):
            alt = _pattern_alternative(pat)
            if alt is not None:
                return alt
        return "probe" * max(1, int(s.get("minLength", 1)))
    if typ == "integer":
        lo = _lower_bound(s, "integer")
        return int(lo) if lo is not None else 1
    if typ == "number":
        lo = _lower_bound(s, "number")
        return float(lo) if lo is not None else 1.0
    if typ == "boolean":
        return False
    if typ == "array":
        n = max(int(s.get("minItems", 0)), 1)
        item = s.get("items") or {}
        return [_sample(item, comps, depth + 1) for _ in range(n)]
    if typ == "object" or "properties" in s:
        return _build_body(s, comps, depth + 1)
    return None


def _build_body(
    schema: dict[str, Any], comps: dict[str, Any], depth: int = 0
) -> dict[str, Any]:
    """按 schema 造 body（**必填字段** + `project_id`）。"""
    s = _schema_of(schema, comps, depth)
    props = _props_of(s, comps, depth)
    required = set(s.get("required") or [])
    out: dict[str, Any] = {}
    for name, sub in props.items():
        if name not in required and name != "project_id":
            continue
        out[name] = _sample(sub, comps, depth + 1)
    return out


# ---------------------------------------------------------------------------
# 端点集合
# ---------------------------------------------------------------------------


@dataclass
class Case:
    """一个矩阵格子。"""

    method: str
    path: str
    role: str
    project_id: str
    path_params: dict[str, str] = field(default_factory=dict)
    query: dict[str, str] = field(default_factory=dict)
    body: dict[str, Any] | None = None
    #: 该端点是否**需要** multipart / 特殊处理（⇒ 进 `DEFERRED`）。
    note: str = ""
    #: 该端点的请求体是 `multipart/form-data` ⇒ `_send` 发真 multipart。
    multipart: bool = False
    #: multipart 里的文件字段名（其余字段按普通表单字段发送）。
    file_fields: tuple[str, ...] = ()


#: **路径参数**的合法值覆盖（**不是** schema 能表达的 ⇒ ⇒ 手写）。
#:
#: ⚠️ `module` / `record_type` 的取值空间 = `calc_lineage.RECORD_TYPE_REGISTRY`
#: ⇒ ⇒ ⇒ 传非法值 ⇒ ⇒ ⇒ 端点先回 **422 RECORD_MODULE_UNKNOWN** ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ **守卫根本没跑** ⇒ ⇒ ⇒ 越权断言变成 no-op。
PATH_PARAM_OVERRIDES: dict[str, str] = {}

#: **请求体条件必填字段**的覆盖（schema 的 `required` 表达不了，由
#: `model_validator` 按 `calculation_mode` 校验）⇒ ⇒ ⇒ 不补齐就是 **422**
#: ⇒ ⇒ ⇒ 422 发生在框架层 ⇒ ⇒ ⇒ 守卫根本没跑 ⇒ ⇒ ⇒ 越权断言变 no-op。
#: 目前仅 flare legacy 模式需要。
BODY_FIELD_OVERRIDES: dict[str, dict[str, Any]] = {
    "/flare/header-sizing": {
        "relief_mass_flow_kgs": 1.0,
        "avg_temperature_k": 300.0,
        "avg_pressure_pa": 101325.0,
        "mw_kg_kmol": 20.0,
        "specific_heat_ratio": 1.2,
    },
    "/flare/kod-sizing": {
        "vapor_mass_flow_kgs": 1.0,
        "vapor_density_kg_m3": 1.0,
        "liquid_density_kg_m3": 800.0,
        "header_pressure_pa": 101325.0,
        "seal_pot_pressure_pa": 101325.0,
    },
    "/flare/stack-design": {
        "total_heat_release_mw": 10.0,
        "q_radiated_mw": 5.0,
        "receptor_distance_m": 50.0,
    },
    "/flare/tip": {
        "header_diameter_m": 0.3,
        "mw_kg_kmol": 20.0,
        "tip_temperature_k": 400.0,
        "tip_pressure_pa": 101325.0,
        "specific_heat_ratio": 1.2,
    },
    "/flare/dispersion": {
        "gas_release_rate_kg_s": 1.0,
        "molecular_weight_kg_kmol": 20.0,
        "release_height_m": 10.0,
        "wind_speed_m_s": 3.0,
        "pasquill_stability_class": "D",
        "ambient_temperature_k": 298.0,
        "downwind_distance_m": 100.0,
    },
    "/flare/noise": {
        "flame_power_kw": 1000.0,
        "receiver_distance_m": 100.0,
    },
}


def _init_path_param_overrides() -> None:
    from app.services.calc_lineage import RECORD_TYPE_REGISTRY

    # `PipingResult` 是 CIA 唯一纳入的记录类型 ⇒ ⇒ `change-impact` 的
    # `{record_type}` 必须用它（否则端点走「不在 CIA 范围」的早退分支）。
    sample = "PipingResult" if "PipingResult" in RECORD_TYPE_REGISTRY else None
    if sample is None and RECORD_TYPE_REGISTRY:
        sample = sorted(RECORD_TYPE_REGISTRY)[0]
    if sample:
        PATH_PARAM_OVERRIDES["module"] = sample
        PATH_PARAM_OVERRIDES["record_type"] = sample
    # 工作流类型（`GET /workflow-progress/{workflow_type}/{workflow_id}`）
    PATH_PARAM_OVERRIDES.setdefault("workflow_type", "SIGN")


_init_path_param_overrides()


def _build_cases() -> tuple[list[Case], list[tuple[str, str]]]:
    """⇒ ⇒ `(S1 格子, S2 端点)`。

    ⚠️ **S1 / S2 的判据 = 「请求里有没有 `project_id`」** —— 这是
    ⇒ ⇒ ⇒ 「守卫的判据是否完全由请求决定」的可计算近似。
    """
    spec = json.loads(OPENAPI.read_text(encoding="utf-8"))
    comps = spec.get("components", {}).get("schemas", {})
    paths = spec["paths"]
    s1: list[Case] = []
    s2: list[tuple[str, str]] = []
    for row in enumerate_endpoints():
        if row["state"] != "authz":
            continue
        op = paths.get("/api/v1" + row["path"], {}).get(row["method"].lower())
        if op is None:
            s2.append((row["method"], row["path"]))
            continue
        project_id = str(uuid.uuid4())
        has_project_id = False
        path_params: dict[str, str] = {}
        for prm in op.get("parameters", []):
            if prm.get("in") != "path":
                continue
            if prm["name"] == "project_id":
                path_params[prm["name"]] = project_id
                has_project_id = True
            elif prm["name"] in PATH_PARAM_OVERRIDES:
                path_params[prm["name"]] = PATH_PARAM_OVERRIDES[prm["name"]]
            else:
                path_params[prm["name"]] = str(_sample(prm.get("schema", {}), comps))
        query: dict[str, str] = {}
        for prm in op.get("parameters", []):
            if prm.get("in") != "query":
                continue
            if prm["name"] == "project_id":
                query[prm["name"]] = project_id
                has_project_id = True
                continue
            if prm["name"] == "owner_id":
                # ⚠️ `POST /workspaces` 的 `owner_id` **必须是令牌里的那个人**
                # ⇒ ⇒ ⇒ 随机 uuid ⇒ ⇒ ⇒ 403（业务校验早于项目守卫）。
                query[prm["name"]] = str(
                    uuid.uuid5(
                        uuid.NAMESPACE_DNS, f"matrix-{row['method']}-{row['path']}"
                    )
                )
                continue
            if not prm.get("required"):
                continue
            v = _sample(prm.get("schema", {}), comps)
            if v is not None:
                query[prm["name"]] = str(v)
        body: dict[str, Any] | None = None
        multipart = False
        file_fields: tuple[str, ...] = ()
        rb = op.get("requestBody")
        if rb:
            for ct_name, ct in rb.get("content", {}).items():
                body = _build_body(ct.get("schema", {}), comps)
                props = _props_of(ct.get("schema", {}), comps)
                if ct_name.startswith("multipart/form-data"):
                    multipart = True
                    file_fields = tuple(
                        name
                        for name, prop in props.items()
                        if _is_file_prop(prop, comps)
                    )
                if "project_id" in props:
                    body = dict(body or {})
                    body["project_id"] = project_id
                    has_project_id = True
                if body and "owner_id" in body:
                    # ⚠️ `POST /workspaces` 要求 `owner_id` = 当前用户
                    # ⇒ ⇒ ⇒ 不对齐就是 **403**（业务校验早于项目守卫）
                    # ⇒ ⇒ ⇒ 连 404 都看不到。
                    body["owner_id"] = str(
                        uuid.uuid5(
                            uuid.NAMESPACE_DNS, f"matrix-{row['method']}-{row['path']}"
                        )
                    )
                extra = BODY_FIELD_OVERRIDES.get(row["path"])
                if extra and body is not None:
                    body.update({k: v for k, v in extra.items() if k in props})
                break
        if not has_project_id:
            # ⚠️ **请求里没有 `project_id`** ⇒ ⇒ ⇒ 项目从**记录**反查
            # ⇒ ⇒ ⇒ 「无权 ⇒ 404」分不清是守卫拒绝还是记录不存在 ⇒ ⇒ ⇒
            # ⇒ ⇒ ⇒ 归 **S2**（批 S2 造记录种子再断）。
            s2.append((row["method"], row["path"]))
            continue
        s1.append(
            Case(
                method=row["method"],
                path=row["path"],
                role=ROLE_CANDIDATES[0],
                project_id=project_id,
                path_params=path_params,
                query=query,
                body=body,
                multipart=multipart,
                file_fields=file_fields,
            )
        )
    # ⚠️ **减去「S2 已覆盖」** ⇒ ⇒ ⇒ 台账只留**还没造种子**的那些
    # ⇒ ⇒ ⇒ （批 S2 起，S2 的断言在 `test_guard_matrix_s2.py` 里）
    remaining = [e for e in s2 if e not in S2_COVERED]
    return s1, remaining


S1_CASES, S2_ENDPOINTS = _build_cases()


def _case_id(case: Case) -> str:
    return f"{case.method} {case.path}"


def _url(case: Case) -> str:
    url = case.path
    for k, v in case.path_params.items():
        url = url.replace("{" + k + "}", v)
    return "/api/v1" + url


def _subject(case: Case) -> str:
    """稳定的 token subject ⇒ ⇒ 稳定的 `user_id`（uuid5(sub)）。"""
    return f"matrix-{case.method}-{case.path}"


def _user_id(case: Case) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, _subject(case))


# ---------------------------------------------------------------------------
# 种子
# ---------------------------------------------------------------------------


async def _seed_project(db, project_id: uuid.UUID, owner: uuid.UUID) -> None:
    """建 project + workspace（很多端点先取项目行 ⇒ 没行就 404）。

    ⚠️ **顺序**：先建 workspace（`project_id` 可空）⇒ 再建 project
    （`workspace_id` **NOT NULL** ⇒ 必须回填）⇒ 最后把 workspace 挂回 project。
    """
    from app.models.project import Project, Workspace

    workspace_id = uuid.uuid4()
    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type="FORMAL",
        owner_id=owner,
        project_id=None,
        name="matrix-ws",
    )
    db.add(ws)
    db.add(
        Project(
            project_id=project_id,
            workspace_id=workspace_id,
            project_no=f"MX-{project_id.hex[:8]}",
            project_name="matrix",
            owner_company="co",
            location="loc",
            project_type="CHEMICAL",
            design_phase="DESIGN",
        )
    )
    await db.flush()
    ws.project_id = project_id
    await db.flush()


#: **「别人」** —— 被种子的项目归它 ⇒ ⇒ ⇒ 调用者对它**没有**授权。
OTHER_USER = uuid.uuid5(uuid.NAMESPACE_DNS, "matrix-other-user")


# ---------------------------------------------------------------------------
# 请求
# ---------------------------------------------------------------------------


async def _send(client, case: Case, role: str) -> Any:
    """发一次请求（**角色闸 403** 与其它 403 区分开）。"""
    from app.core.security import create_access_token
    from app.services._sliding_window_rate_limit import clear_all_rate_limits

    token = create_access_token(subject=_subject(case), role=role)
    headers = {"Authorization": f"Bearer {token}"}
    clear_all_rate_limits()
    if case.multipart:
        files: dict[str, Any] = {}
        data: dict[str, Any] = {}
        for name, value in (case.body or {}).items():
            if name in case.file_fields:
                files[name] = (
                    f"probe-{name}.bin",
                    b"probe",
                    "application/octet-stream",
                )
            elif value is not None:
                data[name] = str(value)
        return await client.request(
            case.method,
            _url(case),
            params=case.query or None,
            data=data or None,
            files=files or None,
            headers=headers,
        )
    return await client.request(
        case.method,
        _url(case),
        params=case.query or None,
        json=case.body,
        headers=headers,
    )


def _is_role_gate(resp) -> bool:
    """403 且文案是「需要角色 …」⇒ ⇒ ⇒ **角色闸**（不是业务 403）。"""
    return resp.status_code == 403 and "需要角色" in resp.text


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case", S1_CASES, ids=_case_id)
@pytest.mark.asyncio
async def test_ungranted_caller_gets_404(case: Case, strict_client, db_session):
    """⚠️ **无权 ⇒ 404**（与「不存在」逐字同形）。

    ⇒ ⇒ 端点集合来自**审计脚本**（不是人工台账）⇒ ⇒ ⇒ 新端点自动进来。
    ⇒ ⇒ ⚠️ 种子是**别人的项目** ⇒ ⇒ ⇒ 404 来自**守卫拒绝**，
    ⇒ ⇒ ⇒ 而不是「项目不存在」（后者证明不了任何事）。
    """
    key = (case.method, case.path)
    if key in DEFERRED_DENIED:
        pytest.skip(f"显式暂缓：{DEFERRED_DENIED[key]}")

    await _seed_project(db_session, uuid.UUID(case.project_id), OTHER_USER)
    await db_session.commit()

    resp = None
    for role in ROLE_CANDIDATES:
        resp = await _send(strict_client, case, role)
        if not _is_role_gate(resp):
            break
    assert resp is not None
    assert resp.status_code == 404, (
        f"{_case_id(case)} 无权时返回 {resp.status_code}（期望 404）⇒ ⇒ "
        f"要么守卫没触发，要么请求没过框架层校验（{resp.text[:200]}）"
    )


@pytest.mark.parametrize("case", S1_CASES, ids=_case_id)
@pytest.mark.asyncio
async def test_granted_caller_is_not_guard_404(
    case: Case, strict_client, db_session, grant_project
):
    """⚠️ **正向对照** —— 有权 ⇒ **不是**守卫的 404。

    ⚠️ **只测「无权 ⇒ 404」的话，「永远拒绝」的端点也能过** ⇒ ⇒ ⇒
    ⇒ ⇒ 这一条是那一条的**牙齿** ⇒ ⇒ ⇒ 只对 `POSITIVE_CASES` 里的端点生效
    ⇒ ⇒ ⇒ 其余在 `DEFERRED`（带原因）⇒ ⇒ ⇒ 且棘轮盯着那个条数**不许增**。
    """
    key = (case.method, case.path)
    if key not in POSITIVE_CASES:
        reason = DEFERRED_POSITIVE.get(key) or DEFERRED_DENIED.get(key)
        pytest.skip(f"暂未纳入正向对照：{reason or '未登记'}")

    project_id = uuid.UUID(case.project_id)
    await _seed_project(db_session, project_id, _user_id(case))
    await db_session.commit()
    await grant_project(_user_id(case), project_id)

    resp = None
    for role in ROLE_CANDIDATES:
        resp = await _send(strict_client, case, role)
        if not _is_role_gate(resp):
            break
    assert resp is not None
    assert resp.status_code != 404, (
        f"{_case_id(case)} 有授权时仍返回 404 ⇒ ⇒ 守卫恒拒（或种子不足）"
    )


# ---------------------------------------------------------------------------
# D9-A · 正向断言：默认分支的码 **必须** == `PROJECT_NOT_FOUND`
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_guard_default_branch_code_is_project_not_found(db_session):
    """⚠️ **D9-A**（清理计划 §1.5）：默认分支的码 **必须** == `PROJECT_NOT_FOUND`。

    ⇒ ⇒ 有人把它改回 `HTTPException` ⇒ ⇒ ⇒ 信封码回到 `HTTP_404`
    ⇒ ⇒ ⇒ 而「项目不存在」是 `PROJECT_NOT_FOUND` ⇒ ⇒ ⇒ 码这一层又可区分
    ⇒ ⇒ ⇒ **存在性可枚举** ⇒ ⇒ ⇒ 这里当场红。

    ⚠️ 「默认分支」= **不传** `not_found_code` / `not_found_message`
    ⇒ ⇒ ⇒ 这是 112 处调用点的形状 ⇒ ⇒ ⇒ 它的码**就是**「无权」的码。
    """
    from app.api.v1._guard import check_project_access_or_404
    from app.services.exceptions import PcsError

    with pytest.raises(PcsError) as exc:
        await check_project_access_or_404(
            db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
        )
    assert exc.value.status == 404
    assert exc.value.code == "PROJECT_NOT_FOUND", (
        f"默认分支的码变成了 {exc.value.code!r} ⇒ ⇒ 前端按 code 分流 ⇒ ⇒ "
        f"「无权」与「不存在」又可区分 ⇒ ⇒ 存在性可枚举"
    )


def test_no_guard_call_site_passes_a_dict_not_found_message() -> None:
    """⚠️ **D12-C 的机器闸**：守卫的 `not_found_message` **必须**是 `str`。

    ⇒ ⇒ 传 dict ⇒ ⇒ 信封的 `message` 会变成 **Python 字面量**
    ⇒ ⇒ ⇒ `"{'code': …}"` ⇒ ⇒ ⇒ 客户端看到的是**垃圾串**。
    ⇒ ⇒ ⇒ 守卫入口现在会抛 `TypeError`（当场报错）
    ⇒ ⇒ ⇒ 但**别等运行到那一行才炸** ⇒ ⇒ ⇒ 这里**静态**拦住。
    """
    import ast

    api_dir = BACKEND / "app"
    offenders: list[str] = []
    for path in sorted(api_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            if name not in (
                "check_project_access_or_404", "check_record_access_or_404",
            ):
                continue
            for kw in node.keywords:
                if kw.arg == "not_found_message" and isinstance(kw.value, ast.Dict):
                    offenders.append(
                        f"{path.relative_to(BACKEND)}:{node.lineno}"
                    )
    assert not offenders, (
        "守卫的 `not_found_message` 被传成了 dict（信封的 message 会变成 Python 字面量）"
        f" ⇒ ⇒ 改传字符串 + `not_found_code`：{offenders}"
    )


# ---------------------------------------------------------------------------
# 棘轮
# ---------------------------------------------------------------------------


def test_deferred_cases_never_grow() -> None:
    """⚠️ **「无权 ⇒ 404」跑不了的暂缓清单只许减不许增**（「不许静默跳过」）。

    ⚠️ 基线 **4**（2026-12-24 · BEDD 导入批）：3 条 multipart 已由 `_send`
    改发真 multipart 并移入 `POSITIVE_CASES` ⇒ 只剩仅 SYSTEM_ADMIN 4。
    ⇒ ⇒ 每减少一条就把基线往下调一格 ⇒ ⇒ ⇒ 「以后再说」不能变成「永远不说」。
    """
    assert len(DEFERRED_DENIED) <= 4, (
        f"暂缓清单从 4 条变成了 {len(DEFERRED_DENIED)} 条 ⇒ ⇒ 要么把端点补上，"
        f"要么写清原因并更新棘轮基线"
    )
    for key, reason in DEFERRED_DENIED.items():
        assert reason.strip(), f"{key} 暂缓却没有写原因"


def test_deferred_positive_never_grow() -> None:
    """⚠️ **正向对照跑不了的暂缓清单只许减不许增**。

    ⚠️ 基线 **26**（2026-12-09 · 批 S1）：需领域种子 25 + 引擎 500 一条。
    ⚠️ 基线 **27**（2026-12-09 · 批 S2h · TODO-129 后半）：
    ⇒ ⇒ ⇒ **新露出的** `POST /restriction/calculate`（端点补了项目守卫
    ⇒ ⇒ ⇒ ⇒ 才变成 S1 端点）⇒ ⇒ ⇒ 正向对照**换了地方**（手写文件）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不是**「没做」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    """
    assert len(DEFERRED_POSITIVE) <= 29, (
        f"正向对照暂缓清单从 29 条变成了 {len(DEFERRED_POSITIVE)} 条 ⇒ ⇒ "
        f"要么把端点补上，要么写清原因并更新棘轮基线"
    )
    for key, reason in DEFERRED_POSITIVE.items():
        assert reason.strip(), f"{key} 暂缓却没有写原因"


def test_positive_cases_never_shrink() -> None:
    """⚠️ **正向对照只许增不减**（否则「永远拒绝」的端点会悄悄进来）。

    ⚠️ 基线 **73**（2026-12-09 · 批 S1 实测）。
    ⚠️ 基线 **74**（2026-12-09 · 批 S2h · TODO-129 后半）：
    ⇒ ⇒ ⇒ `GET /projects/{project_id}/imports/excel/template` 补了项目守卫
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    """
    assert len(POSITIVE_CASES) >= 92, (
        f"正向对照从 92 条变成了 {len(POSITIVE_CASES)} 条 ⇒ ⇒ "
        f"「永远拒绝」的端点可能悄悄进来了 ⇒ ⇒ 补回或写清理由"
    )


#: **显式豁免清单**（带项目守卫、但**故意**不进矩阵的端点）⇒ ⇒ **每条带理由**。
#:
#: ⚠️ **为什么需要它**：矩阵覆盖「全部带守卫的端点」是**硬要求**
#: ⇒ ⇒ ⇒ 但若将来有端点**确实**不该进矩阵（例如：守卫不在请求路径上、
#: ⇒ ⇒ ⇒ 或返回体逐字同形使得断言无意义）⇒ ⇒ ⇒ 必须**显式写下来 + 写理由**
#: ⇒ ⇒ ⇒ 而**不是**悄悄让它掉出覆盖范围（merkel 就是这样漏掉的）。
#:
#: ⚠️ 当前**为空**（2026-12-10 · 批 S2m 实测：**225** 个守卫端点
#: ⇒ ⇒ ⇒ 全部进了 ⇒ ⇒ ⇒ S1 矩阵 **112** + S2 台账 **1** + S2 已覆盖 **112**
#: ⇒ ⇒ ⇒ ⇒ 112 + 1 + 112 = 225 ⇒ ⇒ ⇒ 无一遗漏）。
#:
#: ⚠️ 守卫端点 **185 → 186**（2026-12-09 · 批 S2）：审计工具修掉「**跨模块**
#: 守卫」这条盲区后 ⇒ ⇒ ⇒ `GET /records/{module}/{record_id}/edits`
#: ⇒ ⇒ ⇒ 由 `role_only` 变 `authz`（它**确实**调了 `load_record`
#: ⇒ ⇒ ⇒ 守卫是真的 ⇒ ⇒ ⇒ 只是工具看不见）。
#:
#: ⚠️ 守卫端点 **186 → 225**（2026-12-10 · 批 S2m · T1）：审计工具再修两处盲区
#: ⇒ ⇒ ⇒ ① **认任意 router 变量**（`sim_imports_query.py` 的 `@project_router.get`
#: ⇒ ⇒ ⇒ 整条漏掉）· ② **认类方法守卫**（`DefinitionService(db).method()`
#: ⇒ ⇒ ⇒ 5 条被误判 `role_only`）⇒ ⇒ ⇒ 净增 **39** 条 ⇒ ⇒ ⇒
#: S1 **106 → 112** · S2 已覆盖 **79 → 112**。
#:
#: ⚠️ **批 S2e**：台账 **26 → 1** ⇒ ⇒ ⇒ 剩的**唯一**一条是
#: ⇒ ⇒ ⇒ `PATCH /workspaces/{workspace_id}/archive` ⇒ ⇒ ⇒ 它进**豁免清单**。
GUARD_EXEMPTIONS: dict[tuple[str, str], str] = {
    ("PATCH", "/workspaces/{workspace_id}/archive"): (
        "**角色闸要求 `SYSTEM_ADMIN`** ⇒ ⇒ ⇒ 而 `SYSTEM_ADMIN` **bypass** "
        "项目守卫（`check_project_access_or_404` 对它直接放行）"
        " ⇒ ⇒ ⇒ ⇒ ⇒ 项目守卫**永远不会被触发** ⇒ ⇒ ⇒ ⇒ ⇒ "
        "⇒ ⇒ 「无权 ⇒ 404」这条断言**永远造不出来**（唯一能过的角色就是管理员）"
        " ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒"
    ),
}


def test_every_guard_exemption_has_a_reason() -> None:
    """⚠️ **豁免必须写理由**（否则「豁免」就是「漏掉」的雅称）。"""
    for key, reason in GUARD_EXEMPTIONS.items():
        assert reason.strip(), f"{key} 被豁免却没有写理由"


def test_no_guarded_endpoint_is_silently_dropped() -> None:
    """⚠️ **反向棘轮**：带守卫的端点 ⇒ ⇒ 必须在矩阵、S2 台账、或豁免清单里。

    ⚠️ **这正是 merkel 漏掉的那条**（2026-12-08）⇒ ⇒ ⇒ 新端点不登记就红。
    """
    audited = {
        (r["method"], r["path"])
        for r in enumerate_endpoints()
        if r["state"] == "authz"
    }
    covered = {(c.method, c.path) for c in S1_CASES}
    known = covered | set(S2_ENDPOINTS) | set(S2_COVERED) | set(GUARD_EXEMPTIONS)
    missing = audited - known
    assert not missing, (
        f"这些端点有项目守卫，却既不在 S1 矩阵、也不在 S2 台账、也没写豁免理由："
        f"{sorted(missing)} ⇒ ⇒ 请补矩阵格子（S1）或台账（S2）或豁免理由"
    )


#: **人工台账里、但不在矩阵里**的端点（每条带理由）。
#:
#: ⚠️ **为什么台账 ⊃ 矩阵**：台账 `AUDITED_PROJECT_SCOPED_ENDPOINTS` 的口径是
#: ⇒ ⇒ 「**项目维度**的端点（已用 `strict_client` 审过）」⇒ ⇒ ⇒ 而矩阵的口径是
#: ⇒ ⇒ 「**审计工具能看见 404 项目守卫**的端点」⇒ ⇒ ⇒ 两者**不是同一个集合**
#: ⇒ ⇒ ⇒ 差集 = 「守卫在 **service 层**（跨模块 ⇒ 审计工具看不见）」的端点。
#:
#: ⚠️ 这些端点**不是没被审**（台账 + `strict_client` 断言都在）
#: ⇒ ⇒ ⇒ 只是**不进 404 守卫矩阵**（矩阵的判据是端点体里能看见守卫调用）。
#:
#: ⚠️ **批 S2g**：`publish` / `reject` **从这份差集里出去了**
#: ⇒ ⇒ ⇒ 审计工具修好「**类方法**里的守卫」盲区后 ⇒ ⇒ ⇒ 它们**看得见了**
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须**进矩阵（批 S2g 的 `report-builder` 族 **2** 条）
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 留着 ⇒ ⇒ ⇒ ⇒ 这份差集会**静默过期**
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 且自证用例
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `test_ledger_only_endpoints_really_have_no_endpoint_level_guard`
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 会**打脸**（它断言差集里的端点**不是** `authz`）。
#:
#: ⚠️⚠️ **键改成 `METHOD /path`**（批 S2g）—— **路径不够用了**：
#: ⇒ ⇒ ⇒ `POST /report-builder/definitions` 现在**看得见守卫** ⇒ ⇒ ⇒ 进了 S1 矩阵
#: ⇒ ⇒ ⇒ 而 `GET /report-builder/definitions`（**列表**）**仍然**是 role_only
#: ⇒ ⇒ ⇒ ⇒ **同一个路径 · 两个方法 · 两个结论**
#: ⇒ ⇒ ⇒ ⇒ 只按路径记账 ⇒ ⇒ ⇒ ⇒ **`GET` 那条被 `POST` 连坐**
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **假绿**（差集会以为自己退出了）。
LEDGER_ONLY_ENDPOINTS: dict[str, str] = {
    "GET /api/v1/report-builder/definitions": (
        "列表端点 · 按项目**过滤**（不是 404 守卫）⇒ ⇒ 守卫在 service 层"
    ),
    "GET /api/v1/report-builder/definitions/pending-review": (
        "队列端点 · 按项目 + 角色**过滤** ⇒ ⇒ 守卫在 service 层"
    ),
    # ⚠️ **批 S2h**（TODO-129 后半）：端点**按项目过滤**（不是 404 守卫）
    # ⇒ ⇒ ⇒ 「无权」的形状是「**看不见**」⇒ ⇒ ⇒ 断言是「**别人的行不许出现**」
    # ⇒ ⇒ ⇒ ⇒ 断言在 `tests/api/v1/test_guard_gaps_s2h.py`。
    "GET /api/v1/imports/expired": (
        "列表端点 · 按项目**过滤**（不是 404 守卫）⇒ ⇒ 过滤在端点体内"
    ),
}


def _ledger_only_paths() -> set[str]:
    """差集清单里的**路径**（去掉方法前缀）⇒ ⇒ 供「按路径记账」的地方用。"""
    return {key.split(" ", 1)[1] for key in LEDGER_ONLY_ENDPOINTS}


def test_every_ledger_only_endpoint_has_a_reason() -> None:
    """⚠️ **差集必须写理由**（否则「差集」就是「漏掉」的雅称）。"""
    for key, reason in LEDGER_ONLY_ENDPOINTS.items():
        assert reason.strip(), f"{key} 被排除出矩阵却没有写理由"


def test_ledger_only_endpoints_really_have_no_endpoint_level_guard() -> None:
    """⚠️ **自证**：差集里的端点**确实**没有端点级守卫（否则就该进矩阵）。

    ⚠️ **为什么要自证**：如果哪天有人给 `publish` 端点体里加了一行
    ⇒ ⇒ ⇒ `require_project_access_or_404` ⇒ ⇒ ⇒ 它**就该**进矩阵
    ⇒ ⇒ ⇒ 而这份差集清单会**静默过期** ⇒ ⇒ ⇒ 差集越拖越脏。
    """
    audited = {
        (r["method"], r["path"]): r
        for r in enumerate_endpoints()
        if r["state"] == "authz"
    }
    covered = (
        {(c.method, c.path) for c in S1_CASES}
        | set(S2_ENDPOINTS)
        | set(S2_COVERED)
    )
    for key in LEDGER_ONLY_ENDPOINTS:
        method, path = key.split(" ", 1)
        rel = path.removeprefix("/api/v1")
        assert (method, rel) not in covered, (
            f"{key} 已经在矩阵里了 ⇒ ⇒ ⇒ 请从差集清单里删掉它"
        )
        # ⚠️ 若它**已**被审计工具判成 `authz` ⇒ ⇒ ⇒ 说明端点体里已经看得见守卫
        # ⇒ ⇒ ⇒ 那它**必须**进矩阵（否则矩阵漏了一个有守卫的端点）。
        assert (method, rel) not in audited, (
            f"{key} 已被审计工具判成 authz（端点体里看得见守卫）"
            f" ⇒ ⇒ ⇒ 它必须进矩阵 ⇒ ⇒ 请删掉差集清单里的这一条"
        )


def test_the_audited_ledger_is_covered_by_the_matrix() -> None:
    """⚠️ **人工台账的每一条都要落在矩阵里（或差集清单里）**（防漂移）。"""
    from tests.conftest import AUDITED_PROJECT_SCOPED_ENDPOINTS

    # ⚠️ 台账用 `/api/v1` 前缀；审计脚本的路径**不带**前缀 ⇒ ⇒ 归一化。
    covered_paths = (
        {c.path for c in S1_CASES}
        | {p for _, p in S2_ENDPOINTS}
        | {p for _, p in S2_COVERED}
    )
    uncovered = [
        p
        for p in AUDITED_PROJECT_SCOPED_ENDPOINTS
        if p.removeprefix("/api/v1") not in covered_paths
        and p not in _ledger_only_paths()
    ]
    assert not uncovered, (
        f"台账里有这些端点，但矩阵/S2 台账/差集清单里都没有：{uncovered}"
        f" ⇒ ⇒ 台账与矩阵漂移了（一方改了另一方没改）"
    )


def test_matrix_covers_every_request_pid_endpoint() -> None:
    """⚠️ **矩阵必须覆盖全部「请求带 project_id」的守卫端点**（漏一条 = 漏一个洞）。"""
    audited = {
        (r["method"], r["path"]) for r in enumerate_endpoints() if r["state"] == "authz"
    }
    covered = {(c.method, c.path) for c in S1_CASES}
    s2 = set(S2_ENDPOINTS) | set(S2_COVERED)
    assert audited == covered | s2, (
        "带项目守卫的端点既不在 S1 矩阵、也不在 S2 台账里："
        f"{sorted(audited - covered - s2)}"
    )
    assert not (covered & s2), f"端点同时被算进 S1 和 S2：{sorted(covered & s2)}"


def test_s2_ledger_only_shrinks() -> None:
    """⚠️ **S2 台账只许减不许增**（每条都要在批 S2 里被「造种子 + 断言」替换掉）。

    ⚠️ **2026-12-09 · 批 S2（第二部分）**：基线 **60 → 47**。
    ⇒ ⇒ ⇒ 净变化 = **−14**（`records/{module}` 13 + `/edits` 1 已覆盖）
    ⇒ ⇒ ⇒ **但总数不是 −14** —— 审计工具修掉「跨模块守卫」盲区后
    ⇒ ⇒ ⇒ `GET /records/{module}/{record_id}/edits` 从 `role_only` 变 `authz`
    ⇒ ⇒ ⇒ **它自己进了 S2 台账**（原先它**根本不在**任何台账里
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」）⇒ ⇒ ⇒ 守卫端点 185 → **186**。

    ⚠️ **2026-12-09 · 批 S2（第三部分）**：基线 **47 → 38**。
    ⇒ ⇒ ⇒ 净变化 = **−9**（`records/piping` 6 + `change-impact` 3 已覆盖）
    ⇒ ⇒ ⇒ **总数只减 9** —— 这批**没有**新增守卫端点（工具没改）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 186 = 106 (S1) + 38 (S2 剩余) + 42 (S2 已覆盖)。

    ⚠️ **2026-12-09 · 批 S2（第四部分）**：基线 **38 → 26**。
    ⇒ ⇒ ⇒ 净变化 = **−12**（`util` 3 + `heat` 2 + `checklist` 1 + `supplier` 6 已覆盖）
    ⇒ ⇒ ⇒ 这批**同样没有**新增守卫端点（工具没改）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 186 = 106 (S1) + 26 (S2 剩余) + 54 (S2 已覆盖)。

    ⚠️ **2026-12-09 · 批 S2（第五部分 = S2e）**：基线 **26 → 1**。
    ⇒ ⇒ ⇒ 净变化 = **−25**（`deliverables` 8 · `cost-est` 4 · `imports` 3
    ⇒ ⇒ ⇒ `report` 3 · `flash` 3 · `sep-equip` 1 · `workflow-progress` 1
    ⇒ ⇒ ⇒ `workspaces` 1 · `equipment-list` 1 已覆盖）
    ⇒ ⇒ ⇒ 这批**同样没有**新增守卫端点（工具没改）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 186 = 106 (S1) + 1 (S2 剩余) + 79 (S2 已覆盖)。
    ⇒ ⇒ ⇒ 剩的**唯一**一条 = `PATCH /workspaces/{workspace_id}/archive`
    ⇒ ⇒ ⇒ ⇒ 它要 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 而管理员 **bypass** 项目守卫
    ⇒ ⇒ ⇒ ⇒ ⇒ 项目守卫**永远触发不了** ⇒ ⇒ ⇒ ⇒ ⇒ 进**豁免清单**（带理由）。
    ⚠️ **2026-12-10 · 批 S2m · T1**：审计工具修掉两处盲区 ⇒ 守卫端点
    ⇒ ⇒ ⇒ **186 → 225**（S1 **106 → 112** · S2 已覆盖 **79 → 112**）
    ⇒ ⇒ ⇒ ⇒ 台账**仍是 1 条**（那 39 条新端点全部进了矩阵）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 225 = 112 (S1) + 1 (S2 剩余) + 112 (S2 已覆盖)。
    """
    assert len(S2_ENDPOINTS) <= 1, (
        f"S2 台账从 1 条变成了 {len(S2_ENDPOINTS)} 条 ⇒ ⇒ "
        f"⇒ 要么把它移进 S1 矩阵，要么更新基线并说明理由"
    )


def test_s2_ledger_only_holds_exempted_endpoints() -> None:
    """⚠️ **S2 台账里剩下的，必须是**显式豁免**的那些（带理由）。

    ⇒ ⇒ ⇒ 否则台账就是个「什么都往里塞」的筐 ⇒ ⇒ ⇒ 而批 S2e 的**唯一**一条
    ⇒ ⇒ ⇒ （`PATCH /workspaces/{workspace_id}/archive`）**永远造不出断言**
    ⇒ ⇒ ⇒ ⇒ 因为它的角色闸要求 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 而管理员 **bypass** 项目守卫。
    """
    leftovers = set(S2_ENDPOINTS) - set(GUARD_EXEMPTIONS)
    assert not leftovers, (
        f"这些端点留在 S2 台账里，却**没有**豁免理由 ⇒ ⇒ "
        f"⇒ 要么给它们造种子（批 S2e），要么写豁免理由：{sorted(leftovers)}"
    )
