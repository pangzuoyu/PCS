---
module: pcs-backend 的相态词表（`app/services/phase_vocab.py` · `excel_parser` · `import_service`）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: high
symptoms:
  - "**合法的** Excel 文件导入 ⇒ 422「相态 'L' 非法」⇒ ⇒ ⇒ 而 `L` 正是模板自己规定的写法（bug-2307）"
  - "预览里显示 `LIQUID`（**已归一**）⇒ ⇒ ⇒ 而导入报告说 `L` 非法 ⇒ ⇒ ⇒ **光看预览看不出矛盾** ⇒ ⇒ ⇒ 排查时完全不知道该信哪个"
  - "词表写在**两个地方**（解析层 `excel_parser._EXCEL_PHASE_LETTERS` + 落库层 `import_service._phase_norm`）⇒ ⇒ ⇒ **已经漂移过一次** ⇒ ⇒ ⇒ 改一处忘一处"
root_cause: enum_vocabulary_duplicated_across_layers
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - import
tags:
  - vocabulary
  - import
  - single-source
---

# 枚举词表**抄了两份** ⇒ ⇒ ⇒ 一层认了、另一层没认（**用户看到矛盾而非错误**）

> **一句话**：**词表**（合法的取值集合）必须只有**一份** ⇒ ⇒ ⇒
> 「哪一层负责不认」是策略，**「认哪些」是数据** ⇒ ⇒ ⇒ 数据不许分家。

## 背景

批 K 修 bug-2307（「**合法** Excel 文件被判相态非法」）时，把相态归一
**提到了解析层**（与 PRO/II 同一层）⇒ ⇒ ⇒ 词表本身也就有了**两份**：

| 层 | 位置 | 归一后的行为 |
|---|---|---|
| 解析层 | `excel_parser._EXCEL_PHASE_LETTERS` | 认不出 ⇒ **原样保留** |
| 落库层 | `import_service._phase_norm` | 认不出 ⇒ `None` + `raw_phase` + 警告 |

⇒ ⇒ ⇒ 两层的**策略不同是合理的**（解析层要保留证据，落库层不能写垃圾）
⇒ ⇒ ⇒ 但**词表内容相同** ⇒ ⇒ ⇒ 抄两份 ⇒ ⇒ ⇒ **必然漂移**。

## 处置

### ① 词表提成**单一真源**（`app/services/phase_vocab.py`）

```python
PHASE_VOCABULARY: dict[str, str] = {
    "L": StreamPhase.LIQUID.value, "LIQUID": ..., "液相": ...,
    "V": ..., "VAPOR": ..., "气相": ...,
    "S": ..., "SOLID": ..., "固相": ...,
}
OUT_OF_VOCABULARY_KNOWN: frozenset[str] = frozenset({"M", "MIXED"})

def normalize_phase(raw: str | None) -> str | None: ...
```

⇒ ⇒ ⇒ 两层都从这里取 ⇒ ⇒ ⇒ 改一次两边同时生效。

### ② 「故意不映射」要**显式记录**

`OUT_OF_VOCABULARY_KNOWN`（`M` / `MIXED`）—— Excel **没有两相组成列**
⇒ ⇒ ⇒ 混相**无法用 Excel 表达** ⇒ ⇒ ⇒ 显式报错（用户看得见），**不静默丢**。

⚠️ 这一条**必须写下来** ⇒ ⇒ ⇒ 否则后人「顺手把 M 补上」
⇒ ⇒ ⇒ 混相就会变成「相态认了、组成没有」的**半截数据**。

### ③ 棘轮（`tests/services/test_phase_vocab.py`，49 例）

- **值域**：词表的每个 value **必须**是 `StreamPhase` 的 `.value`（否则 SIM-V04 误判）；
- **中文**（裁决 L-D2）：`气相` / `液相` / `固相` 在**解析层 + 落库层**都归一
  ⇒ ⚠️ 必须在**解析层**就归一 ⇒ ⇒ ⇒ 否则 `raw_phase` 里会出现「其实合法」的值
  ⇒ ⇒ ⇒ 用户看到「没认出来」却根本没错；
- **静态棘轮**：`excel_parser` **不得**再持有自己的相态表（AST 扫描）
  ⇒ `import_service._phase_norm` **必须**委托 `phase_vocab.normalize_phase`（AST 扫描）。

⚠️ **变异自证**（每条都做过）：删中文 ⇒ 10 例红 · 解析层塞回自己的表 ⇒ 静态棘轮红
· 落库层不再委托 ⇒ 5 例红。

## ⚠️ 连带结论

1. ⚠️ **「用户看到矛盾」比「用户看到错误」更难查**：解析层认了、落库层没认
   ⇒ ⇒ ⇒ 前端显示**合法值**、后端说**非法** ⇒ ⇒ ⇒ 双方都没撒谎 ⇒ ⇒ ⇒
   ⇒ 排查时**第一反应是「对方搞错了」**；
2. ⚠️ **「两层策略不同」不该用「两份词表」实现** —— 策略可以分层，**数据不许分层**；
3. ⚠️ **词表**还必须在**文档**里列举一次（TODO-263 ⇒ 见
   `docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §4）
   ⇒ ⇒ ⇒ 代码里的真源 ≠ 用户能查到的清单。

## 关联

- 代码：`app/services/phase_vocab.py`（新）· `app/services/excel_parser.py` ·
  `app/services/import_service.py`；
- 测试：`tests/services/test_phase_vocab.py` · `tests/services/test_excel_phase_normalization.py`；
- 相关解法：`docs/solutions/workflow-patterns/pressure-unit-contract-must-have-one-conversion-source.md`
  （同一个批次的另一条：**契约要落在可执行的地方**）·
  `docs/solutions/security-issues/role-vocabulary-must-have-one-source.md`
  （角色白名单的同款病）。
