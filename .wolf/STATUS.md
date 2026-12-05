# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-05（第 69 轮：
> **TODO-229 闭合** —— 全端点 422 契约形状与**运行时**对齐
> ⇒ 台账还开 **46 条** · **未 push**（`fd82abe2` 起）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 69 轮 · 2026-12-05 · **未 push**）—— **TODO-229 闭合**

| 任务 | 落地 |
|---|---|
| **根因** | **框架默认值被应用覆盖了，契约还留着默认值** ⇒ `app/core/errors.py` 的 `RequestValidationError` 处理器渲染**统一信封** `ErrorResponse`，而 FastAPI 的 `get_openapi` 不知道有全局 handler ⇒ 仍按默认形状生成 422（`HTTPValidationError`）⇒ **299 个端点**分叉，**没有任何一道关卡**会红（ORM↔迁移看不见 · drift 闸比的是**同一份**生成物 · 裸载荷棘轮看不见 `ErrorResponse`）|
| **修法（路线②）** | 新模块 `pcs-backend/app/core/openapi_envelope.py` ⇒ `install_error_envelope_openapi(app)` 保存**框架自己的** `app.openapi` 再包一层 ⇒ 把「有 `requestBody` 或 `parameters`」的操作的 422 **就地**换成 `ErrorResponse` ⇒ 判据**从 spec 自己读**（新增端点自动覆盖）⇒ ⚠️ **不照抄** `FastAPI.openapi()` 的元数据参数（隐藏代价：升级会静默漂）⇒ 改为**调框架自己的方法** ⇒ **升级不会漂** |
| **实测** | **330 个 422 全部引用 `ErrorResponse`**（改前 299 引用 `HTTPValidationError`）· **除 422 外 spec 逐字未变** |
| **守卫 5 例** | ① 有输入 ⇒ 422 必须引用 `ErrorResponse`（**下限 300** ⇒ 不许空跑）② 反向断言「没有操作引用 `HTTPValidationError`」③ `ErrorResponse` 在 `components.schemas`（否则 `$ref` 悬空）④ ⚠️ **发布的 spec == 框架原始 + 我们的改写**（同时证明「没动别的」+「没照抄参数表」）⑤ **运行时 ↔ 契约**（真打一个 422）· **变异 3 处**（不安装 / 空转 / 只改第一个路径）⇒ 各 4 例红 ⇒ 还原 5 passed |
| **闸门拦下两处** | ① 🔴 新守卫**自建 ASGI client** ⇒ strict_client 棘轮红 ⇒ 改用 conftest `client`（`POST /api/v1/auth/login` 空体）⇒ docstring 写明「两边不是同一个 app 实例，但 handler 是同一套」· ② 🟡 台账闸 C2 红（头部 156 · 表 157）⇒ **不是台账漂了** ⇒ 是 `slim_todos.py` 与 `check_todo_ledger.py` **计数正则不同**（生成器只数 `TODO-*` · 校验器还数 `bug-*`）⇒ 口径对齐 + 新守卫 |
| **闸门** | 默认车道 **6384 passed**（171 skipped · 8 deselected · 1 xfailed · 12m55s · EXIT=0）· **PG 53** · **E2E 40** · **视觉 4** · 前端 typecheck/lint clean · **132 files / 1169 passed** · 文档闸 exit 0（台账 **46 开 / 157 闭**）· **A-08 契约闸 exit 0（baseline 已滚）** · SAST / 镜像扫描 / 告警规则 全 exit 0 · **浏览器回归**：login 200 · 5 条路由可达 · 控制台无 error · **209 请求全 2xx** |

**更早**：第 68 轮 = **TODO-227**（`seed_e2e_flows.py --reset` 的手抄删表清单 ⇒ 共用核心 `scripts/_purge.py`）· 第 67 轮 = 批 6+7（bug-190 写面 · 两条台账漂移 · **TODO-096** 30 端点 4xx 进契约 · 登记 TODO-229）· 第 66 轮 = 批 5（**TODO-154** + `clean_e2e_residue.py`）· 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**（F4/F5/F6 + 证据档）。

---

## 🚀 Next quest

1. ⏭ **TODO 清理批 8**（还开 **46** 条）⇒ 已分类：① **交人/待外部**（147/148/196/220/221/224/225/226/167/091）
   ② **需人裁**（192 #9）③ **独立大工程**（039/040/026/046/055/062/064/092/098/105~111/128/129/138/141/145/146/155）
   ④ **可立即做**（🟢 小修：032/035/034/014/045/100/119 …）⇒ ⇒ ⇒ **建议下一刀 = ④ 里的 🟢 小修**
   （批 6/7/8 已经把「独立大工程」里的 096 · 227 · 229 做掉三条）
2. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ 写完**须经用户批准**才能执行）
3. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径（无 Alertmanager）· TODO-226 应急联系人（待填）
4. **推送**：`fd82abe2` 起**未 push**（实际数以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ 需**用户授权**
5. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`
   （`cp pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json`）⇒ 否则批末闸红在**不相干**的测试上

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ `docker compose --profile pg up -d` 会因 **openldap 镜像**拉不动整体失败
  ⇒ **只起 `postgres-pgtest` + `redis`**（`docker compose up -d postgres-pgtest redis`）
  ⇒ ⚠️ **Redis DB 9 的陈旧状态会让 PG 车道挂死**（ws 通知用例 `receive_json()` 无超时）⇒ 先查
  `docker exec pcs-redis-1 redis-cli -n 9 dbsize`（=0 就不用管）· 分类器**会拦** `flushdb`
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ ⇒ ⇒ 长跑测试落**项目内**日志（`pcs-backend/.tmp/*.log`）再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
  · 默认车道零连真 PG ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh` · **PG 与 E2E 车道互斥**（不许并发）
- ⚠️ **新测试文件不许自建 ASGI client**（strict_client 棘轮）⇒ 先看 conftest 有没有 `client` / `strict_client`
- ⚠️ **pre-commit hook 会自动跑 A-08 契约闸**（改了 openapi/schemas 就触发 ⇒ 会重新生成产物）
