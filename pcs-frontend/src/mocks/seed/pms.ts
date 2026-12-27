/**
 * PMS / BEDD seed（P10-H · T2 · TODO-195）。
 *
 * ⚠️ **形状照抄契约**（`PmsItemListResponse` / `BeddResponse` / `UiSchemaResponse`）
 * ⇒ ⇒ mock 通道与真后端**同一形状**（漂移棘轮盯着）。
 *
 * ⚠️ **BEDD 的 uiSchema 字段表是后端 `app/schemas/bedd.py::BEDD_FIELDS` 的镜像**
 * ⇒ ⇒ 两边必须同步 ⇒ ⇒ **漂移由一条前端测试盯着**
 * （`tests/mocks/bedd_ui_schema_drift.test.ts` ⇒ ⇒ 读后端源文件比对字段路径）
 * ⇒ ⇒ 「替身比被测物更宽容」这条老毛病在 BEDD 上被堵住了。
 */
import type { components } from '../../types/api';
import type { UiSchemaField } from '../../components/common/SchemaForm';

type PmsItemListResponse = components['schemas']['PmsItemListResponse'];
type PmsItemDetailResponse = components['schemas']['PmsItemDetailResponse'];
type PmsSpec = components['schemas']['PmsSpec'];
type BeddResponse = components['schemas']['BeddResponse'];

// ⚠️ mock 通道的项目 id **只有一份定义**（`seed/ids.ts`）⇒ ⇒ ⇒
//    （TODO-167：此前 `ids.ts` 与本文件**各写一份**、值相同 ⇒ ⇒ ⇒ 改名时
//    两边会分叉 ⇒ ⇒ ⇒ 合并 ⇒ ⇒ ⇒ 改一处即全 mock 生效）。
import { MOCK_PROJECT_ID } from './ids';
export { MOCK_PROJECT_ID };

export const seedPmsList: PmsItemListResponse = {
  items: [
    {
      item_id: '11111111-1111-1111-1111-111111111101',
      project_id: MOCK_PROJECT_ID,
      pms_no: 'PMS-CS-001',
      description: '碳钢管道一般工况',
      pms_class: 'CS-A',
      hazard_level: 'LOW',
      sign_status: 'DRAFT',
      record_hash: 'a1b2c3d4e5f60718',
      created_by: null,
      created_at: '2026-09-10T10:00:00Z',
      updated_at: null,
      index_row: {
        piping_class: 'PMS-CS-001',
        service: '碳钢管道一般工况',
        fluid: ['工艺水'],
        design_pressure: '1.96',
        design_temperature: '38',
        flange_rating: '150LB RF',
        corrosion_allowance: '1.6',
        basic_material: 'A106 Gr.B',
        nps: '1/2 – 12',
      },
    },
    {
      item_id: '11111111-1111-1111-1111-111111111102',
      project_id: MOCK_PROJECT_ID,
      pms_no: 'PMS-SS-002',
      description: '不锈钢管道腐蚀性工况',
      pms_class: 'SS-B',
      hazard_level: 'MEDIUM',
      sign_status: 'CHECKED',
      record_hash: 'b2c3d4e5f6071829',
      created_by: null,
      created_at: '2026-09-11T10:00:00Z',
      updated_at: null,
      index_row: {
        piping_class: 'PMS-SS-002',
        service: '不锈钢管道腐蚀性工况',
        fluid: ['含酸废水'],
        design_pressure: '1.58',
        design_temperature: '150',
        flange_rating: '150LB RF',
        corrosion_allowance: '0',
        basic_material: 'A312 TP304',
        nps: '1/2 – 6',
      },
    },
  ],
  total: 2,
  limit: 100,
  offset: 0,
};

