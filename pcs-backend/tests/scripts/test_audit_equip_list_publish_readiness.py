"""**发布就绪度盘点脚本**的四个盘点口径（批 2 · Task 1）。

## 为什么这组测试断的是「脚本真的算出来的东西」

盘点脚本的口径与发布闸（`publish.py`）**同源**（都在
`app/services/equip_list/publish_readiness.py`）⇒ ⇒ ⇒ 两者**不会**漂。

⚠️ 这组测试**用内存 SQLite**（手建最小表）⇒ ⇒ ⇒ **不碰真库**
⇒ ⇒ ⇒ 与仓库其它脚本测试同口径（`tests/scripts/` 下的一贯做法）。

⚠️ 断言断的是 **`audit_database()` 的返回值**（机器可读报告）
⇒ ⇒ ⇒ 不是 grep 源码 ⇒ ⇒ ⇒ 脚本算错了就会红。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS
from scripts.audit_equip_list_publish_readiness import audit_database

# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def engine():
    """内存 SQLite + **最小表**（只建判据碰到的那几列）。"""
    eng = sa.create_engine("sqlite+pysqlite:///:memory:")
    with eng.connect() as conn:
        conn.execute(
            sa.text("CREATE TABLE projects (project_id TEXT PRIMARY KEY, project_no TEXT)")
        )
        conn.execute(
            sa.text(
                "CREATE TABLE equipment_list ("
                "equipment_id TEXT PRIMARY KEY, project_id TEXT, "
                "source_record_id TEXT, source_module TEXT, sign_status VARCHAR, "
                "actual_data_status VARCHAR)"
            )
        )
        conn.execute(
            sa.text(
                "CREATE TABLE signature_matrices ("
                "matrix_id TEXT PRIMARY KEY, matrix_name TEXT, version_purpose TEXT)"
            )
        )
        # ⚠️ 8 张来源表**从真相源派生**（表名 + 主键列名）⇒ ⇒ ⇒ 不手抄第二张表
        for spec in SOURCE_MODULE_SPECS:
            conn.execute(
                sa.text(
                    f"CREATE TABLE {spec.orm_cls.__tablename__} ("
                    f"{spec.id_col} TEXT PRIMARY KEY, project_id TEXT, "
                    "sign_status VARCHAR, change_pending_since TEXT)"
                )
            )
    yield eng
    eng.dispose()


def _add_project(conn, project_no: str) -> uuid.UUID:
    pid = uuid.uuid4()
    conn.execute(sa.text("INSERT INTO projects VALUES (:p, :n)"), {"p": pid.hex, "n": project_no})
    return pid


def _add_equipment(
    conn,
    project_id: uuid.UUID,
    *,
    sign_status: str = "CHECKED",
    source_module: str | None = "PUMP",
    source_record_id: uuid.UUID | None = None,
    actual_data_status: str = "CONFIRMED",
) -> uuid.UUID:
    eid = uuid.uuid4()
    conn.execute(
        sa.text(
            "INSERT INTO equipment_list VALUES (:e, :p, :srid, :smod, :st, :ads)"
        ),
        {
            "e": eid.hex,
            "p": project_id.hex,
            "srid": source_record_id.hex if source_record_id else None,
            "smod": source_module,
            "st": sign_status,
            "ads": actual_data_status,
        },
    )
    return eid


def _add_matrix(conn, name: str, purpose: str) -> uuid.UUID:
    mid = uuid.uuid4()
    conn.execute(
        sa.text("INSERT INTO signature_matrices VALUES (:m, :n, :p)"),
        {"m": mid.hex, "n": name, "p": purpose},
    )
    return mid


# ---------------------------------------------------------------------------
# ① 设备非 CHECKED
# ---------------------------------------------------------------------------


def test_reports_non_checked_devices(engine):
    """`sign_status <> 'CHECKED'` 的设备 ⇒ 按项目计入口径 ①。"""
    with engine.connect() as conn:
        pid = _add_project(conn, "PRJ-A")
        _add_equipment(conn, pid, sign_status="CHECKED")
        _add_equipment(conn, pid, sign_status="STALE")
        _add_equipment(conn, pid, sign_status="OBSOLETE")
        conn.commit()

    report = audit_database(engine, database_name="t")
    rows = report["criteria"]["non_checked"]
    assert len(rows) == 1
    assert rows[0]["count"] == 2, "CHECKED 的那条不该被算进来"
    assert len(rows[0]["equipment_ids"]) == 2


# ---------------------------------------------------------------------------
# ⑤ 待重算
# ---------------------------------------------------------------------------


def test_reports_need_recalc_devices(engine):
    """`actual_data_status == NEED_RECALC` 的设备 ⇒ 按项目计入口径 ⑤。"""
    with engine.connect() as conn:
        pid = _add_project(conn, "PRJ-RECALC")
        _add_equipment(conn, pid, actual_data_status="CONFIRMED")
        _add_equipment(conn, pid, actual_data_status="NEED_RECALC")
        conn.commit()

    report = audit_database(engine, database_name="t")
    rows = report["criteria"]["need_recalc"]
    assert len(rows) == 1
    assert rows[0]["count"] == 1


def test_publish_gate_shares_need_recalc_stmt():
    """盘点口径与发布闸共用同一个 `need_recalc_stmt`（不得各写一份）。"""
    from app.services.equip_list import publish, publish_readiness

    assert publish.need_recalc_stmt is publish_readiness.need_recalc_stmt
    assert not hasattr(publish, "_need_recalc_stmt")


# ---------------------------------------------------------------------------
# ② 来源未知
# ---------------------------------------------------------------------------


def test_reports_unknown_source_devices(engine):
    """来源**为空**或**不在 8 模块内** ⇒ 口径 ②。"""
    with engine.connect() as conn:
        pid = _add_project(conn, "PRJ-B")
        _add_equipment(conn, pid, source_module="PUMP")
        _add_equipment(conn, pid, source_module=None)
        _add_equipment(conn, pid, source_module="NOT_A_MODULE")
        conn.commit()

    report = audit_database(engine, database_name="t")
    rows = report["criteria"]["unknown_source"]
    assert len(rows) == 1
    assert rows[0]["count"] == 2, "空来源 + 不在 8 模块内 ⇒ 两条都要算"


# ---------------------------------------------------------------------------
# ③ 零设备行
# ---------------------------------------------------------------------------


def test_reports_zero_device_project(engine):
    """**一个设备都没有**的项目 ⇒ 口径 ③。"""
    with engine.connect() as conn:
        empty = _add_project(conn, "PRJ-EMPTY")
        full = _add_project(conn, "PRJ-FULL")
        _add_equipment(conn, full)
        conn.commit()

    report = audit_database(engine, database_name="t")
    zero = report["criteria"]["zero_device"]
    assert [r["project_no"] for r in zero] == ["PRJ-EMPTY"]
    assert zero[0]["project_id"] == str(empty)


# ---------------------------------------------------------------------------
# ④ 矩阵旧词表
# ---------------------------------------------------------------------------


def test_reports_stale_matrix_purpose(engine):
    """矩阵的 `version_purpose` ∉ 13 值词表 ⇒ 口径（词表侧）。"""
    with engine.connect() as conn:
        _add_matrix(conn, "OK-MATRIX", "ISSUED_FOR_USE")
        _add_matrix(conn, "OLD-MATRIX", "PUBLISHED")
        conn.commit()

    report = audit_database(engine, database_name="t")
    stale = report["criteria"]["stale_matrix_purpose"]
    assert [r["version_purpose"] for r in stale] == ["PUBLISHED"]


# ---------------------------------------------------------------------------
# 附：窗口实际年龄（判据 ④ · 时间相关）
# ---------------------------------------------------------------------------


def test_reports_window_age_of_oldest_syncing_source(engine):
    """「同步中」来源 ⇒ 窗口年龄 = **最老**那个 ⇒ 超 `MAX_WINDOW_SECONDS` 时报出来。"""
    from app.services.equip_list.publish import MAX_WINDOW_SECONDS

    with engine.connect() as conn:
        pid = _add_project(conn, "PRJ-C")
        old = datetime.now(UTC) - timedelta(seconds=MAX_WINDOW_SECONDS + 60)
        recent = datetime.now(UTC) - timedelta(seconds=5)
        for source_id, since in ((uuid.uuid4(), old), (uuid.uuid4(), recent)):
            conn.execute(
                sa.text("INSERT INTO pump_results VALUES (:i, :p, 'STALE', :ts)"),
                {"i": source_id.hex, "p": pid.hex, "ts": since.isoformat()},
            )
            _add_equipment(
                conn,
                pid,
                source_module="PUMP",
                source_record_id=source_id,
            )
        conn.commit()

    report = audit_database(engine, database_name="t")
    row = next(r for r in report["window_age"] if r["project_no"] == "PRJ-C")
    assert row["window_age_seconds"] >= MAX_WINDOW_SECONDS + 60
    assert row["oldest_change_at"] is not None
