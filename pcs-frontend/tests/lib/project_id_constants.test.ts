/**
 * 「占位项目 id」常量的**收口**（TODO-167）。
 *
 * ## 为什么这道闸
 *
 * 历史上前端有一个常量叫 `PROJECT_ID`（值 = `00000000-0000-0000-0000-…-0001`）
 * ⇒ ⇒ ⇒ 读起来像「**这个项目**」⇒ ⇒ ⇒ 于是被**当成真值**用
 * （仪表盘拿它去取清单 ⇒ 两条 404）⇒ ⇒ ⇒ 根因 = **名字在说谎**，
 * 而不是一个字面量错。
 *
 * ⇒ ⇒ ⇒ 收口 = 两件事：
 *
 * 1. **真项目 id 不许再从常量来** —— 真 id 走 `useProjectScope()`
 *    （`src/store/projectScope.ts`）⇒ ⇒ ⇒ 提示走 `import.meta.env.VITE_PROJECT_ID`
 *    ⇒ ⇒ ⇒ `src/constants/env.ts` 里那两个零消费者的占位常量**删掉**
 *    （零消费者的常量 = **纯陷阱**：下一个人会 import 它）；
 * 2. **mock 侧要 id ⇒ 名字说清它是 mock 的** ⇒ ⇒ ⇒ `MOCK_PROJECT_ID`
 *    （且**只有一份定义** ⇒ 改一处即全 mock 生效）。
 *
 * ## 为什么是「名字」这道闸（而不是「值」）
 *
 * mock 的 id **字面量**在 seed 文件里到处都是（`equipment.ts` / `projects.ts` …）
 * ⇒ ⇒ ⇒ 那是**另一条**债（不在本条范围）⇒ ⇒ ⇒ 本条只钉**标识符**
 * ⇒ ⇒ ⇒ 「裸 `PROJECT_ID` 这个名字**不许再出现**」⇒ ⇒ ⇒ 漂移即红。
 */
import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const SRC = join(ROOT, 'src');

/** 递归列出 `src/` 下的 `.ts` / `.tsx`（相对路径）。 */
function walk(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (/\.(ts|tsx)$/.test(entry.name)) out.push(full);
  }
  return out;
}

const FILES = walk(SRC);

/**
 * 找出**代码里**（不是注释、不是字符串）的**裸** `PROJECT_ID` 标识符。
 *
 * ⚠️ **为什么用 TS 的 AST 而不是正则**：正则会连**注释**和**字符串**一起命中
 * ⇒ ⇒ ⇒ 于是「注释里提到这个名字」也算违规 ⇒ ⇒ ⇒ 那就逼着人**不许解释**
 * ⇒ ⇒ ⇒ 解释恰恰是**该留的**（改名要留下「原名是什么、为什么改」的线索）
 * ⇒ ⇒ ⇒ 正则口径 = 逼人删历史 ⇒ ⇒ ⇒ **不可接受**。
 *
 * ⚠️ **为什么排除 `MOCK_PROJECT_ID` / `VITE_PROJECT_ID`**：它们是**别的**标识符
 * ⇒ ⇒ ⇒ AST 里就是**不同的名字**（`MOCK_PROJECT_ID` ≠ `PROJECT_ID`）⇒ ⇒ ⇒
 * 天然不会命中 ⇒ ⇒ ⇒ 不需要额外排除逻辑。
 */
function bareProjectIdHits(file: string): string[] {
  const text = readFileSync(file, 'utf8');
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
  const hits: string[] = [];
  const visit = (node: ts.Node): void => {
    if (ts.isIdentifier(node) && node.text === 'PROJECT_ID') {
      hits.push(`${relative(ROOT, file)}:${sf.getLineAndCharacterOfPosition(node.getStart()).line + 1}`);
    }
    ts.forEachChild(node, visit);
  };
  visit(sf);
  return hits;
}

describe('占位项目 id 常量 · 收口（TODO-167）', () => {
  it('守卫本身没空转（真的扫到了文件）', () => {
    expect(FILES.length).toBeGreaterThan(50);
  });

  it('`src/` 里没有**裸** `PROJECT_ID` 标识符', () => {
    const hits: string[] = [];
    for (const file of FILES) hits.push(...bareProjectIdHits(file));
    expect(hits).toEqual([]);
  });

  it('`src/constants/env.ts` 不再导出项目 id（零消费者的常量是纯陷阱）', () => {
    const hits = bareProjectIdHits(join(SRC, 'constants', 'env.ts'));
    expect(hits).toEqual([]);
    // ⚠️ **注释里**提到旧名**是允许的**（那是「为什么删」的线索）⇒ ⇒ ⇒
    //    只钉**代码**。
    expect(
      readFileSync(join(SRC, 'constants', 'env.ts'), 'utf8'),
    ).toContain('PLACEHOLDER_PROJECT_ID');
  });

  it('mock 侧的项目 id 只有**一份定义**（`seed/ids.ts`）', () => {
    const ids = readFileSync(join(SRC, 'mocks', 'seed', 'ids.ts'), 'utf8');
    expect(ids).toContain('export const MOCK_PROJECT_ID =');
    // ⚠️ 只允许**一处** `export const MOCK_PROJECT_ID =`（不是 re-export）
    const defs = ids.match(/export const MOCK_PROJECT_ID\s*=/g) ?? [];
    expect(defs.length).toBe(1);

    const pms = readFileSync(join(SRC, 'mocks', 'seed', 'pms.ts'), 'utf8');
    expect(pms).not.toMatch(/export const MOCK_PROJECT_ID\s*=/);
    // ⚠️ **必须是 `import` + `export {}`** ⇒ ⇒ ⇒ 光 `export { X } from './ids'`
    //    在本模块里**不产生本地绑定** ⇒ ⇒ ⇒ 本模块内的用法会 TS2304。
    expect(pms).toContain("import { MOCK_PROJECT_ID } from './ids';");
    expect(pms).toContain('export { MOCK_PROJECT_ID };');
  });
});
