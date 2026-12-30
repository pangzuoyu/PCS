/**
 * As1210OverpressurePage — 容量口径三选一 + 显示两个原始值与所选值。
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

import { As1210OverpressurePage } from '../../../src/pages/psv/As1210OverpressurePage';

function calcWith(basis: string, selected: number) {
  return {
    relief_required_set_pressure_kpa: 1100,
    relief_required_relief_capacity_kg_s: 0.66,
    relief_as_standard: 'AS1210_8.1',
    relief_pressure_factor: 1.1,
    relief_imperial_conversion: null,
    relief_formula_ref: { standard: 'AS1210' },
    fire_case_required_mass_flow_kg_s: 1.82,
    fire_case_formula_ref: { standard: 'API_521' },
    capacity_basis: basis,
    selected_capacity_kg_s: selected,
  };
}

describe('As1210OverpressurePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('默认 max ⇒ 显示两个原始值与所选值；保存/提交校审', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcWith('max', 1.82) });
    apiMocks.post.mockResolvedValueOnce({
      data: {
        id: 'as-1',
        project_id: 'proj-1',
        workspace_id: 'ws-1',
        tag_number: 'AS-001',
        sign_status: 'DRAFT',
        record_hash: 'hash-as-1',
        created_at: '2026-12-30T00:00:00Z',
        updated_at: '2026-12-30T00:00:00Z',
        ...calcWith('max', 1.82),
      },
    });
    apiMocks.post.mockResolvedValueOnce({ data: {} });
    render(<As1210OverpressurePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('as1210-overpressure-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('as1210-overpressure-result-card').textContent,
      ).toContain('AS1210_8.1'),
    );
    const text =
      screen.getByTestId('as1210-overpressure-result-card').textContent ?? '';
    expect(text).toContain('0.6600');
    expect(text).toContain('1.8200');
    expect(screen.getByTestId('as1210-capacity-basis-used').textContent).toContain(
      '取两者较大值',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      capacity_basis: 'max',
      tag_number: 'AS-001',
    });

    fireEvent.click(screen.getByTestId('as1210-overpressure-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psv/as1210-overpressure/calculate',
      '/psv/as1210-overpressure/results',
      '/records/As1210OverpressureResult/as-1/submit-approval',
    ]);
  });

  it('改选 fire_case ⇒ 请求带 capacity_basis=fire_case', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcWith('fire_case', 1.82) });
    render(<As1210OverpressurePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByText('取 fire_case 容量'));
    fireEvent.click(screen.getByTestId('as1210-overpressure-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('as1210-capacity-basis-used').textContent,
      ).toContain('取 fire_case 容量'),
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      capacity_basis: 'fire_case',
    });
  });

  it('缺项目 ⇒ 报错且不发请求', async () => {
    render(<As1210OverpressurePage projectId={null} workspaceId="ws-1" />);
    fireEvent.click(screen.getByTestId('as1210-overpressure-calculate'));
    await waitFor(() =>
      expect(
        screen.getByTestId('as1210-overpressure-error').textContent,
      ).toContain('请先选择项目和工作区'),
    );
    expect(apiMocks.post).not.toHaveBeenCalled();
  });
});
