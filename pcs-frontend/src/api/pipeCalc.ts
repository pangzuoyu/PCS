/**
 * PIPE 批 B 计算 API 客户端（12 个入口 × 3 端点）。
 *
 * 每个入口：
 * - `POST /pipe/<entry>/calculate`（200 只算）
 * - `POST /pipe/<entry>/results`（201 落库）
 * - `GET  /pipe/<entry>/results?project_id=&skip=&limit=`（列表）
 */
import { api } from './client';
import type {
  Api14eErosionCalcResponse,
  Api14eErosionRequest,
  Api14eErosionResultListResponse,
  Api14eErosionResultResponse,
  Api14ePipeChainCalcResponse,
  Api14ePipeChainRequest,
  Api14ePipeChainResultListResponse,
  Api14ePipeChainResultResponse,
  Api14ePipeSizeCalcResponse,
  Api14ePipeSizeRequest,
  Api14ePipeSizeResultListResponse,
  Api14ePipeSizeResultResponse,
  Api14ePressureDropCalcResponse,
  Api14ePressureDropRequest,
  Api14ePressureDropResultListResponse,
  Api14ePressureDropResultResponse,
  BeggsBrillCalcResponse,
  BeggsBrillRequest,
  BeggsBrillResultListResponse,
  BeggsBrillResultResponse,
  CunliffeSlugCatcherCalcResponse,
  CunliffeSlugCatcherRequest,
  CunliffeSlugCatcherResultListResponse,
  CunliffeSlugCatcherResultResponse,
  EatonHoldupCalcResponse,
  EatonHoldupRequest,
  EatonHoldupResultListResponse,
  EatonHoldupResultResponse,
  LineSizingCalcResponse,
  LineSizingRequest,
  LineSizingResultListResponse,
  LineSizingResultResponse,
  LinkedLineSizingResultListResponse,
  LinkedLineSizingResultResponse,
  LinkedLinesRequest,
  SalamaVenkateshErosionCalcResponse,
  SalamaVenkateshErosionRequest,
  SalamaVenkateshErosionResultListResponse,
  SalamaVenkateshErosionResultResponse,
  WallThicknessSeamlessCalcResponse,
  WallThicknessSeamlessRequest,
  WallThicknessSeamlessResultListResponse,
  WallThicknessSeamlessResultResponse,
  WallThicknessWeldedCalcResponse,
  WallThicknessWeldedRequest,
  WallThicknessWeldedResultListResponse,
  WallThicknessWeldedResultResponse,
} from './pipeCalcTypes';

export interface ListParams {
  skip?: number;
  limit?: number;
}

function makeEntry<Req, Calc, Rec, List>(slug: string) {
  return {
    calculate: (req: Req): Promise<Calc> =>
      api.post<Calc>(`/pipe/${slug}/calculate`, req).then((r) => r.data),
    save: (req: Req): Promise<Rec> =>
      api.post<Rec>(`/pipe/${slug}/results`, req).then((r) => r.data),
    list: (projectId: string, params?: ListParams): Promise<List> =>
      api
        .get<List>(`/pipe/${slug}/results`, {
          params: { project_id: projectId, ...params },
        })
        .then((r) => r.data),
  };
}

export const pipeCalcApi = {
  lineSizing: makeEntry<
    LineSizingRequest,
    LineSizingCalcResponse,
    LineSizingResultResponse,
    LineSizingResultListResponse
  >('line-sizing'),
  linkedLines: makeEntry<
    LinkedLinesRequest,
    LineSizingCalcResponse[],
    LinkedLineSizingResultResponse[],
    LinkedLineSizingResultListResponse
  >('line-sizing/chain'),
  eatonHoldup: makeEntry<
    EatonHoldupRequest,
    EatonHoldupCalcResponse,
    EatonHoldupResultResponse,
    EatonHoldupResultListResponse
  >('eaton-holdup'),
  cunliffeSlugCatcher: makeEntry<
    CunliffeSlugCatcherRequest,
    CunliffeSlugCatcherCalcResponse,
    CunliffeSlugCatcherResultResponse,
    CunliffeSlugCatcherResultListResponse
  >('cunliffe-slug-catcher'),
  api14eErosion: makeEntry<
    Api14eErosionRequest,
    Api14eErosionCalcResponse,
    Api14eErosionResultResponse,
    Api14eErosionResultListResponse
  >('api14e-erosion-velocity'),
  api14ePressureDrop: makeEntry<
    Api14ePressureDropRequest,
    Api14ePressureDropCalcResponse,
    Api14ePressureDropResultResponse,
    Api14ePressureDropResultListResponse
  >('api14e-pressure-drop'),
  salamaVenkatesh: makeEntry<
    SalamaVenkateshErosionRequest,
    SalamaVenkateshErosionCalcResponse,
    SalamaVenkateshErosionResultResponse,
    SalamaVenkateshErosionResultListResponse
  >('salama-venkatesh-erosion'),
  api14ePipeSize: makeEntry<
    Api14ePipeSizeRequest,
    Api14ePipeSizeCalcResponse,
    Api14ePipeSizeResultResponse,
    Api14ePipeSizeResultListResponse
  >('api14e-pipe-size'),
  api14ePipeChain: makeEntry<
    Api14ePipeChainRequest,
    Api14ePipeChainCalcResponse,
    Api14ePipeChainResultResponse,
    Api14ePipeChainResultListResponse
  >('api14e-pipe-chain'),
  beggsBrill: makeEntry<
    BeggsBrillRequest,
    BeggsBrillCalcResponse,
    BeggsBrillResultResponse,
    BeggsBrillResultListResponse
  >('beggs-brill'),
  wallThicknessSeamless: makeEntry<
    WallThicknessSeamlessRequest,
    WallThicknessSeamlessCalcResponse,
    WallThicknessSeamlessResultResponse,
    WallThicknessSeamlessResultListResponse
  >('wall-thickness-seamless'),
  wallThicknessWelded: makeEntry<
    WallThicknessWeldedRequest,
    WallThicknessWeldedCalcResponse,
    WallThicknessWeldedResultResponse,
    WallThicknessWeldedResultListResponse
  >('wall-thickness-welded'),
};
