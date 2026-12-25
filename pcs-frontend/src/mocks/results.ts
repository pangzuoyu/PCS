/**
 * 6 类结果记录的 mock **POST**（TODO-278）。
 *
 * ## 为什么单独一个文件
 *
 * `handlers.ts` 已 **1900+ 行**（TODO-098 要拆）⇒ ⇒ ⇒ 新端点**不往里塞**
 * ⇒ ⇒ ⇒ 单独一个模块（与 `imports.ts` / `signFlow.ts` 同一手法）。
 *
 * ## 为什么需要它
 *
 * TODO-277（批 S2l）只把**冷却塔**的 mock POST 变成有状态（落进
 * `src/mocks/store.ts` 的可变 store）⇒ ⇒ ⇒「保存后到列表页看到新行」
 * **只对冷却塔成立**。
 *
 * ⚠️ **契约里 6 类结果记录都有 `POST /{module}/results`**（201）⇒ ⇒ ⇒
 * mock 通道缺这 5 个端点 ⇒ ⇒ ⇒ 前端一旦加上「存为结果」⇒ dev 通道撞 404
 * ⇒ ⇒ ⇒ dev 与生产行为不一致（TODO-277 的原始问题）。
 *
 * ⇒ ⇒ ⇒ 这里补齐 5 个模块的 POST ⇒ ⇒ ⇒ GET / POST **同读同写**同一份
 * store ⇒ ⇒ ⇒「保存后看到新行」在 mock 通道上**也成立**。
 *
 * ## 口径照后端
 *
 * 每个模块的必填字段 / 默认值 / 错误码都对着**后端请求 schema** 抄：
 *
 * | 模块 | 必填 | 默认 | 「至少一个业务字段」 | 错误码前缀 |
 * |---|---|---|---|---|
 * | flare | project/workspace/tag/calc_type | API_521 · DRAFT | ✅ | `FLARE_*` |
 * | psychro | project/workspace/tag/calc_type | ASHRAE_FUND_2021 · DRAFT | ✅ | `PSYCHRO_*` |
 * | filtration | project/workspace/tag + 5 业务字段 | — | — | `FILTRATION_*` |
 * | open-channel | project/workspace/tag + 5 业务字段 | — | — | `OPEN_CHANNEL_*` |
 * | cost-est | equipment_id / estimated_cost | USD · 2019 | — | `COST_EST_*` |
 *
 * ⚠️ **冷却塔不在这里**（它的 mock POST 早已有状态 · TODO-277）。
 *
 * ⚠️ **位号重复不模拟**：后端这几个模块**没有**显式查重（DB 唯一约束
 * 直接抛 `IntegrityError` ⇒ 500）⇒ ⇒ ⇒ mock 不复刻 500（那是后端的缺陷，
 * 不是契约行为）⇒ ⇒ ⇒ mock 允许重复位号。
 */
import { http, HttpResponse } from 'msw';

import { isAuthed } from './fixtures';
import { newMockUuid } from './seed/ids';
import {
  seedCostEstResults,
  seedFiltrationResults,
  seedFlareResults,
  seedOpenChannelResults,
  seedPsychroResults,
  seedHeatingValueResults,
} from './seed/results';
import {
  costEstResultStore,
  filtrationResultStore,
  flareResultStore,
  openChannelResultStore,
  psychroResultStore,
  heatingValueResultStore,
} from './store';

/** 一行结果记录（契约形状 ⇒ 运行期按 dict 读写）。 */
type Row = Record<string, unknown>;

/** 后端 `RecordSignStatus9` 的 9 态（`app/core/enums.py`）。 */
const SIGN_STATUSES = [
  'DRAFT',
  'IN_APPROVAL',
  'CHECKED',
  'CHECK_REJECTED',
  'STALE',
  'CHANGE_PENDING',
  'CHANGED',
  'REVERSAL_PENDING',
  'OBSOLETE',
] as const;

