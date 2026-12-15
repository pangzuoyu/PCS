# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-15（第 **119** 轮 ·
> **裁决实施批 C 落地完毕**（`TODO-238` · 4 个任务 + 整分支评审**修复轮** + 批末闸门）⇒ 四条车道全绿
> ⇒ **CRITICAL 0 · HIGH 0** ⇒ 台账 **还开 34 条** / **已闭 247 条**
> ⇒ ⚠️ **只在 `main`（本地）· 未 push**
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ **裁决实施批 A / B / C 三批都已落地并通过批末闸门** ⇒ ⇒ ⇒ **下一段 = 剩余实施批**：

1. ⭕ **实施批 · 有序依赖**：**`TODO-240`**（新增发布端点并挂发布期闸）⇒ ⇒ ⇒ **下一批就是它**
   （必须排在 `TODO-238` 之后；`TODO-238` 已闭 ⇒ 依赖已满足）
2. ⭕ **实施批 · 配置面**：`TODO-206` 挂 config 资产（**须定 `ProjectTemplate.status` 与 `ConfigAsset.status` 的单一真相源**）·
   深审代录闸 ⇒ 落地 `customer_approval_config`（按项目配置）· `TODO-219` 开 autoescape（**连带删 `sast_exemptions.json` 那条豁免**，否则 C2 红）
3. ⭕ **实施批 · 大件（要单独排时间窗）**：`TODO-220` 升 react-router v7（**必须连带浏览器回归**：路由逐条 200）·
   `TODO-287` 换 **trixie**（两个 Dockerfile + 重解 digest + **全量回归**；按 **trivy** 口径）·
   `TODO-026` 按仓内 **12 类**全做 `data_sheet_json`（**须登记 SPEC 修订**）· `TODO-040` 图形层 + 拓扑持久化端点
4. ⭕ **实施批 · 镜像**：`TODO-292` 构建镜像**排除 vendored Rust GUI 目录**（+ 扫描闸说明）· `TODO-293` pip 自身 6 条 CVE
5. ⭕ **实施批 · 存量回填**：`TODO-297` 存量 `report_files.file_sha256` 一次性回填脚本（**不得重写文件**）
6. ⭕ **实施批 · 夹具收敛**：`TODO-141` 全量测试迁 `strict_client`（**棘轮只许降**：102 ⇒ 用 `client` 的文件数）·
   `TODO-288` `spec/` 的 `source_type` 词表 ⇒ 代码 13 值 · `TODO-289` 68 个手写类型迁契约派生 ·
   `TODO-290` 真实 LDAP 登录前端入口 · `TODO-284` / `TODO-283` 词表失真
7. ⭕ **交人残留（**非代码**）**：`TODO-224` 备份（**RPO 无界 = 已知接受的风险**）·

---

## ✅ Done（第 119 轮 · **裁决实施批 C** · 2026-12-15 · **本地未 push**）

| 段 | 落地 |
|---|---|
| **Task 1**（`TODO-238` ①）| **来源模块共享真相源** `app/services/equip_list/source_modules.py`（8 模块 · `module`/`orm_cls`/`id_col`/`auto_sync`/`source_service`）⇒ `source_resolver` 由它派生 ⇒ 顺带修掉 `HEAT` 的 `id_col` 写成**不存在的** `heat_id`（真列 `heat_exchanger_id` ⇒ HEAT 同步此前**恒抛 AttributeError**）⇒ commit `5faa7a6e` |
| **Task 2**（②）| CIA 传播扩到 **8 个模块**（此前只认 `PipingResult` ⇒ 与 `source_module` 取值域**互不相交** ⇒ 恒返回 0）· 失败计数落 `audit_logs`（**零 Schema 变更** · `detail_json.reason=SCAN_FAILED` + 单调 `seq` ⇒ 计数与行序无关）⇒ 连续 3 次 ⇒ `NEED_RECALC`（此前 `scan_attempts` **零调用方** ⇒ 永不触发）⇒ commit `034d5d8c` |
| **Task 3**（③）| 新建 `app/services/equip_list/linkage.py::sync_equipment_sources`（来源 STALE/CHANGED ⇒ 设备 CHECKED ⇒ 标 STALE）⇒ 挂 **5 分钟兜底 cron** `scan_stale_full` ⇒ ADR-0025「≤ 5 分钟窗口」**从空变有内容** ⇒ commit `d65cc7cf` |
| **Task 4**（④）| `equip_list.auto_sync_enabled` 接线（SPEC P9 §3.2.5 · 此前**零消费方**）⇒ 来源 CHECKED + `auto_sync=True` + 设备行**缺失** ⇒ **只创建不覆盖** ⇒ 两种键都查 ⇒ commit `17400393` |
| **整分支评审** | 范围 `78724af4..17400393` ⇒ **1 Critical + 8 Important + 8 Minor + 6 declined** ⇒ **Critical/Important 同一趟修完**（每条先红后绿）|
| **① Critical** | 联动异常被吞（记日志后 `continue`）⇒ **不写失败审计** ⇒ 升级路径在生产清扫路径上**不可达** ⇒ 异常记 `FAILED` + 审计逐行 try ⇒ commit `b8321404`（bug-2386）|
| **② Important ×5** | VESSEL `source_service` 按 sizing 6 判别列派生（SPEC P7 §4.3 C-08）· `create_only` 锁内复查（TOCTOU）· 逐行 `begin_nested()` savepoint · 清扫内 `commit=False`（一轮 = 一个事务）· `IN (...)` 按 500/批切 ⇒ commit `37e62d8e` |
| **③ Important ×2** | 清扫入口取**全局 advisory lock**（两轮串行 ⇒ `seq` 不撞）· 达阈值记 **WARNING 日志**（「+ 告警」的真通道未接 ⇒ `TODO-305`）|
| **④ 批末闸门** | 车道 **5 条全 exit 0**（默认 **7759 passed** · pcs_test 103 · **PG 63** · **E2E 56** · 视觉 4）⇒ 闸门 **12 条 + G-08** 全 0 ⇒ **两库 `alembic check` 各 0**（`p10_022 (head)` · 独立进程）⇒ 前端 typecheck/lint 0 · vitest **150 文件 / 1308** · 浏览器 login/dashboard/设备/物流可达 · 控制台无 error |
| **⑤ 台账/留痕** | `TODOS.md` **还开 34 / 已闭 247**（`check_todo_ledger.py` exit 0 · `slim_todos.py` 归档 1 条）⇒ 新登记 **`TODO-301..307`**（SPEC/ADR 三处偏差 + C-08 TypeCode + 告警通道 + `scan_stale` 覆盖 + 评审 6 MINOR）⇒ 实施台账逐字复制进 **`docs/ce-decisions/2026-12-15-ruling-batch3-implementation-ledger.md`** ⇒ 本批 SDD 工作区**已删** |
| **⑥ 收尾** | 依赖图重生成（`gen_module_dependencies.py` · 357 模块）· 缺陷补记 **bug-2383/2384/2385/2386** |

