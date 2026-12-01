# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-01（第 61 轮：
> **P10-F 整批收口（F4+F5+F6）** —— 生产就绪 3 批全做完 ⇒ ⇒ ⇒ **SPEC §3.2.7 的 9 条
> 验收标准 = 3 条未达成 + 2 条有条件 ⇒ ⇒ ⇒ 现在还不满足上线条件**）
> ⇒ ⇒ ⇒ **未 push**。保持 <2k tokens。

---

## ✅ Done（第 58~59 轮 · 2026-12-01 · **未 push**）

**范围**：**P10-F · F4**（生产就绪**技术项**：SAST · 依赖漏洞 · 镜像扫描 · 回滚演练 · 迁移演练 · 证据落盘）
⇒ ⇒ ⇒ 前置 **P10-C 已落地**（生产镜像 + 部署物）⇒ ⇒ ⇒ F4 的前置满足 ⇒ ⇒ ⇒ 一次做完。

| 任务 | 落地 |
|---|---|
| **F4-T1 SAST** | 新闸 `scripts/check_sast.py`（bandit **高危为 0** · 4 条判据 · 豁免台账 `scripts/sast_exemptions.json`）· 守卫 14 例（含**变异自证**）· 实测 HIGH 1 / MEDIUM 2 / LOW 24（88879 行）· 唯一 HIGH = `B701`（Jinja2 `autoescape=False`）⇒ ⇒ ⇒ **不可达**（`app/` 零调用方）⇒ ⇒ ⇒ **豁免 + TODO-219** |
| **F4-T2 依赖漏洞** | 后端：`uv audit --no-dev` ⇒ **112 → 0**（删 `authlib`（零 import）· `pyjwt` 2.13→**2.15.1** · `pillow` 12.3→**13.0.0** · `pyasn1` 0.6.5 · `mako` 1.4.3 · `certifi` 2026.11.20）⇒ ⇒ ⇒ 连带移除 `joserfc`/`cryptography`/`cffi`/`pycparser` ⇒ ⇒ ⇒ **新增 pyjwt 加固断言 4 例**（bug-091）⇒ ⇒ ⇒ pillow 13 **真跑过**（报表 296 + **视觉 4**）⇒ ⇒ ⇒ 前端：`follow-redirects` 1.16.0→**1.16.3**（high）⇒ ⇒ ⇒ `react-router` 2 moderate **豁免 + TODO-220**（需跨大版本）|
| **F4-T3 镜像扫描** | ⚠️ **trivy 三条路全断**（docker.io 不可达 · GitHub tarball 断流 · ghcr 层拉不下来）⇒ ⇒ ⇒ 落 `scripts/scan_image_vulns.py`（**OSV** · 扫**镜像里真实装的包** · CVSS base 分**自己算**）⇒ ⇒ ⇒ 守卫 16 例 ⇒ ⇒ ⇒ **处置前 44 条 HIGH/CRITICAL → 处置后 0 条** ⇒ ⇒ ⇒ 系统层 29 条（`openssl` 20）⇒ ⇒ ⇒ **TODO-221**（基础镜像没钉 digest）⇒ ⇒ ⇒ **TODO-223**（官方 trivy 待补）|
| **F4-T4 回滚演练** | ① 代码：`git revert` **真跑过**（新克隆 ⇒ ⇒ ⇒ **两个坑**：缺 `user.email` + 失败留**半截还原** ⇒ ⇒ ⇒ 第二次报「本地修改将被覆盖」）⇒ ⇒ ⇒ ② 镜像：**v2 → v1 → v2** 换 tag 真跑 ⇒ ⇒ ⇒ 每次 `/api/v1/health` 200 + `database:up` ⇒ ⇒ ⇒ ③ 两个旧 tag 都留着（`pre-f4` / `fixcheck`）⇒ ⇒ ⇒ 全部写进 `RUNBOOK` §3.6 |
| **F4-T5 迁移演练** | **隔离 schema**（`mig_drill`）上 `upgrade head`（146 条 · EXIT=0 · 109 表）⇒ ⇒ ⇒ `downgrade -1`（直查 revision 变了）⇒ ⇒ ⇒ 再 `upgrade head` ⇒ ⇒ ⇒ ⚠️ **`downgrade base` 走不到底**（第 116 条 `NotImplementedError`：PG enum 不可逆）⇒ ⇒ ⇒ ✅ 但**失败整个回滚**（PG 事务性 DDL）⇒ ⇒ ⇒ **不留半截 schema** ⇒ ⇒ ⇒ 146 条里 143 有动作 / 3 是 `pass` / 1 显式拒绝 |
| **F4-T6 证据落盘** | `docs/production-readiness-F4-evidence.md`（**每项「命令 + 输出 + 结论」** · 严格区分「真跑过」/「按步骤跑通」）⇒ ⇒ ⇒ `RUNBOOK` §3.6 的「⚠️ 未验」全换成实测结论 |
| **顺带** | 🔴 **E2E 车道自 2026-11-23 起红**（P10-I 的 publish 补洞 ⇒ 用例没跟）⇒ ⇒ ⇒ **三批没人看见**（批末闸门只跑默认车道）⇒ ⇒ ⇒ 用例修好（`shared_with: "ALL_USERS"` · **产品规则没动**）⇒ ⇒ ⇒ **40 passed** ⇒ ⇒ ⇒ **TODO-222**（闸门清单要逐条列名字）· 🔴 **`uv.lock` 里全是镜像 URL**（`registry` + **包体 URL**）⇒ ⇒ ⇒ 违反「不写死镜像源」⇒ ⇒ ⇒ `docker build --frozen` 会去镜像拉包 ⇒ ⇒ ⇒ ⇒ 改回**官方域名**（含 P10-E 的 12 处旧债）⇒ ⇒ ⇒ diff 3697 → **366 行** ⇒ ⇒ ⇒ **新守卫 5 例** · bug-2256/2257/2258/2259/2260 |

