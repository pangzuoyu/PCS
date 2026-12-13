"""守卫覆盖审计的端点枚举脚本（P10-F · F3）的守卫。

## 为什么要有这个测试

枚举脚本的输出**就是 F3-T2/T3 的初判表** ⇒ ⇒ 它错一个字段，
后面 56 个端点的审计就建在错的地基上 ⇒ ⇒ 必须钉住。

⚠️ **已抓到的真 bug**（写这个测试时发现）：`router = APIRouter(prefix=...)`
写成 **`AnnAssign`**（带类型标注）时 ⇒ ⇒ 前缀被漏掉 ⇒ ⇒ 路径少一段
⇒ ⇒ 端点表里的路径**对不上真实路径** ⇒ ⇒ 审计时按表找端点会**找错**。

⇒ ⇒ 所以这里的第一条断言就是「路径带前缀」。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scripts.audit_list_endpoints import classify, enumerate_endpoints

#: 合成模块：四种守卫态各一个 + 一个带前缀的 router（**AnnAssign** 形式）。
SYNTHETIC = '''
from __future__ import annotations

from fastapi import APIRouter

router: APIRouter = APIRouter(prefix="/demo")


@router.get("/things/{thing_id}")
async def get_thing(thing_id: str):
    return {"id": thing_id}


@router.post("/things")
async def create_thing(user=Depends(current_actor)):
    require_roles(user, "DESIGNER")
    return {}


@router.get("/things/{thing_id}/ro")
async def get_thing_ro(thing_id: str):
    check_project_access_or_404(thing_id)
    return {}


@router.get("/open")
async def open_thing():
    return {}
'''


@pytest.fixture()
def api_dir(tmp_path: Path) -> Path:
    (tmp_path / "demo.py").write_text(SYNTHETIC, encoding="utf-8")
    return tmp_path


@pytest.fixture()
def services_dir(tmp_path: Path) -> Path:
    """⚠️ **服务层目录**（批 S2g 新增）⇒ ⇒ 跨模块解析的第二个来源。"""
    d = tmp_path / "services"
    d.mkdir()
    return d


def test_paths_carry_the_router_prefix(api_dir: Path) -> None:
    """⚠️ **前缀必须带上** —— 少了它，端点表里的路径对不上真实路径。"""
    rows = enumerate_endpoints(api_dir)
    paths = {r["path"] for r in rows}
    assert "/demo/things/{thing_id}" in paths, f"前缀丢了：{sorted(paths)}"


def test_guard_state_has_four_states(api_dir: Path) -> None:
    """⚠️ **四态**（授权闸 / 角色闸·只认证 / 工作区**类型**闸 / 无任何调用）。"""
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["get_thing_ro"]["state"] == "authz", "项目授权闸必须认出来"
    assert by_func["create_thing"]["state"] == "role_only", "角色闸**不是**项目授权闸"
    assert by_func["get_thing"]["state"] == "none", "无任何守卫调用 ⇒ 必须是 none"
    assert by_func["open_thing"]["state"] == "none"


def test_role_gate_is_not_project_authorization() -> None:
    """⚠️ **角色闸 ≠ 项目授权闸**（ce review #5 的形状）⇒ ⇒ 分开判。"""
    assert classify(["require_roles"]) == "role_only"
    assert classify(["current_actor"]) == "role_only"
    assert classify(["check_project_access_or_404"]) == "authz"
    assert classify(["require_roles", "check_project_access"]) == "authz"
    assert classify([]) == "none"


def test_current_user_counts_as_authentication() -> None:
    """⚠️ **`current_user` 也是「只认证」**（F3-T3b 实测踩到的假阴性）。

    `app/api/v1/auth.py::current_user` ⇒ ⇒ 无 Bearer 头 ⇒ **401**
    ⇒ ⇒ 它与 `current_actor` 同属「只认证」这一档。

    ⚠️ **为什么这条重要**：`meta.py` 的 6 个端点**全部**用 `Depends(current_user)`
    ⇒ ⇒ 不认它 ⇒ ⇒ 端点表把它们判成 `none`（看着像「无任何守卫」）
    ⇒ ⇒ ⇒ 审计者会以为 `GET /meta/enums` 是匿名可读的 ⇒ ⇒ **结论整个是错的**。
    """
    assert classify(["current_user"]) == "role_only"


def test_workspace_type_gate_is_not_project_authorization() -> None:
    """⚠️ **工作区「类型」闸 ≠ 项目授权闸**（F3-T3b 实测踩到的假阳性）。

    `app/api/v1/_guard.py::require_formal_project_workspace` 只判
    「这个项目所在的工作区是不是 FORMAL」⇒ ⇒ **它一次也没查 `user_projects`**
    ⇒ ⇒ 而且它是 **fail-open** 的（项目没挂工作区 ⇒ ⇒ 直接放行）
    ⇒ ⇒ ⇒ 把它算成「项目授权闸」⇒ ⇒ 端点表说「已覆盖」⇒ ⇒ **结论是错的**。

    ⇒ ⇒ 它自己单独一档（`type_only`）⇒ ⇒ 既不是「授权闸」也不是「无任何守卫」。
    """
    assert classify(["require_formal_project_workspace"]) == "type_only"
    assert classify(["require_formal_workspace"]) == "type_only"


def test_meta_endpoints_are_not_reported_as_unauthenticated() -> None:
    """⚠️ **真模块回归**：`meta.py` 的端点**有认证** ⇒ ⇒ 不许判成 `none`。

    ⇒ ⇒ 这是 F3-T3b 的**真实教训**：脚本不认 `current_user`
    ⇒ ⇒ ⇒ 6 个端点被误判 ⇒ ⇒ ⇒ 用真模块钉住它。
    """
    rows = [r for r in enumerate_endpoints() if r["module"] == "meta"]
    assert rows, "meta 模块没被枚举到"
    for row in rows:
        assert row["state"] != "none", (
            f"{row['path']} 被判成「无任何守卫」⇒ ⇒ 它其实有 `current_user` 认证"
        )


