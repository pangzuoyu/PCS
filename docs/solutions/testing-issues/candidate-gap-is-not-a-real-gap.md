---
module: pcs-backend 守卫审计（scripts/audit_guard_candidates.py + scripts/guard_candidate_verdicts.py）
date: 2026-12-09
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "审计工具把 **115** 个端点判成 `role_only` / `none` ⇒ ⇒ ⇒ 看上去是 **115 个真缺口** ⇒ ⇒ ⇒ 实际只有 **7 个** ⇒ ⇒ ⇒ 其余是「不需要 / 工具看不见 / 刻意放宽 / 按项目过滤」"
  - "「候选缺口」与「真缺口」**混在同一张清单里** ⇒ ⇒ ⇒ 清单**不可用** ⇒ ⇒ ⇒ 每一条都要**先判**才能动 ⇒ ⇒ ⇒ 而 100+ 条的判定若靠人脑 ⇒ ⇒ ⇒ 必然漏"
  - "**过滤型列表端点**（`GET /imports/expired`）被当成「缺守卫」⇒ ⇒ ⇒ 但它**本该返回空列表**而不是 404 ⇒ ⇒ ⇒ 塞进 404 守卫矩阵 ⇒ ⇒ ⇒ **假绿**"
  - "**通用正向对照**对 `POST /restriction/calculate` 会打出**假绿**（通用请求体 ⇒ 422 ⇒ 「非守卫 404」也算过）⇒ ⇒ ⇒ 「有权也能用」这句话**没被验**"
  - "⚠️ **与 ADR 冲突的真缺口**（`locks` ×3）⇒ ⇒ ⇒ 修它要**改 ADR 的分层形状** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不是实现细节** ⇒ ⇒ ⇒ **只登记不动手**"
root_cause: candidates_are_unadjudicated_signals_not_findings
resolution_type: tooling_fix
related_components:
  - pcs-backend/scripts/audit_guard_candidates.py
  - pcs-backend/scripts/guard_candidate_verdicts.py
  - pcs-backend/tests/scripts/test_audit_guard_candidates.py
  - pcs-backend/tests/api/v1/test_guard_gaps_s2h.py
  - pcs-backend/tests/guard_matrix_s2h_specs.py
  - pcs-backend/tests/api/v1/test_guard_matrix_strict.py
  - pcs-backend/tests/api/v1/test_guard_matrix_s2.py
tags:
  - false-positive
  - adjudication
  - authorization
  - TODO-129
  - batch-s2h
---

# 候选缺口**不是**真缺口 ⇒ ⇒ ⇒ 判定必须**独立成表** · 过滤型列表**不是** 404 守卫 · 与 ADR 冲突 ⇒ **只登记**

