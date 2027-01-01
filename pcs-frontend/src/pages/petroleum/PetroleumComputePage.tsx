/**
 * 石油馏分物性估算页（PetroleumService + 物流虚拟组分）。
 *
 * 输入必须是「项目物流 + 该物流的虚拟组分」：
 * - 选择物流后读取其 pseudo_components_json（可为空后手工新增）；
 * - 支持手工录入虚拟组分（沸程 + 相对密度 + 摩尔分率）；
 * - 支持按沸程自动切割生成虚拟组分；
 * - 调物流级接口估算并写回 pseudo_components_json 与标量物性，
 *   下游计算模块读取物流时即可自动拿到估算物性。
 */
import { useState } from 'react';
import type { JSX } from 'react';
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Input,
  InputNumber,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import {
  petroleumApi,
  type PetroleumPseudoComponentEstimate,
  type PetroleumStreamEstimateResponse,
} from '../../api/petroleum';
import { describePcsError } from '../../api/errors';
import {
  computeStreamLabel,
  useComputeStreams,
  type ComputeStreamLite,
} from '../../hooks/useComputeStreams';

interface Props {
  /** 测试注入；缺省按项目作用域自取物流列表。 */
  streams?: ComputeStreamLite[];
}

interface PseudoRow {
  key: string;
  name: string;
  tb_start_c: number | null;
  tb_end_c: number | null;
  sg: number | null;
  mole_fraction: number | null;
}

type NumericField = 'tb_start_c' | 'tb_end_c' | 'sg' | 'mole_fraction';

function errorMessage(err: unknown, fallback: string): string {
  return describePcsError(err, fallback, '无权限执行');
}

