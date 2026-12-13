"""`streams` 词表 CHECK 的迁移（p8_011）的结构自检。

## 为什么单测抓不到

`tests/conftest.py` 从 `SA_Base.metadata.create_all` 建**内存 SQLite** 表，
**不跑迁移**。所以「迁移写没写、写对不对、CHECK 的值对不对」，4500+ 单测
一律绿 —— 这是本仓反复踩的**漂移盲区**（CLAUDE.md 有专节）。

迁移真正的验证只有两条路：
1. 在**真库**上 `alembic upgrade` + `alembic check`（退出码 **255**）；
2. **对迁移文件本身做静态断言**（本文件）。

本文件做第 2 条 —— 它不需要真库，因此可以进单测，也是 CI/本地都能跑的。

## 为什么迁移里也不能硬编码取值

迁移里写死 `('VAPOR','LIQUID',...)` 会与 `app/core/enums.py` 形成
**第二份定义** —— 那正是 bug-187~191 这一族的根（同一概念两份定义，
漂移只是时间问题）。所以：

- `upgrade()` **从枚举取值**（`_enum_values()`）；
- 本测试锁住「ORM 声明的 CHECK 表达式里确实包含全部枚举值」——
  即便有人后来把取值改硬编码了，这里也会红。
"""
from __future__ import annotations

import ast
import pathlib
import re

import pytest

from app.core.enums import StreamDataMode, StreamPhase, StreamSource, StreamSourceType
from app.models.project import Stream

from tests.migration_chain import latest_touching

_MIGRATION = (
    pathlib.Path(__file__).resolve().parents[2]
    / "alembic" / "versions" / "p8_011_streams_vocab_constraints.py"
)


def _orm_check_sql(name: str) -> str:
    for c in Stream.__table__.constraints:
        if c.name == name:
            return str(c.sqltext)
    raise AssertionError(f"ORM 没有声明 {name}")


def hardcoded_check_literals(migration_text: str) -> list[str]:
    """迁移的 `upgrade()` 里**硬编码**的 CHECK 取值列表（空 = 好）。

    ⚠️ 抽成**独立函数**（而不是内联在断言里）⇒ ⇒ ⇒ 「变异自证」能用
    **改坏的副本**跑它 ⇒ ⇒ ⇒ 证明这条守卫**真的能抓住**硬编码
    （而不是「比较的是空集 ⇒ 恒绿」）。
    """
    tree = ast.parse(migration_text)
    upgrade_fn = next(
        n for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
    )
    src = ast.get_source_segment(migration_text, upgrade_fn) or ""
    return re.findall(r"IN\s*\(\s*'[^)]*\)", src)


def enum_backed_check_problems(migration_text: str) -> list[str]:
    """「这条 CHECK 的取值**必须**来自枚举」的判据 —— 返回**问题列表**（空 = 好）。

    ⚠️ **两条**判据（缺一不可）：

    1. `upgrade()` 里**不许**出现带引号字面量的 `IN (...)`；
    2. `upgrade()` **必须**引用 `_enum_values()`（枚举取值的唯一入口）。

    ⚠️ **为什么第 2 条不能省**（2026-12-13 变异自证时发现的缝）：
    只看第 1 条 ⇒ 有人把取值写成
    `values = "'MANUAL','SIM_IMPORT','EXCEL','LAB'"` 再 `IN ({values})`
    ⇒ ⇒ ⇒ **源码里看不到 `IN ('...')`** ⇒ ⇒ ⇒ 第 1 条**抓不到**
    ⇒ ⇒ ⇒ 而取值**照样是第二份定义** ⇒ ⇒ ⇒ 守卫假绿。
    ⇒ ⇒ ⇒ 第 2 条把那扇门堵上。
    """
    problems: list[str] = []
    literals = hardcoded_check_literals(migration_text)
    if literals:
        problems.append(f"upgrade() 里硬编码了 CHECK 取值: {literals}")
    tree = ast.parse(migration_text)
    upgrade_fn = next(
        n for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
    )
    src = ast.get_source_segment(migration_text, upgrade_fn) or ""
    if "_enum_values()" not in src:
        problems.append(
            "upgrade() 没有引用 `_enum_values()` —— 取值必须来自枚举"
            "（否则就是第二份定义）"
        )
    return problems


