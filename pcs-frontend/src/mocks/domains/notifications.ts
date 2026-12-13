/**
 * MSW mock —— **通知中心 / 我的待办**（dev-only）。
 *
 * ⚠️ 两个端点都**取契约形状**（`{items, unread_count}` / `{items, total}`）——
 *   此前返前端自造数组 ⇒ 把漂移藏住（TODO-065）。
 */
import { http, HttpResponse } from "msw";

import { buildNotificationList, buildTodoList, isAuthed } from "../fixtures";

export const notificationHandlers = [
  // === 通知中心（P9A 收口：改回**契约形状**）===
  // ⚠️ 原先这里返回 `seedNotifications`（**前端自造的数组**）⇒ 把
  // 「真实端点返回 `{items, unread_count}`」这个漂移**藏住了** ⇒
  // 生产构建（MSW 被 tree-shake 移除）下 `MainLayout` 整个壳崩
  // （TODO-065）。⇒ mock 必须与真端点**同形**。
  http.get("/api/v1/notifications", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(buildNotificationList());
  }),

  // === 我的待办（P9A 收口 · SPEC §6.22 · 实时计算，不落库）===
  http.get("/api/v1/todos", ({ request }) => {
    if (!isAuthed(request)) return HttpResponse.json({ code: "MISSING_BEARER" }, { status: 401 });
    return HttpResponse.json(buildTodoList());
  }),
];
