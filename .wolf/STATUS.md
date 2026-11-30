---
description: session handoff, regenerate with /handoff when a quest finishes
budget_tokens: 1200
---
# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-11-30（第 50 轮：
> **P10-C 评审修复批** —— ce-code-review 的 **29 条发现全部落地**）。
> 保持 <2k tokens。历史细节查 `git log` / `docs/` / `TODOS.md` / `.wolf/memory.md`。

---

## ✅ Done（第 50 轮 · **P10-C 评审批**（ce-code-review 29 条）· 2026-11-30）

**范围**：`f31f4e0d..6df8e240`（P10-C 主体批）的评审发现 #1–#29 **全部落地**；
#30（测试报告页形态）按人裁**不实现** ⇒ 登记 `TODO-211`。

- **P0（镜像）**：镜像默认 `ENV=production`（fail-closed）· 新增
  **`pcs-backend/.dockerignore`**（`.env` **不进镜像层** ⇒ ⇒ ⇒ 可签任意 JWT 的
  密钥不再被烘进去）· 镜像源**默认官方** + 可覆盖 build-arg（`#26`）。
- **P1（数据/可用性）**：遗留账号迁移**补齐无 FK 的引用列**（`created_by` /
  `owner_id` / `author_id` … ⇒ 19 列独立白名单）⇒ ⇒ ⇒ 残留扫描改成**独立规则集**
  ⇒ ⇒ ⇒ **漏登记 ⇒ ⇒ ⇒ 响亮地中止**（不是静默留悬空引用）· 复核挪到
  **commit 之前** · `--mapping-out` 落盘旧→新 id。
- **P1（`/status`）**：鉴权改 `current_user_no_db_check`（**不查库** ⇒ ⇒ ⇒ DB 挂时
  端点仍 200 ⇒ ⇒ ⇒ `database.status == 'down'` **真的可达**）· DB 5s / Redis 3s
  超时 · worker 心跳**判新鲜度**（`health_check_interval = 60`）· LDAP「已配置未探测」
  ⇒ ⇒ ⇒ `unknown`（不是假绿 `ok`）。
- **P1/P2（车道锁）**：锁文件属主模型（**建文件的一方 chmod 666**）· 宿主脚本
  锁文件开不了 ⇒ ⇒ ⇒ **带处置提示地 FAIL**（不再静默 `|| true`）· 锁挂 **fd 8**
  （退出码原样透传 ⇒ ⇒ ⇒ 不再用 `-E 99`）· `.tmp/` 随 clone 出现（`.gitkeep`）。
- **P2（监控栈）**：Prometheus 配置**改成模板**（`PCS_BACKEND_TARGET` 环境变量给
  抓取目标）· `bearer_token_file` 闸 + `/metrics` 的 `METRICS_TOKEN`
  （**production 没配 ⇒ ⇒ ⇒ 503** fail-closed）· 加 `BackendDown` 告警（后端挂时
  五条全静默 ⇒ ⇒ ⇒ 补 `up == 0`）· Grafana 仪表盘**预置**（8 面板 · 挂载 + uid 钉死）。
- **P2（备份演练）**：断言① **真的**比 code head（独立进程 `alembic heads`）·
  行数在 **dump 之前**取（并发写入不再误报丢数据）· `--keep-dump` 留恢复点 ·
  部署前置清单加 **⓪ 先留恢复点**（不可跳过）· 11 条新测试（零测试 ⇒ 绿）。
- **P3**：Prometheus 中间件改**纯 ASGI**（家规）· `pcs_db_pool_size` 报**真实上限**
  （含 `max_overflow`）· 解法文档补 `tags` · `deduped_grants` 真正实现 ·
  `IDENTITY_FIELDS` 成为唯一来源（+ 漂移守卫测）。

**车道**：后端默认 **6218 passed / 181 skipped**（上批 6193 ⇒ **+25**）· PG **48** ·
前端 typecheck/lint clean · 前端 **1151**（上批 1149 ⇒ +2）· 裸载荷棘轮 **71 未涨**
⇒ ⇒ ⇒ **真容器**验过：Prometheus 起得来 + **6 条规则全加载** + Grafana 仪表盘
预置成功 + **宿主持锁时容器被拒**（docker 标记用例 2 passed）· **CRITICAL/HIGH 0 条**。

⚠️ **真跑抓到 3 个单测抓不到的问题**（已修）：① `bearer_token_file` 的 YAML
**层级错** ⇒ ⇒ ⇒ Prometheus **拒绝启动**（字符串断言看不出来 ⇒ ⇒ ⇒ 改
`yaml.safe_load` 解析级断言）② `/opt/uvcache` 被删 ⇒ ⇒ ⇒ 非 root 用户建不出来
⇒ ⇒ ⇒ **compose 的 migrate/seed 在生产镜像里跑不起来** ③ `flock <file> <cmd>`
的**子进程继承锁 fd** ⇒ ⇒ ⇒ 杀掉 flock **不释放锁**（测试 helper 改成不 fork）。