class TestMigrationFileShape:
    def test_迁移文件存在(self):
        assert _MIGRATION.is_file()

    def test_三条CHECK都在ORM里声明(self):
        """迁移建了、ORM 没声明 ⇒ `alembic check` 会报 add_constraint。"""
        names = {c.name for c in Stream.__table__.constraints}
        for col in ("phase", "data_mode", "source_type"):
            assert f"ck_streams_{col}" in names

    def test_迁移里的取值来自枚举而非硬编码(self):
        """AST 层面确认 `upgrade()` 没有把 IN 列表写成字面量。

        这是「防止第二份定义」的唯一机械保证 —— 只看运行时行为抓不到它
        （硬编码的值**恰好相等**时行为完全一样）。
        """
        tree = ast.parse(_MIGRATION.read_text())
        upgrade_fn = next(
            n for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name == "upgrade"
        )
        # ⚠️ 必须同时查 list / tuple / set / frozenset 调用 —— 第一版只查
        # `ast.List`，而我实际写硬编码时用的是 **tuple**，于是这条守卫
        # 对真实的违规**完全无效**（变异验证抓出来的）。
        # ⇒ 守卫要比它守的东西宽，不是窄。
        _SEQ = (ast.List, ast.Tuple, ast.Set)
        literals = [
            n for n in ast.walk(upgrade_fn)
            if isinstance(n, _SEQ) and len(n.elts) >= 3
            and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts)
        ]
        assert not literals, (
            "upgrade() 里出现了 ≥3 个字符串组成的序列字面量 —— 取值必须来自 "
            "_enum_values()，否则就与 app/core/enums.py 形成了第二份定义"
        )


class TestOrmChecksMatchEnums:
    """ORM 的 CHECK 表达式必须**逐个包含**枚举的全部取值。"""

    @pytest.mark.parametrize(
        "col,enum_",
        [
            ("phase", StreamPhase),
            ("data_mode", StreamDataMode),
            ("source_type", StreamSourceType),
        ],
    )
    def test_CHECK表达式含全部枚举值(self, col, enum_):
        sql = _orm_check_sql(f"ck_streams_{col}")
        missing = [v.value for v in enum_ if f"'{v.value}'" not in sql]
        assert not missing, (
            f"ck_streams_{col} 少了这些值: {missing} —— "
            "枚举加了值但 CHECK 没跟 ⇒ 合法值写不进去"
        )

    @pytest.mark.parametrize(
        "col,enum_",
        [("phase", StreamPhase), ("data_mode", StreamDataMode),
         ("source_type", StreamSourceType)],
    )
    def test_CHECK允许NULL(self, col, enum_):
        """三列都可空（`phase` 尤其：认不出词表外值时就是 NULL）。"""
        assert f"{col} IS NULL" in _orm_check_sql(f"ck_streams_{col}")


class TestChecksAreBidirectional:
    """⚠️ **双向** —— 不许有枚举外的值（旧拼写残留就是从单向的缝里漏过去的）。

    单向的「CHECK ⊇ 枚举」只能挡住「枚举加了值但 CHECK 没跟」；
    **挡不住**「CHECK 里留着上一轮的旧拼写」⇒ 那正是 p10_017 要治的病。
    """

    @staticmethod
    def _in_list(sql: str) -> set[str]:
        m = re.search(r"IN\s*\(([^)]*)\)", sql)
        assert m, f"CHECK 表达式里没有 IN 列表：{sql!r}"
        return set(re.findall(r"'([^']+)'", m.group(1)))

    @pytest.mark.parametrize(
        "col,enum_",
        [
            ("phase", StreamPhase),
            ("data_mode", StreamDataMode),
            ("source_type", StreamSourceType),
        ],
    )
    def test_CHECK不多于枚举(self, col, enum_):
        sql = _orm_check_sql(f"ck_streams_{col}")
        extra = self._in_list(sql) - {v.value for v in enum_}
        assert not extra, (
            f"ck_streams_{col} 里有枚举外的值: {extra} —— "
            "上一轮的旧拼写残留 ⇒ 词表外的东西照样写得进去"
        )

    def test_录入通道CHECK等于StreamSource枚举(self):
        sql = _orm_check_sql("ck_streams_source_valid")
        assert self._in_list(sql) == {v.value for v in StreamSource}


