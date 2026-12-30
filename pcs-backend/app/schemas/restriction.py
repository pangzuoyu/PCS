"""限制装置计算 Pydantic schema（P6-1 Task 14 / SPEC §3.2.2 + P6-2 S-01 闪蒸联动 +
P6-6A-7 drain orifice sizing inverse problem）。

RestrictionCalculateRequest 字段对齐 SPEC §3.2.2.1~4（孔板/文丘里/喷嘴/多级降压）
+ §3.2.2.6（13 列 ORM schema）+ 上下文 + P6-2 S-01 闪蒸校核 + HEM 模型字段；
RestrictionCalculateResponse 回填 RestrictionResult 主键 + 闪蒸元数据 + outlet stream。

DrainOrificeSizeRequest / DrainOrificeSizeResponse（OPEN-P6-6A-7 / SPEC §3.7.2）：
排污孔板 sizing inverse problem（已知泄放量 W + 工况反推 orifice diameter d）。

P6-2 S-01 新增：
- Request：`fluid` / `upstream_T_K` / `rho_l_kg_m3` / `rho_v_kg_m3` / `x_vapor_outlet`
- Response：`flashing` / `P_sat_pa` / `vapor_fraction_at_outlet` / `model_used`

设计要点：
- `extra='forbid'` 拒绝未知字段（V1.14 PsvCalculateRequest 历史教训；
  .wolf/cerebrum.md Do-Not-Repeat）
- 所有 Field description 含中文
- standard_profile_code 默认 ISO-5167
- design_stage 默认 BASIC（OPEN-009）

不做：
- 不实现 record_hash 算法（service 层复用 calc_lineage.compute_record_hash）
- 不实现 RestrictionEngine 计算（P6-1 已交付 + P6-2 S-01 升级）
- 不实现 outlet stream（P6-1 Task 13 已交付；本 schema 仅返回 outlet_stream_id）
- 不实现 drain-orifice sizing 计算（P6-6A-7 service 已交付）
"""
from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.data_sheet import RestrictionDataSheet
from app.schemas.payload_base import none_is_absent

# ---------------------------------------------------------------------------
# P6-6A-7 / OPEN-P6-6A-7：drain orifice sizing（inverse problem；SPEC §3.7.2）
# ---------------------------------------------------------------------------


class DrainOrificeSizeRequest(BaseModel):
    """排污孔板 sizing 请求体（POST /api/v1/restriction/drain-orifice/size）。

    OPEN-P6-6A-7 inverse problem：已知泄放量 W + 工况反推 orifice diameter d。
    仅适用于阻塞流场景（SPEC §3.7.2 sizing 仅在临界流成立）。

    严格模式：未知字段 → 422 ValidationError（与 RestrictionCalculateRequest 一致）。
    """

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    inlet_pressure_kpa: float = Field(..., gt=0, description="上游压力 P₁（kPa）")
    outlet_pressure_kpa: float = Field(..., ge=0, description="下游压力 P₂（kPa）")
    temperature_k: float = Field(..., gt=0, description="流体温度 K")
    relief_flow_kg_s: float = Field(..., gt=0, description="泄放量 W（kg/s）")
    compressibility_z: float = Field(
        ..., gt=0, le=1.5, description="可压缩系数 z（理想气体 ≈ 1.0）"
    )
    molecular_weight_kg_kmol: float = Field(..., gt=0, description="分子量 MW（kg/kmol）")
    pipe_diameter_m: float = Field(..., gt=0, description="上游管径 D（m）")
    specific_heat_ratio: float = Field(
        ..., gt=1.0, description="比热比 k = Cp/Cv（γ）"
    )
    specific_gravity: float = Field(..., gt=0, description="比重（相对空气）")
    discharge_coefficient: float = Field(
        default=0.83932, gt=0, le=1.0, description="流量系数 Cd（XLS REF-PR-023 默认 0.83932）"
    )
    initial_d_m: float = Field(default=0.015, gt=0, description="d 迭代初值（默认 15 mm）")
    tol: float = Field(default=1e-6, gt=0, le=1e-2, description="收敛判据（相对 W）")
    max_iter: int = Field(default=50, ge=1, le=200, description="Newton/bisection 最大迭代")
    imperial_units: bool = Field(
        default=False, description="是否返回英制单位（目前保留字段，service 未输出）"
    )
    safety_margin_pct: float = Field(
        default=0.0, ge=0, description="安全裕量（%，设计流量=W×(1+margin/100)）"
    )
    target_mass_flow_kg_s: float | None = Field(
        default=None, gt=0, description="目标容量/目标质量流量（kg/s）；与安全裕量互斥"
    )


