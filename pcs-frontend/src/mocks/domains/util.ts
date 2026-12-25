/**
 * MSW mock —— **冷却水 / 综合能耗**（dev-only）。
 *
 * ⚠️ util 种子数据（`utilSeedHeatExchange` / `utilSeedEnergySummary`）在
 *   `fixtures.ts`（与其它域共用）。
 */
import { http, HttpResponse } from "msw";

import { isAuthed, utilSeedEnergySummary, utilSeedHeatExchange } from "../fixtures";

export const utilHandlers = [
  // === P7-6B 冷却水子表 (R1 §7.2 9 类水) ===
  http.get('/api/v1/util/heat-exchange-items', ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    return HttpResponse.json(utilSeedHeatExchange);
  }),
  http.post('/api/v1/util/heat-exchange-items', async ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    const body = (await request.json()) as Record<string, unknown>;
    const created = {
      id: '00000000-0000-0000-0000-000000000099',
      project_id: String(body.project_id ?? ''),
      workspace_id: String(body.workspace_id ?? ''),
      equipment_tag: String(body.equipment_tag ?? 'CW-XXX'),
      steam_pressure_mpa_gauge: 0,
      steam_quality_pct: 0,
      return_condensate_pct: 0,
      temperature_class: 'LP',
      medium_type: body.medium_type ?? 'CIRCULATING_WATER',
      pressure_level: null,
      steam_consumption_t_h: Number(body.steam_consumption_t_h ?? 0),
      operating_hours_per_year: Number(body.operating_hours_per_year ?? 8000),
      annual_consumption_t: Number(body.annual_consumption_t ?? 0),
      source: 'MANUAL',
      sign_status: 'DRAFT',
    };
    return HttpResponse.json(created, { status: 201 });
  }),
  // === P7 Sprint 2 T5 综合能耗聚合 ===
  http.post('/api/v1/util/energy-summary/aggregate', async ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json({
      ...utilSeedEnergySummary,
      sign_status: 'DRAFT',
      business_year: Number(body.business_year ?? 2026),
      electricity_value_type: String(body.electricity_value_type ?? 'EQUIVALENT'),
    });
  }),
];
