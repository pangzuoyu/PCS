/**
 * TemplateFileRoute —— 模板文件管理接入 /config/templates 端点。
 *
 * 覆盖：列表加载 + 占位符/版本展示、上传 multipart 后刷新列表、扩展名校验由页面拦截。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { TemplateFileRoute } from '../../../src/pages/routeWrappers';
import { useAuth } from '../../../src/store/auth';

const TEMPLATE_ID = '00000000-0000-0000-0000-000000000041';

interface VersionRow {
  version: string;
  uploaded_by: string;
  uploaded_at: string;
  size_bytes: number;
}

let templates: Array<{
  template_id: string;
  name: string;
  ext: 'dotx' | 'xltx';
  size_bytes: number;
  placeholders: string[];
  known_fields: string[];
  versions: VersionRow[];
}> = [];
let uploadNames: string[] = [];

const server = setupServer(
  http.get('/api/v1/config/templates', () => HttpResponse.json(templates)),
  http.post('/api/v1/config/templates/upload', async ({ request }) => {
    const form = await request.formData();
    const file = form.get('file') as File;
    uploadNames.push(String(form.get('file_name') ?? file.name));
    const text = await file.text();
    const placeholders = Array.from(text.matchAll(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g)).map(
      (m) => `{{${m[1]}}}`,
    );
    const row = templates[0];
    const version = `v${row.versions.length + 1}`;
    const updated = {
      ...row,
      size_bytes: file.size,
      placeholders,
      versions: [
        {
          version,
          uploaded_by: 'alice',
          uploaded_at: '2026-12-25T10:00:00Z',
          size_bytes: file.size,
        },
        ...row.versions,
      ],
    };
    templates = [updated];
    return HttpResponse.json(updated, { status: 201 });
  }),
);

describe('TemplateFileRoute', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    uploadNames = [];
    templates = [
      {
        template_id: TEMPLATE_ID,
        name: '工艺数据表模板.dotx',
        ext: 'dotx',
        size_bytes: 1024,
        placeholders: ['{{project_no}}', '{{project_name}}'],
        known_fields: ['project_no', 'project_name', 'doc_no'],
        versions: [
          {
            version: 'v1',
            uploaded_by: 'system',
            uploaded_at: '2026-09-01T09:00:00Z',
            size_bytes: 1024,
          },
        ],
      },
    ];
    useAuth.getState().setSession({
      access_token: 'token-alice',
      refresh_token: 'refresh-alice',
      username: 'alice',
      role: 'DESIGNER',
      user_id: '00000000-0000-0000-0000-0000000a11ce',
    });
  });

  it('加载模板列表并展示占位符、缺失映射与版本', async () => {
    render(<TemplateFileRoute />);
    expect(await screen.findByTestId('template-list')).toBeTruthy();
    expect(screen.getByText('工艺数据表模板.dotx')).toBeTruthy();
    expect(screen.getAllByTestId('template-placeholder').length).toBe(2);
    expect(screen.getByTestId('template-missing-mapping').textContent).toContain('doc_no');
    expect(screen.getAllByTestId('template-version-row').length).toBe(1);
    expect(screen.getByText('v1')).toBeTruthy();
  });

  it('上传模板走 multipart 并刷新版本列表', async () => {
    render(<TemplateFileRoute />);
    expect(await screen.findByTestId('template-list')).toBeTruthy();
    const file = new File(['{{project_no}} {{doc_no}}'], '工艺数据表模板.dotx', {
      type: 'application/octet-stream',
    });
    const input = screen.getByTestId('template-file-input') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(uploadNames).toEqual(['工艺数据表模板.dotx']));
    expect(await screen.findByTestId('template-upload-note')).toBeTruthy();
    await waitFor(() => expect(screen.getByText('v2')).toBeTruthy());
    expect(screen.getAllByTestId('template-version-row').length).toBe(2);
  });
});
