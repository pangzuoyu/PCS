/**
 * 系统参数的 seed + MSW handlers（P9B-3 · T5）。
 *
 * ⚠️ 响应体一律取**契约类型**（`components['schemas'][...]`）—— 手写自由 dict
 * 就是 bug-2040 的根源（mock 与真端点不同源 ⇒ 漂移被藏住）。
 *
 * ⚠️ **有状态**：PUT 真的改内存里的种子 ⇒ 页面上点「保存」后能看到值变了 ⇒
 * 人工验收不会误判「按钮没用」。
 *
 * ⚠️ 这组端点**已在 OpenAPI 契约里**（P9B-3 T4 交付）⇒ 形状必须与真端点一致。
 */
import { http, HttpResponse } from 'msw';

import { requireMockRole } from './auth';
import type { components } from '../types/api';

type SystemSettingOut = components['schemas']['SystemSettingOut'];
type SystemSettingBatchOut = components['schemas']['SystemSettingBatchOut'];
type SystemSettingBatchIn = components['schemas']['SystemSettingBatchIn'];

/** 默认 7 键的**定义**（与后端 `DEFAULT_SETTINGS` 同清单）。 */
const DEFAULT_SEED: Omit<SystemSettingOut, 'updated_at'>[] = [
  { setting_key: 'session.timeout_minutes', setting_value_json: 30, description: '会话超时（分钟）' },
  { setting_key: 'notification.retention_days', setting_value_json: 30, description: '已读通知保留天数' },
  { setting_key: 'edit_lock.ttl_minutes', setting_value_json: 30, description: '编辑锁有效期（分钟）' },
  { setting_key: 'edit_lock.renew_enabled', setting_value_json: true, description: '编辑锁自动续期' },
  { setting_key: 'record.self_check_allowed', setting_value_json: false, description: '是否允许设计兼任校核' },
  { setting_key: 'equip_list.auto_sync_enabled', setting_value_json: true, description: 'CHECKED 触发设备表同步' },
  { setting_key: 'stream.batch_submit_limit', setting_value_json: 100, description: '物流批量提交上限（P9B-3b 用）' },
];

const SEED_UPDATED_AT = '2026-11-03T01:00:00Z';

/** 内存态（**有状态** ⇒ dev 里点「保存」能看到值变了）。 */
export const seedSystemSettings: SystemSettingOut[] = DEFAULT_SEED.map((row) => ({
  ...row,
  updated_at: SEED_UPDATED_AT,
}));

/**
 * 系统参数的**允许角色**（照后端 `app/api/v1/system_settings.py` 的 `_ADMIN_ROLES`
 * ⇒ `SYSTEM_ADMIN`）。
 *
 * ⚠️ **角色不够 ⇒ 403**（不是 200「照办」）—— 否则 dev 里 DESIGNER 也能改全局参数。
 */
const ADMIN_ONLY = ['SYSTEM_ADMIN'] as const;

/** 把 mock 状态复位（测试与 HMR 用）。 */
export function resetMockSystemSettings(): void {
  seedSystemSettings.splice(
    0,
    seedSystemSettings.length,
    ...DEFAULT_SEED.map((row) => ({ ...row, updated_at: SEED_UPDATED_AT })),
  );
}

export const systemSettingsHandlers = [
  http.get('/api/v1/system-settings', ({ request }) => {
    const denied = requireMockRole(request, ADMIN_ONLY);
    if (denied) return denied;
    return HttpResponse.json(seedSystemSettings);
  }),

  http.put('/api/v1/system-settings', async ({ request }) => {
    const denied = requireMockRole(request, ADMIN_ONLY);
    if (denied) return denied;
    const body = (await request.json()) as SystemSettingBatchIn;
    const settings = body.settings ?? {};
    // ⚠️ **先校验全部键，再统一写** —— 照抄后端语义（原子）：
    //    缺任何一个键 ⇒ 404 且**一个键都不改**。
    //    ⚠️ 之前这里是「边遍历边写」⇒ 缺键时**前面的键已经改了** ⇒
    //    dev 里演示的是**半改状态**（而真后端绝不会这样）⇒ 与本批头号硬约束
    //    （一次 PUT / 全改或全不改）相反。
    const missing = Object.keys(settings).filter(
      (key) => !seedSystemSettings.some((s) => s.setting_key === key),
    );
    if (missing.length > 0) {
      return HttpResponse.json(
        {
          code: 'SYSTEM_SETTING_NOT_FOUND',
          message: `系统参数不存在：${missing.join(', ')}`,
          detail: { missing },
          trace_id: 'mock',
        },
        { status: 404 },
      );
    }
    const updated: SystemSettingOut[] = [];
    for (const [key, value] of Object.entries(settings)) {
      const row = seedSystemSettings.find((s) => s.setting_key === key);
      if (!row) continue; // 上面的 missing 校验已保证存在（类型守卫）
      row.setting_value_json = value;
      row.updated_at = new Date().toISOString();
      updated.push(row);
    }
    const out: SystemSettingBatchOut = { updated };
    return HttpResponse.json(out);
  }),
];
