"""**账号停用判定**的单一判定点（P9B-4 评审 #10）。

## 这条 finding 在说什么

计划选「方案 B：**一个判定点**」的理由是「**改 status 词表要改两处**」⇒
⇒ 而实现上**判定散在三处**：

| 位置 | 查表键 | 语义 |
|---|---|---|
| `user_status_service.is_account_disabled` | `users.user_id` | 每请求（actor 层） |
| `token_issuer.issue_tokens` | `users.username` | 登录时 |
| `ad_sync`（离开 AD 的用户） | `users.username` | AD 同步 |

⇒ 三处**各自**写着 `status == UserStatus.DISABLED.value` ⇒ 改词表要改三处
⇒ 「单一判定点」的承诺**没兑现**。

## 本文件钉的三条

1. **比较只许有一处**（源码扫描）—— `== UserStatus.DISABLED` 这个**比较**
   在 `app/` 的生产代码里**只允许出现一次** ⇒ 三处调用点都走共享谓词。
   ⚠️ **写**（`user.status = UserStatus.DISABLED.value`）**不算**比较 ⇒ 不受影响。
2. **共享谓词对每个 status 取值给出唯一结论**（行为）—— 只有 `DISABLED` 判拒。
3. **两条路径的查表键不同 ⇒ 遗留行上会给出相反结论**（已知边界，登记在
   `TODOS.md` TODO-137）⇒ 显式钉住，让它**可见**而不是藏在两个实现里。
"""

from __future__ import annotations

import ast
import uuid
from pathlib import Path

import pytest

from app.core.enums import UserStatus

APP_DIR = Path(__file__).resolve().parents[2] / "app"


# ---------------------------------------------------------------------------
# 1. 比较只许有一处
# ---------------------------------------------------------------------------


def _dotted_name(node: ast.expr) -> str | None:
    """把 `a.b.c` 这样的属性链还原成字符串（不是属性链 ⇒ None）。"""
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if not isinstance(cur, ast.Name):
        return None
    parts.append(cur.id)
    return ".".join(reversed(parts))


def _is_disabled_ref(node: ast.expr) -> bool:
    """这个表达式是不是 `UserStatus.DISABLED`（或 `UserStatus.DISABLED.value`）。"""
    name = _dotted_name(node)
    if name is None:
        return False
    return name in ("UserStatus.DISABLED", "UserStatus.DISABLED.value")


def _disabled_comparison_sites() -> list[str]:
    """`app/` 生产代码里所有 `== UserStatus.DISABLED` 比较的位置（`file:line`）。"""
    sites: list[str] = []
    for path in sorted(APP_DIR.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover —— 仓库内不应有语法错误
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Compare):
                continue
            if not any(isinstance(op, ast.Eq) for op in node.ops):
                continue
            for side in (node.left, *node.comparators):
                if _is_disabled_ref(side):
                    sites.append(f"{path.relative_to(APP_DIR)}:{node.lineno}")
    return sites


def test_disabled_comparison_has_exactly_one_implementation():
    """⚠️ **「停用判定只在一处」必须是真的**（评审 #10）。

    ⇒ 三处调用点（每请求 / 登录 / AD 同步）都走**共享谓词**
    ⇒ 改 `status` 词表只改一处。
    """
    sites = _disabled_comparison_sites()
    assert len(sites) == 1, (
        f"停用判定的**比较**散在 {len(sites)} 处 ⇒ 改 status 词表要改多处：{sites}"
    )
    assert sites[0].startswith("services/user_status_service.py"), (
        f"唯一的比较点应当在 user_status_service（共享谓词），实际在 {sites[0]}"
    )


# ---------------------------------------------------------------------------
# 2. 共享谓词的行为
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (UserStatus.DISABLED.value, True),
        (UserStatus.ACTIVE.value, False),
        (None, False),
        ("", False),
        ("disabled", False),  # ⚠️ 大小写敏感 —— 词表是**大写**枚举
    ],
)
def test_shared_predicate_only_rejects_the_disabled_literal(status, expected):
    """共享谓词：只有**恰好**等于 `DISABLED` 词表的取值才判拒。"""
    from app.services.user_status_service import is_disabled_status

    assert is_disabled_status(status) is expected


