/**
 * MSW handlers —— 离线 mock server 的**聚合模块**（P45-0-5 + QA 2026-09-16）
 *
 * ⚠️ **TODO-098**：本文件原先是 1926 行的巨型文件 ⇒ 已拆成
 *   - `src/mocks/fixtures.ts` —— 跨域共用的 fixture / helper / 类型别名
 *   - `src/mocks/domains/*.ts` —— 按域拆开的 handler 数组
 *   - 本文件 —— **只做 re-export + 拼数组**（公开 API 不变）
 *
 * `handlers` = OpenAPI 契约端点（meta 5 端点，OpenAPI drift 校验覆盖）
 * `devOnlyMockHandlers` = dev-only mock（mock-login + seed 数据端点，
 *                          不参与 OpenAPI drift 校验，仅 dev 环境可见）
 *
 * ## ⚠️ 注册顺序即语义（MSW「先匹配先赢」）
 *
 * `devOnlyMockHandlers` 与 `handlers` 两组的**组内相对顺序**在拆分后
 * **逐字保留**（拆分只搬位置，不改顺序）⇒ ⇒ ⇒ 端点集合、路径、方法、
 * 响应体、状态码、请求头判断、错误信封**零变化**。
 *
 * ## 哪些 fixture 有契约、哪些没有（2026-10-18，评审 #24）
 *
 * 30 个 mock 端点里只有 **24 个在 OpenAPI 里**，另外 6 个是刻意 mock-only
 * （`auth/mock-login`、`pms`、`bedd`、`pipe-line-list`、
 * `config/assets/{id}/revisions`）—— 它们**没有契约可漂移**，标注不了也不该标注。
 * 那 5 个端点的数据归 `seed/` 或 `domains/assetVersions.ts` 的 `seedRevisions`。
 *
 * ⚠️ **`notifications` 已于 2026-10-21（P9A 收口）从 mock-only 名单里划掉** ——
 * P9A 交付了真的 `GET /notifications`（契约里有）⇒ 它**不再是**「没有契约可漂移」
 * 的那类。此前它返回**前端自造数组**（`category`/`summary`/`issued_at`/`unread`）
 * ⇒ 把「真端点返回 `{items, unread_count}`」这个漂移**藏住了** ⇒
 * 生产构建下 `MainLayout` 整个壳崩（TODO-065）。
 * ⇒ 现在通知 / 待办的 mock 一律**取契约类型**。
 *
 * 有契约的那些里，可标注的响应体一律用**生成的 OpenAPI 类型**标注。
 * 标注之前它们全是裸字面量：docstring 写着「OpenAPI drift 校验覆盖」，
 * 可那个校验只比 `required` 数组（`scripts/check-api-drift.sh:64`），
 * 字段**改名**与**改类型**都照过 —— 覆盖范围比那句话写的小得多。
 */
import { MOCK_TOKEN } from "./seed/meta";
import { signatureMatrixHandlers } from "./signatureMatrices";
import { changeNoticeHandlers } from "./changeNotices";
import { projectTemplateHandlers } from "./projectTemplates";
import {
  configApprovalMockHandlers,
  configAssetAuthoringMockHandlers,
  configAssetTransitionHandlers,
} from "./configAssets";
import { streamSymbolHandlers } from "./domains/streamSymbols";
import { configTemplateMockHandlers } from "./configTemplates";
import { pipeCodeHandlers } from "./domains/pipeCodes";
import { equipmentCodeHandlers } from "./domains/equipmentCodes";
import { flashHandlers } from "./domains/flash";
import { calcModuleHandlers } from "./domains/calcModules";
import { psvCalcHandlers } from "./domains/psvCalc";
import { pipeCalcHandlers } from "./domains/pipeCalc";
import { batchCCalcHandlers } from "./domains/batchCCalc";

import { authHandlers } from "./domains/auth";
import { streamHandlers } from "./domains/streams";
import { configHandlers } from "./domains/config";
import { notificationHandlers } from "./domains/notifications";
import { assetVersionHandlers } from "./domains/assetVersions";
import { calcHandlers } from "./domains/calc";
import { utilHandlers } from "./domains/util";
import { auditHandlers } from "./domains/audit";
import { resultRecordHandlers } from "./domains/resultRecords";
import { deliverableHandlers } from "./domains/deliverables";
import { contractGroupHandlers } from "./domains/contract";

