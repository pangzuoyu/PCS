/**
 * SIM 物流列表页（SPEC §7.7.1 · P9B-3 · T6）。
 *
 * ## 数据流
 *
 * 页面**自己取数**（`streamApi.list`）—— 筛选要**带 query 参数重新请求后端**
 * （SPEC §7.7.1「四项均随选择重新请求后端，后端按 AND 组合过滤」）⇒
 * 前端过滤做不到这个口径（同一条记录在别的筛选下也得跟着变）。
 *
 * ## 列（SPEC §7.7.1）
 *
 * 名称（标识 · 首列）· 工况 · 相态 · 温度 · 压力 · 质量流量 · 状态 · 来源 · 操作
 *
 * ⚠️ **「引用 📎×N」列已渲染**（P9B-4 · TODO-108 · SPEC §7.7.1）——
 *   口径 = **下游物流数 + 闪蒸结果数**（**不含**状态点 —— 那是子表）；
 *   后端按**同项目**聚合（Q7 裁决）；**CSV 导出也含这一列**（评审 #27）。
 * ⚠️ **「物流号」列不画** —— 契约里**没有**物流号（`tag_number` 已随「物流没有
 * 位号」的裁决删除）⇒ 沿用 2026-10-19 的裁决：**首列用「名称」当标识**。
 * ⚠️ **只显示 `source`（4 值 · 录入通道）**，**不显示 `source_type`（13 值 ·
 * 产出方式）** —— 后者塞进一列会爆（TODO-105）。
 *
 * ## 行操作
 *
 * - 查看 → 详情页 `/sim/streams/:id`
 * - 校对 → **单条** `POST /streams/{id}/submit`（DRAFT → IN_APPROVAL）
 *   ⚠️ 与工具栏那条「批量提交校对」（⏳ P9B-3b）**不是同一件事**
 * - 变更 → `POST /streams/{id}/initiate-change`（CHECKED → CHANGE_PENDING）
 */
import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Input, Modal, Select, Space, Table, Tag, Typography } from 'antd';

import { NumericCell } from '../../components/common/NumericCell';
import { StateBadgeBoundary } from '../../components/common/StateBadgeBoundary';
import { streamApi, type StreamListFilters } from '../../api/stream';
import { useAuth } from '../../store/auth';
import { useStreamBatchSubmit } from './hooks/useStreamBatchSubmit';
import { describePcsError } from '../../api/errors';
import { downloadCsv, toCsv } from '../../lib/csv';
import {
  STREAM_CASE_TYPE_LABEL,
  STREAM_PHASE_LABEL,
  STREAM_SIGN_STATUS_VALUES,
  STREAM_SOURCE_LABEL,
  resolveStreamPhase,
  streamPhaseColor,
  streamPhaseLabel,
  type Stream,
} from '../../types/stream';

interface Props {
  /**
   * 项目 id（**必填**）。
   *
   * ⚠️ 此前是「**占位 project id**」兜底 ⇒ ⇒ ⇒ 页面**自己猜**项目
   * ⇒ ⇒ ⇒ 真后端下 404（TODO-167）⇒ ⇒ ⇒ 现由路由层 `useProjectScope()`
   * 提供**真** id ⇒ ⇒ ⇒ 页面不再兜底。
   */
  projectId: string;
}

