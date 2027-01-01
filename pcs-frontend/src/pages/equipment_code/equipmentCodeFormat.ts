/**
 * 设备编号格式定义 —— 归一化、EQP-V01..V08 校验、示例预览、编号匹配。
 *
 * 规则口径对齐后端 `app/services/equipment_code_validator.py`。
 */
import type {
  EquipmentCodeFormatDefinition,
  EquipmentCodeFormatSegment,
  EquipmentCodeSegmentType,
  RawEquipmentCodeFormatDefinition,
} from '../../api/equipmentCodes';

export const SEGMENT_TYPES: EquipmentCodeSegmentType[] = [
  'enum',
  'free_text',
  'constant',
  'delimiter',
];

export const SEGMENT_TYPE_LABEL: Record<EquipmentCodeSegmentType, string> = {
  enum: '枚举',
  free_text: '自由文本',
  constant: '常量',
  delimiter: '分隔符',
};

export type EquipmentCodeFormatIssue = {
  rule: string;
  severity: 'ERROR' | 'WARN';
  message: string;
};

export type EquipmentCodeCheckResult = {
  valid: boolean;
  errors: string[];
  segments: Record<string, string>;
};

const TYPE_SET = new Set<string>(SEGMENT_TYPES);

function isSegmentType(value: unknown): value is EquipmentCodeSegmentType {
  return typeof value === 'string' && TYPE_SET.has(value);
}

function normalizeSegment(
  raw: Partial<EquipmentCodeFormatSegment>,
  idx: number,
): EquipmentCodeFormatSegment {
  const type = isSegmentType(raw.type) ? raw.type : 'free_text';
  const length = Number(raw.length);
  return {
    key: typeof raw.key === 'string' ? raw.key : '',
    type,
    position: idx + 1,
    length: Number.isFinite(length) && length > 0 ? Math.floor(length) : 1,
    values: Array.isArray(raw.values) ? raw.values.map((v) => String(v)) : undefined,
    value: typeof raw.value === 'string' ? raw.value : undefined,
    required: typeof raw.required === 'boolean' ? raw.required : true,
    regex: typeof raw.regex === 'string' ? raw.regex : undefined,
    separator: typeof raw.separator === 'string' ? raw.separator : undefined,
  };
}

/** 把后端 JSON 归一化成编辑器状态。 */
export function normalizeEquipmentFormat(
  raw: RawEquipmentCodeFormatDefinition | null | undefined,
): EquipmentCodeFormatDefinition {
  const rawSegments = Array.isArray(raw?.segments) ? raw.segments : [];
  const ordered = rawSegments
    .map((segment, idx) => ({
      segment: segment as Partial<EquipmentCodeFormatSegment>,
      order: Number.isFinite(Number(segment?.position))
        ? Number(segment?.position)
        : idx + 1,
      idx,
    }))
    .sort((a, b) => a.order - b.order || a.idx - b.idx)
    .map((item) => item.segment);
  return {
    separator: typeof raw?.separator === 'string' ? raw.separator : '',
    segments: ordered.map(normalizeSegment),
  };
}

/** 新建模板时的默认格式（对齐客户提供的设备编号规格 T1001A）。 */
export function defaultEquipmentFormat(): EquipmentCodeFormatDefinition {
  return {
    separator: '',
    segments: [
      {
        key: 'equipment_class',
        type: 'enum',
        position: 1,
        length: 1,
        values: ['R', 'V', 'T', 'A', 'P', 'C', 'E', 'F', 'S', 'M', 'X'],
        required: true,
      },
      {
        key: 'unit_class',
        type: 'enum',
        position: 2,
        length: 1,
        values: ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'],
        required: true,
      },
      {
        key: 'unit_serial',
        type: 'free_text',
        position: 3,
        length: 1,
        regex: '[0-9]',
        required: true,
      },
      {
        key: 'serial_no',
        type: 'free_text',
        position: 4,
        length: 2,
        regex: '(?:0[1-9]|[1-9][0-9])',
        required: true,
      },
      {
        key: 'same_equipment_no',
        type: 'enum',
        position: 5,
        length: 1,
        values: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split(''),
        required: false,
      },
    ],
  };
}

export function newEquipmentSegment(
  existing: EquipmentCodeFormatSegment[],
): EquipmentCodeFormatSegment {
  const used = new Set(existing.map((s) => s.key));
  let n = existing.length + 1;
  let key = `seg${n}`;
  while (used.has(key)) {
    n += 1;
    key = `seg${n}`;
  }
  return {
    key,
    type: 'free_text',
    position: existing.length + 1,
    length: 1,
    required: true,
  };
}

function isRequired(seg: EquipmentCodeFormatSegment): boolean {
  return seg.required !== false;
}

