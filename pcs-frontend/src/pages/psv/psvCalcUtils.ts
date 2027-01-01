/**
 * PSV 批 A 计算页共用工具（纯函数 + hook，与组件文件分开以过 react-refresh 规则）。
 */
import { useCallback, useEffect, useRef, useState } from 'react';

import { extractPcsError } from '../../api/errors';
import { useEquipmentCodeTagError } from '../equipment_code/useEquipmentCodeFormat';

/** 安全数值化（NaN / null 兜底）。 */
export function coerceNum(v: unknown, fallback = 0): number {
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : fallback;
}

/** 数值展示：null / 非数 ⇒ `—`。 */
export function fmtNum(v: unknown, digits = 3): string {
  if (v === null || v === undefined) return '—';
  const n = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(n) ? n.toFixed(digits) : '—';
}

/** 后端 PcsError 错误消息。 */
export function pcsErrorMessage(err: unknown, fallback: string): string {
  return extractPcsError(err)?.message ?? fallback;
}

/** 位号顺延：`<PREFIX>-001` 起，取已有 `PREFIX-N` 最大编号 + 1。 */
export function suggestNextTag(prefix: string, existing: string[]): string {
  const re = new RegExp(`^${prefix}-(\\d+)$`);
  let max = 0;
  for (const t of existing) {
    const m = re.exec(t);
    if (m) max = Math.max(max, parseInt(m[1], 10));
  }
  return `${prefix}-${String(max + 1).padStart(3, '0')}`;
}

export interface SavedInfo {
  id: string;
  recordHash: string;
  tag: string;
  status: 'DRAFT' | 'IN_APPROVAL';
}

export interface PsvRecordMeta {
  id: string;
  tag_number: string;
  sign_status: string;
  record_hash?: string | null;
  created_at: string;
}

/**
 * 记录列表 + 位号自动顺延。
 * - 项目变化 / 刷新时拉列表；
 * - 用户未手改位号 ⇒ 按已有位号顺延建议下一个。
 */
export function usePsvRecords<T extends PsvRecordMeta>(
  listApi: (projectId: string) => Promise<{ items: T[] }>,
  projectId: string | null,
  prefix: string,
): {
  records: T[];
  loading: boolean;
  listError: string | null;
  refresh: () => void;
  tagNumber: string;
  setTagNumber: (v: string) => void;
  tagError: string | null;
} {
  const [records, setRecords] = useState<T[]>([]);
  const [loading, setLoading] = useState(false);
  const [listError, setListError] = useState<string | null>(null);
  const [tagNumber, setTagNumberState] = useState(`${prefix}-001`);
  const [token, setToken] = useState(0);
  const tagEditedRef = useRef(false);
  const prevProjectRef = useRef<string | null>(null);

  const refresh = useCallback(() => setToken((t) => t + 1), []);
  const setTagNumber = useCallback((v: string) => {
    tagEditedRef.current = true;
    setTagNumberState(v);
  }, []);
  const tagError = useEquipmentCodeTagError(projectId, tagNumber);

  useEffect(() => {
    if (prevProjectRef.current !== projectId) {
      prevProjectRef.current = projectId;
      tagEditedRef.current = false;
    }
    if (!projectId) {
      setRecords([]);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setListError(null);
    listApi(projectId)
      .then((res) => {
        if (cancelled) return;
        const items = res.items ?? [];
        setRecords(items);
        if (!tagEditedRef.current) {
          setTagNumberState(
            suggestNextTag(
              prefix,
              items.map((i) => i.tag_number),
            ),
          );
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setListError(extractPcsError(err)?.message ?? '结果列表加载失败');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [listApi, projectId, prefix, token]);

  return { records, loading, listError, refresh, tagNumber, setTagNumber, tagError };
}
