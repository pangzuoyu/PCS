"""真库车道的**库自检**（幂等）—— 建库 + 对齐到 head。

由 `scripts/pytest_pcs_test.sh` 在跑测试**之前**调用 ⇒ ⇒ 车道**自给自足**
⇒ ⇒ 不需要人先手动建库/跑迁移（⇒ ⇒ 「机制」而不是「叮嘱」）。

## 为什么必须自检

- 库名必须是 **`pcs_test`** ⇒ `tests/lane_guards.pcs_test_only` 的守卫**只看库名**
  ⇒ ⇒ 5433 上的 `pcs_test` 与 5432 上的 `pcs_test` 都算命中。
- 迁移改了 schema 而库没跟上 ⇒ ⇒ 车道里的用例会因「表/列不存在」红
  ⇒ ⇒ ⇒ **每次跑车道都对齐到 head**（幂等、便宜）。

## ⚠️ 口令只在环境变量里（不进命令行）

URL 由 `POSTGRES_USER` / `POSTGRES_PASSWORD` / `PG_PORT` / `PG_DB_NAME` 在**进程内**拼。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.lane_db import (  # noqa: E402
    create_database,
    database_exists,
    database_url,
    run_alembic,
)


def main() -> int:
    user = os.environ.get("POSTGRES_USER") or "pcs"
    password = os.environ.get("POSTGRES_PASSWORD") or "pcs_dev"
    port = os.environ.get("PG_PORT") or "5433"
    name = os.environ.get("PG_DB_NAME") or "pcs_test"

    url = database_url(user, password, port, name)
    try:
        exists = database_exists(url, name)
    except Exception as exc:  # noqa: BLE001 —— 连不上 ⇒ 给出**可执行**的提示
        print(
            f"FAIL: 连不上 PG 实例 :{port}（{type(exc).__name__}）\n"
            f"      ⇒ ⇒ 起 lane 实例：docker compose --profile pg up -d",
            file=sys.stderr,
        )
        raise

    if not exists:
        create_database(url, name)
        print(f"[lane] 已建库 {name} @ localhost:{port}")

    run_alembic(url, "upgrade", "head")
    print(f"[lane] {name} 已对齐 alembic head")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
