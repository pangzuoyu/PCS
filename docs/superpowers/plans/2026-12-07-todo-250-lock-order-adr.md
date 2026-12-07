# 批 F —— TODO-250（锁序落 ADR）+ 统一「已关闭」口径为 409

> 用户裁决（2026-12-07）：① 锁序**落 ADR**；② 「本来就已关闭」与「竞态窗口」**统一成 409**。

## 背景（批 E 之后）

批 E 把 `issue` / `cancel_change_notice` 都改成持 D 锁 ⇒ 锁点从 4 处变多，
**锁序 D → V → 记录行 / D → Seq** 目前只活在代码与 `.wolf/cerebrum.md` 里 ⇒ 未来新增加锁点
可能悄悄成环（TODO-250）。同时作废接口有**两个口径**：探针路径 404 / 竞态路径 409。

## 一、ADR-0053（新增 `docs/adr/0053-deliverable-lock-order.md`）

内容（**长期决策**，不是本批实现说明）：

1. **锁序**：父先子先 —— `Deliverable` → `DeliverableVersion` → 记录当前行；
   `Deliverable` → `DocNoSequence`（取号）。
2. **铁律 C-1**：`with_for_update()` 必须同时带 `.execution_options(populate_existing=True)`
   ⇒ 唯一合法入口 = `app/db/locking.py::apply_row_lock`（**架构棘轮** `test_no_hand_rolled_for_update.py`）。
3. **「探针 → 判 → 写同一行」**：判据行必须**自己**被锁 + **锁后重判**
   ⇒ 只加锁不重判 = 白锁；只重读不加锁 = 窗口还在。
4. **共享写者不得内部加锁**（`create_version_row`）⇒ 它的安全性由**调用方集合**保证 ⇒ 棘轮钉住。
5. **新增锁点必须按此序** ⇒ 提交前须量死锁面（列全仓锁点 + 算新增边 + 证明无环）。

⇒ 同时把 `docs/adr/README.md` 索引补一行（审计口径 #1「索引覆盖」）。

## 二、统一口径 409（后端）

`cancel_change_notice` 现在的两条路径：

| 情形 | 现在 | 改成 |
|---|---|---|
| 该记录**从来没有任何**变更单 | 404 `CHANGE_NOTICE_NOT_FOUND` | **不变**（404） |
| 有变更单但**已关闭**（APPROVED / OBSOLETE） | 404（探针路径）| **409 `CHANGE_NOTICE_ALREADY_CLOSED`** |
| 竞态窗口（探针说开着、锁定后被关掉）| 409 | 不变 |

做法：探针返回 None 时，**再查一次「已关闭的变更单」**
（`_find_closed_notice_for_record` ⇒ 同 join + `sign_status IN (APPROVED, OBSOLETE)`
+ `ORDER BY created_at DESC LIMIT 1`）⇒ 找到 ⇒ 409（带 doc_no）⇒ 找不到 ⇒ 404。

⚠️ 探针**不加锁**、这次补查也**不加锁** ⇒ 它只是**诊断**（本次作废**不生效**）⇒ 无写 ⇒ 无交错风险。
⚠️ 边界：**已关闭的旧单** + **并发新建的开着单** ⇒ 本次返 409（保守，安全）⇒ 用户重试即可。

## 三、前端 mock 跟随

`pcs-frontend/src/mocks/changeNotices.ts` 的 cancel handler：现在「作废过」与「从来没有」都返 404
⇒ 与后端不同形 ⇒ 改：作废时把该键记进 `closedNotices` ⇒ 再 cancel 返 **409
`CHANGE_NOTICE_ALREADY_CLOSED`**；从来没有的仍 404。
⚠️ 前端页面只 `extractPcsError` 展示文案 ⇒ **不按 404/409 分支** ⇒ 无页面改动。

## 四、测试

- 后端默认车道（`tests/services/`）：404（从来没有）· 409（已关闭的旧单）· 既有 happy path 不回归。
- 前端：mock handler 的两例（已关闭 → 409；从来没有 → 404）。
- **契约零变化**（两个错误码都已注册 ⇒ OpenAPI schema 不变 ⇒ 不滚 baseline）。

## 五、台账

闭 **TODO-250**；登记新增（若有）。

## 六、验证（车道逐条列名 + 跑没跑 + 多少 passed）

默认 · pcs_test · PG · E2E · 视觉 · 前端 typecheck/lint/test · ruff · SAST · 裸字段 ·
OpenAPI `--check-baseline` · 迁移幂等 · 文档闸 + 台账闸 · 模块依赖 · 告警规则 · 镜像扫描。
⇒ QA 报告落 `.gstack/qa-reports/` ⇒ **不 push**（等授权）。

## 尚未解决的问题

1. **「统一成 409」的解释**：本批统一的是「**有单但已关闭**」这条路径 ⇒ 与「竞态窗口」同为 409；
   「**从来没有任何单**」仍 404（否则失去「不存在」语义，且 `CHANGE_NOTICE_NOT_FOUND` 会变成死码）。
2. **ADR-0053 只写「本仓成立」的锁序** ⇒ 未来若引入异步任务/队列消费者持锁 ⇒ 需修订本 ADR。
3. **ADR 之外的执行手段**：本仓已有**架构棘轮**（`test_no_hand_rolled_for_update.py` + 批 E 的
   `test_deliverable_sign_status_writes.py`）⇒ ADR 是**说明**，棘轮才是**强制** ⇒ 二者可能漂移
   ⇒ 是否要写「ADR 条目 ↔ 棘轮」双向引用？本批**不做**。
4. **已关闭的旧单 + 并发新建单 ⇒ 返 409** 这条边界未写进 OpenAPI 描述（端点无 per-status 描述）⇒ 不做。
