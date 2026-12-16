"""配置 / 模板治理面 —— **跨语言契约快照**（裁决实施批 G · `TODO-326`）。

## 为什么要有这个模块

批 F 的评审**实测抄错四处**（401 域码 · CATEGORY_2 双段签 · 错误信封四件套 ·
`obsolete` 的三个来源态）⇒ ⇒ ⇒ 前端 mock 的状态机与错误码是**手抄的后端**
⇒ ⇒ ⇒ 后端一改，mock 就漂 ⇒ ⇒ ⇒ dev 里「能点」而生产 409
⇒ ⇒ ⇒ **缺陷只在浏览器回归里才显形**（且未必显形）。

⇒ ⇒ ⇒ 这里把**真相**导出成一份 JSON（前端**导入**它 ⇒ 不再手抄）⇒
⇒ ⇒ 再由 `tests/architecture/test_frontend_config_contract.py` 逐条比对
⇒ ⇒ ⇒ **漂移即红**。

## 为什么不走 HTTP 端点

前端**页面**也要用这份表（按钮启用规则）⇒ ⇒ ⇒ 若只做 `/meta/…` 端点
⇒ ⇒ ⇒ 页面得多一次请求 + 一份加载态 ⇒ ⇒ ⇒ 而这张表**编译期就该是常量**
⇒ ⇒ ⇒ 与 `src/constants/equipmentStatus.json`（TODO-239）**同一形状**：
**后端生成 → 前端入库 → 后端 pytest 逐条比对**。

## 错误码槽位为什么是**手写**的

码本身**散落在源码里**（`PcsError(code=…)` 的字面量）⇒ ⇒ ⇒ 没有「导出来」的
单一来源 ⇒ ⇒ ⇒ 这里手写**槽位 → 码**的映射，但**每个码都由后端守卫钉死**
（必须在 `meta_service.get_error_codes()` 的词表里 ⇒ 改名即红）。
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from app.services.config_state_machine import (
    NEXT_STATUS_BY_VALUE,
    ConfigStateMachine,
)

#: 治理面（配置资产 + 项目模板）用到的**错误码槽位** → 后端真正抛出的码。
#:
#: ⚠️ **不是**按 HTTP 状态码硬编：
#: - 401 ⇒ `current_actor` 的 `PcsError(code="MISSING_BEARER")` ⇒ **不是** `HTTP_401`
#:   （前端 `SESSION_OVER_CODES` 只认前者 ⇒ 写成 `HTTP_401` ⇒ 会话过期跳不回登录页）
#: - 403 ⇒ `require_roles` 的 `PcsError(code="ROLE_FORBIDDEN")` ⇒ **不是** `HTTP_403`
#: - 404 / 409（配置资产）⇒ `HTTPException` ⇒ `HTTP_<状态码>`
#: - 模板面 ⇒ 域码（`TEMPLATE_*`）
CONFIG_GOVERNANCE_ERROR_CODES: dict[str, str] = {
    "unauthorized": "MISSING_BEARER",
    "forbidden": "ROLE_FORBIDDEN",
    "not_found": "HTTP_404",
    "bad_transition": "HTTP_409",
    "template_not_found": "TEMPLATE_NOT_FOUND",
    "template_bad_transition": "TEMPLATE_BAD_TRANSITION",
    "template_no_asset": "TEMPLATE_NO_ASSET",
    "validation_error": "VALIDATION_ERROR",
}


def _config_asset_category_pairs() -> dict[str, set[str]]:
    """**AST 派生**的「类别 → 子类」真身（后端真的写进库的那些值）。

    ## 为什么用 AST 而不是手抄

    `ConfigAsset(...)` 的 `category=` / `asset_subtype=` **散落在 6 个 service**
    ⇒ ⇒ ⇒ 手抄必然漂（批 F 就抄错过两行）⇒ ⇒ ⇒ 这里扫**源码的字面量**
    ⇒ ⇒ ⇒ 后端改了构造 ⇒ ⇒ ⇒ 派生结果跟着变 ⇒ ⇒ ⇒ 前端快照随即过期 ⇒ ⇒ ⇒ 红。

    ⚠️ **只认字面量**（`ast.Constant`）⇒ ⇒ ⇒ 变量传进来的
    （`config_service.py::create_asset(category=category)`）**不进表**
    ⇒ ⇒ ⇒ 表 = 「后端硬编码的那几处」⇒ ⇒ ⇒ 这正是 mock 要对齐的语义。
    """
    pairs: dict[str, set[str]] = {}
    service_dir = Path(__file__).resolve().parent
    for py in sorted(service_dir.glob("*.py")):
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.id
                if isinstance(func, ast.Name)
                else (func.attr if isinstance(func, ast.Attribute) else "")
            )
            if name != "ConfigAsset":
                continue
            kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
            category = kwargs.get("category")
            subtype = kwargs.get("asset_subtype")
            if not (isinstance(category, ast.Constant) and isinstance(category.value, str)):
                continue
            if not (isinstance(subtype, ast.Constant) and isinstance(subtype.value, str)):
                continue
            pairs.setdefault(category.value, set()).add(subtype.value)
    return pairs


def config_category_semantics() -> dict[str, list[str]]:
    """类别 → 该类别**真正用到的**子类（排序后的列表）。

    ⚠️ **不在表里的类别 ⇒ 不细分**（`asset_subtype` 为 `null`）——
    例如 `CATEGORY_6`（复用设备库）后端**不写** `asset_subtype`。
    """
    return {
        category: sorted(subtypes)
        for category, subtypes in sorted(_config_asset_category_pairs().items())
    }


def config_state_machine_contract() -> dict[str, Any]:
    """治理面的**跨语言契约快照**（前端 JSON 的唯一生成源）。

    形状：

    | 键 | 内容 | 来源 |
    |---|---|---|
    | `transitions` | 状态 → 允许的动作（**枚举值·大写**） | `ConfigStateMachine.TRANSITIONS` |
    | `targets` | 动作 → 目标状态 | `NEXT_STATUS_BY_VALUE` |
    | `double_signoff_categories` | 要**两次**审批的类别 | `ConfigStateMachine.DOUBLE_SIGNOFF_CATEGORIES` |
    | `error_codes` | 槽位 → 错误码 | `CONFIG_GOVERNANCE_ERROR_CODES` |
    | `category_subtypes` | 类别 → 该类别真用到的子类 | **AST 派生**（`config_category_semantics()`） |

    ⚠️ `approve` **不在转移表的闸里**（后端 `approve` 走 `record_approval`
    ⇒ **不查** TRANSITIONS）⇒ ⇒ ⇒ 前端 mock 的 `approve` 语义**另有一支**
    ⇒ ⇒ ⇒ 快照里 `targets` 仍给出 `APPROVE → APPROVED`（那是**结果**，
    不是**许可**）。
    """
    return {
        "transitions": {
            status: sorted(action.value for action in actions)
            for status, actions in sorted(ConfigStateMachine.TRANSITIONS.items())
        },
        "targets": dict(sorted(NEXT_STATUS_BY_VALUE.items())),
        "double_signoff_categories": sorted(
            ConfigStateMachine.DOUBLE_SIGNOFF_CATEGORIES
        ),
        "error_codes": dict(sorted(CONFIG_GOVERNANCE_ERROR_CODES.items())),
        "category_subtypes": config_category_semantics(),
    }
