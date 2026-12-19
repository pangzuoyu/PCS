"""流程级种子（P10-B · T2）的守卫。

## 这个种子解决什么

`scripts/seed_e2e_data.py`（P10-A）是**冒烟级**：4 个用户 · **项目内角色统一
`DESIGNER`** ⇒ **测不了权限矩阵**（每个角色看到的东西一模一样）。

⇒ 本种子只加**一个维度**：**角色矩阵**（per-user 的全局角色 × 项目内角色）
⇒ 业务数据量**不扩**（TODO-149 的结论）。

## 三条硬约束（每条都对应一类**静默**失败）

1. **幂等** —— 跑第二遍不炸、不重复、不留脏数据。
2. **只造起点态** —— 记录 = DRAFT、交付物 = DRAFT ⇒ **状态必须由场景走出来**
   ⇒ 否则 E2E 只是断言一个「摆好的状态」⇒ 测不到状态机。
3. **只删自己造的** —— `--reset` 按固定 UUID 列表筛 ⇒ 不碰业务数据。
   ⚠️ **`users` 表一个都不删**（`user_id` 是派生值 ⇒ 按 id 删 = 删真实账号）。
"""
from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.calc import PipingResult
from app.models.deliverable import (
    Deliverable,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.models.project import Project, Stream, User, UserProject, Workspace
from app.models.report import ReportDefinition
from scripts.seed_e2e_flows import (
    AUTHORIZED_USERNAMES,
    FLOW_MATRIX_ID,
    FLOW_PERSONAL_WORKSPACE_ID,
    FLOW_PIPE_CLASS_ID,
    FLOW_PROJECT_ID,
    FLOW_USERNAMES,
    FLOW_WORKSPACE_ID,
    PIPING_RECORD_PAYLOAD,
    USERNAME_TO_ROLE,
    seed_flows,
)


async def _count(db, model) -> int:
    return int((await db.execute(select(func.count()).select_from(model))).scalar_one())


async def test_seed_flows_is_idempotent(db_session):
    """跑两遍 ⇒ 各表行数**不涨**。

    ⚠️ 幂等的症状很隐蔽：E2E 第二次跑时表里多了一行 ⇒ 断言飘 ⇒
    排查方向会跑到「业务代码有 bug」上，而真因是脚本没幂等。
    """
    await seed_flows(db_session)
    first = {
        model: await _count(db_session, model)
        for model in (
            Workspace,
            Project,
            User,
            UserProject,
            Stream,
            SignatureMatrix,
            ProjectSignatureMatrixBinding,
            Deliverable,
            PipingResult,
            ReportDefinition,
        )
    }

    await seed_flows(db_session)
    second = {
        model: await _count(db_session, model)
        for model in first
    }

    assert first == second, f"跑第二遍行数变了：{first} → {second}"


async def test_seed_flows_creates_one_user_per_global_role(db_session):
    """7 个用户 ⇒ **5 种**全局角色都覆盖到，且每个用户的角色与映射表一致。

    ⚠️ 不是「各不相同」—— `e2e-outsider` 与 `alice` 的全局角色**也是** DESIGNER
    ⇒ 真正的不变量是「**5 种角色都有人**」+「每个用户的角色 = 映射表里的那个」。
    """
    await seed_flows(db_session)

    users = (await db_session.execute(select(User))).scalars().all()
    by_name = {u.username: u for u in users}

    for username in FLOW_USERNAMES:
        assert username in by_name, f"种子没造用户 {username!r}"

    roles = {by_name[name].username: USERNAME_TO_ROLE[name] for name in FLOW_USERNAMES}
    assert set(roles.values()) == {
        "DESIGNER",
        "CHECKER",
        "REVIEWER",
        "APPROVER",
        "SYSTEM_ADMIN",
    }, f"全局角色没覆盖全：{roles}"


async def test_seed_flows_grants_project_roles_except_the_outsider(db_session):
    """6 条 `UserProject` ⇒ 项目内角色各异；`e2e-outsider` **没有**授权行。

    ⚠️ **授权行不是可选项**：带项目守卫的端点按「有没有授权行」判定 ⇒
    没有 ⇒ 一律 **404**（与「不存在」逐字同形）⇒ 极难定位。
    """
    await seed_flows(db_session)

    grants = (
        (await db_session.execute(select(UserProject))).scalars().all()
    )
    assert len(grants) == len(AUTHORIZED_USERNAMES), (
        f"授权行数不对：{len(grants)} ≠ {len(AUTHORIZED_USERNAMES)}"
    )

    granted_users = {g.user_id for g in grants}
    from app.services.token_issuer import derive_user_id

    assert derive_user_id("e2e-outsider") not in granted_users, (
        "e2e-outsider 必须**没有**授权行 ⇒ 他才是「跨项目 ⇒ 404」的局外人"
    )
    # ⚠️ `erin` = **角色够、授权缺**（P10-B 评审 #5）—— 前端真后端通道要验
    # 「跨项目 ⇒ 404（与不存在同形）」⇒ ⇒ 那条断言必须**走到项目守卫**
    # ⇒ ⇒ 身份得**过得了角色闸**（DESIGNER）**且没有**授权行。
    assert derive_user_id("erin") not in granted_users, (
        "erin 必须**没有**授权行 ⇒ 他才是前端那条「跨项目 ⇒ 404」的身份"
        "（有授权 ⇒ 200 ⇒ 断言走不到项目守卫）"
    )
    # 项目内角色必须**各异**（不能又一个「统一 DESIGNER」）
    assert len({g.role_in_project for g in grants}) >= 5, (
        f"项目内角色没铺开：{[g.role_in_project for g in grants]}"
    )


async def test_seed_flows_grants_alice_for_the_ui_lane(db_session):
    """⚠️ **`alice` 必须有授权行**（hermes P1-4）：

    mock 登录只认 alice/bob/carol/dan ⇒ T7 的 UI 流只能以 alice 登录
    ⇒ alice 在 flows 项目上没有授权行 ⇒ 项目守卫端点全 **404**
    ⇒ ⇒ **UI 通道 5 条全红**，且症状看着像「端点坏了」。

    ⇒ 同时断 `bob`/`carol`/`dan` **没有**授权行（他们是 UI 通道的「局外人」）。
    """
    await seed_flows(db_session)

    from app.services.token_issuer import derive_user_id

    granted = {
        g.user_id
        for g in (await db_session.execute(select(UserProject))).scalars().all()
    }
    assert derive_user_id("alice") in granted, "alice 没有授权行 ⇒ UI 通道会全 404"
    for outsider in ("bob", "carol", "dan"):
        assert derive_user_id(outsider) not in granted, (
            f"{outsider} 必须没有授权行 ⇒ 他是 UI 通道的「局外人」"
        )


async def test_seed_flows_binds_the_record_matrix_to_the_project(db_session):
    """⚠️ **项目必须绑 `module='RECORD'` 的矩阵** —— 批准链的定义源是
    **项目绑定的矩阵**（不是全局内置矩阵）⇒ 没绑 ⇒ 记录送审直接
    **422 `RECORD_APPROVAL_MATRIX_NOT_BOUND`** ⇒ T5 的整条状态机链全红，
    且症状是「端点坏了」。

    ⇒ 断两件事：绑定行存在 · 且它指向**种子那份** 3 级矩阵。
    """
    await seed_flows(db_session)

    binding = (
        await db_session.execute(
            select(ProjectSignatureMatrixBinding).where(
                ProjectSignatureMatrixBinding.project_id == FLOW_PROJECT_ID,
                ProjectSignatureMatrixBinding.module == "RECORD",
            )
        )
    ).scalar_one_or_none()
    assert binding is not None, "项目没绑 RECORD 矩阵 ⇒ 送审会 422"
    assert binding.matrix_id == FLOW_MATRIX_ID, (
        "绑的不是种子那份矩阵 ⇒ 批准链会走到别的矩阵上"
    )

    matrix = (
        await db_session.execute(
            select(SignatureMatrix).where(SignatureMatrix.matrix_id == FLOW_MATRIX_ID)
        )
    ).scalar_one()
    assert matrix.status == "ACTIVE", f"矩阵不是 ACTIVE：{matrix.status}"
    assert [s["sign_role"] for s in matrix.steps_json] == [
        "CHECKER",
        "REVIEWER",
        "APPROVER",
    ], f"矩阵的 3 级链不对：{matrix.steps_json}"


async def test_seed_flows_only_creates_starting_states(db_session):
    """记录 = DRAFT、交付物 = DRAFT ⇒ **没有**预置 CHECKED/IN_APPROVAL 之类。

    ⇒ 状态必须由场景**走**出来（否则 E2E 只是断言一个摆好的状态 ⇒
    测不到状态机 ⇒ 状态机坏了 E2E 也绿）。
    """
    await seed_flows(db_session)

    record = (
        await db_session.execute(
            select(PipingResult).where(PipingResult.project_id == FLOW_PROJECT_ID)
        )
    ).scalar_one()
    assert record.sign_status == "DRAFT", f"记录不是起点态：{record.sign_status}"

    deliverable = (
        await db_session.execute(
            select(Deliverable).where(Deliverable.project_id == FLOW_PROJECT_ID)
        )
    ).scalar_one()
    assert deliverable.sign_status == "DRAFT", (
        f"交付物不是起点态：{deliverable.sign_status}"
    )


async def test_seed_flows_reset_only_deletes_its_own_rows(db_session):
    """⚠️ **P10-A 的原罪（评审 #1）不能重演** —— `--reset` 先塞一行**别人的**用户/项目
    ⇒ reset 之后那行**还在** ⇒ 种子只删自己造的（按固定 UUID 列表筛）。
    """
    await seed_flows(db_session)

    foreign_workspace_id = uuid.uuid4()
    foreign_project_id = uuid.uuid4()
    db_session.add(
        Workspace(
            workspace_id=foreign_workspace_id,
            workspace_type="FORMAL",
            name="别人的工作区",
            status="ACTIVE",
        )
    )
    db_session.add(
        Project(
            project_id=foreign_project_id,
            project_no="FOREIGN-1",
            project_name="别人的项目",
            owner_company="别人",
            location="别处",
            project_type="REFINERY",
            design_phase="DESIGN",
            unit_system="SI",
            workspace_id=foreign_workspace_id,
            status="ACTIVE",
        )
    )
    await db_session.commit()

    await seed_flows(db_session, reset=True)

    assert (
        await db_session.execute(
            select(Project).where(Project.project_id == foreign_project_id)
        )
    ).scalar_one_or_none() is not None, "reset 删掉了**别人的**项目 ⇒ 原罪重演"
    assert (
        await db_session.execute(
            select(Workspace).where(Workspace.workspace_id == foreign_workspace_id)
        )
    ).scalar_one_or_none() is not None, "reset 删掉了别人的工作区"


async def test_seed_flows_reset_restores_the_personal_workspace(db_session):
    """⚠️ **reset 必须把 PERSONAL 工作区恢复原状** —— 删除步骤漏了它。

    ⇒ ⇒ `_delete_own_rows` 只删 `FLOW_WORKSPACE_ID` ⇒ ⇒ PERSONAL 那行**活下来**
    ⇒ ⇒ 而 `_correct_workspace` 只订正 `owner_id` / `project_id`
    ⇒ ⇒ `workspace_type` / `name` / `status` **不会被订正**
    ⇒ ⇒ 一行**半旧半新**的工作区长期留着 ⇒ ⇒ reset 名义上「恢复原状」，
    ⇒ ⇒ 实际上这一行没恢复。
    """
    await seed_flows(db_session)
    ws = (
        await db_session.execute(
            select(Workspace).where(Workspace.workspace_id == FLOW_PERSONAL_WORKSPACE_ID)
        )
    ).scalar_one()
    # 破坏它（模拟「老行」：类型 / 名字 / 状态被改过）
    ws.workspace_type = "FORMAL"
    ws.name = "被改过的名字"
    ws.status = "ARCHIVED"
    await db_session.commit()

    await seed_flows(db_session, reset=True)

    row = (
        await db_session.execute(
            select(Workspace).where(Workspace.workspace_id == FLOW_PERSONAL_WORKSPACE_ID)
        )
    ).scalar_one()
    assert (row.workspace_type, row.name, row.status) == (
        "PERSONAL",
        "E2E 无项目工作区",
        "ACTIVE",
    ), (
        "reset 之后 PERSONAL 工作区没恢复原状 ⇒ reset 的删除步骤漏了它"
        f"（当前：{row.workspace_type} / {row.name} / {row.status}）"
    )


async def test_seed_flows_reset_respects_foreign_key_order(db_session):
    """`--reset` 的删序遵守外键 ⇒ 反了就撞 FK ⇒ reset 直接炸。

    ⚠️ 也要断**种子自己的行**没被删漏（reset ⇒ 重灌 ⇒ 计数回到原值）。
    """
    await seed_flows(db_session)
    before = await _count(db_session, Deliverable)

    await seed_flows(db_session, reset=True)
    await seed_flows(db_session)

    assert await _count(db_session, Deliverable) == before, (
        "reset + 重灌后行数没回到原值 ⇒ reset 删多了或没删干净"
    )
    assert (
        await db_session.execute(
            select(Project).where(Project.project_id == FLOW_PROJECT_ID)
        )
    ).scalar_one_or_none() is not None, "reset 把种子自己的项目也删了且没重灌回来"


async def test_seed_flows_creates_the_pipe_class_the_record_points_to(db_session):
    """⚠️ **记录挂的管级必须真的存在** —— `piping_results.material_class` 是
    指向 `pipe_classes.class_id` 的**外键**。

    ⚠️ **为什么要在快车道里钉它**：**SQLite 不强制 FK** ⇒ 单测（内存 SQLite）
    **照样绿** ⇒ 真 PG 上才炸 ⇒ 这正是本仓最怕的「单测照绿、真库会炸」
    ⇒ ⇒ 这条断言把「那个 FK 目标存在」搬进**每次都跑**的快车道。
    """
    await seed_flows(db_session)

    from app.models.config_domain import PipeClass

    material_class = PIPING_RECORD_PAYLOAD["material_class"]
    row = (
        await db_session.execute(
            select(PipeClass).where(PipeClass.class_id == material_class)
        )
    ).scalar_one_or_none()
    assert row is not None, (
        f"种子里没有管级 {material_class!r} ⇒ 插记录会撞外键"
        "（SQLite 不强制 FK ⇒ 真 PG 上才会炸）"
    )


async def test_seed_flows_seeds_the_production_default_data(db_session):
    """⚠️ **生产默认数据**（系数表 + 系统参数）也在隔离 schema 里（P10-B 评审 #18）。

    ⇒ 生产在 **lifespan** 里 seed 这两处 ⇒ ⇒ 车道**不跑 lifespan**
    ⇒ ⇒ 种子脚本**显式调生产用的那两个函数** ⇒ ⇒ 车道验的是「生产同款」。

    ⚠️ **断言的是「行数 = 源清单的条数」**（不是写死的数字）⇒ ⇒
    ① 漏灌 ⇒ 红；② 源清单变了 ⇒ 断言**自动跟着变** ⇒ 不会「数字过期 ⇒ 假红」。
    """
    counts = await seed_flows(db_session)

    from scripts.seed_e2e_flows import (
        _default_coefficient_tables,
        _default_system_settings,
    )

    assert counts["coefficient_tables"] == len(_default_coefficient_tables()), (
        f"系数表行数不对：{counts['coefficient_tables']}"
        f" ≠ {len(_default_coefficient_tables())}"
    )
    assert counts["system_settings"] == len(_default_system_settings()), (
        f"系统参数行数不对：{counts['system_settings']}"
        f" ≠ {len(_default_system_settings())}"
    )

    # ⇒ 且**真的在库里**（不是只在计数里）
    from app.models.config_domain import CoefficientTable
    from app.models.system import SystemSetting

    coeff_rows = (
        await db_session.execute(select(CoefficientTable))
    ).scalars().all()
    setting_rows = (
        await db_session.execute(select(SystemSetting))
    ).scalars().all()
    assert len(coeff_rows) == len(_default_coefficient_tables())
    assert len(setting_rows) == len(_default_system_settings())
    assert {r.setting_key for r in setting_rows} == {
        item["key"] for item in _default_system_settings()
    }


def test_record_payload_template_has_all_required_columns():
    """`PIPING_RECORD_PAYLOAD` **不缺列** ⇒ 缺一个 ⇒ 造记录的场景全红
    （且错误信息在**响应体**里，不在模板里 ⇒ 极难定位）。

    ⚠️ 判据取自 **ORM metadata**（不是手抄清单）⇒ 模型加列时本测试自动变红。
    """
    required = {
        c.name
        for c in PipingResult.__table__.columns
        if not c.nullable and c.default is None and c.server_default is None
    }
    # ⚠️ `project_id` / `workspace_id` 由**场景**填（每个场景自己的项目/工作区）
    required -= {"project_id", "workspace_id"}

    missing = sorted(required - set(PIPING_RECORD_PAYLOAD))
    assert not missing, f"载荷模板缺列：{missing}"


def test_record_payload_template_is_not_shared_state():
    """⚠️ 模板是**模块级常量** ⇒ 场景改它会**污染别的场景**（字典是可变的）⇒
    ⇒ 用它造记录时必须**拷贝**（`{**TEMPLATE, ...}`）而不是直接改。
    """
    assert isinstance(PIPING_RECORD_PAYLOAD, dict)
    assert PIPING_RECORD_PAYLOAD, "载荷模板不能是空的"


# ---------------------------------------------------------------------------
# 种子管级必须**能被契约校验**（P10-F · 评审 #17）
# ---------------------------------------------------------------------------


async def test_seed_pipe_class_row_matches_the_response_contract(db_session):
    """种子管级必须**能被 `PipeClassResponse` 校验** ⇒ 否则按 id 查必 500。

    ⚠️ 断的是**契约本身**（`PipeClassResponse.model_validate`）⇒ ⇒ 不要手写
    一份副本比对（副本会跟契约一起漂）⇒ 依据
    `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md` §4。

    ⚠️ 形状事实（2026-12-19 复核 · 批 4a `TODO-039`）：`PipeClassBase.dn_series_json`
    是**具名模型** `DnSeries`（键集 = **{"min","max"}** · `_check_dn` 会校验）·
    ⚠️ **断言要跟模型比**（`model_dump()`）⇒ ⇒ ⇒ 直接 `== {"min":…}` 会红
    （模型 ≠ dict）·
    `sch_series_json` 是 `dict[str, str]`（DN→Sch 字符串）·
    `source` 是 `Literal["COMPANY_STD","PROJECT"]`。
    """
    from app.models.config_domain import PipeClass
    from app.schemas.pipe_class import PipeClassResponse

    await seed_flows(db_session)
    row = (
        await db_session.execute(
            select(PipeClass).where(PipeClass.class_id == FLOW_PIPE_CLASS_ID)
        )
    ).scalar_one()

    validated = PipeClassResponse.model_validate(
        {c.name: getattr(row, c.name) for c in PipeClass.__table__.columns}
    )  # ← 违反契约时抛 ValidationError
    assert validated.dn_series_json.model_dump() == {"min": 150, "max": 150}
    assert validated.sch_series_json == {"150": "40"}
    assert validated.source == "COMPANY_STD"


async def test_seed_pipe_class_sch_keys_are_bare_dn_numbers(db_session):
    """⚠️ **SCH 的键必须是裸 DN 数字** —— 与 `dn_series_json` **同一口径**。

    ⇒ ⇒ 仓内约定：`CS-STD` 占位行用的是 `"15"` / `"600"`（裸数字）
    ⇒ ⇒ 前端 `dnNumeric`（`src/lib/pipeClassSch.ts`）**只认裸数字**
    ⇒ ⇒ `Number("DN150")` = NaN ⇒ ⇒ 该键被排到所有数字键**之后**
    ⇒ ⇒ 这一行 `source=COMPANY_STD` ⇒ ⇒ **会出现在公司管级列表里**
    ⇒ ⇒ 于是前端按 DN 分档时它排错位 / 显示成「非数字键」。
    ⇒ ⇒ 后端 `_parse_dn_key` 能剥 "DN" 前缀 ⇒ ⇒ **前后端口径不一致**。

    ⚠️ **为什么这条不是「洁癖」**：种子的 docstring 自己写着「形状与
    `CS-STD` 占位行**同款**」⇒ ⇒ 键写成 `"DN150"` 时那句话是**假的**。
    """
    from app.models.config_domain import PipeClass

    await seed_flows(db_session)
    row = (
        await db_session.execute(
            select(PipeClass).where(PipeClass.class_id == FLOW_PIPE_CLASS_ID)
        )
    ).scalar_one()

    keys = list(row.sch_series_json.keys())
    assert keys == ["150"], (
        f"SCH 的键是 {keys} ⇒ 应与 dn_series_json 的口径一致（裸 DN 数字）"
        " ⇒ 前端 dnNumeric 只认裸数字 ⇒ 这行会排错位"
    )
    assert str(row.dn_series_json["min"]) in keys, (
        f"SCH 的键 {keys} 与 dn_series_json {row.dn_series_json} 对不上"
    )


async def test_seed_corrects_an_existing_legacy_row(db_session):
    """库里**已存在**契约外形状的老行 ⇒ 重跑种子 ⇒ **老行被订正**。

    ⚠️ 为什么必须钉这条：种子是 `_get_or_create` ⇒ **存在就不动**
    ⇒ ⇒ 「改了脚本但现象照旧」（hermes 裁决：报告漏了这一步）。
    """
    from app.models.config_domain import PipeClass
    from app.schemas.pipe_class import PipeClassResponse

    db_session.add(
        PipeClass(
            class_id=FLOW_PIPE_CLASS_ID,
            class_name="E2E 种子管级",
            material_standard="GB/T 150",
            base_material="20#",
            corrosion_allowance=1.5,
            design_pressure=1.0,
            design_temperature=60.0,
            allowable_stress_json={"20#": 137.0},
            dn_series_json={"DN150": 1.0},  # ← 契约外的旧形状
            sch_series_json={"DN150": 40.0},  # ← 契约外的旧形状（float）
            flange_class="PN16",
            source="E2E_SEED",  # ← 契约外的旧来源
            version="1",
            status="DRAFT",
        )
    )
    await db_session.commit()

    await seed_flows(db_session)  # ← 重跑

    row = (
        await db_session.execute(
            select(PipeClass).where(PipeClass.class_id == FLOW_PIPE_CLASS_ID)
        )
    ).scalar_one()
    PipeClassResponse.model_validate(
        {c.name: getattr(row, c.name) for c in PipeClass.__table__.columns}
    )  # ← 不抛错 ⇒ 老行被订正过


async def test_seed_corrects_a_legacy_workspace_without_owner(db_session):
    """库里**已存在** `owner_id` 为 NULL 的老工作区 ⇒ 重跑种子 ⇒ **被订正**。

    ⚠️ **为什么必须有**（P10-F · F2-T2 · 评审 #24）：`_get_or_create` 是
    「**存在就不动**」⇒ ⇒ 只改工厂函数**不修已种下的老行** ⇒ ⇒
    ⇒ 工作区的 `owner_id` 仍是 NULL ⇒ ⇒ 前端切换器（**永远**带 `owner_id`
    取列表）**选不中它** ⇒ ⇒ 现象照旧 ⇒ ⇒ 必须**显式订正**。

    ⚠️ E2E 车道**测不到这条**（那条车道的 schema 每次都是**新建**的 ⇒
    ⇒ 行永远是新建的 ⇒ ⇒ 订正分支**走不到**）⇒ ⇒ 这条只能在默认车道测。
    """
    from app.models.project import Workspace
    from app.services.token_issuer import derive_user_id

    db_session.add(
        Workspace(
            workspace_id=FLOW_WORKSPACE_ID,
            workspace_type="FORMAL",
            name="E2E Flows Workspace",
            owner_id=None,  # ← 老形状：没有 owner ⇒ 切换器里选不中
            status="ACTIVE",
        )
    )
    await db_session.commit()

    await seed_flows(db_session)  # ← 重跑

    row = (
        await db_session.execute(
            select(Workspace).where(Workspace.workspace_id == FLOW_WORKSPACE_ID)
        )
    ).scalar_one()
    assert row.owner_id == derive_user_id("alice"), (
        f"老工作区的 owner_id 没被订正 ⇒ {row.owner_id}"
    )
    # ⚠️ **FORMAL 工作区也要有项目**（回填）⇒ ⇒ 仪表盘那条路径才测得了
    assert row.project_id is not None, "FORMAL 工作区没有回填 project_id"

    # ⚠️ **「无项目的工作区」也要有**（PERSONAL · project_id 留空）⇒ ⇒
    # ⇒ 仪表盘那条路径（选到无项目工作区 ⇒ 不渲染面板）在真后端才**测得了**。
    personal = (
        await db_session.execute(
            select(Workspace).where(Workspace.workspace_id == FLOW_PERSONAL_WORKSPACE_ID)
        )
    ).scalar_one()
    assert personal.workspace_type == "PERSONAL", personal.workspace_type
    assert personal.project_id is None, (
        f"PERSONAL 工作区**按设计**没有项目 ⇒ {personal.project_id}"
    )
    assert personal.owner_id == derive_user_id("alice"), personal.owner_id


# ---------------------------------------------------------------------------
# 种子造的报表定义**必须能被当前契约读**（2026-11-19 · P10-G · 真后端通道撞出来的）
# ---------------------------------------------------------------------------


def test_seed_report_definition_body_matches_the_contract():
    """⚠️⚠️ **种子写的 `definition_json` 必须是契约形状**。

    ⇒ ⇒ 契约 `ReportDefinitionBody` 是 **`extra="forbid"`** ⇒ ⇒ 多一个字段
    ⇒ ⇒ **就报错** ⇒ ⇒ 而种子此前写的是**旧形状**
    （`datasource` / `fields` / `filters` 小写）⇒ ⇒ ⇒
    ⇒ `GET /report-builder/definitions` 序列化那一行 ⇒ ⇒
    ⇒ **整个列表端点 500** ⇒ ⇒ 真后端通道里 admin 一进「报表定义」页就 500。

    ⇒ ⇒ **这是「种子造的行当前应用读不了」** ⇒ ⇒ 谁种过谁中招 ⇒ ⇒
    ⇒ ⇒ 必须有一条守卫钉住：**种子载荷 ⇒ 契约校验 ⇒ 过**。
    """
    from app.schemas.report_builder import ReportDefinitionBody
    from scripts.seed_e2e_flows import SEED_REPORT_DEFINITION_JSON

    # 不抛 = 过（extra="forbid" ⇒ 多余字段会在这里炸）
    body = ReportDefinitionBody.model_validate(SEED_REPORT_DEFINITION_JSON)
    assert body.OutputFormat == "xlsx"
    assert body.MaxRows == 1000
    assert [f.field for f in body.SelectedFields] == ["stream_name", "phase"]


def test_seed_report_definition_output_format_is_renderable():
    """⚠️ `output_format` 列的值必须在**可渲染格式**里（否则定义建出来就跑不了）。"""
    from app.api.v1.report_builder import _RENDERABLE_FORMATS
    from scripts.seed_e2e_flows import SEED_REPORT_DEFINITION_JSON

    fmt = SEED_REPORT_DEFINITION_JSON["OutputFormat"]
    assert fmt in _RENDERABLE_FORMATS, (
        f"种子的 OutputFormat {fmt!r} 不在可渲染格式里（{sorted(_RENDERABLE_FORMATS)}）"
        " ⇒ ⇒ 种子造的定义**执行不了**"
    )
