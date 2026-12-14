"""p10_022：`report_files` 加 `file_sha256` 列（渲染后字节的摘要 · TODO-295）。

## 为什么（TODO-295 · 裁决 2026-12-14 选 ①「另存一列」）

`GET /report/{id}/verify` 的 `match` 答的是「**这份登记过的文件，在磁盘上还是
原样吗**」⇒ ⇒ ⇒ 唯一可执行的办法是**重算磁盘文件的 sha256**，与**登记时**
的字节摘要比。

⚠️ 而此前**没有**那一列 ⇒ ⇒ ⇒ 只能拿 `content_hash` 顶 ⇒ ⇒ ⇒ 而
`content_hash` 是 **canonical 内容摘要**（`report_service._content_hash`：
Blocks + style + output_format + ctx ⇒ **刻意不哈希渲染字节**）⇒ ⇒ ⇒
两边**永不相等** ⇒ ⇒ ⇒ `match` 对任何真文件**恒为 false**。

⇒ ⇒ ⇒ 现场人员看到 `match=false` **无从判断**「文件被改过」还是「这个校验
坏了」⇒ ⇒ ⇒ 端点 docstring 说的「唯一可执行的校验」**形同虚设**。

⇒ 处置：**另存一列** `file_sha256`（渲染后字节的 sha256）⇒ ⇒ ⇒
`content_hash` 的语义**一个字不动** ⇒ ⇒ ⇒ 审计端点的 `record_hash_digest`
不受影响 ⇒ ⇒ ⇒ 去重语义不受影响。

⚠️ **为什么不给 `content_hash` 换语义**（裁决 ② 被否）：那一列 **UNIQUE**
且是**去重键**（SPEC §2.5「文件不可变性」）⇒ ⇒ ⇒ 改语义 = 改去重行为
⇒ ⇒ ⇒ 且它是**审计凭据**（ADR-0031 落库约定）⇒ ⇒ ⇒ 代价远大于收益。

## 为什么**可空**

存量行（本迁移之前登记的文件）**没有**字节摘要 ⇒ ⇒ ⇒ 若 `NOT NULL` ⇒
迁移要么失败、要么得**回填**（回填需要重新渲染一遍，代价高且不确定）
⇒ ⇒ ⇒ 故 **NULL 允许** ⇒ ⇒ ⇒ 现场校验对存量行说「**无法校验**」
（`match=None`）⇒ ⇒ ⇒ **不是**「不一致」（`match=False`）—— 这两句话
对现场人员是**两件事**。

## 幂等

`ADD COLUMN IF NOT EXISTS` ⇒ ⇒ ⇒ 重复执行**不报错、不重复加** ⇒ ⇒ ⇒
`check_migration_idempotency.py` 查的 create/drop index 与 create/drop table
**不在**本迁移的语句形态里 ⇒ ⇒ ⇒ 本迁移**不产生违规**。

## Revision

`revision = p10_022`，`down_revision = p10_021`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_022"
down_revision = "p10_021"
branch_labels = None
depends_on = None

_TABLE = "report_files"
_COLUMN = "file_sha256"


def upgrade() -> None:
    """加 `file_sha256 VARCHAR(64) NULL`（存量行不阻塞）。"""
    op.execute(
        f"ALTER TABLE {_TABLE} ADD COLUMN IF NOT EXISTS {_COLUMN} VARCHAR(64)",
    )


def downgrade() -> None:
    """删列。

    ⚠️ 降级后 `verify` 的 `match` **退回恒 false**（回到「拿 canonical 摘要
    比文件字节」的老行为）⇒ ⇒ ⇒ 这是**回滚的固有代价**，不在降级路径里修。
    """
    op.execute(f"ALTER TABLE {_TABLE} DROP COLUMN IF EXISTS {_COLUMN}")
