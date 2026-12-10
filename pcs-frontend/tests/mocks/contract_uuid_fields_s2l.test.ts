/**
 * 契约声明 `format: uuid` 的字段 —— **批末审计补漏**（批 S2l · TODO-276）。
 *
 * ## 为什么要有这个文件
 *
 * 批 S2l 把两个 ajv 实例都注册了 `uuid` 格式 ⇒ ⇒ ⇒ 契约里所有 uuid 声明
 * **第一次真的被执行** ⇒ ⇒ ⇒ 于是立刻显形出两处**此前隐形**的违约：
 *
 * | 端点 | 违约字段 | 契约 |
 * |---|---|---|
 * | `GET /api/v1/config/assets` | `asset_id: 'a-formula-001'` | `AssetResponse.asset_id` = `format: uuid` |
 * | `PATCH /api/v1/projects/{project_id}/status` | `project_id: 'p-mock'` | `ProjectOut.project_id` = `format: uuid` |
 *
 * ⚠️ **为什么这两处此前没被抓住**：`GET /api/v1/config/assets` 的 mock 响应体
 * **从来没被 ajv 校验过**（只有「路径在契约里」+「category 枚举」两条断言）⇒ ⇒ ⇒
 * 违约对棘轮**隐形** ⇒ ⇒ ⇒ 而 `PATCH …/status` 的响应体**同样没有校验**
 * ⇒ ⇒ ⇒ **两条都是「有契约可漂移却没校验」的欠账**（TODO-193 那一类的漏网）。
 *
 * ⇒ ⇒ ⇒ 本文件**走真 MSW + 真 HTTP** ⇒ ⇒ ⇒ 校验的是 **mock 真的返回什么**，
 * 而不是「seed 声明了什么」⇒ ⇒ ⇒ 源码改坏了，这里就红。
 */
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { setupServer } from 'msw/node';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import Ajv, { type AnySchema } from 'ajv';

import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';

const server = setupServer(...handlers, ...devOnlyMockHandlers);

const openapiPath = resolve(__dirname, '../../openapi.snapshot.json');
const openapi = JSON.parse(readFileSync(openapiPath, 'utf8'));

const ajv = new Ajv({ strict: false, allErrors: true });
// ⚠️ **零新依赖**：不装 `ajv-formats` ⇒ 自己注册 `uuid` 格式。
ajv.addFormat(
  'uuid',
  /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/,
);

function resolveRef(root: unknown, ref: string): unknown {
  return ref
    .replace('#/', '')
    .split('/')
    .reduce((acc: any, p) => (acc == null ? acc : acc[p]), root as any);
}

function inlineRefs(node: any, root: any, seen = new Set<string>()): any {
  if (Array.isArray(node)) return node.map((n) => inlineRefs(n, root, seen));
  if (!node || typeof node !== 'object') return node;
  if (node.$ref && typeof node.$ref === 'string') {
    if (seen.has(node.$ref)) return {};
    const next = new Set(seen);
    next.add(node.$ref);
    return inlineRefs(resolveRef(root, node.$ref), root, next);
  }
  const out: any = {};
  for (const [k, v] of Object.entries(node)) out[k] = inlineRefs(v, root, seen);
  return out;
}

/** 取某端点某状态码的 JSON schema（已解 $ref）。 */
function schemaFor(path: string, method: string, statusCode = '200'): unknown {
  const op = (openapi.paths as any)[path]?.[method];
  if (!op) throw new Error(`契约里没有 ${method.toUpperCase()} ${path}`);
  const schemaJson = op.responses?.[statusCode]?.content?.['application/json']?.schema;
  if (!schemaJson) throw new Error(`${method.toUpperCase()} ${path} 的 ${statusCode} 没有 schema`);
  return schemaJson.$ref
    ? inlineRefs(resolveRef(openapi, schemaJson.$ref), openapi)
    : inlineRefs(schemaJson, openapi);
}

/** 校验一条**真实 mock 响应体** ⇒ ⇒ 形状不符就抛（错误信息带字段路径）。 */
function expectContract(path: string, method: string, data: unknown): void {
  const validate = ajv.compile(schemaFor(path, method) as AnySchema);
  const ok = validate(data);
  expect(ok, `${method.toUpperCase()} ${path} 形状不符: ${JSON.stringify(validate.errors)}`).toBe(true);
}

const AUTH = { Authorization: 'Bearer test-token' };

describe('契约 uuid 字段 —— 批末审计补漏（批 S2l · TODO-276）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());

  it('⚠️ GET /api/v1/config/assets ⇒ AssetResponse[]（asset_id 必须是 uuid）', async () => {
    const resp = await fetch('/api/v1/config/assets', { headers: AUTH });
    expect(resp.status).toBe(200);
    const body = await resp.json();
    expectContract('/api/v1/config/assets', 'get', body);
  });

  it('⚠️ PATCH /api/v1/projects/{project_id}/status ⇒ ProjectOut（project_id 必须是 uuid）', async () => {
    const resp = await fetch('/api/v1/projects/00000000-0000-0000-0000-000000000001/status', {
      method: 'PATCH',
      headers: { ...AUTH, 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'ACTIVE' }),
    });
    expect(resp.status).toBe(200);
    const body = await resp.json();
    expectContract('/api/v1/projects/{project_id}/status', 'patch', body);
  });
});
