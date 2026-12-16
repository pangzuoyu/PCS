"""`scripts/backfill_report_file_sha256.py` 的单测（`TODO-297` · 裁决实施批 I · T8）。

## 覆盖

- **dry-run 不写库**（默认口径 ⇒ 报表交付物不被脚本碰）。
- **只读**：脚本**绝不重写**报表文件 ⇒ 文件 mtime / 内容不变。
- **幂等**：已有 `file_sha256` 的行**不动**（`skipped`）。
- 文件不在磁盘 ⇒ **留 NULL**（不是空串、不是哨兵值）。
- 路径逃逸（`file_path` 指向存储根之外）⇒ 当 missing 处理（不读不写）。
- `--apply` ⇒ 写入的 sha256 与磁盘字节**一致**。
"""

from __future__ import annotations

import hashlib
import uuid

import pytest
from sqlalchemy import select

from app.models.report import ReportFile

pytestmark = pytest.mark.asyncio


def _make_row(file_path: str, file_sha256: str | None = None) -> ReportFile:
    return ReportFile(
        report_file_id=uuid.uuid4(),
        content_hash=hashlib.sha256(file_path.encode()).hexdigest(),
        file_path=file_path,
        file_format="pdf",
        size_bytes=1,
        file_sha256=file_sha256,
    )


async def test_dry_run_不写库(db_session, tmp_path):
    """dry-run ⇒ 计数正确但**库里没变**。"""
    (tmp_path / "a.pdf").write_bytes(b"hello-a")
    row = _make_row("a.pdf")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    result = await backfill(db_session, apply=False, root=tmp_path)
    assert result == {"skipped": 0, "filled": 1, "missing": 0}

    await db_session.refresh(row)
    assert row.file_sha256 is None


async def test_apply_写入与磁盘字节一致的sha256(db_session, tmp_path):
    """`--apply` ⇒ `file_sha256` == 磁盘字节的 sha256。"""
    payload = b"hello-a" * 100
    (tmp_path / "a.pdf").write_bytes(payload)
    row = _make_row("a.pdf")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    result = await backfill(db_session, apply=True, root=tmp_path)
    assert result["filled"] == 1

    await db_session.refresh(row)
    assert row.file_sha256 == hashlib.sha256(payload).hexdigest()


async def test_已有值_跳过不覆盖(db_session, tmp_path):
    """已有 `file_sha256` 的行 ⇒ **不动**（幂等 ⇒ 重复跑无害）。"""
    (tmp_path / "a.pdf").write_bytes(b"hello-a")
    row = _make_row("a.pdf", file_sha256="0" * 64)
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    result = await backfill(db_session, apply=True, root=tmp_path)
    assert result == {"skipped": 1, "filled": 0, "missing": 0}

    await db_session.refresh(row)
    assert row.file_sha256 == "0" * 64


async def test_文件不在_留NULL(db_session, tmp_path):
    """文件不在磁盘 ⇒ **留 NULL**（≠ 空串、≠ 哨兵值）。"""
    row = _make_row("missing.pdf")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    result = await backfill(db_session, apply=True, root=tmp_path)
    assert result == {"skipped": 0, "filled": 0, "missing": 1}

    await db_session.refresh(row)
    assert row.file_sha256 is None


async def test_路径逃逸_不读不写(db_session, tmp_path):
    """`file_path` 指向存储根之外 ⇒ 当 missing（**不读**那个文件）。"""
    outside = tmp_path.parent / "outside-secret.bin"
    outside.write_bytes(b"secret")
    row = _make_row("../outside-secret.bin")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    result = await backfill(db_session, apply=True, root=tmp_path)
    assert result == {"skipped": 0, "filled": 0, "missing": 1}

    await db_session.refresh(row)
    assert row.file_sha256 is None


async def test_只读_不重写报表文件(db_session, tmp_path):
    """脚本**只读**磁盘 ⇒ 文件内容与 mtime 都不变（报表是交付物）。"""
    target = tmp_path / "a.pdf"
    payload = b"deliverable-bytes"
    target.write_bytes(payload)
    before = target.stat().st_mtime_ns

    row = _make_row("a.pdf")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    await backfill(db_session, apply=True, root=tmp_path)

    assert target.read_bytes() == payload
    assert target.stat().st_mtime_ns == before


async def test_重复跑_幂等(db_session, tmp_path):
    """跑第二遍 ⇒ `filled=0`（全部 skipped）⇒ 无害。"""
    (tmp_path / "a.pdf").write_bytes(b"hello-a")
    row = _make_row("a.pdf")
    db_session.add(row)
    await db_session.flush()

    from scripts.backfill_report_file_sha256 import backfill

    await backfill(db_session, apply=True, root=tmp_path)
    second = await backfill(db_session, apply=True, root=tmp_path)
    assert second == {"skipped": 1, "filled": 0, "missing": 0}

    rows = (await db_session.execute(select(ReportFile))).scalars().all()
    assert len(rows) == 1
