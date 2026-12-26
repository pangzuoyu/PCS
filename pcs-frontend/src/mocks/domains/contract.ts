/**
 * MSW mock —— **OpenAPI 契约端点组**（`handlers`）。
 *
 * ⚠️ 这一组参与 **OpenAPI drift 校验** ⇒ ⇒ ⇒ 形状必须照抄契约。
 * ⚠️ **注册顺序即语义**（MSW「先匹配先赢」）⇒ 组内相对顺序必须保留：
 *   health → status → equipment-list → user-projects/me → projects/:id →
 *   version-sequence → pms → bedd(GET/PUT) → apply-template →
 *   projects status PATCH → unit-system PATCH → project-templates →
 *   meta ui-schema/enums/state-machine/permissions/permissions.csv/error-codes
 */
import { http, HttpResponse } from "msw";

import { MOCK_PROJECT_ID } from "../seed/ids";
import { metaSeed } from "../seed/meta";
import { seedEquipmentList } from "../seed/equipment";
import {
  buildPmsDetail,
  buildPmsIndex,
  seedBedd,
  seedBeddUiSchema,
  seedPmsList,
  seedPmsSpecs,
  seedProjectTemplates,
} from "../seed/pms";
import type { components } from "../../types/api";

type PmsItem = components["schemas"]["PmsItemResponse"];
type PmsSpec = components["schemas"]["PmsSpec"];
type BeddDocument = components["schemas"]["BeddDocument"];
type BeddChangeItem = components["schemas"]["BeddChangeItem"];
type BeddRevisionResponse = components["schemas"]["BeddRevisionResponse"];
type BeddRevisionSummary = components["schemas"]["BeddRevisionSummary"];

const pmsStore: { items: PmsItem[]; specs: Record<string, PmsSpec> } = {
  items: (seedPmsList.items ?? []).map((item) => ({ ...item })),
  specs: { ...seedPmsSpecs },
};
import {
  createdProjects,
  seedProjects,
  seedProjectVersionSequence,
  seedUserProjects,
} from "../seed/projects";
import { isAuthed } from "../fixtures";

function buildPublishWindow(items: typeof seedEquipmentList) {
  const syncing = items.filter(
    (e) =>
      e.sign_status === "CHECKED" &&
      (e.source_sign_status === "STALE" ||
        e.source_sign_status === "CHANGE_PENDING" ||
        e.source_sign_status === "CHANGED"),
  );
  const needRecalc = items.filter((e) => e.actual_data_status === "NEED_RECALC");
  const notChecked = items.filter((e) => e.sign_status !== "CHECKED");
  const unknownSource = items.filter((e) => !e.source_module);
  return {
    syncing_count: syncing.length,
    need_recalc_count: needRecalc.length,
    syncing_equipment_ids: syncing.map((e) => e.equipment_id),
    need_recalc_equipment_ids: needRecalc.map((e) => e.equipment_id),
    total_equipment_count: items.length,
    not_checked_count: notChecked.length,
    not_checked_equipment_ids: notChecked.map((e) => e.equipment_id),
    unknown_source_count: unknownSource.length,
    unknown_source_equipment_ids: unknownSource.map((e) => e.equipment_id),
    window_age_seconds: 42,
    oldest_change_at: "2026-12-19T01:00:00Z",
  };
}

type BeddRevisionInput = {
  document: BeddDocument;
  source_type: "MANUAL" | "IMPORT";
  source_filename: string | null;
  source_format: string | null;
  source_extract: Record<string, unknown> | null;
};

const BEDD_GROUP_LABELS: Record<string, string> = {
  meteorology: "气象",
  hydrology_geology: "水文地质",
  seismic: "地震",
  utilities: "公用工程",
  emission_limits: "排放限值",
  design_criteria: "设计准则",
  safety_fire: "安全消防",
  flare: "火炬",
  interface_conditions: "界面条件",
};

const beddStore: {
  document: BeddDocument;
  activeVersionNo: number | null;
  activeAppliedAt: string | null;
  updatedAt: string | null;
  revisions: BeddRevisionResponse[];
  nextVersion: number;
} = {
  document: (seedBedd.document ?? {}) as BeddDocument,
  activeVersionNo: seedBedd.active_version_no ?? null,
  activeAppliedAt: seedBedd.active_applied_at ?? null,
  updatedAt: seedBedd.updated_at ?? null,
  revisions: [],
  nextVersion: 1,
};

