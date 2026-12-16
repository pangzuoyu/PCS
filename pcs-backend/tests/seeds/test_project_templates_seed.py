"""`scripts/seed_project_templates.py` 的测试（裁决实施批 E · H3）。

## 为什么要有这条

裁决实施批 E 之前，seed 脚本**直接写** `ProjectTemplate(...)`
⇒ ⇒ ⇒ **不建配置资产** ⇒ ⇒ ⇒ `project_templates.asset_id IS NULL`
⇒ ⇒ ⇒ 模板的治理端点（submit / approve / publish）**一律 409
`TEMPLATE_NO_ASSET`** ⇒ ⇒ ⇒ 模板**永远不可运营**。

⇒ ⇒ ⇒ 现在 seed 走**治理层的建模板路径**
（`ProjectTemplateGovernance.create_with_config_asset`）⇒ ⇒ ⇒ 资产 + 版本
+ `asset_id` **同事务**落库 ⇒ ⇒ ⇒ 且三处状态一致（E1 单一真相源）。

⚠️ **存量模板**（脚本重跑）⇒ ⇒ ⇒ 走 `ensure_config_asset` 补建 / 同步
⇒ ⇒ ⇒ 幂等 ⇒ ⇒ ⇒ 重跑不报错、不重复建资产。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config_domain import ConfigAsset, ConfigVersion, ProjectTemplate

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _BACKEND_ROOT / "scripts" / "seed_project_templates.py"


def _load_seed_module():
    """按**文件路径**加载 seed 脚本（它不在包内 ⇒ 不能直接 import）。"""
    if str(_BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(_BACKEND_ROOT))
    spec = importlib.util.spec_from_file_location("seed_project_templates", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.asyncio
async def test_seed_creates_template_with_config_asset(db_session: AsyncSession):
    """⚠️ **seed 出来的模板有资产、有版本、状态是 PUBLISHED**（H3）。"""
    seed = _load_seed_module()
    await seed._seed(db_session, dry_run=False)

    tpl = (
        await db_session.execute(
            select(ProjectTemplate).where(ProjectTemplate.name == seed.TPL_A_NAME)
        )
    ).scalar_one()

    # ⚠️ **资产**（`asset_id` 不为 NULL ⇒ ⇒ ⇒ 治理端点不会 409）
    assert tpl.asset_id is not None, "seed 建的模板没有配置资产 ⇒ ⇒ ⇒ 不可运营"
    asset = await db_session.get(ConfigAsset, tpl.asset_id)
    assert asset is not None
    assert asset.category == "CATEGORY_1"
    assert asset.asset_subtype == "PROJECT_TEMPLATE"

    # ⚠️ **三处状态一致**（E1 单一真相源：资产 = 真相源 · 模板 = 镜像列）
    assert asset.status == "PUBLISHED"
    assert tpl.status == asset.status

    # ⚠️ **版本快照**
    versions = (
        await db_session.execute(
            select(ConfigVersion).where(ConfigVersion.asset_id == asset.asset_id)
        )
    ).scalars().all()
    assert len(versions) == 1
    assert versions[0].version_code == asset.current_version
    assert versions[0].status == asset.status


@pytest.mark.asyncio
async def test_seed_is_idempotent(db_session: AsyncSession):
    """⚠️ **重跑不炸、不重复建资产**（幂等 ⇒ ⇒ ⇒ 运维脚本可反复跑）。"""
    seed = _load_seed_module()
    await seed._seed(db_session, dry_run=False)
    await seed._seed(db_session, dry_run=False)

    tpls = (
        await db_session.execute(
            select(ProjectTemplate).where(ProjectTemplate.name == seed.TPL_A_NAME)
        )
    ).scalars().all()
    assert len(tpls) == 1

    assets = (
        await db_session.execute(
            select(ConfigAsset).where(ConfigAsset.asset_subtype == "PROJECT_TEMPLATE")
        )
    ).scalars().all()
    # ⚠️ **模板 2 条 ⇒ 资产 2 条**（**一模板一资产** · E1）
    all_tpls = (await db_session.execute(select(ProjectTemplate))).scalars().all()
    assert len(all_tpls) == 2
    assert len(assets) == len(all_tpls), (
        f"重跑后资产数 ≠ 模板数：{len(assets)} vs {len(all_tpls)}"
        " ⇒ ⇒ ⇒ 「一模板一资产」破了"
    )
