/**
 * BEDD 公用工程结构化编辑器（UtilityStreams / ElectricalSpecs）。
 *
 * 公用工程条件以结构化规格保存；BEDD 最终批准时由后端按物流号同步生成/更新
 * 项目物流（状态 CHECKED），电力规格则供设备动力配置引用。
 */
import { useMemo, useState } from 'react';
import {
  Button,
  Form,
  Input,
  InputNumber,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from 'antd';

export interface UtilityStreamSpec {
  key: string;
  name: string;
  category?: string;
  stream_name?: string | null;
  phase?: string | null;
  temp?: number | null;
  press?: number | null;
  temp_design?: number | null;
  press_design?: number | null;
  mass_flow?: number | null;
  standard_flow?: number | null;
  volumetric_flow?: number | null;
  molecular_weight?: number | null;
  density?: number | null;
  composition_json?: Record<string, number> | null;
  quality?: string | null;
  notes?: string | null;
  extra_specs?: Record<string, number> | null;
}

export interface ElectricalSpec {
  key: string;
  name: string;
  load_type?: string | null;
  min_power_kw?: number | null;
  max_power_kw?: number | null;
  voltage_v?: number | null;
  secondary_voltage_v?: number | null;
  phases?: number | null;
  wires?: number | null;
  frequency_hz?: number | null;
  earthing?: string | null;
  notes?: string | null;
}

const UTILITY_CATEGORY_OPTIONS = [
  { value: 'STEAM', label: '蒸汽' },
  { value: 'CONDENSATE', label: '凝液' },
  { value: 'WATER', label: '水（各类水）' },
  { value: 'AIR', label: '空气' },
  { value: 'NITROGEN', label: '氮气' },
  { value: 'FUEL_GAS', label: '燃料气' },
  { value: 'NATURAL_GAS', label: '天然气' },
  { value: 'FUEL_OIL', label: '燃料油' },
  { value: 'HYDROGEN', label: '氢气' },
  { value: 'CAUSTIC', label: '碱液' },
  { value: 'MDEA', label: 'MDEA' },
  { value: 'HOT_OIL', label: '导热油' },
  { value: 'OTHER', label: '其他' },
];

const CATEGORY_LABEL = Object.fromEntries(
  UTILITY_CATEGORY_OPTIONS.map((item) => [item.value, item.label]),
);

const PHASE_OPTIONS = [
  { value: 'VAPOR', label: '气相' },
  { value: 'LIQUID', label: '液相' },
  { value: 'MIXED', label: '气液两相' },
  { value: 'SOLID', label: '固相' },
];

const LOAD_TYPE_OPTIONS = [
  { value: 'MOTOR', label: '电机' },
  { value: 'LIGHTING', label: '照明' },
  { value: 'INSTRUMENT', label: '仪表' },
  { value: 'UPS', label: 'UPS/EPS' },
  { value: 'CONTROL', label: '控制' },
  { value: 'SWITCHGEAR', label: '开关柜' },
  { value: 'OUTLET', label: '插座/检修' },
  { value: 'OTHER', label: '其他' },
];

function compactObject<T extends object>(values: T): T {
  return Object.fromEntries(
    Object.entries(values).filter(
      ([, value]) =>
        value !== null &&
        value !== undefined &&
        !(typeof value === 'string' && value.trim() === ''),
    ),
  ) as T;
}

function parseJsonNumberMap(
  text: string | undefined,
  label: string,
): Record<string, number> | null {
  const trimmed = (text ?? '').trim();
  if (!trimmed) return null;
  let parsed: unknown;
  try {
    parsed = JSON.parse(trimmed);
  } catch {
    throw new Error(`${label} 不是合法 JSON`);
  }
  if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error(`${label} 必须是 JSON 对象（键 → 数值）`);
  }
  const result: Record<string, number> = {};
  for (const [key, value] of Object.entries(parsed as Record<string, unknown>)) {
    if (typeof value !== 'number' || Number.isNaN(value)) {
      throw new Error(`${label} 的值必须是数字：${key}`);
    }
    result[key] = value;
  }
  return result;
}

