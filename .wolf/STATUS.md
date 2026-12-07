# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-07（第 80 轮 · **批 G = TODO-254**
> **用户裁决**：① 字母 rev **可重复**（可出现 A1、A2）⇒ ⇒ ⇒ **整串**唯一约束会误伤 ⇒ ⇒ ⇒ 落**部分唯一索引**
> · ② 依据 **REF-STD-0038《Revision Sequence Standard》**（Reference Organization · 仓库首次引用））
> ⇒ 台账还开 **62** 条 · ⚠️ 批 D + 批 E + 批 F + 批 G **未 push**（等授权）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 80 轮 · 批 G · 2026-12-07 · ⚠️ **未 push**）—— TODO-254「`deliverable_versions` 的 rev 唯一性下沉到 DB」

| 任务 | 落地 |
|---|---|
| **⛔ 条目的前提被实测推翻** | 条目写「加 `(deliverable_id, rev)` 唯一约束」⇒ **整串** ⇒ ⇒ ⇒ **会误伤合法业务** ⇒ ⇒ ⇒ 落**部分唯一索引**（只约束「rev **整串**是纯数字」）⇒ 依据**两条独立理由**：① **用户裁决**「字母 rev 可重复（A1、A2）」· ② **外部标准 REF-STD-0038**（Reference Organization · **仓库首次引用**）：「numerical revisions for finalized versions」+ as-built 的 rev = 「**One numerical rev higher than last**」⇒ 数字 rev 唯一是**标准自己的不变量**；且「At Rev 0 … revisions A, B, C are **deleted from the revision history**」⇒ 删掉 A 后**可以再发一个新 A** ⇒ **绝不能**整串约束 ⇒ 闭 TODO 时**改写 What**（原文逐字进归档）|
| **① 迁移 `p10_010`** | `revision = p10_010` · `down_revision = p10_009` ⇒ **先查重 ⇒ 响亮失败**（照抄 `p9_008` 的 `RAISE EXCEPTION` ⇒ **不许静默删业务数据**）⇒ 再 `CREATE UNIQUE INDEX IF NOT EXISTS uq_deliverable_versions_numeric_rev ON deliverable_versions (deliverable_id, rev) WHERE rev ~ '^[0-9]+$'`（幂等）· `downgrade()` = `DROP INDEX IF EXISTS` · docstring 引标准 + 推论（「若将来 trim 历史，**绝不能删数字 rev**」）|
| **② ORM 同批改**（漂移盲区 bug-137）| `DeliverableVersion.__table_args__` 加 `Index(..., unique=True, postgresql_where=text("rev ~ '^[0-9]+$'"), sqlite_where=text("rev <> '' AND rev NOT GLOB '*[^0-9]*'"))` ⇒ ⚠️ **必须同时给 `sqlite_where`**（照抄 `report_styles` 教训：只写 `postgresql_where` ⇒ SQLite 上生成**无谓词**唯一索引 ⇒ 单测库比真库**严** ⇒ 「测试红、生产绿」假故障）⇒ ⚠️ SQLite 谓词**不能**用 `GLOB '[0-9]*'`（会把 `1abc` 当数字版 ⇒ 与 PG 不等价）|
| **③ 三库迁移 + 守门** | `pcs` / `pcs_test@5433` / `pcs_pgtest@5433` **各独立进程** `alembic upgrade head` + **`alembic check` RC=0**（退出码 **255** 不是 1）⇒ ⇒ ⇒ **「带谓词的部分索引」`alembic check` 比得出来**（计划里那条疑问**已销**）⇒ ⇒ ⇒ 且**直查库**确认 revision = `p10_010` + 索引带谓词（真库定义：`WHERE ((rev)::text ~ '^[0-9]+$'::text)`）⇒ ⚠️ 三库 `deliverable_versions` **各 0 行** ⇒ 升级路径撞不到「查重失败」分支 |
| **④ 测试 +16 例** | `tests/alembic/test_p10_010_numeric_rev_unique.py`（**11** · ORM/迁移一致性）· `tests/services/test_deliverable_versions_numeric_rev_unique.py`（**4** · 运行时 · SQLite：数字 rev 重复**拒** · 字母重复**允** · 跨交付物**允** · 复合 `0A`/`AR` **重复也允**）· `tests/services/test_deliverable_versions_numeric_rev_unique_pg.py`（**1** · **真 PG**：数字重复**拒** · 字母/复合/跨交付物**允** · **两连接并发恰一个成功** + 直查 `pg_indexes` 验索引带谓词）|
| **⑤ 变异自证**（**三条**）| 去 `sqlite_where` ⇒ **RF-2 红**（+ 2 条 ORM 断言红）· 谓词放宽成 `^[0-9]` ⇒ **RF-4 红** · **迁移的 PG 谓词**放宽成 `^[0-9]` ⇒ **PG 车道红**（失败点正是 `COMPOSITE_0A_2ND` 不是 OK）⇒ ⇒ ⇒ **真 PG 用例对 PG 谓词确有鉴别力** ⇒ ⇒ ⇒ ⚠️ RF-4 的鉴别力是**自证出来的**：原写法「`0A` 与 `0` 共存」测不出谓词形状（唯一性列是 `(deliverable_id, rev)` ⇒ rev 不同本来就不撞）⇒ ⇒ ⇒ 必须**重复同一个 `0A`** ⇒ ⇒ ⇒ 还原后 `diff` **逐字一致**（树未被污染）|
| **闸门（车道逐条列名）** | 默认 **6485 passed / 205 skipped / 8 deselected / 1 xfailed**（770.99 s · 批 F 6470/204 ⇒ **+15 / +1 skipped** = 本批新增的 15 条默认车道用例 + 1 个 `pg` 标记文件）· **pcs_test 103 passed**（38.67 s）· PG **56 passed**（68 s · 批 F 55 ⇒ **+1**）· E2E **40 passed**（17.68 s）· 视觉 **4 passed**（5.29 s）· 前端 typecheck 0 · lint 0 · **vitest 1188 passed**（135 文件 · **本批零前端改动**）· ruff 0 · SAST 0 · 裸字段 **42 ≤ 71** · OpenAPI `--check-baseline` **无漂移** · 迁移幂等 0 violations / **149**（批 F 148 ⇒ +1）· 文档闸 + 台账闸 RC=0（**还开 62 / 已闭 169**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **⚠️ PG 车道第一次跑是红的** | `1 failed, 55 passed` ⇒ 失败在**最后一步**直查 `pg_indexes`（它是**全库视图** ⇒ `public` + 隔离 schema 各一份 ⇒ `MultipleResultsFound`）⇒ 修法 = 加 `schemaname = current_schema()` ⇒ 重跑 **56 passed** ⇒ ⇒ ⇒ **业务断言第一次就全过了** ⇒ 第一次红的是**取数方式**，不是**约束本身** |
| **⚠️ PG 车道还挂死过一次** | 还原后重跑 ⇒ **零输出挂死 > 10 分钟**（进程停在 `futex_do_wait` · 41 线程 · **无子进程** ⇒ `pg_stat_activity` 只有一条 **idle** 连接 ⇒ **不是 DB 锁** ⇒ 挂点在 Python 侧 ⇒ **TODO-251** 的老面孔（ws 用例无接收超时 + Redis 抖动））⇒ **杀掉重跑 ⇒ 68 s 绿** ⇒ ⇒ ⇒ 与本批代码**无关**（同代码前两次绿、变异那次红）⇒ ⇒ ⇒ 但记住：**「挂死」与「红」长得不一样** ⇒ 绿灯前**看摘要行** |
| **闭 TODO-254 + 登记 3 条** | TODO-254 闭（What **改写**）⇒ **TODO-255**（无字母版 A/B/C 产出者）· **TODO-256**（无 X=Void 版本产出）· **TODO-257**（REF-STD-038 **全文**差距未系统对齐）⇒ 台账 **60/168 → 62/169** · 归档正文逐字保留 |

