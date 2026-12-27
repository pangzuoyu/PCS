import { describe, it, expect } from 'vitest';

import { buildPipeSizingRequest } from '../../src/utils/pipeSizing';

describe('pipeSizing — 后端选型请求组装', () => {
  it('按流速选型只传原始表单输入与目标流速', () => {
    const body = buildPipeSizingRequest(
      {
        pipe_class_id: 'pc-1',
        flow_mode: 'SINGLE',
        max_mass_flow_kg_h: 36000,
        normal_mass_flow_kg_h: 30000,
        max_flow_factor: 1.2,
        density_kg_m3: 1000,
        viscosity_cp: 1,
        roughness_mm: 0.046,
        velocity_limit_m_s: 2,
        allowable_dp_per_100m_kpa: 50,
      },
      'proj-1',
      'velocity',
    );
    expect(body).toMatchObject({
      project_id: 'proj-1',
      method: 'velocity',
      pipe_class_id: 'pc-1',
      flow_mode: 'SINGLE',
      max_mass_flow_kg_h: 36000,
      normal_mass_flow_kg_h: 30000,
      max_flow_factor: 1.2,
      density_kg_m3: 1000,
      viscosity_cp: 1,
      roughness_mm: 0.046,
      target_velocity_m_s: 2,
    });
    expect(body).not.toHaveProperty('allowable_dp_per_100m_kpa');
  });

  it('按允许压降选型传两相原始输入与允许压降，不传流速目标', () => {
    const body = buildPipeSizingRequest(
      {
        flow_mode: 'TWO_PHASE',
        gas_mass_flow_kg_h: 1000,
        liquid_mass_flow_kg_h: 20000,
        gas_density_kg_m3: 10,
        liquid_density_kg_m3: 1000,
        homogeneous_density_kg_m3: 500,
        liquid_viscosity_cp: 2,
        allowable_dp_per_100m_kpa: 30,
        velocity_limit_m_s: 2,
      },
      'proj-1',
      'dp',
    );
    expect(body).toMatchObject({
      project_id: 'proj-1',
      method: 'dp',
      flow_mode: 'TWO_PHASE',
      gas_mass_flow_kg_h: 1000,
      liquid_mass_flow_kg_h: 20000,
      gas_density_kg_m3: 10,
      liquid_density_kg_m3: 1000,
      homogeneous_density_kg_m3: 500,
      liquid_viscosity_cp: 2,
      allowable_dp_per_100m_kpa: 30,
    });
    expect(body).not.toHaveProperty('target_velocity_m_s');
  });

  it('目标缺省值仅作为原始目标参数提交，不做计算', () => {
    expect(buildPipeSizingRequest({}, 'p', 'velocity').target_velocity_m_s).toBe(3);
    expect(buildPipeSizingRequest({}, 'p', 'dp').allowable_dp_per_100m_kpa).toBe(50);
  });
});
