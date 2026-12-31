/**
 * 管道代码格式配置 API 客户端（公司级模板 + 项目级配置）。
 *
 * 对应后端 `app/api/v1/pipe_codes.py`：
 * - `GET/POST/PUT/DELETE /pipe-code-templates`（公司级模板 + 5 态流）
 * - `GET/POST /projects/{project_id}/pipe-code-configs`
 * - `POST /projects/{project_id}/pipe-code-configs/fork`
 * - `PUT/DELETE /projects/{project_id}/pipe-code-configs/{config_id}`
 * - `POST /projects/{project_id}/pipe-code-configs/{config_id}/{submit|approve|reject|publish|obsolete}`
 * - `POST /pipe-codes/generate` · `POST /pipe-codes/validate`
 *
 * 项目级配置端点未声明 response_model ⇒ 按 `ProjectPipeCodeConfig` ORM 列声明。
 */
import { api } from './client';
import type { components } from '../types/api';

export type PipeCodeConfigStatus =
  | 'DRAFT'
  | 'PENDING'
  | 'APPROVED'
  | 'PUBLISHED'
  | 'OBSOLETE';

export type PipeCodeSegmentType =
  | 'enum'
  | 'stream_symbol'
  | 'auto_increment'
  | 'free_text'
  | 'constant'
  | 'delimiter';

export type PipeCodeFormatSegment = {
  key: string;
  type: PipeCodeSegmentType;
  position?: number;
  length?: number;
  values?: string[];
  value?: string;
  required?: boolean;
  regex?: string;
  separator?: string;
};

/** 后端 `format_definition_json` 的未归一化形状（读取时容错）。 */
export type RawPipeCodeFormatDefinition = {
  separator?: string;
  segments?: PipeCodeFormatSegment[];
};

/** 归一化后的格式定义（编辑 / 保存 / 校验使用）。 */
export type PipeCodeFormatDefinition = {
  separator: string;
  segments: PipeCodeFormatSegment[];
};

export type ProjectPipeCodeConfigRow = {
  config_id: string;
  project_id: string;
  source_template_id: string | null;
  config_name: string;
  format_definition_json: RawPipeCodeFormatDefinition;
  snapshot_json: RawPipeCodeFormatDefinition | null;
  status: PipeCodeConfigStatus;
  created_at?: string;
  updated_at?: string;
};

/** 公司级管道代码模板行（`GET /pipe-code-templates`）。 */
export type PipeCodeTemplateRow = {
  template_id: string;
  template_name: string;
  description?: string | null;
  format_definition_json: RawPipeCodeFormatDefinition;
  status: PipeCodeConfigStatus;
  version?: string;
  created_at?: string;
  updated_at?: string | null;
};

export type PipeCodeConfigAction =
  | 'submit'
  | 'approve'
  | 'reject'
  | 'publish'
  | 'obsolete';

export type PipeCodeTemplateAction =
  | 'submit'
  | 'approve'
  | 'publish'
  | 'obsolete';

export type PipeCodeImportResponse = {
  source_filename: string;
  config_id: string;
  config_name: string;
  status: string;
  segment_count: number;
  warnings: string[];
};

export type PipeCodeTemplateImportResponse = {
  source_filename: string;
  template_id: string;
  template_name: string;
  status: string;
  segment_count: number;
  warnings: string[];
};

export type GeneratePipeCodeRequest = components['schemas']['GenerateRequest'];
export type GeneratePipeCodeResponse = components['schemas']['GenerateResponse'];
export type ValidatePipeCodeRequest = components['schemas']['ValidateRequest'];
export type ValidatePipeCodeResponse = components['schemas']['ValidateResponse'];

const basePath = (projectId: string): string =>
  `/projects/${projectId}/pipe-code-configs`;

