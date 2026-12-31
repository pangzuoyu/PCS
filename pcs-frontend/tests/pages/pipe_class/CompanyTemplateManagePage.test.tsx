/**
 * 公司级管号模板管理测试。
 *
 * 覆盖：列表加载、新建去重、编辑保存、审批发布流转、只读角色、删除、
 * 文件导入公司级模板、下载公司级标准导入模板。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { CodeFormatDesignerPage } from '../../../src/pages/pipe_class/CodeFormatDesignerPage';
import type {
  PipeCodeConfigStatus,
  PipeCodeTemplateRow,
} from '../../../src/api/pipeCodes';
import { useAuth } from '../../../src/store/auth';

const TEMPLATE_ID = '00000000-0000-4000-8000-000000000401';

function makeTemplate(over: Partial<PipeCodeTemplateRow> = {}): PipeCodeTemplateRow {
  return {
    template_id: TEMPLATE_ID,
    template_name: 'DEFAULT',
    description: null,
    format_definition_json: {
      separator: '-',
      segments: [
        { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
        { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
      ],
    },
    status: 'DRAFT',
    version: '1',
    ...over,
  };
}

let rows: PipeCodeTemplateRow[] = [];
const createBodies: unknown[] = [];
const updateBodies: Array<{ id: string; body: unknown }> = [];
const actions: Array<{ id: string; action: string }> = [];
const importCalls: Array<{ name: string; filename: string }> = [];
let templateDownloadCalls = 0;
let nextId = 1;

function transition(current: PipeCodeConfigStatus, action: string): PipeCodeConfigStatus {
  if (action === 'submit' && current === 'DRAFT') return 'PENDING';
  if (action === 'approve' && current === 'PENDING') return 'APPROVED';
  if (action === 'publish' && current === 'APPROVED') return 'PUBLISHED';
  if (action === 'obsolete' && current !== 'OBSOLETE') return 'OBSOLETE';
  return current;
}

const server = setupServer(
  http.get('/api/v1/pipe-code-templates', () => HttpResponse.json(rows)),
  http.post('/api/v1/pipe-code-templates', async ({ request }) => {
    const body = (await request.json()) as {
      template_name: string;
      format_definition_json: PipeCodeTemplateRow['format_definition_json'];
    };
    createBodies.push(body);
    const created = makeTemplate({
      template_id: `00000000-0000-4000-8000-00000000050${nextId++}`,
      template_name: body.template_name,
      format_definition_json: body.format_definition_json,
    });
    rows = [...rows, created];
    return HttpResponse.json(created, { status: 201 });
  }),
  http.put(
    '/api/v1/pipe-code-templates/:template_id',
    async ({ request, params }) => {
      const body = (await request.json()) as {
        format_definition_json?: PipeCodeTemplateRow['format_definition_json'];
      };
      const id = String(params.template_id);
      updateBodies.push({ id, body });
      rows = rows.map((row) =>
        row.template_id === id
          ? { ...row, format_definition_json: body.format_definition_json ?? row.format_definition_json }
          : row,
      );
      return HttpResponse.json(rows.find((row) => row.template_id === id));
    },
  ),
  http.delete('/api/v1/pipe-code-templates/:template_id', ({ params }) => {
    const id = String(params.template_id);
    rows = rows.filter((row) => row.template_id !== id);
    return new HttpResponse(null, { status: 204 });
  }),
  http.post('/api/v1/pipe-code-templates/import', async ({ request }) => {
    const form = await request.formData();
    const name = String(form.get('template_name') ?? 'LINE_NUMBERING');
    const file = form.get('file');
    const filename =
      file && typeof file === 'object' && 'name' in file ? String(file.name) : 'unknown.doc';
    importCalls.push({ name, filename });
    const created = makeTemplate({
      template_id: `00000000-0000-4000-8000-00000000060${nextId++}`,
      template_name: name,
      format_definition_json: {
        separator: '-',
        segments: [
          { key: 'pipe_size', type: 'free_text', position: 1, length: 2 },
          { key: 'P', type: 'stream_symbol', position: 2, length: 5 },
          { key: 'material', type: 'free_text', position: 3, length: 3 },
          { key: 'unit_class', type: 'constant', position: 4, length: 1, value: '0' },
          { key: 'unit_serial', type: 'free_text', position: 5, length: 2 },
          { key: 'pipe_serial', type: 'auto_increment', position: 6, length: 3 },
          { key: 'tracing', type: 'constant', position: 7, length: 1, value: 'H' },
        ],
      },
    });
    rows = [...rows, created];
    return HttpResponse.json(
      {
        source_filename: filename,
        template_id: created.template_id,
        template_name: created.template_name,
        status: created.status,
        segment_count: 7,
        warnings: ['公司内尚无有效介质代码，stream_symbol 段保留占位 key'],
      },
      { status: 201 },
    );
  }),
  http.get('/api/v1/pipe-code-templates/import-template', () => {
    templateDownloadCalls += 1;
    return new HttpResponse(new Uint8Array([0x50, 0x4b, 0x03, 0x04]), {
      headers: {
        'Content-Type':
          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      },
    });
  }),
  http.post(
    '/api/v1/pipe-code-templates/:template_id/:action',
    ({ params }) => {
      const id = String(params.template_id);
      const action = String(params.action);
      actions.push({ id, action });
      rows = rows.map((row) =>
        row.template_id === id
          ? { ...row, status: transition(row.status, action) }
          : row,
      );
      return HttpResponse.json(rows.find((row) => row.template_id === id));
    },
  ),
);

function renderPage() {
  return render(<CodeFormatDesignerPage scope="company" />);
}

describe('CodeFormatDesignerPage — 公司级模板管理', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    server.resetHandlers();
    useAuth.setState({ role: 'PROCESS_CONTROLLER', accessToken: 'test-token' });
    rows = [makeTemplate()];
    createBodies.length = 0;
    updateBodies.length = 0;
    actions.length = 0;
    importCalls.length = 0;
    templateDownloadCalls = 0;
    nextId = 1;
  });

  it('加载公司模板：有导入与下载入口', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-preview').textContent).toBe('P-001');
    });
    expect(screen.getByText('公司级模板')).toBeTruthy();
    expect(document.body.textContent).toContain('DEFAULT');
    expect(screen.getByTestId('code-format-import')).toBeTruthy();
    expect(screen.getByTestId('code-format-template-download')).toBeTruthy();
    expect(screen.getByTestId('code-format-validation-ok')).toBeTruthy();
  });

  it('下载公司级标准导入模板', async () => {
    const createObjectURL = vi.fn(() => 'blob:mock');
    const revokeObjectURL = vi.fn();
    const originalCreate = URL.createObjectURL;
    const originalRevoke = URL.revokeObjectURL;
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = revokeObjectURL;
    try {
      renderPage();
      await waitFor(() => {
        expect(screen.getByTestId('code-format-template-download')).toBeTruthy();
      });
      fireEvent.click(screen.getByTestId('code-format-template-download'));
      await waitFor(() => {
        expect(templateDownloadCalls).toBe(1);
        expect(createObjectURL).toHaveBeenCalled();
      });
    } finally {
      URL.createObjectURL = originalCreate;
      URL.revokeObjectURL = originalRevoke;
    }
  });

  it('导入公司级模板：提交模板名与文件，选中新模板并展示告警', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-import')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-import'));
    expect(screen.getByTestId('code-format-import-template-download')).toBeTruthy();
    fireEvent.change(screen.getByTestId('code-format-import-name'), {
      target: { value: 'COMPANY_LINE' },
    });
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(input).not.toBeNull();
    const file = new File(['doc'], 'LINE.doc', { type: 'application/msword' });
    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByTestId('code-format-import-confirm'));

    await waitFor(() => {
      expect(importCalls).toHaveLength(1);
      expect(importCalls[0].name).toBe('COMPANY_LINE');
      expect(importCalls[0].filename).toBeTruthy();
      expect(screen.getByTestId('code-format-import-result').textContent).toContain(
        '已导入公司模板 COMPANY_LINE',
      );
      expect(screen.getByTestId('code-format-import-result').textContent).toContain('7 段');
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('格式编辑：COMPANY_LINE');
    });
  });

  it('新建公司模板：名称重复拦截，成功后 POST 模板字段', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-config-create')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-config-create'));
    const nameInput = screen.getByTestId('code-format-create-name');
    fireEvent.change(nameInput, { target: { value: 'DEFAULT' } });
    expect(
      (screen.getByTestId('code-format-create-submit') as HTMLButtonElement).disabled,
    ).toBe(true);
    expect(screen.getByTestId('code-format-create-name-error').textContent).toContain(
      '已存在公司模板 DEFAULT',
    );

    fireEvent.change(nameInput, { target: { value: 'COMPANY_STD' } });
    fireEvent.click(screen.getByTestId('code-format-create-submit'));
    await waitFor(() => {
      expect(createBodies).toEqual([
        {
          template_name: 'COMPANY_STD',
          format_definition_json: {
            separator: '-',
            segments: [
              { key: 'stream_symbol', type: 'stream_symbol', position: 1, length: 3 },
              { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
            ],
          },
          version: '1',
        },
      ]);
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('格式编辑：COMPANY_STD');
    });
  });

  it('编辑公司模板并保存', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    fireEvent.change(screen.getByTestId('code-format-separator'), {
      target: { value: '/' },
    });
    fireEvent.click(screen.getByTestId('code-format-save'));
    await waitFor(() => {
      expect(updateBodies).toEqual([
        {
          id: TEMPLATE_ID,
          body: {
            format_definition_json: {
              separator: '/',
              segments: [
                { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
                { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
              ],
            },
          },
        },
      ]);
    });
  });

  it('状态流转：提交 → 批准 → 发布（按角色展示按钮）', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-submit')).toBeTruthy();
    });
    expect(screen.queryByTestId('code-format-reject')).toBeNull();
    fireEvent.click(screen.getByTestId('code-format-submit'));
    await waitFor(() => {
      expect(actions).toEqual([{ id: TEMPLATE_ID, action: 'submit' }]);
    });

    useAuth.setState({ role: 'REVIEWER' });
    await waitFor(() => {
      expect(screen.getByTestId('code-format-approve')).toBeTruthy();
    });
    expect(screen.queryByTestId('code-format-reject')).toBeNull();
    fireEvent.click(screen.getByTestId('code-format-approve'));
    await waitFor(() => {
      expect(actions).toHaveLength(2);
    });

    // PROCESS_CONTROLLER 不是发布角色；切到 APPROVER 后才显示发布。
    useAuth.setState({ role: 'PROCESS_CONTROLLER' });
    await waitFor(() => {
      expect(screen.queryByTestId('code-format-publish')).toBeNull();
    });
    useAuth.setState({ role: 'APPROVER' });
    await waitFor(() => {
      expect(screen.getByTestId('code-format-publish')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-publish'));
    await waitFor(() => {
      expect(actions).toEqual([
        { id: TEMPLATE_ID, action: 'submit' },
        { id: TEMPLATE_ID, action: 'approve' },
        { id: TEMPLATE_ID, action: 'publish' },
      ]);
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('已发布');
    });
  });

  it('DESIGNER 只读：无新建/保存/流转入口', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    expect(screen.queryByTestId('code-format-config-create')).toBeNull();
    expect(screen.queryByTestId('code-format-save')).toBeNull();
    expect(screen.queryByTestId('code-format-submit')).toBeNull();
    expect(screen.queryByTestId('code-format-delete')).toBeNull();
    expect((screen.getByTestId('code-format-separator') as HTMLInputElement).disabled).toBe(true);
  });

  it('DRAFT 模板可删除', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-delete')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-delete'));
    await waitFor(() => {
      expect(document.querySelector('.ant-popconfirm-buttons .ant-btn-primary')).toBeTruthy();
    });
    fireEvent.click(
      document.querySelector('.ant-popconfirm-buttons .ant-btn-primary') as HTMLButtonElement,
    );
    await waitFor(() => {
      expect(document.body.textContent).toContain('暂无公司级管号模板');
    });
  });
});
