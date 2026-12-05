/**
 * `dataIndex` 闸的自检（2026-10-19，TODO-041）。
 *
 * ## 为什么这类「类型闸」需要自检
 *
 * 闸本身是**代码**，不是运行时检查 —— 写错了会静默失效（`any` 泄漏、
 * 泛型推断落空、或直接被 `as` 拆掉）。而 bug-180 正是「一道本该
 * 拦住它的东西没拦住」：6 条测试全绿，页面生产上是空的。
 *
 * ⇒ 本文件不测页面，只测闸。它必须证明：**该红的一定红**。
 *
 * 本文件里的 `@ts-expect-error` 是**断言的一部分** —— 若闸失效，那行不再
 * 报错，`@ts-expect-error` 自己就会变成「未使用的抑制」，`tsc` 报 TS2578。
 * 所以这些用例同时钉住了「闸有效」与「错误信息确实存在」。
 */
import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import type { ColumnsType } from 'antd/es/table';

import { path, strictColumns, type StrictColumns } from '../../src/types/strictColumns';
import type { PipeClass } from '../../src/types/pipeClass';
import type { Stream } from '../../src/types/stream';

interface Row {
  class_id: string;
  class_name: string;
  status: string;
  result: {
    relief_scenario: string;
    orifice: { selected_size: number };
  };
}

describe('StrictColumns —— dataIndex 收窄到 key', () => {
  it('合法字段名通过', () => {
    const cols: StrictColumns<Row> = [{ dataIndex: 'class_id', title: '编号' }];
    expect(cols[0].dataIndex).toBe('class_id');
  });

  it('不写 dataIndex（只用 key + render）也通过', () => {
    const cols: StrictColumns<Row> = [{ key: 'x', title: 'X', render: () => null }];
    expect(cols).toHaveLength(1);
  });

  it('bug-180 的形态：拼错的字段名被编译期拒绝', () => {
    const cols: StrictColumns<Row> = [
      // @ts-expect-error 'pipe_class_id' 不在 Row 上
      { dataIndex: 'pipe_class_id', title: '编号' },
    ];
    // 运行期这行当然存在（类型是编译期的）—— 断言的是「tsc 会红」。
    expect(cols[0].dataIndex).toBe('pipe_class_id');
  });

  it('嵌套路径通过（走 path() ⇒ 带路径证明）', () => {
    const row = {} as Row;
    const cols: StrictColumns<Row> = [
      { dataIndex: path(row, 'result', 'relief_scenario'), title: '场景' },
      { dataIndex: path(row, 'result', 'orifice', 'selected_size'), title: '口径' },
    ];
    expect(cols).toHaveLength(2);
  });

  it('嵌套路径里拼错的段也被拒', () => {
    const cols: StrictColumns<Row> = [
      // @ts-expect-error 'typo' 不在 Row 的任何一层
      { dataIndex: ['result', 'typo'], title: 'x' },
    ];
    expect(cols).toHaveLength(1);
  });

  it('path() 自己也拒「拼错的段」', () => {
    const row = {} as Row;
    const cols: StrictColumns<Row> = [
      // @ts-expect-error 'typo' 不在 Row 的任何一层
      { dataIndex: path(row, 'result', 'typo'), title: 'x' },
    ];
    expect(cols).toHaveLength(1);
  });

  it('⚠️ path() 拒「段间路径不存在」—— 这正是旧闸抓不住的那一种', () => {
    // ['result', 'relief_scenario'] 与 ['result', 'orifice', 'selected_size']
    // 是两条真路径；而 ['result', 'class_name'] 的两段**各自都合法**
    // （'result' 在 Row 上 · 'class_name' 也在 Row 上）⇒ ⇒ ⇒ **不是一条路径**
    // ⇒ ⇒ ⇒ 旧闸（只校验「每段都是某层的 key」）放行 ⇒ ⇒ ⇒ `path()` 拒绝。
    const row = {} as Row;
    const cols: StrictColumns<Row> = [
      // @ts-expect-error 'class_name' 不是 Row['result'] 的 key ⇒ 不是一条路径
      { dataIndex: path(row, 'result', 'class_name'), title: 'x' },
    ];
    expect(cols).toHaveLength(1);
  });

  it('✅ 已知边界**已关闭**（2026-12-05 · TODO-045 收口）：段间路径不存在时**抓得住**', () => {
    // ⚠️ **本条原来断言的是「抓不住」**（边界本身）⇒ ⇒ ⇒ **2026-12-05 翻转**
    //    （TODOS.md TODO-045 收口）⇒ 但**不删**（条目明确要求「别当重复而删掉」）
    //    ⇒ ⇒ ⇒ 保留在这里、**断言方向翻转**、并写明为什么翻转。
    //
    // 旧边界：数组形式只校验「每段都是树中某层的 key」⇒ ⇒ ⇒
    //   ['class_id', 'class_name']（两段都合法、但**不是一条路径**）会**放行**。
    // 现在：数组形式**不再接受裸数组** ⇒ ⇒ ⇒ 嵌套路径**必须**走 `path()`
    //   ⇒ ⇒ ⇒ 而 `path()` 的证明在**它的签名**里（逐层 `keyof`）
    //   ⇒ ⇒ ⇒ ⇒ 「段名合法但路径不存在」⇒ **编译期红**。
    const cols: StrictColumns<Row> = [
      // @ts-expect-error 裸数组不再是合法形状 ⇒ 必须走 path()
      { dataIndex: ['class_id', 'class_name'], title: '不是一条路径' },
    ];
    expect(cols).toHaveLength(1);
  });
});

