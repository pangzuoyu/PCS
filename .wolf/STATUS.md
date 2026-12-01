---
description: session handoff, regenerate with /handoff when a quest finishes
budget_tokens: 1200
---
# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-01（第 56 轮：
> **TODO-216 闭合**（flash golden fixture 出 `tests/` ⇒ 并加 AST 架构守卫））
> ⇒ ⇒ ⇒ **未 push**。保持 <2k tokens。

---

## ✅ Done（第 53~57 轮 · 2026-11-30 ~ 2026-12-01 · **未 push**）

**范围**：用户裁决「先清三个零散 TODO」⇒ ⇒ ⇒ **TODO-213 / 214 / 215 闭合**
⇒ ⇒ ⇒ 独立评审查出 **2 HIGH** ⇒ ⇒ ⇒ 全修 ⇒ ⇒ ⇒ 顺手做 **TODO-212 真镜像验证**
⇒ ⇒ ⇒ 查出 **3 个 dev 通道看不见的缺陷** ⇒ ⇒ ⇒ 全修 ⇒ ⇒ ⇒ **TODO-216** 收尾
⇒ ⇒ ⇒ **TODO-217 台账一致性**（第 57 轮）。

| 批 | 落地 |
|---|---|
| **TODO-213** | `meta/enums` 19 → **20 组**（后端加 `UnitSystem` + **独立** label 表）· 前端 `UnitSystemSwitch` **从后端取**（拉不到 ⇒ 退回兜底）· mock seed 补第 20 组（**全列举**模型 ⇒ 少一组 `tsc` 就红）· 契约增量 ⇒ 类型已重生成 |
| **TODO-214** | **ADR-0052**（观测栈三条决策 · 各带「**被否决的替代方案**」）⇒ ⇒ ⇒ 权衡**取自 buglog 的评审批原始发现** ⇒ ⇒ ⇒ `docs/adr/README.md` 补齐审计第 8 行 ❌ → ✅ |
| **TODO-215** | 新闸 `scripts/check_route_doc_coverage.py`（**括号嵌套**解析 ⇒ **不靠缩进**）+ 手册 **54 条**路由各加稳定锚点 + 补 **7 行**此前无落点的路由 + `check_docs_complete.sh` 第 **⑤** 档 |
| **评审批修复** | 🔴 **闸门自检恒真** ⇒ ⇒ ⇒ 双引号路由被**静默漏掉** ⇒ ⇒ ⇒ 独立统计键数 + 三种引号 + 取不到值 **fail hard** + 单测 11 例 · 🔴 **未知单位制被按 US 因子换算** ⇒ ⇒ ⇒ 静默错值 ⇒ ⇒ ⇒ 换算改成「**只认 `US`**」+ 显式 Tag + 类型**契约派生** |
| **TODO-212** | 🔴 **生产镜像起不来**（运行时读被 `.dockerignore` 排掉的 `tests/`）⇒ ⇒ ⇒ fixture 迁 **`data/`** · 🔴 **compose 的 migrate/seed 挂死 6 分钟**（`uv run` 等缓存锁）⇒ ⇒ ⇒ 直用 **`/opt/venv`** · 🟡 同类第二处 ⇒ **TODO-216** |
| **TODO-216** | flash golden fixture `git mv` 到 **`pcs-backend/data/`** · service + 两个测试文件共用同一份 · ✅ **架构守卫** `tests/architecture/test_no_runtime_tests_path.py`（**AST** 判据 ⇒ 4 种拼法 ⇒ docstring 里引用 `tests/…` **不算** ⇒ 附**正反自测** + **变异自证**）⇒ ⇒ ⇒ **这一类不许再复发** · 真镜像实测 `get_golden_saturation_w_kg_kg(20.0,101.325)` = 0.014760495 正常 |
| **bug-2253** | 🔴 上一批的 compose 改动**漏同步守卫**（`test_seed_uses_the_frozen_uv_entrypoint` 断的是**已被推翻的决策**）⇒ ⇒ ⇒ 且上批**全量跑在改动之前** ⇒ ⇒ ⇒ 「6253 passed」是**假绿** ⇒ ⇒ ⇒ 守卫改成断**新**形状（seed/migrate 各一条 · **不得出现 `uv run`**）+ 断前提（image 必须是 `pcs-backend:local`）|
| **TODO-217** | ✅ **台账自洽闸** —— ① **口径定死**（已关闭 = closed 表 unique 编号；还开着 = 正文里标题以编号开头 ∧ 不在已关闭集合里）② **单一真相源**：归档的第二张索引表**删掉** ⇒ `slim_todos.py` 改从 `TODOS.md` 自己读既有行 ③ 头部数字**由脚本算** ④ 新闸 `scripts/check_todo_ledger.py`（**8 条**判据 · 自测 **16 passed**）接进 `check_docs_complete.sh` 第 **⑥** 档 ⇒ ⇒ ⇒ 顺带修 **4 处**漂移（3 条已闭残留 · 3 条漏列 · `TODO-121` 重复行 · 归档老标题纳入检查）⇒ ⇒ ⇒ **bug-2254** |
| **TODO-218** | ✅ `slim_todos.py` 的判据改成**唯一判据**（「closed 表里有它」）⇒ ⇒ ⇒ 旧启发式（标题/状态行/「只有一个 ✅ 小节」）**全删** ⇒ ⇒ ⇒ 根因 = `TODO-197b` 正文里**恰好只有一个** ✅ 小节 ⇒ ⇒ ⇒ ⇒ **台账说它开着、脚本说它闭了** ⇒ ⇒ ⇒ 顺带把 closed 表里**5 条**「说闭了、正文说还开着」的（206/207/208/209/211）**移回 open 表**（保守方向）⇒ ⇒ ⇒ 真正搬走的只有 **204/205**（真闭了）⇒ ⇒ ⇒ 干跑 **0 条** · **bug-2255** |

