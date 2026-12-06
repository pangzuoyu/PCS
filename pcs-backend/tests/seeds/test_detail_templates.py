"""DETAIL 模板资产入库测试（Task 1.10.2, V1.4 P2-OPEN-005）。

3 个测试：
1. test_upload_auto_increments_seq — 验证 TemplateService.upload 自动续号
2. test_detail_121_a_101_metadata_loadable — ACHE 空冷器 33 列元数据
3. test_detail_131_e_102_eor_metadata_loadable — SHELL_TUBE 管壳式 23 列元数据

注：test_upload_auto_increments_seq 需先创建 ConfigAsset（DB 模板文件表 asset_id
存在 FK 到 config_assets，p2_sprint1_config_layer_fix 迁移已生效）。
"""
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select

from app.db.session import dispose_engines_async, get_async_session_factory
from app.models.config_domain import ConfigAsset, TemplateFile
from app.services.template_service import TemplateService
from tests.lane_guards import pcs_test_only

# 真库专属守卫（默认车道 ⇒ 跳过 ⇒ 绝不连开发库 `pcs`）。
_ONLY_PCS_TEST = pcs_test_only(
    "真库专属用例（真 schema / 真约束）；跑法：bash scripts/pytest_pcs_test.sh"
)


@pytest_asyncio.fixture(autouse=True)
async def _reset_async_engine() -> AsyncIterator[None]:
    """每个用例 reset 全局 async engine（它绑定创建时的 event loop）。

    ⚠️ **为什么本文件需要**（2026-12-06）：`get_async_session_factory()` 是
    **模块级单例** ⇒ ⇒ 本文件在真库车道里建出来的引擎会**活过**本用例的
    event loop ⇒ ⇒ 下一个用例 dispose 它时 ⇒ ⇒ 连接属于**上一个（已关的）loop**
    ⇒ ⇒ asyncpg 报 "got Future attached to a different loop"。
    ⇒ ⇒ 与 `tests/seeds/test_category3_seeds.py` 同款夹具。
    """
    await dispose_engines_async()
    yield
    await dispose_engines_async()


async def _create_asset(session) -> uuid.UUID:
    asset = ConfigAsset(
        category="CATEGORY_1",
        name=f"asset-{uuid.uuid4()}",
        current_version="v1",
        status="DRAFT",
        content_json={},
    )
    session.add(asset)
    await session.flush()
    return asset.asset_id


async def _max_seq(factory) -> int:
    """当前**全局** `max(template_version_seq)`（空表 ⇒ 0）。"""
    async with factory() as session:
        result = await session.execute(
            select(func.coalesce(func.max(TemplateFile.template_version_seq), 0))
        )
        return result.scalar() or 0


@pytest.mark.asyncio
@_ONLY_PCS_TEST
async def test_upload_auto_increments_seq(tmp_path):
    """模板上传时 template_version_seq 自动递增（async instance method）

    ⚠️ **必须清理**（2026-12-06 补 · TODO-032 收尾）：`template_version_seq`
    是**全局** `max+1`（`app/services/template_service.py`）⇒ ⇒ ⇒ 本用例建的
    `template_files` / `config_assets` 行**留在库里** ⇒ ⇒ ⇒ 每跑一次车道
    就把全局序号**永久**推高 +2 ⇒ ⇒ ⇒ 且那些行是**纯垃圾**。

    ⇒ ⇒ 用例结束前删掉自己建的行 ⇒ ⇒ ⇒ 并断言**全局 max 回到原值**
    （⇒ 「没推高序号」这件事本身被钉住）。
    """
    factory = get_async_session_factory()
    asset_ids: list[uuid.UUID] = []
    template_ids: list[uuid.UUID] = []
    seq_before = await _max_seq(factory)
    try:
        async with factory() as session:
            asset_id_1 = await _create_asset(session)
            asset_ids.append(asset_id_1)
            svc = TemplateService(session=session, storage_root=tmp_path)
            first = await svc.upload(
                asset_id=asset_id_1,
                file_bytes=b"x", file_name="tpl1.xlsx", file_type="xlsx",
            )
            template_ids.append(first.template_id)
            await session.commit()
        async with factory() as session:
            asset_id_2 = await _create_asset(session)
            asset_ids.append(asset_id_2)
            svc = TemplateService(session=session, storage_root=tmp_path)
            second = await svc.upload(
                asset_id=asset_id_2,
                file_bytes=b"y", file_name="tpl2.xlsx", file_type="xlsx",
            )
            template_ids.append(second.template_id)
            await session.commit()
        assert second.template_version_seq == first.template_version_seq + 1
    finally:
        # ⇒ ⇒ 先删 template_files（FK → config_assets）⇒ ⇒ 再删 config_assets
        async with factory() as session:
            await session.execute(
                delete(TemplateFile).where(TemplateFile.template_id.in_(template_ids))
            )
            await session.execute(
                delete(ConfigAsset).where(ConfigAsset.asset_id.in_(asset_ids))
            )
            await session.commit()

    # ⇒ ⇒ 清理后全局 max 回到原值 ⇒ ⇒ ⇒ 序号**没被推高**
    assert await _max_seq(factory) == seq_before


def test_detail_121_a_101_metadata_loadable():
    """加载 121-A-101 DETAIL 模板元数据"""
    from app.services.template_service import load_seed_metadata
    metadata = load_seed_metadata("detail_121_a_101")
    assert metadata["device_type"] == "ACHE"  # 空冷器
    assert metadata["column_count"] == 33
    assert metadata["htri_version"]


def test_detail_131_e_102_eor_metadata_loadable():
    from app.services.template_service import load_seed_metadata
    metadata = load_seed_metadata("detail_131_e_102_eor")
    assert metadata["device_type"] == "SHELL_TUBE"  # 管壳式
    assert metadata["column_count"] == 23