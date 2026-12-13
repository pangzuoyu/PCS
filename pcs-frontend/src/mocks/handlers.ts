/**
 * MSW handlers — 离线 mock server（P45-0-5 + QA 2026-09-16）
 *
 * `handlers` = OpenAPI 契约端点（meta 5 端点，OpenAPI drift 校验覆盖）
 * `devOnlyMockHandlers` = dev-only mock（mock-login + 10 个 seed 数据端点，
 *                          不参与 OpenAPI drift 校验，仅 dev 环境可见）
 *
 * seed 数据覆盖：QA 11 组件实例化所需的所有列表端点
 * （streams / assets / pipe-classes / pms / bedd / materials / pipe-line /
 *  workspaces / checklist 等）。详见 docs/qa-report-per-batch-2026-09-16.md。
 *
 * ## 哪些 fixture 有契约、哪些没有（2026-10-18，评审 #24）
 *
 * 30 个 mock 端点里只有 **24 个在 OpenAPI 里**，另外 6 个是刻意 mock-only
 * （`auth/mock-login`、`pms`、`bedd`、`pipe-line-list`、
 * `config/assets/{id}/revisions`）—— 它们**没有契约可漂移**，标注不了也不该标注。
 * 那 5 个端点的数据归 `seed/` 或本文件的 `RevVersion[]`（组件自有类型）。
 *
 * ⚠️ **`notifications` 已于 2026-10-21（P9A 收口）从 mock-only 名单里划掉** ——
 * P9A 交付了真的 `GET /notifications`（契约里有）⇒ 它**不再是**「没有契约可漂移」
 * 的那类。此前它返回**前端自造数组**（`category`/`summary`/`issued_at`/`unread`）
 * ⇒ 把「真端点返回 `{items, unread_count}`」这个漂移**藏住了** ⇒
 * 生产构建下 `MainLayout` 整个壳崩（TODO-065）。
 * ⇒ 现在通知 / 待办的 mock 一律**取契约类型**。
 *
 * 有契约的那些里，可标注的响应体一律用**生成的 OpenAPI 类型**标注。
 * 标注之前它们全是裸字面量：docstring 写着「OpenAPI drift 校验覆盖」，
 * 可那个校验只比 `required` 数组（`scripts/check-api-drift.sh:64`），
 * 字段**改名**与**改类型**都照过 —— 覆盖范围比那句话写的小得多。
 */
import { http, HttpResponse } from "msw";

import type { components } from "../types/api";

type StreamResponse = components["schemas"]["StreamResponse"];

type MeResponse = components["schemas"]["MeResponse"];
type ChecklistCompleteness = components["schemas"]["ChecklistCompleteness"];
type PsvCalculateResponse = components["schemas"]["app__api__v1__psv__CalculateResponse"];
type StandardProfileResponse = components["schemas"]["StandardProfileResponse"];
type VesselCalculateResponse = components["schemas"]["app__api__v1__vessel__CalculateResponse"];
type SepEquipCalculateResponse = components["schemas"]["app__api__v1__sep_equip__CalculateResponse"];
type HeatingValueCalcResponse = components["schemas"]["HeatingValueCalcResponse"];
type SaturationWaterContentResponse = components["schemas"]["SaturationWaterContentResponse"];
type MerkelResponse = components["schemas"]["MerkelResponse"];
type CoolTowerResultResponse = components["schemas"]["CoolTowerResultResponse"];
type CvCalculateResponse = components["schemas"]["CvCalculateResponse"];
type StreamBatchSubmitResponse = components["schemas"]["StreamBatchSubmitResponse"];
type ReviewLogItem = components["schemas"]["ReviewLogItem"];
type LineageGraphResponse = components["schemas"]["LineageGraphResponse"];
type BatchSucceededItem = components["schemas"]["BatchSucceededItem"];

import { heatHandlers } from "./heat";
import { signatureMatrixHandlers } from "./signatureMatrices";
import { changeNoticeHandlers } from "./changeNotices";
import { metaSeed, MOCK_TOKEN } from "./seed/meta";
import { seedAllowableStress, seedMaterials, seedToxicityClasses } from "./seed/common";
import { seedPipeClasses } from "./seed/pipe-classes";
import { seedPipeLineRows } from "./seed/pipe-line";
import { seedBedd, seedBeddUiSchema, seedPmsList, seedProjectTemplates } from "./seed/pms";
import { createdProjects } from "./seed/projects";
import { seedEquipmentList } from "./seed/equipment";
import {
  seedStreams,
} from "./seed/streams";
import { seedAssets } from "./seed/config";
import { seedChecklist, seedWorkspaces } from "./seed/workspaces";
import {
  seedProjects,
  seedProjectVersionSequence,
  seedUserProjects,
} from "./seed/projects";
import { seedDeliverables, seedWorkflowProgress } from "./seed/deliverables";
import {
  coolTowerResultStore,
  costEstResultStore,
  filtrationResultStore,
  flareResultStore,
  openChannelResultStore,
  psychroResultStore,
} from "./store";
import {
  ASSET_COEFF,
  ASSET_FORMULA,
  ASSET_PROJ,
  ASSET_STD,
  ASSET_TMPL,
  MOCK_USER_IDS,
  MOCK_PROJECT_ID,
  RECORD_1,
  STREAM_102,
  STATE_POINT_1,
  USER_BOB,
  newMockUuid,
} from "./seed/ids";
import {
  SCENARIO,
  seedCostEstResults,
  seedFiltrationResults,
  seedFlareResults,
  seedOpenChannelResults,
  seedPsychroResults,
} from "./seed/results";
import type { RevVersion } from "../components/common/RevTimeline";
// ⚠️ 通知 / 待办的 mock **取契约类型**，不取组件自有类型 ——
// 组件自有类型是漂移源（TODO-065）。
type NotificationItem = components["schemas"]["NotificationItemResponse"];
type NotificationList = components["schemas"]["NotificationListResponse"];
type Todo = components["schemas"]["TodoResponse"];
type TodoList = components["schemas"]["TodoListResponse"];

/**
 * 「保存冲突」三种 basis 的 409 信封（**按记录 id** 驱动 —— 浏览器 QA 可复现）。
 *
 * ⚠️ 信封形状取仓库统一格式 `{code, message, detail, trace_id}`，
 * 冲突对象在 `detail.conflict`（前端 `extractConflict` 按此取）。
 */
