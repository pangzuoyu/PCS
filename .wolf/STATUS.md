# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 75 轮 · **批 A = TODO-014**
> 设备「同步中」标记 —— 后端暴露 `actual_data_status` + 源侧签署状态，前端加「同步」列）
> ⇒ 台账还开 **53** 条 · ⚠️ 本批（3 个 commit）**未 push**（等授权）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 75 轮 · 批 A · 2026-12-06 · ⚠️ **未 push**）—— TODO-014「设备同步中」

| 任务 | 落地 |
|---|---|
| **① 契约加两个标量** | `EquipListResponse` 加 `actual_data_status`（**必填** · 模型列非空）+ `source_sign_status`（**可空**）⇒ `_to_response` **无 `from_attributes`** ⇒ ⇒ ⇒ **4 个响应点全改**（列表 / 详情 / `POST /{id}/sync` / `POST /bulk-sync`）|
| **② 批量取源侧状态** | `app/services/equip_list/source_resolver.py::get_source_sign_statuses` ⇒ 按 `source_module` 分组 ⇒ **每模块一条查询**（≤ 8 条 · **禁 N+1**）⇒ ⚠️ **过 `to_value()`**（bug-116：SQLite 是 str / PG 是 enum 成员 ⇒ 不归一 ⇒ 前端词表永不命中 ⇒ **不报错**）|
| **③ 前端「同步」列** | `EquipmentListPage.tsx` ⇒ `NEED_RECALC` ⇒「需重算」（优先）· 来源 ∈ {STALE, CHANGE_PENDING, CHANGED} **且**设备 `sign_status == CHECKED` ⇒「同步中」· `null` ⇒「—」（**「不知道」≠「同步中」**）⇒ ⚠️ **不编造 5 分钟到期**（**没有数据源**）|
| **④ 测试 11 例** | 后端 `tests/api/v1/test_equip_list.py` +7（源 CHECKED 透传 / 源 STALE 可见 / 源不存在 ⇒ null / 模块不支持 ⇒ null / `actual_data_status` 透传 / **N+1 棘轮** / sync 响应带源状态）· 前端 +4 · **真库专属** `tests/services/equip_list/test_source_sign_statuses_pg.py` +2（**PG 原生枚举**归一 ⇒ **默认车道测不到** ⇒ 只能上真 PG）|
| **闸门（车道逐条列名）** | 默认 **6391 passed / 202 skipped / 8 deselected / 1 xfailed**（864.65 s）· **pcs_test 103 passed**（27.60 s）· PG **53 passed**（54.06 s）· E2E **40 passed**（18.66 s）· 视觉 **4 passed**（5.19 s）· 前端 typecheck clean · lint RC=0 · **vitest 1185 passed**（134 文件）· Playwright mock **23 passed** · **真后端 9 passed**（含 `/equipment-list` 路由扫描 ⇒ **新增必填字段没把真后端打挂**）· ruff 0 · SAST 0 · 裸字段 **71 = 基线 71** · OpenAPI `--check-baseline` **RC=0** · 文档闸 + 台账闸 RC=0（**还开 53 / 已闭 161**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **变异证据** | N+1 棘轮 ⇒ 改回「按行查」**红**（「查了 3 次 pump_results」）· PG 枚举棘轮 ⇒ 改 `str()` **红**（`'RecordSignStatus9.STALE' == 'STALE'`）⇒ ⇒ ⇒ 两条棘轮**都有效** |
| **登记 3 条** | **TODO-238** 🟠 ADR-0025 **传播机制在生产里不存在**（`propagate_to_equipment` 只处理 `PipingResult` · PIPING 不在 dispatch 表 · cron 只调 `scan_stale()` · `mark_stale_then_propagate` 只从 `change_impact.py:323` 到达 · `scan_attempts` **无调用方** · `auto_sync_enabled` **零消费方**）⇒ ⇒ ⇒ 「同步中」可能**长期为真** · **TODO-239** 🟡 设备状态筛选器词表 `A/B/C/D` ≠ 后端 `N/E/D/M/F` ⇒ **永不命中** · **TODO-240** 🟡 ADR-0025 发布期要求未实现（本批只「可见」没「拦截」）|

