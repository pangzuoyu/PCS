# ADR-0053：交付物行锁的**锁序**与**行锁使用规约**

- Status: **accepted**（2026-12-07 · 用户裁决 · `TODOS.md` TODO-250）
- Date: 2026-12-07（决策发生于批 D / 批 E · 2026-12-07）
- Deciders: PCS 架构组（单人开发，用户裁决）
- Consulted: `pcs-backend/app/db/locking.py` · `app/services/deliverable_service.py` ·
  `app/services/change_notice_service.py` · `app/services/numbering_service.py` ·
  `app/services/records_actions.py` · `app/services/stream_service.py` ·
  `tests/architecture/test_no_hand_rolled_for_update.py` ·
  `tests/architecture/test_deliverable_sign_status_writes.py` ·
  `tests/services/test_deliverable_sign_status_lock_pg.py`
- Informed: 所有在**事务里读改写业务行**的 service · 前端（错误码口径）·
  运维（PG 车道并发用例）
- Supersedes: —
- Superseded by: —
- Related: ADR-0002（CHANGED 生命周期与变更单）· ADR-0008（变更单 = 交付物子类型）·
  ADR-0012（记录批准深度可配置）· ADR-0031（P4 计算链条件启动）·
  `TODOS.md` TODO-250（本文的来由）· TODO-231（取号锁不存在的行）· TODO-252/253/254

---

## 背景

批 D（TODO-230 / TODO-233）与批 E（TODO-248 / TODO-249）连续两次在**交付物签署**这条
链上翻车 ⇒ ⇒ ⇒ 四条缺陷（bug-2291 / 2292 / 2293 / 2294）**同形**：

> **判据读的行 ≠ 被写的行**，或 **判据读的快照 ≠ 落库的值**。

两次修复都靠**行锁**解决 ⇒ ⇒ ⇒ 仓里的加锁点从 4 处变多 ⇒ ⇒ ⇒ 但**锁序**此前
只活在代码与 `.wolf/cerebrum.md` 里 ⇒ ⇒ ⇒ 半年后要查「为什么这里先锁 D 再锁 V」
⇒ ⇒ ⇒ 只能翻计划文件 ⇒ ⇒ ⇒ 而计划文件**会被下一批覆盖掉**（本仓已发生过）。

⇒ ⇒ ⇒ 本 ADR 把**锁序**与**行锁使用规约**升格为**长期决策**。

---

## 决策

### D1 · 锁序 = **父先子先**

同一棵实体树上，**先锁父，再锁子**：

```
Deliverable  ──▶  DeliverableVersion  ──▶  记录当前行
     │
     └─────────▶  DocNoSequence（取号）
```

- **Deliverable → DeliverableVersion**：`sign_step` 先锁 D（判归属 + 判状态），
  再锁 V（读改写签名快照）。
- **Deliverable → DeliverableVersion → 记录当前行**：`close_on_approved` 在锁住 V
  之后才改记录行（**TODO-253 收口后**：记录行改成**持锁读** ⇒ 边上多一跳 V）。
- **Deliverable → DocNoSequence**：`issue` 持 D 锁时调 `render_doc_no` → `next_value`
  ⇒ ⇒ ⇒ 取号行在 D 之后。

⚠️ **无环的证明义务**：每次**新增加锁点**，必须列出**新增的边**并证明全仓无环
（当前全仓锁点只有 5 类：`Stream` · 记录当前行 · `DeliverableVersion` · `Deliverable` ·
`DocNoSequence`；唯一「先取号再锁已存在交付物」的路径**不存在** ⇒ `Seq → D` 边**不存在**
⇒ 无环）。

⚠️ **TODO-253 收口时新增的边 = D → V → 记录行**（批 H）⇒ ⇒ ⇒ 无环论证：

