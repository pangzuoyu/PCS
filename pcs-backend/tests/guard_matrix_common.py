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
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

#: **兜底角色候选**（**不含** `SYSTEM_ADMIN`）。
#:
#: ⚠️ **为什么不能是 `SYSTEM_ADMIN`**：它会 **bypass** 项目守卫
#: ⇒ ⇒ ⇒ 「无权 ⇒ 404」恒绿 ⇒ ⇒ ⇒ **测试自己把守卫关掉了**。
#:
#: ⚠️ **为什么要多个候选**：**角色闸在项目守卫之前**
#: ⇒ ⇒ ⇒ 挑错角色 ⇒ ⇒ ⇒ 403 **盖住** 404 ⇒ ⇒ ⇒ 越权断言变 no-op
#: ⇒ ⇒ ⇒ 矩阵改为**运行时探测**：挨个试 ⇒ 遇到角色闸就换下一个。
ROLE_CANDIDATES: tuple[str, ...] = (
    "DESIGNER",
    "PROCESS_CONTROLLER",
    "REVIEWER",
    "APPROVER",
    "CHECKER",
    "VIEWER",
)


@dataclass(frozen=True)
class S2Spec:
    """**一个** record-scoped 端点的种子规格。

    Attributes:
        method: HTTP 方法
        path: 路径模板（**含** `{param}` 占位）
        param: 路径参数名（占位符的名字）
        model: ORM 模型（种子直接插这一行）
        pk_attr: 主键属性名（读回插进去的 id）
        fields: **除** `project_id` / `workspace_id` 之外的必填列
        body: 请求体（PATCH 等需要时）
        positive_status: 正向对照期望的状态码（`None` = 只要**非** 404）
        fixed_params: **固定**的路径参数（`{module}` = `PipingResult` 等）
        guard_code: **守卫**抛的 404 的业务错误码（`None` = 只断状态码）
        query: **固定**的 query 参数（值不由种子决定）
        query_from_seed: query 参数名 ⇒ 值取自**种子**（`workspace_id` 等）
        query_from_pk: query 参数名 ⇒ 值取自**记录的 PK**（`util_result_id` 等）
        body_from_seed: 请求体字段名 ⇒ 值取自**种子**（`project_id` 等）
        zero_write: 「零写入」怎么断（`row` = 种子行快照不变 · `count` = **行数**不变）
    """

    method: str
    path: str
    param: str
    model: Any
    pk_attr: str
    fields: dict[str, Any] = field(default_factory=dict)
    body: dict[str, Any] | None = None
    positive_status: int | None = None
    #: 该表**有没有** `workspace_id` 列（`CostEstResult` 没有 ⇒ 不传）。
    workspace: bool = True
    #: **固定**路径参数（值不由种子决定 ⇒ 每次请求都一样）。
    fixed_params: dict[str, str] = field(default_factory=dict)
    #: 守卫 404 的**业务错误码** ⇒ ⇒ ⇒ 负向断言可以断「404 **且**码是它」
    #: ⇒ ⇒ ⇒ 业务自己抛的 404（码不同）**混不进来** ⇒ ⇒ ⇒ 断言有牙。
    guard_code: str | None = None
    #: **固定**的 query 参数（值不由种子决定 ⇒ 每次请求都一样）。
    query: dict[str, str] = field(default_factory=dict)
    #: query 参数名 ⇒ 值取自**种子**（`workspace_id` 等）⇒ ⇒ ⇒ 守卫判据在**工作区**上时用它。
    query_from_seed: tuple[str, ...] = ()
    #: query 参数名 ⇒ 值取自**记录的 PK**（`util_result_id` 等）
    #: ⇒ ⇒ ⇒ 端点用 query 里的 id 去**取那条记录** ⇒ ⇒ ⇒ 不传 ⇒ 端点会走
    #: ⇒ ⇒ 「最新一条」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**记录上 ⇒ ⇒ ⇒ 断言失真。
    query_from_pk: tuple[str, ...] = ()
    #: 请求体字段名 ⇒ 值取自**种子**（`project_id` 等）。
    body_from_seed: dict[str, str] = field(default_factory=dict)
    #: 「零写入」的断法：`row` = 种子行的**全部列快照**不变（改现有行）；
    #: `count` = 该表的**行数**不变（**新建**行 ⇒ 快照法看不见）。
    zero_write: str = "row"

    @property
    def key(self) -> tuple[str, str]:
        return (self.method, self.path)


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
S2_SPECS: list[S2Spec] = (
    _specs()
    + _record_specs()
    + _piping_specs()
    + _change_impact_specs()
    + _util_specs()
    + _heat_specs()
    + _checklist_specs()
    + _supplier_specs()
)


