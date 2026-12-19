"""无血缘来源模块的 hash 快照扫描基线（批 7 · TODO-336 / TODO-306）.

## 口径

`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` 没有 `data_lineage` 基线
⇒ 用 `hash_snapshot` 列存**上次计算/扫描时的内容哈希**（`compute_content_hash`）。

- 扫描：`hash_snapshot` vs 当前内容哈希；不等 ⇒ CHECKED/CHANGED 标 STALE；
- 存量行（快照 NULL）：首扫播种当前内容哈希（不判 STALE），此后可判；
- 快照存储内容哈希（排除 `sign_status`/时间戳/工作流列）⇒ 状态流转不造成假 STALE；
- 标 STALE 后快照推进到当前内容 ⇒ 人工恢复后不立刻再标；
- `hash_snapshot` 排除在 `record_hash` / `content_hash` / `_compute_hash` 之外
  ⇒ 加列 / 写快照都不使既有哈希漂移。
"""

from __future__ import annotations

import uuid

import pytest

from app.core.enums import RecordSignStatus9
from app.services.equip_list.source_modules import SOURCE_MODULE_SPECS

pytestmark = pytest.mark.asyncio

_SNAPSHOT_MODULES = tuple(
    s for s in SOURCE_MODULE_SPECS
    if s.module in ("CV", "COOL_TOWER", "PSYCHRO", "OPEN_CHANNEL", "HEAT")
)


def _value_for(col, tag: str) -> object:
    kind = type(col.type).__name__
    if kind == "JSONB":
        return {"_probe": tag}
    if kind == "Float":
        return 0.0
    if kind == "Integer":
        return 0
    if kind == "Boolean":
        return False
    if kind == "Uuid":
        return uuid.uuid4()
    return f"{tag}-{col.name}-{uuid.uuid4().hex[:8]}"


def _make_row(cls, db_session, *, tag: str, sign_status=RecordSignStatus9.CHECKED):
    cols = list(cls.__table__.columns)
    kwargs = {}
    for col in cols:
        if col.primary_key or col.default is not None or col.server_default is not None:
            continue
        if not col.nullable:
            kwargs[col.name] = _value_for(col, tag)
    row = cls(sign_status=sign_status, **kwargs)
    db_session.add(row)
    return row


def _pk_of(row) -> uuid.UUID:
    return getattr(row, row.__mapper__.primary_key[0].key)


def _data_col(row):
    for want in ("JSONB", "Float"):
        for col in row.__class__.__table__.columns:
            if (
                type(col.type).__name__ == want
                and not col.nullable
                and col.name != "hash_snapshot"
            ):
                return col
    # COOL_TOWER / PSYCHRO 只有 NOT NULL String 业务列（如 standard_profile_code）
    for col in row.__class__.__table__.columns:
        if (
            type(col.type).__name__ == "String"
            and not col.nullable
            and col.name != "tag_number"
        ):
            return col
    raise AssertionError(f"{row.__class__.__name__} 找不到可改的数据列")


def _mutate(row, *, value=None) -> None:
    col = _data_col(row)
    kind = type(col.type).__name__
    if kind == "JSONB":
        setattr(row, col.name, {"_probe": "changed", "changed": True})
    elif kind == "Float":
        setattr(row, col.name, 1.25 if value is None else value)
    else:
        setattr(row, col.name, f"changed-{uuid.uuid4().hex[:8]}")


async def _stamp(db_session, row) -> str:
    from app.services.calc_lineage import compute_content_hash

    await db_session.flush()
    row.hash_snapshot = compute_content_hash(row)
    await db_session.flush()
    return row.hash_snapshot


def _status_of(row) -> str:
    return row.sign_status.value


# ---------------------------------------------------------------------------
# 一 · 快照基线能判出 STALE（4 模块参数化）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_snapshot_baseline_marks_stale_on_content_change(db_session, spec):
    from app.services.cia_engine import CIAEngine

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await _stamp(db_session, row)
    _mutate(row)
    await db_session.flush()

    marked = await CIAEngine(db_session).scan_stale()
    assert marked == 1, f"{spec.module} 未按快照判出 STALE"
    await db_session.refresh(row)
    assert _status_of(row) == RecordSignStatus9.STALE.value
    # 标 STALE 后快照推进到当前内容（便于人工恢复后不立刻再标）
    from app.services.calc_lineage import compute_content_hash

    assert row.hash_snapshot == compute_content_hash(row)


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_snapshot_baseline_no_change_stays_checked(db_session, spec):
    from app.services.cia_engine import CIAEngine

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await _stamp(db_session, row)

    assert await CIAEngine(db_session).scan_stale() == 0
    await db_session.refresh(row)
    assert _status_of(row) == RecordSignStatus9.CHECKED.value


# ---------------------------------------------------------------------------
# 二 · 存量行（快照 NULL）首扫播种，不误判；之后能判
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_legacy_null_snapshot_seeded_on_first_scan(db_session, spec):
    from app.services.calc_lineage import compute_content_hash
    from app.services.cia_engine import CIAEngine

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await db_session.flush()
    assert row.hash_snapshot is None

    engine = CIAEngine(db_session)
    assert await engine.scan_stale() == 0
    await db_session.refresh(row)
    assert row.hash_snapshot == compute_content_hash(row)
    assert _status_of(row) == RecordSignStatus9.CHECKED.value

    _mutate(row)
    await db_session.flush()
    assert await engine.scan_stale() == 1
    await db_session.refresh(row)
    assert _status_of(row) == RecordSignStatus9.STALE.value