function conflictByScenario(recordId: string): {
  code: string;
  message: string;
  detail: { conflict: Record<string, unknown> };
  trace_id: string;
} | null {
  const basis =
    recordId === SCENARIO.conflictHash
      ? "record_hash"
      : recordId === SCENARIO.conflictUpdatedAt
        ? "updated_at"
        : recordId === SCENARIO.conflictNoBaseline
          ? "no_baseline"
          : null;
  if (!basis) return null;
  return {
    code: "RECORD_EDIT_CONFLICT",
    message: "该记录无法安全保存，请刷新后重新编辑",
    detail: {
      conflict: {
        record_type: "CoolingTowerResult",
        record_id: recordId,
        your_expected_hash: "a3f9c21d8b7e6f50",
        current_hash: "ffffffffffffffff",
        changed_by: "李四",
        changed_at: "2026-10-20T11:00:00Z",
        basis,
      },
    },
    trace_id: "mock-trace-1",
  };
}

/** 运行期新建的物流 id（契约 `StreamResponse.stream_id` = `format: uuid`）。 */
const NEW_STREAM_ID = newMockUuid('0001', 1);

/** JWT 守卫 — 无 token → 401 */
export function isAuthed(req: Request): boolean {
  const auth = req.headers.get("Authorization");
  return !!auth && auth.startsWith("Bearer ") && auth !== "Bearer ";
}

const ROLE_BY_USER: Record<string, string> = {
  alice: "DESIGNER",
  bob: "CHECKER",
  carol: "APPROVER",
  dan: "SYSTEM_ADMIN",
  // ⚠️ **角色够、授权缺**（P10-B 评审 #5）⇒ 前后端的「局外人」身份同名
  // ⇒ ⇒ 后端 `app/api/v1/mock_auth.py::MOCK_USERS` 里也有它
  erin: "DESIGNER",
};

/** V1 mock-only 端点：仅 dev 环境使用，不在 OpenAPI 中（QA fix / ISSUE-001 + 11 组件实例化） */
// P7-7+ actor 上下文一致性: mock-login + /auth/me 返回 user_id (与 backend
// 派生一致), 让 LoginPage setSession 拿到权威 actor id.
// ⚠️ `MOCK_USER_IDS` 已挪到 `seed/ids.ts`（批 S2l）⇒ ⇒ ⇒ ADMIN 用户列表里
//     alice / bob 那两行用的是**同一份** id ⇒ ⇒ ⇒ `/auth/me` 与
//     `GET /admin/users` 自洽。

/**
 * 通用 audit 的 seed 行（dev mock）—— 3 条 ⇒ 翻页看得出来。
 *
 * ⚠️ **显式类型**（`SeedAuditLogRow`）—— 数组字面量里的 `detail_json` 各不相同
 * （有 transition 的 / 只有 changed_fields 的 / 空的）⇒ 不标类型的话 TS 会把
 * 元素推成联合类型 ⇒ 读 `detail_json.transition` 直接编译不过。
 */
type SeedAuditLogRow = {
  audit_id: string;
  user_id: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  detail_json: { transition?: string; reason?: string | null; [key: string]: unknown };
  occurred_at: string;
};

const SEED_AUDIT_LOG_ITEMS: SeedAuditLogRow[] = [
  // ⚠️ 物流详情「校核记录」Tab 的三条（**状态转移**审计 ⇒ 按
  //    `detail_json.transition` 过滤）—— 另有一条**非**校对 transition
  //    （MARK_STALE）⇒ dev 里能看出「过滤掉了」。
  {
    audit_id: '66666666-6666-6666-6666-6666666666a1',
    user_id: '00000000-0000-0000-0000-000000000001',
    action: 'RECORD_TRANSITION',
    resource_type: 'streams',
    resource_id: STREAM_102,
    detail_json: { transition: 'SUBMIT_FOR_CHECK' },
    occurred_at: '2026-09-16T02:00:00+00:00',
  },
  {
    audit_id: '66666666-6666-6666-6666-6666666666a2',
    user_id: '00000000-0000-0000-0000-000000000002',
    action: 'APPROVAL_STEP_PASSED',
    resource_type: 'streams',
    resource_id: STREAM_102,
    detail_json: { transition: 'PASS_CHECK' },
    occurred_at: '2026-09-16T03:00:00+00:00',
  },
  {
    // ⚠️ **驳回**行带 reason ⇒ dev 里能走到「说明」列非空的分支
    audit_id: '66666666-6666-6666-6666-6666666666a4',
    user_id: '00000000-0000-0000-0000-000000000003',
    action: 'APPROVAL_STEP_REJECTED',
    resource_type: 'streams',
    resource_id: STREAM_102,
    detail_json: { transition: 'REJECT_CHECK', reason: '组成超差' },
    occurred_at: '2026-09-16T03:30:00+00:00',
  },
  {
    audit_id: '66666666-6666-6666-6666-6666666666a3',
    user_id: '00000000-0000-0000-0000-000000000001',
    action: 'RECORD_TRANSITION',
    resource_type: 'streams',
    resource_id: STREAM_102,
    // ⚠️ **不是**校对相关的 transition ⇒ 「校核记录」Tab 不得显示它
    detail_json: { transition: 'MARK_STALE' },
    occurred_at: '2026-09-16T04:00:00+00:00',
  },
  {
    audit_id: '66666666-6666-6666-6666-666666666666',
    user_id: '00000000-0000-0000-0000-000000000001',
    action: 'RECORD_CREATED',
    resource_type: 'config_energy_conversion_factors',
    resource_id: '42',
    detail_json: {},
    occurred_at: '2026-10-03T09:00:00+00:00',
  },
  {
    audit_id: '66666666-6666-6666-6666-666666666667',
    user_id: '00000000-0000-0000-0000-000000000001',
    action: 'RECORD_EDITED',
    resource_type: 'CoolingTowerResult',
    resource_id: RECORD_1,
    detail_json: { changed_fields: ['duty_kw'] },
    occurred_at: '2026-10-03T09:05:00+00:00',
  },
  {
    audit_id: '66666666-6666-6666-6666-666666666668',
    user_id: '00000000-0000-0000-0000-000000000002',
    action: 'USER_DISABLED',
    resource_type: 'user',
    resource_id: USER_BOB,
    detail_json: {},
    occurred_at: '2026-10-03T09:10:00+00:00',
  },
];

/**
 * 校核记录（`GET /streams/{id}/review-log`）的**校对相关转移**词表。
 *
 * ⚠️ **唯一口径在后端**（`pcs-backend/app/services/stream_review_log_service.py`
 *    的 `REVIEW_TRANSITIONS`）⇒ 这里只是 **mock 侧的同形拷贝** ⇒ 改后端时
 *    **必须**同步改这里（后端那份是从 `StateTransition` 枚举派生的）。
 *
 * ⚠️ 前端**页面**（`StreamReviewLogTab.tsx`）**不得**再过滤一遍 ——
 *    过滤只在服务端做（两处过滤 = 两个口径 = 迟早漂移）。
 */
