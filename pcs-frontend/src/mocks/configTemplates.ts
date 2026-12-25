/**
 * MSW mock —— 模板文件管理（TemplateFilePage · dev-only）。
 *
 * 形状照后端 `GET /api/v1/config/templates` 与 `POST /api/v1/config/templates/upload`。
 * 上传按文件名分组：同名再次上传追加版本；占位符从文本内容中解析 `{{xxx}}`。
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from './auth';
import { ASSET_TMPL } from './seed/ids';
import type {
  ConfigTemplateItem,
  ConfigTemplateVersion,
} from '../api/configTemplates';

const EDIT_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;
const KNOWN_FIELDS = ['doc_no', 'project_name', 'project_no', 'report_name', 'rev'];

let templates: ConfigTemplateItem[] = [
  {
    template_id: ASSET_TMPL,
    name: '工艺数据表模板.dotx',
    ext: 'dotx',
    size_bytes: 24_576,
    placeholders: ['{{project_no}}', '{{project_name}}', '{{doc_no}}'],
    known_fields: KNOWN_FIELDS,
    versions: [
      {
        version: 'v1',
        uploaded_by: 'system',
        uploaded_at: '2026-09-01T09:00:00Z',
        size_bytes: 24_576,
      },
    ],
  },
];

function parsePlaceholders(text: string): string[] {
  const out: string[] = [];
  const seen = new Set<string>();
  for (const m of text.matchAll(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g)) {
    const token = `{{${m[1]}}}`;
    if (!seen.has(token)) {
      seen.add(token);
      out.push(token);
    }
  }
  return out;
}

export const configTemplateMockHandlers = [
  http.get('/api/v1/config/templates', ({ request }) => {
    const denied = requireMockRole(request, EDIT_ROLES);
    if (denied) return denied;
    return HttpResponse.json(templates);
  }),
  http.post('/api/v1/config/templates/upload', async ({ request }) => {
    const denied = requireMockRole(request, EDIT_ROLES);
    if (denied) return denied;
    const form = await request.formData().catch(() => null);
    const file = form?.get('file');
    if (!(file instanceof File)) {
      return HttpResponse.json(
        errorEnvelope('HTTP_422', '缺少模板文件'),
        { status: 422 },
      );
    }
    const fileName =
      (typeof form?.get('file_name') === 'string' && String(form.get('file_name'))) ||
      (file instanceof File ? file.name : '');
    const ext = fileName.split('.').pop()?.toLowerCase() ?? '';
    if (ext !== 'dotx' && ext !== 'xltx') {
      return HttpResponse.json(
        errorEnvelope('TEMPLATE_INVALID_EXTENSION', '仅支持 .dotx / .xltx 模板文件'),
        { status: 422 },
      );
    }
    const text = await file.text().catch(() => '');
    const placeholders = parsePlaceholders(text);
    const existing = templates.find((t) => t.name === fileName);
    const nextVersion = existing ? existing.versions.length + 1 : 1;
    const version: ConfigTemplateVersion = {
      version: `v${nextVersion}`,
      uploaded_by: 'mock-user',
      uploaded_at: new Date().toISOString(),
      size_bytes: file.size,
    };
    if (existing) {
      const updated: ConfigTemplateItem = {
        ...existing,
        ext: ext as 'dotx' | 'xltx',
        size_bytes: file.size,
        placeholders,
        versions: [version, ...existing.versions],
      };
      templates = templates.map((t) =>
        t.template_id === existing.template_id ? updated : t,
      );
      return HttpResponse.json(updated, { status: 201 });
    }
    const created: ConfigTemplateItem = {
      template_id:
        typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
          ? `00000000-0000-4000-8000-${crypto.randomUUID().slice(-12)}`
          : `00000000-0000-4000-8000-${Date.now().toString(16).padStart(12, '0')}`,
      name: fileName,
      ext: ext as 'dotx' | 'xltx',
      size_bytes: file.size,
      placeholders,
      known_fields: KNOWN_FIELDS,
      versions: [version],
    };
    templates = [...templates, created];
    return HttpResponse.json(created, { status: 201 });
  }),
];
