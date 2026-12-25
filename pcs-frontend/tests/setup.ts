import '@testing-library/jest-dom/vitest';
import { afterEach, vi } from 'vitest';
import { cleanup, configure } from '@testing-library/react';

import { resetMockStores } from '../src/mocks/store';

// 全量 suite 并发跑时默认 1s 的 waitFor/findBy 等待线在 CPU 争抢下偶发超时
// （单文件重跑恒绿）⇒ 与 vitest testTimeout 一起放宽，仍是有界等待。
configure({ asyncUtilTimeout: 5_000 });

// reactflow v11 挂载画布时 `new ResizeObserver(...)`；jsdom 没有 ⇒ 最小 stub。
// jsdom 无布局（offsetWidth / getBoundingClientRect 全 0）⇒ reactflow 测不到节点与
// 手柄尺寸就不渲染边 ⇒ 在 observe 时补一组确定尺寸并异步回调。
class ResizeObserverStub {
  private cb: ResizeObserverCallback;
  constructor(cb: ResizeObserverCallback) {
    this.cb = cb;
  }
  observe(target: Element) {
    if (target instanceof HTMLElement && !target.dataset.rfStubSized) {
      target.dataset.rfStubSized = '1';
      const isNode = target.classList.contains('react-flow__node');
      const w = isNode ? 160 : 800;
      const h = isNode ? 48 : 600;
      if (target.offsetWidth === 0) {
        Object.defineProperty(target, 'offsetWidth', { configurable: true, value: w });
      }
      if (target.offsetHeight === 0) {
        Object.defineProperty(target, 'offsetHeight', { configurable: true, value: h });
      }
      target.getBoundingClientRect = () =>
        ({ x: 0, y: 0, left: 0, top: 0, right: w, bottom: h, width: w, height: h, toJSON: () => ({}) }) as DOMRect;
      target.querySelectorAll('.react-flow__handle').forEach((handle) => {
        const hel = handle as HTMLElement;
        if (hel.offsetWidth === 0) {
          Object.defineProperty(hel, 'offsetWidth', { configurable: true, value: 6 });
        }
        if (hel.offsetHeight === 0) {
          Object.defineProperty(hel, 'offsetHeight', { configurable: true, value: 6 });
        }
        hel.getBoundingClientRect = () =>
          ({ x: 0, y: 0, left: 0, top: 0, right: 6, bottom: 6, width: 6, height: 6, toJSON: () => ({}) }) as DOMRect;
      });
    }
    this.cb([{ target } as ResizeObserverEntry], this as unknown as ResizeObserver);
  }
  unobserve() {}
  disconnect() {}
}
Object.defineProperty(window, 'ResizeObserver', {
  writable: true,
  value: ResizeObserverStub,
});

// reactflow 用 `new DOMMatrixReadOnly(style.transform).m22` 取缩放比；jsdom 没有。
class DOMMatrixReadOnlyStub {
  m22 = 1;
  constructor(_transform?: string) {}
}
Object.defineProperty(window, 'DOMMatrixReadOnly', {
  writable: true,
  value: DOMMatrixReadOnlyStub,
});

// antd Table / Row / Col use matchMedia for responsive breakpoints;
// jsdom lacks it. Provide a minimal stub.
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// antd rc-table 调 window.getComputedStyle(elt, pseudoElt) 计算 scrollbar;
// jsdom 抛 Not implemented. Polyfill 返回空对象 + getPropertyValue 兜底.
const _originalGetComputedStyle = window.getComputedStyle;
window.getComputedStyle = vi.fn((elt: Element, pseudoElt?: string | null) => {
  try {
    return _originalGetComputedStyle.call(window, elt, pseudoElt);
  } catch {
    // 兜底: 返回伪 CSSStyleDeclaration (antd 只读 .getPropertyValue + 数值)
    return {
      getPropertyValue: () => '0px',
    } as unknown as CSSStyleDeclaration;
  }
}) as typeof window.getComputedStyle;

afterEach(() => {
  cleanup();
  // ⚠️ **批 S2l · TODO-277**：mock 的内存 store 每个用例都要复位 ⇒ ⇒ ⇒
  //    否则「上一个用例 POST 进去的行」会漏进下一个用例的 GET 结果。
  // ⚠️ vitest **每个测试文件独立模块实例** ⇒ ⇒ ⇒ 文件之间本来就隔离
  //    ⇒ ⇒ ⇒ 只需要**文件内**复位 ⇒ ⇒ ⇒ 这里就够。
  resetMockStores();
});