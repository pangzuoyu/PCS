/**
 * PumpComputePage — 接入后端 /pump/calc-chain 回归测试。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

const scopeState = vi.hoisted(() => ({
  projectId: 'proj-1' as string | null,
  workspaceId: 'ws-1' as string | null,
}));

vi.mock('../../../src/api/client', () => ({
  api: {
    get: apiMocks.get,
    post: apiMocks.post,
  },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: scopeState.projectId,
    workspaceId: scopeState.workspaceId,
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

import { PumpComputePage } from '../../../src/pages/pump/PumpComputePage';

const streams = [
  {
    stream_id: 's-1',
    tag_number: 'FEED-101',
    sign_status: 'CHECKED',
    temp: 25,
    press: 0.2,
    mass_flow: 36000,
    liquid_density: 1000,
    liquid_viscosity_dynamic: 0.001,
  },
];

describe('PumpComputePage — 后端计算链路', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
    apiMocks.post.mockResolvedValue({
      data: {
        pump_result_id: 'pr-1',
        outlet_stream_id: 'os-1',
        record_hash: 'hash-1',
        result: {
          selection: {
            pump_type: 'CENTRIFUGAL',
            api610_type: 'OH2',
            estimated_power_kw: 12.3,
            estimated_efficiency: 0.7,
          },
          npsha: { npsha_m: 5.5, margin_m: 3.0, margin_pct: 120 },
          operating_point: {
            flow_m3_s: 0.0333,
            head_m: 30,
            efficiency: 0.7,
            npshr_m: 2.5,
          },
          overall_confidence: 'HIGH',
          overall_check_result: 'PASS',
          overall_check_result_reason: null,
          suction_chain: {
            total_dp_pa: 1000,
            friction_factor: 0.02,
            total_K: 1.95,
          },
          discharge_chain: {
            total_dp_pa: 5000,
            friction_factor: 0.02,
            total_K: 5.35,
          },
        },
      },
    });
  });

  it('选择物流后点击计算调用 /pump/calc-chain，并携带管件与曲线', async () => {
    render(<PumpComputePage streams={streams} />);

    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown)
      .getByText('FEED-101')
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);

    fireEvent.click(screen.getByTestId('pump-calculate'));

    await waitFor(() => {
      expect(apiMocks.post).toHaveBeenCalledTimes(1);
    });

    const [url, body] = apiMocks.post.mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/pump/calc-chain');
    expect(body.project_id).toBe('proj-1');
    expect(body.workspace_id).toBe('ws-1');
    expect(body.source_stream_id).toBe('s-1');

    const suction = body.suction_pipe_chain as {
      segments: Array<{ fittings: Array<{ type: string; quantity: number }> }>;
    };
    const discharge = body.discharge_pipe_chain as {
      segments: Array<{ fittings: Array<{ type: string; quantity: number }> }>;
    };
    expect(suction.segments[0].fittings).toEqual(
      expect.arrayContaining([
        { type: 'elbow_90', quantity: 2 },
        { type: 'valve_gate', quantity: 1 },
      ]),
    );
    expect(discharge.segments[0].fittings).toEqual(
      expect.arrayContaining([
        { type: 'elbow_90', quantity: 3 },
        { type: 'valve_check', quantity: 1 },
        { type: 'valve_gate', quantity: 1 },
      ]),
    );

    const curve = body.pump_curve as {
      points: Array<{ flow_m3_s: number }>;
    };
    expect(curve.points.length).toBeGreaterThanOrEqual(2);
    expect(curve.points[0].flow_m3_s).toBeLessThan(
      curve.points[curve.points.length - 1].flow_m3_s,
    );

    await waitFor(() => {
      expect(screen.getByTestId('pump-result-npsh').textContent).toContain('5.5');
    });
    expect(screen.getByTestId('pump-result-npsh-required').textContent).toContain('2.5');
    expect(screen.getByTestId('pump-result-check').textContent).toContain('PASS');
  });

  it('保存与提交校审：调用 /pump/results 后提交通用记录审批', async () => {
    apiMocks.post.mockImplementation(async (url: string) => {
      if (url === '/pump/calc-chain') {
        return {
          data: {
            result: {
              selection: { pump_type: 'CENTRIFUGAL', estimated_power_kw: 12.3 },
              npsha: { npsha_m: 5.5, margin_m: 3.0 },
              operating_point: { npshr_m: 2.5 },
              overall_check_result: 'PASS',
              overall_check_result_reason: null,
            },
          },
        };
      }
      if (url === '/pump/results') {
        return {
          data: {
            pump_result_id: 'pr-1',
            outlet_stream_id: 'os-1',
            record_hash: 'hash-1',
            sign_status: 'DRAFT',
            result: {},
          },
        };
      }
      if (url === '/records/PumpResult/pr-1/submit-approval') {
        return {
          data: {
            record_type: 'PumpResult',
            record_id: 'pr-1',
            from_status: 'DRAFT',
            to_status: 'IN_APPROVAL',
            approval_step: 1,
            approval_depth: 1,
            approval_role: 'CHECKER',
          },
        };
      }
      throw new Error(`unexpected ${url}`);
    });

    render(<PumpComputePage streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown)
      .getByText('FEED-101')
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.click(screen.getByTestId('pump-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pump-save') as HTMLButtonElement).disabled).toBe(false);
    });

    fireEvent.click(screen.getByTestId('pump-save'));
    await waitFor(() => {
      expect(screen.getByTestId('pump-save-status').textContent).toContain('已保存');
    });
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/pump/calc-chain',
      '/pump/results',
    ]);

    fireEvent.click(screen.getByTestId('pump-submit-review'));
    await waitFor(() => {
      expect(screen.getByTestId('pump-save-status').textContent).toContain('已提交校审');
    });
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/pump/calc-chain',
      '/pump/results',
      '/records/PumpResult/pr-1/submit-approval',
    ]);
  });

  it('缺少项目 / 工作区上下文时不调用后端并提示错误', async () => {
    scopeState.projectId = null;
    scopeState.workspaceId = null;
    try {
      render(<PumpComputePage streams={streams} />);
      const selector = document.querySelector('.ant-select-selector') as HTMLElement;
      fireEvent.mouseDown(selector);
      await waitFor(() => {
        expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
      });
      const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
      const option = within(dropdown)
        .getByText('FEED-101')
        .closest('.ant-select-item') as HTMLElement;
      fireEvent.click(option);
      fireEvent.click(screen.getByTestId('pump-calculate'));
      await waitFor(() => {
        expect(screen.getByTestId('pump-error').textContent).toContain('缺少项目');
      });
      expect(apiMocks.post).not.toHaveBeenCalled();
    } finally {
      scopeState.projectId = 'proj-1';
      scopeState.workspaceId = 'ws-1';
    }
  });
});
