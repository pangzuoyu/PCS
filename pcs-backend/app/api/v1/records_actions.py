"""records 写端点（P9A B4）—— `/records/{module}/{id}/<action>`。

## 为什么新建文件而不是往 `records.py` 里加

`records.py` 的 6 个既有端点全是 **piping 专用**（`/piping/{pipe_id}/...`，
硬编码 `PipingResult`），而本 SPEC 的端点是 `/records/{module}/{id}/...`
**按模块参数化**（16+ 张结果表）。把新端点塞进去会让一个文件同时装
「piping 专用 + 模块参数化」两套形状，且那 6 个 `response_model=dict`
是 TODO-039/041 的既有债 —— 新代码贴着它放，容易被读成「这里也不保证零裸字段」。

## `{module}` 的唯一真值源

`calc_lineage.RECORD_TYPE_REGISTRY` 的键。**不另起注册表** —— 第二份
「模块 → 模型」映射就是第二个真相源，而它会与第一份漂移（本仓已吃过这类亏）。
⚠️ 该注册表的键**现在统一是类名**（TODO-055 · 2026-12-12 消解了
`PipingResult` / `CvResult` 混写的问题）⇒ ⇒ ⇒ `{module}` 的取值 = 类名
⇒ ⇒ ⇒ 改名是**破坏性**的（旧键不再认）⇒ ⇒ ⇒ 数据已由 `p10_017` 回填，
前后端**必须同批上线**。

## 角色集从哪来

三个被接线的 service **都不做角色校验**（注释自陈「角色校验交给签名矩阵层」）。
既然不走签名矩阵，端点层就必须补，补的依据用 `state_machine.TRANSITION_ROLES`
—— 仓库里已有的、同一套状态机事件的角色词表，而不是另发明一套 ACL。
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1._errors import WORKFLOW_ERRORS
from app.api.v1._guard import (
    check_project_access_or_404,
    check_record_access_or_404,
    require_formal_project_workspace,
)
from app.api.v1.config import _Actor, current_actor, require_roles
from app.core.enums import (
    AuditAction,
    RecordSignStatus9,
    StateTransition,
    to_value,
)
from app.core.errors import PcsError
from app.db.locking import build_record_for_update_stmt
from app.db.session import get_db
from app.models.record_comment import RecordComment
from app.models.system import AuditLog
from app.schemas.records_actions import (
    ApprovalStepRequest,
    ApprovalStepResponse,
    ChangeActionRequest,
    ChangeNoticeCancelResponse,
    ChangeNoticeDetailResponse,
    ChangeNoticeOpenResponse,
    ChangeNoticeRequest,
    ChangeNoticeResponse,
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    ObsoleteRequest,
    PendingApprovalItem,
    PendingApprovalListResponse,
    RecordActionResponse,
    RequestReversalRequest,
    ReversalDecisionRequest,
    SubmitApprovalRequest,
    SubmitApprovalResponse,
)
from app.services.audit_service import AuditService
from app.services.calc_lineage import RECORD_TYPE_REGISTRY
from app.services.change_notice_service import ChangeNoticeService
from app.services.record_cancellation_service import RecordCancellationService
from app.services.record_capabilities import (
    WORKFLOW_UNSUPPORTED,
    missing_workflow_columns,
    supports_state_workflow,
)
from app.services.record_submission import submit_record_for_check
from app.services.reversal_approval_service import ReversalApprovalService
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.state_machine import (
    TRANSITION_ROLES,
    InvalidTransition,
    NoModification,
    RoleForbidden,
    StateMachineService,
)

router = APIRouter(tags=["records"])

# 批注参与的角色 = 读记录的全部角色。批注是**任何能看这条记录的人**都能留的
# （评审、设计、专业负责人都会留意见），收窄到作者侧会让「发现问题却不能说」
# 变成绕过系统的私下沟通 —— 那正好是批注要解决的事。
_COMMENT_ROLES = ("DESIGNER", "PROCESS_CONTROLLER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN")


def resolve_record_model(module: str, *, need_mixin: bool = True) -> type[Any]:
    """`{module}` 路径段 → ORM 模型。

    两道检查，缺一不可：

    1. **在不在注册表里** —— 不在 ⇒ 422 `RECORD_MODULE_UNKNOWN`。
       422 而不是 404：模块名是**请求形状**的一部分（不是资源 id），
       404 会让调用方以为「这个记录不存在」而重试同一个错请求。
    2. **列够不够** —— `RECORD_TYPE_REGISTRY` 混着几张**列不齐**的表
       （`CostEstResult` / `TwoPhaseResult` 连 `project_id` 都没有，
       `ProjectCalculationStandardProfile` 没有 `sign_status`）。
       只做第 1 道检查的话，它们会一路走到守卫再抛
       500「Record missing project_id (guard misconfigured)」——
       把开发者字符串端给用户，且不告诉他真正该说的话：
       「这种记录不参与 9 态工作流」。
       ⇒ 422 `RECORD_MODULE_UNSUPPORTED`，**并在报文里点名缺哪些列**。

    Args:
        need_mixin: True = 该端点建立在 9 态记录上（obsolete / 撤销 /
            放弃变更 / 送审 / 批步骤）；False = 只需要 `project_id`
            （批注：任何有归属项目的记录都能留言）。
    """
    model: Any = RECORD_TYPE_REGISTRY.get(module)
    if model is None:
        raise PcsError(
            code="RECORD_MODULE_UNKNOWN",
            message=(
                f"未知记录类型 {module!r}；"
                f"可用值见 calc_lineage.RECORD_TYPE_REGISTRY（{len(RECORD_TYPE_REGISTRY)} 类）"
            ),
            status=422,
        )
    if not supports_state_workflow(model, need_workflow=need_mixin):
        missing = missing_workflow_columns(model) or ["project_id"]
        hint = WORKFLOW_UNSUPPORTED.get(module)
        raise PcsError(
            code="RECORD_MODULE_UNSUPPORTED",
            message=(
                f"记录类型 {module!r} 不参与 9 态工作流"
                f"（缺列：{', '.join(missing)}）"
                + (f"；{hint}" if hint else "")
            ),
            status=422,
        )
    return model


def _locked_select(model: Any, record_id: uuid.UUID) -> Any:
    """加锁取行用的 SELECT —— **单独抽出来**是为了让方言级测试能钉住它。

    ## 为什么必须抽出来（评审 #1）

    `with_for_update()` 在 SQLite 上被**方言省略**（单测里等于压根没有锁）
    ⇒ 只能靠「用 PG 方言编译这条语句、断言 SQL 里含 `FOR UPDATE`」来钉住
    机制。若把 select 写在 `load_record` 里，测试只能**照抄**一遍
    ⇒ 照抄的那份与生产代码可以各改各的 ⇒ 删掉锁、测试照样绿。

    `populate_existing` ⇒ 绕过 identity map 读到**已提交**的新状态
    （第二个并发事务阻塞到第一个提交后，必须重读）。

    ⚠️ **加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    （TODO-119）⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是
    `app/db/locking.py` ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。

    ⚠️ **本体已搬到共用核心** `app/db/locking.py::build_record_for_update_stmt`
    （TODO-253：变更单关记录也要这个形状 ⇒ 两处各写各的 = **分叉本身就是缺陷**）
    ⇒ ⇒ ⇒ 本函数只做**转发** ⇒ ⇒ ⇒ 唯一实现。
    """
    return build_record_for_update_stmt(model, record_id)


async def load_record(
    db: AsyncSession,
    *,
    module: str,
    record_id: uuid.UUID,
    actor: _Actor,
    need_mixin: bool = True,
    for_update: bool = False,
) -> Any:
    """解析模块 → 取行 → 项目鉴权（无权 404）。

    `for_update=True` ⇒ `SELECT ... FOR UPDATE` + `populate_existing`：
    - PG 上**行锁**串行化并发写同一行（第二个事务阻塞到第一个提交，
      且绕过 identity map 读到**已提交**的新状态）；
    - SQLite（单测）无 FOR UPDATE ⇒ 语法被方言省略，靠共享连接的
      语句级串行 + `populate_existing` 尽力复读。

    ⚠️ 行锁的**机制**由 `tests/api/v1/test_record_approval_chain.py::
    test_locking_select_emits_for_update_on_postgres`（方言级 SQL 断言）
    + `::test_write_paths_request_row_lock`（接线断言）钉住 ——
    本仓单测跑在 SQLite 上，**测不出** PG 上的并发结果（一胜一拒）。
    """
    model = resolve_record_model(module, need_mixin=need_mixin)
    if for_update:
        record = (
            await db.execute(_locked_select(model, record_id))
        ).scalar_one_or_none()
    else:
        record = await db.get(model, record_id)
    if record is None:
        raise PcsError(
            code="RECORD_NOT_FOUND",
            message=f"{module} 记录 {record_id} 不存在",
            status=404,
        )
    await check_record_access_or_404(
        db, user_id=actor.user_id, record=record, actor_roles=actor.roles,
        # ⚠️ **逐字同形**（TODO-187b）—— 「记录不存在」与「无权访问」必须**同一条**
        # ⇒ ⇒ 否则无权者能靠文案**枚举出记录是否存在**（本 helper 被**所有**记录
        # 写面端点共用 ⇒ ⇒ 改这一处 ⇒ ⇒ 那一族全对齐）。
        not_found_code="RECORD_NOT_FOUND",
        not_found_message=f"{module} 记录 {record_id} 不存在",
    )
    return record


def _roles_for(*transitions: StateTransition) -> tuple[str, ...]:
    """按状态机事件表取角色并集（service 层不校验，端点层必须补）。"""
    allowed: set[str] = set()
    for transition in transitions:
        allowed |= TRANSITION_ROLES[transition]
    return tuple(sorted(allowed))


async def _transition(
    db: AsyncSession,
    *,
    record: Any,
    transition: StateTransition,
    actor: _Actor,
    reason: str = "",
) -> None:
    """走 9 态状态机并把它的两个异常映射成 HTTP 语义。

    `RoleForbidden` → 403（角色不够）、`InvalidTransition` → 409（状态不对）。
    不映射的话它们会落到 FastAPI 的 500 兜底 —— 而「状态不对」是用户
    按错按钮的正常结果，不是系统故障；返回 500 会让前端弹「系统错误」
    而不是「这一步现在不能批」。
    """
    try:
        await StateMachineService(db).transition(
            record=record,
            transition=transition,
            actor_user_id=actor.user_id,
            actor_role=actor.role,
            reason=reason or None,
        )
    except RoleForbidden as e:
        raise PcsError(
            code="RECORD_ROLE_FORBIDDEN",
            message=f"角色 {actor.role} 不能执行 {transition.value}",
            status=403,
        ) from e
    except NoModification as e:
        # ⚠️ 「提交变更完成」但**什么都没改**（TODO-077）⇒ 409。
        # 不映射的话会落到 500 兜底 —— 而这是用户「忘了改数据」或「改完又改回去」
        # 的**正常结果**，不是系统故障（该做的是「放弃变更」，不是重试）。
        raise PcsError(
            code="CHANGE_NO_MODIFICATION",
            message=(
                f"记录自发起变更以来没有任何修改（哈希仍是 {e.baseline_hash}）"
                f"⇒ 不能提交变更完成；若确实无需修改，请改用「放弃变更」"
            ),
            status=409,
        ) from e
    except InvalidTransition as e:
        raise PcsError(
            code="RECORD_INVALID_TRANSITION",
            message=f"{e.from_status} 不能执行 {e.transition}",
            status=409,
        ) from e


def _response(module: str, record_id: uuid.UUID, result: dict[str, Any]) -> RecordActionResponse:
    return RecordActionResponse(
        record_type=module,
        record_id=record_id,
        from_status=str(result.get("from", "")),
        to_status=str(result.get("to", "")),
    )


def _record_identifier(record: Any) -> str | None:
    for attr in ("tag_number", "line_no", "version_no", "name", "code"):
        value = getattr(record, attr, None)
        if value not in (None, ""):
            return str(value)
    return None


@router.get(
    "/records/pending-approvals",
    response_model=PendingApprovalListResponse,
    responses=WORKFLOW_ERRORS,
    summary="列出当前用户可审批的在途记录",
)
async def list_pending_approvals(
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
    project_id: uuid.UUID = Query(...),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PendingApprovalListResponse:
    """跨全部支持 9 态工作流的记录表，列出本项目 IN_APPROVAL 记录。

    仅校对/审核/系统管理员可见；非管理员只看到 approval_role 匹配自己角色
    （或历史行未写入 approval_role）的记录。用于计算模块（闪蒸、管道、泵等）
    没有独立列表页时也能找到待审内容。
    """
    require_roles(actor, "CHECKER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN")
    await check_project_access_or_404(
        db,
        user_id=actor.user_id,
        project_id=project_id,
        actor_roles=list(actor.roles),
    )
    items: list[PendingApprovalItem] = []
    is_admin = actor.role == "SYSTEM_ADMIN"
    for record_type, model in RECORD_TYPE_REGISTRY.items():
        if not supports_state_workflow(model):
            continue
        pk_name = sa_inspect(model).primary_key[0].name
        stmt = select(model).where(
            model.project_id == project_id,
            model.sign_status == RecordSignStatus9.IN_APPROVAL,
        )
        if not is_admin:
            stmt = stmt.where(
                or_(model.approval_role == actor.role, model.approval_role.is_(None))
            )
        records = (await db.execute(stmt)).scalars().all()
        for record in records:
            items.append(
                PendingApprovalItem(
                    record_type=record_type,
                    record_id=getattr(record, pk_name),
                    project_id=record.project_id,
                    identifier=_record_identifier(record),
                    sign_status=to_value(record.sign_status),
                    approval_role=record.approval_role,
                    approval_step=record.approval_step or 1,
                    approval_depth=record.approval_depth or 1,
                    created_by=record.created_by,
                    created_at=record.created_at,
                    updated_at=record.updated_at,
                )
            )
    items.sort(
        key=lambda item: (item.updated_at or item.created_at).timestamp()
        if (item.updated_at or item.created_at)
        else 0.0,
        reverse=True,
    )
    total = len(items)
    return PendingApprovalListResponse(items=items[offset : offset + limit], total=total)


@router.post(
    "/records/{module}/{record_id}/obsolete",
    response_model=RecordActionResponse,
    summary="弃用记录（已绑定者须走变更单）",
    responses=WORKFLOW_ERRORS,
)
async def obsolete_record(
    module: str,
    record_id: uuid.UUID,
    body: ObsoleteRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """直接弃用记录（ADR-0009：未绑定免凭证 OBSOLETE）。

    已对外生效的记录（被一张 **APPROVED** 的交付物绑定）返 409 —— 它必须走
    `change_type=RECORD_CANCELLATION` 的变更单（ADR-0002）。
    弃用是状态迁移**不是删除**：行还在，只有 sign_status 变了 ——
    「这行曾经存在过、什么时候被谁作废的」要能查。
    """
    require_roles(actor, *_roles_for(StateTransition.OBSOLETE))
    model = resolve_record_model(module)
    await load_record(db, module=module, record_id=record_id, actor=actor)
    result = await RecordCancellationService.obsolete(
        db,
        record_id=record_id,
        actor=actor,
        reason=body.reason,
        record_table=model,
    )
    await db.commit()
    return _response(module, record_id, result)


@router.post(
    "/records/{module}/{record_id}/request-reversal",
    response_model=RecordActionResponse,
    summary="发起撤销申请（CHANGED → REVERSAL_PENDING）",
    responses=WORKFLOW_ERRORS,
)
async def request_reversal(
    module: str,
    record_id: uuid.UUID,
    body: RequestReversalRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """发起撤销（ADR-0002：仅 CHANGED 且未锁定可发起）。

    已对外生效（锁定）的记录只能走变更单，不能走撤销。
    """
    require_roles(actor, *_roles_for(StateTransition.REQUEST_REVERSAL))
    model = resolve_record_model(module)
    await load_record(db, module=module, record_id=record_id, actor=actor)
    result = await ReversalApprovalService.request_reversal(
        db,
        record_id=record_id,
        actor=actor,
        reason=body.reason,
        record_table=model,
    )
    await db.commit()
    return _response(module, record_id, result)


@router.post(
    "/records/{module}/{record_id}/reversal-decision",
    response_model=RecordActionResponse,
    summary="撤销裁决（批准 → CHECKED / 拒绝 → 维持 CHANGED）",
    responses=WORKFLOW_ERRORS,
)
async def reversal_decision(
    module: str,
    record_id: uuid.UUID,
    body: ReversalDecisionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """批准或拒绝撤销申请（ADR-0010）。

    两个分支都实现：只接通 approve 的半成品会让「拒绝撤销」永远 500，
    记录卡在 REVERSAL_PENDING 谁也动不了，而用户只看到「按了拒绝，什么都没发生」。
    """
    require_roles(
        actor,
        *_roles_for(StateTransition.APPROVE_REVERSAL, StateTransition.REJECT_REVERSAL),
    )
    model = resolve_record_model(module)
    await load_record(db, module=module, record_id=record_id, actor=actor)
    if body.decision == "APPROVE":
        result = await ReversalApprovalService.approve_reversal(
            db, record_id=record_id, actor=actor, record_table=model
        )
    else:
        result = await ReversalApprovalService.reject_reversal(
            db,
            record_id=record_id,
            actor=actor,
            reason=body.reason,
            record_table=model,
        )
    await db.commit()
    return _response(module, record_id, result)


async def _next_approval_role(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    step_index: int,
    fallback: str | None,
    snapshot: dict | None = None,
) -> str | None:
    """批准链第 `step_index` 步该谁批（1 起）—— **快照优先**（评审 #1）。

    - 有 `snapshot` 且快照里有 `steps`（submit 时冻结的链）⇒ **只读快照**：
      中途重绑矩阵 / 矩阵被禁用 / 矩阵行被删，都**不再影响**已提交记录的链
      （与交付物侧 `_steps_for_version` 同构）。
    - 快照**没有** `steps` ⇒ 回退实时矩阵。两种情形：
      (a) 完全没有快照（修法上线前已 IN_APPROVAL 的存量行）；
      (b) 存量行首次触达时冻结的快照只记了 `submitted_by`、没记 steps
      （当时的矩阵查不到 / 非 ACTIVE ⇒ 冻不了链）。

    ⚠️ **矩阵查不到 ⇒ 保留原角色**（`fallback`），**不**静默清空 ——
    清空后 `record.approval_role` 为空 ⇒ 端点的角色闸会**放行任何人**
    （判据是 `if record.approval_role and ...`）⇒ 任何人都能批这一步。

    ⚠️ 快照里取不到该步（链比步骤短，理论不可达——快照随 depth 一起写）
    ⇒ 同上保留原角色 ⇒ 链条**响亮卡住**（`APPROVAL_ROLE_MISMATCH`），
    而不是「放行给任何人」。
    """
    if snapshot and snapshot.get("steps"):
        steps = snapshot["steps"]
        if step_index < 1 or step_index > len(steps):
            return fallback
        role = steps[step_index - 1].get("sign_role")
        return role or fallback
    matrix = await SignatureMatrixService.resolve_project_matrix(
        db, project_id=project_id, module=SignatureMatrixService.RECORD_MODULE
    )
    if matrix is None:
        return fallback
    steps = SignatureMatrixService.parse_steps(matrix)
    if step_index < 1 or step_index > len(steps):
        return fallback
    return steps[step_index - 1].sign_role


async def _submitter_from_audit(
    db: AsyncSession, *, record: Any, record_id: uuid.UUID
) -> tuple[uuid.UUID | None, str | None]:
    """从**审计流水**反推当初的提交人（`user_id`, `role`）。

    ## 为什么需要它（评审 #9）

    批准链快照（`approval_chain_snapshot`）是 **p9_014** 才有的列 ⇒
    迁移落地**前**就在审批中的存量行 `IS NULL` ⇒ 拿不到 `submitted_by`
    ⇒ 每步的「提交人不得批自己的记录」二次断言对它们**整段失效**
    ⇒ 委员会裁决的「每个 step re-assert submitter」在这条路径上没落地。

    ⇒ 从 `RECORD_TRANSITION` 审计行把提交人捞回来 —— 状态机每次转移都写
    一行（`detail.transition` / `detail.role` / `user_id`），而进入
    `IN_APPROVAL` 的转移**只有** `SUBMIT_FOR_CHECK` 一个
    （`state_machine.ALLOWED_TRANSITIONS`）。

    ⚠️ **取最后一条**，不是第一条：一条记录可以被「送审 → 驳回 → 再送审」
    （`SUBMIT_FOR_CHECK` → `REJECT_CHECK` → `SUBMIT_FOR_CHECK`）⇒ 流水里
    有**多条** SUBMIT_FOR_CHECK ⇒ **当前这一轮**的提交人是**最后**那条。
    取错一条 ⇒ 用上一轮的人当提交人 ⇒ **本轮提交人就能批自己的记录**
    （正是本条要堵的绕过）。

    ⚠️ `detail_json` 是 JSONB，SQLite 单测没有 `->>` 运算符 ⇒ 过渡到
    Python 侧筛 `transition`（按 `resource_id` 收窄，量级个位数）。
    ⚠️ 排序用 `occurred_at`（PG 侧 = 事务时间戳，微秒精度 ⇒ 两次不同的请求
    必然不同 ⇒ 无并列）；SQLite 侧 `CURRENT_TIMESTAMP` 只到**秒** ⇒ 并列时
    按返回顺序取最后一条（等价于插入顺序）。
    """
    table = record.__mapper__.local_table.name
    rows = (
        await db.execute(
            select(AuditLog.user_id, AuditLog.detail_json)
            .where(
                AuditLog.action == AuditAction.RECORD_TRANSITION.value,
                AuditLog.resource_type == table,
                AuditLog.resource_id == str(record_id),
            )
            .order_by(AuditLog.occurred_at.asc())
        )
    ).all()
    submitter: tuple[uuid.UUID | None, str | None] = (None, None)
    for user_id, detail in rows:
        detail = detail or {}
        if detail.get("transition") == StateTransition.SUBMIT_FOR_CHECK.value:
            # ⚠️ **不 break** —— 要的是**最后**一条（见 docstring）
            submitter = (user_id, detail.get("role"))
    return submitter


async def _legacy_chain_snapshot(
    db: AsyncSession, *, record: Any, record_id: uuid.UUID, project_id: uuid.UUID
) -> dict[str, Any]:
    """给**无快照的存量行**造一条链快照（首次触达时冻结，见评审 #9）。

    - `submitted_by` / `submitted_by_role`：**从审计流水反推**（必需）——
      这是自审二次断言的依据；**查不到 ⇒ 响亮 409**（fail-closed），
      不放行「查不到就当没有提交人」（fail-open = 自审绕过）。
    - `steps`：存量行的**原链已不可知** ⇒ 取当前**实时矩阵**冻结下来 ——
      冻结后不再随矩阵改动漂移（比「一直跟着实时矩阵走」严格）。
      矩阵查不到 / 非 ACTIVE ⇒ 只记 `submitted_by`（链继续走实时矩阵，
      `_next_approval_role` 对没有 `steps` 的快照会回退实时矩阵）。

    ⚠️ 本函数**只读**，不写 `record` ⇒ 调用方可以先做 403 判定再落盘，
    不会留下「被拒的请求改了行」的脏状态。
    """
    submitter, submitter_role = await _submitter_from_audit(
        db, record=record, record_id=record_id
    )
    if submitter is None:
        raise PcsError(
            code="APPROVAL_SUBMITTER_UNKNOWN",
            message=(
                f"记录 {record_id} 在审批中，但审计流水里找不到送审记录"
                "（RECORD_TRANSITION / SUBMIT_FOR_CHECK）⇒ 提交人不明 ⇒ "
                "无法校验自审 ⇒ 拒绝推进（请撤回后重新送审）"
            ),
            status=409,
        )
    snapshot: dict[str, Any] = {
        "submitted_by": str(submitter),
        "submitted_by_role": submitter_role or "",
        "legacy": True,
    }
    matrix = None
    try:
        matrix = await SignatureMatrixService.resolve_project_matrix(
            db, project_id=project_id, module=SignatureMatrixService.RECORD_MODULE
        )
    except PcsError as e:
        # 矩阵绑着但不是 ACTIVE（409）⇒ 冻不了链 ⇒ 只留提交人（自审仍有保护）
        if e.code != "SIGNATURE_MATRIX_NOT_ACTIVE":
            raise
    if matrix is not None:
        steps = SignatureMatrixService.parse_steps(matrix)
        if steps:
            snapshot["matrix_id"] = str(matrix.matrix_id)
            snapshot["matrix_name"] = matrix.matrix_name
            snapshot["steps"] = [
                {"step_order": s.step_order, "sign_role": s.sign_role} for s in steps
            ]
    return snapshot


@router.post(
    "/records/{module}/{record_id}/submit-approval",
    response_model=SubmitApprovalResponse,
    summary="提交送审（DRAFT / CHECK_REJECTED → IN_APPROVAL）",
    responses=WORKFLOW_ERRORS,
)
async def submit_approval(
    module: str,
    record_id: uuid.UUID,
    body: SubmitApprovalRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> SubmitApprovalResponse:
    """提交记录进入审批（DRAFT / CHECK_REJECTED → IN_APPROVAL）。

    ## 批准链从**项目绑定的 RECORD 矩阵**推导（TODO-054 · R-17）

    ⚠️ **契约破坏性变更**：请求体**不再收** `approval_role` / `approval_depth`
    ⇒ 谁该批、批几级由**服务器**说了算（客户端说了不算）。

    项目**没绑** RECORD 矩阵 ⇒ **422** `RECORD_APPROVAL_MATRIX_NOT_BOUND`
    （响亮失败，不是「默认深度 1」—— 静默降级会让用户以为走的是单级审批，
    而实际批准链是空的）。

    ## ⚠️ **批准链在提交时冻结**（评审 #1 · 委员会裁决：快照）

    本次提交会把当时的链（矩阵 id + 角色序列 + 提交人身份）冻进记录行的
    `approval_chain_snapshot` ⇒ **之后的每一步只读这份快照**，不再回查
    实时矩阵 ⇒ 中途重绑矩阵 / 矩阵被禁用 / 矩阵行被删，**都动不了**已提交
    记录的链。

    ## 自审防护

    提交人自己的全局角色出现在链里**任何一步** ⇒ 403
    `APPROVAL_SELF_REVIEW_FORBIDDEN`。
    ⚠️ 只挡第 1 步会留下一个洞：提交人在第 2 步自己批自己 ⇒ 快照里记了
    提交人，`approval-step` **每一步都再比对一次**。

    ## 错误码

    - 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND`：项目没绑 RECORD 矩阵
    - 422 `SIGNATURE_MATRIX_EMPTY_CHAIN`：绑定的矩阵步骤为空（脏数据）
    - 409 `SIGNATURE_MATRIX_NOT_ACTIVE`：绑定的矩阵不是 ACTIVE
    - 403 `APPROVAL_SELF_REVIEW_FORBIDDEN`：提交人的角色出现在链里
    - 403 `WORKSPACE_NOT_FORMAL`：记录在个人草稿区里，送审没有工程效力
    - 409 `RECORD_INVALID_TRANSITION`：当前状态不能送审
    """
    require_roles(actor, *_roles_for(StateTransition.SUBMIT_FOR_CHECK))
    # ⚠️ **行锁**（评审 #1 并发位）：并发 submit 必须一胜一拒 ——
    #    双 200 = 双快照/双审计写（后写覆盖先写）。
    record = await load_record(
        db, module=module, record_id=record_id, actor=actor, for_update=True
    )
    # ⚠️ **工作区门禁**（UI-SPEC §5.3「提交批准」）：个人草稿区里的送审没有
    #    工程效力，却会占用签署流程 ⇒ 403（TODO-076）。
    await require_formal_project_workspace(db, project_id=record.project_id)
    from_status = record.sign_status
    await submit_record_for_check(
        db,
        record=record,
        actor_user_id=actor.user_id,
        actor_role=actor.role,
        reason=body.reason,
    )
    await db.commit()
    return SubmitApprovalResponse(
        record_type=module,
        record_id=record_id,
        from_status=to_value(from_status),
        to_status=to_value(record.sign_status),
        approval_step=record.approval_step or 1,
        approval_depth=record.approval_depth,
        approval_role=record.approval_role or "",
    )


@router.post(
    "/records/{module}/{record_id}/approval-step",
    response_model=ApprovalStepResponse,
    summary="推进/退回当前批准步骤",
    responses=WORKFLOW_ERRORS,
)
async def approval_step(
    module: str,
    record_id: uuid.UUID,
    body: ApprovalStepRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> ApprovalStepResponse:
    """批当前这一步。

    深度耗尽（`approval_step >= approval_depth`）时走 `PASS_CHECK` → CHECKED，
    再往后批 409 —— 不静默继续，因为「第 4 级」在本仓没有依据。

    只有记录上的 `approval_role` 那个角色能批：矩阵把待批角色写进行里就是为了
    这个，不校验等于那列是装饰。

    ## ⚠️ **推进待批角色**（TODO-054 · R-17）

    批准链来自项目绑定的 RECORD 矩阵 ⇒ 中间步骤批完后必须把
    `approval_role` **推进到链上下一步的角色** ⇒ 否则第 2 步的角色永远
    匹配不上 `record.approval_role` ⇒ 403 `APPROVAL_ROLE_MISMATCH` ⇒
    链条卡死（这正是「深度 > 1 不可用」的根因）。

    ## ⚠️ **批准链来自 submit 时冻结的快照**（评审 #1 · 委员会裁决）

    链在 `submit-approval` 时冻结进 `approval_chain_snapshot`（矩阵 id +
    角色序列 + 提交人身份）⇒ 本端点**只读这份快照**，不回查实时矩阵 ⇒
    中途重绑矩阵 / 矩阵被禁用 / 矩阵行被删，**都改变不了**已提交记录的链。

    **存量行**（快照列落地前就在审批中 ⇒ `approval_chain_snapshot IS NULL`）：
    本端点从**审计流水**反推当初的提交人（`RECORD_TRANSITION` /
    `SUBMIT_FOR_CHECK`）并**首次触达就冻结**一条链 ⇒ 自审保护对存量行
    同样生效，不再有「无快照 ⇒ 零保护」的分支。

    ## 自审防护

    快照里的 `submitted_by` **每一步都比对一次** ⇒ 提交人批不了自己的记录
    （哪怕中途重绑把自己的角色注入下一步）。

    ## 错误码

    - 409 `APPROVAL_NOT_ACTIVE`：记录不在审批中
    - 403 `APPROVAL_SELF_REVIEW_FORBIDDEN`：提交人批自己的记录
    - 403 `APPROVAL_ROLE_MISMATCH`：当前角色不是这一步该批的角色
    - 409 `APPROVAL_SUBMITTER_UNKNOWN`：存量行的提交人无法从审计流水反推
      （⇒ 响亮拒绝推进，不放行「查不到就当没有提交人」）
    - 403 `WORKSPACE_NOT_FORMAL`：记录在个人草稿区里，批注没有工程效力
    - 409 `RECORD_INVALID_TRANSITION`：当前状态不能批
    """
    require_roles(actor, *_roles_for(StateTransition.PASS_CHECK))
    # ⚠️ **行锁**（评审 A-2：并发双批 = 重复审计行 + 步数双跳）：与 submit
    #    同款 —— PG 上第二个并发批注者阻塞到第一个提交后重读新状态
    #    （`approval_step` 已被推进 / `approval_role` 已换人）⇒ 一成一拒，
    #    `APPROVAL_STEP_PASSED` 审计只落一条（ADR-0047 观测层不重不漏）。
    record = await load_record(
        db, module=module, record_id=record_id, actor=actor, for_update=True
    )
    # ⚠️ **工作区门禁**（UI-SPEC §5.3「提交批准」）：批这一步也是批准流程的一环
    #    ⇒ 个人草稿区里不许批（TODO-076）。
    await require_formal_project_workspace(db, project_id=record.project_id)
    if to_value(record.sign_status) != RecordSignStatus9.IN_APPROVAL.value:
        raise PcsError(
            code="APPROVAL_NOT_ACTIVE",
            message=(
                f"记录当前 {record.sign_status}，不在审批中"
                f"（只有 IN_APPROVAL 能批；DRAFT 请先 submit-approval）"
            ),
            status=409,
        )
    # ⚠️ **自审二次断言**（评审 #1）：submit 时的一次检查不是唯一防线 ——
    #    快照里记了提交人，**每一步**都比对一次。即使矩阵被中途重绑、
    #    角色恰好匹配被注入的下一步，提交人也批不了自己的记录。
    snapshot = record.approval_chain_snapshot
    if snapshot is None:
        # ⚠️ 评审 #9：快照列（p9_014）落地**前**就在审批中的**存量行** ⇒
        #    没有冻结的提交人 ⇒ 上面的二次断言对它**整段失效**（正是委员会
        #    裁决要堵的自审绕过）。⇒ 这里从**审计流水**反推提交人，并在
        #    **首次触达就冻结**一条链 ⇒ 此后每一步都有 `submitted_by` 可比对。
        #    ⚠️ `_legacy_chain_snapshot` **只读** ⇒ 下面的 403 不会留下脏改。
        snapshot = await _legacy_chain_snapshot(
            db, record=record, record_id=record_id, project_id=record.project_id
        )
    if snapshot and snapshot.get("submitted_by") == str(actor.user_id):
        raise PcsError(
            code="APPROVAL_SELF_REVIEW_FORBIDDEN",
            message="提交人不得批自己的记录（每步都比对提交人身份）",
            status=403,
        )
    if record.approval_chain_snapshot is None:
        # 过了自审闸才落盘 ⇒ 被拒的请求不会改行
        record.approval_chain_snapshot = snapshot
    if record.approval_role and record.approval_role != actor.role:
        raise PcsError(
            code="APPROVAL_ROLE_MISMATCH",
            message=f"待批角色是 {record.approval_role}，当前角色 {actor.role}",
            status=403,
        )

    from_status = record.sign_status
    current_step = record.approval_step or 1
    depth = record.approval_depth or 1

    if body.decision == "REJECT":
        await _transition(
            db, record=record, transition=StateTransition.REJECT_CHECK,
            actor=actor, reason=body.reason,
        )
        final_step = current_step
    elif current_step >= depth:
        # 深度耗尽 ⇒ 整条记录 CHECKED。**先记 step 再转移**：
        # PASS_CHECK 会把 approval_step 清空，事后取就是 None，进度条会少一格。
        final_step = depth
        await _transition(
            db, record=record, transition=StateTransition.PASS_CHECK,
            actor=actor, reason=body.reason,
        )
        # BEDD 新版本：最后一步审批通过后才发布到 projects.bedd_json（同事务）
        if module == "BeddRevision":
            from app.services.bedd_version_service import publish_approved_bedd_revision

            await publish_approved_bedd_revision(
                db, record, actor_user_id=actor.user_id
            )
    else:
        # 中间步骤：只推进计数器，不改 sign_status（仍是 IN_APPROVAL）。
        # 这里**不发状态机事件** —— 9 态里没有「审批中→审批中」这个转移，
        # 硬造一个会让 ALLOWED_TRANSITIONS 出现自环。审计另写一条。
        final_step = current_step + 1
        record.approval_step = final_step
        # ⚠️ **推进待批角色**（R-17）：第 `final_step` 步该谁批 ⇒ 链上下一步。
        #    不推进 ⇒ 链条卡死（见上面 docstring）。
        record.approval_role = await _next_approval_role(
            db,
            project_id=record.project_id,
            step_index=final_step,
            fallback=record.approval_role,
            snapshot=snapshot,
        )
        await db.flush()
        # 中间步骤不发状态机事件，但**必须留痕**：记录表上没有「第几步谁批的」列，
        # 审计是唯一去处。漏了它，深度 > 1 时中间批准人彻底无从追溯。
        await AuditService(db).write(
            action=AuditAction.APPROVAL_STEP_PASSED,
            resource_type="record",
            resource_id=record_id,
            user_id=actor.user_id,
            detail={
                "module": module,
                "approval_step": final_step,
                "approval_depth": depth,
                "role": actor.role,
                "next_role": record.approval_role,
            },
        )

    await db.commit()
    return ApprovalStepResponse(
        record_type=module,
        record_id=record_id,
        from_status=to_value(from_status),
        to_status=to_value(record.sign_status),
        approval_step=final_step,
        approval_depth=depth,
    )


@router.post(
    "/records/{module}/{record_id}/abandon-change",
    response_model=RecordActionResponse,
    summary="放弃变更（CHANGE_PENDING → CHECKED，恢复快照）",
    responses=WORKFLOW_ERRORS,
)
async def abandon_change(
    module: str,
    record_id: uuid.UUID,
    body: ChangeActionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """放弃一条待生效的变更。

    ⚠️ **不接线** `change_notice_service.approve_change_notice` —— 那个方法做的是
    「变更单 PENDING → APPROVED（批准、变更生效）」，与「放弃」**方向相反**，
    作用对象也不同（交付物 vs 记录）。接线会让用户点「放弃」而系统把变更批准。
    判定过程见 `docs/PCS-PLAN-P9A-2-交付物写面.md` B4 Step 0 与 B4a 的 commit。

    本端点转发既有状态机事件 `ABANDON_CHANGE`：CHANGE_PENDING → CHECKED +
    恢复最新 ACTIVE 快照（`SNAPSHOT_RESTORERS`）+ 写 `change_abandoned_at/reason`
    + 审计 `CHANGE_ABANDONED`。
    """
    require_roles(actor, *_roles_for(StateTransition.ABANDON_CHANGE))
    record = await load_record(db, module=module, record_id=record_id, actor=actor)
    from_status = record.sign_status
    await _transition(
        db, record=record, transition=StateTransition.ABANDON_CHANGE,
        actor=actor, reason=body.reason,
    )
    await db.commit()
    return _response(
        module, record_id, {"from": to_value(from_status), "to": to_value(record.sign_status)}
    )


# ---------------------------------------------------------------------------
# 批注（SPEC §2.2.3 的 comments 端点）
# ---------------------------------------------------------------------------


@router.post(
    "/records/{module}/{record_id}/comments",
    response_model=CommentResponse,
    summary="新增记录批注",
    responses=WORKFLOW_ERRORS,
)
async def create_comment(
    module: str,
    record_id: uuid.UUID,
    body: CommentCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> CommentResponse:
    """给记录留一条批注。

    ⚠️ **不写** `workflow_progress`（ADR-0047 §①）：观测层记的是流程进度，
    「有人留言」不是流程活动。把它算进去会让甘特图上的活动看起来比实际多，
    而观测层一旦不可信就没人再信它 —— 那正是 ADR-0047 立观测层要防的失败。
    """
    require_roles(actor, *_COMMENT_ROLES)
    # 批注**不需要** 9 态列：任何有归属项目的记录都能留言。
    # need_mixin=False 让「没有 sign_status 的表」也能被留言，而不是被 422 挡掉。
    record = await load_record(
        db, module=module, record_id=record_id, actor=actor, need_mixin=False
    )
    comment = RecordComment(
        project_id=record.project_id,
        record_type=module,
        record_id=record_id,
        body=body.body.strip(),
        author_id=actor.user_id,
        created_by=actor.user_id,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return CommentResponse.model_validate(comment)


@router.get(
    "/records/{module}/{record_id}/comments",
    response_model=CommentListResponse,
    summary="列记录批注（按时间正序，分页）",
    responses=WORKFLOW_ERRORS,
)
async def list_comments(
    module: str,
    record_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> CommentListResponse:
    """列一条记录的批注，最早在前。

    ⚠️ 排序必须带 `comment_id` 作 tiebreaker：`created_at` 是 `server_default=func.now()`，
    SQLite 下 CURRENT_TIMESTAMP 只有**秒级**粒度 —— 同一批写入的批注时间戳必然相同，
    只按 created_at 排序时并列行的返回顺序不确定 ⇒ 翻页会漏批注或重复。
    """
    require_roles(actor, *_COMMENT_ROLES)
    record = await load_record(
        db, module=module, record_id=record_id, actor=actor, need_mixin=False
    )
    conditions = [
        RecordComment.record_type == module,
        RecordComment.record_id == record_id,
        # 项目隔离：即使 (record_type, record_id) 撞了，不属于本项目的批注也不出。
        RecordComment.project_id == record.project_id,
    ]
    total = await db.scalar(
        select(func.count()).select_from(RecordComment).where(*conditions)
    )
    rows = (
        await db.execute(
            select(RecordComment)
            .where(*conditions)
            .order_by(RecordComment.created_at, RecordComment.comment_id)
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return CommentListResponse(
        items=[CommentResponse.model_validate(r) for r in rows],
        total=int(total or 0),
    )


# ---------------------------------------------------------------------------
# 变更单闭环（TODO-068 · P9A-DLV-011 T4 · ADR-0002 / ADR-0008）
#
# 完整链路（ADR-0002 的 CHANGED 生命周期）：
#
#   CHECKED
#     --initiate-change-->  CHANGE_PENDING   （获准修改，正在改 + 重校核）
#     --apply-change-->    CHANGED           （校核完成，等待关闭）
#     --change-notice-->   变更单（3 级矩阵签署中）
#     --签完最后一步-->     记录自动回 CHECKED（change_resolved_by = 签完的人）
#
# ⚠️ **发起变更 / 提交变更完成两个端点此前完全不存在** ⇒ 记录永远到不了
# CHANGED ⇒ 变更单的建单端点即使写出来也不可达（`create_change_notice`
# 要求记录是 CHANGED）。
# ---------------------------------------------------------------------------


@router.post(
    "/records/{module}/{record_id}/initiate-change",
    response_model=RecordActionResponse,
    summary="发起变更（CHECKED → CHANGE_PENDING）",
    responses=WORKFLOW_ERRORS,
)
async def initiate_change(
    module: str,
    record_id: uuid.UUID,
    body: ChangeActionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """发起一条待生效的变更（ADR-0002：CHECKED → CHANGE_PENDING）。

    触发时状态机自动写 **BEFORE_CHANGE 快照**（变更前的数据 + 哈希）
    ⇒ 变更单建单时能把「变更前哈希」写进 `deliverable_record_bindings`
    ⇒ 新旧哈希可比对（ADR-0008）。
    """
    require_roles(actor, *_roles_for(StateTransition.INITIATE_CHANGE))
    record = await load_record(db, module=module, record_id=record_id, actor=actor)
    from_status = record.sign_status
    await _transition(
        db,
        record=record,
        transition=StateTransition.INITIATE_CHANGE,
        actor=actor,
        reason=body.reason,
    )
    await db.commit()
    return _response(
        module,
        record_id,
        {"from": to_value(from_status), "to": to_value(record.sign_status)},
    )


@router.post(
    "/records/{module}/{record_id}/apply-change",
    response_model=RecordActionResponse,
    summary="提交变更完成（CHANGE_PENDING → CHANGED，等待变更单关闭）",
    responses=WORKFLOW_ERRORS,
)
async def apply_change(
    module: str,
    record_id: uuid.UUID,
    body: ChangeActionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> RecordActionResponse:
    """变更改完了、重校核过了 ⇒ 进入 CHANGED（等待变更单关闭它）。

    ADR-0002：CHANGED = 「校核完成、等待关闭」⇒ 关闭凭证是**变更单**
    （不是新版交付物）⇒ 记录要到变更单被签完才回 CHECKED。
    """
    require_roles(actor, *_roles_for(StateTransition.APPLY_CHANGE))
    record = await load_record(db, module=module, record_id=record_id, actor=actor)
    from_status = record.sign_status
    await _transition(
        db,
        record=record,
        transition=StateTransition.APPLY_CHANGE,
        actor=actor,
        reason=body.reason,
    )
    # ⚠️ **刷新未关闭变更单的绑定哈希**（TODO-086）：记录在 CHANGE_PENDING 期间
    #    可能又被改过 ⇒ 变更单建单时记的哈希**不再**是被关那条数据的哈希
    #    ⇒ 关闭凭证会说错对象。与状态迁移**同一事务**（commit 在下面）。
    await ChangeNoticeService.refresh_open_bindings(
        db,
        record_type=type(record).__name__,
        record_id=record_id,
        record_hash=record.record_hash or "",
        actor_user_id=actor.user_id,
    )
    await db.commit()
    return _response(
        module,
        record_id,
        {"from": to_value(from_status), "to": to_value(record.sign_status)},
    )


@router.get(
    "/records/{module}/{record_id}/change-notice",
    response_model=ChangeNoticeOpenResponse,
    summary="该记录当前**开着**的变更单（没有 ⇒ has_open_notice=false）",
    responses=WORKFLOW_ERRORS,
)
async def read_open_change_notice(
    module: str,
    record_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> ChangeNoticeOpenResponse:
    """该记录当前**开着**的变更单摘要（TODO-085 之后的前端接线项）。

    ## 为什么需要这个读口

    记录状态**看不出来**有没有开着的变更单（两种情况记录都是 CHANGED）⇒
    前端要靠它区分「可以**创建**变更单」与「只能**作废**它」
    （再建一张会被 409 `CHANGE_NOTICE_ALREADY_EXISTS` 挡掉）。
    """
    require_roles(actor, *_roles_for(StateTransition.INITIATE_CHANGE))
    record = await load_record(db, module=module, record_id=record_id, actor=actor)

    from app.services.change_notice_service import ChangeNoticeService

    summary = await ChangeNoticeService.get_open_notice_summary(
        db,
        record_type=type(record).__name__,
        record_id=record_id,
    )
    return ChangeNoticeOpenResponse(**summary)


@router.post(
    "/records/{module}/{record_id}/change-notice/cancel",
    response_model=ChangeNoticeCancelResponse,
    summary="作废该记录开着的变更单（记录本身不动）",
    responses=WORKFLOW_ERRORS,
)
async def cancel_change_notice(
    module: str,
    record_id: uuid.UUID,
    body: ChangeActionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> ChangeNoticeCancelResponse:
    """作废当前**开着**的那张变更单（TODO-069 第 2 条 / TODO-080 第 1 条）。

    ⚠️ **作废的是「单据」，不是「校核结论」** ⇒ **记录不动**（保持 CHANGED）：
    作废顺手把记录关成 CHECKED = **绕过 3 级校审** ⇒ 不做。
    ⇒ 作废后该记录**可以另起一张**变更单（作废的单不挡新单）。
    """
    require_roles(actor, *_roles_for(StateTransition.INITIATE_CHANGE))
    record = await load_record(db, module=module, record_id=record_id, actor=actor)

    from app.services.change_notice_service import ChangeNoticeService

    result = await ChangeNoticeService.cancel_change_notice(
        db,
        record_type=type(record).__name__,
        record_id=record_id,
        actor_user_id=actor.user_id,
        reason=body.reason,
    )
    await db.commit()
    return ChangeNoticeCancelResponse(
        deliverable_id=result["deliverable_id"],
        doc_no=result["doc_no"],
        record_type=result["record_type"],
        record_id=result["record_id"],
        sign_status=result["sign_status"],
    )


@router.post(
    "/records/{module}/{record_id}/change-notice",
    response_model=ChangeNoticeResponse,
    summary="发起变更单（记录须为 CHANGED）",
    responses=WORKFLOW_ERRORS,
)
async def create_change_notice(
    module: str,
    record_id: uuid.UUID,
    body: ChangeNoticeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    actor: Annotated[_Actor, Depends(current_actor)],
) -> ChangeNoticeResponse:
    """给一条 CHANGED 的记录发起变更单（ADR-0008）。

    建单 = 交付物（CHANGE_NOTICE）+ **版本行**（ISSUED_FOR_CHANGE）+
    **记录绑定**（`deliverable_record_bindings`）+ 观测行（PENDING），
    **同一事务**。

    之后的 3 级校审走**既有** `POST /deliverables/{id}/sign-step`
    （矩阵 `CHANGE_NOTICE_3_LEVEL`）⇒ 矩阵对变更单**真的生效**；
    最后一步签完 ⇒ 记录自动回 CHECKED。
    """
    require_roles(actor, *_roles_for(StateTransition.INITIATE_CHANGE))
    model = resolve_record_model(module)
    record = await load_record(db, module=module, record_id=record_id, actor=actor)
    # ⚠️ 工作区门禁（UI-SPEC §5.3）：个人草稿区里的变更单没有工程效力。
    await require_formal_project_workspace(db, project_id=record.project_id)

    from app.services.change_notice_service import (
        ChangeType,
        TriggeredBy,
    )

    result = await ChangeNoticeService.create_change_notice(
        db,
        project_id=record.project_id,
        record_id=record_id,
        change_type=ChangeType(body.change_type),
        reason=body.reason,
        triggered_by=TriggeredBy(body.triggered_by),
        actor=actor,
        record_table=model,
        # ⚠️ **多记录变更**（TODO-078）：请求体可带本次变更影响的全部记录
        #    （必须包含路径里那条）⇒ binding 写多行 ⇒ 签完**批量**关。
        record_ids=body.record_ids,
    )
    detail = result["detail"]
    return ChangeNoticeResponse(
        deliverable_id=result["deliverable_id"],
        version_id=result["version_id"],
        workflow_id=result["workflow_id"],
        matrix_id=result["matrix_id"],
        project_id=result["project_id"],
        doc_no=result["doc_no"],
        title=result["title"],
        # ⚠️ **行里的真值**（service 从交付物行读出来），不是常量
        sign_status=result["sign_status"],
        detail=ChangeNoticeDetailResponse(
            detail_id=detail["detail_id"],
            change_type=detail["change_type"],
            reason=detail["reason"],
            triggered_by=detail["triggered_by"],
            source_record_type=detail["source_record_type"],
        ),
    )
