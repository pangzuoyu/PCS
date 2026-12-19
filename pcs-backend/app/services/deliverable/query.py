"""交付物**读面**（查询簇 · TODO-098 拆分）。

从 `app/services/deliverable_service.py` **逐字搬运** ⇒ ⇒ ⇒ **行为零变化**
（无分支 / 错误码 / SQL 语义改动）。

⚠️ 类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮
（`tests/architecture/test_deliverable_sign_status_writes.py`）的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DeliverableSignStatus, WorkflowProgressState, WorkflowType
from app.core.errors import PcsError
from app.models.deliverable import (
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
)
from app.models.workflow_progress import WorkflowProgress
from app.schemas.deliverable_progress import WorkflowProgressSection
from app.schemas.workflow_progress import WorkflowProgressItemResponse


class DeliverableService:
    """交付物读面（mixin）。**逐字搬运自 `deliverable_service.py`。**"""

    @classmethod
    async def list_by_project(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        deliverable_type: str | None = None,
        sign_status: DeliverableSignStatus | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Deliverable], int]:
        """列项目下交付物 + 总数。

        Args:
            deliverable_type: 过滤。不传则含变更单（deliverable_type=CHANGE_NOTICE）。
            sign_status: 过滤签署状态。

        Returns:
            (交付物列表, 总数)。总数单独查而不复用 len(items) —— 列表有 limit。
        """
        conditions = [Deliverable.project_id == project_id]
        if deliverable_type:
            conditions.append(Deliverable.deliverable_type == deliverable_type)
        if sign_status:
            conditions.append(Deliverable.sign_status == sign_status)

        total = await db.scalar(
            select(func.count()).select_from(Deliverable).where(*conditions)
        )
        rows = (
            await db.execute(
                select(Deliverable)
                .where(*conditions)
                # ⚠️ 必须带 tiebreaker: created_at 是 server_default=func.now(),
                # SQLite 下 CURRENT_TIMESTAMP 只有**秒级**粒度 —— 同一批写入的行
                # 时间戳必然相同，只按 created_at 排序时并列行的返回顺序不确定。
                .order_by(
                    Deliverable.created_at.desc(),
                    Deliverable.doc_no,
                    Deliverable.deliverable_id,
                )
                .limit(limit)
                .offset(offset)
            )
        ).scalars().all()
        return list(rows), int(total or 0)

    @classmethod
    async def current_version_ids(
        cls,
        db: AsyncSession,
        *,
        deliverables: Sequence[Deliverable],
    ) -> dict[uuid.UUID, uuid.UUID]:
        """一批交付物的「当前版本 id」= **`rev == current_rev`** 的那条版本行。

        ⚠️ **一次查询**（`deliverable_id IN (...)`）—— 序列化时逐行查版本就是
        N+1（行数一多，查询数跟着线性涨）。
        ⚠️ 传**行**而不是 id：判据需要 `current_rev`，而它住在交付物行上
        ⇒ 传行就**不用**再查一次交付物表（查询数仍是 3：计数 + 交付物 + 版本）。
        ⚠️ 匹配不到（没有版本行 / 没有同 Rev 的版本）⇒ **不进 dict**
        ⇒ 调用方 `.get()` 得 None（**不猜**「最近的那个」）。

        Args:
            deliverables: 已查出的交付物行（**不要**在这里再查一遍）。

        Returns:
            `{deliverable_id: version_id}` —— 只含**匹配上**的。
        """
        if not deliverables:
            return {}
        revs = {d.deliverable_id: d.current_rev for d in deliverables}
        rows = (
            await db.execute(
                select(
                    DeliverableVersion.deliverable_id,
                    DeliverableVersion.version_id,
                    DeliverableVersion.rev,
                )
                .where(
                    DeliverableVersion.deliverable_id.in_(
                        list(revs.keys())
                    )
                )
                # ⚠️ 必须带 tiebreaker：deliverable_versions 上**没有**
                # (deliverable_id, rev) 唯一约束 ⇒ 同一 Rev 可能有多行版本
                # ⇒ 不排序时「取哪一行」不确定，列表每次返回的 version_id 可能不同。
                .order_by(
                    DeliverableVersion.created_at,
                    DeliverableVersion.version_id,
                )
            )
        ).all()
        out: dict[uuid.UUID, uuid.UUID] = {}
        for deliverable_id, version_id, rev in rows:
            if rev == revs.get(deliverable_id) and deliverable_id not in out:
                out[deliverable_id] = version_id
        return out

    #: 发布即新建交付物的类型（TODO-334：重发不覆盖旧单，靠列表标注取代关系）
    SUPERSEDED_TRACKED_TYPES: tuple[str, ...] = ("EQUIP_LIST",)

    @classmethod
    async def superseded_by_map(
        cls,
        db: AsyncSession,
        *,
        project_ids: Sequence[uuid.UUID],
    ) -> dict[uuid.UUID, uuid.UUID]:
        """返回 `{被取代的 deliverable_id: 现行版 deliverable_id}`。

        人裁 2026-12-19 · TODO-334：发布仍建新交付物 ⇒ 列表/详情需要能分辨
        「已被取代 / 现行版」。对每个项目、每个受管类型，按
        `(created_at desc, doc_no desc, deliverable_id desc)` 取最新一张为现行版，
        其余都指向它。非受管类型不在返回字典里（`superseded=False`）。
        """
        pids = list(dict.fromkeys(project_ids))
        if not pids:
            return {}
        rows = (
            await db.execute(
                select(
                    Deliverable.deliverable_id,
                    Deliverable.project_id,
                    Deliverable.deliverable_type,
                )
                .where(
                    Deliverable.project_id.in_(pids),
                    Deliverable.deliverable_type.in_(cls.SUPERSEDED_TRACKED_TYPES),
                )
                .order_by(
                    Deliverable.project_id,
                    Deliverable.deliverable_type,
                    Deliverable.created_at.desc(),
                    Deliverable.doc_no.desc(),
                    Deliverable.deliverable_id.desc(),
                )
            )
        ).all()
        latest: dict[tuple[uuid.UUID, str], uuid.UUID] = {}
        ordered: list[tuple[uuid.UUID, uuid.UUID, str]] = []
        for deliverable_id, project_id, doc_type in rows:
            key = (project_id, doc_type)
            ordered.append((deliverable_id, project_id, doc_type))
            latest.setdefault(key, deliverable_id)
        out: dict[uuid.UUID, uuid.UUID] = {}
        for deliverable_id, project_id, doc_type in ordered:
            current = latest[(project_id, doc_type)]
            if deliverable_id != current:
                out[deliverable_id] = current
        return out

    @classmethod
    async def get_or_404(
        cls, db: AsyncSession, *, deliverable_id: uuid.UUID
    ) -> Deliverable:
        """取交付物，不存在抛 404。

        注意：**不校验 project_id**。项目级访问权由 API 层
        `check_project_access_or_404` 先做（它用 404 而非 403 是为了不泄漏
        项目存在性），此处再抛一次 404 不会额外泄漏信息。
        """
        row = await db.get(Deliverable, deliverable_id)
        if row is None:
            raise PcsError(
                code="DELIVERABLE_NOT_FOUND",
                message=f"交付物 {deliverable_id} 不存在",
                status=404,
            )
        return row

    @classmethod
    async def progress_sections(
        cls, db: AsyncSession, *, deliverable: Deliverable
    ) -> list[WorkflowProgressSection]:
        """两类工作流各自的进度段（TODO-065 · R-13 删掉了 CHANGE_NOTICE 段）。

        ## 关联规则**留在后端**

        两类工作流的 `workflow_id` 语义**各不相同**（SIGN = 版本 id、
        CUSTOMER_APPROVAL_PROXY = **交付物 id**）⇒ 「哪个 id 配哪类工作流」
        是**后端的业务规则**，不是前端的拼装活 ⇒ 前端拿到的永远是一份
        「这段对应哪个工作流」的答案。

        ## ⚠️ **只有两类工作流**（R-13）

        `CHANGE_NOTICE` 段**删掉** ——
        ①变更单**本身就是交付物**（`deliverable_type=CHANGE_NOTICE`）⇒ 它在
        进度页上**自己一行**、自己有 SIGN 进度；
        ②唯一能把它挂到父交付物上的列 `Deliverable.parent_deliverable_id`
        **全仓从未被写** ⇒ 靠它反查**永远查不到** ⇒ 留着一个**永远为假**的段，
        比没有更坏（用户会以为是数据问题）。

        ## ⚠️ **一条批量查询**（R-16）

        两段的观测行**一次取回** ⇒ Python 侧按 `(workflow_type, workflow_id)`
        分组 ⇒ 不 N+1 ⇒ 整次请求的 SELECT 数 ≤ 5 成立。

        ⇒ **不复用** `WorkflowProgressService.get`：它每次都 `_resolve` 反查
        项目（`db.get(DeliverableVersion)` + `db.get(Deliverable)`）⇒ 两段就是
        4~6 条 ⇒ 与守卫自相矛盾。**调用方已鉴权**（端点里 `_authorize` 过）
        ⇒ 两个 `workflow_id` 都属于已授权交付物 ⇒ 该反查冗余。
        """
        # ⚠️ 「当前版本 id」是**派生**的（`rev == current_rev` 的那条版本行）——
        #    `deliverables` 表**没有** `current_version_id` 列 ⇒ 与
        #    `GET /deliverables` 的 `current_version_id` 同一口径。
        current_version_id = (
            await cls.current_version_ids(db, deliverables=[deliverable])
        ).get(deliverable.deliverable_id)

        # ① SIGN —— workflow_id = **版本 id**；无版本 ⇒ 这一段「不可用」
        sign_target: tuple[WorkflowType, uuid.UUID] | None = (
            (WorkflowType.SIGN, current_version_id)
            if current_version_id is not None
            else None
        )
        # ② CUSTOMER_APPROVAL_PROXY —— workflow_id = **交付物 id**（实测 R-2）
        proxy_target = (WorkflowType.CUSTOMER_APPROVAL_PROXY, deliverable.deliverable_id)

        targets = [sign_target, proxy_target]
        # ⚠️ 先过滤掉 `None`（SIGN 无版本时）—— 推导式里 `for` 子句的解包
        #    发生在 `if` **之前** ⇒ 直接解包 `None` 会 TypeError。
        valid_targets = [t for t in targets if t is not None]
        conditions = [
            and_(
                WorkflowProgress.workflow_type == wf_type,
                WorkflowProgress.workflow_id == wf_id,
            )
            for wf_type, wf_id in valid_targets
        ]
        rows = (
            await db.execute(
                select(WorkflowProgress)
                .where(
                    or_(*conditions),
                    # ⚠️ **行级 project_id 一致性校验**（与单条端点同口径）——
                    #    单条端点 `workflow_progress_service.get` 比对「宿主行的
                    #    project」与调用方授权的 project ⇒ 不一致 ⇒ 404 ⇒ 脏数据
                    #    **不会**出现在结果里；批量端点曾经漏了这一步 ⇒ 两个端点
                    #    对同一份脏数据给**不同答案** ⇒ 别的项目的观测行被画进
                    #    这个交付物的甘特图。
                    WorkflowProgress.project_id == deliverable.project_id,
                )
                .order_by(WorkflowProgress.step_order, WorkflowProgress.progress_id)
            )
        ).scalars().all()
        grouped: dict[tuple[WorkflowType, uuid.UUID], list[WorkflowProgress]] = {}
        for row in rows:
            grouped.setdefault((row.workflow_type, row.workflow_id), []).append(row)

        sections: list[WorkflowProgressSection] = []
        for target in targets:
            if target is None:
                # ⚠️ **不可用**（不是空数组）—— 空数组会被读成「一个节点都没有」
                sections.append(
                    WorkflowProgressSection(
                        workflow_type=WorkflowType.SIGN.value,
                        workflow_id=None,
                        available=False,
                        reason="尚未签发版本，无签署流程",
                    )
                )
                continue
            wf_type, wf_id = target
            items = grouped.get(target, [])
            counts = {state: 0 for state in WorkflowProgressState}
            for row in items:
                counts[row.step_status] = counts.get(row.step_status, 0) + 1
            sections.append(
                WorkflowProgressSection(
                    workflow_type=wf_type.value,
                    workflow_id=wf_id,
                    available=True,
                    reason=None,
                    total=len(items),
                    pending=counts.get(WorkflowProgressState.PENDING, 0),
                    in_progress=counts.get(WorkflowProgressState.IN_PROGRESS, 0),
                    completed=counts.get(WorkflowProgressState.COMPLETED, 0),
                    skipped=counts.get(WorkflowProgressState.SKIPPED, 0),
                    failed=counts.get(WorkflowProgressState.FAILED, 0),
                    items=[WorkflowProgressItemResponse.model_validate(r) for r in items],
                )
            )
        return sections

    @classmethod
    async def list_versions(
        cls, db: AsyncSession, *, deliverable_id: uuid.UUID
    ) -> list[DeliverableVersion]:
        """Rev 历史，按 Rev 倒序（当前 Rev 在最前）。

        先确认交付物存在 —— 否则一个不存在的 deliverable_id 会返回空列表，
        与「存在但还没有版本」无法区分。
        """
        await cls.get_or_404(db, deliverable_id=deliverable_id)
        rows = (
            await db.execute(
                select(DeliverableVersion)
                .where(DeliverableVersion.deliverable_id == deliverable_id)
                # 同 list_by_project: created_at 秒级粒度，并列时必须靠
                # version_id 兜底，否则同一份数据多次调用返回顺序不同。
                .order_by(
                    DeliverableVersion.created_at.desc(),
                    DeliverableVersion.version_id,
                )
            )
        ).scalars().all()
        return list(rows)

    @classmethod
    async def get_snapshot(
        cls, db: AsyncSession, *, deliverable_id: uuid.UUID, rev: str
    ) -> dict[str, Any]:
        """取某 Rev 的快照 + 记录绑定明细（spec §3.2 的 snapshot 端点）。

        绑定明细走 `deliverable_record_bindings`，按 `record_type` + `record_id`
        排序以保证多次调用顺序稳定 —— 报表要按顺序渲染，不能靠 DB 返回顺序。
        """
        await cls.get_or_404(db, deliverable_id=deliverable_id)

        version = (
            await db.execute(
                select(DeliverableVersion).where(
                    DeliverableVersion.deliverable_id == deliverable_id,
                    DeliverableVersion.rev == rev,
                )
            )
        ).scalar_one_or_none()
        if version is None:
            raise PcsError(
                code="DELIVERABLE_REV_NOT_FOUND",
                message=f"交付物 {deliverable_id} 没有 Rev {rev}",
                status=404,
            )

        bindings = (
            await db.execute(
                select(DeliverableRecordBinding)
                .where(
                    DeliverableRecordBinding.deliverable_version_id == version.version_id
                )
                .order_by(
                    DeliverableRecordBinding.record_type,
                    DeliverableRecordBinding.record_id,
                )
            )
        ).scalars().all()

        deliverable = await cls.get_or_404(db, deliverable_id=deliverable_id)
        return {
            "deliverable": deliverable,
            "version": version,
            "bindings": list(bindings),
        }
