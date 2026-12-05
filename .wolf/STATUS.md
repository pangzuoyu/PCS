# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-05（第 70 轮：
> **TODO-045 闭合** —— `dataIndex` 闸：**边界关闭** + **覆盖面补齐**
> ⇒ 台账还开 **45 条** · **未 push**（`7fbc1962` 起）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 70 轮 · 2026-12-05 · **未 push**）—— **TODO-045 闭合**（前端批）

| 任务 | 落地 |
|---|---|
| **实测（先量后做）** | 全仓嵌套 `dataIndex` 实测 **8 处**（条目写的「4 处、都在 `PsvComputePage`」**已漂移**）⇒ ⇒ ⇒ **在闸下的 = 0 处** ⇒ ⇒ ⇒ 那两个文件**没用** `StrictColumns` ⇒ ⇒ ⇒ `dataIndex` 是 antd 的 `string \| string[]` ⇒ ⇒ ⇒ ⇒ **写错一个段名完全静默**（与 bug-180 同形：整列在生产上是空的）⇒ ⇒ ⇒ ⇒ 类型错 / 组件测试 / 浏览器回归**全绿** |
| **根因** | **类型闸只能约束已经套上它的类型** ⇒ 闸没坏 —— **坏的是覆盖面** ⇒ ⚠️ **antd 自己的类型救不了**（探针：`DataIndex<T>` 含 `(SpecialString<T>\|number)[]` ⇒ 任意 `string[]` 合法）|
| **修法** | ① **边界**：新 `path()`（**逐层 `keyof` 推导** · **零 `as`**）⇒ 「段名合法但**路径不存在**」⇒ 类型错误 ② **形状**：`dataIndex` **不再接受裸数组**（⚠️ 标记带 `T` ⇒ 拿错对象也红）③ ⚠️ **棘轮**（**最关键**）：源码扫描「src/ 不许有裸的嵌套数组 `dataIndex`」（**先剥注释**，否则闸自己的 docstring 示例会被当真用法）⇒ 那 8 处**纳入闸下** |
| **守卫 15 例** | 形状 · **反向**（`path()` 拒拼错的段 + 拒**段间路径不存在**）· ⚠️ 原「已知边界：抓不住」那条**保留但翻转**（条目要求「别当重复而删掉」）· **棘轮** |
| **变异 4 处** | ① 退回宽松 `dataIndex` ⇒ tsc 红 ② 放松 `path()` 逐层约束 ⇒ tsc 红 ③ 站点退回裸数组 ⇒ tsc + 棘轮红 ④ 站点**段名拼错** ⇒ **tsc + 组件测试**红（⇒ 顺带补了「孔口尺寸 = 'F'」断言：原断言只看 row 的标签，**不证明 dataIndex 取到值**）|
| **闸门** | 前端 typecheck / lint clean · **132 files / 1173 passed**（+4）· 后端默认车道 **6384 passed**（EXIT=0 · 12m58s · ⚠️ 台账改了 ⇒ 必须复跑：`test_check_todo_ledger.py` **读 TODOS.md**）· 文档闸 exit 0（台账 **45 开 / 158 闭**）· **浏览器回归**：`/psv` 与 `/sim/streams/s-101`（血缘 Tab）渲染正常 · 控制台无 error · **410 请求全 2xx** |

**更早**：第 69 轮 = **TODO-229**（全端点 422 契约形状对齐运行时）· 第 68 轮 = **TODO-227**（`seed_e2e_flows --reset` ⇒ 共用核心 `_purge.py`）· 第 67 轮 = 批 6+7（bug-190 写面 · 两条台账漂移 · TODO-096）· 第 66 轮 = 批 5（TODO-154 + `clean_e2e_residue.py`）· 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 8**（还开 **45** 条）⚠️ **上一轮的「🟢 小修」清单实测不准** ⇒ ⇒ ⇒
   **动手前先量**（本轮教训：TODO-045 写着「4 处」实测 8 处 ⇒ 且**真问题更大**）：
   - **TODO-032**（真库测试文件迁 SQLite fixture）⇒ **实测 31 个文件**用 `get_async_session_factory`
     ⇒ 其中 **29 个**的用例被 `skipif(pcs_test)` **永久跳过**（默认车道 **71 个 skipped**）
     ⇒ ⇒ ⇒ 真正的债是**那 71 个从不跑** ⇒ 迁移是**全目录工程**（不是 4 文件修补）；
   - **TODO-035**（物流校验 22 条）⇒ ⚠️ **扩展点不存在**（`conflict_resolver.py` **0 个 `def check_`**）
     ⇒ ⇒ ⇒ **动手前必须先裁决扩展点形态** ⇒ ⇒ ⇒ **交人裁**；
   - **TODO-034**（Excel 模板版本）⇒ **功能**（新字段 + 校验 + 错误码）⇒ ⇒ ⇒ 不是小修；
   - **TODO-014**（设备「同步中」标记）⇒ ⚠️ **前端拿不到判定的第二个事实** ⇒ ⇒ ⇒ **先要后端加派生字段**
     ⇒ ⇒ ⇒ **后端契约变更** ⇒ ⇒ ⇒ 不是小修；
   - **TODO-045** ✅ **已闭**（本轮）· **TODO-100** ⇒ **下一轮 ce-code-review 的 scope 指令**
     ⇒ ⚠️ 实测：2026-11-02 之后的 **5 份评审报告都没覆盖**那三项 ⇒ ⇒ ⇒ **触发条件从未兑现**；
   - **TODO-119**（加锁读通用化）⇒ ⚠️ 实测有 **4 处**各自写着加锁读（`stream_service` /
     `records_actions` / `deliverable_service` / `numbering_service`）⇒ ⇒ ⇒ 且后两处**没有**
     `populate_existing` ⇒ ⇒ ⇒ ⇒ 「需求是否一致」已有答案 ⇒ ⇒ ⇒ **可评估抽 `app/db/locking.py`**。
2. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
3. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径 · TODO-226 应急联系人
4. **推送**：`7fbc1962` 起**未 push**（以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ 需**用户授权**
5. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`
   （`cp pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json`）

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量**（本轮实测：TODO-045 写「4 处」实际 8 处；
  TODO-032 写「4 个文件」实际 31 个）⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ `docker compose --profile pg up -d` 会因 **openldap 镜像**拉不动整体失败
  ⇒ **只起 `postgres-pgtest` + `redis`**（`docker compose up -d postgres-pgtest redis`）
  ⇒ ⚠️ **Redis DB 9 的陈旧状态会让 PG 车道挂死**（`receive_json()` 无超时）⇒ 先查 `dbsize`（=0 就不用管）
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
  · 默认车道零连真 PG ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh` · **PG 与 E2E 车道互斥**
- ⚠️ **新测试文件不许自建 ASGI client**（strict_client 棘轮）⇒ 先看 conftest 有没有 `client` / `strict_client`
- ⚠️ **pre-commit hook 会自动跑 A-08 契约闸**（改了 openapi/schemas 就触发 ⇒ 会重新生成产物）
