/**
 * MSW mock —— **管道编号及物流代码**（项目作用域符号表，dev + 测试共用）。
 *
 * 对应后端 `app/api/v1/stream_symbols.py` 的项目作用域端点：
 * - `GET /projects/:project_id/stream-symbols`
 * - `POST /projects/:project_id/stream-symbols`
 * - `PUT /projects/:project_id/stream-symbols/:project_symbol_id`
 * - `DELETE /projects/:project_id/stream-symbols/:project_symbol_id`
 * - `POST /projects/:project_id/stream-symbols/fork`
 *
 * 端点均在 OpenAPI 契约中 ⇒ 放 `handlers` 组（参与 drift 校验）。
 */
import { http, HttpResponse } from "msw";

import { errorEnvelope, requireMockRole } from "../auth";

const READ_ROLES = ["DESIGNER", "PROCESS_CONTROLLER", "REVIEWER", "SYSTEM_ADMIN"] as const;
const WRITE_ROLES = ["PROCESS_CONTROLLER", "SYSTEM_ADMIN"] as const;
const REVIEW_ROLES = ["REVIEWER", "SYSTEM_ADMIN"] as const;

interface CompanySymbol {
  symbol_id: string;
  symbol: string;
  name: string;
  category: string | null;
  status: string;
  is_active: boolean;
}

interface ProjectSymbol {
  project_symbol_id: string;
  project_id: string;
  source_symbol_id: string | null;
  symbol: string;
  name: string;
  category: string | null;
  status: string;
  is_active: boolean;
}

const companySymbols: CompanySymbol[] = [
  {
    symbol_id: "00000000-0000-4000-8000-000000000101",
    symbol: "P",
    name: "工艺物流",
    category: "PROCESS",
    status: "PUBLISHED",
    is_active: true,
  },
  {
    symbol_id: "00000000-0000-4000-8000-000000000102",
    symbol: "WW",
    name: "废水",
    category: "UTILITY",
    status: "PUBLISHED",
    is_active: true,
  },
];

const SEED_PROJECT_ID = "00000000-0000-0000-0000-000000000001";

let nextId = 1;
function newProjectSymbolId(): string {
  return `00000000-0000-4000-8000-${String(1000 + nextId++).padStart(12, "0")}`;
}

const projectSymbols: ProjectSymbol[] = [
  {
    project_symbol_id: "00000000-0000-4000-8000-000000002001",
    project_id: SEED_PROJECT_ID,
    source_symbol_id: null,
    symbol: "CW",
    name: "循环冷却水",
    category: "UTILITY",
    status: "DRAFT",
    is_active: true,
  },
];

type StreamSymbolListRow = {
  symbol: string;
  name: string;
  category: string | null;
  project_symbol_id: string | null;
  source_symbol_id: string | null;
  source: "PROJECT" | "COMPANY";
  status: string;
  is_active: boolean;
};

function toRow(row: ProjectSymbol): StreamSymbolListRow {
  return {
    symbol: row.symbol,
    name: row.name,
    category: row.category,
    project_symbol_id: row.project_symbol_id,
    source_symbol_id: row.source_symbol_id,
    source: "PROJECT" as const,
    status: row.status,
    is_active: row.is_active,
  };
}

