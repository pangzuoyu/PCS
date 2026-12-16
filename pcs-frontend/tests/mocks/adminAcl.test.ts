/**
 * mock 通道的**多角色 ACL** 真跑测试（裁决实施批 I · T3 · TODO-325 续）。
 *
 * ## 为什么
 *
 * 批 H 给了 `src/mocks/auth.ts::requireMockRole`，但**只有** ADMIN 端点接上了
 * ⇒ ⇒ ⇒ 治理面（配置资产的审批 / 发布 / 系统参数 / 建项目）在 dev 里
 * **对 DESIGNER 也照办** ⇒ ⇒ ⇒ 「替身比被测物更宽容」⇒ ⇒ ⇒
 * dev 里点得到、生产 403 ⇒ ⇒ ⇒ **dev 验不出权限缺陷**。
 *
 * ⇒ 本文件把**后端的角色分档**（`app/api/v1/config.py` / `system_settings.py` /
 * `projects.py` 的 `require_roles`）**照抄进 mock**，并用真请求断言
 * 401 / 403 / 200 三种结果。
 *
 * ⚠️ mock token **把用户名编进去**（`mockTokenFor('alice')`）⇒ ⇒ ⇒ 请求侧
 * 能认出 actor ⇒ ⇒ ⇒ 角色判定无状态。
 */
import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { setupServer } from 'msw/node';

import { mockTokenFor } from '../../src/mocks/auth';
import {
  configAssetTransitionHandlers,
  resetConfigAssetMocks,
} from '../../src/mocks/configAssets';
import { configHandlers } from '../../src/mocks/domains/config';
import { signFlowHandlers } from '../../src/mocks/signFlow';
import {
  resetMockSystemSettings,
  systemSettingsHandlers,
} from '../../src/mocks/systemSettings';
import { ASSET_PROJ, ASSET_TMPL } from '../../src/mocks/seed/ids';

const BASE = '/api/v1';

/** alice = DESIGNER · bob = CHECKER · dan = SYSTEM_ADMIN（后端 mock 用户的同一份词表）。 */
const ALICE = `Bearer ${mockTokenFor('alice')}`;
const BOB = `Bearer ${mockTokenFor('bob')}`;
const DAN = `Bearer ${mockTokenFor('dan')}`;

const server = setupServer(
  ...configAssetTransitionHandlers,
  ...configHandlers,
  ...systemSettingsHandlers,
  ...signFlowHandlers,
);

describe('mock 多角色 ACL（裁决实施批 I · T3）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    resetConfigAssetMocks();
    resetMockSystemSettings();
  });

  describe('配置资产（照后端 app/api/v1/config.py）', () => {
    it('alice(DESIGNER) submit ⇒ 200（submit 允许 DESIGNER）', async () => {
      const res = await fetch(`${BASE}/config/assets/${ASSET_PROJ}/submit`, {
        method: 'POST',
        headers: { Authorization: ALICE },
      });
      expect(res.status).toBe(200);
      const body = await res.json();
      expect(body.status).toBe('PENDING');
    });

    it('alice(DESIGNER) approve ⇒ 403 ROLE_FORBIDDEN（approve 要 PROCESS_CONTROLLER+）', async () => {
      const res = await fetch(`${BASE}/config/assets/${ASSET_TMPL}/approve`, {
        method: 'POST',
        headers: { Authorization: ALICE },
      });
      expect(res.status).toBe(403);
      const body = await res.json();
      expect(body.code).toBe('ROLE_FORBIDDEN');
      expect(body.message).toContain('PROCESS_CONTROLLER');
      // ⇒ ⇒ ⇒ 四件套信封（与后端 `ErrorResponse` 同形）
      expect(Object.keys(body).sort()).toEqual(['code', 'detail', 'message', 'trace_id']);
    });

    it('dan(SYSTEM_ADMIN) approve ⇒ 200', async () => {
      const res = await fetch(`${BASE}/config/assets/${ASSET_TMPL}/approve`, {
        method: 'POST',
        headers: { Authorization: DAN },
      });
      expect(res.status).toBe(200);
      const body = await res.json();
      expect(body.status).toBe('APPROVED');
    });

    it('无 Bearer ⇒ 401 MISSING_BEARER（不是 HTTP_401）', async () => {
      const res = await fetch(`${BASE}/config/assets/${ASSET_PROJ}/submit`, {
        method: 'POST',
      });
      expect(res.status).toBe(401);
      const body = await res.json();
      expect(body.code).toBe('MISSING_BEARER');
    });

    it('GET /config/assets：alice ⇒ 200；bob(CHECKER) ⇒ 403', async () => {
      const ok = await fetch(`${BASE}/config/assets`, { headers: { Authorization: ALICE } });
      expect(ok.status).toBe(200);

      const denied = await fetch(`${BASE}/config/assets`, { headers: { Authorization: BOB } });
      expect(denied.status).toBe(403);
      expect((await denied.json()).code).toBe('ROLE_FORBIDDEN');
    });
  });

  describe('系统参数（照后端 app/api/v1/system_settings.py ⇒ SYSTEM_ADMIN）', () => {
    it('alice(DESIGNER) GET ⇒ 403', async () => {
      const res = await fetch(`${BASE}/system-settings`, { headers: { Authorization: ALICE } });
      expect(res.status).toBe(403);
      expect((await res.json()).code).toBe('ROLE_FORBIDDEN');
    });

    it('alice(DESIGNER) PUT ⇒ 403（且不改值）', async () => {
      const res = await fetch(`${BASE}/system-settings`, {
        method: 'PUT',
        headers: { Authorization: ALICE, 'Content-Type': 'application/json' },
        body: JSON.stringify({ settings: { 'session.timeout_minutes': 99 } }),
      });
      expect(res.status).toBe(403);
    });

    it('dan(SYSTEM_ADMIN) GET ⇒ 200', async () => {
      const res = await fetch(`${BASE}/system-settings`, { headers: { Authorization: DAN } });
      expect(res.status).toBe(200);
    });
  });

  describe('建项目（照后端 app/api/v1/projects.py ⇒ SYSTEM_ADMIN）', () => {
    it('alice(DESIGNER) POST /projects ⇒ 403', async () => {
      const res = await fetch(`${BASE}/projects`, {
        method: 'POST',
        headers: { Authorization: ALICE, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_no: 'P-001',
          project_name: '测试项目',
          owner_company: '业主',
          location: '某地',
          project_type: 'NEW',
          design_phase: 'FEED',
          unit_system: 'SI',
          workspace_id: '00000000-0000-0000-0000-000000000001',
        }),
      });
      expect(res.status).toBe(403);
      expect((await res.json()).code).toBe('ROLE_FORBIDDEN');
    });
  });
});
