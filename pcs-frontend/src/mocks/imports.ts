/**
 * SIM 导入 MSW handlers（Excel 模板 / 预览 / 提交 + PRO/II .out 预览 / 提交）· TODO-243。
 *
 * ## 为什么单独一个文件
 *
 * `handlers.ts` 已 **1900+ 行**（TODO-098 要拆）⇒ ⇒ ⇒ 新端点**不往里塞**
 * ⇒ ⇒ ⇒ 单独一个模块（与 `heat.ts` / `signFlow.ts` 同一手法）。
 *
 * ## 与后端契约的关系
 *
 * 三个响应**全部用生成的 OpenAPI 类型标注** ⇒ ⇒ ⇒ 契约一变 `tsc` 立刻红
 * （TODO-041 / 评审 #24 的口径）。
 *
 * ⚠️ `preview` 在契约里是**裸 dict** ⇒ ⇒ ⇒ 这里也**如实**给裸 dict
 * （前端读字段**必须防御性** ⇒ 见 `src/pages/sim/ImportWizardPage.tsx`）。
 */
import { http, HttpResponse } from "msw";

import type { components } from "../types/api";

type StatefulPreviewResponse = components["schemas"]["StatefulPreviewResponse"];
type StreamImportResult = components["schemas"]["StreamImportResult"];

/** mock 的 `import_id`（stateful preview ⇒ commit 用它）。 */
export const MOCK_IMPORT_ID = "00000000-0000-0000-0000-000000000090";

/** 预览 fixture（**契约形状**：`import_id` + 裸 `preview` dict）。 */
export const mockImportPreview: StatefulPreviewResponse = {
  import_id: MOCK_IMPORT_ID,
  preview: {
    convergence_status: "N/A",
    unreliable_stream_names: [],
    warnings: [],
    template_version: "1.0",
    preview_streams: [
      { tag: "FEED-101", temperature_k: 298.15, phase: "LIQUID" },
      { tag: "PROD-101", temperature_k: 323.15, phase: "VAPOR" },
    ],
  },
};

/** PRO/II mock 的 `import_id`。 */
export const MOCK_PROII_IMPORT_ID = "00000000-0000-0000-0000-000000000091";

/** PRO/II 预览 fixture（`.out` 解析结果 · 无 `template_version`）。 */
export const mockProiiPreview: StatefulPreviewResponse = {
  import_id: MOCK_PROII_IMPORT_ID,
  preview: {
    convergence_status: "CONVERGED",
    unreliable_stream_names: [],
    warnings: [],
    preview_streams: [
      { tag: "S1", temperature_k: 298.15, phase: "LIQUID" },
    ],
  },
};

/** commit fixture（`StreamImportResult`）。 */
export const mockImportCommit: StreamImportResult = {
  committed_count: 2,
  unreliable_count: 0,
  skipped_count: 0,
  stream_ids: [
    "00000000-0000-0000-0000-000000000101",
    "00000000-0000-0000-0000-000000000102",
  ],
};

export const importHandlers = [
  /** Excel 预览（stateful）⇒ 返回 `import_id` + 预览内容。 */
  http.post(
    "/api/v1/projects/:project_id/imports/excel/preview",
    async () => HttpResponse.json(mockImportPreview),
  ),

  /** Excel 提交（stateful）⇒ 落库结果。 */
  http.post(
    "/api/v1/projects/:project_id/imports/excel/commit",
    async () => HttpResponse.json(mockImportCommit),
  ),

  /** PRO/II 预览（stateful）⇒ 返回 `import_id` + 预览内容。 */
  http.post(
    "/api/v1/projects/:project_id/imports/proii/preview",
    async () => HttpResponse.json(mockProiiPreview),
  ),

  /** PRO/II 提交（stateful）⇒ 落库结果。 */
  http.post(
    "/api/v1/projects/:project_id/imports/proii/commit",
    async () => HttpResponse.json(mockImportCommit),
  ),

  /** Excel 模板下载 ⇒ 二进制 `.xlsx`。 */
  http.get(
    "/api/v1/projects/:project_id/imports/excel/template",
    async () =>
      new HttpResponse(new Blob(["xlsx-bytes"]), {
        headers: {
          "Content-Type":
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        },
      }),
  ),
];
