# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-02（第 68 轮：
> **TODO-227 闭合** —— `seed_e2e_flows.py --reset` 的手抄删表清单换成**共用核心**
> ⇒ 台账还开 **47 条** · **未 push**。⚠️ 本文件 ~2k token（头部原来写的「<2k」曾过期成 ~7k ⇒ 照实写）。

---

## ✅ Done（第 68 轮 · 2026-12-02 · **未 push**）—— **TODO-227 闭合**

| 任务 | 落地 |
|---|---|
| **根因** | `seed_e2e_flows.py --reset` 的 `_delete_own_rows` 用**手抄**的表清单 + 手抄顺序 ⇒ **既漏表**（`pms_items` 引用 `projects` ⇒ 不在清单里）**又顺序错** ⇒ 真库一删就炸（`fk_pms_items_project_id_projects`）⇒ 而这条路径**从没被跑到过**（E2E 车道**不走** `--reset` ⇒ 它在隔离 schema 自己灌种子）⇒ **没人知道** |
| **修法** | 抽**共用核心** `pcs-backend/scripts/_purge.py`（ORM metadata 推导子表 ⇒ **广度扩散** ⇒ **拓扑排序**（Kahn）⇒ **断环**）⇒ 两个脚本**同一套实现** ⇒ 不会「一边手抄、一边手抄」⇒ `users` 表**受保护**（`protected_tables` ⇒ 派生 id ⇒ 不删真人账号 · 只删授权行） |
| **断环的坑** | `projects.workspace_id` **NOT NULL** ⇄ `workspaces.project_id` **可空** ⇒ 互指 ⇒ 「reset 自己的行」场景里**所有** workspaces 都是 doomed ⇒ **没有存活的父行可改指** ⇒ ⇒ ⇒ **必须优先断「子列可空」的那条**（置 NULL）⇒ 破环后拓扑序 = 先删 `projects` · 后删 `workspaces` |
| **顺带修好** | 上一轮重构**误删** `_IDENTITY_COLUMN` 与 `tuple_` 导入 ⇒ `clean_e2e_residue.py` 的**干跑路径** `NameError`（ruff F821 才抓到 ⇒ 干跑路径无测试覆盖）⇒ 补回 + 别名导入改成模块级导入（消 ruff I001） |
| **守卫 4 例** | 默认车道 3 例（`pms_items` 那行**被删掉**且**不炸** · `users` 幸存 · 两脚本**共用**核心 · 手抄清单不许回来）+ **PG 车道 1 例**（真 PG 外键强制生效 · 全程**回滚** ⇒ 共享库**零残留**）· **变异验证 2 处**：① 去掉广度扩散 ⇒ `sqlite3.IntegrityError: FOREIGN KEY constraint failed` ② 断环不优先可空 ⇒ 2 例红 |
| **闸门** | 默认车道 **6378 passed**（171 skipped · 8 deselected · 1 xfailed · 13m08s · EXIT=0）· **PG 53** · **E2E 40** · **视觉 4** · 文档闸 exit 0（台账 **47 开 / 156 闭**）· SAST / 镜像扫描 / 告警规则 / A-08 契约闸 全 exit 0 · 前端**零改动** ⇒ 沿用上批 |

**更早（第 58~67 轮）**：第 67 轮 = TODO 清理批 6+7（bug-190 写面收窄 · 两条台账漂移闭合 · **TODO-096** 闭合：30 个工作流端点的 4xx 进契约 · 新登记 **TODO-229**）· 第 66 轮 = 批 5（**TODO-154 整条闭合** + `clean_e2e_residue.py` + 首删 25 行）· 第 62~65 轮 = 批 1~4（关 13/5/7/3 条 · 台账闸 C9 补**第三种**闭合形状）· 第 58~61 轮 = **P10-F**（F4 技术项 / F5 运维 / F6 部署前置 + 证据档 `docs/production-readiness-F*-evidence.md`）。

