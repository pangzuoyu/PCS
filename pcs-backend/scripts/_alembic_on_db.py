"""在**指定库**上跑 alembic（**一库一进程** · 裁决实施批 I 闸门用）。

⚠️ **为什么必须一库一进程**：`alembic/env.py` 里 `settings.database_url` 是
**pydantic 缓存实例** ⇒ ⇒ ⇒ 同一进程内第二次改 `os.environ['DATABASE_URL']`
**不生效** ⇒ ⇒ ⇒ 第二遍连的仍是第一个库 ⇒ ⇒ ⇒ 而 `upgrade` 幂等 ⇒ ⇒ ⇒
两遍输出**无法区分** ⇒ ⇒ ⇒ 「两库都到 head」可能是**假证据**。

⚠️ **绝不用 `Config.set_main_option('sqlalchemy.url', …)`** —— `alembic/env.py:18`
会 `config.set_main_option("sqlalchemy.url", settings.database_url)` **覆盖**你
设的值 ⇒ ⇒ ⇒ 所有命令照旧跑在**开发库**上。

用法（口令**不落命令行** · 只在进程内从 `.env` 派生）：

```bash
uv run python scripts/_alembic_on_db.py pcs
uv run python scripts/_alembic_on_db.py pcs_test
```
"""

from __future__ import annotations

import os
import re
import sys

from dotenv import dotenv_values

TARGET = sys.argv[1] if len(sys.argv) > 1 else "pcs"

url = dotenv_values(".env")["DATABASE_URL"]
# 只换库名（保留端口 / 参数 / 口令）
derived = re.sub(r"/[^/?]+(\?|$)", f"/{TARGET}\\1", url)
if derived == url and f"/{TARGET}" not in url:
    print(f"❌ 派生失败：{url!r} → {derived!r}", file=sys.stderr)
    sys.exit(2)

# ⚠️ 必须在**导入 app / alembic env 之前**设 ⇒ pydantic 首次读环境变量即生效。
os.environ["DATABASE_URL"] = derived

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from alembic.util import CommandError  # noqa: E402

cfg = Config("alembic.ini")
print(f"=== 目标库：{TARGET} ===")
command.upgrade(cfg, "head")
command.current(cfg)
try:
    command.check(cfg)
except CommandError as exc:
    # ⚠️ CLI 的退出码是 **255**（不是 1）⇒ 这里必须**逐字**对齐。
    print(f"=== alembic check 失败：{exc}（退出码 255）===", file=sys.stderr)
    sys.exit(255)
print("=== alembic check 通过（退出码 0 · 无漂移）===")
sys.exit(0)
