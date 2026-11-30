"""`GET /metrics` —— Prometheus 抓取端点（P10-C · T1a（exporters）· 计划 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`）。

## ⚠️ **为什么在根路径而不是 `/api/v1/metrics`**

Prometheus 的 `scrape_configs` 抓的是**服务根**（`http://backend:8000/metrics`）
⇒ ⇒ ⇒ 挂在 `/api/v1` 下要么改抓取路径、要么加 rewrite ⇒ ⇒ ⇒ 不如直接放根。

## ⚠️ **共享密钥闸**（评审 #13 · P10-C）

`/metrics` **原来无鉴权**，理由是「只暴露计数器与延迟 ⇒ ⇒ ⇒ 不映射到宿主端口
⇒ ⇒ ⇒ 只在容器内网可达」⇒ ⇒ ⇒ **那个前提在本批引入的部署里不成立**：

- 生产镜像的 CMD 绑 **`0.0.0.0:8000`**（`pcs-backend/Dockerfile`）
  ⇒ ⇒ ⇒ 且文档给的跑法是 `-p 8000:8000` ⇒ ⇒ ⇒ **必须**发布到宿主
  ⇒ ⇒ ⇒ 前端也要走同一个端口 ⇒ ⇒ ⇒ `/metrics` **跟着一起发布**
  ⇒ ⇒ ⇒ 凡能访问宿主 8000 的（**整个局域网**）都读得到；
- 它是**侦察面**：`pcs_http_requests_total` 的 `path` 标签
  **枚举了每一条 API 路由模板** ⇒ ⇒ ⇒ 相当于一张拓扑图
  ⇒ ⇒ ⇒ 另有错误率 / 延迟分位 / DB 池规格 / 队列深度。

⇒ ⇒ ⇒ **闸 = 共享密钥**（`METRICS_TOKEN`）：

| 环境 | `METRICS_TOKEN` | 行为 |
|---|---|---|
| 开发（`ENV != production`）| 留空 | **不拦**（本地 Prometheus 直接抓）|
| 开发 | 设了 | 要 `Authorization: Bearer <token>` |
| **生产** | **留空** | **503**（fail-closed）⇒ ⇒ ⇒ 不许裸奔 |
| 生产 | 设了 | 要 Bearer 令牌 |

⚠️ **令牌比较用 `secrets.compare_digest`**（常量时间）⇒ ⇒ ⇒ 免时序侧信道。

⚠️ **Prometheus 侧怎么配** ⇒ ⇒ ⇒ `bearer_token_file`
⇒ ⇒ ⇒（见 `deploy/prometheus/prometheus.yml` 的 `# __METRICS_BEARER__` 行
⇒ ⇒ ⇒ 与 `deploy/prometheus/entrypoint.sh`）。

## ⚠️ **不登记进 OpenAPI**

⇒ ⇒ 它不是业务契约 ⇒ ⇒ ⇒ 进 OpenAPI 会让前端类型生成多一个端点
⇒ ⇒ ⇒ ⇒ `include_in_schema=False` ⇒ ⇒ ⇒ 契约零变化。
"""
from __future__ import annotations

import secrets

from fastapi import APIRouter, Header, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, generate_latest

router = APIRouter(tags=["metrics"])


def _metrics_token() -> str | None:
    """读配置里的抓取令牌（**不缓存** ⇒ ⇒ 改配置即时生效）。"""
    from app.core.config import get_settings

    return get_settings().metrics_token


def _is_production() -> bool:
    from app.core.config import get_settings

    return get_settings().env == "production"


@router.get("/metrics", include_in_schema=False)
def metrics(authorization: str | None = Header(default=None)) -> Response:
    """Prometheus 抓取端点（Prometheus text exposition format）。

    ⚠️ **刻意是 `def`（同步），不是 `async def`** ⇒ ⇒ ⇒ FastAPI 把它
    丢进 threadpool ⇒ ⇒ ⇒ collector 里的**阻塞** Redis 读
    （`ARQQueueDepthCollector`）⇒ ⇒ ⇒ **不阻塞事件循环** ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 否则一次 scrape 会把整个后端的请求卡住。

    ⚠️ **鉴权闸**（评审 #13）⇒ ⇒ ⇒ 令牌不对 ⇒ ⇒ ⇒ **401**
    ⇒ ⇒ ⇒ production 且**没配令牌** ⇒ ⇒ ⇒ **503**（fail-closed）
    ⇒ ⇒ ⇒ 401 的 `WWW-Authenticate` 用 `Bearer` 方案。
    """
    token = _metrics_token()
    if token:
        scheme, _, provided = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not secrets.compare_digest(
            provided.strip(), token
        ):
            raise HTTPException(
                status_code=401,
                detail="invalid metrics token",
                headers={"WWW-Authenticate": "Bearer"},
            )
    elif _is_production():
        # ⚠️ **fail-closed** —— 生产里没配 `METRICS_TOKEN` ⇒ ⇒ ⇒
        # ⇒ ⇒ ⇒ 不是「先放开着」，是**明确失败**（503）
        # ⇒ ⇒ ⇒ ⇒ 运维一看就知道「要配令牌」，而不是「指标怎么没了」。
        raise HTTPException(
            status_code=503,
            detail="metrics endpoint is disabled: METRICS_TOKEN is not configured",
        )

    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


__all__ = ["router"]
