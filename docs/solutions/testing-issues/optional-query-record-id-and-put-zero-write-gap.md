---
module: pcs-backend 守卫矩阵（批 S2d 的 util / heat / checklist / supplier 那部分）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: medium
symptoms:
  - "记录 id 放在 **query** 里且**可选** ⇒ ⇒ ⇒ 不传就 ⇒ 端点走「**最新一条**」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**行上"
  - "「零写入」的断法按 **HTTP 方法**枚举 ⇒ ⇒ ⇒ 漏了 `PUT` ⇒ ⇒ ⇒ checklist / equipment 的 PUT 写痕**没人管**"
  - "同一族里端点的**角色闸**不同（设计人 vs 校核人）⇒ ⇒ ⇒ 兜底角色 DESIGNER 撞角色闸 403 ⇒ ⇒ ⇒ **403 盖住 404** ⇒ ⇒ ⇒ 越权断言变 no-op"
root_cause: test_matrix_assumes_one_request_shape_per_family
resolution_type: test_only
related_components:
  - pcs-backend/tests/guard_matrix_common.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
  - pcs-backend/app/api/v1/util.py
  - pcs-backend/app/api/v1/heat.py
  - pcs-backend/app/api/v1/checklist.py
  - pcs-backend/app/api/v1/supplier.py
tags:
  - testing-issue
  - guard-matrix
  - optional-query-param
  - zero-write
  - role-gate
  - mutation-proof
  - todo-128
  - batch-s2d
---

# 记录 id 在 **query** 里 · 「零写入」漏了 `PUT` · 同族**角色闸**不同

> 批次：2026-12-09 · 批 S2d（TODO-128 的 record-scoped 第四部分）

---

## 一 · 记录 id 在 **query** 里且**可选** ⇒ ⇒ ⇒ 必须显式钉住

`util` 族三个端点（`/util/summary` · `/util/energy-consumption` · `/util/water-balance`）
把记录 id 放在 **query** 里，而且**是可选的**：

```python
util_result_id: uuid.UUID | None = Query(None, description="指定 UtilResults ID；缺省 = 最新一条")
```

⇒ ⇒ ⇒ **不传** ⇒ 端点走「**取我被授权的项目里最新一条**」那条分支
⇒ ⇒ ⇒ 而「无权」的调用者**一个项目都没被授权** ⇒ ⇒ ⇒ 那条分支**必然空**
⇒ ⇒ ⇒ 端点抛 404「No UtilResults available for summary」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与守卫的 404 **同码**（`HTTP_404`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 断言变**恒真**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ 修法：矩阵的 URL 构造器要支持「**query 参数取自种子的 PK**」：

```python
#: query 参数名 ⇒ 值取自**记录的 PK**（`util_result_id` 等）
query_from_pk: tuple[str, ...] = ()
...
for name in spec.query_from_pk:
    query[name] = str(pk)
```

⚠️ **证它在承重的变异**：把那个值换成**随机 UUID**
⇒ ⇒ ⇒ 端点取不到记录 ⇒ ⇒ ⇒ 正向对照从 200 变 404 ⇒ ⇒ ⇒ **3 红**
⇒ ⇒ ⇒ 证明 query 参数**真的**指向种子那一条（不是摆设）。

⚠️ **顺带记一条判据**：这个变异**只**能把**正向**打红，负向仍是 404 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 所以它证明的是「**值的来源**」，**不是**「参数在不在」
⇒ ⇒ ⇒ 「参数在不在」在 util 族**无法用红**证明（拿掉它 ⇒ 负向照样 404）
⇒ ⇒ ⇒ 那一族只能靠「**正向 200**」来兜住 ⇒ ⇒ ⇒ **两向都得有**。

---

## 二 · 「零写入」的断法按 **HTTP 方法**枚举 ⇒ ⇒ ⇒ 漏了 `PUT`

批 S2 立的「零写入」断言是「被拒的请求**不许**留下写痕迹」，断法 =
「种子行的**全部列快照**前后一致」⇒ ⇒ ⇒ 抓「**先写后鉴权**」（bug-2039 那种）。

⚠️ 但那条断言的实现是 `if spec.method in ("PATCH", "DELETE", "POST")`
⇒ ⇒ ⇒ **`PUT` 漏在外面** ⇒ ⇒ ⇒ `PUT /checklist/items/{id}`（改 status + 写 Audit）
⇒ ⇒ ⇒ 与 `PUT /equipment/{id}/actual-data`（整台替换实测值）
⇒ ⇒ ⇒ 这两个**会写**的端点 ⇒ ⇒ ⇒ 写痕**没人管** ⇒ ⇒ ⇒ 假绿。

