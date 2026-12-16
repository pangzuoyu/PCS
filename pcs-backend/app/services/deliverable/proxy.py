"""交付物**代录面 + 动作时间线**（TODO-098 拆分）。

从 `app/services/deliverable_service.py` **逐字搬运** ⇒ ⇒ ⇒ **行为零变化**
（无分支 / 错误码 / SQL 语义 / 通知文本改动）。

⚠️ `_read_credential` / `_utcnow` / `CustomerApprovalProxyOutcome` **仍住在
`deliverable_service`**（公共名留在原处 ⇒ ⇒ ⇒ 外部 import 路径不变）
⇒ ⇒ ⇒ 这里**惰性**取（避免模块级互相 import 成环）。

⚠️ 类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, WorkflowProgressState, WorkflowType
from app.core.errors import PcsError
from app.models.deliverable import (
    CustomerApprovalAttachment,
    Deliverable,
    DeliverableVersion,
)
from app.models.project import Project
from app.models.system import AuditLog
from app.schemas.notification import NotificationPayload
from app.services.audit_service import AuditService
from app.services.notifications.notify import publish
from app.services.secondary_auth import verify_secondary_auth
from app.services.workflow_progress_writer import record_step

if TYPE_CHECKING:
    # ⚠️ 只在**注解**里用 ⇒ ⇒ ⇒ 运行期不求值 ⇒ ⇒ ⇒ 免模块级互相 import 成环。
    from app.services.deliverable_service import CustomerApprovalProxyOutcome


class DeliverableService:
    """交付物代录面 + 动作时间线（mixin）。**逐字搬运自 `deliverable_service.py`。**"""

    # ------------------------------------------------------------------
    # 写面（P9A B3：代录客户批准 + 观测写入点 ③）
    # ------------------------------------------------------------------

    @classmethod
    async def record_customer_approval_proxy(
        cls,
        db: AsyncSession,
        *,
        deliverable_id: uuid.UUID,
        version_id: uuid.UUID,
        file_path: str,
        file_name: str,
        file_type: str,
        approver_name: str,
        approval_date: date,
        approval_method: str,
        secondary_username: str,
        secondary_password: str,
        actor_user_id: uuid.UUID,
        actor_username: str,
    ) -> CustomerApprovalProxyOutcome:
        """代录客户批准（SPEC P9A-DLV-008 / ADR-0007）。

        客户在系统外批准（邮件/信函/EDMS/签字文件），由内部授权人把凭证代录进系统
        闭合 CUSTOMER 签署步骤 —— 客户不会有公司 AD 账号，这一步物理上无人能在
        系统内执行，代录是唯一的闭环。

        顺序上有两条不可交换的前置：

        1. **代录人不得是该交付物的设计人**（ADR-0007）。先查这条再查二次认证 ——
           设计人自录不该浪费一次 LDAP 往返，而且它给出的错误码更准。
        2. **代录人二次认证**（MFA 决议路径 B：AD 密码二次输入 + `SIGN_2FA_FALLBACK`）。

        凭证的 `file_hash` 由**服务端**从磁盘上的真实文件算 —— 请求里不收哈希，
        收了就是让客户端自证物证。

        Returns:
            `CustomerApprovalProxyOutcome`。

        Raises:
            PcsError 404 `DELIVERABLE_NOT_FOUND` / 404 `PROXY_VERSION_NOT_FOUND` /
                403 `PROXY_NOT_ALLOWED` / 403 `PROXY_RECORDER_IS_DESIGNER` /
                401 `SECONDARY_AUTH_FAILED` /
                400 `PROXY_ATTACHMENT_MISSING` / 400 `PROXY_ATTACHMENT_TOO_LARGE`
        """
        # ⚠️ `_read_credential` / `_utcnow` / `CustomerApprovalProxyOutcome` 住在
        #    `deliverable_service`（公共名留在原处 ⇒ ⇒ ⇒ import 路径不变）
        #    ⇒ ⇒ ⇒ 这里惰性取（免模块级互相 import 成环）。
        from app.services.deliverable_service import (
            CustomerApprovalProxyOutcome,
            _read_credential,
            _utcnow,
        )

        deliverable = await cls.get_or_404(db, deliverable_id=deliverable_id)
        version = await db.get(DeliverableVersion, version_id)
        if version is None or version.deliverable_id != deliverable_id:
            raise PcsError(
                code="PROXY_VERSION_NOT_FOUND",
                message=f"交付物 {deliverable_id} 下没有版本 {version_id}",
                status=404,
            )

        # ⚠️ **代录闸（裁决 E6/E7）** —— 闸在**服务层** ⇒ ⇒ ⇒ **端点零改动**
        #   ⇒ ⇒ ⇒ **契约零变化**（错误码走既有 `WORKFLOW_ERRORS` 映射）。
        # ⚠️ **只读 `proxy_allowed`**（裁决 E6）⇒ ⇒ ⇒ `attachment_required`
        #   **不接线**（登记待清 · TODO-2xx）。
        # ⚠️ **NULL ⇒ 放行**（fail-open）—— 未配置 = 沿用既有行为 ⇒ ⇒ ⇒ 存量
        #   项目（该列全 NULL）**行为不变** ⇒ ⇒ ⇒ 契约零变化。
        if deliverable.project_id is not None:
            project = await db.get(Project, deliverable.project_id)
            if project is not None and project.customer_approval_proxy_allowed is False:
                raise PcsError(
                    code="PROXY_NOT_ALLOWED",
                    message="该项目已关闭客户批准代录",
                    status=403,
                )

        if version.created_by is not None and version.created_by == actor_user_id:
            raise PcsError(
                code="PROXY_RECORDER_IS_DESIGNER",
                message="ADR-0007：代录人不得是该交付物的设计人",
                status=403,
            )

        await verify_secondary_auth(
            session=db,
            username=secondary_username,
            password=secondary_password,
            # ⚠️ **必须是操作者本人**（TODO-094）⇒ ⇒ ⇒ 少了它 ⇒ ⇒ ⇒
            # ⇒ ⇒ ⇒ 任何人的 AD 密码都能通过 ⇒ ⇒ ⇒ 审计指向**被借用的账号**
            expected_username=actor_username,
        )

        payload, file_hash = _read_credential(file_path)

        now = _utcnow()
        attachment = CustomerApprovalAttachment(
            deliverable_version_id=version_id,
            file_path=file_path,
            file_name=file_name,
            file_type=file_type,
            file_size=len(payload),
            uploaded_by=actor_user_id,
            file_hash=file_hash,
        )
        db.add(attachment)
        await db.flush()

        deliverable.customer_approval_date = approval_date
        # ⚠️ **版本行也写**（批 I · SUP-004 §4.1）⇒ ⇒ ⇒
        #   `deliverable_versions.customer_approval_date` 此前是**死列**
        #   （全仓零写入）⇒ ⇒ ⇒ 批准日期**只挂在交付物上** ⇒ ⇒ ⇒
        #   ⇒ ⇒ ⇒ 一份交付物发过多个版本时，**看不出是哪个版本被客户批准的**
        #   ⇒ ⇒ ⇒ 「正式版必填」判据（矩阵含 CUSTOMER 步骤）也拿不到版本级日期。
        version.customer_approval_date = approval_date
        deliverable.customer_approver_name = approver_name
        deliverable.customer_approval_method = approval_method
        deliverable.customer_approval_proxy_by = actor_user_id
        deliverable.customer_approval_proxy_at = now
        deliverable.customer_approval_attachment_id = attachment.attachment_id
        deliverable.customer_approval_is_proxy = True

        await AuditService(db).write(
            action=AuditAction.CUSTOMER_APPROVAL_PROXIED,
            resource_type="deliverable",
            resource_id=deliverable_id,
            user_id=actor_user_id,
            detail={
                "version_id": str(version_id),
                "attachment_id": str(attachment.attachment_id),
                "approver_name": approver_name,
                "approval_method": approval_method,
                "file_hash": file_hash,
            },
        )

        # 观测写入点 ③（ADR-0047 §① 🔒：service 层，非 API 层）
        await record_step(
            session=db,
            project_id=deliverable.project_id,
            workflow_type=WorkflowType.CUSTOMER_APPROVAL_PROXY,
            workflow_id=deliverable_id,
            step_order=1,
            step_role="CUSTOMER",
            state=WorkflowProgressState.COMPLETED,
            actor_user_id=actor_user_id,
            result_hash=file_hash,
        )

        # ⚠️ 通知行与代录**同一个事务**；推送在提交之后（同 sign_step）。
        pending = await cls._notify_proxy_recorded(
            db, deliverable=deliverable, version=version
        )
        await db.commit()
        await db.refresh(attachment)
        await publish(pending)
        return CustomerApprovalProxyOutcome(
            deliverable=deliverable,
            version=version,
            attachment=attachment,
            signed_at=now,
        )

    @staticmethod
    async def _notify_proxy_recorded(
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        version: DeliverableVersion,
    ) -> list[NotificationPayload]:
        """代录完成的通知触发（用户 2026-10-20 裁决的最小集合）。

        收件人 = 版本提交人。代录闭合的是**他**的交付物的 CUSTOMER 签署步骤，
        他是唯一因此状态发生变化的人。`created_by` 为空时不发也不报错 ——
        「没有明确收件人」是一种状态，不是一次失败。

        ⚠️ **只写不推、不提交**（同 `_notify_sign_outcome`）。
        """
        from app.core.enums import NotificationKind
        from app.schemas.notification import NotificationDetail
        from app.services.notifications.notify import notify

        if version.created_by is None:
            return []
        return [
            await notify(
                db,
                recipient_id=version.created_by,
                kind=NotificationKind.PROXY_RECORDED,
                title=f"「{deliverable.title}」客户批准已代录",
                body="客户批准凭证已登记，签署步骤已闭合",
                detail=NotificationDetail(
                    project_id=deliverable.project_id,
                    deliverable_id=deliverable.deliverable_id,
                    deliverable_version_id=version.version_id,
                    workflow_type="CUSTOMER_APPROVAL_PROXY",
                ),
            )
        ]

    # ------------------------------------------------------------------
    # 读面（P9A B4d：动作时间线）
    # ------------------------------------------------------------------

    @classmethod
    async def list_actions(
        cls,
        db: AsyncSession,
        *,
        deliverable_id: uuid.UUID,
        limit: int = 200,
        offset: int = 0,
    ) -> tuple[list[Any], int]:
        """列交付物的动作时间线（数据源 = `audit_logs`，**不建新表**）。

        总纲「尚未解决」第 2 条到此关闭。理由：动作已经逐条写进审计了，
        再建一张表就是**第二份动作历史** —— 两份会漂移，而漂移的那份没人会去对。

        Returns:
            (`DeliverableActionRow` 列表, 总数)。
        """
        await cls.get_or_404(db, deliverable_id=deliverable_id)

        version_ids = (
            await db.execute(
                select(DeliverableVersion.version_id).where(
                    DeliverableVersion.deliverable_id == deliverable_id
                )
            )
        ).scalars().all()

        # ⚠️ **精确匹配**（TODO-291 #11b）—— 此前是 `func.lower(resource_type) == …`
        #    ⇒ ⇒ ⇒ 索引（`ix_audit_logs_resource_type_resource_id`）**用不上**
        #    ⇒ ⇒ ⇒ 而且 `lower()` 把「大小写不同的同名词」也算进来。
        #    ⇒ ⇒ ⇒ 写入方**恰 3 处**（`issue.py` · `sign.py` · 本文件）·
        #    ⇒ ⇒ ⇒ 值**逐字全小写** ⇒ ⇒ ⇒ 改成精确匹配**不丢行**。
        conditions = [
            and_(
                AuditLog.resource_type == "deliverable",
                AuditLog.resource_id == str(deliverable_id),
            )
        ]
        if version_ids:
            # 有版本才加第二个分支 —— 没有版本时 `IN ()` 在 PG 里是语法错误，
            # 塞个空串占位则是「永远不匹配」的哑条件，读代码的人要停下来想一遍
            # 才敢确认它无害。
            conditions.append(
                and_(
                    AuditLog.resource_type == "deliverable_version",
                    AuditLog.resource_id.in_([str(v) for v in version_ids]),
                )
            )
        total = await db.scalar(
            select(func.count()).select_from(AuditLog).where(or_(*conditions))
        )
        rows = (
            await db.execute(
                select(AuditLog)
                .where(or_(*conditions))
                # occurred_at 秒级粒度 ⇒ 必须带 audit_id 兜底，否则同一秒内的
                # 多条动作返回顺序不确定，翻页会漏或重（同本文件读面）。
                .order_by(AuditLog.occurred_at, AuditLog.audit_id)
                .limit(limit)
                .offset(offset)
            )
        ).scalars().all()

        from app.schemas.deliverable import DeliverableActionRow

        items = [
            DeliverableActionRow(
                action=r.action,
                resource_type=r.resource_type or "",
                resource_id=r.resource_id or "",
                actor_user_id=r.user_id,
                detail=r.detail_json,
                created_at=r.occurred_at,
            )
            for r in rows
        ]
        return items, int(total or 0)
