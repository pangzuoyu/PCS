# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-07（第 **81** 轮 · **批 H** = 批 G 残余收口
> **TODO-252 / 253 / 255① / 257** + 顺手清 **TODO-251**）
> ⇒ 台账还开 **60** 条 · ⚠️ **批 G + 批 H 都未 push**（批 D/E/F 已 push · `origin/main` = `16fb06e6`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 81 轮 · 批 H · 2026-12-07 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **⛔ 先量后动** | TODO-255/256/257 的性质被实测推翻：PCS **自己**有 `spec/版本与版次管理增补规格说明书.md`（**SUP-004 V1.1** · 2026-08-28）⇒ Alpha/数字/复合/AS-BUILT/VOID/Info **规格早已写死** ⇒ ⇒ ⇒ 三条不是「产品裁决」而是「**规格已定 · 实现债**」⇒ 13 值 `VersionPurpose` **已实现**（缺的是**产出者**）· 项目级版本序列配置是**半残桩**（`projects.version_sequence_*` 用**旧词表** ⇒ **死配置**）· 交付物**只有 1 条创建路径** |
| **① H1 · TODO-252**（bug-2298 · 中）| `issue()` 的幂等探针只问「有没有**同 `version_purpose`** 的版本」⇒ 换目的即绕过 ⇒ `create_version_row` 无条件写 `PENDING` ⇒ **APPROVED 交付物被降回签署中**（记录早已 `CHECKED` ⇒ 单与记录对不上）⇒ ⚠️ **不是竞态**（D 锁挡不住**单请求内的次序错误**）⇒ 加**状态闸**（`APPROVED`/`OBSOLETE` ⇒ 409 `DELIVERABLE_NOT_REISSUABLE`）⇒ ⚠️ **闸放在幂等探针之后** ⇒ 同目的重复仍返**原码** `DELIVERABLE_ALREADY_ISSUED` ⇒ **契约零变化** · ⚠️ **只拦终态**（`DRAFT`/`PENDING` 仍放行 · 「不同目的 ⇒ rev 递增」是既定语义）|
| **② H2 · TODO-253**（bug-2299 · 高）| `close_on_approved` 用 `db.get` 读记录行 ⇒ 命中 **identity map** 的**旧副本、从不重查** ⇒ 并发下另一事务已把记录作废（`OBSOLETE`），本处仍按旧值判 `CHANGED` ⇒ **无条件写 `CHECKED`** ⇒ **复活已作废的记录** ⇒ ⚠️ **不是竞态**（是陈旧副本）⇒ **行锁消不掉** ⇒ 改走共用持锁读核心 `app/db/locking.py::build_record_for_update_stmt`（`with_for_update` + `populate_existing`）· ⚠️ **绑定定序**（`(record_type, str(record_id))`）⇒ 防两条变更单绑同批记录**不同序**⇒ **死锁** · **ADR-0053 已更新**（D1 补 `D → V → 记录行` 无环证明 ⇒ 记录行**无出边** ⇒ **叶子**）|
| **③ H3 · TODO-255①** | `current_rev` 的列注释 / `Field(description=…)` 从「A/B/0/1/AS-BUILT/X」（**骗人词表**）改成**实际词表**（`0` 或 `1/2/…`；字母/复合 rev 尚未实现）⇒ ⚠️ **契约变化** ⇒ 滚 baseline + 前端类型重生成 · ⚠️ **`alembic check` 不比列注释** ⇒ ⇒ ⇒ **自带迁移 `p10_011`**（纯元数据 `COMMENT ON COLUMN … IS $tag$…$tag$;` ⇒ **美元引号**，因为注释里有单引号）|
| **④ H4 · TODO-257** | 产出 `docs/revision-sequence-gap-analysis.md`（**REF-STD-038 ↔ SUP-004 ↔ PCS 三方对照** · T-01~T-17 · **3 个决策点** · B-1~B-5）⇒ 把「产品裁决」压缩成「做不做 / 什么时候做」|
| **⑤ 顺手清 TODO-251**（bug-2300 · 高）| PG 车道**连挂两次**（41 线程全在 `futex_do_wait` · CPU 停在 11s · `pg_stat_activity` 无阻塞会话 ⇒ 挂点在**等 Redis 消息**）⇒ 根因 = `receive_json()` **无超时** ⇒ 修法：`_receive_json_with_timeout()`（**daemon 线程** + `join(timeout)` ⇒ 超时即 **fail** 不是 skip）· **架构棘轮**（`receive_json()` 只许在 helper 内 · AST 扫 `tests/**`）· **行为守卫**（不需要真 Redis）· **车道墙钟超时**（`scripts/pytest_pg.sh` · `PG_LANE_TIMEOUT` 默认 600s ⇒ 挂死 = **判红** RC 124；E2E `exec` 进它 ⇒ 两条车道都覆盖）⇒ ⚠️ **`pytest-timeout` 装不了**（外部包需授权）⇒ 用仓内墙钟兜底 |
| **测试** | 默认 **+21**（重发闸 8 · 持锁读 4 · 迁移 9）+ **+5**（TODO-251 守卫）· 变异自证 **8 组**（删闸 ⇒ 4 红 · 闸挪前 ⇒ 原码例红 · 退回 `db.get` ⇒ 3 红 · 去 `sorted()` ⇒ 红 · 去 `populate_existing` ⇒ 红 · 裸 `receive_json()` ⇒ 棘轮 2 红 · 去超时判定 ⇒ 1 红 · `PG_LANE_TIMEOUT=1` ⇒ 车道 RC=1）|
| **闸门（车道逐条列名）** | 默认 **6511 passed / 205 skipped / 8 deselected / 1 xfailed**（765.33 s · 批 G 6485 ⇒ **+26**）· **pcs_test 103 passed**（28.28 s）· PG **56 passed**（71.29 s）· E2E **40 passed**（18.66 s）· 视觉 **4 passed**（5.25 s）· 前端 typecheck 0 · lint 0 · **vitest 1188 passed**（135 文件）· ruff 0 · SAST 0 · 裸字段 **71 ≤ 71** · OpenAPI `--check-baseline` **无漂移** · 迁移幂等 0 violations / **150**（批 G 149 ⇒ +1）· 文档闸 + 台账闸 RC=0（**还开 60 / 已闭 172 / 归档 149**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 · **四库** `alembic check` **各独立进程** 无漂移 + **直查库**确认 `p10_011` 与新注释 |
| **台账** | 闭 **TODO-252 / 253 / 251**（正文逐字进归档）· **TODO-255/256/257 改写**为「规格已定 · 实现债」⇒ 指向对照表 · 新登记 **TODO-258**（「已批准后要重发一版」⇒ 须先**重开绑定记录** ⇒ 机制不存在 ⇒ 与已归档 **TODO-069** 冲突 ⇒ **产品裁决**）|
| **提交（未 push）** | `4126fafa` 代码 · `71a5fc0c` 台账 · `74cfd2b4` TODO-251 修 · `6626a563` 台账 · `05c82db4` 计划 §六 |

