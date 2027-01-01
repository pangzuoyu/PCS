/**
 * HeatCalcPanel — 换热器工艺计算面板（POST /api/v1/heat/calculate）。
 *
 * 支持 LMTD / EPSILON_NTU / RATING，流动布置含逆流、并流、管壳式与空冷器。
 * 空冷器：热侧工艺流体走管程，冷侧为空气；提供翅片管束几何、空气侧关联式与
 * 管排/管程参数，计算两侧传热系数、管程/空气侧压降及面积校核。
 */
import { useState } from 'react';
import type { JSX } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Divider,
  Form,
  InputNumber,
  Radio,
  Row,
  Select,
  Space,
  Switch,
  Typography,
  message,
} from 'antd';

import { heatApi } from '../../api/heat';
import type { HeatCalcRequest, HeatCalcResponse } from '../../api/heat';
import { computeStreamLabel, type ComputeStreamLite } from '../../hooks/useComputeStreams';
import { streamHeatReadings } from './streamHeatProperties';
import { isCalcSelectableStreamStatus, resolveStreamPhase } from '../../types/stream';
import type {
  HeatAirCoolerGeometryInput,
  HeatAirSideCorrelation,
  HeatArrangement,
  HeatCalcMethod,
  HeatGeometryInput,
  HeatSideInput,
} from '../../types/heat';

interface HeatCalcPanelProps {
  projectId: string | null | undefined;
  /** 可选：调用方注入物流列表（默认由 HeatComputePage 传入）。 */
  streams?: ComputeStreamLite[];
}

type SideForm = {
  /** 所选物流 id（仅表单内跟踪，不提交后端）。 */
  stream_id?: string;
  mass_flow_kg_s?: number | null;
  cp_j_kg_k?: number | null;
  rho_kg_m3?: number | null;
  mu_pa_s?: number | null;
  k_w_m_k?: number | null;
  fouling_m2_k_w?: number | null;
};

type AirCoolerForm = Partial<HeatAirCoolerGeometryInput>;
type GeometryForm = Partial<HeatGeometryInput>;

interface HeatCalcFormValues {
  method: HeatCalcMethod;
  arrangement: HeatArrangement;
  shell_count?: number;
  hot_inlet_c: number;
  cold_inlet_c: number;
  hot_outlet_c?: number | null;
  cold_outlet_c?: number | null;
  ua_w_k?: number | null;
  hot: SideForm;
  cold: SideForm;
  geometry: GeometryForm;
  air_cooler: AirCoolerForm;
}

const DEFAULT_VALUES: HeatCalcFormValues = {
  method: 'LMTD',
  arrangement: 'counterflow',
  shell_count: 1,
  hot_inlet_c: 90,
  cold_inlet_c: 20,
  hot_outlet_c: 60,
  cold_outlet_c: 40,
  ua_w_k: null,
  hot: {
    mass_flow_kg_s: 2,
    cp_j_kg_k: 4180,
    rho_kg_m3: 990,
    mu_pa_s: 0.0007,
    k_w_m_k: 0.62,
    fouling_m2_k_w: 0.0001,
  },
  cold: {
    mass_flow_kg_s: 3,
    cp_j_kg_k: 4180,
    rho_kg_m3: 1000,
    mu_pa_s: 0.001,
    k_w_m_k: 0.6,
    fouling_m2_k_w: 0.0002,
  },
  geometry: {
    tube_od_m: 0.019,
    tube_thickness_m: 0.002,
    tube_length_m: 3,
    tube_count: 100,
    pitch_m: 0.025,
    shell_id_m: 0.5,
    baffle_spacing_m: 0.3,
    tube_passes: 2,
    layout_angle_deg: 30,
    wall_conductivity_w_m_k: 16,
    tube_side: 'hot',
    tube_roughness_m: 0,
  },
  air_cooler: {
    tube_od_m: 0.0254,
    tube_thickness_m: 0.002,
    tube_length_m: 3,
    tube_rows: 4,
    tubes_per_row: 20,
    tube_passes: 2,
    pitch_normal_m: 0.0635,
    pitch_parallel_m: 0.055,
    fin_height_m: 0.0127,
    fin_thickness_m: 0.0004,
    fin_density_per_m: 434.78,
    fin_conductivity_w_m_k: 205,
    wall_conductivity_w_m_k: 16,
    parallel_bays: 1,
    bundles_per_bay: 1,
    corbels: false,
    tube_roughness_m: 0,
    air_side_correlation: 'esdu_high_fin',
  },
};

