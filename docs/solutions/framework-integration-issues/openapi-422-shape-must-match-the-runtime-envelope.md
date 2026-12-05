---
module: pcs-backend 全局错误信封与 OpenAPI 契约（app/core/errors.py · app/api/v1/_errors.py · app/main.py）
date: 2026-12-02
problem_type: framework_integration_issue
component: backend
severity: medium
symptoms:
  - "契约里 422 的响应体写着 `{detail: ValidationError[]}`（FastAPI 的 `HTTPValidationError`）⇒ ⇒ ⇒ **运行时返回的却是 `{code, message, detail, trace_id}`**"
  - "契约消费者（前端类型生成器 / 外部集成）按 `HTTPValidationError` 理解 422 ⇒ ⇒ ⇒ 拿到信封时**对不上**"
  - "**315 个端点**都这样 ⇒ ⇒ ⇒ 而**没有任何一道关卡会红**（ORM↔迁移 / 前后端 drift / 裸载荷棘轮 三道都看不见）"
  - "单端点看「契约有 422」⇒ ⇒ ⇒ 像是**声明过**的 ⇒ ⇒ ⇒ 没人去核对**形状**"
root_cause: framework_default_response_shape_differs_from_runtime_envelope
resolution_type: source_fix
framework_version: FastAPI 0.135.3 / Pydantic v2
related_components:
  - backend
  - openapi
  - frontend
tags:
  - silent-drift
  - openapi
  - validation-error
  - false-green
---

# 契约里的 **422 形状**必须与**运行时**一致 —— FastAPI 的默认值**不是**你的信封

## 1. 现象

`docs/openapi.json` 里，端点的 422 长这样：

```json
"422": {
  "description": "Validation Error",
  "content": {"application/json": {
    "schema": {"$ref": "#/components/schemas/HTTPValidationError"}}}
}
```

而 `HTTPValidationError` = `{detail: ValidationError[]}`。

⇒ ⇒ ⇒ 但**运行时**返回的是这个：

```json
{"code": "VALIDATION_ERROR", "message": "...", "detail": [...], "trace_id": "..."}
```

⇒ ⇒ ⇒ **两个形状不一样** ⇒ ⇒ ⇒ 契约描述的是 FastAPI 的**默认**形状，
而应用**全局换了 handler**（`app/core/errors.py::install_exception_handlers`）
⇒ ⇒ ⇒ 渲染的是**统一错误信封** `ErrorResponse`
⇒ ⇒ ⇒ **契约没跟着变**。

**证据**（现成的测试就在仓里）：
`tests/api/v1/test_records_actions_statemachine.py::...` 断言
`resp.json()["code"] == "VALIDATION_ERROR"` ⇒ ⇒ ⇒ 运行时**确实**是信封。

## 2. 根因：**框架的默认值被应用覆盖了，契约却还留着默认值**

FastAPI 的 `get_openapi`（`fastapi/openapi/utils.py`）里有这么一段：

```python
http422 = "422"
if (all_route_params or route.body_field) and not any(
    status in operation["responses"] for status in [http422, "4XX", "default"]
):
    operation["responses"][http422] = { ... "HTTPValidationError" ... }
```

⇒ ⇒ ⇒ 也就是说：**只要你在路由上显式声明了 422，框架就不会再生成那条默认的**
⇒ ⇒ ⇒ ⇒ **声明 `ErrorResponse` 就能改对**（这是修法的根据）。

⚠️ 而**默认**那条是按 `HTTPValidationError` 生成的
⇒ ⇒ ⇒ 它**不知道**你注册了全局 handler ⇒ ⇒ ⇒ **契约与运行时分叉**
⇒ ⇒ ⇒ ⇒ 而且分叉是**静默**的：没有任何一道关卡比对「OpenAPI ↔ 实际响应体」
⇒ ⇒ ⇒ ⇒ ORM↔迁移闸看不见 · 前后端 drift 闸看不见（两边用的是**同一份**生成物）
⇒ ⇒ ⇒ ⇒ 裸载荷棘轮也看不见（`ErrorResponse` 不是裸字段）。

⚠️ **影响面是全量的**：实测 **315 个端点**的 422 都是这个形状
⇒ ⇒ ⇒ 但**没有一道自动化**会因此变红。

## 3. 修法

### ① 单个家族：显式声明（**已落地** · TODO-096）

```python
# app/api/v1/_errors.py
WORKFLOW_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {"model": ErrorResponse, "description": "…"},
    401: {"model": ErrorResponse, "description": "…"},
    403: {"model": ErrorResponse, "description": "…"},
    404: {"model": ErrorResponse, "description": "…"},
    409: {"model": ErrorResponse, "description": "…"},
    422: {"model": ErrorResponse, "description": "…"},
}
```

⇒ ⇒ ⇒ 路由上 `responses=WORKFLOW_ERRORS` ⇒ ⇒ ⇒ **框架不再生成那条默认的**
⇒ ⇒ ⇒ 契约里就是 `ErrorResponse`。

