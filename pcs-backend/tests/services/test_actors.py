"""`Actor` 下沉到 `app/services/actors.py`（TODO-286 + TODO-318 L1/L2）。

## 为什么有这条测试

`app/api/v1/config.py::_Actor` 住在 **api 层** ⇒ `services` 想给
`ProjectTemplateGovernance.transition(..., actor)` 标**真类型**就只能
「**services 引 api**」⇒ ⇒ ⇒ **层图倒挂**（七层守卫会红）⇒ ⇒ ⇒
所以 `_Actor` 必须**下沉到 `services`** ⇒ ⇒ ⇒ **`api → services` 合法**。

⚠️ **`config.py` 里保留的是**别名**（`Actor as _Actor`）⇒ ⇒ ⇒
**59 个** `from app.api.v1.config import _Actor` 的 api 模块**零改动**
⇒ ⇒ ⇒ 这条测试就是钉住「别名」这件事的（钉住「同一个类」不是「两份类」）。
"""

from __future__ import annotations

import importlib
import inspect
import uuid
from typing import Annotated, get_origin

import pytest

from app.services.actors import Actor


# ---------------------------------------------------------------------------
# Actor 自身
# ---------------------------------------------------------------------------


def test_actor_roles_is_single_role_list():
    """ACL 检查读 `.roles` ⇒ 单角色 ⇒ 恰好一个元素的列表。"""
    actor = Actor(user_id=uuid.uuid4(), username="alice", role="DESIGNER")
    assert actor.roles == ["DESIGNER"]


def test_actor_carries_user_id_username_role():
    """`ConfigStateMachine` 读 `.user_id` ⇒ 三个字段都在。"""
    uid = uuid.uuid4()
    actor = Actor(user_id=uid, username="bob", role="SYSTEM_ADMIN")
    assert actor.user_id == uid
    assert actor.username == "bob"
    assert actor.role == "SYSTEM_ADMIN"


def test_config_actor_is_the_services_actor():
    """`app.api.v1.config._Actor` 必须是**别名**（`is`）⇒ 不是两份类。"""
    from app.api.v1.config import _Actor

    assert _Actor is Actor


# ---------------------------------------------------------------------------
# TODO-318 L1 · service 层用真类型（不是 `Any`）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("owner", "method"),
    [
        ("ProjectTemplateService", "apply_to_project"),
        ("ProjectTemplateService", "_fork_pipe_code_config"),
        ("ProjectTemplateGovernance", "transition"),
    ],
)
def test_template_service_actor_param_is_not_any(owner: str, method: str):
    """`actor` 的注解是 `Actor`（真类型）⇒ **不是** `Any`。"""
    import app.services.project_template_service as mod

    cls = getattr(mod, owner)
    ann = inspect.get_annotations(
        cls.__dict__[method].__func__, eval_str=True
    )["actor"]
    assert ann is Actor, f"{owner}.{method} 的 actor 注解仍是 {ann!r}"


# ---------------------------------------------------------------------------
# TODO-318 L2 · 治理端点注解风格统一
# ---------------------------------------------------------------------------


def test_transition_helper_uses_annotated_dependency_style():
    """`_transition` 的 `user` 用 `Annotated[_Actor, Depends(current_actor)]`
    ⇒ ⇒ ⇒ 与同文件其余端点**同款**（不再裸形参）。"""
    from app.api.v1 import project_templates

    ann = inspect.get_annotations(
        project_templates._transition, eval_str=True
    )["user"]
    assert get_origin(ann) is Annotated, f"`_transition.user` 注解仍是 {ann!r}"


# ---------------------------------------------------------------------------
# TODO-286 · RBAC 审计模块下沉到 `services`
# ---------------------------------------------------------------------------


def test_rbac_audit_lives_in_services():
    import app.services.rbac_audit as mod

    assert callable(mod.audit_target_is_lane)
    assert callable(mod.write_rbac_audit_row)
    assert callable(mod.best_effort_user_id)
    assert callable(mod.record_rbac_denial)
    assert mod.RBAC_DENIED_LIMIT == 5
    assert mod.RBAC_DENIED_WINDOW_S == 60.0


def test_exception_handler_uses_the_services_module():
    """异常处理器用的**就是** `app.services.rbac_audit` 那个模块。"""
    from app.api.v1 import _exception_handlers

    assert (
        _exception_handlers.record_rbac_denial.__module__
        == "app.services.rbac_audit"
    )


def test_no_api_level_rbac_audit_module_remains():
    """旧的 `app/api/v1/_rbac_audit.py` **不留副本**（搬家不是复制）。"""
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.api.v1._rbac_audit")
