---
module: pcs-backend 守卫矩阵（批 S2e 的 deliverables / cost-est / imports / report / flash / sep-equip / workflow-progress / workspaces / equipment-list 那部分）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: medium
symptoms:
  - "有一类端点的主记录**造不出来**（`Stream` 要 `StreamService.create` 才有可计算的组分/状态点；`ReportFile` 的 `/download` 要磁盘上**真有**那个文件）⇒ ⇒ ⇒ 「ORM 直造」这条路走不通"
  - "有一类端点要**别的记录**做种子（`Deliverable.matrix_id` NOT NULL + FK ⇒ 须先造 `SignatureMatrix` ⇒ 还要 `ProjectSignatureMatrixBinding`；`sign-step` 的请求体里要 `DeliverableVersion.version_id`）⇒ ⇒ ⇒ 一条端点变成**一条链**"
  - "有一类端点的主记录**就是工作区本身**（`GET /workspaces/{workspace_id}`）⇒ ⇒ ⇒ 框架「另造一条主记录」的假设不成立"
  - "`PATCH /workspaces/{workspace_id}/archive` 的角色闸要求 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 而管理员 **bypass** 项目守卫 ⇒ ⇒ ⇒ 「无权 ⇒ 404」这条断言**永远造不出来**"
  - "「零写入」的断法按 **HTTP 方法**枚举 ⇒ ⇒ ⇒ 漏了 `GET` ⇒ ⇒ ⇒ `GET /workspaces/{id}`（守卫后写 `last_accessed_at`）的写序**没人管**"
root_cause: test_matrix_assumes_one_seed_shape_and_write_methods_only
resolution_type: test_only
related_components:
  - pcs-backend/tests/guard_matrix_spec.py
  - pcs-backend/tests/guard_matrix_s2e_specs.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
  - pcs-backend/tests/api/v1/test_guard_matrix_strict.py
  - pcs-backend/app/api/v1/workspaces.py
tags:
  - testing-issue
  - guard-matrix
  - seed-chain
  - prepare-hook
  - zero-write
  - guard-exemption
  - mutation-proof
  - todo-128
  - batch-s2e
---

# 批 S2e：最后 25 个 record-scoped 端点的种子与豁免

## 现象

批 S2 的**第五部分**要把 S2 台账剩下的 **26** 条 record-scoped 端点变成有牙的断言。
前面四批（S2 / S2b / S2c / S2d）的种子假设是「**主记录 = 一条 ORM 行**」，
⇒ ⇒ ⇒ 在最后这 25 条上**连续撞墙**。

## 根因

### 1. 主记录不总是「一条 ORM 行」

| 端点 | 为什么直造不行 | 解法 |
|---|---|---|
| `POST /flash/{calculate,bubble,dew}` | `Stream` 直造**没有**可计算的组分与状态点 ⇒ ⇒ ⇒ service 的输入校验必拒 ⇒ ⇒ ⇒ 正向对照**假红** | `prepare` 钩子走 `StreamService.create` ⇒ ⇒ ⇒ 再把 `sign_status` 置 `CHECKED` |
| `GET /report/{id}/download` | `ReportFile.file_path` 指向**存储根**里的文件 ⇒ ⇒ ⇒ 磁盘上没有 ⇒ ⇒ ⇒ `/download` 必 404 | `prepare` 钩子把文件落进 `paths.storage_root()`（**唯一**拼路径的地方）|

⇒ ⇒ ⇒ `prepare` 钩子返回**那一行** ⇒ ⇒ ⇒ 框架不再另造主记录；
返回 `None` ⇒ ⇒ ⇒ 框架照常用 `model` + `fields` 造（`report` 族只要钩子落文件）。

### 2. 一条端点要**别的记录**做种子 ⇒ ⇒ ⇒ 是一条**链**

`Deliverable.matrix_id` 是 **NOT NULL + FK** ⇒ ⇒ ⇒ 必须先有 `SignatureMatrix`；
而 `POST /deliverables/{id}/issue` 还要 `ProjectSignatureMatrixBinding`
（否则 `_assert_matrix_bound` ⇒ 409 `DELIVERABLE_MATRIX_UNBOUND`）
⇒ ⇒ ⇒ **「矩阵存在」不等于「矩阵绑在这个项目上」**。

