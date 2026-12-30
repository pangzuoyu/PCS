/**
 * MSW mock —— **计算类端点**（dev-only）。
 *
 * ⚠️ **注册顺序即语义**（MSW「先匹配先赢」）：本组内部的相对顺序
 *   （PSV → `...heatHandlers` → vessel → sep-equip → heating-value →
 *   psychro → merkel → cv）**必须原样保留**。
 */
import { http, HttpResponse } from "msw";

import type { PsvResultBody } from "../../types/psv";

import { heatHandlers } from "../heat";
import {
  isAuthed,
  mockMerkelResponse,
  mockPsvCalculateResult,
  mockPsvStandardProfile,
  type CvCalculateResponse,
  type HeatingValueCalcResponse,
  type SaturationWaterContentResponse,
  type SepEquipCalculateResponse,
  type VesselCalculateResponse,
} from "../fixtures";

const vesselFullResponse = (tagNumber?: string): VesselCalculateResponse => ({
  calc_id: "00000000-0000-0000-0000-000000000000",
  calc_type: "VESSEL",
  record_hash: "msw-vessel-hash",
  stream_id: "00000000-0000-0000-0000-000000000001",
  lineage_ids: [],
  result: {
    mock: true,
    source: "msw",
    tag_number: tagNumber ?? "V-001",
    sizing: {
      V_max_ms: 0.1,
      D_min_m: 0.8,
      liquid_volume_m3: 1.2,
      vessel_type: "VERTICAL",
      K_factor_ms: 0.1,
      residence_time_min: 10,
      check_result: "OK",
      confidence: "HIGH",
    },
    hydraulics: {
      empty_time_s: 120,
      overflow_ok: true,
      level_volume_curve_json: "[]",
      vent_capacity_m3_s: 0.05,
      applicable_orientation: "vertical",
    },
    sizing_spec: null,
  },
  outlet_stream_id: "00000000-0000-0000-0000-000000000088",
  outlet_stream_name: `S-VESSEL-${tagNumber ?? "V-001"}-MSW`,
});

const sepFullResponse = (tagNumber?: string): SepEquipCalculateResponse => ({
  calc_id: "00000000-0000-0000-0000-000000000000",
  calc_type: "SEP_EQUIP",
  record_hash: "msw-sep-hash",
  stream_id: "00000000-0000-0000-0000-000000000001",
  lineage_ids: [],
  result: {
    mock: true,
    source: "msw",
    tag_number: tagNumber ?? "S-001",
    settling_velocity_ms: 0.02,
    re_particle: 1.5,
    region: "INTERMEDIATE",
    chamber_length_m: 2.4,
    chamber_width_m: 1.2,
    separator_type: "GRAVITY",
  },
  outlet_stream_id: "00000000-0000-0000-0000-000000000088",
  outlet_stream_name: `S-SEP-${tagNumber ?? "S-001"}-MSW`,
});

