"""棘轮：默认车道**不许**碰真库。

## 为什么有这个棘轮

2026-12-06 实测：默认车道（`uv run pytest`）里 **23 个用例**裸调
`get_async_session_factory()` ⇒ ⇒ 直接连**开发库 `pcs`**（5432）⇒ ⇒
默认车道**写**开发库（实测每次跑漏 2 行 `config_assets`）。

⇒ ⇒ 靠「记得加守卫」⇒ ⇒ 必然复发（TODO-119 的教训：
**铁律由结构保证，不靠人记住**）。

## 判定口径

「会碰到真 factory」= 测试函数**直接或间接**调用 `get_async_session_factory`：

- 直接调用；
- 调用**模块级** helper / fixture（fixture 是靠**参数名**注入的 ⇒ 参数名也算一条边）；
- 调用**从别的测试模块 import 进来的** helper。

允许的两种形态：

1. `@_ONLY_PCS_TEST`（`tests/lane_guards.pcs_test_only`）⇒ 真库车道才跑；
2. `@pytest.mark.e2e` ⇒ E2E 车道自带隔离 schema（`tests/e2e_flows/conftest.py`）。

## ⚠️ 为什么自己扫 AST 而不是问 pytest

问 pytest（`item.get_closest_marker`）只能看到**装饰器**；「这个用例到底会不会
碰到真库」是**代码结构**问题 ⇒ ⇒ 只能看 AST。
"""

from __future__ import annotations

import ast
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parents[1]

#: 真库 session factory 的名字（`app/db/session.py`）。
FACTORY = "get_async_session_factory"

#: 真库专属守卫的名字（`tests/lane_guards.pcs_test_only` 的产物）。
GUARD_NAME = "_ONLY_PCS_TEST"


# ---------------------------------------------------------------------------
# 解析
# ---------------------------------------------------------------------------


