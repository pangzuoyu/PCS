"""签署矩阵服务（P9A-DLV-007 · SUP-005 · ADR-0008）。

## 它管两件事

1. **解析**：`SignatureMatrix.steps_json` → `MatrixStep[]`
   —— **唯一的解析口**（`DeliverableService._matrix_steps` 改为调它）。
2. **取得**：项目要用的矩阵从哪来 —— **惰性建行**（见下）。

## 为什么要「惰性建行」

`signature_matrices` 表**恒为 0 行** —— 全仓**没有任何地方创建矩阵**
（`grep -rn "SignatureMatrix(" app/` ⇒ 0 处）⇒ 变更单
（`Deliverable.matrix_id` **NOT NULL** + FK → `signature_matrices.matrix_id`）
**建不出来** ⇒ ADR-0047 §① 的第三个观测写入点（CHANGE_NOTICE）**没有可达路径**
（= `TODOS.md` TODO-057 卡住的地方，P9A-DLV-009 记录的「哑雷」）。

⇒ 本服务在需要时建**内置模板**并**绑到项目**（与 P9A-USR-001「惰性建行」
同形，ADR-0046 §③ 先例）。

## 内置模板 `CHANGE_NOTICE_3_LEVEL`

3 级：**校核 / 审核 / 审定**（`CHECKER` / `REVIEWER` / `APPROVER`）。

依据：
- ADR-0008「变更单默认 3 级矩阵（校核/审核/审定，通常无 CUSTOMER；
  响应客户意见的项目可配置增加）」
- `spec/校审层级可配置化增补规格说明书.md` §2.4 的「版本目的 → 默认签署矩阵」
  映射表：`ISSUED_FOR_CHANGE` → `CHANGE_NOTICE_3_LEVEL`（客户签署 = 否）

⚠️ `can_self_check` **不写** ⇒ 解析时补成 `True`
（与 `DeliverableService.sign_step` 现有的 `step.get("can_self_check", True)`
**逐字一致** —— 不发明与既有签署路径不同的语义）。

## 事务语义

**不 commit** —— 与 `workflow_progress_writer.record_step` 一致：
事务边界归调用方（ADR-0047 §②③「与主事务同生共死」）。

## 抛的异常是哪一类

本模块抛 **`app.services.exceptions.PcsError`**（`message` 在前、
`code`/`status` 为 kwarg、默认 422）—— 与 `app.core.errors.PcsError`
**不是同一个类**（后者 `code`/`message` 在前、默认 400）。
⚠️ `deliverable_service` 用的是 **core 变体** ⇒ 在那里写
`except PcsError`（core）**捕不到**本模块抛的 422 ⇒ 会静默变成 500。
⇒ 需要捕获时，从 `app.services.exceptions` 导入。
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import MATRIX_VERSION_PURPOSES
from app.models.deliverable import (
    ProjectIssuanceMatrixBinding,
    ProjectSignatureMatrixBinding,
    SignatureMatrix,
)
from app.services.exceptions import PcsError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MatrixStep:
    """签署矩阵的一步。

    字段与 `SignatureMatrix.steps_json` 的键**逐字对应**
    （`step_order` / `sign_role` / `required` / `can_self_check` / `can_skip`）
    ⇒ 与 `workflow_progress.step_order` / `step_role` 同名同义
    （ADR-0047 §后果的改名条）。
    """

    step_order: int
    sign_role: str
    required: bool = True
    can_self_check: bool = True
    can_skip: bool = False


@dataclass(frozen=True)
class ProjectMatrixBinding:
    """项目绑定的矩阵（**带归一化的步骤**）—— P9B-2 · T-1。

    ⚠️ 这是**读面**的形状（不是 ORM 行）⇒ 步骤已由 `parse_steps`
    归一化 ⇒ 前端不必再解析 `steps_json`（避免第二份解析逻辑）。
    """

    module: str
    matrix_id: uuid.UUID
    matrix_name: str
    status: str
    steps: tuple[MatrixStep, ...]


@dataclass(frozen=True)
class IssuanceMatrixBinding:
    """项目**签发链**矩阵绑定（**带归一化的步骤**）—— 批 2 · Task 2b。

    ⚠️ 与 `ProjectMatrixBinding`（**批准链**）**分开** ⇒ ⇒ ⇒ 两条链
    各有自己的绑定表与解析口（人裁 2026-12-18 §②）：

    - 批准链（记录送审）：粒度 = 项目 × **模块** ⇒ `project_signature_matrix_bindings`
    - 签发链（交付物签发）：粒度 = **交付物类型 × 目的** ⇒ `project_issuance_matrix_bindings`

    ⇒ ⇒ ⇒ 两张表**互不干扰** ⇒ ⇒ ⇒ 批准链零风险。
    """

    doc_type: str
    version_purpose: str
    matrix_id: uuid.UUID
    matrix_name: str
    status: str
    steps: tuple[MatrixStep, ...]


class SignatureMatrixService:
    """签署矩阵的**取得**与**解析**（P9A-DLV-007）。"""

    #: 内置变更单矩阵名（ADR-0008 / SUP-005 §2.4）
    DEFAULT_CHANGE_NOTICE_MATRIX_NAME = "CHANGE_NOTICE_3_LEVEL"

    #: 变更单矩阵的模块标识（`ProjectSignatureMatrixBinding.module`）
    CHANGE_NOTICE_MODULE = "CHANGE_NOTICE"

    #: 内置变更单矩阵的步骤（3 级：校核 / 审核 / 审定）
    DEFAULT_CHANGE_NOTICE_STEPS: tuple[dict[str, object], ...] = (
        {"step_order": 1, "sign_role": "CHECKER", "required": True},
        {"step_order": 2, "sign_role": "REVIEWER", "required": True},
        {"step_order": 3, "sign_role": "APPROVER", "required": True},
    )

    # ------------------------------------------------------------------
    # 签发链矩阵（批 2 · Task 2b · 人裁 2026-12-18 §②）
    # ------------------------------------------------------------------

    #: **SPEC §2.3 的矩阵模板目录**（`spec/校审层级可配置化增补规格说明书.md`
    #: §2.3「典型签署矩阵模板」逐字）—— 内置模板的**步骤**从这儿来。
    #:
    #: ⚠️ **只收进签发侧会用的 5 个**：`SIMPLE_CALC_2_LEVEL` 与
    #: `DRAWING_6_LEVEL` 不在任何「版本目的 → 默认矩阵」映射里（§2.4）
    #: ⇒ ⇒ ⇒ 用户可自建同名模板 ⇒ ⇒ ⇒ 目录里不收（SPEC 原文不删）。
    BUILTIN_MATRIX_TEMPLATES: dict[str, tuple[dict[str, object], ...]] = {
        # 模板 2：标准计算书（3 级）
        "STANDARD_CALC_3_LEVEL": (
            {"step_order": 1, "sign_role": "CHECKER", "required": True},
            {"step_order": 2, "sign_role": "REVIEWER", "required": True},
            {"step_order": 3, "sign_role": "APPROVER", "required": True},
        ),
        # 模板 3：正式发布文件（4 级 + 客户）
        "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER": (
            {"step_order": 1, "sign_role": "CHECKER", "required": True},
            {"step_order": 2, "sign_role": "REVIEWER", "required": True},
            {"step_order": 3, "sign_role": "APPROVER", "required": True},
            {
                "step_order": 4,
                "sign_role": "CUSTOMER",
                "required": False,
                "can_skip": True,
            },
        ),
        # 模板 5：开发阶段简化（2 级，不要求客户）
        "DEVELOPMENT_2_LEVEL": (
            {"step_order": 1, "sign_role": "CHECKER", "required": True},
            {"step_order": 2, "sign_role": "REVIEWER", "required": True},
        ),
        # 模板 6：作废标记（1 级）
        "VOID_1_LEVEL": (
            {"step_order": 1, "sign_role": "APPROVER", "required": True},
        ),
        # 变更单默认 3 级（校核/审核/审定 —— ADR-0008 / SUP-005 §2.4）
        "CHANGE_NOTICE_3_LEVEL": (
            {"step_order": 1, "sign_role": "CHECKER", "required": True},
            {"step_order": 2, "sign_role": "REVIEWER", "required": True},
            {"step_order": 3, "sign_role": "APPROVER", "required": True},
        ),
        # 设备一览表 2 级（编制 / 批准 —— 批 2 Task 6 · 裁决 2026-12-17 A1③
        # + 实施参数 P1）⇒ 「谁编制、谁批准」两张全局角色。
        "EQUIP_LIST_2_LEVEL": (
            {"step_order": 1, "sign_role": "DESIGNER", "required": True},
            {"step_order": 2, "sign_role": "APPROVER", "required": True},
        ),
    }

    #: **SPEC §2.4「版本目的 → 默认签署矩阵」映射**（逐字）。
    #:
    #: ⚠️ **两处 SPEC 补登记**（`docs/PCS-NOTE-SPEC-*`）：
    #: ① `RE_CUSTOMER_REVIEW` / `ISSUED_FOR_BID` **不在 §2.4 表里**（13 值词表
    #:    有、§2.4 映射表没有）⇒ ⇒ ⇒ 取**同类**目的的默认模板
    #:    （`RE_CUSTOMER_REVIEW` ≈ `CUSTOMER_REVIEW` ⇒ `STANDARD_CALC_3_LEVEL`；
    #:    `ISSUED_FOR_BID` ≈ 其余 `ISSUED_FOR_*` ⇒ `FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER`）；
    #: ② `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` 两行**不在这里** ——
    #:    人裁 2026-12-18 §③：这两个目的**不属于签署** ⇒ ⇒ ⇒ 矩阵侧不许有
    #:    ⇒ ⇒ ⇒ 签发这两种目的时**不做 (类型 × 目的) 匹配**（走交付物默认矩阵）。
    DEFAULT_MATRIX_BY_PURPOSE: dict[str, str] = {
        "CUSTOMER_REVIEW": "STANDARD_CALC_3_LEVEL",
        "RE_CUSTOMER_REVIEW": "STANDARD_CALC_3_LEVEL",
        "ISSUED_FOR_DESIGN": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "ISSUED_FOR_PURCHASE": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "ISSUED_FOR_CONSTRUCTION": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "ISSUED_FOR_USE": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "ISSUED_FOR_BID": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "ISSUED_FOR_CHANGE": "CHANGE_NOTICE_3_LEVEL",
        "AS_BUILT": "FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER",
        "INFORMATION_ONLY": "STANDARD_CALC_3_LEVEL",
        "VOID": "VOID_1_LEVEL",
    }

    #: **(交付物类型 × 版本目的) → 内置模板**的**覆盖表**（人裁 2026-12-18 §②
    #: 「矩阵粒度 = 交付物类型 × 目的」⇒ ⇒ ⇒ 同一目的下**不同交付物类型**
    #: ⇒ ⇒ ⇒ **可以有不同的签署链** ⇒ ⇒ ⇒ §2.4 的「按目的」映射表管不到
    #: ⇒ ⇒ ⇒ 需要这一层「按 (类型, 目的)」的覆盖）。
    #:
    #: ⚠️ **只收「人裁明写」的组合** —— 每个键都对应一条裁决 ⇒ ⇒ ⇒
    #: ⇒ ⇒ 不是「我觉得这样更好」。
    #:
    #: | (类型, 目的) | 模板 | 依据 |
    #: |---|---|---|
    #: | `(EQUIP_LIST, ISSUED_FOR_USE)` | `EQUIP_LIST_2_LEVEL`（编制 → 批准）| 裁决 2026-12-17 A1③ + 实施参数 P1 |
    #:
    #: ⚠️ **设备一览表为什么不用 §2.4 的 `FORMAL_DOC_4_LEVEL_PLUS_CUSTOMER`**：
    #: 那条链是「正式发布文件（校核/审核/审定 + 客户确认）」⇒ ⇒ ⇒ 4 步里
    #: **3 步是校审 + 1 步是客户** ⇒ ⇒ ⇒ 与设备一览表「编制 → 批准」的业务
    #: 语义**不是一回事** ⇒ ⇒ ⇒ 照抄会让设备一览表凭空多出「客户确认」一步。
    BUILTIN_MATRIX_BY_DOC_PURPOSE: dict[tuple[str, str], str] = {
        ("EQUIP_LIST", "ISSUED_FOR_USE"): "EQUIP_LIST_2_LEVEL",
    }

    # ------------------------------------------------------------------
    # 记录级矩阵（P9B-2 · T-1）
    # ------------------------------------------------------------------

    #: 内置**记录级**矩阵名（P9B-2 · T-1）
    #:
    #: ⚠️ **全局单例**（与 `CHANGE_NOTICE_3_LEVEL` 同形）：固定名 + ACTIVE
    #: ⇒ 多个项目共用**同一份** ⇒ 「谁该签这一步」只有一个答案。
    #:
    #: ⚠️ **仅批准链默认模板，不是签发矩阵**（人裁 2026-12-19 · TODO-327）：
    #: 它 `doc_type == "RECORD"` ⇒ 不参与交付物签发（11 值目的守卫亦豁免，
    #: TODO-332）⇒ 用它签交付物签不出来是**预期行为**，不是缺陷；
    #: 不改 `doc_type` 词表。
    DEFAULT_RECORD_MATRIX_NAME = "DEFAULT_RECORD_3_LEVEL"

    #: 记录级矩阵的模块标识（`ProjectSignatureMatrixBinding.module`）
    RECORD_MODULE = "RECORD"

    #: 内置记录级矩阵的步骤（3 级：校核 / 审核 / 审定 —— 与变更单同）
    DEFAULT_RECORD_STEPS: tuple[dict[str, object], ...] = (
        {"step_order": 1, "sign_role": "CHECKER", "required": True},
        {"step_order": 2, "sign_role": "REVIEWER", "required": True},
        {"step_order": 3, "sign_role": "APPROVER", "required": True},
    )

    # ------------------------------------------------------------------
    # 解析（唯一解析口）
    # ------------------------------------------------------------------

    @staticmethod
    def parse_steps(matrix: SignatureMatrix | None) -> list[MatrixStep]:
        """把 `steps_json` 解析成**有序**的步骤列表。

        ## 为什么要排序

        `steps_json` 是一个 JSON 数组，**键序不保证**（写入方爱怎么排怎么排），
        而签署推进完全依赖顺序 ⇒ 必须显式按 `step_order` 升序，
        不能靠数组下标。

        ## 坏数据怎么办（RF-1）

        - **单项坏**（不是 dict / `step_order` 不是正整数 / `sign_role` 不是
          非空字符串）⇒ **跳过**它，其余项保留。
          ⚠️ `isinstance(True, int)` 为 True ⇒ `bool` 的 `step_order` 也要排除。
        - **全部坏**（矩阵有步骤但一项都不合法）⇒ **422 明说**
          （`SIGNATURE_MATRIX_INVALID`）。
          ⚠️ 不能当空矩阵返回：那会让变更单按 **0 步**走 ⇒ 签署一推就「越界」，
          而用户看到的是「矩阵是空的」而不是「矩阵配错了」。

        Raises:
            PcsError 422 `SIGNATURE_MATRIX_INVALID` —— 矩阵非空但无合法步骤。
        """
        if matrix is None or not matrix.steps_json:
            return []
        steps: list[MatrixStep] = []
        skipped = 0
        for raw in matrix.steps_json:
            if not isinstance(raw, dict):
                skipped += 1
                continue
            order = raw.get("step_order")
            # ⚠️ `bool` 是 `int` 的子类 ⇒ 显式排除（`True` 不是合法序号）
            if isinstance(order, bool) or not isinstance(order, int) or order <= 0:
                skipped += 1
                continue
            role = raw.get("sign_role")
            if not isinstance(role, str) or not role.strip():
                skipped += 1
                continue
            steps.append(
                MatrixStep(
                    step_order=order,
                    # ⚠️ **剥掉前后空白**：判空用 `.strip()` 却存原值 ⇒
                    # 矩阵里写 `" CHECKER "` ⇒ 签署时 403「要求角色『 CHECKER 』」
                    # —— 一个带空格的自己。
                    sign_role=role.strip(),
                    required=bool(raw.get("required", True)),
                    can_self_check=bool(raw.get("can_self_check", True)),
                    can_skip=bool(raw.get("can_skip", False)),
                )
            )
        if skipped:
            # ⚠️ 「部分跳过」没有报错，只能靠日志可观测 —— 签署少一道校审
            # 比报错更危险（计划 R-2 / RF-1）。
            logger.warning(
                "签署矩阵 %r 跳过了 %d 个非法步骤（保留 %d 步）",
                matrix.matrix_name,
                skipped,
                len(steps),
            )
        if not steps:
            raise PcsError(
                code="SIGNATURE_MATRIX_INVALID",
                message=(
                    f"签署矩阵 {matrix.matrix_name!r} 的步骤全部不合法"
                    "（step_order 须为正整数、sign_role 须为非空字符串）"
                ),
                status=422,
            )
        return sorted(steps, key=lambda s: s.step_order)

    # ------------------------------------------------------------------
    # 管理面（TODO-070）：模板 CRUD + 项目绑定
    # ------------------------------------------------------------------

    @classmethod
    def validate_steps(cls, steps: list) -> list[MatrixStep]:
        """**严格**校验一份步骤定义（**写入**路径用）。

        ## 与 `parse_steps` 的区别（两个口，两个语义）

        | | `parse_steps`（读） | `validate_steps`（写） |
        |---|---|---|
        | 单项坏 | 跳过 + WARNING 日志 | **422** |
        | 全坏 | 422 | **422** |

        读路径必须容忍**存量脏数据**（否则一个坏矩阵让签署整体 500）；
        写路径必须**挡住坏配置**（否则「签署少一道校审」而没人知道）。
        ⇒ 新写进来的矩阵一定是干净的 ⇒ 读路径的「部分跳过」只服务存量。

        Raises:
            PcsError 422 `SIGNATURE_MATRIX_INVALID` —— 任一项非法。
        """
        if not steps:
            raise PcsError(
                "签署矩阵至少要有 1 个步骤",
                code="SIGNATURE_MATRIX_INVALID",
                status=422,
            )
        out: list[MatrixStep] = []
        for index, raw in enumerate(steps):
            if not isinstance(raw, dict):
                raise cls._invalid_step(index, "必须是对象")
            order = raw.get("step_order")
            if isinstance(order, bool) or not isinstance(order, int) or order <= 0:
                raise cls._invalid_step(index, "step_order 须为正整数")
            role = raw.get("sign_role")
            if not isinstance(role, str) or not role.strip():
                raise cls._invalid_step(index, "sign_role 须为非空字符串")
            out.append(
                MatrixStep(
                    step_order=order,
                    sign_role=role.strip(),
                    required=bool(raw.get("required", True)),
                    can_self_check=bool(raw.get("can_self_check", True)),
                    can_skip=bool(raw.get("can_skip", False)),
                )
            )
        # 序号重复 ⇒ 「谁该签这一步」有两个答案 ⇒ 挡住
        orders = [s.step_order for s in out]
        if len(set(orders)) != len(orders):
            raise PcsError(
                f"签署矩阵的 step_order 重复：{sorted(orders)}",
                code="SIGNATURE_MATRIX_INVALID",
                status=422,
            )
        return sorted(out, key=lambda s: s.step_order)

    @staticmethod
    def _invalid_step(index: int, why: str) -> PcsError:
        return PcsError(
            f"签署矩阵第 {index + 1} 个步骤不合法：{why}",
            code="SIGNATURE_MATRIX_INVALID",
            status=422,
        )

    @classmethod
    async def _assert_name_free(
        cls,
        db: AsyncSession,
        *,
        matrix_name: str,
        status: str,
        exclude_matrix_id: uuid.UUID | None = None,
    ) -> None:
        """同名 + 同状态的矩阵**不许**存在两份 ⇒ 409（TODO-074）。

        ## 为什么

        内置矩阵是按 `(matrix_name, status='ACTIVE')` **找第一份**的 ⇒ 同名
        的 ACTIVE 矩阵有两份 ⇒ 两个项目可能绑到**不同的一份** ⇒
        「谁该签这一步」出现**两个答案**。

        ## 约束为什么是 **(matrix_name, status)** 而不是「名字全局唯一」

        一份**已作废**（OBSOLETE）的同名模板不该**永久堵住**重建 ⇒ 否则
        作废后再也建不出同名的 ACTIVE 模板 ⇒ 运维只能改名字 ⇒ 历史绑定里的旧
        名字全是死链。⇒ 同一**状态**下名字唯一就够。

        ⚠️ 应用层这一查只挡**顺序**调用；**并发**下两个事务都查不到 ⇒ 靠 DB
        唯一约束（迁移 `p9_010`）兜底 ⇒ 撞约束时端点返 **500**（而不是 409）
        —— 这是并发窗口的固有代价，不在这里假装能挡。
        """
        conditions = [
            SignatureMatrix.matrix_name == matrix_name,
            SignatureMatrix.status == status,
        ]
        if exclude_matrix_id is not None:
            conditions.append(SignatureMatrix.matrix_id != exclude_matrix_id)
        existing = (
            await db.execute(select(SignatureMatrix).where(*conditions))
        ).scalars().first()
        if existing is None:
            return
        raise PcsError(
            f"签署矩阵名 {matrix_name!r}（状态 {status}）已被占用"
            f"（矩阵 {existing.matrix_id}）",
            code="SIGNATURE_MATRIX_NAME_CONFLICT",
            status=409,
        )

    @classmethod
    def is_approval_chain_matrix(cls, doc_type: str) -> bool:
        """批准链矩阵（项目 × 模块）⇒ 豁免 11 值守卫（人裁 2026-12-19 · TODO-332）。

        批准链矩阵不参与签发 ⇒ 它的 `version_purpose` 只是历史占位字段
        （内置记录级矩阵写 `ISSUED_FOR_USE`）⇒ ⇒ ⇒ 不要求 ∈ 11 值。
        签发链矩阵（其他 `doc_type`）仍严格校验 11 值。
        """
        return doc_type == cls.RECORD_MODULE

    @classmethod
    def _assert_matrix_purpose_allowed(cls, version_purpose: str) -> None:
        """矩阵的 `version_purpose` 必须 ∈ **矩阵侧允许集 11 值**。

        ## 为什么是 11 值而不是 13 值

        人裁 2026-12-18 §③：**内部审查 2 值不属于签署** ——
        `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` 是「自己先看一眼」的
        内部动作，**不产生签署步骤** ⇒ ⇒ ⇒ 矩阵上写这两个值 ⇒ 那张矩阵
        「没有可签的步骤」⇒ ⇒ ⇒ 绑上去 = 交付物**一步都签不了**。

        ⇒ 版本侧 **13 值不动**（代码 / 合并数据字典 / SPEC 全不动）⇒ ⇒ ⇒
        矩阵侧**允许集** = 13 − 2 = 11 ⇒ ⇒ ⇒ **零 schema 变更**
        （词表在 `app/core/enums.py`：`MATRIX_VERSION_PURPOSES`）。

        ⚠️ **批准链矩阵豁免**（人裁 2026-12-19 · TODO-332）：批准链矩阵
        （`doc_type == "RECORD"`）不参与签发 ⇒ 不走本守卫；
        签发链矩阵严格 11 值。

        ⚠️ **422 而不是 400/409**：请求本身合法（是个字符串），但**取值**
        不在这张矩阵能承担的语义范围内 ⇒ ⇒ ⇒ 与「步骤不合法」同类
        （`SIGNATURE_MATRIX_INVALID` 也是 422）。
        """
        if version_purpose not in MATRIX_VERSION_PURPOSES:
            raise PcsError(
                f"版本目的 {version_purpose!r} 不属于签署"
                f"（矩阵侧只允许正式发布段与特殊段，内部审查类目不参与签署）",
                code="SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED",
                status=422,
            )

    @classmethod
    def _assert_doc_type_not_wildcard(cls, doc_type: str) -> None:
        """签发矩阵拒绝通配 `doc_type == "*"`（422）。

        ⚠️ 签发解析（`issue.py` / `equip_list/issuance.py`）逐字比较
        `matrix.doc_type == deliverable.deliverable_type` ⇒ 通配矩阵
        绑上去也永远签不出去 ⇒ 在写入侧就拦。
        """
        if doc_type == "*":
            raise PcsError(
                "签署矩阵的 doc_type 不能是 '*'（签发解析逐字比较文件类型，"
                "通配矩阵绑上去也永远签不出去）",
                code="SIGNATURE_MATRIX_DOC_TYPE_INVALID",
                status=422,
            )

    @classmethod
    async def create_matrix(
        cls,
        db: AsyncSession,
        *,
        matrix_name: str,
        module: str,
        doc_type: str,
        version_purpose: str,
        steps: list,
        status: str = "DRAFT",
    ) -> SignatureMatrix:
        """建一个矩阵模板（**不 commit** —— 事务边界归调用方）。

        ⚠️ **矩阵侧允许集 = 11 值**（人裁 2026-12-18 §③）：内部审查 2 值
        （`INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW`）**不属于签署**
        ⇒ ⇒ ⇒ 矩阵上不许写它们 ⇒ ⇒ ⇒ 422（不静默接受）。
        ⚠️ 批准链矩阵（`doc_type == "RECORD"`）豁免（人裁 2026-12-19 · TODO-332）。
        ⚠️ `doc_type == "*"` **拒绝**（`SIGNATURE_MATRIX_DOC_TYPE_INVALID` · 422）——
        签发解析逐字比较 `doc_type` ⇒ 通配矩阵绑上去也永远签不出去。
        """
        cls._assert_doc_type_not_wildcard(doc_type)
        if not cls.is_approval_chain_matrix(doc_type):
            cls._assert_matrix_purpose_allowed(version_purpose)
        validated = cls.validate_steps(steps)
        await cls._assert_name_free(db, matrix_name=matrix_name, status=status)
        matrix = SignatureMatrix(
            matrix_name=matrix_name,
            module=module,
            doc_type=doc_type,
            version_purpose=version_purpose,
            steps_json=[
                {
                    "step_order": s.step_order,
                    "sign_role": s.sign_role,
                    "required": s.required,
                    "can_self_check": s.can_self_check,
                    "can_skip": s.can_skip,
                }
                for s in validated
            ],
            status=status,
        )
        db.add(matrix)
        await db.flush()
        return matrix

    @classmethod
    async def get_matrix(
        cls, db: AsyncSession, *, matrix_id: uuid.UUID
    ) -> SignatureMatrix:
        """取矩阵；不存在 ⇒ 404。"""
        matrix = await db.get(SignatureMatrix, matrix_id)
        if matrix is None:
            raise PcsError(
                f"签署矩阵 {matrix_id} 不存在",
                code="SIGNATURE_MATRIX_NOT_FOUND",
                status=404,
            )
        return matrix

    @classmethod
    async def list_matrices(
        cls,
        db: AsyncSession,
        *,
        module: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[SignatureMatrix], int]:
        """列矩阵模板（分页）。返回 (items, total)。"""
        conditions = []
        if module:
            conditions.append(SignatureMatrix.module == module)
        if status:
            conditions.append(SignatureMatrix.status == status)
        total = int(
            await db.scalar(
                select(func.count()).select_from(SignatureMatrix).where(*conditions)
            )
            or 0
        )
        rows = (
            await db.execute(
                select(SignatureMatrix)
                .where(*conditions)
                .order_by(SignatureMatrix.created_at, SignatureMatrix.matrix_id)
                .limit(limit)
                .offset(offset)
            )
        ).scalars().all()
        return list(rows), total

    @classmethod
    async def update_matrix(
        cls,
        db: AsyncSession,
        *,
        matrix_id: uuid.UUID,
        matrix_name: str | None = None,
        module: str | None = None,
        doc_type: str | None = None,
        version_purpose: str | None = None,
        steps: list | None = None,
        status: str | None = None,
    ) -> SignatureMatrix:
        """改矩阵模板（**不 commit**）。`steps` 给了就**整体替换**。

        ## ⚠️ `doc_type` 改动的**写入侧闸**（评审 Important ② · 2026-12-15）

        签发时有一道闸比 `matrix.doc_type` 与 `deliverable.deliverable_type`
        （`DELIVERABLE_MATRIX_TYPE_MISMATCH` · 409）⇒ ⇒ ⇒ 而 `doc_type` 是
        **自由文本**、管理员可随手改 ⇒ ⇒ ⇒ 改完之后**所有**用这张矩阵的交付物
        都**永久签不出去** ⇒ ⇒ ⇒ 而**唯一**的恢复办法是把矩阵改回去
        ⇒ ⇒ ⇒ 必须在**写入时**就拦住。
        """
        if doc_type is not None:
            cls._assert_doc_type_not_wildcard(doc_type)
        matrix = await cls.get_matrix(db, matrix_id=matrix_id)
        if matrix_name is not None:
            await cls._assert_name_free(
                db,
                matrix_name=matrix_name,
                status=status if status is not None else matrix.status,
                exclude_matrix_id=matrix_id,
            )
            matrix.matrix_name = matrix_name
        if module is not None:
            matrix.module = module
        if doc_type is not None:
            if doc_type != matrix.doc_type:
                await cls._assert_doc_type_change_allowed(
                    db, matrix=matrix, new_doc_type=doc_type
                )
            matrix.doc_type = doc_type
        effective_doc_type = doc_type if doc_type is not None else matrix.doc_type
        effective_purpose = (
            version_purpose if version_purpose is not None else matrix.version_purpose
        )
        if not cls.is_approval_chain_matrix(effective_doc_type):
            # ⚠️ **矩阵侧允许集 = 11 值**（人裁 2026-12-18 §③）⇒ 改目的
            #    也在**写入侧**拦；批准链矩阵豁免（TODO-332）。
            #    从批准链改成签发链且未显式改目的时，也要校验存量目的。
            cls._assert_matrix_purpose_allowed(effective_purpose)
        if version_purpose is not None:
            matrix.version_purpose = version_purpose
        if status is not None:
            matrix.status = status
        if steps is not None:
            validated = cls.validate_steps(steps)
            matrix.steps_json = [
                {
                    "step_order": s.step_order,
                    "sign_role": s.sign_role,
                    "required": s.required,
                    "can_self_check": s.can_self_check,
                    "can_skip": s.can_skip,
                }
                for s in validated
            ]
        await db.flush()
        return matrix

    @classmethod
    async def _assert_doc_type_change_allowed(
        cls,
        db: AsyncSession,
        *,
        matrix: SignatureMatrix,
        new_doc_type: str,
    ) -> None:
        """矩阵**已被交付物用着**时 ⇒ 不许改 `doc_type`（409）。

        ## 为什么

        签发闸（`DeliverableService._assert_matrix_scope`）比的是
        `matrix.doc_type` 与 `deliverable.deliverable_type`
        ⇒ ⇒ ⇒ 改了 `doc_type` ⇒ ⇒ ⇒ 那些交付物在签发时**全部 409**
        ⇒ ⇒ ⇒ 而**唯一**的恢复办法 = 把矩阵改回去（= 数据靠人记性兜底）
        ⇒ ⇒ ⇒ 必须在**写入时**就拒。

        ## 判据

        **只查「`deliverable_type` 与新 `doc_type` 不一致」的交付物** ——
        一致的那些（`deliverable_type == new_doc_type`）改完照样能签
        ⇒ ⇒ ⇒ 不该被这条闸拦。
        """
        from app.models.deliverable import Deliverable

        orphans = (
            await db.execute(
                select(Deliverable.deliverable_id)
                .where(
                    Deliverable.matrix_id == matrix.matrix_id,
                    Deliverable.deliverable_type != new_doc_type,
                )
                .limit(1)
            )
        ).first()
        if orphans is None:
            return
        raise PcsError(
            code="SIGNATURE_MATRIX_DOC_TYPE_IN_USE",
            message=(
                f"签署矩阵 {matrix.matrix_name} 已被交付物使用，"
                f"不能把文件类型改成 {new_doc_type}（会让那些交付物签不出去）"
            ),
            status=409,
        )

    @classmethod
    async def bind_to_project(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        module: str,
        matrix_id: uuid.UUID,
    ) -> ProjectSignatureMatrixBinding:
        """把矩阵绑到项目 × 模块（**幂等**；换绑 = 改 matrix_id）。

        ⚠️ `(project_id, module)` 唯一约束（迁移 `p9_008`）⇒ 同一项目同一模块
        只可能有一行绑定 ⇒ 「谁该签这一步」不会有两个答案。

        ## 三道校验（都**响亮失败**，不静默）

        1. 矩阵必须 **ACTIVE** —— DRAFT/PENDING/OBSOLETE 的模板**不许**接管
           生产签署（否则「还没启用的模板」已经在签真实变更单了）。
        2. 矩阵的 `module` 必须与绑定的 `module` 一致（或 `*` = 全部模块）
           —— 否则一个为 RECORD 建的矩阵被绑成 CHANGE_NOTICE ⇒ 用**错误的角色集**
           去签变更单。
        3. 并发 ⇒ 撞唯一约束 ⇒ **SAVEPOINT** 回滚这一行 + 重读（不是 500）。
           ⚠️ `db.add()` 必须在 savepoint **之内**（`begin_nested()` 会先 flush
           一次 pending ⇒ savepoint 之外的 INSERT 不受保护）。
        """
        matrix = await cls.get_matrix(db, matrix_id=matrix_id)
        if matrix.status != "ACTIVE":
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 当前 {matrix.status}，"
                f"只有 ACTIVE 的矩阵可以绑定到项目",
                code="SIGNATURE_MATRIX_NOT_ACTIVE",
                status=422,
            )
        if matrix.module not in ("*", module):
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 属于模块 {matrix.module!r}，"
                f"不能绑成 {module!r}",
                code="SIGNATURE_MATRIX_MODULE_MISMATCH",
                status=422,
            )
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == module,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            binding.matrix_id = matrix.matrix_id
            await db.flush()
            return binding
        binding = ProjectSignatureMatrixBinding(
            project_id=project_id,
            module=module,
            matrix_id=matrix.matrix_id,
        )
        try:
            # ⚠️ `db.add` 必须在 savepoint **之内**（`begin_nested()` 会先 flush
            # pending ⇒ savepoint 之外的 INSERT 撞约束时会**中止整个事务**）。
            async with db.begin_nested():
                db.add(binding)
                await db.flush()
        except IntegrityError:
            # 并发：另一个请求先绑上了 ⇒ 重读那一行（不覆盖赢家的 matrix_id）
            existing = (
                await db.execute(
                    select(ProjectSignatureMatrixBinding).where(
                        ProjectSignatureMatrixBinding.project_id == project_id,
                        ProjectSignatureMatrixBinding.module == module,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                raise
            return existing
        return binding

    @classmethod
    async def unbind_from_project(
        cls, db: AsyncSession, *, project_id: uuid.UUID, module: str
    ) -> bool:
        """解绑（返回是否真删了一行）。"""
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == module,
                )
            )
        ).scalar_one_or_none()
        if binding is None:
            return False
        await db.delete(binding)
        await db.flush()
        return True

    # ------------------------------------------------------------------
    # 取得（惰性建行）
    # ------------------------------------------------------------------

    @classmethod
    async def ensure_change_notice_matrix(
        cls, db: AsyncSession, *, project_id: uuid.UUID
    ) -> SignatureMatrix:
        """取「变更单该用哪个矩阵」，没有就**建出来**。

        顺序：
        1. 项目**已绑定**的变更单矩阵 ⇒ 用它；
        2. 否则取**全局内置模板** `CHANGE_NOTICE_3_LEVEL`（没有就建）；
        3. 给项目建**绑定**（若还没有）。

        ⚠️ **绑定是签发的前置**：`DeliverableService._assert_matrix_bound`
        要求矩阵**真的绑在这个项目上**，否则变更单建出来了也**签不了**
        （409 `DELIVERABLE_MATRIX_UNBOUND`）。

        ⚠️ **不 commit**（事务边界归调用方）。

        Returns:
            该项目用的变更单签署矩阵。
        """
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == cls.CHANGE_NOTICE_MODULE,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            matrix = await db.get(SignatureMatrix, binding.matrix_id)
            if matrix is not None:
                # ⚠️ 绑着的矩阵必须 **ACTIVE** —— DRAFT/PENDING/OBSOLETE 的模板
                # 不该接管生产签署。**响亮失败**（不静默换回内置模板：静默换
                # 会让项目在**不知情**的情况下换了签署规则）。
                if matrix.status != "ACTIVE":
                    raise PcsError(
                        f"项目 {project_id} 绑定的签署矩阵 {matrix.matrix_name!r} "
                        f"当前 {matrix.status}，不是 ACTIVE",
                        code="SIGNATURE_MATRIX_NOT_ACTIVE",
                        status=409,
                    )
                return matrix

        matrix = await cls._get_or_create_builtin_matrix(db)
        await cls._ensure_binding(db, project_id=project_id, matrix_id=matrix.matrix_id)
        return matrix

    @classmethod
    async def _get_or_create_builtin_matrix(
        cls, db: AsyncSession
    ) -> SignatureMatrix:
        """全局内置模板（**幂等**：有就用，没有才建）。"""
        matrix = (
            await db.execute(
                select(SignatureMatrix).where(
                    SignatureMatrix.matrix_name == cls.DEFAULT_CHANGE_NOTICE_MATRIX_NAME,
                    SignatureMatrix.status == "ACTIVE",
                )
            )
        ).scalars().first()
        if matrix is not None:
            return matrix
        matrix = SignatureMatrix(
            matrix_name=cls.DEFAULT_CHANGE_NOTICE_MATRIX_NAME,
            module=cls.CHANGE_NOTICE_MODULE,
            doc_type=cls.CHANGE_NOTICE_MODULE,
            version_purpose="ISSUED_FOR_CHANGE",
            steps_json=[dict(s) for s in cls.DEFAULT_CHANGE_NOTICE_STEPS],
            status="ACTIVE",
        )
        db.add(matrix)
        await db.flush()
        return matrix

    @classmethod
    async def _ensure_binding(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        matrix_id: uuid.UUID,
        module: str | None = None,
    ) -> ProjectSignatureMatrixBinding:
        """项目 × 模块 的矩阵绑定（**幂等** + 并发安全）。

        ⚠️ **并发**：应用层的「先查后建」挡不住两个事务同时建 ⇒ 靠
        `(project_id, module)` 唯一约束兜底（迁移 `p9_008`）。
        撞约束 ⇒ **重读**那一行（而不是 500）——
        没有兜底的话，同一项目同一模块会绑到两个矩阵，
        之后每次解析绑定都 `MultipleResultsFound` ⇒ 该项目的变更单路径永久 500。

        ⚠️ `module` 缺省 = 变更单模块（历史口径）；记录级矩阵走
        `module='RECORD'`（P9B-2 · T-1）。
        """
        mod = module if module is not None else cls.CHANGE_NOTICE_MODULE
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == mod,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            binding.matrix_id = matrix_id
            return binding
        binding = ProjectSignatureMatrixBinding(
            project_id=project_id,
            module=mod,
            matrix_id=matrix_id,
        )
        try:
            # ⚠️ **SAVEPOINT 必须包住 `db.add`**：`Session.begin_nested()` 在
            # 发出 SAVEPOINT **之前**会先 flush 一次 pending（SQLAlchemy 2.0 的
            # `SessionTransaction._take_snapshot`：`if not is_begin: session.flush()`）
            # ⇒ 若 `db.add` 在 savepoint **之外**，那条会撞约束的 INSERT 就**不在
            # savepoint 里** ⇒ PostgreSQL 撞唯一约束会**中止整个事务**（25P02）
            # ⇒ 外层（矩阵/交付物）一起回滚 ⇒ 500。
            #
            # ⚠️ 反过来：savepoint **之前**的 pending（矩阵行）会在
            # `begin_nested()` 的那次 flush 里落库 ⇒ 它在 savepoint **之外**
            # ⇒ 回滚时不受影响 ✔（这正是我们要的：只回滚这一行绑定）。
            async with db.begin_nested():
                db.add(binding)
                await db.flush()
        except IntegrityError:
            # 并发：另一个事务先建了 ⇒ 重读那一行
            existing = (
                await db.execute(
                    select(ProjectSignatureMatrixBinding).where(
                        ProjectSignatureMatrixBinding.project_id == project_id,
                        ProjectSignatureMatrixBinding.module == mod,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                raise
            # ⚠️ **不覆盖**赢家的 matrix_id：并发下「最后写入者胜」会让
            # 输家**静默改掉**赢家的绑定（lost update）。
            return existing
        return binding

    # ------------------------------------------------------------------
    # 记录级矩阵（P9B-2 · T-1）
    # ------------------------------------------------------------------

    @classmethod
    async def resolve_project_matrix(
        cls, db: AsyncSession, *, project_id: uuid.UUID, module: str
    ) -> SignatureMatrix | None:
        """取项目在某模块上绑的**生效**矩阵（**没绑 ⇒ None**）。

        ## 口径与 `bind_to_project` 一致

        - 按 `(project_id, module)` 查绑定 —— 绑的是**哪个模块**由绑定行的
          `module` 列决定 ⇒ 绑了 STREAM 矩阵**不算** RECORD 矩阵。
        - 矩阵必须 **ACTIVE**（与 `bind_to_project` 的第 1 道校验同口径）
          ⇒ DRAFT/PENDING/OBSOLETE 的模板不许接管生产签署。
          ⚠️ 绑着但矩阵不是 ACTIVE ⇒ **响亮失败**（409），不静默换回内置模板
          —— 静默换会让项目在**不知情**的情况下换了签署规则。

        ## 为什么返回 `None` 而不是抛错

        「没绑」是**配置态**（调用方决定 422 还是别的），
        「绑了但不是 ACTIVE」是**错误态**（本方法直接抛 409）。
        ⇒ 两种情况**分开**，调用方才不会把「没配」和「配错了」混成一句。

        Returns:
            生效的矩阵；**没绑** ⇒ `None`。
        """
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == module,
                )
            )
        ).scalar_one_or_none()
        if binding is None:
            return None
        matrix = await db.get(SignatureMatrix, binding.matrix_id)
        if matrix is None:
            # 悬空绑定（矩阵行不在）⇒ 当作「没绑」⇒ 调用方给出可操作的提示
            return None
        if matrix.status != "ACTIVE":
            raise PcsError(
                f"项目 {project_id} 绑定的签署矩阵 {matrix.matrix_name!r} "
                f"当前 {matrix.status}，不是 ACTIVE",
                code="SIGNATURE_MATRIX_NOT_ACTIVE",
                status=409,
            )
        return matrix

    @classmethod
    async def ensure_default_record_matrix(
        cls, db: AsyncSession, *, project_id: uuid.UUID
    ) -> SignatureMatrix:
        """取「项目该用哪个记录级矩阵」，没有就**建出来并绑上**。

        ## 顺序（与 `ensure_change_notice_matrix` 同形，但**不覆盖**）

        1. 项目**已绑定**的 RECORD 矩阵 ⇒ **原样返回**（人工改过的绑定
           **不被夺走** —— 「谁该签」的决定权不在系统手里）；
        2. 否则取**全局内置模板** `DEFAULT_RECORD_3_LEVEL`（没有就建）；
        3. 给项目建**绑定**（若还没有）。

        ⚠️ **为什么不覆盖**：批准链（TODO-054 · R-17）由这份矩阵推导 ⇒
        系统擅自换一份 ⇒ 用户看到的「该谁批」**无征兆地**变了。

        ⚠️ **不 commit**（事务边界归调用方）。

        Returns:
            该项目用的记录级签署矩阵。
        """
        binding = (
            await db.execute(
                select(ProjectSignatureMatrixBinding).where(
                    ProjectSignatureMatrixBinding.project_id == project_id,
                    ProjectSignatureMatrixBinding.module == cls.RECORD_MODULE,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            matrix = await db.get(SignatureMatrix, binding.matrix_id)
            if matrix is not None:
                return matrix
            # ⚠️ 悬空绑定（矩阵行不在）⇒ 继续往下走，把绑定修回默认矩阵
            #    （FK 理论上不允许，但历史数据可能脏 ⇒ 不让它变成 500）
        matrix = await cls._get_or_create_default_record_matrix(db)
        await cls._ensure_binding(
            db,
            project_id=project_id,
            matrix_id=matrix.matrix_id,
            module=cls.RECORD_MODULE,
        )
        return matrix

    @classmethod
    async def _get_or_create_default_record_matrix(
        cls, db: AsyncSession
    ) -> SignatureMatrix:
        """全局内置记录级模板（**幂等**：有就用，没有才建）。

        ⚠️ 并发兜底（评审 #6，与 `_ensure_binding` / bug-2062 同族同修）：
        首个项目并发建时两个事务都 SELECT-见空（READ COMMITTED）⇒ 都 INSERT
        ⇒ 输家撞 `(matrix_name, status)` 唯一约束（p9_010）⇒ 未捕获 ⇒ 500
        且**整个项目创建回滚** ⇒ savepoint 内 INSERT + 撞约束**重读赢家的行**。
        """
        matrix = (
            await db.execute(
                select(SignatureMatrix).where(
                    SignatureMatrix.matrix_name == cls.DEFAULT_RECORD_MATRIX_NAME,
                    SignatureMatrix.status == "ACTIVE",
                )
            )
        ).scalars().first()
        if matrix is not None:
            return matrix
        matrix = SignatureMatrix(
            matrix_name=cls.DEFAULT_RECORD_MATRIX_NAME,
            module=cls.RECORD_MODULE,
            doc_type=cls.RECORD_MODULE,
            version_purpose="ISSUED_FOR_USE",
            steps_json=[dict(s) for s in cls.DEFAULT_RECORD_STEPS],
            status="ACTIVE",
        )
        try:
            # ⚠️ `db.add` 必须在 savepoint **之内**（`begin_nested()` 会先 flush
            # pending ⇒ savepoint 之外的 INSERT 撞约束时会**中止整个事务**——
            # 调用方（POST /projects）的项目 INSERT 与本插入同事务，整体回滚。
            async with db.begin_nested():
                db.add(matrix)
                await db.flush()
        except IntegrityError:
            winner = (
                await db.execute(
                    select(SignatureMatrix).where(
                        SignatureMatrix.matrix_name == cls.DEFAULT_RECORD_MATRIX_NAME,
                        SignatureMatrix.status == "ACTIVE",
                    )
                )
            ).scalars().first()
            if winner is None:
                raise
            return winner
        return matrix

    # ------------------------------------------------------------------
    # 签发链（交付物签发）—— 批 2 · Task 2b
    # ------------------------------------------------------------------

    @classmethod
    async def bind_issuance_matrix(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
        matrix_id: uuid.UUID,
    ) -> ProjectIssuanceMatrixBinding:
        """把矩阵绑到「项目 × 交付物类型 × 目的」（**幂等**；换绑 = 改 matrix_id）。

        ⚠️ 与 `bind_to_project`（**批准链** · 项目 × 模块）**是两件事**：
        批准链那张表**一个字都没动**（记录送审 / 待办 / 批准人推导零风险）。

        ## 四道校验（都**响亮失败**，不静默）

        1. 目的必须在**矩阵侧允许集 11 值**内（人裁 2026-12-18 §③）
           —— 内部审查 2 值**不属于签署** ⇒ ⇒ ⇒ 矩阵侧不许有。
        2. 矩阵必须 **ACTIVE** —— DRAFT/PENDING/OBSOLETE 的模板不许接管生产签署。
        3. 矩阵的 `doc_type` 必须与绑定的 `doc_type` **逐字相等**（不允许 `*`）
           —— 否则一张为设备表建的矩阵被绑成计算书的签发矩阵 ⇒ 用**错误的角色集**
           去签正式版。
        4. 矩阵的 `version_purpose` 必须与绑定的 `version_purpose` **逐字相等**
           —— 签发链的粒度就是 (类型 × 目的) ⇒ 不等 ⇒ 这张矩阵**不是**这张
           交付物在这个阶段的矩阵 ⇒ 绑上去只会让签发时拿到**错的签署内容**。

        ## 并发

        撞 `(project_id, doc_type, version_purpose)` 唯一约束 ⇒ **SAVEPOINT**
        回滚这一行 + 重读赢家（不覆盖赢家的 matrix_id ⇒ 无 lost update）。
        """
        if version_purpose not in MATRIX_VERSION_PURPOSES:
            raise PcsError(
                f"版本目的 {version_purpose} 不属于签署"
                f"（矩阵侧只允许正式发布段与特殊段，内部审查类目不参与签署）",
                code="SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED",
                status=422,
            )
        matrix = await cls.get_matrix(db, matrix_id=matrix_id)
        if matrix.status != "ACTIVE":
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 当前 {matrix.status}，"
                f"只有 ACTIVE 的矩阵可以绑定到项目",
                code="SIGNATURE_MATRIX_NOT_ACTIVE",
                status=422,
            )
        if matrix.doc_type != doc_type:
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 的文件类型是 {matrix.doc_type!r}，"
                f"不能绑成 {doc_type!r}",
                code="SIGNATURE_MATRIX_DOC_TYPE_MISMATCH",
                status=422,
            )
        if matrix.version_purpose != version_purpose:
            raise PcsError(
                f"签署矩阵 {matrix.matrix_name!r} 的版本目的是 "
                f"{matrix.version_purpose!r}，不能绑成 {version_purpose!r}"
                f"（签发链的矩阵粒度 = 交付物类型 × 目的）",
                code="SIGNATURE_MATRIX_PURPOSE_MISMATCH",
                status=422,
            )
        binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding).where(
                    ProjectIssuanceMatrixBinding.project_id == project_id,
                    ProjectIssuanceMatrixBinding.doc_type == doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            binding.matrix_id = matrix.matrix_id
            await db.flush()
            return binding
        binding = ProjectIssuanceMatrixBinding(
            project_id=project_id,
            doc_type=doc_type,
            version_purpose=version_purpose,
            matrix_id=matrix.matrix_id,
        )
        try:
            # ⚠️ `db.add` 必须在 savepoint **之内**（`begin_nested()` 会先 flush
            # pending ⇒ savepoint 之外的 INSERT 不受保护 ⇒ 撞约束会中止整个事务）。
            async with db.begin_nested():
                db.add(binding)
                await db.flush()
        except IntegrityError:
            existing = (
                await db.execute(
                    select(ProjectIssuanceMatrixBinding).where(
                        ProjectIssuanceMatrixBinding.project_id == project_id,
                        ProjectIssuanceMatrixBinding.doc_type == doc_type,
                        ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                raise
            return existing
        return binding

    @classmethod
    async def unbind_issuance_matrix(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
    ) -> bool:
        """解绑签发矩阵（返回是否真删了一行）。"""
        binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding).where(
                    ProjectIssuanceMatrixBinding.project_id == project_id,
                    ProjectIssuanceMatrixBinding.doc_type == doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                )
            )
        ).scalar_one_or_none()
        if binding is None:
            return False
        await db.delete(binding)
        await db.flush()
        return True

    @classmethod
    async def resolve_issuance_matrix(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
    ) -> SignatureMatrix | None:
        """取项目在 (交付物类型 × 目的) 上绑的**生效**签发矩阵。

        ⚠️ **只认项目自己的绑定**（`project_issuance_matrix_bindings`）
        ⇒ ⇒ ⇒ **不做全局兜底** ⇒ ⇒ ⇒ 别的项目的矩阵**永远不会被本项目捡走**
        （跨项目签署泄漏）。
        ⇒ ⇒ ⇒ 内置默认模板由 `ensure_issuance_matrix` **惰性建 + 建项目绑定行**
        走同一条路（与 `ensure_change_notice_matrix` 同形）。

        Returns:
            生效的矩阵；**没绑** ⇒ `None`。
        """
        binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding).where(
                    ProjectIssuanceMatrixBinding.project_id == project_id,
                    ProjectIssuanceMatrixBinding.doc_type == doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                )
            )
        ).scalar_one_or_none()
        if binding is None:
            return None
        matrix = await db.get(SignatureMatrix, binding.matrix_id)
        if matrix is None:
            # 悬空绑定（矩阵行不在）⇒ 当作「没绑」⇒ 调用方走惰性建默认模板
            return None
        if matrix.status != "ACTIVE":
            raise PcsError(
                f"项目 {project_id} 的签发矩阵 {matrix.matrix_name!r} "
                f"当前 {matrix.status}，不是 ACTIVE",
                code="SIGNATURE_MATRIX_NOT_ACTIVE",
                status=409,
            )
        return matrix

    @classmethod
    async def ensure_issuance_matrix(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
        seed_matrix: SignatureMatrix | None = None,
    ) -> SignatureMatrix:
        """取 (类型 × 目的) 的签发矩阵，没有就**建出来**（内置默认模板）。

        ## 顺序（与 `ensure_change_notice_matrix` 同形）

        1. 项目**已绑定**的签发矩阵 ⇒ **原样返回**（人工改过的绑定**不被夺走**）；
        2. 否则按 **SPEC §2.4「版本目的 → 默认签署矩阵」**取模板；
           模板矩阵不存在 ⇒ **建出来**（全局共享，固定名 ⇒ 幂等）；
        3. 给项目建**签发绑定行**（若还没有）⇒ ⇒ ⇒ 下次直接命中第 1 步。

        ⚠️ **不覆盖**：项目自建的矩阵（步骤更贴合项目实际）**不被内置模板夺走**
        ⇒ ⇒ ⇒ 「谁该签这一步」的决定权在人手里。

        ## `seed_matrix`（**首建绑定时**的种子矩阵）

        调用方手上**已经有一张该用的矩阵**（例：变更单路径上项目已绑的
        变更单矩阵）⇒ ⇒ ⇒ 用它当种子建绑定 ⇒ ⇒ ⇒ **签名步骤不变**
        ⇒ ⇒ ⇒ 不必先落成内置模板再换过去。

        ⚠️ **种子必须逐字匹配那对维度**（`doc_type` + `version_purpose`）
        ⇒ ⇒ ⇒ 否则**不采用**（走内置模板）⇒ ⇒ ⇒ 逐值相等闸（人裁 ④）
        在签发时仍成立 ⇒ ⇒ ⇒ 不会签出「矩阵目的 ≠ 请求目的」的版本。

        ⚠️ **不 commit**（事务边界归调用方）。
        """
        matrix = await cls.resolve_issuance_matrix(
            db,
            project_id=project_id,
            doc_type=doc_type,
            version_purpose=version_purpose,
        )
        if matrix is not None:
            return matrix
        if (
            seed_matrix is not None
            and seed_matrix.doc_type == doc_type
            and seed_matrix.version_purpose == version_purpose
        ):
            matrix = seed_matrix
        else:
            matrix = await cls._get_or_create_builtin_issuance_matrix(
                db, doc_type=doc_type, version_purpose=version_purpose
            )
        await cls._ensure_issuance_binding(
            db,
            project_id=project_id,
            doc_type=doc_type,
            version_purpose=version_purpose,
            matrix_id=matrix.matrix_id,
        )
        return matrix

    @classmethod
    async def _get_or_create_builtin_issuance_matrix(
        cls, db: AsyncSession, *, doc_type: str, version_purpose: str
    ) -> SignatureMatrix:
        """内置默认签发矩阵（**按固定名查找** ⇒ 不会有第二个答案）。

        ⚠️ **为什么按固定名而不是按 (doc_type, purpose) 查**：
        按 (doc_type, purpose) 查会命中**别的项目**建的矩阵（E2E 种子矩阵就是
        全局行）⇒ ⇒ ⇒ 跨项目签署泄漏 ⇒ ⇒ ⇒ 而且**同 (类型, 目的) 有两张全局
        矩阵时**「谁该签这一步」有两个答案 ⇒ ⇒ ⇒ 固定名 ⇒ 全局只有一份。

        ⚠️ **命名**：`<交付物类型>_<版本目的>`（例：`CALCULATION_BOOK_ISSUED_FOR_DESIGN`）
        ⇒ ⇒ ⇒ 与「模板名 + 交付物类型 + 目的」相比更短，且**唯一键就是那对维度**。
        ⚠️ **变更单是例外**：`(CHANGE_NOTICE, ISSUED_FOR_CHANGE)` 复用**既有**行
        `CHANGE_NOTICE_3_LEVEL`（它已经是那张矩阵 ⇒ 不建第二份 ⇒ 免得
        「同一个 (类型, 目的) 两张矩阵」）。
        """
        name = cls._builtin_matrix_name(doc_type, version_purpose)
        matrix = (
            await db.execute(
                select(SignatureMatrix).where(
                    SignatureMatrix.matrix_name == name,
                    SignatureMatrix.status == "ACTIVE",
                )
            )
        ).scalars().first()
        if matrix is not None:
            return matrix
        # ⚠️ **模板查找有两层**（人裁 2026-12-18 §②「矩阵粒度 = 类型 × 目的」）：
        #   ① `(类型, 目的)` 覆盖表（**人裁明写**的组合 ⇒ 优先）
        #   ② SPEC §2.4「按目的」映射表（**兜底** ⇒ 其余类型仍按目的取）
        template = cls.BUILTIN_MATRIX_BY_DOC_PURPOSE.get(
            (doc_type, version_purpose)
        ) or cls.DEFAULT_MATRIX_BY_PURPOSE.get(version_purpose)
        if template is None:
            # ⚠️ **防御性分支**：目的不在 SPEC §2.4 映射表里 ⇒ 没有默认模板
            #    ⇒ ⇒ ⇒ 响亮失败（不猜步骤 —— 猜出来的签署链是骗人的）。
            raise PcsError(
                f"版本目的 {version_purpose} 没有默认签署矩阵"
                f"（SPEC §2.4 映射表里没有它）",
                code="SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED",
                status=422,
            )
        steps = cls.BUILTIN_MATRIX_TEMPLATES[template]
        matrix = SignatureMatrix(
            matrix_name=name,
            module="*",
            doc_type=doc_type,
            version_purpose=version_purpose,
            steps_json=[dict(s) for s in steps],
            status="ACTIVE",
        )
        try:
            # ⚠️ `db.add` 必须在 savepoint **之内**（并发建同名矩阵 ⇒ 撞
            # `(matrix_name, status)` 唯一约束 ⇒ 未捕获 ⇒ 500 且整个事务回滚）。
            async with db.begin_nested():
                db.add(matrix)
                await db.flush()
        except IntegrityError:
            winner = (
                await db.execute(
                    select(SignatureMatrix).where(
                        SignatureMatrix.matrix_name == name,
                        SignatureMatrix.status == "ACTIVE",
                    )
                )
            ).scalars().first()
            if winner is None:
                raise
            return winner
        return matrix

    @classmethod
    def _builtin_matrix_name(cls, doc_type: str, version_purpose: str) -> str:
        """内置默认签发矩阵的**固定名**（唯一键 = 那对维度）。"""
        if (
            doc_type == cls.CHANGE_NOTICE_MODULE
            and version_purpose == "ISSUED_FOR_CHANGE"
        ):
            # ⚠️ 变更单复用**既有**内置行（`CHANGE_NOTICE_3_LEVEL`）⇒ 不建第二份。
            return cls.DEFAULT_CHANGE_NOTICE_MATRIX_NAME
        return f"{doc_type}_{version_purpose}"

    @classmethod
    async def _ensure_issuance_binding(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
        matrix_id: uuid.UUID,
    ) -> ProjectIssuanceMatrixBinding:
        """签发绑定行（**幂等** + 并发安全）。

        ⚠️ **并发**：应用层「先查后建」挡不住两个事务同时建 ⇒ 靠
        `(project_id, doc_type, version_purpose)` 唯一约束兜底 ⇒ 撞约束 ⇒
        **重读**那一行（不覆盖赢家的 matrix_id ⇒ 无 lost update）。
        """
        binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding).where(
                    ProjectIssuanceMatrixBinding.project_id == project_id,
                    ProjectIssuanceMatrixBinding.doc_type == doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            binding.matrix_id = matrix_id
            await db.flush()
            return binding
        binding = ProjectIssuanceMatrixBinding(
            project_id=project_id,
            doc_type=doc_type,
            version_purpose=version_purpose,
            matrix_id=matrix_id,
        )
        try:
            async with db.begin_nested():
                db.add(binding)
                await db.flush()
        except IntegrityError:
            existing = (
                await db.execute(
                    select(ProjectIssuanceMatrixBinding).where(
                        ProjectIssuanceMatrixBinding.project_id == project_id,
                        ProjectIssuanceMatrixBinding.doc_type == doc_type,
                        ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                raise
            return existing
        return binding

    @classmethod
    async def resolve_matrix_for_version(
        cls,
        db: AsyncSession,
        *,
        project_id: uuid.UUID,
        doc_type: str,
        version_purpose: str,
        fallback: SignatureMatrix | None = None,
    ) -> SignatureMatrix | None:
        """**只读**地解析「这个版本该按哪张矩阵签」（签署 / 待办路径用）。

        ## 顺序

        1. 项目**签发绑定**（`(project, 类型, 目的)`）—— 人工配置优先；
        2. 交付物**自带矩阵**（`fallback`）—— 历史行为（老版本没有快照时用）。

        ⚠️ **只读**（**不建任何行**）⇒ ⇒ ⇒ 签署 / 待办**不产生副作用**
        ⇒ ⇒ ⇒ 默认模板只在**签发**时惰性建（`ensure_issuance_matrix`）。

        ⚠️ **为什么不抛 `SIGNATURE_MATRIX_NOT_ACTIVE`**：签发时绑着、签到一半
        管理员把矩阵改成 OBSOLETE ⇒ 版本**已经冻结了快照**（签署按快照走）
        ⇒ ⇒ ⇒ 这条路径只服务**老版本**（没快照）⇒ ⇒ ⇒ 宁可回落也不拦住签署。
        """
        binding = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding).where(
                    ProjectIssuanceMatrixBinding.project_id == project_id,
                    ProjectIssuanceMatrixBinding.doc_type == doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose == version_purpose,
                )
            )
        ).scalar_one_or_none()
        if binding is not None:
            matrix = await db.get(SignatureMatrix, binding.matrix_id)
            if matrix is not None and matrix.status == "ACTIVE":
                return matrix
        return fallback

    @classmethod
    async def list_issuance_bindings(
        cls, db: AsyncSession, *, project_id: uuid.UUID
    ) -> list[IssuanceMatrixBinding]:
        """列项目的**签发链**矩阵绑定（**带归一化的步骤**）。

        ⚠️ 与 `list_project_bindings`（**批准链**）**分开** ⇒ ⇒ ⇒ 前端两个
        页面各看各的 ⇒ ⇒ ⇒ 不混。
        """
        rows = (
            await db.execute(
                select(ProjectIssuanceMatrixBinding, SignatureMatrix)
                .join(
                    SignatureMatrix,
                    SignatureMatrix.matrix_id
                    == ProjectIssuanceMatrixBinding.matrix_id,
                )
                .where(ProjectIssuanceMatrixBinding.project_id == project_id)
                .order_by(
                    ProjectIssuanceMatrixBinding.doc_type,
                    ProjectIssuanceMatrixBinding.version_purpose,
                )
            )
        ).all()
        out: list[IssuanceMatrixBinding] = []
        for binding, matrix in rows:
            out.append(
                IssuanceMatrixBinding(
                    doc_type=binding.doc_type,
                    version_purpose=binding.version_purpose,
                    matrix_id=matrix.matrix_id,
                    matrix_name=matrix.matrix_name,
                    status=matrix.status,
                    steps=tuple(cls.parse_steps(matrix)),
                )
            )
        return out

    @classmethod
    async def list_project_bindings(
        cls, db: AsyncSession, *, project_id: uuid.UUID
    ) -> list[ProjectMatrixBinding]:
        """列项目绑的矩阵（**带归一化的步骤**）。

        ⚠️ **为什么归一化**：前端要的是「第 1 步该谁签」⇒ 直接给
        `steps_json` 原样 ⇒ 前端得自己再写一份解析逻辑（**第二份真相源**）
        ⇒ 归一化在后端做一次（`parse_steps` 是**唯一**解析口）。

        ⚠️ 项目**没绑**矩阵 ⇒ **空列表**（不是 404）⇒ 前端**不猜**
        （不禁用送审按钮）⇒ 后端 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND` 兜底。
        """
        rows = (
            await db.execute(
                select(ProjectSignatureMatrixBinding, SignatureMatrix)
                .join(
                    SignatureMatrix,
                    SignatureMatrix.matrix_id
                    == ProjectSignatureMatrixBinding.matrix_id,
                )
                .where(ProjectSignatureMatrixBinding.project_id == project_id)
                .order_by(ProjectSignatureMatrixBinding.module)
            )
        ).all()
        out: list[ProjectMatrixBinding] = []
        for binding, matrix in rows:
            out.append(
                ProjectMatrixBinding(
                    module=binding.module,
                    matrix_id=matrix.matrix_id,
                    matrix_name=matrix.matrix_name,
                    status=matrix.status,
                    steps=tuple(cls.parse_steps(matrix)),
                )
            )
        return out


__all__ = [
    "IssuanceMatrixBinding",
    "MatrixStep",
    "ProjectMatrixBinding",
    "SignatureMatrixService",
]
