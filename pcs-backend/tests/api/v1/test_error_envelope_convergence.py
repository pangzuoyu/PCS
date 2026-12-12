"""错误信封收敛（批 L · TODO-262）的棘轮。

## 为什么有这些测试

批 K 修掉了 `app/api/v1/streams.py` 那一份 `_to_http` 的消息丢失，但**其余 15 份**
副本原样留着 ⇒ 实测 `app/api/v1/` 下共 **16 份** `_to_http`，其中 **10 份**写成多行
`err.code, message=str(err)` 形式 ⇒ **全部丢消息**（bug-2308）。

根因不是「某个副本写错了」，而是：

- **core 风格** `PcsError(code=..., message=...)` **不传位置参数**
  ⇒ ⇒ ⇒ `Exception.args` 是空的 ⇒ ⇒ ⇒ 默认 `str(err)` = **""**
  ⇒ ⇒ ⇒ `message=str(err)` 把消息**抹成空串**；
- 于是「消息」的正确取法**只存在于 `.message` 属性**里 ⇒ 每个副本都得自己记得读它
  ⇒ ⇒ ⇒ 复制粘贴 ⇒ 迟早又漏一个。

⇒ 本批的处置 = **两层**：

1. **止血**（`app/core/errors.py::PcsError.__str__`）⇒ `str(err)` 回落 `self.message`
   ⇒ ⇒ ⇒ 任何遗留的 `message=str(err)` 写法**也不再丢消息**；
2. **收敛**（`app/api/v1/_errors.py::to_http_error`）⇒ 16 份副本变成 **1 份实现**
   ⇒ ⇒ ⇒ 16 个路由 `import to_http_error as _to_http`（`cost_est` 保留自己的
   **默认码**，但转换逻辑共用）⇒ ⇒ ⇒ 一处改 ⇒ 全网生效。

## 本文件锁住的性质

- `PcsError.__str__` 对**两种风格**都返回**权威消息**（不是空串）；
- **16 个路由**各自的 `_to_http` 对 core 风格 `PcsError` **必须保留消息**；
- **静态**：`app/api/v1/` 下**不许**再出现第二份 `_to_http` 实现
  （`cost_est.py` 的薄包装除外 —— 它必须**转发**给 `to_http_error`）；
- **端到端**：core 风格 `PcsError` 经过全局 handler 后，响应体的 `message`
  **非空**（闸拦住了，得告诉用户为什么拦）。
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1._errors import to_http_error
from app.api.v1._exception_handlers import install_exception_handlers
from app.core.errors import PcsError

#: 批 K 时 `app/api/v1/` 下的 `_to_http` 副本**全部**在这里（实测 16 份）。
#:
#: ⚠️ 这份名单是**棘轮的输入** ⇒ 若将来又新增路由模块，**必须**把它加进来
#: ⇒ 否则新模块会**绕过**「16 份副本全部收敛」这条性质（新增的模块没有断言）。
ROUTE_MODULES: tuple[str, ...] = (
    "cool_tower",
    "cost_est",
    "filtration",
    "flare",
    "flash",
    "heat",
    "open_channel",
    "pipe",
    "pipe_net",
    "psv",
    "psv_standard_profiles",
    "psychro",
    "pump",
    "sep_equip",
    "streams",
    "vessel",
)

_API_V1_DIR = Path(__file__).resolve().parents[3] / "app" / "api" / "v1"


# ---------------------------------------------------------------------------
# ① PcsError.__str__ ⇒ 权威消息（止血层）
# ---------------------------------------------------------------------------


def test_core_style_str_returns_message() -> None:
    """core 风格 `PcsError(code=..., message=...)` ⇒ `str(err)` 必须是消息。

    ⚠️ 这是 bug-2308 的**根因位**：`Exception.args` 为空 ⇒ 默认 `str()` = ""。
    ⇒ 任何 `message=str(err)` 的写法都会把消息抹掉 ⇒ 用户只拿到空信封。
    """
    assert str(PcsError(code="SIM_IMPORT_BLOCKED", message="相态 L 非法")) == "相态 L 非法"


def test_service_style_str_returns_message() -> None:
    """service 风格 `PcsError("消息", ...)` ⇒ `str(err)` **逐字不变**。

    ⚠️ `__str__` 重写**不得**破坏既有行为（老代码到处 `str(err)`）。
    """
    assert str(PcsError("消息")) == "消息"


def test_core_style_positional_args_str_returns_message() -> None:
    """core 风格**位置参数**写法 `PcsError("X", "消息", 404)` ⇒ 同样返回消息。

    ⚠️ core 风格有**两种**写法（位置参数 / 全关键字）⇒ 只测一种 ⇒ 另一种漏。
    """
    assert str(PcsError("X", "消息", 404)) == "消息"


# ---------------------------------------------------------------------------
# ② 16 个路由的 `_to_http` 必须保留消息（收敛层 · 参数化）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("module_name", ROUTE_MODULES)
def test_route_to_http_preserves_core_style_message(module_name: str) -> None:
    """每个路由的 `_to_http` 对 core 风格 `PcsError` **必须**保留消息。

    ⚠️ 这条**直接复现 bug-2308 的现场**（core 风格 ⇒ `args` 为空 ⇒ 消息被抹）
    ⇒ ⇒ ⇒ 任何一份副本回退成 `message=str(err)` ⇒ 本例红。
    """
    module = importlib.import_module(f"app.api.v1.{module_name}")
    to_http = module._to_http

    err = PcsError(code="SIM_IMPORT_BLOCKED", message="相态 L 非法")
    out = to_http(err)

    assert out.code == "SIM_IMPORT_BLOCKED"
    assert out.message == "相态 L 非法", f"{module_name} 丢了错误消息"
    assert out.status == 400  # core 风格缺省 status = 400


@pytest.mark.parametrize("module_name", ROUTE_MODULES)
def test_route_to_http_keeps_service_style_status(module_name: str) -> None:
    """service 风格 `PcsError` ⇒ status 取它自己声明的（**不被**兜底值覆盖）。

    ⚠️ 收敛时最容易犯的错：把 `status` 写死成 422 ⇒ 404/409 变 422 ⇒
    ⇒ ⇒ 客户端「不存在」与「无权」不再同形 ⇒ 枚举向量破防。
    """
    module = importlib.import_module(f"app.api.v1.{module_name}")
    to_http = module._to_http

    err = PcsError("没有这条物流", code="STREAM_NOT_FOUND", status=404)
    out = to_http(err)

    assert out.status == 404
    assert out.message == "没有这条物流"


# ---------------------------------------------------------------------------
# ②' 共享实现本身的取值口径（**不是** `PcsError` 分支）
# ---------------------------------------------------------------------------


def test_shared_helper_prefers_message_attribute_of_plain_exception() -> None:
    """非 `PcsError` 但**带** `.message` 的异常 ⇒ 消息取 `.message`（不是 `str(err)`）。

    ⚠️ 共享实现对 `PcsError` 是**短路**（原样返回）⇒ ⇒ ⇒ 这条分支的取值逻辑
    ⇒ ⇒ ⇒ **只能**靠非 `PcsError` 的异常来验 ⇒ 否则「`message = str(err)`」
    这行改回去也**没人发现**（短路把它绕过去了）。
    """

    class _Custom(Exception):
        code = "CUSTOM_CODE"
        status = 409
        message = "自定义消息"

    out = to_http_error(_Custom())
    assert out.message == "自定义消息"
    assert out.code == "CUSTOM_CODE"
    assert out.status == 409


def test_shared_helper_falls_back_to_str_for_plain_exception() -> None:
    """普通异常 ⇒ 消息回落 `str(err)`，码/状态用兜底值。"""

    out = to_http_error(ValueError("坏值"))
    assert out.message == "坏值"
    assert out.code == "PCS_ERROR"
    assert out.status == 422


def test_cost_est_wrapper_keeps_its_own_default_code() -> None:
    """`cost_est` 的默认码是**它自己的** ⇒ 收敛不能把别的模块的默认码套上去。"""

    module = importlib.import_module("app.api.v1.cost_est")
    out = module._to_http(ValueError("坏值"))
    assert out.code == "COST_EST_PERSIST_INPUT_ERROR"
    assert out.status == 422


# ---------------------------------------------------------------------------
# ③ 静态棘轮：`_to_http` 实现只允许有一份
# ---------------------------------------------------------------------------


def test_only_one_local_to_http_definition_remains() -> None:
    """`app/api/v1/` 下**只允许** `cost_est.py` 保留本地 `_to_http` 定义。

    ⚠️ `cost_est.py` 的那份是**薄包装**（本模块特有的默认码）⇒ 它的**实现**
    仍然共用 `to_http_error` ⇒ 由下一条测试锁住。
    """
    local_defs: dict[str, int] = {}
    for path in sorted(_API_V1_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "_to_http":
                local_defs[path.name] = node.lineno

    assert set(local_defs) == {"cost_est.py"}, (
        f"又出现了本地 `_to_http` 副本：{local_defs} ⇒ 应收敛到 app/api/v1/_errors.py"
    )


def test_cost_est_local_wrapper_delegates_to_shared_helper() -> None:
    """`cost_est.py` 的本地 `_to_http` 必须**转发**给共享实现。

    ⚠️ 若它哪天自己长出一份转换逻辑 ⇒ 「一处改 ⇒ 全网生效」就破了。
    """
    source = (_API_V1_DIR / "cost_est.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_to_http"
    )
    called = {
        node.func.id
        for node in ast.walk(fn)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "to_http_error" in called, "cost_est 的 `_to_http` 没有转发给 to_http_error"


def test_every_route_module_uses_shared_helper() -> None:
    """16 个路由模块**全部**引用了 `to_http_error`（静态）。

    ⚠️ 上一条只保证「没有第二份实现」；这一条保证「**都用了**那份实现」
    ⇒ ⇒ ⇒ 免得某个模块把自己的 `_to_http` 删了却没接上（⇒ `NameError`）。
    """
    missing: list[str] = []
    for name in ROUTE_MODULES:
        source = (_API_V1_DIR / f"{name}.py").read_text(encoding="utf-8")
        if "to_http_error" not in source:
            missing.append(name)
    assert not missing, f"这些路由模块没接上共享错误转换：{missing}"


# ---------------------------------------------------------------------------
# ④ 端到端：core 风格错误 ⇒ 响应体消息非空
# ---------------------------------------------------------------------------


def test_core_style_pcserror_reaches_client_with_non_empty_message() -> None:
    """core 风格 `PcsError` ⇒ 客户端拿到的 `message` **非空**。

    ⚠️ 这是 bug-2308 的**用户可见形状**：「闸拦住了，却不告诉用户为什么拦」。
    ⇒ 本例走**真实的全局 handler**（不是直接调 `_to_http`）⇒ 端到端。
    """
    app = FastAPI()
    install_exception_handlers(app)

    @app.get("/boom")
    async def _boom():  # pragma: no cover - 由 TestClient 触发
        raise PcsError(code="SIM_IMPORT_BLOCKED", message="相态 L 非法")

    resp = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert resp.status_code == 400
    body = resp.json()
    assert body["code"] == "SIM_IMPORT_BLOCKED"
    assert body["message"] == "相态 L 非法"
    assert body["message"] != ""
