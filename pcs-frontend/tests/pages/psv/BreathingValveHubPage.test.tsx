/**
 * BreathingValveHubPage — 呼吸阀选型 / API2000 正常呼吸 / 润湿面积 / 紧急泄放 合并页（4 Tab）。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

import { BreathingValveHubPage } from '../../../src/pages/psv/BreathingValveHubPage';

describe('BreathingValveHubPage', () => {
  beforeEach(() => {
    apiMocks.get.mockReset();
    apiMocks.post.mockReset();
    apiMocks.get.mockResolvedValue({
      data: { items: [], total: 0, skip: 0, limit: 50 },
    });
  });

  it('单页 4 个工况 Tab，默认呼吸阀选型，可切换全部面板', async () => {
    render(
      <MemoryRouter>
        <BreathingValveHubPage projectId="proj-1" workspaceId="ws-1" />
      </MemoryRouter>,
    );

    expect(screen.getByTestId('breathing-valve-hub-page')).toBeTruthy();
    for (const name of [
      '呼吸阀选型',
      'API2000 正常呼吸',
      '润湿面积',
      'API2000 紧急泄放',
    ]) {
      expect(screen.queryByRole('tab', { name })).toBeTruthy();
    }
    expect(screen.getByTestId('breathing-valve-page')).toBeTruthy();

    fireEvent.click(screen.getByRole('tab', { name: 'API2000 正常呼吸' }));
    await waitFor(() =>
      expect(screen.getByTestId('api2000-normal-venting-panel')).toBeTruthy(),
    );

    fireEvent.click(screen.getByRole('tab', { name: '润湿面积' }));
    await waitFor(() =>
      expect(screen.getByTestId('api2000-wetted-area-panel')).toBeTruthy(),
    );

    fireEvent.click(screen.getByRole('tab', { name: 'API2000 紧急泄放' }));
    await waitFor(() =>
      expect(screen.getByTestId('api2000-emergency-page')).toBeTruthy(),
    );
  });
});
