/**
 * 签署矩阵管理 API 客户端（TODO-070 · P9A-DLV-011 T3 的前端面）。
 *
 * ## 为什么类型**全部**取生成的 OpenAPI 类型
 *
 * 手写 `interface Matrix { ... }` = **第二个真相源** ⇒ 契约改了前端不红 ⇒
 * 上线才炸（本仓已为同类漂移付过代价，见 `src/mocks/handlers.ts` 顶部注释）。
 * ⇒ 一律 `components['schemas'][...]`。
 *
 * ## 权限分层（后端裁决，前端只负责**不误导**）
 *
 * | 动作 | 谁能做 |
 * |---|---|
 * | 建/改矩阵**模板** | SYSTEM_ADMIN（全局表） |
 * | 绑定/解绑**项目** | 全局角色 + 项目授权 + **项目内是项目负责人** |
 *
 * ⚠️ 后端对「不是负责人」的绑定请求返 **403 `PROJECT_ROLE_FORBIDDEN`**
 * ⇒ 前端**不预判**能不能绑（角色口径在后端）⇒ 但**要把 403 显示出来**
 * （否则用户只看到「失败」）。
 */
import { api } from './client';
import type { components } from '../types/api';

export type SignatureMatrix = components['schemas']['SignatureMatrixResponse'];
export type SignatureMatrixList = components['schemas']['SignatureMatrixListResponse'];
export type MatrixStep = components['schemas']['MatrixStepResponse'];
export type MatrixStepInput = components['schemas']['MatrixStepInput'];
export type MatrixBinding = components['schemas']['MatrixBindingResponse'];
export type MatrixUnbind = components['schemas']['MatrixUnbindResponse'];
export type SignatureMatrixRequest = components['schemas']['SignatureMatrixRequest'];
export type SignatureMatrixUpdate = components['schemas']['SignatureMatrixUpdateRequest'];
/** 项目绑定的矩阵（含**归一化的步骤**）—— P9B-2 · T-1。 */
export type ProjectMatrixBinding = components['schemas']['ProjectMatrixBindingOut'];
/** 项目绑定的**签发链**矩阵（交付物类型 × 目的）—— 批 2 · Task 2b。 */
export type IssuanceMatrixBinding = components['schemas']['IssuanceMatrixBindingOut'];
export type IssuanceMatrixBindRequest = components['schemas']['IssuanceMatrixBindingRequest'];
export type IssuanceMatrixBindResponse = components['schemas']['IssuanceMatrixBindingResponse'];
export type IssuanceMatrixUnbindResponse = components['schemas']['IssuanceMatrixUnbindResponse'];

/** 矩阵可用的模块（= 后端 `MatrixModule` Literal）。 */
export const MATRIX_MODULES = [
  '*',
  'RECORD',
  'STREAM',
  'EQUIP',
  'CHANGE_NOTICE',
] as const;

/** 矩阵状态（= 后端 `MatrixStatus` Literal）。 */
export const MATRIX_STATUSES = ['DRAFT', 'PENDING', 'ACTIVE', 'OBSOLETE'] as const;

/**
 * 矩阵侧**版本目的允许集 = 11 值**（人裁 2026-12-18 §③）。
 *
 * ⚠️ 版本侧 13 值（`VERSION_PURPOSE_VALUES`），矩阵侧**少 2 值** ——
 * `INTER_DISCIPLINE_CHECK` / `INTERNAL_REVIEW` 是**内部审查**，不产生签署步骤
 * ⇒ ⇒ ⇒ 矩阵上写这两个值 ⇒ 那张矩阵「一步都签不了」⇒ ⇒ ⇒ 后端写入侧
 * 422 `SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED` ⇒ ⇒ ⇒ 前端**只给能写的选项**
 * （少一个选项 = 少一次 422），但**不预判**别的校验。
 */
export const MATRIX_VERSION_PURPOSES = [
  'CUSTOMER_REVIEW',
  'RE_CUSTOMER_REVIEW',
  'ISSUED_FOR_DESIGN',
  'ISSUED_FOR_PURCHASE',
  'ISSUED_FOR_CONSTRUCTION',
  'ISSUED_FOR_USE',
  'ISSUED_FOR_BID',
  'ISSUED_FOR_CHANGE',
  'AS_BUILT',
  'INFORMATION_ONLY',
  'VOID',
] as const;

