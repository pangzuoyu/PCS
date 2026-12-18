"""ChangeNoticeService — 变更单（RECORD_CHANGE）闭环（ADR-0008）。

变更单 = deliverables 表中 deliverable_type=CHANGE_NOTICE 的一行；
1:1 扩展表 change_notice_details（change_type/reason/triggered_by/source_record_type）。

ADRS：
- ADR-0008：变更单 = 交付物子类型（编号模板映射 PR/KDC，默认 3 级矩阵
  CHANGE_NOTICE_3_LEVEL，版本目的 ISSUED_FOR_CHANGE）
- ADR-0002：APPROVED 后系统自动将绑定记录 CHANGED → CHECKED 并写入
  change_resolved_by

SIM-38（2026-09-11）：一键变更单闭环（创建 + 审批触发记录状态联动）。

7 值 change_type 枚举（spec V1.0 §4）：
DATA_CORRECTION / PROCESS_CHANGE / UPSTREAM_CHANGE / CLIENT_COMMENT /
RECORD_CANCELLATION / CHANGE_REVERSAL / OTHER

2 值 triggered_by 枚举：MANUAL / UPSTREAM_CHANGE
"""
from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    AuditAction,
    DeliverableSignStatus,
    RecordSignStatus9,
    WorkflowProgressState,
    WorkflowType,
)
from app.db.locking import build_record_for_update_stmt
from app.models.deliverable import (
    ChangeNoticeDetail,
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    RecordChangeSnapshot,
)
from app.schemas.notification import NotificationPayload
from app.services.audit_service import AuditService
from app.services.deliverable_service import (
    DeliverableService,
    build_deliverable_for_update_stmt,
)
from app.services.exceptions import PcsError
from app.services.numbering_service import NumberingService
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.workflow_progress_writer import record_step


class ChangeType(str, enum.Enum):
    """变更类型 7 值（spec V1.0 §4）。"""

    DATA_CORRECTION = "DATA_CORRECTION"
    PROCESS_CHANGE = "PROCESS_CHANGE"
    UPSTREAM_CHANGE = "UPSTREAM_CHANGE"
    CLIENT_COMMENT = "CLIENT_COMMENT"
    RECORD_CANCELLATION = "RECORD_CANCELLATION"
    CHANGE_REVERSAL = "CHANGE_REVERSAL"
    OTHER = "OTHER"


class TriggeredBy(str, enum.Enum):
    """触发来源 2 值（spec V1.0 §4）。"""

    MANUAL = "MANUAL"
    UPSTREAM_CHANGE = "UPSTREAM_CHANGE"


# 合法 change_type 集合（与 ChangeType.__members__ 等价；保留显式 Set 给校验器）
ALLOWED_CHANGE_TYPES: set[str] = {ct.value for ct in ChangeType}


