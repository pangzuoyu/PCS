/**
 * 批 A 审批流转 UI 自动化（mock 通道）。
 *
 * 覆盖：
 * 1. 通过路径：alice 提交呼吸阀选型 → bob(CHECKER) 通过 → carol(APPROVER) 通过 ⇒ CHECKED
 * 2. 退回路径：alice 提交 API2000 正常呼吸 → bob 退回（理由必填）⇒ CHECK_REJECTED
 *
 * ⚠️ 切换用户必须走页面内「登出」按钮（SPA 跳转 /login）：
 *    MSW 的审批/记录 store 是模块内存态 ⇒ `page.goto` 整页刷新会清空状态。
 */
import { test, expect } from './fixtures';
import { loginViaUi } from './fixtures';
import type { Page } from '@playwright/test';

test.setTimeout(90_000);

async function logoutAndLoginAs(
  page: Page,
  user: 'alice' | 'bob' | 'carol',
): Promise<void> {
  await page.getByRole('button', { name: /登\s*出/ }).click();
  await page.waitForURL(/\/login$/, { timeout: 15000 });
  if (user !== 'alice') {
    await page.getByTitle('alice (DESIGNER)').click();
    const option = page.locator('.ant-select-item-option', { hasText: user });
    await option.waitFor({ state: 'visible' });
    await option.click();
  }
  await Promise.all([
    page.waitForResponse(
      (res) => res.url().includes('mock-login') && res.status() === 200,
      { timeout: 30000 },
    ),
    page.getByRole('button', { name: '登 录' }).click(),
  ]);
  await page.waitForURL('/', { timeout: 15000 });
}

