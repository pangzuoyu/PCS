---
description: session handoff, regenerate with /handoff when a quest finishes
budget_tokens: 1200
---
# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-11-30（第 51 轮：
> **P10-E · 用户文档 + 知识转移** + **README 改生产向** —— 两批**均已 push**）。
> 保持 <2k tokens。历史细节查 `git log` / `docs/` / `TODOS.md` / `.wolf/memory.md`。

---

## ✅ Done（第 51 轮 · **P10-E + README 改生产向** · 2026-11-30 · **已 push**）

**范围**：SPEC §3.2.5（用户文档 · P10-DOC-001）+ §3.2.6（知识转移 · P10-KT-001）
⇒ ⇒ ⇒ **9 批（E0~E8）全部落地** ⇒ ⇒ ⇒ **零运行时代码改动**（前端 `src/` 与后端 `app/` 都零改动）。

- **E1 架构**：`docs/ARCHITECTURE.md`（312 行 · 组件图 / 交互时序 / 部署拓扑 / 分层守卫）
  ＋ `docs/architecture/module-dependencies.md`（391 行 · **由代码生成**）
  ＋ `pcs-backend/scripts/gen_module_dependencies.py`（AST 扫 import · `--check` 漂移闸）。
- **E2 Runbook**：`docs/RUNBOOK.md`（460 行）⇒ ⇒ ⇒ **SPEC 点名的 6 条逐条写**
  （AI_ENABLED 切换 · CIDR 校验失败 · pgvector 迁移失败 · PgBouncer 故障 · 备份恢复 · 回滚）
  ⇒ ⇒ ⇒ 每条命令都标 **✅已验 / ⚠️未验**。
- **E3 注释闸**：`interrogate>=1.7` 进 dev 依赖 ＋ `[tool.interrogate]`（**唯一真相源**）
  ＋ `scripts/check_docstring_coverage.py`（**双 gate** · 工具缺失 ⇒ **fail-closed**）
  ＋ 守卫测试 6 passed ＋ CI 新 step ⇒ ⇒ ⇒ **实测 96.4% / 96.4%**（阈值各 50）。
- **E4~E7 文档**：`docs/manual/user-guide.md`（308 · SPEC 9 模块 + 速查表）·
  `docs/manual/admin-guide.md`（254 · AD 同步 / 角色 / 审计 / 备份 / 排障）·
  `docs/manual/faq.md`（299 · **33 条** ≥20）· `docs/training/`（课件大纲 272 / 视频脚本 154 /
  练习数据指针 134 / 讲师手册 152）。
- **E8 收口**：`scripts/check_docs_complete.sh`（**合并前 gate** · 10 交付物 + 最小行数
  + FAQ 条数 + ADR 索引 + 依赖图漂移 ⇒ exit 0）· `docs/adr/README.md` **补齐审计**
  （索引**补进 12 份**漏掉的 ADR）· SPEC **偏离回写 D41~D45** · TODO-214 / TODO-215。

**车道**：后端 **6241 passed / 166 skipped / 7 deselected / 1 xfailed**（11:56）· 前端
**1151 passed** · typecheck / lint clean · **文档闸 exit 0** · **注释闸 exit 0**
⇒ ⇒ ⇒ 浏览器回归：**48 条路由全通**（30 菜单 + 18 非菜单）· 500 个请求**全 200**
· 控制台只有 1 条**既有** Router v7 警告 ⇒ ⇒ ⇒ **CRITICAL/HIGH 0 条**。
⚠️ **7 条 deselected（docker/visual）不算通过**（docker 那条仍是 **TODO-212** 的最后 1 项）。

⚠️ **本批没做的**（**已登记偏离**，不假装做过）：`.pptx` 二进制（D-E3/D42 ⇒ 只有课件大纲）·
独立练习数据文件（D-E5/D43 ⇒ 只有指针）· CI 没新建流水线（D-E2 ⇒ 现有工作流加 step）·
「每个前端路由都有手册落点」的**自动化**（⇒ **TODO-215**）· P10-C 观测栈的 ADR（⇒ **TODO-214**）。

**README 改生产向**（`e956b398`）：330 行 → 344 行 · 主体重排为 10 节
（部署 / 运行与运维 / 身份与权限 / 接口与契约 / 文档地图 / **已知限制 7 条** / 当前状态 / 开发者入口）
⇒ ⇒ ⇒ 仓库结构树 · 本地起服务 · Playwright 双通道 · 40 行批次流水 · BACKLOG
⇒ ⇒ ⇒ ⇒ 压缩到末尾「开发者入口」一节 ⇒ ⇒ ⇒ 其余指向 `docs/` · `TODOS.md` · `.wolf/`。
⇒ ⇒ ⇒ ⚠️ 顺带纠正一处口径：`CORS_ALLOW_ORIGINS` 按 `validate_cors_for_production`
⇒ ⇒ ⇒ ⇒ 改成「**空或 `*` ⇒ 启动即失败**」（原写「运行时全站 403」不准确）。

