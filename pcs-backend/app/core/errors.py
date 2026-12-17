"""统一 `PcsError` + 错误信封（**`core` 叶子层 · 零向上依赖**）。

含 PcsError envelope 结构（code/status/message/detail）+ `ErrorResponse` 信封模型
+ `_truncate_deep`（422 回显截断 · 纯函数）。

## ⚠️ 这里**不再**有 `install_exception_handlers`（批 A3-3 · T3-a）

异常处理器要做的事（**写 `audit_logs`** · **建会话** · **滑动窗口限流**）
**全是 I/O** ⇒ ⇒ ⇒ 按「带行为的留 services · 纯数据下沉 core」那条口径
⇒ ⇒ ⇒ 它**不属于 `core`**（`core` 是零依赖叶子层）。

⇒ ⇒ ⇒ 留在这儿 ⇒ `core → services` / `core → db` 两条边 ⇒ ⇒ ⇒ 只能靠
守卫的 **allowlist** 撑着 ⇒ ⇒ ⇒ 搬到 **`app/api/v1/_exception_handlers.py`**
⇒ ⇒ ⇒ `core` **零向上依赖** ⇒ ⇒ ⇒ allowlist **整个删除**。

⇒ ⇒ ⇒ RBAC 审计 / 限流另住 **`app/services/rbac_audit.py`**。

⚠️ **全仓只有一个 `PcsError`**（TODO-089）：`app/services/exceptions.py` 里的
   名字是**本类的别名** ⇒ 这里**不需要**（也不能）再 import service 变体
   ⇒ 只注册**一个** handler ⇒ core / service 两种抛出方都走同一条渲染路径。
"""

from typing import Any

from pydantic import BaseModel

#: 422 回显的**嵌套深度上限**（TODO-151 · bug-2161）。
#: ⚠️ FastAPI 在请求体不合法时把**整个非法输入**回显进 422 信封
#: ⇒ ⇒ ⇒ `jsonable_encoder` 对 ~1000 层嵌套**自己**就 `RecursionError`
#: ⇒ ⇒ ⇒ 异常**逃出 app** ⇒ ⇒ ⇒ 客户端拿到 **500**（而不是 422）。
#: ⇒ ⇒ ⇒ 修法 = **回显前先截断深度**（不是改编码器 ⇒ ⇒ ⇒ 那是全局行为）。
_VALIDATION_ECHO_MAX_DEPTH = 8


