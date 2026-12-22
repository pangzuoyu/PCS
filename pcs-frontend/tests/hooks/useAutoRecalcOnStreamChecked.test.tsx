import { describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';

import { useAutoRecalcOnStreamChecked } from '../../src/hooks/useAutoRecalcOnStreamChecked';

interface StreamStatusLike {
  stream_id: string;
  sign_status?: string | null;
}

function Harness(props: {
  streams: StreamStatusLike[];
  streamId: string | undefined;
  hasResult: boolean;
  onRecalc: () => void;
}): JSX.Element {
  useAutoRecalcOnStreamChecked(props);
  return <div />;
}

describe('useAutoRecalcOnStreamChecked', () => {
  it('DRAFT → CHECKED 且已有结果时触发一次重算', () => {
    const onRecalc = vi.fn();
    const draft = [{ stream_id: 's-1', sign_status: 'DRAFT' }];
    const checked = [{ stream_id: 's-1', sign_status: 'CHECKED' }];
    const { rerender } = render(
      <Harness streams={draft} streamId="s-1" hasResult onRecalc={onRecalc} />,
    );
    rerender(<Harness streams={checked} streamId="s-1" hasResult onRecalc={onRecalc} />);
    expect(onRecalc).toHaveBeenCalledTimes(1);

    // 后续轮询仍是 CHECKED → 不重复触发
    rerender(<Harness streams={checked} streamId="s-1" hasResult onRecalc={onRecalc} />);
    expect(onRecalc).toHaveBeenCalledTimes(1);
  });

  it('无已有结果或不是 DRAFT → CHECKED 时不触发', () => {
    const onRecalc = vi.fn();
    const draft = [{ stream_id: 's-1', sign_status: 'DRAFT' }];
    const checked = [{ stream_id: 's-1', sign_status: 'CHECKED' }];
    const { rerender } = render(
      <Harness streams={draft} streamId="s-1" hasResult={false} onRecalc={onRecalc} />,
    );
    rerender(<Harness streams={checked} streamId="s-1" hasResult={false} onRecalc={onRecalc} />);
    expect(onRecalc).not.toHaveBeenCalled();

    rerender(<Harness streams={checked} streamId="s-1" hasResult={false} onRecalc={onRecalc} />);
    expect(onRecalc).not.toHaveBeenCalled();
  });
});
