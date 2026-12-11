"""批 S2m · T2 —— **前向棘轮**：「新端点漏项目守卫 ⇒ 立刻红」。

## 这组测试在守什么

`TODO-128`（默认 `client` 把项目守卫 mock 成永远 True ⇒ 「端点缺项目守卫」
这类缺陷**一个都测不出来`）的另一半 ⇒ ⇒ ⇒ **增量**那半：

> 新端点漏守卫 ⇒ **没人拦**。

⇒ ⇒ ⇒ 这里做**前向棘轮** ⇒ ⇒ ⇒ **新增端点**若没接项目可见性控制
⇒ ⇒ ⇒ **立刻红** ⇒ ⇒ ⇒ 不用等「有人碰巧测到」。

## 端点集合从哪来（⚠️ 两个源 · 交叉）

⚠️ **不用 `docs/openapi.json`** —— 它是**导出产物** ⇒ ⇒ ⇒ 忘了 regen 就**滞后**
⇒ ⇒ ⇒ 新端点压根不在里面 ⇒ ⇒ ⇒ 棘轮**变瞎**（而它恰恰是本组要防的那件事）。
⇒ ⇒ ⇒ 这里**现场**从 FastAPI app 生成 spec（`app.openapi()`）⇒ ⇒ ⇒ 永远新鲜。
⇒ ⇒ ⇒ 端点的**守卫形态** ⇒ ⇒ ⇒ 仍来自审计工具（**源码解析**）⇒ ⇒ ⇒ 另一个源。
⇒ ⇒ ⇒ **两个源交叉** ⇒ ⇒ ⇒ 一个源瞎了 ⇒ ⇒ ⇒ 另一个能看出来（⇒ ⇒ ⇒ 规则 4）。

## 「有可见性控制」的口径

端点满足**任一**即算：

1. `state == "authz"` —— 有 **404 项目守卫**（`check_project_access_or_404` 等）；
2. `scoped_filters` 非空 —— 有**可见性过滤**（`authorized_project_ids` ·
   `visible_clause` · `project_member_exists`）⇒ ⇒ ⇒ 形状是「**看不见**」
   （列表里没有 / 详情查不到）⇒ ⇒ ⇒ 与 404 守卫**同样有效**。

⚠️ 两条**不是**同一种形状 ⇒ ⇒ ⇒ 审计工具**分档单列**（`scoped_filters` 字段）
⇒ ⇒ ⇒ 这里**两者都认** ⇒ ⇒ ⇒ 否则 service 层可见性的端点会被误判成「没守卫」。
"""

from __future__ import annotations

import sys
from functools import lru_cache

from fastapi import FastAPI

from scripts.audit_list_endpoints import enumerate_endpoints
from tests.conftest import (
    GLOBAL_RECORD_PARAMS,
    MIXED_RECORD_PARAMS,
    PROJECT_SCOPE_EXEMPTIONS,
    PROJECT_SCOPE_EXEMPTIONS_MIN,
    PROJECT_SCOPED_RECORD_PARAMS,
)

#: 契约里的方法名 ⇒ ⇒ ⇒ 只认这 6 个（HEAD/OPTIONS 之类不算端点）。
_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE"})

#: API 前缀 —— 审计工具的 path **不带**它 ⇒ ⇒ ⇒ 两边要归一。
_API_PREFIX = "/api/v1"


# ---------------------------------------------------------------------------
# 数据源
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _spec() -> dict:
    """**现场**生成 OpenAPI spec（不读导出的 `docs/openapi.json`）。

    ⚠️ 为什么现场生成：导出的那份是**产物** ⇒ ⇒ ⇒ 忘了 regen 就滞后
    ⇒ ⇒ ⇒ 新端点不在里面 ⇒ ⇒ ⇒ 棘轮变瞎。
    """
    from app.api.v1 import api_router

    app = FastAPI(title="PCS Ratchet")
    app.include_router(api_router)
    return app.openapi()


@lru_cache(maxsize=1)
def _ops() -> dict[tuple[str, str], dict]:
    """`(method, path)` → **操作对象**（path **不带** `/api/v1` 前缀）。"""
    out: dict[tuple[str, str], dict] = {}
    for path, item in _spec()["paths"].items():
        rel = path[len(_API_PREFIX):] if path.startswith(_API_PREFIX) else path
        for method, op in item.items():
            if method.upper() not in _METHODS:
                continue
            out[(method.upper(), rel)] = op
    return out