function isBlankBeddValue(value: unknown): boolean {
  return value === null || value === undefined || value === "";
}

function beddDiff(oldDoc: BeddDocument, newDoc: BeddDocument): BeddChangeItem[] {
  const oldRecord = oldDoc as Record<string, Record<string, unknown> | null | undefined>;
  const newRecord = newDoc as Record<string, Record<string, unknown> | null | undefined>;
  const items: BeddChangeItem[] = [];
  for (const field of seedBeddUiSchema.fields) {
    const [group, key] = field.path.split(".");
    const oldValue = oldRecord[group]?.[key];
    const newValue = newRecord[group]?.[key];
    const oldBlank = isBlankBeddValue(oldValue);
    const newBlank = isBlankBeddValue(newValue);
    if (oldBlank && newBlank) continue;
    if (!oldBlank && !newBlank && JSON.stringify(oldValue) === JSON.stringify(newValue)) continue;
    items.push({
      group,
      group_label: BEDD_GROUP_LABELS[group] ?? group,
      field: key,
      label: field.label,
      old_value: oldValue ?? null,
      new_value: newValue ?? null,
      change_type: oldBlank ? "added" : newBlank ? "removed" : "changed",
    });
  }
  return items;
}

function pendingBeddRevision(): BeddRevisionResponse | null {
  const latest = [...beddStore.revisions].sort((a, b) => b.version_no - a.version_no)[0];
  if (!latest) return null;
  return ["DRAFT", "IN_APPROVAL", "CHECK_REJECTED"].includes(latest.sign_status)
    ? latest
    : null;
}

function blockingBeddRevision(): BeddRevisionResponse | null {
  return (
    beddStore.revisions.find((r) =>
      ["DRAFT", "IN_APPROVAL"].includes(r.sign_status),
    ) ?? null
  );
}

function toBeddSummary(rev: BeddRevisionResponse): BeddRevisionSummary {
  return {
    revision_id: rev.revision_id,
    project_id: rev.project_id,
    version_no: rev.version_no,
    base_version_no: rev.base_version_no ?? null,
    sign_status: rev.sign_status,
    source_type: rev.source_type,
    source_filename: rev.source_filename ?? null,
    source_format: rev.source_format ?? null,
    change_count: rev.change_count,
    created_at: rev.created_at ?? null,
    applied_at: rev.applied_at ?? null,
    approval_step: rev.approval_step ?? null,
    approval_depth: rev.approval_depth,
    approval_role: rev.approval_role ?? null,
  };
}

function beddResponse() {
  const pending = pendingBeddRevision();
  return {
    ...seedBedd,
    project_id: MOCK_PROJECT_ID,
    document: beddStore.document,
    updated_at: beddStore.updatedAt,
    active_version_no: beddStore.activeVersionNo,
    active_applied_at: beddStore.activeAppliedAt,
    pending_revision: pending ? toBeddSummary(pending) : null,
  };
}

let beddRevisionSeq = 0;
function createBeddRevision(
  input: BeddRevisionInput,
): { revision: BeddRevisionResponse } | { error: ReturnType<typeof HttpResponse.json> } {
  const pending = blockingBeddRevision();
  if (pending) {
    return {
      error: HttpResponse.json(
        {
          code: "BEDD_PENDING_REVISION",
          message: `已有待处理版本 v${pending.version_no}，请先审批或退回`,
        },
        { status: 409 },
      ) as ReturnType<typeof HttpResponse.json>,
    };
  }
  const diff = beddDiff(beddStore.document, input.document);
  if (diff.length === 0) {
    return {
      error: HttpResponse.json(
        { code: "BEDD_NO_CHANGES", message: "文档内容没有变化" },
        { status: 409 },
      ) as ReturnType<typeof HttpResponse.json>,
    };
  }
  beddRevisionSeq += 1;
  const now = new Date().toISOString();
  const revision: BeddRevisionResponse = {
    revision_id: `00000000-0000-0000-0000-${String(0xb0000 + beddRevisionSeq).padStart(12, "0")}`,
    project_id: MOCK_PROJECT_ID,
    version_no: beddStore.nextVersion,
    base_version_no: beddStore.activeVersionNo,
    sign_status: "IN_APPROVAL",
    source_type: input.source_type,
    source_filename: input.source_filename,
    source_format: input.source_format,
    change_count: diff.length,
    created_at: now,
    applied_at: null,
    approval_step: 1,
    approval_depth: 1,
    approval_role: "CHECKER",
    document: input.document,
    diff,
    source_extract: input.source_extract,
    record_hash: "0000000000000000",
  };
  beddStore.nextVersion += 1;
  beddStore.revisions.unshift(revision);
  return { revision };
}

