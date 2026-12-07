---
module: pcs-backend 的导入闸门（commit 拒 BLOCK）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: high
symptoms:
  - "**合法的** Excel 文件导入 ⇒ ⇒ ⇒ 422 `SIM_IMPORT_BLOCKED` ⇒ ⇒ ⇒ 用户看到「相态 'L' 非法」——而 `L` 是模板自己规定的写法"
  - "闸门本身是对的（报告里真有 BLOCK ⇒ 拒）⇒ ⇒ ⇒ 但**没人验过「合法输入不被拒」**⇒ ⇒ ⇒ 闸门上线当天就把正常导入全堵死"
  - "同一个字段，**两条导入路径**（PRO/II · Excel）**归一时机不同** ⇒ ⇒ ⇒ 一个在解析层归一 · 一个不归一 ⇒ ⇒ ⇒ 只有走错那条的会被判非法"
root_cause: import_gate_added_without_a_legal_input_regression
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - import
tags:
  - import
  - gate
  - conflict-rules
  - normalization
---

# 导入闸门：**先证明合法输入不被拒**，再上线

> **一句话**：给导入加「遇 BLOCK 就拒」的闸门时，
> 必须同时钉一条**合法输入不被拒**的回归 —— 否则闸门上线当天就把正常导入全堵死。

## 背景

批 K · K-3 给 Excel 导入路径加闸门（用户裁决 K-D2 = 把 D-5 的
「commit 遇 BLOCK ⇒ 拒」从 PRO/II **外推**到 Excel）。

闸门本身照抄了 PRO/II 的形状（读 preview 时存进 `sim_imports.conflict_report_json`
的那份报告 ⇒ 有 BLOCK ⇒ 422 `SIM_IMPORT_BLOCKED`）⇒ ⇒ ⇒ **逻辑对**。

⇒ ⇒ ⇒ 但**上线后第一条合法文件就被拒了**：

```
422 {"code": "SIM_IMPORT_BLOCKED", "message": "…首个：SIM-V04 · 相态 'L' 非法…"}
```

`L` 是 **Excel 模板自己规定的** `Phase` 列写法 ⇒ ⇒ ⇒ **合法输入被判非法**。

## 根因：**归一时机**在两条路径上不一致

| 路径 | 归一在哪 | 谁看见 |
|---|---|---|
| **PRO/II** | 解析层（`proii_parser`：`V`→`VAPOR`）+ 入口层（`_phase_norm`）| resolver 看到**词** ⇒ 合法 |
| **Excel** | **无**（`excel_parser` 只做大写）| resolver 看到**原始字母** ⇒ SIM-V04 BLOCK |

⇒ ⇒ ⇒ `ConflictResolver._check_sim_v04_phase` 判的是 `StreamPhase` **词表**
⇒ ⇒ ⇒ 而 Excel 把**字母**直接喂了进去。

⚠️ **更深一层**：`_excel_preview_entry`（落库那侧）**已经归一了**
⇒ ⇒ ⇒ 所以「预览条目显示 `LIQUID`」而「冲突报告说 `L` 非法」
⇒ ⇒ ⇒ **同一个字段，两个口径** ⇒ ⇒ ⇒ 光看预览条目**看不出**这个矛盾。

## 处置

### ① 归一放在**解析层**（与 PRO/II 同一层）

`app/services/excel_parser.py`：

```python
_EXCEL_PHASE_LETTERS: dict[str, str] = {
    "L": StreamPhase.LIQUID.value,
    "V": StreamPhase.VAPOR.value,
    "S": StreamPhase.SOLID.value,
}
```

⚠️ 词面**取自枚举**（不许手写字面量）⇒ ⇒ ⇒ 枚举改名 ⇒ 棘轮立刻红。

### ② **认不出 ⇒ 报错，不静默丢**

`M`/`MIXED` **故意不映射** —— Excel **没有两相组成列** ⇒ 混相物流无法用 Excel 表达
⇒ ⇒ ⇒ 交 resolver 判（SIM-V04 / SIM-V01）⇒ ⇒ ⇒ 用户拿到明确报错，
而不是「相态被悄悄置空」（用户会以为导进去了）。

### ③ 棘轮：**合法输入不被拒**

`tests/services/test_excel_phase_normalization.py`：

- `test_legal_excel_letter_has_no_block` —— `Phase = L` ⇒ **零 BLOCK**；
- `test_legal_excel_word_has_no_block` —— `Phase = LIQUID` ⇒ **零 BLOCK**；
- `test_sample_fixture_workbook_has_no_block` —— **仓库里的样例文件** ⇒ 零 BLOCK；
- `test_out_of_vocabulary_phase_is_reported_as_block` / `…_not_silently_dropped`
  —— 反例：词表外 / 混相 ⇒ **必须报错**；
- `test_phase_letter_map_only_uses_enum_words` —— 元棘轮（映射表不许脱枚举）。

### ④ 变异自证（**打在机制上**）

把 `_EXCEL_PHASE_LETTERS.get(phase, phase)` 改成 `phase`
⇒ ⇒ ⇒ **6 例红**（含 API 端的 `test_commit_excel_201`）⇒ ⇒ ⇒ 机制被证明。

## ⚠️ 连带结论

1. ⚠️ **加闸门 ≠ 只测「该拒的拒了」** ⇒ ⇒ ⇒ 必须**同时**测
   「**合法的能过**」⇒ ⇒ ⇒ 否则闸门是个**静默的全面封杀**；
2. ⚠️ **同一字段两条入口 ⇒ 归一时机必须对齐** ⇒ ⇒ ⇒ 判据 =
   **resolver 看到的值 == 落库看到的值**（否则「预览说合法、报告说非法」）；
3. ⚠️ **闸门的消息必须送到用户**：本批同时发现 `_to_http` 用 `str(err)` 取消息
   ⇒ 而 core 风格 `PcsError(code=..., message=...)` 的 `args` **是空的**
   ⇒ ⇒ ⇒ `str(err) == ""` ⇒ ⇒ ⇒ 用户只拿到 `{"code": "…", "message": ""}`
   ⇒ ⇒ ⇒ **闸门拦住了，但没告诉用户为什么** ⇒ ⇒ ⇒ 已加 API 级棘轮
   （`message` 非空 + 含冲突码）；
4. ⚠️ ⚠️ **该缺陷只修了 `app/api/v1/streams.py` 那一份 `_to_http`**
   ⇒ ⇒ ⇒ **另 6 个路由各有一份副本**（`message=str(err)`）⇒ ⇒ ⇒ 同样丢消息
   ⇒ ⇒ ⇒ 登记为 **TODO-262**（⇒ ⇒ ⇒ **收敛成一份**才是正解）。

## 关联

- 代码：`pcs-backend/app/services/excel_parser.py` ·
  `pcs-backend/app/services/import_service.py`（`_excel_preview_entry` · K-3 闸门）·
  `pcs-backend/app/api/v1/streams.py`（`_to_http`）；
- 测试：`pcs-backend/tests/services/test_excel_phase_normalization.py` ·
  `pcs-backend/tests/services/test_excel_commit_blocked.py` ·
  `pcs-backend/tests/api/v1/test_imports_api.py`；
- 计划：`docs/superpowers/plans/2026-12-08-batch-k-residuals.md`（K-3）；
- 相关解法：`docs/solutions/workflow-patterns/commit-gate-must-read-preview-stored-report.md`
  （同一个批次的另一条：**契约要落在可执行的地方**）·
  `docs/solutions/workflow-patterns/pressure-unit-contract-must-have-one-conversion-source.md`
  （**单一真源**）。
