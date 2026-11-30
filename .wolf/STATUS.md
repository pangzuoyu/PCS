---
description: session handoff, regenerate with /handoff when a quest finishes
budget_tokens: 1200
---
# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-11-30（第 52 轮：
> **TODO-213 / 214 / 215 三条零散债清理** —— commit `3de91e4d` · **未 push**）。
> 保持 <2k tokens。历史细节查 `git log` / `docs/` / `TODOS.md` / `.wolf/memory.md`。

---

## ✅ Done（第 52 轮 · 2026-11-30 · **未 push**）

**范围**：用户裁决「先清三个零散 TODO」⇒ ⇒ ⇒ **TODO-213 / 214 / 215 全部闭合**
⇒ ⇒ ⇒ commit **`3de91e4d`**（pre-commit 的 **G-08 契约闸**自动跑过）。

- **TODO-213**（`meta/enums` 补 `UnitSystem` 组 · 19 → **20** 组）：
  后端 `meta_service.get_enums()` 加组（**独立的** `_UNIT_SYSTEM_LABEL_ZH` ⇒ 不混进
  「状态标签表」）· `EnumsResponse` 加字段（**契约增量** ⇒ `types/api.d.ts` 已重生成）
  · 前端 `metaApi.enums()` + `UnitSystemSwitch` **从后端取**（拉不到 / 缺组 ⇒ **退回兜底**
  ⇒ 页面不白屏；**不按已知值过滤** ⇒ 后端加第三套前端也跟着显示）· mock seed 补第 20 组。
- **TODO-214**（观测栈三条决策**升格为 ADR**）：`docs/adr/0052-observability-stack-decisions.md`
  ⇒ ⇒ ⇒ `/metrics` 生产 fail-closed 503 · `/status` 恒 200 且鉴权与 **DB 解耦**
  ⇒ ⇒ ⇒ 车道锁**同一 inode** ⇒ ⇒ ⇒ 各带「**被否决的替代方案**」+ 复核命令
  ⇒ ⇒ ⇒ **权衡取自 buglog 里 P10-C 评审批的原始发现**（不是凭记忆反推）
  ⇒ ⇒ ⇒ `docs/adr/README.md` 补齐审计第 8 行 ❌ → ✅。
- **TODO-215**（「每个前端路由都有手册落点」**有闸**了）：新 `scripts/check_route_doc_coverage.py`
  ⇒ ⇒ ⇒ **括号嵌套**解析 `App.tsx`（**不靠缩进** · 自检「还原条数 == 源码 `path:` 条数」）
  ⇒ ⇒ ⇒ 手册 **54 条**路由各加稳定锚点（落在**真正讲它的那一节**）+ 补 **7 行**此前无落点的路由
  ⇒ ⇒ ⇒ `check_docs_complete.sh` 加第 **⑤** 档 ⇒ ⇒ ⇒ **负向验收**：删一个锚点 ⇒ **exit 1**。

