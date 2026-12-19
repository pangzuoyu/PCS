/**
 * PipeNetTopologyPage — PIPE_NET 拓扑编辑器（TODO-040 完整版）。
 *
 * SPEC §7.11.3：
 * - 节点：设备 / 连接点 / 入口 / 出口
 * - 边：管道（from_node → to_node）
 * - 校验：孤立点 / 命名重复 / 环路
 * - 渲染：reactflow 画布 + dagre 自动布局（LR）
 * - 环路：detectCycle 检出 + 环路段高亮
 * - 序列化：`{nodes, edges}` JSON 导出 / 导入
 *
 * Props：
 *   graph: PipeNetGraph
 *   onValidate?: (graph: PipeNetGraph) => PipeNetValidation
 *   onExport?: (graph: PipeNetGraph) => void
 *   onImport?: (graph: PipeNetGraph) => void
 */
import { useMemo, useState } from 'react';
import ReactFlow, {
  Background,
  Controls,
  Handle,
  Position,
  getBezierPath,
  type Edge,
  type EdgeProps,
  type Node,
  type NodeProps,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Alert, Button, Card, Empty, Input, Space, Table, Tag, Typography } from 'antd';

import { PageHeader } from '../../components/common/PageHeader';
import type {
  PipeNetEdge,
  PipeNetGraph,
  PipeNetNode,
  PipeNetValidation,
} from '../../types/pipeNet';
import type { StrictColumns } from '../../types/strictColumns';
import { detectCycle } from './cycleDetection';
import { layout } from './layout';
import { deserialize, serialize } from './serialize';

interface Props {
  graph: PipeNetGraph;
  onValidate?: (graph: PipeNetGraph) => PipeNetValidation;
  onExport?: (graph: PipeNetGraph) => void;
  onImport?: (graph: PipeNetGraph) => void;
}

const NODE_KIND_COLOR: Record<PipeNetNode['kind'], string> = {
  EQUIPMENT: 'blue',
  JUNCTION: 'default',
  INLET: 'green',
  OUTLET: 'orange',
};

const NODE_KIND_LABEL: Record<PipeNetNode['kind'], string> = {
  EQUIPMENT: '设备',
  JUNCTION: '连接点',
  INLET: '入口',
  OUTLET: '出口',
};

/** 默认校验：孤立点 + 重复 tag + 环路（detectCycle） */
function defaultValidation(graph: PipeNetGraph): PipeNetValidation {
  const connected = new Set<string>();
  for (const e of graph.edges) {
    connected.add(e.from_node_id);
    connected.add(e.to_node_id);
  }
  // 报告 tag_number（用户可识别）而非 node_id
  const orphans = graph.nodes.filter((n) => !connected.has(n.node_id)).map((n) => n.tag_number);

  const tagSet = new Map<string, number>();
  for (const n of graph.nodes) {
    tagSet.set(n.tag_number, (tagSet.get(n.tag_number) ?? 0) + 1);
  }
  const duplicate_tags: string[] = [];
  for (const [t, c] of tagSet.entries()) {
    if (c > 1) duplicate_tags.push(t);
  }

  const cycle = detectCycle(graph.nodes, graph.edges);
  return { orphans, duplicate_tags, cycles: cycle ? [cycle] : [] };
}

/** 自定义节点：保留 data-testid / data-node-id 供测试与样式定位 */
function PipeNetNodeView({ data }: NodeProps<PipeNetNode>): JSX.Element {
  return (
    <div
      data-testid="pipe-net-node"
      data-node-id={data.node_id}
      style={{
        width: 160,
        height: 48,
        borderRadius: 6,
        border: '1px solid #D1D5DB',
        background: '#FFFFFF',
        padding: '6px 10px',
        fontSize: 12,
        lineHeight: '16px',
      }}
    >
      <Handle type="target" position={Position.Left} />
      <Tag color={NODE_KIND_COLOR[data.kind]} style={{ marginInlineEnd: 4 }}>
        {NODE_KIND_LABEL[data.kind]}
      </Tag>
      <span style={{ fontFamily: 'var(--font-mono, monospace)', fontWeight: 600 }}>
        {data.tag_number}
      </span>
      <div style={{ color: '#6B7280' }}>{data.label}</div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

/** 自定义边：环路高亮（红色加粗） */
function PipeNetEdgeView({
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
}: EdgeProps<{ isCycle?: boolean }>): JSX.Element {
  const [edgePath] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });
  const isCycle = Boolean(data?.isCycle);
  return (
    <path
      data-testid="pipe-net-edge"
      data-cycle={isCycle ? 'true' : 'false'}
      d={edgePath}
      fill="none"
      stroke={isCycle ? '#DC2626' : '#6B7280'}
      strokeWidth={isCycle ? 3 : 1.5}
      className="react-flow__edge-path"
    />
  );
}

