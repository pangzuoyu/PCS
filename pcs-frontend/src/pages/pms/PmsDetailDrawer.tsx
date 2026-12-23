/**
 * PMS 等级明细 Drawer：查看 / 编辑等级头（SERVICE/C.A./PWHT/BRANCH TABLE）、
 * P-T 组合表与按组划分的组件明细。索引由这些明细实时计算。
 */
import { useEffect, useState } from 'react';
import { Alert, Button, Drawer, Input, Space, Table, Typography } from 'antd';

import type {
  PmsComponent,
  PmsItemDetail,
  PmsPTRating,
  PmsSpec,
} from '../../api/pms';
import type { StrictColumns } from '../../types/strictColumns';

type ComponentGroup = PmsComponent['group'];
type ComponentField = Exclude<keyof PmsComponent, 'group'>;

const GROUP_ORDER: ComponentGroup[] = [
  'PIPE',
  'FITTING',
  'FLANGE',
  'GASKET',
  'BOLT',
  'VALVE',
  'OTHER',
];

const GROUP_LABEL: Record<ComponentGroup, string> = {
  PIPE: '管道 PIPE',
  FITTING: '管件 FITTING',
  FLANGE: '法兰 FLANGE',
  GASKET: '垫片 GASKET',
  BOLT: '螺栓 BOLT',
  VALVE: '阀门 VALVE',
  OTHER: '其他 OTHER',
};

const GROUP_FIELDS: Record<ComponentGroup, ComponentField[]> = {
  PIPE: ['item', 'nom_size', 'material', 'produce', 'end_type', 'type_or_thk', 'standard', 'note'],
  FITTING: ['item', 'nom_size', 'material', 'produce', 'end_type', 'type_or_thk', 'standard', 'note'],
  FLANGE: ['item', 'nom_size', 'material', 'grade', 'type_or_thk', 'face', 'standard', 'note'],
  GASKET: ['item', 'nom_size', 'material', 'grade', 'type_or_thk', 'face', 'standard', 'note'],
  BOLT: ['item', 'nom_size', 'material', 'grade', 'type_or_thk', 'face', 'standard', 'note'],
  VALVE: ['item', 'nom_size', 'body_trim', 'grade', 'end_type', 'type_or_thk', 'valve_no', 'standard', 'note'],
  OTHER: ['item', 'nom_size', 'material', 'grade', 'end_type', 'type_or_thk', 'face', 'standard', 'note'],
};

const FIELD_LABEL: Record<ComponentField, string> = {
  item: 'ITEM',
  nom_size: 'NOM. SIZE',
  material: 'MATERIAL',
  grade: 'CLASS',
  end_type: 'END',
  type_or_thk: 'THK/TYPE',
  face: 'FACE',
  body_trim: 'BODY/TRIM',
  valve_no: 'VAL. NO',
  produce: 'PRODUCE',
  standard: 'REF. NO',
  note: 'NOTE',
};

function emptyPmsSpec(): PmsSpec {
  return {
    source_file: '',
    class_no: '',
    service: '',
    corrosion_allowance: '',
    pwht: '',
    branch_table: '',
    pt_rating: [],
    components: [],
    notes: [],
  };
}

function emptyComponent(group: ComponentGroup): PmsComponent {
  return {
    group,
    item: '',
    nom_size: '',
    material: '',
    grade: '',
    end_type: '',
    type_or_thk: '',
    face: '',
    body_trim: '',
    valve_no: '',
    produce: '',
    standard: '',
    note: '',
  };
}

interface Props {
  open: boolean;
  detail: PmsItemDetail | null;
  loading: boolean;
  editable: boolean;
  saving: boolean;
  onClose: () => void;
  onSave: (spec: PmsSpec) => void;
}