| 边 | 存在？ | 依据 |
|---|---|---|
| `记录行 → Deliverable` | ❌ 不存在 | 全仓**没有**「先锁记录行再锁 D」的路径（`records_actions.load_record` 只锁记录行、**不**锁 D；`close_on_approved` 由 `sign_step` 在**已持 D + V 锁**后才调用）|
| `记录行 → Seq` | ❌ 不存在 | 取号只发生在 `issue` / `create_change_notice` ⇒ ⇒ ⇒ 都在 D 之后 |
| `记录行 → V` | ❌ 不存在 | 版本行的锁点只有 `sign_step`（持 D 锁后）|
| `D → V → 记录行` | ✅ 存在 | 本次新增（TODO-253）|

⇒ ⇒ ⇒ 记录行是**叶子**（没有出边）⇒ ⇒ ⇒ 任何路径都不可能绕回它 ⇒ ⇒ ⇒ **无环**。

### D2 · 铁律 C-1：`with_for_update()` **必须**同时带 `populate_existing=True`

`with_for_update()` 只加锁，**不刷新** identity map 里已有的实例 ⇒ ⇒ ⇒
闸读到的是**加锁前**的旧副本 ⇒ ⇒ ⇒ 「加了锁」≠「闸读的是锁住的那行」。

⇒ ⇒ ⇒ **唯一合法写法** = `app/db/locking.py::apply_row_lock(stmt)`：

```python
stmt.with_for_update().execution_options(populate_existing=True)
```

⇒ ⇒ ⇒ 业务代码**不许**手写 `with_for_update()`
⇒ ⇒ ⇒ 强制手段 = **架构棘轮** `tests/architecture/test_no_hand_rolled_for_update.py`。

### D3 · 「探针 → 判 → 写同一行」：判据行必须**自己**被锁 + **锁后重判**

典型形状：

```python
notice = await probe(...)          # 普通读
if notice is None: raise ...       # 判
notice.sign_status = OBSOLETE      # 写同一行  ⚠️ 探针与写之间有窗口
```

**两个独立缺陷**：

| 缺陷 | 症状 | 修法 |
|---|---|---|
| 只加锁**不重判** | 白锁（锁了但闸仍按旧值判）| 加锁后**再判一次** |
| 只重读**不加锁** | 窗口还在（读到与写之间仍可被插队）| 判据行**自己**被锁 |

⇒ ⇒ ⇒ 正确形状 = **探针**（定位 + 快速失败）→ **按 id 加锁读** → **锁后重判** → 写。

⚠️ **共享写者不得内部加锁**：`create_version_row` 是 `create_change_notice` 的公共件
⇒ ⇒ ⇒ 内部加锁会把**本事务新建**的行刷新掉 ⇒ ⇒ ⇒ 它的安全性改由**调用方集合**保证
⇒ ⇒ ⇒ 由棘轮 `test_deliverable_sign_status_writes.py` 的 R3 钉住。

### D4 · 写点集合必须**显式登记**

「谁写 `deliverables.sign_status`」不是靠人记住 ⇒ ⇒ ⇒ 由 **AST 棘轮**钉成结构：

- **R1** 赋值点集合 == 已登记的函数集合（新增写点必须显式登记 ⇒ 登记时就得判断它有没有锁）
- **R2** 必须持 D 锁的函数集合（`sign_step` / `issue` / `cancel_change_notice`）
- **R3** 共享写者的**调用方集合**

⚠️ 棘轮**只扫赋值**（`X.sign_status = …`）⇒ 构造器实参**不算**
⇒ ⇒ ⇒ 那只可能是**新建行** ⇒ 无交错。

---

## 被否决的替代方案

| 方案 | 否决理由 |
|---|---|
| **只用乐观锁**（`version_id` / `updated_at` 比对）| 本仓的签署是**多行**写（D + V + 记录行）⇒ 乐观锁**跨行不原子** ⇒ 且记录行没有版本列 |
| **全局一把大锁**（全部业务行同一把锁）| 吞吐不可接受 ⇒ 且把「无环」问题从**图论**降级成**工程纪律**，没有真正解决 |
| **只在 docstring 里写锁序**（不落 ADR）| 已发生：批 D / 批 E 连续两次同形缺陷 ⇒ 说明**只靠记忆不够** ⇒ ⇒ ⇒ 用户裁决「落 ADR」 |
| **ADR 当强制手段** | ADR 是**说明**，改不动代码 ⇒ ⇒ ⇒ 强制靠**架构棘轮** ⇒ ⇒ ⇒ 本 ADR 只负责**说清规约与理由** |

