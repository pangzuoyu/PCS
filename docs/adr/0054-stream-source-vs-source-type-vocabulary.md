# ADR-0054：`streams.source` 与 `streams.source_type` **两列正交** + **重叠概念单一拼写**

- Status: **accepted**（2026-12-12 · 清理计划 §1.1 · `/plan-eng-review` 裁决 **D3** ·
  闭 `TODOS.md` TODO-105 / TODO-106 / TODO-107）
- Date: 2026-12-12
- Deciders: PCS 架构组（单人开发，用户裁决 + 工程评审 D1~D13）
- Consulted: `pcs-backend/app/core/enums.py`（`StreamSource` / `StreamSourceType`）·
  `pcs-backend/app/models/project.py`（`ck_streams_source_valid` / `ck_streams_source_type`）·
  `pcs-backend/alembic/versions/p10_017_stream_source_vocab_rename.py` ·
  `pcs-backend/tests/alembic/test_p10_017_stream_source_vocab_rename.py` ·
  `pcs-backend/tests/alembic/test_p8_011_streams_vocab.py`
- Informed: 所有写 `streams` / `stream_state_points` 的 service · 前端物流列表 ·
  导入服务（Excel / PRO-II）· 设备计算出口流
- Supersedes: —
- Superseded by: —
- Related: ADR-0003（STALE + 哈希判定）· ADR-0019（Streams 手动创建）·
  ADR-0022（独立物流链）· `TODOS.md` TODO-105 / 106 / 107（本文的来由）

---

## 背景

`streams` 上有**两列都叫「来源」**的字段，值域不重叠但**概念重叠**：

| 列 | 含义 | 值域 | CHECK |
|---|---|---|---|
| `source` | 这条物流**怎么进系统的**（录入通道） | 4 值：`MANUAL` / `SIM_IMPORT` / `EXCEL` / `LAB` | `ck_streams_source_valid` |
| `source_type` | 这条物流的**数据怎么算出来的**（产出方式） | 13 值：3 个人工/导入 + 10 个 `*_CALCULATED` | `ck_streams_source_type` |

台账 `TODO-105` 问的是「长期是否合并」。实测结论：**语义正交** ——
「从 Excel 导入」回答的是**入口**，「这条是泵算出来的」回答的是**产出**，
两者可以同时成立（Excel 导入的物流也可以是某个设备算出来的）。
⇒ **合并 = 破坏既有契约**（两个维度塞进一列 ⇒ 值域爆炸）⇒ **不合并**。

但两列有 **3 处重叠概念**，其中 **2 处拼写不同**：

| 概念 | `source` | `source_type`（改前） |
|---|---|---|
| 模拟导入 | `SIM_IMPORT` | `SIM_IMPORT` |
| 手工录入 | `MANUAL` | **`MANUAL_ENTRY`** |
| 化验报告 | `LAB` | **`LAB_REPORT`** |

⇒ 「**同一概念两份拼写**」⇒ **漂移的温床**（bug-187~191 / bug-2040 同族：
同一件事两份定义，漂移只是时间问题）。

---

## 决策

### 决策 1 · 两列**正交**，**永久不合并**

`source` 答「入口」，`source_type` 答「产出」⇒ 两个维度**独立取值**。

⇒ ⇒ ⇒ **被否决的替代方案**：
- ① 把 `source_type` 的 3 个人工值收窄进 `source`（台账 105 选项①）
  ⇒ **破坏既有契约**（13 值词表 + 已有存量数据 + 前端已按 13 值渲染）⇒ 不划算；
- ② 加第 5 个 `source` 值 `CALCULATED`（台账 107）
  ⇒ **撒谎**（出口流的入口通道不是「计算出来的」）
  ⇒ ⇒ ⇒ 出口流**继承其上游物流的 `source`**（口径见决策 3）。

### 决策 2 · 重叠概念**单一拼写**：`MANUAL_ENTRY → MANUAL` · `LAB_REPORT → LAB`

改的是 **`StreamSourceType`（产出方式）的 3 个人工值**（`app/core/enums.py`），
**不是** `StreamSource`（录入通道）—— 后者本来就是 `MANUAL` / `LAB`。