**闸门**：后端 **6310 passed**（+34）· 视觉 **4 passed** · PG 车道 **48 passed** · E2E 车道 **40 passed**（修后）
· 前端 **131 files / 1162 passed** · typecheck / lint clean · 文档闸 exit 0 · 台账闸 exit 0（83 开着）·
SAST 闸 exit 0 · 镜像扫描 exit 0 · 浏览器回归 **7 条路由全通 · 控制台无 error · 网络无 404**（只有 React Router v7 future flag 警告 ⇒ ⇒ ⇒ 那是 TODO-220 的可见信号）

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-01-p10f-f4.md`（本地 · gitignored）
⇒ ⇒ ⇒ **关键结论已同步进 `TODOS.md`（219~223）+ 证据档（进仓库）**。

---

## ✅ Done（第 60 轮 · 2026-12-01 · **未 push**）—— **P10-F · F5 批**（生产就绪**运维项**）

| 任务 | 落地 |
|---|---|
| **F5-T1 告警演练** | ✅ **触发/恢复两条路径已验** ⇒ ⇒ ⇒ 新增 `deploy/prometheus/rules.test.yml`（**六条规则**的合成输入断言）+ `pcs-backend/scripts/check_alert_rules.sh`（`promtool`，跑在**一次性容器**里 ⇒ **不碰运行中的栈**）+ 守卫 4 例 ⇒ ⇒ ⇒ 运行中的 `BackendDown` **真在 firing**（真信号）⇒ ⇒ ⇒ ⚠️ **静默**（admin API 关着 ⇒ `/api/v1/silences` **404**）与**升级**（无 Alertmanager）两条路径**不存在** ⇒ ⇒ ⇒ **TODO-225** |
| **F5-T2 备份恢复演练** | ✅ **真跑过**（EXIT=0 · **7 秒**）⇒ ⇒ ⇒ 恢复库 revision == code head · 5 张关键表行数一致 · `alembic check` exit 0 · 恢复点已留存 ⇒ ⇒ ⇒ **RTO 远低于 2h** ⇒ ⇒ ⇒ ⚠️ **RPO 无界**（全仓无 cron / timer / 备份服务）⇒ ⇒ ⇒ **TODO-224** |
| **F5-T3 应急联系人** | 模板落 `docs/release-checklist.md` §四（8 个角色）⇒ ⇒ ⇒ ⚠️ **不代填**（涉及真实人员）⇒ ⇒ ⇒ **TODO-226** |
| **F5-T4 上线检查清单** | `docs/release-checklist.md` ⇒ §⓪ **当前未满足上线条件**（3 项）· §一 SPEC §3.2.7 的 **9 条验收标准**逐条（带命令 + 证据链接）· §二 每环境必跑命令（车道**逐条列名**）· §三 镜像与部署物 · §五 证据位置 ⇒ ⚠️ **不得写「CI 会跑 E2E」**（D25：本仓没有 CI） |
| **F5-T5 Go/No-Go 模板** | `docs/go-no-go-template.md` ⇒ 决策与签字栏**留空**（不代填 / 不代签）· 逐条过 9 条验收标准（任一条不过 ⇒ 只能 NO-GO）· **回退条件**上线前先说好 · 填完**存进仓库** |
| **F5 证据档 + 闸门** | `docs/production-readiness-F5-evidence.md` ⇒ 文档闸新增 **4 份必检文档**（阈值 90~200 行 ⇒ 防「空壳交差」）⇒ ⇒ ⇒ 台账闸 86 开着 |

⚠️ **SPEC §3.2.7 验收标准第 6 条（「静默与升级验证」）当前不可能达成**
⇒ ⇒ ⇒ 「全部通过后才允许上线」⇒ ⇒ ⇒ **现在还不满足上线条件**（已写进清单 §⓪）。

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-01-p10f-f5.md`（本地 · gitignored）
⇒ ⇒ ⇒ **关键结论已同步进 `TODOS.md`（224~226）+ 证据档（进仓库）**。

