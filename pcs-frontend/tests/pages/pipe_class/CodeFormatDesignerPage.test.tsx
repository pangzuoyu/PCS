/**
 * CodeFormatDesignerPage 测试（项目级管道代码格式配置）。
 *
 * 覆盖：加载与预览、实时校验、编辑保存、新建、5 态流转、角色只读。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { CodeFormatDesignerPage } from '../../../src/pages/pipe_class/CodeFormatDesignerPage';
import type {
  PipeCodeConfigStatus,
  ProjectPipeCodeConfigRow,
} from '../../../src/api/pipeCodes';
import type { ProjectStreamSymbolRow } from '../../../src/api/streamSymbols';
import { useAuth } from '../../../src/store/auth';

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const CONFIG_ID = '00000000-0000-4000-8000-000000002051';

const symbols: ProjectStreamSymbolRow[] = [
  {
    symbol: 'P',
    name: '工艺物流',
    category: 'PROCESS',
    project_symbol_id: null,
    source_symbol_id: null,
    source: 'COMPANY',
    status: 'INHERITED',
    is_active: true,
  },
  {
    symbol: 'CW',
    name: '循环冷却水',
    category: 'UTILITY',
    project_symbol_id: '00000000-0000-4000-8000-000000002001',
    source_symbol_id: null,
    source: 'PROJECT',
    status: 'DRAFT',
    is_active: true,
  },
];

function makeConfig(
  over: Partial<ProjectPipeCodeConfigRow> = {},
): ProjectPipeCodeConfigRow {
  return {
    config_id: CONFIG_ID,
    project_id: PROJECT_ID,
    source_template_id: null,
    config_name: 'DEFAULT',
    format_definition_json: {
      separator: '-',
      segments: [
        { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
        { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
      ],
    },
    snapshot_json: null,
    status: 'DRAFT',
    ...over,
  };
}

let rows: ProjectPipeCodeConfigRow[] = [];
let listStatus = 200;
const updateBodies: Array<{ id: string; body: unknown }> = [];
const createBodies: unknown[] = [];
const actions: Array<{ id: string; action: string }> = [];
let nextId = 1;
let importCalls = 0;
let templateCalls = 0;
const importedConfigId = '00000000-0000-4000-8000-000000003099';

function transition(current: PipeCodeConfigStatus, action: string): PipeCodeConfigStatus {
  if (action === 'submit' && current === 'DRAFT') return 'PENDING';
  if (action === 'approve' && current === 'PENDING') return 'APPROVED';
  if (action === 'reject' && current === 'PENDING') return 'DRAFT';
  if (action === 'publish' && current === 'APPROVED') return 'PUBLISHED';
  if (action === 'obsolete' && current !== 'OBSOLETE') return 'OBSOLETE';
  return current;
}

const server = setupServer(
  http.get('/api/v1/projects/:project_id/stream-symbols', () => HttpResponse.json(symbols)),
  http.get('/api/v1/projects/:project_id/pipe-code-configs', () => {
    if (listStatus !== 200) {
      return HttpResponse.json(
        { code: 'HTTP_500', message: 'boom', detail: null, trace_id: 't-1' },
        { status: listStatus },
      );
    }
    return HttpResponse.json(rows);
  }),
  http.get('/api/v1/projects/:project_id/pipe-code-configs/import-template', () => {
    templateCalls += 1;
    return new HttpResponse(new Blob(['PK'], { type: 'application/octet-stream' }), {
      headers: { 'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
    });
  }),
  http.post('/api/v1/projects/:project_id/pipe-code-configs/import', async ({ request }) => {
    importCalls += 1;
    const form = await request.formData();
    expect(form.get('file')).toBeTruthy();
    const configName = String(form.get('config_name') ?? 'LINE_NUMBERING');
    const created = makeConfig({
      config_id: importedConfigId,
      config_name: configName,
      format_definition_json: {
        separator: '-',
        segments: [
          { key: 'P', type: 'stream_symbol', position: 1, length: 5 },
          { key: 'material', type: 'free_text', position: 2, length: 3 },
          { key: 'seq', type: 'auto_increment', position: 3, length: 3 },
        ],
      },
    });
    rows = [...rows, created];
    return HttpResponse.json({
      source_filename: 'spec.doc',
      config_id: importedConfigId,
      config_name: configName,
      status: 'DRAFT',
      segment_count: 3,
      warnings: ['已按参考规格生成 7 段管道编号格式，可在设计器中继续调整'],
    });
  }),
  http.post('/api/v1/projects/:project_id/pipe-code-configs', async ({ request }) => {
    const body = (await request.json()) as {
      config_name: string;
      format_definition_json: ProjectPipeCodeConfigRow['format_definition_json'];
    };
    createBodies.push(body);
    const created: ProjectPipeCodeConfigRow = makeConfig({
      config_id: `00000000-0000-4000-8000-00000000300${nextId++}`,
      config_name: body.config_name,
      format_definition_json: body.format_definition_json,
    });
    rows = [...rows, created];
    return HttpResponse.json(created, { status: 201 });
  }),
  http.put('/api/v1/projects/:project_id/pipe-code-configs/:config_id', async ({ request, params }) => {
    const body = (await request.json()) as {
      format_definition_json: ProjectPipeCodeConfigRow['format_definition_json'];
    };
    const id = String(params.config_id);
    updateBodies.push({ id, body });
    rows = rows.map((row) =>
      row.config_id === id
        ? { ...row, format_definition_json: body.format_definition_json }
        : row,
    );
    return HttpResponse.json(rows.find((row) => row.config_id === id));
  }),
  http.post(
    '/api/v1/projects/:project_id/pipe-code-configs/:config_id/:action',
    ({ params }) => {
      const id = String(params.config_id);
      const action = String(params.action);
      actions.push({ id, action });
      rows = rows.map((row) =>
        row.config_id === id
          ? { ...row, status: transition(row.status, action) }
          : row,
      );
      return HttpResponse.json(rows.find((row) => row.config_id === id));
    },
  ),
);

function renderPage() {
  return render(<CodeFormatDesignerPage projectId={PROJECT_ID} />);
}

describe('CodeFormatDesignerPage — 项目级配置', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    server.resetHandlers();
    useAuth.setState({ role: 'PROCESS_CONTROLLER', accessToken: 'test-token' });
    rows = [makeConfig()];
    listStatus = 200;
    updateBodies.length = 0;
    createBodies.length = 0;
    actions.length = 0;
    nextId = 1;
    importCalls = 0;
    templateCalls = 0;
  });

  it('加载项目配置并渲染段与实时预览', async () => {
    renderPage();
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="code-format-segment-row"]').length).toBe(2);
    });
    expect(document.body.textContent).toContain('DEFAULT');
    expect(document.body.textContent).toContain('草稿');
    expect(screen.getByTestId('code-format-preview').textContent).toBe('P-001');
    expect(screen.getByTestId('code-format-validation-ok')).toBeTruthy();
    expect(document.body.textContent).toContain('可用符号：P、CW');
  });

  it('修改分隔符 → 预览更新；删除段 → FMT 校验拦截保存', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    fireEvent.change(screen.getByTestId('code-format-separator'), {
      target: { value: '/' },
    });
    expect(screen.getByTestId('code-format-preview').textContent).toBe('P/001');

    const delButtons = document.querySelectorAll('[data-testid="code-format-segment-delete"]');
    fireEvent.click(delButtons[1]);
    await waitFor(() => {
      expect(screen.getByTestId('code-format-issue').textContent).toContain('FMT-V01');
    });
    const save = screen.getByTestId('code-format-save') as HTMLButtonElement;
    expect(save.disabled).toBe(true);
  });

  it('编辑并保存：提交归一化后的 format_definition_json', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    fireEvent.change(screen.getByTestId('code-format-separator'), {
      target: { value: '/' },
    });
    const lengthInputs = document.querySelectorAll('[data-testid="code-format-segment-length"]');
    fireEvent.change(lengthInputs[1], { target: { value: '4' } });
    fireEvent.click(screen.getByTestId('code-format-save'));

    await waitFor(() => {
      expect(updateBodies).toEqual([
        {
          id: CONFIG_ID,
          body: {
            format_definition_json: {
              separator: '/',
              segments: [
                { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
                { key: 'seq', type: 'auto_increment', position: 2, length: 4 },
              ],
            },
          },
        },
      ]);
    });
    await waitFor(() => {
      expect(screen.getByTestId('code-format-preview').textContent).toBe('P/0001');
    });
  });

  it('新建配置：配置名重复拦截，成功创建后选中新配置', async () => {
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
      '项目内已存在配置名 DEFAULT',
    );

    fireEvent.change(nameInput, { target: { value: 'CUSTOM' } });
    fireEvent.click(screen.getByTestId('code-format-create-submit'));
    await waitFor(() => {
      expect(createBodies).toEqual([
        {
          config_name: 'CUSTOM',
          format_definition_json: {
            separator: '-',
            segments: [
              { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
              { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
            ],
          },
        },
      ]);
    });
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="code-format-config-row"]').length).toBe(2);
    });
    expect(document.body.textContent).toContain('格式编辑：CUSTOM');
  });

  it('5 态流转：提交 → 批准 → 发布（按角色展示按钮）', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-submit')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-submit'));
    await waitFor(() => {
      expect(screen.queryByTestId('code-format-submit')).toBeNull();
    });
    expect(actions).toEqual([{ id: CONFIG_ID, action: 'submit' }]);

    useAuth.setState({ role: 'REVIEWER' });
    await waitFor(() => {
      expect(screen.getByTestId('code-format-approve')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-approve'));
    await waitFor(() => {
      expect(actions).toEqual([
        { id: CONFIG_ID, action: 'submit' },
        { id: CONFIG_ID, action: 'approve' },
      ]);
    });

    useAuth.setState({ role: 'PROCESS_CONTROLLER' });
    await waitFor(() => {
      expect(screen.getByTestId('code-format-publish')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-publish'));
    await waitFor(() => {
      expect(document.body.textContent).toContain('已发布');
    });
  });

  it('只读角色：无新建/导入/保存/流转入口，输入禁用', async () => {
    useAuth.setState({ role: 'REVIEWER', accessToken: 'test-token' });
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    expect(screen.queryByTestId('code-format-config-create')).toBeNull();
    expect(screen.queryByTestId('code-format-import')).toBeNull();
    expect(screen.queryByTestId('code-format-template-download')).toBeNull();
    expect(screen.queryByTestId('code-format-save')).toBeNull();
    expect(screen.queryByTestId('code-format-submit')).toBeNull();
    expect(screen.queryByTestId('code-format-delete')).toBeNull();
    expect((screen.getByTestId('code-format-separator') as HTMLInputElement).disabled).toBe(true);
  });

  it('DESIGNER 只读：无新建 / 导入 / 保存 / 流转入口，输入禁用', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-separator')).toBeTruthy();
    });
    expect(screen.queryByTestId('code-format-config-create')).toBeNull();
    expect(screen.queryByTestId('code-format-import')).toBeNull();
    expect(screen.queryByTestId('code-format-template-download')).toBeNull();
    expect(screen.queryByTestId('code-format-save')).toBeNull();
    expect(screen.queryByTestId('code-format-submit')).toBeNull();
    expect(screen.queryByTestId('code-format-delete')).toBeNull();
    expect((screen.getByTestId('code-format-separator') as HTMLInputElement).disabled).toBe(true);
  });

  it('导入管道编号规格：提交文件名/配置名，选中新配置并展示告警', async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-import')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('code-format-import'));
    fireEvent.change(screen.getByTestId('code-format-import-name'), {
      target: { value: 'PPG_LINE' },
    });
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(input).not.toBeNull();
    const file = new File(['doc'], 'LINE.doc', { type: 'application/msword' });
    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByTestId('code-format-import-confirm'));

    await waitFor(() => {
      expect(importCalls).toBe(1);
      expect(screen.getByTestId('code-format-import-result').textContent).toContain('PPG_LINE');
      expect(screen.getByTestId('code-format-import-result').textContent).toContain('7 段');
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('PPG_LINE');
      expect(document.querySelectorAll('[data-testid="code-format-segment-row"]').length).toBe(3);
    });
  });

  it('下载管道编号标准模板', async () => {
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
        expect(templateCalls).toBe(1);
        expect(createObjectURL).toHaveBeenCalled();
      });
    } finally {
      URL.createObjectURL = originalCreate;
      URL.revokeObjectURL = originalRevoke;
    }
  });

  it('已发布配置只读：可另存为新草稿继续编辑', async () => {
    rows = [makeConfig({ status: 'PUBLISHED' })];
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-save-as-copy')).toBeTruthy();
    });
    expect((screen.getByTestId('code-format-save') as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId('code-format-separator') as HTMLInputElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId('code-format-save-as-copy'));
    await waitFor(() => {
      expect(createBodies).toEqual([
        {
          config_name: 'DEFAULT_COPY',
          format_definition_json: {
            separator: '-',
            segments: [
              { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
              { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
            ],
          },
        },
      ]);
    });
    await waitFor(() => {
      expect(document.body.textContent).toContain('DEFAULT_COPY');
      expect(screen.getByTestId('code-format-save')).toBeTruthy();
    });
  });

  it('加载失败展示错误且不静默', async () => {
    listStatus = 500;
    renderPage();
    await waitFor(() => {
      expect(screen.getByTestId('code-format-load-error').textContent).toContain('HTTP_500');
    });
  });
});
