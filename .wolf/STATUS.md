# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-12（第 **114** 轮 ·
> **批 A6** = `TODO-221` 闭合（镜像**钉 digest + 构建时装安全更新** ⇒ 系统层 29 → **6**）· **本地未 push**）
> ⇒ ⇒ ⇒ 台账 **还开 51 条** · **已关闭 210 条**
> ⇒ ⇒ ⇒ ⚠️ **本地 commit 未 push**（`origin/main` = `3a7e7e60`）⇒ ⇒ ⇒ push 需另行授权
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## 🚀 Next quest

✅ **批 A6（`TODO-221`）已落地** ⇒ ⇒ ⇒ **下一段待用户开题**：

1. ⭕ **`TODO-167`** 仍 🟡 —— `src/pages` 已清零（裸 `PROJECT_ID` = **0**），余 `src/mocks/` 36（**mock 本地常量**）
   + `env.ts` 4（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名只剩文档收益）⇒ **本条保留**
2. ⭕ **`TODO-280`** —— PG 车道 WS 用例**偶发红**（A3-1 首跑红 · 复跑绿；A3-2 / A3-3 / A4 / A6 本批 PG 车道全绿）
   ⇒ **偶发率仍未量** ⇒ 另立一轮
3. ⭕ **`TODO-287`** —— 镜像系统层**残余 6 条 HIGH/CRITICAL**（gzip / libgcrypt20 / libtasn1-6 / openssl ×3）
   ⇒ **修复只在 trixie** ⇒ bookworm 内闭不了 ⇒ **交人**（换发行版 vs 显式接受 + 定期重建节奏）
   ⇒ ⚠️ **系统层「= 0」的闸不下**（Debian 的安全更新靠**重建镜像**吸收 ⇒ 下该闸 = 逼人做**假承诺**）
4. ⭕ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. ⭕ **`TODO-286`** —— RBAC 审计 / 限流现居 **api 层** ⇒ 若日后 **worker** 也要写
   ⇒ ⇒ ⇒ 不能 import `api`（层规则）⇒ ⇒ ⇒ 那时**下沉到 `services`**（不是 core ⇒ core 不做 I/O）
6. ⭕ **TODOS 清理计划（2 批 · 51 条）已过 `/plan-eng-review`** ⇒ 计划文件
   `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` ⇒ **13 条裁决（D2~D13）已落进计划**
   ⇒ ⇒ ⇒ **3 条临界缺口**（迁移回填 · `record_type` 列漏改 · CIA 打开范围）必须在本批内被测试/量化兜住
   ⇒ ⇒ ⇒ **尚未解决 14 条**（5 条需人裁）⇒ ⇒ ⇒ **批 1 未开工**
7. ✅ **`bug-2364` / `bug-2365` 已在批 A6 闭合** ⇒ ⇒ ⇒ 「钉 digest ≠ 修复」+「worker 镜像对闸门不可见」**都机械化**
   ⇒ ⇒ ⇒ 新守卫 `scripts/check_base_image_pin.py`（4 规则）⇒ ⚠️ **残余边界**：**compose 引用的基础镜像**
   ⇒ ⇒ ⇒ ⇒ 逐处核对（**存在性 ≠ 被用上**）

---

## ✅ Done（第 114 轮 · 批 A6 · 2026-12-12 · **本地未 push**）

