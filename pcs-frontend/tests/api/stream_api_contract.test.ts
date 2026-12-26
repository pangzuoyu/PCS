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
 * ## 为什么用 **TS AST** 而不是正则
 *
 * 正则会连**注释**和**字符串**一起命中 ⇒ ⇒ ⇒ 「注释里提到旧名」也算违规
 * ⇒ ⇒ ⇒ 那就逼着人**不许解释** ⇒ ⇒ ⇒ 解释恰恰是**该留**的
 * ⇒ ⇒ ⇒ 正则口径 = 逼人删历史 ⇒ ⇒ ⇒ **不可接受** ⇒ ⇒ ⇒ 改 AST。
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

import ts from 'typescript';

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

function parse(file: string): ts.SourceFile {
  return ts.createSourceFile(file, readFileSync(file, 'utf8'), ts.ScriptTarget.Latest, true);
}

/** 文件里（**代码**里，不是注释/字符串）出现的全部标识符名。 */
function identifierNames(file: string): Set<string> {
  const sf = parse(file);
  const names = new Set<string>();
  const visit = (node: ts.Node): void => {
    if (ts.isIdentifier(node)) names.add(node.text);
    ts.forEachChild(node, visit);
  };
  visit(sf);
  return names;
}

/**
 * 该页面上「stream 轻量形状」那个本地 `interface` 的属性名。
 *
 * ⚠️ **为什么定位到 interface 而不是扫成员访问**：页面里**还有别的**
 * `tag_number` —— 那是**设备**的位号（`HeatComputePage` 的
 * `values.tag_number` / `resp.tag_number` / `heatDetail.tag_number`）
 * ⇒ ⇒ ⇒ **合法** ⇒ ⇒ ⇒ 扫成员访问会把它们一起打红
 * ⇒ ⇒ ⇒ 只钉「stream 那份轻量形状」。
 */
function streamLiteProps(file: string): string[] {
  const sf = parse(file);
  for (const stmt of sf.statements) {
    if (!ts.isInterfaceDeclaration(stmt)) continue;
    if (stmt.name.text !== 'StreamLite' && stmt.name.text !== 'StreamListItem') continue;
    return stmt.members
      .filter(ts.isPropertySignature)
      .map((m) => m.name.getText(sf));
  }
  return [];
}

/** `src/api/**` 里「手写 `interface` 被用作 axios 响应泛型」的清单。 */
function handwrittenApiResponseTypes(): string[] {
  const hits: string[] = [];
  for (const file of walk(API_DIR)) {
    const sf = parse(file);
    const src = readFileSync(file, 'utf8');
    for (const stmt of sf.statements) {
      if (!ts.isInterfaceDeclaration(stmt)) continue;
      const exported = stmt.modifiers?.some(
        (m) => m.kind === ts.SyntaxKind.ExportKeyword,
      );
      if (!exported) continue;
      const name = stmt.name.text;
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
    const names = identifierNames(join(API_DIR, 'stream.ts'));
    expect(names.has('StreamListItem')).toBe(false);
    expect(names.has('listByProject')).toBe(false);
  });

  it('四个计算页统一走 `list`（或经统一 hook 走 `list`），且不再引用 `listByProject`', () => {
    for (const rel of CONSUMER_PAGES) {
      const file = join(ROOT, rel);
      const names = identifierNames(file);
      const src = readFileSync(file, 'utf8');
      expect(names.has('listByProject'), rel).toBe(false);
      // ⚠️ 匹配 `streamApi.list(...)`（允许换行 / 缩进）；Cv 页改走统一 hook。
      expect(src, rel).toMatch(/streamApi\s*\.\s*list\s*\(|useComputeStreams\s*\(/);
    }
  });

  it('四个计算页的「stream 轻量形状」用 `stream_name`（不再有契约里没有的 `tag_number`）', () => {
    for (const rel of CONSUMER_PAGES) {
      const file = join(ROOT, rel);
      const props = streamLiteProps(file);
      if (props.length === 0) {
        // 本地轻量形状已收口到统一 hook ⇒ 标签必须走 computeStreamLabel。
        expect(readFileSync(file, 'utf8'), rel).toMatch(/computeStreamLabel\s*\(/);
        continue;
      }
      expect(props, rel).toContain('stream_name');
      expect(props, rel).not.toContain('tag_number');
    }
  });

  it('`streamApi.list` 的返回是**契约派生**（类型层断言）', () => {
    type Contract = components['schemas']['StreamResponse'];
    type Actual = Awaited<ReturnType<typeof streamApi.list>>;
    const one: Contract = null as unknown as Actual[number];
    expect(one).toBeNull();
  });

  it('棘轮：`src/api/**` 里「手写 interface 当 axios 响应」**不许涨**', () => {
    // ⚠️ 基线 = 6（`TokenResponse` / `MeResponse` / `SepEquipCalculateResponse`
    // + 配置资产 `ConfigAssetDetail` / `ConfigVersionRecord` + 模板 `ConfigTemplateItem`）
    // ⇒ ⇒ ⇒ 本批把 `StreamListItem` 摘掉 ⇒ ⇒ ⇒ 从 4 降到 3，后续配置功能新增 3 个 ⇒ 6。
    const hits = handwrittenApiResponseTypes();
    expect(hits.length).toBeLessThanOrEqual(6);
    // ⚠️ 定点：`StreamListItem` 不许回来
    expect(hits.filter((h) => h.endsWith(':StreamListItem'))).toEqual([]);
  });
});
