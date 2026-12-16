"""回填存量 `report_files.file_sha256`（`TODO-297` · 裁决实施批 I · T8）。

## 为什么需要这个脚本

`report_files.file_sha256`（迁移 `p10_022`）是「**渲染后字节**的 sha256」
⇒ ⇒ ⇒ 现场 `verify` 端点靠它比对「纸上那份」与「库里那份」。

⚠️ **存量行没有这一列的值**（列是后加的）⇒ ⇒ ⇒ `verify` 只能拿 canonical
`content_hash` 去比文件字节 ⇒ ⇒ ⇒ 两边**永不相等** ⇒ ⇒ ⇒ `match` 恒 `false`
⇒ ⇒ ⇒ 现场完整性校验**形同虚设**。

⇒ 本脚本按 `file_path` **只读**磁盘算 sha256 回填。

## ⚠️ **只读**（本脚本的第一纪律）

- **只 `open(path, "rb")`** ⇒ ⇒ ⇒ **绝不重写**报表文件（报表是交付物，重写即毁证据）。
- 文件不在磁盘 ⇒ **留 `NULL`**（不是写空串、不是写「文件丢失」哨兵值）
  ⇒ ⇒ ⇒ 「无法校验」仍与「不一致」分得开。
- **默认 dry-run** ⇒ ⇒ ⇒ 要写库必须显式 `--apply`。
- 路径逃逸（`file_path` 指向存储根之外）⇒ **当 missing 处理**（不读、不写）。

## 计数口径

| 计数 | 含义 |
|---|---|
| `skipped` | 已有 `file_sha256` 的行 ⇒ **不动**（幂等）|
| `filled` | 能算出来（dry-run 下 = **将会**回填的行数）|
| `missing` | 文件不在磁盘 / 路径逃逸 ⇒ **留 NULL** |

## 用法

    cd pcs-backend
    uv run python scripts/backfill_report_file_sha256.py            # dry-run（默认）
    uv run python scripts/backfill_report_file_sha256.py --apply    # 真写库

⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import hashlib
import sys
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import func, select  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402
from app.models.report import ReportFile  # noqa: E402
from app.services.report.paths import storage_root  # noqa: E402

#: 分块读文件的块大小（报表可达几十 MB ⇒ 不整块进内存）。
_CHUNK = 1024 * 1024


def sha256_file(path: Path) -> str:
    """只读算文件的 sha256（**只开 `rb`** ⇒ 绝不改文件）。"""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def resolve_under(root: Path, relpath: str) -> Path | None:
    """把相对路径解析到磁盘；**逃出存储根 ⇒ 返回 None**（不读不写）。

    ⚠️ 与 `app/services/report/paths.py::resolve_path` 语义一致，但**不依赖
    settings** ⇒ ⇒ ⇒ 单测能传临时目录。
    """
    root = root.resolve()
    candidate = (root / relpath).resolve()
    if candidate != root and root not in candidate.parents:
        return None
    return candidate


async def backfill(
    session,
    *,
    apply: bool = False,
    root: Path | None = None,
) -> dict[str, int]:
    """扫 `report_files` ⇒ 回填 `file_sha256` ⇒ 返回计数。

    Args:
        apply: `False` = **dry-run**（只算不写）；`True` = 写库并 commit。
        root: 存储根（默认取 `settings.report_storage_dir`）。

    Returns:
        ``{"skipped": …, "filled": …, "missing": …}``。
    """
    root = root if root is not None else storage_root()

    skipped = (
        await session.execute(
            select(func.count())
            .select_from(ReportFile)
            .where(ReportFile.file_sha256.isnot(None))
        )
    ).scalar_one()

    rows = (
        (
            await session.execute(
                select(ReportFile).where(ReportFile.file_sha256.is_(None))
            )
        )
        .scalars()
        .all()
    )

    filled = 0
    missing = 0
    for row in rows:
        target = resolve_under(root, row.file_path)
        if target is None or not target.is_file():
            missing += 1
            continue
        digest = sha256_file(target)
        if apply:
            row.file_sha256 = digest
        filled += 1

    if apply and filled:
        await session.commit()

    return {"skipped": skipped, "filled": filled, "missing": missing}


async def _run(args: argparse.Namespace) -> int:
    factory = get_async_session_factory()
    async with factory() as session:
        result = await backfill(session, apply=args.apply)
    mode = "已回填" if args.apply else "[DRY-RUN] 将回填"
    print(
        f"{mode}：filled={result['filled']} · skipped={result['skipped']} · "
        f"missing={result['missing']}"
    )
    if result["missing"]:
        print(
            "[NOTE] missing 的行**留 NULL** ⇒ 现场校验仍显示「无法校验」"
            "（≠「不一致」）"
        )
    if not args.apply:
        print("[NOTE] 这是 dry-run ⇒ **没有写库**（要写库请加 --apply）")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="回填存量 report_files.file_sha256（只读磁盘 · 默认 dry-run）。",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="真写库（默认只算不写）",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 回填失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
