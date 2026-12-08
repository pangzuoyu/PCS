"""把**存量行**的基准大气压**冻结**（批 M · TODO-264 · 幂等）。

## 为什么需要这个脚本

批 M 给 `streams` / `stream_state_points` 加了**快照列 `atmosphere_pa`**
（迁移 `p10_014`）⇒ ⇒ ⇒ **新写入的行**自带基准（写入时钉死）
⇒ ⇒ ⇒ 事后改项目 BEDD 气压 ⇒ ⇒ ⇒ **新行不受影响**。

但**存量行**的列是 `NULL` ⇒ ⇒ ⇒ 读的时候回落「项目当前基准」
⇒ ⇒ ⇒ **改了 BEDD 气压之后，存量行还是会漂移** ⇒ ⇒ ⇒ 本脚本把存量行
**冻结**成**当前**的项目基准 ⇒ ⇒ ⇒ 从此**不再漂移**。

## 为什么回填在**脚本**里而不在**迁移**里

迁移里**不能 import app 代码**（app 以后改了 ⇒ 迁移行为跟着变 ⇒
老库重跑就变了）⇒ ⇒ ⇒ 回填的「基准怎么算」必须用 app 的**唯一真源**
（`app/services/atmosphere.py::atmosphere_pa_from_bedd`）⇒ ⇒ ⇒ 放脚本里。

## ⚠️ 冻结成「**当前**基准」的口径差

存量行**当初换算时用的基准没有落库** ⇒ ⇒ ⇒ 无法复原 ⇒ ⇒ ⇒
只能冻结成**当前**基准 ⇒ ⇒ ⇒ 若某项目在批 L 之后、跑本脚本之前改过
BEDD 气压 ⇒ ⇒ ⇒ 那批行的绝对含义与当初差一个常数（≤ 11.25 kPa）
⇒ ⇒ ⇒ 登记在批 M 计划 §尚未解决的问题第 2 条。

## 幂等

只处理 `atmosphere_pa IS NULL` 的行 ⇒ ⇒ ⇒ **重复跑无害**。

用法：

    cd pcs-backend
    uv run python scripts/backfill_atmosphere_pa.py
    uv run python scripts/backfill_atmosphere_pa.py --dry-run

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
from app.models.project import Stream, StreamStatePoint  # noqa: E402
from app.services.atmosphere import backfill_atmosphere_pa  # noqa: E402


async def _run(args: argparse.Namespace) -> int:
    """执行一次回填。返回进程退出码。"""
    factory = get_async_session_factory()
    async with factory() as session:
        pending_streams = (
            await session.execute(
                select(func.count())
                .select_from(Stream)
                .where(Stream.atmosphere_pa.is_(None))
            )
        ).scalar_one()
        pending_points = (
            await session.execute(
                select(func.count())
                .select_from(StreamStatePoint)
                .where(StreamStatePoint.atmosphere_pa.is_(None))
            )
        ).scalar_one()

        if args.dry_run:
            print(
                f"[DRY-RUN] 将冻结：streams {pending_streams} 行 · "
                f"stream_state_points {pending_points} 行"
                "（冻结成各项目**当前**的 BEDD 基准）"
            )
            return 0

        result = await backfill_atmosphere_pa(session)
        print(
            f"已冻结：streams {result['streams']} 行 · "
            f"stream_state_points {result['state_points']} 行"
        )
        if result["streams"] or result["state_points"]:
            print(
                "[NOTE] 冻结成的是**当前**的项目 BEDD 基准 ⇒ "
                "此后改 BEDD 气压不再影响这些行的绝对压力含义"
            )
        else:
            print("[NOTE] 没有待冻结的行（已冻结过，或库里没有存量行）")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="把存量行的基准大气压冻结成项目当前基准（批 M · 幂等）。",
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