def test_dependency_style_guards_are_seen(api_dir: Path) -> None:
    """⚠️ 守卫写成 **`Depends(...)`**（签名里）也要认出来。

    ⇒ ⇒ `current_actor` 多数端点是用 `Depends(current_actor)` 注入的
    ⇒ ⇒ 只扫函数体 ⇒ ⇒ 会把它判成「无任何调用」⇒ ⇒ **假阳性**。
    """
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert "current_actor" in by_func["create_thing"]["guards"]


def test_real_modules_have_the_endpoint_counts_the_plan_snapshotted() -> None:
    """⚠️ **逐模块计数**（计划的快照 vs 现在的源码）⇒ ⇒ 对不上要**说清**。

    ⚠️ 这不是「数字必须永远相等」的断言 ⇒ ⇒ 端点数会随功能增删变
    ⇒ ⇒ 断的是「**枚举能跑、且这些模块确实存在**」+ 端点数**落在合理区间**。
    """
    rows = enumerate_endpoints()
    by_module: dict[str, int] = {}
    for row in rows:
        by_module[row["module"]] = by_module.get(row["module"], 0) + 1
    for module, lo, hi in (
        ("config", 8, 16),
        ("report_builder", 6, 14),
        ("report", 6, 14),
        ("records", 4, 10),
        ("psychro", 10, 18),
        ("workspaces", 3, 8),
        ("user_projects", 3, 8),
        ("admin_users", 2, 6),
        ("audit", 2, 6),
        ("meta", 4, 10),
    ):
        assert module in by_module, f"模块 {module} 没被枚举到"
        assert lo <= by_module[module] <= hi, (
            f"{module} 的端点数 {by_module[module]} 不在 [{lo},{hi}] ⇒ ⇒ "
            "要么源码变了，要么枚举漏了 ⇒ ⇒ 开工前要重核"
        )


def test_local_wrapper_calls_are_reported(api_dir: Path) -> None:
    """⚠️ **本地封装**（守卫可能藏在里面）也要报出来。

    ⇒ ⇒ `report.py` 的 `GET /report/{id}/download` 调的是本地
    ⇒ ⇒ `_guard_project(...)` ⇒ ⇒ 只看「已知守卫名」会把它判成
    ⇒ ⇒ 「无任何调用」⇒ ⇒ **假阳性**。
    """
    src = SYNTHETIC + '''

def _guard_project(project_id: str) -> None:
    return None


@router.get("/guarded")
async def guarded(thing_id: str):
    _guard_project(thing_id)
    return {}
'''
    (api_dir / "demo2.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert "_guard_project" in by_func["guarded"]["local_calls"], (
        "本地封装没被报出来 ⇒ ⇒ 审计者会以为这个端点完全没有守卫"
    )


def test_type_alias_dependencies_are_unwrapped(api_dir: Path) -> None:
    """⚠️ **依赖注入的别名**（`ActorDep = Annotated[..., Depends(current_actor)]`）
    ⇒ ⇒ 端点签名里只有 `actor: ActorDep` ⇒ ⇒ 字面量 `current_actor` 一个都看不到
    ⇒ ⇒ 不解包 ⇒ ⇒ 把它判成「无任何调用」⇒ ⇒ **假阴性**（端点其实有认证）。
    """
    src = '''
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

router = APIRouter(prefix="/alias")


class _Actor:
    pass


ActorDep = Annotated[_Actor, Depends(current_actor)]


@router.get("/x")
async def get_x(actor: ActorDep):
    return {}
'''
    (api_dir / "demo3.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert "current_actor" in by_func["get_x"]["guards"], (
        "别名里的 `current_actor` 没解出来 ⇒ ⇒ 有认证的端点被判成「无任何调用」"
    )


def test_every_row_has_a_state_and_a_method() -> None:
    """每个端点都必须有**方法**与**四态**⇒ ⇒ 表里不许有空格。"""
    for row in enumerate_endpoints():
        assert row["method"] in {"GET", "POST", "PUT", "PATCH", "DELETE"}
        assert row["state"] in {"authz", "role_only", "type_only", "none"}


def test_service_layer_guards_count_as_project_authorization() -> None:
    """⚠️⚠️ **service 层**那两份守卫**也是**项目/工作区授权闸（TODO-192 #6）。

    ⇒ ⇒ `require_project_access_or_404`（service 层）与
    ⇒ ⇒ `require_workspace_access_or_404`（service 层）⇒ ⇒ **判「这个 id 是不是你的」**
    ⇒ ⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 端点表把「只调了 service 层守卫」的端点
    ⇒ ⇒ ⇒ 判成「无守卫」⇒ ⇒ ⇒ **假阴性**（审计结论说「未审即没问题」）。

    ⇒ ⇒ 真实后果：`workspaces` 模块的 authz 端点数由 **1** 变 **2**
    ⇒ ⇒ ⇒ 这正是批 4 修掉的那个 critical（匿名可读）所在的端点。
    """
    assert classify(["require_project_access_or_404"]) == "authz"
    assert classify(["require_workspace_access_or_404"]) == "authz"


def test_workspaces_module_is_reported_as_authorized() -> None:
    """⚠️ **真模块回归**：`workspaces.py` 的读端点**有**工作区授权守卫。

    ⇒ ⇒ 此前脚本不认 service 层的守卫名 ⇒ ⇒ ⇒ 把它判成「无授权闸」
    ⇒ ⇒ ⇒ **审计结论是错的**（bug-2192 的那个洞就住在这里）。
    """
    # ⚠️ **不带 `api_dir`** ⇒ ⇒ 扫**真实**的 `app/api/v1`（合成夹具里没有 workspaces 模块）
    rows = [r for r in enumerate_endpoints() if r["module"] == "workspaces"]
    authz = [r for r in rows if r["state"] == "authz"]
    assert authz, (
        f"workspaces 模块没有一个端点被判成 authz ⇒ ⇒ service 层守卫没被认出来："
        f"{[(r['func'], r['guards'], r['state']) for r in rows]}"
    )


