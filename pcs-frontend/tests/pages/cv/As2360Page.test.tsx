/**
 * As2360Page —— 两 Tab（Limit / Sizing）各自计算 / 保存 / 提交校审。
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

import { As2360Page } from '../../../src/pages/cv/As2360Page';

const limitCalc = {
  orifice_diameter_in: 1.9685,
  is_limit_applicable: true,
  sonic_velocity_m_s: 300,
  critical_pressure_ratio: 0.528,
  actual_pressure_ratio: 0.5,
  is_choked: true,
  warning_message: null,
  formula_ref: { sonic_velocity: 'AS2360_SONIC_VELOCITY' },
};

const limitSaved = {
  id: 'al-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'AS2360L-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-al-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...limitCalc,
};

const sizingCalc = {
  beta_ratio: 0.5,
  expansion_factor: 0.95,
  reynolds_number: 100000,
  discharge_coefficient: 0.61,
  orifice_diameter_m: 0.05,
  orifice_diameter_mm: 50,
  orifice_diameter_in: 1.9685,
  pressure_loss_pa: 45000,
  pressure_loss_kpa: 45,
  max_velocity_m_s: 30,
  sonic_velocity_m_s: 300,
  pressure_ratio_t: 0.95,
  relative_tapping_l1: 1,
  relative_tapping_l2: 0.47,
  is_limit_applicable: true,
  critical_pressure_ratio: 0.528,
  is_choked: false,
  limits_checklist: { beta_range: 'OK' },
  iterations: 4,
  formula_ref: { sizing: 'AS2360_SIZING' },
};

const sizingSaved = {
  id: 'as-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'AS2360S-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-as-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...sizingCalc,
};

describe('As2360Page', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('Limit Tab：计算 / 保存 / 提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: limitCalc });
    apiMocks.post.mockResolvedValueOnce({ data: limitSaved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<As2360Page projectId="proj-1" workspaceId="ws-1" />);

    expect(screen.getByTestId('as2360-page')).toBeTruthy();
    fireEvent.click(screen.getByTestId('as2360-limit-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('as2360-limit-result-card').textContent,
      ).toContain('AS2360_SONIC_VELOCITY'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/cv/as-2360-limit/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'AS2360L-001',
    });

    fireEvent.click(screen.getByTestId('as2360-limit-save'));
    await waitFor(() =>
      expect(apiMocks.post.mock.calls[1][0]).toBe('/cv/as-2360-limit/results'),
    );
    await waitFor(() =>
      expect(screen.getByTestId('as2360-limit-save-status').textContent).toContain(
        '已保存',
      ),
    );

    fireEvent.click(screen.getByTestId('as2360-limit-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/As2360LimitResult/al-1/submit-approval',
    );
  });

  it('Sizing Tab：计算 / 保存 / 提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: sizingCalc });
    apiMocks.post.mockResolvedValueOnce({ data: sizingSaved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<As2360Page projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('Sizing 选型'));
    await waitFor(() => expect(screen.getByTestId('as2360-sizing-panel')).toBeTruthy());

    fireEvent.click(screen.getByTestId('as2360-sizing-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('as2360-sizing-result-card').textContent,
      ).toContain('AS2360_SIZING'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/cv/as-2360-sizing/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'AS2360S-001',
    });

    fireEvent.click(screen.getByTestId('as2360-sizing-save'));
    await waitFor(() =>
      expect(apiMocks.post.mock.calls[1][0]).toBe('/cv/as-2360-sizing/results'),
    );
    await waitFor(() =>
      expect(
        screen.getByTestId('as2360-sizing-save-status').textContent,
      ).toContain('已保存'),
    );

    fireEvent.click(screen.getByTestId('as2360-sizing-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/As2360SizingResult/as-1/submit-approval',
    );
  });
});