/** 等级明细（`pms_items.spec_json`）的 mock 初始值。 */
export const seedPmsSpecs: Record<string, PmsSpec> = {
  '11111111-1111-1111-1111-111111111101': {
    source_file: 'PMS-CS-001.doc',
    class_no: 'PMS-CS-001',
    service: '工艺水',
    corrosion_allowance: '1.6',
    pwht: 'No',
    branch_table: '2',
    pt_rating: [
      { temp: '-29/38', pressure: '1.96' },
      { temp: '100', pressure: '1.77' },
    ],
    components: [
      {
        group: 'PIPE',
        item: '管子 PIPE',
        nom_size: '1/2 – 12',
        material: 'A106 Gr.B',
        grade: '',
        end_type: 'BW',
        type_or_thk: 'SCH40',
        face: '',
        body_trim: '',
        valve_no: '',
        produce: 'SMLS',
        standard: 'ASME B36.10',
        note: '',
      },
      {
        group: 'FLANGE',
        item: '法兰 FLANGE',
        nom_size: '1/2 – 12',
        material: 'A105',
        grade: '150LB',
        end_type: '',
        type_or_thk: 'WN',
        face: 'RF',
        body_trim: '',
        valve_no: '',
        produce: '',
        standard: 'ASME B16.5',
        note: '',
      },
    ],
    notes: ['NOTE: 一般碳钢管道。'],
  },
  '11111111-1111-1111-1111-111111111102': {
    source_file: 'PMS-SS-002.doc',
    class_no: 'PMS-SS-002',
    service: '含酸废水',
    corrosion_allowance: '0',
    pwht: 'No',
    branch_table: '3',
    pt_rating: [
      { temp: '-29/38', pressure: '1.96' },
      { temp: '150', pressure: '1.58' },
    ],
    components: [],
    notes: [],
  },
};

/** 组装详情响应（契约 `PmsItemDetailResponse`）。 */
export function buildPmsDetail(
  item: NonNullable<PmsItemListResponse['items']>[number],
  spec: PmsSpec,
): PmsItemDetailResponse {
  return { ...item, spec_json: spec };
}

function splitFluids(service: string): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const part of service.split(/[,，;；、\n]+/)) {
    const v = part.trim();
    if (v && !seen.has(v)) {
      seen.add(v);
      out.push(v);
    }
  }
  return out;
}

/** mock 侧的实时索引推导（与后端 `pms_index.build_pms_index` 同口径）。 */
export function buildPmsIndex(
  item: NonNullable<PmsItemListResponse['items']>[number],
  spec: PmsSpec,
): components['schemas']['PmsIndexRow'] {
  const nums = (row: { temp: string; pressure: string }): number =>
    Number.isFinite(Number(row.temp)) ? Number(row.temp) : Number.NEGATIVE_INFINITY;
  const top = [...(spec.pt_rating ?? [])].sort((a, b) => nums(b) - nums(a))[0];
  const distinct = (values: string[]): string =>
    [...new Set(values.filter(Boolean))].join(' / ');
  const pipe = (spec.components ?? []).filter((c) => c.group === 'PIPE');
  const flange = (spec.components ?? []).filter((c) => c.group === 'FLANGE');
  return {
    piping_class: item.pms_no,
    service: spec.service || item.description,
    fluid: splitFluids(spec.service),
    design_pressure: top?.pressure ?? '',
    design_temperature: top?.temp ?? '',
    flange_rating: distinct(
      flange.map((c) =>
        [c.grade, c.type_or_thk, c.face].filter(Boolean).join(' '),
      ),
    ),
    corrosion_allowance: spec.corrosion_allowance,
    basic_material: distinct(pipe.map((c) => c.material)) || item.pms_class,
    nps: distinct(pipe.map((c) => c.nom_size)),
  };
}

