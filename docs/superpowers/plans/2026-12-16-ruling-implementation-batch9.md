# 裁决实施批 I · 计划（2026-12-16）

**Goal**：收口 2 条半闭 TODO · 补齐前端 admin 面（mock ACL + 路由守卫）· 落地 3 组评审残留 / 存量清理 / 机制项。

**范围**（人裁 2026-12-16）：`TODO-283①` · `TODO-284②` · 前端 admin 面 · `TODO-307` · `TODO-318` · `TODO-300` · `TODO-291` · `TODO-316` · `TODO-297` · `TODO-286` · `TODO-305` · `TODO-312`

**前批**：批 H 已落地并过闸门（默认车道 **7837 passed / 386 skipped / EXIT=0**，已在提交树复跑确认）。

## 裁决（2026-12-16 · 人授权由实现代裁 · 可推翻）

| # | 裁决 | 依据 / 代价 |
|---|---|---|
| R1 | `data_lineage.source` 的 CHECK = **严词表 `CALC/CIA/USER/AI`** | 排除零写入的 `UPLINK/IMPORT/REPLAY`。加约束的价值就在**挡错** ⇒ 宽松 CHECK 只解决一半。扩展成本写进迁移 docstring（改约束 = DDL + 两库 `alembic check`） |
| R2 | `TODO-283①` = **开一次正式 SPEC 修订**（改 `spec/` 原件 + 逐文件版本 bump + 版本历史行）+ 留一份 NOTE 索引 | 旧名散在 **10 个 spec 文件 / 17 处**；只出 NOTE ⇒ 旧名继续误导后来人。改名范围 = `record_approval_config` → `record_approval`；**同句兄弟旧名一并对齐真实 7 键**（`stream_approval_config`→`stream_approval` · `numbering_template`/`numbering_config`→`numbering` · `customer_approval_config`→`customer_approval` · `signature_matrices`→`signature_matrix`）；**无真实对应的 `doc_no_config` / `equipment_type_codes_config` 从清单里去掉**（依据 = `app/schemas/project_template.py::ProjectTemplateConfig` 的真键 7 个） |
| R3 | `_auto_sync_enabled` 的「显式 null」= **关闭** | 管理员的显式动作优先于默认值 ⇒ 保守（不会在管理员想停时继续动数据） |
| R4 | 批 I **一批做完**（不拆后端/前端两批） | 前端部分（mock ACL + 守卫 + 导入页）风险低且与后端**零契约耦合** ⇒ 单独开批的收益 < 多跑一轮 5 车道的成本；若后端翻红，前端可拆成补批 |
| R5 | `TODO-305` 通知通道 = 本批**只出候选 ADR**（状态「候选 · 待裁」） | 通道选型 + 收件人定义都是**产品裁决** ⇒ 不代裁 |
| R6 | `TODO-316` = 本批**只出判定报告，不删** | 删业务数据须人裁 ⇒ 判定报告（含 8 张子表引用计数）先把「哪些能删」变成可核对的事实 |
| R7 | **不加** `PROCESS_CONTROLLER` mock 身份 | 加它要同时改前后端 `MOCK_USERS` ⇒ 动 dev 登录页的身份表 ⇒ 收益只是多测一档 ⇒ 不值；只测两端（alice 403 / dan 200） |
| R8 | `TODO-291` #11b 去掉 `lower()` | 交付物相关写入方**恰 3 处** · 值逐字全小写 ⇒ 不丢行（§0） |
| R9 | `data_lineage.source` 的词表**仍不收** `TEST` / `IMPORT` ⇒ ⇒ ⇒ **改测试 fixture**（4 处改用词表内的 `CALC`） | PG 车道实测踩到：fixture 造数写 `source="TEST"`（3 处）/ `"IMPORT"`（1 处）⇒ ⇒ ⇒ `CheckViolation` ⇒ ⇒ ⇒ 加约束会**炸掉引擎级车道**。R1 的价值在**挡错** ⇒ ⇒ ⇒ 词表不因 fixture 而放宽；改 fixture ⇒ ⇒ ⇒ **列注释不用改**（`CALC` 本就是真写入值） |