| 任务 | 落地 |
|---|---|
| **A6-① 镜像** | 新增 **`pcs-backend/Dockerfile.worker`**（worker 镜像**自建** ⇒ 原先拉浮动 tag ⇒ **系统层对扫描闸门不可见** = 假绿）⇒ ⇒ ⇒ compose 改 `build:` ⇒ ⇒ ⇒ 两个 Dockerfile 的 `FROM` 钉**同一个** digest（`sha256:e5b65587…`）⇒ ⇒ ⇒ 新脚本 `pcs-backend/scripts/docker_apt_security_upgrade.sh`（**fail-closed**）⇒ ⇒ ⇒ 实测系统层 HIGH/CRITICAL **29 → 6**（**两个镜像都是 6**）⇒ ⇒ ⇒ ⚠️ 残余 6 条**只在 trixie** ⇒ 登记 **`TODO-287`** |
| **A6-② 守卫** | 新脚本 **`scripts/check_base_image_pin.py`**（仓根）⇒ 4 规则（每个 Dockerfile 必须钉 · 全部钉**同一个** · compose 引用的也钉同一个 · **每个 Dockerfile 都得被 compose 用上**）⇒ 挂进 `check_docs_complete.sh` 第 **⑨** 段 ⇒ 用例 **19 条**（含 2 处变异自证）⇒ `scan_image_vulns.py` 加 **`--system-only`**（worker **不烤应用层** ⇒ 空清单是**事实**不是漏扫；⚠️ 该模式**只证明扫过了**·**不**证明干净）|
| **A6-③ 语义守卫 v2** | `scripts/check_claude_md_gate_semantics.py` 升级 ⇒ ⇒ ⇒ **判据形态改由规范标注承载**（`〔判据=退出码〕`/`〔判据=读输出〕`/`〔env=backend-venv〕`/`〔env=any〕`）⇒ ⇒ ⇒ 散文里写判据 ⇒ **打红** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「换个说法就漏」的残余边界**被机制堵住** |
| **A6-④ 台账 / 文档** | `TODOS.md`（`TODO-221` 闭 · `TODO-287` 新登记）· `README.md` · `docs/ARCHITECTURE.md` · `docs/release-checklist.md` · `docs/production-readiness-F6-closeout.md` · P10 SPEC 订正 ⇒ ⇒ ⇒ ⚠️ `check_migration_idempotency.py` 的路径口径**订正**为 `pcs-backend/scripts/…`（仓根裸跑 = `EXIT=2`）|
| **A6-⑤ 计划评审** | TODOS 清理计划经 `/plan-eng-review` 全量修订（13 问 · D2~D13）⇒ ⇒ ⇒ 计划文件 `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` ⇒ ⇒ ⇒ **局外声音**（Claude 子代理 · codex 不可用 ⇒ 同模型族 ⇒ 弱证据）6 条发现 ⇒ 4 条折进计划 ⇒ ⇒ ⇒ **尚未解决 14 条**（5 条需人裁）|
| **A6-批末闸门** | 车道 **5 条全 exit 0**（默认 7505 · pcs_test 103 · PG 57 · E2E 40 · 视觉 4）⇒ 闸门全 exit 0 ⇒ 前端 typecheck/lint 0 · vitest **141 文件 / 1249 测试** ⇒ 浏览器 **51 条路由全 200** · 控制台无 error · **212 请求 0 个 4xx/5xx** ⇒ 见 QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a6.md`（本地 · `.gstack/` 已 gitignore）|

---

## ✅ Done（第 113 轮 · 批 A5 · 2026-12-12 · **本地未 push**）

| 任务 | 落地 |
|---|---|
| **A5-① 取证** | `bug-2363` 的**两条登记前提都被实测推翻**：① 「退出码恒 0」—— **假的**（`check_openapi_payload_coverage.py` 自 `773800a9` 起就有 `return 1`；把 `BASELINE_BARE_FIELDS` 改成 0 ⇒ `FAIL: 裸载荷字段从 0 涨到 71` ⇒ **EXIT=1**）；② 「必须在 `pcs-backend/` 下跑（因 `import app`）」—— **假的**（`app` 是 **editable 装进后端 venv** 的 ⇒ **CWD 无关** ⇒ 真约束是「**用哪个解释器**」）⇒ ⇒ ⇒ ⇒ 病根实为「**说法也是手写的**」⇒ ⇒ ⇒ 批 A4 **在自己批次里就漂了一次** |
| **A5-② 语义守卫** | 新脚本 **`scripts/check_claude_md_gate_semantics.py`**（**仓根**）⇒ ⇒ ⇒ **从脚本自己的源码派生**两条事实（`has_nonzero_exit` = Python AST + Shell 正则 · `needs_backend_venv` = import `app` / 调 `python` 却没自给自足）⇒ ⇒ ⇒ 三条规则 **R1a / R1b / R2**（双向 ⇒ 「说不可信但脚本能失败」与「脚本退不出非零但文档当 exit 0 = 通过」**都咬住**）⇒ ⇒ ⇒ ⚠️ **空跑 = 假绿** ⇒ 抽到 0 条判失败 ⇒ ⇒ ⇒ 挂进 `scripts/check_docs_complete.sh` 第 **⑧** 段 |
| **A5-③ 守卫** | `pcs-backend/tests/scripts/test_check_claude_md_gate_semantics.py` **20 例**（**假仓库树** · 三个脚本**刻意复刻三种形状**：`return 1` + `import app` / 恒 0 / `set -e`）⇒ ⇒ ⇒ **变异自证 3 处**（改松「退出码可信」/ 改瞎「免责措辞」/ 改瞎「要后端 venv」⇒ 各打红）⇒ ⇒ ⇒ ⚠️ **运行时插件变异**（进程内改 `Path.read_text` ⇒ 往**真** `CLAUDE.md` 注入「**退出码恒 0**」⇒ **实测打红** · 仓库零改动）|
| **A5-④ 订正** | `CLAUDE.md` 闸门清单：载荷覆盖脚本那条的**错误标注改掉**（「退出码是判据（裸字段 > 基线 ⇒ exit 1）」+「跟 CWD 无关」）⇒ ⇒ ⇒ `TODOS.md` `TODO-285` 闭条目同步订正（台账 exit 0 · 计数不变）⇒ ⇒ ⇒ `docs/solutions/workflow-patterns/gate-list-paths-must-be-machine-checked.md` 同族第三处订正 ⇒ ⇒ ⇒ 新解法文档 `gate-list-semantics-must-be-derived-from-source.md` ⇒ ⇒ ⇒ buglog `bug-2363` **整条重写** + `bug-2355` ② 订正 |
| **A5-批末闸门** | 见 QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a5.md`（本地 · `.gstack/` 已 gitignore）|

