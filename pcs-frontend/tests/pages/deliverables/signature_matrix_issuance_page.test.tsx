/**
 * **签发链**矩阵绑定的前端守卫（批 2 · Task 2b · 人裁 2026-12-18 §②③④）。
 *
 * ## 这组测试钉住的失败模式
 *
 * | # | 失败模式 | 期望 |
 * |---|---|---|
 * | RF-1 | 页面**不拉**签发绑定 ⇒ 用户看不到「本项目这个类型该谁签」 | 拉 `GET /projects/{id}/issuance-matrix-bindings` 并渲染 |
 * | RF-2 | 绑定请求体**不含目的维度** ⇒ 签发链退化成「一交付物一张矩阵」 | 请求体 = `{doc_type, version_purpose, matrix_id}` |
 * | RF-3 | 「版本目的」是**自由文本** ⇒ 用户能填内部审查类目（后端 422）| 下拉（combobox），选项集 = **11 值** |
 * | RF-4 | 解绑打到**批准链**那个路径 ⇒ 签发链的绑定**删不掉** | DELETE `/issuance-matrix-bindings/{doc_type}/{purpose}` |
 *
 * ⚠️ 与**批准链**（项目 × 模块）**刻意分开** —— 两组端点、两张表、两个概念
 * ⇒ ⇒ ⇒ 测试也分开钉（混在一起 ⇒ 两边互相污染 ⇒ 测不出来）。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import type { components } from '../../../src/types/api';

type SignatureMatrix = components['schemas']['SignatureMatrixResponse'];
type IssuanceMatrixBinding = components['schemas']['IssuanceMatrixBindingOut'];

let mockProjectId: string | null = 'p-1';

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: mockProjectId,
    projects: [],
    workspaceId: 'w-1',
    workspaces: [],
    loading: false,
    error: null,
    selectProject: () => {},
    selectWorkspace: () => {},
  }),
}));

import { SignatureMatrixPage } from '../../../src/pages/deliverables/SignatureMatrixPage';
import { MATRIX_VERSION_PURPOSES } from '../../../src/api/signatureMatrices';
import { useAuth } from '../../../src/store/auth';

const MATRICES: SignatureMatrix[] = [
  {
    matrix_id: 'm-ifd',
    matrix_name: '计算书 IFD 3 级矩阵',
    module: '*',
    doc_type: 'CALCULATION_BOOK',
    version_purpose: 'ISSUED_FOR_DESIGN',
    status: 'ACTIVE',
    steps: [
      { step_order: 1, sign_role: 'CHECKER', required: true, can_self_check: false, can_skip: false },
      { step_order: 2, sign_role: 'APPROVER', required: true, can_self_check: false, can_skip: false },
    ],
    created_at: '2026-10-26T00:00:00Z',
    updated_at: '2026-10-26T00:00:00Z',
  },
];

const BINDINGS: IssuanceMatrixBinding[] = [
  {
    doc_type: 'CALCULATION_BOOK',
    version_purpose: 'ISSUED_FOR_DESIGN',
    matrix_id: 'm-ifd',
    matrix_name: '计算书 IFD 3 级矩阵',
    status: 'ACTIVE',
    steps: MATRICES[0].steps,
  },
];

let postBody: unknown = null;
let deletePath: string | null = null;

const server = setupServer(
  http.get('/api/v1/signature-matrices', () =>
    HttpResponse.json({ items: MATRICES, total: MATRICES.length }),
  ),
  http.get('/api/v1/projects/:project_id/issuance-matrix-bindings', () =>
    HttpResponse.json(BINDINGS),
  ),
  http.post('/api/v1/projects/:project_id/issuance-matrix-bindings', async ({ request }) => {
    postBody = await request.json();
    return HttpResponse.json({
      project_id: 'p-1',
      doc_type: 'CALCULATION_BOOK',
      version_purpose: 'ISSUED_FOR_DESIGN',
      matrix_id: 'm-ifd',
      matrix_name: '计算书 IFD 3 级矩阵',
    });
  }),
  http.delete(
    '/api/v1/projects/:project_id/issuance-matrix-bindings/:doc_type/:version_purpose',
    ({ params }) => {
      deletePath = `${String(params['doc_type'])}:${String(params['version_purpose'])}`;
      return HttpResponse.json({
        project_id: 'p-1',
        doc_type: params['doc_type'],
        version_purpose: params['version_purpose'],
        unbound: true,
      });
    },
  ),
);

function section(): HTMLElement {
  return screen.getByTestId('issuance-matrix-section');
}

/** 打开「签发绑定」页签并等待签发区渲染（TODO-333：批准链/签发链拆成两个页签）。 */
async function openIssuanceTab() {
  render(<SignatureMatrixPage />);
  fireEvent.click(screen.getByRole('tab', { name: /签发绑定/ }));
  await waitFor(() => expect(section()).toBeTruthy());
  return userEvent.setup();
}

