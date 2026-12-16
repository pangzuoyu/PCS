/**
 * MSW mock —— 项目模板**治理**面（裁决实施批 F · TODO-314）。
 *
 * ⚠️ 这一组端点**全在 OpenAPI 契约里** ⇒ ⇒ ⇒ 放**契约组**（参与 drift 校验），
 * 不是 dev-only：
 * - `GET  /api/v1/admin/project-templates`（**全 5 态** · 治理页的数据源）
 * - `POST /api/v1/project-templates`（建模板 ⇒ 后端同时建配置资产）
 * - `POST /api/v1/project-templates/{template_id}/{submit|approve|publish|obsolete}`
 *
 * ⚠️ **状态转移在 mock 里也守规则**（非法转移 ⇒ 409 `TEMPLATE_BAD_TRANSITION`）——
 * 否则 mock 通道里「什么都能点」⇒ 页面的按钮启用规则在 dev 里**验不到**。
 */
import { http, HttpResponse } from 'msw';

import { isAuthed } from './fixtures';
import {
  CONFIG_ERROR_CODES,
  CONFIG_TRANSITIONS,
  CONFIG_UI_ACTIONS,
  isActionAllowed,
  targetOf,
} from '../constants/configStateMachine';
import type { components } from '../types/api';

type Summary = components['schemas']['ProjectTemplateSummary'];
type Action = (typeof CONFIG_UI_ACTIONS)[number];

/** 5 态各一条（治理页要**看得见全部状态** ⇒ 不能只有 PUBLISHED）。 */
export const seedGovernanceTemplates: Summary[] = [
  {
    template_id: '00000000-0000-0000-0000-00000000d001',
    name: '乙烯项目模板（治理）',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'DRAFT',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 3,
  },
  {
    template_id: '00000000-0000-0000-0000-00000000d002',
    name: '炼油项目模板（治理）',
    industry: 'REFINING',
    version: '1.0.0',
    status: 'PENDING',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 2,
  },
  {
    template_id: '00000000-0000-0000-0000-00000000d003',
    name: '天然气项目模板（治理）',
    industry: 'GAS',
    version: '1.0.0',
    status: 'APPROVED',
    default_pipe_class_ids: [],
    unit_system: 'US',
    checklist_item_count: 4,
  },
  {
    template_id: '00000000-0000-0000-0000-00000000d004',
    name: '通用项目模板（治理）',
    industry: 'CHEMICAL',
    version: '2.0.0',
    status: 'PUBLISHED',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 5,
  },
  {
    template_id: '00000000-0000-0000-0000-00000000d005',
    name: '旧版项目模板（治理）',
    industry: 'CHEMICAL',
    version: '0.9.0',
    status: 'OBSOLETE',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 1,
  },
];

/** mock 通道的**内存态**（转移会改它 ⇒ 「点一下状态就变了」在 dev 里也成立）。 */
let rows: Summary[] = seedGovernanceTemplates.map((r) => ({ ...r }));

/**
 * 动作 → 目标状态（**从后端快照派生**；非法组合 ⇒ 409）。
 *
 * ⚠️ 快照 = `src/constants/configStateMachine.json`（**后端生成** · 后端 pytest
 * 逐条比对）⇒ ⇒ ⇒ 本文件**不再手抄**转移表（裁决实施批 G · TODO-326）。
 *
 * ⚠️ **obsolete 有三个来源态**（DRAFT / APPROVED / PUBLISHED）—— 后端模板转移
 * 镜像 `ConfigStateMachine.TRANSITIONS` ⇒ ⇒ ⇒ 只留 PUBLISHED 会让 mock
 * **比真后端更严**⇒ ⇒ ⇒ 「DRAFT→作废」入口一开，dev 409 而生产成功。
 *
 * ⚠️ **模板的 `approve` 受转移表管**（`ProjectTemplateService.transition`
 * 先查 TRANSITIONS ⇒ 非法 ⇒ 409）⇒ ⇒ ⇒ 与配置资产 mock 的 `approve`
 * （不查表）**语义不同** —— 这里照**模板**的来。
 */