**更早**：第 79 轮批 F = **TODO-250** · 第 78 轮批 E = **TODO-248 + TODO-249** · 第 77 轮批 D = **TODO-230 + TODO-233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## ✅ Done（第 79 轮 · 批 F · 2026-12-07 · ⚠️ **未 push**）—— TODO-250「锁序落 ADR」+「口径统一成 409」

| 任务 | 落地 |
|---|---|
| **用户裁决** | ① 锁序**落 ADR**（不是只留 docstring）· ② 「**本来就已关闭**」与「**竞态窗口**」**统一成 409** |
| **① 新建 ADR-0053**（`docs/adr/0053-deliverable-row-lock-order.md`）| **D1 锁序 = 父先子先**（`Deliverable → DeliverableVersion → 记录当前行`；`Deliverable → DocNoSequence`）+ **无环的证明义务**（新增加锁点必须列新增的边）· **D2 铁律 C-1**（`with_for_update` 必须带 `populate_existing` ⇒ 唯一入口 `app/db/locking.py::apply_row_lock` ⇒ 强制手段 = 棘轮 `test_no_hand_rolled_for_update.py`）· **D3「探针 → 判 → 写同一行」必须锁后重判**（只加锁不重判 = 白锁 · 只重读不加锁 = 窗口还在 · **共享写者不得内部加锁**）· **D4 写点集合显式登记** ⇒ 含「被否决的替代方案」+「强制手段 ↔ 说明（漂移风险）」两段 ⇒ `docs/adr/README.md` 索引 +1 行 · 审计表 +第 9 行 · 份数 **40 → 41** |
| **② 口径统一成 409**（bug-2295 · 中）| `cancel_change_notice` 探针说「没有开着的单」时：**再查一次已关闭的单**（新增 `_find_closed_notice_for_record` ⇒ 同 join + `sign_status IN (APPROVED, OBSOLETE)` + `ORDER BY created_at DESC LIMIT 1` ⇒ **只做诊断、不写** ⇒ 无交错风险）⇒ **已关闭 ⇒ 409 `CHANGE_NOTICE_ALREADY_CLOSED`**（与竞态窗口**同一个码**）⇒ **从来没有 ⇒ 仍 404**（真·不存在 ⇒ 不砍）⇒ ⇒ ⇒ **契约零变化**（两码早已注册 ⇒ OpenAPI schema 不变 ⇒ 不滚 baseline）|
| **③ 前端 mock 跟随** | `src/mocks/changeNotices.ts` 新增 `closedNotices` 表 ⇒ 已作废的单再 cancel 返 **409**；新单**取代**旧单时清标记 ⇒ 与后端「只认当前开着的单」同形 ⇒ ⚠️ 页面只 `extractPcsError` 展示文案 ⇒ **不按 404/409 分支** ⇒ **无页面改动** |
| **④ 测试** | 后端 **+4 例**（404 从来没有 · 409 已关闭（APPROVED/OBSOLETE 两参）· 409 且**状态不变** · **旧单已关闭 + 新单开着 ⇒ 仍能作废新单**（防「补查旧单」误伤））· 前端 **+3 例**（RF-1 已作废再 cancel ⇒ 409 · RF-2 从来没有 ⇒ 404 · RF-3 新单取代旧单 ⇒ 可再次作废）⇒ **变异自证**：后端 409→404 ⇒ **2 例红** · 前端码改错 ⇒ **RF-1 红** ⇒ 还原后全绿 |
| **闸门（车道逐条列名）** | 默认 **6470 passed / 204 skipped / 8 deselected / 1 xfailed**（827.42 s · 批 E 6466 ⇒ **+4**）· **pcs_test 103 passed**（27.79 s）· PG **55 passed**（63.53 s）· E2E **40 passed**（17.96 s）· 视觉 **4 passed**（5.18 s）· 前端 typecheck 0 · lint 0 · **vitest 1188 passed**（135 文件 · 批 E 134/1185 ⇒ +1/+3）· ruff 0 · SAST 0 · 裸字段 **42 ≤ 71** · OpenAPI `--check-baseline` **无漂移** · 迁移幂等 0 violations / 148 · 文档闸 + 台账闸 RC=0（**还开 60 / 已闭 168**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **闭 TODO-250** | 正文搬进 `docs/archives/TODOS-closed.md` + 索引行 · 台账 **60 / 168** ⇒ 台账闸绿 |

