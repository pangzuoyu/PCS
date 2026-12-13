#!/usr/bin/env python
"""**守卫覆盖审计**的端点枚举（P10-F · F3）。

## 为什么要有这个脚本

F3-T1 的范围提案说「端点清单可复跑」⇒ ⇒ **可复跑**就得有个脚本 ⇒ ⇒
否则「313 个端点」这个数**谁也验不了**（裁决 2026-11-18 · 建议改 #8）。

⇒ ⇒ 而且它输出的**不只是清单**，还有**守卫三态**（见下）⇒ ⇒
F3-T2/T3 的「4 问表」的第 ② 问（该 id 是否按当前用户/项目做授权判定）
**可以从这个输出里直接取初判** ⇒ ⇒ 免得每个端点都靠人眼重扫一遍。

## ⚠️ **守卫四态**（2026-11-18 裁决 · 修的是初判口径 · **F3-T3b 又修了一次**）

| 态 | 判据（端点体 / 签名里出现的调用） | 含义 | 后续 |
|---|---|---|---|
| `authz` | `check_project_access_or_404` · `check_project_access` | 判「**这个 id 是不是你的**」 | 候选「已覆盖」⇒ F3-T2 核**断言行** |
| `role_only` | `require_roles`（角色闸）· `current_actor`（只认证）· `current_user`（只认证） | 只判「你是什么角色 / 你是谁」⇒ **不判项目归属** | ⚠️ **优先审** —— ce review #5 的形状 |
| `type_only` | `require_formal_workspace` · `require_formal_project_workspace` | 判「**这个工作区是不是 FORMAL**」⇒ ⇒ **既不判项目归属、也不判身份** | ⚠️ **不是授权闸**（见下） |
| `none` | 四个都没出现 | 端点里看不到任何守卫调用 | 候选缺口（**守卫可能在 service 层** ⇒ 不等于真缺口） |

⚠️ **为什么不能合成一档**（裁决前的失真）：

- `current_actor` / `current_user` 是「**拿到当前用户**」，**不是**「判断授权」；
- `require_roles` 是**角色闸**，**不是**项目级授权。

把它们算成「有守卫」⇒ ⇒ **假阴性**：一个端点调了 `current_actor` 但没
`check_project_access` ⇒ ⇒ 被判「有守卫」⇒ ⇒ **不进候选缺口**
⇒ ⇒ **真缺口被漏掉** ⇒ ⇒ 漏掉的缺口**不会**进入后续审计
⇒ ⇒ 比假阳性危险。

⚠️ ⚠️ **F3-T3b 实测踩到的两个分类错误**（⇒ ⇒ 都有守卫测试钉着）：

1. **`current_user` 不在「只认证」那一档** ⇒ ⇒ `meta.py` 的 6 个端点
   （**全部**用 `Depends(current_user)`）被误判成 `none`
   ⇒ ⇒ 审计者会以为它们「匿名可读」⇒ ⇒ **结论整个是错的**
   ⇒ ⇒ ⇒ `current_user` 无 Bearer 头 ⇒ ⇒ **401** ⇒ ⇒ 它与 `current_actor` 同档。
2. **`require_formal_project_workspace` 被算成「项目授权闸」** ⇒ ⇒ **假阳性**
   ⇒ ⇒ 它只判「工作区是不是 FORMAL」⇒ ⇒ **一次也没查 `user_projects`**
   ⇒ ⇒ 而且它是 **fail-open** 的（项目没挂工作区 ⇒ ⇒ 直接放行）
   ⇒ ⇒ ⇒ 算成 `authz` ⇒ ⇒ 端点表说「已覆盖」⇒ ⇒ **结论是错的**
   ⇒ ⇒ ⇒ 它自己单独一档（`type_only`）。

⚠️ **教训**：**分类表本身也要被审** ⇒ ⇒ 否则「工具给的初判」会把
**工具的错**带进**审计的结论**⇒ ⇒ ⇒ 工具的每个分类都要有守卫测试。

## 用法

```bash
# 人读的表（端点 · 三态 · 参数）
uv run python scripts/audit_list_endpoints.py --module config

# 机器读（给后续脚本用）
uv run python scripts/audit_list_endpoints.py --json > /tmp/endpoints.json

# 只要模块与端点数
uv run python scripts/audit_list_endpoints.py --counts
```

⚠️ **口径**：只扫 `app/api/v1/*.py` 里的 **`APIRouter` 装饰的函数**
⇒ ⇒ `app/main.py` 里直接挂的端点（若将来有）**不在其中**。
⚠️ **「守卫不在端点体里」≠「没守卫」** —— 守卫可能在 service 层
⇒ ⇒ 本脚本的输出**只是初判**，不是审计结论。
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

#: 后端目录（本文件在 `pcs-backend/scripts/` ⇒ ⇒ 父目录就是）。
BACKEND = Path(__file__).resolve().parents[1]
#: 被扫的端点目录。
API_DIR = BACKEND / "app" / "api" / "v1"

#: **项目级授权闸** —— 判「这个 id 是不是你的」。
#:
#: ⚠️ **这里不能放 `require_formal_project_workspace`**（F3-T3b 实测踩过）：
#: 它只判「项目所在的工作区是不是 FORMAL」⇒ ⇒ **一次也没查 `user_projects`**
#: ⇒ ⇒ 而且 **fail-open**（项目没挂工作区 ⇒ ⇒ 直接放行）
#: ⇒ ⇒ 算成授权闸 ⇒ ⇒ 端点表说「已覆盖」⇒ ⇒ **结论是错的**。
AUTHZ_GUARDS = frozenset(
    {
        "check_project_access_or_404",
        "check_project_access",
        # ⚠️ **2026-12-09 · 批 S1（TODO-128）**：`check_record_access_or_404`
        # ⇒ ⇒ 它是「按**记录的** `project_id` 判归属」的等价物
        # ⇒ ⇒ （内部直接委托 `check_project_access_or_404`）
        # ⇒ ⇒ ⇒ **此前没登记** ⇒ ⇒ ⇒ 端点表把「按记录判归属」的端点
        # ⇒ ⇒ ⇒ 判成「无项目守卫」⇒ ⇒ ⇒ **假阴性**（`records_actions` 的 13 个
        # ⇒ ⇒ ⇒ 写端点全在里面 —— 它们调的是本地 helper `load_record`）。
        "check_record_access_or_404",
        # ⚠️ **2026-12-09 · 批 S2g（TODO-273）**：`has_project_access`
        # ⇒ ⇒ 它是**服务层的项目归属谓词**（`app/services/user_project_service.py`）
        # ⇒ ⇒ ⇒ 物流面（bug-2142 的修复）、`lineage`、`equip_list`、
        # ⇒ ⇒ ⇒ `stream_batch_service` **都用它判项目归属**
        # ⇒ ⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 连**同模块**的调用都认不出
        # ⇒ ⇒ ⇒ ⇒ 端点被误判 `role_only` ⇒ ⇒ ⇒ ⇒ **掉出守卫台账**
        # ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」。
        # ⚠️ 它是**谓词**（回 bool）不是抛错器 ⇒ ⇒ 抛 404 是**调用方**的活
        # ⇒ ⇒ ⇒ 但「这个端点判了项目归属」这件事成立 ⇒ ⇒ ⇒ 归 `authz`。
        "has_project_access",
        # ⚠️ **2026-12-09 · 批 S2h（TODO-129 后半）**：`check_user_project_access`
        # ⇒ ⇒ 它是**服务层的 classmethod**（`UserProjectService` 上的）
        # ⇒ ⇒ ⇒ `equip_list` 的 GET / DELETE **两个端点**都调它
        # ⇒ ⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 它们被误判 `role_only`
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **从来没进过任何守卫台账** ⇒ ⇒ ⇒ 「有守卫却从没被测过」
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **它没有 SYSTEM_ADMIN bypass**
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （docstring 明写「本函数仅做 UserProject 行检查」）
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与 `has_project_access` 的**语义差别**
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 必须写进注释 ⇒ 否则后人「顺手统一」会改坏。
        "check_user_project_access",
        # ⚠️ **2026-11-18 · ce-code-review（TODO-192 #6）**：**service 层**那两份
        # ⇒ ⇒ 也是「项目/工作区授权闸」⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 端点表把
        # ⇒ ⇒ 「只调了 service 层守卫」的端点判成「无守卫」⇒ ⇒ **假阴性**。
        "require_project_access_or_404",
        "require_workspace_access_or_404",
    }
)

#: **跨模块解析时允许的包前缀** ⇒ ⇒ 别的包的 import **一律不解析**。
#:
#: ⚠️ **为什么只认这两个**：
#: ① `app.api.v1.*` —— 端点所在的 api 层（批 S2 加的）；
#: ② `app.services.*` —— **服务层**（批 S2g 加的 ⇒ ⇒ ⇒ TODO-273 的正题）。
#:
#: ⚠️ **老理由已经换掉了**（批 S2 时写的是「只认 api 层 ⇒ 免得跟 api 目录里
#: 碰巧同名的函数配对」）⇒ ⇒ ⇒ 现在**按「模块自己的路径」解析**
#: ⇒ ⇒ ⇒ 每个 import 都回到**它自己的模块** ⇒ ⇒ ⇒ 认错人**不再可能**
#: ⇒ ⇒ ⇒ 所以**可以**安全地把服务层也纳进来。
CROSS_MODULE_PACKAGES = ("app.api.v1.", "app.services.")
#: **角色闸** —— 判「你是什么角色」⇒ **不判项目归属**。
#: **可见性过滤** —— 判「这条记录你看不看得见」⇒ ⇒ **不判 404 项目守卫**。
#:
#: ⚠️ **2026-12-10 · 批 S2m（TODO-128 收尾）**：这是**新增的一档**
#: ⇒ ⇒ ⇒ 此前它**压根不被收集** ⇒ ⇒ ⇒ 「这个端点有可见性过滤」这件事
#: ⇒ ⇒ ⇒ **隐形**（审计者只看到「无守卫」⇒ ⇒ ⇒ 结论是错的）。
#:
#: ⚠️ **为什么不能归 `authz`**：`visible_clause`（`definition_service.py`）
#: ⇒ ⇒ ⇒ 比项目归属**宽**（自己的草稿 / 公司级模板也对**非成员**可见）
#: ⇒ ⇒ ⇒ 且它的形状是**「查不到」**（列表为空 / 详情 404）
#: ⇒ ⇒ ⇒ 而**不是** `check_project_access_or_404` 那种「无权 ⇒ 404」
#: ⇒ ⇒ ⇒ 归进 `authz` ⇒ ⇒ ⇒ 端点表会说「有 404 项目守卫」⇒ ⇒ ⇒ **结论是错的**
#: ⇒ ⇒ ⇒ ⇒ 且会连带把**列表**端点翻成 authz ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ 而列表端点进不了 404 守卫矩阵 ⇒ ⇒ ⇒ ⇒ ⇒ **矩阵自相矛盾**。
#:
#: ⇒ ⇒ ⇒ 所以：**单独报出来**（端点行的 `scoped_filters` 字段）
#: ⇒ ⇒ ⇒ 「有可见性过滤」不再隐形 ⇒ ⇒ ⇒ 而 `state` 仍按 404 守卫的口径判。
SCOPE_FILTERS = frozenset(
    {
        "visible_clause",
        "project_member_exists",
        # ⚠️ **2026-12-10 · 批 S2m**：`authorized_project_ids`（`_guard.py`）
        # ⇒ ⇒ ⇒ 它是「**调用者被授权的项目集合**」⇒ ⇒ ⇒ 端点拿它过滤
        # ⇒ ⇒ ⇒ **列表**里的行 ⇒ ⇒ ⇒ 形状是「**看不见**」（不是 404 守卫）
        # ⇒ ⇒ ⇒ 与 `visible_clause` 同档 ⇒ ⇒ ⇒ 不能归 `authz`
        # ⇒ ⇒ ⇒ （归进 `authz` ⇒ ⇒ ⇒ 会让列表端点进 404 守卫矩阵
        # ⇒ ⇒ ⇒ ⇒ ⇒ 而列表端点**进不了**那个矩阵 ⇒ ⇒ ⇒ ⇒ ⇒ 自相矛盾）。
        "authorized_project_ids",
    }
)

#: **角色闸** —— 判「你是什么角色」⇒ ⇒ **不判项目归属**。
ROLE_GUARDS = frozenset({"require_roles"})
#: **只认证** —— 判「你是谁」⇒ **不判任何归属**。
#:
#: ⚠️ **`current_user` 也在这一档**（F3-T3b 实测踩过）：`app/api/v1/auth.py`
#: 里的它无 Bearer 头 ⇒ ⇒ **401** ⇒ ⇒ 与 `current_actor` 同档
#: ⇒ ⇒ 不认它 ⇒ ⇒ `meta.py` 的 6 个端点被误判成「无任何守卫」。
WHOAMI_GUARDS = frozenset({"current_actor", "current_user"})
#: **工作区类型闸** —— 判「这个工作区是不是 FORMAL」⇒ ⇒ **既不判身份、也不判归属**。
TYPE_GUARDS = frozenset(
    {
        "require_formal_workspace",
        "require_formal_project_workspace",
        # ⚠️ **2026-11-18**：`require_formal_workspace_type`（从依赖里拆出来的
        # ⇒ ⇒ **同一份**类型闸实现 ⇒ ⇒ 要跟依赖版**同档**。
        "require_formal_workspace_type",
    }
)

#: HTTP 方法（FastAPI 路由装饰器名）。
METHODS = ("get", "post", "put", "patch", "delete", "head", "options")


def _call_tail(node: ast.AST) -> str | None:
    """取调用**被调用者**的末段名（`svc.check_project_access` ⇒ `check_project_access`）。"""
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return None


def _router_prefix(tree: ast.Module) -> str:
    """模块级 `router = APIRouter(prefix=...)` 的前缀（没有就是空串）。

    ⚠️ **两个坑**（都实测踩过 ⇒ ⇒ 都有守卫钉着）：

    ① **`Assign` 与 `AnnAssign` 都要认** —— 带类型标注的写法
    （`router: APIRouter = APIRouter(prefix="/x")`）会让前缀**整段漏掉**；
    ② **判的是「赋值目标叫 router」**，不是「调用者是 router」⇒ ⇒
    `APIRouter(...)` 的调用者是**类名** ⇒ ⇒ 判错 ⇒ ⇒ 前缀照样漏。
    ⇒ ⇒ 后果一样：端点表里的路径**对不上真实路径** ⇒ ⇒ 审计时按表找端点会**找错**。
    """
    for node in tree.body:
        value: ast.expr | None = None
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            value = node.value
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign):
            value = node.value
            targets = [node.target]
        if not isinstance(value, ast.Call):
            continue
        func = value.func
        # ⚠️ `APIRouter(...)` 可以写成 **Name**（`from fastapi import APIRouter`）
        # 也可以写成 **Attribute**（`fastapi.APIRouter(...)`）⇒ ⇒ 两种都要认
        # ⇒ ⇒ 只认一种 ⇒ ⇒ 前缀静默漏掉（实测踩过）。
        is_api_router = (
            isinstance(func, ast.Name) and func.id == "APIRouter"
        ) or (isinstance(func, ast.Attribute) and func.attr == "APIRouter")
        if not is_api_router:
            continue
        if not any(isinstance(t, ast.Name) and t.id == "router" for t in targets):
            continue
        for kw in value.keywords:
            if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                return str(kw.value.value)
    return ""


def _router_prefixes(tree: ast.Module) -> dict[str, str]:
    """模块级**每一个** `APIRouter` 变量 ⇒ ⇒ 它**自己**的前缀。

    ⚠️ **2026-12-10 · 批 S2m（TODO-128 收尾）**：此前 `_router_prefix`
    ⇒ ⇒ ⇒ 只认**第一个**名叫 `router` 的变量 ⇒ ⇒ ⇒ 一个模块里
    ⇒ ⇒ ⇒ **第二个**路由变量（真实形状：`sim_imports_query.py` 的
    ⇒ ⇒ ⇒ `project_router`）的端点**整条漏掉**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「审计工具覆盖了全部端点」这句话是**假的**。

    ⚠️ **`Assign` 与 `AnnAssign` 都要认**（与 `_router_prefix` 同口径）。
    """
    out: dict[str, str] = {}
    for node in tree.body:
        value: ast.expr | None = None
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            value = node.value
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign):
            value = node.value
            targets = [node.target]
        if not isinstance(value, ast.Call):
            continue
        func = value.func
        is_api_router = (
            isinstance(func, ast.Name) and func.id == "APIRouter"
        ) or (isinstance(func, ast.Attribute) and func.attr == "APIRouter")
        if not is_api_router:
            continue
        prefix = ""
        for kw in value.keywords:
            if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                prefix = str(kw.value.value)
        for t in targets:
            if isinstance(t, ast.Name):
                out[t.id] = prefix
    return out


def _decorator_route(
    func: ast.FunctionDef, routers: dict[str, str] | None = None
) -> tuple[str, str, str] | None:
    """返回 `(method, path, router_name)`；不是路由装饰器则 `None`。

    ⚠️ **2026-12-10 · 批 S2m**：认**任意**已注册的路由变量
    ⇒ ⇒ ⇒ （此前只认名叫 `router` 的 ⇒ ⇒ ⇒ 第二个路由变量整条漏掉）。

    ⚠️ `routers` 省略时**只认 `router`**（与老行为一致 ⇒ ⇒ 外部调用不炸）。
    """
    # ⚠️ **`router` 永远认**（即便本模块没定义它）⇒ ⇒ ⇒ 有些模块是从别处
    # ⇒ ⇒ ⇒ import 一个 `router` 来的 ⇒ ⇒ ⇒ 前缀无从得知 ⇒ ⇒ ⇒ 用空串
    # ⇒ ⇒ ⇒ （与老行为一致 ⇒ ⇒ ⇒ 不丢端点）。
    known = {"router": ""} if routers is None else (set(routers) | {"router"})
    for dec in func.decorator_list:
        if not isinstance(dec, ast.Call):
            continue
        target = dec.func
        if not (
            isinstance(target, ast.Attribute)
            and target.attr in METHODS
            and isinstance(target.value, ast.Name)
            and target.value.id in known
        ):
            continue
        path = ""
        if dec.args and isinstance(dec.args[0], ast.Constant):
            path = str(dec.args[0].value)
        for kw in dec.keywords:
            if kw.arg == "path" and isinstance(kw.value, ast.Constant):
                path = str(kw.value.value)
        return target.attr.upper(), path, target.value.id
    return None


def _path_params(path: str) -> list[str]:
    """路径里的 `{param}` 占位符。"""
    return [
        seg[1:-1]
        for seg in path.split("/")
        if seg.startswith("{") and seg.endswith("}")
    ]


def _signature_params(func: ast.FunctionDef) -> list[str]:
    """端点的**参数名**（路径参数 + 查询参数 + body）。"""
    args = func.args
    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
    return names


def _alias_guards(tree: ast.Module) -> dict[str, set[str]]:
    """模块级**类型别名** ⇒ ⇒ 它内含的守卫名。

    ⚠️ 为什么需要：`report.py` 等模块把依赖注入写成**别名**
    （`ActorDep = Annotated[_Actor, Depends(current_actor)]`）
    ⇒ ⇒ 端点签名里只有 `actor: ActorDep` ⇒ ⇒ **字面量 `current_actor`
    一个都看不到** ⇒ ⇒ 只扫名字 ⇒ ⇒ 会把它判成「**无任何调用**」
    ⇒ ⇒ **假阴性**（端点其实**有**认证）。
    """
    out: dict[str, set[str]] = {}
    interesting = AUTHZ_GUARDS | ROLE_GUARDS | WHOAMI_GUARDS | TYPE_GUARDS | SCOPE_FILTERS
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
        hits = names & interesting
        if not hits:
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                out[target.id] = hits
    return out


def _guard_calls(func: ast.FunctionDef, aliases: dict[str, set[str]] | None = None) -> list[str]:
    """端点体 + 签名默认值里出现的**守卫**调用名（去重、保序）。

    ⚠️ **只留四类守卫**（授权闸 / 角色闸 / 只认证 / 类型闸）⇒ ⇒ 其余调用名
    （`select` / `commit` / `model_validate` …）不进表 ⇒ ⇒ 表读得懂。
    ⚠️ **签名里的 `Depends(current_actor)` 也要算** ⇒ ⇒ 多数端点是用
    依赖注入拿当前用户的 ⇒ ⇒ 只扫函数体 ⇒ ⇒ 会误判成「无任何调用」。
    ⚠️ **别名（`ActorDep`）也要解开** ⇒ ⇒ 否则「有认证」会被判成「没有」。
    """
    # ⚠️⚠️ **2026-11-18 · ce-code-review（TODO-192 #6）**：**类型闸也要收**
    # ⇒ ⇒ 此前 `interesting` **不含** `TYPE_GUARDS` ⇒ ⇒ 函数体里的类型闸
    # ⇒ ⇒ **一个都收不到** ⇒ ⇒ ⇒ `type_only` 这一档**不可达**
    # ⇒ ⇒ ⇒ 「三态 → 四态」那次修复（bug-2190）**没做完** ⇒ ⇒ 四态里有一态是空的。
    interesting = AUTHZ_GUARDS | ROLE_GUARDS | WHOAMI_GUARDS | TYPE_GUARDS | SCOPE_FILTERS
    aliases = aliases or {}
    found: list[str] = []

    def _add(name: str | None) -> None:
        if name in interesting and name not in found:
            found.append(name)

    for node in ast.walk(func):
        if isinstance(node, ast.Call):
            _add(_call_tail(node))
        elif isinstance(node, ast.Name):
            # ⚠️ **裸名字引用也要算** —— `Depends(current_actor)` 的**外层**
            # 调用名是 `Depends` ⇒ ⇒ 只看调用尾名 ⇒ ⇒ `current_actor` 被漏
            # ⇒ ⇒ 端点被误判成「无任何调用」⇒ ⇒ **假阳性**。
            _add(node.id)
            # ⚠️ **别名解包** —— `actor: ActorDep` ⇒ ⇒ 别名里藏着守卫。
            for hit in aliases.get(node.id, ()):  # type: ignore[arg-type]
                _add(hit)
    return found


def classify(guards: list[str]) -> str:
    """守卫**四态**（见文件头）。"""
    if AUTHZ_GUARDS & set(guards):
        return "authz"
    if ROLE_GUARDS & set(guards) or WHOAMI_GUARDS & set(guards):
        return "role_only"
    if TYPE_GUARDS & set(guards):
        return "type_only"
    return "none"


def _rel(path: Path) -> str:
    """相对后端目录的路径（**不在后端目录内**就原样返回 ⇒ 别让相对化炸掉）。"""
    try:
        return str(path.relative_to(BACKEND))
    except ValueError:
        return str(path)


def _module_local_funcs(tree: ast.Module) -> set[str]:
    """模块里定义的**本地函数/异步函数**名（不含端点自己）。"""
    return {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _local_calls(func: ast.FunctionDef, locals_: set[str]) -> list[str]:
    """端点体里调用的**本地函数**（⇒ ⇒ 守卫可能藏在里面）。

    ⚠️ 为什么要有这一列：`report.py` 的
    `GET /report/{id}/download` 调的是**本地封装** `_guard_project(...)`
    ⇒ ⇒ 只看「已知守卫名」会把它判成「无任何调用」⇒ ⇒ **假阳性**
    ⇒ ⇒ 这一列告诉审计者「**去读这个本地函数**」。
    """
    found: list[str] = []
    for node in ast.walk(func):
        if isinstance(node, ast.Call):
            tail = _call_tail(node)
            if tail in locals_ and tail not in found and tail != func.name:
                found.append(tail)
    return found


def _dependency_targets(func: ast.FunctionDef) -> list[str]:
    """端点签名里 `Depends(...)` 指向的**依赖函数名**（去重、保序）。

    ⚠️ **2026-12-13（清理计划 §1.4 · `110`）**：守卫写在**依赖**里是
    **FastAPI 的合法形状** ⇒ ⇒ ⇒ 而且**往往是必须的** ——
    FastAPI 的顺序是「**先解依赖、后校验请求体**」⇒ ⇒ ⇒ 守卫写在端点体里
    ⇒ ⇒ ⇒ **载荷校验抢先** ⇒ ⇒ ⇒ 「无权」与「载荷错」因此**可区分**
    ⇒ ⇒ ⇒ 端点把守卫挪进依赖（真实形状：`streams.py::_guard_state_point_dep`）。

    ⇒ ⇒ ⇒ 若审计工具**只扫端点体** ⇒ ⇒ ⇒ 依赖里的守卫**看不见**
    ⇒ ⇒ ⇒ 端点被误判 `role_only` ⇒ ⇒ ⇒ 「有守卫却从没被测过」
    ⇒ ⇒ ⇒ ⇒ 且棘轮（`test_project_scope_forward_ratchet`）会**误报**。

    ⚠️ **两种写法都要认**：
    - `Annotated[X, Depends(_guard_x)]` ⇒ `Depends` 在**注解**里；
    - `x: X = Depends(_guard_x)` ⇒ `Depends` 在**默认值**里。
    """
    found: list[str] = []

    def _add_from_call(call: ast.Call) -> None:
        if _call_tail(call) != "Depends" or not call.args:
            return
        target = call.args[0]
        name: str | None = None
        if isinstance(target, ast.Name):
            name = target.id
        elif isinstance(target, ast.Attribute):
            name = target.attr
        if name and name not in found:
            found.append(name)

    for arg in list(func.args.args) + list(func.args.kwonlyargs):
        if arg.annotation is None:
            continue
        for node in ast.walk(arg.annotation):
            if isinstance(node, ast.Call):
                _add_from_call(node)
    # ⚠️ **默认值**里的 `Depends`（`x: X = Depends(_guard_x)`）——
    # ⚠️ 位置参数的默认值在 `args.defaults`（**对齐末尾几个**），
    # ⚠️ 关键字参数的在 `args.kw_defaults`（逐个，可为 `None`）。
    positional = list(func.args.args)
    for arg, default in zip(positional[-len(func.args.defaults):], func.args.defaults):
        for node in ast.walk(default):
            if isinstance(node, ast.Call):
                _add_from_call(node)
    for default in func.args.kw_defaults:
        if default is None:
            continue
        for node in ast.walk(default):
            if isinstance(node, ast.Call):
                _add_from_call(node)
    return found


def _local_func_map(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    """模块里定义的**本地函数/异步函数** ⇒ 名字 → 定义节点。"""
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _conditional_guard_calls(
    func: ast.FunctionDef, aliases: dict[str, set[str]] | None = None
) -> list[str]:
    """**只在条件分支里**出现的守卫名（⇒ ⇒ 守卫**不一定**触发）。

    ⚠️ **2026-12-09 · 批 S1（TODO-128）**：这是审计工具的**第三条盲区**。
    端点写成

        if project_id is not None:
            await check_project_access_or_404(...)

    ⇒ ⇒ 守卫**名**在 ⇒ ⇒ 工具判它 `authz` ⇒ ⇒ ⇒ 但**不传 `project_id`
    时守卫根本不跑** ⇒ ⇒ ⇒ **fail-open** ⇒ ⇒ ⇒ 端点表说「有守卫」⇒ ⇒ ⇒
    **结论是错的**（这正是 `GET /util/results` 的形状）。

    ⇒ ⇒ 本函数扫 `if` / `try` / `for` / `while` / `with` 的**分支体**
    ⇒ ⇒ 命中 ⇒ ⇒ 记成「条件守卫」⇒ ⇒ 与**无条件**守卫分开报。
    """
    interesting = AUTHZ_GUARDS | ROLE_GUARDS | WHOAMI_GUARDS | TYPE_GUARDS | SCOPE_FILTERS
    aliases = aliases or {}
    found: list[str] = []

    def _add(name: str | None) -> None:
        if name in interesting and name not in found:
            found.append(name)

    def _scan(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.If, ast.Try, ast.For, ast.While, ast.With)):
                for sub in ast.walk(child):
                    if isinstance(sub, ast.Call):
                        _add(_call_tail(sub))
                    elif isinstance(sub, ast.Name):
                        for hit in aliases.get(sub.id, ()):  # type: ignore[arg-type]
                            _add(hit)
            else:
                _scan(child)

    _scan(func)
    return found


def _unconditional_guard_calls(
    func: ast.FunctionDef, aliases: dict[str, set[str]] | None = None
) -> list[str]:
    """**不在任何条件分支里**的守卫名（⇒ ⇒ 端点一进来就一定触发）。"""
    interesting = AUTHZ_GUARDS | ROLE_GUARDS | WHOAMI_GUARDS | TYPE_GUARDS | SCOPE_FILTERS
    aliases = aliases or {}
    found: list[str] = []

    def _add(name: str | None) -> None:
        if name in interesting and name not in found:
            found.append(name)

    def _scan(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.If, ast.Try, ast.For, ast.While, ast.With)):
                continue  # ⛔ 分支体不算「无条件」
            if isinstance(child, ast.Call):
                _add(_call_tail(child))
            elif isinstance(child, ast.Name):
                for hit in aliases.get(child.id, ()):  # type: ignore[arg-type]
                    _add(hit)
            _scan(child)

    _scan(func)
    return found


def _self_calls(func: ast.FunctionDef) -> list[str]:
    """函数体里对**同一个类**的别的方法的调用（`self._authorize(...)`）。"""
    out: list[str] = []
    for node in ast.walk(func):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        recv = node.func.value
        if isinstance(recv, ast.Name) and recv.id == "self":
            if node.func.attr not in out:
                out.append(node.func.attr)
    return out


def _resolve_guards_in(
    node: ast.FunctionDef,
    funcs: dict[str, ast.FunctionDef],
    aliases: dict[str, set[str]],
    seen: frozenset[str] = frozenset(),
    class_methods: dict[str, ast.FunctionDef] | None = None,
) -> set[str]:
    """**给定一个函数节点** ⇒ ⇒ 它（及它调的本地 helper）触发的守卫名。

    ⚠️ **2026-12-10 · 批 S2m（TODO-128 收尾）**：`class_methods`
    ⇒ ⇒ ⇒ 给出**同一个类**的方法表 ⇒ ⇒ ⇒ 于是「类方法 → 类内另一个方法」
    ⇒ ⇒ ⇒ 这条链也能穿透（真实形状：`style_service.py` 的
    ⇒ ⇒ ⇒ `revise()` / `activate()` / `create()` → `self._authorize(...)`
    ⇒ ⇒ ⇒ 而守卫在 `_authorize` 里 ⇒ ⇒ ⇒ 此前**看不见**）。
    """
    found = set(_guard_calls(node, aliases))
    nested = frozenset(seen | {node.name})
    for callee in _local_calls(node, set(funcs)):
        found |= _resolve_local_guards(callee, funcs, aliases, nested)
    if class_methods:
        for m_name in _self_calls(node):
            if m_name in nested:
                continue
            m_node = class_methods.get(m_name)
            if m_node is None:
                continue
            found |= _resolve_guards_in(
                m_node, funcs, aliases, nested | {m_name}, class_methods
            )
    return found


def _resolve_local_guards(
    name: str,
    funcs: dict[str, ast.FunctionDef],
    aliases: dict[str, set[str]],
    seen: frozenset[str] = frozenset(),
) -> set[str]:
    """本地 helper **自己触发的守卫名**（含**递归**：A 调 B 调守卫）。

    ⚠️ **2026-12-09 · 批 S1（TODO-128）**：这是审计工具的**第二条盲区**。
    此前 `_local_calls()` 只**记录**本地 helper 的名字 ⇒ ⇒ **从不解析它的体**
    ⇒ ⇒ ⇒ 「守卫藏在本地 helper 里」的端点被判成「**无守卫**」
    ⇒ ⇒ ⇒ **假阴性** ⇒ ⇒ ⇒ 而这正是 `records_actions` 的 13 个写端点的形状
    （`load_record` ⇒ `check_record_access_or_404`）。

    ⚠️ **只解析**同模块的**本地**函数 ⇒ ⇒ **跨模块的 service 层守卫
    仍然看不见**（那需要全仓静态分析 ⇒ 本工具不做 ⇒ 端点表只当**初判**）。
    ⚠️ **批 S2g 已修**（跨模块 + 服务层）⇒ ⇒ 见 `_imported_helpers`。
    """
    if name in seen:
        return set()
    fn = funcs.get(name)
    if fn is None:
        return set()
    return _resolve_guards_in(fn, funcs, aliases, seen)


def _class_method_map(tree: ast.Module) -> dict[str, dict[str, ast.FunctionDef]]:
    """模块里的**类** ⇒ ⇒ `{类名: {方法名: 定义节点}}`。

    ⚠️ **批 S2g（TODO-273）**：守卫常常在**类的方法**里
    ⇒ ⇒ ⇒ `report_builder.py` 调 `DefinitionService(db).publish(...)`
    ⇒ ⇒ ⇒ 而 `publish` 里的 `require_project_access_or_404`
    ⇒ ⇒ ⇒ **模块级函数表里根本没有它** ⇒ ⇒ ⇒ 看不见 ⇒ ⇒ ⇒ 假阴性。
    """
    out: dict[str, dict[str, ast.FunctionDef]] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        out[node.name] = {
            m.name: m
            for m in node.body
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
    return out


def _instance_method_calls(
    func: ast.FunctionDef, instances: dict[str, str]
) -> set[tuple[str, str]]:
    """端点里对**实例**的方法调用 ⇒ ⇒ `{(类名, 方法名)}`。

    ⚠️ **只认两种形状**（避免把 `db.get(...)` 误认成 `DefinitionService.get`）：
    ① `Cls(...).method()` —— 直接在实例化上调；
    ② `var.method()` —— 其中 `var` 是**局部变量**，且它**被赋成了** `Cls(...)`。
    ⇒ ⇒ ⇒ 别的接收者（`db` · `session` …）一律不认。
    """
    out: set[tuple[str, str]] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            tail = _call_tail(node.value)
            if tail is not None:
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        instances[t.id] = tail
    for node in ast.walk(func):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        recv = node.func.value
        if isinstance(recv, ast.Name) and recv.id in instances:
            out.add((instances[recv.id], node.func.attr))
        elif isinstance(recv, ast.Call):
            tail = _call_tail(recv)
            if tail is not None:
                out.add((tail, node.func.attr))
    return out


def _called_names(func: ast.FunctionDef) -> set[str]:
    """端点体里**调用过**的所有名字（被调用者的末段名）。

    ⚠️ 与 `_local_calls` 的区别：后者只收**本模块定义的**名字
    ⇒ ⇒ ⇒ 跨模块 import 进来的 helper（`load_record`）不在其中
    ⇒ ⇒ ⇒ 需要一份「调用过什么」的**全集**。
    """
    out: set[str] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Call):
            tail = _call_tail(node)
            if tail:
                out.add(tail)
    return out


def _imported_helpers(tree: ast.Module) -> dict[str, tuple[str, str]]:
    """import 进来的 helper ⇒ ⇒ `{名字: (类别, 模块点号路径)}`。

    ⚠️ **类别** = `"api"`（`app.api.v1.*`）· `"svc"`（`app.services.*`）
    ⇒ ⇒ ⇒ 两类都收 ⇒ ⇒ ⇒ 但**各回各的目录**去解析 ⇒ ⇒ ⇒ 认不错人。

    ⚠️ **2026-12-09 · 批 S2（TODO-273）· 第四条盲区（api 层跨模块）**：
    `record_edits.py` 用 `from app.api.v1.records_actions import load_record`
    ⇒ ⇒ ⇒ 而 `_resolve_local_guards` **只解析同模块的本地函数**
    ⇒ ⇒ ⇒ 守卫**跨模块**时看不见 ⇒ ⇒ ⇒ 端点被误判成 `role_only`
    ⇒ ⇒ ⇒ ⇒ **它就掉出了守卫台账** ⇒ ⇒ ⇒ ⇒ **根本不会被测到**
    （`GET /records/{module}/{record_id}/edits` 实测如此）。

    ⚠️ **2026-12-09 · 批 S2g（TODO-273）· 第五条盲区（service 层跨模块）**：
    `stream_batch.py` 用 `from app.services.stream_batch_service import …`
    ⇒ ⇒ ⇒ 而服务层里调的是 `has_project_access`（**服务层的项目守卫谓词**）
    ⇒ ⇒ ⇒ 端点被误判 `role_only` ⇒ ⇒ ⇒ ⇒ 掉出守卫台账。
    ⇒ ⇒ ⇒ **修法**：按「模块自己的路径」解析（见 `_svc_module_tree`）⇒
    ⇒ ⇒ ⇒ 老理由（「只认 api 层，免得跟 api 目录里碰巧同名的函数配对」）
    ⇒ ⇒ ⇒ **不再成立** ⇒ ⇒ ⇒ 认错人**不可能** ⇒ ⇒ ⇒ 服务层可以安全纳入。
    """
    out: dict[str, tuple[str, str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        mod = node.module
        # ⚠️⚠️ **走白名单常量**（批 S2g 自证时发现：这里原本**硬编码**了两条
        # ⇒ ⇒ ⇒ 而 `CROSS_MODULE_PACKAGES` 是个**摆设** ⇒ ⇒ ⇒ 改它**没有任何效果**
        # ⇒ ⇒ ⇒ ⇒ 变异自证**测不出来** ⇒ ⇒ ⇒ ⇒ 白名单形同虚设）。
        kind = None
        for prefix in CROSS_MODULE_PACKAGES:
            if mod.startswith(prefix):
                kind = "api" if prefix.startswith("app.api.") else "svc"
                break
        if kind is None:
            continue
        for alias in node.names:
            out[alias.asname or alias.name] = (kind, mod)
    return out


def _svc_module_tree(dotted: str, services_dir: Path) -> ast.Module | None:
    """服务层模块（`app.services.a.b`）⇒ ⇒ 它的语法树（**按路径找文件**）。

    ⚠️ **按路径 ⇒ ⇒ 不会认错人** —— `app.services.report.definition_service`
    ⇒ ⇒ ⇒ 只可能落到 `app/services/report/definition_service.py`。
    """
    rel = dotted.removeprefix("app.services.")
    path = services_dir.joinpath(*rel.split(".")).with_suffix(".py")
    if not path.is_file():
        return None
    return ast.parse(path.read_text(encoding="utf-8"))


def _module_index(api_dir: Path) -> dict[str, ast.Module]:
    """api 目录里每个模块的语法树 ⇒ `{模块名: tree}`（供跨模块解析用）。"""
    out: dict[str, ast.Module] = {}
    for path in sorted(api_dir.glob("*.py")):
        out[path.stem] = ast.parse(path.read_text(encoding="utf-8"))
    return out


def required_roles(
    func: ast.FunctionDef, funcs: dict[str, ast.FunctionDef] | None = None
) -> list[str]:
    """端点里 `require_roles(...)` 声明的**允许角色**（去重、保序）。

    ⚠️ **2026-12-09 · 批 S1（TODO-128）**：守卫矩阵要发请求 ⇒ ⇒ ⇒ 必须知道
    **这个端点的角色闸放行哪些角色** ⇒ ⇒ ⇒ 否则用 `DESIGNER` 一发就 **403**
    ⇒ ⇒ ⇒ 连「项目守卫有没有触发」都测不到（403 盖住了 404）。

    ⇒ ⇒ 角色闸在**守卫之前** ⇒ ⇒ ⇒ 选错角色 ⇒ ⇒ ⇒ **越权断言变成 no-op**。

    ⚠️ **2026-12-13（清理计划 §1.4 · `110`）**：角色闸写在**依赖**里时
    ⇒ ⇒ ⇒ 端点体里扫不到 ⇒ ⇒ ⇒ `funcs` 给了就把**依赖里的角色闸**也算进来
    ⇒ ⇒ ⇒ （`streams.py::_guard_state_point_dep` 就是这个形状）。
    """
    roles: list[str] = []

    def _scan(target: ast.FunctionDef) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Call) and _call_tail(node) == "require_roles":
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if arg.value not in roles:
                            roles.append(arg.value)

    _scan(func)
    if funcs:
        for dep_name in _dependency_targets(func):
            dep = funcs.get(dep_name)
            if dep is not None:
                _scan(dep)
    return roles


def enumerate_endpoints(
    api_dir: Path = API_DIR, services_dir: Path | None = None
) -> list[dict[str, Any]]:
    """枚举全部端点（每个端点一条记录）。

    ⚠️ `services_dir` ⇒ ⇒ **服务层**的跨模块解析目录（默认 = `app/services`）。
    """
    if services_dir is None:
        services_dir = BACKEND / "app" / "services"
    out: list[dict[str, Any]] = []
    index = _module_index(api_dir)
    for path in sorted(api_dir.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        routers = _router_prefixes(tree)
        locals_ = _module_local_funcs(tree)
        funcs = _local_func_map(tree)
        aliases = _alias_guards(tree)
        imported = _imported_helpers(tree)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            route = _decorator_route(node, routers)
            if route is None:
                continue
            method, raw_path, router_name = route
            # ⚠️ **前缀取「装饰器所在的那个变量」的**（批 S2m）⇒ ⇒ 一个模块里
            # ⇒ ⇒ 多个路由变量时，各挂各的前缀（此前一律挂第一个的 ⇒ ⇒ 路径全错）。
            full_path = f"{routers.get(router_name, '')}{raw_path}"
            guards = _guard_calls(node, aliases)
            local_names = _local_calls(node, locals_)
            # ⚠️ **间接守卫**（批 S1）⇒ ⇒ 本地 helper 里藏的守卫也算「这个端点有」。
            indirect: list[str] = []
            for lname in local_names:
                for g in _resolve_local_guards(lname, funcs, aliases):
                    if g not in guards:
                        guards.append(g)
                        indirect.append(g)
            # ⚠️ **跨模块间接守卫**（批 S2 · TODO-273）⇒ ⇒ helper 是**import 进来**的
            # ⇒ ⇒ ⇒ 去**它自己的模块**里解析它的体 ⇒ ⇒ ⇒ 守卫才算数。
            # ⚠️ **批 S2g** ⇒ ⇒ 「它的模块」现在**包括服务层**（`app.services.*`）。
            cross: list[str] = []
            if imported:
                called = _called_names(node)
                instances: dict[str, str] = {}
                method_calls = _instance_method_calls(node, instances)
                for name, (kind, src_mod) in imported.items():
                    if name in locals_:
                        continue
                    if kind == "api":
                        src_tree = index.get(src_mod.rsplit(".", 1)[-1])
                    else:
                        src_tree = _svc_module_tree(src_mod, services_dir)
                    if src_tree is None:
                        continue
                    src_funcs = _local_func_map(src_tree)
                    src_aliases = _alias_guards(src_tree)
                    # ⚠️ **形状一**：模块级**函数** helper（批 S2）。
                    if name in src_funcs and name in called:
                        for g in _resolve_local_guards(name, src_funcs, src_aliases):
                            if g not in guards:
                                guards.append(g)
                                indirect.append(g)
                                cross.append(g)
                    # ⚠️ **形状二**：**类的方法**（批 S2g）⇒ ⇒
                    # ⇒ ⇒ `DefinitionService(db).publish(...)` 的 `publish`
                    # ⇒ ⇒ ⇒ 守卫在**方法体**里 ⇒ ⇒ ⇒ 模块级函数表里没有它。
                    src_classes = _class_method_map(src_tree)
                    methods = src_classes.get(name)
                    if methods:
                        for cls_name, m_name in sorted(method_calls):
                            if cls_name != name:
                                continue
                            m_node = methods.get(m_name)
                            if m_node is None:
                                continue
                            # ⚠️ **类内方法链**（批 S2m）⇒ ⇒ 把**同一个类**的
                            # ⇒ ⇒ 方法表传下去 ⇒ ⇒ ⇒ `self._authorize(...)` 里的
                            # ⇒ ⇒ ⇒ 守卫才算数（此前**看不见** ⇒ ⇒ 假阴性）。
                            for g in _resolve_guards_in(
                                m_node, src_funcs, src_aliases,
                                class_methods=methods,
                            ):
                                if g not in guards:
                                    guards.append(g)
                                    indirect.append(g)
                                    cross.append(g)
            # ⚠️ **依赖型守卫**（清理计划 §1.4 · `110`）⇒ ⇒ ⇒ 端点签名里
            # ⇒ ⇒ ⇒ `Depends(_guard_x)` 指向的**本地依赖**里的守卫
            # ⇒ ⇒ ⇒ **也算这个端点的守卫** ⇒ ⇒ ⇒ 否则端点表会说「没守卫」
            # ⇒ ⇒ ⇒ ⇒ 而棘轮会误报「这个端点漏守卫」。
            # ⚠️ 依赖**无条件**执行 ⇒ ⇒ ⇒ 它们的守卫**不是**「条件守卫」。
            dependency_guards: list[str] = []
            for dep_name in _dependency_targets(node):
                if dep_name not in funcs:
                    continue
                for g in _resolve_local_guards(dep_name, funcs, aliases):
                    if g not in guards:
                        guards.append(g)
                        indirect.append(g)
                        dependency_guards.append(g)
            # ⚠️ **条件守卫**（批 S1 第三条盲区）⇒ ⇒ 只在分支里跑的守卫。
            unconditional = set(_unconditional_guard_calls(node, aliases))
            conditional = [
                g for g in _conditional_guard_calls(node, aliases)
                if g not in unconditional
            ]
            params = _signature_params(node)
            path_params = _path_params(full_path)
            # ⚠️ **可见性过滤单独报**（批 S2m）⇒ ⇒ 「这个端点有可见性过滤」
            # ⇒ ⇒ ⇒ 这件事**不再隐形** ⇒ ⇒ ⇒ 而 `state` 仍按 404 守卫的口径判。
            scoped_filters = [g for g in guards if g in SCOPE_FILTERS]
            guards = [g for g in guards if g not in SCOPE_FILTERS]
            indirect = [g for g in indirect if g not in SCOPE_FILTERS]
            cross = [g for g in cross if g not in SCOPE_FILTERS]
            dependency_guards = [g for g in dependency_guards if g not in SCOPE_FILTERS]
            out.append(
                {
                    "module": path.stem,
                    "file": _rel(path),
                    "method": method,
                    "path": full_path,
                    "func": node.name,
                    "line": node.lineno,
                    "path_params": path_params,
                    "params": params,
                    "guards": guards,
                    "scoped_filters": scoped_filters,
                    "indirect_guards": indirect,
                    "cross_module_guards": cross,
                    "dependency_guards": dependency_guards,
                    "conditional_guards": conditional,
                    "required_roles": required_roles(node, funcs),
                    "state": classify(guards),
                    "local_calls": local_names,
                }
            )
    return out


def _counts(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """按模块统计：端点数 + 三态分布。"""
    out: dict[str, dict[str, int]] = {}
    for row in rows:
        mod = out.setdefault(
            row["module"],
            {"total": 0, "authz": 0, "role_only": 0, "type_only": 0, "none": 0},
        )
        mod["total"] += 1
        mod[row["state"]] += 1
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="守卫覆盖审计的端点枚举")
    parser.add_argument("--module", help="只看这一个模块")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--counts", action="store_true", help="只输出每模块的端点数与三态分布")
    args = parser.parse_args(argv)

    rows = enumerate_endpoints()
    if args.module:
        rows = [r for r in rows if r["module"] == args.module]

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    if args.counts:
        counts = _counts(rows)
        for mod in sorted(counts):
            c = counts[mod]
            print(
                f"{mod:28s} total={c['total']:3d}  authz={c['authz']:3d}  "
                f"role_only={c['role_only']:3d}  type_only={c['type_only']:3d}  "
                f"none={c['none']:3d}"
            )
        print(f"\n合计 {len(rows)} 个端点")
        return 0

    for row in rows:
        ids = ",".join(row["path_params"]) or "-"
        local = ",".join(row["local_calls"]) or "-"
        print(
            f"{row['module']:22s} {row['method']:6s} {row['path']:52s} "
            f"id={ids:16s} [{row['state']:9s}] guards={','.join(row['guards']) or '-':40s} "
            f"local={local}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
