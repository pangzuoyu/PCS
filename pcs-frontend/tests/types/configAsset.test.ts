/**
 * CONFIG 资产的**两张词表**必须与契约**逐字一致**（bug-190 · 2026-12-02）。
 *
 * ## 为什么这条守卫还存在
 *
 * bug-190 的根因 = 「前端编了一份数据模型」：`ConfigAsset` 手写副本里的
 * `category` 用了**六个前端自造的**语义名（FORMULA / COEFFICIENT / …），
 * 而 DB 的 CheckConstraint 只允许 `CATEGORY_1~6`
 * ⇒ ⇒ ⇒ 生产上按类别过滤的 Tabs **一档都命中不了**。
 *
 * 类型并进 `components['schemas']['AssetResponse']` 之后，**还剩一个洞**：
 * `CONFIG_CATEGORY_LABEL` / `CONFIG_STATUS_LABEL` 这两张**标签映射表**的键
 * 仍然是**手写的** ⇒ 契约的枚举一改（加值 / 删值 / 改名），前端会**静默**失配
 * （少一态 ⇒ 空标签；多一态 ⇒ 标签表缺项 ⇒ 渲染出 `undefined`）。
 *
 * ⇒ ⇒ ⇒ 本文件把两张表的键与**契约枚举**逐字比对 ⇒ ⇒ ⇒ 契约一动就红。
 *
 * ## 判据从哪来
 *
 * ⚠️ 取自 **`openapi.snapshot.json`**（G-08 闸自动同步）⇒ ⇒ ⇒ **不是**手抄清单
 * ⇒ ⇒ ⇒ 契约改了 ⇒ 本文件自动跟着变 ⇒ ⇒ ⇒ 不会「拿着旧清单说一切正常」。
 */
import { describe, it, expect, expectTypeOf } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import type { components } from '../../src/types/api';
import {
  CONFIG_CATEGORY_LABEL,
  CONFIG_CATEGORY_ORDER,
  CONFIG_STATUS_LABEL,
  type ConfigAsset,
} from '../../src/types/configAsset';

const ROOT = process.cwd();

interface OpenApiSchema {
  enum?: string[];
  properties?: Record<string, unknown>;
}

function schema(name: string): OpenApiSchema {
  const snapshot = JSON.parse(
    readFileSync(join(ROOT, 'openapi.snapshot.json'), 'utf8'),
  ) as { components?: { schemas?: Record<string, OpenApiSchema> } };
  const found = snapshot.components?.schemas?.[name];
  expect(found, `契约里没有 ${name} 这个 schema`).toBeTruthy();
  return found as OpenApiSchema;
}

function enumOf(name: string): string[] {
  const values = schema(name).enum;
  expect(values, `${name} 的词表不是 enum`).toBeTruthy();
  return values as string[];
}

/** `AssetResponse.category` 的枚举（它嵌在字段里，不是 schema 顶层）。 */
function categoryEnum(): string[] {
  const field = schema('AssetResponse').properties?.category as OpenApiSchema;
  expect(field?.enum, '`AssetResponse.category` 不是 enum').toBeTruthy();
  return field.enum as string[];
}

describe('CONFIG 词表 —— 与契约逐字一致（bug-190）', () => {
  it('类别标签表的键 = 契约 `AssetResponse.category` 的枚举', () => {
    expect(Object.keys(CONFIG_CATEGORY_LABEL).sort()).toEqual([...categoryEnum()].sort());
  });

  it('tab 顺序 = 契约枚举顺序（= 编号序，不是 SPEC §7.10.1 的展示序）', () => {
    expect(CONFIG_CATEGORY_ORDER).toEqual(categoryEnum());
  });

  it('状态标签表的键 = 契约 `ConfigStatus` 的 5 态', () => {
    expect(Object.keys(CONFIG_STATUS_LABEL).sort()).toEqual([...enumOf('ConfigStatus')].sort());
  });
});

describe('CONFIG 契约 —— 前端不许再有「编出来的字段」（bug-190）', () => {
  it('`AssetResponse` 没有 `updated_by` / `hash` / `tags` 三列', () => {
    const props = Object.keys(schema('AssetResponse').properties ?? {});
    // ⚠️ 这三个字段前端曾经**自己编**出来 ⇒ 渲染成恒空的三块
    for (const ghost of ['updated_by', 'hash', 'tags']) {
      expect(props, `契约里不该有 ${ghost}`).not.toContain(ghost);
    }
  });

  it('前端类型 `ConfigAsset` **就是**契约的 `AssetResponse`（不是手写副本）', () => {
    // ⚠️ 这是**类型级**断言 ⇒ 靠 `npm run typecheck`（tsc --noEmit）断
    // （运行时它是空操作 ⇒ `vitest run` 照绿 ⇒ 但类型漂了就红）
    expectTypeOf<ConfigAsset>().toEqualTypeOf<components['schemas']['AssetResponse']>();
  });
});
