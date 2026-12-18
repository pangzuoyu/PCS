"""前端**发布角色表** ↔ 后端发布闸（批 3 · `TODO-312` · 裁决 B3-1）。

## 为什么要有这条

发布端点（`app/api/v1/equip_list.py::publish_equipment_list`）的闸是
「**全局角色 或 项目内角色**」⇒ ⇒ ⇒ 前端也必须按**同一口径**决定
「要不要显示发布入口」⇒ ⇒ ⇒ 两份清单分居两个仓
（前端 `src/constants/equipPublishRoles.json` · 后端源码里的字面量）
⇒ ⇒ ⇒ **漂移不会被任何编译器抓住** ⇒ ⇒ ⇒ 而漂移的后果是
「有权的人看到入口却吃 403」/「无权的人看到入口却吃 403」
⇒ ⇒ ⇒ **假绿**（前端测试全绿、真实使用失败）。

⇒ ⇒ ⇒ 本守卫逐条比对 ⇒ ⇒ ⇒ **两边漂移即红**
（照 `test_equipment_status_vocabulary.py` / `test_admin_role_vocabulary.py`
的形状）。

## ⚠️ 为什么用 **AST** 取后端那组字面量（不是 import 常量）

⚠️ **全局分支必须保持字面量调用** —— `/meta/permissions`
（`meta_service.py::_scan_permissions`）靠 **AST 扫描** `require_roles(...)`
出权限矩阵行 ⇒ ⇒ ⇒ 把它改成变量 / 拆成两处 ⇒ **矩阵少行**
⇒ ⇒ ⇒ 所以那里**不能**提成常量 ⇒ ⇒ ⇒ 本守卫也**只能**用 AST 取。

## ⚠️ 跨包耦合 ⇒ **skipif**（不是失败）—— 但**只**在「前端包整个不在」时

⚠️ **跳过条件只能是「前端包整个不在」**（后端-only 的检出）⇒
**包在但文件不在 ⇒ 失败** ⇒ 否则守卫会在无人察觉的情况下消失。
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

#: 仓库根 = 本文件的上三级（tests/architecture/ → tests/ → pcs-backend/ → 根）
_REPO_ROOT = Path(__file__).resolve().parents[3]
#: 前端发布角色表（**相对**路径 ⇒ 不写死绝对路径）
_ROLES_REL = Path("pcs-frontend") / "src" / "constants" / "equipPublishRoles.json"
#: 后端发布端点源码
_ENDPOINT_REL = Path("pcs-backend") / "app" / "api" / "v1" / "equip_list.py"

#: 前端**包**目录（相对仓库根）
_FRONTEND_DIR = _REPO_ROOT / "pcs-frontend"

pytestmark = pytest.mark.skipif(
    not _FRONTEND_DIR.is_dir(),
    reason="前端包不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _roles_path() -> Path:
    """角色表文件路径（**存在性是守卫的一部分** ⇒ 缺文件 ⇒ 失败，不是跳过）。"""
    path = _REPO_ROOT / _ROLES_REL
    assert path.is_file(), (
        f"前端发布角色表不见了：{_ROLES_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ 前后端发布口径漂移从此没人抓 ⇒ "
        "恢复这个文件，或同步删掉这条守卫。"
    )
    return path


def _string_literals(node: ast.AST | None) -> list[str]:
    """取元组字面量里的字符串（**非**字面量一律跳过 ⇒ 空列表）。"""
    if not isinstance(node, ast.Tuple):
        return []
    return [
        e.value
        for e in node.elts
        if isinstance(e, ast.Constant) and isinstance(e.value, str)
    ]


def _backend_publish_roles() -> tuple[list[str], list[str]]:
    """从后端**源码**里取发布端点的两组角色（AST ⇒ 不 import、不执行）。

    返回 `(全局角色, 项目内角色)`。
    """
    tree = ast.parse((_REPO_ROOT / _ENDPOINT_REL).read_text(encoding="utf-8"))

    # 模块级常量（`_PUBLISH_PROJECT_ROLES: tuple[str, ...] = (...)` ⇒ **带注解** ⇒ AnnAssign）
    module_consts: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            values = _string_literals(node.value)
            if values:
                module_consts[node.target.id] = values
        elif (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            values = _string_literals(node.value)
            if values:
                module_consts[node.targets[0].id] = values

    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.AsyncFunctionDef)
            and node.name == "publish_equipment_list"
        ):
            continue
        global_roles: list[str] = []
        project_roles: list[str] = []
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Call) or not isinstance(sub.func, ast.Name):
                continue
            if sub.func.id == "require_roles":
                # ⚠️ `args[0]` 是 actor ⇒ 角色是 `args[1:]`
                global_roles = _string_literals(
                    ast.Tuple(elts=list(sub.args[1:]), ctx=ast.Load())
                )
            elif sub.func.id == "require_project_role":
                for kw in sub.keywords:
                    if kw.arg == "allowed_roles" and isinstance(kw.value, ast.Name):
                        project_roles = module_consts.get(kw.value.id, [])
        return global_roles, project_roles

    raise AssertionError(
        "后端找不到 `publish_equipment_list` 端点 ⇒ 守卫失效"
        "（端点被改名 / 挪走 ⇒ 请同步改这条守卫）"
    )


def _frontend_roles() -> dict[str, list[str]]:
    data = json.loads(_roles_path().read_text(encoding="utf-8"))
    assert isinstance(data, dict), "发布角色表必须是**对象**（`global` / `project` 两键）"
    assert set(data) == {"global", "project"}, (
        f"发布角色表的键必须是 {{global, project}}，实际是 {sorted(data)}"
    )
    return data


def test_前端全局发布角色与后端发布闸一致() -> None:
    """前端 `global` == 后端 `require_roles(user, ...)` 的那组字面量。"""
    frontend = _frontend_roles()
    global_roles, _ = _backend_publish_roles()

    assert sorted(frontend["global"]) == sorted(global_roles), (
        f"前后端**全局**发布角色漂移："
        f"前端 {sorted(frontend['global'])} / 后端 {sorted(global_roles)} ⇒ ⇒ ⇒ "
        "前端会把**有权的人**挡在入口外（或把**无权的人**放进来 ⇒ 403）"
    )


def test_前端项目内发布角色与后端发布闸一致() -> None:
    """前端 `project` == 后端 `_PUBLISH_PROJECT_ROLES`。"""
    frontend = _frontend_roles()
    _, project_roles = _backend_publish_roles()

    assert sorted(frontend["project"]) == sorted(project_roles), (
        f"前后端**项目内**发布角色漂移："
        f"前端 {sorted(frontend['project'])} / 后端 {sorted(project_roles)} ⇒ ⇒ ⇒ "
        "纯项目内 `PROJECT_LEAD` / `DESIGNER` 会被前端误判成无权（入口消失）"
    )


def test_发布角色表没有重复() -> None:
    """重复 ⇒ ⇒ ⇒ 前端清单里有同一个角色出现两次（口径含糊）。"""
    frontend = _frontend_roles()
    for key in ("global", "project"):
        values = frontend[key]
        assert len(values) == len(set(values)), f"发布角色表 `{key}` 有重复：{values}"


def test_两组角色都不为空() -> None:
    """⚠️ 两组都空 ⇒ 那不是「一致」，是「两边都坏了」⇒ ⇒ ⇒ 守卫要红。"""
    frontend = _frontend_roles()
    assert frontend["global"], "全局发布角色空了 ⇒ 没有人能发布"
    assert frontend["project"], "项目内发布角色空了 ⇒ 纯项目负责人永远发不了"
