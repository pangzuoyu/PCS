/**
 * PIPE_NET 环路检测（TODO-040）。
 *
 * DFS 三色标记（白 0 / 灰 1 / 黑 2）：遇灰节点即找到环，
 * 从当前递归栈里截出「灰节点 → 当前节点」这一段作为环路径。
 * 不引第三方图算法库（依赖面最小）。
 *
 * 返回：环路上各节点 ID（每个节点一次，不重复首节点）；无环 ⇒ null。
 * 自环（a→a）⇒ ['a']；二元环（a→b→a）⇒ ['a','b'] 或 ['b','a']。
 */
import type { PipeNetEdge, PipeNetNode } from '../../types/pipeNet';

export function detectCycle(nodes: PipeNetNode[], edges: PipeNetEdge[]): string[] | null {
  const nodeIds = new Set(nodes.map((n) => n.node_id));
  const adjacency = new Map<string, string[]>();
  for (const id of nodeIds) adjacency.set(id, []);
  for (const e of edges) {
    if (!nodeIds.has(e.from_node_id) || !nodeIds.has(e.to_node_id)) continue;
    adjacency.get(e.from_node_id)!.push(e.to_node_id);
  }

  const color = new Map<string, 0 | 1 | 2>();
  for (const id of nodeIds) color.set(id, 0);
  const stack: string[] = [];

  const dfs = (u: string): string[] | null => {
    color.set(u, 1);
    stack.push(u);
    for (const v of adjacency.get(u) ?? []) {
      const c = color.get(v);
      if (c === 1) {
        const start = stack.indexOf(v);
        return stack.slice(start);
      }
      if (c === 0) {
        const found = dfs(v);
        if (found) return found;
      }
    }
    stack.pop();
    color.set(u, 2);
    return null;
  };

  for (const id of nodeIds) {
    if (color.get(id) === 0) {
      const found = dfs(id);
      if (found) return found;
    }
  }
  return null;
}
