/**
 * PIPE 批 B 通用入口面板：输入 Form + 计算 / 保存 / 提交校审 + 结果 + 历史记录。
 *
 * 由 `pipeExtraConfig.ts` 的入口配置驱动（12 个入口共用同一套交互与 testid 约定）。
 */
import { useCallback, useState } from 'react';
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
  Typography,
} from 'antd';

import { recordActionsApi } from '../../api/recordActions';
import {
  PsvFormulaRef,
  PsvKeyValueTable,
  PsvRecordsTable,
} from '../psv/psvCalcShared';
import {
  pcsErrorMessage,
  usePsvRecords,
  type PsvRecordMeta,
  type SavedInfo,
} from '../psv/psvCalcUtils';
import { resultRowsFrom, type ExtraEntry, type FormVal } from './pipeExtraConfig';

export interface PipeExtraEntryProps<Req, Calc extends object, Rec extends PsvRecordMeta> {
  entry: ExtraEntry<Req, Calc, Rec>;
  projectId: string | null;
  workspaceId: string | null;
  extraControls?: (patch: (p: Partial<Record<string, FormVal>>) => void) => ReactNode;
  /** 可选初始值（如主页面高级模式从当前物流/管径预填），覆盖 entry.defaults。 */
  initialForm?: Partial<Record<string, FormVal>>;
}

export function PipeExtraEntry<Req, Calc extends object, Rec extends PsvRecordMeta>({
  entry,
  projectId,
  workspaceId,
  extraControls,
  initialForm,
}: PipeExtraEntryProps<Req, Calc, Rec>): JSX.Element {
  const listApi = useCallback(
    (pid: string) => entry.api.list(pid),
    [entry.api],
  );
  const recordList = usePsvRecords<Rec>(listApi, projectId, entry.tagPrefix);
  const { tagNumber, setTagNumber, tagError } = recordList;

  const [form, setForm] = useState<Record<string, FormVal>>(() => {
    const initial: Record<string, FormVal> = { ...entry.defaults };
    for (const [k, v] of Object.entries(initialForm ?? {})) {
      if (v !== undefined) initial[k] = v;
    }
    return initial;
  });
  const [result, setResult] = useState<Calc | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savedInfo, setSavedInfo] = useState<SavedInfo | null>(null);
  const [msgApi, msgCtx] = message.useMessage();

  const patch = (p: Partial<Record<string, FormVal>>) =>
    setForm((prev) => {
      const next: Record<string, FormVal> = { ...prev };
      for (const k of Object.keys(p)) {
        const v = p[k];
        if (v !== undefined) next[k] = v;
      }
      return next;
    });

  const buildRequest = (): Req | null => {
    if (!projectId || !workspaceId) {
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
    const missing = entry.fields
      .filter((f) => {
        if (!f.required) return false;
        const v = form[f.name];
        return (
          v === null ||
          v === undefined ||
          (typeof v === 'string' && v.trim() === '')
        );
      })
      .map((f) => f.label);
    if (missing.length > 0) {
      setError(`请填写必填项：${missing.join('、')}`);
      return null;
    }
    return entry.build(form, { projectId, workspaceId, tag });
  };

  const handleCalculate = async (): Promise<void> => {
    const req = buildRequest();
    if (!req) return;
    setError(null);
    setCalculating(true);
    try {
      const r = await entry.api.calculate(req);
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
      const saved = await entry.api.save(req);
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

  const handleSubmitReview = async (): Promise<void> => {
    if (!result || savedInfo?.status === 'IN_APPROVAL') return;
    setSubmitting(true);
    setError(null);
    try {
      const info = await handleSave();
      if (!info) return;
      await recordActionsApi.submitApproval(entry.recordType, info.id);
      setSavedInfo({ ...info, status: 'IN_APPROVAL' });
      recordList.refresh();
      msgApi.success('已提交校审');
    } catch (err: unknown) {
      setError(pcsErrorMessage(err, '提交校审失败'));
    } finally {
      setSubmitting(false);
    }
  };

  const prefix = `pipe-extra-${entry.key}`;
  const resultRecord = result as Record<string, unknown> | null;
  const warnings = Array.isArray(resultRecord?.warnings)
    ? (resultRecord?.warnings as unknown[]).map(String)
    : [];

  return (
    <div data-testid={`${prefix}-panel`}>
      {msgCtx}
      <Typography.Title level={5} style={{ marginTop: 0 }}>
        {entry.title}
      </Typography.Title>
      <Form layout="vertical">
        {extraControls?.(patch)}
        <Row gutter={12}>
          {entry.fields.map((f) => (
            <Col span={12} key={f.name}>
              <Form.Item
                label={f.label}
                required={f.required}
                style={{ marginBottom: 8 }}
              >
                {f.kind === 'select' ? (
                  <Select
                    data-testid={`${prefix}-field-${f.name}`}
                    value={form[f.name] as string | undefined}
                    options={f.options}
                    onChange={(v) => patch({ [f.name]: v })}
                  />
                ) : f.kind === 'text' ? (
                  <Input
                    data-testid={`${prefix}-field-${f.name}`}
                    value={String(form[f.name] ?? '')}
                    onChange={(e) => patch({ [f.name]: e.target.value })}
                  />
                ) : (
                  <InputNumber
                    data-testid={`${prefix}-field-${f.name}`}
                    value={form[f.name] as number | null}
                    min={f.min}
                    step={f.step}
                    style={{ width: '100%' }}
                    onChange={(v) => patch({ [f.name]: v ?? null })}
                  />
                )}
              </Form.Item>
            </Col>
          ))}
        </Row>
        <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined}
          label="位号（保存结果时必填，同一项目内唯一）"
          style={{ marginBottom: 8 }}
        >
          <Input
            data-testid={`${prefix}-tag`}
            value={tagNumber}
            onChange={(e) => setTagNumber(e.target.value)}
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
          disabled={!result || Boolean(savedInfo) || submitting}
        >
          保存
        </Button>
        <Button
          data-testid={`${prefix}-submit-review`}
          onClick={() => void handleSubmitReview()}
          loading={submitting}
          disabled={!result || savedInfo?.status === 'IN_APPROVAL' || saving}
        >
          提交校审
        </Button>
        {savedInfo && (
          <Tag
            color={savedInfo.status === 'IN_APPROVAL' ? 'processing' : 'green'}
            data-testid={`${prefix}-save-status`}
          >
            {savedInfo.status === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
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
        {result ? (
          <>
            {warnings.length > 0 && (
              <div data-testid={`${prefix}-warnings`} style={{ marginBottom: 8 }}>
                {warnings.map((w) => (
                  <Tag color="warning" key={w}>
                    {w}
                  </Tag>
                ))}
              </div>
            )}
            <PsvKeyValueTable
              rows={resultRowsFrom(result)}
              testId={`${prefix}-result-table`}
            />
            <PsvFormulaRef
              testId={`${prefix}-formula-ref`}
              value={resultRecord?.formula_ref as Record<string, unknown> | null}
            />
            {savedInfo && (
              <Typography.Text
                type="secondary"
                style={{ display: 'block', marginTop: 12 }}
                data-testid={`${prefix}-saved-info`}
              >
                已保存记录：{savedInfo.tag}（id={savedInfo.id}
                {savedInfo.recordHash ? `，hash=${savedInfo.recordHash}` : ''}）
              </Typography.Text>
            )}
          </>
        ) : (
          !error && (
            <Typography.Text type="secondary">
              填写输入条件后点击「计算」。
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
          extraColumns={entry.tableColumns}
        />
      </Card>
    </div>
  );
}
