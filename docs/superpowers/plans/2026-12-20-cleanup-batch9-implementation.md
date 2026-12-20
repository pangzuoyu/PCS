# 完全清理批 9 · TODO-353 预览计数后端化实施计划

> 批 8 之后按 2026-12-19 裁决实施顺序，关闭 TODO-353。

**目标**：发布前预览的四类计数由后端只读端点返回，前端删除客户端复刻判据，跨仓守卫覆盖判据来源。

**架构**：新增 `GET /api/v1/equipment-list/publish/preview?project_id=...`，复用 `assess_publish_window(lock=False)`（与发布闸同判据、不加行锁），返回 `PublishWindowSnapshot`；前端只渲染快照。

**Tech Stack**：FastAPI / SQLAlchemy async / React + antd / vitest + msw。

**Spec**：`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` · `docs/ce-decisions/2026-12-19-open-item-rulings.md`。

## 任务

- [x] **Task 1 后端只读窗口评估**：`publish.py::assess_publish_window(..., lock: bool = True)`，`lock=False` 用普通计数、不调用 `_lock_project_equipment_stmt`；补单测。
- [x] **Task 2 后端预览端点**：`equip_list.py::preview_equipment_list_publish`，权限与发布端点一致（全局角色回落项目角色 → 项目守卫 404），`strict_client` 测试覆盖计数一致 / 未经授权 404 / 角色不足 403。
- [x] **Task 3 前端删除复刻判据**：`equipList.ts::preview()`；`EquipListPublishPage.tsx` 删除 `summarize` 与判据常量，直接显示快照四类计数（含来源未知真实数字）；mock 与页面/API 测试同步。
- [x] **Task 4 跨仓守卫扩到判据来源**：角色两组一致 · 预览端点 AST 断言复用 `assess_publish_window(lock=False)` · 前端页面不得含判据 token 且必须调 `equipListApi.preview`。
- [x] **Task 5 契约/文档/台账**：导出 OpenAPI 并同步 baseline / snapshot / `api.d.ts`；更新 NOTE；关闭 TODO-353（不新增 TODO）；批末 QA 与 STATUS。

## 验证

- 后端：定向下 `tests/api/v1/test_equip_list_publish.py`、`tests/services/equip_list/test_publish_window.py`、`tests/architecture/test_equip_publish_roles.py` 全绿；五车道串行。
- 前端：typecheck / lint / test / api:check / api:audit-types 全绿。
- 门禁：仓内全部闸门 + 两库独立进程 `alembic check` + 浏览器回归。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-20-batch9.md`。

## 尚未解决

- 其余 11 条还开 TODO 保持原裁决/待裁状态。
- 前端设备台账「来源」筛选 6 项 vs 后端 8 项维持 TODO-350。
- UI-SPEC V1.0 冻结原件不改，仅 NOTE 登记改法。
