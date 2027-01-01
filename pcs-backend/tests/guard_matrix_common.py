"""守卫矩阵的**共用件**（S1 · request-pid 与 S2 · record-scoped 共用）。

## ⚠️ 为什么单独成模块（而不是塞进 S1 的测试文件里）

S2 的测试文件要引用「S1 算出来的**剩余**端点」，
而 S1 的测试文件要引用「S2 **已经覆盖掉**的端点」
⇒ ⇒ ⇒ 两边都 import 对方 ⇒ ⇒ ⇒ **import 环**
⇒ ⇒ ⇒ pytest 的收集顺序决定谁先拿到**半成品**模块
⇒ ⇒ ⇒ ⇒ **偶发失败**（而且难查）。

⇒ ⇒ ⇒ 所以「**共用的数据**」放这里 ⇒ ⇒ ⇒ 两边都只 import 这**一个方向**。

## ⚠️ 为什么 S2 需要**真的造记录种子**（bug-2198）

S1 的两条断言是「**无权 ⇒ 404**」+「**有权 ⇒ 非 404**」。
⇒ ⇒ ⇒ 但对**记录级**端点（项目从**记录**反查）⇒ ⇒ ⇒
守卫抛的 404 与端点自己抛的「记录不存在」404 **逐字同形**
⇒ ⇒ ⇒ 只看状态码**分不出**「被守卫拒绝」与「记录不存在」
⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ **测了等于没测**。

⇒ ⇒ ⇒ S2 的做法：**记录必须真的存在**
⇒ ⇒ ⇒ 无权 ⇒ 404 ⇒ ⇒ ⇒ 此时 404 **只能**来自守卫（记录明明在）
⇒ ⇒ ⇒ 有权 ⇒ 非 404 ⇒ ⇒ ⇒ 断言**才有牙**。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from tests.guard_matrix_s2e_specs import S2E_SPECS
from tests.guard_matrix_s2g_specs import S2G_SPECS
from tests.guard_matrix_s2h_specs import S2H_SPECS
from tests.guard_matrix_s2i_specs import S2I_SPECS
from tests.guard_matrix_s2m_specs import S2M_SPECS
from tests.guard_matrix_s2n_specs import S2N_SPECS
from tests.guard_matrix_s2o_specs import S2O_SPECS
from tests.guard_matrix_s2p_specs import S2P_SPECS
from tests.guard_matrix_s2q_specs import S2Q_SPECS
from tests.guard_matrix_spec import (
    ROLE_CANDIDATES,
    S2AuxSeed,
    S2Spec,
    build_body,
    build_url,
    seed_aux_row,
    seed_project_workspace,
    token_subject,
    user_id_of,
)

__all__ = [
    "ROLE_CANDIDATES",
    "S2AuxSeed",
    "S2Spec",
    "build_body",
    "build_url",
    "seed_aux_row",
    "seed_project_workspace",
    "token_subject",
    "user_id_of",
]


# ---------------------------------------------------------------------------
# S2 种子规格（**数据** ⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`）
# ---------------------------------------------------------------------------


def _specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **结果表族**（6 族 × GET/PATCH/DELETE = 18）+ `util` 1 条 = **19**。

    ⚠️ 全部是「**记录级**」⇒ ⇒ ⇒ 项目从**记录行**反查
    ⇒ ⇒ ⇒ 必须**造真的记录种子** ⇒ ⇒ ⇒ 否则 404 分不清来源。

    ⚠️ 本函数是**数据**（不是断言）⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`
    ⇒ ⇒ ⇒ 而 `S2_COVERED`（S1 台账要减掉的那份）由本表**派生** ⇒ ⇒ ⇒ 不会漂。
    """
    from app.models.calc import (
        CoolingTowerResult,
        CostEstResult,
        FiltrationResult,
        FlareSystemResult,
        OpenChannelResult,
        PsychroResult,
    )
    from app.models.util import UtilResults

    out: list[S2Spec] = []

    def add(
        prefix: str,
        model: Any,
        pk: str,
        param: str,
        fields: dict[str, Any],
        body: dict[str, Any] | None = None,
        workspace: bool = True,
    ) -> None:
        for method in ("GET", "PATCH", "DELETE"):
            out.append(
                S2Spec(
                    method=method,
                    path=f"{prefix}/{{{param}}}",
                    param=param,
                    model=model,
                    pk_attr=pk,
                    fields=dict(fields),
                    body=body,
                    workspace=workspace,
                )
            )

    add(
        "/cool-tower/results",
        CoolingTowerResult,
        "cooling_tower_id",
        "record_id",
        {"calc_type": "DESIGN", "tag_number": "CT-S2-001"},
        body={"tower_type": "DRY"},
    )
    add(
        "/psychro/results",
        PsychroResult,
        "psychro_id",
        "record_id",
        {"calc_type": "COOLING_COIL", "tag_number": "PSY-S2-001"},
        body={"humidity_ratio_kg_kg": 0.01},
    )
    add(
        "/flare/results",
        FlareSystemResult,
        "flare_id",
        "record_id",
        {"calc_type": "HEADER", "tag_number": "FL-S2-001"},
        body={"header_diameter_mm": 100.0},
    )
    add(
        "/filtration/results",
        FiltrationResult,
        "filter_id",
        "result_id",
        {
            "filter_type": "MULTIMEDIA",
            "media_type": "SAND",
            "area": 1.0,
            "cycle_time": 1.0,
            "pressure_drop": 1.0,
            "tag_number": "FLT-S2-001",
        },
        body={"area": 2.0},
    )
    add(
        "/open-channel/results",
        OpenChannelResult,
        "open_channel_id",
        "result_id",
        {
            "channel_type": "RECT",
            "cross_section_json": {},
            "flow_rate": 1.0,
            "depth": 1.0,
            "velocity": 1.0,
            "slope": 0.001,
            "tag_number": "OC-S2-001",
        },
        body={"depth": 2.0},
    )
    add(
        "/cost-est/results",
        CostEstResult,
        "cost_est_id",
        "result_id",
        {
            "equipment_id": uuid.uuid4(),
            "estimated_cost": 1000.0,
            "cost_index_year": 2024,
            # ⚠️ `CostEstResult.created_at` **可空且无默认** ⇒ 必须显式给
            # ⇒ ⇒ ⇒ 否则响应模型校验 500（`created_at` 是**必填**字段）。
            "created_at": datetime.now(UTC),
        },
        body={"estimated_cost": 2000.0},
        workspace=False,
    )
    # ⚠️ `UtilResults` **没有** workspace/project 之外的必填列
    out.append(
        S2Spec(
            method="GET",
            path="/util/results/{util_result_id}",
            param="util_result_id",
            model=UtilResults,
            pk_attr="util_result_id",
            fields={"consumption_json": {}},
        )
    )
    return out