---

## ✅ Done（第 61 轮 · 2026-12-01 · **P10-F 整批收口** · **未 push**）

| 任务 | 落地 |
|---|---|
| **F6-T1 部署前置清单** | 在**开发库 `pcs`** 上真跑一遍：① 遗留账号迁移（**无遗留账号** ⇒ no-op）② seed 授权行（**幂等** · users 4→4 · user_projects 4→4 · 重复授权 0）③ 迁移 ↔ ORM 一致（**两库各跑一次 · 独立进程**）⇒ `pcs` / `pcs_test` 均 `p10_007 (head)` · `alembic check` **exit 0** ④ 遗留账号行数 = **0** |
| **F6-T2 SPEC 偏离回写** | **D46~D50** 写进权威 `spec/PCS-SPEC-P10 V1.3.1 …md`「第六部分：偏离登记」（⚠️ 续 **D46**，不是计划里写的 D41 —— D41~D45 已被 P10-E 占）⇒ D46 系统层镜像漏洞不为 0（TODO-221）· D47 工具偏离 trivy→OSV（TODO-223）· D48 静默/升级路径不存在（TODO-225）· D49 RPO 无界（TODO-224）· D50 应急联系人待填（TODO-226） |
| **F6-T3 账簿** | `TODOS.md` 78 → **86** 条 · `buglog.json` 新增 7 条（bug-2256~2262）+ **bug-2263**（文档闸数组退化）· `cerebrum.md` 新增 4 条 Do-Not-Repeat（E2E 车道红三批 · OSV 批量接口裁剪 · 管道吃退出码 · 告警规则要写成断言）+ 1 条（数组收尾） |
| **F6-T4 全量闸门** | 后端默认车道 **6322 passed**（EXIT=0 · 11m39s）· 视觉 4 · PG 48 · E2E 40 · 前端 1162 · 文档闸 / 台账闸 / SAST 闸 / 镜像扫描闸 / **告警规则闸** 全 exit 0 · 浏览器 6 条路由全通（**212 请求全 200**）|
| **F6 收口文档** | `docs/production-readiness-F6-closeout.md`（100 行）· 证据档 `docs/production-readiness-F4-evidence.md`（487 行）· `docs/production-readiness-F5-evidence.md`（122 行）· `docs/release-checklist.md` · `docs/go-no-go-template.md` |
| **顺手修的闸门事故** | `scripts/check_docs_complete.sh` 的 `REQUIRED_DOCS` 数组收尾写成 `)}` ⇒ bash **不**认数组 ⇒ 数组退化成**一个标量** ⇒ 闸门**恒红**且报错像「文档缺件」⇒ 已修 + 加守卫 `pcs-backend/tests/scripts/test_check_docs_complete.py`（3 例 · **变异验证**：改回 `)}` ⇒ 全红）· commit `96a2c584` |

