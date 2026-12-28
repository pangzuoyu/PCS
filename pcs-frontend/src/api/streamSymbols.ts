/**
 * 管道编号及物流代码 API 客户端（项目作用域符号表）。
 *
 * 后端端点（`app/api/v1/stream_symbols.py`）：
 * - `GET /projects/{id}/stream-symbols?include_company=true` 合并返回项目符号
 *   与公司级已发布（PUBLISHED）符号；响应没有具名 response_model ⇒ 这里按
 *   后端 `StreamSymbolService.list_project` 的字段显式声明。
 * - `POST /projects/{id}/stream-symbols` 新增项目符号（DRAFT）
 * - `PUT /projects/{id}/stream-symbols/{project_symbol_id}` 修改项目符号
 * - `DELETE /projects/{id}/stream-symbols/{project_symbol_id}` 删除项目符号
 * - `POST /projects/{id}/stream-symbols/fork` 复制公司符号到项目
 * - `POST /projects/{id}/stream-symbols/import/preview` 解析预览（不落库）
 * - `POST /projects/{id}/stream-symbols/import` 保存导入草稿
 * - `POST /projects/{id}/stream-symbols/{project_symbol_id}/{submit|approve|reject|publish}`
 */
import { api } from './client';
import type { components } from '../types/api';

/**
 * 项目作用域下的一行物流代码（项目符号或继承的公司符号）。
 *
 * 契约里该端点响应是裸 `unknown`（后端未声明 response_model）⇒ 按
 * `StreamSymbolService.list_project` 的实际字段声明。
 */
export type ProjectStreamSymbolRow = {
  symbol: string;
  name: string;
  category: string | null;
  project_symbol_id: string | null;
  source_symbol_id: string | null;
  source: 'PROJECT' | 'COMPANY';
  status: string;
  is_active: boolean;
};

/** 新增项目符号请求体（契约 `ProjectSymbolRequest`）。 */
export type CreateProjectSymbolRequest = components['schemas']['ProjectSymbolRequest'];

/** 修改项目符号请求体（契约 `ProjectSymbolUpdateRequest`）。 */
export type UpdateProjectSymbolRequest = components['schemas']['ProjectSymbolUpdateRequest'];

/** 复制公司符号到项目请求体（契约 `ForkProjectSymbolRequest`）。 */
export type ForkProjectSymbolRequest = components['schemas']['ForkProjectSymbolRequest'];

export type ProjectSymbolTransitionAction =
  | 'submit'
  | 'approve'
  | 'reject'
  | 'publish';

export type MediumCodeImportResponse = {
  source_filename: string;
  created: number;
  updated: number;
  skipped: number;
  items: Array<{
    code: string;
    name: string;
    category: string;
    action: string;
    reason: string | null;
  }>;
  warnings: string[];
};

export const streamSymbolsApi = {
  /** 列出当前项目的有效物流代码（含继承的公司级已发布符号）。 */
  listProject: (projectId: string, includeCompany = true): Promise<ProjectStreamSymbolRow[]> =>
    api
      .get<ProjectStreamSymbolRow[]>(`/projects/${projectId}/stream-symbols`, {
        params: { include_company: includeCompany },
      })
      .then((r) => r.data),

  /** 在当前项目新增一条项目级物流代码。 */
  create: (
    projectId: string,
    body: CreateProjectSymbolRequest,
  ): Promise<ProjectStreamSymbolRow> =>
    api
      .post<ProjectStreamSymbolRow>(`/projects/${projectId}/stream-symbols`, body)
      .then((r) => r.data),

  /** 修改项目级物流代码（名称 / 分类 / 启用状态）。 */
  update: (
    projectId: string,
    projectSymbolId: string,
    body: UpdateProjectSymbolRequest,
  ): Promise<ProjectStreamSymbolRow> =>
    api
      .put<ProjectStreamSymbolRow>(
        `/projects/${projectId}/stream-symbols/${projectSymbolId}`,
        body,
      )
      .then((r) => r.data),

  /** 删除项目级物流代码。 */
  remove: (projectId: string, projectSymbolId: string): Promise<void> =>
    api
      .delete<void>(`/projects/${projectId}/stream-symbols/${projectSymbolId}`)
      .then(() => undefined),

  /** 解析 .xls/.xlsx 介质代码表并返回导入预览（不写数据库）。 */
  previewImport: (
    projectId: string,
    file: File,
  ): Promise<MediumCodeImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    return api
      .post<MediumCodeImportResponse>(
        `/projects/${projectId}/stream-symbols/import/preview`,
        form,
      )
      .then((r) => r.data);
  },

  /** 将已预览的介质代码表保存为项目草稿（新增/更新 DRAFT）。 */
  importFile: (projectId: string, file: File): Promise<MediumCodeImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    return api
      .post<MediumCodeImportResponse>(
        `/projects/${projectId}/stream-symbols/import`,
        form,
      )
      .then((r) => r.data);
  },

  /** 项目级介质代码状态流转（提交校审 / 审核 / 退回 / 发布）。 */
  transition: (
    projectId: string,
    projectSymbolId: string,
    action: ProjectSymbolTransitionAction,
  ): Promise<ProjectStreamSymbolRow> =>
    api
      .post<ProjectStreamSymbolRow>(
        `/projects/${projectId}/stream-symbols/${projectSymbolId}/${action}`,
      )
      .then((r) => r.data),

  /** 下载介质代码标准导入模板。 */
  downloadTemplate: (projectId: string): Promise<Blob> =>
    api
      .get<Blob>(`/projects/${projectId}/stream-symbols/import-template`, {
        responseType: 'blob',
      })
      .then((r) => r.data),

  /** 复制公司级已发布符号到项目（不传 symbol_id 表示全部）。 */
  fork: (
    projectId: string,
    body: ForkProjectSymbolRequest = {},
  ): Promise<ProjectStreamSymbolRow[]> =>
    api
      .post<ProjectStreamSymbolRow[]>(`/projects/${projectId}/stream-symbols/fork`, body)
      .then((r) => r.data),
};