/** 按 EQP-V01..V08 校验模板格式定义。 */
export function validateEquipmentFormat(
  fmt: EquipmentCodeFormatDefinition,
): EquipmentCodeFormatIssue[] {
  const issues: EquipmentCodeFormatIssue[] = [];
  const segments = fmt.segments;
  if (segments.length === 0) {
    issues.push({
      rule: 'EQP-V01',
      severity: 'ERROR',
      message: '模板至少需要一个分段',
    });
  }

  const keys = segments.map((s) => s.key.trim());
  if (keys.some((k) => !k)) {
    issues.push({
      rule: 'EQP-V02',
      severity: 'ERROR',
      message: '分段 key 不能为空',
    });
  }
  const nonEmpty = keys.filter(Boolean);
  const dups = Array.from(new Set(nonEmpty.filter((k) => nonEmpty.filter((x) => x === k).length > 1)));
  if (dups.length > 0) {
    issues.push({
      rule: 'EQP-V02',
      severity: 'ERROR',
      message: `分段 key 重复 ${JSON.stringify(dups)}`,
    });
  }

  let total = 0;
  let seenOptional = false;
  segments.forEach((seg, idx) => {
    const key = seg.key.trim() || `seg${idx + 1}`;
    if (!TYPE_SET.has(seg.type)) {
      issues.push({
        rule: 'EQP-V03',
        severity: 'ERROR',
        message: `分段 ${key} 类型 ${seg.type} 不受支持（支持 enum / free_text / constant / delimiter）`,
      });
    }
    const length = Number(seg.length);
    if (seg.type === 'delimiter') {
      const sep = seg.separator ?? fmt.separator;
      if (!sep) {
        issues.push({
          rule: 'EQP-V04',
          severity: 'ERROR',
          message: `分隔符段 ${key} 缺少 separator`,
        });
      }
      total += sep.length;
      return;
    }
    if (!Number.isFinite(length) || length <= 0) {
      issues.push({
        rule: 'EQP-V04',
        severity: 'ERROR',
        message: `分段 ${key} 长度必须为正整数`,
      });
    }
    total += Math.max(0, Number.isFinite(length) ? length : 0);
    if (seg.type === 'enum') {
      const values = (seg.values ?? []).map((v) => v.trim()).filter(Boolean);
      if (values.length === 0) {
        issues.push({
          rule: 'EQP-V05',
          severity: 'ERROR',
          message: `枚举段 ${key} values 不能为空`,
        });
      }
    } else if (seg.type === 'free_text' && seg.regex) {
      try {
        new RegExp(seg.regex);
      } catch (err) {
        issues.push({
          rule: 'EQP-V06',
          severity: 'ERROR',
          message: `分段 ${key} 正则无效：${err instanceof Error ? err.message : String(err)}`,
        });
      }
    }
    if (!isRequired(seg)) {
      seenOptional = true;
    } else if (seenOptional) {
      issues.push({
        rule: 'EQP-V07',
        severity: 'ERROR',
        message: `必填段 ${key} 不能位于可选段之后`,
      });
    }
  });

  if (total > 50) {
    issues.push({
      rule: 'EQP-V08',
      severity: 'ERROR',
      message: `格式总长度 ${total} > 50`,
    });
  }
  return issues;
}

function sortedSegments(fmt: EquipmentCodeFormatDefinition): EquipmentCodeFormatSegment[] {
  return [...fmt.segments].sort(
    (a, b) => (a.position ?? 0) - (b.position ?? 0),
  );
}

function sampleForSegment(seg: EquipmentCodeFormatSegment): string {
  if (seg.type === 'enum') {
    return (seg.values ?? []).map((v) => v.trim()).find(Boolean) ?? '';
  }
  if (seg.type === 'constant') return seg.value ?? '';
  if (seg.type === 'delimiter') return seg.separator ?? '';
  const regex = seg.regex ?? '';
  if (regex.includes('0[1-9]')) return '01';
  if (regex.includes('[0-9]') || regex.includes('\\d')) {
    const width = Math.max(1, Number(seg.length) || 1);
    return '0'.repeat(width);
  }
  const width = Math.max(1, Number(seg.length) || 1);
  return 'A'.repeat(width);
}

/** 生成示例设备编号（不落库、不取号）。 */
export function previewEquipmentCode(
  fmt: EquipmentCodeFormatDefinition,
): string {
  const segments = sortedSegments(fmt);
  let out = '';
  segments.forEach((seg, idx) => {
    const piece = sampleForSegment(seg);
    out += piece;
    if (seg.type === 'delimiter') return;
    if (fmt.separator && idx < segments.length - 1) {
      const next = segments[idx + 1];
      if (next.type !== 'delimiter') out += fmt.separator;
    }
  });
  return out;
}

function fullMatch(pattern: string, value: string): boolean {
  try {
    return new RegExp(`^(?:${pattern})$`).test(value);
  } catch {
    return false;
  }
}

