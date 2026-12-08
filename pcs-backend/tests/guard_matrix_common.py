"""守卫矩阵的**共用件**（S1 · request-pid 与 S2 · record-scoped 共用）。

## ⚠️ 为什么单独成模块（而不是塞进 S1 的测试文件里）

S2 的测试文件要引用「S1 算出来的**剩余**端点」，
而 S1 的测试文件要引用「S2 **已经覆盖掉**的端点」
⇒ ⇒ ⇒ 两边都 import 对方 ⇒ ⇒ ⇒ **import 环**
⇒ ⇒ ⇒ pytest 的收集顺序决定谁先拿到**半成品**模块
⇒ ⇒ ⇒ ⇒ **偶发失败**（而且难查）。

⇒ ⇒ ⇒ 所以「**共用的数据**」放这里 ⇒ ⇒ ⇒ 两边都只 import 这**一个方向**。

## ⚠️ 为什么 S2 需要**真的造记录种子**（bug-2198）

S1 的两条断言是「**无权 ⇒ 404**」+「**有权 ⇒ 非 404**」。
⇒ ⇒ ⇒ 但对**记录级**端点（项目从**记录**反查）⇒ ⇒ ⇒
守卫抛的 404 与端点自己抛的「记录不存在」404 **逐字同形**
⇒ ⇒ ⇒ 只看状态码**分不出**「被守卫拒绝」与「记录不存在」
⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ **测了等于没测**。

⇒ ⇒ ⇒ S2 的做法：**记录必须真的存在**
⇒ ⇒ ⇒ 无权 ⇒ 404 ⇒ ⇒ ⇒ 此时 404 **只能**来自守卫（记录明明在）
⇒ ⇒ ⇒ 有权 ⇒ 非 404 ⇒ ⇒ ⇒ 断言**才有牙**。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

#: **兜底角色候选**（**不含** `SYSTEM_ADMIN`）。
#:
#: ⚠️ **为什么不能是 `SYSTEM_ADMIN`**：它会 **bypass** 项目守卫
#: ⇒ ⇒ ⇒ 「无权 ⇒ 404」恒绿 ⇒ ⇒ ⇒ **测试自己把守卫关掉了**。
#:
#: ⚠️ **为什么要多个候选**：**角色闸在项目守卫之前**
#: ⇒ ⇒ ⇒ 挑错角色 ⇒ ⇒ ⇒ 403 **盖住** 404 ⇒ ⇒ ⇒ 越权断言变 no-op
#: ⇒ ⇒ ⇒ 矩阵改为**运行时探测**：挨个试 ⇒ 遇到角色闸就换下一个。
ROLE_CANDIDATES: tuple[str, ...] = (
    "DESIGNER",
    "PROCESS_CONTROLLER",
    "REVIEWER",
    "APPROVER",
    "CHECKER",
    "VIEWER",
)


@dataclass(frozen=True)
class S2Spec:
    """**一个** record-scoped 端点的种子规格。

    Attributes:
        method: HTTP 方法
        path: 路径模板（**含** `{param}` 占位）
        param: 路径参数名（占位符的名字）
        model: ORM 模型（种子直接插这一行）
        pk_attr: 主键属性名（读回插进去的 id）
        fields: **除** `project_id` / `workspace_id` 之外的必填列
        body: 请求体（PATCH 等需要时）
        positive_status: 正向对照期望的状态码（`None` = 只要**非** 404）
    """

    method: str
    path: str
    param: str
    model: Any
    pk_attr: str
    fields: dict[str, Any] = field(default_factory=dict)
    body: dict[str, Any] | None = None
    positive_status: int | None = None
    #: 该表**有没有** `workspace_id` 列（`CostEstResult` 没有 ⇒ 不传）。
    workspace: bool = True

    @property
    def key(self) -> tuple[str, str]:
        return (self.method, self.path)


# ---------------------------------------------------------------------------
# S2 种子规格（**数据** ⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`）
# ---------------------------------------------------------------------------


def _specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **结果表族**（6 族 × GET/PATCH/DELETE = 18）+ `util` 1 条 = **19**。

    ⚠️ 全部是「**记录级**」⇒ ⇒ ⇒ 项目从**记录行**反查
    ⇒ ⇒ ⇒ 必须**造真的记录种子** ⇒ ⇒ ⇒ 否则 404 分不清来源。

    ⚠️ 本函数是**数据**（不是断言）⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`
    ⇒ ⇒ ⇒ 而 `S2_COVERED`（S1 台账要减掉的那份）由本表**派生** ⇒ ⇒ ⇒ 不会漂。
    """
    from app.models.calc import (
        CoolingTowerResult,
        CostEstResult,
        FiltrationResult,
        FlareSystemResult,
        OpenChannelResult,
        PsychroResult,
    )
    from app.models.util import UtilResults

    out: list[S2Spec] = []

    def add(
        prefix: str,
        model: Any,
        pk: str,
        param: str,
        fields: dict[str, Any],
        body: dict[str, Any] | None = None,
        workspace: bool = True,
    ) -> None:
        for method in ("GET", "PATCH", "DELETE"):
            out.append(
                S2Spec(
                    method=method,
                    path=f"{prefix}/{{{param}}}",
                    param=param,
                    model=model,
                    pk_attr=pk,
                    fields=dict(fields),
                    body=body,
                    workspace=workspace,
                )
            )

    add(
        "/cool-tower/results",
        CoolingTowerResult,
        "cooling_tower_id",
        "record_id",
        {"calc_type": "DESIGN", "tag_number": "CT-S2-001"},
        body={"tower_type": "DRY"},
    )
    add(
        "/psychro/results",
        PsychroResult,
        "psychro_id",
        "record_id",
        {"calc_type": "COOLING_COIL", "tag_number": "PSY-S2-001"},
        body={"humidity_ratio_kg_kg": 0.01},
    )
    add(
        "/flare/results",
        FlareSystemResult,
        "flare_id",
        "record_id",
        {"calc_type": "HEADER", "tag_number": "FL-S2-001"},
        body={"header_diameter_mm": 100.0},
    )
    add(
        "/filtration/results",
        FiltrationResult,
        "filter_id",
        "result_id",
        {
            "filter_type": "MULTIMEDIA",
            "media_type": "SAND",
            "area": 1.0,
            "cycle_time": 1.0,
            "pressure_drop": 1.0,
            "tag_number": "FLT-S2-001",
        },
        body={"area": 2.0},
    )
    add(
        "/open-channel/results",
        OpenChannelResult,
        "open_channel_id",
        "result_id",
        {
            "channel_type": "RECT",
            "cross_section_json": {},
            "flow_rate": 1.0,
            "depth": 1.0,
            "velocity": 1.0,
            "slope": 0.001,
            "tag_number": "OC-S2-001",
        },
        body={"depth": 2.0},
    )
    add(
        "/cost-est/results",
        CostEstResult,
        "cost_est_id",
        "result_id",
        {
            "equipment_id": uuid.uuid4(),
            "estimated_cost": 1000.0,
            "cost_index_year": 2024,
            # ⚠️ `CostEstResult.created_at` **可空且无默认** ⇒ 必须显式给
            # ⇒ ⇒ ⇒ 否则响应模型校验 500（`created_at` 是**必填**字段）。
            "created_at": datetime.now(UTC),
        },
        body={"estimated_cost": 2000.0},
        workspace=False,
    )
    # ⚠️ `UtilResults` **没有** workspace/project 之外的必填列
    out.append(
        S2Spec(
            method="GET",
            path="/util/results/{util_result_id}",
            param="util_result_id",
            model=UtilResults,
            pk_attr="util_result_id",
            fields={"consumption_json": {}},
        )
    )
    return out


