"""直查库验证（裁决实施批 I 批末闸门用 · **一库一进程**）。

⚠️ `alembic check` **只比「当前连接的那个库」** ⇒ ⇒ ⇒ 跨库漂移不在它视野里
⇒ ⇒ ⇒ 必须**直查库**：`alembic_version` / CHECK 约束 / 索引。

用法（口令**不落命令行**）：
    uv run python scripts/_verify_batch_i_dbs.py pcs
    uv run python scripts/_verify_batch_i_dbs.py pcs_test
"""
from __future__ import annotations

import os
import re
import sys

from dotenv import dotenv_values

TARGET = sys.argv[1] if len(sys.argv) > 1 else "pcs"

url = dotenv_values(".env")["DATABASE_URL"]
derived = re.sub(r"/[^/?]+(\?|$)", f"/{TARGET}\\1", url)
if derived == url and f"/{TARGET}" not in url:
    print(f"❌ 派生失败：{url!r}", file=sys.stderr)
    sys.exit(2)

os.environ["DATABASE_URL"] = derived

import asyncio  # noqa: E402

from sqlalchemy import text  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402

QUERIES = {
    "alembic_version": "select version_num from alembic_version",
    "data_lineage_source_chk": (
        "select conname, pg_get_constraintdef(oid) from pg_constraint "
        "where conname = 'data_lineage_source_chk'"
    ),
    "ix_audit_logs_resource_type_resource_id": (
        "select indexname, indexdef from pg_indexes "
        "where indexname = 'ix_audit_logs_resource_type_resource_id'"
    ),
    "data_lineage_rows": "select source, count(*) from data_lineage group by source",
}


async def main() -> int:
    factory = get_async_session_factory()
    async with factory() as session:
        print(f"=== 直查库：{TARGET} ===")
        for label, sql in QUERIES.items():
            rows = (await session.execute(text(sql))).all()
            print(f"-- {label}: {rows}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