#: `PipingResult` 的**必填业务列**（21 个 ⇒ 少一个 ⇒ SQLite NOT NULL 直接炸）。
#:
#: ⚠️ **照抄** `tests/api/v1/test_change_impact_confirm.py::_make_pipe`
#: ⇒ ⇒ ⇒ 同一族表的必填列**只此一份** ⇒ ⇒ ⇒ 改列要改两处（已知债）。
PIPING_FIELDS: dict[str, Any] = {
    "seq_no": 1,
    "line_no": "P-S2-001",
    "line_size": '2"',
    "material_class": "A1",
    "fluid_code": "W",
    "fluid_name": "Water",
    "fluid_phase": "L",
    "fluid_category": "NORMAL",
    "source_pid": "P&ID-S2",
    "line_from": "V-100",
    "line_to": "V-200",
    "norm_oper_press": 1.0,
    "max_oper_press": 1.5,
    "norm_oper_temp": 40.0,
    "max_oper_temp": 80.0,
    "design_press": 2.0,
    "design_temp": 100.0,
    "piping_category": "GC3",
    "pressure_test_medium": "WATER",
    "pressure_test_press": 3.0,
    "check_class": "III",
}


def _record_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`records/{module}/{record_id}/*` 族**（13 个）+ `/edits`（1 个）。

    ⚠️ **为什么这一族特别值**：14 个端点**共用一个**守卫入口
    （`records_actions.load_record` ⇒ ⇒ `check_record_access_or_404`）
    ⇒ ⇒ ⇒ 一条种子（`PipingResult` 行）⇒ ⇒ ⇒ 14 条断言。

    ⚠️ **`{module}` 取的是 `RECORD_TYPE_REGISTRY` 的**类名**
    ⇒ ⇒ ⇒ 这里用 `PipingResult`（**唯一**同时带 9 态列与 `project_id` 的族）。
    """
    from app.models.calc import PipingResult

    out: list[S2Spec] = []

    def add(
        method: str,
        suffix: str,
        body: dict[str, Any] | None = None,
        **extra: Any,
    ) -> None:
        out.append(
            S2Spec(
                method=method,
                path=f"/records/{{module}}/{{record_id}}/{suffix}",
                param="record_id",
                model=PipingResult,
                pk_attr="pipe_id",
                fields=dict(PIPING_FIELDS),
                body=body,
                fixed_params={"module": "PipingResult"},
                # ⚠️ `load_record` 用 `not_found_code="RECORD_NOT_FOUND"`
                # ⇒ ⇒ ⇒ 守卫 404 的码**固定** ⇒ ⇒ ⇒ 断言可以断到「码」这一层
                # ⇒ ⇒ ⇒ ⇒ 业务自己抛的 404（`CHANGE_NOTICE_NOT_FOUND` 等）
                # ⇒ ⇒ ⇒ ⇒ **混不进来** ⇒ ⇒ ⇒ 断言有牙。
                guard_code="RECORD_NOT_FOUND",
                **extra,
            )
        )

    add("POST", "obsolete", {"reason": "s2-obsolete"})
    add("POST", "request-reversal", {"reason": "s2-reversal"})
    add("POST", "reversal-decision", {"decision": "APPROVE", "reason": "s2-decision"})
    add("POST", "submit-approval", {})
    add("POST", "approval-step", {"decision": "PASS", "reason": "s2-step"})
    add("POST", "abandon-change", {"reason": "s2-abandon"})
    add("POST", "comments", {"body": "s2-comment"})
    add("GET", "comments")
    add("POST", "initiate-change", {"reason": "s2-initiate"})
    add("POST", "apply-change", {"reason": "s2-apply"})
    add("GET", "change-notice")
    add(
        "POST",
        "change-notice",
        {"change_type": "DATA_CORRECTION", "reason": "s2-notice", "triggered_by": "MANUAL"},
    )
    add("POST", "change-notice/cancel", {"reason": "s2-cancel"})
    # ⚠️ `/edits` 在**另一个模块**（`record_edits.py`）⇒ ⇒ ⇒ 跨模块 import
    # ⇒ ⇒ ⇒ 审计工具原先**看不见**它的守卫（批 S2 修掉的第四条盲区）。
    out.append(
        S2Spec(
            method="GET",
            path="/records/{module}/{record_id}/edits",
            param="record_id",
            model=PipingResult,
            pk_attr="pipe_id",
            fields=dict(PIPING_FIELDS),
            fixed_params={"module": "PipingResult"},
            guard_code="RECORD_NOT_FOUND",
        )
    )
    return out


def _piping_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`records/piping` 族**（6 个端点）。

    ⚠️ **这一族的守卫在「工作区」上**（不是记录上）：
    `require_workspace_access_or_404(session, workspace=ws, …)`
    ⇒ ⇒ ⇒ 项目 = **反查 `projects.workspace_id`** 得到的那个
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 授权**对工作区**，记录只是被工作区**圈定**。

    ⇒ ⇒ ⇒ 断言形状与其它 record-scoped 端点**同**：
    ① 种子 = workspace + project + **一行 `PipingResult`**（记录**真的在** ⇒ ⇒ ⇒
    守卫若不存在 ⇒ 端点会 200 ⇒ ⇒ ⇒ 「无权 ⇒ 404」才不是恒真）
    ② 无权 ⇒ 404（码 = `WORKSPACE_NOT_FOUND`）
    ③ 有权 ⇒ 非守卫 404。

    ⚠️ **`workspace_id` 是 query 参数**（`?workspace_id=…`）⇒ ⇒ ⇒ 要 `query_from_seed`。
    ⚠️ **`POST /records/piping`（新建）** ⇒ ⇒ ⇒ 「零写入」不能断**种子行的快照**
    （它不改种子行 ⇒ 快照法恒真 ⇒ ⇒ ⇒ 假绿）⇒ ⇒ ⇒ 改断**行数**（`zero_write="count"`）。
    """
    from app.models.calc import PipingResult

    common: dict[str, Any] = {
        "model": PipingResult,
        "pk_attr": "pipe_id",
        "fields": dict(PIPING_FIELDS),
        # ⚠️ 守卫 404 的码 = `WORKSPACE_NOT_FOUND`（`WorkspaceNotFoundError`）
        # ⇒ ⇒ ⇒ 与「记录不存在」的 `HTTP_404` **不同** ⇒ ⇒ ⇒ 码这一层能分辨。
        "guard_code": "WORKSPACE_NOT_FOUND",
    }
    out: list[S2Spec] = [
        S2Spec(
            method="GET",
            path="/records/piping",
            param="",
            query_from_seed=("workspace_id",),
            **common,
        ),
        S2Spec(
            method="GET",
            path="/records/piping/{pipe_id}",
            param="pipe_id",
            query_from_seed=("workspace_id",),
            **common,
        ),
        S2Spec(
            method="POST",
            path="/records/piping",
            param="",
            query_from_seed=("workspace_id",),
            # ⚠️ **新建**端点 ⇒ 「零写入」断**行数**（快照法看不见新建行）。
            body={"line_no": "P-S2C-NEW"},
            body_from_seed={"project_id": "project_id"},
            zero_write="count",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/records/piping/{pipe_id}/transition",
            param="pipe_id",
            query_from_seed=("workspace_id",),
            # ⚠️ `DRAFT + SUBMIT_FOR_CHECK → IN_APPROVAL`（`ALLOWED_TRANSITIONS`）
            # ⇒ ⇒ ⇒ 正向对照能拿到 200（而不是 409）。
            body={"transition": "SUBMIT_FOR_CHECK", "reason": "s2c-transition"},
            **common,
        ),
        S2Spec(
            method="DELETE",
            path="/records/piping/{pipe_id}",
            param="pipe_id",
            query_from_seed=("workspace_id",),
            query={"reason": "s2c-obsolete"},
            **common,
        ),
        S2Spec(
            method="GET",
            path="/records/piping/{pipe_id}/snapshots",
            param="pipe_id",
            query_from_seed=("workspace_id",),
            **common,
        ),
    ]
    return out


