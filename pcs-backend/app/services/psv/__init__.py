"""P5-3 PSV 安全阀模块。

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md §265-417 实施 6 task：
- P5-3-1 fire_case_service（API 521 7th + GB/T 150.1 2011/2024 双路径）
- P5-3-2 other_cases_service（阀门关闭 + 反应失控 + 热膨胀）
- P5-3-3 relief_aggregator_service（多工况叠加）
- P5-3-4 relief_area_service（API 520 + GB/T 12241 双路径）
- P5-3-5 orifice_service + breathing_valve_service
- P5-3-6 psv_persist + API + outlet_stream

API/GB 计算逻辑完全隔离（SUP-P5-PSV-001 §4.1）：各自独立函数 + 公用入口分发。
"""
from app.services.psv.breathing_valve_service import (
    BreathingValveFormulaRef,
    BreathingValveInput,
    BreathingValveResult,
    BreathingValveSize,
    calc_breathing_valve_api2000,
)
from app.services.psv.fire_case_service import (
    FireCaseFormulaRef,
    FireCaseInput,
    FireCaseResult,
    calc_fire_case,
    calc_fire_case_api521,
    calc_fire_case_gb150_v2011,
    calc_fire_case_gb150_v2024,
    calc_fire_case_hg20570,
)
from app.services.psv.hg20570_cases_service import (
    ClosedValveInput,
    CvFailureInput,
    ExcessiveHeatInput,
    MaxVaporFlowInput,
    PowerFailureInput,
    PsvRuptureDiscRequiredError,
    PsvScenarioApplicabilityError,
    ReactionRunawayInput,
    ScenarioReliefResult,
    TubeRuptureInput,
    calc_closed_valve_case,
    calc_cooling_failure_case,
    calc_cv_failure_case,
    calc_excessive_heat_input_case,
    calc_non_condensable_case,
    calc_power_failure_case,
    calc_reaction_runaway_case,
    calc_tube_rupture_case,
    calc_volatile_ingress_case,
)
from app.services.psv.orifice_service import (
    OrificeFormulaRef,
    OrificeInput,
    OrificeResult,
    OrificeSize,
    select_orifice_api526,
)
from app.services.psv.other_cases_service import (
    OtherCaseFormulaRef,
    ThermalExpansionInput,
    ThermalExpansionResult,
    calc_thermal_expansion_case,
    calc_thermal_expansion_case_api521,
    calc_thermal_expansion_case_hg20570,
)
from app.services.psv.psv_persist import compute_psv_calculate, persist_psv_calculate
from app.services.psv.relief_aggregator_service import (
    ReliefAggregateInput,
    ReliefAggregateResult,
    ReliefCase,
    Scenario,
    calc_relief_aggregate,
)
from app.services.psv.relief_area_service import (
    Phase,
    ReliefAreaFormulaRef,
    ReliefAreaInput,
    ReliefAreaResult,
    TwoPhaseMethod,
    calc_relief_area,
    calc_relief_area_api520_gas,
    calc_relief_area_api520_liquid,
    calc_relief_area_api520_two_phase,
    calc_relief_area_gb12241,
    calc_relief_area_hg20570,
    calc_relieving_pressure_pa,
)
from app.services.psv.two_point_omega import (
    TwoPointOmegaInput,
    TwoPointOmegaInputError,
    TwoPointOmegaResult,
    omega_two_point_area,
)

__all__ = [
    "FireCaseInput",
    "FireCaseResult",
    "FireCaseFormulaRef",
    "calc_fire_case",
    "calc_fire_case_api521",
    "calc_fire_case_gb150_v2011",
    "calc_fire_case_gb150_v2024",
    "calc_fire_case_hg20570",
    "ThermalExpansionInput",
    "ThermalExpansionResult",
    "OtherCaseFormulaRef",
    "calc_thermal_expansion_case",
    "calc_thermal_expansion_case_api521",
    "calc_thermal_expansion_case_hg20570",
    "ScenarioReliefResult",
    "ClosedValveInput",
    "MaxVaporFlowInput",
    "PowerFailureInput",
    "CvFailureInput",
    "ExcessiveHeatInput",
    "TubeRuptureInput",
    "ReactionRunawayInput",
    "PsvRuptureDiscRequiredError",
    "PsvScenarioApplicabilityError",
    "calc_closed_valve_case",
    "calc_cooling_failure_case",
    "calc_non_condensable_case",
    "calc_power_failure_case",
    "calc_cv_failure_case",
    "calc_excessive_heat_input_case",
    "calc_tube_rupture_case",
    "calc_volatile_ingress_case",
    "calc_reaction_runaway_case",
    "Scenario",
    "ReliefCase",
    "ReliefAggregateInput",
    "ReliefAggregateResult",
    "calc_relief_aggregate",
    "Phase",
    "TwoPhaseMethod",
    "ReliefAreaFormulaRef",
    "ReliefAreaInput",
    "ReliefAreaResult",
    "calc_relief_area",
    "calc_relief_area_api520_gas",
    "calc_relief_area_api520_liquid",
    "calc_relief_area_api520_two_phase",
    "calc_relief_area_gb12241",
    "calc_relief_area_hg20570",
    "calc_relieving_pressure_pa",
    "TwoPointOmegaInput",
    "TwoPointOmegaResult",
    "TwoPointOmegaInputError",
    "omega_two_point_area",
    "OrificeSize",
    "OrificeFormulaRef",
    "OrificeInput",
    "OrificeResult",
    "select_orifice_api526",
    "BreathingValveSize",
    "BreathingValveFormulaRef",
    "BreathingValveInput",
    "BreathingValveResult",
    "calc_breathing_valve_api2000",
    "compute_psv_calculate",
    "persist_psv_calculate",
]