class ChangeNoticeService:
    """变更单服务（SIM-38 闭环）。

    公开 API：
    - create_change_notice：创建 deliverables + change_notice_details 双表
    - close_on_approved：签完最后一步 ⇒ 自动关掉绑定的记录（CHANGED → CHECKED）
    - cancel_change_notice：取消（不联动记录，由 record_obsolete 走自身 OBSOLETE）
    """

    @classmethod
    async def _load_record_sign_status(
        cls,
        db: AsyncSession,
        record_id: uuid.UUID,
        record_table: type | None = None,
    ) -> str | None:
        """从 record_id 推断所属业务表的 sign_status。

        record_table 传入时直接 db.get；未传时返回 None（由调用方先校验存在性）。
        """
        if record_table is None:
            return None
        rec = await db.get(record_table, record_id)
        if rec is None:
            return None
        return getattr(rec, "sign_status", None)

    @classmethod
    async def _check_record_charged(
        cls,
        db: AsyncSession,
        record_id: uuid.UUID,
        record_table: type,
    ) -> Any:
        """校验记录存在且 sign_status == CHANGED。**返回该行**。

        返回行而不只是校验：建单要把它写进 `deliverable_record_bindings`
        （记录哈希 = 新旧哈希对比的「新」那一半）⇒ 再查一次既多一次查询，
        又让「校验用的行」和「绑定的行」可能不是同一行。
        """
        rec = await db.get(record_table, record_id)
        if rec is None:
            raise PcsError(
                f"记录 {record_id} 不存在",
                code="CHANGE_NOTICE_RECORD_NOT_FOUND",
                status=404,
            )
        if getattr(rec, "sign_status", None) != RecordSignStatus9.CHANGED.value:
            raise PcsError(
                f"记录 {record_id} 当前 {rec.sign_status} 不能发起变更单"
                f"（仅 CHANGED 状态可发起）",
                code="CHANGE_NOTICE_BAD_STATE",
                status=422,
            )
        return rec

    @classmethod
    async def _get_detail_by_deliverable(
        cls,
        db: AsyncSession,
        deliverable_id: uuid.UUID,
        detail_model: type | None = None,
    ) -> ChangeNoticeDetail | None:
        """根据 deliverable_id 查 change_notice_details。

        detail_model 默认 ChangeNoticeDetail；测试可注入 fake 类。
        """
        model = detail_model if detail_model is not None else ChangeNoticeDetail
        return (
            await db.execute(
                select(model).where(model.deliverable_id == deliverable_id)
            )
        ).scalar_one_or_none()

    @classmethod
    async def create_change_notice(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        record_id: uuid.UUID,
        change_type: ChangeType,
        reason: str,
        triggered_by: TriggeredBy,
        actor: Any,
        record_table: type | None = None,
        record_ids: list[uuid.UUID] | None = None,
    ) -> dict[str, Any]:
        """创建变更单（ADR-0008）。

        ## 三处「不得不」

        1. **签署矩阵**：变更单是交付物子类型，`Deliverable.matrix_id` 是
           NOT NULL + FK ⇒ 必须绑矩阵。矩阵从哪来由
           `SignatureMatrixService.ensure_change_notice_matrix` 惰性建行
           （`signature_matrices` 表原本恒 0 行且全仓无创建方 —— 没有它，
           变更单这条路根本走不通）。
        2. **scope 逐单唯一**：`uq_deliverables_scope` =
           (project_id, deliverable_type, scope_type, scope_value)
           ⇒ 用 PROJECT_ALL/ALL 的话，**同一项目的第二张变更单插不进去**。
           ⇒ 改用 CUSTOM + `CHANGE_NOTICE:{记录表名}:{记录ID}`。
        3. **观测写入点 2a**（ADR-0047 §①）：创建即写一行 CHANGE_NOTICE /
           PENDING —— 「流程已发起、尚未关闭」，不是 COMPLETED。

        Args:
            db: 异步 Session
            project_id: 项目 UUID
            record_id: 触发变更的业务记录 PK（必须处于 CHANGED 状态）
            change_type: 7 值 ChangeType
            reason: 变更原因（人类可读）
            triggered_by: MANUAL / UPSTREAM_CHANGE
            actor: 触发者（带 user_id）
            record_table: 业务记录 ORM 模型（用于查 sign_status）
            record_ids: **本次变更影响的全部记录**（TODO-078）—— 必须**包含**
                `record_id`（路径里的那条）；`None` / 空 ⇒ 只有 `record_id`
                （单记录 = 旧行为，**向后兼容**）。

        Returns:
            dict 形如 {"deliverable_id": ..., "workflow_id": ..., "matrix_id": ...,
                       "detail": {...}, "title": ..., "doc_no": ...}
            （轻量 DTO，避免 ORM 跨 Session 误用）

        Raises:
            PcsError 404 if record_id not found
            PcsError 422 if record.sign_status != "CHANGED"
            PcsError 409 if 该记录已有变更单
            PcsError 422 if `record_ids` 不含 `record_id` / 某条不属于本项目
        """
        # 1. 校验：record 必须存在且为 CHANGED 状态
        record: Any = None
        if record_table is not None:
            record = await cls._check_record_charged(db, record_id, record_table)
            record_type_name = record_table.__name__
            # ⚠️ **项目一致性自查**（TODO-084 第 2 条）：端点层今天传的是
            # `record.project_id`（对），但 service 是**对外入口** ⇒ 调用方
            # 传错项目 ⇒ 变更单建到别的项目名下，而 binding 指向一条**不属
            # 于该项目的记录** ⇒ 关闭凭证跨项目、审计链断。
            record_project_id = getattr(record, "project_id", None)
            if record_project_id is not None and record_project_id != project_id:
                raise PcsError(
                    f"记录 {record_id} 属于项目 {record_project_id}，"
                    f"不能建到项目 {project_id} 名下",
                    code="CHANGE_NOTICE_PROJECT_MISMATCH",
                    status=422,
                )
        else:
            # 无 record_table：**查不到记录状态** ⇒ 一律 422（不许建单）。
            # ⚠️ 旧注释写「不阻断」是错的：`_load_record_sign_status(None)` 恒返回
            # None ⇒ 下面必然抛 422。留着的意义只是「调用方忘了传 record_table
            # 时错误消息说的是状态不对而不是参数不对」。
            record_sign_status = await cls._load_record_sign_status(
                db, record_id, record_table=None,
            )
            if record_sign_status != RecordSignStatus9.CHANGED.value:
                raise PcsError(
                    f"记录 {record_id} 当前 {record_sign_status} 不能发起变更单",
                    code="CHANGE_NOTICE_BAD_STATE",
                    status=422,
                )
            record_type_name = ""

        # ⚠️ **变更单自己的 uuid**（编号与 scope 都由它派生 ⇒ 逐单唯一）。
        #    ⚠️ **不能**用记录 id 派生：一条记录**可以**有多张变更单
        #    （作废一张 ⇒ 另起一张）⇒ 记录派生的编号/scope 会撞唯一约束
        #    ⇒ 未捕获的 IntegrityError（500）。
        notice_id = uuid.uuid4()

        # 2. scope：逐单唯一（见 docstring 第 2 点）
        #    ⚠️ scope **以记录身份开头**（`CHANGE_NOTICE:{表名}:{记录ID}` ⇒ 与
        #    binding 的记录身份一致，由守卫测试钉住）**+ 逐单后缀**（本单的
        #    uuid 前 8 位 ⇒ 同一记录可以有多张单而不撞 `uq_deliverables_scope`）。
        scope_value = (
            f"CHANGE_NOTICE:{record_type_name}:{record_id}:{notice_id.hex[:8]}"
        )

        # 2b. ⚠️ **本次变更影响的记录集合**（TODO-078：一次变更常影响多条记录）
        #     - 必须**包含**主记录（路径里那条）⇒ 否则 422（口径明确）
        #     - 去重、保持顺序
        target_ids: list[uuid.UUID] = []
        for rid in [record_id, *(record_ids or [])]:
            if rid not in target_ids:
                target_ids.append(rid)
        if record_id not in target_ids:  # 防御：主记录永远在集合里
            target_ids.insert(0, record_id)
        extra_ids = [rid for rid in target_ids if rid != record_id]
        if record_ids is not None and record_id not in record_ids:
            raise PcsError(
                f"变更记录的集合必须包含路径里的记录 {record_id}",
                code="CHANGE_NOTICE_RECORD_SET_INVALID",
                status=422,
            )

        # 2c. 集合里**每一条**都要：存在 + CHANGED + 属于本项目 + 没有未关闭的变更单
        records: list[Any] = [record] if record is not None else []
        for rid in extra_ids:
            rec = await cls._check_record_charged(db, rid, record_table)
            rec_project_id = getattr(rec, "project_id", None)
            if rec_project_id is not None and rec_project_id != project_id:
                raise PcsError(
                    f"记录 {rid} 属于项目 {rec_project_id}，"
                    f"不能建到项目 {project_id} 名下",
                    code="CHANGE_NOTICE_PROJECT_MISMATCH",
                    status=422,
                )
            records.append(rec)

        # 3. 集合里任一条**已有未关闭的变更单** ⇒ 409（明说，不是撞唯一约束）
        #    ⚠️ 按 **binding** 找（而不是 scope_value）—— 多记录变更单的
        #    scope 只标识主记录 ⇒ 次要记录在 scope 里查不到 ⇒ 必须按 binding。
        #    「未关闭」= 交付物**不是** APPROVED（已批准的那张已经关过记录了）。
        for rid in target_ids:
            existing = await cls._find_open_notice_for_record(
                db, record_type=record_type_name, record_id=rid
            )
            if existing is not None:
                raise PcsError(
                    f"记录 {rid} 已有变更单 {existing.doc_no}"
                    f"（一条记录同时只在**一张未关闭**的变更单里）",
                    code="CHANGE_NOTICE_ALREADY_EXISTS",
                    status=409,
                )

        # 4. 签署矩阵（惰性建行 —— 没有它变更单建不出来）
        matrix = await SignatureMatrixService.ensure_change_notice_matrix(
            db, project_id=project_id
        )
        # ⚠️ **签发链矩阵**（批 2 · 人裁 ②）：矩阵粒度 = 交付物类型 × 目的
        #    ⇒ 变更单的签发矩阵 = (CHANGE_NOTICE × ISSUED_FOR_CHANGE)
        #    ⇒ ⇒ ⇒ 版本快照冻结**这张**（不是交付物自带的那张）⇒ ⇒ ⇒
        #    「哪一版谁签的」可追，且与签发链一致。
        #    ⚠️ **种子 = 项目已绑的变更单矩阵** ⇒ 默认情形下**签名步骤不变**
        #    （那张自定义矩阵的 (类型, 目的) 不匹配时 ⇒ 走内置 3 级模板 ⇒
        #    **逐值相等闸**（人裁 ④）仍成立 ⇒ 不签出「目的不符」的版本）。
        issuance_matrix = await SignatureMatrixService.ensure_issuance_matrix(
            db,
            project_id=project_id,
            doc_type="CHANGE_NOTICE",
            version_purpose="ISSUED_FOR_CHANGE",
            seed_matrix=matrix,
        )
        # ⚠️ 矩阵**没有可用步骤** ⇒ 422（明说）。
        # 否则变更单建出来了、观测行也写了 PENDING，但它**一步都签不了**
        # ⇒ 变更单永远停在「进行中」，而甘特图上却会一路走到 COMPLETED ——
        # 「看起来走完了，其实一步没签」。
        if not SignatureMatrixService.parse_steps(matrix):
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 没有可用步骤"
                "（变更单需要 3 级校审才能推进）",
                code="SIGNATURE_MATRIX_INVALID",
                status=422,
            )

        # 5. 创建 deliverables 行（deliverable_type=CHANGE_NOTICE）
        # ⚠️ **编号走编号模板**（TODO-073）—— 编号是给用户看的（要口述、要检索）
        #    ⇒ `CN-{32 位 uuid hex}` 只保证唯一、**不可读** ⇒ 渲染成
        #    `{项目号}-CHANGE_NOTICE-{序号}`。
        #    ⚠️ **必须在建行之前**取号：`uq_deliverables_doc_no` 是**全局唯一**
        #    ⇒ 「先建行、编号后补」会让同一事务里的第二张变更单撞唯一约束
        #    （两行的编号都是空串）⇒ 500。
        numbering_template = await NumberingService(db).get_or_create_change_notice_template()
        doc_no = await DeliverableService.render_doc_no(
            db,
            project_id=project_id,
            template_id=numbering_template.template_id,
            doc_type="CHANGE_NOTICE",
        )
        deliverable = Deliverable(
            deliverable_id=notice_id,
            project_id=project_id,
            deliverable_type="CHANGE_NOTICE",
            scope_type="CUSTOM",
            scope_value=scope_value,
            doc_no=doc_no,
            doc_no_mode="TEMPLATE",
            numbering_template_id=numbering_template.template_id,
            title=f"变更单 - {change_type.value}",
            current_rev="0",
            version_purpose="ISSUED_FOR_CHANGE",
            sign_status=DeliverableSignStatus.DRAFT,
            matrix_id=matrix.matrix_id,
        )
        db.add(deliverable)
        await db.flush()

        # 6. 创建 1:1 扩展 change_notice_details
        detail = ChangeNoticeDetail(
            deliverable_id=deliverable.deliverable_id,
            change_type=change_type.value,
            reason=reason,
            triggered_by=triggered_by.value,
            source_record_type=(record_table.__name__ if record_table else None),
        )
        db.add(detail)
        await db.flush()

        # 7. **建版本行**（ISSUED_FOR_CHANGE）—— 没有版本就进不了签署流程
        #    （`sign_step` 要 version_id）⇒ ADR-0008「一套版本历史」对变更单
        #    才成立。`create_version_row` **不 commit** ⇒ 与建单同一事务。
        version = await DeliverableService.create_version_row(
            db,
            deliverable=deliverable,
            version_purpose="ISSUED_FOR_CHANGE",
            actor_user_id=getattr(actor, "user_id", None),
            version_description=f"变更单版本（{change_type.value}）",
            # ⚠️ 传**签发链解析出的矩阵** ⇒ 版本快照冻结的是「这一版该按
            #    哪张矩阵签」⇒ ⇒ ⇒ 与签署 / 待办路径同源。
            matrix=issuance_matrix,
        )

        # 8. **绑定记录**（ADR-0008：`deliverable_record_bindings` 承载新旧哈希
        #    对比，替代原 `change_notice_record_bindings`）⇒ 记录↔变更单的
        #    权威关联在这里；`scope_value` 只是 scope（两者由守卫测试钉住一致）。
        # ⚠️ **每条记录一行 binding**（TODO-078：一次变更常影响多条记录）
        #    ⇒ 关闭时**批量**关（`close_on_approved`）。
        for rec in records:
            binding = DeliverableRecordBinding(
                deliverable_version_id=version.version_id,
                record_type=(record_table.__name__ if record_table else ""),
                record_id=cls._record_pk_of(rec),
                record_hash=(rec.record_hash or "") if rec is not None else "",
                old_record_hash_before_change=await cls._pre_change_hash(
                    db,
                    record_type=(record_table.__name__ if record_table else ""),
                    record_id=cls._record_pk_of(rec),
                ),
            )
            db.add(binding)
        if not records:
            # ⚠️ **没有 record_table**（查不到记录行）⇒ 仍写一行（record_type 空）
            #    —— 旧行为；此时 `close_on_approved` 会因找不到模型而**响亮失败**。
            db.add(
                DeliverableRecordBinding(
                    deliverable_version_id=version.version_id,
                    record_type="",
                    record_id=record_id,
                    record_hash="",
                    old_record_hash_before_change=None,
                )
            )
        await db.flush()

        # 9. ⚠️ **观测写入点 2a：变更单的「创建」**（ADR-0047 §① 🔒 service 层）
        #    写 PENDING：流程已发起、尚未关闭（不是 COMPLETED —— 那是关闭时写的）。
        #    `record_step` 不 commit ⇒ 与建单同一事务（观测写失败 ⇒ 建单回滚）。
        await record_step(
            session=db,
            project_id=project_id,
            workflow_type=WorkflowType.CHANGE_NOTICE,
            workflow_id=deliverable.deliverable_id,
            step_order=1,
            step_role="CHANGE_NOTICE",
            state=WorkflowProgressState.PENDING,
            actor_user_id=getattr(actor, "user_id", None),
        )

        # 10. 写 audit
        await AuditService(db).write(
            action=AuditAction.CHANGE_NOTICE_CREATED,
            resource_type="DELIVERABLE",
            resource_id=str(deliverable.deliverable_id),
            user_id=getattr(actor, "user_id", None),
            detail={
                "change_type": change_type.value,
                "triggered_by": triggered_by.value,
                "source_record_id": str(record_id),
                "reason": reason,
                "project_id": str(project_id),
            },
        )

        await db.commit()

        # 11. 返回轻量 DTO
        return {
            "deliverable_id": deliverable.deliverable_id,
            # ⚠️ **行里的真值**（不是常量）—— 建单时交付物被推进到 PENDING
            # （`create_version_row`），但那是**副作用**：万一它没推进，
            # 端点就不该报 PENDING（会骗用户说「在签署中」，而 sign-step 会 409）。
            "sign_status": deliverable.sign_status.value,
            # 签署要用的版本 id（矩阵的 3 级校审作用在它身上）
            "version_id": version.version_id,
            # 观测工作流的 id —— 与 SIGN 不同类（那是版本 id）
            "workflow_id": deliverable.deliverable_id,
            "matrix_id": matrix.matrix_id,
            "project_id": project_id,
            "deliverable_type": "CHANGE_NOTICE",
            "version_purpose": "ISSUED_FOR_CHANGE",
            "doc_no": deliverable.doc_no,
            "title": deliverable.title,
            "detail": {
                "detail_id": detail.detail_id,
                "change_type": detail.change_type,
                "reason": detail.reason,
                "triggered_by": detail.triggered_by,
                "source_record_type": detail.source_record_type,
            },
        }

    @classmethod
    async def refresh_open_bindings(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
        record_hash: str,
        actor_user_id: uuid.UUID | None = None,
    ) -> int:
        """刷新该记录名下**未关闭**变更单的绑定哈希（TODO-086）。返回刷新了几行。

        ## 为什么需要这一步（否则关闭凭证说的不是被关的那条数据）

        「撤销 → 重来」的返工路径里，记录在 CHANGE_PENDING 期间**又被改了**
        ⇒ 记录的当前哈希与变更单建单时记下的**不是同一个** ⇒
        变更单被签完、关掉记录时，它声称「我关的是 hash=X 的那条数据」——
        而记录早就不是 hash=X 了 ⇒ **关闭凭证不可信**。

        ## 刷成什么

        - `record_hash` = 记录**当前**哈希（本次 apply-change 之后的）
        - `old_record_hash_before_change` = **本次**变更前的哈希
          = 最新 ACTIVE 的 BEFORE_CHANGE 快照哈希（与建单时**同一口径**
          ⇒ 复用 `_pre_change_hash`）

        ## 只刷「未关闭」的

        已 APPROVED 的变更单**已经关过记录**了 ⇒ 它的绑定描述的是**那一轮**
        的哈希 ⇒ 改它 = 篡改历史。

        ## 调用点

        `records_actions.apply_change`（CHANGE_PENDING → CHANGED）——
        那是记录**再次**变 CHANGED 的唯一入口 ⇒ 刷新的时机只有这一处。
        ⚠️ 与状态迁移**同一事务**（调用方在 commit 之前调本方法）。
        """
        rows = (
            await db.execute(
                select(DeliverableRecordBinding, Deliverable.deliverable_id)
                .join(
                    DeliverableVersion,
                    DeliverableVersion.version_id
                    == DeliverableRecordBinding.deliverable_version_id,
                )
                .join(
                    Deliverable,
                    Deliverable.deliverable_id == DeliverableVersion.deliverable_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    Deliverable.deliverable_type == "CHANGE_NOTICE",
                    # ⚠️ 与 `_find_open_notice_for_record` **同一口径**：只有
                    #    「开着」（DRAFT/PENDING）的变更单需要刷新。
                    Deliverable.sign_status.in_(
                        [
                            DeliverableSignStatus.DRAFT.value,
                            DeliverableSignStatus.PENDING.value,
                        ]
                    ),
                )
            )
        ).all()
        if not rows:
            return 0

        old_hash = await cls._pre_change_hash(
            db, record_type=record_type, record_id=record_id
        )
        for binding, _deliverable_id in rows:
            binding.record_hash = record_hash
            binding.old_record_hash_before_change = old_hash
        await db.flush()

        await AuditService(db).write(
            action=AuditAction.CHANGE_NOTICE_BINDING_REFRESHED,
            resource_type="DELIVERABLE",
            resource_id=str(rows[0][1]),
            user_id=actor_user_id,
            detail={
                "record_type": record_type,
                "record_id": str(record_id),
                "record_hash": record_hash,
                "old_record_hash_before_change": old_hash,
                "refreshed_bindings": len(rows),
            },
        )
        return len(rows)

    @classmethod
    async def _pre_change_hash(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
    ) -> str | None:
        """该记录最新 ACTIVE 的 BEFORE_CHANGE 快照里的哈希（没有 ⇒ None）。

        ⚠️ 查询形状与 `state_machine._restore_snapshot_if_needed` **一致**
        （同表、同过滤、同排序）—— 两处对「快照是什么」的判断若不同，
        就会一个恢复的是 A 快照、另一个记的是 B 快照的哈希。
        """
        snapshot = (
            await db.execute(
                select(RecordChangeSnapshot)
                .where(
                    RecordChangeSnapshot.record_type == record_type,
                    RecordChangeSnapshot.record_id == record_id,
                    RecordChangeSnapshot.snapshot_status == "ACTIVE",
                )
                .order_by(RecordChangeSnapshot.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        return snapshot.record_hash if snapshot is not None else None

    @classmethod
    async def _notify_approved(cls, db, *, deliverable, detail) -> list[NotificationPayload]:
        """审批通过的通知触发（用户 2026-10-20 裁决的最小接线集合）。

        收件人 = 项目的 DESIGNER。**为什么不是「变更单的申请人」** ——
        `ChangeNoticeDetail` 上没有申请人字段（`triggered_by` 是
        `MANUAL`/`UPSTREAM_CHANGE` 这样的来源枚举，不是用户）。唯一有既定
        语义的受众是项目的设计人：记录状态因这次审批而变了，而他们要重新算。

        无人可通知时不额外 commit —— 多一次提交没有任何数据好处。
        """
        from app.core.enums import NotificationKind
        from app.schemas.notification import NotificationDetail
        from app.services.notifications.notify import notify_role

        return await notify_role(
            db,
            role="DESIGNER",
            kind=NotificationKind.CHANGE_NOTICE_APPROVED,
            title=f"变更单「{getattr(deliverable, 'title', '')}」已批准",
            body="变更已生效，绑定的记录状态已更新",
            detail=NotificationDetail(
                project_id=deliverable.project_id,
                deliverable_id=deliverable.deliverable_id,
                workflow_type="CHANGE_NOTICE",
                reason=detail.reason,
            ),
            project_id=deliverable.project_id,
        )

    @classmethod
    async def close_on_approved(
        cls,
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        actor_user_id: uuid.UUID | None,
    ) -> dict[str, Any]:
        """变更单被签到最后一步（APPROVED）⇒ **自动**关掉那条记录。

        ADR-0008：「变更单 APPROVED 后**系统自动**将绑定记录 CHANGED → CHECKED
        并写入 `change_resolved_by`；被驳回则回 DRAFT，绑定记录保持 CHANGED」。

        ## 为什么触发点在**签最后一步**那里，而不是另一个「审批」端点

        「自动」= 状态被推成 APPROVED 的那一刻 ⇒ 触发点必须在那儿
        （`DeliverableService.sign_step`）。另开一个审批端点 ⇒ 矩阵形同虚设
        （谁都能直接批准，3 级校审不生效）。

        ## 记录的关联从哪来

        `deliverable_record_bindings`（ADR-0008 指定）—— 按**交付物**找
        （不是按版本）：变更单被退回后重新签发会有第 2 个版本，但**记录还是
        那条记录** ⇒ 关联不能绑在单个版本上。

        Raises:
            PcsError 409 `CHANGE_NOTICE_RECORD_LINK_MISSING` —— 找不到记录
                （响亮失败：静默跳过 = 变更单批准了而记录永远停在 CHANGED）。

        ## ⚠️ 记录行**持锁读**（TODO-253）

        「记录还在不在 CHANGED」这个闸 ⇒ ⇒ ⇒ 必须读**锁住的那一行**
        ⇒ ⇒ ⇒ 读法走共用核心 `build_record_for_update_stmt`
        （`with_for_update` + `populate_existing`）⇒ ⇒ ⇒ 醒来后**重读**已提交状态。
        ⇒ ⇒ ⇒ 否则（`db.get` 命中 identity map ⇒ 返回旧副本）
        ⇒ ⇒ ⇒ 并发下会把**已作废**的记录**复活**成 CHECKED。
        ⇒ ⇒ ⇒ **锁序** = Deliverable → DeliverableVersion → 记录行（父先子先）。
        """
        bindings = await cls._find_record_bindings(
            db, deliverable_id=deliverable.deliverable_id
        )
        if not bindings:
            raise PcsError(
                f"变更单 {deliverable.deliverable_id} 没有绑定记录"
                f"（deliverable_record_bindings 里找不到）",
                code="CHANGE_NOTICE_RECORD_LINK_MISSING",
                status=409,
            )

        # ⚠️ **批量关闭**（TODO-078：一次变更常影响多条记录）⇒ 逐条关，
        #    每条**各自**校验（还在不在 CHANGED / 模型认不认识 / 记录还在不在）。
        #    ⚠️ 任一条不合格 ⇒ **整批失败**（抛错 ⇒ 事务回滚 ⇒ 一条都不关）
        #    —— 半关半不关 = 一张单关了两条记录而另一条还开着。
        detail = await cls._get_detail_by_deliverable(db, deliverable.deliverable_id)
        closed: list[dict[str, Any]] = []
        # ⚠️ **绑定定序**（TODO-253）：逐条**加锁读**记录行 ⇒ ⇒ ⇒ 两条变更单
        # 若绑的是**同一批记录**、而绑定行的顺序**不同** ⇒ ⇒ ⇒ 两边各持一半锁
        # ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**。
        # ⇒ ⇒ ⇒ 锁序必须**全局确定** ⇒ ⇒ ⇒ 按 `(record_type, record_id)` 排序
        # ⇒ ⇒ ⇒ 同一批记录**永远**按同一顺序被锁 ⇒ ⇒ ⇒ 不成环。
        for binding in sorted(
            bindings, key=lambda b: (b.record_type, str(b.record_id))
        ):
            model = await cls._record_model_by_class_name(binding.record_type)
            if model is None:
                raise PcsError(
                    f"变更单 {deliverable.deliverable_id} 绑定的记录类型 "
                    f"{binding.record_type!r} 不在 RECORD_TYPE_REGISTRY 里",
                    code="CHANGE_NOTICE_RECORD_TYPE_UNKNOWN",
                    status=409,
                )
            # ⚠️ **持锁读**（TODO-253）—— 原来用 `db.get` ⇒ ⇒ ⇒ 命中 identity map
            # 时**返回那份旧副本、从不重查** ⇒ ⇒ ⇒ 「记录还在不在 CHANGED」这个闸
            # 读的是**陈旧行** ⇒ ⇒ ⇒ 并发下另一个事务已把记录作废（OBSOLETE），
            # 本处仍按旧值判 CHANGED ⇒ ⇒ ⇒ **无条件写 CHECKED ⇒ 复活一条已作废的记录**。
            # ⇒ ⇒ ⇒ 改走共用核心 `build_record_for_update_stmt`
            # （`with_for_update` + `populate_existing`）⇒ ⇒ ⇒ 醒来后**重读**
            # 已提交的状态 ⇒ ⇒ ⇒ 闸读的是**锁住的那一行**（ADR-0053 D2/C-1）。
            # ⚠️ **锁序**：**Deliverable → DeliverableVersion → 记录行**
            # （本方法由 `sign_step` 在持 D 锁 + V 锁后调用 ⇒ 本处的记录行锁
            # 排在最后 ⇒ ⇒ ⇒ 父先子先 · 全仓**没有**「先锁记录行再锁 D」的路径
            # ⇒ ⇒ ⇒ 不成环 ⇒ ⇒ ⇒ ADR-0053 的限制条款随之销号）。
            record = (
                await db.execute(
                    build_record_for_update_stmt(model, binding.record_id)
                )
            ).scalar_one_or_none()
            if record is None:
                raise PcsError(
                    f"变更单 {deliverable.deliverable_id} 绑定的记录 "
                    f"{binding.record_id} 不存在",
                    code="CHANGE_NOTICE_RECORD_NOT_FOUND",
                    status=409,
                )
            # ⚠️ 关之前先看它**还在不在 CHANGED**：记录在变更单签完前可能已被
            # 别处改过（如被弃用）⇒ 无条件写 CHECKED 会**复活一条已作废的记录**。
            if record.sign_status != RecordSignStatus9.CHANGED.value:
                raise PcsError(
                    f"变更单 {deliverable.deliverable_id} 绑定的记录 "
                    f"{binding.record_id} 当前 {record.sign_status}，"
                    f"不是 CHANGED（不能把它关成 CHECKED）",
                    code="CHANGE_NOTICE_RECORD_BAD_STATE",
                    status=409,
                )

            # CHANGED → CHECKED（关闭）+ 记录是谁关的
            record.sign_status = RecordSignStatus9.CHECKED.value
            record.change_resolved_at = datetime.now(UTC)
            record.change_resolved_by = str(actor_user_id)
            # ⚠️ TODO-090：**标记「已对外生效」**（= 被一张 APPROVED 的交付物
            #    绑定）。此前该列**全仓只被读、从不被写 True** ⇒ 读端恒报 False
            #    ⇒ 「这条记录已对外生效了吗」从来没被真正记录过。
            #    ⇒ 写在这里：与门禁 `is_record_effectively_published` 判的是
            #    **同一个事实**、**同一事务** ⇒ 列与门禁不会分叉。
            #    ⚠️ **判据必须是「这张单**已经** APPROVED」**（不是「我正在关它」）
            #    —— 门禁查的就是 `deliverables.sign_status == APPROVED` ⇒ 这里
            #    用同一个判据 ⇒ 列与门禁**永远一致**。
            #    （真实路径：`sign_step` 签完最后一步 ⇒ 先把单推成 APPROVED
            #    ⇒ 再调本方法 ⇒ 两者一致。）
            #    ⚠️ APPROVED 是终态（作废只认 DRAFT/PENDING 的单）⇒ 写 True
            #    之后**不会**回退 ⇒ 不会变成「陈旧的 True」。
            if deliverable.sign_status == DeliverableSignStatus.APPROVED:
                record.locked_by_deliverable = True

            await AuditService(db).write(
                action=AuditAction.CHANGE_NOTICE_APPROVED,
                resource_type="DELIVERABLE",
                resource_id=str(deliverable.deliverable_id),
                user_id=actor_user_id,
                detail={
                    "from": "CHANGED",
                    "to": "CHECKED",
                    "record_type": binding.record_type,
                    "record_id": str(binding.record_id),
                    "change_type": getattr(detail, "change_type", None),
                    "project_id": str(deliverable.project_id),
                },
            )
            closed.append(
                {
                    "record_type": binding.record_type,
                    "record_id": str(binding.record_id),
                    "from": "CHANGED",
                    "to": "CHECKED",
                }
            )

        # ⚠️ **观测写入点 2b 的新位置**：变更单**被签完**（不是「被批准」）⇒
        #    CHANGE_NOTICE 工作流走到 COMPLETED（与 ADR-0047 §① 一致）。
        #    ⚠️ 只写**一行**（工作流 = 变更单，不是记录）—— 多记录变更单
        #    仍然只有**一个** CHANGE_NOTICE 工作流。
        await record_step(
            session=db,
            project_id=deliverable.project_id,
            workflow_type=WorkflowType.CHANGE_NOTICE,
            workflow_id=deliverable.deliverable_id,
            step_order=1,
            step_role="CHANGE_NOTICE",
            state=WorkflowProgressState.COMPLETED,
            actor_user_id=actor_user_id,
        )

        # ⚠️ **通知行**（审批通过的受众 = 项目的 DESIGNER）—— 与业务变更**同一
        #    事务**写，**推送交给调用方**（`sign_step` 在 commit 之后推）。
        #    ⚠️ 此前这段逻辑在**已弃用**的 `approve_change_notice` 里 ⇒ 真实
        #    路径（sign_step → close_on_approved）**不通知任何人**（TODO-080
        #    第 2 条 ⇒ 随该方法一起迁到这条真实路径上）。
        pending_notifications = await cls._notify_approved(
            db, deliverable=deliverable, detail=detail
        )
        return {
            # ⚠️ 形状**向后兼容**（单记录时与旧版逐字一致）：第一条记录 +
            #     全部被关的记录（多记录变更单用）。
            "record_type": closed[0]["record_type"],
            "record_id": closed[0]["record_id"],
            "from": "CHANGED",
            "to": "CHECKED",
            "closed_records": closed,
            # ⚠️ **通知载荷**：由调用方（sign_step）在 commit **之后**推送
            #   （提交前推送 ⇒ commit 失败时用户收到会被回滚的通知）。
            "pending_notifications": pending_notifications,
        }

    @staticmethod
    def _record_pk_of(record: Any) -> uuid.UUID:
        """取记录行的主键（各表主键名不同：`relief_id` / `result_id` / `id` …）。"""
        from sqlalchemy import inspect as sa_inspect

        mapper = sa_inspect(record.__class__)
        pk = mapper.primary_key[0]
        val = getattr(record, pk.name)
        if not isinstance(val, uuid.UUID):
            raise PcsError(
                f"记录主键必须是 UUID，拿到 {type(val).__name__}",
                code="CHANGE_NOTICE_RECORD_PK_INVALID",
                status=500,
            )
        return val

    @classmethod
    async def cancel_change_notice(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
        actor_user_id: uuid.UUID | None,
        reason: str,
    ) -> dict[str, Any]:
        """作废该记录当前**开着**的那张变更单（TODO-069 第 2 条 / TODO-080 第 1 条）。

        ## 为什么需要

        驳回（RETURN）只是让变更单回 DRAFT ⇒ 它**还开着** ⇒ 该记录**仍然**
        被它占着（「一条记录同时只在**一张未关闭**的变更单里」）⇒ 用户想
        「作废这张单、另起一张」**没有路**⇒ 而变更单**没有取消路径** ⇒
        「已取消的单不挡新单」这条规则永远无从验证。

        ## 作废 = 交付物 `sign_status = OBSOLETE`

        交付物签审状态 4 态里已有 **OBSOLETE（已作废）** ⇒ **不需要迁移**。
        ⚠️ 与 `APPROVED` 一样：**作废的单不挡新单**（`_find_open_notice_for_record`
        只认 DRAFT / PENDING）。

        ## 记录怎么办

        **不动**（保持 CHANGED）—— 作废的是**单据**，不是**校核结论**：
        记录仍在等一个关闭凭证 ⇒ 用户可以**重新建单**（现在路通了）或
        **撤销**（request-reversal ⇒ 恢复快照 ⇒ CHECKED ⇒ 重来）。
        ⚠️ 若「作废」顺手把记录关成 CHECKED ⇒ 等于**绕过 3 级校审** ⇒ 不做。

        Raises:
            PcsError 404 `CHANGE_NOTICE_NOT_FOUND` —— 该记录**从来没有**变更单
                （⚠️ 批 F · 用户裁决「统一成 409」后，**404 只剩这一种**）
            PcsError 409 `CHANGE_NOTICE_ALREADY_CLOSED` —— 该记录有变更单但
                **已关闭**（APPROVED / 已作废）**或**撞上**竞态窗口**
                （探针说开着、**锁定后**已被别人关掉 ⇒ 签署通过 / 已作废）
                ⇒ ⇒ ⇒ 本次作废**不生效**
                （⚠️ 「已关闭」这条路径原先走 404 ⇒ 与竞态口径不一致 ⇒ 批 F 统一）
        """
        if not reason or not reason.strip():
            raise PcsError(
                "作废变更单必须填写理由",
                code="CHANGE_NOTICE_CANCEL_REASON_REQUIRED",
                status=422,
            )

        notice = await cls._find_open_notice_for_record(
            db, record_type=record_type, record_id=record_id
        )
        if notice is None:
            # ⚠️ **统一口径**（批 F · 用户裁决）：探针说「没有开着的单」⇒ ⇒ ⇒
            # ⚠️ 分两种情形（**同一个 409 码** ⇒ 用户不用记两套）：
            # ⚠️ · **有单但已关闭**（APPROVED / OBSOLETE）⇒ ⇒ ⇒ **409**
            # ⚠️   `CHANGE_NOTICE_ALREADY_CLOSED`（与**竞态窗口**同一码）
            # ⚠️ · **从来没有单** ⇒ ⇒ ⇒ **404** `CHANGE_NOTICE_NOT_FOUND`
            closed = await cls._find_closed_notice_for_record(
                db, record_type=record_type, record_id=record_id
            )
            if closed is not None:
                raise PcsError(
                    f"变更单 {closed.doc_no} 已关闭（{closed.sign_status.value}），"
                    f"记录 {record_id} 没有开着的变更单可作废",
                    code="CHANGE_NOTICE_ALREADY_CLOSED",
                    status=409,
                )
            raise PcsError(
                f"记录 {record_id} 没有变更单",
                code="CHANGE_NOTICE_NOT_FOUND",
                status=404,
            )

        # ⚠️ **锁 `deliverables` 行**（TODO-248）—— 探针**不加锁** ⇒ ⇒ ⇒
        # ⚠️ 「探针说开着」与「写 OBSOLETE」之间**仍有窗口** ⇒ ⇒ ⇒ 并发下
        # ⚠️ `sign_step`（批 D 已持 D 锁）签成 APPROVED ⇒ ⇒ ⇒ 本处把
        # ⚠️ **APPROVED 覆盖成 OBSOLETE** ⇒ ⇒ ⇒ 已批准的变更单显示成「已作废」
        # ⚠️ （而记录早已被 `close_on_approved` 关成 CHECKED ⇒ 单与记录对不上）。
        # ⇒ ⇒ ⇒ 现在按 id **加锁读**（`populate_existing` ⇒ 不被 identity map
        # ⇒ ⇒ ⇒ 里的旧副本遮蔽）⇒ ⇒ ⇒ 锁后**重判**状态 ⇒ ⇒ ⇒ 「作废」与「签署」
        # ⇒ ⇒ ⇒ 严格互斥（谁后到谁看到对方的结果）。
        locked = (
            await db.execute(
                build_deliverable_for_update_stmt(notice.deliverable_id)
            )
        ).scalar_one_or_none()
        if locked is None:
            # ⚠️ 行在探针与锁之间**被删**了（真·不存在）⇒ ⇒ ⇒ 404
            raise PcsError(
                f"记录 {record_id} 没有变更单",
                code="CHANGE_NOTICE_NOT_FOUND",
                status=404,
            )
        if locked.sign_status not in (
            DeliverableSignStatus.DRAFT,
            DeliverableSignStatus.PENDING,
        ):
            # ⚠️ **竞态窗口**（探针说开着、锁定后已被别人关掉）⇒ ⇒ ⇒ 409
            # ⚠️ （⚠️ 这个码**只在 docstring 里承诺过、从未被 raise 过**
            # ⚠️ ⚠️ ⇒ 本批让它成真；⚠️ 「本来就已关闭」走的仍是 404 —— 口径差异见
            # ⚠️ ⚠️ `docs/superpowers/plans/2026-12-07-todo-248-249-sign-status-locks.md`
            # ⚠️ ⚠️ §六·5）
            raise PcsError(
                f"变更单 {locked.deliverable_id} 当前状态 "
                f"{locked.sign_status.value}，已被关闭（签署通过或已作废）",
                code="CHANGE_NOTICE_ALREADY_CLOSED",
                status=409,
            )
        notice = locked

        notice.sign_status = DeliverableSignStatus.OBSOLETE
        # ⚠️ **作废附记**（用户 2026-12-07 裁决 **D-1**：作废**不产生 X 版**）
        # ⇒ ⇒ ⇒ 标准的 X 是「一份发出去的文件」，PCS 的作废是**撤销**
        # ⇒ ⇒ ⇒ 两者语义不同 ⇒ ⇒ ⇒ 不合并（合并会让撤销看起来像发了一版）
        # ⇒ ⇒ ⇒ 作废信息（原因 / 操作人 / 时间）写进**交付物行** ⇒ ⇒ ⇒
        # 零版本行、审计可追。
        # ⚠️ **审计里也有一份**（`CHANGE_NOTICE_CANCELLED`）⇒ ⇒ ⇒ 本列是
        # **给人看的那一份**（列表 / 详情直接可见，不必翻审计）。
        notice.void_note = (
            f"作废：{reason}"
            f"（操作人 {actor_user_id or '系统'} · "
            f"{datetime.now(UTC).isoformat(timespec='seconds')}）"
        )
        await db.flush()

        await AuditService(db).write(
            action=AuditAction.CHANGE_NOTICE_CANCELLED,
            resource_type="DELIVERABLE",
            resource_id=str(notice.deliverable_id),
            user_id=actor_user_id,
            detail={
                "record_type": record_type,
                "record_id": str(record_id),
                "reason": reason,
                "doc_no": notice.doc_no,
                "project_id": str(notice.project_id),
            },
        )

        # ⚠️ 观测：CHANGE_NOTICE 工作流**没有走完** ⇒ FAILED（与签署被退回
        #    同口径：sign_step 的 RETURN 也写 FAILED）。
        await record_step(
            session=db,
            project_id=notice.project_id,
            workflow_type=WorkflowType.CHANGE_NOTICE,
            workflow_id=notice.deliverable_id,
            step_order=1,
            step_role="CHANGE_NOTICE",
            state=WorkflowProgressState.FAILED,
            actor_user_id=actor_user_id,
        )

        return {
            "deliverable_id": str(notice.deliverable_id),
            "doc_no": notice.doc_no,
            "record_type": record_type,
            "record_id": str(record_id),
            "sign_status": DeliverableSignStatus.OBSOLETE.value,
        }

    @classmethod
    async def _find_open_notice_for_record(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
    ) -> Deliverable | None:
        """按**记录**找它当前所在的那张**未关闭**变更单（没有 ⇒ None）。

        ⚠️ **按 binding 找**（不是按 `scope_value`）：多记录变更单的 scope
        只标识**主记录** ⇒ 次要记录在 scope 里查不到 ⇒ 只能按 binding 查。

        ⚠️ 「未关闭」= 交付物**不是** `APPROVED` —— 已批准的那张**已经关过
        记录了**（记录回到 CHECKED）⇒ 不该再挡住新变更单。
        """
        return (
            await db.execute(
                select(Deliverable)
                .join(
                    DeliverableVersion,
                    DeliverableVersion.deliverable_id == Deliverable.deliverable_id,
                )
                .join(
                    DeliverableRecordBinding,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    Deliverable.deliverable_type == "CHANGE_NOTICE",
                    # ⚠️ 「**开着**」= DRAFT / PENDING —— **不是** APPROVED（已关过
                    #    记录）也**不是** OBSOLETE（已作废，TODO-080 第 1 条）。
                    Deliverable.sign_status.in_(
                        [
                            DeliverableSignStatus.DRAFT.value,
                            DeliverableSignStatus.PENDING.value,
                        ]
                    ),
                )
                .limit(1)
            )
        ).scalar_one_or_none()

    @classmethod
    async def _find_closed_notice_for_record(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
    ) -> Deliverable | None:
        """按**记录**找它**已关闭**（APPROVED / OBSOLETE）的那张变更单（没有 ⇒ None）。

        ⚠️ **只用于报错分类**（批 F · 用户裁决「统一成 409」）：探针
        （`_find_open_notice_for_record`）说「没有开着的单」时，本方法区分两种情形：

        · **找到**（已关闭）⇒ ⇒ ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**
          ⇒ ⇒ ⇒ 与「竞态窗口」**同一口径**（批 E 之前是 404 ⇒ 用户要记两套码）
        · **找不到** ⇒ ⇒ ⇒ **404 `CHANGE_NOTICE_NOT_FOUND`**
          ⇒ ⇒ ⇒ 该记录**从来没有**变更单（**这才是真的「不存在」**）

        ⚠️ **不加锁** ⇒ 本方法**不做任何写** ⇒ ⇒ ⇒ 无交错风险
        ⇒ ⇒ ⇒ 真正要写的地方走批 E 的「加锁读 + 锁后重判」。
        """
        return (
            await db.execute(
                select(Deliverable)
                .join(
                    DeliverableVersion,
                    DeliverableVersion.deliverable_id == Deliverable.deliverable_id,
                )
                .join(
                    DeliverableRecordBinding,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    Deliverable.deliverable_type == "CHANGE_NOTICE",
                    # ⚠️ 「**已关闭**」= APPROVED（签署通过）/ OBSOLETE（已作废）
                    Deliverable.sign_status.in_(
                        [
                            DeliverableSignStatus.APPROVED.value,
                            DeliverableSignStatus.OBSOLETE.value,
                        ]
                    ),
                )
                .order_by(Deliverable.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    @classmethod
    async def get_open_notice_summary(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
    ) -> dict[str, Any]:
        """该记录当前**开着**的变更单摘要（没有 ⇒ `has_open_notice=False`）。

        ## 为什么要有这个读口

        前端要能区分「这条记录**还没有**变更单」与「**已经有一张**开着的变更单」
        ⇒ 前者可以「创建变更单」、后者只能「作废」（再建一张会被 409
        `CHANGE_NOTICE_ALREADY_EXISTS` 挡掉）。
        ⇒ 记录状态**看不出来**（两种情况记录都是 CHANGED）⇒ 必须查。

        ⚠️ 「开着」= DRAFT / PENDING（与 `_find_open_notice_for_record` **同一
        口径**）—— 已 APPROVED（已关过记录）/ 已 OBSOLETE（已作废）都**不算**。
        """
        row = (
            await db.execute(
                select(Deliverable, DeliverableVersion.version_id)
                .join(
                    DeliverableVersion,
                    DeliverableVersion.deliverable_id == Deliverable.deliverable_id,
                )
                .join(
                    DeliverableRecordBinding,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    Deliverable.deliverable_type == "CHANGE_NOTICE",
                    Deliverable.sign_status.in_(
                        [
                            DeliverableSignStatus.DRAFT.value,
                            DeliverableSignStatus.PENDING.value,
                        ]
                    ),
                )
                .limit(1)
            )
        ).first()
        if row is None:
            return {
                "record_type": record_type,
                "record_id": str(record_id),
                "has_open_notice": False,
                "deliverable_id": None,
                "version_id": None,
                "doc_no": None,
                "sign_status": None,
                "title": None,
            }
        notice, version_id = row
        return {
            "record_type": record_type,
            "record_id": str(record_id),
            "has_open_notice": True,
            "deliverable_id": str(notice.deliverable_id),
            "version_id": str(version_id),
            "doc_no": notice.doc_no,
            "sign_status": str(notice.sign_status.value),
            "title": notice.title,
        }

    @classmethod
    async def _find_record_bindings(
        cls, db: AsyncSession, *, deliverable_id: uuid.UUID
    ) -> list[DeliverableRecordBinding]:
        """按**交付物**找它绑的**全部**记录（不按版本 —— 见 `close_on_approved`）。

        ⚠️ **多行**（TODO-078）：一次变更常影响多条记录 ⇒ binding 写多行 ⇒
        关闭时**批量**关。
        """
        rows = (
            await db.execute(
                select(DeliverableRecordBinding)
                .join(
                    DeliverableVersion,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .where(DeliverableVersion.deliverable_id == deliverable_id)
            )
        ).scalars().all()
        # ⚠️ **去重**（按 record_id）：变更单重新签发会有多个版本 ⇒ 同一个
        #    版本可能被 join 命中多次 ⇒ 不去重会把同一条记录关两遍。
        seen: set[uuid.UUID] = set()
        unique: list[DeliverableRecordBinding] = []
        for row in rows:
            if row.record_id in seen:
                continue
            seen.add(row.record_id)
            unique.append(row)
        return unique

    @staticmethod
    async def _record_model_by_class_name(name: str) -> type | None:
        """记录类型的**类名** → ORM 模型。

        ⚠️ 按**类名**找而不是按注册表的键：binding 里存的是 ORM 类名
        ⇒ 按键找会漏（历史上键风格还不统一 —— `PipingResult` / `CvResult`
        混着 —— TODO-055 已把那 5 个键改成类名 ⇒ 现在两者等价，
        这里保留「按类名找」是因为它**直接**对应 binding 里存的值）。
        """
        from app.services.calc_lineage import RECORD_TYPE_REGISTRY

        for model in RECORD_TYPE_REGISTRY.values():
            if getattr(model, "__name__", None) == name:
                return model
        return None

__all__ = [
    "ChangeNoticeService",
    "ChangeType",
    "TriggeredBy",
    "ALLOWED_CHANGE_TYPES",
]