**更早**：第 80 轮批 G = **TODO-254** · 第 79 轮批 F = **TODO-250** · 第 78 轮批 E = **TODO-248 + 249** · 第 77 轮批 D = **TODO-230 + 233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 更早见 `git log`。

---

## 🚀 Next quest

1. ⏭ **TODO-258**（产品裁决）⇒ 「已批准的交付物要**重发一版**」⇒ 须先**重开被绑定的记录**（`CHECKED` → `CHANGED`）⇒ **机制不存在** ⇒ ⇒ ⇒ **先裁「要不要支持重发」** ⇒ 再定 TODO-252 闸的宽窄（若支持 ⇒ 闸要放宽到「已批准但**无绑定记录**」）⇒ ⚠️ 与已归档 **TODO-069**（「一条记录只有一个变更单」）**冲突**。
2. ⏭ **TODO-255 / 256 / 257** ⇒ 只剩 **3 个真裁决点**：**D-1** 要不要「X = Void」版本产出（建议**不做**）· **D-2** Rev 0 要不要删 A/B/C 历史（SUP-004 §3.2 自己写「可选 · **默认 false**」⇒ 建议**不做**）· **D-3** 正式 rev 从 0 还是 1 起（建议**只记进 SPEC 修订**）⇒ 其余 T-01~T-17 是**工程债**（B-1~B-5）⇒ ⚠️ **不要在工程批里顺手对齐 REF-STD-038**。
3. ⏭ **TODO-245 / 246 / 247**（批 C 新开）⇒ 需**用户裁决**：PRO/II 导入**只提示不拦截**，还是 commit 时**拒 BLOCK**？
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **推送**：**批 A~F 已 push**（`origin/main` = `16fb06e6`）⇒ ⇒ ⇒ **批 G + 批 H 共 8 个 commit 未 push** ⇒ ⇒ ⇒ **需用户授权**才推。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⚠️ **死配置仍在**：`projects.version_sequence_skip_alpha_versions` + `_allowed_purposes`（旧词表 · 从不被读）⇒ 改它 = **契约变更** ⇒ 另批。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **有两个不同的 `pcs_test`**（`:5432/pcs_test` 与 `:5433/pcs_test`）⇒ 核迁移时**说清是哪个**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根会收集到 `rdkit/...` ⇒ argparse SystemExit ⇒ 574 errors）⇒ `check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **`ps` 被 rtk 过滤** ⇒ 看不到自己的进程 ⇒ 用 `rtk proxy ps`；且「进程还在」≠「在跑」⇒ 看 **CPU 时间**（挂死的进程 CPU 停在 11s）⇒ **「没报错」≠「跑完了」** ⇒ 看摘要行。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实。
- ⚠️ **`.env` 口令不要写命令行** ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· 新测试文件**不许自建 ASGI client**。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**。