def _change_impact_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`change-impact` 族**（3 个端点）。

    ⚠️ **守卫码不可分辨** ⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**：
    `change_impact._load_record` 抛 `HTTPException(404, "X not found")` ⇒ 码 `HTTP_404`
    ⇒ ⇒ ⇒ 而守卫 `check_record_access_or_404(…, not_found_message=…)`
    ⇒ ⇒ ⇒ **也是** `HTTPException(404)` ⇒ ⇒ ⇒ **同一个码**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而文案还被**故意**做成逐字同形（TODO-187b，防枚举）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **码与文案都分不出** ⇒ ⇒ ⇒ ⇒ 只剩「记录**真的存在**」这一条。

    ⚠️ `{record_type}` **只认 `PipingResult`**（端点里 `if record_type not in {"PipingResult"}`）。
    """
    from app.models.calc import PipingResult

    common: dict[str, Any] = {
        "model": PipingResult,
        "pk_attr": "pipe_id",
        "fields": dict(PIPING_FIELDS),
        "fixed_params": {"record_type": "PipingResult"},
        "guard_code": "HTTP_404",
    }
    out: list[S2Spec] = [
        S2Spec(
            method="POST",
            path="/change-impact/{record_type}/{record_id}/confirm-recalc",
            param="record_id",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/change-impact/{record_type}/{record_id}/confirm",
            param="record_id",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/change-impact/{record_type}/{record_id}/manual-adjust",
            param="record_id",
            body={"decision": "NO_CHANGE", "reason": "s2c-manual"},
            **common,
        ),
    ]
    return out


#: `HeatResult` 的**必填业务列**（NOT NULL ⇒ 少一个 ⇒ 建行直接炸）。
HEAT_FIELDS: dict[str, Any] = {
    "exchanger_category": "SHELL_TUBE",
    "design_conditions_json": {},
    "input_json": {},
    "output_json": {},
    "tag_number": "HEAT-S2D-001",
    "equipment_no": "E-1001",
    "equipment_name": "换热器",
}

#: `ProjectInputChecklist` 的**必填业务列**。
CHECKLIST_FIELDS: dict[str, Any] = {
    "item_key": "s2d-check-key",
    "item_label": "S2D 清单项",
    "required": True,
    "status": "NOT_STARTED",
}

#: `EquipmentList` 的**必填业务列**（照抄 `test_actual_data_confirmation_api.py`）。
#:
#: ⚠️ `tag_number="P-101A"` **不是**随便起的 ⇒ ⇒ ⇒ 它在
#: `pump_design_data.PUMP_DESIGN` 的位号集里 ⇒ ⇒ ⇒ 偏差报告**可判**
#: ⇒ ⇒ ⇒ 正向对照能拿到 200（而不是 422「不可判」）。
EQUIPMENT_FIELDS: dict[str, Any] = {
    "type_code": "P-100",
    "equipment_name": "原料泵",
    "tag_number": "P-101A",
    "actual_data_status": "PENDING_CONFIRM",
    "design_parameters_json": {
        "扬程": {"value": 32.0, "unit": "m"},
        "轴功率": {"value": 55.0, "unit": "kW"},
    },
    "actual_data_json": {
        "扬程": {"value": 33.0, "unit": "m"},
        "电机额定功率": {"value": 75.0, "unit": "kW"},
    },
}


def _util_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`util` 汇总族**（3 个端点）。

    ⚠️ **这三个端点的记录 id 在 query 里**（`?util_result_id=…`，**可选**）
    ⇒ ⇒ ⇒ 不传 ⇒ 端点走「**最新一条**」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**行上
    ⇒ ⇒ ⇒ 断言失真 ⇒ ⇒ ⇒ 必须 `query_from_pk` 显式钉住**种子那一条**。

    ⚠️ **守卫码不可分辨**（`HTTP_404`）：守卫的 `not_found_message`
    与「记录不存在」的 `HTTPException(404)` **同一个码**
    ⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**（记录真的在 ⇒ 404 只能来自守卫）。
    """
    from app.models.util import UtilResults

    common: dict[str, Any] = {
        "model": UtilResults,
        "pk_attr": "util_result_id",
        "fields": {"consumption_json": {}},
        "guard_code": "HTTP_404",
    }
    return [
        S2Spec(
            method="GET",
            path="/util/summary",
            param="",
            query_from_pk=("util_result_id",),
            **common,
        ),
        S2Spec(
            method="GET",
            path="/util/energy-consumption",
            param="",
            query_from_pk=("util_result_id",),
            **common,
        ),
        S2Spec(
            method="GET",
            path="/util/water-balance",
            param="",
            query_from_pk=("util_result_id",),
            **common,
        ),
    ]


