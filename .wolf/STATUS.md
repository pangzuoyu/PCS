# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **86** 轮 · **批 M** =
> **解决批 L 残余 4 条** —— TODO-264 + 遗留 1/2/3）
> ⇒ 台账还开 **57** 条 · ✅ **批 I~M 已 push**（`origin/main` = `4c97f7ed`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 86 轮 · 批 M · 2026-12-08 · ✅ **已 push**）

| 任务 | 落地 |
|---|---|
| **M-1 · TODO-264**（**写入时钉死基准** · 候选①）| 迁移 `p10_014`：`streams` + `stream_state_points` 加快照列 `atmosphere_pa`（Float · 可空）⇒ `NULL` = 未钉死 ⇒ 读时回落项目当前基准 ⇒ **零行为变化**。**写路径钉死**：create / update（**`press` 变了才重钉**）/ 状态点 ×2（**继承父物流**）/ 出口流（**继承源流**）/ 管道链（**用源流**）· **读路径唯一读法** `row_atmosphere_pa` · **导入预览条目带基准** ⇒ 提交按**预览时基准**落库（顺带闭批 L 遗留 #2）· ⚠️ **回填不在迁移里** ⇒ **独立幂等脚本** `scripts/backfill_atmosphere_pa.py` ⇒ **每环境上线前跑一次**（`docs/deploy-prerequisites.md` ⑤）|
| **M-2 · 遗留-1** | `cool_tower/merkel.py`：`_P_ATM_PA` 删除 ⇒ `MerkelInput.p_atm_pa`（**缺省 = 标准 ⇒ 向后兼容**）· `p_atm_pa <= 0` ⇒ 422。⚠️ **实测平反三处**（`psychro` / `flash` / `physical_semantics` **不是缺陷**）⇒ 台账的「四个模块」是错的，真缺陷只此一处 |
| **M-3 · 遗留-2** | `config_domain.py` / `project_template_service.py` 的注释纠偏（**扁平 = 模板输入** · `bedd_json` = **嵌套**）· `atmosphere_pa_from_bedd` 命中扁平键 ⇒ **显式告警**（每键只告警一次）⇒ 不再静默回落标准大气压 |
| **M-4 · 遗留-3** | 根 `CHANGELOG.md` 批 M / 批 L 段 ⇒ ⚠️ 对外可见的行为变化表（含「core 风格错误的 `message` 现在是真消息 ⇒ **前端会开始显示这些内容**」）|
| **测试** | 后端 **+28 例**（快照 15 · 迁移棘轮 10 · merkel 3）⇒ 默认车道 **6825**（批 L 6797 ⇒ +28）· **变异自证 11 处实测全红** |
| **闸门（车道逐条列名）** | 默认 **6825 passed**（205 skipped · 8 deselected · 1 xfailed · 856 s）· **pcs_test 103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1193 passed**（135 files）· ruff 0 · SAST 0 · 裸字段 **71 ≤ 71** · `--check-baseline` **无漂移**（契约零变化）· 迁移幂等 **0 violations / 153** · 文档闸 + 台账闸 RC=0（**还开 57 / 已闭 184 / 归档 161**）· 模块依赖图 + 紧凑 ORM 已重生成 · 告警规则 RC=0 · 镜像扫描 RC=0（**应用层未处置 0**）· **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_014` + 两表 `atmosphere_pa` 在列|
| **浏览器回归** | login 200 + dashboard 渲染 + **40 条路由逐条 200** · 控制台 **0 error** · 网络 **7787 请求全 200 · 无 404** · `/sim/streams` 压力列标签仍是「压力 (MPaG)」 |
| **文档** | `docs/solutions/workflow-patterns/mutable-project-parameter-must-be-pinned-at-write-time.md`（新）· `docs/deploy-prerequisites.md` ⑤ · 计划 §执行结果 · 台账闭 1 条 + **新开 3 条**（TODO-265/266/267）· `CHANGELOG.md` 批 M/批 L |
| **提交（已 push）** | `5cb19372` feat(backend · 代码+测试) · `150e5d87` docs(batch-m) · `4c97f7ed` docs(wolf · buglog `bug-2314/2315/2316` + STATUS）⇒ **`origin/main` = `4c97f7ed`** |

**更早**：第 85 轮批 L = **TODO-260~263**（基准接 BEDD · 错误信封收敛 · 相态词表 · 压力单位提示）· 第 84 轮批 K = **TODO-260~263 的来源批** · 第 83 轮批 J = **245/246/247/258** · 第 82 轮批 I = **255/256/257** · 第 81 轮批 H = **252/253/251** · 第 80 轮批 G = **254** · 第 79 轮批 F = **250** · 第 78 轮批 E = **248+249** · 第 77 轮批 D = **230+233** · 第 76 轮批 C = **035** · 第 75 轮批 B = **034** · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 M 的 3 条残余**（**新开**）：**TODO-265** 🟡 快照列**不暴露到 API** ⇒ 用户看不到每行基准（本批刻意不改契约的代价 ⇒ 另开一批做「API 暴露 + 前端展示」）· **TODO-266** 🟡 改 BEDD 气压后项目内会有「**两种基准的行**」（快照语义的必然结果 ⇒ 若不接受 ⇒ 须改走候选②「禁止改 BEDD 气压」）· **TODO-267** 🟢 `calc_merkel_kav_l` / flash saturation helpers **零生产调用方**。
2. ⏭ **批 L 的剩余遗留**：⚠️ 批 L 自身的 3 条残余已在本批闭掉 ⇒ **无遗留**；但**批 K 的 5 条**仍在（K-4 是 **WARN ⇒ 不拦入库**（要拦须另裁）· K-2 只做了交付物进度页 · K-6 「手动 rev 有效序列」**无运行时校验** · PG 车道有一条时序敏感 ws 用例 ⇒ 车道**顺序**跑）。
3. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ **旧裁决未被推翻** ⇒ 要改**须先写计划**。
4. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
5. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
6. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**。
7. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
8. ✅ **推送**：**批 A~M 全部已 push** ⇒ ⇒ ⇒ `origin/main` = `4c97f7ed` ⇒ ⇒ ⇒ **下批开工前无需授权**（除非你自己另有安排）。
9. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **PG 车道有一条时序敏感的 ws 用例** ⇒ **别与默认车道并发解读 PG 读数**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（批 M 就这么重跑过一次：ruff 的 F401 ⇒ 先杀 → 改 → 重跑）。
  ⚠️ **后台跑测试要用 `run_in_background` 且别接 `| tail`**（管道缓冲 ⇒ 输出文件到结束才落盘；看着像「死了」）。
  ⚠️ **`ps aux` 看不全别的会话的进程** ⇒ 用 `pgrep -af`。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；
  `check_openapi_payload_coverage.py` 同理（仓库根 ⇒ `ModuleNotFoundError: app`）⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**（别打到「模块能不能导入」上 ⇒ 那报的是 collection error；也别打到「同名的第一个出现」上）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实（批 L：6 ⇒ 实测 16；批 M：四个模块写死 ⇒ 实测**只一处**是缺陷）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
