#!/usr/bin/env bash
# 告警规则的**可执行断言**（P10-F · F5-T1 · 2026-12-01）
#
# ## 为什么要有这个脚本
#
# 「告警规则写了六条」**不等于**「它们该响的时候会响」⇒ ⇒ ⇒
# 规则里一个表达式写错 ⇒ ⇒ ⇒ 线上**静默失灵** ⇒ ⇒ ⇒ 而那正是最需要它响的时候。
#
# ⇒ ⇒ ⇒ 本脚本用 **`promtool`**（Prometheus 自带的规则测试器）做两件事：
# ① `promtool check rules` ⇒ 语法/表达式**合法性**
# ② `promtool test rules`  ⇒ ⇒ ⇒ **合成输入序列** ⇒ ⇒ ⇒ 断言
#    「某条告警在第几分钟应该 firing / 应该消失」
#
# ## ⚠️ 为什么 promtool 只在容器里
#
# 宿主**没装** prometheus/promtool ⇒ ⇒ ⇒ ⇒ 而 `prom/prometheus` 镜像**自带**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 所以走 `docker run --entrypoint promtool`（**不碰运行中的监控栈**）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ## 用法
#
#     bash scripts/check_alert_rules.sh            # 退出码 0 = 规则会按预期响
#
# ⚠️ **需要 docker** ⇒ ⇒ ⇒ 没 docker ⇒ ⇒ ⇒ **非零退出**（不是「跳过」
# ⇒ ⇒ ⇒ ⇒ ⇒ 「跳过」与「没验过」不可区分 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒）。
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPO_ROOT="$(cd "${BACKEND_DIR}/.." && pwd)"
DEPLOY_DIR="${REPO_ROOT}/deploy/prometheus"
IMAGE="${PCS_PROM_IMAGE:-prom/prometheus:v3.5.0}"

if ! command -v docker >/dev/null 2>&1; then
  echo "FAIL: 没有 docker ⇒ ⇒ ⇒ 跑不了 promtool（promtool 只在镜像里）" >&2
  exit 1
fi

if [[ ! -f "${DEPLOY_DIR}/rules.yml" || ! -f "${DEPLOY_DIR}/rules.test.yml" ]]; then
  echo "FAIL: 缺 ${DEPLOY_DIR}/rules.yml 或 rules.test.yml" >&2
  exit 1
fi

echo "=== ① 规则语法检查（promtool check rules）"
docker run --rm --entrypoint promtool -v "${DEPLOY_DIR}:/w:ro" "${IMAGE}" \
  check rules /w/rules.yml

echo ""
echo "=== ② 告警行为断言（promtool test rules）"
docker run --rm --entrypoint promtool -v "${DEPLOY_DIR}:/w:ro" "${IMAGE}" \
  test rules /w/rules.test.yml

echo ""
echo "[OK] 告警规则：语法合法 + 六条规则的触发/恢复行为都符合预期"