**更早**：第 112 轮批 A4 = `TODO-285` 闭合（闸门清单**路径**订正 + 存在性守卫）· 第 111 轮批 A3-3 = `core` 零向上依赖 · 第 110 轮批 A3-2 = schemas 下沉 + 七层守卫 ·
第 109 轮批 A3-1 = 前端项目作用域收口 · 第 108 轮批 A2 段二 = 分层守卫加 `db` 层 ·
第 107 轮批 A2 段一 · 第 106 轮批 T1 · 第 105 轮批 S2m · 第 104 轮批 S2l · 第 103 轮批 S2k ·
第 102 轮批 S2j · 第 101 轮批 S2i · 第 100 轮批 S2h · 第 99 轮批 S2g · 第 98 轮批 S2f ·
第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 批 S2 · 第 92 批 S1 ·
第 91 批 R · 第 90 批 Q · 第 89 批 P · 第 88 批 O · 第 87 批 N · 第 86 批 M ·
第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F ·
第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## ✅ Done（第 112 轮 · 批 A4 · 2026-12-12 · **本地未 push**）

| 任务 | 落地 |
|---|---|
| **A4-① 改文档** | `CLAUDE.md` 闸门清单：两条 SAST / 镜像扫描路径 ⇒ **仓根** `scripts/check_sast.py` · `scripts/scan_image_vulns.py`（**就地标注**「⚠️ **仓根** `scripts/`」）⇒ ⇒ ⇒ ⚠️ **同族第三处**（路径对 · **写法错**）：`check_openapi_payload_coverage.py` ⇒ 改成 `cd pcs-backend && uv run python …`（它 `import app` ⇒ 依赖 CWD）+ 标注「**退出码恒 0** ⇒ **逐条读输出**」（⚠️ **这句已被批 A5 实测推翻并订正**）|
| **A4-② 同源守卫** | 新脚本 **`scripts/check_claude_md_gate_paths.py`**（**仓根**）⇒ ⇒ ⇒ **从 `CLAUDE.md` 里抽路径**（不另维护清单 ⇒ 否则「两份真相源」）⇒ ⇒ ⇒ 每条**必须解析到真实文件**（两种口径都认：仓根相对 / `cd pcs-backend &&` 相对）⇒ ⇒ ⇒ ⚠️ **抽到 0 条 ⇒ 判失败**（空跑 = 假绿）⇒ ⇒ ⇒ 挂进 `scripts/check_docs_complete.sh` 第 **⑦** 段 |
| **A4-③ 守卫** | `pcs-backend/tests/scripts/test_check_claude_md_gate_paths.py` **11 例**（含**假仓库树** · 布局**刻意复刻真实 bug 形状**：文件只在仓根 ⇒ 「写 `pcs-backend/scripts/…`」= 错写法）⇒ ⇒ ⇒ **变异自证 2 处**（改松「必须解析到真实文件」/ 改松「空跑判失败」⇒ 各打红）⇒ ⇒ ⇒ ⚠️ **运行时插件变异**（进程内改 `Path.read_text` ⇒ 往**真** `CLAUDE.md` 注入错路径 ⇒ **2 例实测打红** · 仓库零改动）|
| **A4-④ 台账** | `TODO-285` **闭**（开 **51** / 闭 **209** / 归档正文 **185**）⇒ ⇒ ⇒ 正文搬进 `docs/archives/TODOS-closed.md` ⇒ ⇒ ⇒ `scripts/check_todo_ledger.py` exit 0 · `scripts/check_docs_complete.sh` exit 0（**含新第 ⑦ 段**）|
| **A4-⑤ 文档 / buglog** | 解法文档 `docs/solutions/workflow-patterns/gate-list-paths-must-be-machine-checked.md`（含**边界**：「存在性 ≠ 写法对」）⇒ ⇒ ⇒ buglog **`bug-2355`**（fix 改写为已修）+ **新登记 `bug-2363`**（载荷覆盖脚本的 CWD / 恒 0 退出码问题）|
| **A4-批末闸门** | 见 QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-12-batch-a4.md`（本地 · `.gstack/` 已 gitignore）|

**更早**：第 111 轮批 A3-3 = `core` 零向上依赖 · 第 110 轮批 A3-2 = schemas 下沉 + 七层守卫 ·
第 109 轮批 A3-1 = 前端项目作用域收口 · 第 108 轮批 A2 段二 = 分层守卫加 `db` 层 ·
第 107 轮批 A2 段一 · 第 106 轮批 T1 · 第 105 轮批 S2m · 第 104 轮批 S2l · 第 103 轮批 S2k ·
第 102 轮批 S2j · 第 101 轮批 S2i · 第 100 轮批 S2h · 第 99 轮批 S2g · 第 98 轮批 S2f ·
第 97 轮批 S2e · 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 ·
第 91 轮批 R · 第 90 轮批 Q · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M ·
第 85 轮批 L · 第 84 轮批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F ·
第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`3a7e7e60`**（批 A3-3 及以前已 push）⇒ ⇒ ⇒ 本批（A6）**未 push**（本地 HEAD = `e8348173`）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**；`check_openapi_payload_coverage.py` 要用**后端 venv 的解释器**
  （`app` 是 editable 装进那个 venv 的 ⇒ **CWD 无关** ⇒ 仓根用 `pcs-backend/.venv/bin/python` 跑也行）
  ⇒ ⚠️ 那个脚本的**退出码是判据**（源码有 `return 1` ⇒ 裸字段 > 基线 ⇒ exit 1）⇒ **别信旧文档里「退出码恒 0」那句**
  （那已被实测推翻 · 批 A5 订正）；**`check_sast.py` / `scan_image_vulns.py` 在仓库根 `scripts/`**
  （**已订正** ⇒ `CLAUDE.md` 现在写对了 ⇒ 且有守卫盯着）；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**；
  **`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）。
