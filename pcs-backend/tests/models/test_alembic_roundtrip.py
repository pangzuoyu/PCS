"""P3.x SIM-39 / TODO-040: Alembic migration round-trip 单测（可逆段）。

范围（CLOSE-REPORT TODO-040）：
- 验证 head ↔ 不可逆锚点之间的迁移链 round-trip（downgrade → upgrade）
- 锚点 = p3sim_stream_sign_status_extend（PG enum ADD VALUE 不可 DROP VALUE，
  其 downgrade 抛 NotImplementedError，round-trip 不得跨越）
- 该设计覆盖 head 侧全部新迁移（P3.x SIM 批次活跃段）的可逆性

跑法：`bash scripts/pytest_pcs_test.sh`（真库车道 · 库名 `pcs_test`）。

安全守卫：仅当 database_url 指向 pcs_test 才执行（防误降 pcs 开发库）。
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from scripts.lane_db import create_database, drop_database, run_alembic
from tests.lane_guards import pcs_test_only

# 不可逆锚点：enum ADD VALUE 迁移（round-trip 下界，不 downgrade 它本身）
IRREVERSIBLE_ANCHOR = "p3sim_stream_sign_status_extend"

BACKEND_DIR = Path(__file__).resolve().parents[2]

# 安全守卫：round-trip 仅允许 pcs_test 库（防误降 pcs 开发库）
_ONLY_PCS_TEST = pcs_test_only(
    "round-trip 仅允许 pcs_test 库（防误降 pcs 开发库）；跑法：bash scripts/pytest_pcs_test.sh"
)


def _alembic_config() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return cfg


def _url_with_db(base_url: str, db_name: str) -> str:
    """同一台服务器上的另一个库（口令原样保留，不进命令行）。"""
    return make_url(base_url).set(database=db_name).render_as_string(hide_password=False)


# ============================================================================
# 可逆段 round-trip（TODO-040 核心）
# ============================================================================


@_ONLY_PCS_TEST
def test_reversible_segment_roundtrip() -> None:
    """head → downgrade 到不可逆锚点 → upgrade head：版本还原 + schema 抽查。

    ⚠️ **每次现建一个空 scratch 库**（2026-12-06 改）—— 过去这个用例直接跑在
    **环境库**上 ⇒ ⇒ 结果**依赖库里有没有数据**：
    只要有 1 行 `piping_results` 引用 `pipe_classes.CS-STD`
    ⇒ ⇒ `p10_002.downgrade()` 删 `CS-STD` ⇒ ⇒ 撞 FK ⇒ ⇒ 用例红。
    ⇒ ⇒ 现在跑在**空库**上 ⇒ ⇒ **与数据无关** ⇒ ⇒ 不会「随库变脏而再次失效」。

    ⚠️ scratch 库建在**车道所在的那台实例**上（`:5433` 的 lane 实例）⇒ ⇒
    跑完即删 ⇒ ⇒ 开发实例（`:5432`）一个字节都不碰。
    """
    cfg = _alembic_config()
    script = ScriptDirectory.from_config(cfg)
    head = script.get_current_head()

    if head == IRREVERSIBLE_ANCHOR:
        pytest.skip("head 即不可逆锚点，无可逆段")

    lane_url = get_settings().database_url
    scratch_name = f"pcs_rt_{uuid.uuid4().hex[:10]}"
    scratch_url = _url_with_db(lane_url, scratch_name)
    create_database(lane_url, scratch_name)
    try:
        # 空库 → head → downgrade 到锚点（不含锚点自身）→ 再升回 head
        run_alembic(scratch_url, "upgrade", "head")
        run_alembic(scratch_url, "downgrade", IRREVERSIBLE_ANCHOR)
        run_alembic(scratch_url, "upgrade", "head")

        # DB 版本还原 + schema 抽查（同步 engine 直查，与 alembic 驱动一致）
        engine = create_engine(scratch_url)
        try:
            with engine.connect() as conn:
                version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                stream_cols = {
                    row[0]
                    for row in conn.execute(
                        text(
                            "SELECT column_name FROM information_schema.columns "
                            "WHERE table_name = 'streams'"
                        )
                    )
                }
                enum_labels = {
                    row[0]
                    for row in conn.execute(
                        text("SELECT unnest(enum_range(NULL::streamsignstatus))::text")
                    )
                }
        finally:
            engine.dispose()
    finally:
        drop_database(lane_url, scratch_name)

    assert version == head, f"round-trip 后版本未还原：{version} != {head}"
    # SIM-34 新列仍在（round-trip 不破坏 head schema）
    assert "rvp" in stream_cols, "SIM-34 rvp 列缺失（round-trip 破坏 schema？）"
    assert "distillation_curves" in stream_cols, (
        "SIM-34 distillation_curves 列缺失（round-trip 破坏 schema？）"
    )
    # 锚点迁移未被跨越：enum 仍 9 态
    expected = {
        "DRAFT", "IN_APPROVAL", "CHECKED", "OBSOLETE",
        "CHECK_REJECTED", "STALE", "CHANGE_PENDING", "CHANGED",
        "REVERSAL_PENDING",
    }
    assert enum_labels == expected, f"enum 9 态漂移：{enum_labels ^ expected}"


# ============================================================================
# 不可逆锚点契约（纯函数，无 DB）
# ============================================================================


def test_enum_migration_downgrade_raises_not_implemented() -> None:
    """锚点迁移 downgrade 抛 NotImplementedError（PG enum ADD VALUE 不可逆）。"""
    import importlib.util

    mod_path = (
        BACKEND_DIR / "alembic" / "versions"
        / "p3_sim_stream_sign_status_extend.py"
    )
    spec = importlib.util.spec_from_file_location(
        "p3_sim_stream_sign_status_extend", mod_path,
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with pytest.raises(NotImplementedError, match="不可逆"):
        mod.downgrade()
