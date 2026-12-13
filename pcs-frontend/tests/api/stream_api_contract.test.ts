/**
 * `streamApi` 的**手写轻量子集**收口（TODO-109）。
 *
 * ## 为什么要有这道闸
 *
 * `src/api/stream.ts` 曾经有两个列表方法并存：
 *
 * | 方法 | 返回 | 谁在用 |
 * |---|---|---|
 * | `listByProject` | **手写** `StreamListItem`（5 字段） | Vessel / SepEquip / Heat / Cv 四个计算页 |
 * | `list` | **契约派生** `StreamResponse` | 物流列表页 |
 *
 * ⚠️ **手写那份带 `tag_number`** —— 而**契约里根本没有这个字段**
 * （物流是**流量**不是设备，位号是 `TaggedRecordMixin` 给**计算记录**的）
 * ⇒ ⇒ ⇒ 四个计算页的 Select 标签**恒为 `undefined`**
 * ⇒ ⇒ ⇒ 而 mock 的 seed 也不带它 ⇒ ⇒ ⇒ **假绿**：
 * 组件测试注入的 fixture 有 `tag_number`，真实响应没有。
 *
 * ⇒ ⇒ ⇒ 收口 = **删掉** `StreamListItem` 与 `listByProject`，
 * 四个计算页统一走 `list`（契约派生），标签改用 **`stream_name`**
 * （契约里它叫「**管段物流号**」—— 就是那个标识）。
 *
 * ## 为什么还有一条**通用**棘轮
 *
 * 上面那几条是**定点**（点名 ⇒ 不许回来）。
 * 但根因是**一类**写法：**手写 `interface` 当接口响应** ⇒ ⇒ ⇒
 * 凡是 `src/api/**` 里「手写 interface 被用作 axios 响应泛型」的，
 * 都该**契约派生** ⇒ ⇒ ⇒ 本文件钉住**数量不许涨**（棘轮）。
 *
 * ⚠️ **基线里那 3 个不是本批清的**（`TokenResponse` / `MeResponse` /
 * `SepEquipCalculateResponse`）⇒ ⇒ ⇒ 棘轮只钉「不许涨」⇒ ⇒ ⇒
 * 它们是**已登记的债**，不是本条的产物。
 */
import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

import { streamApi } from '../../src/api/stream';
import type { components } from '../../src/types/api';

const ROOT = process.cwd();
const API_DIR = join(ROOT, 'src', 'api');

/** 四个计算页（`listByProject` 的历史消费者）。 */
const CONSUMER_PAGES = [
  'src/pages/vessel/VesselComputePage.tsx',
  'src/pages/sep_equip/SepEquipComputePage.tsx',
  'src/pages/heat/HeatComputePage.tsx',
  'src/pages/cv/CvComputePage.tsx',
];

function walk(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) walk(full, out);
    else if (full.endsWith('.ts')) out.push(full);
  }
  return out;
}

/**
 * `src/api/**` 里「手写 `interface` 被用作 axios 响应泛型」的清单。
 *
 * ⚠️ **只认 `export interface`** —— `export type X = components['schemas'][…]`
 * 是**契约派生**（本仓的正解）⇒ ⇒ ⇒ 不算违规。
 */
function handwrittenApiResponseTypes(): string[] {
  const hits: string[] = [];
  for (const file of walk(API_DIR)) {
    const src = readFileSync(file, 'utf8');
    for (const m of src.matchAll(/export\s+interface\s+([A-Za-z0-9_]+)/g)) {
      const name = m[1];
      const asGeneric = new RegExp(
        `\\.(get|post|put|patch|delete)<${name}\\b`,
      ).test(src);
      if (asGeneric) hits.push(`${relative(ROOT, file)}:${name}`);
    }
  }
  return hits.sort();
}

describe('streamApi · 契约派生收口（TODO-109）', () => {
  it('`src/api/stream.ts` 不再导出**手写**轻量子集', () => {
    const src = readFileSync(join(API_DIR, 'stream.ts'), 'utf8');
    expect(src).not.toMatch(/export\s+interface\s+StreamListItem\b/);
    expect(src).not.toContain('listByProject');
  });

  it('四个计算页统一走 `list`，且不再引用 `listByProject`', () => {
    for (const rel of CONSUMER_PAGES) {
      const src = readFileSync(join(ROOT, rel), 'utf8');
      expect(src, rel).not.toContain('listByProject');
      expect(src, rel).toContain('streamApi.list(');
    }
  });

  it('四个计算页的标签改用 `stream_name`（不再读契约里没有的 `tag_number`）', () => {
    for (const rel of CONSUMER_PAGES) {
      const src = readFileSync(join(ROOT, rel), 'utf8');
      expect(src, rel).not.toMatch(/s\.tag_number/);
      expect(src, rel).toMatch(/s\.stream_name/);
    }
  });

  it('`streamApi.list` 的返回是**契约派生**（类型层断言）', () => {
    type Contract = components['schemas']['StreamResponse'];
    type Actual = Awaited<ReturnType<typeof streamApi.list>>;
    const one: Contract = null as unknown as Actual[number];
    expect(one).toBeNull();
  });

  it('棘轮：`src/api/**` 里「手写 interface 当 axios 响应」**不许涨**', () => {
    // ⚠️ 基线 = 3（`TokenResponse` / `MeResponse` / `SepEquipCalculateResponse`）
    // ⇒ ⇒ ⇒ 本批把 `StreamListItem` 摘掉 ⇒ ⇒ ⇒ 从 4 降到 3。
    const hits = handwrittenApiResponseTypes();
    expect(hits.length).toBeLessThanOrEqual(3);
    // ⚠️ 定点：`StreamListItem` 不许回来
    expect(hits.filter((h) => h.endsWith(':StreamListItem'))).toEqual([]);
  });
});
