/**
 * CONFIG 资产 seed — 5 条（QA 11 组件实例化 P1）
 *
 * 覆盖 5 类（公式/系数表/模板/项目模板/标准数据库）+ 4 态（草稿/审批/已发布/作废）
 * 用于触发 HashBadge 显示 record_hash + 状态色。
 */
import type { ConfigAsset } from '../../types/configAsset';
// ⚠️ **批 S2l · TODO-276**：`AssetResponse.asset_id` 契约声明 `format: uuid`
//    ⇒ ⇒ ⇒ 资产 id 必须是 uuid ⇒ ⇒ ⇒ 值集中在 `seed/ids.ts`（改值只改一处）。
import {
  ASSET_COEFF,
  ASSET_FORMULA,
  ASSET_PROJ,
  ASSET_STD,
  ASSET_TMPL,
} from './ids';

export const seedAssets: ConfigAsset[] = [
  {
    asset_id: ASSET_FORMULA,
    category: 'CATEGORY_2',
    name: 'Antoine 方程',
    status: 'PUBLISHED',
    current_version: 'v3',
  },
  {
    asset_id: ASSET_COEFF,
    category: 'CATEGORY_3',
    name: '换热器污垢系数表',
    status: 'PUBLISHED',
    current_version: 'v2',
  },
  {
    asset_id: ASSET_TMPL,
    category: 'CATEGORY_4',
    name: '工艺数据表模板',
    status: 'PENDING',
    current_version: 'v1',
  },
  {
    asset_id: ASSET_PROJ,
    category: 'CATEGORY_5',
    name: '乙烯装置项目模板',
    status: 'DRAFT',
    current_version: 'v1',
  },
  {
    asset_id: ASSET_STD,
    category: 'CATEGORY_1',
    name: 'ASME B31.3 标准数据库',
    status: 'OBSOLETE',
    current_version: 'v5',
  },
];