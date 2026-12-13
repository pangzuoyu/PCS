"""纯计算端点「缺省输入 ⇒ **不许 5xx**」棘轮（TODO-272 ③）。

## 缺陷（批 S1 实测 · TODO-272）

`POST /api/v1/cv/calculate` 的请求契约里 `SG` / `dP_bar` **可空** ⇒ ⇒ ⇒
缺省时 `cv_engine` 拿 `None` 参与数值比较（`None <= 0`）⇒ ⇒ ⇒
**TypeError ⇒ ⇒ ⇒ 500**（本该 422）。

⇒ ⇒ ⇒ **可空契约字段 + 引擎直接参与比较** = 一族缺陷，**不是**孤例。

## 本棘轮做什么

把守卫矩阵（S1）里**全部纯计算类端点**用**最小请求体**打一遍 ⇒ ⇒ ⇒
断言**没有一个**返回 ≥500（唯一例外：`POST /report/generate` 故意
返回 **503 `REPORT_QUEUE_UNAVAILABLE`** —— 队列不可用，**不是**崩溃）。

⇒ ⇒ ⇒ 这条棘轮把「缺省 ⇒ 500」从**一次性人工排查**变成**持续回归防线**。

## 为什么用矩阵的最小请求体

矩阵的 body 是从 OpenAPI 派生的**最小合法体** ⇒ ⇒ ⇒ 刻意**不含**
那些「契约里可空、但计算必须有」的字段 ⇒ ⇒ ⇒ **正是缺省路径**
⇒ ⇒ ⇒ 缺省路径**每次**都被这条棘轮走到。

## 允许的例外

- `POST /report/generate` ⇒ **503 `REPORT_QUEUE_UNAVAILABLE`**
  （队列未启动 ⇒ 设计上的 503，不是崩溃；见 `ALLOWED_5XX`）。
"""
# client-ok: **TODO-141 存量基线** —— 本文件用 `client` ⇒ ⇒ ⇒ 守卫「无权时」
#   会被**自动补一条授权** ⇒ ⇒ ⇒ ⇒ **本文件测不出「端点缺项目守卫」**
#   ⇒ ⇒ ⇒ 守卫语义另由 `strict_client` 专用用例覆盖
#   （`tests/api/v1/test_strict_client_fixture.py` + 守卫台账
#   `AUDITED_PROJECT_SCOPED_ENDPOINTS`）⇒ ⇒ ⇒
#   **迁到 `strict_client` 时删掉本行**（棘轮随之收紧 · 数量只许降）。
from __future__ import annotations

import uuid

import pytest
from test_guard_matrix_strict import (
    S1_CASES,
    Case,
    _seed_project,
    _send,
    _user_id,
)

#: **纯计算**类端点的路径关键字（POST + 命中其一）。
COMPUTE_PATH_KEYWORDS = (
    "calculate",
    "sizing",
    "design",
    "generate",
    "validate",
    "tip",
    "estimate",
    "summary",
    "aggregate",
)

#: **允许**返回 ≥500 的端点（每条带理由 ⇒ 不许静默放过）。
ALLOWED_5XX: dict[str, str] = {
    "POST /report/generate": "队列未启动 ⇒ 设计上的 503 REPORT_QUEUE_UNAVAILABLE（不是崩溃）",
}


def _is_compute(case: Case) -> bool:
    return case.method == "POST" and any(
        k in case.path for k in COMPUTE_PATH_KEYWORDS
    )


COMPUTE_CASES = [c for c in S1_CASES if _is_compute(c)]


def test_compute_case_set_is_not_empty():
    """棘轮自检：算出来的计算端点集合**不能为空**。

    ⚠️ 若这里红了 ⇒ 说明关键字表过期了 ⇒ 棘轮**静默失效**（什么都没测）。
    ⇒ ⇒ ⇒ 宁可红也不要假绿。
    """
    assert len(COMPUTE_CASES) >= 10, (
        f"计算端点集合只有 {len(COMPUTE_CASES)} 个 ⇒ 关键字表可能已过期："
        f"{[c.path for c in COMPUTE_CASES]}"
    )


@pytest.mark.asyncio
async def test_compute_endpoints_never_return_5xx(client, db_session):
    """全部纯计算端点 · 最小请求体 ⇒ **没有** ≥500。

    ⚠️ `db_session` 与 `client` **同一个** session ⇒ 种子对请求可见。
    """
    offenders: list[str] = []
    detail: list[str] = []
    for case in COMPUTE_CASES:
        await _seed_project(
            db_session, uuid.UUID(case.project_id), _user_id(case)
        )
        await db_session.commit()
        try:
            resp = await _send(client, case, "DESIGNER")
        except Exception as exc:  # noqa: BLE001 —— 端点抛出来也算「5xx 等价」
            offenders.append(f"{case.method} {case.path}")
            detail.append(f"{case.method} {case.path} ⇒ EXC {type(exc).__name__}: {exc}")
            continue
        if resp.status_code < 500:
            continue
        key = f"{case.method} {case.path}"
        if key in ALLOWED_5XX:
            continue
        offenders.append(key)
        detail.append(f"{key} ⇒ {resp.status_code} {resp.text[:200]}")

    assert not offenders, "计算端点在缺省输入下返回了 5xx：\n" + "\n".join(detail)