const nodeTypes = { pipeNet: PipeNetNodeView };
const edgeTypes = { pipeNet: PipeNetEdgeView };

/** 找环路上的边 ID（用于高亮）：环路径里相邻节点之间的边（含自环） */
function cycleEdgeIds(graph: PipeNetGraph, cycles: string[][]): Set<string> {
  const ids = new Set<string>();
  if (cycles.length === 0) return ids;
  for (const cycle of cycles) {
    if (cycle.length === 0) continue;
    for (let i = 0; i < cycle.length; i += 1) {
      const from = cycle[i];
      const to = cycle[(i + 1) % cycle.length];
      for (const e of graph.edges) {
        if (e.from_node_id === from && e.to_node_id === to) ids.add(e.edge_id);
      }
    }
  }
  return ids;
}

export function PipeNetTopologyPage({ graph, onValidate, onExport, onImport }: Props): JSX.Element {
  const [importedGraph, setImportedGraph] = useState<PipeNetGraph | null>(null);
  const [jsonText, setJsonText] = useState('');
  const [importError, setImportError] = useState<string | null>(null);

  const currentGraph = importedGraph ?? graph;

  const validation = useMemo(
    () => (onValidate ? onValidate(currentGraph) : defaultValidation(currentGraph)),
    [currentGraph, onValidate],
  );

  const nodeById = useMemo(
    () => new Map(currentGraph.nodes.map((n) => [n.node_id, n])),
    [currentGraph.nodes],
  );

  const positions = useMemo(
    () => layout(currentGraph.nodes, currentGraph.edges),
    [currentGraph.nodes, currentGraph.edges],
  );

  const highlightedEdges = useMemo(
    () => cycleEdgeIds(currentGraph, validation.cycles),
    [currentGraph, validation.cycles],
  );

  const rfNodes: Node<PipeNetNode>[] = useMemo(
    () =>
      currentGraph.nodes.map((n) => ({
        id: n.node_id,
        type: 'pipeNet',
        position: positions.get(n.node_id) ?? { x: n.x, y: n.y },
        data: n,
      })),
    [currentGraph.nodes, positions],
  );

  const rfEdges: Edge<{ isCycle: boolean }>[] = useMemo(
    () =>
      currentGraph.edges
        .filter((e) => nodeById.has(e.from_node_id) && nodeById.has(e.to_node_id))
        .map((e) => ({
          id: e.edge_id,
          source: e.from_node_id,
          target: e.to_node_id,
          type: 'pipeNet',
          data: { isCycle: highlightedEdges.has(e.edge_id) },
        })),
    [currentGraph.edges, nodeById, highlightedEdges],
  );

  const handleImport = () => {
    try {
      const parsed = deserialize(jsonText);
      setImportError(null);
      if (onImport) {
        onImport(parsed);
      } else {
        setImportedGraph(parsed);
      }
    } catch (err) {
      setImportError(err instanceof Error ? err.message : '导入失败');
    }
  };

  const nodeColumns: StrictColumns<PipeNetNode> = [
    {
      title: 'tag',
      dataIndex: 'tag_number',
      width: 120,
      render: (v: string) => (
        <span style={{ fontFamily: 'var(--font-mono, monospace)' }}>{v}</span>
      ),
    },
    { title: '名称', dataIndex: 'label' },
    {
      title: '类型',
      dataIndex: 'kind',
      width: 100,
      render: (k: PipeNetNode['kind']) => (
        <Tag color={NODE_KIND_COLOR[k]}>{NODE_KIND_LABEL[k]}</Tag>
      ),
    },
    { title: 'x', dataIndex: 'x', width: 60 },
    { title: 'y', dataIndex: 'y', width: 60 },
  ];

  const edgeColumns: StrictColumns<PipeNetEdge> = [
    {
      title: 'pipe_no',
      dataIndex: 'pipe_no',
      width: 120,
      render: (v: string) => (
        <span style={{ fontFamily: 'var(--font-mono, monospace)' }}>{v}</span>
      ),
    },
    {
      title: 'from',
      dataIndex: 'from_node_id',
      width: 140,
      render: (id: string) => nodeById.get(id)?.tag_number ?? id,
    },
    {
      title: 'to',
      dataIndex: 'to_node_id',
      width: 140,
      render: (id: string) => nodeById.get(id)?.tag_number ?? id,
    },
  ];

  return (
    <div data-testid="pipe-net-topology-page">
      <PageHeader
        title="PIPE_NET 拓扑"
        module="PIPE_NET"
        actions={
          <Space>
            <Button data-testid="pipe-net-validate">校验</Button>
            <Button
              type="primary"
              data-testid="pipe-net-export"
              onClick={() => {
                onExport?.(currentGraph);
                setJsonText(serialize(currentGraph));
              }}
            >
              导出
            </Button>
          </Space>
        }
      />

      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Card title="拓扑画布（reactflow）" size="small">
          {currentGraph.nodes.length === 0 ? (
            <Empty description="无节点" />
          ) : (
            <div
              data-testid="pipe-net-canvas"
              style={{ width: '100%', height: 360, background: 'var(--surface-bg-2, #F5F5F5)' }}
            >
              <ReactFlow
                nodes={rfNodes}
                edges={rfEdges}
                nodeTypes={nodeTypes}
                edgeTypes={edgeTypes}
                fitView
                nodesDraggable={false}
                nodesConnectable={false}
                elementsSelectable={false}
              >
                <Background />
                <Controls showInteractive={false} />
              </ReactFlow>
            </div>
          )}
        </Card>

        <Card title="序列化（JSON）" size="small">
          <Space direction="vertical" size={8} style={{ width: '100%' }}>
            <Input.TextArea
              data-testid="pipe-net-json-input"
              rows={4}
              value={jsonText}
              placeholder="点击「导出」生成 JSON，或粘贴 JSON 后点「导入」"
              onChange={(e) => setJsonText(e.target.value)}
            />
            <Space>
              <Button size="small" onClick={() => setJsonText(serialize(currentGraph))}>
                生成 JSON
              </Button>
              <Button size="small" data-testid="pipe-net-import" onClick={handleImport}>
                导入
              </Button>
            </Space>
            {importError && (
              <Alert
                type="error"
                message={`导入失败：${importError}`}
                data-testid="pipe-net-import-error"
              />
            )}
          </Space>
        </Card>

        {validation.orphans.length > 0 && (
          <Alert
            type="warning"
            message={`孤立节点 ${validation.orphans.length} 个：${validation.orphans.join(', ')}`}
            data-testid="pipe-net-warning-orphans"
          />
        )}
        {validation.duplicate_tags.length > 0 && (
          <Alert
            type="error"
            message={`重复 tag ${validation.duplicate_tags.length} 个：${validation.duplicate_tags.join(', ')}`}
            data-testid="pipe-net-warning-dup"
          />
        )}
        {validation.cycles.length > 0 && (
          <Alert
            type="error"
            message={`检测到环路 ${validation.cycles.length} 个：${validation.cycles
              .map((c) => c.join(' → '))
              .join('；')}`}
            data-testid="pipe-net-warning-cycles"
          />
        )}

        <Card title={`节点 (${currentGraph.nodes.length})`} size="small">
          <Table<PipeNetNode>
            rowKey="node_id"
            columns={nodeColumns}
            dataSource={currentGraph.nodes}
            pagination={false}
            size="small"
          />
        </Card>

        <Card title={`管道边 (${currentGraph.edges.length})`} size="small">
          <Table<PipeNetEdge>
            rowKey="edge_id"
            columns={edgeColumns}
            dataSource={currentGraph.edges}
            pagination={false}
            size="small"
          />
        </Card>

        <Typography.Text type="secondary">
          完整版：reactflow 画布 + dagre 自动布局 + 环路检测高亮 + JSON 序列化导出/导入。
        </Typography.Text>
      </Space>
    </div>
  );
}

export default PipeNetTopologyPage;
