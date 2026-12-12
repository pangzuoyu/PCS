# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-12（第 **111** 轮 · **批 A3-3**
> = `core` 零向上依赖 + allowlist 删除 + 行为回归 · **已闭**）
> ⇒ ⇒ ⇒ 台账**新登记 1 条**（`TODO-286`）⇒ 还开 **52** 条 · 已关闭 **208** 条
> ⇒ ⇒ ⇒ ✅ **已 push**（`origin/main` = `3a7e7e60` · 代码 commit `cff4abba`）
> ⇒ ⇒ ⇒ 批末闸门**全绿**（五车道 7448/103/57/40/4 · 闸门 12 道 exit 0 · 前端 141 文件 1249 测试
> · 浏览器回归 51 路由全 200 · 变异自证 4/4 打红）⇒ **CRITICAL / HIGH / MEDIUM = 0**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 A3 整体闭合**（A3-1 / A3-2 / A3-3 三段各自过闸门）⇒ ⇒ ⇒ **下一段待用户开题**：

1. ✅ **批 A3-1 ~ A3-3 的 34 个 commit 已 push**（`origin/main` = `3a7e7e60`）⇒ ⇒ ⇒ 批 A3 **整体已上远端**
2. ⭕ **`TODO-167`** 仍 🟡 —— `src/pages` 已清零（裸 `PROJECT_ID` = **0**），余 `src/mocks/` 36（**mock 本地常量**）
   + `env.ts` 4（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名只剩文档收益）⇒ **本条保留**
3. ⭕ **`TODO-280`** —— PG 车道 WS 用例**偶发红**（A3-1 首跑红 · 复跑绿；A3-2 / A3-3 本批 PG 车道全绿）
   ⇒ **偶发率仍未量** ⇒ 另立一轮
4. ⭕ **`TODO-221`** —— 镜像扫描系统层 **28 条 HIGH/CRITICAL** ⇒ 根因 = **基础镜像没钉 digest** ⇒ 本批只跑闸门
5. ⭕ **`TODO-285`** —— `CLAUDE.md` 的 SAST / 镜像扫描路径写成 `pcs-backend/scripts/…` ⇒ 实际在**仓根** `scripts/`
   ⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ **假绿** ⇒ 改 `CLAUDE.md` **需授权**
6. ⭕ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
7. ⭕ **`TODO-286`**（本批新登记）—— RBAC 审计 / 限流现居 **api 层** ⇒ 若日后 **worker** 也要写
   ⇒ ⇒ ⇒ 不能 import `api`（层规则）⇒ ⇒ ⇒ 那时**下沉到 `services`**（不是 core ⇒ core 不做 I/O）

---

## ✅ Done（第 111 轮 · 批 A3-3 · 2026-12-12 · ✅ **已 push**）

