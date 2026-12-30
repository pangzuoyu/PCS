/**
 * BreathingValvePage — 计算 / 12" 回落能力不足 / 保存 / 提交校审 / 错误。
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

import { BreathingValvePage } from '../../../src/pages/psv/BreathingValvePage';

const venting = {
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
};

const calcOk = {
  ...venting,
  venting_formula_ref: { normal_inbreathing: 'API2000_5.2.2' },
  pressure_setting_pa: 900,
  vacuum_setting_pa: -200,
  recommended_size_inches: '4"',
  inbreath_capacity_m3h: 600,
  outbreath_capacity_m3h: 600,
  required_inbreath_m3h: 39.4,
  required_outbreath_m3h: 83.5,
  capacity_sufficient: true,
  valve_formula_ref: { sizing: 'API2000_SIZING' },
};

const calcFallback = {
  ...calcOk,
  recommended_size_inches: '12"',
  inbreath_capacity_m3h: 600,
  outbreath_capacity_m3h: 600,
  required_inbreath_m3h: 900,
  required_outbreath_m3h: 900,
  capacity_sufficient: false,
};

const saved = {
  id: 'bv-1',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'BV-001',
  sign_status: 'DRAFT',
  record_hash: 'hash-bv-1',
  created_at: '2026-12-30T00:00:00Z',
  updated_at: '2026-12-30T00:00:00Z',
  ...calcOk,
};

async function calculate(): Promise<void> {
  fireEvent.click(screen.getByTestId('breathing-valve-calculate'));
  await waitFor(() =>
    expect(
      screen.getByTestId('breathing-valve-result-card').textContent,
    ).toContain('API2000_SIZING'),
  );
}

describe('BreathingValvePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('计算只算不落库；保存 POST /psv/breathing-valve/results 并刷新列表', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockResolvedValueOnce({ data: saved });
    render(<BreathingValvePage projectId="proj-1" workspaceId="ws-1" />);

    await calculate();
    expect(screen.getByTestId('breathing-valve-capacity-sufficient')).toBeTruthy();
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/psv/breathing-valve/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'BV-001',
      tank_capacity_m3: 100,
      p_design_pa: 1000,
    });

    fireEvent.click(screen.getByTestId('breathing-valve-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/psv/breathing-valve/results');
    await waitFor(() =>
      expect(
        screen.getByTestId('breathing-valve-save-status').textContent,
      ).toContain('已保存'),
    );
    expect(
      screen.getByTestId('breathing-valve-saved-info').textContent,
    ).toContain('hash-bv-1');
    expect(apiMocks.get).toHaveBeenCalledWith('/psv/breathing-valve/results', {
      params: { project_id: 'proj-1' },
    });
  });

  it('12" 回落 ⇒ 显示能力不足标志', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcFallback });
    render(<BreathingValvePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('breathing-valve-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('breathing-valve-capacity-insufficient'),
      ).toBeTruthy(),
    );
    expect(
      screen.getByTestId('breathing-valve-capacity-insufficient').textContent,
    ).toContain('能力不足');
  });

  it('提交校审 ⇒ 自动保存后调 submit-approval', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockResolvedValueOnce({ data: saved });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<BreathingValvePage projectId="proj-1" workspaceId="ws-1" />);

    await calculate();
    const getsBeforeSubmit = apiMocks.get.mock.calls.length;
    fireEvent.click(screen.getByTestId('breathing-valve-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psv/breathing-valve/calculate',
      '/psv/breathing-valve/results',
      '/records/BreathingValveResult/bv-1/submit-approval',
    ]);
    // 保存后刷新一次 + 送审成功后再刷新一次（列表行状态变 IN_APPROVAL）
    await waitFor(() =>
      expect(apiMocks.get.mock.calls.length).toBeGreaterThanOrEqual(
        getsBeforeSubmit + 2,
      ),
    );
  });

  it('缺少工作区 ⇒ 报错且不发请求', async () => {
    render(<BreathingValvePage projectId="proj-1" workspaceId={null} />);
    fireEvent.click(screen.getByTestId('breathing-valve-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('breathing-valve-error').textContent).toContain(
        '请先选择项目和工作区',
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });

  it('保存 409 撞号 ⇒ 展示后端 message', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcOk });
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: { code: 'PSV_TAG_CONFLICT', message: '位号 BV-001 已存在' },
      },
    });
    render(<BreathingValvePage projectId="proj-1" workspaceId="ws-1" />);

    await calculate();
    fireEvent.click(screen.getByTestId('breathing-valve-save'));
    await waitFor(() =>
      expect(screen.getByTestId('breathing-valve-error').textContent).toContain(
        '位号 BV-001 已存在',
      ),
    );
  });
});
