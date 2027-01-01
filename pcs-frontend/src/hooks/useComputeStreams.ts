import { useEffect, useRef, useState } from 'react';
import { streamApi } from '../api/stream';
import { petroleumApi } from '../api/petroleum';
import type { PetroleumMixtureProperties, PetroleumStreamEstimateResponse } from '../api/petroleum';
import { useProjectScope } from './useProjectScope';
import type { Stream } from '../types/stream';

export interface ComputeStreamLite {
  stream_id: string;
  /** 契约字段（管段物流号）；旧测试 fixture 可能只带 tag_number。 */
  stream_name?: string;
  tag_number?: string;
  sign_status: string;
  data_mode?: Stream['data_mode'];
  phase?: Stream['phase'];
  temp?: number | null;
  press?: number | null;
  mass_flow?: number | null;
  actual_vol_flow?: number | null;
  std_gas_flow?: number | null;
  volumetric_flow?: number | null;
  molecular_weight?: number | null;
  vapor_mw?: number | null;
  vapor_z?: number | null;
  liquid_compressibility_factor?: number | null;
  liquid_density?: number | null;
  liquid_viscosity_dynamic?: number | null;
  liquid_viscosity_kinematic?: number | null;
  liquid_specific_heat?: number | null;
  liquid_thermal_conductivity?: number | null;
  liquid_surface_tension?: number | null;
  liquid_mass_rate?: number | null;
  liquid_actual_m3hr?: number | null;
  vapor_pressure?: number | null;
  tvp?: number | null;
  specific_gravity?: number | null;
  critical_press?: number | null;
  vapor_normal_m3hr?: number | null;
  vapor_fraction?: number | null;
  liquid_fraction?: number | null;
  is_mixed_phase?: boolean | null;
  vapor_density?: number | null;
  vapor_viscosity?: number | null;
  vapor_cp?: number | null;
  vapor_thermal_cond?: number | null;
  vapor_mass_rate?: number | null;
  vapor_actual_m3hr?: number | null;
  /** 总组成 CAS→摩尔分率：FLASH 把后端 x/y 数组映射为组分键时使用。 */
  composition_json?: Record<string, number> | null;
  pseudo_components_json?: Stream['pseudo_components_json'];
}

/** 下游计算依赖的石油物流核心标量物性。 */
const PETROLEUM_SCALAR_KEYS = [
  'molecular_weight',
  'liquid_density',
  'liquid_viscosity_dynamic',
  'liquid_viscosity_kinematic',
  'specific_gravity',
  'critical_press',
] as const;

/** 石油物流有虚拟组分但缺标量物性或组成 ⇒ 下游页面需直接调用 resolve 接口。 */
export function needsPetroleumResolution(s: ComputeStreamLite): boolean {
  if (s.data_mode !== 'PETROLEUM' || !s.pseudo_components_json?.length) return false;
  if (PETROLEUM_SCALAR_KEYS.some((key) => s[key] == null)) return true;
  return !s.composition_json || Object.keys(s.composition_json).length === 0;
}

