/**
 * 管道代码格式定义 —— 归一化、FMT 9 条规则校验、示例预览。
 *
 * 规则口径对齐后端 `app/services/pipe_code_validator.py`
 * （FMT-V01..V09）与 `app/services/pipe_code_generator.py` 的拼接逻辑。
 */
import type {
  PipeCodeFormatDefinition,
  PipeCodeFormatSegment,
  PipeCodeSegmentType,
  RawPipeCodeFormatDefinition,
} from '../../api/pipeCodes';

export const SEGMENT_TYPES: PipeCodeSegmentType[] = [
  'stream_symbol',
  'auto_increment',
  'enum',
  'free_text',
  'constant',
  'delimiter',
];

export const SEGMENT_TYPE_LABEL: Record<PipeCodeSegmentType, string> = {
  stream_symbol: '物流符号',
  auto_increment: '自增序号',
  enum: '枚举',
  free_text: '自由文本',
  constant: '常量',
  delimiter: '分隔符',
};

export type FormatIssue = {
  rule: string;
  severity: 'ERROR' | 'WARN';
  message: string;
};

const TYPE_SET = new Set<string>(SEGMENT_TYPES);

function isSegmentType(value: unknown): value is PipeCodeSegmentType {
  return typeof value === 'string' && TYPE_SET.has(value);
}