const REVIEW_TRANSITIONS = ["SUBMIT_FOR_CHECK", "PASS_CHECK", "REJECT_CHECK"] as const;

/**
 * 校核记录响应体（**契约形状**：`ReviewLogItem[]`）。
 *
 * ⚠️ **按后端的口径过滤**（`stream_review_log_service.list_review_log`）：
 * `resource_type='streams'` + `resource_id` 精确匹配 + transition 白名单
 * ⇒ dev 里 mock 返回的行集合 == 生产里后端返回的行集合。
 *
 * ⚠️ **导出**是为了让 `tests/mocks/handlers.test.ts` 能拿 ajv 把它**对着契约
 * 校验** —— handler 返回什么就得是什么形状，不能靠「约定」。
 */
export function buildReviewLog(streamId: string): ReviewLogItem[] {
  return SEED_AUDIT_LOG_ITEMS.filter(
    (row) =>
      row.resource_type === "streams" &&
      row.resource_id === streamId &&
      row.detail_json.transition !== undefined &&
      (REVIEW_TRANSITIONS as readonly string[]).includes(row.detail_json.transition),
  )
    .sort((a, b) => a.occurred_at.localeCompare(b.occurred_at))
    .map((row) => ({
      transition: row.detail_json.transition as string,
      operator: row.user_id,
      occurred_at: row.occurred_at,
      detail: row.detail_json.reason ?? null,
    }));
}

/** 编译期断言：mock 产出的形状**就是**契约形状（契约改名 ⇒ `tsc` 红）。 */
const _reviewLogConforms: ReviewLogItem[] = buildReviewLog(STREAM_102);
void _reviewLogConforms;

/**
 * 血缘图的 mock 响应体（**契约派生** · P9B-4 T0-D · TODO-136）。
 *
 * ⚠️ 后端 `record_type='streams'` 走「按源引用查」⇒ **root 是合成的**
 *    （`data_lineage` 表里没有这一行）⇒：
 * - `source` = **物流来源**（录入通道 4 值：`MANUAL` / `SIM_IMPORT` /
 *   `EXCEL` / `LAB`）—— ⚠️ **不是** `StreamSourceType`（13 值）的词表；
 * - `lineage_id` = **真 uuid 形状**（后端是确定性 uuid5）⇒ 免得哪天
 *   `ajv-formats` 接上就红；
 * - `occurred_at` = **ISO 8601**（带时区）—— ⚠️ **格式与后端逐字一致**
 *   （`2026-09-15T14:00:00Z`）：后端三个血缘端点现在**共用** `LineageNode`
 *   具名 schema（P9B-4 评审 #4）⇒ pydantic 往返 ⇒ **UTC 序列化成 `Z`**
 *   ⇒ mock 若写 `+00:00` ⇒ dev 与 prod 的显示**不一样**。
 *
 * ⚠️ **导出**是为了让 `tests/mocks/handlers.test.ts` 能拿 ajv 把它**对着契约
 * 校验**（ce-code-review P2 #5 的教训：mock 必须契约派生，不是手抄）。
 */
export function buildLineageGraph(
  recordType: string,
  recordId: string,
): LineageGraphResponse {
  return {
    root: {
      lineage_id: "00000000-0000-4000-8000-000000000001",
      record_type: recordType,
      record_id: recordId,
      parent_lineage_id: null,
      source: "MANUAL",
      source_ref_type: null,
      source_ref_id: null,
      actor_user_id: null,
      change_summary: "物流本身（合成根节点）",
      occurred_at: "2026-09-15T14:00:00Z",
    },
    upstream: [],
    downstream: [],
  };
}

/** 编译期断言：mock 产出的形状**就是**契约形状（契约改名 ⇒ `tsc` 红）。 */
const _lineageGraphConforms: LineageGraphResponse = buildLineageGraph("streams", STREAM_102);
void _lineageGraphConforms;

/**
 * POST /cool-tower/merkel 的 mock 响应体（批 R · TODO-270）。
 *
 * ⚠️ **导出**（而不是塞在 handler 闭包里）⇒ ⇒ ⇒ 测试可以拿它做
 * ajv 契约校验（`tests/mocks/handlers.test.ts`）。
 *
 * 数值口径 = 后端手算（t1=40 / t2=30 / ia=80 / L/G=1.0 · 标准大气压
 * ⇒ KaV/L ≈ 0.9811，见 `pcs-backend/tests/api/v1/test_cool_tower_merkel_api.py`）。
 */
export const mockMerkelResponse: MerkelResponse = {
  // ⚠️ **批 S2k**：值取**后端重算值**（t1=40 / t2=30 / ia=80 / L/G=1.0 ⇒
  // `pcs-backend/tests/merkel_inputs.py::MERKEL_KAV_L`）⇒ ⇒ ⇒ 与后端的
  // `rel_tol=1e-9` 比对**能过** ⇒ ⇒ ⇒ 「计算 → 存为结果」整条链在 mock 通道
  // 上也成立（此前 0.9811 是四舍五入值 ⇒ 真库会 409）。
  kav_l: 0.9811336675149764,
  atmosphere_pa: 101325,
  atmosphere_source: "STANDARD",
  formula_ref: "API_CTI_ATC-105_§3.2.4.1",
};

/** 运行期新建的冷却塔结果 id 计数（批 S2l）。 */
let createdResultCounter = 1;

/**
 * POST /cool-tower/results 的 mock **201 响应体**（批 S2k）。
 *
 * ⚠️ **导出**（而不是塞在 handler 闭包里）⇒ ⇒ ⇒ 测试可以拿它做
 * ajv 契约校验（`tests/mocks/handlers.test.ts`）—— 形状对不上契约时红。
 */
export function buildCoolTowerResult(
  body: Record<string, unknown>,
): CoolTowerResultResponse {
  return {
    // ⚠️ **每建一行给一个唯一 id**（批 S2l）—— 否则两行新结果**同 id**
    //    ⇒ 列表页两行都指向同一条 ⇒ 「保存后看到新行」证明不了任何事。
    id: newMockUuid("0011", createdResultCounter++),
    project_id: String(body.project_id),
    workspace_id: String(body.workspace_id),
    tag_number: String(body.tag_number),
    standard_profile_code: String(body.standard_profile_code),
    calc_type: String(body.calc_type),
    sign_status: String(body.sign_status),
    record_hash: "c0ffee00c0ffee00",
    atmosphere_pa: 101325,
    atmosphere_source: "STANDARD",
    tower_type: (body.tower_type as string | undefined) ?? null,
    duty_kw: (body.duty_kw as number | undefined) ?? null,
    merkel_integral: (body.merkel_integral as number | undefined) ?? null,
    merkel_t1_c: (body.merkel_t1_c as number | undefined) ?? null,
    merkel_t2_c: (body.merkel_t2_c as number | undefined) ?? null,
    merkel_ia_kj_kg: (body.merkel_ia_kj_kg as number | undefined) ?? null,
    merkel_l_g_ratio: (body.merkel_l_g_ratio as number | undefined) ?? null,
    created_at: "2026-12-10T00:00:00Z",
    updated_at: "2026-12-10T00:00:00Z",
  };
}

