/**
 * MSW mock —— 批 C 六个入口（每入口 calculate / results POST / results GET）
 * + 浪涌参考表 + restriction 既有两入口（calculate 201 / drain-orifice/size 200）。
 *
 * - /api/v1/pipe-net/surge-pressure
 * - /api/v1/sep-equip/three-phase-separator
 * - /api/v1/cv/as-2360-limit
 * - /api/v1/cv/as-2360-sizing
 * - /api/v1/restriction/hem
 * - /api/v1/cool-tower/tower-curve
 *
 * 同项目同位号保存 ⇒ 409（按域错误码）。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';
import { registerApprovalRecord } from './approvalStore';

const CALC_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

const SIGN_STATUSES = new Set([
  'DRAFT',
  'IN_APPROVAL',
  'CHECKED',
  'CHECK_REJECTED',
  'STALE',
  'CHANGE_PENDING',
  'CHANGED',
  'REVERSAL_PENDING',
  'OBSOLETE',
]);

type Body = Record<string, unknown>;

let seq = 0;

function nextId(): string {
  seq += 1;
  return `00000000-0000-4000-8000-${String(930000 + seq).padStart(12, '0')}`;
}

function nextHash(): string {
  return seq.toString(16).padStart(16, '0');
}

async function readBody(request: Request): Promise<Body> {
  try {
    const body = await request.json();
    return body && typeof body === 'object' ? (body as Body) : {};
  } catch {
    return {};
  }
}

const num = (v: unknown, d: number): number =>
  typeof v === 'number' && Number.isFinite(v) ? v : d;

const str = (v: unknown, d: string): string =>
  typeof v === 'string' ? v : d;

const bool = (v: unknown, d: boolean): boolean =>
  typeof v === 'boolean' ? v : d;

const round = (v: number, digits = 4): number => {
  const f = 10 ** digits;
  return Math.round(v * f) / f;
};

interface MetaFields {
  id: string;
  project_id: string;
  workspace_id: string;
  tag_number: string;
  sign_status: string;
  record_hash: string;
  created_at: string;
  updated_at: string;
}

function metaFields(body: Body): MetaFields {
  const now = new Date().toISOString();
  return {
    id: nextId(),
    project_id: str(body.project_id, ''),
    workspace_id: str(body.workspace_id, ''),
    tag_number: str(body.tag_number, ''),
    sign_status: str(body.sign_status, 'DRAFT'),
    record_hash: nextHash(),
    created_at: now,
    updated_at: now,
  };
}

function validatePersistBody(body: Body): Response | null {
  if (typeof body.project_id !== 'string' || !body.project_id) {
    return HttpResponse.json(
      errorEnvelope('BATCH_C_CALC_PERSIST_INPUT_ERROR', '必须给 project_id'),
      { status: 422 },
    );
  }
  if (typeof body.tag_number !== 'string' || !body.tag_number.trim()) {
    return HttpResponse.json(
      errorEnvelope('BATCH_C_CALC_PERSIST_INPUT_ERROR', '必须给 tag_number'),
      { status: 422 },
    );
  }
  const sign = body.sign_status;
  if (sign !== undefined && (typeof sign !== 'string' || !SIGN_STATUSES.has(sign))) {
    return HttpResponse.json(
      errorEnvelope('BATCH_C_SIGN_STATUS_INVALID', `非法 sign_status: ${String(sign)}`),
      { status: 422 },
    );
  }
  return null;
}

// ---------------------------------------------------------------------------
// 计算逻辑（mock 演示值）
// ---------------------------------------------------------------------------

function surgeCalc(body: Body): Body {
  const rho = Math.max(num(body.fluid_density_kg_m3, 1000), 1e-9);
  const bulk = Math.max(num(body.fluid_bulk_modulus_pa, 2.193e9), 1);
  const diameter = Math.max(num(body.pipe_diameter_m, 0.5), 1e-9);
  const velocity = num(body.flow_velocity_m_s, 2);
  const closeTime = Math.max(num(body.valve_close_time_s, 5), 1e-9);
  const length = Math.max(num(body.pipe_length_m, 1000), 1);
  const wall = num(body.wall_thickness_m, 0.01);
  const e = 206.84e9;
  const poisson = num(body.poisson_ratio, 0.3);
  const denom =
    wall > 0
      ? 1 + ((bulk * (1 - poisson * poisson)) / e) * (diameter / wall)
      : 1;
  const waveSpeed = Math.sqrt(bulk / rho / denom);
  const period = (2 * length) / waveSpeed;
  const isSlow = closeTime > period;
  const anchor = Math.min(1, period / closeTime);
  const surge = round(rho * waveSpeed * velocity * (isSlow ? anchor : 1), 2);
  return {
    wave_speed_m_s: round(waveSpeed, 3),
    surge_pressure_pa: surge,
    critical_close_time_s: round(period, 4),
    is_joukowsky_applicable: !isSlow,
    formula_ref: {
      wave_speed: 'JOUKOWSKY_WAVE_SPEED',
      surge_pressure: 'JOUKOWSKY_SURGE',
      critical_close_time: 'JOUKOWSKY_CRITICAL_CLOSE_TIME',
    },
    anchor_coefficient_b: isSlow ? round(anchor, 4) : null,
    is_thin_walled: wall > 0 ? wall < diameter / 25 : null,
    is_slow_closing: isSlow,
    warning: isSlow
      ? 'Spreadsheet will overestimate Surge Pressure for Valve closure time (ts) > Pipe Period (tc)'
      : null,
  };
}

function separatorCalc(body: Body): Body {
  const oilRate = Math.max(num(body.oil_mass_rate_kg_d, 100000), 0);
  const waterRate = Math.max(num(body.water_mass_rate_kg_d, 50000), 0);
  const gasRate = Math.max(num(body.gas_mass_rate_kg_d, 20000), 0);
  const oilRho = Math.max(num(body.oil_density_kg_m3, 850), 1e-9);
  const waterRho = Math.max(num(body.water_density_kg_m3, 1000), 1e-9);
  const gasRho = Math.max(num(body.gas_density_kg_m3, 20), 1e-9);
  const diameter = Math.max(num(body.diameter_m, 3), 1e-9);
  const length = Math.max(num(body.length_m, 8), 1e-9);
  const oilVol = oilRate / oilRho;
  const waterVol = waterRate / waterRho;
  const gasVol = gasRate / gasRho;
  const totalVolume = round((Math.PI * diameter * diameter * length) / 4, 3);
  const liquidResidence = round(
    (totalVolume * 0.5 * 1440) / Math.max(oilVol + waterVol, 1e-9),
    2,
  );
  const gasResidence = round(
    (totalVolume * 0.5 * 86400) / Math.max(gasVol, 1e-9),
    2,
  );
  const interfaceM = round(num(body.oil_water_interface_target_m, 0.4), 4);
  const weirRequired = round(
    Math.max(0, num(body.weir_height_m, 0.8) - interfaceM),
    4,
  );
  const spacing = [
    {
      segment: 'INLET_CONTROL',
      phase: 'LIQUID',
      required_control_time_min: 1,
      min_control_height_m: 0.05,
      calc_control_height_m: 0.08,
      cumulative_height_m: 0.08,
      control_volume_m3: 0.56,
      calc_residence_time_min: 1.35,
      diff_min: 0.35,
    },
    {
      segment: 'GAS_CONTROL',
      phase: 'GAS',
      required_control_time_min: 0.5,
      min_control_height_m: 0.05,
      calc_control_height_m: 0.06,
      cumulative_height_m: 0.14,
      control_volume_m3: 0.42,
      calc_residence_time_min: 0.62,
      diff_min: 0.12,
    },
  ];
  const warnings: string[] = [];
  if (gasResidence < 10) warnings.push('气相停留时间偏低（<10 s）');
  return {
    oil_vol_rate_m3_d: round(oilVol, 3),
    water_vol_rate_m3_d: round(waterVol, 3),
    gas_vol_rate_m3_d: round(gasVol, 3),
    oil_water_interface_m: interfaceM,
    weir_height_required_m: weirRequired,
    liquid_residence_time_min: liquidResidence,
    gas_residence_time_s: gasResidence,
    is_residence_time_ok: liquidResidence >= 3 && gasResidence >= 10,
    total_volume_m3: totalVolume,
    formula_ref: {
      retention_time: 'API12J_RETENTION_TIME',
      sizing: 'SOUDERS_BROWN',
      nozzle: 'API12J_NOZZLE',
    },
    oil_residence_time_min: liquidResidence,
    water_residence_time_min: liquidResidence,
    souders_brown_vmax_m_s: 0.15,
    gas_csa_min_m2: round(gasVol / 86400 / 0.15, 4),
    gas_csa_actual_m2: round((Math.PI * diameter * diameter) / 8, 4),
    gas_flow_warnings: warnings,
    nozzle_inlet_min_id_m: 0.05,
    nozzle_vapour_outlet_min_id_m: 0.05,
    nozzle_oil_outlet_min_id_m: 0.04,
    nozzle_water_outlet_min_id_m: 0.04,
    instrument_spacing: spacing,
    slug_percent_of_control_volume: 0,
  };
}

function as2360LimitCalc(body: Body): Body {
  const d = Math.max(num(body.orifice_diameter_m, 0.05), 1e-9);
  const p1 = Math.max(num(body.inlet_pressure_kpa, 1000), 1e-9);
  const p2 = Math.max(num(body.outlet_pressure_kpa, 500), 0);
  const rho = Math.max(num(body.fluid_density_kg_m3, 10), 1e-9);
  const k = Math.max(num(body.gas_specific_heat_ratio, 1.4), 1.0001);
  const sonic = Math.sqrt(k * p1 * 1000 / rho);
  const critical = (2 / (k + 1)) ** (k / (k - 1));
  const actual = p2 / p1;
  const isChoked = actual < critical;
  return {
    orifice_diameter_in: round(d / 0.0254, 4),
    is_limit_applicable: true,
    sonic_velocity_m_s: round(sonic, 3),
    critical_pressure_ratio: round(critical, 4),
    actual_pressure_ratio: round(actual, 4),
    is_choked: isChoked,
    warning_message: isChoked ? '流动处于阻塞区间' : null,
    formula_ref: {
      sonic_velocity: 'AS2360_SONIC_VELOCITY',
      pressure_ratio: 'AS2360_CRITICAL_PRESSURE_RATIO',
    },
  };
}

function as2360SizingCalc(body: Body): Body {
  const m = Math.max(num(body.mass_flow_kg_s, 1), 0);
  const p1 = Math.max(num(body.inlet_pressure_kpa, 1000), 1e-9);
  const dp = Math.max(num(body.differential_pressure_kpa, 50), 1e-9);
  const D = Math.max(num(body.pipe_inside_diameter_m, 0.1), 1e-9);
  const rho = Math.max(num(body.fluid_density_kg_m3, 10), 1e-9);
  const mu = Math.max(num(body.dynamic_viscosity_pa_s, 1.8e-5), 1e-12);
  const k = Math.max(num(body.gas_specific_heat_ratio, 1.4), 1.0001);
  const beta = Math.min(0.75, Math.max(0.2, Math.sqrt(m / (0.6 * D * D * Math.sqrt(2 * rho * dp * 1000)))));
  const d = beta * D;
  const re = (4 * m) / (Math.PI * D * mu);
  const pressureRatio = 1 - dp / p1;
  const critical = (2 / (k + 1)) ** (k / (k - 1));
  const loss = round(dp * 1000 * (1 - beta ** 1.9), 1);
  return {
    beta_ratio: round(beta, 4),
    expansion_factor: round(Math.max(0.5, 1 - 0.2 * (dp / p1)), 4),
    reynolds_number: round(re, 1),
    discharge_coefficient: 0.61,
    orifice_diameter_m: round(d, 5),
    orifice_diameter_mm: round(d * 1000, 3),
    orifice_diameter_in: round(d / 0.0254, 4),
    pressure_loss_pa: loss,
    pressure_loss_kpa: round(loss / 1000, 3),
    max_velocity_m_s: round(Math.sqrt(2 * dp * 1000 / rho), 3),
    sonic_velocity_m_s: round(Math.sqrt(k * p1 * 1000 / rho), 3),
    pressure_ratio_t: round(pressureRatio, 4),
    relative_tapping_l1: 1,
    relative_tapping_l2: 0.47,
    is_limit_applicable: true,
    critical_pressure_ratio: round(critical, 4),
    is_choked: pressureRatio < critical,
    limits_checklist: {
      beta_range: 'OK (0.2~0.75)',
      reynolds_number: 'OK (>=5000)',
      pipe_diameter: 'OK',
    },
    iterations: 4,
    formula_ref: {
      sizing: 'AS2360_SIZING',
      beta: 'AS2360_BETA',
      discharge: 'AS2360_CD',
    },
  };
}

function restrictionHemCalc(body: Body): Body {
  const Cd = num(body.Cd, 0.6);
  const A = Math.max(num(body.A_m2, 0.01), 1e-12);
  const dP = Math.max(num(body.dP_pa, 100000), 0);
  const rhoL = Math.max(num(body.rho_l_kg_m3, 1000), 1e-9);
  const rhoV = Math.max(num(body.rho_v_kg_m3, 10), 1e-9);
  const x = Math.min(1, Math.max(0, num(body.x_vapor_outlet, 0.1)));
  const rhoHem = 1 / ((1 - x) / rhoL + x / rhoV);
  const G = Cd * Math.sqrt(2 * rhoL * dP);
  return {
    G_hem_kg_s: round(G * A, 6),
    rho_hem_kg_m3: round(rhoHem, 4),
    F_t: round(Math.sqrt(rhoL / Math.max(rhoHem, 1e-9)), 4),
    x_vapor_outlet: round(x, 4),
  };
}

function towerCurveCalc(body: Body): Body {
  const c = num(body.c, 3.5);
  const m = num(body.m, 0.6);
  const lg = Math.max(num(body.l_g_ratio, 1.2), 1e-9);
  const source = str(body.curve_source, 'CTI');
  return {
    kav_l: round(c * lg ** m, 4),
    curve_source: source,
    formula_ref: 'KAV_L_C = c * (L/G)^m',
  };
}

// ---------------------------------------------------------------------------
// 内存记录存储 + 通用三端点
// ---------------------------------------------------------------------------

type StoredRow = Body & {
  id: string;
  sign_status: string;
  project_id: string;
  tag_number: string;
};

function makeStore() {
  const items: StoredRow[] = [];
  return {
    items,
    hasConflict(projectId: string, tag: string): boolean {
      return items.some(
        (i) => i.project_id === projectId && i.tag_number === tag,
      );
    },
    push(item: StoredRow): void {
      items.unshift(item);
    },
    list(projectId: string, skip: number, limit: number) {
      const filtered = items.filter((i) => i.project_id === projectId);
      return {
        items: filtered.slice(skip, skip + limit),
        total: filtered.length,
        skip,
        limit,
      };
    },
  };
}

function listResponse(
  store: ReturnType<typeof makeStore>,
  request: Request,
): Response {
  const url = new URL(request.url);
  const projectId = url.searchParams.get('project_id');
  if (!projectId) {
    return HttpResponse.json(
      errorEnvelope('BATCH_C_CALC_PERSIST_INPUT_ERROR', '必须给 project_id'),
      { status: 422 },
    );
  }
  const skip = Math.max(0, Number(url.searchParams.get('skip') ?? 0) || 0);
  const limitRaw = Number(url.searchParams.get('limit') ?? 50);
  const limit = limitRaw > 0 ? Math.min(limitRaw, 200) : 50;
  return HttpResponse.json(store.list(projectId, skip, limit));
}

function conflictResponse(conflictCode: string, tag: string): Response {
  return HttpResponse.json(
    errorEnvelope(
      conflictCode,
      `位号 ${tag} 在该项目内已存在（同项目位号唯一）`,
    ),
    { status: 409 },
  );
}

function makeEntry(
  prefix: string,
  slug: string,
  conflictCode: string,
  moduleName: string,
  calc: (b: Body) => Body,
) {
  const store = makeStore();
  return [
    http.post(`/api/v1/${prefix}/${slug}/calculate`, async ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      const body = await readBody(request);
      return HttpResponse.json(calc(body), { status: 200 });
    }),
    http.post(`/api/v1/${prefix}/${slug}/results`, async ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      const body = await readBody(request);
      const invalid = validatePersistBody(body);
      if (invalid) return invalid;
      const tag = str(body.tag_number, '');
      const projectId = str(body.project_id, '');
      if (store.hasConflict(projectId, tag)) {
        return conflictResponse(conflictCode, tag);
      }
      const rec: StoredRow = {
        ...metaFields(body),
        ...calc(body),
        project_id: projectId,
        tag_number: tag,
      };
      store.push(rec);
      registerApprovalRecord(moduleName, rec);
      return HttpResponse.json(rec, { status: 201 });
    }),
    http.get(`/api/v1/${prefix}/${slug}/results`, ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      return listResponse(store, request);
    }),
  ];
}

// ---------------------------------------------------------------------------
// 浪涌参考表
// ---------------------------------------------------------------------------

const SURGE_REFERENCE = {
  liquids: [
    { liquid: 'Acetone', bulk_modulus_mn_m2: [1122, 1122], density_kg_m3: [790, 790], sonic_velocity_m_s: [1192, 1192] },
    { liquid: 'Methanol', bulk_modulus_mn_m2: [1000, 1000], density_kg_m3: [791, 791], sonic_velocity_m_s: [1123, 1123] },
    { liquid: 'Ethanol', bulk_modulus_mn_m2: [1080, 1080], density_kg_m3: [789, 789], sonic_velocity_m_s: [1170, 1170] },
    { liquid: 'Toluene', bulk_modulus_mn_m2: [1532, 1532], density_kg_m3: [866, 866], sonic_velocity_m_s: [1330, 1330] },
    { liquid: 'Mineral Oils', bulk_modulus_mn_m2: [1500, 1900], density_kg_m3: [863, 886], sonic_velocity_m_s: [1300, 1480] },
    { liquid: 'Water', bulk_modulus_mn_m2: [2193, 2193], density_kg_m3: [998, 998], sonic_velocity_m_s: [1482, 1482] },
  ],
  materials: [
    { material: 'Cast Iron', youngs_modulus_gn_m2: [90, 160], poisson_ratio: [0.25, 0.3] },
    { material: 'Steel', youngs_modulus_gn_m2: [200, 210], poisson_ratio: [0.28, 0.3] },
    { material: 'Concrete', youngs_modulus_gn_m2: [20, 30], poisson_ratio: [0.15, 0.15] },
    { material: 'PVC', youngs_modulus_gn_m2: [2.3, 3.3], poisson_ratio: [0.5, 0.5] },
    { material: 'GRP', youngs_modulus_gn_m2: [50, 50], poisson_ratio: [0.35, 0.35] },
    { material: 'Aluminium', youngs_modulus_gn_m2: [69, 69], poisson_ratio: [0.33, 0.33] },
    { material: 'Titanium', youngs_modulus_gn_m2: [103, 103], poisson_ratio: [0.34, 0.34] },
    { material: 'Fibre Cement', youngs_modulus_gn_m2: [24, 24], poisson_ratio: [0.17, 0.17] },
  ],
};

// ---------------------------------------------------------------------------
// restriction 既有端点（calculate 201 / drain-orifice/size 200）
// ---------------------------------------------------------------------------

const restrictionCalculateHandler = http.post(
  '/api/v1/restriction/calculate',
  async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.project_id !== 'string' || !body.project_id) {
      return HttpResponse.json(
        errorEnvelope('RES_INVALID_INPUT', '必须给 project_id'),
        { status: 422 },
      );
    }
    const sourceStream = str(body.source_stream_id, '');
    if (!sourceStream) {
      return HttpResponse.json(
        errorEnvelope('RES_INVALID_INPUT', '必须给 source_stream_id'),
        { status: 422 },
      );
    }
    const p1 = Math.max(num(body.P1_pa, 500000), 1e-9);
    const dp = Math.max(num(body.dP_pa, 50000), 0);
    const d = Math.max(num(body.d_solved_m, 0.05), 1e-9);
    const D = Math.max(num(body.D_pipe_m, 0.1), 1e-9);
    const beta = d / D;
    const choked = (p1 - dp) / p1 < 0.528;
    const flashing = bool(body.fluid_phase === 'LIQUID', false) && dp > 0.3 * p1;
    return HttpResponse.json(
      {
        restriction_result_id: nextId(),
        tag_number: str(body.tag_number, `RES-${String(seq).padStart(3, '0')}`),
        device_type: str(body.device_type, 'ORIFICE'),
        C_discharge: 0.61,
        beta_ratio: round(beta, 4),
        epsilon: body.fluid_phase === 'GAS' ? 0.92 : null,
        delta_P_pa: dp,
        choked,
        flashing,
        P_sat_pa: flashing ? round(p1 * 0.2, 1) : null,
        vapor_fraction_at_outlet: flashing ? round(num(body.x_vapor_outlet, 0.05), 4) : 0,
        model_used: 'ISO5167_ORIFICE',
        stages: num(body.stages, 1),
        standard_profile_code: str(body.standard_profile_code, 'ISO-5167'),
        record_hash: nextHash(),
        outlet_stream_id: nextId(),
      },
      { status: 201 },
    );
  },
);

function drainFamily(family: string, d: number, beta: number) {
  return {
    ftp_family: family,
    orifice_diameter_m: round(d, 6),
    orifice_area_m2: round((Math.PI * d * d) / 4, 8),
    beta_ratio: round(beta, 4),
    ftp_factor: family === 'GBT308' ? 1.02 : 1,
    y_cr_sqrt: 0.68,
    critical_pressure_ratio: 0.528,
    actual_pressure_ratio: 0.5,
    is_choked: true,
    iterations: 5,
    converged: true,
    residual_kg_s: 1e-7,
  };
}

const drainOrificeHandler = http.post(
  '/api/v1/restriction/drain-orifice/size',
  async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const D = Math.max(num(body.pipe_diameter_m, 0.1), 1e-9);
    const d = Math.min(0.75 * D, Math.max(num(body.initial_d_m, 0.015), 0.001));
    const beta = d / D;
    return HttpResponse.json(
      {
        orifice_diameter_m: round(d, 6),
        orifice_area_m2: round((Math.PI * d * d) / 4, 8),
        beta_ratio: round(beta, 4),
        ftp_factor: 1.02,
        y_cr_sqrt: 0.68,
        critical_pressure_ratio: 0.528,
        actual_pressure_ratio: 0.5,
        is_choked: true,
        iterations: 5,
        converged: true,
        residual_kg_s: 1e-7,
        formula_ref: {
          sizing: 'API520_DRAIN_ORIFICE',
          ftp: 'GB_T_2624',
        },
        ftp_family: 'GBT308',
        results_by_family: {
          GBT308: drainFamily('GBT308', d, beta),
          ISO5167: drainFamily('ISO5167', d * 1.005, beta * 1.005),
        },
        imperial_conversion: bool(body.imperial_units, false)
          ? { orifice_diameter_in: round(d / 0.0254, 4) }
          : null,
      },
      { status: 200 },
    );
  },
);

// ---------------------------------------------------------------------------
// 合并导出
// ---------------------------------------------------------------------------

export const batchCCalcHandlers = [
  // 浪涌参考表
  http.get('/api/v1/pipe-net/surge-pressure/reference', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return HttpResponse.json(SURGE_REFERENCE, { status: 200 });
  }),

  // 1. 浪涌压力
  ...makeEntry('pipe-net', 'surge-pressure', 'SURGE_PRESSURE_TAG_CONFLICT', 'SurgePressureResult', surgeCalc),
  // 2. 三相分离器
  ...makeEntry('sep-equip', 'three-phase-separator', 'SEP_EQUIP_TAG_CONFLICT', 'ThreePhaseSeparatorResult', separatorCalc),
  // 3. AS 2360 Limit
  ...makeEntry('cv', 'as-2360-limit', 'CV_TAG_CONFLICT', 'As2360LimitResult', as2360LimitCalc),
  // 4. AS 2360 Sizing
  ...makeEntry('cv', 'as-2360-sizing', 'CV_TAG_CONFLICT', 'As2360SizingResult', as2360SizingCalc),
  // 5. 限制装置 HEM
  ...makeEntry('restriction', 'hem', 'RESTRICTION_TAG_CONFLICT', 'RestrictionHemResult', restrictionHemCalc),
  // 6. 冷却塔特性曲线
  ...makeEntry('cool-tower', 'tower-curve', 'COOL_TOWER_TAG_CONFLICT', 'TowerCurveResult', towerCurveCalc),

  // 限制装置既有端点
  restrictionCalculateHandler,
  drainOrificeHandler,
];