class TestHeadChainVocabulary:
    """⚠️ **head 链**上的取值来源（`alembic check` 看不见跨库漂移）。

    `alembic check` 只比 ORM ↔ **你连上的那个库**；「迁移里硬编码了一份取值」
    这类漂移，它**永远看不见** ⇒ 只能自己钉。
    """

    @pytest.mark.parametrize(
        "constraint", ["ck_streams_phase", "ck_streams_data_mode", "ck_streams_source_type"]
    )
    def test_head链上动该CHECK的迁移不许硬编码取值(self, constraint):
        # ⚠️ 先找**代码里带引号**的提及；找不到再退回全文提及
        #    （`p8_011` 的约束名是 `f"ck_streams_{col}"` **动态拼**出来的）。
        found = latest_touching(constraint) or latest_touching(
            constraint, code_only=False
        )
        assert found is not None, f"head 链上没有任何迁移提到 {constraint}"
        rev, path = found
        text = path.read_text(encoding="utf-8")
        # ⚠️ 只查 `upgrade()` —— `downgrade()` **必须**硬编码历史取值
        #    （枚举已经改回去了，取不到旧值）⇒ 那不是「第二份定义」。
        offenders = hardcoded_check_literals(text)
        assert not offenders, (
            f"{rev} 的 upgrade() 里硬编码了 CHECK 取值: {offenders} —— "
            "取值必须来自 app/core/enums.py"
        )

    def test_历史档p9_015的录入通道取值等于枚举(self):
        """**历史档** `p9_015` 硬编码的那 4 个取值 ⇒ 必须与枚举等价。

        ⚠️ 若将来有人给 `StreamSource` 加第 5 个值却没重建这条 CHECK ⇒
        这里立刻红 ⇒ 而不是等到某个合法值写不进去才发现。

        ⚠️ `alembic check` **看不见**这条漂移（PG 反射出的 CHECK 文本
        与 ORM 文本无法逐字比对 ⇒ alembic 判「无法比较 ⇒ 假定相同」）。

        ⚠️ **历史档不许改**（改历史迁移 = 已部署的库重放时行为变化）⇒
        所以「head 链上的取值来源」由下面那条守卫负责。
        """
        path = (
            pathlib.Path(__file__).resolve().parents[2]
            / "alembic" / "versions" / "p9_015_stream_source.py"
        )
        text = path.read_text(encoding="utf-8")
        m = re.search(r"source\s+IN\s*\(([^)]*)\)", text)
        assert m, "p9_015 里找不到 source 的 IN 列表"
        values = set(re.findall(r"'([^']+)'", m.group(1)))
        assert values == {v.value for v in StreamSource}, (
            f"p9_015 里 source 的取值与 StreamSource 枚举不等价: {values}"
        )

    def test_head链上重建录入通道CHECK的迁移从枚举取值(self):
        """head 链上**最后**动 `ck_streams_source_valid` 的迁移 ⇒ 必须**按枚举重建**。

        ⚠️ **为什么要有这条**：`p9_015`（历史档）**硬编码**了那 4 个取值
        ⇒ ⇒ ⇒ 那是「同一概念两份定义」（bug-187~191 这一族的根）
        ⇒ ⇒ ⇒ 后果：`StreamSource` 加第 5 个值 ⇒ **新库**跑完迁移仍是旧值域
        ⇒ ⇒ ⇒ 而 `alembic check` **看不见**（PG 反射不出 CHECK 的字面量）
        ⇒ ⇒ ⇒ 所以 head 链上必须有一条迁移**按枚举重建**它（历史档不动）。
        """
        found = latest_touching("ck_streams_source_valid")
        assert found is not None, "head 链上没有任何迁移提到 ck_streams_source_valid"
        rev, path = found
        assert rev != "p9_015", (
            f"head 链上最后动 ck_streams_source_valid 的仍是历史档 {rev}（硬编码）"
            "⇒ 必须有一条更新的迁移按枚举重建它"
        )
        text = path.read_text(encoding="utf-8")
        problems = enum_backed_check_problems(text)
        assert not problems, (
            f"{rev} 的 upgrade()：{'；'.join(problems)} —— "
            "取值必须来自 app/core/enums.py"
        )


class TestRawPhaseHasNoCheck:
    def test_raw_phase故意没有CHECK(self):
        """它的用途就是装下词表外的值 —— 加 CHECK 就把用途删了。"""
        names = {c.name for c in Stream.__table__.constraints}
        assert not any(n and "raw_phase" in n for n in names)

    def test_raw_phase是ORM列(self):
        assert "raw_phase" in Stream.__table__.columns
        col = Stream.__table__.columns["raw_phase"]
        assert col.nullable is True


class TestEnumVocabularyCounts:
    """把取值**数量**钉住 —— 数量变了就该有人看一眼。

    不是为了防漂移（那由上面几条负责），而是因为 2026-10-19 的实测结论：
    `source_type` 的 description 写 5 个、实际 13 个；`sign_status` 写 4 态、
    实际 9 态。**数量对不上是这一族 bug 最先露出来的信号。**
    """

    def test_三个词表的基数(self):
        assert len(list(StreamPhase)) == 4
        assert len(list(StreamDataMode)) == 3
        assert len(list(StreamSourceType)) == 13

    def test_source_type含全部CALCULATED出口流(self):
        calc = [t.value for t in StreamSourceType if t.value.endswith("_CALCULATED")]
        assert len(calc) == 10, (
            f"`*_CALCULATED` 现在是 {len(calc)} 个：{calc} —— "
            "DEVICE_CALCULATED 曾因散落字面量被遗漏过一次（A-03/C-05）"
        )
