import { describe, expect, it } from 'vitest';

import {
  buildPipeStreamPatch,
  detectPipeFlowMode,
} from '../../src/utils/pipeStreamPrefill';

describe('pipeStreamPrefill — 物流相态自动选择与回填', () => {
  it('液相物流 → 单相流并读取密度/粘度/温压/流量', () => {
    const s = {
      stream_id: 's-l',
      sign_status: 'CHECKED',
      phase: 'LIQUID' as const,
      temp: 40,
      press: 1.2,
      mass_flow: 12000,
      liquid_density: 850,
      liquid_viscosity_dynamic: 0.002,
      liquid_surface_tension: 0.03,
    };
    expect(detectPipeFlowMode(s)).toBe('SINGLE');
    expect(buildPipeStreamPatch(s)).toMatchObject({
      stream_id: 's-l',
      flow_mode: 'SINGLE',
      fluid_character: '液体',
      vapour_fraction: 0,
      operating_temperature_c: 40,
      design_temperature_c: 40,
      operating_pressure_bar: 12,
      inlet_pressure_bar: 12,
      normal_mass_flow_kg_h: 12000,
      density_kg_m3: 850,
      viscosity_cp: 2,
      viscosity_cst: 2000 / 850,
    });
  });

  it('气相物流 → 单相流并读取气相密度/粘度与气相分率', () => {
    const s = {
      stream_id: 's-v',
      sign_status: 'CHECKED',
      phase: 'VAPOR' as const,
      temp: 120,
      press: 2,
      mass_flow: 3600,
      vapor_density: 12,
      vapor_viscosity: 0.000015,
    };
    const patch = buildPipeStreamPatch(s);
    expect(patch).toMatchObject({
      flow_mode: 'SINGLE',
      fluid_character: '气体',
      vapour_fraction: 1,
      density_kg_m3: 12,
      viscosity_cst: 1.25,
      operating_pressure_bar: 20,
    });
    expect(patch.viscosity_cp).toBeCloseTo(0.015, 12);
  });

  it('混相物流 → 双相流并读取气液质量流量/密度/粘度/表面张力', () => {
    const s = {
      stream_id: 's-m',
      sign_status: 'CHECKED',
      phase: 'MIXED' as const,
      temp: 80,
      press: 0.5,
      mass_flow: 10000,
      vapor_fraction: 0.25,
      vapor_mass_rate: 2500,
      liquid_mass_rate: 7500,
      vapor_density: 5,
      liquid_density: 900,
      vapor_viscosity: 0.000012,
      liquid_viscosity_dynamic: 0.0008,
      liquid_surface_tension: 0.02,
    };
    expect(detectPipeFlowMode(s)).toBe('TWO_PHASE');
    expect(buildPipeStreamPatch(s)).toMatchObject({
      flow_mode: 'TWO_PHASE',
      fluid_character: '气液两相',
      vapour_fraction: 0.25,
      gas_mass_flow_kg_h: 2500,
      liquid_mass_flow_kg_h: 7500,
      gas_density_kg_m3: 5,
      liquid_density_kg_m3: 900,
      gas_viscosity_cp: 0.012,
      liquid_viscosity_cp: 0.8,
      surface_tension_dyne_cm: 20,
      operating_temperature_c: 80,
      operating_pressure_bar: 5,
      inlet_pressure_bar: 5,
      homogeneous_density_kg_m3: undefined,
    });
  });

  it('phase=NULL 且 vapor_fraction 在 (0,1) → 识别为双相并按分率拆分流量', () => {
    const s = {
      stream_id: 's-f',
      sign_status: 'CHECKED',
      phase: null,
      vapor_fraction: 0.4,
      mass_flow: 1000,
    };
    expect(detectPipeFlowMode(s)).toBe('TWO_PHASE');
    expect(buildPipeStreamPatch(s)).toMatchObject({
      flow_mode: 'TWO_PHASE',
      gas_mass_flow_kg_h: 400,
      liquid_mass_flow_kg_h: 600,
    });
  });

  it('液体运动粘度输入 → 转为 cSt 并反算动力粘度', () => {
    const s = {
      stream_id: 's-k',
      sign_status: 'CHECKED',
      phase: 'LIQUID' as const,
      liquid_density: 800,
      liquid_viscosity_kinematic: 2e-6,
    };
    expect(buildPipeStreamPatch(s)).toMatchObject({
      viscosity_cst: 2,
      viscosity_cp: 1.6,
    });
  });
});
