/**
 * PendingApprovalsPage —— 计算类记录的「待审核」汇总队列。
 *
 * 各计算模块（BEDD、冷却塔、过滤器、火炬、明渠、湿空气以及没有独立列表页的
 * 闪蒸/管道/泵/容器等）的待审批记录统一由 `GET /records/pending-approvals`
 * 返回；本页只负责发现与打开审批动作（复用 `RecordActions`）。
 */
import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Drawer, Space, Table, Typography } from 'antd';
import type { ColumnsType } from 'antd/es/table';

import { PageHeader } from '../../components/common/PageHeader';
import { RecordActions } from '../../components/common/RecordActions';
import { StateBadge } from '../../components/common/StateBadge';
import { ScopeNotice } from '../../components/common/ScopeNotice';
import { useProjectScope } from '../../hooks/useProjectScope';
import {
  recordActionsApi,
  type PendingApprovalItem,
} from '../../api/recordActions';
import type { RecordActionModule } from '../../api/records';
import type { RecordSignStatus } from '../../types/records';

const RECORD_TYPE_LABEL: Record<string, string> = {
  BeddRevision: 'BEDD 版本',
  CoolingTowerResult: '冷却塔结果',
  FiltrationResult: '过滤结果',
  FlareSystemResult: '火炬系统结果',
  OpenChannelResult: '明渠结果',
  PsychroResult: '湿空气结果',
  PmsItem: 'PMS 规格',
  PipingResult: '管道计算',
  PipeNetworkResult: '管网结果',
  PumpResult: '泵计算',
  VesselResult: '容器计算',
  SepEquipResult: '分离设备',
  CvResult: '控制阀',
  RestrictionResult: '限流孔板结果',
  PsvResult: '安全阀',
  ReliefResult: '泄放结果',
  ColumnSizingResult: '塔器尺寸结果',
  MixerResult: '混合器结果',
  ThermosiphonCirculationResult: '热虹吸循环结果',
  FlashResult: '闪蒸',
  HeatingValueResult: '气体热值',
  HeatResult: '换热器',
  UtilityHeatExchange: '公用工程换热',
  BreathingValveResult: '呼吸阀选型',
  Api2000NormalVentingResult: 'API2000 正常呼吸',
  Api2000WettedAreaResult: 'API2000 润湿面积',
  Api2000EmergencyResult: 'API2000 紧急泄放',
  As1210OverpressureResult: 'AS1210 超压',
  LineSizingResult: '单相管线水力计算',
  LinkedLineSizingResult: '串联管线水力计算',
  EatonHoldupResult: 'Eaton 持液率',
  CunliffeSlugCatcherResult: 'Cunliffe 集液器',
  Api14eErosionResult: 'API14E 冲蚀速度',
  Api14ePressureDropResult: 'API14E 压降',
  SalamaVenkateshErosionResult: 'Salama-Venkatesh 冲蚀速度',
  Api14ePipeSizeResult: 'API14E 最小管径',
  Api14ePipeChainResult: 'API14E 选径链',
  BeggsBrillHoldupResult: 'Beggs-Brill 持液率',
  WallThicknessSeamlessResult: '无缝管壁厚',
  WallThicknessWeldedResult: '焊接管壁厚',
  SurgePressureResult: '浪涌压力',
  ThreePhaseSeparatorResult: '三相分离器',
  As2360LimitResult: 'AS2360 Limit',
  As2360SizingResult: 'AS2360 Sizing',
  RestrictionHemResult: '限流装置 HEM',
  TowerCurveResult: '冷却塔特性曲线',
};

const ROLE_LABEL: Record<string, string> = {
  DESIGNER: '设计',
  CHECKER: '校对',
  REVIEWER: '审核',
  APPROVER: '批准',
  SYSTEM_ADMIN: '系统管理员',
  PROCESS_CONTROLLER: '工艺控制',
  DATA_ADMIN: '数据管理员',
};

function formatTime(value: string | null | undefined): string {
  if (!value) return '—';
  return value.slice(0, 19).replace('T', ' ');
}

export function PendingApprovalsPage(): JSX.Element {
  const { projectId, error: scopeError } = useProjectScope();
  const [items, setItems] = useState<PendingApprovalItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<PendingApprovalItem | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  const load = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await recordActionsApi.pendingApprovals(projectId);
      setItems(res.items ?? []);
      setTotal(res.total ?? 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : '待审核列表加载失败');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void load();
  }, [load, reloadToken]);

  const columns: ColumnsType<PendingApprovalItem> = [
    {
      title: '记录类型',
      dataIndex: 'record_type',
      render: (value: string) => RECORD_TYPE_LABEL[value] ?? value,
    },
    {
      title: '标识',
      dataIndex: 'identifier',
      render: (value: string | null) => value || '—',
    },
    {
      title: '状态',
      dataIndex: 'sign_status',
      render: (value: string) => (
        <StateBadge status={value as RecordSignStatus} module="CONFIG" />
      ),
    },
    {
      title: '审批进度',
      key: 'approval',
      render: (_, row) => `${row.approval_step ?? 1}/${row.approval_depth ?? 1}`,
    },
    {
      title: '待批角色',
      dataIndex: 'approval_role',
      render: (value: string | null) =>
        value ? (ROLE_LABEL[value] ?? value) : '—',
    },
    {
      title: '更新时间',
      dataIndex: 'updated_at',
      render: (value: string | null, row) => formatTime(value ?? row.created_at),
    },
    {
      title: '操作',
      key: '__actions',
      render: (_, row) => (
        <Button
          size="small"
          data-testid="pending-approval-open"
          onClick={() => setSelected(row)}
        >
          审核
        </Button>
      ),
    },
  ];

  return (
    <div data-testid="pending-approvals-page">
      <PageHeader
        title="计算待审核"
        actions={
          <Button
            data-testid="pending-approvals-refresh"
            onClick={() => setReloadToken((t) => t + 1)}
          >
            刷新
          </Button>
        }
      />
      {scopeError && <ScopeNotice error={scopeError} />}
      {error ? (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 16 }}
          data-testid="pending-approvals-error"
          message="待审核列表加载失败"
          description={error}
        />
      ) : null}
      {projectId && (
        <>
          <Typography.Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
            共 {total} 条待处理记录
          </Typography.Text>
          <Table<PendingApprovalItem>
            rowKey={(row) => `${row.record_type}:${row.record_id}`}
            columns={columns}
            dataSource={items}
            loading={loading}
            pagination={false}
            scroll={{ x: 'max-content' }}
          />
        </>
      )}
      <Drawer
        title={
          selected
            ? `${RECORD_TYPE_LABEL[selected.record_type] ?? selected.record_type} · ${selected.identifier ?? selected.record_id}`
            : '审核'
        }
        open={selected !== null}
        width={560}
        onClose={() => setSelected(null)}
        destroyOnHidden
      >
        {selected && projectId ? (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <RecordActions
              module={selected.record_type as RecordActionModule}
              recordId={selected.record_id}
              signStatus={selected.sign_status}
              projectId={projectId}
              onDone={() => {
                setSelected(null);
                setReloadToken((t) => t + 1);
              }}
            />
          </Space>
        ) : null}
      </Drawer>
    </div>
  );
}