### ② 全局：**两条路，第二条更现实**（TODO-229 · ✅ **已落地** 2026-12-02）

| 路线 | 做法 | 代价 |
|---|---|---|
| **① 自定义 `APIRoute`** | 给路由类加默认 `responses` | ⚠️ **`include_router` 传的是 `route_class_override=type(route)`** ⇒ ⇒ ⇒ **子路由自己的类说了算** ⇒ ⇒ ⇒ 父 router 的 `route_class` **被忽略** ⇒ ⇒ ⇒ ⇒ 得给 **60 多个** `APIRouter(...)` **逐个**加 `route_class=` |
| **② 改生成的 OpenAPI**（**采用**） | 包一层 `app.openapi()` ⇒ 把「有 `requestBody` 或 `parameters`」的操作的 422 **替换**成 `ErrorResponse` | **一个地方** ⇒ ⇒ ⇒ 判据可从**已生成的 spec** 里读 ⇒ ⇒ ⇒ ⚠️ 代价：spec 与路由声明**不再逐字对应**（必须写清楚，否则下一个人会「修」回去）|

⚠️ **路线① 的坑值得单独记一笔**：`APIRouter.include_router` 的源码里是

```python
self.add_api_route(
    ...,
    route_class_override=type(route),   # ← **子路由的类**，不是父的
)
```

⇒ ⇒ ⇒ 所以「给顶层 router 加 `route_class=` 就全局生效」是**错的**
⇒ ⇒ ⇒ 要做就得**逐个** router 改（或者走路线②）。

#### ⚠️⚠️ 路线② 的**隐藏代价**有解：**别照抄框架的元数据参数**

若照着「自定义 `app.openapi()`」的字面意思做 ⇒ ⇒ ⇒ 就得自己调
`fastapi.openapi.utils.get_openapi(title=…, version=…, routes=…, …)`
⇒ ⇒ ⇒ ⇒ **必须照抄 `FastAPI.openapi()` 的全部元数据参数**
⇒ ⇒ ⇒ ⇒ 框架升级时**新增**的参数会**静默丢失** ⇒ ⇒ ⇒ ⇒ 契约悄悄漂
⇒ ⇒ ⇒ ⇒ ⇒ **且没有任何一道关卡会红**。

⇒ ⇒ ⇒ **解法**：**不调** `get_openapi`，而是**调用框架自己的** `app.openapi()`
（保存原始绑定方法再包一层）⇒ ⇒ ⇒ ⇒ **全部元数据参数由框架负责**
⇒ ⇒ ⇒ ⇒ ⇒ **框架升级不会漂**。

```python
original_openapi = app.openapi          # ← 框架自己的（全部元数据由它负责）

def openapi_with_error_envelope() -> dict:
    spec = original_openapi()           # ← 框架生成（并缓存）
    rewrite_validation_responses(spec)  # ← 就地后处理 422
    return spec

app.openapi = openapi_with_error_envelope
```

⇒ ⇒ ⇒ 落地：`app/core/openapi_envelope.py`（`install_error_envelope_openapi`）
⇒ ⇒ ⇒ ⇒ 挂在 `app/main.py::create_app()`（与 `install_exception_handlers` **成对**）
⇒ ⇒ ⇒ ⇒ 实测：330 个 422 全部引用 `ErrorResponse`（改前 299 个引用 `HTTPValidationError`）
⇒ ⇒ ⇒ ⇒ **除 422 外 spec 逐字未变**。

## 4. 守卫

- **家族级**（`tests/api/v1/test_workflow_error_responses.py`）：
  端点清单**从 router 对象派生**（下次给家族加端点 ⇒ **自动**被要求声明）
  + 每个状态码都必须引用 `ErrorResponse`
  + **反向断言**「422 不能是 `HTTPValidationError`」；
- **全局级**（✅ **已落地** 2026-12-02 · `tests/api/v1/test_openapi_error_envelope.py`）：
  遍历 `app.openapi()` 的**所有**操作
  ⇒ ⇒ ⇒ 凡是有 `requestBody` 或 `parameters` 的 ⇒ 422 必须是 `ErrorResponse`
  ⇒ ⇒ ⇒ **判据从 spec 自己读** ⇒ ⇒ ⇒ 不用维护端点清单
  ⇒ ⇒ ⇒ ⇒ 另加 4 条：
  ① **反向断言**「没有操作还引用 `HTTPValidationError`」；
  ② `ErrorResponse` 必须在 `components.schemas`（否则 `$ref` 悬空）；
  ③ ⚠️ **发布出去的 spec == 框架原始 spec + 我们的改写**
  （⇒ 同时证明「没动别的」+「没照抄元数据参数」⇒ **框架升级不会漂**）；
  ④ **运行时 ↔ 契约**：真打一个 422 ⇒ 响应体字段**就是**契约里那个信封的字段。

⇒ ⇒ ⇒ **变异验证**：去掉**一个**端点的声明 ⇒ 守卫红 ⇒ ⇒ ⇒ 还原后绿。
