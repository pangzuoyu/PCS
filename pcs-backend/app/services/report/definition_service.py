"""报表定义管理（REPORT_BUILDER 的定义侧，Phase 2 b2/b3）。

**写入时校验、而不是执行时校验**：数据源与字段在 `POST/PUT` 就对着
`datasource_registry` 核一遍。放到执行时才核，用户已经填完整张报表、
配好了 JOIN、设完了条件，最后一步才告诉他字段名写错了 —— 那是几分钟的
工作作废。

## 可见性（SPEC §3.2.2(6)）

| 状态 | 谁能看/用 |
|---|---|
| DRAFT | **仅创建人** |
| PUBLISHED | 按 `shared_with`：`ALL_USERS` 全员 / `CREATOR_ONLY` 仅创建人 |
| OBSOLETE | 同 PUBLISHED（历史查询用），但不在默认列表里 |

对「无权访问」一律 **404 而非 403**：403 等于确认了这个 ID 存在。

## 三处裁决（SPEC 未明说，按最小可辩护方案定）

1. **`shared_with` 只实现两个取值。** SPEC 写「全部用户/指定角色/仅创建人」，
   但表里只有 `shared_with: String(20)` 一列，**没有角色清单列** —— 「指定
   角色」在当前 schema 下无法表达。收到该取值直接 400，**不静默降级成
   ALL_USERS**：可见范围静默放大是权限事故，不是体验问题。
2. **改已发布定义 = 原地版本 +1 且状态退回 DRAFT。** SPEC 说「已发布定义
   修改时自动创建新版本」。若只 +1 而保持 PUBLISHED，等于绕过了审批 ——
   谁都能改一下就生效。退回 DRAFT 让新版本重新过审批线。
   代价：没有保留旧版本内容的历史表；需要时再加。
3. **改草稿不动版本号。** 草稿没过审批线，「第几稿」对审批者无意义。
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.acl import REVIEW_ROLES
from app.core.config import get_settings
from app.core.enums import NotificationKind
from app.core.limits import MAX_ROWS_CEILING  # noqa: F401  —— 再导出（旧路径兼容，见 :111）
from app.models.project import UserProject
from app.models.report import ReportDefinition
from app.schemas.notification import NotificationDetail, NotificationPayload
from app.services.exceptions import PcsError
from app.services.notifications.notify import notify
from app.services.report.datasource_registry import (
    DATASOURCES,
    source_supports_project_scope,
)
from app.services.user_project_service import require_project_access_or_404

# 状态集 —— SPEC §3.2.2(2) 的 `Status enum 草稿/已发布/已作废`。
#
# ⚠️ 计划文件写的是「5 态流转测试通过」，但 SPEC 只有 3 态，流程图里
# 「发布审批」是**动作**不是状态，也没有驳回态。以 SPEC 为准实现 3 态；
# 将来真要 5 态（多一个「待审批/驳回」），是**加状态**而不是改这里。
DEFINITION_STATUSES = frozenset({"DRAFT", "PUBLISHED", "OBSOLETE"})

# 见模块 docstring 裁决 1
SUPPORTED_SHARED_WITH = frozenset({"ALL_USERS", "CREATOR_ONLY"})

@dataclass(frozen=True)
class RejectOutcome:
    """`reject()` 的返回值 —— API 层据此组装响应 + 提交后推送通知。

    ⚠️ **刻意不返回 ORM 对象给 API 直接序列化**（同 `SignStepOutcome` 的理由）：
    响应模型显式声明 ⇒ ⇒ ORM 上多一列就会自动多一字段
    ⇒ ⇒ ⇒ 那是「零裸字段约束」要防的事。

    ⚠️ `pending_notifications` 由**调用方**在 commit **之后**推送
    ⇒ ⇒ ⇒ 提交前推送 ⇒ ⇒ ⇒ 用户收到一条会被回滚的通知（phantom）。
    """

    row: ReportDefinition
    pending_notifications: list[NotificationPayload]

#: **作废「已发布」定义**所需的角色（2026-11-19 · TODO-190 人裁决）。
#:
#: ⚠️ **为什么在 service 层而不在端点层**：端点原来对 `obsolete` 一律
#: `require_roles(PUBLISH_ROLES)` ⇒ ⇒ **创建人（哪怕只是 DESIGNER）连自己的
#: 草稿都删不掉** ⇒ ⇒ 与「DRAFT 保留创建人自救通道」**直接冲突**
#: ⇒ ⇒ ⇒ 角色闸必须**按状态分档** ⇒ ⇒ ⇒ 只有 service 层知道状态。
#:
#: ⚠️ **2026-11-23（P10-I · T1 · hermes A-3）**：这份清单此前**写了两遍**
#: —— 端点层 `report_builder.py::PUBLISH_ROLES`（tuple）+ 这里（frozenset）
#: ⇒ ⇒ 同一组角色、两个副本、两个名字 ⇒ ⇒ 改一处忘了另一处**没有任何测试会发现**
#: ⇒ ⇒ 现在**唯一一份**在 `app.core.acl::REVIEW_ROLES`
#: （core 是 api 与 service **都能** import 的那一层 ⇒ ⇒ 层规则：service 不 import api）
#: ⇒ ⇒ ⇒ 本文件**不再**留 `OBSOLETE_ROLES` 这个别名 ⇒ ⇒ 一个名字、一处定义。

# ⚠️ **这是实现上限，不是 SPEC 要求**（用户 2026-10-14 裁决）。
#
# SPEC 只规定默认值 10000，**没有**规定上限。原先这里是 100_000，
# 而 `query_engine.assemble` 的 `batch_size` 默认 10000 且超限硬抛
# `REPORT_JOIN_TOO_LARGE` —— 两处分家，差集（10001..100000）里的定义
# 保存时校验通过、执行时确定性 400。那是「保存成功、执行时才炸」。
#
# 为什么是实现上限：ADR-P8-004 实测 10k 行 PDF = 9.6 秒 ⇒ 10 万行 = 96 秒，
# 而 SPEC 复杂报表预算是 15 秒。XLSX 快 40 倍（10 万行 ≈ 2.3 秒）在预算内，
# 所以「按输出格式定不同上限」是合理的未来形态 —— 但那是 P9 的范围，
# P8 不做。当前只有一个上限，如实声明。
#
# ⚠️ `assemble` 的 `batch_size` 语义上**是「分批大小」而不是「上限」**
# ——超了本该分批处理而不是抛错。两者被写成了同一个参数。
# 补齐真分批（内存边界、跨批状态、进度上报）是独立工作量，不在 P8。
# 有测试钉住两者相等，见 `test_every_advertised_max_rows_ceiling_equals_the_engine_limit`。
#: ⚠️ `MAX_ROWS_CEILING` 的**真相源**在 `app/core/limits.py`（批 A3-2 · T2-a）
#: ⇒ ⇒ ⇒ 契约层（`app/schemas/report_builder.py`）不必再引**服务层** ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ `schemas → services` 归零 ⇒ ⇒ ⇒ 本模块再导出它 ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ 旧路径 `definition_service.MAX_ROWS_CEILING` 仍然可用。
DEFAULT_VERSION = "0.1.0"


def bump_patch(version: str) -> str:
    """修订位 +1，带进位：`0.1.9 → 0.2.0`。

    解析不了就退回 `0.1.1` 而不是抛错：版本号是**展示与审计**用的，
    为了它拒绝一次编辑是本末倒置（但静默保持原值也不行，那会让「改了
    却没有新版本」看不出来）。
    """
    parts = version.split(".")
    try:
        major, minor, patch = (int(p) for p in parts[:3])
    except (ValueError, TypeError):
        return "0.1.1"
    patch += 1
    if patch >= 10:
        patch, minor = 0, minor + 1
    return f"{major}.{minor}.{patch}"


def _assert_primary_source_project_scopable(
    definition_json: dict[str, Any], project_id: uuid.UUID | None
) -> None:
    """**公司级模板**（`project_id IS NULL`）⇒ ⇒ 主数据源必须**支持按项目隔离**。

    ⚠️ **为什么要在建定义时拦**（2026-11-25 · plan-eng-review + hermes 第三方审查）：
    `DATALINEAGE` / `SUPPLIERS` / `CONFIG_ASSETS` 这 3 张表**没有 `project_id`
    列** ⇒ ⇒ 执行引擎的 `_project_field()` 对它们抛错 ⇒ ⇒ ⇒ 而那个错
    **与「公司级模板没选项目」是同一个错误码** ⇒ ⇒ ⇒ **文案是假的**；且它
    发生在 **worker 里**（202 之后）⇒ ⇒ ⇒ 被 ARQ **重试 3 次** ⇒ ⇒ ⇒
    最终 FAILED ⇒ ⇒ ⇒ 用户看到「提交成功 → 神秘失败」⇒ ⇒ ⇒ **正是这批
    要消灭的 UX 原封不动回来了**。

    ⚠️ **为什么必须现在拦**：报表定义编辑器的默认 `projectId: null`
    ⇒ ⇒ ⇒ 不在建的时候拦 ⇒ ⇒ 就是**默认路径在批量生产死路**。

    ⚠️ **错误码不复用 `REPORT_PROJECT_SCOPE_REQUIRED`**：那个码表示
    「公司级模板没选项目」⇒ ⇒ ⇒ 复用 ⇒ ⇒ ⇒ 用户看到「请选一个项目」，
    而他**选了也没用**（这个源压根不支持按项目隔离）⇒ ⇒ ⇒ 必须**可区分**。
    """
    if project_id is not None:
        return  # 项目级模板 ⇒ scope 就是它 ⇒ 不存在「按项目隔离」的问题
    sources = [
        s.get("source") if isinstance(s, dict) else s
        for s in (definition_json.get("DataSources") or [])
    ]
    primary = sources[0] if sources else None
    if primary is None:
        return  # 未知源 / 没源 ⇒ 由 validate_definition_json 报它自己的码
    if source_supports_project_scope(primary):
        return
    raise PcsError(
        f"数据源 {primary} 没有 project_id 列，无法按项目隔离执行；"
        "公司级模板（未绑定项目）不能用它作主数据源 —— "
        "否则选了项目也跑不了（且错误信息会与「没选项目」混淆）。",
        code="REPORT_DATASOURCE_NOT_PROJECT_SCOPED", status=400,
    )


def validate_definition_json(payload: dict[str, Any]) -> None:
    """按注册表核对数据源与字段；不合法抛 `PcsError`（400）。

    两条不同的错误码，因为处置不同：
    - `REPORT_DATASOURCE_UNKNOWN`：源本身不存在 → 定义得重写
    - `REPORT_FIELD_UNKNOWN`：源存在但字段不属于它 → 通常是源选错了
    """
    if not isinstance(payload, dict):
        raise PcsError("定义内容必须是对象", code="REPORT_DEFINITION_INVALID", status=400)

    sources: list[str] = []
    for entry in payload.get("DataSources") or []:
        key = entry.get("source") if isinstance(entry, dict) else entry
        if key not in DATASOURCES:
            raise PcsError(
                f"未知数据源：{key!r}。可用：{', '.join(sorted(DATASOURCES))}",
                code="REPORT_DATASOURCE_UNKNOWN", status=400,
            )
        sources.append(key)
    if not sources:
        raise PcsError("至少要选一个数据源", code="REPORT_DEFINITION_INVALID", status=400)

    # 分级核对（ADR-0028）。只有 HEAT_RESULTS 参与，其他源不受影响。
    from app.services.report.detail_level import validate_definition

    validate_definition(payload)

    for sel in payload.get("SelectedFields") or []:
        src = sel.get("source")
        field = sel.get("field")
        # 字段必须属于它声明的那个源：跨源字段名在注册表里常常都是合法的
        # （多个源都有 tag_number），拼错源时查询会**静默返回全 NULL 列**
        # 而不是报错 —— 所以这里必须逐条核对「字段属于这个源」。
        if src not in DATASOURCES or field not in DATASOURCES[src].fields:
            raise PcsError(
                f"字段 {src}.{field} 不在数据源注册表中",
                code="REPORT_FIELD_UNKNOWN", status=400,
            )


def align_with_columns(definition_json: dict[str, Any], *, max_rows: int,
                       output_format: str) -> dict[str, Any]:
    """把定义体里与 ORM 列重复的两个键，对齐到列的值。

    `MaxRows` / `OutputFormat` 在 SPEC §3.2.2(2) 里属于定义体，但**权威副本
    是 ORM 列**（可索引、执行时直接读、不用解 JSON）。两个副本各自可写时
    必然漂移 —— 第一版就这样：列存了 250、定义体还是默认 10000，
    **两个值都合法、两个都不报错**，等到执行时按哪个取全看实现心情。

    所以写入时以列为准覆盖定义体，返回新对象（不改入参）。
    """
    out = dict(definition_json)
    out["MaxRows"] = max_rows
    out["OutputFormat"] = output_format
    return out


def _to_dict(row: ReportDefinition) -> dict[str, Any]:
    return {
        "def_id": row.def_id,
        "project_id": row.project_id,
        "name": row.name,
        "category": row.category,
        "description": row.description,
        "definition_json": row.definition_json,
        "output_format": row.output_format,
        "max_rows": row.max_rows,
        "version": row.version,
        "status": row.status,
        "shared_with": row.shared_with,
        "created_by": row.created_by,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def project_member_exists(user_id: uuid.UUID):
    """「我在这个项目里有授权」—— **共享 helper**（hermes A-2 · P10-I · T1）。

    ⚠️ **为什么抽出来**：这段 EXISTS 此前**内联**在 `visible_clause` 里
    ⇒ ⇒ 「待我审核」队列（`pending_review`）要用**同一口径**
    ⇒ ⇒ 抄两份 ⇒ ⇒ 抄歪了 ⇒ ⇒ 「队列里出现了我没授权的项目」
    ⇒ ⇒ ⇒ 那是**跨项目读** ⇒ ⇒ ⇒ 所以只留**一份**。

    ⚠️ 口径必须与 `UserProjectService.check_user_project_access` **一致**
    ⇒ ⇒ 即 `user_projects` 有行 **且 `revoked_at IS NULL`**。
    """
    return (
        select(UserProject.id)
        .where(
            UserProject.user_id == user_id,
            UserProject.project_id == ReportDefinition.project_id,
            UserProject.revoked_at.is_(None),
        )
        .exists()
    )


def visible_clause(user_id: uuid.UUID, actor_roles: Sequence[str] | None = None):
    """SQL 侧的可见性过滤 —— **唯一一份**规则（列表与详情共用）。

    ⚠️ **列表和详情必须用同一个规则**：列表过滤掉、详情却能按 ID 取到，
    等于没有过滤。⇒ ⇒ 规则写在这里，两处**共用这一份**
    ⇒ ⇒ （此前详情走的是另一份 Python 规则 `_can_see` ⇒ ⇒ **两份会漂**
    ⇒ ⇒ 现已合并 ⇒ ⇒ `_can_see` 删掉。）

    ## 规则（2026-11-19 人裁决 · TODO-192 #5 / #10 合并）

    | 条件 | 可见 |
    |---|---|
    | `created_by == 我` | ✓（自己的定义 —— 草稿 / 已发布 / 仅创建人） |
    | `PUBLISHED` ∧ `shared_with == ALL_USERS` ∧ `project_id IS NULL`
      | ✓（**公司级模板**，全公司可见） |
    | `PUBLISHED` ∧ `shared_with == ALL_USERS` ∧ `project_id IS NOT NULL`
      ∧ **我在该项目有授权** | ✓（**项目级模板**，项目内有授权者可见） |
    | 其余 | ✗ |

    ⚠️⚠️ **`shared_with` 现在两种 scope 都生效**（2026-11-19 · TODO-192 #5）：

    - 此前**项目级**那一档**不看 `shared_with`** ⇒ ⇒ `CREATOR_ONLY` 被
      **静默忽略** ⇒ ⇒ 「已发布 + CREATOR_ONLY」的项目级定义**项目内人人可见**
      ⇒ ⇒ **字段与实现不符**（模块 docstring 写的语义是
      「PUBLISHED 按 `shared_with`：`ALL_USERS` 全员 / `CREATOR_ONLY` 仅创建人」
      ⇒ ⇒ 实现偏离了它自己声明的契约）。
    - ⇒ ⇒ 现在 `shared_with == ALL_USERS` 是**两条发布档的公共前提**
      ⇒ ⇒ `CREATOR_ONLY`（公司级 / 项目级都一样）⇒ ⇒ **只有创建人看得见**。
    - ⚠️ 「仅创建人可见」在 `CREATOR_ONLY` 下**与 scope 无关** ⇒ ⇒
      项目级的 `CREATOR_ONLY` 也不需要查 `user_projects` ⇒ ⇒ 少一次 EXISTS。

    ⚠️⚠️ **SYSTEM_ADMIN 全局 bypass**（2026-11-19 · TODO-192 #10 人裁决）：

    - 此前 `visible_clause` **没有** admin 分支 ⇒ ⇒ 而
      `require_project_access_or_404` **有** ⇒ ⇒ 两处口径不一致
      ⇒ ⇒ 症状是「admin 能 publish 一条定义，却 GET 不到它」
      （publish 走 `db.get` + 自己的授权判定；GET 走 `visible_clause`）
      ⇒ ⇒ ⇒ 现在 admin **看得见全部**（含别人的**草稿**）。
    - ⚠️ 与 `require_project_access_or_404` 的 bypass **同口径**
      （同一个谓词：`"SYSTEM_ADMIN" in actor_roles`）⇒ ⇒ 两处不会漂。
    - ⚠️ 恒真表达式用 `def_id IS NOT NULL`（主键 ⇒ 恒真）⇒ ⇒
      仍是**纯 SQL 表达式**（不引入 Python 侧分支 ⇒ 不会漏掉
      `.where(...)` 的任何一处）。

    ⚠️ **「我在该项目有授权」的口径**必须与
    `UserProjectService.check_user_project_access` **一致**
    ⇒ ⇒ 即 `user_projects` 有行 **且 `revoked_at IS NULL`**
    ⇒ ⇒ ⇒ 这里用 EXISTS 子查询（⇒ ⇒ 不需要 await ⇒ ⇒ 仍是**纯 SQL 表达式**）。
    """
    project_member = project_member_exists(user_id)
    # ⚠️ SYSTEM_ADMIN 全局 bypass（与项目守卫同口径）⇒ ⇒ 恒真。
    if actor_roles and "SYSTEM_ADMIN" in actor_roles:
        return ReportDefinition.def_id.is_not(None)
    return (
        (ReportDefinition.created_by == user_id)
        | (
            (ReportDefinition.status == "PUBLISHED")
            & (ReportDefinition.shared_with == "ALL_USERS")
            & (
                (ReportDefinition.project_id.is_(None))
                | (
                    ReportDefinition.project_id.is_not(None)
                    & project_member
                )
            )
        )
    )


class DefinitionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, *, user_id: uuid.UUID, name: str, category: str,
                     description: str, output_format: str,
                     definition_json: dict[str, Any], shared_with: str,
                     project_id: uuid.UUID | None = None,
                     max_rows: int = 10000,
                     actor_roles: Sequence[str] | None = None) -> ReportDefinition:
        # ⚠️ **project_id 非空 ⇒ ⇒ 执行者对该项目必须有授权**（P10-F · TODO-174）
        # ⇒ ⇒ 缺陷：`project_id` 是**客户端可填**的 ⇒ ⇒ 此前任何人都能把定义
        # ⇒ ⇒ 挂到**别人项目**上 ⇒ ⇒ 执行时 scope 就是那个项目 ⇒ ⇒
        # ⇒ ⇒ **跨项目读**（三步链路的第 ① 步 ⇒ ⇒ 这里堵住）。
        # ⇒ ⇒ 无权 ⇒ ⇒ **404**（与「不存在」同形 ⇒ ⇒ 不泄露项目存在性）。
        if project_id is not None:
            await require_project_access_or_404(
                self.db, user_id=user_id, project_id=project_id,
                actor_roles=actor_roles,
            )
        if shared_with not in SUPPORTED_SHARED_WITH:
            raise PcsError(
                f"shared_with 只支持 {sorted(SUPPORTED_SHARED_WITH)}。"
                "「指定角色」需要角色清单列，当前 schema 没有 —— "
                "静默降级成 ALL_USERS 会把可见范围放大成事故，故拒绝。",
                code="REPORT_DEFINITION_INVALID", status=400,
            )
        validate_definition_json(definition_json)
        _assert_primary_source_project_scopable(definition_json, project_id)
        await self._check_demo_limit()
        await self._reject_duplicate(project_id, name, exclude=None)
        definition_json = align_with_columns(
            definition_json, max_rows=max_rows, output_format=output_format)

        row = ReportDefinition(
            project_id=project_id, name=name, category=category,
            description=description, definition_json=definition_json,
            output_format=output_format, max_rows=max_rows,
            version=DEFAULT_VERSION, status="DRAFT", shared_with=shared_with,
            created_by=user_id,
        )
        self.db.add(row)
        await self.db.flush()
        return row

    async def get(self, *, def_id: uuid.UUID, user_id: uuid.UUID,
                  actor_roles: Sequence[str] | None = None) -> ReportDefinition:
        """按 id 取定义 —— **可见性判定与列表共用同一份规则**（`visible_clause`）。

        ⚠️ 此前这里是 `db.get` + 另一份 Python 规则（`_can_see`）⇒ ⇒
        ⇒ **两份规则会漂** ⇒ ⇒ 「列表过滤掉、详情却能按 ID 取到」就等于没过滤
        ⇒ ⇒ ⇒ 现已合并成**一份**。

        ⚠️ **`actor_roles` 要传进来**（2026-11-19 · TODO-192 #10）⇒ ⇒
        SYSTEM_ADMIN 的全局 bypass 在**可见性**这一侧也生效
        ⇒ ⇒ 否则 admin「能 publish 却 GET 不到」。
        """
        row = (
            await self.db.execute(
                select(ReportDefinition)
                .where(ReportDefinition.def_id == def_id)
                .where(visible_clause(user_id, actor_roles))
            )
        ).scalar_one_or_none()
        if row is None:
            raise PcsError(f"报表定义不存在：{def_id}",
                           code="REPORT_DEFINITION_NOT_FOUND", status=404)
        return row

    async def list(self, *, user_id: uuid.UUID,
                   project_id: uuid.UUID | None = None,
                   status: str | None = None,
                   actor_roles: Sequence[str] | None = None) -> list[ReportDefinition]:
        """列出当前用户可见的定义。

        `status` 是**收窄**，不是「过滤条件」（评审 #27，2026-10-18）：
        它被加在「OBSOLETE 不进列表」**之后**，所以 `status=OBSOLETE`
        得到的是**空列表**，而不是把已作废的定义翻出来。

        顺序不能反。反了就等于给了任何已认证用户一个枚举全库已作废
        定义的入口 —— 而它们退出日常视野是**可见性裁决**（仍可按 ID
        取到，供审计追溯），不是用户可以随手筛回来的。
        """
        stmt = select(ReportDefinition).where(visible_clause(user_id, actor_roles))
        if project_id is not None:
            stmt = stmt.where(ReportDefinition.project_id == project_id)
        # 已作废的不进默认列表（还能按 ID 取到，供审计追溯）
        stmt = stmt.where(ReportDefinition.status != "OBSOLETE")
        if status is not None:
            stmt = stmt.where(ReportDefinition.status == status)
        return list((await self.db.execute(stmt.order_by(
            ReportDefinition.created_at.desc()))).scalars())

    async def pending_review(self, *, user_id: uuid.UUID,
                             actor_roles: Sequence[str] | None = None) -> list[ReportDefinition]:
        """「待我审核」队列 —— **只读视图**（2026-11-23 · P10-I · T1 · TODO-197）。

        ## 口径（人裁 2026-11-23 · 约束 2）

        | 草稿类型 | 我可见 | 条件 |
        |---|---|---|
        | 公司级（`project_id IS NULL`）| ✔ | `REVIEWER+` |
        | 项目级 | ✔ | `REVIEWER+` ∧ 我在该项目有 `user_projects` 授权 |
        | 项目级 · 我无授权 | ✘ | ——（即使我是 `REVIEWER`）|
        | `created_by == 我` | ✘ | ——（自审禁止 ⇒ 与 `publish()` 的 **403** 一致）|
        | `shared_with == CREATOR_ONLY` | ✘ | ——（它**没有「发布」这个动作**）|

        ## ⚠️ **为什么这份口径不能复用 `visible_clause`**

        `visible_clause` 答的是「**这条定义我能看吗**」⇒ ⇒ 它给的是
        「自己的 + 已发布的」⇒ ⇒ **审核者在列表页看不见别人的草稿**
        ⇒ ⇒ 所以队列必须**另写一份**口径（这正是「人裁约束 2」的由来）。

        ⇒ ⇒ 但**复用不了**还有第二个原因（更硬）：
        `visible_clause` 对 **SYSTEM_ADMIN 是全局 bypass**
        ⇒ ⇒ 用它 ⇒ ⇒ admin 会把**别人的 `CREATOR_ONLY` 草稿**也列进来
        ⇒ ⇒ ⇒ 队列必须**自己**写 SQL 口径。

        ⚠️ **为什么「自己的草稿」也不出现**（A-4）：`publish()` 禁自审（403）
        ⇒ ⇒ 队列里出现「自己创建、点发布必失败」的行 ⇒ ⇒ **点了必失败的按钮**
        ⇒ ⇒ ⇒ SYSTEM_ADMIN 也一样排除自己的草稿。

        ⚠️ **为什么 `CREATOR_ONLY` 也不出现**（人裁 ①）：
        `CREATOR_ONLY` 的含义是「**不给别人看**」⇒ ⇒ 发布出来**也没别人看得见**
        ⇒ ⇒ 它**没有「发布」这个动作**⇒ ⇒ 与 `publish()` 的补判**同一判据**
        ⇒ ⇒ ⇒ UI 与 API 同口径（只做 UI 那层 ⇒ 洞仍在）。
        """
        # ⚠️ **角色闸在 service 层**（不是端点）：队列的过滤是「**谁能审**」
        # ⇒ ⇒ 端点漏调角色闸 ⇒ ⇒ 就会把别人的草稿**列给非审核角色**
        # ⇒ ⇒ ⇒ 所以闸门与过滤**同处一地** ⇒ ⇒ 漏不掉。
        # ⚠️ **端点因此不再调 `require_roles`** ⇒ ⇒ 同一条件**只有一个错误码**
        # （否则 HTTPException 的 `HTTP_403` 与这里的 `REPORT_DEFINITION_ROLE_REQUIRED`
        # ⇒ ⇒ 前端按 code 分流时得处理两个 ⇒ ⇒ 那是口径分裂）。
        if not set(actor_roles or ()).intersection(REVIEW_ROLES):
            raise PcsError(
                f"查看待审队列需要审核角色（{sorted(REVIEW_ROLES)}）",
                code="REPORT_DEFINITION_ROLE_REQUIRED", status=403,
            )
        stmt = (
            select(ReportDefinition)
            .where(ReportDefinition.status == "DRAFT")
            # ⚠️ `CREATOR_ONLY` 不进队列（理由见 docstring）
            .where(ReportDefinition.shared_with != "CREATOR_ONLY")
            # ⚠️⚠️ **被打回的草稿不进队列**（2026-11-24 · P10-J · T2 · TODO-197b）
            # ⇒ ⇒ ⇒ 「待审」（没被打回）与「待改」（被打回）是**两个态**
            # ⇒ ⇒ ⇒ 审核者刚打完回 ⇒ ⇒ 它若还在队列里 ⇒ ⇒ 就是「点了必失败」
            # ⇒ ⇒ ⇒ ⇒ ⇒ 等创建人改稿（`update()` 清标记）⇒ ⇒ ⇒ 它自动回来
            .where(ReportDefinition.rejected_at.is_(None))
            # ⚠️ **自己的草稿不进队列**（自审禁止 ⇒ 点了必失败）
            .where(or_(
                ReportDefinition.created_by.is_(None),
                ReportDefinition.created_by != user_id,
            ))
            # ⚠️ 项目级 ⇒ ⇒ 我在该项目有授权；公司级 ⇒ ⇒ 无需授权
            .where(or_(
                ReportDefinition.project_id.is_(None),
                project_member_exists(user_id),
            ))
        )
        return list((await self.db.execute(stmt.order_by(
            ReportDefinition.created_at.desc()))).scalars())

    async def update(self, *, def_id: uuid.UUID, user_id: uuid.UUID,
                     name: str, category: str, description: str,
                     output_format: str, definition_json: dict[str, Any],
                     shared_with: str, max_rows: int = 10000,
                     project_id: uuid.UUID | None = None,
                     actor_roles: Sequence[str] | None = None) -> ReportDefinition:
        """改定义（**只有创建人能改** · 改完回到 DRAFT）。

        ⚠️⚠️ **2026-11-18 · ce-code-review（TODO-192 #2 · P1）**：
        `create()` 有 `require_project_access_or_404`（新建时不能挂到别人项目），
        **`update()` 此前没有** ⇒ ⇒ 创建人可以把自己的定义**改挂到**
        ⇒ ⇒ **自己没有授权的项目** ⇒ ⇒ 执行时 scope 就是那个项目
        ⇒ ⇒ ⇒ **跨项目读**（与 create 堵掉的是**同一条链**的两端）。

        ⇒ ⇒ ⇒ 这里补上**与 create 同款**的判定（无权 ⇒ ⇒ **404**，与
        「不存在」同形 ⇒ ⇒ 不泄露项目存在性）⇒ ⇒ ⇒ **两条路径口径必须一致**
        ⇒ ⇒ ⇒ 「一个查一个不查」= 洞。

        ⚠️ **口径待人裁**：`project_id` 从「有项目」改成**公司级**（`None`）
        算不算「放宽作用域」？⇒ ⇒ 本批**只挡「改挂到无授权项目」**
        ⇒ ⇒ 那一条另登记（`TODOS.md` TODO-192 的「未解决的问题」）。
        """
        row = await self.get(def_id=def_id, user_id=user_id, actor_roles=actor_roles)
        if row.created_by != user_id:
            # 非创建人改 PUBLISHED 的定义 = 绕过审批（见模块 docstring 裁决 2）
            raise PcsError(f"报表定义不存在：{def_id}",
                           code="REPORT_DEFINITION_NOT_FOUND", status=404)
        # ⚠️ **与 `create()` 对称**：改挂到哪个项目 ⇒ ⇒ 就要对那个项目有授权。
        if project_id is not None:
            await require_project_access_or_404(
                self.db, user_id=user_id, project_id=project_id,
                actor_roles=actor_roles,
            )
        if shared_with not in SUPPORTED_SHARED_WITH:
            raise PcsError(
                f"shared_with 只支持 {sorted(SUPPORTED_SHARED_WITH)}",
                code="REPORT_DEFINITION_INVALID", status=400,
            )
        validate_definition_json(definition_json)
        _assert_primary_source_project_scopable(definition_json, project_id)
        await self._reject_duplicate(project_id, name, exclude=def_id)
        definition_json = align_with_columns(
            definition_json, max_rows=max_rows, output_format=output_format)

        was_published = row.status == "PUBLISHED"
        row.project_id = project_id
        row.name = name
        row.category = category
        row.description = description
        row.definition_json = definition_json
        row.output_format = output_format
        row.max_rows = max_rows
        row.shared_with = shared_with
        # ⚠️⚠️ **改稿 ⇒ ⇒ 清掉「被退回」标记**（2026-11-24 · P10-J · T2 · TODO-197b）
        # ⇒ ⇒ ⇒ 人裁 ③ = 「能改，改完再交审」⇒ ⇒ ⇒ 打回的理由针对的是**上一版**
        # ⇒ ⇒ ⇒ 创建人一改 ⇒ ⇒ ⇒ 标记就该消失 ⇒ ⇒ ⇒ 否则改完了还一直显示「被退回」
        # ⇒ ⇒ ⇒ ⇒ ⇒ 而且它会**一直不在审核队列里**（队列排除 `rejected_at IS NOT NULL`）
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **永远没人审** ⇒ ⇒ ⇒ 这条草稿就废了。
        row.rejected_at = None
        row.rejected_by = None
        row.reject_reason = None
        if was_published:
            row.version = bump_patch(row.version)
            row.status = "DRAFT"
        await self.db.flush()
        # ⚠️ 必须显式 refresh。UPDATE flush 之后，服务端生成的列
        # （`updated_at` = onupdate=func.now()）被 SQLAlchemy 标记为 expired，
        # 不 refresh 的话，调用方读 row.updated_at 就是一次隐式 SELECT
        # 落在同步上下文里 → MissingGreenlet → 500。
        #
        # ⚠️ **不是 `expire_on_flush` 能解决的**（2026-10-13 实测，见
        # tests/db/test_server_generated_columns.py）：`onupdate=func.now()`
        # 的值由数据库算出，SQLAlchemy 无从知道，flush 后**必定**标记
        # expired，设 `expire_on_flush=False` 也一样炸。refresh 是唯一解。
        #
        # ⚠️ 改 conftest 的 fixture 不算修：db_session 恰好设了
        # expire_on_flush=False，会得到「测试绿、生产红」——
        # **替身比被测物更宽容**，缺陷就是这么活下来的。
        await self.db.refresh(row)
        return row

    async def publish(self, *, def_id: uuid.UUID,
                      actor_user_id: uuid.UUID,
                      actor_roles: Sequence[str] | None = None) -> ReportDefinition:
        """DRAFT → PUBLISHED。

        ## 职责分离（**人裁决 2026-11-18 · TODO-172 / TODO-178**）

        - ① **审核者不能审自己创建的** ⇒ ⇒ `created_by == actor`
          ⇒ ⇒ **403** `REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN`
        - ② **审核者需要对定义的项目有授权** ⇒ ⇒ `project_id` 非空
          ⇒ ⇒ 查 `user_projects` ⇒ ⇒ 无授权 ⇒ ⇒ **404**
        - ③ **允许公司级审核者** ⇒ ⇒ `project_id IS NULL`（公司级模板）
          ⇒ ⇒ **不做项目判定** ⇒ ⇒ 任何审核角色（且非创建人）都能审

        ⚠️ **① 放在 service 层**（不是端点层）⇒ ⇒ 端点漏调一次就绕过
        ⇒ ⇒ ⇒ 而这正是 TODO-178 的根因（断言在、但不敏感于缺陷）。

        ⚠️ **② 的 404 要与「不存在」**逐字同形** ⇒ ⇒ 「无权审」与
        「没有这条定义」返回**同一个** `REPORT_DEFINITION_NOT_FOUND`
        ⇒ ⇒ ⇒ 否则能靠错误码区分「这条草稿存在」⇒ ⇒ ⇒ 枚举得出。

        ⚠️ **③ 是 ② 的例外**：公司级模板**没有项目可授权**
        ⇒ ⇒ ⇒ 若把 ② 无脑套上去 ⇒ ⇒ 公司级模板**永远没人能审**。

        幂等不做：重复发布是 409 而不是静默成功 —— 调用方（前端重试、
        脚本重复执行）需要知道这次到底改没改状态。
        """
        row = await self.db.get(ReportDefinition, def_id)
        if row is None:
            raise PcsError(f"报表定义不存在：{def_id}",
                           code="REPORT_DEFINITION_NOT_FOUND", status=404)
        # ⚠️ **① 禁自审**（职责分离）—— 先于状态判定 ⇒ ⇒ 不让无权者
        # 靠「这条已发布了吗」探状态。
        if row.created_by is not None and row.created_by == actor_user_id:
            raise PcsError(
                "不能审核自己创建的报表定义（发布须由他人审核）",
                code="REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN", status=403,
            )
        # ⚠️ **② 审核者要对定义的项目有授权**（③：公司级模板除外）
        if row.project_id is not None:
            try:
                await require_project_access_or_404(
                    self.db, user_id=actor_user_id, project_id=row.project_id,
                    actor_roles=actor_roles,
                )
            except PcsError as exc:
                if exc.status == 404:
                    # ⚠️ **逐字同形**：无权审 ⇒ ⇒ 与「没有这条定义」**同一个**错误
                    raise PcsError(
                        f"报表定义不存在：{def_id}",
                        code="REPORT_DEFINITION_NOT_FOUND", status=404,
                    ) from exc
                raise
        # ⚠️ **④ `CREATOR_ONLY` 的草稿不能由他人发布**（2026-11-23 · P10-I · T1 · 人裁 ①）
        # ⇒ ⇒ **此前 `publish()` 完全不判 `shared_with`** ⇒ ⇒ 任何审核角色
        # ⇒ ⇒ 都能把「只我可见」的草稿发布掉 ⇒ ⇒ 发布后**仍只有创建人看得见**
        # ⇒ ⇒ ⇒ 那是一次**对别人不可见的动作**（半成品被审核者动过）
        # ⇒ ⇒ ⇒ 而「待我审核」队列一上 UI 就给它开了口子。
        #
        # ⚠️ **位置在 ②（项目授权 404）之后**：无权访问的项目 ⇒ ⇒ **404 先赢**
        # ⇒ ⇒ 不泄露「这条是 CREATOR_ONLY」（那是半成品元数据）。
        #
        # ⚠️ **403 而不是 404**：是「你不能做这个动作」，不是「不存在」。
        # ⚠️ **无回归**：`CREATOR_ONLY` 的草稿**创建人自己也发不了**
        # （① 禁自审 403）⇒ ⇒ 补判只是把**隐含语义写明**，没缩小任何人的能力。
        if row.shared_with == "CREATOR_ONLY":
            raise PcsError(
                "该定义不能由他人发布",
                code="REPORT_DEFINITION_NOT_SHAREABLE", status=403,
            )
        if row.status == "PUBLISHED":
            raise PcsError("该定义已发布", code="REPORT_DEFINITION_STATE", status=409)
        if row.status == "OBSOLETE":
            raise PcsError("已作废的定义不能重新发布",
                           code="REPORT_DEFINITION_OBSOLETE", status=409)
        # ⚠️⚠️ **被打回的草稿不能直接发布**（2026-11-24 · P10-J · T2 · TODO-197b）
        # ⇒ ⇒ ⇒ 「被打回」= **等创建人改** ⇒ ⇒ ⇒ 它已经**离开审核队列**
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 若此刻还能发布 ⇒ ⇒ ⇒ 就是把**刚刚被自己打回的那一版**
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原样发出去** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 那是个笑话
        # ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须先由创建人改稿**（`update()` 清标记）。
        if row.rejected_at is not None:
            raise PcsError("该定义已被打回，请等创建人修改后再审",
                           code="REPORT_DEFINITION_ALREADY_REJECTED", status=409)
        row.status = "PUBLISHED"
        await self.db.flush()
        await self.db.refresh(row)   # 见 update() 的同款注释
        return row

    async def reject(self, *, def_id: uuid.UUID,
                     actor_user_id: uuid.UUID,
                     actor_roles: Sequence[str] | None = None,
                     actor_username: str | None = None,
                     reason: str) -> RejectOutcome:
        """**打回**一份草稿（P10-J · T2 · TODO-197b · 2026-11-24 人裁）。

        ## ⚠️ **状态不变** —— 只加「被退回」标记

        人裁 ① = 「**退回 DRAFT** + 一个『被退回』标记」⇒ ⇒ ⇒
        草稿本来就在 `DRAFT` ⇒ ⇒ ⇒ 「退回」**不是状态迁移**
        ⇒ ⇒ ⇒ **9 态机一个字不改** ⇒ ⇒ ⇒ 可见性 / 执行资格 / 列表过滤
        **全都不用改** ⇒ ⇒ ⇒ 只有「被退回」这个**信号**是新的。

        ## 判定顺序（**照抄 `publish()`** ⇒ ⇒ ⇒ 同一族动作同一套口径）

        - 1 定义不存在 ⇒ `REPORT_DEFINITION_NOT_FOUND` ⇒ 404
        - 2 **禁自审**（创建人自己不能打回自己的）
          ⇒ `REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN` ⇒ 403
        - 3 项目级 ⇒ 打回者要**对该项目有授权**
          ⇒ `REPORT_DEFINITION_NOT_FOUND`（**逐字同形**）⇒ 404
        - 4 `CREATOR_ONLY` ⇒ 不能由他人打回
          ⇒ `REPORT_DEFINITION_NOT_SHAREABLE` ⇒ 403
        - 5 不是 `DRAFT`
          ⇒ `REPORT_DEFINITION_STATE` / `..._OBSOLETE` ⇒ 409
        - 6 **已经打过回** ⇒ 不静默覆盖
          ⇒ `REPORT_DEFINITION_ALREADY_REJECTED` ⇒ 409

        ⚠️ **② 先于状态判定** ⇒ ⇒ ⇒ 不让无权者靠「这条已被打回了吗」探状态
        （与 `publish()` 同款：先判身份，后判状态）。

        ⚠️ **③ 的 404 与「不存在」逐字同形** ⇒ ⇒ ⇒ 否则能靠错误码区分
        「这条草稿存在」⇒ ⇒ ⇒ 枚举得出（TODO-187b 的纪律）。

        ⚠️ **⑥ 不静默覆盖**：重复打回是 409 而不是静默成功 ⇒ ⇒ ⇒
        调用方（前端重试、脚本重复执行）需要知道这次到底改没改。

        ## ⚠️ **打完回它就不在审核队列里了**

        队列口径 = `rejected_at IS NULL`（`pending_review()`）
        ⇒ ⇒ ⇒ 审核者刚打完回 ⇒ ⇒ 它若还在队列里 ⇒ ⇒ 就是「点了必失败」
        ⇒ ⇒ ⇒ ⇒ ⇒ 等创建人改稿（`update()` 清标记）⇒ ⇒ ⇒ 它自动回来
        ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **「待审」与「待改」是两个态**，不需要新状态。

        ## ⚠️ **不写 `audit_logs`**

        定义生命周期（create / update / publish / obsolete）**本来就不写**
        ⇒ ⇒ ⇒ 这里也不写 ⇒ ⇒ ⇒ **三个列 + 通知行**就是这次动作的痕迹
        ⇒ ⇒ ⇒ ⇒ ⇒ 也不必动 `AuditAction` 那张**裁决过的**清单。
        """
        reason = (reason or "").strip()
        if not reason:
            raise PcsError("打回必须填原因（创建人要看得懂要改什么）",
                           code="REPORT_DEFINITION_REJECT_REASON_REQUIRED", status=400)
        row = await self.db.get(ReportDefinition, def_id)
        if row is None:
            raise PcsError(f"报表定义不存在：{def_id}",
                           code="REPORT_DEFINITION_NOT_FOUND", status=404)
        # ⚠️ **禁自审** —— 与 `publish()` 同款（职责分离：审核者不能审自己创建的）
        if row.created_by is not None and row.created_by == actor_user_id:
            raise PcsError(
                "不能打回自己创建的报表定义（打回须由他人审核）",
                code="REPORT_DEFINITION_SELF_REVIEW_FORBIDDEN", status=403,
            )
        # ⚠️ **项目授权**（公司级模板不做项目判定 ⇒ ⇒ 否则永远没人能打回）
        if row.project_id is not None:
            try:
                await require_project_access_or_404(
                    self.db, user_id=actor_user_id, project_id=row.project_id,
                    actor_roles=actor_roles,
                )
            except PcsError as exc:
                if exc.status == 404:
                    # ⚠️ **逐字同形**：无权打回 ⇒ ⇒ 与「没有这条定义」**同一个**错误
                    raise PcsError(
                        f"报表定义不存在：{def_id}",
                        code="REPORT_DEFINITION_NOT_FOUND", status=404,
                    ) from exc
                raise
        # ⚠️ `CREATOR_ONLY` 的草稿不能由他人打回（与 `publish()` **同一判据**）
        if row.shared_with == "CREATOR_ONLY":
            raise PcsError(
                "该定义不能由他人打回",
                code="REPORT_DEFINITION_NOT_SHAREABLE", status=403,
            )
        if row.status == "PUBLISHED":
            raise PcsError("已发布的定义不能被打回",
                           code="REPORT_DEFINITION_STATE", status=409)
        if row.status == "OBSOLETE":
            raise PcsError("已作废的定义不能被打回",
                           code="REPORT_DEFINITION_OBSOLETE", status=409)
        if row.rejected_at is not None:
            raise PcsError("该定义已被打回过（先由创建人修改）",
                           code="REPORT_DEFINITION_ALREADY_REJECTED", status=409)
        # ⚠️ **状态不变**（仍是 DRAFT）⇒ ⇒ ⇒ 只写「被退回」三列
        row.rejected_at = datetime.now(UTC)
        row.rejected_by = actor_user_id
        row.reject_reason = reason
        await self.db.flush()
        await self.db.refresh(row)   # 见 publish() 的同款注释（服务端生成的列）

        # ⚠️ **通知行**（人裁 ④ = 要通知）—— 与业务变更**同一事务**写，
        # **推送交给调用方**（commit 之后推）⇒ ⇒ ⇒ 提交前推送 ⇒ ⇒ ⇒
        # commit 失败时用户收到一条会被回滚的通知（phantom notification）。
        #
        # ⚠️ **kind 复用 `STEP_RETURNED`**（「退回」）⇒ ⇒ ⇒
        # `NotificationKind` 的**四值裁决清单不动**（不必回 ADR-0049 补记）
        # ⇒ ⇒ ⇒ 语义也正：「一个条目被退回」⇒ ⇒ ⇒ 前端渲染零改动。
        pending: list[NotificationPayload] = []
        if row.created_by is not None:
            detail = NotificationDetail(
                project_id=row.project_id,
                actor_id=actor_user_id,
                actor_name=actor_username,
                reason=reason,
            )
            pending.append(
                await notify(
                    self.db,
                    recipient_id=row.created_by,
                    kind=NotificationKind.STEP_RETURNED,
                    title=f"「{row.name}」被打回",
                    body="请修改后重新提交审核",
                    detail=detail,
                )
            )
        return RejectOutcome(row=row, pending_notifications=pending)

    async def obsolete(self, *, def_id: uuid.UUID,
                       actor_user_id: uuid.UUID | None = None,
                       actor_roles: Sequence[str] | None = None) -> ReportDefinition:
        """PUBLISHED → OBSOLETE（作废）。

        作废后仍可按 ID 查到（审计追溯），但不在默认列表、不再可执行。
        DRAFT 直接作废是允许的：草稿只有创建人看得见，直接删更合理，
        但统一走一个状态机比「DRAFT 就得删、PUBLISHED 就得作废」两套规则
        少一类边界。

        ⚠️⚠️ **项目授权**（2026-11-18 · ce-code-review · TODO-192 #4）：
        此前 `obsolete()` **一个身份判定都没有** ⇒ ⇒ 任何有审核角色的人
        ⇒ ⇒ 都能作废**别人**的定义（哪怕他对该定义的项目**毫无授权**）
        ⇒ ⇒ ⇒ 与 `publish()` 的口径**不一致**。

        ⇒ ⇒ 现在：**项目级定义 ⇒ ⇒ 作废者必须对该项目有授权**
        （无权 ⇒ ⇒ **404**，与「不存在」同形 ⇒ ⇒ 不泄露定义存在性）。

        ⚠️⚠️ **禁自审**（2026-11-19 人裁决 · TODO-190）：
        此前 `obsolete()` **不查 `created_by`** ⇒ ⇒ 任何有项目授权的审核角色
        ⇒ ⇒ 都能作废**别人已发布**的定义 ⇒ ⇒ 打断别人的工作流。
        ⇒ ⇒ 现在：**已发布**的定义 ⇒ ⇒ **创建人自己不能作废**
        （与 `publish` 同口径 ⇒ ⇒ **403** `REPORT_DEFINITION_SELF_OBSOLETE_FORBIDDEN`）；
        ⇒ ⇒ 而 **DRAFT 仍由创建人自己作废**（草稿只有创建人看得见
        ⇒ ⇒ 若连创建人都禁 ⇒ ⇒ **没人能删自己的草稿**）。
        ⚠️ 2026-11-18 那条「`obsolete` 不跟 publish 一起禁自审」的裁决
        ⇒ ⇒ **只针对「别在 TODO-172 那批顺手改」**（那是范围裁决）
        ⇒ ⇒ **语义**在 2026-11-19 单独裁决（就是上面这两条）。

        ## ⚠️⚠️ 可见性是**唯一那份**规则（2026-11-19）

        ⇒ ⇒ 「我能不能作废它」**完全由 `visible_clause` 决定** ⇒ ⇒ 不另写
        一份 Python 规则 ⇒ ⇒ 「列表 / 详情 / 作废」三处**不会漂**。

        | 定义状态 | 作废者 |
        |---|---|
        | **DRAFT** | **只有创建人**（草稿只有创建人可见 ⇒ ⇒ 别人 ⇒ ⇒ **404**，与「不存在」同形） |
        | **PUBLISHED** | 看得见它的**审核角色**（REVIEWER / APPROVER /
          SYSTEM_ADMIN）**且不是创建人** |

        ⚠️ **角色闸为什么从端点挪到 service**：
        端点原来一律 `require_roles(PUBLISH_ROLES)` ⇒ ⇒ **创建人（哪怕只是
        DESIGNER）连自己的草稿都删不掉** ⇒ ⇒ 与「DRAFT 保留创建人自救通道」
        **直接冲突** ⇒ ⇒ ⇒ 「没人能删草稿」的死角**又回来了**。
        ⇒ ⇒ 现在：角色闸**只**管 PUBLISHED 那一档（作废别人的已发布定义 =
        治理动作）⇒ ⇒ DRAFT 那档**不需要**审核角色。
        """
        # ⚠️⚠️ **可见性 = 唯一那份规则**（`visible_clause`）⇒ ⇒
        # 「我看不见它」与「它不存在」**逐字同形**（都是 404）⇒ ⇒
        # ⇒ ⇒ 「谁能作废」直接由它决定 ⇒ ⇒ 不另写一份 Python 规则
        # ⇒ ⇒ ⇒ 「列表 / 详情 / 作废」三处**不会漂**。
        #
        # ⚠️ **它同时覆盖了三件事**：
        # ① 项目级定义 ⇒ ⇒ 作废者要在项目里有授权（否则看不见 ⇒ ⇒ 404）
        # ② DRAFT ⇒ ⇒ 只有创建人看得见 ⇒ ⇒ **别人作废它 ⇒ ⇒ 404**
        # ③ CREATOR_ONLY ⇒ ⇒ 只有创建人看得见 ⇒ ⇒ 口径与列表一致
        row = None
        if actor_user_id is not None:
            row = (
                await self.db.execute(
                    select(ReportDefinition)
                    .where(ReportDefinition.def_id == def_id)
                    .where(visible_clause(actor_user_id, actor_roles))
                )
            ).scalar_one_or_none()
        if row is None:
            raise PcsError(f"报表定义不存在：{def_id}",
                           code="REPORT_DEFINITION_NOT_FOUND", status=404)
        if row.status == "OBSOLETE":
            raise PcsError("该定义已作废", code="REPORT_DEFINITION_STATE", status=409)
        # ⚠️⚠️ **作废的「谁能作废」**（2026-11-19 人裁决 · TODO-190）
        #
        # | 定义状态 | 谁能作废 |
        # |---|---|---|
        # | **DRAFT** | **只有创建人**（上面那层可见性已保证 ⇒ ⇒ 到达这里的人
        #   **就是**创建人）⇒ ⇒ **不需要**审核角色 |
        # | **PUBLISHED** | **除创建人以外的**审核角色（REVIEWER / APPROVER / SYSTEM_ADMIN） |
        #
        # ⚠️ **为什么 DRAFT 不禁自审**：草稿**只有创建人看得见**
        # ⇒ ⇒ 若连创建人都禁 ⇒ ⇒ **没人能作废自己的草稿**（可见性 + 禁自审
        # ⇒ ⇒ 交集为空）⇒ ⇒ 「草稿直接作废」这条路**被堵死**。
        # ⇒ ⇒ 所以禁自审**只**施加在 PUBLISHED 上（那里它才有意义：
        # 作废一条**别人已发布**的定义 = 打断别人的工作流 = 治理动作）。
        if row.status == "PUBLISHED":
            if not set(REVIEW_ROLES).intersection(actor_roles or ()):
                # ⚠️ **403**（角色闸）—— ⚠️ 角色闸**只**管这一档：
                # 作废别人已发布的定义 = 治理动作；删自己的草稿不是。
                raise PcsError(
                    "作废已发布的报表定义需要审核角色"
                    f"（{sorted(REVIEW_ROLES)}）",
                    code="REPORT_DEFINITION_ROLE_REQUIRED", status=403,
                )
            if row.created_by is not None and row.created_by == actor_user_id:
                # ⚠️ **403** —— 与 `publish` 的「禁自审」同口径（但**不是同一个错误码**：
                # 「作废」≠「审」⇒ ⇒ 复用 publish 的码会让人以为该去「发布」）。
                raise PcsError(
                    "不能作废自己创建的报表定义（作废须由他人执行）",
                    code="REPORT_DEFINITION_SELF_OBSOLETE_FORBIDDEN", status=403,
                )
        row.status = "OBSOLETE"
        await self.db.flush()
        await self.db.refresh(row)
        return row

    async def _check_demo_limit(self) -> None:
        """演示版定义数上限（SPEC §3.2.2(8)，SUP-006）。

        计数是**全库**而不是「按用户」：演示版是给外部看的一个受限部署，
        按用户限 3 个等于每人 3 个 —— 限制形同虚设。所以列表端点返回的
        个数与这里的判定口径必须一致，故直接数库里的行。
        """
        from app.services.report import watermark

        if not get_settings().report_demo_mode:
            return
        n = len((await self.db.execute(
            select(ReportDefinition.def_id))).all())
        watermark.check_demo_definition_limit(n)

    async def _reject_duplicate(self, project_id: uuid.UUID | None, name: str,
                                *, exclude: uuid.UUID | None) -> None:
        stmt = select(ReportDefinition).where(
            ReportDefinition.project_id == project_id,
            ReportDefinition.name == name,
        )
        if exclude is not None:
            stmt = stmt.where(ReportDefinition.def_id != exclude)
        if (await self.db.execute(stmt)).scalars().first() is not None:
            raise PcsError(f"同名报表定义已存在：{name}",
                           code="REPORT_DEFINITION_DUPLICATE", status=409)


__all__ = ["DefinitionService", "DEFINITION_STATUSES", "SUPPORTED_SHARED_WITH",
           "bump_patch", "validate_definition_json", "align_with_columns",
           "visible_clause"]