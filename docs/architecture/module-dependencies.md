# 模块依赖图（**自动生成** ⇒ ⇒ ⇒ 勿手改）

> 由 `pcs-backend/scripts/gen_module_dependencies.py` 从**代码本身**扫出来 ⇒ ⇒ ⇒ 永远是现在的依赖 ⇒ ⇒ ⇒ ⇒ CI 用 `--check` 守着它不过期。

**分层口径** = `app/` 的一级子包（7 层） ⇒ ⇒ ⇒ 与 `tests/architecture/test_imports.py` 的守卫**同一套**。

## 一、层 → 层（粗粒度）

```mermaid
graph LR
  api --> core
  api --> db
  api --> models
  api --> schemas
  api --> services
  core
  db --> core
  models --> core
  models --> db
  schemas --> core
  services --> core
  services --> db
  services --> models
  services --> schemas
  workers --> core
  workers --> db
  workers --> models
  workers --> schemas
  workers --> services
```

**被守卫的七层**（`tests/architecture/test_imports.py`）：

| 层 | 允许依赖 | 禁止依赖 |
|---|---|---|
| `api` | services · schemas · models · db · core | workers |
| `workers` | services · schemas · models · db · core | api |
| `services` | schemas · models · db · core | api / workers |
| `schemas` | core | models / services / api / workers |
| `models` | db · core | services / schemas / api / workers |
| `db` | core | api / services / schemas / models / workers |
| `core` | （不依赖任何上层） | api / services / models / db |

⚠️ `core` 的 `services` · `db` 是**已知遗留**（函数内懒导入破循环） ⇒ ⇒ ⇒ 走 allowlist ⇒ ⇒ ⇒ 批 A3-3 清零。

## 二、模块 → 模块（细粒度 · 只列**跨层**）

