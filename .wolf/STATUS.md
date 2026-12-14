# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-14（第 **116** 轮 ·
> **TODOS 清理计划 批 1 + 批 2 落地完毕**（含整分支评审的**修复轮**）⇒ 四条车道全绿 ·
> **CRITICAL 0 · HIGH 0** ⇒ **全部交人项已裁决**（2026-12-14）⇒ 台账 **还开 28 条** / **已闭 242 条**
> ⇒ ⚠️ **只在 `main`（本地）· 未 push**
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ **清理计划 51 条的代码部分已落地** ⇒ ✅ **全部交人项已裁决**（2026-12-14 · 本轮）
⇒ ⇒ ⇒ **下一段 = 按裁决实施**（裁决单**不产代码** ⇒ 实施另开一批）：

1. ⭕ **实施批 · 后端小批（可先做）**：`TODO-295` ①另存 `file_sha256` 列（**需迁移** ⇒ 两库各跑一次
   `alembic check`）· `TODO-291` #10 域码 + 补进 meta 词表（**兼容**：旧码过渡期同时保留）·
   `TODO-291` #8 以代码为准（改注释/描述 · 零行为变化）· `TODO-294` 批量端点跨项目改 **404**（**滚契约**）
2. ⭕ **实施批 · 纯前端小批**：`TODO-296` 三个计数全显示（零值也显示）· `TODO-291` #9 矩阵闸比对
   ⇒ ⚠️ #9 **可能拦下现有用法** ⇒ 实施前**先跑存量矩阵比对**（不匹配 ⇒ 那是数据债 ⇒ 登记，别放宽闸）
3. ⭕ **实施批 · 大件（要单独排时间窗）**：`TODO-220` 升 react-router v7（**必须连带浏览器回归**：53 路由逐条 200）·
   `TODO-287` 换 **trixie**（两个 Dockerfile + 重解 digest + **全量回归**；按 **trivy** 口径）·
   `TODO-026` 按仓内 **12 类**全做 `data_sheet_json`（**须登记 SPEC 修订**）· `TODO-040` 图形层 + 拓扑持久化端点
4. ⭕ **实施批 · 有序依赖**：`TODO-238` →（`TODO-240` 新增发布端点并挂闸）⇒ **顺序 238 → 240**
5. ⭕ **实施批 · 配置面**：`TODO-206` 挂 config 资产（**须定 `ProjectTemplate.status` 与 `ConfigAsset.status` 的单一真相源**）·
   深审代录闸 ⇒ 落地 `customer_approval_config`（按项目配置）· `TODO-219` 开 autoescape（**连带删 `sast_exemptions.json` 那条豁免**，否则 C2 红）
6. ⭕ **实施批 · 镜像**：`TODO-292` 构建镜像**排除 vendored Rust GUI 目录**（+ 扫描闸说明）·
   `TODO-293` pip 自身 6 条 CVE
7. ⭕ **交人残留（**非代码**）**：`TODO-224` 备份（本版本**不实现** ⇒ 已记档 · **RPO 无界 = 已知接受的风险**）·
   `TODO-225` 告警（维持现状 ⇒ **SPEC 第 6 条验收不达成**）· `TODO-226` 应急联系人（**只填角色 · 实名不许代填**）·
   `TODO-148` 内网网段（本版本 AI 仅占位 ⇒ 内容不填）· `TODO-150` AI 权限（**等 ADR-0050 落地** ⇒ 串行）
8. ⭕ **另立一轮**：`TODO-280` PG 车道 WS 用例**偶发红**（偶发率未量）· `TODO-167` 余 `src/mocks/` 36 + `env.ts` 4 ⇒ 保留
9. ⭕ **`TODO-286`** —— RBAC 审计/限流现居 api 层 ⇒ 裁决**维持现状** ⇒ 真需要时再下沉到 `services`（不是 core）

---

## ✅ Done（第 116 轮 · **裁决轮** · 2026-12-14 · **本地未 push**）

| 段 | 落地 |
|---|---|
| **裁决 · C4 十八项** | 全部填入 `docs/ce-decisions/2026-12-13-c4-decision-sheet.md`「裁决记录」表（逐条附**错则代价**）⇒ **零代码改动**（裁决单**不产代码**）⇒ 实施另开一批 |
| **裁决 · 六条开条目** | 新增 `docs/ce-decisions/2026-12-14-open-item-rulings.md`：`295` ①另存 `file_sha256` 列 · `291`#8 以代码为准 · #9 矩阵闸比对 · #10 域码 + 补进 meta 词表 · `294` 批量端点改 **404** · `296` 三个计数全显示 |
| **台账补开** | `TODO-294` 原先**只在 `TODO-192` 闭条里一句登记** ⇒ 台账闸 C6 判**幽灵行** ⇒ **补开独立条目 + 正文** ⇒ 台账 27 → **28** 开（`check_todo_ledger.py` exit 0）|
| **commit** | `68f3cc22`（+ `.superpowers` 台账的裁决段 · gitignored）|

---

## ✅ Done（第 115 轮 · 清理计划 批 1 + 批 2 + 修复轮 · 2026-12-14 · **本地未 push**）

