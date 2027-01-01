import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';

import { PetroleumComputePage } from '../../../src/pages/petroleum/PetroleumComputePage';
import type { ComputeStreamLite } from '../../../src/hooks/useComputeStreams';

const estimateStreamMock = vi.fn();
const cutStreamMock = vi.fn();
const resolveStreamMock = vi.fn();

vi.mock('../../../src/api/petroleum', () => ({
  petroleumApi: {
    estimateStreamPseudoComponents: (...args: unknown[]) => estimateStreamMock(...args),
    cutStreamPseudoComponents: (...args: unknown[]) => cutStreamMock(...args),
    resolveStream: (...args: unknown[]) => resolveStreamMock(...args),
    estimate: vi.fn(),
    vaporPressure: vi.fn(),
    cutPseudoComponents: vi.fn(),
  },
}));

const streams: ComputeStreamLite[] = [
  {
    stream_id: 's-1',
    stream_name: 'PETRO-101',
    sign_status: 'DRAFT',
    data_mode: 'PETROLEUM',
    temp: 100,
    press: 0.2,
    molecular_weight: 110,
    pseudo_components_json: [
      {
        name: '轻石脑油',
        tb_start_c: 60,
        tb_end_c: 100,
        sg: 0.68,
        mole_fraction: 0.4,
      },
    ],
  },
  {
    stream_id: 's-2',
    stream_name: 'PETRO-102',
    sign_status: 'DRAFT',
    data_mode: 'PETROLEUM',
    temp: 80,
    press: 0.2,
    pseudo_components_json: null,
  },
];

const estimateResponse = {
  stream_id: 's-1',
  saved: true,
  components: [
    {
      index: 0,
      name: '轻石脑油',
      composition_key: 'PSEUDO:轻石脑油',
      tb_c: 80,
      tb_start_c: 60,
      tb_end_c: 100,
      tb_mid_c: 80,
      sg: 0.68,
      tb_k: 353.15,
      mw: 90,
      tc_k: 520,
      pc_mpa: 2.5,
      omega: 0.3,
      nu_20c_cst: 1.2,
      mole_fraction: 0.4,
      properties_source: 'PETROLEUM_SERVICE',
    },
  ],
  mixture: {
    molecular_weight: 90,
    critical_temp_k: 520,
    critical_press_pa: 2_500_000,
    omega: 0.3,
    nu_20c_cst: 1.2,
    specific_gravity: 0.68,
    liquid_density: 679.32,
    liquid_viscosity_kinematic: 1.2e-6,
    liquid_viscosity_dynamic: 0.000815,
  },
};

async function selectStream(label: string): Promise<void> {
  const selector = document.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  await waitFor(() => {
    expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
  });
  const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
  const option = within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
}

beforeEach(() => {
  estimateStreamMock.mockReset();
  cutStreamMock.mockReset();
  resolveStreamMock.mockReset();
});

describe('PetroleumComputePage', () => {
  it('requires selecting a stream before estimation', async () => {
    render(<PetroleumComputePage streams={streams} />);
    expect(screen.getByTestId('petroleum-stream-card')).toBeTruthy();
    expect(screen.getByTestId('petroleum-stream-required')).toBeTruthy();
    fireEvent.click(screen.getByTestId('petroleum-stream-estimate-run'));
    await waitFor(() => {
      expect(screen.getByTestId('petroleum-estimate-error').textContent).toContain(
        '请先选择物流',
      );
    });
    expect(estimateStreamMock).not.toHaveBeenCalled();
  });

  it('loads pseudo components from selected stream and saves estimate to stream', async () => {
    estimateStreamMock.mockResolvedValue(estimateResponse);
    render(<PetroleumComputePage streams={streams} />);
    await selectStream('PETRO-101（石油）');
    expect(screen.getByTestId('pseudo-name-0')).toHaveValue('轻石脑油');

    fireEvent.click(screen.getByTestId('petroleum-stream-estimate-run'));
    await waitFor(() =>
      expect(estimateStreamMock).toHaveBeenCalledWith('s-1', {
        components: [
          {
            name: '轻石脑油',
            tb_start_c: 60,
            tb_end_c: 100,
            sg: 0.68,
            mole_fraction: 0.4,
          },
        ],
        save: true,
      }),
    );
    expect(await screen.findByTestId('petroleum-estimate-result')).toBeTruthy();
    expect(screen.getByText('90.00 g/mol')).toBeTruthy();
    expect(screen.getByText('已保存到物流')).toBeTruthy();
  });

  it('allows manual input of a new pseudo component', async () => {
    estimateStreamMock.mockResolvedValue(estimateResponse);
    render(<PetroleumComputePage streams={streams} />);
    await selectStream('PETRO-102（石油）');

    fireEvent.click(screen.getByTestId('petroleum-add-row'));
    fireEvent.change(screen.getByTestId('pseudo-name-0'), {
      target: { value: '手工虚拟组分' },
    });
    fireEvent.change(screen.getByTestId('pseudo-tb-start-0'), {
      target: { value: '130' },
    });
    fireEvent.change(screen.getByTestId('pseudo-tb-end-0'), {
      target: { value: '170' },
    });
    fireEvent.change(screen.getByTestId('pseudo-sg-0'), {
      target: { value: '0.72' },
    });

    fireEvent.click(screen.getByTestId('petroleum-stream-estimate-run'));
    await waitFor(() =>
      expect(estimateStreamMock).toHaveBeenCalledWith('s-2', {
        components: [
          { name: '手工虚拟组分', tb_start_c: 130, tb_end_c: 170, sg: 0.72 },
        ],
        save: true,
      }),
    );
  });

  it('generates pseudo component rows by boiling-range cut without saving', async () => {
    cutStreamMock.mockResolvedValue({
      ...estimateResponse,
      saved: false,
      components: [
        {
          ...estimateResponse.components[0],
          index: 0,
          name: 'PSEUDO-150-175C',
          composition_key: 'PSEUDO:PSEUDO-150-175C',
          tb_start_c: 150,
          tb_end_c: 175,
          tb_mid_c: 162.5,
          tb_c: 162.5,
        },
      ],
    });
    render(<PetroleumComputePage streams={streams} />);
    await selectStream('PETRO-101（石油）');
    fireEvent.click(screen.getByTestId('petroleum-cut-run'));
    await waitFor(() =>
      expect(cutStreamMock).toHaveBeenCalledWith('s-1', {
        t_start_c: 150,
        t_end_c: 260,
        cut_width_c: 25,
        sg: 0.85,
        save: false,
      }),
    );
    expect(await screen.findByTestId('petroleum-estimate-result')).toBeTruthy();
    expect(screen.getByTestId('pseudo-name-0')).toHaveValue('PSEUDO-150-175C');
    expect(screen.getByText('预览（尚未保存）')).toBeTruthy();
  });

  it('shows error envelope when stream estimate fails', async () => {
    estimateStreamMock.mockRejectedValue({
      response: {
        status: 422,
        data: { code: 'PETRO_INVALID_SG', message: 'SG 越界' },
      },
    });
    render(<PetroleumComputePage streams={streams} />);
    await selectStream('PETRO-101（石油）');
    fireEvent.click(screen.getByTestId('petroleum-stream-estimate-run'));
    await waitFor(() =>
      expect(screen.getByTestId('petroleum-estimate-error').textContent).toContain(
        'PETRO_INVALID_SG',
      ),
    );
  });
});
