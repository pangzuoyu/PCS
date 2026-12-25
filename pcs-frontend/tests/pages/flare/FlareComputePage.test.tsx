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
      relief_mass_flow_kgs: 10,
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

  it('未选项目时计算报错，不发请求', async () => {
    render(<FlareComputePage projectId={null} workspaceId={null} />);
    fireEvent.click(screen.getByTestId('flare-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('flare-error').textContent).toContain('请先在顶栏选择项目'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
