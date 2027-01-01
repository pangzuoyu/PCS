"""Sprint 1 + P2 共享测试 fixtures。

合并以下两组 fixture：

- **Task 1.2（最小 Sprint 1 集）**：`db_engine` / `db_session` / `client` /
  `user_id` / `owner_id` / `project_id` / `_avoid_real_db_probe`。
- **Task 2.7.1（P2 共享集）**：`db` 别名 / `actor` / `make_asset` 工厂 /
  `sample_draft_asset` 等样本资产 / `sample_sequence` / `sample_*_token`。

设计要点：

- `db` 别名指向 `db_session`，沿用 in-memory SQLite，避免影响现有 Sprint 1 测试。
- `make_asset` 返回单一 `ConfigAsset`（不是 bundle），新测试按需查询关联 version。
- `ConfigAsset.current_version` 是 `String(50)` 列（P1 SUP-001 §2.1 锁定），
  非 FK 关系，不能 `asset.current_version_id`；写入 `version_code` 字符串。
- `ConfigVersion` 没有 `formula_version` 列（与 brief 不同），不传该字段。
- Token fixture 用 `create_access_token`（P1 已实现）替代 brief 的 `make_token`
  （`app.auth.ldap_mock` 在代码库中不存在）。
"""

from __future__ import annotations

import os
import sys
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.dialects.sqlite.base import SQLiteDDLCompiler, SQLiteTypeCompiler
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.schema import ColumnDefault

from app.api.v1 import api_router
from app.core.enums import ConfigStatus
from app.core.security import create_access_token
from app.db.base import Base as SA_Base
from app.db.session import get_db
from app.models.config_domain import (
    ConfigAsset,
    ConfigVersion,
    DocNoSequence,
)
from app.services.user_project_service import UserProjectService

# ---------------------------------------------------------------------------
# SQLite JSONB / INET / Uuid 兼容垫片（Sprint 1 沿用）
# ---------------------------------------------------------------------------

SQLiteTypeCompiler.visit_JSONB = SQLiteTypeCompiler.visit_JSON  # type: ignore[attr-defined]

# SQLite 不支持 PostgreSQL NOW() / gen_random_uuid() 函数；
# DDL 重写为 SQLite 等价表达（CURRENT_TIMESTAMP / 应用层 default）。
_orig_create_column = SQLiteDDLCompiler.visit_create_column


def _visit_create_column(self, *args, **kwargs):  # noqa: ANN001, ANN202
    rendered = _orig_create_column(self, *args, **kwargs)
    return rendered.replace("NOW()", "CURRENT_TIMESTAMP")


SQLiteDDLCompiler.visit_create_column = _visit_create_column  # type: ignore[attr-defined]


# CHECK 里的 PostgreSQL 专有 `interval 'N second'` 是**类型字面量**而非函数调用，
# SQLite 的分词器在 CREATE TABLE 阶段就报 syntax error —— 注册 UDF 也救不了
# （函数解析发生在建表之前）。按**约束名**逐条给出 SQLite 等价式。
#
# 两侧都套 julianday 是必需的：SQLite 里 DATETIME 存成 TEXT，
# 而 julianday() 返回 REAL，而 SQLite 排序规则把**所有数值排在所有文本之前**，
# 于是 `TEXT <= REAL` 恒为假 —— 只包右侧会让约束把每一行都拒掉。
_SQLITE_CHECK_OVERRIDES = {
    "future_dated_forbidden_chk": (
        "julianday(effective_from) <= julianday(created_at) + 1.0/86400"
    ),
}
_orig_visit_check_constraint = SQLiteDDLCompiler.visit_check_constraint


def _visit_check_constraint(self, constraint, **kw):  # noqa: ANN001, ANN201
    override = _SQLITE_CHECK_OVERRIDES.get(constraint.name)
    if override is None:
        return _orig_visit_check_constraint(self, constraint, **kw)
    return f"CONSTRAINT {constraint.name} CHECK ({override})"


SQLiteDDLCompiler.visit_check_constraint = _visit_check_constraint  # type: ignore[attr-defined]


def _visit_text_nolen(self, type_, **kw):  # noqa: ANN001, ANN201
    return "TEXT"


SQLiteTypeCompiler.visit_INET = _visit_text_nolen  # type: ignore[attr-defined]
SQLiteTypeCompiler.visit_UUID = _visit_text_nolen  # type: ignore[attr-defined]
try:
    from sqlalchemy import Uuid as SAUuid
    from sqlalchemy.dialects.postgresql import INET, JSONB

    JSONB.__visit_name__ = "JSON"  # type: ignore[attr-defined]
    INET.__visit_name__ = "VARCHAR"  # type: ignore[attr-defined]
    SAUuid.__visit_name__ = "VARCHAR"  # type: ignore[attr-defined]
except Exception:  # pragma: no cover
    pass


# ---------------------------------------------------------------------------
# Task 1.2 fixtures（基础 Sprint 1 集）
# ---------------------------------------------------------------------------


def _patch_sqlite_gen_random_uuid() -> None:
    """SQLite 不支持 PostgreSQL 的 `gen_random_uuid()` server_default。

    ⇒ ⇒ 清掉 server_default 并附加 Python-side ColumnDefault
    （绕过 RETURNING 问题）⇒ ⇒ **幂等**（可重复调）⇒ ⇒ 抽成函数是因为
    ⇒ ⇒ 「默认车道的隔离」那条 fixture 也要建表（P10-F · F2-T5）。
    """
    for _table in SA_Base.metadata.tables.values():
        for _col in _table.columns:
            sd = _col.server_default
            if sd is not None and "gen_random_uuid" in str(sd.arg):
                _col.server_default = None
                _col.default = ColumnDefault(uuid.uuid4)


def _register_sqlite_pg_functions(engine) -> None:
    """给 SQLite 注册 PostgreSQL 的 `gen_random_uuid()` 函数。"""

    @event.listens_for(engine.sync_engine, "connect")
    def _register(dbapi_conn, _record):  # noqa: ANN001
        dbapi_conn.create_function(
            "gen_random_uuid", 0, lambda: str(uuid.uuid4())
        )