#: **S2 已覆盖的端点** ⇒ ⇒ ⇒ S1 的「剩余台账」会把它**减掉**。
#:
#: ⚠️ 这是**数据**（不是断言）⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`。
S2_COVERED: frozenset[tuple[str, str]] = frozenset(
    spec.key for spec in S2_SPECS
)


async def seed_project_workspace(
    db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID, owner: uuid.UUID
) -> None:
    """建 **workspace + project**（result 表的 `workspace_id` 是 NOT NULL）。

    ⚠️ **顺序**：先建 workspace（`project_id` 可空）⇒ 再建 project
    （`workspace_id` **NOT NULL** ⇒ 必须回填）⇒ 最后把 workspace 挂回 project。
    """
    from app.models.project import Project, Workspace

    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type="FORMAL",
        owner_id=owner,
        project_id=None,
        name="matrix-s2-ws",
    )
    db.add(ws)
    db.add(
        Project(
            project_id=project_id,
            workspace_id=workspace_id,
            project_no=f"S2-{project_id.hex[:8]}",
            project_name="matrix-s2",
            owner_company="co",
            location="loc",
            project_type="CHEMICAL",
            design_phase="DESIGN",
        )
    )
    await db.flush()
    ws.project_id = project_id
    await db.flush()


def token_subject(method: str, path: str) -> str:
    """稳定的 token subject ⇒ ⇒ ⇒ 稳定的 `user_id`（uuid5(sub)）。"""
    return f"matrix-s2-{method}-{path}"


def user_id_of(method: str, path: str) -> uuid.UUID:
    """`token_subject` ⇒ ⇒ ⇒ `user_id`（uuid5）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, token_subject(method, path))


def build_url(
    spec: S2Spec,
    pk: uuid.UUID,
    seeded: dict[str, uuid.UUID] | None = None,
) -> str:
    """⇒ ⇒ ⇒ 完整 URL（主键占位符 + **固定**占位符 + **query** 都替换掉）。

    ⚠️ `{module}` 这类**固定**占位符（`PipingResult`）**不随种子变**
    ⇒ ⇒ ⇒ 必须由 `spec.fixed_params` 提供 ⇒ ⇒ ⇒ 否则 URL 里会留下
    ⇒ ⇒ ⇒ 花括号 ⇒ ⇒ ⇒ FastAPI 直接 422 ⇒ ⇒ ⇒ 断言看起来「绿」其实没打到守卫。

    ⚠️ `query_from_seed` 里的参数（`workspace_id`）**必须**真的填上
    ⇒ ⇒ ⇒ 否则 FastAPI 422（`workspace_id` 是**必填** query）⇒ ⇒ ⇒ 断言同样假绿。

    ⚠️ `query_from_pk` 里的参数（`util_result_id`）是**可选** query
    ⇒ ⇒ ⇒ 不传 ⇒ 端点走「**最新一条**」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**行上
    ⇒ ⇒ ⇒ 断言失真 ⇒ ⇒ ⇒ 必须显式填成**种子那一条**的 id。
    """
    url = spec.path.replace("{" + spec.param + "}", str(pk))
    for name, value in spec.fixed_params.items():
        url = url.replace("{" + name + "}", value)
    query: dict[str, str] = dict(spec.query)
    for name in spec.query_from_seed:
        if seeded is None or name not in seeded:
            raise KeyError(f"{spec.method} {spec.path} 缺种子值 {name}")
        query[name] = str(seeded[name])
    for name in spec.query_from_pk:
        query[name] = str(pk)
    if query:
        url = f"{url}?{urlencode(query)}"
    return "/api/v1" + url


def build_body(
    spec: S2Spec, seeded: dict[str, uuid.UUID] | None = None
) -> dict[str, Any] | None:
    """⇒ ⇒ ⇒ 请求体（**种子派生**的字段填进去）。

    ⚠️ `POST /records/piping` 的 `payload["project_id"]` **必须**等于
    **工作区实际挂的项目** ⇒ ⇒ ⇒ 否则端点抛 400（请求自相矛盾）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 正向对照会**假红**（看着像守卫坏了）⇒ ⇒ ⇒ 所以从种子取。
    """
    if spec.body is None:
        return None
    body: dict[str, Any] = dict(spec.body)
    for body_field, seed_key in spec.body_from_seed.items():
        if seeded is None or seed_key not in seeded:
            raise KeyError(f"{spec.method} {spec.path} 缺种子值 {seed_key}")
        body[body_field] = str(seeded[seed_key])
    return body
