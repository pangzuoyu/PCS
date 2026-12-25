/**
 * HeatingValuePage — 计算只算不落库、保存与提交校审回归测试。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: {
    get: apiMocks.get,
    post: apiMocks.post,
  },
}));

import { HeatingValuePage } from '../../../src/pages/common/HeatingValuePage';

const calcResponse = {
  feed_mw_kg_per_kmol: 18.4,
  hhv_mj_per_sm3: 39.8,
  hhv_btu_per_scf: 1067,
  lhv_mj_per_sm3: 35.9,
  lhv_btu_per_scf: 1006,
  stoichiometric_air_sm3_per_sm3: 9.85,
  flue_gas_sm3_per_sm3: 10.6,
  flue_gas_composition: { CO2: 0.087, H2O: 0.173, SO2: 0, N2: 0.73, O2: 0 },
  flue_gas_mw_kg_per_kmol: 27.6,
  formula_ref: { '74-82-8': 'GPSA_23-2' },
};

const savedResponse = {
  id: 'hv-1',
  record_hash: 'hash-hv-1',
  tag_number: 'HV-01',
  sign_status: 'DRAFT',
};

function mockCalculate(): void {
  apiMocks.post.mockResolvedValueOnce({ data: calcResponse });
}

function mockSave(overrides: Record<string, unknown> = {}): void {
  apiMocks.post.mockResolvedValueOnce({
    data: { ...savedResponse, ...overrides },
  });
}

function mockSubmit(): void {
  apiMocks.post.mockResolvedValueOnce({
    data: {
      record_type: 'HeatingValueResult',
      record_id: 'hv-1',
      from_status: 'DRAFT',
      to_status: 'IN_APPROVAL',
    },
  });
}

async function calculateOnly(): Promise<void> {
  fireEvent.click(screen.getByTestId('heating-value-calculate'));
  await waitFor(() =>
    expect(screen.getByTestId('heating-value-result-card').textContent).toContain(
      'GPSA_23-2',
    ),
  );
}

describe('HeatingValuePage — 保存与提交校审', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('计算只算不落库 ⇒ 只调 calculate；保存后 POST /common/heating-value/results', async () => {
    mockCalculate();
    mockSave();
    render(<HeatingValuePage projectId="proj-1" workspaceId="ws-1" />);

    await calculateOnly();
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/common/heating-value/calculate',
    );
    expect(screen.getByTestId('heating-value-save')).not.toBeDisabled();

    fireEvent.click(screen.getByTestId('heating-value-save'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    const [url, body] = apiMocks.post.mock.calls[1] as [
      string,
      Record<string, unknown>,
    ];
    expect(url).toBe('/common/heating-value/results');
    expect(body).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'HV-01',
      standard_profile_code: 'GPSA_FIG_23_2',
      calc_type: 'GAS_HEATING_VALUE',
      sign_status: 'DRAFT',
      excess_air_pct: 0,
      compositions: [
        { cas: '74-82-8', mol_frac: 0.9 },
        { cas: '74-84-0', mol_frac: 0.05 },
        { cas: '74-98-6', mol_frac: 0.03 },
        { cas: '124-38-9', mol_frac: 0.02 },
      ],
    });

    await waitFor(() =>
      expect(screen.getByTestId('heating-value-save-status').textContent).toContain(
        '已保存',
      ),
    );
    expect(screen.getByTestId('heating-value-saved-info').textContent).toContain(
      'hash-hv-1',
    );
    expect(screen.getByTestId('heating-value-save')).toBeDisabled();
  });

  it('提交校审 ⇒ 自动保存后调 submit-approval', async () => {
    mockCalculate();
    mockSave();
    mockSubmit();
    render(<HeatingValuePage projectId="proj-1" workspaceId="ws-1" />);

    await calculateOnly();
    fireEvent.change(screen.getByTestId('heating-value-tag'), {
      target: { value: 'HV-CUSTOM-02' },
    });
    fireEvent.click(screen.getByTestId('heating-value-submit-review'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/common/heating-value/calculate',
      '/common/heating-value/results',
      '/records/HeatingValueResult/hv-1/submit-approval',
    ]);
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      tag_number: 'HV-CUSTOM-02',
    });
    await waitFor(() =>
      expect(
        screen.getByTestId('heating-value-save-status').textContent,
      ).toContain('已提交校审'),
    );
    expect(screen.getByTestId('heating-value-submit-review')).toBeDisabled();
  });

  it('已保存后再提交校审 ⇒ 不重复保存', async () => {
    mockCalculate();
    mockSave();
    mockSubmit();
    render(<HeatingValuePage projectId="proj-1" workspaceId="ws-1" />);

    await calculateOnly();
    fireEvent.click(screen.getByTestId('heating-value-save'));
    await waitFor(() =>
      expect(screen.getByTestId('heating-value-save-status')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('heating-value-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/common/heating-value/calculate',
      '/common/heating-value/results',
      '/records/HeatingValueResult/hv-1/submit-approval',
    ]);
  });

  it('缺少工作区 ⇒ 保存报错且不发请求', async () => {
    mockCalculate();
    render(<HeatingValuePage projectId="proj-1" workspaceId={null} />);

    await calculateOnly();
    fireEvent.click(screen.getByTestId('heating-value-save'));

    await waitFor(() =>
      expect(screen.getByTestId('heating-value-error').textContent).toContain(
        '请先选择项目和工作区',
      ),
    );
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
  });

  it('保存错误 ⇒ 展示后端 message', async () => {
    mockCalculate();
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: {
          code: 'HEATING_VALUE_PERSIST_INPUT_ERROR',
          message: '位号已存在',
        },
      },
    });
    render(<HeatingValuePage projectId="proj-1" workspaceId="ws-1" />);

    await calculateOnly();
    fireEvent.click(screen.getByTestId('heating-value-save'));

    await waitFor(() =>
      expect(screen.getByTestId('heating-value-error').textContent).toContain(
        '位号已存在',
      ),
    );
  });
});
