---
module: pcs-backend 仓内生成物（docs/architecture/module-dependencies.md · scripts/gen_module_dependencies.py）
date: 2026-12-02
problem_type: workflow_pattern
component: backend
severity: low
symptoms:
  - "新增一个后端模块（`app/api/v1/_errors.py`）⇒ ⇒ ⇒ **批末闸红**：`[FAIL] 模块依赖图**过期了**`"
  - "闸门红在**文档闸**上 ⇒ ⇒ ⇒ 看起来像「文档写错了」⇒ ⇒ ⇒ 其实是**代码多了个文件**"
  - "失败的测试是 `tests/scripts/test_check_docs_complete.py::test_gate_exits_zero` ⇒ ⇒ ⇒ **一个跟业务毫无关系的测试**"
root_cause: generated_artifacts_must_be_regenerated_when_inputs_change
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - docs
  - tooling
tags:
  - generated-artifacts
  - docs-gate
  - batch-gate
  - false-alarm
---

# 新增模块 ⇒ ⇒ ⇒ **可再生成的图**必须重生成（否则批末闸红在一个**不相干**的测试上）

## 1. 现象

本批新增了一个后端模块 `app/api/v1/_errors.py`（工作流家族的 4xx 响应声明）⇒ ⇒ ⇒
提交前**所有**闸门都绿 ⇒ ⇒ ⇒ 但批末跑默认车道时：

```
1 failed, 6374 passed
FAILED tests/scripts/test_check_docs_complete.py::test_gate_exits_zero
E   AssertionError: 文档闸 exit 1
E     [FAIL] 模块依赖图**过期了**（docs/architecture/module-dependencies.md）
E           ⇒ ⇒ ⇒ 跑 `uv run python scripts/gen_module_dependencies.py` 重生成
```

⇒ ⇒ ⇒ 失败在**文档闸**里 ⇒ ⇒ ⇒ 而文档闸是**从代码生成**的图 ⇒ ⇒ ⇒
**代码变了 ⇒ 图没变 ⇒ 图过期**。

## 2. 根因：**可再生成的产物**与它的**输入**之间没有自动联动

`docs/architecture/module-dependencies.md` 是 `scripts/gen_module_dependencies.py`
的**输出** ⇒ ⇒ ⇒ 文档闸阶段④会比对「图 ↔ 代码」
⇒ ⇒ ⇒ ⇒ **输入变了 ⇒ 输出必须重生成**。

⚠️ **为什么它爱在「不相干」的测试上炸**：`test_gate_exits_zero` 是
「真跑一次闸门 ⇒ 退出码 0」的守卫 ⇒ ⇒ ⇒ 它跑的是**整个文档闸**
⇒ ⇒ ⇒ 任何一个阶段红 ⇒ ⇒ ⇒ 它就红 ⇒ ⇒ ⇒ ⇒ 报错信息指向「文档闸」，
**不是**指向「你新增的那个文件」⇒ ⇒ ⇒ ⇒ 排查要多绕一圈。

## 3. 修法 / 做法

① **新增/删除/移动后端模块后** ⇒ ⇒ ⇒ 立刻重生成：

```bash
cd pcs-backend && uv run python scripts/gen_module_dependencies.py
```

② **批末闸红在文档闸** ⇒ ⇒ ⇒ **先看是哪个阶段**（`check_docs_complete.sh` 会打印
`=== ①…⑥`）⇒ ⇒ ⇒ 阶段④「模块依赖图与代码一致」⇒ ⇒ ⇒ 就是这件事。

③ ⇒ ⇒ ⇒ **提交前**就把图重生成好 ⇒ ⇒ ⇒ 批末闸不会在「不相干的测试」上炸。

## 4. 清单：仓里还有哪些「可再生成的产物」

| 产物 | 生成命令 | 谁会红 |
|---|---|---|
| `docs/architecture/module-dependencies.md` | `uv run python scripts/gen_module_dependencies.py` | 文档闸 ④ |
| `pcs-backend/docs/openapi.json` + `pcs-frontend/openapi.snapshot.json` + `src/types/api.d.ts` | `bash pcs-backend/scripts/gate_08_openapi_contract.sh`（pre-commit **自动**跑）| G-08 闸 |
| `pcs-backend/docs/openapi-baseline.json` | 批末**手动**滚（`--check-baseline`）| G-08 阶段⑤ |

⇒ ⇒ ⇒ 前两行**有自动化**（pre-commit 会拦住）⇒ ⇒ ⇒
**第三行只在批末才查** ⇒ ⇒ ⇒ ⇒ 而 `openapi-baseline.json` 与
`docs/architecture/module-dependencies.md` **都要在批末手动重生成**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **新增模块 / 改契约 ⇒ 批末要记得滚这两个**。