def _heat_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`heat` 族**（2 个端点）。

    ⚠️ **守卫码可分辨**（`HEAT_NOT_FOUND`）：守卫与「记录不存在」用的是
    ⇒ ⇒ ⇒ **同一个**业务码 ⇒ ⇒ ⇒ 仍不可分辨 ⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**。

    ⚠️ `POST /heat/{heat_id}/weight-estimate` **会写** `output_json`
    ⇒ ⇒ ⇒ 「零写入」断言对它有意义（写痕落在种子行上 ⇒ 快照看得见）。
    """
    from app.models.calc import HeatResult

    common: dict[str, Any] = {
        "model": HeatResult,
        "pk_attr": "heat_exchanger_id",
        "fields": dict(HEAT_FIELDS),
        "guard_code": "HEAT_NOT_FOUND",
    }
    return [
        S2Spec(
            method="GET",
            path="/heat/{heat_id}",
            param="heat_id",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/heat/{heat_id}/weight-estimate",
            param="heat_id",
            body={
                "tema_type": "BEM",
                "shell_id_m": 1.0,
                "shell_length_m": 2.0,
                "shell_thickness_m": 0.02,
            },
            **common,
        ),
    ]


def _checklist_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`checklist` 族**（1 个端点：`PUT /checklist/items/{id}`）。

    ⚠️ `ProjectInputChecklist` **没有** `workspace_id` 列 ⇒ ⇒ ⇒ `workspace=False`。
    ⚠️ 该端点**会写**（status + Audit）⇒ ⇒ ⇒ 「零写入」断**种子行的快照**。
    """
    from app.models.system import ProjectInputChecklist

    return [
        S2Spec(
            method="PUT",
            path="/checklist/items/{checklist_id}",
            param="checklist_id",
            model=ProjectInputChecklist,
            pk_attr="checklist_id",
            fields=dict(CHECKLIST_FIELDS),
            body={"status": "VERIFIED", "source_type": "DESIGN_DOC"},
            workspace=False,
            guard_code="HTTP_404",
        )
    ]


