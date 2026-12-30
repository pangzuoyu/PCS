/** FlareComputePage — 计算不落库、保存与提交校审。 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { FlareComputePage } from '../../../src/pages/flare/FlareComputePage';

const calcResponse = {
  diameter_m: 0.5,
  area_m2: 0.19635,
  actual_mach: 0.5,
  mass_flux_kgs_m2: 50.93,
  velocity_m_s: 200,
  sound_speed_m_s: 400,
  gas_density_kg_m3: 1.019,
  formula_ref: 'API 521 §5.5',
  project_id: 'proj-1',
  standard_profile_code: 'API_521',
};
const savedResponse = {
  id: 'flare-1',
  record_hash: 'hash-f1',
  tag_number: 'FLARE-01',
  sign_status: 'DRAFT',
  calc_type: 'HEADER_SIZING',
};

describe('FlareComputePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('计算只算不落库 ⇒ 保存调 /flare/results ⇒ 提交校审调 submit-approval', async () => {
    apiMocks.post
      .mockResolvedValueOnce({ data: calcResponse })
      .mockResolvedValueOnce({ data: savedResponse })
      .mockResolvedValueOnce({
        data: { record_type: 'FlareSystemResult', record_id: 'flare-1' },
      });
    render(<FlareComputePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-result-card').textContent).toContain('API 521 §5.5'),
    );
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    const [calcUrl, calcBody] = apiMocks.post.mock.calls[0] as [
      string,
      Record<string, unknown>,
    ];
    expect(calcUrl).toBe('/flare/header-sizing');
    expect(calcBody).toMatchObject({
      project_id: 'proj-1',
      standard_profile_code: 'API_521',
      calculation_mode: 'exact',
      exact_pipe_inner_diameter_mm: 500,
    });

    fireEvent.click(screen.getByTestId('flare-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    const [saveUrl, saveBody] = apiMocks.post.mock.calls[1] as [
      string,
      Record<string, unknown>,
    ];
    expect(saveUrl).toBe('/flare/results');
    expect(saveBody).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'FLARE-01',
      standard_profile_code: 'API_521',
      calc_type: 'HEADER_SIZING',
      sign_status: 'DRAFT',
      header_diameter_mm: 500,
      header_mach: 0.5,
    });
    await waitFor(() =>
      expect(screen.getByTestId('flare-save-status').textContent).toContain('已保存'),
    );
    expect(screen.getByTestId('flare-save')).toBeDisabled();

    fireEvent.click(screen.getByTestId('flare-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/FlareSystemResult/flare-1/submit-approval',
    );
    await waitFor(() =>
      expect(screen.getByTestId('flare-save-status').textContent).toContain('已提交校审'),
    );
  });

  it('自动取值调 /flare/auto-fill，展示来源与告警并回填计算输入', async () => {
    apiMocks.post
      .mockResolvedValueOnce({
        data: {
          project_id: 'proj-1',
          stream: null,
          warnings: ['未取得气体分子量'],
          fields: {
            pipe_inner_diameter_mm: {
              key: 'pipe_inner_diameter_mm',
              value: 600,
              source: 'BEDD',
              source_path: 'flare.header_inner_diameter',
              label: '总管内径',
              unit: 'mm',
              overridable: true,
            },
            std_gas_flow_sm3_d: {
              key: 'std_gas_flow_sm3_d',
              value: 2400000,
              source: 'BEDD',
              source_path: 'flare.flare_flow',
              label: '最大泄放气量',
              unit: 'Sm³/d',
              overridable: true,
            },
          },
        },
      })
      .mockResolvedValueOnce({ data: calcResponse });
    render(<FlareComputePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.change(screen.getByTestId('flare-stream-id'), {
      target: { value: 'stream-1' },
    });
    fireEvent.click(screen.getByTestId('flare-auto-fill'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-auto-fill-warnings').textContent).toContain(
        '未取得气体分子量',
      ),
    );
    const [url, body] = apiMocks.post.mock.calls[0] as [
      string,
      Record<string, unknown>,
    ];
    expect(url).toBe('/flare/auto-fill');
    expect(body).toMatchObject({
      project_id: 'proj-1',
      stream_id: 'stream-1',
      standard_profile_code: 'API_521',
    });
    expect(screen.getByText(/总管内径=600 mm · BEDD/)).toBeTruthy();

    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      calculation_mode: 'exact',
      exact_pipe_inner_diameter_mm: 600,
      exact_std_gas_flow_sm3_d: 2400000,
    });
  });

  it('未选项目时计算报错，不发请求', async () => {
    render(<FlareComputePage projectId={null} workspaceId={null} />);
    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-error').textContent).toContain('请先在顶栏选择项目'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });

  it('扩散页签调用 /flare/dispersion 并展示精确结果', async () => {
    const dispersionResponse = {
      project_id: 'proj-1',
      standard_profile_code: 'API_521',
      calculation_mode: 'exact',
      formula_ref: 'WS-CA-PR-026 Rev.1 / API 931 Ch.6',
      exact: { concentration_g_m3: 17.382344, plume_rise_m: 9.842614 },
    };
    apiMocks.post
      .mockResolvedValueOnce({ data: dispersionResponse })
      .mockResolvedValueOnce({
        data: { ...savedResponse, calc_type: 'DISPERSION', id: 'flare-disp-1' },
      })
      .mockResolvedValueOnce({
        data: { record_type: 'FlareSystemResult', record_id: 'flare-disp-1' },
      });
    render(<FlareComputePage projectId="proj-1" workspaceId="ws-1" />);
    fireEvent.click(screen.getByRole('tab', { name: '扩散' }));
    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-result-card').textContent).toContain('WS-CA-PR-026'),
    );
    const [url, body] = apiMocks.post.mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/flare/dispersion');
    expect(body).toMatchObject({
      project_id: 'proj-1',
      calculation_mode: 'exact',
      exact_atmospheric_pressure_mbar: 1013,
      exact_stack_diameter_m: 0.254,
      exact_stability_class: 'D',
    });
    expect(screen.getByTestId('flare-save')).not.toBeDisabled();
    fireEvent.click(screen.getByTestId('flare-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    const [saveUrl, saveBody] = apiMocks.post.mock.calls[1] as [
      string,
      Record<string, unknown>,
    ];
    expect(saveUrl).toBe('/flare/results');
    expect(saveBody).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'FLARE-01',
      standard_profile_code: 'API_521',
      calc_type: 'DISPERSION',
      sign_status: 'DRAFT',
      input_json: body,
      output_json: dispersionResponse,
    });
    await waitFor(() =>
      expect(screen.getByTestId('flare-save-status').textContent).toContain('已保存'),
    );
    fireEvent.click(screen.getByTestId('flare-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/FlareSystemResult/flare-disp-1/submit-approval',
    );
  });

  it('噪声页签调用 /flare/noise 并展示精确结果', async () => {
    const noiseResponse = {
      project_id: 'proj-1',
      standard_profile_code: 'API_521',
      calculation_mode: 'exact',
      formula_ref: 'WS-CA-PR-033 (Flare Noise Prediction)',
      sound_pressure_level_dbA: 97.8554054,
      exact: { sound_power_total_db: 148.7057219 },
    };
    apiMocks.post
      .mockResolvedValueOnce({ data: noiseResponse })
      .mockResolvedValueOnce({
        data: { ...savedResponse, calc_type: 'NOISE', id: 'flare-noise-1' },
      });
    render(<FlareComputePage projectId="proj-1" workspaceId="ws-1" />);
    fireEvent.click(screen.getByRole('tab', { name: '噪声' }));
    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-result-card').textContent).toContain('WS-CA-PR-033'),
    );
    const [url, body] = apiMocks.post.mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/flare/noise');
    expect(body).toMatchObject({
      project_id: 'proj-1',
      calculation_mode: 'exact',
      exact_flare_height_ft: 200,
      exact_flare_gas_mass_lbm_h: 208400,
      exact_lhv_btu_lbm: 12153,
    });
    expect(screen.getByTestId('flare-save')).not.toBeDisabled();
    fireEvent.click(screen.getByTestId('flare-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    const [saveUrl, saveBody] = apiMocks.post.mock.calls[1] as [
      string,
      Record<string, unknown>,
    ];
    expect(saveUrl).toBe('/flare/results');
    expect(saveBody).toMatchObject({
      tag_number: 'FLARE-01',
      calc_type: 'NOISE',
      input_json: body,
      output_json: noiseResponse,
    });
  });
});