@lru_cache(maxsize=1)
def _states() -> dict[tuple[str, str], dict]:
    """`(method, path)` → 审计工具的一行（含 `state` 与 `scoped_filters`）。"""
    return {(r["method"], r["path"]): r for r in enumerate_endpoints()}


def _resolve_ref(spec: dict, node: dict | None) -> dict:
    if isinstance(node, dict) and "$ref" in node:
        name = node["$ref"].split("/")[-1]
        return spec.get("components", {}).get("schemas", {}).get(name, {})
    return node or {}


def _path_param_names(op: dict) -> set[str]:
    return {
        p["name"]
        for p in op.get("parameters", [])
        if p.get("in") == "path" and "name" in p
    }


def _carries_project_id(op: dict) -> bool:
    """请求里**带** `project_id`（path / query / body）。"""
    if "project_id" in _path_param_names(op):
        return True
    if any(
        p.get("in") == "query" and p.get("name") == "project_id"
        for p in op.get("parameters", [])
    ):
        return True
    body = op.get("requestBody")
    if not body:
        return False
    spec = _spec()
    for ct in body.get("content", {}).values():
        schema = _resolve_ref(spec, ct.get("schema"))
        if "project_id" in (schema.get("properties") or {}):
            return True
    return False


def _has_visibility_control(row: dict) -> bool:
    """端点**有没有**「看不见」的机制（404 守卫 **或** 可见性过滤）。"""
    return row.get("state") == "authz" or bool(row.get("scoped_filters"))


# ---------------------------------------------------------------------------
# 规则（写成函数 ⇒ ⇒ ⇒ 变异自证能直接调）
# ---------------------------------------------------------------------------
def _direct_scope_violations() -> list[str]:
    """规则 1 · **直接作用域**（请求带 `project_id`）⇒ 必须有可见性控制。"""
    states = _states()
    bad: list[str] = []
    for (method, path), op in _ops().items():
        if not _carries_project_id(op):
            continue
        if (method, path) in PROJECT_SCOPE_EXEMPTIONS:
            continue
        row = states.get((method, path))
        if row is None:
            bad.append(f"{method} {path} —— 审计工具没收录它")
        elif not _has_visibility_control(row):
            bad.append(
                f"{method} {path} —— state={row['state']} 且无可见性过滤"
            )
    return bad


def _record_scope_violations() -> list[str]:
    """规则 2 · **记录作用域**（路径参数名属项目域）⇒ 必须有可见性控制。"""
    states = _states()
    bad: list[str] = []
    for (method, path), op in _ops().items():
        scoped = _path_param_names(op) & (
            PROJECT_SCOPED_RECORD_PARAMS | MIXED_RECORD_PARAMS
        )
        if not scoped:
            continue
        if (method, path) in PROJECT_SCOPE_EXEMPTIONS:
            continue
        row = states.get((method, path))
        if row is None:
            bad.append(f"{method} {path} —— 审计工具没收录它")
        elif not _has_visibility_control(row):
            bad.append(
                f"{method} {path} —— 参数 {sorted(scoped)} · "
                f"state={row['state']} 且无可见性过滤"
            )
    return bad


def _unclassified_params() -> list[str]:
    """规则 3 · 每个路径参数名**必须**被分类（项目域 / 混合 / 全局）。"""
    names: set[str] = set()
    for op in _ops().values():
        names |= _path_param_names(op)
    return sorted(
        names
        - PROJECT_SCOPED_RECORD_PARAMS
        - MIXED_RECORD_PARAMS
        - GLOBAL_RECORD_PARAMS
    )


def _unaudited_endpoints() -> list[tuple[str, str]]:
    """规则 4 · 契约里有、审计工具**没收录** ⇒ ⇒ ⇒ 工具盲区 ⇒ ⇒ ⇒ 红。"""
    states = _states()
    return sorted(
        key
        for key in _ops()
        if key not in states and key not in PROJECT_SCOPE_EXEMPTIONS
    )


