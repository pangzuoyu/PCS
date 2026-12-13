/**
 * MSW mock —— **结果记录**（GET / POST / PATCH，dev-only）。
 *
 * ⚠️ **偏移参数名两种拼法**（后端实测）：`offset`（cool-tower / flare /
 *   psychro）vs `skip`（filtration / open-channel / cost-est）⇒ mock 两种都认。
 */
import { http, HttpResponse } from "msw";

import {
  seedCostEstResults,
  seedFiltrationResults,
  seedFlareResults,
  seedOpenChannelResults,
  seedPsychroResults,
} from "../seed/results";
import {
  coolTowerResultStore,
  costEstResultStore,
  filtrationResultStore,
  flareResultStore,
  openChannelResultStore,
  psychroResultStore,
} from "../store";
import {
  buildCoolTowerResult,
  conflictByScenario,
  isAuthed,
  mockMerkelResponse,
} from "../fixtures";

export const resultRecordHandlers = [
  // === P9B-1 结果记录（SPEC §6.21）===
  //
  // ⚠️ **响应体取契约类型**（seed 已用 `satisfies components['schemas'][...]`
  // 标注）⇒ 形状对不上契约时**编译期**就红（bug-2040 的正确修法）。
  //
  // ⚠️ **偏移参数名两种拼法**（后端实测）：`offset`（cool-tower / flare /
  // psychro）vs `skip`（filtration / open-channel / cost-est）⇒ mock 两种都认。

  http.get("/api/v1/cool-tower/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ **读 store 而不是 seed**（批 S2l · TODO-277）⇒ ⇒ ⇒ POST 存进去的行
    //    **立刻能读回来** ⇒ ⇒ ⇒ 「保存后到列表页看到新行」在 mock 通道也成立。
    return HttpResponse.json({
      items: coolTowerResultStore,
      total: coolTowerResultStore.length,
      offset: 0,
      limit: 100,
    });
  }),

  // === 批 S2k：冷却塔结果落库（POST）===
  //
  // ⚠️ **口径照后端**（批 S2j · TODO-271 + 批 S2k · D5）：
  // - 必填字段缺 ⇒ **422**
  // - **同项目同位号** ⇒ **409** `COOL_TOWER_RESULT_TAG_DUPLICATE`（**一行都不落**）
  // - merkel 入参**不成组** ⇒ **422** `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`
  // - 提交的 `merkel_integral` 与重算值不一致 ⇒ **409** `COOL_TOWER_MERKEL_MISMATCH`
  // ⚠️ **重算值 = `mockMerkelResponse.kav_l`**（后端同口径的常量）⇒ ⇒ ⇒
  // mock 通道上「计算 → 存为结果」能走通，真库也能走通（同值 ⇒ 比得过）。
  http.post("/api/v1/cool-tower/results", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as Record<string, unknown>;
    const required = [
      "project_id",
      "workspace_id",
      "tag_number",
      "standard_profile_code",
      "calc_type",
      "sign_status",
    ];
    for (const key of required) {
      if (body[key] === undefined || body[key] === null || body[key] === "") {
        return HttpResponse.json(
          { code: "COOL_TOWER_INPUT_ERROR", message: `${key} 必填`, detail: null, trace_id: "" },
          { status: 422 },
        );
      }
    }
    // ⚠️ **位号项目内唯一**（DB 上真的有唯一约束 ⇒ mock 也要挡住）
    const dup = coolTowerResultStore.find(
      (r) => r.project_id === body.project_id && r.tag_number === body.tag_number,
    );
    if (dup) {
      return HttpResponse.json(
        {
          code: "COOL_TOWER_RESULT_TAG_DUPLICATE",
          message: `位号 ${String(body.tag_number)} 在本项目已存在（同一项目内位号唯一）`,
          detail: null,
          trace_id: "",
        },
        { status: 409 },
      );
    }
    // ⚠️ merkel 口径（批 S2j）
    const merkelKeys = ["merkel_t1_c", "merkel_t2_c", "merkel_ia_kj_kg", "merkel_l_g_ratio"];
    const touched =
      body.merkel_integral !== undefined && body.merkel_integral !== null
        ? true
        : merkelKeys.some((k) => body[k] !== undefined && body[k] !== null);
    if (touched) {
      const missing = merkelKeys.filter((k) => body[k] === undefined || body[k] === null);
      if (missing.length > 0) {
        return HttpResponse.json(
          {
            code: "COOL_TOWER_MERKEL_INPUTS_INCOMPLETE",
            message: `Merkel 入参不成组（缺 ${missing.join(", ")}）`,
            detail: null,
            trace_id: "",
          },
          { status: 422 },
        );
      }
      if (body.merkel_integral !== undefined && body.merkel_integral !== null) {
        const submitted = Number(body.merkel_integral);
        const computed = mockMerkelResponse.kav_l;
        // ⚠️ 后端 `rel_tol=1e-9` ⇒ mock 同口径（JS 无 `Math.isClose` ⇒ 手写）
        const relDiff =
          Math.abs(submitted - computed) / Math.max(Math.abs(submitted), Math.abs(computed));
        if (!(relDiff <= 1e-9)) {
          return HttpResponse.json(
            {
              code: "COOL_TOWER_MERKEL_MISMATCH",
              message: `提交的 merkel_integral=${submitted} 与服务端重算值 ${computed} 不一致`,
              detail: null,
              trace_id: "",
            },
            { status: 409 },
          );
        }
      }
    }
    const created = buildCoolTowerResult(body);
    // ⚠️ **落进 store**（批 S2l · TODO-277）⇒ ⇒ ⇒ 随后的 GET 能看到新行。
    coolTowerResultStore.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),
  http.get("/api/v1/filtration/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ **读 store 而不是 seed**（TODO-278）⇒ ⇒ ⇒ POST 存进去的行立刻能读回来。
    return HttpResponse.json({ items: filtrationResultStore, total: filtrationResultStore.length, skip: 0, limit: 50 });
  }),
  http.get("/api/v1/flare/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ items: flareResultStore, total: flareResultStore.length, offset: 0, limit: 100 });
  }),
  http.get("/api/v1/open-channel/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ items: openChannelResultStore, total: openChannelResultStore.length, skip: 0, limit: 50 });
  }),
  http.get("/api/v1/psychro/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ items: psychroResultStore, total: psychroResultStore.length, offset: 0, limit: 100 });
  }),
  http.get("/api/v1/cost-est/results", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ items: costEstResultStore, total: costEstResultStore.length, skip: 0, limit: 50 });
  }),

  // PATCH：⚠️ 回**新的** `record_hash`（前端靠它刷新基线 —— RF-1）。
  // ⚠️ 三个「冲突场景」由**记录 id** 驱动（浏览器 QA 可复现）。
  http.patch("/api/v1/cool-tower/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = coolTowerResultStore.find((r) => r.id === params.id);
    return HttpResponse.json({ ...(base ?? coolTowerResultStore[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
  http.patch("/api/v1/filtration/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = filtrationResultStore.find((r) => r.result_id === params.id);
    return HttpResponse.json({ ...(base ?? seedFiltrationResults[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
  http.patch("/api/v1/flare/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = flareResultStore.find((r) => r.id === params.id);
    return HttpResponse.json({ ...(base ?? seedFlareResults[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
  http.patch("/api/v1/open-channel/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = openChannelResultStore.find((r) => r.result_id === params.id);
    return HttpResponse.json({ ...(base ?? seedOpenChannelResults[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
  http.patch("/api/v1/psychro/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = psychroResultStore.find((r) => r.id === params.id);
    return HttpResponse.json({ ...(base ?? seedPsychroResults[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
  http.patch("/api/v1/cost-est/results/:id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const conflict = conflictByScenario(String(params.id));
    if (conflict) return HttpResponse.json(conflict, { status: 409 });
    const body = (await request.json()) as Record<string, unknown>;
    const base = costEstResultStore.find((r) => r.result_id === params.id);
    return HttpResponse.json({ ...(base ?? seedCostEstResults[0]), ...body, record_hash: "ffffffffffffffff" });
  }),
];
