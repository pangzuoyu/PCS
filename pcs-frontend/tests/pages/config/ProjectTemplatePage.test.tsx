/**
 * 项目模板**治理页**的守卫（裁决实施批 F · TODO-314）。
 *
 * ## 这组测试钉住的失败模式
 *
 * | # | 失败模式 | 期望 |
 * |---|---|---|
 * | RF-1 | 页面拉到**向导**列表（只 PUBLISHED）⇒ 治理页看不到 DRAFT/PENDING | 拉 `GET /admin/project-templates` ⇒ **5 态都在** |
 * | RF-2 | 状态**不显示** ⇒ 用户看不出模板卡在哪 | 每行一个状态徽标（`data-status` = 后端状态串） |
 * | RF-3 | 动作按钮**全都可点** ⇒ 用户点了才知道不行 | 可点动作 = **后端转移表**（DRAFT/APPROVED 各有「提交/发布 + 作废」两个） |
 * | RF-4 | 409 被吞 ⇒ 用户只看到「失败」 | 显示**分流后**的中文文案 **且重新拉列表**（状态可能已被别人改过） |
 * | RF-5 | 403 说「失败」⇒ 用户不知道自己不是管理员 | 显示「该操作需要 SYSTEM_ADMIN」 |
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { ProjectTemplatePage } from '../../../src/pages/config/ProjectTemplatePage';
import { useAuth } from '../../../src/store/auth';
import type { components } from '../../../src/types/api';

type Summary = components['schemas']['ProjectTemplateSummary'];

const ROWS: Summary[] = [
  {
    template_id: 'tpl-draft',
    name: '草稿模板',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'DRAFT',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 1,
  },
  {
    template_id: 'tpl-pending',
    name: '待审批模板',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'PENDING',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 2,
  },
  {
    template_id: 'tpl-approved',
    name: '已批准模板',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'APPROVED',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 3,
  },
  {
    template_id: 'tpl-published',
    name: '已发布模板',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'PUBLISHED',
    default_pipe_class_ids: [],
    unit_system: 'US',
    checklist_item_count: 4,
  },
  {
    template_id: 'tpl-obsolete',
    name: '已作废模板',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'OBSOLETE',
    default_pipe_class_ids: [],
    unit_system: 'SI',
    checklist_item_count: 5,
  },
];

/** 列表被拉了几次（初始 1 次 + 失败后的重拉）。 */
let listCalls = 0;
/** 「新建模板」端点被打了几次（校验失败时**不该**被打）。 */
let createCalls = 0;
/** 动作端点的返回（由用例改）。 */
let actionStatus = 200;
let actionBody: Record<string, unknown> = {
  code: 'TEMPLATE_BAD_TRANSITION',
  message: 'DRAFT → publish 不允许',
};

const server = setupServer(
  http.get('/api/v1/admin/project-templates', () => {
    listCalls += 1;
    return HttpResponse.json(ROWS);
  }),
  http.post('/api/v1/project-templates/:templateId/:action', ({ params }) => {
    if (actionStatus === 200) {
      const row = ROWS.find((r) => r.template_id === params.templateId);
      return HttpResponse.json({ ...(row ?? ROWS[0]), status: 'PUBLISHED' });
    }
    return HttpResponse.json(actionBody, { status: actionStatus });
  }),
  http.post('/api/v1/project-templates', () => {
    createCalls += 1;
    return HttpResponse.json({ ...ROWS[0], name: '新建模板' }, { status: 201 });
  }),
);

function rowOf(templateId: string): HTMLElement {
  const el = document.querySelector(`[data-template-id="${templateId}"]`);
  if (!el) throw new Error(`row not found: ${templateId}`);
  return el as HTMLElement;
}

