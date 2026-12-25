/**
 * PIPE_NET 拓扑的本地持久化。
 *
 * 当前后端只有求解端点（`POST /pipe-net/solve`），没有拓扑存储端点；
 * 编辑器先在浏览器本地保留最近导入的拓扑，避免刷新/重进路由后丢图。
 * 拓扑数据非机密，故沿用 `reviewIgnored.ts` 的口径使用 `localStorage`；
 * 存储不可用或内容非法时回退为空图（不阻塞页面）。
 */
import type { PipeNetGraph } from '../../types/pipeNet';
import { deserialize, serialize } from './serialize';

const STORAGE_KEY = 'pcs.pipe_net.topology.v1';

export function emptyGraph(): PipeNetGraph {
  return { nodes: [], edges: [] };
}

function storage(): Storage | null {
  try {
    return typeof window === 'undefined' ? null : window.localStorage;
  } catch {
    return null;
  }
}

/** 读取已保存的拓扑；无记录 / 非法 / 不可用 ⇒ 空图。 */
export function readTopology(): PipeNetGraph {
  const s = storage();
  if (!s) return emptyGraph();
  try {
    const raw = s.getItem(STORAGE_KEY);
    if (!raw) return emptyGraph();
    return deserialize(raw);
  } catch {
    return emptyGraph();
  }
}

/** 保存拓扑（写失败静默降级，仅本次会话保留在内存）。 */
export function saveTopology(graph: PipeNetGraph): void {
  const s = storage();
  if (!s) return;
  try {
    s.setItem(STORAGE_KEY, serialize(graph));
  } catch {
    /* 存储不可用（配额满 / 隐私模式）⇒ 只保留本次会话内状态 */
  }
}