export interface MatrixListParams {
  module?: string;
  status?: string;
  limit?: number;
  offset?: number;
}

export const signatureMatricesApi = {
  /** 列矩阵模板（全局配置 ⇒ 不按项目过滤）。 */
  list: (params?: MatrixListParams): Promise<SignatureMatrixList> =>
    api.get<SignatureMatrixList>('/signature-matrices', { params }).then((r) => r.data),

  get: (matrixId: string): Promise<SignatureMatrix> =>
    api.get<SignatureMatrix>(`/signature-matrices/${matrixId}`).then((r) => r.data),

  create: (body: SignatureMatrixRequest): Promise<SignatureMatrix> =>
    api.post<SignatureMatrix>('/signature-matrices', body).then((r) => r.data),

  update: (
    matrixId: string,
    body: SignatureMatrixUpdate,
  ): Promise<SignatureMatrix> =>
    api
      .put<SignatureMatrix>(`/signature-matrices/${matrixId}`, body)
      .then((r) => r.data),

  /** 把矩阵绑到「项目 × 模块」（换绑 = 改同一行）。 */
  bind: (projectId: string, body: { module: string; matrix_id: string }): Promise<MatrixBinding> =>
    api
      .post<MatrixBinding>(`/projects/${projectId}/signature-matrices`, body)
      .then((r) => r.data),

  /**
   * 列项目绑的矩阵（含**归一化的步骤**）—— P9B-2 · T-1。
   *
   * ⚠️ **前端要的是「第 1 步该谁签」** ⇒ 步骤由后端归一化（前端**不**自己
   * 解析 `steps_json` ⇒ 不出现第二份解析逻辑）。
   * ⚠️ 项目**没绑** ⇒ **空列表**（不是 404）⇒ 前端**不猜**（不禁用按钮）
   * ⇒ 后端 422 `RECORD_APPROVAL_MATRIX_NOT_BOUND` 兜底。
   */
  listProjectBindings: (projectId: string): Promise<ProjectMatrixBinding[]> =>
    api
      .get<ProjectMatrixBinding[]>(`/projects/${projectId}/signature-matrices`)
      .then((r) => r.data),

  /** 解绑（本来就没绑 ⇒ `unbound=false`，**不是** 404）。 */
  unbind: (projectId: string, module: string): Promise<MatrixUnbind> =>
    api
      .delete<MatrixUnbind>(`/projects/${projectId}/signature-matrices/${module}`)
      .then((r) => r.data),

  // ------------------------------------------------------------------
  // ⚠️ **签发链**（批 2 · Task 2b）—— 与上面那组**不是一件事**
  //
  // 批准链 = 项目 × **模块**（记录送审）；
  // 签发链 = 项目 × (**交付物类型** × **目的**)（交付物签发）
  // ⇒ ⇒ ⇒ 两组端点**分开** ⇒ ⇒ ⇒ 批准链那张表**一个字都没动**。
  // ------------------------------------------------------------------

  /**
   * 列本项目在 (交付物类型 × 目的) 上绑的签发矩阵（含**归一化的步骤**）。
   *
   * ⚠️ 没绑 ⇒ **空列表**（不是 404）⇒ 前端**不猜**（不禁用按钮）。
   */
  listIssuanceBindings: (projectId: string): Promise<IssuanceMatrixBinding[]> =>
    api
      .get<IssuanceMatrixBinding[]>(`/projects/${projectId}/issuance-matrix-bindings`)
      .then((r) => r.data),

  /** 把矩阵绑到「项目 × 交付物类型 × 目的」（换绑 = 改同一行）。 */
  bindIssuance: (
    projectId: string,
    body: IssuanceMatrixBindRequest,
  ): Promise<IssuanceMatrixBindResponse> =>
    api
      .post<IssuanceMatrixBindResponse>(`/projects/${projectId}/issuance-matrix-bindings`, body)
      .then((r) => r.data),

  /** 解绑签发矩阵（本来就没绑 ⇒ `unbound=false`，**不是** 404）。 */
  unbindIssuance: (
    projectId: string,
    docType: string,
    versionPurpose: string,
  ): Promise<IssuanceMatrixUnbindResponse> =>
    api
      .delete<IssuanceMatrixUnbindResponse>(
        `/projects/${projectId}/issuance-matrix-bindings/${docType}/${versionPurpose}`,
      )
      .then((r) => r.data),
};
