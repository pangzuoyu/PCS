/**
 * 管道计算：选中物流后，按物流相态自动选择单相/混相，并把可用的物性回填到表单。
 */
import type { ComputeStreamLite } from '../hooks/useComputeStreams';
import { resolveStreamPhase } from '../types/stream';
import type { PipeFlowMode, PipeInput } from '../types/pipe';

type Numeric = number | null | undefined;

function positive(v: Numeric): number | undefined {
  return typeof v === 'number' && Number.isFinite(v) && v > 0 ? v : undefined;
}

function finiteNumber(v: Numeric): number | undefined {
  return typeof v === 'number' && Number.isFinite(v) ? v : undefined;
}

function fraction(v: Numeric): number | undefined {
  const n = finiteNumber(v);
  if (n == null) return undefined;
  return Math.min(1, Math.max(0, n));
}

/** 物流相态 → 管道核算模式：MIXED 走混相，液体/气体走单相。 */
export function detectPipeFlowMode(stream: ComputeStreamLite): PipeFlowMode {
  const phase = resolveStreamPhase(stream);
  if (phase === 'MIXED') return 'TWO_PHASE';
  if (phase === 'LIQUID' || phase === 'VAPOR') return 'SINGLE';
  const vf = fraction(stream.vapor_fraction);
  if (vf != null && vf > 0 && vf < 1) return 'TWO_PHASE';
  if (positive(stream.vapor_mass_rate) != null && positive(stream.liquid_mass_rate) != null) {
    return 'TWO_PHASE';
  }
  return 'SINGLE';
}

/** 从物流性质生成 PipeInput 的自动回填字段（不覆盖几何/管件/设计压力等人工项）。 */
export function buildPipeStreamPatch(stream: ComputeStreamLite): Partial<PipeInput> {
  const phase = resolveStreamPhase(stream);
  const flowMode = detectPipeFlowMode(stream);
  const next: Partial<PipeInput> = {
    stream_id: stream.stream_id,
    flow_mode: flowMode,
  };

  const temp = finiteNumber(stream.temp);
  if (temp != null) {
    next.operating_temperature_c = temp;
    next.design_temperature_c = temp;
  }
  // 物流 press 单位为 MPaG，管道表单使用 bar
  const press = finiteNumber(stream.press);
  const pressBar = press != null ? press * 10 : undefined;
  if (pressBar != null) {
    next.operating_pressure_bar = pressBar;
    next.inlet_pressure_bar = pressBar;
  }
  const massFlow = positive(stream.mass_flow);
  if (massFlow != null) next.normal_mass_flow_kg_h = massFlow;

  if (flowMode === 'TWO_PHASE') {
    fillTwoPhase(stream, next);
  } else {
    fillSinglePhase(stream, phase, next);
  }
  return next;
}

function fillSinglePhase(
  stream: ComputeStreamLite,
  phase: ReturnType<typeof resolveStreamPhase>,
  next: Partial<PipeInput>,
): void {
  const isVapor = phase === 'VAPOR';
  const density =
    positive(isVapor ? stream.vapor_density : stream.liquid_density) ??
    (() => {
      const m = positive(stream.mass_flow);
      const q = positive(stream.actual_vol_flow);
      return m != null && q != null ? m / q : undefined;
    })();
  const dynamicVisc = positive(
    isVapor ? stream.vapor_viscosity : stream.liquid_viscosity_dynamic,
  );
  const kinematicVisc =
    !isVapor && positive(stream.liquid_viscosity_kinematic) != null
      ? stream.liquid_viscosity_kinematic! * 1e6 // m²/s → cSt
      : undefined;

  next.fluid_character = isVapor ? '气体' : '液体';
  next.vapour_fraction = isVapor ? 1 : 0;
  if (density != null) next.density_kg_m3 = density;
  if (dynamicVisc != null) {
    next.viscosity_cp = dynamicVisc * 1000; // Pa·s → cP
    if (density != null) next.viscosity_cst = (dynamicVisc * 1e6) / density;
  }
  if (kinematicVisc != null) {
    next.viscosity_cst = kinematicVisc;
    if (density != null) next.viscosity_cp = (kinematicVisc * density) / 1000;
  }
}

function fillTwoPhase(stream: ComputeStreamLite, next: Partial<PipeInput>): void {
  const total = positive(stream.mass_flow);
  const vf = fraction(stream.vapor_fraction);
  const gasDensity =
    positive(stream.vapor_density) ??
    (() => {
      const m = positive(stream.vapor_mass_rate);
      const q = positive(stream.vapor_actual_m3hr);
      return m != null && q != null ? m / q : undefined;
    })();
  const liquidDensity =
    positive(stream.liquid_density) ??
    (() => {
      const m = positive(stream.liquid_mass_rate);
      const q = positive(stream.liquid_actual_m3hr);
      return m != null && q != null ? m / q : undefined;
    })();
  const gasMass =
    positive(stream.vapor_mass_rate) ??
    (total != null && vf != null ? total * vf : undefined);
  const liquidMass =
    positive(stream.liquid_mass_rate) ??
    (total != null && vf != null ? total * (1 - vf) : undefined);
  const gasVisc = positive(stream.vapor_viscosity);
  const liquidVisc = positive(stream.liquid_viscosity_dynamic);
  const surfaceTension = positive(stream.liquid_surface_tension);

  next.fluid_character = '气液两相';
  if (vf != null) next.vapour_fraction = vf;
  if (gasMass != null) next.gas_mass_flow_kg_h = gasMass;
  if (liquidMass != null) next.liquid_mass_flow_kg_h = liquidMass;
  if (gasDensity != null) next.gas_density_kg_m3 = gasDensity;
  if (liquidDensity != null) next.liquid_density_kg_m3 = liquidDensity;
  if (gasVisc != null) next.gas_viscosity_cp = gasVisc * 1000;
  if (liquidVisc != null) next.liquid_viscosity_cp = liquidVisc * 1000;
  if (surfaceTension != null) next.surface_tension_dyne_cm = surfaceTension * 1000; // N/m → dyne/cm
  // 均相密度由气液流量/密度自动计算，避免沿用上一物流的手填值
  next.homogeneous_density_kg_m3 = undefined;
}