---

## 🚀 Next quest

1. ⏭ **TODO-229**（422 契约形状**全局**写错 · **315 个端点**）—— 本仓的 `RequestValidationError`
   处理器返回**统一信封** `ErrorResponse`，而 FastAPI 自动加的 422 引用 `HTTPValidationError`
   ⇒ **两者分叉** ⇒ **没有任何一道关卡**会红。
   ⇒ ⇒ ⇒ **机制已查清**（FastAPI 0.135.3 源码）：`include_router` 传
   `route_class_override=type(route)` ⇒ ⇒ ⇒ **父 router 的 `route_class` 被忽略**
   ⇒ ⇒ ⇒ **两条路**：① 自定义 `APIRoute` ⇒ **要逐个改 60 多个 router**
   ⇒ ⇒ ⇒ ② **自定义 `app.openapi()`** 后处理（**一个地方** · 判据从 spec 自己读
   ⇒ 「有 `requestBody` 或 `parameters`」）⇒ ⇒ ⇒ ⇒ **推荐 ②**（代价写进条目了）
   ⇒ ⇒ ⇒ ⇒ ⚠️ ② 的**隐藏代价**：自定义 `openapi()` 必须**照抄** FastAPI
   `FastAPI.openapi()` 的**全部元数据参数**（title/version/routes/tags/servers/…）
   ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级时它会静默漂** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **守卫必须断
   「生成结果与 `get_openapi` 的元数据一致」**
   ⇒ ⇒ ⇒ ⇒ 解法草案已写进 `docs/solutions/framework-integration-issues/openapi-422-shape-must-match-the-runtime-envelope.md`
2. ⏭ **TODO 清理批 8**（还开 **47** 条）⇒ 已分类：① **交人/待外部**（147/148/196/220/221/224/225/226/167/091）
   ② **需人裁**（192 #9）③ **独立大工程**（039/040/026/046/055/062/064/092/098/105~111/128/129/138/141/145/146/155/229）
   ④ **可立即做**（🟢 小修：032/035/034/014/045/100/119 …）
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ ⇒ **须先写计划** ⇒ ⇒ ⇒ 写完**须经用户批准**才能执行）
4. ⚠️ **上线前置的 3 项未达成**（**交人**）：TODO-224 周期性备份（RPO 无界）· TODO-225 告警静默/升级路径（无 Alertmanager）· TODO-226 应急联系人（待填）
5. **推送**：本轮起**全部未 push**（实际数以 `git log --oneline origin/main..HEAD | wc -l` 为准）⇒ ⇒ ⇒ 需**用户授权**
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`
   ⇒ ⇒ ⇒ 否则批末闸红在**不相干**的测试上 ⇒ ⇒ ⇒ 解法文档
   `docs/solutions/workflow-patterns/new-module-must-regenerate-the-generated-docs.md`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **本轮的环境事实**：`docker.io` **不可达** ⇒ ⇒ ⇒ `docker compose --profile pg up -d`
  会因 **openldap 镜像**拉不动而整体失败 ⇒ ⇒ ⇒ **只起两个服务即可**
  （`postgres-pgtest` + `redis`，两者镜像本地都有）⇒ ⇒ ⇒ ⚠️ **Redis DB 9 里的陈旧状态
  会让 PG 车道挂死**（ws 通知用例的 `receive_json()` **无超时**）⇒ ⇒ ⇒ 先
  `docker exec pcs-redis-1 redis-cli -n 9 flushdb` ⇒ ⇒ ⇒ 后台 pytest 可能被杀 ⇒ 落日志文件再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）
  ⇒ ⇒ ⇒ **退出码 255 不是 1** · 默认车道零连真 PG ⇒ `pg` 用例**必须**走 `bash scripts/pytest_pg.sh`
- ⚠️ **PG 车道与 E2E 车道互斥**（同一个库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **不许并发跑**