**更早**：第 78 轮批 E = **TODO-248 + TODO-249** · 第 77 轮批 D = **TODO-230 + TODO-233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## ✅ Done（第 78 轮 · 批 E · 2026-12-07 · ⚠️ **未 push**）—— TODO-248 + TODO-249「写 `sign_status` 的路径不取 D 锁」

| 任务 | 落地 |
|---|---|
| **⛔ 先量写点与锁点** | 全仓 `sign_status` **赋值点 = 3 个**（`sign_step` / `issue` / `cancel_change_notice`）· 加锁点 = 4 处（`Stream` · 记录行 · `DeliverableVersion`+`Deliverable` · `DocNoSequence`）⇒ ⇒ ⇒ 本批新增的边 **D → Seq**（`issue` 取号）与 **D** ⇒ ⇒ ⇒ 全仓**无**「先取号再锁已存在交付物」的路径 ⇒ ⇒ ⇒ **不成环** |
| **① bug-2294（高）** | `issue()` 用 `get_or_404`（`db.get`）⇒ 放进 **identity map** 的副本**从不被重查** + `deliverables` 行**不取任何锁** ⇒ ⇒ ⇒ 幂等探针 / `_next_rev` / `sign_status = PENDING` **各看各的快照** ⇒ ⇒ ⇒ 两个并发 `issue` **都过幂等闸** ⇒ ⇒ ⇒ **同 rev 的两行版本**（`deliverable_versions` **无** `(deliverable_id, rev)` 唯一约束 ⇒ 不报错）⇒ **修**：改走 `build_deliverable_for_update_stmt`（`FOR UPDATE` + `populate_existing`）⇒ 三处在**同一锁窗口**内 ⇒ 第二个等第一个提交 ⇒ 醒来重读 ⇒ 幂等闸命中 ⇒ **409 `DELIVERABLE_ALREADY_ISSUED`** ⇒ **错误码与文案与原 `get_or_404` 逐字相同 ⇒ 零契约变更** |
| **② bug-2293（高）** | `cancel_change_notice` 的**探针不加锁** ⇒ ⇒ ⇒ 「探针说开着」与「写 OBSOLETE」之间**有窗口** ⇒ ⇒ ⇒ 窗口内 `sign_step`（批 D 已持 D 锁）签成 **APPROVED** ⇒ ⇒ ⇒ 本处的 flush 把 APPROVED **覆盖**成 OBSOLETE ⇒ ⇒ ⇒ **已批准的变更单显示成「已作废」**（记录早已被 `close_on_approved` 关成 CHECKED ⇒ 单与记录对不上）⇒ **修**：探针之后按 id **加锁读** + **锁后重判** ⇒ 不在 DRAFT/PENDING ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**（⚠️ 这个码此前**只在 docstring 里承诺过、从未被 raise 过**）⇒ **探针路径 404 口径不变 ⇒ 契约零变化** |
| **③ 架构棘轮（真产出）** | `tests/architecture/test_deliverable_sign_status_writes.py`（AST 扫 `app/`）⇒ **R1** 写 `sign_status` 的**赋值点集合** == 已登记 3 个函数 · **R2** `sign_step`/`issue`/`cancel_change_notice` **必须**调 `build_deliverable_for_update_stmt` · **R3** `create_version_row` 的**调用方集合**（`issue` 持锁 · `create_change_notice` 写**本事务新建**的行）⇒ ⇒ ⇒ 「**写 `sign_status` 要么持 D 锁，要么写本事务新建的行**」由**结构**保证，不是约定 ⇒ **三条各带负控**（合成违例喂扫描器 ⇒ 断言它**确实**报出来 ⇒ 灵敏度是**被测出来的**）|
| **④ 不动 `create_version_row`** | 它是 `create_change_notice` 的公共件 ⇒ **加锁会把新行刷新掉** ⇒ ⇒ ⇒ 安全性改由 **R3** 钉住（共享写者**不得**内部加锁）|
| **⑤ 测试** | 默认车道 **+13 例**（6 服务：2 接线 spy（消费方绑定名 · bug-2131）· 2 happy path · 1 `issue` 陈旧读守卫（409）· 1 `cancel` 竞态守卫（409 且最终状态**仍为 APPROVED**）· 7 棘轮含 3 负控 + 1 `RecordSignStatus9` 非回归）· **PG 车道新文件**（真库 · 隔离 schema · **两个连接**）⇒ 六条判据（`ISSUE_RESULTS` / `ISSUE_VERSIONS` / `CANCEL_RESULTS` / `CANCEL_FINAL` / `RACE` / `RACE_FINAL`）|
| **⑥ 变异自证**（**断言 ≠ 机制被证**）| 去 `issue` 的 D 锁 ⇒ 默认 **2 failed** + **PG 红**（`ISSUE_RESULTS: OK:1,OK:2` ⇒ **两个并发 issue 都成功**）· 去 `cancel` 的「加锁 + 锁后重判」⇒ 默认红 + **PG 红**（`CANCEL_RESULTS: OK,OK`）· ⚠️ **第三轮变异暴露判据本身的洞**（RACE 断言排在最后 ⇒ 前面挂了就看不到核心现象）⇒ 把 RACE 断言**临时提到最前**单验 ⇒ 实测 **`RACE: VOIDED` / `RACE_FINAL: OBSOLETE`** ⇒ ⇒ ⇒ **APPROVED 确实被覆盖成 OBSOLETE**（TODO-248 的要害）⇒ ⇒ ⇒ 全部变异已**还原**（源文件逐字一致 ⇒ 还原后复跑 1 passed）|
| **闸门（车道逐条列名）** | 默认 **6466 passed / 204 skipped / 8 deselected / 1 xfailed**（841.26 s · 批 D 6453 ⇒ **+13** 本批新用例，**+1 skipped** = 本批新增的 `pg` 标记用例）· **pcs_test 103 passed**（29.23 s）· PG **55 passed**（63.78 s · 批 D 54 ⇒ **+1**）· E2E **40 passed**（17.83 s）· 视觉 **4 passed**（5.28 s）· 前端 typecheck 0 · lint 0 · **vitest 1185 passed**（134 文件）· ruff 0 · SAST 0 · 裸字段 **42 ≤ 71** · OpenAPI `--check-baseline` RC=0 · 迁移幂等 0 violations / 148 · 文档闸 + 台账闸 RC=0（**还开 61 / 已闭 167**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **登记 3 条** | **TODO-252** 🟡 `issue()` 可把 **APPROVED 降回 PENDING**（换 `version_purpose` 即绕过幂等闸 ⇒ **单请求内的逻辑洞，不是竞态**）· **TODO-253** 🟡 `close_on_approved` 读**记录行不加锁** ⇒ 记录状态闸读陈旧行 · **TODO-254** 🟡 `deliverable_versions` **无** `(deliverable_id, rev)` 唯一约束 ⇒ DB 层无兜底 |

