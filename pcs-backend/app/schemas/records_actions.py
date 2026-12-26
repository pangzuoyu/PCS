"""records 写端点的请求/响应 schema（P9A B4）。

`records.py` 既有 6 个端点全是 `response_model=dict`（TODO-039/041 的既有债，
**本轮不动**）。本文件是新端点的契约面，与 `app/schemas/records.py` 分开 ——
同一个模块里混着「零裸字段的新契约」和「裸 dict 的旧债」，读者会以为前者也不保证。

P9A-DLV-010：每个响应模型**显式声明**，禁止 `dict` / `object`。
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RecordActionResponse(BaseModel):
    """记录写动作的统一结果。

    四个字段对三个端点够用：`record_type` 让前端不必回查就知道操作了哪类记录，
    `from_status` / `to_status` 让「为什么状态变了」在响应里自证。
    """

    record_type: str = Field(description="RECORD_TYPE_REGISTRY 的键，如 PipingResult")
    record_id: uuid.UUID
    from_status: str = Field(description="动作前的 sign_status")
    to_status: str = Field(description="动作后的 sign_status")


class ObsoleteRequest(BaseModel):
    """弃用记录（ADR-0009）。理由必填 —— 空理由的弃用事后无从追溯为什么作废。"""

    reason: str = Field(min_length=1, max_length=200)


class ChangeActionRequest(BaseModel):
    """变更动作（发起变更 / 提交变更完成 / 放弃变更）的请求体。

    ⚠️ **为什么不用 `ObsoleteRequest`**（TODO-084 第 5 条）：那些端点此前复用
    「弃用记录」的请求体 ⇒ 生成的 OpenAPI 里，「发起变更」的入参类型名叫
    **`ObsoleteRequest`** ⇒ 前端类型里也是 ⇒ 读契约的人会把「发起变更」
    误读成「弃用」。

    ⚠️ 字段与约束**与 `ObsoleteRequest` 完全相同**（只有 `reason`）⇒
    这是一次**纯改名**：请求体形状、校验、行为**零变化** ⇒ 线上兼容。
    """

    reason: str = Field(min_length=1, max_length=200)


class RequestReversalRequest(BaseModel):
    """发起撤销申请（ADR-0002）。理由必填，同上。"""

    reason: str = Field(min_length=1, max_length=500)


#: 撤销裁决 2 值。APPROVE 与 REJECT 是**相反动作**，两个分支都要能走通 ——
#: 只接通 approve 的半成品会让「拒绝撤销」永远 500，记录卡在 REVERSAL_PENDING。
ReversalDecision = Literal["APPROVE", "REJECT"]


class ReversalDecisionRequest(BaseModel):
    """撤销裁决（ADR-0010：3 级 REVIEWER / 4 级 APPROVER）。"""

    decision: ReversalDecision
    reason: str = Field(default="", max_length=500)


#: ApprovalRole 7 值，逐字取自 `app/models/project.py:154` 的列注释。
#: 该词表此前只存在于注释里 —— 与 P9A 交付物的 VersionPurpose 同一个形状
#: （词表不在类型里 → 调用方猜 → 猜错静默）。
ApprovalRole = Literal[
    "DESIGNER",
    "CHECKER",
    "REVIEWER",
    "APPROVER",
    "SYSTEM_ADMIN",
    "PROCESS_CONTROLLER",
    "DATA_ADMIN",
]


class SubmitApprovalRequest(BaseModel):
    """提交送审（DRAFT / CHECK_REJECTED → IN_APPROVAL）。

    ## ⚠️ **契约破坏性变更**（TODO-054 · R-17 · P9B-2）

    原先请求体收 `approval_role` + `approval_depth`（由**客户端**决定谁该批、
    批几级）⇒ 现在**不再收**：批准链由**后端**从项目绑定的 `module='RECORD'`
    签署矩阵推导（`SignatureMatrixService.resolve_project_matrix`）。

    ⇒ `extra="forbid"`：多传旧字段 ⇒ **422**（而不是静默忽略）——
    静默忽略会让调用方以为自己传了角色，实际生效的是矩阵里的角色 ⇒
    「我明明选了 APPROVER」却吃 403。

    `reason` 是送审说明（可选）。
    """

    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(
        default=None, max_length=500, description="送审说明（可选）"
    )


class SubmitApprovalResponse(BaseModel):
    """提交结果。"""

    model_config = ConfigDict(from_attributes=True)

    record_type: str
    record_id: uuid.UUID
    from_status: str
    to_status: str
    approval_step: int
    approval_depth: int
    approval_role: str


#: 批准裁决 2 值。PASS 与 REJECT 相反，两个分支都要能走通。
ApprovalDecision = Literal["PASS", "REJECT"]


class ApprovalStepRequest(BaseModel):
    """推进/退回当前批准步骤。"""

    decision: ApprovalDecision
    reason: str = Field(default="", max_length=500)


class ApprovalStepResponse(BaseModel):
    """推进结果。`approval_step` / `approval_depth` 是「Step n/N」进度条的数据源。"""

    record_type: str
    record_id: uuid.UUID
    from_status: str
    to_status: str
    approval_step: int
    approval_depth: int


class CommentCreateRequest(BaseModel):
    r"""新增批注。

    `body` 额外拒纯空白（`"   "`）：`min_length=1` 拦不住它，
    而一屏空行等于这一屏没内容 —— 却会让人以为「有人回过」。

    用 `field_validator` 而不是正则约束：Pydantic 的 Rust regex **不支持
    look-ahead**（`^(?!\s*$).+` 会直接 SchemaError），正着写又拦不住尾部空白。
    """

    body: str = Field(min_length=1, max_length=5000)

    @field_validator("body")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("批注内容不能为空白")
        return stripped


class CommentResponse(BaseModel):
    """单条批注。字段集合被 `test_comment_response_has_no_bare_fields` 钉死。"""

    model_config = ConfigDict(from_attributes=True)

    comment_id: uuid.UUID
    record_type: str
    record_id: uuid.UUID
    body: str
    author_id: uuid.UUID
    created_at: datetime


class CommentListResponse(BaseModel):
    """批注列表 + 总数（总数单独查而不复用 len(items) —— 列表有 limit）。"""

    items: list[CommentResponse]
    total: int


# ---------------------------------------------------------------------------
# 变更单（TODO-068 · P9A-DLV-011 T4）
# ---------------------------------------------------------------------------

#: 变更类型 7 值（spec V1.0 §4；与 `ChangeType` 枚举逐字一致）。
ChangeType = Literal[
    "DATA_CORRECTION",
    "PROCESS_CHANGE",
    "UPSTREAM_CHANGE",
    "CLIENT_COMMENT",
    "RECORD_CANCELLATION",
    "CHANGE_REVERSAL",
    "OTHER",
]

#: 触发来源 2 值（MANUAL / UPSTREAM_CHANGE）。
TriggeredBy = Literal["MANUAL", "UPSTREAM_CHANGE"]


class ChangeNoticeRequest(BaseModel):
    """发起变更单的请求体。

    ⚠️ **只收变更单特有字段**（ADR-0008：change_type / reason / triggered_by
    在 1:1 扩展表 `change_notice_details`）；记录是谁由路径里的
    `{module}/{record_id}` 决定 ⇒ 不在请求体里重复。
    """

    change_type: ChangeType = Field(description="7 值变更类型")
    reason: str = Field(min_length=1, max_length=2000, description="变更原因")
    triggered_by: TriggeredBy = Field(default="MANUAL")
    record_ids: list[uuid.UUID] | None = Field(
        default=None,
        description=(
            "本次变更影响的**全部**记录（TODO-078：一次变更常影响多条记录）"
            "—— **必须包含**路径里的 `{record_id}`；不给 = 只有路径那条"
            "（单记录 = 旧行为）"
        ),
    )


class ChangeNoticeDetailResponse(BaseModel):
    """变更单扩展行（`change_notice_details`）。"""

    detail_id: uuid.UUID
    change_type: str
    reason: str
    triggered_by: str
    source_record_type: str | None = None


class ChangeNoticeCancelResponse(BaseModel):
    """作废变更单的结果（字段集合被 `test_change_notice_response_has_no_bare_fields` 钉死）。"""

    deliverable_id: str
    doc_no: str
    record_type: str
    record_id: str
    sign_status: str


class ChangeNoticeOpenResponse(BaseModel):
    """该记录当前**开着**的变更单摘要（读口）。

    ⚠️ **没有**开着的变更单 ⇒ `has_open_notice=False` 且其余字段为 None
    —— **不用 404 表达「没有」**（404 是「端点/资源不存在」，拿它当控制流
    会让前端到处 try/catch）。
    """

    record_type: str
    record_id: str
    has_open_notice: bool
    deliverable_id: str | None = None
    version_id: str | None = None
    doc_no: str | None = None
    sign_status: str | None = None
    title: str | None = None


class ChangeNoticeResponse(BaseModel):
    """建单结果。字段集合被 `test_change_notice_response_has_no_bare_fields` 钉死。

    `version_id` 是**签署时要用的那个版本**（变更单的 3 级矩阵作用在它身上），
    `workflow_id` 是观测工作流的 id（= 变更单自己的 deliverable_id）。
    """

    deliverable_id: uuid.UUID
    version_id: uuid.UUID
    workflow_id: uuid.UUID
    matrix_id: uuid.UUID
    project_id: uuid.UUID
    doc_no: str
    title: str
    sign_status: str = Field(description="建单后 = PENDING（进签署中）")
    detail: ChangeNoticeDetailResponse


class PendingApprovalItem(BaseModel):
    """待当前用户审批（或系统管理员可见）的一条记录摘要。"""

    record_type: str
    record_id: uuid.UUID
    project_id: uuid.UUID
    identifier: str | None = None
    sign_status: str
    approval_role: str | None = None
    approval_step: int = 1
    approval_depth: int = 1
    created_by: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PendingApprovalListResponse(BaseModel):
    items: list[PendingApprovalItem]
    total: int
