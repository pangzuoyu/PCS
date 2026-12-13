/**
 * 工作区 + 清单 seed — 3 + 10 条（QA 11 组件实例化 P1）
 *
 * 3 类工作区（FORMAL/PERSONAL/TEMPORARY）触发 WorkspaceSwitcher 类型切换；
 * 10 项清单覆盖 5 个分组（PROCESS/EQUIPMENT/SAFETY/PIPING/PROJECT_DOC）。
 */
import type { Workspace } from '../../types/workspace';
import type { ChecklistItem } from '../../types/checklist';
import type { components } from '../../types/api';

import {
  CHECKLIST_001,
  CHECKLIST_002,
  CHECKLIST_003,
  CHECKLIST_004,
  CHECKLIST_005,
  CHECKLIST_006,
  CHECKLIST_007,
  CHECKLIST_008,
  CHECKLIST_009,
  CHECKLIST_010,
  MOCK_PROJECT_ID,
  USER_ALICE,
  USER_BOB,
  WORKSPACE_ID,
  WORKSPACE_ID_P2,
  WS_FORMAL_FREE,
  WS_PERSONAL,
  WS_TEMPORARY,
} from './ids';

export const seedWorkspaces: Workspace[] = [
  {
    workspace_id: WORKSPACE_ID,
    workspace_type: 'FORMAL',
    name: '30 万吨乙烯项目',
    project_id: MOCK_PROJECT_ID,
    owner_id: USER_ALICE,
    created_at: '2026-08-01T09:00:00Z',
    last_active_at: '2026-09-16T03:00:00Z',
    retention_days: null,
    // ⚠️ 2026-10-18 契约补齐：WorkspaceOut 要求 status，手写 Workspace
    // 类型没有它 —— 真后端下工作区列表的状态列恒为 undefined。
    status: 'ACTIVE',
  },
  {
    // ⚠️ **项目 0002 自带的 FORMAL 工作区**（批 A3 · T1-a）—— `ProjectOut`
    //   的 `workspace_id` 必填 ⇒ ⇒ ⇒ 项目 0002 也得有一个挂它的工作区。
    workspace_id: WORKSPACE_ID_P2,
    workspace_type: 'FORMAL',
    name: '炼油改扩建项目',
    project_id: '00000000-0000-0000-0000-000000000002',
    owner_id: USER_BOB,
    created_at: '2026-09-20T09:00:00Z',
    last_active_at: '2026-09-20T09:00:00Z',
    retention_days: null,
    status: 'ACTIVE',
  },
  {
    // ⚠️ **未占用的 FORMAL 工作区**（P10-K · W-0）—— 项目向导第 1 步要选一个
    //   **没挂过项目**的 FORMAL 工作区（一个工作区只能挂一个项目 ⇒ ⇒ ⇒
    //   ⇒ ⇒ 已挂的**必然 409** ⇒ ⇒ ⇒ ⇒ 那就是「点了才知道」）。
    //   ⇒ ⇒ ⇒ ⇒ 上面那条（项目 0001 绑定的 FORMAL）**已被占用** ⇒ ⇒ ⇒ ⇒ 下拉会**过滤掉**
    //   ⇒ ⇒ ⇒ ⇒ ⇒ 没有这一条 ⇒ ⇒ ⇒ ⇒ 向导在 mock 通道**根本跑不起来**。
    //   ⇒ ⇒ ⇒ ⇒ 后端同款由 `scripts/seed_project_templates.py` 种。
    workspace_id: WS_FORMAL_FREE,
    workspace_type: 'FORMAL',
    name: 'FORMAL-未占用（模板向导用）',
    project_id: null,
    owner_id: USER_ALICE,
    created_at: '2026-11-25T00:00:00Z',
    last_active_at: '2026-11-25T00:00:00Z',
    retention_days: null,
    status: 'ACTIVE',
  },
  {
    workspace_id: WS_PERSONAL,
    workspace_type: 'PERSONAL',
    name: '个人草稿空间',
    project_id: null,
    owner_id: USER_ALICE,
    created_at: '2026-09-01T14:00:00Z',
    last_active_at: '2026-09-16T02:30:00Z',
    retention_days: null,
    // ⚠️ 2026-10-18 契约补齐：WorkspaceOut 要求 status，手写 Workspace
    // 类型没有它 —— 真后端下工作区列表的状态列恒为 undefined。
    status: 'ACTIVE',
  },
  {
    workspace_id: WS_TEMPORARY,
    workspace_type: 'TEMPORARY',
    name: '闪蒸试算 (临时)',
    project_id: null,
    owner_id: USER_ALICE,
    created_at: '2026-09-16T01:00:00Z',
    last_active_at: '2026-09-16T02:55:00Z',
    retention_days: 7,
    // ⚠️ 2026-10-18 契约补齐：同上（第三条是 TEMPORARY，另两条 retention_days 为 null）。
    status: 'ACTIVE',
  },
];

/** 清单项 — 直接复用 ChecklistItem 类型（来自 /api/v1/checklist/projects/{project_id}） */

