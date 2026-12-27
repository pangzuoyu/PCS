/**
 * 管道选管径 API 契约（① 按流速 / ② 按允许压降）。
 *
 * 项目要求前端不暴露选型计算：这里只负责组装原始工艺输入并发给后端
 * `POST /pipe/sizing`，所有流量推导、DN 允许集、壁厚/内径、压降与推荐 DN
 * 均由后端返回。
 */
import type { PipeInput } from '../types/pipe';

export interface PipeSizingCandidate {
  dn: number;
  inner_diameter_mm: number;
  wall_thickness_mm: number | null;
  schedule_label: string | null;
  velocity_m_s: number;
  dp_per_100m_kpa: number;
  reynolds: number;
  friction_factor: number;
}

export interface PipeVelocitySizingResult {
  method: 'velocity';
  required_diameter_mm: number;
  target_velocity_m_s: number;
  allowable_dp_per_100m_kpa: null;
  recommended_dn: number;
  allowed_dns: number[];
  candidate: PipeSizingCandidate;
}

export interface PipeDpSizingResult {
  method: 'dp';
  required_diameter_mm: null;
  target_velocity_m_s: null;
  allowable_dp_per_100m_kpa: number;
  recommended_dn: number;
  allowed_dns: number[];
  candidate: PipeSizingCandidate;
}

export type PipeSizingResult = PipeVelocitySizingResult | PipeDpSizingResult;

export interface PipeSizingRequest {
  project_id: string;
  method: 'velocity' | 'dp';
  pipe_class_id?: string | null;
  flow_mode: string;
  max_mass_flow_kg_h?: number | null;
  normal_mass_flow_kg_h?: number | null;
  max_flow_factor?: number | null;
  density_kg_m3?: number | null;
  viscosity_cp?: number | null;
  viscosity_cst?: number | null;
  roughness_mm?: number | null;
  gas_mass_flow_kg_h?: number | null;
  liquid_mass_flow_kg_h?: number | null;
  gas_density_kg_m3?: number | null;
  liquid_density_kg_m3?: number | null;
  homogeneous_density_kg_m3?: number | null;
  liquid_viscosity_cp?: number | null;
  target_velocity_m_s?: number | null;
  allowable_dp_per_100m_kpa?: number | null;
}

/** 仅收集表单原始输入；不做任何换算或选型计算。 */
export function buildPipeSizingRequest(
  input: Partial<PipeInput>,
  projectId: string,
  method: 'velocity' | 'dp',
): PipeSizingRequest {
  const flowMode = input.flow_mode ?? 'SINGLE';
  const dir = method === 'velocity' ? 'velocity' : 'dp';
  return {
    project_id: projectId,
    method: dir,
    pipe_class_id: input.pipe_class_id ?? null,
    flow_mode: flowMode,
    max_mass_flow_kg_h: input.max_mass_flow_kg_h ?? null,
    normal_mass_flow_kg_h: input.normal_mass_flow_kg_h ?? null,
    max_flow_factor: input.max_flow_factor ?? null,
    density_kg_m3: input.density_kg_m3 ?? null,
    viscosity_cp: input.viscosity_cp ?? null,
    viscosity_cst: input.viscosity_cst ?? null,
    roughness_mm: input.roughness_mm ?? null,
    gas_mass_flow_kg_h: input.gas_mass_flow_kg_h ?? null,
    liquid_mass_flow_kg_h: input.liquid_mass_flow_kg_h ?? null,
    gas_density_kg_m3: input.gas_density_kg_m3 ?? null,
    liquid_density_kg_m3: input.liquid_density_kg_m3 ?? null,
    homogeneous_density_kg_m3: input.homogeneous_density_kg_m3 ?? null,
    liquid_viscosity_cp: input.liquid_viscosity_cp ?? null,
    ...(method === 'velocity'
      ? { target_velocity_m_s: input.velocity_limit_m_s ?? 3 }
      : { allowable_dp_per_100m_kpa: input.allowable_dp_per_100m_kpa ?? 50 }),
  };
}