def test_type_guards_are_collected_from_the_endpoint_body() -> None:
    """⚠️ **类型闸要能被收到**（TODO-192 #6）⇒ ⇒ 否则「四态」里有一态是空的。

    ⇒ ⇒ 此前 `_guard_calls` 的 `interesting` **不含** `TYPE_GUARDS`
    ⇒ ⇒ ⇒ 函数体里的类型闸**一个都收不到** ⇒ ⇒ ⇒ `type_only` 那一档
    ⇒ ⇒ ⇒ **不可达** ⇒ ⇒ ⇒ 「三态 → 四态」那次修复**没做完**。
    """
    rows = enumerate_endpoints()
    with_type = [
        r for r in rows
        if any("require_formal_workspace" in g for g in r["guards"])
    ]
    assert with_type, (
        "端点表里一个类型闸都收不到 ⇒ ⇒ `interesting` 漏了 TYPE_GUARDS"
    )


# ---------------------------------------------------------------------------
# ⚠️ **2026-12-09 · 批 S1（TODO-128）** —— 审计工具的**两条盲区**
# ---------------------------------------------------------------------------


def test_record_guard_counts_as_project_authorization() -> None:
    """⚠️⚠️ **按记录判归属的守卫也是项目授权闸**（批 S1 · TODO-128）。

    ⇒ ⇒ `check_record_access_or_404` 内部**直接委托**
    ⇒ ⇒ ⇒ `check_project_access_or_404` ⇒ ⇒ ⇒ 它**是**项目授权闸的等价物。

    ⇒ ⇒ 此前 `AUTHZ_GUARDS` **不含**它 ⇒ ⇒ ⇒ 端点表把「按记录判归属」的
    ⇒ ⇒ ⇒ 端点判成「**无项目守卫**」⇒ ⇒ ⇒ **假阴性** ⇒ ⇒ ⇒ 审计结论说
    ⇒ ⇒ ⇒ 「未审即没问题」⇒ ⇒ ⇒ 而这些端点**恰恰是有守卫的**。
    """
    assert classify(["check_record_access_or_404"]) == "authz"


