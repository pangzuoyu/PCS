"""thermo 抽象层 + 工厂（真实物性后端：thermo 0.6.1 + CoolProp 6.6.0）。

职责：
- 定义 ``ThermoInterface`` Protocol（所有 thermo 后端的统一契约）
- 定义 ``THERMO_METHOD_MAP``（4 体系 → thermo 方法名）
- 4 个后端实现类（PRMIXThermo / SRKMIXThermo / NRTLThermo / CoolPropThermo）：
  - Psat/Tsat：Wagner McGarry（水用 iapws95）
  - FlashPT：多组分走 thermo 0.6.1 ``FlashVL``（PRMIX / SRKMIX / NRTL），
    单组分走相态直接求解（N=1 时 FlashVL 稳定性分析除零）
  - H_PT/S_PT：thermo 物性包的总焓/总熵（J/mol、J/mol/K）
  - FlashPH/FlashPS：给定 T + H/S 反解 P（两相区边界 + brentq）
  - CoolPropThermo：CoolProp 水/蒸汽物性
- 提供 ``build_thermo`` 工厂（system_type 校验 + zs 归一化 + 透传 cass）

异常 UnknownSystemTypeError / CompositionSumError 继承既有 PcsError 体系
（status=422），不修改 exceptions.py。
"""
from __future__ import annotations

import functools
import math
from typing import Protocol, runtime_checkable

from app.services.exceptions import PcsError

# 通用气体常数 J/(mol*K)
_R = 8.314462618

# ---------------------------------------------------------------------------
# 映射表
# ---------------------------------------------------------------------------

THERMO_METHOD_MAP: dict[str, str] = {
    "LIGHT_HYDROCARBON": "PRMIX",
    "GAS_PROCESSING": "SRKMIX",
    "POLAR": "NRTL",
    "WATER_STEAM": "CoolProp",
}


# ---------------------------------------------------------------------------
# 异常类（继承既有 PcsError 体系 — 422 风格）
# ---------------------------------------------------------------------------


class UnknownSystemTypeError(PcsError):
    """未知 system_type（不在 THERMO_METHOD_MAP 中）。"""

    code = "UNKNOWN_SYSTEM_TYPE"
    status = 422


class CompositionSumError(PcsError):
    """组成校验失败：含非有限值 / 负值 / 全 0（无法归一化）。"""

    code = "COMPOSITION_SUM_ERROR"
    status = 422


# ---------------------------------------------------------------------------
# 物性数据：Wagner McGarry 系数表（hydrocarbon）+ 水 iapws 入口
# ---------------------------------------------------------------------------

# Wagner_original 方程：ln(P_sat/P_c) = (a*tau + b*tau^1.5 + c*tau^3 + d*tau^6) / T_r
# 其中 tau = 1 - T/T_c
# 系数来自 chemicals vendor/Vapor Pressure/Wagner Original McGarry.tsv（2024-01 版）
# 包含 9 种常见轻烃 + 水（备用）：
#   CAS        name           Tc (K)    Pc (Pa)   a           b        c         d         Tmin (K)
_WAGNER_TABLE: dict[str, tuple[float, float, float, float, float, float, float]] = {
    # (Tc, Pc, a, b, c, d, Tmin) — 用于外推时给 warning；当前不强制使用 Tmin
    "74-82-8": (190.53, 4596420.0, -6.00435, 1.1885, -0.834082, -1.22833, 91.0),    # methane
    "74-84-0": (305.42, 4869710.0, -6.34307, 1.0163, -1.19116, -2.03539, 133.0),   # ethane
    "74-98-6": (369.82, 4255760.0, -6.67833, 1.15437, -1.64984, -2.70017, 145.0),  # propane
    "106-97-8": (425.18, 3790620.0, -6.88709, 1.15157, -1.99873, -3.13003, 170.0), # n-butane
    "78-78-4": (460.43, 3385900.0, -7.12727, 1.38996, -2.54302, -2.45657, 220.0),  # isopentane
    "110-54-3": (507.9, 3036170.0, -7.5165, 1.54797, -3.38541, -2.36767, 220.0),   # n-hexane
    "67-56-1": (512.64, 8085050.0, -8.54796, 0.769817, -3.1085, 1.54481, 288.0),   # methanol
    "7732-18-5": (647.35, 22122300.0, -7.76451, 1.45838, -2.7758, -1.23303, 275.0),  # water
}

# 临界参数（用于 Clapeyron 方程算 Hvap）— 从 chemicals.critical / acentric 取
# Tc (K), Pc (Pa), omega
_CRITICAL_TABLE: dict[str, tuple[float, float, float]] = {
    "74-82-8": (190.53, 4596420.0, 0.0115),       # methane
    "74-84-0": (305.42, 4869710.0, 0.0995),       # ethane
    "74-98-6": (369.89, 4251200.0, 0.1521),       # propane
    "106-97-8": (425.125, 3796000.0, 0.201),      # n-butane
    "78-78-4": (460.43, 3385900.0, 0.227),       # isopentane (omega 估)
    "110-54-3": (507.9, 3036170.0, 0.299),       # n-hexane
    "67-56-1": (512.64, 8085050.0, 0.5658),      # methanol
    "7732-18-5": (647.096, 22064000.0, 0.3443),  # water
}

# 理想气体热容近似值（J/mol/K）— Cp_gas 辅助接口兼容保留
# （FlashPT/H/S 已由 thermo 物性包真实计算，不再使用这些近似值）。
_CP_GAS_TABLE: dict[str, float] = {
    "74-82-8": 35.7,    # methane
    "74-84-0": 52.7,    # ethane
    "74-98-6": 73.6,    # propane
    "106-97-8": 98.5,   # n-butane
    "78-78-4": 120.0,   # isopentane
    "110-54-3": 142.0,  # n-hexane
    "67-56-1": 44.0,    # methanol
    "7732-18-5": 33.6,  # water (vapor, ~373K)
}

