"""cron 的 `unique=True` 守卫（`TODO-307` I6）。

## 这条守卫钉的是什么

`WorkerSettings.cron_jobs` 里**每个** cron 都必须是 `unique=True`。

## 为什么（ARQ 的真实语义 · 别被文档措辞带偏）

`arq/worker.py:758`：

```python
job_id = f'{cron_job.name}:{to_unix_ms(cron_job.next_run)}' if cron_job.unique else None
```

⇒ ⇒ ⇒ `unique=True` ⇒ **同一个 tick**（同一毫秒）在**整个 Redis 队列**里
**只会被入队一次**（`arq/connections.py:159`：job key 已存在 ⇒ `enqueue_job`
返回 `None` ⇒ 不重复入队）⇒ ⇒ ⇒ **多 worker 部署时，同一档只跑一遍**。

⚠️ **它防的** = 「同一档被跑 N 遍」（N = worker 数）。
⚠️ **它不防的** = 「上一档还没跑完，下一档又开跑」—— 那是**跨 tick**，
`job_id` 含 `next_run` 毫秒 ⇒ ⇒ ⇒ 两档的 key **不同** ⇒ ⇒ ⇒ `unique=True`
**挡不住**。
⇒ ⇒ ⇒ 跨 tick 的串行靠**别的东西**：扫描任务体里那把**全局 advisory lock**
（裁决实施批 I 已加）⇒ ⇒ ⇒ 一轮没跑完 ⇒ 下一轮拿到锁就**跳过** ⇒ 不重叠。

⚠️ 因此 `unique=True` **不会**因为「上一档超时」而**吃掉下一档** ⇒ ⇒ ⇒
ADR-0025 的「≤5 分钟窗口」**不会**因为本条改动而滑动 ✓。

## 为什么这条得写成守卫

`unique=False` 曾经是**默认值之外**的**逐个手写**（三个 cron 各写一次）
⇒ ⇒ ⇒ 新增 cron 时很容易又写 `False` ⇒ ⇒ ⇒ 「多 worker 跑 N 遍」
这种问题**不报错、不告警**，只是**慢 N 倍 + 审计刷 N 遍** ⇒ ⇒ ⇒ 必须有守卫。

（计划原文把这条写成「追加到 `test_worker_registers_all_enqueued_tasks.py`」
⇒ ⇒ ⇒ **偏离**：那个文件的主题是「入队 ⊆ 注册」这条**集合不变量**
⇒ ⇒ ⇒ 混进 cron 调度语义会让它的 docstring 失真 ⇒ ⇒ ⇒ 另起**同目录**文件。
）
"""
from __future__ import annotations


def test_every_cron_is_unique():
    """⚠️ 每个 cron 都必须 `unique=True` ⇒ 同一档只跑一遍。"""
    from app.workers.worker import WorkerSettings

    not_unique = [job.name for job in WorkerSettings.cron_jobs if not job.unique]
    assert not not_unique, (
        f"这些 cron 是 `unique=False` ⇒ ⇒ ⇒ 多 worker 部署时**同一档会跑 N 遍**"
        f"（N = worker 数）⇒ ⇒ ⇒ 慢 N 倍 + 审计刷 N 遍：{not_unique}"
    )


def test_cron_count_is_known():
    """钉住 cron 的**条数** ⇒ 新增/删除 cron 时这条会提醒复核 `unique`。"""
    from app.workers.worker import WorkerSettings

    assert len(WorkerSettings.cron_jobs) == 6, (
        f"cron 条数变了（现在 {len(WorkerSettings.cron_jobs)} 条）"
        " ⇒ ⇒ ⇒ 新增的 cron 必须也 `unique=True`（上面的守卫会查）"
    )