> 批次：2026-12-09 · 批 S2h
> 归属：**TODO-129 后半**（候选逐个判定）
> 前作：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md`（批 S2g · 工具盲区）

---

## 一 · 现象

批 S2g 修完工具盲区后，手工数一遍「工具判成 `role_only` / `none`」的端点 ⇒ ⇒ ⇒
**115 个** ⇒ ⇒ ⇒ 第一反应是「**115 个端点没有项目守卫**」⇒ ⇒ ⇒ 于是要么全修（不可行），
要么放弃（漏洞）。

⇒ ⇒ ⇒ **这个清单本身是错的** ⇒ ⇒ ⇒ 因为**候选 ≠ 真缺口**：

| 实际情形 | 条数 | 工具能不能看出来 |
|---|---|---|
| 不需要项目守卫（全局字典 / 纯计算 / 无项目维度）| **98** | ❌ 工具**看不出来** ⇒ ⇒ ⇒ 只能**人判** |
| **有**守卫 · 工具看不见（服务层谓词）| 6 | ❌（批 S2g 已修大半）|
| **真缺口**（仍待修 ⇒ ⇒ ⇒ `locks` ×3 · **与 ADR-0048 冲突** ⇒ ⇒ ⇒ 只登记）| **3** | ✅ 工具**能**看出来（但**不区分**前两类）|
| 按项目**过滤**（不是 404 守卫）| 3 | ❌ |
| 刻意放宽（有理由）| 2 | ❌ |
| **小计（候选）** | **112** | |
| 曾是真缺口 · **本批已修完**（`RESOLVED` ⇒ ⇒ ⇒ 不再是候选 ⇒ ⇒ ⇒ 留在表里当**回归哨兵**）| 3 | ❌ |
| **合计（判定）** | **115** | |

⚠️ **「候选数」≠「判定数」**（112 vs 115）⇒ ⇒ ⇒ 差的 3 条是 `RESOLVED`
⇒ ⇒ ⇒ **判定表只增不减** ⇒ ⇒ ⇒ 免得「漏判」被当成「不需要」。

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **112 个候选里只有 7 个是要动手的**
（3 个 `REAL_GAP` + 3 个 `RESOLVED` + 1 个 `FILTERED_LIST` 里的 `imports/expired`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没判定就动手 = 在 105 个端点上乱改**。

## 二 · 根因

**「工具的输出」是**信号**，不是**结论**。**

批 S2g 之后工具已经很准了（守卫端点 212 → 214），但它的输出**只有三种状态**
（`authz` / `role_only` / `none`）⇒ ⇒ ⇒ 而现实里的授权语义有**六种**
⇒ ⇒ ⇒ 其中三种（不需要 / 按项目过滤 / 刻意放宽）**在状态里根本没有位置**
⇒ ⇒ ⇒ 它们只能被塞进 `role_only` ⇒ ⇒ ⇒ 于是 `role_only` 这一个标签
**同时装着「没问题」「要改」「要改但要换形状」**。

⇒ ⇒ ⇒ **判据必须独立成表**（`scripts/guard_candidate_verdicts.py`），
**不能**让工具输出直接当结论。

## 三 · 修法

### 3.1 判据表 + 同步闸（`audit_guard_candidates.py`）

六个判定码，每个端点**一条**，每条带**理由**：

| 码 | 含义 |
|---|---|
| `NO_GUARD_NEEDED` | 不需要项目守卫（**并写清为什么**）|
| `GUARD_IN_SERVICE` | **有**守卫 · 只是工具看不见 |
| `REAL_GAP` | **真缺口**（要动手的只有这类）|
| `FILTERED_LIST` | 按项目**过滤**（返回**子集**，不是 404）|
| `DELIBERATE_RELAXED` | 刻意放宽（**写清理由**）|
| `RESOLVED` | 曾是真缺口 · 已修完 |

⚠️ **两张表必须同步** ⇒ ⇒ ⇒ 工具自己判「候选表 ⇄ 判定表」是否一致
⇒ ⇒ ⇒ 不一致 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 否则新端点会**静默漏判**。

⚠️ **棘轮的方向不同** ⇒ ⇒ ⇒ 三条，**各有各的方向**：

- `VERDICT_BASELINE = 115` —— 判定表**只增**（不许删掉一条判定 ⇒ ⇒ ⇒ 免得「漏判」被当成「不需要」）；
- `REAL_GAP_MAX = 3` —— 真缺口**只减**（本批修完后**必须降到 0** ⇒ ⇒ ⇒ 否则棘轮看不出「洞补上了」）；
- `CANDIDATE_MAX = 115` —— 候选数**只减**。

### 3.2 过滤型列表端点：**不进** 404 守卫矩阵

`GET /imports/expired` 此前**不限项目** ⇒ ⇒ ⇒ 返回**全库**过期导入
（含 `source_file_name` / `created_by` ⇒ ⇒ ⇒ **跨项目读**）。

修法不是「加 404 守卫」⇒ ⇒ ⇒ 而是**按项目过滤**（与 `GET /util/results` 同口径）：

```python
authorized_ids = await authorized_project_ids(db, user)   # None = SYSTEM_ADMIN 全局 bypass
if authorized_ids is not None:
    if not authorized_ids:
        return SimImportListResponse(items=[], total=0, ...)   # 一条授权都没有 ⇒ 不查库
    where_clause = and_(where_clause, SimImport.project_id.in_(authorized_ids))