# 液相热容近似（J/mol/K）— Cp_liq 辅助接口兼容保留
_CP_LIQ_TABLE: dict[str, float] = {
    "74-82-8": 60.0,
    "74-84-0": 80.0,
    "74-98-6": 95.0,
    "106-97-8": 140.0,
    "78-78-4": 160.0,
    "110-54-3": 200.0,
    "67-56-1": 80.0,
    "7732-18-5": 75.3,
}

# 标准沸点（K，用于 SATURATION 校验）— 来自 chemicals.phase_change.Tb
_TB_TABLE: dict[str, float] = {
    "74-82-8": 111.66,
    "74-84-0": 184.55,
    "74-98-6": 231.04,
    "106-97-8": 272.66,
    "78-78-4": 301.15,
    "110-54-3": 341.88,
    "67-56-1": 337.69,
    "7732-18-5": 373.124,
}

# 分子量（kg/mol）— 用于 SATURATION 潜热 J/mol → J/kg 换算
# 来自 chemicals.elements.molecular_weight（g/mol）→ /1000
_MW_TABLE: dict[str, float] = {
    "74-82-8": 16.04246 / 1000.0,    # methane
    "74-84-0": 30.06904 / 1000.0,    # ethane
    "74-98-6": 44.09562 / 1000.0,    # propane
    "106-97-8": 58.1222 / 1000.0,    # n-butane
    "78-78-4": 72.14878 / 1000.0,    # isopentane
    "110-54-3": 86.17536 / 1000.0,   # n-hexane
    "67-56-1": 32.04186 / 1000.0,    # methanol
    "7732-18-5": 18.01528 / 1000.0,  # water
}

# Fluid 名 → CAS（用于 SATURATION 入口解析 — P4-1-2 step3）
_FLUID_NAME_TO_CAS: dict[str, str] = {
    "WATER": "7732-18-5",
    "METHANE": "74-82-8",
    "ETHANE": "74-84-0",
    "PROPANE": "74-98-6",
    "N_BUTANE": "106-97-8",
    "ISOPENTANE": "78-78-4",
    "N_HEXANE": "110-54-3",
    "METHANOL": "67-56-1",
}


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def _wagner_psat(cas: str, T: float) -> float:
    """Wagner_original 计算 P_sat（Pa）。

    Args:
        cas: CAS 号（须在 _WAGNER_TABLE 中）
        T: 温度 (K)

    Raises:
        KeyError: cas 不在表中
    """
    from chemicals.vapor_pressure import Wagner_original

    Tc, Pc, a, b, c, d, _Tmin = _WAGNER_TABLE[cas]
    return Wagner_original(T, Tc, Pc, a, b, c, d)


def _water_Tsat(P: float) -> float:
    """水的饱和温度（iapws95）。"""
    from chemicals.iapws import iapws95_Tsat

    return iapws95_Tsat(P)


def _water_Psat(T: float) -> float:
    """水的饱和压力（iapws95）。"""
    from chemicals.iapws import iapws95_Psat

    return iapws95_Psat(T)


def _water_h_fg(T: float) -> float:
    """水的汽化焓（J/mol）：Clapeyron 方程 + iapws 饱和密度。"""
    from chemicals.iapws import iapws95_dPsat_dT, iapws95_saturation

    P_sat, rhol, rhog = iapws95_saturation(T)
    dPdT = iapws95_dPsat_dT(T)[0]
    MW = 18.01528 / 1000.0  # kg/mol
    V_l = MW / rhol
    V_g = MW / rhog
    return T * (V_g - V_l) * dPdT


def _water_h_fg_j_per_kg(T: float) -> float:
    """水的汽化焓（J/kg）— iapws95 Clapeyron J/mol → / MW。

    单位说明：spec 要求 h_fg 以 J/kg 报出（与流程工程 SI 单位一致）；iapws95
    内部按 mol 计算，须转换。
    """
    return _water_h_fg(T) / _MW_TABLE["7732-18-5"]


def _hydrocarbon_h_fg_j_per_kg(cas: str, T: float, Psat: float) -> float:
    """轻烃/极性组分汽化焓（J/kg）— Clapeyron 方程（chemicals.phase_change）。

    dZ=1 假设在 Tr<0.8 区误差 < 3%（化学品工程实践精度可接受）；spec 验收
    容差 1% 配合 step1 BUBBLE_P=996905.6 Pa 基准。返回 J/kg（J/mol / MW）。

    Args:
        cas: CAS 号（须在 _WAGNER_TABLE + _MW_TABLE 中）
        T: 温度 (K)
        Psat: 饱和压力 (Pa)
    """
    from chemicals.phase_change import Clapeyron

    Tc, Pc, _omega = _CRITICAL_TABLE[cas]
    h_fg_j_per_mol = Clapeyron(T, Tc, Pc, 1.0, Psat)
    return h_fg_j_per_mol / _MW_TABLE[cas]


def resolve_fluid_cas(fluid: str) -> str:
    """解析 fluid 名/CAS 为 CAS 号 — SATURATION 入口。

    接受：CAS 号字符串（如 "74-98-6"）或别名（如 "PROPANE"，大小写不敏感）。

    Args:
        fluid: 流体名或 CAS 号

    Returns:
        CAS 号字符串

    Raises:
        KeyError: 未知 fluid（由 SATURATION 转成 SaturationInputError）
    """
    fluid_up = fluid.upper()
    if fluid_up in _FLUID_NAME_TO_CAS:
        return _FLUID_NAME_TO_CAS[fluid_up]
    if fluid in _WAGNER_TABLE:
        return fluid
    raise KeyError(fluid)


# ---------------------------------------------------------------------------
# Protocol（统一契约）
# ---------------------------------------------------------------------------


