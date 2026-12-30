/** AaceClass4Page — 全投资估算输入、计算、保存与已保存列表。 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  delete: vi.fn(),
}));
vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post, delete: apiMocks.delete },
}));
vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({ projectId: 'proj-1', error: null }),
}));

import { AaceClass4Page } from '../../../src/pages/cost_est/AaceClass4Page';

const defaults = {
  currency: 'RMB',
  exchange_rate: 7.514,
  direct_disciplines: [
    {
      code: 'A1',
      name: '总图',
      risk_factors: {
        main: ['mat_site'],
        labor: ['labor_rate'],
        consu: ['consu_rate'],
        equip: ['equip_rate'],
      },
    },
  ],
  indirect_groups: [
    {
      key: 'epcm',
      name: 'EPCM',
      risk_factors: ['rate_epcm', 'indirect_dur'],
    },
  ],
  owner_groups: [
    {
      key: 'permits',
      name: '许可',
      risk_factors: ['rate_owner_permits'],
    },
  ],
  risk_factors: [
    { name: 'mat_site', min: 0.9, mode: 1, max: 1.2, description: '主材' },
    { name: 'labor_rate', min: 0.9, mode: 1, max: 1.2, description: '人工' },
  ],
};

const calcResult = {
  project_name: '测试项目',
  currency: 'RMB',
  exchange_rate: 7.514,
  direct_total: 1000,
  indirect_total: 300,
  tax_total: 50,
  owner_total: 100,
  base_total: 1450,
  base_total_usd: 193.0,
  mode_total: 1450,
  mode_total_usd: 193.0,
  direct: [
    {
      code: 'A1',
      name: '总图',
      main: 1000,
      labor: 0,
      consu: 0,
      equip: 0,
      total: 1000,
      mode_cost: 1000,
      elements: [],
    },
  ],
  indirect: [
    {
      key: 'epcm',
      name: 'EPCM',
      amount: 300,
      risk_factors: ['rate_epcm', 'indirect_dur'],
      mode_multiplier: 1,
      mode_cost: 300,
    },
  ],
  tax: [{ code: 'C3', description: '税金', amount: 50 }],
  owner: [
    {
      key: 'permits',
      name: '许可',
      amount: 100,
      risk_factors: ['rate_owner_permits'],
      mode_multiplier: 1,
      mode_cost: 100,
    },
  ],
  risk_factors: [
    { name: 'mat_site', min: 0.9, mode: 1, max: 1.2, description: '主材' },
  ],
  monte_carlo: {
    samples: 10000,
    seed: 42,
    p10: 1500,
    p20: 1550,
    p50: 1700,
    p80: 1800,
    p85: 1850,
    p90: 1900,
    p95: 2000,
    mean: 1720,
    std_dev: 80,
    coefficient_of_variation: 0.0465,
    min: 1300,
    max: 2200,
  },
  contingency: [
    {
      scheme: '基础估算',
      confidence: null,
      total: 1450,
      total_usd: 193,
      contingency: 0,
      contingency_usd: 0,
      ratio: 0,
      recommended: false,
    },
    {
      scheme: '推荐',
      confidence: 'P85',
      total: 1850,
      total_usd: 246,
      contingency: 400,
      contingency_usd: 53,
      ratio: 0.2759,
      recommended: true,
    },
  ],
  checks: [{ name: 'P85 > P50', passed: true, detail: 'ok' }],
};

const savedResponse = {
  estimate_id: 'est-1',
  project_id: 'proj-1',
  name: '方案一',
  currency: 'RMB',
  exchange_rate: 7.514,
  base_total: 1450,
  p50_total: 1700,
  p85_total: 1850,
  created_at: '2026-12-30T00:00:00Z',
  input_json: {
    project_name: '测试项目',
    currency: 'RMB',
    exchange_rate: 7.514,
    direct: [
      { code: 'A1', name: '总图', main: 1000, labor: 0, consu: 0, equip: 0 },
    ],
    indirect: [
      {
        key: 'epcm',
        name: 'EPCM',
        amount: 300,
        risk_factors: ['rate_epcm', 'indirect_dur'],
      },
    ],
    tax_items: [{ code: 'C3', description: '税金', amount: 50 }],
    owner_groups: [
      {
        key: 'permits',
        name: '许可',
        amount: 100,
        risk_factors: ['rate_owner_permits'],
      },
    ],
    risk_factors: null,
    monte_carlo_samples: 10000,
    random_seed: 42,
  },
  result: calcResult,
};

describe('AaceClass4Page', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.delete.mockReset();
    apiMocks.get.mockImplementation((url: string) => {
      if (url === '/cost-est/aace-class4/defaults') {
        return Promise.resolve({ data: defaults });
      }
      if (url === '/cost-est/aace-class4/estimates') {
        return Promise.resolve({ data: { items: [] } });
      }
      return Promise.resolve({ data: {} });
    });
  });

  it('加载默认值 → 输入金额 → 计算并展示结果', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: calcResult });
    render(<AaceClass4Page />);
    const calcBtn = await screen.findByTestId('aace-calculate');

    fireEvent.change(screen.getByTestId('aace-direct-main-A1'), {
      target: { value: '1000' },
    });
    fireEvent.click(calcBtn);

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/cost-est/aace-class4/calculate',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      monte_carlo_samples: 10000,
      random_seed: 42,
    });
    expect(apiMocks.post.mock.calls[0][1].direct[0].main).toBe(1000);
    await waitFor(() =>
      expect(screen.getByTestId('aace-result').textContent).toContain('1,450.00'),
    );
  });

  it('保存估算调用 create 端点并刷新列表', async () => {
    apiMocks.post.mockResolvedValueOnce({ data: savedResponse });
    render(<AaceClass4Page />);
    await screen.findByTestId('aace-calculate');

    fireEvent.change(screen.getByTestId('aace-estimate-name'), {
      target: { value: '方案一' },
    });
    fireEvent.click(screen.getByTestId('aace-save'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/cost-est/aace-class4/estimates',
    );
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      name: '方案一',
    });
    await waitFor(() =>
      expect(screen.getByTestId('aace-result').textContent).toContain('1,450.00'),
    );
  });
});
