/**
 * PIPE_NET 图序列化（TODO-040）：`{nodes, edges}` ⇄ JSON。
 *
 * 形状 = PipeNetGraph（V1 前端图结构，字段名与 `POST /pipe-net/solve` 契约一致），
 * 无损往返。deserialize 在边界校验结构，不合法直接抛错（不静默返回空图）。
 */
import type { PipeNetEdge, PipeNetGraph, PipeNetNode } from '../../types/pipeNet';

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function assertNode(v: unknown): asserts v is PipeNetNode {
  if (
    !isObject(v) ||
    typeof v.node_id !== 'string' ||
    typeof v.tag_number !== 'string' ||
    typeof v.label !== 'string' ||
    typeof v.kind !== 'string' ||
    typeof v.x !== 'number' ||
    typeof v.y !== 'number'
  ) {
    throw new Error('PipeNet 序列化数据非法：node 结构不符');
  }
}

function assertEdge(v: unknown): asserts v is PipeNetEdge {
  if (
    !isObject(v) ||
    typeof v.edge_id !== 'string' ||
    typeof v.pipe_no !== 'string' ||
    typeof v.from_node_id !== 'string' ||
    typeof v.to_node_id !== 'string'
  ) {
    throw new Error('PipeNet 序列化数据非法：edge 结构不符');
  }
}

export function serialize(graph: PipeNetGraph): string {
  return JSON.stringify({ nodes: graph.nodes, edges: graph.edges }, null, 2);
}

export function deserialize(json: string): PipeNetGraph {
  const parsed: unknown = JSON.parse(json);
  if (!isObject(parsed) || !Array.isArray(parsed.nodes) || !Array.isArray(parsed.edges)) {
    throw new Error('PipeNet 序列化数据非法：需要 { nodes: [], edges: [] }');
  }
  parsed.nodes.forEach(assertNode);
  parsed.edges.forEach(assertEdge);
  return { nodes: parsed.nodes, edges: parsed.edges };
}
