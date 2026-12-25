"""调节阀 Cv 计算 Pydantic schema（P6-1 Task 10 / SPEC §3.2.1 / P6-1.5 C-07）。

CvCalculateRequest 21+ 字段对齐 SPEC §3.2.1.1~1.4（液体/气体/阻塞流/噪音）+ §3.2.1.6
（21 列 ORM schema）；CvCalculateResponse 回填 CvResult 主键 + outlet stream。

设计要点：
- `extra='forbid'` 拒绝未知字段（V1.14 PsvCalculateRequest 历史教训；
  .wolf/cerebrum.md Do-Not-Repeat）
- 所有 Field description 含中文
- standard_profile_code 默认 IEC_60534（P6-1.5 C-07 评审委员会 2026-09-24 裁决；
  原 ADR-0028 V1.1 默认 API-60534 已废止）
- design_stage 默认 BASIC（OPEN-009）

不做：
- 不实现 record_hash 算法（service 层复用 calc_lineage.compute_record_hash）
- 不实现 CvEngine 计算（Task 8 已交付）
- 不实现 outlet stream（Task 9 已交付；本 schema 仅返回 outlet_stream_id）
"""
from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.data_sheet import ValveDataSheet
from app.schemas.payload_base import none_is_absent


class CvCalculateRequest(BaseModel):
    """调节阀 Cv 计算请求体（POST /api/v1/cv/calculate）。

    字段对齐 SPEC §3.2.1.1~1.4 液体/气体/阻塞流/噪音 + §3.2.1.6 schema。

    严格模式：未知字段 → 422 ValidationError（不静默吞）。
    """

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    # 上下文（5 字段）
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str | None = Field(
        None,
        description="设备位号（CV- 前缀在 outlet.properties.device 补；缺省自动生成 8 hex）",
    )
    design_stage: Literal["BASIC", "DETAIL"] = Field(
        "BASIC", description="设计阶段 BASIC（基础设计）/ DETAIL（详细设计）"
    )
    standard_profile_code: str = Field(
        "IEC_60534",
        description=(
            "执行标准 profile code（C-07 裁决 2026-09-24：默认 IEC_60534；"
            "GB/T 4213 等同采用 IEC 60534-2-1:2011，仅溯源不参与公式）"
        ),
    )

    # 流体相态（1 字段，必填）
    fluid_phase: Literal["LIQUID", "GAS", "TWO_PHASE"] = Field(
        ..., description="流体相态：LIQUID 液体 / GAS 气体 / TWO_PHASE 两相流"
    )

    # 工况（必填核心三项 + 工况扩展）
    # ⚠️ **TODO-274（清理计划 §1.4 · D8-A）**：`Q_m3h` 由**必填**改「**LIQUID 路径必填**」
    # ⇒ ⇒ ⇒ 契约层**不能**再把它列进 `required`（否则气体请求被一个它根本不用的量卡住）
    # ⇒ ⇒ ⇒ 缺省时的判定见 `app/services/cv/cv_phase_rules.py`（按相态聚合缺哪几个）。
    Q_m3h: float | None = Field(
        None, description="体积流量 m³/h（**LIQUID 路径必填**；GAS 路径用 Q_Nm3h）"
    )
    Q_Nm3h: float | None = Field(
        None,
        description="标况体积流量 Nm³/h（**GAS / TWO_PHASE 路径必填**；LIQUID 路径不用）",
    )
    P1_pa: float = Field(..., description="阀前绝压 Pa")
    P2_pa: float = Field(..., description="阀后绝压 Pa")
    T1_k: float = Field(..., description="入口温度 K")
    SG: float | None = Field(None, description="液体相对密度（SG = ρ/1000，LIQUID 必填）")
    rho: float | None = Field(None, description="密度 kg/m³（与 SG 二选一）")
    M: float | None = Field(None, description="分子量 kg/kmol（GAS 必填）")
    Z: float | None = Field(None, description="压缩因子（GAS 必填）")
    gamma: float | None = Field(None, description="气体绝热指数 Cp/Cv（GAS 必填）")
    dP_bar: float | None = Field(
        None, description="压差 bar（LIQUID 专用；GAS 路径用 dP_pa）"
    )
    dP_pa: float | None = Field(
        None, description="压差 Pa（GAS 专用；LIQUID 路径用 dP_bar）"
    )

    # 阀门修正（5 字段；默认值覆盖 IEC 60534-2-1 典型）
    FL: float | None = Field(0.9, description="液体临界压力比恢复系数（IEC 60534-2-1 §5.2）")
    FF: float | None = Field(0.96, description="阀门几何系数（典型 0.96）")
    Pv: float | None = Field(None, description="蒸汽压 Pa（LIQUID 阻塞判定用）")
    Pc: float | None = Field(None, description="临界压力 Pa（LIQUID 阻塞判定用）")
    xT: float | None = Field(0.7, description="临界压差比（GAS 阻塞判定用，典型 0.4~0.8）")

    # 来源流（1 字段；outlet 链锚点）
    source_stream_id: uuid.UUID = Field(
        ..., description="源流 UUID（outlet.upstream_stream_id 锚点）"
    )

    # 批 4b（TODO-026）：PCS-DICT-007-SUP-004 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: ValveDataSheet | None = Field(
        default=None,
        description="PCS-DICT-007-SUP-004 §2.1 valve_data_sheet_json（客户端透传）",
        exclude_if=none_is_absent,
    )