const devOnlyMockHandlers = [
  // === 认证 ===
  // P7-7+ actor 上下文一致性: mock-login 返回 user_id (与 backend /auth/me
  // 派生一致), 让 LoginPage setSession 拿到权威 actor id.
  http.post("/api/v1/auth/mock-login", async ({ request }) => {
    const body = (await request.json()) as { username?: string };
    const username = body.username ?? "alice";
    const role = ROLE_BY_USER[username] ?? "DESIGNER";
    const user_id = MOCK_USER_IDS[username] ?? '00000000-0000-0000-0000-000000000001';
    return HttpResponse.json({
      access_token: MOCK_TOKEN,
      refresh_token: `${MOCK_TOKEN}.refresh`,
      token_type: "bearer",
      role,
      username,
      user_id,
    });
  }),
  http.get("/api/v1/auth/me", ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    }
    // dev-mode: 从 mock token 解析 username (token 简化用 'mock-user' 标记)
    const username = "alice"; // 简化: dev mode 默认 alice
    const role = ROLE_BY_USER[username] ?? "DESIGNER";
    const user_id = MOCK_USER_IDS[username] ?? '00000000-0000-0000-0000-000000000001';
    const body: MeResponse = { username, role, user_id };
    return HttpResponse.json(body);
  }),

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
      approval_depth: 1,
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
    return HttpResponse.json({ stream_id: NEW_STREAM_ID, sign_status: "IN_APPROVAL" });
  }),
  // === 批量提交校对（P9B-3b · 207 Multi-Status）===
  // ⚠️ 路径是**两段** ⇒ 不会与 `/streams/:stream_id/submit`（三段）抢路由。
  http.post("/api/v1/streams/batch-submit", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { stream_ids: string[]; dry_run?: boolean };
    return HttpResponse.json(
      buildBatchSubmitResponse(body.stream_ids, body.dry_run === true),
      { status: 207 },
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

  // `GET /api/v1/config/assets` 的 mock（2026-10-19，TODO-040 补齐）。
  // 此前这个 handler **被删过**：那时契约里没有 get，返回它就是替缺陷遮着
  // （dev 有数据、真后端 404，而 404 会被监控记成故障）。
  // 现在端点已存在 —— mock 按契约形状返，顺序是「先端点、后 mock」。
  http.get("/api/v1/config/assets", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const category = new URL(request.url).searchParams.get("category");
    const rows = category
      ? seedAssets.filter((a) => a.category === category)
      : seedAssets;
    return HttpResponse.json(rows);
  }),

  // === 管道等级 ===
  http.get("/api/v1/pipe-classes", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedPipeClasses);
  }),

  // === 物性 / 许用应力 / 毒性爆炸 ===
  //
  // ⚠️ **P10-C · T1（TODO-160）**：这三个 handler 现在**照抄契约的必填参数**
  // 与**返回形状**。
  //
  // ⚠️ **为什么 mock 必须和契约一样严**（「替身比被测物更宽容」）：
  // 此前这三个 handler **无视**参数、永远返整表 ⇒ ⇒ 前端漏传参数
  // （真后端会 **422**）在 mock 通道里**完全看不出来** ⇒ ⇒ 那正是
  // TODO-160 能在 mock 通道里一路绿灯的原因。
  // ⇒ ⇒ mock 现在：**缺参数 ⇒ 422**（与后端同一形状）· 命中不到 ⇒ 404。
  http.get("/api/v1/common/materials/search", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const keyword = (new URL(request.url).searchParams.get('keyword') ?? '').trim();
    if (!keyword) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_KEYWORD",
          message: "keyword 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端 `CommonService.search_material` 走 `chemicals.search_chemical`
    // ⇒ **单命中**（最多 1 条）⇒ mock 也只返**第一条**命中。
    const kw = keyword.toLowerCase();
    const hit = seedMaterials.find(
      (m) =>
        m.name.toLowerCase().includes(kw) ||
        (m.formula ?? '').toLowerCase().includes(kw) ||
        m.cas.toLowerCase().includes(kw),
    );
    return HttpResponse.json(hit ? [hit] : []);
  }),
  http.get("/api/v1/common/allowable-stress", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const params = new URL(request.url).searchParams;
    const material = (params.get('material') ?? '').trim();
    const tempRaw = params.get('temp_c');
    const tempC = tempRaw === null ? NaN : Number(tempRaw);
    if (!material || Number.isNaN(tempC)) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_MATERIAL",
          message: "material 与 temp_c 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端返的是**单条**（节点间还会线性插值）⇒ mock 照抄那份语义。
    const rows = seedAllowableStress.filter((s) => s.material === material);
    const exact = rows.find((s) => s.temp_c === tempC);
    if (exact) return HttpResponse.json(exact);
    const below = rows.filter((s) => s.temp_c < tempC).sort((a, b) => b.temp_c - a.temp_c)[0];
    const above = rows.filter((s) => s.temp_c > tempC).sort((a, b) => a.temp_c - b.temp_c)[0];
    if (!below || !above) {
      return HttpResponse.json(
        {
          code: "COMMON_MATERIAL_NOT_FOUND",
          message: `材料 ${material} / ${tempC}°C 不在 ASME B31.3 Table A-1`,
          detail: null,
          trace_id: "",
        },
        { status: 404 },
      );
    }
    const ratio = (tempC - below.temp_c) / (above.temp_c - below.temp_c);
    return HttpResponse.json({
      material,
      temp_c: tempC,
      stress_mpa: Number((below.stress_mpa + ratio * (above.stress_mpa - below.stress_mpa)).toFixed(3)),
      interpolated: true,
      source: 'ASME_B31.3_TABLE_A1',
    });
  }),
  http.get("/api/v1/common/safety", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const cas = (new URL(request.url).searchParams.get('cas') ?? '').trim();
    if (!cas) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_CAS",
          message: "cas 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端返的是**单条**（`_SAFETY_DATA` 的一次命中）⇒ mock 同形。
    const hit = seedToxicityClasses.find((c) => c.cas === cas);
    if (!hit) {
      return HttpResponse.json(
        {
          code: "COMMON_MATERIAL_NOT_FOUND",
          message: `CAS ${cas} 未命中`,
          detail: null,
          trace_id: "",
        },
        { status: 404 },
      );
    }
    return HttpResponse.json(hit);
  }),

  // === 管道一览表 ===
  http.get("/api/v1/projects/:project_id/pipe-line-list", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedPipeLineRows);
  }),

  // === 工作区 / 清单 ===
  http.get("/api/v1/workspaces", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedWorkspaces);
  }),
  // ⚠️ **单条工作区**（批 A3 · T1-a）—— 项目自带的 FORMAL 工作区**不在**
  //    `GET /workspaces` 的结果里（它属于项目，不属于当前用户）⇒ ⇒ ⇒ 前端
  //    只能按 id 取它的名字/类型 ⇒ ⇒ ⇒ mock 必须有这个端点。
  http.get("/api/v1/workspaces/:workspace_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const row = seedWorkspaces.find((w) => w.workspace_id === params.workspace_id);
    if (!row) {
      return HttpResponse.json(
        { code: "WORKSPACE_NOT_FOUND", message: `Workspace not found: ${params.workspace_id}` },
        { status: 404 },
      );
    }
    return HttpResponse.json(row);
  }),
  http.get("/api/v1/checklist/projects/:project_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedChecklist.filter((c) => c.project_id === params.project_id));
  }),
  http.get("/api/v1/checklist/projects/:project_id/completeness", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ 2026-10-18 契约修正：这里原本返 {total, completed, percent}，
    // 契约的 ChecklistCompleteness 是 required_* 七字段 + completeness_pct。
    // 字段名全对不上 ⇒ 真实后端下这个页面永远读不到数（undefined → 0%）。
    // ⚠️ 2026-10-18 契约修正：这里原本返 {total, completed, percent}，
    // 契约的 ChecklistCompleteness 是 required_* 三桶 + completeness_pct，
    // 字段名全对不上 ⇒ 真后端下这个页面永远读不到数（undefined → 0%）。
    //
    // 判定规则照抄 `checklist_service.py` 的 completeness()（DICT V3.1）——
    // mock 的意义就是「表现得像真端点」，规则不同就等于换了个 bug：
    //   required = input_category=='REQUIRED' 或（旧数据）required 且无 category
    //   blocked  = NOT_STARTED / IN_PROGRESS；assumed 视同通过
    //   required_total=0 → 100%（后端防除零，不是 0）
    const items = seedChecklist.filter((c) => c.project_id === params.project_id);
    const required = items.filter(
      (i) => i.input_category === "REQUIRED" || (i.required && !i.input_category),
    );
    const verified = required.filter((i) => i.status === "VERIFIED").length;
    const assumed = required.filter((i) => i.status === "ASSUMED").length;
    const blocked = required.filter(
      (i) => i.status === "NOT_STARTED" || i.status === "IN_PROGRESS",
    ).length;
    const body: ChecklistCompleteness = {
      project_id: String(params.project_id),
      total: items.length,
      required_total: required.length,
      required_verified: verified,
      required_assumed: assumed,
      required_blocked: blocked,
      completeness_pct:
        required.length > 0
          ? Math.round((100 * (verified + assumed)) / required.length * 100) / 100
          : 100,
    };
    return HttpResponse.json(body);
  }),

  // === 通知中心（P9A 收口：改回**契约形状**）===
  // ⚠️ 原先这里返回 `seedNotifications`（**前端自造的数组**）⇒ 把
  // 「真实端点返回 `{items, unread_count}`」这个漂移**藏住了** ⇒
  // 生产构建（MSW 被 tree-shake 移除）下 `MainLayout` 整个壳崩
  // （TODO-065）。⇒ mock 必须与真端点**同形**。
  http.get("/api/v1/notifications", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(buildNotificationList());
  }),

  // === 我的待办（P9A 收口 · SPEC §6.22 · 实时计算，不落库）===
  http.get("/api/v1/todos", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(buildTodoList());
  }),

  // === 资产版本历史（RevTimeline）===
  http.get("/api/v1/config/assets/:asset_id/revisions", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedRevisions.filter((r) => r.asset_id === params.asset_id));
  }),

  // === P5-3 PSV 计算 ===
  http.post("/api/v1/psv/calculate", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(mockPsvCalculateResult, { status: 201 });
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
    const body = (await request.json().catch(() => ({}))) as {
      project_id?: string;
      tag_number?: string;
    };
    // ⚠️ 2026-10-18 契约修正：原来返 vessel_id/project_id/tag_number/
    // design_stage/output_json/created_at —— 契约里**一个都没有**。
    // 真后端返统一 CalculateResponse 形状（主键叫 calc_id）。
    const res: VesselCalculateResponse = {
      calc_id: "00000000-0000-0000-0000-000000000000",
      calc_type: "VESSEL",
      record_hash: "msw-vessel-hash",
      stream_id: "00000000-0000-0000-0000-000000000001",
      lineage_ids: [],
      result: { mock: true, source: "msw", tag_number: body.tag_number ?? "V-001" },
      outlet_stream_id: "00000000-0000-0000-0000-000000000088",
      outlet_stream_name: `S-VESSEL-${body.tag_number ?? "V-001"}-MSW`,
    };
    return HttpResponse.json(res, { status: 201 });
  }),

  http.post("/api/v1/sep-equip/calculate", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as {
      project_id?: string;
      tag_number?: string;
    };
    // ⚠️ 2026-10-18 契约修正：同 vessel —— 契约是统一 CalculateResponse 形状。
    const res: SepEquipCalculateResponse = {
      calc_id: "00000000-0000-0000-0000-000000000000",
      calc_type: "SEP_EQUIP",
      record_hash: "msw-sep-hash",
      stream_id: "00000000-0000-0000-0000-000000000001",
      lineage_ids: [],
      result: { mock: true, source: "msw", tag_number: body.tag_number ?? "S-001" },
      outlet_stream_id: "00000000-0000-0000-0000-000000000088",
      outlet_stream_name: `S-SEP-${body.tag_number ?? "S-001"}-MSW`,
    };
    return HttpResponse.json(res, { status: 201 });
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
      flue_gas_composition: { CO2: 0.087, H2O: 0.173, N2: 0.73, O2: 0.0 },
      flue_gas_mw_kg_per_kmol: 27.6,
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
      record_hash: "msw-cv-hash",
      outlet_stream_id: "00000000-0000-0000-0000-0000000000c8",
    };
    return HttpResponse.json(res, { status: 201 });
  }),
];