const AIR_EXAMPLE_VALUES: Partial<HeatCalcFormValues> = {
  method: 'RATING',
  arrangement: 'air_cooler',
  hot_inlet_c: 120,
  cold_inlet_c: 25,
  hot_outlet_c: null,
  cold_outlet_c: null,
  hot: {
    mass_flow_kg_s: 4,
    cp_j_kg_k: 2200,
    rho_kg_m3: 850,
    mu_pa_s: 0.002,
    k_w_m_k: 0.13,
    fouling_m2_k_w: 0.0002,
  },
  cold: {
    mass_flow_kg_s: 10,
    cp_j_kg_k: 1005,
    rho_kg_m3: 1.0,
    mu_pa_s: 0.000018,
    k_w_m_k: 0.026,
    fouling_m2_k_w: 0,
  },
  air_cooler: {
    ...DEFAULT_VALUES.air_cooler,
    tube_rows: 4,
    tube_passes: 2,
    air_side_correlation: 'esdu_high_fin',
  },
};

function toSide(s: SideForm): HeatSideInput {
  return {
    mass_flow_kg_s: Number(s.mass_flow_kg_s),
    cp_j_kg_k: Number(s.cp_j_kg_k),
    ...(s.rho_kg_m3 != null ? { rho_kg_m3: Number(s.rho_kg_m3) } : {}),
    ...(s.mu_pa_s != null ? { mu_pa_s: Number(s.mu_pa_s) } : {}),
    ...(s.k_w_m_k != null ? { k_w_m_k: Number(s.k_w_m_k) } : {}),
    fouling_m2_k_w: Number(s.fouling_m2_k_w ?? 0),
  };
}

function toGeometry(g: GeometryForm): HeatGeometryInput {
  return {
    tube_od_m: Number(g.tube_od_m),
    tube_thickness_m: Number(g.tube_thickness_m),
    tube_length_m: Number(g.tube_length_m),
    tube_count: Number(g.tube_count),
    pitch_m: Number(g.pitch_m),
    shell_id_m: Number(g.shell_id_m),
    baffle_spacing_m: Number(g.baffle_spacing_m),
    tube_passes: Number(g.tube_passes ?? 1),
    layout_angle_deg: (g.layout_angle_deg ?? 30) as HeatGeometryInput['layout_angle_deg'],
    ...(g.baffle_count != null ? { baffle_count: Number(g.baffle_count) } : {}),
    wall_conductivity_w_m_k: Number(g.wall_conductivity_w_m_k ?? 16),
    tube_side: g.tube_side ?? 'hot',
    tube_roughness_m: Number(g.tube_roughness_m ?? 0),
  };
}

function toAirCooler(a: AirCoolerForm): HeatAirCoolerGeometryInput {
  return {
    tube_od_m: Number(a.tube_od_m),
    tube_thickness_m: Number(a.tube_thickness_m),
    tube_length_m: Number(a.tube_length_m),
    tube_rows: Number(a.tube_rows),
    tubes_per_row: Number(a.tubes_per_row),
    tube_passes: Number(a.tube_passes),
    pitch_normal_m: Number(a.pitch_normal_m),
    pitch_parallel_m: Number(a.pitch_parallel_m),
    fin_height_m: Number(a.fin_height_m),
    fin_thickness_m: Number(a.fin_thickness_m),
    fin_density_per_m: Number(a.fin_density_per_m),
    fin_conductivity_w_m_k: Number(a.fin_conductivity_w_m_k ?? 205),
    wall_conductivity_w_m_k: Number(a.wall_conductivity_w_m_k ?? 16),
    parallel_bays: Number(a.parallel_bays ?? 1),
    bundles_per_bay: Number(a.bundles_per_bay ?? 1),
    corbels: Boolean(a.corbels ?? false),
    tube_roughness_m: Number(a.tube_roughness_m ?? 0),
    air_side_correlation: (a.air_side_correlation ??
      'esdu_high_fin') as HeatAirSideCorrelation,
  };
}

