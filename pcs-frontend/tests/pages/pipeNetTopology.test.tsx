/**
 * PIPE_NET 完整版纯函数测试（TODO-040）：
 * detectCycle / layout / serialize-deserialize。
 */
import { describe, expect, it } from 'vitest';

import { detectCycle } from '../../src/pages/pipe_net/cycleDetection';
import { layout } from '../../src/pages/pipe_net/layout';
import { deserialize, serialize } from '../../src/pages/pipe_net/serialize';
import type { PipeNetEdge, PipeNetGraph, PipeNetNode } from '../../src/types/pipeNet';

function node(node_id: string): PipeNetNode {
  return { node_id, tag_number: node_id.toUpperCase(), label: node_id, kind: 'JUNCTION', x: 0, y: 0 };
}

function edge(edge_id: string, from: string, to: string): PipeNetEdge {
  return { edge_id, pipe_no: `P-${edge_id}`, from_node_id: from, to_node_id: to };
}

describe('detectCycle（环路检测）', () => {
  it('菱形图（无环）⇒ null', () => {
    const nodes = ['a', 'b', 'c', 'd'].map(node);
    const edges = [
      edge('e1', 'a', 'b'),
      edge('e2', 'a', 'c'),
      edge('e3', 'b', 'd'),
      edge('e4', 'c', 'd'),
    ];
    expect(detectCycle(nodes, edges)).toBeNull();
  });

  it('a→b→c→a ⇒ 返回含 3 节点的环路径', () => {
    const nodes = ['a', 'b', 'c'].map(node);
    const edges = [edge('e1', 'a', 'b'), edge('e2', 'b', 'c'), edge('e3', 'c', 'a')];
    const cycle = detectCycle(nodes, edges);
    expect(cycle).not.toBeNull();
    expect(cycle).toHaveLength(3);
    expect(new Set(cycle)).toEqual(new Set(['a', 'b', 'c']));
  });

  it('自环 a→a ⇒ 检出', () => {
    const nodes = ['a', 'b'].map(node);
    const edges = [edge('e1', 'a', 'a'), edge('e2', 'a', 'b')];
    const cycle = detectCycle(nodes, edges);
    expect(cycle).toEqual(['a']);
  });

  it('二元环 a→b→a ⇒ 检出', () => {
    const nodes = ['a', 'b'].map(node);
    const edges = [edge('e1', 'a', 'b'), edge('e2', 'b', 'a')];
    const cycle = detectCycle(nodes, edges);
    expect(cycle).not.toBeNull();
    expect(new Set(cycle)).toEqual(new Set(['a', 'b']));
  });

  it('悬空边（引用不存在节点）不导致崩溃', () => {
    const nodes = ['a'].map(node);
    const edges = [edge('e1', 'a', 'missing')];
    expect(detectCycle(nodes, edges)).toBeNull();
  });
});

describe('layout（dagre 自动布局）', () => {
  it('每个节点坐标有限（非 NaN / Infinity）', () => {
    const nodes = ['a', 'b', 'c', 'd'].map(node);
    const edges = [
      edge('e1', 'a', 'b'),
      edge('e2', 'a', 'c'),
      edge('e3', 'b', 'd'),
      edge('e4', 'c', 'd'),
    ];
    const positions = layout(nodes, edges);
    expect(positions.size).toBe(4);
    for (const p of positions.values()) {
      expect(Number.isFinite(p.x)).toBe(true);
      expect(Number.isFinite(p.y)).toBe(true);
    }
  });

  it('同一层 x 相同 / y 不同（菱形 b、c 同层不重叠）', () => {
    const nodes = ['a', 'b', 'c', 'd'].map(node);
    const edges = [
      edge('e1', 'a', 'b'),
      edge('e2', 'a', 'c'),
      edge('e3', 'b', 'd'),
      edge('e4', 'c', 'd'),
    ];
    const positions = layout(nodes, edges);
    const pb = positions.get('b')!;
    const pc = positions.get('c')!;
    expect(pb.x).toBe(pc.x);
    expect(pb.y).not.toBe(pc.y);
    expect(positions.get('a')!.x).toBeLessThan(pb.x);
  });

  it('空图 ⇒ 空坐标表', () => {
    expect(layout([], []).size).toBe(0);
  });
});

describe('serialize / deserialize（序列化往返）', () => {
  const graph: PipeNetGraph = {
    nodes: [
      { node_id: 'n1', tag_number: 'IN-1', label: '主入口', kind: 'INLET', x: 10, y: 10 },
      { node_id: 'n2', tag_number: 'E-101', label: '泵', kind: 'EQUIPMENT', x: 30, y: 30 },
    ],
    edges: [{ edge_id: 'e1', pipe_no: 'P-101', from_node_id: 'n1', to_node_id: 'n2' }],
  };

  it('往返 ⇒ 深相等', () => {
    expect(deserialize(serialize(graph))).toEqual(graph);
  });

  it('序列化结果是合法 JSON 且含 nodes / edges', () => {
    const parsed = JSON.parse(serialize(graph));
    expect(Array.isArray(parsed.nodes)).toBe(true);
    expect(Array.isArray(parsed.edges)).toBe(true);
  });

  it('非法 JSON ⇒ 抛错（不静默返回空图）', () => {
    expect(() => deserialize('not-json')).toThrow();
  });

  it('结构不符（缺 nodes / edges）⇒ 抛错', () => {
    expect(() => deserialize(JSON.stringify({ nodes: [] }))).toThrow();
    expect(() => deserialize(JSON.stringify({ nodes: 'x', edges: [] }))).toThrow();
  });
});
