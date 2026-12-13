"""`report_files.dup_of` —— **复用指针**列（评审 IMPORTANT · bug-2374 遗留 ①）。

## 为什么需要这一列

「**同内容重复生成**」（同一个参数再点一次）时：

- `POST /report/generate` 在**入队时**建一行 PENDING，并把它的
  `report_file_id` 回给调用方 —— 契约里明写那是**轮询的必需品**
  （`ReportGenerateResponse`）；
- worker 渲染完发现**内容指纹已存在**（`report_files.content_hash` **UNIQUE**）
  ⇒ ⇒ ⇒ 自己那一行**不能**变成成品。

原先的处置是「**删掉自己的占位行**、返回既有那一行」⇒ ⇒ ⇒ 调用方拿 202 里
那个 id 去轮询 `/report/{id}/status` ⇒ ⇒ ⇒ **永久 404** ⇒ ⇒ ⇒ **契约被违反**。
（触发条件只是「再点一次」，不需要任何异常状态。）

⇒ 处置：那一行**不删** ⇒ 改成**指向成品那一行的指针行** ⇒ ⇒ ⇒ 调用方的 id
**照样解析**（状态 / 下载 / 哈希端点都跟到成品那一行）。

## ⚠️ 为什么**不能**把指针塞进 `content_hash`

- `content_hash` 是 `String(64)` 且 **UNIQUE** ⇒ ⇒ ⇒ 指针值必须**逐行唯一**
  （同一个成品的第 2 次、第 3 次重复各要一行）⇒ ⇒ ⇒ 「目标 id + 自身 id」
  两个 UUID（36 + 36）**塞不进 64 位** ⇒ ⇒ ⇒ 只能另起一列。
- `data_version` 也不行：它的语义是「**登记时冻结的数据版本**」（A1 裁决）
  ⇒ ⇒ ⇒ 塞进去就是**两字段语义塌陷**（评审 #14 同款）。

## ⚠️ 刻意**不加 FK**

这是**自引用**（指回同一张表的 `report_file_id`）⇒ ⇒ ⇒ 加了 `ondelete=CASCADE`
会把指针行连同成品一起删掉 ⇒ ⇒ ⇒ 与 `project_id` 那条「刻意无 FK」的
理由同族（`app/models/report.py::ReportFile` 的类 docstring）。

## ⚠️ 改 schema ⇒ 部署前置

`alembic check` 在**两库**（`pcs` / `pcs_test`）**各跑一次**（**独立进程** ——
pydantic settings 是缓存实例 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**），
且**直查库**确认 `alembic_version` 真的变了（CLAUDE.md「漂移盲区」）。

## Revision

`revision = p10_020`，`down_revision = p10_019`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_020"
down_revision = "p10_019"
branch_labels = None
depends_on = None

_TABLE = "report_files"
_COLUMN = "dup_of"


def upgrade() -> None:
    """加一列可空的 UUID（幂等：已存在就跳过）。

    ⚠️ **可空**且**无默认值** ⇒ ⇒ ⇒ 不重写存量行 ⇒ ⇒ ⇒ 大表上也是
    「加列不锁表」的那条路（PG 11+ 的 `ADD COLUMN` 本就不重写表）。
    """
    op.execute(f"ALTER TABLE {_TABLE} ADD COLUMN IF NOT EXISTS {_COLUMN} UUID")


def downgrade() -> None:
    """删列（幂等）。"""
    op.execute(f"ALTER TABLE {_TABLE} DROP COLUMN IF EXISTS {_COLUMN}")
