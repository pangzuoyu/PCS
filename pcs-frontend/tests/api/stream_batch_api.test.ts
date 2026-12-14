/**
 * `streamApi.batchSubmitForReview` 的**形状守卫**必须**带上信封**（TODO-298 · M-2）。
 *
 * ## 为什么
 *
 * 404 可能有两种体（人裁 2026-12-14 §5）：
 * 1. **批次结果**（`succeeded` / `failed` 两张清单）⇒ 正常返回；
 * 2. **错误信封**（`{code, message, …}`）⇒ **不是**批次结果。
 *
 * ⚠️ 此前第 2 种情况下守卫抛的是**裸 `Error`** ⇒ ⇒ ⇒ 页面的
 *    `describePcsError` 拿不到信封 ⇒ ⇒ ⇒ 渲染成
 *    「HTTP_500：批量提交校对失败：响应不是批次结果」⇒ ⇒ ⇒
 *    **后端真正的 code / message 被丢掉**（用户看到的是前端自造的假码）。
 *
 * ⇒ 守卫抛出的错误必须**携带 `response.data` 信封** ⇒ ⇒ ⇒ 页面照常
 *    `describePcsError` ⇒ ⇒ ⇒ 显示后端原文。
 */
import { describe, it, expect, beforeAll, afterAll, afterEach } from 'vitest';
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

import { streamApi } from '../../src/api/stream';
import { describePcsError, extractPcsError } from '../../src/api/errors';

const server = setupServer(
  // 404 + **错误信封**（不是批次结果）⇒ 触发形状守卫
  http.post('/api/v1/streams/batch-submit', () =>
    HttpResponse.json(
      { code: 'SIM_STREAM_NOT_FOUND', message: '物流 s-999 不存在' },
      { status: 404 },
    ),
  ),
);

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe('batchSubmitForReview · 形状守卫带上信封（TODO-298 · M-2）', () => {
  it('抛出的错误**携带后端信封**（code / message 不丢）', async () => {
    let caught: unknown;
    try {
      await streamApi.batchSubmitForReview(['s-999']);
    } catch (err) {
      caught = err;
    }
    expect(caught, "形状不对时必须抛错").toBeDefined();
    const envelope = extractPcsError(caught);
    expect(envelope, "抛出的错误**没有 response.data 信封** ⇒ 页面只能显示前端自造文案").not.toBeNull();
    expect(envelope!.code).toBe('SIM_STREAM_NOT_FOUND');
    expect(envelope!.message).toBe('物流 s-999 不存在');
  });

  it('页面看到的文案是**后端原文**，不是「HTTP_500：批量提交校对失败」', async () => {
    let caught: unknown;
    try {
      await streamApi.batchSubmitForReview(['s-999']);
    } catch (err) {
      caught = err;
    }
    const text = describePcsError(caught, '批量提交校对失败');
    expect(text).toBe('SIM_STREAM_NOT_FOUND：物流 s-999 不存在');
    expect(text).not.toContain('HTTP_500');
  });

  it('抛出的仍然是 **Error 实例**（调用点的 `instanceof Error` 判断不能失效）', async () => {
    let caught: unknown;
    try {
      await streamApi.batchSubmitForReview(['s-999']);
    } catch (err) {
      caught = err;
    }
    expect(caught).toBeInstanceOf(Error);
  });
});
