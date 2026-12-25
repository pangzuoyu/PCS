/**
 * EquipmentListPage — 设备台账（SPEC §7.13 · **P10-C · T3 新建**）。
 *
 * ## 为什么此前**没有**这一页
 *
 * 后端有 `GET /api/v1/equipment-list`（`app/api/v1/equip_list.py`）· 种子也造了
 * 设备（`P-101A/B`）⇒ ⇒ 但前端**没有任何组件消费它**
 * ⇒ ⇒ 「设备一览」页（`/config/asset-list`）列的是 **`ConfigAsset`（配置资产**
 * —— 公式 / 模板 / 系数表）⇒ ⇒ **不是**设备台账
 * ⇒ ⇒ 两条「设备」概念在 UI 上**只有一条可见** ⇒ ⇒ TODO-157。
 *
 * ⇒ ⇒ 现在：补这一页 ⇒ ⇒ 「设备台账」这条线前端**有入口**了。
 *
 * ## 列清单（**以契约为准**）
 *
 * 契约 `EquipListResponse` 有 18 个字段 ⇒ ⇒ 本页列的是其中**有值的那几个**
 * ⇒ ⇒ ⚠️ SPEC §7.13 的列表里还有「**包号**」「**单元**」「**计算状态**」
 * 三列 ⇒ ⇒ 契约里**没有**这三个字段 ⇒ ⇒ **不编**（编出来 = 幽灵列）
 * ⇒ ⇒ **登记 SPEC 修订**（见本批的 NOTE）。
 */
import { useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Descriptions,
  Empty,
  Input,
  Modal,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import { useNavigate } from 'react-router-dom';

import { StateBadge } from '../../components/common/StateBadge';
import { equipListApi } from '../../api/equipList';
import type { EquipListItem, EquipmentStatusCode } from '../../api/equipList';
import { beddApi } from '../../api/pms';
import type { ElectricalSpec } from '../bedd/UtilityEditors';
import { errorText } from '../../api/errors';
import EQUIPMENT_STATUS_LABELS from '../../constants/equipmentStatus.json';
import EQUIP_SOURCE_MODULES from '../../constants/equipSourceModules.json';
import { canPublish } from '../../constants/equipPublish';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useAuth } from '../../store/auth';
import type { RecordSignStatus } from '../../types/records';
import type { StrictColumns } from '../../types/strictColumns';

/**
 * 后端支持的**来源**词表 —— 真相源 `app/services/equip_list/source_modules.py`
 * 的 `SOURCE_MODULE_SPECS` ⇒ 前端清单落 JSON + 跨仓 AST 守卫
 * `tests/architecture/test_equip_source_modules.py`（TODO-350）。
 */
const SOURCE_OPTIONS = [
  { value: '', label: '全部来源' },
  ...EQUIP_SOURCE_MODULES.map((value) => ({ value, label: value })),
];

/**
 * 设备状态词表 —— **码值来自契约**（`EquipmentStatus` 组件）· **标签**来自
 * `src/constants/equipmentStatus.json`。
 *
 * ⚠️ **真相源是后端** `app/core/enums.py::EquipmentStatus`（N/E/D/M/F）
 * ⇒ ⇒ ⇒ 码值由**契约派生**（TODO-239②：后端把过滤参数枚举化 ⇒ 契约产出
 * 具名组件）⇒ ⇒ ⇒ 标签（中文）**留在前端 JSON** ⇒ ⇒ ⇒ 契约不承载中文语义。
 * ⇒ ⇒ ⇒ JSON 的**键集合**与后端枚举的一致性 ⇒ ⇒ ⇒ 由后端守卫
 * `tests/architecture/test_equipment_status_vocabulary.py` 逐条比对
 * ⇒ ⇒ ⇒ **两边漂移会红**（TODO-239①）⇒ ⇒ ⇒ 下面的 `as` 断言**有守卫背书**。
 *
 * ⚠️ 此前这里写死的是 **A/B/C/D** ⇒ ⇒ ⇒ 那是**另一套词表**
 * ⇒ ⇒ ⇒ 与后端**完全不同** ⇒ ⇒ ⇒ 筛出来的结果永远为空。
 */
const STATUS_CODES = Object.keys(EQUIPMENT_STATUS_LABELS) as EquipmentStatusCode[];

