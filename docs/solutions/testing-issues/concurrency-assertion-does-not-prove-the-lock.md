---
module: pcs-backend tests/services/equip_list/test_sync_service_concurrent_pg.py
date: 2026-12-06
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "一条并发用例：两路 `sync_from_source` 同 tag ⇒ 断言「最终只有 1 行」⇒ 一直绿"
  - "把 `acquire_equip_list_lock` 换成 no-op（变异）⇒ **断言照样绿** ⇒ ⇒ 假绿"
  - "两路 SELECT 的交错由事件循环决定 ⇒ ⇒ 常常「一路先提交、另一路才 SELECT」"
root_cause: end_to_end_concurrency_assertion_is_not_sensitive_to_the_lock
resolution_type: test_and_source_fix
framework_version: pytest 8 / pytest-asyncio / asyncpg
related_components:
  - testing_framework
  - database
tags:
  - false-green
  - concurrency
  - advisory-lock
  - mutation-verification
---

# 并发用例的断言 ≠ 并发机制被证明

## 一句话

**「跑了两条并发路径」不等于「并发机制被证明有效」。**
端到端断言对锁的移除**可能不敏感** ⇒ ⇒ 必须另有一条**直接**证明锁生效的用例。

## 形状

原来的用例（`tests/services/equip_list/test_sync_service.py`）：

```python
t1, t2 = asyncio.create_task(_sync_one()), asyncio.create_task(_sync_one())
r1, r2 = await asyncio.gather(t1, t2)
# ⇒ 断言：DB 里同 (project_id, tag_number) 只有 1 行，且状态 == "E"
```

**变异实测（2026-12-06）**：把 `acquire_equip_list_lock` 换成 no-op
⇒ ⇒ **这条用例照样绿**。

原因：两路任务的 SELECT **交错**由事件循环调度决定
⇒ ⇒ 常见交错是「A 提交完，B 才 SELECT」⇒ ⇒ B 走 UPDATE 分支
⇒ ⇒ **终态与有锁时完全一样**（1 行 + 状态 `E`）。

⇒ ⇒ **断言写的是「终态」，而缺陷改的是「中间过程」** ⇒ ⇒ 终态不变。

## 正确做法：加一条**直接**证明机制的用例

同一把锁，两个**独立连接**：

```python
async with factory() as holder:
    await holder.begin()
    await acquire_equip_list_lock(holder, project_id=..., tag_number=...)
    waiter = asyncio.create_task(_take_lock())     # 另一个连接
    await asyncio.sleep(0.5)
    assert not waiter.done(), "第二个连接没有被挡住 ⇒ advisory lock 没生效"
    # ⇒ ⇒ PG 自己的账
    async with factory() as probe:
        n = await probe.execute(text(
            "SELECT count(*) FROM pg_locks "
            "WHERE locktype = 'advisory' AND NOT granted"))
        assert n.scalar() >= 1
    await holder.commit()                          # 释放
    assert await asyncio.wait_for(waiter, timeout=10) == "got"
```

这条**对变异敏感**：no-op 锁 ⇒ `waiter.done()` 为真 ⇒ 立刻红。

⚠️ **两个连接必须是真 PG** ⇒ asyncpg ⇒ ⇒ `db_engine` / `db_session` 夹具
（`tests/conftest.py`）**永远是 SQLite 内存库**，任何车道里都是
⇒ ⇒ 真库车道需要**自建 session 对**（`get_async_session_factory()`）。

## 配套的三条纪律

1. **两条用例各司其职**：
   - 端到端那条 ⇒ 验**业务终态**（一条行 + 状态 `E`）⇒ 保留；
   - 机制那条 ⇒ 验**锁真的挡住了第二个连接** ⇒ 新增。
2. **变异必须跑对文件**：本仓历史教训（bug-2131 类）—— 变异写在 A 文件，
   断言在 B 文件 ⇒ 绿。⇒ ⇒ 变异与断言**同一条用例链**。
3. **`pg_locks` 是第三方证据**：只看「没被挡住」可能是调度运气
   ⇒ ⇒ 追加一条 `locktype='advisory' AND NOT granted` 的计数断言。

## 车道归属

守卫必须**同时**绑两件事（见 `tests/lane_guards.py::pcs_test_only`）：

- **skipif**（安全闸）：当前库名不是 `pcs_test` ⇒ 跳过 ⇒ 默认车道绝不碰真库；
- **marker**（可达性）：`pcs_test` marker ⇒ `scripts/pytest_pcs_test.sh` 靠它选中
  ⇒ ⇒ 否则仍然是「收集得到但永远 skip」的死用例。

## 关联

- `docs/solutions/testing-issues/guard-without-a-lane-never-runs.md` —— 守卫没有车道就永远不跑
- `docs/solutions/testing-issues/assertion-must-be-sensitive-to-named-defect.md` —— 同族：断言没命中它命名的分支
