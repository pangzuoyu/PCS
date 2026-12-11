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