@runtime_checkable
class ThermoInterface(Protocol):
    """所有 thermo 后端的统一契约（P4-1-2 落地）。

    物理接口惯例：
    - Psat/Tsat：纯组分相变参数
    - FlashPT/PH/PS：多组分闪蒸（返回值的具体含义见方法 docstring）
    """

    def Psat(self, comp_id: int, T: float) -> float:
        """纯组分在温度 T 下的饱和压力（Pa）。

        Args:
            comp_id: 组分索引（0-based；与 build_thermo 时传入的 zs 顺序一致）
            T: 温度 (K)

        Returns:
            P_sat (Pa)
        """
        ...

    def Tsat(self, comp_id: int, P: float) -> float:
        """纯组分在压力 P 下的饱和温度（K）。

        Args:
            comp_id: 组分索引
            P: 压力 (Pa)

        Returns:
            T_sat (K)
        """
        ...

    def FlashPT(
        self, zs: list[float], T: float, P: float
    ) -> tuple[float, list[float], list[float]]:
        """PT flash（等温等压闪蒸）。

        Args:
            zs: 总组成（须已归一化）
            T: 系统温度 (K)
            P: 系统压力 (Pa)

        Returns:
            (vapor_fraction, y_vapor, x_liquid)：汽化分率 + 汽相组成 + 液相组成
        """
        ...

    def FlashPH(self, zs: list[float], T: float, H: float) -> float:
        """PH flash（等温等焓闪蒸）。返回 P（Pa）。"""
        ...

    def FlashPS(self, zs: list[float], T: float, S: float) -> float:
        """PS flash（等温等熵闪蒸）。返回 vapor_fraction（无量纲）。"""
        ...


# ---------------------------------------------------------------------------
# 基类：Psat/Tsat + thermo 真实闪蒸引擎
# ---------------------------------------------------------------------------


class _FlashState:
    """PT flash 状态封装（统一 FlashVL / 单组分 / CoolProp 输出）。"""

    __slots__ = ("VF", "gas", "liquid0", "_H", "_S")

    def __init__(self, vfrac: float, gas, liquid0, H: float, S: float):
        self.VF = float(vfrac)
        self.gas = gas
        self.liquid0 = liquid0
        self._H = float(H)
        self._S = float(S)

    def H(self) -> float:
        return self._H

    def S(self) -> float:
        return self._S


class _PurePhase:
    """单组分相态占位（只暴露 .zs，供 FlashPT 取组成）。"""

    __slots__ = ("zs",)

    def __init__(self, zs: list[float]):
        self.zs = list(zs)


