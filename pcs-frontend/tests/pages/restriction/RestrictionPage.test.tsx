/**
 * RestrictionPage —— 三 Tab：限流装置计算 / 排污孔板 Sizing / HEM。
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

import { RestrictionPage } from '../../../src/pages/restriction/RestrictionPage';

const streams = [
  { stream_id: 'stream-1', stream_name: 'FEED-101' },
  { stream_id: 'stream-2', stream_name: 'FEED-102' },
];

const restrictionResp = {
  restriction_result_id: 'rr-1',
  tag_number: 'RES-001',
  device_type: 'ORIFICE',
  C_discharge: 0.61,
  beta_ratio: 0.5,
  epsilon: null,
  delta_P_pa: 50000,
  choked: false,
  flashing: false,
  P_sat_pa: null,
  vapor_fraction_at_outlet: 0,
  model_used: 'ISO5167_ORIFICE',
  standard_profile_code: 'ISO-5167',
  record_hash: 'hash-rr-1',
  outlet_stream_id: 'stream-3',
};

const drainResp = {
  orifice_diameter_m: 0.02,
  orifice_area_m2: 0.000314,
  beta_ratio: 0.2,
  ftp_factor: 1.02,
  y_cr_sqrt: 0.68,
  critical_pressure_ratio: 0.528,
  actual_pressure_ratio: 0.5,
  is_choked: true,
  iterations: 5,
  converged: true,
  residual_kg_s: 1e-7,
  formula_ref: { sizing: 'API520_DRAIN_ORIFICE' },
  ftp_family: 'GBT308',
  results_by_family: {
    GBT308: {
      ftp_family: 'GBT308',
      orifice_diameter_m: 0.02,
      orifice_area_m2: 0.000314,
      beta_ratio: 0.2,
      ftp_factor: 1.02,
      y_cr_sqrt: 0.68,
      critical_pressure_ratio: 0.528,
      actual_pressure_ratio: 0.5,
      is_choked: true,
      iterations: 5,
      converged: true,
      residual_kg_s: 1e-7,
    },
  },
};

const hemCalc = {
  G_hem_kg_s: 0.16,
  rho_hem_kg_m3: 9.1,
  F_t: 10.5,
  x_vapor_outlet: 0.1,
};

const hemSaved = {
  id: 'hem-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'HEM-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-hem-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...hemCalc,
};

function routeGet(url: string) {
  if (url.endsWith('/streams')) {
    return Promise.resolve({ data: streams });
  }
  return Promise.resolve({
    data: { items: [], total: 0, skip: 0, limit: 50 },
  });
}

function activeDropdown(): HTMLElement {
  const dd = Array.from(document.querySelectorAll('.ant-select-dropdown')).find(
    (d) => !d.className.includes('ant-select-dropdown-hidden'),
  );
  if (!dd) throw new Error('没有打开的下拉');
  return dd as HTMLElement;
}

describe('RestrictionPage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockImplementation(routeGet);
  });

  it('Tab1：未选源物流提示；选择后 POST /restriction/calculate 展示结果', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: restrictionResp });
    render(<RestrictionPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('restriction-calc-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('restriction-calc-error').textContent).toContain(
        '请选择源物流',
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();

    await waitFor(() =>
      expect(apiMocks.get).toHaveBeenCalledWith('/projects/proj-1/streams', {
        params: {},
      }),
    );

    const selector = screen
      .getByTestId('restriction-calc-source-stream')
      .closest('.ant-select')
      ?.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    const dropdown = activeDropdown();
    fireEvent.click(
      within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement,
    );

    fireEvent.click(screen.getByTestId('restriction-calc-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('restriction-calc-result-card').textContent,
      ).toContain('hash-rr-1'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/restriction/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      source_stream_id: 'stream-1',
    });
  });

  it('Tab2：排污孔板 sizing POST /drain-orifice/size 展示公式族表', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: drainResp });
    render(<RestrictionPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('排污孔板 Sizing'));
    await waitFor(() =>
      expect(screen.getByTestId('drain-orifice-panel')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('drain-orifice-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('drain-orifice-family-table')).toBeTruthy(),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/restriction/drain-orifice/size',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      inlet_pressure_kpa: 1000,
      outlet_pressure_kpa: 500,
    });
  });

  it('Tab3：HEM 计算 / 保存 / 提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: hemCalc });
    apiMocks.post.mockResolvedValueOnce({ data: hemSaved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<RestrictionPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('HEM'));
    await waitFor(() =>
      expect(screen.getByTestId('restriction-hem-panel')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('restriction-hem-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('restriction-hem-result-card').textContent,
      ).toContain('G_hem'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/restriction/hem/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'HEM-001',
      Cd: 0.6,
      x_vapor_outlet: 0.1,
    });

    fireEvent.click(screen.getByTestId('restriction-hem-save'));
    await waitFor(() =>
      expect(apiMocks.post.mock.calls[1][0]).toBe('/restriction/hem/results'),
    );
    await waitFor(() =>
      expect(
        screen.getByTestId('restriction-hem-save-status').textContent,
      ).toContain('已保存'),
    );

    fireEvent.click(screen.getByTestId('restriction-hem-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/RestrictionHemResult/hem-1/submit-approval',
    );
  });

  it('Tab1：位号不符合设备编号模板时拦截计算', async () => {
    const fmt = {
      separator: '',
      segments: [
        { key: 'equipment_class', type: 'enum', position: 1, length: 1, values: ['T'], required: true },
        { key: 'unit_class', type: 'enum', position: 2, length: 1, values: ['1'], required: true },
        { key: 'unit_serial', type: 'free_text', position: 3, length: 1, regex: '[0-9]', required: true },
        { key: 'serial_no', type: 'free_text', position: 4, length: 2, regex: '(?:0[1-9]|[1-9][0-9])', required: true },
        { key: 'same_equipment_no', type: 'enum', position: 5, length: 1, values: ['A'], required: false },
      ],
    };
    apiMocks.get.mockImplementation((url: string) => {
      if (url.endsWith('/equipment-code-configs')) {
        return Promise.resolve({
          data: [
            {
              config_id: 'c-1',
              project_id: 'proj-1',
              source_template_id: null,
              config_name: 'DEFAULT',
              format_definition_json: fmt,
              snapshot_json: null,
              status: 'PUBLISHED',
            },
          ],
        });
      }
      return routeGet(url);
    });
    render(<RestrictionPage projectId="proj-1" workspaceId="ws-1" />);

    await waitFor(() =>
      expect(screen.getByText(/设备编号不符合模板/)).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('restriction-calc-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('restriction-calc-error').textContent).toContain(
        '设备编号不符合模板',
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();

    fireEvent.change(screen.getByTestId('restriction-calc-tag'), {
      target: { value: 'T1001A' },
    });
    const selector = screen
      .getByTestId('restriction-calc-source-stream')
      .closest('.ant-select')
      ?.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    const dropdown = activeDropdown();
    fireEvent.click(
      within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement,
    );
    apiMocks.post.mockResolvedValueOnce({ data: restrictionResp });
    fireEvent.click(screen.getByTestId('restriction-calc-calculate'));
    await waitFor(() => {
      expect(apiMocks.post).toHaveBeenCalledTimes(1);
      expect(apiMocks.post.mock.calls[0][1]).toMatchObject({ tag_number: 'T1001A' });
    });
  });
});