/** 把 resolve 接口返回的混合物物性与虚拟组分组成合并到前端物流条目。 */
export function applyPetroleumMixture(
  s: ComputeStreamLite,
  mixture: PetroleumMixtureProperties,
  components?: Array<{
    name?: string;
    composition_key?: string | null;
    mole_fraction?: number | null;
    weight_fraction?: number | null;
  }>,
): ComputeStreamLite {
  let composition = s.composition_json;
  if ((!composition || Object.keys(composition).length === 0) && components?.length) {
    composition = {};
    const missing = components.every((c) => c.mole_fraction == null && c.weight_fraction == null);
    for (const c of components) {
      const key = c.composition_key ?? `PSEUDO:${c.name ?? '未知组分'}`;
      const fraction = missing
        ? 1 / components.length
        : (c.mole_fraction ?? c.weight_fraction ?? 0);
      composition[key] = fraction;
    }
  }
  return {
    ...s,
    composition_json: composition,
    molecular_weight: s.molecular_weight ?? mixture.molecular_weight,
    critical_press: s.critical_press ?? mixture.critical_press_pa,
    specific_gravity: s.specific_gravity ?? mixture.specific_gravity,
    liquid_density: s.liquid_density ?? mixture.liquid_density,
    liquid_viscosity_kinematic:
      s.liquid_viscosity_kinematic ?? mixture.liquid_viscosity_kinematic,
    liquid_viscosity_dynamic: s.liquid_viscosity_dynamic ?? mixture.liquid_viscosity_dynamic,
  };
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
  const petroleumMixtureCache = useRef(new Map<string, PetroleumStreamEstimateResponse>());
  const petroleumResolveFailed = useRef(new Set<string>());

  useEffect(() => {
    if (streamsProp !== undefined || !projectId) return;
    let cancelled = false;
    const load = async () => {
      try {
        const list = await streamApi.list(projectId);
        if (cancelled) return;
        const mapped = list.map((s) => ({
          stream_id: s.stream_id,
          stream_name: s.stream_name,
          sign_status: s.sign_status,
          data_mode: s.data_mode,
          phase: s.phase,
          temp: s.temp,
          press: s.press,
          mass_flow: s.mass_flow,
          actual_vol_flow: s.actual_vol_flow,
          std_gas_flow: s.std_gas_flow,
          volumetric_flow: s.volumetric_flow,
          molecular_weight: s.molecular_weight,
          vapor_mw: s.vapor_mw,
          vapor_z: s.vapor_z,
          liquid_compressibility_factor: s.liquid_compressibility_factor,
          liquid_density: s.liquid_density,
          liquid_viscosity_dynamic: s.liquid_viscosity_dynamic,
          liquid_viscosity_kinematic: s.liquid_viscosity_kinematic,
          liquid_specific_heat: s.liquid_specific_heat,
          liquid_thermal_conductivity: s.liquid_thermal_conductivity,
          liquid_surface_tension: s.liquid_surface_tension,
          liquid_mass_rate: s.liquid_mass_rate,
          liquid_actual_m3hr: s.liquid_actual_m3hr,
          vapor_pressure: s.tvp ?? null,
          tvp: s.tvp ?? null,
          specific_gravity: s.specific_gravity,
          critical_press: s.critical_press,
          vapor_normal_m3hr: s.vapor_normal_m3hr,
          vapor_fraction: s.vapor_fraction,
          liquid_fraction: s.liquid_fraction,
          is_mixed_phase: s.is_mixed_phase,
          vapor_density: s.vapor_density,
          vapor_viscosity: s.vapor_viscosity,
          vapor_cp: s.vapor_cp,
          vapor_thermal_cond: s.vapor_thermal_cond,
          vapor_mass_rate: s.vapor_mass_rate,
          vapor_actual_m3hr: s.vapor_actual_m3hr,
          composition_json: s.composition_json,
          pseudo_components_json: s.pseudo_components_json,
        }));
        const hydrated = await Promise.all(
          mapped.map(async (s) => {
            if (!needsPetroleumResolution(s)) return s;
            const cached = petroleumMixtureCache.current.get(s.stream_id);
            if (cached) return applyPetroleumMixture(s, cached.mixture, cached.components);
            if (petroleumResolveFailed.current.has(s.stream_id)) return s;
            try {
              const resolved = await petroleumApi.resolveStream(s.stream_id, false);
              petroleumMixtureCache.current.set(s.stream_id, resolved);
              return applyPetroleumMixture(s, resolved.mixture, resolved.components);
            } catch {
              petroleumResolveFailed.current.add(s.stream_id);
              return s;
            }
          }),
        );
        if (!cancelled) setFetched(hydrated);
      } catch {
        if (!cancelled) setFetched([]);
      }
    };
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
