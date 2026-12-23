/**
 * PMS / BEDD API 客户端（P10-H · T2 · TODO-195）。
 *
 * ## 形状以契约为准
 *
 * `PmsItemResponse` / `PmsItemListResponse` / `BeddDocument` / `BeddResponse`
 * 全部来自 `src/types/api.d.ts`（OpenAPI 生成）⇒ ⇒ **不手写副本**
 * ⇒ ⇒ 前端手写类型漂移的那一类缺陷（bug-180）从根上没了。
 *
 * ## 签署不在这里
 *
 * 送审 / 审批 / 作废走**通用记录工作流**
 * （`/records/PmsItem/{id}/submit-approval` …）⇒ ⇒ 用
 * `recordActionsApi` ⇒ ⇒ 本模块只管「建 / 改 / 列」。
 */
import { api } from './client';
import type { components } from '../types/api';

/** PMS 条目（契约 `PmsItemResponse`）。 */
export type PmsItem = components['schemas']['PmsItemResponse'];
/** PMS 列表响应（契约 `PmsItemListResponse`）。 */
export type PmsItemListResponse = components['schemas']['PmsItemListResponse'];
/** PMS 条目详情（契约 `PmsItemDetailResponse`，带完整等级明细）。 */
export type PmsItemDetail = components['schemas']['PmsItemDetailResponse'];
/** 等级明细（组件 + P-T 组合）。 */
export type PmsSpec = components['schemas']['PmsSpec'];
/** 组件明细行。 */
export type PmsComponent = components['schemas']['PmsComponent'];
/** P-T 组合点。 */
export type PmsPTRating = components['schemas']['PmsPTRating'];
/** 实时生成的等级索引行。 */
export type PmsIndexRow = components['schemas']['PmsIndexRow'];
/** 导入响应（契约 `PmsImportResponse`）。 */
export type PmsImportResponse = components['schemas']['PmsImportResponse'];
/** 新建 PMS 条目的请求体（契约 `PmsItemCreate`）。 */
export type PmsItemCreate = components['schemas']['PmsItemCreate'];
/** 修改 PMS 条目的请求体（契约 `PmsItemUpdate`）。 */
export type PmsItemUpdate = components['schemas']['PmsItemUpdate'];
/** BEDD 文档（契约 `BeddDocument`）。 */
export type BeddDocument = components['schemas']['BeddDocument'];
/** BEDD 读取响应（契约 `BeddResponse`）。 */
export type BeddResponse = components['schemas']['BeddResponse'];
/** BEDD 字段变化项。 */
export type BeddChangeItem = components['schemas']['BeddChangeItem'];
/** BEDD 版本摘要。 */
export type BeddRevisionSummary = components['schemas']['BeddRevisionSummary'];
/** BEDD 版本详情（含文档与差异）。 */
export type BeddRevisionResponse = components['schemas']['BeddRevisionResponse'];
/** BEDD 版本列表。 */
export type BeddRevisionListResponse = components['schemas']['BeddRevisionListResponse'];
/** BEDD 导入预览响应。 */
export type BeddImportPreviewResponse = components['schemas']['BeddImportPreviewResponse'];
/** 创建 BEDD 新版本的请求体。 */
export type BeddRevisionCreateRequest = components['schemas']['BeddRevisionCreateRequest'];

export const pmsApi = {
  /** `GET /projects/{project_id}/pms`（列表）。 */
  list: (projectId: string): Promise<PmsItemListResponse> =>
    api.get<PmsItemListResponse>(`/projects/${projectId}/pms`).then((r) => r.data),

  /** `POST /projects/{project_id}/pms`（新建 ⇒ ⇒ DRAFT）。 */
  create: (projectId: string, body: PmsItemCreate): Promise<PmsItem> =>
    api.post<PmsItem>(`/projects/${projectId}/pms`, body).then((r) => r.data),

  /** `GET /projects/{project_id}/pms/{item_id}`（详情，带完整组件明细）。 */
  get: (projectId: string, itemId: string): Promise<PmsItemDetail> =>
    api
      .get<PmsItemDetail>(`/projects/${projectId}/pms/${itemId}`)
      .then((r) => r.data),

  /** `PATCH /projects/{project_id}/pms/{item_id}`（**仅 DRAFT**）。 */
  update: (projectId: string, itemId: string, body: PmsItemUpdate): Promise<PmsItem> =>
    api
      .patch<PmsItem>(`/projects/${projectId}/pms/${itemId}`, body)
      .then((r) => r.data),

  /** `DELETE /projects/{project_id}/pms/{item_id}`（仅 DRAFT）。 */
  remove: (projectId: string, itemId: string): Promise<void> =>
    api.delete<void>(`/projects/${projectId}/pms/${itemId}`).then((r) => r.data),

  /** `POST /projects/{project_id}/pms/import`（上传 Word 模板）。 */
  importFile: (projectId: string, file: File): Promise<PmsImportResponse> => {
    const form = new FormData();
    form.append('file', file);
    return api
      .post<PmsImportResponse>(`/projects/${projectId}/pms/import`, form)
      .then((r) => r.data);
  },
};

export const beddApi = {
  /** `GET /projects/{project_id}/bedd`（**没写过 ⇒ 空文档**，不是 404）。 */
  get: (projectId: string): Promise<BeddResponse> =>
    api.get<BeddResponse>(`/projects/${projectId}/bedd`).then((r) => r.data),

  /** `PUT /projects/{project_id}/bedd`（手工保存 ⇒ 创建新版本送审）。 */
  put: (projectId: string, document: BeddDocument): Promise<BeddRevisionResponse> =>
    api
      .put<BeddRevisionResponse>(`/projects/${projectId}/bedd`, document)
      .then((r) => r.data),

  /** `POST /projects/{project_id}/bedd/import/preview`（解析并预览差异，不落库）。 */
  importPreview: (projectId: string, file: File): Promise<BeddImportPreviewResponse> => {
    const form = new FormData();
    form.append('file', file);
    return api
      .post<BeddImportPreviewResponse>(`/projects/${projectId}/bedd/import/preview`, form)
      .then((r) => r.data);
  },

  /** `POST /projects/{project_id}/bedd/revisions`（确认导入 ⇒ 新版本送审）。 */
  createRevision: (
    projectId: string,
    body: BeddRevisionCreateRequest,
  ): Promise<BeddRevisionResponse> =>
    api
      .post<BeddRevisionResponse>(`/projects/${projectId}/bedd/revisions`, body)
      .then((r) => r.data),

  /** `GET /projects/{project_id}/bedd/revisions`（版本历史）。 */
  listRevisions: (projectId: string): Promise<BeddRevisionListResponse> =>
    api
      .get<BeddRevisionListResponse>(`/projects/${projectId}/bedd/revisions`)
      .then((r) => r.data),

  /** `GET /projects/{project_id}/bedd/revisions/{revision_id}`（版本详情）。 */
  getRevision: (projectId: string, revisionId: string): Promise<BeddRevisionResponse> =>
    api
      .get<BeddRevisionResponse>(`/projects/${projectId}/bedd/revisions/${revisionId}`)
      .then((r) => r.data),
};