def test_indirect_guard_through_a_local_helper_is_found(api_dir: Path) -> None:
    """⚠️⚠️ **守卫藏在本地 helper 里**也算「这个端点有守卫」（批 S1）。

    ⇒ ⇒ 此前 `_local_calls()` 只**记录**本地 helper 的名字 ⇒ ⇒ **从不解析它的体**
    ⇒ ⇒ ⇒ 「守卫藏在 helper 里」的端点被判成「**无守卫**」⇒ ⇒ ⇒ **假阴性**。

    ⇒ ⇒ 真实形状：`records_actions.py` 的 13 个写端点都调本地 `load_record`
    ⇒ ⇒ ⇒ 而守卫在 `load_record` **里面**。
    """
    src = SYNTHETIC + '''

async def _load_record(record_id: str):
    check_record_access_or_404(record_id)
    return {}


@router.get("/indirect")
async def indirect(record_id: str):
    await _load_record(record_id)
    return {}
'''
    (api_dir / "demo4.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    row = by_func["indirect"]
    assert row["state"] == "authz", (
        f"守卫藏在本地 helper 里却判成 {row['state']} ⇒ ⇒ 假阴性"
    )
    assert "check_record_access_or_404" in row["indirect_guards"], (
        "间接守卫没被记进 `indirect_guards` ⇒ ⇒ 审计者看不出它是「间接」的"
    )


def test_indirect_guard_is_resolved_transitively(api_dir: Path) -> None:
    """⚠️⚠️ **间接守卫要能递归解析**（批 S1）—— A 调 B 调守卫。

    ⇒ ⇒ 只解析**一层** ⇒ ⇒ 「helper 套 helper」的端点仍然看不见守卫
    ⇒ ⇒ ⇒ 剩下的还是假阴性。
    """
    src = SYNTHETIC + '''

async def _inner(record_id: str):
    check_project_access_or_404(record_id)


async def _outer(record_id: str):
    await _inner(record_id)


@router.get("/deep")
async def deep(record_id: str):
    await _outer(record_id)
    return {}
'''
    (api_dir / "demo5.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["deep"]["state"] == "authz", "递归一层的间接守卫没认出来"
    assert "check_project_access_or_404" in by_func["deep"]["indirect_guards"]


def test_records_actions_module_is_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`records_actions` 的 13 个写端点**有**项目守卫。

    ⇒ ⇒ 它们的守卫在**本地 helper `load_record`** 里 ⇒ ⇒ ⇒ 修之前
    ⇒ ⇒ ⇒ 13 条全被判成 `role_only` ⇒ ⇒ ⇒ 「有守卫却查不到」。
    """
    rows = [r for r in enumerate_endpoints() if r["module"] == "records_actions"]
    assert rows, "records_actions 模块没被枚举到"
    not_authz = [
        (r["func"], r["guards"], r["state"]) for r in rows if r["state"] != "authz"
    ]
    assert not not_authz, f"records_actions 里有端点没被认成 authz：{not_authz}"


def test_supplier_module_is_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`supplier` 的 6 个端点走本地 `_load_equipment`。

    ⇒ ⇒ 守卫在 `_load_equipment` 里（它按**设备的 project**判归属）
    ⇒ ⇒ ⇒ 修之前 6 条全被判成 `role_only`。
    """
    rows = [r for r in enumerate_endpoints() if r["module"] == "supplier"]
    assert rows, "supplier 模块没被枚举到"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"supplier 里有端点没被认成 authz：{not_authz}"


def test_indirect_guards_do_not_invent_guards(api_dir: Path) -> None:
    """⚠️ **间接解析不许凭空造守卫**（批 S1）—— 「没守卫」就还是没守卫。

    ⇒ ⇒ 解析本地 helper 时若把**任意**调用都当成守卫 ⇒ ⇒ ⇒ 「无守卫」端点
    ⇒ ⇒ ⇒ 全被翻成 `authz` ⇒ ⇒ ⇒ **假阳性** ⇒ ⇒ ⇒ 审计结论反过来也错。
    """
    src = SYNTHETIC + '''

async def _helper(x: str):
    return await db.execute(x)


@router.get("/plain")
async def plain(x: str):
    await _helper(x)
    return {}
'''
    (api_dir / "demo6.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["plain"]["state"] == "none", "本地 helper 不含守卫 ⇒ ⇒ 不许翻成 authz"
    assert by_func["plain"]["indirect_guards"] == []


# ---------------------------------------------------------------------------
# 批 S1 · TODO-128：`required_roles` / `conditional_guards` 两个新字段
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 清理计划 §1.4 · `110` —— **依赖型守卫**（守卫写在 `Depends(...)` 里）
# ---------------------------------------------------------------------------


def test_dependency_guards_are_discovered(api_dir: Path) -> None:
    """⚠️ **守卫写在依赖里 ⇒ ⇒ ⇒ 也算这个端点的守卫**（清理计划 §1.4）。

    ⇒ ⇒ FastAPI 的顺序是「**先解依赖、后校验请求体**」⇒ ⇒ ⇒ 守卫写在端点体里
    ⇒ ⇒ ⇒ **载荷校验抢先** ⇒ ⇒ ⇒ 「无权」与「载荷错」因此**可区分**
    ⇒ ⇒ ⇒ 端点把守卫挪进依赖（真实形状：`streams.py::_guard_state_point_dep`）。

    ⇒ ⇒ ⇒ 若审计工具只扫端点体 ⇒ ⇒ ⇒ 依赖里的守卫**看不见**
    ⇒ ⇒ ⇒ 端点被误判 `role_only` ⇒ ⇒ ⇒ 「有守卫却从没被测过」
    ⇒ ⇒ ⇒ ⇒ 且前向棘轮会**误报**「这个端点漏守卫」。
    """
    src = '''
from typing import Annotated

from fastapi import APIRouter, Depends

router = APIRouter(prefix="/dep")


async def _guard_thing(thing_id: str):
    check_project_access_or_404(thing_id)
    require_roles(thing_id, "DESIGNER")
    return thing_id


@router.post("/things/{thing_id}/points")
async def create_point(
    thing_id: str,
    _guarded: Annotated[str, Depends(_guard_thing)],
):
    return {}
'''
    (api_dir / "demo_dep.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    row = by_func["create_point"]
    assert row["state"] == "authz", (
        "依赖里的项目守卫没被认出来 ⇒ ⇒ ⇒ 端点掉出守卫台账 ⇒ ⇒ ⇒ 从没被测过"
    )
    assert "check_project_access_or_404" in row["dependency_guards"], (
        f"依赖守卫没被单独报出来：{row['dependency_guards']}"
    )
    assert row["required_roles"] == ["DESIGNER"], (
        f"依赖里的角色闸没被抽出来：{row['required_roles']}"
    )


def test_required_roles_are_extracted(api_dir: Path) -> None:
    """⚠️ **角色闸要能被读出来**（批 S1）。

    ⇒ ⇒ 守卫矩阵要发请求 ⇒ ⇒ ⇒ 必须知道「这个端点的角色闸放行哪些角色」
    ⇒ ⇒ ⇒ 否则用 `DESIGNER` 打一个只放行 `APPROVER` 的端点
    ⇒ ⇒ ⇒ **403** ⇒ ⇒ ⇒ **盖住了**项目守卫的 404 ⇒ ⇒ ⇒ 越权断言变 no-op。
    """
    src = SYNTHETIC + '''

@router.post("/roles")
async def roles(user=Depends(current_actor)):
    require_roles(user, "APPROVER", "REVIEWER")
    require_roles(user, "APPROVER")
    return {}
'''
    (api_dir / "demo7.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["roles"]["required_roles"] == ["APPROVER", "REVIEWER"], (
        "角色闸没被抽出来 ⇒ ⇒ ⇒ 守卫矩阵会挑错角色 ⇒ ⇒ ⇒ 403 盖住 404"
    )


def test_required_roles_are_empty_without_a_role_gate(api_dir: Path) -> None:
    """⚠️ **没有角色闸 ⇒ ⇒ `required_roles` 是空列表**（不是 `None`、不是猜的）。"""
    rows = enumerate_endpoints(api_dir)
    by_func = {r["func"]: r for r in rows}
    assert by_func["get_thing"]["required_roles"] == []
    assert by_func["get_thing_ro"]["required_roles"] == []


def test_required_roles_cannot_resolve_indirect_role_expressions() -> None:
    """⚠️ **间接角色表达式抽不出来 ⇒ ⇒ 老实承认抽不出来**（别瞎猜）。

    ⇒ ⇒ 真实形状：`records_actions.py` 里
    ⇒ ⇒ ⇒ `require_roles(actor, *_roles_for(StateTransition.X))`
    ⇒ ⇒ ⇒ 角色是**算出来的** ⇒ ⇒ ⇒ AST 抽不出 ⇒ ⇒ ⇒ 返回 `[]`
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **守卫矩阵因此改用运行时探测**（发几个角色试试）
    ⇒ ⇒ ⇒ ⇒⇒ ⇒ 而不是**假装**抽出来了。
    """
    import ast

    from scripts.audit_list_endpoints import required_roles

    src = '''
def _roles_for(transition):
    return ("APPROVER", "SYSTEM_ADMIN")


async def endpoint(actor):
    require_roles(actor, *_roles_for(StateTransition.X))
'''
    tree = ast.parse(src)
    func = tree.body[-1]
    assert required_roles(func) == [], (
        "间接角色表达式被『猜』成了具体角色 ⇒ ⇒ ⇒ 会挑错角色 ⇒ ⇒ ⇒ 403 盖住 404"
    )


def test_conditional_guards_are_reported_separately(api_dir: Path) -> None:
    """⚠️ **条件守卫要与无条件守卫分开报**（批 S1）。

    ⇒ ⇒ 「守卫在 `if` 分支里」⇒ ⇒ ⇒ 它**不是**「端点一进来就一定触发」
    ⇒ ⇒ ⇒ 审计者要能看见这个区别（否则会以为「守卫必跑」）
    ⇒ ⇒ ⇒ 但**它仍然是守卫** ⇒ ⇒ ⇒ `state` 仍应是 `authz`。
    """
    src = SYNTHETIC + '''

@router.get("/cond")
async def cond(project_id: str):
    if project_id:
        await check_project_access_or_404(project_id)
    return {}
'''
    (api_dir / "demo8.py").write_text(src, encoding="utf-8")
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    row = by_func["cond"]
    assert row["state"] == "authz", "条件守卫也是项目守卫 ⇒ ⇒ state 应是 authz"
    assert "check_project_access_or_404" in row["conditional_guards"], (
        "条件守卫没被记进 `conditional_guards` ⇒ ⇒ ⇒ 审计者看不出它是条件跑的"
    )


def test_unconditional_guards_are_not_reported_as_conditional(api_dir: Path) -> None:
    """⚠️ **无条件守卫不许混进 `conditional_guards`**（否则两个字段都不可信）。"""
    rows = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    row = rows["get_thing_ro"]
    assert row["conditional_guards"] == []
    assert "check_project_access_or_404" in row["guards"]


# ---------------------------------------------------------------------------
# 批 S2（第二部分）· TODO-273：跨模块的间接守卫
# ---------------------------------------------------------------------------


def test_guard_reached_through_a_cross_module_import_is_found(api_dir: Path) -> None:
    """⚠️⚠️ **跨模块 import 的 helper 里的守卫也算**（批 S2 · TODO-273）。

    ⇒ ⇒ 真实形状：`record_edits.py` 用
    ⇒ ⇒ ⇒ `from app.api.v1.records_actions import load_record`
    ⇒ ⇒ ⇒ 而守卫在 `load_record` **里面** ⇒ ⇒ ⇒ 修之前它被判成
    ⇒ ⇒ ⇒ `role_only` ⇒ ⇒ ⇒ ⇒ **它就掉出了守卫台账**
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」。
    """
    (api_dir / "helper_mod.py").write_text(
        '''
async def _load_record(record_id: str):
    check_record_access_or_404(record_id)
    return {}
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.api.v1.helper_mod import _load_record


@router.get("/cross")
async def cross(record_id: str):
    await _load_record(record_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    row = by_func["cross"]
    assert row["state"] == "authz", (
        f"跨模块 helper 里的守卫没认出来（state={row['state']}）⇒ ⇒ 假阴性"
    )
    assert "check_record_access_or_404" in row["cross_module_guards"], (
        "跨模块守卫没被记进 `cross_module_guards` ⇒ ⇒ 审计者看不出它来自别的模块"
    )


def test_cross_module_import_does_not_invent_guards(api_dir: Path) -> None:
    """⚠️ **跨模块解析不许凭空造守卫**（与本地解析同一口径）。

    ⇒ ⇒ helper 里没有守卫 ⇒ ⇒ ⇒ 端点仍是「无守卫」⇒ ⇒ ⇒
    ⇒ ⇒ 否则「无守卫」端点全被翻成 `authz` ⇒ ⇒ ⇒ **假阳性**。
    """
    (api_dir / "helper_mod.py").write_text(
        '''
async def _plain(x: str):
    return await db.execute(x)
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.api.v1.helper_mod import _plain


@router.get("/cross-plain")
async def cross_plain(x: str):
    await _plain(x)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["cross_plain"]["state"] == "none", (
        "跨模块 helper 不含守卫 ⇒ ⇒ 不许翻成 authz"
    )


def test_imports_outside_the_two_known_packages_are_not_resolved(api_dir: Path) -> None:
    """⚠️ **只认 `app.api.v1.*` 与 `app.services.*`**（别处 import 来的同名函数不算）。

    ⇒ ⇒ ⇒ `app.services.*` 在批 S2g **已被纳入**（TODO-273 的正题）
    ⇒ ⇒ ⇒ 但**别处**（`app.models.*` · `app.core.*` …）仍不解析
    ⇒ ⇒ ⇒ 否则会拿**别的包的同名函数**去配对 ⇒ ⇒ ⇒ 认错人。

    ⚠️ **口径变了但结论没变** ⇒ ⇒ ⇒ 判据从「包前缀白名单」改成
    ⇒ ⇒ ⇒ 「**按模块自己的路径**解析」⇒ ⇒ ⇒ 每个 import 都回到它自己的模块
    ⇒ ⇒ ⇒ **认错人不再可能** ⇒ ⇒ ⇒ 服务层才被安全纳入。
    """
    (api_dir / "caller_mod.py").write_text(
        '''
from app.models.something import _load_record


@router.get("/outside")
async def outside(record_id: str):
    await _load_record(record_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir)}
    assert by_func["outside"]["state"] == "none", (
        "白名单外的 import 被拿去配对了 ⇒ ⇒ 会认错人"
    )


# ---------------------------------------------------------------------------
# ⚠️ **2026-12-09 · 批 S2g（TODO-273）** —— 审计工具的**三条新盲区**
# ---------------------------------------------------------------------------


def test_service_layer_predicate_counts_as_project_authorization() -> None:
    """⚠️⚠️ **服务层的项目归属谓词**也是项目授权闸（批 S2g · TODO-273）。

    ⇒ ⇒ `has_project_access`（`app/services/user_project_service.py`）
    ⇒ ⇒ ⇒ 物流面（bug-2142 的修复）· `lineage` · `equip_list` ·
    ⇒ ⇒ ⇒ `stream_batch_service` **都用它判项目归属**
    ⇒ ⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 连**同模块**的调用都认不出
    ⇒ ⇒ ⇒ ⇒ 端点被误判 `role_only` ⇒ ⇒ ⇒ ⇒ **掉出守卫台账**
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」。

    ⚠️ 它是**谓词**（回 bool）不是抛错器 ⇒ ⇒ 抛 404 是**调用方**的活
    ⇒ ⇒ ⇒ 但「这个端点判了项目归属」这件事**成立** ⇒ ⇒ ⇒ 归 `authz`。
    """
    assert classify(["has_project_access"]) == "authz"


def test_guard_in_a_service_layer_module_is_found(
    api_dir: Path, services_dir: Path
) -> None:
    """⚠️⚠️ **服务层模块**里的守卫也算（批 S2g · TODO-273 的正题）。

    ⇒ ⇒ 批 S2b 修的是 **api 层**跨模块 ⇒ ⇒ ⇒ **service 层**盲区仍在
    ⇒ ⇒ ⇒ 工具把**有守卫**的端点判成 `role_only` / `none`
    ⇒ ⇒ ⇒ ⇒ 它们**不在任何台账里** ⇒ ⇒ ⇒ 「有守卫却从没被测过」。

    ⇒ ⇒ 真实形状：`stream_batch.py` 用
    ⇒ ⇒ ⇒ `from app.services.stream_batch_service import …`
    ⇒ ⇒ ⇒ 而服务层里调的是 `has_project_access`。
    """
    (services_dir / "demo_svc.py").write_text(
        '''
async def check_access(project_id: str):
    has_project_access(project_id)
    return {}
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.services.demo_svc import check_access


@router.get("/svc")
async def svc(project_id: str):
    await check_access(project_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir, services_dir)}
    row = by_func["svc"]
    assert row["state"] == "authz", (
        f"服务层模块里的守卫没认出来（state={row['state']}）⇒ ⇒ 假阴性"
    )
    assert "has_project_access" in row["cross_module_guards"], (
        "服务层的守卫没被记进 `cross_module_guards` ⇒ ⇒ 审计者看不出它来自服务层"
    )


def test_guard_in_a_class_method_is_found(api_dir: Path, services_dir: Path) -> None:
    """⚠️⚠️ **类的方法**里的守卫也算（批 S2g · TODO-273）。

    ⇒ ⇒ 守卫常常在**类的方法**里 ⇒ ⇒ ⇒ `report_builder.py` 调
    ⇒ ⇒ ⇒ `DefinitionService(db).publish(...)` ⇒ ⇒ ⇒ 而 `publish` 里的
    ⇒ ⇒ ⇒ `require_project_access_or_404` ⇒ ⇒ ⇒ **模块级函数表里根本没有它**
    ⇒ ⇒ ⇒ 看不见 ⇒ ⇒ ⇒ 假阴性 ⇒ ⇒ ⇒ 「有守卫却从没被测过」。
    """
    (services_dir / "demo_cls.py").write_text(
        '''
class DefinitionService:
    async def publish(self, def_id: str):
        require_project_access_or_404(def_id)
        return {}
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.services.demo_cls import DefinitionService


@router.post("/publish")
async def publish(db, def_id: str):
    svc = DefinitionService(db)
    await svc.publish(def_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir, services_dir)}
    row = by_func["publish"]
    assert row["state"] == "authz", (
        f"类方法里的守卫没认出来（state={row['state']}）⇒ ⇒ 假阴性"
    )
    assert "require_project_access_or_404" in row["cross_module_guards"], (
        "类方法里的守卫没被记进 `cross_module_guards`"
    )


def test_class_method_resolution_does_not_invent_guards(
    api_dir: Path, services_dir: Path
) -> None:
    """⚠️ **类方法解析不许凭空造守卫**（与本地/跨模块解析同一口径）。

    ⇒ ⇒ 类里若**没有**守卫 ⇒ ⇒ ⇒ 端点仍是「无守卫」⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 否则「无守卫」端点全被翻成 `authz` ⇒ ⇒ ⇒ **假阳性**。
    """
    (services_dir / "demo_cls.py").write_text(
        '''
class PlainService:
    async def run(self, x: str):
        return await db.execute(x)
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.services.demo_cls import PlainService


@router.post("/plain")
async def plain(db, x: str):
    svc = PlainService(db)
    await svc.run(x)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir, services_dir)}
    assert by_func["plain"]["state"] == "none", (
        "类方法里不含守卫 ⇒ ⇒ 不许翻成 authz"
    )


def test_stream_batch_module_is_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`stream_batch` 的端点**有**项目守卫。

    ⇒ ⇒ 它的守卫在**服务层**（`has_project_access`）⇒ ⇒ ⇒ 修之前
    ⇒ ⇒ ⇒ 被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**
    ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（批 S2g 修的**真覆盖洞**）。
    """
    rows = [r for r in enumerate_endpoints() if r["module"] == "stream_batch"]
    assert rows, "stream_batch 模块没被枚举到"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"stream_batch 里有端点没被认成 authz：{not_authz}"


def test_report_builder_review_endpoints_are_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`report_builder` 的**审核两件套**有项目守卫。

    ⇒ ⇒ 守卫在**服务层的类方法**里（`DefinitionService.publish` / `.reject`）
    ⇒ ⇒ ⇒ 修之前被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**。
    """
    rows = [
        r
        for r in enumerate_endpoints()
        if r["module"] == "report_builder"
        and r["method"] == "POST"
        and r["path"].endswith(("/publish", "/reject"))
    ]
    assert len(rows) == 2, f"report_builder 的审核两件套没枚举全：{[(r['path']) for r in rows]}"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"report_builder 的审核两件套没被认成 authz：{not_authz}"


def test_record_edits_module_is_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`record_edits` 的端点**有**项目守卫。

    ⇒ ⇒ 它 `from app.api.v1.records_actions import load_record`
    ⇒ ⇒ ⇒ 修之前被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（批 S2 发现的**真覆盖洞**）。
    """
    rows = [r for r in enumerate_endpoints() if r["module"] == "record_edits"]
    assert rows, "record_edits 模块没被枚举到"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"record_edits 里有端点没被认成 authz：{not_authz}"


# ---------------------------------------------------------------------------
# ⚠️ **2026-12-09 · 批 S2h（TODO-129 后半）** —— 又一条**服务层**盲区
# ---------------------------------------------------------------------------


def test_user_project_service_predicate_counts_as_project_authorization() -> None:
    """⚠️⚠️ `UserProjectService.check_user_project_access` 也是项目授权闸。

    ⇒ ⇒ 它是**服务层的 classmethod**（`app/services/user_project_service.py`）
    ⇒ ⇒ ⇒ `equip_list` 的 GET / DELETE **两个端点**都调它
    ⇒ ⇒ ⇒ 此前**没登记** ⇒ ⇒ ⇒ 它们被误判 `role_only`
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **从来没进过任何守卫台账** ⇒ ⇒ ⇒ 「有守卫却从没被测过」。

    ⚠️ **它与 `has_project_access` 的语义差别**（必须写进注释，否则后人
    「顺手统一」会改坏）：`check_user_project_access` **没有** SYSTEM_ADMIN
    bypass（docstring 明写「本函数仅做 UserProject 行检查」）
    ⇒ ⇒ ⇒ 归 `authz` 之后，兜底角色**可以**用 `SYSTEM_ADMIN` 过角色闸
    ⇒ ⇒ ⇒ 而断言**仍然有牙**。
    """
    assert classify(["check_user_project_access"]) == "authz"


def test_equip_list_endpoints_are_reported_as_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`equip_list` 的 GET / DELETE **有**项目守卫。

    ⇒ ⇒ 它们的守卫是 `UserProjectService.check_user_project_access`
    ⇒ ⇒ ⇒ 修之前被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（批 S2h 修的**真覆盖洞**）。
    """
    rows = [
        r
        for r in enumerate_endpoints()
        if r["module"] == "equip_list"
        and r["path"] == "/equipment-list/{equipment_id}"
    ]
    assert len(rows) == 2, f"equip_list 的那两条没枚举全：{[r['path'] for r in rows]}"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"equip_list 的那两条没被认成 authz：{not_authz}"


# ---------------------------------------------------------------------------
# ⚠️ **2026-12-10 · 批 S2m（TODO-128 收尾）** —— 审计工具的**两条新盲区**
# ---------------------------------------------------------------------------
#
# ⚠️ 这两条盲区**不是**「多写一个端点忘了加守卫」那种 ⇒ ⇒ ⇒ 而是
# ⇒ ⇒ ⇒ 「**端点有守卫 · 但工具看不见**」⇒ ⇒ ⇒ **有守卫却从没被测过**
# ⇒ ⇒ ⇒ ⇒ ⇒ （TODO-128 的正题：守卫类缺陷一个都测不出来）。
# ---------------------------------------------------------------------------


#: ⚠️ **一个模块里两个路由变量**（真实形状：`app/api/v1/sim_imports_query.py`
#: ⇒ ⇒ ⇒ `router = APIRouter(prefix="/imports")` +
#: ⇒ ⇒ ⇒ `project_router = APIRouter(prefix="/projects/{project_id}/imports")`）。
TWO_ROUTERS = '''
from fastapi import APIRouter

router = APIRouter(prefix="/imports")
project_router = APIRouter(prefix="/projects/{project_id}/imports")


@router.get("/expired")
async def list_expired():
    return {}


@project_router.get("")
async def list_imports(project_id: str):
    check_project_access_or_404(project_id)
    return {}
'''


def test_every_router_variable_is_enumerated(tmp_path: Path) -> None:
    """⚠️⚠️ **每个路由变量都要被枚举**（批 S2m · TODO-128 收尾）。

    ⇒ ⇒ 此前 `_decorator_route` 只认**装饰器目标名叫 `router`** 的
    ⇒ ⇒ ⇒ ⇒ `@project_router.get("")` **整条被跳过**
    ⇒ ⇒ ⇒ ⇒ ⇒ 端点**压根不出现在表里** ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **前向棘轮也看不到它**（棘轮要拿 openapi × 表求差集）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「审计工具覆盖了全部端点」这句话是**假的**。

    ⇒ ⇒ 真实受害者：`GET /projects/{project_id}/imports`
    ⇒ ⇒ ⇒ （有 `check_project_access_or_404` ⇒ ⇒ **有守卫**
    ⇒ ⇒ ⇒ ⇒ 但工具看不见 ⇒ ⇒ ⇒ **从未进过任何守卫台账**）。
    """
    (tmp_path / "demo.py").write_text(TWO_ROUTERS, encoding="utf-8")
    rows = enumerate_endpoints(tmp_path)
    paths = {(r["method"], r["path"]) for r in rows}
    assert ("GET", "/projects/{project_id}/imports") in paths, (
        f"第二个路由变量的端点没被枚举 ⇒ ⇒ 前缀取错了或整条被跳过：{sorted(paths)}"
    )
    assert ("GET", "/imports/expired") in paths, (
        f"第一个路由变量的端点没被枚举：{sorted(paths)}"
    )


def test_prefix_comes_from_the_decorated_router(tmp_path: Path) -> None:
    """⚠️ **前缀必须取「装饰器所在的那个变量」的**。

    ⇒ ⇒ 此前 `_router_prefix` 只返回**第一个** `APIRouter` 的前缀
    ⇒ ⇒ ⇒ 两个路由变量 ⇒ ⇒ ⇒ 第二个的端点会挂到**第一个的前缀**上
    ⇒ ⇒ ⇒ ⇒ ⇒ **路径全错** ⇒ ⇒ ⇒ ⇒ ⇒ 审计时按表找端点会**找错**。
    """
    (tmp_path / "demo.py").write_text(TWO_ROUTERS, encoding="utf-8")
    rows = enumerate_endpoints(tmp_path)
    by_func = {r["func"]: r for r in rows}
    assert by_func["list_imports"]["path"] == "/projects/{project_id}/imports"
    assert by_func["list_expired"]["path"] == "/imports/expired"


def test_real_imports_endpoint_is_enumerated_and_authorized() -> None:
    """⚠️⚠️ **真模块回归**：`GET /projects/{project_id}/imports` **有**项目守卫。

    ⇒ ⇒ 它**确实**调了 `check_project_access_or_404`
    ⇒ ⇒ ⇒ 修之前被**整条漏掉**（不在表里）
    ⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」。
    """
    rows = [
        r
        for r in enumerate_endpoints()
        if r["path"] == "/projects/{project_id}/imports"
    ]
    assert rows, "GET /projects/{project_id}/imports 压根没被枚举到"
    not_authz = [(r["func"], r["state"]) for r in rows if r["state"] != "authz"]
    assert not not_authz, f"它有项目守卫，却没被认成 authz：{not_authz}"


def test_guard_in_an_intra_class_method_is_found(
    api_dir: Path, services_dir: Path
) -> None:
    """⚠️⚠️ **类内方法链**里的守卫也算（批 S2m · TODO-128 收尾）。

    ⇒ ⇒ 真实形状：`app/services/report/style_service.py` 的
    ⇒ ⇒ ⇒ `revise()` / `activate()` / `create()` 都调 **`self._authorize(...)`**
    ⇒ ⇒ ⇒ 而 `_authorize` 里才有 `check_user_project_access`
    ⇒ ⇒ ⇒ ⇒ ⇒ **模块级函数表里没有 `_authorize`** ⇒ ⇒ ⇒ ⇒ ⇒ 看不见
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「有守卫却从没被测过」。

    ⚠️ 与批 S2g 的「类方法」盲区**不是同一条**：批 S2g 修的是
    ⇒ ⇒ ⇒ 「端点 → `Cls(db).method()`」（**跨模块**进类方法）
    ⇒ ⇒ ⇒ 本条修的是「**类方法 → 同一个类的另一个方法**」（**类内**）。
    """
    (services_dir / "demo_cls.py").write_text(
        '''
class StyleService:
    async def revise(self, style_id: str):
        await self._authorize(style_id)
        return {}

    async def _authorize(self, style_id: str):
        check_user_project_access(style_id)
        return {}
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.services.demo_cls import StyleService


@router.post("/styles/{style_id}/revise")
async def revise_style(db, style_id: str):
    await StyleService(db).revise(style_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir, services_dir)}
    row = by_func["revise_style"]
    assert row["state"] == "authz", (
        f"类内方法链里的守卫没认出来（state={row['state']}）⇒ ⇒ 假阴性"
    )
    assert "check_user_project_access" in row["cross_module_guards"], (
        "类内方法链里的守卫没被记进 `cross_module_guards`"
    )


def test_sql_visibility_filter_is_reported_but_is_not_a_404_guard(
    api_dir: Path, services_dir: Path
) -> None:
    """⚠️⚠️ **SQL 侧的可见性过滤**要**看得见**，但**不是** 404 守卫（批 S2m）。

    ⇒ ⇒ 真实形状：`app/services/report/definition_service.py::visible_clause`
    ⇒ ⇒ ⇒ 是**纯 SQL 表达式**（`project_member_exists` 的 EXISTS 子查询）
    ⇒ ⇒ ⇒ 「看不见」的形状是**「查不到」**（列表为空 / 详情 404）
    ⇒ ⇒ ⇒ 而**不是** `check_project_access_or_404` 那种「无权 ⇒ 404」。

    ⇒ ⇒ ⚠️ **为什么不能把它归 `authz`**：它比项目归属**宽**
    ⇒ ⇒ ⇒ （自己的草稿 / 公司级模板也对**非成员**可见）
    ⇒ ⇒ ⇒ 归进 `authz` ⇒ ⇒ ⇒ 端点表会说「有 404 项目守卫」⇒ ⇒ ⇒ **结论是错的**
    ⇒ ⇒ ⇒ ⇒ 且会连带把**列表**端点也翻成 authz
    ⇒ ⇒ ⇒ ⇒ ⇒ 而列表端点进不了 404 守卫矩阵 ⇒ ⇒ ⇒ ⇒ ⇒ 矩阵直接自相矛盾。

    ⇒ ⇒ ⇒ 所以：**单独报出来**（`scoped_filters`）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 「这个端点有**可见性过滤**」这件事**不再隐形**
    ⇒ ⇒ ⇒ 而 `state` 仍按「404 项目守卫」的口径判 ⇒ ⇒ ⇒ **不串台**。
    """
    (services_dir / "demo_svc.py").write_text(
        '''
def project_member_exists(user_id: str):
    return True


def visible_clause(user_id: str):
    return project_member_exists(user_id)


class DefinitionService:
    async def get(self, def_id: str):
        return await db.execute(visible_clause(user_id))
''',
        encoding="utf-8",
    )
    (api_dir / "caller_mod.py").write_text(
        '''
from app.services.demo_svc import DefinitionService


@router.get("/definitions/{def_id}")
async def get_definition(db, def_id: str):
    await DefinitionService(db).get(def_id)
    return {}
''',
        encoding="utf-8",
    )
    by_func = {r["func"]: r for r in enumerate_endpoints(api_dir, services_dir)}
    row = by_func["get_definition"]
    assert "visible_clause" in row["scoped_filters"], (
        f"SQL 侧的可见性过滤没被报出来 ⇒ ⇒ 又隐形了：{row['scoped_filters']}"
    )
    assert row["state"] != "authz", (
        "可见性过滤**不是** 404 项目守卫 ⇒ ⇒ 不许归 authz"
    )
