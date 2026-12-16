/**
 * 配置资产的**状态流转**动作（裁决实施批 F · Task 4）。
 *
 * ## 这组测试钉住的失败模式
 *
 * | # | 失败模式 | 期望 |
 * |---|---|---|
 * | FF-1 | 「提交 / 发布 / 下架」**没有前端入口** ⇒ 用户只能手工 curl | 每行按状态给出**流转**按钮 |
 * | FF-2 | 按钮**全都可点** ⇒ 用户点了才知道不行 | 按**后端转移表**：DRAFT→提交/作废 · PENDING→审批 · APPROVED→发布/作废 · PUBLISHED→下架 |
 * | FF-3 | 点了**不发请求**（只有死 prop） | 打 `POST /api/v1/config/assets/{id}/{action}` |
 * | FF-4 | 成功后页面状态**不变** ⇒ 用户以为没生效 | 该行状态**就地更新**（后端返回的摘要为准） |
 * | FF-5 | 403 说「失败」⇒ 用户不知道自己没权限 | 显示**后端原文**（`需要角色 [...]`）|
 * | FF-6 | 403 兜底文案**写死** SYSTEM_ADMIN ⇒ 与实际 ACL 不符 | 兜底文案**不写死**角色 |
 *
 * ⚠️ **单独一个文件**（不塞进 `AssetListPage.test.tsx`）—— 那一整份**不用**
 * MSW（纯 props 渲染）⇒ ⇒ ⇒ 把它接上 MSW 会让**全部**既有用例都被
 * 请求拦截器管着 ⇒ ⇒ ⇒ 隔离在这里。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import { AssetListPage } from '../../../src/pages/config/AssetListPage';
import type { ConfigAsset, ConfigAssetStatus } from '../../../src/types/configAsset';

const ROWS: ConfigAsset[] = [
  {
    asset_id: 'a-draft',
    name: '草稿资产',
    category: 'CATEGORY_2',
    current_version: 'v1.0',
    status: 'DRAFT',
  },
  {
    asset_id: 'a-pending',
    name: '待审批资产',
    category: 'CATEGORY_2',
    current_version: 'v1.0',
    status: 'PENDING',
  },
  {
    asset_id: 'a-approved',
    name: '已批准资产',
    category: 'CATEGORY_2',
    current_version: 'v1.0',
    status: 'APPROVED',
  },
  {
    asset_id: 'a-published',
    name: '已发布资产',
    category: 'CATEGORY_2',
    current_version: 'v1.0',
    status: 'PUBLISHED',
  },
];

/** 动作 → 动作后的状态（= 后端状态机）。 */
const NEXT_STATUS: Record<string, ConfigAssetStatus> = {
  submit: 'PENDING',
  approve: 'APPROVED',
  publish: 'PUBLISHED',
  obsolete: 'OBSOLETE',
};

const ACTIONS = ['submit', 'approve', 'publish', 'obsolete'] as const;

/** 动作端点被打了哪些请求。 */
let calls: { assetId: string; action: string }[] = [];
/** 动作端点的返回（由用例改）。 */
let actionStatus = 200;
/** 动作端点失败时的**响应体**（由用例改 ⇒ 测「后端没给 message」）。 */
let actionBody: Record<string, string> = {
  code: 'HTTP_403',
  message: '需要角色 [SYSTEM_ADMIN]',
};

const server = setupServer(
  http.post('/api/v1/config/assets/:assetId/:action', ({ params }) => {
    const assetId = String(params.assetId);
    const action = String(params.action);
    calls.push({ assetId, action });
    if (actionStatus !== 200) {
      return HttpResponse.json(actionBody, { status: actionStatus });
    }
    const row = ROWS.find((r) => r.asset_id === assetId);
    return HttpResponse.json({
      ...(row ?? ROWS[0]),
      status: NEXT_STATUS[action] ?? row?.status,
    });
  }),
);

function rowOf(assetId: string): HTMLElement {
  const el = document.querySelector(`[data-asset-id="${assetId}"]`);
  if (!el) throw new Error(`row not found: ${assetId}`);
  return el as HTMLElement;
}

