"""守卫矩阵的**框架件**（`S2Spec` + 种子构造 + URL/请求体构造）。

## ⚠️ 为什么框架件要**单独成模块**（而不是塞进 `guard_matrix_common.py`）

批 S2e 起，种子规格分**三个文件**：

| 模块 | 内容 | 依赖方向 |
|---|---|---|
| `guard_matrix_spec.py`（本文件） | **框架**：`S2Spec` + 构造器 | 不依赖任何规格模块 |
| `guard_matrix_common.py` | 批 S2~S2d 的 **54** 条规格 | → 本文件 |
| `guard_matrix_s2e_specs.py` | 批 S2e 的 **25** 条规格 | → 本文件 |

⇒ ⇒ ⇒ **依赖是单向的**（规格 → 框架）⇒ ⇒ ⇒ **没有 import 环**
⇒ ⇒ ⇒ 与 `guard_matrix_common.py` 顶部那段 docstring 记的教训一致
⇒ ⇒ ⇒ （S1 与 S2 互引 ⇒ 成环 ⇒ 偶发失败）。

## ⚠️ 批 S2e 补的三个能力（原先的框架**表达不了**这三类种子）

1. **请求体里带记录 id**（`flash` 的 `stream_id` · `cost-est` 的 `equipment_id`
   · `sep-equip` 的 `source_stream_id`）⇒ ⇒ ⇒ `body_from_pk`。
2. **一条端点要**别的记录**做种子**（`deliverables` 要 `SignatureMatrix`
   ⇒ `ProjectSignatureMatrixBinding` ⇒ `Deliverable` ⇒ `DeliverableVersion`）
   ⇒ ⇒ ⇒ `pre_seeds` / `post_seeds`（带**引用**关系）。
3. **「零写入」要数的表 ≠ 种子那张表**（`cost-est` 写 `CostEstResult`
   而种子是 `EquipmentList`；`flash` 写 `FlashResult` 而种子是 `Stream`）
   ⇒ ⇒ ⇒ `zero_write_model`。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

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
class S2AuxSeed:
    """一条**额外**的种子行（主记录**之外**）。

    ## 为什么需要它（批 S2e）

    有一类端点，**主记录不是唯一需要造的**：

    - `deliverables` 族：`Deliverable.matrix_id` 是 **NOT NULL + FK**
      ⇒ ⇒ ⇒ 必须先有 `SignatureMatrix`；
      而 `issue` 还要 `ProjectSignatureMatrixBinding`
      （否则 `_assert_matrix_bound` ⇒ 409）；
      `sign-step` 的请求体里要 `DeliverableVersion.version_id`
      ⇒ ⇒ ⇒ **一条链**。
    - `cost-est` 族：主记录是 `EquipmentList`（守卫从它反查项目）。
    - `equipment-list/{id}/sync`：请求体里的 `source_record_id`
      ⇒ ⇒ ⇒ 要一条 `PumpResult`（CHECKED）。

    Attributes:
        name: 逻辑名（请求体可用 `body_from_aux` 引用它）
        model: ORM 模型
        pk_attr: 主键属性名
        fields: 列值（`refs` 里点名的列稍后替换）
        refs: 列名 ⇒ 引用的种子名（`"main"` = 主记录 · 另一个 aux 的 `name`）
        scope: 是否按「模型有没有这一列」**自动**注入
            `project_id` / `workspace_id`
    """

    name: str
    model: Any
    pk_attr: str
    fields: dict[str, Any] = field(default_factory=dict)
    refs: dict[str, str] = field(default_factory=dict)
    scope: bool = True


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
        fixed_params: **固定**的路径参数（`{module}` = `PipingResult` 等）
        guard_code: **守卫**抛的 404 的业务错误码（`None` = 只断状态码）
        query: **固定**的 query 参数（值不由种子决定）
        query_from_seed: query 参数名 ⇒ 值取自**种子**（`workspace_id` 等）
        query_from_pk: query 参数名 ⇒ 值取自**记录的 PK**（`util_result_id` 等）
        body_from_seed: 请求体字段名 ⇒ 值取自**种子**（`project_id` 等）
        body_from_pk: 请求体字段名 ⇒ 值取自**记录的 PK**（`stream_id` 等）
        body_from_aux: 请求体字段名 ⇒ 值取自**某条 aux 种子**的 PK
        pre_seeds: 主记录**之前**造的种子行（FK 前置）
        post_seeds: 主记录**之后**造的种子行（引用主记录）
        main_refs: 主记录的列 ⇒ 值取自**某条 aux 种子**的 PK
            （`Deliverable.matrix_id` ← `SignatureMatrix.matrix_id`）
        zero_write: 「零写入」怎么断（`row` · `count` · `row+count`）
        zero_write_model: 「零写入」断**行数**时数的**表**（默认 = `model`）
        pk_from_workspace: 主记录**就是**种子里的那个 workspace
        prepare: 额外的**前置动作**（测试侧钩子）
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
    #: **固定**路径参数（值不由种子决定 ⇒ 每次请求都一样）。
    fixed_params: dict[str, str] = field(default_factory=dict)
    #: 守卫 404 的**业务错误码** ⇒ ⇒ ⇒ 负向断言可以断「404 **且**码是它」
    #: ⇒ ⇒ ⇒ 业务自己抛的 404（码不同）**混不进来** ⇒ ⇒ ⇒ 断言有牙。
    guard_code: str | None = None
    #: **固定**的 query 参数（值不由种子决定 ⇒ 每次请求都一样）。
    query: dict[str, str] = field(default_factory=dict)
    #: query 参数名 ⇒ 值取自**种子**（`workspace_id` 等）⇒ ⇒ ⇒ 守卫判据在**工作区**上时用它。
    query_from_seed: tuple[str, ...] = ()
    #: query 参数名 ⇒ 值取自**记录的 PK**（`util_result_id` 等）
    #: ⇒ ⇒ ⇒ 端点用 query 里的 id 去**取那条记录** ⇒ ⇒ ⇒ 不传 ⇒ 端点会走
    #: ⇒ ⇒ 「最新一条」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**记录上 ⇒ ⇒ ⇒ 断言失真。
    query_from_pk: tuple[str, ...] = ()
    #: 请求体字段名 ⇒ 值取自**种子**（`project_id` 等）。
    body_from_seed: dict[str, str] = field(default_factory=dict)
    #: 请求体字段名 ⇒ 值取自**记录的 PK**（`stream_id` · `equipment_id` 等）。
    body_from_pk: tuple[str, ...] = ()
    #: 请求体字段名 ⇒ 值取自**某条 aux 种子**的 PK（键 = aux 的 `name`）。
    body_from_aux: dict[str, str] = field(default_factory=dict)
    #: 主记录**之前**造的种子行（FK 前置）。
    pre_seeds: tuple[S2AuxSeed, ...] = ()
    #: 主记录**之后**造的种子行（引用主记录）。
    post_seeds: tuple[S2AuxSeed, ...] = ()
    #: 主记录的列 ⇒ 值取自**某条 aux 种子**的 PK（键 = aux 的 `name`）
    #: ⇒ ⇒ ⇒ （`Deliverable.matrix_id` ← `SignatureMatrix.matrix_id`
    #: ⇒ ⇒ ⇒ **NOT NULL + FK** ⇒ ⇒ ⇒ 不先造矩阵就造不出交付物）。
    main_refs: dict[str, str] = field(default_factory=dict)
    #: 「零写入」的断法：`row` = 种子行的**全部列快照**不变（改现有行）；
    #: `count` = 该表的**行数**不变（**新建**行 ⇒ 快照法看不见）；
    #: `row+count` = 两者都断（种子行被改 **且** 别的表被新建）。
    zero_write: str = "row"
    #: 「零写入」断**行数**时数的**表**（默认 = `model`）
    #: ⇒ ⇒ ⇒ 写面落库表 ≠ 种子表时必须显式给（`cost-est` 写 `CostEstResult`）。
    zero_write_model: Any = None
    #: 主记录**就是** `seed_project_workspace` 造出来的那个 workspace
    #: ⇒ ⇒ ⇒ `GET /workspaces/{workspace_id}`（工作区的 PK 是 workspace_id）。
    pk_from_workspace: bool = False
    #: 额外的**前置动作**（测试侧钩子）：`async def prepare(db, project_id, workspace_id)`
    #: ⇒ ⇒ ⇒ **返回一行 ORM** ⇒ ⇒ ⇒ 那一行就是**主记录**（框架不再自己造）
    #: ⇒ ⇒ ⇒ **返回 `None`** ⇒ ⇒ ⇒ 框架按 `model` + `fields` 照常造主记录。
    #:
    #: ⚠️ **为什么要这条**：有些主记录**没法用 ORM 直造**
    #: ⇒ ⇒ ⇒ `Stream`（要 `StreamService.create` 才能有可计算的组分/状态点）
    #: ⇒ ⇒ ⇒ `ReportFile` 的磁盘文件（要在存储根里落一个真文件）。
    prepare: Any = None
    #: 端点形状：`record`（默认 · 一条记录 ⇒ 守卫抛 **404**）
    #: ⇒ ⇒ ⇒ `batch`（批量 ⇒ 守卫以**失败项**表达 ⇒ 整体 **404**）。
    #:
    #: ⚠️ **为什么批量端点要单独一档**（批 S2g）：`POST /streams/batch-submit`
    #: ⇒ ⇒ ⇒ 跨项目条目按「不存在」处理 ⇒ 表达成 `failed[]` 里的一条
    #: ⇒ ⇒ ⇒ 整体是 **404**；`POST /equipment-list/bulk-sync` ⇒ **404** + `failed[]`
    #: ⇒ ⇒ ⇒ ⇒ 「无权 ⇒ **抛** 404」这条断言在批量端点上**恒不成立**
    #: ⇒ ⇒ ⇒ ⇒ 断言必须改成「**我们那条**落在 `failed` 里 + 码对得上」
    #: ⇒ ⇒ ⇒ ⇒（**整体**状态码是 404 ⇒ 见 `batch_status`）。
    mode: str = "record"
    #: **批量**模式的请求体构造器：`def (pk, aux_pks, seeded) -> dict`
    #: ⇒ ⇒ ⇒ 为什么要有：批量请求体是**列表**（`stream_ids` / `entries`）
    #: ⇒ ⇒ ⇒ ⇒ 现有的 `body_from_pk` 只能填**标量**字段。
    body_builder: Any = None
    #: **批量**模式：整体期望状态码（**404** —— 与单对象端点同口径）。
    batch_status: int = 404
    #: **批量**模式：失败项里「码」字段名（`reason` / `error_code`）。
    batch_fail_code_field: str = "reason"
    #: **批量**模式：失败项里的**期望码**（守卫抛的那个）。
    batch_fail_code: str = ""
    #: **批量**模式：失败项里「记录 id」的路径
    #: ⇒ ⇒ ⇒ （`("stream_id",)` / `("entry", "source_record_id")`）。
    batch_fail_id_path: tuple[str, ...] = ()
    #: **显式**指定角色候选（默认 = `ROLE_CANDIDATES` ⇒ ⇒ ⇒ **不含**
    #: `SYSTEM_ADMIN`）。
    #:
    #: ⚠️ **什么时候必须显式给**（批 S2h）：端点的**角色闸只允许**
    #: `SYSTEM_ADMIN`（如 `DELETE /equipment-list/{id}`）
    #: ⇒ ⇒ ⇒ 兜底角色挨个试 ⇒ 每个都撞 403 ⇒ ⇒ ⇒ 探针把最后一个 403
    #: 当成业务响应 ⇒ ⇒ ⇒ 「无权 ⇒ 404」断言**恒红**。
    #:
    #: ⚠️ **为什么这里可以用 `SYSTEM_ADMIN`**：兜底角色**故意不含**它
    #: ⇒ ⇒ ⇒ 因为它会 **bypass**「按角色判归属」的守卫 ⇒ ⇒ ⇒ 断言恒绿。
    #: ⇒ ⇒ ⇒ **但**守卫若是 `UserProjectService.check_user_project_access`
    #: ⇒ ⇒ ⇒ 那个函数**只查 `user_projects` 行**（docstring 明写）
    #: ⇒ ⇒ ⇒ `SYSTEM_ADMIN` **不会** bypass ⇒ ⇒ ⇒ 断言**仍然有牙**
    #: ⇒ ⇒ ⇒ ⇒ 顺便证明「这守卫对 admin 也不放行」。
    roles: tuple[str, ...] = ()

    @property
    def key(self) -> tuple[str, str]:
        return (self.method, self.path)


# ---------------------------------------------------------------------------
# 种子
# ---------------------------------------------------------------------------


def _has_column(model: Any, name: str) -> bool:
    """该模型**有没有**这一列（用于自动注入 `project_id` / `workspace_id`）。"""
    return name in model.__mapper__.columns.keys()


async def seed_project_workspace(
    db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID, owner: uuid.UUID
) -> Any:
    """建 **workspace + project**（result 表的 `workspace_id` 是 NOT NULL）。

    ⚠️ **顺序**：先建 workspace（`project_id` 可空）⇒ 再建 project
    （`workspace_id` **NOT NULL** ⇒ 必须回填）⇒ 最后把 workspace 挂回 project。

    ⚠️ **批 S2e 追加**：**返回那个 `Workspace` 行**
    ⇒ ⇒ ⇒ 因为 `GET /workspaces/{workspace_id}` 的主记录**就是**它
    ⇒ ⇒ ⇒ （`pk_from_workspace=True` ⇒ 框架不再另造主记录）。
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
    return ws


