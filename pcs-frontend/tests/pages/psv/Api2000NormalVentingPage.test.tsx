/**
 * Api2000NormalVentingPage — 两个 Tab：正常/热呼吸 与 润湿面积。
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

import {
  NormalVentingPanel,
  WettedAreaPanel,
} from '../../../src/pages/psv/Api2000NormalVentingPage';

const normalCalc = {
  normal_inbreathing_m3_h: 9.4,
  normal_outbreathing_m3_h: 53.5,
  thermal_inbreathing_m3_h: 30,
  thermal_inbreathing_table_m3_h: 29.1,
  thermal_inbreathing_best_fit_m3_h: 30.6,
  thermal_inbreathing_selected_m3_h: 30,
  thermal_outbreathing_m3_h: 30,
  thermal_outbreathing_table_m3_h: 29.1,
  thermal_outbreathing_selected_m3_h: 30,
  total_normal_inbreathing_m3_h: 39.4,
  total_normal_outbreathing_m3_h: 83.5,
  total_normal_venting_m3_h: 83.5,
  total_normal_venting_basis: 'outbreathing',
  formula_ref: { normal_inbreathing: 'API2000_5.2.2' },
};

const wettedCalc = {
  wetted_area_m2: 42.5,
  shell_wetted_area_m2: 45.2,
  head_wetted_area_m2: 9.05,
  wetted_to_9140_m2: 33.9,
  total_75pct_m2: 40.7,
  sphere_55pct_m2: null,
  method: 'API2000_GEOMETRY',
  formula_ref: { shell: 'API2000_GEOMETRY_SHELL' },
};

function meta(id: string, tag: string, hash: string) {
  return {
    id,
    project_id: 'proj-1',
    workspace_id: 'ws-1',
    tag_number: tag,
    sign_status: 'DRAFT',
    record_hash: hash,
    created_at: '2026-12-30T00:00:00Z',
    updated_at: '2026-12-30T00:00:00Z',
  };
}

describe('Api2000NormalVentingPage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('正常呼吸面板：计算/保存', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: normalCalc });
    apiMocks.post.mockResolvedValueOnce({
      data: { ...meta('nv-1', 'NV-001', 'hash-nv-1'), ...normalCalc },
    });
    render(<NormalVentingPanel projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('api2000-normal-venting-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-normal-venting-result-card').textContent,
      ).toContain('outbreathing'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/psv/api2000-normal-venting/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      tag_number: 'NV-001',
    });

    fireEvent.click(screen.getByTestId('api2000-normal-venting-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe(
      '/psv/api2000-normal-venting/results',
    );
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-normal-venting-save-status').textContent,
      ).toContain('已保存'),
    );
  });

  it('润湿面积面板：独立计算/保存与提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: wettedCalc });
    apiMocks.post.mockResolvedValueOnce({
      data: { ...meta('wa-1', 'WA-001', 'hash-wa-1'), ...wettedCalc },
    });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<WettedAreaPanel projectId="proj-1" workspaceId="ws-1" />);

    expect(screen.getByTestId('api2000-wetted-area-panel')).toBeTruthy();
    fireEvent.click(screen.getByTestId('api2000-wetted-area-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-wetted-area-result-card').textContent,
      ).toContain('API2000_GEOMETRY'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/psv/api2000-wetted-area/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      tank_type: 'HORIZONTAL',
      diameter_mm: 2400,
      head_type: 'FLAT',
    });

    fireEvent.click(screen.getByTestId('api2000-wetted-area-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psv/api2000-wetted-area/calculate',
      '/psv/api2000-wetted-area/results',
      '/records/Api2000WettedAreaResult/wa-1/submit-approval',
    ]);
  });

  it('缺工作区 ⇒ 报错且不发请求', async () => {
    render(<NormalVentingPanel projectId="proj-1" workspaceId={null} />);
    fireEvent.click(screen.getByTestId('api2000-normal-venting-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('api2000-normal-venting-error').textContent,
      ).toContain('请先选择项目和工作区'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
