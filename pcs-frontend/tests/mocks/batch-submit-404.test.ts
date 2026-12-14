/**
 * mock 的 **batch-submit 404 分支**必须有机器校验（评审 MINOR · M-6）。
 *
 * ## 为什么
 *
 * 人裁 2026-12-14 §5：批次里有「不存在 / 跨项目」的条目 ⇒ 后端整体 **404**，
 * **响应体仍是批次结果**。
 *
 * ⚠️ 此前契约里这个 404 **只登记了 `description`、没有 `content`** ⇒
 * ⇒ ⇒ 前端**无从校验** mock 的 404 体 ⇒ ⇒ ⇒ mock 与真后端可以**悄悄对不上**。
 * ⇒ 现在契约里 404 **有 schema** 了（后端批 · M-7）⇒ ⇒ ⇒ 这条守卫才有意义。
 *
 * ⇒ 本文件做两件事：
 * 1. 契约里的 404 **必须**有可校验的 schema（否则下面无从校验）；
 * 2. mock 的 404 分支**实际产出的体**必须通过该 schema 的 ajv 校验。
 *
 * ⚠️ 校验的是**handler 真跑出来的响应**（不是手搓的 fixture）⇒
 *    mock 分支被改坏 ⇒ 这里立刻红。
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import Ajv, { type AnySchema } from "ajv";

import { devOnlyMockHandlers, handlers } from "../../src/mocks/handlers";
import { STREAM_101 } from "../../src/mocks/seed/ids";

const openapiPath = resolve(__dirname, "../../openapi.snapshot.json");
const openapi = JSON.parse(readFileSync(openapiPath, "utf8"));

const ajv = new Ajv({ strict: false, allErrors: true });
ajv.addFormat("uuid", /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/);

function resolveRef(root: unknown, ref: string): unknown {
  return ref.replace(/^#\//, "").split("/").reduce(
    (acc: any, p) => (acc == null ? acc : acc[p]),
    root as any,
  );
}

/** 深度替换 schema 树内所有 $ref → 实际对象（解析根永远是文档根）。 */
function inlineRefs(node: unknown, docRoot: unknown = node): unknown {
  const seen = new WeakSet<object>();
  function walk(n: unknown): unknown {
    if (n == null || typeof n !== "object") return n;
    if (seen.has(n as object)) return n;
    seen.add(n as object);
    if (Array.isArray(n)) return n.map(walk);
    const obj = n as Record<string, unknown>;
    if (typeof obj.$ref === "string") return walk(resolveRef(docRoot, obj.$ref));
    const out: Record<string, unknown> = {};
    for (const k of Object.keys(obj)) out[k] = walk(obj[k]);
    return out;
  }
  return walk(node);
}

/** 契约里 batch-submit 的 404 schema（**没有就说明契约没登记** ⇒ 守卫无意义）。 */
function notFoundSchema(): AnySchema {
  const op = openapi.paths["/api/v1/streams/batch-submit"]?.post;
  expect(op, "契约里没有 POST /api/v1/streams/batch-submit").toBeDefined();
  const content = op!.responses["404"]?.content;
  expect(content, "batch-submit 的 404 **没有 content** ⇒ 契约生成器拿不到体").toBeDefined();
  const schemaJson = content!["application/json"].schema;
  return (
    schemaJson.$ref
      ? inlineRefs(resolveRef(openapi, schemaJson.$ref), openapi)
      : inlineRefs(schemaJson, openapi)
  ) as AnySchema;
}

/** 真跑一次 mock 的 handler ⇒ 拿它**实际吐出**的响应。 */
async function callBatchSubmit(streamIds: string[], dryRun = false): Promise<Response> {
  const handler = [...handlers, ...devOnlyMockHandlers].find(
    (h) => h.info.method === "POST" && h.info.path === "/api/v1/streams/batch-submit",
  );
  expect(handler, "mock 里没有注册 POST /api/v1/streams/batch-submit").toBeDefined();
  // ⚠️ msw 的路径匹配是拿 **绝对 URL** 比的 ⇒ 必须用**当前页面同源**的 origin
  //    （jsdom 下是 http://localhost:3000）⇒ 否则 `run()` 匹配不上。
  const origin = typeof location !== "undefined" ? location.origin : "http://localhost:3000";
  const request = new Request(`${origin}/api/v1/streams/batch-submit`, {
    method: "POST",
    headers: { Authorization: "Bearer mock-token", "Content-Type": "application/json" },
    body: JSON.stringify({ stream_ids: streamIds, dry_run: dryRun }),
  });
  const result = await (handler as any).run({ request, requestId: "m6-batch-404" });
  expect(result, "handler 没能匹配上这个请求").not.toBeNull();
  return result.response as Response;
}

const MISSING_ID = "00000000-0000-4000-8000-0000000000ff";

describe("mock · batch-submit 的 404 分支（TODO-298 · M-6）", () => {
  it("契约里的 404 必须有可校验的 schema", () => {
    expect(notFoundSchema()).toBeTruthy();
  });

  it("mock 的 404 响应体符合契约的 404 schema", async () => {
    const response = await callBatchSubmit([STREAM_101, MISSING_ID]);
    expect(response.status, "有「不存在」条目 ⇒ mock 必须整体 404").toBe(404);
    const body = await response.json();
    const validate = ajv.compile(notFoundSchema());
    const ok = validate(body);
    expect(ok, `形状不符: ${JSON.stringify(validate.errors)}`).toBe(true);
  });

  it("mock 的 404 体与共享构造器**逐字一致**（handler 与测试共用一个构造点）", async () => {
    // ⚠️ **故意动态 import** ⇒ 构造器还没导出时是**断言失败**，不是收集错误。
    const mod = (await import("../../src/mocks/handlers")) as Record<string, unknown>;
    const build = mod.buildBatchSubmitNotFoundResponse as
      | ((ids: string[], missing: string[], dryRun?: boolean) => unknown)
      | undefined;
    expect(
      typeof build,
      "src/mocks/handlers 没有导出 `buildBatchSubmitNotFoundResponse` ⇒ mock 分支与测试**各造一份** ⇒ ⇒ ⇒ 会悄悄对不上",
    ).toBe("function");
    const response = await callBatchSubmit([STREAM_101, MISSING_ID]);
    const body = await response.json();
    expect(body).toEqual(build!([STREAM_101, MISSING_ID], [MISSING_ID], false));
  });

  it("「不存在」的条目只在 failed 里，成功清单不含它", async () => {
    const response = await callBatchSubmit([STREAM_101, MISSING_ID]);
    const body = await response.json();
    expect(body.succeeded.map((s: { stream_id: string }) => s.stream_id)).toEqual([STREAM_101]);
    expect(body.failed).toEqual([
      {
        status: "failed",
        stream_id: MISSING_ID,
        reason: "SIM_STREAM_NOT_FOUND",
        detail: `物流 ${MISSING_ID} 不存在`,
      },
    ]);
  });
});