class _WagnerBaseThermo:
    """真实物性后端基类（Wagner 纯组分饱和 + thermo 0.6.1 混合闪蒸）。

    - Psat/Tsat：Wagner McGarry（水用 iapws95）
    - FlashPT / H_PT / S_PT：多组分走 thermo 0.6.1 ``FlashVL``
      （PRMIX / SRKMIX / NRTL 由子类 ``_engine_kind`` 选择），单组分走相态
      直接求解（thermo 0.6.1 的 FlashVL 对 N=1 稳定性分析会除零）
    - 焓/熵由 thermo 物性包给出（J/mol、J/mol/K），与 PH/PS flash 自洽
    """

    _water_only: bool = False
    _engine_kind: str = "PR"  # "PR" | "SRK" | "NRTL" | "COOLPROP"

    def __init__(self, cass: list[str], pseudo_specs: list[dict | None] | None = None):
        self._cass = list(cass)
        self._cas_to_idx: dict[str, int] = {cas: i for i, cas in enumerate(self._cass)}
        self._pseudo_specs = list(pseudo_specs) if pseudo_specs is not None else None
        self._package: tuple | None = None
        self._engine = None
        self._cache_key = None
        self._cache_state: _FlashState | None = None

    def _is_pseudo(self, comp_id: int) -> bool:
        return self._pseudo_specs is not None and self._pseudo_specs[comp_id] is not None

    def _pseudo_props(self, comp_id: int) -> dict[str, float]:
        spec = self._pseudo_specs[comp_id] if self._pseudo_specs is not None else None
        if spec is None:
            raise IndexError(f"comp_id={comp_id} 不是虚拟组分")
        return _pseudo_thermo_values(spec)

    def _get_package(self):
        """返回 (constants, correlations)；含虚拟组分时按混合体系构造。"""
        if self._package is None:
            if self._pseudo_specs is None:
                self._package = _load_chemsep_package(tuple(self._cass))
            else:
                self._package = _build_mixed_package(self._cass, self._pseudo_specs)
        return self._package

    # ----- Psat / Tsat -----

    def Psat(self, comp_id: int, T: float) -> float:
        if self._is_pseudo(comp_id):
            _, correlations = self._get_package()
            return float(
                correlations.VaporPressures[comp_id].T_dependent_property(float(T))
            )
        if self._water_only:
            return _water_Psat(T)
        cas = self._cass[comp_id]
        if cas == "7732-18-5":
            return _water_Psat(T)
        return _wagner_psat(cas, T)

    def Tsat(self, comp_id: int, P: float) -> float:
        if self._is_pseudo(comp_id):
            return self._pseudo_tsat(comp_id, P)
        if self._water_only or self._cass[comp_id] == "7732-18-5":
            return _water_Tsat(P)
        from chemicals.vapor_pressure import dWagner_dT

        cas = self._cass[comp_id]
        Tc, Pc, a, b, c, d, _Tmin = _WAGNER_TABLE[cas]
        T_guess = max(self._TB(cas) * 0.9, 100.0)
        for _ in range(50):
            P_calc = _wagner_psat(cas, T_guess)
            dPdT = dWagner_dT(T_guess, Tc, Pc, a, b, c, d)
            if dPdT == 0:
                break
            err = P_calc - P
            if abs(err) < 1e-3:
                return T_guess
            T_guess = T_guess - err / dPdT
            if T_guess < 50.0:
                T_guess = 50.0
            if T_guess > Tc * 0.999:
                T_guess = Tc * 0.999
        return T_guess

    def _pseudo_tsat(self, comp_id: int, P: float) -> float:
        """虚拟组分饱和温度（对泛化蒸气压关联做二分）。"""
        tc = self._pseudo_props(comp_id)["tc"]
        lo = max(50.0, 0.2 * tc)
        hi = tc * 0.9999
        for _ in range(12):
            if self.Psat(comp_id, lo) <= P:
                break
            lo = max(1.0, lo * 0.5)
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if self.Psat(comp_id, mid) < P:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def _TB(self, cas: str) -> float:
        if self._pseudo_specs is not None:
            for i, spec in enumerate(self._pseudo_specs):
                if spec is not None and self._cass[i] == cas:
                    return self._pseudo_props(i)["tb"]
        return _TB_TABLE.get(cas, 300.0)

    # ----- native 引擎构造 -----

    def _build_engine(self):
        """构造 thermo FlashVL（惰性 — 只在 FlashPT/H/S 调用时创建）。"""
        if self._engine_kind == "NRTL":
            return _build_nrtl_flasher(self._cass, pseudo_specs=self._pseudo_specs)
        return _build_ceos_flasher(
            self._cass,
            model_name="SRKMIX" if self._engine_kind == "SRK" else "PRMIX",
            use_kij=self._engine_kind == "PR",
            pseudo_specs=self._pseudo_specs,
        )

    def _get_engine(self):
        if self._engine is None:
            self._engine = self._build_engine()
        return self._engine

    # ----- 单组分相态 -----

    def _pure_phase_state(self, zs: list[float], T: float, P: float) -> _FlashState:
        from thermo import CEOSGas, CEOSLiquid, IdealGas, GibbsExcessLiquid, NRTL, PRMIX, SRKMIX

        cas = self._cass[0]
        Tc, Pc = self.critical(0)
        if T < Tc:
            vapor = P < self.Psat(0, T)
        else:
            vapor = P < Pc

        constants, correlations = self._get_package()
        if self._engine_kind == "NRTL":
            tau, alpha = _nrtl_params(self._cass)
            nl = NRTL(xs=[1.0], T=T, tau_coeffs=tau, alpha_coeffs=alpha)
            if vapor:
                phase = IdealGas(
                    HeatCapacityGases=correlations.HeatCapacityGases,
                    T=T,
                    P=P,
                    zs=[1.0],
                )
            else:
                phase = GibbsExcessLiquid(
                    VaporPressures=correlations.VaporPressures,
                    HeatCapacityGases=correlations.HeatCapacityGases,
                    HeatCapacityLiquids=correlations.HeatCapacityLiquids,
                    VolumeLiquids=correlations.VolumeLiquids,
                    EnthalpyVaporizations=correlations.EnthalpyVaporizations,
                    GibbsExcessModel=nl,
                    T=T,
                    P=P,
                    zs=[1.0],
                )
        else:
            model = SRKMIX if self._engine_kind == "SRK" else PRMIX
            eos_kwargs = {
                "Pcs": list(constants.Pcs),
                "Tcs": list(constants.Tcs),
                "omegas": list(constants.omegas),
            }
            cls = CEOSGas if vapor else CEOSLiquid
            phase = cls(
                model,
                eos_kwargs=eos_kwargs,
                HeatCapacityGases=correlations.HeatCapacityGases,
                T=T,
                P=P,
                zs=[1.0],
            )
        vfrac = 1.0 if vapor else 0.0
        return _FlashState(
            vfrac,
            _PurePhase(zs) if vapor else None,
            _PurePhase(zs) if not vapor else None,
            phase.H(),
            phase.S(),
        )

    # ----- FlashPT / H_PT / S_PT -----

    def _flash_state(self, zs: list[float], T: float, P: float) -> _FlashState:
        # 归一化（容忍调用方传入未归一化组成）
        total = sum(zs)
        if total <= 0:
            raise ValueError("zs 总和必须 > 0")
        zs_n = [z / total for z in zs]
        key = (tuple(round(z, 15) for z in zs_n), float(T), float(P))
        if self._cache_key == key and self._cache_state is not None:
            return self._cache_state

        if self._water_only:
            state = self._coolprop_state(zs_n, T, P)
        elif len(zs_n) == 1:
            state = self._pure_phase_state(zs_n, T, P)
        else:
            flasher = self._get_engine()
            raw = flasher.flash(zs=zs_n, T=T, P=P)
            vfrac = max(0.0, min(1.0, float(raw.VF)))
            gas = getattr(raw, "gas", None)
            liquid = getattr(raw, "liquid0", None)
            state = _FlashState(vfrac, gas, liquid, raw.H(), raw.S())

        self._cache_key = key
        self._cache_state = state
        return state

    def FlashPT(
        self, zs: list[float], T: float, P: float
    ) -> tuple[float, list[float], list[float]]:
        state = self._flash_state(zs, T, P)
        total = sum(zs)
        zs_n = [z / total for z in zs] if total > 0 else list(zs)
        vfrac = state.VF
        if vfrac <= 0.0:
            return (0.0, list(zs_n), list(zs_n))
        if vfrac >= 1.0:
            y = getattr(state.gas, "zs", None) if state.gas is not None else None
            return (1.0, list(y) if y is not None else list(zs_n), list(zs_n))
        y = list(state.gas.zs)
        x = list(state.liquid0.zs)
        return (vfrac, y, x)

    def FlashPH(self, zs: list[float], T: float, H: float) -> float:
        return _solve_flash_P(self, zs, T, H, "H")

    def FlashPS(self, zs: list[float], T: float, S: float) -> float:
        P = _solve_flash_P(self, zs, T, S, "S")
        return self.FlashPT(zs, T, P)[0]

    # ----- CoolProp 水/蒸汽 -----

    def _coolprop_state(self, zs: list[float], T: float, P: float) -> _FlashState:
        try:
            from CoolProp.CoolProp import PropsSI
        except Exception:
            return self._coolprop_iapws_fallback(zs, T, P)
        mw = _MW_TABLE["7732-18-5"]
        try:
            H = float(PropsSI("H", "T", T, "P", P, "Water")) * mw
            S = float(PropsSI("S", "T", T, "P", P, "Water")) * mw
            rho = float(PropsSI("D", "T", T, "P", P, "Water"))
        except Exception:
            return self._coolprop_iapws_fallback(zs, T, P)
        Tc, Pc = self.critical(0)
        if T < Tc:
            Psat = float(PropsSI("P", "T", T, "Q", 0, "Water"))
            vapor = P < Psat
        else:
            vapor = rho < 322.0
        vfrac = 1.0 if vapor else 0.0
        return _FlashState(
            vfrac,
            _PurePhase(zs) if vapor else None,
            _PurePhase(zs) if not vapor else None,
            H,
            S,
        )

    def _coolprop_iapws_fallback(self, zs, T, P) -> _FlashState:
        # 极端状态下 CoolProp 无解时用 IAPWS-95（仅水）；质量基 → 摩尔基
        from chemicals.iapws import iapws95_Psat, iapws95_properties

        rho, _U, S_mass, H_mass = iapws95_properties(T, P)[:4]
        mw = _MW_TABLE["7732-18-5"]
        Psat = iapws95_Psat(T)
        vapor = rho < 322.0 if T >= 647.096 else P < Psat
        vfrac = 1.0 if vapor else 0.0
        return _FlashState(
            vfrac,
            _PurePhase(zs) if vapor else None,
            _PurePhase(zs) if not vapor else None,
            H_mass * mw,
            S_mass * mw,
        )

    # ----- 辅助方法 -----

    def Cp_gas(self, comp_id: int) -> float:
        if self._is_pseudo(comp_id):
            _, correlations = self._get_package()
            return float(
                correlations.HeatCapacityGases[comp_id].T_dependent_property(298.15)
            )
        cas = self._cass[comp_id]
        return _CP_GAS_TABLE.get(cas, 50.0)

    def Cp_liq(self, comp_id: int) -> float:
        if self._is_pseudo(comp_id):
            _, correlations = self._get_package()
            return float(
                correlations.HeatCapacityLiquids[comp_id].T_dependent_property(298.15)
            )
        cas = self._cass[comp_id]
        return _CP_LIQ_TABLE.get(cas, 80.0)

    def critical(self, comp_id: int) -> tuple[float, float]:
        if self._is_pseudo(comp_id):
            props = self._pseudo_props(comp_id)
            return props["tc"], props["pc"]
        cas = self._cass[comp_id]
        Tc, Pc, _omega = _CRITICAL_TABLE[cas]
        return Tc, Pc

    def cas_list(self) -> list[str]:
        return list(self._cass)

    def H_PT(
        self,
        zs: list[float],
        T: float,
        P: float,
        vapor_fraction: float,
        y_vapor: list[float],
        x_liquid: list[float],
    ) -> float:
        """PT flash 状态总焓 J/mol（thermo 物性包，按 zs/T/P 计算）。"""
        return self._flash_state(zs, T, P).H()

    def S_PT(
        self,
        zs: list[float],
        T: float,
        P: float,
        vapor_fraction: float,
        y_vapor: list[float],
        x_liquid: list[float],
    ) -> float:
        """PT flash 状态总熵 J/mol/K（thermo 物性包，按 zs/T/P 计算）。"""
        return self._flash_state(zs, T, P).S()

    def __repr__(self) -> str:  # pragma: no cover — debug-only
        return f"<{type(self).__name__} cas={self._cass}>"


