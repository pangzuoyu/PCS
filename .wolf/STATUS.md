# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-14（第 **117** 轮 ·
> **裁决实施批 A 落地完毕**（4 个任务 + 整分支评审**修复轮**）⇒ 四条车道全绿 ·
> **CRITICAL 0 · HIGH 0** ⇒ 台账 **还开 28 条** / **已闭 244 条**
> ⇒ ⚠️ **只在 `main`（本地）· 未 push**
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ **裁决实施批 A（后端小批）已落地并通过批末闸门** ⇒ ⇒ ⇒ **下一段 = 剩余实施批**：

1. ⭕ **实施批 · 纯前端小批**：`TODO-296` 三个计数全显示（零值也显示）· `TODO-298` 评审 7 条 MINOR
   （404 写法 / 前端错误信封 / 词表 message 质量 / 契约 404 体 schema / mock 覆盖）·
   `TODO-291` #9 矩阵闸比对 ⇒ ⚠️ #9 **可能拦下现有用法** ⇒ 实施前**先跑存量矩阵比对**
   （不匹配 ⇒ 那是数据债 ⇒ 登记，别放宽闸）
2. ⭕ **实施批 · 大件（要单独排时间窗）**：`TODO-220` 升 react-router v7（**必须连带浏览器回归**：53 路由逐条 200）·
   `TODO-287` 换 **trixie**（两个 Dockerfile + 重解 digest + **全量回归**；按 **trivy** 口径）·
   `TODO-026` 按仓内 **12 类**全做 `data_sheet_json`（**须登记 SPEC 修订**）· `TODO-040` 图形层 + 拓扑持久化端点
3. ⭕ **实施批 · 有序依赖**：`TODO-238` →（`TODO-240` 新增发布端点并挂闸）⇒ **顺序 238 → 240**
4. ⭕ **实施批 · 配置面**：`TODO-206` 挂 config 资产（**须定 `ProjectTemplate.status` 与 `ConfigAsset.status` 的单一真相源**）·
   深审代录闸 ⇒ 落地 `customer_approval_config`（按项目配置）· `TODO-219` 开 autoescape（**连带删 `sast_exemptions.json` 那条豁免**，否则 C2 红）
5. ⭕ **实施批 · 镜像**：`TODO-292` 构建镜像**排除 vendored Rust GUI 目录**（+ 扫描闸说明）· `TODO-293` pip 自身 6 条 CVE
6. ⭕ **实施批 · 存量回填**：`TODO-297` 存量 `report_files.file_sha256` 一次性回填脚本（**不得重写文件**）
7. ⭕ **交人残留（**非代码**）**：`TODO-224` 备份（**RPO 无界 = 已知接受的风险**）·
   `TODO-225` 告警（维持现状 ⇒ **SPEC 第 6 条验收不达成**）· `TODO-226` 应急联系人（**只填角色 · 实名不许代填**）·
   `TODO-148` 内网网段 · `TODO-150` AI 权限（**等 ADR-0050 落地** ⇒ 串行）
8. ⭕ **另立一轮**：`TODO-280` PG 车道 WS 用例**偶发红**（偶发率未量）· `TODO-167` 余 `src/mocks/` 36 + `env.ts` 4 ⇒ 保留
9. ⭕ **`TODO-286`** —— RBAC 审计/限流现居 api 层 ⇒ 裁决**维持现状** ⇒ 真需要时再下沉到 `services`（不是 core）

---

## ✅ Done（第 117 轮 · **裁决实施批 A** · 2026-12-14 · **本地未 push**）