describe('AssetListPage —— 配置资产的状态流转动作', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'warn' }));
  afterAll(() => server.close());
  beforeEach(() => {
    calls = [];
    actionStatus = 200;
    actionBody = { code: 'HTTP_403', message: '需要角色 [SYSTEM_ADMIN]' };
  });

  it('FF-1/FF-2：可点动作 = **后端转移表**（DRAFT/APPROVED 各有两个）', () => {
    render(<AssetListPage assets={ROWS} />);
    const expectEnabled = (assetId: string, enabled: readonly string[]) => {
      const row = rowOf(assetId);
      for (const a of ACTIONS) {
        const btn = within(row).getByTestId(`asset-action-${a}`);
        if (enabled.includes(a)) {
          expect(btn, `${assetId} 的 ${a} 应当可点`).not.toBeDisabled();
        } else {
          expect(btn, `${assetId} 的 ${a} 应当禁用`).toBeDisabled();
        }
      }
    };
    // ⚠️ `DRAFT→作废` / `APPROVED→作废` 后端**允许**（TRANSITIONS）⇒ ⇒ ⇒
    // 前端此前漏给 ⇒ 入口一开就会 409 ⇒ 真相源 = `constants/configStateMachine`
    expectEnabled('a-draft', ['submit', 'obsolete']);
    expectEnabled('a-pending', ['approve']);
    expectEnabled('a-approved', ['publish', 'obsolete']);
    expectEnabled('a-published', ['obsolete']);
  });

  it('FF-3：点「提交」⇒ 打 POST /config/assets/{id}/submit', async () => {
    render(<AssetListPage assets={ROWS} />);
    fireEvent.click(within(rowOf('a-draft')).getByTestId('asset-action-submit'));
    await waitFor(() => expect(calls.length).toBe(1));
    expect(calls[0]).toEqual({ assetId: 'a-draft', action: 'submit' });
  });

  it('FF-4：成功后该行状态**就地更新**（后端返回的摘要为准）', async () => {
    render(<AssetListPage assets={ROWS} />);
    fireEvent.click(within(rowOf('a-draft')).getByTestId('asset-action-submit'));
    await waitFor(() =>
      expect(rowOf('a-draft').getAttribute('data-status')).toBe('PENDING'),
    );
  });

  it('FF-5：403 ⇒ 显示**后端原文**（不写死 SYSTEM_ADMIN）', async () => {
    // ⚠️ 2026-12-16 评审 LOW 发现：原实现把角色**写死**成 SYSTEM_ADMIN
    // ⇒ ⇒ ⇒ 四个动作的 ACL 各不相同（submit 允许 DESIGNER）
    // ⇒ ⇒ ⇒ 「DESIGNER 被拒」也被说成「需要 SYSTEM_ADMIN」⇒ ⇒ ⇒ **说谎**。
    // ⇒ ⇒ ⇒ 现在显示**后端原文**（`需要角色 [...]`）。
    actionStatus = 403;
    render(<AssetListPage assets={ROWS} />);
    fireEvent.click(within(rowOf('a-draft')).getByTestId('asset-action-submit'));
    await waitFor(() => expect(screen.getByTestId('asset-flow-error')).toBeTruthy());
    expect(screen.getByText('需要角色 [SYSTEM_ADMIN]')).toBeTruthy();
  });

  it('FF-6：403 **没有 message** ⇒ 兜底文案（不是空的，也不是写死的角色）', async () => {
    // ⇒ ⇒ ⇒ 后端**没给** message 时也要有话说 ⇒ ⇒ ⇒ 且**不写死** SYSTEM_ADMIN
    // ⇒ ⇒ ⇒（submit 的 ACL 里**有** DESIGNER ⇒ 写死就是错的）
    actionStatus = 403;
    actionBody = {};
    render(<AssetListPage assets={ROWS} />);
    fireEvent.click(within(rowOf('a-draft')).getByTestId('asset-action-submit'));
    await waitFor(() => expect(screen.getByTestId('asset-flow-error')).toBeTruthy());
    expect(screen.getByText('权限不足：该操作需要更高角色')).toBeTruthy();
    expect(screen.queryByText('该操作需要 SYSTEM_ADMIN')).toBeNull();
    actionBody = { code: 'HTTP_403', message: '需要角色 [SYSTEM_ADMIN]' };
  });
});