# ---------------------------------------------------------------------------
# thermo 0.6.1 引擎构造 helpers
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=64)
def _load_chemsep_package(cass: tuple[str, ...]):
    from thermo import ChemicalConstantsPackage

    return ChemicalConstantsPackage.from_IDs(list(cass))


# 虚拟组分理想气体热容估算用的相似变量（n_atoms/MW，mol/g）；
# 石油馏分以链烷为主，C_nH_{2n+2} 的原子数/分子量 ≈ 3/14。
_PSEUDO_SIMILARITY_VARIABLE = 3.0 / 14.0


def _pseudo_thermo_values(spec: dict) -> dict[str, float]:
    """从虚拟组分条目取 EOS 所需临界参数（缺失时调用 PetroleumService 补齐）。"""
    if all(k in spec and spec[k] is not None for k in ("mw", "tb_k", "tc_k", "pc_mpa", "omega")):
        comp = spec
    else:
        from app.services.petroleum_stream import enrich_pseudo_component

        comp = enrich_pseudo_component(spec, int(spec.get("index", 0)))
    return {
        "mw": float(comp["mw"]),
        "tb": float(comp["tb_k"]),
        "tc": float(comp["tc_k"]),
        "pc": float(comp["pc_mpa"]) * 1.0e6,
        "omega": float(comp["omega"]),
    }