export const seedChecklist: ChecklistItem[] = [
  // 状态对齐 ChecklistStatus（NOT_STARTED/IN_PROGRESS/VERIFIED/ASSUMED/NOT_APPLICABLE）
  // 注意：InputChecklistPanel 的 STATUS_TO_BADGE 只映射这 5 态，其他值会令 StateBadge 收到 undefined 而崩。
  // PROCESS 组（3 项）
  { checklist_id: CHECKLIST_001, project_id: MOCK_PROJECT_ID, item_key: 'PROC-001', item_label: '工艺流程图 PFD', module: 'PROCESS', input_category: 'REQUIRED', required: true, input_value_json: null, source_type: null, status: 'VERIFIED', verified_by: USER_BOB, verified_at: '2026-09-10T10:00:00Z', assumption_reason: null, note: null },
  { checklist_id: CHECKLIST_002, project_id: MOCK_PROJECT_ID, item_key: 'PROC-002', item_label: '工艺物料平衡', module: 'PROCESS', input_category: 'REQUIRED', required: true, input_value_json: { value: 1.5 }, source_type: 'DESIGNER_INPUT', status: 'IN_PROGRESS', verified_by: null, verified_at: null, assumption_reason: null, note: null },
  { checklist_id: CHECKLIST_003, project_id: MOCK_PROJECT_ID, item_key: 'PROC-003', item_label: '公用工程平衡', module: 'PROCESS', input_category: 'CONDITIONAL', required: false, input_value_json: null, source_type: null, status: 'NOT_STARTED', verified_by: null, verified_at: null, assumption_reason: null, note: null },
  // EQUIPMENT 组（2 项）
  { checklist_id: CHECKLIST_004, project_id: MOCK_PROJECT_ID, item_key: 'EQ-001', item_label: '塔器设计', module: 'EQUIPMENT', input_category: 'REQUIRED', required: true, input_value_json: { value: 32 }, source_type: 'DESIGNER_INPUT', status: 'IN_PROGRESS', verified_by: null, verified_at: null, assumption_reason: null, note: null },
  { checklist_id: CHECKLIST_005, project_id: MOCK_PROJECT_ID, item_key: 'EQ-002', item_label: '换热器选型', module: 'EQUIPMENT', input_category: 'OPTIONAL', required: false, input_value_json: null, source_type: null, status: 'NOT_APPLICABLE', verified_by: null, verified_at: null, assumption_reason: null, note: '本项目无低温换热需求' },
  // SAFETY 组（2 项）
  { checklist_id: CHECKLIST_006, project_id: MOCK_PROJECT_ID, item_key: 'SAFE-001', item_label: 'HAZOP 分析', module: 'SAFETY', input_category: 'REQUIRED', required: true, input_value_json: null, source_type: null, status: 'ASSUMED', verified_by: null, verified_at: null, assumption_reason: '业主尚未提供 HAZOP 报告', note: '假设按同类项目经验取值' },
  { checklist_id: CHECKLIST_007, project_id: MOCK_PROJECT_ID, item_key: 'SAFE-002', item_label: '安全阀计算', module: 'SAFETY', input_category: 'REQUIRED', required: true, input_value_json: null, source_type: null, status: 'NOT_STARTED', verified_by: null, verified_at: null, assumption_reason: null, note: null },
  // PIPING 组（2 项）
  { checklist_id: CHECKLIST_008, project_id: MOCK_PROJECT_ID, item_key: 'PIPE-001', item_label: '管道等级表', module: 'PIPING', input_category: 'REQUIRED', required: true, input_value_json: { value: 5 }, source_type: 'DESIGNER_INPUT', status: 'VERIFIED', verified_by: USER_BOB, verified_at: '2026-09-12T15:00:00Z', assumption_reason: null, note: null },
  { checklist_id: CHECKLIST_009, project_id: MOCK_PROJECT_ID, item_key: 'PIPE-002', item_label: '管道应力分析', module: 'PIPING', input_category: 'CONDITIONAL', required: false, input_value_json: null, source_type: null, status: 'IN_PROGRESS', verified_by: null, verified_at: null, assumption_reason: null, note: null },
  // PROJECT_DOC 组（1 项）
  { checklist_id: CHECKLIST_010, project_id: MOCK_PROJECT_ID, item_key: 'DOC-001', item_label: 'BEDD 文档', module: 'PROJECT_DOC', input_category: 'REQUIRED', required: true, input_value_json: null, source_type: null, status: 'NOT_STARTED', verified_by: null, verified_at: null, assumption_reason: null, note: null },
];

/* 契约一致性断言（2026-10-18，评审 #24）。
 *
 * 本文件的 seed 用**手写前端类型**标注，而端点响应是**生成的契约**。
 * 两套类型并存是 TODO-039（前端类型唯一性），本轮不并。
 * 这里先把两者绑上：seed 的每个取值都必须满足契约类型 ——
 * 少一个必填字段 / 字段名对不上，`tsc` 立刻红。
 * 方向只能是 seed → 契约；反向不成立（手写类型可多带页面私有字段）。
 */
type WorkspaceOut = components['schemas']['WorkspaceOut'];
type ChecklistItemOut = components['schemas']['ChecklistItemOut'];
const _ws: WorkspaceOut[] = seedWorkspaces;
const _cl: ChecklistItemOut[] = seedChecklist;
void _ws; void _cl;
