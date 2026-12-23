/**
 * BEDD 版本 MSW handlers 状态流转测试。
 *
 * 钉住 mock 与后端一致的三条语义：
 * 1. 创建待审批版本不覆盖生效文档，批准后才发布；
 * 2. 已退回版本仍可重提，也允许继续创建新版本；
 * 3. 新版本批准后，旧 CHECK_REJECTED 不再作为 pending 返回。
 */
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { setupServer } from "msw/node";

import { handlers, mockAuthToken } from "../../src/mocks/handlers";
import { signFlowHandlers } from "../../src/mocks/signFlow";
import { MOCK_PROJECT_ID } from "../../src/mocks/seed/ids";

const server = setupServer(...handlers, ...signFlowHandlers);
const BASE = `/api/v1/projects/${MOCK_PROJECT_ID}/bedd`;
const AUTH = {
  Authorization: `Bearer ${mockAuthToken}`,
  "Content-Type": "application/json",
};

beforeAll(() => server.listen({ onUnhandledRequest: "bypass" }));
afterAll(() => server.close());

describe("MSW BEDD 版本审批", () => {
  it("待批不覆盖生效文档；通过后发布；旧退回版本不阻塞新版本", async () => {
    const initial = await (await fetch(BASE, { headers: AUTH })).json();
    expect(initial.pending_revision).toBeNull();

    const first = await fetch(`${BASE}/revisions`, {
      method: "POST",
      headers: AUTH,
      body: JSON.stringify({
        document: { meteorology: { temperature: 28.6 } },
        source_type: "MANUAL",
      }),
    });
    expect(first.status).toBe(201);
    const firstBody = await first.json();
    expect(firstBody.version_no).toBe(1);
    expect(firstBody.sign_status).toBe("IN_APPROVAL");

    const pending = await (await fetch(BASE, { headers: AUTH })).json();
    expect(pending.pending_revision.revision_id).toBe(firstBody.revision_id);
    expect(pending.document.meteorology.temperature).not.toBe(28.6);

    const approved = await fetch(
      `/api/v1/records/BeddRevision/${firstBody.revision_id}/approval-step`,
      {
        method: "POST",
        headers: AUTH,
        body: JSON.stringify({ decision: "PASS" }),
      },
    );
    expect(approved.status).toBe(200);

    const active = await (await fetch(BASE, { headers: AUTH })).json();
    expect(active.document.meteorology.temperature).toBe(28.6);
    expect(active.active_version_no).toBe(1);
    expect(active.pending_revision).toBeNull();

    const second = await fetch(`${BASE}/revisions`, {
      method: "POST",
      headers: AUTH,
      body: JSON.stringify({
        document: { meteorology: { temperature: 30 } },
        source_type: "MANUAL",
      }),
    });
    const secondBody = await second.json();
    expect(secondBody.version_no).toBe(2);
    const rejected = await fetch(
      `/api/v1/records/BeddRevision/${secondBody.revision_id}/approval-step`,
      {
        method: "POST",
        headers: AUTH,
        body: JSON.stringify({ decision: "REJECT" }),
      },
    );
    expect(rejected.status).toBe(200);

    const rejectedView = await (await fetch(BASE, { headers: AUTH })).json();
    expect(rejectedView.pending_revision.sign_status).toBe("CHECK_REJECTED");

    const third = await fetch(`${BASE}/revisions`, {
      method: "POST",
      headers: AUTH,
      body: JSON.stringify({
        document: { meteorology: { temperature: 35 } },
        source_type: "MANUAL",
      }),
    });
    expect(third.status).toBe(201);
    const thirdBody = await third.json();
    expect(thirdBody.version_no).toBe(3);

    await fetch(
      `/api/v1/records/BeddRevision/${thirdBody.revision_id}/approval-step`,
      {
        method: "POST",
        headers: AUTH,
        body: JSON.stringify({ decision: "PASS" }),
      },
    );
    const finalView = await (await fetch(BASE, { headers: AUTH })).json();
    expect(finalView.document.meteorology.temperature).toBe(35);
    expect(finalView.active_version_no).toBe(3);
    expect(finalView.pending_revision).toBeNull();

    const old = await (
      await fetch(`${BASE}/revisions/${secondBody.revision_id}`, { headers: AUTH })
    ).json();
    expect(old.sign_status).toBe("CHECK_REJECTED");
  });
});
