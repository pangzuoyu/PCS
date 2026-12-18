"""E2E-017：AI 端点 501 + 审计行落库（P10-B · T6）。

## ⚠️ 两段式（不引 Redis / worker）

1. **入队** —— spy `app.core.ai_audit_middleware.enqueue_ai_audit_log`
   ⇒ 断言「**被调了**」且**参数对**（request_id / status_code / endpoint）
   ⇒ ⚠️ **只断落库会漏掉中间件那段**（压根没入队时照样绿）
2. **落库** —— 直调 `app.workers.ai_audit_tasks.write_ai_audit_log`
   ⇒ **真 PG** 里 `ai_audit_log` 有一行

⇒ **不起 ARQ worker**（车道不引 Redis / worker 进程）
⇒ ⚠️ 「真过 Redis + worker」那一段仍未覆盖 ⇒ **TODO-155**。

## ⚠️ 桩的是「**定义处**」（批 A3-3 · T3-b 之后）

`app/core/ai_audit_middleware.py` 现在**不 import** `services`（`core` 必须**零向上依赖**）
⇒ ⇒ ⇒ 入队函数由 `app/main.py` **构造注入**，且注入的是**一个晚绑定包装**
（`main._enqueue_ai_audit_log` ⇒ 调用时才去取 `ai_arq_queue.enqueue_ai_audit_log`）
⇒ ⇒ ⇒ ⇒ **桩定义处即可生效**（且与「app 何时被创建」**无关**）。

⚠️ **为什么不是「桩消费者侧」**（bug-2162 的教训原本针对 `from x import y`）：
那个形状下中间件**自己**持有绑定 ⇒ 只能桩消费者的名字；
现在中间件**只持有一个注入的包装** ⇒ 桩**定义处**（`arq_queue.enqueue_ai_audit_log`）就行
⇒ ⇒ ⇒ 不必去摸「已建好的 app 里那个中间件实例的私有属性」。
"""
from __future__ import annotations

import pytest


@pytest.mark.e2e
async def test_e2e_017_ai_endpoint_returns_501_and_the_audit_row_is_persisted(
    e2e_client, role_headers, e2e_seed, monkeypatch
):
    """① 端点 501 ② 入队被调且参数对 ③ 直调写库任务 ⇒ 真 PG 里有一行。"""
    import app.services.ai.arq_queue as arq_queue

    calls: list[dict] = []

    async def _fake_enqueue(**kwargs) -> None:
        calls.append(kwargs)

    # ⚠️ 桩**定义处**（批 A3-3 之后：注入点是**晚绑定包装** ⇒ 桩定义处即生效
    # ⇒ ⇒ ⇒ 且与「app 何时被创建」无关）
    monkeypatch.setattr(
        arq_queue, "enqueue_ai_audit_log", _fake_enqueue, raising=True
    )

    # ① 端点：501 + AI_NOT_IMPLEMENTED
    # ⚠️ **批 2 Task 11（`TODO-150`）**：AI 端点按**项目内角色**分权 ⇒
    # ⇒ ⇒ 必须带 `context.projectId` ⇒ ⇒ ⇒ 且该用户的项目内角色要在白名单里
    # ⇒ ⇒ ⇒ （`e2e-designer` 在种子里是 `DESIGNER` ⇒ 过闸）
    resp = await e2e_client.post(
        "/api/v1/ai/intent",
        json={
            "text": "E2E 场景的意图",
            "context": {"projectId": str(e2e_seed["project_id"])},
        },
        headers=role_headers("DESIGNER"),
    )
    assert resp.status_code == 501, (
        f"AI 端点应返回 501 ⇒ {resp.status_code} {resp.text[:200]}"
    )
    assert resp.json().get("code") == "AI_NOT_IMPLEMENTED", (
        f"错误码不对：{resp.text[:200]}"
    )

    # ② 入队被调了 + 参数对
    assert calls, "中间件**没入队** ⇒ 审计链断了（只断落库会漏掉这一段）"
    fields = calls[0]
    assert fields.get("request_id"), f"入队参数缺 request_id：{sorted(fields)}"
    assert fields.get("status_code") == 501, (
        f"入队的 status_code 不对：{fields.get('status_code')}"
    )
    assert "/ai/" in str(fields.get("endpoint", "")), (
        f"入队的 endpoint 不对：{fields.get('endpoint')}"
    )

    # ③ 直调写库任务 ⇒ 真 PG 里真有一行
    from app.workers.ai_audit_tasks import write_ai_audit_log

    factory = e2e_client._e2e_session_factory  # type: ignore[attr-defined]
    await write_ai_audit_log(
        {"session_factory": factory, "job_id": "e2e-017", "job_try": 1}, **fields
    )

    from sqlalchemy import text as _text

    async with factory() as session:
        rows = (
            await session.execute(
                _text(
                    "SELECT request_id, endpoint, status_code FROM ai_audit_log "
                    "WHERE request_id = :rid"
                ),
                {"rid": fields["request_id"]},
            )
        ).mappings().all()
    assert len(rows) == 1, f"审计行数不对：{len(rows)}（要 1 行）"
    assert rows[0]["status_code"] == 501, f"落库的 status_code 不对：{rows[0]}"
