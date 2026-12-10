"""批 S2m —— **`report/styles` 族**（3 条）的 record-scoped 规格。

## 这批为什么存在

批 S2m（TODO-128 收尾）干了两件事，各让一批端点**从 `role_only` 变成 `authz`**：

① **审计工具修好「类方法里的守卫」盲区**（`StyleService._authorize`
   ⇒ ⇒ ⇒ `check_user_project_access`）⇒ ⇒ ⇒ `revise` / `activate` 露出来；
② **收紧 `report/styles` 的读面**（原先「登录即可读别人的项目样式」= IDOR）
   ⇒ ⇒ ⇒ `GET /styles/{style_id}` 改调 `check_project_access_or_404`
   ⇒ ⇒ ⇒ 它也变成 `authz`。

⇒ ⇒ ⇒ 这三条**此前一条断言都没有**（记录型守卫的端点不在 S1 矩阵里）
⇒ ⇒ ⇒ 本文件补上。

## ⚠️ 为什么种子是 `ReportStyleRow`

守卫判据在**记录的 `project_id`** 上 ⇒ ⇒ ⇒ 必须有一条**真的存在**的样式行
⇒ ⇒ ⇒ 否则「无权 ⇒ 404」与「记录不存在 ⇒ 404」分不开 ⇒ ⇒ ⇒ 断言恒真。

## ⚠️ 为什么 `workspace=False`

`ReportStyleRow` **没有** `workspace_id` 列 ⇒ ⇒ ⇒ 框架不能注入它
⇒ ⇒ ⇒ 传了会 `TypeError`。

## ⚠️ 三个 404 的**码**各不相同（别抄错）

| 端点 | 守卫抛的形状 | 码 |
|---|---|---|
| `GET /styles/{id}` | `PcsError(code=…)`（守卫照抄端点的文案 ⇒ 逐字同形）| `REPORT_STYLE_NOT_FOUND` |
| `POST /styles/{id}/revise` | `StylePermissionError` ⇒ `PcsError` | `REPORT_STYLE_PERMISSION` |
| `POST /styles/{id}/activate` | 同上 | `REPORT_STYLE_PERMISSION` |

⚠️ 前者的「无权」与「不存在」**码也一样**（这是**设计**：要逐字同形）
⇒ ⇒ ⇒ 断码断不出「是不是守卫抛的」⇒ ⇒ ⇒ 靠「记录真的存在」来保证断言有牙。
"""

from __future__ import annotations

from typing import Any

from tests.guard_matrix_spec import S2Spec

__all__ = ["S2M_SPECS"]


def _style_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`report/styles` 族**（3 条）。"""
    from app.models.report import ReportStyleRow

    common: dict[str, Any] = {
        "model": ReportStyleRow,
        "pk_attr": "style_id",
        # ⚠️ `ReportStyleRow` 没有 `workspace_id` 列 ⇒ 不能让框架注入它。
        "workspace": False,
        "fields": {
            "report_type": "S2M",
            "style_json": {"page_size": "A4", "font_size_body": 10},
            "version": "0.1.0",
            "status": "ACTIVE",
        },
        "positive_status": 200,
    }
    return [
        S2Spec(
            method="GET",
            path="/report/styles/{style_id}",
            param="style_id",
            guard_code="REPORT_STYLE_NOT_FOUND",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/report/styles/{style_id}/revise",
            param="style_id",
            body={"style": {"font_size_body": 12}},
            guard_code="REPORT_STYLE_PERMISSION",
            **common,
        ),
        S2Spec(
            method="POST",
            path="/report/styles/{style_id}/activate",
            param="style_id",
            guard_code="REPORT_STYLE_PERMISSION",
            **common,
        ),
    ]


#: 批 S2m 的 **3** 条规格。
S2M_SPECS: list[S2Spec] = _style_specs()
