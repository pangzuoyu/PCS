"""`scripts/report_config_asset_garbage.py` 的单测（`TODO-316` · 裁决实施批 J）。

## 覆盖（口径）

- **自引用对不算真引用**：候选 asset 只被**同批残留行**（`template_files` 行且
  `file_path` 在临时目录）引用 ⇒ 判「可删」⇒ 并报出「簇内残留子行数」。
- **真引用仍判不可删**：候选 asset 被一条**非残留**子行引用 ⇒ 判「不可删」。
- **保守口径**：没有残留签名的表（其余 7 张）⇒ 其引用**一律算真引用**。
- **候选判据本身**没被放宽（`name` 前缀 / `created_by` / `category` / `status`）。
"""

from __future__ import annotations

import uuid

import pytest

from app.models.config_domain import ConfigAsset, TemplateFile

pytestmark = pytest.mark.asyncio


def _candidate_asset(name: str | None = None) -> ConfigAsset:
    return ConfigAsset(
        asset_id=uuid.uuid4(),
        name=name or f"asset-{uuid.uuid4()}",
        category="CATEGORY_1",
        current_version="v1",
        status="DRAFT",
        created_by=None,
    )


def _template_file(asset_id, file_path: str) -> TemplateFile:
    return TemplateFile(
        template_id=uuid.uuid4(),
        name="tpl1.xlsx",
        file_type="xlsx",
        file_path=file_path,
        placeholders_json={},
        version="v1",
        template_version_seq=1,
        status="DRAFT",
        asset_id=asset_id,
    )


async def test_只被残留子行引用_判可删(db_session):
    """候选 asset 只被「临时目录里的模板文件行」引用 ⇒ 判可删（成对删）。"""
    asset = _candidate_asset()
    db_session.add(asset)
    db_session.add(_template_file(asset.asset_id, "/tmp/seq_test/abc.tpl1.xlsx"))
    await db_session.flush()

    from scripts.report_config_asset_garbage import build_report

    report = await build_report(db_session)

    assert report["candidates"] == 1
    assert len(report["deletable"]) == 1
    assert report["referenced"] == []
    item = report["deletable"][0]
    assert item["total_refs"] == 1
    assert item["real_refs"] == 0
    assert item["residual_refs"] == {"template_files": 1}
    assert report["residual_rows_in_deletable"] == 1


async def test_被非残留子行引用_判不可删(db_session):
    """候选 asset 被一条**非残留**的模板文件行引用（真实路径）⇒ 判不可删。"""
    asset = _candidate_asset()
    db_session.add(asset)
    db_session.add(_template_file(asset.asset_id, "/data/templates/real.xlsx"))
    await db_session.flush()

    from scripts.report_config_asset_garbage import build_report

    report = await build_report(db_session)

    assert report["deletable"] == []
    assert len(report["referenced"]) == 1
    item = report["referenced"][0]
    assert item["real_refs"] == 1
    assert item["residual_refs"] == {}


async def test_没有残留签名的表_其引用一律算真引用(db_session):
    """`config_versions` 无残留签名 ⇒ 它的引用**算真引用**（保守口径）。"""
    from app.models.config_domain import ConfigVersion

    asset = _candidate_asset()
    db_session.add(asset)
    db_session.add(
        ConfigVersion(
            version_id=uuid.uuid4(),
            asset_id=asset.asset_id,
            version_code="v1",
            status="DRAFT",
        )
    )
    await db_session.flush()

    from scripts.report_config_asset_garbage import build_report

    report = await build_report(db_session)

    assert report["deletable"] == []
    assert report["referenced"][0]["real_refs"] == 1


async def test_候选判据没被放宽(db_session):
    """不符合候选判据的行（PUBLISHED / 有作者 / 非 `asset-` 前缀）⇒ 不进候选。"""
    published = _candidate_asset()
    published.status = "PUBLISHED"
    authored = _candidate_asset()
    authored.created_by = uuid.uuid4()
    other = _candidate_asset(name="manual-asset")

    db_session.add_all([published, authored, other])
    await db_session.flush()

    from scripts.report_config_asset_garbage import build_report

    report = await build_report(db_session)

    assert report["candidates"] == 0