@pytest_asyncio.fixture
async def db_engine():
    """in-memory SQLite 异步引擎；测试隔离。"""
    import os
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=bool(os.environ.get("SQL_ECHO")),
    )

    # SQLite 不支持 PostgreSQL gen_random_uuid() 函数；
    # 通过 connect 钩子注册 SQLite 自定义函数（每次 INSERT 触发 DEFAULT 时调用）。
    _register_sqlite_pg_functions(engine)

    _patch_sqlite_gen_random_uuid()

    async with engine.begin() as conn:
        await conn.run_sync(SA_Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncIterator[AsyncSession]:
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as session:
        # Sprint 3: 关闭 flush 后 expire，避免 sync lazy-load 在 async 上下文触发 MissingGreenlet
        session.sync_session.expire_on_flush = False
        yield session


@pytest.fixture
def user_id(request) -> uuid.UUID:
    """user_id fixture.

    若 test 同时请求 project_id + db_session, 自动 grant UserProject DESIGNER.
    """
    return uuid.uuid4()


@pytest.fixture
def owner_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def project_id(db_session: AsyncSession, user_id) -> uuid.UUID:
    """project_id fixture (BLOCKER-3 自动 grant, async 版本).

    当 test 同时使用 user_id + project_id + db_session 时, 自动 grant
    UserProject DESIGNER 角色. 让既有测试透明通过 BLOCKER-3 守卫.

    注: 必须 async fixture (sync fixture 不能在 async 上下文用 sync_engine grant).
    """
    from app.services.user_project_service import UserProjectService

    pid = uuid.uuid4()
    await UserProjectService.grant_project_access(
        db_session,
        user_id=user_id,
        project_id=pid,
        role_in_project="DESIGNER",
    )
    return pid


@pytest.fixture
def workspace_id() -> uuid.UUID:
    """HIGH P1-2 — 测试统一 workspace context 注入点。"""
    return uuid.uuid4()


# 注: granted_user_project fixture (async) 已废弃 — 改用 project_id fixture
# 同步 grant 实现 (兼容 SQLite in-memory 测试). 上面的 user_id/project_id fixtures
# 协同工作, 测试只需声明 user_id + project_id 即自动 grant."


@pytest_asyncio.fixture
async def workspace(db_session, workspace_id, project_id):
    """HIGH P1-2 — 异步 fixture 中建一个 FORMAL Workspace 记录，workspace_id 可预测。

    用法：``async def test_x(client, workspace): ...`` —— ``get_workspace``
    依赖 ``workspace_id`` query/path/header 参数时，httpx ``client.get(
    f"/.../workspaces/{workspace.workspace_id}/...")`` 即可命中已建记录。

    ⚠️ 2026-10-20 修复：原实现传 ``workspace_name=``，而 ``Workspace`` 的列叫
    ``name`` ⇒ **任何用到本 fixture 的测试都会 TypeError**。之所以一直没被发现：
    没有测试用它（fixture 写于 P1-2，之后的测试各自造 workspace）。
    同时补 ``project_id`` —— ``check_project_access_or_404`` 依赖它，
    否则 workspace 侧的项目归属恒为 None，项目守卫会被静默跳过。

    ⚠️⚠️ **2026-11-18 · P10-F 评审的 P0 修**：光填 ``workspaces.project_id``
    **不够** —— 那是**冗余副本**，生产路径由 ``POST /projects`` 回填，
    而**真相源 = ``projects.workspace_id``（反查）**
    ⇒ ⇒ 只填列、不建 Project 行 ⇒ ⇒ 工作区在守卫眼里**没有项目**
    ⇒ ⇒ ⇒ 守卫把它当 PERSONAL ⇒ ⇒ ⇒ 写管路记录恒 400。
    ⇒ ⇒ **本 fixture 现在照生产形状造**：工作区先建 → **Project 行**
    （``workspace_id`` 指向它）→ 回填 ``workspace.project_id``。
    ⇒ ⇒ 这也补上了另一个「替身比被测物更宽容」：``project_id`` fixture
    只建**授权行**、**不建 Project 行** ⇒ ⇒ SQLite 不强制 FK ⇒ ⇒ 绿灯。
    """
    from app.core.enums import WorkspaceType
    from app.models.project import Project, Workspace

    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type=WorkspaceType.FORMAL.value,
        name="Test Workspace",
        project_id=project_id,
        status="ACTIVE",
    )
    db_session.add(ws)
    await db_session.flush()
    # ⚠️ **Project 行**（`workspace_id` 指向该工作区）⇒ ⇒ 守卫的反查能找到它。
    #    ⚠️ `project_id` fixture 只建了授权行、**没建 Project 行** ⇒ ⇒ 这里补上。
    db_session.add(Project(
        project_id=project_id,
        project_no=f"T-{project_id.hex[:12]}",
        project_name="Test Project",
        owner_company="PCS",
        location="test",
        project_type="test",
        design_phase="BASIC",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=workspace_id,
    ))
    await db_session.commit()
    await db_session.refresh(ws)
    return ws


@pytest_asyncio.fixture
async def client(db_engine, monkeypatch, request) -> AsyncIterator[AsyncClient]:
    """注入 in-memory session 的 httpx async client.

    ## ⚠️ **批 S2m · T4 · TODO-128 收尾半**（路线 D）

    此前：把项目守卫 mock 成**永远 True** ⇒ ⇒ ⇒ 「端点缺项目守卫」这类缺陷
    **一个都测不出来**（守卫断言写在它上面 = **恒绿**）。

    现在：**真跑**守卫 ⇒ ⇒ ⇒ 无权 ⇒ ⇒ ⇒ **404**（守卫语义**真的**被测了）；
    ⇒ ⇒ ⇒ 为了不让「本来就没授权」的用例**集体变红** ⇒ ⇒ ⇒
    **无权时自动补一条授权行**（+ 连带补缺失的 `users` / `projects` 父行）。

    ⚠️ **守卫语义类用例必须 opt-out**（请求 `no_auto_grant` fixture）
    ⇒ ⇒ ⇒ 否则「无权 ⇒ 404」会被自动补授权变成 **200** ⇒ ⇒ ⇒ **假绿**。

    ⚠️ **绝不改 `app/`** —— `strict_client` 的「还原真身」还原回来的
    就是**本仓库的守卫** ⇒ ⇒ ⇒ 改了 `app/` ⇒ ⇒ ⇒ 那 245 条 strict 断言全假绿。
    """
    from app.services import user_project_service

    #: **opt-out**：本用例**不要**自动补授权 ⇒ ⇒ ⇒ 守卫真跑 ⇒ 无权即 404。
    auto_grant = "no_auto_grant" not in request.node.fixturenames
    real_check = _ORIGINAL_CHECK_ACCESS.__get__(None, UserProjectService)

    async def _guarded_check(session, *, user_id, project_id, required_role=None):
        """**真身**守卫 ⇒ 无权 ⇒ ⇒ ⇒ **自动补授权** ⇒ ⇒ ⇒ 补完返回 True。

        ⚠️ `required_role` **不为 None 时不补** —— 补出来的行角色未必对得上
        ⇒ ⇒ ⇒ 那是**假授权** ⇒ ⇒ ⇒ 不如老实拒绝（返回 False）。
        """
        ok = await real_check(
            session,
            user_id=user_id,
            project_id=project_id,
            required_role=required_role,
        )
        if ok or not auto_grant or required_role is not None:
            return ok
        return await _auto_grant_project_access(
            session, user_id=user_id, project_id=project_id
        )

    monkeypatch.setattr(
        user_project_service.UserProjectService,
        "check_user_project_access",
        _guarded_check,
    )

    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    # 建一个最小 app 避免 lifespan 触发真实 DB probe
    from fastapi import FastAPI

    from app.api.v1._exception_handlers import install_exception_handlers

    app = FastAPI(title="PCS Test")
    install_exception_handlers(app)
    app.include_router(api_router)
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# P9B-4 紧急批次 T1：`strict_client` —— **不** mock 项目守卫的客户端
# ---------------------------------------------------------------------------
#
#: **F3 审计台账**：已审端点里「**带项目维度**」的**清单**（路径模板）。
#:
#: ⚠️ **棘轮用**（`tests/test_strict_client_ratchet.py`）⇒ ⇒
#: ⇒ 「**清单里的每一条**都必须有 `strict_client` 断言」⇒ ⇒
#: ⇒ ⇒ 审计每推进一个带项目维度的端点 ⇒ ⇒ **必须**补一条断言**并登记进本清单**
#: ⇒ ⇒ ⇒ 这就是「默认 client 测不出守卫缺陷」那条纪律的**可执行**形态。
#:
#: ⚠️⚠️ **2026-11-18 · ce-code-review（TODO-192 #11）**：此前这里是**一个计数**
#: ⇒ ⇒ `AUDITED_PROJECT_SCOPED_ENDPOINTS = 2` ⇒ ⇒ 而仓里 `strict_client` 测试
#: ⇒ ⇒ 早已 17+ 条 ⇒ ⇒ ⇒ **棘轮永远不会红** ⇒ ⇒ ⇒ 形同虚设。
#: ⇒ ⇒ ⇒ 现在改成**清单** ⇒ ⇒ 逐条查 ⇒ ⇒ ⇒ 删掉一条断言 ⇒ ⇒ ⇒ 立刻红。
#:
#: ⚠️ 口径：**端点级**路径模板（不是模块级）⇒ ⇒ `{...}` 部分由棘轮归一化
#: ⇒ ⇒ （测试里的 f-string 是 `{ws.workspace_id}` 这种 ⇒ ⇒ 归一化后才可比）。
#:
#: ⚠️ 2026-11-18 的来源：F3-T2a（`config.py` + `report_builder.py`）+ 批 4 修复批
#: ⇒ ⇒ （`records.py` 三个读 + 三个写 · `workspaces.py` 三个端点）+ 批 5
#: ⇒ ⇒ （`publish` 职责分离）+ 评审修复批（`records` 写端点的顺序）。
AUDITED_PROJECT_SCOPED_ENDPOINTS: tuple[str, ...] = (
    "/api/v1/records/piping",
    "/api/v1/records/piping/{pipe_id}",
    "/api/v1/records/piping/{pipe_id}/snapshots",
    "/api/v1/records/piping/{pipe_id}/transition",
    "/api/v1/workspaces",
    "/api/v1/workspaces/{workspace_id}",
    "/api/v1/report-builder/definitions",
    "/api/v1/report-builder/definitions/{def_id}/publish",
    # P10-I · T1（2026-11-23）：「待我审核」队列（TODO-197）
    # ⇒ ⇒ 队列的**过滤**（项目授权 / 自己的草稿 / CREATOR_ONLY / 角色闸）
    # ⇒ ⇒ 全部用 `strict_client` 断 ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/report-builder/definitions/pending-review",
    # P10-J · T2（2026-11-24 · TODO-197b）：「打回」端点（项目作用域 · 新增）
    # ⇒ ⇒ ⇒ 禁自审 / 项目授权 404（**逐字同形**）/ CREATOR_ONLY 403 / 状态 409
    # ⇒ ⇒ ⇒ 全部用 `strict_client` 断 ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/report-builder/definitions/{def_id}/reject",
    # P10-C · T2（2026-11-19）：管道一览表端点（新增 · 项目作用域）
    "/api/v1/projects/{project_id}/pipe-line-list",
    # P10-C · T3（2026-11-19）：设备台账列表端点（项目作用域 · 本批补的守卫）
    "/api/v1/equipment-list",
    # F4-PRE · TODO-181（2026-11-23）：报表文件的 4 条**项目作用域**端点
    # ⇒ ⇒ 守卫在代码里但**零断言** ⇒ ⇒ 删掉守卫 45+29 个测试全绿
    # ⇒ ⇒ 现在用 `strict_client` 补了断言 ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/report/generate",
    "/api/v1/report/{report_file_id}/status",
    "/api/v1/report/{report_file_id}/download",
    "/api/v1/report/{report_file_id}/hash",
    # P10-I · T2（2026-11-23 · TODO-187b）：「404 文案**逐字同形**」的两族代表
    # ⇒ ⇒ 端到端断「无权」与「不存在」的 `(code, message)` **逐字相同**
    # ⇒ ⇒ 必须用 `strict_client`（默认 client 把守卫 mock 成永远 True ⇒ ⇒ 测不出来）
    # ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/psychro/results/{record_id}",
    "/api/v1/filtration/results/{result_id}",
    # 批 P（2026-12-08）：Merkel 冷却数端点（批 N 新增）⇒ ⇒ 它的 200 用例原先
    # 走**默认 `client`** ⇒ ⇒ ⇒ 守卫被 mock 成永远 True ⇒ ⇒ ⇒ **恒绿**
    # ⇒ ⇒ ⇒ 现在换成 `strict_client` + `grant_project` + 一条**无权 ⇒ 404**
    # + 一条**正向对照（有权 ⇒ 200）** ⇒ ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/cool-tower/merkel",
    # 批 S2h（2026-12-09 · TODO-129 后半）：**4 条真缺口**修完后进台账
    # ⇒ ⇒ ⇒ 全部用 `strict_client` 断（默认 `client` 把守卫 mock 成永远 True
    # ⇒ ⇒ ⇒ 那类断言是 no-op）⇒ ⇒ ⇒ 棘轮逐条盯。
    "/api/v1/restriction/calculate",
    "/api/v1/projects/{project_id}/imports/excel/template",
    "/api/v1/equip-lib/settle",
    # ⚠️ **「差集」端点**（不是 404 守卫 ⇒ ⇒ ⇒ 是**按项目过滤**）
    # ⇒ ⇒ ⇒ 断言是「**别人的行不许出现**」⇒ ⇒ ⇒ 详见
    # ⇒ ⇒ ⇒ `tests/api/v1/test_guard_matrix_strict.py::LEDGER_ONLY_ENDPOINTS`。
    "/api/v1/imports/expired",
    # 清理计划 §100（TODO-100 深审 HIGH-2 · 2026-12-13）：**签发**端点
    # ⇒ ⇒ ⇒ 改前 `tests/api/v1/test_deliverable_issue.py` 用默认 `client`
    # ⇒ ⇒ ⇒ 守卫被 mock 成永远 True ⇒ ⇒ ⇒ 删掉 `_authorize` 全绿（变异 M1）
    # ⇒ ⇒ ⇒ 现在补 `strict_client` 的跨项目 404 + 逐字同形 + 正向对照
    # ⇒ ⇒ ⇒ 进台账（棘轮逐条盯）。
    "/api/v1/deliverables/{deliverable_id}/issue",
)

