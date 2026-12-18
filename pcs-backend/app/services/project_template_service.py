from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, ConfigStatus, ConfigTransition
from app.models.config_domain import (
    ConfigAsset,
    ConfigVersion,
    PipeClass,
    ProjectTemplate,
)
from app.models.deliverable import (
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.pipe_code_template import PipeCodeTemplate, ProjectPipeCodeConfig
from app.models.project import Project
from app.models.project_template_pipe_class import ProjectTemplatePipeClass
from app.models.system import ProjectInputChecklist
from app.schemas.project_template import (
    ProjectTemplateConfig,
    ProjectTemplateSummary,
    UnitSystemSource,
)
from app.services.actors import Actor
from app.services.audit_service import AuditService
from app.services.config_state_machine import (
    ConfigStateMachine,
    InvalidTransitionError,
)
from app.services.exceptions import PcsError
from app.services.signature_matrix_service import SignatureMatrixService


def _checklist_item_count(checklist_json: Any) -> int:
    """模板的输入清单**条目数**（列表页显示用）。

    ⚠️ **形状不校验** —— `checklist_json` 是**手写 JSON** ⇒ ⇒ ⇒ 形状可能
    不对 ⇒ ⇒ ⇒ 这里**只数 `items` 列表** ⇒ ⇒ ⇒ 形状不对 ⇒ ⇒ ⇒ **当 0**
    ⇒ ⇒ ⇒（不是 500 —— 列表页不该因为一条脏数据整个挂掉）。
    """
    if not isinstance(checklist_json, dict):
        return 0
    items = checklist_json.get("items")
    return len(items) if isinstance(items, list) else 0


class ProjectTemplateService:
    """项目模板服务（template_files + ProjectTemplate + ProjectTemplateConfig）。

    业务：承载项目模板元数据 + 模板配置 JSON（Pydantic v2 ProjectTemplateConfig 强类型
    校验）；validate_config 失败抛 PcsError(TEMPLATE_CONFIG_INVALID)；
    create_from_template 实例化模板为项目（带 workspace_id）。
    """

    @staticmethod
    def validate_config(raw: dict) -> ProjectTemplateConfig:
        """Pydantic v2 验证 default_config_json；失败抛 PcsError(TEMPLATE_CONFIG_INVALID)。"""
        try:
            cfg = ProjectTemplateConfig.model_validate(raw)
        except Exception as e:
            raise PcsError(
                f"ProjectTemplate.default_config_json 验证失败：{e}",
                code="TEMPLATE_CONFIG_INVALID",
                status=422,
                details={"validation_error": str(e), "raw_keys": list(raw.keys())},
            ) from e
        # ⚠️ **「附件可选」尚未实现**（TODO-315 · 裁决：**显式拒绝 False**）
        # ⇒ ⇒ ⇒ `attachment_required=false` ⇒ **422 TEMPLATE_CONFIG_INVALID**
        # ⇒ ⇒ ⇒ 而**不是**把它当合法值存下去 ⇒ ⇒ ⇒ 那个开关**不再是说谎的**。
        # ⚠️ **为什么在 service 层而不是 pydantic validator** —— pydantic 的
        #   `ValidationError` 会被框架翻成 `VALIDATION_ERROR` ⇒ ⇒ ⇒ **域码丢失**
        #   ⇒ ⇒ ⇒ 前端分不出「配置非法」与「字段缺失」⇒ ⇒ ⇒ 这里手抛域码。
        # ⚠️ **存量数据**：老模板里可能已经写了 `false` ⇒ ⇒ ⇒ 由迁移
        #   `p10_024` 归一为 `true`（**不改 ORM 列** ⇒ ⇒ ⇒ 契约零变化）。
        if cfg.customer_approval is not None and not cfg.customer_approval.attachment_required:
            raise PcsError(
                "customer_approval.attachment_required=false 尚未实现（附件可选）",
                code="TEMPLATE_CONFIG_INVALID",
                status=422,
                details={
                    "field": "customer_approval.attachment_required",
                    "raw_keys": list(raw.keys()),
                },
            )
        return cfg

    @classmethod
    async def load(cls, db: AsyncSession, template_id: UUID) -> ProjectTemplate:
        """加载 ProjectTemplate，自动验证 default_config_json。"""
        tpl = await db.get(ProjectTemplate, template_id)
        if not tpl:
            raise PcsError(
                f"ProjectTemplate {template_id} 不存在",
                code="TEMPLATE_NOT_FOUND",
                status=404,
            )
        if tpl.default_config_json:
            cls.validate_config(tpl.default_config_json)
        return tpl

    # ----- INT-1：模板级默认等级（PC-OPEN-04 自动 fork 入口） -----

    @classmethod
    async def get_default_pipe_class_ids(
        cls, db: AsyncSession, template_id: UUID,
    ) -> list[str]:
        """PC-OPEN-04：取模板默认等级清单（按 class_id 排序）。"""
        rows = (await db.execute(
            select(ProjectTemplatePipeClass.class_id)
            .where(ProjectTemplatePipeClass.template_id == template_id)
            .order_by(ProjectTemplatePipeClass.class_id)
        )).all()
        return [r.class_id for r in rows]

    @classmethod
    async def get_pipe_code_template_id(
        cls, db: AsyncSession, template_id: UUID,
    ) -> UUID | None:
        """取模板指定的默认管道代码模板。"""
        tpl = await cls.load(db, template_id)
        return tpl.pipe_code_template_id

    @classmethod
    async def set_default_pipe_classes(
        cls,
        db: AsyncSession,
        template_id: UUID,
        class_ids: list[str],
        actor,
    ) -> None:
        """替换模板默认等级清单（PC-OPEN-04 写入；替换语义）。"""
        # 1. 校验等级存在（避免 FK 悬空）
        if class_ids:
            rows = (await db.execute(
                select(PipeClass.class_id).where(PipeClass.class_id.in_(class_ids))
            )).all()
            existing = {r.class_id for r in rows}
            missing = set(class_ids) - existing
            if missing:
                raise PcsError(
                    f"等级 {sorted(missing)} 不存在",
                    code="PIPE_CLASS_NOT_FOUND",
                    status=404,
                )
        # 2. 清空旧关联
        await db.execute(
            ProjectTemplatePipeClass.__table__.delete()
            .where(ProjectTemplatePipeClass.template_id == template_id)
        )
        # 3. 写入新关联
        for cid in class_ids:
            db.add(ProjectTemplatePipeClass(template_id=template_id, class_id=cid))
        await db.commit()
    # ------------------------------------------------------------------
    # P10-K · W-3 / W-3c / W-3d：模板列表 + 应用到项目
    # ------------------------------------------------------------------

    @classmethod
    async def list_published(cls, db: AsyncSession) -> list[ProjectTemplateSummary]:
        """**已发布**模板列表（`status='PUBLISHED'`）—— **向导选模板**的数据源。

        ⚠️ **为什么只列 PUBLISHED**：这个端点是**向导**的第 3 步
        ⇒ ⇒ ⇒ 列 DRAFT/OBSOLETE ⇒ ⇒ ⇒ 会让用户选到**没人审核过**的模板
        ⇒ ⇒ ⇒ ⇒ 这是**有意的口径** ⇒ ⇒ ⇒ 治理页要别的口径 ⇒ ⇒ ⇒
        那是**另一个方法**（`list_all`）⇒ ⇒ ⇒ **本方法的口径不许被改**。
        """
        rows = (
            await db.execute(
                select(ProjectTemplate)
                .where(ProjectTemplate.status == ConfigStatus.PUBLISHED.value)
                .order_by(ProjectTemplate.name)
            )
        ).scalars().all()
        return await cls._summaries(db, rows)

    @classmethod
    async def list_all(cls, db: AsyncSession) -> list[ProjectTemplateSummary]:
        """**全部状态**的模板列表 —— **治理页**的数据源（裁决实施批 F · Task 0）。

        ⚠️ **为什么与 `list_published` 并列而不是改它** —— 向导侧那个列表
        **故意**只列 PUBLISHED（见上）⇒ ⇒ ⇒ 治理页要看到 DRAFT / PENDING /
        OBSOLETE（不然运营**看不到自己建的模板**）⇒ ⇒ ⇒ **另一个方法**
        ⇒ ⇒ ⇒ 既有消费者（向导选模板）的语义**零变化**。

        ⚠️ **排序**与 `list_published` 一致（按名字）⇒ ⇒ ⇒ 两个列表的
        顺序口径一致 ⇒ ⇒ ⇒ 前端不用为两个列表各写一套排序。
        """
        rows = (
            await db.execute(select(ProjectTemplate).order_by(ProjectTemplate.name))
        ).scalars().all()
        return await cls._summaries(db, rows)

    @classmethod
    async def _summaries(
        cls, db: AsyncSession, rows: list[ProjectTemplate]
    ) -> list[ProjectTemplateSummary]:
        """模板行 → 摘要（**批量**取默认等级 ⇒ **无 N+1**）。

        ⚠️ **为什么批量**：`get_default_pipe_class_ids`（`:52-61`）**每模板一次
        查询** ⇒ ⇒ ⇒ N 个模板 = N+1 次查询 ⇒ ⇒ ⇒ ⇒ 改成**一次**查全部
        ⇒ ⇒ ⇒ 在 Python 里按 template_id 分组 ⇒ ⇒ ⇒ 查询数恒为 2。
        """
        if not rows:
            return []
        ids = [r.template_id for r in rows]
        pairs = (
            await db.execute(
                select(
                    ProjectTemplatePipeClass.template_id,
                    ProjectTemplatePipeClass.class_id,
                )
                .where(ProjectTemplatePipeClass.template_id.in_(ids))
                .order_by(ProjectTemplatePipeClass.class_id)
            )
        ).all()
        by_template: dict[UUID, list[str]] = {}
        for tid, cid in pairs:
            by_template.setdefault(tid, []).append(cid)
        out: list[ProjectTemplateSummary] = []
        for r in rows:
            out.append(
                ProjectTemplateSummary(
                    template_id=r.template_id,
                    name=r.name,
                    industry=r.industry,
                    version=r.version,
                    status=r.status,
                    default_pipe_class_ids=by_template.get(r.template_id, []),
                    checklist_item_count=_checklist_item_count(r.checklist_json),
                    # ⚠️ 模板的**默认**单位制（D1）⇒ ⇒ ⇒ 向导据此告知
                    # 「模板是 US，你选的是 SI ⇒ 以你的为准」
                    unit_system=r.unit_system,
                )
            )
        return out

    @classmethod
    async def apply_to_project(
        cls,
        db: AsyncSession,
        *,
        project_id: UUID,
        template_id: UUID,
        actor: Actor,
        unit_system_source: str = UnitSystemSource.FORM.value,
    ) -> dict[str, Any]:
        """把模板应用到项目（**同一事务** · **幂等** · P10-K · W-3d）。

        ## 7 段落在哪（人裁 2026-11-25）

        | 段 | 落点 |
        |---|---|
        | `signature_matrix` | `project_signature_matrix_bindings`（**唯一干净落点**）|
        | `record_approval` | **条件化改绑** —— 只替「自动绑的默认」，**不夺人工绑定** |
        | `pipe_code_template_id` | 项目管号配置 **fork**（带 `source_template_id` 溯源）|
        | `numbering` | **对齐**（随管号 fork 落）⇒ ⇒ ⇒ **不另建**（与管号子系统语义重叠）|
        | `checklist_json` | `project_input_checklist` 行（**按 item_key 幂等**）|
        | `stream_approval` | `projects.stream_approval_max_depth` |
        | `customer_approval` | `projects.customer_approval_proxy_allowed`+`_attachment_required` |
        | `version_sequence` | `projects.version_sequence_*`（skip_alpha / allowed / suffixes）|
        | `reversal_role` | `projects.reversal_role_reversal_approver_role` |

        ⚠️ **同一事务**：任一段失败 ⇒ ⇒ ⇒ **全部回滚** ⇒ ⇒ ⇒ 项目不会被
        配成「一半模板、一半默认」⇒ ⇒ ⇒ ⇒ 所以本方法**不 commit**
        ⇒ ⇒ ⇒（事务边界归调用方 · 端点 commit 一次）。

        ⚠️ **幂等**：重复应用同一模板 ⇒ ⇒ ⇒ 结果**相同**、**不产生重复行**
        ⇒ ⇒ ⇒（管号配置按名字查 · 清单按 item_key 查 · 矩阵按名字查）。

        ⚠️ **`record_approval` 只替「自动绑的默认」** ——
        `ensure_default_record_matrix`（`signature_matrix_service.py:751-758`）
        明写「**不覆盖：人工改过的绑定不被夺走**」⇒ ⇒ ⇒ ⇒ 「谁该签」的
        决定权**不在系统手里** ⇒ ⇒ ⇒ 模板**也不夺**。
        """
        tpl = await cls.load(db, template_id)
        if tpl.status != ConfigStatus.PUBLISHED.value:
            raise PcsError(
                f"模板 {template_id} 的状态是 {tpl.status} ⇒ ⇒ ⇒ 只有 PUBLISHED 的模板能应用。",
                code="TEMPLATE_NOT_PUBLISHED",
                status=409,
            )
        cfg = cls.validate_config(tpl.default_config_json or {})
        project = (
            await db.execute(select(Project).where(Project.project_id == project_id))
        ).scalar_one_or_none()
        if project is None:
            raise PcsError(
                f"Project not found: {project_id}", code="PROJECT_NOT_FOUND", status=404
            )

        segments: dict[str, str] = {}

        # ---- ① signature_matrix → 绑定 --------------------------------
        if cfg.signature_matrix is not None:
            matrix = (
                await db.execute(
                    select(SignatureMatrix).where(
                        SignatureMatrix.matrix_name == cfg.signature_matrix.matrix_name,
                        SignatureMatrix.status == "ACTIVE",
                    )
                )
            ).scalars().first()
            if matrix is None:
                raise PcsError(
                    f"模板引用的签署矩阵「{cfg.signature_matrix.matrix_name}」不存在"
                    "（或不是 ACTIVE）⇒ ⇒ ⇒ 无法绑定。",
                    code="TEMPLATE_MATRIX_NOT_FOUND",
                    status=422,
                )
            module = matrix.module or SignatureMatrixService.RECORD_MODULE
            await cls._upsert_binding(
                db, project_id=project_id, module=module, matrix_id=matrix.matrix_id
            )
            segments["signature_matrix"] = f"bound:{matrix.matrix_name}"

        # ---- ② record_approval → 条件化改绑 ---------------------------
        if cfg.record_approval is not None:
            segments["record_approval"] = await cls._apply_record_approval(
                db, project_id=project_id, project=project, cfg=cfg
            )

        # ---- ③ pipe_code_template_id → fork ---------------------------
        if tpl.pipe_code_template_id is not None:
            segments["pipe_code_template_id"] = await cls._fork_pipe_code_config(
                db, project_id=project_id, template_id=tpl.pipe_code_template_id,
                config_name=f"{tpl.name} 管号配置", actor=actor,
            )

        # ---- ④ numbering → 对齐（不另建）------------------------------
        if cfg.numbering is not None:
            segments["numbering"] = "aligned_with_pipe_code_config"

        # ---- ⑤ checklist_json → 输入清单行 ---------------------------
        if tpl.checklist_json:
            segments["checklist_json"] = await cls._seed_checklist(
                db, project_id=project_id, checklist_json=tpl.checklist_json
            )

        # ---- ⑥~⑨ 4 段 typed 列 ----------------------------------------
        if cfg.stream_approval is not None:
            project.stream_approval_max_depth = cfg.stream_approval.max_depth
            segments["stream_approval"] = "applied"
        if cfg.customer_approval is not None:
            project.customer_approval_proxy_allowed = cfg.customer_approval.proxy_allowed
            project.customer_approval_attachment_required = (
                cfg.customer_approval.attachment_required
            )
            segments["customer_approval"] = "applied"
        if cfg.version_sequence is not None:
            project.version_sequence_skip_alpha_versions = (
                cfg.version_sequence.skip_alpha_versions
            )
            project.version_sequence_allowed_purposes = list(
                cfg.version_sequence.allowed_purposes
            )
            # ⚠️ **特殊后缀**（SUP-004 §3.5）—— 批 I 新增 ⇒ 序列器据此挂 R 后缀
            project.version_sequence_special_suffixes = list(
                cfg.version_sequence.special_suffixes
            )
            # ⚠️ **批 J**：SUP-004 §3.5 的剩余三项 ⇒ ⇒ ⇒ 落库 ⇒ ⇒ ⇒
            # 两个 enable 项**有闸在消费**（`VERSION_AS_BUILT_DISABLED` /
            # `VERSION_INFORMATION_ONLY_DISABLED`）⇒ ⇒ ⇒ `sequence_name` 是
            # **纯标识**（默认 STANDARD）⇒ ⇒ ⇒ 消费者是**回显**（项目配置读取）。
            project.version_sequence_name = cfg.version_sequence.sequence_name
            project.version_sequence_enable_as_built = (
                cfg.version_sequence.enable_as_built
            )
            project.version_sequence_enable_information_only = (
                cfg.version_sequence.enable_information_only
            )
            segments["version_sequence"] = "applied"
        if cfg.reversal_role is not None:
            project.reversal_role_reversal_approver_role = (
                cfg.reversal_role.reversal_approver_role
            )
            segments["reversal_role"] = "applied"

        # ---- ⑦ 模板的**默认单位制**（D1）--------------------------------
        # ⚠️ **默认值语义** ⇒ ⇒ ⇒ 「用户显式选过 ⇒ ⇒ ⇒ **不覆盖**」
        # ⇒ ⇒ ⇒ 「用户动没动过」由**调用方**说（`unit_system_source`）
        # ⇒ ⇒ ⇒ 后端**不猜**（猜错 = 静默推翻用户的显式选择）。
        # ⚠️ 模板**没带**默认单位制（NULL）⇒ ⇒ ⇒ 什么都不做。
        if unit_system_source == UnitSystemSource.TEMPLATE.value:
            if tpl.unit_system:
                project.unit_system = tpl.unit_system
                segments["unit_system"] = f"applied:{tpl.unit_system}"
            else:
                segments["unit_system"] = "skipped_no_template_default"
        else:
            segments["unit_system"] = "kept_form_value"

        # ---- ⑧ 模板的 **BEDD 默认值**（D3）------------------------------
        if tpl.bedd_defaults_json:
            segments["bedd_defaults"] = await cls._apply_bedd_defaults(
                db, project=project, defaults=tpl.bedd_defaults_json
            )

        # ---- provenance ------------------------------------------------
        project.applied_template_json = {
            "template_id": str(tpl.template_id),
            "template_name": tpl.name,
            "template_version": tpl.version,
            "applied_at": datetime.now(UTC).isoformat(),
            "applied_by": str(getattr(actor, "user_id", "") or ""),
            "segments": segments,
        }
        await db.flush()
        return {
            "template_id": str(tpl.template_id),
            "template_name": tpl.name,
            "template_version": tpl.version,
            "segments": segments,
        }

    # ------------------------------------------------------------------
    # apply_to_project 的分步实现
    # ------------------------------------------------------------------

    @classmethod
    async def _upsert_binding(
        cls, db: AsyncSession, *, project_id: UUID, module: str, matrix_id: UUID
    ) -> None:
        """绑（或改绑）项目 × 模块的签署矩阵（**幂等**）。

        ⚠️ **唯一约束兜底**：`uq_project_signature_matrix_bindings_project_module`
        ⇒ ⇒ ⇒ 并发下两个事务都可能想建 ⇒ ⇒ ⇒ 撞约束 ⇒ ⇒ ⇒ **重读**那一行
        ⇒ ⇒ ⇒（与 `SignatureMatrixService._ensure_binding` 同款处置）。
        """
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == module,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            binding.matrix_id = matrix_id
            return
        db.add(
            ProjectSignatureMatrixBinding(
                project_id=project_id, module=module, matrix_id=matrix_id
            )
        )
        try:
            await db.flush()
        except IntegrityError:
            # ⇒ 并发下别人先建了 ⇒ 重读并改绑（不是 500）
            await db.rollback()
            again = (
                await db.execute(
                    select(ProjectSignatureMatrixBinding).where(
                        ProjectSignatureMatrixBinding.project_id == project_id,
                        ProjectSignatureMatrixBinding.module == module,
                    )
                )
            ).scalar_one_or_none()
            if again is None:
                raise
            again.matrix_id = matrix_id

    @classmethod
    async def _apply_record_approval(
        cls, db: AsyncSession, *, project_id: UUID, project: Project, cfg: ProjectTemplateConfig
    ) -> str:
        """`record_approval` 段 ⇒ ⇒ ⇒ **条件化改绑**。

        - **还没绑 RECORD 矩阵** ⇒ ⇒ ⇒ 建一份**由模板 steps 派生**的矩阵并绑上
          ⇒ ⇒ ⇒ 矩阵名**确定化**（`PRJ-{project_no}-RECORD-TPL`）⇒ ⇒ ⇒
          ⇒ ⇒ ⇒ **幂等**（重复应用不会堆出一串同名矩阵）；
        - **绑着「自动绑的默认」**（`DEFAULT_RECORD_3_LEVEL`）⇒ ⇒ ⇒ **替换**
          ⇒ ⇒ ⇒（这是模板该做的事）；
        - **绑着别的东西** ⇒ ⇒ ⇒ **不夺** ⇒ ⇒ ⇒ 返回
          `skipped_manual_binding` ⇒ ⇒ ⇒ 理由见 `ensure_default_record_matrix`
          的 docstring：「**谁该签**的决定权不在系统手里」。
        """
        matrix_name = f"PRJ-{project.project_no}-RECORD-TPL"
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == SignatureMatrixService.RECORD_MODULE,
                )
            )
        ).scalar_one_or_none()
        default_matrix = (
            await db.execute(
                select(SignatureMatrix).where(
                    SignatureMatrix.matrix_name
                    == SignatureMatrixService.DEFAULT_RECORD_MATRIX_NAME,
                    SignatureMatrix.status == "ACTIVE",
                )
            )
        ).scalars().first()

        if binding is not None:
            # ⚠️ **只在「绑着的确实是自动绑的默认」时才替换**
            # ⇒ ⇒ ⇒ 而**默认矩阵不存在**（项目没走过 ensure_default_record_matrix）
            # ⇒ ⇒ ⇒ ⇒ 那就**一律不夺** ⇒ ⇒ ⇒（保守：宁可不改，也不夺人工绑定）
            if default_matrix is None or binding.matrix_id != default_matrix.matrix_id:
                # ⚠️ **人工改过的绑定不被夺走**（与 ensure_default_record_matrix 同款）
                return "skipped_manual_binding"

        matrix = (
            await db.execute(
                select(SignatureMatrix).where(
                    SignatureMatrix.matrix_name == matrix_name,
                    SignatureMatrix.status == "ACTIVE",
                )
            )
        ).scalars().first()
        steps_json = [
            {
                "step_order": i + 1,
                "sign_role": s.role,
                "required": s.required,
                "can_self_check": s.can_self_check,
                "can_skip": s.can_skip,
            }
            for i, s in enumerate(cfg.record_approval.steps)
        ] if cfg.record_approval else []
        if matrix is None:
            matrix = SignatureMatrix(
                matrix_name=matrix_name,
                module=SignatureMatrixService.RECORD_MODULE,
                doc_type=SignatureMatrixService.RECORD_MODULE,
                version_purpose="INFORMATION_ONLY",
                steps_json=steps_json,
                status="ACTIVE",
            )
            db.add(matrix)
            await db.flush()
        else:
            # ⇒ 幂等重放 ⇒ 更新 steps（模板改了 ⇒ 派生矩阵跟着改）
            matrix.steps_json = steps_json
        await cls._upsert_binding(
            db,
            project_id=project_id,
            module=SignatureMatrixService.RECORD_MODULE,
            matrix_id=matrix.matrix_id,
        )
        return "applied"

    @classmethod
    async def _fork_pipe_code_config(
        cls,
        db: AsyncSession,
        *,
        project_id: UUID,
        template_id: UUID,
        config_name: str,
        actor: Actor,
    ) -> str:
        """把公司级管号模板 fork 到项目（**幂等** · 同名字段已存在 ⇒ 跳过）。

        ⚠️ **为什么不直接调 `PipeCodeTemplateService.fork_to_project`** ——
        那个函数**自己 commit** ⇒ ⇒ ⇒ 调它就等于把「同一事务」破了
        ⇒ ⇒ ⇒ ⇒ 本批要求「7 段中任一段失败 ⇒ ⇒ ⇒ **全部回滚**」
        ⇒ ⇒ ⇒ ⇒ 所以这里**内联** fork 的那一小段（复制 ≠ 抄错：只 4 行），
        ⚠️ **事务边界归调用方**（端点 commit 一次）。
        """
        existing = (
            await db.execute(
                select(ProjectPipeCodeConfig).where(
                    ProjectPipeCodeConfig.project_id == project_id,
                    ProjectPipeCodeConfig.config_name == config_name,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return f"exists:{existing.config_name}"
        tpl = (
            await db.execute(
                select(PipeCodeTemplate).where(PipeCodeTemplate.template_id == template_id)
            )
        ).scalar_one_or_none()
        if tpl is None:
            raise PcsError(
                f"管号模板 {template_id} 不存在",
                code="PIPE_CODE_TEMPLATE_NOT_FOUND",
                status=404,
            )
        db.add(
            ProjectPipeCodeConfig(
                project_id=project_id,
                source_template_id=template_id,
                config_name=config_name,
                format_definition_json=tpl.format_definition_json,
                snapshot_json=tpl.format_definition_json,
                status="DRAFT",
                created_by=getattr(actor, "user_id", None),
            )
        )
        await db.flush()
        return f"forked:{config_name}"

    @classmethod
    async def _apply_bedd_defaults(
        cls, db: AsyncSession, *, project: Project, defaults: dict
    ) -> str:
        """把模板的 **BEDD 默认值**写进项目（**只填空缺** · D3 裁决）。

        ## 形状

        `{"分组.字段": 值}`（如 `{"meteorology.pressure": 101.325}`）
        ⇒ ⇒ ⇒ 与 BEDD 文档的形状（`{分组: {字段: 值}}`）**一一对应**。

        ⚠️⚠️ **批 M · 遗留-2**：**扁平是「模板输入」的形状**
        ⇒ ⇒ ⇒ 项目里的 `projects.bedd_json` 是**嵌套**的
        ⇒ ⇒ ⇒ 本方法负责把扁平**展开成嵌套**再写进去
        ⇒ ⇒ ⇒ **照扁平直接写 `bedd_json`** ⇒ ⇒ ⇒ 取不到值
        ⇒ ⇒ ⇒ **静默回落标准大气压** ⇒ ⇒ ⇒ **批 M 起显式告警**。

        ## ⚠️ **只填空缺**（与「输入清单」**完全同款**）

        - 项目里**已经填了**的字段 ⇒ ⇒ ⇒ **不动**（用户的编辑不被模板冲掉）；
        - 空缺（**没有这个键**或值是 `None`）⇒ ⇒ ⇒ 填上模板的默认值；
        - ⇒ ⇒ ⇒ 重复 apply **幂等** ⇒ ⇒ ⇒ 用户的数据不丢。

        ## ⚠️ **字段路径要校验**

        路径不在 `BEDD_FIELDS` 里 ⇒ ⇒ ⇒ **422**（不是静默丢弃）
        ⇒ ⇒ ⇒ ⇒ 否则模板作者写错一个键 ⇒ ⇒ ⇒ 用户永远看不到那个字段
        ⇒ ⇒ ⇒ ⇒ 而模板看起来「生效了」。
        """
        from app.schemas.bedd import BEDD_FIELDS

        valid_paths: set[str] = set()
        for group_key, fields in BEDD_FIELDS.items():
            for field_key, *_rest in fields:
                valid_paths.add(f"{group_key}.{field_key}")

        unknown = [p for p in defaults if p not in valid_paths]
        if unknown:
            raise PcsError(
                f"模板的 BEDD 默认值里有**不存在的字段路径**：{sorted(unknown)}"
                f"（合法路径见 BEDD 的 {len(valid_paths)} 个字段）",
                code="TEMPLATE_BEDD_DEFAULTS_INVALID",
                status=422,
            )

        document = dict(project.bedd_json or {})
        filled = 0
        for path, value in defaults.items():
            group_key, field_key = path.split(".", 1)
            group = dict(document.get(group_key) or {})
            # ⚠️ **只填空缺** ⇒ ⇒ ⇒ 已填的值（哪怕是 0 / ""）**不动**
            if group.get(field_key) is not None:
                continue
            group[field_key] = value
            document[group_key] = group
            filled += 1
        project.bedd_json = document
        await db.flush()
        return f"filled:{filled}"

    @classmethod
    async def _seed_checklist(
        cls, db: AsyncSession, *, project_id: UUID, checklist_json: dict
    ) -> str:
        """把模板的输入清单**种进**项目（**按 item_key 幂等**）。

        ⚠️ **已存在的 item_key 不覆盖** ⇒ ⇒ ⇒ 人工填过的清单项**不会被
        模板冲掉** ⇒ ⇒ ⇒ （重放模板 ≠ 重置项目）。
        """
        items = checklist_json.get("items") if isinstance(checklist_json, dict) else None
        items = items or []
        if not items:
            return "empty"
        existing = set(
            (
                await db.execute(
                    select(ProjectInputChecklist.item_key).where(
                        ProjectInputChecklist.project_id == project_id
                    )
                )
            ).scalars().all()
        )
        added = 0
        for it in items:
            key = str(it.get("item_key") or "").strip()
            if not key or key in existing:
                continue
            db.add(
                ProjectInputChecklist(
                    project_id=project_id,
                    item_key=key,
                    item_label=str(it.get("item_label") or key),
                    required=bool(it.get("required", True)),
                    note=it.get("note"),
                    module=it.get("module"),
                    input_category=it.get("input_category"),
                    status="NOT_STARTED",
                )
            )
            existing.add(key)
            added += 1
        await db.flush()
        return f"seeded:{added}"


# ======================================================================
# TODO-206 · 裁决实施批 E：模板挂进配置治理层（E1/E2/E3）
# ======================================================================


def _flatten_bedd_defaults(document: Any) -> dict[str, Any]:
    """BEDD 文档（**嵌套**）⇒ 模板输入的**扁平**形状。

    ⚠️ 库里的 `project_templates.bedd_defaults_json` 是**扁平**的
    （`{"meteorology.pressure": 101.325}`）⇒ ⇒ ⇒ 而 API 收的是**嵌套**的
    `BeddDocument` ⇒ ⇒ ⇒ 这里摊平 ⇒ ⇒ ⇒ **只带非 None 的字段**
    （None = 「没填」⇒ ⇒ ⇒ 不该变成一条默认值）。

    ⚠️ **入参可能是 pydantic 模型**（`BeddDocument`）**不是 dict**
    ⇒ ⇒ ⇒ 直接 `isinstance(document, dict)` 会**恒假** ⇒ ⇒ ⇒ 摊平结果恒为 `{}`
    ⇒ ⇒ ⇒ **BEDD 默认值整段丢失**（H2）⇒ ⇒ ⇒ 故先 `model_dump`。
    """
    out: dict[str, Any] = {}
    if document is None:
        return out
    if hasattr(document, "model_dump"):
        document = document.model_dump(mode="json")
    if not isinstance(document, dict):
        return out
    for group_key, group in document.items():
        if not isinstance(group, dict):
            continue
        for field_key, value in group.items():
            if value is None:
                continue
            out[f"{group_key}.{field_key}"] = value
    return out


class ProjectTemplateGovernance:
    """模板的**治理面**（建 + 状态转移）—— 裁决实施批 E · E1/E3。

    ## 单一真相源（E1）

    模板的**状态**由 `config_assets.status` 说了算 ⇒ ⇒ ⇒
    `project_templates.status` 只是**镜像列** ⇒ ⇒ ⇒ **双写必须同事务**
    （与 `pipe_classes.status` 同款先例）⇒ ⇒ ⇒ 本类的方法**只 flush 不 commit**
    ⇒ ⇒ ⇒ 事务边界由端点层的 `commit_or_rollback` 负责。

    ## 角色（E3）

    运营 = **SYSTEM_ADMIN 一人全权** ⇒ ⇒ ⇒ 每次调用**只做一次转移**
    ⇒ ⇒ ⇒ 审计留痕完整（合并转移 ⇒ 审计断链）。
    """

    @staticmethod
    async def create_with_config_asset(
        db: AsyncSession,
        *,
        name: str,
        default_config_json: dict,
        version: str = "1.0.0",
        industry: str | None = None,
        checklist_json: dict | None = None,
        unit_system: str | None = None,
        bedd_defaults_json: dict | None = None,
        actor: UUID | None = None,
        initial_status: str = ConfigStatus.DRAFT.value,
    ) -> ProjectTemplate:
        """建模板 + 它的配置资产 + 版本 v1（**同事务**）。

        ⚠️ **为什么模板自己也存一份 `default_config_json`** ——
        真相源是 `config_versions.content_json`（版本快照）⇒ ⇒ ⇒
        模板行上的那份是**冗余的读副本**（避免列表/apply 时多一次 JOIN）
        ⇒ ⇒ ⇒ 两处**同事务**写入 ⇒ ⇒ ⇒ 内容必然一致。

        ⚠️ **`initial_status`** —— 正常建 ⇒ **DRAFT**（走治理流程）
        ⇒ ⇒ ⇒ 但 **seed** 造的**两条系统模板**是**直接 PUBLISHED** 的
        ⇒ ⇒ ⇒ 给了这个口子 ⇒ ⇒ ⇒ **资产 / 版本 / 模板镜像列三处同状态**
        ⇒ ⇒ ⇒ **单一真相源（E1）不破**。
        """
        ProjectTemplateService.validate_config(default_config_json)
        # ⚠️ **同名模板 ⇒ 409**（H4 · L1）—— 模板名是运营侧的**识别符**
        # ⇒ ⇒ ⇒ 重名 ⇒ ⇒ ⇒ 建出来两个「同名不同 id」的模板
        # ⇒ ⇒ ⇒ 列表里分不清、apply 时不知道选哪个
        # ⇒ ⇒ ⇒ 故建之前查重（**唯一真相源 = `project_templates.name`**）。
        dup = (
            await db.execute(
                select(ProjectTemplate).where(ProjectTemplate.name == name)
            )
        ).scalar_one_or_none()
        if dup is not None:
            raise PcsError(
                f"项目模板名 {name} 已存在（template_id={dup.template_id}）",
                code="TEMPLATE_NAME_DUPLICATE",
                status=409,
            )
        asset = ConfigAsset(
            category="CATEGORY_1",
            asset_subtype="PROJECT_TEMPLATE",
            name=name,
            current_version=version,
            status=initial_status,
            content_json=default_config_json,
        )
        db.add(asset)
        await db.flush()
        db.add(
            ConfigVersion(
                asset_id=asset.asset_id,
                version_code=version,
                content_json=default_config_json,
                status=initial_status,
            )
        )
        await db.flush()
        tpl = ProjectTemplate(
            name=name,
            industry=industry,
            default_config_json=default_config_json,
            version=version,
            status=initial_status,
            asset_id=asset.asset_id,
            checklist_json=checklist_json,
            unit_system=unit_system,
            bedd_defaults_json=bedd_defaults_json,
            created_by=actor,
        )
        db.add(tpl)
        await db.flush()
        await AuditService(db).write(
            action=AuditAction.CONFIG_ASSET_CREATED,
            resource_type="CONFIG",
            resource_id=str(asset.asset_id),
            user_id=actor,
            detail={"template_id": str(tpl.template_id), "name": name},
        )
        return tpl

    @staticmethod
    async def ensure_config_asset(
        db: AsyncSession,
        *,
        tpl: ProjectTemplate,
        default_config_json: dict,
        version: str,
        status: str = ConfigStatus.DRAFT.value,
        actor: UUID | None = None,
    ) -> ConfigAsset:
        """给**存量模板**补建 / 同步它的配置资产（幂等）。

        ⚠️ **谁需要它** —— `scripts/seed_project_templates.py`：
        存量模板（`p10_023` 之前建的）可能 `asset_id IS NULL`
        ⇒ ⇒ ⇒ 没有资产 ⇒ ⇒ ⇒ 治理端点一律 409 `TEMPLATE_NO_ASSET`
        ⇒ ⇒ ⇒ **seed 必须把资产补上**（H3）⇒ ⇒ ⇒ 否则模板**永远不可运营**。

        ⚠️ **为什么**「补建」与「同步」在**同一个方法**里 ——
        E1 要求**单一真相源** ⇒ ⇒ ⇒ 资产 / 版本 / 模板镜像列
        **三处必须同状态** ⇒ ⇒ ⇒ 分成两个方法 ⇒ ⇒ ⇒ 调用方可能只调一个
        ⇒ ⇒ ⇒ **状态分叉** ⇒ ⇒ ⇒ 故合在一起。
        """
        asset = None
        if tpl.asset_id is not None:
            asset = await db.get(ConfigAsset, tpl.asset_id)
        if asset is None:
            asset = ConfigAsset(
                category="CATEGORY_1",
                asset_subtype="PROJECT_TEMPLATE",
                name=tpl.name,
                current_version=version,
                status=status,
                content_json=default_config_json,
            )
            db.add(asset)
            await db.flush()
            db.add(
                ConfigVersion(
                    asset_id=asset.asset_id,
                    version_code=version,
                    content_json=default_config_json,
                    status=status,
                )
            )
            await db.flush()
            tpl.asset_id = asset.asset_id
        else:
            asset.current_version = version
            asset.content_json = default_config_json
            asset.status = status
            ver = (
                await db.execute(
                    select(ConfigVersion).where(
                        ConfigVersion.asset_id == asset.asset_id,
                        ConfigVersion.version_code == version,
                    )
                )
            ).scalar_one_or_none()
            if ver is None:
                db.add(
                    ConfigVersion(
                        asset_id=asset.asset_id,
                        version_code=version,
                        content_json=default_config_json,
                        status=status,
                    )
                )
            else:
                ver.content_json = default_config_json
                ver.status = status
        # ⚠️ **同事务镜像**（E1）
        tpl.status = status
        await db.flush()
        return asset

    @staticmethod
    async def transition(
        db: AsyncSession,
        *,
        template_id: UUID,
        action: ConfigTransition,
        actor: Actor,
    ) -> ProjectTemplate:
        """模板的**一次**状态转移（镜像 `ConfigAsset.status`）。

        ⚠️ **非法转移 ⇒ 409 `TEMPLATE_BAD_TRANSITION`**（不是 500）
        ⇒ ⇒ ⇒ 模板**没有资产** ⇒ 409 `TEMPLATE_NO_ASSET`
        （存量模板在 `p10_023` 之前没有资产 ⇒ ⇒ ⇒ 迁移后才有）。
        """
        tpl = await db.get(ProjectTemplate, template_id)
        if tpl is None:
            raise PcsError(
                f"项目模板 {template_id} 不存在",
                code="TEMPLATE_NOT_FOUND",
                status=404,
            )
        if tpl.asset_id is None:
            raise PcsError(
                f"项目模板 {template_id} 没有配置资产（迁移前建的模板？）",
                code="TEMPLATE_NO_ASSET",
                status=409,
            )
        asset = await db.get(ConfigAsset, tpl.asset_id)
        if asset is None:
            raise PcsError(
                f"项目模板 {template_id} 的配置资产 {tpl.asset_id} 不存在",
                code="TEMPLATE_NO_ASSET",
                status=409,
            )
        version = (
            await db.execute(
                select(ConfigVersion).where(
                    ConfigVersion.asset_id == asset.asset_id,
                    ConfigVersion.version_code == asset.current_version,
                )
            )
        ).scalar_one_or_none()
        if version is None:
            raise PcsError(
                f"配置资产 {asset.asset_id} 没有版本 {asset.current_version}",
                code="TEMPLATE_NO_ASSET",
                status=409,
            )
        sm = ConfigStateMachine(db)
        try:
            # ⚠️ **本地闸**（H1）—— `record_approval` **自己不看当前状态**
            # ⇒ ⇒ ⇒ DRAFT 直接 approve 会**跳级**变成 APPROVED
            # ⇒ ⇒ ⇒ 这里**先按状态机查一次**（不读状态机、不改状态机）
            # ⇒ ⇒ ⇒ 非法转移 ⇒ 409 `TEMPLATE_BAD_TRANSITION`。
            allowed = ConfigStateMachine.TRANSITIONS.get(asset.status, set())
            if action not in allowed:
                raise InvalidTransitionError(
                    f"{asset.status} → {action.value} 不允许"
                )
            if action is ConfigTransition.APPROVE:
                # ⚠️ CATEGORY_1 = **单层**审批 ⇒ ⇒ ⇒ 一次批准即 APPROVED
                #   （`record_approval` 走双段签只对 CATEGORY_2 生效）。
                await sm.record_approval(
                    asset,
                    version,
                    approver_id=actor.user_id,
                    role=getattr(actor, "role", None) or "SYSTEM_ADMIN",
                    decision="APPROVED",
                    actor=actor,
                )
            else:
                await sm.transition(asset, version, action=action, actor=actor)
        except InvalidTransitionError as exc:
            raise PcsError(
                f"{asset.status} → {action.value} 不允许",
                code="TEMPLATE_BAD_TRANSITION",
                status=409,
            ) from exc
        # ⚠️ **同事务镜像**（E1）—— 模板行的状态列跟着资产走。
        tpl.status = asset.status
        await db.flush()
        return tpl

    @staticmethod
    async def to_summary(db: AsyncSession, tpl: ProjectTemplate) -> ProjectTemplateSummary:
        """模板 → **命名响应模型**（`ProjectTemplateSummary`）。

        ⚠️ **为什么不直接 `model_validate(tpl)`** —— 摘要里有两个**要算**的字段
        （默认管道等级 / 清单条目数）⇒ ⇒ ⇒ 得查库 ⇒ ⇒ ⇒ 手写装配。
        """
        class_ids = await ProjectTemplateService.get_default_pipe_class_ids(
            db, tpl.template_id
        )
        return ProjectTemplateSummary(
            template_id=tpl.template_id,
            name=tpl.name,
            industry=tpl.industry,
            version=tpl.version,
            status=tpl.status,
            default_pipe_class_ids=class_ids,
            checklist_item_count=_checklist_item_count(tpl.checklist_json),
            unit_system=tpl.unit_system,
        )
