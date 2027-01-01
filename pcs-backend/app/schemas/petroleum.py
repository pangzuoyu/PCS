"""石油馏分物性估算与虚拟组分切割请求/响应模型。

算法由 ``PetroleumService`` 提供（RD80 / Kesler-Lee / Twu-1985），
端点只做契约封装，纯计算不落库。
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

_REQUEST_CFG = ConfigDict(extra="forbid", allow_inf_nan=False)
_RESPONSE_CFG = ConfigDict(from_attributes=True, extra="ignore")


class PetroleumEstimateRequest(BaseModel):
    """馏分物性估算请求：沸点 + 比重。"""

    model_config = _REQUEST_CFG

    tb_c: float = Field(
        ...,
        description="馏分沸点（常压体积平均沸点）°C，有效范围 (-100, 800)",
    )
    sg: float = Field(..., description="相对密度（水=1），有效范围 (0.5, 1.2)")


class PetroleumEstimateResponse(BaseModel):
    """馏分物性估算响应（RD80 + Kesler-Lee + Twu-1985）。"""

    model_config = _RESPONSE_CFG

    tb_k: float = Field(..., description="沸点 K")
    mw: float = Field(..., description="分子量 g/mol")
    tc_k: float = Field(..., description="临界温度 K")
    pc_mpa: float = Field(..., description="临界压力 MPa")
    omega: float = Field(..., description="偏心因子（无量纲）")
    nu_20c_cst: float = Field(..., description="20°C 运动粘度 cSt")


class PetroleumVaporPressureRequest(BaseModel):
    """Lee-Kesler 蒸气压请求。"""

    model_config = _REQUEST_CFG

    tb_c: float = Field(..., description="馏分沸点 °C")
    sg: float = Field(..., description="相对密度（水=1）")
    t_c: float = Field(..., description="计算温度 °C（要求对比温度 0.3 < Tr < 1.0）")


class PetroleumVaporPressureResponse(BaseModel):
    """Lee-Kesler 蒸气压响应。"""

    model_config = _RESPONSE_CFG

    vapor_pressure_mpa: float = Field(..., description="蒸气压 MPa")


class PetroleumCutRequest(BaseModel):
    """虚拟组分沸程切割请求（默认 25°C 一段）。"""

    model_config = _REQUEST_CFG

    t_start_c: float = Field(..., description="切割起始沸点 °C")
    t_end_c: float = Field(..., description="切割终止沸点 °C（须大于起始沸点）")
    cut_width_c: float = Field(25.0, description="每段切割宽度 °C（> 0，默认 25）")
    sg: float | None = Field(None, description="相对密度（水=1），缺省 0.85")


class PetroleumPseudoComponent(BaseModel):
    """单个虚拟组分（假组分）的沸程与估算物性。"""

    model_config = _RESPONSE_CFG

    index: int = Field(..., description="段序号（从 0 开始）")
    tb_start_c: float = Field(..., description="沸程起点 °C")
    tb_end_c: float = Field(..., description="沸程终点 °C")
    tb_mid_c: float = Field(..., description="沸程中点温度 °C")
    sg: float = Field(..., description="该段相对密度（水=1）")
    tb_k: float = Field(..., description="沸程中点温度 K")
    mw: float = Field(..., description="分子量 g/mol")
    tc_k: float = Field(..., description="临界温度 K")
    pc_mpa: float = Field(..., description="临界压力 MPa")
    omega: float = Field(..., description="偏心因子（无量纲）")
    nu_20c_cst: float = Field(..., description="20°C 运动粘度 cSt")


class PetroleumCutResponse(BaseModel):
    """虚拟组分切割响应。"""

    model_config = _RESPONSE_CFG

    cuts: list[PetroleumPseudoComponent] = Field(..., description="虚拟组分列表")
    count: int = Field(..., description="虚拟组分数")


class PetroleumPseudoComponentInput(BaseModel):
    """用户录入的单个虚拟组分（沸点或沸程 + 相对密度）。"""

    model_config = _REQUEST_CFG

    name: str | None = Field(None, max_length=100, description="虚拟组分名称")
    tb_c: float | None = Field(None, description="代表沸点 °C（与沸程二选一）")
    tb_start_c: float | None = Field(None, description="沸程起点 °C")
    tb_end_c: float | None = Field(None, description="沸程终点 °C")
    sg: float = Field(0.85, description="相对密度（水=1）")
    mole_fraction: float | None = Field(None, ge=0.0, le=1.0, description="摩尔分率")


class PetroleumPseudoComponentEstimate(PetroleumPseudoComponent):
    """已估算的虚拟组分（含名称、沸程与估算物性）。"""

    name: str = Field(..., description="虚拟组分名称")
    composition_key: str | None = Field(None, description="合成组成键 PSEUDO:<name>")
    tb_c: float = Field(..., description="代表沸点 °C")
    mole_fraction: float | None = Field(None, description="摩尔分率")
    properties_source: str | None = Field(None, description="物性来源")


class PetroleumStreamEstimateRequest(BaseModel):
    """指定物流下的虚拟组分物性估算请求。"""

    model_config = _REQUEST_CFG

    components: list[PetroleumPseudoComponentInput] = Field(
        ..., min_length=1, description="虚拟组分列表（至少 1 个）"
    )
    save: bool = Field(True, description="是否把估算结果写回该物流")


class PetroleumStreamCutRequest(BaseModel):
    """指定物流下的沸程切割请求。"""

    model_config = _REQUEST_CFG

    t_start_c: float = Field(..., description="切割起始沸点 °C")
    t_end_c: float = Field(..., description="切割终止沸点 °C")
    cut_width_c: float = Field(25.0, description="每段切割宽度 °C")
    sg: float = Field(0.85, description="相对密度（水=1）")
    save: bool = Field(True, description="是否把切割结果写回该物流")


class PetroleumMixtureProperties(BaseModel):
    """虚拟组分混合物折算的物流标量物性。"""

    model_config = _RESPONSE_CFG

    molecular_weight: float = Field(..., description="混合分子量 g/mol")
    critical_temp_k: float = Field(..., description="混合临界温度 K")
    critical_press_pa: float = Field(..., description="混合临界压力 Pa")
    omega: float = Field(..., description="混合偏心因子")
    nu_20c_cst: float = Field(..., description="20°C 混合运动粘度 cSt")
    specific_gravity: float = Field(..., description="混合相对密度")
    liquid_density: float = Field(..., description="20°C 液相密度 kg/m³")
    liquid_viscosity_kinematic: float = Field(..., description="运动粘度 m²/s")
    liquid_viscosity_dynamic: float = Field(..., description="动力粘度 Pa·s")


class PetroleumStreamEstimateResponse(BaseModel):
    """物流虚拟组分估算/切割/自动解析响应。"""

    model_config = _RESPONSE_CFG

    stream_id: str = Field(..., description="物流 ID")
    components: list[PetroleumPseudoComponentEstimate] = Field(
        ..., description="已估算虚拟组分"
    )
    mixture: PetroleumMixtureProperties = Field(..., description="混合物标量物性")
    saved: bool = Field(..., description="是否已写回物流")
