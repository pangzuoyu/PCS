/**
 * 同名手写类型的**三档判据**与**棘轮**（TODO-064 · 清理计划 §1.5 · D7-A）。
 *
 * ## 为什么还要这道闸（`no_handwritten_result_types.test.ts` 之外）
 *
 * 那道闸钉的是**数量**（同名手写 interface ≤ 57）+「零消费方 ⇒ 判死」⇒
 * 但它**不知道**每个类型属于哪一档 ⇒ ⇒ ⇒ 「这 85 个里哪些能机械改成
 * re-export、哪些必须人工核」**全凭人记** ⇒ ⇒ ⇒ 迁移与否没有抓手。
 *
 * 本文件补上：
 *
 * 1. **三档判据**（纯机械）：① 零消费方 ⇒ 判死 · ② 有消费方且字段/必填集
 *    与契约一致 ⇒ 可改 re-export · ③ 其余 ⇒ 人工核清单；
 * 2. **棘轮**：同名清单**不许涨**（`scripts/handwritten-types-baseline.json`）。
 *
 * ⚠️ **判据只到「字段名 + 粗分类 + 必填集」这一层** ⇒ ② 的那些**改之前
 * 仍要 `tsc` 说话** ⇒ 本文件**不许**替它们判「可以改了」。
 */
import { describe, it, expect } from 'vitest';
import {
  collectInventory,
  loadBaseline,
  checkRatchet,
} from '../../scripts/handwritten-types-inventory.mjs';

describe('同名手写类型 · 三档判据与棘轮（D7-A）', () => {
  const rows = collectInventory();
  const baseline = loadBaseline();

  it('守卫本身没空转（清单真的读出来了）', () => {
    expect(rows.length).toBeGreaterThan(50);
    expect(new Set(rows.map((r) => r.name)).size).toBe(rows.length);
    for (const r of rows) {
      expect(r.tier).toMatch(/^(DEAD|REEXPORT|CONTRACT|MANUAL)$/);
      expect(r.reason).toBeTruthy();
      expect(r.file).toMatch(/^src\/types\//);
    }
  });

  it('棘轮：清单不许涨 / 不许出现判死项 / 不许退化', () => {
    const { problems } = checkRatchet(rows, baseline);
    expect(problems).toEqual([]);
  });

  it('清单不许涨（显式：当前 ⊆ 基线）', () => {
    const known = new Set(baseline.names);
    const added = rows.map((r) => r.name).filter((n) => !known.has(n));
    expect(added).toEqual([]);
  });

  it('三档判据自洽（零消费方 ⇔ 判死）', () => {
    for (const r of rows) {
      if (r.consumers === 0) expect(r.tier).toBe('DEAD');
      if (r.tier === 'DEAD') expect(r.consumers).toBe(0);
    }
  });

  it('变异验证：伪造一条「新增的同名类型」⇒ 棘轮必须报红', () => {
    // ⚠️ 没有这一条，守卫可能因为「比较的是空集」而恒绿 ——
    //    那正是本仓反复踩的「守门没跑 ⇒ 假绿」（CLAUDE.md 漂移盲区）。
    const fake = [
      ...rows,
      {
        name: 'ZZFakeSameName',
        kind: 'interface' as const,
        file: 'src/types/zz-fake.ts',
        consumers: 1,
        tier: 'REEXPORT' as const,
        reason: 'convertible',
        contractFields: 1,
        handwrittenFields: 1,
        unknownFields: [],
        typeMismatches: [],
      },
    ];
    const { problems } = checkRatchet(fake, baseline);
    expect(problems.some((p) => p.includes('ZZFakeSameName'))).toBe(true);
  });

  it('变异验证：伪造一条「档位退化」⇒ 棘轮必须报红', () => {
    const target = rows.find((r) => r.tier === 'REEXPORT');
    expect(target).toBeDefined();
    const degraded = rows.map((r) =>
      r.name === target!.name
        ? { ...r, tier: 'MANUAL' as const, reason: 'required-set-differs' }
        : r,
    );
    const { problems } = checkRatchet(degraded, baseline);
    expect(problems.some((p) => p.includes(target!.name))).toBe(true);
  });

  it('变异验证：伪造一条「零消费方」⇒ 棘轮必须报红', () => {
    const dead = rows.map((r) =>
      r.name === rows[0].name
        ? { ...r, consumers: 0, tier: 'DEAD' as const, reason: 'no-consumer' }
        : r,
    );
    const { problems } = checkRatchet(dead, baseline);
    expect(problems.some((p) => p.includes('DEAD'))).toBe(true);
  });
});