test.describe('批 A 审批流转（mock 通道）', () => {
  test('呼吸阀选型：提交 → bob 通过 → carol 通过 ⇒ CHECKED', async ({
    page,
  }) => {
    await loginViaUi(page, 'alice');

    // 1. alice 计算并提交呼吸阀选型
    await page.getByRole('menuitem', { name: '呼吸阀选型' }).click();
    await expect(page.getByTestId('breathing-valve-page')).toBeVisible();

    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/api/v1/psv/breathing-valve/calculate') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      page.getByTestId('breathing-valve-calculate').click(),
    ]);

    const [submitRequest] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/submit-approval') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      page.getByTestId('breathing-valve-submit-review').click(),
    ]);
    const submitBody = submitRequest.request().postDataJSON() as Record<
      string,
      unknown
    >;
    expect(submitBody.approval_role).toBeUndefined();
    expect(submitBody.approval_depth).toBeUndefined();

    await expect(page.getByTestId('breathing-valve-save-status')).toContainText(
      '已提交校审',
    );
    const bvRow = page
      .getByTestId('breathing-valve-records-table')
      .locator('tr', { hasText: 'BV-001' });
    await expect(bvRow).toBeVisible();
    await expect(bvRow).toContainText('IN_APPROVAL');

    // 2. bob(CHECKER) 在待审核队列看到并「通过」⇒ 进入第 2 步 APPROVER
    await logoutAndLoginAs(page, 'bob');
    await page.getByRole('menuitem', { name: '计算待审核' }).click();
    await expect(page.getByTestId('pending-approvals-page')).toBeVisible();

    const bobRow = page.locator('tr', { hasText: 'BV-001' });
    await expect(bobRow).toBeVisible();
    await expect(bobRow).toContainText('1/2');
    await bobRow.getByTestId('pending-approval-open').click();

    const passButton = page.getByTestId('record-action-PASS_CHECK');
    await expect(passButton).toBeVisible();
    await expect(passButton).toBeEnabled();
    const [step1] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/approval-step') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      passButton.click(),
    ]);
    const step1Body = (await step1.json()) as Record<string, unknown>;
    expect(step1Body.to_status).toBe('IN_APPROVAL');
    expect(step1Body.approval_step).toBe(2);
    expect(step1Body.approval_depth).toBe(2);

    // bob 队列里该记录消失（下一待批角色是 APPROVER）
    await expect(page.locator('tr', { hasText: 'BV-001' })).toHaveCount(0);

    // 3. carol(APPROVER) 通过 ⇒ CHECKED
    await logoutAndLoginAs(page, 'carol');
    await page.getByRole('menuitem', { name: '计算待审核' }).click();
    await expect(page.getByTestId('pending-approvals-page')).toBeVisible();

    const carolRow = page.locator('tr', { hasText: 'BV-001' });
    await expect(carolRow).toBeVisible();
    await expect(carolRow).toContainText('2/2');
    await carolRow.getByTestId('pending-approval-open').click();

    const passButton2 = page.getByTestId('record-action-PASS_CHECK');
    await expect(passButton2).toBeVisible();
    const [step2] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/approval-step') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      passButton2.click(),
    ]);
    const step2Body = (await step2.json()) as Record<string, unknown>;
    expect(step2Body.to_status).toBe('CHECKED');
    await expect(page.locator('tr', { hasText: 'BV-001' })).toHaveCount(0);

    // 4. alice 回到呼吸阀选型，记录表状态为 CHECKED
    await logoutAndLoginAs(page, 'alice');
    await page.getByRole('menuitem', { name: '呼吸阀选型' }).click();
    const finalRow = page
      .getByTestId('breathing-valve-records-table')
      .locator('tr', { hasText: 'BV-001' });
    await expect(finalRow).toBeVisible();
    await expect(finalRow).toContainText('CHECKED');
  });

  test('API2000 正常呼吸：bob 退回（理由必填）⇒ CHECK_REJECTED', async ({
    page,
  }) => {
    await loginViaUi(page, 'alice');

    // 1. alice 切到正常呼吸 Tab，计算并提交
    await page.getByRole('menuitem', { name: '呼吸阀选型' }).click();
    await expect(page.getByTestId('breathing-valve-hub-page')).toBeVisible();
    await page.getByRole('tab', { name: 'API2000 正常呼吸' }).click();
    await expect(page.getByTestId('api2000-normal-venting-panel')).toBeVisible();

    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/api/v1/psv/api2000-normal-venting/calculate') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      page.getByTestId('api2000-normal-venting-calculate').click(),
    ]);

    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/submit-approval') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      page.getByTestId('api2000-normal-venting-submit-review').click(),
    ]);

    await expect(
      page.getByTestId('api2000-normal-venting-save-status'),
    ).toContainText('已提交校审');
    const nvRow = page
      .getByTestId('api2000-normal-venting-records-table')
      .locator('tr', { hasText: 'NV-001' });
    await expect(nvRow).toBeVisible();
    await expect(nvRow).toContainText('IN_APPROVAL');

    // 2. bob 打开待审核 → 退回：理由为空时确认按钮禁用
    await logoutAndLoginAs(page, 'bob');
    await page.getByRole('menuitem', { name: '计算待审核' }).click();
    await expect(page.getByTestId('pending-approvals-page')).toBeVisible();

    const bobRow = page.locator('tr', { hasText: 'NV-001' });
    await expect(bobRow).toBeVisible();
    await bobRow.getByTestId('pending-approval-open').click();

    await page.getByTestId('record-action-REJECT_CHECK').click();
    const reasonInput = page.getByTestId('record-action-reason-input');
    await expect(reasonInput).toBeVisible();
    const okButton = page.getByTestId('record-action-reason-ok');
    await expect(okButton).toBeDisabled();

    await reasonInput.fill('数据有误，请复核');
    await expect(okButton).toBeEnabled();

    const [rejectResponse] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes('/approval-step') &&
          r.request().method() === 'POST' &&
          r.status() === 200,
      ),
      okButton.click(),
    ]);
    const rejectBody = (await rejectResponse.json()) as Record<
      string,
      unknown
    >;
    expect(rejectBody.to_status).toBe('CHECK_REJECTED');
    const rejectRequest = rejectResponse.request().postDataJSON() as Record<
      string,
      unknown
    >;
    expect(rejectRequest.decision).toBe('REJECT');
    expect(rejectRequest.reason).toBe('数据有误，请复核');

    await expect(page.locator('tr', { hasText: 'NV-001' })).toHaveCount(0);

    // 3. alice 回来看到 CHECK_REJECTED
    await logoutAndLoginAs(page, 'alice');
    await page.getByRole('menuitem', { name: '呼吸阀选型' }).click();
    await page.getByRole('tab', { name: 'API2000 正常呼吸' }).click();
    const finalRow = page
      .getByTestId('api2000-normal-venting-records-table')
      .locator('tr', { hasText: 'NV-001' });
    await expect(finalRow).toBeVisible();
    await expect(finalRow).toContainText('CHECK_REJECTED');
  });
});
