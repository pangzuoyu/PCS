# TODO-230 —— `sign_step` 的 `deliverable.sign_status` 闸读陈旧行（+ TODO-233 同批）

## 一、缺陷（实测复核）

- `app/api/v1/deliverables.py:341` → `DeliverableService.get_or_404` → `db.get(Deliverable, …)`
  ⇒ 实体进 identity map ⇒ `deliverable_service.py:886` 的
  `if deliverable.sign_status != PENDING:` 读的是**那份缓存** ⇒ 从不重查。
- 全仓**没有任何地方锁 `Deliverable` 行** ⇒ 闸与它守护的写（APPROVED/DRAFT）之间**没有原子性**。
- 同处（`:878-884`）`sign_step` **先锁 `DeliverableVersion`** 再查 `version.deliverable_id` ⇒
  归属校验落在**锁窗口内** ⇒ 与 `stream_batch_service.py:258` 修过的「锁序侧信道」**同形**（TODO-233）。

⇒ 两者是**同一处**的两面 ⇒ **同批裁决**。

## 二、死锁面（**动手前已量** —— 4 处加锁全仓清单）

| 站点 | 锁的行 |
|---|---|
| `stream_service.py:111` | `Stream` |
| `numbering_service.py:55` | `DocNoSequence` |
| `deliverable_service.py:155` | `DeliverableVersion` |
| `records_actions.py:161` | 记录型当前行 |

⇒ **今天没有任何路径锁 `Deliverable` 行** ⇒ 新增的是**新边**，不是反转既有边。

改动后的持锁序列：

| 路径 | 顺序 | 是否成环 |
|---|---|---|
| `sign_step` | D → V → 记录行（`close_on_approved` 的 UPDATE）| — |
| `records_actions`（`for_update=True`）| 记录行 → **不碰 D/V** | 否 |
| `numbering_service.next_value` | DocNoSequence → 调用方是**建单**路径（INSERT 新 D，不是锁既有 D）| 否 |
| `cancel_change_notice` | 无前置锁 → flush 时取 D 的行锁 | 只**等**，不等回来（D 无反向需求方）|

⇒ **无环**。唯一新增等待方向 `cancel → D`，方向一致。

## 三、裁决

1. **锁 `Deliverable` 行**：新增 `build_deliverable_for_update_stmt(deliverable_id)`（走 `apply_row_lock`
   ⇒ `with_for_update()` + `populate_existing=True`）⇒ 闸读**锁定后**的行 ⇒ 闸与写**原子**。
   ⚠️ 「只重读不锁」不够：`cancel_change_notice` 无锁写 `sign_status=OBSOLETE` ⇒ 重读仍有窗口。
2. **锁序 D → V → 记录行**（父先子先）。
3. **归属校验并入加锁语句**：`build_version_for_update_stmt(version_id, deliverable_id)` 的 WHERE
   **同时**含 `deliverable_id` ⇒ ① 归属检查结构上**不可能**落锁窗口内 ② 不属主的版本行
   **根本不会被锁**（侧信道关闭）⇒ **TODO-233 闭**。
4. `sign_step` 用锁读替换 `get_or_404`（少一次读 + 刷新 identity map 副本）⇒ 404 错误码不变
   （`DELIVERABLE_NOT_FOUND` / `SIGN_STEP_NOT_FOUND`）⇒ **零 API 契约变更**。

## 四、测试

**默认车道**（扩 `tests/services/test_deliverable_sign_step_lock.py`）
- 方言级：`build_deliverable_for_update_stmt` 含 `FOR UPDATE` + 单独断言 `populate_existing`。
- 版本语句编译后 SQL **同时**含 `version_id` 与 `deliverable_id` 两个条件。
- 接线 spy：spy `deliverable_service.build_deliverable_for_update_stmt`（**消费方模块自己的**绑定名 · bug-2131）。
- **行为（陈旧读）**：同 session 预读 D → 另一事务把 D 改 APPROVED → `sign_step` 必须 **409
  `SIGN_STEP_NOT_IN_APPROVAL`**（修复前会放行 ⇒ **要做变异看它红**）。
- 行为（归属）：版本属于别的交付物 ⇒ 404。
- ⚠️ 既有三条断言要改（builder 多一个参数）。

