# 裁决实施批 H —— ADR 措辞 + 列注释迁移 + 脚本 + mock 角色（2026-12-16）

> 用户裁定范围（2026-12-16）：「ADR+迁移+脚本+mock」⇒ 7 条
> `TODO-302` `TODO-303` `TODO-310` `TODO-283②` `TODO-284①` `TODO-324` `TODO-325`。
> `TODO-325` 修法：**mock 认角色（治本）**（人裁）⇒ 不加前端路由守卫。

**Goal**：把「文档/列注释/脚本/mock」四类已知漂移收掉，让 dev 与生产**同口径**。

**Architecture**：ADR 加「修订记录」（不改历史正文）· 列注释 = ORM + 一条 `COMMENT ON COLUMN` 迁移（`alembic check` 不比注释 ⇒ 必须直查库验）· 默认车道失败路径也落 skip 明细 · mock token 编码用户名 ⇒ mock 按后端 `require_roles` 判角色。

**Tech Stack**：FastAPI + SQLAlchemy async + Alembic（PG18）· bash · Vite + React + vitest/msw。

**Spec**：`docs/PCS-UI-SPEC.md`（V1.0 冻结）· 后端 `app/api/v1/project_templates.py`（ACL 真相源）· `docs/adr/0025-…md`。

---

## Global Constraints

- 不改 `spec/` 原件 ⇒ 契约变更只登记 `docs/PCS-NOTE-SPEC-*.md`。本批**零契约变更**（不动 OpenAPI / baseline / `api.d.ts`）。
- ADR **不重写历史**（ADR-0002 约定）⇒ 措辞订正只进「修订记录」段。
- 一库一个进程跑 alembic（`settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 永不用 `Config.set_main_option` · 口令不上命令行 · **直查库**确认 revision 与注释。
- PG 车道与 E2E 车道**互斥** ⇒ 串行；跑测途中**不改源**。
- 改 ORM 列注释 ⇒ 必须重生成 `docs/schema_compact_orm.md`（`pcs-backend/scripts/gen_compact_orm.py`）否则默认车道红。
- 新增/改模块 ⇒ 必须跑 `pcs-backend/scripts/gen_module_dependencies.py`（`bug-2349`）。
- 提交格式 `<type>: <描述>`，末尾 `Co-Authored-By: Claude <noreply@anthropic.com>`。**不 push**。

---

## Task 0（`TODO-302` + `TODO-303` + `TODO-310`）ADR-0025 修订记录

**Files**
- Modify: `docs/adr/0025-equipment-eventual-consistency-window.md` —— 追加 `## 修订记录`（**正文不动**）

**内容**（3 条漂移，每条 = 原文怎么说 / 实现是什么 / 订正后是什么）：

1. `:25`「`audit_logs` 增加 `CIA_NOTIFIED` action 记录**每次扫描完成**」
   ⇒ 实现（`app/services/cia_engine.py::_record_scan_outcome`）**只在失败 / 有未复位失败时的成功**写行
   ⇒ 订正：「记录**失败**与**失败后的复位**」（稳态零审计行，避免 5 分钟×N 台审计暴涨）。
2. `:15`「`remarks="SCAN_FAILED"`」⇒ `audit_logs` **无 `remarks` 列**
   ⇒ 订正：`detail_json.reason="SCAN_FAILED"`（另带 `seq` / `scan_attempts`）⇒ 语义等价。
3. `:26`「SPEC-P1 V1.3 §3.2.5」⇒ 该章节在仓内**不存在**（P1 当前 V1.2 · 「设备一览」0 命中）
   ⇒ 订正：实际对应 **P8 `:157`**（设备一览表 XLSX）+ **P7 `:189`** / **P8 `:165`**（交付物签署发布）
   ⇒ 另补「**声明窗口期上限 300 秒**」这条字面口径（`MAX_WINDOW_SECONDS = 300` 在原 ADR 里**无出处**）

- [ ] 写「修订记录」段（**只追加**）⇒ 三条漂移逐条对上实现
- [ ] `grep -n "每次扫描完成\|remarks=\"SCAN_FAILED\"\|§3.2.5" docs/adr/0025-*.md` ⇒ **三处仍在正文**（历史保留）但「修订记录」段已声明订正
- [ ] commit：`docs(batch-h): ADR-0025 修订记录（TODO-302/303/310）`

---

## Task 1（`TODO-283②` + `TODO-284①`）列注释对齐 + 迁移 `p10_025`

**Files**
- Modify: `pcs-backend/app/models/config_domain.py` —— `default_config_json` 的 `comment=`
- Modify: `pcs-backend/app/models/system.py` —— `DataLineage.source` 的 `comment=`
- Create: `pcs-backend/alembic/versions/p10_025_column_comments.py`（`revision=p10_025`，`down_revision=p10_024`）

