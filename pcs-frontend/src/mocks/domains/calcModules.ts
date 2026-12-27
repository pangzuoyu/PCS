/**
 * MSW mock —— FLARE / FILTRATION / OPEN_CHANNEL / COST_EST 计算端点。
 *
 * 只算不落库（200）：请求体回显 + 确定性计算字段；保存端点仍由
 * `src/mocks/results.ts` 的 `resultPostHandlers` 处理（201 且有状态）。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';

const CALC_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

async function readBody(request: Request): Promise<Record<string, unknown>> {
  try {
    const body = await request.json();
    return body && typeof body === 'object' ? (body as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

function num(v: unknown, fallback = 0): number {
  return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
}

function str(v: unknown, fallback = ''): string {
  return typeof v === 'string' ? v : fallback;
}

function badRequest(code: string, message: string) {
  return HttpResponse.json(errorEnvelope(code, message), { status: 422 });
}

function flareHeaderResult(body: Record<string, unknown>) {
  const massFlow = num(body.relief_mass_flow_kgs);
  const T = num(body.avg_temperature_k, 300);
  const P = num(body.avg_pressure_pa, 101325);
  const mw = num(body.mw_kg_kmol, 20);
  const k = num(body.specific_heat_ratio, 1.3);
  const targetMach = num(body.target_mach, 0.5);
  const R = 8314;
  const rho = (P * mw) / (R * Math.max(T, 1));
  const soundSpeed = Math.sqrt((k * R * Math.max(T, 1)) / Math.max(mw, 0.001));
  const velocity = targetMach * soundSpeed;
  const area = velocity > 0 ? massFlow / (Math.max(rho, 1e-9) * velocity) : 0;
  const diameter = Math.sqrt((4 * area) / Math.PI);
  return {
    diameter_m: diameter,
    area_m2: area,
    actual_mach: targetMach,
    mass_flux_kgs_m2: area > 0 ? massFlow / area : 0,
    velocity_m_s: velocity,
    sound_speed_m_s: soundSpeed,
    gas_density_kg_m3: rho,
    formula_ref: 'API 521 §5.5',
  };
}

function flareKodResult(body: Record<string, unknown>) {
  const flow = num(body.vapor_mass_flow_kgs);
  const rhoV = Math.max(num(body.vapor_density_kg_m3, 1), 1e-9);
  const rhoL = num(body.liquid_density_kg_m3, 800);
  const kSb = num(body.k_sb_m_s, 0.3);
  const uPerm = kSb * Math.sqrt(Math.max(rhoL - rhoV, 0) / rhoV);
  const area = uPerm > 0 ? flow / (rhoV * uPerm) : 0;
  const diameter = Math.sqrt((4 * area) / Math.PI);
  const uActual = area > 0 ? flow / (rhoV * area) : 0;
  const hSeal = Math.max(
    0,
    (num(body.header_pressure_pa) - num(body.seal_pot_pressure_pa, 101325)) /
      (num(body.water_density_kg_m3, 1000) * num(body.gravity_m_s2, 9.81)),
  );
  const hDesign =
    hSeal * num(body.safety_factor, 1.5) +
    num(body.surge_pressure_pa) /
      (num(body.water_density_kg_m3, 1000) * num(body.gravity_m_s2, 9.81));
  return {
    kod: {
      diameter_m: diameter,
      area_m2: area,
      u_perm_m_s: uPerm,
      u_actual_m_s: uActual,
      limit_ratio: uPerm > 0 ? uActual / uPerm : 0,
      formula_ref: 'API 521 §5.5.2',
    },
    water_seal: {
      h_seal_m: hSeal,
      h_design_m: hDesign,
      delta_pressure_pa: hSeal * num(body.water_density_kg_m3, 1000) * num(body.gravity_m_s2, 9.81),
      formula_ref: 'API 521 §5.5.3',
    },
    formula_ref: 'API 521 KOD + Water Seal',
  };
}

function flareStackResult(body: Record<string, unknown>) {
  const hStack = Math.max(5, num(body.h_min_engineering_m, 10));
  const flameHeight = num(body.flame_height_m, hStack * 0.5);
  const flameCenter = hStack + flameHeight / 2;
  const distance = Math.max(num(body.receptor_distance_m, 100), 1e-6);
  const slant = Math.sqrt(distance * distance + flameCenter * flameCenter);
  const qRadiated = num(body.q_radiated_mw);
  const qW = (qRadiated * 1e6) / (4 * Math.PI * Math.max(slant * slant, 1e-9));
  const qKw = qW / 1000;
  const limit = num(body.bedd_limit_kw_m2, 4.73);
  return {
    stack_height: {
      h_stack_m: hStack,
      h_effective_m: hStack + num(body.flame_height_m, hStack * 0.5),
      buoyancy_rise_m: 0,
      dispersion_factor: 1,
      formula_ref: 'API 521 §5.5.4',
    },
    radiation: {
      q_at_receptor_w_m2: qW,
      q_at_receptor_kw_m2: qKw,
      bedd_compliant: qKw <= limit,
      bedd_limit_kw_m2: limit,
      flame_center_height_m: flameCenter,
      slant_distance_m: slant,
      formula_ref: 'API 521 §5.5.5',
    },
    formula_ref: 'API 521 Stack + BEDD',
  };
}

function flareTipResult(body: Record<string, unknown>) {
  const headerD = Math.max(num(body.header_diameter_m, 0.5), 1e-6);
  const T = num(body.tip_temperature_k, 300);
  const P = num(body.tip_pressure_pa, 101325);
  const mw = num(body.mw_kg_kmol, 20);
  const k = num(body.specific_heat_ratio, 1.3);
  const targetMach = num(body.target_mach, 0.2);
  const R = 8314;
  const rho = (P * mw) / (R * Math.max(T, 1));
  const soundSpeed = Math.sqrt((k * R * Math.max(T, 1)) / Math.max(mw, 0.001));
  const velocity = targetMach * soundSpeed;
  const massFlow = 10;
  const area = velocity > 0 ? massFlow / (Math.max(rho, 1e-9) * velocity) : 0;
  const diameter = Math.max(Math.sqrt((4 * area) / Math.PI), headerD * 0.5);
  return {
    tip_diameter_m: diameter,
    tip_area_m2: (Math.PI * diameter * diameter) / 4,
    tip_velocity_m_s: velocity,
    actual_mach: targetMach,
    sound_speed_m_s: soundSpeed,
    gas_density_kg_m3: rho,
    mass_flux_kgs_m2: area > 0 ? massFlow / area : 0,
    formula_ref: 'API 521 §5.5.6',
  };
}

function filtrationResponse(body: Record<string, unknown>, computeVelocity: boolean) {
  return {
    project_id: body.project_id,
    workspace_id: body.workspace_id,
    tag_number: body.tag_number,
    media_type: body.media_type,
    area: body.area,
    cycle_time: body.cycle_time,
    pressure_drop: body.pressure_drop,
    cake_resistance_alpha: body.cake_resistance_alpha ?? null,
    specific_resistance_r0: body.specific_resistance_r0 ?? null,
    permeability_k: body.permeability_k ?? null,
    porosity_eps: body.porosity_eps ?? null,
    filter_velocity:
      body.filter_velocity ?? (computeVelocity ? 0.001 : null),
  };
}

function openChannelGeometry(body: Record<string, unknown>): {
  area: number;
  perimeter: number;
  radius: number;
  topWidth: number;
} {
  const type = str(body.channel_type, 'RECT');
  const section = (body.cross_section_json ?? {}) as Record<string, unknown>;
  const depth = Math.max(num(body.depth, 0), 0);
  if (type === 'CIRC') {
    const d = Math.max(num(section.diameter, 1), 1e-6);
    const r = d / 2;
    const theta = 2 * Math.acos(Math.max(-1, Math.min(1, 1 - depth / r)));
    const area = (r * r * (theta - Math.sin(theta))) / 2;
    const wetted = r * theta;
    return {
      area,
      perimeter: wetted,
      radius: wetted > 0 ? area / wetted : 0,
      topWidth: 2 * Math.sqrt(Math.max(0, r * r - (r - depth) * (r - depth))),
    };
  }
  const b = Math.max(num(section.bottom_width, 2), 0);
  const m = type === 'TRAP' ? Math.max(num(section.side_slope, 1.5), 0) : 0;
  const area = (b + m * depth) * depth;
  const perimeter = b + 2 * depth * Math.sqrt(1 + m * m);
  return {
    area,
    perimeter,
    radius: perimeter > 0 ? area / perimeter : 0,
    topWidth: b + 2 * m * depth,
  };
}

function openChannelEcho(body: Record<string, unknown>) {
  return {
    project_id: body.project_id,
    workspace_id: body.workspace_id,
    tag_number: body.tag_number,
    channel_type: body.channel_type,
    cross_section_json: body.cross_section_json,
    flow_rate: body.flow_rate,
    depth: body.depth,
    velocity: body.velocity,
    slope: body.slope,
    critical_depth: body.critical_depth ?? null,
    froude_number: body.froude_number ?? null,
    manning_n: body.manning_n ?? null,
    hydraulic_radius: body.hydraulic_radius ?? null,
    jump_type: body.jump_type ?? null,
    conjugate_depth: body.conjugate_depth ?? null,
    energy_loss: body.energy_loss ?? null,
  };
}

function requireFields(
  body: Record<string, unknown>,
  fields: string[],
  code: string,
  message: string,
) {
  for (const field of fields) {
    if (body[field] === undefined || body[field] === null || body[field] === '') {
      return badRequest(code, message);
    }
  }
  return null;
}

export const calcModuleHandlers = [
  // ── FLARE ────────────────────────────────────────────────
  http.post('/api/v1/flare/auto-fill', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    const mk = (key: string, value: unknown, source: string, source_path: string, label: string, unit: string) => ({
      key, value, source, source_path, label, unit, overridable: true,
    });
    const fields: Record<string, unknown> = {
      air_temp_c: mk('air_temp_c', 16, 'BEDD', 'meteorology.temperature', '环境空气温度', '°C'),
      wind_speed_kmh: mk('wind_speed_kmh', 32.2, 'BEDD', 'meteorology.wind', '设计风速', 'km/h'),
      wind_speed_m_s: mk('wind_speed_m_s', 7, 'BEDD', 'meteorology.wind', '设计风速', 'm/s'),
      atmospheric_pressure_kpa: mk('atmospheric_pressure_kpa', 101.3, 'BEDD', 'meteorology.pressure', '大气压', 'kPa'),
      flare_height_m: mk('flare_height_m', 8.266, 'BEDD', 'flare.flare_height', '火炬高度', 'm'),
      tip_pressure_kpa_abs: mk('tip_pressure_kpa_abs', 108, 'BEDD', 'flare.tip_pressure', '火炬头压力', 'kPa(abs)'),
      hvn_mj_sm3: mk('hvn_mj_sm3', 97.51645, 'BEDD', 'flare.net_heating_value', '净热值 HVn', 'MJ/Sm³'),
      lel_vol_pct: mk('lel_vol_pct', 2.1, 'BEDD', 'flare.lel', '爆炸下限 LEL', '%v/v'),
      specific_heat_ratio: mk('specific_heat_ratio', 1.1, 'BEDD', 'flare.specific_heat_ratio', '比热比 k', ''),
      fraction_radiated: mk('fraction_radiated', 0.3, 'BEDD', 'flare.fraction_radiated', '辐射分率 F', ''),
      transmissivity: mk('transmissivity', 1, 'BEDD', 'flare.transmissivity', '大气透射率 τ', ''),
      mach: mk('mach', 0.5, 'BEDD', 'flare.tip_mach', '火炬头马赫数', ''),
      flow_sm3_h: mk('flow_sm3_h', 232651.066, 'BEDD', 'flare.flare_flow', '最大泄放气量', 'Sm³/h'),
      mw_kg_kmol: mk('mw_kg_kmol', 46.1, 'BEDD', 'flare.flare_mw', '分子量', 'kg/kmol'),
      flowing_temp_c: mk('flowing_temp_c', 150, 'BEDD', 'flare.flare_temp', '流动温度', '°C'),
      pipe_inner_diameter_mm: mk('pipe_inner_diameter_mm', 500, 'BEDD', 'flare.header_inner_diameter', '总管内径', 'mm'),
      pipe_roughness_mm: mk('pipe_roughness_mm', 0.05, 'BEDD', 'flare.pipe_roughness', '管道粗糙度', 'mm'),
      pipe_length_m: mk('pipe_length_m', 600, 'BEDD', 'flare.header_length', '总管长度', 'm'),
      vessel_diameter_m: mk('vessel_diameter_m', 3.62, 'BEDD', 'flare.vessel_diameter', 'KOD 直径', 'm'),
      vessel_length_m: mk('vessel_length_m', 4.57, 'BEDD', 'flare.vessel_length', 'KOD 长度', 'm'),
      droplet_diameter_micron: mk('droplet_diameter_micron', 300, 'BEDD', 'flare.droplet_diameter', '液滴直径', 'micron'),
      liquid_holdup_min: mk('liquid_holdup_min', 30, 'BEDD', 'flare.liquid_holdup', '液体停留时间', 'min'),
      slops_volume_m3: mk('slops_volume_m3', 0, 'BEDD', 'flare.slops_volume', '污油体积', 'm³'),
      drag_coefficient: mk('drag_coefficient', 1.3, 'BEDD', 'flare.drag_coefficient', '液滴拖曳系数', ''),
    };
    return HttpResponse.json({
      fields,
      stream: body.stream_id ? { stream_id: body.stream_id, stream_name: 'mock-stream' } : null,
      warnings: [],
      project_id: body.project_id,
    });
  }),

  http.post('/api/v1/flare/header-sizing', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    return HttpResponse.json({
      ...flareHeaderResult(body),
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
    });
  }),

  http.post('/api/v1/flare/kod-sizing', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    return HttpResponse.json({
      ...flareKodResult(body),
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
    });
  }),

  http.post('/api/v1/flare/stack-design', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    return HttpResponse.json({
      ...flareStackResult(body),
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
    });
  }),

  http.post('/api/v1/flare/tip', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    return HttpResponse.json({
      ...flareTipResult(body),
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
    });
  }),

  http.post('/api/v1/flare/dispersion', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    const base = {
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
      calculation_mode: str(body.calculation_mode, 'legacy'),
    };
    if (body.calculation_mode === 'exact') {
      return HttpResponse.json({
        ...base,
        formula_ref: 'WS-CA-PR-026 Rev.1 / API 931 Ch.6',
        exact: {
          air_density_kg_m3: 1.203614,
          gas_density_kg_m3: 0.657842,
          stack_exit_velocity_m_s: 195,
          sigma_y_m: 3.320293,
          sigma_z_m: 2.541848,
          plume_rise_m: 9.842614,
          effective_height_m: 18.108614,
          concentration_g_m3: 17.382344,
          ground_concentration_g_m3: 3.335991e-10,
          max_concentration_g_m3: 0.507696,
          formula_ref: 'WS-CA-PR-026 Rev.1 / API 931 Ch.6',
        },
      });
    }
    return HttpResponse.json({
      ...base,
      formula_ref: 'API_521_§5.15+Briggs_1973',
      centerline_conc_mol_m3: 1.2,
      sigma_y_m: num(body.downwind_distance_m, 49) * 0.067,
      sigma_z_m: num(body.downwind_distance_m, 49) * 0.052,
      heat_intensity_kw_m2: 1.5,
      r_injury_m: 30,
      r_lethality_m: 15,
      pasquill_stability_used: str(body.pasquill_stability_class, 'D'),
    });
  }),

  http.post('/api/v1/flare/noise', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(body, ['project_id'], 'FLARE_INPUT_ERROR', '必须给 project_id');
    if (err) return err;
    const base = {
      project_id: body.project_id,
      standard_profile_code: str(body.standard_profile_code, 'API_521'),
      calculation_mode: str(body.calculation_mode, 'legacy'),
    };
    if (body.calculation_mode === 'exact') {
      return HttpResponse.json({
        ...base,
        formula_ref: 'WS-CA-PR-033 (Flare Noise Prediction)',
        sound_pressure_level_dbA: 97.8554054,
        exact: {
          calorific_value_btu_h: 2_532_685_200,
          heat_release_kw: 742287.5733,
          sound_power_total_db: 148.7057219,
          sound_power_500hz_db: 145.232684,
          band_pwl_db: [111.232684, 119.732684, 128.232684, 136.732684, 145.232684, 141.232684, 141.232684, 139.232684, 133.232684, 124.232684],
          band_spl_db: [61.701784, 70.201784, 78.701784, 87.201784, 95.701784, 91.701784, 91.701784, 89.701784, 83.701784, 74.701784],
          band_spla_db: [22.701784, 44.201784, 62.701784, 78.201784, 92.701784, 91.701784, 92.701784, 90.701784, 82.701784, 68.101784],
          sound_pressure_level_dbA: 97.8554054,
          distance_ft: 282.842712,
          formula_ref: 'WS-CA-PR-033 (Flare Noise Prediction)',
        },
      });
    }
    return HttpResponse.json({
      ...base,
      formula_ref: 'API_521_§6.4+ISO_9613-2',
      sound_pressure_level_dbA: 105,
      leq_24h_dbA: 80.1,
      flame_power_kw_used: num(body.flame_power_kw, 10000),
      directivity_factor_db_used: num(body.directivity_factor_db, 3),
    });
  }),

  // ── FILTRATION ───────────────────────────────────────────
  http.post('/api/v1/filtration/ruth-constant-pressure/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'media_type', 'area', 'cycle_time', 'pressure_drop'],
      'FILTRATION_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    return HttpResponse.json(filtrationResponse(body, true));
  }),

  http.post('/api/v1/filtration/ruth-constant-rate/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'media_type', 'area', 'cycle_time', 'pressure_drop'],
      'FILTRATION_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    return HttpResponse.json(filtrationResponse(body, false));
  }),

  http.post('/api/v1/filtration/ergun/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'media_type', 'area', 'cycle_time', 'pressure_drop'],
      'FILTRATION_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    return HttpResponse.json(filtrationResponse(body, false));
  }),

  // ── OPEN CHANNEL ─────────────────────────────────────────
  http.post('/api/v1/open-channel/manning/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'channel_type', 'cross_section_json', 'depth', 'slope'],
      'OPEN_CHANNEL_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const geom = openChannelGeometry(body);
    const n = Math.max(num(body.manning_n, 0.013), 1e-6);
    const velocity = (1 / n) * Math.pow(geom.radius, 2 / 3) * Math.sqrt(Math.max(num(body.slope), 0));
    return HttpResponse.json({
      ...openChannelEcho(body),
      flow_rate: geom.area * velocity,
      velocity,
      hydraulic_radius: geom.radius,
      manning_n: n,
    });
  }),

  http.post('/api/v1/open-channel/section/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'channel_type', 'cross_section_json', 'depth', 'velocity', 'slope'],
      'OPEN_CHANNEL_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const geom = openChannelGeometry(body);
    const velocity = num(body.velocity);
    return HttpResponse.json({
      ...openChannelEcho(body),
      flow_rate: geom.area * velocity,
      velocity,
      hydraulic_radius: geom.radius,
    });
  }),

  http.post('/api/v1/open-channel/critical/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'channel_type', 'cross_section_json', 'flow_rate', 'depth', 'slope'],
      'OPEN_CHANNEL_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const geom = openChannelGeometry(body);
    const flowRate = num(body.flow_rate);
    const depth = Math.max(num(body.depth, 0), 1e-9);
    const topWidth = Math.max(geom.topWidth, 1e-9);
    const criticalDepth = Math.pow(
      (flowRate * flowRate) / (9.81 * topWidth * topWidth),
      1 / 3,
    );
    const velocity = geom.area > 0 ? flowRate / geom.area : 0;
    return HttpResponse.json({
      ...openChannelEcho(body),
      flow_rate: flowRate,
      velocity,
      hydraulic_radius: geom.radius,
      critical_depth: criticalDepth,
      froude_number: velocity / Math.sqrt(9.81 * depth),
    });
  }),

  http.post('/api/v1/open-channel/jump/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['project_id', 'workspace_id', 'tag_number', 'channel_type', 'cross_section_json', 'depth', 'velocity', 'slope'],
      'OPEN_CHANNEL_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const depth = Math.max(num(body.depth, 0), 1e-9);
    const velocity = num(body.velocity);
    const froude = velocity / Math.sqrt(9.81 * depth);
    const conjugate = (depth / 2) * (Math.sqrt(1 + 8 * froude * froude) - 1);
    const delta = Math.max(conjugate - depth, 0);
    const energyLoss =
      conjugate > 0 ? Math.pow(delta, 3) / (4 * depth * conjugate) : 0;
    return HttpResponse.json({
      ...openChannelEcho(body),
      jump_type: body.jump_type ?? (froude > 1 ? 'FREE' : 'SUBMERGED'),
      conjugate_depth: conjugate,
      energy_loss: energyLoss,
      froude_number: froude,
    });
  }),

  // ── COST EST ─────────────────────────────────────────────
  http.post('/api/v1/cost-est/six-tenths-rule/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['equipment_id', 'reference_cost', 'reference_cepci', 'target_cepci'],
      'COST_EST_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const base = num(body.reference_cost);
    const ratio = num(body.reference_cepci) > 0 ? num(body.target_cepci) / num(body.reference_cepci) : 1;
    const estimated = base * ratio;
    return HttpResponse.json({
      estimated_cost: estimated,
      currency: str(body.currency, 'USD'),
      cost_index_year: num(body.cost_index_year, 2019),
      base_cost: body.base_cost ?? null,
      base_year: body.base_year ?? null,
      cepci_index_base: num(body.reference_cepci),
      cepci_index_target: num(body.target_cepci),
      scaling_exponent: num(body.scaling_exponent, 0.6),
      equipment_id: body.equipment_id,
    });
  }),

  http.post('/api/v1/cost-est/cepci-adjustment/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['equipment_id', 'reference_cost', 'reference_cepci', 'target_cepci'],
      'COST_EST_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const base = num(body.reference_cost);
    const ratio = num(body.reference_cepci) > 0 ? num(body.target_cepci) / num(body.reference_cepci) : 1;
    return HttpResponse.json({
      estimated_cost: base * ratio,
      currency: str(body.currency, 'USD'),
      cost_index_year: num(body.cost_index_year, 2019),
      base_cost: body.base_cost ?? null,
      base_year: body.base_year ?? null,
      cepci_index_base: num(body.reference_cepci),
      cepci_index_target: num(body.target_cepci),
      scaling_exponent: null,
      equipment_id: body.equipment_id,
    });
  }),

  http.post('/api/v1/cost-est/cost-correlation/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const err = requireFields(
      body,
      ['equipment_id', 'equipment_type', 'correlation_source'],
      'COST_EST_INPUT_ERROR',
      '缺少必填字段',
    );
    if (err) return err;
    const base = num(body.reference_cost);
    const scale = Math.max(num(body.scale_parameter, 1), 1e-9);
    return HttpResponse.json({
      estimated_cost: base * Math.pow(scale, 0.6),
      currency: str(body.currency, 'USD'),
      cost_index_year: num(body.cost_index_year, 2019),
      base_cost: body.base_cost ?? null,
      base_year: body.base_year ?? null,
      correlation_source: body.correlation_source ?? null,
      equipment_id: body.equipment_id,
    });
  }),
];
