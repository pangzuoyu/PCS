"""记录送审（DRAFT / CHECK_REJECTED → IN_APPROVAL）的共用 service。

`records_actions.submit_approval` 与 BEDD 版本创建共用同一段逻辑：
从项目绑定的 RECORD 签署矩阵推导批准链（提交时冻结快照）、自审拦截、
再走 9 态状态机的 `SUBMIT_FOR_CHECK`。

工作区门禁（FORMAL）由调用方（api 层）在送审前做，避免 services → api 反向依赖。
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import StateTransition
from app.services.exceptions import PcsError
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.state_machine import (
    InvalidTransition,
    NoModification,
    RoleForbidden,
    StateMachineService,
)


async def submit_record_for_check(
    db: AsyncSession,
    *,
    record: Any,
    actor_user_id: uuid.UUID,
    actor_role: str,
    reason: str = "",
) -> None:
    """把记录送审（快照冻结 + 自审拦截 + 状态迁移）。

    抛 PcsError（与 records_actions 端点原有错误码一致）：
    - 422 RECORD_APPROVAL_MATRIX_NOT_BOUND / SIGNATURE_MATRIX_EMPTY_CHAIN
    - 403 APPROVAL_SELF_REVIEW_FORBIDDEN
    - 403 RECORD_ROLE_FORBIDDEN
    - 409 RECORD_INVALID_TRANSITION / CHANGE_NO_MODIFICATION
    """
    matrix = await SignatureMatrixService.resolve_project_matrix(
        db, project_id=record.project_id, module=SignatureMatrixService.RECORD_MODULE
    )
    if matrix is None:
        raise PcsError(
            code="RECORD_APPROVAL_MATRIX_NOT_BOUND",
            message=(
                f"项目 {record.project_id} 没有绑定记录级签署矩阵（module='RECORD'）"
                "⇒ 无法推导批准链 ⇒ 请先在矩阵管理面绑定一份 ACTIVE 的 RECORD 矩阵"
            ),
            status=422,
        )
    steps = SignatureMatrixService.parse_steps(matrix)
    if not steps:
        raise PcsError(
            code="SIGNATURE_MATRIX_EMPTY_CHAIN",
            message=(
                f"项目 {record.project_id} 绑定的签署矩阵 {matrix.matrix_name!r} "
                "步骤为空 ⇒ 无法推导批准链（请修复矩阵定义）"
            ),
            status=422,
        )
    if actor_role in {s.sign_role for s in steps}:
        raise PcsError(
            code="APPROVAL_SELF_REVIEW_FORBIDDEN",
            message=(
                f"提交人自己的角色（{actor_role}）出现在批准链 "
                f"{[s.sign_role for s in steps]} 里 ⇒ 不允许自审"
            ),
            status=403,
        )

    record.approval_role = steps[0].sign_role
    record.approval_depth = len(steps)
    record.approval_step = 1
    record.approval_chain_snapshot = {
        "matrix_id": str(matrix.matrix_id),
        "matrix_name": matrix.matrix_name,
        "steps": [
            {"step_order": s.step_order, "sign_role": s.sign_role} for s in steps
        ],
        "submitted_by": str(actor_user_id),
        "submitted_by_role": actor_role,
    }
    try:
        await StateMachineService(db).transition(
            record=record,
            transition=StateTransition.SUBMIT_FOR_CHECK,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            reason=reason or None,
        )
    except RoleForbidden as e:
        raise PcsError(
            code="RECORD_ROLE_FORBIDDEN",
            message=f"角色 {actor_role} 不能执行 SUBMIT_FOR_CHECK",
            status=403,
        ) from e
    except NoModification as e:
        raise PcsError(
            code="CHANGE_NO_MODIFICATION",
            message=(
                f"记录自发起变更以来没有任何修改（哈希仍是 {e.baseline_hash}）"
                "⇒ 不能提交变更完成；若确实无需修改，请改用「放弃变更」"
            ),
            status=409,
        ) from e
    except InvalidTransition as e:
        raise PcsError(
            code="RECORD_INVALID_TRANSITION",
            message=f"{e.from_status} 不能执行 {e.transition}",
            status=409,
        ) from e
