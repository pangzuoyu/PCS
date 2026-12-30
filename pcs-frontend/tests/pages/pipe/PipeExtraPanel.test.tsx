/**
 * PipeExtraPanel（批 B 扩展计算）—— 6 组 Tab 可达 / 计算 / 保存 / 提交校审 /
 * 切 Tab 清结果 / 壁厚查许用应力 / 撞号 409 / 缺失上下文。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { PipeExtraPanel } from '../../../src/pages/pipe/PipeExtraPanel';

const emptyList = { items: [], total: 0, skip: 0, limit: 50 };

const lineCalc = {
  inner_diameter_mm: 100,
  friction_drop_kpa: 12.34,
  warnings: ['demo-warning'],
  formula_ref: { friction: 'Darcy' },
};

function savedLine(overrides: Record<string, unknown> = {}) {
  return {
    id: 'ls-1',
    project_id: 'proj-1',
    workspace_id: 'ws-1',
    tag_number: 'LS-001',
    sign_status: 'DRAFT',
    record_hash: 'hash-ls-1',
    created_at: '2026-12-30T00:00:00Z',
    ...lineCalc,
    ...overrides,
  };
}

function routeGet(url: string) {
  if (url === '/common/allowable-stress') {
    return Promise.resolve({
      data: {
        material: 'A106-GrB',
        temp_c: 100,
        stress_mpa: 117.9,
        source: 'GB150',
      },
    });
  }
  return Promise.resolve({ data: emptyList });
}

describe('PipeExtraPanel', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockImplementation(routeGet);
  });

  it('6 组 Tab 可达；单相管线计算 / 保存 / 提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: lineCalc });
    apiMocks.post.mockResolvedValueOnce({ data: savedLine() });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<PipeExtraPanel projectId="proj-1" workspaceId="ws-1" />);

    for (const t of [
      'piping',
      'eaton-cunliffe',
      'erosion',
      'sizing',
      'beggs',
      'wall',
    ]) {
      expect(screen.getByTestId(`pipe-extra-tab-${t}`)).toBeTruthy();
    }

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-result-table').textContent,
      ).toContain('12.3400'),
    );
    expect(screen.getByTestId('pipe-extra-line-sizing-warnings').textContent).toContain(
      'demo-warning',
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/pipe/line-sizing/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'LS-001',
      sign_status: 'DRAFT',
      fluid_phase: 'LIQUID',
      inlet_pressure_kpa: 500,
      roughness_m: 0.000046,
      schedule: 'STD',
      fittings_method: 'K',
      erosional_c_factor: 122,
      linked_to_previous: false,
    });

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-save'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-save-status').textContent,
      ).toContain('已保存'),
    );
    expect(apiMocks.post.mock.calls[1][0]).toBe('/pipe/line-sizing/results');
    expect(screen.getByTestId('pipe-extra-line-sizing-saved-info').textContent).toContain(
      'hash-ls-1',
    );
    expect(apiMocks.get).toHaveBeenCalledWith('/pipe/line-sizing/results', {
      params: { project_id: 'proj-1' },
    });

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/LineSizingResult/ls-1/submit-approval',
    );
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-save-status').textContent,
      ).toContain('已提交校审'),
    );
  });

  it('切换 Tab ⇒ 清空结果；Eaton 走 /pipe/eaton-holdup/calculate', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: lineCalc });
    apiMocks.post.mockResolvedValueOnce({
      data: { liquid_holdup_fraction: 0.1234, formula_ref: {} },
    });
    render(<PipeExtraPanel projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-line-sizing-result-table')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('pipe-extra-tab-eaton-cunliffe'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-eaton-holdup-panel')).toBeTruthy(),
    );
    fireEvent.click(screen.getByTestId('pipe-extra-eaton-holdup-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-eaton-holdup-result-table').textContent,
      ).toContain('0.1234'),
    );
    expect(apiMocks.post.mock.calls[1][0]).toBe('/pipe/eaton-holdup/calculate');

    fireEvent.click(screen.getByTestId('pipe-extra-tab-piping'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-line-sizing-panel')).toBeTruthy(),
    );
    expect(
      screen.queryByTestId('pipe-extra-line-sizing-result-table'),
    ).toBeNull();
  });

  it('串联管线 ⇒ 计算两段 / 保存两条记录 / 逐条提交校审', async () => {
    const seg = (inlet: number, outlet: number) => ({
      inlet_pressure_kpa: inlet,
      outlet_pressure_kpa: outlet,
      friction_drop_kpa: 20,
      formula_ref: {},
    });
    apiMocks.post.mockResolvedValueOnce({ data: [seg(500, 480), seg(480, 460)] });
    apiMocks.post.mockResolvedValueOnce({
      data: [
        {
          ...savedLine(),
          id: 'ch-1',
          tag_number: 'CH-001-01',
          chain_tag: 'CH-001',
          chain_index: 1,
          ...seg(500, 480),
        },
        {
          ...savedLine(),
          id: 'ch-2',
          tag_number: 'CH-001-02',
          chain_tag: 'CH-001',
          chain_index: 2,
          ...seg(480, 460),
        },
      ],
    });
    apiMocks.post.mockResolvedValue({ data: {} });
    render(<PipeExtraPanel projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('pipe-extra-piping-tabs-tab-linked-lines'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-linked-lines-panel')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('pipe-extra-linked-lines-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-linked-lines-result-1')).toBeTruthy(),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/pipe/line-sizing/chain/calculate',
    );
    const chainBody = apiMocks.post.mock.calls[0][1] as {
      tag_number: string;
      lines: Array<Record<string, unknown>>;
    };
    expect(chainBody.tag_number).toBe('CH-001');
    expect(chainBody.lines).toHaveLength(2);
    expect(chainBody.lines[0]).toMatchObject({
      fluid_phase: 'LIQUID',
      fittings_method: 'K',
    });

    fireEvent.click(screen.getByTestId('pipe-extra-linked-lines-save'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-linked-lines-save-status').textContent,
      ).toContain('已保存 2 条'),
    );
    expect(apiMocks.post.mock.calls[1][0]).toBe('/pipe/line-sizing/chain/results');

    fireEvent.click(screen.getByTestId('pipe-extra-linked-lines-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(4));
    expect(apiMocks.post.mock.calls.slice(2).map((c) => c[0])).toEqual([
      '/records/LinkedLineSizingResult/ch-1/submit-approval',
      '/records/LinkedLineSizingResult/ch-2/submit-approval',
    ]);
  });

  it('壁厚「查许用应力」填入 S_MPa 并随计算提交', async () => {
    apiMocks.post.mockResolvedValueOnce({
      data: {
        t_calc_mm: 1.25,
        t_nominal_mm: 1.6,
        schedule: 'SCH 40',
        formula_ref: {},
      },
    });
    render(<PipeExtraPanel projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('pipe-extra-tab-wall'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-wall-seamless-panel')).toBeTruthy(),
    );
    fireEvent.click(screen.getByTestId('pipe-extra-allowable-query'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-allowable-info').textContent).toContain(
        '117.9',
      ),
    );
    expect(apiMocks.get).toHaveBeenCalledWith('/common/allowable-stress', {
      params: { material: 'A106-GrB', temp_c: 100 },
      timeout: 15_000,
    });

    fireEvent.click(screen.getByTestId('pipe-extra-wall-seamless-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-wall-seamless-result-table').textContent,
      ).toContain('SCH 40'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/pipe/wall-thickness-seamless/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      S_MPa: 117.9,
      P_MPa: 1,
      D_mm: 114.3,
      E: 1,
      Y: 0.4,
      c_mm: 1,
    });
  });

  it('保存 409 撞号 ⇒ 展示后端 message', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: lineCalc });
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: { code: 'PIPE_TAG_CONFLICT', message: '位号 LS-001 已存在' },
      },
    });
    render(<PipeExtraPanel projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-extra-line-sizing-result-table')).toBeTruthy(),
    );
    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-save'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-error').textContent,
      ).toContain('位号 LS-001 已存在'),
    );
  });

  it('缺少工作区 ⇒ 报错且不发请求', async () => {
    render(<PipeExtraPanel projectId="proj-1" workspaceId={null} />);
    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-error').textContent,
      ).toContain('请先选择项目和工作区'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
