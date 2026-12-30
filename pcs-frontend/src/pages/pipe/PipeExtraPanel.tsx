/**
 * PIPE 批 B 扩展计算面板（挂在 PipeComputePage「扩展计算」Tab）。
 *
 * 6 组 Tab：
 * - 管线：单相管线 / 串联管线（每段一条记录）
 * - Eaton-Cunliffe：Eaton 持液率 / Cunliffe 集液器
 * - 两相冲刷：API14E 冲蚀速度 / API14E 压降 / Salama-Venkatesh 冲蚀
 * - 两相尺寸：API14E 最小管径 / API14E 选径链
 * - Beggs-Brill 持液率
 * - 壁厚：无缝管 / 焊接管（含「查许用应力」按钮 → GET /common/allowable-stress）
 */
import { useCallback, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import {
  Button,
  Card,
  Col,
  Form,
  Input,
  InputNumber,
  message,
  Row,
  Select,
  Space,
  Tag,
  Tabs,
  Typography,
} from 'antd';

import { commonQueryApi } from '../../api/common';
import { pipeCalcApi } from '../../api/pipeCalc';
import type {
  LineSizingCalcResponse,
  LineSizingFields,
  LinkedLineSizingResultResponse,
  LinkedLinesRequest,
} from '../../api/pipeCalcTypes';
import { recordActionsApi } from '../../api/recordActions';
import {
  PsvKeyValueTable,
  PsvRecordsTable,
} from '../psv/psvCalcShared';
import {
  pcsErrorMessage,
  suggestNextTag,
  usePsvRecords,
} from '../psv/psvCalcUtils';
import { PipeExtraEntry } from './PipeExtraEntry';
import {
  api14eErosionEntry,
  api14ePipeChainEntry,
  api14ePipeSizeEntry,
  api14ePressureDropEntry,
  beggsBrillEntry,
  cunliffeEntry,
  eatonHoldupEntry,
  lineSizingEntry,
  resultRowsFrom,
  salamaEntry,
  wallSeamlessEntry,
  wallWeldedEntry,
} from './pipeExtraConfig';

interface Props {
  projectId: string | null;
  workspaceId: string | null;
}

const PHASE_OPTIONS = [
  { value: 'LIQUID', label: '液相' },
  { value: 'GAS', label: '气相' },
];

// ---------------------------------------------------------------------------
// 壁厚：许用应力查询（GET /common/allowable-stress）
// ---------------------------------------------------------------------------

function AllowableStressHelper({
  onFill,
}: {
  onFill: (stressMpa: number) => void;
}): JSX.Element {
  const [material, setMaterial] = useState('A106-GrB');
  const [tempC, setTempC] = useState<number | null>(100);
  const [loading, setLoading] = useState(false);
  const [info, setInfo] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const handleQuery = async (): Promise<void> => {
    if (!material.trim() || tempC === null) {
      setErr('请填写材料牌号与温度');
      return;
    }
    setLoading(true);
    setErr(null);
    setInfo(null);
    try {
      const r = await commonQueryApi.allowableStress(material.trim(), tempC);
      onFill(r.stress_mpa);
      setInfo(
        `S = ${r.stress_mpa} MPa（${r.source}${r.interpolated ? '，插值' : ''}）已填入下方`,
      );
    } catch (e: unknown) {
      setErr(pcsErrorMessage(e, '查询许用应力失败'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      data-testid="pipe-extra-allowable-stress-helper"
      style={{ marginBottom: 8 }}
    >
      <Row gutter={8} align="bottom">
        <Col span={10}>
          <Form.Item label="材料牌号" style={{ marginBottom: 0 }}>
            <Input
              data-testid="pipe-extra-allowable-material"
              value={material}
              onChange={(e) => setMaterial(e.target.value)}
            />
          </Form.Item>
        </Col>
        <Col span={7}>
          <Form.Item label="温度 (°C)" style={{ marginBottom: 0 }}>
            <InputNumber
              data-testid="pipe-extra-allowable-temp"
              value={tempC}
              style={{ width: '100%' }}
              onChange={(v) => setTempC(v ?? null)}
            />
          </Form.Item>
        </Col>
        <Col span={7}>
          <Button
            data-testid="pipe-extra-allowable-query"
            onClick={() => void handleQuery()}
            loading={loading}
            style={{ width: '100%' }}
          >
            查许用应力
          </Button>
        </Col>
      </Row>
      {info && (
        <Typography.Text
          type="secondary"
          data-testid="pipe-extra-allowable-info"
        >
          {info}
        </Typography.Text>
      )}
      {err && (
        <Typography.Text type="danger" data-testid="pipe-extra-allowable-error">
          {err}
        </Typography.Text>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// 串联管线（每段一条记录）
// ---------------------------------------------------------------------------

interface LineForm {
  fluid_phase: 'LIQUID' | 'GAS';
  inlet_pressure_kpa: number | null;
  viscosity_cp: number | null;
  inner_diameter_mm: number | null;
  roughness_m: number | null;
  mass_flow_kg_h: number | null;
  density_kg_m3: number | null;
  straight_length_m: number | null;
}

const LINE_DEFAULT: LineForm = {
  fluid_phase: 'LIQUID',
  inlet_pressure_kpa: 500,
  viscosity_cp: 1.0,
  inner_diameter_mm: 100,
  roughness_m: 0.000046,
  mass_flow_kg_h: 36000,
  density_kg_m3: 1000,
  straight_length_m: 100,
};

const LINE_FIELD_DEFS: Array<{
  name: keyof LineForm;
  label: string;
  step?: number;
}> = [
  { name: 'inlet_pressure_kpa', label: '入口压力 (kPa)' },
  { name: 'viscosity_cp', label: '黏度 (cP)' },
  { name: 'inner_diameter_mm', label: '内径 (mm)' },
  { name: 'roughness_m', label: '粗糙度 (m)', step: 0.00001 },
  { name: 'mass_flow_kg_h', label: '质量流量 (kg/h)' },
  { name: 'density_kg_m3', label: '密度 (kg/m³)' },
  { name: 'straight_length_m', label: '直管长度 (m)' },
];

function lineToFields(line: LineForm): LineSizingFields | null {
  const nums: Array<number | null> = [
    line.inlet_pressure_kpa,
    line.viscosity_cp,
    line.inner_diameter_mm,
    line.mass_flow_kg_h,
    line.density_kg_m3,
    line.straight_length_m,
  ];
  if (nums.some((v) => v === null)) return null;
  return {
    fluid_phase: line.fluid_phase,
    inlet_pressure_kpa: line.inlet_pressure_kpa ?? 0,
    viscosity_cp: line.viscosity_cp ?? 0,
    inner_diameter_mm: line.inner_diameter_mm ?? 0,
    schedule: 'STD',
    roughness_m: line.roughness_m,
    mass_flow_kg_h: line.mass_flow_kg_h ?? 0,
    density_kg_m3: line.density_kg_m3 ?? 0,
    design_margin_pct: 0,
    straight_length_m: line.straight_length_m ?? 0,
    elevation_change_m: 0,
    fittings_method: 'K',
    erosional_c_factor: 122,
    linked_to_previous: false,
  };
}

function LinkedLinesPanel({ projectId, workspaceId }: Props): JSX.Element {
  const listApi = useCallback(
    (pid: string) => pipeCalcApi.linkedLines.list(pid),
    [],
  );
  const recordList = usePsvRecords<LinkedLineSizingResultResponse>(
    listApi,
    projectId,
    'CH',
  );
  const [tagEdited, setTagEdited] = useState(false);
  const [baseTag, setBaseTag] = useState('CH-001');
  const [prevProject, setPrevProject] = useState<string | null>(projectId);

  useEffect(() => {
    if (prevProject !== projectId) {
      setPrevProject(projectId);
      setTagEdited(false);
    }
  }, [prevProject, projectId]);

  useEffect(() => {
    if (tagEdited) return;
    const bases = recordList.records.map((r) => r.chain_tag);
    setBaseTag(suggestNextTag('CH', bases));
  }, [recordList.records, tagEdited]);

  const [lines, setLines] = useState<LineForm[]>(() => [
    { ...LINE_DEFAULT },
    { ...LINE_DEFAULT },
  ]);
  const [results, setResults] = useState<LineSizingCalcResponse[] | null>(null);
  const [savedRows, setSavedRows] = useState<
    LinkedLineSizingResultResponse[] | null
  >(null);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msgApi, msgCtx] = message.useMessage();

  const patchLine = (idx: number, p: Partial<LineForm>) =>
    setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, ...p } : l)));

  const buildRequest = (): LinkedLinesRequest | null => {
    if (!projectId || !workspaceId) {
      setError('请先选择项目和工作区');
      return null;
    }
    const tag = baseTag.trim();
    if (!tag) {
      setError('请填写位号（同一项目内唯一）');
      return null;
    }
    if (lines.length === 0) {
      setError('至少需要一段管线');
      return null;
    }
    const built: LineSizingFields[] = [];
    for (let i = 0; i < lines.length; i += 1) {
      const f = lineToFields(lines[i]);
      if (!f) {
        setError(`第 ${i + 1} 段请填写完整的必填数值`);
        return null;
      }
      built.push(f);
    }
    return {
      project_id: projectId,
      workspace_id: workspaceId,
      tag_number: tag,
      sign_status: 'DRAFT',
      lines: built,
    };
  };

  const handleCalculate = async (): Promise<void> => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await pipeCalcApi.linkedLines.calculate(req);
      setResults(r);
      setSavedRows(null);
      setSubmitted(false);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      setResults(null);
      setSavedRows(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<
    LinkedLineSizingResultResponse[] | null
  > => {
    if (savedRows) return savedRows;
    if (!results) return null;
    const req = buildRequest();
    if (!req) return null;
    setError(null);
    setSaving(true);
    try {
      const rows = await pipeCalcApi.linkedLines.save(req);
      setSavedRows(rows);
      recordList.refresh();
      msgApi.success(`已保存 ${rows.length} 条记录`);
      return rows;
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '保存失败'));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async (): Promise<void> => {
    if (!results || submitted) return;
    setError(null);
    try {
      const rows = await handleSave();
      if (!rows) return;
      await Promise.all(
        rows.map((r) =>
          recordActionsApi.submitApproval('LinkedLineSizingResult', r.id),
        ),
      );
      setSubmitted(true);
      recordList.refresh();
      msgApi.success('已提交校审');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '提交校审失败'));
    }
  };

  const prefix = 'pipe-extra-linked-lines';

  return (
    <div data-testid={`${prefix}-panel`}>
      {msgCtx}
      <Typography.Title level={5} style={{ marginTop: 0 }}>
        串联管线（每段一条记录）
      </Typography.Title>
      <Form layout="vertical">
        {lines.map((line, idx) => (
          <Card
            key={idx}
            size="small"
            title={`第 ${idx + 1} 段`}
            style={{ marginBottom: 8 }}
            data-testid={`${prefix}-line-${idx}`}
            extra={
              lines.length > 1 ? (
                <Button
                  size="small"
                  danger
                  data-testid={`${prefix}-remove-${idx}`}
                  onClick={() =>
                    setLines((prev) => prev.filter((_, i) => i !== idx))
                  }
                >
                  删除
                </Button>
              ) : null
            }
          >
            <Row gutter={8}>
              <Col span={12}>
                <Form.Item label="流体相态" style={{ marginBottom: 4 }}>
                  <Select
                    data-testid={`${prefix}-phase-${idx}`}
                    value={line.fluid_phase}
                    options={PHASE_OPTIONS}
                    onChange={(v) =>
                      patchLine(idx, { fluid_phase: v as 'LIQUID' | 'GAS' })
                    }
                  />
                </Form.Item>
              </Col>
              <Col span={12} />
              {LINE_FIELD_DEFS.map((f) => (
                <Col span={12} key={f.name}>
                  <Form.Item label={f.label} style={{ marginBottom: 4 }}>
                    <InputNumber
                      data-testid={`${prefix}-${f.name}-${idx}`}
                      value={line[f.name] as number | null}
                      step={f.step}
                      style={{ width: '100%' }}
                      onChange={(v) => patchLine(idx, { [f.name]: v ?? null })}
                    />
                  </Form.Item>
                </Col>
              ))}
            </Row>
          </Card>
        ))}
        <Button
          size="small"
          data-testid={`${prefix}-add-line`}
          onClick={() => setLines((prev) => [...prev, { ...LINE_DEFAULT }])}
          style={{ marginBottom: 8 }}
        >
          添加一段
        </Button>
        <Form.Item
          label="位号（保存时每段自动追加 -01 / -02…）"
          style={{ marginBottom: 8 }}
        >
          <Input
            data-testid={`${prefix}-tag`}
            value={baseTag}
            onChange={(e) => {
              setTagEdited(true);
              setBaseTag(e.target.value);
            }}
          />
        </Form.Item>
      </Form>

      <Space style={{ marginTop: 8 }} wrap>
        <Button
          type="primary"
          data-testid={`${prefix}-calculate`}
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid={`${prefix}-save`}
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!results || Boolean(savedRows) || submitted}
        >
          保存
        </Button>
        <Button
          data-testid={`${prefix}-submit-review`}
          onClick={() => void handleSubmitReview()}
          loading={saving}
          disabled={!results || submitted}
        >
          提交校审
        </Button>
        {savedRows && (
          <Tag
            color={submitted ? 'processing' : 'green'}
            data-testid={`${prefix}-save-status`}
          >
            {submitted ? '已提交校审' : `已保存 ${savedRows.length} 条`}
          </Tag>
        )}
      </Space>

      <Card
        title="结果"
        size="small"
        style={{ marginTop: 12 }}
        data-testid={`${prefix}-result-card`}
      >
        {error && (
          <Typography.Text type="danger" data-testid={`${prefix}-error`}>
            {error}
          </Typography.Text>
        )}
        {results ? (
          results.map((r, idx) => (
            <div key={idx} data-testid={`${prefix}-result-${idx}`}>
              <Typography.Text strong>
                第 {idx + 1} 段（入口 {r.inlet_pressure_kpa} kPa → 出口{' '}
                {r.outlet_pressure_kpa} kPa）
              </Typography.Text>
              <PsvKeyValueTable
                rows={resultRowsFrom(r)}
                testId={`${prefix}-result-table-${idx}`}
              />
            </div>
          ))
        ) : (
          !error && (
            <Typography.Text type="secondary">
              填写各段条件后点击「计算」。
            </Typography.Text>
          )
        )}
      </Card>

      <Card
        title="历史记录"
        size="small"
        style={{ marginTop: 12 }}
        data-testid={`${prefix}-records-card`}
      >
        {recordList.listError && (
          <Typography.Text type="danger">{recordList.listError}</Typography.Text>
        )}
        <PsvRecordsTable
          rows={recordList.records}
          loading={recordList.loading}
          testId={`${prefix}-records-table`}
          extraColumns={[
            { title: '链位号', dataIndex: 'chain_tag', key: 'chain_tag' },
            { title: '段序', dataIndex: 'chain_index', key: 'chain_index' },
            {
              title: '摩擦压降 (kPa)',
              dataIndex: 'friction_drop_kpa',
              key: 'friction_drop_kpa',
            },
          ]}
        />
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// 分组 Tab
// ---------------------------------------------------------------------------

interface GroupItem {
  key: string;
  label: string;
  node: ReactNode;
}

function GroupTabs({
  items,
  testId,
}: {
  items: GroupItem[];
  testId: string;
}): JSX.Element {
  return (
    <Tabs
      data-testid={testId}
      defaultActiveKey={items[0]?.key}
      destroyOnHidden
      items={items.map((it) => ({
        key: it.key,
        label: (
          <span data-testid={`${testId}-tab-${it.key}`}>{it.label}</span>
        ),
        children: it.node,
      }))}
    />
  );
}

export function PipeExtraPanel({ projectId, workspaceId }: Props): JSX.Element {
  return (
    <div data-testid="pipe-extra-panel">
      <Tabs
        data-testid="pipe-extra-module-tabs"
        defaultActiveKey="piping"
        destroyOnHidden
        items={[
          {
            key: 'piping',
            label: (
              <span data-testid="pipe-extra-tab-piping">管线</span>
            ),
            children: (
              <GroupTabs
                testId="pipe-extra-piping-tabs"
                items={[
                  {
                    key: 'line-sizing',
                    label: '单相管线',
                    node: (
                      <PipeExtraEntry
                        entry={lineSizingEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                  {
                    key: 'linked-lines',
                    label: '串联管线',
                    node: (
                      <LinkedLinesPanel
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                ]}
              />
            ),
          },
          {
            key: 'eaton-cunliffe',
            label: (
              <span data-testid="pipe-extra-tab-eaton-cunliffe">
                Eaton-Cunliffe
              </span>
            ),
            children: (
              <GroupTabs
                testId="pipe-extra-eaton-tabs"
                items={[
                  {
                    key: 'eaton-holdup',
                    label: 'Eaton 持液率',
                    node: (
                      <PipeExtraEntry
                        entry={eatonHoldupEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                  {
                    key: 'cunliffe',
                    label: 'Cunliffe 集液器',
                    node: (
                      <PipeExtraEntry
                        entry={cunliffeEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                ]}
              />
            ),
          },
          {
            key: 'erosion',
            label: (
              <span data-testid="pipe-extra-tab-erosion">两相冲刷</span>
            ),
            children: (
              <GroupTabs
                testId="pipe-extra-erosion-tabs"
                items={[
                  {
                    key: 'api14e-erosion',
                    label: 'API14E 冲蚀速度',
                    node: (
                      <PipeExtraEntry
                        entry={api14eErosionEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                  {
                    key: 'api14e-pressure-drop',
                    label: 'API14E 压降',
                    node: (
                      <PipeExtraEntry
                        entry={api14ePressureDropEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                  {
                    key: 'salama',
                    label: 'Salama-Venkatesh',
                    node: (
                      <PipeExtraEntry
                        entry={salamaEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                ]}
              />
            ),
          },
          {
            key: 'sizing',
            label: (
              <span data-testid="pipe-extra-tab-sizing">两相尺寸</span>
            ),
            children: (
              <GroupTabs
                testId="pipe-extra-sizing-tabs"
                items={[
                  {
                    key: 'api14e-pipe-size',
                    label: 'API14E 管径',
                    node: (
                      <PipeExtraEntry
                        entry={api14ePipeSizeEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                  {
                    key: 'api14e-pipe-chain',
                    label: 'API14E 选径链',
                    node: (
                      <PipeExtraEntry
                        entry={api14ePipeChainEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                      />
                    ),
                  },
                ]}
              />
            ),
          },
          {
            key: 'beggs',
            label: (
              <span data-testid="pipe-extra-tab-beggs">
                Beggs-Brill 持液率
              </span>
            ),
            children: (
              <PipeExtraEntry
                entry={beggsBrillEntry}
                projectId={projectId}
                workspaceId={workspaceId}
              />
            ),
          },
          {
            key: 'wall',
            label: <span data-testid="pipe-extra-tab-wall">壁厚</span>,
            children: (
              <GroupTabs
                testId="pipe-extra-wall-tabs"
                items={[
                  {
                    key: 'wall-seamless',
                    label: '无缝管',
                    node: (
                      <PipeExtraEntry
                        entry={wallSeamlessEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                        extraControls={(patch) => (
                          <AllowableStressHelper
                            onFill={(stress) => patch({ S_MPa: stress })}
                          />
                        )}
                      />
                    ),
                  },
                  {
                    key: 'wall-welded',
                    label: '焊接管',
                    node: (
                      <PipeExtraEntry
                        entry={wallWeldedEntry}
                        projectId={projectId}
                        workspaceId={workspaceId}
                        extraControls={(patch) => (
                          <AllowableStressHelper
                            onFill={(stress) => patch({ S_MPa: stress })}
                          />
                        )}
                      />
                    ),
                  },
                ]}
              />
            ),
          },
        ]}
      />
    </div>
  );
}

export default PipeExtraPanel;
