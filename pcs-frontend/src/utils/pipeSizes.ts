/**
 * 管道公称直径 / 标准壁厚 / 内径推导。
 *
 * - 管径可选集：优先按所选管道等级 `dn_series_json` 范围筛选标准工程 DN 系列；
 *   无 DN 范围时才取 `sch_series_json` 的 DN 键（稀疏壁厚表不代表 DN 白名单）；
 *   没有管道等级时直接使用标准工程 DN 系列。
 * - 内径：外径 − 2 × 壁厚；壁厚优先取等级表 Sch/显式 mm 值，
 *   缺失或无法识别时回退标准管（STD）壁厚。
 *
 * 外径与 Sch 壁厚表来源：ASME B36.10M / B36.19（经 `fluids.piping` 标准表）。
 */

export interface PipeClassSizingInfo {
  sch_series_json?: Record<string, string> | null;
  dn_series_json?: { min?: number | null; max?: number | null } | null;
}

/** 标准工程 DN 系列（NPS 1/2 ~ 48 对应 DN15 ~ DN1200）。 */
export const PIPE_OD_MM: Record<number, number> = {
  15: 21.3,
  20: 26.7,
  25: 33.4,
  32: 42.2,
  40: 48.3,
  50: 60.3,
  65: 73,
  80: 88.9,
  100: 114.3,
  125: 141.3,
  150: 168.3,
  200: 219.1,
  250: 273,
  300: 323.8,
  350: 355.6,
  400: 406.4,
  450: 457,
  500: 508,
  550: 559,
  600: 610,
  650: 660,
  700: 711,
  750: 762,
  800: 813,
  850: 864,
  900: 914,
  950: 965,
  1000: 1016,
  1050: 1067,
  1100: 1118,
  1150: 1168,
  1200: 1219,
};

/** 标准工程 DN 列表（升序）。 */
export const STANDARD_DN_LIST: number[] = Object.keys(PIPE_OD_MM)
  .map(Number)
  .sort((a, b) => a - b);

