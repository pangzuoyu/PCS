"""通知写侧包（ADR-0049 §①）。

模块边界：
- `channel.py`  —— `NotificationChannel` 协议 + `DeliveryResult`
- `in_app.py`   —— 本版唯一的通道实现，只写 `notifications` 表
- `notify.py`   —— 包外接线：写完通知后另行通知 broadcaster

⚠️ **DTO 与 `detail_json` 的 schema 不在本包**（批 A3-2 · T2-a）⇒ ⇒ ⇒
它们是**纯数据** ⇒ ⇒ ⇒ 住在 `app/schemas/notification.py`
（`NotificationDetail` · `NotificationPayload`）⇒ ⇒ ⇒ 本包**向下**引 `schemas`，
而不是反过来（原先 `schemas` 引 `services` ⇒ ⇒ ⇒ 分层方向反了）。

⚠️ **本包不 import 推送相关模块**（broadcaster / redis / websocket）。
ADR §①：通道不应该知道 WebSocket 存在 —— 一个「邮件通道」里出现
WebSocket 调用是荒谬的。推送接线在包外（见 `notify.py`）。
"""
