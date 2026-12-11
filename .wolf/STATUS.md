# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-12（第 **107** 轮 · **批 A2 段一**
> = **台账**：闭 **5** 条（`TODO-279`/`281`/`231`/`232`/`241`）· 登记 **1** 条（`TODO-285`）
> ⇒ ⇒ ⇒ 台账还开 **52** 条 · 已关闭 **207** 条 · 归档正文 **183** 条
> ⇒ ⇒ ⇒ ⚠️ **未 push**（代码 commit `1c289aec` · buglog commit `0d3486a4` · `origin/main` = `84a1d41d`）
> ⇒ ⇒ ⇒ 批末闸门**全绿**（四车道 7433/57/40/4 · 台账/文档/SAST/契约/载荷/迁移/告警 7 道 exit 0
> · 前端 139 文件 1230 测试 · 浏览器回归通过 · 变异自证 4/4 打红）⇒ **CRITICAL / HIGH = 0**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 A2 段一已闭（未 push）** ⇒ ⇒ ⇒ **下一批候选**（**均须先写计划 + 用户批准**）：

1. ⭕ **批 A2 段二**（同一份计划 `docs/superpowers/plans/2026-12-11-todo-cleanup-batch-a2.md`
   的**段二**部分 · 用户批的是「一段完成」）—— T6 分层守卫（`app/db` 加进 `LAYERS`）·
   T7 前端作用域（`routeWrappers.tsx` 3 处占位 id）· T9 订正与登记（`282`/`283`/`284`/`055`/`144`/`223`）
   ⇒ ⇒ ⇒ **须先写计划并重新取得批准**（用户当时只批了「一段完成」）。
2. ⭕ **`TODO-239②` 后端词表校验（非法值 422）** —— 要改契约 ⇒ 滚 `openapi-baseline.json`
   + 前端类型重生成 ⇒ ⇒ ⇒ **建议与 `TODO-046`（其它表的裸串词表）同批**。
3. ⭕ **`TODO-285`**（本批新登记）—— `CLAUDE.md` 的 SAST / 镜像漏洞扫描闸门**路径写错**
   （实际在**仓根** `scripts/`）⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ **假绿** ⇒ 改 `CLAUDE.md` 需授权。
4. ⭕ **`TODO-280`** —— PG 车道 `test_ws_delivers_notification_published_by_another_worker`
   **偶发红**（Redis 抖动）⇒ 本批又复现一次（隔离重跑 3/3 绿 + 整条重跑 57 全绿）
   ⇒ ⇒ ⇒ **先量偶发率**（要连跑 N 轮）；要收敛就**收紧触发条件**，**不放宽超时**。
5. ⭕ **`TODO-283②` / `TODO-284` / `TODO-206`** —— 改 SQL 列注释 = **改 schema**
   ⇒ ⇒ ⇒ **留迁移批**（两库各跑一次 `alembic check`，**独立进程** + 直查库）。
6. ⭕ **`TODO-274`**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ 须先写计划）。
7. ⭕ **`TODO-278`**（其余 **5 类结果记录**的 mock POST 仍无状态）。
8. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
   ⚠️ **上线前置第 ⑦ 项**：存量计算结果行的 `atmosphere_source` 回填（幂等）。
9. ⭕ **`TODO-259`** —— `.wolf/cerebrum.md` 体积 ≈23k token（目标 ≤24k）⇒ 需**专门会话**逐条判
   「是否仍适用」⇒ 整段归档（**不删**）⇒ ⇒ ⇒ **不在「落一批」的会话里顺手做**。
10. ⚠️ **批 S2l / S2m / T1 / A1 / A2-段一 的 commit 均未 push** ⇒ ⇒ ⇒ **push 需另行授权**。

---

