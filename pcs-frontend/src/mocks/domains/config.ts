/**
 * MSW mock —— **配置域**（dev-only）。
 *
 * 资产 / 管道等级 / 物性·许用应力·毒性爆炸 / 管道一览表 / 工作区 / 清单。
 */
import { http, HttpResponse } from "msw";

import { seedAllowableStress, seedMaterials, seedToxicityClasses } from "../seed/common";
import { requireMockRole } from "../auth";
import { configAssetRows } from "../configAssets";
import { seedPipeClasses } from "../seed/pipe-classes";
import { seedPipeLineRows } from "../seed/pipe-line";
import { seedChecklist, seedWorkspaces } from "../seed/workspaces";
import { isAuthed, type ChecklistCompleteness } from "../fixtures";

/**
 * `GET /api/v1/config/assets` 的**允许角色**（照后端
 * `app/api/v1/config.py::list_assets` 的 `require_roles`）。
 */
const ASSET_READ_ROLES = ["DESIGNER", "PROCESS_CONTROLLER", "SYSTEM_ADMIN"] as const;

export const configHandlers = [
  // `GET /api/v1/config/assets` 的 mock（2026-10-19，TODO-040 补齐）。
  // 此前这个 handler **被删过**：那时契约里没有 get，返回它就是替缺陷遮着
  // （dev 有数据、真后端 404，而 404 会被监控记成故障）。
  // 现在端点已存在 —— mock 按契约形状返，顺序是「先端点、后 mock」。
  http.get("/api/v1/config/assets", ({ request }) => {
    // ⚠️ **角色守卫**（照后端 `app/api/v1/config.py::list_assets`）：
    //    `DESIGNER` / `PROCESS_CONTROLLER` / `SYSTEM_ADMIN` ⇒ 角色不够 ⇒ 403。
    const denied = requireMockRole(request, ASSET_READ_ROLES);
    if (denied) return denied;
    const category = new URL(request.url).searchParams.get("category");
    // ⚠️ **读的是「可变行」而不是 seed**（批 F · TODO-312 的 mock 侧）——
    //    流转端点（`src/mocks/configAssets.ts`）改的就是这份行 ⇒ ⇒ ⇒
    //    「提交后回到列表页看到新状态」在 mock 通道里也成立。
    const all = configAssetRows();
    const rows = category
      ? all.filter((a) => a.category === category)
      : all;
    return HttpResponse.json(rows);
  }),

  // === 管道等级 ===
  http.get("/api/v1/pipe-classes", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedPipeClasses);
  }),

  // === 物性 / 许用应力 / 毒性爆炸 ===
  //
  // ⚠️ **P10-C · T1（TODO-160）**：这三个 handler 现在**照抄契约的必填参数**
  // 与**返回形状**。
  //
  // ⚠️ **为什么 mock 必须和契约一样严**（「替身比被测物更宽容」）：
  // 此前这三个 handler **无视**参数、永远返整表 ⇒ ⇒ 前端漏传参数
  // （真后端会 **422**）在 mock 通道里**完全看不出来** ⇒ ⇒ 那正是
  // TODO-160 能在 mock 通道里一路绿灯的原因。
  // ⇒ ⇒ mock 现在：**缺参数 ⇒ 422**（与后端同一形状）· 命中不到 ⇒ 404。
  http.get("/api/v1/common/materials/search", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const keyword = (new URL(request.url).searchParams.get('keyword') ?? '').trim();
    if (!keyword) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_KEYWORD",
          message: "keyword 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端 `CommonService.search_material` 走 `chemicals.search_chemical`
    // ⇒ **单命中**（最多 1 条）⇒ mock 也只返**第一条**命中。
    const kw = keyword.toLowerCase();
    const hit = seedMaterials.find(
      (m) =>
        m.name.toLowerCase().includes(kw) ||
        (m.formula ?? '').toLowerCase().includes(kw) ||
        m.cas.toLowerCase().includes(kw),
    );
    return HttpResponse.json(hit ? [hit] : []);
  }),
  http.get("/api/v1/common/allowable-stress", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const params = new URL(request.url).searchParams;
    const material = (params.get('material') ?? '').trim();
    const tempRaw = params.get('temp_c');
    const tempC = tempRaw === null ? NaN : Number(tempRaw);
    if (!material || Number.isNaN(tempC)) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_MATERIAL",
          message: "material 与 temp_c 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端返的是**单条**（节点间还会线性插值）⇒ mock 照抄那份语义。
    const rows = seedAllowableStress.filter((s) => s.material === material);
    const exact = rows.find((s) => s.temp_c === tempC);
    if (exact) return HttpResponse.json(exact);
    const below = rows.filter((s) => s.temp_c < tempC).sort((a, b) => b.temp_c - a.temp_c)[0];
    const above = rows.filter((s) => s.temp_c > tempC).sort((a, b) => a.temp_c - b.temp_c)[0];
    if (!below || !above) {
      return HttpResponse.json(
        {
          code: "COMMON_MATERIAL_NOT_FOUND",
          message: `材料 ${material} / ${tempC}°C 不在 ASME B31.3 Table A-1`,
          detail: null,
          trace_id: "",
        },
        { status: 404 },
      );
    }
    const ratio = (tempC - below.temp_c) / (above.temp_c - below.temp_c);
    return HttpResponse.json({
      material,
      temp_c: tempC,
      stress_mpa: Number((below.stress_mpa + ratio * (above.stress_mpa - below.stress_mpa)).toFixed(3)),
      interpolated: true,
      source: 'ASME_B31.3_TABLE_A1',
    });
  }),
  http.get("/api/v1/common/safety", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const cas = (new URL(request.url).searchParams.get('cas') ?? '').trim();
    if (!cas) {
      return HttpResponse.json(
        {
          code: "COMMON_MISSING_CAS",
          message: "cas 必填",
          detail: null,
          trace_id: "",
        },
        { status: 422 },
      );
    }
    // ⚠️ 后端返的是**单条**（`_SAFETY_DATA` 的一次命中）⇒ mock 同形。
    const hit = seedToxicityClasses.find((c) => c.cas === cas);
    if (!hit) {
      return HttpResponse.json(
        {
          code: "COMMON_MATERIAL_NOT_FOUND",
          message: `CAS ${cas} 未命中`,
          detail: null,
          trace_id: "",
        },
        { status: 404 },
      );
    }
    return HttpResponse.json(hit);
  }),

  // === 管道一览表 ===
  http.get("/api/v1/projects/:project_id/pipe-line-list", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedPipeLineRows);
  }),

  // === 工作区 / 清单 ===
  http.get("/api/v1/workspaces", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedWorkspaces);
  }),
  http.get("/api/v1/workspaces/accessible", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedWorkspaces);
  }),
  // ⚠️ **单条工作区**（批 A3 · T1-a）—— 项目自带的 FORMAL 工作区**不在**
  //    `GET /workspaces` 的结果里（它属于项目，不属于当前用户）⇒ ⇒ ⇒ 前端
  //    只能按 id 取它的名字/类型 ⇒ ⇒ ⇒ mock 必须有这个端点。
  http.get("/api/v1/workspaces/:workspace_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    const row = seedWorkspaces.find((w) => w.workspace_id === params.workspace_id);
    if (!row) {
      return HttpResponse.json(
        { code: "WORKSPACE_NOT_FOUND", message: `Workspace not found: ${params.workspace_id}` },
        { status: 404 },
      );
    }
    return HttpResponse.json(row);
  }),
  http.get("/api/v1/checklist/projects/:project_id", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(seedChecklist.filter((c) => c.project_id === params.project_id));
  }),
  http.get("/api/v1/checklist/projects/:project_id/completeness", ({ request, params }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    // ⚠️ 2026-10-18 契约修正：这里原本返 {total, completed, percent}，
    // 契约的 ChecklistCompleteness 是 required_* 七字段 + completeness_pct。
    // 字段名全对不上 ⇒ 真实后端下这个页面永远读不到数（undefined → 0%）。
    // ⚠️ 2026-10-18 契约修正：这里原本返 {total, completed, percent}，
    // 契约的 ChecklistCompleteness 是 required_* 三桶 + completeness_pct，
    // 字段名全对不上 ⇒ 真后端下这个页面永远读不到数（undefined → 0%）。
    //
    // 判定规则照抄 `checklist_service.py` 的 completeness()（DICT V3.1）——
    // mock 的意义就是「表现得像真端点」，规则不同就等于换了个 bug：
    //   required = input_category=='REQUIRED' 或（旧数据）required 且无 category
    //   blocked  = NOT_STARTED / IN_PROGRESS；assumed 视同通过
    //   required_total=0 → 100%（后端防除零，不是 0）
    const items = seedChecklist.filter((c) => c.project_id === params.project_id);
    const required = items.filter(
      (i) => i.input_category === "REQUIRED" || (i.required && !i.input_category),
    );
    const verified = required.filter((i) => i.status === "VERIFIED").length;
    const assumed = required.filter((i) => i.status === "ASSUMED").length;
    const blocked = required.filter(
      (i) => i.status === "NOT_STARTED" || i.status === "IN_PROGRESS",
    ).length;
    const body: ChecklistCompleteness = {
      project_id: String(params.project_id),
      total: items.length,
      required_total: required.length,
      required_verified: verified,
      required_assumed: assumed,
      required_blocked: blocked,
      completeness_pct:
        required.length > 0
          ? Math.round((100 * (verified + assumed)) / required.length * 100) / 100
          : 100,
    };
    return HttpResponse.json(body);
  }),
];