describe('ProjectTemplatePage —— 项目模板治理页', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    listCalls = 0;
    createCalls = 0;
    actionStatus = 200;
    actionBody = { code: 'TEMPLATE_BAD_TRANSITION', message: 'DRAFT → publish 不允许' };
    useAuth.getState().setSession({
      access_token: 'test-token',
      refresh_token: 'r',
      username: 'admin',
      role: 'SYSTEM_ADMIN',
      user_id: 'u',
    });
  });

  it('RF-1/RF-2：拉全 5 态，每行一个状态徽标', async () => {
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());
    const tags = screen.getAllByTestId('template-status');
    expect(tags).toHaveLength(5);
    expect(tags.map((t) => t.getAttribute('data-status')).sort()).toEqual([
      'APPROVED',
      'DRAFT',
      'OBSOLETE',
      'PENDING',
      'PUBLISHED',
    ]);
  });

  it('RF-3：每行可点的动作 = **后端转移表**（DRAFT / APPROVED 各有「作废」）', async () => {
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    const expectOnly = (templateId: string, enabled: string[]) => {
      const row = rowOf(templateId);
      for (const a of ['submit', 'approve', 'publish', 'obsolete']) {
        const btn = within(row).getByTestId(`template-action-${a}`);
        if (enabled.includes(a)) {
          expect(btn, `${templateId} 的 ${a} 应当可点`).not.toBeDisabled();
        } else {
          expect(btn, `${templateId} 的 ${a} 应当禁用`).toBeDisabled();
        }
      }
    };

    // ⚠️ DRAFT / APPROVED **各有两个**可点动作（后端 TRANSITIONS 允许「出局」）
    expectOnly('tpl-draft', ['submit', 'obsolete']);
    expectOnly('tpl-pending', ['approve']);
    expectOnly('tpl-approved', ['publish', 'obsolete']);
    expectOnly('tpl-published', ['obsolete']);
    // 已作废 ⇒ 四个动作**全禁用**
    expectOnly('tpl-obsolete', []);
  });

  it('RF-3b：「作废」的文案**按来源态**分（草稿/已批准 = 作废 · 已发布 = 下架）', async () => {
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    expect(within(rowOf('tpl-draft')).getByTestId('template-action-obsolete').textContent).toBe(
      '作废',
    );
    expect(
      within(rowOf('tpl-approved')).getByTestId('template-action-obsolete').textContent,
    ).toBe('作废');
    expect(
      within(rowOf('tpl-published')).getByTestId('template-action-obsolete').textContent,
    ).toBe('下架');
  });

  it('RF-4：409 TEMPLATE_BAD_TRANSITION ⇒ 中文文案 + 重新拉列表', async () => {
    actionStatus = 409;
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());
    expect(listCalls).toBe(1);

    fireEvent.click(within(rowOf('tpl-draft')).getByTestId('template-action-submit'));

    await waitFor(() => expect(screen.getByTestId('template-error')).toBeTruthy());
    expect(screen.getByText('当前状态不允许该操作')).toBeTruthy();
    // ⚠️ **列表被重拉** ⇒ 状态可能已被别人改过 ⇒ 页面上的状态必须是真的
    await waitFor(() => expect(listCalls).toBe(2));
  });

  it('RF-4b：409 TEMPLATE_NO_ASSET ⇒ 同一档文案 + 重新拉列表', async () => {
    actionStatus = 409;
    actionBody = { code: 'TEMPLATE_NO_ASSET', message: '模板没有配置资产' };
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    fireEvent.click(within(rowOf('tpl-draft')).getByTestId('template-action-submit'));

    await waitFor(() => expect(screen.getByText('当前状态不允许该操作')).toBeTruthy());
    await waitFor(() => expect(listCalls).toBe(2));
  });

  it('RF-5：403 ⇒ 「该操作需要 SYSTEM_ADMIN」（不刷新列表）', async () => {
    actionStatus = 403;
    actionBody = { code: 'HTTP_403', message: '需要角色 [SYSTEM_ADMIN]' };
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    fireEvent.click(within(rowOf('tpl-draft')).getByTestId('template-action-submit'));

    await waitFor(() => expect(screen.getByText('该操作需要 SYSTEM_ADMIN')).toBeTruthy());
    expect(listCalls).toBe(1);
  });

  it('动作成功 ⇒ 用响应里的摘要**就地更新该行**（不整表重取）', async () => {
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    fireEvent.click(within(rowOf('tpl-approved')).getByTestId('template-action-publish'));

    await waitFor(() =>
      expect(rowOf('tpl-approved').getAttribute('data-status')).toBe('PUBLISHED'),
    );
    expect(listCalls).toBe(1);
  });

  it('页面提供「新建模板」入口', async () => {
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());
    expect(screen.getByTestId('template-create-btn')).toBeTruthy();
  });

  it('RF-6：新建模板**校验失败** ⇒ 不发请求、**不**冒未处理的 Promise rejection', async () => {
    // ⚠️ 2026-12-16 评审 LOW 发现：`form.validateFields()` 写在 `try` **之外**
    // ⇒ ⇒ ⇒ 校验失败时 reject **逃出** `save()`（`onOk={() => void save()}` 不接）
    // ⇒ ⇒ ⇒ 浏览器控制台出现 `Uncaught (in promise)` ⇒ ⇒ ⇒ 批末闸门红。
    // ⇒ ⇒ ⇒ 本用例同时钉住两件事：① 不发请求 ② **没有**未处理 rejection
    //    （vitest 会把未处理 rejection 直接算成**用例失败** ⇒ ⇒ ⇒ 自动兜住）。
    render(<ProjectTemplatePage />);
    await waitFor(() => expect(screen.getByText('草稿模板')).toBeTruthy());

    fireEvent.click(screen.getByTestId('template-create-btn'));
    await waitFor(() => expect(screen.getByText('新建项目模板')).toBeTruthy());

    // ⚠️ 标题出现 ≠ footer 已挂载（antd 弹窗分步渲染）⇒ 必须等「确定」按钮真的出现在 DOM 里
    // 再点，否则负载高时 querySelector 拿到 null ⇒ 偶发失败（TODO-347）。
    const okBtn = await waitFor(() => {
      const btn = document.querySelector('.ant-modal-footer .ant-btn-primary');
      expect(btn, '弹窗的「确定」按钮').toBeTruthy();
      return btn as Element;
    });

    // ⚠️ **不填模板名** ⇒ antd 校验必失败 ⇒ 不该发出创建请求
    fireEvent.click(okBtn);

    await waitFor(() => expect(screen.getByText('请填模板名称')).toBeTruthy(), {
      timeout: 5000,
    });
    expect(createCalls, '校验失败 ⇒ 不该发请求').toBe(0);
  });
});