## ✅ Done（第 107 轮 · 批 A2 段一 · 2026-12-12 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **A2-T1 · 闭 `TODO-279`** | `app/api/v1/report_builder.py:493` 补 `actor_roles=list(actor.roles)`（全文件 **13** 处 `DefinitionService.get` 调用点里唯一的漏）⇒ SYSTEM_ADMIN 轮询别人的执行进度 **404 → 200** ⇒ **口径不一致，非越权**（反而更严）⇒ 守卫 1 例（`tests/api/v1/test_report_builder.py`）|
| **A2-T2 · 闭 `TODO-281`** | 删死模型 `app/schemas/equip_list.py::EquipListListFilter`（全仓零引用 · 那句 `F=Frozen` 错文案随它消失）⇒ 顺带治「**同一组 7 个查询参数两份真相**」⇒ **契约零变化** ⇒ 不滚基线 ⇒ **新守卫** `tests/api/v1/test_equip_list_query_params.py`（3 例：参数逐字不变 · 全可选 · `limit` 1..500 / `offset` ≥0）⇒ ⚠️ **刻意不钉 `equipment_status` 取值形状**（那是 `239②` 的契约变更）|
| **A2-T3 · `TODO-239` 前端侧** | 词表落成单一 JSON `pcs-frontend/src/constants/equipmentStatus.json`（N/E/D/M/F + 中文标签）⇒ `EquipmentListPage.tsx` 从 JSON 派生选项 + 表格列显示**中文标签**（未知码回退原码）⇒ mock seed 同源改掉（拆**假绿**）⇒ **跨仓守卫** `tests/architecture/test_equipment_status_vocabulary.py`（⚠️ **包在但文件不在 ⇒ 失败**，不是跳过）⇒ 前端用例 3 例 |
| **A2-T4 · 闭 `TODO-231`** | `numbering_service.next_value` ⇒ 插入包进 `begin_nested()`（savepoint）⇒ 撞 `uq_doc_no_sequences_proj_template_scope` ⇒ 捕获 `IntegrityError` ⇒ **重读赢家并重新加锁**（`build_sequence_for_update_stmt` ⇒ `FOR UPDATE` + `populate_existing`）⇒ **不丢号**（并发首调拿到 **1 和 2**，不是两个 1 · 也不是 500）⇒ **PG 车道**并发用例（两个独立连接）|
| **A2-T5 · 闭 `TODO-232`** | `app/db/locking.py::build_record_for_update_stmt` ⇒ `len(primary_key) != 1` ⇒ **抛 `ValueError`**（消息含模型名 + 列数）⇒ 原 `primary_key[0]` 会**静默锁不到行** ⇒ 注册表 22 个模型全单列（守卫钉住）|
| **A2-T8 · 闭 `TODO-241`** | `spec/PCS-SPEC-P3-SIM SIM 模块 输入.md` 修订：① **以 §2.2 为准**（附录 A 的 `Temperature (°C)` ⇒ `Temp (°C)`）② 附录 A 补「列名别名」块 ③ V1.3 ⇒ **V1.3.1** + 增量 Diff 段 ⇒ 同步 `docs/PCS-UI-SPEC.md`（**V2.25** · §7.13 + §12.4）⇒ **纯文档 · 零契约变化** ⇒ **新守卫** `tests/architecture/test_sim_spec_template_columns.py` |
| **A2-T9 · 台账** | 闭 **5** 条（正文搬进 `docs/archives/TODOS-closed.md`）⇒ 已关闭 201 → **207** · 还开 56 → **52**（含新登记 `TODO-285`）|
| **A2 · 执行期踩到的坑** | ① **变异自证不许改活仓库文件** —— 旧脚本「读改写还原」中途崩 ⇒ **还原没跑到** ⇒ 活仓库留变异（`report_builder.py` 的 `actor_roles` 被悄悄删掉）⇒ 改用**运行时插件**（`PYTHONPATH=… MUTATION=Mx uv run pytest -p mutplugin` ⇒ 进程内换机制 ⇒ **仓库零改动**）② **`CLAUDE.md` 的闸门路径写错** ⇒ 照抄会「文件不存在」⇒ **假绿** ⇒ 登记 `TODO-285` |
| **A2 · 批末闸门（逐条列名）** | **四车道**：默认 **7433 passed**（基线 7421 ⇒ **+12**）· PG **57 passed**（基线 56 ⇒ 新并发用例**真跑了**）· E2E **40 passed** · 视觉 **4 passed**（PG/E2E **串行未并发**）· **闸门 7 道**：台账 exit 0（52/207/183）· 文档 exit 0 · SAST exit 0（高危未处置 = 0）· 载荷覆盖 116/187（裸字段 71 = 基线）· 迁移幂等 0/155 · 契约漂移绿（`openapi snapshot 与 openapi.json 完全一致`）· 告警规则 exit 0 · **前端**：typecheck clean · lint clean · vitest **139 文件 / 1230 测试** · **浏览器回归**：login 200 · dashboard 渲染 · `/equipment-list` 200 · 状态下拉 = **5 个中文标签 + 全部状态** · 控制台无 error · 无 404 · **变异自证 4/4 打红**（M1 `actor_roles` · M2 `IntegrityError` · M3 复合主键 · M4 词表漂移 ⇒ 前端 2 例红 + 后端守卫红）⇒ **CRITICAL / HIGH = 0** |
| **A2 · 文档** | 计划文档回填「执行结果 · 段一」· QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a2.md`（本地 · `.gstack/` 已 gitignore）· buglog **`bug-2351`**~**`bug-2356`**（`fix_commit` = `1c289aec`）· 解法文档 2 份（`get-or-create-default-row-race-savepoint-reread.md` 追加「同族第二个实例」· 新增 `cross-repo-vocabulary-must-have-one-source.md`）|
| **提交（⚠️ 未 push）** | `1c289aec`（代码 + 测试 + 台账 + 文档 + 解法）· `0d3486a4`（buglog 6 条）|

**更早**：第 106 轮批 T1 = **闭 2 条 + 订正 17 处 + 登记 3 条**（未 push）· 第 105 轮批 S2m = **守卫的三个洞**（未 push）· 第 104 轮批 S2l = **mock seed id 契约化 + uuid 棘轮 + mock store**（未 push）· 第 103 轮批 S2k = **MerkelPage 存为结果 + 位号重复 409**（已 push）· 第 102 轮批 S2j = **TODO-271 闭** · 第 101 轮批 S2i = **TODO-275 闭** · 第 100 轮批 S2h = **TODO-129 闭** · 第 99 轮批 S2g = **TODO-273** · 第 98 轮批 S2f = **TODO-272** · 第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 批 S1 · 第 91 批 R = **TODO-270** · 第 90 批 Q = **TODO-269** · 第 89 批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`84a1d41d`** ⇒ ⇒ ⇒ 批 S2l / S2m / T1 / A1 / A2-段一 的 commit **全未 push** ⇒ ⇒ ⇒ 实时条数看 `git log --oneline origin/main..HEAD`（**别在文档里手写条数**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**；**`check_sast.py` / `scan_image_vulns.py` 在仓库根 `scripts/`**（⚠️ `CLAUDE.md` 写错 ⇒ `TODO-285`）；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（假红都是**墙钟型**断言 ⇒ 先怀疑争用；**值型断言 ⇒ 那就是真缺陷**）⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。本批 PG 首跑那 1 例红就是 `TODO-280` 的 Redis 抖动（隔离 3/3 绿 + 整条重跑 57 全绿）。
- ⚠️ **闸门脚本别与任何车道并发跑**；只读文档类检查不碰 DB ⇒ 可与车道并发。**跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成截断格式化器 ⇒ 用 **`rtk proxy ps`**；本轮实测 **`/proc` 与 `ps` 都看不见别的进程** ⇒ ⇒ ⇒ 判活直接盯**日志 mtime**（`stat -c %y`）+ **字节增长**。
- ⚠️ **`pytest -q` 的进度百分比会因缓冲而滞后** ⇒ ⇒ ⇒ **别按百分比估 ETA** ⇒ ⇒ ⇒ 看**字节增长**（本轮一度以为会跑 70 分钟，实际 20:10 跑完）。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（方向：`cp openapi.json → openapi-baseline.json`）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异不许改活仓库文件**（不许为了造证据而临时削弱生产守卫）⇒ ⇒ ⇒ 改成**运行时插件**（进程内换机制 ⇒ 仓库零改动）。
- ⚠️ **跨仓守卫的跳过条件只能是「那个包整个不在」** ⇒ ⇒ ⇒ **包在但文件不在 ⇒ 必须失败** ⇒ 否则守卫会静默消失。
- ⚠️ **OpenAPI 里可空查询参数是 `anyOf`** ⇒ 读 `maxLength`/`minimum` 前**必须摊开**；FastAPI 还会多出一个 `authorization` **header** 参数 ⇒ 按 `in == "query"` 过滤。
- ⚠️ 规则类知识都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已近体积目标 ⇒ 见 TODO-259）。
- ⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的** ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）⇒ ⇒ ⇒ 正文只留**判据**，细节指 `docs/solutions/`。