/** P5-3 PSV 计算 mock 响应 — 固定 FIRE 场景输出（V1.2 SPEC §7.11.5 字段对齐） */
const mockPsvCalculateResult: PsvCalculateResponse = {
  calc_id: '00000000-0000-0000-0000-000000000099',
  calc_type: 'PSV',
  record_hash: 'a1b2c3d4e5f60718',
  stream_id: '00000000-0000-0000-0000-000000000001',
  lineage_ids: ['00000000-0000-0000-0000-000000000050'],
  outlet_stream_id: '00000000-0000-0000-0000-000000000088',
  outlet_stream_name: 'S-PSV-301-PSV-OUT',
  result: {
    relief_scenario: 'FIRE',
    aggregate: { dominant_scenario: 'FIRE', case_count: 1, per_scenario_json: {} },
    relief_area: {
      area_required_m2: 0.001234,
      medium: 'GAS',
      formula_ref: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
    },
    orifice: {
      selected_size: 'D',
      actual_area_m2: 0.00171,
      inlet_size: '4 inch',
      outlet_size: '6 inch',
    },
    set_pressure_pa: 200000.0,
    blowdown_fraction: 0.05,
    standard_profile_code: 'API',
    standard_refs_json: {
      fire_case: { standard: 'API_521', version: '7th', clause: '§5.15.2.2.1' },
      relief_area: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
      orifice: { standard: 'API_526', version: '7th', clause: 'Table 1' },
    },
    formula_ref_json: {
      dominant_scenario: 'FIRE',
      fire_case_or_other: { standard: 'API_521', version: '7th', clause: '§5.15.2.2.1' },
      relief_area: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
      orifice: { standard: 'API_526', version: '7th', clause: 'Table 1' },
    },
  },
};

