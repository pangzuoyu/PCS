# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **87** 轮 · **批 N** =
> **解决批 M 残余 3 条** —— TODO-265 / 266 / 267）
> ⇒ 台账还开 **55** 条 · ✅ **批 I~M 已 push**（`origin/main` = `4c97f7ed`）· ⚠️ **批 N 未 push**
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 87 轮 · 批 N · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **N-1 · TODO-265**（快照列暴露到 API）| `StreamResponse.atmosphere_pa` + `StreamStatePointResponse.atmosphere_pa`（**可选 · 可空** ⇒ 存量 `NULL` 行**不会 500**）⇒ ⚠️ **零业务代码改动**（两个响应 builder 早就按 ORM 列**全量**塞了 ⇒ 只要 schema 声明字段就透出）· 契约四件套重生成 + baseline 滚动（裸字段 **71 ≤ 71**）· 前端物流列表加「**基准 (kPa)**」列（`null` ⇒ 「—」= **未钉死**，**不是**「标准大气压」）+ CSV 导出同列（屏幕与导出一致）· seed `s-101` 补 `atmosphere_pa: 90000`（其余行无 ⇒ 覆盖「—」分支）|
| **N-2 · TODO-266**（两种基准并存）| **裁决 = 接受并存**（现状即设计 · 每行自解释）⇒ ⚠️ 候选②「禁止改 BEDD 气压」= **限制用户**（错值永远改不掉）⇒ ⇒ ⇒ **须先写计划 + 用户批准** ⇒ 本批**不做**· `app/services/atmosphere.py` docstring 的「⚠️ 批 M 的残留」段改写为「**已裁决：接受这个语义**」· 手册 §3.2.3「基准 (kPa) 列是什么」|
| **N-3 · TODO-267**（merkel / flash helpers 零生产调用方）| ① ⚠️ **实测平反 flash 三个 helper**：「零调用方」是**设计意图**（docstring 明写「供 psychro 单元测试引用」+ **V1.2 D2 接口冻结**）+ **生产路径已有**（psychro 自己的 `saturation_water_content_service`）⇒ ⇒ ⇒ 接进去 = **造第二条重复路径** ⇒ ❌ **不接** ⇒ 改为 docstring 标注「stub · P6-18 之前 · 无生产调用方是设计意图」；② ✅ **merkel 真接线**：`POST /api/v1/cool-tower/merkel`（`MerkelRequest` / `MerkelResponse`）⇒ 基准取**项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ 响应回显 `atmosphere_pa`；③ ⚠️ 台账「Excel 饱和水含量」= **误写**（全仓无此导出）⇒ 不追 ⇒ 附带**新开 TODO-268**|
| **测试** | 后端 **+10 例**（暴露 5 · 含**契约棘轮「不得必填」** · merkel 端点 5 · 含「非标准基准 ⇒ 结果 ≠ 标准基准」）· 前端 **+1 例** ⇒ 默认车道 **6835**（批 M 6825 ⇒ +10）· **变异自证 3 处实测全红**|
| **闸门（车道逐条列名）** | 默认 **6835 passed**（205 skipped · 8 deselected · 1 xfailed · 786 s）· **pcs_test 103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1194 passed**（135 files）· ruff 0 · SAST 0（高危未处置 0）· 裸字段 **71 ≤ 71** · `--check-baseline` **无漂移** · 迁移幂等 **0 violations / 153** · 文档闸 + 台账闸 RC=0（**还开 55 / 已闭 187 / 归档 164**）· 模块依赖图已重生成 · 告警规则 RC=0 · **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_014` + 两表 `atmosphere_pa` 在列（本批**无迁移**）|
| **浏览器回归** | login 200 + dashboard 渲染 · `/sim/streams` **「基准 (kPa)」列可见**（90.000 kPa / 其余「—」）· 7 条路由可达 · 控制台 **0 error** · `mock-login` + meta 5 端点**全 200 · 零 404**|
| **文档** | 新解法 `docs/solutions/workflow-patterns/zero-caller-helper-may-be-a-frozen-stub.md`（零调用方 ≠ 死代码）· 手册 §3.2.3 · `CHANGELOG.md` 批 N 条目（对外可见变化 5 条）· 计划 §执行结果 + §尚未解决的问题（执行后 8 条）· 台账闭 3 条 + **新开 1 条**（TODO-268）· QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-n.md`（本地 · gitignore）|
| **提交（未 push）** | `5faeda5e` feat(backend · 代码+测试+契约) · `a269793c` docs(batch-n) · 本 commit docs(wolf · buglog `bug-2317/2318/2319` + STATUS）⇒ ⚠️ **`origin/main` 仍是 `4c97f7ed`（批 M）**|

**更早**：第 86 轮批 M = **TODO-264**（写入时钉死基准 · 迁移 `p10_014`）· 第 85 轮批 L = **TODO-260~263** · 第 84 轮批 K = **TODO-260~263 的来源批** · 第 83 轮批 J = **245/246/247/258** · 第 82 轮批 I = **255/256/257** · 第 81 轮批 H = **252/253/251** · 第 80 轮批 G = **254** · 第 79 轮批 F = **250** · 第 78 轮批 E = **248+249** · 第 77 轮批 D = **230+233** · 第 76 轮批 C = **035** · 第 75 轮批 B = **034** · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 N 的 push**（⚠️ **未 push** ⇒ `origin/main` 仍 `4c97f7ed`）⇒ ⇒ ⇒ 需用户授权。
2. ⏭ **TODO-268** 🟢（本批新开）：psychro 饱和水含量端点/页面**不接项目 BEDD 基准**（用户手填 · 默认 101.325）⇒ ⇒ ⇒ 独立契约变更 ⇒ ⇒ ⇒ 单独一批。
3. ⏭ **批 K 的 5 条残余**仍在（K-4 是 **WARN ⇒ 不拦入库**（要拦须另裁）· K-2 只做了交付物进度页 · K-6 「手动 rev 有效序列」**无运行时校验** · PG 车道有一条时序敏感 ws 用例 ⇒ 车道**顺序**跑）。
4. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ **旧裁决未被推翻** ⇒ 要改**须先写计划**。
5. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
6. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
7. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**。
8. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
9. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
10. ⏭ **merkel 端点接前端**（本批只给 API ⇒ 冷却塔结果页**仍不调用**它 ⇒ `merkel_integral` 仍是客户端填的值）⇒ 属**独立批次**（前端接线 + 落库口径）。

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
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（批 N 加了 2 条 import ⇒ docs 闸门红 ⇒ 重生成才绿）。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实（批 L：6 ⇒ 实测 16；批 M：四个模块写死 ⇒ 实测**只一处**；批 N：一条 TODO 里**两件不同的事**）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
