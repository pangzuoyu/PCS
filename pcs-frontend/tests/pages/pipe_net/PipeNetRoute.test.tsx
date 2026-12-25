import { describe, it, expect, beforeEach } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';

import { PipeNetRoute } from '../../../src/pages/routeWrappers';
import { readTopology, saveTopology } from '../../../src/pages/pipe_net/storage';
import type { PipeNetGraph } from '../../../src/types/pipeNet';

const graph: PipeNetGraph = {
  nodes: [
    { node_id: 'x1', tag_number: 'NEW-1', label: '新入口', kind: 'INLET', x: 0, y: 0 },
    { node_id: 'x2', tag_number: 'NEW-2', label: '新出口', kind: 'OUTLET', x: 30, y: 20 },
  ],
  edges: [{ edge_id: 'xe1', pipe_no: 'PX-1', from_node_id: 'x1', to_node_id: 'x2' }],
};

describe('PipeNetRoute — 拓扑本地持久化', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('导入后写入本地，重新进入路由自动恢复', () => {
    const { unmount } = render(<PipeNetRoute />);
    expect(document.querySelectorAll('[data-testid="pipe-net-node"]').length).toBe(0);
    fireEvent.change(screen.getByTestId('pipe-net-json-input'), {
      target: { value: JSON.stringify(graph) },
    });
    fireEvent.click(screen.getByTestId('pipe-net-import'));
    expect(document.querySelectorAll('[data-testid="pipe-net-node"]').length).toBe(2);
    expect(readTopology().nodes.map((n) => n.tag_number)).toEqual(['NEW-1', 'NEW-2']);
    unmount();

    render(<PipeNetRoute />);
    expect(document.querySelectorAll('[data-testid="pipe-net-node"]').length).toBe(2);
    expect(document.body.textContent).toContain('NEW-1');
  });

  it('本地存储损坏时回退为空图且不抛错', () => {
    window.localStorage.setItem('pcs.pipe_net.topology.v1', '{not-json');
    expect(readTopology()).toEqual({ nodes: [], edges: [] });
    saveTopology(graph);
    expect(readTopology()).toEqual(graph);
  });
});