describe('StrictColumns 与 antd 的兼容性', () => {
  it('⚠️ 可赋值给 antd 的 ColumnsType —— 否则闸会变成障碍，人就会去绕它', () => {
    // 这条是整个设计的前提：换类型后 `<Table columns={cols} />` 必须照常工作。
    // 若 antd 将来把 dataIndex 改成 readonly，这里会红 —— 那时要重新设计，
    // 而不是加 `as any` 绕过。
    const cols: StrictColumns<Row> = [{ dataIndex: 'class_name' }];
    const asAntd: ColumnsType<Row> = cols;
    // 赋过去之后 antd 的类型是 `ColumnType | ColumnGroupType` 联合，
    // 读 dataIndex 需要收窄；这里只关心「赋得进去」，用长度断言。
    expect(asAntd).toHaveLength(1);
  });

  it('strictColumns() 推断出 T', () => {
    const cols = strictColumns<Row>([{ dataIndex: 'status' }]);
    expect(cols[0]?.dataIndex).toBe('status');
  });
});

/**
 * ⚠️ 这条测试钉住一个**曾经让闸完全失效**的坑（2026-10-19）。
 *
 * `DeepKeys<T>` 若递归进索引签名类型（`{ [key: string]: number }`），
 * `keyof` 会塌成 `string | number`，并集里混进 `string`，于是
 * `DeepKeys<T>` **整体塌成 `string`** —— 任何 dataIndex 都合法，闸等于没装。
 *
 * 而契约类型里**几乎每张表都有 JSONB 列**（`allowable_stress_json`、
 * `sch_series_json`…），openapi-typescript 把它们生成为索引签名类型。
 * 实测：`PipeClassResponse.allowable_stress_json` 一个字段就足以让
 * bug-180 的 `dataIndex: 'pipe_class_id'` 通过类型检查。
 *
 * ⇒ 用**真实的契约类型**（不是干净的 interface）测这条，否则测的是
 * 一个比生产环境宽容得多的假类型 —— 那正是本仓反复踩的「fixture 比被测物
 * 干净」陷阱。
 */
