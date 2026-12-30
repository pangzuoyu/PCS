/**
 * MSW mock —— PIPE 批 B 十二个入口（每入口 calculate / results POST / results GET）。
 *
 * 响应字段与 OpenAPI 契约一致；同项目同位号保存 ⇒ 409 `PIPE_TAG_CONFLICT`；
 * 串联管线（line-sizing/chain）calculate 返列表、results 一次落 N 行。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';

const CALC_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

type Body = Record<string, unknown>;

let seq = 0;

function nextId(): string {
  seq += 1;
  return `00000000-0000-4000-8000-${String(920000 + seq).padStart(12, '0')}`;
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

const optNum = (v: unknown): number | null =>
  typeof v === 'number' && Number.isFinite(v) ? v : null;

const str = (v: unknown, d: string): string =>
  typeof v === 'string' ? v : d;

const round = (v: number, digits = 4): number => {
  const f = 10 ** digits;
  return Math.round(v * f) / f;
};

function metaFields(body: Body): Body {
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
      errorEnvelope('PIPE_CALC_PERSIST_INPUT_ERROR', '必须给 project_id'),
      { status: 422 },
    );
  }
  if (typeof body.tag_number !== 'string' || !body.tag_number.trim()) {
    return HttpResponse.json(
      errorEnvelope('PIPE_CALC_PERSIST_INPUT_ERROR', '必须给 tag_number'),
      { status: 422 },
    );
  }
  return null;
}

// ---------------------------------------------------------------------------
// 计算逻辑（mock 演示值）
// ---------------------------------------------------------------------------

function lineSizingCalc(b: Body): Body {
  const d = num(b.inner_diameter_mm, 100) / 1000;
  const rho = num(b.density_kg_m3, 1000);
  const mf = num(b.mass_flow_kg_h, 36000);
  const visc = num(b.viscosity_cp, 1) / 1000;
  const pIn = num(b.inlet_pressure_kpa, 500);
  const length = num(b.straight_length_m, 100);
  const area = (Math.PI * d * d) / 4;
  const q = mf / Math.max(rho, 1e-9);
  const v = q / 3600 / Math.max(area, 1e-9);
  const re = (rho * v * d) / Math.max(visc, 1e-9);
  const f = 0.02;
  const dp100 = round(
    (f * (100 / Math.max(d, 1e-9)) * rho * v * v) / 2 / 1000,
    4,
  );
  const margin = 1 + num(b.design_margin_pct, 0) / 100;
  const friction = round((dp100 * length) / 100, 4);
  const designFriction = round(friction * margin, 4);
  const staticDp = round((rho * 9.81 * num(b.elevation_change_m, 0)) / 1000, 4);
  const designTotal = round(designFriction + staticDp, 4);
  const pOut = round(pIn - designTotal, 4);
  return {
    inner_diameter_mm: num(b.inner_diameter_mm, 100),
    outer_diameter_mm: null,
    wall_thickness_mm: null,
    density_kg_m3: rho,
    outlet_density_kg_m3: rho,
    mass_flow_kg_h: mf,
    volumetric_flow_m3_h: round(q, 4),
    outlet_volumetric_flow_m3_h: round(q, 4),
    reynolds: round(re, 2),
    friction_factor: f,
    flow_regime: re > 4000 ? 'TURBULENT' : 'LAMINAR',
    confidence: 'MEDIUM',
    inlet_velocity_m_s: round(v, 4),
    outlet_velocity_m_s: round(v, 4),
    pressure_drop_kpa_per_100m: dp100,
    design_pressure_drop_kpa_per_100m: round(dp100 * margin, 4),
    straight_length_m: length,
    fittings_equivalent_length_m: 0,
    total_equivalent_length_m: length,
    friction_drop_kpa: friction,
    design_friction_drop_kpa: designFriction,
    static_head_dp_kpa: staticDp,
    custom_pressure_drop_kpa: 0,
    design_total_drop_kpa: designTotal,
    inlet_pressure_kpa: pIn,
    outlet_pressure_kpa: pOut,
    cumulative_design_total_drop_kpa: designTotal,
    pressure_drop_pct_of_inlet: round((designTotal / Math.max(pIn, 1e-9)) * 100, 4),
    warnings: [],
  };
}

function eatonCalc(b: Body): Body {
  const d = num(b.pipe_diameter_m, 0.1);
  const area = (Math.PI * d * d) / 4;
  const vsg = round(num(b.gas_flow_m3_s, 0.5) / Math.max(area, 1e-9), 4);
  const vsl = round(num(b.liquid_flow_m3_s, 0.01) / Math.max(area, 1e-9), 4);
  const frac = round(
    Math.min(0.5, 0.1 + vsl / Math.max(vsg + vsl, 1e-9)),
    4,
  );
  const length = num(b.pipe_length_m, 1000);
  const sigma = Math.max(num(b.surface_tension_n_m, 0.03), 1e-9);
  const rhoL = num(b.liquid_density_kg_m3, 800);
  return {
    v_sg_m_s: vsg,
    v_sl_m_s: vsl,
    v_sg_ft_s: round(vsg * 3.28084, 4),
    v_sl_ft_s: round(vsl * 3.28084, 4),
    n_lv: round(vsl * Math.sqrt(rhoL / (9.81 * sigma)), 4),
    n_gv: round(vsg * Math.sqrt(rhoL / (9.81 * sigma)), 4),
    n_d: round(d * Math.sqrt((rhoL * 9.81) / sigma), 4),
    n_l: round(1000 * num(b.liquid_viscosity_pa_s, 0.001), 4),
    n_e: round(
      num(b.pressure_kpa_abs, 5000) / Math.max(num(b.base_pressure_kpa_abs, 101.325), 1e-9),
      4,
    ),
    liquid_holdup_fraction: frac,
    holdup_volume_m3: round(frac * area * length, 4),
    ne_in_valid_range: true,
    formula_ref: { correlation: 'EATON_HOLDUP' },
  };
}

function cunliffeCalc(b: Body): Body {
  const bbl = 6.2898;
  const iGas = num(b.initial_gas_flow_mm3_d, 2);
  const fGas = num(b.final_gas_flow_mm3_d, 1);
  const iHol = num(b.initial_liquid_holdup_m3, 50);
  const fHol = num(b.final_liquid_holdup_m3, 20);
  const iCond = num(b.initial_condensate_rate_m3_h, 10);
  const fCond = num(b.final_condensate_rate_m3_h, 5);
  const iWater = num(b.initial_water_rate_m3_h, 0);
  const fWater = num(b.final_water_rate_m3_h, 0);
  const iTot = round(iCond + iWater, 4);
  const fTot = round(fCond + fWater, 4);
  const inc = round(Math.max(iTot - fTot, 0), 4);
  const accum = round(Math.max(iHol - fHol, 0), 4);
  const maxOut = optNum(b.max_liquid_outflow_rate_m3_h) ?? iTot;
  const mm3ToMmscf = 35.3147;
  return {
    initial_gas_flow_mmscf_d: round(iGas * mm3ToMmscf, 4),
    final_gas_flow_mmscf_d: round(fGas * mm3ToMmscf, 4),
    initial_liquid_holdup_bbl: round(iHol * bbl, 4),
    final_liquid_holdup_bbl: round(fHol * bbl, 4),
    initial_condensate_rate_bbl_h: round(iCond * bbl, 4),
    final_condensate_rate_bbl_h: round(fCond * bbl, 4),
    initial_gor_bbl_mmscf: round(
      (iCond * bbl) / Math.max(iGas * mm3ToMmscf, 1e-9),
      4,
    ),
    final_gor_bbl_mmscf: round(
      (fCond * bbl) / Math.max(fGas * mm3ToMmscf, 1e-9),
      4,
    ),
    initial_water_rate_bbl_h: round(iWater * bbl, 4),
    final_water_rate_bbl_h: round(fWater * bbl, 4),
    initial_total_liquid_rate_m3_h: iTot,
    final_total_liquid_rate_m3_h: fTot,
    initial_total_liquid_rate_bbl_h: round(iTot * bbl, 4),
    final_total_liquid_rate_bbl_h: round(fTot * bbl, 4),
    initial_liquid_residence_time_h: round(iHol / Math.max(iTot, 1e-9), 4),
    final_liquid_residence_time_h: round(fHol / Math.max(fTot, 1e-9), 4),
    incremental_liquid_flowrate_m3_h: inc,
    incremental_liquid_flowrate_bbl_h: round(inc * bbl, 4),
    transition_period_flowrate_m3_h: round(accum / 24, 4),
    transition_period_flowrate_bbl_h: round((accum / 24) * bbl, 4),
    max_liquid_outflow_rate_bbl_h: round(maxOut * bbl, 4),
    liquid_accumulation_m3: accum,
    liquid_accumulation_bbl: round(accum * bbl, 4),
    formula_ref: { method: 'CUNLIFFE' },
  };
}

function api14eErosionCalc(b: Body): Body {
  const rho = num(b.rho_mix_kg_m3, 50);
  const mf = num(b.mass_flow_kg_s, 20);
  const d = num(b.pipe_diameter_m, 0.15);
  const actual = round(mf / Math.max(rho, 1e-9) / Math.max((Math.PI * d * d) / 4, 1e-9), 4);
  const c =
    optNum(b.c_factor) ??
    (str(b.service_type, 'CONTINUOUS').startsWith('CORROSIVE') ? 100 : 122);
  const ve = round(c / Math.sqrt(Math.max(rho, 1e-9)), 4);
  return {
    v_e_m_s: ve,
    actual_v_m_s: actual,
    is_erosion_safe: actual <= ve,
    imperial_conversion: null,
    formula_ref: { standard: 'API14E', c_factor: c },
  };
}

function api14eDpCalc(b: Body): Body {
  const mf = num(b.mass_flow_kg_s, 20);
  const rho = num(b.rho_mix_kg_m3, 50);
  const d = num(b.pipe_diameter_m, 0.15);
  const length = num(b.equivalent_length_m, 100);
  const v = mf / Math.max(rho, 1e-9) / Math.max((Math.PI * d * d) / 4, 1e-9);
  const perLen = round((0.02 / Math.max(d, 1e-9)) * ((rho * v * v) / 2) / 1000, 6);
  return {
    pressure_drop_per_length_kpa_m: perLen,
    pressure_drop_total_kpa: round(perLen * length, 4),
    imperial_conversion: null,
    formula_ref: { standard: 'API14E_DP' },
  };
}

function salamaCalc(b: Body): Body {
  const dp = api14eDpCalc(b);
  const rho = num(b.rho_mix_kg_m3, 50);
  const mf = num(b.mass_flow_kg_s, 20);
  const d = num(b.pipe_diameter_m, 0.15);
  const v = mf / Math.max(rho, 1e-9) / Math.max((Math.PI * d * d) / 4, 1e-9);
  const ve = round(
    (num(b.erosion_rate_mpy, 5) * Math.sqrt(num(b.material_hardness_kpa, 200000))) /
      Math.max(num(b.sand_flow_rate, 0.01) * 1e3, 1e-9),
    4,
  );
  return {
    v_e_m_s: ve,
    actual_v_m_s: round(v, 4),
    is_erosion_safe: v <= ve,
    pressure_drop_per_length_kpa_m: dp.pressure_drop_per_length_kpa_m as number,
    pressure_drop_total_kpa: dp.pressure_drop_total_kpa as number,
    imperial_conversion: null,
    formula_ref: { standard: 'SALAMA_VENKATESH' },
  };
}

function api14eSizeCalc(b: Body): Body {
  const mf = num(b.mass_flow_kg_s, 20);
  const rhoV = num(b.rho_V_kg_m3, 20);
  const rhoL = num(b.rho_L_kg_m3, 800);
  const vf = num(b.void_fraction, 0.5);
  const c = num(b.c_factor, 122);
  const ve = round(c / Math.sqrt(Math.max(rhoL * vf + rhoV * (1 - vf), 1e-9)), 4);
  const sigma = num(b.surface_tension_n_m, 0.03);
  const vTurner = round(
    1.593 * Math.pow(((rhoL - rhoV) * 9.81 * sigma) / Math.max(rhoV * rhoV, 1e-9), 0.25),
    4,
  );
  const dMin = round(
    Math.sqrt((4 * mf) / Math.max(rhoV * Math.PI * Math.max(ve, 1e-9), 1e-9)),
    4,
  );
  return {
    d_min_m: dMin,
    v_e_m_s: ve,
    v_turner_m_s: vTurner,
    is_liquid_unloading_safe: vTurner > ve,
    imperial_conversion: null,
    formula_ref: { standard: 'API14E_PIPE_SIZE' },
  };
}

function api14eChainCalc(b: Body): Body {
  const oil = num(b.oil_flow_m3_d, 1000);
  const gor = num(b.gas_oil_ratio_m3_m3, 100);
  const totalMass = round((oil * 850 + oil * gor * 1.2) / 24, 4);
  const rhoMix = 50;
  const ve = round(122 / Math.sqrt(rhoMix), 4);
  const dMinMm = round(
    Math.sqrt(
      (4 * (totalMass / 3600)) /
        Math.max(rhoMix * Math.PI * Math.max(ve, 1e-9), 1e-9),
    ) * 1000,
    4,
  );
  const eqLen = num(b.equivalent_length_m, 100);
  const perLen = 0.002;
  return {
    rho_mix_kg_m3: rhoMix,
    v_e_m_s: ve,
    d_min_mm: dMinMm,
    selected_pipe_table_index: 0,
    selected_nominal_size_in: str(b.nominal_size_in, '4'),
    selected_od_mm: 114.3,
    selected_wall_thickness_mm: 6.02,
    selected_id_mm: 102.26,
    selected_schedule: str(b.schedule, 'SCH 40'),
    total_mass_flow_kg_h: totalMass,
    v_inlet_m_s: 4.2,
    v_outlet_m_s: 4.5,
    is_erosion_safe: 4.5 <= ve,
    pressure_drop_per_length_bar_per_m: perLen,
    pressure_drop_total_bar: round(perLen * eqLen, 4),
    mawp_barg: optNum(b.assumed_mawp_barg) ?? num(b.inlet_pressure_barg, 50),
    imperial_conversion: null,
    formula_ref: { standard: 'API14E_PIPE_CHAIN' },
  };
}

function beggsCalc(b: Body): Body {
  const vsl = num(b.v_sl_m_s, 0.1);
  const vsg = num(b.v_sg_m_s, 3.0);
  const d = num(b.pipe_diameter_m, 0.1);
  const vm = vsl + vsg;
  const hl0 = round(Math.min(0.9, 0.2 + vsl / Math.max(vm, 1e-9)), 4);
  const inc = num(b.pipe_inclination_deg, 0);
  const hl = round(Math.min(0.95, hl0 * (inc > 0 ? 1.05 : 1)), 4);
  return {
    flow_pattern: vsg > 1 ? 'SEGREGATED' : 'INTERMITTENT',
    h_l_theta0: hl0,
    h_l_theta: hl,
    froude_number: round(vm / Math.sqrt(9.81 * Math.max(d, 1e-9)), 4),
    is_beggs_brill_valid: true,
    imperial_conversion: null,
    formula_ref: { standard: 'BEGGS_BRILL' },
  };
}

function wallCalc(b: Body): Body {
  const P = num(b.P_MPa, 1);
  const D = num(b.D_mm, 114.3);
  const S = num(b.S_MPa, 138);
  const E = num(b.E, 1);
  const W = num(b.W, 1);
  const Y = num(b.Y, 0.4);
  const c = num(b.c_mm, 1);
  const t = round((P * D) / (2 * (S * E * W + P * Y)) + c, 4);
  return {
    t_calc_mm: t,
    t_nominal_mm: round(t + 0.5, 4),
    schedule: t <= 6.02 ? 'SCH 40' : 'SCH 80',
  };
}

// ---------------------------------------------------------------------------
// 内存记录存储
// ---------------------------------------------------------------------------

type StoredRow = Body & { project_id: string; tag_number: string };

function makeStore() {
  const items: StoredRow[] = [];
  return {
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

function listResponse(store: ReturnType<typeof makeStore>, request: Request): Response {
  const url = new URL(request.url);
  const projectId = url.searchParams.get('project_id');
  if (!projectId) {
    return HttpResponse.json(
      errorEnvelope('PIPE_CALC_PERSIST_INPUT_ERROR', '必须给 project_id'),
      { status: 422 },
    );
  }
  const skip = Math.max(0, Number(url.searchParams.get('skip') ?? 0) || 0);
  const limitRaw = Number(url.searchParams.get('limit') ?? 50);
  const limit = limitRaw > 0 ? Math.min(limitRaw, 200) : 50;
  return HttpResponse.json(store.list(projectId, skip, limit));
}

function conflictResponse(tag: string): Response {
  return HttpResponse.json(
    errorEnvelope(
      'PIPE_TAG_CONFLICT',
      `位号 ${tag} 在该项目内已存在（同项目位号唯一）`,
    ),
    { status: 409 },
  );
}

function makeEntry(slug: string, calc: (b: Body) => Body) {
  const store = makeStore();
  return [
    http.post(`/api/v1/pipe/${slug}/calculate`, async ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      const body = await readBody(request);
      return HttpResponse.json(calc(body), { status: 200 });
    }),
    http.post(`/api/v1/pipe/${slug}/results`, async ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      const body = await readBody(request);
      const invalid = validatePersistBody(body);
      if (invalid) return invalid;
      const tag = str(body.tag_number, '');
      const projectId = str(body.project_id, '');
      if (store.hasConflict(projectId, tag)) {
        return conflictResponse(tag);
      }
      const rec: StoredRow = {
        ...metaFields(body),
        ...calc(body),
        project_id: projectId,
        tag_number: tag,
      };
      store.push(rec);
      return HttpResponse.json(rec, { status: 201 });
    }),
    http.get(`/api/v1/pipe/${slug}/results`, ({ request }) => {
      const denied = requireMockRole(request, CALC_ROLES);
      if (denied) return denied;
      return listResponse(store, request);
    }),
  ];
}

// ---------------------------------------------------------------------------
// 串联管线（line-sizing/chain）：calculate 返列表 / results 落 N 行
// ---------------------------------------------------------------------------

const linkedStore = makeStore();

function linkedRows(body: Body): StoredRow[] {
  const baseTag = str(body.tag_number, '');
  const lines = Array.isArray(body.lines) ? (body.lines as Body[]) : [];
  const rows: StoredRow[] = [];
  let inletPressure = lines.length > 0 ? num(lines[0].inlet_pressure_kpa, 500) : 500;
  lines.forEach((line, idx) => {
    const lineBody: Body = {
      ...line,
      inlet_pressure_kpa:
        idx === 0 ? num(line.inlet_pressure_kpa, inletPressure) : inletPressure,
    };
    const res = lineSizingCalc(lineBody);
    inletPressure = num(res.outlet_pressure_kpa, inletPressure);
    const rowTag = `${baseTag}-${String(idx + 1).padStart(2, '0')}`;
    rows.push({
      ...metaFields({ ...body, tag_number: rowTag }),
      ...res,
      project_id: str(body.project_id, ''),
      workspace_id: str(body.workspace_id, ''),
      tag_number: rowTag,
      sign_status: str(body.sign_status, 'DRAFT'),
      chain_tag: baseTag,
      chain_index: idx,
    });
  });
  return rows;
}

const linkedHandlers = [
  http.post('/api/v1/pipe/line-sizing/chain/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const lines = Array.isArray(body.lines) ? (body.lines as Body[]) : [];
    const results: Body[] = [];
    let inletPressure = lines.length > 0 ? num(lines[0].inlet_pressure_kpa, 500) : 500;
    lines.forEach((line, idx) => {
      const lineBody: Body = {
        ...line,
        inlet_pressure_kpa:
          idx === 0 ? num(line.inlet_pressure_kpa, inletPressure) : inletPressure,
      };
      const res = lineSizingCalc(lineBody);
      inletPressure = num(res.outlet_pressure_kpa, inletPressure);
      results.push(res);
    });
    return HttpResponse.json(results, { status: 200 });
  }),
  http.post('/api/v1/pipe/line-sizing/chain/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const rows = linkedRows(body);
    const projectId = str(body.project_id, '');
    const conflict = rows.find((r) => linkedStore.hasConflict(projectId, r.tag_number));
    if (conflict) return conflictResponse(conflict.tag_number);
    rows.forEach((r) => linkedStore.push(r));
    return HttpResponse.json(rows, { status: 201 });
  }),
  http.get('/api/v1/pipe/line-sizing/chain/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(linkedStore, request);
  }),
];

export const pipeCalcHandlers = [
  ...makeEntry('line-sizing', lineSizingCalc),
  ...linkedHandlers,
  ...makeEntry('eaton-holdup', eatonCalc),
  ...makeEntry('cunliffe-slug-catcher', cunliffeCalc),
  ...makeEntry('api14e-erosion-velocity', api14eErosionCalc),
  ...makeEntry('api14e-pressure-drop', api14eDpCalc),
  ...makeEntry('salama-venkatesh-erosion', salamaCalc),
  ...makeEntry('api14e-pipe-size', api14eSizeCalc),
  ...makeEntry('api14e-pipe-chain', api14eChainCalc),
  ...makeEntry('beggs-brill', beggsCalc),
  ...makeEntry('wall-thickness-seamless', wallCalc),
  ...makeEntry('wall-thickness-welded', wallCalc),
];