**闸门**：后端 **6253 passed**（+11）· 第 56 轮 **6257 passed**（+4）· 第 57 轮 **6274 passed**（+17）· 第 58 轮 **6276 passed**（+2 = 归档判据回归守卫）· 前端 **131 files / 1162 passed**（+8）· typecheck / lint clean
· G-08 `--check-baseline` **4/4** · 文档闸 exit 0 · 真镜像 **5 项验证**（fail-closed / uv 缓存 / flock
/ migrate+seed exit 0 / 车道锁互斥被拒）+ 第 56 轮 **镜像内 golden 调用实测** ⇒ ⇒ ⇒ 证据落 `docs/deploy-prerequisites.md`「附 · 生产镜像」。

⚠️ QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-11-30-p10c-image.md`（本地 · gitignored）。

---

## 🚀 Next quest

1. ⏭ **P10-F · F4**（生产就绪**技术项** · 计划现成）⇒ ⚠️ **F4-T3 镜像扫描**受阻于 docker.io 不可达
2. ⏭ **P10-D 压测**（⚠️ 无细计划）· **F5 运维项**（前置已全满足）
3. ⚠️ **前端生产托管方式仍待定**（无前端镜像 / nginx 编排）· ⚠️ 裸载荷棘轮顶满 71 · ⚠️ SPEC 从 **V2.24** 起算
4. **推送**：**21 个 commit 未 push** ⇒ ⇒ ⇒ 需**用户授权**
   ⇒ ⇒ ⇒ ⚠️ `/etc/hosts` 把 `github.com` 指到 `127.0.0.1` ⇒ ⇒ ⇒ 用
   ⇒ ⇒ ⇒ ⇒ `git -c http.curloptResolve=github.com:443:20.205.243.166 push origin main`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **本轮的环境事实**：`pypi.org` **极不稳** ⇒ ⇒ ⇒ 长时间构建**容易被杀**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **docker build 客户端被杀 ⇒ BuildKit worker 仍活着**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **占着缓存挂载的锁** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 下一个构建报
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `Failed to acquire lock on the distribution cache`
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- ⚠️ **`scripts/slim_todos.py` 会误归档**（正文有一行 `✅` 状态行就会中招）
  ⇒ ⇒ ⇒ 手工搬条目时标题里**别写**「✅ 已关闭（」
- ⚠️ **默认车道零连真 PG** ⇒ ⇒ ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
- ⚠️ **`.env` 口令不要写命令行** ⇒ ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1**
- ⚠️ **后台 pytest 可能被杀**（输出 0 字节 ⇒ 没结论）⇒ ⇒ ⇒ 长跑测试落 **日志文件**再读
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **`pkill -f "pytest -q"` 会匹配到自己的命令行** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- ⚠️ **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ **掉登录** ⇒ ⇒ ⇒ 全程用**页面内导航**
- ⚠️ **宿主 8000 端口被别的服务占着** ⇒ ⇒ ⇒ 本机回归把后端跑在 **8010**
