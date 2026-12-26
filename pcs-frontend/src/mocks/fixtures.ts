/**
 * MSW mock 的**共享 fixture / helper**（TODO-098 拆分产物）。
 *
 * ⚠️ **本模块不得 import `handlers.ts`** —— `handlers.ts` 是聚合器（re-export +
 *   拼数组）⇒ ⇒ ⇒ 反向 import 会成环。
 *   （历史上 `src/mocks/results.ts` 从 `handlers.ts` 取 `isAuthed` ⇒ 拆分时
 *   改成从这里取 ⇒ 环消失。）
 *
 * 这里只放**被多个域模块共用**的顶层定义 + 契约类型别名；
 * 只被一个域用的东西留在那个域模块里。
 */
import type { components } from "../types/api";
import type { RevVersion } from "../components/common/RevTimeline";

import {
  ASSET_COEFF,
  ASSET_FORMULA,
  ASSET_PROJ,
  ASSET_STD,
  ASSET_TMPL,
  RECORD_1,
  STREAM_102,
  USER_BOB,
  newMockUuid,
} from "./seed/ids";
import { SCENARIO } from "./seed/results";

export type StreamResponse = components["schemas"]["StreamResponse"];

export type MeResponse = components["schemas"]["MeResponse"];
export type ChecklistCompleteness = components["schemas"]["ChecklistCompleteness"];
export type PsvCalculateResponse = components["schemas"]["app__api__v1__psv__CalculateResponse"];
export type StandardProfileResponse = components["schemas"]["StandardProfileResponse"];
export type VesselCalculateResponse = components["schemas"]["app__api__v1__vessel__CalculateResponse"];
export type SepEquipCalculateResponse = components["schemas"]["app__api__v1__sep_equip__CalculateResponse"];
export type HeatingValueCalcResponse = components["schemas"]["HeatingValueCalcResponse"];
export type SaturationWaterContentResponse = components["schemas"]["SaturationWaterContentResponse"];
export type MerkelResponse = components["schemas"]["MerkelResponse"];
export type CoolTowerResultResponse = components["schemas"]["CoolTowerResultResponse"];
export type CvCalculateResponse = components["schemas"]["CvCalculateResponse"];
export type StreamBatchSubmitResponse = components["schemas"]["StreamBatchSubmitResponse"];
export type ReviewLogItem = components["schemas"]["ReviewLogItem"];
export type LineageGraphResponse = components["schemas"]["LineageGraphResponse"];
export type BatchSucceededItem = components["schemas"]["BatchSucceededItem"];
export type NotificationItem = components["schemas"]["NotificationItemResponse"];
export type NotificationList = components["schemas"]["NotificationListResponse"];
export type Todo = components["schemas"]["TodoResponse"];
export type TodoList = components["schemas"]["TodoListResponse"];

/**
 * 通用 audit 的 seed 行（dev mock）—— 3 条 ⇒ 翻页看得出来。
 *
 * ⚠️ **显式类型**（`SeedAuditLogRow`）—— 数组字面量里的 `detail_json` 各不相同
 * （有 transition 的 / 只有 changed_fields 的 / 空的）⇒ 不标类型的话 TS 会把
 * 元素推成联合类型 ⇒ 读 `detail_json.transition` 直接编译不过。
 */
export type SeedAuditLogRow = {
  audit_id: string;
  user_id: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  detail_json: { transition?: string; reason?: string | null; [key: string]: unknown };
  occurred_at: string;
};

/**
 * 「保存冲突」三种 basis 的 409 信封（**按记录 id** 驱动 —— 浏览器 QA 可复现）。
 *
 * ⚠️ 信封形状取仓库统一格式 `{code, message, detail, trace_id}`，
 * 冲突对象在 `detail.conflict`（前端 `extractConflict` 按此取）。
 */