describe('DeepKeys 不会被索引签名毒化', () => {
  interface WithJsonb {
    class_name: string;
    /** 契约里 JSONB 列的真实形状 */
    allowable_stress_json: { [key: string]: number };
  }

  it('JSONB 列存在时，拼错的 dataIndex 仍被拒', () => {
    const cols: StrictColumns<WithJsonb> = [
      { dataIndex: 'class_name' },
      // @ts-expect-error 'pipe_class_id' 不在 WithJsonb 上
      { dataIndex: 'pipe_class_id' },
    ];
    expect(cols).toHaveLength(2);
  });

  it('对真实契约类型 PipeClass 同样有效', () => {
    const cols: StrictColumns<PipeClass> = [
      { dataIndex: 'class_name' },
      // @ts-expect-error bug-180 的形态：pipe_class_id 不在契约里
      { dataIndex: 'pipe_class_id' },
    ];
    expect(cols).toHaveLength(2);
  });

  it('真实的 Stream 类型（含多个 JSONB 列）同样有效', () => {
    const cols: StrictColumns<Stream> = [
      { dataIndex: 'stream_name' },
      // @ts-expect-error tag_number 是前端编的字段（bug-189）
      { dataIndex: 'tag_number' },
    ];
    expect(cols).toHaveLength(2);
  });
});

describe('⚠️ 棘轮：src/ 里的嵌套 dataIndex **必须**走 path()', () => {
  // ⚠️ **为什么需要这条**（2026-12-05 · TODO-045 收口时实测）：
  //
  // 收紧 `StrictColumn.dataIndex` 只对**已经在闸下**的列有效 ⇒ ⇒ ⇒
  // 而实测发现：**全仓 8 处嵌套 `dataIndex`（`PsvComputePage` 4 处 +
  // `StreamLineageTab` 4 处）压根不在闸下** —— 那两个文件**没用**
  // `StrictColumns` ⇒ ⇒ ⇒ 它们的 `dataIndex` 是 antd 的 `string | string[]`
  // ⇒ ⇒ ⇒ **写错一个段名完全静默** ⇒ ⇒ ⇒ 而那正是 bug-180 的形态
  // （**整列在生产上是空的**）。
  //
  // ⇒ ⇒ ⇒ 类型闸只能管「已经在闸下的列」⇒ ⇒ ⇒ **覆盖面**要另有一条闸
  // ⇒ ⇒ ⇒ ⇒ 否则下一个嵌套列又会从闸外溜进来。
  const SRC_DIR = join(process.cwd(), 'src');

  function walk(dir: string): string[] {
    const out: string[] = [];
    for (const entry of readdirSync(dir)) {
      const full = join(dir, entry);
      if (statSync(full).isDirectory()) {
        out.push(...walk(full));
      } else if (/\.tsx?$/.test(entry)) {
        out.push(full);
      }
    }
    return out;
  }

  /** ⚠️ **先剥注释** —— 否则本闸自己的 docstring 里的**示例**会被当成真用法。 */
  function stripComments(src: string): string {
    return src
      .replace(/\/\*[\s\S]*?\*\//g, '')
      // ⚠️ 行注释：`//` 前面不是 `:`（避开 URL 里的 `https://`）
      .replace(/(^|[^:])\/\/.*$/gm, '$1');
  }

  it('src/ 里没有「裸的嵌套数组」dataIndex（≥2 段）', () => {
    const offenders: string[] = [];
    for (const file of walk(SRC_DIR)) {
      const src = stripComments(readFileSync(file, 'utf-8'));
      // ⚠️ 只看**多段**数组（`['a']` 单段是合法的 `dataIndex` 形态）
      const matches = src.matchAll(/dataIndex:\s*\[([^\]]*)\]/g);
      for (const m of matches) {
        const inner = m[1] ?? '';
        if (!inner.includes(',')) continue; // 单段 ⇒ 合法
        const line = src.slice(0, m.index).split('\n').length;
        offenders.push(
          `${relative(process.cwd(), file)}:${line} ⇒ dataIndex: [${inner}]`,
        );
      }
    }
    expect(offenders).toEqual([]);
  });

  it('嵌套路径**确实**在用 path()（防「把闸拆了」）', () => {
    const users = walk(SRC_DIR).filter((f) =>
      readFileSync(f, 'utf-8').includes('dataIndex: path('),
    );
    expect(users.length).toBeGreaterThan(0);
  });
});
