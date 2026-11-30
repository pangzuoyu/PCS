"""迁移「遗留账号」（`user_id` ≠ 派生值）⇒ ⇒ 授权与审计都转到派生 id。

## 为什么需要这个脚本

`ensure_user_row` / `issue_tokens` 现在**只认派生 id**
（`uuid5(NAMESPACE_DNS, username)`）⇒ ⇒ 若某个用户名被一条
**`user_id` 与派生值不同**的**遗留行**占着（`users.username` 唯一 ⇒
派生 id 与遗留 id **不能并存**）⇒ ⇒ 建行会撞唯一约束 ⇒ ⇒
显式 409 `USER_ID_CONFLICT` ⇒ ⇒ ⇒ 那个用户**处处 404**。

⇒ ⇒ 本脚本把遗留行的身份与**全部引用**转到派生 id ⇒ ⇒ 之后登录即生效。

## ⚠️ 为什么**迁完不留遗留行**（而不是改名了事）

`CLAUDE.md` 的发布前检查有一条闸：

    SELECT count(*) FROM users WHERE user_id <> uuid5_derived(username) = 0

⇒ ⇒ 若把遗留行改名成 `legacy:alice` 留在表里 ⇒ ⇒ **闸永远不绿**
⇒ ⇒ ⇒ 所以本脚本**最后删掉遗留行**（引用已全部转走 ⇒ ⇒ 删得掉）。

## 三步（顺序不能错 —— 唯一约束 + FK）

1. **让出 username**：`users.username` 唯一 ⇒ ⇒ 派生 id 的行建不出来
   ⇒ ⇒ 先把遗留行改成 `legacy:<原名>`（临时占位，**最后随行一起删**）。
2. **建派生 id 的行**：身份字段（`display_name` / `email` / `department` /
   `roles` / `ad_groups` / `status` / `last_login_at` / `token_version`）
   **从遗留行复制** ⇒ ⇒ 这**是同一个人** ⇒ ⇒ 不丢角色
   （`ensure_user_row` 建行写 `roles=[]`，那是给**新**用户的 ⇒ 这里不适用）。
3. **把引用全部改指派生 id**，然后**删掉遗留行**。

## 引用列：机械推导 **+ 显式登记**（P10-C · TODO-210 · 评审 #5）

判据 = ① 列有 FK 指向 `users.user_id`　**或**　② 列名含 `user_id`
（`actor_user_id` / `user_id`）⇒ ⇒ 实测 9 列：

    ai_audit_log.user_id · audit_logs.user_id · data_lineage.actor_user_id
    cost_correlations.created_by · notifications.recipient_id
    project_calculation_standard_profiles.approved_by
    user_projects.user_id / granted_by / revoked_by

⚠️ **但机械判据有盲区**（评审 #5）：本仓有一批**无 FK**（⇒ ⇒ 机械判据看不见）
**且列名不含 `user_id`** 的用户引用列 —— `TimestampMixin.created_by`（几乎每张
业务表都有）· `RecordMixin.obsoleted_by / reversal_requested_by /
reversal_approved_by` · `workspaces.owner_id` · `record_comments.author_id`
· `equipment_deletion_audit.deleted_by` · `deliverables.customer_approval_proxy_by`
· `sim_imports.committed_by` · `streams.checked_by / last_changed_by`
· `equipment_list` / `customer_approval_attachments.uploaded_by` 等。

⇒ ⇒ 所以**列名级**显式登记一份（`USER_ID_COLUMN_NAMES`）⇒ ⇒ 机械判据 **并上** 它。

## ⚠️ **两份清单必须分开**（评审 #5 的核心）

- **改指清单**（`remap_targets()`）= 机械判据 ∪ 显式登记 ⇒ ⇒ 决定**哪些列被改指**；
- **残留扫描清单**（`audit_targets()`）= **规则**推导（UUID 型 ∧ 列名以 `_by` /
  `_id` 结尾）⇒ ⇒ **不依赖**上面那份清单 ⇒ ⇒ ⇒ **登记漏了一列 ⇒ ⇒ 残留扫描
  看得见 ⇒ ⇒ ⇒ 迁移**中止**（而不是删行后留下悬空引用）**。

⇒ ⇒ **失败方向被翻过来了**：漏登记 ⇒ ⇒ 「响亮地停」而不是「静默丢数据」。

用法：

    cd pcs-backend
    uv run python scripts/migrate_legacy_user_ids.py --dry-run
    uv run python scripts/migrate_legacy_user_ids.py

⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import select, update  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import get_async_session_factory  # noqa: E402
from app.models.project import User, UserProject  # noqa: E402
from app.services.token_issuer import derive_user_id  # noqa: E402

#: 遗留行让出 username 时的**临时前缀**（**最后随行一起删** ⇒ 不留痕）。
LEGACY_USERNAME_PREFIX = "legacy:"

#: 身份字段：**从遗留行复制到派生行**（同一个人 ⇒ 不丢身份）。
#: ⚠️ **唯一来源**（评审 #29）—— 派生行**按这份清单**建 ⇒ ⇒ 不会再手抄第二份。
IDENTITY_FIELDS = (
    "display_name",
    "email",
    "department",
    "roles",
    "ad_groups",
    "status",
    "last_login_at",
    "token_version",
)

#: JSONB 列（拷贝时要 `list()` —— 免得两个行共享同一个 list 对象）。
IDENTITY_JSON_FIELDS = frozenset({"roles", "ad_groups"})

#: **显式登记**的「用户 id 列」（**无 FK** ⇒ ⇒ 机械判据看不见 ⇒ ⇒ 必须手写）。
#:
#: ⚠️ **列名级**登记（不是 `(表, 列)` 对）—— 本仓这些名字**恒指用户 id**
#: （`created_by` / `owner_id` / `author_id` …）⇒ ⇒ 一处登记 ⇒ ⇒ 全表覆盖。
#: ⚠️ **只登记 UUID 型列** ⇒ ⇒ 名字列（`confirmed_by` 是「工艺室签字人」的**字符串**
#: · `loading_by` 是 VARCHAR）**不进** ⇒ ⇒ 否则会把人名当 id 改指。
USER_ID_COLUMN_NAMES = frozenset(
    {
        # —— mixin 带来的（几乎每张业务表都有）——
        "created_by",  # TimestampMixin
        "obsoleted_by",  # RecordMixin
        "reversal_requested_by",
        "reversal_approved_by",
        # —— 业务模型自己的 ——
        "actor_id",
        "approved_by",
        "approver_id",
        "author_id",
        "checked_by",
        "committed_by",
        "customer_approval_proxy_by",
        "deleted_by",
        "executed_by",
        "human_approver_id",
        "last_changed_by",
        "owner_id",
        "rejected_by",
        "uploaded_by",
        "verified_by",
    }
)

#: **残留扫描**用的列名规则（**独立**于改指清单 ⇒ ⇒ 登记漏了也看得见）。
#:
#: 判据 = ① 列是 UUID 型 ∧ ② 列名以 `_by` / `_id` 结尾。
#: ⇒ ⇒ **⊇ 改指清单**（机械判据的 9 列 + 登记的列**全部**满足这两条）。
AUDIT_COLUMN_NAME_SUFFIXES = ("_by", "_id")


@dataclass
class LegacyUser:
    """一条待迁移的遗留行。"""

    user_id: uuid.UUID
    username: str

    @property
    def derived_user_id(self) -> uuid.UUID:
        """派生 id（**唯一**派生点 `derive_user_id` ⇒ 不另抄一份）。"""
        return derive_user_id(self.username)


@dataclass
class MigrationReport:
    """一次迁移的结果（**可回显** ⇒ 运维知道做了什么）。"""

    migrated: list[LegacyUser] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    #: (表, 列, 行数) —— 引用改指的明细
    remapped: list[tuple[str, str, int]] = field(default_factory=list)
    #: 被删掉的**重复授权行**（派生 id 已有同一项目的授权 ⇒ ⇒ 遗留那条冗余）
    deduped_grants: int = 0

    @property
    def total_remapped(self) -> int:
        return sum(n for _, _, n in self.remapped)


def _is_uuid_column(col) -> bool:
    """该列是不是 **UUID 型**（⇒ ⇒ 装的是 id，不是名字/文本）。"""
    try:
        return col.type.python_type is uuid.UUID
    except NotImplementedError:  # pragma: no cover — 极少见的自定义类型
        return False


def remap_targets() -> tuple[tuple[str, str], ...]:
    """要改指的 `(表名, 列名)` 列表 = 机械判据 **∪** 显式登记。

    机械判据 = ① 有 FK 指向 `users.user_id`　**或**　② 列名含 `user_id`
    ⚠️ **盲区**（评审 #5）⇒ ⇒ ② 之外**还要**并上 `USER_ID_COLUMN_NAMES`
    （无 FK 且列名不含 `user_id` 的用户引用列）。
    ⚠️ **`users` 表本身排除**（它的 `user_id` 是 PK ⇒ 靠**改名 + 删行**处理）。
    """
    targets: list[tuple[str, str]] = []
    for table in Base.metadata.sorted_tables:
        if table.name == "users":
            continue
        for col in table.columns:
            is_fk = any(
                fk.target_fullname == "users.user_id" for fk in col.foreign_keys
            )
            if (
                is_fk
                or "user_id" in col.name
                or col.name in USER_ID_COLUMN_NAMES
            ):
                targets.append((table.name, col.name))
    return tuple(targets)


def audit_targets() -> tuple[tuple[str, str], ...]:
    """**残留扫描**清单（**独立**于 `remap_targets()` —— 评审 #5 的核心）。

    判据 = ① 列是 UUID 型 ∧ ② 列名以 `_by` / `_id` 结尾。
    ⇒ ⇒ **⊇ 改指清单** ⇒ ⇒ ⇒ 显式登记漏了一列 ⇒ ⇒ **这里看得见**
    ⇒ ⇒ ⇒ 迁移**中止**（而不是删行后留下悬空引用）。

    ⚠️ 这份清单**故意**比改指清单宽（多出来的列绝大多数装的是**别的** id
    ⇒ ⇒ 计数恒 0 ⇒ ⇒ 无副作用）⇒ ⇒ 它的唯一职责是**兜住改指清单的盲区**。
    """
    targets: list[tuple[str, str]] = []
    for table in Base.metadata.sorted_tables:
        if table.name == "users":
            continue
        for col in table.columns:
            if not col.name.endswith(AUDIT_COLUMN_NAME_SUFFIXES):
                continue
            if _is_uuid_column(col):
                targets.append((table.name, col.name))
    return tuple(targets)


async def find_legacy_users(session: AsyncSession) -> list[LegacyUser]:
    """找出所有「`user_id` ≠ 派生值」的遗留行。

    ⚠️ **已让出 username 的行（`legacy:` 前缀）不算遗留** ⇒ ⇒ 幂等：
    跑第二遍不会把同一行再处理一次。
    """
    rows = (await session.execute(select(User))).scalars().all()
    out: list[LegacyUser] = []
    for row in rows:
        if row.username.startswith(LEGACY_USERNAME_PREFIX):
            continue
        if row.user_id != derive_user_id(row.username):
            out.append(LegacyUser(user_id=row.user_id, username=row.username))
    return out


async def _remap_references(
    session: AsyncSession, legacy: LegacyUser, derived_id: uuid.UUID
) -> list[tuple[str, str, int]]:
    """把所有引用列从遗留 id 改指派生 id ⇒ ⇒ 返回明细。"""
    detail: list[tuple[str, str, int]] = []
    for table_name, column_name in remap_targets():
        table = Base.metadata.tables[table_name]
        column = table.c[column_name]
        result = await session.execute(
            update(table)
            .where(column == legacy.user_id)
            .values({column: derived_id})
        )
        if result.rowcount:
            detail.append((table_name, column_name, result.rowcount))
    return detail


async def _remaining_references(
    session: AsyncSession, legacy_id: uuid.UUID
) -> list[tuple[str, str, int]]:
    """遗留 id 上**还剩**多少引用（⇒ ⇒ 应当为空 ⇒ ⇒ 否则不许删行）。

    ⚠️ **用 `audit_targets()`（独立清单）**，**不是** `remap_targets()`
    ⇒ ⇒ ⇒ 改指清单漏登记的列**在这里看得见** ⇒ ⇒ ⇒ 失败方向 =
    「响亮地停」而不是「静默留悬空引用」（评审 #5）。
    """
    leftovers: list[tuple[str, str, int]] = []
    for table_name, column_name in audit_targets():
        table = Base.metadata.tables[table_name]
        column = table.c[column_name]
        count = (
            await session.execute(
                select(column).where(column == legacy_id)
            )
        ).all()
        if count:
            leftovers.append((table_name, column_name, len(count)))
    return leftovers


async def _dedupe_grants(
    session: AsyncSession, legacy: LegacyUser, derived_id: uuid.UUID
) -> int:
    """**重复授权行**去重（评审 #28）—— 派生 id 已有同项目授权 ⇒ ⇒ 遗留那条冗余。

    ⚠️ **为什么必须先处理**：`user_projects` 有
    `uq_user_projects_user_project (user_id, project_id)` ⇒ ⇒ ⇒ 「派生 id 已有
    同项目授权 + 遗留 id 也有」的局面下 ⇒ ⇒ 改指那条 UPDATE **直接撞唯一约束**
    ⇒ ⇒ ⇒ 整笔迁移**硬失败**（不是优雅跳过）。
    ⇒ ⇒ ⇒ 这里先把**冗余那条**删掉 ⇒ ⇒ ⇒ 改指才不会撞约束。

    ⇒ ⇒ ⇒ 返回删掉的行数（写进 `report.deduped_grants`）。
    """
    derived_projects = {
        pid
        for (pid,) in (
            await session.execute(
                select(UserProject.project_id).where(
                    UserProject.user_id == derived_id
                )
            )
        ).all()
    }
    if not derived_projects:
        return 0
    rows = (
        await session.execute(
            select(UserProject).where(
                UserProject.user_id == legacy.user_id,
                UserProject.project_id.in_(derived_projects),
            )
        )
    ).scalars().all()
    for row in rows:
        await session.delete(row)
    if rows:
        await session.flush()
    return len(rows)


async def migrate_one(
    session: AsyncSession,
    legacy: LegacyUser,
    report: MigrationReport | None = None,
) -> tuple[bool, str]:
    """迁移一条遗留行。Returns `(是否成功, 说明)`。

    ⚠️ **顺序**（唯一约束 + FK）：
    让出 username ⇒ ⇒ 建派生行 ⇒ ⇒ 改指引用 ⇒ ⇒ 删遗留行。
    """
    derived_id = legacy.derived_user_id

    existing = await session.get(User, derived_id)
    if existing is not None:
        return False, (
            f"{legacy.username}: 派生 id {derived_id} 已有行"
            f"（username={existing.username!r}）⇒ ⇒ 形状异常 ⇒ ⇒ **不自动处理**"
        )

    row = await session.get(User, legacy.user_id)
    if row is None:  # pragma: no cover — 并发删掉了
        return False, f"{legacy.username}: 遗留行已不存在"

    # ① 让出 username（`users.username` 唯一 ⇒ ⇒ 派生行建不出来）
    temp_name = f"{LEGACY_USERNAME_PREFIX}{legacy.username}"
    clash = (
        await session.execute(select(User).where(User.username == temp_name))
    ).scalar_one_or_none()
    if clash is not None:
        return False, (
            f"{legacy.username}: 临时名 {temp_name!r} 已被占用 ⇒ ⇒ **不自动处理**"
        )

    # ② 让出 username（`users.username` 唯一 ⇒ ⇒ 派生行建不出来）
    row.username = temp_name

    # ③ 建派生 id 的行（身份字段从遗留行复制 ⇒ ⇒ 同一个人）
    #    ⚠️ **按 `IDENTITY_FIELDS` 这份唯一清单建**（评审 #29）⇒ ⇒ 不再手抄第二份
    #    ⇒ ⇒ ⇒ 将来给 User 加列只改清单一处 ⇒ ⇒ ⇒ 不会静默丢身份字段。
    identity = {
        name: (
            list(getattr(row, name) or [])
            if name in IDENTITY_JSON_FIELDS
            else getattr(row, name)
        )
        for name in IDENTITY_FIELDS
    }
    new_row = User(
        user_id=derived_id,
        username=legacy.username,
        **identity,
    )
    session.add(new_row)
    await session.flush()

    # ④ 重复授权行去重（评审 #28）—— **必须在改指之前**
    #    ⇒ 否则「派生 id 已有同项目授权」的局面下改指会撞
    #    `uq_user_projects_user_project` ⇒ ⇒ ⇒ 整笔迁移硬失败。
    deduped = await _dedupe_grants(session, legacy, derived_id)
    if report is not None:
        report.deduped_grants += deduped

    # ⑤ 引用改指
    detail = await _remap_references(session, legacy, derived_id)
    # ⚠️ **报告里的「改指明细」也要填**（评审 #29）—— 否则 `report.remapped`
    # ⇒ ⇒ ⇒ 恒为空 ⇒ ⇒ ⇒ 报告说「改指 0 行」⇒ ⇒ ⇒ ⇒ 而实际改了十几行
    if report is not None:
        report.remapped.extend(detail)

    # ⚠️ **残留引用** ⇒ ⇒ 不许删行（否则 FK 悬空 ⇒ ⇒ PG 会拒 / SQLite 会静默）
    #    ⚠️ 扫描用**独立**清单（`audit_targets()`）⇒ ⇒ ⇒ 改指漏登记的列
    #    **在这里看得见** ⇒ ⇒ ⇒ 失败方向 =「响亮地停」而不是「静默留悬空」。
    leftovers = await _remaining_references(session, legacy.user_id)
    if leftovers:
        raise RuntimeError(
            f"{legacy.username}: 遗留 id {legacy.user_id} 上仍有引用 {leftovers}"
            f" ⇒ ⇒ **拒绝删行**（否则引用悬空）"
            f" ⇒ ⇒ 若这些列不在改指清单里 ⇒ ⇒ 请把它们加进"
            f" `USER_ID_COLUMN_NAMES` 再重跑"
        )

    # ⑥ 删掉遗留行（引用已全部转走 ⇒ ⇒ 删得掉 ⇒ ⇒ 发布闸才绿）
    await session.delete(row)
    await session.flush()
    return True, (
        f"{legacy.username}: {legacy.user_id} → {derived_id}"
        f"（改指 {sum(n for _, _, n in detail)} 行"
        + (f" · 去重授权 {deduped} 行" if deduped else "")
        + "）"
    )


async def run_migration(
    session: AsyncSession, *, dry_run: bool = False
) -> MigrationReport:
    """扫全表 ⇒ ⇒ 逐条迁移 ⇒ ⇒ 返回报告（**唯一的实现**）。"""
    report = MigrationReport()
    for legacy in await find_legacy_users(session):
        if dry_run:
            report.skipped.append(
                (legacy.username, f"将迁移 {legacy.user_id} → {legacy.derived_user_id}")
            )
            continue
        ok, message = await migrate_one(session, legacy, report)
        if ok:
            report.migrated.append(legacy)
            print(f"[OK] {message}")
        else:
            report.skipped.append((legacy.username, message))
            print(f"[SKIP] {message}", file=sys.stderr)
    return report


def _write_mapping(report: MigrationReport, path: Path) -> None:
    """把「旧 id → 新 id」映射**落盘**（评审 #12 · 第三条）。

    ⚠️ **为什么**：迁移**删掉**遗留行 ⇒ ⇒ ⇒ 旧 id **再也无法从库里读出**
    ⇒ ⇒ ⇒ 万一某列漏改（悬空引用）⇒ ⇒ ⇒ **没有映射表就不可修**
    ⇒ ⇒ ⇒ 映射必须**留在磁盘上**。

    ⚠️ 默认落 `.tmp/`（**已 gitignore**）⇒ ⇒ 不会误进仓库 ⇒ ⇒ 但**别删它**。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write("# legacy_user_id\tderived_user_id\tusername\n")
        for legacy in report.migrated:
            fh.write(f"{legacy.user_id}\t{legacy.derived_user_id}\t{legacy.username}\n")


