---
module: pcs-backend · app/api/v1/ws.py（通知 WebSocket）
date: 2026-12-14
problem_type: framework_integration_issue
component: api
severity: high
symptoms:
  - "PG 车道「跨 worker 推送」用例**偶发红**（连跑 10 轮红 2 轮）⇒ ⇒ ⇒ 与默认车道并发时更容易红"
  - "客户端**以为连上了**（握手 101 成功）⇒ ⇒ ⇒ 但 Redis 订阅**还没建好** ⇒ ⇒ ⇒ 那一刻发布的消息**丢失**"
  - "握手被拒时：`accept()` **之前** `close()` ⇒ close code 与 reason **到不了客户端** ⇒ ⇒ ⇒ 客户端**无法区分**「被停用」与「token 坏了」"
  - "更隐蔽的一半：Starlette 的 `TestClient` 会把 accept 前的 close **还原成** `WebSocketDisconnect(1008)` ⇒ ⇒ ⇒ **测试读得到 reason，部署里读不到**"
root_cause: async_websocket_handshake_ordering_hides_race_and_reason
resolution_type: source_fix_and_test
framework_version: FastAPI / Starlette / Redis 7 pub-sub / uvicorn
related_components:
  - api
  - worker
  - testing_framework
tags:
  - websocket
  - race-condition
  - redis-pubsub
  - handshake-order
  - testclient-divergence
---

# WebSocket：**订阅先于握手** · 拒绝时**先 accept 再 close**

## 1. 两个同源问题：都是「顺序」

### 1.1 丢消息：握手成功 ⇒ 订阅尚未就位

旧顺序：

```
accept()        ← 客户端认为连上了
registry.add()  ← Redis 订阅**这时**才建
```

⇒ ⇒ ⇒ 客户端「已连接」与「订阅就位」之间有一个**窗口** ⇒ ⇒ ⇒ 那个窗口里
发布的通知**永久丢失**（Redis pub/sub **没有补发**）⇒ ⇒ ⇒ 典型的**竞态**。

⇒ 症状 = **偶发红**的跨 worker 推送用例（实测连跑 10 轮红 2 轮；与别的重负载并发时窗口更易被挤掉）。

**修法**：**订阅就位再 `accept()`** ⇒ ⇒ ⇒ 握手成功 ⇒ ⇒ ⇒ 订阅**必然**已就位 ⇒ ⇒ ⇒ 消息不再丢。

⚠️ `registry.add()` **失败** ⇒ 握手**不能**成功 ⇒ ⇒ ⇒ 走拒绝路径；
且 `add` 可能**已经**把 sink 挂进 `_sinks` 再失败 ⇒ ⇒ ⇒ **必须摘掉**（不泄漏）。

### 1.2 拒绝原因到不了客户端

ASGI 规定：**`accept()` 之前**的 `close()` ⇒ 服务端把它当成 **HTTP 403 握手拒绝**
⇒ ⇒ ⇒ close code（1008）与 reason（`USER_DISABLED` / `MISSING_TOKEN` / `INVALID_TOKEN`）
**到不了客户端** ⇒ ⇒ ⇒ 每一种拒绝在客户端看来**完全一样**。

**修法**：**先 `accept()` 再 `close(1008, reason=<错误码>)`** ⇒ ⇒ ⇒ 握手**真的完成**（HTTP 101）
⇒ ⇒ ⇒ 随后立刻带 reason 关连接 ⇒ ⇒ ⇒ 客户端能**分流**。

## 2. ⚠️ `TestClient` 会**掩盖**真实的拒绝语义

Starlette 的 `TestClient` 把 accept 前的 close **还原成** `WebSocketDisconnect(1008)`
⇒ ⇒ ⇒ **测试能读到 reason** ⇒ ⇒ ⇒ **但部署里（uvicorn）reason 到不了**
⇒ ⇒ ⇒ 「**绿灯的测试，nobody 能观测的通道**」。

⇒ ⇒ ⇒ 改顺序**之后**，测试与部署**才第一次一致** ⇒ ⇒ ⇒ 这类用例的绿灯才携带信息。

## 3. 客户端契约（前端接上时照着写）

| 事件 | 含义 |
|---|---|
| 握手 **101** | 连接**已建立** ⇒ 客户端**必须**处理「**刚连上就断**」（`onopen` 紧跟 `onclose`）|
| `onclose.code = 1008` | **policy violation** ⇒ **不是**正常关闭 |
| `onclose.reason` | **错误码**：`MISSING_TOKEN` / `INVALID_TOKEN` / `USER_DISABLED` / `HANDSHAKE_FAILED` ⇒ ⇒ ⇒ **按它分流** |

⚠️ 代价是显式的：客户端会看到「刚连上就断」⇒ ⇒ ⇒ **契约必须写下来**（本仓目前**没有**前端 WS 消费者 ⇒ 配套成本为 0）。

## 4. 可复用的做法

1. **凡是有「订阅/注册/建连」这类「就位」语义** ⇒ ⇒ ⇒ **就位在前**，`accept()` 在**最后**。
2. **拒绝路径想带原因** ⇒ ⇒ ⇒ **先 accept 再 close** ⇒ ⇒ ⇒ 顺手把「客户端会看到刚连上就断」写进契约。
3. **测试替身与真实 server 语义不一致时** ⇒ ⇒ ⇒ 绿灯**不可信** ⇒ ⇒ ⇒ 用例要覆盖**真实传输语义**（或至少在注释里记下差异）。
4. 账号状态判定要**两条路径对齐**：投递前复检按 `user_id` 查不到**遗留行**（`user_id` ≠ 派生值）⇒ ⇒ ⇒ 兜底按 `username` 查。

## 5. 相关

- 缺陷记录：`.wolf/buglog.json`（TODO-280 · TODO-144 · TODO-145）
- 改动：`pcs-backend/app/api/v1/ws.py`（`registry.add()` 与 `websocket.accept()` 换序 · `_reject_handshake()`）
- 同类模式：`docs/solutions/testing-issues/test-lane-driver-must-match-production-driver.md`（替身与生产驱动必须一致）
