"""COOL_TOWER CoolingTowerResult ORM 落库 service。

按 SPEC §3.2.3 P6-FLR-004：标准 CRUD + sign_status 流（镜像
Task 23 ``flare_persist_service``）。
引用 .wolf/cerebrum.md Do-Not-Repeat 规则：POST API 创建（service 层补必填）→
DB UPDATE 状态字段；避免 ORM kwarg 拼装遗漏 NOT NULL 字段（如 tag_number
NOT NULL / project_id FK 等）。

CoolingTowerResult 字段一览（Task 18 ORM）：
- 业务（10 字段 = 5 平铺 Float + 3 JSONB 容器 + 2 溯源）：
  - 溯源：standard_profile_code（默认 CTI_ATC_105）、calc_type
  - 计算结果：duty_kw / water_flow_m3h / makeup_water_m3h / fan_power_kw /
    merkel_integral
  - JSONB 容器：data_sheet_json / input_json / output_json
- mixin 字段：tag_number (NOT NULL via TaggedRecordMixin), project_id,
  workspace_id, sign_status, record_hash, audit 三件套
  (stale_resolution_path / hash_changed / changed_fields)
"""
from __future__ import annotations

import math
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import RecordSignStatus9
from app.models.calc import CoolingTowerResult
from app.services.atmosphere import resolve_atmosphere_basis
from app.services.calc_lineage import (
    compute_record_hash,
    finalize_calc_record,
    stamp_hash_snapshot,
)
from app.services.cool_tower.merkel import (
    MerkelInput,
    MerkelInputError,
    calc_merkel_kav_l,
)

# P6-2 Task 25 — cool_tower_persist formula version（与 Task 18 ORM 一致锚点）
_FORMULA_VERSION = "CTPv1.0-p6-2-task25"

#: ⚠️ **批 S2j · TODO-271**：Merkel 的 **4 个入参**（用户裁决 **D1 = A · 加 4 列**）
#: ⇒ ⇒ ⇒ 落库 ⇒ ⇒ ⇒ 服务端可**重算 + 校验** `merkel_integral`
#: ⇒ ⇒ ⇒ 行**自解释**（事后能复算这个 KaV/L）。
#: ⚠️ **4 个必须齐** ⇒ ⇒ ⇒ 缺一个就没法重算 ⇒ ⇒ ⇒ 「传了值但没传入参」⇒ **422**
#: （否则等于放行手填 ⇒ 裁决 D2-乙 形同虚设）。
_MERKEL_INPUT_KEYS: tuple[str, ...] = (
    "merkel_t1_c",
    "merkel_t2_c",
    "merkel_ia_kj_kg",
    "merkel_l_g_ratio",
)

#: `merkel_integral` 的比对容差（相对）⇒ ⇒ ⇒ 前端拿到的 `kav_l`
#: 与服务端重算值必须**逐位对得上**（同一个纯函数 ⇒ 理论上是同一个浮点数）
#: ⇒ ⇒ ⇒ 留一点容差只为吸收 JSON 往返的表示误差。
_MERKEL_REL_TOL = 1e-9



class CoolTowerPersistInputError(Exception):
    """cool_tower_persist 输入不合法（422）。"""

    status = 422

    def __init__(
        self,
        message: str,
        code: str = "COOL_TOWER_PERSIST_INPUT_ERROR",
    ):
        super().__init__(message)
        self.message = message
        self.code = code