**更早**：第 77 轮批 D = **TODO-230 + TODO-233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## ✅ Done（第 77 轮 · 批 D · 2026-12-07 · ⚠️ **未 push**）—— TODO-230 + TODO-233「`sign_step` 的闸读陈旧行 / 先锁后查归属」

| 任务 | 落地 |
|---|---|
| **⛔ 先量死锁面** | 列全仓 4 处加锁点（`Stream` / 记录型当前行 / `DeliverableVersion` / `DocNoSequence`）⇒ ⇒ ⇒ **今天没有任何路径锁 `Deliverable` 行** ⇒ ⇒ ⇒ 本次是**新边**不是反转既有边 ⇒ ⇒ ⇒ **无环** · 确立锁序 **D → V → 记录行**（父先子先）|
| **① bug-2291（高）** | `sign_step` 的闸 `sign_status != PENDING` 读的是 `get_or_404`（`db.get`）放进 **identity map** 的**陈旧副本** ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从未被加锁** ⇒ ⇒ ⇒ **闸与写之间无原子性** ⇒ ⇒ ⇒ 并发下可在**已被退回/已批准**的单上继续签署 ⇒ **修**：新增 `build_deliverable_for_update_stmt`（走 `apply_row_lock` ⇒ `FOR UPDATE` + `populate_existing=True`）⇒ `sign_step` 用**持锁读**替换 `get_or_404` ⇒ ⚠️ **只重读不锁不够**（`cancel_change_notice` 无锁写 `OBSOLETE`）⇒ **错误码全不变 ⇒ 零契约变更** |
| **② bug-2292（中）** | `sign_step` **先锁 V 再判归属** ⇒ 归属校验落在**锁窗口内** ⇒ 与 `stream_batch_service.py:258` 修过的**锁序侧信道**同形（bug-2148）⇒ **修**：`build_version_for_update_stmt(version_id, deliverable_id)` 的 WHERE **同时**含两个条件 ⇒ 归属校验**结构上**不可能落在锁窗口后 ⇒ 不属主的版本行**根本不会被锁** |
| **③ 测试** | 默认车道 **+6 例**（方言级 `FOR UPDATE` · **单独**断言 `populate_existing` · 接线 spy（消费方绑定名 · bug-2131）· **陈旧读行为守卫** ⇒ 409 · 归属 ⇒ 404 且零写入）· **PG 车道新文件** `tests/services/test_deliverable_sign_step_pg.py`（真库 · 隔离 schema · 三交付物各管一件事）⇒ 四条判据（`BLOCKED` / `SECOND_SIGNER` / `SIGS` / `FOREIGN_VERSION`）|
| **④ 变异自证** | 去 D 锁 ⇒ 默认车道 **2 failed** + PG 红 · 去 `deliverable_id` 谓词 ⇒ PG 红 · ⚠️ **第一轮变异暴露判据本身的洞**（只断「被挡住」⇒ 修复前也绿 ⇒ 它卡在最后的 UPDATE 上）⇒ 改成读 `pg_locks` 断「被挡住时**还没碰过版本行**」⇒ ⚠️ `pg_stat_activity.query` 有 **1024 字节截断** ⇒ 长 SELECT 里看不到 `FOR UPDATE` ⇒ **不能拿它当判据** |
| **闸门（车道逐条列名）** | 默认 **6453 passed / 203 skipped / 8 deselected / 1 xfailed**（755 s）· **pcs_test 103 passed**（26 s）· PG **54 passed**（58.62 s）· E2E **40 passed**（17 s）· 视觉 **4 passed**（5 s）· 前端 typecheck 0 · lint 0 · **vitest 1185 passed**（134 文件）· ruff 0 · SAST 0 · 裸字段 42 ≤ 71 · OpenAPI `--check-baseline` RC=0 · 迁移幂等 0 violations / 148 · 文档闸 + 台账闸 RC=0（**还开 60 / 已闭 165**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 |
| **登记 4 条** | **TODO-248** 🟡 `cancel_change_notice`/`issue`/`create_version_row` 写 `sign_status` 仍不取 D 锁 ⇒ 交错窗口 · **TODO-249** 🟡 `issue()` 置 PENDING 不锁 D ⇒ 并发 `issue` 可能互相覆盖 · **TODO-250** 🟢 锁序只在本仓成立 ⇒ 无 ADR ⇒ 未来新增加锁点可能成环 · **TODO-251** 🟡 PG 车道的 ws 用例**无接收超时** ⇒ Redis 抖动 ⇒ **整条车道挂死**（实测 16 分钟零输出 · **与本批无关**）|