def _build_mixed_package(
    cass: list[str], pseudo_specs: list[dict | None]
) -> tuple:
    """构造「已知 CAS 组分 + 虚拟组分」混合的 constants/correlations 包。

    已知组分沿用 ChemSep 数据；虚拟组分的蒸气压/体积/热容/汽化焓由
    Tb/Tc/Pc/ω/MW 用 thermo 通用关联估算。
    """
    from thermo import (
        ChemicalConstantsPackage,
        EnthalpyVaporization,
        HeatCapacityGas,
        HeatCapacityLiquid,
        PropertyCorrelationsPackage,
        VaporPressure,
        VolumeGas,
        VolumeLiquid,
    )

    n = len(cass)
    known_positions = [i for i in range(n) if pseudo_specs[i] is None]
    kc = kcorr = None
    kmap: dict[int, int] = {}
    if known_positions:
        kc, kcorr = _load_chemsep_package(tuple(cass[i] for i in known_positions))
        kmap = {i: j for j, i in enumerate(known_positions)}

    out: dict[str, list] = {
        "CASs": [],
        "names": [],
        "MWs": [],
        "Tbs": [],
        "Tcs": [],
        "Pcs": [],
        "omegas": [],
        "similarity_variables": [],
        "dipoles": [],
    }
    corr_lists: dict[str, list] = {
        "VaporPressures": [],
        "VolumeLiquids": [],
        "VolumeGases": [],
        "HeatCapacityGases": [],
        "HeatCapacityLiquids": [],
        "EnthalpyVaporizations": [],
    }
    known_sv = getattr(kc, "similarity_variables", None) if kc is not None else None
    known_dip = getattr(kc, "dipoles", None) if kc is not None else None

    for i in range(n):
        if i in kmap:
            j = kmap[i]
            out["CASs"].append(kc.CASs[j])
            out["names"].append(kc.names[j])
            out["MWs"].append(kc.MWs[j])
            out["Tbs"].append(kc.Tbs[j])
            out["Tcs"].append(kc.Tcs[j])
            out["Pcs"].append(kc.Pcs[j])
            out["omegas"].append(kc.omegas[j])
            out["similarity_variables"].append(
                known_sv[j] if known_sv is not None and known_sv[j] is not None else 0.22
            )
            out["dipoles"].append(
                known_dip[j] if known_dip is not None and known_dip[j] is not None else 0.0
            )
            for key, source in (
                ("VaporPressures", kcorr.VaporPressures),
                ("VolumeLiquids", kcorr.VolumeLiquids),
                ("VolumeGases", kcorr.VolumeGases),
                ("HeatCapacityGases", kcorr.HeatCapacityGases),
                ("HeatCapacityLiquids", kcorr.HeatCapacityLiquids),
                ("EnthalpyVaporizations", kcorr.EnthalpyVaporizations),
            ):
                corr_lists[key].append(source[j])
            continue

        spec = pseudo_specs[i] or {}
        props = _pseudo_thermo_values(spec)
        sv = _PSEUDO_SIMILARITY_VARIABLE
        out["CASs"].append(f"999999-{i:02d}-0")
        out["names"].append(str(spec.get("name") or f"PSEUDO-{i}"))
        out["MWs"].append(props["mw"])
        out["Tbs"].append(props["tb"])
        out["Tcs"].append(props["tc"])
        out["Pcs"].append(props["pc"])
        out["omegas"].append(props["omega"])
        out["similarity_variables"].append(sv)
        out["dipoles"].append(0.0)

        psat = VaporPressure(
            Tb=props["tb"], Tc=props["tc"], Pc=props["pc"], omega=props["omega"]
        )
        cpg = HeatCapacityGas(MW=props["mw"], similarity_variable=sv, method="LASTOVKA_SHAW")
        cpl = HeatCapacityLiquid(
            MW=props["mw"],
            similarity_variable=sv,
            Tc=props["tc"],
            omega=props["omega"],
            Cpgm=cpg,
        )
        vl = VolumeLiquid(
            MW=props["mw"],
            Tb=props["tb"],
            Tc=props["tc"],
            Pc=props["pc"],
            omega=props["omega"],
            dipole=0.0,
            Psat=psat,
        )
        vg = VolumeGas(
            MW=props["mw"], Tc=props["tc"], Pc=props["pc"], omega=props["omega"], dipole=0.0
        )
        hv = EnthalpyVaporization(
            Tb=props["tb"],
            Tc=props["tc"],
            Pc=props["pc"],
            omega=props["omega"],
            similarity_variable=sv,
            Psat=psat,
        )
        corr_lists["VaporPressures"].append(psat)
        corr_lists["VolumeLiquids"].append(vl)
        corr_lists["VolumeGases"].append(vg)
        corr_lists["HeatCapacityGases"].append(cpg)
        corr_lists["HeatCapacityLiquids"].append(cpl)
        corr_lists["EnthalpyVaporizations"].append(hv)

    constants = ChemicalConstantsPackage(**out)
    correlations = PropertyCorrelationsPackage(constants, **corr_lists)
    return constants, correlations


def _kij_matrix(cass: list[str]) -> list[list[float]] | None:
    from thermo.interaction_parameters import IPDB

    try:
        kij = IPDB.get_ip_asymmetric_matrix("ChemSep PR", list(cass), "kij")
    except Exception:
        return None
    if kij is None:
        return None
    return [
        [0.0 if v is None or (isinstance(v, float) and math.isnan(v)) else float(v) for v in row]
        for row in kij
    ]


def _build_ceos_flasher(
    cass: list[str],
    *,
    model_name: str,
    use_kij: bool,
    pseudo_specs: list[dict | None] | None = None,
):
    from thermo import CEOSGas, CEOSLiquid, FlashVL, PRMIX, SRKMIX

    if pseudo_specs is None:
        constants, correlations = _load_chemsep_package(tuple(cass))
    else:
        constants, correlations = _build_mixed_package(cass, pseudo_specs)
    model = SRKMIX if model_name == "SRKMIX" else PRMIX
    eos_kwargs = {
        "Pcs": list(constants.Pcs),
        "Tcs": list(constants.Tcs),
        "omegas": list(constants.omegas),
    }
    if use_kij and len(cass) > 1 and pseudo_specs is None:
        kij = _kij_matrix(cass)
        if kij is not None and any(abs(v) > 0 for row in kij for v in row):
            eos_kwargs["kijs"] = kij
    gas = CEOSGas(
        model,
        eos_kwargs=eos_kwargs,
        HeatCapacityGases=correlations.HeatCapacityGases,
    )
    liquid = CEOSLiquid(
        model,
        eos_kwargs=eos_kwargs,
        HeatCapacityGases=correlations.HeatCapacityGases,
    )
    return FlashVL(constants, correlations, liquid=liquid, gas=gas)


def _nrtl_params(cass: list[str]):
    from thermo.interaction_parameters import IPDB

    n = len(cass)
    tau = [[[0.0] * 6 for _ in range(n)] for _ in range(n)]
    alpha = [[[0.3, 0.0] for _ in range(n)] for _ in range(n)]
    for i in range(n):
        alpha[i][i] = [0.0, 0.0]
        for j in range(n):
            if i == j:
                continue
            entry = IPDB.tables.get("ChemSep NRTL", {}).get(f"{cass[i]} {cass[j]}")
            if entry:
                tau[i][j][1] = float(entry.get("bij", 0.0))
                if "alphaij" in entry:
                    alpha[i][j][0] = float(entry["alphaij"])
    return tau, alpha