def _truncate_deep(
    value: Any, *, max_depth: int = _VALIDATION_ECHO_MAX_DEPTH, _depth: int = 0
) -> Any:
    """把**深层嵌套**的值截断成占位符 ⇒ ⇒ ⇒ 编码器不会再 RecursionError。

    ⚠️ **只截深度，不改内容** ⇒ ⇒ ⇒ 校验错误的位置/类型/消息**原样保留**
    ⇒ ⇒ ⇒ 只丢掉「非法输入**长什么样**」的深层部分（那部分对客户端无用，
    但对**编码器**是致命的）。

    ⚠️ 递归**有界**（`max_depth`）⇒ ⇒ ⇒ 本函数自己也不会 RecursionError。
    """
    if _depth >= max_depth:
        return "<truncated: too deep>"
    if isinstance(value, dict):
        return {
            k: _truncate_deep(v, max_depth=max_depth, _depth=_depth + 1)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [
            _truncate_deep(v, max_depth=max_depth, _depth=_depth + 1) for v in value
        ]
    return value


class PcsError(Exception):
    """PCS 业务异常（**全仓唯一**的 `PcsError`，TODO-089）。

    业务：service 层抛出 PcsError，install_exception_handlers 兜底转 4xx/5xx JSON；
    code 大写蛇形命名 + status HTTP code + detail 可选 dict（结构化错误数据）。

    ## 为什么曾经有**两个**同名类（已合并）

    仓里曾有 `app/core/errors.py::PcsError` 与 `app/services/exceptions.py::PcsError`
    两个**互不继承**的同名类 ⇒ 写 `except PcsError` 时**捕不到另一个** ⇒ 跨模块
    的业务错误**静默变成 500**（bug-2079）。

    ⇒ TODO-080 先让 service 变体**继承** core 变体（方向对，但仍有两个类）；
    ⇒ **本条把两个名字收敛到**同一个类** ⇒ `app/services/exceptions.py::PcsError`
    现在是本类的**别名** ⇒ 无论 `except` 哪一个，**捕得到全部**。

    ## 两种调用风格（历史遗留 ⇒ 都得支持）

    - **service 风格**：`PcsError("消息", code="X", status=404, details={...})`
      ⇒ status 缺省 = **类属性**（422 / 子类自己的）
    - **core 风格**：`PcsError("X", "消息", 404, {...})`
      或 `PcsError(code="X", message="消息")`
      ⇒ status 缺省 = **400**（历史 core 变体的缺省）

    ⇒ 判定规则：**≥2 个位置参数** ⇒ core 风格；**1 个位置参数** ⇒ service 风格
    （core 风格至少要 code + message 两个）；**全关键字且 code+message 都在** ⇒
    core 风格。

    ## status 缺省的**优先级**（子类自己定的永远最优先）

    1. 显式传入的 `status`；
    2. **子类自己声明的** `status` 类属性（`WorkspaceNotFoundError` → 404 …）；
    3. core 风格 → **400**（历史 core 变体）；service 风格 → **422**。
    """

    code: str = "PCS_ERROR"
    status: int = 422

    def __init__(
        self,
        *args: Any,
        code: str | None = None,
        message: str | None = None,
        status: int | None = None,
        detail: Any = None,
        details: dict[str, Any] | None = None,
    ):
        """构造 PCS 业务异常（接受 service / core **两种**调用风格）。"""
        core_style = False
        if len(args) >= 2:
            # core 风格：PcsError(code, message[, status[, detail]])
            core_style = True
            if code is None:
                code = args[0]
            if message is None:
                message = args[1]
            if status is None and len(args) > 2:
                status = args[2]
            if detail is None and len(args) > 3:
                detail = args[3]
        elif len(args) == 1:
            # service 风格：PcsError(message, ...)
            if message is None:
                message = args[0]
        elif code is not None and message is not None:
            core_style = True

        if code is None:
            code = type(self).code
        if status is None:
            status = self._default_status(core_style)
        if details is None and isinstance(detail, dict):
            details = detail
        if detail is None and details is not None:
            detail = details or None

        self.code = code
        self.message = message if message is not None else ""
        self.status = status
        self.detail = detail
        # `details` 是 service 变体的历史字段名（= `detail` 的 dict 形态）
        self.details = details or {}

    def __str__(self) -> str:
        """`str(err)` ⇒ **权威消息**（`self.message`）。

        ⚠️ **为什么必须重写**（批 L · TODO-262）：
        core 风格 `PcsError(code=..., message=...)` **不传位置参数**
        ⇒ ⇒ ⇒ `Exception.args` 是空的 ⇒ ⇒ ⇒ 默认 `str(err)` = **""**
        ⇒ ⇒ ⇒ 任何 `message=str(err)` 的写法都会把消息**抹成空串**
        ⇒ ⇒ ⇒ 用户收到 `{"code": "SIM_IMPORT_BLOCKED", "message": ""}`
        ⇒ ⇒ ⇒ **闸拦住了，却不告诉用户为什么拦**。

        ⇒ 这里让 `str()` 回落 `self.message`（`PcsError` 的权威字段）
        ⇒ ⇒ ⇒ **一处**修 ⇒ 全网（16 个路由的 `_to_http` 副本）**同时止血**
        ⇒ ⇒ ⇒ 不必依赖「每个调用点都记得读 `.message`」。

        ⚠️ service 风格 `PcsError("消息", ...)` ⇒ `self.message` = 同一个消息
        ⇒ ⇒ ⇒ 行为与旧 `str()` **逐字相同**（不破坏既有断言）。
        """
        return self.message or super().__str__()

    @classmethod
    def _default_status(cls, core_style: bool) -> int:
        """status 缺省：子类自己声明的优先，其次按调用风格（core 400 / service 422）。"""
        for klass in cls.__mro__:
            if "status" not in klass.__dict__:
                continue
            # 基类自己声明的 422 只对 service 风格有效 ⇒ core 风格要 400
            if klass is PcsError:
                return 400 if core_style else 422
            return int(klass.__dict__["status"])
        return 400 if core_style else 422


class ErrorResponse(BaseModel):
    """统一错误响应外壳（FastAPI exception handler 序列化输出）。

    业务：code 业务错误码 + message 中文消息 + detail 可选详情 +
    trace_id 链路追踪 ID（X-Trace-ID header 同值，跨服务日志关联）。
    """

    code: str
    message: str
    detail: Any = None
    trace_id: str
