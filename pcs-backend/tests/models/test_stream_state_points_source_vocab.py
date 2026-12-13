"""`stream_state_points.source_type` 的词表守卫（批 1 · 覆盖图 GAP「旧拼写残留 ⇒ 列表不 500」）。

## 为什么要有它

`StreamStatePoint.source_type` 用的是**同一份** `StreamSourceType` 词表
（`StreamStatePointBase.source_type` **必填** ⇒ Pydantic 枚举校验 ⇒ 响应模型
也按枚举校验）⇒ ⇒ ⇒ **但这一列既没有 CHECK，`p10_017` 也没回填它**
（`p10_017` 只动 `streams` + `audit_logs.resource_type` +
`record_comments.record_type` + `data_lineage.record_type`）⇒ ⇒ ⇒

- 存量旧拼写（`MANUAL_ENTRY` / `LAB_REPORT`）**写得进去**；
- 读的时候 Pydantic 枚举校验失败 ⇒ ⇒ ⇒ **500**（不是 422）⇒ ⇒ ⇒
  正是覆盖图里那条 GAP 的**真实形状**。

⇒ 本文件钉住两件事：

1. **ORM 声明了这条 CHECK**，且取值 **== 枚举**（一个字不多、一个字不少）；
2. **DB 层真的挡住旧拼写** —— 用**内存 SQLite** 建表 ⇒ CHECK 由**数据库**执行
   ⇒ ⇒ ⇒ 不是「ORM 声明了就算」。

## ⚠️ 为什么**默认车道**（SQLite）就能验

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建表 ⇒ **CHECK 约束在
SQLite 里也生效**（SQLite 支持 CHECK）⇒ ⇒ ⇒ 「旧拼写写不进去」这件事
**不需要真 PG** ⇒ ⇒ ⇒ 而「迁移在真 PG 上装得上」由 `p10_019` 的
**引擎级 PG 用例**负责（`scripts/pytest_pg.sh` · 唯一入口）。

⇒ 两条腿分工：**默认车道**钉「ORM + DB 语义」；**PG 车道**钉「迁移装得上」。
"""

from __future__ import annotations

import re
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.enums import StreamSourceType
from app.models.project import StreamStatePoint

#: **历史拼写**（改名前的 `source_type` 取值）—— 旧库存量行里就是它们。
_OLD_SPELLINGS = ("MANUAL_ENTRY", "LAB_REPORT")

_CONSTRAINT_NAME = "ck_stream_state_points_source_type"


def _check_sql() -> str:
    for c in StreamStatePoint.__table__.constraints:
        if c.name == _CONSTRAINT_NAME:
            return str(c.sqltext)
    raise AssertionError(
        f"ORM 没有声明 {_CONSTRAINT_NAME} —— "
        f"当前约束：{[c.name for c in StreamStatePoint.__table__.constraints]}"
    )


def _in_list(sql: str) -> set[str]:
    m = re.search(r"IN\s*\(([^)]*)\)", sql)
    assert m, f"CHECK 表达式里没有 IN 列表：{sql!r}"
    return set(re.findall(r"'([^']+)'", m.group(1)))


def _row(**overrides):
    """一条**最小**可用的 `stream_state_points` 行（NOT NULL 列给齐）。"""
    base = dict(
        stream_id=uuid.uuid4(),
        state_label=f"SP-{uuid.uuid4().hex[:8]}",
        case_type="NORMAL",
        temp=80.0,
        press=0.2,
        phase="LIQUID",
        mass_flow=1000.0,
        composition_json={"WATER": 1.0},
        source_type="MANUAL",
    )
    base.update(overrides)
    return StreamStatePoint(**base)


class TestOrmConstraintShape:
    """ORM 侧：这条 CHECK 存在，且取值 **== 枚举**（双向）。"""

    def test_ORM声明了这条CHECK(self):
        assert _CONSTRAINT_NAME in {
            c.name for c in StreamStatePoint.__table__.constraints
        }, (
            "ORM 没有声明 ck_stream_state_points_source_type ⇒ ⇒ ⇒ "
            "`alembic check` 会报 add_constraint ⇒ ⇒ ⇒ 而这一列在 DB 层"
            "**没有安全网** ⇒ ⇒ ⇒ 旧拼写得进去 ⇒ ⇒ ⇒ 读时 500"
        )

    def test_CHECK的取值等于枚举(self):
        """**不多不少** —— 少了 ⇒ 合法值写不进去；多了 ⇒ 旧拼写写得进去。"""
        assert _in_list(_check_sql()) == {v.value for v in StreamSourceType}

    def test_CHECK里没有旧拼写(self):
        sql = _check_sql()
        for old in _OLD_SPELLINGS:
            assert f"'{old}'" not in sql, f"CHECK 里还留着旧拼写 {old!r}"


class TestDatabaseActuallyRejectsOldSpellings:
    """DB 侧：**真的**挡住旧拼写（内存 SQLite ⇒ CHECK 由数据库执行）。"""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("old", _OLD_SPELLINGS)
    async def test_旧拼写写不进去(self, db_session, old):
        db_session.add(_row(source_type=old))
        with pytest.raises(IntegrityError) as exc:
            await db_session.commit()
        assert "CHECK" in str(exc.value).upper() or "constraint" in str(exc.value).lower(), (
            f"报的**不是**约束违例 ⇒ ⇒ ⇒ 守卫会假绿：{exc.value}"
        )

    @pytest.mark.asyncio
    async def test_新拼写写得进去(self, db_session):
        """**正向对照** —— 只测「旧拼写被拒」的话，一个「永远拒写」的列也能过。"""
        db_session.add(_row(source_type="MANUAL"))
        await db_session.commit()
        found = await db_session.execute(
            select(StreamStatePoint).where(StreamStatePoint.source_type == "MANUAL")
        )
        assert found.first() is not None, "新拼写没写进去 ⇒ ⇒ ⇒ CHECK 装错了"