---

## 0. 前置实测事实（本计划的事实基线 · 已取证）

| 事实 | 值 |
|---|---|
| `data_lineage.source` 现存取值 | `pcs` **0 行**；`pcs_test` **107 行全 `CALC`** ⇒ 加 CHECK 不会失败 |
| `data_lineage.source` 的**测试造数**取值 | `test_cia_propagation_pg.py` 写 `TEST`（3 处）· `test_data_lineage_reverse_query.py` 写 `IMPORT`（1 处）⇒ ⇒ ⇒ **PG 车道实测炸**（`CheckViolation`）⇒ ⇒ ⇒ 4 处改 `CALC`（裁决 R9） |
| `audit_logs` 索引 | 只有 `pk` / `action` / `occurred_at` / `detail_json` gin ⇒ **无** `(resource_type, resource_id)` |
| `audit_logs.resource_type` 的交付物相关写入方 | **恰 3 处**：`issue.py:265` / `sign.py:291` / `proxy.py:171` ⇒ 值逐字是 `deliverable` / `deliverable_version`（**全小写**）⇒ ⇒ ⇒ 去掉 `lower()` **不丢行**。dev 库现存取值 = `AUTHZ` / `report_style` / `report_definition`（无交付物行） |
| `deliverables` | 两库 **0 行**；`deliverable_type` 列是 **varchar**（非 PG enum）⇒ 词表只有一个真相源 `app/core/enums.py::DeliverableType` |
| `report_files` | 两库 **0 行** ⇒ 回填脚本本批在开发库**无行可补** |
| `config_assets` | `pcs` **1278 行** = **1276** 行 `name like 'asset-%'`（CATEGORY_1 / DRAFT / `created_by` NULL）+ 2 真实行；`pcs_test` 34 行 |
| 引用 `config_assets` 的子表 | **8 张**：coefficient_tables · config_versions · formula_definitions · pipe_classes · pipe_code_templates · project_templates · stream_symbols · template_files |
| 后端配置资产角色分档 | 读 / 建 / 版本 / fork / 提交 / 报表 = `DESIGNER,PROCESS_CONTROLLER,SYSTEM_ADMIN`；**审批 / 发布 / 下架 = `PROCESS_CONTROLLER,SYSTEM_ADMIN`**（`app/api/v1/config.py`） |
| antd v5 Tag 预设色 | **13 个，无 `grey`**（`node_modules/antd/es/theme/interface/presetColors.js`）⇒ 「灰色」只能用**无色默认** |
| mock 用户 | alice=DESIGNER · bob=CHECKER · carol=APPROVER · dan=SYSTEM_ADMIN · erin=DESIGNER ⇒ **无 PROCESS_CONTROLLER** |
| alembic 1.19 | comments 插件被摘；**check-constraint 插件仍在** ⇒ CHECK 约束**会被** `alembic check` 按**名字**比对 ⇒ ORM 约束名必须与 DB 同名 |

---

## 1. 全局约束（逐条照抄）

- 口令只走 `DATABASE_URL` 环境变量，**绝不上命令行**；**绝不** `Config.set_main_option('sqlalchemy.url', …)`
- alembic **一库一进程**（`settings` 是 pydantic 缓存 ⇒ 同进程换库**不生效** ⇒ 两遍输出一样 ⇒ 假绿）；`alembic check` 退出码 **255**（不是 1）
- `alembic check` **不比列注释** ⇒ 列注释只能**直查库**验（`col_description`）
- **不改 `spec/` 原件** ⇒ SPEC 修订走 `docs/PCS-NOTE-SPEC-*.md`
- ADR 只**追加**「修订记录」段（ADR-0002 口径），不改正文
- **PG 车道与 E2E 车道不并发**；跑车道期间**不改源码**（证据作废）；不并发跑重 CPU 任务
- 不用 `git checkout <commit> --detach`；**不 push**
- 前端路由守卫 = **UX**，安全边界在后端（守卫 + 后端 403 = 双保险）
- 计划/台账口径：**极简**；本计划末尾必须留「尚未解决的问题」

