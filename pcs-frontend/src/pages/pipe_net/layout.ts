/**
 * PIPE_NET 自动布局（TODO-040）：dagre，rankdir LR。
 *
 * layout(nodes, edges) ⇒ Map<node_id, {x, y}>（reactflow 用的左上角坐标）。
 * 同层节点 x 相同、y 不同（dagre 保证）；悬空边（引用不存在节点）忽略。
 */
import * as dagre from 'dagre';

import type { PipeNetEdge, PipeNetNode } from '../../types/pipeNet';

export const NODE_WIDTH = 160;
export const NODE_HEIGHT = 48;

export function layout(
  nodes: PipeNetNode[],
  edges: PipeNetEdge[],
): Map<string, { x: number; y: number }> {
  const result = new Map<string, { x: number; y: number }>();
  if (nodes.length === 0) return result;

  const g = new dagre.graphlib.Graph();
  g.setGraph({ rankdir: 'LR', nodesep: 40, ranksep: 100 });
  g.setDefaultEdgeLabel(() => ({}));

  const ids = new Set(nodes.map((n) => n.node_id));
  for (const n of nodes) {
    g.setNode(n.node_id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  }
  for (const e of edges) {
    if (!ids.has(e.from_node_id) || !ids.has(e.to_node_id)) continue;
    g.setEdge(e.from_node_id, e.to_node_id);
  }

  dagre.layout(g);

  for (const n of nodes) {
    const pos = g.node(n.node_id);
    if (!pos) {
      result.set(n.node_id, { x: 0, y: 0 });
      continue;
    }
    result.set(n.node_id, {
      x: pos.x - NODE_WIDTH / 2,
      y: pos.y - NODE_HEIGHT / 2,
    });
  }
  return result;
}