const METHOD_OPTIONS: { label: string; value: HeatCalcMethod }[] = [
  { label: 'LMTD', value: 'LMTD' },
  { label: 'ε-NTU', value: 'EPSILON_NTU' },
  { label: 'RATING', value: 'RATING' },
];

const ARRANGEMENT_OPTIONS: { label: string; value: HeatArrangement }[] = [
  { label: '逆流（counterflow）', value: 'counterflow' },
  { label: '并流（parallel）', value: 'parallel' },
  { label: '管壳式（shell_and_tube）', value: 'shell_and_tube' },
  { label: '空冷器（air_cooler）', value: 'air_cooler' },
];

const CORRELATION_OPTIONS: { label: string; value: HeatAirSideCorrelation }[] = [
  { label: 'ESDU 高翅片（esdu_high_fin）', value: 'esdu_high_fin' },
  { label: 'ESDU 低翅片（esdu_low_fin）', value: 'esdu_low_fin' },
  { label: 'Briggs-Young', value: 'briggs_young' },
  { label: 'Ganguli VDI', value: 'ganguli_vdi' },
];

const LAYOUT_OPTIONS = [
  { label: '30°', value: 30 },
  { label: '45°', value: 45 },
  { label: '60°', value: 60 },
  { label: '90°', value: 90 },
];

function fmt(v: number | null | undefined, digits = 3): string {
  if (v == null || !Number.isFinite(v)) return '—';
  return v.toLocaleString('zh-CN', {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  });
}

function fmtBool(v: boolean | null | undefined): string {
  if (v == null) return '—';
  return v ? '通过' : '不通过';
}

function SideFields({
  prefix,
  sideLabel,
  streamOptions,
  onSelectStream,
}: {
  prefix: 'hot' | 'cold';
  sideLabel: string;
  streamOptions: { value: string; label: string }[];
  onSelectStream: (prefix: 'hot' | 'cold', streamId: string | undefined) => void;
}) {
  return (
    <Card type="inner" title={sideLabel} size="small" style={{ marginBottom: 12 }}>
      <Form.Item
        name={[prefix, 'stream_id']}
        label="选择物流（自动带入流量与物性）"
        tooltip="从项目物流中选择，自动填充质量流量、比热容、密度、粘度、导热系数及入口温度；可继续手工修改"
      >
        <Select
          allowClear
          showSearch
          optionFilterProp="label"
          placeholder="选择物流自动填充（也可手工输入）"
          options={streamOptions}
          onChange={(v) => onSelectStream(prefix, v as string | undefined)}
        />
      </Form.Item>
      <Row gutter={12}>
        <Col span={8}>
          <Form.Item
            name={[prefix, 'mass_flow_kg_s']}
            label="质量流量 (kg/s)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={8}>
          <Form.Item
            name={[prefix, 'cp_j_kg_k']}
            label="比热容 Cp (J/(kg·K))"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={10} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={8}>
          <Form.Item name={[prefix, 'rho_kg_m3']} label="密度 ρ (kg/m³)">
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={8}>
          <Form.Item name={[prefix, 'mu_pa_s']} label="动力粘度 μ (Pa·s)">
            <InputNumber step={0.0001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={8}>
          <Form.Item name={[prefix, 'k_w_m_k']} label="导热系数 k (W/(m·K))">
            <InputNumber step={0.01} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={8}>
          <Form.Item name={[prefix, 'fouling_m2_k_w']} label="污垢热阻 (m²·K/W)">
            <InputNumber step={0.0001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
      </Row>
    </Card>
  );
}

function ShellGeometryFields() {
  return (
    <Card type="inner" title="管壳式几何" size="small" style={{ marginBottom: 12 }}>
      <Row gutter={12}>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'tube_od_m']}
            label="管外径 Do (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'tube_thickness_m']}
            label="管壁厚 t (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.0001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'tube_length_m']}
            label="管长 L (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'tube_count']}
            label="管数 N"
            rules={[{ required: true, type: 'number', min: 1 }]}
          >
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'pitch_m']}
            label="管中心距 p (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'shell_id_m']}
            label="壳体内径 (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.01} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['geometry', 'baffle_spacing_m']}
            label="折流板间距 B (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.01} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['geometry', 'tube_passes']} label="管程数">
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['geometry', 'layout_angle_deg']} label="布管角">
            <Select options={LAYOUT_OPTIONS} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['geometry', 'tube_side']} label="走管程物流">
            <Select
              options={[
                { label: '热侧 hot', value: 'hot' },
                { label: '冷侧 cold', value: 'cold' },
              ]}
            />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['geometry', 'wall_conductivity_w_m_k']} label="管壁导热系数">
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['geometry', 'tube_roughness_m']} label="管壁粗糙度 (m)">
            <InputNumber step={0.00001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
      </Row>
    </Card>
  );
}

