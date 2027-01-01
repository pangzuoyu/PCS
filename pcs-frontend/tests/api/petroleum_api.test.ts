import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../../src/api/client', async () => {
  const actual = await vi.importActual<typeof import('../../src/api/client')>(
    '../../src/api/client',
  );
  return {
    ...actual,
    api: {
      post: vi.fn().mockResolvedValue({ data: { stub: true } }),
    },
  };
});

import { api } from '../../src/api/client';
import { petroleumApi } from '../../src/api/petroleum';

describe('petroleumApi', () => {
  beforeEach(() => {
    vi.mocked(api.post).mockClear();
  });

  it('estimate posts to /petroleum/estimate', async () => {
    await petroleumApi.estimate({ tb_c: 174.1, sg: 0.73 });
    expect(api.post).toHaveBeenCalledWith('/petroleum/estimate', {
      tb_c: 174.1,
      sg: 0.73,
    });
  });

  it('vaporPressure posts to /petroleum/vapor-pressure', async () => {
    await petroleumApi.vaporPressure({ tb_c: 174.1, sg: 0.73, t_c: 100 });
    expect(api.post).toHaveBeenCalledWith('/petroleum/vapor-pressure', {
      tb_c: 174.1,
      sg: 0.73,
      t_c: 100,
    });
  });

  it('cutPseudoComponents posts to /petroleum/pseudo-components/cut', async () => {
    await petroleumApi.cutPseudoComponents({
      t_start_c: 150,
      t_end_c: 260,
      cut_width_c: 25,
      sg: 0.85,
    });
    expect(api.post).toHaveBeenCalledWith('/petroleum/pseudo-components/cut', {
      t_start_c: 150,
      t_end_c: 260,
      cut_width_c: 25,
      sg: 0.85,
    });
  });

  it('estimateStreamPseudoComponents posts to stream-scoped endpoint', async () => {
    await petroleumApi.estimateStreamPseudoComponents('s-1', {
      components: [{ name: '轻石脑油', tb_start_c: 60, tb_end_c: 100, sg: 0.68 }],
      save: true,
    });
    expect(api.post).toHaveBeenCalledWith(
      '/petroleum/streams/s-1/pseudo-components/estimate',
      {
        components: [{ name: '轻石脑油', tb_start_c: 60, tb_end_c: 100, sg: 0.68 }],
        save: true,
      },
    );
  });

  it('cutStreamPseudoComponents posts to stream-scoped cut endpoint', async () => {
    await petroleumApi.cutStreamPseudoComponents('s-1', {
      t_start_c: 150,
      t_end_c: 260,
      cut_width_c: 25,
      sg: 0.85,
      save: false,
    });
    expect(api.post).toHaveBeenCalledWith(
      '/petroleum/streams/s-1/pseudo-components/cut',
      { t_start_c: 150, t_end_c: 260, cut_width_c: 25, sg: 0.85, save: false },
    );
  });

  it('resolveStream posts to stream resolve endpoint with save param', async () => {
    await petroleumApi.resolveStream('s-1', true);
    expect(api.post).toHaveBeenCalledWith(
      '/petroleum/streams/s-1/resolve',
      null,
      { params: { save: true } },
    );
  });
});
