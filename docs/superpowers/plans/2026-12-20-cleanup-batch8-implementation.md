# 清理批 8 · 发布与签署矩阵实施计划（TODO-327/332/333/334/335/346）

**目标**：落地 2026-12-19 裁决 C/D 组，零新增 TODO。
**约束**：不改 `spec/`；无新迁移；错误码由 AST 自动进 `/meta/error-codes`；新 API 变更同步 OpenAPI 基线 + 前端契约类型。

## Task 1 · TODO-346 AI 角色错误码独立
- 测试：`tests/api/v1/test_ai_project_role_guard.py` 403 断言改 `AI_PROJECT_ROLE_FORBIDDEN`；词表用例查 AI 码含 `DESIGNER`/`PROJECT_LEAD`，通用 `PROJECT_ROLE_FORBIDDEN` 文案仍来自 `_guard.py`（不含 AI 文案）；矩阵绑定 API 用例仍 `PROJECT_ROLE_FORBIDDEN`。
- 实现：`app/api/v1/ai/routes.py` 两处 403 改码 `AI_PROJECT_ROLE_FORBIDDEN`，403 契约描述补码；`_guard.py` 不动。
- 前端：`api/errors.ts` 增加 `AI_PROJECT_ROLE_FORBIDDEN` 常量 + `isAiProjectRoleForbidden`；mock meta seed 补 `PROJECT_ROLE_FORBIDDEN` / `AI_PROJECT_ROLE_FORBIDDEN`；`tests/api/errors.test.ts` 与 `tests/mocks/handlers.test.ts` 补断言。

## Task 2 · TODO-332 / 327 批准链矩阵用途免检 + 文档
- 判据：批准链矩阵 = `doc_type == "RECORD"`（不在 `DeliverableType`，不参与签发）；签发链矩阵（其余 doc_type）仍严格 11 值。
- 测试：`tests/services/test_matrix_version_purpose_vocab.py`（或 `test_issuance_matrix_resolution.py`）新增：`module="RECORD", doc_type="RECORD"` + 任意 purpose 创建/更新成功；签发矩阵仍 422；批准矩阵改 `doc_type` 为签发类型时校验当前 purpose。
- 实现：`signature_matrix_service.py` 加 `is_approval_chain_matrix(doc_type)`；`create_matrix`/`update_matrix` 仅对签发矩阵跑 `_assert_matrix_purpose_allowed`；`DEFAULT_RECORD_3_LEVEL` 与 `_get_or_create_default_record_matrix` 注释/文档明确「仅批准链默认、不参与签发、签不出是预期」；NOTE 文档补一句。
- 前端：`SignatureMatrixPage` 新建/编辑弹窗 `doc_type === 'RECORD'` 时隐藏「版本目的」字段（提交保留已有值/占位）。

## Task 3 · TODO-335 段 B 复核台账变更
- 测试：`tests/services/equip_list/test_publish_via_signature_matrix.py` 新增：段 A 后改设备台账（字段变化，仍 CHECKED）⇒ 最后一步签完 409 `EQUIP_LIST_LEDGER_CHANGED` 且无报告/不放行；未变 ⇒ 正常产出。
- 实现：`publish.py` 加 `equipment_ledger_fingerprint(db, project_id)`（项目全部设备行按 id 排序、全列规范化 JSON → sha256）；段 A `issue(..., record_snapshot={"equipment_ledger_hash": ...})`（`issue.py`/`create_version_row` 透传可选快照）；段 B `publish_equip_list_artifact` 内容闸后比对快照 → 不一致 409；旧版本无指纹则跳过。

## Task 4 · TODO-334 交付物列表取代标注
- 契约：`DeliverableResponse` 加 `superseded: bool = false`、`superseded_by_deliverable_id: uuid | None = None`。
- 测试：`tests/api/v1/test_deliverables_list_superseded.py` 新增：同项目两张 EQUIP_LIST（旧 APPROVED / 新单）⇒ 旧单 `superseded=true` 指向新单，新单 `superseded=false`；其他类型不标；单详情同样；`DELIVERABLE_NOT_REISSUABLE` 不变。
- 实现：`query.py` 批量查项目最新 EQUIP_LIST（created_at desc, doc_no, id），`deliverables.py` list/get 填充。
- 前端：`DeliverableProgressPage` 增加「现行状态」列（数值标「已被取代」/「现行版」，其他类型 `—`），测试更新。
- 契约同步：`export_openapi.py` → `openapi-baseline.json` → gate_08；前端 `npm run api:gen`。

## Task 5 · TODO-333 签署矩阵页拆页签
- `SignatureMatrixPage` 绑定区改 `Tabs`：`批准链绑定`（项目 × 模块 · 记录送审）/ `签发绑定`（项目 × 交付物类型 × 版本目的 · 交付物签发），各自标题/说明差异；保留 `issuance-matrix-section`，新增 `approval-matrix-section`。
- 更新既有测试（批准链默认页签；签发用例先切页签）；新增断言两页签标题说明。

## Task 6 · QA 闸门
- 后端五车道（默认/PG/E2E/visual + skip 对比 394）· 闸门脚本 · 两库 alembic check（无迁移，仍核）· 前端 typecheck/lint/test/api:check/api:audit-types · 浏览器回归。
- 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-20-batch8.md`，同步 TODOS 关闭 6 条 + STATUS + cerebrum。

## 未解决问题
- 无新增；TODO-328/329/331/348/353/354 等按后续批次。