/** P5-3 PSV 项目标准配置 mock seed — API/7th 默认 */
export const mockPsvStandardProfile: StandardProfileResponse = {
  profile_id: '00000000-0000-0000-0000-000000000200',
  project_id: '00000000-0000-0000-0000-000000000001',
  discipline: 'PSV',
  profile_code: 'API',
  standard_refs_json: {
    fire_case: { standard: 'API_521', version: '7th', clause: '§5.15.2.2.1' },
    relief_area: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
    orifice: { standard: 'API_526', version: '7th', clause: 'Table 1' },
  },
  approval_json: null,
  is_default: true,
  migrated_default: false,
  effective_from: '2026-09-17T00:00:00Z',
  effective_to: null,
  approved_by: null,
  created_at: '2026-09-17T00:00:00Z',
  updated_at: '2026-09-17T00:00:00Z',
};

/**
 * 通知 seed — **契约形状**（`NotificationItemResponse`）。
 *
 * ⚠️ P9A 收口前这里是**前端自造形状**（`category` / `summary` / `issued_at` /
 * `unread`），与真端点的 `{items, unread_count}` **完全不同** ⇒
 * mock 把漂移藏住，生产构建必崩（TODO-065）。
 * ⇒ mock 与真端点**必须同形**：mock 是契约的**替身**，不是它的装饰。
 *
 * 四种 kind 各覆盖一条；前两条未读（`read_at` 为 null）。
 */
const seedNotifications: NotificationItem[] = [
  { notification_id: '11111111-1111-1111-1111-111111111101', kind: 'SIGN_COMPLETED', title: 'Rev C 已签署', body: '校核 alice 已签署物流 S-101 的校核请求', detail: null, created_at: '2026-10-20T04:00:00Z', read_at: null },
  { notification_id: '11111111-1111-1111-1111-111111111102', kind: 'STEP_RETURNED', title: 'P-2001 管道设计被退回', body: '管道计算结果等待复核', detail: null, created_at: '2026-10-20T03:30:00Z', read_at: null },
  { notification_id: '11111111-1111-1111-1111-111111111103', kind: 'CHANGE_NOTICE_APPROVED', title: 'S-101 流量变更已批准', body: '流量 1000 → 1100 kg/h，影响 3 条计算', detail: null, created_at: '2026-10-20T04:30:00Z', read_at: '2026-10-20T05:00:00Z' },
  { notification_id: '11111111-1111-1111-1111-111111111104', kind: 'PROXY_RECORDED', title: '客户批准已代录', body: '代理 alice 代录了客户批准', detail: null, created_at: '2026-10-19T22:00:00Z', read_at: '2026-10-19T23:00:00Z' },
  { notification_id: '11111111-1111-1111-1111-111111111105', kind: 'SIGN_COMPLETED', title: '签署流程完成', body: '今晚 22:00 数据库例行维护', detail: null, created_at: '2026-10-19T18:00:00Z', read_at: '2026-10-19T19:00:00Z' },
];

/** 待办 seed — **契约形状**（`TodoResponse`）；实时计算的结果，不落库。 */
const seedTodos: Todo[] = [
  { deliverable_id: '22222222-2222-2222-2222-222222222201', version_id: '33333333-3333-3333-3333-333333333301', project_id: '00000000-0000-0000-0000-000000000001', step_order: 2, step_role: 'CHECKER', title: '物流 S-101 计算书待校核' },
  { deliverable_id: '22222222-2222-2222-2222-222222222202', version_id: '33333333-3333-3333-3333-333333333302', project_id: '00000000-0000-0000-0000-000000000001', step_order: 3, step_role: 'APPROVER', title: '管道 P-2001 计算书待批准' },
];

/**
 * 通知列表响应体（**契约形状**）。
 *
 * ⚠️ 导出是为了让 `tests/mocks/handlers.test.ts` 能拿 ajv 把它**对着契约校验**
 * —— handler 返回什么就得是什么形状，不能靠「约定」。
 */
export function buildNotificationList(): NotificationList {
  return {
    items: seedNotifications,
    unread_count: seedNotifications.filter((n) => n.read_at === null).length,
  };
}

/** 待办列表响应体（**契约形状**）；导出同上，理由相同。 */
export function buildTodoList(): TodoList {
  return { items: seedTodos, total: seedTodos.length };
}

/**
 * 批量提交校对的响应体（**契约形状**：`StreamBatchSubmitResponse`）。
 *
 * ⚠️ 导出同上，理由相同 —— 这个端点进了契约（P9B-3b）⇒ mock 与真端点
 * **必须同形**，否则 207 的形状漂移会被 dev mock 藏住（TODO-065 的形状）。
 */
export function buildBatchSubmitResponse(
  streamIds: string[],
  dryRun = false,
): StreamBatchSubmitResponse {
  const succeeded: BatchSucceededItem[] = streamIds.map((id) => ({
    status: "succeeded",
    stream_id: id,
    from_status: "DRAFT",
    to_status: "IN_APPROVAL",
    note: null,
  }));
  return {
    // ⚠️ 契约里 `batch_id` 是 **uuid 格式** ⇒ mock 用真 uuid 形状，
    //    免得哪天 ajv-formats 接上就红。
    batch_id: "00000000-0000-4000-8000-00000000b001",
    total: succeeded.length,
    succeeded,
    failed: [],
    dry_run: dryRun,
    warning: null,
  };
}