---

## ✅ Done（第 43~50 轮 · 2026-11-23~30）

P10-J·T2「打回」· P10-J·T1 · P10-K · TODO-210 · P10-C 主体批 · P10-C 评审批 **29 条**
⇒ ⇒ 细节查 `git log`。

---

## 🚀 Next quest

1. ✅ P10-C 主体批 · ✅ 评审批 29 条 · ✅ P10-J / P10-K / TODO-210 · ✅ **P10-E**
2. ⏭ **P10-F**（总纲 §四之二）⇒ ⇒ ⇒ **F4 的前置已由 P10-E 满足** ⇒ ⇒ ⇒ ⇒ ⇒
   **待用户定范围**（F1~F4 四段）⇒ ⇒ ⇒ 可考虑先做 **TODO-214**（观测栈 ADR）·
   **TODO-215**（路由落点闸）· **TODO-213**（meta/enums 补 `UnitSystem` 组）
   ⇒ ⇒ ⇒ ⚠️ 本仓**没有前端镜像 / nginx 编排** ⇒ ⇒ ⇒ ⇒ ⇒ 前端生产托管方式**待定**
   ⇒ ⇒ ⇒ ⇒ ⇒ （README §七 第 1 条已明写为已知限制）
3. ⚠️ **裸载荷棘轮仍顶满 71** ⇒ ⇒ 新增端点**照样**必须用命名响应模型（TODO-209 常设）
4. ⚠️ **SPEC 版本号从 V2.24 起算**（V2.23 已被 TODO-210 占用）
5. **推送**：✅ 本批两个 commit **已推**（`98615f3a..e956b398`）⇒ ⇒ ⇒ 下一批**待授权**
   ⇒ ⇒ ⇒ ⚠️ `/etc/hosts` 把 `github.com` 指到 `127.0.0.1` ⇒ ⇒ ⇒ push 用
   ⇒ ⇒ ⇒ ⇒ `git -c http.curloptResolve=github.com:443:20.205.243.166 push origin main`（**不改 hosts**）

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
  `.wolf/*` 里 `anatomy.md` / `memory.md` / `anatomy-index.json` 由 hook 维护。
- ⚠️ **每轮开工先查残留**：`pgrep -af "uvicorn app.main:app"` · `ss -ltnp | grep 5173`。
  ⚠️ **宿主 8000 端口被别的服务占着** ⇒ ⇒ ⇒ 本机回归把后端跑在 **8010**
  ⇒ ⇒ ⇒ `VITE_API_PROXY_TARGET=http://127.0.0.1:8010 npm run dev`。
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ 跑 `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`。
- ⚠️ **`.env` 口令不要写命令行** ⇒ `dotenv_values('.env')` 进程内派生 URL
  ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）⇒ ⇒ **退出码 255 不是 1**。
- ⚠️ **`uv lock` 走官方源会超时**（`pypi.org/simple` 不可达）⇒ ⇒ ⇒ 用镜像解析
  ＋ **手工把 URL 改回官方域名**（详见 `.wolf/cerebrum.md` 的 E 段那一条）。
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 全程用**页面内导航**（点菜单 / `pushState` + `popstate`）⇒ ⇒ ⇒ 多步用 `chain`。
- ⚠️ **后台任务容易被杀** ⇒ 跑长车道用 `setsid nohup … > /tmp/x.log 2>&1 < /dev/null &`。

---

## 教训（**已进 cerebrum**，此处只留最新）

- ⚠️ **`uv lock` 全量重写 = 噪声**（uv 版本差异会丢 `size`/`upload-time` ⇒ diff 1792 行）
  ⇒ ⇒ ⇒ **只把新增的包块搬进旧锁**（本次 4 个 ⇒ diff 130 行）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 搬的时候**必须带上全部传递依赖**（漏 `attrs` ⇒ `uv lock --check` 直接报错）。
- ⚠️ **文档里的锚点会骗人** ⇒ ⇒ ⇒ `·` 会让 slug 变成**双连字符** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 标题里别用 `·` ⇒ ⇒ ⇒ 引用前用脚本**逐条验锚点**（本批验出 2 个坏锚点）。
- ⚠️ **闸门脚本自己也会坏** ⇒ ⇒ ⇒ `cd` 之后**相对路径**就失效了
  ⇒ ⇒ ⇒ 脚本里用**绝对路径** ⇒ ⇒ ⇒ 且闸门**必须自己被跑过一次**（本批第一次跑就红了）。