/** 待审核队列 mock：返回内存中 IN_APPROVAL 的 BEDD 版本。 */
export function beddPendingApprovalItems() {
  return beddStore.revisions
    .filter((rev) => rev.sign_status === "IN_APPROVAL")
    .map((rev) => ({
      record_type: "BeddRevision",
      record_id: rev.revision_id,
      project_id: rev.project_id,
      identifier: `BEDD v${rev.version_no}`,
      sign_status: rev.sign_status,
      approval_role: rev.approval_role ?? "CHECKER",
      approval_step: rev.approval_step ?? 1,
      approval_depth: rev.approval_depth ?? 1,
      created_by: null,
      created_at: rev.created_at ?? null,
      updated_at: rev.created_at ?? null,
    }));
}

/** 供通用 `/records/:module/...` mock 处理 `BeddRevision` 的送审（未命中 ⇒ null）。 */
export function beddSubmitApproval(recordId: string) {
  const rev = beddStore.revisions.find((r) => r.revision_id === recordId);
  if (!rev) return null;
  const from = rev.sign_status;
  rev.sign_status = "IN_APPROVAL";
  rev.approval_step = 1;
  return {
    record_type: "BeddRevision",
    record_id: rev.revision_id,
    from_status: from,
    to_status: "IN_APPROVAL",
    approval_step: 1,
    approval_depth: 1,
    approval_role: "CHECKER",
  };
}

/** 供通用 `/records/:module/.../approval-step` mock 处理 `BeddRevision`（未命中 ⇒ null）。 */
export function beddApprovalStep(recordId: string, decision?: string) {
  const rev = beddStore.revisions.find((r) => r.revision_id === recordId);
  if (!rev) return null;
  const from = rev.sign_status;
  if (decision === "REJECT") {
    rev.sign_status = "CHECK_REJECTED";
    rev.approval_step = 1;
    return {
      record_type: "BeddRevision",
      record_id: rev.revision_id,
      from_status: from,
      to_status: "CHECK_REJECTED",
      approval_step: 1,
      approval_depth: 1,
    };
  }
  rev.sign_status = "CHECKED";
  rev.applied_at = new Date().toISOString();
  beddStore.document = rev.document ?? {};
  beddStore.activeVersionNo = rev.version_no;
  beddStore.activeAppliedAt = rev.applied_at;
  beddStore.updatedAt = rev.applied_at;
  return {
    record_type: "BeddRevision",
    record_id: rev.revision_id,
    from_status: from,
    to_status: "CHECKED",
    approval_step: 1,
    approval_depth: 1,
  };
}

function buildMockImportedDocument(filename: string): BeddDocument {
  const base = JSON.parse(JSON.stringify(beddStore.document ?? {})) as Record<
    string,
    Record<string, unknown>
  >;
  base.meteorology = { ...(base.meteorology ?? {}), temperature: 28.6, pressure: 100.8 };
  base.hydrology_geology = { ...(base.hydrology_geology ?? {}), groundwater_depth: 4.5 };
  base.utilities = {
    ...(base.utilities ?? {}),
    process_water: `mock 导入自 ${filename}：循环水 1200 m³/h`,
  };
  return base as BeddDocument;
}

