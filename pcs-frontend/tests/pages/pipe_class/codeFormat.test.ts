/**
 * codeFormat 工具测试：FMT-V01..V09 校验、示例预览、保存归一化。
 */
import { describe, it, expect } from 'vitest';

import {
  formatForSave,
  normalizeFormat,
  previewCodeFormat,
  validateCodeFormat,
} from '../../../src/pages/pipe_class/codeFormat';
import type { PipeCodeFormatDefinition } from '../../../src/api/pipeCodes';

const validFormat: PipeCodeFormatDefinition = {
  separator: '-',
  segments: [
    { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
    { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
  ],
};

describe('validateCodeFormat', () => {
  it('合法格式无问题', () => {
    expect(validateCodeFormat(validFormat, { symbolKeys: ['P', 'CW'] })).toEqual([]);
  });

  it('缺 auto_increment / stream_symbol 报 FMT-V01/V02', () => {
    const issues = validateCodeFormat(
      { separator: '-', segments: [{ key: 'x', type: 'free_text', length: 2 }] },
      { symbolKeys: ['P'] },
    );
    const rules = issues.map((i) => i.rule);
    expect(rules).toContain('FMT-V01');
    expect(rules).toContain('FMT-V02');
  });

  it('重复 key / 缺分隔符 / 枚举空 / 符号无效 / 配置名重复', () => {
    const fmt: PipeCodeFormatDefinition = {
      separator: '',
      segments: [
        { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
        { key: 'P', type: 'enum', position: 2, length: 3, values: [''] },
        { key: 'seq', type: 'auto_increment', position: 3, length: 3 },
      ],
    };
    const rules = validateCodeFormat(fmt, {
      symbolKeys: ['CW'],
      checkConfigName: true,
      existingConfigNames: ['DEFAULT'],
      configName: 'DEFAULT',
    }).map((i) => i.rule);
    expect(rules).toContain('FMT-V03');
    expect(rules).toContain('FMT-V04');
    expect(rules).toContain('FMT-V06');
    expect(rules).toContain('FMT-V07');
    expect(rules).toContain('FMT-V08');
  });

  it('项目尚无介质符号时不报 FMT-V07', () => {
    const issues = validateCodeFormat(validFormat, { symbolKeys: [] });
    expect(issues.map((i) => i.rule)).not.toContain('FMT-V07');
  });

  it('总长度超过 50 报 FMT-V05', () => {
    const fmt: PipeCodeFormatDefinition = {
      separator: '-',
      segments: [
        { key: 'P', type: 'stream_symbol', position: 1, length: 30 },
        { key: 'seq', type: 'auto_increment', position: 2, length: 30 },
      ],
    };
    expect(validateCodeFormat(fmt, { symbolKeys: ['P'] }).map((i) => i.rule)).toContain(
      'FMT-V05',
    );
  });

  it('auto_increment 过早给 FMT-V09 WARN（不阻断）', () => {
    const fmt: PipeCodeFormatDefinition = {
      separator: '-',
      segments: [
        { key: 'seq', type: 'auto_increment', position: 1, length: 3 },
        { key: 'P', type: 'stream_symbol', position: 2, length: 3 },
        { key: 'x', type: 'free_text', position: 3, length: 2 },
        { key: 'y', type: 'free_text', position: 4, length: 2 },
      ],
    };
    const issues = validateCodeFormat(fmt, { symbolKeys: ['P'] });
    expect(issues).toContainEqual(
      expect.objectContaining({ rule: 'FMT-V09', severity: 'WARN' }),
    );
    expect(issues.some((i) => i.severity === 'ERROR')).toBe(false);
  });
});

describe('previewCodeFormat', () => {
  it('按 generator 规则拼接普通段与 delimiter 段', () => {
    const fmt: PipeCodeFormatDefinition = {
      separator: '-',
      segments: [
        { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
        { key: 'sep', type: 'delimiter', position: 2, separator: '#' },
        { key: 'type', type: 'enum', position: 3, values: ['A', 'B'] },
        { key: 'seq', type: 'auto_increment', position: 4, length: 3 },
      ],
    };
    expect(previewCodeFormat(fmt, 'CW')).toBe('CW#A-001');
  });

  it('空物流符号回退到段 key / P', () => {
    expect(previewCodeFormat(validFormat, '')).toBe('P-001');
  });
});

describe('normalizeFormat / formatForSave', () => {
  it('按 position 排序并归一化字段', () => {
    const normalized = normalizeFormat({
      separator: '/',
      segments: [
        { key: 'seq', type: 'auto_increment', position: 2, length: 2 },
        { key: 'P', type: 'stream_symbol', position: 1, length: 1 },
      ],
    });
    expect(normalized.segments.map((s) => s.key)).toEqual(['P', 'seq']);
    expect(normalized.segments[1].position).toBe(2);
  });

  it('保存时清理枚举空值并补 position / delimiter separator', () => {
    const saved = formatForSave({
      separator: '-',
      segments: [
        {
          key: ' t ',
          type: 'enum',
          position: 99,
          length: 2,
          values: ['A', ' ', 'B'],
        },
        { key: 'sep', type: 'delimiter', position: 5 },
      ],
    });
    expect(saved.segments[0]).toMatchObject({
      key: 't',
      type: 'enum',
      position: 1,
      values: ['A', 'B'],
      required: true,
    });
    expect(saved.segments[1]).toMatchObject({
      key: 'sep',
      type: 'delimiter',
      position: 2,
      separator: '-',
    });
  });
});