---

## 2. 任务

### T1 · `TODO-284②` · `data_lineage.source` 加 CHECK 约束

**文件**
- 改 `pcs-backend/app/models/system.py`（`DataLineage` 加 `__table_args__`）
- 新增 `pcs-backend/alembic/versions/p10_026_data_lineage_source_check.py`
- 新增 `pcs-backend/tests/alembic/test_p10_026_data_lineage_source_check.py`

**做法**
- 词表 = **`CALC` / `CIA` / `USER` / `AI`**（前两个是真写入方；后两个是装饰器路径默认值 · 当前不可达 ⇒ 留着不焊死）。
  **排除** `UPLINK` / `IMPORT` / `REPLAY`（全仓零写入方）。
- ORM：`CheckConstraint("source IN ('CALC','CIA','USER','AI')", name="data_lineage_source_chk")`
- 迁移：`ALTER TABLE data_lineage DROP CONSTRAINT IF EXISTS data_lineage_source_chk;` + `ADD CONSTRAINT data_lineage_source_chk CHECK (...)`（dollar-quoted · 幂等）
- ⚠️ 约束**名字必须与 ORM 同名** ⇒ `alembic check` 才认（插件按名字比对）
- 扩展路径（写进迁移 docstring）：将来要加值 ⇒ 先 `DROP CONSTRAINT` 再 `ADD` ⇒ 两库各跑一次

**验收**
- `bash scripts/pytest_default.sh` 绿
- **两库各一独立进程** `alembic current` = `p10_026 (head)` 且 `alembic check` **exit 0**
- **直查库**：`select conname, pg_get_constraintdef(oid) from pg_constraint where conname='data_lineage_source_chk'` ⇒ 两库都在
- `python3 scripts/check_migration_idempotency.py` exit 0（**路径带 `pcs-backend/` 前缀**）

---

### T2 · `TODO-283①` · `record_approval_config` → `record_approval` 纯文档改名

**文件**
- 新增 `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md`
- 改 `docs/adr/0012-configurable-record-approval-depth.md`（**只追加**「修订记录」段）

**做法**
- NOTE 内容：旧名 → 新名**映射表** + 受影响文件与行号清单（spec P1/P2/P4/P5/P9 · 两层签署与变更管理增补 · 校审层级可配置化增补 · PCS-DICT-005 · 合并数据字典 · ADR-0012）+ 生效口径「代码键 `record_approval` 为准（`app/schemas/project_template.py::ProjectTemplateConfig` · 真实消费方 `project_template_service.py`）」
- ⚠️ **不动 `spec/` 原件** ⇒ `TODO-283①` **部分闭**（NOTE + ADR 修订记录 ✅ / spec 原件改动留待 SPEC 修订流程）

**验收**：`bash scripts/check_docs_complete.sh` exit 0

---

### T3 · 前端 admin 面（1/2）· mock 补多角色 ACL

**文件**
- 改 `pcs-frontend/src/mocks/configAssets.ts`
- 改 `pcs-frontend/src/mocks/domains/config.ts`
- 改 `pcs-frontend/src/mocks/systemSettings.ts`
- 改 `pcs-frontend/src/mocks/signFlow.ts`（`POST /projects`）
- 新增 `pcs-frontend/tests/mocks/adminAcl.test.ts`

**做法**（一律用 `src/mocks/auth.ts::requireMockRole` ⇒ 401 `MISSING_BEARER` / 403 `ROLE_FORBIDDEN` + 四件套信封）