#: 台账的**下限**（**只增不减**）⇒ ⇒ 防止有人「悄悄把一条从清单里删掉」
#: ⇒ ⇒ ⇒ 清单条目变少 ⇒ ⇒ 这里红。
#:
#: ⚠️ 2026-11-23（P10-I · T1）：+1（「待我审核」队列进台账）⇒ ⇒ **10 → 11**。
#: ⚠️ 2026-11-23（P10-I · T2）：+2（404 同形的两族代表）⇒ ⇒ **11 → 13**。
#: ⚠️ 2026-12-08（批 P）：+1（Merkel 端点进台账）⇒ ⇒ **13 → 14**。
#: ⚠️ 2026-12-09（批 S1）：**实测台账实有 19 条** ⇒ ⇒ 下限原为 15
#: ⇒ ⇒ ⇒ **可静默删 4 条** ⇒ ⇒ ⇒ 调到 **19**（= 实际条数）
#: ⇒ ⇒ ⇒ 「有人把条目删了」现在立刻红。
#: ⚠️ 2026-12-09（批 S2h · TODO-129 后半）：+4（**4 条真缺口**修完后进台账）
#: ⇒ ⇒ ⇒ **19 → 23**。
#: ⚠️ 2026-12-13（清理计划 §100 · TODO-100 深审 HIGH-2）：+1（**签发**端点
#: ⇒ ⇒ ⇒ 深审实测「删掉 `_authorize` ⇒ 本文件 17 用例全绿」⇒ ⇒ ⇒ 补
#: ⇒ ⇒ ⇒ `strict_client` 的跨项目 404 断言 ⇒ ⇒ ⇒ 进台账）
#: ⇒ ⇒ ⇒ **23 → 24**。
AUDITED_PROJECT_SCOPED_ENDPOINTS_MIN = 24

# ---------------------------------------------------------------------------
# 批 S2m · T2：**前向棘轮** —— 「新端点漏项目守卫 ⇒ 立刻红」
# ---------------------------------------------------------------------------
#
#: **项目作用域**的路径参数名 —— 这些参数指向的记录**归属某个项目**
#: ⇒ ⇒ ⇒ 用它们的端点**必须**有项目可见性控制（404 守卫 **或** 可见性过滤）。
#:
#: ⚠️ 口径：**按参数名**分类 ⇒ ⇒ ⇒ 一个新参数名**没被分类** ⇒ ⇒ ⇒ 红
#: ⇒ ⇒ ⇒ ⇒ 逼着人**先想清楚**「它属不属于某个项目」⇒ ⇒ ⇒ 再写端点。
#:
#: ⚠️ 实测依据（批 S2m · 2026-12-10 · `docs/openapi.json` × 审计工具交叉）
#: ⇒ ⇒ ⇒ 这 25 个名字的端点**今天 100% 有可见性控制** ⇒ ⇒ ⇒ 才能当基线。
PROJECT_SCOPED_RECORD_PARAMS: frozenset[str] = frozenset(
    {
        "checklist_id",
        "class_name",
        "config_id",
        "deliverable_id",
        # ⚠️ 批 2 Task 2b（签发链矩阵 · 项目 × 类型 × 目的）：这两个是
        # ⇒ ⇒ ⇒ **项目内**的矩阵维度（不是全局矩阵）⇒ ⇒ ⇒ 归项目域
        # ⇒ ⇒ ⇒ 用它们的端点**必须**有项目可见性控制。
        "doc_type",
        "equipment_id",
        "estimate_id",
        "heat_id",
        "import_id",
        "item_id",
        "module",
        "pipe_id",
        "project_class_id",
        "project_id",
        "project_symbol_id",
        "record_id",
        "record_type",
        "result_id",
        "rev",
        "revision_id",
        "state_point_id",
        "stream_id",
        "style_id",
        "util_result_id",
        "version_purpose",
        "workflow_id",
        "workflow_type",
        "workspace_id",
    }
)

