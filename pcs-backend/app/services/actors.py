"""`Actor` —— **最小 actor 包装**（从 `app/api/v1/config.py` 下沉 · TODO-286 + TODO-318 L1）。

## 为什么住在 `services`

`Actor` 要同时满足两处 duck-typing 契约：

- `ConfigStateMachine` 读 `.user_id`；
- ACL 检查读 `.roles`（`require_roles`）⇒ ⇒ ⇒ **api 层**要它。

而 `services` 层的 `ProjectTemplateGovernance.transition(..., actor)` 要标**真类型**
⇒ ⇒ ⇒ 真类型住在 **api** ⇒ ⇒ ⇒ `services → api` ⇒ ⇒ ⇒ **层图倒挂**
（七层守卫 `tests/architecture/test_imports.py` 会红）⇒ ⇒ ⇒
⇒ ⇒ ⇒ **下沉到 `services`** ⇒ ⇒ ⇒ `api → services` **合法**。

⚠️ **`app/api/v1/config.py` 里保留的是**别名**（`from app.services.actors import Actor as _Actor`）
⇒ ⇒ ⇒ **59 个** `from app.api.v1.config import _Actor` 的 api 模块**零改动**
⇒ ⇒ ⇒ 「一个类、两个名字」⇒ 不是「两份类」（回归由 `tests/services/test_actors.py` 钉住）。

## 为什么是 `frozen`

它是**只读的身份载体**（谁 · 什么角色）⇒ ⇒ ⇒ 不该被就地改
⇒ ⇒ ⇒ `frozen=True` ⇒ ⇒ ⇒ 改了就报错（而不是静默漂移）。
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Actor:
    """最小 actor 包装 — 同时满足 ConfigStateMachine (.user_id) 与
    ACL 检查 (.roles) 的 duck-typing 契约。"""

    user_id: UUID
    username: str
    role: str

    @property
    def roles(self) -> list[str]:
        return [self.role]


__all__ = ["Actor"]