async function readBody(request: Request): Promise<Record<string, unknown>> {
  try {
    const body = await request.json();
    return body && typeof body === "object" ? (body as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

function isDuplicate(projectId: string, symbol: string): boolean {
  return projectSymbols.some(
    (row) => row.project_id === projectId && row.symbol === symbol,
  );
}

const MEDIUM_IMPORT_SEEDS = [
  { code: 'AB', name: 'Inhibitor', category: 'PROCESS' },
  { code: 'N2', name: 'Nitrogen', category: 'UTILITY' },
];

function projectSymbolTransitionHandler(
  action: "submit" | "approve" | "reject" | "publish",
  allowedRoles: readonly string[],
  allowedFrom: string,
  nextStatus: string,
) {
  return http.post(
    `/api/v1/projects/:project_id/stream-symbols/:project_symbol_id/${action}`,
    ({ request, params }) => {
      const denied = requireMockRole(request, allowedRoles);
      if (denied) return denied;
      const projectId = String(params.project_id);
      const row = projectSymbols.find(
        (item) =>
          item.project_id === projectId &&
          item.project_symbol_id === String(params.project_symbol_id),
      );
      if (!row) {
        return HttpResponse.json(
          errorEnvelope("PROJECT_STREAM_SYMBOL_NOT_FOUND", "项目符号不存在"),
          { status: 404 },
        );
      }
      if (row.status !== allowedFrom) {
        return HttpResponse.json(
          errorEnvelope(
            "PROJECT_STREAM_SYMBOL_BAD_TRANSITION",
            `状态 ${row.status} 不允许 ${action}`,
          ),
          { status: 409 },
        );
      }
      row.status = nextStatus;
      return HttpResponse.json(toRow(row));
    },
  );
}

export const streamSymbolHandlers = [
  http.get('/api/v1/projects/:project_id/stream-symbols/import-template', ({ request }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    return new HttpResponse(new Uint8Array([0x50, 0x4b, 0x03, 0x04]), {
      headers: {
        'Content-Type':
          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'Content-Disposition': 'attachment; filename="medium-code-template.xlsx"',
      },
    });
  }),

  http.post('/api/v1/projects/:project_id/stream-symbols/import/preview', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    let filename = 'medium-code-template.xlsx';
    try {
      const form = await request.formData();
      const file = form.get('file');
      if (file && typeof file === 'object' && 'name' in file) {
        filename = String(file.name);
      }
    } catch {
      // ignore malformed form in mock
    }
    let created = 0;
    let skipped = 0;
    const items = MEDIUM_IMPORT_SEEDS.map((seed) => {
      if (isDuplicate(projectId, seed.code)) {
        skipped += 1;
        return {
          code: seed.code,
          name: seed.name,
          category: seed.category,
          action: 'SKIPPED',
          reason: '已存在且内容相同',
        };
      }
      created += 1;
      return {
        code: seed.code,
        name: seed.name,
        category: seed.category,
        action: 'CREATED',
        reason: null,
      };
    });
    return HttpResponse.json({
      source_filename: filename,
      created,
      updated: 0,
      skipped,
      items,
      warnings: [],
    });
  }),

  http.post('/api/v1/projects/:project_id/stream-symbols/import', async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    let filename = 'medium-code-template.xlsx';
    try {
      const form = await request.formData();
      const file = form.get('file');
      if (file && typeof file === 'object' && 'name' in file) {
        filename = String(file.name);
      }
    } catch {
      // ignore malformed form in mock
    }
    const createdRows: StreamSymbolListRow[] = [];
    for (const seed of MEDIUM_IMPORT_SEEDS) {
      if (isDuplicate(projectId, seed.code)) continue;
      const row: ProjectSymbol = {
        project_symbol_id: newProjectSymbolId(),
        project_id: projectId,
        source_symbol_id: null,
        symbol: seed.code,
        name: seed.name,
        category: seed.category,
        status: 'DRAFT',
        is_active: true,
      };
      projectSymbols.push(row);
      createdRows.push(toRow(row));
    }
    return HttpResponse.json({
      source_filename: filename,
      created: createdRows.length,
      updated: 0,
      skipped: 0,
      items: createdRows.map((r) => ({
        code: r.symbol,
        name: r.name,
        category: r.category,
        action: 'CREATED',
        reason: null,
      })),
      warnings: [],
    });
  }),

  http.get("/api/v1/projects/:project_id/stream-symbols", ({ request, params }) => {
    const denied = requireMockRole(request, READ_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const url = new URL(request.url);
    const includeCompany = url.searchParams.get("include_company") !== "false";

    const rows: StreamSymbolListRow[] = projectSymbols
      .filter((row) => row.project_id === projectId)
      .map(toRow);
    if (includeCompany) {
      const existing = new Set(rows.map((row) => row.symbol));
      for (const ss of companySymbols) {
        if (ss.status !== "PUBLISHED" || existing.has(ss.symbol)) continue;
        rows.push({
          symbol: ss.symbol,
          name: ss.name,
          category: ss.category,
          project_symbol_id: null,
          source_symbol_id: null,
          source: "COMPANY",
          status: "INHERITED",
          is_active: ss.is_active,
        });
      }
    }
    return HttpResponse.json(rows);
  }),

  http.post("/api/v1/projects/:project_id/stream-symbols", async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const body = await readBody(request);
    const symbol = String(body.symbol ?? "").trim();
    const name = String(body.name ?? "").trim();
    if (!symbol || !name) {
      return HttpResponse.json(
        errorEnvelope("VALIDATION_ERROR", "symbol 与 name 必填"),
        { status: 422 },
      );
    }
    if (isDuplicate(projectId, symbol)) {
      return HttpResponse.json(
        errorEnvelope("PROJECT_STREAM_SYMBOL_DUP", `项目内已存在符号 ${symbol}`),
        { status: 409 },
      );
    }
    const created: ProjectSymbol = {
      project_symbol_id: newProjectSymbolId(),
      project_id: projectId,
      source_symbol_id: null,
      symbol,
      name,
      category:
        typeof body.category === "string" && body.category.trim()
          ? body.category.trim()
          : null,
      status: "DRAFT",
      is_active: true,
    };
    projectSymbols.push(created);
    return HttpResponse.json(toRow(created), { status: 201 });
  }),

  http.post("/api/v1/projects/:project_id/stream-symbols/fork", async ({ request, params }) => {
    const denied = requireMockRole(request, WRITE_ROLES);
    if (denied) return denied;
    const projectId = String(params.project_id);
    const body = await readBody(request);
    const requestedId = typeof body.symbol_id === "string" ? body.symbol_id : null;
    const candidates = companySymbols.filter(
      (ss) =>
        ss.status === "PUBLISHED" &&
        (requestedId ? ss.symbol_id === requestedId : true),
    );
    if (requestedId && candidates.length === 0) {
      return HttpResponse.json(
        errorEnvelope("STREAM_SYMBOL_NOT_FOUND", "公司符号不存在"),
        { status: 404 },
      );
    }
    const existing = new Set(
      projectSymbols
        .filter((row) => row.project_id === projectId)
        .map((row) => row.symbol),
    );
    const created: ProjectSymbol[] = [];
    for (const ss of candidates) {
      if (existing.has(ss.symbol)) continue;
      const row: ProjectSymbol = {
        project_symbol_id: newProjectSymbolId(),
        project_id: projectId,
        source_symbol_id: ss.symbol_id,
        symbol: ss.symbol,
        name: ss.name,
        category: ss.category,
        status: "DRAFT",
        is_active: ss.is_active,
      };
      projectSymbols.push(row);
      created.push(row);
      existing.add(ss.symbol);
    }
    return HttpResponse.json(created.map(toRow), { status: 201 });
  }),

  http.put(
    "/api/v1/projects/:project_id/stream-symbols/:project_symbol_id",
    async ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const projectId = String(params.project_id);
      const row = projectSymbols.find(
        (item) =>
          item.project_id === projectId &&
          item.project_symbol_id === String(params.project_symbol_id),
      );
      if (!row) {
        return HttpResponse.json(
          errorEnvelope("PROJECT_STREAM_SYMBOL_NOT_FOUND", "项目符号不存在"),
          { status: 404 },
        );
      }
      const body = await readBody(request);
      if (typeof body.name === "string") row.name = body.name;
      if (typeof body.category === "string") row.category = body.category;
      if (typeof body.is_active === "boolean") row.is_active = body.is_active;
      return HttpResponse.json(toRow(row));
    },
  ),

  http.delete(
    "/api/v1/projects/:project_id/stream-symbols/:project_symbol_id",
    ({ request, params }) => {
      const denied = requireMockRole(request, WRITE_ROLES);
      if (denied) return denied;
      const projectId = String(params.project_id);
      const idx = projectSymbols.findIndex(
        (item) =>
          item.project_id === projectId &&
          item.project_symbol_id === String(params.project_symbol_id),
      );
      if (idx < 0) {
        return HttpResponse.json(
          errorEnvelope("PROJECT_STREAM_SYMBOL_NOT_FOUND", "项目符号不存在"),
          { status: 404 },
        );
      }
      projectSymbols.splice(idx, 1);
      return new HttpResponse(null, { status: 204 });
    },
  ),

  projectSymbolTransitionHandler("submit", WRITE_ROLES, "DRAFT", "PENDING"),
  projectSymbolTransitionHandler("approve", REVIEW_ROLES, "PENDING", "APPROVED"),
  projectSymbolTransitionHandler("reject", REVIEW_ROLES, "PENDING", "DRAFT"),
  projectSymbolTransitionHandler("publish", WRITE_ROLES, "APPROVED", "PUBLISHED"),
];
