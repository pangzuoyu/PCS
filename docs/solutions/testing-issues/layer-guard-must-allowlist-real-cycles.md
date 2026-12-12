---
module: pcs-backend 分层守卫（tests/architecture/test_imports.py）
date: 2026-12-12
problem_type: testing_issue
component: backend / architecture
severity: medium
symptoms:
  - "把 `app/db` 加进 `LAYERS` 时，计划里写的是「`core` 不可 import `db`」⇒ ⇒ ⇒ 一加上就把 `core/errors.py` 判红"
  - "看着像「遗留违规」⇒ ⇒ ⇒ 直觉处置是**禁掉 core→db** ⇒ ⇒ ⇒ 那会把**真实存在的破循环手法**当成违规"
root_cause: layer_guard_must_distinguish_real_cycle_from_violation
resolution_type: test_and_source_fix
framework_version: Python 3.12 / pytest 8.x
related_components:
  - backend
  - architecture
tags:
  - false-green
  - layering
  - allowlist
---

# 分层守卫遇到**真双向依赖**时：只能 allowlist，不能禁

## 一、事实

`app/core/errors.py` 为了破循环，在**函数体内部**懒导入：

- `app.services.exceptions`（`PcsError` 复用）
- `app.db.session`（建会话以回滚 / 关闭）

⇒ ⇒ ⇒ **`core ↔ services` 与 `core ↔ db` 都是真双向依赖**（不是「谁写错了」）。

## 二、错误处置（会**直接砸掉**生产代码）

把 `core → db` 直接列进 `banned`：

1. 守卫立刻红（`core/errors.py` 命中）⇒ ⇒ ⇒ 但这条违规**是设计本身**；
2. 为了让它绿，只能去改 `core/errors.py` ⇒ ⇒ ⇒ **把破循环手法拆掉**
   ⇒ ⇒ ⇒ 要么变成 import 期死循环，要么把 `PcsError` 复制一份。

⇒ ⇒ ⇒ **为了让守卫变绿而削弱生产代码** = 本仓明令禁止（「不许为了造证据而临时削弱生产守卫」）。

## 三、正确处置（批 A2 段二 · T6 落地）

守卫里把「禁止集合」改成「**允许集合**」，并**逐条写明为什么**：

```python
# 已知遗留 allowlist：core → services / db 的特定导入（不在扩展时违规）
_ALLOWED_CORE_CROSS_LAYER: frozenset[str] = frozenset({"services", "db"})
```

`core/errors.py` 的两条懒导入**只在函数体内**⇒ ⇒ ⇒ import 期**没有**循环 ⇒ ⇒ ⇒
分层守卫（AST 扫**静态** import）看到的是**设计允许**的例外，不是违规。

⚠️ **allowlist 必须带原因注释** —— 否则下一个读代码的人会把这两条从 allowlist 里删掉
⇒ ⇒ ⇒ 守卫当场红 ⇒ ⇒ ⇒ 只会想到「加回去」而不会想到「这是破循环」。

## 四、连带：生成的依赖图要同步

`scripts/gen_module_dependencies.py` 的 `GUARDED_LAYERS` 与守卫的 `LAYERS` **必须一致**
⇒ ⇒ ⇒ 图里那张「被守卫的五层」表才有意义 ⇒ ⇒ ⇒ 否则「图说一套、守卫做一套」。

## 五、自证（**运行时插件 · 仓库零改动**）

要证明「这条新守卫真的在管」，**不要**改仓库文件造证据 ⇒ ⇒ ⇒ 用**运行时插件**在**进程内**换机制：

```bash
PYTHONPATH=/tmp/mutplug_a2s2 MUTATION=M1 uv run pytest -p mutplugin tests/architecture/test_imports.py -q
```

（插件把 `app/db/session.py` 的内容**在读的时候**追加一行 `from app.services...`）
⇒ ⇒ ⇒ 守卫立刻红 ⇒ ⇒ ⇒ **仓库一个字节都没动**。

## 六、教训

> 守卫规则的**形状**（禁 / 允许）必须由**实测的依赖图**决定，
> 而不是由「理想分层图」决定 ⇒ ⇒ ⇒ **理想图**和**真实图**不一致时，
> 真实图里的**例外**要**显式 allowlist + 写明原因** ⇒ ⇒ ⇒ 不能靠改生产代码去迎合理想图。

---

## 七、延伸（批 A3-2 · 2026-12-12）：守卫从「五层」扩到「**七层**」

### 7.1 七层图