def test_shared_predicate_is_used_by_the_per_request_path():
    """每请求路径（actor 层）走共享谓词。"""
    from app.services.user_status_service import is_account_disabled

    src = Path(is_account_disabled.__code__.co_filename).read_text(encoding="utf-8")
    assert "is_disabled_status" in src, "每请求路径没走共享谓词"


def test_shared_predicate_is_used_by_the_login_path():
    """登录路径走共享谓词。"""
    from app.services.token_issuer import issue_tokens

    src = Path(issue_tokens.__code__.co_filename).read_text(encoding="utf-8")
    assert "is_disabled_status" in src, "登录路径没走共享谓词"


# ---------------------------------------------------------------------------
# 3. 两条路径的**结论必须一致**（遗留行 · TODO-145 · 2026-12-13 批 2）
# ---------------------------------------------------------------------------
#
# ⚠️ **2026-12-13 前**：这里钉的是「**会分歧**」（登录拒 · 每请求放行）
# ⇒ ⇒ ⇒ 那是**已知边界**（TODO-145）⇒ ⇒ ⇒ 本批把它**对齐**了 ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 下面钉的是「**一致**」⇒ ⇒ ⇒ 两条路径的结论**必须**相同。
#
# ⚠️ **对齐的方式**：每请求路径在「按 `user_id` **查不到行**」时
# ⇒ ⇒ ⇒ **再按 `username` 兜底查一次**（token 的 `sub` 就是用户名）
# ⇒ ⇒ ⇒ ⇒ 「无行 ⇒ 放行」的 mock 边界**不变**（mock 用户没有同名行
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 仍查不到 ⇒ 仍放行）。


async def _mk_user(db, *, user_id, username, status):
    """造一行 `users`。"""
    from app.models.project import User

    db.add(
        User(
            user_id=user_id,
            username=username,
            display_name=username,
            roles=["DESIGNER"],
            ad_groups=[],
            status=status,
        )
    )
    await db.commit()


@pytest.mark.asyncio
async def test_遗留停用行_两条路径结论一致_都拒(db_session):
    """遗留行（`user_id` ≠ 派生值）且 `status=DISABLED` ⇒ **两条路径都拒**。

    - **登录路径**按 `username` 查 ⇒ **查到**那一行 ⇒ `DISABLED` ⇒ 拒；
    - **每请求路径**按派生 `user_id` 查 ⇒ **查不到** ⇒ **兜底按 `username` 查**
      ⇒ **查到**那一行 ⇒ `DISABLED` ⇒ **也拒**。

    ⇒ ⇒ ⇒ **同一个被停用的账号，不会「登录被拒、手里的 token 却还能用」**。
    """
    from app.services.token_issuer import derive_user_id
    from app.services.user_status_service import is_account_disabled

    legacy_user_id = uuid.uuid4()  # ⚠️ **不是**派生值 ⇒ 遗留行
    username = "legacy-disabled-user"
    await _mk_user(
        db_session,
        user_id=legacy_user_id,
        username=username,
        status=UserStatus.DISABLED.value,
    )

    # ① 登录路径（按 username）⇒ 查到那一行 ⇒ 判拒
    from app.models.project import User

    login_row = (
        await db_session.execute(
            User.__table__.select().where(User.__table__.c.username == username)
        )
    ).first()
    assert login_row is not None
    assert login_row.status == UserStatus.DISABLED.value

    # ② 每请求路径（按派生 user_id ⇒ 无行 ⇒ 兜底按 username ⇒ 查到 ⇒ 拒）
    derived = derive_user_id(username)
    assert derived != legacy_user_id
    assert await is_account_disabled(db_session, user_id=derived, username=username) is True


@pytest.mark.asyncio
async def test_遗留启用行_两条路径结论一致_都放行(db_session):
    """遗留行但 `status=ACTIVE` ⇒ **两条路径都放行**（对齐不能变成「一律拒」）。"""
    from app.services.token_issuer import derive_user_id
    from app.services.user_status_service import is_account_disabled

    username = "legacy-active-user"
    await _mk_user(
        db_session,
        user_id=uuid.uuid4(),
        username=username,
        status=UserStatus.ACTIVE.value,
    )
    derived = derive_user_id(username)
    assert await is_account_disabled(db_session, user_id=derived, username=username) is False


