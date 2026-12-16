/**
 * 项目模板**治理**客户端（裁决实施批 F · TODO-314）。
 *
 * ⚠️ **三个前缀别混**（这组测试钉的就是它）：
 * - `GET /admin/project-templates` —— **治理列表**（**全 5 态**）⇒ 本页的数据源
 * - `GET /project-templates` —— **向导**的「选模板」列表（**只列 PUBLISHED**）
 *   ⇒ ⇒ ⇒ **不是**治理列表 ⇒ ⇒ ⇒ 治理页用它就看不到 DRAFT / PENDING
 * - `POST /project-templates/{id}/{action}` —— 4 个治理动作
 *
 * ⚠️ **动作端点不在 `/admin/` 下** —— 后端把「列全量」放在 `/admin/`（ACL 是
 * SYSTEM_ADMIN），而「改状态」与既有治理端点同族（`/project-templates/…`）。
 */
import { api } from './client';
import type { ConfigFlowAction } from '../constants/configStateMachine';
import type { components } from '../types/api';

/** 模板摘要（命名响应模型 · 零裸字段）。 */
export type ProjectTemplateSummary = components['schemas']['ProjectTemplateSummary'];

/** 建模板的请求体（`default_config` **必填** ⇒ 前端始终显式传）。 */
export type CreateProjectTemplateRequest = components['schemas']['CreateProjectTemplateRequest'];

/** 4 个治理动作（= 后端 `ConfigTransition` 的这 4 个值 · **单一真相源**在 `constants/configStateMachine`）。 */
export type TemplateAction = ConfigFlowAction;

export const projectTemplatesApi = {
  /** 治理列表（**全 5 态**）—— `GET /admin/project-templates`。 */
  listAll: (): Promise<ProjectTemplateSummary[]> =>
    api.get<ProjectTemplateSummary[]>('/admin/project-templates').then((r) => r.data),

  /** 建模板 —— `POST /project-templates`（⇒ 后端同时建配置资产）。 */
  create: (body: CreateProjectTemplateRequest): Promise<ProjectTemplateSummary> =>
    api.post<ProjectTemplateSummary>('/project-templates', body).then((r) => r.data),

  /** 一次状态转移 —— `POST /project-templates/{id}/{action}`。 */
  transition: (
    templateId: string,
    action: TemplateAction,
  ): Promise<ProjectTemplateSummary> =>
    api
      .post<ProjectTemplateSummary>(`/project-templates/${templateId}/${action}`)
      .then((r) => r.data),
};