| 端点 | 允许角色（**照抄后端**） |
|---|---|
| `GET /config/assets` | DESIGNER · PROCESS_CONTROLLER · SYSTEM_ADMIN |
| `POST /config/assets/{id}/submit` | 同上 |
| `POST /config/assets/{id}/approve|publish|obsolete` | **PROCESS_CONTROLLER · SYSTEM_ADMIN** |
| `GET/PUT /system-settings` | SYSTEM_ADMIN |
| `POST /projects` | SYSTEM_ADMIN |

- `configAssets.ts` 里那份**本地重复** `errorEnvelope` ⇒ 删掉，改为 import `src/mocks/auth.ts` 的那份
- `systemSettings.ts` / `signFlow.ts` 里自带的 `isAuthed` ⇒ 换成 `requireMockRole`（角色不够 ⇒ 403 而不是 200）

**验收**
- 新测试：alice(DESIGNER) `submit` **200** / `approve` **403**（`code=ROLE_FORBIDDEN`）/ dan `approve` **200** / 无 Bearer **401** / `GET /system-settings` alice **403** / `POST /projects` alice **403**
- `npm run typecheck` · `npm run lint` · `npm run test` 绿

---

### T4 · 前端 admin 面（2/2）· admin 路由守卫

**文件**
- 新增 `pcs-frontend/src/components/RequireRole.tsx`
- 改 `pcs-frontend/src/App.tsx`（4 条路由包守卫）
- 新增 `pcs-frontend/tests/components/RequireRole.test.tsx`

**做法**
- `RequireRole({ roles, children })`：读 `useAuth(s => s.role)`；命中 ⇒ 渲染 children；未命中 ⇒ antd `Result status="403"` + 文案**逐字照后端**「需要角色 SYSTEM_ADMIN（当前 DESIGNER）」（与 mock/后端 403 message 同形 ⇒ 前端三处一致）
- 覆盖路由：`/config/project-templates`（治理页 · 后端 `project_templates` 全端点 SYSTEM_ADMIN）· `/admin/users` · `/admin/projects` · `/admin/system-settings`
- ⚠️ 菜单**已**按角色隐藏 ⇒ 本守卫只挡「直接敲 URL」；**不删**菜单逻辑
- ⚠️ 角色取自登录时 `/auth/me` ⇒ mock 通道由 `ROLE_BY_USER` 决定

**验收**
- 组件测试：role=DESIGNER ⇒ 出 403 文案且 children 不渲染；role=SYSTEM_ADMIN ⇒ children 渲染
- 路由测试：alice 访问 `/admin/users` ⇒ 出 403 文案且**不发** `/api/v1/admin/users` 请求

---

### T5 · `TODO-291` 六条（契约 / 角色 / 迁移 / 冗余）

**文件**：`app/api/v1/record_edits.py` · `app/api/v1/deliverables.py` · `app/services/deliverable/query.py` · `app/models/system.py`（audit_logs 索引）· `alembic/versions/p10_027_audit_logs_resource_index.py` · `tests/api/v1/test_record_edits_responses.py` · `tests/services/test_audit_resource_index.py`

| # | 做法 |
|---|---|
| #6 | `record_edits` 端点加 `responses=WORKFLOW_ERRORS`（`app/api/v1/_errors.py`）⇒ 契约里补 401/403/404 |
| #7 | `list_deliverables` 的 `deliverable_type: str \| None` ⇒ `DeliverableType \| None`（枚举）⇒ 非法值 **422**。⚠️ 词表 = `app/core/enums.py::DeliverableType`（12 值）⇒ **必须**含现存行的全部取值（两库现无行 ⇒ 零风险） |
| #11a | 迁移 `p10_027` 加 `ix_audit_logs_resource_type_resource_id ON audit_logs(resource_type, resource_id)` + ORM 同步（`Index(...)`） |
| #11b | `proxy.py::list_actions` 去掉 `func.lower(resource_type)` ⇒ 改**精确匹配** `AuditLog.resource_type == "deliverable"` / `"deliverable_version"`（写入方**恰 3 处** · 值逐字全小写 ⇒ **不丢行**，见 §0） |
| #12 / #14 | `deliverables.py` 三处写端点 + `issue` 端点复用 `_authorize` 的**返回值**，删掉重复 `get_or_404`（零行为变化） |
| #13 | `record_edits._READ_ROLES` 加 **CHECKER**（与 `deliverables.py` 当初裁决一致） |

