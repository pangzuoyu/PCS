/**
 * FlashComputePage — 接入真实 /flash/calculate 与提交校审回归测试。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';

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

import { FlashComputePage } from '../../../src/pages/flash/FlashComputePage';

const streams = [
  {
    stream_id: 's-1',
    tag_number: 'FEED-101',
    sign_status: 'CHECKED',
    composition_json: { C1: 0.3, C2: 0.7 },
  },
];

function selectStream(label = 'FEED-101'): void {
  const selector = document.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
  const option = within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
}

function mockCalculateResponse(overrides: Record<string, unknown> = {}): void {
  apiMocks.post.mockResolvedValueOnce({
    data: {
      calc_id: 'calc-1',
      calc_type: 'PT_FLASH',
      record_hash: '0123456789abcdef',
      stream_id: 's-1',
      result: {
        vapor_fraction: 0.42,
        y_vapor: [0.62, 0.38],
        x_liquid: [0.24, 0.76],
      },
      outlet_stream_id: 'out-1',
      ...overrides,
    },
  });
}

describe('FlashComputePage — 后端计算链路', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('选择物流并输入 T/P 后计算 ⇒ 调 /flash/calculate 并渲染组成/K 值与已保存标记', async () => {
    mockCalculateResponse();
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.change(screen.getAllByRole('spinbutton')[0], { target: { value: '335' } });
    fireEvent.change(screen.getAllByRole('spinbutton')[1], { target: { value: '1.2' } });

    fireEvent.click(screen.getByTestId('flash-calculate'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    const [url, body] = apiMocks.post.mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/flash/calculate');
    expect(body).toMatchObject({
      calc_type: 'PT_FLASH',
      stream_id: 's-1',
      T_K: 335,
      P_Pa: 1_200_000,
    });

    await waitFor(() => expect(screen.getByTestId('flash-saved')).toBeTruthy());
    expect(screen.getByTestId('flash-composition-table').textContent).toContain('C1');
    expect(screen.getByTestId('flash-composition-table').textContent).toContain('0.2400');
    expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled();
  });

  it('计算成功后点「提交校审」⇒ POST /records/FlashResult/{id}/submit-approval', async () => {
    mockCalculateResponse();
    apiMocks.post.mockResolvedValueOnce({
      data: {
        record_type: 'FlashResult',
        record_id: 'calc-1',
        from_status: 'DRAFT',
        to_status: 'IN_APPROVAL',
        approval_step: 1,
        approval_depth: 2,
        approval_role: 'CHECKER',
      },
    });
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.change(screen.getAllByRole('spinbutton')[0], { target: { value: '335' } });
    fireEvent.change(screen.getAllByRole('spinbutton')[1], { target: { value: '1.2' } });
    fireEvent.click(screen.getByTestId('flash-calculate'));
    await waitFor(() => expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled());

    fireEvent.click(screen.getByTestId('flash-submit-review'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1]).toEqual([
      '/records/FlashResult/calc-1/submit-approval',
      { reason: undefined },
    ]);
    await waitFor(() =>
      expect(screen.getByTestId('flash-submit-review').textContent).toContain('已提交校审'),
    );
    expect(screen.getByTestId('flash-submit-review')).toBeDisabled();
  });

  it('后端计算报错 ⇒ 展示错误信息且不渲染结果', async () => {
    apiMocks.post.mockRejectedValueOnce({
      response: {
        status: 422,
        data: { code: 'FLASH_INPUT_ERROR', message: 'PT_FLASH 必须给 T_K + P_Pa' },
      },
    });
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.click(screen.getByTestId('flash-calculate'));

    await waitFor(() =>
      expect(screen.getByTestId('flash-error').textContent).toContain('PT_FLASH 必须给 T_K + P_Pa'),
    );
    expect(screen.queryByTestId('flash-vapor-fraction')).toBeNull();
  });

  it('提交校审失败 ⇒ 展示错误且按钮保持可用', async () => {
    mockCalculateResponse();
    apiMocks.post.mockRejectedValueOnce({
      response: { status: 409, data: { code: 'INVALID_STATE', message: '当前状态不可提交' } },
    });
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.click(screen.getByTestId('flash-calculate'));
    await waitFor(() => expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled());

    fireEvent.click(screen.getByTestId('flash-submit-review'));

    await waitFor(() =>
      expect(screen.getByTestId('flash-error').textContent).toContain('当前状态不可提交'),
    );
    expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled();
  });

  it('泡点：填 P 后计算走 /flash/bubble 并显示饱和压力', async () => {
    apiMocks.post.mockResolvedValueOnce({
      data: {
        calc_id: 'calc-2',
        calc_type: 'BUBBLE_POINT',
        record_hash: 'fedcba9876543210',
        stream_id: 's-1',
        bubble_P_Pa: 1_000_000,
      },
    });
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.click(screen.getByLabelText('泡点'));
    fireEvent.change(screen.getByTestId('flash-p-mpa'), { target: { value: '1.1' } });
    fireEvent.click(screen.getByTestId('flash-calculate'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0]).toEqual([
      '/flash/bubble',
      { stream_id: 's-1', mode: 'P', value: 1_100_000 },
    ]);
    await waitFor(() => expect(screen.getByText('饱和压力 (Pa)')).toBeTruthy());
    expect(document.body.textContent).toContain('当前计算类型不返回组成数据');
  });
});
