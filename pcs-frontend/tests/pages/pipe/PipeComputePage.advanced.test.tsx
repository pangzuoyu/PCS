/**
 * PipeComputePage 步骤③高级模式：原「扩展计算 → 单相管线」并入主页面，
 * 复用主页面物流/管径/长度/粗糙度/管件输入并直接调用 WS-CA-PR-001 单相管线接口。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: 'proj-1',
    workspaceId: 'ws-1',
    unitSystem: 'SI',
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

import { PipeComputePage } from '../../../src/pages/pipe/PipeComputePage';

const pipeClasses = [{ pipe_class_id: 'pc-1', code: 'ASME B31.3 / A106-B / Sch 40' }];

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

const lineCalc = {
  inner_diameter_mm: 100,
  friction_drop_kpa: 12.34,
  warnings: ['demo-warning'],
  formula_ref: { friction: 'Darcy' },
};

const savedLine = {
  id: 'ls-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'LS-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-ls-1',
  created_at: '2026-12-30T00:00:00Z',
  ...lineCalc,
};

const emptyList = { items: [], total: 0, skip: 0, limit: 50 };

async function selectStream() {
  const selector = document.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  await waitFor(() => expect(document.querySelector('.ant-select-dropdown')).toBeTruthy());
  const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
  const option = within(dropdown)
    .getByText(/新鲜进料/)
    .closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
}

describe('PipeComputePage 步骤③高级模式（单相管线）', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockImplementation(async (url: string) => {
      if (url === '/pipe/line-sizing/results') return { data: emptyList };
      return { data: emptyList };
    });
  });

  it('高级模式复用当前物流输入；计算 / 保存 / 提交校审走单相管线端点', async () => {
    apiMocks.post.mockImplementation(async (url: string) => {
      if (url === '/pipe/line-sizing/calculate') return { data: lineCalc };
      if (url === '/pipe/line-sizing/results') return { data: savedLine };
      if (url === '/records/LineSizingResult/ls-1/submit-approval') return { data: {} };
      throw new Error(`unexpected ${url}`);
    });

    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    await selectStream();
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));
    fireEvent.click(screen.getByTestId('pipe-advanced-mode'));

    await waitFor(() =>
      expect(screen.getByTestId('pipe-advanced-card')).toBeTruthy(),
    );
    expect(screen.getByTestId('pipe-extra-line-sizing-panel')).toBeTruthy();
    expect(screen.queryByTestId('pipe-calculate')).toBeNull();
    expect(screen.getByTestId('pipe-advanced-badge').textContent).toContain(
      'WS-CA-PR-001',
    );

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-result-table').textContent,
      ).toContain('12.3400'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/pipe/line-sizing/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      sign_status: 'DRAFT',
      fluid_phase: 'LIQUID',
      inlet_pressure_kpa: 301.325,
      viscosity_cp: 1,
      mass_flow_kg_h: 39600,
      density_kg_m3: 1000,
      straight_length_m: 100,
      roughness_m: 0.000046,
      schedule: 'STD',
      fittings_method: 'K',
      linked_to_previous: false,
      fittings: [],
    });
    expect(screen.getByTestId('pipe-extra-line-sizing-warnings').textContent).toContain(
      'demo-warning',
    );

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-save'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-save-status').textContent,
      ).toContain('已保存'),
    );
    expect(apiMocks.post.mock.calls[1][0]).toBe('/pipe/line-sizing/results');

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-submit-review'));
    await waitFor(() =>
      expect(
        screen.getByTestId('pipe-extra-line-sizing-save-status').textContent,
      ).toContain('已提交校审'),
    );
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/pipe/line-sizing/calculate',
      '/pipe/line-sizing/results',
      '/records/LineSizingResult/ls-1/submit-approval',
    ]);
  });

  it('从管道等级/管表映射 schedule、pipe_material 与 nominal_size_mm', async () => {
    apiMocks.post.mockImplementation(async (url: string) => {
      if (url === '/pipe/line-sizing/calculate') return { data: lineCalc };
      throw new Error(`unexpected ${url}`);
    });
    const mappedClasses = [
      {
        pipe_class_id: 'pc-1',
        code: 'A106-B Sch40',
        sch_series_json: { '100': 'Sch 40' },
        dn_series_json: { min: 15, max: 600 },
        material: 'A106-B',
        base_material: 'A106-B',
        material_standard: 'ASME B36.10',
      },
    ];
    render(<PipeComputePage pipeClasses={mappedClasses} streams={streams} />);
    await selectStream();
    fireEvent.click(screen.getByTestId('pipe-input-tab-geometry'));
    fireEvent.change(screen.getByTestId('pipe-elevation'), {
      target: { value: '12.5' },
    });
    fireEvent.click(screen.getByTestId('pipe-input-tab-design'));
    fireEvent.change(screen.getByTestId('pipe-design-margin'), {
      target: { value: '8' },
    });
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));
    fireEvent.click(screen.getByTestId('pipe-advanced-mode'));
    await waitFor(() =>
      expect(screen.getByTestId('pipe-advanced-card')).toBeTruthy(),
    );
    fireEvent.change(
      screen.getByTestId('pipe-extra-line-sizing-field-erosional_c_factor'),
      { target: { value: '100' } },
    );

    fireEvent.click(screen.getByTestId('pipe-extra-line-sizing-calculate'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalled());
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      schedule: 'SCH40',
      pipe_material: 'A106-B',
      nominal_size_mm: 100,
      inner_diameter_mm: 102.26,
      elevation_change_m: 12.5,
      design_margin_pct: 8,
      erosional_c_factor: 100,
      fittings_method: 'K',
    });
  });

  it('混相流核算时禁用高级模式（WS-CA-PR-001 仅支持单相）', async () => {
    const twoPhaseStreams = [
      {
        ...streams[0],
        phase: 'MIXED' as const,
      },
    ];
    render(<PipeComputePage pipeClasses={pipeClasses} streams={twoPhaseStreams} />);
    await selectStream();
    fireEvent.click(screen.getByText('③ 所选管径压降校核'));
    const checkbox = screen.getByRole('checkbox') as HTMLInputElement;
    expect(checkbox.disabled).toBe(true);
    expect(screen.queryByTestId('pipe-advanced-card')).toBeNull();
  });
});
