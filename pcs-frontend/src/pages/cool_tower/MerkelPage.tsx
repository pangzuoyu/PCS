/**
 * COOL_TOWER Merkel 冷却数计算页（批 R · TODO-270）。
 *
 * SPEC §7.12 设备计算统一页面模式 + OpenAPI：
 * - POST /api/v1/cool-tower/merkel（§3.2.4.1 P6-CT-001 Chebyshev 4 点法）
 * - 输入：项目 ID + t1/t2（进水/出水温度）+ 空气焓 ia + 水气比 L/G
 * - 输出：KaV/L + **生效基准大气压**（Pa ⇒ 显示换算成 kPa）+ 基准来源 + 公式溯源
 *
 * ⚠️ **项目 ID 是必填**（不是可选）：它既做**项目访问守卫**，又是
 * **基准大气压的来源**（项目 BEDD 气象·气压）⇒ ⇒ ⇒ **没选项目就不发请求**
 * ⇒ ⇒ ⇒ 后端会对无权项目返 404（与「不存在」逐字同形）。
 *
 * 页面模式与 SaturationWaterContentPage 同源：PageHeader + 输入 Card +
 * 结果 Card + PcsError envelope 解析 + onCalculate 注入（测试用）。
 */
import { useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Form,
  InputNumber,
  Row,
  Statistic,
  Tag,
  Typography,
} from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import { coolTowerApi } from '../../api/coolTower';
import { errorText } from '../../api/errors';
import { useProjectScope } from '../../hooks/useProjectScope';
import type { MerkelRequest, MerkelResponse } from '../../types/cool_tower';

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

interface Props {
  /**可选：父组件注入时优先用（测试注入）；未注入则走 coolTowerApi。*/
  onCalculate?: (req: MerkelRequest) => MerkelResponse | undefined;
  /**
   * 可选：**项目 id 注入**（测试用；与 `onCalculate` 同模式）。
   * 不注入 ⇒ 取顶栏当前项目（`useProjectScope`）。
   */
  projectId?: string | null;
}

export function MerkelPage({
  onCalculate: onCalculateProp,
  projectId: projectIdProp,
}: Props): JSX.Element {
  const [t1C, setT1C] = useState(40);
  const [t2C, setT2C] = useState(30);
  const [iaKjKg, setIaKjKg] = useState(80);
  const [lGRatio, setLGRatio] = useState(1.0);
  const [result, setResult] = useState<MerkelResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calculating, setCalculating] = useState(false);

  const scope = useProjectScope();
  const effectiveProjectId = projectIdProp ?? scope.projectId;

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
      ia_kj_kg: iaKjKg,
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
    } catch (err: unknown) {
      setError(errorText(err, '计算失败'));
      setResult(null);
    } finally {
      setCalculating(false);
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
              <Form.Item label="空气焓 ia（kJ/kg 干空气；沿塔近似恒定）" required>
                <InputNumber
                  data-testid="merkel-ia"
                  value={iaKjKg}
                  min={0}
                  step={1}
                  style={{ width: '100%' }}
                  onChange={(v) => setIaKjKg(v ?? 0)}
                />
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
              <Form.Item label="项目作用域（基准大气压取自项目 BEDD 气象·气压）" required>
                <Typography.Text type="secondary" data-testid="merkel-project">
                  当前项目：{effectiveProjectId ?? '未选择'}
                </Typography.Text>
              </Form.Item>
              <Typography.Text type="secondary">
                基准大气压由服务端按项目解析（项目 BEDD ⇒ 回落标准 101325）⇒
                页面不传气压。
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
                  <Col span={24}>
                    <div style={{ paddingTop: 12 }}>
                      <Tag data-testid="merkel-formula-ref">{result.formula_ref}</Tag>
                    </div>
                  </Col>
                </Row>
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
    </div>
  );
}

export default MerkelPage;
