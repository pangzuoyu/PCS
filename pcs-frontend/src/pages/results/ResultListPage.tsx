/**
 * ResultListPage —— 通用结果列表页（P9B-1 · SPEC §6.21）。
 *
 * **一个页面 + 6 个模块描述符** ⇒ 6 张结果表的差异（路径 / 主键 / 字段）
 * 全在 `resultModules.ts` 里，**页面不硬编码任何字段**。
 *
 * ## 三条纪律
 *
 * 1. **编辑按钮在渲染时就禁用**（RF-7）：`sign_status` 不在
 *    `DRAFT` / `CHANGE_PENDING` 的行**点都点不动** —— 否则用户进了编辑态
 *    才发现不能改。
 * 2. **保存后就地更新本地 state**（RF-1 + 补充 2）：**不重拉整个列表**
 *    （浪费请求，还会让滚动位置与分页跳变）。
 * 3. **禁用原因要分类**（RF-12）：「状态不可编辑」与「无基线（联系管理员）」
 *    是**两回事**，混同会让用户找错人。
 */
import { useEffect, useState } from 'react';
import { Button, Space, Table, Tooltip } from 'antd';
import type { ColumnsType } from 'antd/es/table';

import { PageHeader } from '../../components/common/PageHeader';
import { HashBadge } from '../../components/common/HashBadge';
import { StateBadge } from '../../components/common/StateBadge';
import { NumericCell } from '../../components/common/NumericCell';
import { recordsApi } from '../../api/records';
import { useEditBaseline, isRowEditable } from '../../hooks/useEditBaseline';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useAuth } from '../../store/auth';
import { ScopeNotice } from '../../components/common/ScopeNotice';
import { ResultEditDrawer } from './ResultEditDrawer';
import { RecordDetailDrawer } from './RecordDetailDrawer';
import { ChangeNoticeAction } from './ChangeNoticeAction';
import { metaApi } from '../../api/meta';
import type { CommonResultRow, ResultModule } from './resultModules';

/** 行 = 公共字段 + 该模块自己的字段（主键名逐模块不同 ⇒ 只能动态取）。 */
type ResultRow = CommonResultRow & Record<string, unknown>;

interface Props {
  module: ResultModule;
}

/**
 * 每行的 [编辑] 按钮 —— **单独一个组件**。
 *
 * ⚠️ **必须**是独立组件：基线 hook 不能在 `map()` 里调（React 规则）。
 */
function ResultEditButton({
  row,
  onEdit,
}: {
  row: ResultRow;
  onEdit: (row: ResultRow) => void;
}): JSX.Element {
  const baseline = useEditBaseline({
    record_hash: row.record_hash,
    updated_at: row.updated_at,
    canEdit: isRowEditable(row.sign_status),
  });

  const reason =
    baseline.reason === 'no-permission'
      ? `当前状态 ${row.sign_status ?? '未知'} 不可编辑`
      : baseline.reason === 'no-baseline'
        ? '该记录缺少并发校验基线，无法安全编辑，请联系管理员'
        : undefined;

  return (
    <Tooltip title={reason}>
      {/* ⚠️ **必须套一层 `<span>`**：antd 的 Tooltip 挂在**禁用**按钮上
       * **不会弹出**（禁用元素不派发鼠标事件）⇒ 用户看不到「为什么不能编辑」
       * ⇒ RF-12 的「禁用原因可区分」就白做了。 */}
      <span>
        <Button
          size="small"
          disabled={baseline.disabled}
          data-testid="result-edit-button"
          onClick={() => onEdit(row)}
        >
          编辑
        </Button>
      </span>
    </Tooltip>
  );
}

