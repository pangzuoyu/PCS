/**
 * Api2000EmergencyPage — 手填润湿面积 / 几何块二选一、计算/保存/提交校审。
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

import { Api2000EmergencyPage } from '../../../src/pages/psv/Api2000EmergencyPage';

const calcManual = {
  wetted_area_m2: null,
  shell_wetted_area_m2: null,
  head_wetted_area_m2: null,
  wetted_to_9140_m2: null,
  total_75pct_m2: null,
  sphere_55pct_m2: null,
  wetted_area_method: null,
  wetted_area_formula_ref: null,
  required_relief_rate_w: 431920,
  required_relief_rate_m3_h: 0.432,
  air_equivalent_nm3_h: 1.555,
  scenario_used: 'FIRE',
  formula_used: 'API2000_EMERGENCY',
  imperial_conversion: null,
  relief_formula_ref: { scenario: 'FIRE', api: 'API2000' },
};

const calcGeo = {
  ...calcManual,
  wetted_area_m2: 42.5,
  shell_wetted_area_m2: 45.2,
  head_wetted_area_m2: 9.05,
  wetted_to_9140_m2: 33.9,
  total_75pct_m2: 40.7,
  wetted_area_method: 'API2000_GEOMETRY',
  wetted_area_formula_ref: { shell: 'API2000_GEOMETRY_SHELL' },
  formula_used: 'API2000_EMERGENCY_WITH_AREA',
};

describe('Api2000EmergencyPage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('手填润湿面积 ⇒ wetted_area 为 null；保存/提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcManual });
    apiMocks.post.mockResolvedValueOnce({
      data: {
        id: 'ae-1',
        project_id: 'proj-1',
        workspace_id: 'ws-1',
        tag_number: 'AE-001',
        sign_status: 'DRAFT',
        record_hash: 'hash-ae-1',
        created_at: '2026-12-30T00:00:00Z',
        updated_at: '2026-12-30T00:00:00Z',
        ...calcManual,
      },
    });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<Api2000EmergencyPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('api2000-emergency-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-emergency-result-card').textContent,
      ).toContain('API2000_EMERGENCY'),
    );
    const body = apiMocks.post.mock.calls[0][1];
    expect(body).toMatchObject({
      relief_wetted_area_m2: 10,
      wetted_area: null,
      scenario: 'FIRE',
      tag_number: 'AE-001',
    });

    fireEvent.click(screen.getByTestId('api2000-emergency-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psv/api2000-emergency/calculate',
      '/psv/api2000-emergency/results',
      '/records/Api2000EmergencyResult/ae-1/submit-approval',
    ]);
  });

  it('几何块模式 ⇒ 带 wetted_area 块且 relief_wetted_area_m2 为 null', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcGeo });
    render(<Api2000EmergencyPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('几何块计算'));
    await waitFor(() =>
      expect(screen.getByTestId('api2000-emergency-tank-type')).toBeTruthy(),
    );
    fireEvent.click(screen.getByTestId('api2000-emergency-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-emergency-result-card').textContent,
      ).toContain('API2000_EMERGENCY_WITH_AREA'),
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      relief_wetted_area_m2: null,
      wetted_area: {
        tank_type: 'HORIZONTAL',
        diameter_mm: 2400,
        shell_length_mm: 6000,
        elevation_mm: 0,
        head_type: 'FLAT',
        base_exposed_pct: 0,
      },
    });
  });

  it('保存 409 撞号 ⇒ 展示后端 message', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcManual });
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: { code: 'PSV_TAG_CONFLICT', message: '位号 AE-001 已存在' },
      },
    });
    render(<Api2000EmergencyPage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('api2000-emergency-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-emergency-result-card').textContent,
      ).toContain('API2000_EMERGENCY'),
    );
    fireEvent.click(screen.getByTestId('api2000-emergency-save'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-emergency-error').textContent,
      ).toContain('位号 AE-001 已存在'),
    );
  });
});
