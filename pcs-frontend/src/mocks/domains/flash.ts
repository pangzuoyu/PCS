/**
 * MSW mock —— FLASH 计算/保存端点（P4-1-3 契约 + 只算不落库）。
 *
 * 只算不落库（200，无 calc_id / record_hash / outlet）：
 * - `POST /api/v1/flash/calculate`
 * - `POST /api/v1/flash/bubble`
 * - `POST /api/v1/flash/dew`
 *
 * 保存计算结果（201，返回 calc_id / record_hash / outlet）：
 * - `POST /api/v1/flash/results`
 * - `POST /api/v1/flash/bubble/results`
 * - `POST /api/v1/flash/dew/results`
 */
import { http, HttpResponse } from 'msw';

import { errorEnvelope, requireMockRole } from '../auth';

const CALC_ROLES = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'] as const;

let seq = 0;

function nextUuid(suffix: number): string {
  seq += 1;
  return `00000000-0000-4000-8000-${String(suffix * 1000 + seq).padStart(12, '0')}`;
}

async function readBody(request: Request): Promise<Record<string, unknown>> {
  try {
    const body = await request.json();
    return body && typeof body === 'object' ? (body as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

function calculateResult(body: Record<string, unknown>): Record<string, unknown> {
  const calcType = typeof body.calc_type === 'string' ? body.calc_type : 'PT_FLASH';
  return {
    vapor_fraction: 0.4,
    y_vapor: [0.62, 0.38],
    x_liquid: [0.24, 0.76],
    P_Pa: typeof body.P_Pa === 'number' ? body.P_Pa : 1_000_000,
    ...(calcType === 'PH_FLASH' && typeof body.H_target === 'number'
      ? { enthalpy: body.H_target }
      : {}),
    ...(calcType === 'PS_FLASH' && typeof body.S_target === 'number'
      ? { entropy: body.S_target }
      : {}),
  };
}

export const flashHandlers = [
  http.post('/api/v1/flash/calculate', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const calcType = typeof body.calc_type === 'string' ? body.calc_type : 'PT_FLASH';
    return HttpResponse.json({
      calc_type: calcType,
      stream_id: body.stream_id,
      result: calculateResult(body),
    });
  }),

  http.post('/api/v1/flash/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const calcType = typeof body.calc_type === 'string' ? body.calc_type : 'PT_FLASH';
    return HttpResponse.json(
      {
        calc_id: nextUuid(1),
        calc_type: calcType,
        record_hash: `abcdef0123456${String(seq).padStart(3, '0')}`.slice(0, 16),
        stream_id: body.stream_id,
        lineage_ids: [nextUuid(2)],
        result: calculateResult(body),
        outlet_stream_id: nextUuid(3),
        outlet_stream_name: `FLASH-OUT-${String(seq).padStart(3, '0')}`,
      },
      { status: 201 },
    );
  }),

  http.post('/api/v1/flash/bubble', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const mode = body.mode === 'P' ? 'P' : 'T';
    return HttpResponse.json({
      calc_type: 'BUBBLE_POINT',
      stream_id: body.stream_id,
      bubble_T_K: mode === 'T' ? null : 320.5,
      bubble_P_Pa: mode === 'P' ? null : 1_100_000,
    });
  }),

  http.post('/api/v1/flash/bubble/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const mode = body.mode === 'P' ? 'P' : 'T';
    return HttpResponse.json(
      {
        calc_id: nextUuid(4),
        calc_type: 'BUBBLE_POINT',
        record_hash: `bbbbbb0123456${String(seq).padStart(3, '0')}`.slice(0, 16),
        stream_id: body.stream_id,
        bubble_T_K: mode === 'T' ? null : 320.5,
        bubble_P_Pa: mode === 'P' ? null : 1_100_000,
        outlet_stream_id: nextUuid(5),
        outlet_stream_name: `FLASH-BUBBLE-${String(seq).padStart(3, '0')}`,
      },
      { status: 201 },
    );
  }),

  http.post('/api/v1/flash/dew', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const mode = body.mode === 'P' ? 'P' : 'T';
    return HttpResponse.json({
      calc_type: 'DEW_POINT',
      stream_id: body.stream_id,
      dew_T_K: mode === 'T' ? null : 330.5,
      dew_P_Pa: mode === 'P' ? null : 900_000,
    });
  }),

  http.post('/api/v1/flash/dew/results', async ({ request }) => {
    const denied = requireMockRole(request, CALC_ROLES);
    if (denied) return denied;
    const body = await readBody(request);
    if (typeof body.stream_id !== 'string' || !body.stream_id) {
      return HttpResponse.json(
        errorEnvelope('FLASH_INPUT_ERROR', '必须给 stream_id'),
        { status: 422 },
      );
    }
    const mode = body.mode === 'P' ? 'P' : 'T';
    return HttpResponse.json(
      {
        calc_id: nextUuid(6),
        calc_type: 'DEW_POINT',
        record_hash: `cccccc0123456${String(seq).padStart(3, '0')}`.slice(0, 16),
        stream_id: body.stream_id,
        dew_T_K: mode === 'T' ? null : 330.5,
        dew_P_Pa: mode === 'P' ? null : 900_000,
        outlet_stream_id: nextUuid(7),
        outlet_stream_name: `FLASH-DEW-${String(seq).padStart(3, '0')}`,
      },
      { status: 201 },
    );
  }),
];