export const pipeCodesApi = {
  listProject: (projectId: string): Promise<ProjectPipeCodeConfigRow[]> =>
    api.get<ProjectPipeCodeConfigRow[]>(basePath(projectId)).then((r) => r.data),

  /** 公司级模板（项目无 PUBLISHED 配置时按后端同口径回退取最新 PUBLISHED）。 */
  listTemplates: (): Promise<PipeCodeTemplateRow[]> =>
    api.get<PipeCodeTemplateRow[]>('/pipe-code-templates').then((r) => r.data),

  createTemplate: (body: {
    template_name: string;
    description?: string | null;
    format_definition_json: PipeCodeFormatDefinition;
    version?: string;
  }): Promise<PipeCodeTemplateRow> =>
    api.post<PipeCodeTemplateRow>('/pipe-code-templates', body).then((r) => r.data),

  updateTemplate: (
    templateId: string,
    body: {
      description?: string | null;
      format_definition_json?: PipeCodeFormatDefinition;
      version?: string;
    },
  ): Promise<PipeCodeTemplateRow> =>
    api
      .put<PipeCodeTemplateRow>(`/pipe-code-templates/${templateId}`, body)
      .then((r) => r.data),

  removeTemplate: (templateId: string): Promise<void> =>
    api.delete<void>(`/pipe-code-templates/${templateId}`).then(() => undefined),

  transitionTemplate: (
    templateId: string,
    action: PipeCodeTemplateAction,
  ): Promise<PipeCodeTemplateRow> =>
    api
      .post<PipeCodeTemplateRow>(
        `/pipe-code-templates/${templateId}/${action}`,
      )
      .then((r) => r.data),

  /** 上传管道编号规格文件，生成公司级 DRAFT 模板。 */
  importTemplate: (
    file: File,
    templateName?: string,
  ): Promise<PipeCodeTemplateImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    if (templateName?.trim()) form.append('template_name', templateName.trim());
    return api
      .post<PipeCodeTemplateImportResponse>(
        '/pipe-code-templates/import',
        form,
      )
      .then((r) => r.data);
  },

  /** 下载公司级管道编号规格标准导入模板。 */
  downloadCompanyTemplate: (): Promise<Blob> =>
    api
      .get<Blob>('/pipe-code-templates/import-template', {
        responseType: 'blob',
      })
      .then((r) => r.data),

  create: (
    projectId: string,
    body: { config_name: string; format_definition_json: PipeCodeFormatDefinition },
  ): Promise<ProjectPipeCodeConfigRow> =>
    api
      .post<ProjectPipeCodeConfigRow>(basePath(projectId), body)
      .then((r) => r.data),

  fork: (
    projectId: string,
    body: { template_id: string; config_name: string },
  ): Promise<ProjectPipeCodeConfigRow> =>
    api
      .post<ProjectPipeCodeConfigRow>(`${basePath(projectId)}/fork`, body)
      .then((r) => r.data),

  update: (
    projectId: string,
    configId: string,
    body: { format_definition_json: PipeCodeFormatDefinition },
  ): Promise<ProjectPipeCodeConfigRow> =>
    api
      .put<ProjectPipeCodeConfigRow>(`${basePath(projectId)}/${configId}`, body)
      .then((r) => r.data),

  remove: (projectId: string, configId: string): Promise<void> =>
    api.delete<void>(`${basePath(projectId)}/${configId}`).then(() => undefined),

  transition: (
    projectId: string,
    configId: string,
    action: PipeCodeConfigAction,
  ): Promise<ProjectPipeCodeConfigRow> =>
    api
      .post<ProjectPipeCodeConfigRow>(
        `${basePath(projectId)}/${configId}/${action}`,
      )
      .then((r) => r.data),

  /** 上传管道编号规格文件，生成项目级 DRAFT 配置。 */
  importFile: (
    projectId: string,
    file: File,
    configName?: string,
  ): Promise<PipeCodeImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    if (configName?.trim()) form.append('config_name', configName.trim());
    return api
      .post<PipeCodeImportResponse>(
        `${basePath(projectId)}/import`,
        form,
      )
      .then((r) => r.data);
  },

  /** 下载管道编号规格标准导入模板。 */
  downloadTemplate: (projectId: string): Promise<Blob> =>
    api
      .get<Blob>(`${basePath(projectId)}/import-template`, {
        responseType: 'blob',
      })
      .then((r) => r.data),

  generate: (body: GeneratePipeCodeRequest): Promise<GeneratePipeCodeResponse> =>
    api.post<GeneratePipeCodeResponse>('/pipe-codes/generate', body).then((r) => r.data),

  validate: (body: ValidatePipeCodeRequest): Promise<ValidatePipeCodeResponse> =>
    api.post<ValidatePipeCodeResponse>('/pipe-codes/validate', body).then((r) => r.data),
};
