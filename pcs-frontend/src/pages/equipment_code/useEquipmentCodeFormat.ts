/**
 * 读取当前项目生效的设备编号格式：项目级 PUBLISHED 优先，否则公司级 PUBLISHED。
 * 无配置或请求失败时返回 null（不阻塞原有计算流程）。
 */
import { useEffect, useMemo, useState } from 'react';

import { equipmentCodesApi } from '../../api/equipmentCodes';
import type { EquipmentCodeFormatDefinition } from '../../api/equipmentCodes';
import {
  normalizeEquipmentFormat,
  pickPublishedFormat,
  validateEquipmentCode,
} from './equipmentCodeFormat';

export function useEquipmentCodeFormat(projectId: string | null): {
  format: EquipmentCodeFormatDefinition | null;
  loaded: boolean;
} {
  const [format, setFormat] = useState<EquipmentCodeFormatDefinition | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!projectId) {
      setFormat(null);
      setLoaded(true);
      return;
    }
    let active = true;
    setLoaded(false);
    void Promise.resolve()
      .then(async () => {
        const rows = await equipmentCodesApi.listProject(projectId);
        const projectPublished = pickPublishedFormat(Array.isArray(rows) ? rows : []);
        if (projectPublished) {
          return normalizeEquipmentFormat(projectPublished.format_definition_json);
        }
        const templates = await equipmentCodesApi.listTemplates();
        const companyPublished = pickPublishedFormat(
          Array.isArray(templates) ? templates : [],
        );
        return companyPublished
          ? normalizeEquipmentFormat(companyPublished.format_definition_json)
          : null;
      })
      .then((next) => {
        if (!active) return;
        setFormat(next);
      })
      .catch(() => {
        if (active) setFormat(null);
      })
      .finally(() => {
        if (active) setLoaded(true);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  return { format, loaded };
}

/** 校验单个位号是否符合当前项目生效的设备编号模板；无模板 / 空值返回 null。 */
export function useEquipmentCodeTagError(
  projectId: string | null,
  tag: string | null | undefined,
): string | null {
  const { format } = useEquipmentCodeFormat(projectId);
  return useMemo(() => {
    if (!format) return null;
    const raw = (tag ?? '').trim();
    if (!raw) return null;
    const result = validateEquipmentCode(format, raw);
    return result.valid ? null : `设备编号不符合模板：${result.errors[0] ?? '格式错误'}`;
  }, [format, tag]);
}