const STATUS_OPTIONS: { value: EquipmentStatusCode | ''; label: string }[] = [
  { value: '', label: '全部状态' },
  ...STATUS_CODES.map((value) => ({
    value,
    label: EQUIPMENT_STATUS_LABELS[value],
  })),
];

interface Props {
  /** 行点击回调（设备详情还没做 ⇒ 先把行标识带出去）。 */
  onSelect?: (row: EquipListItem) => void;
}

/**
 * ADR-0025 的「设备同步中」标记。
 *
 * ⚠️ **判据必须同时看两个事实**：
 * ① **设备**自己的 `sign_status`（本行已有）；
 * ② **来源记录**的 `sign_status`（后端新加的 `source_sign_status`）。
 *
 * ⇒ 只有「来源已变（STALE / CHANGE_PENDING / CHANGED）**且**设备仍 CHECKED」
 *   才是 ADR 说的**中间态** ⇒ ⇒ ⇒ 显示「同步中」。
 *
 * ⚠️ **不编造 5 分钟到期**：ADR-0025 承诺的 ≤5 分钟窗口**没有数据源**
 * （设备行上没有「上次同步时间」，来源侧也没有）⇒ ⇒ ⇒ **不按时间消失**。
 * ⇒ 「需重算」是另一回事：`actual_data_status == NEED_RECALC`（ADR-0025 §失败路径
 *   复用 `NEED_RECALC` 表达「需要重新计算/同步」）。
 */
const SYNCING_SOURCE_STATES: readonly RecordSignStatus[] = [
  'STALE',
  'CHANGE_PENDING',
  'CHANGED',
];

function syncTag(
  sourceSignStatus: RecordSignStatus | null | undefined,
  row: EquipListItem,
): JSX.Element {
  if (row.actual_data_status === 'NEED_RECALC') {
    return (
      <Tag color="warning" data-testid="equipment-sync-needs-recalc">
        需重算
      </Tag>
    );
  }
  if (
    sourceSignStatus &&
    SYNCING_SOURCE_STATES.includes(sourceSignStatus) &&
    row.sign_status === 'CHECKED'
  ) {
    return (
      <Tag color="processing" data-testid="equipment-sync-in-progress">
        同步中
      </Tag>
    );
  }
  return <Typography.Text type="secondary">—</Typography.Text>;
}

/**
 * 发布入口 —— **按角色隐藏**（批 3 · `TODO-312` · B3-1）。
 *
 * ⚠️ **单独一个组件**（本页**不**直接调 `useNavigate`）⇒ ⇒ ⇒ 无权时
 * **连 Router 上下文都不需要** ⇒ ⇒ ⇒ 本页在**没有 Router** 的地方渲染也不会炸。
 */
function PublishEntry(): JSX.Element {
  const nav = useNavigate();
  return (
    <Button
      data-testid="equipment-list-publish-entry"
      onClick={() => nav('/equipment-list/publish')}
    >
      发布设备表
    </Button>
  );
}

