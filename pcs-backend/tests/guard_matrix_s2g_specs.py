"""批 S2g —— **TODO-273**（审计工具的跨模块 service 层盲区）修完后**新露出的**端点。

## ⚠️ 这批为什么存在（**不是**「又一批端点」）

批 S2b 修的是审计工具的 **api 层**跨模块盲区 ⇒ ⇒ ⇒ **service 层**盲区仍在
⇒ ⇒ ⇒ 工具把**有守卫**的端点判成 `role_only` / `none`
⇒ ⇒ ⇒ 它们**不在任何台账里** ⇒ ⇒ ⇒ 「有守卫却从没被测过」。

批 S2g 修了三处盲区：

| # | 盲区 | 修法 |
|---|---|---|
| A | `AUTHZ_GUARDS` 不认 `has_project_access`（**服务层谓词**）| 加进 `AUTHZ_GUARDS` |
| B | 跨模块解析只限 `app.api.v1.*` | 扩到 `app.services.*` |
| B2 | 守卫在**类方法**里（`DefinitionService.publish`）| 加「形状二」解析 |

⇒ ⇒ ⇒ 实测 `authz` **186 → 212**（**+26**）⇒ ⇒ ⇒ 本文件补的就是其中
**没进 S1 矩阵**的那 **24** 条（另 2 条带 `project_id` ⇒ 已由 S1 自动覆盖）。

## ⚠️ 三族断言形状的差别（**别把它们混成一种**）

| 族 | 守卫的形状 | 负向断言 |
|---|---|---|
| `streams` / `state-points` / `lineage` / `report-builder` | 抛 **404** | 无权 ⇒ 404（码对得上）|
| `streams/batch-submit` | **失败项**（整体 **404**）| 落在 `failed` 里 + 码对得上|
| `equipment-list/bulk-sync` | **失败项**（整体 **404**）| 同上 |

⚠️ 批量端点的守卫**不抛异常** ⇒ ⇒ ⇒ 必须用 `mode="batch"` 那一档断言
（见 `S2Spec` 的字段说明）。

⚠️ **整体状态码 = 404**（人裁 2026-12-14 §5 · 口径归一）：批量层与单对象层
**同一条规则**（「不存在 = 无权 = 404」）⇒ ⇒ ⇒ 断言里的 `batch_status`
是 **404**（不是 207 / 200）⇒ ⇒ ⇒ 失败项的码也**与「真不存在」同码**。

## ⚠️ 「记录必须真的存在」这条纪律在这里**照样成立**

批量端点也一样：条目指向的记录**真的在**（种子造出来的）
⇒ ⇒ ⇒ 失败项**只能**来自守卫 ⇒ ⇒ ⇒ 「记录不存在」那条路径给的是同一个码
（`SIM_STREAM_NOT_FOUND`）⇒ ⇒ ⇒ 枚举不出存在性（这正是设计）。
"""

from __future__ import annotations

import uuid
from typing import Any

from tests.guard_matrix_spec import S2Spec, prepare_stream

__all__ = ["S2G_SPECS"]


# ---------------------------------------------------------------------------
# 1) streams 族（14 条）
# ---------------------------------------------------------------------------


