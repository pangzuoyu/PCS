"""FastAPI 应用入口（lifespan + 路由挂载 + 异常处理器注册）。

含 lifespan async context manager（DB 引擎 + Redis 探测）+ create_app() 工厂
（中间件链 + CORS + trace_id + 异常处理器 + api_router 挂载）。
"""

import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import api_router
from app.api.v1._exception_handlers import install_exception_handlers
from app.api.v1.metrics import router as metrics_router
from app.api.v1.mock_auth import router as mock_auth_router
from app.core.ai_audit_middleware import AIAuditMiddleware
from app.core.config import (
    Settings,
    assert_secret_key_configured,
    get_settings,
    parse_cors_origins,
    validate_cors_for_production,
)
from app.core.logging import _trace_id_var, setup_logging
from app.core.metrics import PrometheusMiddleware
from app.core.openapi_envelope import install_error_envelope_openapi
from app.db.session import (
    dispose_engines_async,
    dispose_sync_engine,
    get_async_session_factory,
)
from app.services.ai import arq_queue as ai_arq_queue
from app.services.coefficient_service import CoefficientService
from app.services.system_setting_service import seed_defaults as seed_system_setting_defaults
from app.services.token_issuer import derive_user_id


def _iter_mounted_paths(routes, prefix: str = "") -> Iterator[str]:
    """**路由表**里实际挂载的全部路径（递归展开懒挂载包装）。

    ⚠️ FastAPI ≥ 0.141 改成**懒挂载** ⇒ `include_router` 进来的 router 在
    `app.routes` 里是一个**包装对象**（**没有 `path` 属性**）⇒ 只遍历一层
    会**漏掉整棵子树** ⇒ 旧的「生产里 mock 路由不得挂载」断言**一直是空转**
    （升级后失效了，却一直绿）。

    ⇒ 这里**递归**下钻 `original_router.routes`，并把每一层的
    `include_context.prefix` **累加**上去 ⇒ 拿到**完整路径**。

    ⚠️ **不 import FastAPI 的私有类**（`_IncludedRouter`）⇒ 用**鸭子类型**
    判定（有 `original_router` + `include_context` 就是包装对象）⇒
    FastAPI 升级改名也不炸。
    """
    for route in routes:
        original_router = getattr(route, "original_router", None)
        include_context = getattr(route, "include_context", None)
        if original_router is not None and include_context is not None:
            child_prefix = prefix + (getattr(include_context, "prefix", "") or "")
            yield from _iter_mounted_paths(original_router.routes, child_prefix)
            continue
        path = getattr(route, "path", None)
        if path is not None:
            yield prefix + path


def assert_mock_auth_not_exposed(app: FastAPI, settings: Settings) -> None:
    """**部署期断言**：生产里 mock 登录**不得**可用（T0-F · TODO-135）。

    ⚠️ 两条防线都得在：
    ① mock router **不得**挂载（挂了 ⇒ `/auth/mock-login` 存在）；
    ② mock 开关**不得**打开（打开它 = 矛盾配置 ⇒ 哪天有人把 router 挂回去，
       闸门就没了 ⇒ mock 登录签发**任意 role claim** 的 token = 完整 auth bypass）。

    非生产环境**一律放行**（dev/E2E 要用 mock 登录 ⇒ 显式 opt-in 即可）。

    ## ①「挂没挂」看**路由表**（权威）

    ⚠️ **只看 OpenAPI 会漏**（P9B-4 评审 #8）：`include_router(router,
    include_in_schema=False)` ⇒ 路由**照样挂载**（`/auth/mock-login` 照样能打）
    ⇒ 但 `app.openapi()["paths"]` 里**没有它** ⇒ 派生视图说「没挂」
    ⇒ 断言**报绿** ⇒ 部署期闸门形同虚设。
    ⇒ **路由表**才是权威（挂载与否是**挂载行为**决定的，不是**文档开关**）。
    """
    if not settings.is_production:
        return
    if settings.enable_mock_login:
        raise RuntimeError("PCS_ENABLE_MOCK_LOGIN MUST NOT be enabled in production")
    # ① **路由表**（权威）—— 递归展开懒挂载包装 ⇒ 拿到全部实际路径
    if any(path.endswith("/mock-login") for path in _iter_mounted_paths(app.routes)):
        raise RuntimeError("mock-login route MUST NOT be mounted in production")
    # ② **OpenAPI**（派生视图）—— 留着当第二道（路由表查不到时的兜底）
    paths = app.openapi().get("paths", {})
    if any(path.endswith("/mock-login") for path in paths):
        raise RuntimeError("mock-login route MUST NOT be mounted in production")


