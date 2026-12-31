/**
 * AACE Class 4 全投资估算 + 风险概率分析页。
 *
 * A/B/C/D 四大类投资输入 + 三角分布风险因子（Min/Mode/Max）+ 蒙特卡洛模拟：
 * P10/P20/P50/P80/P85/P90/P95、不可预见费（P80 激进 / P85 推荐 / P90 保守）
 * 与一致性检查；估算可保存到当前项目并重新加载。
 */
import { useEffect, useMemo, useState } from 'react';
import type { JSX } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Input,
  InputNumber,
  message,
  Row,
  Space,
  Spin,
  Statistic,
  Table,
  Tag,
  Typography,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';

import { PageHeader } from '../../components/common/PageHeader';
import { costEstApi } from '../../api/costEst';
import { describePcsError } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  AaceClass4CalcResponse,
  AaceClass4DefaultsResponse,
  AaceClass4EstimateResponse,
  AaceClass4EstimateSummary,
} from '../../types/aace-class4';

type ElementKey = 'main' | 'labor' | 'consu' | 'equip';

interface DirectRow {
  code: string;
  name: string;
  main: number;
  labor: number;
  consu: number;
  equip: number;
}

interface GroupRow {
  key: string;
  name: string;
  amount: number;
  risk_factors: string[];
}

interface TaxRow {
  uid: string;
  code: string;
  description: string;
  amount: number;
}

let nextTaxUid = 0;
function makeTaxUid(): string {
  nextTaxUid += 1;
  return `tax-${nextTaxUid}`;
}

interface RiskRow {
  name: string;
  min: number;
  mode: number;
  max: number;
  description: string;
}

const ELEMENTS: { key: ElementKey; label: string }[] = [
  { key: 'main', label: '主材' },
  { key: 'labor', label: '人工' },
  { key: 'consu', label: '辅材' },
  { key: 'equip', label: '施工设备' },
];

function fmt(v: number): string {
  return Number.isFinite(v)
    ? v.toLocaleString('zh-CN', { maximumFractionDigits: 2 })
    : '-';
}

function directTotal(row: DirectRow): number {
  return row.main + row.labor + row.consu + row.equip;
}

