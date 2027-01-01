/**
 * COOL_TOWER Merkel 冷却数计算页（批 R · TODO-270）。
 *
 * SPEC §7.12 设备计算统一页面模式 + OpenAPI：
 * - POST /api/v1/cool-tower/merkel（§3.2.4.1 P6-CT-001 Chebyshev 4 点法）
 * - 输入：项目 ID + t1/t2（进水/出水温度）+ 水气比 L/G；空气焓由服务端按项目 BEDD 气象（温度/湿度/气压）计算
 * - 输出：KaV/L + 空气焓/空气状态来源 + **生效基准大气压**（Pa ⇒ 显示换算成 kPa）+ 基准来源 + 公式溯源
 *
 * ⚠️ **项目 ID 是必填**（不是可选）：它既做**项目访问守卫**，又是
 * **基准大气压的来源**（项目 BEDD 气象·气压）⇒ ⇒ ⇒ **没选项目就不发请求**
 * ⇒ ⇒ ⇒ 后端会对无权项目返 404（与「不存在」逐字同形）。
 *
 * 页面模式与 SaturationWaterContentPage 同源：PageHeader + 输入 Card +
 * 结果 Card + PcsError envelope 解析 + onCalculate 注入（测试用）。
 */
import { useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Form,
  Input,
  InputNumber,
  message,
  Modal,
  Row,
  Select,
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { coolTowerApi } from '../../api/coolTower';
import { recordActionsApi } from '../../api/recordActions';
import { projectsApi } from '../../api/projects';
import { errorText } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';
import type {
  CoolTowerResultCreateRequest,
  CoolingTowerType,
  CoolTowerResultResponse,
  MerkelRequest,
  MerkelResponse,
} from '../../types/cool_tower';

/**安全数值化（NaN 兜底）。*/
function coerceNum(v: unknown, fallback = 0): number {
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : fallback;
}

/**基准来源 → 中文标签（与后端 `atmosphere_source` 一一对应）。*/
const BASIS_SOURCE_LABEL: Record<string, string> = {
  PROJECT_BEDD: '项目 BEDD 气象·气压',
  STANDARD: '标准大气压（101.325 kPa）',
};

/**空气状态来源 → 中文标签（与后端 `air_source` 对应）。*/
const AIR_SOURCE_LABEL: Record<string, string> = {
  PROJECT_BEDD: '项目 BEDD 气象·温度/湿度',
  REQUEST: '请求回退值',
};

/**
 * 塔型下拉的选项（**用户裁决 D4 = B** —— 塔型随结果一起落库）。
 * ⚠️ 取值**必须**与契约 `CoolTowerResultCreateRequest.tower_type` 的枚举一致
 * ⇒ ⇒ ⇒ 抄 `CoolingTowerType`（本仓唯一的塔型字面量来源）。
 */
const TOWER_TYPE_OPTIONS: { value: CoolingTowerType; label: string }[] = [
  { value: 'COUNTERFLOW_MECH', label: '逆流机械抽风（COUNTERFLOW_MECH）' },
  { value: 'CROSSFLOW_MECH', label: '横流机械抽风（CROSSFLOW_MECH）' },
  { value: 'NATURAL_DRAFT', label: '自然通风（NATURAL_DRAFT）' },
];

/**位号的建议默认值（用户可改 —— 裁决 D2 = A「手填」）。*/
const DEFAULT_TAG_NUMBER = 'CT-MERKEL-01';

interface Props {
  /**可选：父组件注入时优先用（测试注入）；未注入则走 coolTowerApi。*/
  onCalculate?: (req: MerkelRequest) => MerkelResponse | undefined;
  /**
   * 可选：**项目 id 注入**（测试用；与 `onCalculate` 同模式）。
   * 不注入 ⇒ 取顶栏当前项目（`useProjectScope`）。
   */
  projectId?: string | null;
  /**
   * ⚠️ **批 S2k**：**工作区 id 注入**（测试用）。
   * 不注入 ⇒ 自动解析（`GET /workspaces` ⇒ 找 `project_id` === 当前项目那条）。
   */
  workspaceId?: string | null;
  /**
   * ⚠️ **批 S2k**：「存为结果」的**落库调用**注入（测试用）。
   * 不注入 ⇒ 走 `coolTowerApi.createCoolTowerResult`。
   */
  onCreateResult?: (
    req: CoolTowerResultCreateRequest,
  ) => CoolTowerResultResponse | undefined;
}

export function MerkelPage({
  onCalculate: onCalculateProp,
  projectId: projectIdProp,
  workspaceId: workspaceIdProp,
  onCreateResult: onCreateResultProp,
}: Props): JSX.Element {
  const [t1C, setT1C] = useState(40);
  const [t2C, setT2C] = useState(30);
  const [lGRatio, setLGRatio] = useState(1.0);
  const [result, setResult] = useState<MerkelResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);

  // ⚠️ **批 S2k**：「存为结果」的状态。
  const [saveOpen, setSaveOpen] = useState(false);
  const [tagNumber, setTagNumber] = useState(DEFAULT_TAG_NUMBER);
  const [towerType, setTowerType] = useState<CoolingTowerType | undefined>(undefined);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedResult, setSavedResult] = useState<CoolTowerResultResponse | null>(null);
  /**⚠️ 提示里显示**用户填的**位号（服务端回显的行位号在保存前不可知）。*/
  const [savedTag, setSavedTag] = useState<string | null>(null);
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewStatus, setReviewStatus] = useState<'DRAFT' | 'IN_APPROVAL' | null>(null);

  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;
  const tagError = useEquipmentCodeTagError(effectiveProjectId, tagNumber);

  // ⚠️ **批 S2k · D1 裁决 A**：`workspace_id` **自动解析**（当前项目绑定的工作区）。
  // ⇒ 注入 `workspaceId` 时直接用（测试）；否则 `GET /workspaces` ⇒ 找 project_id 匹配那条。
  const [resolvedWorkspaceId, setResolvedWorkspaceId] = useState<string | null>(
    workspaceIdProp ?? null,
  );
  const [workspaceError, setWorkspaceError] = useState<string | null>(null);

  useEffect(() => {
    if (workspaceIdProp) {
      setResolvedWorkspaceId(workspaceIdProp);
      return;
    }
    if (!effectiveProjectId) {
      setResolvedWorkspaceId(null);
      return;
    }
    let cancelled = false;
    setWorkspaceError(null);
    projectsApi
      .listWorkspaces()
      .then((list) => {
        if (cancelled) return;
        const hit = list.find((w) => w.project_id === effectiveProjectId);
        setResolvedWorkspaceId(hit ? hit.workspace_id : null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setResolvedWorkspaceId(null);
        setWorkspaceError(errorText(err, '工作区解析失败'));
      });
    return () => {
      cancelled = true;
    };
  }, [effectiveProjectId, workspaceIdProp]);

  const handleCalculate = async () => {
    setError(null);
    // ⚠️ **项目必填**（守卫 + 基准都靠它）⇒ ⇒ ⇒ 没选项目 ⇒ 不发请求。
    if (!effectiveProjectId) {
      setError('请先在顶栏选择项目（Merkel 计算需要项目 ⇒ 基准大气压取自项目 BEDD）');
      setResult(null);
      return;
    }
    setCalculating(true);
    const req: MerkelRequest = {
      project_id: effectiveProjectId,
      t1_c: t1C,
      t2_c: t2C,
      l_g_ratio: lGRatio,
    };
    try {
      const r = onCalculateProp
        ? onCalculateProp(req)
        : await coolTowerApi.calculateMerkel(req);
      if (!r) {
        setError('计算失败：返回空');
        setResult(null);
        return;
      }
      setResult(r);
      setSavedResult(null);
      setReviewStatus(null);
    } catch (err: unknown) {
      setError(errorText(err, '计算失败'));
      setResult(null);
    } finally {
      setCalculating(false);
    }
  };

  /**
   * ⚠️ **批 S2k**：「存为结果」提交。
   *
   * - `merkel_integral` 传**服务端算出来的值**（页面上**只读**）⇒ ⇒ ⇒ 客户端改不了。
   * - 4 个入参**成组**提交 ⇒ ⇒ ⇒ 服务端才重算 + 比对（不一致 ⇒ 409 ⇒ 一行都不落）。
   */
  const handleSave = async () => {
    setSaveError(null);
    if (!result) {
      setSaveError('没有可保存的计算结果');
      return;
    }
    if (!effectiveProjectId) {
      setSaveError('未选择项目，无法保存');
      return;
    }
    if (!resolvedWorkspaceId) {
      setSaveError(
        workspaceError
          ? `工作区解析失败：${workspaceError}`
          : '未找到当前项目绑定的工作区，无法保存',
      );
      return;
    }
    const tag = tagNumber.trim();
    if (!tag) {
      setSaveError('位号不能为空');
      return;
    }
    if (tagError) {
      setSaveError(tagError);
      return;
    }
    if (!towerType) {
      setSaveError('请选择塔型');
      return;
    }
    setSaving(true);
    const req: CoolTowerResultCreateRequest = {
      project_id: effectiveProjectId,
      workspace_id: resolvedWorkspaceId,
      tag_number: tag,
      standard_profile_code: 'CTI_ATC_105',
      calc_type: 'MERKEL',
      sign_status: 'DRAFT',
      tower_type: towerType,
      merkel_integral: coerceNum(result.kav_l),
      merkel_t1_c: t1C,
      merkel_t2_c: t2C,
      merkel_ia_kj_kg: coerceNum(result.ia_kj_kg),
      merkel_l_g_ratio: lGRatio,
    };
    try {
      const saved = onCreateResultProp
        ? onCreateResultProp(req)
        : await coolTowerApi.createCoolTowerResult(req);
      if (!saved) {
        setSaveError('保存失败：返回空');
        return;
      }
      setSavedResult(saved);
      setSavedTag(tag);
      setReviewStatus('DRAFT');
      setSaveOpen(false);
    } catch (err: unknown) {
      // 409（位号重复 / Merkel 不一致）/ 422（入参不成组）⇒ 统一走 envelope 文案。
      setSaveError(errorText(err, '保存失败'));
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!savedResult || reviewStatus === 'IN_APPROVAL') return;
    setSubmittingReview(true);
    setSaveError(null);
    try {
      await recordActionsApi.submitApproval('CoolingTowerResult', savedResult.id);
      setReviewStatus('IN_APPROVAL');
      message.success('已提交校审');
    } catch (err: unknown) {
      setSaveError(errorText(err, '提交校审失败'));
    } finally {
      setSubmittingReview(false);
    }
  };

  return (
    <div data-testid="merkel-page">
      <PageHeader
        title="COOL_TOWER 冷却塔冷却数（Merkel）"
        actions={
          <Button
            type="primary"
            data-testid="merkel-calculate"
            onClick={handleCalculate}
            loading={calculating}
          >
            计算
          </Button>
        }
      />

      <Row gutter={16}>
        <Col span={10}>
          <Card title="输入条件（§3.2.4.1 P6-CT-001 Chebyshev 4 点法）" size="small">
            <Form layout="vertical">
              <Form.Item label="进水温度 t1（°C；塔顶/热水端）" required>
                <InputNumber
                  data-testid="merkel-t1"
                  value={t1C}
                  step={1}
                  style={{ width: '100%' }}
                  onChange={(v) => setT1C(v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="出水温度 t2（°C；塔底/冷水端；须 < t1）" required>
                <InputNumber
                  data-testid="merkel-t2"
                  value={t2C}
                  step={1}
                  style={{ width: '100%' }}
                  onChange={(v) => setT2C(v ?? 0)}
                />
              </Form.Item>
              <Form.Item label="空气状态（取自项目 BEDD 气象·温度/湿度）" required>
                <Typography.Text type="secondary" data-testid="merkel-air-bed">
                  空气焓 ia 由服务端按项目 BEDD 的温度、湿度与基准气压计算，
                  页面不手工输入。
                </Typography.Text>
              </Form.Item>
              <Form.Item label="水气比 L/G（无量纲；默认 1.0）" required>
                <InputNumber
                  data-testid="merkel-lg"
                  value={lGRatio}
                  min={0}
                  step={0.1}
                  style={{ width: '100%' }}
                  onChange={(v) => setLGRatio(v ?? 0)}
                />
              </Form.Item>
              <Form.Item
                label="项目作用域（空气状态与基准大气压取自项目 BEDD 气象组）"
                required
              >
                <Typography.Text type="secondary" data-testid="merkel-project">
                  当前项目：{effectiveProjectId ?? '未选择'}
                </Typography.Text>
              </Form.Item>
              <Typography.Text type="secondary">
                空气温度、湿度与基准大气压由服务端按项目 BEDD 解析，
                页面不传空气状态与气压。
              </Typography.Text>
            </Form>
          </Card>
        </Col>

        <Col span={14}>
          <Card title="结果" size="small" data-testid="merkel-result-card">
            {error && (
              <Typography.Text type="danger" data-testid="merkel-error">
                {error}
              </Typography.Text>
            )}
            {result ? (
              <>
                <Row gutter={16}>
                  <Col span={8}>
                    <Statistic
                      title="冷却数 KaV/L（无量纲）"
                      value={coerceNum(result.kav_l)}
                      precision={4}
                      data-testid="merkel-kav"
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="生效基准大气压（kPa）"
                      value={coerceNum(result.atmosphere_pa) / 1000}
                      precision={3}
                      data-testid="merkel-basis"
                    />
                  </Col>
                  <Col span={8}>
                    <div style={{ paddingTop: 12 }}>
                      <Tag color="blue" data-testid="merkel-basis-source">
                        基准来源：
                        {BASIS_SOURCE_LABEL[result.atmosphere_source] ??
                          result.atmosphere_source}
                      </Tag>
                    </div>
                  </Col>
                </Row>
                <Row gutter={16} style={{ marginTop: 16 }}>
                  <Col span={8}>
                    <Statistic
                      title="空气焓 ia（kJ/kg 干空气）"
                      value={coerceNum(result.ia_kj_kg)}
                      precision={3}
                      data-testid="merkel-ia-value"
                    />
                  </Col>
                  <Col span={8}>
                    {result.air_temperature_c != null && (
                      <Statistic
                        title="干球温度（°C）"
                        value={result.air_temperature_c}
                        precision={2}
                        data-testid="merkel-air-temp"
                      />
                    )}
                    {result.air_humidity_pct != null && (
                      <Statistic
                        title="相对湿度（%）"
                        value={result.air_humidity_pct}
                        precision={1}
                        data-testid="merkel-air-humidity"
                      />
                    )}
                  </Col>
                  <Col span={8}>
                    <div style={{ paddingTop: 12 }}>
                      <Tag color="cyan" data-testid="merkel-air-source">
                        空气状态来源：
                        {AIR_SOURCE_LABEL[result.air_source] ?? result.air_source}
                      </Tag>
                    </div>
                  </Col>
                </Row>
                <Row gutter={16} style={{ marginTop: 16 }}>
                  <Col span={24}>
                    <div style={{ paddingTop: 12 }}>
                      <Tag data-testid="merkel-formula-ref">{result.formula_ref}</Tag>
                    </div>
                  </Col>
                </Row>
                <Row gutter={16} style={{ marginTop: 16 }}>
                  <Col span={16}>
                    <Button
                      type="primary"
                      data-testid="merkel-save-open"
                      disabled={!resolvedWorkspaceId}
                      onClick={() => {
                        setSaveError(null);
                        setSaveOpen(true);
                      }}
                    >
                      保存
                    </Button>
                    <Button
                      type="primary"
                      data-testid="merkel-submit-review"
                      loading={submittingReview}
                      disabled={!savedResult || reviewStatus === 'IN_APPROVAL'}
                      onClick={() => void handleSubmitReview()}
                      style={{ marginLeft: 8 }}
                    >
                      提交校审
                    </Button>
                    {reviewStatus && (
                      <Tag
                        data-testid="merkel-save-status"
                        color={reviewStatus === 'IN_APPROVAL' ? 'processing' : 'default'}
                        style={{ marginLeft: 8 }}
                      >
                        {reviewStatus === 'IN_APPROVAL' ? '已提交校审' : '已保存'}
                      </Tag>
                    )}
                    {!resolvedWorkspaceId && (
                      <Typography.Text
                        type="secondary"
                        data-testid="merkel-save-workspace-hint"
                      >
                        {workspaceError
                          ? `工作区解析失败：${workspaceError}`
                          : '未找到当前项目绑定的工作区，暂不能保存。'}
                      </Typography.Text>
                    )}
                  </Col>
                </Row>
                {savedResult && (
                  <Alert
                    style={{ marginTop: 16 }}
                    type="success"
                    showIcon
                    data-testid="merkel-save-success"
                    message={`已保存为结果（位号 ${savedTag ?? savedResult.tag_number}）`}
                  />
                )}
              </>
            ) : (
              !error && (
                <Alert
                  type="info"
                  showIcon
                  data-testid="merkel-hint"
                  message="填写水温 / 焓 / 水气比后点击「计算」。"
                />
              )
            )}
          </Card>
        </Col>
      </Row>

      <Modal
        open={saveOpen}
        title="存为结果（COOL_TOWER 冷却塔）"
        onCancel={() => setSaveOpen(false)}
        onOk={handleSave}
        okText="保存"
        cancelText="取消"
        confirmLoading={saving}
        okButtonProps={{
          'data-testid': 'merkel-save-submit',
          disabled: !towerType || !tagNumber.trim() || Boolean(tagError),
        }}
        // ⚠️ antd 5.29 起 `destroyOnClose` 已弃用（**控制台报错**）⇒ 用 `destroyOnHidden`
        destroyOnHidden
      >
        <div data-testid="merkel-save-modal">
          <Form layout="vertical">
            <Form.Item validateStatus={tagError ? 'error' : undefined} help={tagError ?? undefined} label="位号（同一项目内唯一）" required>
              <Input
                data-testid="merkel-save-tag"
                value={tagNumber}
                onChange={(e) => setTagNumber(e.target.value)}
                placeholder="CT-MERKEL-01"
              />
            </Form.Item>
            <Form.Item label="塔型" required>
              <Select
                data-testid="merkel-save-tower"
                value={towerType}
                placeholder="请选择塔型"
                onChange={(v) => setTowerType(v as CoolingTowerType)}
                options={TOWER_TYPE_OPTIONS}
              />
            </Form.Item>
            <Form.Item label="Merkel 积分 KaV/L（只读 · 服务端重算并比对）">
              <Input
                data-testid="merkel-save-integral"
                value={result ? String(coerceNum(result.kav_l)) : ''}
                readOnly
              />
            </Form.Item>
            <Typography.Text type="secondary">
              入参（t1 / t2 / ia / L-G）随结果一起提交，服务端会重算并比对，不一致则拒绝保存。
            </Typography.Text>
          </Form>
          {saveError && (
            <Typography.Text type="danger" data-testid="merkel-save-error">
              {saveError}
            </Typography.Text>
          )}
        </div>
      </Modal>
    </div>
  );
}

export default MerkelPage;