⚠️ **cerebrum 铁律**：`deliverable_type` 枚举校验在 FastAPI 层 ⇒ 位于**幂等探针之前** ⇒ ⇒ ⇒ 非法值的重复请求从 `DELIVERABLE_ALREADY_ISSUED` 变 422 ⇒ ⇒ ⇒ **合法值**的重复请求**仍**返 `DELIVERABLE_ALREADY_ISSUED` ⇒ **必须补一条测试钉住后者**。

**验收**
- 默认车道 + **PG 车道**绿
- 两库各一独立进程 `alembic current` = `p10_027 (head)` 且 `alembic check` **exit 0**；直查库确认索引存在（`pg_indexes`）
- `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py` exit 0（裸字段不超基线）
- `bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline` exit 0（契约有变 ⇒ 基线要么在基线文件里更新、要么确认无漂移）

---

### T6 · `TODO-300` 三条（#5 / #6 / #8）

**文件**：`app/services/meta_service.py` · `app/services/deliverable/issue.py` · `pcs-frontend/src/pages/sim/ImportWizardPage.tsx` · 新增测试

| # | 做法 |
|---|---|
| #5 | 词表的 `http` / `ui_behavior` 现在是「**先扫到的**」⇒ 依赖 `glob` 顺序。改法：像 `message` 那样收**候选状态码表** ⇒ 末段统一**确定性**选取（众数优先 · 同频取最小 ⇒ 照 `_pick_message` 的形状），`ui_behavior` 由选中的 status 派生 ⇒ 词表**与扫描顺序无关** |
| #6 | `DELIVERABLE_MATRIX_NOT_FOUND` 分支**保留**（防御性）· 补**一条用例**断言它（monkeypatch `db.get` 返回 None ⇒ 断言 `PcsError.code`）+ 补注释说明「矩阵列 NOT NULL + FK ⇒ 实际不可达」⇒ **不改契约** |
| #8 | 导入结果 Alert 不再**恒** `success`：三项计数全 0 失败 ⇒ `error`；有成功但有不可靠/跳过 ⇒ `warning`；全成功 ⇒ `success`。**跳过 Tag 去掉 `gold`**（antd v5 **无 `grey` 预设** ⇒ 用**无色默认**；`gold` 语义留给「不可靠」侧）。补测试断言 Alert 类型 + Tag 的 color prop |

**验收**：默认车道绿 · `npm run test` 绿 · **词表快照测试**（`tests/services/test_meta_error_code_vocabulary.py`）绿 ⇒ 词表**内容**不变而**顺序无关**（用 `glob` 顺序打乱两次比对结果的测试）

---

### T7 · `TODO-307` 四条（M1 / M2 / M7 / M5）+ M4 补测

**文件**：`app/services/cia_engine.py` · `app/services/equip_list/linkage.py` · `app/workers/cia_tasks.py` · `tests/test_cia_tasks.py` · `tests/services/test_cia_equipment_propagation.py` · 新增 `tests/services/test_equip_linkage_coverage.py`

