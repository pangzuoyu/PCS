---
module: pcs-backend 的 `app/services/flash/saturation_helper.py` · `app/services/cool_tower/merkel.py`
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "台账写「merkel / flash helpers **零生产调用方** ⇒ 开始清理他们」⇒ ⇒ ⇒ 照做就**删掉了冻结契约**"
  - "零调用方的 helper 有两种**完全不同**的成因：**死代码**（该删）· **冻结接口的 stub**（该留）⇒ ⇒ ⇒ 靠「有没有调用方」分不出来"
  - "⚠️ 若把 stub 接进生产 ⇒ ⇒ ⇒ 反而**造出第二条重复路径**（生产路径本来就有：psychro 自己的 `saturation_water_content_service`）"
root_cause: dead_code_assumed_from_caller_count_without_reading_the_module_contract
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - frontend
tags:
  - dead-code
  - frozen-interface
  - stub
  - zero-caller
---

# 「零生产调用方」⇒ ⇒ ⇒ **先判死代码还是冻结 stub**，再决定删还是接

> **一句话**：调用方数量**不能**区分「死代码」与「**冻结契约的 stub**」⇒ ⇒ ⇒
> 动手前先读**模块 docstring 里的契约声明**（V1.2 D2 冻结 · 留给 P6-18 等后续批次）
> ⇒ ⇒ ⇒ 再问「**生产路径是不是已经有了**」。

## 背景

批 M 把 Merkel 计算的基准大气压参数化（`MerkelInput.p_atm_pa`）⇒ ⇒ ⇒
参数化**就是为将来接线** ⇒ ⇒ ⇒ 批 M 留下 TODO-267：「merkel / flash helpers
零生产调用方 ⇒ 开始清理他们」。

⚠️ **两条 TODO 说的不是同一件事**：

| helper | 生产路径 | 真相 |
|---|---|---|
| `calc_merkel_kav_l` | **没有** ⇒ ⇒ ⇒ 真的是「为将来接线而参数化」 | ✅ **该接** |
| `flash/saturation_helper.py` 的三个 helper | **有**（psychro 的 `saturation_water_content_service`）⇒ ⇒ ⇒ 且模块 docstring 明写「**供 psychro 单元测试引用**」+「**接口冻结**（V1.2 锁定）」 | ❌ **不该接** |

## 处置

① **merkel 真接线**：新增 `POST /api/v1/cool-tower/merkel`
⇒ 基准大气压取**项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ 响应回显
`atmosphere_pa` ⇒ ⇒ ⇒ `calc_merkel_kav_l` **有了生产调用方**。

② **flash helper 平反**：**不接**（接了 = 造第二条重复路径）⇒ ⇒ ⇒ 改为在
docstring 里**明确标注**「stub · P6-18 之前 · 无生产调用方是**设计意图**」
⇒ ⇒ ⇒ 将来 P6-18 落地完整 flash 算法时**那时才接**（并把那段删掉）。

③ **台账里的「Excel 饱和水含量」是误写** —— 全仓**没有**饱和水含量的 Excel 导出
（只有 heat 的 HTRI Excel 解析）⇒ ⇒ ⇒ 不追 ⇒ ⇒ ⇒ 顺带登记 TODO-268
（psychro 饱和水含量端点/页面**不接项目 BEDD 基准**）。

## 三个容易踩的坑

1. ⚠️ **「零调用方」≠「该删」** —— 台账里这一句话**没有**区分死代码与冻结 stub
   ⇒ ⇒ ⇒ 本仓的判据是**模块 docstring 明写没写「冻结 / 留给 P6-18」**。
2. ⚠️ **「接上就对了」也可能错** —— 给 stub 接生产调用方**不总是进步**：
   若生产路径**已经存在**（psychro service）⇒ ⇒ ⇒ 接 stub = **两条路径**
   ⇒ ⇒ ⇒ 将来两边的实现会漂移 ⇒ ⇒ ⇒ 更糟。
3. ⚠️ **可审计的数据必须接口层可见** —— 批 M 的快照列 `atmosphere_pa`
   **只落在数据层** ⇒ ⇒ ⇒ 用户看不到 ⇒ ⇒ ⇒ 「每行自解释」在**接口层不成立**
   ⇒ ⇒ ⇒ 补契约（+2 个**可选 · 可空**标量 ⇒ 存量 `NULL` 行**不会 500**）
   ⇒ ⇒ ⇒ 前端加一列（「—」= **未钉死**，**不是**「标准大气压」）。

## 关联

- 代码：`app/services/flash/saturation_helper.py`（docstring 标注）·
  `app/api/v1/cool_tower.py`（新端点）· `app/schemas/cool_tower.py` ·
  `app/schemas/stream.py`（暴露 `atmosphere_pa`）；
- 测试：`tests/api/v1/test_cool_tower_merkel_api.py`（5 条）·
  `tests/api/v1/test_stream_atmosphere_exposure.py`（5 条，含
  「字段**不得必填**」的契约棘轮）；
- 相关解法：`mutable-project-parameter-must-be-pinned-at-write-time.md`
  （快照列 ⇒ 必须暴露才可审计）·
  `physical-constant-must-come-from-project-data.md`；
