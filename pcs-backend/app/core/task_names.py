"""ARQ **任务名**常量 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。

## 为什么要有这个模块

ARQ 入队必须传**名字字符串**（worker 端用 `self.functions[function_name]`
查，字典键全是 `str`）⇒ ⇒ ⇒ **任务名是一份跨层契约**。

原先它以**字面量**散在三处：

| 位置 | 任务 |
|---|---|
| `app/api/v1/report.py` | `generate_report_task` |
| `app/services/report/arq_queue.py` | `execute_definition_task` |
| `app/services/ai/arq_queue.py` | `write_ai_audit_log` |

而为了「函数不存在就**在入队前**炸」，那三处还各带一行

```python
from app.workers.xxx import yyy_task  # noqa: F401
```

⇒ ⇒ ⇒ **`api`/`services` 依赖了 `workers`** ⇒ ⇒ ⇒ 方向是**反的**
（worker 本该在 api/services 之上）⇒ ⇒ ⇒ 分层守卫必红。

⇒ ⇒ ⇒ 于是把名字搬到这里：

1. **`api`/`services` 不再 import `workers`**（worker → 上层是**反向**依赖）；
2. 「入队前就炸」的 **fail-fast 语义改由守卫测试接管** ——
   每个常量值必须 ∈ `WorkerSettings.functions` 里各函数的 `__name__`
   （`tests/workers/test_worker_registers_all_enqueued_tasks.py`）。

⚠️ **本模块只放常量** ⇒ ⇒ ⇒ 不得 import 任何 `app.*`（否则 `core` 就不是叶子了）。
"""
from __future__ import annotations

#: 固定 10 类报表的**生成**任务。
REPORT_TASK = "generate_report_task"

#: 报表构建（REPORT_BUILDER）的**定义执行**任务。
REPORT_BUILDER_TASK = "execute_definition_task"

#: AI 审计日志写入任务（旁路 · 失败降级为一条 warning）。
AI_AUDIT_TASK = "write_ai_audit_log"

__all__ = ["AI_AUDIT_TASK", "REPORT_BUILDER_TASK", "REPORT_TASK"]
