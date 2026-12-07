"""交付物读服务（P1-7+ D 模块 / P8 前置）。

P8 REPORT 的实际依赖是「从 `deliverables` / `deliverable_versions` 读数据」——
`docs/PCS-NOTE-P8前置清单与3项修订-2026-10-07.md` ② 列出该缺口时，确认现状是
**有 9 个模型、有 ChangeNoticeService，但无 service / schema / API**。

P9A B lane 起本服务**同时承载写面**：`issue`（本轮）→ `sign_step`（B2）→
代录（B3）。写面放在这里而不是新建 service，是因为签署流程的所有读写都围着
`deliverables` / `deliverable_versions` 两张表转，拆开只会让同一个事务跨两个 service。

## 仍不在本轮实现的写端点

`POST /deliverables`（创建）与 `POST /deliverables/{id}/customer-approval/proxy`
（B3）。前者 P9A 范围外（现有 doc_no 由既有流程给定），后者待 B3。

## 事务写法

跟随同族的 `change_notice_service`（同为交付物表族的写 service）：显式
`await db.commit()`，不用 `commit_or_rollback`。ADR-0047 §尚未解决 的
「以该写入点所在 service 内的邻近代码为准」规则在这里的裁决依据即此。
"""
from __future__ import annotations

import hashlib
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.db.locking import apply_row_lock
from app.models.config_domain import NumberingTemplate
from app.models.deliverable import (
    CustomerApprovalAttachment,
    Deliverable,
    DeliverableRecordBinding,
    DeliverableVersion,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.enums import (
    AuditAction,
    DeliverableSignStatus,
    WorkflowProgressState,
    WorkflowType,
)
from app.models.project import Project
from app.models.system import AuditLog
from app.models.workflow_progress import WorkflowProgress
from app.schemas.deliverable_progress import WorkflowProgressSection
from app.schemas.workflow_progress import WorkflowProgressItemResponse
from app.services import revision_sequence
from app.services.audit_service import AuditService
from app.services.notifications.notify import publish
from app.services.notifications.payload import NotificationPayload
from app.services.numbering_service import NumberingService
from app.services.secondary_auth import verify_secondary_auth
from app.services.signature_matrix_service import SignatureMatrixService
from app.services.workflow_progress_writer import record_step

#: `segments_json` 里已登记的占位符（P2 计划设计 §3.5 的示例段名）。
#: 匹配「标识符形状」（小写 + 下划线）的段一律按占位符解析，
#: 解析不到 ⇒ 报错；其余（`-` / `/` 等）按字面量原样拼接。
_TOKEN_SHAPE = re.compile(r"^[a-z][a-z0-9_]*$")


def _utcnow() -> datetime:
    return datetime.now(UTC)


#: 凭证附件大小上限 20 MB（SPEC P9A-DLV-008 / ADR-0007）。
#: 在**读进内存之前**判大小：先读后判的话，一个超大文件会先把进程打死。
_MAX_CREDENTIAL_BYTES = 20 * 1024 * 1024


def _read_credential(file_path: str) -> tuple[bytes, str]:
    """读凭证文件并算 SHA-256。路径逃逸由 `resolve_path` 拦（400）。

    Returns:
        `(内容, sha256 十六进制)`。
    """
    from app.services.report import paths as report_paths

    target = report_paths.resolve_path(file_path)  # 逃逸 ⇒ PcsError 400
    if not target.is_file():
        raise PcsError(
            code="PROXY_ATTACHMENT_MISSING",
            message=f"凭证文件不存在：{file_path}",
            status=400,
        )
    size = target.stat().st_size
    if size > _MAX_CREDENTIAL_BYTES:
        raise PcsError(
            code="PROXY_ATTACHMENT_TOO_LARGE",
            message=f"凭证文件 {size} 字节，超过 {_MAX_CREDENTIAL_BYTES} 上限",
            status=400,
        )
    payload = target.read_bytes()
    return payload, hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class SignStepOutcome:
    """`sign_step` 的返回值 —— API 层据此组装响应。

    刻意不返回 ORM 对象给 API 直接序列化：响应模型显式声明（P9A-DLV-010），
    ORM 上多一列就会自动多一字段，那是零裸字段约束要防的事。
    """

    deliverable: Deliverable
    version: DeliverableVersion
    step_index: int
    step_role: str
    decision: str
    state: WorkflowProgressState
    signed_at: datetime


@dataclass(frozen=True)
class CustomerApprovalProxyOutcome:
    """`record_customer_approval_proxy` 的返回值。"""

    deliverable: Deliverable
    version: DeliverableVersion
    attachment: CustomerApprovalAttachment
    signed_at: datetime


@dataclass(frozen=True)
class ProjectSequenceConfig:
    """项目级版本序列配置（SUP-004 §3.5 · 批 I 起**有消费者**了）。

    ⚠️ **这三个字段之前是「写而不读」的死配置**（`project_template_service`
    会写，**没有任何读者**）⇒ ⇒ ⇒ 批 I 把它们接上：

    - `allowed_purposes`：本项目允许的版本目的（**空 = 不限制**）
      ⇒ ⚠️ 历史模板里存的是**旧词表**（DRAFT/PUBLISHED/CHANGE_NOTICE）
      ⇒ **迁移已把旧值置 NULL** ⇒ ⇒ ⇒ 否则「开始消费」会把所有签发全拒；
    - `skip_alpha_versions`：跳过开发段（A/B/C）⇒ 只走正式版；
    - `special_suffixes`：特殊后缀（如 `["R"]` = Demolition P&ID）。

    ⚠️ **批 J 又接上三项**（SUP-004 §3.5 的剩余可做项）：

    - `enable_as_built`：是否启用竣工版（默认 **True** = 现状）；
    - `enable_information_only`：是否启用信息参考版（默认 **True** = 现状）；
    - `sequence_name`：序列名称（默认 `"STANDARD"` · SUP-004 §3.5 的默认值）
      ⇒ ⚠️ **纯标识**（不参与 rev 算法）⇒ ⇒ ⇒ 它的消费者是**回显**
      （项目配置读取端点）⇒ ⇒ ⇒ 不落任何「算法」责任。
    """

    allowed_purposes: tuple[str, ...]
    skip_alpha_versions: bool
    special_suffixes: tuple[str, ...]
    enable_as_built: bool
    enable_information_only: bool
    sequence_name: str

    @classmethod
    def from_project(cls, project: Project | None) -> ProjectSequenceConfig:
        raw = (project.version_sequence_allowed_purposes if project else None) or []
        purposes = tuple(p for p in raw if isinstance(p, str))
        suffixes = tuple(
            s
            for s in ((project.version_sequence_special_suffixes if project else None) or [])
            if isinstance(s, str) and s
        )
        # ⚠️ **三态 → 二态**：DB 列可空 ⇒ `None` 一律当**默认值**
        # ⇒ ⇒ ⇒ 存量行（迁移后为 NULL）行为**与迁移前完全一致**
        # ⇒ ⇒ ⇒ （迁移只加列 ⇒ 没有「默认 false」的存量数据）
        enable_as_built = (
            project.version_sequence_enable_as_built
            if project and project.version_sequence_enable_as_built is not None
            else True
        )
        enable_info = (
            project.version_sequence_enable_information_only
            if project and project.version_sequence_enable_information_only is not None
            else True
        )
        sequence_name = (
            (project.version_sequence_name if project else None) or "STANDARD"
        )
        return cls(
            allowed_purposes=purposes,
            skip_alpha_versions=bool(
                project.version_sequence_skip_alpha_versions if project else False
            ),
            special_suffixes=suffixes,
            enable_as_built=bool(enable_as_built),
            enable_information_only=bool(enable_info),
            sequence_name=sequence_name,
        )


def build_version_for_update_stmt(version_id: uuid.UUID, deliverable_id: uuid.UUID):
    """构造「加锁读一个交付物版本」的 SELECT（**只构造，不执行**）。

    ## 为什么单独抽一个「只构造」的函数（TODO-119）

    两条断言都要钉**生产路径实际用的那条语句**：
    - **方言级**：`with_for_update()` 在 SQLite 上被**方言省略**（单测里等于
      压根没有锁）⇒ 只能靠「用 PG 方言编译这条语句、断言 SQL 里含
      `FOR UPDATE`」来钉住机制；
    - **`populate_existing`**：它是 **C-1 的修复点** ⇒ 删掉它测试仍然绿
      ⇒ 必须单独断言。

    ⚠️ 若把 select 写在执行函数里，测试只能**照抄**一遍 ⇒ 照抄的那份与生产
    代码可以各改各的 ⇒ 删掉锁 / 删掉 populate_existing，测试照样绿。

    ⚠️ **加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    ⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是 `app/db/locking.py`
    ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。

    ⚠️ **归属校验并进这条语句**（TODO-233）—— WHERE **同时**含 `deliverable_id`：
    - 归属校验因此**结构上不可能**落在锁窗口**之后**（不再是「先锁后查归属」
      ⇒ 不再是 `stream_batch_service.py:258` 那种**锁序侧信道** · bug-2148）；
    - 不属主的版本行**根本不会被锁**（PG 只锁通过 WHERE 的行）⇒ ⇒ ⇒
      未授权者无法靠「拿别人的 version_id」把别人的行锁住。

    ⚠️ **锁序**：本仓加锁点共 4 处，本处是 **Deliverable → DeliverableVersion → 记录行**
    ⇒ ⇒ ⇒ 新增加锁点必须遵守这个顺序（否则成环）。
    """
    return apply_row_lock(
        select(DeliverableVersion).where(
            DeliverableVersion.version_id == version_id,
            DeliverableVersion.deliverable_id == deliverable_id,
        )
    )


def build_deliverable_for_update_stmt(deliverable_id: uuid.UUID):
    """构造「加锁读一个交付物」的 SELECT（**只构造，不执行**）。

    ## 为什么需要它（TODO-230）

    `sign_step` 的闸 `deliverable.sign_status != PENDING` 之前读的是
    `get_or_404`（`db.get`）放进 identity map 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
    ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁** ⇒ ⇒ ⇒
    **这条闸与它守护的写（APPROVED / DRAFT）之间没有原子性**：
    并发下另一个事务把单推成 APPROVED / 退回成 DRAFT，本请求仍按旧的 PENDING 放行
    ⇒ ⇒ ⇒ **在已被退回（或已批准）的交付物上继续签署**。

    ⚠️ **只重读不锁是不够的**：`cancel_change_notice` 写 `sign_status=OBSOLETE`
    **不取任何锁** ⇒ ⇒ ⇒ 「重读」与「写」之间仍有窗口 ⇒ ⇒ ⇒ 必须**持锁读**
    ⇒ ⇒ ⇒ 别的写者要改这一行**必须等** ⇒ ⇒ ⇒ 闸与写**原子**。

    ⚠️ 同上：**加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    ⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是 `app/db/locking.py`
    ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。
    """
    return apply_row_lock(
        select(Deliverable).where(Deliverable.deliverable_id == deliverable_id)
    )


class DeliverableService:
    """交付物读写面。全部 classmethod，与 ChangeNoticeService 同风格。"""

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
        # ⚠️ **锁 `deliverables` 行**（TODO-249）—— 错误码与文案与 `get_or_404`
        # ⚠️ **逐字相同** ⇒ ⇒ ⇒ 契约零变化。
        deliverable = (
            await db.execute(build_deliverable_for_update_stmt(deliverable_id))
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

        doc_no = await cls._allocate_doc_no(db, deliverable=deliverable)

        version = await cls.create_version_row(
            db,
            deliverable=deliverable,
            version_purpose=version_purpose,
            actor_user_id=actor_user_id,
            version_description=version_description,
            requested_rev=rev,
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
        matrix = await db.get(SignatureMatrix, deliverable.matrix_id)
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
            record_snapshot_json={"record_count": 0},
            signature_summary_json={
                "matrix_id": str(deliverable.matrix_id),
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
    async def _assert_matrix_bound(
        cls, db: AsyncSession, *, deliverable: Deliverable
    ) -> None:
        """矩阵未绑到本项目 ⇒ 409。

        NOT NULL 的 `matrix_id` 只保证「有矩阵」，不保证「是这个项目选的矩阵」。
        缺这一步，一个手工塞进 matrix_id 的行就能按别的项目的签署矩阵走流程。
        """
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding.binding_id).where(
                    ProjectSignatureMatrixBinding.project_id
                    == deliverable.project_id,
                    ProjectSignatureMatrixBinding.matrix_id == deliverable.matrix_id,
                )
            )
        ).scalar_one_or_none()
        if binding is None:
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

    @classmethod
    async def _allocate_doc_no(
        cls, db: AsyncSession, *, deliverable: Deliverable
    ) -> str:
        """按编号模板分配 doc_no；未绑模板 ⇒ 原样返回既有 doc_no（P9A-DLV-003）。

        序号取自 `NumberingService.next_value`（`SELECT ... FOR UPDATE` 行锁，
        PG 串行化同 scope 并发取号）—— **不得**改成 `max(doc_no)+1`，
        后者在并发下必然撞号，而撞号意味着两份交付物对外同号。
        """
        if deliverable.numbering_template_id is None:
            return deliverable.doc_no

        return await cls.render_doc_no(
            db,
            project_id=deliverable.project_id,
            template_id=deliverable.numbering_template_id,
            doc_type=deliverable.deliverable_type,
        )

    @classmethod
    async def render_doc_no(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        template_id: uuid.UUID,
        doc_type: str,
    ) -> str:
        """按模板**渲染**一个编号（取号 + 拼段）。

        ## 为什么独立于 `_allocate_doc_no`

        变更单（TODO-073）要在**建行之前**就拿到编号 —— 因为
        `uq_deliverables_doc_no` 是**全局唯一** ⇒ 「先建行、编号后补」会让同一
        事务里的第二张变更单撞唯一约束（两行的编号都是空串）⇒ 500。
        ⇒ 渲染必须**不依赖已存在的交付物行**。
        """
        template = await db.get(NumberingTemplate, template_id)
        if template is None:
            raise PcsError(
                code="NUMBERING_TEMPLATE_NOT_FOUND",
                message=f"编号模板 {template_id} 不存在",
                status=409,
            )

        # scope 取 deliverable_type：同项目同类型共享一条序列，
        # 不同类型的号段互不干扰（否则 CALCULATION_BOOK 会吃掉 PUMP_DATASHEET 的号）。
        seq = await NumberingService(db).next_value(project_id, template.template_id, doc_type)

        project = await db.get(Project, project_id)
        tokens = {
            "project_no": project.project_no if project is not None else "",
            "doc_type": doc_type,
            "seq": str(seq),
        }
        # `segments_json` 的真实内容是**列表**（P2 计划设计 §3.5：
        # `["project_no","-","doc_type","-","seq"]`）⇒ ⇒ ⇒ 模型标注**已改成**
        # `Mapped[list[str]]`（TODO-056 · 2026-12-01 修）⇒ ⇒ ⇒ 这里不再需要 `Any`。
        # ⚠️ 但**运行时仍逐段校验**（JSONB 不约束形状 ⇒ 历史脏数据仍可能进来）。
        segments: list[str] = list(template.segments_json or [])
        parts: list[str] = []
        for segment in segments:
            if not isinstance(segment, str):
                raise PcsError(
                    code="NUMBERING_TEMPLATE_INVALID",
                    message=f"编号模板段必须是字符串，实际 {segment!r}",
                    status=400,
                )
            if segment in tokens:
                parts.append(tokens[segment])
            elif _TOKEN_SHAPE.match(segment):
                # 标识符形状但未登记 ⇒ 模板写错。**不能当字面量输出**：
                # `projct_no`（拼错）会被渲染成 `projct_no-1` 这种看着像编号、
                # 实则永不变的垃圾号，且没人知道为什么全项目撞号。
                raise PcsError(
                    code="NUMBERING_TEMPLATE_UNKNOWN_TOKEN",
                    message=(
                        f"编号模板含未登记的段 {segment!r}；"
                        f"已登记：{sorted(tokens)}"
                    ),
                    status=400,
                )
            else:
                parts.append(segment)
        return "".join(parts)

    @classmethod
    async def _project_sequence_config(
        cls, db: AsyncSession, *, project_id: uuid.UUID
    ) -> ProjectSequenceConfig:
        """读项目级版本序列配置（SUP-004 §3.5）。

        ⚠️ **读的是 `projects` 上的三列**（`version_sequence_*`）⇒ ⇒ ⇒
        那三列在批 I 之前是「写而不读」的死配置 ⇒ ⇒ ⇒ 现在**有消费者了**。
        """
        project = await db.get(Project, project_id)
        return ProjectSequenceConfig.from_project(project)

    @classmethod
    async def _next_rev(
        cls,
        db: AsyncSession,
        *,
        deliverable_id: uuid.UUID,
        version_purpose: str,
        current_rev: str,
        special_suffixes: Sequence[str] = (),
        requested_rev: str | None = None,
    ) -> str:
        """下一个 rev（**唯一产出者** · 批 I 起算法在 `revision_sequence`）。

        ⚠️ **本方法是 `rev` 的唯一产出者**（TODO-255）⇒ ⇒ ⇒ rev 的**算法**
        住在 `app/services/revision_sequence.py`（**纯函数**）⇒ ⇒ ⇒ 本方法只负责
        **取数 + 转发** ⇒ ⇒ ⇒ 将来新增第二条创建路径时**必须**复用那个模块
        ⇒ ⇒ ⇒ 别把序列器抄进某一条路径里。

        ⚠️ **两个入参，缺一不可**：
        ① `current_rev` —— 决定**走哪一段**（开发段续字母 / 正式段 +1）；
        ② `existing_revs` —— 决定**数字高水位**（`1A` 的 base 是 1 ⇒
        正式版下一个是 **2** ⇒ 只看 `current_rev` 会算错）。

        ⚠️ **`requested_rev`**（批 J · SUP-004 §3.2「手动指定」）⇒ ⇒ ⇒
        非空 ⇒ **不走自动算法** ⇒ ⇒ ⇒ 走**校验器**（`validate_manual_rev`）
        ⇒ ⇒ ⇒ 不合法 ⇒ 409（两个码：**语法非法** / **不在有效序列内**）。
        """
        revs = (
            await db.execute(
                select(DeliverableVersion.rev).where(
                    DeliverableVersion.deliverable_id == deliverable_id
                )
            )
        ).scalars().all()
        if requested_rev is not None and requested_rev.strip():
            try:
                return revision_sequence.validate_manual_rev(
                    current_rev,
                    revs,
                    version_purpose=version_purpose,
                    requested=requested_rev,
                    special_suffixes=special_suffixes,
                )
            except revision_sequence.InvalidRevCodeError as exc:
                raise PcsError(
                    code="VERSION_CODE_INVALID",
                    message=str(exc),
                    status=409,
                ) from exc
            except revision_sequence.RevNotInSequenceError as exc:
                raise PcsError(
                    code="VERSION_CODE_NOT_IN_SEQUENCE",
                    message=str(exc),
                    status=409,
                ) from exc
        return revision_sequence.next_rev(
            current_rev,
            revs,
            version_purpose=version_purpose,
            special_suffixes=special_suffixes,
        )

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
            await db.execute(build_deliverable_for_update_stmt(deliverable_id))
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
                build_version_for_update_stmt(version_id, deliverable_id)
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

        matrix = await db.get(SignatureMatrix, deliverable.matrix_id)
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
        from app.models.notification import NotificationKind
        from app.services.notifications.notify import notify, notify_role
        from app.services.notifications.payload import NotificationDetail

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
                403 `PROXY_RECORDER_IS_DESIGNER` / 401 `SECONDARY_AUTH_FAILED` /
                400 `PROXY_ATTACHMENT_MISSING` / 400 `PROXY_ATTACHMENT_TOO_LARGE`
        """
        deliverable = await cls.get_or_404(db, deliverable_id=deliverable_id)
        version = await db.get(DeliverableVersion, version_id)
        if version is None or version.deliverable_id != deliverable_id:
            raise PcsError(
                code="PROXY_VERSION_NOT_FOUND",
                message=f"交付物 {deliverable_id} 下没有版本 {version_id}",
                status=404,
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
        from app.models.notification import NotificationKind
        from app.services.notifications.notify import notify
        from app.services.notifications.payload import NotificationDetail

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

        conditions = [
            and_(
                func.lower(AuditLog.resource_type) == "deliverable",
                AuditLog.resource_id == str(deliverable_id),
            )
        ]
        if version_ids:
            # 有版本才加第二个分支 —— 没有版本时 `IN ()` 在 PG 里是语法错误，
            # 塞个空串占位则是「永远不匹配」的哑条件，读代码的人要停下来想一遍
            # 才敢确认它无害。
            conditions.append(
                and_(
                    func.lower(AuditLog.resource_type) == "deliverable_version",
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