function formatNumber(value: number | null | undefined, unit = ''): string {
  if (value === null || value === undefined) return '—';
  return `${value}${unit}`;
}

interface UtilityStreamsEditorProps {
  value?: UtilityStreamSpec[];
  onChange?: (next: UtilityStreamSpec[]) => void;
  disabled?: boolean;
}

export function UtilityStreamsEditor({
  value,
  onChange,
  disabled,
}: UtilityStreamsEditorProps): JSX.Element {
  const rows = useMemo(() => value ?? [], [value]);
  const [form] = Form.useForm();
  const [open, setOpen] = useState(false);
  const [editIndex, setEditIndex] = useState<number | null>(null);

  function openCreate(): void {
    setEditIndex(null);
    form.resetFields();
    form.setFieldsValue({ category: 'STEAM', phase: 'VAPOR' });
    setOpen(true);
  }

  function openEdit(index: number): void {
    const spec = rows[index];
    setEditIndex(index);
    form.resetFields();
    form.setFieldsValue({
      ...spec,
      composition_json_text: spec.composition_json
        ? JSON.stringify(spec.composition_json, null, 2)
        : '',
      extra_specs_text: spec.extra_specs
        ? JSON.stringify(spec.extra_specs, null, 2)
        : '',
    });
    setOpen(true);
  }

  function removeAt(index: number): void {
    onChange?.(rows.filter((_, i) => i !== index));
  }

  function submit(): void {
    form
      .validateFields()
      .then((raw) => {
        const key = String(raw.key ?? '').trim();
        if (rows.some((row, i) => row.key === key && i !== editIndex)) {
          form.setFields([{ name: 'key', errors: ['key 不能与已有规格重复'] }]);
          return;
        }
        let parsedMaps: [Record<string, number> | null, Record<string, number> | null];
        try {
          parsedMaps = [
            parseJsonNumberMap(raw.composition_json_text, '组成'),
            parseJsonNumberMap(raw.extra_specs_text, '扩展条件'),
          ];
        } catch (err) {
          form.setFields([
            {
              name: raw.composition_json_text && err instanceof Error && err.message.includes('组成')
                ? 'composition_json_text'
                : 'extra_specs_text',
              errors: [err instanceof Error ? err.message : 'JSON 格式错误'],
            },
          ]);
          return;
        }
        const [composition, extras] = parsedMaps;
        const spec = compactObject<UtilityStreamSpec>({
          key,
          name: String(raw.name ?? '').trim(),
          category: raw.category ?? 'OTHER',
          stream_name: raw.stream_name?.trim() || null,
          phase: raw.phase ?? null,
          temp: raw.temp ?? null,
          press: raw.press ?? null,
          temp_design: raw.temp_design ?? null,
          press_design: raw.press_design ?? null,
          mass_flow: raw.mass_flow ?? null,
          standard_flow: raw.standard_flow ?? null,
          volumetric_flow: raw.volumetric_flow ?? null,
          molecular_weight: raw.molecular_weight ?? null,
          density: raw.density ?? null,
          composition_json: composition,
          quality: raw.quality?.trim() || null,
          notes: raw.notes?.trim() || null,
          extra_specs: extras,
        });
        const next =
          editIndex === null
            ? [...rows, spec]
            : rows.map((row, i) => (i === editIndex ? spec : row));
        onChange?.(next);
        setOpen(false);
      })
      .catch(() => undefined);
  }

  return (
    <div data-testid="utility-streams-editor">
      <Space style={{ marginBottom: 8 }}>
        <Button
          type="primary"
          size="small"
          onClick={openCreate}
          disabled={disabled}
          data-testid="utility-stream-add"
        >
          新增公用工程物流规格
        </Button>
        <Typography.Text type="secondary">
          BEDD 批准时按物流号生成/更新项目物流并同步批准
        </Typography.Text>
      </Space>
      <Table<UtilityStreamSpec>
        size="small"
        pagination={false}
        rowKey={(row) => row.key}
        dataSource={rows}
        locale={{ emptyText: '暂无公用工程物流规格' }}
        columns={[
          { title: 'Key', dataIndex: 'key', width: 130 },
          {
            title: '物流号',
            dataIndex: 'stream_name',
            width: 150,
            render: (v: string | undefined, row) => v || `BEDD-UTL-${row.key}`,
          },
          { title: '名称', dataIndex: 'name', width: 180 },
          {
            title: '类别',
            dataIndex: 'category',
            width: 110,
            render: (v: string | undefined) => (
              <Tag color="blue">{CATEGORY_LABEL[v ?? 'OTHER'] ?? v}</Tag>
            ),
          },
          {
            title: '相态',
            dataIndex: 'phase',
            width: 80,
            render: (v: string | undefined) =>
              PHASE_OPTIONS.find((p) => p.value === v)?.label ?? v ?? '—',
          },
          {
            title: '操作条件',
            width: 170,
            render: (_, row) =>
              `${formatNumber(row.press, ' MPaG')} / ${formatNumber(row.temp, ' °C')}`,
          },
          {
            title: '流量',
            width: 150,
            render: (_, row) =>
              row.mass_flow != null
                ? `${row.mass_flow} kg/h`
                : row.standard_flow != null
                  ? `${row.standard_flow} Nm³/h`
                  : row.volumetric_flow != null
                    ? `${row.volumetric_flow} m³/h`
                    : '—',
          },
          {
            title: '操作',
            width: 120,
            render: (_, __, index) => (
              <Space size={4}>
                <Button
                  size="small"
                  type="link"
                  disabled={disabled}
                  onClick={() => openEdit(index)}
                >
                  编辑
                </Button>
                <Button
                  size="small"
                  type="link"
                  danger
                  disabled={disabled}
                  onClick={() => removeAt(index)}
                >
                  删除
                </Button>
              </Space>
            ),
          },
        ]}
      />

      <Modal
        open={open}
        title={editIndex === null ? '新增公用工程物流规格' : '编辑公用工程物流规格'}
        onOk={submit}
        onCancel={() => setOpen(false)}
        okText="保存"
        cancelText="取消"
        width={760}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" data-testid="utility-stream-form">
          <Space wrap size="middle">
            <Form.Item
              label="Key"
              name="key"
              rules={[
                { required: true, message: 'Key 必填' },
                {
                  pattern: /^[A-Za-z0-9][A-Za-z0-9_-]*$/,
                  message: 'Key 仅允许字母/数字/下划线/连字符，且以字母或数字开头',
                },
                { max: 64 },
              ]}
            >
              <Input placeholder="steam" />
            </Form.Item>
            <Form.Item label="名称" name="name" rules={[{ required: true, message: '名称必填' }]}>
              <Input placeholder="9 Barg Steam" style={{ width: 220 }} />
            </Form.Item>
            <Form.Item label="类别" name="category" rules={[{ required: true }]}>
              <Select options={UTILITY_CATEGORY_OPTIONS} style={{ width: 150 }} />
            </Form.Item>
            <Form.Item label="相态" name="phase">
              <Select options={PHASE_OPTIONS} allowClear style={{ width: 120 }} />
            </Form.Item>
            <Form.Item label="物流号" name="stream_name">
              <Input placeholder="默认 BEDD-UTL-{key}" style={{ width: 200 }} />
            </Form.Item>
          </Space>
          <Space wrap size="middle">
            <Form.Item label="操作压力 / MPaG" name="press">
              <InputNumber step={0.1} style={{ width: 140 }} />
            </Form.Item>
            <Form.Item label="操作温度 / °C" name="temp">
              <InputNumber step={1} style={{ width: 120 }} />
            </Form.Item>
            <Form.Item label="设计压力 / MPaG" name="press_design">
              <InputNumber step={0.1} style={{ width: 140 }} />
            </Form.Item>
            <Form.Item label="设计温度 / °C" name="temp_design">
              <InputNumber step={1} style={{ width: 120 }} />
            </Form.Item>
            <Form.Item label="质量流量 / kg/h" name="mass_flow">
              <InputNumber style={{ width: 140 }} />
            </Form.Item>
            <Form.Item label="标况流量 / Nm³/h" name="standard_flow">
              <InputNumber style={{ width: 140 }} />
            </Form.Item>
            <Form.Item label="工况流量 / m³/h" name="volumetric_flow">
              <InputNumber style={{ width: 140 }} />
            </Form.Item>
            <Form.Item label="分子量" name="molecular_weight">
              <InputNumber style={{ width: 110 }} />
            </Form.Item>
            <Form.Item label="密度 / kg/m³" name="density">
              <InputNumber style={{ width: 130 }} />
            </Form.Item>
          </Space>
          <Form.Item label="品质/水质指标" name="quality">
            <Input.TextArea rows={3} />
          </Form.Item>
          <Form.Item label="说明/备注" name="notes">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Space wrap size="middle" align="start">
            <Form.Item label="组成（JSON 对象，组分→分数）" name="composition_json_text">
              <Input.TextArea rows={2} style={{ width: 320 }} placeholder='{"H2O": 1.0}' />
            </Form.Item>
            <Form.Item label="扩展条件（JSON 对象，键→数值）" name="extra_specs_text">
              <Input.TextArea rows={2} style={{ width: 320 }} placeholder='{"press_min_mpag": 0.8}' />
            </Form.Item>
          </Space>
        </Form>
      </Modal>
    </div>
  );
}

