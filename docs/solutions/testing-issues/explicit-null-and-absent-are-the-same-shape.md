---
module: pcs-backend 调节阀计算（`cv`）· 请求契约与引擎取值
date: 2026-12-09
problem_type: testing_issue
component: api_contract
severity: high
symptoms:
  - "`POST /api/v1/cv/calculate` **不传** `SG`（或 `dP_bar`）⇒ ⇒ ⇒ 端点 **500**（日志：`TypeError: '<=' not supported between instances of 'NoneType' and 'int'`）"
  - "**显式传** `SG: null` ⇒ ⇒ ⇒ **同样 500** ⇒ ⇒ ⇒ 「显式 null」与「不传」在下游**同形**"
  - "错误信封是 `code=\"HTTP_422\"` + `message = \"{'code': 'CV_INVALID_INPUT', …}\"` ⇒ ⇒ ⇒ 用户看到的是 **dict 的 repr**（bug-058 同形状）"
  - "矩阵的最小请求体打其它**纯计算**端点时，**无一**返回 ≥500（唯一例外 `POST /report/generate` 的 503 `REPORT_QUEUE_UNAVAILABLE` ⇒ 设计如此）⇒ ⇒ ⇒ 「缺省 ⇒ 500」是**孤例**，但需要**持续防线**"
root_cause: explicit_null_and_absent_are_the_same_shape_in_model_dump —— `req.model_dump()` 把**没传的**可空字段**也**写成 `None` ⇒ ⇒ ⇒ `kwargs.get(name, default)` 的 `default` **取不到** ⇒ ⇒ ⇒ **必填校验被静默绕过** ⇒ ⇒ ⇒ `None` 参与数值比较 ⇒ ⇒ ⇒ **TypeError ⇒ 500**
resolution_type: code_and_test
related_components:
  - pcs-backend/app/services/cv/cv_engine.py
  - pcs-backend/app/api/v1/cv.py
  - pcs-backend/tests/api/v1/test_cv_api.py
  - pcs-backend/tests/api/v1/test_compute_endpoints_no_5xx.py
tags: [bug-058, todo-272, todo-274, batch-s2f, pydantic, model_dump, null-vs-absent, error-envelope]
fix_commit: df428362
---

# 「显式 `null`」与「不传」在 `model_dump()` 里同形 ⇒ 必填校验被静默绕过 ⇒ 500

## 现象

`POST /api/v1/cv/calculate` **不传** `SG`（或 `dP_bar`）⇒ 端点返回 **500**，
日志里是 `TypeError: '<=' not supported between instances of 'NoneType' and 'int'`
（`app/services/cv/cv_engine.py` 的 `None <= 0` 校验）。

显式传 `SG: null` ⇒ **同样 500**。

## 根因（两层 · 缺一不可）

### ① `model_dump()` 把「没传」也写成 `None`

`CvCalculateRequest` 里 `SG` / `dP_bar` 是**可空**字段 ⇒ ⇒ ⇒
`req.model_dump()` 产出的 dict 里，**没传的字段也在**（值为 `None`）。

⇒ ⇒ ⇒ 于是 `kwargs.get(name, default)` 的 **`default` 取不到**
（`dict.get` 的 default **只对「键不存在」生效**，而这里键**存在**、值是 `None`）
⇒ ⇒ ⇒ **必填校验被静默绕过** ⇒ ⇒ ⇒ `None` 参与数值比较 ⇒ ⇒ ⇒ **TypeError ⇒ 500**。

⚠️ 这条是**通病**：任何「契约可空 + 引擎直接参与比较」的组合都有它。

### ② 端点用 `HTTPException(detail=dict)` ⇒ 用户看到 dict 的 repr

端点原本写的是：

```python
raise HTTPException(status_code=422, detail={"code": "CV_INVALID_INPUT", "message": str(e)})
```

全局 handler 把它渲染成 `code = "HTTP_422"` + **`message = str(exc.detail)`**
⇒ ⇒ ⇒ `message` 变成 `"{'code': 'CV_INVALID_INPUT', 'message': '…'}"`
⇒ ⇒ ⇒ **业务错误码根本没露出来**（被包成 `HTTP_422`）⇒ ⇒ ⇒ 用户看到**一坨 repr**。

⇒ ⇒ ⇒ 与 bug-058（SIM-6）是**同一形状**：**业务错误不许用 `HTTPException`**
⇒ ⇒ ⇒ 要抛 `PcsError(code=…, message=…, status=…)`。

## 修法

### 引擎侧：`_num` 三态取值

```python
def _num(kwargs, name, default, *, phase="", hint="") -> float:
    value = kwargs.get(name)
    if value is None:
        if default is None:          # ← 「必填」判据
            raise ValueError(f"{phase} 路径必须提供 {name}（{hint}）；缺省（null / 不传）无法计算")
        return default
    return value
```

