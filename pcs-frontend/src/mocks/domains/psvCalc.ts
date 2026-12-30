/**
 * MSW mock —— PSV 批 A 五个入口（每入口 calculate / results POST / results GET）。
 *
 * - /api/v1/psv/breathing-valve
 * - /api/v1/psv/api2000-normal-venting
 * - /api/v1/psv/api2000-wetted-area
 * - /api/v1/psv/api2000-emergency
 * - /api/v1/psv/as1210-overpressure
 *
 * 响应字段与 OpenAPI 契约一致；同项目同位号保存 ⇒ 409 `PSV_TAG_CONFLICT`。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';
import { registerApprovalRecord } from './approvalStore';
import type {
  Api2000EmergencyCalcResponse,
  Api2000EmergencyResultResponse,
  Api2000NormalVentingCalcResponse,
  Api2000NormalVentingResultResponse,
  Api2000WettedAreaBlock,
  Api2000WettedAreaCalcResponse,
  Api2000WettedAreaResultResponse,
  As1210OverpressureCalcResponse,
  As1210OverpressureResultResponse,
  BreathingValveCalcResponse,
  BreathingValveResultResponse,
} from '../../api/psvCalcTypes';

const CALC_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

type Body = Record<string, unknown>;

let seq = 0;

function nextId(): string {
  seq += 1;
  return `00000000-0000-4000-8000-${String(910000 + seq).padStart(12, '0')}`;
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

const bool = (v: unknown, d: boolean): boolean =>
  typeof v === 'boolean' ? v : d;

const round = (v: number, digits = 3): number => {
  const f = 10 ** digits;
  return Math.round(v * f) / f;
};

function metaFields(body: Body): {
  id: string;
  project_id: string;
  workspace_id: string;
  tag_number: string;
  sign_status: string;
  record_hash: string;
  created_at: string;
  updated_at: string;
} {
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
      errorEnvelope('PSV_INPUT_ERROR', '必须给 project_id'),
      { status: 422 },
    );
  }
  if (typeof body.tag_number !== 'string' || !body.tag_number.trim()) {
    return HttpResponse.json(
      errorEnvelope('PSV_INPUT_ERROR', '必须给 tag_number'),
      { status: 422 },
    );
  }
  return null;
}

// ---------------------------------------------------------------------------
// 计算逻辑（mock 演示值）
// ---------------------------------------------------------------------------

function normalVentingFields(
  body: Body,
): Omit<Api2000NormalVentingCalcResponse, 'formula_ref'> {
  const outflow = num(body.max_liquid_outflow_m3_h, 50);
  const inflow = num(body.max_liquid_inflow_m3_h, 50);
  const flashAbove = bool(body.flash_point_above_37p8_c, true);
  const thermalInSelected =
    optNum(body.thermal_inbreathing_selected_m3_h) ?? 30;
  const thermalOutSelected =
    optNum(body.thermal_outbreathing_selected_m3_h) ?? 30;
  const normalIn = round(0.178 * Math.max(inflow, 0) + 0.5);
  const normalOut = round((flashAbove ? 1.07 : 2.02) * Math.max(outflow, 0));
  const thermalIn =
    optNum(body.thermal_inbreathing_selected_m3_h) ?? thermalInSelected;
  const thermalOut =
    optNum(body.thermal_outbreathing_selected_m3_h) ?? thermalOutSelected;
  const totalIn = round(normalIn + thermalIn);
  const totalOut = round(normalOut + thermalOut);
  return {
    normal_inbreathing_m3_h: normalIn,
    normal_outbreathing_m3_h: normalOut,
    thermal_inbreathing_m3_h: thermalInSelected,
    thermal_inbreathing_table_m3_h: round(thermalInSelected * 0.97),
    thermal_inbreathing_best_fit_m3_h: round(thermalInSelected * 1.02),
    thermal_inbreathing_selected_m3_h: thermalIn,
    thermal_outbreathing_m3_h: thermalOut,
    thermal_outbreathing_table_m3_h: round(thermalOut * 0.97),
    thermal_outbreathing_selected_m3_h: thermalOut,
    total_normal_inbreathing_m3_h: totalIn,
    total_normal_outbreathing_m3_h: totalOut,
    total_normal_venting_m3_h: Math.max(totalIn, totalOut),
    total_normal_venting_basis: totalIn >= totalOut ? 'inbreathing' : 'outbreathing',
  };
}

function breathingValveCalc(body: Body): BreathingValveCalcResponse {
  const fields = normalVentingFields(body);
  const pDesign = num(body.p_design_pa, 1000);
  const required = Math.max(
    fields.total_normal_inbreathing_m3_h,
    fields.total_normal_outbreathing_m3_h,
  );
  const capacity = 600;
  return {
    ...fields,
    venting_formula_ref: {
      normal_inbreathing: 'API2000_5.2.2',
      thermal_inbreathing: 'API2000_5.2.3',
      thermal_outbreathing: 'API2000_5.2.4',
    },
    pressure_setting_pa: round(pDesign * 0.9, 1),
    vacuum_setting_pa: round(-pDesign * 0.2, 1),
    recommended_size_inches: required <= capacity ? '4"' : '12"',
    inbreath_capacity_m3h: capacity,
    outbreath_capacity_m3h: capacity,
    required_inbreath_m3h: fields.total_normal_inbreathing_m3_h,
    required_outbreath_m3h: fields.total_normal_outbreathing_m3_h,
    capacity_sufficient: required <= capacity,
    valve_formula_ref: {
      sizing: 'API2000_SIZING',
      pressure_setting: 'API2000_5.2.3',
    },
  };
}

function wettedAreaCalc(
  block: Api2000WettedAreaBlock,
): Api2000WettedAreaCalcResponse {
  const tankType = block.tank_type;
  const diameterM = num(block.diameter_mm, 2400) / 1000;
  const shellM = num(block.shell_length_mm, 6000) / 1000;
  let shell: number;
  let head: number;
  if (tankType === 'SPHERE') {
    const area = round(Math.PI * diameterM * diameterM, 4);
    shell = area;
    head = 0;
  } else {
    shell = round(Math.PI * diameterM * shellM, 4);
    head = round((Math.PI * diameterM * diameterM) / 2, 4);
  }
  const total = round(shell + head, 4);
  return {
    wetted_area_m2: total,
    shell_wetted_area_m2: shell,
    head_wetted_area_m2: head,
    wetted_to_9140_m2: round(shell * 0.75, 4),
    total_75pct_m2: round(total * 0.75, 4),
    sphere_55pct_m2: tankType === 'SPHERE' ? round(total * 0.55, 4) : null,
    method: 'API2000_GEOMETRY',
    formula_ref: {
      shell: 'API2000_GEOMETRY_SHELL',
      head: 'API2000_GEOMETRY_HEAD',
    },
  };
}

function blockFromBody(body: Body): Api2000WettedAreaBlock {
  return {
    tank_type: (str(body.tank_type, 'HORIZONTAL') as Api2000WettedAreaBlock['tank_type']),
    diameter_mm: num(body.diameter_mm, 2400),
    shell_length_mm: num(body.shell_length_mm, 6000),
    elevation_mm: num(body.elevation_mm, 0),
    head_type: (str(body.head_type, 'FLAT') as Api2000WettedAreaBlock['head_type']),
    base_exposed_pct: num(body.base_exposed_pct, 0),
  };
}

function emergencyCalc(body: Body): Api2000EmergencyCalcResponse {
  const block = body.wetted_area as Api2000WettedAreaBlock | null | undefined;
  const geo = block && typeof block === 'object' ? wettedAreaCalc(block) : null;
  const area = geo ? geo.wetted_area_m2 : num(body.relief_wetted_area_m2, 10);
  const requiredW = round(area * 43192, 2);
  const requiredM3h = round(requiredW / 1e6, 3);
  return {
    wetted_area_m2: geo?.wetted_area_m2 ?? null,
    shell_wetted_area_m2: geo?.shell_wetted_area_m2 ?? null,
    head_wetted_area_m2: geo?.head_wetted_area_m2 ?? null,
    wetted_to_9140_m2: geo?.wetted_to_9140_m2 ?? null,
    total_75pct_m2: geo?.total_75pct_m2 ?? null,
    sphere_55pct_m2: geo?.sphere_55pct_m2 ?? null,
    wetted_area_method: geo?.method ?? null,
    wetted_area_formula_ref: geo?.formula_ref ?? null,
    required_relief_rate_w: requiredW,
    required_relief_rate_m3_h: requiredM3h,
    air_equivalent_nm3_h: round(requiredM3h * 3.6, 3),
    scenario_used: str(body.scenario, 'FIRE'),
    formula_used: geo ? 'API2000_EMERGENCY_WITH_AREA' : 'API2000_EMERGENCY',
    imperial_conversion: bool(body.imperial_units, false)
      ? { required_w_btu_h: round(requiredW * 3.412142, 2) }
      : null,
    relief_formula_ref: {
      scenario: str(body.scenario, 'FIRE'),
      api: 'API2000',
    },
  };
}

function as1210Calc(body: Body): As1210OverpressureCalcResponse {
  const factor = num(body.relief_as1210_pressure_factor, 1.1);
  const rupture = num(body.relief_tube_rupture_mass_kg_s, 0.5);
  const reliefCapacity = round(rupture * factor * 1.2, 4);
  const fireArea = num(body.fire_wetted_area_m2, 0);
  const fireLatent = num(body.fire_latent_heat_kj_kg, 0);
  const fireMf =
    fireArea > 0 && fireLatent > 0
      ? round((fireArea * 43192) / (fireLatent * 1000), 4)
      : 0;
  const basis = str(body.capacity_basis, 'max');
  const selected =
    basis === 'relief_sizing'
      ? reliefCapacity
      : basis === 'fire_case'
        ? fireMf
        : Math.max(reliefCapacity, fireMf);
  return {
    relief_required_set_pressure_kpa: round(num(body.relief_mawp_kpa, 1000) * factor, 2),
    relief_required_relief_capacity_kg_s: reliefCapacity,
    relief_as_standard: 'AS1210_8.1',
    relief_pressure_factor: factor,
    relief_imperial_conversion: bool(body.relief_imperial_units, false)
      ? { capacity_lb_h: round(selected * 7936.64, 2) }
      : null,
    relief_formula_ref: {
      standard: 'AS1210',
      pressure_factor: factor,
      scenario: str(body.relief_scenario, 'FIRE_CASE'),
    },
    fire_case_required_mass_flow_kg_s: fireMf,
    fire_case_formula_ref: {
      standard: str(body.fire_case_standard, 'API_521'),
      wetted_area_m2: fireArea,
    },
    capacity_basis: basis,
    selected_capacity_kg_s: selected,
  };
}

// ---------------------------------------------------------------------------
// 内存记录存储（按入口）
// ---------------------------------------------------------------------------

function makeStore<T extends { project_id: string; tag_number: string }>() {
  const items: T[] = [];
  return {
    items,
    hasConflict(projectId: string, tag: string): boolean {
      return items.some(
        (i) => i.project_id === projectId && i.tag_number === tag,
      );
    },
    push(item: T): void {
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

const breathingStore = makeStore<BreathingValveResultResponse>();
const normalVentingStore = makeStore<Api2000NormalVentingResultResponse>();
const wettedAreaStore = makeStore<Api2000WettedAreaResultResponse>();
const emergencyStore = makeStore<Api2000EmergencyResultResponse>();
const as1210Store = makeStore<As1210OverpressureResultResponse>();

function listResponse<T>(
  store: ReturnType<typeof makeStore<T & { project_id: string; tag_number: string }>>,
  request: Request,
): Response {
  const url = new URL(request.url);
  const projectId = url.searchParams.get('project_id');
  if (!projectId) {
    return HttpResponse.json(
      errorEnvelope('PSV_INPUT_ERROR', '必须给 project_id'),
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
      'PSV_TAG_CONFLICT',
      `位号 ${tag} 在该项目内已存在（同项目位号唯一）`,
    ),
    { status: 409 },
  );
}

// ---------------------------------------------------------------------------
// 1. 呼吸阀选型
// ---------------------------------------------------------------------------

export const psvCalcHandlers = [
  http.post('/api/v1/psv/breathing-valve/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    return HttpResponse.json(breathingValveCalc(body), { status: 200 });
  }),
  http.post('/api/v1/psv/breathing-valve/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const tag = str(body.tag_number, '');
    const projectId = str(body.project_id, '');
    if (breathingStore.hasConflict(projectId, tag)) {
      return conflictResponse(tag);
    }
    const rec: BreathingValveResultResponse = {
      ...metaFields(body),
      ...breathingValveCalc(body),
      tank_capacity_m3: optNum(body.tank_capacity_m3),
      max_liquid_outflow_m3_h: optNum(body.max_liquid_outflow_m3_h),
      max_liquid_inflow_m3_h: optNum(body.max_liquid_inflow_m3_h),
      flash_point_above_37p8_c: bool(body.flash_point_above_37p8_c, true),
      input_thermal_inbreathing_selected_m3_h: optNum(
        body.thermal_inbreathing_selected_m3_h,
      ),
      input_thermal_outbreathing_selected_m3_h: optNum(
        body.thermal_outbreathing_selected_m3_h,
      ),
      p_design_pa: optNum(body.p_design_pa),
    };
    breathingStore.push(rec);
    registerApprovalRecord('BreathingValveResult', rec);
    return HttpResponse.json(rec, { status: 201 });
  }),
  http.get('/api/v1/psv/breathing-valve/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(breathingStore, request);
  }),

  // -------------------------------------------------------------------------
  // 2. API 2000 正常/热呼吸
  // -------------------------------------------------------------------------
  http.post('/api/v1/psv/api2000-normal-venting/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const res: Api2000NormalVentingCalcResponse = {
      ...normalVentingFields(body),
      formula_ref: {
        normal_inbreathing: 'API2000_5.2.2',
        thermal_inbreathing: 'API2000_5.2.3',
        thermal_outbreathing: 'API2000_5.2.4',
      },
    };
    return HttpResponse.json(res, { status: 200 });
  }),
  http.post('/api/v1/psv/api2000-normal-venting/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const tag = str(body.tag_number, '');
    const projectId = str(body.project_id, '');
    if (normalVentingStore.hasConflict(projectId, tag)) {
      return conflictResponse(tag);
    }
    const rec: Api2000NormalVentingResultResponse = {
      ...metaFields(body),
      ...normalVentingFields(body),
      formula_ref: {
        normal_inbreathing: 'API2000_5.2.2',
        thermal_inbreathing: 'API2000_5.2.3',
        thermal_outbreathing: 'API2000_5.2.4',
      },
      tank_capacity_m3: optNum(body.tank_capacity_m3),
      max_liquid_outflow_m3_h: optNum(body.max_liquid_outflow_m3_h),
      max_liquid_inflow_m3_h: optNum(body.max_liquid_inflow_m3_h),
      flash_point_above_37p8_c: bool(body.flash_point_above_37p8_c, true),
      input_thermal_inbreathing_selected_m3_h: optNum(
        body.thermal_inbreathing_selected_m3_h,
      ),
      input_thermal_outbreathing_selected_m3_h: optNum(
        body.thermal_outbreathing_selected_m3_h,
      ),
    };
    normalVentingStore.push(rec);
    registerApprovalRecord('Api2000NormalVentingResult', rec);
    return HttpResponse.json(rec, { status: 201 });
  }),
  http.get('/api/v1/psv/api2000-normal-venting/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(normalVentingStore, request);
  }),

  // -------------------------------------------------------------------------
  // 3. API 2000 润湿面积
  // -------------------------------------------------------------------------
  http.post('/api/v1/psv/api2000-wetted-area/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    return HttpResponse.json(wettedAreaCalc(blockFromBody(body)), {
      status: 200,
    });
  }),
  http.post('/api/v1/psv/api2000-wetted-area/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const tag = str(body.tag_number, '');
    const projectId = str(body.project_id, '');
    if (wettedAreaStore.hasConflict(projectId, tag)) {
      return conflictResponse(tag);
    }
    const block = blockFromBody(body);
    const rec: Api2000WettedAreaResultResponse = {
      ...metaFields(body),
      ...wettedAreaCalc(block),
      tank_type: block.tank_type,
      diameter_mm: block.diameter_mm,
      shell_length_mm: block.shell_length_mm,
      elevation_mm: block.elevation_mm,
      head_type: block.head_type,
      base_exposed_pct: block.base_exposed_pct,
    };
    wettedAreaStore.push(rec);
    registerApprovalRecord('Api2000WettedAreaResult', rec);
    return HttpResponse.json(rec, { status: 201 });
  }),
  http.get('/api/v1/psv/api2000-wetted-area/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(wettedAreaStore, request);
  }),

  // -------------------------------------------------------------------------
  // 4. API 2000 紧急泄放
  // -------------------------------------------------------------------------
  http.post('/api/v1/psv/api2000-emergency/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    return HttpResponse.json(emergencyCalc(body), { status: 200 });
  }),
  http.post('/api/v1/psv/api2000-emergency/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const tag = str(body.tag_number, '');
    const projectId = str(body.project_id, '');
    if (emergencyStore.hasConflict(projectId, tag)) {
      return conflictResponse(tag);
    }
    const block = body.wetted_area as Api2000WettedAreaBlock | null | undefined;
    const hasBlock = Boolean(block && typeof block === 'object');
    const geoBlock = hasBlock && block ? blockFromBody(block as Body) : null;
    const rec: Api2000EmergencyResultResponse = {
      ...metaFields(body),
      ...emergencyCalc(body),
      tank_type: geoBlock?.tank_type ?? null,
      diameter_mm: geoBlock?.diameter_mm ?? null,
      shell_length_mm: geoBlock?.shell_length_mm ?? null,
      elevation_mm: geoBlock?.elevation_mm ?? null,
      head_type: geoBlock?.head_type ?? null,
      base_exposed_pct: geoBlock?.base_exposed_pct ?? null,
      tank_volume_m3: optNum(body.tank_volume_m3),
      relief_wetted_area_m2: optNum(body.relief_wetted_area_m2),
      design_pressure_kpa: optNum(body.design_pressure_kpa),
      vacuum_pressure_kpa: optNum(body.vacuum_pressure_kpa),
      fire_heat_input_w: optNum(body.fire_heat_input_w),
      environment_factor: optNum(body.environment_factor),
      scenario: str(body.scenario, 'FIRE'),
      imperial_units: bool(body.imperial_units, false),
      latent_heat_kj_kg: optNum(body.latent_heat_kj_kg),
      relieving_temp_c: optNum(body.relieving_temp_c),
      molecular_weight_g_mol: optNum(body.molecular_weight_g_mol),
    };
    emergencyStore.push(rec);
    registerApprovalRecord('Api2000EmergencyResult', rec);
    return HttpResponse.json(rec, { status: 201 });
  }),
  http.get('/api/v1/psv/api2000-emergency/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(emergencyStore, request);
  }),

  // -------------------------------------------------------------------------
  // 5. AS 1210/1797 超压
  // -------------------------------------------------------------------------
  http.post('/api/v1/psv/as1210-overpressure/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    return HttpResponse.json(as1210Calc(body), { status: 200 });
  }),
  http.post('/api/v1/psv/as1210-overpressure/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const invalid = validatePersistBody(body);
    if (invalid) return invalid;
    const tag = str(body.tag_number, '');
    const projectId = str(body.project_id, '');
    if (as1210Store.hasConflict(projectId, tag)) {
      return conflictResponse(tag);
    }
    const rec: As1210OverpressureResultResponse = {
      ...metaFields(body),
      ...as1210Calc(body),
      relief_mawp_kpa: optNum(body.relief_mawp_kpa),
      relief_tube_rupture_mass_kg_s: optNum(body.relief_tube_rupture_mass_kg_s),
      relief_control_valve_failure_mode: str(
        body.relief_control_valve_failure_mode,
        'AIR_FAIL',
      ),
      relief_fire_case_wetted_area_m2: optNum(body.relief_fire_case_wetted_area_m2),
      relief_as1210_pressure_factor: optNum(body.relief_as1210_pressure_factor),
      relief_scenario: str(body.relief_scenario, 'FIRE_CASE'),
      relief_environment_factor: optNum(body.relief_environment_factor),
      relief_delta_h_vap_kj_kg: optNum(body.relief_delta_h_vap_kj_kg),
      relief_use_xls_convention: bool(body.relief_use_xls_convention, false),
      relief_fire_case_coefficient: optNum(body.relief_fire_case_coefficient),
      relief_fire_case_exponent: optNum(body.relief_fire_case_exponent),
      relief_fire_case_standard: str(body.relief_fire_case_standard, 'API_521'),
      relief_imperial_units: bool(body.relief_imperial_units, false),
      fire_wetted_area_m2: optNum(body.fire_wetted_area_m2),
      fire_latent_heat_kj_kg: optNum(body.fire_latent_heat_kj_kg),
      fire_environment_factor_F: optNum(body.fire_environment_factor_F),
      fire_case_standard: str(body.fire_case_standard, 'API_521'),
      fire_m_gas_stored_kg: optNum(body.fire_m_gas_stored_kg),
      fire_c_w_kj_per_m3_k: optNum(body.fire_c_w_kj_per_m3_k),
      fire_t_wall_m: optNum(body.fire_t_wall_m),
      fire_t_o_k: optNum(body.fire_t_o_k),
      fire_t_r_k: optNum(body.fire_t_r_k),
      fire_m_p_prime_kg_s: optNum(body.fire_m_p_prime_kg_s),
    };
    as1210Store.push(rec);
    registerApprovalRecord('As1210OverpressureResult', rec);
    return HttpResponse.json(rec, { status: 201 });
  }),
  http.get('/api/v1/psv/as1210-overpressure/results', ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    return listResponse(as1210Store, request);
  }),
];
