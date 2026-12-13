/**
 * MSW browser worker — dev 环境挂载（P45-0-5）
 * 生产构建时不挂（main.tsx 用 import.meta.env.DEV 判断）。
 */
import { setupWorker } from "msw/browser";

import { handlers, devOnlyMockHandlers } from "./handlers";
import { reportBuilderHandlers } from "./reportBuilder";
import { signatureMatrixHandlers } from "./signatureMatrices";
import { changeNoticeHandlers } from "./changeNotices";
import { signFlowHandlers } from "./signFlow";
import { systemSettingsHandlers } from "./systemSettings";
import { importHandlers } from "./imports";
import { resultPostHandlers } from "./results";

export const worker = setupWorker(
  ...handlers,
  ...devOnlyMockHandlers,
  // TODO-079 / TODO-083（P9A-DLV-011 的前端面）：签署矩阵管理 + 变更单三端点。
  // ⚠️ 这两组端点**已在 OpenAPI 契约里**（P9A-DLV-011 交付）⇒ 放**契约组**
  // （参与 drift 校验），不是 dev-only。
  ...signatureMatrixHandlers,
  ...changeNoticeHandlers,
  // P9B-2（签署流程 + ADMIN）：交付物写面 / 记录批注与写动作 / ADMIN 三端点。
  // ⚠️ 全都在契约里 ⇒ 放**契约组**（参与 drift 校验），形状取契约类型。
  ...signFlowHandlers,
  // P9B-3（T5）：系统参数 GET/PUT —— 在契约里 ⇒ 放**契约组**（参与 drift 校验）。
  ...systemSettingsHandlers,
  // SIM 导入（TODO-243）：Excel 模板下载 / 预览 / 提交 ⇒ 三个端点都在契约里
  // ⇒ ⇒ ⇒ 放**契约组**（参与 drift 校验）。
  ...importHandlers,
  // 结果记录 POST（TODO-278）：其余 5 类结果记录的「存为结果」⇒ 有状态
  // （落进 `src/mocks/store.ts`）⇒ ⇒ ⇒ 「保存后看到新行」在 mock 通道也成立。
  ...resultPostHandlers,
  // REPORT_BUILDER（b10-b12 / c6）：真 client 打真后端会 401 ——
  // dev 的 mock-login 返回的是假 token。详见 reportBuilder.ts 头注。
  ...reportBuilderHandlers,
);