def _supplier_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`supplier` 族**（6 个端点）。

    ⚠️ **守卫在本地 helper 里**（`_load_equipment` ⇒ `check_project_access_or_404`）
    ⇒ ⇒ ⇒ 审计工具靠「**本地 helper**」识别才判成 `authz`（批 S1 修的盲区）。

    ⚠️ **守卫码不可分辨**（`HTTP_404`）：守卫的 `not_found_message="Equipment not found"`
    ⇒ ⇒ ⇒ 与「设备不存在」的 `HTTPException(404, "Equipment not found")` **逐字同形**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 码与文案都分不出 ⇒ ⇒ ⇒ ⇒ 只剩「**设备真的在**」这一条。

    ⚠️ **角色闸有两拨**：`PUT`/`confirm` 要 DESIGNER+ · `check` 要 **REVIEWER**+
    ⇒ ⇒ ⇒ 兜底角色是 DESIGNER ⇒ ⇒ ⇒ `check` 会撞角色闸 403
    ⇒ ⇒ ⇒ 靠矩阵的**运行时角色探测**换人（不是 SYSTEM_ADMIN ⇒ 不 bypass 守卫）。
    """
    from app.models.equipment import EquipmentList

    common: dict[str, Any] = {
        "model": EquipmentList,
        "pk_attr": "equipment_id",
        "fields": dict(EQUIPMENT_FIELDS),
        "guard_code": "HTTP_404",
    }
    return [
        S2Spec(
            method="GET",
            path="/equipment/{equipment_id}/actual-data",
            param="equipment_id",
            **common,
        ),
        S2Spec(
            method="PUT",
            path="/equipment/{equipment_id}/actual-data",
            param="equipment_id",
            body={"entries": [{"name": "扬程", "value": 33.0, "unit": "m"}]},
            **common,
        ),
        S2Spec(
            method="GET",
            path="/equipment/{equipment_id}/deviation-report",
            param="equipment_id",
            **common,
        ),
        S2Spec(
            method="GET",
            path="/equipment/{equipment_id}/deviation-report/export",
            param="equipment_id",
            query={"format": "excel"},
            **common,
        ),
        S2Spec(
            method="POST",
            path="/equipment/{equipment_id}/actual-data/confirm",
            param="equipment_id",
            body={"reason": "s2d-confirm"},
            **common,
        ),
        S2Spec(
            method="POST",
            path="/equipment/{equipment_id}/actual-data/check",
            param="equipment_id",
            body={"decision": "pass", "reason": "s2d-check"},
            **common,
        ),
    ]


#: **S2 种子规格表**（模块级 ⇒ ⇒ ⇒ 两边都能 import）。
#:
#: ⚠️ **批 S2e 起是三段**：批 S2~S2d 的 **54** 条 + 批 S2e 的 **25** 条
#: ⇒ ⇒ ⇒ 合计 **79** ⇒ ⇒ ⇒ 依赖方向恒为「规格 → 框架」（无 import 环）。
#:
#: ⚠️ **批 S2g 加第四段**：**24** 条（审计工具修好 service 层盲区后新露出的
#: ⇒ ⇒ ⇒ 守卫端点）⇒ ⇒ ⇒ 合计 **103**。
#:
#: ⚠️ **批 S2h 加第五段**：**3** 条（`equip_list` 的 GET/DELETE
#: ⇒ ⇒ ⇒ 审计工具补上 `check_user_project_access` 这条**服务层 classmethod**
#: ⇒ ⇒ ⇒ 才从 `role_only` 变成 `authz`）⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ + `POST /equip-lib/settle`（**修完真缺口**后**新露出的** record-scoped
#: ⇒ ⇒ ⇒ ⇒ ⇒ 它此前在 S2 台账里却**没有豁免理由** ⇒ ⇒ ⇒ ⇒ 现在给它造种子）
#: ⇒ ⇒ ⇒ 合计 **106**。
#:
#: ⚠️ **批 S2i 加第六段**：**3** 条（`locks` 的 acquire/renew/release
#: ⇒ ⇒ ⇒ **TODO-275 修完真缺口**后**新露出的** record-scoped
#: ⇒ ⇒ ⇒ ⇒ 它们此前**一条断言都没有** ⇒ ⇒ ⇒ 合计 **109**。
#:
#: ⚠️ **批 S2m 加第七段**：**3** 条（`report/styles` 族）
#: ⇒ ⇒ ⇒ ① 审计工具修好「类方法里的守卫」盲区 ⇒ ⇒ ⇒ `revise` / `activate`
#: ⇒ ⇒ ⇒ ⇒ 从 `role_only` 变 `authz`；② 收紧读面 ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ `GET /styles/{style_id}` 改调 `check_project_access_or_404`
#: ⇒ ⇒ ⇒ ⇒ 也变成 `authz` ⇒ ⇒ ⇒ 三条此前**一条断言都没有**
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 合计 **112**。
#:
#: ⚠️ **批 2 加第八段**：**1** 条（`POST /equipment-list/{equipment_id}/restore`
#: ⇒ ⇒ ⇒ 「完全清理」批 2 Task 8/9 新增的**人工恢复**端点 ⇒ ⇒ ⇒ 请求里
#: ⇒ ⇒ ⇒ 没有 `project_id` ⇒ ⇒ ⇒ record-scoped ⇒ ⇒ ⇒ 此前**没有**种子
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 合计 **113**。
S2_SPECS: list[S2Spec] = (
    _specs()
    + _record_specs()
    + _piping_specs()
    + _change_impact_specs()
    + _util_specs()
    + _heat_specs()
    + _checklist_specs()
    + _supplier_specs()
    + S2E_SPECS
    + S2G_SPECS
    + S2H_SPECS
    + S2I_SPECS
    + S2M_SPECS
    + S2N_SPECS
    + S2O_SPECS
    + S2P_SPECS
    + S2Q_SPECS
)


#: **S2 已覆盖的端点** ⇒ ⇒ ⇒ S1 的「剩余台账」会把它**减掉**。
#:
#: ⚠️ 这是**数据**（不是断言）⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`。
S2_COVERED: frozenset[tuple[str, str]] = frozenset(
    spec.key for spec in S2_SPECS
)
