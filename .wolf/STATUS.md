# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **84** 轮 · **批 K** =
> **解决批 J 残余 7 条** · TODO-260 ~ 263）
> ⇒ 台账还开 **58** 条 · ⚠️ **批 I / 批 J / 批 K 都未 push**（批 G+H 已 push · `origin/main` = `ad708033`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 84 轮 · 批 K · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **裁决** | 用户 2026-12-08 裁三点：**K-D1** `sequence_name` ⇒ **前端展示**（不是删列）· **K-D2** D-5 的「commit 拒 BLOCK」⇒ **外推到 Excel 路径**（新错误码 `SIM_IMPORT_BLOCKED`）· **K-D3** 落库用 **MPaG**；按元数据单位换算 ⇒ 绝对压力 ⇒ 转表压 |
| **① K-1 压力单位契约** | 新建 `app/services/pressure_unit.py`（**单一真源**：`pa_abs_to_mpag_gauge` / `mpag_gauge_to_pa_abs` / `kpa_abs_to_pa_abs` / `kpa_gauge_to_pa_abs` · `STANDARD_ATMOSPHERE_PA = 101325.0`）⇒ 口径：**落库 & API = MPaG 表压** · **内部 SI = 绝对 Pa**（转换只在两个边界发生）⇒ 修 **5 处**违反契约的代码（导入写 kPa · 手填按 kPa 折算 · `pipe.py` 把 MPaG 当 Pa 读 · 出口流把 Pa 写进 MPaG 列 · 管道落库把 Pa 当 MPaG）⇒ Excel 模板：`Pressure (kPa)` = 绝对（默认）· 新增 `Pressure (kPaG)` = 表压。⚠️ **动手前实测推翻了前提**：`pcs` 库 `streams.press` 非空 **0 行** ⇒ **无存量要迁移** ⇒ 真解 = **堵源头** |
| **② K-2 前端展示 `sequence_name`** | `api/projects.ts`（`ProjectVersionSequenceOut` + `versionSequence(projectId)`）· 交付物进度页一个 `Tag`（`data-testid=deliverable-version-sequence`）· mocks + 测试 +2 例 |
| **③ K-3 Excel commit 拒 BLOCK** | `SIM_IMPORT_BLOCKED`（闸位在 404/409/410 **之后** ⇒ 既有码先赢）· 吃 preview 存进 `sim_imports.conflict_report_json` 的那份报告 |
| **④ K-4 PRX-V03 不再静默短路** | `.out` 在但解析不出任何单元汇总 ⇒ 报一条 **WARN**（不是逐单元冲突 —— 没有可比对象）⇒ 「看得见的缺口」，**不拦入库** |
| **⑤ K-5 STDPRES 回落兜底** | `.inp` 无 DIMENSION/STDPRES ⇒ 查 `.out` 的 DIMENSION 行（实测 `sample/dmc.out:71` 会回显）⇒ 两边都没有才回落 kPa + 警告 |
| **⑥ K-6 / K-7 文档** | K-6 手动 rev「有效序列内」口径核对 ⇒ `PCS-NOTE-SPEC-SUP-004` §5.5 · K-7 **TODO-069 冲突登记**（NOTE + 归档交叉引用 + 台账）|
| **🔴 本批自己打回自己**（bug-2307 · 高）| K-3 闸门上线后**合法** Excel 文件被整单拒（「相态 'L' 非法」—— 而 `L` 是**模板自己规定的**写法）⇒ 根因 = **归一时机两条路径不一致**（PRO/II 解析层归一 · Excel 哪儿都不归一）⇒ ⚠️ 更深：**落库那侧已归一** ⇒ 「预览显示 `LIQUID`」而「报告说 `L` 非法」⇒ **光看预览看不出矛盾** ⇒ 处置 = **解析层归一**（词面取自 `StreamPhase` 枚举）· `M/MIXED` **故意不映射**（Excel 无两相组成列 ⇒ 显式报错，**不静默丢**）· 词表外原样保留 ⇒ 解法已回写 `docs/solutions/workflow-patterns/import-gate-must-not-reject-legal-input.md` |
| **🟡 另两条缺陷** | bug-2308：`_to_http` 用 `str(err)` ⇒ core 风格 `PcsError` 的 `args` 为空 ⇒ **消息丢失**（只修了 `streams.py` 那一份 ⇒ 其余 6 份 ⇒ **TODO-262**）· bug-2309：改契约 ⇒ **84 例红**（夹具按旧 kPa 口径）⇒ **夹具改 MPaG 口径**（**不放宽断言**）|
| **测试** | 后端 **+47 例**（默认 6683 − 批 J 6636）· 前端 **+2 例**（vitest 1193）· **变异自证 9 组**（每次都红并恢复）⇒ ⚠️ M4 **第一次打偏**（`str.replace(old,new,1)` 命中**同名先出现的** PRO/II 闸门 ⇒ Excel 用例仍绿）⇒ 改锚点（含 `code=`）后命中 K-3 ⇒ 3 例红 ⇒ ⇒ ⇒ **变异要打在「意图的那个机制」上，不是「同名的第一个出现」上** |
| **闸门（车道逐条列名）** | 默认 **6683 passed**（205 skipped · 8 deselected · 1 xfailed · 848.96 s）· **pcs_test 103 passed** · PG **56 passed**（67.53 s）· E2E **40 passed**（18.55 s）· 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1193 passed** · ruff 0 · SAST 0 · 裸字段 71 ≤ 71 · `--check-baseline` 无漂移 · 迁移幂等 0 violations / 152 · 文档闸 + 台账闸 RC=0（**还开 58 / 已闭 179 / 归档 156**）· 模块依赖图已重生成 · 告警规则 RC=0 · 镜像扫描 RC=0（应用层未处置 0）· **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_013`（+ 目标列 147）|
| **提交（未 push）** | `201d7662` feat(pressure-unit) · `775c949e` feat(proii) · `0d6f360a` feat(frontend) · `4f19f867` docs(batch-k) |

**更早**：第 83 轮批 J = **TODO-245 / 246 / 247 / 258** · 第 82 轮批 I = **TODO-255 / 256 / 257** · 第 81 轮批 H = **TODO-252 / 253 / 251** · 第 80 轮批 G = **TODO-254** · 第 79 轮批 F = **TODO-250** · 第 78 轮批 E = **TODO-248 + 249** · 第 77 轮批 D = **TODO-230 + 233** · 第 76 轮批批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014**。

---

## 🚀 Next quest

1. ⏭ **批 K 的残余 9 条**（计划 §「尚未解决的问题（批 K 结束后）」）⇒ 最重的两条：**TODO-261**（K-1 改了 API 语义 ⇒ 存量调用方会撞）· **TODO-262**（6 个路由的 `_to_http` 副本仍丢消息 ⇒ 收敛成一份）。
2. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ ⇒ ⇒ 但**旧裁决本身未被推翻** ⇒ 将来要改 ⇒ **须先写计划**。
3. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
5. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**（逐条判断「是否仍适用」⇒ 不在「落一批」的会话里顺手删）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **推送**：**批 A~H 已 push**（`origin/main` = `ad708033`）⇒ ⇒ ⇒ **批 I / 批 J / 批 K 未 push** ⇒ ⇒ ⇒ **需用户授权**才推。
8. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **PG 车道有一条时序敏感的 ws 用例**（`test_ws_delivers_notification_published_by_another_worker`）
  ⇒ **与默认车道并发**时红过一次 ⇒ **单独重跑 56 全绿** ⇒ **别与默认车道并发解读 PG 读数**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）⇒ 后台跑测试要**显式 `cd`**；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**（字符串里的代码 AST 看不见）。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**（别打到「模块能不能导入」上 ⇒ 那报的是 collection error；也别打到「同名的第一个出现」上）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实。
- ⚠️ **`.env` 口令不要写命令行** ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
