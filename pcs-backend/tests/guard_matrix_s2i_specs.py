"""批 S2i —— **TODO-275**：`locks` ×3 的 record-scoped 规格。

## 这批为什么存在

TODO-129 后半逐条判定时，`locks` ×3 被判成**真缺口**：
`acquire` / `renew` / `release` **只判角色** + 查**内存里的能力表**
⇒ ⇒ ⇒ **从不查记录属于哪个项目** ⇒ ⇒ ⇒ 能锁**别人项目**的记录。

⇒ ⇒ ⇒ **用户裁决（2026-12-10 · 甲）**：加守卫（查 DB 判归属）
⇒ ⇒ ⇒ 连带 **ADR-0048 §① 修订**（"锁判定不查库" 作废）。

⇒ ⇒ ⇒ 这三条从 `role_only` 变成 `authz` ⇒ ⇒ ⇒ **新露出的** record-scoped
⇒ ⇒ ⇒ 此前**一条断言都没有** ⇒ ⇒ ⇒ 本文件补上。

## ⚠️ 种子为什么是 `PsychroResult`

`{record_type}` 是**词表**（`TABLE_CAPABILITIES` 的键）⇒ ⇒ ⇒ 端点会先
`_require_editable_record_type` ⇒ ⇒ ⇒ 未登记 ⇒ **404**（不是守卫的 404）
⇒ ⇒ ⇒ 断言会失真 ⇒ ⇒ ⇒ 必须登记在案的键。

选 `psychro_result` ⇒ ⇒ ⇒ 它的必填列最少（`calc_type` / `tag_number` /
`created_at` + 框架自动注入的 `project_id` / `workspace_id`）。

## ⚠️ `{record_type}` 用 `fixed_params` 而不是 `param`

路径里有两个占位符：`{record_type}`（**固定**值）与 `{record_id}`（种子）
⇒ ⇒ ⇒ 框架的 `build_url` 只替换 `{param}` ⇒ ⇒ ⇒ 另一个必须走
`fixed_params` ⇒ ⇒ ⇒ 否则 URL 里会留下花括号 ⇒ ⇒ ⇒ FastAPI **422**
⇒ ⇒ ⇒ 断言看着「绿」其实没打到守卫。

## ⚠️ 正向对照不指定 `positive_status`

Redis 不可用时端点**降级放行**（200 + `degraded=true`）
⇒ ⇒ ⇒ Redis 可用时是 200（取到锁）/ 409（别人持有）
⇒ ⇒ ⇒ 两种环境下状态码不同 ⇒ ⇒ ⇒ 只断「**不是守卫的 404**」。
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tests.guard_matrix_spec import S2Spec

__all__ = ["S2I_SPECS"]


def _locks_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`locks` 族**（3 条）。"""
    from app.models.calc import PsychroResult

    common: dict[str, Any] = {
        "model": PsychroResult,
        "pk_attr": "psychro_id",
        "fields": {
            "calc_type": "S2I",
            "tag_number": "S2I-T-001",
            "created_at": datetime.now(UTC),
        },
        # ⚠️ 守卫抛的 404 是 `HTTPException(404, "… not found: …")`
        # ⇒ ⇒ ⇒ 与「记录不存在」的 404 **逐字同形** ⇒ ⇒ ⇒ 码分不出
        # ⇒ ⇒ ⇒ 只能断状态码（与 `equip_list` 族同款取舍）。
        "guard_code": "HTTP_404",
        # ⚠️ `{record_type}` 是**固定**占位符 ⇒ 必须给 `fixed_params`。
        "fixed_params": {"record_type": "psychro_result"},
    }
    return [
        S2Spec(
            method="POST",
            path="/locks/{record_type}/{record_id}/acquire",
            param="record_id",
            positive_status=None,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/locks/{record_type}/{record_id}/renew",
            param="record_id",
            positive_status=None,
            **common,
        ),
        S2Spec(
            method="POST",
            path="/locks/{record_type}/{record_id}/release",
            param="record_id",
            positive_status=None,
            **common,
        ),
    ]


#: 批 S2i 的 **3** 条规格。
S2I_SPECS: list[S2Spec] = _locks_specs()