async def seed_aux_row(
    db: Any,
    aux: S2AuxSeed,
    *,
    resolved: dict[str, uuid.UUID],
    project_id: uuid.UUID,
    workspace_id: uuid.UUID,
) -> uuid.UUID:
    """造一条 aux 种子行 ⇒ ⇒ ⇒ 返回它的 PK。

    ⚠️ **引用**（`refs`）：列值可以是**别的种子行的 PK**
    ⇒ ⇒ ⇒ `Deliverable.matrix_id` ← `SignatureMatrix.matrix_id` 这类 FK
    ⇒ ⇒ ⇒ 造的行顺序必须**先被引用的、后引用别人的**。
    """
    fields = dict(aux.fields)
    for col, source in aux.refs.items():
        if source == "main":
            if "main" not in resolved:
                raise KeyError(f"{aux.name}.{col} 引用了 main，但 main 还没造")
            fields[col] = resolved["main"]
        else:
            if source not in resolved:
                raise KeyError(f"{aux.name}.{col} 引用了未造的 {source}")
            fields[col] = resolved[source]
    if aux.scope:
        if _has_column(aux.model, "project_id"):
            fields.setdefault("project_id", project_id)
        if _has_column(aux.model, "workspace_id"):
            fields.setdefault("workspace_id", workspace_id)
    row = aux.model(**fields)
    db.add(row)
    await db.flush()
    return getattr(row, aux.pk_attr)


