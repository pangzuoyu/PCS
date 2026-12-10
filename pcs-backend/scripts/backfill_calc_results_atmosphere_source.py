"""把**存量计算结果行**的**基准来源**补齐（批 S2j · TODO-271 · 幂等）。

## 为什么需要这个脚本

批 S2j 给 `psychro_results` / `cooling_tower_results` 加了
**`atmosphere_source`**（迁移 `p10_016`）⇒ ⇒ ⇒ **新写入的行**自带
来源（写入时由 service **服务端钉死**）⇒ ⇒ ⇒ 事后能答
「这行算的是项目 BEDD 还是标准回落」。

但**存量行**的列是 `NULL` ⇒ ⇒ ⇒ 本脚本把存量行**补齐**成
**各项目当前**的来源（`PROJECT_BEDD` / `STANDARD`）⇒ ⇒ ⇒ 幂等。

## ⚠️ 为什么还要**重算 record_hash**

`compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒ 存量行的
哈希载荷变了 ⇒ ⇒ ⇒ 库里存的 `record_hash` **过期** ⇒ ⇒ ⇒ 首次
STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 脚本里一并重算。

## ⚠️ 存量行的 `merkel_integral` **重算不了**

存量行**没有 Merkel 入参**（那 4 列是批 S2j 才加的）⇒ ⇒ ⇒ 无法复算
⇒ ⇒ ⇒ 只能留原值 ⇒ ⇒ ⇒ 脚本**报告**这批行数（`--` 打印）
⇒ ⇒ ⇒ 这是**已知的口径差**（与批 M / 批 Q 同族）。

## 为什么回填在**脚本**里而不在**迁移**里

迁移里**不能 import app 代码**（app 以后改了 ⇒ 迁移行为跟着变 ⇒
老库重跑就变了）⇒ ⇒ ⇒ 回填的「来源怎么算」必须用 app 的**唯一真源**
（`app/services/atmosphere.py`）⇒ ⇒ ⇒ 放脚本里。

## 幂等

只处理 `atmosphere_source IS NULL` 的行；`record_hash` 重算本身幂等
⇒ ⇒ ⇒ **重复跑无害**。

用法：

    cd pcs-backend
    uv run python scripts/backfill_calc_results_atmosphere_source.py
    uv run python scripts/backfill_calc_results_atmosphere_source.py --dry-run

⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import func, select  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402
from app.models.calc import CoolingTowerResult, PsychroResult  # noqa: E402
from app.services.atmosphere import (  # noqa: E402
    backfill_calc_results_atmosphere_source,
)

_TABLES = ("psychro_results", "cooling_tower_results")


async def _run(args: argparse.Namespace) -> int:
    """执行一次回填。返回进程退出码。"""
    factory = get_async_session_factory()
    async with factory() as session:
        pending = {
            "psychro_results": (
                await session.execute(
                    select(func.count())
                    .select_from(PsychroResult)
                    .where(PsychroResult.atmosphere_source.is_(None))
                )
            ).scalar_one(),
            "cooling_tower_results": (
                await session.execute(
                    select(func.count())
                    .select_from(CoolingTowerResult)
                    .where(CoolingTowerResult.atmosphere_source.is_(None))
                )
            ).scalar_one(),
        }
        unrecomputable = (
            await session.execute(
                select(func.count())
                .select_from(CoolingTowerResult)
                .where(
                    CoolingTowerResult.merkel_integral.is_not(None),
                    CoolingTowerResult.merkel_t1_c.is_(None),
                )
            )
        ).scalar_one()

        if args.dry_run:
            print(
                f"[DRY-RUN] 将补齐：psychro_results {pending['psychro_results']} 行 · "
                f"cooling_tower_results {pending['cooling_tower_results']} 行"
                "（按各项目**当前**的 BEDD 气压来源）"
            )
            print(
                f"[DRY-RUN] 存量 `merkel_integral` **无法复算**（没有入参）："
                f"{unrecomputable} 行 ⇒ ⇒ ⇒ 保留原值"
            )
            return 0

        result = await backfill_calc_results_atmosphere_source(session)
        print(
            f"已补齐：psychro_results {result['psychro_results']} 行 · "
            f"cooling_tower_results {result['cooling_tower_results']} 行"
        )
        print(
            "已重算 record_hash："
            f"psychro_results {result['psychro_results_hashes']} 行 · "
            f"cooling_tower_results {result['cooling_tower_results_hashes']} 行"
            "（加列 ⇒ 存量行哈希过期 ⇒ 不重算会误报 hash_changed）"
        )
        if result["merkel_integral_unrecomputable"]:
            print(
                "[NOTE] ⚠️ 存量 `merkel_integral` **无法复算**（没有 Merkel 入参）："
                f"{result['merkel_integral_unrecomputable']} 行 ⇒ ⇒ ⇒ 保留原值"
                "（**已知的口径差** · 与批 M / 批 Q 同族）"
            )
        if any(result[k] for k in _TABLES):
            print(
                "[NOTE] 补齐成的是**当前**的项目 BEDD 来源 ⇒ "
                "此后改 BEDD 气压不再影响这些行的来源标记"
            )
        else:
            print("[NOTE] 没有待补齐的行（已补齐过，或库里没有存量行）")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="补齐存量计算结果行的基准来源列（批 S2j · 幂等）。",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只回显将要补齐多少行，不写库",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 回填失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
