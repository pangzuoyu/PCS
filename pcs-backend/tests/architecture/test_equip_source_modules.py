"""前端设备台账来源词表 ↔ 后端 `SOURCE_MODULE_SPECS`（批 5 · `TODO-350`）。

## 为什么要有这条

前端「来源」筛选下拉此前硬编码 6 项（含 `MANUAL`）⇒ 后端真相源是 8 个
来源模块 ⇒ 两边漂移 ⇒ 选了 `MANUAL` 永远筛不出、`COOL_TOWER` /
`PSYCHRO` / `OPEN_CHANNEL` 选不到。

⇒ 前端清单落 `pcs-frontend/src/constants/equipSourceModules.json`
⇒ 本守卫用 AST 取后端 `SOURCE_MODULE_SPECS` 里的模块名 ⇒ **两边漂移即红**
（照 `test_equip_publish_roles.py` 的形状）。

⚠️ 跳过条件只能是「前端包整个不在」（后端-only 检出）⇒
包在但文件不在 ⇒ 失败。
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
_MODULES_REL = Path("pcs-frontend") / "src" / "constants" / "equipSourceModules.json"
_SOURCE_MODULES_REL = (
    Path("pcs-backend") / "app" / "services" / "equip_list" / "source_modules.py"
)
_FRONTEND_DIR = _REPO_ROOT / "pcs-frontend"

pytestmark = pytest.mark.skipif(
    not _FRONTEND_DIR.is_dir(),
    reason="前端包不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _frontend_modules() -> list[str]:
    path = _REPO_ROOT / _MODULES_REL
    assert path.is_file(), (
        f"前端来源词表不见了：{_MODULES_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ 前后端来源口径漂移从此没人抓"
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list), "来源词表必须是**数组**"
    return data


def _backend_modules() -> list[str]:
    tree = ast.parse((_REPO_ROOT / _SOURCE_MODULES_REL).read_text(encoding="utf-8"))
    for node in tree.body:
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "SOURCE_MODULE_SPECS"
            and isinstance(node.value, ast.Tuple)
        ):
            modules: list[str] = []
            for elt in node.value.elts:
                if (
                    isinstance(elt, ast.Call)
                    and isinstance(elt.func, ast.Name)
                    and elt.func.id == "SourceModuleSpec"
                    and elt.args
                    and isinstance(elt.args[0], ast.Constant)
                    and isinstance(elt.args[0].value, str)
                ):
                    modules.append(elt.args[0].value)
            return modules
    raise AssertionError(
        "后端找不到 `SOURCE_MODULE_SPECS` 元组 ⇒ 守卫失效"
        "（真相源被改名 / 挪走 ⇒ 请同步改这条守卫）"
    )


def test_前端来源词表与后端来源模块一致() -> None:
    frontend = _frontend_modules()
    backend = _backend_modules()

    assert sorted(frontend) == sorted(backend), (
        f"前后端来源模块漂移：前端 {sorted(frontend)} / 后端 {sorted(backend)}"
    )


def test_来源词表没有重复且不为空() -> None:
    frontend = _frontend_modules()
    assert frontend, "源码模块表空了 ⇒ 筛选下拉只剩「全部来源」"
    assert len(frontend) == len(set(frontend)), f"来源词表有重复：{frontend}"
    assert "MANUAL" not in frontend, "`MANUAL` 不是后端来源模块 ⇒ 不许出现在筛选里"
