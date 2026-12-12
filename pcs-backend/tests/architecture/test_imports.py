"""架构层 import 守卫（自实现，零依赖）—— **七层**图（批 A3-2 · T2-c）。

## 层图（允许依赖）

```
api      → services · schemas · models · db · core
workers  → services · schemas · models · db · core
services → schemas · models · db · core
schemas  → core
models   → db · core
db       → core
core     → core（**只许自己**）
```

⇒ ⇒ ⇒ 图是**单向的**：越往下越基础。

## 两条口径（写在这里，别再重新裁）

### ① 「带行为的类」留 services · 「纯数据」下沉 core/schemas

判据：**有没有状态 / 有没有 I/O / 有没有分支决策**。

- 有 ⇒ **留 services**（`PropertyAutoCompleter` 会查库、会估算 ⇒ 是服务）
- 没有 ⇒ **下沉**：
  - **常量 / 枚举** ⇒ `core`（`app/core/enums.py` · `formats.py` · `limits.py` ·
    `property_fields.py` · `task_names.py`）
  - **请求/响应/载荷模型** ⇒ `schemas`（`app/schemas/…`）

⚠️ **为什么 `core` 而不是 `models`**：枚举**不是 ORM** ⇒ ⇒ ⇒ 住在 `models`
层 ⇒ ⇒ ⇒ 纯数据的 `schemas` 层要引它 ⇒ ⇒ ⇒ `schemas → models` ⇒ ⇒ ⇒
分层不对称。⇒ ⇒ ⇒ 枚举下沉 `core`（叶子 · 零依赖）⇒ ⇒ ⇒ `schemas → models`
**归零并被禁**。

⚠️ **为什么 `schemas` 不能引 `services`**：契约层是**纯数据** ⇒ ⇒ ⇒ 引服务层
⇒ ⇒ ⇒ 那些服务函数就可能被顺手塞进 schema ⇒ ⇒ ⇒ 契约与行为耦合
⇒ ⇒ ⇒ 层次图直接塌了。

### ② `workers` 是**顶层**（与 `api` 平级）

worker 是**入口**（ARQ 定时/异步任务）⇒ ⇒ ⇒ 它引 `services` / `models` /
`db` / `core` 都合规 ⇒ ⇒ ⇒ 但 **`api` 与 `services` 一律不得引 `workers`**
⇒ ⇒ ⇒ 方向反了（被调用方引调用方 ⇒ 循环依赖 + 测试要起 worker）。

⚠️ **曾经有 3 处反着引**（`# noqa: F401` 的「import 一下好提前发现函数不存在」
⇒ ⇒ ⇒ `api`/`services` → `workers`）⇒ ⇒ ⇒ 批 A3-2 把**任务名**下沉到
`app/core/task_names.py`（零依赖）⇒ ⇒ ⇒ 反向依赖归零 ⇒ ⇒ ⇒
「入队前就炸」的 fail-fast 语义**改由测试期守卫接管**
（`tests/workers/test_worker_registers_all_enqueued_tasks.py`）。

## 例外清单

只有 **真例外**才进 allowlist ⇒ ⇒ ⇒ 且必须写明原因 ⇒ ⇒ ⇒
**不许为了让守卫变绿而改坏生产代码**。

⚠️ `core → services` / `core → db` 是**已知遗留**（`core/errors.py` 复用
`PcsError` + 建会话回滚）⇒ ⇒ ⇒ 批 **A3-3** 清零 ⇒ ⇒ ⇒ 清零后本 allowlist
删除 ⇒ ⇒ ⇒ 本文件届时不需要改规则表。

实现：ast 解析顶层包内所有 .py ⇒ 抽取 import 目标 ⇒ 检查违规。
⚠️ 走 `ast.walk` ⇒ ⇒ ⇒ **函数内 / if 内的懒导入也算**（否则守卫有洞）。
本测试在 CI 跑得起（不依赖 importlinter 包）；pyproject.toml 仅留手工文档参考。
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "app"

#: 七层（顺序 = 由上到下）。
LAYERS = ("api", "workers", "services", "schemas", "models", "db", "core")

#: 每层**允许**依赖的层（不含自身）。
_ALLOWED: dict[str, frozenset[str]] = {
    "api": frozenset({"services", "schemas", "models", "db", "core"}),
    "workers": frozenset({"services", "schemas", "models", "db", "core"}),
    "services": frozenset({"schemas", "models", "db", "core"}),
    # ⚠️ `schemas` 只许依赖 `core` —— **不许依赖 `models`**。
    # 实测（2026-12-12 · 批 A3-2）：`schemas → models` 原先 **8 处**，
    # 全部只 import `app.models.enums` ⇒ ⇒ ⇒ 枚举下沉 `core` 后归零
    # ⇒ ⇒ ⇒ 于是「`schemas` 只依赖纯数据」这条口径**可以真禁**，
    # 而不是靠例外清单撑着（原「不对称待裁决」那一条据此裁掉）。
    "schemas": frozenset({"core"}),
    "models": frozenset({"db", "core"}),
    "db": frozenset({"core"}),
    # ⚠️ `core` 只许依赖自己 ⇒ ⇒ ⇒ 例外见 `_ALLOWED_CORE_CROSS_LAYER`。
    "core": frozenset(),
}

#: 已知遗留 allowlist：`core → services` / `core → db`
#: （`core/errors.py` 复用 `PcsError` + 建会话回滚 ⇒ **真双向依赖**）
#: ⇒ ⇒ ⇒ 批 **A3-3** 把这两条清掉 ⇒ ⇒ ⇒ 届时本 allowlist **删除**。
_ALLOWED_CORE_CROSS_LAYER: frozenset[str] = frozenset({"services", "db"})


def _collect_imports(layer: str) -> dict[str, set[str]]:
    """遍历 app/<layer>/**/*.py，返回 {file_relpath: {imported_top_modules}}。

    仅抽取跨层 `from app.X import ...` / `import app.X`（X ≠ 当前 layer）。
    同层 import（app.services.X import from app.services.Y）放行。

    ⚠️ 走 `ast.walk` ⇒ ⇒ ⇒ **函数内 / 块内的懒导入也算**
    ⇒ ⇒ ⇒ 否则「把违规 import 挪进函数里」就能绕过去。
    """
    layer_dir = ROOT / layer
    result: dict[str, set[str]] = {}
    for py in layer_dir.rglob("*.py"):
        if py.name == "__init__.py" and py.parent == layer_dir:
            rel = "__init__"
        else:
            rel = str(py.relative_to(layer_dir))
        src = py.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src, filename=str(py))
        except SyntaxError:
            continue
        deps: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("app."):
                    top = node.module.split(".", 2)
                    if len(top) >= 2 and top[1] in LAYERS and top[1] != layer:
                        deps.add(top[1])
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("app."):
                        top = alias.name.split(".", 2)
                        if len(top) >= 2 and top[1] in LAYERS and top[1] != layer:
                            deps.add(top[1])
        result[rel] = deps
    return result


def _allowed_for(layer: str) -> frozenset[str]:
    """某层允许依赖的层集合（含 core 的遗留例外）。"""
    if layer == "core":
        return _ALLOWED["core"] | _ALLOWED_CORE_CROSS_LAYER
    return _ALLOWED[layer]


# ============================================================================
# Layer rules
# ============================================================================


def test_no_layer_imports_a_forbidden_layer() -> None:
    """⚠️ **根断言**：七层图，逐层逐文件检查。

    表驱动 ⇒ ⇒ ⇒ 新增一层 / 改一条规则只改 `_ALLOWED` 一处
    ⇒ ⇒ ⇒ 规则与实现**不会漂**（各写一份的年代已经返工过两次）。
    """
    violations: list[str] = []
    for layer in LAYERS:
        allowed = _allowed_for(layer)
        for rel, deps in _collect_imports(layer).items():
            for dep in sorted(deps - allowed):
                violations.append(
                    f"{layer}/{rel} 不应 import app.{dep}"
                    f"（{layer} 只许依赖 {sorted(allowed)}）"
                )
    assert not violations, "分层违规：\n  " + "\n  ".join(violations)


def test_api_does_not_import_workers() -> None:
    """api 层禁止 import workers（worker 在 api **之上** ⇒ 方向反了）。"""
    deps = _collect_imports("api")
    for rel, ds in deps.items():
        assert "workers" not in ds, (
            f"api/{rel} 不应 import app.workers —— worker 是**入口**，"
            "在 api 之上；被调用方引调用方 ⇒ 循环依赖 + 测试要起 worker。"
            "任务名请用 `app/core/task_names.py`。"
        )


def test_services_does_not_import_api_or_workers() -> None:
    """services 层禁止 import api / workers。"""
    deps = _collect_imports("services")
    for rel, ds in deps.items():
        assert "api" not in ds, f"services/{rel} 不应 import api"
        assert "workers" not in ds, (
            f"services/{rel} 不应 import app.workers —— worker 在 services "
            "之上；任务名请用 `app/core/task_names.py`。"
        )


def test_workers_does_not_import_api() -> None:
    """workers 层禁止 import api（worker 与 api 平级，各自是入口）。"""
    deps = _collect_imports("workers")
    for rel, ds in deps.items():
        assert "api" not in ds, f"workers/{rel} 不应 import api"


def test_schemas_does_not_import_models_or_services() -> None:
    """⚠️ `schemas` 只许依赖**纯数据**（`core`）—— 不许碰 `models` / `services`。

    实测（2026-12-12 · 批 A3-2）：`schemas → services` 原先 **5 处**
    （全部是「纯数据模型却住在 services」的下沉目标）⇒ ⇒ ⇒ 下沉后归零
    ⇒ ⇒ ⇒ `schemas → models` 原先 **8 处**（全部只 import
    `app.models.enums`）⇒ ⇒ ⇒ 枚举下沉 `core` 后也归零
    ⇒ ⇒ ⇒ 于是这两条**真禁**（不是靠 allowlist 撑着）。
    """
    deps = _collect_imports("schemas")
    for rel, ds in deps.items():
        assert "models" not in ds, (
            f"schemas/{rel} 不应 import app.models —— 契约层是纯数据，"
            "枚举请用 `app/core/enums.py`。"
        )
        assert "services" not in ds, (
            f"schemas/{rel} 不应 import app.services —— 纯数据模型应下沉到 "
            "`app/schemas/`（带行为的才留 services）。"
        )


def test_models_does_not_import_services_schemas_or_api() -> None:
    """models 层禁止 import services / schemas / api（基础层）。"""
    deps = _collect_imports("models")
    for rel, ds in deps.items():
        assert "api" not in ds, f"models/{rel} 不应 import api"
        assert "services" not in ds, f"models/{rel} 不应 import services"
        assert "schemas" not in ds, f"models/{rel} 不应 import schemas"


def test_db_does_not_import_upper_layers() -> None:
    """db 层禁止 import api/services/schemas/models（db 位于 models 之下、core 之上）。

    实测（2026-12-12）：`app/db` 4 个文件只 import `app.core`（session.py 的
    config / metrics）⇒ 今天满足；本规则把它钉住，防止 db 日后反向依赖上层。
    """
    deps = _collect_imports("db")
    for rel, ds in deps.items():
        bad = ds - {"core"}
        assert not bad, f"db/{rel} 不应 import app.{bad}（db 只能依赖 core）"


def test_core_does_not_import_upper_layers_except_known_allowlist() -> None:
    """core 层禁止 import api/services/models/db（services · db 是已知遗留例外）。

    已知遗留（**函数内懒导入**，为破循环）：
    - core/errors.py → app.services.exceptions（PcsError 复用）
    - core/errors.py → app.db.session（建会话以回滚/关闭）
    ⇒ core ↔ services / db 是**真双向依赖**，不能禁 ⇒ 只能显式 allowlist。
    ⇒ ⇒ ⇒ **批 A3-3** 把它们清掉 ⇒ ⇒ ⇒ 届时本 allowlist 与本条同时删除。
    """
    deps = _collect_imports("core")
    for rel, ds in deps.items():
        bad = ds - _ALLOWED_CORE_CROSS_LAYER
        assert not bad, f"core/{rel} 不应 import app.{bad}（core 是最底层）"


def test_layers_present_in_repo() -> None:
    """7 层目录必须存在（防止误删层）。"""
    for layer in LAYERS:
        assert (ROOT / layer).is_dir(), f"app/{layer} 缺失"


def test_enums_lives_in_core_and_nothing_references_the_old_path() -> None:
    """⚠️ 棘轮：`app/models/enums.py` 已搬到 `app/core/enums.py`。

    为什么要有这条：**旧文件被删掉了**（不留 shim）⇒ ⇒ ⇒ 任何漏改的引用
    ⇒ ⇒ ⇒ 在 import 时**响亮地炸**（ImportError）⇒ ⇒ ⇒ 本条是**更早**的
    一层网：它在**不 import** 的情况下就把「还有人在写旧路径」指出来
    ⇒ ⇒ ⇒ 免得「改到一半提交」。

    ⚠️ **不留 shim 是刻意的**（批 A3-2 · T2-b）：shim 会让「搬走了」这件事
    **看不出来** ⇒ ⇒ ⇒ 下一个人会以为 `app/models/enums.py` 仍是真相源
    ⇒ ⇒ ⇒ 枚举又会慢慢长回 ORM 层。
    """
    old_file = ROOT / "models" / "enums.py"
    assert not old_file.exists(), (
        "app/models/enums.py 又回来了 —— 枚举的真相源是 `app/core/enums.py`"
        "（枚举**不是 ORM** ⇒ 不该住在 models 层）")

    new_file = ROOT / "core" / "enums.py"
    assert new_file.exists(), "app/core/enums.py 缺失 —— 枚举的真相源没了"

    offenders: list[str] = []
    for py in ROOT.rglob("*.py"):
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
        except SyntaxError:  # pragma: no cover —— 语法错会先被别处抓到
            continue
        for node in ast.walk(tree):
            hit = False
            if (isinstance(node, ast.ImportFrom)
                    and (node.module or "").startswith("app.models.enums")):
                hit = True
            elif isinstance(node, ast.Import):
                hit = any(a.name.startswith("app.models.enums")
                          for a in node.names)
            if hit:
                offenders.append(f"{py.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, (
        f"这些文件还在 import 旧路径 app.models.enums：{offenders} ⇒ "
        "⇒ 改用 `from app.core.enums import …`\n"
        "⚠️ **docstring 里的历史说明不算违规**（本条只查真正的 import 语句）"
        "⇒ ⇒ ⇒ 免得「写清历史」也被当成「没搬干净」。")


# 标记：以下常量被 pyproject.toml 文档化（非运行时约束）
_DOC_REFERENCE = {
    "layers": list(LAYERS),
    "rules": [
        "api → services · schemas · models · db · core",
        "workers → services · schemas · models · db · core",
        "services → schemas · models · db · core",
        "schemas → core",
        "models → db · core",
        "db → core",
        "core → core（services · db 为已知遗留 allowlist，批 A3-3 清零）",
        "api ⊄ imports(workers) · services ⊄ imports(api, workers)",
        "workers ⊄ imports(api)",
        "schemas ⊄ imports(models, services)",
    ],
}