- 有值 ⇒ 原值；
- 缺省 / 显式 `null` 且**有** `default` ⇒ ⇒ ⇒ 回落 `default`
  ⇒ ⇒ ⇒ **与「不传」逐字同义** ⇒ ⇒ ⇒ 老调用方零影响；
- 缺省 / 显式 `null` 且 **`default is None`**（= 契约写明必填）
  ⇒ ⇒ ⇒ 抛 `ValueError` ⇒ ⇒ ⇒ 端点转 **422**，消息**点名字段**与**缺省含义**。

⚠️ **`default = None` 是 overloaded 语义**（本仓借它当「必填」判据）
⇒ ⇒ ⇒ 是**约定**，不是类型系统保证 ⇒ ⇒ ⇒ 后人加参数时必须想清楚
「`None` 是『必填』还是『默认值就是 `None`』」。

⚠️ **为什么 `SG` / `dP_bar` 要「必填」而不是「给默认值接着算」**：
缺省 SG = 1.0 / dP_bar = 1.0 会算出**物理上无意义**的结果（看起来算成功了）
⇒ ⇒ ⇒ **显式拒绝**比**悄悄算错**好。

### 端点侧：业务错误抛 `PcsError`

```python
except ValueError as e:
    raise PcsError(code="CV_INVALID_INPUT", message=str(e), status=422) from e
```

⇒ 信封变成 `{code: "CV_INVALID_INPUT", message: "<可读中文>"}`。

## 测试（端到端 · 4 例）

`tests/api/v1/test_cv_api.py`：

- 缺 `SG` ⇒ **422** + `code == "CV_INVALID_INPUT"` + 消息含 `SG`
  + **不含** `Traceback` / `NoneType`；
- 缺 `dP_bar` ⇒ 同上（参数化）；
- **显式 `null`** 的 `SG` ⇒ 同上（「第二只鞋」：不传 ≠ 显式 null，但**两者都得 422**）；
- **显式 `null`** 的**可选项**（`FL` / `FF` / `Pv` / `Pc`）⇒ **201**
  ⇒ ⇒ ⇒ 回落引擎默认值 ⇒ ⇒ ⇒ **不崩**。

⚠️ 断言里写了 `code != "HTTP_422"` ⇒ ⇒ ⇒ 专门盯**信封可辨**（防回退到 dict repr 形状）。

## 同族普查（★ 本条最有价值的部分）

新增棘轮 `tests/api/v1/test_compute_endpoints_no_5xx.py`：
把守卫矩阵里**全部纯计算类端点**（POST + 路径命中
`calculate/sizing/design/generate/validate/tip/estimate/summary/aggregate`）
用**最小请求体**打一遍 ⇒ ⇒ ⇒ 断言**无一** ≥500。

⇒ ⇒ ⇒ 唯一例外：`POST /report/generate` 的 **503 `REPORT_QUEUE_UNAVAILABLE`**
（队列未启动 ⇒ **设计如此**，已登记 `ALLOWED_5XX` 并带理由）。

⚠️ **矩阵的 body 是从 OpenAPI 派生的最小合法体** ⇒ ⇒ ⇒ 刻意**不含**那些
「契约可空、但计算必须有」的字段 ⇒ ⇒ ⇒ **缺省路径每次都被走到**。

### ⚠️ 附带教训：一条棘轮可能「整体失效」而自己不知道

变异 M4 把**路径关键字表改空** ⇒ ⇒ ⇒ **主棘轮照样绿**
⇒ ⇒ ⇒ 因为它只是**一个用例都没跑**。

⇒ ⇒ ⇒ 所以必须另配一条**自检**：挑出来的集合**非空**（且条数 ≥ 基线）
⇒ ⇒ ⇒ 关键字表一过期 ⇒ ⇒ ⇒ **自检立刻红** ⇒ ⇒ ⇒ 不会静默失效。
⇒ ⇒ ⇒ 与既有条目「**收集得到 ≠ 跑过**」同族 ⇒ ⇒ ⇒ **数据驱动棘轮都要配自检**。

## 排查指引（下次遇到「缺省就 500」）

1. 端点里 `req.model_dump()` 之后 ⇒ ⇒ ⇒ **哪些字段的值是 `None`**？
2. 引擎里有没有 `kwargs.get(name, default)` 取**数值**？
   ⇒ ⇒ ⇒ 有 ⇒ ⇒ ⇒ **default 取不到** ⇒ ⇒ ⇒ 就是本条。
3. 错误是用 `HTTPException` 抛的？
   ⇒ ⇒ ⇒ 是 ⇒ ⇒ ⇒ 用户会看到 dict repr ⇒ ⇒ ⇒ 改 `PcsError`。

## 关联

- bug-058（`HTTPException(detail=dict)` ⇒ `code=HTTP_422` + dict repr）
- TODO-272（本条的台账来源 · 批 S2f 关闭）
- TODO-274（`GAS` / `TWO_PHASE` 相态经 API 不可用 ⇒ 契约缺 `Q_Nm3h`）