/** Rev seed — 4 个 Rev 字母覆盖 ISSUED_FOR_DESIGN/REVIEW/CONSTRUCTION/USE */
const seedRevisions: (RevVersion & { asset_id: string })[] = [
  // ASSET_FORMULA（Antoine 方程）— 4 Rev
  { asset_id: ASSET_FORMULA, version_id: 'v-a-formula-001-A', rev_letter: 'A', issued_at: '2026-08-01T09:00:00Z', status: 'ISSUED_FOR_DESIGN', signatures: [{ role: '设计', signer_name: 'alice', signed_at: '2026-08-01T10:00:00Z' }], snapshot_hash: 'a1b2c3d4', snapshot_hash_full: 'a1b2c3d4e5f6789012345' },
  { asset_id: ASSET_FORMULA, version_id: 'v-a-formula-001-B', rev_letter: 'B', issued_at: '2026-08-15T09:00:00Z', status: 'ISSUED_FOR_REVIEW', signatures: [{ role: '设计', signer_name: 'alice', signed_at: '2026-08-15T10:00:00Z' }, { role: '校核', signer_name: 'bob', signed_at: '2026-08-15T15:00:00Z' }], snapshot_hash: 'b2c3d4e5', snapshot_hash_full: 'b2c3d4e5f6789012345a' },
  { asset_id: ASSET_FORMULA, version_id: 'v-a-formula-001-C', rev_letter: 'C', issued_at: '2026-09-05T09:00:00Z', status: 'ISSUED_FOR_CONSTRUCTION', affected: true, signatures: [{ role: '设计', signer_name: 'alice' }, { role: '校核', signer_name: 'bob' }, { role: '审核', signer_name: 'carol', signed_at: '2026-09-05T16:00:00Z' }], snapshot_hash: 'c3d4e5f6', snapshot_hash_full: 'c3d4e5f6789012345abc' },
  { asset_id: ASSET_FORMULA, version_id: 'v-a-formula-001-D', rev_letter: 'D', issued_at: '2026-09-10T09:00:00Z', status: 'ISSUED_FOR_USE', signatures: [], snapshot_hash: 'f7a8b9c0', snapshot_hash_full: 'f7a8b9c0d1e2f3a4b5c6d' },
  // 其他资产 — 简化给 2 Rev
  { asset_id: ASSET_COEFF, version_id: 'v-a-coeff-002-A', rev_letter: 'A', issued_at: '2026-08-20T09:00:00Z', status: 'ISSUED_FOR_REVIEW', signatures: [{ role: '设计', signer_name: 'bob', signed_at: '2026-08-20T10:00:00Z' }], snapshot_hash: 'a1b2c3d4', snapshot_hash_full: 'a1b2c3d4e5f67890abcde' },
  { asset_id: ASSET_COEFF, version_id: 'v-a-coeff-002-B', rev_letter: 'B', issued_at: '2026-09-12T14:30:00Z', status: 'ISSUED_FOR_USE', signatures: [], snapshot_hash: 'a1b2c3d4', snapshot_hash_full: 'a1b2c3d4e5f6789012345' },
  { asset_id: ASSET_TMPL, version_id: 'v-a-tmpl-003-A', rev_letter: 'A', issued_at: '2026-09-15T16:45:00Z', status: 'ISSUED_FOR_REVIEW', signatures: [], snapshot_hash: 'b2c3d4e5', snapshot_hash_full: 'b2c3d4e5f67890abc1234' },
  { asset_id: ASSET_PROJ, version_id: 'v-a-proj-004-A', rev_letter: 'A', issued_at: '2026-09-16T01:20:00Z', status: 'ISSUED_FOR_DESIGN', signatures: [], snapshot_hash: 'c3d4e5f6', snapshot_hash_full: 'c3d4e5f67890abcdef1234' },
  { asset_id: ASSET_STD, version_id: 'v-a-std-005-A', rev_letter: 'A', issued_at: '2026-07-01T09:00:00Z', status: 'ISSUED_FOR_CONSTRUCTION', affected: true, signatures: [{ role: '设计', signer_name: 'dan' }, { role: '校核', signer_name: 'dan' }, { role: '审核', signer_name: 'dan' }], snapshot_hash: 'd4e5f678', snapshot_hash_full: 'd4e5f67890abcdef12345' },
  { asset_id: ASSET_STD, version_id: 'v-a-std-005-B', rev_letter: 'B', issued_at: '2026-08-15T09:00:00Z', status: 'ISSUED_FOR_USE', signatures: [], snapshot_hash: 'd4e5f678', snapshot_hash_full: 'd4e5f67890abcdef1234b' },
  { asset_id: ASSET_STD, version_id: 'v-a-std-005-C', rev_letter: 'C', issued_at: '2026-08-30T10:15:00Z', status: 'ISSUED_FOR_USE', affected: true, signatures: [], snapshot_hash: 'd4e5f678', snapshot_hash_full: 'd4e5f67890abcdef1234c' },
];

// === P7-6B 冷却水 / 综合能耗 mock（V1 dev-only, 走 devOnlyMockHandlers）===
const utilSeedHeatExchange = [
  {
    id: '00000000-0000-0000-0000-000000000001',
    project_id: '00000000-0000-0000-0000-000000000001',
    workspace_id: '00000000-0000-0000-0000-000000000002',
    equipment_tag: 'CW-001',
    steam_pressure_mpa_gauge: 0,
    steam_quality_pct: 0,
    return_condensate_pct: 0,
    temperature_class: 'LP',
    medium_type: 'CIRCULATING_WATER',
    pressure_level: null,
    steam_consumption_t_h: 10.0,
    operating_hours_per_year: 8000,
    annual_consumption_t: 80000.0,
    source: 'MANUAL',
  },
  {
    id: '00000000-0000-0000-0000-000000000002',
    project_id: '00000000-0000-0000-0000-000000000001',
    workspace_id: '00000000-0000-0000-0000-000000000002',
    equipment_tag: 'ST-MP-001',
    steam_pressure_mpa_gauge: 1.0,
    steam_quality_pct: 99.0,
    return_condensate_pct: 80.0,
    temperature_class: 'MP',
    medium_type: 'STEAM',
    pressure_level: '0_8_TO_1_2_MPA',
    steam_consumption_t_h: 5.0,
    operating_hours_per_year: 8000,
    annual_consumption_t: 40000.0,
    source: 'MANUAL',
  },
];