export const contractGroupHandlers = [
  // === 健康检查（SPEC §6.23 / P9A-NOT-006）===
  // ⚠️ 此前**没有 mock** ⇒ 每个页面都报一次 404（控制台红）⇒ `MainLayout`
  // 的实时状态横幅永远拿不到数据。
  // ⚠️ 放**契约组**（不是 dev-only）：`/health` **本来就在契约里**
  // ⇒ 它不是「没有契约可漂移」的那类（棘轮清单也不必动）。
  http.get("/api/v1/health", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      status: "ok",
      database: "up",
      realtime: "available",
      realtime_reason: null,
    });
  }),

  // === 系统状态（P10-C · T1b · SPEC §7.22）===
  // ⚠️ 放**契约组**：`/status` **本来就在契约里** ⇒ ⇒ 形状必须照抄
  //    `StatusResponse`（5 个字段：status / checked_at / database / redis /
  //    queue / ldap）⇒ ⇒ 否则 mock 与契约漂移。
  // ⚠️ **不含敏感值** ⇒ ⇒ 不放口令 / 凭据 ⇒ ⇒ LDAP 那条**只到主机**
  //    （后端 `_redact_url` 会把 `user:pass@` 换成 `***@` ⇒ ⇒ 口径一致）。
  http.get("/api/v1/status", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      status: "ok",
      checked_at: Date.now() / 1000,
      database: { status: "ok", detail: null, latency_ms: 2.1 },
      redis: { status: "ok", detail: null, latency_ms: 0.8 },
      queue: {
        status: "ok",
        depth: 0,
        // ⚠️ **只给「心跳时刻」**（后端口径变了 · 评审 #15）—— 以前回的是
        // ⇒ ⇒ ⇒ ARQ 的整段 payload（`Nov-24 15:39:00 j_complete=12 …`）
        // ⇒ ⇒ ⇒ 后端现在**解析时间戳**并只回时刻 ⇒ ⇒ ⇒ mock 必须跟着改
        // ⇒ ⇒ ⇒ ⇒ 否则 mock 与契约漂移（Do-Not-Repeat：契约组必须照抄形状）。
        worker_last_heartbeat: "2026-11-24 15:39:00",
        worker_alive: true,
      },
      // ⚠️ **LDAP 是「已配置但未探测」⇒ ⇒ `unknown`**（评审 #16）——
      // ⇒ ⇒ ⇒ 后端不再报 `ok`（那把「已配置」当成了「可达」⇒ ⇒ ⇒ 假绿）。
      ldap: { status: "unknown", detail: "已配置（未探测）：ldap://localhost:389", latency_ms: null },
    });
  }),
  // === 设备台账（P10-C · T3 · TODO-157）===
  // ⚠️ 放**契约组**：`/equipment-list` **本来就在契约里** ⇒ ⇒ 形状必须照抄
  //    `EquipListListResponse`（`{items, total, limit, offset}`）
  //    ⇒ ⇒ 否则 mock 与契约漂移（= 页面在生产上读不到数的成因之一）。
  http.get("/api/v1/equipment-list", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const q = new URL(request.url).searchParams;
    let items = seedEquipmentList;
    const projectId = q.get("project_id");
    if (projectId) items = items.filter((e) => e.project_id === projectId);
    const sourceModule = q.get("source_module");
    if (sourceModule) items = items.filter((e) => e.source_module === sourceModule);
    const equipmentStatus = q.get("equipment_status");
    if (equipmentStatus) items = items.filter((e) => e.equipment_status === equipmentStatus);
    const limit = Number(q.get("limit") ?? "100");
    const offset = Number(q.get("offset") ?? "0");
    return HttpResponse.json({
      items: items.slice(offset, offset + limit),
      total: items.length,
      limit,
      offset,
    });
  }),
  http.patch("/api/v1/equipment-list/:equipment_id/power-reference", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const item = seedEquipmentList.find((e) => e.equipment_id === params.equipment_id);
    if (!item) {
      return HttpResponse.json(
        { code: "HTTP_404", message: "equipment not found" },
        { status: 404 },
      );
    }
    const body = (await request.json()) as { electrical_spec_key?: string | null };
    const key = (body.electrical_spec_key ?? "").trim();
    if (!key) {
      item.power_reference = null;
      return HttpResponse.json(item);
    }
    const utilities = (beddStore.document as Record<string, unknown> | null)?.utilities as
      | Record<string, unknown>
      | undefined;
    const specs = Array.isArray(utilities?.electrical_specs)
      ? (utilities.electrical_specs as Array<Record<string, unknown>>)
      : [];
    const spec = specs.find((s) => s.key === key);
    if (!spec) {
      return HttpResponse.json(
        { code: "BEDD_ELECTRICAL_SPEC_NOT_FOUND", message: `BEDD 电力规格 ${key} 不存在` },
        { status: 422 },
      );
    }
    item.power_reference = {
      electrical_spec_key: key,
      load_type: typeof spec.load_type === "string" ? spec.load_type : null,
      voltage_v: typeof spec.voltage_v === "number" ? spec.voltage_v : null,
      secondary_voltage_v:
        typeof spec.secondary_voltage_v === "number" ? spec.secondary_voltage_v : null,
      phases: typeof spec.phases === "number" ? spec.phases : null,
      wires: typeof spec.wires === "number" ? spec.wires : null,
      frequency_hz: typeof spec.frequency_hz === "number" ? spec.frequency_hz : null,
      earthing: typeof spec.earthing === "string" ? spec.earthing : null,
      notes: typeof spec.notes === "string" ? spec.notes : null,
    };
    return HttpResponse.json(item);
  }),

  // === 设备台账的**发布**（完全清理批 3 · `TODO-312`）===
  // ⚠️ 放**契约组**：`/equipment-list/publish` **本来就在契约里**
  // ⇒ ⇒ ⇒ 形状必须照抄 `EquipmentListPublishResponse`（7 个必填字段）
  // ⇒ ⇒ ⇒ **紧跟在上面的 GET 之后**（组内相对顺序 = 语义）。
  //
  // ⚠️ **规则是「声明了窗口 ⇒ 放行；没声明 ⇒ 409」**（可演示两条路）
  // ⇒ ⇒ ⇒ 409 的 `detail` = **窗口快照**（`PublishWindowSnapshot` 形状）
  // ⇒ ⇒ ⇒ 前端靠它渲染「哪几台在窗口里」（4 类计数 + ≤20 个 id 样本）。
  // ⚠️ **刻意不复刻 `NEED_RECALC` 硬阻断**：种子设备里恒有 1 台待重算
  // ⇒ ⇒ ⇒ 复刻的话 mock **永远 409** ⇒ ⇒ ⇒ 成功路径在 dev 里演不出来。
  // ⚠️ 预览端点（TODO-353 · 批 9）直接返回同一个窗口快照。
  http.get("/api/v1/equipment-list/publish/preview", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const projectId = new URL(request.url).searchParams.get("project_id");
    const items = seedEquipmentList.filter((e) => !projectId || e.project_id === projectId);
    return HttpResponse.json(buildPublishWindow(items));
  }),
  http.post("/api/v1/equipment-list/publish", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as {
      project_id?: string;
      accept_window?: { window_seconds?: number; reason?: string } | null;
    };
    const items = seedEquipmentList.filter(
      (e) => !body.project_id || e.project_id === body.project_id,
    );
    const window = buildPublishWindow(items);
    const accepted = body.accept_window ?? null;
    if (!accepted) {
      return HttpResponse.json(
        {
          code: "EQUIP_LIST_PUBLISH_WINDOW_OPEN",
          message: "来源已变、设备未跟上 ⇒ 窗口开着（可显式声明接受窗口）",
          detail: window,
        },
        { status: 409 },
      );
    }
    return HttpResponse.json({
      deliverable_id: "44444444-4444-4444-8444-444444444444",
      deliverable_version_id: "55555555-5555-4555-8555-555555555555",
      doc_no: "P-DEMO-EQUIP_LIST-001",
      rev: "1",
      sign_state: "PENDING",
      window,
      accepted_window: {
        window_seconds: accepted.window_seconds ?? 0,
        reason: accepted.reason ?? "",
      },
    });
  }),

  // === 项目作用域（P10-H · T1 · TODO-194 · 项目选择器的数据源）===
  // ⚠️ 放**契约组**：这两个端点**本来就在契约里**
  // ⇒ ⇒ 形状必须照抄 `UserProjectResponse` / `ProjectOut`
  // ⇒ ⇒ 否则 mock 与契约漂移。
  http.get("/api/v1/user-projects/me", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedUserProjects);
  }),
  http.get("/api/v1/projects/:project_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ **先查「已建项目」清单**（`signFlow.ts` 的 POST 建出来的）
    // ⇒ ⇒ ⇒ 否则 dev 里「建完项目 ⇒ 打开它的页」⇒ ⇒ ⇒ **404**
    // ⇒ ⇒ ⇒ ⇒（404 与「项目不存在」同形 ⇒ ⇒ ⇒ ⇒ 用户以为自己没建成）。
    const row =
      createdProjects.find((p) => p.project_id === params.project_id) ??
      seedProjects.find((p) => p.project_id === params.project_id);
    // ⚠️ **命中不到 ⇒ 404**（与真端点同形：`PROJECT_NOT_FOUND`）⇒ ⇒
    //    否则「选了一个不存在的项目」在 mock 通道里看不出来。
    if (!row) {
      return HttpResponse.json(
        { code: "PROJECT_NOT_FOUND", message: `Project not found: ${params.project_id}` },
        { status: 404 },
      );
    }
    return HttpResponse.json(row);
  }),

  // ⚠️ **版本序列回显**（批 K · K-2）—— `sequence_name` 的**前端读点**
  //   （批 I 清过一次「写而不读」的死配置 ⇒ ⇒ ⇒ 不许再犯）。
  // ⇒ ⇒ ⇒ 形状照抄契约 `ProjectVersionSequenceOut`（漂移棘轮盯着）。
  http.get("/api/v1/projects/:project_id/version-sequence", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const row =
      createdProjects.find((p) => p.project_id === params.project_id) ??
      seedProjects.find((p) => p.project_id === params.project_id);
    // ⚠️ **命中不到 ⇒ 404**（与真端点同形）⇒ ⇒ 否则「选了一个不存在的项目」
    //   在 mock 通道里看不出来。
    if (!row) {
      return HttpResponse.json(
        { code: "PROJECT_NOT_FOUND", message: `Project not found: ${params.project_id}` },
        { status: 404 },
      );
    }
    return HttpResponse.json({ ...seedProjectVersionSequence, project_id: params.project_id });
  }),

  // === PMS / BEDD（P10-H · T2 · TODO-195）===
  // ⚠️ 放**契约组**：这两个端点**本来就在契约里**（后端 P10-H · T2 补的）
  // ⇒ ⇒ 形状必须照抄契约 ⇒ ⇒ 否则 mock 与契约漂移。
  http.get("/api/v1/projects/:project_id/pms", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      ...seedPmsList,
      items: pmsStore.items,
      total: pmsStore.items.length,
    });
  }),
  http.post("/api/v1/projects/:project_id/pms/import", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({ imported: [], imported_count: 0, skipped: [], skipped_count: 0 });
  }),
  http.get("/api/v1/projects/:project_id/pms/:item_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const item = pmsStore.items.find((i) => i.item_id === params.item_id);
    if (!item) {
      return HttpResponse.json({ code: "PMS_ITEM_NOT_FOUND", message: "PMS 条目不存在" }, { status: 404 });
    }
    const spec: PmsSpec = pmsStore.specs[item.item_id] ?? {
      source_file: "",
      class_no: item.pms_no,
      service: "",
      corrosion_allowance: "",
      pwht: "",
      branch_table: "",
      pt_rating: [],
      components: [],
      notes: [],
    };
    return HttpResponse.json(buildPmsDetail(item, spec));
  }),
  http.patch("/api/v1/projects/:project_id/pms/:item_id", async ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const idx = pmsStore.items.findIndex((i) => i.item_id === params.item_id);
    if (idx < 0) {
      return HttpResponse.json({ code: "PMS_ITEM_NOT_FOUND", message: "PMS 条目不存在" }, { status: 404 });
    }
    const existing = pmsStore.items[idx];
    if (existing.sign_status !== "DRAFT") {
      return HttpResponse.json(
        { code: "PMS_ITEM_NOT_EDITABLE", message: "只有 DRAFT 等级可以编辑" },
        { status: 409 },
      );
    }
    const body = (await request.json()) as {
      pms_no?: string;
      description?: string;
      pms_class?: string;
      hazard_level?: string;
      spec?: PmsSpec;
    };
    const next: PmsItem = {
      ...existing,
      pms_no: body.pms_no ?? existing.pms_no,
      description: body.description ?? existing.description,
      pms_class: body.pms_class ?? existing.pms_class,
      hazard_level: body.hazard_level ?? existing.hazard_level,
    };
    if (body.spec !== undefined) {
      pmsStore.specs[next.item_id] = body.spec;
      next.index_row = buildPmsIndex(next, body.spec);
    }
    pmsStore.items[idx] = next;
    return HttpResponse.json(next);
  }),
  http.delete("/api/v1/projects/:project_id/pms/:item_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const idx = pmsStore.items.findIndex((i) => i.item_id === params.item_id);
    if (idx < 0) {
      return HttpResponse.json({ code: "PMS_ITEM_NOT_FOUND", message: "PMS 条目不存在" }, { status: 404 });
    }
    if (pmsStore.items[idx].sign_status !== "DRAFT") {
      return HttpResponse.json(
        { code: "PMS_ITEM_NOT_EDITABLE", message: "只有 DRAFT 等级可以删除" },
        { status: 409 },
      );
    }
    pmsStore.items.splice(idx, 1);
    return new HttpResponse(null, { status: 204 });
  }),
  // === BEDD 文档 + 版本审批（P10-H · 导入/版本）===
  // ⚠️ **有状态**：手工保存/导入不直接改写生效文档 ⇒ ⇒ ⇒ 生成待审批版本；
  //    审批 PASS 后才发布进 `beddStore.document`（与后端语义一致）。
  http.get("/api/v1/projects/:project_id/bedd", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(beddResponse());
  }),
  http.put("/api/v1/projects/:project_id/bedd", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as BeddDocument;
    const created = createBeddRevision({
      document: body ?? {},
      source_type: "MANUAL",
      source_filename: null,
      source_format: null,
      source_extract: null,
    });
    if ("error" in created) return created.error;
    return HttpResponse.json(created.revision, { status: 202 });
  }),
  http.post("/api/v1/projects/:project_id/bedd/import/preview", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const form = await request.formData().catch(() => null);
    const file = form?.get("file");
    if (!(file instanceof File)) {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "缺少上传文件 file" },
        { status: 422 },
      );
    }
    const proposed = buildMockImportedDocument(file.name);
    const diff = beddDiff(beddStore.document, proposed);
    return HttpResponse.json({
      source_filename: file.name,
      format: file.name.toLowerCase().slice(file.name.lastIndexOf(".") + 1) || "unknown",
      proposed_document: proposed,
      diff,
      warnings: [
        {
          label: "Mock 环境",
          message: "mock 通道不解析真实文件内容，仅按示例值演示变化对比与审批流程",
        },
      ],
      source_extract: { mock_preview: true, source_filename: file.name },
    });
  }),
  http.post("/api/v1/projects/:project_id/bedd/revisions", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as {
      document?: BeddDocument;
      source_type?: "IMPORT" | "MANUAL";
      source_filename?: string | null;
      source_format?: string | null;
      source_extract?: Record<string, unknown> | null;
      warnings?: Array<Record<string, string>> | null;
    };
    if (!body?.document) {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "缺少 document" },
        { status: 422 },
      );
    }
    const created = createBeddRevision({
      document: body.document,
      source_type: body.source_type === "MANUAL" ? "MANUAL" : "IMPORT",
      source_filename: body.source_filename ?? null,
      source_format: body.source_format ?? null,
      source_extract: body.source_extract ?? null,
    });
    if ("error" in created) return created.error;
    return HttpResponse.json(created.revision, { status: 201 });
  }),
  http.get("/api/v1/projects/:project_id/bedd/revisions", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json({
      project_id: MOCK_PROJECT_ID,
      total: beddStore.revisions.length,
      items: beddStore.revisions.map(toBeddSummary),
    });
  }),
  http.get("/api/v1/projects/:project_id/bedd/revisions/:revision_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const rev = beddStore.revisions.find((r) => r.revision_id === params.revision_id);
    if (!rev) {
      return HttpResponse.json(
        { code: "BEDD_REVISION_NOT_FOUND", message: "BEDD 版本不存在" },
        { status: 404 },
      );
    }
    return HttpResponse.json(rev);
  }),
  // === 项目模板的**写路径**（P10-K · W-13）===
  // ⚠️ **零 handler ⇒ 请求会打到真后端** ⇒ ⇒ ⇒ dev 里点「应用模板」⇒ ⇒ ⇒
  //   404/401 ⇒ ⇒ ⇒ ⇒ 向导**跑不通**（而**读**路径是好的 ⇒ ⇒ ⇒ ⇒ 只在
  //   真正写的那一刻才炸 ⇒ ⇒ ⇒ ⇒ 「点进去才发现」的老毛病）。
  http.post("/api/v1/projects/:project_id/apply-template", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as {
      template_id?: string;
      unit_system_source?: string;
    };
    if (!body?.template_id) {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "缺少 template_id" },
        { status: 422 },
      );
    }
    // ⚠️ **来源合法性**（D1）⇒ ⇒ ⇒ 非法值 ⇒ ⇒ ⇒ 422（不是静默当 FORM）
    if (
      body.unit_system_source !== undefined &&
      body.unit_system_source !== "FORM" &&
      body.unit_system_source !== "TEMPLATE"
    ) {
      return HttpResponse.json(
        {
          code: "VALIDATION_ERROR",
          message: `unit_system_source 只能是 FORM / TEMPLATE（收到 ${body.unit_system_source}）`,
        },
        { status: 422 },
      );
    }
    const tpl = seedProjectTemplates.find((t) => t.template_id === body.template_id);
    if (!tpl) {
      return HttpResponse.json(
        { code: "TEMPLATE_NOT_FOUND", message: `模板不存在：${body.template_id}` },
        { status: 404 },
      );
    }
    return HttpResponse.json({
      template_id: tpl.template_id,
      template_name: tpl.name,
      template_version: tpl.version,
      segments: {
        stream_approval: "applied",
        checklist_json: "seeded:0",
        // ⚠️ **D1**：来源 = TEMPLATE ⇒ ⇒ ⇒ 模板的默认单位制**生效**
        //   ⇒ ⇒ ⇒ FORM ⇒ ⇒ ⇒ **保留用户的值**（kept_form_value）
        unit_system:
          body.unit_system_source === "TEMPLATE" && tpl.unit_system
            ? `applied:${tpl.unit_system}`
            : "kept_form_value",
      },
    });
  }),
  // ⚠️ **项目状态**（P10-K · W-2d）—— 向导第 4 步「确认」调它。
  http.patch("/api/v1/projects/:project_id/status", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { status?: string };
    if (body?.status !== "ACTIVE" && body?.status !== "DRAFT") {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "status 只能是 DRAFT / ACTIVE" },
        { status: 422 },
      );
    }
    return HttpResponse.json({
      ...seedProjects[0],
      project_id: MOCK_PROJECT_ID,
      status: body.status,
    });
  }),
  // ⚠️ **单位制**（P10-K · W-2b）—— BEDD 页的「改项目默认」入口。
  http.patch("/api/v1/projects/:project_id/unit-system", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { unit_system?: string };
    if (body?.unit_system !== "SI" && body?.unit_system !== "US") {
      return HttpResponse.json(
        { code: "VALIDATION_ERROR", message: "unit_system 只能是 SI / US" },
        { status: 422 },
      );
    }
    return HttpResponse.json({ ...seedProjects[0], unit_system: body.unit_system });
  }),

  // === 项目模板（P10-K · W-3）===
  // ⚠️ **契约端点**（`GET /project-templates` 在 OpenAPI 里）⇒ ⇒ ⇒ 形状照抄契约
  // ⇒ ⇒ ⇒ **不含** `default_config_json`（那是「应用模板」时才读的东西）。
  http.get("/api/v1/project-templates", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedProjectTemplates);
  }),

  // === 表单节点契约（uiSchema）===
  // ⚠️ **契约端点**（`GET /meta/ui-schema/{resource}` 在 OpenAPI 里）
  // ⇒ ⇒ 至少要服务 BEDD（BEDD 页的分组 Tab 由它驱动）。
  // ⚠️ **未知 resource ⇒ 404**（与真后端同形：`UNKNOWN_UI_SCHEMA_RESOURCE`）。
  http.get("/api/v1/meta/ui-schema/:resource", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    if (params.resource !== "bedd") {
      return HttpResponse.json(
        { code: "UNKNOWN_UI_SCHEMA_RESOURCE", message: `未知资源：${params.resource}` },
        { status: 404 },
      );
    }
    return HttpResponse.json(seedBeddUiSchema);
  }),

  http.get("/api/v1/meta/enums", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER", message: "..." }, { status: 401 });
    return HttpResponse.json(metaSeed.enums);
  }),

  http.get("/api/v1/meta/state-machine", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(metaSeed.stateMachine);
  }),

  http.get("/api/v1/meta/permissions", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(metaSeed.permissions);
  }),

  http.get("/api/v1/meta/permissions.csv", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const lines = ["role,resource,action,permission_code,frontend_behavior"];
    for (const p of metaSeed.permissions) {
      lines.push([p.role, p.resource, p.action, p.permission_code, p.frontend_behavior].join(","));
    }
    return new HttpResponse(lines.join("\n") + "\n", {
      headers: {
        "Content-Type": "text/csv",
        "Content-Disposition": "attachment; filename=permissions.csv",
      },
    });
  }),

  http.get("/api/v1/meta/error-codes", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(metaSeed.errorCodes);
  }),
];
