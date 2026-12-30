"""TODO-155：**真 Redis + 真 ARQ worker** 的端到端覆盖（AI 审计 + 报表生成）。

## 为什么要有这条

「入队 → Redis → worker 消费 → 改状态」那一段此前**从来没有端到端覆盖过**：

- **AI 审计**：`app/core/ai_audit_middleware.py` → `services/ai/arq_queue.py`
  ⇒ ⇒ ⇒ **入队失败是静默降级**（记 warning · **不抛**）⇒ ⇒ ⇒ 「Redis 挂了」
  的症状是「**审计表对 AI 调用失明**」⇒ ⇒ ⇒ 没有端到端用例就没人知道；
- **报表生成**：`POST /api/v1/report/generate` → `create_pool(...)` → worker
  ⇒ ⇒ ⇒ 入队失败 ⇒ 就地把那行标 `FAILED` ⇒ ⇒ ⇒ 「轮询到成功」**不可达**。

⇒ ⇒ ⇒ 此前那两条 E2E（`test_e2e_ai_audit.py` / `test_e2e_report.py`）都是
**两段式 / 三段式**：**桩掉入队** + **直调任务体** ⇒ ⇒ ⇒ **队列那一段被跳过**
⇒ ⇒ ⇒ 「Redis 挂了 / worker 漏注册任务 / job 被 ARQ 当场判死」这三个
失败形状**照样绿**（而这三个正是本仓最恨的**假绿**）。

## 这条怎么补

**进程内**起一个**真** ARQ worker（连**真** Redis）⇒ ⇒ ⇒ 于是
「HTTP 入队 → Redis → worker 消费 → 落库 / 改状态」整条链**真的走一遍**。

⚠️ **worker 的 DB session 指向隔离 schema** —— `e2e_client` fixture 已经把
`app/db/session.py` 的**模块级单例**换成隔离 schema 的 engine/factory
⇒ ⇒ ⇒ worker 的 `ctx["session_factory"]` 拿到的就是**同一个**
⇒ ⇒ ⇒ worker 写的行落在**隔离 schema**（public 一个字节不动 · 有
`public_baseline` 守卫兜着）。

⚠️ **不跑 `on_shutdown`** —— 它会 `dispose_engines_async()` ⇒ ⇒ ⇒
把车道正在用的 engine 拆掉 ⇒ ⇒ ⇒ 后面所有用例全炸。

⚠️ **Redis 不可达 ⇒ 直接判红（不 skip）** —— 同 `test_e2e_ldap_login.py` 的
口径（车道闸门③本就「有 skip ⇒ 判红」⇒ ⇒ ⇒ 用 skip 表达「环境没就位」
= 车道绿灯**不携带信息**）。
"""
from __future__ import annotations

import asyncio
import time

import pytest
import pytest_asyncio
from sqlalchemy import text

#: E2E 车道专属（真 PG · 隔离 schema · 真 Redis · 真 ARQ worker）。
pytestmark = pytest.mark.e2e

#: 轮询上限（秒）—— worker 的 `poll_delay` 是 0.2s ⇒ 30s 足够宽。
POLL_TIMEOUT_S = 30.0

#: 轮询间隔（秒）。
POLL_INTERVAL_S = 0.2

#: 固定计算书报表类型（`app/services/report/collector.py::REPORT_TYPES`）。
REPORT_TYPE = "PIPING_CALC_BOOK"


# ---------------------------------------------------------------------------
# fixture：真 Redis + 真 ARQ worker
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def redis_reachable() -> str:
    """确认**真 Redis** 可达 ⇒ ⇒ 否则直接判红（附上怎么起）。

    ⚠️ **不 skip**（理由见模块 docstring）—— 「没 Redis」是**环境没就位**，
    不是「用例不适用」⇒ ⇒ ⇒ 报成 skip 会让车道绿灯**不携带信息**。
    """
    import redis

    from app.core.config import get_settings

    url = get_settings().redis_url
    try:
        client = redis.Redis.from_url(url, socket_connect_timeout=2)
        client.ping()
        client.close()
    except Exception as exc:  # noqa: BLE001 —— 任何连不上都判红
        pytest.fail(
            f"Redis 不可达（{url}）：{type(exc).__name__}: {exc}\n"
            "⇒ 先起：docker compose up -d redis"
        )
    return url