export const calcHandlers = [
  // === P5-3 PSV 计算（只算不落库）===
  http.post("/api/v1/psv/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as {
      relief_scenario?: string;
      line_params?: Record<string, number>;
    };
    const scenario = body.relief_scenario ?? "FIRE";
    const scenarioParams = (body as { scenario_params?: Record<string, unknown> }).scenario_params ?? {};
    if (scenario === "VOLATILE_INGRESS") {
      return HttpResponse.json(
        { code: "PSV_RUPTURE_DISC_REQUIRED", message: "HG/T 20570.2 §7.0.7 应设置爆破片" },
        { status: 422 },
      );
    }
    if (scenario === "REACTION_RUNAWAY" && !(scenarioParams.has_validated_kinetics && scenarioParams.owner_and_constructor_approved)) {
      return HttpResponse.json(
        { code: "PSV_RUPTURE_DISC_REQUIRED", message: "HG/T 20570.2 §7.0.9 应设置爆破片" },
        { status: 422 },
      );
    }
    const base = mockPsvCalculateResult.result as unknown as PsvResultBody;
    const baseLine = base.line_pressure_drop!;
    const liquidScenarios = new Set([
      "THERMAL_EXPANSION",
      "CLOSED_VALVE",
      "CV_FAILURE",
      "EXCESSIVE_HEAT_INPUT",
      "TUBE_RUPTURE",
    ]);
    const phase = liquidScenarios.has(scenario) ? "LIQUID" : base.relief_area.phase;
    const factor = scenario === "FIRE" ? 1 : 2.5;
    const hgClauseByScenario: Record<string, string> = {
      CLOSED_VALVE: "HG/T 20570.2 §7.0.1",
      COOLING_FAILURE: "HG/T 20570.2 §7.0.2",
      POWER_FAILURE: "HG/T 20570.2 §7.0.3",
      NON_CONDENSABLE: "HG/T 20570.2 §7.0.4.1",
      CV_FAILURE: "HG/T 20570.2 §7.0.5",
      EXCESSIVE_HEAT_INPUT: "HG/T 20570.2 §7.0.6",
      TUBE_RUPTURE: "HG/T 20570.2 §7.0.8",
      REACTION_RUNAWAY: "HG/T 20570.2 §7.0.9.2",
    };
    const isHgScenario = scenario in hgClauseByScenario;
    const area = base.relief_area.area_required_m2 * factor;
    const actualArea = base.orifice.actual_area_m2 * factor;
    const lineParams = { ...baseLine.params, ...(body.line_params ?? {}) };
    const inlet = {
      ...baseLine.inlet,
      length_m: lineParams.inlet_length_m,
      fittings_k: lineParams.inlet_fittings_k,
    };
    const outlet = {
      ...baseLine.outlet,
      length_m: lineParams.outlet_length_m,
      fittings_k: lineParams.outlet_fittings_k,
    };
    const result = {
      ...base,
      relief_scenario: scenario,
      relief_case: { ...base.relief_case, scenario },
      aggregate: { ...base.aggregate, dominant_scenario: scenario },
      relief_area: {
        ...base.relief_area,
        area_required_m2: area,
        phase,
        medium: phase,
      },
      orifice: { ...base.orifice, actual_area_m2: actualArea, required_area_m2: area },
      line_pressure_drop: {
        ...baseLine,
        fluid_phase: phase,
        inlet,
        outlet,
        params: lineParams,
      },
      relief_pressure_pa: base.relief_pressure_pa ?? base.set_pressure_pa * 1.1,
      formula_ref_json: {
        ...base.formula_ref_json,
        dominant_scenario: scenario,
        fire_case_or_other: {
          standard: isHgScenario ? "HG_T_20570.2" : "API_521",
          version: isHgScenario ? "1995" : "7th",
          clause: isHgScenario
            ? hgClauseByScenario[scenario]
            : scenario === "FIRE"
              ? "§4.4.13.2.4.2 Eq.7/8"
              : "§4.4.12 Eq.2",
        },
      },
    };
    return HttpResponse.json({ result }, { status: 200 });
  }),

  // === P5-3 PSV 保存结果（入库 + 生成出口流）===
  http.post("/api/v1/psv/results", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { relief_scenario?: string };
    const scenario = body.relief_scenario ?? "FIRE";
    const base = mockPsvCalculateResult.result as unknown as PsvResultBody;
    return HttpResponse.json(
      {
        ...mockPsvCalculateResult,
        result: {
          ...base,
          relief_scenario: scenario,
          relief_case: base.relief_case ? { ...base.relief_case, scenario } : undefined,
          aggregate: { ...base.aggregate, dominant_scenario: scenario },
          relief_pressure_pa: base.relief_pressure_pa ?? base.set_pressure_pa * 1.1,
      formula_ref_json: {
        ...base.formula_ref_json,
        dominant_scenario: scenario,
        fire_case_or_other: {
          standard: scenario === "FIRE" ? "API_521" : "API_521",
          version: "7th",
          clause: scenario === "FIRE" ? "§4.4.13.2.4.2 Eq.7/8" : "§4.4.12 Eq.2",
        },
      },
        },
      },
      { status: 201 },
    );
  }),

  // === P5-3 PSV 项目标准配置 GET ===
  http.get("/api/v1/projects/:project_id/psv/standard-profile", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(mockPsvStandardProfile);
  }),

  // === P5-3 PSV 项目标准配置 POST ===
  http.post("/api/v1/projects/:project_id/psv/standard-profile", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as {
      profile_code?: string;
      approval_json?: Record<string, unknown>;
      approved_by?: string;
    };
    if (body.profile_code === "CUSTOM" && (!body.approval_json || !body.approved_by)) {
      return HttpResponse.json(
        { code: "PSV_INPUT_ERROR", message: "CUSTOM 必须填 approval_json + approved_by", detail: null, trace_id: "" },
        { status: 422 },
      );
    }
    return HttpResponse.json(
      {
        ...mockPsvStandardProfile,
        profile_code: body.profile_code ?? "API",
      },
      { status: 201 },
    );
  }),

  // === P5-4 HEAT handlers（import + detail + weight-estimate）===
  //    单一来源：src/mocks/heat.ts（防 P5c MEDIUM 双份维护漂移）
  ...heatHandlers,

  // === MSW-VESSEL-SEPEQUIP-MISSING — HIGH P5-3 fe — 补 vessel/sep-equip
  // mock 让前端 MSW 模式与后端契约对齐，避免 per-batch QA 假阴性 ===
  http.post("/api/v1/vessel/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { tag_number?: string };
    const full = vesselFullResponse(body.tag_number);
    return HttpResponse.json({ result: full.result }, { status: 200 });
  }),

  http.post("/api/v1/vessel/results", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { tag_number?: string };
    return HttpResponse.json(vesselFullResponse(body.tag_number), { status: 201 });
  }),

  http.post("/api/v1/sep-equip/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { tag_number?: string };
    const full = sepFullResponse(body.tag_number);
    return HttpResponse.json({ result: full.result }, { status: 200 });
  }),

  http.post("/api/v1/sep-equip/results", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { tag_number?: string };
    return HttpResponse.json(sepFullResponse(body.tag_number), { status: 201 });
  }),

  // === P6-5 前端补课：3 计算端点（heating-value / saturation-water-content / cv）===
  //    固定 demo 输出（与 vessel/calculate 同模式），页面测试用 vi.mock 不走这里。
  http.post("/api/v1/common/heating-value/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const res: HeatingValueCalcResponse = {
      feed_mw_kg_per_kmol: 17.4,
      hhv_mj_per_sm3: 41.6,
      hhv_btu_per_scf: 1116,
      lhv_mj_per_sm3: 37.5,
      lhv_btu_per_scf: 1006,
      stoichiometric_air_sm3_per_sm3: 9.85,
      flue_gas_sm3_per_sm3: 10.6,
      flue_gas_composition: { CO2: 0.087, H2O: 0.173, SO2: 0.0, N2: 0.73, O2: 0.0 },
      flue_gas_mw_kg_per_kmol: 27.6,
      combustion_products_sm3_per_sm3: 9.1998,
      combustion_products_mw_kg_per_kmol: 31.111,
      combustion_products_composition: {
        CO2: 0.492535539,
        H2O: 0.4950831366,
        N2: 0.00388933236,
        SO2: 0.003396796821,
        Cl2: 0.00169839841,
        He: 0.00169839841,
        HCl: 0.00169839841,
        Ar: 0,
      },
      // ⚠️ formula_ref 契约是 {[key: string]: string} —— 原来塞的 mock: true
      // 是 boolean，真后端下同一个键是字符串。
      formula_ref: { "74-82-8": "GPSA_23-2", mock: "true" },
    };
    return HttpResponse.json(res, { status: 200 });
  }),

  http.post("/api/v1/psychro/saturation-water-content/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const res: SaturationWaterContentResponse = {
      saturation_w_kg_kg: 0.0201,
      saturation_w_mg_sm3: 24700,
      saturation_w_lb_per_mmscf: 1310,
      saturation_T_c: 25.0,
      temperature_out_of_range: false,
      warning_message: null,
      acidic_gas_correction_applied: false,
      acidic_gas_correction_factor: 1.0,
      formula_ref: "ASHRAE_RP-1845_CoolProp",
      // ⚠️ 批 O · TODO-268：基准大气压 + 来源（真后端按「显式 > 项目 BEDD > 标准」给）
      atmosphere_pa: 101325,
      atmosphere_source: "STANDARD",
    };
    return HttpResponse.json(res, { status: 200 });
  }),

  // === 批 R · TODO-270：冷却塔 Merkel 冷却数（契约端点 · POST）===
  http.post("/api/v1/cool-tower/merkel", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as {
      project_id?: string;
      t1_c?: number;
      t2_c?: number;
      ia_kj_kg?: number;
    };
    // ⚠️ 照后端口径：t1 ≤ t2 ⇒ 422 MERKEL_INPUT_ERROR
    if (!body.project_id) {
      return HttpResponse.json(
        { code: "MERKEL_INPUT_ERROR", message: "project_id 必填", detail: null, trace_id: "" },
        { status: 422 },
      );
    }
    if (body.t1_c !== undefined && body.t2_c !== undefined && body.t1_c <= body.t2_c) {
      return HttpResponse.json(
        {
          code: "MERKEL_INPUT_ERROR",
          message: "进水温度 t1_c 必须大于出水温度 t2_c",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    return HttpResponse.json(mockMerkelResponse, { status: 200 });
  }),

  http.post("/api/v1/cv/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as {
      fluid_phase?: string;
      Q_Nm3h?: number | null;
      M?: number | null;
      Z?: number | null;
      gamma?: number | null;
      dP_pa?: number | null;
    };
    // ⚠️ **TWO_PHASE 与 GAS 同分支**（后端 `cv_engine`：非 LIQUID ⇒ 气相）
    // ⇒ ⇒ ⇒ mock 必须与后端**同口径** ⇒ ⇒ ⇒ 否则前端在 mock 下「能算」、
    // ⇒ ⇒ ⇒ 真后端 422（口径漂移）。
    const isLiquid = body.fluid_phase === "LIQUID";
    // ⚠️ **气相必填参数**（TODO-274 · 清理计划 §1.4）⇒ ⇒ ⇒ 缺一个就 422
    // ⇒ ⇒ ⇒ 与后端 `app/services/cv/cv_phase_rules.py` 同口径。
    if (!isLiquid) {
      const missing = (['Q_Nm3h', 'M', 'Z', 'gamma', 'dP_pa'] as const).filter(
        (k) => body[k] == null,
      );
      if (missing.length > 0) {
        return HttpResponse.json(
          {
            code: "CV_INVALID_INPUT",
            message: `${body.fluid_phase ?? 'GAS'} 路径缺少必填参数：${missing.join('、')}`,
            detail: null,
            trace_id: "",
          },
          { status: 422 },
        );
      }
    }
    const computed = {
      fluid_phase: body.fluid_phase ?? "LIQUID",
      Cv_calculated: 42.5,
      Cv_selected: 50,
      choked: false,
      cavitation: false,
      flashing: isLiquid,
      noise_sil_db: 72.4,
      // P6-4 C-24 三新字段：仅 LIQUID 路径填充（GAS 保持 null）
      fl: isLiquid ? 0.85 : null,
      flash_steam_rate_kg_s: isLiquid ? 0.0042 : null,
      masonelian_model: isLiquid ? "MASONELIAN_1973" : null,
      // ⚠️ **近似说明**（TODO-274）—— TWO_PHASE 走气相近似分支 ⇒ 必须标注
      approximation_note:
        body.fluid_phase === "TWO_PHASE"
          ? "两相流（TWO_PHASE）当前按**气相近似分支**计算（IEC 60534-2-1 §6.3 单相气体公式）⇒ 结果为**近似值**；两相流详细法待 P6+"
          : null,
      standard_profile_code: "IEC_60534",
      design_stage: "BASIC",
    };
    return HttpResponse.json(computed, { status: 200 });
  }),

  http.post("/api/v1/cv/results", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as { fluid_phase?: string };
    const isLiquid = body.fluid_phase === "LIQUID";
    const res: CvCalculateResponse = {
      cv_result_id: "00000000-0000-0000-0000-0000000000c7",
      tag_number: "CV-0001",
      fluid_phase: body.fluid_phase ?? "LIQUID",
      Cv_calculated: 42.5,
      Cv_selected: 50,
      choked: false,
      cavitation: false,
      flashing: isLiquid,
      noise_sil_db: 72.4,
      fl: isLiquid ? 0.85 : null,
      flash_steam_rate_kg_s: isLiquid ? 0.0042 : null,
      masonelian_model: isLiquid ? "MASONELIAN_1973" : null,
      approximation_note:
        body.fluid_phase === "TWO_PHASE"
          ? "两相流（TWO_PHASE）当前按**气相近似分支**计算（IEC 60534-2-1 §6.3 单相气体公式）⇒ 结果为**近似值**；两相流详细法待 P6+"
          : null,
      standard_profile_code: "IEC_60534",
      design_stage: "BASIC",
      record_hash: "msw-cv-hash",
      outlet_stream_id: "00000000-0000-0000-0000-0000000000c8",
    };
    return HttpResponse.json(res, { status: 201 });
  }),
];
