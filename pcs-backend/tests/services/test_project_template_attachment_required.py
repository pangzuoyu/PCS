"""`customer_approval.attachment_required=false` ⇒ **422 TEMPLATE_CONFIG_INVALID**。

## 为什么（TODO-315 · 裁决：**显式拒绝 False**）

`projects.customer_approval_attachment_required` **有写无读**（代录闸只读
`proxy_allowed` ⇒ `app/services/deliverable/proxy.py:111` 的注释就写着
「`attachment_required` **不接线**」）⇒ ⇒ ⇒ 「附件可选」是一个**说谎的开关**。

⇒ ⇒ ⇒ 裁决：**不删列**（迁移 + 契约变更）· **不接线**（新功能 = 新批次）
⇒ ⇒ ⇒ 而是**显式拒绝 `false`** ⇒ ⇒ ⇒ 那个开关只剩 `True` 一个合法值。

## 这组测试钉住的失败模式

| # | 失败模式 | 期望 |
|---|---|---|
| AT-1 | `attachment_required=false` **被静默接受** ⇒ 开关继续说谎 | **422 `TEMPLATE_CONFIG_INVALID`** |
| AT-2 | 拒绝时**丢了域码**（变成框架的 `VALIDATION_ERROR`）⇒ 前端分不出 | `code == "TEMPLATE_CONFIG_INVALID"` |
| AT-3 | 拒绝**太宽** ⇒ 把合法的配置也拒了 | `True` / 无 `customer_approval` ⇒ **通过** |
| AT-4 | 拒绝**只在某个入口**生效 ⇒ 别的入口照收 | `load` / `apply` / `create-update` **共用** `validate_config` ⇒ 一处拒 ⇒ 处处拒 |
"""

from __future__ import annotations

import pytest

from app.services.project_template_service import ProjectTemplateService

#: 一份**最小合法**的模板配置（其余段都不给 ⇒ 只验 `customer_approval`）。
_MINIMAL: dict = {
    "stream_approval": {"max_depth": 1},
}


def _config(attachment_required: bool | None) -> dict:
    cfg = dict(_MINIMAL)
    customer = {"proxy_allowed": False}
    if attachment_required is not None:
        customer["attachment_required"] = attachment_required
    cfg["customer_approval"] = customer
    return cfg


def test_attachment_required_false_is_rejected() -> None:
    """AT-1：显式 `false` ⇒ 拒。"""
    with pytest.raises(Exception) as exc:
        ProjectTemplateService.validate_config(_config(False))

    err = exc.value
    assert getattr(err, "code", None) == "TEMPLATE_CONFIG_INVALID", (
        f"域码丢了（实际 {getattr(err, 'code', None)!r}）⇒ ⇒ ⇒ "
        "前端会落到「字段缺失」而不是「配置非法」"
    )
    assert getattr(err, "status", None) == 422


def test_rejection_message_names_the_field() -> None:
    """AT-2：报错**指名字段**（人看得懂哪一段错了）。"""
    with pytest.raises(Exception) as exc:
        ProjectTemplateService.validate_config(_config(False))

    message = str(getattr(exc.value, "message", "") or exc.value)
    assert "attachment_required" in message


def test_attachment_required_true_passes() -> None:
    """AT-3a：显式 `true` ⇒ 放行（**现有行为不变**）。"""
    cfg = ProjectTemplateService.validate_config(_config(True))
    assert cfg.customer_approval is not None
    assert cfg.customer_approval.attachment_required is True


def test_absent_attachment_required_passes() -> None:
    """AT-3b：**不写**该键 ⇒ 放行（schema 默认 `True`）。"""
    cfg = ProjectTemplateService.validate_config(_config(None))
    assert cfg.customer_approval is not None
    assert cfg.customer_approval.attachment_required is True


def test_config_without_customer_approval_passes() -> None:
    """AT-3c：整段**没有** `customer_approval` ⇒ 放行（不是所有模板都要业主审批）。"""
    cfg = ProjectTemplateService.validate_config(dict(_MINIMAL))
    assert cfg.customer_approval is None


def test_validate_config_is_the_single_choke_point() -> None:
    """AT-4：三个入口**共用** `validate_config` ⇒ 一处拒 ⇒ 处处拒。

    ⚠️ 这是**静态**断言（读源码）⇒ ⇒ ⇒ 入口若绕开 `validate_config`
    ⇒ ⇒ ⇒ 这里的字符串匹配会失败 ⇒ ⇒ ⇒ 守卫不会悄悄消失。
    """
    import inspect
    from pathlib import Path

    module_file = Path(inspect.getsourcefile(ProjectTemplateService) or "")
    assert module_file.is_file()

    text = module_file.read_text(encoding="utf-8")
    # ⇒ ⇒ ⇒ 三个入口都调 `validate_config`（`load` / `apply` / `create-update`）
    assert text.count("cls.validate_config(") == 2, "load / apply 两处入口"
    assert text.count("ProjectTemplateService.validate_config(") == 1, "create-update 一处入口"
    # ⇒ ⇒ ⇒ 「拒绝 false」的那段**只在** `validate_config` 里
    assert text.count("attachment_required=false 尚未实现") == 1
