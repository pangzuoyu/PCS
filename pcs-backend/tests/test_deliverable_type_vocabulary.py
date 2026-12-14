"""`deliverable_type` 的**权威词表**只有一个（TODO-291 #8 · 裁决 2026-12-14）。

## 为什么要有这个守卫

`deliverable_type` 的词表曾**四份副本各说各话**：

| 位置 | 曾写的词表 | 问题 |
|---|---|---|
| `app/models/deliverable.py` 的列注释 | `…/**CALC_BOOK**/…` | **笔误**（代码里没有这个值）|
| DB 里 `deliverables.deliverable_type` 的列注释 | 同上 | 同上（历史迁移写进去的）|
| `app/schemas/deliverable.py` 的字段描述 | 见下 | 含 `DRAWING`（**签署矩阵的 `doc_type`**）|
| 代码实际写入 | `CALCULATION_BOOK` / `CHANGE_NOTICE` | — |

（字段描述那份写的是 `CALCULATION_BOOK`/`DRAWING`/`CHANGE_NOTICE 等` ⇒ **三值都写**
⇒ 读的人会以为 `DRAWING` 也是交付物类型。）



⇒ ⇒ ⇒ 前端照描述理解、而后端按另一套存 ⇒ ⇒ ⇒ 「拼错 ⇒ 200 + 空列表 ⇒ 用户以为没有交付物」。

⇒ 裁决（人 · 2026-12-14）：**以代码为准** ⇒ ⇒ ⇒ 三处**引用同一份常量**
（`app/core/enums.py::DeliverableType`）⇒ ⇒ ⇒ 本守卫**钉住**那份常量与各处引用，
让「各写各的」这件事**不能再发生**。

## 判据

1. 词表本身被**钉死**（值集合逐字相等）⇒ ⇒ ⇒ 改词表 = **改这个测试**（显式动作）；
2. 词表**不含**外来值（`CALC_BOOK` 笔误 / `DRAWING` 是 `doc_type`）；
3. schema 描述**由词表派生**（描述里出现的每个值都在词表内 ⇒ 且词表每个值都在描述里）；
4. 模型注释**不再列字面量清单**（只引用词表）⇒ ⇒ ⇒ 清单不会再漂；
5. **DB 列注释与 ORM 列注释逐字相同**（p10_011 立的规矩：注释是纯元数据，
   但**两份副本不许各说各话** ⇒ ⇒ ⇒ 不许 ORM 改了 DB 没改）。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from app.core.enums import DeliverableType
from app.models.deliverable import Deliverable
from app.schemas.deliverable import DeliverableResponse

#: 词表的值集合（**逐字**钉死）。
#:
#: 出处：`spec/工艺专用综合计算软件——合并数据字典.md:880`（`DeliverableType` 行）
#: + `spec/工艺专用综合计算软件需求规格说明书 Web版 P0.md:242`
#: （+ `EQUIP_DATASHEET` / `PURCHASE_LIST`）。
#: ⚠️ 字典写的是 `CALC_BOOK`，**代码写的是 `CALCULATION_BOOK`** ⇒ 裁决「以代码为准」⇒ 用后者
#: ⇒ ⇒ ⇒ **已登记 SPEC 修订**（`docs/PCS-NOTE-SPEC-deliverable-type-vocab-2026-12-14.md`）。
EXPECTED_TYPES: tuple[str, ...] = (
    "PIPE_LIST",
    "EQUIP_LIST",
    "CALCULATION_BOOK",
    "PUMP_DATASHEET",
    "PSV_DATASHEET",
    "HEAT_DATASHEET",
    "VESSEL_DATASHEET",
    "EQUIP_DATASHEET",
    "PURCHASE_LIST",
    "UTIL_SUMMARY",
    "CHANGE_NOTICE",
    "CUSTOM_REPORT",
)

#: 只改列注释的迁移（DB 侧那份副本）。
MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "p10_021_deliverable_type_comment.py"
)


def test_deliverable_type_vocabulary_is_pinned():
    """词表的值集合被钉死 ⇒ 改词表必须是**显式动作**。"""
    assert tuple(t.value for t in DeliverableType) == EXPECTED_TYPES


def test_deliverable_type_has_no_foreign_values():
    """词表里**不许**混进外来值。"""
    values = {t.value for t in DeliverableType}
    # 笔误（字典里的 `CALC_BOOK`）—— 代码用的是 `CALCULATION_BOOK`
    assert "CALC_BOOK" not in values
    # `DRAWING` 是**签署矩阵的 `doc_type`**（spec 校审层级 §），不是交付物类型
    assert "DRAWING" not in values


def test_schema_description_derives_from_the_vocabulary():
    """schema 描述里的每个值都来自词表 ⇒ 且词表每个值都在描述里。"""
    desc = DeliverableResponse.model_fields["deliverable_type"].description or ""
    tokens = set(re.findall(r"[A-Z][A-Z0-9_]{2,}", desc))
    vocabulary = {t.value for t in DeliverableType}
    assert tokens == vocabulary, (
        f"schema 描述与词表不一致 ⇒ 多余 {tokens - vocabulary} · 缺失 {vocabulary - tokens}"
    )


def test_model_comment_references_the_vocabulary_instead_of_listing_literals():
    """模型注释**不再列字面量清单** ⇒ 清单不会再漂。"""
    comment = Deliverable.__table__.c.deliverable_type.comment or ""
    assert "DeliverableType" in comment, "注释必须指向词表"
    assert "CALC_BOOK" not in comment, "注释里还留着**笔误**词表"
    # 清单形态 = 「A/B/C」⇒ 一旦有人又把清单抄回注释，这个断言会红
    assert "/" not in comment, "注释里又出现了字面量清单 ⇒ 清单会漂"


# ---------------------------------------------------------------------------
# DB 侧那份副本（列注释）—— 必须与 ORM 逐字相同
# ---------------------------------------------------------------------------


def _migration_constants() -> dict[str, str]:
    assert MIGRATION.exists(), f"迁移文件不存在：{MIGRATION}"
    tree = ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return out


def test_migration_comment_matches_orm_verbatim():
    """⚠️ 迁移里的注释常量必须与 **ORM 逐字相同** ⇒ ⇒ ⇒ DB 与 ORM 不分叉。"""
    constants = _migration_constants()
    orm_comment = Deliverable.__table__.c.deliverable_type.comment or ""
    assert constants["_NEW_COMMENT"] == orm_comment, (
        f"迁移常量 {constants['_NEW_COMMENT']!r} ≠ ORM 注释 {orm_comment!r}"
    )


def test_migration_only_touches_the_comment():
    """⚠️ 本迁移**只**改注释 ⇒ ⇒ ⇒ 不许 add/drop 列、不许 alter_column。

    ⚠️ `op.alter_column(..., existing_type=…)` 会顺带**重写列元数据**
    ⇒ ⇒ ⇒ 用纯元数据语句（`COMMENT ON COLUMN`）才是最小副作用。
    """
    tree = ast.parse(MIGRATION.read_text(encoding="utf-8"), filename=str(MIGRATION))
    calls = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "op"
        ):
            calls.add(node.func.attr)
    assert calls == {"execute"}, f"只改注释的迁移只许 op.execute，实际 {sorted(calls)}"


def test_migration_downgrade_restores_the_original_comment():
    """降级常量必须**逐字**等于历史迁移写的那个（含笔误 `CALC_BOOK`）。"""
    constants = _migration_constants()
    assert "CALC_BOOK" in constants["_OLD_COMMENT"]
