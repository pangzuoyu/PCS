"""p10_010：`deliverable_versions` 的「同一交付物内**数字 rev** 唯一」下沉为 DB 不变量。

## 为什么（TODO-254）

`deliverable_versions` 上**只有** PK + 一个普通索引
（`ix_deliverable_versions_deliverable_id`，全量 schema 迁移 `dd47298c9c38` 建的）
⇒ ⇒ ⇒ **DB 层对 rev 没有任何约束**。

应用层唯一的防线是 `DeliverableService._next_rev`（下一个 rev = 已有版本最大整数 + 1）
⇒ ⇒ ⇒ 它是「**先查后写**」⇒ ⇒ ⇒ **并发下两个事务各读到同一个最大值**
⇒ ⇒ ⇒ 各算出**同一个 rev** ⇒ ⇒ ⇒ **两行同 rev 的版本行**。

批 D / 批 E（TODO-230 / TODO-248 / TODO-249）把这个窗口**在应用层**关掉了
（`issue` 取 `deliverables` 行锁 + 锁后重判）⇒ ⇒ ⇒ 但那是**一条路径**上的锁
⇒ ⇒ ⇒ DB 层仍裸奔 ⇒ ⇒ ⇒ 将来多一个写点 / 多一条路径 ⇒ ⇒ ⇒ 又漏。

⇒ ⇒ ⇒ 这条不变量该**下沉到 DB**（与 `report_styles` 的「每作用域至多一个 ACTIVE」
同一裁决思路 · 见 `p8_010`）。

## 为什么**只约束数字 rev**（不是整串 `(deliverable_id, rev)`）

两条**独立**的理由：

### ① 外部标准：REF-STD-0038《Revision Sequence Standard》（Reference Organization）

标准原文（**本文件是该标准在仓库里的第一次引用**）：

- 「Alpha revisions are typically used for drawing/document development and
  **numerical revisions for finalized versions**.」
- as-built 一栏的 rev 写的是「**One numerical rev higher than last**」
  ⇒ ⇒ ⇒ **数字版在每个文件内严格 +1** ⇒ ⇒ ⇒ 「同一交付物的数字 rev 唯一」
  是这份标准**自己**的不变量 ⇒ ⇒ ⇒ 本索引正是它的 DB 投影。
- 「At **Rev 0**, typically preceding issues (revisions **A, B, C**) are **deleted
  from the revision history**」⇒ ⇒ ⇒ **删掉 A 之后可以再发一个新的 A**
  ⇒ ⇒ ⇒ **字母版在 DB 层面允许重复** ⇒ ⇒ ⇒ ⇒ **绝不能**对整串 rev 加唯一约束。
  ⇒ ⇒ ⇒ 推论（写死在这里）：若将来实现「trim 历史」，**绝不能删数字 rev**
  —— 删了就可能被复用 ⇒ ⇒ ⇒ 数字 rev 必须由本索引守住。
- 标准的 rev 集合里本来就有**复合 rev**（`0A` / `1A` / `AR` / `BR` / `0R` / `1R`）
  ⇒ ⇒ ⇒ 它们**含字母** ⇒ ⇒ ⇒ 同属「可重复」的一侧 ⇒ ⇒ ⇒ 谓词必须用
  `^[0-9]+$`（**整串纯数字**）⇒ ⇒ ⇒ **不能用 `^[0-9]`**（只判首字符）
  ⇒ ⇒ ⇒ 那样**重复的 `0A`** 会被误拒 ⇒ ⇒ ⇒ 误伤标准的合法业务。

### ② 用户裁决（2026-12-07）

「同一交付物内字母 rev 不重复**不完全成立**，可以出现 A1、A2 等」
⇒ ⇒ ⇒ 同上：字母版可重复 ⇒ ⇒ ⇒ 整串唯一约束会**误伤合法业务**。

⇒ ⇒ ⇒ 结论：**部分唯一索引**，谓词 = 「rev 是纯数字」。

## 为什么用部分唯一索引而不是 `SELECT ... FOR UPDATE`

同 `p8_010` 的裁决：**部分唯一索引是永久防护，比「每次改代码都记得加锁」可靠**。
且 `issue` 与 `create_change_notice` 两条建版本的路径**一次覆盖**。

## 存量核对（2026-12-07 实测）

`pcs` / `pcs_test`@:5433 / `pcs_pgtest`@:5433 **各 0 行** ⇒ ⇒ ⇒ 升级路径
不会撞上「查重失败」分支；失败分支留给「别的库已被手工塞过数据」的情况。

⚠️ 与 `p9_008` 同款：**遇到重复行 ⇒ 响亮失败，绝不静默删**
（重复的版本行是**业务事实** —— 谁在什么时候签发了哪个 rev）。

    SELECT deliverable_id, rev, count(*) FROM deliverable_versions
     WHERE rev ~ '^[0-9]+$'
     GROUP BY 1,2 HAVING count(*) > 1;   -- 必须 0 行

## ⚠️ 单测为什么抓不到全部

`postgresql_where` / `sqlite_where` 都是 dialect 专属 ⇒ ⇒ ⇒ 行为要在**两个**
dialect 上分别验（默认车道的 SQLite **有**本索引 ⇒ 能抓到数字 rev 重复；
PG 车道能抓到真库上的谓词语义）。

## Revision

`revision = p10_010`，`down_revision = p10_009`（当前 head）。
"""
from __future__ import annotations

from alembic import op

revision = "p10_010"
down_revision = "p10_009"
branch_labels = None
depends_on = None

_INDEX = "uq_deliverable_versions_numeric_rev"
_TABLE = "deliverable_versions"
_PREDICATE = "rev ~ '^[0-9]+$'"


def upgrade() -> None:
    """先查重（响亮失败）⇒ 再建部分唯一索引。"""
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM {_TABLE}
                WHERE {_PREDICATE}
                GROUP BY deliverable_id, rev HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION
                    '{_TABLE} 存在同一 deliverable_id 下的重复数字 rev；'
                    '请先人工清理（重复数字 rev 意味着并发签发算出了同一个 rev，'
                    '之后按 rev 取版本会拿到不确定的那一行）';
            END IF;
        END $$;
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX IF NOT EXISTS {_INDEX} "
        f"ON {_TABLE} (deliverable_id, rev) WHERE {_PREDICATE};"
    )


def downgrade() -> None:
    """删索引。

    ⚠️ 降级后 DB 层对 rev **不再有任何约束** ⇒ ⇒ ⇒ 「并发签发算出同一个 rev」
    的窗口重新打开（应用层的 `_next_rev` 仍是「先查后写」⇒ 挡不住并发）。
    这是降级的固有代价，不在降级路径里修。
    """
    op.execute(f"DROP INDEX IF EXISTS {_INDEX};")