⚠️ **作用域只有词表定义处**（3 处：`StreamSourceType` 枚举 ·
`streams.source_type` 列 · `stream_state_points.source_type` 列）⇒
**禁全局 grep 替换** ——
`checklist.source_type` 的 `LAB_REPORT` 是**另一套词表的合法值**（一个字都不许动）。

⚠️ **直接改名，不兼容**（工程评审 **D13-C** 同族口径）⇒ 数据由迁移 `p10_017` 回填 ⇒
**后端与前端必须同批上线**（前端若还用旧键 ⇒ 契约层直接报错 ⇒ 不会静默写坏数据）。

### 决策 3 · `source` 与 `source_type` 的**配对口径**

```
写入点                      source                source_type
─────────────────────────────────────────────────────────────────
Excel 导入                  EXCEL                 SIM_IMPORT
PRO/II 导入                 SIM_IMPORT            SIM_IMPORT
化验报告录入                LAB                   LAB
手工录入                    MANUAL                MANUAL
设备计算出口流              ↑ 继承上游物流的 source  *_CALCULATED
```

⚠️ **EXCEL 行两列不同是**有意的**（`source=EXCEL` ∧ `source_type=SIM_IMPORT`）⇒
判别 Excel / PRO-II **按 `source` 分**，不按 `source_type` 分（闭 **TODO-106**：
**不扩** `source_type` 词表）。

⚠️ **出口流继承上游**（闭 **TODO-107**：**不加**第 5 值 `CALCULATED`）⇒
`source` 始终是「真实入口通道」，从不撒谎。

### 决策 4 · 迁移的**步骤顺序不可换**：`DROP → UPDATE → ADD`

PG 的 CHECK 是**即时校验**的 ⇒ 两侧都被夹死：

- 先 `UPDATE` 后换约束 ⇒ 旧值域（只有 `MANUAL_ENTRY`/`LAB_REPORT`）**当场拒写**
  新值 ⇒ `IntegrityError: violates check constraint`；
- 先建新约束后 `UPDATE` ⇒ PG 建约束时**校验存量行** ⇒ 存量旧值违反新约束 ⇒ 失败。

⇒ 唯一可行顺序：**DROP CONSTRAINT → UPDATE ×2 → ADD CONSTRAINT**（单事务 ⇒ 原子）。

⚠️ **2026-12-12 实测**：清理计划原文写的是「先 UPDATE、后换 CHECK」⇒
在开发库 `pcs` 上 `alembic upgrade head` **当场炸**
（`psycopg.errors.CheckViolation`）⇒ 计划已按本决策订正。

⚠️ **不动 `ck_streams_source_valid`**（4 值未变 ⇒ 重建它只是白拿一次全表锁 + 全表校验）。

---

## 后果

### 正面

- 「同一概念两份拼写」消失 ⇒ 三个重叠概念在两列里**同名** ⇒ 漂移面少一半；
- 「是否合并」这个**长期悬案**有了答案（**不合并**）⇒ 不再反复讨论；
- 词表治理有**机械守卫**（不是靠人记得）：
  - `tests/alembic/test_p8_011_streams_vocab.py::TestChecksAreBidirectional`
    ⇒ **双向**断言（`CHECK ⊆ 枚举`）⇒ 旧拼写残留**当场红**；
  - `tests/alembic/test_p10_017_stream_source_vocab_rename.py`
    ⇒ 枚举 / ORM / 迁移三方一致 + **步骤顺序**钉死 + **真 PG 回填**（PG 车道）。

### 负面 / 代价

- **不兼容期**：旧拼写**不再被接受** ⇒ 存量数据必须由 `p10_017` 回填 ⇒
  **后端与前端必须同批上线**（否则前端写旧键 ⇒ 422 / 契约不匹配）；
- 迁移期间**要拿一次全表锁**（`DROP` + `ADD` CHECK 校验存量行）⇒
  大表上是一次窗口期 ⇒ ⇒ ⇒ **上线前置**：选低峰期。

---

## 关联

- `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` §1.1（本决策的落地计划）
- `pcs-backend/alembic/versions/p10_017_stream_source_vocab_rename.py`
- `pcs-backend/tests/alembic/test_p10_017_stream_source_vocab_rename.py`
- `pcs-backend/tests/alembic/test_p8_011_streams_vocab.py`