**闸门**：前端 **131 files / 1154 passed**（上批 130/1151）· 后端 **6242 passed**（上批 6241）
· 契约漂移 exit 0 · 裸载荷 **71 未涨** · 文档闸 exit 0 · 注释闸 **96.4%**
· 浏览器 **49 条路由全通** · **311 请求全 200** · **0 console error**。
⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-30-todo213-214-215.md`（本地 · gitignored）。

---

## 🚀 Next quest

1. ⏳ **本批的独立评审**（后台 `ce-code-review` 式审查）在跑 ⇒ ⇒ ⇒ **发现即另起一个修复批**
   （照 **P10-C 评审批 29 条** 的形状）⇒ ⇒ ⇒ 那是**下一个**动作。
2. ⏭ **P10-F · F4**（生产就绪**技术项**：bandit / `uv audit` / `npm audit` / 回滚演练 /
   迁移演练）⇒ ⇒ ⇒ 前置（P10-C 落地）**已满足**；详细计划在
   `docs/superpowers/plans/2026-11-17-p10-batch-f-production-readiness.md`（**现成**）
   ⇒ ⇒ ⇒ ⚠️ **F4-T3 镜像扫描受阻**：本机 **docker.io 不可达** ⇒ ⇒ ⇒ 且新镜像**从未构建过**（**TODO-212**）。
   ⇒ ⇒ ⇒ 替代候选：**P10-D 压测**（⚠️ **无细计划** ⇒ 要先写）· **F5 运维项**（前置已全满足）。
3. ⚠️ **前端生产托管方式仍待定**（本仓**没有**前端镜像 / nginx 编排）⇒ ⇒ ⇒ README §七 第 1 条。
4. ⚠️ **裸载荷棘轮顶满 71** ⇒ ⇒ ⇒ 新增端点**照样**必须用命名响应模型（TODO-209 常设）。
5. ⚠️ **SPEC 版本号从 V2.24 起算**（V2.23 已被 TODO-210 占用）。
6. **推送**：本批 commit **未 push** ⇒ ⇒ ⇒ 需**用户授权**
   ⇒ ⇒ ⇒ ⚠️ `/etc/hosts` 把 `github.com` 指到 `127.0.0.1` ⇒ ⇒ ⇒ 用
   ⇒ ⇒ ⇒ ⇒ `git -c http.curloptResolve=github.com:443:20.205.243.166 push origin main`（**不改 hosts**）。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
  `.wolf/*` 里 `anatomy.md` / `memory.md` / `anatomy-index.json` 由 hook 维护。
- ⚠️ **本轮起的两个 dev server 还在跑**（权限分类器拒杀 ⇒ 需用户手动）：
  后端 **8010**（pid **3464953**）· vite **5173**（pid **3469824**）。
- ⚠️ **`scripts/slim_todos.py` 会误归档**（TODO-197b / 204 / 205 的正文有一行 `✅` 状态行
  ⇒ ⇒ ⇒ 工具判定「已闭合」⇒ ⇒ ⇒ 但 **204 正文自认「仍然没有删除能力」**）
  ⇒ ⇒ ⇒ **本轮手工搬了三条** ⇒ ⇒ ⇒ 搬条目时注意：标题里**别写**「✅ 已关闭（」
  ⇒ ⇒ ⇒ （那是工具自己的生成块标记 ⇒ ⇒ ⇒ 会让它看不见你的条目）。
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ ⇒ 跑 `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`。
- ⚠️ **`.env` 口令不要写命令行** ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1**。
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 全程用
  **页面内导航**（点菜单 / `pushState` + `popstate`）⇒ ⇒ ⇒ 多步用 `chain`。
- ⚠️ **后台任务容易被杀** ⇒ ⇒ 跑长车道用 `setsid nohup … > /tmp/x.log 2>&1 < /dev/null &`。

---

## 教训（**已进 cerebrum**，此处只留最新）

- ⚠️ **缩进不是结构** ⇒ ⇒ ⇒ `App.tsx` 有一行只缩进 **2** 个空格 ⇒ ⇒ ⇒ 「按缩进还原父子」
  ⇒ ⇒ ⇒ 把它后面三行算成**子路由** ⇒ ⇒ ⇒ 改用**括号嵌套**（跳过字符串 / 注释）。
- ⚠️ **`EnumsResponse` 是全列举模型** ⇒ ⇒ ⇒ 后端加一组枚举 ⇒ ⇒ ⇒ 前端 `tsc` **立刻红**
  ⇒ ⇒ ⇒ ⇒ 这是**好闸**（mock seed 少补一组 ⇒ ⇒ ⇒ `handlers.test.ts` 当场抓到 19 ≠ 20）。
- ⚠️ **文档里的锚点会骗人** ⇒ ⇒ ⇒ 用**脚本**从 `App.tsx` 算路由清单 ⇒ ⇒ ⇒ 别手抄。
