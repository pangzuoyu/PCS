/**
 * SaturationWaterContentPage — 计算只算不落库、保存与提交校审回归测试。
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

import { SaturationWaterContentPage } from '../../../src/pages/psychro/SaturationWaterContentPage';

const calcResponse = {
  saturation_w_kg_kg: 0.0201,
  saturation_w_mg_sm3: 24700,
  saturation_w_lb_per_mmscf: 1310,
  saturation_T_c: 25,
  temperature_out_of_range: false,
  warning_message: null,
  acidic_gas_correction_applied: false,
  acidic_gas_correction_factor: 1.0,
  formula_ref: 'ASHRAE_RP-1845_CoolProp',
  atmosphere_pa: 101325,
  atmosphere_source: 'STANDARD',
};

const savedResponse = {
  id: 'psy-1',
  record_hash: 'hash-1',
  tag_number: 'PSY-SAT-01',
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
      record_type: 'PsychroResult',
      record_id: 'psy-1',
      from_status: 'DRAFT',
      to_status: 'IN_APPROVAL',
    },
  });
}

async function calculateAndSave(): Promise<void> {
  fireEvent.click(screen.getByTestId('saturation-w-calculate'));
  await waitFor(() =>
    expect(screen.getByTestId('saturation-w-result-card').textContent).toContain(
      'ASHRAE_RP-1845_CoolProp',
    ),
  );
}

describe('SaturationWaterContentPage — 保存与提交校审', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('计算只算不落库 ⇒ 只调 calculate；保存后 POST /psychro/results', async () => {
    mockCalculate();
    mockSave();
    render(
      <SaturationWaterContentPage projectId="proj-1" workspaceId="ws-1" />,
    );

    await calculateAndSave();
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    expect(apiMocks.post.mock.calls[0][0]).toBe(
      '/psychro/saturation-water-content/calculate',
    );
    expect(screen.getByTestId('saturation-w-save')).not.toBeDisabled();

    fireEvent.click(screen.getByTestId('saturation-w-save'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    const [url, body] = apiMocks.post.mock.calls[1] as [
      string,
      Record<string, unknown>,
    ];
    expect(url).toBe('/psychro/results');
    expect(body).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'PSY-SAT-01',
      standard_profile_code: 'ASHRAE_FUND_2021',
      calc_type: 'SATURATION_W_CALC',
      sign_status: 'DRAFT',
      saturation_w_kg_kg: 0.0201,
      saturation_w_mg_sm3: 24700,
      saturation_w_lb_per_mmscf: 1310,
      saturation_T_c: 25,
      input_json: {
        temperature_c: 25,
        pressure_kpa: 101.325,
        units: 'METRIC',
      },
    });
    expect(body.output_json).toMatchObject({
      formula_ref: 'ASHRAE_RP-1845_CoolProp',
      atmosphere_pa: 101325,
      atmosphere_source: 'STANDARD',
    });

    await waitFor(() =>
      expect(screen.getByTestId('saturation-w-save-status').textContent).toContain(
        '已保存',
      ),
    );
    expect(screen.getByTestId('saturation-w-saved-info').textContent).toContain(
      'hash-1',
    );
    expect(screen.getByTestId('saturation-w-save')).toBeDisabled();
  });

  it('提交校审 ⇒ 自动保存后调 submit-approval', async () => {
    mockCalculate();
    mockSave();
    mockSubmit();
    render(
      <SaturationWaterContentPage projectId="proj-1" workspaceId="ws-1" />,
    );

    await calculateAndSave();
    fireEvent.change(screen.getByTestId('saturation-w-tag'), {
      target: { value: 'PSY-CUSTOM-02' },
    });
    fireEvent.click(screen.getByTestId('saturation-w-submit-review'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psychro/saturation-water-content/calculate',
      '/psychro/results',
      '/records/PsychroResult/psy-1/submit-approval',
    ]);
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      tag_number: 'PSY-CUSTOM-02',
    });
    await waitFor(() =>
      expect(
        screen.getByTestId('saturation-w-save-status').textContent,
      ).toContain('已提交校审'),
    );
    expect(screen.getByTestId('saturation-w-submit-review')).toBeDisabled();
  });

  it('已保存后再提交校审 ⇒ 不重复保存', async () => {
    mockCalculate();
    mockSave();
    mockSubmit();
    render(
      <SaturationWaterContentPage projectId="proj-1" workspaceId="ws-1" />,
    );

    await calculateAndSave();
    fireEvent.click(screen.getByTestId('saturation-w-save'));
    await waitFor(() =>
      expect(screen.getByTestId('saturation-w-save-status')).toBeTruthy(),
    );

    fireEvent.click(screen.getByTestId('saturation-w-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls.map((c) => c[0])).toEqual([
      '/psychro/saturation-water-content/calculate',
      '/psychro/results',
      '/records/PsychroResult/psy-1/submit-approval',
    ]);
  });

  it('缺少工作区 ⇒ 保存报错且不发请求', async () => {
    mockCalculate();
    render(<SaturationWaterContentPage projectId="proj-1" workspaceId={null} />);

    await calculateAndSave();
    fireEvent.click(screen.getByTestId('saturation-w-save'));

    await waitFor(() =>
      expect(screen.getByTestId('saturation-w-error').textContent).toContain(
        '请先选择项目和工作区',
      ),
    );
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
  });

  it('保存冲突错误 ⇒ 展示后端 message', async () => {
    mockCalculate();
    apiMocks.post.mockRejectedValueOnce({
      response: {
        data: {
          code: 'PSYCHRO_RESULT_TAG_CONFLICT',
          message: '位号已存在',
        },
      },
    });
    render(
      <SaturationWaterContentPage projectId="proj-1" workspaceId="ws-1" />,
    );

    await calculateAndSave();
    fireEvent.click(screen.getByTestId('saturation-w-save'));

    await waitFor(() =>
      expect(screen.getByTestId('saturation-w-error').textContent).toContain(
        '位号已存在',
      ),
    );
  });
});
