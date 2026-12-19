"""`version_purpose` **词表守卫**（批 2 · Task 2 · 人裁 2026-12-18 §①③）。

## 这组测试钉住的失败模式

| # | 失败模式 | 期望 |
|---|---|---|
| ① | 工厂建出的矩阵 purpose 写**旧值**（`PUBLISHED` / `DRAFT`）⇒ ⇒ ⇒ 逐值相等闸把**新建**的矩阵也拦死 | 工厂写的 purpose ∈ **11 值矩阵侧允许集**（⊂ 13 值版本词表）|
| ② | 模板派生矩阵同上 | 同上 |
| ③ | 迁移**不幂等** ⇒ 第二次跑把**已归一**的行改回去 | 跑两遍 ⇒ 第二遍 **0 行变更**（逐行快照同形）|
| ④ | 迁移**静默放过**未核旧值（**不在映射表内**的任意值 · 如 `LEGACY_OLD_PURPOSE`）⇒ ⇒ ⇒ 老行带着非法 purpose 进比对闸 ⇒ ⇒ ⇒ **静默拦死** | `upgrade()` **响亮失败**（`RuntimeError`）|
| ⑤ | **M1 已核字** ⇒ `DESIGN` 的映射被漏掉 ⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一不干净** ⇒ ⇒ ⇒ 卡在 fail-loud 检查上 | `DESIGN` → **`ISSUED_FOR_DESIGN`** |

⚠️ **①/② 断的是「工厂真的写进去的值」**（跑工厂 ⇒ 读库），**不是** grep 源码
⇒ ⇒ ⇒ 源码里改了字面量但**另一条路径**又写回旧值 ⇒ 这组测试会红。

⚠️ **④ 是「不许猜」的守卫** —— `p10_029` 只映射**已核字**的 M1 / M2 / M3
⇒ ⇒ ⇒ 遇到**未核**的旧值 ⇒ ⇒ ⇒ **宁可炸也不猜**
⇒ ⇒ ⇒ 迁移里没有那些旧值的映射 ⇒ ⇒ ⇒ 这条用例把它钉住。

⚠️ **⑤ 钉的是「核字 ⇒ 落地」这条链** —— 人核了 M1（`owner` / 2026-12-18）
⇒ ⇒ ⇒ 映射表**必须**含 `DESIGN → ISSUED_FOR_DESIGN`
⇒ ⇒ ⇒ 否则存量 `DESIGN` 行**永远归一不干净**（⇒ fail-loud 检查照样炸）。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy import select

from app.core.enums import MATRIX_VERSION_PURPOSES, VERSION_PURPOSE_VALUES
from app.core.errors import PcsError
from app.models.deliverable import SignatureMatrix
from app.models.project import Project
from app.schemas.project_template import ProjectTemplateConfig, RecordApprovalConfig
from app.services.project_template_service import ProjectTemplateService
from app.services.signature_matrix_service import SignatureMatrixService

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "p10_029_normalize_matrix_version_purpose.py"
)

#: 迁移要归一的**三列**（矩阵侧 + 交付物侧 ⇒ 两侧口径一致 ⇒ 比对闸才有意义）。
TARGET_TABLES = ("signature_matrices", "deliverables", "deliverable_versions")


# ---------------------------------------------------------------------------
# ① 内置记录级矩阵（`DEFAULT_RECORD_3_LEVEL`）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_builtin_record_matrix_purpose_is_vocab_value(db_session, project_id, workspace):
    """工厂建出的矩阵 purpose ∈ **11 值矩阵侧允许集**。

    ⚠️ 走**真工厂**（`ensure_default_record_matrix`）⇒ ⇒ ⇒ 断的是**落库的值**
    ⇒ ⇒ ⇒ 不是源码里的字面量。
    """
    matrix = await SignatureMatrixService.ensure_default_record_matrix(
        db_session, project_id=project_id
    )
    await db_session.flush()

    assert matrix.version_purpose in MATRIX_VERSION_PURPOSES, (
        f"内置记录级矩阵的 purpose = {matrix.version_purpose!r} ∉ 11 值矩阵侧允许集"
    )
    # ⚠️ **11 值 ⊂ 13 值** ⇒ 顺手钉住「矩阵侧与版本侧同一份定义」（人裁 §①）
    assert matrix.version_purpose in VERSION_PURPOSE_VALUES


# ---------------------------------------------------------------------------
# ② 模板派生矩阵（`PRJ-{project_no}-RECORD-TPL`）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_template_derived_matrix_purpose_is_vocab_value(
    db_session, project_id, workspace
):
    """模板派生的矩阵 purpose ∈ **11 值矩阵侧允许集**。

    ⚠️ 这一条走的是**条件化改绑**那条路径（`_apply_record_approval`）
    ⇒ ⇒ ⇒ 与 ① 是**两个不同的工厂** ⇒ ⇒ ⇒ 两个都得断。
    """
    project = await db_session.get(Project, project_id)
    assert project is not None

    cfg = ProjectTemplateConfig(
        record_approval=RecordApprovalConfig(
            steps=[{"role": "CHECKER", "level": 1, "required": True}]
        )
    )
    result = await ProjectTemplateService._apply_record_approval(
        db_session, project_id=project_id, project=project, cfg=cfg
    )
    await db_session.flush()
    assert result == "applied"

    matrix = (
        await db_session.execute(
            select(SignatureMatrix).where(
                SignatureMatrix.matrix_name == f"PRJ-{project.project_no}-RECORD-TPL"
            )
        )
    ).scalars().one()
    assert matrix.version_purpose in MATRIX_VERSION_PURPOSES, (
        f"模板派生矩阵的 purpose = {matrix.version_purpose!r} ∉ 11 值矩阵侧允许集"
    )
    assert matrix.version_purpose in VERSION_PURPOSE_VALUES


# ---------------------------------------------------------------------------
# ③④ 迁移：幂等 + 响亮失败
# ---------------------------------------------------------------------------


def _load_migration_module():
    """按**文件路径**加载迁移模块（迁移不是可导入包）⇒ ⇒ ⇒ 真调它的 `upgrade()`。"""
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    spec = importlib.util.spec_from_file_location("p10_029_migration", MIGRATION)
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


def _legacy_db(rows: dict[str, list[str | None]]):
    """内存 SQLite：建三张只带 `version_purpose` 的表 ⇒ 塞旧值。

    ⚠️ **只建迁移碰得到的那一列** ⇒ ⇒ ⇒ 迁移若去动别的列 ⇒ ⇒ ⇒ **当场炸**
    （SQLite 报 no such column）⇒ ⇒ ⇒ 不用额外断言。
    """
    engine = sa.create_engine("sqlite+pysqlite:///:memory:")
    conn = engine.connect()
    for table in TARGET_TABLES:
        conn.execute(
            sa.text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, version_purpose TEXT)")
        )
        for value in rows.get(table, []):
            conn.execute(
                sa.text(f"INSERT INTO {table} (version_purpose) VALUES (:v)"),
                {"v": value},
            )
    return conn


def _snapshot(conn) -> dict[str, list[tuple[int, str | None]]]:
    """三张表的逐行快照（`(id, version_purpose)`）⇒ ⇒ ⇒ 幂等判据。"""
    out: dict[str, list[tuple[int, str | None]]] = {}
    for table in TARGET_TABLES:
        out[table] = list(
            conn.execute(
                sa.text(f"SELECT id, version_purpose FROM {table} ORDER BY id")
            ).all()
        )
    return out


def _run_upgrade(conn):
    module = _load_migration_module()
    module.op = _FakeOp(conn)
    module.upgrade()


def test_migration_normalizes_legacy_purposes():
    """迁移：旧值归一 + **幂等**（第二遍 **0 行变更**）。

    ⚠️ **幂等判据用「逐行快照同形」** ⇒ ⇒ ⇒ 不是「跑第二遍没报错」
    ⇒ ⇒ ⇒ 改坏数据但仍不报错的迁移（silent）会被这条抓住。
    """
    conn = _legacy_db(
        {
            "signature_matrices": ["PUBLISHED", "DRAFT", "DESIGN", None],
            "deliverables": ["DRAFT"],
            "deliverable_versions": ["PUBLISHED"],
        }
    )
    try:
        _run_upgrade(conn)

        values = {
            row[0]
            for row in conn.execute(
                sa.text("SELECT DISTINCT version_purpose FROM signature_matrices")
            ).all()
        }
        assert "PUBLISHED" not in values, "旧值 PUBLISHED 没被归一"
        assert "DRAFT" not in values, "旧值 DRAFT 没被归一"
        # ⚠️ M1（`DESIGN → ISSUED_FOR_DESIGN`）**已核字**（owner / 2026-12-18）
        #    ⇒ ⇒ ⇒ 存量 `DESIGN` 行**必须**被归一（否则归一不干净 ⇒ 卡在 fail-loud 检查上）
        assert "DESIGN" not in values, "旧值 DESIGN 没被归一"
        assert "ISSUED_FOR_DESIGN" in values, "DESIGN 没归一成 ISSUED_FOR_DESIGN"
        # ⚠️ **NULL 必须留着**（NULL ≠ 旧值 ⇒ 不许被 UPDATE 顺手带走）
        assert None in values, "NULL 被误改了"

        before = _snapshot(conn)
        _run_upgrade(conn)  # 第二遍
        after = _snapshot(conn)
        assert after == before, f"迁移**不幂等**：第二遍改了行 ⇒ {before} → {after}"
    finally:
        conn.close()


def test_migration_fails_loudly_on_unverified_legacy_purpose():
    """⚠️ **未核**的旧值（**不在映射表内**的任意值）⇒ ⇒ ⇒ 迁移**响亮失败**（不猜映射）。

    ⇒ ⇒ ⇒ 这条钉住 `p10_029` 的核心承诺：**宁可失败也不猜**
    ⇒ ⇒ ⇒ 映射表**只装已核字的旧值**（M1 / M2 / M3）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 别的旧值（这里用 `LEGACY_OLD_PURPOSE` 冒充）⇒ ⇒ ⇒ **当场炸**。

    ⚠️ **为什么不再用 `DESIGN` 当例子** —— M1 已核字（`owner` / 2026-12-18）
    ⇒ ⇒ ⇒ `DESIGN` **已被映射**（见 `test_migration_maps_signed_off_legacy_values`）
    ⇒ ⇒ ⇒ 用它当「未核」的例子 ⇒ ⇒ ⇒ **语义反了** ⇒ ⇒ ⇒ **会骗人**。
    """
    conn = _legacy_db({"signature_matrices": ["LEGACY_OLD_PURPOSE"]})
    try:
        with pytest.raises(RuntimeError, match="version_purpose"):
            _run_upgrade(conn)
    finally:
        conn.close()


def test_migration_maps_signed_off_legacy_values():
    """⚠️ 静态：映射表 = **已核字**的旧值 ⇒ ⇒ ⇒ M1 / M2 / M3 三条都在。

    ⇒ ⇒ ⇒ M1（`DESIGN → ISSUED_FOR_DESIGN`）**已核字**（`owner` / 2026-12-18）
    ⇒ ⇒ ⇒ 必须在 ⇒ ⇒ ⇒ 否则存量 `DESIGN` 行**归一不干净**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （⇒ 照样卡在 fail-loud 检查上 ⇒ ⇒ ⇒ **迁移上不去**）。

    ⚠️ **M4 / M5 = 「确认不改」** ⇒ ⇒ ⇒ 那些值**本就在 13 值词表内**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **零条映射** ⇒ ⇒ ⇒ **不许**写成 `("X", "X")` 的恒等映射
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （下面「旧值 ∉ 13 值词表」这条不变量会把它挡掉）。
    """
    module = _load_migration_module()
    mapping = dict(module.NORMALIZE_MAP)
    assert mapping.get("DESIGN") == "ISSUED_FOR_DESIGN", (
        "M1（DESIGN → ISSUED_FOR_DESIGN）**已核字**（owner / 2026-12-18）⇒ ⇒ ⇒ "
        "必须在映射表里 ⇒ ⇒ ⇒ 否则存量 DESIGN 行归一不干净 "
        "（docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md §4 M1）"
    )
    # ⚠️ **已核的 M2 / M3 必须在**（少一条 ⇒ 存量归一不干净）
    assert mapping.get("PUBLISHED") == "ISSUED_FOR_USE"
    assert mapping.get("DRAFT") == "INFORMATION_ONLY"
    for old, new in mapping.items():
        # ⚠️ 映射的目标值必须**都在 13 值词表内**（映射本身不许造新值）
        assert new in VERSION_PURPOSE_VALUES, f"{old} → {new} 不在 13 值词表内"
        # ⚠️ **旧值必须 ∉ 13 值词表** ⇒ ⇒ ⇒ 「确认不改」（M4 / M5）不许进映射表
        #    （恒等映射 `("X", "X")` ⇒ 不改语义 ⇒ 只会在表里占位 ⇒ 不许）
        assert old not in VERSION_PURPOSE_VALUES, (
            f"{old} 已在 13 值词表内 ⇒ ⇒ ⇒ 不需要映射 ⇒ ⇒ ⇒ 不许进映射表"
        )
    # ⚠️ 13 值真相源 = `app/core/enums.py` ⇒ 迁移里**不许**另抄一份
    assert set(module.VERSION_PURPOSE_VALUES) == set(VERSION_PURPOSE_VALUES)


def test_migration_downgrade_is_a_documented_noop():
    """⚠️ `downgrade()` **不许**做逆向映射（逆向映射不唯一 ⇒ 会改坏合法行）。

    ⇒ ⇒ ⇒ 钉住「降级是带说明的空操作」⇒ ⇒ ⇒ 不许有人后来加反向 UPDATE。
    """
    module = _load_migration_module()
    assert module.downgrade.__doc__, "downgrade 必须写明「为什么什么都不做」"
    src = MIGRATION.read_text(encoding="utf-8")
    body = src.split("def downgrade()", 1)[1]
    assert "UPDATE" not in body, "downgrade() 里出现了 UPDATE ⇒ ⇒ ⇒ 逆向映射不唯一 ⇒ 不许做"


# ---------------------------------------------------------------------------
# ⑥ 批准链豁免 / 签发链严格（人裁 2026-12-19 · TODO-332）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_approval_chain_matrix_is_exempt_from_11_value_purpose_guard(
    db_session,
):
    """批准链矩阵（`doc_type=RECORD`）豁免 11 值守卫 —— 内部审查值也允许。"""
    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name="审批链-豁免",
        module="RECORD",
        doc_type="RECORD",
        version_purpose="INTERNAL_REVIEW",
        steps=[{"step_order": 1, "sign_role": "CHECKER", "required": True}],
    )
    assert matrix.version_purpose == "INTERNAL_REVIEW"

    updated = await SignatureMatrixService.update_matrix(
        db_session,
        matrix_id=matrix.matrix_id,
        version_purpose="INTER_DISCIPLINE_CHECK",
    )
    assert updated.version_purpose == "INTER_DISCIPLINE_CHECK"


@pytest.mark.asyncio
async def test_issuance_chain_matrix_still_rejects_internal_purposes(db_session):
    """签发链矩阵（`doc_type != RECORD`）仍严格 11 值 ⇒ 内部审查值 422。"""
    with pytest.raises(PcsError) as exc:
        await SignatureMatrixService.create_matrix(
            db_session,
            matrix_name="签发链-严格",
            module="*",
            doc_type="CALCULATION_BOOK",
            version_purpose="INTERNAL_REVIEW",
            steps=[{"step_order": 1, "sign_role": "CHECKER", "required": True}],
        )
    assert exc.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"
    assert exc.value.status == 422

    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name="签发链-正常",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
        steps=[{"step_order": 1, "sign_role": "CHECKER", "required": True}],
    )
    with pytest.raises(PcsError) as exc:
        await SignatureMatrixService.update_matrix(
            db_session,
            matrix_id=matrix.matrix_id,
            version_purpose="INTERNAL_REVIEW",
        )
    assert exc.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"


@pytest.mark.asyncio
async def test_switching_approval_matrix_to_issuance_revalidates_purpose(db_session):
    """批准链矩阵改成签发链（未改目的）时，存量目的也要过 11 值守卫。"""
    matrix = await SignatureMatrixService.create_matrix(
        db_session,
        matrix_name="审批链-转签发",
        module="RECORD",
        doc_type="RECORD",
        version_purpose="INTERNAL_REVIEW",
        steps=[{"step_order": 1, "sign_role": "CHECKER", "required": True}],
    )
    with pytest.raises(PcsError) as exc:
        await SignatureMatrixService.update_matrix(
            db_session,
            matrix_id=matrix.matrix_id,
            doc_type="CALCULATION_BOOK",
        )
    assert exc.value.code == "SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED"

    # 连同目的一起改成合法值 ⇒ 允许
    updated = await SignatureMatrixService.update_matrix(
        db_session,
        matrix_id=matrix.matrix_id,
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_DESIGN",
    )
    assert updated.doc_type == "CALCULATION_BOOK"
    assert updated.version_purpose == "ISSUED_FOR_DESIGN"
