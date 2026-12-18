"""PG 车道的**真库**证据：`p10_029` 在**真 PG** 上归一存量旧值。

## 为什么需要它（**不是**「单测已经覆盖了」）

批 2 的 `bug-2413`：**PG 测试栈真的被存量旧值卡住过** ⇒ ⇒ ⇒
`pcs_pgtest` 停在 `p10_028`（里面留着旧种子写的 `version_purpose='DESIGN'`）
⇒ ⇒ ⇒ `p10_029` 的残留旧值检查**按设计** `raise RuntimeError`
⇒ ⇒ ⇒ `p10_030` 永远上不去 ⇒ ⇒ ⇒ 新表 `project_issuance_matrix_bindings` 不存在。

⇒ ⇒ ⇒ 之后 **M1（`DESIGN → ISSUED_FOR_DESIGN`）核字**（`pangzy` / 2026-12-18）
⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸** ⇒ ⇒ ⇒ **这条在真 PG 上钉住这个事实**。

⚠️ **单测（`tests/services/test_matrix_version_purpose_vocab.py`）只跑内存 SQLite**
⇒ ⇒ ⇒ 真 PG 的 `UPDATE … WHERE` + `JSONB` 列 + 事务语义 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **得在真 PG 上再跑一遍才算数**（CLAUDE.md「漂移盲区」的同族教训：
⇒ ⇒ ⇒ 单测绿 ≠ 真库跑得通）。

⚠️ **不许改 `deliverables` / `deliverable_versions` 的真数据** ⇒ ⇒ ⇒
本文件只在 `signature_matrices` 里**插一行** ⇒ ⇒ ⇒ 跑完**删掉**
⇒ ⇒ ⇒ ⇒ 迁移若误伤别的行 ⇒ ⇒ ⇒ 快照比对会**当场炸**（见 `_changed_rows`）。

⚠️ 判据 = **PG 车道自己导出的** `TEST_DATABASE_URL`（指向 `pcs_pgtest`）
⇒ ⇒ ⇒ 默认车道没有这个变量 ⇒ ⇒ ⇒ 跳过（**不是**「验过了」）
⇒ ⇒ ⇒ 必须经 `scripts/pytest_pg.sh`（唯一入口）跑。
⚠️ **口令**只在环境变量里 ⇒ ⇒ ⇒ 本文件**不**碰口令、不写命令行。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

#: 后端根目录（`pcs-backend/`）。
BACKEND_ROOT = Path(__file__).resolve().parents[2]

#: 迁移文件（**按路径**加载 ⇒ 它不是可导入包）。
MIGRATION = (
    BACKEND_ROOT
    / "alembic"
    / "versions"
    / "p10_029_normalize_matrix_version_purpose.py"
)

#: 13 值版本目的词表（**真相源** = `app/core/enums.py`）。
#: ⚠️ 这里只列**判定用的全集**（迁移的目标值也在其中）⇒ ⇒ ⇒
#: 「真相源不许另抄一份」这条由单测那边断（那边直接 import `app.core.enums`）。
_KNOWN_VALUES = (
    "INTER_DISCIPLINE_CHECK",
    "INTERNAL_REVIEW",
    "CUSTOMER_REVIEW",
    "RE_CUSTOMER_REVIEW",
    "ISSUED_FOR_DESIGN",
    "ISSUED_FOR_PURCHASE",
    "ISSUED_FOR_CONSTRUCTION",
    "ISSUED_FOR_USE",
    "ISSUED_FOR_BID",
    "ISSUED_FOR_CHANGE",
    "AS_BUILT",
    "INFORMATION_ONLY",
    "VOID",
)

#: 迁移要归一的**三列**（与迁移里的 `_TARGET_COLUMNS` 一致）+ 各自主键列。
_TARGET_TABLES = {
    "signature_matrices": "matrix_id",
    "deliverables": "deliverable_id",
    "deliverable_versions": "version_id",
}


def _lane_url() -> str | None:
    """PG 车道的库 URL（`scripts/pytest_pg.sh` 导出的 `TEST_DATABASE_URL`）。"""
    url = os.environ.get("TEST_DATABASE_URL", "")
    return url or None


def _sync_url(url: str) -> str:
    """async URL → sync URL（本守卫用**同步**引擎直查库）。"""
    return url.replace("postgresql+asyncpg://", "postgresql+psycopg://").replace(
        "+asyncpg", "+psycopg"
    )


def _load_migration_module():
    """按**文件路径**加载迁移模块 ⇒ ⇒ ⇒ 真调它的 `upgrade()`。"""
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    spec = importlib.util.spec_from_file_location("p10_029_migration_pg", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeOp:
    """只提供 `get_bind()` 的假 `op`（**真调** ⇒ 不存在的 API 会当场炸）。"""

    def __init__(self, bind) -> None:  # noqa: ANN001
        self._bind = bind

    def get_bind(self):  # noqa: ANN201
        return self._bind


def _upgrade_to_head() -> None:
    """迁移到 head（**幂等**）⇒ ⇒ ⇒ 迁移要碰的三张表都得在。"""
    migrated = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env={**os.environ},
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert migrated.returncode == 0, (
        f"alembic upgrade head 失败：\n{migrated.stdout}\n{migrated.stderr}"
    )


def _insert_legacy_matrix(conn, matrix_id: uuid.UUID, matrix_name: str, purpose: str):
    """插一行**存量旧值**矩阵（`signature_matrices`）。

    ⚠️ 列清单抄 `alembic/versions/p9_013_bind_default_record_matrix.py` 的 INSERT
    ⇒ ⇒ ⇒ `created_at` 有 `server_default` ⇒ ⇒ ⇒ 不用给。
    ⚠️ `matrix_id` 传 **`uuid.UUID` 对象** ⇒ ⇒ ⇒ psycopg 原生适配
    ⇒ ⇒ ⇒（传 str ⇒ 会被当成 text ⇒ ⇒ ⇒ PG 报「uuid = text」类型错）。
    """
    conn.execute(
        text(
            """
            INSERT INTO signature_matrices (
                matrix_id, matrix_name, module, doc_type, version_purpose,
                steps_json, status
            )
            VALUES (
                :matrix_id, :matrix_name, 'RECORD', 'RECORD', :purpose,
                '[]'::jsonb, 'DRAFT'
            )
            """
        ),
        {
            "matrix_id": matrix_id,
            "matrix_name": matrix_name,
            "purpose": purpose,
        },
    )


def _snapshot(conn) -> dict[str, dict[object, object]]:
    """三列的**逐行快照**（`表 → {主键: purpose}`）⇒ ⇒ ⇒ 用来比对「谁被改了」。"""
    out: dict[str, dict[object, object]] = {}
    for table, pk in _TARGET_TABLES.items():
        rows = conn.execute(
            text(f"SELECT {pk}, version_purpose FROM {table} ORDER BY {pk}")
        ).all()
        out[table] = {row[0]: row[1] for row in rows}
    return out


def _changed_rows(
    before: dict[str, dict[object, object]], after: dict[str, dict[object, object]]
) -> list[tuple[str, object, object, object]]:
    """迁移**改了哪些行**（`表, 主键, 旧值, 新值`）⇒ ⇒ ⇒ 只许改我插的那一行。"""
    changed: list[tuple[str, object, object, object]] = []
    for table in _TARGET_TABLES:
        b = before.get(table, {})
        a = after.get(table, {})
        for key in set(b) | set(a):
            if b.get(key) != a.get(key):
                changed.append((table, key, b.get(key), a.get(key)))
    return changed


def _legacy_values(conn) -> list[str]:
    """三列里**不在 13 值词表内**的取值（`表.列=值` 形状）。"""
    out: list[str] = []
    for table in _TARGET_TABLES:
        rows = conn.execute(
            text(
                f"SELECT DISTINCT version_purpose FROM {table} "
                "WHERE version_purpose IS NOT NULL"
            )
        ).scalars().all()
        for value in rows:
            if value not in _KNOWN_VALUES:
                out.append(f"{table}.version_purpose={value}")
    return sorted(out)


@pytest.mark.pg
def test_migration_normalizes_legacy_design_row_on_real_postgres() -> None:
    """M1 已核 ⇒ **真 PG** 上存量 `DESIGN` 行**归一**为 `ISSUED_FOR_DESIGN`。

    ⚠️ 这正是 `bug-2413` 炸掉的场景（PG 测试栈里的旧种子写的 `DESIGN`）
    ⇒ ⇒ ⇒ 核字之前 ⇒ 迁移 `raise RuntimeError` ⇒ ⇒ ⇒ `p10_030` 上不去
    ⇒ ⇒ ⇒ 核字之后 ⇒ ⇒ ⇒ **归一而不炸**（本条钉住这个转变）。
    """
    url = _lane_url()
    if url is None or "pcs_pgtest" not in url:
        pytest.skip(
            "不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑"
        )

    _upgrade_to_head()

    engine = create_engine(_sync_url(url))
    matrix_id = uuid.uuid4()
    matrix_name = f"PG_LANE_LEGACY_MATRIX_{matrix_id.hex[:8]}"
    try:
        with engine.begin() as conn:
            _insert_legacy_matrix(conn, matrix_id, matrix_name, "DESIGN")
            before = _snapshot(conn)

            # ② 真调迁移的 `upgrade()`（**不是**模拟 ⇒ ⇒ ⇒ 真 PG 上的 UPDATE）
            module = _load_migration_module()
            module.op = _FakeOp(conn)
            module.upgrade()

            after = _snapshot(conn)

            # ③ 直查库：旧值被归一
            value = conn.execute(
                text(
                    "SELECT version_purpose FROM signature_matrices "
                    "WHERE matrix_id = :mid"
                ),
                {"mid": matrix_id},
            ).scalar_one()
            assert value == "ISSUED_FOR_DESIGN", (
                f"存量 DESIGN 行没被归一成 ISSUED_FOR_DESIGN（实际 {value!r}）"
            )

            # ⚠️ **只许改我插的那一行** ⇒ ⇒ ⇒ 迁移不许误伤别的行
            changed = _changed_rows(before, after)
            assert len(changed) == 1 and changed[0][0] == "signature_matrices", (
                f"迁移改了不止我插的那一行 ⇒ ⇒ ⇒ {changed}"
            )
            assert changed[0][1] == matrix_id
            assert changed[0][2] == "DESIGN"
            assert changed[0][3] == "ISSUED_FOR_DESIGN"

            # ⚠️ 归一后**不该再有**词表外的取值（迁移没炸 ⇒ 它自己检查过了）
            assert _legacy_values(conn) == [], (
                f"归一后仍有词表外取值 ⇒ {_legacy_values(conn)}"
            )
    finally:
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM signature_matrices WHERE matrix_id = :mid"),
                {"mid": matrix_id},
            )
        engine.dispose()


@pytest.mark.pg
def test_migration_still_fails_loudly_on_unknown_legacy_value_on_real_postgres() -> None:
    """M1 已核**不许**把 fail-loud 变成 silent ⇒ ⇒ ⇒ 未知旧值仍**当场炸**。

    ⚠️ 核字只是**多认了一个旧值** ⇒ ⇒ ⇒ 「宁可失败也不猜」这条承诺
    ⇒ ⇒ ⇒ **必须还在**（否则 ⇒ ⇒ ⇒ 未核旧值会被静默放过 ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 老行带着非法 purpose 进比对闸 ⇒ ⇒ ⇒ 静默拦死）。
    """
    url = _lane_url()
    if url is None or "pcs_pgtest" not in url:
        pytest.skip(
            "不在 PG 车道里（无 TEST_DATABASE_URL）⇒ 须经 scripts/pytest_pg.sh 跑"
        )

    _upgrade_to_head()

    engine = create_engine(_sync_url(url))
    matrix_id = uuid.uuid4()
    matrix_name = f"PG_LANE_UNKNOWN_MATRIX_{matrix_id.hex[:8]}"
    try:
        module = _load_migration_module()
        # ⚠️ `pytest.raises` **套在事务外面** ⇒ ⇒ ⇒ 异常穿出 `engine.begin()`
        #    ⇒ ⇒ ⇒ 事务**回滚** ⇒ ⇒ ⇒ 插进去的旧值行不会留在库里
        with pytest.raises(RuntimeError, match="version_purpose"):
            with engine.begin() as conn:
                _insert_legacy_matrix(
                    conn, matrix_id, matrix_name, "LEGACY_OLD_PURPOSE"
                )
                module.op = _FakeOp(conn)
                module.upgrade()
    finally:
        # ⚠️ 上面事务已回滚 ⇒ 这一行可能已不在 ⇒ ⇒ ⇒ 删了也不报错
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM signature_matrices WHERE matrix_id = :mid"),
                {"mid": matrix_id},
            )
        engine.dispose()
