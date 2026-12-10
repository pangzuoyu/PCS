/**
 * MSW 变更单 mock 的**作废报错口径**（批 F · 用户裁决「统一成 409」）。
 *
 * ## 为什么要有这组测试
 *
 * 后端把「有单但**已关闭**」与「**竞态窗口**」**统一成 409
 * `CHANGE_NOTICE_ALREADY_CLOSED`**，只有「**从来没有**变更单」才 404
 * ⇒ ⇒ ⇒ mock 若一律返 404 ⇒ **与后端不同形** ⇒ ⇒ ⇒ 前端测不出
 * 「单已关」与「单不存在」的区别 ⇒ ⇒ ⇒ mock 必须**跟住**后端口径。
 *
 * ## 钉住的失败模式
 *
 * | # | 失败模式 | 期望 |
 * |---|---|---|
 * | RF-1 | mock 对「已作废的单」仍返 404 ⇒ 前端以为单不存在 | 409 `CHANGE_NOTICE_ALREADY_CLOSED` |
 * | RF-2 | mock 对「从来没有单」返 409 ⇒ 与后端不同形 | 404 `CHANGE_NOTICE_NOT_FOUND` |
 * | RF-3 | 重新建单后仍被「已关闭」标记挡住 | 新单**取代**旧单 ⇒ 可再次作废 |
 */
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { setupServer } from 'msw/node';

import { changeNoticeHandlers } from '../../src/mocks/changeNotices';
// ⚠️ **批 S2l · TODO-276**：记录 id 必须是 **uuid** —— mock 的
//    `RecordActionResponse.record_id` 就是**路径参数回显** ⇒ 传非 uuid ⇒
//    响应体违约（契约里 `record_id` = `format: uuid`）⇒ 真库也会拒。
import { newMockUuid } from '../../src/mocks/seed/ids';

const server = setupServer(...changeNoticeHandlers);

const BASE = '/api/v1/records';
const RECORD_TYPE = 'CostEstResult';
const AUTH = { Authorization: 'Bearer test-token', 'Content-Type': 'application/json' };

/** 三个用例各用**不同的**记录 id（mock 的内存态按 id 分 ⇒ 共用会互相污染）。 */
const RECORD_R1 = newMockUuid('0020', 1);
const RECORD_R2 = newMockUuid('0020', 2);
const RECORD_R3 = newMockUuid('0020', 3);

/**
 * 走完整状态机，让记录进入 CHANGED（建单的前置）。
 *
 * ⚠️ **每个用例用不同的 recordId** ⇒ mock 的内存态（`openNotices` /
 * `closedNotices`）是**模块级**的 ⇒ 共用 id 会互相污染 ⇒ RF-2 会看到
 * 前一个用例留下的「已关闭」标记。
 */
async function makeRecordChanged(recordId: string): Promise<void> {
  await fetch(`${BASE}/${RECORD_TYPE}/${recordId}/initiate-change`, {
    method: 'POST',
    headers: AUTH,
  });
  await fetch(`${BASE}/${RECORD_TYPE}/${recordId}/apply-change`, {
    method: 'POST',
    headers: AUTH,
  });
}

async function createNotice(recordId: string): Promise<Response> {
  return fetch(`${BASE}/${RECORD_TYPE}/${recordId}/change-notice`, {
    method: 'POST',
    headers: AUTH,
    body: JSON.stringify({ change_type: 'DATA_CORRECTION', reason: '建错了' }),
  });
}

async function cancel(recordId: string): Promise<Response> {
  return fetch(`${BASE}/${RECORD_TYPE}/${recordId}/change-notice/cancel`, {
    method: 'POST',
    headers: AUTH,
    body: JSON.stringify({ reason: '作废原因' }),
  });
}

describe('变更单 mock —— 作废的报错口径', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());

  it('RF-1 单已作废 ⇒ 再作废返 409 CHANGE_NOTICE_ALREADY_CLOSED', async () => {
    await makeRecordChanged(RECORD_R1);
    await createNotice(RECORD_R1);

    const first = await cancel(RECORD_R1);
    expect(first.status).toBe(200);
    expect((await first.json()).sign_status).toBe('OBSOLETE');

    const second = await cancel(RECORD_R1);
    expect(second.status).toBe(409);
    expect((await second.json()).code).toBe('CHANGE_NOTICE_ALREADY_CLOSED');
  });

  it('RF-2 从来没有变更单 ⇒ 404 CHANGE_NOTICE_NOT_FOUND', async () => {
    const resp = await cancel(RECORD_R2);
    expect(resp.status).toBe(404);
    expect((await resp.json()).code).toBe('CHANGE_NOTICE_NOT_FOUND');
  });

  it('RF-3 重新建单 ⇒ 新单取代旧单 ⇒ 可再次作废（200）', async () => {
    await makeRecordChanged(RECORD_R3);
    await createNotice(RECORD_R3);
    expect((await cancel(RECORD_R3)).status).toBe(200);

    await createNotice(RECORD_R3);
    const again = await cancel(RECORD_R3);
    expect(again.status).toBe(200);
    expect((await again.json()).sign_status).toBe('OBSOLETE');
  });
});