```
api      → services · schemas · models · db · core
workers  → services · schemas · models · db · core
services → schemas · models · db · core
schemas  → core
models   → db · core
db       → core
core     → core（core → services / db 为已知遗留 allowlist，批 A3-3 清零）
```

⇒ ⇒ ⇒ 「被守卫的五层」已作废（`docs/architecture/module-dependencies.md` 同步重生成）。

### 7.2 两条**写下来**的口径（不再每次重新裁）

**① 「带行为的类」留 services · 「纯数据」下沉 core/schemas**

判据：**有没有状态 / 有没有 I/O / 有没有分支决策**。

- 有 ⇒ 留 services（`PropertyAutoCompleter` 会查库、会估算 ⇒ 是服务）
- 没有 ⇒ 下沉：**常量 / 枚举 → `core`** · **请求/响应/载荷模型 → `schemas`**

⚠️ **为什么枚举下沉 `core` 而不是留 `models`**：枚举**不是 ORM** ⇒ 住在 `models` 层
⇒ ⇒ ⇒ 纯数据的 `schemas` 层要引它 ⇒ ⇒ ⇒ `schemas → models` ⇒ ⇒ ⇒ 分层不对称。
⇒ ⇒ ⇒ 枚举下沉 `core`（叶子 · 零依赖）⇒ ⇒ ⇒ `schemas → models` **归零并被禁**。

⚠️ **为什么 `schemas` 不能引 `services`**：契约层是**纯数据** ⇒ 引服务层
⇒ ⇒ ⇒ 那些服务函数就可能被顺手塞进 schema ⇒ ⇒ ⇒ 契约与行为耦合 ⇒ ⇒ ⇒ 层次图塌了。

**② `workers` 是**顶层**（与 `api` 平级）**

worker 是**入口**（ARQ 定时/异步任务）⇒ 引 `services`/`models`/`db`/`core` 合规
⇒ ⇒ ⇒ 但 **`api` 与 `services` 一律不得引 `workers`** ⇒ ⇒ ⇒ 方向反了
（被调用方引调用方 ⇒ 循环依赖 + 测试要起 worker）。

⚠️ 曾经有 **3 处反着引**（`# noqa: F401` 的「import 一下好提前发现函数不存在」）
⇒ ⇒ ⇒ 批 A3-2 把**任务名**下沉到 `app/core/task_names.py`（零依赖叶子）
⇒ ⇒ ⇒ 反向依赖归零 ⇒ ⇒ ⇒ 「入队前就炸」的 fail-fast 语义**改由测试期守卫接管**
（`tests/workers/test_worker_registers_all_enqueued_tasks.py`）。

⚠️ **ARQ 陷阱**（bug-166 / bug-163）：`enqueue_job` 必须传**函数名字符串**
（`self.functions` 的键是 `str`）⇒ 传函数对象 ⇒ **202 + 任务静默失败**。

### 7.3 实测结果（⇒ ⇒ ⇒ 决定了哪些规则能**真禁**）

| 边 | 批 A3-2 前 | 处置 | 批 A3-2 后 |
|---|---|---|---|
| `schemas → models` | 8 处（全部只 import `app.models.enums`）| 枚举下沉 `core` | **0** ⇒ **真禁** |
| `schemas → services` | 5 处（纯数据模型却住在 services）| 下沉 `schemas` | **0** ⇒ **真禁** |
| `api → workers` | 3 处 | 任务名下沉 `core/task_names.py` | **0** ⇒ **真禁** |
| `services → workers` | 3 处（同上）| 同上 | **0** ⇒ **真禁** |
| `workers → api` | 0 | — | **0** ⇒ **真禁** |
| `core → services` / `core → db` | 2 + 4 | **不动**（破循环手法）| 保留 ⇒ 批 A3-3 清零 |

⇒ ⇒ ⇒ **两条「不对称待裁决」由此裁掉**（不需要 allowlist 撑着）。

### 7.4 交付物缺陷：`app/core/` 缺 `__init__.py` ⇒ **整层从依赖图里消失**

`scripts/gen_module_dependencies.py::_layers()` 按「有 `__init__.py`」判定层
⇒ ⇒ ⇒ `app/core/` 当时**没有** marker ⇒ ⇒ ⇒ **core 整层从生成的模块依赖图里消失**
⇒ ⇒ ⇒ 而 SPEC §3.2.6 的交付物恰恰是「模块依赖图」⇒ ⇒ ⇒ **交付物漏了最底层**。
⇒ ⇒ ⇒ 批 A3-2 补 `app/core/__init__.py` ⇒ ⇒ ⇒ core 与其余六层一致。