**更早**：第 76 轮批 C = **TODO-035**（PRO/II 物流校验 22 条）· 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## ✅ Done（第 76 轮 · 批 C · 2026-12-07 · ✅ 已 push）—— TODO-035「物流校验 22 条」

| 任务 | 落地 |
|---|---|
| **⛔ 前提被推翻** | 条目点名的「饱和蒸汽压 / 临界压缩因子 / Cv 边界 / 热力学一致性」**不属于这 22 条**（22 条 = spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08）⇒ 且旧实现**只有 4 条 PRX** ⇒ ⇒ ⇒ 本批不是「补 18 条」，而是**先把 4 条修对** |
| **① 修好 4 条假交叉**（核心）| **bug-2289（高）** 4 条 PRX 规则读的「out 侧」**实为 inp 侧**（`parse_proii_files()` 的合并结果里 `out.components/unit_ops/streams` 全是 inp 侧）⇒ ⇒ ⇒ 「两侧一致」= 自己跟自己比 ⇒ **零校验力** ⇒ 规则层搬进新模块，out 侧一律从**只解析 `.out`** 的 `parse_proii_out_sections()` 取 |
| **② 修好真实文件导不进来** | **bug-2287（高）** `parse_proii_files()` 硬要求 banner ⇒ 真实 `.out` 首行是 ASCII logo ⇒ ValueError ⇒ preview 422 ⇒ 改为按**特征段**容错 · **bug-2288（高）** `.out` 的 COMPONENT DATA **永远 0 行**（目录页里就有该段 ⇒ 旧实现永远停在目录页）⇒ 改为「取行数最多的那段」⇒ dmc.out 实测 14 行 · **bug-2290（中）** `.out` 的 INDEX 页里也有 `UNIT n,'UID'` ⇒ 单元清单多出假单元（E02~E08 被误标 HCURVE）⇒ 只认**裸行** |
| **③ 扩展点（用户裁决）** | **模块级规则元组** `PROII_RULES`（`app/services/proii_rules.py` · 22 条）· ctx 一次装 `inp_text` / `out_text` / `parsed` / `out_sections` ⇒ 「要两个输入」「要原文」的规则不必特设形状 · `resolve_proii_import` 签名扩成 `(parsed, *, inp_text, out_text, out_sections)` |
| **④ 破循环依赖** | 新增 `app/services/conflict_types.py`（Conflict / ConflictLevel / ConflictReport）⇒ `conflict_types` ← `conflict_resolver` ← `proii_rules` **单向** ⇒ `conflict_resolver` **原样再导出** ⇒ 既有调用方**不用改 import**、`isinstance` 照旧成立 |
| **⑤ parser 补 out 侧** | 新增三张表 `mass_balance` / `unit_summary_index` / `stream_summary` · banner 容错 · 修好 `component_data` · `CSTR` 进单元正则 ⇒ 真实样本：58 uid（52+6 HCURVE）· 92 streams · 4 条 mass balance |
| **⑥ 接线** | `preview_proii` 真正调用 ⇒ 并入既有 `conflict_report`（桶是 `dict[str, Any]`）⇒ **零 OpenAPI 变更** · ⚠️ **只接预览**（`commit_proii` 不拒 BLOCK ⇒ **TODO-245**）|
| **⑦ 测试 52 例**（10 → 52）| 22 条各**一正一负真断言**（删掉 8 条 `hasattr` **自跳**的假用例 ⇒ ⇒ ⇒ 4 条既有规则**第一次被真正测过**）· 棘轮「22 个 rule_id 全在册且各被命中」· 真实样本冒烟 · 接线断言 · 合并统计 |
| **⑧ 自查修掉** | `_merge_reports` 的 `stats.update()` 会让**后一份覆盖前一份** ⇒ 合并后统计**说谎** ⇒ 改为按合并后的桶重算 · PR-V07 的「加和 ≈ 1.0」在 PRO/II 里是 **100**（百分数）|
| **⑨ 文档修正** | close-report 的**三处假闭环声明**已改 · AUDIT-V2 加更正块（PRX-V05 是 **ERROR** 不是 WARN）· TODOS.md 闭 TODO-035 + 开 TODO-245/246/247 · 归档正文 |
| **闸门（车道逐条列名）** | 默认 **6447 passed / 202 skipped / 8 deselected / 1 xfailed**（760.51 s · 比批 B 多 **42**）· **pcs_test 103 passed**（26.67 s）· PG **53 passed**（52.92 s）· E2E **40 passed**（18.14 s）· 视觉 **4 passed**（5.21 s）· 前端 typecheck 0 · lint 0 · **vitest 1185 passed**（134 文件）· Playwright mock **23 passed** · **真后端 9 passed** · ruff 0 · SAST 0 · 裸字段 **71 = 基线** · OpenAPI `--check-baseline` **RC=0** · 迁移幂等 **0 violations / 148** · 文档闸 + 台账闸 RC=0（**还开 58 / 已闭 163**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **顺手补了批 B 的漏** | `pcs_test@:5432` 停在 `p10_008`（批 B 只核了 `:5433` 的那个 ⇒ **有两个不同的 `pcs_test`**）⇒ 本批 `upgrade head` 补齐 ⇒ 四库**各起独立进程** `alembic check` **RC=0** + **直查库**确认 revision 与目标列 |
| **登记 3 条** | **TODO-245** 🟡 `commit_proii` 不拒 BLOCK · **TODO-246** 🟡 `block_on_error` 是 no-op / `unit_id` 从不填充 / `_StreamLike` 死代码 · **TODO-247** 🟡 `.inp` **压力单位歧义**（parser 假定 kPa · 真实 `DIMENSION METRIC` 是 kg/cm² ⇒ 存库的 `pressure_pa` 大 100 倍）|