**注释取值**（与 ORM 逐字相同 ⇒ 直查库可对）：

- `project_templates.default_config_json`
  新：`含 7 段：record_approval / stream_approval / numbering / customer_approval / signature_matrix / version_sequence / reversal_role`
  旧：`含 record_approval_config / stream_approval_config / signature_matrices / numbering_config / customer_approval_config / doc_no_config / equipment_type_codes_config`
  （7 个真键 = `app/schemas/project_template.py::ProjectTemplateConfig`）
- `data_lineage.source`
  新：`血缘来源；实际写入值 CALC（计算血缘）/ CIA（CIA 引擎）；USER/AI 为装饰器路径默认值（当前无写入方）`
  旧：`USER/AI/UPLINK/IMPORT/REPLAY`
  ⚠️ `UPLINK`/`IMPORT`/`REPLAY` **零写入方** ⇒ 不再列。

**迁移写法**（照 `p10_021_deliverable_type_comment.py`）：纯 `COMMENT ON COLUMN … IS $pcs$…$pcs$;` ⇒ **不动类型**；`downgrade` 还原旧注释；天然幂等（`check_migration_idempotency.py` 只查 index/table ⇒ 不违规）。

**Files**
- Modify（生成物）: `docs/schema_compact_orm.md`（`uv run python scripts/gen_compact_orm.py`）

- [ ] 改两处 ORM `comment=`（**同时更新注释上方的漂移说明**——那段说明会因本次修复而失效）
- [ ] 写 `p10_025`（upgrade 设新注释 / downgrade 还原旧注释）
- [ ] `uv run alembic upgrade head`（**pcs 库**）⇒ 直查库：
  `SELECT col_description('project_templates'::regclass, a.attnum) …` ⇒ 新注释
- [ ] `pcs_test` 库**另起进程** upgrade + 直查 ⇒ 新注释
- [ ] 两库各跑一次 `uv run alembic check` ⇒ exit **0**（⚠️ `alembic check` **不比注释** ⇒ 注释靠直查库验）
- [ ] `uv run python scripts/gen_compact_orm.py` ⇒ `docs/schema_compact_orm.md` 更新
- [ ] commit：`fix(batch-h): 两处列注释对齐真实词表 + 迁移 p10_025`

---

## Task 2（`TODO-324`）默认车道失败路径也落 skip 明细

**Files**
- Modify: `pcs-backend/scripts/pytest_default.sh`
- Create: `pcs-backend/tests/scripts/test_default_lane_skip_detail.py`

**改法（一行挪位）**：把
`grep -E '^SKIPPED' <<<"$out" > "$SKIP_DETAIL" || true`
从「`rc != 0` 退出分支**之后**」挪到「`printf '%s\n' "$out" > "$RUN_LOG"` **之后**、任何 `rc` 判定**之前****
⇒ timeout / rc≠0 / skip 超预算 **三条失败路径都落盘** ⇒ 提示不再指向空文件。

**守门测试**（新）：用 `DEFAULT_PYTEST_TARGET` + `DEFAULT_LANE_SKIP_BASELINE_FILE` 把车道打成**必失败**
⇒ 断言 `.tmp/default_lane_skips.txt` **非空**且含 `SKIPPED` 行 ⇒ ⇒ ⇒ 「失败也落盘」被钉住。
（守卫测试自己**不能**触发真实全量车道 ⇒ 用 env 覆盖指向一个必失败的小目标。）

- [ ] 挪位（脚本）
- [ ] 写守门测试（失败路径 ⇒ 明细落盘）
- [ ] 跑该测试 ⇒ 绿
- [ ] commit：`fix(batch-h): 默认车道失败路径也落 skip 明细（TODO-324）`

---

## Task 3（`TODO-325`）mock 认角色（治本）

**Files**
- Modify: `pcs-frontend/src/mocks/seed/meta.ts` —— token 常量与**新**的「token→用户名」解析
- Modify: `pcs-frontend/src/mocks/domains/auth.ts` —— `mock-login` 签发**带用户名**的 token；`/auth/me` 返回**真实** token 用户（不再硬编码 alice）
- Modify: `pcs-frontend/src/mocks/fixtures.ts` —— 新增 `resolveMockActor(req)` / `requireMockRole(req, roles)`
- Modify: `pcs-frontend/src/mocks/projectTemplates.ts` —— 治理端点按 **SYSTEM_ADMIN** 判角色
- Modify: `pcs-frontend/src/mocks/signFlow.ts` —— `/admin/users` 4 端点按 **SYSTEM_ADMIN** 判角色
- Modify（受影响测试）: `pcs-frontend/tests/mocks/handlers.test.ts` · `projectTemplateTransitions.test.ts` · `api/project_templates_api.test.ts` · `mocks/signFlow.test.ts`

