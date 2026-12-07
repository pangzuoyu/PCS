# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **83** 轮 · **批 J** =
> **解决批 I 遗留 + 跨批残余** · TODO-245 / 246 / 247 / 258）
> ⇒ 台账还开 **54** 条 · ⚠️ **批 I / 批 J 都未 push**（批 G+H 已 push · `origin/main` = `ad708033`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 83 轮 · 批 J · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **裁决** | 用户 2026-12-08 裁四点：**D-4** TODO-258「重发一版」⇒ **不做**（登记为已知限制）· **D-5** TODO-245 ⇒ **commit 拒 BLOCK** · **D-6** `deliverable_versions.description` ⇒ **改名 `version_description`**（DB 列 + API 字段一起改）· **范围** = 机械落地那几条 + TODO-246/247（**不含** T-08 大改 · **不含** P10-D 压测）|
| **① J-1 版本序列配置** | `projects` 加 3 列（`sequence_name` / `enable_as_built` / `enable_information_only`）+ 迁移 **`p10_013`** + 两个 409 闸 + **回显端点** `GET /projects/{id}/version-sequence`（⇒ `sequence_name` 有真读点 · 但**前端还没消费** ⇒ 已知限制）|
| **② J-2 手动版本代码** | 纯函数 `revision_sequence.validate_manual_rev` ⇒ 签发请求可选 `rev` ⇒ 409 `VERSION_CODE_INVALID` / `VERSION_CODE_NOT_IN_SEQUENCE` ⇒ 前端「版本代码（可选）」输入框|
| **③ J-3 改名**（D-6）| `deliverable_versions.version_description`（DB 列 **RENAME** + 请求 + 响应 + 前端 + mocks）⇒ ⚠️ **改名当天默认车道 101 例红** ⇒ 根因 = 全仓构造点同时断 ⇒ **grep 不够（37 处 vs 15 处）⇒ 用 AST（判据落在类名上）** ⇒ ⚠️ **AST 看不见「写在字符串里的代码」** ⇒ PG 并发用例**又抓到 5 处** ⇒ ⇒ ⇒ **AST + grep 缺一不可**（bug-2303 · 解法已回写 `docs/solutions/workflow-patterns/rename-orm-column-breaks-all-constructor-call-sites.md`）|
| **④ J-4 `-INFO` 展示** | 「当前 Rev」列挂「信息参考」标记 |
| **⑤ J-5 commit 拒 BLOCK**（TODO-245）| 422 `SIM_PROII_IMPORT_BLOCKED` ⇒ ⚠️ **不能重跑 22 条规则**（`.inp`/`.out` 临时文件已删）⇒ 吃 **preview 存进 `sim_imports.conflict_report_json`** 的那份报告 ⇒ 「无报告 ⇒ 不拦」⇒ 闸位在 404/409/410 **之后**（既有码先赢）⇒ Excel 路径**不拦**（D-5 只裁 PRO/II）|
| **⑥ J-6 冲突契约三债**（TODO-246）| `block_on_error` **删参数**（不是让它真抛 —— 拦站点只有两处 ⇒ 让 resolver 也抛 ⇒ 冒出第三处 ⇒ 那是新债）· PRX-V02/V03/V05/V06 填 `unit_id`（**归属唯一才填**）· `_StreamLike` 删除 ⇒ 三条棘轮钉死 |
| **⑦ J-7 压力单位**（TODO-247）| `.inp` 从 `DIMENSION … STDPRES=` **推导**单位（kg/cm²/kPa/bar/psia/mmHg · 容差 0.5%）⇒ 认不出 ⇒ **回落 kPa + warning** ⇒ ⚠️ **存量已入库的值不会自动订正**（需数据迁移 ⇒ 未做 ⇒ 已知限制）|
| **⑧ J-8 台账 + 文档** | TODO-245/246/247/258 **闭**（台账 + 归档）· D-4 登记为**已知限制** · SPEC 修订登记 §5 · **新开 TODO-259**（`.wolf/cerebrum.md` 体积 ≈44k token vs 目标 ≤24k ⇒ 欠清退 ≈20k ⇒ **漂移先于批 J**）|
| **🔴 本批自己打回自己**（bug-2303 · 高）| ORM 改列名 ⇒ 默认车道 **101 例红** ⇒ 红的**是**与改动看似无关的文件 ⇒ ⇒ ⇒ 失败原因**唯一**（同一句 TypeError）⇒ ⇒ ⇒ 排除「环境坏了」⇒ ⇒ ⇒ 一处根因 ⇒ 一次修完 ⇒ ⇒ ⇒ **代价**：改名当天才知道全仓断点 ⇒ ⇒ ⇒ 下次横切式改名 **先跑 AST 扫描再动 ORM**|
| **测试** | 后端 **+65 例**（= 默认车道 6636 − 批 I 6571 ⇒ **逐例对齐**）· 前端 **+3 例** · **变异自证 9 组实测全红**（参数复活 1 · 死代码复活 1 · PRX-V05 不填 1 · PRX-V01 乱填 1 · 闸挪位 1 · 闸删掉 2 · 压力退回 kPa 7 · 旧字段名被接受 1 · 跳过 rev 校验 3）⇒ ⚠️ M2 第一次变异**写错了**（插 `Protocol` 类 ⇒ **模块导入就炸** ⇒ 报 collection error 而不是断言红）⇒ 改成插注释 ⇒ 干净红 1 例 ⇒ **变异要打到机制上，不能打到「能不能导入」上**|
| **闸门（车道逐条列名）** | 默认 **6636 passed**（205 skipped · 8 deselected · 1 xfailed · 783.38 s）· **pcs_test 103 passed** · PG **56 passed**（69.37 s）· E2E **40 passed**（18.47 s）· 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1191 passed**（135 文件）· ruff 0 · SAST 0 · 裸字段 **71 ≤ 71** · OpenAPI `--check-baseline` 无漂移 · 迁移幂等 0 violations · 文档闸 + 台账闸 RC=0（**还开 54 / 已闭 179 / 归档 156**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 · **四库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_013` + 3 新列 + 旧列已不在 `public`|
| **提交（未 push）** | `e30f6cb0` feat(version-sequence) · `69cb543d` feat(proii) · `dcad8403` chore(openapi) · `6db86ef5` docs(batch-j) |

**更早**：第 82 轮批 I = **TODO-255 / 256 / 257** · 第 81 轮批 H = **TODO-252 / 253 / 251** · 第 80 轮批 G = **TODO-254** · 第 79 轮批 F = **TODO-250** · 第 78 轮批 E = **TODO-248 + 249** · 第 77 轮批 D = **TODO-230 + 233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014**。

---

## 🚀 Next quest

1. ⏭ **批 J 的残余 9 条**（计划 §「尚未解决的问题（批 J 结束后）」）⇒ 最重的两条：**存量压力值订正**（需数据迁移）· **`sequence_name` 前端不可见**（要么前端展示 · 要么删列 ⇒ **未裁**）。
2. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ ⇒ ⇒ 但**旧裁决本身未被推翻** ⇒ 将来要改 ⇒ **须先写计划**。
3. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ PCS 单目的字段能否承载 ⇒ **未裁决**）。
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
5. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**（逐条判断「是否仍适用」⇒ 不在「落一批」的会话里顺手删）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **推送**：**批 A~H 已 push**（`origin/main` = `ad708033`）⇒ ⇒ ⇒ **批 I / 批 J 未 push** ⇒ ⇒ ⇒ **需用户授权**才推。
8. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **有两个不同的 `pcs_test`**（`:5432/pcs_test` 与 `:5433/pcs_test`）⇒ 核迁移时**说清是哪个**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（批 J 因此**跑了两次**；批 I 跑了三次）。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）⇒ 后台跑测试要**显式 `cd`**；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**（字符串里的代码 AST 看不见）。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到机制上**（别打到「模块能不能导入」上 ⇒ 那报的是 collection error）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实。
- ⚠️ **`.env` 口令不要写命令行** ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（且 `information_schema` **跨 schema** ⇒ 要按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