**PG 车道**（新文件 `tests/services/test_deliverable_sign_step_pg.py`）
- **P1 机制**：连接 A 先 `SELECT … FOR UPDATE` 锁 D ⇒ 连接 B 调 `sign_step` ⇒ **阻塞**
  （`asyncio.wait_for` 超时即证明）⇒ A 提交 ⇒ B 继续。
- **P2 行为**：连接 A 签到 APPROVED；连接 B **先预读 D** 再调 `sign_step` ⇒ 必须 409。
- **P3 无侧信道**：连接 A 锁**别的交付物**的版本行 ⇒ 连接 B 用 (D1, V2) 调 `sign_step`
  ⇒ **不得阻塞**（立刻 404）⇒ 证明归属校验在锁之前。

## 五、行为变更（要登记）

- 两个签署者并发签**同一交付物** ⇒ 第二个从「都签成功（后者覆盖前者）」变成 **后者 409**。这是**期望的**修正。
- 并发 `cancel_change_notice` ⇒ 现在会被 `sign_step` 的 D 锁挡住（串行）⇒ 不会再签一张已作废的单。

## 六、收尾

闭 TODO-230 + TODO-233 · 登记 bug（`fix_commit` 7 位短 SHA）· QA 报告落
`.gstack/qa-reports/qa-report-pcs-backend-2026-12-07-todo-230.md` · **不 push**（待授权）。
无 ORM 变更 ⇒ 不滚 `schema_compact_orm.md`；无契约变更 ⇒ 不滚 `openapi-baseline.json`。

## 七、尚未解决的问题

1. **`cancel_change_notice` / `issue` / `create_version_row` 写 `sign_status` 仍不取 D 锁** ⇒
   它们靠 flush 时的行锁与 `sign_step` 串行 ⇒ **能防「签已作废的单」**，但防不住「先取消后又被 issue 成 PENDING
   而签署者读到 PENDING」这种**交错**（窗口极窄，本批不扩）。
2. **`issue()` 把 `sign_status` 置 PENDING 不锁 D** ⇒ 两个并发 `issue` 可能互相覆盖（**另一个独立条目**）。
3. **锁序只在本仓成立** ⇒ 跨服务/未来新加的加锁点必须遵守 **D → V → 记录行**，目前**没有文档/ADR 记录这条**
   ⇒ 本批只在代码 docstring + `cerebrum.md` 写一句，**不新建 ADR**（可议）。
4. **`records_actions._locked_select` 用 `primary_key[0]` 推主键**（TODO-232 的潜在缺陷）⇒ 本批不碰。
5. **PG 车道的并发用例依赖 `asyncio.wait_for` 超时判定阻塞** ⇒ 在极慢机器上可能假阳性 ⇒
   超时值取 2s（与既有 `test_advisory_lock_pg.py` 一致）。

## 八、落地补记（2026-12-07 · 实测）

- **① 判据 ① 被变异推翻过一次**：原判据只断「waiter 被挡住」⇒ ⇒ ⇒ **修复前也是绿的**
  （那时它卡在最后的 UPDATE 上）⇒ ⇒ ⇒ 改成读 `pg_locks` 断「被挡住时**还没碰过版本行**」
  ⇒ ⇒ ⇒ 两条变异（去 D 锁 / 去 `deliverable_id` 谓词）**都红**。
  ⚠️ `pg_stat_activity.query` 有 **1024 字节截断** ⇒ 长 SELECT 里看不到 `FOR UPDATE`
  ⇒ ⇒ ⇒ **不能拿它当判据**。
- **② PG 用例的 `ROOT` 算错一层**（`tests/services/` 比 `tests/api/v1/` 浅一级）
  ⇒ ⇒ ⇒ `alembic.ini` 找不到 ⇒ 报「No 'script_location' key」⇒ ⇒ ⇒ 用 `parents[2]`。
- **③ 通知表 `recipient_id` 有 FK 到 `users`** ⇒ ⇒ ⇒ 脚本里**必须先建真实 user 行**
  （随机 uuid 当 `created_by` ⇒ `ForeignKeyViolation`）。
- **④ PG 车道曾整体挂死**：卡在**既有的** `test_ws_delivers_notification_published_by_another_worker`
  （真 Redis · 无接收超时 · Redis DB 9 陈旧状态）⇒ ⇒ ⇒ **与本批无关**
  ⇒ ⇒ ⇒ 清掉 DB 9 后**整条车道 54 passed / 58.62s**。