interface ResultModuleSpec {
  /** 契约路径（MSW 用全路径）。 */
  path: string;
  /** 可变 store（GET / POST 同读同写）。 */
  store: Row[];
  /** 模板行（= seed 首行）⇒ 兼作「响应形状」的来源。 */
  template: Row;
  /** 主键字段名（`id` / `result_id`）。 */
  idField: string;
  /** 新行 id 的 uuid 前缀（各模块不重号）。 */
  idPrefix: string;
  /** 必填字段（缺 ⇒ 422 `VALIDATION_ERROR`，同后端请求校验层）。 */
  required: string[];
  /** 默认值（后端请求模型给了默认值 ⇒ 缺时补上）。 */
  defaults: Row;
  /** 「至少一个业务字段」不满足时的错误码（= 后端 persist service 的码）。 */
  inputErrorCode: string;
  /** 是否强制「至少一个业务字段」（flare / psychro 强制）。 */
  requireBusinessField: boolean;
  /** 签审状态非法时的错误码（flare / psychro 收 `sign_status`）。 */
  signStatusErrorCode?: string;
  /** 「非业务字段」的键（mixin / 系统字段）⇒ 用来判「有没有业务字段」。 */
  mixinKeys: string[];
}

const MIXIN_KEYS = [
  'id',
  'result_id',
  'project_id',
  'workspace_id',
  'tag_number',
  'standard_profile_code',
  'calc_type',
  'sign_status',
  'record_hash',
  'created_at',
  'updated_at',
];

const SPECS: ResultModuleSpec[] = [
  {
    path: '/api/v1/flare/results',
    store: flareResultStore,
    template: seedFlareResults[0],
    idField: 'id',
    idPrefix: 'flare01',
    required: ['project_id', 'workspace_id', 'tag_number', 'calc_type'],
    defaults: { standard_profile_code: 'API_521', sign_status: 'DRAFT' },
    inputErrorCode: 'FLARE_PERSIST_INPUT_ERROR',
    requireBusinessField: true,
    signStatusErrorCode: 'FLARE_RESULT_SIGN_STATUS_INVALID',
    mixinKeys: MIXIN_KEYS,
  },
  {
    path: '/api/v1/common/heating-value/results',
    store: heatingValueResultStore,
    template: seedHeatingValueResults[0],
    idField: 'id',
    idPrefix: 'hv00001',
    required: ['project_id', 'workspace_id', 'tag_number', 'calc_type'],
    defaults: {
      standard_profile_code: 'GPSA_FIG_23_2',
      calc_type: 'GAS_HEATING_VALUE',
      sign_status: 'DRAFT',
    },
    inputErrorCode: 'HEATING_VALUE_PERSIST_INPUT_ERROR',
    requireBusinessField: true,
    signStatusErrorCode: 'HEATING_VALUE_RESULT_SIGN_STATUS_INVALID',
    mixinKeys: MIXIN_KEYS,
  },
  {
    path: '/api/v1/psychro/results',
    store: psychroResultStore,
    template: seedPsychroResults[0],
    idField: 'id',
    idPrefix: 'psych01',
    required: ['project_id', 'workspace_id', 'tag_number', 'calc_type'],
    defaults: { standard_profile_code: 'ASHRAE_FUND_2021', sign_status: 'DRAFT' },
    inputErrorCode: 'PSYCHRO_PERSIST_INPUT_ERROR',
    requireBusinessField: true,
    signStatusErrorCode: 'PSYCHRO_RESULT_SIGN_STATUS_INVALID',
    mixinKeys: MIXIN_KEYS,
  },
  {
    path: '/api/v1/filtration/results',
    store: filtrationResultStore,
    template: seedFiltrationResults[0],
    idField: 'result_id',
    idPrefix: 'filtr01',
    required: [
      'project_id',
      'workspace_id',
      'tag_number',
      'filter_type',
      'media_type',
      'area',
      'cycle_time',
      'pressure_drop',
    ],
    defaults: {},
    inputErrorCode: 'FILTRATION_PERSIST_INPUT_ERROR',
    requireBusinessField: false,
    mixinKeys: MIXIN_KEYS,
  },
  {
    path: '/api/v1/open-channel/results',
    store: openChannelResultStore,
    template: seedOpenChannelResults[0],
    idField: 'result_id',
    idPrefix: 'chan001',
    required: [
      'project_id',
      'workspace_id',
      'tag_number',
      'channel_type',
      'cross_section_json',
      'flow_rate',
      'depth',
      'velocity',
      'slope',
    ],
    defaults: {},
    inputErrorCode: 'OPEN_CHANNEL_PERSIST_INPUT_ERROR',
    requireBusinessField: false,
    mixinKeys: MIXIN_KEYS,
  },
  {
    path: '/api/v1/cost-est/results',
    store: costEstResultStore,
    template: seedCostEstResults[0],
    idField: 'result_id',
    idPrefix: 'cost001',
    required: ['equipment_id', 'estimated_cost'],
    defaults: { currency: 'USD', cost_index_year: 2019 },
    inputErrorCode: 'COST_EST_PERSIST_INPUT_ERROR',
    requireBusinessField: false,
    mixinKeys: MIXIN_KEYS,
  },
];

