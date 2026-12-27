"""P3.2 SIM-4 + SIM-8 + SIM-13：StreamService 物流 / 状态点 CRUD + 状态机（spec V1.6 §3.2.3）。

整合 P3.2 SIM-1 ORM + SIM-3 物性补全 + SIM-7 三级冲突 + SIM-9 状态点冲突 +
P1 StateMachineService（SIM-13 集成）：

Stream CRUD（SIM-4）：
- create / list / get / update / delete
- create 与 update 走 SIM-3 物性补全 + SIM-7 冲突检测
- BLOCK 冲突 → 拒绝保存（PcsError 422, code=SIM_STREAM_BLOCKED）
- WARN 冲突 → 保存 + 返回 conflicts.warnings
- INFO 冲突 → 保存 + 返回 conflicts.infos
- unique (project_id, stream_name) 约束 → 422 (SIM_STREAM_DUPLICATE_NAME)

Stream 状态机（SIM-13，闭环审计 D-1）：
- transition()：复用 P1 StateMachineService；SELECT FOR UPDATE 防并发覆盖；
  InvalidTransition → 422 SIM_STREAM_INVALID_TRANSITION；
  RoleForbidden → 403 SIM_STREAM_ROLE_FORBIDDEN
- 角色映射：streams API 层使用 PROCESS_CONTROLLER/SYSTEM_ADMIN，
  state_machine TRANSITION_ROLES 用 CHECKER，本层做别名解析

StatePoint CRUD（SIM-8）：
- create_state_point / list_state_points / get_state_point / update_state_point / delete_state_point
- 走 SIM-9 状态点冲突检测（SIM-SV01~SV05）
- BLOCK 冲突 → 拒绝保存（PcsError 422, code=SIM_STATEPOINT_BLOCKED）
- 状态点按所属 stream_name 关联；父流删除时 FK 联动删除

selectinload 防 N+1（SIM-13，闭环审计 D-3）：
- list_by_project 用 selectinload(Stream.state_points)
- list 触发 query 数恒为 2（streams + state_points）

API 入口（SIM-6 / SIM-8 / SIM-13）：POST/GET/PATCH/DELETE /streams、
/state-points、/streams/{id}/{submit,approve,reject,initiate-change,
pass-change,mark-stale}。
下游：SIM-10 导入预览 commit 时复用 create() 路径。
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import AuditAction, StateTransition, StreamSignStatus, StreamSourceType
from app.db.locking import apply_row_lock
from app.models.project import Project, Stream, StreamStatePoint
from app.schemas.stream import (
    StreamCreate,
    StreamStatePointCreate,
    StreamStatePointUpdate,
    StreamUpdate,
)
from app.services.atmosphere import resolve_atmosphere_pa, row_atmosphere_pa
from app.services.audit_service import AuditService
from app.services.conflict_resolver import ConflictReport, ConflictResolver
from app.services.exceptions import PcsError
from app.services.pressure_unit import STANDARD_ATMOSPHERE_PA, mpag_gauge_to_pa_abs
from app.services.property_completion import ParsedStatePoint, ParsedStream
from app.services.state_machine import (
    InvalidTransition,
    RoleForbidden,
    StateMachineService,
)

# SIM-32：update 端点允许编辑的 sign_status 集合（其余均锁定）
_EDITABLE_STATUSES: frozenset[StreamSignStatus] = frozenset(
    {StreamSignStatus.DRAFT, StreamSignStatus.IN_APPROVAL}
)

_C_TO_K_OFFSET = 273.15


def composition_mole_fraction_total(stream: Stream) -> float | None:
    """物流的组成摩尔分率合计；**无组成**（`composition_json is None`）返回 None。

    ⚠️ `composition_json` 是 `{CAS 号: 摩尔分率}` 字典，值域 **0~1 的小数**
    （**不是**百分数）—— 实测真库的组成合计恒为 `1.0000`。
    ⇒ 判定用 `|合计 − 1| ≤ 0.005`（≡ SPEC §7.7.2 的「100±0.5%」）。

    ⚠️ **唯一口径来源**（P9B-3b · T1）：单条端点与批量端点**必须同一口径**
    ⇒ 口径住在 service 层，不住在 router 里（router 里的版本 service 反向 import
    路由模块 = 分层倒挂）。
    """
    composition = stream.composition_json
    if composition is None:
        return None
    return sum(float(v) for v in composition.values())


def build_stream_for_update_stmt(stream_id: uuid.UUID):
    """构造「加锁读一条物流」的 SELECT（**只构造，不执行**）。

    ## 为什么单独抽一个「只构造」的函数

    两条断言都要钉**生产路径实际用的那条语句**：
    - **方言级**：`with_for_update()` 在 SQLite 上被**方言省略**（单测里等于
      压根没有锁）⇒ 只能靠「用 PG 方言编译这条语句、断言 SQL 里含
      `FOR UPDATE`」来钉住机制；
    - **`populate_existing`**：它是 **C-1 的修复点** ⇒ 删掉它测试仍然绿
      （SQLite 编译掉 FOR UPDATE，行为看着正常）⇒ 必须单独断言。

    ⚠️ 若把 select 写在执行函数里，测试只能**照抄**一遍 ⇒ 照抄的那份与生产
    代码可以各改各的 ⇒ 删掉锁 / 删掉 populate_existing，测试照样绿
    （与 `app/api/v1/records_actions.py::_locked_select` 同一个道理）。

    ⚠️ **加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    （TODO-119）⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是
    `app/db/locking.py` ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。
    """
    return apply_row_lock(select(Stream).where(Stream.stream_id == stream_id))


async def select_stream_for_update(
    db: AsyncSession, stream_id: uuid.UUID
) -> Stream | None:
    """读一条物流并加行锁（**状态转移专用**）。

    ⚠️ **必须**配合 `populate_existing=True` —— 锁读要返回数据库的**最新行**，
    而不是 identity map 里的缓存。

    **为什么这是关键**：如果同 session 里之前已经 load 过这条记录（比如组成
    门禁先读了一次），不加 `populate_existing` 的锁读会返回 identity map 里的
    **旧对象**，而不是数据库里**已经被锁住的新行**。结果：锁虽然加了，但读到
    的数据是旧的 —— 两个并发请求都读到旧状态 `DRAFT`、都判断可以转移到
    `IN_APPROVAL`、都成功。**这就是 P9B-3 评审 C-1 的根因**（行锁形同虚设）。

    ⚠️ 本函数是**单条提交**（`StreamService.transition`）与**批量提交**
    （`stream_batch_service`）的**唯一**加锁入口 —— 不要在别处再写一份
    `SELECT ... FOR UPDATE`，改这里就够了。

    ⚠️ **不得**用 `.with_for_update()` 而不带 `populate_existing` ——
    那在 SQLite 上测不出来（方言省略 `FOR UPDATE`）⇒ 只有方言级断言 +
    `populate_existing` 断言能抓（见 T4）。

    Args:
        db: 会话。
        stream_id: 物流 id。

    Returns:
        锁定后的 Stream 对象；**不存在时返回 `None`**（由调用方抛
        `SIM_STREAM_NOT_FOUND` —— 单条端点的错误文案一字不变）。
    """
    result = await db.execute(build_stream_for_update_stmt(stream_id))
    return result.scalar_one_or_none()


# SIM-13 角色别名：streams API 层使用的项目级角色名 → state_machine TRANSITION_ROLES
# 中使用的代码级角色名。StateMachineService 直接做权限校验，本层做名称翻译。
_ROLE_ALIAS: dict[str, str] = {
    "PROCESS_CONTROLLER": "CHECKER",  # 项目级 PC 与代码级 CHECKER 职能一致
}


def _resolve_role(role: str) -> str:
    """streams API 角色名 → state_machine TRANSITION_ROLES 名称。

    找不到别名时原样返回（让 StateMachineService 抛 RoleForbidden）。
    """
    return _ROLE_ALIAS.get(role, role)


# 物流审批链固定角色顺序（与项目级签署职责一致）：
# - depth=1（两级：设计提交 → 校核）
# - depth=2（三级：设计提交 → 校核 → 审核）
# - depth=3（四级：设计提交 → 校核 → 审核 → 审定）
STREAM_APPROVAL_ROLES: tuple[str, ...] = ("CHECKER", "REVIEWER", "APPROVER")
DEFAULT_STREAM_APPROVAL_DEPTH = 2
MAX_STREAM_APPROVAL_DEPTH = len(STREAM_APPROVAL_ROLES)


def _normalize_stream_approval_depth(value: int | None) -> int:
    if value is None:
        return DEFAULT_STREAM_APPROVAL_DEPTH
    return max(1, min(int(value), MAX_STREAM_APPROVAL_DEPTH))


async def resolve_stream_approval_depth(
    db: AsyncSession, project_id: uuid.UUID
) -> int:
    """读取项目配置的物流审批深度；未配置 ⇒ 默认三级校审（depth=2）。"""
    value = (
        await db.execute(
            select(Project.stream_approval_max_depth).where(
                Project.project_id == project_id
            )
        )
    ).scalar_one_or_none()
    return _normalize_stream_approval_depth(value)


def _to_parsed_stream(
    payload: dict[str, Any],
    tag: str,
    *,
    atmosphere_pa: float = STANDARD_ATMOSPHERE_PA,
) -> ParsedStream:
    """StreamCreate/Update dict → ParsedStream（SI 单位 + 多 CAS 主导取首 CAS）。

    - temp °C → K（+273.15）
    - press MPaG（表压）→ 绝对压力 Pa（×10⁶ + 标准大气压）
    - composition_json → composition dict（保留 CAS→frac 形式）
    - 多 CAS 时 .cas 取 composition 首个键（SIM-3 物性补全的近似主导组分）

    ⚠️ **批 K（K-1）改口径**：此前把 `press` 当 **kPa**（×1000）⇒ ⇒ ⇒ 与
    `streams.press` 的权威口径（**MPaG**）**差 1000 倍**⇒ ⇒ ⇒ 现在按表压读
    ⇒ ⇒ ⇒ 内部 SI 仍是**绝对压力 Pa**（⇒ 既有冲突规则语义不变）。

    ⚠️ `atmosphere_pa`（批 L · TODO-260）：表压 MPaG ⇒ 绝对 Pa 的**基准**
    ⇒ ⇒ ⇒ 缺省 = 标准大气压（向后兼容）。
    """
    composition = payload.get("composition_json") or {}
    from app.services.component_name_resolver import is_synthetic_composition_key

    cas = next(
        (k for k in composition if not is_synthetic_composition_key(k)), None
    ) if composition else None
    return ParsedStream(
        tag=tag,
        cas=cas,
        temperature_k=(
            (payload["temp"] + _C_TO_K_OFFSET) if payload.get("temp") is not None else None
        ),
        pressure_pa=(
            mpag_gauge_to_pa_abs(payload["press"], atmosphere_pa=atmosphere_pa)
            if payload.get("press") is not None
            else None
        ),
        phase=payload.get("phase"),
        mass_flow_kg_h=payload.get("mass_flow"),
        molar_flow_kmol_h=payload.get("molar_flow"),
        molecular_weight=payload.get("molecular_weight"),
        composition=composition or None,
        vapor_composition=payload.get("vapor_composition_json") or None,
        liquid_composition=payload.get("liquid_composition_json") or None,
    )


def _to_parsed_state_point(
    payload: dict[str, Any],
    *,
    stream_name: str,
    state_point_id: str | None = None,
    atmosphere_pa: float = STANDARD_ATMOSPHERE_PA,
) -> ParsedStatePoint:
    """StreamStatePointCreate/Update dict → ParsedStatePoint（SI 单位）。

    - temp °C → K
    - press MPaG（表压）→ 绝对压力 Pa
    - composition_json → composition dict

    ⚠️ **批 K（K-1）改口径**：此前把 `press` 当 **kPa**（×1000）⇒ 差 1000 倍
    ⇒ ⇒ ⇒ 现在按表压读（见 `app/services/pressure_unit.py`）。

    ⚠️ `atmosphere_pa`（批 L · TODO-260）：表压 ⇒ 绝对 Pa 的**基准**。
    """
    composition = payload.get("composition_json") or {}
    return ParsedStatePoint(
        state_point_id=state_point_id or payload.get("state_point_id", ""),
        stream_name=stream_name,
        state_label=payload.get("state_label", ""),
        case_type=payload.get("case_type", "NORMAL"),
        temperature_k=(
            (payload["temp"] + _C_TO_K_OFFSET) if payload.get("temp") is not None else None
        ),
        pressure_pa=(
            mpag_gauge_to_pa_abs(payload["press"], atmosphere_pa=atmosphere_pa)
            if payload.get("press") is not None
            else None
        ),
        phase=payload.get("phase"),
        vapor_fraction=payload.get("vapor_fraction"),
        mass_flow_kg_h=payload.get("mass_flow"),
        composition=composition or None,
        vapor_composition=payload.get("vapor_composition_json") or None,
        liquid_composition=payload.get("liquid_composition_json") or None,
        source_type=payload.get("source_type"),
    )


class StreamService:
    """物流 + 状态点 CRUD 服务。

    Stream / StreamStatePoint ID 类型 UUID；project_id + stream_name 联合唯一。
    StatePoint 通过 stream_id FK 关联 Stream。
    """

    # =====================================================================
    # Stream CRUD（SIM-4）
    # =====================================================================

    @staticmethod
    async def create(
        db: AsyncSession,
        payload: StreamCreate,
        *,
        actor: uuid.UUID,
        atmosphere_pa: float | None = None,
    ) -> tuple[Stream, ConflictReport]:
        """创建物流：SIM-3 物性补全 + SIM-7 冲突检测，BLOCK 拒绝。

        Args:
            atmosphere_pa: 基准大气压 Pa（批 L · TODO-260）⇒ **None ⇒ 从项目
                BEDD 气压解析**（一次查询）。⚠️ **批量落库**必须在外层解析一次
                再传进来（否则 N+1）。

        Returns:
            (saved_stream, ConflictReport)

        Raises:
            PcsError(422, SIM_STREAM_BLOCKED): 任意 BLOCK 冲突
            PcsError(422, SIM_STREAM_DUPLICATE_NAME): 同 (project, stream_name) 已存在
        """
        data = payload.model_dump(exclude={"project_id", "workspace_id"})
        if atmosphere_pa is None:
            atmosphere_pa = await resolve_atmosphere_pa(db, payload.project_id)
        # 物性补全 + 冲突检测
        parsed = _to_parsed_stream(
            data, tag=payload.stream_name, atmosphere_pa=atmosphere_pa
        )
        report = ConflictResolver().resolve_batch([parsed])
        if report.has_blocks:
            # 取首条 BLOCK 消息作为错误 message
            first = report.blocks[0]
            raise PcsError(
                f"物流 {payload.stream_name} 触发 BLOCK 冲突 [{first.code}]: {first.message}",
                code="SIM_STREAM_BLOCKED",
                status=422,
            )
        approval_depth = await resolve_stream_approval_depth(db, payload.project_id)
        stream = Stream(
            project_id=payload.project_id,
            workspace_id=payload.workspace_id,
            approval_depth=approval_depth,
            # ⚠️ **批 M · TODO-264**：**写入时钉死基准** ⇒ ⇒ ⇒ 事后改项目
            # BEDD 气压 ⇒ ⇒ ⇒ 这行的 MPaG 含义**不变**。
            atmosphere_pa=atmosphere_pa,
            **data,
        )
        db.add(stream)
        try:
            await db.flush()
        except IntegrityError as e:
            await db.rollback()
            # PG: "duplicate key value violates unique constraint 'uq_streams...'"
            # SQLite: "UNIQUE constraint failed: streams.project_id, streams.stream_name"
            err_str = str(e.orig)
            if (
                "uq_streams_project_stream_name" in err_str
                or ("UNIQUE constraint failed" in err_str and "stream_name" in err_str)
            ):
                raise PcsError(
                    f"同项目内已存在 stream_name={payload.stream_name}",
                    code="SIM_STREAM_DUPLICATE_NAME",
                    status=422,
                ) from e
            raise
        await db.commit()
        await db.refresh(stream)
        return stream, report

    @staticmethod
    async def list_by_project(
        db: AsyncSession,
        project_id: uuid.UUID,
        *,
        case_type: str | None = None,
        phase: str | None = None,
        sign_status: str | None = None,
        source: str | None = None,
    ) -> list[Stream]:
        """项目下物流列表（四个筛选**都可选**、可组合 · AND 关系）。

        SIM-13 D-3 闭环：selectinload(Stream.state_points) 防 N+1。
        触发查询恒为 2（streams + state_points），与流数量无关。

        ⚠️ `phase` / `sign_status` / `source` 三个筛选是 P9B-3 T2.5 补的 ——
        此前端点**只支持** `case_type` ⇒ 前端发的其余 query 会被**静默忽略**
        ⇒ 筛选看着生效（其实没筛）⇒ 断言不会红。
        """
        stmt = (
            select(Stream)
            .where(Stream.project_id == project_id)
            .options(selectinload(Stream.state_points))
        )
        if case_type is not None:
            stmt = stmt.where(Stream.case_type == case_type)
        if phase is not None:
            stmt = stmt.where(Stream.phase == phase)
        if sign_status is not None:
            stmt = stmt.where(Stream.sign_status == sign_status)
        if source is not None:
            stmt = stmt.where(Stream.source == source)
        stmt = stmt.order_by(Stream.stream_name)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def reference_counts(
        db: AsyncSession,
        stream_ids: Sequence[uuid.UUID],
        *,
        project_id: uuid.UUID,
    ) -> dict[uuid.UUID, int]:
        """一批物流各自的**被引用数**（P9B-4 · TODO-108 · SPEC §7.7.1「引用 📎×N」）。

        **口径（钉死）** = 下游物流数 + 闪蒸结果数：

        | 引用方 | 表 | 关系 | 计入 |
        |---|---|---|---|
        | 下游物流 | `streams.upstream_stream_id` | 别的物流把本物流当上游 | ✅ |
        | 闪蒸结果 | `flash_results.stream_id` | 计算结果引用本物流 | ✅ |
        | 状态点 | `stream_state_points.stream_id` | 物流自己的工况点（**子表**） | ❌ |
        | 设备 | `sim_unit_op.*_streams_json` | JSONB 数组里的 id（**无索引**） | ❌ 延后 |

        ⚠️ **与删除门禁 `_collect_references` 的口径不同**（那边**含**状态点，
        因为状态点会阻塞删除）⇒ 两个数字**不要**混用 ⇒ SPEC 里要写清。

        ⚠️ **只算同项目**（Q7 裁决 ① · 2026-11-11）—— `project_id` 是**必填
        关键字参数**（没有默认值 ⇒ 忘传编译期就红）⇒ 两条聚合都带
        `project_id` 谓词 ⇒ 别的项目的引用**不计入**。

        ⚠️ **今天造不出跨项目引用**（`create_outlet_stream` 强制
        `source.project_id == project_id`；`flash_persist` 用
        `stream.project_id`）⇒ 这是**前瞻性保护**，不是修现存 bug。

        ⚠️ **为什么过滤必须落在查询上**：DB 层**允许**跨项目引用
        （`streams.upstream_stream_id` 只是 FK 到 `streams.stream_id`，
        没有 project 约束）⇒ 只有 service 层在拦 ⇒ 计数不能指望写入方。

        ⚠️ **两条聚合查询**（整个列表 2 次往返）⇒ **不是 N+1**。

        ⚠️ **空入参早返回**（`IN ()` 在 PG 上是**语法错误** ⇒ 筛选后列表为空
        时不让接口 500）。
        """
        from sqlalchemy import func

        from app.models.calc import FlashResult

        if not stream_ids:
            return {}
        ids = list(stream_ids)
        counts: dict[uuid.UUID, int] = {sid: 0 for sid in ids}

        # ① 下游物流（别的物流把本物流当上游）—— ⚠️ **同项目才算**
        downstream = (
            await db.execute(
                select(Stream.upstream_stream_id, func.count())
                .where(
                    Stream.upstream_stream_id.in_(ids),
                    Stream.project_id == project_id,
                )
                .group_by(Stream.upstream_stream_id)
            )
        ).all()
        for upstream_id, n in downstream:
            counts[upstream_id] += n

        # ② 闪蒸结果（计算结果引用本物流）—— ⚠️ **同项目才算**
        flash = (
            await db.execute(
                select(FlashResult.stream_id, func.count())
                .where(
                    FlashResult.stream_id.in_(ids),
                    FlashResult.project_id == project_id,
                )
                .group_by(FlashResult.stream_id)
            )
        ).all()
        for sid, n in flash:
            counts[sid] += n

        return counts

    @staticmethod
    async def get(db: AsyncSession, stream_id: uuid.UUID) -> Stream:
        """单条物流查询。"""
        stream = await db.get(Stream, stream_id)
        if stream is None:
            raise PcsError(
                f"Stream {stream_id} 不存在",
                code="SIM_STREAM_NOT_FOUND",
                status=404,
            )
        return stream

    @staticmethod
    async def update(
        db: AsyncSession,
        stream_id: uuid.UUID,
        payload: StreamUpdate,
        *,
        actor: uuid.UUID,
        atmosphere_pa: float | None = None,
    ) -> tuple[Stream, ConflictReport]:
        """更新物流（部分字段）。BLOCK 拒绝；其他冲突保留。

        ⚠️ `atmosphere_pa`（批 L · TODO-260）：**None ⇒ 从项目 BEDD 气压解析**。

        SIM-32：sign_status 处于锁定/终态（CHECKED / STALE / CHANGED /
        OBSOLETE / CHECK_REJECTED / REVERSAL_PENDING）→ 拒绝更新（409）。
        可编辑态：DRAFT / IN_APPROVAL。
        """
        stream = await StreamService.get(db, stream_id)

        # SIM-32：状态机锁定检查
        current_status = stream.sign_status
        if current_status is not None and current_status not in _EDITABLE_STATUSES:
            status_name = (
                current_status.value
                if hasattr(current_status, "value")
                else str(current_status)
            )
            raise PcsError(
                f"物流 {stream.stream_name} 处于 {status_name} 状态，不可编辑；"
                f"请通过状态机（SUBMIT_FOR_CHECK → PASS_CHECK / REJECT_CHECK / "
                f"INITIATE_CHANGE 等）流转后重试",
                code="SIM_STREAM_LOCKED",
                status=409,
            )

        data = payload.model_dump(exclude_none=True)
        # 合并后再做物性补全 + 冲突检测（用最新 effective 值）
        merged = {**StreamService._to_dict(stream), **data}
        if atmosphere_pa is None:
            atmosphere_pa = await resolve_atmosphere_pa(db, stream.project_id)
        # ⚠️ **批 M · TODO-264**：基准的**钉死 / 沿用**规则 ——
        #   · `press` **变了** ⇒ 基准**重钉**为本次换算用的基准
        #     （新值按当前基准解释 ⇒ 与项目当前口径一致）；
        #   · `press` **没变** ⇒ 基准**沿用行自带的**
        #     ⇒ ⇒ ⇒ 这一行的含义**不变**（冲突检查也按同一基准 ⇒ 自洽）。
        press_changed = "press" in data
        effective_atmosphere = (
            atmosphere_pa if press_changed else row_atmosphere_pa(stream, atmosphere_pa)
        )
        parsed = _to_parsed_stream(
            merged,
            tag=merged.get("stream_name", stream.stream_name),
            atmosphere_pa=effective_atmosphere,
        )
        report = ConflictResolver().resolve_batch([parsed])
        if report.has_blocks:
            first = report.blocks[0]
            raise PcsError(
                f"物流 {stream.stream_name} 触发 BLOCK 冲突 [{first.code}]: {first.message}",
                code="SIM_STREAM_BLOCKED",
                status=422,
            )
        for k, v in data.items():
            setattr(stream, k, v)
        if press_changed:
            # ⚠️ 批 M · TODO-264：press 变了 ⇒ **重钉基准**（否则新 press
            # 会用旧基准解释 ⇒ 行的含义在两次编辑之间悄悄变了）。
            stream.atmosphere_pa = effective_atmosphere
        await db.commit()
        await db.refresh(stream)
        return stream, report

    @staticmethod
    async def update_imported(
        db: AsyncSession,
        stream: Stream,
        payload: StreamCreate,
        *,
        fields: set[str] | None = None,
        atmosphere_pa: float | None = None,
    ) -> tuple[Stream, ConflictReport]:
        """重导入同名可编辑物流（DRAFT/IN_APPROVAL），覆盖导入字段。

        - `fields` 限定本次要覆盖的列（默认全部 StreamBase 字段）⇒ 保留导入
          条目未包含的手工字段（如上下游关系、变更信息）。
        - 锁定状态与 update() 一致：409 SIM_STREAM_LOCKED。
        - `press` 按本次预览基准（`atmosphere_pa`）解释并重钉到物流行。
        """
        current_status = stream.sign_status
        if current_status is not None and current_status not in _EDITABLE_STATUSES:
            status_name = (
                current_status.value
                if hasattr(current_status, "value")
                else str(current_status)
            )
            raise PcsError(
                f"物流 {stream.stream_name} 处于 {status_name} 状态，不可编辑；"
                f"重导入已跳过，请通过状态机流转后重试",
                code="SIM_STREAM_LOCKED",
                status=409,
            )

        data = payload.model_dump(exclude={"project_id", "workspace_id"})
        if fields is not None:
            data = {k: v for k, v in data.items() if k in fields}
        merged = {**StreamService._to_dict(stream), **data}
        if atmosphere_pa is None:
            atmosphere_pa = await resolve_atmosphere_pa(db, stream.project_id)
        parsed = _to_parsed_stream(
            merged,
            tag=merged.get("stream_name", stream.stream_name),
            atmosphere_pa=atmosphere_pa,
        )
        report = ConflictResolver().resolve_batch([parsed])
        if report.has_blocks:
            first = report.blocks[0]
            raise PcsError(
                f"物流 {stream.stream_name} 触发 BLOCK 冲突 [{first.code}]: {first.message}",
                code="SIM_STREAM_BLOCKED",
                status=422,
            )
        for k, v in data.items():
            setattr(stream, k, v)
        if "press" in data:
            stream.atmosphere_pa = atmosphere_pa
        await db.commit()
        await db.refresh(stream)
        return stream, report

    @staticmethod
    async def delete(db: AsyncSession, stream_id: uuid.UUID, *, actor: uuid.UUID) -> None:
        """删除物流（hard delete — Stream 无软删字段；状态点通过 FK 联动）。

        仅 DRAFT 状态允许删除（409 SIM_STREAM_DELETE_REQUIRES_DRAFT）；
        已提交/签署的物流走变更或作废流程。

        SIM-35：被引用时拒绝删除（409 SIM_STREAM_REFERENCED），错误信息含
        引用表名 + 引用条数。引用表清单：
        1. stream_state_points（项目内状态点）
        2. flash_results（flash 计算结果）
        """
        stream = await StreamService.get(db, stream_id)

        # 仅 DRAFT 可硬删；已提交/签署的物流必须走变更或作废流程。
        if stream.sign_status != StreamSignStatus.DRAFT:
            raise PcsError(
                f"物流 {stream.stream_name} 当前状态 {stream.sign_status.value}，"
                f"仅 DRAFT（草稿）状态可直接删除；已提交/签署的物流请走变更或作废流程",
                code="SIM_STREAM_DELETE_REQUIRES_DRAFT",
                status=409,
            )

        # SIM-35：引用检查（先于 db.delete 给出清晰错误信息）
        references = await StreamService._collect_references(db, stream_id)
        if references:
            detail_lines = [
                f"{table}={count}条" for table, count in references.items()
            ]
            raise PcsError(
                f"物流 {stream.stream_name} 存在外部引用，无法删除；"
                f"引用明细：{', '.join(detail_lines)}。"
                f"请先清理引用（删除相关状态点/计算结果）后重试",
                code="SIM_STREAM_REFERENCED",
                status=409,
            )

        await db.delete(stream)
        try:
            await db.commit()
        except IntegrityError as e:
            # ⚠️ **兜底**：上面那张引用清单是**写下来的清单** ⇒ 将来新增一条
            #    指向 `streams.stream_id` 的 FK 而忘了加进清单 ⇒ 这里撞 FK ⇒
            #    `IntegrityError`（**不是** `PcsError`）⇒ 端点只捕 `PcsError`
            #    ⇒ 裸穿成 **500**（用户看到一个无任何解释的 500）。
            #    ⇒ 统一兜成 409 `SIM_STREAM_REFERENCED`（与清单命中时同形）。
            await db.rollback()
            raise PcsError(
                f"物流 {stream.stream_name} 存在外部引用，无法删除；"
                f"请先清理引用（删除相关状态点/计算结果/下游物流）后重试",
                code="SIM_STREAM_REFERENCED",
                status=409,
            ) from e

    @staticmethod
    async def _collect_references(
        db: AsyncSession, stream_id: uuid.UUID
    ) -> dict[str, int]:
        """收集引用 stream_id 的外部记录（{table_name: count}）。

        SIM-35：单次往返多表 count 查询，避免 N+1。引用表清单：
        - stream_state_points（物流状态点）
        - flash_results（flash 计算结果）
        - streams.upstream_stream_id（自引用：下游物流把本物流当上游）

        ⚠️ **第三条是 P9B-4 评审 #23 补上的** —— 清单早就写在测试文件的
        docstring 里，但实现漏了 ⇒ 删除被下游物流引用的物流时查不到引用 ⇒
        直接 `db.delete` ⇒ 撞 FK（该 FK **无 `ondelete`** ⇒ PG 默认 NO ACTION）
        ⇒ `IntegrityError` 裸穿成 500。
        ⚠️ 且本批的「引用 📎×N」列（第①条聚合）数的**正是**这一类引用
        ⇒ 操作员看到「📎1 ⇒ 被引用」后删除 ⇒ 撞 500 ⇒ **本批招牌功能把用户
        直接引向这条路径**。

        Returns:
            {table_name: count}，无引用返回空 dict。
        """
        from sqlalchemy import func, select

        from app.models.calc import FlashResult
        from app.models.project import StreamStatePoint

        result: dict[str, int] = {}

        # 1. stream_state_points
        sp_count = (
            await db.execute(
                select(func.count())
                .select_from(StreamStatePoint)
                .where(StreamStatePoint.stream_id == stream_id)
            )
        ).scalar_one()
        if sp_count > 0:
            result["stream_state_points"] = sp_count

        # 2. flash_results
        flash_count = (
            await db.execute(
                select(func.count())
                .select_from(FlashResult)
                .where(FlashResult.stream_id == stream_id)
            )
        ).scalar_one()
        if flash_count > 0:
            result["flash_results"] = flash_count

        # 3. streams.upstream_stream_id（自引用：下游物流）
        downstream_count = (
            await db.execute(
                select(func.count())
                .select_from(Stream)
                .where(Stream.upstream_stream_id == stream_id)
            )
        ).scalar_one()
        if downstream_count > 0:
            result["streams"] = downstream_count

        return result

    # =====================================================================
    # 状态机（SIM-13，闭环审计 D-1）
    # =====================================================================

    @staticmethod
    async def request_obsolete(
        db: AsyncSession,
        stream_id: uuid.UUID,
        *,
        actor_user_id: uuid.UUID,
        actor_role: str,
        reason: str,
    ) -> Stream:
        """非 DRAFT 物流提交作废校审（IN_APPROVAL → 审批通过后 OBSOLETE）。

        DRAFT 物流应直接 DELETE；IN_APPROVAL / OBSOLETE 不可重复提交。
        """
        stream = await select_stream_for_update(db, stream_id)
        if stream is None:
            raise PcsError(
                f"Stream {stream_id} 不存在",
                code="SIM_STREAM_NOT_FOUND",
                status=404,
            )

        raw_status = stream.sign_status
        current_status = (
            raw_status.value if hasattr(raw_status, "value") else str(raw_status)
        )
        stream_name = stream.stream_name
        if current_status in {
            StreamSignStatus.DRAFT.value,
            StreamSignStatus.IN_APPROVAL.value,
            StreamSignStatus.OBSOLETE.value,
        }:
            await db.rollback()
            raise PcsError(
                f"物流 {stream_name} 当前状态 {current_status} 无法提交作废校审",
                code="SIM_STREAM_INVALID_TRANSITION",
                status=422,
            )

        resolved_role = _resolve_role(actor_role)
        depth = await resolve_stream_approval_depth(db, stream.project_id)
        stream.pending_obsolete_reason = reason
        stream.pending_obsolete_from_status = current_status
        stream.sign_status = StreamSignStatus.IN_APPROVAL
        stream.approval_depth = depth
        stream.approval_step = 1
        await db.flush()
        await AuditService(db).write(
            action=AuditAction.RECORD_TRANSITION,
            resource_type="streams",
            resource_id=stream.stream_id,
            user_id=actor_user_id,
            detail={
                "from": current_status,
                "to": StreamSignStatus.IN_APPROVAL.value,
                "transition": StateTransition.SUBMIT_FOR_CHECK.value,
                "reason": reason,
                "role": resolved_role,
                "approval_step": 1,
                "approval_depth": depth,
                "pending_obsolete": True,
            },
        )
        await db.commit()
        await db.refresh(stream)
        return stream

    @staticmethod
    async def transition(
        db: AsyncSession,
        stream_id: uuid.UUID,
        *,
        transition: StateTransition,
        actor_user_id: uuid.UUID,
        actor_role: str,
        reason: str | None = None,
    ) -> Stream:
        """物流状态机流转：DRAFT → IN_APPROVAL → CHECKED → ... 9 态闭环。

        复用 P1 StateMachineService.transition()（app/services/state_machine.py）：
        - SELECT FOR UPDATE 防并发覆盖（同一 stream 同时两次转移会串行化）
        - 角色权限校验由 TRANSITION_ROLES 字典决定
        - audit log 写入 AuditService
        - snapshot 在 INITIATE_CHANGE / RESOLVE_STALE_CHANGED 时自动写

        异常转译：
        - InvalidTransition → PcsError(422, SIM_STREAM_INVALID_TRANSITION)
        - RoleForbidden → PcsError(403, SIM_STREAM_ROLE_FORBIDDEN)
        - Stream 不存在 → PcsError(404, SIM_STREAM_NOT_FOUND)

        Args:
            db: async session
            stream_id: 目标物流 UUID
            transition: StateTransition 事件（SUBMIT_FOR_CHECK/PASS_CHECK/...）
            actor_user_id: 操作用户 UUID（写 audit）
            actor_role: 操作用户角色（PROCESS_CONTROLLER/SYSTEM_ADMIN/DESIGNER
                都会通过 _ROLE_ALIAS 映射为 state_machine 的命名）
            reason: 转移原因（ABANDON_CHANGE / REQUEST_REVERSAL / OBSOLETE 时使用）

        Returns:
            流转后的 Stream（含最新 sign_status）

        Raises:
            PcsError(404): stream 不存在
            PcsError(403): 角色无权执行该转移
            PcsError(422): 状态机非法转移
        """
        # SELECT FOR UPDATE 串行化并发转移
        # ⚠️ **`populate_existing=True` 不是可选项**（P9B-3 评审 C-1）：
        #    加锁读的**目的**就是读「锁住的那一行」⇒ 若 session 里已有同 PK 的
        #    实体（identity map），SQLAlchemy **默认不覆盖**它的已加载属性
        #    ⇒ 读到的是**过期**状态 ⇒ 并发时两个提交都基于同一个旧状态通过
        #    ⇒ 行锁形同虚设。
        #    （真实触发路径：`POST /streams/{id}/submit` 在转移**前**先
        #     `db.get(Stream, id)` 读组成做合计门禁 ⇒ 实体提前进了 identity map。）
        # ⚠️ P9B-3b · T1：加锁读抽成**唯一入口** `select_stream_for_update`
        #    （单条提交与批量提交共用 ⇒ 行锁语义只有一份 ⇒ C-1 的修复位
        #    `populate_existing=True` 也只有一份）。
        stream = await select_stream_for_update(db, stream_id)
        if stream is None:
            raise PcsError(
                f"Stream {stream_id} 不存在",
                code="SIM_STREAM_NOT_FOUND",
                status=404,
            )

        resolved_role = _resolve_role(actor_role)
        sm = StateMachineService(db)
        # 预取 stream_name：rollback 后属性过期会触发 sync lazy-load（async 上下文崩溃）
        stream_name = stream.stream_name
        if transition == StateTransition.SUBMIT_FOR_CHECK:
            # 送审时按项目配置初始化审批链：默认三级校审（校对 → 审核）。
            stream.approval_depth = await resolve_stream_approval_depth(
                db, stream.project_id
            )
            stream.approval_step = 1
        try:
            result = await sm.transition(
                record=stream,
                transition=transition,
                actor_user_id=actor_user_id,
                actor_role=resolved_role,
                reason=reason,
            )
        except RoleForbidden as e:
            await db.rollback()
            raise PcsError(
                f"角色 {actor_role} 无权执行 {transition.value}",
                code="SIM_STREAM_ROLE_FORBIDDEN",
                status=403,
            ) from e
        except InvalidTransition as e:
            await db.rollback()
            raise PcsError(
                f"物流 {stream_name} 当前状态 {e.from_status} "
                f"无法执行 {e.transition}",
                code="SIM_STREAM_INVALID_TRANSITION",
                status=422,
            ) from e
        await db.commit()
        await db.refresh(result)
        return result

    @staticmethod
    async def review(
        db: AsyncSession,
        stream_id: uuid.UUID,
        *,
        approve: bool,
        actor_user_id: uuid.UUID,
        actor_role: str,
        reason: str | None = None,
    ) -> Stream:
        """按审批链处理物流批准/驳回。

        - 新送审物流（``approval_step`` 非空）按 ``CHECKER → REVIEWER → APPROVER``
          顺序审批：中间步骤保持 ``IN_APPROVAL`` 并推进 ``approval_step``，
          只有最后一步才转为 ``CHECKED``；
        - 历史在途数据（``approval_step is None``）保留旧的单步审批语义；
        - ``SYSTEM_ADMIN`` 可跨步骤执行，其余角色必须匹配当前步骤角色。
        """
        stream = await select_stream_for_update(db, stream_id)
        if stream is None:
            raise PcsError(
                f"Stream {stream_id} 不存在",
                code="SIM_STREAM_NOT_FOUND",
                status=404,
            )

        transition = (
            StateTransition.PASS_CHECK if approve else StateTransition.REJECT_CHECK
        )
        stream_name = stream.stream_name
        raw_status = stream.sign_status
        current_status = (
            raw_status.value if hasattr(raw_status, "value") else str(raw_status)
        )
        if current_status != StreamSignStatus.IN_APPROVAL.value:
            await db.rollback()
            raise PcsError(
                f"物流 {stream_name} 当前状态 {current_status} "
                f"无法执行 {transition.value}",
                code="SIM_STREAM_INVALID_TRANSITION",
                status=422,
            )

        resolved_role = _resolve_role(actor_role)
        if resolved_role not in {"CHECKER", "REVIEWER", "APPROVER", "SYSTEM_ADMIN"}:
            await db.rollback()
            raise PcsError(
                f"角色 {actor_role} 无权执行 {transition.value}",
                code="SIM_STREAM_ROLE_FORBIDDEN",
                status=403,
            )

        step_value = stream.approval_step
        depth = max(
            1,
            min(int(stream.approval_depth or 1), MAX_STREAM_APPROVAL_DEPTH),
        )
        if step_value is None:
            # 兼容旧在途数据：没有 step 时按原单步审批直接走最终批准/驳回。
            current_step = depth
        else:
            current_step = max(1, min(int(step_value), depth))
            expected_role = STREAM_APPROVAL_ROLES[current_step - 1]
            if (
                resolved_role != "SYSTEM_ADMIN"
                and resolved_role != expected_role
            ):
                await db.rollback()
                raise PcsError(
                    f"当前步骤 {current_step}/{depth} 需由 {expected_role} 审批，"
                    f"角色 {actor_role} 无权执行 {transition.value}",
                    code="SIM_STREAM_ROLE_FORBIDDEN",
                    status=403,
                )

        sm = StateMachineService(db)
        pending_obsolete = stream.pending_obsolete_reason is not None
        pending_obsolete_extra = (
            {"pending_obsolete": True} if pending_obsolete else {}
        )
        try:
            if approve and step_value is not None and current_step < depth:
                next_step = current_step + 1
                stream.approval_step = next_step
                await db.flush()
                await AuditService(db).write(
                    action=AuditAction.APPROVAL_STEP_PASSED,
                    resource_type="streams",
                    resource_id=stream.stream_id,
                    user_id=actor_user_id,
                    detail={
                        "from": StreamSignStatus.IN_APPROVAL.value,
                        "to": StreamSignStatus.IN_APPROVAL.value,
                        "transition": transition.value,
                        "reason": reason,
                        "role": resolved_role,
                        "approval_step": next_step,
                        "approval_depth": depth,
                        "passed_step": current_step,
                        "next_role": STREAM_APPROVAL_ROLES[next_step - 1],
                        **pending_obsolete_extra,
                    },
                )
                result = stream
            elif pending_obsolete and approve:
                # 作废校审最终通过：真正转 OBSOLETE，使用申请时保存的原因。
                pending_reason = stream.pending_obsolete_reason or reason
                stream.approval_step = None
                stream.pending_obsolete_reason = None
                stream.pending_obsolete_from_status = None
                result = await sm.transition(
                    record=stream,
                    transition=StateTransition.OBSOLETE,
                    actor_user_id=actor_user_id,
                    actor_role=resolved_role,
                    reason=pending_reason,
                    audit_extra={
                        "approval_step": current_step,
                        "approval_depth": depth,
                        "pending_obsolete": True,
                    },
                )
            elif pending_obsolete and not approve:
                # 作废校审被驳回：恢复提交前状态，而不是变成 CHECK_REJECTED。
                restored_raw = stream.pending_obsolete_from_status
                try:
                    restored = StreamSignStatus(restored_raw)
                except ValueError:
                    restored = StreamSignStatus.CHECK_REJECTED
                stream.sign_status = restored
                stream.approval_step = None
                stream.pending_obsolete_reason = None
                stream.pending_obsolete_from_status = None
                await db.flush()
                await AuditService(db).write(
                    action=AuditAction.APPROVAL_STEP_REJECTED,
                    resource_type="streams",
                    resource_id=stream.stream_id,
                    user_id=actor_user_id,
                    detail={
                        "from": StreamSignStatus.IN_APPROVAL.value,
                        "to": restored.value,
                        "transition": transition.value,
                        "reason": reason,
                        "role": resolved_role,
                        "approval_step": current_step,
                        "approval_depth": depth,
                        "pending_obsolete": True,
                    },
                )
                result = stream
            else:
                if not approve:
                    stream.approval_step = None
                result = await sm.transition(
                    record=stream,
                    transition=transition,
                    actor_user_id=actor_user_id,
                    actor_role=resolved_role,
                    reason=reason,
                    audit_extra={
                        "approval_step": current_step,
                        "approval_depth": depth,
                    },
                )
        except RoleForbidden as e:
            await db.rollback()
            raise PcsError(
                f"角色 {actor_role} 无权执行 {transition.value}",
                code="SIM_STREAM_ROLE_FORBIDDEN",
                status=403,
            ) from e
        except InvalidTransition as e:
            await db.rollback()
            raise PcsError(
                f"物流 {stream_name} 当前状态 {e.from_status} "
                f"无法执行 {e.transition}",
                code="SIM_STREAM_INVALID_TRANSITION",
                status=422,
            ) from e
        await db.commit()
        await db.refresh(result)
        return result

    @staticmethod
    def _to_dict(stream: Stream) -> dict[str, Any]:
        """ORM Stream → 业务字段 dict（排除审计 + ID）。"""
        skip = {
            "stream_id",
            "project_id",
            "workspace_id",
            "sign_status",
            "approval_step",
            "checked_by",
            "checked_at",
            "record_hash",
            "last_change_reason",
            "last_change_note",
            "last_changed_by",
            "last_changed_at",
            "created_at",
            "updated_at",
        }
        out: dict[str, Any] = {}
        for col in Stream.__table__.columns:
            if col.name in skip:
                continue
            out[col.name] = getattr(stream, col.name)
        return out

    # =====================================================================
    # StatePoint CRUD（SIM-8）
    # =====================================================================

    @staticmethod
    async def create_state_point(
        db: AsyncSession,
        stream_id: uuid.UUID,
        payload: StreamStatePointCreate,
        *,
        actor: uuid.UUID,
        atmosphere_pa: float | None = None,
    ) -> tuple[StreamStatePoint, ConflictReport]:
        """创建状态点：SIM-9 冲突检测，BLOCK 拒绝。

        Args:
            db: async session
            stream_id: 所属物流 ID（FK）
            payload: StreamStatePointCreate（state_label/case_type/temp/press/...）
            actor: 操作用户 UUID（保留字段）

        Returns:
            (saved_state_point, ConflictReport)

        Raises:
            PcsError(404, SIM_STREAM_NOT_FOUND): 父流不存在
            PcsError(422, SIM_STATEPOINT_BLOCKED): BLOCK 冲突（SIM-SV01~SV05）
        """
        stream = await StreamService.get(db, stream_id)
        data = payload.model_dump(exclude={"stream_id"})
        if atmosphere_pa is None:
            # ⚠️ **批 M · TODO-264**：状态点**继承父物流的基准**（父物流自带
            # ⇒ ⇒ ⇒ 父物流是旧基准 ⇒ ⇒ ⇒ 状态点也用旧基准 ⇒ ⇒ ⇒ 同一条链
            # 上不出现两个基准）；父物流没有（存量行）⇒ ⇒ ⇒ 回落项目当前基准。
            atmosphere_pa = row_atmosphere_pa(
                stream, await resolve_atmosphere_pa(db, stream.project_id)
            )
        parsed = _to_parsed_state_point(
            data, stream_name=stream.stream_name, atmosphere_pa=atmosphere_pa
        )
        report = ConflictResolver().resolve_state_points(
            [parsed], parent_streams=[stream.stream_name]
        )
        if report.has_blocks:
            first = report.blocks[0]
            raise PcsError(
                f"状态点 {payload.state_label} 触发 BLOCK 冲突 "
                f"[{first.code}]: {first.message}",
                code="SIM_STATEPOINT_BLOCKED",
                status=422,
            )
        sp = StreamStatePoint(stream_id=stream_id, atmosphere_pa=atmosphere_pa, **data)
        db.add(sp)
        try:
            await db.commit()
        except IntegrityError as e:
            await db.rollback()
            # bug-062 闭环：DB UniqueConstraint(stream_id, case_type, state_label)
            # 拦截跨批次 duplicate。PG 含约束名；SQLite 仅列名 → 双匹配。
            err_str = str(e.orig)
            if (
                "uq_stream_state_points_label" in err_str
                or (
                    "UNIQUE constraint failed" in err_str
                    and "state_label" in err_str
                )
            ):
                raise PcsError(
                    f"状态点 (state_label='{payload.state_label}', "
                    f"case_type='{payload.case_type}') 已存在",
                    code="SIM_STATEPOINT_BLOCKED",
                    status=422,
                ) from e
            raise
        await db.refresh(sp)
        return sp, report

    @staticmethod
    def build_default_state_point(
        stream: Stream, *, atmosphere_pa: float | None = None
    ) -> StreamStatePoint | None:
        """导入物流 → 默认「设计工况」状态点（由物流设计值派生）。

        缺任一必填字段（temp/press/phase/mass_flow/composition_json）⇒ None。
        """
        if (
            stream.temp is None
            or stream.press is None
            or stream.phase is None
            or stream.mass_flow is None
            or not stream.composition_json
        ):
            return None
        try:
            source_type = StreamSourceType(stream.source_type).value
        except ValueError:
            source_type = StreamSourceType.SIM_IMPORT.value
        return StreamStatePoint(
            stream_id=stream.stream_id,
            state_label="设计工况",
            case_type="NORMAL",
            temp=stream.temp,
            press=stream.press,
            atmosphere_pa=(
                atmosphere_pa if atmosphere_pa is not None else stream.atmosphere_pa
            ),
            phase=stream.phase,
            vapor_fraction=stream.vapor_fraction,
            mass_flow=stream.mass_flow,
            composition_json=stream.composition_json,
            source_type=source_type,
        )

    @staticmethod
    async def list_state_points(
        db: AsyncSession, stream_id: uuid.UUID
    ) -> list[StreamStatePoint]:
        """某物流下状态点列表（按 case_type 排序，NORMAL → MIN → MAX → ALTERNATE）。"""
        # 父流存在性校验（返回 404 而不是空列表）
        await StreamService.get(db, stream_id)
        stmt = (
            select(StreamStatePoint)
            .where(StreamStatePoint.stream_id == stream_id)
            .order_by(StreamStatePoint.case_type, StreamStatePoint.state_label)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_state_point(
        db: AsyncSession, state_point_id: uuid.UUID
    ) -> StreamStatePoint:
        """单条状态点查询。"""
        sp = await db.get(StreamStatePoint, state_point_id)
        if sp is None:
            raise PcsError(
                f"StreamStatePoint {state_point_id} 不存在",
                code="SIM_STATEPOINT_NOT_FOUND",
                status=404,
            )
        return sp

    @staticmethod
    async def update_state_point(
        db: AsyncSession,
        state_point_id: uuid.UUID,
        payload: StreamStatePointUpdate,
        *,
        actor: uuid.UUID,
        atmosphere_pa: float | None = None,
    ) -> tuple[StreamStatePoint, ConflictReport]:
        """更新状态点（部分字段）。BLOCK 拒绝；其他冲突保留。"""
        sp = await StreamService.get_state_point(db, state_point_id)
        data = payload.model_dump(exclude_none=True)
        merged = {**StreamService._state_point_to_dict(sp), **data}
        stream = await StreamService.get(db, sp.stream_id)
        if atmosphere_pa is None:
            atmosphere_pa = await resolve_atmosphere_pa(db, stream.project_id)
        # ⚠️ **批 M · TODO-264**：状态点的基准**跟随父物流**（不是跟随项目当前
        # 基准）⇒ ⇒ ⇒ 冲突检测（SIM-SV 系列）拿**绝对压力**比较父流与状态点
        # ⇒ ⇒ ⇒ 两个基准会让比较失去意义（假冲突 / 漏冲突）。
        # `press` 变了 ⇒ 重钉为**父物流的基准**（值的解释口径 = 父物流）。
        parent_atmosphere = row_atmosphere_pa(stream, atmosphere_pa)
        press_changed = "press" in data
        effective_atmosphere = (
            parent_atmosphere if press_changed else row_atmosphere_pa(sp, parent_atmosphere)
        )
        parsed = _to_parsed_state_point(
            merged,
            stream_name=stream.stream_name,
            state_point_id=str(sp.state_point_id),
            atmosphere_pa=effective_atmosphere,
        )
        report = ConflictResolver().resolve_state_points(
            [parsed], parent_streams=[stream.stream_name]
        )
        if report.has_blocks:
            first = report.blocks[0]
            raise PcsError(
                f"状态点 {sp.state_label} 触发 BLOCK 冲突 "
                f"[{first.code}]: {first.message}",
                code="SIM_STATEPOINT_BLOCKED",
                status=422,
            )
        for k, v in data.items():
            setattr(sp, k, v)
        if press_changed:
            # ⚠️ 批 M · TODO-264：press 变了 ⇒ **重钉基准**。
            sp.atmosphere_pa = effective_atmosphere
        await db.commit()
        await db.refresh(sp)
        return sp, report

    @staticmethod
    async def delete_state_point(
        db: AsyncSession, state_point_id: uuid.UUID, *, actor: uuid.UUID
    ) -> None:
        """删除状态点。"""
        sp = await StreamService.get_state_point(db, state_point_id)
        await db.delete(sp)
        await db.commit()

    @staticmethod
    def _state_point_to_dict(sp: StreamStatePoint) -> dict[str, Any]:
        """ORM StreamStatePoint → 业务字段 dict。"""
        skip = {"state_point_id", "stream_id", "record_hash", "created_at"}
        out: dict[str, Any] = {}
        for col in StreamStatePoint.__table__.columns:
            if col.name in skip:
                continue
            out[col.name] = getattr(sp, col.name)
        return out


__all__ = ["StreamService"]
