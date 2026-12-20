"""把批 4b（`TODO-026`）加列后的**存量行**并发令牌 + CIA 基线刷回来（幂等）。

## 为什么需要这个脚本

迁移 `p10_031`（试点 4 张）+ `p10_032`（铺开 3 张）给 **7 张**结果表加了
`data_sheet_json` 列（JSONB · 可空）⇒ ⇒ ⇒ **加列**带来**两处**存量行的过期值：

1. **存量行的 `record_hash` 过期** ——
   `compute_record_hash`（`app/services/calc_lineage.py`）遍历**全部**列
   （除 PK 与生命周期列）⇒ 加列 ⇒ 哈希载荷多了 `"data_sheet_json": None`
   ⇒ ⇒ ⇒ 库里存的 `record_hash` 与重算值不符 ⇒ ⇒ ⇒ 首次 `STALE_RESOLVED`
   会**误报** `hash_changed`。
2. **CIA 扫描集里那 3 张表的基线也过期** —— `VesselResult` / `CvResult` /
   `PumpResult` 在 CIA 扫描集里（`app/services/cia_engine.py::_CIA_SCAN_CLASSES`
   = `SOURCE_MODULE_SPECS` 的 8 个来源模块 + `PipingResult`）⇒ ⇒ ⇒ 比对基准是
   `data_lineage.change_diff_json["hash"]`（= `_compute_hash(record)`，
   **含全部非 PK 列**）⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 基准哈希也变 ⇒ ⇒ ⇒ 首轮 CIA
   扫描会把存量行**误标 STALE**。
   （其余 4 张表**不在**扫描集 ⇒ ⇒ ⇒ 它们的血缘基线没人读 ⇒ ⇒ ⇒ 不刷。）
   ⚠️ 同一行的 `change_diff_json["record_hash"]` 同样过期 ——
   `app/api/v1/change_impact.py` 拿它跟记录当前的 `record_hash` 比
   ⇒ ⇒ ⇒ **两个键都要刷**。

⇒ ⇒ ⇒ 本脚本做两件事：**重算 `record_hash`** + **刷新血缘基线**。

## ⚠️ 为什么回填在**脚本**里而不在**迁移**里

迁移里**不能 import app 代码**（app 以后改了 ⇒ 迁移行为跟着变 ⇒ 老库重跑
就变了）⇒ ⇒ ⇒ 「哈希怎么算」必须用 app 的**唯一真源**
（`app/services/calc_lineage.py` + `app/services/lineage.py`）⇒ ⇒ ⇒ 放脚本里。

## ⚠️ 刷新基线的口径

加列**不是内容变化**（新列存量一律 NULL ⇒ 用户的计算结果一字未改）
⇒ ⇒ ⇒ 基线刷成「按新 schema 重算的当前值」⇒ ⇒ ⇒ 语义 =
「这笔计算的结果至今没变过」⇒ ⇒ ⇒ **不误标 STALE**。
⚠️ 只刷**最新一条**血缘行（`occurred_at` 最新）—— 那正是 CIA 与
`change_impact` 读的那条 ⇒ ⇒ ⇒ 更早的血缘行保持原样（它们是「历史
时刻」的快照）。

## 幂等

`record_hash` 重算幂等（`compute_record_hash` 排除自身与生命周期列）
⇒ ⇒ ⇒ 基线刷新同样幂等（刷成同一个值）⇒ ⇒ ⇒ **重复跑无害**。

## ⚠️ 已知副作用

刷 `record_hash` ⇒ ⇒ ⇒ 客户端手里**缓存的旧令牌**与库里不再一致
⇒ ⇒ ⇒ 刷之前打开的编辑表单保存时会拿到 409 `RECORD_EDIT_CONFLICT`
⇒ ⇒ ⇒ 刷新页面即可（与批 Q 的 `atmosphere_pa` 回填同性质）。

## 用法

    cd pcs-backend
    uv run python scripts/backfill_data_sheet_json_record_hash.py
    uv run python scripts/backfill_data_sheet_json_record_hash.py --dry-run

⚠️ **先跑 `alembic upgrade head`**（脚本读的是 ORM 声明的列 ⇒ 列不存在会
直接报 `UndefinedColumnError`）。

⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from pathlib import Path
from typing import Any

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import func, inspect as sa_inspect, select  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402
from app.models.calc import (  # noqa: E402
    CostEstResult,
    CvResult,
    FiltrationResult,
    PumpResult,
    RestrictionResult,
    SepEquipResult,
    VesselResult,
)
from app.services.calc_lineage import (  # noqa: E402
    backfill_record_hash,
    compute_content_hash,
)
from app.services.lineage import LineageTracker, _compute_hash  # noqa: E402

#: 试点 4 张表（迁移 `p10_031`）
_PILOT_TABLES: tuple[tuple[type, str], ...] = (
    (FiltrationResult, "filtration_results"),
    (CostEstResult, "cost_est_results"),
    (SepEquipResult, "sep_equip_results"),
    (VesselResult, "vessel_results"),
)

#: 铺开 3 张表（迁移 `p10_032`）—— 与该迁移的 3 张表**逐字对应**
_ROLLOUT_TABLES: tuple[tuple[type, str], ...] = (
    (RestrictionResult, "restriction_results"),
    (CvResult, "cv_results"),
    (PumpResult, "pump_results"),
)

#: 全部 7 张表（两个迁移合起来）
_TABLES: tuple[tuple[type, str], ...] = _PILOT_TABLES + _ROLLOUT_TABLES

#: 需要刷新血缘基线的表 —— 全部 7 张结果表（加列后基线均可能被
#: CIA 扫描 / `change_impact` 读取 ⇒ 一律刷新；不再只限 3 张扫描表）。
_BASELINE_TABLES: tuple[type, ...] = tuple(model for model, _table in _TABLES)


def _pk_of(record: Any) -> uuid.UUID:
    """取记录主键 UUID（ORM mapper 的第 1 个主键列）。"""
    mapper = sa_inspect(type(record))
    if mapper is None:
        raise TypeError(f"cannot inspect mapper for {type(record).__name__}")
    return getattr(record, mapper.primary_key[0].name)


async def _refresh_lineage_baselines(session, model: type) -> int:
    """刷新 model 各行**最新真实 CALC 基线**（`hash` + `record_hash` + 条件 `content_hash`）。

    ⚠️ 只刷 `latest_baseline_many` 命中的 `source == "CALC"` 基线 ——
    CIA 的 STALE 标注行（`source == "CIA"`、无 `content_hash`）不碰。
    ⚠️ STALE 记录的**旧 hash-only 基线**跳过（刷了会让旧扫描口径自动恢复）；
    带 `content_hash` 的基线刷新内容哈希 ⇒ 同内容重算可正常自动恢复。
    """
    tracker = LineageTracker(session)
    rows = (await session.execute(select(model))).scalars().all()
    touched = 0
    for start in range(0, len(rows), 500):
        chunk = rows[start : start + 500]
        baselines = await tracker.latest_baseline_many(
            record_type=model.__name__,
            record_ids=[_pk_of(record) for record in chunk],
        )
        for record in chunk:
            baseline = baselines.get(_pk_of(record))
            if baseline is None or baseline.source != "CALC":
                continue
            diff = dict(baseline.change_diff_json or {})
            status = getattr(record, "sign_status", None)
            if hasattr(status, "value"):
                status = status.value
            has_content_hash = bool(diff.get("content_hash"))
            if status == "STALE" and not has_content_hash:
                continue
            diff["hash"] = _compute_hash(record)
            diff["record_hash"] = getattr(record, "record_hash", None)
            if has_content_hash:
                diff["content_hash"] = compute_content_hash(record)
            baseline.change_diff_json = diff
            touched += 1
    await session.flush()
    return touched


async def _run(args: argparse.Namespace) -> int:
    """执行一次回填。返回进程退出码。"""
    factory = get_async_session_factory()
    async with factory() as session:
        counts: dict[str, int] = {}
        for model, table in _TABLES:
            counts[table] = (
                await session.execute(select(func.count()).select_from(model))
            ).scalar_one()

        if args.dry_run:
            print("[DRY-RUN] 将重算 record_hash：")
            for _model, table in _TABLES:
                print(f"  · {table} {counts[table]} 行")
            print("[DRY-RUN] 将刷新血缘基线（仅 CALC 基线：hash + record_hash + content_hash）：")
            for model in _BASELINE_TABLES:
                print(f"  · {model.__tablename__} {counts[model.__tablename__]} 行")
            return 0

        hashes: dict[str, int] = {}
        for model, table in _TABLES:
            hashes[table] = await backfill_record_hash(session, model)

        baselines: dict[str, int] = {}
        for model in _BASELINE_TABLES:
            baselines[model.__tablename__] = await _refresh_lineage_baselines(
                session, model
            )

        await session.commit()

        print("已重算 record_hash：")
        for _model, table in _TABLES:
            print(f"  · {table} {hashes[table]} 行")
        print("已刷新血缘基线（hash + record_hash + content_hash）：")
        for model in _BASELINE_TABLES:
            table = model.__tablename__
            print(f"  · {table} {baselines[table]} 行")
        print(
            "[NOTE] 加列 ⇒ 存量行的哈希过期 ⇒ 不刷会误报 hash_changed / 误标 STALE"
        )
        print(
            "[NOTE] 刷完后客户端缓存的旧令牌失效 ⇒ "
            "刷新页面再编辑（否则 409 RECORD_EDIT_CONFLICT）"
        )
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "刷批 4b 加列（data_sheet_json）后过期掉的 record_hash 与血缘基线"
            "（幂等）。"
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只回显将要处理多少行，不写库",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 回填失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