⇒ ⇒ ⇒ 修法：把 `"PUT"` 加进那个元组 ⇒ ⇒ ⇒ 「零写入」对**全部写方法**生效。

⚠️ **证它非恒真的变异**（本批 M6）：给 checklist 端点的调用者授权
⇒ ⇒ ⇒ 请求**真的写进去**（`NOT_STARTED → VERIFIED`）
⇒ ⇒ ⇒ **快照判据必须红** ⇒ ⇒ ⇒ 证明这一层**能看见写**。

⚠️ **顺带记一个「同族不同形状」的坑**：这个变异**第一次跑没打中意图的层**
⇒ ⇒ ⇒ 红在了「**码**」那一层（200 的响应没有 `code` 字段 ⇒ `None ≠ HTTP_404`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 要把 404 断言**和**码断言**一起**跳过 ⇒ ⇒ ⇒ 「零写入」那一层才独自承重
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **教训**：分层断言要**逐层**变异 ⇒ ⇒ ⇒ 否则红在**上一层**，
⇒ ⇒ ⇒ 你会以为「这一层有牙」⇒ ⇒ ⇒ 其实是**上一层**在承重。

---

## 三 · 同族端点的**角色闸**不同 ⇒ ⇒ ⇒ 403 会**盖住** 404

`supplier` 族 6 个端点里：

| 端点 | 角色闸 |
|---|---|
| `GET actual-data` / `GET deviation-report` / `GET export` | `VIEWER` / `DESIGNER` / … |
| `PUT actual-data` / `POST actual-data/confirm` | `DESIGNER` / `PROCESS_CONTROLLER` / … |
| `POST actual-data/check` | **`REVIEWER` / `APPROVER` / …**（校核人）|

⇒ ⇒ ⇒ 矩阵的兜底角色是 `DESIGNER` ⇒ ⇒ ⇒ `check` 端点撞**角色闸** ⇒ ⇒ ⇒ **403**
⇒ ⇒ ⇒ 而矩阵断言的是「**无权 ⇒ 404**」⇒ ⇒ ⇒ 403 ≠ 404 ⇒ ⇒ ⇒ 断言**红**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **这不是缺陷，是「角色闸在项目守卫之前」的老坑**（批 S1 已记）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 修法：矩阵的**运行时角色探测**（挨个试 ⇒ 遇角色闸就换下一个）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⚠️ **证「角色探测」这一层在承重的变异**（本批 M7）：
把 `REVIEWER` / `APPROVER` 从兜底角色里拿掉
⇒ ⇒ ⇒ `POST actual-data/check` 与 `POST /records/{module}/{record_id}/reversal-decision`
⇒ ⇒ ⇒ 拿不到能过角色闸的角色 ⇒ ⇒ ⇒ **2 红**
⇒ ⇒ ⇒ 证明「角色探测」不是摆设（去掉 ⇒ 断言当场塌）。

⚠️ **`SYSTEM_ADMIN` 绝不能进兜底角色**：它 **bypass** 项目守卫
⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒绿** ⇒ ⇒ ⇒ 测试自己把守卫关掉了。

---

## 四 · 本批的**七个**变异（逐层）

| 层 | 变异 | 实测 |
|---|---|---|
| 覆盖 / 台账棘轮 | 删一条 spec | **2 红** |
| 负向有牙 | 给无权者授权 | **54 红** |
| 正向有牙 | 撤掉授权 | **54 红** |
| 「码」这一层 | heat 族 `guard_code` 改成 `HTTP_404` | **2 红** |
| query 的**值来源** | `query_from_pk` 换成随机 UUID | **3 红** |
| 「零写入」快照 | 让 checklist PUT **真写进去** | **1 红** |
| 角色探测 | 拿掉 `REVIEWER` / `APPROVER` | **2 红** |

⇒ ⇒ ⇒ 还原后复跑：**293 passed / 40 skipped**。

---

## 五 · 顺带记两条

- **族内「守卫码可分辨」要看仔细**：`heat` 族的守卫码是 `HEAT_NOT_FOUND`（可分辨）
  ⇒ 但端点自己抛的「记录不存在」**也是** `HEAT_NOT_FOUND` ⇒ ⇒ ⇒ **仍不可分辨**
  ⇒ ⇒ ⇒ 牙齿依旧**全靠 ORM 种子**（记录真的在 ⇒ 404 只能来自守卫）。
- **`EquipmentList.tag_number` 不是随便起的**：`"P-101A"` 在
  `pump_design_data.PUMP_DESIGN` 的位号集里 ⇒ ⇒ ⇒ 偏差报告**可判**
  ⇒ ⇒ ⇒ 正向对照能拿到 200（而不是 422「不可判」）。
  ⇒ ⇒ ⇒ 种子字段的取值**有时是语义的一部分**，不只是「非空」。
