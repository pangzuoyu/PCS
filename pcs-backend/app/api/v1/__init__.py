from fastapi import APIRouter

from app.api.v1.admin_users import router as admin_users_router  # P9A-ADM-001/002
from app.api.v1.ai import router as ai_router  # P10-A · SPEC §3.1.2 AI 预留（5 端点，一律 501）
from app.api.v1.audit import router as audit_router  # F-P2-009 Sprint 3 / Issue 7
from app.api.v1.auth import router as auth_router
from app.api.v1.batch_c_calc import router as batch_c_calc_router  # 批 C · 其余五模块 19 端点
from app.api.v1.bedd import router as bedd_router  # P10-H · T2（TODO-195）BEDD 文档
from app.api.v1.change_impact import router as change_impact_router
from app.api.v1.checklist import router as checklist_router
from app.api.v1.common import router as common_router
from app.api.v1.config import router as config_router
from app.api.v1.cool_tower import router as cool_tower_router  # P6-2 Task 25
from app.api.v1.cost_est import router as cost_est_router  # P6-3 Task 36
from app.api.v1.cost_est_aace import router as cost_est_aace_router  # AACE Class 4
from app.api.v1.cv import router as cv_router  # P6-1 Task 10
from app.api.v1.deliverables import router as deliverables_router  # P1-7+ D 模块
from app.api.v1.equip_lib import router as equip_lib_router
from app.api.v1.equipment_codes import router as equipment_codes_router
from app.api.v1.equip_list import router as equip_list_router  # P7-Sprint 1 S1-4b
from app.api.v1.filtration import router as filtration_router  # P6-3 Task 34
from app.api.v1.flare import router as flare_router  # P6-2 Task 20
from app.api.v1.flash import router as flash_router
from app.api.v1.health import router as health_router
from app.api.v1.heat import router as heat_router  # P5-4-5
from app.api.v1.imports import router as imports_router
from app.api.v1.lineage import router as lineage_router
from app.api.v1.locks import router as locks_router  # P9A-4 D1 · ADR-0048 §①⑤
from app.api.v1.meta import router as meta_router
from app.api.v1.notifications import router as notifications_router  # P9A-NOT-001/005
from app.api.v1.open_channel import router as open_channel_router  # P6-3 Task 32
from app.api.v1.pipe import router as pipe_router
from app.api.v1.pipe_calc import router as pipe_calc_router
from app.api.v1.pipe_classes import router as pipe_classes_router
from app.api.v1.pipe_codes import router as pipe_codes_router
from app.api.v1.pipe_line_list import router as pipe_line_list_router  # P10-C · T2（TODO-159）
from app.api.v1.pipe_net import router as pipe_net_router
from app.api.v1.petroleum import router as petroleum_router  # 石油馏分物性/虚拟组分切割
from app.api.v1.pms import router as pms_router  # P10-H · T2（TODO-195）PMS 材料规格
from app.api.v1.project_templates import router as project_templates_router  # P10-K · W-3 项目模板
from app.api.v1.projects import router as projects_router  # GB 30251 §6.1.5 口径判据
from app.api.v1.psv import router as psv_router  # P5-3-6
from app.api.v1.psv_standard_profiles import router as psv_standard_profiles_router  # P5-3-6
from app.api.v1.psychro import router as psychro_router  # P6-2 Task 26
from app.api.v1.pump import router as pump_router
from app.api.v1.record_edits import router as record_edits_router  # TODO-066 编辑审计读
from app.api.v1.records import router as records_router
from app.api.v1.records_actions import router as records_actions_router
from app.api.v1.report import router as report_router
from app.api.v1.report_builder import router as report_builder_router
from app.api.v1.restriction import router as restriction_router  # P6-1 Task 14
from app.api.v1.sep_equip import router as sep_equip_router  # P5-2-4
from app.api.v1.signature_matrices import router as signature_matrices_router  # TODO-070 矩阵管理面
from app.api.v1.sim_imports_query import project_router as sim_imports_query_router
from app.api.v1.sim_imports_query import router as sim_imports_query_root_router
from app.api.v1.status import router as status_router
from app.api.v1.stream_batch import router as stream_batch_router  # P9B-3b 批量提交校对
from app.api.v1.stream_symbols import router as stream_symbols_router
from app.api.v1.streams import router as streams_router
from app.api.v1.supplier import router as supplier_router  # P7-Sprint 4 S4-1
from app.api.v1.system_settings import router as system_settings_router  # P9B-3 §7.20.1
from app.api.v1.thermosiphon import router as thermosiphon_router  # P5-0-1b T1
from app.api.v1.user_projects import router as user_projects_router  # P7-7+ BLOCKER-3
from app.api.v1.util import router as util_router  # P7-Sprint 1 S1-5b
from app.api.v1.vessel import router as vessel_router  # P5-1-4
from app.api.v1.workflow_progress import router as workflow_progress_router
from app.api.v1.workspaces import router as workspaces_router
from app.api.v1.ws import router as notifications_ws_router  # P9A-NOT-006 / ADR-0049 §⑤

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
# P10-C · T1b：`/status`（**状态页的数据源** · 恒 200 · 不复用 /health）
api_router.include_router(status_router)
api_router.include_router(ai_router)  # P10-A：AI 预留（5 端点，一律 501）
api_router.include_router(auth_router)
api_router.include_router(admin_users_router)  # P9A：全环境挂载（见 admin_users.py 顶注）
api_router.include_router(workspaces_router)
api_router.include_router(checklist_router)
api_router.include_router(records_router)
api_router.include_router(records_actions_router)
api_router.include_router(record_edits_router)  # TODO-066 编辑审计读
api_router.include_router(workflow_progress_router)
api_router.include_router(lineage_router)
api_router.include_router(meta_router)
api_router.include_router(notifications_router)
api_router.include_router(locks_router)  # P9A-4 D1
api_router.include_router(notifications_ws_router)
api_router.include_router(change_impact_router)
api_router.include_router(config_router)
api_router.include_router(pipe_classes_router)
api_router.include_router(pipe_router)
api_router.include_router(pipe_calc_router)  # 批 B · 管道扩展计算 36 端点
api_router.include_router(batch_c_calc_router)  # 批 C · 浪涌/三相/AS2360/HEM/塔曲线 19 端点
api_router.include_router(pipe_net_router)
api_router.include_router(pump_router)
api_router.include_router(stream_symbols_router)
api_router.include_router(streams_router)
api_router.include_router(stream_batch_router)  # P9B-3b 批量提交校对
api_router.include_router(equip_lib_router)
api_router.include_router(equip_list_router)  # P7-Sprint 1 S1-4b
api_router.include_router(flash_router)
api_router.include_router(flare_router)  # P6-2 Task 20
api_router.include_router(cool_tower_router)  # P6-2 Task 25
api_router.include_router(psychro_router)  # P6-2 Task 26
api_router.include_router(vessel_router)  # P5-1-4
api_router.include_router(sep_equip_router)  # P5-2-4
api_router.include_router(psv_router)  # P5-3-6
api_router.include_router(psv_standard_profiles_router)  # P5-3-6
api_router.include_router(heat_router)  # P5-4-5
api_router.include_router(cv_router)  # P6-1 Task 10
api_router.include_router(restriction_router)  # P6-1 Task 14
api_router.include_router(thermosiphon_router)  # P5-0-1b T1
api_router.include_router(util_router)  # P7-Sprint 1 S1-5b
api_router.include_router(projects_router)  # product_category (GB 30251 §6.1.5)
api_router.include_router(project_templates_router)  # P10-K · W-3 项目模板 / 应用模板
api_router.include_router(pipe_line_list_router)  # P10-C · T2（TODO-159）管道一览表
api_router.include_router(pms_router)  # P10-H · T2（TODO-195）PMS 材料规格
api_router.include_router(bedd_router)  # P10-H · T2（TODO-195）BEDD 文档
api_router.include_router(user_projects_router)  # P7-7+ BLOCKER-3 admin
api_router.include_router(deliverables_router)  # P1-7+ D 模块读面（P8 REPORT 依赖）
api_router.include_router(signature_matrices_router)  # TODO-070 签署矩阵管理面
api_router.include_router(supplier_router)  # S4-1 供应商实测值录入
api_router.include_router(system_settings_router)  # P9B-3 §7.20.1 系统参数
api_router.include_router(open_channel_router)  # P6-3 Task 32
api_router.include_router(filtration_router)  # P6-3 Task 34
api_router.include_router(cost_est_router)  # P6-3 Task 36
api_router.include_router(cost_est_aace_router)  # AACE Class 4 全投资估算 + 风险分析
api_router.include_router(pipe_codes_router)
api_router.include_router(equipment_codes_router)
api_router.include_router(report_router)
api_router.include_router(report_builder_router)
api_router.include_router(common_router)
api_router.include_router(petroleum_router)  # 石油馏分物性/虚拟组分切割
api_router.include_router(imports_router)
api_router.include_router(sim_imports_query_router)
api_router.include_router(sim_imports_query_root_router)
api_router.include_router(audit_router)  # F-P2-009 Sprint 3