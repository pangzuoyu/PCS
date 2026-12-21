/**
 * SIM 导入 API 客户端（Excel 模板下载 / 预览 / 提交 + PRO/II .out 预览 / 提交）· TODO-243。
 *
 * ## 为什么此前没有这个文件
 *
 * `/sim/import` 页面是**纯骨架**（4 步 UI 占位 · **零网络调用**）
 * ⇒ ⇒ ⇒ 后端 Excel 模板第 4 个 sheet「模板信息」（`template_version`）
 * 与预览返回的 `warnings`（含 TODO-244 的**多余列点名**）在前端**看不见**
 * ⇒ ⇒ ⇒ 用户不知道自己上传的是哪个版本的文件。
 *
 * ## 三个端点都是**契约里**的
 *
 * | 端点 | 契约 |
 * |---|---|
 * | `POST /projects/{id}/imports/excel/preview` | `StatefulPreviewResponse` |
 * | `POST /projects/{id}/imports/excel/commit` | `StreamImportResult` |
 * | `GET  /projects/{id}/imports/excel/template` | 二进制（`.xlsx`）|
 * | `POST /projects/{id}/imports/proii/preview` | `StatefulPreviewResponse` |
 * | `POST /projects/{id}/imports/proii/commit` | `StreamImportResult` |
 *
 * ⚠️ **类型一律契约派生** —— 手写副本缺字段就静默丢（TODO-064 / TODO-109
 * 两条债的同一个根因）。
 */
import { api } from './client';
import type { components } from '../types/api';

/** stateful preview 响应（**契约派生**）。 */
export type StatefulPreviewResponse = components['schemas']['StatefulPreviewResponse'];

/** commit 响应（**契约派生**）。 */
export type StreamImportResult = components['schemas']['StreamImportResult'];

export const importApi = {
  /**
   * Excel 预览（**stateful**）：解析 ⇒ 落 `sim_imports`（status=PREVIEW）
   * ⇒ ⇒ ⇒ 返回 `import_id`（commit 阶段要）+ `preview`（内容）。
   *
   * ⚠️ 契约里 `preview` 是**裸 dict**（`{[key: string]: unknown}`）
   * ⇒ ⇒ ⇒ 前端读里面的字段**必须防御性**（`?? 兜底`）。
   */
  previewExcel: (projectId: string, file: File): Promise<StatefulPreviewResponse> => {
    const form = new FormData();
    form.append('file_xlsx', file);
    return api
      .post<StatefulPreviewResponse>(`/projects/${projectId}/imports/excel/preview`, form)
      .then((r) => r.data);
  },

  /**
   * Excel 提交（**stateful**）：用 `import_id` 落库。
   *
   * ⚠️ `import_id` 来自 preview —— 前端**不许自己造**。
   */
  commitExcel: (projectId: string, importId: string): Promise<StreamImportResult> =>
    api
      .post<StreamImportResult>(`/projects/${projectId}/imports/excel/commit`, {
        import_id: importId,
      })
      .then((r) => r.data),

  /**
   * PRO/II 预览（**stateful**）：`.out` 必选，`.inp` 可选；解析后返回 `import_id` + 预览。
   */
  previewProii: (
    projectId: string,
    outFile: File,
    inpFile?: File | null,
  ): Promise<StatefulPreviewResponse> => {
    const form = new FormData();
    form.append('file_out', outFile);
    if (inpFile) form.append('file_inp', inpFile);
    return api
      .post<StatefulPreviewResponse>(`/projects/${projectId}/imports/proii/preview`, form)
      .then((r) => r.data);
  },

  /** PRO/II 提交（**stateful**）：用 preview 返回的 `import_id` 落库。 */
  commitProii: (projectId: string, importId: string): Promise<StreamImportResult> =>
    api
      .post<StreamImportResult>(`/projects/${projectId}/imports/proii/commit`, {
        import_id: importId,
      })
      .then((r) => r.data),

  /** 下载 Excel 模板（`.xlsx` 二进制）。 */
  downloadTemplate: (projectId: string): Promise<Blob> =>
    api
      .get(`/projects/${projectId}/imports/excel/template`, { responseType: 'blob' })
      .then((r) => r.data as Blob),
};
