/**
 * dev-only mock 会话标记（2026-12-06）。
 *
 * ## 为什么要有这一组测试
 *
 * `src/store/auth.ts` 新增了 `saveMockSession` / `readMockSession` /
 * `clearMockSession` ⇒ ⇒ ⇒ 它们是「整页刷新后能自动恢复 mock 会话」这条
 * 路径的**唯一真相源** ⇒ ⇒ ⇒ 一旦失效，症状是「刷新又掉回登录页」
 * ⇒ ⇒ ⇒ **不报错、不红** ⇒ ⇒ ⇒ 只能靠测试钉住。
 *
 * ## 三条必须钉住的不变式
 *
 * 1. 标记里**只有用户名**（不是 token）⇒ ⇒ ⇒ 泄露不出凭据；
 * 2. `clearSession()`（登出 / 401 会话结束）**必须**连标记一起清
 *    ⇒ ⇒ ⇒ 否则「登出后刷新又变登录态」⇒ ⇒ ⇒ **登出形同虚设**；
 * 3. 存储不可用（隐私模式 / 无 `window`）⇒ ⇒ ⇒ 一律**不抛**。
 */
import { describe, it, expect, beforeEach, afterEach } from 'vitest';

import {
  MOCK_SESSION_KEY,
  clearMockSession,
  readMockSession,
  saveMockSession,
  useAuth,
} from '../../src/store/auth';

describe('mock 会话标记', () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    useAuth.setState({
      accessToken: null,
      refreshToken: null,
      username: null,
      role: null,
      userId: null,
    });
  });

  afterEach(() => {
    window.sessionStorage.clear();
  });

  it('存的是**用户名**，不是 token', () => {
    saveMockSession('alice');
    const raw = window.sessionStorage.getItem(MOCK_SESSION_KEY);
    expect(raw).toBe('alice');
    // ⇒ ⇒ ⇒ 里面**绝不能**出现 token 形状的字符串
    expect(raw).not.toContain('token');
    expect(raw).not.toContain('jwt');
  });

  it('读回刚写的用户名（没有 ⇒ null）', () => {
    expect(readMockSession()).toBeNull();
    saveMockSession('bob');
    expect(readMockSession()).toBe('bob');
  });

  it('clearMockSession ⇒ 读回 null', () => {
    saveMockSession('carol');
    clearMockSession();
    expect(readMockSession()).toBeNull();
  });

  it('⚠️ clearSession（登出 / 401）**必须**连标记一起清', () => {
    // ⇒ ⇒ 若这条挂了 ⇒ ⇒ ⇒ 登出后刷新**又**自动恢复 ⇒ ⇒ ⇒ 登出形同虚设
    saveMockSession('dan');
    useAuth.getState().clearSession();
    expect(readMockSession()).toBeNull();
  });

  it('存储抛异常时不炸（隐私模式 / 禁用存储）', () => {
    const original = window.sessionStorage.setItem.bind(window.sessionStorage);
    window.sessionStorage.setItem = () => {
      throw new Error('QuotaExceeded');
    };
    expect(() => saveMockSession('erin')).not.toThrow();
    expect(() => readMockSession()).not.toThrow();
    expect(() => clearMockSession()).not.toThrow();
    window.sessionStorage.setItem = original;
  });
});