**机制**（照后端 `require_roles`）：

| 情形 | 响应 |
|---|---|
| 无 / 空 Bearer | **401** `MISSING_BEARER` |
| token 用户角色 ∉ 允许集 | **403** `ROLE_FORBIDDEN`（= `CONFIG_ERROR_CODES.forbidden`） |

- token 形状：`mock-jwt-token:<username>`（**前缀 `mock-jwt-token` 不变** ⇒ 既有 `mockAuthToken` 用法不破）
  ⇒ **`mock-login` 签发 `mock-jwt-token:<username>`** ⇒ `/auth/me` 解析出用户名 ⇒ 返回**该用户**的 role / user_id
  ⇒ ⚠️ 兼容：**不带后缀的旧 token**（`Bearer mock-jwt-token`）⇒ 仍按 **alice** 解析（既有测试不破）
- 允许角色：治理 5 端点（`GET /admin/project-templates` · `POST /project-templates` · 4 个转移）= **SYSTEM_ADMIN**
  · `/admin/users` 4 端点 = **SYSTEM_ADMIN**（照后端 `app/api/v1/admin_users.py`）
- ⚠️ **不覆盖**配置资产多角色 ACL（后端 `app/api/v1/config.py`：read/create/submit = DESIGNER|PROCESS_CONTROLLER|SYSTEM_ADMIN；
  approve/publish/obsolete = PROCESS_CONTROLLER|SYSTEM_ADMIN）⇒ 改动会波及批 G 的资产页转移测试 ⇒ **登记为遗留**

- [ ] 加 `resolveMockActor` / `requireMockRole`（401 / 403 两个码取自后端词表，**不手抄新码**）
- [ ] `mock-login` 签发带用户名的 token · `/auth/me` 返回真实用户
- [ ] 治理 5 端点 + `/admin/users` 4 端点接上角色判定
- [ ] 更新受影响测试（用 dan 的 token）+ **新增一条 403 用例**（alice 打治理端点 ⇒ 403 `ROLE_FORBIDDEN`）
- [ ] `npm run typecheck` / `npm run lint` / `npm run test` ⇒ 全绿
- [ ] commit：`feat(batch-h): mock 按后端口径认角色（TODO-325）`

---

## 批末闸门（**逐条列名 · 写跑没跑 + 多少 passed + skip 数**）

- 后端五车道（**串行**，PG 先）：`scripts/pytest_default.sh` · `scripts/pytest_pg.sh` · `scripts/pytest_e2e.sh` · `scripts/pytest_pcs_test.sh` · `uv run pytest -m visual`
- 12 条仓内闸门（`CLAUDE.md` GATE-LIST）逐条记退出码
- 两库 `alembic check` 各 0（**独立进程** + 直查 `alembic_version` + 直查两处列注释）
- 前端：typecheck / lint / vitest + 浏览器回归（7 路由 + 治理页按钮矩阵 + **DESIGNER 打治理端点 ⇒ 403**）
- 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch8.md`（gitignored）⇒ 关键结论同步进 `TODOS.md`
- **CRITICAL / HIGH = 0** 才算收口

---

## 尚未解决的问题（本批**不做**，登记进 `TODOS.md`）

1. `TODO-283①` —— spec / ADR-0012 / 两份数据字典里的**旧名 `record_approval_config`**（10+ 文件 · 要同步版本号 / 修订表）⇒ 归**下次 SPEC 修订批**
2. `TODO-284②` —— `data_lineage.source` **加约束**（Enum / CHECK）⇒ 需先裁词表（`USER`/`AI` 留不留）⇒ **待人裁**；与 `TODO-046`（裸串词表系统排查）同批最省事
3. **配置资产的多角色 ACL 未进 mock**（`app/api/v1/config.py` 的两档角色）⇒ 与批 G 的资产页转移测试耦合 ⇒ 下一批「admin 面」改动时并做
4. **治理页可见范围**（现在只对 SYSTEM_ADMIN 开放 ⇒ 「运营」看不到）⇒ **产品裁决待定**
5. **「附件可选」真接线**（`proxy` 凭证字段可省 —— 批 G 按裁决**只拒不做**）⇒ **产品裁决待定**
6. `projects.customer_approval_attachment_required` **列仍无读取方**（批 G 保证它恒为 True）⇒ 将来若确认「附件恒必填」⇒ 删列需另开迁移 + SPEC 修订说明
7. `TODO-287` 镜像定期重建（`pcs-backend:local` 构建于 2026-12-12 ⇒ 应用层扫描**没覆盖**批 F/G/H 代码）
8. `TODO-312` 台账自洽：批 F 收口段与 `STATUS.md` 都写它**已闭**，但正文仍是 OPEN ⇒ **本批台账里改正**
