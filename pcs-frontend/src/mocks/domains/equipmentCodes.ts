/**
 * MSW mock —— 公司级 / 项目级设备编号模板与编号校验。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';
import type {
  EquipmentCodeConfigStatus,
  EquipmentCodeFormatDefinition,
  EquipmentCodeTemplateRow,
  ProjectEquipmentCodeConfigRow,
} from '../../api/equipmentCodes';
import {
  defaultEquipmentFormat,
  normalizeEquipmentFormat,
  validateEquipmentCode,
} from '../../pages/equipment_code/equipmentCodeFormat';

const READ_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const WRITE_ROLES = ['PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const REVIEW_ROLES = ['REVIEWER', 'SYSTEM_ADMIN'] as const;
const APPROVE_ROLES = ['APPROVER', 'SYSTEM_ADMIN'] as const;
const OBSOLETE_ROLES = ['PROCESS_CONTROLLER', 'REVIEWER', 'SYSTEM_ADMIN'] as const;

const SEED_PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const SEED_CONFIG_ID = '00000000-0000-4000-8000-000000004051';
const SEED_TEMPLATE_ID = '00000000-0000-4000-8000-000000000451';

const initialConfigs: ProjectEquipmentCodeConfigRow[] = [
  {
    config_id: SEED_CONFIG_ID,
    project_id: SEED_PROJECT_ID,
    source_template_id: null,
    config_name: 'CLIENT_EQP',
    format_definition_json: defaultEquipmentFormat(),
    snapshot_json: null,
    status: 'DRAFT',
  },
];

const initialTemplates: EquipmentCodeTemplateRow[] = [
  {
    template_id: SEED_TEMPLATE_ID,
    template_name: 'CLIENT_EQP',
    description: '客户确认的设备编号规格（T1001A）',
    format_definition_json: defaultEquipmentFormat(),
    status: 'DRAFT',
    version: '1',
    created_at: '2026-01-01T00:00:00Z',
  },
];

let configs: ProjectEquipmentCodeConfigRow[] = [...initialConfigs];
let companyTemplates: EquipmentCodeTemplateRow[] = [...initialTemplates];

let nextConfigId = 1;
function newConfigId(): string {
  return `00000000-0000-4000-8000-${String(4050 + nextConfigId++).padStart(12, '0')}`;
}
let nextTemplateId = 1;
function newTemplateId(): string {
  return `00000000-0000-4000-8000-${String(4450 + nextTemplateId++).padStart(12, '0')}`;
}

export function resetEquipmentCodeMocks(): void {
  configs = [...initialConfigs];
  companyTemplates = [...initialTemplates];
  nextConfigId = 1;
  nextTemplateId = 1;
}

function readBody(request: Request): Promise<Record<string, unknown>> {
  return request
    .json()
    .then((data) => (typeof data === 'object' && data !== null ? data : {}))
    .catch(() => ({}));
}

function defaultSeparatorBody(body: Record<string, unknown>): EquipmentCodeFormatDefinition {
  return normalizeEquipmentFormat(
    body.format_definition_json as EquipmentCodeFormatDefinition | undefined,
  );
}

function effectiveFormat(projectId: string): EquipmentCodeFormatDefinition | null {
  const projectPublished = configs
    .filter((r) => r.project_id === projectId && r.status === 'PUBLISHED')
    .sort((a, b) =>
      String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')),
    )[0];
  if (projectPublished) {
    return normalizeEquipmentFormat(projectPublished.format_definition_json);
  }
  const companyPublished = companyTemplates
    .filter((t) => t.status === 'PUBLISHED')
    .sort((a, b) =>
      String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')),
    )[0];
  return companyPublished
    ? normalizeEquipmentFormat(companyPublished.format_definition_json)
    : null;
}

function projectTransition(
  current: EquipmentCodeConfigStatus,
  action: string,
): EquipmentCodeConfigStatus | null {
  switch (action) {
    case 'submit':
      return current === 'DRAFT' ? 'PENDING' : null;
    case 'approve':
      return current === 'PENDING' ? 'APPROVED' : null;
    case 'reject':
      return current === 'PENDING' ? 'DRAFT' : null;
    case 'publish':
      return current === 'APPROVED' ? 'PUBLISHED' : null;
    case 'obsolete':
      return ['DRAFT', 'APPROVED', 'PUBLISHED'].includes(current) ? 'OBSOLETE' : null;
    default:
      return null;
  }
}

function companyTransition(
  current: EquipmentCodeConfigStatus,
  action: string,
): EquipmentCodeConfigStatus | null {
  switch (action) {
    case 'submit':
      return current === 'DRAFT' ? 'PENDING' : null;
    case 'approve':
      return current === 'PENDING' ? 'APPROVED' : null;
    case 'publish':
      return current === 'APPROVED' ? 'PUBLISHED' : null;
    case 'obsolete':
      return current !== 'OBSOLETE' ? 'OBSOLETE' : null;
    default:
      return null;
  }
}

const COMPANY_ACTION_ROLES: Record<string, readonly string[]> = {
  submit: WRITE_ROLES,
  approve: REVIEW_ROLES,
  publish: APPROVE_ROLES,
  obsolete: OBSOLETE_ROLES,
};

const PROJECT_ACTION_ROLES: Record<string, readonly string[]> = {
  submit: WRITE_ROLES,
  approve: REVIEW_ROLES,
  reject: REVIEW_ROLES,
  publish: WRITE_ROLES,
  obsolete: OBSOLETE_ROLES,
};

function xlsxResponse(filename: string) {
  return new HttpResponse(new Uint8Array([0x50, 0x4b, 0x03, 0x04]), {
    headers: {
      'Content-Type':
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      'Content-Disposition': `attachment; filename="${filename}"`,
    },
  });
}

export const equipmentCodeHandlers = [
  // ---------- 公司级 ----------
  http.get('/api/v1/equipment-code-templates/import-template', ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    return xlsxResponse('equipment-numbering-template.xlsx');
  }),

  http.post('/api/v1/equipment-code-templates/import', async ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    let templateName = 'EQUIPMENT_NUMBERING';
    let filename = 'equipment-numbering.doc';
    try {
      const form = await request.formData();
      const rawName = form.get('template_name');
      if (typeof rawName === 'string' && rawName.trim()) templateName = rawName.trim();
      const file = form.get('file');
      if (file && typeof file === 'object' && 'name' in file) {
        filename = String(file.name);
      }
    } catch {
      // ignore malformed form
    }
    if (!/\.(doc|docx|xlsx|xls|txt)$/i.test(filename)) {
      return HttpResponse.json(
        errorEnvelope('REQUIPMENT_CODE_IMPORT_FORMAT', '只支持 .doc/.docx/.xlsx/.xls/.txt 文件'),
        { status: 422 },
      );
    }
    if (companyTemplates.some((row) => row.template_name === templateName)) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_TEMPLATE_DUP', `公司模板名 ${templateName} 已存在`),
        { status: 409 },
      );
    }
    const created: EquipmentCodeTemplateRow = {
      template_id: newTemplateId(),
      template_name: templateName,
      description: null,
      format_definition_json: defaultEquipmentFormat(),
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
        warnings: ['已按设备编号规格生成 5 段格式（示例 T1001A），可在设计器中继续调整'],
      },
      { status: 201 },
    );
  }),

  http.get('/api/v1/equipment-code-templates', ({ request }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    return HttpResponse.json(
      [...companyTemplates].sort((a, b) =>
        a.template_name.localeCompare(b.template_name),
      ),
    );
  }),

  http.post('/api/v1/equipment-code-templates', async ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const name = String(body.template_name ?? '').trim();
    if (!name || !body.format_definition_json) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'template_name / format_definition_json 必填'),
        { status: 422 },
      );
    }
    if (companyTemplates.some((row) => row.template_name === name)) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_TEMPLATE_DUP', `公司模板名 ${name} 已存在`),
        { status: 409 },
      );
    }
    const created: EquipmentCodeTemplateRow = {
      template_id: newTemplateId(),
      template_name: name,
      description: typeof body.description === 'string' ? body.description : null,
      format_definition_json: defaultSeparatorBody(body),
      status: 'DRAFT',
      version: typeof body.version === 'string' && body.version ? body.version : '1',
      created_at: new Date().toISOString(),
    };
    companyTemplates.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),

  http.get('/api/v1/equipment-code-templates/:template_id', ({ request, params }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const row = companyTemplates.find(
      (item) => item.template_id === String(params.template_id),
    );
    if (!row) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
        { status: 404 },
      );
    }
    return HttpResponse.json(row);
  }),

  http.put('/api/v1/equipment-code-templates/:template_id', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const row = companyTemplates.find(
      (item) => item.template_id === String(params.template_id),
    );
    if (!row) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
        { status: 404 },
      );
    }
    const body = await readBody(request);
    if (body.format_definition_json) {
      row.format_definition_json = defaultSeparatorBody(body);
    }
    if (typeof body.description === 'string' || body.description === null) {
      row.description = body.description;
    }
    if (typeof body.version === 'string') row.version = body.version;
    return HttpResponse.json(row);
  }),

  http.delete('/api/v1/equipment-code-templates/:template_id', ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const id = String(params.template_id);
    const ref = configs.some((cfg) => cfg.source_template_id === id);
    if (ref) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_TEMPLATE_IN_USE', '模板已被项目 fork，不可删除'),
        { status: 409 },
      );
    }
    companyTemplates = companyTemplates.filter((row) => row.template_id !== id);
    return new HttpResponse(null, { status: 204 });
  }),

  ...(['submit', 'approve', 'publish', 'obsolete'] as const).map((action) =>
    http.post(
      `/api/v1/equipment-code-templates/:template_id/${action}`,
      ({ request, params }) => {
        const denied = requireMockRole(request, COMPANY_ACTION_ROLES[action]);
        if (denied) return denied;
        const row = companyTemplates.find(
          (item) => item.template_id === String(params.template_id),
        );
        if (!row) {
          return HttpResponse.json(
            errorEnvelope('EQUIPMENT_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
            { status: 404 },
          );
        }
        const next = companyTransition(row.status, action);
        if (!next) {
          return HttpResponse.json(
            errorEnvelope(
              'EQUIPMENT_CODE_TEMPLATE_BAD_TRANSITION',
              `模板 ${row.template_name} 状态 ${row.status} 不允许 ${action}`,
            ),
            { status: 409 },
          );
        }
        row.status = next;
        return HttpResponse.json(row);
      },
    ),
  ),

  // ---------- 项目级 ----------
  http.get(
    '/api/v1/projects/:project_id/equipment-code-configs/import-template',
    ({ request }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      return xlsxResponse('equipment-numbering-template.xlsx');
    },
  ),

  http.post(
    '/api/v1/projects/:project_id/equipment-code-configs/import',
    async ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const projectId = String(params.project_id);
      let configName = 'EQUIPMENT_NUMBERING';
      let filename = 'equipment-numbering.doc';
      try {
        const form = await request.formData();
        const rawName = form.get('config_name');
        if (typeof rawName === 'string' && rawName.trim()) configName = rawName.trim();
        const file = form.get('file');
        if (file && typeof file === 'object' && 'name' in file) {
          filename = String(file.name);
        }
      } catch {
        // ignore malformed form
      }
      if (!/\.(doc|docx|xlsx|xls|txt)$/i.test(filename)) {
        return HttpResponse.json(
          errorEnvelope('EQUIPMENT_CODE_IMPORT_FORMAT', '只支持 .doc/.docx/.xlsx/.xls/.txt 文件'),
          { status: 422 },
        );
      }
      if (configs.some((row) => row.project_id === projectId && row.config_name === configName)) {
        return HttpResponse.json(
          errorEnvelope('PROJECT_EQUIPMENT_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
          { status: 409 },
        );
      }
      const created: ProjectEquipmentCodeConfigRow = {
        config_id: newConfigId(),
        project_id: projectId,
        source_template_id: null,
        config_name: configName,
        format_definition_json: defaultEquipmentFormat(),
        snapshot_json: null,
        status: 'DRAFT',
        created_at: new Date().toISOString(),
      };
      configs.push(created);
      return HttpResponse.json({
        source_filename: filename,
        config_id: created.config_id,
        config_name: created.config_name,
        status: created.status,
        segment_count: created.format_definition_json.segments?.length ?? 0,
        warnings: ['已按设备编号规格生成 5 段格式（示例 T1001A）'],
      });
    },
  ),

  http.get('/api/v1/projects/:project_id/equipment-code-configs', ({ request, params }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    return HttpResponse.json(
      configs
        .filter((row) => row.project_id === projectId)
        .sort((a, b) => a.config_name.localeCompare(b.config_name)),
    );
  }),

  http.post(
    '/api/v1/projects/:project_id/equipment-code-configs/fork',
    async ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const projectId = String(params.project_id);
      const body = await readBody(request);
      const templateId = String(body.template_id ?? '');
      const configName = String(body.config_name ?? '').trim();
      const template = companyTemplates.find((row) => row.template_id === templateId);
      if (!template) {
        return HttpResponse.json(
          errorEnvelope('EQUIPMENT_CODE_TEMPLATE_NOT_FOUND', '公司模板不存在'),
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
          errorEnvelope('PROJECT_EQUIPMENT_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
          { status: 409 },
        );
      }
      const created: ProjectEquipmentCodeConfigRow = {
        config_id: newConfigId(),
        project_id: projectId,
        source_template_id: templateId,
        config_name: configName,
        format_definition_json: template.format_definition_json,
        snapshot_json: template.format_definition_json,
        status: 'DRAFT',
      };
      configs.push(created);
      return HttpResponse.json(created, { status: 201 });
    },
  ),

  http.post('/api/v1/projects/:project_id/equipment-code-configs', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const body = await readBody(request);
    const configName = String(body.config_name ?? '').trim();
    if (!configName || !body.format_definition_json) {
      return HttpResponse.json(
        errorEnvelope('VALIDATION_ERROR', 'config_name / format_definition_json 必填'),
        { status: 422 },
      );
    }
    if (configs.some((row) => row.project_id === projectId && row.config_name === configName)) {
      return HttpResponse.json(
        errorEnvelope('PROJECT_EQUIPMENT_CODE_CONFIG_DUP', `项目内已存在配置名 ${configName}`),
        { status: 409 },
      );
    }
    const created: ProjectEquipmentCodeConfigRow = {
      config_id: newConfigId(),
      project_id: projectId,
      source_template_id: null,
      config_name: configName,
      format_definition_json: defaultSeparatorBody(body),
      snapshot_json: null,
      status: 'DRAFT',
    };
    configs.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),

  http.put(
    '/api/v1/projects/:project_id/equipment-code-configs/:config_id',
    async ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const row = configs.find(
        (item) =>
          item.project_id === String(params.project_id) &&
          item.config_id === String(params.config_id),
      );
      if (!row) {
        return HttpResponse.json(
          errorEnvelope('PROJECT_EQUIPMENT_CODE_CONFIG_NOT_FOUND', '项目配置不存在'),
          { status: 404 },
        );
      }
      if (row.status !== 'DRAFT' && row.status !== 'PENDING') {
        return HttpResponse.json(
          errorEnvelope(
            'PROJECT_EQUIPMENT_CODE_CONFIG_LOCKED',
            `项目配置 ${row.config_name} 状态 ${row.status} 不可编辑`,
          ),
          { status: 409 },
        );
      }
      const body = await readBody(request);
      if (!body.format_definition_json) {
        return HttpResponse.json(
          errorEnvelope('VALIDATION_ERROR', 'format_definition_json 必填'),
          { status: 422 },
        );
      }
      row.format_definition_json = defaultSeparatorBody(body);
      return HttpResponse.json(row);
    },
  ),

  http.delete(
    '/api/v1/projects/:project_id/equipment-code-configs/:config_id',
    ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const projectId = String(params.project_id);
      const configId = String(params.config_id);
      configs = configs.filter(
        (row) => !(row.project_id === projectId && row.config_id === configId),
      );
      return new HttpResponse(null, { status: 204 });
    },
  ),

  ...(['submit', 'approve', 'reject', 'publish', 'obsolete'] as const).map((action) =>
    http.post(
      `/api/v1/projects/:project_id/equipment-code-configs/:config_id/${action}`,
      ({ request, params }) => {
        const denied = requireMockRole(request, PROJECT_ACTION_ROLES[action]);
        if (denied) return denied;
        const row = configs.find(
          (item) =>
            item.project_id === String(params.project_id) &&
            item.config_id === String(params.config_id),
        );
        if (!row) {
          return HttpResponse.json(
            errorEnvelope('PROJECT_EQUIPMENT_CODE_CONFIG_NOT_FOUND', '项目配置不存在'),
            { status: 404 },
          );
        }
        const next = projectTransition(row.status, action);
        if (!next) {
          return HttpResponse.json(
            errorEnvelope(
              'PROJECT_EQUIPMENT_CODE_CONFIG_BAD_TRANSITION',
              `项目配置 ${row.config_name} 状态 ${row.status} 不允许 ${action}`,
            ),
            { status: 409 },
          );
        }
        row.status = next;
        return HttpResponse.json(row);
      },
    ),
  ),

  // ---------- 校验 ----------
  http.post('/api/v1/equipment-codes/validate', async ({ request }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    const projectId = String(body.project_id ?? '');
    const code = String(body.code ?? '');
    const fmt = effectiveFormat(projectId);
    if (!fmt) {
      return HttpResponse.json(
        errorEnvelope('EQUIPMENT_CODE_NO_CONFIG', `项目 ${projectId} 无已发布的设备编号模板`),
        { status: 409 },
      );
    }
    return HttpResponse.json(validateEquipmentCode(fmt, code));
  }),
];