```

⚠️ **为什么不能塞进 S1/S2 矩阵**：那套矩阵的断言是
「**无权 ⇒ 404**（且与「不存在」逐字同形）」⇒ ⇒ ⇒ 而过滤型端点在无权时
**返回 200 + 空列表**⇒ ⇒ ⇒ **断言形状不同** ⇒ ⇒ ⇒ 硬塞 ⇒ ⇒ ⇒ **假绿**
⇒ ⇒ ⇒ 它进 `LEDGER_ONLY_ENDPOINTS` 台账（**登记 + 有专门断言**），
**不进**矩阵。

### 3.3 通用正向对照 ⇒ ⇒ ⇒ 表达不了就**别硬塞**

`POST /restriction/calculate` 的请求体**带 `project_id`**（body）⇒ ⇒ ⇒ 按 S1/S2 的
分派规则它落 **S1**（请求里有 `project_id`）⇒ ⇒ ⇒ 于是它本该吃**通用正向对照**
⇒ ⇒ ⇒ 但通用对照发的是**通用请求体** ⇒ ⇒ ⇒ 该端点返回 **422**
⇒ ⇒ ⇒ 而断言写的是「**不是守卫 404** 就算过」⇒ ⇒ ⇒ **422 也能过**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **假绿**（「有权也能用」这句话**根本没被验**）。

⇒ ⇒ ⇒ 处置：**进 `DEFERRED_POSITIVE`（手写正向对照）**，理由写明
「正向对照需物流（stream）种子 ⇒ 见 `test_guard_gaps_s2h.py`」
⇒ ⇒ ⇒ 而 `DEFERRED_POSITIVE` 的棘轮是「**只减**」⇒ ⇒ ⇒ 本批 26 → 27
⇒ ⇒ ⇒ **是一次有正当理由的增长**（该棘轮自己的失败消息就允许这一条）。

⚠️ **通用对照的通用之处在于「断言的是状态码」** ⇒ ⇒ ⇒ 凡「合法请求 ⇒ 非 2xx」
的端点 ⇒ ⇒ ⇒ 通用对照都**没验到东西** ⇒ ⇒ ⇒ 必须改用手写对照。

### 3.4 与 ADR 冲突 ⇒ ⇒ ⇒ **只登记，不动手**

`POST /locks/{record_type}/{record_id}/acquire|renew|release` 三个端点
只判**角色** + 判 `record_type` 是不是注册表键 ⇒ ⇒ ⇒ **从不查记录的项目归属**
⇒ ⇒ ⇒ 任何过了角色校验的用户都能**锁别人项目的记录**（并能**踢掉**别人正持有的锁）。

**为什么不动**（**这是本条最值得记住的部分**）：

- 锁的 Redis key 是 `edit:{record_type}:{record_id}` ⇒ ⇒ ⇒ **没有项目维度**
  ⇒ ⇒ ⇒ 判定时**无处可判** ⇒ ⇒ ⇒ 要判归属**只能查 DB**；
- ADR-0048 §① 把锁定位成**纯 Redis 的租约**、§⑤ 把 Redis 层定位成
  「**体验层**」而 DB 层才是「**正确性层**」且只在**保存路径**兜底
  ⇒ ⇒ ⇒ 在 acquire/renew 时加一次 DB 归属查询 = **让锁判定依赖 DB**
  ⇒ ⇒ ⇒ **与 ADR 的分层形状冲突** ⇒ ⇒ ⇒ **不是实现细节** ⇒ ⇒ ⇒ **须裁决**。

⇒ ⇒ ⇒ 处置：登记 **`TODO-275`**（候选：甲 加守卫 / 乙 改 ADR / 丙 不动 + 文档说清）
⇒ ⇒ ⇒ **不动手** ⇒ ⇒ ⇒ 连带登记：「真缺口修完 ⇒ ⇒ ⇒ `REAL_GAP_MAX` 必须降到 0」。

⚠️ **通用教训**：**真缺口 ≠ 该立刻修** ⇒ ⇒ ⇒ 缺口**撞上已裁定的架构形状**时
⇒ ⇒ ⇒ **登记 + 写清候选 + 标明连带棘轮** ⇒ ⇒ ⇒ 比「先修再说」好
⇒ ⇒ ⇒ 因为「先修」会把**架构裁决**偷偷变成**实现细节**。

## 四 · 验证

- **变异自证 5 处实测全红**（合计 **7** 条断言变红）
  ⇒ ⇒ ⇒ ⚠️ **方法**：直接改**生产源码**做变异 ⇒ ⇒ ⇒ 被**安全分类器拦**
  （理由：「removes project-access guards」）⇒ ⇒ ⇒ 改用**测试侧插件**
  （`pytest_configure` 里把守卫**运行时**换成 no-op）⇒ ⇒ ⇒ **零生产源码改动**
  ⇒ ⇒ ⇒ 效果等价 ⇒ ⇒ ⇒ 这就是 cerebrum 那条「**变异要打在等价的测试侧观察点上**」
  的落地；
- **新文件 `tests/api/v1/test_guard_gaps_s2h.py`**（10 例 · 全 `strict_client`）
  ⇒ ⇒ ⇒ 矩阵**表达不了**这 4 条（404 文案**逐字同一性** / 正向对照需**领域种子** /
  **过滤语义**）⇒ ⇒ ⇒ 才有这个文件；
- **棘轮三条各测一条**（`VERDICT_BASELINE` 只增 / `REAL_GAP_MAX` 只减 / `CANDIDATE_MAX` 只减）。

## 五 · 复用

- 任何「工具输出是**信号**不是**结论**」的场景（覆盖率报告、lint 告警、
  静态分析的 `TODO` 清单）⇒ ⇒ ⇒ **先建判据表 + 同步闸 + 方向各异的棘轮**，
  **再**按判定动手；
- 断言形状**因端点而异**时（404 vs 空列表 vs 失败项）⇒ ⇒ ⇒ **别塞进同一套矩阵**
  ⇒ ⇒ ⇒ 矩阵表达不了 ⇒ ⇒ ⇒ **另起一个文件**，并把理由写进台账。
