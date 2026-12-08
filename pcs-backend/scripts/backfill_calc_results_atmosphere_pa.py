"""把**存量计算结果行**的基准大气压**冻结**（批 Q · TODO-269 · 幂等）。

## 为什么需要这个脚本

批 Q 给 `psychro_results` / `cooling_tower_results` 加了**快照列
`atmosphere_pa`**（迁移 `p10_015`）⇒ ⇒ ⇒ **新写入的行**自带基准
（写入时由 service **服务端钉死**）⇒ ⇒ ⇒ 事后改项目 BEDD 气压
⇒ ⇒ ⇒ **新行不受影响**。

但**存量行**的列是 `NULL` ⇒ ⇒ ⇒ 读的时候回落「项目当前基准」
⇒ ⇒ ⇒ 改了 BEDD 气压之后存量行还是会漂移 ⇒ ⇒ ⇒ 本脚本把存量行
**冻结**成**当前**的项目基准 ⇒ ⇒ ⇒ 从此**不再漂移**。

## ⚠️ 为什么还要**重算 record_hash**

`compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒ 存量行的
哈希载荷变了 ⇒ ⇒ ⇒ 库里存的 `record_hash` **过期** ⇒ ⇒ ⇒ 首次
STALE_RESOLVED 会**误报** `hash_changed` ⇒ ⇒ ⇒ 脚本里一并重算。

## 为什么回填在**脚本**里而不在**迁移**里

迁移里**不能 import app 代码**（app 以后改了 ⇒ 迁移行为跟着变 ⇒
老库重跑就变了）⇒ ⇒ ⇒ 回填的「基准怎么算」必须用 app 的**唯一真源**
（`app/services/atmosphere.py`）⇒ ⇒ ⇒ 放脚本里。

## ⚠️ 冻结成「**当前**基准」的口径差

存量行**当初算的时候用的基准没有落库** ⇒ ⇒ ⇒ 无法复原 ⇒ ⇒ ⇒
只能冻结成**当前**基准（与批 M 同一口径）⇒ ⇒ ⇒ 这是**已知的口径差**。

## 幂等

只处理 `atmosphere_pa IS NULL` 的行；`record_hash` 重算本身幂等
⇒ ⇒ ⇒ **重复跑无害**。

用法：

    cd pcs-backend
    uv run python scripts/backfill_calc_results_atmosphere_pa.py
    uv run python scripts/backfill_calc_results_atmosphere_pa.py --dry-run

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
    backfill_calc_results_atmosphere_pa,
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
                    .where(PsychroResult.atmosphere_pa.is_(None))
                )
            ).scalar_one(),
            "cooling_tower_results": (
                await session.execute(
                    select(func.count())
                    .select_from(CoolingTowerResult)
                    .where(CoolingTowerResult.atmosphere_pa.is_(None))
                )
            ).scalar_one(),
        }

        if args.dry_run:
            print(
                f"[DRY-RUN] 将冻结：psychro_results {pending['psychro_results']} 行 · "
                f"cooling_tower_results {pending['cooling_tower_results']} 行"
                "（冻结成各项目**当前**的 BEDD 基准）"
            )
            return 0

        result = await backfill_calc_results_atmosphere_pa(session)
        print(
            f"已冻结：psychro_results {result['psychro_results']} 行 · "
            f"cooling_tower_results {result['cooling_tower_results']} 行"
        )
        print(
            "已重算 record_hash："
            f"psychro_results {result['psychro_results_hashes']} 行 · "
            f"cooling_tower_results {result['cooling_tower_results_hashes']} 行"
            "（加列 ⇒ 存量行哈希过期 ⇒ 不重算会误报 hash_changed）"
        )
        if any(result[k] for k in _TABLES):
            print(
                "[NOTE] 冻结成的是**当前**的项目 BEDD 基准 ⇒ "
                "此后改 BEDD 气压不再影响这些行的绝对含义"
            )
        else:
            print("[NOTE] 没有待冻结的行（已冻结过，或库里没有存量行）")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="把存量计算结果行的基准大气压冻结成项目当前基准（批 Q · 幂等）。",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只回显将要冻结多少行，不写库",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 回填失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
