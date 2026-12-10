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

import { seedCoolTowerResults } from './seed/results';

type CoolTower = components['schemas']['CoolTowerResultResponse'];

/**
 * 冷却塔结果的可变 store（初值 = seed）。
 *
 * ⚠️ **必须与 seed 解耦**（`[...seed]`）⇒ ⇒ ⇒ POST 追加时**不会污染 seed**
 * ⇒ ⇒ ⇒ 契约形状校验（拿 seed 去 ajv）永远拿到**原始**数据。
 */
export const coolTowerResultStore: CoolTower[] = [...seedCoolTowerResults];

/** 复位所有 mock store（每个测试之后调 ⇒ ⇒ ⇒ 跨用例污染归零）。 */
export function resetMockStores(): void {
  coolTowerResultStore.length = 0;
  coolTowerResultStore.push(...seedCoolTowerResults);
}
