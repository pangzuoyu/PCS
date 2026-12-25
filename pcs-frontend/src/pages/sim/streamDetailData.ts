/**
 * 物流详情页可选数据块映射。
 *
 * 数据源均为已有后端端点：
 * - 签署矩阵 / 审批链：`StreamResponse.approval_depth`（后端固定 CHECKER →
 *   REVIEWER → APPROVER，见 stream_service.STREAM_APPROVAL_ROLES）
 * - 签署记录：`GET /streams/{id}/review-log` 当前送审轮次内的 PASS_CHECK
 * - 物性冲突：`GET /streams/{id}/properties` 的 conflict_resolutions
 *
 * changeImpact 仍无 GET 端点，保持不渲染。
 */
import type { ApprovalStep } from '../../components/common/ApprovalStepBar';
import type { Conflict, ConflictLevel } from '../../components/common/ConflictResolver';
import type { SignatureRecord, SignatureStep } from '../../components/common/SignatureMatrix';
import type { Stream } from '../../types/stream';

const STREAM_APPROVAL_ROLES = ['CHECKER', 'REVIEWER', 'APPROVER'] as const;
const ROLE_LABEL: Record<string, string> = {
  CHECKER: '校核人',
  REVIEWER: '审核人',
  APPROVER: '审定人',
};
const DEFAULT_APPROVAL_DEPTH = 2;

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function asDisplayValue(value: unknown): number | string {
  if (typeof value === 'number' || typeof value === 'string') return value;
  return '—';
}

export function approvalRolesForDepth(depth: number | null | undefined): string[] {
  const n =
    typeof depth === 'number' && Number.isFinite(depth)
      ? Math.min(Math.max(Math.trunc(depth), 1), STREAM_APPROVAL_ROLES.length)
      : DEFAULT_APPROVAL_DEPTH;
  return STREAM_APPROVAL_ROLES.slice(0, n);
}

export function buildSignatureMatrix(stream: Pick<Stream, 'approval_depth'>): SignatureStep[] {
  return approvalRolesForDepth(stream.approval_depth).map((role, index) => ({
    step_index: index + 1,
    role,
  }));
}

export function buildApprovalSteps(
  stream: Pick<Stream, 'approval_depth' | 'approval_step' | 'sign_status'>,
): ApprovalStep[] {
  const step = stream.approval_step ?? null;
  return approvalRolesForDepth(stream.approval_depth).map((role, index) => {
    const n = index + 1;
    let decision: ApprovalStep['decision'];
    if (stream.sign_status === 'CHECKED') {
      decision = 'APPROVED';
    } else if (stream.sign_status === 'CHECK_REJECTED' && step !== null && n === step) {
      decision = 'REJECTED';
    } else if (step !== null && n < step) {
      decision = 'APPROVED';
    }
    return {
      step: n,
      role,
      roleLabel: ROLE_LABEL[role] ?? role,
      ...(decision ? { decision } : {}),
    };
  });
}

export function deriveSignatures(
  reviewLog: readonly unknown[] | null | undefined,
  depth: number | null | undefined,
): SignatureRecord[] {
  if (!Array.isArray(reviewLog) || reviewLog.length === 0) return [];
  const entries = reviewLog
    .map((row) => asRecord(row))
    .filter((row): row is Record<string, unknown> => row !== null);

  // 最后一次送审 => 之后的 PASS_CHECK 属于当前轮次，避免上一轮通过记录串台。
  let lastSubmit = -1;
  entries.forEach((row, index) => {
    if (row.transition === 'SUBMIT_FOR_CHECK') lastSubmit = index;
  });

  const passes = entries
    .slice(lastSubmit + 1)
    .filter((row) => row.transition === 'PASS_CHECK');
  const maxSteps = approvalRolesForDepth(depth).length;
  return passes.slice(0, maxSteps).map((row, index) => ({
    step_index: index + 1,
    signer_name: asDisplayValue(row.operator) === '—' ? '—' : String(row.operator),
    signed_at: typeof row.occurred_at === 'string' ? row.occurred_at : '',
  }));
}

function numericDiffPct(userValue: unknown, calcValue: unknown): string | undefined {
  if (
    typeof userValue !== 'number' ||
    typeof calcValue !== 'number' ||
    !Number.isFinite(userValue) ||
    !Number.isFinite(calcValue) ||
    calcValue === 0
  ) {
    return undefined;
  }
  const pct = Math.round((Math.abs(userValue - calcValue) / Math.abs(calcValue)) * 100 * 10000) / 10000;
  return `${pct}%`;
}

export function deriveConflicts(properties: unknown): Conflict[] {
  const root = asRecord(properties);
  if (!root) return [];
  const resolutions = asRecord(root.conflict_resolutions);
  if (!resolutions) return [];
  const userBag = asRecord(root.user_provided) ?? {};
  const calcBag = asRecord(root.calculated) ?? {};

  return Object.entries(resolutions).flatMap(([field, raw]) => {
    const entry = asRecord(raw);
    if (!entry) return [];
    const rawSeverity = typeof entry.severity === 'string' ? entry.severity.toUpperCase() : '';
    const level: ConflictLevel =
      rawSeverity === 'BLOCK' || rawSeverity === 'WARN' || rawSeverity === 'INFO'
        ? rawSeverity
        : 'INFO';
    const userValue = entry.user_value ?? userBag[field];
    const calcValue = entry.calc_value ?? calcBag[field];
    const diffPct =
      typeof entry.diff_pct === 'number' && Number.isFinite(entry.diff_pct)
        ? `${entry.diff_pct}%`
        : numericDiffPct(userValue, calcValue);
    return [
      {
        field,
        level,
        user_value: asDisplayValue(userValue),
        calc_value: asDisplayValue(calcValue),
        ...(diffPct ? { deviation_pct: diffPct } : {}),
      },
    ];
  });
}
