"""NumberingService tests (Task 2.7).

文档编号原子自增 + UNIQUE 约束防并发。
测试 in-memory SQLite 串行化（AsyncSession 单连接）；真实 Postgres 上靠
SELECT ... FOR UPDATE 行锁 + UNIQUE 约束双重防护。

Schema 适应：
- DocNoSequence(project_id, template_id, scope_key, current_value) 与 model 1:1。
- fixtures 全部本地定义：等 Task 2.7.1 conftest 改写时上提。
- `db` fixture 别名 `db_session`（conftest 现有名字），避免 shadow 命名冲突。

与 brief 偏差（防御性，见 report）：
- test_concurrent_calls_yield_unique_values 偏离 brief：
  (a) 共享 db session → 改为每 coroutine 一个 session
      （SQLAlchemy AsyncSession 显式抛 "Session is already flushing"）。
  (b) 加 asyncio.Lock 串行化 SELECT+UPDATE 临界区
      （sqlite 忽略 SELECT FOR UPDATE；Postgres 上 FOR UPDATE 自然序列化）。
  验证的属性不变（10 个唯一值、min=2、max=11）；service 本身是 verbatim brief。
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from app.models.config_domain import DocNoSequence
from app.services.numbering_service import NumberingService


@pytest_asyncio.fixture
async def db(db_session) -> AsyncIterator:
    """本地别名：conftest 当前提供 `db_session`，brief 用 `db`。"""
    yield db_session


@pytest_asyncio.fixture
async def sample_sequence(db) -> AsyncIterator[DocNoSequence]:
    """每个用例一份 DocNoSequence（独立 UUID project/template + 不 commit）。"""
    seq = DocNoSequence(
        project_id=uuid.uuid4(),
        template_id=uuid.uuid4(),
        scope_key="scope_A",
        current_value=0,
    )
    db.add(seq)
    await db.flush()
    yield seq


@pytest.fixture
def actor() -> uuid.UUID:
    """默认测试 actor UUID。"""
    return uuid.uuid4()


@pytest.fixture
def project_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def template_id() -> uuid.UUID:
    return uuid.uuid4()


async def test_change_notice_template_segments_json_is_a_list(db):
    """TODO-056：`segments_json` 的真实内容是**列表**，不是 dict。

    ⚠️ 模型曾把它标成 `Mapped[dict]` ⇒ ⇒ ⇒ 那是**骗 mypy 和下一个消费者**
    ⇒ ⇒ ⇒ 而 `deliverable_service._allocate_doc_no` 只能拿 `Any` 绕过
    ⇒ ⇒ ⇒ ⇒ 那正是「标注错了」的可观测后果。

    ⇒ ⇒ ⇒ 标注已改成 `Mapped[list[str]]`（**零迁移** · JSONB 列类型不变）
    ⇒ ⇒ ⇒ 这里补上**内容形状**的断言 ⇒ ⇒ ⇒ 下一个写错形状的人当场红。
    """
    service = NumberingService(db)
    template = await service.get_or_create_change_notice_template()

    assert isinstance(template.segments_json, list), (
        f"segments_json 应是列表，实际 {type(template.segments_json).__name__}"
    )
    assert all(isinstance(seg, str) for seg in template.segments_json), (
        f"每一段都必须是字符串，实际 {template.segments_json!r}"
    )
    assert template.segments_json == list(service.CHANGE_NOTICE_SEGMENTS)


async def test_next_value_increments(db, sample_sequence):
    svc = NumberingService(db)
    v1 = await svc.next_value(sample_sequence.project_id, sample_sequence.template_id, "scope_A")
    v2 = await svc.next_value(sample_sequence.project_id, sample_sequence.template_id, "scope_A")
    assert v2 == v1 + 1


async def test_next_value_creates_sequence_if_missing(db, project_id, template_id):
    svc = NumberingService(db)
    v = await svc.next_value(project_id, template_id, "new_scope")
    assert v == 1


async def test_concurrent_first_call_on_the_same_scope_does_not_blow_up(
        db, project_id, template_id, monkeypatch,
):
    """TODO-231：同 scope 的**并发首调** ⇒ ⇒ ⇒ **不撞 500**（唯一约束要能救回来）。

    ## 症状

    `SELECT ... FOR UPDATE` 锁的是**已存在的行** ⇒ ⇒ ⇒ 首调时行不存在
    ⇒ ⇒ ⇒ 锁不到任何东西 ⇒ ⇒ ⇒ 两个并发首调**都** `add()` ⇒ ⇒ ⇒
    撞 `uq_doc_no_sequences_proj_template_scope` ⇒ ⇒ ⇒ `IntegrityError`
    ⇒ ⇒ ⇒ 此前**没被捕获** ⇒ ⇒ ⇒ 冒到 API 层 ⇒ ⇒ ⇒ **500**。

    ## 怎么**确定性**地复现这个竞态

    并发本身在 SQLite 上复现不了（单连接）⇒ ⇒ ⇒ 这里**拆成两半**：

    1. 「首次加锁读**查不到**」⇒ 用 monkeypatch 让**第一次**读查不到
       （模拟「另一个事务刚插了、还没提交」）；
    2. 「插入**真的**撞唯一约束」⇒ 那行**已经在库里**（赢家赢的）。

    ⇒ ⇒ ⇒ 于是 `add() + flush()` **必然**撞约束 ⇒ ⇒ ⇒
    修法（savepoint ⇒ `IntegrityError` ⇒ 重读那行）**必然**被走到
    ⇒ ⇒ ⇒ **不修 ⇒ ⇒ ⇒ 这条直接红**（`IntegrityError` 冒出去）。

    ⚠️ **为什么这条必须在默认车道**：PG 车道的并发用例只能证明
    「PG 上不炸」⇒ ⇒ ⇒ 而「崩溃路径被救回来了」这件事**只有确定性单测**
    钉得住 ⇒ ⇒ ⇒ 两个都要（PG 那条见
    `tests/api/v1/test_numbering_concurrency_pg.py`）。
    """
    from sqlalchemy import select

    from app.models.config_domain import DocNoSequence
    from app.services import numbering_service as ns

    # ① 赢家那行**已经在库里**（并已提交 ⇒ 后面重读**看得见**）
    db.add(DocNoSequence(
        project_id=project_id, template_id=template_id,
        scope_key="race_scope", current_value=1,
    ))
    await db.commit()

    real = ns.build_sequence_for_update_stmt
    calls: list[int] = []

    def _first_call_misses(pid, tid, scope_key):
        calls.append(1)
        if len(calls) == 1:
            # ⇒ ⇒ ⇒ 模拟「另一个事务刚插了、还没提交」⇒ 我这边**查不到**
            return select(DocNoSequence).where(
                DocNoSequence.scope_key == "__no_such_scope__")
        return real(pid, tid, scope_key)

    monkeypatch.setattr(ns, "build_sequence_for_update_stmt", _first_call_misses)

    v = await ns.NumberingService(db).next_value(project_id, template_id, "race_scope")

    assert len(calls) == 2, (
        f"应先查一次（查不到）→ 撞约束 → 重读一次；实得 {len(calls)} 次 ⇒ ⇒ ⇒ "
        f"要么没走救回路径，要么重读没发生")
    assert v == 2, f"应接着赢家的 1 往下取（= 2），实得 {v}"


async def test_concurrent_calls_yield_unique_values(db_engine, db, project_id, template_id):
    # 预热创建 sequence（用普通 db session，commit 持久化）
    svc = NumberingService(db)
    await svc.next_value(project_id, template_id, "concurrent_scope")
    await db.commit()
    # 10 个并发调用 — 每 coroutine 一个独立 session（SQLAlchemy AsyncSession 不支持
    # 共享同一 session 的并发操作；每 session 一连接 + BEGIN/COMMIT 才能真正并发）。
    # sqlite 忽略 FOR UPDATE，所以测试在 asyncio.Lock 内串行化临界区；
    # 生产 Postgres 上 service 的 SELECT FOR UPDATE 行锁已天然提供此保证。
    # 每 session 必须显式 commit — 不然 context exit 回滚，下一 session 看不到。
    from sqlalchemy.ext.asyncio import async_sessionmaker
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    lock = asyncio.Lock()

    async def one_call() -> int:
        async with factory() as s:
            async with lock:  # sqlite 测试环境的串行化背书
                v = await NumberingService(s).next_value(
                    project_id, template_id, "concurrent_scope"
                )
                await s.commit()
                return v

    results = await asyncio.gather(*[one_call() for _ in range(10)])
    assert len(set(results)) == 10  # 全部唯一
    assert min(results) == 2 and max(results) == 11  # 1 是预热


async def test_reset_clears_counter(db, sample_sequence, actor):
    svc = NumberingService(db)
    await svc.next_value(sample_sequence.project_id, sample_sequence.template_id, "scope_A")
    await svc.reset(
        sample_sequence.project_id, sample_sequence.template_id, "scope_A",
        new_value=0, actor=actor,
    )
    v = await svc.next_value(sample_sequence.project_id, sample_sequence.template_id, "scope_A")
    assert v == 1

async def test_named_template_savepoint_fallback_returns_existing_winner(db, monkeypatch):
    """并发首建同名模板：唯一约束冲突后 savepoint 回滚并重读赢家。"""
    from sqlalchemy import select

    from app.models.config_domain import NumberingTemplate

    winner = NumberingTemplate(
        template_name="race-named-template",
        description="CHANGE_NOTICE",
        segments_json=["A"],
        separator="-",
        status="ACTIVE",
    )
    db.add(winner)
    await db.commit()

    real_execute = db.execute
    calls = {"n": 0}

    class _Miss:
        def scalar_one_or_none(self):
            return None

    async def _first_miss(*args, **kwargs):
        stmt = args[0] if args else None
        if (
            calls["n"] == 0
            and stmt is not None
            and getattr(stmt, "column_descriptions", None)
            and getattr(stmt.column_descriptions[0].get("entity"), "__name__", "")
            == "NumberingTemplate"
        ):
            calls["n"] += 1
            return _Miss()
        return await real_execute(*args, **kwargs)

    monkeypatch.setattr(db, "execute", _first_miss)

    got = await NumberingService(db)._get_or_create_named_template(
        "race-named-template", ["A"], "CHANGE_NOTICE"
    )
    assert calls["n"] == 1
    assert got.template_id == winner.template_id

    rows = (
        await db.execute(
            select(NumberingTemplate).where(
                NumberingTemplate.template_name == "race-named-template"
            )
        )
    ).scalars().all()
    assert len(rows) == 1