export function EquipmentListPage({ onSelect }: Props = {}): JSX.Element {
  const { projectId, projects, error: scopeError, loading: scopeLoading } = useProjectScope();
  const role = useAuth((s) => s.role);
  // ⚠️ **项目内角色**（`user_projects.role_in_project`）—— 全局角色表里**没有**
  //    `PROJECT_LEAD` ⇒ ⇒ ⇒ 只看全局角色 ⇒ 纯项目负责人被误判成无权。
  const roleInProject = useMemo(
    () => projects.find((p) => p.projectId === projectId)?.roleInProject ?? null,
    [projects, projectId],
  );
  const allowed = canPublish(role, roleInProject);
  const [typeFilter, setTypeFilter] = useState('');
  const [source, setSource] = useState('');
  // ⚠️ 类型 = **契约派生**的码值并集（不是裸 `string`）⇒ ⇒ ⇒ 非法状态码
  //    在**类型层**就传不出去（TODO-239②）。
  const [status, setStatus] = useState<EquipmentStatusCode | ''>('');
  const [rows, setRows] = useState<EquipListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [powerRow, setPowerRow] = useState<EquipListItem | null>(null);
  const [powerSpecs, setPowerSpecs] = useState<ElectricalSpec[]>([]);
  const [powerSpecsLoading, setPowerSpecsLoading] = useState(false);
  const [powerSaving, setPowerSaving] = useState(false);
  const [selectedSpecKey, setSelectedSpecKey] = useState<string | undefined>(undefined);

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    setLoading(true);
    equipListApi
      .list({ project_id: projectId, source_module: source || undefined, equipment_status: status || undefined, limit: 200 })
      .then((res) => {
        if (cancelled) return;
        setRows(res.items ?? []);
        setTotal(res.total ?? 0);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setRows([]);
        setError(errorText(err, '设备台账加载失败'));
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [projectId, source, status]);

  // ⚠️ **类型过滤是前端的** —— 后端 `GET /equipment-list` **没有** type_code 过滤
  // ⇒ ⇒ 不编一个后端不支持的参数 ⇒ ⇒ 客户端过滤（并在 UI 上标出来）。
  const filtered = useMemo(() => {
    const kw = typeFilter.trim().toLowerCase();
    if (!kw) return rows;
    return rows.filter(
      (r) =>
        (r.type_code ?? '').toLowerCase().includes(kw) ||
        (r.equipment_name ?? '').toLowerCase().includes(kw) ||
        (r.tag_number ?? '').toLowerCase().includes(kw),
    );
  }, [rows, typeFilter]);

  async function openPowerModal(row: EquipListItem): Promise<void> {
    setPowerRow(row);
    setSelectedSpecKey(row.power_reference?.electrical_spec_key ?? undefined);
    setPowerSpecs([]);
    if (!projectId) return;
    setPowerSpecsLoading(true);
    try {
      const res = await beddApi.get(projectId);
      const doc = (res.document ?? {}) as Record<string, unknown>;
      const utilities =
        doc.utilities && typeof doc.utilities === 'object'
          ? (doc.utilities as Record<string, unknown>)
          : {};
      const rawSpecs = utilities.electrical_specs;
      setPowerSpecs(Array.isArray(rawSpecs) ? (rawSpecs as ElectricalSpec[]) : []);
    } catch (err: unknown) {
      setPowerSpecs([]);
      message.warning(errorText(err, '未能读取 BEDD 电力规格定义'));
    } finally {
      setPowerSpecsLoading(false);
    }
  }

  async function savePowerReference(): Promise<void> {
    if (!powerRow) return;
    setPowerSaving(true);
    try {
      const updated = await equipListApi.setPowerReference(powerRow.equipment_id, {
        electrical_spec_key: selectedSpecKey ?? null,
      });
      setRows((prev) =>
        prev.map((item) => (item.equipment_id === updated.equipment_id ? updated : item)),
      );
      setPowerRow(null);
      message.success(
        selectedSpecKey ? `已引用电力规格 ${selectedSpecKey}` : '已清除动力配置引用',
      );
    } catch (err: unknown) {
      message.error(errorText(err, '动力配置保存失败'));
    } finally {
      setPowerSaving(false);
    }
  }

  const columns: StrictColumns<EquipListItem> = [
    {
      title: '位号',
      dataIndex: 'tag_number',
      width: 140,
      render: (v: string | null | undefined) =>
        v ? (
          <span style={{ fontFamily: 'var(--font-mono, monospace)' }}>{v}</span>
        ) : (
          <Typography.Text type="secondary">—</Typography.Text>
        ),
    },
    { title: '类型', dataIndex: 'type_code', width: 100 },
    { title: '名称', dataIndex: 'equipment_name', width: 180 },
    {
      title: '描述',
      dataIndex: 'equipment_description',
      width: 200,
      render: (v: string | null | undefined) =>
        v ?? <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '厂家',
      dataIndex: 'vendor',
      width: 140,
      render: (v: string | null | undefined) =>
        v ?? <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '型号',
      dataIndex: 'vendor_model',
      width: 140,
      render: (v: string | null | undefined) =>
        v ?? <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '来源',
      dataIndex: 'source_module',
      width: 100,
      render: (v: string | null | undefined) =>
        v ? <Tag color="blue">{v}</Tag> : <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '采购状态',
      dataIndex: 'procurement_status',
      width: 110,
      render: (v: string | null | undefined) =>
        v ?? <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '安装位置',
      dataIndex: 'installation_location',
      width: 140,
      render: (v: string | null | undefined) =>
        v ?? <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: '设备状态',
      dataIndex: 'equipment_status',
      width: 100,
      // ⚠️ 显示**中文标签**（不是短码）—— 用户看不懂 `N`/`E`。
      //    未知码（词表外的值）**回退显示原码** ⇒ 不吞掉信息。
      render: (v: string) => (
        <Tag color="default">
          {(EQUIPMENT_STATUS_LABELS as Record<string, string>)[v] ?? v}
        </Tag>
      ),
    },
    {
      title: '签署状态',
      dataIndex: 'sign_status',
      width: 110,
      // ⚠️ 契约里 `sign_status` 是 `string` ⇒ 需要收窄到 9 态词表
      //    （`RecordSignStatus`）⇒ ⇒ 用**词表类型**而不是随便 3 个字面量。
      render: (s: string) => (
        <StateBadge status={s as RecordSignStatus} module="CONFIG" />
      ),
    },
    {
      title: '同步',
      dataIndex: 'source_sign_status',
      width: 110,
      onCell: () => ({ className: 'equipment-sync-cell' }),
      // ⚠️ ADR-0025 的中间态 =「**来源**已 STALE / CHANGE_PENDING / CHANGED，
      //    但**设备**记录仍为 CHECKED」⇒ ⇒ ⇒ 必须**同时**看两个事实。
      //    `source_sign_status` 为 null = 来源行不存在 / 来源模块不受支持 ⇒
      //    ⇒ ⇒ **不显示任何标记**（不是「同步中」，是「不知道」）。
      render: (v: RecordSignStatus | null | undefined, row: EquipListItem) =>
        syncTag(v, row),
    },
    {
      title: '动力配置',
      width: 190,
      render: (_, row) => {
        const ref = row.power_reference;
        if (!ref) {
          return <Typography.Text type="secondary">—</Typography.Text>;
        }
        const electrical = [
          ref.voltage_v != null ? `${ref.voltage_v}V` : null,
          ref.frequency_hz != null ? `${ref.frequency_hz}Hz` : null,
          ref.phases != null ? `${ref.phases}相` : null,
        ]
          .filter(Boolean)
          .join(' / ');
        return (
          <Space size={4} wrap data-testid="equipment-power-reference">
            <Tag color="cyan">{ref.electrical_spec_key}</Tag>
            {electrical ? <Typography.Text>{electrical}</Typography.Text> : null}
          </Space>
        );
      },
    },
    {
      title: '操作',
      width: 110,
      render: (_, row) => (
        <Button
          size="small"
          type="link"
          data-testid="equipment-power-config"
          onClick={(e) => {
            e.stopPropagation();
            void openPowerModal(row);
          }}
        >
          配置动力
        </Button>
      ),
    },
  ];

  if (scopeError) {
    return (
      <Alert
        type="warning"
        showIcon
        message="没有可用的项目作用域"
        description={scopeError}
        data-testid="equipment-list-scope-error"
      />
    );
  }

  // ⚠️ **作用域还在解析** ⇒ ⇒ 显示加载态（不是「无设备」）⇒ ⇒ 否则用户会
  // 以为「这个项目一台设备都没有」。
  if (scopeLoading) {
    return <Spin data-testid="equipment-list-scope-loading" />;
  }

  return (
    <div data-testid="equipment-list-page">
      <Typography.Title level={3} style={{ marginTop: 0 }}>设备台账</Typography.Title>

      <Space style={{ marginBottom: 16 }} wrap>
        <Input.Search
          data-testid="equipment-filter-type"
          placeholder="按类型 / 名称 / 位号过滤（前端过滤）"
          allowClear
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          style={{ width: 280 }}
        />
        <Select
          data-testid="equipment-filter-source"
          options={SOURCE_OPTIONS}
          value={source}
          onChange={(v) => setSource(v)}
          style={{ width: 150 }}
        />
        <Select
          data-testid="equipment-filter-status"
          options={STATUS_OPTIONS}
          value={status}
          onChange={(v) => setStatus(v)}
          style={{ width: 140 }}
        />
        <Tag color="blue" data-testid="equipment-count">
          {filtered.length} / {total}
        </Tag>
        {/* ⚠️ **按角色隐藏**（B3-1）—— 无权的人**看不到入口**（不是点进去吃 403）。 */}
        {allowed ? <PublishEntry /> : null}
      </Space>

      {error ? (
        <Alert
          type="error"
          showIcon
          message={error}
          data-testid="equipment-list-error"
          style={{ marginBottom: 16 }}
        />
      ) : null}

      {loading ? (
        <Spin data-testid="equipment-list-loading" />
      ) : filtered.length === 0 ? (
        <Empty description="无设备" data-testid="equipment-list-empty" />
      ) : (
        <Table<EquipListItem>
          rowKey="equipment_id"
          columns={columns}
          dataSource={filtered}
          pagination={false}
          size="small"
          scroll={{ x: 'max-content' }}
          onRow={(record) => ({
            'data-testid': 'equipment-row',
            'data-tag-number': record.tag_number ?? '',
            onClick: () => onSelect?.(record),
          })}
        />
      )}

      <Modal
        open={powerRow !== null}
        title={`动力配置${powerRow?.tag_number ? ` — ${powerRow.tag_number}` : ''}`}
        okText="保存"
        cancelText="取消"
        confirmLoading={powerSaving}
        okButtonProps={{ disabled: powerSpecsLoading, 'data-testid': 'equipment-power-save' }}
        cancelButtonProps={{ 'data-testid': 'equipment-power-cancel' }}
        onOk={() => void savePowerReference()}
        onCancel={() => setPowerRow(null)}
        destroyOnHidden
      >
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <Typography.Text type="secondary">
            选择当前生效 BEDD 中定义的电力规格；选择后设备动力配置引用该电压/频率/相数定义。
          </Typography.Text>
          {powerSpecsLoading ? (
            <Spin data-testid="equipment-power-specs-loading" />
          ) : (
            <Select
              data-testid="equipment-power-spec-select"
              allowClear
              placeholder={
                powerSpecs.length > 0
                  ? '选择电力规格定义（清空则解除引用）'
                  : '当前 BEDD 尚未批准任何电力规格定义'
              }
              value={selectedSpecKey}
              onChange={(value: string | undefined) => setSelectedSpecKey(value)}
              style={{ width: '100%' }}
              options={powerSpecs.map((spec) => ({
                value: spec.key,
                label: [
                  spec.key,
                  spec.name,
                  spec.voltage_v != null
                    ? `${spec.voltage_v}${spec.secondary_voltage_v != null ? `/${spec.secondary_voltage_v}` : ''}V`
                    : null,
                  spec.frequency_hz != null ? `${spec.frequency_hz}Hz` : null,
                ]
                  .filter(Boolean)
                  .join(' · '),
              }))}
            />
          )}
          {selectedSpecKey ? (
            (() => {
              const selected = powerSpecs.find((spec) => spec.key === selectedSpecKey);
              if (!selected) {
                return (
                  <Typography.Text type="secondary">
                    已引用规格 {selectedSpecKey}（当前生效 BEDD 中未找到该定义，可能已被修改）
                  </Typography.Text>
                );
              }
              return (
                <Descriptions size="small" column={2} bordered data-testid="equipment-power-preview">
                  <Descriptions.Item label="Key">{selected.key}</Descriptions.Item>
                  <Descriptions.Item label="名称">{selected.name}</Descriptions.Item>
                  <Descriptions.Item label="负荷类别">
                    {selected.load_type ?? '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="电压">
                    {selected.voltage_v == null
                      ? '—'
                      : selected.secondary_voltage_v == null
                        ? `${selected.voltage_v} V`
                        : `${selected.voltage_v}/${selected.secondary_voltage_v} V`}
                  </Descriptions.Item>
                  <Descriptions.Item label="相/线制">
                    {[selected.phases, selected.wires].filter((v) => v != null).join(' / ') || '—'}
                  </Descriptions.Item>
                  <Descriptions.Item label="频率">
                    {selected.frequency_hz == null ? '—' : `${selected.frequency_hz} Hz`}
                  </Descriptions.Item>
                  <Descriptions.Item label="接地系统" span={2}>
                    {selected.earthing ?? '—'}
                  </Descriptions.Item>
                </Descriptions>
              );
            })()
          ) : null}
          {powerSpecs.length === 0 && !powerSpecsLoading ? (
            <Alert
              type="info"
              showIcon
              data-testid="equipment-power-empty"
              message="没有可引用的电力规格定义"
              description="请先在 BEDD → 公用工程 → 电力规格定义中维护并批准生效版本。"
            />
          ) : null}
        </Space>
      </Modal>
    </div>
  );
}

export default EquipmentListPage;