const TARGET: Record<Action, Partial<Record<string, string>>> = (() => {
  const out = {} as Record<Action, Partial<Record<string, string>>>;
  for (const action of CONFIG_UI_ACTIONS) {
    const perStatus: Partial<Record<string, string>> = {};
    for (const status of Object.keys(CONFIG_TRANSITIONS)) {
      if (isActionAllowed(status, action)) {
        perStatus[status] = targetOf(action) as string;
      }
    }
    out[action] = perStatus;
  }
  return out;
})();

/**
 * PCS 错误信封（后端全局 handler 渲染成这个：`ErrorResponse`）。
 *
 * ⚠️ **字段不许省**（`code` / `message` / `detail` / `trace_id`）——
 * 后端恒渲染这 4 个 ⇒ ⇒ ⇒ mock 少字段 ⇒ 信封形状**分叉** ⇒ ⇒ ⇒
 * 前端 `extractPcsError` 靠状态码兜底**看不出来**。
 */
function errorEnvelope(code: string, message: string) {
  return { code, message, detail: null, trace_id: '' };
}

/** 复位（测试用 · 与 `src/mocks/store.ts::resetMockStores` 同一份纪律）。 */
export function resetProjectTemplateMocks(): void {
  rows = seedGovernanceTemplates.map((r) => ({ ...r }));
}

/** 一次状态转移（4 个动作端点共用 · 与后端状态机同形）。 */
function transition(
  request: Request,
  templateId: string,
  action: Action,
): Response {
  if (!isAuthed(request)) {
    return HttpResponse.json(
      errorEnvelope(CONFIG_ERROR_CODES.unauthorized, 'Authorization: Bearer <token>'),
      { status: 401 },
    );
  }
  const row = rows.find((r) => r.template_id === templateId);
  if (!row) {
    return HttpResponse.json(
      errorEnvelope(CONFIG_ERROR_CODES.template_not_found, `项目模板 ${templateId} 不存在`),
      { status: 404 },
    );
  }
  const next = TARGET[action]?.[row.status];
  if (!next) {
    // ⚠️ 文案照抄后端：`{status} → {ConfigTransition.value}`（**大写**枚举值）
    return HttpResponse.json(
      errorEnvelope('TEMPLATE_BAD_TRANSITION', `${row.status} → ${action.toUpperCase()} 不允许`),
      { status: 409 },
    );
  }
  const updated: Summary = { ...row, status: next };
  rows = rows.map((r) => (r.template_id === templateId ? updated : r));
  return HttpResponse.json(updated);
}

export const projectTemplateHandlers = [
  http.get('/api/v1/admin/project-templates', ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.unauthorized, 'Authorization: Bearer <token>'),
        { status: 401 },
      );
    }
    return HttpResponse.json(rows);
  }),

  http.post('/api/v1/project-templates', async ({ request }) => {
    if (!isAuthed(request)) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.unauthorized, 'Authorization: Bearer <token>'),
        { status: 401 },
      );
    }
    const body = (await request.json()) as Partial<Summary> & { default_config?: unknown };
    if (!body?.name) {
      return HttpResponse.json(
        errorEnvelope(CONFIG_ERROR_CODES.validation_error, '模板名必填'),
        { status: 422 },
      );
    }
    const created: Summary = {
      template_id: '00000000-0000-0000-0000-00000000d999',
      name: body.name,
      industry: body.industry ?? null,
      version: body.version ?? '1.0.0',
      status: 'DRAFT',
      default_pipe_class_ids: [],
      unit_system: body.unit_system ?? null,
      checklist_item_count: 0,
    };
    rows = [...rows, created];
    return HttpResponse.json(created, { status: 201 });
  }),

  http.post('/api/v1/project-templates/:template_id/submit', ({ request, params }) =>
    transition(request, params.template_id as string, 'submit')),
  http.post('/api/v1/project-templates/:template_id/approve', ({ request, params }) =>
    transition(request, params.template_id as string, 'approve')),
  http.post('/api/v1/project-templates/:template_id/publish', ({ request, params }) =>
    transition(request, params.template_id as string, 'publish')),
  http.post('/api/v1/project-templates/:template_id/obsolete', ({ request, params }) =>
    transition(request, params.template_id as string, 'obsolete')),
];