class CvCalculateResponse(BaseModel):
    """调节阀 Cv 计算响应（POST /api/v1/cv/calculate 201）。

    回填 CvResult 主键 + 关键结果字段 + outlet stream 锚点。

    P6-4 Task 5（C-24 Masonelian fl）：V1.2 D3 严格 — fl / flash_steam_rate_kg_s
    走 JSONB 容器（output_json），masonelian_model 走 ORM 列。响应层 3 字段全部
    Optional（默认 None），保持 V1.0 兼容：仅 LIQUID 路径填充；GAS/VAPOR 路径
    闪蒸修正无强物理意义，保持 None。
    """

    model_config = ConfigDict(protected_namespaces=())

    cv_result_id: uuid.UUID = Field(..., description="CvResult 主键 cv_id（计算记录 UUID）")
    tag_number: str = Field(..., description="设备位号（CV-{tag_number} 为 outlet device 名）")
    fluid_phase: str = Field(..., description="流体相态 LIQUID/GAS/TWO_PHASE")
    Cv_calculated: float = Field(..., description="计算 Cv（流量系数，US 单位制 GPM/psi）")
    Cv_selected: float | None = Field(None, description="圆整到标准系列的 Cv")
    choked: bool = Field(..., description="是否阻塞流（IEC 60534-2-1 §5.2.1/§6.3）")
    cavitation: bool = Field(False, description="液体空化标记（IEC 60534-2-1 §5.3，LIQUID 路径）")
    flashing: bool = Field(False, description="液体闪蒸标记（IEC 60534-2-1 §5.4，LIQUID 路径）")
    noise_sil_db: float | None = Field(None, description="简化法噪音估算 dB（IEC 60534-8-3）")
    # P6-4 Task 5（C-24 Masonelian fl / SPEC §3.2.1.5）3 字段
    # V1.2 D3：masonelian_model 走 ORM 列；fl/flash_steam_rate_kg_s 走 JSONB 容器
    # Optional 保持 V1.0 兼容（仅 LIQUID 路径填充；GAS/VAPOR 保持 None）
    fl: float | None = Field(
        None,
        description="Masonelian fl 修正系数（无量纲；SPEC §3.2.1.5 Eq.5；LIQUID 路径填充）",
    )
    flash_steam_rate_kg_s: float | None = Field(
        None,
        description="闪蒸蒸汽量估算 kg/s（强公式；LIQUID 路径填充；GAS/VAPOR 保持 None）",
    )
    masonelian_model: str | None = Field(
        None,
        description="Masonelian fl 模型口径：MASONELIAN_1973（默认）/ CHAPMAN_JANS / TONG",
    )
    # ⚠️ **TODO-274（清理计划 §1.4 · D8-A · 人裁点默认口径①）**
    # ⇒ `TWO_PHASE` 走的是**同一条气相分支**（`cv_engine.py`「TwoPhase 详细法留 P6+」）
    # ⇒ ⇒ ⇒ 放开 GAS 会**顺带放出两相流的近似结果** ⇒ ⇒ ⇒ 必须在响应里**标注**，
    #      否则用户会把近似值当精确值用（**静默降级**）。
    approximation_note: str | None = Field(
        None,
        description=(
            "近似说明（仅 TWO_PHASE 非空）：当前按气相近似分支计算 ⇒ 结果为近似值；"
            "两相流详细法待 P6+"
        ),
    )
    standard_profile_code: str = Field(
        ...,
        description="执行标准 profile code（C-07：默认 IEC_60534）",
    )
    design_stage: str = Field(..., description="设计阶段 BASIC/DETAIL（OPEN-009）")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希（SHA-256 截断）")
    outlet_stream_id: uuid.UUID = Field(..., description="出口流 UUID（DEVICE_CALCULATED）")


class CvCalculateResultResponse(BaseModel):
    """调节阀 Cv 只算不落库响应（POST /api/v1/cv/calculate 200）。"""

    model_config = ConfigDict(protected_namespaces=())

    fluid_phase: Literal["LIQUID", "GAS", "TWO_PHASE"] = Field(
        ..., description="流体相态 LIQUID/GAS/TWO_PHASE"
    )
    Cv_calculated: float = Field(..., description="计算 Cv（流量系数，US 单位制 GPM/psi）")
    Cv_selected: float | None = Field(None, description="圆整到标准系列的 Cv")
    choked: bool = Field(..., description="是否阻塞流（IEC 60534-2-1 §5.2.1/§6.3）")
    cavitation: bool = Field(False, description="液体空化标记（IEC 60534-2-1 §5.3，LIQUID 路径）")
    flashing: bool = Field(False, description="液体闪蒸标记（IEC 60534-2-1 §5.4，LIQUID 路径）")
    noise_sil_db: float | None = Field(None, description="简化法噪音估算 dB（IEC 60534-8-3）")
    fl: float | None = Field(None, description="Masonelian fl 修正系数")
    flash_steam_rate_kg_s: float | None = Field(None, description="闪蒸蒸汽量估算 kg/s")
    masonelian_model: str | None = Field(None, description="Masonelian fl 模型口径")
    approximation_note: str | None = Field(None, description="两相流近似说明")
    standard_profile_code: str = Field(..., description="执行标准 profile code")
    design_stage: Literal["BASIC", "DETAIL"] = Field(..., description="设计阶段 BASIC/DETAIL")


__all__ = ["CvCalculateRequest", "CvCalculateResponse", "CvCalculateResultResponse"]
