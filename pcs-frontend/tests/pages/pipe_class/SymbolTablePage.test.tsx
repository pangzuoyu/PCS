/**
 * SymbolTablePage（管道编号及物流代码）测试。
 *
 * 覆盖：
 * - 项目级符号与继承的公司级符号同表展示，继承行只读
 * - 角色门控：PROCESS_CONTROLLER 等管理角色可增删改 / 导入 / 继承；DESIGNER 只读
 * - 新增 / 编辑 / 删除 / 继承 调对应项目作用域端点并刷新列表
 * - 加载失败与保存失败走错误提示，不静默
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { SymbolTablePage } from '../../../src/pages/pipe_class/SymbolTablePage';
import type { ProjectStreamSymbolRow } from '../../../src/api/streamSymbols';
import { useAuth } from '../../../src/store/auth';

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const PROJECT_SYMBOL_ID = '00000000-0000-4000-8000-000000002001';

function makeProjectRow(
  over: Partial<ProjectStreamSymbolRow> = {},
): ProjectStreamSymbolRow {
  return {
    symbol: 'CW',
    name: '循环冷却水',
    category: 'UTILITY',
    project_symbol_id: PROJECT_SYMBOL_ID,
    source_symbol_id: null,
    source: 'PROJECT',
    status: 'DRAFT',
    is_active: true,
    ...over,
  };
}

const inheritedRow: ProjectStreamSymbolRow = {
  symbol: 'P',
  name: '工艺物流',
  category: 'PROCESS',
  project_symbol_id: null,
  source_symbol_id: null,
  source: 'COMPANY',
  status: 'INHERITED',
  is_active: true,
};

let rows: ProjectStreamSymbolRow[] = [];
let listStatus = 200;
let createFailure: { status: number; code: string; message: string } | null = null;
const createBodies: unknown[] = [];
const updateBodies: Array<{ id: string; body: unknown }> = [];
const deleteIds: string[] = [];
let forkCalls = 0;
let previewCalls = 0;
let importCalls = 0;
let templateCalls = 0;
const transitionCalls: Array<{ id: string; action: string }> = [];
const importResponse = {
  source_filename: 'codes.xlsx',
  created: 2,
  updated: 0,
  skipped: 0,
  items: [
    { code: 'PP', name: '工艺水', category: 'PROCESS', action: 'CREATED', reason: null },
    { code: 'CW', name: '循环水', category: 'UTILITY', action: 'CREATED', reason: null },
  ],
  warnings: ['第 3 行重复'],
};

const server = setupServer(
  http.get('/api/v1/projects/:project_id/stream-symbols', () => {
    if (listStatus !== 200) {
      return HttpResponse.json(
        { code: 'HTTP_500', message: 'boom', detail: null, trace_id: 't-1' },
        { status: listStatus },
      );
    }
    return HttpResponse.json(rows);
  }),
  http.post('/api/v1/projects/:project_id/stream-symbols', async ({ request }) => {
    const body = (await request.json()) as {
      symbol: string;
      name: string;
      category?: string | null;
    };
    createBodies.push(body);
    if (createFailure) {
      const { status, code, message } = createFailure;
      return HttpResponse.json(
        { code, message, detail: null, trace_id: 't-2' },
        { status },
      );
    }
    const created = makeProjectRow({
      project_symbol_id: '00000000-0000-4000-8000-000000002002',
      symbol: body.symbol,
      name: body.name,
      category: body.category ?? null,
    });
    rows = [...rows, created];
    return HttpResponse.json(created, { status: 201 });
  }),
  http.put(
    '/api/v1/projects/:project_id/stream-symbols/:project_symbol_id',
    async ({ request, params }) => {
      const id = String(params['project_symbol_id']);
      const body = (await request.json()) as {
        name?: string;
        category?: string;
        is_active?: boolean;
      };
      updateBodies.push({ id, body });
      rows = rows.map((r) =>
        r.project_symbol_id === id
          ? {
              ...r,
              name: body.name ?? r.name,
              category: body.category ?? r.category,
              is_active: body.is_active ?? r.is_active,
            }
          : r,
      );
      return HttpResponse.json(rows.find((r) => r.project_symbol_id === id));
    },
  ),
  http.delete(
    '/api/v1/projects/:project_id/stream-symbols/:project_symbol_id',
    ({ params }) => {
      const id = String(params['project_symbol_id']);
      deleteIds.push(id);
      rows = rows.filter((r) => r.project_symbol_id !== id);
      return new HttpResponse(null, { status: 204 });
    },
  ),
  http.get('/api/v1/projects/:project_id/stream-symbols/import-template', () => {
    templateCalls += 1;
    return new HttpResponse(new Blob(['PK'], { type: 'application/octet-stream' }), {
      headers: { 'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
    });
  }),
  http.post('/api/v1/projects/:project_id/stream-symbols/import/preview', async ({ request }) => {
    previewCalls += 1;
    const form = await request.formData();
    expect(form.get('file')).toBeTruthy();
    return HttpResponse.json(importResponse);
  }),
  http.post('/api/v1/projects/:project_id/stream-symbols/import', async ({ request }) => {
    importCalls += 1;
    const form = await request.formData();
    expect(form.get('file')).toBeTruthy();
    rows = [
      ...rows,
      makeProjectRow({
        symbol: 'PP',
        name: '工艺水',
        category: 'PROCESS',
        project_symbol_id: '00000000-0000-4000-8000-000000002010',
      }),
    ];
    return HttpResponse.json(importResponse);
  }),
  http.post(
    '/api/v1/projects/:project_id/stream-symbols/:project_symbol_id/:action',
    ({ params }) => {
      const id = String(params['project_symbol_id']);
      const action = String(params['action']);
      transitionCalls.push({ id, action });
      const nextStatus: Record<string, string> = {
        submit: 'PENDING',
        approve: 'APPROVED',
        reject: 'DRAFT',
        publish: 'PUBLISHED',
      };
      rows = rows.map((r) =>
        r.project_symbol_id === id
          ? { ...r, status: nextStatus[action] ?? r.status }
          : r,
      );
      return HttpResponse.json(rows.find((r) => r.project_symbol_id === id));
    },
  ),
  http.post('/api/v1/projects/:project_id/stream-symbols/fork', () => {
    forkCalls += 1;
    rows = [
      ...rows.filter((r) => r.symbol !== 'P'),
      {
        ...inheritedRow,
        project_symbol_id: '00000000-0000-4000-8000-000000002003',
        source_symbol_id: '00000000-0000-4000-8000-000000000101',
        source: 'PROJECT',
        status: 'DRAFT',
      },
    ];
    return HttpResponse.json(rows, { status: 201 });
  }),
);

function renderPage() {
  return render(<SymbolTablePage projectId={PROJECT_ID} />);
}

describe('SymbolTablePage — 管道编号及物流代码', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    server.resetHandlers();
    useAuth.setState({ role: 'PROCESS_CONTROLLER', accessToken: 'test-token' });
    rows = [makeProjectRow(), inheritedRow];
    listStatus = 200;
    createFailure = null;
    createBodies.length = 0;
    updateBodies.length = 0;
    deleteIds.length = 0;
    forkCalls = 0;
    previewCalls = 0;
    importCalls = 0;
    templateCalls = 0;
    transitionCalls.length = 0;
  });

  it('展示标题与项目 / 继承符号，继承行只读', async () => {
    renderPage();
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="symbol-row"]').length).toBe(2);
    });
    expect(document.body.textContent).toContain('管道编号及物流代码');
    const ruleLink = screen.getByTestId('symbol-code-format-link');
    expect(ruleLink.getAttribute('href')).toBe('/pipe-class/code-format');
    const rowEls = Array.from(
      document.querySelectorAll('[data-testid="symbol-row"]'),
    );
    const inherited = rowEls.find((el) => el.getAttribute('data-symbol') === 'P')!;
    expect(inherited.textContent).toContain('公司（继承）');
    expect(inherited.textContent).toContain('只读继承');
    expect(
      inherited.querySelector('[data-testid="symbol-edit"]'),
    ).toBeNull();
    const project = rowEls.find((el) => el.getAttribute('data-symbol') === 'CW')!;
    expect(project.querySelector('[data-testid="symbol-edit"]')).not.toBeNull();
    expect(project.querySelector('[data-testid="symbol-delete"]')).not.toBeNull();
  });

  it('只读角色：无新增 / 导入 / 继承 / 编辑 / 删除入口', async () => {
    useAuth.setState({ role: 'REVIEWER', accessToken: 'test-token' });
    renderPage();
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="symbol-row"]').length).toBe(2);
    });
    expect(screen.queryByTestId('symbol-add')).toBeNull();
    expect(screen.queryByTestId('symbol-import')).toBeNull();
    expect(screen.queryByTestId('symbol-template-download')).toBeNull();
    expect(screen.queryByTestId('symbol-fork')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-edit"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-delete"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-submit"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-copy"]')).toBeNull();
  });

  it('DESIGNER 只读：无新增 / 导入 / 继承 / 编辑 / 删除入口', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
    renderPage();
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="symbol-row"]').length).toBe(2);
    });
    expect(screen.queryByTestId('symbol-add')).toBeNull();
    expect(screen.queryByTestId('symbol-import')).toBeNull();
    expect(screen.queryByTestId('symbol-template-download')).toBeNull();
    expect(screen.queryByTestId('symbol-fork')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-edit"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-delete"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-submit"]')).toBeNull();
    expect(document.querySelector('[data-testid="symbol-copy"]')).toBeNull();
  });

  it('继承符号可复制到项目并刷新为可编辑行', async () => {
    renderPage();
    await waitFor(() => {
      expect(document.querySelector('[data-testid="symbol-copy"][data-symbol="P"]')).not.toBeNull();
    });
    fireEvent.click(
      document.querySelector('[data-testid="symbol-copy"][data-symbol="P"]')!,
    );
    await waitFor(() => {
      expect(createBodies).toEqual([
        { symbol: 'P', name: '工艺物流', category: 'PROCESS' },
      ]);
    });
  });

  it('导入介质代码：先解析预览，不落库；确认保存草稿后刷新列表', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-import')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-import'));
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(input).not.toBeNull();
    const file = new File(['xlsx'], 'codes.xlsx', {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    });
    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByTestId('symbol-import-confirm'));

    await waitFor(() => {
      expect(previewCalls).toBe(1);
      expect(importCalls).toBe(0);
      expect(screen.getByTestId('symbol-import-preview').textContent).toContain(
        '新增 2，更新 0，跳过 0',
      );
      expect(screen.getByTestId('symbol-import-preview').textContent).toContain('第 3 行重复');
    });
    expect(document.querySelector('[data-symbol="PP"]')).toBeNull();

    fireEvent.click(screen.getByTestId('symbol-import-save'));
    await waitFor(() => {
      expect(importCalls).toBe(1);
      expect(screen.getByTestId('symbol-import-result').textContent).toContain(
        '新增 2，更新 0，跳过 0',
      );
    });
    await waitFor(() => {
      expect(document.querySelector('[data-symbol="PP"]')).not.toBeNull();
    });
  });

  it('草稿介质代码提交校审，列表状态变为审批中', async () => {
    renderPage();
    await waitFor(() => {
      expect(
        document.querySelector('[data-testid="symbol-submit"][data-symbol="CW"]'),
      ).not.toBeNull();
    });
    fireEvent.click(
      document.querySelector('[data-testid="symbol-submit"][data-symbol="CW"]')!,
    );
    await waitFor(() => {
      expect(transitionCalls).toEqual([{ id: PROJECT_SYMBOL_ID, action: 'submit' }]);
    });
    await waitFor(() => {
      const row = document.querySelector('[data-symbol="CW"]');
      expect(row?.textContent).toContain('审批中');
      expect(row?.querySelector('[data-testid="symbol-edit"]')).toBeNull();
    });
  });

  it('审核角色可对审批中的介质代码通过或退回', async () => {
    useAuth.setState({ role: 'REVIEWER', accessToken: 'test-token' });
    rows = [makeProjectRow({ status: 'PENDING' }), inheritedRow];
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-approve')).toBeTruthy();
      expect(screen.getByTestId('symbol-reject')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-approve'));
    await waitFor(() => {
      expect(transitionCalls).toEqual([{ id: PROJECT_SYMBOL_ID, action: 'approve' }]);
    });
    await waitFor(() => {
      expect(document.querySelector('[data-symbol="CW"]')?.textContent).toContain(
        '已批准',
      );
    });
  });

  it('提交草稿校审：一次提交全部项目草稿', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-submit-drafts')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-submit-drafts'));
    await waitFor(() => {
      expect(transitionCalls).toEqual([
        { id: PROJECT_SYMBOL_ID, action: 'submit' },
      ]);
    });
  });

  it('下载介质代码标准模板', async () => {
    const createObjectURL = vi.fn(() => 'blob:mock');
    const revokeObjectURL = vi.fn();
    const originalCreate = URL.createObjectURL;
    const originalRevoke = URL.revokeObjectURL;
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = revokeObjectURL;
    try {
      renderPage();
      await waitFor(() => {
        expect(screen.getByTestId('symbol-template-download')).toBeTruthy();
      });
      fireEvent.click(screen.getByTestId('symbol-template-download'));
      await waitFor(() => {
        expect(templateCalls).toBe(1);
        expect(createObjectURL).toHaveBeenCalled();
      });
    } finally {
      URL.createObjectURL = originalCreate;
      URL.revokeObjectURL = originalRevoke;
    }
  });

  it('新增物流代码：提交请求体并刷新列表', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-add')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-add'));
    fireEvent.change(screen.getByTestId('symbol-form-symbol'), {
      target: { value: 'SW' },
    });
    fireEvent.change(screen.getByTestId('symbol-form-name'), {
      target: { value: '软化水' },
    });
    fireEvent.change(screen.getByTestId('symbol-form-category'), {
      target: { value: 'UTILITY' },
    });
    fireEvent.click(screen.getByTestId('symbol-modal-save'));

    await waitFor(() => {
      expect(createBodies).toEqual([
        { symbol: 'SW', name: '软化水', category: 'UTILITY' },
      ]);
    });
    await waitFor(() => {
      expect(document.querySelector('[data-symbol="SW"]')).not.toBeNull();
    });
  });

  it('编辑项目符号：符号字段只读，提交名称 / 分类 / 启停', async () => {
    renderPage();
    await waitFor(() => {
      expect(
        document.querySelector('[data-testid="symbol-edit"][data-symbol="CW"]'),
      ).not.toBeNull();
    });
    fireEvent.click(
      document.querySelector('[data-testid="symbol-edit"][data-symbol="CW"]')!,
    );
    const symbolInput = screen.getByTestId('symbol-form-symbol') as HTMLInputElement;
    expect(symbolInput.disabled).toBe(true);
    fireEvent.change(screen.getByTestId('symbol-form-name'), {
      target: { value: '循环水' },
    });
    fireEvent.click(screen.getByTestId('symbol-modal-save'));

    await waitFor(() => {
      expect(updateBodies).toEqual([
        {
          id: PROJECT_SYMBOL_ID,
          body: {
            name: '循环水',
            category: 'UTILITY',
            is_active: true,
            override: {},
          },
        },
      ]);
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('循环水');
    });
  });

  it('删除项目符号：确认后调用 DELETE 并刷新', async () => {
    renderPage();
    await waitFor(() => {
      expect(
        document.querySelector('[data-testid="symbol-delete"][data-symbol="CW"]'),
      ).not.toBeNull();
    });
    fireEvent.click(
      document.querySelector('[data-testid="symbol-delete"][data-symbol="CW"]')!,
    );
    fireEvent.click(await screen.findByTestId('symbol-delete-confirm'));

    await waitFor(() => {
      expect(deleteIds).toEqual([PROJECT_SYMBOL_ID]);
    });
    await waitFor(() => {
      expect(document.querySelector('[data-symbol="CW"]')).toBeNull();
    });
  });

  it('继承公司符号：调用 fork 并刷新为项目级行', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-fork')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-fork'));
    await waitFor(() => {
      expect(forkCalls).toBe(1);
    });
    await waitFor(() => {
      const row = document.querySelector('[data-symbol="P"]');
      expect(row?.textContent).toContain('项目');
      expect(row?.querySelector('[data-testid="symbol-edit"]')).not.toBeNull();
    });
  });

  it('加载失败显示错误提示', async () => {
    listStatus = 500;
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-load-error')).toBeTruthy();
    });
    expect(screen.getByTestId('symbol-load-error').textContent).toContain('boom');
  });

  it('新增冲突：保留弹窗并显示后端错误码', async () => {
    createFailure = {
      status: 409,
      code: 'PROJECT_STREAM_SYMBOL_DUP',
      message: '项目内已存在符号 CW',
    };
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('symbol-add')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('symbol-add'));
    fireEvent.change(screen.getByTestId('symbol-form-symbol'), {
      target: { value: 'CW' },
    });
    fireEvent.change(screen.getByTestId('symbol-form-name'), {
      target: { value: '重复' },
    });
    fireEvent.click(screen.getByTestId('symbol-modal-save'));

    await waitFor(() => {
      expect(screen.getByTestId('symbol-modal-error').textContent).toContain(
        'PROJECT_STREAM_SYMBOL_DUP',
      );
    });
  });
});