@pytest.mark.asyncio
async def test_无行且无同名行_仍放行_mock边界不变(db_session):
    """⚠️ **mock 边界不许被对齐改掉**：没有任何行 ⇒ **放行**。

    ⇒ mock 登录**不落 `users` 表**（ADR-0046 §③b）⇒ ⇒ ⇒ 判成拒 ⇒
    ⇒ ⇒ ⇒ dev / E2E 的 mock 登录**全线挂掉** ⇒ ⇒ ⇒ 这是**必须**的边界。
    """
    from app.services.user_status_service import is_account_disabled

    derived = uuid.uuid5(uuid.NAMESPACE_DNS, "mock-alice")
    assert await is_account_disabled(db_session, user_id=derived, username="mock-alice") is False


@pytest.mark.asyncio
async def test_按user_id命中时不再兜底(db_session):
    """⚠️ **按 `user_id` 查到了行 ⇒ 那行就是权威** ⇒ **不再**按 username 兜底。

    ⇒ 理由：token 里的 `user_id`（有 claim 时）是**权威身份**
    ⇒ ⇒ ⇒ 若它命中了一行 ⇒ 那一行的 `status` 就是答案
    ⇒ ⇒ ⇒ 兜底会用**另一个身份**的结论覆盖它 ⇒ ⇒ ⇒ 分叉。

    ⚠️ **造不出「同名两行」**（`users.username` **唯一**）⇒ ⇒ ⇒ 用
    「**另一个用户名**的停用行」当兜底源 ⇒ ⇒ ⇒ 若发生兜底 ⇒ 判拒
    ⇒ ⇒ ⇒ 断言放行 ⇒ ⇒ ⇒ 即证明「没兜底」。
    """
    from app.services.token_issuer import derive_user_id
    from app.services.user_status_service import is_account_disabled

    username = "authoritative-user"
    user_id = derive_user_id(username)
    await _mk_user(
        db_session,
        user_id=user_id,
        username=username,
        status=UserStatus.ACTIVE.value,
    )
    # ⇒ 另造一个**别的用户名**的停用行 ⇒ 若兜底按它查 ⇒ 会判拒
    await _mk_user(
        db_session,
        user_id=uuid.uuid4(),
        username="other-disabled-user",
        status=UserStatus.DISABLED.value,
    )
    assert (
        await is_account_disabled(
            db_session, user_id=user_id, username="other-disabled-user"
        )
        is False
    )


@pytest.mark.asyncio
async def test_每请求路径必须把用户名传给判定(db_session):
    """⚠️ **调用点必须把用户名传下去** —— 否则兜底查**永不发生**。

    ⇒ ⇒ ⇒ actor 层（`current_actor` / `current_user`）与 WS 投递复检
    ⇒ ⇒ ⇒ 都得把 token 的 `sub` 传下去 ⇒ ⇒ ⇒ 否则「对齐」只停在服务层。

    ⚠️ `current_actor` **自己**从 token 拿 `sub` ⇒ 它没有 `username` **形参**
    ⇒ ⇒ ⇒ 判据是「**调用处把 `username=` 传给了判定**」（源码级）
    ⇒ ⇒ ⇒ 而 WS 复检是**跨调用**传递 ⇒ ⇒ ⇒ 判据是「**形参存在**」。
    """
    import inspect

    from app.api.v1 import config as config_mod
    from app.api.v1 import ws as ws_mod

    # ① actor 层：源码里必须出现 `username=` ⇒ 传给 `is_account_disabled`
    actor_src = inspect.getsource(config_mod.current_actor)
    assert "username=" in actor_src, (
        "current_actor 没把用户名传给 is_account_disabled ⇒ ⇒ ⇒ 兜底查不发生"
        " ⇒ ⇒ ⇒ 「两条路径对齐」只停在服务层"
    )

    # ② WS 复检：形参存在 ⇒ 且源码里传给了判定
    params = inspect.signature(ws_mod._account_disabled_now).parameters
    assert "username" in params, (
        "_account_disabled_now 没有 `username` 形参 ⇒ ⇒ ⇒ 兜底查**传不下去**"
    )
    ws_src = inspect.getsource(ws_mod._account_disabled_now)
    assert "username=username" in ws_src, (
        "_account_disabled_now 没把 username 传给 is_account_disabled"
    )


