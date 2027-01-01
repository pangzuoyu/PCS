/**
 * mock 的**内存 store**（批 S2l · TODO-277）。
 *
 * ## 为什么需要它
 *
 * 批 S2k 交付了「**存为结果**」（`POST /api/v1/cool-tower/results` ⇒ 201），
 * 但 mock 的 POST **只回一个响应体，不落任何东西** ⇒ ⇒ ⇒ `GET
 * /api/v1/cool-tower/results` 永远返 seed 那几行 ⇒ ⇒ ⇒ 「保存后到列表页
 * 看到新行」在 mock 通道上**看不到** ⇒ ⇒ ⇒ **浏览器回归证明不了**这条链
 * （真库是能看到的）⇒ ⇒ ⇒ dev 与生产**行为不一致**。
 *
 * ⇒ ⇒ ⇒ 这里放一份**可变**的数组 ⇒ ⇒ ⇒ handlers 的 GET / POST / PATCH
 * 全部走它 ⇒ ⇒ ⇒ POST 追加 ⇒ ⇒ ⇒ GET 立刻能读到新行。
 *
 * ## 为什么是「模块级数组 + afterEach reset」而不是「每文件一个 store」
 *
 * vitest **每个测试文件独立模块实例** ⇒ ⇒ ⇒ 文件之间**本来就隔离** ⇒ ⇒ ⇒
 * 只需要**文件内**每个用例之间隔离 ⇒ ⇒ ⇒ `tests/setup.ts` 的 `afterEach`
 * 调 `resetMockStores()` 就够了 ⇒ ⇒ ⇒ 不需要 per-file 的 store 工厂
 * （改动面小得多，收益一样）。
 */
import type { components } from '../types/api';

import {
  seedCoolTowerResults,
  seedCostEstResults,
  seedFiltrationResults,
  seedFlareResults,
  seedOpenChannelResults,
  seedPsychroResults,
  seedHeatingValueResults,
} from './seed/results';
import { resetProjectTemplateMocks } from './projectTemplates';
import { resetConfigAssetMocks } from './configAssets';
import { resetEquipmentCodeMocks } from './domains/equipmentCodes';

type CoolTower = components['schemas']['CoolTowerResultResponse'];
type Filtration = components['schemas']['FiltrationResultResponse'];
type Flare = components['schemas']['FlareResultResponse'];
type OpenChannel = components['schemas']['OpenChannelResultResponse'];
type Psychro = components['schemas']['PsychroResultResponse'];
type HeatingValue = components['schemas']['HeatingValueResultResponse'];
type CostEst = components['schemas']['CostEstResultResponse'];

/**
 * 冷却塔结果的可变 store（初值 = seed）。
 *
 * ⚠️ **必须与 seed 解耦**（`[...seed]`）⇒ ⇒ ⇒ POST 追加时**不会污染 seed**
 * ⇒ ⇒ ⇒ 契约形状校验（拿 seed 去 ajv）永远拿到**原始**数据。
 */
export const coolTowerResultStore: CoolTower[] = [...seedCoolTowerResults];

/**
 * 其余 **5 类**结果记录的可变 store（TODO-278）。
 *
 * ⚠️ **为什么现在才有**：契约里 6 类结果记录**都有** `POST /{module}/results`
 * ⇒ ⇒ ⇒ mock 通道只覆盖了冷却塔 ⇒ ⇒ ⇒ 前端一旦加「存为结果」⇒ dev 通道 404。
 * ⇒ ⇒ ⇒ 这里补齐 ⇒ ⇒ ⇒ GET / POST 同读同写（与冷却塔同一手法）。
 */
export const filtrationResultStore: Filtration[] = [...seedFiltrationResults];
export const flareResultStore: Flare[] = [...seedFlareResults];
export const openChannelResultStore: OpenChannel[] = [...seedOpenChannelResults];
export const psychroResultStore: Psychro[] = [...seedPsychroResults];
export const costEstResultStore: CostEst[] = [...seedCostEstResults];
export const heatingValueResultStore: HeatingValue[] = [...seedHeatingValueResults];

/** 复位所有 mock store（每个测试之后调 ⇒ ⇒ ⇒ 跨用例污染归零）。 */
export function resetMockStores(): void {
  // ⚠️ 批 F（TODO-314）：项目模板治理 mock **有状态**（转移会改行）
  // ⇒ ⇒ ⇒ 不复位 ⇒ 「上一个用例把 DRAFT 提交成 PENDING」会漏进下一个用例。
  resetProjectTemplateMocks();
  // ⚠️ 批 F（TODO-312）：配置资产流转 mock **有状态**（转移会改行）⇒ ⇒ ⇒
  // 不复位 ⇒ 「上一个用例把 DRAFT 提交成 PENDING」会漏进下一个用例。
  resetConfigAssetMocks();
  resetEquipmentCodeMocks();
  coolTowerResultStore.length = 0;
  coolTowerResultStore.push(...seedCoolTowerResults);
  filtrationResultStore.length = 0;
  filtrationResultStore.push(...seedFiltrationResults);
  flareResultStore.length = 0;
  flareResultStore.push(...seedFlareResults);
  openChannelResultStore.length = 0;
  openChannelResultStore.push(...seedOpenChannelResults);
  psychroResultStore.length = 0;
  psychroResultStore.push(...seedPsychroResults);
  costEstResultStore.length = 0;
  costEstResultStore.push(...seedCostEstResults);
  heatingValueResultStore.length = 0;
  heatingValueResultStore.push(...seedHeatingValueResults);
}