| # | 做法 |
|---|---|
| **M1** | NOOP 也写 `reason="PROPAGATED"` ⇒ **复位了没复位的失败 streak**。改法：只有 **MARKED** 才写 `PROPAGATED`；NOOP 写 `reason="NOOP"`（新 reason 值 · `detail_json` 里 ⇒ **零 schema 变更**）⇒ `_scan_audit_state` 只认 `PROPAGATED` 为成功 ⇒ streak **不复位** ⇒ NOOP 仍**留痕** |
| **M2** | `_DEVICE_NOT_CURRENT_STATES` 加 `RecordSignStatus9.REVERSAL_PENDING` ⇒ REVERSAL_PENDING 的设备算 NOOP（**不算扫描失败**） |
| **M7** | `_auto_sync_enabled`：区分「键不存在」（⇒ 默认**启用**）与「**显式 null**」（⇒ **关闭**，管理员显式动作优先）⇒ 需 `get_setting_value` 之外再判「行在不在」（新增一个返回 `(存在?, 值)` 的读法，**不改** `get_setting_value` 的既有语义） |
| **M5** | `scan_stale_full` 现在**只 log** 返回值 ⇒ 改成 `return {"marked": marked, "linkage": linkage}` ⇒ 测试断言**返回值**而不是 `mock.called`（⇒ 调用次数型断言消失） |
| **M4** | 补 5 条覆盖用例（多模块同位号 / 来源无 `tag_number` / 中途 commit / `source_service` 取值 / `get_source_sign_statuses` 分块边界）⇒ 新文件 `tests/services/test_equip_linkage_coverage.py` |

**验收**：默认车道 + PG 车道绿；新增用例**先红后绿**

---

### T8 · 存量清理两项（`TODO-297` 回填脚本 · `TODO-316` 判定报告）

**文件**：新增 `pcs-backend/scripts/backfill_report_file_sha256.py` · 新增 `pcs-backend/scripts/report_config_asset_garbage.py` · 新增 `pcs-backend/tests/scripts/test_backfill_report_file_sha256.py`

| 条目 | 做法 |
|---|---|
| `TODO-297` | 脚本：按 `file_path` **只读**磁盘算 sha256 回填 `file_sha256`；**绝不重写文件**；文件不在 ⇒ 留 `NULL`；**默认 dry-run**，`--apply` 才写库 ⇒ 输出 filled / skipped / missing 计数 |
| `TODO-316` | 脚本：**只报告不删**。候选判据 = `name like 'asset-%'` AND `created_by IS NULL` AND `category='CATEGORY_1'` AND `status='DRAFT'` ⇒ 逐行统计 **8 张子表**的引用数 ⇒ 输出「可删（零引用）/ 不可删（有引用）」清单 + 计数 ⇒ **删除动作要人裁** ⇒ 本批**只出判定报告** |

**验收**：两脚本在 `pcs` 上跑出报告；脚本有单测（dry-run 不写库）；台账记「判定报告已出 · 待人裁是否删除」

---

### T9 · 台账 / 留痕 / 批末闸门

- `TODOS.md`：本批闭 / 部分闭 / 不做逐条写清（**不做也要写理由**）⇒ `python3 scripts/slim_todos.py --write` ⇒ `python3 scripts/check_todo_ledger.py` exit 0
- 批末闸门（`PCS/CLAUDE.md` 全套，逐条列名 + 退出码 + passed/skip 数）：
  ① `bash scripts/pytest_default.sh` ② `bash scripts/pytest_pg.sh` ③ `bash scripts/pytest_e2e.sh` ④ `bash scripts/pytest_pcs_test.sh` ⑤ `uv run pytest -m visual`
  ⑥ `bash scripts/check_docs_complete.sh` ⑦ `scripts/check_claude_md_gate_paths.py` ⑧ `scripts/check_claude_md_gate_semantics.py` ⑨ `scripts/check_sast.py` ⑩ `scripts/scan_image_vulns.py --image pcs-backend:local` ⑪ `--image pcs-backend:worker --system-only` ⑫ `scripts/check_base_image_pin.py` ⑬ `bash pcs-backend/scripts/check_alert_rules.sh` ⑭ `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py` ⑮ `python3 pcs-backend/scripts/check_migration_idempotency.py` ⑯ `bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline`
  ⚠️ PG 车道与 E2E 车道**串行**；跑车道期间不改源码