#: **S2 种子规格表**（模块级 ⇒ ⇒ ⇒ 两边都能 import）。
S2_SPECS: list[S2Spec] = _specs()


#: **S2 已覆盖的端点** ⇒ ⇒ ⇒ S1 的「剩余台账」会把它**减掉**。
#:
#: ⚠️ 这是**数据**（不是断言）⇒ ⇒ ⇒ 断言在 `test_guard_matrix_s2.py`。
S2_COVERED: frozenset[tuple[str, str]] = frozenset(
    spec.key for spec in S2_SPECS
)


async def seed_project_workspace(
    db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID, owner: uuid.UUID
) -> None:
    """建 **workspace + project**（result 表的 `workspace_id` 是 NOT NULL）。

    ⚠️ **顺序**：先建 workspace（`project_id` 可空）⇒ 再建 project
    （`workspace_id` **NOT NULL** ⇒ 必须回填）⇒ 最后把 workspace 挂回 project。
    """
    from app.models.project import Project, Workspace

    ws = Workspace(
        workspace_id=workspace_id,
        workspace_type="FORMAL",
        owner_id=owner,
        project_id=None,
        name="matrix-s2-ws",
    )
    db.add(ws)
    db.add(
        Project(
            project_id=project_id,
            workspace_id=workspace_id,
            project_no=f"S2-{project_id.hex[:8]}",
            project_name="matrix-s2",
            owner_company="co",
            location="loc",
            project_type="CHEMICAL",
            design_phase="DESIGN",
        )
    )
    await db.flush()
    ws.project_id = project_id
    await db.flush()


def token_subject(method: str, path: str) -> str:
    """稳定的 token subject ⇒ ⇒ ⇒ 稳定的 `user_id`（uuid5(sub)）。"""
    return f"matrix-s2-{method}-{path}"


def user_id_of(method: str, path: str) -> uuid.UUID:
    """`token_subject` ⇒ ⇒ ⇒ `user_id`（uuid5）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, token_subject(method, path))
