/**
 * FlashComputePage — 接入真实 /flash/calculate（只算不落库）、
 * /flash/results（保存）与提交校审回归测试。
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

function computeData(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    calc_type: 'PT_FLASH',
    stream_id: 's-1',
    result: {
      vapor_fraction: 0.42,
      y_vapor: [0.62, 0.38],
      x_liquid: [0.24, 0.76],
    },
    ...overrides,
  };
}

function mockCalculateResponse(overrides: Record<string, unknown> = {}): void {
  apiMocks.post.mockResolvedValueOnce({ data: computeData(overrides) });
}

function mockSaveResponse(overrides: Record<string, unknown> = {}): void {
  apiMocks.post.mockResolvedValueOnce({
    data: {
      calc_id: 'calc-1',
      calc_type: 'PT_FLASH',
      record_hash: '0123456789abcdef',
      stream_id: 's-1',
      lineage_ids: [],
      result: {
        vapor_fraction: 0.42,
        y_vapor: [0.62, 0.38],
        x_liquid: [0.24, 0.76],
      },
      outlet_stream_id: 'out-1',
      outlet_stream_name: 'FLASH-OUT-001',
      ...overrides,
    },
  });
}

function mockSubmitResponse(): void {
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
}

describe('FlashComputePage — 后端计算链路', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('计算只算不落库 ⇒ 调 /flash/calculate、无已保存标记；点保存后才 POST /flash/results', async () => {
    mockCalculateResponse();
    mockSaveResponse();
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

    await waitFor(() => expect(screen.getByTestId('flash-composition-table')).toBeTruthy());
    expect(screen.getByTestId('flash-composition-table').textContent).toContain('C1');
    expect(screen.getByTestId('flash-composition-table').textContent).toContain('0.2400');
    expect(screen.queryByTestId('flash-save-status')).toBeNull();
    expect(screen.getByTestId('flash-save')).not.toBeDisabled();
    expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled();

    fireEvent.click(screen.getByTestId('flash-save'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/flash/results');
    await waitFor(() =>
      expect(screen.getByTestId('flash-save-status').textContent).toContain('已保存'),
    );
    expect(screen.getByTestId('flash-save')).toBeDisabled();
  });

  it('计算成功后点「提交校审」⇒ 先自动保存 /flash/results，再提交审批', async () => {
    mockCalculateResponse();
    mockSaveResponse();
    mockSubmitResponse();
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.change(screen.getAllByRole('spinbutton')[0], { target: { value: '335' } });
    fireEvent.change(screen.getAllByRole('spinbutton')[1], { target: { value: '1.2' } });
    fireEvent.click(screen.getByTestId('flash-calculate'));
    await waitFor(() => expect(screen.getByTestId('flash-submit-review')).not.toBeDisabled());

    fireEvent.click(screen.getByTestId('flash-submit-review'));

    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/flash/results');
    expect(apiMocks.post.mock.calls[2]).toEqual([
      '/records/FlashResult/calc-1/submit-approval',
      { reason: undefined },
    ]);
    await waitFor(() =>
      expect(screen.getByTestId('flash-submit-review').textContent).toContain('已提交校审'),
    );
    expect(screen.getByTestId('flash-submit-review')).toBeDisabled();
    expect(screen.getByTestId('flash-save-status').textContent).toContain('已提交校审');
  });

  it('已保存后再点「提交校审」⇒ 不重复保存，直接提交审批', async () => {
    mockCalculateResponse();
    mockSaveResponse();
    mockSubmitResponse();
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.click(screen.getByTestId('flash-calculate'));
    await waitFor(() => expect(screen.getByTestId('flash-save')).not.toBeDisabled());
    fireEvent.click(screen.getByTestId('flash-save'));
    await waitFor(() => expect(screen.getByTestId('flash-save')).toBeDisabled());

    fireEvent.click(screen.getByTestId('flash-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe('/records/FlashResult/calc-1/submit-approval');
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

  it('保存失败 ⇒ 展示错误且不显示已保存标记', async () => {
    mockCalculateResponse();
    apiMocks.post.mockRejectedValueOnce({
      response: { status: 500, data: { code: 'HTTP_500', message: '保存失败' } },
    });
    render(<FlashComputePage streams={streams} />);

    selectStream();
    fireEvent.click(screen.getByTestId('flash-calculate'));
    await waitFor(() => expect(screen.getByTestId('flash-save')).not.toBeDisabled());
    fireEvent.click(screen.getByTestId('flash-save'));

    await waitFor(() =>
      expect(screen.getByTestId('flash-error').textContent).toContain('保存失败'),
    );
    expect(screen.queryByTestId('flash-save-status')).toBeNull();
    expect(screen.getByTestId('flash-save')).not.toBeDisabled();
  });

  it('提交校审失败 ⇒ 展示错误且按钮保持可用', async () => {
    mockCalculateResponse();
    mockSaveResponse();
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
    expect(screen.getByTestId('flash-save-status').textContent).toContain('已保存');
  });

  it('泡点：填 P 后计算走 /flash/bubble 并显示饱和温度（只算不落库）', async () => {
    apiMocks.post.mockResolvedValueOnce({
      data: {
        calc_type: 'BUBBLE_POINT',
        stream_id: 's-1',
        bubble_T_K: 320.5,
        bubble_P_Pa: null,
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
    await waitFor(() => expect(screen.getByText('饱和温度 (K)')).toBeTruthy());
    expect(document.body.textContent).toContain('当前计算类型不返回组成数据');
    expect(screen.queryByTestId('flash-save-status')).toBeNull();
  });
});