- ⚠️ **跑任何一条车道时不要并发别的 CPU 任务**（假红都是**墙钟型**断言 ⇒ 先怀疑争用；**值型断言 ⇒ 那就是真缺陷**）
  ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。**闸门脚本别与任何车道并发跑**；只读文档类检查不碰 DB ⇒ 可与车道并发。
  ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 等锁）⇒ **严格串行**。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效
  ⇒ 假绿）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；
  **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异不许改活仓库文件** ⇒
  用**运行时插件**（进程内改 `Path.read_text` 读到的内容 ⇒ 仓库零改动）⇒ ⚠️ 变异要带**锚点断言**。
- ⚠️ **规则形状（禁 / 允许）由实测依赖图决定** ⇒ ⇒ ⇒ 真例外**显式 allowlist + 写明原因 + 写明何时还**
  ⇒ ⇒ ⇒ **不许为了让守卫变绿而改坏生产代码**。
- ⚠️ **「层」的判定口径（有无 `__init__.py`）要与守卫的层清单同源** ⇒ 否则「图少一层 / 图说一套、守卫做一套」
  且**没有任何闸门能发现**（⇒ **假绿**）。
- ⚠️ **ruff 的 line-length 把 CJK 宽字符算 2** ⇒ 98 个字符的 docstring 行会超 E501 ⇒ 拆行比删字更稳。
- ⚠️ **占位值 = 假绿的温床** ⇒ 任何「拿不到真值就用一个常量顶上」的地方 ⇒ 先问「**这个常量在测试里会不会命中 mock？**」。
- ⚠️ **规则类知识都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**。⚠️ **cerebrum 加新条目前先在同主题取代/归档一条旧的**
  ⇒ 批 S2m 起**新教训一律并进已有条目**（**零新条目**）。
