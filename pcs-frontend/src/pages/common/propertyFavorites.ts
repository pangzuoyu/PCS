/**
 * 物性收藏的本地持久化。
 *
 * 收藏集只存 CAS 号（非机密），需要跨会话保留，故沿用 `reviewIgnored.ts`
 * 的口径使用 `localStorage`；隐私模式/禁用存储时降级为本次会话内有效。
 */
const STORAGE_KEY = 'pcs.property.favorites.v1';

function storage(): Storage | null {
  try {
    return typeof window === 'undefined' ? null : window.localStorage;
  } catch {
    return null;
  }
}

/** 读取收藏的 CAS 列表（去重、过滤非法值；读不出来返回空数组）。 */
export function readFavorites(): string[] {
  const s = storage();
  if (!s) return [];
  try {
    const raw = s.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return [...new Set(parsed.filter((v): v is string => typeof v === 'string' && v.length > 0))];
  } catch {
    return [];
  }
}

/** 写入收藏列表（写失败静默降级）。 */
export function writeFavorites(casList: string[]): void {
  const s = storage();
  if (!s) return;
  try {
    s.setItem(STORAGE_KEY, JSON.stringify([...new Set(casList)]));
  } catch {
    /* 存储不可用（配额满 / 隐私模式）⇒ 收藏仅在本次会话内有效 */
  }
}

/** 切换某组分的收藏状态，返回新列表（不修改入参）。 */
export function toggleFavorite(casList: string[], cas: string): string[] {
  return casList.includes(cas) ? casList.filter((item) => item !== cas) : [...casList, cas];
}