---

## Context

- 分支 `main` · **本地未 push**（`origin/main` 仍 `4aa24eaf`）⇒ 三批共 40+ commits 待推。
- ⚠️ **PG 车道与 E2E 车道互斥**（同一库 `pcs_pgtest`）⇒ **严格串行**（PG 先 · E2E 后）⇒ 入口**只有**
  `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 标记在默认车道被**静默 skip**）。
- ⚠️ **每个车道用「独立日志文件 + 以 `EXIT=` 行为完成标记」** ⇒ ⇒ ⇒ **百分比行不是完成证据**
  （本轮第一次默认车道：会话压缩后后台进程被杀 ⇒ 日志停在 8% 无 `EXIT=`；手工重启的第二份进程与残留进程
  **写同一日志** ⇒ 行互相覆盖 ⇒ 「看起来 69%」其实不是一次运行的输出 ⇒ 重跑一次拿到干净结果）。
  ⚠️ **别让两个进程写同一个日志**（残留进程最难认）⇒ 换文件名。
- ⚠️ **跑车道时别并发别的 CPU 任务**（假红都是**墙钟型** ⇒ 先怀疑争用；**值型断言 ⇒ 真缺陷**）⇒ **假红必须独占复跑**
  ⇒ **闸门脚本别与车道并发**；只读文档检查不碰 DB ⇒ 可并发。**跑测试时别改源码** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**）
  ⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · **永不用** `Config.set_main_option('sqlalchemy.url', …)`。
- ⚠️ **改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`**（否则默认车道红）· **改契约 ⇒ 滚 `openapi-baseline.json`**
  · **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**（否则 `check_docs_complete.sh` 红）。
- ⚠️ **新写 `tests/api/v1/**` 的文件 ⇒ 用 `strict_client` 而不是 `client`**（`client` 把项目守卫 mock 成永远 True
  ⇒ 测不出守卫缺陷）⇒ ⇒ ⇒ `strict_client` **不补授权** ⇒ 必须显式 `grant_actor_project("<token 的 sub>", project_id)`
  ⇒ ⇒ ⇒ 否则 404。⚠️ **用 `client` 的文件数是只许降的棘轮**（`test_client_fixture_usage_guard.py` · `CLIENT_FILE_BASELINE = 102`）
  ⇒ ⇒ ⇒ **不许抬它来消红**。
- ⚠️ **`tests/services/` 无 `__init__.py` 而 `tests/services/equip_list/` 有** ⇒ pytest 9 的 **node-based**
  fixture 匹配会**选错 conftest**（`make_asset` 返回 `ConfigAsset` vs `_AssetBundle`）⇒ ⇒ ⇒ **整条默认车道才是权威**
  （子集跑会假红）。
- ⚠️ **规则类知识在 `.wolf/cerebrum.md`** ⇒ 按主题查别通读 · 新教训并进已有条目（**零新条目**）· **归档 ≠ 作废** · **别用行号引用**。
