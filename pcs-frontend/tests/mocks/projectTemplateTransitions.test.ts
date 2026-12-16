/**
 * MSW mock —— 项目模板**治理**面的状态流转（裁决实施批 F · TODO-314）。
 *
 * ## 为什么要有这个文件
 *
 * 批 F 交付了模板治理页 ⇒ ⇒ ⇒ mock 通道必须有这组端点，且**行为要与后端一致**
 * ⇒ ⇒ ⇒ 「mock 比真后端更严」也是缺陷（2026-12-16 评审 LOW-MED 发现）：
 * 原先 mock 的 `obsolete` **只允许 PUBLISHED → OBSOLETE**
 * ⇒ ⇒ ⇒ 而后端镜像 `ConfigStateMachine.TRANSITIONS`
 * ⇒ ⇒ ⇒ **DRAFT / APPROVED / PUBLISHED 都可直接出局**
 * ⇒ ⇒ ⇒ 「DRAFT→作废」入口一开，dev 会 409 而生产成功 ⇒ ⇒ ⇒ **两个 mock 互相打架**。
 *
 * ⇒ ⇒ ⇒ 这里**走真 MSW + 真 HTTP** ⇒ ⇒ ⇒ 断的是「mock 真的返回什么」。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { setupServer } from 'msw/node';

import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { resetProjectTemplateMocks } from '../../src/mocks/projectTemplates';

const server = setupServer(...handlers, ...devOnlyMockHandlers);

/**
 * ⚠️ **token 里带用户名**（`TODO-325`）：mock 从 token 认 actor ⇒ ⇒ ⇒
 * `mock-jwt-token:dan` ⇒ SYSTEM_ADMIN（后端治理端点也只对 SYSTEM_ADMIN 开）。
 */
const AUTH = { Authorization: 'Bearer mock-jwt-token:dan' };
/** DESIGNER（alice）⇒ 角色不够 ⇒ 403。 */
const DESIGNER_AUTH = { Authorization: 'Bearer mock-jwt-token:alice' };

/** 治理 mock 里的 5 个 template_id（顺序 = `seedGovernanceTemplates` 的顺序）。 */
const DRAFT = '00000000-0000-0000-0000-00000000d001';
const PENDING = '00000000-0000-0000-0000-00000000d002';
const APPROVED = '00000000-0000-0000-0000-00000000d003';
const PUBLISHED = '00000000-0000-0000-0000-00000000d004';

/** 发起一次流转（默认带 token）。 */
function flow(templateId: string, action: string, auth = true): Promise<Response> {
  return fetch(`/api/v1/project-templates/${templateId}/${action}`, {
    method: 'POST',
    headers: auth ? AUTH : {},
  });
}

describe('项目模板治理 mock（批 F · TODO-314）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => resetProjectTemplateMocks());

  it('缺 Bearer ⇒ 401（code=**MISSING_BEARER**，与后端 `current_actor` 同形）', async () => {
    const resp = await flow(DRAFT, 'submit', false);
    expect(resp.status).toBe(401);
    expect((await resp.json()).code).toBe('MISSING_BEARER');
  });

  it('⚠️ **角色不够 ⇒ 403**（`ROLE_FORBIDDEN`）—— mock 与后端 `require_roles` 同口径', async () => {
    // ⚠️ `TODO-325`：治理端点在后端是 **SYSTEM_ADMIN 专属**
    // ⇒ ⇒ ⇒ mock 若只认「有没有 Bearer」⇒ ⇒ ⇒ DESIGNER 在 dev 里也看得见整张治理表
    // ⇒ ⇒ ⇒ 「替身比被测物更宽容」⇒ ⇒ ⇒ dev 与生产表现不一致。
    for (const path of [
      '/api/v1/admin/project-templates',
      `/api/v1/project-templates/${DRAFT}/submit`,
    ]) {
      const resp = await fetch(path, {
        method: path.includes('admin') ? 'GET' : 'POST',
        headers: DESIGNER_AUTH,
      });
      expect(resp.status, `${path} 对 DESIGNER 应 403`).toBe(403);
      const body = await resp.json();
      expect(body.code).toBe('ROLE_FORBIDDEN');
      // ⇒ ⇒ ⇒ 信封仍是四件套（后端全局 handler 的形状）
      expect(Object.keys(body).sort()).toEqual(['code', 'detail', 'message', 'trace_id']);
    }
  });

  it('错误信封是**完整的 PCS 信封**（code/message/detail/trace_id 四件套）', async () => {
    // ⇒ ⇒ ⇒ 后端全局 handler 恒渲染 `ErrorResponse{code,message,detail,trace_id}`
    // ⇒ ⇒ ⇒ mock 少字段 ⇒ 形状分叉 ⇒ 前端靠状态码兜底**看不出来**
    const body = await (await flow('00000000-0000-0000-0000-00000000ffff', 'submit')).json();
    expect(Object.keys(body).sort()).toEqual(['code', 'detail', 'message', 'trace_id']);
    expect(body.code).toBe('TEMPLATE_NOT_FOUND');
  });

  it('非法转移 ⇒ 409（code=TEMPLATE_BAD_TRANSITION · 文案用**大写**枚举值）', async () => {
    const resp = await flow(PUBLISHED, 'publish');
    expect(resp.status).toBe(409);
    const body = await resp.json();
    expect(body.code).toBe('TEMPLATE_BAD_TRANSITION');
    expect(body.message).toBe('PUBLISHED → PUBLISH 不允许');
  });

  it('**obsolete 允许 DRAFT / APPROVED / PUBLISHED** 直接出局（照抄后端 TRANSITIONS）', async () => {
    // ⚠️ 原先只允许 PUBLISHED ⇒ ⇒ ⇒ mock 比真后端**更严**（评审发现）
    for (const id of [DRAFT, APPROVED, PUBLISHED]) {
      const resp = await flow(id, 'obsolete');
      expect(resp.status, `${id} 应可直接下架`).toBe(200);
      expect((await resp.json()).status).toBe('OBSOLETE');
    }
  });

  it('DRAFT → PENDING → APPROVED → PUBLISHED 全链走得通', async () => {
    expect((await (await flow(DRAFT, 'submit')).json()).status).toBe('PENDING');
    expect((await (await flow(PENDING, 'approve')).json()).status).toBe('APPROVED');
    expect((await (await flow(APPROVED, 'publish')).json()).status).toBe('PUBLISHED');
  });

  it('治理列表端点返回**全 5 态**（治理页要看得见全部状态）', async () => {
    const list = await (
      await fetch('/api/v1/admin/project-templates', { headers: AUTH })
    ).json();
    expect(list.map((t: { status: string }) => t.status).sort()).toEqual([
      'APPROVED',
      'DRAFT',
      'OBSOLETE',
      'PENDING',
      'PUBLISHED',
    ]);
  });
});
