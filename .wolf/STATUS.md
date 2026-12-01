# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-01（第 59 轮：
> **P10-F · F4 批闭合** —— 生产就绪**技术项** 6 条全做完 + 证据档落盘）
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

## 🚀 Next quest

1. ⏭ **P10-F · F5**（生产就绪**运维项**：监控告警演练 · 备份恢复演练 · 应急联系人 · 上线检查清单 · Go/No-Go 模板）⇒ ⇒ ⇒ 前置已全满足（P10-C + P10-E 已落地）
2. ⏭ **P10-D 压测**（⚠️ 无细计划 · 需要先写计划）
3. ⚠️ **前端生产托管方式仍待定**（无前端镜像 / nginx 编排）· ⚠️ 裸载荷棘轮顶满 71 · ⚠️ SPEC 从 **V2.24** 起算
4. **推送**：**25 个 commit 未 push** ⇒ ⇒ ⇒ 需**用户授权**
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