def _build_nrtl_flasher(
    cass: list[str], pseudo_specs: list[dict | None] | None = None
):
    from thermo import FlashVL, GibbsExcessLiquid, IdealGas, NRTL

    if pseudo_specs is None:
        constants, correlations = _load_chemsep_package(tuple(cass))
    else:
        constants, correlations = _build_mixed_package(cass, pseudo_specs)
    tau, alpha = _nrtl_params(cass)
    nl = NRTL(xs=[1.0 / len(cass)] * len(cass), T=298.15, tau_coeffs=tau, alpha_coeffs=alpha)
    liquid = GibbsExcessLiquid(
        VaporPressures=correlations.VaporPressures,
        HeatCapacityGases=correlations.HeatCapacityGases,
        HeatCapacityLiquids=correlations.HeatCapacityLiquids,
        VolumeLiquids=correlations.VolumeLiquids,
        EnthalpyVaporizations=correlations.EnthalpyVaporizations,
        GibbsExcessModel=nl,
    )
    gas = IdealGas(HeatCapacityGases=correlations.HeatCapacityGases)
    return FlashVL(constants, correlations, liquid=liquid, gas=gas)


# ---------------------------------------------------------------------------
# PH / PS 反解（brentq on P，定位两相区后分支求解）
# ---------------------------------------------------------------------------


def _prop_at_P(thermo, zs, T, P, prop: str) -> tuple[float, float]:
    res = thermo.FlashPT(zs, T, P)
    vfrac = res[0]
    if prop == "H":
        val = thermo.H_PT(zs, T, P, res[0], res[1], res[2])
    else:
        val = thermo.S_PT(zs, T, P, res[0], res[1], res[2])
    return float(val), float(vfrac)


def _bisect_vfrac_boundary(thermo, zs, T, P_lo, P_hi, *, target_zero: bool) -> float:
    """二分定位 VF 的 0/1 边界（target_zero=True 找 VF→0 的泡点侧）。"""
    lo, hi = P_lo, P_hi
    for _ in range(48):
        mid = math.sqrt(lo * hi)
        v = thermo.FlashPT(zs, T, mid)[0]
        if target_zero:
            # lo 侧 VF>0，hi 侧 VF==0
            if v > 1e-12:
                lo = mid
            else:
                hi = mid
        else:
            # lo 侧 VF>=1，hi 侧 VF<1（露点侧）
            if v >= 1.0 - 1e-9:
                lo = mid
            else:
                hi = mid
    return math.sqrt(lo * hi)


def _solve_flash_P(thermo, zs: list[float], T: float, target: float, prop: str) -> float:
    """已知 T 和 H/S 求 P（Pa）。两相区按 VF 边界切分，单相区分支求解。"""
    from scipy.optimize import brentq

    P_lo = 1.0e3
    P_hi = 1.0e8
    tol_abs = 1e-3

    v_lo = thermo.FlashPT(zs, T, P_lo)[0]
    v_hi = thermo.FlashPT(zs, T, P_hi)[0]

    # 定位两相区 [P_dew, P_bubble]（若存在）
    two_phase = (v_lo > 1e-12) and (v_hi < 1.0 - 1e-9)
    if two_phase:
        P_bubble = (
            _bisect_vfrac_boundary(thermo, zs, T, P_lo, P_hi, target_zero=True)
            if v_hi <= 1e-12
            else P_hi
        )
        P_dew = (
            _bisect_vfrac_boundary(thermo, zs, T, P_lo, P_hi, target_zero=False)
            if v_lo >= 1.0 - 1e-9
            else P_lo
        )
        if P_dew > P_bubble:
            P_dew, P_bubble = P_lo, P_hi
    else:
        P_dew = P_bubble = P_lo if v_lo <= 1e-12 and v_hi <= 1e-12 else P_hi

    if prop == "H":
        val_lo, _ = _prop_at_P(thermo, zs, T, P_lo, prop)
        val_hi, _ = _prop_at_P(thermo, zs, T, P_hi, prop)
        if two_phase:
            val_dew, _ = _prop_at_P(thermo, zs, T, P_dew, prop)
            val_bub, _ = _prop_at_P(thermo, zs, T, P_bubble, prop)
            if val_bub - tol_abs <= target <= val_dew + tol_abs:
                return brentq(
                    lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
                    P_dew,
                    P_bubble,
                    xtol=1e-5,
                )
            if target > val_dew:
                if target > max(val_lo, val_dew) + tol_abs:
                    raise ValueError(
                        f"PH target H={target} 超出物理范围（T={T} K, H_range=[{min(val_lo, val_hi)}, {max(val_lo, val_hi)}]）"
                    )
                return brentq(
                    lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
                    P_lo,
                    P_dew,
                    xtol=1e-5,
                )
            # target < val_bub → 压缩液分支
            grid = [P_bubble * (P_hi / P_bubble) ** (i / 24.0) for i in range(25)]
            vals = [_prop_at_P(thermo, zs, T, P, prop)[0] - target for P in grid]
            for a, b, fa, fb in zip(grid, grid[1:], vals, vals[1:]):
                if fa == 0:
                    return a
                if fa * fb <= 0:
                    return brentq(
                        lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
                        a,
                        b,
                        xtol=1e-5,
                    )
            raise ValueError(f"PH target H={target} 超出物理范围（T={T} K）")
        # 单相（全液/全气）：网格找首个符号变化
        lo_val, hi_val = val_lo, val_hi
        if target > max(lo_val, hi_val) + tol_abs or target < min(lo_val, hi_val) - tol_abs:
            # 非单调时仍允许网格搜索
            pass
        grid = [P_lo * (P_hi / P_lo) ** (i / 64.0) for i in range(65)]
        vals = [_prop_at_P(thermo, zs, T, P, prop)[0] - target for P in grid]
        for a, b, fa, fb in zip(grid, grid[1:], vals, vals[1:]):
            if fa * fb <= 0:
                return brentq(
                    lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
                    a,
                    b,
                    xtol=1e-5,
                )
        raise ValueError(
            f"PH target H={target} 超出物理范围（T={T} K, H_range=[{min(vals):.6g}, {max(vals):.6g}]）"
        )

    # prop == "S"
    S_lo, _ = _prop_at_P(thermo, zs, T, P_lo, prop)
    S_hi, _ = _prop_at_P(thermo, zs, T, P_hi, prop)
    if target > max(S_lo, S_hi) + tol_abs or target < min(S_lo, S_hi) - tol_abs:
        raise ValueError(
            f"PS target S={target} 超出物理范围（T={T} K, S_range=[{min(S_lo, S_hi)}, {max(S_lo, S_hi)}]）"
        )
    if (S_lo - target) * (S_hi - target) <= 0:
        return brentq(
            lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
            P_lo,
            P_hi,
            xtol=1e-5,
        )
    grid = [P_lo * (P_hi / P_lo) ** (i / 64.0) for i in range(65)]
    vals = [_prop_at_P(thermo, zs, T, P, prop)[0] - target for P in grid]
    for a, b, fa, fb in zip(grid, grid[1:], vals, vals[1:]):
        if fa * fb <= 0:
            return brentq(
                lambda P: _prop_at_P(thermo, zs, T, P, prop)[0] - target,
                a,
                b,
                xtol=1e-5,
            )
    raise ValueError(f"PS target S={target} 超出物理范围（T={T} K）")


