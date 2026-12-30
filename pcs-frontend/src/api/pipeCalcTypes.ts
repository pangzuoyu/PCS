/**
 * PIPE 批 B 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`）。
 *
 * 12 个入口（6 个模块）：单相管线 / 串联管线 / Eaton 持液率 /
 * Cunliffe slug catcher / API14E 冲蚀速度 / API14E 压降 /
 * Salama-Venkatesh 冲蚀速度 / API14E 管径 / API14E 选径链 /
 * Beggs-Brill 持液率 / 无缝管壁厚 / 焊接管壁厚。
 */
import type { components } from '../types/api';

type Schemas = components['schemas'];

// 1. 单相管线
export type LineSizingFields = Schemas['LineSizingFields'];
export type LineSizingRequest = Schemas['LineSizingRequest'];
export type LineSizingCalcResponse = Schemas['LineSizingCalcResponse'];
export type LineSizingResultResponse = Schemas['LineSizingResultResponse'];
export type LineSizingResultListResponse = Schemas['LineSizingResultListResponse'];
export type LinkedLinesRequest = Schemas['LinkedLinesRequest'];
export type LinkedLineSizingResultResponse =
  Schemas['LinkedLineSizingResultResponse'];
export type LinkedLineSizingResultListResponse =
  Schemas['LinkedLineSizingResultListResponse'];

// 2. Eaton 持液率
export type EatonHoldupRequest = Schemas['EatonHoldupRequest'];
export type EatonHoldupCalcResponse = Schemas['EatonHoldupCalcResponse'];
export type EatonHoldupResultResponse = Schemas['EatonHoldupResultResponse'];
export type EatonHoldupResultListResponse =
  Schemas['EatonHoldupResultListResponse'];

// 3. Cunliffe slug catcher
export type CunliffeSlugCatcherRequest = Schemas['CunliffeSlugCatcherRequest'];
export type CunliffeSlugCatcherCalcResponse =
  Schemas['CunliffeSlugCatcherCalcResponse'];
export type CunliffeSlugCatcherResultResponse =
  Schemas['CunliffeSlugCatcherResultResponse'];
export type CunliffeSlugCatcherResultListResponse =
  Schemas['CunliffeSlugCatcherResultListResponse'];

// 4. API14E 冲蚀速度
export type Api14eErosionRequest = Schemas['Api14eErosionRequest'];
export type Api14eErosionCalcResponse = Schemas['Api14eErosionCalcResponse'];
export type Api14eErosionResultResponse =
  Schemas['Api14eErosionResultResponse'];
export type Api14eErosionResultListResponse =
  Schemas['Api14eErosionResultListResponse'];

// 5. API14E 压降
export type Api14ePressureDropRequest = Schemas['Api14ePressureDropRequest'];
export type Api14ePressureDropCalcResponse =
  Schemas['Api14ePressureDropCalcResponse'];
export type Api14ePressureDropResultResponse =
  Schemas['Api14ePressureDropResultResponse'];
export type Api14ePressureDropResultListResponse =
  Schemas['Api14ePressureDropResultListResponse'];

// 6. Salama-Venkatesh 冲蚀速度
export type SalamaVenkateshErosionRequest =
  Schemas['SalamaVenkateshErosionRequest'];
export type SalamaVenkateshErosionCalcResponse =
  Schemas['SalamaVenkateshErosionCalcResponse'];
export type SalamaVenkateshErosionResultResponse =
  Schemas['SalamaVenkateshErosionResultResponse'];
export type SalamaVenkateshErosionResultListResponse =
  Schemas['SalamaVenkateshErosionResultListResponse'];

// 7. API14E 管径
export type Api14ePipeSizeRequest = Schemas['Api14ePipeSizeRequest'];
export type Api14ePipeSizeCalcResponse = Schemas['Api14ePipeSizeCalcResponse'];
export type Api14ePipeSizeResultResponse =
  Schemas['Api14ePipeSizeResultResponse'];
export type Api14ePipeSizeResultListResponse =
  Schemas['Api14ePipeSizeResultListResponse'];

// 8. API14E 选径链
export type Api14ePipeChainRequest = Schemas['Api14ePipeChainRequest'];
export type Api14ePipeChainCalcResponse =
  Schemas['Api14ePipeChainCalcResponse'];
export type Api14ePipeChainResultResponse =
  Schemas['Api14ePipeChainResultResponse'];
export type Api14ePipeChainResultListResponse =
  Schemas['Api14ePipeChainResultListResponse'];

// 9. Beggs-Brill 持液率
export type BeggsBrillRequest = Schemas['BeggsBrillRequest'];
export type BeggsBrillCalcResponse = Schemas['BeggsBrillCalcResponse'];
export type BeggsBrillResultResponse = Schemas['BeggsBrillResultResponse'];
export type BeggsBrillResultListResponse =
  Schemas['BeggsBrillResultListResponse'];

// 10. 无缝管壁厚
export type WallThicknessSeamlessRequest =
  Schemas['WallThicknessSeamlessRequest'];
export type WallThicknessSeamlessCalcResponse =
  Schemas['WallThicknessSeamlessCalcResponse'];
export type WallThicknessSeamlessResultResponse =
  Schemas['WallThicknessSeamlessResultResponse'];
export type WallThicknessSeamlessResultListResponse =
  Schemas['WallThicknessSeamlessResultListResponse'];

// 11. 焊接管壁厚
export type WallThicknessWeldedRequest = Schemas['WallThicknessWeldedRequest'];
export type WallThicknessWeldedCalcResponse =
  Schemas['WallThicknessWeldedCalcResponse'];
export type WallThicknessWeldedResultResponse =
  Schemas['WallThicknessWeldedResultResponse'];
export type WallThicknessWeldedResultListResponse =
  Schemas['WallThicknessWeldedResultListResponse'];
