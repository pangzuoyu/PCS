"""「遗留账号迁移」脚本的守卫（TODO-137 · P10-C · T0-4）。

## 为什么要有这个脚本

`ensure_user_row` / `issue_tokens` **只认派生 id**
（`uuid5(NAMESPACE_DNS, username)`）⇒ ⇒ 若某个用户名被一条
**`user_id` 与派生值不同**的遗留行占着 ⇒ ⇒ 建行撞唯一约束 ⇒ ⇒
显式 409 `USER_ID_CONFLICT` ⇒ ⇒ ⇒ 那个用户**处处 404**。

## 本文件断什么

1. **引用列清单**是从 ORM metadata **推导**的 ⇒ ⇒ 覆盖全部 FK→`users.user_id`
   与列名含 `user_id` 的列 ⇒ ⇒ **漏一列 ⇒ ⇒ 授权/审计留在遗留 id 上**
2. **迁移本体**：身份字段复制 · 引用全部改指 · **遗留行被删**
   （⇒ ⇒ `CLAUDE.md` 的发布闸「遗留账号行数 = 0」才绿）
3. **幂等**：跑第二遍 ⇒ ⇒ 无事可做
4. **重复授权**：派生 id 已有同项目授权 ⇒ ⇒ 不撞唯一约束
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.db.base import Base
from app.models.equipment import EquipmentDeletionAudit
from app.models.project import Project, User, UserProject, Workspace
from app.models.record_comment import RecordComment
from app.models.system import AuditLog
from app.services.token_issuer import derive_user_id

#: 迁移脚本（`scripts/` 是**命名空间包** ⇒ ⇒ 可直接 import —— 与
#: `tests/scripts/test_seed_e2e_flows.py` 同一约定）
from scripts.migrate_legacy_user_ids import (  # noqa: E402
    LEGACY_USERNAME_PREFIX,
    LegacyUser,
    audit_targets,
    find_legacy_users,
    migrate_one,
    remap_targets,
    run_migration,
)

# ---------------------------------------------------------------------------
# 造数据
# ---------------------------------------------------------------------------


async def _mk_legacy_user(session, username: str = "alice") -> User:
    """造一条**遗留**用户行（`user_id` ≠ 派生值）。"""
    row = User(
        user_id=uuid.uuid4(),  # ← **不是**派生值 ⇒ ⇒ 遗留
        username=username,
        display_name="遗留用户",
        email="legacy@example.com",
        department="工艺",
        roles=["DESIGNER", "CHECKER"],
        ad_groups=["g1"],
        status="ACTIVE",
        token_version=3,
    )
    session.add(row)
    await session.flush()
    return row


async def _mk_project(session) -> Project:
    proj = Project(
        project_no=f"R137-{uuid.uuid4().hex[:8]}",
        project_name="遗留迁移",
        owner_company="X",
        location="X",
        project_type="CHEMICAL",
        design_phase="FEED",
        unit_system="SI",
        status="ACTIVE",
        workspace_id=uuid.uuid4(),
    )
    session.add(proj)
    await session.flush()
    return proj


# ---------------------------------------------------------------------------
# ① 引用列清单
# ---------------------------------------------------------------------------


def test_remap_targets_cover_every_user_id_column() -> None:
    """⚠️ **漏一列的后果**：那一列仍指向遗留 id ⇒ ⇒ 授权/审计**留在**遗留身份上。

    ⇒ ⇒ 清单从 **ORM metadata 推导**（不手抄 ⇒ ⇒ 不会漂）。
    """
    targets = set(remap_targets())

    # ① 已知的 9 列（⇒ ⇒ 硬钉，防推导逻辑改坏）
    expected = {
        ("ai_audit_log", "user_id"),
        ("audit_logs", "user_id"),
        ("data_lineage", "actor_user_id"),
        ("cost_correlations", "created_by"),
        ("notifications", "recipient_id"),
        ("project_calculation_standard_profiles", "approved_by"),
        ("user_projects", "user_id"),
        ("user_projects", "granted_by"),
        ("user_projects", "revoked_by"),
    }
    assert expected <= targets, f"少了这些引用列：{sorted(expected - targets)}"

    # ② `users` 表**自己**不在清单里（它的 user_id 是 PK ⇒ 靠改名 + 删行）
    assert not any(t == "users" for t, _ in targets)

    # ③ **机械覆盖**：metadata 里每一条 FK→users.user_id / 含 user_id 的列
    #    ⇒ ⇒ 都必须在清单里（推导逻辑坏了 ⇒ ⇒ 这里红）
    for table in Base.metadata.sorted_tables:
        if table.name == "users":
            continue
        for col in table.columns:
            is_fk = any(
                fk.target_fullname == "users.user_id" for fk in col.foreign_keys
            )
            if is_fk or "user_id" in col.name:
                assert (table.name, col.name) in targets, (
                    f"{table.name}.{col.name} 指向用户身份 ⇒ ⇒ 必须在改指清单里"
                )


def test_remap_targets_cover_non_fk_user_id_columns() -> None:
    """⚠️ **评审 #5**：机械判据**看不见**无 FK 的用户引用列 ⇒ ⇒ 这里钉死。

    ⇒ ⇒ `created_by`（几乎每张业务表）· `owner_id`（工作区）· `author_id`
    （留言）· `deleted_by`（删除审计）· `obsoleted_by` / `reversal_*_by`
    （记录 mixin）**都没有 FK、列名也不含 `user_id`** ⇒ ⇒ 机械判据**全漏**
    ⇒ ⇒ 漏改 ⇒ ⇒ 删掉遗留行后那些引用**悬空**（DB 不报错 ⇒ 静默丢链）。

    ⇒ ⇒ ⇒ **独立白名单**（不抄实现的判据）⇒ ⇒ 漏登记 ⇒ ⇒ 这里红。
    """
    targets = set(remap_targets())
    expected = {
        ("workspaces", "owner_id"),
        ("record_comments", "author_id"),
        ("equipment_deletion_audit", "deleted_by"),
        ("customer_approval_attachments", "uploaded_by"),
        ("sim_imports", "committed_by"),
        ("report_execution_logs", "executed_by"),
        ("deliverables", "customer_approval_proxy_by"),
        ("streams", "checked_by"),
        ("streams", "last_changed_by"),
        ("suppliers", "approved_by"),
        ("project_input_checklist", "verified_by"),
        ("config_approvals", "approver_id"),
        ("ai_audit_log", "human_approver_id"),
        ("report_definitions", "rejected_by"),
    }
    missing = expected - targets
    assert not missing, f"无 FK 的用户引用列漏登记：{sorted(missing)}"

    # ⚠️ **mixin 带来的那一族**（`created_by` 等）⇒ ⇒ 至少钉一条
    mixin_rows = [(t, c) for t, c in targets if c == "created_by"]
    assert mixin_rows, "created_by（TimestampMixin）不在改指清单里"


def test_audit_targets_superset_remap_targets() -> None:
    """⚠️ **评审 #5 的核心**：残留扫描清单**必须 ⊇** 改指清单。

    ⇒ ⇒ ⇒ 改指清单漏登记的列 ⇒ ⇒ 残留扫描**看得见** ⇒ ⇒ ⇒ 迁移**中止**
    ⇒ ⇒ ⇒ 失败方向 =「响亮地停」而不是「静默留悬空引用」。
    """
    remap = set(remap_targets())
    audit = set(audit_targets())
    assert remap <= audit, (
        f"残留扫描清单漏了这些改指列 ⇒ ⇒ ⇒ 改指漏登记 ⇒ ⇒ 悬空引用**查不出来**："
        f"{sorted(remap - audit)}"
    )
    # ⇒ ⇒ 而且审计清单**更宽**（否则「独立」只是名义上的）
    assert audit > remap, "残留扫描清单与改指清单完全相同 ⇒ ⇒ 失去兜底意义"


# ---------------------------------------------------------------------------
# ② 检测
# ---------------------------------------------------------------------------


async def test_find_legacy_users_detects_only_mismatched_ids(db_session) -> None:
    """⚠️ 判据 = **`user_id` ≠ 派生值** ⇒ ⇒ 派生 id 的行**不算**遗留。"""
    legacy = await _mk_legacy_user(db_session, "alice")
    normal = User(
        user_id=derive_user_id("bob"),
        username="bob",
        display_name="正常",
        roles=[],
        ad_groups=[],
        status="ACTIVE",
    )
    db_session.add(normal)
    await db_session.flush()

    found = await find_legacy_users(db_session)
    assert [u.user_id for u in found] == [legacy.user_id]


async def test_already_migrated_rows_are_not_detected_again(db_session) -> None:
    """⚠️ **幂等**：让出过 username 的行（`legacy:` 前缀）⇒ ⇒ 不再算遗留。"""
    db_session.add(
        User(
            user_id=uuid.uuid4(),
            username=f"{LEGACY_USERNAME_PREFIX}carol",
            display_name="已处理",
            roles=[],
            ad_groups=[],
            status="ACTIVE",
        )
    )
    await db_session.flush()
    assert await find_legacy_users(db_session) == []


# ---------------------------------------------------------------------------
# ③ 迁移本体
# ---------------------------------------------------------------------------


async def test_migration_moves_identity_and_all_references(db_session) -> None:
    """⚠️ **核心**：身份复制 · 引用全部改指 · **遗留行删掉**。"""
    legacy = await _mk_legacy_user(db_session, "alice")
    project = await _mk_project(db_session)
    derived_id = derive_user_id("alice")

    db_session.add(
        UserProject(
            user_id=legacy.user_id,
            project_id=project.project_id,
            role_in_project="DESIGNER",
            granted_by=legacy.user_id,
        )
    )
    db_session.add(
        AuditLog(user_id=legacy.user_id, action="LOGIN", resource_type="session")
    )
    await db_session.flush()

    ok, message = await migrate_one(db_session, LegacyUser(legacy.user_id, "alice"))
    assert ok, message

    # ① 派生 id 的行存在，**身份字段复制过来**（同一个人 ⇒ 不丢角色）
    new_row = await db_session.get(User, derived_id)
    assert new_row is not None
    assert new_row.username == "alice"
    assert new_row.display_name == "遗留用户"
    assert new_row.roles == ["DESIGNER", "CHECKER"]
    assert new_row.token_version == 3

    # ② **遗留行没了**（⇒ ⇒ 发布闸「遗留账号行数 = 0」才绿）
    assert await db_session.get(User, legacy.user_id) is None

    # ③ 引用全部改指
    grant = (
        await db_session.execute(
            select(UserProject).where(UserProject.project_id == project.project_id)
        )
    ).scalar_one()
    assert grant.user_id == derived_id
    assert grant.granted_by == derived_id

    audit = (
        await db_session.execute(select(AuditLog).where(AuditLog.action == "LOGIN"))
    ).scalar_one()
    assert audit.user_id == derived_id


async def test_release_gate_is_green_after_migration(db_session) -> None:
    """⚠️ `CLAUDE.md` 发布闸 = 「`user_id` ≠ 派生值」的行数 = **0**。"""
    await _mk_legacy_user(db_session, "alice")
    await db_session.flush()

    for legacy in await find_legacy_users(db_session):
        ok, message = await migrate_one(db_session, legacy)
        assert ok, message

    assert await find_legacy_users(db_session) == []


async def test_migration_is_idempotent(db_session) -> None:
    """⚠️ 跑第二遍 ⇒ ⇒ 无事可做（不重复建行、不撞唯一约束）。"""
    await _mk_legacy_user(db_session, "alice")
    await db_session.flush()

    legacy = (await find_legacy_users(db_session))[0]
    ok, _ = await migrate_one(db_session, legacy)
    assert ok
    await db_session.commit()

    assert await find_legacy_users(db_session) == []
    # 再跑一遍整个流程 ⇒ ⇒ 仍然是 0
    report = await run_migration(db_session)
    assert report.migrated == []


async def test_refuses_when_derived_row_already_exists(db_session) -> None:
    """⚠️ 形状异常（派生 id 已有行）⇒ ⇒ **不自动处理** ⇒ ⇒ 报告出来。"""
    legacy = await _mk_legacy_user(db_session, "alice")
    derived_id = derive_user_id("alice")
    db_session.add(
        User(
            user_id=derived_id,
            username="alice2",  # ← username 不同 ⇒ ⇒ 唯一约束不撞
            display_name="已存在",
            roles=[],
            ad_groups=[],
            status="ACTIVE",
        )
    )
    await db_session.flush()

    ok, message = await migrate_one(db_session, LegacyUser(legacy.user_id, "alice"))
    assert not ok
    assert "不自动处理" in message
    # 遗留行**原样保留**（没动它）
    assert await db_session.get(User, legacy.user_id) is not None


@pytest.mark.parametrize("username", ["alice", "bob", "张三"])
async def test_derived_id_uses_the_single_derivation_point(
    db_session, username: str
) -> None:
    """⚠️ 脚本**必须**用 `derive_user_id` ⇒ ⇒ 不另抄一份 uuid5。

    ⇒ ⇒ 断言迁完的行 id **逐字等于** `derive_user_id(username)`。
    """
    legacy = await _mk_legacy_user(db_session, username)
    await db_session.flush()

    ok, message = await migrate_one(db_session, LegacyUser(legacy.user_id, username))
    assert ok, message

    assert await db_session.get(User, derive_user_id(username)) is not None
    # ⇒ ⇒ 反证：脚本自己的派生结果与 `derive_user_id` 一致
    assert LegacyUser(legacy.user_id, username).derived_user_id == derive_user_id(
        username
    )


async def test_no_reference_is_left_behind_on_the_legacy_id(db_session) -> None:
    """⚠️ **残留引用检查**（脚本内置的最后一道闸）。

    ⚠️ 扫描用**独立**清单（`audit_targets()`）⇒ ⇒ ⇒ 改指漏登记的列
    **这里也看得见**（评审 #5）。
    """
    legacy = await _mk_legacy_user(db_session, "alice")
    project = await _mk_project(db_session)
    db_session.add(
        UserProject(
            user_id=legacy.user_id,
            project_id=project.project_id,
            role_in_project="DESIGNER",
        )
    )
    await db_session.flush()

    ok, _ = await migrate_one(db_session, LegacyUser(legacy.user_id, "alice"))
    assert ok

    for table_name, column_name in audit_targets():
        table = Base.metadata.tables[table_name]
        column = table.c[column_name]
        rows = (
            await db_session.execute(select(column).where(column == legacy.user_id))
        ).all()
        assert not rows, f"{table_name}.{column_name} 上还留着遗留 id 的引用"


async def test_non_fk_user_id_columns_are_remapped(db_session) -> None:
    """⚠️ **评审 #5 的端到端**：**无 FK** 的用户引用列**也要**改指。

    ⇒ ⇒ `workspaces.owner_id`（工作区属主）· `record_comments.author_id`（留言人）
    · `equipment_deletion_audit.deleted_by`（删除操作者）—— **三列都没有 FK、
    列名也不含 `user_id`** ⇒ ⇒ 机械判据**全漏** ⇒ ⇒ 漏改 ⇒ ⇒ 删掉遗留行后
    这三列**悬空**（DB 不拦 ⇒ ⇒ 静默丢授权/审计链）。

    ⇒ ⇒ ⇒ 断言：迁完这三列**都指向派生 id**。
    """
    legacy = await _mk_legacy_user(db_session, "alice")
    project = await _mk_project(db_session)
    derived_id = derive_user_id("alice")

    workspace = Workspace(
        workspace_id=uuid.uuid4(),
        workspace_type="FORMAL",
        owner_id=legacy.user_id,
        name="遗留工作区",
        status="ACTIVE",
    )
    db_session.add(workspace)
    comment = RecordComment(
        project_id=project.project_id,
        record_type="PIPING",
        record_id=uuid.uuid4(),
        body="遗留留言",
        author_id=legacy.user_id,
    )
    db_session.add(comment)
    audit = EquipmentDeletionAudit(
        equipment_id=uuid.uuid4(),
        project_id=project.project_id,
        workspace_id=workspace.workspace_id,
        equipment_tag="E-001",
        deleted_by=legacy.user_id,
        orphan_records={},
    )
    db_session.add(audit)
    await db_session.flush()

    ok, message = await migrate_one(db_session, LegacyUser(legacy.user_id, "alice"))
    assert ok, message

    await db_session.refresh(workspace)
    await db_session.refresh(comment)
    await db_session.refresh(audit)
    assert workspace.owner_id == derived_id, "workspaces.owner_id 没改指 ⇒ ⇒ 属主失联"
    assert comment.author_id == derived_id, "record_comments.author_id 没改指"
    assert audit.deleted_by == derived_id, "equipment_deletion_audit.deleted_by 没改指"


def test_identity_fields_match_the_user_model_columns() -> None:
    """⚠️ **`IDENTITY_FIELDS` 必须是「唯一清单」**（评审 #29）。

    ⇒ ⇒ ⇒ 它是「从遗留行复制到派生行」的字段表 ⇒ ⇒ ⇒ 清单漏一个字段
    ⇒ ⇒ ⇒ ⇒ 派生行**静默丢**那个身份字段 ⇒ ⇒ ⇒ ⇒ 而派生行是**此后所有登录
    ⇒ ⇒ ⇒ ⇒ 路径**用的那一条 ⇒ ⇒ ⇒ ⇒ ⇒ 丢角色 / 丢状态 ⇒ ⇒ ⇒ ⇒ 用户「登录了
    ⇒ ⇒ ⇒ ⇒ ⇒ 但什么权限都没有」⇒ ⇒ ⇒ ⇒ ⇒ 且**没有任何报错**。

    ⇒ ⇒ ⇒ 所以拿 ORM 的列**反过来钉**它 ⇒ ⇒ ⇒ 加列忘了改清单 ⇒ ⇒ ⇒ 这里红。
    """
    from app.models.project import User as UserModel
    from scripts.migrate_legacy_user_ids import IDENTITY_FIELDS

    user_columns = {col.name for col in UserModel.__table__.columns}
    # ⇒ ⇒ ⇒ `user_id` 是 PK（迁移时换值）· `username` 是唯一键（单独处理）
    expected = user_columns - {"user_id", "username"}
    assert set(IDENTITY_FIELDS) == expected, (
        f"`IDENTITY_FIELDS` 与 `users` 表的列对不上："
        f"多={sorted(set(IDENTITY_FIELDS) - expected)} 少={sorted(expected - set(IDENTITY_FIELDS))}"
    )


async def test_the_report_fills_in_the_remap_detail(db_session) -> None:
    """⚠️ **报告里的「改指明细」不能恒为空**（评审 #29）。

    ⇒ ⇒ ⇒ 否则报告说「改指 0 行」⇒ ⇒ ⇒ ⇒ 而实际改了十几行
    ⇒ ⇒ ⇒ ⇒ ⇒ 运维据此判断「没东西要迁」⇒ ⇒ ⇒ ⇒ ⇒ 悬空引用**没人管**。
    """
    from scripts.migrate_legacy_user_ids import MigrationReport

    legacy = await _mk_legacy_user(db_session, "alice")
    project = await _mk_project(db_session)
    db_session.add(
        UserProject(
            user_id=legacy.user_id,
            project_id=project.project_id,
            role_in_project="DESIGNER",
        )
    )
    await db_session.flush()

    report = MigrationReport()
    ok, message = await migrate_one(
        db_session, LegacyUser(legacy.user_id, "alice"), report=report
    )
    assert ok, message
    assert report.remapped, "改指明细是空的 ⇒ ⇒ ⇒ 报告会说「改指 0 行」"
    assert report.total_remapped >= 1
    assert ("user_projects", "user_id") in {(t, c) for t, c, _ in report.remapped}
