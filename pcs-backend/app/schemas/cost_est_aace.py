"""AACE Class 4 全投资估算 + 风险概率分析 Pydantic schema。"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AaceElementAmounts(BaseModel):
    """A 类专业四费用要素金额（货币单位）。"""

    main: float = Field(default=0.0, ge=0, description="主材")
    labor: float = Field(default=0.0, ge=0, description="人工")
    consu: float = Field(default=0.0, ge=0, description="辅材")
    equip: float = Field(default=0.0, ge=0, description="施工设备")


class AaceDirectDisciplineInput(AaceElementAmounts):
    """A 类专业输入（A1~A10）。"""

    code: str = Field(..., min_length=1, max_length=8, description="专业编号（A1~A10）")
    name: str = Field(default="", max_length=100, description="专业名称")


class AaceCostGroupInput(BaseModel):
    """B 间接费 / D 业主费费用组输入。"""

    key: str = Field(..., min_length=1, max_length=32, description="费用组键")
    name: str = Field(default="", max_length=100, description="费用组名称")
    amount: float = Field(default=0.0, ge=0, description="费用组金额")
    risk_factors: list[str] = Field(
        default_factory=list, description="命中风险因子名列表"
    )


class AaceTaxItemInput(BaseModel):
    """C 税金明细项（确定性，无风险因子）。"""

    code: str = Field(default="", max_length=16)
    description: str = Field(default="", max_length=200)
    amount: float = Field(default=0.0, ge=0)


class AaceRiskFactorInput(BaseModel):
    """风险因子三角分布参数（Min/Mode/Max）。"""

    name: str = Field(..., min_length=1, max_length=64)
    description: str = Field(default="", max_length=200)
    min: float = Field(..., gt=0, description="最小值")
    mode: float = Field(..., gt=0, description="众数（通常 1.0）")
    max: float = Field(..., gt=0, description="最大值")

    @model_validator(mode="after")
    def _check_order(self) -> "AaceRiskFactorInput":
        if not (self.min <= self.mode <= self.max):
            raise ValueError("风险因子必须满足 Min ≤ Mode ≤ Max")
        return self


class AaceClass4CalcRequest(BaseModel):
    """AACE Class 4 估算计算输入（不含项目落库字段）。"""

    model_config = ConfigDict(extra="forbid")

    project_name: str = Field(default="", max_length=128)
    currency: str = Field(default="RMB", max_length=10)
    exchange_rate: float = Field(default=7.514, gt=0, description="1 USD 折算主币种")
    direct: list[AaceDirectDisciplineInput] = Field(..., min_length=1)
    indirect: list[AaceCostGroupInput] = Field(default_factory=list)
    tax_items: list[AaceTaxItemInput] = Field(default_factory=list)
    owner_groups: list[AaceCostGroupInput] = Field(default_factory=list)
    risk_factors: list[AaceRiskFactorInput] | None = Field(
        default=None, description="风险因子覆盖列表；缺省用内置默认库"
    )
    monte_carlo_samples: int = Field(default=10000, ge=100, le=100000)
    random_seed: int = Field(default=42)


class AaceClass4CalculateRequest(AaceClass4CalcRequest):
    """POST /cost-est/aace-class4/calculate 请求。"""

    project_id: uuid.UUID = Field(..., description="项目 UUID（项目访问守卫）")


class AaceClass4EstimateCreateRequest(AaceClass4CalcRequest):
    """POST /cost-est/aace-class4/estimates 请求（落库）。"""

    project_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=128, description="估算名称")


# ───────────────────────────── 响应 ─────────────────────────────


class AaceRiskFactorDefault(BaseModel):
    name: str
    min: float
    mode: float
    max: float
    description: str = ""


class AaceDirectDisciplineDefault(BaseModel):
    code: str
    name: str
    risk_factors: dict[str, list[str]]


class AaceGroupDefault(BaseModel):
    key: str
    name: str
    risk_factors: list[str]


class AaceClass4DefaultsResponse(BaseModel):
    currency: str
    exchange_rate: float
    direct_disciplines: list[AaceDirectDisciplineDefault]
    indirect_groups: list[AaceGroupDefault]
    owner_groups: list[AaceGroupDefault]
    risk_factors: list[AaceRiskFactorDefault]


class AaceElementResult(BaseModel):
    element: str
    amount: float
    risk_factors: list[str]
    mode_multiplier: float
    mode_cost: float


class AaceDirectResult(BaseModel):
    code: str
    name: str
    main: float
    labor: float
    consu: float
    equip: float
    total: float
    mode_cost: float
    elements: list[AaceElementResult]


class AaceGroupResult(BaseModel):
    key: str
    name: str
    amount: float
    risk_factors: list[str]
    mode_multiplier: float
    mode_cost: float


class AaceTaxResult(BaseModel):
    code: str
    description: str
    amount: float


class AaceRiskFactorResult(BaseModel):
    name: str
    min: float
    mode: float
    max: float
    description: str = ""


class AaceMonteCarloResult(BaseModel):
    samples: int
    seed: int
    p10: float
    p20: float
    p50: float
    p80: float
    p85: float
    p90: float
    p95: float
    mean: float
    std_dev: float
    coefficient_of_variation: float
    min: float
    max: float


class AaceContingencyRow(BaseModel):
    scheme: str
    confidence: str | None
    total: float
    total_usd: float
    contingency: float
    contingency_usd: float
    ratio: float
    recommended: bool


class AaceCheckResult(BaseModel):
    name: str
    passed: bool
    detail: str


class AaceClass4CalcResponse(BaseModel):
    project_name: str
    currency: str
    exchange_rate: float
    direct_total: float
    indirect_total: float
    tax_total: float
    owner_total: float
    base_total: float
    base_total_usd: float
    mode_total: float
    mode_total_usd: float
    direct: list[AaceDirectResult]
    indirect: list[AaceGroupResult]
    tax: list[AaceTaxResult]
    owner: list[AaceGroupResult]
    risk_factors: list[AaceRiskFactorResult]
    monte_carlo: AaceMonteCarloResult
    contingency: list[AaceContingencyRow]
    checks: list[AaceCheckResult]


class AaceClass4EstimateSummary(BaseModel):
    estimate_id: uuid.UUID
    project_id: uuid.UUID
    name: str
    currency: str
    exchange_rate: float
    base_total: float
    p50_total: float
    p85_total: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AaceClass4EstimateResponse(AaceClass4EstimateSummary):
    input_json: AaceClass4CalcRequest
    result: AaceClass4CalcResponse


class AaceClass4EstimateListResponse(BaseModel):
    items: list[AaceClass4EstimateSummary]


class AaceClass4EstimateDeleteResponse(BaseModel):
    estimate_id: uuid.UUID
    deleted_at: datetime
