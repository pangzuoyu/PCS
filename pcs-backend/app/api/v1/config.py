"""Config API — 7 端点（Task 2.8 / P2 Sprint 1.7）。

端点：
    POST   /api/v1/config/assets                  # 创建 config_asset (DRAFT)
    POST   /api/v1/config/assets/{id}/versions    # 新版本（DRAFT）
    POST   /api/v1/config/assets/{id}/fork        # 从 PUBLISHED fork 新 DRAFT 版本
    POST   /api/v1/config/assets/{id}/submit      # DRAFT → PENDING
    POST   /api/v1/config/assets/{id}/approve     # PENDING → APPROVED（CATEGORY_2 双段签）
    POST   /api/v1/config/assets/{id}/publish     # APPROVED → PUBLISHED（unit_tests 校验）
    POST   /api/v1/config/assets/{id}/obsolete    # → OBSOLETE
    GET    /api/v1/config/assets/{id}/diff?v1&v2  # 版本 diff（audit 记录）

设计要点（与 brief 偏差 / 防御性）：

1. **`commit_or_rollback` 用 async with** — carry-forward #1 已规定其是
   `asynccontextmanager`，不是普通 async 函数；本文件用 `async with` 包裹
   业务代码，事务边界明确。

2. **`Depends(get_db)`** — carry-forward #2 指出 `get_session` 不存在；正确
   的 async session 依赖来自 `app.db.session.get_db`。

3. **`current_actor` 依赖替代 brief 的 `current_user`** — carry-forward #3：
   `current_user` 返回 dict（含 `sub`/`role`），缺 `.user_id: UUID` 与
   `.roles: Iterable[str]`（`@require_role` 装饰器必需）。本文件末尾的
   `current_actor` 把 JWT payload 解码后包装成 `_Actor`：
     - `user_id`：优先取 JWT `user_id` 声明；缺省时用 uuid5(NAMESPACE_DNS, sub)
       （确定性，方便测试）。
     - `role` / `roles`：直接取 JWT `role`（roles = [role]，与 ACL 兼容）。

4. **ACL 改为内联 `require_roles(user, *roles)` 调用** — `app.core.acl` 的
   `require_role` 装饰器通过 `functools.wraps` 替换函数签名，导致 FastAPI
   的依赖注入无法识别内层 `user=Depends(current_actor)`。本文件改为
   端点第一行内联调用 helper（仍然复用 `_user_attr` 的检查语义）。

5. **`asset.current_version` 是字符串列**，每次引用 `.status` / `.X` 都得
   显式按 version_code 查 ConfigVersion — carry-forward #8。
"""

from __future__ import annotations

import io
import re
import uuid as _uuid
import zipfile
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, get_args
from uuid import UUID

import jwt as _jwt
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import _decode_bearer
from app.core.acl import _user_attr
from app.core.commit_or_rollback import commit_or_rollback
from app.core.enums import ConfigStatus, ConfigTransition
from app.core.errors import PcsError
from app.db.session import get_db
from app.models.config_domain import ConfigApproval, ConfigAsset, ConfigVersion, TemplateFile
from app.schemas.config import (
    AssetResponse,
    ConfigApprovalRecord,
    ConfigAssetDetailResponse,
    ConfigCategory,
    ConfigDecisionRequest,
    CreateAssetRequest,
    CreateVersionRequest,
    DiffResponse,
    ForkVersionRequest,
    TemplateFileItem,
    TemplateVersionItem,
    VersionResponse,
)
from app.services.actors import Actor
from app.services.cia_engine import CIAEngine
from app.services.config_service import ConfigService
from app.services.config_state_machine import (
    ConfigStateMachine,
    InvalidTransitionError,
)
from app.services.export_service import ExportService
from app.services.formula_engine import FormulaEngine
from app.services.formula_service import FormulaService
from app.services.report.blocks import KNOWN_PLACEHOLDERS
from app.services.report_service import ConfigAssetReport, ReportService
from app.services.template_service import TemplateService
from app.services.toe_conversion_service import ToeConversionService
from app.services.user_status_service import is_account_disabled