# ---------------------------------------------------------------------------
# 规则落地
# ---------------------------------------------------------------------------
def test_direct_project_scope_endpoints_have_visibility_control() -> None:
    """规则 1 · 请求带 `project_id` 的端点 ⇒ 必须有项目可见性控制。"""
    bad = _direct_scope_violations()
    assert not bad, (
        "这些端点的请求里带 `project_id`（= 项目维度）却**没有**可见性控制\n  "
        + "\n  ".join(bad)
    )


def test_record_scoped_endpoints_have_project_guard() -> None:
    """规则 2 · 路径参数属项目域的端点 ⇒ 必须有项目可见性控制。"""
    bad = _record_scope_violations()
    assert not bad, (
        "这些端点按路径参数指向**某个项目的记录**却**没有**可见性控制\n  "
        + "\n  ".join(bad)
    )


def test_every_path_parameter_is_classified() -> None:
    """规则 3 · 新参数名**必须**被归类 ⇒ ⇒ ⇒ 未分类 ⇒ 红。"""
    unknown = _unclassified_params()
    assert not unknown, (
        f"这些路径参数名**没被分类**：{unknown} ⇒ ⇒ ⇒ "
        "请归入 `PROJECT_SCOPED_RECORD_PARAMS` / `MIXED_RECORD_PARAMS` / "
        "`GLOBAL_RECORD_PARAMS`（在 `tests/conftest.py`）"
    )


def test_every_endpoint_is_covered_by_the_audit_tool() -> None:
    """规则 4 · 契约有 · 审计工具没有 ⇒ ⇒ ⇒ **工具盲区** ⇒ ⇒ ⇒ 红。

    ⚠️ 这条守的是「工具认不出这个端点」⇒ ⇒ ⇒ 它就**不会**进任何守卫台账
    ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（TODO-273 同款形状）。
    """
    missing = _unaudited_endpoints()
    assert not missing, (
        f"这些端点契约里有、审计工具没收录：{missing} ⇒ ⇒ ⇒ "
        "要么工具瞎了（修工具），要么端点没接守卫（补守卫）"
    )


def test_exemption_list_never_shrinks() -> None:
    """规则 5 · 豁免清单**只增不减** ⇒ ⇒ ⇒ 删一条立刻红。"""
    assert len(PROJECT_SCOPE_EXEMPTIONS) >= PROJECT_SCOPE_EXEMPTIONS_MIN, (
        f"豁免清单只剩 {len(PROJECT_SCOPE_EXEMPTIONS)} 条，"
        f"下限 {PROJECT_SCOPE_EXEMPTIONS_MIN} 条 ⇒ ⇒ ⇒ 有人把条目删了"
    )


def test_every_exemption_carries_a_reason() -> None:
    """每条豁免**必须**写理由 ⇒ ⇒ ⇒ 「没人知道为什么豁免」= 没人敢动它。"""
    for key, reason in PROJECT_SCOPE_EXEMPTIONS.items():
        assert reason and reason.strip(), f"{key} 没写理由"


def test_exemptions_only_cover_endpoints_that_exist() -> None:
    """豁免项**必须**指向真实存在的端点 ⇒ ⇒ ⇒ 免掉一个不存在的端点 = 白豁免。"""
    known = set(_ops()) | set(_states())
    for key in PROJECT_SCOPE_EXEMPTIONS:
        assert key in known, f"豁免项 {key} 指向的端点不存在"


# ---------------------------------------------------------------------------
# 非空自检 —— 「规则不是空转」
# ---------------------------------------------------------------------------
def test_the_rules_are_not_vacuous() -> None:
    """规则 1 / 2 **必须**各有主体 ⇒ ⇒ ⇒ 否则「集合名写错」= 规则空转。

    ⚠️ 为什么要这条：规则 2 的主体 = 「路径参数名 ∈ 项目域名单」的端点
    ⇒ ⇒ ⇒ 名单里**名字写错一个字** ⇒ ⇒ ⇒ 主体清零 ⇒ ⇒ ⇒ 规则 2 永远绿
    ⇒ ⇒ ⇒ ⇒ 而那正是「新增端点漏守卫」的最危险形态 ⇒ ⇒ ⇒ 必须自己盯住。
    """
    direct = [
        key for key, op in _ops().items() if _carries_project_id(op)
    ]
    record = [
        key
        for key, op in _ops().items()
        if _path_param_names(op)
        & (PROJECT_SCOPED_RECORD_PARAMS | MIXED_RECORD_PARAMS)
    ]
    assert len(direct) >= 100, (
        f"规则 1 的主体只剩 {len(direct)} 个端点 ⇒ ⇒ ⇒ 「带 project_id 的请求」"
        "识别逻辑坏了 ⇒ ⇒ ⇒ 规则 1 空转"
    )
    assert len(record) >= 100, (
        f"规则 2 的主体只剩 {len(record)} 个端点 ⇒ ⇒ ⇒ 参数名名单坏了"
        "⇒ ⇒ ⇒ 规则 2 空转"
    )