# ---------------------------------------------------------------------------
# 种子构造器（框架件 · 批 S2g 起）
# ---------------------------------------------------------------------------


def prepare_stream(*, status: str = "CHECKED", with_state_point: bool = False) -> Any:
    """⇒ ⇒ ⇒ 造一条物流（`Stream`）⇒ ⇒ ⇒ 返回它（**可带一个状态点**）。

    ## ⚠️ **为什么不能用 ORM 直造**

    `StreamService.create` 才会做 **SIM-3 物性补全** ⇒ ⇒ ⇒ 直造的行缺
    组分/物性 ⇒ ⇒ ⇒ 端点的组成门禁与物性端点会**假红**。

    ## ⚠️ `status` 为什么**必填**

    六个状态机端点各有**不同的源态**（`DRAFT` / `IN_APPROVAL` / `CHECKED` /
    `CHANGE_PENDING`）⇒ ⇒ ⇒ 正向对照要真的走完转移 ⇒ ⇒ ⇒ 源态错了就是 422。

    ## ⚠️ `with_state_point` 为什么在**框架**里而不是规格里

    状态点**没有** `project_id` / `workspace_id` 列（bug-067）⇒ ⇒ ⇒
    它的项目归属只能**经物流**解析 ⇒ ⇒ ⇒ 必须与物流**一起**造。
    """
    from app.core.enums import StreamSignStatus
    from app.schemas.stream import StreamCreate
    from app.services.stream_service import StreamService

    async def _prepare(db: Any, project_id: uuid.UUID, workspace_id: uuid.UUID) -> Any:
        sp, _report = await StreamService.create(
            db,
            StreamCreate(
                project_id=project_id,
                workspace_id=workspace_id,
                stream_name=f"S-MX-{uuid.uuid4().hex[:8]}",
                case_type="NORMAL",
                data_mode="CHEMICAL",
                source_type="MANUAL",
                temp=80.0,
                press=0.2,
                phase="LIQUID",
                mass_flow=1000.0,
                composition_json={"74-98-6": 0.3, "106-97-8": 0.7},
            ),
            actor=uuid.uuid4(),
        )
        sp.sign_status = StreamSignStatus(status)
        await db.commit()
        await db.refresh(sp)
        if not with_state_point:
            return sp
        # ⚠️ 状态点**没有** `workspace_id`（bug-067）⇒ ⇒ ⇒ 只给 `stream_id`。
        from app.schemas.stream import StreamStatePointCreate

        state_point, _ = await StreamService.create_state_point(
            db,
            sp.stream_id,
            StreamStatePointCreate(
                stream_id=sp.stream_id,
                state_label="MX 设计工况",
                case_type="NORMAL",
                temp=80.0,
                press=0.2,
                phase="LIQUID",
                mass_flow=1000.0,
                composition_json={"74-98-6": 0.3, "106-97-8": 0.7},
                source_type="MANUAL",
            ),
            actor=uuid.uuid4(),
        )
        await db.commit()
        await db.refresh(state_point)
        return state_point

    return _prepare


