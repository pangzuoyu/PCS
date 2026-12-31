/**
 * `useProjectScope` —— 当前**项目作用域**（P10-H · T1 · TODO-194）。
 *
 * ## 它现在做什么
 *
 * ① 拉「我能看的项目」清单（`GET /user-projects/me` ∪ `GET /workspaces` 挂的项目）
 * ② 拉每个项目的名字（`GET /projects/{id}`）
 * ③ 把**选中的**项目 id 交给页面 ⇒ ⇒ **不再猜「第一个」**
 *
 * ## 与旧版的差别
 *
 * | | 旧（P10-C · T2） | 新（P10-H · T1） |
 * |---|---|---|
 * 候选来源 | `GET /workspaces` 的**第一个**有项目的工作区 | 授权 ∪ 工作区（**全部**候选） |
 * 选择 | **猜**（env hint > 第一个） | **用户选**（hint 只作首次默认值） |
 * 名字 | 没有 | 有（`ProjectOut.project_name`） |
 * `workspaceId` | 返回 | **删掉**（无人消费 ⇒ ⇒ 留着就是误导） |
 *
 * ⚠️ **批 A3 · T1-a 之后 `workspaceId` 又回来了**（见下方一节）。
 *
 * ⚠️ **状态在 store 里**（`src/store/projectScope.ts`）⇒ ⇒ 换页不丢选择
 * ⇒ ⇒ 顶栏的选择器与页面读的是**同一份**真相源。
 *
 * ## 批 A3 · T1-a（2026-12-12）：**工作区作用域回来了**
 *
 * ⚠️ 上表那句「`workspaceId` 删掉（无人消费）」**当时是对的** ⇒ ⇒ ⇒
 * 但后来 12 个页面文件开始用 `workspace_id` 调后端 ⇒ ⇒ ⇒ 只能发**占位 id**
 * ⇒ ⇒ ⇒ 现在它**回来了**（而且是**真值**，不是占位）：
 *
 * - `workspaceId` = 当前选中的工作区（`null` ⇒ **没有**可用工作区
 *   ⇒ ⇒ ⇒ 消费方**别发**要 `workspace_id` 的请求）；
 * - `workspaces` = 当前项目下的候选（顶栏工作区选择器渲染用）。
 */
import { useEffect } from 'react';

import {
  useProjectScopeStore,
  type ProjectOption,
  type WorkspaceOption,
} from '../store/projectScope';

export interface ProjectScope {
  /** 当前选中的真项目 id（`null` ⇒ 没解析出来 ⇒ 页面要给出说明，别去请求端点）。 */
  projectId: string | null;
  /** 候选项目清单（选择器渲染用）。 */
  projects: ProjectOption[];
  /**
   * 当前选中的**真**工作区 id（`null` ⇒ 没有可用工作区）。
   *
   * ⚠️ **绝不能拿占位 id 顶上** ⇒ ⇒ ⇒ `null` ⇒ 消费方**不发**请求 / 禁用动作。
   */
  workspaceId: string | null;
  /** 当前项目下的工作区候选（选择器渲染用）。 */
  workspaces: WorkspaceOption[];
  /** 当前项目单位制（`SI` / `US`；未解析到项目时默认 `SI`）。 */
  unitSystem?: string;
  loading: boolean;
  error: string | null;
  /** 换项目。 */
  selectProject: (projectId: string) => void;
  /** 换工作区。 */
  selectWorkspace: (workspaceId: string) => void;
}

export function useProjectScope(): ProjectScope {
  const projects = useProjectScopeStore((s) => s.projects);
  const currentProjectId = useProjectScopeStore((s) => s.currentProjectId);
  const workspaces = useProjectScopeStore((s) => s.workspaces);
  const currentWorkspaceId = useProjectScopeStore((s) => s.currentWorkspaceId);
  const loading = useProjectScopeStore((s) => s.loading);
  const error = useProjectScopeStore((s) => s.error);
  const selectProject = useProjectScopeStore((s) => s.selectProject);
  const selectWorkspace = useProjectScopeStore((s) => s.selectWorkspace);
  const ensureLoaded = useProjectScopeStore((s) => s.ensureLoaded);

  // ⚠️ **幂等** ⇒ ⇒ 顶栏 + 多个页面同时挂载也只发**一轮**请求。
  useEffect(() => {
    void ensureLoaded();
  }, [ensureLoaded]);

  const unitSystem =
    projects.find((p) => p.projectId === currentProjectId)?.unitSystem ?? 'SI';

  return {
    projectId: currentProjectId,
    projects,
    workspaceId: currentWorkspaceId,
    workspaces,
    unitSystem,
    loading,
    error,
    selectProject,
    selectWorkspace,
  };
}
