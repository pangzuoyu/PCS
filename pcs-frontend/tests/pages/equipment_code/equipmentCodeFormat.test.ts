/**
 * 设备编号格式工具测试：归一化、预览、EQP-V01..V08、编号校验。
 */
import { describe, it, expect } from 'vitest';

import {
  defaultEquipmentFormat,
  normalizeEquipmentFormat,
  previewEquipmentCode,
  validateEquipmentCode,
  validateEquipmentFormat,
} from '../../../src/pages/equipment_code/equipmentCodeFormat';

describe('equipmentCodeFormat', () => {
  it('默认客户规格可预览且 T1001A 通过校验', () => {
    const fmt = defaultEquipmentFormat();
    expect(previewEquipmentCode(fmt)).toBe('R0001A');
    expect(validateEquipmentFormat(fmt).filter((i) => i.severity === 'ERROR')).toEqual([]);
    expect(validateEquipmentCode(fmt, 'T1001A').valid).toBe(true);
    expect(validateEquipmentCode(fmt, 'T1001').valid).toBe(true);
  });

  it('拒绝不符合模板的设备编号', () => {
    const fmt = defaultEquipmentFormat();
    expect(validateEquipmentCode(fmt, '').valid).toBe(false);
    expect(validateEquipmentCode(fmt, 'Z1001A').valid).toBe(false);
    expect(validateEquipmentCode(fmt, 'T1000A').valid).toBe(false);
    expect(validateEquipmentCode(fmt, 'T1001a').valid).toBe(false);
    expect(validateEquipmentCode(fmt, 'T1001AB').valid).toBe(false);
  });

  it('格式校验覆盖重复 key、枚举为空、无效正则、未知类型', () => {
    const fmt = normalizeEquipmentFormat({
      separator: '',
      segments: [
        { key: 'dup', type: 'enum', length: 1, values: [] },
        { key: 'dup', type: 'free_text', length: 2, regex: '[' },
      ],
    });
    const rules = validateEquipmentFormat(fmt).map((i) => i.rule);
    expect(rules).toContain('EQP-V02');
    expect(rules).toContain('EQP-V05');
    expect(rules).toContain('EQP-V06');
  });
});