/** 按模板校验设备编号（与后端 validate_code 同口径）。 */
export function validateEquipmentCode(
  fmt: EquipmentCodeFormatDefinition,
  code: string,
): EquipmentCodeCheckResult {
  const raw = (code ?? '').trim();
  if (!raw) {
    return { valid: false, errors: ['设备编号不能为空'], segments: {} };
  }
  const fmtErrors = validateEquipmentFormat(fmt)
    .filter((i) => i.severity === 'ERROR')
    .map((i) => i.message);
  if (fmtErrors.length > 0) {
    return { valid: false, errors: fmtErrors, segments: {} };
  }

  const errors: string[] = [];
  const parsed: Record<string, string> = {};
  const segments = sortedSegments(fmt);
  let pos = 0;
  for (let idx = 0; idx < segments.length; idx += 1) {
    const seg = segments[idx];
    const key = seg.key || `seg${idx + 1}`;
    if (seg.type === 'delimiter') {
      const expected = seg.separator ?? fmt.separator;
      if (expected) {
        if (raw.slice(pos, pos + expected.length) !== expected) {
          errors.push(`第 ${idx + 1} 段分隔符应为 '${expected}'`);
          break;
        }
        pos += expected.length;
      }
      continue;
    }
    const length = Number(seg.length) || 1;
    const chunk = raw.slice(pos, pos + length);
    if (chunk.length < length) {
      if (isRequired(seg)) {
        errors.push(`段 ${key} 需要 ${length} 位，实际不足`);
        break;
      }
      continue;
    }
    pos += length;
    if (seg.type === 'enum') {
      const values = (seg.values ?? []).map(String);
      if (!values.includes(chunk)) {
        errors.push(`段 ${key} 值 '${chunk}' 不在允许值 ${JSON.stringify(values)}`);
      }
    } else if (seg.type === 'constant') {
      const expected = seg.value ?? '';
      if (chunk !== expected) {
        errors.push(`段 ${key} 应为常量 '${expected}'，实际 '${chunk}'`);
      }
    } else if (seg.type === 'free_text' && seg.regex) {
      if (!fullMatch(seg.regex, chunk)) {
        errors.push(`段 ${key} 值 '${chunk}' 不匹配规则 '${seg.regex}'`);
      }
    }
    parsed[key] = chunk;
    if (fmt.separator && idx < segments.length - 1 && segments[idx + 1].type !== 'delimiter') {
      if (raw.slice(pos, pos + fmt.separator.length) !== fmt.separator) {
        errors.push(`段 ${key} 后缺少分隔符 '${fmt.separator}'`);
        break;
      }
      pos += fmt.separator.length;
    }
  }
  if (pos < raw.length && errors.length === 0) {
    errors.push(`设备编号存在多余字符 '${raw.slice(pos)}'`);
  }
  if (errors.length === 0) {
    for (const seg of segments) {
      if (seg.type === 'delimiter') continue;
      if (isRequired(seg) && seg.key && !(seg.key in parsed)) {
        errors.push(`缺少必填段 ${seg.key}`);
      }
    }
  }
  return { valid: errors.length === 0, errors, segments: parsed };
}

/** 提交给后端的格式定义：归一化 position / values / 仅保留相关性字段。 */
export function equipmentFormatForSave(
  fmt: EquipmentCodeFormatDefinition,
): EquipmentCodeFormatDefinition {
  return {
    separator: fmt.separator,
    segments: fmt.segments.map((seg, idx) => {
      const base: EquipmentCodeFormatSegment = {
        key: seg.key.trim(),
        type: seg.type,
        position: idx + 1,
      };
      if (seg.type === 'delimiter') {
        return { ...base, separator: seg.separator ?? fmt.separator };
      }
      const length = Math.max(1, Number(seg.length) || 1);
      if (seg.type === 'enum') {
        return {
          ...base,
          length,
          values: (seg.values ?? []).map((v) => v.trim()).filter(Boolean),
          required: isRequired(seg),
        };
      }
      if (seg.type === 'constant') {
        return { ...base, length, value: seg.value ?? '', required: isRequired(seg) };
      }
      if (seg.type === 'free_text') {
        const regex = (seg.regex ?? '').trim();
        return {
          ...base,
          length,
          ...(regex ? { regex } : {}),
          required: isRequired(seg),
        };
      }
      return base;
    }),
  };
}

/** 找出项目级有效设备编号格式：项目 PUBLISHED 优先，否则公司级 PUBLISHED。 */
export function pickPublishedFormat<T extends { status: string; created_at?: string }>(
  rows: T[],
): T | null {
  return (
    (Array.isArray(rows) ? rows : [])
      .filter((r) => r?.status === 'PUBLISHED')
      .sort((a, b) =>
        String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')),
      )[0] ?? null
  );
}
