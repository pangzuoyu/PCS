/**
 * 冷却塔特性曲线页（`calc_tower_curve_kav_l`）：
 * - `POST /cool-tower/tower-curve/calculate`（200 只算）
 * - `POST /cool-tower/tower-curve/results`（201 落库）
 * - `GET  /cool-tower/tower-curve/results`
 */
import { useState } from 'react';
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
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { batchCCalcApi } from '../../api/batchCCalc';
import { recordActionsApi } from '../../api/recordActions';
import { useProjectScope } from '../../hooks/useProjectScope';
import type {
  TowerCurveCalcResponse,
  TowerCurveRequest,
  TowerCurveResultResponse,
} from '../../api/batchCCalcTypes';
import {
  PsvKeyValueTable,
  PsvRecordsTable,
} from '../psv/psvCalcShared';
import {
  coerceNum,
  fmtNum,
  pcsErrorMessage,
  usePsvRecords,
  type SavedInfo,
} from '../psv/psvCalcUtils';

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

interface TowerCurveFormState {
  c: number;
  m: number;
  l_g_ratio: number;
  curve_source: 'CTI' | 'MANUFACTURER';
}

const DEFAULT_FORM: TowerCurveFormState = {
  c: 3.5,
  m: 0.6,
  l_g_ratio: 1.2,
  curve_source: 'CTI',
};

const CURVE_SOURCE_OPTIONS = [
  { value: 'CTI', label: 'CTI' },
  { value: 'MANUFACTURER', label: 'MANUFACTURER（厂商曲线）' },
];

export function TowerCurvePage({
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
}: Props): JSX.Element {
  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const effectiveWorkspaceId = workspaceIdProp ?? scope.workspaceId;
  const recordList = usePsvRecords<TowerCurveResultResponse>(
    batchCCalcApi.listTowerCurve,
    effectiveProjectId,
    'TC',
  );
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<TowerCurveFormState>(DEFAULT_FORM);
  const [result, setResult] = useState<TowerCurveCalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<TowerCurveFormState>) =>
    setForm((prev) => ({ ...prev, ...p }));

  const buildRequest = (): TowerCurveRequest | null => {
    if (!effectiveProjectId || !effectiveWorkspaceId) {
      setError('请先选择项目和工作区');
      return null;
    }
    const tag = tagNumber.trim();
    if (!tag) {
      setError('请填写位号（同一项目内唯一）');
      return null;
    }
    if (tagError) {
      setError(tagError);
      return null;
    }
    return {
      project_id: effectiveProjectId,
      workspace_id: effectiveWorkspaceId,
      tag_number: tag,
      sign_status: 'DRAFT',
      ...form,
    };
  };

  const handleCalculate = async () => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await batchCCalcApi.calculateTowerCurve(req);
      setResult(r);
      setSavedInfo(null);
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '计算失败'));
      setResult(null);
      setSavedInfo(null);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async (): Promise<SavedInfo | null> => {
    if (savedInfo) return savedInfo;
    if (!result) return null;
    const req = buildRequest();
    if (!req) return null;
    setError(null);
    setSaving(true);
    try {
      const saved = await batchCCalcApi.saveTowerCurve(req);
      const info: SavedInfo = {
        id: saved.id,
        recordHash: saved.record_hash ?? '',
        tag: saved.tag_number,
        status: 'DRAFT',
      };
      setSavedInfo(info);
      recordList.refresh();
      msgApi.success('计算结果已保存');
      return info;
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '保存失败'));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!result || savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval('TowerCurveResult', info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      recordList.refresh();
      msgApi.success('已提交校审');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  const rows = result
    ? [
        { key: 'kav_l', label: 'Kav·L', value: fmtNum(result.kav_l) },
        { key: 'curve_source', label: '曲线来源', value: result.curve_source },
        { key: 'formula_ref', label: '公式引用', value: result.formula_ref },
      ]
    : [];

  return (
    <div data-testid="tower-curve-page">
      {msgCtx}
      <PageHeader title="冷却塔特性曲线" actions={null} />

      <Space style={{ marginBottom: 12 }}>
        <Button
          type="primary"
          data-testid="tower-curve-calculate"
          onClick={() => void handleCalculate()}
          loading={calculating}
        >
          计算
        </Button>
        <Button
          data-testid="tower-curve-save"
          onClick={() => void handleSave()}
          loading={saving}
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid="tower-curve-submit-review"
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid="tower-curve-save-status"
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
          </Tag>
        )}
      </Space>

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（特性曲线 Kav·L）" size="small">
            <Form layout="vertical">
              <Form.Item label="系数 C" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="tower-curve-c"
                  value={form.c}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ c: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="指数 m" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="tower-curve-m"
                  value={form.m}
                  min={0}
                  step={0.05}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ m: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="液气比 L/G" required style={{ marginBottom: 8 }}>
                <InputNumber
                  data-testid="tower-curve-lg"
                  value={form.l_g_ratio}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) => patch({ l_g_ratio: v ?? 0 })}
                />
              </Form.Item>
              <Form.Item label="曲线来源" style={{ marginBottom: 8 }}>
                <Select
                  data-testid="tower-curve-source"
                  value={form.curve_source}
                  options={CURVE_SOURCE_OPTIONS}
                  onChange={(v) =>
                    patch({ curve_source: v as TowerCurveFormState['curve_source'] })
                  }
                />
              </Form.Item>
              <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（保存结果时必填，同一项目内唯一）" style={{ marginBottom: 4 }}>
                <Input
                  data-testid="tower-curve-tag"
                  value={tagNumber}
                  onChange={(e) => setTagNumber(e.target.value)}
                />
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="tower-curve-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="tower-curve-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="Kav·L"
                      value={coerceNum(result.kav_l)}
                      precision={4}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic title="曲线来源" value={result.curve_source} />
                  </Col>
                </Row>
                <PsvKeyValueTable rows={rows} testId="tower-curve-values" />
                {savedInfo && (
                  <Typography.Text
                    type="secondary"
                    style={{ display: 'block', marginTop: 12 }}
                    data-testid="tower-curve-saved-info"
                  >
                    已保存记录：{savedInfo.tag}（id={savedInfo.id}
                    {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
                  </Typography.Text>
                )}
              </>
            ) : (
              !error && (
                <Typography.Text type="secondary">
                  填写条件后点击「计算」。
                </Typography.Text>
              )
            )}
          </Card>
        </Col>
      </Row>

      <Card title="历史记录" size="small" style={{ marginTop: 16 }}>
        {recordList.listError && (
          <Typography.Text type="danger">{recordList.listError}</Typography.Text>
        )}
        <PsvRecordsTable
          rows={recordList.records}
          loading={recordList.loading}
          testId="tower-curve-records-table"
          extraColumns={[
            { title: 'Kav·L', dataIndex: 'kav_l', key: 'kav_l' },
            { title: '曲线来源', dataIndex: 'curve_source', key: 'curve_source' },
          ]}
        />
      </Card>
    </div>
  );
}

export default TowerCurvePage;
