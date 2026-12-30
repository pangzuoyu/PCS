/**
 * PSV 批 A 计算页共用组件：记录表格 / 公式溯源标签 / 键值表。
 */
import { Table, Tag } from 'antd';
import type { ColumnsType } from 'antd/es/table';

import type { PsvRecordMeta } from './psvCalcUtils';

export type { PsvRecordMeta, SavedInfo } from './psvCalcUtils';

/** 结果记录表（位号 / 状态 / 可选结果列 / 创建时间 / record_hash）。 */
export function PsvRecordsTable<T extends PsvRecordMeta>({
  rows,
  loading,
  extraColumns = [],
  testId,
}: {
  rows: T[];
  loading?: boolean;
  extraColumns?: ColumnsType<T>;
  testId: string;
}): JSX.Element {
  const columns: ColumnsType<T> = [
    { title: '位号', dataIndex: 'tag_number', key: 'tag_number' },
    {
      title: '状态',
      dataIndex: 'sign_status',
      key: 'sign_status',
      render: (v: string) => <Tag>{v}</Tag>,
    },
    ...extraColumns,
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (v: string | null | undefined) =>
        v ? v.slice(0, 19).replace('T', ' ') : '—',
    },
    {
      title: 'record_hash',
      dataIndex: 'record_hash',
      key: 'record_hash',
      render: (v: string | null | undefined) => v ?? '—',
    },
  ];
  return (
    <div data-testid={testId}>
      <Table<T>
        size="small"
        rowKey="id"
        loading={loading}
        dataSource={rows}
        columns={columns}
        pagination={false}
      />
    </div>
  );
}

/** 公式溯源标签组。 */
export function PsvFormulaRef({
  testId,
  value,
}: {
  testId: string;
  value: Record<string, unknown> | null | undefined;
}): JSX.Element | null {
  if (!value || Object.keys(value).length === 0) return null;
  return (
    <div style={{ marginTop: 8 }} data-testid={testId}>
      {Object.entries(value).map(([k, v]) => (
        <Tag key={k}>
          {k}: {typeof v === 'number' ? v.toFixed(4) : String(v)}
        </Tag>
      ))}
    </div>
  );
}

/** 键值表（结果明细）。 */
export function PsvKeyValueTable({
  rows,
  testId,
}: {
  rows: Array<{ key: string; label: string; value: string }>;
  testId: string;
}): JSX.Element {
  return (
    <div data-testid={testId} style={{ marginTop: 12 }}>
      <Table
        size="small"
        pagination={false}
        rowKey="key"
        dataSource={rows}
        columns={[
          { title: '指标', dataIndex: 'label', key: 'label' },
          { title: '数值', dataIndex: 'value', key: 'value' },
        ]}
      />
    </div>
  );
}
