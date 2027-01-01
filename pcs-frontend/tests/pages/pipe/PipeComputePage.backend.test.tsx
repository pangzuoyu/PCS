/**
 * PipeComputePage — 后端计算只算不落库，保存/提交校审链路回归测试。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: {
    get: apiMocks.get,
    post: apiMocks.post,
  },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: 'proj-1',
    workspaceId: 'ws-1',
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

import { PipeComputePage } from '../../../src/pages/pipe/PipeComputePage';

const pipeClasses = [
  { pipe_class_id: 'pc-1', code: 'ASME B31.3 / A106-B / Sch 40' },
];

const streams = [
  {
    stream_id: 's-1',
    stream_name: '新鲜进料',
    sign_status: 'CHECKED',
    phase: 'LIQUID' as const,
    temp: 25,
    press: 0.2,
    mass_flow: 36000,
    liquid_density: 1000,
    liquid_viscosity_dynamic: 0.001,
  },
];

const calcResult = {
  total_dp_pa: 1000,
  total_length_m: 10,
  total_K: 1,
  dp_per_segment_pa: [1000],
  need_two_phase: false,
  velocity_m_s: 2,
  reynolds: 100000,
  friction_factor: 0.02,
  flow_pattern: 'SINGLE',
  outlet_pressure_pa: 200000,
  pressure_gradient_kpa_m: 0.1,
  flow_regimes: ['TURBULENT'],
  check_result: 'PASS',
  check_result_reason: null,
  confidence: 'HIGH',
};

describe('PipeComputePage — 后端计算与保存/提交校审', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
  });

  it('计算调用 /pipe/calc-chain；保存调用 /pipe/results；提交调用通用记录审批', async () => {
    apiMocks.post.mockImplementation(async (url: string) => {
      if (url === '/pipe/calc-chain') {
        return { data: { result: calcResult } };
      }
      if (url === '/pipe/results') {
        return {
          data: {
            chain_result_id: 'cr-1',
            outlet_stream_id: 'os-1',
            record_hash: 'hash-1',
            sign_status: 'DRAFT',
            result: calcResult,
          },
        };
      }
      if (url === '/records/PipingResult/cr-1/submit-approval') {
        return {
          data: {
            record_type: 'PipingResult',
            record_id: 'cr-1',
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

    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    const selector = document.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => {
      expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
    });
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown)
      .getByText(/新鲜进料/)
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    fireEvent.change(screen.getByTestId('pipe-no-input'), {
      target: { value: 'P-101' },
    });
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    fireEvent.change(screen.getByTestId('pipe-elevation'), {
      target: { value: '12.5' },
    });
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));

    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pipe-save') as HTMLButtonElement).disabled).toBe(false);
    });
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual(['/pipe/calc-chain']);
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      segments: [{ elevation_change_m: 12.5 }],
    });

    fireEvent.click(screen.getByTestId('pipe-save'));
    await waitFor(() => {
      expect(screen.getByTestId('pipe-save-status').textContent).toContain('已保存');
    });
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/pipe/calc-chain',
      '/pipe/results',
    ]);

    fireEvent.click(screen.getByTestId('pipe-submit-review'));
    await waitFor(() => {
      expect(screen.getByTestId('pipe-save-status').textContent).toContain('已提交校审');
    });
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/pipe/calc-chain',
      '/pipe/results',
      '/records/PipingResult/cr-1/submit-approval',
    ]);
  });
});