export function ResultListPage({ module }: Props): JSX.Element {
  const [records, setRecords] = useState<ResultRow[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [loading, setLoading] = useState(false);
  const [editing, setEditing] = useState<ResultRow | null>(null);
  /** 详情抽屉打开的那一行（P9B-2 · T5 · SPEC §7.19.1）。 */
  const [detail, setDetail] = useState<ResultRow | null>(null);
  /**
   * 「建单 / 作废」允许的角色（来自 `meta/state-machine` 的 `INITIATE_CHANGE`）。
   *
   * ⚠️ **页面取一次**（不是每行一次）⇒ 行内按钮也能做**角色闸**（RF-1：
   * 角色不够 ⇒ 禁用 + 写明原因，别让用户点了吃 403）。
   * ⚠️ `null` = 还没取到 ⇒ **不禁用**（不猜）⇒ 后端 403 兜底。
   */
  const [initiateChangeRoles, setInitiateChangeRoles] = useState<string[] | null>(null);
  /** 动作成功后**重拉列表**（状态变了 ⇒ 按钮必须跟着变）。 */
  const [reloadToken, setReloadToken] = useState(0);

  // ⚠️ **项目作用域**（批 A3 · T1-c）⇒ ⇒ ⇒ 真 project id（不是占位）
  const { projectId, error: scopeError } = useProjectScope();
  const role = useAuth((s) => s.role);
  const reviewerOnly =
    role === 'CHECKER' || role === 'REVIEWER' || role === 'APPROVER';

  useEffect(() => {
    let cancelled = false;
    // ⚠️ meta **只拉一次**（页面级）⇒ 行内按钮的角色闸不产生 N+1
    void metaApi
      .stateMachine()
      .then((r) => {
        if (cancelled) return;
        const t = r.transitions.find((x) => x.action === 'INITIATE_CHANGE');
        setInitiateChangeRoles(t ? [...t.allowed_roles] : null);
      })
      .catch(() => {
        // ⚠️ 拉不到 ⇒ **不禁用**（前端不知道 ⇒ 不猜）⇒ 后端 403 兜底
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    // ⚠️ **没有作用域 ⇒ 零请求**（不是发占位 id ⇒ 那是生产上的 404）
    if (!projectId) return;
    let cancelled = false;
    setLoading(true);
    // ⚠️ 换模块时**先清空**旧行：否则会短暂渲染「上一模块的行 + 本模块的
    // 主键名」⇒ 主键取不到 ⇒ React 重复 key 警告 + 表格显示错模块的数据。
    setRecords([]);
    void recordsApi
      .list<ResultRow>(module.base, {
        project_id: projectId,
        limit: pageSize,
        offset: (page - 1) * pageSize,
      })
      .then((res) => {
        if (cancelled) return;
        setRecords(res.items ?? []);
        setTotal(res.total ?? 0);
      })
      .catch(() => {
        if (!cancelled) {
          setRecords([]);
          setTotal(0);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [module.base, page, pageSize, reloadToken, projectId]);

  /**
   * 变更动作成功后**就地更新**行的 `sign_status`（不重拉列表）。
   *
   * ⚠️ 必须更新：状态不变 ⇒ 按钮还停在旧状态 ⇒ 用户能对同一条记录连点两次
   * ⇒ 第二次必 409。
   */
  function onStatusChanged(recordId: string, nextStatus: string): void {
    setRecords((prev) =>
      prev.map((r) =>
        String(r[module.pk]) === recordId ? { ...r, sign_status: nextStatus } : r,
      ),
    );
  }

  // ⚠️ 保存成功后**就地更新**本地 state（不重拉列表）：只改 `record_hash`
  // ⇒ 下一次保存带的是**新**基线（RF-1）。
  function onSaved(updated: { record_hash: string }): void {
    setRecords((prev) =>
      prev.map((r) =>
        String(r[module.pk]) === String(editing?.[module.pk])
          ? { ...r, record_hash: updated.record_hash }
          : r,
      ),
    );
  }

  /**
   * 详情抽屉对应的**当前行**（列表里的，不是打开时的快照）。
   *
   * ⚠️ 动作成功后重拉列表 ⇒ 抽屉里的状态徽章与按钮**跟着更新**（否则用户
   * 会对同一条记录连点两次 ⇒ 第二次必 409）。
   */
  const detailRow = detail
    ? records.find((r) => String(r[module.pk]) === String(detail[module.pk]))
    : undefined;

  const columns: ColumnsType<ResultRow> = module.columns.map((field) => ({
    title: field.label,
    dataIndex: field.key,
    key: field.key,
    render: (value: unknown) => {
      if (field.key === 'record_hash') {
        return value ? <HashBadge hash={String(value)} /> : '—';
      }
      if (field.key === 'sign_status') {
        // ⚠️ `StateBadge` 的 `module` 省略 ⇒ 按 CONFIG（9 态全集）处理。
        return value ? <StateBadge status={value as never} /> : '—';
      }
      if (field.kind === 'number') {
        return (
          <NumericCell
            value={typeof value === 'number' ? value : null}
            unit={field.unit}
            precision={field.precision}
          />
        );
      }
      return value === undefined || value === null || value === '' ? '—' : String(value);
    },
  }));

  columns.push({
    title: '操作',
    key: '__actions',
    render: (_: unknown, row: ResultRow) => (
      <Space size="small">
        <Button
          size="small"
          data-testid="result-detail-button"
          onClick={() => setDetail(row)}
        >
          详情
        </Button>
        {!reviewerOnly && <ResultEditButton row={row} onEdit={setEditing} />}
        {/* ⚠️ 变更动作**按状态只给一个**（见 ChangeNoticeAction 的说明） */}
        {!reviewerOnly && (
          <ChangeNoticeAction
            module={module}
            row={row}
            allowedRoles={initiateChangeRoles}
            onStatusChange={onStatusChanged}
          />
        )}
      </Space>
    ),
  });

  return (
    <div data-testid="result-list-page" data-module={module.recordType}>
      <PageHeader title={module.title} actions={<span />} />
      {/* ⚠️ **没有项目作用域 ⇒ 不渲染表格**（列表要 project_id ⇒
          拿不到就**不发**请求，不是发占位 id）。 */}
      {scopeError && <ScopeNotice error={scopeError} />}
      {projectId && (
      <Table<ResultRow>
        // ⚠️ 主键取不到时**用整行内容兜底**（不产生重复 key）：
        // 正常路径下每个模块的行都带自己的主键；取不到只可能是「状态里
        // 混进了别的模块的行」（见 routeWrappers 的 `key` 注释）。
        // ⚠️ **不用行号兜底**：antd 5.29 起 `rowKey` 函数的 `index` 参数
        // 已弃用（控制台报错），而且它**本来就不保证稳定**。
        rowKey={(row) => String(row[module.pk] ?? JSON.stringify(row))}
        columns={columns}
        dataSource={records}
        loading={loading}
        scroll={{ x: 'max-content' }}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          onChange: (p, ps) => {
            setPage(p);
            setPageSize(ps);
          },
        }}
      />
      )}
      {editing && (
        <ResultEditDrawer
          open
          module={module}
          record={editing}
          onClose={() => setEditing(null)}
          onSaved={onSaved}
        />
      )}
      {/* ⚠️ **key 必须带 recordType + recordId**（RF-13）：换记录 = 整块重建
          ⇒ 不残留上一条的内容（P9B-1 的 bug-2043 同形）。 */}
      {detail && (
        <RecordDetailDrawer
          key={`${module.recordType}:${String(detail[module.pk])}`}
          module={module.recordType}
          recordId={String(detail[module.pk])}
          // ⚠️ 用**列表里的当前行**（不是打开时的快照）⇒ 动作成功后重拉列表
          //    ⇒ 抽屉里的状态徽章与按钮**跟着更新**。
          record={detailRow ?? detail}
          onClose={() => setDetail(null)}
          onDone={() => setReloadToken((t) => t + 1)}
        />
      )}
    </div>
  );
}