export const seedBedd: BeddResponse = {
  project_id: MOCK_PROJECT_ID,
  document: {
    meteorology: {
      temperature: 25.5,
      humidity: 60,
      pressure: 101.3,
      wind: 3.2,
      rainfall: 600,
      snowfall: null,
      evaporation: 1200,
      thunderstorm: 12,
      fog: 5,
      sunshine: 2200,
      solar_radiation: 500,
      soil: '壤土',
      dust: null,
      altitude: 10,
    },
    hydrology_geology: { tidal: null, river: '厂区北侧 2 km', geology: '粉质黏土' },
    seismic: { intensity: '7 度', acceleration: 0.1, group: '第三组', site_category: 'Ⅱ 类' },
    utilities: {
      steam: '自产 1.0 MPa',
      water: '厂内循环水',
      air: '空压站',
      nitrogen: '空分',
      fuel_gas: '自产',
      fuel_oil: null,
      hydrogen: null,
      chemicals: '外购',
      heat_transfer_oil: null,
      condensate: '回收',
      electrical: '110 kV 双回路',
      electrical_specs: [
        {
          key: 'elec_1',
          name: '低压电机 380V',
          load_type: 'MOTOR',
          min_power_kw: 1,
          max_power_kw: 160,
          voltage_v: 380,
          secondary_voltage_v: null,
          phases: 3,
          wires: 3,
          frequency_hz: 50,
          earthing: 'TN-S',
          notes: '低压动力电机',
        },
        {
          key: 'elec_2',
          name: '高压电机 10kV',
          load_type: 'MOTOR',
          min_power_kw: 160,
          max_power_kw: 5000,
          voltage_v: 10000,
          secondary_voltage_v: null,
          phases: 3,
          wires: 3,
          frequency_hz: 50,
          earthing: 'TN-S',
          notes: '大功率电机',
        },
      ],
    },
    emission_limits: {
      gas: 'GB 14554',
      incineration: 'GB 18484',
      dust: 'GB 16297',
      wastewater: 'GB 8978',
      noise: '55 dB(A)',
      workplace_air: 'GBZ 2.1',
    },
    design_criteria: { design_life: 20, operation: '连续', transportation: null, noise: 60 },
    safety_fire: {
      fire_pump: '2 台 × 100%',
      fire_truck: '2 台',
      foam: '3%',
      sprinkler: '全厂覆盖',
      detection: '火焰+可燃气体',
      isolation_valve: '电动',
      safety_shower: '每 30 m',
    },
    flare: {
      back_pressure: 101.3,
      radiation: 4.73,
      allowable_radiation_personnel: 9.46,
      allowable_radiation_emergency: 6.31,
      allowable_radiation_property_line: 4.73,
      net_heating_value: 97.51645,
      lel: 2.1,
      specific_heat_ratio: 1.1,
      fraction_radiated: 0.3,
      transmissivity: 1,
      tip_mach: 0.5,
      tip_pressure: 108,
      flare_height: 93.28,
      flare_tip_diameter: 0.8845,
      flare_flow: 232651.066,
      flare_mw: 46.1,
      flare_temp: 150,
      header_inner_diameter: 500,
      pipe_roughness: 0.05,
      header_length: 600,
      vessel_diameter: 3.62,
      vessel_length: 4.57,
      droplet_diameter: 300,
      liquid_holdup: 30,
      slops_volume: 0,
      drag_coefficient: 1.3,
    },
    interface_conditions: { inlet: '详见附件 A-01', outlet: '详见附件 A-02' },
  },
  updated_at: '2026-09-12T08:00:00Z',
};

/**
 * BEDD 的 uiSchema 字段（**后端 `BEDD_FIELDS` 的镜像** ⇒ ⇒ 路径与标签逐条相同）。
 *
 * ⚠️ 控件类型与后端一致（Input / NumberInput）⇒ ⇒ 前端 SchemaForm 渲染一致。
 */
type BeddUiFieldKind = 'number' | 'text' | 'utility_streams' | 'electrical_specs';

const BEDD_LEGACY_UTILITY_FIELDS = new Set<string>([
  'air',
  'caustic',
  'chemicals',
  'condensate',
  'cooling_water',
  'deaerated_water',
  'demineralized_water',
  'electrical',
  'fire_water',
  'fuel_gas',
  'fuel_oil',
  'heat_transfer_oil',
  'hydrogen',
  'instrument_air',
  'mdea',
  'natural_gas',
  'nitrogen',
  'potable_water',
  'process_fluids',
  'process_water',
  'raw_water',
  'steam',
  'water',
]);

const BEDD_UI_FIELDS: Array<
  [string, string, string, BeddUiFieldKind, string | null]