- 两库 `alembic check`（**独立进程** + 直查库 revision + 直查 `pg_constraint` / `pg_indexes`）
- 前端：`npm run typecheck` / `npm run lint` / `npm run test` + 浏览器回归（8 条路由 + 4 条 admin 路由的 403 表现 + 控制台无 error + 无 404/5xx）
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch9.md`（gitignore ⇒ **关键结论同步进 `TODOS.md`**）
- `.wolf/cerebrum.md`（新增经验）/ `.wolf/buglog.json`（新 bug，带 `fix_commit`）/ `.wolf/STATUS.md`（`/handoff` 重生成）
- commit（**不 push**）

---

## 3. 本批**不做**的（只登记理由，不代裁）

| 条目 | 理由 |
|---|---|
| `TODO-286`（RBAC 下沉 services） | YAGNI：现在只有 api 层消费者 ⇒ 下沉 = 搬到没有消费者的层（等真有 worker 侧需求） |
| `TODO-318` **L1**（`actor: Any`） | 真类型在 `app/api/v1/config.py::_Actor` ⇒ 下沉 = `TODO-286` ⇒ 本批不做。**L2**（`Annotated` 风格统一）随 T5 顺带做 |
| `TODO-305`（ADR-0025「+告警」的通知通道未接） | 通道选型（站内信 / 邮件 / 看板）是**产品裁决** ⇒ 本批**只出候选与影响面**（ADR `0055-notification-channel-options.md`，状态「候选 · 待裁」）⇒ **不代裁** |
| `TODO-312`（设备一览表发布动作前端无入口） | 交互口径（409 `detail` 怎么渲染 · 窗口声明的秒数/理由怎么收）**待产品裁** ⇒ 不代裁 |
| `TODO-307` **M8**（`propagate_to_equipment` 死路径） | 契约不变（计划内）⇒ 本批不动 |
| `TODO-307` **I6**（cron `unique=False`） | 改 `unique=True` 影响面更大 ⇒ 延后（本批已有全局 advisory lock 兜底） |
| `TODO-300` **#7**（404 体 `oneOf` 与守卫形状不一致） | 归 `TODO-096`（通用 `ErrorResponse` schema）⇒ 本批只登记归属 |
| `TODO-283①` 的 **spec 原件改名** | 禁改 `spec/` 原件 ⇒ 本批只出 NOTE + ADR 修订记录 |

---

## 4. 尚未解决的问题（本批**不**解决 ⇒ 留待后续批次 / 人裁）

1. **`TODO-305` 的通知通道选型**：站内信（`app/services/notifications/` 已有）/ 邮件 / 日志+看板 ⇒ 以及**收件人**是谁（设备负责人？项目角色？运维？）⇒ 本批只出候选 ADR（`0055`）⇒ 选型待裁。
2. **`TODO-316` 的 1276 行垃圾资产是否删除**：本批只出判定报告（候选判据 + 8 张子表引用计数）⇒ **删除动作待人裁**（先删零引用的？还是全删？）。
3. **`data_lineage.source` 的词表扩展**：R1 已把词表**焊死**为 `CALC/CIA/USER/AI` ⇒ 将来若要加 `UPLINK/IMPORT/REPLAY` ⇒ 须改约束（DDL + 两库 `alembic check`）⇒ 登记在迁移 docstring。
4. **`TODO-291` #11b 的历史行兼容**：现交付物审计行全小写 ⇒ 去掉 `lower()` 安全；但若将来有**外部**写入方写大写 ⇒ 需一并规范化 ⇒ 登记待观察。
5. **`TODO-312`（设备一览表发布动作前端无入口）** 与 **`TODO-286`（RBAC 下沉 services）** ⇒ 仍是**待产品裁 / 待真需求**，本批只登记。
6. **本批未做项的归属复核**：`TODO-300` #7 归 `TODO-096`（通用 `ErrorResponse` schema）⇒ `TODO-096` 本批**未动** ⇒ 仍开着。

