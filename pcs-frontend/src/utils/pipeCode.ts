/**
 * 管道编号辅助：管径段按项目单位制格式化 + 段类型语义。
 *
 * 与后端 `app/services/pipe_size_format.py` 保持同一 DN↔NPS 映射：
 * - SI：`DN100`
 * - US：`4"`（ASME B36.10 NPS）
 */
import type { PipeCodeFormatSegment } from '../api/pipeCodes';

export const DN_TO_NPS: Record<number, string> = {
  6: '1/8',
  8: '1/4',
  10: '3/8',
  15: '1/2',
  20: '3/4',
  25: '1',
  32: '1 1/4',
  40: '1 1/2',
  50: '2',
  65: '2 1/2',
  80: '3',
  90: '3 1/2',
  100: '4',
  125: '5',
  150: '6',
  200: '8',
  250: '10',
  300: '12',
  350: '14',
  400: '16',
  450: '18',
  500: '20',
  550: '22',
  600: '24',
  650: '26',
  700: '28',
  750: '30',
  800: '32',
  850: '34',
  900: '36',
  950: '38',
  1000: '40',
  1050: '42',
  1100: '44',
  1150: '46',
  1200: '48',
};

export function formatPipeSize(dnMm: number, unitSystem?: string | null): string {
  const dn = Number.isFinite(dnMm) && dnMm > 0 ? dnMm : 50;
  if ((unitSystem ?? 'SI').toUpperCase() === 'US') {
    const exact = DN_TO_NPS[Math.round(dn)];
    if (exact) return `${exact}"`;
    const nearest = Object.keys(DN_TO_NPS)
      .map(Number)
      .reduce((a, b) => (Math.abs(b - dn) < Math.abs(a - dn) ? b : a));
    return `${DN_TO_NPS[nearest]}"`;
  }
  return `DN${Math.round(dn)}`;
}

export function pipeCodeSegmentKey(seg: PipeCodeFormatSegment): string {
  return String(seg.key ?? '');
}

export function isPipeSizeSegment(seg: PipeCodeFormatSegment): boolean {
  return (
    seg.type === 'free_text' &&
    ['pipe_size', 'pipe_size_mm', 'diameter', 'dn', 'size'].includes(
      pipeCodeSegmentKey(seg).toLowerCase(),
    )
  );
}

export function isMaterialSegment(seg: PipeCodeFormatSegment): boolean {
  return ['material', 'material_code', 'material_class'].includes(
    pipeCodeSegmentKey(seg).toLowerCase(),
  );
}

export function isPipeClassSegment(seg: PipeCodeFormatSegment): boolean {
  return ['unit_class', 'pipe_class', 'class', 'grade', 'pipe_grade'].includes(
    pipeCodeSegmentKey(seg).toLowerCase(),
  );
}