#: **混合型**参数名 —— 同名参数在不同端点上**有的**项目作用域、**有的**不是
#: ⇒ ⇒ ⇒ 逐端点判定（每个端点都要么有可见性控制、要么在豁免清单里）。
#:
#: ⚠️ 实测：`def_id`（6 端点 · 2 条走 service 层可见性）· `report_file_id`
#: （4 端点 · 1 条免登录靠 HMAC 签名）· `task_id`（1 端点 · service 层可见性）。
MIXED_RECORD_PARAMS: frozenset[str] = frozenset(
    {"def_id", "report_file_id", "task_id"}
)

#: **全局型**参数名 —— 公司级 / 本人 / 管理员资源 ⇒ ⇒ ⇒ **没有项目维度**
#: ⇒ ⇒ ⇒ 用它们的端点**不要求**项目可见性控制。
#:
#: ⚠️ 实测：`asset_id`（管道等级 · 公司级）· `class_id`（管道等级 · 公司级）
#: ⇒ ⇒ ⇒ `symbol_id`（符号 · 公司级）· `template_id`（模板 · 公司级）
#: ⇒ ⇒ ⇒ `matrix_id`（签署矩阵 · 公司级）· `cas`（材料 · 公司级）
#: ⇒ ⇒ ⇒ `notification_id`（通知 · 本人）· `user_id`（用户 · 本人/管理员）
#: ⇒ ⇒ ⇒ `resource`（meta UI schema · 无记录）。
GLOBAL_RECORD_PARAMS: frozenset[str] = frozenset(
    {
        "asset_id",
        "cas",
        "class_id",
        "matrix_id",
        "notification_id",
        "resource",
        "symbol_id",
        "template_id",
        "user_id",
    }
)

#: **显式豁免清单** —— `(method, path)` → **理由**。
#: ⇒ ⇒ ⇒ 这些端点**不要求**项目可见性控制 ⇒ ⇒ ⇒ 每条**必须**写理由
#: ⇒ ⇒ ⇒ ⇒ 「没人知道为什么豁免」= 没人敢动它。
#:
#: ⚠️ 键里的 path **不带** `/api/v1` 前缀（与审计工具同一口径）。
PROJECT_SCOPE_EXEMPTIONS: dict[tuple[str, str], str] = {
    ("POST", "/user-projects/grant"): (
        "`project_id` 是**授权目标**（要往哪个项目授权）⇒ ⇒ ⇒ "
        "不是「访问哪个项目的资源」⇒ ⇒ ⇒ 授权关系本身还没有 ⇒ ⇒ ⇒ 无从判归属"
    ),
    ("POST", "/user-projects/revoke"): (
        "同上（撤销授权）⇒ ⇒ ⇒ `project_id` 仍是**授权目标**"
    ),
    ("GET", "/report/verify/{report_file_id}"): (
        "**免登录**端点（HMAC `sig`/`exp` 签名）⇒ ⇒ ⇒ "
        "可见性靠**签名**而非项目授权 ⇒ ⇒ ⇒ 匿名调用者没有 user_id 可查"
    ),
    ("POST", "/ai/document/extract"): "**501 桩**（P10-A · AI 预留 · 端点未实现）",
    ("POST", "/ai/equipment/recommend"): "**501 桩**（P10-A · AI 预留 · 端点未实现）",
    ("POST", "/ai/explain"): "**501 桩**（P10-A · AI 预留 · 端点未实现）",
    ("POST", "/ai/intent"): "**501 桩**（P10-A · AI 预留 · 端点未实现）",
    ("POST", "/ai/knowledge/search"): "**501 桩**（P10-A · AI 预留 · 端点未实现）",
}

#: 豁免清单的**下限**（**只增不减**）⇒ ⇒ ⇒ 防止「悄悄加豁免」。
#:
#: ⚠️ 2026-12-10（批 S2m · T2）：初始 **8** 条（= 实测条数）⇒ ⇒ ⇒ 删一条立刻红。
PROJECT_SCOPE_EXEMPTIONS_MIN = 8

#: `strict_client` 测试函数数的**下限**（**只增不减**）⇒ ⇒ 防止
#: ⇒ ⇒ 「把断言一条条删掉」⇒ ⇒ ⇒ 逐条路径检查只看「这个端点**还有没有**断言」
#: ⇒ ⇒ ⇒ 同一个端点有 3 条断言时删 1 条，它看不出来 ⇒ ⇒ ⇒ 这个下限看得出来。
#:
#: ⚠️ 2026-11-23（P10-I · T1）：「待我审核」队列 10 条 ⇒ ⇒ **120 → 171**
#: ⇒ ⇒ 取**当前实际数** ⇒ ⇒ 删任何一条 ⇒ ⇒ 立刻红。
#: ⚠️ 2026-11-23（P10-I · T2）：404 同形端到端（**参数化 ⇒ ⇒ 1 个函数**）
#: ⇒ ⇒ **171 → 172**。
#: ⚠️ 2026-12-08（批 P）：Merkel 端点 3 条用例换 `strict_client` + 新增 2 条
#: ⇒ ⇒ **214 → 219**（实测）。
#: ⚠️ 2026-12-09（批 S2e~S2g）：S2 台账的**批量档**新断言（`batch` 模式）
#: ⇒ ⇒ + S2e/S2f 的参数化用例 ⇒ ⇒ **219 → 229**（实测）。
#: ⚠️ 2026-12-09（批 S2h · TODO-129 后半）：**4 条真缺口**的手写断言
#: ⇒ ⇒ ⇒ `tests/api/v1/test_guard_gaps_s2h.py`（**10** 个用例）
#: ⇒ ⇒ ⇒ **229 → 239**（实测）。
STRICT_CLIENT_TEST_MIN = 239
#
# ⚠️ 2026-11-24（P10-J · T2 · TODO-197b）：「打回」的 12 条 ⇒ ⇒ **172 → 184**
# ⇒ ⇒ 取**当前实际数** ⇒ ⇒ 删任何一条 ⇒ ⇒ 立刻红。

#: `check_user_project_access` 的**原始 classmethod 描述符**（模块导入时取）。
#:
#: ⚠️ **为什么必须在模块导入时取**：`client` fixture 的 monkeypatch 会把
#: `UserProjectService.check_user_project_access` 换成「永远 True」的 mock ⇒
#: 运行时再取就取到**假身**了 ⇒ 还原不回去。
_ORIGINAL_CHECK_ACCESS = UserProjectService.__dict__["check_user_project_access"]

#: **自动补授权**时写进 `role_in_project` 的角色 —— 固定 `DESIGNER`。
#:
#: ⚠️ **绝不用 `PROJECT_LEAD`**：签署矩阵端点要求项目内角色 == `PROJECT_LEAD`
#: ⇒ ⇒ ⇒ 补成 PROJECT_LEAD ⇒ ⇒ ⇒ 那些「无权 ⇒ 403」的断言会**假绿**。
#:
#: ⚠️ 也不能用 `PROJECT_LEAD` 之外的**高权限**角色 —— `required_role` 在生产
#: 调用点**全仓都不传**（恒 None）⇒ ⇒ ⇒ 补什么角色都不影响「有没有权」。
_AUTO_GRANT_ROLE = "DESIGNER"