const PIPE_WALL_BY_SCHEDULE: Record<string, Record<number, number>> = {
  SCH5: { 15: 1.65, 20: 1.65, 25: 1.65, 32: 1.65, 40: 1.65, 50: 1.65, 65: 2.11, 80: 2.11, 100: 2.11, 125: 2.77, 150: 2.77, 200: 2.77, 250: 3.4, 300: 3.96, 350: 3.96, 400: 4.19, 450: 4.19, 500: 4.78, 550: 4.78, 600: 5.54, 750: 6.35 },
  SCH10: { 15: 2.11, 20: 2.11, 25: 2.77, 32: 2.77, 40: 2.77, 50: 2.77, 65: 3.05, 80: 3.05, 100: 3.05, 125: 3.4, 150: 3.4, 200: 3.76, 250: 4.19, 300: 4.57, 350: 6.35, 400: 6.35, 450: 6.35, 500: 6.35, 550: 6.35, 600: 6.35, 650: 7.92, 700: 7.92, 750: 7.92, 800: 7.92, 850: 7.92, 900: 7.92 },
  SCH20: { 200: 6.35, 250: 6.35, 300: 6.35, 350: 7.92, 400: 7.92, 450: 7.92, 500: 9.53, 550: 9.53, 600: 9.53, 650: 12.7, 700: 12.7, 750: 12.7, 800: 12.7, 850: 12.7, 900: 12.7 },
  SCH30: { 15: 2.41, 20: 2.41, 25: 2.9, 32: 2.97, 40: 3.18, 50: 3.18, 65: 4.78, 80: 4.78, 100: 4.78, 200: 7.04, 250: 7.8, 300: 8.38, 350: 9.53, 400: 9.53, 450: 11.13, 500: 12.7, 550: 12.7, 600: 14.27, 700: 15.88, 750: 15.88, 800: 15.88, 850: 15.88, 900: 15.88 },
  SCH40: { 15: 2.77, 20: 2.87, 25: 3.38, 32: 3.56, 40: 3.68, 50: 3.91, 65: 5.16, 80: 5.49, 100: 6.02, 125: 6.55, 150: 7.11, 200: 8.18, 250: 9.27, 300: 10.31, 350: 11.13, 400: 12.7, 450: 14.27, 500: 15.09, 600: 17.48, 800: 17.48, 850: 17.48, 900: 19.05 },
  SCH60: { 200: 10.31, 250: 12.7, 300: 14.27, 350: 15.09, 400: 16.66, 450: 19.05, 500: 20.62, 550: 22.23, 600: 24.61 },
  SCH80: { 15: 3.73, 20: 3.91, 25: 4.55, 32: 4.85, 40: 5.08, 50: 5.54, 65: 7.01, 80: 7.62, 100: 8.56, 125: 9.53, 150: 10.97, 200: 12.7, 250: 15.09, 300: 17.48, 350: 19.05, 400: 21.44, 450: 23.83, 500: 26.19, 550: 28.58, 600: 30.96 },
  SCH100: { 200: 15.09, 250: 18.26, 300: 21.44, 350: 23.83, 400: 26.19, 450: 29.36, 500: 32.54, 550: 34.93, 600: 38.89 },
  SCH120: { 100: 11.13, 125: 12.7, 150: 14.27, 200: 18.26, 250: 21.44, 300: 25.4, 350: 27.79, 400: 30.96, 450: 34.93, 500: 38.1, 550: 41.28, 600: 46.02 },
  SCH140: { 200: 20.62, 250: 25.4, 300: 28.58, 350: 31.75, 400: 36.53, 450: 39.67, 500: 44.45, 550: 47.63, 600: 52.37 },
  SCH160: { 15: 4.78, 20: 5.56, 25: 6.35, 32: 6.35, 40: 7.14, 50: 8.74, 65: 9.53, 80: 11.13, 100: 13.49, 125: 15.88, 150: 18.26, 200: 23.01, 250: 28.58, 300: 33.32, 350: 35.71, 400: 40.49, 450: 45.24, 500: 50.01, 550: 53.98, 600: 59.54 },
  STD: { 15: 2.77, 20: 2.87, 25: 3.38, 32: 3.56, 40: 3.68, 50: 3.91, 65: 5.16, 80: 5.49, 100: 6.02, 125: 6.55, 150: 7.11, 200: 8.18, 250: 9.27, 300: 9.53, 350: 9.53, 400: 9.53, 450: 9.53, 500: 9.53, 550: 9.53, 600: 9.53, 650: 9.53, 700: 9.53, 750: 9.53, 800: 9.53, 850: 9.53, 900: 9.53, 950: 9.53, 1000: 9.53, 1050: 9.53, 1100: 9.53, 1150: 9.53, 1200: 9.53 },
  XS: { 15: 3.73, 20: 3.91, 25: 4.55, 32: 4.85, 40: 5.08, 50: 5.54, 65: 7.01, 80: 7.62, 100: 8.56, 125: 9.53, 150: 10.97, 200: 12.7, 250: 12.7, 300: 12.7, 350: 12.7, 400: 12.7, 450: 12.7, 500: 12.7, 550: 12.7, 600: 12.7, 650: 12.7, 700: 12.7, 750: 12.7, 800: 12.7, 850: 12.7, 900: 12.7, 950: 12.7, 1000: 12.7, 1050: 12.7, 1100: 12.7, 1150: 12.7, 1200: 12.7 },
  XXS: { 15: 7.47, 20: 7.82, 25: 9.09, 32: 9.7, 40: 10.15, 50: 11.07, 65: 14.02, 80: 15.24, 100: 17.12, 125: 19.05, 150: 21.95, 200: 22.23, 250: 25.4, 300: 25.4 },
};

export interface PipeSizeResolution {
  dn: number;
  odMm: number | null;
  wallThicknessMm: number | null;
  innerDiameterMm: number | null;
  scheduleLabel: string | null;
  wallSource: 'pipe_class' | 'standard' | 'explicit_mm';
}

function round2(v: number): number {
  return Math.round(v * 100) / 100;
}