**更早**：第 75 轮批 B = **TODO-034**（Excel 模板版本管理）· 批 A = **TODO-014**（设备「同步中」标记）· 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO-252/253**（批 E 遗留）⇒ ⇒ ⇒ 252 = `issue` 可把 **APPROVED 降回 PENDING**（**单请求内的逻辑洞**）· 253 = `close_on_approved` 读**记录行不加锁**（⇒ ADR-0053 **明写本路径未合规**）⇒ ⇒ ⇒ 建议**先 252，再 253 单独批**。
2. ⏭ **TODO-255/256/257**（批 G 新开 · **全是产品裁决**，不是工程任务）⇒ ⇒ ⇒ 255 = 要不要补**字母版**（A/B/C）产出者（现在 `current_rev` 的注释写着「A/B/0/1/AS-BUILT/X」但**只可能落到数字** ⇒ 词表骗人）· 256 = 「作废」要不要产生一版 **X**（现在只是 `sign_status=OBSOLETE` 这个**状态**，不是一版文档）· 257 = REF-STD-0038 **全文**对齐（签署要求矩阵 / Rev 0 删历史 / 复核人角色）⇒ ⇒ ⇒ ⚠️ **不要在工程批里顺手对齐**。
3. ⏭ **TODO-245/246/247**（批 C 新开）⇒ ⇒ ⇒ 若要**一次做完 245+246**（契约债）需**用户裁决**：PRO/II 导入**只提示不拦截**，还是 commit 时**拒 BLOCK**？
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ **须经用户批准**才能执行）
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
6. ⚠️ **推送**：**批 A + 批 B + 批 C 已 push**（`origin/main` = `b14fb69e`）⇒ ⇒ ⇒ **批 D（`bb5d250` · `576bcf3c` · `4d967cd1`）+ 批 E（`9ffb7e9` · `df220776`）+ 批 F（`a4232b6` + `16fb06e6`）+ 批 G（2 个 commit）未 push** ⇒ ⇒ ⇒ **需用户授权**才推
7. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改 ORM 列 / 改契约**时）：`pcs-backend/docs/schema_compact_orm.md`
   （`cd pcs-backend && uv run python scripts/gen_compact_orm.py`）· `pcs-backend/docs/openapi-baseline.json`
   （`gate_08` 会重生成 `openapi.json` + 前端类型 ⇒ 再 `cp` 覆盖 baseline）—— ⚠️ **批 G 只滚了前者**（ORM 变了）· 契约零变化 ⇒ **不滚** baseline
8. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记）⇒ ⇒ ⇒ 改锁点时**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR-0053 ⇒ ⇒ ⇒ **队列消费者 / 定时任务持锁 ⇒ 须修订 ADR-0053**

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（**每条都得单独跑**，`pg`/`e2e`/`pcs_test` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **有两个不同的 `pcs_test`**：`:5432/pcs_test`（与开发库 `pcs` 同实例）· `:5433/pcs_test`（**车道库**）
  ⇒ ⇒ ⇒ 核迁移时**说清是哪个**，否则「三库都核过了」可能是**假证据**。
- ⚠️ **改了 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ ⇒ ⇒ 中途改文件 ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（本批已因此重跑一次）。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根会收集到 `rdkit/.../side_by_side_images.py` ⇒ import 时 `parse_args()` ⇒ argparse **SystemExit** ⇒ **574 errors + INTERNALERROR**）⇒ ⇒ ⇒ `check_openapi_payload_coverage.py` 同理（`No module named 'app'`）⇒ ⚠️ **那个脚本退出码是 0 ⇒ 别用退出码判它成功**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ ⇒ ⇒ 每条棘轮都要**做一次变异**看它**红**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**
  （本批：TODO-035 写「补 22 条」，真缺陷是**4 条既有规则读错了侧**）。