function AirCoolerGeometryFields() {
  return (
    <Card
      type="inner"
      title="空冷器翅片管束几何（热侧工艺流体走管程，冷侧为空气）"
      size="small"
      style={{ marginBottom: 12 }}
    >
      <Row gutter={12}>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tube_od_m']}
            label="管外径 Do (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tube_thickness_m']}
            label="管壁厚 t (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.0001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tube_length_m']}
            label="有效管长 L (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tube_rows']}
            label="管排数"
            rules={[{ required: true, type: 'number', min: 1 }]}
          >
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tubes_per_row']}
            label="每排管数"
            rules={[{ required: true, type: 'number', min: 1 }]}
          >
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'tube_passes']}
            label="管程数"
            rules={[{ required: true, type: 'number', min: 1 }]}
          >
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'pitch_normal_m']}
            label="垂直气流管距 (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'pitch_parallel_m']}
            label="平行气流管距 (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'fin_height_m']}
            label="翅片高度 (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'fin_thickness_m']}
            label="翅片厚度 (m)"
            rules={[{ required: true, type: 'number', min: 0.000001 }]}
          >
            <InputNumber step={0.0001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item
            name={['air_cooler', 'fin_density_per_m']}
            label="翅片密度 (片/m)"
            rules={[{ required: true, type: 'number', min: 1 }]}
          >
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'fin_conductivity_w_m_k']} label="翅片导热系数">
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'wall_conductivity_w_m_k']} label="管壁导热系数">
            <InputNumber step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'parallel_bays']} label="并联跨数">
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'bundles_per_bay']} label="每跨管束数">
            <InputNumber min={1} step={1} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'tube_roughness_m']} label="管内壁粗糙度 (m)">
            <InputNumber step={0.00001} style={{ width: '100%' }} />
          </Form.Item>
        </Col>
        <Col span={6}>
          <Form.Item name={['air_cooler', 'corbels']} label="侧挡板 corbels" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Col>
        <Col span={12}>
          <Form.Item name={['air_cooler', 'air_side_correlation']} label="空气侧关联式">
            <Select options={CORRELATION_OPTIONS} />
          </Form.Item>
        </Col>
      </Row>
    </Card>
  );
}