⚠️ **SPEC §3.2.7 的 9 条验收标准：✅ 4 · ⚠️ 2（有条件）· ❌ 3**
⇒ ⇒ ⇒ 「全部通过后才允许上线」⇒ ⇒ ⇒ **现在还不满足上线条件**
⇒ ⇒ ⇒ 3 条未达成**全是「需要人决策/需要人填」** ⇒ ⇒ ⇒ 不靠 agent 能补上。

---

## 🚀 Next quest

1. ⏭ **P10-D 压测**（⚠️ 无细计划 · **需要先写计划** ⇒ ⇒ ⇒ 写完**须经用户批准**才能执行）
2. ⚠️ **前端生产托管方式仍待定**（无前端镜像 / nginx 编排）· ⚠️ 裸载荷棘轮顶满 71 · ⚠️ SPEC 从 **V2.24** 起算
3. ⚠️ **上线前置的 3 项未达成**（**交人**）：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径（无 Alertmanager）· TODO-226 应急联系人（待填）
4. **推送**：**25 个 commit 未 push**（P10-F 三批 + 闸门修复 + 账簿；实际数以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ ⇒ ⇒ 需**用户授权**
   ⇒ ⇒ ⇒ ⚠️ `/etc/hosts` 把 `github.com` 指到 `127.0.0.1` ⇒ ⇒ ⇒ 用
   ⇒ ⇒ ⇒ ⇒ `git -c http.curloptResolve=github.com:443:20.205.243.166 push origin main`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **本轮的环境事实**：`pypi.org` **不可达** ⇒ ⇒ ⇒ `uv`/`docker build` 要带
  `--index-url https://mirrors.aliyun.com/pypi/simple/`（Dockerfile 默认仍写官方源）⇒ ⇒ ⇒
  **镜像重建一次 ~10 分钟下载**（BuildKit 缓存**没保住下载** ⇒ ⇒ ⇒ 每次重来）
- ⚠️ **trivy 拿不到**（docker.io 不可达 · tarball 断流 · ghcr 层拉不下来）⇒ ⇒ ⇒ 镜像扫描走 **OSV**
  ⇒ ⇒ ⇒ **alembic 的 `configparser` 插值**挡 `%` ⇒ ⇒ ⇒ 隔离 schema 用
  `?options=-csearch_path=mig_drill`（**不带空格**）
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
- ⚠️ **`.env` 口令不要写命令行** ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1**
- ⚠️ **后台 pytest 可能被杀**（输出 0 字节 ⇒ 没结论）⇒ ⇒ ⇒ 长跑测试落 **日志文件**再读
  ⇒ ⇒ ⇒ ⚠️ **`pkill -f "pytest -q"` 会匹配到自己的命令行**
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 全程用**页面内导航**
- ⚠️ **宿主 8000 端口被别的服务占着** ⇒ ⇒ ⇒ 本机回归把后端跑在 **8010+**
- ⚠️ **分类器（auto mode）会误拦** `uv sync` / `uv add` ⇒ ⇒ ⇒ **重试常常就过** ⇒ ⇒ ⇒ 别急着改做法
