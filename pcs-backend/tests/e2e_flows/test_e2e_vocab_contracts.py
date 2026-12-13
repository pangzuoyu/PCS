"""清理计划 §1.7 覆盖图的**三个 `[GAP→E2E]`**（词表改名 · 契约 · 记录模块 URL）。

## 为什么这三个 GAP 只能在 E2E 车道断

| GAP | 单测车道（内存 SQLite）为什么不够 | E2E 车道（真 PG + 真 app）补什么 |
|---|---|---|
| GAS ⇒ 成功 + 数值 | `cv/calculate` 落 `cv_results` **+** 建 outlet 流（`streams`）⇒ 两张表 + FK + CHECK 全走一遍 | 真 PG 上真落库 ⇒ 「气相路径会炸在落库环节」才看得见 |
| 旧蛇形键 ⇒ 422 | 只断**注册表查表**（纯内存）⇒ 断不到「URL 段 → 模型」这一段 | 真路由 ⇒ 路径参数进端点 ⇒ 真抛 `PcsError` |
| 新键 ⇒ 200 | 同上 ⇒ 且「记录存在」也断不到 | 真记录行 + 真项目守卫 ⇒ 走完全程 |

## ⚠️ 三个断言各自钉住什么（**不许互相顶替**）

| GAP | 断言 | 钉住 |
|---|---|---|
| GAS ⇒ 成功 + 数值 | `201` + `Cv_calculated > 0` | `274` 的缺口（此前**恒 422**）|
| 旧蛇形键 ⇒ 422 | `422` + 信封 `code == "RECORD_MODULE_UNKNOWN"` | `055` 改名**不兼容是预期的**（无兼容期）|
| 新键 ⇒ 200 | `200` + `total == 0` | `055` 改名后**新键真的可用**（否则改名 = 把记录面全断）|

⚠️ **「旧键 422」不许拿 404 / 500 凑数** —— 那是**另一个**失败模式
（「记录不存在」/「守卫炸了」）⇒ ⇒ ⇒ 必须断**信封里的 code**
⇒ 否则「守卫炸了」也会绿。

## ⚠️ 车道入口

`e2e` 标记的用例在**默认车道被静默 skip**（`tests/e2e_flows/conftest.py`
的闸门）⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**它们跑过
⇒ ⇒ ⇒ 必须经 `scripts/pytest_e2e.sh`（**唯一入口**）跑。
"""
from __future__ import annotations

import uuid

import pytest

from tests.api.v1.test_cv_gas_phase import _gas_body

#: 记录模块 URL 的**旧**蛇形键（`055` 改名前的注册表键）。
OLD_SNAKE_KEY = "cv_result"

#: 记录模块 URL 的**新**键（`055` 改名后 = **类名**）。
NEW_CLASS_KEY = "CvResult"


def _seed_stream_id(e2e_seed) -> uuid.UUID:
    """种子里的一**条**物流（`cv/calculate` 的 `source_stream_id`）。"""
    ids = e2e_seed["stream_ids"]
    assert ids, "种子没灌物流 ⇒ GAS 场景无从下手"
    return uuid.UUID(str(ids[0]))


async def _calc_gas(e2e_client, e2e_seed, role_headers) -> dict:
    """跑一次 GAS 工况的 `cv/calculate` ⇒ 返回响应体（失败即断言）。"""
    body = _gas_body(
        uuid.UUID(str(e2e_seed["project_id"])),
        uuid.UUID(str(e2e_seed["workspace_id"])),
        _seed_stream_id(e2e_seed),
    )
    r = await e2e_client.post(
        "/api/v1/cv/calculate",
        json=body,
        headers=role_headers("DESIGNER"),
    )
    assert r.status_code == 201, f"气相计算没跑通：{r.status_code} {r.text}"
    return r.json()


@pytest.mark.e2e
async def test_gas工况算出Cv而不是恒422(e2e_client, role_headers, e2e_seed):
    """`[GAP→E2E]` **GAS ⇒ 成功 + 数值**（此前**恒 422**）。

    ⚠️ 状态码是 **201**（端点 `status_code=201`）⇒ 覆盖图里写的「200」
    指的是「**成功**」这个语义 ⇒ ⇒ ⇒ 断 201 才是对的。
    """
    payload = await _calc_gas(e2e_client, e2e_seed, role_headers)

    assert payload["fluid_phase"] == "GAS", payload
    # ⚠️ **数值必须为正** —— 「201 但值是 0 / NaN」也是缺口（引擎算不出来）
    assert payload["Cv_calculated"] > 0, payload
    assert payload["cv_result_id"], payload


@pytest.mark.e2e
async def test_旧蛇形键的记录模块URL被拒422(e2e_client, role_headers, e2e_seed):
    """`[GAP→E2E]` **旧蛇形键 ⇒ 422**（`055` 改名**不兼容是预期的**）。

    ⚠️ 断的是**信封里的 code** ⇒ 「守卫炸了（500）」/「记录不存在（404）」
    都**不算过** ⇒ ⇒ ⇒ 免得「另一种失败」把这条 GAP 顶掉。
    """
    payload = await _calc_gas(e2e_client, e2e_seed, role_headers)
    cv_result_id = payload["cv_result_id"]

    r = await e2e_client.get(
        f"/api/v1/records/{OLD_SNAKE_KEY}/{cv_result_id}/comments",
        headers=role_headers("DESIGNER"),
    )
    assert r.status_code == 422, (
        f"旧蛇形键竟没被拒（status={r.status_code}）：{r.text}"
    )
    assert r.json()["code"] == "RECORD_MODULE_UNKNOWN", r.text


@pytest.mark.e2e
async def test_新类名键的记录模块URL可用200(e2e_client, role_headers, e2e_seed):
    """`[GAP→E2E]` **新键 ⇒ 200**（改名**之后**记录面没被断掉）。

    ⚠️ 与上一条**成对** —— 只断「旧键 422」不够：
    「新旧**都** 422」也能满足那条 ⇒ ⇒ ⇒ 这里断**新键真的能用**。
    """
    payload = await _calc_gas(e2e_client, e2e_seed, role_headers)
    cv_result_id = payload["cv_result_id"]

    r = await e2e_client.get(
        f"/api/v1/records/{NEW_CLASS_KEY}/{cv_result_id}/comments",
        headers=role_headers("DESIGNER"),
    )
    assert r.status_code == 200, (
        f"新键不可用（status={r.status_code}）：{r.text}"
    )
    body = r.json()
    assert body["total"] == 0, body
