/**
 * 交付物的 seed（P9B-1 · SPEC §6.24 · 交付物进度页）。
 *
 * ⚠️ 响应体取**契约类型**（`satisfies components['schemas'][...]`）——
 * 手写自由 dict 就是 bug-2040 的根源（mock 与真端点不同源 ⇒ 漂移被藏住）。
 *
 * ⚠️ `current_version_id` 由 **T0** 新增（`DeliverableResponse`）⇒
 * SIGN 的 `workflow_id` 用它（**不是** rev 匹配 —— rev 是自由文本）。
 */
import type { components } from '../../types/api';

type Deliverable = components['schemas']['DeliverableResponse'];

import {
  DELIVERABLE_1,
  DELIVERABLE_2,
  MATRIX_2,
  PROGRESS_1,
  PROGRESS_2,
  MOCK_PROJECT_ID,
  USER_ALICE,
  USER_BOB,
  VERSION_2,
} from './ids';

export const seedDeliverables: Deliverable[] = [
  {
    deliverable_id: DELIVERABLE_1,
    project_id: MOCK_PROJECT_ID,
    deliverable_type: 'CALCULATION_BOOK',
    scope_type: 'PROJECT_ALL',
    scope_value: null,
    doc_no: 'CB-001',
    doc_no_mode: 'MANUAL',
    title: '泵计算书',
    current_rev: 'A',
    // ⚠️ 无版本 ⇒ 进度页空态 ①
    current_version_id: null,
    version_purpose: 'ISSUED_FOR_CONSTRUCTION',
    sign_status: 'DRAFT',
    // ⚠️ **matrix_id 不能是 null** —— 前端闸「矩阵已绑定到项目」∋ `matrix_id`
    //    ⇒ null ⇒ 「签发」**永远禁用** ⇒ dev 里根本走不到签发流程
    //    （后端 `_assert_matrix_bound` 同口径：按 project_id + matrix_id 查绑定）。
    matrix_id: MATRIX_2,
    customer_approval_date: null,
    customer_approver_name: null,
    superseded: false,
    created_at: '2026-10-20T10:00:00Z',
  },
  {
    deliverable_id: DELIVERABLE_2,
    project_id: MOCK_PROJECT_ID,
    deliverable_type: 'CALCULATION_BOOK',
    scope_type: 'PROJECT_ALL',
    scope_value: 'PUMP',
    doc_no: 'CB-002',
    doc_no_mode: 'MANUAL',
    title: '换热器计算书',
    current_rev: 'B',
    // ⚠️ SIGN 的 workflow_id = **版本 ID**
    current_version_id: VERSION_2,
    version_purpose: 'ISSUED_FOR_CONSTRUCTION',
    // ⚠️ **`DeliverableSignStatus` 只有 4 态**（DRAFT / PENDING / APPROVED /
    //    OBSOLETE）⇒ `CHANGE_PENDING` 是**记录**状态，套到交付物上 ⇒ 前端
    //    按 4 态判断时会走错分支 ⇒ 这里与「版本已签发待签」一致 = PENDING。
    sign_status: 'PENDING',
    // ⚠️ 同上（快照 seed 里的 `signature_summary_json.matrix_id` 也是 'm-2'）
    matrix_id: MATRIX_2,
    customer_approval_date: null,
    customer_approver_name: null,
    superseded: false,
    created_at: '2026-10-20T10:00:00Z',
  },
];

/** 签署进度的 mock 响应（契约形状）。 */
export const seedWorkflowProgress = {
  workflow_type: 'SIGN',
  workflow_id: VERSION_2,
  project_id: MOCK_PROJECT_ID,
  total: 2,
  pending: 1,
  in_progress: 1,
  completed: 0,
  skipped: 0,
  failed: 0,
  items: [
    {
      progress_id: PROGRESS_1,
      step_order: 1,
      step_role: 'DESIGNER',
      step_status: 'COMPLETED',
      started_at: '2026-10-20T10:00:00Z',
      completed_at: '2026-10-20T10:30:00Z',
      assignee: USER_ALICE,
      result_hash: 'a3f9c21d8b7e6f50',
    },
    {
      progress_id: PROGRESS_2,
      step_order: 2,
      step_role: 'CHECKER',
      step_status: 'IN_PROGRESS',
      started_at: '2026-10-20T11:00:00Z',
      completed_at: null,
      assignee: USER_BOB,
      result_hash: null,
    },
  ],
} satisfies components['schemas']['WorkflowProgressResponse'];
