/**
 * 治理面**跨语言契约** —— 前端快照 ↔ 后端真身（裁决实施批 G · `TODO-326`）。
 *
 * ## 这组测试钉住的失败模式
 *
 * | # | 失败模式 | 期望 |
 * |---|---|---|
 * | CF-1 | 快照内容**漂移**（后端改了转移表） | 逐态逐条钉死（前端看得见后端变了） |
 * | CF-2 | 前端按钮表**手抄** ⇒ 与后端不一致 | `allowedActions()` 由快照**派生** |
 * | CF-3 | mock **不按快照** ⇒ dev 里能点而生产 409 | mock 对每个 (状态, 动作) 都与快照一致 |
 * | CF-4 | mock 吐**后端没有的码** ⇒ 前端分流永远落兜底 | mock 的码 ⊆ 快照的码 |
 *
 * ⚠️ **快照本身**由后端 pytest 逐条比对
 * （`pcs-backend/tests/architecture/test_frontend_config_contract.py`）
 * ⇒ ⇒ ⇒ 本文件钉的是「**前端怎么用**它」，后端那份钉的是「它对不对」。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { setupServer } from 'msw/node';

import {
  CONFIG_ACTION_TARGET,
  CONFIG_DOUBLE_SIGNOFF_CATEGORIES,
  CONFIG_ERROR_CODES,
  CONFIG_TRANSITIONS,
  allowedActions,
  isActionAllowed,
} from '../../src/constants/configStateMachine';
import { handlers, devOnlyMockHandlers } from '../../src/mocks/handlers';
import { resetConfigAssetMocks } from '../../src/mocks/configAssets';
import { resetProjectTemplateMocks } from '../../src/mocks/projectTemplates';
import {
  ASSET_FORMULA,
  ASSET_PIPE_CODE,
  ASSET_PROJ,
  ASSET_STD,
  ASSET_TMPL,
} from '../../src/mocks/seed/ids';

const server = setupServer(...handlers, ...devOnlyMockHandlers);

// ⚠️ **治理端点是 SYSTEM_ADMIN 专属**（后端 `app/api/v1/project_templates.py`）
// ⇒ ⇒ ⇒ mock 从 token 认 actor（`TODO-325`）⇒ ⇒ ⇒ 这里得用**管理员** token
// ⇒ ⇒ ⇒ 否则治理面拿到的是 403 而不是状态机答案。
const ADMIN_AUTH = { Authorization: 'Bearer mock-jwt-token:dan' };

/** 配置资产：每个状态一条（mock 种子覆盖 5 态）。 */
const ASSET_BY_STATUS: Record<string, string> = {
  DRAFT: ASSET_PROJ,
  PENDING: ASSET_TMPL,
  APPROVED: ASSET_PIPE_CODE,
  PUBLISHED: ASSET_FORMULA,
  OBSOLETE: ASSET_STD,
};

/** 项目模板：治理种子里的 5 态（顺序 = `seedGovernanceTemplates`）。 */
const TEMPLATE_BY_STATUS: Record<string, string> = {
  DRAFT: '00000000-0000-0000-0000-00000000d001',
  PENDING: '00000000-0000-0000-0000-00000000d002',
  APPROVED: '00000000-0000-0000-0000-00000000d003',
  PUBLISHED: '00000000-0000-0000-0000-00000000d004',
  OBSOLETE: '00000000-0000-0000-0000-00000000d005',
};

function assetFlow(assetId: string, action: string): Promise<Response> {
  // ⚠️ **用管理员 token**（dan / SYSTEM_ADMIN）—— 裁决实施批 I · T3 起
  //    `approve|publish|obsolete` 要 `PROCESS_CONTROLLER` 以上 ⇒ ⇒ ⇒
  //    DESIGNER 打这三个动作拿到的是 **403**（不是状态机答案）。
  //    ⚠️ 角色分档本身的用例在 `tests/mocks/adminAcl.test.ts`。
  return fetch(`/api/v1/config/assets/${assetId}/${action}`, {
    method: 'POST',
    headers: ADMIN_AUTH,
  });
}

function templateFlow(templateId: string, action: string): Promise<Response> {
  return fetch(`/api/v1/project-templates/${templateId}/${action}`, {
    method: 'POST',
    headers: ADMIN_AUTH,
  });
}

