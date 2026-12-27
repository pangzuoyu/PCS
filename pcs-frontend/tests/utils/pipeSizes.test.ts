import { describe, it, expect } from 'vitest';

import {
  STANDARD_DN_LIST,
  allowedDnsForPipeClass,
  pickDnForClass,
  resolvePipeSize,
} from '../../src/utils/pipeSizes';

describe('pipeSizes — 管径可选集', () => {
  it('无管道等级时回退标准工程 DN 系列', () => {
    const list = allowedDnsForPipeClass(undefined);
    expect(list).toEqual(STANDARD_DN_LIST);
    expect(list).toContain(15);
    expect(list).toContain(100);
    expect(list).toContain(1200);
  });

  it('有 sch_series_json 时只返回等级表允许的 DN（升序去重）', () => {
    const list = allowedDnsForPipeClass({
      sch_series_json: { '300': 'SCH 40', '15': 'SCH 80', '50': 'STD' },
    });
    expect(list).toEqual([15, 50, 300]);
  });

  it('无 Sch 映射时按 dn_series_json 范围筛选标准 DN 系列', () => {
    const list = allowedDnsForPipeClass({
      sch_series_json: {},
      dn_series_json: { min: 50, max: 200 },
    });
    expect(list).toEqual([50, 65, 80, 100, 125, 150, 200]);
  });

  it('有 dn_series_json 时按范围展开，稀疏 sch_series_json 不会把管径缩成 2 个', () => {
    const list = allowedDnsForPipeClass({
      dn_series_json: { min: 15, max: 600 },
      sch_series_json: { '15': '0.5', '600': '1.2' },
    });
    expect(list).toContain(15);
    expect(list).toContain(100);
    expect(list).toContain(600);
    expect(list.length).toBeGreaterThan(10);
  });
});

describe('pipeSizes — 选择 DN', () => {
  it('保留允许列表内的当前 DN，否则取最接近值', () => {
    expect(pickDnForClass(100, [50, 100, 150])).toBe(100);
    expect(pickDnForClass(120, [50, 100, 150])).toBe(100);
    expect(pickDnForClass(140, [50, 100, 150])).toBe(150);
  });
});

describe('pipeSizes — 内径推导', () => {
  it('DN100 SCH40：外径 114.3 − 2×6.02 = 102.26', () => {
    const r = resolvePipeSize(100, 'SCH 40');
    expect(r.odMm).toBe(114.3);
    expect(r.wallThicknessMm).toBe(6.02);
    expect(r.innerDiameterMm).toBe(102.26);
    expect(r.wallSource).toBe('pipe_class');
  });

  it('DN100 SCH80：壁厚 8.56 → 内径 97.18', () => {
    expect(resolvePipeSize(100, 'SCH80').innerDiameterMm).toBe(97.18);
  });

  it('支持等级表显式 mm 壁厚', () => {
    const r = resolvePipeSize(100, '2.3mm');
    expect(r.wallSource).toBe('explicit_mm');
    expect(r.innerDiameterMm).toBe(109.7);
  });

  it('无 Sch 映射或无法识别时回退 STD 壁厚', () => {
    expect(resolvePipeSize(100, null)).toMatchObject({
      scheduleLabel: 'STD',
      wallThicknessMm: 6.02,
      innerDiameterMm: 102.26,
      wallSource: 'standard',
    });
    expect(resolvePipeSize(100, 'SCH')).toMatchObject({
      scheduleLabel: 'STD',
      innerDiameterMm: 102.26,
    });
  });
});