# ---------------------------------------------------------------------------
# 构造器
# ---------------------------------------------------------------------------


def token_subject(method: str, path: str) -> str:
    """稳定的 token subject ⇒ ⇒ ⇒ 稳定的 `user_id`（uuid5(sub)）。"""
    return f"matrix-s2-{method}-{path}"


def user_id_of(method: str, path: str) -> uuid.UUID:
    """`token_subject` ⇒ ⇒ ⇒ `user_id`（uuid5）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, token_subject(method, path))


def build_url(
    spec: S2Spec,
    pk: uuid.UUID,
    seeded: dict[str, uuid.UUID] | None = None,
) -> str:
    """⇒ ⇒ ⇒ 完整 URL（主键占位符 + **固定**占位符 + **query** 都替换掉）。

    ⚠️ `{module}` 这类**固定**占位符（`PipingResult`）**不随种子变**
    ⇒ ⇒ ⇒ 必须由 `spec.fixed_params` 提供 ⇒ ⇒ ⇒ 否则 URL 里会留下
    ⇒ ⇒ ⇒ 花括号 ⇒ ⇒ ⇒ FastAPI 直接 422 ⇒ ⇒ ⇒ 断言看起来「绿」其实没打到守卫。

    ⚠️ `query_from_seed` 里的参数（`workspace_id`）**必须**真的填上
    ⇒ ⇒ ⇒ 否则 FastAPI 422（`workspace_id` 是**必填** query）⇒ ⇒ ⇒ 断言同样假绿。

    ⚠️ `query_from_pk` 里的参数（`util_result_id`）是**可选** query
    ⇒ ⇒ ⇒ 不传 ⇒ 端点走「**最新一条**」分支 ⇒ ⇒ ⇒ 守卫判据落在**别人的**行上
    ⇒ ⇒ ⇒ 断言失真 ⇒ ⇒ ⇒ 必须显式填成**种子那一条**的 id。
    """
    url = spec.path.replace("{" + spec.param + "}", str(pk))
    for name, value in spec.fixed_params.items():
        url = url.replace("{" + name + "}", value)
    query: dict[str, str] = dict(spec.query)
    for name in spec.query_from_seed:
        if seeded is None or name not in seeded:
            raise KeyError(f"{spec.method} {spec.path} 缺种子值 {name}")
        query[name] = str(seeded[name])
    for name in spec.query_from_pk:
        query[name] = str(pk)
    if query:
        url = f"{url}?{urlencode(query)}"
    return "/api/v1" + url


def build_body(
    spec: S2Spec,
    seeded: dict[str, uuid.UUID] | None = None,
    pk: uuid.UUID | None = None,
    aux_pks: dict[str, uuid.UUID] | None = None,
) -> dict[str, Any] | None:
    """⇒ ⇒ ⇒ 请求体（**种子派生**的字段填进去）。

    ⚠️ `POST /records/piping` 的 `payload["project_id"]` **必须**等于
    **工作区实际挂的项目** ⇒ ⇒ ⇒ 否则端点抛 400（请求自相矛盾）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 正向对照会**假红**（看着像守卫坏了）⇒ ⇒ ⇒ 所以从种子取。

    ⚠️ **批 S2e 新增两种来源**：
    - `body_from_pk` ⇒ 请求体里带**这条记录自己的 id**
      （`flash` 的 `stream_id` · `cost-est` 的 `equipment_id`）
    - `body_from_aux` ⇒ 请求体里带**另一条种子行**的 id
      （`deliverables/sign-step` 的 `version_id`）

    ⚠️ **批 S2g 新增第三种**：`body_builder` ⇒ 请求体整体由**构造器**给
    ⇒ ⇒ ⇒ 批量端点的体是**列表**（`stream_ids` / `entries`）
    ⇒ ⇒ ⇒ ⇒ 上面两种「标量字段」的机制**表达不了**。
    """
    if spec.body_builder is not None:
        return spec.body_builder(pk, aux_pks, seeded)
    if spec.body is None:
        return None
    body: dict[str, Any] = dict(spec.body)
    for body_field, seed_key in spec.body_from_seed.items():
        if seeded is None or seed_key not in seeded:
            raise KeyError(f"{spec.method} {spec.path} 缺种子值 {seed_key}")
        body[body_field] = str(seeded[seed_key])
    if spec.body_from_pk:
        if pk is None:
            raise KeyError(f"{spec.method} {spec.path} 缺主键（body_from_pk）")
        for body_field in spec.body_from_pk:
            body[body_field] = str(pk)
    for body_field, aux_name in spec.body_from_aux.items():
        if not aux_pks or aux_name not in aux_pks:
            raise KeyError(f"{spec.method} {spec.path} 缺 aux 种子 {aux_name}")
        body[body_field] = str(aux_pks[aux_name])
    return body