| 模块 | 依赖的模块（跨层）|
|---|---|
| `api` | `app.api.v1` |
| `api.deps` | `app.core.enums` · `app.db.session` · `app.models.project` · `app.services.exceptions` |
| `api.v1` | `app.api.v1` |
| `api.v1._errors` | `app.core.errors` |
| `api.v1._exception_handlers` | `app.core.ai_errors` · `app.core.errors` · `app.services.rbac_audit` |
| `api.v1._guard` | `app.core.enums` · `app.models.project` · `app.services.exceptions` · `app.services.user_project_service` |
| `api.v1.admin_users` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.services.ad_sync` · `app.services.admin_user_service` |
| `api.v1.ai` | `app.api.v1` |
| `api.v1.ai.routes` | `app.api.v1` · `app.core.ai_cidr` · `app.core.ai_errors` · `app.core.config` · `app.core.errors` · `app.db.session` · `app.schemas.ai` · `app.services.system_setting_service` |
| `api.v1.audit` | `app.api.v1` · `app.db.session` · `app.models.equipment` · `app.models.system` · `app.schemas.audit` |
| `api.v1.auth` | `app.core.errors` · `app.core.security` · `app.db.session` · `app.services._sliding_window_rate_limit` · `app.services.audit_service` · `app.services.ldap_client` · `app.services.token_issuer` · `app.services.user_status_service` |
| `api.v1.batch_c_calc` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.batch_c_calc` · `app.services.batch_c_calc_persist` · `app.services.cool_tower` · `app.services.cv` · `app.services.exceptions` · `app.services.pipe_net` · `app.services.sep_equip` |
| `api.v1.bedd` | `app.api.v1` · `app.db.session` · `app.models.bedd` · `app.models.project` · `app.schemas.bedd` · `app.services.bedd_import` · `app.services.bedd_version_service` · `app.services.exceptions` |
| `api.v1.change_impact` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.services.calc_lineage` · `app.services.cia_engine` · `app.services.equip_list` · `app.services.lineage` · `app.services.state_machine` |
| `api.v1.checklist` | `app.api.v1` · `app.db.session` · `app.models.system` · `app.schemas.checklist` · `app.services.checklist_service` |
| `api.v1.common` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.schemas.common` · `app.services.common_service` · `app.services.heating_value_persist_service` |
| `api.v1.config` | `app.api.v1` · `app.core.acl` · `app.core.commit_or_rollback` · `app.core.config` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.config_domain` · `app.schemas.config` · `app.services.actors` · `app.services.cia_engine` · `app.services.config_service` · `app.services.config_state_machine` · `app.services.export_service` · `app.services.formula_engine` · `app.services.formula_service` · `app.services.report` · `app.services.report_service` · `app.services.template_service` · `app.services.toe_conversion_service` · `app.services.user_status_service` |
| `api.v1.cool_tower` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.cool_tower` · `app.schemas.edit_conflict` · `app.services.atmosphere` · `app.services.cool_tower` · `app.services.edit_guard` · `app.services.exceptions` |
| `api.v1.cost_est` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.models.equipment` · `app.schemas.cost_est` · `app.schemas.edit_conflict` · `app.services.cost_est` · `app.services.edit_guard` |
| `api.v1.cost_est_aace` | `app.api.v1` · `app.db.session` · `app.models.calc` · `app.schemas.cost_est_aace` · `app.services.cost_est` |
| `api.v1.cv` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.models.project` · `app.schemas.cv` · `app.services.cv` |
| `api.v1.deliverables` | `app.api.v1` · `app.core.enums` · `app.db.session` · `app.models.deliverable` · `app.schemas.deliverable` · `app.schemas.deliverable_actions` · `app.schemas.deliverable_progress` · `app.schemas.deliverable_write` · `app.services.deliverable_service` · `app.services.state_machine` · `app.services.todo_service` |
| `api.v1.equip_lib` | `app.api.v1` · `app.db.session` · `app.models.equipment` · `app.schemas.config` · `app.schemas.equip_lib` · `app.services.equip_lib_service` |
| `api.v1.equip_list` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.equipment` · `app.models.project` · `app.models.util` · `app.schemas.bedd` · `app.schemas.equip_list` · `app.services.advisory_lock` · `app.services.audit_service` · `app.services.deliverable_service` · `app.services.equip_list` · `app.services.state_machine` · `app.services.user_project_service` |
| `api.v1.equipment_codes` | `app.api.v1` · `app.db.session` · `app.schemas.equipment_code` · `app.services.equipment_code_import` · `app.services.equipment_code_template_service` · `app.services.equipment_code_validator` · `app.services.pipe_import` |
| `api.v1.filtration` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.edit_conflict` · `app.schemas.filtration` · `app.services.edit_guard` · `app.services.filtration` |
| `api.v1.flare` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.edit_conflict` · `app.schemas.flare` · `app.services.edit_guard` · `app.services.exceptions` · `app.services.flare` |
| `api.v1.flash` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.models.system` · `app.schemas.calc_results` · `app.services.exceptions` · `app.services.flash` |
| `api.v1.health` | `app.core.ai_cidr` · `app.core.config` · `app.db.session` · `app.services.broadcaster` · `app.services.system_setting_service` |
| `api.v1.heat` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.heat` · `app.schemas.heat_calc` · `app.services.exceptions` · `app.services.heat` |
| `api.v1.imports` | `app.api.v1` · `app.core.errors` · `app.core.upload_size_limit` · `app.db.session` · `app.schemas.stream` · `app.services.exceptions` · `app.services.import_service` |
| `api.v1.lineage` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.schemas.lineage` · `app.services.lineage` · `app.services.lineage_registry` · `app.services.user_project_service` |
| `api.v1.locks` | `app.api.v1` · `app.core.enums` · `app.db.session` · `app.schemas.lock` · `app.services.audit_service` · `app.services.edit_guard` · `app.services.edit_lock` |
| `api.v1.meta` | `app.api.v1` · `app.core.errors` |
| `api.v1.metrics` | `app.core.config` |
| `api.v1.mock_auth` | `app.core.config` · `app.core.errors` · `app.services.token_issuer` |
| `api.v1.notifications` | `app.api.v1` · `app.db.session` · `app.schemas.notification` |
| `api.v1.open_channel` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.edit_conflict` · `app.schemas.open_channel` · `app.services.edit_guard` · `app.services.open_channel` |
| `api.v1.petroleum` | `app.api.v1` · `app.db.session` · `app.schemas.petroleum` · `app.services.exceptions` · `app.services.petroleum_service` · `app.services.petroleum_stream` |
| `api.v1.pipe` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.config_domain` · `app.models.project` · `app.schemas.calc_results` · `app.services.atmosphere` · `app.services.calc_entry` · `app.services.exceptions` · `app.services.pipe` · `app.services.pressure_unit` |
| `api.v1.pipe_calc` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.pipe_calc` · `app.services.exceptions` · `app.services.pipe` |
| `api.v1.pipe_classes` | `app.api.v1` · `app.db.session` · `app.schemas.pipe_class` · `app.services.pipe_class_service` |
| `api.v1.pipe_codes` | `app.api.v1` · `app.db.session` · `app.schemas.pipe_import` · `app.services.pipe_code_generator` · `app.services.pipe_code_template_service` · `app.services.pipe_import` |
| `api.v1.pipe_line_list` | `app.api.v1` · `app.db.session` · `app.models.calc` · `app.schemas.pipe_line_list` |
| `api.v1.pipe_net` | `app.api.v1` · `app.db.session` · `app.services.calc_entry` · `app.services.exceptions` · `app.services.pipe` · `app.services.pipe_net` |
| `api.v1.pms` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.schemas.pms` · `app.services.exceptions` · `app.services.pms_doc_parser` · `app.services.pms_index` · `app.services.pms_service` |
| `api.v1.project_templates` | `app.api.v1` · `app.core.commit_or_rollback` · `app.core.enums` · `app.db.session` · `app.schemas.project_template` · `app.services.audit_service` · `app.services.project_template_service` |
| `api.v1.projects` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.project` · `app.models.util` · `app.schemas.project` · `app.services.deliverable_service` · `app.services.exceptions` · `app.services.signature_matrix_service` · `app.services.user_project_service` · `app.services.util` |
| `api.v1.psv` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.models.project` · `app.models.system` · `app.schemas.as1210_as1797` · `app.schemas.calc_results` · `app.schemas.psv_calc` · `app.services.exceptions` · `app.services.psv` |
| `api.v1.psv_standard_profiles` | `app.api.v1` · `app.db.session` · `app.models.psv_standards` · `app.services.exceptions` |
| `api.v1.psychro` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.calc` · `app.schemas.edit_conflict` · `app.schemas.psychro` · `app.services.atmosphere` · `app.services.chedl_wrapper` · `app.services.edit_guard` · `app.services.exceptions` · `app.services.pressure_unit` · `app.services.psychro` |
| `api.v1.pump` | `app.api.v1` · `app.core.enums` · `app.db.session` · `app.schemas.calc_results` · `app.schemas.data_sheet` · `app.schemas.payload_base` · `app.services.calc_entry` · `app.services.exceptions` · `app.services.pipe` · `app.services.pump` |
| `api.v1.record_edits` | `app.api.v1` · `app.core.enums` · `app.db.session` · `app.models.system` · `app.schemas.record_edits` |
| `api.v1.records` | `app.api.deps` · `app.api.v1` · `app.core.enums` · `app.db.session` · `app.models.calc` · `app.models.deliverable` · `app.models.project` · `app.schemas.records` · `app.services.state_machine` · `app.services.workspace_service` |
| `api.v1.records_actions` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.locking` · `app.db.session` · `app.models.record_comment` · `app.models.system` · `app.schemas.records_actions` · `app.services.audit_service` · `app.services.bedd_version_service` · `app.services.calc_lineage` · `app.services.change_notice_service` · `app.services.record_cancellation_service` · `app.services.record_capabilities` · `app.services.record_submission` · `app.services.reversal_approval_service` · `app.services.signature_matrix_service` · `app.services.state_machine` |
| `api.v1.report` | `app.api.v1` · `app.core.config` · `app.core.task_names` · `app.db.session` · `app.models.report` · `app.schemas.report` · `app.services._sliding_window_rate_limit` · `app.services.audit_service` · `app.services.exceptions` · `app.services.report` |
| `api.v1.report_builder` | `app.api.v1` · `app.core.acl` · `app.core.limits` · `app.db.session` · `app.models.report` · `app.schemas.report_builder` · `app.services.exceptions` · `app.services.notifications` · `app.services.report` · `app.services.user_project_service` |
| `api.v1.restriction` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.models.project` · `app.schemas.restriction` · `app.services.restriction` |
| `api.v1.sep_equip` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.models.system` · `app.schemas.calc_results` · `app.schemas.data_sheet` · `app.services.exceptions` · `app.services.sep_equip` |
| `api.v1.signature_matrices` | `app.api.v1` · `app.db.session` · `app.models.deliverable` · `app.schemas.signature_matrix` · `app.services.signature_matrix_service` |
| `api.v1.sim_imports_query` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.models.sim_import` |
| `api.v1.status` | `app.api.v1` · `app.core.config` · `app.db.session` |
| `api.v1.stream_batch` | `app.api.v1` · `app.core.errors` · `app.db.session` · `app.schemas.stream_batch` · `app.services.stream_batch_service` |
| `api.v1.stream_symbols` | `app.api.v1` · `app.db.session` · `app.schemas.pipe_import` · `app.services.pipe_import` · `app.services.stream_symbol_service` |
| `api.v1.streams` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.models.project` · `app.schemas.property` · `app.schemas.stream` · `app.schemas.stream_review_log` · `app.services.atmosphere` · `app.services.component_cas` · `app.services.component_name_resolver` · `app.services.conflict_resolver` · `app.services.exceptions` · `app.services.petroleum_stream` · `app.services.property_auto_complete` · `app.services.stream_review_log_service` · `app.services.stream_service` · `app.services.user_project_service` |
| `api.v1.supplier` | `app.api.v1` · `app.db.session` · `app.models.equipment` · `app.schemas.supplier` · `app.services.supplier` |
| `api.v1.system_settings` | `app.api.v1` · `app.core.commit_or_rollback` · `app.db.session` · `app.schemas.system_settings` · `app.services.system_setting_service` |
| `api.v1.thermosiphon` | `app.api.v1` · `app.schemas.thermosiphon` · `app.services.heat` |
| `api.v1.user_projects` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.services.user_project_service` |
| `api.v1.util` | `app.api.v1` · `app.db.session` · `app.models.util` · `app.schemas.util` · `app.services._sliding_window_rate_limit` · `app.services.exceptions` · `app.services.util` |
| `api.v1.vessel` | `app.api.v1` · `app.db.session` · `app.models.project` · `app.models.system` · `app.schemas.calc_results` · `app.schemas.data_sheet` · `app.services.exceptions` · `app.services.vessel` |
| `api.v1.workflow_progress` | `app.api.v1` · `app.core.enums` · `app.core.errors` · `app.db.session` · `app.schemas.workflow_progress` · `app.services.workflow_progress_service` |
| `api.v1.workspaces` | `app.api.v1` · `app.core.enums` · `app.db.session` · `app.models.project` · `app.schemas.workspace` · `app.services.advisory_lock` · `app.services.exceptions` · `app.services.workspace_service` |
| `api.v1.ws` | `app.api.v1` · `app.core.config` · `app.core.errors` · `app.db.session` · `app.services.broadcaster` · `app.services.user_status_service` |
| `core.ai_audit_middleware` | `app.core.ai_sanitizer` · `app.core.config` · `app.core.logging` · `app.core.security` |
| `core.metrics` | `app.core.config` |
| `core.outbound_ai_client` | `app.core.ai_cidr` · `app.core.ai_errors` · `app.core.ai_sanitizer` |
| `core.security` | `app.core.config` |
| `core.upload_size_limit` | `app.core.errors` |
| `db.session` | `app.core.config` · `app.core.metrics` |
| `main` | `app.api.v1` · `app.core.ai_audit_middleware` · `app.core.ai_cidr` · `app.core.ai_sanitizer` · `app.core.config` · `app.core.logging` · `app.core.metrics` · `app.core.openapi_envelope` · `app.db.session` · `app.services.ai` · `app.services.broadcaster` · `app.services.coefficient_service` · `app.services.edit_lock` · `app.services.pipe_class_service` · `app.services.system_setting_service` · `app.services.token_issuer` |
| `models` | `app.models.bedd` · `app.models.calc` · `app.models.config` · `app.models.config_domain` · `app.models.deliverable` · `app.models.equipment` · `app.models.equipment_code_template` · `app.models.htri_template` · `app.models.notification` · `app.models.pipe_code_template` · `app.models.pms` · `app.models.project` · `app.models.project_template_pipe_class` · `app.models.psv_standards` · `app.models.record_comment` · `app.models.report` · `app.models.sim_import` · `app.models.sim_tower` · `app.models.sim_unit_op` · `app.models.stream_symbol` · `app.models.system` · `app.models.util` · `app.models.workflow_progress` |
| `models.bedd` | `app.db.base` · `app.models.mixins` |
| `models.calc` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `models.config` | `app.db.base` |
| `models.config_domain` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `models.deliverable` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `models.equipment` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `models.equipment_code_template` | `app.db.base` · `app.models.mixins` |
| `models.htri_template` | `app.db.base` · `app.models.mixins` |
| `models.mixins` | `app.core.enums` |
| `models.notification` | `app.db.base` · `app.models.mixins` |
| `models.pipe_code_template` | `app.db.base` · `app.models.mixins` |
| `models.pms` | `app.db.base` · `app.models.mixins` |
| `models.project` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `models.project_template_pipe_class` | `app.db.base` · `app.models.mixins` |
| `models.psv_standards` | `app.db.base` |
| `models.record_comment` | `app.db.base` · `app.models.mixins` |
| `models.report` | `app.db.base` · `app.models.mixins` |
| `models.sim_import` | `app.db.base` |
| `models.sim_tower` | `app.db.base` |
| `models.sim_unit_op` | `app.db.base` |
| `models.stream_symbol` | `app.db.base` · `app.models.mixins` |
| `models.system` | `app.db.base` · `app.models.mixins` · `app.models.vector_type` |
| `models.util` | `app.db.base` · `app.models.mixins` |
| `models.workflow_progress` | `app.core.enums` · `app.db.base` · `app.models.mixins` |
| `schemas.calc_results` | `app.schemas.payload_base` |
| `schemas.common` | `app.schemas.payload_base` |
| `schemas.config` | `app.core.enums` |
| `schemas.cool_tower` | `app.schemas.edit_conflict` · `app.schemas.payload_base` |
| `schemas.cost_est` | `app.schemas.data_sheet` · `app.schemas.edit_conflict` |
| `schemas.cv` | `app.schemas.data_sheet` · `app.schemas.payload_base` |
| `schemas.data_sheet` | `app.schemas.payload_base` |
| `schemas.deliverable` | `app.core.enums` |
| `schemas.deliverable_progress` | `app.schemas.workflow_progress` |
| `schemas.deliverable_write` | `app.core.enums` |
| `schemas.equip_lib` | `app.schemas.config` |
| `schemas.equip_list` | `app.core.enums` |
| `schemas.filtration` | `app.schemas.data_sheet` · `app.schemas.edit_conflict` |
| `schemas.flare` | `app.schemas.edit_conflict` |
| `schemas.heat` | `app.schemas.payload_base` |
| `schemas.notification` | `app.core.enums` |
| `schemas.open_channel` | `app.schemas.edit_conflict` · `app.schemas.payload_base` |
| `schemas.pipe_class` | `app.core.enums` · `app.schemas.payload_base` |
| `schemas.project` | `app.core.enums` |
| `schemas.project_template` | `app.schemas.bedd` · `app.schemas.deliverable_write` |
| `schemas.property` | `app.core.property_fields` |
| `schemas.psychro` | `app.schemas.edit_conflict` |
| `schemas.records` | `app.core.enums` |
| `schemas.report` | `app.core.formats` · `app.schemas.report_style` |
| `schemas.report_builder` | `app.core.limits` |
| `schemas.report_style` | `app.core.config` |
| `schemas.restriction` | `app.schemas.data_sheet` · `app.schemas.payload_base` |
| `schemas.stream` | `app.core.enums` |
| `schemas.util` | `app.core.enums` |
| `services._compound_config_cache` | `app.core.config` · `app.models.config` |
| `services.ad_sync` | `app.core.config` · `app.core.enums` · `app.core.errors` · `app.models.project` · `app.services.audit_service` · `app.services.ldap_client` · `app.services.token_issuer` · `app.services.user_status_service` |
| `services.admin_user_service` | `app.core.enums` · `app.core.errors` · `app.models.project` · `app.services.audit_service` |
| `services.ai.arq_queue` | `app.core.config` · `app.core.task_names` |
| `services.atmosphere` | `app.models.calc` · `app.models.project` · `app.services.calc_lineage` · `app.services.pressure_unit` |
| `services.audit_service` | `app.core.enums` · `app.models.system` |
| `services.batch_c_calc_persist` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` · `app.services.cool_tower` · `app.services.cv` · `app.services.exceptions` · `app.services.pipe_net` · `app.services.restriction` · `app.services.sep_equip` |
| `services.bedd_import` | `app.schemas.bedd` · `app.services.bedd_import_rules` · `app.services.exceptions` |
| `services.bedd_import_rules` | `app.schemas.bedd` |
| `services.bedd_utility_streams` | `app.core.enums` · `app.models.project` · `app.services.atmosphere` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.stream_service` |
| `services.bedd_version_service` | `app.core.enums` · `app.db.locking` · `app.models.bedd` · `app.models.project` · `app.schemas.bedd` · `app.services.actors` · `app.services.bedd_utility_streams` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.record_submission` |
| `services.broadcaster` | `app.core.config` |
| `services.calc_entry` | `app.core.enums` · `app.models.project` · `app.services.exceptions` · `app.services.petroleum_stream` · `app.services.unreliable_stream_guard` |
| `services.calc_lineage` | `app.core.enums` · `app.models.bedd` · `app.models.calc` · `app.models.pms` · `app.models.psv_standards` · `app.models.util` · `app.services.cia_engine` · `app.services.lineage` · `app.services.lineage_extension` · `app.services.notifications` |
| `services.change_notice_service` | `app.core.enums` · `app.db.locking` · `app.models.deliverable` · `app.schemas.notification` · `app.services.audit_service` · `app.services.calc_lineage` · `app.services.deliverable_service` · `app.services.exceptions` · `app.services.notifications` · `app.services.numbering_service` · `app.services.signature_matrix_service` · `app.services.workflow_progress_writer` |
| `services.checklist_service` | `app.core.enums` · `app.models.system` · `app.schemas.checklist` · `app.services.audit_service` |
| `services.chedl_wrapper` | `app.services.chedl_provenance` · `app.services.exceptions` |
| `services.cia_engine` | `app.core.enums` · `app.models.calc` · `app.models.config_domain` · `app.models.equipment` · `app.models.equipment_code_template` · `app.models.pipe_code_template` · `app.models.system` · `app.schemas.notification` · `app.services.audit_service` · `app.services.calc_lineage` · `app.services.equip_list` · `app.services.events` · `app.services.lineage` · `app.services.notifications` · `app.services.state_machine` |
| `services.coefficient_service` | `app.core.enums` · `app.models.config_domain` · `app.services.audit_service` |
| `services.common_service` | `app.services.exceptions` |
| `services.component_name_resolver` | `app.services.alias_registry` · `app.services.component_cas` |
| `services.config_contract` | `app.services.config_state_machine` |
| `services.config_service` | `app.core.enums` · `app.models.config_domain` · `app.services.audit_service` |
| `services.config_state_machine` | `app.core.enums` · `app.models.config_domain` · `app.services.audit_service` |
| `services.conflict_resolver` | `app.core.enums` · `app.services.component_name_resolver` · `app.services.conflict_types` · `app.services.proii_parser` · `app.services.proii_rules` · `app.services.property_completion` |
| `services.cool_tower` | `app.services.cool_tower` |
| `services.cool_tower.cool_tower_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.atmosphere` · `app.services.calc_lineage` · `app.services.cool_tower` |
| `services.cool_tower.fan_power` | `app.services.exceptions` |
| `services.cool_tower.heat_aggregator` | `app.core.enums` · `app.models.calc` · `app.services.exceptions` |
| `services.cool_tower.merkel` | `app.services.chedl_wrapper` · `app.services.exceptions` · `app.services.pressure_unit` |
| `services.cool_tower.tower_curve` | `app.services.exceptions` |
| `services.cool_tower.water_balance` | `app.services.exceptions` |
| `services.cost_est` | `app.services.cost_est` |
| `services.cost_est.aace_class4` | `app.services.exceptions` |
| `services.cost_est.aace_class4_persist` | `app.models.calc` · `app.services.calc_lineage` · `app.services.exceptions` |
| `services.cost_est.cepci_adjustment` | `app.services.exceptions` |
| `services.cost_est.cost_correlation_lookup` | `app.services.exceptions` |
| `services.cost_est.cost_est_persist_service` | `app.models.calc` · `app.models.equipment` · `app.services.calc_lineage` |
| `services.cost_est.six_tenths_rule` | `app.services.exceptions` |
| `services.cost_est_persist` | `app.services.cost_est` |
| `services.cv` | `app.services.cv` |
| `services.cv.as_2360_1_1_service` | `app.services.exceptions` |
| `services.cv.cv_engine` | `app.services.cv` · `app.services.exceptions` |
| `services.cv.cv_persist` | `app.models.calc` · `app.services.calc_lineage` · `app.services.cv` · `app.services.outlet_stream` |
| `services.cv.flashing_correction` | `app.services.exceptions` |
| `services.data_lineage_query` | `app.models.system` |
| `services.deliverable.artifact_publishers` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.models.report` · `app.services.audit_service` · `app.services.equip_list` |
| `services.deliverable.issue` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.services.audit_service` · `app.services.signature_matrix_service` |
| `services.deliverable.numbering` | `app.core.errors` · `app.models.config_domain` · `app.models.deliverable` · `app.models.project` · `app.services.deliverable_service` · `app.services.numbering_service` |
| `services.deliverable.proxy` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.models.project` · `app.models.system` · `app.schemas.deliverable` · `app.schemas.notification` · `app.services.audit_service` · `app.services.deliverable_service` · `app.services.notifications` · `app.services.secondary_auth` · `app.services.workflow_progress_writer` |
| `services.deliverable.query` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.models.workflow_progress` · `app.schemas.deliverable_progress` · `app.schemas.workflow_progress` |
| `services.deliverable.sign` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.models.workflow_progress` · `app.schemas.notification` · `app.services.audit_service` · `app.services.change_notice_service` · `app.services.deliverable` · `app.services.deliverable_service` · `app.services.notifications` · `app.services.signature_matrix_service` · `app.services.workflow_progress_writer` |
| `services.deliverable_service` | `app.core.enums` · `app.core.errors` · `app.db.locking` · `app.models.deliverable` · `app.models.project` · `app.services.deliverable` · `app.services.report` |
| `services.edit_guard` | `app.core.enums` · `app.models.system` · `app.schemas.edit_conflict` · `app.services.audit_service` · `app.services.calc_lineage` |
| `services.edit_lock` | `app.core.config` · `app.services.edit_guard` |
| `services.equip_lib_service` | `app.core.enums` · `app.models.config_domain` · `app.models.equipment` · `app.schemas.equip_lib` · `app.services.audit_service` · `app.services.equip_lib_similarity` |
| `services.equip_list.issuance` | `app.core.enums` · `app.core.errors` · `app.db.locking` · `app.models.deliverable` · `app.services.deliverable_service` · `app.services.numbering_service` · `app.services.signature_matrix_service` |
| `services.equip_list.linkage` | `app.core.enums` · `app.models.equipment` · `app.schemas.notification` · `app.services.advisory_lock` · `app.services.cia_engine` · `app.services.equip_list` · `app.services.system_setting_service` |
| `services.equip_list.persist_service` | `app.models.equipment` · `app.services.equip_list` |
| `services.equip_list.publish` | `app.core.enums` · `app.core.errors` · `app.db.locking` · `app.models.equipment` · `app.models.project` · `app.models.report` · `app.schemas.equip_list` · `app.schemas.report_style` · `app.services.equip_list` · `app.services.report` |
| `services.equip_list.publish_readiness` | `app.core.enums` · `app.models.deliverable` · `app.models.equipment` · `app.models.project` · `app.services.equip_list` |
| `services.equip_list.pump_design_data` | `app.models.equipment` |
| `services.equip_list.source_modules` | `app.models.calc` |
| `services.equip_list.source_resolver` | `app.core.enums` · `app.services.equip_list` |
| `services.equip_list.sync_service` | `app.core.enums` · `app.models.equipment` · `app.services.advisory_lock` · `app.services.equip_list` |
| `services.equip_list.type_code_map` | `app.services.equip_list` |
| `services.equipment_code_import` | `app.services.equipment_code_template_service` · `app.services.equipment_code_validator` · `app.services.pipe_import` |
| `services.equipment_code_template_service` | `app.core.enums` · `app.models.config_domain` · `app.models.equipment_code_template` · `app.services.audit_service` · `app.services.cia_engine` · `app.services.config_state_machine` · `app.services.equipment_code_validator` · `app.services.exceptions` |
| `services.equipment_type_code_service` | `app.models.equipment` |
| `services.events` | `app.core.errors` · `app.models.system` |
| `services.excel_parser` | `app.services.excel_transposed_parser` · `app.services.phase_vocab` · `app.services.pressure_unit` · `app.services.property_completion` |
| `services.excel_transposed_parser` | `app.services.component_cas` · `app.services.component_name_resolver` · `app.services.composition_normalizer` · `app.services.phase_vocab` · `app.services.pressure_unit` · `app.services.property_completion` |
| `services.exceptions` | `app.core.errors` |
| `services.filtration` | `app.services.filtration` |
| `services.filtration.ergun` | `app.services.exceptions` |
| `services.filtration.filtration_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` |
| `services.filtration.ruth_constant_pressure` | `app.services.exceptions` |
| `services.filtration.ruth_constant_rate` | `app.services.exceptions` |
| `services.filtration_persist` | `app.services.filtration` |
| `services.flare` | `app.services.exceptions` · `app.services.flare` |
| `services.flare.auto_fill` | `app.models.project` · `app.services.common_service` · `app.services.exceptions` |
| `services.flare.dispersion_service` | `app.services._compound_config_cache` · `app.services.exceptions` |
| `services.flare.flare_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` |
| `services.flare.flare_tip` | `app.services.exceptions` |
| `services.flare.header_exact` | `app.services.exceptions` |
| `services.flare.header_sizing` | `app.services.exceptions` |
| `services.flare.kod_exact` | `app.services.exceptions` |
| `services.flare.kod_sizing` | `app.services.exceptions` |
| `services.flare.noise_service` | `app.services._compound_config_cache` · `app.services.exceptions` |
| `services.flare.relief_aggregator` | `app.models.calc` · `app.services.exceptions` |
| `services.flare.stack_design` | `app.services.exceptions` |
| `services.flare.stack_radiation` | `app.services.exceptions` |
| `services.flash` | `app.services.flash` |
| `services.flash.flash_persist` | `app.models.calc` · `app.models.project` · `app.services.calc_entry` · `app.services.calc_lineage` · `app.services.component_name_resolver` · `app.services.exceptions` · `app.services.flash` · `app.services.outlet_stream` · `app.services.petroleum_stream` |
| `services.flash.flash_service` | `app.services.exceptions` · `app.services.flash` |
| `services.flash.saturation_helper` | `app.services.psychro` |
| `services.flash.thermo_factory` | `app.services.exceptions` · `app.services.petroleum_stream` |
| `services.formula_engine` | `app.services.exceptions` |
| `services.formula_service` | `app.models.config_domain` · `app.services.formula_engine` |
| `services.heat.heat_calc_service` | `app.services.exceptions` |
| `services.heat.heat_data_service` | `app.models.calc` · `app.services.heat` |
| `services.heat.heat_persist` | `app.models.calc` · `app.models.project` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.heat` · `app.services.outlet_stream` |
| `services.heat.htri_excel_parser` | `app.services.exceptions` · `app.services.heat` |
| `services.heat.thermosiphon_persist_service` | `app.models.calc` · `app.services.calc_lineage` · `app.services.heat` |
| `services.heat.thermosiphon_service` | `app.services.exceptions` |
| `services.heating_value_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` · `app.services.common_service` |
| `services.import_service` | `app.models.project` · `app.models.sim_import` · `app.models.sim_tower` · `app.schemas.stream` · `app.services.atmosphere` · `app.services.conflict_resolver` · `app.services.excel_parser` · `app.services.excel_transposed_parser` · `app.services.exceptions` · `app.services.phase_vocab` · `app.services.pressure_unit` · `app.services.proii_composition` · `app.services.proii_out_import` · `app.services.proii_parser` · `app.services.property_completion` · `app.services.stream_service` |
| `services.ldap_client` | `app.core.config` · `app.core.errors` |
| `services.lineage` | `app.models.mixins` · `app.models.system` |
| `services.lineage_registry` | `app.models.calc` · `app.models.project` · `app.services.calc_lineage` |
| `services.meta_service` | `app.core.enums` · `app.schemas.stream` · `app.services.state_machine` |
| `services.notification_query_service` | `app.core.errors` · `app.models.notification` · `app.schemas.notification` |
| `services.notification_recipients` | `app.models.project` |
| `services.notifications.channel` | `app.schemas.notification` |
| `services.notifications.in_app` | `app.models.notification` · `app.schemas.notification` · `app.services.notifications` |
| `services.notifications.notify` | `app.core.enums` · `app.schemas.notification` · `app.services.broadcaster` · `app.services.notification_recipients` · `app.services.notifications` |
| `services.numbering_service` | `app.core.enums` · `app.db.locking` · `app.models.config_domain` · `app.services.audit_service` |
| `services.open_channel` | `app.services.open_channel` |
| `services.open_channel.critical` | `app.services.exceptions` |
| `services.open_channel.jump` | `app.services.exceptions` |
| `services.open_channel.manning` | `app.services.exceptions` |
| `services.open_channel.open_channel_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` |
| `services.open_channel.section` | `app.services.exceptions` |
| `services.open_channel_persist` | `app.services.open_channel` |
| `services.outlet_stream` | `app.core.enums` · `app.models.project` · `app.services.atmosphere` · `app.services.exceptions` |
| `services.petroleum_service` | `app.services.exceptions` |
| `services.petroleum_stream` | `app.services.exceptions` · `app.services.petroleum_service` |
| `services.phase_vocab` | `app.core.enums` |
| `services.pipe` | `app.services.pipe` |
| `services.pipe._line_sizing` | `app.services.pipe` |
| `services.pipe._line_sizing.line_sizing` | `app.services.pipe` |
| `services.pipe._line_sizing.tables` | `app.services.pipe` |
| `services.pipe.eaton_cunliffe_service` | `app.services.exceptions` |
| `services.pipe.holdup_correlation` | `app.services.exceptions` |
| `services.pipe.pipe_calc_persist` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.pipe` |
| `services.pipe.pipe_chain_persist` | `app.models.calc` · `app.models.project` · `app.services.atmosphere` · `app.services.calc_lineage` · `app.services.outlet_stream` · `app.services.pipe` · `app.services.pipe_class_service` · `app.services.pipe_size_format` · `app.services.pressure_unit` |
| `services.pipe.pipe_chain_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pipe.pipe_selection_service` | `app.services.pipe` |
| `services.pipe.pressure_drop_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pipe.sizing_service` | `app.services.exceptions` |
| `services.pipe.two_phase_erosion` | `app.services.exceptions` |
| `services.pipe.two_phase_persist` | `app.models.calc` · `app.services.pipe` |
| `services.pipe.two_phase_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pipe.two_phase_sizing` | `app.services.exceptions` · `app.services.pipe` |
| `services.pipe.wall_thickness_service` | `app.services.common_service` · `app.services.exceptions` |
| `services.pipe_class_import_service` | `app.models.config_domain` · `app.services.exceptions` · `app.services.pipe_class_validator` |
| `services.pipe_class_service` | `app.core.enums` · `app.models.calc` · `app.models.config_domain` · `app.schemas.pipe_class` · `app.services.audit_service` · `app.services.config_state_machine` · `app.services.exceptions` |
| `services.pipe_class_validator` | `app.models.calc` · `app.models.config_domain` |
| `services.pipe_code_generator` | `app.models.calc` · `app.models.config_domain` · `app.models.pipe_code_template` · `app.models.project` · `app.services.exceptions` · `app.services.pipe_size_format` · `app.services.stream_symbol_service` |
| `services.pipe_code_template_service` | `app.core.enums` · `app.models.config_domain` · `app.models.pipe_code_template` · `app.services.audit_service` · `app.services.cia_engine` · `app.services.config_state_machine` · `app.services.exceptions` |
| `services.pipe_import` | `app.models.stream_symbol` · `app.services.exceptions` · `app.services.pipe_code_template_service` · `app.services.pipe_code_validator` · `app.services.stream_symbol_service` |
| `services.pipe_net` | `app.services.pipe_net` |
| `services.pipe_net.pipe_net_persist` | `app.models.calc` · `app.models.project` · `app.services.calc_lineage` · `app.services.outlet_stream` · `app.services.pipe_net` |
| `services.pipe_net.solver_service` | `app.services.exceptions` · `app.services.pipe` · `app.services.pipe_net` |
| `services.pipe_net.surge_pressure` | `app.services._compound_config_cache` · `app.services.exceptions` |
| `services.pipe_net.topology_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pms_doc_parser` | `app.schemas.pms` · `app.services.exceptions` |
| `services.pms_index` | `app.schemas.pms` |
| `services.pms_service` | `app.core.enums` · `app.models.pms` · `app.models.project` · `app.schemas.pms` · `app.services.calc_lineage` · `app.services.exceptions` |
| `services.proii_composition` | `app.services.component_cas` · `app.services.composition_normalizer` · `app.services.proii_parser` |
| `services.proii_out_import` | `app.services.component_cas` · `app.services.component_name_resolver` · `app.services.composition_normalizer` · `app.services.proii_parser` · `app.services.property_completion` |
| `services.proii_parser` | `app.services.alias_registry` |
| `services.proii_refstream_tray_sizing_parser` | `app.services.proii_assay_d86_parser` |
| `services.proii_rules` | `app.services.conflict_types` · `app.services.proii_parser` |
| `services.proii_tbp_lightend_parser` | `app.services.proii_assay_d86_parser` |
| `services.proii_tray_compositions_parser` | `app.services.proii_tray_compositions_poc` |
| `services.project_template_service` | `app.core.enums` · `app.models.config_domain` · `app.models.deliverable` · `app.models.pipe_code_template` · `app.models.project` · `app.models.project_template_pipe_class` · `app.models.system` · `app.schemas.bedd` · `app.schemas.project_template` · `app.services.actors` · `app.services.audit_service` · `app.services.config_state_machine` · `app.services.exceptions` · `app.services.signature_matrix_service` |
| `services.property_auto_complete` | `app.core.property_fields` · `app.services.common_service` · `app.services.exceptions` |
| `services.property_completion` | `app.services.common_service` · `app.services.exceptions` |
| `services.psv` | `app.services.psv` |
| `services.psv.api2000_emergency_service` | `app.services.exceptions` · `app.services.psv` · `app.services.vessel` |
| `services.psv.api2000_normal_venting_service` | `app.services.exceptions` |
| `services.psv.as1210_as1797_service` | `app.services.exceptions` |
| `services.psv.as1210_overpressure_service` | `app.services._compound_config_cache` · `app.services.exceptions` · `app.services.vessel` |
| `services.psv.bellows_compat` | `app.services.exceptions` · `app.services.psv` |
| `services.psv.breathing_valve_service` | `app.services.exceptions` · `app.services.psv` |
| `services.psv.cdtp` | `app.services.exceptions` |
| `services.psv.fire_case_service` | `app.services.exceptions` |
| `services.psv.hg20570_cases_service` | `app.services.psv` |
| `services.psv.kb_service` | `app.services.psv` |
| `services.psv.line_pressure_drop` | `app.services.exceptions` · `app.services.pipe` · `app.services.psv` |
| `services.psv.orifice_flange` | `app.services.psv` |
| `services.psv.orifice_service` | `app.services.exceptions` |
| `services.psv.other_cases_service` | `app.services.exceptions` |
| `services.psv.psv_calc_persist` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.psv` |
| `services.psv.psv_persist` | `app.models.calc` · `app.models.project` · `app.models.psv_standards` · `app.services.calc_entry` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.outlet_stream` · `app.services.psv` |
| `services.psv.relief_aggregator_service` | `app.services.exceptions` |
| `services.psv.relief_area_service` | `app.services.exceptions` |
| `services.psv.two_point_omega` | `app.services.exceptions` · `app.services.psv` |
| `services.psv.valve_validation` | `app.services.exceptions` · `app.services.psv` |
| `services.psychro` | `app.services.psychro` |
| `services.psychro._glycol_dehydration` | `app.services.psychro` |
| `services.psychro._glycol_dehydration.dewpoint` | `app.services.psychro` |
| `services.psychro.glycol_dehydration_service` | `app.services.exceptions` · `app.services.psychro` |
| `services.psychro.hydrate_inhibition_service` | `app.schemas.psychro` · `app.services._compound_config_cache` · `app.services.exceptions` |
| `services.psychro.natural_gas_water_content_service` | `app.services.exceptions` |
| `services.psychro.psychro_persist_service` | `app.core.enums` · `app.models.calc` · `app.services.atmosphere` · `app.services.calc_lineage` · `app.services.psychro` |
| `services.psychro.saturation_water_content_service` | `app.services.exceptions` |
| `services.pump` | `app.services.pump` |
| `services.pump.curve_service` | `app.services.exceptions` |
| `services.pump.npsha_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pump.pump_chain_persist` | `app.core.enums` · `app.models.calc` · `app.models.project` · `app.services.calc_lineage` · `app.services.outlet_stream` · `app.services.pump` |
| `services.pump.pump_chain_service` | `app.services.exceptions` · `app.services.pipe` · `app.services.pump` |
| `services.pump.pump_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.pump.pump_sizing_service` | `app.services.exceptions` · `app.services.pump` |
| `services.pump.pump_system_service` | `app.services.exceptions` · `app.services.pipe` |
| `services.rbac_audit` | `app.core.db_guard` · `app.core.security` · `app.db.session` · `app.services._sliding_window_rate_limit` · `app.services.audit_service` |
| `services.record_cancellation_service` | `app.core.enums` · `app.services.audit_service` · `app.services.deliverable_service` · `app.services.exceptions` |
| `services.record_capabilities` | `app.models.mixins` · `app.services.calc_lineage` |
| `services.record_snapshot_codec` | `app.models.mixins` |
| `services.record_submission` | `app.core.enums` · `app.services.exceptions` · `app.services.signature_matrix_service` · `app.services.state_machine` |
| `services.report.arq_queue` | `app.core.config` · `app.core.task_names` · `app.services.exceptions` |
| `services.report.builder_service` | `app.models.report` · `app.services.exceptions` · `app.services.report` · `app.services.user_project_service` |
| `services.report.collector` | `app.services.exceptions` |
| `services.report.datasource_registry` | `app.db.base` · `app.services.exceptions` |
| `services.report.definition_service` | `app.core.acl` · `app.core.config` · `app.core.enums` · `app.core.limits` · `app.models.project` · `app.models.report` · `app.schemas.notification` · `app.services.exceptions` · `app.services.notifications` · `app.services.report` · `app.services.user_project_service` |
| `services.report.detail_level` | `app.services.exceptions` · `app.services.report` |
| `services.report.paths` | `app.core.config` · `app.services.exceptions` |
| `services.report.query_engine` | `app.db.base` · `app.services.exceptions` · `app.services.report` |
| `services.report.renderer_docx` | `app.services.report` |
| `services.report.renderer_pdf` | `app.core.config` · `app.services.exceptions` · `app.services.report` |
| `services.report.renderer_xlsx` | `app.services.report` |
| `services.report.report_service` | `app.core.config` · `app.models.report` · `app.services.audit_service` · `app.services.exceptions` · `app.services.report` |
| `services.report.style` | `app.schemas.report_style` · `app.services.report` |
| `services.report.style_service` | `app.core.enums` · `app.models.report` · `app.services.audit_service` · `app.services.report` · `app.services.user_project_service` |
| `services.report.watermark` | `app.core.config` · `app.core.formats` · `app.services.exceptions` · `app.services.report` |
| `services.report_service` | `app.models.config_domain` |
| `services.restriction` | `app.services.restriction` |
| `services.restriction.drain_orifice_service` | `app.services._compound_config_cache` · `app.services.exceptions` |
| `services.restriction.restriction_engine` | `app.services.flash` |
| `services.restriction.restriction_persist` | `app.core.enums` · `app.models.calc` · `app.services.calc_lineage` · `app.services.outlet_stream` · `app.services.restriction` |
| `services.reversal_approval_service` | `app.core.enums` · `app.models.deliverable` · `app.services.audit_service` · `app.services.deliverable_service` · `app.services.exceptions` · `app.services.record_snapshot_codec` |
| `services.secondary_auth` | `app.core.enums` · `app.core.errors` · `app.services.audit_service` |
| `services.sep_equip` | `app.services.sep_equip` |
| `services.sep_equip.cyclone_service` | `app.services.exceptions` |
| `services.sep_equip.gravity_separator_service` | `app.services.exceptions` |
| `services.sep_equip.mist_eliminator_service` | `app.services.exceptions` |
| `services.sep_equip.sep_equip_persist` | `app.models.calc` · `app.models.project` · `app.services.calc_entry` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.outlet_stream` · `app.services.sep_equip` |
| `services.sep_equip.three_phase_separator_service` | `app.services.exceptions` · `app.services.vessel` |
| `services.signature_matrix_service` | `app.core.enums` · `app.models.deliverable` · `app.services.exceptions` |
| `services.state_machine` | `app.core.enums` · `app.core.metrics` · `app.models.deliverable` · `app.models.mixins` · `app.services.audit_service` · `app.services.calc_lineage` · `app.services.cia_engine` · `app.services.lineage` · `app.services.record_snapshot_codec` |
| `services.stream_batch_service` | `app.core.enums` · `app.core.errors` · `app.models.project` · `app.schemas.stream_batch` · `app.services.audit_service` · `app.services.stream_service` · `app.services.system_setting_service` · `app.services.user_project_service` |
| `services.stream_review_log_service` | `app.core.enums` · `app.models.system` · `app.schemas.stream_review_log` |
| `services.stream_service` | `app.core.enums` · `app.db.locking` · `app.models.calc` · `app.models.project` · `app.schemas.stream` · `app.services.atmosphere` · `app.services.audit_service` · `app.services.component_name_resolver` · `app.services.conflict_resolver` · `app.services.exceptions` · `app.services.pressure_unit` · `app.services.property_completion` · `app.services.state_machine` |
| `services.stream_symbol_service` | `app.core.enums` · `app.models.config_domain` · `app.models.stream_symbol` · `app.services.audit_service` · `app.services.config_state_machine` · `app.services.exceptions` |
| `services.supplier.actual_data_service` | `app.core.enums` · `app.core.errors` · `app.models.equipment` |
| `services.supplier.confirmation_service` | `app.core.enums` · `app.core.errors` · `app.services.events` · `app.services.supplier` |
| `services.supplier.deviation_report` | `app.services.supplier` |
| `services.system_setting_service` | `app.core.enums` · `app.core.errors` · `app.models.system` · `app.services.audit_service` |
| `services.template_service` | `app.core.enums` · `app.models.config_domain` · `app.models.htri_template` · `app.services.audit_service` · `app.services.exceptions` |
| `services.todo_service` | `app.core.enums` · `app.models.deliverable` · `app.models.project` · `app.models.workflow_progress` · `app.services.exceptions` · `app.services.signature_matrix_service` |
| `services.toe_conversion_service` | `app.models.config_domain` · `app.services.exceptions` |
| `services.token_issuer` | `app.core.enums` · `app.core.errors` · `app.core.security` · `app.models.project` · `app.services.audit_service` · `app.services.user_status_service` |
| `services.ui_schema_service` | `app.schemas.bedd` · `app.services.unit_conversion` |
| `services.unreliable_stream_guard` | `app.models.project` · `app.services.exceptions` |
| `services.user_project_service` | `app.core.enums` · `app.core.errors` · `app.models.project` |
| `services.user_status_service` | `app.core.enums` · `app.models.project` |
| `services.util.persist_service` | `app.models.util` · `app.services.util` |
| `services.util.source_aggregator` | `app.models.calc` · `app.services.util` |
| `services.util.summary_service` | `app.models.util` · `app.services.toe_conversion_service` · `app.services.util` |
| `services.util.utility_energy_summary_service` | `app.core.enums` · `app.core.errors` · `app.models.config` · `app.models.project` · `app.models.util` · `app.services._async_ttl_cache` |
| `services.vessel` | `app.services.vessel` |
| `services.vessel.two_phase_separator_sizing_service` | `app.services.exceptions` · `app.services.vessel` |
| `services.vessel.vertical_two_phase_separator_service` | `app.services.exceptions` |
| `services.vessel.vessel_persist` | `app.models.calc` · `app.models.project` · `app.services.calc_entry` · `app.services.calc_lineage` · `app.services.exceptions` · `app.services.outlet_stream` · `app.services.vessel` |
| `services.vessel.vessel_service` | `app.services.exceptions` |
| `services.workflow_progress_service` | `app.core.enums` · `app.core.errors` · `app.models.deliverable` · `app.models.workflow_progress` |
| `services.workflow_progress_writer` | `app.core.enums` · `app.models.workflow_progress` |
| `services.workspace_service` | `app.core.enums` · `app.core.errors` · `app.models.project` · `app.services.audit_service` · `app.services.exceptions` · `app.services.user_project_service` |
| `workers.ad_sync_tasks` | `app.services.ad_sync` |
| `workers.ai_audit_tasks` | `app.models.system` · `app.workers.worker` |
| `workers.cia_tasks` | `app.db.session` · `app.schemas.notification` · `app.services.advisory_lock` · `app.services.cia_engine` · `app.services.equip_list` · `app.services.notifications` |
| `workers.edit_guard_tasks` | `app.services.edit_guard` |
| `workers.notification_tasks` | `app.models.notification` |
| `workers.report_builder_tasks` | `app.core.enums` · `app.models.report` · `app.services.audit_service` · `app.services.report` · `app.workers.worker` |
| `workers.report_tasks` | `app.core.enums` · `app.models.report` · `app.services.audit_service` · `app.services.report` · `app.workers.worker` |
| `workers.worker` | `app.core.config` · `app.db.session` · `app.workers.ad_sync_tasks` · `app.workers.ai_audit_tasks` · `app.workers.cia_tasks` · `app.workers.edit_guard_tasks` · `app.workers.notification_tasks` · `app.workers.report_builder_tasks` · `app.workers.report_tasks` · `app.workers.workspace_tasks` |
| `workers.workspace_tasks` | `app.services.workspace_service` |

## 三、再生成

```bash
cd pcs-backend
uv run python scripts/gen_module_dependencies.py          # 重写本文件
uv run python scripts/gen_module_dependencies.py --check  # 只查漂移（CI）
```