| 段 | 落地 |
|---|---|
| **批 1（13 条）** | 计划前 13 条 + 迁移 `p10_017/018/019`（词表改名 ⇒ **按词表枚举落点** · bug-2368）+ 守卫统一 + 知识库 3 份 |
| **批 2（22 条）** | `141 145 144 280 237 235 236 155 100 282 092 138 239 243 278 167 109 244 098 223 146 259` ⇒ 含 **cerebrum 清退**（127 298 → 55 616 字符 · ≈21 864 tok ≤ 24 000 · **0 条内容丢失**）|
| **整分支评审** | 范围 `84994f31..ca88f4b1` ⇒ 2 IMPORTANT + 1 上调 MINOR + 1 MINOR + 1 残留 ⇒ **全部先红后绿**修完 ⇒ **CRITICAL 0 · HIGH 0** |
| **① 去重删行**（bug-2376）| worker dup 分支**不再删行** ⇒ 改**就地改指针行**（新列 `dup_of` · 迁移 `p10_020`）⇒ 202 的 id **不再永久 404** ⇒ `_resolve_artifact()` 跟到成品（链长上限 + 环保护）|
| **② 覆盖已交付文件**（bug-2377）| `store_rendered` 改「**先查后渲**」⇒ 重复生成**不渲染不落盘** ⇒ 已交付文件原样不动 |
| **③ WS 握手期泄漏 sink**（bug-2378）| `accept()` **移进 `try:`** ⇒ finally 必跑（⚠️ 窗口是**本批自己**开的 ⇒ 不延后）|
| **④ 前端错误文案**（bug-2379）| 删自抄的 `errorText` ⇒ 用共享 `src/api/errors.ts` ⇒ 后端中文原文不再被顶掉 |
| **⑤⑥ 延后/残留** | `TODO-296`（导入向导丢两个计数）· `TODO-295`（`verify` 的 `match` 恒 false · **不代裁**）|
| **⑦ 车道自曝①** | ORM 加 `dup_of` ⇒ 紧凑对照表过期 ⇒ 默认车道红 ⇒ `gen_compact_orm.py` 重生成（`4da6d0b1`）|
| **⑧ 车道自曝②**（bug-2380）| `p10_020` 引擎级用例的「UNIQUE 反例」在**外层事务未提交**时插 ⇒ **自死锁** ⇒ **PG 车道挂死 600 s** ⇒ 改**分段事务**（`ae91e316`）⇒ 孤立 schema 手工 `DROP SCHEMA … CASCADE` |
| **⑨ 批末闸门** | 车道 **4 条全 exit 0**：默认 **7662 passed**（20:41）· PG **63**（87.9 s）· E2E **56**（26.9 s）· 视觉 **4**（9.0 s）⇒ 闸门全 0 ⇒ 前端 typecheck/lint 0 · vitest **147 文件 / 1297 测试** ⇒ 浏览器 **53 路由全 200** · 控制台无 error ⇒ `.gstack/qa-reports/qa-report-pcs-backend-2026-12-14-todos-cleanup-batch2.md`（本地 · gitignored）|
| **⑩ 台账/文档** | `TODOS.md` 25 → **27** 开（`check_todo_ledger.py` exit 0）· 知识库 **5 份** · buglog **537** 条 |
| **⑪ 两库一致** | `pcs` 与 `pcs_test` **各起独立进程** ⇒ 直查 `alembic_version` = **`p10_020`** ⇒ `alembic check` 各 exit 0 ⇒ 直查 `information_schema` ⇒ `dup_of` uuid/nullable YES ⇒ 幂等脚本 exit 0 |

---

## Context

- 分支 `main` · **本地未 push**（`origin/main` 仍 `4aa24eaf`）⇒ 本轮 44+ commits 待推。
- ⚠️ **PG 车道与 E2E 车道互斥**（同一库 `pcs_pgtest`）⇒ **严格串行**（PG 先 · E2E 后）⇒ 入口**只有**
  `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 标记在默认车道被**静默 skip**）。
- ⚠️ **PG 车道挂死**只有 `FAIL: PG 车道挂死（墙钟 600s）` + `...` ⇒ **无断言消息** ⇒ 先怀疑**新写的引擎级用例**
  ⇒ ⚠️ **被墙钟杀掉不走 `finally`** ⇒ 隔离 schema 会留在 `pcs_pgtest` ⇒ 手工 `DROP SCHEMA iso_* CASCADE`。
- ⚠️ **pytest 输出被重定向时块缓冲** ⇒ 日志**落后**真实进度 ⇒ **像卡住其实在跑**（本会话误判两次）。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**）
  ⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · **永不用** `Config.set_main_option('sqlalchemy.url', …)`。
- ⚠️ **改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`**（否则默认车道红）· **改契约 ⇒ 滚 `openapi-baseline.json`**
  · **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **跑车道时别并发别的 CPU 任务**（假红都是**墙钟型** ⇒ 先怀疑争用；**值型断言 ⇒ 真缺陷**）⇒ **假红必须独占复跑**
  ⇒ **闸门脚本别与车道并发**；只读文档检查不碰 DB ⇒ 可并发。**跑测试时别改源码** · `.env` 口令**不上命令行**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮**做一次变异**看它红 ⇒ **变异不许改活仓库文件** ⇒ 用**运行时插件**。
- ⚠️ **规则类知识在 `.wolf/cerebrum.md`** ⇒ 按主题查别通读 · 新教训并进已有条目（**零新条目**）· **归档 ≠ 作废** · **别用行号引用**。
- ⚠️ **计划台账** `.superpowers/sdd/2026-12-12-todos-cleanup-plan/progress.md`（gitignored）
  ⇒ **10 条 `Ruling:`**（各带「错则代价」）⇒ **删了就没记录** ⇒ 暂不删。