> = [
  ['meteorology', 'temperature', '温度', 'number', 'degC'],
  ['meteorology', 'humidity', '湿度', 'number', '%'],
  ['meteorology', 'pressure', '气压', 'number', 'kPa'],
  ['meteorology', 'wind', '风', 'number', 'm/s'],
  ['meteorology', 'rainfall', '降雨', 'number', 'mm/a'],
  ['meteorology', 'snowfall', '雪', 'number', 'mm/a'],
  ['meteorology', 'evaporation', '蒸发', 'number', 'mm/a'],
  ['meteorology', 'thunderstorm', '雷暴', 'number', 'd/a'],
  ['meteorology', 'fog', '雾', 'number', 'd/a'],
  ['meteorology', 'sunshine', '日照', 'number', 'h/a'],
  ['meteorology', 'solar_radiation', '太阳辐射', 'number', 'W/m2'],
  ['meteorology', 'soil', '土壤', 'text', null],
  ['meteorology', 'dust', '粉尘', 'text', null],
  ['meteorology', 'altitude', '海拔', 'number', 'm'],
  ['meteorology', 'temperature_max', '极端最高气温', 'number', 'degC'],
  ['meteorology', 'temperature_min', '极端最低气温', 'number', 'degC'],
  ['meteorology', 'temperature_coldest_month', '最冷月平均气温', 'number', 'degC'],
  ['meteorology', 'temperature_hottest_month', '最热月平均气温', 'number', 'degC'],
  ['meteorology', 'humidity_hottest_month', '最热月平均相对湿度', 'number', '%'],
  ['meteorology', 'humidity_coldest_month', '最冷月平均相对湿度', 'number', '%'],
  ['meteorology', 'humidity_max_monthly', '月平均相对湿度最大值', 'number', '%'],
  ['meteorology', 'humidity_min_monthly', '月平均相对湿度最小值', 'number', '%'],
  ['meteorology', 'dry_bulb_temp_summer', '夏季空调室外计算干球温度', 'number', 'degC'],
  ['meteorology', 'humidity_design_summer', '夏季空调室外计算相对湿度', 'number', '%'],
  ['meteorology', 'dry_bulb_temp_winter', '冬季空调室外计算干球温度', 'number', 'degC'],
  ['meteorology', 'humidity_design_winter', '冬季空调室外计算相对湿度', 'number', '%'],
  ['meteorology', 'pressure_max', '极端最高气压', 'number', 'kPa'],
  ['meteorology', 'pressure_min', '极端最低气压', 'number', 'kPa'],
  ['meteorology', 'pressure_summer', '夏季平均气压', 'number', 'kPa'],
  ['meteorology', 'pressure_winter', '冬季平均气压', 'number', 'kPa'],
  ['meteorology', 'rainfall_24h', '24小时最大降雨', 'number', 'mm'],
  ['meteorology', 'rainfall_1h', '1小时最大降雨', 'number', 'mm'],
  ['meteorology', 'snow_pressure', '基本雪压', 'number', 'kPa'],
  ['meteorology', 'snow_depth_max', '最大积雪深度', 'number', 'mm'],
  ['meteorology', 'wind_instant_max', '瞬时最大风速', 'number', 'm/s'],
  ['meteorology', 'wind_pressure', '基本风压', 'number', 'kPa'],
  ['meteorology', 'wind_direction', '主导风向', 'text', null],
  ['meteorology', 'frost_depth', '冻土深度', 'number', 'm'],
  ['meteorology', 'temperature_min_monthly', '月平均气温最低值', 'number', 'degC'],
  ['meteorology', 'wind_summer', '夏季平均风速', 'number', 'm/s'],
  ['meteorology', 'wind_winter', '冬季平均风速', 'number', 'm/s'],
  ['meteorology', 'wind_typhoon_max', '最大台风平均风速', 'number', 'm/s'],
  ['meteorology', 'wind_frequency', '主导风向频率', 'number', '%'],
  ['meteorology', 'wind_direction_secondary', '次主导风向', 'text', null],
  ['meteorology', 'wind_direction_summer', '夏季主导风向', 'text', null],
  ['meteorology', 'wind_direction_winter', '冬季主导风向', 'text', null],
  ['meteorology', 'terrain_roughness', '地面粗糙度类别', 'text', null],
  ['meteorology', 'rainfall_annual_max', '年最大降雨量', 'number', 'mm'],
  ['meteorology', 'rainfall_annual_min', '年最小降雨量', 'number', 'mm'],
  ['meteorology', 'rainfall_30min', '30分钟最大降雨', 'number', 'mm'],
  ['meteorology', 'rainfall_20min', '20分钟最大降雨', 'number', 'mm'],
  ['meteorology', 'rainfall_10min', '10分钟最大降雨', 'number', 'mm'],
  ['meteorology', 'rainfall_5d', '5天最大降雨', 'number', 'mm'],
  ['meteorology', 'rainfall_days', '年平均降雨日数', 'number', 'd/a'],
  ['meteorology', 'rainfall_continuous_days', '最长连续降雨日数', 'number', 'd'],
  ['meteorology', 'rainfall_formula', '降雨强度公式说明', 'text', null],
  ['meteorology', 'evaporation_max_monthly', '月最大蒸发量', 'number', 'mm'],
  ['meteorology', 'evaporation_min_monthly', '月最小蒸发量', 'number', 'mm'],
  ['meteorology', 'snowfall_days_avg', '年平均降雪日数', 'number', 'd/a'],
  ['meteorology', 'snowfall_days_max', '最大降雪日数', 'number', 'd/a'],
  ['meteorology', 'snowfall_days_min', '最小降雪日数', 'number', 'd/a'],
  ['meteorology', 'snow_pressure_100', '基本雪压百年值', 'number', 'kPa'],
  ['meteorology', 'snow_load_note', '雪荷载采用说明', 'text', null],
  ['meteorology', 'thunderstorm_max', '最大雷暴日数', 'number', 'd/a'],
  ['meteorology', 'thunderstorm_min', '最小雷暴日数', 'number', 'd/a'],
  ['meteorology', 'fog_max', '最大雾日数', 'number', 'd/a'],
  ['meteorology', 'sunshine_max', '年最大日照时数', 'number', 'h/a'],
  ['meteorology', 'frost_days', '年平均霜期', 'number', 'd/a'],
  ['meteorology', 'typhoon', '台风', 'text', null],
  ['meteorology', 'climate_summary', '气候概况', 'text', null],
  ['meteorology', 'wind_notes', '风条件说明', 'text', null],
  ['meteorology', 'snow_depth_note', '最大积雪深度说明', 'text', null],
  ['hydrology_geology', 'tidal', '潮汐', 'text', null],
  ['hydrology_geology', 'river', '河流', 'text', null],
  ['hydrology_geology', 'geology', '地质', 'text', null],
  ['hydrology_geology', 'groundwater_depth', '地下水深度', 'number', 'm'],
  ['hydrology_geology', 'geography', '地理位置', 'text', null],
  ['hydrology_geology', 'tidal_datum', '潮位基准', 'text', null],
  ['hydrology_geology', 'tidal_diff_avg', '年平均潮差', 'number', 'm'],
  ['hydrology_geology', 'tidal_diff_max', '最大潮差', 'number', 'm'],
  ['hydrology_geology', 'tidal_high_avg', '年平均高潮位', 'number', 'm'],
  ['hydrology_geology', 'tidal_low_avg', '年平均低潮位', 'number', 'm'],
  ['hydrology_geology', 'tidal_mean', '平均潮位', 'number', 'm'],
  ['hydrology_geology', 'tidal_max_recorded', '历史最高潮位', 'number', 'm'],
  ['hydrology_geology', 'tidal_min_recorded', '历史最低潮位', 'number', 'm'],
  ['hydrology_geology', 'tidal_flood_duration', '年平均涨潮历时', 'number', 'h'],
  ['hydrology_geology', 'tidal_ebb_duration', '年平均落潮历时', 'number', 'h'],
  ['hydrology_geology', 'tidal_design_max_0y', '设计最高潮位0年重现期', 'number', 'm'],
  ['hydrology_geology', 'tidal_design_max_100y', '设计最高潮位100年重现期', 'number', 'm'],
  ['hydrology_geology', 'tidal_design_max_200y', '设计最高潮位200年重现期', 'number', 'm'],
  ['seismic', 'intensity', '设防烈度', 'text', null],
  ['seismic', 'acceleration', '加速度', 'number', 'g'],
  ['seismic', 'group', '分组', 'text', null],
  ['seismic', 'site_category', '场地类别', 'text', null],
  ['utilities', 'utility_streams', '公用工程物流', 'utility_streams', null],
  ['utilities', 'electrical_specs', '电力规格定义', 'electrical_specs', null],
  ['utilities', 'electrical_frequency', '供电频率', 'number', 'Hz'],
  ['utilities', 'electrical_voltage_variation', '电压允许波动', 'number', '%'],
  ['utilities', 'electrical_frequency_variation', '频率允许波动', 'number', '%'],
  ['utilities', 'motor_hv_threshold_kw', '高压电机功率阈值', 'number', 'kW'],
  ['utilities', 'motor_hv_voltage', '高压电机电压', 'number', 'V'],
  ['utilities', 'motor_lv_voltage', '低压电机电压', 'number', 'V'],
  ['utilities', 'motor_small_threshold_kw', '小功率电机阈值', 'number', 'kW'],
  ['utilities', 'motor_small_voltage', '小功率电机电压', 'number', 'V'],
  ['utilities', 'lighting_voltage', '照明电压', 'number', 'V'],
  ['utilities', 'instrument_ac_voltage', '仪表交流电压', 'number', 'V'],
  ['utilities', 'instrument_dc_voltage', '仪表直流电压', 'number', 'V'],
  ['utilities', 'ups_output_voltage', 'UPS/EPS 输出电压', 'number', 'V'],
  ['utilities', 'control_dc_voltage', '控制直流电压', 'number', 'V'],
  ['utilities', 'motor_environment', '电机环境条件', 'text', null],
  ['utilities', 'steam', '蒸汽（原始文本）', 'text', null],
  ['utilities', 'water', '水', 'text', null],
  ['utilities', 'air', '空气', 'text', null],
  ['utilities', 'nitrogen', '氮气', 'text', null],
  ['utilities', 'fuel_gas', '燃料气', 'text', null],
  ['utilities', 'fuel_oil', '燃料油', 'text', null],
  ['utilities', 'hydrogen', '氢气', 'text', null],
  ['utilities', 'chemicals', '化学品', 'text', null],
  ['utilities', 'heat_transfer_oil', '导热油', 'text', null],
  ['utilities', 'condensate', '凝液', 'text', null],
  ['utilities', 'electrical', '电气', 'text', null],
  ['utilities', 'raw_water', '原水', 'text', null],
  ['utilities', 'process_water', '生产给水', 'text', null],
  ['utilities', 'cooling_water', '循环冷却水', 'text', null],
  ['utilities', 'potable_water', '生活给水', 'text', null],
  ['utilities', 'fire_water', '消防给水', 'text', null],
  ['utilities', 'demineralized_water', '除盐水', 'text', null],
  ['utilities', 'deaerated_water', '除氧水', 'text', null],
  ['utilities', 'natural_gas', '天然气', 'text', null],
  ['utilities', 'caustic', '碱液', 'text', null],
  ['utilities', 'mdea', 'MDEA', 'text', null],
  ['utilities', 'instrument_air', '净化压缩空气', 'text', null],
  ['utilities', 'process_fluids', '工艺流体', 'text', null],
  ['utilities', 'general_notes', '公用工程总说明', 'text', null],
  ['utilities', 'electrical_supply_voltage', '供电电源电压', 'number', 'V'],
  ['emission_limits', 'gas', '气体', 'text', null],
  ['emission_limits', 'incineration', '焚烧', 'text', null],
  ['emission_limits', 'dust', '粉尘', 'text', null],
  ['emission_limits', 'wastewater', '废水', 'text', null],
  ['emission_limits', 'noise', '噪声', 'text', null],
  ['emission_limits', 'workplace_air', '工作区空气', 'text', null],
  ['emission_limits', 'solid_waste', '固体废物', 'text', null],
  ['design_criteria', 'design_life', '设计寿命', 'number', 'a'],
  ['design_criteria', 'operation', '操作', 'text', null],
  ['design_criteria', 'transportation', '运输', 'text', null],
  ['design_criteria', 'noise', '噪声', 'number', 'dB'],
  ['design_criteria', 'codes_standards', '标准规范', 'text', null],
  ['design_criteria', 'production_profile', '生产概况', 'text', null],
  ['design_criteria', 'operability', '可操作性要求', 'text', null],
  ['design_criteria', 'maintainability', '可维护性', 'text', null],
  ['design_criteria', 'sparing', '备品备件', 'text', null],
  ['design_criteria', 'instrumentation_control', '仪表控制', 'text', null],
  ['design_criteria', 'telecommunication', '通信', 'text', null],
  ['design_criteria', 'discipline_criteria', '专业设计准则', 'text', null],
  ['design_criteria', 'design_life_detail', '设计寿命明细', 'text', null],
  ['design_criteria', 'annual_hours', '年运行小时基准', 'number', 'h/a'],
  ['design_criteria', 'operation_hours', '设计年运行小时', 'number', 'h/a'],
  ['design_criteria', 'operation_availability', '操作可用率', 'number', '%'],
  ['safety_fire', 'fire_fighting', '消防系统', 'text', null],
  ['safety_fire', 'fire_pump', '消防泵', 'text', null],
  ['safety_fire', 'fire_truck', '消防车', 'text', null],
  ['safety_fire', 'foam', '泡沫', 'text', null],
  ['safety_fire', 'sprinkler', '喷淋', 'text', null],
  ['safety_fire', 'detection', '探测', 'text', null],
  ['safety_fire', 'isolation_valve', '隔离阀', 'text', null],
  ['safety_fire', 'safety_shower', '安全淋浴', 'text', null],
  ['safety_fire', 'fire_proofing', '防火', 'text', null],
  ['safety_fire', 'pressure_relieving', '泄压排放', 'text', null],
  ['safety_fire', 'anti_seep', '防渗', 'text', null],
  ['safety_fire', 'greening', '绿化', 'text', null],
  ['flare', 'back_pressure', '背压', 'number', 'kPa'],
  ['flare', 'radiation', '辐射', 'number', 'kW/m2'],
  ['flare', 'allowable_radiation_personnel', '人员允许辐射', 'number', 'kW/m2'],
  ['flare', 'allowable_radiation_emergency', '紧急允许辐射', 'number', 'kW/m2'],
  ['flare', 'allowable_radiation_property_line', '厂界允许辐射', 'number', 'kW/m2'],
  ['flare', 'net_heating_value', '净热值 HVn', 'number', 'MJ/Nm3'],
  ['flare', 'lel', '爆炸下限 LEL', 'number', '%v/v'],
  ['flare', 'specific_heat_ratio', '比热比 k', 'number', null],
  ['flare', 'fraction_radiated', '辐射分率 F', 'number', null],
  ['flare', 'transmissivity', '大气透射率 τ', 'number', null],
  ['flare', 'tip_mach', '火炬头马赫数', 'number', null],
  ['flare', 'tip_pressure', '火炬头压力', 'number', 'kPa(abs)'],
  ['flare', 'flare_height', '火炬高度', 'number', 'm'],
  ['flare', 'flare_tip_diameter', '火炬头直径', 'number', 'm'],
  ['flare', 'flare_flow', '最大泄放气量', 'number', 'Sm3/h'],
  ['flare', 'flare_mw', '泄放气分子量', 'number', 'kg/kmol'],
  ['flare', 'flare_temp', '泄放气温度', 'number', 'degC'],
  ['flare', 'header_inner_diameter', '总管内径', 'number', 'mm'],
  ['flare', 'pipe_roughness', '管道粗糙度', 'number', 'mm'],
  ['flare', 'header_length', '总管长度', 'number', 'm'],
  ['flare', 'vessel_diameter', 'KOD 直径', 'number', 'm'],
  ['flare', 'vessel_length', 'KOD 长度', 'number', 'm'],
  ['flare', 'droplet_diameter', '液滴直径', 'number', 'micron'],
  ['flare', 'liquid_holdup', '液体停留时间', 'number', 'min'],
  ['flare', 'slops_volume', '污油体积', 'number', 'm3'],
  ['flare', 'drag_coefficient', '液滴拖曳系数', 'number', null],
  ['interface_conditions', 'inlet', '进界区条件表', 'text', null],
  ['interface_conditions', 'outlet', '出界区条件表', 'text', null],
];

