# PCS 台账「完全清理」总计划（2026-12-17 · 少批版）

> **For agentic workers:** 本文件是**总纲**（把台账 30 条还开着逐条落到**4 个批次**）。
> 每个批次开工前**另写一份实施计划**（`docs/superpowers/plans/YYYY-MM-DD-<批次>.md`），
> 按 `superpowers:writing-plans` 的 Task/Step 粒度写死文件、签名、测试。

**Goal:** 把 `TODOS.md` 还开着的 **30 条**全部结清（代码做完 / 文档改名 / 人给内容），台账归零。

**Architecture:** 30 条按**「改动面」**聚成 **4 批**（用户 2026-12-17 追加要求：分批尽量少）
⇒ 每批内部按依赖排序、不拆批；批间**串行**（有真实文件/契约冲突）⇒ 每批末跑一次完整闸门。
分组依据：① 基础设施 + 技术债（不动产品语义）② A 组裁决落地（后端契约）③ 前端入口与依赖升级
④ 载荷债 + 数据展开 + 图形层（契约最后动 ⇒ 基线只滚最后一轮）。

**Tech Stack:** FastAPI · SQLAlchemy async · Alembic · PG18 · Vite/React/antd · vitest+MSW.

**Spec:** 裁决记录 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`
· 请求单 = `docs/ce-decisions/2026-12-17-open-item-rulings-request.md`
· 台账 = `TODOS.md` · 归档 = `docs/archives/TODOS-closed.md`

## Global Constraints

- **不改 `spec/` 原件** ⇒ SPEC 修订一律出 `docs/PCS-NOTE-SPEC-*.md`。
- **ADR-0002** ⇒ 只追加「修订记录」，不重写 ADR 正文。
- **契约真变** ⇒ G-08 闸 exit 1 ⇒ 滚 `pcs-backend/docs/openapi-baseline.json`
  ⇒ ⇒ ⇒ **连带重生成** `pcs-frontend/openapi.snapshot.json` 与 `src/types/api.d.ts`
  ⇒ ⇒ ⇒ **前端三闸必须重跑**。
- **迁移改了 schema 而 ORM 未跟** ⇒ 单测照绿、真库会炸 ⇒ 改 `alembic/versions/*` **必须**手动核对 ORM 列同步。
- **两库各跑一次 `alembic check`**（`pcs` / `pcs_test`）⇒ **独立进程** ⇒ 直查 `alembic_version`。
- **新增/改模块 ⇒ 重生成** `docs/architecture/module-dependencies.md`
  （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）。
- **改 ORM 列 ⇒ 重生成** `docs/schema_compact_orm.md`。
- **口令只走 `DATABASE_URL` 环境变量**；**绝不** `Config.set_main_option('sqlalchemy.url', …)`。
- **PG 车道与 E2E 车道绝不并发**（同一 `pcs_pgtest` ⇒ DDL 等锁）。
- **每批末闸门**：五条车道**逐条列名 + 跑没跑 + 多少 passed + skip 数**（skip 只许减不许涨）
  ⇒ 16 条仓内闸门**逐条退出码** ⇒ 两库 `alembic check` ⇒ 前端三闸 ⇒ 浏览器回归。
- **不 push**；**不用** `git checkout <commit> --detach`。
- **不要**把 `.gstack/` 报告当分发物 ⇒ 关键结论同步进 `TODOS.md`。

## Review Focus

每批实施时最容易咬人的五类输入（逐条钉到拥有它的那个批次）：

1. **存量数据不符合新口径**（矩阵旧词表 / 存量设备非 CHECKED / 存量矩阵无绑定）⇒ 批 2
   ⇒ 期望：先跑比对把「会被拦的」列出来给人核，**不偷偷放宽闸**。
2. **迁移跑在**「不是当前连的那个库」⇒ 批 1 / 批 2 ⇒ 期望：迁移前直查 `alembic_version`，两库各一进程。
3. **前端新页面**（发布向导 / 登录通道切换）⇒ 批 3 ⇒ 期望：无权角色看到 403 文案、**且不发请求**（请求数 = 0）。
4. **破坏性依赖升级**（react-router v7 / reactflow / postgres 换带 vector 的镜像）⇒ 批 3 / 批 4
   ⇒ 期望：登录后跳转与 404 路由仍正常。
5. **生成物过期**（依赖图 / schema 文档 / openapi baseline / api.d.ts）⇒ 批 1 / 批 4
   ⇒ 期望：改完源码立刻重生成，闸门 exit 0。

---

## 批次总览（30 条 → **4 批** + 1 交人清单）

| 批 | 名 | 条目（12 / 7 / 3 / 4） | 需迁移 | 动契约 | 前置 |
|---|---|---|---|---|---|
| **1** | 基础设施 + 技术债 + 文档口径 | `TODO-307`（**仅 I6**）`TODO-300` `TODO-318` `TODO-313` `TODO-286` `TODO-293` `TODO-287` `TODO-292` `TODO-147` `TODO-288` `TODO-283` `TODO-304` | ✅（1 条 · vector 列）| ✅（通用 `ErrorResponse`）| 无 |
| **2** | A 组裁决落地（后端 + 契约）| `TODO-311` `TODO-309` `TODO-308` `TODO-299` `TODO-301` `TODO-306` `TODO-150` `TODO-307`（**仅 M8**）| ✅（词表归一）| ✅（409 / 403 / 联动端点）| 批 1（`TODO-313` 同一片代码）· **人核 P3 映射** |
| **3** | 前端入口 + 依赖升级 | `TODO-312` `TODO-290` `TODO-220` | ❌ | ✅（前端 API 层）| 批 2 的契约 |
| **4** | 载荷债 + 数据展开 + 图形层 | `TODO-039` `TODO-289` `TODO-026` `TODO-040` | ✅（`data_sheet_json`）| ✅（载荷类型化 · 裸字段 0）| 批 2 / 批 3（基线已滚）|
| **交人** | B 组 | `TODO-224` `TODO-225` `TODO-226` `TODO-148` | ❌ | ❌ | 人给内容（**不阻塞任何批**）|

**顺序**：1 → 2 → 3 → 4（串行）。⚠️ 契约在 1 / 2 / 3 / 4 各动一次 ⇒ **基线滚 4 轮**（每轮前端三闸重跑）。
⚠️ 批 1 同时换**应用基础镜像**（trixie）与**DB 镜像**（带 vector）⇒ **一次重建、一次重解 digest**（不并发）。

---

## 批 1 · 基础设施 + 技术债 + 文档口径（**下一批** · 无产品裁决）

**条目**：`TODO-307`（**仅 I6** · M8 移批 2 ⇒ 理由见下）· `TODO-300`（#7 通用 `ErrorResponse` + 404 体形状）
· `TODO-318`（L1 `actor` 类型 + L2 注解风格）· `TODO-313`（发布闸判据下推 SQL 聚合）
· `TODO-286`（RBAC 审计/限流下沉 `services`）· `TODO-293`（镜像 `pip` 自身 6 条 CVE）
· `TODO-287`（系统层残余 + 定期重建节奏）· `TODO-292`（vendored Rust GUI 的 `Cargo.lock` 9 条）
· `TODO-147`（pgvector 机制 · 维度后定）· `TODO-288`（`source_type` 值域 · A4 以代码为准）
· `TODO-283`①（`record_approval_config` → `record_approval` 文档改名）· `TODO-304`（VESSEL TypeCode 固定 `V`）。

**Interfaces**
- `TODO-318` L1 依赖 `TODO-286`：`_Actor` 从 `app/api/v1/config.py` 下沉到 `app/services/actors.py`
  ⇒ `ProjectTemplateGovernance.transition(actor: Actor)`。
- `TODO-300` #7 ⇒ 在 `app/schemas/` 出通用 `ErrorResponse`（`{code,message,detail,trace_id}`）
  ⇒ 替掉 `stream_batch.py` / `equip_list.py` 的 404 `oneOf` 体 ⇒ **契约变更**。
- `TODO-313` ⇒ `app/services/equip_list/publish.py::_locked_equipment_stmt` 改 **SQL 聚合**
  （`count` + 样本 `LIMIT SAMPLE_LIMIT=20`）⇒ ⚠️ **不许用 `LIMIT` 截断**（漏判 = 假绿）。
- `TODO-147` ⇒ `document_chunks.embedding_vector`（`app/models/system.py:225`）由 **JSONB ⇒ `vector`**
  ⇒ ⚠️ **不锁维度**（不加 typmod）⇒ 权威源 `app/services/revision_sequence.py` 不涉及。
- `TODO-292` ⇒ 真实路径 **`pcs-backend/vendor/CoolProp/wrappers/GUI/src-tauri/Cargo.lock`**
  （⚠️ 台账正文写的 `app/vendor/…` **不存在** ⇒ 以真实路径为准）。

**Steps**（每步 = 一个可验收动作；顺序即依赖）
1. `TODO-286`：`_Actor` 下沉 `app/services/actors.py` ⇒ `api` 与 `services` 共用（`api → services` 合法）。
2. `TODO-318`：L1 换真类型 + L2 统一注解风格（依赖 1）。
3. `TODO-307` I6：cron `unique=False → True`（⚠️ 先查现有 cron 是否依赖重叠轮次）。
4. `TODO-313`：发布闸判据改聚合查询 ⇒ 守卫补「聚合与全量判定等价」一例（变异自证）。
5. `TODO-300` #7：通用 `ErrorResponse` schema ⇒ 改 `stream_batch` / `equip_list` 的 404 声明 ⇒ 滚 G-08 基线。
6. `TODO-288` / `TODO-283`① / `TODO-304`：三份 SPEC 修订走 `docs/PCS-NOTE-SPEC-*.md`（**不改 `spec/` 原件**）
   + 两份数据字典升版（`PCS-DICT-005` / `PCS-DICT-009`）⇒ **零行为变化**（代码 diff = 0）。
   - `TODO-304` = VESSEL TypeCode **固定 `V`**；`TODO-288` = 值域改成代码那 **13 值**（`StreamSourceType`）。
7. `TODO-147`：compose / CI 换**带 vector 的 postgres 镜像** + 迁移（列改 `vector` **不加 typmod**）
   ⇒ ⚠️ **迁移不建扩展**（`pcs` 非 superuser ⇒ 建不了）⇒ 扩展由 DBA 走 `docs/adr/signatures/` 装
   ⇒ 两库各跑 `alembic check`（**独立进程**）+ 直查列类型 = `vector`。
8. `TODO-293` + `TODO-292` + `TODO-287`：两个 Dockerfile `FROM` 换 **trixie 同 digest**
   + 构建层 `pip install -U pip` + 构建时**排除** `pcs-backend/vendor/CoolProp/wrappers/GUI/src-tauri/`
   ⇒ **一次重建** ⇒ 两镜像复扫。
9. 重生成生成物：`module-dependencies.md` · `docs/schema_compact_orm.md` · openapi 基线 + 前端 snapshot + `api.d.ts`。

> ⚠️ **`TODO-307` M8 移批 2 的理由**：`TODO-306`（哈希扫描扩到 8 模块）与 M8（`propagate_to_equipment`
> 放行非 `PipingResult`）**必须同批** ⇒ 否则出现**行为窗口**：8 个模块开始被标 STALE、而设备联动仍按
> 旧口径（来源 CHANGED ⇒ 设备 STALE）⇒ ⇒ ⇒ 批 1 **只闭 I6**，M8 在批 2 与 `TODO-301` 一道落地。

**判据**（批末）
- 五车道逐条列名 + skip 数（≤ 387）· 16 闸门逐条 exit 0 · 两库 `alembic check` 各 0（独立进程 + 直查库）。
- 前端三闸 clean（步骤 5 动了契约 ⇒ 三闸**必须**重跑）。
- 浏览器回归：登录 200 + 仪表盘渲染 + 各路由可达 + 控制台无 antd/React/TS error + 无 404/5xx。
- 镜像证据：`scan_image_vulns.py --image pcs-backend:local` 的 `python-pkg` **pip 自身 0 条** + Rust 9 条清零；
  `--image pcs-backend:worker --system-only` exit 0（⚠️ 只证明**扫过了**）；`check_base_image_pin.py` exit 0。
- 批 2 的前置：`TODO-313` 聚合已落地（批 2 改同一片代码 ⇒ 顺序不冲突）。

**风险**
- 步骤 3（`unique=True`）会让同一 cron 的重叠轮次变成「跳过」⇒ 需确认无业务依赖重叠。
- 步骤 5 是契约变更 ⇒ 裸字段计数会动 ⇒ `check_openapi_payload_coverage.py` 裸字段不得超基线 **71**。
- 步骤 7 换 DB 镜像 ⇒ **PG / E2E / pcs_test 三条车道复跑**（同一批内串行）。
- 步骤 8 换发行版 ⇒ **必跑**全量回归。

---

## 批 2 · A 组裁决落地（后端 + 契约 · **严闸**）

**裁决依据**：`…-open-item-rulings.md` A1（①~④）+ A2 + A3-① + A5 + 实施参数 **P1 / P3 / P4**。

**条目**：`TODO-311`（四边界硬阻断）· `TODO-309`（`/report/generate` 拦 `EQUIPMENT_LIST`）
· `TODO-308`（设备一览表走**交付物签署矩阵**发布）· `TODO-299`（矩阵版本目的统一 13 值 + 第二道比对）
· `TODO-301`（SPEC P7 §4.3 状态联动三处偏差）· `TODO-306`（哈希扫描只覆盖 `PipingResult`）
· `TODO-150`（AI 端点权限 = 项目角色）。

**口径（已裁，照做）**
- **① 边界（`TODO-311`）**：设备 `sign_status` 非 `CHECKED` ⇒ **硬阻断**；来源未知
  （`source_module` 空 / 不在 dispatcher 表）⇒ **硬阻断**；项目**零设备行** ⇒ **硬阻断**；
  窗口**实际年龄**超限 ⇒ **硬阻断**（不再只看「声明 ≤60 秒」）。
- **② 生成路径（`TODO-309`）**：`POST /report/generate` 遇 `report_type="EQUIPMENT_LIST"` ⇒ **拦**
  ⇒ ⇒ ⇒ 设备一览表**只有发布端点一条路**。
- **③ 签署（`TODO-308`）**：走交付物签署矩阵 ⇒ **P1**：`module=EQUIP` · `doc_type=EQUIP_LIST`
  · `version_purpose=ISSUED_FOR_USE`（正式段）· 两步签：`DESIGNER` 编制 → `APPROVER` 批准
  （`sign_role` = **全局**角色名）。
- **④ 词表（`TODO-299`）**：矩阵侧 `version_purpose` 改用**交付物那套 13 值**
  （权威源 `app/services/revision_sequence.py`）⇒ 加第二道比对
  `matrix.version_purpose == deliverable.version_purpose` ⇒ 不匹配 ⇒ **409**
  ⇒ ⚠️ **比对必须放在幂等探针与状态闸之后** ⇒ ⇒ ⇒ **契约零变化**。
- **⑤ 状态联动（`TODO-301` + `TODO-306`）**：来源 `STALE` / `CHANGE_PENDING` / `CHANGED` / 关闭
  ⇒ 设备进入**相同状态**（`CHANGED` ⇒ 设备置 `CHANGED`）；来源 `OBSOLETE` ⇒ 联动 + `EquipmentStatus=D`
  （⚠️ 终态不可逆 ⇒ **必须同时**补人工恢复路径）；来源 `STALE` 且**重算哈希不变** ⇒ 自动恢复 `CHECKED`。
- **⑥ AI 权限（`TODO-150`）**：**项目角色**（P4）⇒ 项目 6 角色里 **`DESIGNER` + `PROJECT_LEAD`** 可调
  ⇒ 其余 **403**（`ROLE_FORBIDDEN`）⇒ 契约**补 403 分支** + 角色集合**进 `/meta/error-codes`**。

**Interfaces**
- `app/services/deliverable/issue.py::_assert_matrix_scope` 加第二道比对（现有只比 `doc_type`）。
- `app/services/equip_list/publish.py::assert_publish_allowed` 加四类硬阻断（基线 = 批 1 的 `TODO-313` 聚合版）。
- `app/services/report/report_service.py::generate` 拒绝 `EQUIPMENT_LIST`。
- `app/services/cia_engine.py::_load_record` 的 dispatch 从只 `PipingResult` 扩到 **8 个来源模块**
  （真相源 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`）。
- `app/services/equip_list/linkage.py::sync_equipment_sources` 的状态映射按 ⑤ 改 + 新增人工恢复端点/服务函数。
- 签署矩阵绑定表 `project_signature_matrix_bindings`（`(project_id, module)` 唯一）
  ⇒ ⚠️ **无绑定 ⇒ 发布端点必须明确报错**（不静默放行）。

**Steps**
1. **存量比对（先做，不写码）**：跑存量矩阵 `version_purpose` × 存量设备 `sign_status`
   ⇒ 列出「会被拦的」清单 ⇒ **交人逐条核**（P3 映射：`DESIGN→ISSUED_FOR_DESIGN` ·
   `PUBLISHED→ISSUED_FOR_USE` · `DRAFT→INFORMATION_ONLY` · `ISSUED_FOR_CHANGE` 保持）。
2. 词表归一**迁移**（写清归一映射 + 幂等）⇒ 两库各跑 `alembic check` + 直查库。
3. `TODO-299` 第二道比对（放幂等探针与状态闸**之后**）⇒ 409 域码进 `/meta/error-codes` + 契约。
4. `TODO-311` 四类硬阻断 + 409 `detail` 快照（同步中台数 + 设备 id 样本）。
5. `TODO-309` 拦 `report/generate` 的 `EQUIPMENT_LIST`。
6. `TODO-308` 发布端点接签署矩阵（两步签）⇒ 无绑定 ⇒ 明确错误码。
7. `TODO-306`：CIA 引擎哈希扫描按 `SOURCE_MODULE_SPECS` 扩到 8 模块 ⇒ 守卫「每模块一例」。
8. `TODO-301` ①②：状态联动改口径（含 `OBSOLETE` ⇒ `EquipmentStatus=D`）⇒ **人工恢复路径**（独立端点 + 审计行）。
9. `TODO-301` ③：`STALE` + 哈希不变 ⇒ 自动恢复 `CHECKED`（依赖步骤 7）。
10. `TODO-150`：AI 端点加项目角色闸 + 契约 403 分支 + `/meta/error-codes` 角色集合。

**判据**
- 存量比对清单**落在仓内**（不是只落 gitignore 报告）⇒ **逐条有人的核字**。
- 迁移后两库 `alembic check` 各 0 + 直查 `alembic_version` = head。
- 四类边界各一条守卫（STALE / 来源未知 / 零设备 / 窗口超龄）⇒ **变异自证**（去掉任一阻断 ⇒ 对应例红）。
- 第二道比对：版本目的不符 ⇒ 409；**幂等探针与状态闸的旧行为逐字未变**（重复请求仍 `DELIVERABLE_ALREADY_ISSUED`）。
- 8 个来源模块**各一例**哈希扫描守卫 ⇒ 变异自证（退回只扫 `PipingResult` ⇒ 7 例红）。
- 状态联动三种各一例 + `OBSOLETE` 撤销一例（回滚到可编辑态，审计链完整）。
- 五个 AI 端点各一例（`DESIGNER`/`PROJECT_LEAD` 通过 · 其余 403）⇒ 403 分支在契约里可查。
- G-08 闸 exit 0（动了契约 ⇒ 滚基线 ⇒ 前端三闸重跑）。

**风险**
- ⚠️ **存量矩阵会被全部拦死** ⇒ 步骤 1 不是形式（**这是本批唯一的硬阻塞**）。
- ⚠️ 「无矩阵绑定」的项目 ⇒ 发布端点对所有项目失败 ⇒ 必须给明确报错。
- ⚠️ `OBSOLETE` 自动置位**不可逆** ⇒ 步骤 8 不做 ⇒ 本批**不能收口**。
- ⚠️ `EquipmentStatus=D` 联动可能与「已作废设备不可再编辑」的既有约束打架 ⇒ 先查 FSM。
- ⚠️ 全局角色表（7 值）/ 项目角色表（6 值）/ ADR-0050 `can_sign()` **三者未收敛** ⇒ 按 P4 落地，**不碰** ADR-0050。

---

## 批 3 · 前端入口 + 依赖升级

**条目**：`TODO-312`（发布动作前端无入口）· `TODO-290`（LDAP 前端入口 · A6 只加通道开关）
· `TODO-220`（react-router v6 → v7 · A7 排期做）。

**口径（已裁 + P2）**
- `TODO-312`：**单独一页**做发布向导（选窗口秒数 / 理由 / 预览）·
  可见角色：项目内 `PROJECT_LEAD` / `DESIGNER` · 窗口声明**留痕**（审计行 / 备注列）·
  409 `detail` 渲染「哪几台在窗口里」⇒ **进** `src/api/equipList.ts`（当前**只有** `src/types/api.d.ts` 有契约类型
  ⇒ 端点只能手工 curl 用）。
- `TODO-290`：**只加通道开关**（`pcs-backend/scripts/serve_e2e_backend.sh` 硬编码
  `PCS_ENABLE_MOCK_LOGIN=true` ⇒ 改**按环境可配**）⇒ ⚠️ **用户名/口令表单另议**（**已知缺口**，本批不补）。
- `TODO-220`：`react-router-dom ≥ 7.18.3`（4 条 advisory，含 **high** ReDoS `matchPath`/`matchRoutes`
  尾斜杠多项式时间）⇒ **破坏性升级** ⇒ 必须连带浏览器回归。

**Steps**
1. `TODO-290`：mock 登录开关改**环境变量驱动**（脚本默认值 + 环境可覆盖）⇒ 守卫「开关关 ⇒ mock 端点 404」。
2. `TODO-220`：升 `react-router-dom` ⇒ 修 v7 破坏点 ⇒ 依赖树 advisory 归零（`npm audit`）。
3. `TODO-312`：`src/api/equipList.ts` 补发布端点（沿用 `src/types/api.d.ts` 现有契约类型）。
4. `TODO-312`：新建发布向导页（窗口秒数 / 理由 / 预览）⇒ 窗口声明留痕 ⇒ 409 `detail` 渲染。
5. 重生成 openapi snapshot + `api.d.ts`（若契约在本批有变）⇒ 前端三闸。

**判据**
- 发布向导页：可进 / 可提交 / 409 的 `detail` 渲染出来 / 无权角色**看不到入口且请求数 = 0**。
- 通道开关：mock 关 ⇒ 真后端通道可达（**表单另议 ⇒ 只验开关生效**）。
- `npm run typecheck` clean · `npm run lint` clean · `npm run test` ≥ 上批 baseline。
- **浏览器回归必测五处**：`RequireAuth` 守卫 · 路由守卫 · 断线兜底 · 404 路由 · 登录后跳转
  （v7 的 `redirect()` / 错误反序列化语义变了）⇒ 控制台无 error ⇒ 无 404/5xx。

**风险**
- ⚠️ `TODO-290` 通道切换**切不干净** ⇒ 有人拿 mock token 绕过 LDAP ⇒ 等于没做 ⇒
  ⇒ 开关必须是**环境变量**（不是前端硬编码）。
- ⚠️ router v7 破坏性升级 ⇒ 只做「升级依赖」不做回归 ⇒ 会在**登录后跳转**与 **404** 两处留隐性破损。

---

## 批 4 · 载荷债 + 数据展开 + 图形层（**最后一批** · 契约基线末轮 · ✅ 2026-12-19 收口）

> **收口状态**（2026-12-19 · 四子批 + 残余清理）：
> - `TODO-289` ✅ 闭（4c：85 个同名类型全契约派生 · MANUAL 0）· `TODO-040` ✅ 闭（4d：PIPE_NET 完整版）
> - `TODO-026` ✅ 闭（4b 7 个落地 + 8 个裁决不做；残余清理订正 HEAT 口径）
> - `TODO-039` ✅ 闭：后端载荷 71 → **0** 裸字段（4a 六簇 + 残余 A6 簇 `TODO-355` + 口径 `TODO-356` + 残余 32 → 0）⇒ 基线 `BASELINE_BARE_FIELDS = 0` ⇒ 实测 178/178（100.0%）· 491 schemas
> - 残余清理另闭：`TODO-347`（RF-6 flake）· `TODO-355`（A6 簇）· `TODO-356`（类型化 map 口径）· `TODO-357`（`sch_series_json` ORM 注解）
> - 订正：`TODO-355` 的 PIPE 路径 = `POST /pipe/calc-chain` 的 `result`（非 `/pipe-net/solve` `edge_flows`，后者早已类型化）
> - 实施细节：`docs/superpowers/plans/2026-12-19-cleanup-batch4-implementation.md`（含 Task 6 残余清理结论）

**条目**：`TODO-039`（+`TODO-041` 已闭 · 前端类型来源唯一性 + MSW 契约冻结）
· `TODO-289`（**85 个**同名类型：② 23 个可机械改 · ②b 17 个已 CONTRACT · ③ 45 个需人工核 ⇒ 原写 68 已订正）
· `TODO-026`（**12 个**结果类 `data_sheet_json` 展开）· `TODO-040`（PIPE_NET 完整版）。

**口径**
- ⚠️ `TODO-039` **不是前端任务** ⇒ 是**后端载荷债的下游**（**实测 52 个端点**载荷是裸类型 ⇒ 原写 8 个已订正 ⇒
  换 import 会全线崩且**单位错 TS 照样绿**）⇒ ⇒ ⇒ 实施重点在**后端补载荷** ⇒ **必须先于** `TODO-289`。
- `TODO-289` 三档：① `DEAD` 0 个 · ② `REEXPORT` 23 个（机械改成 `export type X = components['schemas']['X']`）
  · ②b `CONTRACT` 17 个（不动）· ③ `MANUAL` 45 个（**人工核清单**）。
  工具：`pcs-frontend/scripts/handwritten-types-inventory.mjs` + 基线 `handwritten-types-baseline.json`。
- `TODO-026`：照 `CoolingTowerResult` 的 14 子结构铺开 ⇒ ≈ **100+ 个子结构** + 迁移 + 契约 + 测试
  ⇒ **需登记 SPEC 修订**（`docs/PCS-NOTE-SPEC-*.md`）。
- `TODO-040`：引入 `reactflow` + `dagre`（布局）⇒ 环路检测 + 序列化 ⇒ ⚠️ **视觉大改** ⇒ 连带浏览器回归。

**Steps**
1. `TODO-039`：52 个裸类型端点补载荷 schema ⇒ 契约新增类型 ⇒ 滚基线。
2. `TODO-026`：12 个结果类加 `data_sheet_json` 列 + 迁移（幂等）+ 子结构断言 ⇒ 两库 `alembic check`。
3. `TODO-289` ②：23 个改 `REEXPORT` ⇒ 库存脚本 `REEXPORT` 数归 0。
4. `TODO-289` ③：45 个**逐条**有结论（改契约派生 / 确认不可改并登记理由）⇒ 清单落仓内。
5. `TODO-040`：reactflow + dagre 拓扑图 + 环路检测 + 序列化 ⇒ 浏览器回归（`/pipe-net` 截图对比；原写 `/pipe-line` 已订正）。
6. 收口：滚 openapi 基线 + 重生成前端 snapshot + `api.d.ts` + 前端三闸。

**判据**
- 8 个端点载荷不再是裸类型 ⇒ `check_openapi_payload_coverage.py` 裸字段 **≤ 71**（不得超基线）⇒ 超了按既有豁免机制登记。
- 12 个类各有 `data_sheet_json` 列 + 子结构断言 + 迁移幂等 + 两库 `alembic check` 各 0。
- 库存基线**棘轮只许降不许涨**（新增手写类型 ⇒ 闸红）。
- 拓扑图渲染 + 环路检测（成环 / 不成环各一例）+ 序列化往返 + 浏览器回归。

**风险**
- ⚠️ `TODO-289` ③ 45 个要人工核 ⇒ **工作量未估**（可能单批装不下 ⇒ 见「尚未解决的问题」第 2 条）。
- ⚠️ `TODO-026` 契约新增字段 ⇒ 裸字段计数会涨 ⇒ 必须逐条登记豁免。

---

## 交人清单 · B 组 4 条（**不代填**）

| # | 条目 | 需要什么 | 现状 |
|---|---|---|---|
| B1 | `TODO-224` 🔴 | **周期性备份**：频率 / 保留期 / 存放位置 / **RPO 目标** | 只有手动一条命令（`pcs-backend/scripts/backup_restore_drill.py`）⇒ RPO 无界；⚠️ **worker 镜像无 `pg_dump`** ⇒ 备份得在宿主机或专用容器跑 |
| B2 | `TODO-225` 🟠 | 告警**静默**（谁/什么时段）与**升级**（条件 → 升到谁）**要不要** | 两条路径**不存在**（`web.enable-admin-api=false` ⇒ 静默 404；**无 Alertmanager** ⇒ 无人被通知）⇒ 选项 A（装 Alertmanager）/ B（开 admin API）/ C（维持） |
| B3 | `TODO-226` 🟠 | **应急联系人**：姓名 / 角色 / 联系方式 | 模板已就位（`docs/release-checklist.md`「应急联系人」段）⇒ **只等真实人员** |
| B4 | `TODO-148` 🟢 | **内网 CIDR 清单**（AI 出口白名单） | 机制已 100% 落地（启动校验 + 每请求出口守卫）⇒ **只等网段** |

⇒ ⇒ ⇒ B 组**不阻塞**任何实施批（**都不动代码**）⇒ ⇒ ⇒ 可**随时补** ⇒ 补齐即关。

---

## 尚未解决的问题

1. **批 2 的存量矩阵归一映射需人核**（P3 已给语义映射，但**存量矩阵逐条**要人核）
   ⇒ 未核完不能上迁移 ⇒ **阻塞批 2**（不阻塞其它批）⇒ **唯一硬阻塞**。
2. ~~**批 4 的 ③ 45 个手写类型「人工核」工作量未估**~~ ⇒ ✅ **已解决**（2026-12-19 · 4c：MIG 44 / FIX 1 / KEEP 0 · 清单落 `pcs-frontend/docs/handwritten-types-verdicts.md`）。
3. ~~**批 1 的「定期重建基础镜像」节奏未定**~~ ⇒ ✅ **已定**（2026-12-17）：「**需要生产定，开发阶段不需要指定**」
   ⇒ ⇒ ⇒ `TODO-287` 本批**全闭**。
4. ~~**批 4 的 `TODO-026` SPEC 修订登记**~~ ⇒ ✅ **已落** `docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md`（7 落地 + 8 裁决不做；下一候选 PSV）。
5. ~~**批 4 的 `TODO-040` 视觉大改排期窗口未定**~~ ⇒ ✅ **已解决**（2026-12-19 · 4d 落地）。
5b. ~~**`TODO-039` 仍开**~~ ⇒ ✅ **已闭**（2026-12-19 · 残余 32 → 0 · 基线 0）；**批 4 全部条目闭合**。
5c. **批 2/3 遗留**（`TODO-350`~`354` · `TODO-306` / `301`③ / `341` / `338` / `346` / `348` 等）仍开。
6. **`TODO-002`（`token_version`）随 P9-ADM-001 交付** ⇒ 本计划**不含**它（不在还开着的 30 条内）。
7. **批 1 步骤 3（cron `unique=True`）影响面未核** ⇒ 需先查现有 cron 是否依赖重叠轮次。
8. **批 1 同时换应用基础镜像与 DB 镜像** ⇒ 一次重建一次重解 digest（**不并发**，见步骤 8）。
9. **契约基线要滚 4 轮**（批 1 / 2 / 3 / 4 各一次）⇒ 每轮前端三闸重跑 ⇒ 4 批总耗时高于少批的直觉成本，**已知并接受**。
10. **`.gstack/` 报告不入库** ⇒ 本总计划里的判据是**唯一可分发**的验收依据 ⇒ 各批关键结论必须同步进 `TODOS.md`。
11. **批 1 的 pgvector 扩展需 sudo + DBA 建扩展**（`pcs` **非 superuser** ⇒ 建不了）⇒
    ⇒ 走 `docs/adr/signatures/dba-pgvector-install-request.md`（照 `dba-btree-gist-install-request.md` 先例）
    ⇒ **扩展没装 ⇒ 批 1 步骤 7 的 `alembic check` 必然红**（这是期望的失败，不是缺陷）。
12. ~~**批 1 的 trixie 基础镜像 digest 未解析**~~ ⇒ ✅ **已解析**（2026-12-17）：
    `ghcr.io/astral-sh/uv:python3.12-trixie-slim@sha256:aaa014c13a1440b307ca45e18a8e70258f3045b48ca5f54ad29b90bd83446eb2`
    ⇒ 经 `docker.m.daocloud.io/astral/uv` 拿到 ⇒ **对 ghcr 同样有效**（Docker Hub 的 bookworm digest 与现钉 ghcr digest 逐字相同）。