describe('治理面契约快照（批 G · TODO-326）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    resetConfigAssetMocks();
    resetProjectTemplateMocks();
  });

  it('CF-1：快照的转移表**逐态钉死**（后端改了这里就红）', () => {
    expect(CONFIG_TRANSITIONS).toEqual({
      APPROVED: ['OBSOLETE', 'PUBLISH'],
      DRAFT: ['OBSOLETE', 'SUBMIT'],
      OBSOLETE: [],
      PENDING: ['APPROVE', 'REJECT'],
      PUBLISHED: ['OBSOLETE'],
    });
    // 动作 → 目标状态
    expect(CONFIG_ACTION_TARGET).toEqual({
      APPROVE: 'APPROVED',
      OBSOLETE: 'OBSOLETE',
      PUBLISH: 'PUBLISHED',
      REJECT: 'DRAFT',
      SUBMIT: 'PENDING',
    });
    // 双段签（公式资产要两次审批）
    expect([...CONFIG_DOUBLE_SIGNOFF_CATEGORIES]).toEqual(['CATEGORY_2']);
  });

  it('CF-1b：快照的错误码**逐条钉死**（401 必须是 MISSING_BEARER）', () => {
    expect(CONFIG_ERROR_CODES.unauthorized).toBe('MISSING_BEARER');
    expect(CONFIG_ERROR_CODES.forbidden).toBe('ROLE_FORBIDDEN');
    expect(CONFIG_ERROR_CODES.not_found).toBe('HTTP_404');
    expect(CONFIG_ERROR_CODES.bad_transition).toBe('HTTP_409');
    expect(CONFIG_ERROR_CODES.template_bad_transition).toBe('TEMPLATE_BAD_TRANSITION');
  });

  it('CF-2：按钮表由快照**派生**（DRAFT / APPROVED 各有「作废」）', () => {
    expect(allowedActions('DRAFT')).toEqual(['submit', 'obsolete']);
    expect(allowedActions('PENDING')).toEqual(['approve']);
    expect(allowedActions('APPROVED')).toEqual(['publish', 'obsolete']);
    expect(allowedActions('PUBLISHED')).toEqual(['obsolete']);
    expect(allowedActions('OBSOLETE')).toEqual([]);
    // ⚠️ `REJECT` 后端允许但**没有端点** ⇒ 不在前端露出
    expect(isActionAllowed('PENDING', 'reject')).toBe(true);
    expect(allowedActions('PENDING')).not.toContain('reject');
  });

  it('CF-3a：配置资产 mock 对每个 (状态, 动作) 都与快照一致', async () => {
    for (const [status, assetId] of Object.entries(ASSET_BY_STATUS)) {
      for (const action of ['submit', 'publish', 'obsolete'] as const) {
        const resp = await assetFlow(assetId, action);
        const allowed = isActionAllowed(status, action);
        if (allowed) {
          expect(resp.status, `${status} → ${action} 应当成功`).toBe(200);
          expect((await resp.json()).status).toBe(CONFIG_ACTION_TARGET[action.toUpperCase()]);
        } else {
          expect(resp.status, `${status} → ${action} 应当 409`).toBe(409);
          expect((await resp.json()).code).toBe(CONFIG_ERROR_CODES.bad_transition);
        }
        // 每次转移都改内存态 ⇒ 复位后再测下一格
        resetConfigAssetMocks();
      }
    }
  });

  it('CF-3b：项目模板 mock 对每个 (状态, 动作) 都与快照一致', async () => {
    for (const [status, templateId] of Object.entries(TEMPLATE_BY_STATUS)) {
      for (const action of ['submit', 'approve', 'publish', 'obsolete'] as const) {
        const resp = await templateFlow(templateId, action);
        const allowed = isActionAllowed(status, action);
        if (allowed) {
          expect(resp.status, `${status} → ${action} 应当成功`).toBe(200);
          expect((await resp.json()).status).toBe(CONFIG_ACTION_TARGET[action.toUpperCase()]);
        } else {
          expect(resp.status, `${status} → ${action} 应当 409`).toBe(409);
          expect((await resp.json()).code).toBe(CONFIG_ERROR_CODES.template_bad_transition);
        }
        resetProjectTemplateMocks();
      }
    }
  });

  it('CF-4：mock 吐出的错误码**都在快照里**（前端分流才有分支可走）', async () => {
    const codes = new Set(Object.values(CONFIG_ERROR_CODES));
    const unauthorized = await fetch('/api/v1/config/assets', { headers: {} });
    expect(unauthorized.status).toBe(401);
    expect((await unauthorized.json()).code).toBe(CONFIG_ERROR_CODES.unauthorized);

    const notFound = await assetFlow('00000000-0000-0000-0000-00000000ffff', 'submit');
    expect((await notFound.json()).code).toBe(CONFIG_ERROR_CODES.not_found);

    const badTransition = await assetFlow(ASSET_PROJ, 'publish');
    expect((await badTransition.json()).code).toBe(CONFIG_ERROR_CODES.bad_transition);

    const templateMissing = await templateFlow(
      '00000000-0000-0000-0000-00000000ffff',
      'submit',
    );
    expect((await templateMissing.json()).code).toBe(CONFIG_ERROR_CODES.template_not_found);

    // ⇒ ⇒ ⇒ 上面四个码都来自快照 ⇒ 快照与 mock 是**同一份**
    for (const code of [
      CONFIG_ERROR_CODES.unauthorized,
      CONFIG_ERROR_CODES.not_found,
      CONFIG_ERROR_CODES.bad_transition,
      CONFIG_ERROR_CODES.template_not_found,
    ]) {
      expect(codes.has(code)).toBe(true);
    }
  });
});