**更早**：第 74 轮 = **QA 遗留清理**（docstring raw 化 5 处 + mock 会话可刷新恢复 · ⚠️ **未 push**）· 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **批 B = TODO-034（Excel 模板版本管理）**（计划：`docs/superpowers/plans/2026-12-06-todo-014-034-035.md` 批 B 节）
   - 用户已裁决：**版本存 `sim_imports` 列**（可审计）· 无版本**警告但接受** · 表头不匹配**本批修 + 补往返测试**。
   - ⚠️ **🚩 下发的模板今天根本导不进去**（实测）：模板写 `Temperature (°C)` / `Component Name (alias ok)`，
     parser 要求精确 `Temp (°C)` / `Component Name` ⇒ 下载→上传 ⇒ **422 `SIM_IMPORT_PARSE_ERROR`**；
     而 `test_sim_imports_template_endpoint.py:150-166` **把错名字锁死了** ⇒ ⇒ ⇒ 本批要改它。
   - ⚠️ **本批要写迁移** ⇒ ⇒ ⇒ `pcs_pgtest` / `pcs_test` **各起独立进程** `alembic upgrade head`
     （alembic settings 是 **pydantic 缓存实例** ⇒ 同进程换库**不生效**）⇒ ⇒ ⇒ **直查库**确认列存在。
   - ⚠️ `STREAM_TEMPLATE_VERSION_MISMATCH` **已被 P8 报表模板域预占** ⇒ ⇒ ⇒ 一个码两个域 ⇒ 登记。
2. ⏭ **批 C = TODO-035（物流校验 22 条）**：18 条待做（已实现 4 条 PRX-V01/V03/V05/V06）⇒ ⚠️ **扩展点形态已裁**（模块级 `PROII_RULES` 元组 · 扩 `resolve_proii_import` 签名带原文 · 接线改 parser + 接 `preview_proii`）
   ⇒ ⇒ ⇒ ⚠️ **连带发现**：现存 PRX-V01/V03/V05 读的「out 侧」其实**全是 inp 侧** ⇒ 改正后可能让真实工程**从绿变红**（BLOCK 级）⇒ ⇒ ⇒ **接线前先在 `sample/dmc.inp`/`dmc.out` 上跑一遍**。
3. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行）⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ **须经用户批准**才能执行）
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
6. ⚠️ **推送**：第 74 轮**已 push**（`origin/main` = `7140c25e`）⇒ **批 A 的 3 个 commit + 计划 commit（`75c732be`）未 push** ⇒ **需用户授权**才推
7. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改契约**时）：`docs/architecture/module-dependencies.md`
   （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）· `pcs-backend/docs/openapi-baseline.json`

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（**每条都得单独跑**，`pg`/`e2e`/`pcs_test` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **默认车道测不到 PG 原生枚举** ⇒ ⇒ ⇒ 跨库 enum/str 的代码**必须**另写 **pcs_test 车道**的用例。
- ⚠️ **N+1 棘轮的源 id 必须各不相同** ⇒ ⇒ ⇒ 否则「按行查」与「按组查」**不可区分** ⇒ ⇒ ⇒ 棘轮**假绿**（⇒ 第 4 种车道恒绿：去重把差异抹掉了）。
- ⚠️ **「断言」≠「机制被证明」** ⇒ ⇒ ⇒ 每条棘轮都要**做一次变异**看它**红**（bug-2105：别把错值锁进基线）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**。
- ⚠️ **E501 按显示宽度算**（CJK 2 列）⇒ ⇒ ⇒ `len()` / `awk length` **都骗人** ⇒ ⇒ ⇒ 只信 `ruff check`。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死**（`receive_json()` 无超时）⇒ 先查 `dbsize`（=0 就不用管）
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
  ⇒ ⚠️ **`rtk proxy ps`**：rtk 会折叠 `ps` 输出 ⇒ 判「进程还在不在」要用 `rtk proxy ps -ef`
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **真后端通道的后端跑完即停**（`scripts/serve_e2e_backend.sh` **整个生命周期占着车道锁** ⇒ PG / E2E 车道起不来）
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· **新测试文件不许自建 ASGI client**（strict_client 棘轮）
- ⚠️ **「报告/清单里写了 N 处」不是事实** ⇒ ⇒ ⇒ 缺陷清单**必须自己复扫**
- ⚠️ **计划要放项目目录**（`docs/superpowers/plans/`）⇒ ⇒ ⇒ 不是 `~/.claude/plans/`。