// === TODO-079 签署矩阵管理面（P9A-DLV-011 T3 的前端）===
// ⚠️ 这组端点**已在 OpenAPI 契约里**（P9A-DLV-011 交付）⇒ mock 形状必须与
// 契约一致（`components['schemas'][...]`）⇒ 放在 `handlers` 组（参与 drift
// 校验），不是 dev-only。
export const mockAuthToken = MOCK_TOKEN;

/**
 * dev-only mock 端点组。
 *
 * ⚠️ **顺序即语义** ⇒ ⇒ ⇒ 下列展开顺序与拆分前**逐字一致**：
 *   认证 → 物流 SIM → 配置域 → 通知/待办 → 资产版本 → 计算类 →
 *   util → 审计 → 结果记录 → 交付物。
 */
export const devOnlyMockHandlers = [
  ...authHandlers,
  ...streamHandlers,
  ...configHandlers,
  ...configApprovalMockHandlers,
  ...configAssetAuthoringMockHandlers,
  ...configTemplateMockHandlers,
  ...notificationHandlers,
  ...assetVersionHandlers,
  ...calcHandlers,
  ...utilHandlers,
  ...auditHandlers,
  ...resultRecordHandlers,
  ...deliverableHandlers,
];

/** 后端 OpenAPI 契约端点（meta 5 端点）。test 端 OpenAPI drift 校验只针对这一组，
 * devOnlyMockHandlers 通过拼接传入 setupWorker。
 *
 * ⚠️ **项目模板治理面（批 F · TODO-314）在这组里** —— 它的 6 个端点
 * **全在 OpenAPI 里** ⇒ ⇒ ⇒ 参与 drift 校验（不是 dev-only）。
 * ⚠️ 放这里（而不是只加到 `contractHandlers`）是因为 **`browser.ts` 只展开
 * `handlers`** ⇒ ⇒ ⇒ 不进 `handlers` ⇒ ⇒ ⇒ dev 浏览器里必然 404（bug-2068）。 */
export const handlers = [
  ...contractGroupHandlers,
  ...projectTemplateHandlers,
  // ⚠️ **配置资产流转四端点**（批 F · TODO-312）：`POST /api/v1/config/assets/
  //    {asset_id}/{submit|approve|publish|obsolete}` **全在契约里** ⇒ ⇒ ⇒
  //    放**契约组**（参与 drift 校验）⇒ ⇒ ⇒ 之前漏了它们 ⇒ dev 里点「提交」
  //    **404**（2026-12-16 浏览器回归实测）⇒ ⇒ ⇒ 前端入口交付时**必须**同时
  //    交付 mock handler。
  ...configAssetTransitionHandlers,
  // ⚠️ 管道编号及物流代码（项目作用域符号表）五端点均在契约里 ⇒ 放契约组。
  ...streamSymbolHandlers,
  // ⚠️ 项目级管道代码格式配置 / 生成 / 校验端点均在契约里 ⇒ 放契约组。
  ...pipeCodeHandlers,
  // 设备编号模板（公司级/项目级）与编号校验端点均在契约里 ⇒ 放契约组。
  ...equipmentCodeHandlers,
  // ⚠️ FLASH 计算三端点均在契约里 ⇒ 放契约组。
  ...flashHandlers,
  // 火炬 / 过滤 / 明渠 / 成本估算计算端点（均在契约里）⇒ 放契约组。
  ...calcModuleHandlers,
  // PSV 批 A 五入口（calculate / results POST / results GET）均在契约里。
  ...psvCalcHandlers,
  // PIPE 批 B 十二入口（calculate / results POST / results GET）均在契约里。
  ...pipeCalcHandlers,
  // 批 C 六入口 + 参考表 + restriction 既有端点均在契约里 ⇒ 放契约组。
  ...batchCCalcHandlers,
];

/** 契约端点（参与 OpenAPI drift 校验）：meta 5 端点 + 签署矩阵 + 变更单。 */
export const contractHandlers = [...handlers, ...signatureMatrixHandlers, ...changeNoticeHandlers];

// === 共享 fixture / helper 的再导出（**公开 API 不变**）===
// ⚠️ 这些符号原先在 `handlers.ts` 里定义并被 10 个测试文件 import ⇒
//   拆分后仍从 `handlers.ts` 取（否则调用方全要改）。
export {
  buildBatchSubmitNotFoundResponse,
  buildBatchSubmitResponse,
  buildCoolTowerResult,
  buildLineageGraph,
  buildNotificationList,
  buildReviewLog,
  buildTodoList,
  isAuthed,
  mockMerkelResponse,
  mockPsvStandardProfile,
} from "./fixtures";