## ✅ Done（第 43~49 轮 · 2026-11-23~25）

P10-J·T2「打回」· P10-J·T1（TODO-177 闭）· P10-K（28 任务）· TODO-210（D1+D3 落库
· SPEC V2.23）· P10-C 主体批（容器侧同 inode 车道锁 · 遗留账号迁移 · 监控栈
· 备份演练）⇒ ⇒ 细节查 `git log`。

---

## 🚀 Next quest

1. ✅ P10-C 主体批 · ✅ 评审 29 条（#1–#29）· ✅ P10-J / P10-K / TODO-210
2. ⏭ **下一批 = 无既定计划** ⇒ ⇒ ⇒ 待用户定（可考虑：**TODO-211** 测试报告页形态
   （产品裁决）· **TODO-206** 模板发布流程 · **TODO-207** `nulls_not_distinct` 其余表
   · **TODO-208** admin 候选腿的浏览器实测 · **TODO-212** 监控栈的镜像重建复核）
3. ⚠️ **裸载荷棘轮仍顶满 71** ⇒ ⇒ 下一批新增端点**照样**必须用命名响应模型
   （TODO-209 是**常设纪律**，仍开着）
4. ⚠️ **SPEC 版本号从 V2.24 起算**（V2.23 已被 TODO-210 占用）
5. **推送**：本批提交**待授权**（前一批已授权已推）

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
  `.wolf/*` 里 `anatomy.md` / `memory.md` / `anatomy-index.json` 由 hook 维护。
- ⚠️ **每轮开工先查残留**：`fuser -v pcs-backend/.tmp/lane.lock` ·
  `pgrep -af "uvicorn app.main:app"` · `ss -ltnp | grep 5173`。
  ⚠️ **PG 车道被占 ⇒ 脚本直接 FAIL**（`flock -n`）⇒ ⇒ 先 `TaskStop` 掉旧的后台车道再跑。
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ 跑 `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
  （**唯一入口** · 需 redis **和** postgres-pgtest 起着 ⇒ ⇒ 广播器那 9 条会红）。
- ⚠️ **`.env` 口令不要写命令行** ⇒ 用 `dotenv_values('.env')` **进程内**派生 URL
  ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）⇒ ⇒ **退出码是 255 不是 1**。
- ⚠️ **docker.io 本机不可达** ⇒ ⇒ 拉新镜像超时 ⇒ ⇒ 但 `postgres:18-alpine` ·
  `prom/prometheus` · `grafana/grafana` **本机有缓存** ⇒ ⇒ ⇒ 监控栈**能真跑**
  ⇒ ⇒ ⇒ （`pcs-backend:local` 重建要 >10 分钟 ⇒ ⇒ ⇒ 排在批次末尾跑）。
- ⚠️ **antd Select 的 placeholder 不是 `<input placeholder>`** ⇒ ⇒ 用
  `.ant-select-selection-placeholder` 的文本；驱动下拉照
  `tests/components/common/ProjectSelector.test.tsx`（`mouseDown(.ant-select-selector)`）。
  ⚠️ 按钮带图标 ⇒ 可访问名含图标 aria-label ⇒ ⇒ 用**正则**不用全等。
- ⚠️ **子代理 Bash 会挂起** ⇒ 派发审阅/实现子代理**只给 Read/Grep**。
- ⚠️ **后台任务容易被杀** ⇒ 跑长车道 ⇒ ⇒ ⇒ 用 `setsid nohup … > /tmp/x.log 2>&1 < /dev/null &`
  ⇒ ⇒ ⇒ **脱离 harness 进程组** ⇒ ⇒ ⇒ 否则跑到一半就没了（**且退出码是 0** ⇒ ⇒ ⇒
  **极易误判成「跑过了」**）。⇒ ⇒ ⇒ `docker build` 也会被杀 ⇒ ⇒ ⇒ 同样要 setsid。
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 要重登；
  ⇒ ⇒ ⇒ 页面内导航（点菜单）**不掉**。

---

## 教训（**已进 cerebrum / docs/solutions / buglog**，此处只留最新）

- ⚠️ **改完配置/镜像要真跑一次** ⇒ ⇒ ⇒ **字符串断言与单测都抓不到**「YAML 层级错」
  / 「非 root 建不出缓存目录」⇒ ⇒ ⇒ 真跑（起容器 + 解析渲染结果）才炸得出来。
- ⚠️ **抓请求体要按 URL 过滤，不是按 body 的内容** ⇒ ⇒ ⇒ 抓到 0 条 ⇒ ⇒ ⇒
  看起来像「前端没发」⇒ ⇒ ⇒ 抓不到**不等于**没发生。
- ⚠️ **「已覆盖」要能复核** ⇒ 判据 = **这条断言用的是 `strict_client`**。
- ⚠️ **指标「定义了」≠「有值」** ⇒ 无标签 gauge **创建即报 0** ⇒ 假零比没有更坏。
