/**
 * MSW mock —— **资产版本历史**（RevTimeline · dev-only）。
 *
 * ⚠️ 该端点**没有契约可漂移**（不在 OpenAPI 里）—— mock-only。
 */
import { http, HttpResponse } from "msw";

import { isAuthed, seedRevisions } from "../fixtures";

export const assetVersionHandlers = [
  // === 资产版本历史（RevTimeline）===
  http.get("/api/v1/config/assets/:asset_id/revisions", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedRevisions.filter((r) => r.asset_id === params.asset_id));
  }),
];