function toNumber(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function newRow(index: number): PseudoRow {
  return {
    key: `pseudo-${Date.now()}-${index}`,
    name: `虚拟组分 ${index + 1}`,
    tb_start_c: null,
    tb_end_c: null,
    sg: 0.85,
    mole_fraction: null,
  };
}

function rowsFromStream(stream: ComputeStreamLite | undefined): PseudoRow[] {
  const stored = stream?.pseudo_components_json ?? [];
  const rows = stored
    .filter((raw): raw is Record<string, unknown> => typeof raw === 'object' && raw !== null)
    .map((raw, i): PseudoRow => {
      const start = toNumber(raw.tb_start_c) ?? toNumber(raw.tb_c) ?? toNumber(raw.tb_mid_c);
      const end = toNumber(raw.tb_end_c) ?? toNumber(raw.tb_c) ?? toNumber(raw.tb_mid_c);
      const molePercent = toNumber(raw.mole_percent);
      return {
        key: String(raw.composition_key ?? `stored-${i}`),
        name: String(raw.name ?? raw.canonical_name ?? `虚拟组分 ${i + 1}`),
        tb_start_c: start,
        tb_end_c: end,
        sg: toNumber(raw.sg) ?? 0.85,
        mole_fraction:
          toNumber(raw.mole_fraction) ?? (molePercent != null ? molePercent / 100 : null),
      };
    });
  return rows;
}

function mixtureItems(result: PetroleumStreamEstimateResponse): {
  key: string;
  label: string;
  children: string;
}[] {
  const m = result.mixture;
  return [
    { key: 'mw', label: '混合分子量', children: `${m.molecular_weight.toFixed(2)} g/mol` },
    { key: 'tc', label: '混合临界温度', children: `${m.critical_temp_k.toFixed(2)} K` },
    {
      key: 'pc',
      label: '混合临界压力',
      children: `${(m.critical_press_pa / 1e6).toFixed(4)} MPa`,
    },
    { key: 'omega', label: '混合偏心因子', children: m.omega.toFixed(4) },
    { key: 'sg', label: '混合相对密度', children: m.specific_gravity.toFixed(4) },
    { key: 'density', label: '20°C 密度', children: `${m.liquid_density.toFixed(1)} kg/m³` },
    {
      key: 'viscosity',
      label: '20°C 动力粘度',
      children: `${(m.liquid_viscosity_dynamic * 1000).toFixed(4)} mPa·s`,
    },
    { key: 'nu', label: '20°C 运动粘度', children: `${m.nu_20c_cst.toFixed(4)} cSt` },
  ];
}

export function PetroleumComputePage({ streams: streamsProp }: Props): JSX.Element {
  const streams = useComputeStreams(streamsProp);
  const [selectedId, setSelectedId] = useState<string | undefined>();
  const [rows, setRows] = useState<PseudoRow[]>([]);
  const [result, setResult] = useState<PetroleumStreamEstimateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [cutStart, setCutStart] = useState<number | null>(150);
  const [cutEnd, setCutEnd] = useState<number | null>(260);
  const [cutWidth, setCutWidth] = useState<number | null>(25);
  const [cutSg, setCutSg] = useState<number | null>(0.85);

  const selectedStream = streams.find((s) => s.stream_id === selectedId);

  function handleStreamChange(streamId: string): void {
    setSelectedId(streamId);
    setError(null);
    setResult(null);
    setRows(rowsFromStream(streams.find((s) => s.stream_id === streamId)));
  }

  function updateRow(key: string, patch: Partial<PseudoRow>): void {
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, ...patch } : r)));
  }

  function updateNumber(key: string, field: NumericField, value: number | null): void {
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, [field]: value } : r)));
  }

  async function onGenerateCuts(): Promise<void> {
    if (!selectedId) {
      setError('请先选择物流');
      return;
    }
    if (cutStart == null || cutEnd == null || cutWidth == null) {
      setError('请填写切割起始沸点、终止沸点和切割宽度');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await petroleumApi.cutStreamPseudoComponents(selectedId, {
        t_start_c: cutStart,
        t_end_c: cutEnd,
        cut_width_c: cutWidth,
        sg: cutSg ?? 0.85,
        save: false,
      });
      setRows(
        res.components.map((c, i) => ({
          key: c.composition_key ?? `cut-${i}`,
          name: c.name,
          tb_start_c: c.tb_start_c,
          tb_end_c: c.tb_end_c,
          sg: c.sg,
          mole_fraction: c.mole_fraction ?? null,
        })),
      );
      setResult(res);
    } catch (err) {
      setError(errorMessage(err, '虚拟组分切割失败'));
    } finally {
      setBusy(false);
    }
  }

  async function onEstimate(): Promise<void> {
    if (!selectedId) {
      setError('请先选择物流');
      return;
    }
    setError(null);
    const components = [];
    for (let i = 0; i < rows.length; i += 1) {
      const row = rows[i];
      if (row.tb_start_c == null && row.tb_end_c == null) {
        setError(`第 ${i + 1} 行虚拟组分缺少沸点/沸程`);
        return;
      }
      components.push({
        name: row.name || `虚拟组分 ${i + 1}`,
        ...(row.tb_start_c != null ? { tb_start_c: row.tb_start_c } : {}),
        ...(row.tb_end_c != null ? { tb_end_c: row.tb_end_c } : {}),
        sg: row.sg ?? 0.85,
        ...(row.mole_fraction != null ? { mole_fraction: row.mole_fraction } : {}),
      });
    }
    if (components.length === 0) {
      setError('请至少添加一个虚拟组分');
      return;
    }
    setBusy(true);
    try {
      const res = await petroleumApi.estimateStreamPseudoComponents(selectedId, {
        components,
        save: true,
      });
      setResult(res);
    } catch (err) {
      setError(errorMessage(err, '虚拟组分物性估算失败'));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div data-testid="petroleum-compute-page">
      <PageHeader title="石油馏分物性估算" actions={null} />
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Card title="选择物流" data-testid="petroleum-stream-card">
          <Space wrap>
            <Select
              data-testid="petroleum-stream-select"
              style={{ minWidth: 280 }}
              placeholder="请选择石油物流"
              value={selectedId}
              onChange={handleStreamChange}
              options={streams.map((s) => ({
                value: s.stream_id,
                label: `${computeStreamLabel(s)}${s.data_mode === 'PETROLEUM' ? '（石油）' : ''}`,
              }))}
            />
            {selectedStream && (
              <Typography.Text type="secondary">
                温度 {selectedStream.temp ?? '—'} °C / 压力 {selectedStream.press ?? '—'} MPaG /
                分子量 {selectedStream.molecular_weight ?? '—'}
              </Typography.Text>
            )}
          </Space>
          {!selectedId && (
            <Alert
              data-testid="petroleum-stream-required"
              type="info"
              showIcon
              message="请先选择需要估算物性的物流，再录入该物流的虚拟组分。"
              style={{ marginTop: 12 }}
            />
          )}
          {selectedStream && selectedStream.data_mode !== 'PETROLEUM' && (
            <Alert
              type="warning"
              showIcon
              message="所选物流不是 PETROLEUM 模式，估算结果仍会写入其虚拟组分与物性字段。"
              style={{ marginTop: 12 }}
            />
          )}
        </Card>

        <Card title="虚拟组分" data-testid="petroleum-cut-card">
          <Space wrap style={{ marginBottom: 12 }}>
            <InputNumber
              data-testid="petroleum-cut-start"
              addonAfter="°C"
              placeholder="起始沸点"
              value={cutStart}
              onChange={setCutStart}
            />
            <InputNumber
              data-testid="petroleum-cut-end"
              addonAfter="°C"
              placeholder="终止沸点"
              value={cutEnd}
              onChange={setCutEnd}
            />
            <InputNumber
              data-testid="petroleum-cut-width"
              addonAfter="°C"
              placeholder="切割宽度"
              min={1}
              value={cutWidth}
              onChange={setCutWidth}
            />
            <InputNumber
              data-testid="petroleum-cut-sg"
              placeholder="相对密度"
              step={0.01}
              value={cutSg}
              onChange={setCutSg}
            />
            <Button
              data-testid="petroleum-cut-run"
              loading={busy}
              onClick={() => void onGenerateCuts()}
            >
              按沸程生成虚拟组分
            </Button>
            <Button
              data-testid="petroleum-add-row"
              onClick={() => setRows((prev) => [...prev, newRow(prev.length)])}
            >
              新增虚拟组分
            </Button>
          </Space>
          <Table<PseudoRow>
            data-testid="petroleum-pseudo-table"
            rowKey="key"
            size="small"
            pagination={false}
            dataSource={rows}
            columns={[
              {
                title: '虚拟组分名称',
                key: 'name',
                render: (_, row, index) => (
                  <Input
                    data-testid={`pseudo-name-${index}`}
                    value={row.name}
                    onChange={(e) => updateRow(row.key, { name: e.target.value })}
                  />
                ),
              },
              {
                title: '沸程起点 °C',
                key: 'tb_start_c',
                width: 140,
                render: (_, row, index) => (
                  <InputNumber
                    data-testid={`pseudo-tb-start-${index}`}
                    style={{ width: '100%' }}
                    value={row.tb_start_c}
                    placeholder="可只填起点"
                    onChange={(v) => updateNumber(row.key, 'tb_start_c', v)}
                  />
                ),
              },
              {
                title: '沸程终点 °C',
                key: 'tb_end_c',
                width: 140,
                render: (_, row, index) => (
                  <InputNumber
                    data-testid={`pseudo-tb-end-${index}`}
                    style={{ width: '100%' }}
                    value={row.tb_end_c}
                    onChange={(v) => updateNumber(row.key, 'tb_end_c', v)}
                  />
                ),
              },
              {
                title: '相对密度',
                key: 'sg',
                width: 120,
                render: (_, row, index) => (
                  <InputNumber
                    data-testid={`pseudo-sg-${index}`}
                    style={{ width: '100%' }}
                    step={0.01}
                    value={row.sg}
                    onChange={(v) => updateNumber(row.key, 'sg', v)}
                  />
                ),
              },
              {
                title: '摩尔分率',
                key: 'mole_fraction',
                width: 120,
                render: (_, row, index) => (
                  <InputNumber
                    data-testid={`pseudo-mole-${index}`}
                    style={{ width: '100%' }}
                    min={0}
                    max={1}
                    step={0.05}
                    value={row.mole_fraction}
                    onChange={(v) => updateNumber(row.key, 'mole_fraction', v)}
                  />
                ),
              },
              {
                title: '',
                key: 'op',
                width: 64,
                render: (_, row) => (
                  <Button
                    type="link"
                    danger
                    data-testid={`pseudo-remove-${row.key}`}
                    onClick={() =>
                      setRows((prev) => prev.filter((r) => r.key !== row.key))
                    }
                  >
                    删除
                  </Button>
                ),
              },
            ]}
          />
          <Space style={{ marginTop: 12 }}>
            <Button
              data-testid="petroleum-stream-estimate-run"
              type="primary"
              loading={busy}
              onClick={() => void onEstimate()}
            >
              计算物性并保存到物流
            </Button>
          </Space>
          {error && (
            <Alert
              data-testid="petroleum-estimate-error"
              type="error"
              showIcon
              message={error}
              style={{ marginTop: 12 }}
            />
          )}
        </Card>

        {result && (
          <Card
            title="估算结果"
            data-testid="petroleum-estimate-result"
            extra={
              result.saved ? (
                <Tag color="success">已保存到物流</Tag>
              ) : (
                <Tag>预览（尚未保存）</Tag>
              )
            }
          >
            <Descriptions
              size="small"
              column={2}
              items={mixtureItems(result)}
            />
            <Table<PetroleumPseudoComponentEstimate>
              data-testid="petroleum-result-table"
              rowKey={(r) => `${r.index}-${r.name}`}
              size="small"
              pagination={false}
              style={{ marginTop: 16 }}
              dataSource={result.components}
              columns={[
                { title: '名称', dataIndex: 'name' },
                {
                  title: '沸程 °C',
                  key: 'range',
                  render: (_: unknown, r) =>
                    `${r.tb_start_c.toFixed(1)} ~ ${r.tb_end_c.toFixed(1)}`,
                },
                { title: '相对密度', dataIndex: 'sg', render: (v: number) => v.toFixed(3) },
                { title: '分子量', dataIndex: 'mw', render: (v: number) => v.toFixed(2) },
                {
                  title: '摩尔分率',
                  dataIndex: 'mole_fraction',
                  render: (v: number | null | undefined) => (v == null ? '—' : v.toFixed(3)),
                },
                { title: 'Tc K', dataIndex: 'tc_k', render: (v: number) => v.toFixed(1) },
                { title: 'Pc MPa', dataIndex: 'pc_mpa', render: (v: number) => v.toFixed(3) },
                { title: 'ω', dataIndex: 'omega', render: (v: number) => v.toFixed(3) },
                {
                  title: 'ν20 cSt',
                  dataIndex: 'nu_20c_cst',
                  render: (v: number) => v.toFixed(3),
                },
              ]}
            />
          </Card>
        )}
      </Space>
    </div>
  );
}
