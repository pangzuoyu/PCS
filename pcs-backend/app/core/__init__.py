# core package marker
#
# ⚠️ 批 A3-2 补的 —— 本目录原先**没有** `__init__.py`（隐式命名空间包）
# ⇒ ⇒ ⇒ `scripts/gen_module_dependencies.py::_layers()` 按「有 `__init__.py`」
# ⇒ ⇒ ⇒ 认定「层」⇒ ⇒ ⇒ **core 层从模块依赖图里整层消失**
# ⇒ ⇒ ⇒ 而 SPEC §3.2.6 的交付物恰恰是「模块依赖图」⇒ ⇒ ⇒ 交付物**漏了最底层**。
# ⇒ ⇒ ⇒ 补上 marker ⇒ ⇒ ⇒ core 与 api/db/models/schemas/services/workers 一致。
"""core 层 —— 全仓**最底层**：配置 · 错误 · 安全 · 日志 · 指标 · 常量 · 枚举。

⚠️ **core 只许依赖自己**（`tests/architecture/test_imports.py` 的七层图）
⇒ ⇒ ⇒ 已知遗留例外只有 `services` · `db` 两条（`core/errors.py` 复用
`PcsError` + 建会话回滚 ⇒ 真双向依赖）⇒ ⇒ ⇒ **批 A3-3** 清零。

⚠️ 因此本层下的模块**不得 import 任何 `app.*`**（常量 / 枚举 / 纯工具）。
"""
