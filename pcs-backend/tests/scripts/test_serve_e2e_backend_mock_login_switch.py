"""真后端通道的 **mock 登录开关必须可由环境变量覆盖**（`TODO-290` 的「通道开关」那一半）。

## 为什么要有这个测试

⚠️ `TODO-290` 的正文是「前端 `LoginPage` **只有 mock 登录表单** ⇒ 真实 LDAP 登录
**无前端入口**」⇒ 人裁（2026-12-19）把本条拆成两半：

- **本条**（通道开关）—— 让真后端通道**能关掉 mock 登录** ⇒ ⇒ ⇒ LDAP 那条路
  才**可被演练**（否则连关都关不掉 ⇒ LDAP 通道**无法验证**）。
- **不在本条**（LDAP 表单）—— 前端登录表单的改造 ⇒ 另立条目。

⇒ ⇒ 现状是 `scripts/serve_e2e_backend.sh` 里**硬编码** `PCS_ENABLE_MOCK_LOGIN=true`
⇒ ⇒ ⇒ **改一个环境变量是关不掉的** ⇒ ⇒ ⇒ 通道开关**形同虚设**。

⇒ ⇒ 而 `app/api/v1/mock_auth.py` 的双闸是「非生产 **且** 显式
`PCS_ENABLE_MOCK_LOGIN=true`」⇒ ⇒ ⇒ 所以「默认开着 · 可覆盖」必须表达成
**`${PCS_ENABLE_MOCK_LOGIN:-true}`** ⇒ ⇒ ⇒ 既保住车道的既有行为（默认开），
又给出关闭的**唯一入口**（环境变量）。

⚠️ **断可执行部分**（`lane_script_body` ⇒ 一处真相源）⇒ ⇒ 断「脚本有没有做
这件事」必须断那里 ⇒ ⇒ 注释里写「可覆盖」不算数。
"""
from __future__ import annotations

from pathlib import Path

from tests.scripts.lane_script_body import lane_script_body

#: 后端目录（`tests/scripts/` → `tests/` → `pcs-backend/`）。
BACKEND = Path(__file__).resolve().parents[2]
SERVE_SCRIPT = BACKEND / "scripts" / "serve_e2e_backend.sh"


def test_mock_login_switch_is_not_hardcoded() -> None:
    """⚠️ **不许硬编码** ⇒ ⇒ 硬编码 ⇒ 环境变量**改不动** ⇒ 通道开关形同虚设。"""
    body = lane_script_body(SERVE_SCRIPT)
    assert "export PCS_ENABLE_MOCK_LOGIN=true" not in body, (
        "mock 登录开关是硬编码的 ⇒ 外部改不动 ⇒ LDAP 通道**无法演练**"
        "⇒ 必须是 `${PCS_ENABLE_MOCK_LOGIN:-true}`"
    )


def test_mock_login_switch_is_env_overridable() -> None:
    """⚠️ **可覆盖** ⇒ ⇒ 默认仍是开（保住车道既有行为）⇒ ⇒ 但外部能关。"""
    body = lane_script_body(SERVE_SCRIPT)
    assert 'export PCS_ENABLE_MOCK_LOGIN="${PCS_ENABLE_MOCK_LOGIN:-true}"' in body, (
        "mock 登录开关没有做成「默认开 · 可覆盖」⇒ "
        "外部关不掉 ⇒ LDAP 通道无法演练"
    )