export function StreamListPage({ projectId }: Props): JSX.Element {
  const navigate = useNavigate();
  const role = useAuth((s) => s.role);
  // CHECKER 等只读角色可查看物流，但不能使用写操作（与后端 ACL 同口径）。
  const canWrite = role !== null && ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'].includes(role);
  // 校审角色可对 IN_APPROVAL 物流执行批准 / 拒绝（与后端 approve/reject ACL 同口径）。
  const canReview =
    role !== null &&
    ['CHECKER', 'REVIEWER', 'APPROVER', 'SYSTEM_ADMIN', 'PROCESS_CONTROLLER'].includes(role);
  const [streams, setStreams] = useState<Stream[]>([]);
  const [filters, setFilters] = useState<StreamListFilters>({});
  const [loading, setLoading] = useState(false);
  const [listFailed, setListFailed] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  /** 行操作的错误（按 stream id）—— 不打挂整页。 */
  const [rowError, setRowError] = useState<{ id: string; text: string } | null>(null);
  /** 正在提交校对的行（禁用该行的按钮）。 */
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  /** 待删除（仅 DRAFT）的物流。 */
  const [deleteTarget, setDeleteTarget] = useState<Stream | null>(null);
  /** 待作废（非 DRAFT）的物流及其原因。 */
  const [obsoleteTarget, setObsoleteTarget] = useState<Stream | null>(null);
  const [obsoleteReason, setObsoleteReason] = useState('');
  /** 待批准（action='approve'）或待拒绝（action='reject'）的物流。 */
  const [reviewTarget, setReviewTarget] = useState<{
    stream: Stream;
    action: 'approve' | 'reject';
  } | null>(null);
  const [reviewReason, setReviewReason] = useState('');
  /** 行多选（批量提交校对的输入）。 */
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  /** 批量提交**本身**失败（网络/超限/403）⇒ 顶部错误条。 */
  const [batchError, setBatchError] = useState<string | null>(null);

  const load = useCallback(async (): Promise<void> => {
    setLoading(true);
    setErrorMsg(null);
    try {
      setStreams(await streamApi.list(projectId, filters));
      setListFailed(false);
    } catch (err) {
      setStreams([]);
      setListFailed(true);
      setErrorMsg(describePcsError(err, '加载物流列表失败'));
    } finally {
      setLoading(false);
    }
  }, [projectId, filters]);

  useEffect(() => {
    void load();
  }, [load]);

  /**
   * 批次「提交校对」的状态持有者（P9B-4 · TODO-116）。
   *
   * ⚠️ **失败清单在 hook 里**（不是组件局部 state）⇒ 关闭摘要弹窗**不清**它
   * ⇒ 用户可以「只重试失败项」，不必回列表逐条找。
   */
  const batch = useStreamBatchSubmit({ onDone: load });

  /** 改一项筛选 ⇒ **重新请求后端**（AND 组合）。 */
  function setFilter<K extends keyof StreamListFilters>(key: K, value: StreamListFilters[K]): void {
    // ⚠️ **换筛选 ⇒ 清掉行选择**（TODO-123）：列表的内容变了 ⇒ 之前勾的行
    //   可能**已经不在视野里** ⇒ 留着它们 ⇒ 点「批量提交校对」会提交
    //   **看不见的行** ⇒ 用户无从判断自己提交了什么。
    setSelectedIds([]);
    setFilters((prev) => {
      const next = { ...prev };
      if (value === undefined) delete next[key];
      else next[key] = value;
      return next;
    });
  }

  /** 行操作：单条提交校对（DRAFT → IN_APPROVAL）。 */
  async function submitForReview(id: string): Promise<void> {
    setRowError(null);
    setSubmittingId(id);
    try {
      await streamApi.submitForReview(id);
      // ⚠️ 重新拉列表（后端返回的**最新态**才是真相；响应体本身是裸 dict，
      //    契约里没有具名 schema ⇒ 不从它读状态）。
      await load();
    } catch (err) {
      // ⚠️ 失败 ⇒ **状态不变**（后端事务回滚）⇒ 徽章不动，只提示。
      setRowError({ id, text: describePcsError(err, '提交校对失败') });
    } finally {
      setSubmittingId(null);
    }
  }

  /** 工具栏：批量提交校对（一次请求 N 条 ⇒ 后端逐条处理、部分成功）。 */
  async function submitBatch(): Promise<void> {
    setBatchError(null);
    try {
      // ⚠️ hook 负责状态（结果摘要 + **失败清单** + 刷新列表）
      await batch.submit(selectedIds);
      setSelectedIds([]);
    } catch (err) {
      // ⚠️ 207 不会进这里 ⇒ 走到这里的是**整批**失败（超限 / 403 / 网络）
      // ⚠️ 403 ⇒ 「无权**提交**」（不是「无权查看」—— 批量提交是**写**操作，
      //    用户刚才在提交，不是查看 ⇒ TODO-127）。
      setBatchError(describePcsError(err, '批量提交校对失败', '无权提交'));
    }
  }

  /** 「只重试失败项」—— 复用 hook 的同一份状态（别写第二套）。 */
  async function retryFailedItems(): Promise<void> {
    setBatchError(null);
    try {
      await batch.retryFailed();
    } catch (err) {
      setBatchError(describePcsError(err, '重试失败项失败', '无权提交'));
    }
  }
  /** 行操作：发起变更（CHECKED → CHANGE_PENDING）。 */
  async function initiateChange(id: string): Promise<void> {
    setRowError(null);
    setSubmittingId(id);
    try {
      await streamApi.initiateChange(id);
      await load();
    } catch (err) {
      setRowError({ id, text: describePcsError(err, '发起变更失败') });
    } finally {
      setSubmittingId(null);
    }
  }

  /** 行操作：批准 / 拒绝待校审物流。 */
  async function confirmReview(): Promise<void> {
    if (!reviewTarget) return;
    const { stream, action } = reviewTarget;
    const id = stream.stream_id;
    setRowError(null);
    setSubmittingId(id);
    try {
      if (action === 'approve') {
        await streamApi.approve(id);
      } else {
        await streamApi.reject(id, reviewReason.trim());
      }
      setReviewTarget(null);
      setReviewReason('');
      await load();
    } catch (err) {
      setReviewTarget(null);
      setRowError({
        id,
        text: describePcsError(
          err,
          action === 'approve' ? '批准物流失败' : '拒绝物流失败',
        ),
      });
    } finally {
      setSubmittingId(null);
    }
  }

  /** 行操作：删除物流（仅 DRAFT ⇒ 硬删除）。 */
  async function confirmDelete(): Promise<void> {
    if (!deleteTarget) return;
    const id = deleteTarget.stream_id;
    setRowError(null);
    setSubmittingId(id);
    try {
      await streamApi.delete(id);
      setDeleteTarget(null);
      setSelectedIds((ids) => ids.filter((x) => x !== id));
      await load();
    } catch (err) {
      setDeleteTarget(null);
      setRowError({ id, text: describePcsError(err, '删除物流失败') });
    } finally {
      setSubmittingId(null);
    }
  }

  /** 行操作：提交作废校审（非 DRAFT ⇒ IN_APPROVAL，校审通过后才 OBSOLETE）。 */
  async function confirmObsolete(): Promise<void> {
    if (!obsoleteTarget) return;
    const reason = obsoleteReason.trim();
    if (!reason) return;
    const id = obsoleteTarget.stream_id;
    setRowError(null);
    setSubmittingId(id);
    try {
      await streamApi.obsolete(id, reason);
      setObsoleteTarget(null);
      setObsoleteReason('');
      await load();
    } catch (err) {
      setObsoleteTarget(null);
      setObsoleteReason('');
      setRowError({ id, text: describePcsError(err, '提交作废校审失败') });
    } finally {
      setSubmittingId(null);
    }
  }

  /** 导出当前**筛选后**的行（CSV）。 */
  function exportCsv(): void {
    // ⚠️ **「引用」列必须导出**（评审 #27）：SPEC §7.7.1 把它定成**正式列**
    //    ⇒ 表上渲染了 ⇒ 导出却不含它 ⇒ **导出件与屏幕所见不一致**
    //    ⇒ 用户拿导出件做统计 ⇒ 漏掉「这条物流被引用」这个关键信息。
    const headers = ['名称', '工况', '相态', '温度(°C)', '压力(MPaG)', '基准(kPa)', '质量流量(kg/h)', '状态', '来源', '引用'];
    const rows = streams.map((s) => [
      s.stream_name,
      s.case_type ? STREAM_CASE_TYPE_LABEL[s.case_type] : '',
      resolveStreamPhase(s) ? streamPhaseLabel(resolveStreamPhase(s)) : '',
      s.temp ?? '',
      s.press ?? '',
      // ⚠️ 「基准」列**必须导出**（批 N · TODO-265）—— 表上渲染了 ⇒
      //    导出却不含它 ⇒ **导出件与屏幕所见不一致** ⇒ ⇒ ⇒ 同样口径的错。
      s.atmosphere_pa === null || s.atmosphere_pa === undefined
        ? ''
        : s.atmosphere_pa / 1000,
      s.mass_flow ?? '',
      s.sign_status,
      s.source ? STREAM_SOURCE_LABEL[s.source] : '',
      // ⚠️ 导出里用 **0**（不是表上的「—」）—— 导出是**给数据处理用**的
      //    ⇒ 「—」在 Excel 里是文本 ⇒ 求和直接失效。
      s.reference_count ?? 0,
    ]);
    downloadCsv('streams.csv', toCsv(headers, rows));
  }

  const columns = [
      {
        // 首列是**标识**（2026-10-19 用户裁决：不删首列 —— 物流没有位号了）。
        title: '名称',
        dataIndex: 'stream_name',
        width: 180,
        render: (v: string) => <span data-testid="stream-name">{v}</span>,
      },
      {
        title: '工况',
        dataIndex: 'case_type',
        width: 90,
        render: (c: Stream['case_type']) =>
          c ? STREAM_CASE_TYPE_LABEL[c] ?? c : '—',
      },
      {
        title: '相态',
        dataIndex: 'phase',
        width: 90,
        render: (_: Stream['phase'], s: Stream) => {
          const p = resolveStreamPhase(s);
          return (
            <Tag
              color={streamPhaseColor(p)}
              data-testid="stream-phase"
              data-phase={p ?? ''}
            >
              {streamPhaseLabel(p)}
            </Tag>
          );
        },
      },
      {
        title: '温度 (°C)',
        dataIndex: 'temp',
        width: 110,
        render: (v: number) => <NumericCell value={v} precision={1} precisionType="decimal" unit="°C" />,
      },
      {
        title: '压力 (MPaG)',
        dataIndex: 'press',
        width: 110,
        render: (v: number) => <NumericCell value={v} precision={2} precisionType="decimal" unit="MPaG" />,
      },
      {
        // ⚠️ **基准大气压**（批 N · TODO-265）：该行 `press`（MPaG）用的
        //    基准（**写入时钉死**）⇒ ⇒ ⇒ 改项目 BEDD 气压后，老行仍持旧基准
        //    ⇒ ⇒ ⇒ **必须让用户看得见**（否则「两种基准并存」是暗事）。
        //    ⚠️ `undefined | null` ⇒ 显示「—」⇒ 含义是「**未钉死**」
        //    （回落项目当前基准）⇒ **不是**「标准大气压」。
        title: '基准 (kPa)',
        dataIndex: 'atmosphere_pa',
        width: 110,
        render: (v: number | null | undefined) =>
          v === null || v === undefined ? (
            '—'
          ) : (
            <NumericCell
              value={v / 1000}
              precision={3}
              precisionType="decimal"
              unit="kPa"
            />
          ),
      },
      {
        title: '流量 (kg/h)',
        dataIndex: 'mass_flow',
        width: 120,
        render: (v: number) => <NumericCell value={v} precision={0} precisionType="decimal" unit="kg/h" />,
      },
      {
        title: '状态',
        dataIndex: 'sign_status',
        width: 110,
        // ⚠️ 未知状态由 `StateBadgeBoundary` 兜底（**不**打挂整表）。
        render: (s: Stream['sign_status'], row: Stream) => (
          <Space size={4}>
            <StateBadgeBoundary
              status={s}
              module="SIM"
              step={row.approval_step ?? undefined}
              depth={row.approval_depth}
            />
            {row.pending_obsolete_reason ? (
              <Tag color="red" data-testid={`stream-pending-obsolete-${row.stream_id}`}>
                待作废
              </Tag>
            ) : null}
          </Space>
        ),
      },
      {
        // ⚠️ 只显示 `source`（4 值 · 录入通道）—— 不是 `source_type`（13 值）。
        title: '来源',
        dataIndex: 'source',
        width: 110,
        render: (s: Stream['source']) => (s ? STREAM_SOURCE_LABEL[s] ?? s : '—'),
      },
      {
        // ⚠️ **「引用 📎×N」**（P9B-4 · TODO-108 · SPEC §7.7.1）
        //    口径 = 下游物流数 + 闪蒸结果数（**不含**状态点 —— 那是子表）。
        title: '引用',
        dataIndex: 'reference_count',
        width: 90,
        // ⚠️ 0 ⇒ 显示「—」（不画 📎）—— 每条物流几乎都有状态点，
        //   若口径含子表则整列都是 📎≥1 ⇒ 噪声。
        render: (n: number | undefined) =>
          n && n > 0 ? <span data-testid="stream-reference-count">📎{n}</span> : '—',
      },
      {
        title: '操作',
        key: 'actions',
        width: 360,
        render: (_: unknown, row: Stream) => (
          <Space size={4} wrap>
            <Button
              size="small"
              data-testid={`stream-view-${row.stream_id}`}
              onClick={(e) => {
                // ⚠️ 整行可点 ⇒ 行内按钮必须**阻止冒泡**（否则点「校对」会跳详情）
                e.stopPropagation();
                navigate(`/sim/streams/${row.stream_id}`);
              }}
            >
              查看
            </Button>
            {canReview && row.sign_status === 'IN_APPROVAL' && (
              <>
                <Button
                  size="small"
                  type="primary"
                  data-testid={`stream-approve-${row.stream_id}`}
                  loading={submittingId === row.stream_id}
                  onClick={(e) => {
                    e.stopPropagation();
                    setReviewTarget({ stream: row, action: 'approve' });
                  }}
                >
                  批准
                </Button>
                <Button
                  size="small"
                  danger
                  data-testid={`stream-reject-${row.stream_id}`}
                  loading={submittingId === row.stream_id}
                  onClick={(e) => {
                    e.stopPropagation();
                    setReviewReason('');
                    setReviewTarget({ stream: row, action: 'reject' });
                  }}
                >
                  拒绝
                </Button>
              </>
            )}
            {canWrite && (
              <>
                <Button
                  size="small"
                  data-testid={`stream-submit-${row.stream_id}`}
                  loading={submittingId === row.stream_id}
                  onClick={(e) => {
                    e.stopPropagation();
                    void submitForReview(row.stream_id);
                  }}
                >
                  校对
                </Button>
                <Button
                  size="small"
                  data-testid={`stream-change-${row.stream_id}`}
                  loading={submittingId === row.stream_id}
                  onClick={(e) => {
                    e.stopPropagation();
                    void initiateChange(row.stream_id);
                  }}
                >
                  变更
                </Button>
                {row.sign_status === 'DRAFT' && (
                  <Button
                    size="small"
                    data-testid={`stream-delete-${row.stream_id}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      setDeleteTarget(row);
                    }}
                  >
                    删除
                  </Button>
                )}
                {row.sign_status !== 'DRAFT'
                  && row.sign_status !== 'OBSOLETE'
                  && row.sign_status !== 'IN_APPROVAL' && (
                  <Button
                    size="small"
                    danger
                    data-testid={`stream-obsolete-${row.stream_id}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      setObsoleteTarget(row);
                    }}
                  >
                    作废
                  </Button>
                )}
              </>
            )}
          </Space>
        ),
      },
  ];

  return (
    <div data-testid="stream-list-page">
      <Typography.Title level={3}>SIM 物流列表</Typography.Title>

      {/* 工具栏：导入 / 新建物流 / 导出 / **批量提交校对**（P9B-3b 已落地，
          SPEC §7.7.1 该项 ⏳ → ✅）*/}
      <Space style={{ marginBottom: 12 }} wrap>
        {canWrite && (
          <>
            <Button data-testid="stream-import" onClick={() => navigate('/sim/import')}>
              导入
            </Button>
            <Button data-testid="stream-create" onClick={() => navigate('/sim/streams/new')}>
              新建物流
            </Button>
          </>
        )}
        <Button data-testid="stream-export" onClick={exportCsv}>
          导出
        </Button>
        {canWrite && (
          <Button
            data-testid="stream-batch-submit"
            onClick={submitBatch}
            disabled={selectedIds.length === 0 || batch.submitting}
          >
            批量提交校对
          </Button>
        )}
      </Space>

      {/* ⚠️ **失败清单条**（P9B-4 · TODO-116）：工具栏**下方**、摘要弹窗**之外**
          ⇒ 关闭弹窗**不清**失败清单 ⇒ 用户能「只重试失败项」。 */}
      {batch.failedIds.length > 0 && (
        <Alert
          type="warning"
          showIcon
          data-testid="stream-batch-failure-bar"
          style={{ marginBottom: 12 }}
          message={`上次批量提交校对：失败 ${batch.failedIds.length} 条`}
          description={
            <Space direction="vertical" size={4}>
              <Typography.Text type="secondary">
                ⚠️ 刷新页面会丢失这份清单，请先记录需要重试的条目。
              </Typography.Text>
              <Space>
                <Button
                  data-testid="stream-batch-retry-failed"
                  onClick={() => void retryFailedItems()}
                  disabled={batch.submitting}
                >
                  只重试失败项
                </Button>
                <Button data-testid="stream-batch-clear-failures" onClick={batch.clearFailures}>
                  清除
                </Button>
              </Space>
            </Space>
          }
        />
      )}

      {/* 筛选：工况 / 相态 / 状态 / 来源 —— 随选择**重新请求后端**（AND 组合）*/}
      <Space style={{ marginBottom: 12 }} wrap>
        <span data-testid="stream-filter-case-type">
          <Select
            allowClear
            placeholder="工况"
            style={{ width: 120 }}
          value={filters.case_type}
          options={Object.entries(STREAM_CASE_TYPE_LABEL).map(([value, label]) => ({ value, label }))}
            onChange={(v) => setFilter('case_type', v)}
          />
        </span>
        <span data-testid="stream-filter-phase">
          <Select
            allowClear
            placeholder="相态"
            style={{ width: 120 }}
          value={filters.phase}
          options={Object.entries(STREAM_PHASE_LABEL).map(([value, label]) => ({ value, label }))}
            onChange={(v) => setFilter('phase', v)}
          />
        </span>
        <span data-testid="stream-filter-sign-status">
          <Select
            allowClear
            placeholder="状态"
            style={{ width: 160 }}
          value={filters.sign_status}
          options={STREAM_SIGN_STATUS_VALUES.map((value) => ({ value, label: value }))}
            onChange={(v) => setFilter('sign_status', v)}
          />
        </span>
        <span data-testid="stream-filter-source">
          <Select
            allowClear
            placeholder="来源"
            style={{ width: 140 }}
          value={filters.source}
          options={Object.entries(STREAM_SOURCE_LABEL).map(([value, label]) => ({ value, label }))}
            onChange={(v) => setFilter('source', v)}
          />
        </span>
      </Space>

      {errorMsg && (
        <Alert
          type="error"
          showIcon
          message={errorMsg}
          data-testid="stream-list-error"
          style={{ marginBottom: 16 }}
          // ⚠️ 列表加载失败 ⇒ 不可关闭（关掉 = 假装没有数据）
          closable={!listFailed}
          onClose={() => setErrorMsg(null)}
        />
      )}
      {rowError && (
        <Alert
          type="error"
          showIcon
          message={rowError.text}
          data-testid="stream-row-error"
          style={{ marginBottom: 16 }}
          closable
          onClose={() => setRowError(null)}
        />
      )}

      <Table<Stream>
        rowKey="stream_id"
        rowSelection={
          canWrite
            ? {
                selectedRowKeys: selectedIds,
                onChange: (keys) => setSelectedIds(keys.map(String)),
              }
            : undefined
        }
        columns={columns}
        dataSource={listFailed ? [] : streams}
        loading={loading}
        pagination={false}
        locale={{ emptyText: '无物流' }}
        onRow={(record) => ({
          // ⚠️ 整行可点 ⇒ 进详情（与「查看」按钮同一条路）。
          'data-testid': 'stream-row',
          'data-stream-id': record.stream_id,
          'data-status': record.sign_status,
          onClick: () => navigate(`/sim/streams/${record.stream_id}`),
        })}
      />

      {batch.result && (
        <Modal
          open
          title="批量提交校对结果"
          onCancel={batch.dismissResult}
          footer={
            <Space>
              {batch.failedIds.length > 0 && (
                <Button
                  data-testid="stream-batch-retry-failed-in-modal"
                  onClick={() => void retryFailedItems()}
                  disabled={batch.submitting}
                >
                  只重试失败项
                </Button>
              )}
              <Button data-testid="stream-batch-close" onClick={batch.dismissResult}>
                关闭
              </Button>
            </Space>
          }
        >
          <div data-testid="stream-batch-summary">
            成功 {batch.result.succeeded.length} · 失败 {batch.result.failed.length}
            {batch.result.dry_run ? '（预演：未改状态）' : ''}
          </div>
          {/*
           * ⚠️ **区分「真提交」与「幂等命中」**（TODO-124）：契约的 `note`
           *   有 `already_in_approval` —— 那条**本来就在审批中**、这次
           *   **并没有真的提交** ⇒ 但上面的「成功 N」**把它算进去了**
           *   ⇒ 用户以为提交了 N 条。
           * ⇒ 补一行如实说明「其中 M 条本来就在审批中」。
           */}
          {batch.result.succeeded.some((item) => item.note === 'already_in_approval') && (
            <Typography.Text
              type="secondary"
              data-testid="stream-batch-idempotent-hint"
              style={{ display: 'block' }}
            >
              其中 {batch.result.succeeded.filter((item) => item.note === 'already_in_approval').length}{' '}
              条本来就在审批中（幂等命中 · 本次**未**提交）。
            </Typography.Text>
          )}
          {batch.result.warning && (
            <Alert
              type="warning"
              showIcon
              message={batch.result.warning}
              data-testid="stream-batch-warning"
              style={{ marginBottom: 8 }}
            />
          )}
          {batch.result.failed.length > 0 && (
            <>
              <ul data-testid="stream-batch-failures">
                {batch.result.failed.map((f) => (
                  <li key={f.stream_id} data-testid={`stream-batch-failure-${f.stream_id}`}>
                    {f.stream_id}：{f.reason}
                    {f.detail ? `（${f.detail}）` : ''}
                  </li>
                ))}
              </ul>
              {/* ⚠️ **关闭提示**（P9B-4 · TODO-116 落地后改写）：
                  失败清单**不再**随弹窗关闭而丢 ⇒ 提示改成「关掉也能重试」。
                  ⚠️ `data-testid` **保持不变**（既有测试断言它 ⇒ 改文案别改 testid）。 */}
              <Typography.Text
                type="secondary"
                data-testid="stream-batch-close-hint"
              >
                关闭弹窗后仍可用上方「只重试失败项」重试这 {batch.result.failed.length} 条。
              </Typography.Text>
            </>
          )}
        </Modal>
      )}

      {batchError && (
        <Alert
          type="error"
          showIcon
          message={batchError}
          data-testid="stream-batch-error"
          style={{ marginBottom: 16 }}
          closable
          onClose={() => setBatchError(null)}
        />
      )}

      <Modal
        open={deleteTarget !== null}
        destroyOnHidden
        title="删除物流"
        okText="确认删除"
        okButtonProps={{
          danger: true,
          loading: deleteTarget !== null && submittingId === deleteTarget.stream_id,
          'data-testid': 'stream-delete-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'stream-delete-cancel' }}
        onOk={() => void confirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      >
        <Typography.Paragraph>
          确认删除物流「{deleteTarget?.stream_name}」？此操作不可恢复。
        </Typography.Paragraph>
      </Modal>

      <Modal
        open={reviewTarget !== null}
        destroyOnHidden
        title={reviewTarget?.action === 'approve' ? '批准物流' : '拒绝物流'}
        okText={reviewTarget?.action === 'approve' ? '确认批准' : '确认拒绝'}
        okButtonProps={{
          danger: reviewTarget?.action === 'reject',
          disabled:
            reviewTarget?.action === 'reject' && reviewReason.trim().length === 0,
          loading:
            reviewTarget !== null && submittingId === reviewTarget.stream.stream_id,
          'data-testid': 'stream-review-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'stream-review-cancel' }}
        onOk={() => void confirmReview()}
        onCancel={() => {
          setReviewTarget(null);
          setReviewReason('');
        }}
      >
        {reviewTarget?.action === 'approve' ? (
          <Typography.Paragraph>
            确认批准物流「{reviewTarget?.stream.stream_name}」？
            {reviewTarget?.stream.approval_step != null
              && reviewTarget.stream.approval_step < reviewTarget.stream.approval_depth
              ? '批准后将进入下一审批环节。'
              : reviewTarget?.stream.pending_obsolete_reason
                ? '批准后物流将作废。'
                : '批准后状态变为已审核。'}
          </Typography.Paragraph>
        ) : (
          <>
            <Typography.Paragraph>
              确认拒绝物流「{reviewTarget?.stream.stream_name}」？
              {reviewTarget?.stream.pending_obsolete_reason
                ? '拒绝后物流恢复原状态。'
                : ''}
              请填写拒绝原因。
            </Typography.Paragraph>
            <Input.TextArea
              data-testid="stream-reject-reason"
              value={reviewReason}
              onChange={(e) => setReviewReason(e.target.value)}
              placeholder="拒绝原因（必填）"
              maxLength={500}
              rows={3}
            />
          </>
        )}
      </Modal>

      <Modal
        open={obsoleteTarget !== null}
        destroyOnHidden
        title="提交作废校审"
        okText="提交校审"
        okButtonProps={{
          disabled: obsoleteReason.trim().length === 0,
          loading: obsoleteTarget !== null && submittingId === obsoleteTarget.stream_id,
          'data-testid': 'stream-obsolete-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'stream-obsolete-cancel' }}
        onOk={() => void confirmObsolete()}
        onCancel={() => {
          setObsoleteTarget(null);
          setObsoleteReason('');
        }}
      >
        <Typography.Paragraph>
          确认提交作废物流「{obsoleteTarget?.stream_name}」的校审？提交后进入审批中，
          审批通过后才会作废，请填写作废原因。
        </Typography.Paragraph>
        <Input.TextArea
          data-testid="stream-obsolete-reason"
          value={obsoleteReason}
          onChange={(e) => setObsoleteReason(e.target.value)}
          placeholder="作废原因（必填）"
          maxLength={500}
          rows={3}
        />
      </Modal>
    </div>
  );
}

export default StreamListPage;
