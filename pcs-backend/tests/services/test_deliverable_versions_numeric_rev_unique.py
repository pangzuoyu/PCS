"""「同一交付物内**数字 rev** 唯一」的**运行时**行为（TODO-254 · p10_010）。

## 钉住的失败模式

| # | 失败模式 | 期望 |
|---|---|---|
| RF-1 | 同一交付物、同**数字** rev 的两行 ⇒ **DB 必须挡住** | IntegrityError |
| RF-2 | 同一交付物、同**字母** rev（`A1` 重复）⇒ **合法** | **允许** |
| RF-3 | **不同**交付物、同数字 rev ⇒ 合法 | **允许** |
| RF-4 | 复合 rev（`0A` / `AR`）**重复** ⇒ 不是数字版 ⇒ 不受约束 | **允许** |

⚠️ RF-2 / RF-3 / RF-4 是**「不该拦的没拦」**的守卫 ⇒ ⇒ ⇒ 它们防的是
「把约束写成整串 `(deliverable_id, rev)` 唯一」这个**误伤合法业务**的错误
⇒ ⇒ ⇒ 若有人把谓词改宽，这三条必须红。

⚠️ 本组用例在**默认车道（SQLite）**就能跑 ⇒ ⇒ ⇒ 因为 ORM 声明了
`sqlite_where` ⇒ ⇒ ⇒ SQLite 上真的有这条部分唯一索引。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.deliverable import Deliverable, DeliverableVersion


def _deliverable(db, project_id, *, doc_no: str | None = None) -> Deliverable:
    d = Deliverable(
        matrix_id=uuid.uuid4(),
        project_id=project_id,
        deliverable_type="REPORT",
        scope_type="CUSTOM",
        scope_value=str(uuid.uuid4())[:8],
        doc_no=doc_no or f"DOC-{uuid.uuid4().hex[:8]}",
        doc_no_mode="MANUAL",
        title="版本唯一性测试用交付物",
        current_rev="0",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
    )
    db.add(d)
    return d


def _version(db, deliverable: Deliverable, rev: str) -> DeliverableVersion:
    v = DeliverableVersion(
        deliverable_id=deliverable.deliverable_id,
        rev=rev,
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        version_description=f"版本 {rev}",
        record_snapshot_json={},
        signature_summary_json={},
    )
    db.add(v)
    return v


@pytest.mark.asyncio
async def test_same_deliverable_same_numeric_rev_is_rejected(db, project_id):
    """RF-1：同一交付物、同数字 rev ⇒ **DB 挡住**。

    ⚠️ 这正是「并发签发各算出同一个 rev」的**后果** ⇒ ⇒ ⇒ 应用层的
    「先查后写」（`_next_rev`）挡不住并发 ⇒ ⇒ ⇒ 必须有 DB 兜底。
    """
    d = _deliverable(db, project_id)
    await db.flush()
    _version(db, d, "1")
    await db.flush()

    _version(db, d, "1")
    with pytest.raises(IntegrityError):
        await db.flush()
    await db.rollback()


@pytest.mark.asyncio
async def test_same_deliverable_same_alpha_rev_is_allowed(db, project_id):
    """RF-2：同一交付物、同**字母** rev 重复 ⇒ **允许**。

    ⚠️ 依据：① 用户裁决「同一交付物内字母 rev 可重复（A1、A2 等）」；
    ② 标准 EPP-0038-COR-EN「At Rev 0, typically preceding issues (A, B, C)
    are **deleted from the revision history**」⇒ ⇒ ⇒ 删掉 A 之后**可以再发
    一个新的 A** ⇒ ⇒ ⇒ 字母版**允许重复**。

    ⇒ ⇒ ⇒ 若有人把这条约束改成整串 `(deliverable_id, rev)` 唯一 ⇒
    ⇒ ⇒ ⇒ 本用例会红 ⇒ ⇒ ⇒ 那就是**误伤合法业务**。
    """
    d = _deliverable(db, project_id)
    await db.flush()
    _version(db, d, "A1")
    await db.flush()
    _version(db, d, "A1")
    await db.flush()  # ⚠️ 不抛 ⇒ 通过

    await db.rollback()


@pytest.mark.asyncio
async def test_different_deliverables_may_share_the_same_numeric_rev(db, project_id):
    """RF-3：不同交付物、同数字 rev ⇒ **允许**（唯一性是「每交付物内」的）。"""
    d1 = _deliverable(db, project_id)
    d2 = _deliverable(db, project_id)
    await db.flush()
    _version(db, d1, "1")
    _version(db, d2, "1")
    await db.flush()  # ⚠️ 不抛 ⇒ 通过

    await db.rollback()


@pytest.mark.asyncio
async def test_composite_rev_is_not_treated_as_numeric(db, project_id):
    """RF-4：复合 rev（`0A` / `1A` / `AR`）**不是**数字版 ⇒ 不受约束。

    ⚠️ 标准 EPP-0038-COR-EN 的合法 rev 集合里就有 `0A` / `1A` / `AR` /
    `0R` / `1R` ⇒ ⇒ ⇒ **含字母** ⇒ ⇒ ⇒ 属于「可重复」的一侧（同 RF-2）
    ⇒ ⇒ ⇒ **重复的 `0A`** 也必须放行。

    ⚠️ **本用例是谓词形状的鉴别器**：唯一性约束的列是 `(deliverable_id, rev)`
    ⇒ ⇒ ⇒ 两行 **rev 字符串不同**时本来就不会撞 ⇒ ⇒ ⇒ 「`0A` 与 `0` 共存」
    测不出谓词形状 ⇒ ⇒ ⇒ **必须重复同一个 `0A`** 才测得出来
    ⇒ ⇒ ⇒ 若谓词写成 `^[0-9]`（只判首字符）⇒ ⇒ ⇒ `0A` 被当成数字版
    ⇒ ⇒ ⇒ 重复的 `0A` 会被拒 ⇒ ⇒ ⇒ 本用例红 ⇒ ⇒ ⇒ **误伤标准的合法业务**。
    """
    d = _deliverable(db, project_id)
    await db.flush()
    _version(db, d, "0")
    _version(db, d, "0A")
    _version(db, d, "1A")
    _version(db, d, "AR")
    await db.flush()
    # ⚠️ **重复同一个复合 rev** ⇒ 放行（谓词只认「整串纯数字」）
    _version(db, d, "0A")
    _version(db, d, "AR")
    await db.flush()  # ⚠️ 不抛 ⇒ 通过

    await db.rollback()
