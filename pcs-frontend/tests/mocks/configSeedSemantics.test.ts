/**
 * mock 种子的**类别 / 子类语义**（裁决实施批 G · `TODO-323`）。
 *
 * ## 为什么要有这条
 *
 * 批 F 的 seed 里两行的 `category` / `asset_subtype` **对不上真实语义**：
 * - 「乙烯装置项目模板」标成 `CATEGORY_5`（管道等级/符号）
 *   ⇒ 而项目模板是 **`CATEGORY_1` + `PROJECT_TEMPLATE`**
 *   （`project_template_service.py:781` 建资产时写死）
 * - 「ASME B31.3 标准数据库」标成 `CATEGORY_1`（项目模板）
 *   ⇒ 而「标准数据库」在 `CATEGORY_1..6` 里**没有对应项**
 *   ⇒ ⇒ ⇒ 不给它造语义 ⇒ 改成**真有的**管道等级库（`CATEGORY_5` + `PIPE_CLASS`）
 *
 * ⇒ ⇒ ⇒ 判据**不是**手抄的期望表 ⇒ ⇒ ⇒ 而是**后端 AST 派生**的
 * `CONFIG_CATEGORY_SUBTYPES`（后端真的写进库的那些 (类别, 子类) 对）
 * ⇒ ⇒ ⇒ 后端改了构造 ⇒ ⇒ ⇒ 快照过期 ⇒ ⇒ ⇒ **这条测试红**。
 */
import { describe, it, expect } from 'vitest';

import { seedAssets } from '../../src/mocks/seed/config';
import {
  CONFIG_CATEGORY_SUBTYPES,
  isCategorySubtypeValid,
} from '../../src/constants/configStateMachine';

describe('mock seed 的类别 / 子类语义（TODO-323）', () => {
  it('后端真身：CATEGORY_1 → 项目模板 · CATEGORY_5 → 四个子类', () => {
    expect(CONFIG_CATEGORY_SUBTYPES.CATEGORY_1).toEqual(['PROJECT_TEMPLATE']);
    expect(CONFIG_CATEGORY_SUBTYPES.CATEGORY_5).toEqual([
      'EQUIPMENT_CODE_TEMPLATE',
      'PIPE_CLASS',
      'PIPE_CODE_TEMPLATE',
      'STREAM_SYMBOL',
    ]);
  });

  it('seed 的**每一行**的 (类别, 子类) 都被后端认', () => {
    for (const row of seedAssets) {
      expect(
        isCategorySubtypeValid(row.category, row.asset_subtype ?? null),
        `${row.name}：${row.category} + ${row.asset_subtype ?? 'null'} 后端不认`,
      ).toBe(true);
    }
  });

  it('项目模板那条**确实是** CATEGORY_1 + PROJECT_TEMPLATE', () => {
    const tpl = seedAssets.find((r) => r.name === '乙烯装置项目模板');
    expect(tpl).toBeDefined();
    expect(tpl?.category).toBe('CATEGORY_1');
    expect(tpl?.asset_subtype).toBe('PROJECT_TEMPLATE');
  });

  it('管道族那两条**确实是** CATEGORY_5 + 对应子类', () => {
    const pipeClass = seedAssets.find((r) => r.name === 'ASME B31.3 管道等级库');
    expect(pipeClass?.category).toBe('CATEGORY_5');
    expect(pipeClass?.asset_subtype).toBe('PIPE_CLASS');

    const pipeCode = seedAssets.find((r) => r.name === '管号模板');
    expect(pipeCode?.category).toBe('CATEGORY_5');
    expect(pipeCode?.asset_subtype).toBe('PIPE_CODE_TEMPLATE');
  });

  it('**不细分**的类别（2 / 3 / 4）子类恒为 null', () => {
    for (const row of seedAssets) {
      if (row.category === 'CATEGORY_2' || row.category === 'CATEGORY_3' || row.category === 'CATEGORY_4') {
        expect(row.asset_subtype, `${row.name} 不该有子类`).toBeNull();
      }
    }
  });
});
