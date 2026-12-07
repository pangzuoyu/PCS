---
module: pcs-backend 的 `deliverable_versions`（ORM 列改名 · D-6）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "把 ORM 列 `description` 改名成 `version_description` ⇒ ⇒ ⇒ **101 个用例红**（跨 12 个文件）⇒ ⇒ ⇒ 全是 `TypeError: 'description' is an invalid keyword argument for DeliverableVersion`"
  - "错误**堆在别处**（`test_todos` / `test_workflow_progress` / `test_record_publication_gate` …）⇒ ⇒ ⇒ **看不出**是改名引起的 ⇒ ⇒ ⇒ 容易误判成「环境坏了」"
root_cause: rename_breaks_positional_and_keyword_constructor_call_sites
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - tests
tags:
  - orm
  - rename
  - contract
  - ast
  - regression
---

# 改 ORM 列名 ⇒ ⇒ ⇒ **全仓「构造点」一起断**（用 AST 找，别用 grep）

## 现象

批 J 的 **D-6** 裁决把 `deliverable_versions.description` 改名成 `version_description`
⇒ ⇒ ⇒ ORM 改完后，**所有** `DeliverableVersion(description=...)` 的构造点当场失效：

```
TypeError: 'description' is an invalid keyword argument for DeliverableVersion
```

⚠️ **失败面看起来跟改动完全无关** —— 红的**是** `test_todos`（待办）·
`test_workflow_progress_api`（工作流进度）· `test_record_publication_gate`（发布闸）
⇒ ⇒ ⇒ 读日志的人**不会想到**「改列名」是元凶 ⇒ ⇒ ⇒ **容易误判成环境/依赖坏了**。

## ⚠️ 为什么 `grep` 不够

`grep -n "description=" tests/` 会给出 **37 处**，其中只有 **15 处**是
`DeliverableVersion` 的构造点 ⇒ ⇒ ⇒ 其余是 `NumberingTemplate` / `ReportDefinition` /
`ReportTemplate` 等**别的模型**的同名字段 ⇒ ⇒ ⇒ **照 grep 结果批量替换 ⇒ ⇒ ⇒ 改坏别的模型**。

⇒ ⇒ ⇒ 判据必须落在**「哪个类的构造调用」**上 ⇒ ⇒ ⇒ **AST 能判，grep 不能**。

## 做法（AST · 一次过）

```python
import ast, pathlib, re
for p in sorted(pathlib.Path('tests').rglob('*.py')):
    tree = ast.parse(p.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, 'id', None)
            if name == 'DeliverableVersion':          # ← 判据在**类名**上
                for kw in node.keywords:
                    if kw.arg == 'description':
                        print(f"{p}:{kw.value.lineno}")  # ← 关键字**实参**的行号
```

⇒ ⇒ ⇒ 拿到「文件 + 行号」后，**只改那几行** ⇒ ⇒ ⇒ 其余同名字段**一个都不碰**。

⚠️ 行号取 **`kw.value.lineno`**（值所在行）而不是 `node.lineno`（调用起始行）
⇒ ⇒ ⇒ 否则多行构造会改错位置。

## 顺带一条：**改名后「旧名不被接受」也要钉**

改名只改一半 ⇒ ⇒ ⇒ 旧名**静默丢弃**（请求模型没开 `extra="forbid"`）
⇒ ⇒ ⇒ 用户以为写进去了 ⇒ ⇒ ⇒ 值**凭空消失**且**没有任何报错**
⇒ ⇒ ⇒ 所以要有一条用例钉「发旧名 ⇒ 落库的值**不是**旧名」
（`tests/api/v1/test_version_sequence_contract.py::test_old_field_name_is_not_accepted`）。

## ⚠️ 代价：改名**当天**才发现全仓断点

⇒ ⇒ ⇒ 改名这种**横切式**改动 ⇒ ⇒ ⇒ 建议**先跑 AST 扫描**再改 ORM
⇒ ⇒ ⇒ 把「断点清单」提前到动手之前 ⇒ ⇒ ⇒ 而不是等 101 个用例红。

## 自证

- 改完 ⇒ 受影响的 12 个文件 **179 例全绿**；
- 整仓默认车道 ⇒ **101 个失败全部消失**（失败原因**唯一** ⇒ ⇒ ⇒ 一处根因 ⇒ ⇒ ⇒
  排除「环境/依赖坏了」）。