async def _validate_ai_startup_config(session: AsyncSession, settings: Settings) -> None:
    """**启动时**校验 AI 配置（SPEC §3.2.1(5)）。

    ⚠️ **读不到 DB ⇒ 降级为跳过 + 记 warning** ⇒ 不因 AI 配置挡住整个服务启动
    （AI 在 P10 阶段是**预留**功能，不该有能力把服务拖垮）。
    ⚠️ **非法 CIDR ⇒ 启动即失败**（不降级）—— 那属于**配置写错**，
    必须在启动时看到，而不是等到真开 AI 才发现。
    """
    import logging

    from app.core.ai_cidr import parse_cidrs, validate_ai_startup_config
    from app.services.system_setting_service import get_setting_value

    log = logging.getLogger(__name__)

    # ⚠️ 先解析 CIDR（**即使 AI 关着**）：非法值是配置写错 ⇒ 启动即报。
    cidrs = parse_cidrs(settings.internal_cidrs)

    try:
        ai_enabled = bool(await get_setting_value(session, "ai_enabled", default=False))
        endpoint = (await get_setting_value(session, "ai_endpoint", default=None)) or (
            settings.ai_endpoint
        )
    except Exception as exc:  # noqa: BLE001 — 读不到库不该挡住启动
        log.warning("读取 AI 配置失败，跳过 AI 启动校验：%s", exc)
        return

    validate_ai_startup_config(
        ai_enabled=ai_enabled, endpoint=endpoint, cidrs=cidrs
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """FastAPI 应用生命周期（启动/关闭 hook）。

    启动阶段：
    1. 校验 `SECRET_KEY` 在生产环境已配置（fail-fast 防 default token 风险）
    2. 拒绝生产挂载 mock-login 路由（防 P0 误用）
    3. seed CATEGORY_3 默认 6 张系数表（幂等，V1.4 P2-OPEN-005）

    关闭阶段：
    释放 sync + async 引擎连接池（P0-MED-002 fix）。否则重启时连接
    可能 TIME_WAIT 累积 + 文件描述符泄漏。
    """
    settings = get_settings()
    assert_secret_key_configured()
    # TODO-019: CORS 配置自检必须在 startup 做（而非 middleware 阶段）——
    # middleware 跑在每个请求上，配错时的症状是"所有接口 403"，极难自查。
    validate_cors_for_production(settings)
    # ⚠️ **人名遮蔽开关**（P10-A · SPEC §2.5「数据脱敏强制」）：
    #    ⚠️ **默认关** —— 开了会把几乎每个中文词都遮掉 ⇒ 脱敏后的文本基本不可读。
    #    ⇒ 开关放在 env（`AI_MASK_PERSON_NAME`）⇒ **部署级**决策。
    #    ⚠️ 放在**不依赖 DB** 的位置 ⇒ 读不到库时脱敏配置照样生效。
    from app.core.ai_sanitizer import enable_person_name_mask

    enable_person_name_mask(settings.ai_mask_person_name)
    if settings.is_production:
        assert_mock_auth_not_exposed(app, settings)
    # V1.4 P2-OPEN-005 / SPEC-P2 §3.2.3：启动时 seed CATEGORY_3 默认 6 张系数表（幂等）
    # P9B-3 §7.20.1：启动时 seed 系统参数默认 7 键（幂等）
    # ⚠️ `system_settings` 真库 0 行 ⇒ 不 seed 的话管理员打开参数页**一片空白**
    #（「没有参数可改」与「参数加载失败」看起来一样）⇒ 启动补齐。
    factory = get_async_session_factory()
    async with factory() as session:
        await CoefficientService.seed_default_tables(session)
        await seed_system_setting_defaults(session)
        # ⚠️ **占位管级兜底**（P10-B 评审 #2 · P1）—— 迁移 `p10_002` 已经种了
        # ⇒ 这里只是**幂等兜底**（老库没跑迁移 / 行被人删）⇒
        # ⇒ **计算端点不再在请求路径写配置主表**。
        from app.services.pipe_class_service import ensure_placeholder_pipe_class

        await ensure_placeholder_pipe_class(session)
        # ⚠️ **AI 启动校验**（SPEC §3.2.1(5)）：`ai_enabled` 为真时 endpoint
        #    必须存在、且必须解析到内网 CIDR ⇒ 否则**启动即失败**
        #    （而不是等到第一次调用才发现打到了公网 —— SPEC §2.5「私有化强制」）。
        #
        #    ⚠️ 有效开关 = `system_settings.ai_enabled`（**单一真相源** · 偏离 D13）；
        #    endpoint = `system_settings.ai_endpoint`，为空则回退 env 的 `AI_ENDPOINT`。
        #    ⚠️ 读不到 DB 时**降级为跳过 + 记 warning** ⇒ 不因 AI 配置挡住整个服务启动。
        #
        #    ⚠️ **CIDR 串总是先解析**（即使 AI 关着）—— 非法 CIDR 属于**配置写错**
        #    ⇒ 启动时就要看到，而不是等到真开 AI 才发现。
        await _validate_ai_startup_config(session, settings)
    try:
        yield
    finally:
        # P0-MED-002 fix（2026-09-18）：shutdown 释放 sync + async 引擎连接池
        # 否则重启时连接可能 TIME_WAIT 累积 + 文件描述符泄漏
        dispose_sync_engine()
        await dispose_engines_async()
        # P9A：释放 Redis 连接（broadcaster 的发布连接 + 订阅 registry 的
        # 订阅连接）。⚠️ 漏掉的话每次优雅重启漏一到两条 —— K8s 滚动升级
        # N 次后撞 Redis 的 `maxclients`，而症状（连接被拒）会被误当成
        # 「Redis 挂了」，把排障方向带偏。
        # 本仓在 `worker.py` 修过同类问题（ARQ cron 的 Redis 必须来自
        # settings）—— 这次漏的不是配置，是**关闭 hook**。
        await _close_redis_connections()


async def _close_redis_connections() -> None:
    """关闭 broadcaster 的发布连接与 WS 订阅 registry 的订阅连接。

    ⚠️ 两者都是**进程级单例**，不关的话每次优雅重启漏一到两条连接。
    关闭失败不得影响关闭流程（连接池的释放已经做完了）。
    """
    import logging

    from app.api.v1 import ws as ws_mod
    from app.services.ai.arq_queue import close_ai_audit_pool
    from app.services.broadcaster import get_broadcaster
    from app.services.edit_lock import get_edit_lock

    log = logging.getLogger(__name__)
    for label, closer in (
        ("broadcaster", get_broadcaster().aclose()),
        ("ws registry", ws_mod.get_registry().aclose()),
        ("edit lock", get_edit_lock().aclose()),
        # ⚠️ AI 审计的 ARQ 连接池（评审 #20）—— 现在是**进程级单例**了
        # ⇒ 每次优雅重启漏一条连接 ⇒ 必须在这里关。
        ("ai audit pool", close_ai_audit_pool()),
    ):
        try:
            await closer
        except Exception:  # noqa: BLE001 — 关闭失败不该让整个 shutdown 失败
            log.warning("关闭 %s 的 Redis 连接失败", label, exc_info=True)


async def _enqueue_ai_audit_log(**fields: Any) -> Any:
    """注入给 AI 审计中间件的**稳定入口**（批 A3-3 · T3-b）。

    ⚠️ **为什么要这一层「晚绑定」包装**：注入点必须是**一个固定的可调用**
    ⇒ ⇒ ⇒ 而**实现**在**调用时**才从 `app.services.ai.arq_queue` 取
    ⇒ ⇒ ⇒ 这样测试可以桩**定义处**
    （`app.services.ai.arq_queue.enqueue_ai_audit_log`）
    ⇒ ⇒ ⇒ 而不必去摸「已建好的 app 里那个中间件实例的私有属性」。

    ⚠️ **教训出处**（bug-2162）：`from x import y` 之后，**桩定义处对消费者无效**
    ⇒ ⇒ ⇒ 消费者必须持有**自己的绑定**；而本仓现在**没有** `from x import y`
    （中间件在 `core` ⇒ 不得 import `services`）⇒ ⇒ ⇒ 改用「**注入 + 晚绑定**」
    ⇒ ⇒ ⇒ 两侧的桩法都成立。

    ⚠️ **不改变生产行为** —— 调用时取到的就是真实现。
    """
    return await ai_arq_queue.enqueue_ai_audit_log(**fields)


def create_app() -> FastAPI:
    """PCS 后端 FastAPI 应用工厂。

    装配顺序：
    1. `setup_logging()` 装载 TraceIdFilter + JsonFormatter
    2. 挂载 `CORSMiddleware`（读 `cors_allow_origins`）
    3. 注册 `add_trace_id` 中间件（每次请求生成 trace_id 写入 contextvar + state）
    4. 注册全局异常处理器（`install_exception_handlers`）
    5. 让**契约**的 422 形状与运行时一致（`install_error_envelope_openapi` · TODO-229）
    6. 挂载 `api_router`（v1 路由）
    7. 非生产环境追加 `mock_auth_router`（开发态 mock 登录）
    """
    settings = get_settings()
    setup_logging()
    app = FastAPI(title="PCS Backend", version="0.5.1", lifespan=lifespan)

    # TODO-004: CORSMiddleware 一直缺失 —— `cors_allow_origins` 配置项在，
    # 但中间件从未挂载。dev 靠 Vite proxy 掩盖，前后端一但分域部署
    # preflight 直接 403。
    #
    # allow_credentials=False：本系统是 Bearer token（Authorization 头）模式，
    # 全栈无 cookie（已核 app/ 与 pcs-frontend/src 均无 set_cookie /
    # withCredentials），故不需要也不应开 —— 且开了会与 `*` 组合冲突。
    app.add_middleware(
        CORSMiddleware,
        allow_origins=parse_cors_origins(settings.cors_allow_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ⚠️ **AI 审计中间件**（P10-A · SPEC §3.3.2「AI 审计日志：记录所有 AI
    #    请求响应」）：只作用于 `/api/v1/ai/` 前缀 ⇒ 其它路径零开销。
    #    ⇒ 必须在路由挂载**之前**注册（`add_middleware` 在 app 启动前生效）。
    # ⚠️ **两个依赖在这里注入**（批 A3-3 · T3-b）—— 它们住在 `services` 层
    #    ⇒ ⇒ ⇒ 中间件（在 `core`）不能 import ⇒ ⇒ ⇒ 构造注入
    #    ⇒ ⇒ ⇒ 忘了注入 ⇒ **启动即炸**（不是静默丢审计行）。
    app.add_middleware(
        AIAuditMiddleware,
        enqueue_audit=_enqueue_ai_audit_log,
        derive_user_id=derive_user_id,
    )

    # ⚠️ **Prometheus 指标中间件**（P10-C · T1a · 计划见 P10-C 计划文档）
    # ⇒ ⇒ 记录请求量 / 延迟 / 在飞数 ⇒ ⇒ `/metrics` 抓得到。
    # ⇒ ⇒ 标签用**路由模板**（不是原始 URL）⇒ ⇒ ⇒ 基数有上界。
    app.add_middleware(PrometheusMiddleware)

    @app.middleware("http")
    async def add_trace_id(request: Request, call_next):
        """trace_id 中间件：每次 HTTP 请求生成 UUID hex 写入 contextvar + request.state。

        contextvar 让 `app.core.logging.TraceIdFilter` 在任意代码路径读取 trace_id，
        无需显式透传；request.state 提供给响应日志 / 业务代码层访问。
        """
        # P0-MED-003 fix（2026-09-18）：trace_id 写入 contextvar + request.state
        # contextvar 让 logging.Filter 能在任意代码路径读取，无需显式透传
        trace_id = uuid.uuid4().hex
        request.state.trace_id = trace_id
        token = _trace_id_var.set(trace_id)
        try:
            return await call_next(request)
        finally:
            _trace_id_var.reset(token)

    install_exception_handlers(app)
    # ⚠️ **契约的 422 形状必须与运行时一致**（TODO-229）——
    #    运行时渲染的是**统一错误信封** `ErrorResponse`
    #    ⇒ ⇒ ⇒ 而 FastAPI 自动生成的 422 引用 `HTTPValidationError`
    #    ⇒ ⇒ ⇒ ⇒ 两者**分叉** ⇒ ⇒ ⇒ ⇒ ⇒ 契约消费者按错形状理解 422
    #    ⇒ ⇒ ⇒ ⇒ ⇒ 这里把 spec 的 422 **后处理**成 `ErrorResponse`
    #    ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 与上面的 `install_exception_handlers` **必须成对**
    #    ⇒ ⇒ ⇒ ⇒ ⇒ （一个改运行时 · 一个改契约 ⇒ ⇒ ⇒ 同一个信封）
    install_error_envelope_openapi(app)
    # ⚠️ **`/metrics` 挂根路径**（不是 `/api/v1/metrics`）—— Prometheus 抓的是
    # ⇒ ⇒ 服务根 ⇒ ⇒ ⇒ 挂进 `api_router` 会被 `/api/v1` 前缀带走 ⇒ ⇒ ⇒ 404。
    app.include_router(metrics_router)
    app.include_router(api_router)
    if not settings.is_production:
        app.include_router(mock_auth_router)
    return app


app = create_app()