function normalizeSchedule(raw: string): string | null {
  const s = raw.trim().toUpperCase().replace(/\s+/g, '');
  if (s === 'STD' || s === 'XS' || s === 'XXS') return s;
  if (s === 'SCH') return null;
  const m = /^SCH\.?(\d+)(S)?$/.exec(s);
  if (!m) return null;
  // B36.19 的 10S/40S/80S 在常用小中口径与 B36.10 同壁厚
  return `SCH${m[1]}`;
}

function parseExplicitThicknessMm(raw: string): number | null {
  const m = /^(\d+(?:\.\d+)?)\s*(?:MM)?$/i.exec(raw.trim());
  if (!m) return null;
  const v = Number(m[1]);
  return Number.isFinite(v) && v > 0 ? v : null;
}

/** 管道等级允许的 DN 列表；无等级（或等级无 DN 信息）时回退标准工程 DN 系列。 */
export function allowedDnsForPipeClass(cls?: PipeClassSizingInfo | null): number[] {
  if (!cls) return [...STANDARD_DN_LIST];
  // dn_series_json 是等级的管径适用范围，优先按标准 DN 系列展开。
  // ⚠️ sch_series_json 可能只是稀疏的壁厚表（例如占位等级只写了 DN15/DN600
  // 两条，不代表等级只允许这两个管径）⇒ 不能拿它当 DN 白名单。
  const min = cls.dn_series_json?.min;
  const max = cls.dn_series_json?.max;
  if (min != null || max != null) {
    const filtered = STANDARD_DN_LIST.filter(
      (dn) => (min == null || dn >= min) && (max == null || dn <= max),
    );
    if (filtered.length > 0) return filtered;
  }

  const fromSch = Object.keys(cls.sch_series_json ?? {})
    .map(Number)
    .filter((n) => Number.isFinite(n) && n > 0)
    .sort((a, b) => a - b);
  if (fromSch.length > 0) return Array.from(new Set(fromSch));
  return [...STANDARD_DN_LIST];
}

/** 在当前允许 DN 列表中保留已有选择；不允许时取最接近值（平局取小）。 */
export function pickDnForClass(
  current: number | null | undefined,
  allowed: number[],
): number {
  if (allowed.length === 0) return current ?? STANDARD_DN_LIST[0];
  if (current != null && allowed.includes(current)) return current;
  if (current == null) return allowed[0];
  return allowed.reduce((best, dn) =>
    Math.abs(dn - current) < Math.abs(best - current) ? dn : best,
  );
}

/**
 * 解析指定 DN + 壁厚系列的内径。
 *
 * 壁厚优先：等级表显式 mm 值 → 等级表 Sch → 标准 STD 回退。
 * `scheduleLabel` 记录实际采用的系列/显式壁厚，供界面提示。
 */
export function resolvePipeSize(dn: number, schedule?: string | null): PipeSizeResolution {
  const odMm = PIPE_OD_MM[dn] ?? null;
  const raw = schedule?.trim() ?? '';

  const explicit = raw ? parseExplicitThicknessMm(raw) : null;
  if (explicit != null) {
    const usable = odMm != null && explicit < odMm / 2;
    return {
      dn,
      odMm,
      wallThicknessMm: usable ? explicit : null,
      innerDiameterMm: usable && odMm != null ? round2(odMm - 2 * explicit) : null,
      scheduleLabel: raw,
      wallSource: 'explicit_mm',
    };
  }

  const normalized = raw ? normalizeSchedule(raw) : null;
  const tableWall =
    (normalized ? PIPE_WALL_BY_SCHEDULE[normalized]?.[dn] : undefined) ??
    PIPE_WALL_BY_SCHEDULE.STD[dn] ??
    null;
  const usedStandard = !normalized || PIPE_WALL_BY_SCHEDULE[normalized]?.[dn] == null;
  return {
    dn,
    odMm,
    wallThicknessMm: tableWall,
    innerDiameterMm:
      odMm != null && tableWall != null && tableWall < odMm / 2
        ? round2(odMm - 2 * tableWall)
        : null,
    scheduleLabel: usedStandard ? 'STD' : normalized,
    wallSource: usedStandard ? 'standard' : 'pipe_class',
  };
}
