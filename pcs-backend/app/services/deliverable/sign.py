"""交付物**签署面**（签署簇 · TODO-098 拆分）。

从 `app/services/deliverable_service.py` **逐字搬运** ⇒ ⇒ ⇒ **行为零变化**
（无分支 / 错误码 / SQL 语义 / 锁语义 / 通知文本改动）。

⚠️ **加锁 builder 必须经 `deliverable_service` 模块对象取** ⇒ ⇒ ⇒
`tests/services/test_deliverable_sign_step_lock.py` 的 monkeypatch 打桩的是
**模块属性** ⇒ ⇒ ⇒ 直接 `from … import` 名字会绕过打桩 ⇒ ⇒ ⇒ 接线守卫变
**假闸门**（bug-2131 同形）⇒ ⇒ ⇒ 故这里用**惰性 import**。

⚠️ 类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    AuditAction,
    DeliverableSignStatus,
    WorkflowProgressState,
    WorkflowType,
)
from app.core.errors import PcsError
from app.models.deliverable import Deliverable, DeliverableVersion, SignatureMatrix
from app.models.workflow_progress import WorkflowProgress
from app.schemas.notification import NotificationPayload
from app.services.audit_service import AuditService
from app.services.notifications.notify import publish
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.workflow_progress_writer import record_step

if TYPE_CHECKING:
    # ⚠️ 只在**注解**里用 ⇒ ⇒ ⇒ 运行期不求值 ⇒ ⇒ ⇒ 免模块级互相 import 成环。
    from app.services.deliverable_service import SignStepOutcome


class DeliverableService:
    """交付物签署面（mixin）。**逐字搬运自 `deliverable_service.py`。**"""

    # ------------------------------------------------------------------
    # 写面（P9A B2：sign_step + 观测写入点 ①）
    # ------------------------------------------------------------------

    @classmethod
    async def sign_step(
        cls,
        db: AsyncSession,
        *,
        deliverable_id: uuid.UUID,
        version_id: uuid.UUID,
        step_index: int,
        decision: str,
        actor_user_id: uuid.UUID,
        actor_role: str,
        reason: str = "",
    ) -> SignStepOutcome:
        """推进签署矩阵的一步（SPEC P9A-DLV-007）。

        这是 `SignatureMatrix.steps_json` 的第一个消费方。步骤只能**顺序**推进：
        越步签 409 —— 否则矩阵的职责分离失效（复核人能在设计人没签时先签复核）。

        同时经 `workflow_progress_writer.record_step` 写观测行（ADR-0047 §① 🔒）：
        ① 本步的终态（COMPLETED / FAILED / SKIPPED）
        ② 下一步的 IN_PROGRESS（最后一步则不写）
        甘特图就是这两行拼出来的。

        Returns:
            `SignStepOutcome`（供 API 层组装响应）。

        Raises:
            PcsError 404 `SIGN_STEP_NOT_FOUND` / 403 `SIGN_STEP_ROLE_MISMATCH` /
                403 `SIGN_STEP_SELF_CHECK_FORBIDDEN` / 409 `SIGN_STEP_OUT_OF_ORDER` /
                409 `SIGN_STEP_NOT_IN_APPROVAL` / 409 `SIGN_STEP_SKIP_FORBIDDEN`
        """
        # ⚠️ **加锁 builder 必须经 `deliverable_service` 模块对象取** ⇒ ⇒ ⇒
        #    monkeypatch 打桩的是**模块属性** ⇒ ⇒ ⇒ 直接 `from … import` 名字
        #    会绕过打桩 ⇒ ⇒ ⇒ 接线守卫变**假闸门**（bug-2131 同形）。
        from app.services import deliverable_service
        from app.services.deliverable_service import SignStepOutcome, _utcnow

        # ⚠️ **锁 `deliverables` 行**（TODO-230）—— 闸 `sign_status` 之前读的是
        # ⚠️ `get_or_404`（`db.get`）放进 identity map 的**那份副本** ⇒ ⇒ ⇒ 从不重查
        # ⚠️ ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁** ⇒ ⇒ ⇒
        # ⚠️ ⇒ ⇒ ⇒ **闸与它守护的写（APPROVED / DRAFT）之间没有原子性**
        # ⚠️ ⇒ ⇒ ⇒ ⇒ 并发下另一个事务把单推成 APPROVED / 退回成 DRAFT，
        # ⚠️ ⇒ ⇒ ⇒ ⇒ 本请求仍按旧的 PENDING 放行 ⇒ ⇒ ⇒ ⇒ **在已被退回的单上继续签**。
        # ⚠️ `SELECT ... FOR UPDATE` + `populate_existing` ⇒ ⇒ ⇒ 醒来后重读到
        # ⚠️ ⇒ ⇒ ⇒ **锁定后**的那一行（不是 identity map 里的旧副本）。
        # ⚠️ ⇒ ⇒ ⇒ 别的写者要改这一行**必须等** ⇒ ⇒ ⇒ 闸与写**原子**。
        # ⚠️ **锁序**：Deliverable → DeliverableVersion → 记录行。
        deliverable = (
            await db.execute(
                deliverable_service.build_deliverable_for_update_stmt(deliverable_id)
            )
        ).scalar_one_or_none()
        if deliverable is None:
            raise PcsError(
                code="DELIVERABLE_NOT_FOUND",
                message=f"交付物 {deliverable_id} 不存在",
                status=404,
            )
        # ⚠️ **行锁**（TODO-093）—— 这一行是**读-改-写**（`signature_summary_json`
        # ⚠️ **整列覆盖**：读出旧快照 ⇒ 加一条签名条目 ⇒ 整列写回）
        # ⚠️ ⇒ ⇒ ⇒ 没有行锁 ⇒ ⇒ ⇒ 两个签署者几乎同时签同一步 ⇒ ⇒ ⇒
        # ⚠️ ⇒ ⇒ ⇒ READ COMMITTED 下**都**读到旧快照 ⇒ ⇒ ⇒ 各自重建整列
        # ⚠️ ⇒ ⇒ ⇒ ⇒ **后提交者把先签者的签名条目从快照里抹掉**
        # ⚠️ ⇒ ⇒ ⇒ ⇒ 而 `audit_logs` / `workflow_progress` 两条都留着
        # ⚠️ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **签署证据（快照）与审计轨迹永久不一致**。
        # ⚠️ `SELECT ... FOR UPDATE` ⇒ ⇒ ⇒ 第二个签署者阻塞到第一个提交
        # ⚠️ ⇒ ⇒ ⇒ ⇒ 醒来后**重读**到已提交的新快照 ⇒ ⇒ ⇒ 两条签名都在。
        # ⚠️ **归属校验并进这条语句**（TODO-233）⇒ ⇒ ⇒ 不属主的版本行**不会被锁**。
        version = (
            await db.execute(
                deliverable_service.build_version_for_update_stmt(
                    version_id, deliverable_id
                )
            )
        ).scalar_one_or_none()
        if version is None:
            raise PcsError(
                code="SIGN_STEP_NOT_FOUND",
                message=f"交付物 {deliverable_id} 下没有版本 {version_id}",
                status=404,
            )
        if deliverable.sign_status != DeliverableSignStatus.PENDING:
            raise PcsError(
                code="SIGN_STEP_NOT_IN_APPROVAL",
                message=(
                    f"交付物 {deliverable_id} 当前状态 "
                    f"{deliverable.sign_status.value}，不在签署中"
                ),
                status=409,
            )

        # ⚠️ **矩阵来源**（批 2 · Task 2b · 人裁 2026-12-18 §②）：
        #    ① 版本**快照**（`_steps_for_version` 优先用它 ⇒ 冻结在签发那一刻）
        #    ② 没有快照的**老版本** ⇒ 按 (项目 × 交付物类型 × 目的) 解析
        #       ⇒ 项目自己的签发绑定优先 ⇒ 别的项目的矩阵**捡不走**
        #    ③ 还没有 ⇒ 交付物自带矩阵（历史行为）
        own_matrix = await db.get(SignatureMatrix, deliverable.matrix_id)
        matrix = await SignatureMatrixService.resolve_matrix_for_version(
            db,
            project_id=deliverable.project_id,
            doc_type=deliverable.deliverable_type,
            version_purpose=version.version_purpose,
            fallback=own_matrix,
        )
        steps = await cls._steps_for_version(
            db, deliverable=deliverable, version=version, matrix=matrix
        )
        if step_index > len(steps):
            raise PcsError(
                code="SIGN_STEP_NOT_FOUND",
                message=f"签署矩阵只有 {len(steps)} 步，第 {step_index} 步不存在",
                status=404,
            )
        step = steps[step_index - 1]

        await cls._assert_step_order(db, workflow_id=version_id, step=step, steps=steps)

        sign_role = str(step.get("sign_role", ""))
        if sign_role != actor_role:
            raise PcsError(
                code="SIGN_STEP_ROLE_MISMATCH",
                message=f"第 {step_index} 步要求角色 {sign_role}，当前角色 {actor_role}",
                status=403,
            )
        if not step.get("can_self_check", True) and version.created_by == actor_user_id:
            raise PcsError(
                code="SIGN_STEP_SELF_CHECK_FORBIDDEN",
                message=(
                    f"第 {step_index} 步不允许自校（矩阵 can_self_check=false），"
                    f"提交人不得签自己的版本"
                ),
                status=403,
            )

        if decision == "SKIP" and not step.get("can_skip", False):
            raise PcsError(
                code="SIGN_STEP_SKIP_FORBIDDEN",
                message=f"签署矩阵未允许跳过第 {step_index} 步（can_skip=false）",
                status=409,
            )

        now = _utcnow()
        state = {
            "SIGN": WorkflowProgressState.COMPLETED,
            "RETURN": WorkflowProgressState.FAILED,
            "SKIP": WorkflowProgressState.SKIPPED,
        }[decision]

        # ⚠️ **客户批准日期自动记录**（批 I · SUP-004 §4.1「`customer_approval_date`
        # 必填」）⇒ ⇒ ⇒ 签 CUSTOMER 步骤的那一刻**自动记日期**
        # ⇒ ⇒ ⇒ 否则「谁在什么时候代表客户签的」要靠人回忆。
        # ⚠️ **只记日期，不碰代录字段**（`customer_approver_name` /
        # `customer_approval_is_proxy` 等是**代录**路径的语义）⇒ ⇒ ⇒
        # 「系统内直签」与「凭证代录」两条路径**不混淆**。
        if decision == "SIGN" and sign_role == "CUSTOMER":
            version.customer_approval_date = now.date()
            deliverable.customer_approval_date = now.date()

        next_step = steps[step_index] if step_index < len(steps) else None
        cn_notifications: list[Any] = []
        if decision == "SIGN" and next_step is None:
            # ⚠️ **客户批准日期闸**（批 I · SUP-004 §4.1）
            # ⚠️ **判据 = 矩阵含 `sign_role == 'CUSTOMER'` 的**必需**步骤**
            #    ⇒ ⇒ ⇒ **不是**按版本目的判（「正式版必填」若按目的判 ⇒ ⇒ ⇒
            #    ⇒ ⇒ ⇒ 内置矩阵（无 CUSTOMER 步骤）会**全被拒** ⇒ ⇒ ⇒ 契约爆炸）
            # ⚠️ **为什么放在「最后一步签完」这一刻**：这是交付物**变 APPROVED**
            #    的**唯一**入口 ⇒ ⇒ ⇒ 闸在这里 = 「客户批准没记 ⇒ 不许批准」
            #    ⇒ ⇒ ⇒ 早于这一刻的 PENDING 状态**不受影响**（可先代录再签）。
            if cls._matrix_requires_customer_approval(steps) and (
                version.customer_approval_date is None
                and deliverable.customer_approval_date is None
            ):
                raise PcsError(
                    code="CUSTOMER_APPROVAL_DATE_REQUIRED",
                    message=(
                        "签署矩阵要求客户签署（CUSTOMER 步骤）"
                        "⇒ 批准前必须有客户批准日期"
                        "（系统内签该步骤自动记录 · 或走凭证代录）"
                    ),
                    status=409,
                )
            deliverable.sign_status = DeliverableSignStatus.APPROVED
            # ⚠️ **产出钩子**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）
            # —— 设备一览表**走签署矩阵发布** ⇒ ⇒ ⇒ 它的**发布件**在**最后
            # 一步签完**这一刻才产出（不是签发时）⇒ ⇒ ⇒ 按交付物类型分派。
            # ⚠️ **只挂 `EQUIP_LIST`** ⇒ ⇒ ⇒ 其余交付物**零行为变化**。
            # ⚠️ **同事务**：产出件 + 审计 + 交付物状态**一起提交** ⇒ ⇒ ⇒
            # 「状态 APPROVED 但没有发布件」不可能出现。
            await cls._publish_artifact_for_deliverable(
                db,
                deliverable=deliverable,
                version=version,
                actor_user_id=actor_user_id,
            )
            # ⚠️ **变更单的最后一步 ⇒ 自动关记录**（ADR-0008：「变更单 APPROVED
            # 后**系统自动**将绑定记录 CHANGED → CHECKED 并写入
            # `change_resolved_by`」）。
            # 触发点必须在这儿（把状态推成 APPROVED 的那一刻）—— 另开一个
            # 「审批」端点 ⇒ 3 级矩阵形同虚设（谁都能直接批准）。
            # ⚠️ 懒导入：change_notice_service 要 import 本模块（建版本），
            # 模块级互相 import 会成环。
            if deliverable.deliverable_type == "CHANGE_NOTICE":
                from app.services.change_notice_service import ChangeNoticeService

                closed = await ChangeNoticeService.close_on_approved(
                    db,
                    deliverable=deliverable,
                    actor_user_id=actor_user_id,
                )
                # ⚠️ 变更单关闭的**通知行**在同一事务里写好了（TODO-080 第 2 条
                #   ⇒ 随 `approve_change_notice` 删除而迁到这条真实路径上）⇒
                #   这里只**收集**，推送在 commit 之后（与 `_notify_sign_outcome`
                #   同一批推）。
                cn_notifications = closed.get("pending_notifications") or []
        elif decision == "RETURN":
            # 退回 = 交付物整体回草稿。后续要改内容必须重新 issue 出新版本，
            # 不能在原版本上继续推进 —— 否则退回的理由会挂在已签过的版本上。
            # ADR-0008：「被驳回则回 DRAFT，**绑定记录保持 CHANGED**」——
            # 这里**不碰记录** ✔（记录要到变更单被签完才关）。
            deliverable.sign_status = DeliverableSignStatus.DRAFT

        summary = dict(version.signature_summary_json or {})
        signatures = list(summary.get("signatures", []))
        signature_entry = {
            "step_order": step.get("step_order", step_index),
            "step_role": sign_role,
            "decision": decision,
            "actor_user_id": str(actor_user_id),
            "actor_role": actor_role,
            "at": now.isoformat(),
        }
        # ⚠️ **退回理由要落库**（P9B-2 · T8）—— 退回是签署流程里唯一能纠错的
        # 路径，没有理由作者无从知道要改什么 ⇒ 理由必须**可回读**
        # （`GET /deliverables/{id}/versions/{rev}/snapshot`）。
        # ⚠️ 空理由**不写**键（不是空串占位）⇒ 「没填」与「填了空的」可区分。
        if reason:
            signature_entry["reason"] = reason
        signatures.append(signature_entry)
        summary["signatures"] = signatures
        version.signature_summary_json = summary

        # 观测写入点 ①（ADR-0047 §① 🔒：service 层，非 API 层）
        await record_step(
            session=db,
            project_id=deliverable.project_id,
            workflow_type=WorkflowType.SIGN,
            workflow_id=version_id,
            step_order=int(step.get("step_order", step_index)),
            step_role=sign_role,
            state=state,
            actor_user_id=actor_user_id,
        )
        if next_step is not None and decision != "RETURN":
            await record_step(
                session=db,
                project_id=deliverable.project_id,
                workflow_type=WorkflowType.SIGN,
                workflow_id=version_id,
                step_order=int(next_step.get("step_order", step_index + 1)),
                step_role=str(next_step.get("sign_role", "")),
                state=WorkflowProgressState.IN_PROGRESS,
                actor_user_id=actor_user_id,
            )

        await AuditService(db).write(
            action=AuditAction.DELIVERABLE_SIGNED,
            resource_type="deliverable_version",
            resource_id=version_id,
            user_id=actor_user_id,
            detail={
                "step_order": step.get("step_order", step_index),
                "step_role": sign_role,
                "decision": decision,
            },
        )

        # ⚠️ 通知行与业务变更**同一个事务**（ADR §① 同步写裁决承诺的
        # 「同一次提交、同一套事务边界」）。推送在提交**之后**做 ——
        # 提交前推送 ⇒ commit 失败时用户收到一条会被回滚的通知（phantom）。
        pending = await cls._notify_sign_outcome(
            db,
            deliverable=deliverable,
            version=version,
            decision=decision,
            next_step=next_step,
            actor_user_id=actor_user_id,
        )
        # ⚠️ 变更单关闭的通知**并入同一批推送**（同一事务写的 ⇒ 一起提交）。
        pending.extend(cn_notifications)
        await db.commit()
        await publish(pending)
        return SignStepOutcome(
            deliverable=deliverable,
            version=version,
            step_index=step_index,
            step_role=sign_role,
            decision=decision,
            state=state,
            signed_at=now,
        )

    @classmethod
    async def _publish_artifact_for_deliverable(
        cls,
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        version: DeliverableVersion,
        actor_user_id: uuid.UUID,
    ) -> None:
        """按**交付物类型**分派**产出钩子**（批 2 Task 6 · `TODO-308`）。

        ⚠️ **键不在表里 ⇒ 什么都不做**（其余交付物**零行为变化**）。
        ⚠️ **懒导入** `artifact_publishers` ⇒ ⇒ ⇒ 免成环（它要 import
        `equip_list.publish` ⇒ 那边要 import 交付物侧 ⇒ 环）。
        ⚠️ **不 commit**：产出件 / 审计与交付物状态**同一事务**提交
        （`sign_step` 末尾统一 `commit`）⇒ ⇒ ⇒ 「状态 APPROVED 却没产出件」
        不可能发生。
        """
        from app.services.deliverable.artifact_publishers import PUBLISHERS

        publisher = PUBLISHERS.get(deliverable.deliverable_type)
        if publisher is None:
            return
        await publisher(
            db,
            deliverable=deliverable,
            version=version,
            actor_user_id=actor_user_id,
        )

    @staticmethod
    async def _notify_sign_outcome(
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        version: DeliverableVersion,
        decision: str,
        next_step: dict[str, Any] | None,
        actor_user_id: uuid.UUID,
    ) -> list[NotificationPayload]:
        """签署事件的通知触发（用户 2026-10-20 裁决的最小集合）。

        ⚠️ **只写不推、不提交**：本方法在业务变更的**同一个事务**里写通知行，
        由调用方一次提交，然后才推送。详见 `notify.notify` 的 docstring。
        """
        from app.core.enums import NotificationKind
        from app.schemas.notification import NotificationDetail
        from app.services.notifications.notify import notify, notify_role

        detail = NotificationDetail(
            project_id=deliverable.project_id,
            deliverable_id=deliverable.deliverable_id,
            deliverable_version_id=version.version_id,
            actor_id=actor_user_id,
            workflow_type="SIGN",
        )

        pending: list[NotificationPayload] = []
        if decision == "RETURN":
            # 退回的对象是「谁要返工」= 版本提交人，不是全体复核人。
            if version.created_by is not None:
                pending.append(
                    await notify(
                        db,
                        recipient_id=version.created_by,
                        kind=NotificationKind.STEP_RETURNED,
                        title=f"「{deliverable.title}」被退回",
                        body="请修改后重新签发",
                        detail=detail,
                    )
                )
        elif decision == "SIGN" and next_step is None:
            # ⚠️ **最后一步签完 ⇒ 交付物 APPROVED**。这一支原先完全没通知
            # 任何人 —— 而用户裁决的接线集合写的是「sign-step 成功」，
            # 字面包含最后一步。收件人 = 版本提交人（他等的就是这个结果），
            # 与代录完成的收件人口径一致。
            if version.created_by is not None:
                pending.append(
                    await notify(
                        db,
                        recipient_id=version.created_by,
                        kind=NotificationKind.SIGN_COMPLETED,
                        title=f"「{deliverable.title}」已批准",
                        body="签署流程已全部完成，交付物已批准",
                        detail=detail,
                    )
                )
        elif decision == "SIGN":
            pending = await notify_role(
                db,
                role=str(next_step.get("sign_role", "")),
                kind=NotificationKind.SIGN_COMPLETED,
                title=f"「{deliverable.title}」待你签署",
                body="有一份交付物在你的签署步骤上",
                detail=detail,
                project_id=deliverable.project_id,
                exclude_user_ids=(actor_user_id,),
            )
        return pending

    @staticmethod
    def _matrix_requires_customer_approval(steps: list[dict[str, Any]]) -> bool:
        """签署步骤里有没有**必需的**客户签署步骤。

        ⚠️ **判据 = 矩阵的 `sign_role == 'CUSTOMER'` 且 `required` 为真**
        ⇒ ⇒ ⇒ **不是**按版本目的判（「正式版必填 customer_approval_date」
        若按目的判 ⇒ ⇒ ⇒ PCS 内置矩阵（**没有** CUSTOMER 步骤）会把
        ⇒ ⇒ ⇒ **每一次**批准都拒掉 ⇒ ⇒ ⇒ 契约爆炸）。
        ⚠️ `required` 为假 ⇒ 客户步骤是**可选**的 ⇒ ⇒ ⇒ 跳过它不算缺批准。
        """
        return any(
            str(s.get("sign_role", "")) == "CUSTOMER" and bool(s.get("required", True))
            for s in steps
        )

    @staticmethod
    def _matrix_steps(matrix: SignatureMatrix | None) -> list[dict[str, Any]]:
        """取矩阵步骤，按 `step_order` 升序（**委托给唯一解析口**）。

        ⚠️ **不再自己解析 `steps_json`** —— 签署路径与变更单路径必须对同一份
        配置给出**同一组步骤**（RF-2）。解析规则集中在
        `SignatureMatrixService.parse_steps`：排序、坏项跳过、缺省补齐、
        全非法时报 422 `SIGNATURE_MATRIX_INVALID`。
        """
        return [
            {
                "step_order": s.step_order,
                "sign_role": s.sign_role,
                "required": s.required,
                "can_self_check": s.can_self_check,
                "can_skip": s.can_skip,
            }
            for s in SignatureMatrixService.parse_steps(matrix)
        ]

    @classmethod
    async def _steps_for_version(
        cls,
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        version: DeliverableVersion,
        matrix: SignatureMatrix | None,
    ) -> list[dict[str, Any]]:
        """这个版本要签的步骤：**版本快照优先**，没快照才读活矩阵。

        ⚠️ **为什么以快照为准**：版本签发时把**归一化后的步骤**冻在
        `version.signature_summary_json["steps"]` 里 ⇒ 那是「这个版本承诺的
        签署规则」。

        若改读**活矩阵** ⇒ 管理员改了模板 ⇒ **在飞的**版本突然多出/少掉步骤
        ⇒ 观测行记着「第 2 步该签」而矩阵里已经没有第 2 步 ⇒ 交付物**永久卡在
        PENDING**：前进 404 `SIGN_STEP_NOT_FOUND`、退回也要指定第 2 步 ⇒ 同样
        404 ⇒ **没有放弃路径**。

        ⇒ 模板改动只影响**之后**签发的版本（这正是「矩阵可管理」该有的语义）。
        ⚠️ 老版本可能没有快照（`signature_summary_json` 为空）⇒ 回退读活矩阵。
        """
        snapshot = (version.signature_summary_json or {}).get("steps")
        if isinstance(snapshot, list) and snapshot:
            return [s for s in snapshot if isinstance(s, dict)]
        return cls._matrix_steps(matrix)

    @classmethod
    async def _assert_step_order(
        cls,
        db: AsyncSession,
        *,
        workflow_id: uuid.UUID,
        step: dict[str, Any],
        steps: list[dict[str, Any]],
    ) -> None:
        """步骤必须顺序推进；越步 ⇒ 409。

        「当前该签哪一步」由**已完成的观测行**决定，而不是由 `step_index` 自述 ——
        自述的序号可以被客户端随意填，拿它当真相等于没有顺序约束。
        """
        rows = (
            await db.execute(
                select(WorkflowProgress).where(
                    WorkflowProgress.workflow_id == workflow_id,
                    WorkflowProgress.workflow_type == WorkflowType.SIGN,
                )
            )
        ).scalars().all()
        done_orders = {
            r.step_order
            for r in rows
            if r.step_status
            in (
                WorkflowProgressState.COMPLETED,
                WorkflowProgressState.SKIPPED,
            )
        }
        expected: int | None = None
        for candidate in steps:
            if int(candidate.get("step_order", 0)) not in done_orders:
                expected = int(candidate.get("step_order", 0))
                break
        if expected is None:  # 全部步骤已终态
            expected = int(steps[-1].get("step_order", 0)) + 1

        if int(step.get("step_order", 0)) != expected:
            raise PcsError(
                code="SIGN_STEP_OUT_OF_ORDER",
                message=f"当前该签第 {expected} 步，收到第 {step.get('step_order')}",
                status=409,
            )
