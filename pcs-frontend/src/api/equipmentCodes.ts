/**
 * 设备编号模板 API 客户端（公司级模板 + 项目级配置 + 校验）。
 *
 * 对应后端 `app/api/v1/equipment_codes.py`：
 * - `GET/POST/PUT/DELETE /equipment-code-templates`（公司级模板 + 5 态流）
 * - `GET/POST /projects/{project_id}/equipment-code-configs`
 * - `POST /projects/{project_id}/equipment-code-configs/fork`
 * - `PUT/DELETE /projects/{project_id}/equipment-code-configs/{config_id}`
 * - `POST /projects/{project_id}/equipment-code-configs/{config_id}/{submit|approve|reject|publish|obsolete}`
 * - `POST /equipment-codes/validate`
 */
import { api } from './client';

export type EquipmentCodeConfigStatus =
  | 'DRAFT'
  | 'PENDING'
  | 'APPROVED'
  | 'PUBLISHED'
  | 'OBSOLETE';

export type EquipmentCodeSegmentType =
  | 'enum'
  | 'free_text'
  | 'constant'
  | 'delimiter';

export type EquipmentCodeFormatSegment = {
  key: string;
  type: EquipmentCodeSegmentType;
  position?: number;
  length?: number;
  values?: string[];
  value?: string;
  required?: boolean;
  regex?: string;
  separator?: string;
};

export type RawEquipmentCodeFormatDefinition = {
  separator?: string;
  segments?: EquipmentCodeFormatSegment[];
};

export type EquipmentCodeFormatDefinition = {
  separator: string;
  segments: EquipmentCodeFormatSegment[];
};

export type ProjectEquipmentCodeConfigRow = {
  config_id: string;
  project_id: string;
  source_template_id: string | null;
  config_name: string;
  format_definition_json: RawEquipmentCodeFormatDefinition;
  snapshot_json: RawEquipmentCodeFormatDefinition | null;
  status: EquipmentCodeConfigStatus;
  created_at?: string;
  updated_at?: string;
};

export type EquipmentCodeTemplateRow = {
  template_id: string;
  template_name: string;
  description?: string | null;
  format_definition_json: RawEquipmentCodeFormatDefinition;
  status: EquipmentCodeConfigStatus;
  version?: string;
  created_at?: string;
  updated_at?: string | null;
};

export type EquipmentCodeConfigAction =
  | 'submit'
  | 'approve'
  | 'reject'
  | 'publish'
  | 'obsolete';

export type EquipmentCodeTemplateAction =
  | 'submit'
  | 'approve'
  | 'publish'
  | 'obsolete';

export type EquipmentCodeImportResponse = {
  source_filename: string;
  config_id: string;
  config_name: string;
  status: string;
  segment_count: number;
  warnings: string[];
};

export type EquipmentCodeTemplateImportResponse = {
  source_filename: string;
  template_id: string;
  template_name: string;
  status: string;
  segment_count: number;
  warnings: string[];
};

export type ValidateEquipmentCodeRequest = {
  project_id: string;
  code: string;
};

export type ValidateEquipmentCodeResponse = {
  valid: boolean;
  errors: string[];
  segments: Record<string, string>;
};

const basePath = (projectId: string): string =>
  `/projects/${projectId}/equipment-code-configs`;

export const equipmentCodesApi = {
  listProject: (projectId: string): Promise<ProjectEquipmentCodeConfigRow[]> =>
    api.get<ProjectEquipmentCodeConfigRow[]>(basePath(projectId)).then((r) => r.data),

  listTemplates: (): Promise<EquipmentCodeTemplateRow[]> =>
    api.get<EquipmentCodeTemplateRow[]>('/equipment-code-templates').then((r) => r.data),

  createTemplate: (body: {
    template_name: string;
    description?: string | null;
    format_definition_json: EquipmentCodeFormatDefinition;
    version?: string;
  }): Promise<EquipmentCodeTemplateRow> =>
    api.post<EquipmentCodeTemplateRow>('/equipment-code-templates', body).then((r) => r.data),

  updateTemplate: (
    templateId: string,
    body: {
      description?: string | null;
      format_definition_json?: EquipmentCodeFormatDefinition;
      version?: string;
    },
  ): Promise<EquipmentCodeTemplateRow> =>
    api
      .put<EquipmentCodeTemplateRow>(`/equipment-code-templates/${templateId}`, body)
      .then((r) => r.data),

  removeTemplate: (templateId: string): Promise<void> =>
    api.delete<void>(`/equipment-code-templates/${templateId}`).then(() => undefined),

  transitionTemplate: (
    templateId: string,
    action: EquipmentCodeTemplateAction,
  ): Promise<EquipmentCodeTemplateRow> =>
    api
      .post<EquipmentCodeTemplateRow>(`/equipment-code-templates/${templateId}/${action}`)
      .then((r) => r.data),

  importTemplate: (
    file: File,
    templateName?: string,
  ): Promise<EquipmentCodeTemplateImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    if (templateName?.trim()) form.append('template_name', templateName.trim());
    return api
      .post<EquipmentCodeTemplateImportResponse>('/equipment-code-templates/import', form)
      .then((r) => r.data);
  },

  downloadCompanyTemplate: (): Promise<Blob> =>
    api
      .get<Blob>('/equipment-code-templates/import-template', {
        responseType: 'blob',
      })
      .then((r) => r.data),

  create: (
    projectId: string,
    body: { config_name: string; format_definition_json: EquipmentCodeFormatDefinition },
  ): Promise<ProjectEquipmentCodeConfigRow> =>
    api.post<ProjectEquipmentCodeConfigRow>(basePath(projectId), body).then((r) => r.data),

  fork: (
    projectId: string,
    body: { template_id: string; config_name: string },
  ): Promise<ProjectEquipmentCodeConfigRow> =>
    api.post<ProjectEquipmentCodeConfigRow>(`${basePath(projectId)}/fork`, body).then((r) => r.data),

  update: (
    projectId: string,
    configId: string,
    body: { format_definition_json: EquipmentCodeFormatDefinition },
  ): Promise<ProjectEquipmentCodeConfigRow> =>
    api
      .put<ProjectEquipmentCodeConfigRow>(`${basePath(projectId)}/${configId}`, body)
      .then((r) => r.data),

  remove: (projectId: string, configId: string): Promise<void> =>
    api.delete<void>(`${basePath(projectId)}/${configId}`).then(() => undefined),

  transition: (
    projectId: string,
    configId: string,
    action: EquipmentCodeConfigAction,
  ): Promise<ProjectEquipmentCodeConfigRow> =>
    api
      .post<ProjectEquipmentCodeConfigRow>(
        `${basePath(projectId)}/${configId}/${action}`,
      )
      .then((r) => r.data),

  importFile: (
    projectId: string,
    file: File,
    configName?: string,
  ): Promise<EquipmentCodeImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    if (configName?.trim()) form.append('config_name', configName.trim());
    return api
      .post<EquipmentCodeImportResponse>(`${basePath(projectId)}/import`, form)
      .then((r) => r.data);
  },

  downloadTemplate: (projectId: string): Promise<Blob> =>
    api
      .get<Blob>(`${basePath(projectId)}/import-template`, {
        responseType: 'blob',
      })
      .then((r) => r.data),

  validate: (body: ValidateEquipmentCodeRequest): Promise<ValidateEquipmentCodeResponse> =>
    api.post<ValidateEquipmentCodeResponse>('/equipment-codes/validate', body).then((r) => r.data),
};