interface ElectricalSpecsEditorProps {
  value?: ElectricalSpec[];
  onChange?: (next: ElectricalSpec[]) => void;
  disabled?: boolean;
}

export function ElectricalSpecsEditor({
  value,
  onChange,
  disabled,
}: ElectricalSpecsEditorProps): JSX.Element {
  const rows = useMemo(() => value ?? [], [value]);
  const [form] = Form.useForm();
  const [open, setOpen] = useState(false);
  const [editIndex, setEditIndex] = useState<number | null>(null);

  function openCreate(): void {
    setEditIndex(null);
    form.resetFields();
    form.setFieldsValue({ load_type: 'MOTOR', frequency_hz: 50 });
    setOpen(true);
  }

  function openEdit(index: number): void {
    setEditIndex(index);
    form.resetFields();
    form.setFieldsValue(rows[index]);
    setOpen(true);
  }

  function removeAt(index: number): void {
    onChange?.(rows.filter((_, i) => i !== index));
  }

  function submit(): void {
    form
      .validateFields()
      .then((raw) => {
        const key = String(raw.key ?? '').trim();
        if (rows.some((row, i) => row.key === key && i !== editIndex)) {
          form.setFields([{ name: 'key', errors: ['key 不能与已有规格重复'] }]);
          return;
        }
        const spec = compactObject<ElectricalSpec>({
          key,
          name: String(raw.name ?? '').trim(),
          load_type: raw.load_type ?? 'OTHER',
          min_power_kw: raw.min_power_kw ?? null,
          max_power_kw: raw.max_power_kw ?? null,
          voltage_v: raw.voltage_v ?? null,
          secondary_voltage_v: raw.secondary_voltage_v ?? null,
          phases: raw.phases ?? null,
          wires: raw.wires ?? null,
          frequency_hz: raw.frequency_hz ?? null,
          earthing: raw.earthing?.trim() || null,
          notes: raw.notes?.trim() || null,
        });
        const next =
          editIndex === null
            ? [...rows, spec]
            : rows.map((row, i) => (i === editIndex ? spec : row));
        onChange?.(next);
        setOpen(false);
      })
      .catch(() => undefined);
  }

  return (
    <div data-testid="electrical-specs-editor">
      <Space style={{ marginBottom: 8 }}>
        <Button
          type="primary"
          size="small"
          onClick={openCreate}
          disabled={disabled}
          data-testid="electrical-spec-add"
        >
          新增电力规格定义
        </Button>
        <Typography.Text type="secondary">
          设备动力配置可直接按 Key 引用这里的电压/频率/相数定义
        </Typography.Text>
      </Space>
      <Table<ElectricalSpec>
        size="small"
        pagination={false}
        rowKey={(row) => row.key}
        dataSource={rows}
        locale={{ emptyText: '暂无电力规格定义' }}
        columns={[
          { title: 'Key', dataIndex: 'key', width: 130 },
          { title: '名称', dataIndex: 'name', width: 180 },
          {
            title: '负荷类别',
            dataIndex: 'load_type',
            width: 110,
            render: (v: string | undefined) =>
              LOAD_TYPE_OPTIONS.find((item) => item.value === v)?.label ?? v ?? '—',
          },
          {
            title: '电压',
            width: 150,
            render: (_, row) =>
              row.voltage_v == null
                ? '—'
                : row.secondary_voltage_v == null
                  ? `${row.voltage_v} V`
                  : `${row.voltage_v}/${row.secondary_voltage_v} V`,
          },
          {
            title: '相/线制',
            width: 100,
            render: (_, row) =>
              [row.phases ? `${row.phases}相` : null, row.wires ? `${row.wires}线` : null]
                .filter(Boolean)
                .join(' / ') || '—',
          },
          {
            title: '频率',
            dataIndex: 'frequency_hz',
            width: 80,
            render: (v: number | undefined) => formatNumber(v, ' Hz'),
          },
          {
            title: '功率范围',
            width: 150,
            render: (_, row) => {
              if (row.min_power_kw == null && row.max_power_kw == null) return '—';
              if (row.min_power_kw != null && row.max_power_kw != null) {
                return `${row.min_power_kw}~${row.max_power_kw} kW`;
              }
              if (row.min_power_kw != null) return `≥ ${row.min_power_kw} kW`;
              return `≤ ${row.max_power_kw} kW`;
            },
          },
          {
            title: '操作',
            width: 120,
            render: (_, __, index) => (
              <Space size={4}>
                <Button
                  size="small"
                  type="link"
                  disabled={disabled}
                  onClick={() => openEdit(index)}
                >
                  编辑
                </Button>
                <Button
                  size="small"
                  type="link"
                  danger
                  disabled={disabled}
                  onClick={() => removeAt(index)}
                >
                  删除
                </Button>
              </Space>
            ),
          },
        ]}
      />

      <Modal
        open={open}
        title={editIndex === null ? '新增电力规格定义' : '编辑电力规格定义'}
        onOk={submit}
        onCancel={() => setOpen(false)}
        okText="保存"
        cancelText="取消"
        width={720}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" data-testid="electrical-spec-form">
          <Space wrap size="middle">
            <Form.Item
              label="Key"
              name="key"
              rules={[
                { required: true, message: 'Key 必填' },
                {
                  pattern: /^[A-Za-z0-9][A-Za-z0-9_-]*$/,
                  message: 'Key 仅允许字母/数字/下划线/连字符，且以字母或数字开头',
                },
                { max: 64 },
              ]}
            >
              <Input placeholder="elec_motor_hv" />
            </Form.Item>
            <Form.Item label="名称" name="name" rules={[{ required: true, message: '名称必填' }]}>
              <Input placeholder="高压电机" style={{ width: 220 }} />
            </Form.Item>
            <Form.Item label="负荷类别" name="load_type">
              <Select options={LOAD_TYPE_OPTIONS} style={{ width: 150 }} />
            </Form.Item>
          </Space>
          <Space wrap size="middle">
            <Form.Item label="最小功率 / kW" name="min_power_kw">
              <InputNumber style={{ width: 130 }} />
            </Form.Item>
            <Form.Item label="最大功率 / kW" name="max_power_kw">
              <InputNumber style={{ width: 130 }} />
            </Form.Item>
            <Form.Item label="主电压 / V" name="voltage_v">
              <InputNumber style={{ width: 130 }} />
            </Form.Item>
            <Form.Item label="次电压 / V" name="secondary_voltage_v">
              <InputNumber style={{ width: 130 }} />
            </Form.Item>
            <Form.Item label="相数" name="phases">
              <InputNumber min={1} max={3} style={{ width: 90 }} />
            </Form.Item>
            <Form.Item label="线数" name="wires">
              <InputNumber min={1} max={5} style={{ width: 90 }} />
            </Form.Item>
            <Form.Item label="频率 / Hz" name="frequency_hz">
              <InputNumber style={{ width: 110 }} />
            </Form.Item>
            <Form.Item label="接地系统" name="earthing">
              <Input placeholder="TN-S / IT / Non-Earth" style={{ width: 170 }} />
            </Form.Item>
          </Space>
          <Form.Item label="说明" name="notes">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
