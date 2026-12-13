/**
 * SIM 导入 MSW handlers 真跑测试（TODO-243）。
 *
 * 覆盖：
 * 1. POST /api/v1/projects/{id}/imports/excel/preview → 200 + 契约形状
 *    （`import_id` + 裸 `preview` dict · 含 `template_version`）
 * 2. POST /api/v1/projects/{id}/imports/excel/commit → 200 + `StreamImportResult`
 * 3. GET  /api/v1/projects/{id}/imports/excel/template → 二进制 `.xlsx`
 * 4. **路径注册在 OpenAPI 里**（防 typo ⇒ 见 `handlers.test.ts` 的同款断言）
 */
import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { setupServer } from "msw/node";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import {
  importHandlers,
  mockImportCommit,
  MOCK_IMPORT_ID,
} from "../../src/mocks/imports";
import { mockAuthToken } from "../../src/mocks/handlers";

const BEARER = `Bearer ${mockAuthToken}`;

const server = setupServer(...importHandlers);

beforeAll(() => server.listen({ onUnhandledRequest: "bypass" }));
afterAll(() => server.close());

const BASE = "/api/v1/projects/00000000-0000-0000-0000-000000000001/imports/excel";

describe("MSW SIM 导入 handlers (TODO-243)", () => {
  it("POST /imports/excel/preview → 200 + import_id + template_version", async () => {
    const fd = new FormData();
    fd.append("file_xlsx", new File(["xlsx"], "streams.xlsx"));

    const res = await fetch(`${BASE}/preview`, {
      method: "POST",
      body: fd,
      headers: { Authorization: BEARER },
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.import_id).toBe(MOCK_IMPORT_ID);
    // ⚠️ `preview` 在契约里是**裸 dict** ⇒ 前端**必须**防御性读
    expect(body.preview.template_version).toBe("1.0");
    expect(Array.isArray(body.preview.warnings)).toBe(true);
    expect(Array.isArray(body.preview.preview_streams)).toBe(true);
  });

  it("POST /imports/excel/commit → 200 + StreamImportResult", async () => {
    const res = await fetch(`${BASE}/commit`, {
      method: "POST",
      headers: { Authorization: BEARER, "Content-Type": "application/json" },
      body: JSON.stringify({ import_id: MOCK_IMPORT_ID }),
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.committed_count).toBe(mockImportCommit.committed_count);
    expect(body.unreliable_count).toBe(mockImportCommit.unreliable_count);
    expect(body.skipped_count).toBe(mockImportCommit.skipped_count);
  });

  it("GET /imports/excel/template → 二进制 .xlsx", async () => {
    const res = await fetch(`${BASE}/template`, { headers: { Authorization: BEARER } });
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toContain("spreadsheetml.sheet");
    expect((await res.arrayBuffer()).byteLength).toBeGreaterThan(0);
  });

  it("三个 handler 的路径都在 OpenAPI 里（防 typo）", () => {
    const openapi = JSON.parse(
      readFileSync(resolve(process.cwd(), "openapi.snapshot.json"), "utf8"),
    );
    for (const h of importHandlers) {
      const path = (h as { info?: { path?: string } }).info?.path;
      expect(path, "handler missing path").toBeDefined();
      const normalized = path!.replace(/:([A-Za-z0-9_]+)/g, "{$1}");
      expect(openapi.paths[normalized], `OpenAPI missing ${normalized}`).toBeDefined();
    }
  });
});
