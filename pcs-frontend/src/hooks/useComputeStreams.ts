import { useEffect, useState } from 'react';
import { streamApi } from '../api/stream';
import { useProjectScope } from './useProjectScope';
import type { Stream } from '../types/stream';

export interface ComputeStreamLite {
  stream_id: string;
  /** 契约字段（管段物流号）；旧测试 fixture 可能只带 tag_number。 */
  stream_name?: string;
  tag_number?: string;
  sign_status: string;
  phase?: Stream['phase'];
  temp?: number | null;
  press?: number | null;
  mass_flow?: number | null;
  actual_vol_flow?: number | null;
  liquid_density?: number | null;
  liquid_viscosity_dynamic?: number | null;
  vapor_pressure?: number | null;
}

/**
 * 计算页物流下拉数据源：
 * - 调用方注入 `streams` 时优先使用（保留现有组件测试的注入方式）；
 * - 未注入时按项目作用域自取 `streamApi.list(projectId)` 并轮询，
 *   供 DRAFT → CHECKED 自动重算 hook 感知状态变化。
 */
export function useComputeStreams(
  streamsProp: ComputeStreamLite[] | undefined,
): ComputeStreamLite[] {
  const [fetched, setFetched] = useState<ComputeStreamLite[]>([]);
  const { projectId } = useProjectScope();

  useEffect(() => {
    if (streamsProp !== undefined || !projectId) return;
    let cancelled = false;
    const load = () =>
      streamApi
        .list(projectId)
        .then((list) => {
          if (cancelled) return;
          setFetched(
            list.map((s) => ({
              stream_id: s.stream_id,
              stream_name: s.stream_name,
              sign_status: s.sign_status,
              phase: s.phase,
              temp: s.temp,
              press: s.press,
              mass_flow: s.mass_flow,
              actual_vol_flow: s.actual_vol_flow,
              liquid_density: s.liquid_density,
              liquid_viscosity_dynamic: s.liquid_viscosity_dynamic,
            })),
          );
        })
        .catch(() => {
          if (!cancelled) setFetched([]);
        });
    void load();
    const timer = window.setInterval(() => void load(), 5000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [projectId, streamsProp]);

  return streamsProp ?? fetched;
}

/** 下拉标签：优先契约字段 stream_name，兼容旧 fixture 的 tag_number。 */
export function computeStreamLabel(s: ComputeStreamLite): string {
  return s.stream_name ?? s.tag_number ?? s.stream_id;
}
