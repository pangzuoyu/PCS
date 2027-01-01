import type { ComputeStreamLite } from '../../hooks/useComputeStreams';
import { resolveStreamPhase } from '../../types/stream';

function positive(v: number | null | undefined): number | null {
  if (v == null || !Number.isFinite(v) || v <= 0) return null;
  return v;
}

/** 从物流条目提取换热器单侧计算所需物性（自动按相态取液/气相）。 */
export function streamHeatReadings(s: ComputeStreamLite | undefined): {
  temp_c: number | null;
  mass_flow_kg_s: number | null;
  cp_j_kg_k: number | null;
  rho_kg_m3: number | null;
  mu_pa_s: number | null;
  k_w_m_k: number | null;
} {
  if (!s) {
    return {
      temp_c: null,
      mass_flow_kg_s: null,
      cp_j_kg_k: null,
      rho_kg_m3: null,
      mu_pa_s: null,
      k_w_m_k: null,
    };
  }
  const phase = resolveStreamPhase(s);
  const useVapor =
    phase === 'VAPOR' || (phase === 'MIXED' && (s.vapor_fraction ?? 0) > 0.5);

  const liquidRho =
    positive(s.liquid_density) ??
    (positive(s.specific_gravity) != null ? positive(s.specific_gravity)! * 1000 : null);
  const vaporRho = positive(s.vapor_density);
  const liquidMu =
    positive(s.liquid_viscosity_dynamic) ??
    (positive(s.liquid_viscosity_kinematic) != null && liquidRho != null
      ? positive(s.liquid_viscosity_kinematic)! * liquidRho
      : null);
  const vaporMu = positive(s.vapor_viscosity);
  const liquidCpKj = positive(s.liquid_specific_heat);
  const vaporCpKj = positive(s.vapor_cp);
  const liquidK = positive(s.liquid_thermal_conductivity);
  const vaporK = positive(s.vapor_thermal_cond);

  const cpKj = useVapor
    ? (vaporCpKj ?? liquidCpKj)
    : (liquidCpKj ?? vaporCpKj);
  const rho = useVapor ? (vaporRho ?? liquidRho) : (liquidRho ?? vaporRho);
  const mu = useVapor ? (vaporMu ?? liquidMu) : (liquidMu ?? vaporMu);
  const k = useVapor ? (vaporK ?? liquidK) : (liquidK ?? vaporK);

  const liquidRate = positive(s.liquid_mass_rate);
  const vaporRate = positive(s.vapor_mass_rate);
  const massFlowKgH =
    positive(s.mass_flow) ??
    (liquidRate != null || vaporRate != null
      ? (liquidRate ?? 0) + (vaporRate ?? 0)
      : null);

  return {
    temp_c: s.temp != null && Number.isFinite(s.temp) ? s.temp : null,
    mass_flow_kg_s: massFlowKgH != null ? massFlowKgH / 3600 : null,
    cp_j_kg_k: cpKj != null ? cpKj * 1000 : null,
    rho_kg_m3: rho,
    mu_pa_s: mu,
    k_w_m_k: k,
  };
}
