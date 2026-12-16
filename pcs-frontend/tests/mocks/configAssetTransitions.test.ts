/**
 * MSW mock —— 配置资产**流转四端点**（裁决实施批 F · TODO-312）。
 *
 * ## 为什么要有这个文件
 *
 * 批 F 交付了「提交 / 审批 / 发布 / 下架」的**前端入口**
 * （`src/api/configAssets.ts` + `AssetListPage`）⇒ ⇒ ⇒ 但 mock 通道
 * **没有**这 4 个端点 ⇒ ⇒ ⇒ dev 里点「提交」**404**
 * （2026-12-16 浏览器回归实测：`POST /api/v1/config/assets/…0014/submit → 404`）
 * ⇒ ⇒ ⇒ 批末闸门「网络无 404」直接红。
 *
 * ⇒ ⇒ ⇒ 这里**走真 MSW + 真 HTTP**（不是直接调函数）⇒ ⇒ ⇒ 断的是
 * 「mock 真的返回什么」⇒ ⇒ ⇒ 源码改坏了 / handler 没注册 ⇒ 这里就红。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { setupServer } from 'msw/node';

import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { resetConfigAssetMocks } from '../../src/mocks/configAssets';
import { ASSET_PROJ, ASSET_STD, ASSET_TMPL } from '../../src/mocks/seed/ids';

const server = setupServer(...handlers, ...devOnlyMockHandlers);

const AUTH = { Authorization: 'Bearer test-token' };

/** 发起一次流转（默认带 token）。 */
function flow(assetId: string, action: string, auth = true): Promise<Response> {
  return fetch(`/api/v1/config/assets/${assetId}/${action}`, {
    method: 'POST',
    headers: auth ? AUTH : {},
  });
}

describe('配置资产流转 mock（批 F · TODO-312）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => resetConfigAssetMocks());

  it('四个端点都注册了（缺一个 ⇒ dev 里点它就是 404）', () => {
    const paths = new Set(
      handlers.map((h) => (h as { info?: { path?: string } }).info?.path),
    );
    for (const p of [
      '/api/v1/config/assets/:asset_id/submit',
      '/api/v1/config/assets/:asset_id/approve',
      '/api/v1/config/assets/:asset_id/publish',
      '/api/v1/config/assets/:asset_id/obsolete',
    ]) {
      expect(paths.has(p), `missing handler for ${p}`).toBe(true);
    }
  });

  it('缺 Bearer ⇒ 401（会话结束 ⇒ 前端跳登录页）', async () => {
    const resp = await flow(ASSET_PROJ, 'submit', false);
    expect(resp.status).toBe(401);
    expect((await resp.json()).code).toBe('HTTP_401');
  });

  it('资产不存在 ⇒ 404（信封与后端同形：code=HTTP_404）', async () => {
    const resp = await flow('00000000-0000-0000-0000-00000000ffff', 'submit');
    expect(resp.status).toBe(404);
    expect((await resp.json()).code).toBe('HTTP_404');
  });

  it('非法转移 ⇒ 409（后端 InvalidTransitionError ⇒ HTTP_409）', async () => {
    // ASSET_PROJ 是 DRAFT ⇒ 只能 submit / obsolete ⇒ publish 非法
    const resp = await flow(ASSET_PROJ, 'publish');
    expect(resp.status).toBe(409);
    expect((await resp.json()).code).toBe('HTTP_409');
  });

  it('合法转移 ⇒ 200 + 新状态，且 GET 列表读到**同一份**状态', async () => {
    const resp = await flow(ASSET_PROJ, 'submit');
    expect(resp.status).toBe(200);
    const body = await resp.json();
    expect(body.asset_id).toBe(ASSET_PROJ);
    expect(body.status).toBe('PENDING');

    // ⚠️ **同一份内存态** ⇒ 「流转后回到列表页看到新状态」在 mock 通道成立
    const list = await (
      await fetch('/api/v1/config/assets', { headers: AUTH })
    ).json();
    const row = list.find((a: { asset_id: string }) => a.asset_id === ASSET_PROJ);
    expect(row.status).toBe('PENDING');
  });

  it('approve / publish / obsolete 各走各的合法入口', async () => {
    // ASSET_TMPL 是 PENDING ⇒ approve → APPROVED
    const approved = await (await flow(ASSET_TMPL, 'approve')).json();
    expect(approved.status).toBe('APPROVED');
    // APPROVED ⇒ publish → PUBLISHED
    const published = await (await flow(ASSET_TMPL, 'publish')).json();
    expect(published.status).toBe('PUBLISHED');
    // PUBLISHED ⇒ obsolete → OBSOLETE
    const obsoleted = await (await flow(ASSET_TMPL, 'obsolete')).json();
    expect(obsoleted.status).toBe('OBSOLETE');
    // OBSOLETE 再 obsolete ⇒ 非法
    expect((await flow(ASSET_TMPL, 'obsolete')).status).toBe(409);
  });

  it('obsolete 允许 DRAFT / APPROVED / PUBLISHED 直接出局（照抄后端 TRANSITIONS）', async () => {
    // ASSET_PROJ 是 DRAFT ⇒ 后端允许直接 obsolete
    const resp = await flow(ASSET_PROJ, 'obsolete');
    expect(resp.status).toBe(200);
    expect((await resp.json()).status).toBe('OBSOLETE');
    // ASSET_STD 是 OBSOLETE ⇒ 再 obsolete 非法
    expect((await flow(ASSET_STD, 'obsolete')).status).toBe(409);
  });
});