router = APIRouter(prefix="/config", tags=["config"])

#: **角色白名单（唯一真相源）** —— JWT 的 `role` 声明只允许这些值。
#:
#: ⚠️ **为什么提为模块级常量**（F4-PRE · TODO-188 · 2026-11-23）：
#: 原来它是 `current_actor` 里的**局部字面量** ⇒ ⇒ 别的端点想写
#: 「这些角色都能进」时只能**手抄一份** ⇒ ⇒ 抄漏一个 ⇒ ⇒ **合法用户 403**
#: ⇒ ⇒（`GET /user-projects/me` 就这样把 `PROCESS_CONTROLLER` / `VIEWER`
#: 挡在了外面 ⇒ ⇒ 前端的项目选择器对这两类人直接空）。
#: ⇒ ⇒ 现在它是**一份** ⇒ ⇒ 要放行「所有合法角色」就写 `*ALLOWED_ROLES`
#: ⇒ ⇒ **抄漏**这件事从此不存在。
ALLOWED_ROLES: frozenset[str] = frozenset(
    {
        "DESIGNER",
        "PROCESS_CONTROLLER",
        "REVIEWER",
        "APPROVER",
        "SYSTEM_ADMIN",
        "VIEWER",
        "CHECKER",
    }
)


# ---------------------------------------------------------------------------
# ACL helper（内联版）
# ---------------------------------------------------------------------------