| 段 | 落地 |
|---|---|
| **Task 1**（`TODO-291` #8）| `deliverable_type` 权威词表（12 值 · 以代码为准）⇒ 注释迁移 `p10_021` · commit `eba7536e` |
| **Task 2**（`TODO-291` #10）| 403/422 改**域码**（`ROLE_FORBIDDEN` / `VALIDATION_ERROR`）⇒ 补进 meta 词表（扫描器扩到三形态）⇒ commit `9ac43b07` |
| **Task 3**（`TODO-295`）| `report_files` 另存 `file_sha256`（迁移 `p10_022`）⇒ `verify` 的 `match` 改**三态**（不再恒 false）⇒ commit `1d685dea` |
| **Task 4**（`TODO-294`）| 批量端点族跨项目 / 不存在 ⇒ **整体 404**（体不变）⇒ 失败项**逐字同形** + **按请求顺序** ⇒ 契约滚基线 + 前端收 404 ⇒ commit `775c841b` |
| **整分支评审** | 范围 `c3ca60e4..e5f133f1` ⇒ **1 Critical / 5 Important / 7 Minor / 8 declined / 10 verified-OK** ⇒ Critical+Important **同一趟修完**（每条先红后绿）⇒ commit `7d52af1d` + `e5f133f1` |
| **① Critical**（C-1）| `bulk-sync` 失败清单**按请求顺序**重建 ⇒ 跨项目条目恒排首位 = **存在性枚举向量** ⇒ 修 |
| **② I-1** | 单对象 `sync`：源记录不存在 ⇒ `LookupError` 冒泡成 **500** ⇒ 404 唯一对应「存在但在别人项目」⇒ 改 **404**（与批量失败项**同一构造点** ⇒ 不会漂）|
| **③ I-2** | 文档口径归一 + **SPEC 修订登记**（`docs/PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md`）|
| **④ I-3 / I-4** | `SOURCE_RECORD_NOT_FOUND` + `HTTP_429` 进 meta 词表（域码注册表 + **属性形态状态码**解析）|
| **⑤ I-5** | 存量 `file_sha256` 缺口 ⇒ 登记为 **`TODO-297`**（裁决 §1 要求的「显式登记」）|
| **⑥ 7 条 Minor** | 未进修复轮（规程：Minor 不进修复轮）⇒ 登记为 **`TODO-298`**（仓内留痕，报告与台账都 gitignore）|
| **⑦ 批末闸门** | 车道 **4 条全 exit 0**：默认 **7688 passed / 385 skipped**（19:45）· PG **63**（92.7 s）· E2E **56**（25.6 s）· 视觉 **4**（9.5 s）⇒ **闸门 11 条全 0** ⇒ 前端 typecheck/lint 0 · vitest **147 文件 / 1298** ⇒ 浏览器 login 200 + 6 条路由可达 + 控制台无 error ⇒ `.gstack/qa-reports/qa-report-pcs-backend-2026-12-14-ruling-batch1.md`（本地 · gitignored）|
| **⑧ 台账/留痕** | `TODOS.md` 27 → **28** 开（`check_todo_ledger.py` exit 0）· 实施台账逐字复制进 **`docs/ce-decisions/2026-12-14-ruling-batch1-implementation-ledger.md`**（`.superpowers/` 是 gitignore ⇒ 删工作区即丢记录）|
| **⑨ SDD 工作区** | `2026-12-14-ruling-implementation-batch1/` **已删**（记录已落 `docs/`）⇒ 兄弟工作区**未动** |

---

## Context

- 分支 `main` · **本地未 push**（`origin/main` 仍 `4aa24eaf`）⇒ 本轮 40+ commits 待推。
- ⚠️ **PG 车道与 E2E 车道互斥**（同一库 `pcs_pgtest`）⇒ **严格串行**（PG 先 · E2E 后）⇒ 入口**只有**
  `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 标记在默认车道被**静默 skip**）。
- ⚠️ **PG 车道挂死**只有 `FAIL: PG 车道挂死（墙钟 600s）` ⇒ **无断言消息** ⇒ 先怀疑**新写的引擎级用例**
  ⇒ ⚠️ **被墙钟杀掉不走 `finally`** ⇒ 隔离 schema 会留在 `pcs_pgtest` ⇒ 手工 `DROP SCHEMA iso_* CASCADE`。
- ⚠️ **pytest 输出被重定向时块缓冲** ⇒ 日志**落后**真实进度 ⇒ **像卡住其实在跑**（本会话误判两次）。
  ⚠️ 且 **`setsid nohup … &` 起的进程会被杀** ⇒ 长跑车道用 Bash 工具的 `run_in_background`（别用 setsid）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**）
  ⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · **永不用** `Config.set_main_option('sqlalchemy.url', …)`。
- ⚠️ **改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`**（否则默认车道红）· **改契约 ⇒ 滚 `openapi-baseline.json`**
  · **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **跑车道时别并发别的 CPU 任务**（假红都是**墙钟型** ⇒ 先怀疑争用；**值型断言 ⇒ 真缺陷**）⇒ **假红必须独占复跑**
  ⇒ **闸门脚本别与车道并发**；只读文档检查不碰 DB ⇒ 可并发。**跑测试时别改源码** · `.env` 口令**不上命令行**。
- ⚠️ **OSV 扫描靠外网** ⇒ 偶发 `curl (55/56) SSL_read: unexpected eof` ⇒ 镜像闸**假红** ⇒ **重试**即可（≠ 代码缺陷）。
- ⚠️ **规则类知识在 `.wolf/cerebrum.md`** ⇒ 按主题查别通读 · 新教训并进已有条目（**零新条目**）· **归档 ≠ 作废** · **别用行号引用**。
- ⚠️ **计划台账** `.superpowers/sdd/2026-12-12-todos-cleanup-plan/progress.md`（gitignored）
  ⇒ **10 条 `Ruling:`**（各带「错则代价」）⇒ **删了就没记录** ⇒ 暂不删。
