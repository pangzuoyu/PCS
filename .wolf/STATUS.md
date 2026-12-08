# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **88** 轮 · **批 O** =
> **TODO-268** —— psychro 饱和水含量端点/页面**接项目 BEDD 基准**）
> ⇒ 台账还开 **54** 条 · ✅ **批 I~M 已 push**（`origin/main` = `4c97f7ed`）· ⚠️ **批 N + 批 O 均未 push**
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 88 轮 · 批 O · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **O-1 · TODO-268**（饱和水含量不接项目 BEDD 基准）| ① 请求加**可选** `project_id` + `pressure_kpa` 改**可选可空**（`float \| None = None`）⇒ **优先级 = 显式 `pressure_kpa` > 项目 BEDD > 标准 101.325**（⚠️ **老调用方不传 ⇒ 结果逐字不变**）② 响应回显 `atmosphere_pa`（Pa）+ `atmosphere_source`（`REQUEST`/`PROJECT_BEDD`/`STANDARD`）③ **传了 `project_id` ⇒ 一律走 `check_project_access_or_404`**（无权 404「Project not found」· 与「不存在」逐字同形 ⇒ 不成项目存在性探测器）④ `app/services/atmosphere.py` 加 `bedd_pressure_kpa`（⚠️ **不回落标准** ⇒ 能分辨「项目填没填」）+ `resolve_atmosphere_basis`（`(Pa, 来源)`）⇒ `resolve_atmosphere_pa` 改委托 ⑤ 前端加「**用项目 BEDD 基准气压**」勾选框（勾 ⇒ **不发** `pressure_kpa`、发 `project_id`；气压框置灰）+ 结果卡显示**生效基准**与来源 ⑥ **零迁移**（纯计算端点 ⇒ 基准是**当次计算的输入**，不是**行的属性**）|
| **根因** | **纯计算端点不落库 ⇒ 写路径扫描扫不到它** ⇒ 批 L 把「基准接项目 BEDD」当成**写路径**的活儿做 ⇒ 一路漏到批 N 查「零调用方」才看见 ⇒ 新解法 `docs/solutions/workflow-patterns/compute-endpoint-skips-project-basis-because-it-does-not-write.md` |
| **测试** | 后端 **+8 例**（`tests/api/v1/test_psychro_saturation_project_basis.py` · 默认/显式/项目 BEDD/无气压回落/**显式压过项目**/**无权 404**（⚠️ **必须用 `strict_client`** —— `client` fixture 把守卫 mock 成永远 True ⇒ 守卫测试**恒绿**）/ 授权 200/契约棘轮「`pressure_kpa` **不得必填**」）· 前端 **+4 例** ⇒ **变异自证 4 处实测全红**（项目优先于显式 / 项目基准写死标准 / 去掉守卫 / 前端总是发 `pressure_kpa`）|
| **闸门（车道逐条列名）** | 默认 **6843 passed**（205 skipped · 8 deselected · 1 xfailed · 867 s · 批 N 6835 ⇒ **+8**）· **pcs_test 103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1198 passed**（135 files · 批 N 1194 ⇒ **+4**）· ruff 0 · SAST 0 · 裸字段 **71 ≤ 71** · `--check-baseline` **无漂移**（baseline 已滚）· 迁移幂等 **0 violations / 153** · 文档闸 + 台账闸 RC=0（**还开 54 / 已闭 188 / 归档 165**）· 模块依赖图已重生成 · 告警规则 RC=0 · 镜像扫描 RC=0（应用层未处置 0）· **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_014`（本批**无迁移**）|
| **浏览器回归** | login 200 + dashboard 渲染 · `/psychro/saturation-water-content` 三个 testid 在 · 勾选 ⇒ 气压框**置灰**（`disabled=true`）· 结果卡「生效基准 **101.325 kPa**」+ 来源标签「标准大气压」· 8 条路由可达 · 控制台 **0 error** · `mock-login` + meta 端点**全 200 · 零 404**|
| **文档** | 新解法（见上）· 手册 **§3.10.1**（饱和水含量的基准大气压 · 含优先级表 + 守卫说明）· `CHANGELOG.md` 批 O 条目（对外可见变化 4 条）· 计划 §执行结果 + §尚未解决的问题（执行后 6 条）· 台账闭 **TODO-268** · QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-o.md`（本地 · gitignore）|
| **提交（未 push）** | `6fe89ab` feat(backend · 代码+测试+契约) · 本 commit docs(batch-o) · 待发 docs(wolf · buglog `bug-2320` + STATUS）⇒ ⚠️ **`origin/main` 仍是 `4c97f7ed`（批 M）**|

**更早**：第 87 轮批 N = **TODO-265/266/267** · 第 86 轮批 M = **TODO-264**（写入时钉死基准 · 迁移 `p10_014`）· 第 85 轮批 L = **TODO-260~263** · 第 84 轮批 K · 第 83 轮批 J · 第 82 轮批 I · 第 81 轮批 H · 第 80 轮批 G · 第 79 轮批 F · 第 78 轮批 E · 第 77 轮批 D · 第 76 轮批 C · 第 75 轮批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 N + 批 O 的 push**（⚠️ **两批共 6 个 commit 未 push** ⇒ `origin/main` 仍 `4c97f7ed`）⇒ ⇒ ⇒ 需用户授权。
2. ⏭ **merkel 端点的守卫用例**（批 N 遗留）：`POST /api/v1/cool-tower/merkel` 的 200 用例走**默认 `client`** ⇒ 守卫被 mock ⇒ **恒绿** ⇒ 该端点守卫**从未被测到** ⇒ 补法 = 换 `strict_client` + `grant_project` + 一条**无权 ⇒ 404**。**归属 = TODO-128**（全测试迁移 `strict_client`）。
3. ⏭ **批 K 的 5 条残余**仍在（K-4 是 **WARN ⇒ 不拦入库**（要拦须另裁）· K-2 只做了交付物进度页 · K-6 「手动 rev 有效序列」**无运行时校验** · PG 车道有一条时序敏感 ws 用例 ⇒ 车道**顺序**跑）。
4. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ **旧裁决未被推翻** ⇒ 要改**须先写计划**。
5. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
6. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
7. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**。
8. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
9. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
10. ⏭ **merkel 端点接前端**（批 N 只给 API ⇒ 冷却塔结果页**仍不调用**它 ⇒ `merkel_integral` 仍是客户端填的值）⇒ 属**独立批次**（前端接线 + 落库口径）。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **PG 车道有一条时序敏感的 ws 用例** ⇒ **别与默认车道并发解读 PG 读数**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（批 M 重跑过一次；批 N 首跑 1 failed = docs 闸门当时还红 ⇒ 修完**全量重跑**）。
  ⚠️ **后台跑测试要用 `run_in_background` 且别接 `| tail`**（管道缓冲 ⇒ 输出文件到结束才落盘；看着像「死了」）。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；
  `check_openapi_payload_coverage.py` 同理（仓库根 ⇒ `ModuleNotFoundError: app`）⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
  ⚠️ **`alembic` 走 `uv run python` ⇒ 裸 `python3` 会缺 `psycopg`**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（批 N/O 各加了 import ⇒ docs 闸门红 ⇒ 重生成才绿）。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实（批 L：6 ⇒ 实测 16；批 M：四个模块写死 ⇒ 实测**只一处**；批 N：一条 TODO 里**两件不同的事**；批 O：**纯计算端点不落库 ⇒ 写路径扫描扫不到**）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
