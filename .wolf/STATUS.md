# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-14（第 **115** 轮 ·
> **TODOS 清理计划 批 1 + 批 2 落地完毕**（含整分支评审的**修复轮**）⇒ 四条车道全绿 ·
> **CRITICAL 0 · HIGH 0** ⇒ 台账 **还开 27 条** / **已闭 242 条** ⇒ ⚠️ **只在 `main`（本地）· 未 push**
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ **清理计划 51 条的代码部分已落地** ⇒ **下一段待用户开题**：

1. ⭕ **交人：C4 裁决单 18 项** —— `docs/ce-decisions/2026-12-13-c4-decision-sheet.md`
   （**只列问题 + 影响，不代填**）⇒ 含 #17 vllm/numpy · #18 vendored Rust GUI（`TODO-292`）
2. ⭕ **`TODO-295`**（🟡）—— `verify` 的 `match` **恒 false**（字节 sha256 vs canonical 摘要）⇒ 三种修法**都含口径裁决** ⇒ 交人
3. ⭕ **`TODO-296`**（🟢）—— 导入向导丢 `skipped_count` / `unreliable_count` ⇒ 纯前端小批
4. ⭕ **`TODO-294`** —— 批量端点族 **207** 未归一（§1.2 划在范围外 ⇒ 登记免丢）
5. ⭕ **`TODO-287`** —— 镜像系统层残余 **6** 条 HIGH/CRITICAL ⇒ 修复只在 trixie ⇒ bookworm 内闭不了 ⇒ 交人
   ⇒ ⚠️ **系统层「= 0」的闸不下**（Debian 安全更新靠**重建镜像**吸收 ⇒ 下该闸 = 逼人做**假承诺**）
6. ⭕ **上线前置 3 项（交人）**：`TODO-224` 备份 · `TODO-225` 告警静默/升级路径 · `TODO-226` 应急联系人
7. ⭕ **`TODO-167`** 🟡 —— `src/pages` 已清零；余 `src/mocks/` 36（mock 本地常量）+ `env.ts` 4（零消费者）⇒ 保留
8. ⭕ **`TODO-280`** —— PG 车道 WS 用例**偶发红** ⇒ 偶发率未量 ⇒ 另立一轮
9. ⭕ **`TODO-286`** —— RBAC 审计/限流现居 api 层 ⇒ 若 worker 也要写 ⇒ 下沉到 `services`（不是 core）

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
