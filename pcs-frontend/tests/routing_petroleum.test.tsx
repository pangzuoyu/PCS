import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import App from '../src/App';

const APP_TSX = readFileSync(resolve(__dirname, '../src/App.tsx'), 'utf8');
const MAIN_LAYOUT_TSX = readFileSync(
  resolve(__dirname, '../src/layouts/MainLayout.tsx'),
  'utf8',
);
const ROUTE_WRAPPERS_TSX = readFileSync(
  resolve(__dirname, '../src/pages/routeWrappers.tsx'),
  'utf8',
);

describe('石油馏分物性 路由 + 菜单注册', () => {
  it('App.tsx 模块加载无报错', () => {
    expect(App).toBeDefined();
  });

  it("App.tsx 路由表注册 path: 'petroleum' → PetroleumRoute", () => {
    expect(APP_TSX).toMatch(/path:\s*['"]petroleum['"]/);
    expect(APP_TSX).toMatch(/element:\s*<PetroleumRoute\s*\/>/);
  });

  it('routeWrappers.tsx 定义并 export PetroleumRoute', () => {
    expect(ROUTE_WRAPPERS_TSX).toMatch(/export\s+function\s+PetroleumRoute/);
    expect(ROUTE_WRAPPERS_TSX).toMatch(
      /import\s+\{[^}]*PetroleumComputePage[^}]*\}\s+from\s+['"]\.\/petroleum\/PetroleumComputePage['"]/,
    );
  });

  it('MainLayout 菜单注册 key: /petroleum label: 石油馏分物性', () => {
    expect(MAIN_LAYOUT_TSX).toMatch(/key:\s*['"]\/petroleum['"]/);
    expect(MAIN_LAYOUT_TSX).toMatch(/label:\s*['"]石油馏分物性['"]/);
  });
});
