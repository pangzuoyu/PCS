/**
 * 系数表页面模型 ↔ `ConfigVersion.content_json` 映射。
 *
 * `content_json` 只保存 `{ rows: CoefficientRow[] }`，让配置资产
 * 版本历史 / 审批 / 对比与系数表编辑共用同一条链路。
 */
import type { CoefficientRow } from './CoefficientTableEditorPage';

type JsonRecord = Record<string, unknown>;

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function asString(value: unknown, fallback = ''): string {
  return typeof value === 'string' ? value : fallback;
}

function asNumber(value: unknown): number {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  const parsed = typeof value === 'string' ? Number(value) : NaN;
  return Number.isFinite(parsed) ? parsed : 0;
}

/** 页面行 → 待落库内容。 */
export function rowsToContent(rows: CoefficientRow[]): Record<string, unknown> {
  return {
    rows: rows.map((r) => ({
      row_id: r.row_id,
      condition: r.condition,
      factor_a: r.factor_a,
      factor_b: r.factor_b,
      source: r.source,
    })),
  };
}

/** 待落库内容 → 页面行（缺字段回退到默认值）。 */
export function contentToRows(content: unknown): CoefficientRow[] {
  const rowsRaw = isRecord(content) ? content['rows'] : [];
  if (!Array.isArray(rowsRaw)) return [];
  return rowsRaw.filter(isRecord).map((r, i) => ({
    row_id: asString(r['row_id'], `r${i + 1}`),
    condition: asString(r['condition']),
    factor_a: asNumber(r['factor_a']),
    factor_b: asNumber(r['factor_b']),
    source: asString(r['source']),
  }));
}