export function PmsDetailDrawer({
  open,
  detail,
  loading,
  editable,
  saving,
  onClose,
  onSave,
}: Props): JSX.Element {
  const [spec, setSpec] = useState<PmsSpec>(emptyPmsSpec);

  useEffect(() => {
    if (detail) {
      setSpec({ ...emptyPmsSpec(), ...detail.spec_json });
    }
  }, [detail]);

  function updateSpec(patch: Partial<PmsSpec>): void {
    setSpec((prev) => ({ ...prev, ...patch }));
  }

  function updatePT(index: number, patch: Partial<PmsPTRating>): void {
    const next = (spec.pt_rating ?? []).map((row, i) =>
      i === index ? { ...row, ...patch } : row,
    );
    updateSpec({ pt_rating: next });
  }

  function addPT(): void {
    updateSpec({ pt_rating: [...(spec.pt_rating ?? []), { temp: '', pressure: '' }] });
  }

  function removePT(index: number): void {
    updateSpec({ pt_rating: (spec.pt_rating ?? []).filter((_, i) => i !== index) });
  }

  function updateComponent(index: number, field: ComponentField, value: string): void {
    const next = (spec.components ?? []).map((comp, i) =>
      i === index ? { ...comp, [field]: value } : comp,
    );
    updateSpec({ components: next });
  }

  function addComponent(group: ComponentGroup): void {
    updateSpec({ components: [...(spec.components ?? []), emptyComponent(group)] });
  }

  function removeComponent(index: number): void {
    updateSpec({
      components: (spec.components ?? []).filter((_, i) => i !== index),
    });
  }

  const components = spec.components ?? [];
  const ptRating = spec.pt_rating ?? [];
  const ptRows = ptRating.map((row, index) => ({ ...row, _key: index }));

  const ptColumns: StrictColumns<PmsPTRating & { _key: number }> = [
    {
      title: 'TEMP. °C',
      dataIndex: 'temp',
      render: (v: string, _row, idx) =>
        editable ? (
          <Input
            size="small"
            value={v}
            data-testid={`pms-pt-${idx}-temp`}
            onChange={(e) => updatePT(idx, { temp: e.target.value })}
          />
        ) : (
          v
        ),
    },
    {
      title: 'PRESS. MPa',
      dataIndex: 'pressure',
      render: (v: string, _row, idx) =>
        editable ? (
          <Input
            size="small"
            value={v}
            data-testid={`pms-pt-${idx}-pressure`}
            onChange={(e) => updatePT(idx, { pressure: e.target.value })}
          />
        ) : (
          v
        ),
    },
    ...(editable
      ? [
          {
            title: '操作',
            key: 'op',
            width: 80,
            render: (_v: unknown, _row: PmsPTRating, idx: number) => (
              <Button
                size="small"
                danger
                data-testid={`pms-pt-${idx}-remove`}
                onClick={() => removePT(idx)}
              >
                删除
              </Button>
            ),
          },
        ]
      : []),
  ];

  function headerField(label: string, field: keyof PmsSpec, testId: string): JSX.Element {
    const value = String(spec[field] ?? '');
    return (
      <div style={{ marginBottom: 8 }}>
        <Typography.Text type="secondary" style={{ marginRight: 8 }}>
          {label}
        </Typography.Text>
        {editable ? (
          <Input
            size="small"
            style={{ width: 280 }}
            value={value}
            data-testid={testId}
            onChange={(e) => updateSpec({ [field]: e.target.value })}
          />
        ) : (
          <Typography.Text>{value || '—'}</Typography.Text>
        )}
      </div>
    );
  }

  function renderGroup(group: ComponentGroup): JSX.Element {
    const indexes = components
      .map((comp, index) => ({ comp, index }))
      .filter(({ comp }) => comp.group === group)
      .map(({ index }) => index);
    const rows = indexes.map((index) => ({ ...components[index], _index: index }));
    const cols: StrictColumns<(typeof rows)[number]> = [
      ...GROUP_FIELDS[group].map((field) => ({
        title: FIELD_LABEL[field],
        dataIndex: field,
        width: field === 'item' ? 170 : 120,
        render: (v: string, row: (typeof rows)[number]) =>
          editable ? (
            <Input
              size="small"
              value={v}
              data-testid={`pms-comp-${row._index}-${field}`}
              onChange={(e) => updateComponent(row._index, field, e.target.value)}
            />
          ) : (
            v || '—'
          ),
      })),
      ...(editable
        ? [
            {
              title: '操作',
              key: 'op',
              width: 70,
              fixed: 'right' as const,
              render: (_v: unknown, row: (typeof rows)[number]) => (
                <Button
                  size="small"
                  danger
                  data-testid={`pms-comp-${row._index}-remove`}
                  onClick={() => removeComponent(row._index)}
                >
                  删除
                </Button>
              ),
            },
          ]
        : []),
    ];
    return (
      <div key={group} style={{ marginBottom: 16 }}>
        <Space style={{ marginBottom: 6 }}>
          <Typography.Text strong>{GROUP_LABEL[group]}</Typography.Text>
          {editable ? (
            <Button
              size="small"
              data-testid={`pms-group-add-${group}`}
              onClick={() => addComponent(group)}
            >
              添加组件
            </Button>
          ) : null}
        </Space>
        <Table
          rowKey={(row) => `${group}-${row._index}`}
          columns={cols}
          dataSource={rows}
          pagination={false}
          size="small"
          scroll={{ x: 'max-content' }}
          locale={{ emptyText: '暂无组件' }}
        />
      </div>
    );
  }

  return (
    <Drawer
      open={open}
      title={detail ? `等级明细 · ${detail.pms_no}` : '等级明细'}
      width={960}
      onClose={onClose}
      destroyOnHidden
      data-testid="pms-detail-drawer"
      extra={
        editable ? (
          <Space>
            <Button onClick={onClose}>取消</Button>
            <Button
              type="primary"
              loading={saving}
              data-testid="pms-detail-save"
              onClick={() => onSave(spec)}
            >
              保存明细
            </Button>
          </Space>
        ) : null
      }
    >
      {loading ? <Typography.Text>加载中…</Typography.Text> : null}
      {!loading && detail ? (
        <>
          {!editable ? (
            <Alert
              type="info"
              showIcon
              style={{ marginBottom: 12 }}
              message="当前状态只读：只有 DRAFT 等级可以编辑明细"
            />
          ) : null}
          <Typography.Title level={5}>等级头信息</Typography.Title>
          {headerField('SERVICE（适用流体）', 'service', 'pms-spec-service')}
          {headerField('C.A.（腐蚀裕量）', 'corrosion_allowance', 'pms-spec-ca')}
          {headerField('PWHT', 'pwht', 'pms-spec-pwht')}
          {headerField('BRANCH TABLE', 'branch_table', 'pms-spec-branch')}
          {spec.source_file ? (
            <Typography.Paragraph type="secondary">
              来源文件：{spec.source_file}
            </Typography.Paragraph>
          ) : null}

          <Space style={{ marginTop: 8, marginBottom: 6 }}>
            <Typography.Title level={5} style={{ margin: 0 }}>
              P.-T. RATING
            </Typography.Title>
            {editable ? (
              <Button size="small" data-testid="pms-pt-add" onClick={addPT}>
                添加温度压力点
              </Button>
            ) : null}
          </Space>
          <Table
            rowKey={(row) => String(row._key)}
            columns={ptColumns}
            dataSource={ptRows}
            pagination={false}
            size="small"
            locale={{ emptyText: '暂无 P-T 组合' }}
          />

          {GROUP_ORDER.map((group) => renderGroup(group))}

          {(spec.notes ?? []).length > 0 ? (
            <>
              <Typography.Title level={5}>NOTE</Typography.Title>
              {(spec.notes ?? []).map((note, idx) => (
                <Typography.Paragraph key={idx} style={{ marginBottom: 4 }}>
                  {note}
                </Typography.Paragraph>
              ))}
            </>
          ) : null}
        </>
      ) : null}
    </Drawer>
  );
}

export default PmsDetailDrawer;