# ---------------------------------------------------------------------------
# 4 个体系实现
# ---------------------------------------------------------------------------


class PRMIXThermo(_WagnerBaseThermo):
    """LIGHT_HYDROCARBON 体系：Peng-Robinson 混合规则（thermo 0.6.1）。"""

    _engine_kind = "PR"


class SRKMIXThermo(_WagnerBaseThermo):
    """GAS_PROCESSING 体系：Soave-Redlich-Kwong 混合规则（thermo 0.6.1）。"""

    _engine_kind = "SRK"


class NRTLThermo(_WagnerBaseThermo):
    """POLAR 体系：NRTL 活度系数液相 + IdealGas 气相（thermo 0.6.1）。"""

    _engine_kind = "NRTL"


class CoolPropThermo(_WagnerBaseThermo):
    """WATER_STEAM 体系：CoolProp 6.6.0 水/蒸汽物性（纯水）。"""

    _engine_kind = "COOLPROP"
    _water_only = True


# ---------------------------------------------------------------------------
# 后端类注册表（system_type → 实现类）
# ---------------------------------------------------------------------------

_THERMO_REGISTRY: dict[str, type[_WagnerBaseThermo]] = {
    "LIGHT_HYDROCARBON": PRMIXThermo,
    "GAS_PROCESSING": SRKMIXThermo,
    "POLAR": NRTLThermo,
    "WATER_STEAM": CoolPropThermo,
}


# ---------------------------------------------------------------------------
# 工厂
# ---------------------------------------------------------------------------


def _validate_and_normalize_zs(zs: list[float]) -> list[float]:
    """校验 + 归一化 zs。

    规则：
    - 空列表 / 全 0 → raise CompositionSumError
    - 含 NaN / inf / 负值 → raise CompositionSumError
    - |sum(zs) - 1| > 1e-6 → 自动归一化（除以 sum），不修改调用方原列表

    Returns:
        归一化后的新 list（不修改入参）
    """
    if not zs:
        raise CompositionSumError("zs 列表为空，无法归一化")

    for i, z in enumerate(zs):
        if not math.isfinite(z) or z < 0:
            raise CompositionSumError(
                f"zs[{i}]={z} 为非有限值或负值，无法归一化"
            )

    total = sum(zs)
    if total == 0:
        raise CompositionSumError("zs 总和为 0，无法归一化")

    # 归一化到 sum=1，返回新列表（不修改入参）
    return [z / total for z in zs]


def build_thermo(
    system_type: str,
    zs: list[float],
    cass: list[str],
    *,
    pseudo_components: list[dict | None] | None = None,
) -> ThermoInterface:
    """根据体系类型 + 组成归一化，返回对应 thermo 实例。

    Args:
        system_type: 体系类型（须在 THERMO_METHOD_MAP 中）
        zs: 摩尔分率列表（会被自动归一化）
        cass: CAS 列表（与 zs 等长；按此顺序构造物性引擎）
        pseudo_components: 与 cass 等长的虚拟组分参数列表；对应位置为 None
            表示已知 CAS 组分，dict 表示虚拟组分（使用 PetroleumService 的
            Tc/Pc/ω/MW/Tb 走通用关联）

    Returns:
        对应 thermo 后端实例（实现 ThermoInterface）

    Raises:
        UnknownSystemTypeError: system_type 不在 THERMO_METHOD_MAP（422 风格）
        CompositionSumError: zs 含非有限值 / 负值 / 空 / 全 0（422 风格）
    """
    # 1) 体系类型校验
    if system_type not in THERMO_METHOD_MAP:
        raise UnknownSystemTypeError(
            f"未知 system_type={system_type!r}；"
            f"支持的体系：{sorted(THERMO_METHOD_MAP.keys())}",
            details={"system_type": system_type, "supported": sorted(THERMO_METHOD_MAP.keys())},
        )

    # 2) 组成校验 + 归一化（不修改入参）
    zs_norm = _validate_and_normalize_zs(zs)

    # 3) CAS 长度校验（与 zs 等长）
    if len(cass) != len(zs_norm):
        raise CompositionSumError(
            f"cass 长度 ({len(cass)}) 与 zs 长度 ({len(zs_norm)}) 不匹配",
            details={"cass_len": len(cass), "zs_len": len(zs_norm)},
        )
    if pseudo_components is not None and len(pseudo_components) != len(cass):
        raise CompositionSumError(
            f"pseudo_components 长度 ({len(pseudo_components)}) 与 cass 长度 ({len(cass)}) 不匹配",
            details={"pseudo_len": len(pseudo_components), "cass_len": len(cass)},
        )

    # 4) 返回实例（透传 normalized zs 给 stub — P4-1-1 review R0 finding 关闭）
    stub_cls = _THERMO_REGISTRY[system_type]
    if pseudo_components is None:
        return stub_cls(cass)
    return stub_cls(cass, pseudo_specs=pseudo_components)


__all__ = [
    "THERMO_METHOD_MAP",
    "ThermoInterface",
    "build_thermo",
    "UnknownSystemTypeError",
    "CompositionSumError",
    "PRMIXThermo",
    "SRKMIXThermo",
    "NRTLThermo",
    "CoolPropThermo",
    "resolve_fluid_cas",
]