- ⚠️ **闸要读「锁定后」的行 ⇒ ⇒ ⇒ 判据所在的表必须**自己**被锁**（批 D · bug-2291）⇒ ⇒ ⇒ 「加了锁」≠「闸读的是锁住的那行」。
- ⚠️ **「探针 → 判 → 写同一行」的路径 ⇒ ⇒ ⇒ 判据行必须**自己**被锁 + **锁后重判**（批 E · bug-2293/2294）⇒ ⇒ ⇒ **只加锁不重判 = 白锁** · **只重读不加锁 = 窗口还在** ⇒ ⇒ ⇒ **写点集合要钉成结构**（AST 棘轮：赋值点集合 · 持锁点集合 · 共享写者调用方集合）⇒ ⇒ ⇒ 共享写者**不得**内部加锁（会把新建行刷新掉）。
- ⚠️ **同一件事的多个结局 ⇒ 必须同一个错误码**（批 F · 用户裁决）⇒ ⇒ ⇒ 「本来就已关闭」与「撞上竞态窗口」⇒ ⇒ ⇒ **同一个码**（409 `CHANGE_NOTICE_ALREADY_CLOSED`）⇒ ⇒ ⇒ **404 只留给「从来没有」**（否则 `*_NOT_FOUND` 变死码 + 「不存在」与「已关闭」混成一种）⇒ ⇒ ⇒ 探针只说「开着 / 不开着」⇒ ⇒ ⇒ **不表达「为什么没有」** ⇒ 补一次**只读**诊断查询（不写 ⇒ 无交错风险）。
- ⚠️ **前端 mock 的模块级状态跨用例泄漏**（批 F）⇒ ⇒ ⇒ 每条用例**用不同的 record id** ⇒ ⇒ ⇒ MSW handler 路径要**相对**（`/api/v1/...`）+ `onUnhandledRequest: 'bypass'` ⇒ 绝对 URL 打不中相对 handler。
- ⚠️ **「变了没变」的判据要盯**目标状态**而不是「成功/失败」**（批 E）⇒ ⇒ ⇒ 并发下**两个都成功**是缺陷 ⇒ 判据须断「**只有一个 OK**」。
- ⚠️ **并发判据「被挡住了」是假闸门**（批 D）⇒ ⇒ ⇒ 必须看它**卡在哪条语句**（读 `pg_locks`）⇒ ⇒ ⇒ `pg_stat_activity.query` 有 1024 字节截断。
- ⚠️ **交叉校验规则要读被校验的那一侧** ⇒ ⇒ ⇒ 否则是**自己跟自己比** ⇒ **零校验力**（本批新增的 Do-Not-Repeat）。
- ⚠️ **生成物 ↔ 解析器必须有往返用例** ⇒ ⇒ ⇒ spec 自相矛盾时只有它抓得住。
- ⚠️ **端点只 catch `ValueError` ⇒ service 抛的 `PcsError` 漏成 500**。
- ⚠️ **E501 按显示宽度算**（CJK 2 列）⇒ ⇒ ⇒ 只信 `ruff check`。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死**
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **真后端通道的后端跑完即停**（`scripts/serve_e2e_backend.sh` **整个生命周期占着车道锁** ⇒ PG / E2E 车道起不来）
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· **新测试文件不许自建 ASGI client**（strict_client 棘轮）
- ⚠️ **唯一约束的谓词要按业务不变量裁**（批 G）⇒ ⇒ ⇒ 「加 `(x, y)` 唯一」**不等于**「整串唯一」⇒ ⇒ ⇒ **先找外部标准 / 用户裁决**把「哪一半才是不变量」定下来 ⇒ ⇒ ⇒ 判据：**合法业务能不能被写进去**。
- ⚠️ **部分唯一索引的谓词是方言专属**（批 G）⇒ ⇒ ⇒ 只写 `postgresql_where` ⇒ SQLite 上**默默**变成无谓词 ⇒ 单测库比真库**严** ⇒ ⇒ ⇒ **两个都要写** ⇒ 且 SQLite 的等价谓词要**逐条对齐**（`NOT GLOB '*[^0-9]*'` ≠ `GLOB '[0-9]*'`）。
- ⚠️ **「不该拦的没拦」的守卫要有鉴别力**（批 G）⇒ ⇒ ⇒ 唯一约束是**按值**判的 ⇒ ⇒ ⇒ 两条行 **值不同**时本来就不撞 ⇒ ⇒ ⇒ 守卫必须**重复同一个值**才测得出来。
- ⚠️ **SQLite 上的绿 ≠ PG 上的绿**（批 G）⇒ ⇒ ⇒ 谓词是**两套实现** ⇒ ⇒ ⇒ 真 PG 用例要验「并发恰好一个成功」+ 直查 `pg_indexes`（不信 ORM 的声明）⇒ ⚠️ `pg_indexes` 是**全库视图** ⇒ 要加 `schemaname = current_schema()`。
- ⚠️ **计划要放项目目录**（`docs/superpowers/plans/`）⇒ ⇒ ⇒ 不是 `~/.claude/plans/`。
