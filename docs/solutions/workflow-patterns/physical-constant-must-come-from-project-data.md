---
module: pcs-backend 的压力基准大气压（`app/services/atmosphere.py` · `pressure_unit.py`）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "「绝对压力 ⇄ 表压」的换算**一律减标准大气压 101325 Pa** ⇒ ⇒ ⇒ 项目 BEDD 里填的 `meteorology.pressure`（站点气压 / 海拔修正）**完全不参与**"
  - "现场大气压 ≠ 标准时 ⇒ ⇒ ⇒ 落库的表压值有**系统偏差**（高海拔 ⇒ 表压被高估）⇒ ⇒ ⇒ 而**没有任何规则报得出错**（换算后的值「合法」）"
  - "换算函数**没有基准参数** ⇒ ⇒ ⇒ 谁想用现场气压，都得**自己再抄一遍**减法"
root_cause: physical_constant_hardcoded_instead_of_read_from_project_data
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - project
tags:
  - unit-contract
  - bedd
  - project-data
---

# 物理常量**写死在代码里** ⇒ ⇒ ⇒ 项目里已有的那个值**永远不参与**

> **一句话**：**基准**（大气压 / 重力加速度 / 参考温度 …）若项目数据里已经有了
> ⇒ ⇒ ⇒ 就**不许**再写死一份 ⇒ ⇒ ⇒ 写死的那份 = 一份**永远对不上**的副本。

## 背景

批 K 把压力单位收敛成单一真源（`app/services/pressure_unit.py`）⇒ ⇒ ⇒
那个模块里有一行：

```python
STANDARD_ATMOSPHERE_PA: float = 101325.0
```

⇒ ⇒ ⇒ 三个换算函数**一律减它** ⇒ ⇒ ⇒ 而项目表里明明有
`bedd_json → meteorology.pressure`（canonical 单位 kPa）⇒ ⇒ ⇒ **不参与**。

⚠️ **为什么没人发现**：偏差是**常数偏移**，换算后的绝对压力**仍合法**
⇒ ⇒ ⇒ SIM-V03（≤100 MPa）**不会红** ⇒ ⇒ ⇒ 绿灯一路到底。

## 处置

### ① 一个模块回答「这个项目的基准是多少」

`app/services/atmosphere.py`（新）：

```python
def atmosphere_pa_from_bedd(bedd_json) -> float: ...        # 纯函数
async def resolve_atmosphere_pa(db, project_id) -> float: ...  # 一行查询
```

- **来源** = `bedd_json["meteorology"]["pressure"]`（**kPa**）；
- **缺省** = 标准大气压 ⇒ ⇒ ⇒ **老项目行为逐字不变**；
- ⚠️ **形状是嵌套的** ⇒ `{"meteorology": {"pressure": 90}}`
  ⇒ **不是** `{"meteorology.pressure": 90}`（那种形状取不到值 ⇒ 回落标准）。

### ② 换算函数**加参数**，但**缺省值不变**

```python
def pa_abs_to_mpag_gauge(pa_abs: float, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA) -> float: ...
def mpag_gauge_to_pa_abs(mpag_gauge: float, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA) -> float: ...
def kpa_gauge_to_pa_abs(kpa_gauge: float, *, atmosphere_pa: float = STANDARD_ATMOSPHERE_PA) -> float: ...
```

⚠️ **keyword-only**（不许位置传参）⇒ ⇒ ⇒ 旧调用点**一字不改**。
⚠️ **缺省 = 标准** ⇒ ⇒ ⇒ 任何**没走项目上下文**的路径（脚本 / 单测）行为不变。

### ③ 批量路径**解析一次**（防 N+1）

`resolve_atmosphere_pa` 每次都要**查一行项目** ⇒ ⇒ ⇒
批量落库若每条物流解析一次 = **N+1 查询** ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **服务方法用 `atmosphere_pa: float | None = None`**：
`None` ⇒ 从 DB 解析（单条路径）· 显式值 ⇒ 外层已解析（批量路径）
⇒ ⇒ ⇒ `commit_excel` / `commit_proii` 在**循环外**解析一次再传下去。

### ④ 棘轮（`tests/services/test_atmosphere.py`，19 例）

- **形状**：嵌套能取到 · **扁平取不到**（回落标准）；
- **缺省回落**：缺文档 / 缺字段 / 非数字 / `bool` / ≤ 0 ⇒ 一律标准；
- **端到端**：同一个 `press=99.9 MPaG` ⇒ **BEDD 气压 90 kPa 的项目不越界**、
  **没有 BEDD 的项目越界** ⇒ ⇒ ⇒ 证明「差别真的来自基准」；
- **N+1**：批量落 3 条 ⇒ 基准**只解析一次**（monkeypatch 计数）。

⚠️ **变异自证**：让 `atmosphere_pa_from_bedd` 恒返回标准 ⇒ 3 例红 ·
去掉 `commit_excel` 里透传的 `atmosphere_pa` ⇒ N+1 棘轮红。

## ⚠️ 连带结论（**别只记住正面**）

1. ⚠️ **基准存在项目数据里 ⇒ ⇒ ⇒ 事后可改 ⇒ ⇒ ⇒ 历史存量含义漂移**
   （同一个 MPaG 数，改前/改后代表不同的绝对压力）⇒ ⇒ ⇒
   本批**只登记**（`TODOS.md` 新条目）⇒ ⇒ ⇒ 真正的解需要**迁移 / 独立批次**；
2. ⚠️ **缺省回落必须是「标准」** —— 任何别的缺省都会让**老项目**的行为变;
3. ⚠️ **纯函数 + DB 包装分开** —— 前者可**纯单测**（形状 / 回落），
   后者才碰 DB ⇒ ⇒ ⇒ 缺省回落逻辑**不依赖数据库**才能测得动。

## 关联

- 代码：`app/services/atmosphere.py`（新）· `app/services/pressure_unit.py` ·
  `app/services/stream_service.py` · `app/services/import_service.py` ·
  `app/services/pipe/pipe_chain_persist.py` · `app/api/v1/streams.py` · `app/api/v1/pipe.py`；
- 测试：`tests/services/test_atmosphere.py`；
- 口径登记：`docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §2；
- 相关解法：`docs/solutions/workflow-patterns/pressure-unit-contract-must-have-one-conversion-source.md`
  （批 K：**单位契约要有单一换算真源**）。