⚠️ **教训**：生成器的「层判定口径」与守卫的「层清单」必须**同源**
⇒ ⇒ ⇒ 否则「图说一套、守卫做一套」，而这次是「图少一层」。

### 7.5 教训（延伸）

> ① 守卫扩层时，**先实测每条边**，再决定「禁」还是「allowlist」
>    ⇒ ⇒ ⇒ 能真禁的**当场禁**（不留 allowlist 撑着）⇒ ⇒ ⇒ 例外清单越短越好。
> ② 「带行为 vs 纯数据」「入口层 vs 被调层」这类**归属口径必须写进代码**，
>    否则每次搬文件都会重新吵一遍。
> ③ 搬文件时**不留 shim** ⇒ ⇒ ⇒ 漏改是**响亮的 ImportError**
>    ⇒ ⇒ ⇒ 再配一条「旧路径零引用」的**棘轮测试**（`test_enums_lives_in_core_…`）
>    ⇒ ⇒ ⇒ 免得「改到一半提交」。

---

## 八、延伸（批 A3-3 · 2026-12-12）：allowlist 是**分期** ⇒ ⇒ ⇒ 归零

### 8.1 事实：第三节的 allowlist 是**过渡态**，不是终态

第三节写「真双向依赖 ⇒ 只能 allowlist」⇒ ⇒ ⇒ **这个结论只在「不许改生产代码」的
当场成立** ⇒ ⇒ ⇒ 它其实在说「现在没时间重构」⇒ ⇒ ⇒ 而**时间到了**就得还。

批 A3-3 把 `core → services` / `core → db` **清零** ⇒ ⇒ ⇒ `_ALLOWED_CORE_CROSS_LAYER`
**整个删除** ⇒ ⇒ ⇒ 「`core` 是最底层」从「例外清单撑着」变成「**真禁**」。

⚠️ **清零手法不是「改 import」而是「改结构」** —— 两种：

| 手法 | 用在哪 | 例子 |
|---|---|---|
| **搬走**（I/O 承载的代码不配住 `core`）| RBAC 审计 / 限流 | `core/errors.py` → `app/api/v1/_rbac_audit.py` |
| **构造注入**（`core` 只留协议，实现由上层给）| AI 审计中间件 | `AIAuditMiddleware(app, *, enqueue_audit=…, derive_user_id=…)` |

### 8.2 构造注入的**必填**要求（否则等于没做）

注入参数**必须无默认值** ⇒ ⇒ ⇒ 忘了注入 ⇒ **启动即炸**（`TypeError`）
⇒ ⇒ ⇒ 而**不是**静默降级（静默降级 = 审计表静默为空，而所有断言照样全绿）。

回归钉在 `tests/api/v1/test_a3_3_layering_regression.py`：
`inspect.signature` 断言 `default is empty` + 真构造一次断言抛 `TypeError`。

### 8.3 注入源的 **patch 目标**变了（测试层的一个坑）

改造前：中间件**自己** `from app.services.ai.arq_queue import enqueue_ai_audit_log`
⇒ ⇒ ⇒ 测试 patch 的是**中间件模块里的那个名字**。

改造后：注入由 `app/main.py` 在 `create_app()` 时完成
⇒ ⇒ ⇒ 测试 patch 的是**源模块**（`app.services.ai.arq_queue.enqueue_ai_audit_log`）
⇒ ⇒ ⇒ 且**必须 patch 早于 `create_app()`** ⇒ ⇒ ⇒
**fixture 必须显式依赖**那个 patch fixture（`ai_client(db_engine, recorded_audits)`）
⇒ ⇒ ⇒ **不能靠 autouse 的隐式顺序**。

### 8.4 教训（延伸）

> ④ **allowlist 是欠债** ⇒ ⇒ ⇒ 写下它时就要写「何时还」⇒ ⇒ ⇒
>    否则它会**静默变成常态**（「例外清单 = 分层不受管的形状」）。
> ⑤ 破「`core` → 上层」的正解是**依赖倒置**，不是**改 import 形状**：
>    要么**搬走**（I/O 承载的代码不配住叶子层）⇒ ⇒ ⇒
>    要么**构造注入**（叶子层只留协议）⇒ ⇒ ⇒ 且注入参数**必填**。
> ⑥ 注入改造会**改变测试的 patch 目标** ⇒ ⇒ ⇒
>    「补丁打在哪个名字上」是**注入点决定的**，不是被测模块决定的
>    ⇒ ⇒ ⇒ 改注入点 ⇒ ⇒ ⇒ 必须同步改 fixture 依赖关系（否则顺序错 ⇒ 静默不拦 ⇒ 污染真队列）。