/** mock 的固定时间戳（**不**用 `new Date()` ⇒ 快照稳定）。 */
const MOCK_NOW = '2026-12-13T00:00:00Z';

/** 每个模块一个自增计数器（⇒ 同模块的 id 不重复）。 */
const counters: Record<string, number> = {};

function error(code: string, message: string, status: number): Response {
  return HttpResponse.json({ code, message, detail: null, trace_id: '' }, { status });
}

function buildPostHandler(spec: ResultModuleSpec) {
  return http.post(spec.path, async ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: 'MISSING_BEARER' }, { status: 401 });
    const body = (await request.json().catch(() => ({}))) as Row;

    // ① 契约层必填（缺 ⇒ 422 `VALIDATION_ERROR`，同后端请求校验层）。
    for (const key of spec.required) {
      if (body[key] === undefined || body[key] === null || body[key] === '') {
        return error('VALIDATION_ERROR', `${key} 必填`, 422);
      }
    }

    const merged: Row = { ...spec.defaults, ...body };

    // ② 签审状态枚举（后端把字符串转 `RecordSignStatus9` ⇒ 非法 ⇒ 422）。
    if (spec.signStatusErrorCode && merged.sign_status !== undefined) {
      const signStatus = String(merged.sign_status);
      if (!(SIGN_STATUSES as readonly string[]).includes(signStatus)) {
        return error(spec.signStatusErrorCode, `sign_status=${signStatus} 非法`, 422);
      }
    }

    // ③ 「至少一个业务字段」（后端 `save_*_result` 的 payload 白名单检查）。
    if (spec.requireBusinessField) {
      const hasBusiness = Object.keys(merged).some((k) => !spec.mixinKeys.includes(k));
      if (!hasBusiness) {
        return error(spec.inputErrorCode, 'payload 至少包含一个业务字段', 422);
      }
    }

    // ④ 建行：模板（= 契约形状）+ 提交的业务字段 + mock 自造的系统字段。
    const created: Row = { ...spec.template };
    for (const [k, v] of Object.entries(merged)) {
      if (k in created) created[k] = v;
    }
    counters[spec.idPrefix] = (counters[spec.idPrefix] ?? 0) + 1;
    created[spec.idField] = newMockUuid(spec.idPrefix, counters[spec.idPrefix]);
    created.record_hash = 'c0ffee00c0ffee03';
    created.created_at = MOCK_NOW;
    created.updated_at = MOCK_NOW;

    // ⚠️ **落进 store** ⇒ ⇒ ⇒ 随后的 GET 能看到新行（与冷却塔同一手法）。
    spec.store.push(created);
    return HttpResponse.json(created, { status: 201 });
  });
}

/** 5 类结果记录的 POST handlers（**不含**冷却塔 —— 它的早已有状态）。 */
export const resultPostHandlers = SPECS.map(buildPostHandler);