# ---------------------------------------------------------------------------
# 变异自证 —— 「这组测试不是摆设」
# ---------------------------------------------------------------------------
def test_mutating_the_audit_tool_is_detected(monkeypatch) -> None:
    """变异自证 ① · 从审计工具的登记表里**摘掉一个守卫**
    ⇒ ⇒ ⇒ 依赖它的记录作用域端点掉出 `authz`
    ⇒ ⇒ ⇒ **规则 2 必须报出来**。

    ⚠️ **测试侧观察点**：变异的是**审计工具的登记表**（不是生产代码）
    ⇒ ⇒ ⇒ **不削弱任何授权控制** ⇒ ⇒ ⇒ 效果等价。
    """
    import scripts.audit_list_endpoints as tool

    monkeypatch.setattr(
        tool,
        "AUTHZ_GUARDS",
        frozenset(
            g for g in tool.AUTHZ_GUARDS if g != "check_record_access_or_404"
        ),
    )
    # ⚠️ 审计结果**有缓存** ⇒ ⇒ ⇒ 不清缓存 ⇒ ⇒ ⇒ 变异**看不出来**
    # ⇒ ⇒ ⇒ 「棘轮失灵」的结论会是**假的**。
    _states.cache_clear()
    assert _record_scope_violations(), (
        "摘掉 `check_record_access_or_404` 后规则 2 仍然绿 ⇒ ⇒ ⇒ 棘轮失灵"
    )


def test_mutating_the_scope_filter_registry_is_detected(monkeypatch) -> None:
    """变异自证 ② · 从可见性过滤登记表里摘掉 `authorized_project_ids`
    ⇒ ⇒ ⇒ `GET /report/styles`（列表 · 按授权集合过滤）掉回「无可见性控制」
    ⇒ ⇒ ⇒ **规则 1 必须报出来**。"""
    import scripts.audit_list_endpoints as tool

    monkeypatch.setattr(
        tool,
        "SCOPE_FILTERS",
        frozenset(g for g in tool.SCOPE_FILTERS if g != "authorized_project_ids"),
    )
    _states.cache_clear()
    assert _direct_scope_violations(), (
        "摘掉 `authorized_project_ids` 后规则 1 仍然绿 ⇒ ⇒ ⇒ 棘轮失灵"
    )


def test_dropping_an_exemption_is_detected(monkeypatch) -> None:
    """变异自证 ③ · 删掉**一条豁免** ⇒ ⇒ ⇒ 两个后果都要看得见：

    ① 下限棘轮立刻报红；
    ② 该端点重新变成「要求可见性控制」⇒ ⇒ ⇒ 规则 4 把它报出来。"""
    dropped = ("POST", "/ai/explain")
    shrunk = {k: v for k, v in PROJECT_SCOPE_EXEMPTIONS.items() if k != dropped}
    monkeypatch.setattr(sys.modules[__name__], "PROJECT_SCOPE_EXEMPTIONS", shrunk)

    assert len(PROJECT_SCOPE_EXEMPTIONS) < PROJECT_SCOPE_EXEMPTIONS_MIN, (
        "删掉一条豁免后下限棘轮仍然绿 ⇒ ⇒ ⇒ 棘轮失灵"
    )
    assert dropped in _unaudited_endpoints(), (
        "删掉一条豁免后规则 4 没有把它报出来 ⇒ ⇒ ⇒ 规则 4 失灵"
    )
