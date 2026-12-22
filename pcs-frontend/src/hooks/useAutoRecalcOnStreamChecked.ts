import { useEffect, useRef } from 'react';

interface StreamStatusLike {
  stream_id: string;
  sign_status?: string | null;
}

/**
 * 选中的物流从 DRAFT 变为 CHECKED 后，若已有计算结果则自动重算。
 *
 * 计算页可轮询刷新 streams 列表；本 hook 只比较相邻两次列表快照，
 * 只在 DRAFT → CHECKED 这一跳触发，避免轮询本身反复重算。
 */
export function useAutoRecalcOnStreamChecked(options: {
  streams: StreamStatusLike[];
  streamId: string | undefined;
  hasResult: boolean;
  onRecalc: () => void;
}): void {
  const { streams, streamId, hasResult, onRecalc } = options;
  const statusesRef = useRef<Map<string, string | null | undefined>>(new Map());
  const onRecalcRef = useRef(onRecalc);
  onRecalcRef.current = onRecalc;

  useEffect(() => {
    const next = new Map<string, string | null | undefined>();
    for (const s of streams) next.set(s.stream_id, s.sign_status);
    const previousStatus = streamId ? statusesRef.current.get(streamId) : undefined;
    const currentStatus = streamId ? next.get(streamId) : undefined;
    statusesRef.current = next;
    if (
      streamId &&
      hasResult &&
      previousStatus === 'DRAFT' &&
      currentStatus === 'CHECKED'
    ) {
      onRecalcRef.current();
    }
  }, [streams, streamId, hasResult]);
}
