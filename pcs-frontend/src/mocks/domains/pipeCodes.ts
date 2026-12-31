/**
 * MSW mock —— 项目级管道代码格式配置与生成/校验。
 *
 * 对应后端 `app/api/v1/pipe_codes.py` 的项目级端点：
 * - `GET/POST /projects/:project_id/pipe-code-configs`
 * - `POST /projects/:project_id/pipe-code-configs/fork`
 * - `PUT/DELETE /projects/:project_id/pipe-code-configs/:config_id`
 * - `POST /projects/:project_id/pipe-code-configs/:config_id/:action`
 * - `POST /pipe-codes/generate` · `POST /pipe-codes/validate`
 *
 * 端点均在 OpenAPI 契约中 ⇒ 放 `handlers` 组（参与 drift 校验）。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';
import { seedPipeClasses } from '../seed/pipe-classes';
import {
  formatPipeSize,
  isMaterialSegment,
  isPipeClassSegment,
  isPipeSizeSegment,
} from '../../utils/pipeCode';
import type {
  PipeCodeFormatDefinition,
  PipeCodeFormatSegment,
  PipeCodeConfigStatus,
  PipeCodeTemplateRow,
  ProjectPipeCodeConfigRow,
  RawPipeCodeFormatDefinition,
  ValidatePipeCodeResponse,
} from '../../api/pipeCodes';

const READ_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const WRITE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const REVIEW_ROLES = ['REVIEWER', 'SYSTEM_ADMIN'] as const;
const OBSOLETE_ROLES = ['PROCESS_CONTROLLER', 'REVIEWER', 'SYSTEM_ADMIN'] as const;

const SEED_PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const SEED_CONFIG_ID = '00000000-0000-4000-8000-000000002051';
const SEED_TEMPLATE_ID = '00000000-0000-4000-8000-000000000301';

const defaultFormat = (symbol = 'P'): PipeCodeFormatDefinition => ({
  separator: '-',
  segments: [
    { key: symbol, type: 'stream_symbol', position: 1, length: 3 },
    { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
  ],
});

const configs: ProjectPipeCodeConfigRow[] = [
  {
    config_id: SEED_CONFIG_ID,
    project_id: SEED_PROJECT_ID,
    source_template_id: null,
    config_name: 'DEFAULT',
    format_definition_json: defaultFormat('P'),
    snapshot_json: null,
    status: 'PUBLISHED',
  },
];

const companyTemplates: PipeCodeTemplateRow[] = [
  {
    template_id: SEED_TEMPLATE_ID,
    template_name: 'DEFAULT',
    format_definition_json: defaultFormat('P'),
    status: 'PUBLISHED',
    version: '1',
    created_at: '2026-01-01T00:00:00Z',
  },
];

function effectivePublished(
  projectId: string,
): { counterId: string; format: RawPipeCodeFormatDefinition } | null {
  const projectConfig = configs
    .filter((row) => row.project_id === projectId && row.status === 'PUBLISHED')
    .sort((a, b) => String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')))[0];
  if (projectConfig) {
    return {
      counterId: projectConfig.config_id,
      format: projectConfig.format_definition_json,
    };
  }
  const companyTemplate = companyTemplates
    .filter((row) => row.status === 'PUBLISHED')
    .sort((a, b) => String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')))[0];
  if (companyTemplate) {
    return {
      counterId: companyTemplate.template_id,
      format: companyTemplate.format_definition_json,
    };
  }
  return null;
}

let nextConfigId = 1;
function newConfigId(): string {
  return `00000000-0000-4000-8000-${String(3000 + nextConfigId++).padStart(12, '0')}`;
}

let nextTemplateId = 1;
function newTemplateId(): string {
  return `00000000-0000-4000-8000-${String(4000 + nextTemplateId++).padStart(12, '0')}`;
}

function readBody(request: Request): Promise<Record<string, unknown>> {
  return request
    .json()
    .then((data) => (typeof data === 'object' && data !== null ? data : {}))
    .catch(() => ({}));
}

function findConfig(projectId: string, configId: string): ProjectPipeCodeConfigRow | undefined {
  return configs.find(
    (row) => row.project_id === projectId && row.config_id === configId,
  );
}

function badTransition(row: ProjectPipeCodeConfigRow): Response {
  return HttpResponse.json(
    errorEnvelope(
      'PROJECT_PIPE_CODE_CONFIG_BAD_TRANSITION',
      `配置 ${row.config_name} 状态 ${row.status} 不允许该操作`,
    ),
    { status: 409 },
  );
}

function transition(
  row: { status: PipeCodeConfigStatus },
  action: string,
): PipeCodeConfigStatus | null {
  switch (action) {
    case 'submit':
      return row.status === 'DRAFT' ? 'PENDING' : null;
    case 'approve':
      return row.status === 'PENDING' ? 'APPROVED' : null;
    case 'reject':
      return row.status === 'PENDING' ? 'DRAFT' : null;
    case 'publish':
      return row.status === 'APPROVED' ? 'PUBLISHED' : null;
    case 'obsolete':
      return row.status === 'OBSOLETE' ? null : 'OBSOLETE';
    default:
      return null;
  }
}

const ACTION_ROLES: Record<string, readonly string[]> = {
  submit: WRITE_ROLES,
  approve: REVIEW_ROLES,
  reject: REVIEW_ROLES,
  publish: WRITE_ROLES,
  obsolete: OBSOLETE_ROLES,
};

const MOCK_UNIT_SYSTEM = 'SI';
const activePipeClasses = seedPipeClasses.filter((c) => c.status !== 'OBSOLETE');
const pipeClassMaterials = new Set(
  activePipeClasses.flatMap((c) =>
    [c.base_material, c.material_standard].filter(
      (v): v is string => typeof v === 'string' && v.length > 0,
    ),
  ),
);
const pipeClassIds = new Set(activePipeClasses.map((c) => c.class_id));

const sequenceState = new Map<string, number>();
function nextSequenceValue(configId: string, scope: string): number {
  const key = `${configId}:${scope}`;
  const next = (sequenceState.get(key) ?? 0) + 1;
  sequenceState.set(key, next);
  return next;
}

function pieceFor(
  seg: PipeCodeFormatSegment,
  separator: string,
  input: Record<string, string>,
  nextSeq: (length: number) => string,
): string {
  switch (seg.type) {
    case 'stream_symbol':
      return input[seg.key] || input['stream_symbol'] || seg.key || 'P';
    case 'auto_increment':
      return nextSeq(Number(seg.length) || 3);
    case 'enum':
      return input[seg.key] || seg.values?.[0] || '';
    case 'constant':
      return seg.value ?? '';
    case 'free_text':
      if (isPipeSizeSegment(seg)) {
        const raw =
          input['pipe_size_mm'] ??
          input['selected_dn'] ??
          input['diameter_mm'];
        const dn = Number(raw);
        if (raw != null && raw !== '' && Number.isFinite(dn) && dn > 0) {
          return formatPipeSize(dn, MOCK_UNIT_SYSTEM);
        }
      }
      return input[seg.key] || seg.key || '';
    case 'delimiter':
      return seg.separator ?? separator;
    default:
      return '';
  }
}

function renderCode(
  fmt: RawPipeCodeFormatDefinition,
  input: Record<string, string>,
  nextSeq: (length: number) => string,
): string {
  const segments = [...(fmt.segments ?? [])].sort(
    (a, b) => (a.position ?? 0) - (b.position ?? 0),
  );
  let out = '';
  segments.forEach((seg, idx) => {
    const piece = pieceFor(seg, fmt.separator ?? '', input, nextSeq);
    if (idx === 0) out += piece;
    else if (seg.type === 'delimiter' || segments[idx - 1].type === 'delimiter') out += piece;
    else out += `${fmt.separator ?? ''}${piece}`;
  });
  return out;
}

const generatedCodes = new Set<string>();

function validateCode(
  fmt: RawPipeCodeFormatDefinition,
  code: string,
): ValidatePipeCodeResponse {
  const separator = fmt.separator ?? '';
  const segments = [...(fmt.segments ?? [])].sort(
    (a, b) => (a.position ?? 0) - (b.position ?? 0),
  );
  const nonDelimiter = segments.filter((seg) => seg.type !== 'delimiter');
  const parts = separator ? code.split(separator) : [code];
  const errors: string[] = [];
  const parsed: Record<string, string> = {};
  if (parts.length !== nonDelimiter.length) {
    errors.push(`期望 ${nonDelimiter.length} 段，实际 ${parts.length} 段`);
  }
  nonDelimiter.forEach((seg, idx) => {
    const value = parts[idx] ?? '';
    parsed[seg.key] = value;
    if (seg.type === 'auto_increment' && !/^\d+$/.test(value)) {
      errors.push(`auto_increment 段 ${seg.key} 必须全数字`);
    }
    if (seg.type === 'enum' && (seg.values ?? []).length > 0 && !(seg.values ?? []).includes(value)) {
      errors.push(`枚举值 ${value} 不在 ${JSON.stringify(seg.values)}`);
    }
    if (seg.type === 'constant' && value !== (seg.value ?? '')) {
      errors.push(`常量段 ${seg.key} 应为 ${seg.value ?? ''}`);
    }
  });
  return { valid: errors.length === 0, errors, segments: parsed };
}

const importedLineFormat: PipeCodeFormatDefinition = {
  separator: '-',
  segments: [
    { key: 'pipe_size', type: 'free_text', position: 1, length: 2, regex: '[0-9]{1,2}' },
    { key: 'P', type: 'stream_symbol', position: 2, length: 5 },
    { key: 'material', type: 'free_text', position: 3, length: 3 },
    {
      key: 'unit_class',
      type: 'enum',
      position: 4,
      length: 1,
      values: ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'],
      required: true,
    },
    { key: 'unit_serial', type: 'free_text', position: 5, length: 2, regex: '[0-9]{1,2}' },
    { key: 'pipe_serial', type: 'auto_increment', position: 6, length: 3 },
    {
      key: 'tracing',
      type: 'enum',
      position: 7,
      length: 1,
      values: ['H', 'P', 'E', 'C', 'S', 'W'],
      required: true,
    },
  ],
};

export const pipeCodeHandlers = [
  http.get('/api/v1/projects/:project_id/pipe-code-configs/import-template', ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    return new HttpResponse(new Uint8Array([0x50, 0x4b, 0x03, 0x04]), {
      headers: {
        'Content-Type':
          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'Content-Disposition': 'attachment; filename="line-numbering-template.xlsx"',
      },
    });
  }),

  http.post('/api/v1/projects/:project_id/pipe-code-configs/import', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    let configName = 'LINE_NUMBERING';
    let filename = 'line-numbering-template.xlsx';
    try {
      const form = await request.formData();
      const rawName = form.get('config_name');
      if (typeof rawName === 'string' && rawName.trim()) {
        configName = rawName.trim();
      }
      const file = form.get('file');
      if (file && typeof file === 'object' && 'name' in file) {
        filename = String(file.name);
      }
    } catch {
      // ignore malformed form in mock
    }
    if (configs.some((row) => row.project_id === projectId && row.config_name === configName)) {
      return HttpResponse.json(
        errorEnvelope('PROJECT_PIPE_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
        { status: 409 },
      );
    }
    const created: ProjectPipeCodeConfigRow = {
      config_id: newConfigId(),
      project_id: projectId,
      source_template_id: null,
      config_name: configName,
      format_definition_json: importedLineFormat,
      snapshot_json: null,
      status: 'DRAFT',
    };
    configs.push(created);
    return HttpResponse.json({
      source_filename: filename,
      config_id: created.config_id,
      config_name: created.config_name,
      status: created.status,
      segment_count: created.format_definition_json.segments?.length ?? 0,
      warnings: ['已按参考规格生成 7 段管道编号格式，可在设计器中继续调整'],
    });
  }),

  http.get('/api/v1/projects/:project_id/pipe-code-configs', ({ request, params }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    return HttpResponse.json(
      configs
        .filter((row) => row.project_id === projectId)
        .sort((a, b) => a.config_name.localeCompare(b.config_name)),
    );
  }),

  http.get('/api/v1/pipe-code-templates/import-template', ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    return new HttpResponse(new Uint8Array([0x50, 0x4b, 0x03, 0x04]), {
      headers: {
        'Content-Type':
          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'Content-Disposition': 'attachment; filename="line-numbering-template.xlsx"',
      },
    });
  }),

  http.get('/api/v1/pipe-code-templates', ({ request }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    return HttpResponse.json(
      [...companyTemplates].sort((a, b) => a.template_name.localeCompare(b.template_name)),
    );
  }),

  http.post('/api/v1/pipe-code-templates', async ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const name = String(body.template_name ?? '').trim();
    const format = body.format_definition_json as PipeCodeFormatDefinition | undefined;
    if (!name || !format) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'template_name / format_definition_json 必填'),
        { status: 422 },
      );
    }
    if (companyTemplates.some((row) => row.template_name === name)) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_TEMPLATE_DUP', `公司模板名 ${name} 已存在`),
        { status: 409 },
      );
    }
    const created: PipeCodeTemplateRow = {
      template_id: newTemplateId(),
      template_name: name,
      description: typeof body.description === 'string' ? body.description : null,
      format_definition_json: format,
      status: 'DRAFT',
      version: typeof body.version === 'string' && body.version ? body.version : '1',
      created_at: new Date().toISOString(),
    };
    companyTemplates.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),

  http.post('/api/v1/pipe-code-templates/import', async ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    let templateName = 'LINE_NUMBERING';
    let filename = 'line-numbering.doc';
    try {
      const form = await request.formData();
      const rawName = form.get('template_name');
      if (typeof rawName === 'string' && rawName.trim()) {
        templateName = rawName.trim();
      }
      const file = form.get('file');
      if (file && typeof file === 'object' && 'name' in file) {
        filename = String(file.name);
      }
    } catch {
      // ignore malformed form in mock
    }
    if (!/\.(doc|docx|xlsx|xls|txt)$/i.test(filename)) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_IMPORT_FORMAT', '只支持 .doc/.docx/.xlsx/.xls/.txt 文件'),
        { status: 422 },
      );
    }
    if (companyTemplates.some((row) => row.template_name === templateName)) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_TEMPLATE_DUP', `公司模板名 ${templateName} 已存在`),
        { status: 409 },
      );
    }
    const created: PipeCodeTemplateRow = {
      template_id: newTemplateId(),
      template_name: templateName,
      description: null,
      format_definition_json: importedLineFormat,
      status: 'DRAFT',
      version: '1',
      created_at: new Date().toISOString(),
    };
    companyTemplates.push(created);
    return HttpResponse.json(
      {
        source_filename: filename,
        template_id: created.template_id,
        template_name: created.template_name,
        status: created.status,
        segment_count: created.format_definition_json.segments?.length ?? 0,
        warnings: ['公司内尚无有效介质代码，stream_symbol 段保留占位 key'],
      },
      { status: 201 },
    );
  }),

  http.put('/api/v1/pipe-code-templates/:template_id', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const row = companyTemplates.find(
      (item) => item.template_id === String(params.template_id),
    );
    if (!row) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
        { status: 404 },
      );
    }
    const body = await readBody(request);
    if (body.format_definition_json) {
      row.format_definition_json = body.format_definition_json as PipeCodeFormatDefinition;
    }
    if (typeof body.description === 'string' || body.description === null) {
      row.description = body.description;
    }
    if (typeof body.version === 'string') row.version = body.version;
    return HttpResponse.json(row);
  }),

  http.delete('/api/v1/pipe-code-templates/:template_id', ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const templateId = String(params.template_id);
    if (configs.some((row) => row.source_template_id === templateId)) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_TEMPLATE_IN_USE', '模板已被项目 fork，不可删除'),
        { status: 409 },
      );
    }
    const idx = companyTemplates.findIndex((row) => row.template_id === templateId);
    if (idx >= 0) companyTemplates.splice(idx, 1);
    return new HttpResponse(null, { status: 204 });
  }),

  ...(['submit', 'approve', 'publish', 'obsolete'] as const).map((action) =>
    http.post(
      `/api/v1/pipe-code-templates/:template_id/${action}`,
      ({ request, params }) => {
        const roles =
          action === 'submit'
            ? WRITE_ROLES
            : action === 'approve'
              ? REVIEW_ROLES
              : action === 'publish'
                ? (['APPROVER', 'SYSTEM_ADMIN'] as const)
                : OBSOLETE_ROLES;
        const denied = requireMockRole(request, roles);
        if (denied) return denied;
        const row = companyTemplates.find(
          (item) => item.template_id === String(params.template_id),
        );
        if (!row) {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
            { status: 404 },
          );
        }
        const nextStatus = transition(row, action);
        if (!nextStatus) {
          return HttpResponse.json(
            errorEnvelope(
              'PIPE_CODE_TEMPLATE_BAD_TRANSITION',
              `模板 ${row.template_name} 状态 ${row.status} 不允许该操作`,
            ),
            { status: 409 },
          );
        }
        row.status = nextStatus;
        return HttpResponse.json(row);
      },
    ),
  ),

  http.post('/api/v1/projects/:project_id/pipe-code-configs/fork', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const body = await readBody(request);
    const templateId = String(body.template_id ?? '');
    const configName = String(body.config_name ?? '').trim();
    const templateFormat = companyTemplates.find(
      (row) => row.template_id === templateId,
    )?.format_definition_json as PipeCodeFormatDefinition | undefined;
    if (!templateFormat) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
        { status: 404 },
      );
    }
    if (!configName) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'config_name 不能为空'),
        { status: 422 },
      );
    }
    if (configs.some((row) => row.project_id === projectId && row.config_name === configName)) {
      return HttpResponse.json(
        errorEnvelope('PROJECT_PIPE_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
        { status: 409 },
      );
    }
    const created: ProjectPipeCodeConfigRow = {
      config_id: newConfigId(),
      project_id: projectId,
      source_template_id: templateId,
      config_name: configName,
      format_definition_json: templateFormat,
      snapshot_json: templateFormat,
      status: 'DRAFT',
    };
    configs.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),

  http.post('/api/v1/projects/:project_id/pipe-code-configs', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const body = await readBody(request);
    const configName = String(body.config_name ?? '').trim();
    const format = body.format_definition_json as PipeCodeFormatDefinition | undefined;
    if (!configName || !format) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'config_name / format_definition_json 必填'),
        { status: 422 },
      );
    }
    if (configs.some((row) => row.project_id === projectId && row.config_name === configName)) {
      return HttpResponse.json(
        errorEnvelope('PROJECT_PIPE_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
        { status: 409 },
      );
    }
    const created: ProjectPipeCodeConfigRow = {
      config_id: newConfigId(),
      project_id: projectId,
      source_template_id: null,
      config_name: configName,
      format_definition_json: format,
      snapshot_json: null,
      status: 'DRAFT',
    };
    configs.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),

  http.put('/api/v1/projects/:project_id/pipe-code-configs/:config_id', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const row = findConfig(String(params.project_id), String(params.config_id));
    if (!row) {
      return HttpResponse.json(
        errorEnvelope('PROJECT_PIPE_CODE_CONFIG_NOT_FOUND', '项目配置不存在'),
        { status: 404 },
      );
    }
    if (row.status !== 'DRAFT' && row.status !== 'PENDING') {
      return HttpResponse.json(
        errorEnvelope(
          'PROJECT_PIPE_CODE_CONFIG_LOCKED',
          `项目配置 ${row.config_name} 状态 ${row.status} 不可编辑`,
        ),
        { status: 409 },
      );
    }
    const body = await readBody(request);
    const format = body.format_definition_json as PipeCodeFormatDefinition | undefined;
    if (!format) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'format_definition_json 必填'),
        { status: 422 },
      );
    }
    row.format_definition_json = format;
    return HttpResponse.json(row);
  }),

  http.delete('/api/v1/projects/:project_id/pipe-code-configs/:config_id', ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const configId = String(params.config_id);
    const idx = configs.findIndex(
      (row) => row.project_id === projectId && row.config_id === configId,
    );
    if (idx >= 0) configs.splice(idx, 1);
    return new HttpResponse(null, { status: 204 });
  }),

  ...(['submit', 'approve', 'reject', 'publish', 'obsolete'] as const).map((action) =>
    http.post(
      `/api/v1/projects/:project_id/pipe-code-configs/:config_id/${action}`,
      ({ request, params }) => {
        const roles = ACTION_ROLES[action];
        const denied = requireMockRole(request, roles);
        if (denied) return denied;
        const row = findConfig(String(params.project_id), String(params.config_id));
        if (!row) {
          return HttpResponse.json(
            errorEnvelope('PROJECT_PIPE_CODE_CONFIG_NOT_FOUND', '项目配置不存在'),
            { status: 404 },
          );
        }
        const nextStatus = transition(row, action);
        if (!nextStatus) return badTransition(row);
        row.status = nextStatus;
        return HttpResponse.json(row);
      },
    ),
  ),

  http.post('/api/v1/pipe-codes/generate', async ({ request }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const projectId = String(body.project_id ?? '');
    const published = effectivePublished(projectId);
    if (!published) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_NO_CONFIG', `项目 ${projectId} 无已发布的管道代码配置`),
        { status: 409 },
      );
    }
    const input = (body.input_segments as Record<string, string> | undefined) ?? {};
    const fmt = published.format;
    const segments = [...(fmt.segments ?? [])].sort(
      (a, b) => (a.position ?? 0) - (b.position ?? 0),
    );
    for (const seg of segments) {
      if (seg.type === 'delimiter' || seg.type === 'constant') continue;
      if (seg.type === 'auto_increment') continue;
      if (isPipeSizeSegment(seg)) {
        const raw = input['pipe_size_mm'] ?? input['selected_dn'] ?? input['diameter_mm'];
        if (raw == null || String(raw).trim() === '') {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_MISSING_SIZE', '管径段必须来自计算结果（缺少 pipe_size_mm）'),
            { status: 422 },
          );
        }
        if (!Number.isFinite(Number(raw))) {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_BAD_SIZE', `管径 ${raw} 不是有效数字`),
            { status: 422 },
          );
        }
        continue;
      }
      if (seg.type === 'stream_symbol') {
        const v = input[seg.key] ?? input['stream_symbol'];
        if (!v) {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_MISSING_SYM', 'stream_symbol 段必须提供'),
            { status: 422 },
          );
        }
        continue;
      }
      if (isMaterialSegment(seg) && pipeClassMaterials.size > 0) {
        const v = input[seg.key] ?? '';
        if (!pipeClassMaterials.has(v)) {
          return HttpResponse.json(
            errorEnvelope(
              'PIPE_CODE_BAD_MATERIAL',
              `材料代码 ${v} 不在管道等级表（可选：${[...pipeClassMaterials].sort().join(', ')}）`,
            ),
            { status: 422 },
          );
        }
        continue;
      }
      if (isPipeClassSegment(seg) && pipeClassIds.size > 0) {
        const v = input[seg.key] ?? '';
        const values = (seg.values ?? []).map(String);
        if (!pipeClassIds.has(v) && !values.includes(v)) {
          return HttpResponse.json(
            errorEnvelope(
              'PIPE_CODE_BAD_ENUM',
              `等级 ${v} 不在管道等级表（可选：${[...pipeClassIds].sort().join(', ')}）`,
            ),
            { status: 422 },
          );
        }
        continue;
      }
      if (seg.type === 'enum') {
        const v = input[seg.key] ?? '';
        const values = (seg.values ?? []).map(String);
        if (v === '' && seg.required) {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_MISSING_ENUM', `枚举段 ${seg.key} 必填`),
            { status: 422 },
          );
        }
        if (v !== '' && values.length > 0 && !values.includes(v)) {
          return HttpResponse.json(
            errorEnvelope('PIPE_CODE_BAD_ENUM', `枚举值 ${v} 不在 ${JSON.stringify(values)}`),
            { status: 422 },
          );
        }
      }
    }
    const symSeg = segments.find((s) => s.type === 'stream_symbol');
    const scope = symSeg
      ? input[symSeg.key] || input['stream_symbol'] || symSeg.key || 'default'
      : 'default';
    let code = '';
    const hasAuto = segments.some((s) => s.type === 'auto_increment');
    for (let attempt = 0; attempt < (hasAuto ? 1000 : 1); attempt += 1) {
      const candidate = renderCode(fmt, input, (length) =>
        String(nextSequenceValue(published.counterId, scope)).padStart(length, '0'),
      );
      if (!generatedCodes.has(candidate)) {
        generatedCodes.add(candidate);
        code = candidate;
        break;
      }
    }
    if (!code) {
      return HttpResponse.json(
        errorEnvelope('PIPE_CODE_EXHAUSTED', '无法生成不重复的管道代码（流水号已耗尽）'),
        { status: 409 },
      );
    }
    return HttpResponse.json({ code });
  }),

  http.post('/api/v1/pipe-codes/validate', async ({ request }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const projectId = String(body.project_id ?? '');
    const code = String(body.code ?? '');
    const published = effectivePublished(projectId);
    if (!published) {
      return HttpResponse.json({
        valid: false,
        errors: [`项目 ${projectId} 无已发布的管道代码配置`],
        segments: {},
      });
    }
    return HttpResponse.json(validateCode(published.format, code));
  }),
];
