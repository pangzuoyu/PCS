/** 管件默认 K 值（与后端 data/fittings_k_default.json 对齐；Crane TP-410）。 */
export type FittingKind =
  | 'elbow_90'
  | 'elbow_45'
  | 'tee_branch'
  | 'tee_through'
  | 'valve_gate'
  | 'valve_ball'
  | 'valve_check'
  | 'valve_globe'
  | 'valve_butterfly'
  | 'strainer'
  | 'reducer'
  | 'expander'
  | 'entrance'
  | 'exit';

export interface FittingRow {
  type: FittingKind;
  quantity: number;
  /** 管件规格 / DN（备注展示用，K 缺省按 type 查表） */
  size?: string;
  /** 可选显式 K；缺省按 type 查表 */
  K?: number;
}

export const FITTING_OPTIONS: { value: FittingKind; label: string; k: number }[] = [
  { value: 'elbow_90', label: '90° 弯头', k: 0.9 },
  { value: 'elbow_45', label: '45° 弯头', k: 0.4 },
  { value: 'tee_branch', label: '三通（支路）', k: 1.0 },
  { value: 'tee_through', label: '三通（直通）', k: 0.2 },
  { value: 'valve_gate', label: '闸阀', k: 0.15 },
  { value: 'valve_ball', label: '球阀', k: 0.05 },
  { value: 'valve_check', label: '止回阀', k: 2.5 },
  { value: 'valve_globe', label: '截止阀', k: 10.0 },
  { value: 'valve_butterfly', label: '蝶阀', k: 0.3 },
  { value: 'strainer', label: '过滤器', k: 2.0 },
  { value: 'reducer', label: '异径管（缩小）', k: 0.5 },
  { value: 'expander', label: '异径管（扩大）', k: 0.6 },
  { value: 'entrance', label: '入口', k: 0.5 },
  { value: 'exit', label: '出口', k: 1.0 },
];

const K_BY_TYPE: Record<FittingKind, number> = Object.fromEntries(
  FITTING_OPTIONS.map((o) => [o.value, o.k]),
) as Record<FittingKind, number>;

export function fittingK(row: FittingRow): number {
  return row.K ?? K_BY_TYPE[row.type] ?? 0;
}

export function fittingsKSum(rows: FittingRow[] | undefined): number {
  return (rows ?? []).reduce((sum, r) => sum + fittingK(r) * Math.max(0, r.quantity), 0);
}

/** 当量长度 L_eq = K_total · D / f（m）。f 缺省按湍流 0.02 估算。 */
export function fittingEquivalentLengthM(
  rows: FittingRow[] | undefined,
  diameterM: number,
  frictionFactor = 0.02,
): number {
  if (diameterM <= 0 || frictionFactor <= 0) return 0;
  return (fittingsKSum(rows) * diameterM) / frictionFactor;
}

/** 页面管件行 → 后端 Fitting 请求（去掉未填写的显式 K）。 */
export function toApiFittings(rows: FittingRow[] | undefined) {
  return (rows ?? [])
    .filter((r) => r.quantity > 0)
    .map((r) => ({
      type: r.type,
      quantity: r.quantity,
      ...(r.K !== undefined && !Number.isNaN(r.K) ? { K: r.K } : {}),
    }));
}
