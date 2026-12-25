"""批 S2e —— **最后 25 个** record-scoped 端点的种子规格。

## ⚠️ 为什么单独成文件

`guard_matrix_common.py` 批 S2~S2d 的 **54** 条已到 **800 行**天花板
⇒ ⇒ ⇒ 再塞 25 条必然破线 ⇒ ⇒ ⇒ 拆成「框架（`guard_matrix_spec.py`）
· 规格（`common` + 本文件）」⇒ ⇒ ⇒ **依赖恒为单向**（规格 → 框架）
⇒ ⇒ ⇒ **无 import 环**。

## ⚠️ 本批的 25 条（= S2 剩余台账 26 条 − 1 条显式豁免）

| 族 | 条数 | 端点 |
|---|---|---|
| `deliverables` | **8** | 详情 · versions · snapshot · issue · sign-step · proxy · actions |
| `cost-est` | **4** | 三个 calc + `POST /results` |
| `imports` | **3** | 详情 · preview-streams · warnings |
| `report` | **3** | status · download · hash |
| `flash` | **6** | calculate · bubble · dew + results |
| `workspaces` | **1** | `GET /workspaces/{id}`（`PATCH .../archive` **豁免**）|
| `sep-equip` | **1** | results |
| `workflow-progress` | **1** | `GET /workflow-progress/{type}/{id}` |
| `equipment-list` | **1** | `POST /equipment-list/{id}/sync` |

## ⚠️ 本批踩到的三个坑（都写进下面的注释里）

1. **主记录不是「一条 ORM 行」** ⇒ `Stream`（要 `StreamService.create`
   才能有可计算的组分/状态点）· `ReportFile`（`/download` 要存储根里
   **真有**那个文件）⇒ ⇒ ⇒ 用 `prepare` 钩子。
2. **一条端点要别的记录做种子** ⇒ `Deliverable.matrix_id` **NOT NULL + FK**
   ⇒ ⇒ ⇒ 须先造 `SignatureMatrix` ⇒ ⇒ ⇒ 还要 `ProjectSignatureMatrixBinding`
   （否则 `_assert_matrix_bound` ⇒ 409 `DELIVERABLE_MATRIX_UNBOUND`）。
3. **守卫码不可分辨**（多数族）⇒ ⇒ ⇒ 守卫抛的 404 与端点自己抛的 404
   **同码** ⇒ ⇒ ⇒ 牙齿**全靠「记录真的在」**（记录在 ⇒ 404 只能来自守卫）。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from tests.guard_matrix_spec import S2AuxSeed, S2Spec, prepare_stream

__all__ = ["S2E_SPECS"]


# ---------------------------------------------------------------------------
# 种子辅助
# ---------------------------------------------------------------------------


def _deliverable_fields(**over: Any) -> dict[str, Any]:
    """`Deliverable` 的必填业务列。

    ⚠️ `matrix_id` **不在这里** ⇒ ⇒ ⇒ 它是 **NOT NULL + FK**
    ⇒ ⇒ ⇒ 必须由 `main_refs` 从 `SignatureMatrix` 种子回填。
    """
    base: dict[str, Any] = {
        "deliverable_type": "PIPE_LIST",
        "scope_type": "PROJECT_ALL",
        "scope_value": "ALL",
        "doc_no": "S2E-DOC-001",
        "doc_no_mode": "MANUAL",
        "title": "S2E 交付物",
        "current_rev": "0",
        "version_purpose": "ISSUED_FOR_CONSTRUCTION",
        "sign_status": "DRAFT",
        "created_by": uuid.uuid4(),
    }
    base.update(over)
    return base


def _matrix_seed() -> S2AuxSeed:
    """`SignatureMatrix` 种子（`Deliverable.matrix_id` 的指向物）。

    ⚠️ **一步签署**（`sign_role=DESIGNER`）⇒ ⇒ ⇒ `sign-step` 的兜底角色
    （DESIGNER，矩阵探测的第一个）**正好**是这一步要的角色
    ⇒ ⇒ ⇒ 正向对照不会撞「角色不符」403。
    """
    from app.models.deliverable import SignatureMatrix

    return S2AuxSeed(
        name="matrix",
        model=SignatureMatrix,
        pk_attr="matrix_id",
        fields={
            "matrix_name": "S2E-MATRIX",
            "module": "RECORD",
            "doc_type": "PIPE_LIST",
            "version_purpose": "ISSUED_FOR_CONSTRUCTION",
            "steps_json": [
                {
                    "step_order": 1,
                    "sign_role": "DESIGNER",
                    "required": True,
                    "can_self_check": True,
                    "can_skip": False,
                }
            ],
            "status": "ACTIVE",
        },
    )


def _binding_seed() -> S2AuxSeed:
    """`ProjectSignatureMatrixBinding` 种子（`issue` 的前置）。

    ⚠️ **没有它**，`issue` 会 409 `DELIVERABLE_MATRIX_UNBOUND`
    ⇒ ⇒ ⇒ 「矩阵存在」不等于「矩阵绑在这个项目上」。
    """
    from app.models.deliverable import ProjectSignatureMatrixBinding

    return S2AuxSeed(
        name="binding",
        model=ProjectSignatureMatrixBinding,
        pk_attr="binding_id",
        fields={"module": "RECORD"},
        refs={"matrix_id": "matrix"},
    )


def _version_seed(**over: Any) -> S2AuxSeed:
    """`DeliverableVersion` 种子（引用主记录 ⇒ ⇒ ⇒ 属 `post_seeds`）。

    ⚠️ **签名步骤冻结在版本快照里**（`signature_summary_json["steps"]`）
    ⇒ ⇒ ⇒ 优先于活矩阵 ⇒ ⇒ ⇒ 改矩阵不影响在飞的版本。
    ⚠️ `created_by` **不是**调用者 ⇒ ⇒ ⇒ 否则 `sign-step` 会 403
    `SIGN_STEP_SELF_CHECK_FORBIDDEN`（`can_self_check=false` 时）。
    """
    from app.models.deliverable import DeliverableVersion

    fields: dict[str, Any] = {
        "rev": "1",
        "version_purpose": "ISSUED_FOR_CONSTRUCTION",
        "version_description": "S2E 版本",
        "record_snapshot_json": {},
        "signature_summary_json": {
            "steps": [
                {
                    "step_order": 1,
                    "sign_role": "DESIGNER",
                    "required": True,
                    "can_self_check": True,
                    "can_skip": False,
                }
            ]
        },
        "created_by": uuid.uuid4(),
    }
    fields.update(over)
    return S2AuxSeed(
        name="version",
        model=DeliverableVersion,
        pk_attr="version_id",
        fields=fields,
        refs={"deliverable_id": "main"},
    )


async def _prepare_checked_stream(
    db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> Any:
    """造一条 **CHECKED** 的流（`flash` / `sep-equip` 的输入流）。

    ⚠️ **批 S2g 起**：构造器搬到了**框架件** `guard_matrix_spec.prepare_stream`
    ⇒ ⇒ ⇒ 批 S2g 也要造同样形态的流（`streams` 族 14 条）
    ⇒ ⇒ ⇒ 两边**共用同一份** ⇒ ⇒ ⇒ 不会有「两份定义漂移」。

    ⚠️ **不能 ORM 直造**：`StreamService.create` 才会建出可计算的组分与
    状态点 ⇒ ⇒ ⇒ 直造的行会被 `check_calc_inputs` 拒
    （403 `STREAM_NOT_CHECKED` / 422 不可靠流）⇒ ⇒ ⇒ 正向对照**假红**。
    """
    return await prepare_stream(status="CHECKED")(db, project_id, workspace_id)


async def _prepare_report_file(
    db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID
) -> None:
    """在**存储根**里落一个真文件（`/download` 要真有文件才 200）。

    ⚠️ `ReportFile.file_path` 存的是**相对**存储根的相对路径
    ⇒ ⇒ ⇒ 文件必须真的在磁盘上 ⇒ ⇒ ⇒ 走 `paths.storage_root()`
    （**唯一**拼路径的地方）⇒ ⇒ ⇒ 不用 `settings.report_storage_dir` 拼第二份。
    """
    from app.services.report.paths import storage_root

    root = storage_root()
    root.mkdir(parents=True, exist_ok=True)
    (root / _REPORT_FILE_NAME).write_text("s2e", encoding="utf-8")
    return None


#: 报表文件在存储根里的**相对**文件名（`ReportFile.file_path`）。
_REPORT_FILE_NAME = "s2e-report.txt"


# ---------------------------------------------------------------------------
# 1) deliverables（8 条）
# ---------------------------------------------------------------------------


def _deliverable_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`deliverables` 族**（8 条）。

    ⚠️ **守卫码与端点自己的 404 同码**（都是 `DELIVERABLE_NOT_FOUND`
    —— `get_or_404` 与守卫刻意**逐字同形** ⇒ ⇒ ⇒ 枚举不出存在性）
    ⇒ ⇒ ⇒ 牙齿**全靠「记录真的在」**。
    ⚠️ `Deliverable` **没有** `workspace_id` 列 ⇒ ⇒ ⇒ `workspace=False`。
    """
    from app.models.deliverable import Deliverable, DeliverableVersion

    common: dict[str, Any] = {
        "model": Deliverable,
        "pk_attr": "deliverable_id",
        "workspace": False,
        "guard_code": "DELIVERABLE_NOT_FOUND",
        "main_refs": {"matrix_id": "matrix"},
    }
    return [
        S2Spec(
            method="GET",
            path="/deliverables/{deliverable_id}",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/deliverables/{deliverable_id}/versions",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(),
            post_seeds=(_version_seed(),),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/deliverables/{deliverable_id}/versions/{rev}/snapshot",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(),
            # ⚠️ `{rev}` 是**固定**路径参数 ⇒ ⇒ ⇒ 必须显式给
            # ⇒ ⇒ ⇒ 否则 URL 里留着花括号 ⇒ ⇒ ⇒ FastAPI 422 ⇒ ⇒ ⇒ 断言假绿。
            fixed_params={"rev": "1"},
            post_seeds=(_version_seed(),),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/deliverables/{deliverable_id}/issue",
            param="deliverable_id",
            fields=_deliverable_fields(),
            body={"version_purpose": "ISSUED_FOR_CONSTRUCTION"},
            # ⚠️ **绑定种子**（`issue` 的 `_assert_matrix_bound` 前置）
            pre_seeds=(_matrix_seed(), _binding_seed()),
            zero_write="row+count",
            zero_write_model=DeliverableVersion,
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/deliverables/{deliverable_id}/sign-step",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            # ⚠️ `sign_step` 要求交付物在**签署中** ⇒ ⇒ ⇒ `PENDING`
            fields=_deliverable_fields(sign_status="PENDING", current_rev="1"),
            body={"step_index": 1, "decision": "SIGN"},
            body_from_aux={"version_id": "version"},
            post_seeds=(_version_seed(),),
            zero_write="row+count",
            zero_write_model=DeliverableVersion,
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/deliverables/{deliverable_id}/customer-approval/proxy",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(sign_status="PENDING", current_rev="1"),
            body={
                "file_path": "s2e-credential.pdf",
                "file_name": "s2e-credential.pdf",
                "file_type": "PDF",
                "approver_name": "S2E 客户",
                "approval_date": "2026-01-15",
                "approval_method": "EMAIL",
                # ⚠️ **故意不等于**操作者（token 里的 sub）
                # ⇒ ⇒ ⇒ 二次认证在进 LDAP **之前**就拒 ⇒ ⇒ ⇒ 401
                # ⇒ ⇒ ⇒ `SECONDARY_AUTH_FAILED`（正向对照停在业务层，
                # ⇒ ⇒ ⇒ 证明守卫放行了 ⇒ ⇒ ⇒ 不是守卫的 404）。
                "secondary_username": "s2e-someone-else",
                "secondary_password": "s2e-secret",
            },
            body_from_aux={"version_id": "version"},
            post_seeds=(_version_seed(),),
            zero_write="row+count",
            zero_write_model=DeliverableVersion,
            positive_status=401,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/deliverables/{deliverable_id}/progress",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(),
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="GET",
            path="/deliverables/{deliverable_id}/actions",
            param="deliverable_id",
            pre_seeds=(_matrix_seed(),),
            fields=_deliverable_fields(),
            positive_status=200,
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 2) cost-est（4 条）
# ---------------------------------------------------------------------------


def _cost_est_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`cost-est` 族**（4 条）。

    ⚠️ **守卫从「别的记录」反查项目**（`_guard_by_equipment` ⇒
    `EquipmentList.project_id`）⇒ ⇒ ⇒ 主记录 = `EquipmentList`
    ⇒ ⇒ ⇒ 请求体里的 `equipment_id` = **主记录的 PK**（`body_from_pk`）。
    ⚠️ **设备不存在 ⇒ 422 `COST_EST_EQUIPMENT_NOT_FOUND`**
    ⇒ ⇒ ⇒ 设备**必须**真的在 ⇒ ⇒ ⇒ 否则守卫**恒绿**（断言假绿）。
    ⚠️ **写面是 `CostEstResult`**（不是种子那张表）⇒ ⇒ ⇒
    `zero_write_model=CostEstResult` + `row+count`。
    """
    from app.models.calc import CostEstResult
    from app.models.equipment import EquipmentList

    common: dict[str, Any] = {
        "model": EquipmentList,
        "pk_attr": "equipment_id",
        "fields": {
            "type_code": "P-100",
            "equipment_name": "S2E 设备",
            "tag_number": "S2E-EQ-001",
        },
        # ⚠️ 守卫走**默认分支** ⇒ ⇒ 码 = `PROJECT_NOT_FOUND`（2026-12-12 · §1.2）
        "guard_code": "PROJECT_NOT_FOUND",
        "body_from_pk": ("equipment_id",),
        "zero_write": "row+count",
        "zero_write_model": CostEstResult,
    }
    return [
        S2Spec(
            method="POST",
            path="/cost-est/six-tenths-rule/calculate",
            param="",
            positive_status=200,
            body={
                "reference_cost": 1000.0,
                "reference_cepci": 100.0,
                "target_cepci": 110.0,
                "scaling_exponent": 0.6,
                "estimated_cost": 1500.0,
            },
            **common,
        ),
        S2Spec(
            method="POST",
            path="/cost-est/cepci-adjustment/calculate",
            param="",
            positive_status=200,
            body={
                "reference_cost": 1000.0,
                "reference_cepci": 100.0,
                "target_cepci": 110.0,
                "estimated_cost": 1100.0,
            },
            **common,
        ),
        S2Spec(
            method="POST",
            path="/cost-est/cost-correlation/calculate",
            param="",
            positive_status=200,
            body={
                "equipment_type": "PUMP",
                "scale_parameter": 1.5,
                "correlation_source": "s2e",
                "estimated_cost": 2000.0,
            },
            **common,
        ),
        S2Spec(
            method="POST",
            path="/cost-est/results",
            param="",
            positive_status=201,
            body={"estimated_cost": 1000.0},
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 3) imports（3 条）
# ---------------------------------------------------------------------------


def _imports_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`imports` 族**（3 条）。

    ⚠️ 守卫传的是 `not_found_code="SIM_IMPORT_NOT_FOUND"` + **字符串** message
    ⇒ ⇒ ⇒ 抛 `PcsError` ⇒ ⇒ ⇒ 信封码 = `SIM_IMPORT_NOT_FOUND`
    ⇒ ⇒ ⇒ 与端点自己的 404 **逐字同形**（码 + 文案）⇒ ⇒ ⇒ 不可区分。
    ⚠️ 2026-12-12 · §1.2 之前这里传的是 **dict** ⇒ ⇒ ⇒ 信封的 `message`
    ⇒ ⇒ ⇒ 成了 Python 字面量 ⇒ ⇒ ⇒ 本批已改成字符串（D12-C）。
    ⚠️ `preview-streams` **只对 `PREVIEW` 状态可读** ⇒ ⇒ ⇒
    种子状态必须是 `PREVIEW`（否则 410 `SIM_IMPORT_NOT_PREVIEW`）。
    """
    from app.models.sim_import import SimImport

    common: dict[str, Any] = {
        "model": SimImport,
        "pk_attr": "import_id",
        "fields": {
            "import_type": "PROII",
            "status": "PREVIEW",
            "source_file_name": "s2e.proii",
            "preview_streams_json": {},
            "created_by": uuid.uuid4(),
            "expires_at": datetime.now(UTC) + timedelta(days=1),
        },
        "guard_code": "SIM_IMPORT_NOT_FOUND",
        "positive_status": 200,
    }
    return [
        S2Spec(
            method="GET",
            path="/imports/{import_id}",
            param="import_id",
            **common,
        ),
        S2Spec(
            method="GET",
            path="/imports/{import_id}/preview-streams",
            param="import_id",
            **common,
        ),
        S2Spec(
            method="GET",
            path="/imports/{import_id}/warnings",
            param="import_id",
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 4) report（3 条）
# ---------------------------------------------------------------------------


def _report_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`report` 族**（3 条）。

    ⚠️ `ReportFile` **没有** `workspace_id` 列 ⇒ ⇒ ⇒ `workspace=False`；
    `project_id` **可空且无 FK** ⇒ ⇒ ⇒ 守卫在 `project_id is None` 时
    **整个跳过** ⇒ ⇒ ⇒ 必须显式给项目 ⇒ ⇒ ⇒ 否则守卫**恒绿**。
    ⚠️ `content_hash` **UNIQUE** ⇒ ⇒ ⇒ 三条规格各用各的哈希。
    ⚠️ `/download` 要**磁盘上真有那个文件** ⇒ ⇒ ⇒ `prepare` 落一个。
    """
    from app.models.report import ReportFile

    def _fields(tag: str) -> dict[str, Any]:
        return {
            "content_hash": f"s2e-hash-{tag}",
            "file_path": _REPORT_FILE_NAME,
            "file_format": "PDF",
            "size_bytes": 3,
            "status": "SUCCEEDED",
            "doc_no": "S2E-RPT-001",
            "rev": "0",
        }

    common: dict[str, Any] = {
        "model": ReportFile,
        "pk_attr": "report_file_id",
        "workspace": False,
        # ⚠️ 守卫带 `not_found_code="REPORT_FILE_NOT_FOUND"` ⇒ ⇒ 码 = 它
        "guard_code": "REPORT_FILE_NOT_FOUND",
        "prepare": _prepare_report_file,
        "positive_status": 200,
    }
    return [
        S2Spec(
            method="GET",
            path="/report/{report_file_id}/status",
            param="report_file_id",
            fields=_fields("status"),
            **common,
        ),
        S2Spec(
            method="GET",
            path="/report/{report_file_id}/download",
            param="report_file_id",
            fields=_fields("download"),
            **common,
        ),
        S2Spec(
            method="GET",
            path="/report/{report_file_id}/hash",
            param="report_file_id",
            fields=_fields("hash"),
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 5) flash（6 条）+ 6) sep-equip（1 条）
# ---------------------------------------------------------------------------


def _flash_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`flash` 族**（6 条：3 只算 + 3 保存）。

    ⚠️ **主记录是 `Stream`** ⇒ ⇒ ⇒ 必须走 `prepare`（`StreamService.create`）
    ⇒ ⇒ ⇒ 请求体里的 `stream_id` = 主记录的 PK（`body_from_pk`）。
    ⚠️ 守卫给了 `not_found_code="SIM_STREAM_NOT_FOUND"`
    ⇒ ⇒ ⇒ **守卫码可分辨**（端点自己的 404 也是它 ⇒ 仍同码）
    ⇒ ⇒ ⇒ 牙齿靠「记录真的在」。
    ⚠️ 流必须 **CHECKED** ⇒ ⇒ ⇒ 否则 403 `STREAM_NOT_CHECKED`。
    """
    from app.models.calc import FlashResult

    common: dict[str, Any] = {
        "model": None,  # ⚠️ 主记录由 `prepare` 返回 ⇒ 不走 ORM 直造
        "pk_attr": "stream_id",
        "fields": {},
        "guard_code": "SIM_STREAM_NOT_FOUND",
        "prepare": _prepare_checked_stream,
        "body_from_pk": ("stream_id",),
        "zero_write": "row+count",
        "zero_write_model": FlashResult,
        "positive_status": 200,
    }
    return [
        S2Spec(
            method="POST",
            path="/flash/calculate",
            param="",
            body={"calc_type": "PT_FLASH", "T_K": 335.0, "P_Pa": 1.0e6},
            **common,
        ),
        S2Spec(
            method="POST",
            path="/flash/results",
            param="",
            body={"calc_type": "PT_FLASH", "T_K": 335.0, "P_Pa": 1.0e6},
            **{**common, "positive_status": 201},
        ),
        S2Spec(
            method="POST",
            path="/flash/bubble",
            param="",
            body={"mode": "P", "value": 1.0e6},
            **common,
        ),
        S2Spec(
            method="POST",
            path="/flash/bubble/results",
            param="",
            body={"mode": "P", "value": 1.0e6},
            **{**common, "positive_status": 201},
        ),
        S2Spec(
            method="POST",
            path="/flash/dew",
            param="",
            body={"mode": "P", "value": 1.0e6},
            **common,
        ),
        S2Spec(
            method="POST",
            path="/flash/dew/results",
            param="",
            body={"mode": "P", "value": 1.0e6},
            **{**common, "positive_status": 201},
        ),
    ]


def _sep_equip_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`sep-equip` 族**（1 条）。

    ⚠️ **守卫是条件式**：`if _src_stream is not None and project_id is not None`
    ⇒ ⇒ ⇒ 流**必须存在且有项目** ⇒ ⇒ ⇒ 否则守卫整个跳过（恒绿）。
    ⚠️ 守卫用的是**默认**形状 ⇒ ⇒ ⇒ 守卫码 = `PROJECT_NOT_FOUND`（2026-12-12 · §1.2）。
    """
    from app.models.calc import SepEquipResult

    common: dict[str, Any] = {
        "model": None,
        "pk_attr": "stream_id",
        "fields": {},
        "body": {
            "device_type": "CYCLONE",
            "params": {
                "D_cylinder_m": 0.5,
                "D_exhaust_m": 0.25,
                "a_inlet_m": 0.2,
                "b_inlet_m": 0.1,
                "V_in_ms": 15.0,
                "rho_kg_m3": 1.2,
                "mu_pa_s": 1.8e-5,
                "rho_particle_kg_m3": 1100.0,
                "N_effective_turns": 5.0,
                "method": "LAPPLE",
            },
        },
        "body_from_pk": ("source_stream_id",),
        "guard_code": "PROJECT_NOT_FOUND",
        "prepare": _prepare_checked_stream,
        "zero_write": "row+count",
        "zero_write_model": SepEquipResult,
    }
    return [
        S2Spec(
            method="POST",
            path="/sep-equip/calculate",
            param="",
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/sep-equip/results",
            param="",
            positive_status=201,
            **common,
        ),
    ]


# ---------------------------------------------------------------------------
# 7) workflow-progress（1 条）
# ---------------------------------------------------------------------------


def _workflow_progress_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`workflow-progress`**（1 条）。

    ⚠️ **观测行先查、守卫后查** ⇒ ⇒ ⇒ 宿主行不存在 ⇒ **先** 404
    `WORKFLOW_NOT_FOUND` ⇒ ⇒ ⇒ 宿主必须存在 ⇒ ⇒ ⇒ `workflow_id`
    = **交付物 id**（`workflow_type=CHANGE_NOTICE` 的宿主是 `deliverables`）。
    ⚠️ 守卫码 `WORKFLOW_NOT_FOUND` ⇒ ⇒ ⇒ 与「工作流不存在」**同码**
    ⇒ ⇒ ⇒ 「无权」与「不存在」**不可分辨**（2026-12-12 · §1.2）。
    """
    from app.models.deliverable import Deliverable

    return [
        S2Spec(
            method="GET",
            path="/workflow-progress/{workflow_type}/{workflow_id}",
            param="workflow_id",
            fixed_params={"workflow_type": "CHANGE_NOTICE"},
            model=Deliverable,
            pk_attr="deliverable_id",
            fields=_deliverable_fields(),
            workspace=False,
            guard_code="WORKFLOW_NOT_FOUND",
            pre_seeds=(_matrix_seed(),),
            main_refs={"matrix_id": "matrix"},
            positive_status=200,
        )
    ]


# ---------------------------------------------------------------------------
# 8) workspaces（1 条）+ 9) equipment-list sync（1 条）
# ---------------------------------------------------------------------------


def _workspace_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`workspaces`**（1 条：`GET /workspaces/{id}`）。

    ⚠️ **主记录就是工作区本身** ⇒ ⇒ ⇒ `pk_from_workspace=True`
    ⇒ ⇒ ⇒ PK 是 `workspace_id`（不是别的 id）。
    ⚠️ **守卫是 `require_workspace_access_or_404`** ⇒ ⇒ ⇒ 抛
    `WorkspaceNotFoundError` ⇒ ⇒ ⇒ 码 = `WORKSPACE_NOT_FOUND`
    ⇒ ⇒ ⇒ **可分辨**（与「工作区不存在」同形 ⇒ 枚举不出存在性）。
    ⚠️ **工作区必须 FORMAL 且挂了项目** ⇒ ⇒ ⇒ 否则按 owner 判
    ⇒ ⇒ ⇒ 「owner 本人」这条分支会让断言**恒真**。
    ⚠️ **这个 GET 会写**（`last_accessed_at`）⇒ ⇒ ⇒ 「零写入」必须
    覆盖 **GET** ⇒ ⇒ ⇒ 否则「守卫前就写了」抓不到。
    """
    from app.models.project import Workspace

    return [
        S2Spec(
            method="GET",
            path="/workspaces/{workspace_id}",
            param="workspace_id",
            model=Workspace,
            pk_attr="workspace_id",
            fields={},
            workspace=False,
            pk_from_workspace=True,
            guard_code="WORKSPACE_NOT_FOUND",
            positive_status=200,
        )
    ]


def _equip_list_sync_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`POST /equipment-list/{id}/sync`**（1 条）。

    ⚠️ **守卫查两处**：① 设备行（`check_record_access_or_404`）
    ② 源记录的项目（`_guard_source_project`）⇒ ⇒ ⇒ 负向用例里
    ① 先拒 ⇒ ⇒ ⇒ 404。
    ⚠️ **源记录必须 CHECKED** ⇒ ⇒ ⇒ 拿一条 `PumpResult` 做 aux 种子。
    ⚠️ **正向要「更新」而不是「新建」**：源记录的 `tag_number` 必须与
    设备行一致 ⇒ ⇒ ⇒ 否则 sync 会**新建**一行 ⇒ ⇒ ⇒ `was_created=True`
    ⇒ ⇒ ⇒ 且设备行的快照不变 ⇒ ⇒ ⇒ 「零写入」断言会**假红**。
    ⚠️ `type_code` 的复合 FK 在 `equipment_type_project_id is None` 时
    **不生效**（MATCH SIMPLE）⇒ ⇒ ⇒ 不必造 `equipment_type_codes`。
    """
    from app.models.calc import PumpResult
    from app.models.equipment import EquipmentList

    return [
        S2Spec(
            method="POST",
            path="/equipment-list/{equipment_id}/sync",
            param="equipment_id",
            model=EquipmentList,
            pk_attr="equipment_id",
            fields={
                "type_code": "P",
                "equipment_name": "S2E 泵",
                "tag_number": "S2E-P-001",
            },
            body={
                "source_module": "PUMP",
                "source_service": "pump_service",
            },
            body_from_aux={"source_record_id": "pump"},
            pre_seeds=(
                S2AuxSeed(
                    name="pump",
                    model=PumpResult,
                    pk_attr="pump_id",
                    fields={
                        "tag_number": "S2E-P-001",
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
                ),
            ),
            guard_code="HTTP_404",
            zero_write="row+count",
            positive_status=200,
        )
    ]


# ---------------------------------------------------------------------------
# 9) equipment-list power-reference（1 条）
# ---------------------------------------------------------------------------


def _equipment_power_reference_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`PATCH /equipment-list/{equipment_id}/power-reference`**（1 条）。

    ⚠️ 守卫同时查设备行与项目授权；无权与设备不存在同为 404（`HTTP_404`）。
    ⚠️ 正向用空串清除引用 ⇒ 不依赖 BEDD 生效文档，且行不发生实际变化。
    """
    from app.models.equipment import EquipmentList

    return [
        S2Spec(
            method="PATCH",
            path="/equipment-list/{equipment_id}/power-reference",
            param="equipment_id",
            model=EquipmentList,
            pk_attr="equipment_id",
            fields={
                "type_code": "P",
                "equipment_name": "S2E 泵",
                "tag_number": "S2E-PWR-001",
            },
            body={"electrical_spec_key": ""},
            guard_code="HTTP_404",
            zero_write="row",
            positive_status=200,
        )
    ]


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------

#: 批 S2e 的 **27** 条规格。
S2E_SPECS: list[S2Spec] = (
    _deliverable_specs()
    + _cost_est_specs()
    + _imports_specs()
    + _report_specs()
    + _flash_specs()
    + _sep_equip_specs()
    + _workflow_progress_specs()
    + _workspace_specs()
    + _equip_list_sync_specs()
    + _equipment_power_reference_specs()
)