# ---------------------------------------------------------------------------
# 4. **一条 SQL**（2026-12-13 · 批 2）
# ---------------------------------------------------------------------------
#
# ⚠️ **为什么钉它**：`is_account_disabled` 曾是「先按 `user_id` 查 ⇒ 查不到
# **再**按 `username` 查」⇒ ⇒ ⇒ **两次查询** ⇒ ⇒ ⇒ 把
# `tests/api/v1/test_deliverables_current_version.py` 的
# `test_list_endpoint_is_not_n_plus_one`（钉「`users.status` **每请求恰好 1 次**」）
# **弄红了** ⇒ ⇒ ⇒ 现在是**一条** `OR` 查询 ⇒ ⇒ ⇒ 这里把形状**钉住**
# ⇒ ⇒ ⇒ 免得有人「图省事」改回两次查（守卫会再红一次 ⇒ 浪费一轮排查）。
#
# ⚠️ **顺带钉住优先级**：`user_id` 命中的行**优先于**同名行
# ⇒ ⇒ ⇒ 「`user_id` 行权威」这条语义在单查询形状下**仍然成立**。


@pytest.mark.asyncio
async def test_判定恒为一条SQL(db_session, monkeypatch):
    """⚠️ **恒为一条** `SELECT`（不管 `user_id` 命不命中）。"""
    from sqlalchemy import event

    from app.core.enums import UserStatus
    from app.services.token_issuer import derive_user_id
    from app.services.user_status_service import is_account_disabled

    statements: list[str] = []

    def _record(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
        statements.append(statement)

    engine = db_session.get_bind()
    sync_engine = getattr(engine, "sync_engine", engine)
    event.listen(sync_engine, "before_cursor_execute", _record)
    try:
        # ① `user_id` **命中** ⇒ 仍只查一次
        await _mk_user(
            db_session,
            user_id=derive_user_id("single-sql-user"),
            username="single-sql-user",
            status=UserStatus.ACTIVE.value,
        )
        statements.clear()
        assert (
            await is_account_disabled(
                db_session,
                user_id=derive_user_id("single-sql-user"),
                username="single-sql-user",
            )
            is False
        )
        hit_count = len([s for s in statements if "FROM users" in s])

        # ② `user_id` **查不到**（遗留行形状）⇒ 兜底 ⇒ **仍只查一次**
        statements.clear()
        legacy_user_id = uuid.uuid4()  # ⚠️ **不是**派生值 ⇒ 遗留行形状
        await _mk_user(
            db_session,
            user_id=legacy_user_id,
            username="legacy-single-sql-user",
            status=UserStatus.DISABLED.value,
        )
        legacy_derived = derive_user_id("legacy-single-sql-user")
        assert legacy_derived != legacy_user_id  # ⇒ 派生值 ≠ 遗留 user_id ⇒ 走兜底
        assert (
            await is_account_disabled(
                db_session,
                user_id=legacy_derived,
                username="legacy-single-sql-user",
            )
            is True
        )
        miss_count = len([s for s in statements if "FROM users" in s])
    finally:
        event.remove(sync_engine, "before_cursor_execute", _record)

    assert hit_count == 1, f"user_id 命中时查了 {hit_count} 次 users（应 1 次）"
    assert miss_count == 1, f"兜底路径查了 {miss_count} 次 users（应 1 次）"


@pytest.mark.asyncio
async def test_单查询形状下_user_id行仍然权威(db_session):
    """`user_id` 命中的行**优先于**同名行（ORDER BY 保证）。"""
    from app.core.enums import UserStatus
    from app.services.token_issuer import derive_user_id
    from app.services.user_status_service import is_account_disabled

    username = "authoritative-single-sql"
    await _mk_user(
        db_session,
        user_id=derive_user_id(username),
        username=username,
        status=UserStatus.ACTIVE.value,
    )
    # ⇒ 另一个用户名的**停用行** ⇒ 若它被选中 ⇒ 判拒 ⇒ 断言放行即证明没选它
    await _mk_user(
        db_session,
        user_id=uuid.uuid4(),
        username="other-disabled-single-sql",
        status=UserStatus.DISABLED.value,
    )
    assert (
        await is_account_disabled(
            db_session,
            user_id=derive_user_id(username),
            username="other-disabled-single-sql",
        )
        is False
    )