def _streams_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`streams` 族**（14 条）。

    ## ⚠️ 六个状态机端点各有**不同的源态**

    | 端点 | 源态 | 转移 |
    |---|---|---|
    | `submit` | `DRAFT` | → `IN_APPROVAL` |
    | `approve` / `reject` | `IN_APPROVAL` | → `CHECKED` / `CHECK_REJECTED` |
    | `initiate-change` / `mark-stale` | `CHECKED` | → `CHANGE_PENDING` / `STALE` |
    | `pass-change` | `CHANGE_PENDING` | → `CHANGED` |

    ⇒ ⇒ ⇒ 源态错了 ⇒ ⇒ ⇒ 状态机抛 422 ⇒ ⇒ ⇒ 正向对照**假红**。

    ## ⚠️ 组成合计必须是 100±0.5%（`submit` 的 precheck）

    ⇒ ⇒ ⇒ 种子里的 `composition_json` = `0.3 + 0.7` ⇒ ⇒ ⇒ 合计 1.0。

    ## ⚠️ `DELETE` 的「零写入」断**行数**而不是**快照**

    ⇒ ⇒ ⇒ 被拒的请求若真删了行 ⇒ ⇒ ⇒ 那一行**没了** ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 快照 `refresh` 会抛 ⇒ ⇒ ⇒ 改断**行数**（更干净）。
    """
    from app.models.project import Stream, StreamStatePoint

    common: dict[str, Any] = {
        "model": Stream,
        "pk_attr": "stream_id",
        "guard_code": "SIM_STREAM_NOT_FOUND",
    }
    return [
        S2Spec(
            method="GET",
            path="/streams/{stream_id}",
            param="stream_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="PATCH",
            path="/streams/{stream_id}",
            param="stream_id",
            body={"payload": {"description": "S2G 描述"}},
            # ⚠️ **只有 `DRAFT` 可编辑**（`CHECKED` ⇒ 409 `SIM_STREAM_LOCKED`）
            # ⇒ ⇒ ⇒ 源态错了正向对照就是 409 ⇒ ⇒ ⇒ 「看起来像守卫坏了」。
            prepare=prepare_stream(status="DRAFT"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="DELETE",
            path="/streams/{stream_id}",
            param="stream_id",
            # ⚠️ **只有 `DRAFT` 可删除**（`CHECKED` ⇒ 409
            # `SIM_STREAM_DELETE_REQUIRES_DRAFT`）⇒ ⇒ ⇒ 源态错了正向对照会假红。
            prepare=prepare_stream(status="DRAFT"),
            positive_status=204,
            # ⚠️ 断**行数**（不是快照）—— 被拒却删了行 ⇒ 快照那条路会炸。
            zero_write="count",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/state-points",
            param="stream_id",
            body={
                "state_label": "S2G 状态点",
                "case_type": "NORMAL",
                "temp": 80.0,
                "press": 0.2,
                "phase": "LIQUID",
                "mass_flow": 1000.0,
                "composition_json": {"74-98-6": 0.3, "106-97-8": 0.7},
                "source_type": "MANUAL",
            },
            prepare=prepare_stream(status="CHECKED"),
            positive_status=201,
            # ⚠️ 写面 = `stream_state_points` ⇒ ≠ 种子表（`streams`）⇒ ⇒ ⇒
            # ⇒ ⇒ ⇒ 断**行数**时必须显式给那张表。
            zero_write="row+count",
            zero_write_model=StreamStatePoint,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/streams/{stream_id}/state-points",
            param="stream_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/submit",
            param="stream_id",
            prepare=prepare_stream(status="DRAFT"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/approve",
            param="stream_id",
            prepare=prepare_stream(status="IN_APPROVAL"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/reject",
            param="stream_id",
            body={"reason": "S2G 驳回"},
            prepare=prepare_stream(status="IN_APPROVAL"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/initiate-change",
            param="stream_id",
            body={"reason": "S2G 变更"},
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/pass-change",
            param="stream_id",
            body={"reason": "S2G 通过"},
            prepare=prepare_stream(status="CHANGE_PENDING"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/mark-stale",
            param="stream_id",
            body={"reason": "S2G 标陈"},
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/streams/{stream_id}/properties",
            param="stream_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/properties/estimate",
            param="stream_id",
            body={"cas_list": ["74-98-6"]},
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/streams/{stream_id}/obsolete",
            param="stream_id",
            body={"reason": "S2G 作废"},
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/streams/{stream_id}/review-log",
            param="stream_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 2) state-points 族（3 条）
# ---------------------------------------------------------------------------


def _state_points_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`state-points` 族**（3 条）。

    ⚠️ **状态点表没有 `project_id`**（只有 `stream_id` FK）⇒ ⇒ ⇒
    守卫**绕道物流**解析项目归属 ⇒ ⇒ ⇒ 种子必须「物流 + 状态点」一起造
    ⇒ ⇒ ⇒ 用 `prepare_stream(with_state_point=True)`（返回**状态点**那一行）。

    ⚠️ `workspace=False`（状态点表**没有** `workspace_id` 列 —— bug-067）。
    """
    from app.models.project import StreamStatePoint

    common: dict[str, Any] = {
        "model": StreamStatePoint,
        "pk_attr": "state_point_id",
        "workspace": False,
        "guard_code": "SIM_STATEPOINT_NOT_FOUND",
    }
    return [
        S2Spec(
            method="GET",
            path="/state-points/{state_point_id}",
            param="state_point_id",
            prepare=prepare_stream(status="CHECKED", with_state_point=True),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="PATCH",
            path="/state-points/{state_point_id}",
            param="state_point_id",
            body={"temp": 90.0},
            prepare=prepare_stream(status="CHECKED", with_state_point=True),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="DELETE",
            path="/state-points/{state_point_id}",
            param="state_point_id",
            prepare=prepare_stream(status="CHECKED", with_state_point=True),
            positive_status=204,
            zero_write="count",
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 3) lineage 族（3 条）
# ---------------------------------------------------------------------------


def _lineage_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`lineage` 族**（3 条）。

    ⚠️ **`record_type` 是固定路径参数**（`streams`）⇒ ⇒ ⇒ 用 `fixed_params`
    ⇒ ⇒ ⇒ 否则 URL 里留着花括号 ⇒ ⇒ ⇒ FastAPI 422 ⇒ ⇒ ⇒ 断言假绿。

    ⚠️ **守卫抛的是 `HTTPException(404, "no lineage for record")`**
    ⇒ ⇒ ⇒ 错误码 = **`HTTP_404`**（全局 handler 渲染）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 与端点自己抛的 404 **同码** ⇒ ⇒ ⇒ 牙齿**全靠「记录真的在」**。

    ⚠️ `record_type='streams'` ⇒ 物流是**源** ⇒ ⇒ ⇒ `upstream` 返 **200 + []**
    ⇒ ⇒ ⇒ 「非 404」成立（`downstream` 返以它为源的血缘行 · 也可能为空）。
    """
    from app.models.project import Stream

    common: dict[str, Any] = {
        "model": Stream,
        "pk_attr": "stream_id",
        "fixed_params": {"record_type": "streams"},
        "guard_code": "HTTP_404",
    }
    return [
        S2Spec(
            method="GET",
            path="/lineage/{record_type}/{record_id}/upstream",
            param="record_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/lineage/{record_type}/{record_id}/downstream",
            param="record_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/lineage/{record_type}/{record_id}/graph",
            param="record_id",
            prepare=prepare_stream(status="CHECKED"),
            positive_status=200,
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 4) report-builder 族（2 条）
# ---------------------------------------------------------------------------


def _report_builder_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`report-builder` 的审核两件套**（2 条）。

    ⚠️ **守卫在 service 层的类方法里**（`DefinitionService.publish` / `.reject`）
    ⇒ ⇒ ⇒ 这正是批 S2g 给审计工具补的「形状二」（类方法解析）。

    ⚠️ **禁自审**（职责分离 · TODO-172）：`created_by` 必须**不是**调用者
    ⇒ ⇒ ⇒ 种子里的 `created_by` 填一个随机 uuid（调用者的 id 是
    ⇒ ⇒ ⇒ `uuid5("matrix-s2-POST-/report-builder/…")` ⇒ ⇒ ⇒ 两者必不同）。

    ⚠️ **`shared_with` 不能是 `CREATOR_ONLY`** ⇒ ⇒ ⇒ 否则 service 抛
    403 `REPORT_DEFINITION_NOT_SHAREABLE` ⇒ ⇒ ⇒ 正向对照**假红**。

    ⚠️ **「无权审」的 404 与「没有这条定义」逐字同形**
    ⇒ ⇒ ⇒ 码都是 `REPORT_DEFINITION_NOT_FOUND` ⇒ ⇒ ⇒ 牙齿靠「记录真的在」。
    """
    from app.models.report import ReportDefinition

    common: dict[str, Any] = {
        "model": ReportDefinition,
        "pk_attr": "def_id",
        "workspace": False,   # `report_definitions` 没有 `workspace_id` 列
        "guard_code": "REPORT_DEFINITION_NOT_FOUND",
        "fields": {
            "name": "S2G 报表",
            "category": "EQUIPMENT",
            "description": "S2G",
            "definition_json": {
                "DataSources": [],
                "SelectedFields": [],
                "FilterConditions": [],
                "SortBy": [],
            },
            "output_format": "pdf",
            "status": "DRAFT",
            "shared_with": "ALL_USERS",
            "created_by": uuid.uuid4(),
        },
    }
    return [
        S2Spec(
            method="POST",
            path="/report-builder/definitions/{def_id}/publish",
            param="def_id",
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/report-builder/definitions/{def_id}/reject",
            param="def_id",
            body={"reason": "S2G 打回"},
            positive_status=200,
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 5) 批量族（2 条）
# ---------------------------------------------------------------------------


def _batch_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **批量端点**（2 条）⇒ ⇒ ⇒ 守卫以**失败项**表达。

    ## ⚠️ 两种批量形状

    | 端点 | 整体状态 | 失败项形状 | 码字段 |
    |---|---|---|---|
    | `POST /streams/batch-submit` | **404** | `{status, stream_id, reason, detail}` | `reason` |
    | `POST /equipment-list/bulk-sync` | **404** | `{entry, error_code, …}` | `error_code` |

    ⚠️ **`bulk-sync` 的失败项里 id 是**嵌套**的**（`entry.source_record_id`）
    ⇒ ⇒ ⇒ 用 `batch_fail_id_path` 指路。
    """
    from app.models.calc import PumpResult
    from app.models.project import Stream

    def _batch_submit_body(pk: Any, aux_pks: Any, seeded: Any) -> dict[str, Any]:
        return {"stream_ids": [str(pk)]}

    def _bulk_sync_body(pk: Any, aux_pks: Any, seeded: Any) -> dict[str, Any]:
        return {
            "entries": [
                {
                    "source_module": "PUMP",
                    "source_service": "pump_service",
                    "source_record_id": str(pk),
                }
            ]
        }

    return [
        S2Spec(
            method="POST",
            path="/streams/batch-submit",
            param="batch",
            model=Stream,
            pk_attr="stream_id",
            prepare=prepare_stream(status="DRAFT"),
            mode="batch",
            body_builder=_batch_submit_body,
            batch_status=404,
            batch_fail_code_field="reason",
            batch_fail_code="SIM_STREAM_NOT_FOUND",
            batch_fail_id_path=("stream_id",),
            positive_status=207,
        ),
        S2Spec(
            method="POST",
            path="/equipment-list/bulk-sync",
            param="batch",
            model=PumpResult,
            pk_attr="pump_id",
            fields={
                "tag_number": "S2G-P-001",
                "sign_status": "CHECKED",
                "approval_depth": 2,
                "basic_info_json": {},
                "fluid_properties_json": {},
                "flow_rates_json": {},
                "suction_calculation_json": {},
                "discharge_calculation_json": {},
                "differential_pressure_json": {},
                "design_pressure_json": {},
                "power_consumption_json": {},
            },
            mode="batch",
            body_builder=_bulk_sync_body,
            batch_status=404,
            batch_fail_code_field="error_code",
            batch_fail_code="SOURCE_RECORD_NOT_FOUND",
            batch_fail_id_path=("entry", "source_record_id"),
            positive_status=200,
        ),
    ]


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------

#: 批 S2g 的 **24** 条规格（S2 台账新露出的 24 条守卫端点）。
S2G_SPECS: list[S2Spec] = (
    _streams_specs()
    + _state_points_specs()
    + _lineage_specs()
    + _report_builder_specs()
    + _batch_specs()
)
