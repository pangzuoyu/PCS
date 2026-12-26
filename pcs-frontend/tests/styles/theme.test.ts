import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { antdTheme } from '../../src/styles/theme';

/**
 * AntD 主题色值回归守护。
 *
 * 根因：theme.ts 曾把 `var(--...)` 直接传给 AntD token。darkAlgorithm 解析
 * CSS 变量失败 → 派生色全部降级为 rgb(3,3,3)，PSV 页下拉框/选中按钮文字变黑。
 * 因此 theme.ts 的颜色 token 必须是真实 hex/rgba，且与 tokens.css 同源。
 */
function readTokensCss(): Record<string, string> {
  const css = readFileSync(resolve(__dirname, '../../src/styles/tokens.css'), 'utf-8');
  const map: Record<string, string> = {};
  const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/gi;
  for (const m of css.matchAll(re)) {
    map[m[1]] = m[2].trim();
  }
  return map;
}

function resolveVar(value: string, map: Record<string, string>): string {
  const m = value.match(/^var\((--[a-z0-9-]+)\)$/i);
  return m ? resolveVar(map[m[1]] ?? '', map) : value;
}

const THEME_TOKEN_TO_CSS: Record<string, string> = {
  colorBgBase: '--bg-canvas',
  colorBgContainer: '--bg-panel',
  colorBgElevated: '--bg-elevated',
  colorBgLayout: '--bg-canvas',
  colorBorder: '--border-default',
  colorBorderSecondary: '--border-subtle',
  colorPrimary: '--accent-primary',
  colorPrimaryHover: '--accent-hover',
  colorPrimaryActive: '--accent-active',
  colorSuccess: '--semantic-success',
  colorWarning: '--semantic-warning',
  colorError: '--semantic-danger',
  colorInfo: '--semantic-info',
  colorText: '--text-primary',
  colorTextSecondary: '--text-secondary',
  colorTextTertiary: '--text-tertiary',
  colorTextDisabled: '--text-disabled',
};

const COMPONENT_COLOR_TO_CSS: Array<[string, string, string]> = [
  ['Input', 'colorBgContainer', '--input-bg'],
  ['Table', 'headerBg', '--table-header-bg'],
  ['Table', 'rowHoverBg', '--table-row-hover-bg'],
  ['Table', 'borderColor', '--table-border'],
  ['Modal', 'contentBg', '--bg-panel'],
  ['Modal', 'headerBg', '--bg-panel'],
  ['Drawer', 'colorBgElevated', '--bg-elevated'],
  ['Layout', 'headerBg', '--bg-panel'],
  ['Layout', 'bodyBg', '--bg-canvas'],
  ['Layout', 'siderBg', '--bg-panel'],
];

describe('AntD 主题色值', () => {
  const tokens = readTokensCss();

  it('color token 不是 CSS 变量字符串', () => {
    const token = antdTheme.token as Record<string, unknown>;
    for (const key of Object.keys(THEME_TOKEN_TO_CSS)) {
      expect(token[key], key).not.toMatch(/^var\(/);
    }
    for (const [, key] of COMPONENT_COLOR_TO_CSS) {
      for (const comp of Object.values(antdTheme.components)) {
        const val = (comp as Record<string, unknown>)[key];
        if (typeof val === 'string' && val !== 'transparent') {
          expect(val, key).not.toMatch(/^var\(/);
        }
      }
    }
  });

  it('color token 与 tokens.css 保持一致', () => {
    const token = antdTheme.token as Record<string, unknown>;
    for (const [key, cssVar] of Object.entries(THEME_TOKEN_TO_CSS)) {
      expect(token[key], key).toBe(resolveVar(tokens[cssVar], tokens));
    }
    for (const [component, key, cssVar] of COMPONENT_COLOR_TO_CSS) {
      const comp = (antdTheme.components as Record<string, Record<string, unknown>>)[component];
      expect(comp[key], `${component}.${key}`).toBe(resolveVar(tokens[cssVar], tokens));
    }
  });
});
