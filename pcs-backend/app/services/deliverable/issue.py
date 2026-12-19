"""交付物**签发面**（签发簇 · TODO-098 拆分）。

从 `app/services/deliverable_service.py` **逐字搬运** ⇒ ⇒ ⇒ **行为零变化**
（无分支 / 错误码 / SQL 语义 / 锁语义改动）。

⚠️ **加锁 builder 必须经 `deliverable_service` 模块对象取** ⇒ ⇒ ⇒
`tests/services/test_deliverable_sign_step_lock.py` 的 monkeypatch 打桩的是
**模块属性** ⇒ ⇒ ⇒ 直接 `from … import` 名字会绕过打桩 ⇒ ⇒ ⇒ 接线守卫变
**假闸门**（bug-2131 同形）⇒ ⇒ ⇒ 故这里用**惰性 import**。

⚠️ 类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    AuditAction,
    DeliverableSignStatus,
    INTERNAL_REVIEW_VERSION_PURPOSES,
)
from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    ProjectIssuanceMatrixBinding,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.services import revision_sequence
from app.services.audit_service import AuditService
from app.services.signature_matrix_service import SignatureMatrixService


class DeliverableService:
    """交付物签发面（mixin）。**逐字搬运自 `deliverable_service.py`。**"""

    # ------------------------------------------------------------------
    # 写面（P9A B1：issue）
    # ------------------------------------------------------------------

    @classmethod
    async def issue(
        cls,
        db: AsyncSession,
        *,
        deliverable_id: uuid.UUID,
        version_purpose: str,
        actor_user_id: uuid.UUID,
        version_description: str = "",
        rev: str | None = None,
        record_snapshot: dict | None = None,
    ) -> DeliverableVersion:
        """签发一个新版本（SPEC P9A-DLV-001/002/003）。

        步骤：
        1. 矩阵必须**真的绑在这个项目上**（`project_signature_matrix_bindings`）——
           `Deliverable.matrix_id` 是 NOT NULL，但 NOT NULL 只保证有值，
           不保证这个矩阵是这个项目选的。
        2. 幂等：同一 (deliverable, version_purpose) 已有版本 ⇒ 409。
        3. **状态闸**（TODO-252）：`sign_status ∈ {APPROVED, OBSOLETE}` ⇒ 409
           `DELIVERABLE_NOT_REISSUABLE`（终态不再签发新版本 ⇒ 免得**已批准的交付物
           被降回「签署中」**、与已被关成 CHECKED 的绑定记录**对不上**）。
        4. 编号：绑了 `numbering_template_id` 才重新取号，否则保留创建时的号。
        5. rev = 已有版本里最大的整数号 + 1（首个为 1）。
        6. 建版本行 + 推进交付物（DRAFT → PENDING，current_rev/version_purpose 跟随）
           + 写审计，**同一事务** commit。

        Returns:
            新建的 `DeliverableVersion` 行。

        ## 为什么整段在 **D 行锁**下（TODO-249）

        本方法对交付物行是**读-改-写**：
        ① 幂等探针（有没有同 version_purpose 的版本）· ② `_next_rev`
        （下一个 rev = 已有版本最大号 + 1）· ③ `sign_status = PENDING`。

        ⚠️ 之前用 `get_or_404`（`db.get`）读 ⇒ ⇒ ⇒ 放进 identity map 的
        **那份副本从不被重查** ⇒ ⇒ ⇒ 且 `deliverables` 行**不取任何锁**
        ⇒ ⇒ ⇒ 两个并发 `issue` 各自按自己的快照走 ⇒ ⇒ ⇒
        ① 两边都过幂等探针（探针是**普通读**，看到的是对方**未提交**的行）
        ⇒ ⇒ ⇒ ② `_next_rev` 算出**同一个 rev**（`deliverable_versions` **没有**
        `(deliverable_id, rev)` 唯一约束 ⇒ 两行同 rev 版本）
        ⇒ ⇒ ⇒ ③ 两边都写 PENDING ⇒ ⇒ ⇒ **后者覆盖前者**。

        ⇒ ⇒ ⇒ 现在整段在 `build_deliverable_for_update_stmt` 的**锁窗口**内：
        第二个 `issue` 要等第一个提交 ⇒ ⇒ ⇒ 醒来后**重读**到已提交的版本行
        ⇒ ⇒ ⇒ 幂等探针命中 ⇒ ⇒ ⇒ **409**（而不是产出第二个同 rev 版本）。

        ⚠️ **锁序**：**Deliverable → DocNoSequence**（取号走 `next_value` 的行锁）
        ⇒ ⇒ ⇒ 父先子先；全仓**没有**「先取号再锁已存在交付物」的路径
        ⇒ ⇒ ⇒ 不成环（`create_change_notice` 在取号后只 **INSERT 新行**）。
        """
        # ⚠️ **加锁 builder 必须经 `deliverable_service` 模块对象取** ⇒ ⇒ ⇒
        #    monkeypatch 打桩的是**模块属性** ⇒ ⇒ ⇒ 直接 `from … import` 名字
        #    会绕过打桩 ⇒ ⇒ ⇒ 接线守卫变**假闸门**（bug-2131 同形）。
        from app.services import deliverable_service

        # ⚠️ **锁 `deliverables` 行**（TODO-249）—— 错误码与文案与 `get_or_404`
        # ⚠️ **逐字相同** ⇒ ⇒ ⇒ 契约零变化。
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

        await cls._assert_matrix_bound(db, deliverable=deliverable)

        # ⚠️ 幂等探针只问「**有没有**」，**不取那一行**（`.first()` + `limit(1)`）：
        # 退回后可再签发 ⇒ 同一 (交付物, 版本目的) 可能有**多行**版本 ⇒
        # `scalar_one_or_none()` 会抛 `MultipleResultsFound` ⇒ **500**
        # （而本该是 409）⇒ 「驳回 → 再签发」只能走一次，第二次就死。
        duplicated = (
            await db.execute(
                select(DeliverableVersion.rev)
                .where(
                    DeliverableVersion.deliverable_id == deliverable_id,
                    DeliverableVersion.version_purpose == version_purpose,
                )
                .limit(1)
            )
        ).first()
        # ⚠️ 幂等判据 =「有**未退回**的版本」，不是「有版本」。
        # 交付物退回后（`sign_step` 的 RETURN ⇒ DRAFT）必须能**重新签发**：
        # 否则变更单被驳回一次就**永久卡死**（DRAFT ⇒ sign-step 409、
        # issue 409 ⇒ 永远签不了）。
        if duplicated is not None and deliverable.sign_status != DeliverableSignStatus.DRAFT:
            raise PcsError(
                code="DELIVERABLE_ALREADY_ISSUED",
                message=(
                    f"交付物 {deliverable_id} 已有版本目的 {version_purpose} 的版本"
                    f"（rev={duplicated.rev}）"
                ),
                status=409,
            )

        # ⚠️ **状态闸**（TODO-252）：**已批准 / 已作废**的交付物**不再签发新版本**。
        # ⚠️ **为什么幂等闸挡不住**：幂等闸只问「有没有**同 version_purpose** 的版本」
        # ⇒ ⇒ ⇒ 换**另一个**版本目的（ISSUED_FOR_CONSTRUCTION → AS_BUILT）闸**不命中**
        # ⇒ ⇒ ⇒ 而 `create_version_row` **无条件**把 `sign_status` 写成 `PENDING`
        # ⇒ ⇒ ⇒ **已批准的交付物被降回「签署中」**
        # ⇒ ⇒ ⇒ 而它的绑定记录早已被 `close_on_approved` 关成 `CHECKED`
        # ⇒ ⇒ ⇒ ⇒ **单与记录对不上**（单在签、记录已生效）。
        # ⚠️ **这不是竞态，是单请求内的逻辑洞** ⇒ ⇒ ⇒ 行锁挡不住（批 E 的 D 锁
        # 只消除**交错**，消除不了**次序错误**）⇒ ⇒ ⇒ 只能靠**闸**。
        # ⚠️ **闸放在幂等探针之后**：同目的重复签发仍返回**原码**
        # `DELIVERABLE_ALREADY_ISSUED` ⇒ ⇒ ⇒ **既有契约零变化**。
        # ⚠️ **PENDING 仍放行**：「不同版本目的 = 不同版本 ⇒ rev 递增」是**既定语义**
        # （`tests/api/v1/test_deliverable_issue.py::test_second_purpose_gets_rev_two`）
        # ⇒ ⇒ ⇒ 在签署中再签发**另一个目的**是合法的 ⇒ ⇒ ⇒ 只挡**终态**。
        # ⚠️ **取舍**：本闸让「**已批准 → 再签发另一个版本目的**」返回 409
        # ⇒ ⇒ ⇒ 若产品要这个流 ⇒ 必须**连带重开绑定记录**（否则单与记录对不上）
        # ⇒ ⇒ ⇒ 另立 TODO（不在本批）。
        if deliverable.sign_status in (
            DeliverableSignStatus.APPROVED,
            DeliverableSignStatus.OBSOLETE,
        ):
            raise PcsError(
                code="DELIVERABLE_NOT_REISSUABLE",
                message=(
                    f"交付物 {deliverable_id} 当前状态 "
                    f"{deliverable.sign_status.value}，不能再签发新版本"
                ),
                status=409,
            )

        # ⚠️ **版本目的闸**（批 I · SUP-004 §3.5 项目级配置**开始有消费者**）
        # ⚠️ **位置 = 契约**（`docs/solutions/workflow-patterns/
        #    new-guard-must-not-steal-existing-error-code.md`）⇒ ⇒ ⇒
        # ⇒ ⇒ ⇒ 新闸放在**幂等探针之后、状态闸之后** ⇒ ⇒ ⇒ 既有码
        # ⇒ ⇒ ⇒ （`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE`）
        # ⇒ ⇒ ⇒ **永远先赢** ⇒ ⇒ ⇒ 既有前端分支**零影响**。
        # ⚠️ **不能放探针之前**：「同参数重复请求现在返什么码」是**契约**
        # ⇒ ⇒ ⇒ 抢了就破坏（哪怕两个码都是 409 —— **码不同**就是不同分支）。
        seq_cfg = await cls._project_sequence_config(
            db, project_id=deliverable.project_id
        )
        # ① **作废不产版**（用户 2026-12-07 裁决 D-1）⇒ ⇒ ⇒ `issue` 拒收
        #    `VOID` ⇒ ⇒ ⇒ 作废只能走 `cancel_change_notice`（撤绑定 + 写作废附记）
        #    ⇒ ⇒ ⇒ 免得「签发」长出一个 `rev='X'` 的版本行（标准语义是**发布**，
        #    而 PCS 的作废是**撤销** ⇒ 混在一起会让撤销看起来像发了一版）。
        if version_purpose == revision_sequence.VOID_PURPOSE:
            raise PcsError(
                code="DELIVERABLE_VOID_NOT_ISSUABLE",
                message=(
                    "作废（VOID）不产生版本行 ⇒ 请走作废路径"
                    "（cancel），而不是签发（issue）"
                ),
                status=409,
            )
        # ② **项目允许的版本目的**（空列表 = 不限制）
        if seq_cfg.allowed_purposes and version_purpose not in seq_cfg.allowed_purposes:
            raise PcsError(
                code="VERSION_PURPOSE_NOT_ALLOWED",
                message=(
                    f"项目未允许版本目的 {version_purpose}"
                    f"（允许：{', '.join(seq_cfg.allowed_purposes)}）"
                ),
                status=409,
            )
        # ③ **跳过开发段**（`skip_alpha_versions`）⇒ ⇒ ⇒ 开发类目的被拒
        if seq_cfg.skip_alpha_versions and revision_sequence.is_alpha_purpose(
            version_purpose
        ):
            raise PcsError(
                code="VERSION_ALPHA_DISABLED",
                message=(
                    "该项目已配置跳过开发段（A/B/C 字母版）"
                    "⇒ 不能签发开发类版本"
                ),
                status=409,
            )
        # ④ **是否启用竣工版**（SUP-004 §3.5「是否启用As-built」· 批 J）
        if (
            not seq_cfg.enable_as_built
            and version_purpose == revision_sequence.AS_BUILT_PURPOSE
        ):
            raise PcsError(
                code="VERSION_AS_BUILT_DISABLED",
                message=(
                    "该项目已配置不启用竣工版（AS_BUILT）"
                    "⇒ 不能签发竣工版本"
                ),
                status=409,
            )
        # ⑤ **是否启用信息参考版**（SUP-004 §3.5「是否启用Information Only」· 批 J）
        if (
            not seq_cfg.enable_information_only
            and version_purpose == revision_sequence.INFORMATION_ONLY_PURPOSE
        ):
            raise PcsError(
                code="VERSION_INFORMATION_ONLY_DISABLED",
                message=(
                    "该项目已配置不启用信息参考版（INFORMATION_ONLY）"
                    "⇒ 不能签发信息参考版本"
                ),
                status=409,
            )

        # ⚠️ **矩阵范围闸 + 签发矩阵解析**（TODO-291 #9 · 裁决 2026-12-14 §3 ·
        # 人裁 2026-12-18 §②④ · 批 2 Task 2b/3）——
        # ⚠️ **位置 = 契约**：在**幂等探针之后、状态闸之后、版本目的闸之后**
        # ⇒ ⇒ ⇒ 既有码（`DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE`
        # / `VERSION_*`）**永远先赢** ⇒ ⇒ ⇒ **既有前端分支零影响**。
        issue_matrix = await cls._resolve_issue_matrix(
            db, deliverable=deliverable, version_purpose=version_purpose
        )

        doc_no = await cls._allocate_doc_no(db, deliverable=deliverable)

        version = await cls.create_version_row(
            db,
            deliverable=deliverable,
            version_purpose=version_purpose,
            actor_user_id=actor_user_id,
            version_description=version_description,
            requested_rev=rev,
            matrix=issue_matrix,
            record_snapshot=record_snapshot,
        )
        deliverable.doc_no = doc_no

        await AuditService(db).write(
            action=AuditAction.DELIVERABLE_ISSUED,
            resource_type="deliverable",
            resource_id=deliverable_id,
            user_id=actor_user_id,
            detail={
                "rev": version.rev,
                "version_purpose": version_purpose,
                "doc_no": doc_no,
            },
        )

        await db.commit()
        await db.refresh(version)
        return version

    @classmethod
    async def create_version_row(
        cls,
        db: AsyncSession,
        *,
        deliverable: Deliverable,
        version_purpose: str,
        actor_user_id: uuid.UUID | None,
        version_description: str = "",
        requested_rev: str | None = None,
        matrix: SignatureMatrix | None = None,
        record_snapshot: dict | None = None,
    ) -> DeliverableVersion:
        """建版本行 + 把交付物推进到签署中（PENDING）。**不 commit。**

        ## 为什么单独拆出来

        `issue` 是「签发」这个**用户动作**：它自己审计、自己提交。
        而变更单建单需要「交付物 + 版本 + 记录绑定 + 观测」在**同一事务**里
        （ADR-0047 §②③：观测写失败 ⇒ 业务变更一起回滚）⇒ 不能调一个会
        自己 commit 的方法。

        ⇒ 事务边界归调用方：`issue` = 本方法 + 审计 + commit；
        `ChangeNoticeService.create_change_notice` = 本方法 + 绑定 + 观测 +
        审计 + **一次** commit。

        ⚠️ 调用方负责「矩阵已绑到本项目」的校验（`issue` 走 `_assert_matrix_bound`；
        变更单走 `ensure_change_notice_matrix`，绑定在同一事务里建出来）。

        ## ⚠️ 本方法写 `sign_status = PENDING` ⇒ ⇒ ⇒ 调用方**必须**满足其一

        ① **已持该交付物的 D 行锁** —— `issue` 走
        `build_deliverable_for_update_stmt`（TODO-249）⇒ ⇒ ⇒ 幂等探针 / rev /
        `sign_status` 三处在**同一个锁窗口**内；
        ② **该交付物是本事务新建的** —— `create_change_notice` 里交付物行
        **刚 INSERT + flush** ⇒ ⇒ ⇒ **未提交 ⇒ 别的会话看不见也改不了**
        ⇒ ⇒ ⇒ 天然无交错。

        ⇒ ⇒ ⇒ 这两条由**架构棘轮**钉住（`tests/architecture/
        test_deliverable_sign_status_writes.py`）：写 `sign_status` 的赋值点集合
        + 「持 D 锁的三个函数」+ 「`create_version_row` 的调用方只有两个」
        ⇒ ⇒ ⇒ 将来多一个写点 / 多一个调用方 ⇒ ⇒ ⇒ **测试红**。
        """
        # ⚠️ **矩阵来源**：签发链按 (交付物类型 × 目的) 解析出的那张
        #    （`issue` 传进来 ⇒ `_resolve_issue_matrix`）⇒ ⇒ ⇒ 快照冻结的是
        #    **这个阶段该用的**矩阵 ⇒ ⇒ ⇒ 同一交付物先 IFD 后 IFC ⇒ 两版的
        #    签署链**天然不同**（人裁 2026-12-18 §②）。
        #    缺省（变更单路径没传）⇒ 退回交付物自带矩阵（历史行为）。
        matrix = matrix or await db.get(SignatureMatrix, deliverable.matrix_id)
        # ⚠️ 快照里写**归一化后**的步骤（排序 / 过滤 / 缺省补齐），不是原始
        # `steps_json` —— 否则快照显示的顺序与实际签署顺序不一致（顺序乱的矩阵
        # ⇒ 快照 A/B/C、签署按 C/A/B 推进），而 `steps_json` 的原始值还对外可见
        # （`GET /deliverables/{id}/snapshot`）。
        steps = (
            [
                {
                    "step_order": s.step_order,
                    "sign_role": s.sign_role,
                    "required": s.required,
                    "can_self_check": s.can_self_check,
                    "can_skip": s.can_skip,
                }
                for s in SignatureMatrixService.parse_steps(matrix)
            ]
            if matrix is not None
            else []
        )
        rev = await cls._next_rev(
            db,
            deliverable_id=deliverable.deliverable_id,
            version_purpose=version_purpose,
            current_rev=deliverable.current_rev,
            special_suffixes=(
                await cls._project_sequence_config(
                    db, project_id=deliverable.project_id
                )
            ).special_suffixes,
            requested_rev=requested_rev,
        )

        version = DeliverableVersion(
            deliverable_id=deliverable.deliverable_id,
            rev=rev,
            version_purpose=version_purpose,
            version_description=(
                version_description or f"签发版本 rev={rev}（{version_purpose}）"
            ),
            # 记录绑定在 B4 的 submit-approval / 快照固化里补；签发时只有矩阵步骤。
            # ⚠️ 设备一览表发布把段 A 台账指纹带进来（TODO-335）；缺省保持旧形状。
            record_snapshot_json=(
                record_snapshot
                if record_snapshot is not None
                else {"record_count": 0}
            ),
            signature_summary_json={
                # ⚠️ **记的是「这次签发实际用的那张矩阵」**（签发链按
                #    (类型 × 目的) 解析出来的）⇒ ⇒ ⇒ 「哪一版谁签的」可追
                #    ⇒ ⇒ ⇒ 且与快照里的步骤**同源**（不会两处指不同的矩阵）。
                "matrix_id": str(matrix.matrix_id if matrix is not None else deliverable.matrix_id),
                "steps": steps,
            },
            created_by=actor_user_id,
        )
        db.add(version)

        deliverable.current_rev = rev
        deliverable.version_purpose = version_purpose
        # ⚠️ **版本说明的交付物侧副本**（SUP-004 §4.1：两张表都有
        # `version_description`）⇒ ⇒ ⇒ 本列存**当前版本**的说明。
        # ⚠️ **截断到 200**（列宽）—— 版本侧那列是 `Text`（可到 2000）⇒ ⇒ ⇒
        # 不截断会**超长报错**（PG: value too long ⇒ 500）⇒ ⇒ ⇒ 这里截断。
        deliverable.version_description = version.version_description[:200]
        deliverable.sign_status = DeliverableSignStatus.PENDING
        await db.flush()
        return version

    @classmethod
    async def _resolve_issue_matrix(
        cls, db: AsyncSession, *, deliverable: Deliverable, version_purpose: str
    ) -> SignatureMatrix:
        """解析「这次签发用哪张矩阵」⇒ 并做**两道比对闸**。

        ## 签发链的矩阵粒度 = **交付物类型 × 目的**（人裁 2026-12-18 §②）

        ⇒ ⇒ ⇒ 同一个计算书，**先发 IFD 用 IFD 的矩阵，再发 IFC 用 IFC 的矩阵**
        ⇒ ⇒ ⇒ 因为「交付物是同一个类型，但阶段不同、内容不同，用同一个矩阵不合适」。

        ## 解析顺序（三级 · 每一级都**唯一**）

        | 级 | 来源 | 为什么是这个顺序 |
        |---|---|---|
        | ① | 项目**签发绑定**（`project_issuance_matrix_bindings`）| 人工配置 ⇒ **优先**（决定权在人手里）|
        | ② | 交付物**自带矩阵**，且它的 `version_purpose` **恰好等于**本次目的 | 保住既有行为：矩阵本来就是给这个交付物挑的 ⇒ 步骤不变 |
        | ③ | **内置默认模板**（SPEC §2.4「版本目的 → 默认签署矩阵」）⇒ 惰性建 + 建项目绑定行 | 新项目 / 新阶段**开箱可用**（与 `ensure_change_notice_matrix` 同形）|

        ⚠️ **② 不是"放宽"**：② 的矩阵仍然要过 `doc_type` 闸（不匹配 ⇒
        409 `DELIVERABLE_MATRIX_TYPE_MISMATCH` ⇒ 既有契约不变）
        ⇒ ⇒ ⇒ ② 只是**不给"目的不同"的矩阵开口子**。

        ## 内部审查 2 值**不走这套解析**（人裁 2026-12-18 §③）

        `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` = 内部审查，**不属于签署**
        ⇒ ⇒ ⇒ 矩阵侧**不许**有这两个目的 ⇒ ⇒ ⇒ 这两种目的**沿用交付物默认矩阵**
        （历史行为，零变化）。

        ## 两道比对闸（都在**幂等探针 / 状态闸 / 版本目的闸之后**）

        | 比对 | 不匹配 ⇒ |
        |---|---|
        | `matrix.doc_type` vs `deliverable.deliverable_type` | 409 `DELIVERABLE_MATRIX_TYPE_MISMATCH` |
        | `matrix.version_purpose` vs 本次请求的目的 | 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH` |

        ⚠️ 第二道闸**真的会命中**：① 的绑定行指向的矩阵**事后被改过目的**
        （`update_matrix` 允许改 `version_purpose`）⇒ ⇒ ⇒ 绑定与矩阵不再一致
        ⇒ ⇒ ⇒ 签发时必须**响亮失败**（不能拿一张"目的不对"的矩阵去签）。

        Returns:
            这次签发要用的矩阵（**快照会冻住它的步骤**）。
        """
        if version_purpose in INTERNAL_REVIEW_VERSION_PURPOSES:
            # ⚠️ 内部审查类目 ⇒ 不参与签署 ⇒ **不做 (类型 × 目的) 匹配**
            #    ⇒ 沿用交付物自带矩阵（历史行为零变化）。
            return await cls._assert_matrix_scope(db, deliverable=deliverable)

        # ① 项目签发绑定（人工配置优先）
        matrix = await SignatureMatrixService.resolve_issuance_matrix(
            db,
            project_id=deliverable.project_id,
            doc_type=deliverable.deliverable_type,
            version_purpose=version_purpose,
        )
        if matrix is None:
            # ② 交付物自带矩阵 —— **仅当**它的目的**恰好等于**本次目的
            own = await db.get(SignatureMatrix, deliverable.matrix_id)
            if own is not None and own.version_purpose == version_purpose:
                cls._assert_matrix_doc_type(own, deliverable=deliverable)
                return own
        if matrix is None:
            # ③ 内置默认模板（SPEC §2.4）⇒ 惰性建 + 建项目绑定行
            matrix = await SignatureMatrixService.ensure_issuance_matrix(
                db,
                project_id=deliverable.project_id,
                doc_type=deliverable.deliverable_type,
                version_purpose=version_purpose,
            )
        cls._assert_matrix_doc_type(matrix, deliverable=deliverable)
        if matrix.version_purpose != version_purpose:
            raise PcsError(
                code="DELIVERABLE_MATRIX_PURPOSE_MISMATCH",
                message=(
                    f"签署矩阵 {matrix.matrix_name} 的版本目的是 "
                    f"{matrix.version_purpose}，与本次签发目的 "
                    f"{version_purpose} 不一致，不能签发"
                ),
                status=409,
            )
        return matrix

    @classmethod
    async def _assert_matrix_scope(
        cls, db: AsyncSession, *, deliverable: Deliverable
    ) -> SignatureMatrix:
        """交付物**自带矩阵**的 `doc_type` 必须**服务于这个交付物**（TODO-291 #9）。

        ## 为什么这道闸存在

        签署矩阵有两列：`doc_type`（这张矩阵签哪类文件）与 `version_purpose`
        （这张矩阵按哪个版本目的选步骤）。此前这两列**只被回显** ⇒ ⇒ ⇒
        「矩阵按版本目的选步骤」在实现里**是空的** ⇒ ⇒ ⇒ 降级成描述字段 = 骗人。

        ## 唯一一道比对

        | 比对 | 不匹配 ⇒ |
        |---|---|
        | `matrix.doc_type` vs `deliverable.deliverable_type` | 409 `DELIVERABLE_MATRIX_TYPE_MISMATCH` |

        ⚠️ **位置 = 契约**（`docs/solutions/workflow-patterns/
           new-guard-must-not-steal-existing-error-code.md`）⇒ ⇒ ⇒ 本闸在
        **幂等探针之后、状态闸之后、版本目的闸之后** ⇒ ⇒ ⇒ 既有码永远先赢。

        Returns:
            交付物自带的那张矩阵（**已过 `doc_type` 闸**）。

        ⚠️ **2026-12-18 人裁之后**：`version_purpose` 那一列**恢复判定**
        （逐值相等 ⇒ 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`）⇒ ⇒ ⇒
        但那道闸比的是**解析出的矩阵**（`_resolve_issue_matrix`）⇒ ⇒ ⇒
        **本方法只管自带矩阵的 `doc_type`**（历史行为，逐字不变）。
        """
        matrix = await db.get(SignatureMatrix, deliverable.matrix_id)
        if matrix is None:
            # ⚠️ **防御性分支**（TODO-300 #6）—— `deliverables.matrix_id` 是
            #    **NOT NULL + FK** ⇒ ⇒ ⇒ 矩阵行**不可能**缺失 ⇒ ⇒ ⇒ 实际不可达。
            #    ⇒ ⇒ ⇒ **保留**（数据被外部改坏时要有话说，而不是 AttributeError）
            #    ⇒ ⇒ ⇒ 但**必须有测试钉住它的错误码** ⇒ ⇒ ⇒ 否则它就是
            #    「没人验证过的分支」⇒ ⇒ ⇒ 改错了也没人知道。
            #    ⇒ ⇒ ⇒ 用例见 `tests/services/test_deliverable_matrix_guard.py`。
            raise PcsError(
                code="DELIVERABLE_MATRIX_NOT_FOUND",
                message=f"签署矩阵 {deliverable.matrix_id} 不存在",
                status=409,
            )
        cls._assert_matrix_doc_type(matrix, deliverable=deliverable)
        return matrix

    @classmethod
    def _assert_matrix_doc_type(
        cls, matrix: SignatureMatrix, *, deliverable: Deliverable
    ) -> None:
        """矩阵的 `doc_type` 必须 == 交付物类型（否则 409）。

        ⚠️ **逐字等于**（不认 `*` 通配）⇒ ⇒ ⇒ 与既有契约一致
        （`DELIVERABLE_MATRIX_TYPE_MISMATCH` 的判定口径一个字都没变）。
        """
        if matrix.doc_type != deliverable.deliverable_type:
            raise PcsError(
                code="DELIVERABLE_MATRIX_TYPE_MISMATCH",
                message=(
                    f"签署矩阵 {matrix.matrix_name} 的文件类型是 "
                    f"{matrix.doc_type}，与交付物类型 "
                    f"{deliverable.deliverable_type} 不一致，不能签发"
                ),
                status=409,
            )

    @classmethod
    async def _assert_matrix_bound(
        cls, db: AsyncSession, *, deliverable: Deliverable
    ) -> None:
        """矩阵未绑到本项目 ⇒ 409。

        NOT NULL 的 `matrix_id` 只保证「有矩阵」，不保证「是这个项目选的矩阵」。
        缺这一步，一个手工塞进 matrix_id 的行就能按别的项目的签署矩阵走流程。

        ## ⚠️ 两张绑定表**任一**命中即算「已绑」（人裁 2026-12-18 §②）

        | 表 | 链 | 粒度 |
        |---|---|---|
        | `project_signature_matrix_bindings` | 批准链（记录送审）| 项目 × 模块 |
        | `project_issuance_matrix_bindings` | **签发链**（交付物签发）| 项目 × (类型 × 目的) |

        ⇒ ⇒ ⇒ 签发链的绑定**只认本项目的矩阵** ⇒ ⇒ ⇒ 跨项目签署仍被守住
        ⇒ ⇒ ⇒ 而**既有**契约（`DELIVERABLE_MATRIX_UNBOUND`）**逐字不变**
        （两张表都**没有**这一行才 409）。
        """
        approval_binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding.binding_id).where(
                    ProjectSignatureMatrixBinding.project_id
                    == deliverable.project_id,
                    ProjectSignatureMatrixBinding.matrix_id == deliverable.matrix_id,
                )
            )
        ).scalar_one_or_none()
        if approval_binding is not None:
            return
        issuance_binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding.binding_id).where(
                    ProjectIssuanceMatrixBinding.project_id
                    == deliverable.project_id,
                    ProjectIssuanceMatrixBinding.matrix_id == deliverable.matrix_id,
                )
            )
        ).scalar_one_or_none()
        if issuance_binding is None:
            raise PcsError(
                code="DELIVERABLE_MATRIX_UNBOUND",
                message=(
                    f"项目 {deliverable.project_id} 未绑定签署矩阵 "
                    f"{deliverable.matrix_id}，不能签发"
                ),
                status=409,
            )

    @classmethod
    async def is_record_effectively_published(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
    ) -> bool:
        """记录是否被一张 **APPROVED** 的交付物绑定（= 已对外生效）。

        ## 为什么是这个口径（TODO-082）

        此前两个服务拿 `record.locked_by_deliverable` 当门禁用
        （`record_cancellation_service` 的「已绑定记录必须先建
        RECORD_CANCELLATION 变更单」、`reversal_approval_service` 的「已对外
        生效只能走 CHANGE_REVERSAL」）⇒ 而该列**全仓只被读、从不被写 True**
        ⇒ 两道门**永远不触发** ⇒ 那两条业务约束**事实上不存在**。

        ⇒ 改查**真实可判定**的条件：记录有没有被一张 **APPROVED** 的交付物
        绑定（`deliverable_record_bindings` ⋈ `deliverable_versions` ⋈
        `deliverables`）。

        ## 为什么判「APPROVED」而不是「有绑定」

        一张**还没签完**的变更单也绑了记录（`create_change_notice` 建 binding）
        ⇒ 「有绑定」不等于「已生效」⇒ 用它当门禁 ⇒ 用户在变更单还没批准时就
        被挡住 ⇒ 流程走不动。
        """
        found = (
            await db.execute(
                select(DeliverableRecordBinding.deliverable_version_id)
                .join(
                    DeliverableVersion,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .join(
                    Deliverable,
                    DeliverableVersion.deliverable_id == Deliverable.deliverable_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    Deliverable.sign_status == DeliverableSignStatus.APPROVED,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        return found is not None

    @classmethod
    async def is_record_bound_to_deliverable(
        cls,
        db: AsyncSession,
        *,
        record_type: str,
        record_id: uuid.UUID,
        deliverable_id: uuid.UUID,
    ) -> bool:
        """记录是否被**指定的**那张交付物绑定（不论它批没批）。"""
        found = (
            await db.execute(
                select(DeliverableRecordBinding.deliverable_version_id)
                .join(
                    DeliverableVersion,
                    DeliverableRecordBinding.deliverable_version_id
                    == DeliverableVersion.version_id,
                )
                .where(
                    DeliverableRecordBinding.record_type == record_type,
                    DeliverableRecordBinding.record_id == record_id,
                    DeliverableVersion.deliverable_id == deliverable_id,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        return found is not None