const utilSeedEnergySummary = {
  id: '00000000-0000-0000-0000-000000000010',
  project_id: '00000000-0000-0000-0000-000000000001',
  workspace_id: '00000000-0000-0000-0000-000000000002',
  business_year: 2026,
  source: 'CALCULATION',
  electricity_kwh_yr: 102000.0,
  fuel_gas_nm3_yr: 0.0,
  steam_t_yr: 20000.0,
  water_t_yr: 0.0,
  gas_nm3_yr: 0.0,
  low_temp_heat_gj_yr: 0.0,
  annual_total_energy: 55927200.0,
  toe_conversion_factor: 0.0,
  standard_coal_factor: 0.0,
  total_toe: 1528.772,
  total_standard_coal_kg: 2183960.0,
  tolerance_pct: null,
  tolerance_status: 'NA',
  electricity_value_type: 'EQUIVALENT',
  r1_classification: {
    steam_by_pressure_level: { '0_8_TO_1_2_MPA': 20000.0 },
    // e2e energy_summary.spec 断言 GASFIELD_GAS 行 (与 vitest 独立 seed 对齐)
    fuel_gas_by_source: { GASFIELD_GAS: 24694992.0 },
    water_by_type: {},
  },
  computed_at: '2026-10-02T00:00:00Z',
  created_at: '2026-10-02T00:00:00Z',
  updated_at: null,
};

devOnlyMockHandlers.push(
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
      business_year: Number(body.business_year ?? 2026),
      electricity_value_type: String(body.electricity_value_type ?? 'EQUIVALENT'),
    });
  }),

  // === F-P2-009 Sprint 3 / Issue 7 Audit Query (3 endpoints) ===

  // /config-audit: DESIGNER+ 可查 (公司级全局, 无 project 隔离).
  http.get('/api/v1/config-audit', ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    const url = new URL(request.url);
    const assetId = url.searchParams.get('asset_id');
    const seed = [
      {
        audit_id: '11111111-1111-1111-1111-111111111111',
        user_id: '00000000-0000-0000-0000-000000000001',
        action: 'CONFIG_R1_BACKFILL',
        resource_type: 'config_energy_conversion_factors',
        resource_id: '42',
        detail_json: {
          energy_type: 'ELECTRICITY',
          value_type: 'EQUIVALENT',
          toe_factor: 0.086,
          standard_coal_factor: 0.1229,
          reason: 'F-P0-001 R1 backfill (Sprint 3 Issue 6)',
        },
        occurred_at: '2026-10-03T08:00:00+00:00',
      },
      {
        audit_id: '22222222-2222-2222-2222-222222222222',
        user_id: '00000000-0000-0000-0000-000000000001',
        action: 'CONFIG_R1_BACKFILL',
        resource_type: 'config_energy_conversion_factors',
        resource_id: '99',
        detail_json: { energy_type: 'STEAM', pressure_level: 'GE_7_0_MPA' },
        occurred_at: '2026-10-03T08:01:00+00:00',
      },
    ];
    const filtered = assetId
      ? seed.filter((s) => s.resource_id === String(assetId))
      : seed;
    return HttpResponse.json({
      items: filtered,
      total: filtered.length,
      limit: 50,
      offset: 0,
    });
  }),

  // /equipment-deletion-audit: DESIGNER+ + project_id 必传.
  http.get('/api/v1/equipment-deletion-audit', ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    const url = new URL(request.url);
    const projectId = url.searchParams.get('project_id');
    if (!projectId) {
      return HttpResponse.json(
        { code: 'FORBIDDEN', message: 'project_id required for non-system-admin' },
        { status: 403 },
      );
    }
    return HttpResponse.json({
      items: [
        {
          audit_id: '33333333-3333-3333-3333-333333333333',
          equipment_id: '44444444-4444-4444-4444-444444444444',
          project_id: projectId,
          workspace_id: '55555555-5555-5555-5555-555555555555',
          equipment_tag: 'E-001',
          deleted_by: '00000000-0000-0000-0000-000000000001',
          orphan_records: { power_items: [], fuel_gas: [], heat_exchange: [] },
          occurred_at: '2026-10-03T07:00:00+00:00',
          reason: 'mock deletion',
        },
      ],
      total: 1,
      limit: 50,
      offset: 0,
    });
  }),

  // /audit-logs: SYSTEM_ADMIN only (403 if non-admin).
  http.get('/api/v1/audit-logs', ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    }
    // dev mode: 永远返回 (简化 — 实际后端会做 SYSTEM_ADMIN gate)
    // ⚠️ **认 limit / offset**（此前恒回全部 + limit=50/offset=0）⇒ 前端做
    //    **服务端分页**时，mock 给的永远是第 1 页 ⇒ dev 里翻页看不到变化。
    const url = new URL(request.url);
    const limit = Number(url.searchParams.get('limit') ?? '50');
    const offset = Number(url.searchParams.get('offset') ?? '0');
    return HttpResponse.json({
      items: SEED_AUDIT_LOG_ITEMS.slice(offset, offset + limit),
      total: SEED_AUDIT_LOG_ITEMS.length,
      limit,
      offset,
    });
  }),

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
);
/** 后端 OpenAPI 契约端点（meta 5 端点）。handlers 数组统一导出；test 端 OpenAPI drift
 * 校验只针对这一组，devOnlyMockHandlers 通过拼接传入 setupWorker。 */
export const handlers = [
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
    return HttpResponse.json(seedPmsList);
  }),
  http.get("/api/v1/projects/:project_id/bedd", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedBedd);
  }),
  // ⚠️ **`PUT` handler 此前是零**（P10-K · W-13）⇒ ⇒ ⇒ BEDD 页在 dev/mock
  //   通道**保存不了** ⇒ ⇒ ⇒ 页面上「保存」永远报错 ⇒ ⇒ ⇒ 而**没人发现**
  //   ⇒ ⇒ ⇒ ⇒ 因为「读」是好的 ⇒ ⇒ ⇒ ⇒ 只在真保存那一刻才炸。
  // ⇒ ⇒ ⇒ 现在补上（**整份替换**，与真端点同语义）。
  http.put("/api/v1/projects/:project_id/bedd", async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const body = (await request.json()) as { document?: Record<string, unknown> };
    return HttpResponse.json({
      ...seedBedd,
      document: body?.document ?? {},
      updated_at: new Date().toISOString(),
    });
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

// === TODO-079 签署矩阵管理面（P9A-DLV-011 T3 的前端）===
// ⚠️ 这组端点**已在 OpenAPI 契约里**（P9A-DLV-011 交付）⇒ mock 形状必须与
// 契约一致（`components['schemas'][...]`）⇒ 放在 `handlers` 组（参与 drift
// 校验），不是 dev-only。
export const mockAuthToken = MOCK_TOKEN;
export { devOnlyMockHandlers };

/** 契约端点（参与 OpenAPI drift 校验）：meta 5 端点 + 签署矩阵 + 变更单。 */
export const contractHandlers = [...handlers, ...signatureMatrixHandlers, ...changeNoticeHandlers];