---

## 强制手段 ↔ 说明（**漂移风险**）

| 层 | 作用 | 谁维护 |
|---|---|---|
| **本 ADR** | 说明锁序与规约**为什么**这样 | 人工 |
| `app/db/locking.py::apply_row_lock` | 唯一合法加锁入口 | 代码 |
| `test_no_hand_rolled_for_update.py` | 手写 `with_for_update()` ⇒ 红 | 棘轮 |
| `test_deliverable_sign_status_writes.py` | 写点 / 锁点 / 调用方集合 ⇒ 红 | 棘轮 |
| `test_deliverable_sign_status_lock_pg.py` | **真 PG** 上的并发原子性 | 用例 |

⚠️ **ADR 与棘轮可能漂移**（人改了 ADR 没改棘轮，或反之）⇒ ⇒ ⇒ 棘轮是**事实上的真相**
⇒ ⇒ ⇒ 改锁点时**先改棘轮**（让它红）⇒ ⇒ ⇒ 再改实现 ⇒ ⇒ ⇒ 最后更新本 ADR。

---

## 后果与限制

- **正面**：交付物签署链上的四类缺陷（2291~2294）**同形**且**已被同一套规约覆盖**。
- **代价**：`issue` 现在**持 D 锁时取号** ⇒ 取号串行化 ⇒ 单项目下签发吞吐下降（可接受）。
- **限制**：本规约只覆盖**同步请求内**的事务 ⇒ 若将来引入**队列消费者 / 定时任务**持锁
  ⇒ ⇒ ⇒ 必须**修订本 ADR**（新的锁序约束）。
- ~~**限制**：`close_on_approved` 读**记录行**目前**不加锁**（TODO-253）~~ ⇒ ⇒ ⇒
  **批 H 已收口**（2026-12-07）：`close_on_approved` 改走共用核心
  `build_record_for_update_stmt`（`with_for_update` + `populate_existing`）
  ⇒ ⇒ ⇒ 「记录还在不在 CHANGED」这个闸读的是**锁住的那一行**
  ⇒ ⇒ ⇒ 本 ADR **宣称该路径已合规**（形状 = D3）。
  ⚠️ 配套：**绑定定序**（按 `(record_type, record_id)` 排序）⇒ ⇒ ⇒ 两条变更单绑
  同一批记录时**永远同序**被锁 ⇒ ⇒ ⇒ 不成环（死锁防线）。
  ⚠️ **本路径不许引入「先锁记录行再锁 D」的写法** ⇒ ⇒ ⇒ 记录行必须保持**叶子**。

---

## 证据

| 缺陷 | 现象 | 对应条款 |
|---|---|---|
| bug-2291 | `sign_step` 的闸读**陈旧**行 ⇒ 并发下可在已退回/已批准的单上继续签署 | D2 |
| bug-2292 | `sign_step` 先锁 V 再判归属 ⇒ 归属校验落在**锁窗口外** | D1 · D4 |
| bug-2293 | 作废与签署相遇 ⇒ **APPROVED 被覆盖成 OBSOLETE** | D3 |
| bug-2294 | 两个并发 `issue` 都过幂等闸 ⇒ **同 rev 两行版本** | D1 · D3 |
| bug-2276 | 四处各写各的加锁 ⇒ 漏掉两处 | D2（共用核心） |
| bug-2298（TODO-252） | `issue` 可把 **APPROVED 降回 PENDING**（单请求内的逻辑洞）| D3（闸，非锁）|
| bug-2299（TODO-253） | `close_on_approved` 读**陈旧**记录行 ⇒ 并发下**复活已作废的记录** | D2 · D3（持锁读）|
