"""交付物**编号面**（编号簇 · TODO-098 拆分）。

从 `app/services/deliverable_service.py` **逐字搬运** ⇒ ⇒ ⇒ **行为零变化**
（无分支 / 错误码 / SQL 语义 / 取号锁语义改动）。

⚠️ `_TOKEN_SHAPE` 与 `ProjectSequenceConfig` **仍住在 `deliverable_service`**
（公共名留在原处 ⇒ ⇒ ⇒ 外部 import 路径不变）⇒ ⇒ ⇒ 这里**惰性**取
（避免模块级互相 import 成环）。

⚠️ 类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PcsError
from app.models.config_domain import NumberingTemplate
from app.models.deliverable import Deliverable, DeliverableVersion
from app.models.project import Project
from app.services import revision_sequence
from app.services.numbering_service import NumberingService

if TYPE_CHECKING:
    # ⚠️ 只在**注解**里用（`from __future__ import annotations` ⇒ 运行期不求值）
    # ⇒ ⇒ ⇒ 不构成模块级互相 import ⇒ ⇒ ⇒ 免成环。
    from app.services.deliverable_service import ProjectSequenceConfig


class DeliverableService:
    """交付物编号面（mixin）。**逐字搬运自 `deliverable_service.py`。**"""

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
        # ⚠️ `_TOKEN_SHAPE` 住在 `deliverable_service`（公共常量留在原处 ⇒
        #    ⇒ ⇒ ⇒ 外部 import 路径不变）⇒ ⇒ ⇒ 这里惰性取（免成环）。
        from app.services.deliverable_service import _TOKEN_SHAPE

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
        # ⚠️ `ProjectSequenceConfig` 住在 `deliverable_service`（公共名留在原处
        #    ⇒ ⇒ ⇒ `app/api/v1/projects.py` 的 import 路径不变）。
        from app.services.deliverable_service import ProjectSequenceConfig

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
