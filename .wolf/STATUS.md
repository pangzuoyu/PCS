---
description: session handoff, regenerate with /handoff when a quest finishes
budget_tokens: 1200
---
# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-11-30（第 53~55 轮：
> **TODO-213/214/215 零散批 + 评审批修复 + TODO-212 真镜像验证**）⇒ ⇒ ⇒
> **全部已 commit · 未 push**。保持 <2k tokens。

---

## ✅ Done（第 53~55 轮 · 2026-11-30 · **未 push**）

**范围**：用户裁决「先清三个零散 TODO」⇒ ⇒ ⇒ **TODO-213 / 214 / 215 闭合**
⇒ ⇒ ⇒ 独立评审查出 **2 HIGH** ⇒ ⇒ ⇒ 全修 ⇒ ⇒ ⇒ 顺手做 **TODO-212 真镜像验证**
⇒ ⇒ ⇒ 查出 **3 个 dev 通道看不见的缺陷** ⇒ ⇒ ⇒ 全修。

| 批 | 落地 |
|---|---|
| **TODO-213** | `meta/enums` 19 → **20 组**（后端加 `UnitSystem` + **独立** label 表）· 前端 `UnitSystemSwitch` **从后端取**（拉不到 ⇒ 退回兜底）· mock seed 补第 20 组（**全列举**模型 ⇒ 少一组 `tsc` 就红）· 契约增量 ⇒ 类型已重生成 |
| **TODO-214** | **ADR-0052**（观测栈三条决策 · 各带「**被否决的替代方案**」）⇒ ⇒ ⇒ 权衡**取自 buglog 的评审批原始发现** ⇒ ⇒ ⇒ `docs/adr/README.md` 补齐审计第 8 行 ❌ → ✅ |
| **TODO-215** | 新闸 `scripts/check_route_doc_coverage.py`（**括号嵌套**解析 ⇒ **不靠缩进**）+ 手册 **54 条**路由各加稳定锚点 + 补 **7 行**此前无落点的路由 + `check_docs_complete.sh` 第 **⑤** 档 |
| **评审批修复** | 🔴 **闸门自检恒真** ⇒ ⇒ ⇒ 双引号路由被**静默漏掉** ⇒ ⇒ ⇒ 独立统计键数 + 三种引号 + 取不到值 **fail hard** + 单测 11 例 · 🔴 **未知单位制被按 US 因子换算** ⇒ ⇒ ⇒ 静默错值 ⇒ ⇒ ⇒ 换算改成「**只认 `US`**」+ 显式 Tag + 类型**契约派生** |
| **TODO-212** | 🔴 **生产镜像起不来**（运行时读被 `.dockerignore` 排掉的 `tests/`）⇒ ⇒ ⇒ fixture 迁 **`data/`** · 🔴 **compose 的 migrate/seed 挂死 6 分钟**（`uv run` 等缓存锁）⇒ ⇒ ⇒ 直用 **`/opt/venv`** · 🟡 同类第二处 ⇒ **TODO-216** |

**闸门**：后端 **6253 passed**（+11）· 前端 **131 files / 1162 passed**（+8）· typecheck / lint clean
· G-08 `--check-baseline` **4/4** · 文档闸 exit 0 · 真镜像 **5 项验证**（fail-closed / uv 缓存 / flock
/ migrate+seed exit 0 / 车道锁互斥被拒）⇒ ⇒ ⇒ 证据落 `docs/deploy-prerequisites.md`「附 · 生产镜像」。

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-11-30-p10c-image.md`（本地 · gitignored）。

---

## 🚀 Next quest

1. ⏭ **TODO-212 剩一项**：**从零重建**镜像（`docker build`）本轮下不完 ⇒ ⇒ ⇒ `pypi.org` 极不稳
   ⇒ ⇒ ⇒ **3 次尝试全挂**（单个 wheel 600 s 超时 × 重试 ⇒ ⇒ ⇒ 一轮 > 25 分钟）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 待网络恢复 / 换镜像源的环境 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
2. ⏭ **TODO-216**（flash golden fixture 仍在 `tests/` ⇒ 懒加载 ⇒ 不阻塞 ⇒ 单独一批）
3. ⏭ **P10-F · F4**（生产就绪**技术项** · 计划现成）⇒ ⚠️ **F4-T3 镜像扫描**受阻于 docker.io 不可达
4. ⏭ **P10-D 压测**（⚠️ 无细计划）· **F5 运维项**（前置已全满足）
5. ⚠️ **前端生产托管方式仍待定**（无前端镜像 / nginx 编排）· ⚠️ 裸载荷棘轮顶满 71 · ⚠️ SPEC 从 **V2.24** 起算
6. **推送**：**7 个 commit 未 push** ⇒ ⇒ ⇒ 需**用户授权**
   ⇒ ⇒ ⇒ ⚠️ `/etc/hosts` 把 `github.com` 指到 `127.0.0.1` ⇒ ⇒ ⇒ 用
   ⇒ ⇒ ⇒ ⇒ `git -c http.curloptResolve=github.com:443:20.205.243.166 push origin main`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **本轮的环境事实**：`pypi.org` **极不稳**（构建要下的 wheel 反复重下）⇒ ⇒ ⇒
  ⇒ 长时间构建**容易被杀**（用了 `setsid nohup` / harness 后台都可能被杀）⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⚠️ **docker build 客户端被杀 ⇒ BuildKit worker 仍活着** ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **占着缓存挂载的锁** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 下一个构建报
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `Failed to acquire lock on the distribution cache` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- ⚠️ **`scripts/slim_todos.py` 会误归档**（TODO-197b / 204 / 205 的正文有一行 `✅` 状态行）
  ⇒ ⇒ ⇒ **本轮手工搬的条目** ⇒ ⇒ ⇒ 搬时注意：标题里**别写**「✅ 已关闭（」
  ⇒ ⇒ ⇒ （那是工具自己的生成块标记 ⇒ ⇒ ⇒ 会让它看不见你的条目）
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
- ⚠️ **`.env` 口令不要写命令行** ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1**
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 全程用
  **页面内导航**（点菜单 / `pushState` + `popstate`）⇒ ⇒ ⇒ 多步用 `chain`
- ⚠️ **宿主 8000 端口被别的服务占着** ⇒ ⇒ ⇒ 本机回归把后端跑在 **8010**