async def _auto_grant_project_access(
    session,  # noqa: ANN001
    *,
    user_id: uuid.UUID,
    project_id: uuid.UUID,
) -> bool:
    """给 `(user_id, project_id)` **补一条**授权行 ⇒ ⇒ ⇒ 补完返回 True。

    ## ⚠️ **为什么不用 `grant_project_access`**（`user_project_service.py:56-129`）

    那个函数会 —— ① **复活 revoked 行**（:92-99）⇒ ⇒ ⇒ 「撤销后不再可见」
    的语义被毁；② **覆盖既有 role**；③ **每次 `commit()`** ⇒ ⇒ ⇒ 在测试车道里
    会**连带提交测试 session 的 pending 状态**（StaticPool ⇒ 同一个连接）。
    ⇒ ⇒ ⇒ 这里**直接 INSERT**、`granted_by=None`、**不 commit**。

    ## ⚠️ **为什么必须连带补 `users` 行**

    `user_projects.user_id` 是 **NOT NULL FK → `users.user_id`** ⇒ ⇒ ⇒
    **PostgreSQL 强制、SQLite 单测默认不强制** ⇒ ⇒ ⇒ 缺父行 ⇒ ⇒ ⇒
    「本地绿 / PG 炸」⇒ ⇒ ⇒ 补 `users` 行是**硬要求**。

    ⚠️ **`projects` 行**（`user_projects.project_id` 的另一个 FK 父行）
    ⇒ ⇒ ⇒ **不补** —— 见下面那句注释。

    ## ⚠️ **已有行（含 revoked）⇒ 一律不动**

    ⇒ ⇒ ⇒ D 只补「**完全无行**」的情形 ⇒ ⇒ ⇒ 撤销语义（`revoked_at`）保住。
    """
    from app.models.project import UserProject
    from app.services.user_project_service import ensure_user_row

    existing = (
        await session.execute(
            select(UserProject).where(
                UserProject.user_id == user_id,
                UserProject.project_id == project_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        # ⚠️ 已有行（**含 revoked**）⇒ ⇒ ⇒ 不动它 ⇒ ⇒ ⇒ 撤销语义保住
        return False

    # ⚠️ `users` 行（FK 父行）—— 冲突时**不补**（⇒ ⇒ ⇒ 守卫照旧拒绝）
    try:
        await ensure_user_row(session, user_id=user_id, username=str(user_id))
    except Exception:  # noqa: BLE001 —— 遗留账号冲突（USER_ID_CONFLICT）
        # ⚠️ `ensure_user_row` 在「username 已被别人占着」时抛 409
        # ⇒ ⇒ ⇒ 那说明这个身份**没法安全授权**⇒ ⇒ ⇒ 不补 ⇒ ⇒ ⇒ 守卫照旧拒绝
        # ⇒ ⇒ ⇒ （不静默吞：这里**明确**返回「不补」⇒ ⇒ ⇒ 请求得到 404）
        return False

    record = UserProject(
        user_id=user_id,
        project_id=project_id,
        role_in_project=_AUTO_GRANT_ROLE,
        granted_by=None,
    )
    try:
        # ⚠️ **savepoint 之内**（配方同 `grant_project_access`）⇒ ⇒ ⇒
        # FK 报错**不会**中止整个事务 ⇒ ⇒ ⇒ 调用方还能继续。
        async with session.begin_nested():
            session.add(record)
            await session.flush()
    except IntegrityError:
        # ⚠️ **FK 父行缺失**（PostgreSQL **强制**、SQLite 单测**不强制**）
        # ⇒ ⇒ ⇒ 补 `projects` 行（连带 `workspaces` 行）再试一次。
        # ⚠️ **为什么 SQLite 上不补**：`projects` 行**存在** ⇒ ⇒ ⇒ 端点的
        # 「项目不存在 ⇒ 404」判定就**不成立**了 ⇒ ⇒ ⇒ 「未知项目 ⇒ 404」
        # 那类用例**语义被改**（实测 2026-12-11 · 批 S2m · T4 ⇒ 257 红）。
        # ⇒ ⇒ ⇒ **只有 FK 真报错时**才补 ⇒ ⇒ ⇒ SQLite 车道行为不变。
        await _ensure_project_row(session, project_id=project_id)
        async with session.begin_nested():
            session.add(record)
            await session.flush()
    return True


async def _ensure_project_row(session, *, project_id: uuid.UUID) -> None:
    """补一条**最小** `projects` 行（+ 它的 `workspaces` 行）。

    ⚠️ **为什么需要 `workspaces` 行**：`projects.workspace_id` 是 **NOT NULL**
    ⇒ ⇒ ⇒ 而 `workspaces.project_id → projects.project_id` 又是 FK
    ⇒ ⇒ ⇒ **循环** ⇒ ⇒ ⇒ 插入顺序必须是：工作区（`project_id=NULL`）
    → 项目（`workspace_id=工作区`）→ 回填 `workspaces.project_id`。
    """
    from app.models.project import Project, Workspace

    if await session.get(Project, project_id) is not None:
        return
    ws = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        name=f"auto-grant-{project_id.hex[:8]}",
        status="ACTIVE",
        project_id=None,
    )
    session.add(ws)
    await session.flush()
    session.add(
        Project(
            project_id=project_id,
            project_no=f"T-{project_id.hex[:12]}",
            project_name="Auto Grant Project",
            owner_company="PCS",
            location="test",
            project_type="test",
            design_phase="BASIC",
            unit_system="SI",
            status="ACTIVE",
            workspace_id=ws.workspace_id,
        )
    )
    await session.flush()
    ws.project_id = project_id
    await session.flush()


@pytest.fixture
def no_auto_grant() -> None:
    """**opt-out**：本用例**不要**自动补授权 ⇒ ⇒ ⇒ 守卫真跑 ⇒ 无权即 404。

    ⚠️ **谁该用它**：断言的正是「无权 ⇒ 404 / 403」的**守卫语义**用例
    ⇒ ⇒ ⇒ 自动补授权会把它们变成**恒绿**（假绿）。
    ⚠️ 也用于「查询数断言」「users 表不变式」「可见性隔离」类用例
    ⇒ ⇒ ⇒ 自动补的行会**污染**它们要断言的东西。
    """
    return None


def _restore_real_project_guard() -> None:
    """把项目守卫**还原成真身**（真身 = 模块导入时取的那个 classmethod）。"""
    UserProjectService.check_user_project_access = _ORIGINAL_CHECK_ACCESS


class _StrictAsyncClient(AsyncClient):
    """`strict_client` 专用：**每次请求前**把守卫还原成真身。

    ## 为什么是「每次请求前」而不是「fixture 建立时还原一次」

    `client` fixture 的 monkeypatch 是**函数级**的 ⇒ 若同一个测试里既请求
    `client` 又请求 `strict_client`，`client` 的 patch 可能**在**
    `strict_client` 之后生效 ⇒ 只在建立时还原一次**留有窗口** ⇒ 守卫测试
    会**静默假绿**（测的是一条不存在的路径）。

    ⇒ **每次请求前**还原 ⇒ 无论 fixture 的建立顺序如何，守卫都是真的。

    ⚠️ 副作用（可接受）：一旦 `strict_client` 发过请求，`client` 的 mock 也被
    还原了 ⇒ 同一个测试里 `client` 之后的行为也变严格 ⇒ 这正是我们要的
    （混用两套 client 本来就是 bug）。
    """

    async def request(self, *args, **kwargs):  # noqa: ANN002, ANN003, ANN201
        _restore_real_project_guard()
        return await super().request(*args, **kwargs)


@pytest_asyncio.fixture
async def strict_client(db_engine) -> AsyncIterator[AsyncClient]:
    """**严格**测试 client —— **不** mock 项目守卫，走真实的
    `check_user_project_access`。

    ⚠️ **默认的 `client` 测不到守卫缺陷** —— 它把守卫 mock 成永远 True ⇒
    「端点缺项目守卫」这类缺陷在它上面**一个都测不出来** ⇒ 守卫测试**必须**
    用本 fixture。

    用它时**必须先造 `UserProject` 授权行**（用 `grant_project` fixture），
    否则所有带项目守卫的请求都 404 —— 这不是 bug，是你没授权。

    用途：
    - 守卫测试（证明跨项目越权被拒 → 404）
    - review-log 端点测试（证明有权限时能读到 → 200 + 正确内容）
    """
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    from fastapi import FastAPI

    from app.api.v1._exception_handlers import install_exception_handlers

    app = FastAPI(title="PCS Test (strict)")
    install_exception_handlers(app)
    app.include_router(api_router)
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with _StrictAsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def grant_project(db_session: AsyncSession):
    """给某个 user 造一条 `UserProject` 授权行（`strict_client` 专用）。

    ⚠️ 先 `ensure_user_row` —— `user_projects.user_id` 是 NOT NULL 的 FK →
    `users.user_id`（**PG 强制、SQLite 单测不强制**）⇒ 不建 `users` 行的授权
    在 PG 车道上会炸（而 SQLite 上照样绿 ⇒ 又一个「本地绿、生产炸」）。

    `username` 缺省用 `user_id` 的字符串形式（唯一、确定、长度合规）⇒ 需要
    人可读的名字时显式传。
    """

    async def _grant(
        user_id: uuid.UUID,
        project_id: uuid.UUID,
        role_in_project: str = "DESIGNER",
        username: str | None = None,
    ) -> None:
        from app.services.user_project_service import ensure_user_row

        await ensure_user_row(
            db_session, user_id=user_id, username=username or str(user_id)
        )
        await UserProjectService.grant_project_access(
            db_session,
            user_id=user_id,
            project_id=project_id,
            role_in_project=role_in_project,
        )
        await db_session.commit()

    return _grant


@pytest_asyncio.fixture
async def grant_actor_project(grant_project):
    """按**用户名**给某个项目授权（`strict_client` 迁移用 · TODO-141）。

    ⚠️ **为什么按用户名而不是 user_id**：`strict_client` 的请求方身份来自
    **JWT 的 `sub`** ⇒ ⇒ ⇒ 而 `sub` → `user_id` 的派生点在生产里是
    **`derive_user_id()`（`uuid5(NAMESPACE_DNS, username)`）**
    ⇒ ⇒ ⇒ 测试里手写 `uuid.uuid5(...)` 会**分叉出第二份派生**
    ⇒ ⇒ ⇒ 这里直接复用**生产的那一个**派生点。

    用法：`await grant_actor_project("test-designer", proj.project_id)`
    """

    async def _grant(
        username: str,
        project_id: uuid.UUID,
        role_in_project: str = "DESIGNER",
    ) -> None:
        from app.services.token_issuer import derive_user_id

        await grant_project(
            derive_user_id(username), project_id, role_in_project=role_in_project
        )

    return _grant


@pytest_asyncio.fixture
async def make_granted_project(db_session: AsyncSession, grant_actor_project):
    """造一个**已授权**的真实项目行（`strict_client` 迁移用 · TODO-320）。

    ⚠️ **为什么不能只造授权行**：`client` fixture 补授权时**连带补**
    `projects` / `users` 父行 ⇒ ⇒ ⇒ 迁到 `strict_client`（不补）后
    ⇒ ⇒ ⇒ `check_project_access_or_404` 先查**项目行** ⇒ ⇒ ⇒ 没有行
    ⇒ ⇒ ⇒ 404 `PROJECT_NOT_FOUND`（哪怕授权行在）⇒ ⇒ ⇒ 「授权了 ≠ 项目存在」。

    ⚠️ **授权挂在哪个项目上** ⇒ 必须是**这一行自己的 `project_id`**
    ⇒ ⇒ ⇒ 授权行挂在别的项目上 = 守卫仍然 404（那正是守卫要的行为）。

    用法：
    ```python
    proj = await make_granted_project()                      # 用户名默认 test-user
    proj = await make_granted_project("test-designer")       # 指定 JWT 的 sub
    await make_granted_project(project_id=some_uuid)         # 给既有 uuid 补行
    ```
    """

    async def _make(
        username: str = "test-user",
        *,
        project_id: uuid.UUID | None = None,
    ):
        from app.models.project import Project, Workspace

        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db_session.add(ws)
        await db_session.flush()
        proj = Project(
            project_id=project_id or uuid.uuid4(),
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db_session.add(proj)
        await db_session.commit()
        await grant_actor_project(username, proj.project_id)
        return proj

    return _make


@pytest.fixture(autouse=True)
def _avoid_real_db_probe(monkeypatch):
    """patch 同步 health check 为 True，避免 lifespan 触发真实连接。

    ⚠️ **必须同时 patch「消费者模块上的绑定」**（bug-2162 · 2026-11-13）：
    消费者是 `from app.db.session import check_database_async` **按值导入**的
    ⇒ 只 patch `app.db.session.check_database_async`（定义处）对它们**无效**
    ⇒ 这个守卫**曾经是个空壳** ⇒ 单测真的连了**开发库**（`pcs`）
    ⇒ 而 `/api/v1/health` 的探测会创建**模块级单例**的 async engine
    ⇒ 那条连接绑定在**当时那个 event loop** 上 ⇒ loop 关了引擎还在
    ⇒ **下一个文件的下一个 loop** 从池里拿到它 ⇒ asyncpg 报
    「Future attached to a different loop」⇒ **别人的用例红**
    （实测：`tests/api/v1/test_ws_notifications.py::test_ws_accepts_a_valid_token`）。

    ⇒ 现在把**已知的消费者**一起 patch：
    `app.api.v1.health`（`/health` 端点）与 `app.workers.cia_tasks`。
    ⚠️ 新增消费者时**必须**在这里补一行 —— 否则守卫又变空壳。
    """
    import app.db.session as db_session

    async def fake_async() -> bool:
        return True

    monkeypatch.setattr(db_session, "check_database", lambda: True, raising=True)
    monkeypatch.setattr(db_session, "check_database_async", fake_async, raising=True)

    # ⚠️ 消费者侧（按值导入的那一份）—— 见上面 docstring 的「空壳」说明。
    import app.api.v1.health as health_module
    import app.workers.cia_tasks as cia_tasks_module

    monkeypatch.setattr(health_module, "check_database_async", fake_async, raising=True)
    monkeypatch.setattr(
        cia_tasks_module, "check_database_async", fake_async, raising=True
    )
    yield


# ---------------------------------------------------------------------------
# 默认车道的**隔离性**（P10-F · F2-T5 · 评审期间新发现）
# ---------------------------------------------------------------------------


def lane_is_active() -> bool:
    """当前是不是「车道」（PG / E2E）—— 判据 = 车道脚本导出的环境变量。

    ⚠️ **为什么要有这个判据**（P10-F · 整支评审 I1/I2）：根 `conftest.py`
    的隔离 fixture 是 **autouse** ⇒ ⇒ 它对 `pytest -m pg` / `-m e2e`
    **同样生效** ⇒ ⇒ 车道自带隔离 schema，却会被这层盖掉 ⇒ ⇒
    ① 车道里任何走 `get_engine()` 的路径**静默指向 SQLite**（假绿）；
    ② 依赖真 Redis 的用例在**所有**车道都被跳过（覆盖全丢）。

    ⇒ ⇒ 判据是**车道脚本自己导出的**环境变量（`scripts/pytest_pg.sh`
    ⇒ ⇒ `export PCS_TEST_LANE=1` ⇒ ⇒ E2E 车道 exec 进它 ⇒ ⇒ 一处生效）。
    """
    return bool(os.environ.get("PCS_TEST_LANE"))


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """两条规则，都在**收集期**落地（一处 ⇒ ⇒ 新增用例自动适用）：

    ① **依赖真 Redis 的用例 ⇒ 自动标 `pg`**（TODO-165）
    ② **默认车道不跑 `pg` 用例** ⇒ ⇒ 默认车道**零连真 PG**（TODO-164 残留）

    ⚠️ **为什么要有 ②**（F4-PRE · 2026-11-23 实测）：
    `pg` 标记的用例**平时也会被默认车道收集并执行**（`addopts` 只排除
    `visual`）⇒ ⇒ 而它们的 `_pg_url()` 读 `DATABASE_URL` / `.env`
    ⇒ ⇒ 那是**开发库 `pcs`** ⇒ ⇒ 于是默认车道会在开发库里
    **建隔离 schema + 跑整条 alembic 链**（**DDL 写**！）⇒ ⇒
    「默认车道绝不碰开发库」**并没有真的成立**。

    ⇒ ⇒ 现在：**`pg` 标记的用例只在车道里跑**（判据 = `PCS_TEST_LANE`）
    ⇒ ⇒ 默认车道把它们**整批 skip** ⇒ ⇒ 开发库零触碰。
    ⚠️ **车道里不许 skip**（`scripts/pytest_pg.sh` 的 fail-closed ③）
    ⇒ ⇒ 「跑没跑」由车道的闸门保证，不靠这里。
    """
    # ① **依赖真 Redis 的用例 ⇒ 自动标 `pg`**（F4-PRE · TODO-165）
    #    ⚠️ **为什么自动标**：依赖真 Redis 语义的用例（编辑锁 TTL/续期 ·
    #    跨进程 pub/sub）在默认车道**测不了**（Redis 被隔离成不可路由端口）
    #    ⇒ ⇒ 只能去 PG 车道 ⇒ ⇒ **手写 `@pytest.mark.pg` 会漏**
    #    ⇒ ⇒ 判据 = **用例是否请求 `real_redis` fixture** ⇒ ⇒ 一处生效。
    for item in items:
        if "real_redis" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.pg)

    if lane_is_active():
        return
    skip_pg = pytest.mark.skip(
        reason="pg 专属用例 ⇒ 只能经 scripts/pytest_pg.sh 跑"
        "（默认车道绝不碰真 PG）"
    )
    for item in items:
        if item.get_closest_marker("pg"):
            item.add_marker(skip_pg)


def apply_default_lane_isolation() -> None:
    """把「默认车道」的外部依赖改成**碰不到真资源**的状态。

    ⚠️ **只在默认车道做**（车道自带隔离 ⇒ ⇒ 不该被这层覆盖）。
    """
    if lane_is_active():
        return

    import app.db.session as db_session
    from app.core.config import get_settings

    # ⚠️ **不可路由端口** ⇒ ⇒ 「连了就炸」比「查到了再判」更硬
    get_settings().redis_url = "redis://127.0.0.1:1/0"

    # ① 同步引擎 ⇒ SQLite（**内存**）⇒ ⇒ `get_engine()` 只被
    # `check_database()` 用（`SELECT 1`）⇒ ⇒ 不需要建表。
    prev = db_session._sync_engine
    if prev is None or not str(prev.url).startswith("sqlite"):
        db_session._sync_engine = create_engine("sqlite:///:memory:")
        # ⚠️ **把上一个引擎 dispose 掉**（评审 M6）—— 否则每个用例新建一个
        # ⇒ ⇒ 上一个的连接池一直挂着（整轮 5835 个用例 ⇒ 5835 个引擎）。
        if prev is not None:
            prev.dispose()


@pytest.fixture(autouse=True)
def _isolate_default_lane():
    """默认车道**绝不碰开发库 / 真 Redis** ⇒ ⇒ 同步引擎单例 + Redis URL 全改。

    ⚠️ **为什么必须**（2026-11-17 实测）：跑默认车道时，进程 socket 里挂着
    **127.0.0.1:5432**（开发库 `pcs`）与 **127.0.0.1:6379**（真 Redis）
    的连接 ⇒ ⇒ 违反 `CLAUDE.md` 的「**单测车道绝不碰开发库**」
    ⇒ ⇒ 而且整轮跑到 22% **挂死 33 分钟**。

    ⚠️ **同步引擎单例**（`app/db/session.py::_sync_engine`）必须改 ——
    ⇒ ⇒ 它按 `settings.database_url` 建 ⇒ ⇒ 那是**开发库** ⇒ ⇒
    ⇒（今天 `get_engine()` 只被 `check_database()` 用 ⇒ ⇒ 它是
    ⇒ ⇒**未来泄漏点** ⇒ ⇒ 现在就堵住）。

    ⚠️ **两个 async 单例**（`_async_engine` / `_async_session_factory`）
    ⇒ ⇒ **本批不改** ⇒ ⇒ 理由：它们被**跨事件循环**使用（session 级 fixture
    ⇒ ⇒ 建出来的连接绑定在**第一个** loop ⇒ ⇒ 函数级用例用它 ⇒ ⇒
    ⇒ 「attached to a different loop」（bug-2162 同一形状）⇒ ⇒
    ⇒ ⇒ **改它比不改更危险** ⇒ ⇒ 改走「让**每条路径**都不去碰它」的路子
    ⇒ ⇒ （`check_database_async` 已被 patch · RBAC 审计在 pytest 下早退
    ⇒ ⇒ · WS 那条路依赖真 Redis ⇒ ⇒ 默认车道**跳过**它 ⇒ ⇒ TODO-165）。

    ⚠️ **每个用例都重申一遍** —— `app/db/session.py::dispose_sync_engine()`
    会把单例置回 `None` ⇒ ⇒ 只在会话开始设一次 ⇒ ⇒ 后面那些用例又**裸奔**了
    ⇒ ⇒ ⇒ 函数级 autouse ⇒ ⇒ 每次都重新断言。

    ⚠️ **只作用于默认车道**（判据在 `apply_default_lane_isolation` 里）
    ⇒ ⇒ 车道自带隔离 schema ⇒ ⇒ 不该被这层盖掉（评审 I1/I2）。
    """
    apply_default_lane_isolation()

    yield


@pytest.fixture(autouse=True)
def _clear_rbac_rate_limits():
    """F-P3-001 #5: 每测试清空 RBAC 拒绝限流窗口（模块级全局, 防跨测试 429 污染）。"""
    from app.services._sliding_window_rate_limit import clear_all_rate_limits

    clear_all_rate_limits()
    yield
    clear_all_rate_limits()


# ---------------------------------------------------------------------------
# Task 2.7.1 fixtures（P2 共享集）
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_session) -> AsyncIterator[AsyncSession]:
    """`db_session` 的 brief 命名别名。新 P2 测试统一引用此名。"""
    yield db_session


@pytest.fixture
def actor() -> uuid.UUID:
    """默认测试 actor UUID。"""
    return uuid.uuid4()


@pytest.fixture
def pc_actor() -> uuid.UUID:
    """PROCESS_CONTROLLER 角色 UUID。"""
    return uuid.uuid4()


@pytest.fixture
def designer_actor() -> uuid.UUID:
    """DESIGNER 角色 UUID。"""
    return uuid.uuid4()


@pytest_asyncio.fixture
async def make_user(db):
    """用户工厂：`await make_user("zhang", ["REVIEWER"])` → user_id。

    P9A C1b 起需要**真的落一行 users**：通知的 `recipient_id` 有指向
    `users.user_id` 的外键，而收件人解析（`notification_recipients`）要读
    `users.roles` 与 `users.status`。
    """

    async def _make(username: str, roles: list[str], status: str = "ACTIVE") -> uuid.UUID:
        from app.models.project import User

        u = User(username=username, display_name=username, roles=roles, status=status)
        db.add(u)
        await db.flush()
        return u.user_id

    return _make


@pytest_asyncio.fixture
async def make_asset(db):
    """资产工厂：创建 ConfigAsset + v1 ConfigVersion 并 link。

    返回单一 ``ConfigAsset``；如需 version 对象，请按 ``asset_id`` 查询：

        asset = await make_asset()
        version = (await db.execute(
            select(ConfigVersion).where(ConfigVersion.asset_id == asset.asset_id)
        )).scalar_one()

    说明（与 brief 不同的两处）：

    - ``asset.current_version`` 是 ``String(50)`` 列，非 FK 关系
      （P1 SUP-001 §2.1 锁定），写入 ``version_code`` 字符串。
    - ``ConfigVersion`` 没有 ``formula_version`` 列，因此不传。
    """

    async def _make(
        *,
        status: str = ConfigStatus.DRAFT.value,
        category: str = "CATEGORY_2",
        name: str | None = None,
    ) -> ConfigAsset:
        asset = ConfigAsset(
            category=category,
            name=name or f"asset-{uuid.uuid4()}",
            current_version="v1",
            status=status,
        )
        db.add(asset)
        await db.flush()
        version = ConfigVersion(
            asset_id=asset.asset_id,
            version_code="v1",
            content_json={},
            status=status,
        )
        db.add(version)
        await db.flush()
        # 链接 via string column（schema 真实结构，非 FK）
        asset.current_version = version.version_code
        await db.flush()
        return asset

    return _make


async def _latest_version(db: AsyncSession, asset_id: uuid.UUID) -> ConfigVersion:
    """返回 asset 的最新 ConfigVersion（按 version_code 字典序）。"""
    result = await db.execute(
        select(ConfigVersion)
        .where(ConfigVersion.asset_id == asset_id)
        .order_by(ConfigVersion.version_code.desc())
    )
    return result.scalars().first()


@pytest_asyncio.fixture
async def sample_draft_asset(db, make_asset) -> ConfigAsset:
    return await make_asset(status=ConfigStatus.DRAFT.value)


@pytest_asyncio.fixture
async def sample_pending_asset(db, make_asset) -> ConfigAsset:
    return await make_asset(status=ConfigStatus.PENDING.value)


@pytest_asyncio.fixture
async def sample_pending_asset_c3(db, make_asset) -> ConfigAsset:
    return await make_asset(status=ConfigStatus.PENDING.value, category="CATEGORY_3")


@pytest_asyncio.fixture
async def sample_approved_formula_asset(db, make_asset) -> ConfigAsset:
    """公式资产 APPROVED + unit_tests 全通过。"""
    asset = await make_asset(status=ConfigStatus.APPROVED.value, category="CATEGORY_2")
    version = await _latest_version(db, asset.asset_id)
    version.content_json = {
        "expression": "a + b",
        "parameters_json": {"parameters": [{"name": "a"}, {"name": "b"}]},
        "unit_tests_json": {
            "unit_tests": [
                {"params": {"a": 1, "b": 2}, "expected": 3, "tolerance": 0.01}
            ]
        },
    }
    await db.flush()
    return asset


@pytest_asyncio.fixture
async def sample_approved_formula_with_preconditions(db, make_asset) -> ConfigAsset:
    """公式资产 APPROVED + preconditions 通过 + unit_tests 通过（TODO-031）。"""
    asset = await make_asset(status=ConfigStatus.APPROVED.value, category="CATEGORY_2")
    version = await _latest_version(db, asset.asset_id)
    version.content_json = {
        "expression": "a + b",
        "parameters_json": {
            "parameters": [{"name": "a", "default": 1.0}, {"name": "b", "default": 2.0}]
        },
        "unit_tests_json": {
            "unit_tests": [
                {"params": {"a": 1, "b": 2}, "expected": 3, "tolerance": 0.01}
            ]
        },
        "preconditions": [
            {"id": "PC-001", "target": "params.a", "expression": "value > 0"}
        ],
    }
    await db.flush()
    return asset


@pytest_asyncio.fixture
async def sample_approved_formula_failing_precondition(db, make_asset) -> ConfigAsset:
    """公式资产 APPROVED + unit_tests 通过但 precondition 违规（TODO-031）。"""
    asset = await make_asset(status=ConfigStatus.APPROVED.value, category="CATEGORY_2")
    version = await _latest_version(db, asset.asset_id)
    version.content_json = {
        "expression": "a + b",
        "parameters_json": {
            "parameters": [{"name": "a", "default": 1.0}, {"name": "b", "default": 2.0}]
        },
        "unit_tests_json": {
            "unit_tests": [
                {"params": {"a": 1, "b": 2}, "expected": 3, "tolerance": 0.01}
            ]
        },
        "preconditions": [
            {"id": "PC-001", "target": "params.a", "expression": "value > 100"}
        ],
    }
    await db.flush()
    return asset


@pytest_asyncio.fixture
async def sample_approved_formula_with_failing_test(db, make_asset) -> ConfigAsset:
    """公式资产 APPROVED + unit_tests 含一条失败。"""
    asset = await make_asset(status=ConfigStatus.APPROVED.value, category="CATEGORY_2")
    version = await _latest_version(db, asset.asset_id)
    version.content_json = {
        "expression": "a + b",
        "parameters_json": {"parameters": [{"name": "a"}, {"name": "b"}]},
        "unit_tests_json": {
            "unit_tests": [
                {"params": {"a": 1, "b": 2}, "expected": 3, "tolerance": 0.01},  # pass
                {"params": {"a": 2, "b": 2}, "expected": 999, "tolerance": 0.01},  # fail
            ]
        },
    }
    await db.flush()
    return asset


@pytest_asyncio.fixture
async def sample_published_asset(db, make_asset) -> ConfigAsset:
    return await make_asset(status=ConfigStatus.PUBLISHED.value)


@pytest_asyncio.fixture
async def sample_two_version_asset(db, make_asset) -> ConfigAsset:
    """同一资产下两个 PUBLISHED 版本。"""
    asset = await make_asset(status=ConfigStatus.PUBLISHED.value)
    v2 = ConfigVersion(
        asset_id=asset.asset_id,
        version_code="v2",
        content_json={"new_field": 1},
        status=ConfigStatus.PUBLISHED.value,
    )
    db.add(v2)
    await db.flush()
    return asset


@pytest_asyncio.fixture
async def sample_sequence(db) -> DocNoSequence:
    """DocNoSequence 样本（NumberingService 测试用）。"""
    seq = DocNoSequence(
        project_id=uuid.uuid4(),
        template_id=uuid.uuid4(),
        scope_key="scope_A",
        current_value=0,
    )
    db.add(seq)
    await db.flush()
    return seq


@pytest.fixture
def sample_user_token() -> str:
    """默认 USER token（DESIGNER 角色；P1 用 mock_auth 解码）。"""
    return create_access_token(subject="test-user", role="DESIGNER")


@pytest.fixture
def sample_pc_token() -> str:
    """PROCESS_CONTROLLER 角色 token。"""
    return create_access_token(subject="test-pc", role="PROCESS_CONTROLLER")


@pytest.fixture
def sample_designer_token() -> str:
    """DESIGNER 角色 token。"""
    return create_access_token(subject="test-designer", role="DESIGNER")

# === P8 报表字体 ============================================================
#
# 字体**不入库**（用户 2026-10-09 裁决）：仓库里没有 CJK 字体文件，产物由
# `scripts/build_report_font.py` 从 OFL 可变字体现场派生。
#
# 这里**自动派生而不是 skip** —— 「本机没装字体所以跳过 PDF 测试」正是这个
# 项目最熟悉的假绿（bug-143/145/149/150/152）：绿灯测的不是出问题那层。
# 派生不出来就该红，因为真跑起来一样会红。
@pytest.fixture(scope="session")
def report_font_path() -> Path:
    """确保 REPORT_FONT_DIR 里有可用的中文字体，返回其路径。"""
    from app.core.config import get_settings

    out = Path(get_settings().report_font_dir) / "NotoSansSC-Regular.ttf"
    if not out.exists():
        import subprocess

        r = subprocess.run(
            [sys.executable, "scripts/build_report_font.py", "--out", str(out)],
            capture_output=True, text=True,
        )
        if r.returncode != 0 or not out.exists():
            pytest.fail(
                "中文字体派生失败，PDF 渲染测试无法进行（不 skip —— skip 就是假绿）：\n"
                f"{r.stdout}\n{r.stderr}"
            )
    return out


# === P8 报表字体注册表（**全局**状态，必须全仓唯一的清理点）===============
#
# `pdfmetrics` 是 reportlab 的**全局**注册表，任何渲染过 PDF 的测试都会往里
# 写字体。清理逻辑若放在单个测试模块里，就只能看见「自己注册过的」——
# 别的模块（Golden 测试）先注册了同名字体，本模块的快照里它已经存在，
# 于是不会被清掉。后果：`_missing_glyphs` 读到的是上一个测试留下的字体，
# 字形覆盖判定跟着错（实测会红两条字体守卫测试）。
#
# 故放 conftest 且 autouse：每个测试都从干净的注册表开始。
@pytest.fixture(autouse=True)
def _reset_report_font_registry(request):
    """快照-还原 reportlab 的字体注册表 + 本仓的已注册缓存。

    两个状态都要清：只清 `_REGISTERED` 会让 `pdfmetrics` 里的旧字体
    命中缓存、`getFont` **根本不重新校验字形**；只清 `pdfmetrics` 则
    本仓缓存会让 `_register_font` 直接短路返回。
    """
    if "report" not in str(request.node.fspath).replace("\\", "/"):
        yield                      # 只对报表相关测试生效，避免拖慢全仓
        return
    from app.services.report import renderer_pdf

    before = set(renderer_pdf.pdfmetrics._fonts)
    renderer_pdf._REGISTERED.clear()
    yield
    for name in set(renderer_pdf.pdfmetrics._fonts) - before:
        renderer_pdf._unregister_font(name)
    renderer_pdf._REGISTERED.clear()


def pytest_addoption(parser):
    """Golden 基线重生成开关。

    ⚠️ **必须定义在 rootdir 的 conftest**，不能放在 `test_golden.py` 里 ——
    pytest 在收集开始前解析命令行选项，那时测试模块尚未 import，
    模块内的 `pytest_addoption` 不会被注册（报
    `ValueError: no option named '--update-golden'`）。

    用法：改了报表字段后
        pytest tests/services/report/test_golden.py --update-golden
    并**逐条看 diff** —— 不看就重新生成等于把回归固化成基线。
    """
    parser.addoption(
        "--update-golden", action="store_true", default=False,
        help="重新生成 Golden 基线。改过报表字段后用；务必逐条看 diff")