export function AaceClass4Page(): JSX.Element {
  const { projectId, error: scopeError } = useProjectScope();
  const [defaults, setDefaults] = useState<AaceClass4DefaultsResponse | null>(null);
  const [loadingDefaults, setLoadingDefaults] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [projectName, setProjectName] = useState('');
  const [currency, setCurrency] = useState('RMB');
  const [exchangeRate, setExchangeRate] = useState(7.514);
  const [samples, setSamples] = useState(10000);
  const [seed, setSeed] = useState(42);
  const [estimateName, setEstimateName] = useState('');

  const [direct, setDirect] = useState<DirectRow[]>([]);
  const [indirect, setIndirect] = useState<GroupRow[]>([]);
  const [taxes, setTaxes] = useState<TaxRow[]>([]);
  const [owner, setOwner] = useState<GroupRow[]>([]);
  const [riskFactors, setRiskFactors] = useState<RiskRow[]>([]);

  const [result, setResult] = useState<AaceClass4CalcResponse | null>(null);
  const [estimates, setEstimates] = useState<AaceClass4EstimateSummary[]>([]);
  const [activeEstimateId, setActiveEstimateId] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [listLoading, setListLoading] = useState(false);

  useEffect(() => {
    if (!projectId) {
      setDefaults(null);
      return;
    }
    let cancelled = false;
    setLoadingDefaults(true);
    void costEstApi
      .aaceDefaults(projectId)
      .then((d) => {
        if (cancelled) return;
        setDefaults(d);
        setCurrency(d.currency);
        setExchangeRate(d.exchange_rate);
        setDirect(
          d.direct_disciplines.map((x) => ({
            code: x.code,
            name: x.name,
            main: 0,
            labor: 0,
            consu: 0,
            equip: 0,
          })),
        );
        setIndirect(
          d.indirect_groups.map((g) => ({
            key: g.key,
            name: g.name,
            amount: 0,
            risk_factors: [...g.risk_factors],
          })),
        );
        setOwner(
          d.owner_groups.map((g) => ({
            key: g.key,
            name: g.name,
            amount: 0,
            risk_factors: [...g.risk_factors],
          })),
        );
        setRiskFactors(
          d.risk_factors.map((f) => ({
            name: f.name,
            min: f.min,
            mode: f.mode,
            max: f.max,
            description: f.description ?? '',
          })),
        );
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(describePcsError(e, '请求失败'));
      })
      .finally(() => {
        if (!cancelled) setLoadingDefaults(false);
      });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const refreshEstimates = (pid: string) => {
    setListLoading(true);
    void costEstApi
      .aaceListEstimates(pid)
      .then((r) => setEstimates(r.items))
      .catch((e: unknown) => setError(describePcsError(e, '请求失败')))
      .finally(() => setListLoading(false));
  };

  useEffect(() => {
    if (!projectId) {
      setEstimates([]);
      return;
    }
    refreshEstimates(projectId);
  }, [projectId]);

  const updateDirect = (code: string, key: ElementKey, value: number) => {
    setDirect((prev) =>
      prev.map((r) => (r.code === code ? { ...r, [key]: value } : r)),
    );
  };

  const updateGroup = (
    kind: 'indirect' | 'owner',
    key: string,
    amount: number,
  ) => {
    const setter = kind === 'indirect' ? setIndirect : setOwner;
    setter((prev) =>
      prev.map((r) => (r.key === key ? { ...r, amount } : r)),
    );
  };

  const updateTax = (index: number, patch: Partial<TaxRow>) => {
    setTaxes((prev) =>
      prev.map((r, i) => (i === index ? { ...r, ...patch } : r)),
    );
  };

  const updateRisk = (
    name: string,
    field: 'min' | 'mode' | 'max',
    value: number,
  ) => {
    setRiskFactors((prev) =>
      prev.map((r) => (r.name === name ? { ...r, [field]: value } : r)),
    );
  };

  const buildBasePayload = () => ({
    project_name: projectName,
    currency,
    exchange_rate: exchangeRate,
    direct: direct.map((r) => ({
      code: r.code,
      name: r.name,
      main: r.main,
      labor: r.labor,
      consu: r.consu,
      equip: r.equip,
    })),
    indirect: indirect.map((g) => ({
      key: g.key,
      name: g.name,
      amount: g.amount,
      risk_factors: g.risk_factors,
    })),
    tax_items: taxes.map((t) => ({
      code: t.code,
      description: t.description,
      amount: t.amount,
    })),
    owner_groups: owner.map((g) => ({
      key: g.key,
      name: g.name,
      amount: g.amount,
      risk_factors: g.risk_factors,
    })),
    risk_factors: riskFactors.map((f) => ({
      name: f.name,
      min: f.min,
      mode: f.mode,
      max: f.max,
      description: f.description,
    })),
    monte_carlo_samples: samples,
    random_seed: seed,
  });

  const handleCalculate = async () => {
    if (!projectId) {
      setError('请先选择项目');
      return;
    }
    setError(null);
    setCalculating(true);
    try {
      const res = await costEstApi.aaceCalculate({
        ...buildBasePayload(),
        project_id: projectId,
      });
      setResult(res);
    } catch (e: unknown) {
      setError(describePcsError(e, '请求失败'));
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async () => {
    if (!projectId) {
      setError('请先选择项目');
      return;
    }
    if (!estimateName.trim()) {
      setError('请填写估算名称');
      return;
    }
    setError(null);
    setSaving(true);
    try {
      const saved = await costEstApi.aaceCreateEstimate({
        ...buildBasePayload(),
        project_id: projectId,
        name: estimateName.trim(),
      });
      setResult(saved.result);
      setActiveEstimateId(saved.estimate_id);
      refreshEstimates(projectId);
      message.success('估算已保存');
    } catch (e: unknown) {
      setError(describePcsError(e, '请求失败'));
    } finally {
      setSaving(false);
    }
  };

  const applyEstimateInputs = (
    saved: AaceClass4EstimateResponse,
    baseDefaults: AaceClass4DefaultsResponse | null,
  ) => {
    const inp = saved.input_json;
    setProjectName(inp.project_name ?? '');
    setCurrency(inp.currency ?? 'RMB');
    setExchangeRate(inp.exchange_rate ?? 7.514);
    setSamples(inp.monte_carlo_samples ?? 10000);
    setSeed(inp.random_seed ?? 42);
    const directByCode = new Map(
      (inp.direct ?? []).map((d) => [d.code, d]),
    );
    setDirect((prev) => {
      const base = baseDefaults?.direct_disciplines ?? [];
      if (base.length > 0) {
        return base.map((d) => {
          const savedRow = directByCode.get(d.code);
          return {
            code: d.code,
            name: d.name,
            main: savedRow?.main ?? 0,
            labor: savedRow?.labor ?? 0,
            consu: savedRow?.consu ?? 0,
            equip: savedRow?.equip ?? 0,
          };
        });
      }
      return prev.map((r) => {
        const savedRow = directByCode.get(r.code);
        return savedRow
          ? {
              code: r.code,
              name: r.name,
              main: savedRow.main ?? 0,
              labor: savedRow.labor ?? 0,
              consu: savedRow.consu ?? 0,
              equip: savedRow.equip ?? 0,
            }
          : r;
      });
    });
    setIndirect(
      (inp.indirect ?? []).map((g) => ({
        key: g.key,
        name: g.name ?? g.key,
        amount: g.amount ?? 0,
        risk_factors: [...(g.risk_factors ?? [])],
      })),
    );
    setOwner(
      (inp.owner_groups ?? []).map((g) => ({
        key: g.key,
        name: g.name ?? g.key,
        amount: g.amount ?? 0,
        risk_factors: [...(g.risk_factors ?? [])],
      })),
    );
    setTaxes(
      (inp.tax_items ?? []).map((t) => ({
        uid: makeTaxUid(),
        code: t.code ?? '',
        description: t.description ?? '',
        amount: t.amount ?? 0,
      })),
    );
    const overrides = new Map(
      (inp.risk_factors ?? []).map((f) => [f.name, f]),
    );
    setRiskFactors((prev) => {
      const source = baseDefaults?.risk_factors ?? prev;
      return source.map((f) => {
        const o = overrides.get(f.name);
        return {
          name: f.name,
          min: o?.min ?? f.min,
          mode: o?.mode ?? f.mode,
          max: o?.max ?? f.max,
          description: o?.description ?? f.description ?? '',
        };
      });
    });
  };

  const handleLoad = async (id: string) => {
    setError(null);
    try {
      const saved = await costEstApi.aaceGetEstimate(id);
      applyEstimateInputs(saved, defaults);
      setResult(saved.result);
      setActiveEstimateId(saved.estimate_id);
      setEstimateName(saved.name);
    } catch (e: unknown) {
      setError(describePcsError(e, '请求失败'));
    }
  };

  const handleDelete = async (id: string) => {
    setError(null);
    try {
      await costEstApi.aaceDeleteEstimate(id);
      if (activeEstimateId === id) setActiveEstimateId(null);
      if (projectId) refreshEstimates(projectId);
    } catch (e: unknown) {
      setError(describePcsError(e, '请求失败'));
    }
  };

  const directColumns: ColumnsType<DirectRow> = useMemo(
    () => [
      { title: '编号', dataIndex: 'code', width: 70 },
      { title: '专业', dataIndex: 'name', width: 120 },
      ...ELEMENTS.map((e) => ({
        title: e.label,
        dataIndex: e.key,
        width: 140,
        render: (_: unknown, row: DirectRow) => (
          <InputNumber
            size="small"
            min={0}
            value={row[e.key]}
            style={{ width: '100%' }}
            data-testid={`aace-direct-${e.key}-${row.code}`}
            onChange={(v) => updateDirect(row.code, e.key, Number(v ?? 0))}
          />
        ),
      })),
      {
        title: '合计',
        key: 'total',
        width: 130,
        render: (_: unknown, row: DirectRow) => fmt(directTotal(row)),
      },
    ],
    [],
  );

  const groupColumns = (
    kind: 'indirect' | 'owner',
  ): ColumnsType<GroupRow> => [
    { title: '费用组', dataIndex: 'name', width: 160 },
    {
      title: '金额',
      dataIndex: 'amount',
      width: 180,
      render: (_: unknown, row: GroupRow) => (
        <InputNumber
          size="small"
          min={0}
          value={row.amount}
          style={{ width: '100%' }}
          data-testid={`aace-${kind}-amount-${row.key}`}
          onChange={(v) => updateGroup(kind, row.key, Number(v ?? 0))}
        />
      ),
    },
    {
      title: '风险因子',
      dataIndex: 'risk_factors',
      render: (names: string[]) => (
        <Space size={4} wrap>
          {names.map((n) => (
            <Tag key={n}>{n}</Tag>
          ))}
        </Space>
      ),
    },
  ];

  const taxColumns: ColumnsType<TaxRow> = [
    {
      title: '代码',
      dataIndex: 'code',
      width: 90,
      render: (_: unknown, row: TaxRow, idx: number) => (
        <Input
          size="small"
          value={row.code}
          onChange={(e) => updateTax(idx, { code: e.target.value })}
        />
      ),
    },
    {
      title: '描述',
      dataIndex: 'description',
      render: (_: unknown, row: TaxRow, idx: number) => (
        <Input
          size="small"
          value={row.description}
          onChange={(e) => updateTax(idx, { description: e.target.value })}
        />
      ),
    },
    {
      title: '金额',
      dataIndex: 'amount',
      width: 170,
      render: (_: unknown, row: TaxRow, idx: number) => (
        <InputNumber
          size="small"
          min={0}
          value={row.amount}
          style={{ width: '100%' }}
          onChange={(v) => updateTax(idx, { amount: Number(v ?? 0) })}
        />
      ),
    },
    {
      title: '操作',
      width: 80,
      render: (_: unknown, _row: TaxRow, idx: number) => (
        <Button
          size="small"
          danger
          type="link"
          onClick={() => setTaxes((prev) => prev.filter((_, i) => i !== idx))}
        >
          删除
        </Button>
      ),
    },
  ];

  const riskColumns: ColumnsType<RiskRow> = [
    { title: '因子', dataIndex: 'name', width: 170 },
    ...(['min', 'mode', 'max'] as const).map((field) => ({
      title: field === 'min' ? 'Min' : field === 'mode' ? 'Mode' : 'Max',
      dataIndex: field,
      width: 110,
      render: (_: unknown, row: RiskRow) => (
        <InputNumber
          size="small"
          min={0}
          step={0.01}
          value={row[field]}
          style={{ width: '100%' }}
          data-testid={`aace-rf-${field}-${row.name}`}
          onChange={(v) => updateRisk(row.name, field, Number(v ?? 0))}
        />
      ),
    })),
    { title: '说明', dataIndex: 'description' },
  ];

  const savedColumns: ColumnsType<AaceClass4EstimateSummary> = [
    { title: '名称', dataIndex: 'name' },
    {
      title: '基础合计',
      dataIndex: 'base_total',
      render: (v: number) => fmt(v),
    },
    { title: 'P50', dataIndex: 'p50_total', render: (v: number) => fmt(v) },
    { title: 'P85', dataIndex: 'p85_total', render: (v: number) => fmt(v) },
    {
      title: '操作',
      width: 140,
      render: (_: unknown, row: AaceClass4EstimateSummary) => (
        <Space size={4}>
          <Button
            size="small"
            type="link"
            data-testid={`aace-load-${row.estimate_id}`}
            onClick={() => handleLoad(row.estimate_id)}
          >
            加载
          </Button>
          <Button
            size="small"
            type="link"
            danger
            data-testid={`aace-delete-${row.estimate_id}`}
            onClick={() => handleDelete(row.estimate_id)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  const directResultColumns: ColumnsType<AaceClass4CalcResponse['direct'][number]> = [
    { title: '编号', dataIndex: 'code', width: 70 },
    { title: '专业', dataIndex: 'name', width: 120 },
    ...ELEMENTS.map((e) => ({
      title: e.label,
      dataIndex: e.key,
      render: (v: number) => fmt(v),
    })),
    { title: '合计', dataIndex: 'total', render: (v: number) => fmt(v) },
    {
      title: '确定性 Mode 成本',
      dataIndex: 'mode_cost',
      render: (v: number) => fmt(v),
    },
  ];

  const groupResultColumns: ColumnsType<AaceClass4CalcResponse['indirect'][number]> = [
    { title: '费用组', dataIndex: 'name' },
    { title: '金额', dataIndex: 'amount', render: (v: number) => fmt(v) },
    {
      title: '风险因子',
      dataIndex: 'risk_factors',
      render: (names: string[]) => (
        <Space size={4} wrap>
          {names.map((n) => (
            <Tag key={n}>{n}</Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '确定性 Mode 成本',
      dataIndex: 'mode_cost',
      render: (v: number) => fmt(v),
    },
  ];

  if (loadingDefaults) {
    return (
      <div data-testid="aace-class4-page">
        <PageHeader title="AACE Class 4 全投资估算" actions={<span />} />
        <Spin tip="加载风险因子库…">
          <div style={{ minHeight: 200 }} />
        </Spin>
      </div>
    );
  }

  return (
    <div data-testid="aace-class4-page">
      <PageHeader
        title="AACE Class 4 全投资估算"
        actions={
          <Space>
            <Button
              data-testid="aace-calculate"
              type="primary"
              loading={calculating}
              onClick={handleCalculate}
            >
              计算与风险分析
            </Button>
            <Button
              data-testid="aace-save"
              loading={saving}
              onClick={handleSave}
            >
              保存估算
            </Button>
          </Space>
        }
      />

      {scopeError && (
        <Alert type="warning" message={scopeError} style={{ marginBottom: 12 }} />
      )}
      {!projectId && (
        <Alert
          type="info"
          data-testid="aace-no-project"
          message="请先在顶栏选择项目后再计算 / 保存估算。"
          style={{ marginBottom: 12 }}
        />
      )}
      {error && (
        <Alert
          type="error"
          data-testid="aace-error"
          message={error}
          closable
          onClose={() => setError(null)}
          style={{ marginBottom: 12 }}
        />
      )}

      <Card size="small" title="基本参数" style={{ marginBottom: 12 }}>
        <Row gutter={[12, 12]}>
          <Col span={6}>
            <Typography.Text>项目名称</Typography.Text>
            <Input
              value={projectName}
              placeholder="估算项目名称"
              onChange={(e) => setProjectName(e.target.value)}
            />
          </Col>
          <Col span={3}>
            <Typography.Text>币种</Typography.Text>
            <Input
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
            />
          </Col>
          <Col span={3}>
            <Typography.Text>汇率（1 USD）</Typography.Text>
            <InputNumber
              min={0.0001}
              value={exchangeRate}
              style={{ width: '100%' }}
              onChange={(v) => setExchangeRate(Number(v ?? 0))}
            />
          </Col>
          <Col span={3}>
            <Typography.Text>模拟次数</Typography.Text>
            <InputNumber
              min={100}
              max={100000}
              value={samples}
              style={{ width: '100%' }}
              onChange={(v) => setSamples(Number(v ?? 100))}
            />
          </Col>
          <Col span={3}>
            <Typography.Text>随机种子</Typography.Text>
            <InputNumber
              value={seed}
              style={{ width: '100%' }}
              onChange={(v) => setSeed(Number(v ?? 0))}
            />
          </Col>
          <Col span={6}>
            <Typography.Text>估算名称（保存用）</Typography.Text>
            <Input
              data-testid="aace-estimate-name"
              value={estimateName}
              placeholder="如：方案一"
              onChange={(e) => setEstimateName(e.target.value)}
            />
          </Col>
        </Row>
      </Card>

      <Card size="small" title="A. 直接费（按专业 × 四要素）" style={{ marginBottom: 12 }}>
        <Table
          rowKey="code"
          size="small"
          pagination={false}
          columns={directColumns}
          dataSource={direct}
          scroll={{ x: 1000 }}
        />
      </Card>

      <Row gutter={12} style={{ marginBottom: 12 }}>
        <Col span={12}>
          <Card size="small" title="B. 间接费（5 组）">
            <Table
              rowKey="key"
              size="small"
              pagination={false}
              columns={groupColumns('indirect')}
              dataSource={indirect}
            />
          </Card>
        </Col>
        <Col span={12}>
          <Card size="small" title="D. 业主费用（3 组）">
            <Table
              rowKey="key"
              size="small"
              pagination={false}
              columns={groupColumns('owner')}
              dataSource={owner}
            />
          </Card>
        </Col>
      </Row>

      <Card
        size="small"
        title="C. 税金与其他（确定性，无风险因子）"
        style={{ marginBottom: 12 }}
        extra={
          <Button
            size="small"
            data-testid="aace-add-tax"
            onClick={() =>
              setTaxes((prev) => [
                ...prev,
                { uid: makeTaxUid(), code: '', description: '', amount: 0 },
              ])
            }
          >
            添加税金项
          </Button>
        }
      >
        <Table
          rowKey="uid"
          size="small"
          pagination={false}
          columns={taxColumns}
          dataSource={taxes}
          locale={{ emptyText: '暂无税金项' }}
        />
      </Card>

      <Card
        size="small"
        title={`风险因子（${riskFactors.length} 个 · 三角分布 Min/Mode/Max）`}
        style={{ marginBottom: 12 }}
      >
        <Table
          rowKey="name"
          size="small"
          pagination={false}
          columns={riskColumns}
          dataSource={riskFactors}
          scroll={{ y: 260 }}
        />
      </Card>

      {result && (
        <Card
          size="small"
          title="估算结果与概率分析"
          data-testid="aace-result"
          style={{ marginBottom: 12 }}
        >
          <Row gutter={12} style={{ marginBottom: 16 }}>
            <Col span={4}>
              <Statistic
                title="基础合计"
                value={result.base_total}
                precision={2}
              />
            </Col>
            <Col span={4}>
              <Statistic
                title="确定性 Mode 合计"
                value={result.mode_total}
                precision={2}
              />
            </Col>
            <Col span={4}>
              <Statistic
                title="P10"
                value={result.monte_carlo.p10}
                precision={2}
              />
            </Col>
            <Col span={4}>
              <Statistic
                title="P50"
                value={result.monte_carlo.p50}
                precision={2}
              />
            </Col>
            <Col span={4}>
              <Statistic
                title="P85（推荐）"
                value={result.monte_carlo.p85}
                precision={2}
              />
            </Col>
            <Col span={4}>
              <Statistic
                title="P90"
                value={result.monte_carlo.p90}
                precision={2}
              />
            </Col>
          </Row>

          <Typography.Title level={5}>A. 直接费</Typography.Title>
          <Table
            rowKey="code"
            size="small"
            pagination={false}
            columns={directResultColumns}
            dataSource={result.direct}
            scroll={{ x: 1000 }}
            style={{ marginBottom: 16 }}
          />

          <Typography.Title level={5}>B. 间接费</Typography.Title>
          <Table
            rowKey="key"
            size="small"
            pagination={false}
            columns={groupResultColumns}
            dataSource={result.indirect}
            style={{ marginBottom: 16 }}
          />

          <Typography.Title level={5}>C. 税金与其他</Typography.Title>
          <Table
            rowKey={(row) => `${row.code}-${row.description}`}
            size="small"
            pagination={false}
            dataSource={result.tax}
            style={{ marginBottom: 16 }}
            columns={[
              { title: '代码', dataIndex: 'code' },
              { title: '描述', dataIndex: 'description' },
              {
                title: '金额',
                dataIndex: 'amount',
                render: (v: number) => fmt(v),
              },
            ]}
          />

          <Typography.Title level={5}>D. 业主费用</Typography.Title>
          <Table
            rowKey="key"
            size="small"
            pagination={false}
            columns={groupResultColumns}
            dataSource={result.owner}
            style={{ marginBottom: 16 }}
          />

          <Typography.Title level={5}>蒙特卡洛统计</Typography.Title>
          <Row gutter={12} style={{ marginBottom: 16 }}>
            {(
              [
                ['P10', result.monte_carlo.p10],
                ['P20', result.monte_carlo.p20],
                ['P50', result.monte_carlo.p50],
                ['P80', result.monte_carlo.p80],
                ['P85', result.monte_carlo.p85],
                ['P90', result.monte_carlo.p90],
                ['P95', result.monte_carlo.p95],
                ['均值', result.monte_carlo.mean],
                ['标准差', result.monte_carlo.std_dev],
                ['变异系数', result.monte_carlo.coefficient_of_variation],
                ['最小值', result.monte_carlo.min],
                ['最大值', result.monte_carlo.max],
              ] as const
            ).map(([label, value]) => (
              <Col span={4} key={label} style={{ marginBottom: 8 }}>
                <Statistic title={label} value={value} precision={2} />
              </Col>
            ))}
          </Row>

          <Typography.Title level={5}>不可预见费</Typography.Title>
          <Table
            rowKey="scheme"
            size="small"
            pagination={false}
            dataSource={result.contingency}
            style={{ marginBottom: 16 }}
            columns={[
              {
                title: '方案',
                dataIndex: 'scheme',
                render: (v: string, row) => (
                  <Space>
                    <span>{v}</span>
                    {row.recommended && <Tag color="green">推荐</Tag>}
                  </Space>
                ),
              },
              {
                title: '置信度',
                dataIndex: 'confidence',
                render: (v: string | null) => v ?? '-',
              },
              {
                title: '总额',
                dataIndex: 'total',
                render: (v: number) => fmt(v),
              },
              {
                title: '不可预见费',
                dataIndex: 'contingency',
                render: (v: number) => fmt(v),
              },
              {
                title: '比例',
                dataIndex: 'ratio',
                render: (v: number) => `${(v * 100).toFixed(2)}%`,
              },
            ]}
          />

          <Typography.Title level={5}>一致性检查</Typography.Title>
          <Space wrap>
            {result.checks.map((c) => (
              <Tag key={c.name} color={c.passed ? 'green' : 'red'}>
                {c.name}：{c.passed ? '通过' : '未通过'}（{c.detail}）
              </Tag>
            ))}
          </Space>
        </Card>
      )}

      <Card
        size="small"
        title="已保存估算"
        extra={
          <Button
            size="small"
            onClick={() => projectId && refreshEstimates(projectId)}
            disabled={!projectId}
            loading={listLoading}
          >
            刷新
          </Button>
        }
      >
        <Table
          rowKey="estimate_id"
          size="small"
          pagination={false}
          columns={savedColumns}
          dataSource={estimates}
          locale={{ emptyText: '当前项目暂无已保存估算' }}
        />
      </Card>
    </div>
  );
}

export default AaceClass4Page;