function ResultView({ result }: { result: HeatCalcResponse }): JSX.Element {
  return (
    <Card
      type="inner"
      className="calc-result"
      title="工艺计算结果"
      style={{ marginTop: 12 }}
    >
      <Alert
        type="info"
        showIcon
        message={`方法：${result.method} · 布置：${result.arrangement} · 工作点：Q = ${fmt(result.duty_w, 1)} W`}
        style={{ marginBottom: 12 }}
      />
      <Descriptions column={2} bordered size="small">
        <Descriptions.Item label="热负荷 Q (W)">{fmt(result.duty_w, 1)}</Descriptions.Item>
        <Descriptions.Item label="热平衡偏差 (%)">
          {fmt(result.energy_balance_error_percent, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="热侧出口 (°C)">
          {fmt(result.hot_outlet_c, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="冷侧出口 (°C)">
          {fmt(result.cold_outlet_c, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="LMTD (K)">{fmt(result.lmtd_k, 3)}</Descriptions.Item>
        <Descriptions.Item label="Ft 修正">{fmt(result.ft_correction, 4)}</Descriptions.Item>
        <Descriptions.Item label="MTD (K)">{fmt(result.mtd_k, 3)}</Descriptions.Item>
        <Descriptions.Item label="效能 ε">{fmt(result.effectiveness, 4)}</Descriptions.Item>
        <Descriptions.Item label="NTU">{fmt(result.ntu, 4)}</Descriptions.Item>
        <Descriptions.Item label="Cr = Cmin/Cmax">{fmt(result.cr, 4)}</Descriptions.Item>
        <Descriptions.Item label="所需 UA (W/K)">
          {fmt(result.ua_required_w_k, 1)}
        </Descriptions.Item>
        <Descriptions.Item label="可用 UA (W/K)">
          {fmt(result.ua_available_w_k, 1)}
        </Descriptions.Item>
        <Descriptions.Item label="U 运行 (W/(m²·K))">
          {fmt(result.u_service_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="U 清洁 (W/(m²·K))">
          {fmt(result.u_clean_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="h 管程内侧 (W/(m²·K))">
          {fmt(result.h_tube_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="h 管程外侧基准 (W/(m²·K))">
          {fmt(result.h_tube_outer_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="h 壳程 (W/(m²·K))">
          {fmt(result.h_shell_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="h 空气侧 (W/(m²·K))">
          {fmt(result.h_air_w_m2_k, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="管程压降 (Pa)">
          {fmt(result.tube_pressure_drop_pa, 1)}
        </Descriptions.Item>
        <Descriptions.Item label="壳程压降 (Pa)">
          {fmt(result.shell_pressure_drop_pa, 1)}
        </Descriptions.Item>
        <Descriptions.Item label="空气侧压降 (Pa)">
          {fmt(result.air_pressure_drop_pa, 1)}
        </Descriptions.Item>
        <Descriptions.Item label="可用面积 (m²)">
          {fmt(result.area_available_m2, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="所需面积 (m²)">
          {fmt(result.area_required_m2, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="面积余量 (%)">
          {fmt(result.area_margin_percent, 2)}
        </Descriptions.Item>
        <Descriptions.Item label="面积校核">{fmtBool(result.area_check_passed)}</Descriptions.Item>
        <Descriptions.Item label="管数 / 最大管数">
          {result.tube_count ?? '—'} / {result.tube_count_max ?? '—'}
        </Descriptions.Item>
        <Descriptions.Item label="管数校核">
          {fmtBool(result.tube_count_check_passed)}
        </Descriptions.Item>
        <Descriptions.Item label="空气侧总扩展面积 (m²)">
          {fmt(result.air_side_area_m2, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="空气侧最小流通面积 (m²)">
          {fmt(result.air_min_flow_area_m2, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="迎风面积 (m²)">
          {fmt(result.air_face_area_m2, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="面积增加比">
          {fmt(result.air_area_increase_ratio, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="空气流速 (m/s)">
          {fmt(result.air_velocity_m_s, 3)}
        </Descriptions.Item>
        <Descriptions.Item label="空气 Re / Pr">
          {fmt(result.reynolds_air, 1)} / {fmt(result.prandtl_air, 3)}
        </Descriptions.Item>
      </Descriptions>

      {result.warnings.length > 0 && (
        <Alert
          type="warning"
          showIcon
          style={{ marginTop: 12 }}
          message="计算告警"
          description={
            <ul style={{ margin: 0, paddingLeft: 20 }}>
              {result.warnings.map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          }
        />
      )}
      <Typography.Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
        公式溯源：<code>{result.formula_ref}</code>
      </Typography.Paragraph>
    </Card>
  );
}

export function HeatCalcPanel({ projectId, streams = [] }: HeatCalcPanelProps): JSX.Element {
  const [form] = Form.useForm<HeatCalcFormValues>();
  const calcStreams = streams.filter((s) => isCalcSelectableStreamStatus(s.sign_status));
  const streamOptions = calcStreams.map((s) => {
    const phase = resolveStreamPhase(s);
    return {
      value: s.stream_id,
      label: `${computeStreamLabel(s)}（${s.stream_id}${phase ? ` · ${phase}` : ''}）`,
    };
  });
  const onSelectStream = (prefix: 'hot' | 'cold', streamId: string | undefined) => {
    if (!streamId) return;
    const s = calcStreams.find((x) => x.stream_id === streamId);
    if (!s) return;
    const r = streamHeatReadings(s);
    const current = (form.getFieldValue(prefix) as SideForm | undefined) ?? {};
    const nextSide: SideForm = {
      ...current,
      stream_id: streamId,
      mass_flow_kg_s: r.mass_flow_kg_s,
      cp_j_kg_k: r.cp_j_kg_k,
      rho_kg_m3: r.rho_kg_m3,
      mu_pa_s: r.mu_pa_s,
      k_w_m_k: r.k_w_m_k,
    };
    if (prefix === 'hot') {
      form.setFieldsValue({
        hot: nextSide,
        ...(r.temp_c != null ? { hot_inlet_c: r.temp_c } : {}),
      });
    } else {
      form.setFieldsValue({
        cold: nextSide,
        ...(r.temp_c != null ? { cold_inlet_c: r.temp_c } : {}),
      });
    }
  };
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<HeatCalcResponse | null>(null);
  const [method, setMethod] = useState<HeatCalcMethod>('LMTD');
  const [arrangement, setArrangement] = useState<HeatArrangement>('counterflow');

  const onCalculate = async () => {
    if (!projectId) {
      message.warning('没有可用的项目作用域，无法计算');
      return;
    }
    let values: HeatCalcFormValues;
    try {
      values = await form.validateFields();
    } catch {
      return;
    }
    if (values.method === 'LMTD' && (values.hot_outlet_c == null || values.cold_outlet_c == null)) {
      message.warning('LMTD 方法需要提供热侧出口与冷侧出口温度');
      return;
    }
    if (
      values.method === 'RATING' &&
      (values.hot_outlet_c == null) !== (values.cold_outlet_c == null)
    ) {
      message.warning('RATING 方法的冷热出口温度需同时提供或同时留空');
      return;
    }

    const req: HeatCalcRequest = {
      project_id: projectId,
      method: values.method,
      arrangement: values.arrangement,
      shell_count: Number(values.shell_count ?? 1),
      hot_inlet_c: Number(values.hot_inlet_c),
      cold_inlet_c: Number(values.cold_inlet_c),
      hot: toSide(values.hot),
      cold: toSide(values.cold),
    };
    if (values.method === 'LMTD') {
      req.hot_outlet_c = Number(values.hot_outlet_c);
      req.cold_outlet_c = Number(values.cold_outlet_c);
    } else if (values.method === 'RATING' && values.hot_outlet_c != null) {
      req.hot_outlet_c = Number(values.hot_outlet_c);
      req.cold_outlet_c = Number(values.cold_outlet_c);
    }
    if (values.ua_w_k != null) req.ua_w_k = Number(values.ua_w_k);
    if (values.arrangement === 'shell_and_tube') {
      req.geometry = toGeometry(values.geometry);
    }
    if (values.arrangement === 'air_cooler') {
      req.air_cooler = toAirCooler(values.air_cooler);
    }

    setLoading(true);
    try {
      const resp = await heatApi.calculate(req);
      setResult(resp);
      message.success('换热器工艺计算完成');
    } catch (err: unknown) {
      let msg = '换热器计算失败';
      if (err && typeof err === 'object' && 'response' in err) {
        const data = (err as { response?: { data?: { message?: string } } }).response?.data;
        if (data?.message) msg = data.message;
      }
      message.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const onValuesChange = (changed: Partial<HeatCalcFormValues>) => {
    if (changed.method) setMethod(changed.method);
    if (changed.arrangement) setArrangement(changed.arrangement);
  };

  const onReset = () => {
    form.resetFields();
    setMethod('LMTD');
    setArrangement('counterflow');
    setResult(null);
  };

  const loadAirExample = () => {
    form.setFieldsValue({
      ...AIR_EXAMPLE_VALUES,
      ...(AIR_EXAMPLE_VALUES.hot
        ? { hot: { ...AIR_EXAMPLE_VALUES.hot, stream_id: undefined } }
        : {}),
      ...(AIR_EXAMPLE_VALUES.cold
        ? { cold: { ...AIR_EXAMPLE_VALUES.cold, stream_id: undefined } }
        : {}),
    });
    setMethod('RATING');
    setArrangement('air_cooler');
    setResult(null);
  };

  return (
    <Card
      title="换热器工艺计算（LMTD / ε-NTU / 空冷器）"
      style={{ marginBottom: 16 }}
      data-testid="heat-calc-panel"
      extra={
        <Space>
          {arrangement === 'air_cooler' && (
            <Button onClick={loadAirExample}>载入空冷器示例</Button>
          )}
          <Button onClick={onReset}>重置计算</Button>
          <Button type="primary" loading={loading} onClick={() => void onCalculate()}>
            开始计算
          </Button>
        </Space>
      }
    >
      <Form
        form={form}
        layout="vertical"
        initialValues={DEFAULT_VALUES}
        onValuesChange={onValuesChange}
      >
        <Row gutter={12}>
          <Col span={6}>
            <Form.Item name="method" label="计算方法" rules={[{ required: true }]}>
              <Radio.Group options={METHOD_OPTIONS} optionType="button" />
            </Form.Item>
          </Col>
          <Col span={10}>
            <Form.Item name="arrangement" label="流动布置" rules={[{ required: true }]}>
              <Radio.Group options={ARRANGEMENT_OPTIONS} optionType="button" />
            </Form.Item>
          </Col>
          <Col span={4}>
            <Form.Item name="shell_count" label="串联壳程数">
              <InputNumber min={1} step={1} style={{ width: '100%' }} />
            </Form.Item>
          </Col>
          <Col span={4}>
            <Form.Item name="ua_w_k" label="显式 UA (W/K，可选)">
              <InputNumber min={0.000001} step={100} style={{ width: '100%' }} />
            </Form.Item>
          </Col>
        </Row>

        <Row gutter={12}>
          <Col span={6}>
            <Form.Item
              name="hot_inlet_c"
              label="热侧入口温度 (°C)"
              rules={[{ required: true, type: 'number' }]}
            >
              <InputNumber step={1} style={{ width: '100%' }} />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item
              name="cold_inlet_c"
              label="冷侧入口温度 (°C)"
              rules={[{ required: true, type: 'number' }]}
            >
              <InputNumber step={1} style={{ width: '100%' }} />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item name="hot_outlet_c" label="热侧出口温度 (°C)">
              <InputNumber
                step={1}
                style={{ width: '100%' }}
                disabled={method === 'EPSILON_NTU'}
              />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item name="cold_outlet_c" label="冷侧出口温度 (°C)">
              <InputNumber
                step={1}
                style={{ width: '100%' }}
                disabled={method === 'EPSILON_NTU'}
              />
            </Form.Item>
          </Col>
        </Row>

        {arrangement === 'air_cooler' && (
          <Alert
            type="info"
            showIcon
            style={{ marginBottom: 12 }}
            message="空冷器：热侧 = 管程工艺流体，冷侧 = 空气；ε-NTU 仅支持单排单程、N 排 N 程（≤5 排）或 4 排 2 程。"
          />
        )}

        <Divider orientation="left">两侧物流参数</Divider>
        <Row gutter={12}>
          <Col span={12}>
            <SideFields
              prefix="hot"
              sideLabel={arrangement === 'air_cooler' ? '热侧（工艺流体，管程）' : '热侧物流'}
              streamOptions={streamOptions}
              onSelectStream={onSelectStream}
            />
          </Col>
          <Col span={12}>
            <SideFields
              prefix="cold"
              sideLabel={arrangement === 'air_cooler' ? '冷侧（空气）' : '冷侧物流'}
              streamOptions={streamOptions}
              onSelectStream={onSelectStream}
            />
          </Col>
        </Row>

        {arrangement === 'shell_and_tube' && <ShellGeometryFields />}
        {arrangement === 'air_cooler' && <AirCoolerGeometryFields />}

        {result && <ResultView result={result} />}
      </Form>
    </Card>
  );
}

export default HeatCalcPanel;
