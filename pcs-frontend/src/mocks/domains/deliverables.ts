/**
 * MSW mock —— **交付物进度 / 工作流 / 编辑锁**（dev-only）。
 *
 * ⚠️ 三个「锁场景」由**记录 id** 驱动（浏览器 QA 可复现）：
 *   `scenario-locked` ⇒ acquire 409（他人持锁）
 *   `scenario-degraded` ⇒ acquire 200 + degraded=true（Redis 不可用）
 */
import { http, HttpResponse } from "msw";

import { seedDeliverables, seedWorkflowProgress } from "../seed/deliverables";
import { SCENARIO } from "../seed/results";
import { isAuthed } from "../fixtures";

export const deliverableHandlers = [
  // === P9B-1 交付物进度（SPEC §6.24）===
  http.get("/api/v1/deliverables", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ items: seedDeliverables, total: seedDeliverables.length });
  }),
  http.get("/api/v1/deliverables/:deliverableId/versions", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json([]);
  }),
  http.get("/api/v1/workflow-progress/:workflowType/:workflowId", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      ...seedWorkflowProgress,
      workflow_type: String(params.workflowType),
      workflow_id: String(params.workflowId),
    });
  }),

  // === P9B-1 编辑锁（SPEC §6.21 P9A-LCK-001~005）===
  //
  // ⚠️ 三个「锁场景」由**记录 id** 驱动：
  //   `scenario-locked`   ⇒ acquire 409（他人持锁）
  //   `scenario-degraded` ⇒ acquire 200 + degraded=true（Redis 不可用）
  http.post("/api/v1/locks/:recordType/:recordId/:op", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const recordId = String(params.recordId);
    const op = String(params.op);
    const holder = {
      user_id: "00000000-0000-0000-0000-0000000000ff",
      acquired_at: "2026-10-20T10:22:31+08:00",
      username: "张三",
    };
    if (op === "acquire" && recordId === SCENARIO.locked) {
      return HttpResponse.json(
        {
          record_type: String(params.recordType),
          record_id: recordId,
          operation: op,
          success: false,
          holder,
          ttl_seconds: 1800,
          degraded: false,
          message: null,
        },
        { status: 409 },
      );
    }
    if (op === "acquire" && recordId === SCENARIO.degraded) {
      return HttpResponse.json({
        record_type: String(params.recordType),
        record_id: recordId,
        operation: op,
        success: true,
        holder,
        ttl_seconds: 1800,
        degraded: true,
        message: "锁服务不可用，保存时可能冲突；本次编辑无冲突检测",
      });
    }
    return HttpResponse.json({
      record_type: String(params.recordType),
      record_id: recordId,
      operation: op,
      success: true,
      holder,
      ttl_seconds: 1800,
      degraded: false,
      message: null,
    });
  }),
];
