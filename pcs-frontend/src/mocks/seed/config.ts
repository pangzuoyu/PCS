/**
 * CONFIG 资产 seed — 6 条（QA 11 组件实例化 P1）
 *
 * ⚠️ **`category` / `asset_subtype` 按后端**真实语义**写**（裁决实施批 G · TODO-323）
 * —— 此前两条**对不上**：
 * - 「乙烯装置项目模板」标成 `CATEGORY_5`（管道等级/符号）⇒ 而项目模板是
 *   **`CATEGORY_1`**（`project_template_service` 建资产时写死
 *   `category="CATEGORY_1", asset_subtype="PROJECT_TEMPLATE"`）
 * - 「ASME B31.3 标准数据库」标成 `CATEGORY_1`（项目模板）⇒ 而「标准数据库」
 *   在 `CATEGORY_1..6` 里**没有对应项**（`types/configAsset.ts` 的注释已写明）
 *   ⇒ ⇒ ⇒ 不给它造语义 ⇒ 改成**真有的**管道等级库（`CATEGORY_5` + `PIPE_CLASS`）
 *
 * ⚠️ `asset_subtype` 此前**整表没有** ⇒ dev 里「子类」列恒显「—」。
 * 真实取值（后端写的）：`PROJECT_TEMPLATE`（CATEGORY_1）·
 * `PIPE_CLASS` / `STREAM_SYMBOL` / `PIPE_CODE_TEMPLATE`（CATEGORY_5）·
 * 其它类别**不细分** ⇒ `null`。
 *
 * 覆盖 4 类（公式/系数表/模板文件/项目模板）+ 管道等级族 + **5 态**
 * （草稿/待审批/已批准/已发布/已作废）—— ⚠️ 此前**没有 APPROVED** 一条
 * ⇒ ⇒ ⇒ 流转按钮的 5 态在 mock 通道里验不到 ⇒ ⇒ ⇒ 本批补上。
 */
import type { ConfigAsset } from '../../types/configAsset';
// ⚠️ **批 S2l · TODO-276**：`AssetResponse.asset_id` 契约声明 `format: uuid`
//    ⇒ ⇒ ⇒ 资产 id 必须是 uuid ⇒ ⇒ ⇒ 值集中在 `seed/ids.ts`（改值只改一处）。
import {
  ASSET_COEFF,
  ASSET_FORMULA,
  ASSET_PIPE_CODE,
  ASSET_PROJ,
  ASSET_STD,
  ASSET_TMPL,
} from './ids';

export const seedAssets: ConfigAsset[] = [
  {
    asset_id: ASSET_FORMULA,
    category: 'CATEGORY_2',
    asset_subtype: null,
    name: 'Antoine 方程',
    status: 'PUBLISHED',
    current_version: 'v3',
  },
  {
    asset_id: ASSET_COEFF,
    category: 'CATEGORY_3',
    asset_subtype: null,
    name: '换热器污垢系数表',
    status: 'PUBLISHED',
    current_version: 'v2',
  },
  {
    asset_id: ASSET_TMPL,
    category: 'CATEGORY_4',
    asset_subtype: null,
    name: '工艺数据表模板',
    status: 'PENDING',
    current_version: 'v1',
  },
  {
    asset_id: ASSET_PROJ,
    category: 'CATEGORY_1',
    asset_subtype: 'PROJECT_TEMPLATE',
    name: '乙烯装置项目模板',
    status: 'DRAFT',
    current_version: 'v1',
  },
  {
    asset_id: ASSET_STD,
    category: 'CATEGORY_5',
    asset_subtype: 'PIPE_CLASS',
    name: 'ASME B31.3 管道等级库',
    status: 'OBSOLETE',
    current_version: 'v5',
  },
  {
    asset_id: ASSET_PIPE_CODE,
    category: 'CATEGORY_5',
    asset_subtype: 'PIPE_CODE_TEMPLATE',
    name: '管号模板',
    status: 'APPROVED',
    current_version: 'v1',
  },
];