class CoolTowerTagDuplicateError(Exception):
    """⚠️ **批 S2k · D5**：同一项目内 `tag_number` 重复（409）。

    ## 为什么 DB 约束不够

    `cooling_tower_results` 上**已经有**唯一约束
    `uq_cooling_tower_results_tag_per_project (project_id, tag_number)`
    （迁移 `p6_2_001` 建 ⇒ `pcs` / `pcs_test` 两库都在 ⇒ ORM 也声明了）
    ⇒ ⇒ ⇒ 重复位号**不会**写成两行。

    ⚠️ **但没有前置查重** ⇒ ⇒ ⇒ 撞约束时 `flush()` 抛 `IntegrityError`
    ⇒ ⇒ ⇒ 端点上没人接 ⇒ ⇒ ⇒ **HTTP 500**（前端只看到「服务器错误」）
    ⇒ ⇒ ⇒ 用户**不知道**是「位号重复了」⇒ ⇒ ⇒ 只能一次次重试。

    ⇒ ⇒ ⇒ 这里补**前置查重**（⇒ ⇒ ⇒ 409 + 可读文案 ⇒ **一行都不落**）
    ⇒ ⇒ ⇒ 并留 `IntegrityError` **兜底**（并发窗口：两个请求同时用同一位号
    ⇒ ⇒ ⇒ 前置查重都还没看到对方 ⇒ ⇒ ⇒ DB 约束兜住 ⇒ ⇒ ⇒ 兜底翻成**同一个 409**）。

    ## 为什么是 409 而不是 422

    同族先例：`COST_EST_DUPLICATE`（409）· `REPORT_DEFINITION_DUPLICATE`（409）
    ⇒ ⇒ ⇒ **重复 = 冲突** ⇒ ⇒ ⇒ 422（输入本身不合法）不对。
    """

    status = 409
    code = "COOL_TOWER_RESULT_TAG_DUPLICATE"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class CoolTowerMerkelMismatchError(Exception):
    """⚠️ **批 S2j · TODO-271**：客户端提交的 `merkel_integral` 与**服务端重算值**不一致（409）。

    ## 为什么要 409 而不是「以服务端为准、悄悄改掉」

    裁决 **D2 = 乙（先算后填）** ⇒ ⇒ ⇒ 前端**必须**先调
    `POST /cool-tower/merkel` 拿到 `kav_l` ⇒ ⇒ ⇒ 再连 4 个入参一起提交
    ⇒ ⇒ ⇒ 服务端**重算**并比对 ⇒ ⇒ ⇒ 不一致 ⇒ ⇒ ⇒ 说明**前端拿到的值**
    与**服务端现在的算法/基准**对不上 ⇒ ⇒ ⇒ 这是**契约漂移**，不是笔误
    ⇒ ⇒ ⇒ **必须让调用方看见**（悄悄改掉 ⇒ 前端显示的值与库里不一致 ⇒ 审计断链）。

    ⇒ ⇒ ⇒ 与「服务端钉死基准（批 Q）」的差别：批 Q 是**客户端传的**直接忽略；
    这里客户端传的**必须能复算**，否则等于放行手填 ⇒ ⇒ ⇒ 无法校验 ⇒ **422**。
    """

    status = 409
    code = "COOL_TOWER_MERKEL_MISMATCH"

    def __init__(
        self,
        message: str,
        submitted: float | None = None,
        computed: float | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.submitted = submitted
        self.computed = computed


# CoolingTowerResult 业务字段名白名单（避免 PATCH 越权改 PK / mixin 字段）
# 排除：id / cooling_tower_id / record_hash / created_at / updated_at /
# created_by / audit 字段（sign_status / approval_* / lock_* / change_* /
# obsoleted_* / reversal_* / stale_* / hash_changed / changed_fields）
_COOLTOWER_BUSINESS_FIELDS: frozenset[str] = frozenset(
    {
        "standard_profile_code",  # 溯源
        "calc_type",  # 溯源
        "tower_type",  # 业务
        "duty_kw",  # 业务
        "water_flow_m3h",  # 业务
        "makeup_water_m3h",  # 业务
        "fan_power_kw",  # 业务
        "merkel_integral",  # 业务
        # ⚠️ **批 S2j · TODO-271**：Merkel 的 4 个**入参**（用户裁决 D1-A）
        # ⇒ ⇒ ⇒ 落库 ⇒ ⇒ ⇒ 服务端可**重算 + 校验** `merkel_integral`。
        *_MERKEL_INPUT_KEYS,
        "data_sheet_json",  # JSONB 容器
        "input_json",
        "output_json",
    }
)


#: ⚠️ **批 S2k · D5**：DB 上 `(project_id, tag_number)` 的唯一约束名
#: （迁移 `p6_2_001` 建 ⇒ 两库都在 ⇒ **不需要新迁移**）
#: ⇒ ⇒ ⇒ 本模块只负责**把它翻译成 409**（不建约束 ⇒ 不漂移）。
_TAG_UNIQUE_CONSTRAINT = "uq_cooling_tower_results_tag_per_project"


def _is_tag_unique_violation(exc: IntegrityError) -> bool:
    """判断 `IntegrityError` 是不是「(project_id, tag_number) 撞唯一约束」。

    ⚠️ **为什么要分方言**：PG 的 `orig.diag.constraint_name` 有约束名；
    SQLite（**默认单测车道**）没有 ⇒ 只有消息文本 ⇒ 两边都要认。
    """
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    name = getattr(diag, "constraint_name", None)
    if name == _TAG_UNIQUE_CONSTRAINT:
        return True
    text = str(orig or exc)
    return _TAG_UNIQUE_CONSTRAINT in text or (
        "UNIQUE constraint failed" in text and "tag_number" in text
    )


async def _ensure_tag_unique(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    tag_number: str,
) -> None:
    """同一项目内 `tag_number` 不得重复（409 `COOL_TOWER_RESULT_TAG_DUPLICATE`）。

    ⚠️ **前置查重**（不是等 DB 报）：撞约束 ⇒ `IntegrityError` ⇒ 没人接 ⇒ **500**
    ⇒ ⇒ ⇒ 用户只看到「服务器错误」⇒ ⇒ ⇒ 不知道是位号重复了。

    Raises:
        CoolTowerTagDuplicateError: 本项目内已有同位号的行。
    """
    stmt = select(CoolingTowerResult.cooling_tower_id).where(
        CoolingTowerResult.project_id == project_id,
        CoolingTowerResult.tag_number == tag_number,
    )
    existing = (await session.execute(stmt)).scalars().first()
    if existing is not None:
        raise CoolTowerTagDuplicateError(
            f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
        )


# update 可写字段白名单（业务字段子集，不含 2 溯源字段 — PATCH 越权防护）
_COOLTOWER_UPDATE_FIELDS: frozenset[str] = frozenset(
    {
        "tower_type",
        "duty_kw",
        "water_flow_m3h",
        "makeup_water_m3h",
        "fan_power_kw",
        "merkel_integral",
        *_MERKEL_INPUT_KEYS,
        "data_sheet_json",
        "input_json",
        "output_json",
    }
)


def _compute_merkel_value(
    *,
    values: dict[str, float | None],
    submitted: float | None,
    p_atm_pa: float,
    touched: bool,
) -> tuple[float | None, bool]:
    """⚠️ **批 S2j · TODO-271**：服务端**重算** `merkel_integral`（裁决 D2-乙）。

    ## 四种结局

    | 碰过 merkel | 入参 | 提交值 | 结局 |
    |---|---|---|---|
    | 否 | — | — | **不碰 merkel**（返回 `(None, False)`）|
    | 是 | **齐** | 一致 | 返回**重算值**（落库的值 = 服务端算的）|
    | 是 | **齐** | 不一致 | **409** `COOL_TOWER_MERKEL_MISMATCH`（契约漂移 ⇒ 必须让调用方看见）|
    | 是 | **缺** | 任意 | **422** `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`（无法校验 ⇒ 不接受）|

    ⚠️ **「缺 + 有值 ⇒ 422」是裁决 D2-乙 的要害**：若放行 ⇒ ⇒ ⇒ 等于回到
    「客户端手填」⇒ ⇒ ⇒ 库里那一列**不可复算**⇒ ⇒ ⇒ 审计断链。

    Args:
        values: 4 个入参的**有效值**（create = 请求体；update = 行内值被
            payload 覆盖后的合并结果）。
        submitted: 客户端提交的 `merkel_integral`（可空）。
        p_atm_pa: 本行的**基准大气压** Pa（行自带 ⇒ 与落库的值自洽）。
        touched: 本次写入**是否碰了** merkel（任一入参或 `merkel_integral`）。

    Returns:
        `(重算值, 是否碰过 merkel)`。

    Raises:
        CoolTowerPersistInputError: 入参不全（422）或入参物理上不合法（422）。
        CoolTowerMerkelMismatchError: 提交值与重算值不一致（409）。
    """
    if not touched:
        # ⚠️ **完全没碰 merkel**（例如 WATER_BALANCE 行 / 只改备注）
        # ⇒ ⇒ ⇒ `merkel_integral` **原样不动**（零行为变化）。
        return None, False
    present = {k: values.get(k) for k in _MERKEL_INPUT_KEYS}
    missing = [k for k, v in present.items() if v is None]
    if missing:
        raise CoolTowerPersistInputError(
            f"Merkel 入参不成组（缺 {', '.join(missing)}）⇒ ⇒ ⇒ "
            "无法校验的 merkel_integral 不接受（裁决 D2-乙）",
            code="COOL_TOWER_MERKEL_INPUTS_INCOMPLETE",
        )
    try:
        computed = calc_merkel_kav_l(
            MerkelInput(
                t1_c=float(present["merkel_t1_c"]),
                t2_c=float(present["merkel_t2_c"]),
                ia_kj_kg=float(present["merkel_ia_kj_kg"]),
                l_g_ratio=float(present["merkel_l_g_ratio"]),
                p_atm_pa=p_atm_pa,
            )
        ).kav_l
    except MerkelInputError as e:
        # ⚠️ 物理上不合法（T1 ≤ T2 / 空气已饱和 …）⇒ ⇒ ⇒ 422（同 `POST
        # /cool-tower/merkel` 的口径 ⇒ 前端错误提示一致）。
        raise CoolTowerPersistInputError(
            f"Merkel 入参不合法：{e}", code="MERKEL_INPUT_ERROR"
        ) from e
    if submitted is not None and not math.isclose(
        submitted, computed, rel_tol=_MERKEL_REL_TOL, abs_tol=1e-12
    ):
        raise CoolTowerMerkelMismatchError(
            f"提交的 merkel_integral={submitted!r} 与服务端重算值 {computed!r} 不一致"
            "（请先调 POST /cool-tower/merkel 取 kav_l，再连 4 个入参一起提交）",
            submitted=submitted,
            computed=computed,
        )
    return computed, True


async def save_cool_tower_result(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
    tag_number: str,
    standard_profile_code: str,
    payload: dict,
    calc_type: str = "MERKEL",
    sign_status: RecordSignStatus9 = RecordSignStatus9.DRAFT,
    created_by: uuid.UUID | None = None,
) -> CoolingTowerResult:
    """创建 CoolingTowerResult 行（POST 入口）。

    Args:
        session: async SQLAlchemy session。
        project_id: 项目 ID（RecordMixin FK → projects.project_id）。
        workspace_id: 工作区 ID（业务隔离）。
        tag_number: 位号（TaggedRecordMixin NOT NULL）。
        standard_profile_code: 项目标准（C-07 String(16) 锁定；
            默认 "CTI_ATC_105"）。
        calc_type: 计算类型（MERKEL / WATER_BALANCE / FAN_POWER /
            HEAT_AGGREGATE；String(32) NOT NULL）。
        payload: 业务字段 dict（10 字段；键名按 ORM 列名，例：
            duty_kw / fan_power_kw / merkel_integral / data_sheet_json 等）。
        sign_status: 签审状态（默认 DRAFT）。
        created_by: 创建人 UUID（可空）。

    Returns:
        CoolingTowerResult（含 cooling_tower_id / record_hash）。

    Raises:
        CoolTowerPersistInputError: 输入字段不合法（422）。
    """
    if not tag_number or not tag_number.strip():
        raise CoolTowerPersistInputError("tag_number 不能为空")
    if not standard_profile_code or not standard_profile_code.strip():
        raise CoolTowerPersistInputError("standard_profile_code 不能为空")
    if not calc_type or not calc_type.strip():
        raise CoolTowerPersistInputError("calc_type 不能为空")
    if not payload:
        raise CoolTowerPersistInputError("payload 不能为空")

    # ⚠️ **批 S2k · D5**：**前置查重**（同一项目内位号唯一）
    # ⇒ ⇒ ⇒ 重复 ⇒ **409**（可读文案）⇒ ⇒ ⇒ **一行都不落**
    # ⇒ ⇒ ⇒ 而不是等 `flush()` 撞 DB 约束 ⇒ ⇒ ⇒ 500。
    await _ensure_tag_unique(
        session, project_id=project_id, tag_number=tag_number.strip()
    )

    # 过滤 payload 仅保留业务字段（避免越权写 PK / mixin 字段）
    safe_payload = {
        k: v for k, v in payload.items() if k in _COOLTOWER_BUSINESS_FIELDS
    }
    if not safe_payload:
        raise CoolTowerPersistInputError(
            f"payload 至少包含一个业务字段（{_COOLTOWER_BUSINESS_FIELDS}）"
        )

    # ⚠️ **批 Q · TODO-269**：**服务端钉死基准大气压**（快照列）。
    # ⇒ ⇒ ⇒ 客户端传值**一律忽略**（`atmosphere_pa` 不在业务白名单里 ⇒
    # ⇒ ⇒ ⇒ 即使 payload 里塞了也被 `_COOLTOWER_BUSINESS_FIELDS` 过滤掉）
    # ⇒ ⇒ ⇒ 来源 ∈ `PROJECT_BEDD` / `STANDARD`（**永不 REQUEST**）。
    # ⚠️ **批 S2j · TODO-271**：来源**也落库**（用户裁决 D3-甲）⇒ ⇒ ⇒
    # 「这行算的是项目 BEDD 还是标准回落」事后可答。
    atmosphere_pa, atmosphere_source = await resolve_atmosphere_basis(
        session, project_id
    )

    # ⚠️ **批 S2j · TODO-271**：**服务端重算** `merkel_integral`（裁决 D2-乙）
    # ⇒ ⇒ ⇒ 落库的值 = **服务端算的** ⇒ ⇒ ⇒ 客户端传值改不了它
    # ⇒ ⇒ ⇒ 不一致 ⇒ **409**；入参不成组却有值 ⇒ **422**。
    # ⚠️ **必须在建行之前算** ⇒ ⇒ ⇒ 409/422 时**一行都不落**。
    submitted_merkel = safe_payload.pop("merkel_integral", None)
    merkel_value, _touched = _compute_merkel_value(
        values={k: safe_payload.get(k) for k in _MERKEL_INPUT_KEYS},
        submitted=submitted_merkel,
        p_atm_pa=atmosphere_pa,
        touched=bool(
            submitted_merkel is not None
            or any(k in safe_payload for k in _MERKEL_INPUT_KEYS)
        ),
    )

    record = CoolingTowerResult(
        project_id=project_id,
        workspace_id=workspace_id,
        tag_number=tag_number,
        standard_profile_code=standard_profile_code,
        calc_type=calc_type,
        sign_status=sign_status,
        created_by=created_by,
        atmosphere_pa=atmosphere_pa,
        atmosphere_source=atmosphere_source,
        merkel_integral=merkel_value,
        **safe_payload,
    )
    session.add(record)
    try:
        await session.flush()  # 拿到 cooling_tower_id
    except IntegrityError as e:
        # ⚠️ **批 S2k · D5 · 并发窗口兜底**：两个请求同时用**同一个位号** ⇒
        # ⇒ ⇒ 前置查重都还没看到对方 ⇒ ⇒ ⇒ DB 唯一约束兜住
        # ⇒ ⇒ ⇒ 这里把它翻译成**同一个 409**（不吐 500）。
        # ⚠️ **只翻「位号唯一」这一种** ⇒ 其它 IntegrityError（FK 之类）原样抛。
        if _is_tag_unique_violation(e):
            # ⚠️ 与 `POST /projects` 的 `PROJECT_NO_CONFLICT` 同款处置（bug-2103）
            # ⇒ ⇒ ⇒ 先 rollback（把会话从「失败的事务」里捞出来）⇒ ⇒ ⇒ 再抛 409。
            await session.rollback()
            raise CoolTowerTagDuplicateError(
                f"位号 {tag_number!r} 在本项目已存在（同一项目内位号唯一）"
            ) from e
        raise

    # ADR-0028 §决策 4 record_hash reflection + DataLineage 血缘收口
    # （CoolingTowerResult 是 CONFIG 类计算，无源流；source_stream_ids=[]）
    await finalize_calc_record(
        session,
        record,
        source_stream_ids=[],
        formula_version=_FORMULA_VERSION,
    )

    await session.commit()
    await session.refresh(record)
    return record


async def list_cool_tower_results(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    standard_profile_code: str | None = None,
    sign_status_filter: tuple[RecordSignStatus9, ...] = (
        RecordSignStatus9.DRAFT,
        RecordSignStatus9.CHECKED,
    ),
    limit: int = 100,
    offset: int = 0,
) -> Sequence[CoolingTowerResult]:
    """按 project_id 列出 CoolingTowerResult（GET list）。

    默认 sign_status filter = (DRAFT, CHECKED) — 排除 OBSOLETE/IN_APPROVAL/
    STALE/CHANGE_PENDING/CHANGED/REVERSAL_PENDING/CHECK_REJECTED 等门禁态，
    避免列表展示垃圾数据。Caller 可按需传空 tuple 取消过滤。

    Args:
        session: async SQLAlchemy session。
        project_id: 项目 ID（必填；隔离键）。
        standard_profile_code: 项目标准（可选；二次过滤）。
        sign_status_filter: sign_status 白名单 tuple。
        limit: 分页上限（默认 100）。
        offset: 分页偏移（默认 0）。

    Returns:
        CoolingTowerResult 列表（按 created_at DESC）。
    """
    stmt = select(CoolingTowerResult).where(
        CoolingTowerResult.project_id == project_id,
    )
    if sign_status_filter:
        stmt = stmt.where(
            CoolingTowerResult.sign_status.in_(sign_status_filter)
        )
    if standard_profile_code:
        stmt = stmt.where(
            CoolingTowerResult.standard_profile_code == standard_profile_code
        )
    stmt = (
        stmt.order_by(CoolingTowerResult.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_cool_tower_result(
    session: AsyncSession,
    *,
    record_id: uuid.UUID,
    project_id: uuid.UUID | None = None,
) -> CoolingTowerResult | None:
    """按 record_id 取 CoolingTowerResult（GET detail）。

    Args:
        session: async SQLAlchemy session。
        record_id: CoolingTowerResult.cooling_tower_id（PK UUID）。
        project_id: 项目 ID（可选；ACL 强制 project 隔离）。

    Returns:
        CoolingTowerResult 或 None（不存在 / 项目隔离不匹配时）。
    """
    stmt = select(CoolingTowerResult).where(
        CoolingTowerResult.cooling_tower_id == record_id
    )
    if project_id is not None:
        stmt = stmt.where(CoolingTowerResult.project_id == project_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def update_cool_tower_result(
    session: AsyncSession,
    *,
    record_id: uuid.UUID,
    payload: dict,
    project_id: uuid.UUID | None = None,
) -> CoolingTowerResult | None:
    """更新 CoolingTowerResult 业务字段（PATCH）。

    仅 DRAFT / CHANGE_PENDING 状态可改（CHECKED / IN_APPROVAL /
    REVERSAL_PENDING 等锁定态拒绝更新，避免评审中数据漂移）。

    注：**重算 record_hash**（P9A-4 D0 裁决 R4）—— 不重算的话
    ADR-0048 §⑥ 的 record_hash 分支永远走「放行」⇒ 丢失更新检测不到。
    sign_status 流由专用的 change_pending_flow / state_machine 服务接管，
    **那条路径不得重算**（状态流转会让客户端基线失效 ⇒ 假 409）。

    Args:
        session: async SQLAlchemy session。
        record_id: CoolingTowerResult.cooling_tower_id。
        payload: 待更新字段 dict（仅业务字段；溯源 / PK / mixin 必填不可写）。
        project_id: 项目 ID（可选；ACL 隔离）。

    Returns:
        CoolingTowerResult（更新后）或 None（不存在 / 隔离不匹配）。

    Raises:
        CoolTowerPersistInputError: 当前 sign_status 不允许 PATCH
            （CHECKED 等锁定态）。
    """
    record = await get_cool_tower_result(
        session, record_id=record_id, project_id=project_id
    )
    if record is None:
        return None
    if record.sign_status not in (
        RecordSignStatus9.DRAFT,
        RecordSignStatus9.CHANGE_PENDING,
    ):
        raise CoolTowerPersistInputError(
            f"sign_status={record.sign_status.value} 不允许 PATCH"
            "（仅 DRAFT/CHANGE_PENDING 可改）",
            code="COOL_TOWER_PERSIST_SIGN_STATUS_LOCKED",
        )

    # ⚠️ **批 S2j · TODO-271**：**先算后写** —— 改了入参 ⇒ **重算**
    # ⇒ ⇒ ⇒ 提交值与重算值不一致 ⇒ **409**（且**不落库**）。
    # ⚠️ 合并值 = 行内现值被 payload 覆盖后的结果（PATCH 只带**变化的**字段）。
    # ⚠️ 基准取**行自带**的 `atmosphere_pa`（与落库时同源 ⇒ 值自洽）；
    # ⇒ ⇒ ⇒ 存量行（NULL）⇒ 回落到项目当前基准。
    merkel_touched = any(
        k in payload for k in (*_MERKEL_INPUT_KEYS, "merkel_integral")
    )
    p_atm = record.atmosphere_pa
    if merkel_touched and p_atm is None:
        # ⚠️ **只在真的碰 merkel 时**才去查项目基准（否则多一次无谓的 DB 往返）。
        p_atm, _src = await resolve_atmosphere_basis(session, record.project_id)
    merged_inputs = {
        k: payload.get(k, getattr(record, k, None)) for k in _MERKEL_INPUT_KEYS
    }
    merkel_value, merkel_touched = _compute_merkel_value(
        values=merged_inputs,
        submitted=payload.get("merkel_integral"),
        p_atm_pa=p_atm if p_atm is not None else 0.0,
        touched=merkel_touched,
    )

    # 白名单过滤 + 直接 setattr
    for k, v in payload.items():
        if k in _COOLTOWER_UPDATE_FIELDS:
            setattr(record, k, v)
    if merkel_touched:
        # ⚠️ **落库的值 = 服务端算的**（客户端传值只用于**校验**，不用于落库）。
        record.merkel_integral = merkel_value
    record.updated_at = datetime.now(UTC)
    # 并发令牌随内容重算（ADR-0048 §⑥ 的 record_hash 分支靠它才有意义）
    record.record_hash = compute_record_hash(record)
    stamp_hash_snapshot(record)
    await session.commit()
    await session.refresh(record)
    return record


async def soft_delete_cool_tower_result(
    session: AsyncSession,
    *,
    record_id: uuid.UUID,
    project_id: uuid.UUID | None = None,
) -> bool:
    """软删除 CoolingTowerResult（DELETE → sign_status=OBSOLETE）。

    软删而非物理删除（SPEC §3.2.3 P6-FLR-004 审计要求）：
    sign_status=OBSOLETE + stale_resolution_path='COOL_TOWER_RESULT_SOFT_DELETE'
    标记被 list 过滤（DRAFT/CHECKED 默认 filter 排除 OBSOLETE）。

    Args:
        session: async SQLAlchemy session。
        record_id: CoolingTowerResult.cooling_tower_id。
        project_id: 项目 ID（可选；ACL 隔离）。

    Returns:
        True 软删成功；False 不存在 / 隔离不匹配。
    """
    record = await get_cool_tower_result(
        session, record_id=record_id, project_id=project_id
    )
    if record is None:
        return False
    record.sign_status = RecordSignStatus9.OBSOLETE
    record.stale_resolution_path = "COOL_TOWER_RESULT_SOFT_DELETE"
    record.updated_at = datetime.now(UTC)
    await session.commit()
    return True


__all__ = [
    "CoolTowerPersistInputError",
    "CoolTowerMerkelMismatchError",
    "save_cool_tower_result",
    "list_cool_tower_results",
    "get_cool_tower_result",
    "update_cool_tower_result",
    "soft_delete_cool_tower_result",
]