def require_roles(user: _Actor, *allowed_roles: str) -> None:
    """等价于 `app.core.acl.require_role` 装饰器，但不影响 FastAPI 签名。

    失败抛 `PcsError(code="ROLE_FORBIDDEN", status=403)`。

    ⚠️ **为什么不用 `HTTPException(403)`**（TODO-291 #10 · 裁决 2026-12-14）：
    `HTTPException` ⇒ 全局 handler 渲染成 `{"code": "HTTP_403"}` ⇒ ⇒ ⇒
    「角色不够」与「路径不存在」在**前端长得一样** ⇒ ⇒ ⇒ 前端按
    `/meta/error-codes` 分流时**没有域码可走** ⇒ ⇒ ⇒ 改抛**域码** ⇒
    前端可按 `code` 分流（仍可按 HTTP 状态码判权限 ⇒ **行为兼容**）。

    ⚠️ **消息逐字不变**（`需要角色 [...]`）⇒ ⇒ ⇒ 前端文案与既有断言不动。
    ⚠️ **RBAC 审计 + per-IP 限流照旧** —— `PcsError` handler 对 401/403
    走的是**同一段**（`app/api/v1/_exception_handlers.py`）。
    """
    roles: Iterable[str] | None = _user_attr(user, "roles")
    if roles is None or not any(r in allowed_roles for r in roles):
        raise PcsError(
            code="ROLE_FORBIDDEN",
            message=f"需要角色 {list(allowed_roles)}",
            status=403,
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _load_asset(db: AsyncSession, asset_id: UUID) -> ConfigAsset:
    """按 asset_id 取 ConfigAsset 行（不存在 → 404 Not Found）。

    业务：薄包装 db.get，不存在抛 HTTPException；配置资产路由层统一 404 出口。
    """

    asset = await db.get(ConfigAsset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"未找到 asset {asset_id}")
    return asset


async def _load_current_version(
    db: AsyncSession, asset: ConfigAsset
) -> ConfigVersion:
    """按 asset.current_version (字符串列) 查 ConfigVersion。

    缺 version_code 或查不到 → 404。
    """
    if not asset.current_version:
        raise HTTPException(status_code=404, detail="asset 缺少 current_version")
    version = (
        await db.execute(
            select(ConfigVersion).where(
                ConfigVersion.asset_id == asset.asset_id,
                ConfigVersion.version_code == asset.current_version,
            )
        )
    ).scalar_one_or_none()
    if version is None:
        raise HTTPException(
            status_code=404,
            detail=f"未找到 ConfigVersion version_code={asset.current_version}",
        )
    return version


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


#: `config_assets.category` 的合法取值。DB 侧有 CheckConstraint
#: `config_assets_category_chk` 兜底，这里再做一层是为了**早失败**：
#: 过滤值非法时 400 + 明确 code，而不是返回空数组让调用方以为「没有资产」。
#: 取值域见 `合并数据字典.md:905`（`ConfigCategory`）。
#:
#: ⚠️ **派生**（不手抄 · bug-190 · 2026-12-02）：此前这里是**手写的 6 个字符串**
#: ⇒ ⇒ ⇒ 与 `app/schemas/config.py::ConfigCategory` 是**两份**真相源
#: ⇒ ⇒ ⇒ 改一边忘另一边 ⇒ ⇒ ⇒ 契约与守卫就会各说各话。
#: ⇒ ⇒ ⇒ 现在单一真相源 = `ConfigCategory`（写面也用它收窄）。
CATEGORIES: tuple[str, ...] = get_args(ConfigCategory)


@router.get("/assets", response_model=list[AssetResponse])
async def list_assets(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    # 用 `str | None` + 显式校验而不是 `Literal`：本模块有
    # `from __future__ import annotations`，`Annotated[Literal[...], Query()]`
    # 会变成未解析的 ForwardRef，Pydantic 直接报 "not fully defined"。
    # 显式校验还能给出业务错误码（422 是框架的，不带 code）。
    category: str | None = Query(None, description="按类别过滤（CATEGORY_1~6）"),
) -> list[AssetResponse]:
    """列出配置资产（可按 category 过滤）。

    SPEC `…需求规格说明书 Web版 P2.md §3.1.2`「配置资产通用」第一行，
    此前**从未实现**（前端跑在前面，TODO-040）。

    非法 `category` 由 `Literal` 在 FastAPI 层直接 422 —— 不走本函数体。
    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 POST /assets 一致）。
    只读端点，不开事务。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    if category is not None and category not in CATEGORIES:
        # 静默返回空数组 = 「过滤生效了且没有资产」，调用方分不出是哪种
        # ⇒ 非法值必须 400。
        raise PcsError(
            "CONFIG_ASSET_INVALID_CATEGORY",
            f"非法 category {category!r}（合法值 {', '.join(CATEGORIES)}）",
            status=400,
        )
    rows = await ConfigService(db).list_assets(category=category)
    return [AssetResponse.model_validate(r) for r in rows]


@router.post("/assets", status_code=201, response_model=AssetResponse)
async def create_asset(
    req: CreateAssetRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AssetResponse:
    """创建 config_asset（status=DRAFT）+ 首个 v1 ConfigVersion。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    async with commit_or_rollback(db):
        asset = await ConfigService(db).create_asset(
            category=req.category,
            name=req.name,
            actor=user.user_id,
            content_json=req.content_json,
        )
    return AssetResponse.model_validate(asset)


@router.post("/assets/{asset_id}/versions", status_code=201, response_model=VersionResponse)
async def create_version(
    asset_id: UUID,
    req: CreateVersionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> VersionResponse:
    """为 DRAFT/PENDING/APPROVED asset 追加新 ConfigVersion。

    PUBLISHED 资产必须走 /fork。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    if current.status == ConfigStatus.PUBLISHED.value:
        raise HTTPException(
            status_code=409, detail="PUBLISHED asset 必须用 /fork 创建新版本"
        )
    expression = req.content_json.get("expression", "")
    parameters_section = req.content_json.get("parameters_json") or {}
    formula_version = FormulaEngine.compute_version_hash(
        expression=expression,
        parameters=parameters_section,
    )
    async with commit_or_rollback(db):
        version = await ConfigService(db).create_version(
            asset,
            content_json=req.content_json,
            formula_version=formula_version,
            actor=user.user_id,
        )
    return VersionResponse.model_validate(version)


@router.post("/assets/{asset_id}/fork", status_code=201, response_model=VersionResponse)
async def fork_version(
    asset_id: UUID,
    req: ForkVersionRequest,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> VersionResponse:
    """从 PUBLISHED asset 的当前 version fork 出新 DRAFT ConfigVersion。

    非 PUBLISHED 资产禁止 fork（409）。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    if current.status != ConfigStatus.PUBLISHED.value:
        raise HTTPException(status_code=409, detail="只能 fork PUBLISHED 版本")
    src_formula_version = (
        current.content_json.get("formula_version") if current.content_json else None
    )
    async with commit_or_rollback(db):
        version = await ConfigService(db).fork_from_published(
            asset,
            change_note=req.change_note,
            formula_version=src_formula_version,
            actor=user.user_id,
            content_json=req.content_json,
        )
    return VersionResponse.model_validate(version)


@router.post("/assets/{asset_id}/submit", response_model=AssetResponse)
async def submit(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AssetResponse:
    """DRAFT → PENDING。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    sm = ConfigStateMachine(db)
    async with commit_or_rollback(db):
        try:
            await sm.transition(
                asset,
                current,
                action=ConfigTransition.SUBMIT,
                actor=user,
            )
        except InvalidTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AssetResponse.model_validate(asset)


@router.post("/assets/{asset_id}/approve", response_model=AssetResponse)
async def approve(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: ConfigDecisionRequest | None = None,
) -> AssetResponse:
    """PENDING → APPROVED（CATEGORY_2 走 record_approval 双行；其它单层）。

    brief 仅传 `role=user.primary_role` 缺 `approver_id` / `decision`；
    此处补全：approver_id=user.user_id、decision=APPROVED。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    comment = payload.comment if payload else None
    sm = ConfigStateMachine(db)
    async with commit_or_rollback(db):
        try:
            if asset.status != ConfigStatus.PENDING.value:
                raise InvalidTransitionError(f"{asset.status} → approve 不允许")
            await sm.record_approval(
                asset,
                current,
                approver_id=user.user_id,
                role=user.role,
                decision="APPROVED",
                actor=user,
                reason=comment,
                comment=comment,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AssetResponse.model_validate(asset)


@router.post("/assets/{asset_id}/reject", response_model=AssetResponse)
async def reject(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: ConfigDecisionRequest | None = None,
) -> AssetResponse:
    """PENDING → DRAFT（驳回；记录 decision=REJECTED 与意见）。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    comment = payload.comment if payload else None
    sm = ConfigStateMachine(db)
    async with commit_or_rollback(db):
        try:
            if asset.status != ConfigStatus.PENDING.value:
                raise InvalidTransitionError(f"{asset.status} → reject 不允许")
            await sm.record_approval(
                asset,
                current,
                approver_id=user.user_id,
                role=user.role,
                decision="REJECTED",
                actor=user,
                reason=comment,
                comment=comment,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AssetResponse.model_validate(asset)


@router.post("/assets/{asset_id}/publish", response_model=AssetResponse)
async def publish(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AssetResponse:
    """APPROVED → PUBLISHED。

    CATEGORY_2 公式资产必须先 unit_tests 100% pass，否则 422。
    """
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    if asset.category == "CATEGORY_2":
        formula_service = FormulaService(db)
        result = await formula_service.run_unit_tests(asset)
        if result.passed != result.total:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"公式 unit_tests 未通过 {result.passed}/{result.total}"
                ),
            )
    sm = ConfigStateMachine(db)
    async with commit_or_rollback(db):
        try:
            await sm.transition(
                asset,
                current,
                action=ConfigTransition.PUBLISH,
                actor=user,
            )
            # Sprint 3 反向传播：PUBLISH 后把依赖该版本的下游记录标 STALE
            await CIAEngine(db).propagate_from_source(
                "config_version", current.version_id
            )
        except InvalidTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AssetResponse.model_validate(asset)


@router.post("/assets/{asset_id}/obsolete", response_model=AssetResponse)
async def obsolete(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AssetResponse:
    """→ OBSOLETE。允许从 DRAFT / APPROVED / PUBLISHED 直接出局。"""
    require_roles(user, "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    current = await _load_current_version(db, asset)
    sm = ConfigStateMachine(db)
    async with commit_or_rollback(db):
        try:
            await sm.transition(
                asset,
                current,
                action=ConfigTransition.OBSOLETE,
                actor=user,
            )
        except InvalidTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AssetResponse.model_validate(asset)


@router.get("/assets/status-report", response_model=list[ConfigAssetReport])
async def asset_status_report(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ConfigAssetReport]:
    """配置资产按 category × status 分布报表（P2 Sprint 3 Task 5.1）。

    按 version 聚合（不取 latest）；按 category 字母序；空 DB 返回 ``[]``。
    ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    return await ReportService(db).config_asset_status()


@router.get("/assets/status-report/export")
async def asset_status_report_export(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamingResponse:
    """配置资产状态分布 Excel 导出（P2 Sprint 3 Task 5.3）。

    调 ``ReportService.config_asset_status()`` → 转 dict → ``ExportService.to_excel`` →
    ``StreamingResponse`` 返回 ``.xlsx``。ACL 与 status-report 同。
    """
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    report = await ReportService(db).config_asset_status()
    data = [r.model_dump() for r in report]
    headers = ["category", "draft", "pending", "approved", "published", "obsolete"]
    buf = await ExportService.to_excel(data, headers=headers, sheet_name="Config Asset Status")
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=config_asset_status.xlsx"},
    )


@router.get("/assets/{asset_id}/diff", response_model=DiffResponse)
async def diff(
    asset_id: UUID,
    v1: UUID,
    v2: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DiffResponse:
    """两版本 content_json 的 shallow diff；同时落 CONFIG_VERSION_DIFF_VIEWED 审计。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    if v1 == v2:
        raise HTTPException(status_code=400, detail="v1 和 v2 不能相同")
    async with commit_or_rollback(db):
        delta = await ConfigService(db).diff_versions(
            asset_id,
            v1,
            v2,
            actor=user.user_id,
        )
    return DiffResponse(**delta)


@router.get("/assets/{asset_id}", response_model=ConfigAssetDetailResponse)
async def get_asset_detail(
    asset_id: UUID,
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ConfigAssetDetailResponse:
    """资产详情：基础信息 + 全部版本（新→旧）+ 当前版本审批记录。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    asset = await _load_asset(db, asset_id)
    versions = (
        await db.execute(
            select(ConfigVersion)
            .where(ConfigVersion.asset_id == asset.asset_id)
            .order_by(ConfigVersion.created_at.desc(), ConfigVersion.version_code.desc())
        )
    ).scalars().all()
    current_id = next(
        (v.version_id for v in versions if v.version_code == asset.current_version),
        None,
    )
    approvals: list[ConfigApproval] = []
    if current_id is not None:
        approvals = list(
            (
                await db.execute(
                    select(ConfigApproval)
                    .where(ConfigApproval.version_id == current_id)
                    .order_by(ConfigApproval.created_at.asc())
                )
            ).scalars().all()
        )
    return ConfigAssetDetailResponse(
        asset=AssetResponse.model_validate(asset),
        versions=[VersionResponse.model_validate(v) for v in versions],
        approvals=[ConfigApprovalRecord.model_validate(a) for a in approvals],
    )


@router.get("/toe-conversion")
async def get_toe_conversion(
    fuel_type: str,
    year: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """按 fuel_type + year 查询折标煤系数（V1.4 P2-OPEN-005）。"""
    row = await ToeConversionService.query_by_fuel_year(db, fuel_type, year)
    return {
        "fuel_type": row.fuel_type,
        "toe_conversion_factor": float(row.toe_conversion_factor),
        "standard_coal_factor": float(row.standard_coal_factor),
        "effective_year": row.effective_year,
        "source": row.source,
    }


# ---------------------------------------------------------------------------
# Actor wrapper（carry-forward #3 的简化方案）
# ---------------------------------------------------------------------------

# ⚠️ **`_Actor` 是**别名**，不是第二份类**（TODO-286 + TODO-318 L1）——
# 真类型住在 **`app/services/actors.py`** ⇒ ⇒ ⇒ `services` 层标真类型时
# **不必** `services → api`（层图倒挂）⇒ ⇒ ⇒ `api → services` 合法。
# ⇒ ⇒ ⇒ **59 个** `from app.api.v1.config import _Actor` 的模块**零改动**。
_Actor = Actor


async def current_actor(
    db: Annotated[AsyncSession, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> _Actor:
    """从 Authorization: Bearer <token> 解 JWT，构造 actor；与 ACL helper 兼容。

    优先读 JWT 的 `user_id` 声明；缺省时用 uuid5(NAMESPACE_DNS, sub) 派生
    （确定性，便于测试；生产建议改由 LDAP 同步时把 user_id 写入 token）。

    F-P3-001 Sprint 3 (改动 1): role claim fail-closed.
    - production: 缺 role 或 role 不在 ALLOWED_ROLES → 拒绝 (PcsError 401/403)
    - dev/test: 缺 role → fallback DESIGNER (mock 友好); 非法 role → 拒
    切分条件 = settings.is_production. 与 JWT iss/aud (config-driven) 职责分离:
    decode_token 保证 token 层 (签名/时效/iss/aud); role 语义由本函数处理.

    ## ⚠️ P9B-4 T0-B（TODO-132）：**账号状态**也在这一层判

    登录路径在**发 token 时**拦禁用用户（`token_issuer` ⇒ 401），但**已经发出的
    token 仍然有效** ⇒ 「停用」形同虚设（禁用用户带着在手 token 仍能访问
    20+ 物流端点）。

    ⇒ **每请求**查一次 `users.status` ⇒ 停用**立即生效**。
    ⇒ 判定放在**这一层**（而不是项目守卫里）的理由：**一处判定，全局生效**
    —— 含 SYSTEM_ADMIN bypass；放守卫层则判定分裂在两处（service 层判
    status + API 层 bypass 分支也要判），将来加第三条 bypass 路径就会漏。

    ⚠️ **`db` 排在第一个参数**：`Depends` 参数若排在有默认值的参数之后，
    Python 语法不允许（除非写成 keyword-only）⇒ 顺序即调用约定。
    FastAPI 按**注解**注入，与顺序无关 ⇒ 端点侧写法不变
    （`user: Annotated[_Actor, Depends(current_actor)]`）。
    """

    if not authorization:
        raise PcsError(
            code="MISSING_BEARER",
            message="Authorization: Bearer <token>",
            status=401,
        )
    try:
        payload: dict[str, Any] = _decode_bearer(authorization)
    except _jwt.PyJWTError as e:  # pragma: no cover — _decode_bearer 已转 PcsError
        raise PcsError(code="INVALID_TOKEN", message=str(e), status=401) from e
    sub = payload.get("sub", "anonymous")
    # F-P3-001: role claim 强校验
    role = payload.get("role")
    if not role:
        # 获取 settings (延迟导入避免循环)
        from app.core.config import get_settings
        if get_settings().is_production:
            raise PcsError(
                code="MISSING_ROLE",
                message="JWT missing 'role' claim",
                status=401,
            )
        role = "DESIGNER"  # dev mode fallback (mock 友好)
    # role 白名单校验 (无论环境, 非法 role 一律拒).
    # 含项目内角色 VIEWER (per project.py:139) 和 CHECKER (per test_state_machine).
    # role-string 收敛 (2026-10-04): 历史双写 "SYSADMIN" 全量收敛为 "SYSTEM_ADMIN".
    # ⚠️ 白名单是**模块级常量**（唯一真相源）⇒ ⇒ 别的端点直接 `*ALLOWED_ROLES`
    # ⇒ ⇒ 不用再手抄第二份（抄漏 ⇒ ⇒ 合法用户 403 ⇒ ⇒ TODO-188 的根因）。
    if role not in ALLOWED_ROLES:
        raise PcsError(
            code="INVALID_ROLE",
            message=f"role {role!r} not allowed",
            status=403,
        )
    user_id_raw = payload.get("user_id")
    if user_id_raw:
        try:
            user_id = UUID(str(user_id_raw))
        except (ValueError, TypeError):
            user_id = _uuid.uuid5(_uuid.NAMESPACE_DNS, sub)
    else:
        user_id = _uuid.uuid5(_uuid.NAMESPACE_DNS, sub)

    # P9B-4 T0-B（TODO-132）：账号状态判定 ⇒ 停用**立即生效**。
    # ⚠️ **无 `users` 行 ⇒ 放行**（mock 登录不落 users 表 · ADR-0046 §③b）。
    # ⚠️ **带 `username`**（TODO-145）：按 `user_id` 查不到行时**兜底按用户名查**
    # ⇒ ⇒ ⇒ 遗留行（`user_id` ≠ 派生值）与**登录路径**结论**一致**。
    if await is_account_disabled(db, user_id=user_id, username=sub):
        raise PcsError(
            code="USER_DISABLED",
            message=f"user account is disabled: {sub}",
            status=401,
        )
    return _Actor(user_id=user_id, username=sub, role=role)



# ---------------------------------------------------------------------------
# 模板文件（CATEGORY_4 资产的可上传/版本视图；TemplateFilePage 数据源）
# ---------------------------------------------------------------------------

_TEMPLATE_EXTS = {"dotx", "xltx"}
_MAX_TEMPLATE_UPLOAD_BYTES = 20 * 1024 * 1024
_TEMPLATE_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def _templates_storage_root() -> Path:
    """模板物理文件存储根（与报告存储同父目录下的 templates/）。"""
    from app.core.config import get_settings

    return Path(get_settings().report_storage_dir).resolve().parent / "templates"


def _template_file_size(path_str: str) -> int:
    try:
        return Path(path_str).stat().st_size
    except OSError:
        return 0


def _extract_template_text(data: bytes) -> str:
    """从 .dotx/.xltx（zip+XML）提取可读文本；非 zip 时按纯文本回退。"""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            parts: list[str] = []
            for name in zf.namelist():
                if name.endswith((".xml", ".rels")):
                    raw = zf.read(name).decode("utf-8", errors="ignore")
                    parts.append(re.sub(r"<[^>]+>", "", raw))
            if parts:
                return "\n".join(parts)
    except zipfile.BadZipFile:
        pass
    return data.decode("utf-8", errors="ignore")


def _parse_template_placeholders(data: bytes) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for match in _TEMPLATE_PLACEHOLDER_RE.finditer(_extract_template_text(data)):
        token = "{{" + match.group(1) + "}}"
        if token not in seen:
            seen.add(token)
            out.append(token)
    return out


def _template_file_item(rows: list[TemplateFile]) -> TemplateFileItem:
    ordered = sorted(rows, key=lambda r: (r.template_version_seq or 0, str(r.template_id)))
    latest = ordered[-1]
    ext = (latest.file_type or Path(latest.name).suffix.lstrip(".")).lower()
    if ext not in _TEMPLATE_EXTS:
        ext = "dotx"
    placeholders = list((latest.placeholders_json or {}).get("vars") or [])
    versions = [
        TemplateVersionItem(
            version=row.version,
            uploaded_by=str(row.created_by) if row.created_by else "system",
            uploaded_at=row.created_at,
            size_bytes=_template_file_size(row.file_path),
        )
        for row in reversed(ordered)
    ]
    return TemplateFileItem(
        template_id=ordered[0].asset_id or ordered[0].template_id,
        name=latest.name,
        ext=ext,  # type: ignore[arg-type]
        size_bytes=_template_file_size(latest.file_path),
        placeholders=placeholders,
        known_fields=sorted(KNOWN_PLACEHOLDERS),
        versions=versions,
    )


@router.get("/templates", response_model=list[TemplateFileItem])
async def list_templates(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[TemplateFileItem]:
    """列出模板文件（按所属配置资产/模板分组，最新版本在前）。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    rows = (
        await db.execute(
            select(TemplateFile).order_by(
                TemplateFile.template_version_seq.asc(), TemplateFile.created_at.asc()
            )
        )
    ).scalars().all()
    groups: dict[UUID, list[TemplateFile]] = {}
    for row in rows:
        key = row.asset_id or row.template_id
        groups.setdefault(key, []).append(row)
    return [
        _template_file_item(group)
        for group in sorted(groups.values(), key=lambda g: g[-1].name)
    ]


@router.post("/templates/upload", status_code=201, response_model=TemplateFileItem)
async def upload_template(
    user: Annotated[_Actor, Depends(current_actor)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    file_name: str | None = Form(None),
) -> TemplateFileItem:
    """上传 .dotx/.xltx 模板：落盘、解析占位符、同模板追加版本。"""
    require_roles(user, "DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN")
    raw_name = (file_name or file.filename or "").replace("\\", "/").split("/")[-1].strip()
    ext = Path(raw_name).suffix.lower().lstrip(".")
    if ext not in _TEMPLATE_EXTS:
        raise PcsError(
            "TEMPLATE_INVALID_EXTENSION",
            "仅支持 .dotx / .xltx 模板文件",
            status=422,
        )
    data = await file.read()
    if not data:
        raise PcsError("TEMPLATE_EMPTY_FILE", "模板文件为空", status=422)
    if len(data) > _MAX_TEMPLATE_UPLOAD_BYTES:
        raise PcsError(
            "TEMPLATE_TOO_LARGE", "模板文件超过 20 MB 上限", status=413
        )

    placeholders = _parse_template_placeholders(data)
    async with commit_or_rollback(db):
        asset = (
            await db.execute(
                select(ConfigAsset)
                .where(
                    ConfigAsset.category == "CATEGORY_4",
                    ConfigAsset.name == raw_name,
                )
                .order_by(ConfigAsset.created_at.asc())
            )
        ).scalars().first()
        if asset is None:
            asset = await ConfigService(db).create_asset(
                category="CATEGORY_4",
                name=raw_name,
                actor=user.user_id,
                content_json={
                    "file_name": raw_name,
                    "ext": ext,
                    "placeholders": placeholders,
                },
            )
        existing_rows = (
            await db.execute(
                select(TemplateFile).where(TemplateFile.asset_id == asset.asset_id)
            )
        ).scalars().all()
        next_index = len(existing_rows) + 1
        tpl = await TemplateService(db, _templates_storage_root()).upload(
            asset_id=asset.asset_id,
            file_bytes=data,
            file_name=raw_name,
            file_type=ext,
        )
        tpl.version = f"v{next_index}"
        tpl.placeholders_json = {"vars": placeholders}
        tpl.created_by = user.user_id
        tpl.created_at = datetime.now(UTC)
        await db.flush()
        rows = (
            await db.execute(
                select(TemplateFile).where(TemplateFile.asset_id == asset.asset_id)
            )
        ).scalars().all()
        item = _template_file_item(list(rows))
    return item

__all__ = ["ALLOWED_ROLES", "current_actor", "router", "require_roles"]