---
module: pcs-backend 的基准大气压快照（`app/services/atmosphere.py` · `streams.atmosphere_pa`）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: high
symptoms:
  - "基准大气压存在**项目 BEDD** 里 ⇒ ⇒ ⇒ 事后改它 ⇒ ⇒ ⇒ **历史存量表压的含义静默漂移**（同一个数在改之前/之后代表不同的绝对压力）"
  - "改完之后**没有任何报错**：换算结果仍然「合法」⇒ ⇒ ⇒ 没有任何规则报得出错"
  - "**预览时看到的绝对压力** ≠ **提交后落库的那个数**（中间 BEDD 气压被改）"
root_cause: mutable_project_parameter_read_at_read_time_instead_of_pinned_at_write_time
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - project
tags:
  - unit-contract
  - bedd
  - snapshot
  - data-lineage
---

# 项目参数**可改** ⇒ ⇒ ⇒ 依赖它的历史数据必须**在写入时钉死**

> **一句话**：任何**用户可改**的项目级参数 ⇒ ⇒ ⇒ 一旦它参与了某个值的
> **换算/解释** ⇒ ⇒ ⇒ 那个值必须**自带**当次用的参数（快照）⇒ ⇒ ⇒
> 否则「改参数」= **静默改写历史**。

## 背景

批 L 把「基准大气压」接到**项目 BEDD 的气象气压**（`app/services/atmosphere.py`）：

```python
def atmosphere_pa_from_bedd(bedd_json) -> float:
    """BEDD 文档 ⇒ 基准大气压（Pa）。"""
```

⚠️ 这个函数**每次读都现算** ⇒ ⇒ ⇒ 于是：

1. 项目负责人**事后**把 BEDD 气压从 101.325 kPa 改成 90 kPa；
2. `streams.press` 里那些**存量表压**（MPaG）**一个字节都没变**；
3. 但它们现在表示的**绝对压力**变了 ⇒ ⇒ ⇒ **漂移**。

⚠️ **为什么没人发现**：表压 → 绝对压力的换算结果**仍然合法**
（SIM-V03 之类只看范围）⇒ ⇒ ⇒ 没有任何规则报得出错。

## 处置（候选 ①「写入时钉死」）

给两行类型各加一列**快照列**（迁移 `p10_014`）：

```python
atmosphere_pa: Mapped[float | None] = mapped_column(
    Float, comment="该行 press(MPaG) 的基准大气压 Pa（写入时钉死）"
)
```

- **可空** ⇒ ⇒ ⇒ `NULL` = 该行**未钉死**（存量行 / 绕过服务的裸写）
  ⇒ ⇒ ⇒ 读时回落「项目当前基准」⇒ ⇒ ⇒ **零行为变化**；
- **写入路径钉死**：`create` / `update`（**`press` 变了才重钉**）/ 状态点 / 出口流；
- **读路径用行自己的**：`row_atmosphere_pa(row, fallback)` 是**唯一读法**；
- **基准沿链继承**：状态点继承父物流 · 出口物流继承源物流 · 管道链用**源物流**的
  ⇒ ⇒ ⇒ 同一条链上不出现两个基准（否则冲突检测拿绝对压力比较会失真）。

## 为什么不是别的两条

| 候选 | 为什么否 |
|---|---|
| ② **禁止改 BEDD 气压** | **限制用户**（错值永远改不掉）· 闭不掉「预览↔提交」竞态 |
| ③ **改气压时全量重算存量** | **静默改写历史数值**（比漂移更危险）⇒ ⇒ ⇒ 且代价最大 |

## 三个容易踩的坑

1. ⚠️ **快照列不暴露到 API 也行** —— 本批刻意**不改契约**（不滚 baseline · 前端零改动）
   ⇒ ⇒ ⇒ 代价是「用户看不到每行基准」⇒ ⇒ ⇒ 只能从 DB / 审计日志看
   ⇒ ⇒ ⇒ 这是**待办**，不是**免费**。
2. ⚠️ **回填不在迁移里** —— 迁移**不能** import app 代码（app 以后改了 ⇒ 老库重跑行为变）
   ⇒ ⇒ ⇒ 回填做成**独立幂等脚本**（用 app 的唯一真源）⇒ ⇒ ⇒ **每个环境上线前跑一次**
   （`docs/deploy-prerequisites.md` ⑤）。
3. ⚠️ **回填冻结的是「当前」基准** —— 当初换算用的基准**没落库** ⇒ ⇒ ⇒ 无法复原
   ⇒ ⇒ ⇒ 存量行的绝对含义可能与当初**差 ≤ 11.25 kPa** ⇒ ⇒ ⇒ 这是**已知口径差**
   ⇒ ⇒ ⇒ 必须**登记**，不许假装「完全一致」。

## 关联

- 代码：`app/services/atmosphere.py`（`row_atmosphere_pa` / `backfill_atmosphere_pa`）·
  `app/models/project.py` · `alembic/versions/p10_014_streams_atmosphere_pa.py` ·
  `scripts/backfill_atmosphere_pa.py`；
- 测试：`tests/services/test_atmosphere_snapshot.py`（15 条）·
  `tests/alembic/test_p10_014_streams_atmosphere_pa.py`（10 条）·
  `tests/services/cool_tower/test_merkel.py`（+3 条）；
- 相关解法：`physical-constant-must-come-from-project-data.md`（常量该从项目数据来）
  · `pressure-unit-contract-must-have-one-conversion-source.md`（换算只留一处）；