class DrainOrificeFamilySolution(BaseModel):
    """单一 Ftp family 的 sizing 解。"""

    model_config = ConfigDict(protected_namespaces=())

    ftp_family: str = Field(..., description="Ftp 公式族（GBT308 / ISO5167）")
    orifice_diameter_m: float = Field(..., description="求解得到的孔径 d（m）")
    orifice_area_m2: float = Field(..., description="孔径截面积 A（m²）")
    beta_ratio: float = Field(..., description="直径比 β = d/D")
    ftp_factor: float = Field(..., description="Ftp 修正系数")
    y_cr_sqrt: float = Field(..., description="Y_cr^0.5")
    critical_pressure_ratio: float = Field(..., description="临界压力比 r_c")
    actual_pressure_ratio: float = Field(..., description="实际压力比 P₂/P₁")
    is_choked: bool = Field(..., description="是否阻塞流")
    iterations: int = Field(..., description="实际迭代次数")
    converged: bool = Field(..., description="是否收敛")
    residual_kg_s: float = Field(..., description="残差 |m_max - W_design|（kg/s）")
    formula_ref: dict[str, str] = Field(..., description="公式溯源 dict")


class DrainOrificeSizeResponse(BaseModel):
    """排污孔板 sizing 响应（POST /api/v1/restriction/drain-orifice/size 200）。

    字段对齐 service 层 DrainOrificeSizeResult（frozen dataclass）。
    顶层字段为 GBT308 兼容结果；``results_by_family`` 同时返回两族解。
    """

    model_config = ConfigDict(protected_namespaces=())

    orifice_diameter_m: float = Field(..., description="求解得到的孔径 d（m）")
    orifice_area_m2: float = Field(..., description="孔径截面积 A（m²）")
    beta_ratio: float = Field(..., description="直径比 β = d/D")
    ftp_factor: float = Field(..., description="Ftp 修正系数（顶层默认 GBT308）")
    y_cr_sqrt: float = Field(..., description="Y_cr^0.5（Ruling 12 一致）")
    critical_pressure_ratio: float = Field(..., description="临界压力比 r_c")
    actual_pressure_ratio: float = Field(..., description="实际压力比 P₂/P₁")
    is_choked: bool = Field(..., description="是否阻塞流（sizing 仅适用临界流）")
    iterations: int = Field(..., description="实际迭代次数")
    converged: bool = Field(..., description="是否收敛（未收敛 → 422）")
    residual_kg_s: float = Field(..., description="残差 |m_max - W|（kg/s）")
    formula_ref: dict[str, str] = Field(..., description="公式溯源 dict")
    ftp_family: str = Field(default="GBT308", description="顶层兼容结果所用 Ftp 公式族")
    results_by_family: dict[str, DrainOrificeFamilySolution] = Field(
        default_factory=dict,
        description="同时输出 GBT308 与 ISO5167 两组 sizing 解",
    )
    imperial_conversion: dict[str, float] | None = Field(
        default=None,
        description="英制换算（imperial_units=True 时填充；当前 sizing 未启用）",
    )