class _Module:
    """一个测试模块的解析结果。"""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.source = path.read_text(encoding="utf-8")
        self.tree = ast.parse(self.source)
        self.funcs: dict[str, ast.AST] = {
            node.name: node
            for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        #: 导入别名 → (来源模块名, 原名)
        self.imports: dict[str, tuple[str, str]] = {}
        #: 绑定到真 factory 的**本地名**（含 `as` 别名）
        self.factory_aliases: set[str] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    self.imports[alias.asname or alias.name] = (node.module, alias.name)
                    if node.module == "app.db.session" and alias.name == FACTORY:
                        self.factory_aliases.add(alias.asname or alias.name)


def _load_modules() -> dict[str, _Module]:
    modules: dict[str, _Module] = {}
    for path in sorted(TESTS_DIR.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        modules[str(path.relative_to(TESTS_DIR))] = _Module(path)
    return modules


def _module_key(rel_path: str) -> str:
    return rel_path.removesuffix(".py").replace("/", ".")


def _resolve_import(module: _Module, alias: str) -> tuple[str, str] | None:
    """导入别名 ⇒ (来源模块的 key, 原名)；解析不了就返回 None。"""
    if alias not in module.imports:
        return None
    src_module, orig = module.imports[alias]
    parts = src_module.split(".")
    if src_module.startswith("tests."):
        rel = "/".join(parts[1:]) + ".py"
        if rel in _MODULE_KEYS:
            return (rel, orig)
        # `from tests.a.b import mod` ⇒ 目标是子模块
        rel = "/".join(parts[1:]) + "/" + orig + ".py"
        if rel in _MODULE_KEYS:
            return (rel, orig)
    return None


def _called_names(node: ast.AST) -> set[str]:
    """函数体里被调用的名字 + 形参名（fixture 是靠形参注入的）。"""
    names: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            func = sub.func
            if isinstance(func, ast.Name):
                names.add(func.id)
            elif isinstance(func, ast.Attribute):
                names.add(func.attr)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = node.args
        for arg in [*args.args, *args.posonlyargs, *args.kwonlyargs]:
            names.add(arg.arg)
        if args.vararg:
            names.add(args.vararg.arg)
        if args.kwarg:
            names.add(args.kwarg.arg)
    return names


def _calls_factory(node: ast.AST, aliases: set[str]) -> bool:
    return any(
        isinstance(sub, ast.Call)
        and isinstance(sub.func, ast.Name)
        and sub.func.id in aliases
        for sub in ast.walk(node)
    )


def _reaches_real_db(rel: str, module: _Module, fn: ast.AST) -> str | None:
    """这个函数会不会碰到真 factory？⇒ 命中路径（描述）或 None。"""
    for called in _called_names(fn):
        if called in module.factory_aliases:
            return f"{rel}::{called}()"
        if called in module.funcs:
            target = (rel, called)
        else:
            resolved = _resolve_import(module, called)
            if resolved is None:
                continue
            target = resolved
        if target in _REACHING:
            return f"{target[0]}::{target[1]}"
    return None


def _is_guarded(node: ast.AST) -> bool:
    """测试函数有没有真库守卫 / E2E marker。"""
    for dec in getattr(node, "decorator_list", []):
        if isinstance(dec, ast.Name) and dec.id == GUARD_NAME:
            return True
        if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
            if dec.func.id == "pcs_test_only":
                return True
        if isinstance(dec, ast.Attribute) and dec.attr == "e2e":
            return True
    return False


# ---------------------------------------------------------------------------
# 可达性（模块级 helper / fixture ⇒ 真 factory）
# ---------------------------------------------------------------------------

_MODULE_KEYS: dict[str, str] = {}


def _reaching_modules(modules: dict[str, _Module]) -> set[tuple[str, str]]:
    """⇒ {(模块 key, 函数名)}：这些函数**会**碰到真 factory。"""
    reaching: set[tuple[str, str]] = set()
    # 先算「只经本地/导入边」能到的目标
    for rel, module in modules.items():
        for name, fn in module.funcs.items():
            if _calls_factory(fn, module.factory_aliases):
                reaching.add((rel, name))

    # 不动点迭代：跨模块 import 的 helper 也算一条边
    changed = True
    while changed:
        changed = False
        for rel, module in modules.items():
            for name, fn in module.funcs.items():
                if (rel, name) in reaching:
                    continue
                for called in _called_names(fn):
                    if called in module.funcs:
                        target = (rel, called)
                    else:
                        resolved = _resolve_import(module, called)
                        if resolved is None:
                            continue
                        target = resolved
                    if target in reaching:
                        reaching.add((rel, name))
                        changed = True
                        break
    return reaching


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


def test_no_unguarded_real_db_access() -> None:
    """会碰到真 factory 的测试函数**必须**有守卫（`_ONLY_PCS_TEST` / e2e）。"""
    offenders: list[str] = []
    for rel, module in _MODULES.items():
        for name, fn in module.funcs.items():
            if not name.startswith("test_"):
                continue
            if _is_guarded(fn):
                continue
            hit = _reaches_real_db(rel, module, fn)
            if hit is not None:
                offenders.append(f"{rel}::{name}（经 {hit}）")

    assert not offenders, (
        "以下用例会碰到真库 session factory，却没有真库守卫 ⇒ ⇒ "
        "默认车道会连开发库 `pcs`：\n  " + "\n  ".join(sorted(offenders))
    )


def test_guard_comes_from_single_source() -> None:
    """`_ONLY_PCS_TEST` 只能来自 `tests/lane_guards.pcs_test_only`（一处真相源）。"""
    offenders: list[str] = []
    for rel, module in _MODULES.items():
        for node in module.tree.body:
            if not isinstance(node, ast.Assign):
                continue
            if not any(
                isinstance(t, ast.Name) and t.id == GUARD_NAME for t in node.targets
            ):
                continue
            value = node.value
            ok = (
                isinstance(value, ast.Call)
                and isinstance(value.func, ast.Name)
                and value.func.id == "pcs_test_only"
            )
            if not ok:
                offenders.append(rel)

    assert not offenders, (
        "以下文件自己抄了一份 `_ONLY_PCS_TEST` ⇒ ⇒ 判据会分叉：\n  "
        + "\n  ".join(sorted(offenders))
    )


def test_pcs_test_skipif_uses_shared_criterion() -> None:
    """凡是用 `pcs_test` 做判据的 `skipif` ⇒ 必须走 `tests/lane_guards`。

    ⚠️ 实测存在过**第三份**手抄判据
    （`tests/services/equip_list/test_sync_service.py` 读 `os.environ`，
    其余 22 处读 `get_settings()`）⇒ ⇒ 两处判据**不等价**
    ⇒ ⇒ 一处改了一处没改 ⇒ ⇒ 判据分叉。
    """
    offenders: list[str] = []
    for rel, module in _MODULES.items():
        for node in ast.walk(module.tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (
                isinstance(func, ast.Attribute)
                and func.attr == "skipif"
                and isinstance(func.value, ast.Attribute)
                and func.value.attr == "mark"
                and isinstance(func.value.value, ast.Name)
                and func.value.value.id == "pytest"
            ):
                continue
            segment = ast.get_source_segment(module.source, node) or ""
            if "pcs_test" not in segment:
                continue
            if "pcs_test_db_active" in segment or "pcs_test_only" in segment:
                continue
            offenders.append(rel)

    assert not offenders, (
        "以下文件手抄了 pcs_test 判据 ⇒ ⇒ 判据分叉（改一处漏一处）：\n  "
        + "\n  ".join(sorted(offenders))
    )


_MODULES = _load_modules()
_MODULE_KEYS = {rel: _module_key(rel) for rel in _MODULES}
_REACHING = _reaching_modules(_MODULES)