/**
 * **US 显示变换**（后端 `app/services/unit_conversion.py::US_DISPLAY` 的镜像）。
 *
 * ⚠️ **为什么 mock 也要抄一份因子** —— 真实通道里因子由**后端下发**
 * ⇒ ⇒ ⇒ mock 通道扮演后端 ⇒ ⇒ ⇒ 就得**扮演到位** ⇒ ⇒ ⇒ 否则 mock 通道
 * **测不出**「换算因子没到前端」这类缺陷。
 *
 * ⚠️ **这 8 个字段** = 后端 `US_DISPLAY` 的 8 个键 ⇒ ⇒ ⇒ 少一个 ⇒ ⇒ ⇒
 * mock 通道与真通道**行为不同** ⇒ ⇒ ⇒ 而漂移守卫（W-10）只比**字段路径
 * 与单位**⇒ ⇒ ⇒ **因子本身**靠这条注释 + 人眼。
 */
const US_DISPLAY: Record<string, { factor: number; offset: number; display_unit: string }> = {
  'meteorology.temperature': { factor: 9 / 5, offset: 32, display_unit: 'degF' },
  'meteorology.pressure': { factor: 1 / 6.894757293168361, offset: 0, display_unit: 'psi' },
  'flare.back_pressure': { factor: 1 / 6.894757293168361, offset: 0, display_unit: 'psi' },
  'meteorology.wind': { factor: 1 / 0.3048, offset: 0, display_unit: 'ft/s' },
  'meteorology.altitude': { factor: 1 / 0.3048, offset: 0, display_unit: 'ft' },
  'meteorology.rainfall': { factor: 1 / 25.4, offset: 0, display_unit: 'in/a' },
  'meteorology.snowfall': { factor: 1 / 25.4, offset: 0, display_unit: 'in/a' },
  'meteorology.evaporation': { factor: 1 / 25.4, offset: 0, display_unit: 'in/a' },
};