@pytest_asyncio.fixture
async def arq_worker(e2e_client, redis_reachable):
    """**进程内**的真 ARQ worker（连真 Redis · 消费真队列）。

    ⚠️ **必须依赖 `e2e_client`** —— 它把 `app/db/session.py` 的模块级单例
    换成**隔离 schema** 的 engine/factory ⇒ ⇒ ⇒ worker 的
    `ctx["session_factory"]` 拿到的就是隔离 schema 那一个
    ⇒ ⇒ ⇒ worker 写的行**不落在 public**。

    ⚠️ **`cron_jobs=[]`** —— 车道里**不跑** cron（那是生产守护进程的活）
    ⇒ ⇒ ⇒ 且 cron 任务会碰 AD 同步之类与本条无关的东西。

    ⚠️ **`handle_signals=False`** —— 测试进程里不该抢 SIGINT/SIGTERM。

    ⚠️ **`on_shutdown=None`** —— 生产那个钩子会 `dispose_engines_async()`
    ⇒ ⇒ ⇒ 把车道正在用的 engine 拆掉 ⇒ ⇒ ⇒ 后续用例全炸。
    """
    import asyncio as _asyncio

    from arq.connections import RedisSettings
    from arq.worker import Worker

    from app.core.config import get_settings
    from app.workers.worker import WorkerSettings

    worker = Worker(
        functions=WorkerSettings.functions,
        cron_jobs=[],
        redis_settings=RedisSettings.from_dsn(get_settings().redis_url),
        on_startup=WorkerSettings.on_startup,
        on_shutdown=None,
        handle_signals=False,
        max_jobs=2,
        job_timeout=120,
        poll_delay=0.2,
        health_check_interval=60,
        # ⚠️ **不重试** —— 车道的目的是「跑一遍」，重试会把失败**藏起来**
        # ⇒ ⇒ ⇒ 且失败会一直占着槽位。
        retry_jobs=False,
    )
    task = _asyncio.create_task(worker.main())

    # ⚠️ **等 worker 真的连上 Redis + 跑完 on_startup**（进入 poll 循环前）
    deadline = time.monotonic() + 10.0
    while "session_factory" not in worker.ctx and time.monotonic() < deadline:
        if task.done():
            raise AssertionError(f"ARQ worker 启动失败：{task.exception()!r}")
        await _asyncio.sleep(0.05)
    assert "session_factory" in worker.ctx, "ARQ worker 10 秒内没就绪"
    try:
        yield worker
    finally:
        task.cancel()
        await _asyncio.gather(task, return_exceptions=True)
        await worker.close()


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


async def _wait_for_audit_row(factory, request_id: str) -> list:
    """等 `ai_audit_log` 里出现 `request_id` 那一行（**轮询** ⇒ 不是 sleep 猜）。

    ⚠️ **轮询而不是固定 sleep** —— worker 消费快慢随机器负载变
    ⇒ ⇒ ⇒ 固定 sleep 要么「白等」要么「偶发红」。
    """
    sql = text(
        "SELECT request_id, endpoint, status_code, operation "
        "FROM ai_audit_log WHERE request_id = :rid"
    )
    deadline = time.monotonic() + POLL_TIMEOUT_S
    async with factory() as session:
        while True:
            rows = (await session.execute(sql, {"rid": request_id})).mappings().all()
            if rows:
                return list(rows)
            if time.monotonic() >= deadline:
                return []
            await asyncio.sleep(POLL_INTERVAL_S)


async def _wait_for_report_status(client, file_id: str, headers: dict) -> str:
    """轮询报表状态端点 ⇒ 返回**终态**（`SUCCEEDED` / `FAILED`）。"""
    deadline = time.monotonic() + POLL_TIMEOUT_S
    last = ""
    while True:
        resp = await client.get(f"/api/v1/report/{file_id}/status", headers=headers)
        assert resp.status_code == 200, (
            f"读报表状态失败：{resp.status_code} {resp.text[:300]}"
        )
        last = resp.json().get("status", "")
        if last in ("SUCCEEDED", "FAILED"):
            return last
        if time.monotonic() >= deadline:
            return last
        await asyncio.sleep(POLL_INTERVAL_S)


# ---------------------------------------------------------------------------
# ① AI 审计：入队 → Redis → worker 消费 → 落库
# ---------------------------------------------------------------------------


