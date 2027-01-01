"""EquipmentCodeTemplateService — 公司级 + 项目级设备编号模板服务。

公司级（equipment_code_templates）：5 态状态机走 ConfigStateMachine，
挂 ConfigAsset（asset_subtype=EQUIPMENT_CODE_TEMPLATE）。
项目级（project_equipment_code_configs）：fork 或自建；轻量 5 态状态机。
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, ConfigTransition
from app.models.config_domain import ConfigAsset, ConfigVersion
from app.models.equipment_code_template import (
    EquipmentCodeTemplate,
    ProjectEquipmentCodeConfig,
)
from app.services.audit_service import AuditService
from app.services.config_state_machine import (
    ConfigStateMachine,
    InvalidTransitionError,
)
from app.services.equipment_code_validator import EquipmentCodeValidator, Severity
from app.services.exceptions import PcsError


class EquipmentCodeTemplateService:
    """设备编号模板服务（公司级 + 项目级）。"""

    @classmethod
    def _ensure_valid_format(cls, fmt: dict) -> None:
        issues = EquipmentCodeValidator.validate_format_definition(fmt)
        errors = [i.message for i in issues if i.severity == Severity.ERROR]
        if errors:
            raise PcsError(
                "；".join(errors),
                code="EQUIPMENT_CODE_FORMAT_INVALID",
                status=422,
            )

    # ====================================================================
    # 公司级
    # ====================================================================

    @classmethod
    async def list_company(
        cls, db: AsyncSession, *, status: str | None = None,
    ) -> list[EquipmentCodeTemplate]:
        stmt = select(EquipmentCodeTemplate)
        if status:
            stmt = stmt.where(EquipmentCodeTemplate.status == status)
        stmt = stmt.order_by(EquipmentCodeTemplate.template_name)
        return list((await db.execute(stmt)).scalars())

    @classmethod
    async def get(
        cls, db: AsyncSession, template_id: uuid.UUID,
    ) -> EquipmentCodeTemplate:
        t = await db.get(EquipmentCodeTemplate, template_id)
        if t is None:
            raise PcsError(
                f"模板 {template_id} 不存在",
                code="EQUIPMENT_CODE_TEMPLATE_NOT_FOUND",
                status=404,
            )
        return t

    @classmethod
    async def create_company(
        cls,
        db: AsyncSession,
        *,
        data: dict[str, Any],
        actor: Any,
    ) -> EquipmentCodeTemplate:
        existing = (
            await db.execute(
                select(EquipmentCodeTemplate).where(
                    EquipmentCodeTemplate.template_name == data["template_name"],
                )
            )
        ).scalar_one_or_none()
        if existing:
            raise PcsError(
                f"模板 {data['template_name']} 已存在",
                code="EQUIPMENT_CODE_TEMPLATE_DUP",
                status=409,
            )
        cls._ensure_valid_format(data["format_definition_json"])
        asset = ConfigAsset(
            category="CATEGORY_5",
            asset_subtype="EQUIPMENT_CODE_TEMPLATE",
            name=data["template_name"],
            current_version=str(data.get("version", "1")),
            status="DRAFT",
            created_by=getattr(actor, "user_id", None),
        )
        db.add(asset)
        await db.flush()
        t = EquipmentCodeTemplate(
            template_name=data["template_name"],
            description=data.get("description"),
            format_definition_json=data["format_definition_json"],
            asset_id=asset.asset_id,
            status="DRAFT",
            version=str(data.get("version", "1")),
            created_by=getattr(actor, "user_id", None),
        )
        db.add(t)
        await AuditService(db).write(
            action=AuditAction.CONFIG_ASSET_CREATED,
            resource_type="CONFIG",
            resource_id=str(asset.asset_id),
            user_id=getattr(actor, "user_id", None),
            detail={
                "template_name": t.template_name,
                "asset_subtype": "EQUIPMENT_CODE_TEMPLATE",
            },
        )
        await db.commit()
        return t

    @classmethod
    async def update_company(
        cls,
        db: AsyncSession,
        template_id: uuid.UUID,
        *,
        data: dict[str, Any],
        actor: Any,
    ) -> EquipmentCodeTemplate:
        t = await cls.get(db, template_id)
        if "description" in data:
            t.description = data["description"]
        if "format_definition_json" in data:
            cls._ensure_valid_format(data["format_definition_json"])
            t.format_definition_json = data["format_definition_json"]
        if "version" in data:
            t.version = data["version"]
        await db.commit()
        return t

    @classmethod
    async def delete_company(
        cls,
        db: AsyncSession,
        template_id: uuid.UUID,
        *,
        actor: Any,
    ) -> None:
        t = await cls.get(db, template_id)
        ref = (
            await db.execute(
                select(ProjectEquipmentCodeConfig.config_id).where(
                    ProjectEquipmentCodeConfig.source_template_id == template_id,
                ).limit(1)
            )
        ).first()
        if ref:
            raise PcsError(
                f"模板 {t.template_name} 已被项目 fork，不可删除",
                code="EQUIPMENT_CODE_TEMPLATE_IN_USE",
                status=409,
            )
        if t.asset_id:
            asset = await db.get(ConfigAsset, t.asset_id)
            if asset:
                await db.delete(asset)
        await db.delete(t)
        await db.commit()

    @classmethod
    async def submit(
        cls, db: AsyncSession, template_id: uuid.UUID, *, actor: Any,
    ) -> EquipmentCodeTemplate:
        return await cls._transition(
            db, template_id, ConfigTransition.SUBMIT, actor,
        )

    @classmethod
    async def approve(
        cls, db: AsyncSession, template_id: uuid.UUID, *, actor: Any,
    ) -> EquipmentCodeTemplate:
        return await cls._transition(
            db, template_id, ConfigTransition.APPROVE, actor,
        )

    @classmethod
    async def publish(
        cls, db: AsyncSession, template_id: uuid.UUID, *, actor: Any,
    ) -> EquipmentCodeTemplate:
        t = await cls._transition(
            db, template_id, ConfigTransition.PUBLISH, actor,
        )
        from app.services.cia_engine import CIAEngine

        n = await CIAEngine(db).propagate_from_source(
            source_type="equipment_code_template",
            source_id=str(template_id),
        )
        if n:
            await db.commit()
        return t

    @classmethod
    async def obsolete(
        cls, db: AsyncSession, template_id: uuid.UUID, *, actor: Any,
    ) -> EquipmentCodeTemplate:
        return await cls._transition(
            db, template_id, ConfigTransition.OBSOLETE, actor,
        )

    @classmethod
    async def _transition(
        cls,
        db: AsyncSession,
        template_id: uuid.UUID,
        action: ConfigTransition,
        actor: Any,
    ) -> EquipmentCodeTemplate:
        t = await cls.get(db, template_id)
        if not t.asset_id:
            raise PcsError(
                f"模板 {t.template_name} 未挂 ConfigAsset",
                code="EQUIPMENT_CODE_TEMPLATE_NO_ASSET",
                status=409,
            )
        asset = await db.get(ConfigAsset, t.asset_id)
        version = (
            await db.execute(
                select(ConfigVersion).where(ConfigVersion.asset_id == asset.asset_id)
                .order_by(ConfigVersion.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if version is None:
            version = ConfigVersion(
                asset_id=asset.asset_id,
                version_code=t.version,
                content_json=t.format_definition_json,
                status="DRAFT",
            )
            db.add(version)
            await db.flush()
        sm = ConfigStateMachine(db)
        try:
            await sm.transition(asset, version, action=action, actor=actor)
        except InvalidTransitionError as e:
            raise PcsError(
                str(e),
                code="EQUIPMENT_CODE_TEMPLATE_BAD_TRANSITION",
                status=409,
            ) from e
        t.status = asset.status
        await db.commit()
        return t

    # ====================================================================
    # 项目级
    # ====================================================================

    @classmethod
    async def fork_to_project(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        template_id: uuid.UUID,
        config_name: str,
        actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        t = await cls.get(db, template_id)
        dup = (
            await db.execute(
                select(ProjectEquipmentCodeConfig).where(
                    ProjectEquipmentCodeConfig.project_id == project_id,
                    ProjectEquipmentCodeConfig.config_name == config_name,
                )
            )
        ).scalar_one_or_none()
        if dup:
            raise PcsError(
                f"项目内已存在配置名 {config_name}",
                code="PROJECT_EQUIPMENT_CODE_CONFIG_DUP",
                status=409,
            )
        cfg = ProjectEquipmentCodeConfig(
            project_id=project_id,
            source_template_id=template_id,
            config_name=config_name,
            format_definition_json=t.format_definition_json,
            snapshot_json=t.format_definition_json,
            status="DRAFT",
            created_by=getattr(actor, "user_id", None),
        )
        db.add(cfg)
        await db.commit()
        return cfg

    @classmethod
    async def create_project_config(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        config_name: str,
        format_definition_json: dict,
        actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        dup = (
            await db.execute(
                select(ProjectEquipmentCodeConfig).where(
                    ProjectEquipmentCodeConfig.project_id == project_id,
                    ProjectEquipmentCodeConfig.config_name == config_name,
                )
            )
        ).scalar_one_or_none()
        if dup:
            raise PcsError(
                f"项目内已存在配置名 {config_name}",
                code="PROJECT_EQUIPMENT_CODE_CONFIG_DUP",
                status=409,
            )
        cls._ensure_valid_format(format_definition_json)
        cfg = ProjectEquipmentCodeConfig(
            project_id=project_id,
            config_name=config_name,
            format_definition_json=format_definition_json,
            snapshot_json=None,
            status="DRAFT",
            created_by=getattr(actor, "user_id", None),
        )
        db.add(cfg)
        await db.commit()
        return cfg

    @classmethod
    async def get_project_config(
        cls,
        db: AsyncSession,
        *,
        config_id: uuid.UUID,
    ) -> ProjectEquipmentCodeConfig:
        cfg = await db.get(ProjectEquipmentCodeConfig, config_id)
        if cfg is None:
            raise PcsError(
                f"项目配置 {config_id} 不存在",
                code="PROJECT_EQUIPMENT_CODE_CONFIG_NOT_FOUND",
                status=404,
            )
        return cfg

    @classmethod
    async def update_project_config(
        cls,
        db: AsyncSession,
        *,
        config_id: uuid.UUID,
        format_definition_json: dict,
        actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        cfg = await cls.get_project_config(db, config_id=config_id)
        if cfg.status not in ("DRAFT", "PENDING"):
            raise PcsError(
                f"项目配置 {cfg.config_name} 状态 {cfg.status} 不可编辑",
                code="PROJECT_EQUIPMENT_CODE_CONFIG_LOCKED",
                status=409,
            )
        cls._ensure_valid_format(format_definition_json)
        cfg.format_definition_json = format_definition_json
        await db.commit()
        return cfg

    @classmethod
    async def delete_project_config(
        cls,
        db: AsyncSession,
        *,
        config_id: uuid.UUID,
        actor: Any,
    ) -> None:
        cfg = await db.get(ProjectEquipmentCodeConfig, config_id)
        if cfg is None:
            return
        await db.delete(cfg)
        await db.commit()

    @classmethod
    async def list_project(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
    ) -> list[ProjectEquipmentCodeConfig]:
        rows = (
            await db.execute(
                select(ProjectEquipmentCodeConfig).where(
                    ProjectEquipmentCodeConfig.project_id == project_id,
                ).order_by(ProjectEquipmentCodeConfig.config_name)
            )
        ).scalars()
        return list(rows)

    @classmethod
    async def submit_project(
        cls, db: AsyncSession, *, config_id: uuid.UUID, actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        return await cls._project_transition(db, config_id, "SUBMIT", actor)

    @classmethod
    async def approve_project(
        cls, db: AsyncSession, *, config_id: uuid.UUID, actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        return await cls._project_transition(db, config_id, "APPROVE", actor)

    @classmethod
    async def reject_project(
        cls, db: AsyncSession, *, config_id: uuid.UUID, actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        return await cls._project_transition(db, config_id, "REJECT", actor)

    @classmethod
    async def publish_project(
        cls, db: AsyncSession, *, config_id: uuid.UUID, actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        return await cls._project_transition(db, config_id, "PUBLISH", actor)

    @classmethod
    async def obsolete_project(
        cls, db: AsyncSession, *, config_id: uuid.UUID, actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        return await cls._project_transition(db, config_id, "OBSOLETE", actor)

    _PROJECT_TRANSITIONS: dict[str, tuple[str, str]] = {
        "SUBMIT": ("DRAFT", "PENDING"),
        "APPROVE": ("PENDING", "APPROVED"),
        "REJECT": ("PENDING", "DRAFT"),
        "PUBLISH": ("APPROVED", "PUBLISHED"),
    }

    @classmethod
    async def _project_transition(
        cls,
        db: AsyncSession,
        config_id: uuid.UUID,
        action: str,
        actor: Any,
    ) -> ProjectEquipmentCodeConfig:
        cfg = await cls.get_project_config(db, config_id=config_id)
        old_status = cfg.status
        if action == "OBSOLETE":
            if cfg.status in ("DRAFT", "APPROVED", "PUBLISHED"):
                cfg.status = "OBSOLETE"
            else:
                raise PcsError(
                    f"项目配置 {cfg.config_name} 当前 {cfg.status} 不能 OBSOLETE",
                    code="PROJECT_EQUIPMENT_CODE_CONFIG_BAD_TRANSITION",
                    status=409,
                )
        else:
            transition = cls._PROJECT_TRANSITIONS.get(action)
            if transition is None:
                raise PcsError(
                    f"未知动作 {action}", code="BAD_ACTION", status=422,
                )
            from_state, to_state = transition
            if cfg.status != from_state:
                raise PcsError(
                    f"项目配置 {cfg.config_name} 当前 "
                    f"{cfg.status} 不能 {action}（期望 {from_state}）",
                    code="PROJECT_EQUIPMENT_CODE_CONFIG_BAD_TRANSITION",
                    status=409,
                )
            cfg.status = to_state
        new_status = cfg.status
        audit_action_map = {
            "SUBMIT": AuditAction.CONFIG_ASSET_SUBMITTED,
            "APPROVE": AuditAction.CONFIG_ASSET_APPROVED,
            "REJECT": AuditAction.CONFIG_ASSET_REJECTED,
            "PUBLISH": AuditAction.CONFIG_ASSET_PUBLISHED,
            "OBSOLETE": AuditAction.CONFIG_ASSET_OBSOLETED,
        }
        await AuditService(db).write(
            action=audit_action_map[action],
            resource_type="PROJECT_EQUIPMENT_CODE_CONFIG",
            resource_id=str(cfg.config_id),
            user_id=getattr(actor, "user_id", None),
            detail={
                "from": old_status,
                "to": new_status,
                "action": action,
                "project_id": str(cfg.project_id),
            },
        )
        await db.commit()
        return cfg


    @classmethod
    async def get_effective_format(
        cls, db: AsyncSession, project_id: uuid.UUID,
    ) -> dict[str, Any]:
        """项目级 PUBLISHED 配置优先；无则回退公司级 PUBLISHED 模板。"""
        cfg = (
            await db.execute(
                select(ProjectEquipmentCodeConfig).where(
                    ProjectEquipmentCodeConfig.project_id == project_id,
                    ProjectEquipmentCodeConfig.status == "PUBLISHED",
                ).order_by(
                    ProjectEquipmentCodeConfig.created_at.desc(),
                ).limit(1)
            )
        ).scalar_one_or_none()
        if cfg:
            return cfg.format_definition_json
        tpl = (
            await db.execute(
                select(EquipmentCodeTemplate).where(
                    EquipmentCodeTemplate.status == "PUBLISHED",
                ).order_by(EquipmentCodeTemplate.created_at.desc()).limit(1)
            )
        ).scalar_one_or_none()
        if tpl:
            return tpl.format_definition_json
        raise PcsError(
            f"项目 {project_id} 无已发布的设备编号配置",
            code="EQUIPMENT_CODE_NO_CONFIG",
            status=409,
        )


__all__ = ["EquipmentCodeTemplateService"]