| 任务 | 落地 |
|---|---|
| **A3-T3-a · 搬出 `core`** | `app/api/v1/_rbac_audit.py`（RBAC 审计 / 限流 / 车道隔离判据 / best-effort user_id）· `app/api/v1/_exception_handlers.py`（`install_exception_handlers` · 5 类 handler）⇒ ⇒ ⇒ `app/core/errors.py` 只剩 `PcsError` / `ErrorResponse` / `_truncate_deep`（**185 行**）⇒ ⇒ ⇒ 12 个文件 import 直接改指新路径 ⇒ **不留 shim** ⇒ 漏改是响亮的 ImportError |
| **A3-T3-b · 构造注入** | `AIAuditMiddleware(app, *, enqueue_audit=…, derive_user_id=…)` ⇒ 两个参数**必填无默认值** ⇒ 忘了注入 = **启动即炸**（`TypeError`）⇒ 不静默降级 ⇒ `app/main.py` 注入**晚绑定包装** `_enqueue_ai_audit_log`（实现**调用时**才从 `services` 取）⇒ ⇒ ⇒ 测试可桩**定义处**（避开 bug-2162 的「桩定义处对消费者无效」陷阱）|
| **A3-T3-c / T4-c** | `core/acl.py` 注释**去指称**跨层路径（点名 = 腐烂的种子）· 两条口径写进守卫 docstring（① 带行为的类留 services · 纯数据下沉 core/schemas ② `workers` 是顶层 ⇒ 任务名在 `app/core/task_names.py`）|
| **A3-守卫** | `_ALLOWED_CORE_CROSS_LAYER` **整个删除** ⇒ `core` 规则变成**真禁** ⇒ 新增 `test_core_does_not_import_upper_layers`（`ast.walk` ⇒ 函数内懒导入也算）⇒ ⇒ ⇒ 生成图里 `core --> db` / `core --> services` 两条边**消失** |
| **A3-行为回归** | 新增 `tests/api/v1/test_a3_3_layering_regression.py`（**7 例**：注入必填 / 缺依赖抛 TypeError / handler 已出 core / core 只剩纯数据 / AST 扫无向上 import / 403 仍写审计行 / 车道隔离早退不写）· `tests/test_rbac_audit.py` **只换 patch 目标**（不重写）|
| **A3-批末闸门（逐条列名）** | **五车道**：默认 **7448 passed / 363 skipped / 8 deselected / 1 xfailed**（A3-2 基线 7441 ⇒ **+7**）· pcs_test **103 passed** · PG **57 passed** · E2E **40 passed** · 视觉 **4 passed**（PG/E2E **严格串行**）· **闸门 12 道**：台账 exit 0（开 **52** / 闭 208 / 归档 184）· 文档 exit 0（55 路由）· SAST exit 0（**仓根** `scripts/` · HIGH 1 = 豁免 `TODO-219`）· 告警规则 exit 0 · 载荷覆盖 exit 0（裸字段 71 = 基线）· G-08 exit 0 · API drift exit 0 · 迁移幂等 0/155 · 镜像扫描 exit 0（应用层 0 条）· **ruff 32 = HEAD 基线 · 净增 0** · **`alembic check` 两库各一独立进程 exit 0**（`pcs`/`pcs_test` 均 `p10_016 (head)` + **直查库**确认两库确为不同库）· **前端**：typecheck clean · lint clean · vitest **141 文件 / 1249 测试** · **浏览器回归**：login 200 · dashboard 渲染 · **51 路由全 200** · 零 console error · 零 404 · **变异自证 4/4 红**（`/tmp` 运行时插件 · 仓库零改动）⇒ **CRITICAL / HIGH / MEDIUM = 0 · LOW 2** |
| **A3-文档 / 台账** | `TODOS.md` **新登记 `TODO-286`**（+ 两处声明计数同步）· `docs/solutions/testing-issues/layer-guard-must-allowlist-real-cycles.md` §8（allowlist 是**分期** · 两种正解 · 注入必填 · **patch 目标随注入点变** · 三条教训）· `docs/architecture/module-dependencies.md` **重生成** · 计划文档补「A3-3 落地实况（与计划的偏离）」+ 尚未解决第 7 条**划掉** + 新增第 8 条 · `pyproject.toml` importlinter 注释补「**零例外**」· buglog **`bug-2362`**（`fix_commit` = `cff4abba`）· QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a3-seg3.md`（本地 · `.gstack/` 已 gitignore）|
| **提交（✅ 已 push）** | `cff4abba`（代码 + 测试 + 契约 docstring + 台账 + 文档 · pre-commit 闸门全绿）· `3a7e7e60`（buglog 回填 + STATUS）|

**更早**：第 110 轮批 A3-2 = **schemas 下沉 + enums 全量迁移 + 七层守卫** · 第 109 轮批 A3-1 = **前端项目作用域收口 + 顶栏工作区选择器**（均已 push）· 第 108 轮批 A2 段二 = **分层守卫加 `db` 层** · 第 107 轮批 A2 段一 · 第 106 轮批 T1 · 第 105 轮批 S2m · 第 104 轮批 S2l · 第 103 轮批 S2k（已 push）· 第 102 轮 S2j · 第 101 轮 S2i · 第 100 轮 S2h · 第 99 轮 S2g · 第 98 轮 S2f · 第 97 轮 S2e · 第 96 轮 S2d · 第 95 轮 S2c · 第 94 轮 S2b · 第 93 轮 S2 · 第 92 轮 S1 · 第 91 轮 R · 第 90 轮 Q · 第 89 轮 P · 第 88 轮 O · 第 87 轮 N · 第 86 轮 M · 第 85 轮 L · 第 84 轮 K · 第 83 轮 J · 第 82 轮 I · 第 81 轮 H · 第 80 轮 G · 第 79 轮 F · 第 78 轮 E · 第 77 轮 D · 第 76 轮 C · 第 75 轮 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`3a7e7e60`**（批 S2l ~ A3-3 的 34 个 commit **已 push**）⇒ ⇒ ⇒ 实时条数看 `git log --oneline origin/main..HEAD`（**别在文档里手写条数**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**；`check_openapi_payload_coverage.py` 同理（它 `import app`）⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`check_sast.py` / `scan_image_vulns.py` 在仓库根 `scripts/`**（⚠️ `CLAUDE.md` 写错 ⇒ `TODO-285`）；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（假红都是**墙钟型**断言 ⇒ 先怀疑争用；**值型断言 ⇒ 那就是真缺陷**）⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。
- ⚠️ **闸门脚本别与任何车道并发跑**；只读文档类检查不碰 DB ⇒ 可与车道并发。**跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）。⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 等锁）⇒ **严格串行**。
- ⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 把 `ps` 换成截断格式化器 ⇒ 用 **`rtk proxy ps`**；判活直接盯**日志 mtime** + **字节增长**。**`pytest -q` 百分比会因缓冲滞后** ⇒ 别按百分比估 ETA。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ 假绿）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异不许改活仓库文件** ⇒ 用**运行时插件**（进程内改 `Path.read_text` 读到的内容 ⇒ 仓库零改动）⇒ ⚠️ 变异要带**锚点断言**（锚点找不到 ⇒ 直接 fail ⇒ 证据不成立）。
- ⚠️ **规则形状（禁 / 允许）由实测依赖图决定** ⇒ ⇒ ⇒ 真例外**显式 allowlist + 写明原因 + 写明何时还** ⇒ ⇒ ⇒ **不许为了让守卫变绿而改坏生产代码**。
- ⚠️ **「层」的判定口径（有无 `__init__.py`）要与守卫的层清单同源** ⇒ 否则「图少一层 / 图说一套、守卫做一套」且**没有任何闸门能发现**（图照样生成、`--check` 照样绿 ⇒ **假绿**）。
- ⚠️ **依赖倒置是破「叶子层 → 上层」的正解**：要么**搬走**（I/O 承载的代码不配住 `core`）⇒ 要么**构造注入**（叶子层只留协议，参数**必填**）⇒ ⇒ ⇒ **注入改造会改变测试的 patch 目标** ⇒ ⇒ ⇒ **fixture 必须显式依赖** patch fixture（不靠 autouse 的隐式顺序）。
- ⚠️ **ruff 的 line-length 把 CJK 宽字符算 2** ⇒ 98 个字符的 docstring 行会超 E501 ⇒ 拆行比删字更稳。**搬文件引发的 import 排序回归要一次 `--fix --select I001` 收干净**，再与 HEAD 基线**逐类计数**对齐（不能只看总数）。
- ⚠️ **占位值 = 假绿的温床** ⇒ 任何「拿不到真值就用一个常量顶上」的地方 ⇒ 先问「**这个常量在测试里会不会命中 mock？**」。
- ⚠️ **规则类知识都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**。⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的** ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）。
