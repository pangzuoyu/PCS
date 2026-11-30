#!/bin/sh
# Prometheus 容器的**入口脚本**（P10-C · 评审 #9 / #13）。
#
# ## 为什么需要它
#
# ① **抓取目标不写死端口**（评审 #9）——
#    宿主上的后端**不一定**在 8000（实测：8000 被别的服务占着）
#    ⇒ ⇒ ⇒ 「改仓库里的 YAML」不是运维该做的事
#    ⇒ ⇒ ⇒ 端口（乃至整个 target）改由**环境变量**给：
#
#        PCS_BACKEND_TARGET=host.docker.internal:8010 \
#            docker compose -f docker-compose.yml up -d prometheus
#
#    ⇒ ⇒ ⇒ 这里用 `sed` 替换模板里的 `__PCS_BACKEND_TARGET__`。
#    ⚠️ **不用 envsubst** —— prometheus 镜像是 busybox ⇒ ⇒ ⇒ 没有它
#    ⇒ ⇒ ⇒ ⇒ `sed` 是唯一可用的方案。
#
# ② **`/metrics` 的 Bearer 闸**（评审 #13）——
#    令牌文件在 ⇒ ⇒ ⇒ 把 `# __METRICS_BEARER__` 那行换成
#    `bearer_token_file: /etc/prometheus/secrets/metrics_token`
#    ⇒ ⇒ ⇒ 令牌文件不在 ⇒ ⇒ ⇒ 那行**保持注释** ⇒ ⇒ ⇒ YAML 依然合法
#    ⇒ ⇒ ⇒ ⇒ （Prometheus 见到不存在的 `bearer_token_file` 会**拒绝启动**
#    ⇒ ⇒ ⇒ ⇒ ⇒ 所以必须「有才加」）。
#
# ## ⚠️ **为什么不用 `promtool` 预校验**
#
# 镜像里**没有** promtool（它只在 release 产物里）⇒ ⇒ ⇒ 渲染失败只能
# ⇒ ⇒ ⇒ 由 Prometheus 自己启动时报错 ⇒ ⇒ ⇒ ⇒ 所以这里**渲染失败就退出**
# ⇒ ⇒ ⇒ ⇒（宁可容器起不来，也不要「带着坏配置静默跑」）。
set -eu

TEMPLATE="${PROM_TEMPLATE:-/etc/prometheus/prometheus.yml.template}"
OUT="${PROM_OUT:-/tmp/prometheus.yml}"
TARGET="${PCS_BACKEND_TARGET:-host.docker.internal:8000}"
TOKEN_FILE="${PROM_METRICS_TOKEN_FILE:-/etc/prometheus/secrets/metrics_token}"

if [ ! -f "$TEMPLATE" ]; then
  echo "FAIL: 模板 $TEMPLATE 不存在 ⇒ ⇒ 抓取配置无从渲染" >&2
  exit 1
fi

if [ -r "$TOKEN_FILE" ]; then
  # ⚠️ **有令牌文件 ⇒ ⇒ 加 bearer_token_file**（那行在模板里是注释）
  sed -e "s|__PCS_BACKEND_TARGET__|${TARGET}|g" \
      -e "s|^    # __METRICS_BEARER__$|    bearer_token_file: ${TOKEN_FILE}|" \
      "$TEMPLATE" > "$OUT"
else
  sed -e "s|__PCS_BACKEND_TARGET__|${TARGET}|g" "$TEMPLATE" > "$OUT"
fi

# ⚠️ **渲染失败 ⇒ ⇒ 退出**（别带着半截配置去跑）
if [ ! -s "$OUT" ]; then
  echo "FAIL: 渲染结果 $OUT 为空 ⇒ ⇒ 配置有问题" >&2
  exit 1
fi

echo "INFO: 抓取目标 = ${TARGET}（令牌文件：$([ -r "$TOKEN_FILE" ] && echo 有 || echo 无)）"

# ⚠️ **`PROM_RENDER_ONLY=1` ⇒ ⇒ 只渲染不启动**（自检用）
# ⇒ ⇒ ⇒ 容器里没装 prometheus ⇒ ⇒ ⇒ 本机**验不了**渲染结果
# ⇒ ⇒ ⇒ ⇒ 这个开关让仓库里的单测能跑一遍渲染（见
# ⇒ ⇒ ⇒ ⇒ `pcs-backend/tests/scripts/test_prometheus_entrypoint.py`）。
if [ "${PROM_RENDER_ONLY:-0}" = "1" ]; then
  exit 0
fi

exec /bin/prometheus --config.file="$OUT" "$@"
