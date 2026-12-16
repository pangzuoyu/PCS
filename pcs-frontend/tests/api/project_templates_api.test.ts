/**
 * 项目模板治理客户端的**方法与路径**（裁决实施批 F · TODO-314）。
 *
 * ## 这组测试抓的是「路径前缀不同」这个失败模式
 *
 * - 列表在 **`/admin/project-templates`**（全 5 态 ⇒ 治理页用）
 * - 动作在 **`/project-templates/{id}/{action}`**（治理端点）
 * - 既有 `GET /project-templates` 是**向导**用的（只列 PUBLISHED）⇒ **不是**治理列表
 *
 * ⇒ 两个前缀写混 ⇒ 治理页拉到**只有 PUBLISHED** 的向导列表
 * ⇒ 用户在治理页**看不到 DRAFT / PENDING**（而这正是本页存在的理由）。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { projectTemplatesApi } from '../../src/api/projectTemplates';
import type { components } from '../../src/types/api';

type Summary = components['schemas']['ProjectTemplateSummary'];

const MOCK_TEMPLATE: Summary = {
  template_id: 'tpl-1',
  name: '乙烯项目模板',
  industry: 'CHEMICAL',
  version: '1.0.0',
  status: 'DRAFT',
  default_pipe_class_ids: [],
  unit_system: 'SI',
  checklist_item_count: 3,
};

let lastUrl = '';
let lastMethod = '';
let lastBody: unknown = null;

const server = setupServer(
  http.get('/api/v1/admin/project-templates', ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    return HttpResponse.json([MOCK_TEMPLATE]);
  }),
  http.post('/api/v1/project-templates', async ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    lastBody = await request.json();
    return HttpResponse.json({ ...MOCK_TEMPLATE, status: 'DRAFT' }, { status: 201 });
  }),
  http.post('/api/v1/project-templates/:templateId/:action', ({ request }) => {
    lastUrl = request.url;
    lastMethod = request.method;
    return HttpResponse.json({ ...MOCK_TEMPLATE, status: 'PUBLISHED' });
  }),
);

describe('projectTemplatesApi —— 方法与路径', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    lastUrl = '';
    lastMethod = '';
    lastBody = null;
  });

  it('listAll ⇒ GET /admin/project-templates（**不是** /project-templates）', async () => {
    const rows = await projectTemplatesApi.listAll();
    expect(lastMethod).toBe('GET');
    expect(lastUrl).toContain('/api/v1/admin/project-templates');
    expect(rows).toHaveLength(1);
    expect(rows[0].name).toBe('乙烯项目模板');
  });

  it('create ⇒ POST /project-templates（**不是** /admin/…）', async () => {
    const res = await projectTemplatesApi.create({
      name: '新模板',
      version: '1.0.0',
      default_config: {},
    });
    expect(lastMethod).toBe('POST');
    expect(lastUrl).toContain('/api/v1/project-templates');
    expect(lastUrl).not.toContain('/admin/');
    // ⚠️ `default_config` 在契约里**必填** ⇒ 前端必须显式传（`{}` 合法）
    expect(lastBody).toMatchObject({ name: '新模板', default_config: {} });
    expect(res.status).toBe('DRAFT');
  });

  it('transition ⇒ POST /project-templates/{id}/{action}（动作**不在** /admin/ 下）', async () => {
    const res = await projectTemplatesApi.transition('tpl-1', 'publish');
    expect(lastMethod).toBe('POST');
    expect(lastUrl).toContain('/api/v1/project-templates/tpl-1/publish');
    expect(lastUrl).not.toContain('/admin/');
    expect(res.status).toBe('PUBLISHED');
  });

  it('四个动作各有一条路径（submit / approve / publish / obsolete）', async () => {
    for (const action of ['submit', 'approve', 'publish', 'obsolete'] as const) {
      await projectTemplatesApi.transition('tpl-1', action);
      expect(lastUrl).toContain(`/api/v1/project-templates/tpl-1/${action}`);
    }
  });
});