class RestrictionCalculateRequest(BaseModel):
    """限制装置计算请求体（POST /api/v1/restriction/calculate）。

    字段对齐 SPEC §3.2.2.1~4 孔板/文丘里/喷嘴/多级降压 + §3.2.2.6 schema +
    P6-2 S-01 闪蒸校核输入。

    严格模式：未知字段 → 422 ValidationError（不静默吞）。
    """

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    # 上下文（5 字段）
    project_id: uuid.UUID = Field(..., description="项目 ID")
    workspace_id: uuid.UUID = Field(..., description="工作区 ID")
    tag_number: str | None = Field(
        None,
        description="设备位号（RES- 前缀在 outlet.properties.device 补；缺省自动生成 8 hex）",
    )
    design_stage: Literal["BASIC", "DETAIL"] = Field(
        "BASIC", description="设计阶段 BASIC（基础设计）/ DETAIL（详细设计）"
    )
    standard_profile_code: str = Field(
        "ISO-5167",
        description="执行标准 profile code（ISO 5167 系列；默认 ISO-5167）",
    )

    # 装置类型 + 流体相态（2 字段）
    device_type: Literal["ORIFICE", "VENTURI", "NOZZLE", "MULTI_STAGE"] = Field(
        ...,
        description=(
            "限制装置类型：ORIFICE 孔板 / VENTURI 文丘里 / "
            "NOZZLE 喷嘴 / MULTI_STAGE 多级降压"
        ),
    )
    fluid_phase: Literal["LIQUID", "GAS"] = Field(
        "LIQUID", description="流体相态：LIQUID 液体 / GAS 气体"
    )

    # 工况（6 字段，必填核心六件套）
    D_pipe_m: float = Field(..., description="管道内径 m")
    d_solved_m: float = Field(..., description="孔径 m（求解后）")
    Re_D: float = Field(..., description="管道雷诺数")
    P1_pa: float = Field(..., description="上游绝压 Pa")
    dP_pa: float = Field(..., description="压差 Pa")
    rho1: float = Field(..., description="上游密度 kg/m³")

    # 可选修正（2 字段）
    mu: float | None = Field(None, description="动力粘度 Pa·s（备用，当前未启用）")
    stages: int = Field(1, description="降压级数（仅 MULTI_STAGE 路径生效；其他装置默认 1）")

    # 来源流（1 字段；outlet 链锚点）
    source_stream_id: uuid.UUID = Field(
        ..., description="源流 UUID（outlet.upstream_stream_id 锚点）"
    )

    # P6-2 S-01 闪蒸校核输入（5 字段）
    fluid: str = Field(
        "WATER",
        description=(
            "上游流体名（P6-2 S-01 评审委员会裁决 2026-09-24；"
            "调 P4 flash_service.calc_pure_fluid_bubble_point_pa 用；"
            "支持 WATER / PROPANE / N_BUTANE / ISOPENTANE / N_HEXANE / METHANE / "
            "ETHANE / METHANOL 或 CAS 号）"
        ),
    )
    upstream_T_K: float = Field(
        298.15,
        description="上游温度 K（P6-2 S-01；缺省 25°C 标况）",
    )
    rho_l_kg_m3: float | None = Field(
        None,
        description="液体密度 kg/m³（P6-2 S-01 HEM 模型需要；缺省时 HEM 跳过 G_hem 计算）",
    )
    rho_v_kg_m3: float | None = Field(
        None,
        description="蒸汽密度 kg/m³（P6-2 S-01 HEM 模型需要；缺省时 HEM 跳过 G_hem 计算）",
    )
    x_vapor_outlet: float = Field(
        0.0,
        description=(
            "节流后工况气相分率（0~1；P6-2 S-01 HEM 模型需要；"
            "缺省 0 = 调用 check_flashing 内部估算）"
        ),
    )

    # 批 4b（TODO-026）：PCS-DICT-007-SUP-013 §2.1 数据表子结构（客户端透传容器）
    data_sheet_json: RestrictionDataSheet | None = Field(
        default=None,
        description=(
            "PCS-DICT-007-SUP-013 §2.1 restriction_orifice_datasheet_json（客户端透传）"
        ),
        exclude_if=none_is_absent,
    )


class RestrictionCalculateResponse(BaseModel):
    """限制装置计算响应（POST /api/v1/restriction/calculate 201）。

    回填 RestrictionResult 主键 orifice_id + 关键结果字段 + flash 元数据 +
    outlet stream 锚点。
    """

    model_config = ConfigDict(protected_namespaces=())

    restriction_result_id: uuid.UUID = Field(
        ..., description="RestrictionResult 主键 orifice_id（计算记录 UUID）"
    )
    tag_number: str = Field(..., description="设备位号（RES-{tag_number} 为 outlet device 名）")
    device_type: str = Field(..., description="限制装置类型 ORIFICE/VENTURI/NOZZLE/MULTI_STAGE")
    C_discharge: float = Field(..., description="流出系数（ISO 5167 C）")
    beta_ratio: float = Field(..., description="直径比 d/D")
    epsilon: float | None = Field(None, description="可膨胀性系数（液体 ≈ 1）")
    delta_P_pa: float = Field(..., description="压差 Pa")
    choked: bool = Field(..., description="是否阻塞流")
    flashing: bool = Field(
        False,
        description=(
            "是否闪蒸（P6-2 S-01 评审委员会裁决；"
            "调 flash_service.calc_pure_fluid_bubble_point_pa 求 P_sat 与 P_outlet 对比）"
        ),
    )
    P_sat_pa: float | None = Field(
        None,
        description="上游泡点压力 Pa（P6-2 S-01 flash_service 返回；fluid_unknown/超临界时 None）",
    )
    vapor_fraction_at_outlet: float = Field(
        0.0,
        description="节流后工况气相分率（0~1；P6-2 S-01 HEM 模型需要）",
    )
    model_used: str = Field(
        "ISO_5167",
        description=(
            "调用的物理模型（P6-2 S-01）；"
            "ISO_5167 = 单相走 ISO 5167；HEM = 闪蒸工况走 API STD 520 Annex C"
        ),
    )
    stages: int | None = Field(None, description="多级时级数（仅 MULTI_STAGE）")
    standard_profile_code: str = Field(..., description="执行标准 profile code（ISO 5167 系列）")
    record_hash: str = Field(..., description="16 hex 数值规范化哈希（SHA-256 截断）")
    outlet_stream_id: uuid.UUID = Field(..., description="出口流 UUID（RESTRICTION_CALCULATED）")


__all__ = [
    "RestrictionCalculateRequest",
    "RestrictionCalculateResponse",
    # OPEN-P6-6A-7 / SPEC §3.7.2 drain orifice sizing（inverse problem）
    "DrainOrificeSizeRequest",
    "DrainOrificeSizeResponse",
]