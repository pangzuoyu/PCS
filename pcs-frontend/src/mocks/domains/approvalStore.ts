/**
 * MSW mock —— 计算类记录的批准链内存态（dev / e2e 用）。
 *
 * 批 A 的 5 个 PSV 入口保存后注册到这里；`signFlow.ts` 的
 * submit-approval / approval-step / pending-approvals 在找不到 BEDD 修订时
 * 落到这份注册表 ⇒ 批准流转**真的有状态**（提交 → 第 1 步 → 第 2 步）。
 *
 * ⚠️ 批准链固定两级 CHECKER → APPROVER（= mock 项目绑定的 MATRIX_2）。
 * ⚠️ 只活在当前页面会话（MSW 模块内存）；整页刷新会清空 ⇒ e2e 换用户走
 *    页面内「登出」而不是 `page.goto`。
 */
import type { components } from '../../types/api';

type SubmitApprovalResponse = components['schemas']['SubmitApprovalResponse'];
type ApprovalStepResponse = components['schemas']['ApprovalStepResponse'];
type PendingApprovalItem = components['schemas']['PendingApprovalItem'];

/** 被追踪的记录（直接引用 psvCalc store 里的对象 ⇒ 改状态列表立即可见）。 */
export interface ApprovalTrackedRecord {
  id: string;
  project_id: string;
  tag_number: string;
  sign_status: string;
  created_at?: string | null;
  updated_at?: string | null;
}

interface Entry {
  recordType: string;
  record: ApprovalTrackedRecord;
  approval_step: number;
  approval_depth: number;
  approval_role: string | null;
}

const APPROVAL_DEPTH = 2;
const APPROVAL_ROLES = ['CHECKER', 'APPROVER'] as const;

const registry = new Map<string, Entry>();

function entryKey(recordType: string, recordId: string): string {
  return `${recordType}:${recordId}`;
}

export function registerApprovalRecord(
  recordType: string,
  record: ApprovalTrackedRecord,
): void {
  registry.set(entryKey(recordType, record.id), {
    recordType,
    record,
    approval_step: 1,
    approval_depth: APPROVAL_DEPTH,
    approval_role: null,
  });
}

export function submitMockApproval(
  recordType: string,
  recordId: string,
): SubmitApprovalResponse | null {
  const entry = registry.get(entryKey(recordType, recordId));
  if (!entry) return null;
  const from = entry.record.sign_status;
  entry.record.sign_status = 'IN_APPROVAL';
  entry.record.updated_at = new Date().toISOString();
  entry.approval_step = 1;
  entry.approval_depth = APPROVAL_DEPTH;
  entry.approval_role = APPROVAL_ROLES[0];
  return {
    record_type: recordType,
    record_id: recordId,
    from_status: from,
    to_status: 'IN_APPROVAL',
    approval_step: entry.approval_step,
    approval_depth: entry.approval_depth,
    approval_role: entry.approval_role,
  };
}

export function advanceMockApproval(
  recordType: string,
  recordId: string,
  decision?: string,
): ApprovalStepResponse | null {
  const entry = registry.get(entryKey(recordType, recordId));
  if (!entry) return null;
  const from = entry.record.sign_status;
  const to =
    decision === 'REJECT'
      ? 'CHECK_REJECTED'
      : entry.approval_step < entry.approval_depth
        ? 'IN_APPROVAL'
        : 'CHECKED';
  if (decision === 'REJECT') {
    entry.approval_role = null;
  } else if (entry.approval_step < entry.approval_depth) {
    entry.approval_step += 1;
    entry.approval_role = APPROVAL_ROLES[entry.approval_step - 1] ?? null;
  } else {
    entry.approval_role = null;
  }
  entry.record.sign_status = to;
  entry.record.updated_at = new Date().toISOString();
  return {
    record_type: recordType,
    record_id: recordId,
    from_status: from,
    to_status: to,
    approval_step: entry.approval_step,
    approval_depth: entry.approval_depth,
  };
}

export function mockPendingApprovalItems(
  projectId: string | null,
  role: string | null,
): PendingApprovalItem[] {
  const items: PendingApprovalItem[] = [];
  for (const entry of registry.values()) {
    if (entry.record.sign_status !== 'IN_APPROVAL') continue;
    if (projectId && entry.record.project_id !== projectId) continue;
    if (
      role &&
      role !== 'SYSTEM_ADMIN' &&
      entry.approval_role !== role
    ) {
      continue;
    }
    items.push({
      record_type: entry.recordType,
      record_id: entry.record.id,
      project_id: entry.record.project_id,
      identifier: entry.record.tag_number,
      sign_status: entry.record.sign_status,
      approval_role: entry.approval_role,
      approval_step: entry.approval_step,
      approval_depth: entry.approval_depth,
      created_at: entry.record.created_at ?? null,
      updated_at: entry.record.updated_at ?? null,
    });
  }
  return items;
}

export function resetMockApprovalState(): void {
  registry.clear();
}
