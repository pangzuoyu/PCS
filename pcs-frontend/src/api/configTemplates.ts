/**
 * 模板文件（.dotx/.xltx）API —— TemplateFilePage 数据源。
 *
 * `GET /api/v1/config/templates` 列表；`POST /api/v1/config/templates/upload`
 * multipart 上传（自动解析占位符、同模板追加版本）。
 */
import { api } from './client';

export interface ConfigTemplateVersion {
  version: string;
  uploaded_by: string;
  uploaded_at: string;
  size_bytes: number;
}

export interface ConfigTemplateItem {
  template_id: string;
  name: string;
  ext: 'dotx' | 'xltx';
  size_bytes: number;
  placeholders: string[];
  known_fields: string[];
  versions: ConfigTemplateVersion[];
}

export const configTemplatesApi = {
  list: (): Promise<ConfigTemplateItem[]> =>
    api.get<ConfigTemplateItem[]>('/config/templates').then((r) => r.data),

  upload: (file: File): Promise<ConfigTemplateItem> => {
    const form = new FormData();
    form.append('file', file, file.name);
    form.append('file_name', file.name);
    return api
      .post<ConfigTemplateItem>('/config/templates/upload', form)
      .then((r) => r.data);
  },
};
