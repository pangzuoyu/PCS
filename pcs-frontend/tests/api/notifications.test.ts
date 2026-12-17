/**
 * 通知 `kind` 的**呈现映射**（ADR-0055 · `TODO-305` · 裁决实施批 J · T3）。
 *
 * ## 为什么要有这条测试
 *
 * 后端加了第 5 个 `NotificationKind` 成员 `EQUIPMENT_NEED_RECALC`
 * （ADR-0025 的「+ 告警」从日志级升格为站内信）⇒ ⇒ ⇒ 前端若没跟上，
 * 铃铛里那条通知会**显示原始英文 kind**（`NOTIFICATION_KIND_LABEL[n.kind] ?? n.kind`）
 * ⇒ ⇒ ⇒ 用户看到一串机器串 ⇒ 而标签缺失**不会**报任何错（只是难看）。
 *
 * ⇒ ⇒ ⇒ 这条测试钉住「后端 kind 词表 = 前端标签/配色词表」
 * ⇒ ⇒ ⇒ 词表漂了 ⇒ **红**。
 */
import { describe, it, expect } from 'vitest';

import {
  NOTIFICATION_KIND_LABEL,
  NOTIFICATION_KIND_COLOR,
} from '../../src/api/notifications';

/** 后端 `app/core/enums.py::NotificationKind` 的**全集**（ADR-0049 + ADR-0055）。 */
const BACKEND_KINDS = [
  'SIGN_COMPLETED',
  'STEP_RETURNED',
  'PROXY_RECORDED',
  'CHANGE_NOTICE_APPROVED',
  'EQUIPMENT_NEED_RECALC',
] as const;

describe('通知 kind 呈现映射', () => {
  it('后端每个 kind 都有标签', () => {
    for (const kind of BACKEND_KINDS) {
      expect(NOTIFICATION_KIND_LABEL[kind]).toBeTruthy();
    }
  });

  it('后端每个 kind 都有配色', () => {
    for (const kind of BACKEND_KINDS) {
      expect(NOTIFICATION_KIND_COLOR[kind]).toBeTruthy();
    }
  });

  it('标签词表与配色词表的 key 完全一致（不多不少）', () => {
    expect(Object.keys(NOTIFICATION_KIND_COLOR).sort()).toEqual(
      Object.keys(NOTIFICATION_KIND_LABEL).sort(),
    );
  });

  it('新 kind 的文案是中文（不是原始 kind 串）', () => {
    expect(NOTIFICATION_KIND_LABEL.EQUIPMENT_NEED_RECALC).toBe('设备数据需重算');
  });
});
