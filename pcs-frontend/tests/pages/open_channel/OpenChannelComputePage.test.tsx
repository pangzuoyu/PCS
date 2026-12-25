/** OpenChannelComputePage — 明渠计算 + 保存 + 提交校审。 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { OpenChannelComputePage } from '../../../src/pages/open_channel/OpenChannelComputePage';

const calcResponse = {
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'CHANNEL-01',
  channel_type: 'RECT',
  cross_section_json: { bottom_width: 2 },
  flow_rate: 2.84,
  depth: 1,
  velocity: 1.42,
  slope: 0.001,
  manning_n: 0.013,
  hydraulic_radius: 0.4,
  critical_depth: null,
  froude_number: null,
  jump_type: null,
  conjugate_depth: null,
  energy_loss: null,
};
const savedResponse = {
  result_id: 'oc-1',
  record_hash: 'hash-oc1',
  tag_number: 'CHANNEL-01',
  sign_status: 'DRAFT',
};

describe('OpenChannelComputePage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({ data: [] });
  });

  it('Manning：计算 → 保存 → 提交校审', async () => {
    apiMocks.post
      .mockResolvedValueOnce({ data: calcResponse })
      .mockResolvedValueOnce({ data: savedResponse })
      .mockResolvedValueOnce({
        data: { record_type: 'OpenChannelResult', record_id: 'oc-1' },
      });
    render(<OpenChannelComputePage projectId="proj-1" workspaceId="ws-1" />);

    fireEvent.click(screen.getByTestId('open-channel-calculate'));
    await waitFor(() =>
      expect(screen.getByTestId('open-channel-result-card').textContent).toContain('2.84'),
    );
    expect(apiMocks.post.mock.calls[0][0]).toBe('/open-channel/manning/calculate');
    expect(apiMocks.post.mock.calls[0][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'CHANNEL-01',
      channel_type: 'RECT',
      cross_section_json: { bottom_width: 2 },
    });

    fireEvent.click(screen.getByTestId('open-channel-save'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(2));
    expect(apiMocks.post.mock.calls[1][0]).toBe('/open-channel/results');
    expect(apiMocks.post.mock.calls[1][1]).toMatchObject({
      project_id: 'proj-1',
      workspace_id: 'ws-1',
      tag_number: 'CHANNEL-01',
      channel_type: 'RECT',
      cross_section_json: { bottom_width: 2 },
      flow_rate: 2.84,
      velocity: 1.42,
      hydraulic_radius: 0.4,
    });

    fireEvent.click(screen.getByTestId('open-channel-submit-review'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(3));
    expect(apiMocks.post.mock.calls[2][0]).toBe(
      '/records/OpenChannelResult/oc-1/submit-approval',
    );
  });

  it('切到水跃 tab 调用 jump 计算端点并展示共轭水深', async () => {
    apiMocks.post.mockResolvedValueOnce({
      data: {
        ...calcResponse,
        jump_type: 'FREE',
        conjugate_depth: 1.66,
        energy_loss: 0.08,
      },
    });
    render(<OpenChannelComputePage projectId="proj-1" workspaceId="ws-1" />);
    fireEvent.click(screen.getByText('水跃'));
    fireEvent.click(screen.getByTestId('open-channel-calculate'));
    await waitFor(() => expect(apiMocks.post).toHaveBeenCalledTimes(1));
    expect(apiMocks.post.mock.calls[0][0]).toBe('/open-channel/jump/calculate');
    await waitFor(() =>
      expect(screen.getByTestId('open-channel-result-card').textContent).toContain('FREE'),
    );
  });
});