# ---------------------------------------------------------------------------
# 三 · 状态流转不算内容变化（内容哈希排除 sign_status）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_status_transition_does_not_false_stale(db_session, spec):
    from app.services.cia_engine import CIAEngine

    row = _make_row(
        spec.orm_cls, db_session, tag=spec.module, sign_status=RecordSignStatus9.DRAFT
    )
    await _stamp(db_session, row)
    row.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()

    assert await CIAEngine(db_session).scan_stale() == 0
    await db_session.refresh(row)
    assert _status_of(row) == RecordSignStatus9.CHECKED.value


# ---------------------------------------------------------------------------
# 四 · 人工恢复后不立刻再标（快照已推进）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_manual_restore_after_snapshot_stale_not_remarked(db_session, spec):
    from app.services.cia_engine import CIAEngine

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await _stamp(db_session, row)
    _mutate(row)
    await db_session.flush()

    engine = CIAEngine(db_session)
    assert await engine.scan_stale() == 1
    await db_session.refresh(row)
    # 模拟人工恢复为 CHECKED
    row.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()
    assert await engine.scan_stale() == 0
    await db_session.refresh(row)
    assert _status_of(row) == RecordSignStatus9.CHECKED.value


# ---------------------------------------------------------------------------
# 五 · 快照列对既有哈希零影响
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", _SNAPSHOT_MODULES, ids=lambda s: s.module)
async def test_hash_snapshot_is_hash_neutral(db_session, spec):
    from app.services.calc_lineage import (
        compute_content_hash,
        compute_record_hash,
    )
    from app.services.lineage import _compute_hash

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await db_session.flush()
    before_record = compute_record_hash(row)
    before_full = _compute_hash(row)
    before_content = compute_content_hash(row)

    row.hash_snapshot = "ab" * 32
    await db_session.flush()
    assert compute_record_hash(row) == before_record
    assert _compute_hash(row) == before_full
    assert compute_content_hash(row) == before_content


# ---------------------------------------------------------------------------
# 六 · 写入路径落快照（finalize 覆盖 3 模块 · CV persist 单独）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "spec",
    tuple(s for s in _SNAPSHOT_MODULES if s.module != "CV"),
    ids=lambda s: s.module,
)
async def test_finalize_stamps_hash_snapshot(db_session, spec):
    from app.services.calc_lineage import (
        compute_content_hash,
        finalize_calc_record,
    )

    row = _make_row(spec.orm_cls, db_session, tag=spec.module)
    await db_session.flush()
    await finalize_calc_record(
        db_session, row, source_stream_ids=[], formula_version="test"
    )
    assert row.hash_snapshot == compute_content_hash(row)


async def test_cv_persist_stamps_hash_snapshot(db_session, project_id, workspace_id):
    from app.models.calc import CvResult
    from app.models.project import Stream
    from app.services.calc_lineage import compute_content_hash
    from app.services.cv.cv_persist import CvService

    stream = Stream(
        project_id=project_id,
        workspace_id=workspace_id,
        stream_name=f"S-CV-{project_id.hex[:8]}",
        case_type="NORMAL",
        data_mode="CHEMICAL",
        source_type="MANUAL",
        approval_depth=1,
    )
    db_session.add(stream)
    await db_session.flush()
    request = {
        "project_id": project_id,
        "workspace_id": workspace_id,
        "fluid_phase": "LIQUID",
        "Q_m3h": 100.0,
        "SG": 1.0,
        "dP_bar": 1.0,
        "FL": 0.9,
        "FF": 0.96,
        "Pv": 2000.0,
        "Pc": 22.0e6,
        "P1_pa": 3.0e5,
        "P2_pa": 2.0e5,
        "T1_k": 300.0,
    }
    result = await CvService.persist_calculate(
        db_session, source_stream_id=stream.stream_id, request=request
    )
    assert isinstance(result, CvResult)
    assert result.hash_snapshot == compute_content_hash(result)


# ---------------------------------------------------------------------------
# 七 · PATCH 更新路径重钉快照（避免编辑后转 CHECKED 被假标 STALE）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("module", "payload"),
    [
        ("COOL_TOWER", {"duty_kw": 200.0}),
        ("PSYCHRO", {"dew_point_c": 12.5}),
        ("OPEN_CHANNEL", {"depth": 2.5}),
    ],
)
async def test_patch_update_restamps_hash_snapshot(db_session, module, payload):
    from app.services.calc_lineage import compute_content_hash
    from app.services.cia_engine import CIAEngine

    spec = next(s for s in _SNAPSHOT_MODULES if s.module == module)
    row = _make_row(
        spec.orm_cls, db_session, tag=module, sign_status=RecordSignStatus9.DRAFT
    )
    await _stamp(db_session, row)
    pk = _pk_of(row)
    await db_session.commit()

    if module == "COOL_TOWER":
        from app.services.cool_tower.cool_tower_persist_service import (
            update_cool_tower_result,
        )

        await update_cool_tower_result(
            db_session, record_id=pk, payload=payload
        )
    elif module == "PSYCHRO":
        from app.services.psychro.psychro_persist_service import (
            update_psychro_result,
        )

        await update_psychro_result(
            db_session, record_id=pk, payload=payload
        )
    else:
        from app.services.open_channel.open_channel_persist_service import (
            update_open_channel_result_service,
        )

        await update_open_channel_result_service(
            db_session, result_id=pk, patch=payload
        )

    fresh = await db_session.get(spec.orm_cls, pk)
    assert fresh is not None
    assert fresh.hash_snapshot == compute_content_hash(fresh)
    # 转 CHECKED 后再扫：不应因 PATCH 后的旧快照被误标
    fresh.sign_status = RecordSignStatus9.CHECKED
    await db_session.flush()
    assert await CIAEngine(db_session).scan_stale() == 0
