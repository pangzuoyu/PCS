---
module: pcs-backend 的 psychro 饱和水含量端点（`app/api/v1/psychro.py` · `app/services/atmosphere.py`）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: medium
symptoms:
  - "「基准大气压接项目 BEDD」的口径**只落在一部分端点** ⇒ ⇒ ⇒ 同一模块里，有的端点按项目气压算、有的按 101.325 算 ⇒ ⇒ ⇒ **用户看不出这次算的是哪个基准**"
  - "端点**不落库** ⇒ ⇒ ⇒ 改项目 BEDD 气压后，这个端点的结果**跟着变** ⇒ ⇒ ⇒ 而同一批的落库行**不变**（行级快照）⇒ ⇒ ⇒ **两种语义并存**"
  - "**零告警**：请求体里没有 `project_id` ⇒ ⇒ ⇒ 没有任何规则报得出「你这次没用项目基准」"
root_cause: compute_endpoint_not_reached_by_the_write_path_sweep
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - frontend
tags:
  - project-basis
  - atmosphere
  - compute-endpoint
  - guard
  - auditability
---

# 纯计算端点**不落库** ⇒ ⇒ ⇒ 基准接线**扫不到它** ⇒ ⇒ ⇒ 口径悄悄不一致

> **一句话**：把「项目参数接进系统」当成**写路径**的活儿做 ⇒ ⇒ ⇒
> **不写 DB 的端点会被整批漏掉** ⇒ ⇒ ⇒ 同一模块里出现**两种口径**。

## 背景

批 L 裁决 L-D1「基准大气压 = 项目 BEDD 的『气象 · 气压』」⇒ ⇒ ⇒ 落地时改了
**8 个压力换算边界**（MPaG ⇄ 绝对压力）⇒ ⇒ ⇒ 都是**落库路径**上的边界。

⚠️ `POST /psychro/saturation-water-content/calculate` 是**纯计算端点**
（末尾 `del db  # 计算端点不写 DB`）⇒ ⇒ ⇒ **完全不查 DB** ⇒ ⇒ ⇒
**写路径扫描扫不到它** ⇒ ⇒ ⇒ 它的 `pressure_kpa` 一直是**客户端给**
（缺省 101.325）⇒ ⇒ ⇒ **它算的不是项目基准**。

⇒ 一路漏到批 N 查「零生产调用方」时才看见 ⇒ ⇒ ⇒ 登记 TODO-268 ⇒ 批 O 接线。

## 处置

### ① 基准解析**只有一个入口**，且**带来源**

```python
# app/services/atmosphere.py
def bedd_pressure_kpa(bedd_json) -> float | None: ...      # ⚠️ 不回落标准
async def resolve_atmosphere_basis(db, project_id) -> tuple[float, str]: ...
```

⚠️ `bedd_pressure_kpa` **返回 `None` 而不是标准大气压** ⇒ ⇒ ⇒
调用方能分辨「**项目没填气压**」与「**项目填了 101.325**」
⇒ ⇒ ⇒ 否则「回落标准」会把两种情况**压成同一个值**。

### ② 优先级 = **显式 > 项目 > 标准**

```python
if req.pressure_kpa is not None:      # 用户手填的数**不被静默覆盖**
    ...
elif req.project_id is not None:
    ...
else:
    ...  # STANDARD
```

⚠️ **显式压过项目**是**产品裁决**，不是实现细节 ⇒ ⇒ ⇒ 必须有**一条用例**钉住
（否则有人「顺手」改成项目优先 ⇒ ⇒ ⇒ 用户填的数被静默改掉）。

### ③ 响应**回显生效基准 + 来源**

`atmosphere_pa`（Pa）+ `atmosphere_source`（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）
⇒ ⇒ ⇒ **可审计的数据必须接口层可见**（批 N 关闭 TODO-265 的同一条教训：
只存在 DB 里的数据 = 用户看不到）。

### ④ 传了 `project_id` ⇒ **一律走项目守卫**

否则本端点变成**项目存在性探测器**（给任意 UUID ⇒ 看它返不返 404 ⇒ 枚举项目）。

⚠️ **守卫测试必须用 `strict_client`** —— `tests/conftest.py` 的 `client` fixture
把 `check_user_project_access` **mock 成永远 True** ⇒ ⇒ ⇒ 用它写的守卫断言
**恒绿** ⇒ ⇒ ⇒ **什么都测不到**（批 N 的 merkel 端点就中了这个 ⇒ 批 O 登记为待补）。

## 复盘（下次接项目参数时照着查）

| 问 | 怎么查 |
|---|---|
| 哪些端点**不落库**？| grep `del db` / 无 `db.` 调用 ⇒ ⇒ ⇒ 这些**不会被写路径扫描覆盖** |
| 那些端点**用不用项目参数**？| 逐个看请求体有没有 `project_id` / 有没有回落标准的常量 |
| 响应**能不能看出用了哪个基准**？| 响应里有没有 `*_source` 之类的来源字段 |
| 守卫断言**用的是哪个 client**？| `client`（假绿）还是 `strict_client`（真）|

