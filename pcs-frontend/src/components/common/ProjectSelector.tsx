/**
 * `ProjectSelector` —— 顶栏的**项目切换**（P10-H · T1 · TODO-194）
 * ＋ **工作区切换**（批 A3 · T1-b · TODO-167）。
 *
 * ## SPEC 依据
 *
 * `docs/PCS-UI-SPEC.md` §3.2 TopBar：
 * - 「**项目切换** | 下拉，显示最近项目 + 搜索」
 * - 「**工作区切换** | FORMAL 绿标 / PERSONAL 灰标 / TEMPORARY 灰斜体；切换后全局刷新」
 *
 * ⇒ ⇒ antd `Select` + `showSearch`（可搜项目名）。
 *
 * ## 为什么在顶栏而不是页面里
 *
 * 项目作用域是**全局**的（管道一览表 / 设备台账 / PMS / BEDD 都按它取数）
 * ⇒ ⇒ 放在顶栏 ⇒ ⇒ 换项目 = 换全局上下文 ⇒ ⇒ 不用每页各选一次。
 *
 * ⚠️ **选不中时**（没有授权项目）⇒ ⇒ 显示**原因**（store 把「没有候选」
 * 也算成 error ⇒ ⇒ 页面与顶栏**说的是同一句话**）⇒ ⇒ **不静默**。
 *
 * ## 工作区切换（批 A3）
 *
 * ⚠️ **工作区候选可能是空的**（当前项目没有可用工作区）⇒ ⇒ ⇒ **不渲染**
 * 下拉（而不是渲染一个空框 ⇒ 让人以为「有但没选」）。
 */
import { Select, Space, Tag, Typography } from 'antd';
import type { ReactNode } from 'react';

import { useProjectScope } from '../../hooks/useProjectScope';

/**
 * 工作区类型的**视觉标记**（SPEC §3.2）。
 *
 * | 类型 | 标记 |
 * |---|---|
 * | `FORMAL` | **绿**标 |
 * | `PERSONAL` | **灰**标 |
 * | `TEMPORARY` | **灰**标 + **斜体** |
 */
function workspaceTypeTag(type: string): ReactNode {
  if (type === 'FORMAL') {
    return (
      <Tag color="green" data-testid="workspace-type-formal">
        FORMAL
      </Tag>
    );
  }
  if (type === 'TEMPORARY') {
    return (
      <Tag color="default" style={{ fontStyle: 'italic' }} data-testid="workspace-type-temporary">
        TEMPORARY
      </Tag>
    );
  }
  return (
    <Tag color="default" data-testid="workspace-type-personal">
      PERSONAL
    </Tag>
  );
}

export function ProjectSelector(): JSX.Element {
  const {
    projects,
    projectId,
    workspaces,
    workspaceId,
    loading,
    error,
    selectProject,
    selectWorkspace,
  } = useProjectScope();

  if (error) {
    return (
      <Typography.Text style={{ color: '#fff' }} data-testid="project-selector-error">
        {error}
      </Typography.Text>
    );
  }

  const current = projects.find((p) => p.projectId === projectId) ?? null;

  return (
    <Space size={8} data-testid="project-selector-wrap">
      <Select
        data-testid="project-selector"
        showSearch
        size="middle"
        loading={loading}
        style={{ minWidth: 220 }}
        placeholder="选择项目"
        value={projectId ?? undefined}
        onChange={(v: string) => selectProject(v)}
        options={projects.map((p) => ({
          value: p.projectId,
          label: p.name,
        }))}
        optionFilterProp="label"
      />
      {current?.roleInProject ? (
        <Tag color="blue" data-testid="project-selector-role">
          {current.roleInProject}
        </Tag>
      ) : null}
      {/* ⚠️ **没有候选 ⇒ 不渲染**（不是渲染空框）—— 空框会被读成「有，只是没选」 */}
      {workspaces.length > 0 ? (
        <Select
          data-testid="workspace-selector"
          showSearch
          size="middle"
          style={{ minWidth: 180 }}
          placeholder="选择工作区"
          value={workspaceId ?? undefined}
          onChange={(v: string) => selectWorkspace(v)}
          options={workspaces.map((w) => ({
            value: w.workspaceId,
            label: w.name,
          }))}
          optionFilterProp="label"
          optionRender={(opt) => {
            const w = workspaces.find((x) => x.workspaceId === opt.value);
            return (
              <Space size={6} data-testid={`workspace-option-${opt.value}`}>
                {w ? workspaceTypeTag(w.workspaceType) : null}
                <span>{opt.label}</span>
              </Space>
            );
          }}
        />
      ) : null}
    </Space>
  );
}

export default ProjectSelector;
