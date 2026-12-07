# 批 E —— TODO-248 / TODO-249：写 `sign_status` 的路径不取 D 锁

> 2026-12-07 · 后端 · **无迁移** · **无 schema 变更** · 新增 1 个错误码

## 一、实测（动手前先量，不转述台账）

`Deliverable.sign_status` 的**三个写点**（全仓穷举）：

| 写点 | 位置 | 写什么 | 现状 |
|---|---|---|---|
| `sign_step` | `deliverable_service.py:999/1025` | APPROVED / DRAFT | ✅ 批 D 已持 **D 锁** |
| `create_version_row` | `deliverable_service.py:651` | PENDING | ❌ 不锁 |
| `cancel_change_notice` | `change_notice_service.py:826` | OBSOLETE | ❌ 不锁 |

`create_version_row` 只有**两个**调用方：
- `issue()`（`deliverable_service.py:562`）⇒ 交付物**已存在** ⇒ 必须持 D 锁；
- `create_change_notice()`（`change_notice_service.py:360`）⇒ 交付物**本事务新建**
  ⇒ 未提交 ⇒ **别的会话看不见也改不了** ⇒ 天然无交错。

⇒ ⇒ ⇒ **真正缺锁的是两条**：`issue`（TODO-249）与 `cancel_change_notice`（TODO-248）。

### 交错窗口（复现条件）

- **作废 vs 签署**：`cancel_change_notice` 用 join 探针找单（**不加锁**）⇒ 读到 PENDING
  ⇒ 此刻 `sign_step` 持 D 锁签成 APPROVED ⇒ cancel 的 flush 把 **APPROVED 覆盖成 OBSOLETE**
  ⇒ ⇒ ⇒ **已批准的变更单显示成「已作废」**（记录已被 close_on_approved 关成 CHECKED）。
- **两个并发 issue**：都过幂等探针 ⇒ `_next_rev` 读到同一个 max ⇒ **同 rev 两行版本**
  （`deliverable_versions` **无** `(deliverable_id, rev)` 唯一约束）⇒ 且两次都写 PENDING。

## 二、锁序（先量死锁面）

全仓加锁点仍是 4 处（`stream_service` Stream · `numbering_service` DocNoSequence ·
`deliverable_service` V+D · `records_actions` 记录行）。

本批新增的边：
- `issue`：**D → Seq**（`_allocate_doc_no` → `render_doc_no` → `next_value` 取号行锁）
- `cancel_change_notice`：**D**（只此一把）

**不成环的根据**：
- 取号锁（Seq）的持有者里，只有 `create_change_notice` 在 Seq 之后碰交付物 ⇒ 它**只 INSERT 新行**，
  **从不锁已存在的 D 行** ⇒ Seq → D(existing) 这条边**不存在**；
- `issue` 是 D → Seq（父先子先），与批 D 的 D → V → 记录行不冲突；
- `cancel` 只取 D ⇒ 不引入新边。

⇒ **无环**。锁序清单更新进 `docs/architecture/`（TODO-250 仍**待用户裁决**是否落 ADR）。

## 三、做法（最小改动）

1. **`issue()`**：`get_or_404` ⇒ `build_deliverable_for_update_stmt` 加锁读
   （错误码/文案**逐字不变**：`DELIVERABLE_NOT_FOUND` / 404）⇒ 幂等探针、`_next_rev`、
   `sign_status = PENDING` 三处**同一个锁窗口**内 ⇒ 原子。
2. **`cancel_change_notice()`**：探针只用来**定位 id** ⇒ 按 id 加锁读 D ⇒ **锁后重判**
   `sign_status ∈ {DRAFT, PENDING}` ⇒ 否则 **409 `CHANGE_NOTICE_ALREADY_CLOSED`**
   （⚠️ 这个码**只在 docstring 里承诺过、从未被 raise 过** ⇒ 本批让它成真）⇒ 再写 OBSOLETE。
3. **`create_version_row` 不动**（两个调用方一个持锁、一个写新行）⇒ 由**棘轮**钉住。

### 棘轮（新增，`tests/architecture/`）

扫 `app/` 的 AST：
- **R1**：`X.sign_status = DeliverableSignStatus.*` 的**赋值点集合** == {`sign_step`,
  `create_version_row`, `cancel_change_notice`} ⇒ 新增写点必须**显式**登记；
- **R2**：`sign_step` / `issue` / `cancel_change_notice` 三个函数**必须**调
  `build_deliverable_for_update_stmt`；
- **R3**：`create_version_row` 的调用方**只有** `issue` 与 `create_change_notice`。

⇒ 三条合起来 = 「**写 `sign_status` 的路径要么持 D 锁，要么写本事务新建的行**」。

## 四、测试

- **默认车道**（`tests/services/test_deliverable_sign_status_lock.py`）：
  接线 spy（三个函数各一）+ **陈旧读行为守卫**（预读 + 另一事务改库 ⇒ 闸必须看到新值）
  + cancel 的 409 路径 + 棘轮 3 条。
- **PG 车道**（`tests/services/test_deliverable_sign_status_lock_pg.py`）：真并发两连接
  ① 两个并发 `issue` ⇒ 只有一个成功（另一个 409 / rev 不重复）
  ② 作废 vs 签署 ⇒ **不会**出现「APPROVED 被覆盖成 OBSOLETE」。
- **变异自证**：去掉 `issue` 的 D 锁 ⇒ 默认车道红；去掉 cancel 的锁后重判 ⇒ 默认车道红。

## 五、不做（只登记）

- `issue` 把 **APPROVED** 的交付物重新置成 PENDING（换 version_purpose 即绕过幂等闸）⇒ 登记 TODO；
- `close_on_approved` 读记录行**不加锁** ⇒ 状态闸读陈旧行 ⇒ 可能复活已作废记录 ⇒ 登记 TODO；
- `deliverable_versions` 缺 `(deliverable_id, rev)` 唯一约束（DB 层无兜底）⇒ 登记 TODO；
- TODO-250（锁序要不要落 ADR）⇒ **待用户裁决**。

## 六、尚未解决的问题

1. **`issue` 的前置闸缺失**（APPROVED → PENDING）—— 本批**只登记不修**（行为变更另批）。
2. **记录行不加锁**（`close_on_approved`）—— 与本批同族但**不同表**，另立 TODO。
3. **`deliverable_versions` 无唯一约束** —— 应用层锁已够，但没有 DB 兜底。
4. **409 `CHANGE_NOTICE_ALREADY_CLOSED` 是新错误码** ⇒ 进 `GET /meta/error-codes`
   ⇒ 前端按 `ui_behavior` 自动处理；但**契约里没枚举具体码** ⇒ 无需滚 baseline。
5. **探针路径仍是 404**（单据本来就 APPROVED/OBSOLETE 时）⇒ 与竞态窗口的 409 **口径不同**
   ⇒ 是否统一 ⇒ 待用户裁决。
6. **锁序要不要落 ADR**（TODO-250）⇒ 待用户裁决。