export function conflictByScenario(recordId: string): {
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
export const NEW_STREAM_ID = newMockUuid('0001', 1);

/** JWT 守卫 — 无 token → 401 */
export function isAuthed(req: Request): boolean {
  const auth = req.headers.get("Authorization");
  return !!auth && auth.startsWith("Bearer ") && auth !== "Bearer ";
}

export const ROLE_BY_USER: Record<string, string> = {
  alice: "DESIGNER",
  bob: "CHECKER",
  carol: "APPROVER",
  dan: "SYSTEM_ADMIN",
  // ⚠️ **角色够、授权缺**（P10-B 评审 #5）⇒ 前后端的「局外人」身份同名
  // ⇒ ⇒ 后端 `app/api/v1/mock_auth.py::MOCK_USERS` 里也有它
  erin: "DESIGNER",
};

export const SEED_AUDIT_LOG_ITEMS: SeedAuditLogRow[] = [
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
  ia_kj_kg: 80,
  air_temperature_c: 30,
  air_humidity_pct: 60,
  air_source: "PROJECT_BEDD",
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

/** P5-3 PSV 计算 mock 响应 — 固定 FIRE 场景输出（V1.2 SPEC §7.11.5 字段对齐） */
export const mockPsvCalculateResult: PsvCalculateResponse = {
  calc_id: '00000000-0000-0000-0000-000000000099',
  calc_type: 'PSV',
  record_hash: 'a1b2c3d4e5f60718',
  stream_id: '00000000-0000-0000-0000-000000000001',
  lineage_ids: ['00000000-0000-0000-0000-000000000050'],
  outlet_stream_id: '00000000-0000-0000-0000-000000000088',
  outlet_stream_name: 'S-PSV-301-PSV-OUT',
  result: {
    relief_scenario: 'FIRE',
    relief_case: {
      scenario: 'FIRE',
      relief_mass_flow_kgs: 0.5,
      relief_volume_flow_m3s: 0.4,
      formula_ref: { standard: 'API_521', version: '7th', clause: '§4.4.13.2.4.2 Eq.7/8' },
    },
    aggregate: {
      max_relief_mass_flow_kgs: 0.5,
      max_relief_volume_flow_m3s: 0.4,
      dominant_scenario: 'FIRE',
      case_count: 1,
    },
    relief_area: {
      area_required_m2: 0.001234,
      orifice_diameter_m: 0.0397,
      phase: 'GAS',
      orifice_table_status: 'OK',
      medium: 'GAS',
      formula_ref: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
    },
    orifice: {
      selected_size: 'D',
      actual_area_m2: 0.00171,
      required_area_m2: 0.001234,
      oversize_ratio: 1.386,
      oversize_warning: null,
      inlet_size: '4 inch',
      outlet_size: '6 inch',
      formula_ref: { standard: 'API_526', version: '7th', clause: 'Table 1' },
    },
    set_pressure_pa: 200000.0,
    relief_pressure_pa: 221325.0,
    blowdown_fraction: 0.05,
    inlet_size: '2 inch',
    outlet_size: '3 inch',
    inlet_size_source: 'AUTO_API526',
    outlet_size_source: 'AUTO_API526',
    line_pressure_drop: {
      source: 'PIPE_PRESSURE_DROP_SERVICE',
      standard: 'API_520',
      fluid_phase: 'GAS',
      inlet: {
        side: 'inlet',
        size: '2 inch',
        diameter_m: 0.0525,
        length_m: 5,
        fittings_k: 0.5,
        flow_rate_m3s: 0.4,
        fluid_density_kg_m3: 2.5,
        fluid_viscosity_pa_s: 0.000012,
        limit_pct: 3,
        dp_friction_pa: 1200,
        dp_fittings_pa: 300,
        dp_total_pa: 1500,
        dp_total_kpa: 1.5,
        dp_pct_of_set: 0.75,
        friction_factor: 0.021,
        reynolds: 120000,
        flow_regime: 'TURBULENT',
        confidence: 'HIGH',
        need_two_phase: false,
        check_result: 'PASS',
        warnings: [],
      },
      outlet: {
        side: 'outlet',
        size: '3 inch',
        diameter_m: 0.0779,
        length_m: 10,
        fittings_k: 1.5,
        flow_rate_m3s: 0.4,
        fluid_density_kg_m3: 2.5,
        fluid_viscosity_pa_s: 0.000012,
        limit_pct: 10,
        dp_friction_pa: 900,
        dp_fittings_pa: 500,
        dp_total_pa: 1400,
        dp_total_kpa: 1.4,
        dp_pct_of_set: 0.7,
        built_up_backpressure_pct: 0.7,
        friction_factor: 0.02,
        reynolds: 80000,
        flow_regime: 'TURBULENT',
        confidence: 'HIGH',
        need_two_phase: false,
        check_result: 'PASS',
        warnings: [],
      },
      params: {
        inlet_length_m: 5,
        outlet_length_m: 10,
        inlet_fittings_k: 0.5,
        outlet_fittings_k: 1.5,
        roughness_m: 0.000046,
      },
      warnings: [],
      check_result: 'PASS',
    },
    standard_profile_code: 'API',
    standard_version: '7th',
    standard_refs_json: {
      fire_case: { standard: 'API_521', version: '7th', clause: '§4.4.13.2.4.2 Eq.7/8' },
      relief_area: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
      orifice: { standard: 'API_526', version: '7th', clause: 'Table 1' },
    },
    formula_ref_json: {
      dominant_scenario: 'FIRE',
      fire_case_or_other: { standard: 'API_521', version: '7th', clause: '§4.4.13.2.4.2 Eq.7/8' },
      relief_area: { standard: 'API_520', version: '7th', clause: '§5.6.3' },
      orifice: { standard: 'API_526', version: '7th', clause: 'Table 1' },
    },
    valve_type: 'SPRING_LOADED',
    body_material: 'SS316',
    bellows_material: null,
    flange_class: '300#',
    back_pressure_type: 'BUILT_UP',
    back_pressure_pct: 0,
    overpressure_pct: 0.1,
    kb_factor: 1,
    kb_source: null,
    valve_brand: null,
    cdtp_applied: false,
    cdtp_set_pressure_pa: null,
    rupture_disc_position: 'NONE',
    rupture_disc_kc: null,
    fire_protection: false,
    candidates: ['D'],
    lift_type: 'FULL_LIFT',
    has_lever: false,
    has_radiator: false,
    bonnet_type: 'CLOSED',
    selection_recommendations: [
      {
        rule_id: '3.5',
        title: '开式/闭式阀帽',
        applicable: true,
        required: true,
        satisfied: null,
        message: '3.5 介质允许泄漏至大气选开式阀帽，不允许选闭式阀帽（建议：请填写是否允许泄漏至大气及阀帽型式）',
        suggested_bonnet_type: 'CLOSED',
      },
    ],
    warnings: [],
  },
};

/** P5-3 PSV 项目标准配置 mock seed — API/7th 默认 */
export const mockPsvStandardProfile: StandardProfileResponse = {
  profile_id: '00000000-0000-0000-0000-000000000200',
  project_id: '00000000-0000-0000-0000-000000000001',
  discipline: 'PSV',
  profile_code: 'API',
  standard_refs_json: {
    fire_case: { standard: 'API_521', version: '7th', clause: '§4.4.13.2.4.2 Eq.7/8' },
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

/**
 * 批量提交校对的 **404 响应体**（人裁 2026-12-14 §5）。
 *
 * ⚠️ **404 的体仍是批次结果**（不是错误信封）⇒ ⇒ ⇒ 形状与 207 **同款**
 *    ⇒ ⇒ ⇒ 契约里 404 登记的 model 就是 `StreamBatchSubmitResponse`。
 *
 * ⚠️ **为什么单独抽一个构造器**（TODO-298 · M-6）：404 分支此前在
 *    `src/mocks/domains/streams.ts` 里**内联** ⇒ ⇒ ⇒ 测试只能**手搓**一份
 *    去比对 ⇒ ⇒ ⇒ 两份会悄悄分叉 ⇒ ⇒ ⇒ 现在 handler 与测试**共用**这一个。
 */
export function buildBatchSubmitNotFoundResponse(
  streamIds: string[],
  missingIds: string[],
  dryRun = false,
): StreamBatchSubmitResponse {
  const res = buildBatchSubmitResponse(streamIds, dryRun);
  return {
    ...res,
    // ⚠️ 「不存在」的条目**不在成功清单里**（与后端逐字同形）。
    succeeded: res.succeeded.filter((s) => !missingIds.includes(s.stream_id)),
    failed: missingIds.map((id) => ({
      status: "failed",
      stream_id: id,
      reason: "SIM_STREAM_NOT_FOUND",
      detail: `物流 ${id} 不存在`,
    })),
  };
}

/** Rev seed — 4 个 Rev 字母覆盖 ISSUED_FOR_DESIGN/REVIEW/CONSTRUCTION/USE */
export const seedRevisions: (RevVersion & { asset_id: string })[] = [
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
export const utilSeedHeatExchange = [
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

export const utilSeedEnergySummary = {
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