⇒ ⇒ ⇒ 框架补三样：`pre_seeds`（FK 前置）· `post_seeds`（引用主记录）· `main_refs`（主记录引用 aux）。

### 3. 主记录**就是**工作区

`GET /workspaces/{workspace_id}` 的主键是 `workspace_id` ⇒ ⇒ ⇒
`seed_project_workspace` 现在**返回**那个 `Workspace` 行 ⇒ ⇒ ⇒
`pk_from_workspace=True` 时框架直接用它当主记录。

### 4. 有一类端点的守卫**永远触发不了** ⇒ ⇒ ⇒ 只能**豁免**

`PATCH /workspaces/{workspace_id}/archive` 的角色闸是 `require_roles(user, "SYSTEM_ADMIN")`
⇒ ⇒ ⇒ 而 `check_project_access_or_404` 对 `SYSTEM_ADMIN` **直接放行**
⇒ ⇒ ⇒ ⇒ ⇒ 项目守卫**永远不会被触发** ⇒ ⇒ ⇒ ⇒ ⇒
「无权 ⇒ 404」这条断言**造不出来**（唯一能过的角色就是管理员，而管理员不触发守卫）。

⇒ ⇒ ⇒ 处置：**显式豁免清单 + 理由**（`GUARD_EXEMPTIONS`）
⇒ ⇒ ⇒ 并加一条**新棘轮**：S2 台账里剩下的，**必须**是显式豁免的那些
⇒ ⇒ ⇒ ⇒ ⇒ 否则台账会变成「什么都往里塞」的筐。

### 5. 「零写入」漏了 `GET`

`GET /workspaces/{id}` 在守卫**之后**写 `last_accessed_at`
⇒ ⇒ ⇒ 「守卫先于写」这件事**必须**能断 ⇒ ⇒ ⇒ 零写入的断法改成
**按 `zero_write` 规格**（`row` / `count` / `row+count`）⇒ ⇒ ⇒ **不再按 HTTP 方法枚举**。

## 处置

- `tests/guard_matrix_spec.py`（**新**，框架件）：`S2Spec` + `S2AuxSeed` + 种子/URL/请求体构造器
  ⇒ ⇒ ⇒ 与规格文件**单向依赖**（规格 → 框架）⇒ ⇒ ⇒ **无 import 环**
  （S1 与 S2 互引 ⇒ 成环 ⇒ 偶发失败 —— `guard_matrix_common.py` 顶部记着这条教训）。
- `tests/guard_matrix_s2e_specs.py`（**新**，25 条规格）。
- `tests/api/v1/test_guard_matrix_s2.py`：`_seed` 支持三种主记录形态 + aux 链；
  零写入改按规格断；GET 也断。
- `tests/api/v1/test_guard_matrix_strict.py`：豁免清单 + 新棘轮
  `test_s2_ledger_only_holds_exempted_endpoints`。

## 效果

S2 覆盖 **54 → 79** · S2 剩余台账 **26 → 1**（那 1 条是显式豁免）
⇒ ⇒ ⇒ **186 = 106（S1）+ 1（S2 剩余）+ 79（S2 已覆盖）** ⇒ ⇒ ⇒ **无一遗漏**。

## 教训

1. **「一条 ORM 行」是假设，不是事实** ⇒ ⇒ ⇒ 种子框架要能表达「主记录造不出来」
   ⇒ ⇒ ⇒ 而且**钩子要能只做副作用、不接管主记录**（`report` 族）。
2. **豁免必须**带理由**、而且理由要**可执行**（不是「测不了」）
   ⇒ ⇒ ⇒ 本例的理由是「守卫被角色闸**旁路**了」⇒ ⇒ ⇒ 可以被复核。
3. **写端点的判据不能按 HTTP 方法枚举** ⇒ ⇒ ⇒ 按**写面**枚举
   （`row` / `count` / `row+count` + `zero_write_model`）⇒ ⇒ ⇒ GET 的写也管得到。