function normalizeSegment(
  raw: Partial<PipeCodeFormatSegment>,
  idx: number,
): PipeCodeFormatSegment {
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

/** 把后端 JSON（读取时字段可能缺失）归一化成编辑器状态。 */
export function normalizeFormat(
  raw: RawPipeCodeFormatDefinition | null | undefined,
): PipeCodeFormatDefinition {
  const rawSegments = Array.isArray(raw?.segments) ? raw.segments : [];
  const ordered = rawSegments
    .map((segment, idx) => ({
      segment: segment as Partial<PipeCodeFormatSegment>,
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

/** 新建项目级配置时的初始格式（尽量满足 FMT-V01..V07）。 */
export function defaultFormat(symbolKeys: string[]): PipeCodeFormatDefinition {
  const symKey = symbolKeys[0] ?? 'stream_symbol';
  return {
    separator: '-',
    segments: [
      { key: symKey, type: 'stream_symbol', position: 1, length: 3 },
      { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
    ],
  };
}

/** 新增一段（key 在现有段内唯一）。 */
export function newSegment(
  existing: PipeCodeFormatSegment[],
): PipeCodeFormatSegment {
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
    length: 4,
    required: true,
  };
}

function hasAdjacentSeparator(
  cur: PipeCodeFormatSegment,
  next: PipeCodeFormatSegment,
  globalSeparator: string,
): boolean {
  if (cur.type === 'delimiter' || next.type === 'delimiter') return true;
  return Boolean(cur.separator || globalSeparator);
}

function totalLength(segments: PipeCodeFormatSegment[], separator: string): number {
  const segmentChars = segments.reduce((sum, seg) => {
    if (seg.type === 'delimiter') return sum;
    return sum + Math.max(1, Number(seg.length) || 1);
  }, 0);
  return segmentChars + separator.length * Math.max(0, segments.length - 1);
}

export interface ValidateOptions {
  symbolKeys: string[];
  /** 仅在新建时检查配置名唯一性（编辑时后端不改 config_name）。 */
  checkConfigName?: boolean;
  existingConfigNames?: string[];
  configName?: string;
}

/** 按 FMT-V01..V09 逐条校验（含与后端一致的错误文案）。 */
export function validateCodeFormat(
  fmt: PipeCodeFormatDefinition,
  opts: ValidateOptions,
): FormatIssue[] {
  const issues: FormatIssue[] = [];
  const segments = fmt.segments;
  const separator = fmt.separator ?? '';

  const ai = segments.filter((s) => s.type === 'auto_increment');
  if (ai.length !== 1) {
    issues.push({
      rule: 'FMT-V01',
      severity: 'ERROR',
      message: `auto_increment 段必须恰有一个，实际 ${ai.length}`,
    });
  }

  const ss = segments.filter((s) => s.type === 'stream_symbol');
  if (ss.length !== 1) {
    issues.push({
      rule: 'FMT-V02',
      severity: 'ERROR',
      message: `stream_symbol 段必须恰有一个，实际 ${ss.length}`,
    });
  }

  const keys = segments.map((s) => s.key.trim()).filter(Boolean);
  const dups = Array.from(new Set(keys.filter((k) => keys.filter((x) => x === k).length > 1)));
  if (dups.length > 0) {
    issues.push({
      rule: 'FMT-V03',
      severity: 'ERROR',
      message: `分段 key 重复 ${JSON.stringify(dups)}`,
    });
  }

  for (let i = 0; i < segments.length - 1; i += 1) {
    const cur = segments[i];
    const next = segments[i + 1];
    if (!hasAdjacentSeparator(cur, next, separator)) {
      issues.push({
        rule: 'FMT-V04',
        severity: 'ERROR',
        message: `相邻段 ${cur.key || i + 1} / ${next.key || i + 2} 缺分隔符`,
      });
    }
  }

  const length = totalLength(segments, separator);
  if (length > 50) {
    issues.push({
      rule: 'FMT-V05',
      severity: 'ERROR',
      message: `格式总长度 ${length} > 50`,
    });
  }

  for (const seg of segments) {
    if (seg.type !== 'enum') continue;
    const values = (seg.values ?? []).map((v) => v.trim()).filter(Boolean);
    if (values.length === 0) {
      issues.push({
        rule: 'FMT-V06',
        severity: 'ERROR',
        message: `枚举段 ${seg.key || '（未命名）'} values 不能为空`,
      });
    }
  }

  if (ss.length > 0) {
    const symKey = ss[0].key.trim();
    if (!symKey) {
      issues.push({
        rule: 'FMT-V07',
        severity: 'ERROR',
        message: 'stream_symbol 段 key 不能为空',
      });
    } else if (opts.symbolKeys.length > 0 && !opts.symbolKeys.includes(symKey)) {
      issues.push({
        rule: 'FMT-V07',
        severity: 'ERROR',
        message: `stream_symbol 段 ${symKey} 不在项目有效符号表`,
      });
    }
  }

  if (opts.checkConfigName) {
    const name = (opts.configName ?? '').trim();
    if (!name) {
      issues.push({
        rule: 'FMT-V08',
        severity: 'ERROR',
        message: '项目内配置名不能为空',
      });
    } else if ((opts.existingConfigNames ?? []).includes(name)) {
      issues.push({
        rule: 'FMT-V08',
        severity: 'ERROR',
        message: `项目内已存在配置名 ${name}`,
      });
    }
  }

  if (ai.length > 0) {
    const pos = segments.findIndex((s) => s.type === 'auto_increment');
    if (pos < segments.length - 2) {
      issues.push({
        rule: 'FMT-V09',
        severity: 'WARN',
        message: `auto_increment 段位于位置 ${pos + 1}，建议末位或靠近末位`,
      });
    }
  }

  return issues;
}

function segmentPiece(
  seg: PipeCodeFormatSegment,
  globalSeparator: string,
  sampleSymbol: string,
): string {
  switch (seg.type) {
    case 'stream_symbol':
      return sampleSymbol.trim() || seg.key.trim() || 'P';
    case 'auto_increment': {
      const width = Math.max(1, Number(seg.length) || 1);
      return '1'.padStart(width, '0');
    }
    case 'enum': {
      const first = (seg.values ?? []).map((v) => v.trim()).find(Boolean);
      return first ?? '';
    }
    case 'constant':
      return seg.value ?? '';
    case 'free_text':
      return seg.key.trim() || 'TEXT';
    case 'delimiter':
      return seg.separator ?? globalSeparator;
    default:
      return '';
  }
}

/** 按后端生成器同一拼接规则输出示例代码（不取号、不落库）。 */
export function previewCodeFormat(
  fmt: PipeCodeFormatDefinition,
  sampleSymbol: string,
): string {
  const segments = fmt.segments;
  const pieces = segments.map((seg) => segmentPiece(seg, fmt.separator, sampleSymbol));
  let out = '';
  segments.forEach((seg, i) => {
    const piece = pieces[i];
    if (i === 0) {
      out += piece;
    } else if (seg.type === 'delimiter' || segments[i - 1].type === 'delimiter') {
      out += piece;
    } else {
      out += `${fmt.separator}${piece}`;
    }
  });
  return out;
}

/** 提交给后端的格式定义：归一化 position / enum values / 仅保留相关性字段。 */
export function formatForSave(
  fmt: PipeCodeFormatDefinition,
): PipeCodeFormatDefinition {
  const segments: PipeCodeFormatSegment[] = fmt.segments.map((seg, idx) => {
    const base: PipeCodeFormatSegment = {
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
        required: seg.required ?? true,
      };
    }
    if (seg.type === 'constant') {
      return { ...base, length, value: seg.value ?? '' };
    }
    if (seg.type === 'free_text') {
      const regex = (seg.regex ?? '').trim();
      return regex ? { ...base, length, regex } : { ...base, length };
    }
    return { ...base, length };
  });
  return { separator: fmt.separator, segments };
}