async def _run(args: argparse.Namespace) -> int:
    factory = get_async_session_factory()
    async with factory() as session:
        legacy_users = await find_legacy_users(session)
        if not legacy_users:
            print("[OK] 没有遗留账号（user_id 全部等于派生值）⇒ ⇒ 无需迁移")
            return 0

        print(f"发现 {len(legacy_users)} 条遗留账号：")
        for legacy in legacy_users:
            print(
                f"  - {legacy.username}: {legacy.user_id} → {legacy.derived_user_id}"
            )
        if args.dry_run:
            print("[DRY-RUN] 未写库")
            return 0

        report = await run_migration(session)

        # ⚠️ **复核在 commit 之前**（评审 #8）—— 同一事务内看得见未提交的改动
        #    ⇒ ⇒ ⇒ 不一致就**真回滚**（commit 之后的 rollback 是**空操作**
        #    ⇒ ⇒ ⇒ 运维读到的「已回滚」是假的）。
        remaining = await find_legacy_users(session)
        if remaining:
            print(
                f"[ERROR] 迁移后仍有 {len(remaining)} 条遗留账号 ⇒ ⇒ "
                f"**未提交 ⇒ 已回滚**（数据库回到迁移前）",
                file=sys.stderr,
            )
            for item in remaining:
                print(f"  - {item.username}（{item.user_id}）", file=sys.stderr)
            print(
                "  ⇒ ⇒ 这些账号**没能迁移**（见上面的 [SKIP] 行）⇒ ⇒ "
                "先处理它们再重跑（脚本幂等）",
                file=sys.stderr,
            )
            await session.rollback()
            return 1

        # ✅ 复核通过 ⇒ ⇒ 才提交（⇒ ⇒ 「回滚」这句话从此为真）
        await session.commit()

        _write_mapping(report, args.mapping_out)
        print(
            f"[OK] 迁移完成 ⇒ ⇒ 遗留账号行数 = 0"
            f"（已迁 {len(report.migrated)} 条 · 跳过 {len(report.skipped)} 条"
            f" · 去重授权 {report.deduped_grants} 行）"
        )
        print(f"     旧→新 id 映射已写：{args.mapping_out}")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="把遗留账号（user_id ≠ 派生值）的身份与引用转到派生 id。",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="只列出将要迁移的行，不写库"
    )
    parser.add_argument(
        "--mapping-out",
        type=Path,
        default=_BACKEND_ROOT / ".tmp" / "legacy_user_id_mapping.tsv",
        help="旧→新 user_id 映射的落盘路径（**默认在 .tmp/（已 gitignore）**）",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 迁移失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
