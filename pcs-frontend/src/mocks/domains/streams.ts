/**
 * MSW mock —— **物流（SIM）**（dev-only）。
 *
 * 物流列表 / 详情 / 状态点 / 校核记录 / 血缘图 / 手动创建向导 / 批量提交校对。
 */
import { http, HttpResponse } from "msw";

import { STATE_POINT_1 } from "../seed/ids";
import { seedStreams } from "../seed/streams";
import {
  buildBatchSubmitNotFoundResponse,
  buildBatchSubmitResponse,
  buildLineageGraph,
  buildReviewLog,
  isAuthed,
  NEW_STREAM_ID,
  type StreamResponse,
} from "../fixtures";

export const streamHandlers = [
  // === 物流 SIM ===
  http.get("/api/v1/projects/:project_id/streams", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ 四项筛选（工况/相态/状态/来源）**按 AND 组合**过滤 —— 照抄后端
    //    `list_by_project` 的口径（SPEC §7.7.1）⇒ dev 里改筛选能看出效果。
    const q = new URL(request.url).searchParams;
    const filtered = seedStreams.filter((st) => {
      if (q.get("case_type") && st.case_type !== q.get("case_type")) return false;
      if (q.get("phase") && st.phase !== q.get("phase")) return false;
      if (q.get("sign_status") && st.sign_status !== q.get("sign_status")) return false;
      if (q.get("source") && st.source !== q.get("source")) return false;
      return true;
    });
    return HttpResponse.json(filtered);
  }),
  // === 物流详情页的 Tab 数据源（P9B-3 · T8）===
  // ⚠️ 契约里这三条的响应都是**裸 dict / 裸 object 数组**（无结构）⇒
  //    mock 照抄后端形状（后端也没有具名 schema）。
  http.get("/api/v1/streams/:stream_id/properties", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      stream_id: String(params["stream_id"]),
      user_provided: { molecular_weight: 28.01 },
      calculated: { molecular_weight: 28.0 },
      effective: { molecular_weight: 28.01 },
      conflict_resolutions: {},
    });
  }),
  // ⚠️ **契约形状**（P10-H · TODO-199）：`StreamStatePointResponse` ⇒ ⇒ 21 个字段
  //    （`StreamStatePointBase` + id / stream_id / record_hash / created_at）
  //    ⇒ ⇒ 少一个必填字段 ⇒ ⇒ **ajv 直接红**（以前契约是裸 object ⇒ ⇒ 查不出来）。
  http.get("/api/v1/streams/:stream_id/state-points", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json([
      {
        state_point_id: STATE_POINT_1,
        stream_id: String(params["stream_id"]),
        state_label: "设计工况",
        case_type: "NORMAL",
        temp: 25,
        press: 0.5,
        phase: "LIQUID",
        vapor_fraction: null,
        mass_flow: 10000,
        composition_json: {},
        vapor_composition_json: null,
        liquid_composition_json: null,
        density: null,
        viscosity_dynamic: null,
        enthalpy: null,
        entropy: null,
        record_hash: "0000000000000000",
        estimated_flags_json: null,
        profile_json: null,
        source_type: "MANUAL",
        created_at: "2026-09-10T10:00:00Z",
      },
    ]);
  }),
  // === 校核记录（TODO-112）：项目守卫端点，只返回校对相关的三条转移 ===
  // ⚠️ **响应体由 `buildReviewLog()` 从 seed 派生**（契约形状）——
  //    原来这里写死两条内联字面量 ⇒ ① 与契约**没有**类型绑定 ⇒ 契约改名
  //    `tsc` 仍绿；② 伪造了一条**后端产生不了**的 `PASS_CHECK`（老后端按
  //    `action=='RECORD_TRANSITION'` 过滤）⇒ **浏览器 QA 看到的是假数据**
  //    ⇒ 后端那个过滤缺陷就是这么躲过 QA 的（ce-code-review P2 #5）。
  http.get("/api/v1/streams/:stream_id/review-log", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(buildReviewLog(String(params["stream_id"])));
  }),
  // ⚠️ 血缘图 —— **契约派生**（P9B-4 T0-D · TODO-136）。
  //    后端 `record_type='streams'` 走「按源引用查」⇒ root 是**合成**的：
  //    - `source` = **物流来源**（录入通道 4 值）⇒ 此前写的 `MANUAL`
  //      是 `StreamSourceType` 的值 ⇒ **词表用错了**；
  //    - `lineage_id` = **真 uuid 形状**（后端是确定性 uuid5）⇒ 此前写的
  //      `"l-root"` 不是 uuid；
  //    - `occurred_at` = **ISO 8601**（此前写的 `"2026-09-15 14:00:00"` 不是）。
  //    ⇒ 这三处正是上批 ce-code-review P2 #5 的教训：**mock 必须契约派生**。
  http.get("/api/v1/lineage/:record_type/:record_id/graph", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(
      buildLineageGraph(String(params["record_type"]), String(params["record_id"])),
    );
  }),
  // === 物流手动创建向导（P9B-3 · T7）===
  // ⚠️ 写入 / 校验 / 估算 / 提交 / 状态点 —— 形状取契约类型；
  //    响应体是**裸 dict** 的那几个（提交校对 / 估算）照抄后端的形状。
  http.post("/api/v1/projects/:project_id/streams/validate", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      valid: true,
      blocks: [],
      warnings: [],
      infos: [],
      stats: { BLOCK: 0, WARN: 0, INFO: 0, TOTAL: 0 },
    });
  }),
  http.post("/api/v1/projects/:project_id/streams", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { payload?: Record<string, unknown> };
    const payload = body.payload ?? {};
    const created: StreamResponse = {
      stream_id: NEW_STREAM_ID,
      stream_name: String(payload["stream_name"] ?? "新物流"),
      case_type: (payload["case_type"] as StreamResponse["case_type"]) ?? "NORMAL",
      data_mode: (payload["data_mode"] as StreamResponse["data_mode"]) ?? "CHEMICAL",
      source_type: "MANUAL",
      source: "MANUAL",
      sign_status: "DRAFT",
      approval_depth: 2,
      // ⚠️ **被引用数**（P9B-4 · TODO-108）：契约带默认值 ⇒ 生成类型必填
      reference_count: 0,
      record_hash: "mockrecordhash0001",
      created_at: "2026-11-03 10:00:00",
      updated_at: "2026-11-03 10:00:00",
      phase: (payload["phase"] as StreamResponse["phase"]) ?? null,
      description: (payload["description"] as string | null) ?? null,
      temp: (payload["temp"] as number | null) ?? null,
      press: (payload["press"] as number | null) ?? null,
      mass_flow: (payload["mass_flow"] as number | null) ?? null,
      composition_json: (payload["composition_json"] as StreamResponse["composition_json"]) ?? null,
    };
    return HttpResponse.json(created, { status: 201 });
  }),
  http.post("/api/v1/streams/:stream_id/state-points", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ state_point_id: STATE_POINT_1 }, { status: 201 });
  }),
  // ⚠️ **契约形状**（P10-H · TODO-199）：`StreamPropertiesEstimateResponse`
  //    ⇒ ⇒ `{results: [...]}`（每个 CAS 一条）⇒ ⇒ 此前返 `{estimated: 1}`
  //    ⇒ ⇒ 与真后端**完全不同形**（而且此前契约是裸 object ⇒ ⇒ 查不出来）。
  http.post("/api/v1/streams/:stream_id/properties/estimate", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      results: [{ cas: "7732-18-5", mw: 28.01, estimated: false }],
    });
  }),
  http.post("/api/v1/streams/:stream_id/submit", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      stream_id: NEW_STREAM_ID,
      sign_status: "IN_APPROVAL",
      approval_step: 1,
    });
  }),
  http.post("/api/v1/streams/:stream_id/obsolete", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { reason?: string };
    if (!body.reason || body.reason.trim().length === 0) {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "作废原因必填" },
        { status: 422 },
      );
    }
    return HttpResponse.json({
      stream_id: String(params["stream_id"]),
      sign_status: "IN_APPROVAL",
      approval_step: 1,
    });
  }),
  http.delete("/api/v1/streams/:stream_id", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return new HttpResponse(null, { status: 204 });
  }),
  // === 批量提交校对（P9B-3b · 207 Multi-Status）===
  // ⚠️ 路径是**两段** ⇒ 不会与 `/streams/:stream_id/submit`（三段）抢路由。
  // ⚠️⚠️ **404 也是契约的一部分**（人裁 2026-12-14 §5）：批次里有
  //    「**不存在 / 跨项目**」的条目 ⇒ 后端把**整体状态码**改成 **404**
  //    （与单对象端点同口径）⇒ ⇒ ⇒ 响应体**仍是批次结果**
  //    ⇒ ⇒ ⇒ mock 必须照抄（否则 dev 里看不出这条路径）。
  http.post("/api/v1/streams/batch-submit", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { stream_ids: string[]; dry_run?: boolean };
    const known = new Set(seedStreams.map((s) => s.stream_id));
    const missing = body.stream_ids.filter((id) => !known.has(id));
    const res = buildBatchSubmitResponse(body.stream_ids, body.dry_run === true);
    if (missing.length === 0) {
      return HttpResponse.json(res, { status: 207 });
    }
    // ⚠️ 「不存在」的条目 ⇒ 进 `failed`（与后端**逐字同形**）⇒ 整体 404。
    // ⚠️ 404 体由**共享构造器**产出（TODO-298 · M-6）⇒ ⇒ ⇒ handler 与契约
    //    校验测试**共用同一份** ⇒ ⇒ ⇒ 不会各造一份而悄悄分叉。
    return HttpResponse.json(
      buildBatchSubmitNotFoundResponse(body.stream_ids, missing, body.dry_run === true),
      { status: 404 },
    );
  }),
  http.get("/api/v1/streams/:stream_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ 返**单个 StreamResponse**，与契约一致（2026-10-19，bug-189）。
    // 此前返前端合成的 payload（{stream, matrix, signatures, …}），而
    // `response_model=StreamResponse` 是扁平的 —— mock 多返一个 `.stream`
    // 层，于是**路由在真后端下拿不到东西，而 dev 完全看不出来**。
    // mock 与契约一致是正确性的一部分（bug-180 的教训）。
    const stream = seedStreams.find((s) => s.stream_id === String(params.stream_id));
    return stream
      ? HttpResponse.json(stream)
      : HttpResponse.json({ code: "NOT_FOUND", message: `stream ${params.stream_id} not found` }, { status: 404 });
  }),
];