describe('SignatureMatrixPage —— 签发链绑定（交付物类型 × 目的）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    mockProjectId = 'p-1';
    postBody = null;
    deletePath = null;
    useAuth.getState().setSession({
      access_token: 'test-token',
      refresh_token: 'r',
      username: 'u',
      role: 'SYSTEM_ADMIN',
      user_id: 'u',
    });
  });

  it('RF-1：渲染签发链绑定行（类型 · 目的 · 谁该签几步）', async () => {
    await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );
    expect(within(section()).getByText('1.CHECKER → 2.APPROVER')).toBeTruthy();
    // ⚠️ 「ISSUED_FOR_DESIGN」出现两次（表里的目的列 + 表单里的当前值）
    expect(within(section()).getAllByText('ISSUED_FOR_DESIGN').length).toBeGreaterThan(0);
  });

  it('RF-2：绑定请求体带**目的维度**（不只是一张矩阵）', async () => {
    const user = await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );

    // ⚠️ 矩阵下拉按 (类型 × 目的) 过滤 ⇒ 初始值 CALCULATION_BOOK +
    //    ISSUED_FOR_DESIGN ⇒ 只列出 m-ifd ⇒ 直接选它。
    // ⚠️ antd 的两字按钮 / 表单标签在中文之间**插空格** ⇒ ⇒ ⇒ 按顺序取第二个
    //    combobox（版本目的 · 矩阵）而不是按名字取（名字匹配不到）。
    const combos = within(section()).getAllByRole('combobox');
    await user.click(combos[combos.length - 1]);
    await user.click(
      await screen.findByText('计算书 IFD 3 级矩阵（CALCULATION_BOOK · ISSUED_FOR_DESIGN）'),
    );
    await user.click(within(section()).getByRole('button', { name: /绑\s*定/ }));

    await waitFor(() => expect(postBody).not.toBeNull());
    expect(postBody).toEqual({
      doc_type: 'CALCULATION_BOOK',
      version_purpose: 'ISSUED_FOR_DESIGN',
      matrix_id: 'm-ifd',
    });
  });

  it('RF-3：「版本目的」是**下拉**（combobox）而不是自由文本', async () => {
    await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );
    expect(within(section()).getByRole('combobox', { name: /版本目的/ })).toBeTruthy();
    // ⚠️ **矩阵侧允许集 = 11 值**（内部审查 2 值不属于签署 · 人裁 §③）
    expect(MATRIX_VERSION_PURPOSES).toHaveLength(11);
    expect(MATRIX_VERSION_PURPOSES).not.toContain('INTER_DISCIPLINE_CHECK');
    expect(MATRIX_VERSION_PURPOSES).not.toContain('INTERNAL_REVIEW');
    expect(MATRIX_VERSION_PURPOSES).toContain('ISSUED_FOR_DESIGN');
  });

  it('RF-4：解绑打到**签发链**那个路径', async () => {
    const user = await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );

    await user.click(within(section()).getByRole('button', { name: /解\s*绑/ }));
    await user.click(await screen.findByRole('button', { name: /^(OK|确\s*定)$/ }));

    await waitFor(() => expect(deletePath).toBe('CALCULATION_BOOK:ISSUED_FOR_DESIGN'));
  });


  it('绑定 API 失败时显示后端错误消息', async () => {
    server.use(
      http.post('/api/v1/projects/:project_id/issuance-matrix-bindings', () =>
        HttpResponse.json(
          {
            code: 'DELIVERABLE_MATRIX_PURPOSE_MISMATCH',
            message: '矩阵目的不一致',
            detail: null,
            trace_id: 't-1',
          },
          { status: 409 },
        ),
      ),
    );
    const user = await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );
    const combos = within(section()).getAllByRole('combobox');
    await user.click(combos[combos.length - 1]);
    await user.click(
      await screen.findByText('计算书 IFD 3 级矩阵（CALCULATION_BOOK · ISSUED_FOR_DESIGN）'),
    );
    await user.click(within(section()).getByRole('button', { name: /绑\s*定/ }));
    await waitFor(() =>
      expect(screen.getByTestId('signature-matrix-error').textContent).toContain(
        '矩阵目的不一致',
      ),
    );
  });

  it('解绑 API 失败时显示后端错误消息', async () => {
    server.use(
      http.delete(
        '/api/v1/projects/:project_id/issuance-matrix-bindings/:doc_type/:version_purpose',
        () =>
          HttpResponse.json(
            {
              code: 'PROJECT_ROLE_FORBIDDEN',
              message: '无权限解绑',
              detail: null,
              trace_id: 't-2',
            },
            { status: 403 },
          ),
      ),
    );
    const user = await openIssuanceTab();
    await waitFor(() =>
      expect(within(section()).getByText('计算书 IFD 3 级矩阵')).toBeTruthy(),
    );
    await user.click(within(section()).getByRole('button', { name: /解\s*绑/ }));
    await user.click(await screen.findByRole('button', { name: /^(OK|确\s*定)$/ }));
    await waitFor(() =>
      expect(screen.getByTestId('signature-matrix-error').textContent).toContain(
        '无权限解绑',
      ),
    );
  });

  it('缺少项目作用域时绑定额外不发请求并提示', async () => {
    mockProjectId = null;
    const user = await openIssuanceTab();
    await waitFor(() => expect(within(section()).getAllByRole('combobox').length).toBeGreaterThanOrEqual(2));
    const combos = within(section()).getAllByRole('combobox');
    await user.click(combos[combos.length - 1]);
    await user.click(
      await screen.findByText('计算书 IFD 3 级矩阵（CALCULATION_BOOK · ISSUED_FOR_DESIGN）'),
    );
    await user.click(within(section()).getByRole('button', { name: /绑\s*定/ }));
    await waitFor(() =>
      expect(screen.getByTestId('signature-matrix-error').textContent).toContain(
        '没有可用的项目作用域，无法绑定',
      ),
    );
    expect(postBody).toBeNull();
  });
});