/** BEDD 的 uiSchema 响应（契约 `UiSchemaResponse`）。 */
export const seedBeddUiSchema = {
  schema_version: '1.0.0',
  resource: 'bedd',
  fields: BEDD_UI_FIELDS.map(
    ([group, key, label, kind, unit], i): UiSchemaField => {
      const widget: UiSchemaField['widget'] =
        kind === 'number'
          ? 'NumberInput'
          : kind === 'utility_streams'
            ? 'UtilityStreams'
            : kind === 'electrical_specs'
              ? 'ElectricalSpecs'
              : 'Input';
      const visible = !(group === 'utilities' && BEDD_LEGACY_UTILITY_FIELDS.has(key));
      return {
        path: `${group}.${key}`,
        label,
        widget,
        order: (i % 20) * 10 + 10,
        unit: unit,
        unit_display: US_DISPLAY[`${group}.${key}`] ?? null,
        visible,
      };
    },
  ),
};

/**
 * **项目模板**（P10-K · W-3）—— `GET /api/v1/project-templates` 的 mock 数据。
 *
 * ⚠️ **形状照抄契约 `ProjectTemplateSummary`** ⇒ ⇒ ⇒ **不含**
 * `default_config_json`（完整 7 段配置 ⇒ ⇒ ⇒ 那是「应用模板」时才读的）。
 *
 * ⚠️ **两条模板**（对应后端 seed 的两条：签署矩阵型 / 审批深度型）
 * ⇒ ⇒ ⇒ 呼应后端「`record_approval` ↔ `signature_matrix` **互斥**」
 * ⇒ ⇒ ⇒ ⇒ 一条模板**填不满 7 段** ⇒ ⇒ ⇒ ⇒ 集合层面才全覆盖。
 */
export const seedProjectTemplates = [
  {
    template_id: '00000000-0000-0000-0000-00000000c001',
    name: '乙烯项目模板（签署矩阵型）',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'PUBLISHED',
    default_pipe_class_ids: [],
    checklist_item_count: 3,
    // ⚠️ 模板的**默认**单位制（P10-K · TODO-210 · D1）⇒ ⇒ ⇒ 模板 A = SI
    unit_system: 'SI',
  },
  {
    template_id: '00000000-0000-0000-0000-00000000c002',
    name: '通用项目模板（审批深度型）',
    industry: 'CHEMICAL',
    version: '1.0.0',
    status: 'PUBLISHED',
    default_pipe_class_ids: [],
    checklist_item_count: 2,
    // ⚠️ 模板 B = **US**（**故意**）⇒ ⇒ ⇒ 用来验 D1 的两条路径
    //   ⇒ ⇒ ⇒ —— ① 用户没动 ⇒ ⇒ ⇒ 生效（写成 US）
    //   ⇒ ⇒ ⇒ —— ② 用户选过 ⇒ ⇒ ⇒ **不覆盖**（以用户的为准）
    unit_system: 'US',
  },
];
