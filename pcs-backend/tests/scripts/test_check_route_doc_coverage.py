"""`scripts/check_route_doc_coverage.py` 的守卫（P10-E · TODO-215）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（`tests/scripts/` 已经是「仓内脚本的守卫」的落点 · 先例：
`test_prometheus_entrypoint.py` 守 `deploy/prometheus/entrypoint.sh`）。

## 本文件钉的规则

1. ⚠️ **三种引号都要认**（`'…'` · `"…"` · `` `…` ``）
   ⇒ ⇒ ⇒ **只认单引号 ⇒ ⇒ ⇒ 双引号写的路由被静默漏掉 ⇒ ⇒ ⇒ 闸门假绿**
   ⇒ ⇒ ⇒ （这正是 **bug-2247** 的第二个面：第一版自检**恒真**
   ⇒ ⇒ ⇒ ⇒ ⇒ 双引号路由既不进 `raw_count` 也不进 `routes` ⇒ ⇒ ⇒ ⇒ ⇒ 自检照样绿）。
2. ⚠️ **取不到字面量值 ⇒ ⇒ ⇒ 响亮失败**（不是「当作没有这条路由」）。
3. ⚠️ **键数与解析条数必须相等**（**独立**统计 ⇒ ⇒ ⇒ 才是真的自检）。
4. ⚠️ **父子还原靠括号嵌套**（不是缩进 ⇒ ⇒ ⇒ 缩进错位不许影响结果）。
5. ⚠️ **注释 / 字符串里的 `path:` 不算键**。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_route_doc_coverage.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_route_doc_coverage", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "App.tsx"
    path.write_text(body, encoding="utf-8")
    return path


def test_the_script_exists_at_the_expected_place() -> None:
    assert SCRIPT.is_file(), f"闸门脚本不在 {SCRIPT}"


def test_relative_child_paths_are_resolved_to_full_paths(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: '/login', element: <LoginPage /> },
          { path: '/', element: <Layout />, children: [
            { path: 'sim/streams', element: <A /> },
            { path: 'config/asset-list', element: <B /> },
          ]},
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    # ⚠️ **父路由自己的 `/` 也是一条路由** ⇒ ⇒ ⇒ 清单里就有它
    assert routes == ["/login", "/", "/sim/streams", "/config/asset-list"]
    assert key_count == 4


def test_an_absolute_child_path_overrides_the_parent(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: '/', element: <Layout />, children: [
            { path: '/absolute', element: <A /> },
          ]},
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert routes == ["/", "/absolute"]
    assert key_count == 2


def test_double_quotes_are_recognised(tmp_path: Path) -> None:
    """⚠️ **回归**：第一版只认单引号 ⇒ ⇒ ⇒ 双引号路由被静默漏掉 ⇒ ⇒ ⇒ 闸门假绿。"""
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: "settings", element: <A /> },
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert routes == ["/settings"], "双引号写的路由必须被认出来"
    assert key_count == 1


def test_a_template_literal_without_interpolation_is_recognised(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: `templates`, element: <A /> },
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert routes == ["/templates"]
    assert key_count == 1


def test_a_template_literal_with_interpolation_fails_loudly(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: `tpl-${x}`, element: <A /> },
        ]);
        """,
    )
    with pytest.raises(mod.ParseProblem):
        mod.extract_routes(path)


def test_a_non_literal_value_fails_loudly(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: SOME_CONST, element: <A /> },
        ]);
        """,
    )
    with pytest.raises(mod.ParseProblem):
        mod.extract_routes(path)


def test_path_inside_a_comment_or_a_string_is_not_a_key(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        """
        // 曾经的写法：{ path: 'old', element: <A /> },
        const NOTE = "path: 'not-a-route'";
        const router = createBrowserRouter([
          { path: 'real', element: <A /> },
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert routes == ["/real"], "只有真路由算"
    assert key_count == 1, "注释 / 字符串里的 `path:` 不算键"


def test_the_key_count_is_independent_of_the_parsed_routes(tmp_path: Path) -> None:
    """⚠️ **自检必须独立**：键数在**去字符串 / 去注释**后的源码上数
    ⇒ ⇒ ⇒ 与「成功取到值」是**两笔账** ⇒ ⇒ ⇒ 两者不等 ⇒ ⇒ ⇒ 闸门报错。"""
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: 'a', element: <A /> },
          { path: "b", element: <B /> },
          { path: `c`, element: <C /> },
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert len(routes) == key_count == 3


def test_indentation_does_not_change_the_result(tmp_path: Path) -> None:
    """⚠️ **缩进不是结构**（bug-2247）—— 一行缩进错位**不许**改变父子还原。"""
    path = _write(
        tmp_path,
        """
        const router = createBrowserRouter([
          { path: '/', element: <Layout />, children: [
            { path: 'a', element: <A /> },
  { path: 'b', element: <B /> },
            { path: 'c', element: <C /> },
          ]},
        ]);
        """,
    )
    routes, key_count = mod.extract_routes(path)
    assert routes == ["/", "/a", "/b", "/c"], "缩进错位不许改变父子关系"
    assert key_count == 4


def test_the_real_app_tsx_parses_to_the_documented_route_count() -> None:
    """⚠️ **真文件**的回归：路由数与手册里的锚点数必须对得上。"""
    routes, key_count = mod.extract_routes(mod.APP_TSX)
    assert len(routes) == key_count, "真文件里 `path:` 键数与解析条数必须相等"
    assert "/sim/streams" in routes
    assert "/pms" in routes, "缩进错位那一行不许把 /pms 算成别人的子路由"
    assert "/deliverables/signature-matrices" in routes