@pytest.mark.e2e
async def test_ai_audit_row_is_written_by_a_real_redis_worker(
    e2e_client, arq_worker, redis_reachable, role_headers, e2e_seed
):
    """真 bind → 真入队 → 真 Redis → **真 worker 消费** ⇒ 审计行落库。

    ⚠️ **这行的唯一写入者是 worker 任务**（`app/workers/ai_audit_tasks.py`
    ⇒ 全仓只有它写 `ai_audit_log`）⇒ ⇒ ⇒ **这行存在 = worker 真的消费了
    那个 job** ⇒ ⇒ ⇒ 「队列断了」会当场红（而不是「照样绿」）。

    ⚠️ **批 2 Task 11（`TODO-150`）**：AI 端点按**项目内角色**分权 ⇒
    ⇒ ⇒ 必须带 `context.projectId` ⇒ ⇒ ⇒ 否则 403（不是 501）⇒ ⇒ ⇒ 本用例
    ⇒ ⇒ ⇒ 传种子的 `project_id`（`e2e-designer` 的项目内角色 = `DESIGNER`）。
    """
    resp = await e2e_client.post(
        "/api/v1/ai/intent",
        json={
            "text": "TODO-155 的真实队列审计",
            "context": {"projectId": str(e2e_seed["project_id"])},
        },
        headers=role_headers("DESIGNER"),
    )
    assert resp.status_code == 501, (
        f"AI 端点应返回 501 ⇒ {resp.status_code} {resp.text[:200]}"
    )
    request_id = resp.headers.get("X-Request-ID")
    assert request_id, "响应没有 X-Request-ID ⇒ 拿不到审计行的键"

    factory = e2e_client._e2e_session_factory  # type: ignore[attr-defined]
    rows = await _wait_for_audit_row(factory, request_id)

    assert rows, (
        f"AI 审计行没落库 ⇒ ⇒ ⇒ 队列那一段断了（入队失败是**静默降级** ⇒ "
        f"症状就是「审计表对 AI 调用失明」）⇒ ⇒ ⇒ request_id={request_id}"
    )
    assert len(rows) == 1, f"审计行数不对（要 1 行）：{len(rows)}"
    row = rows[0]
    assert row["endpoint"] == "/api/v1/ai/intent", row
    assert row["status_code"] == 501, row
    assert row["operation"] == "AI_REQUEST", row


# ---------------------------------------------------------------------------
# ② 报表生成：入队 → Redis → worker 消费 → 状态变更
# ---------------------------------------------------------------------------


@pytest.mark.e2e
async def test_report_generation_completes_through_a_real_redis_worker(
    e2e_client, arq_worker, redis_reachable, role_headers, e2e_seed
):
    """`POST /report/generate` ⇒ **202** ⇒ 真 Redis ⇒ 真 worker ⇒ **SUCCEEDED**。

    ⚠️ **这一条同时断两件事**：① 状态**真的**从 PENDING 变成 SUCCEEDED
    （⇒ worker 消费了）② Redis 里**有那个 job 的结果**
    （`arq:result:<task_id>` ⇒ ⇒ ⇒ job **真的**跑完并落了结果，
    不是「被别的东西改了状态」）。
    """
    headers = role_headers("DESIGNER")
    resp = await e2e_client.post(
        "/api/v1/report/generate",
        json={
            "report_type": REPORT_TYPE,
            "project_id": str(e2e_seed["project_id"]),
            "record_ids": [str(e2e_seed["record_id"])],
            "output_format": "xlsx",
        },
        headers=headers,
    )
    assert resp.status_code == 202, (
        f"报表生成端点没受理（202）⇒ {resp.status_code} {resp.text[:300]}"
        " ⇒ ⇒ ⇒ Redis 不可达 ⇒ ⇒ ⇒ **不 skip**（那会让车道绿灯不携带信息）"
    )
    body = resp.json()
    task_id = body["task_id"]
    file_id = body["report_file_id"]

    status = await _wait_for_report_status(e2e_client, file_id, headers)
    assert status == "SUCCEEDED", (
        f"报表没跑成功（状态 {status}）⇒ ⇒ ⇒ worker 没消费 / 消费了但失败 "
        f"⇒ ⇒ ⇒ 这是本条要断的那一段"
    )

    # ② Redis 里有那个 job 的**结果** ⇒ job 真的**跑完**了（不是被别人改了状态）
    import redis

    from arq.constants import result_key_prefix

    client = redis.Redis.from_url(redis_reachable, socket_connect_timeout=2)
    try:
        raw = client.get(result_key_prefix + task_id)
    finally:
        client.close()
    assert raw is not None, (
        f"Redis 里没有 {result_key_prefix}{task_id} ⇒ ⇒ ⇒ "
        "那个 job 根本没被 ARQ 跑完 ⇒ ⇒ ⇒ 状态变化是别处来的"
    )
