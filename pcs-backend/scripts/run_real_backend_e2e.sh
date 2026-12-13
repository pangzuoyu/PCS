#!/usr/bin/env bash
# 真后端 Playwright 车道 —— **一条脚本**跑完五步（TODO-235）。
#
# ## 为什么要有它（TODO-235 · 2026-12-13）
#
# 真后端通道以前**散在 README 的一段 bash 里** ⇒ ⇒ ⇒ 复现要靠人记得
# **五件事同时对**：
#
#   ① 起库（`postgres-pgtest` · 宿主 5433）
#   ② 迁移（`alembic upgrade head`）
#   ③ 灌种子（`seed_e2e_data.py` + `seed_e2e_flows.py`）
#   ④ 起后端（`serve_e2e_backend.sh` · 端口 8001 · mock 登录双闸）
#   ⑤ 跑真后端 Playwright 车道（`--project=real-backend` · 端口 5174）
#
# ⇒ 少任何一件 ⇒ 症状是「登录失败」或「表格永远没行」⇒ ⇒ ⇒ **极难定位**
# ⇒ ⇒ ⇒ 而且「每个重建过 `pcs_pgtest` 的人都要重新发现一遍」⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ **真后端车道第一次跑必然红** ⇒ ⇒ ⇒ 红的原因**与环境无关**
# ⇒ ⇒ ⇒ **极易被误判成「上一批改坏了」**。
#
# ⇒ ⇒ ⇒ 本脚本**把五步串成一条** ⇒ ⇒ ⇒ 一个入口 ⇒ ⇒ ⇒ 不用记。
#
# ## 用法
#
# ```bash
# cd pcs-backend && bash scripts/run_real_backend_e2e.sh
# ```
#
# ⚠️ **只做「真后端通道」**（Playwright）⇒ ⇒ ⇒ **不碰** `pytest_e2e.sh`
# 那条车道（后端**占着车道锁** ⇒ ⇒ ⇒ 两条**互斥** ⇒ ⇒ ⇒ 必得分两段）。
#
# ⚠️ **口令走环境变量**（`POSTGRES_PASSWORD`）⇒ 不写进命令行（不进 shell
# 历史、不被权限分类器拦）。
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPO_ROOT="$(cd "$BACKEND_DIR/.." && pwd)"
FRONTEND_DIR="$REPO_ROOT/pcs-frontend"

BACKEND_PORT="${BACKEND_PORT:-8001}"
REAL_FRONTEND_PORT="${REAL_FRONTEND_PORT:-5174}"
#: 后端就绪的等待上限（秒）⇒ ⇒ ⇒ 起后端要装依赖 ⇒ 慢 ⇒ ⇒ ⇒ 放宽
READY_TIMEOUT="${READY_TIMEOUT:-180}"

backend_pid=""

cleanup() {
  # ⚠️ **只结束「自己起的」后端** ⇒ ⇒ ⇒ 绝不碰别人的车道
  # （TODO-237 的口径：**不自动杀占锁进程** —— 那是别人正在跑的车道）
  if [ -n "$backend_pid" ] && kill -0 "$backend_pid" 2>/dev/null; then
    echo "==> 收尾：结束自己起的后端（PID $backend_pid）" >&2
    kill "$backend_pid" 2>/dev/null || true
    wait "$backend_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "==> ① 起库 → 迁移 → 灌种子 → 直查（compose_test_stack.sh）" >&2
bash "$BACKEND_DIR/scripts/compose_test_stack.sh"

echo "==> ② 起后端（serve_e2e_backend.sh · 端口 $BACKEND_PORT）" >&2
# ⚠️ **后台起** ⇒ ⇒ ⇒ 本脚本才能接着跑 Playwright
# ⚠️ `serve_e2e_backend.sh` 末尾是 `exec uvicorn` ⇒ ⇒ ⇒ `$!` **就是** uvicorn
#    的 PID ⇒ ⇒ ⇒ 收尾时 kill 它 ⇒ ⇒ ⇒ **锁随之释放**（fd 关闭）
bash "$BACKEND_DIR/scripts/serve_e2e_backend.sh" &
backend_pid=$!

echo "==> 等后端就绪（最多 ${READY_TIMEOUT}s）" >&2
ready=0
deadline=$(( $(date +%s) + READY_TIMEOUT ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  if ! kill -0 "$backend_pid" 2>/dev/null; then
    echo "FAIL: 后端进程退了（PID $backend_pid）⇒ ⇒ ⇒ 看上面的日志" >&2
    exit 1
  fi
  # ⇒ ⇒ ⇒ 就绪判据 = **`/api/v1/health` 返回 200** ⇒ ⇒ ⇒ 顺带证明
  #    「后端连得上库」⇒ ⇒ ⇒ 起服没到位时不会「跑到一半才炸」
  code="$(curl -s -o /dev/null -w '%{http_code}' \
          "http://127.0.0.1:${BACKEND_PORT}/api/v1/health" 2>/dev/null || true)"
  if [ "$code" = "200" ]; then
    ready=1
    break
  fi
  sleep 2
done
if [ "$ready" -ne 1 ]; then
  echo "FAIL: 后端 ${READY_TIMEOUT}s 内没就绪（http://127.0.0.1:${BACKEND_PORT}/api/v1/health 不通）" >&2
  exit 1
fi
echo "==> 后端就绪 ✓" >&2

echo "==> ③ 跑真后端 Playwright 车道（--project=real-backend）" >&2
cd "$FRONTEND_DIR"
# ⚠️ **端口要成对**（`playwright.config.ts` 的 webServer env）：
#    前端 5174 ⇒ 代理到 `VITE_API_PROXY_TARGET` ⇒ 那个后端在 8001
VITE_API_PROXY_TARGET="http://127.0.0.1:${BACKEND_PORT}" \
VITE_PROJECT_ID="${VITE_PROJECT_ID:-2488b011-14fc-584b-966e-1e2dfaeb9eb7}" \
  npm run e2e:real

echo "==> 真后端车道完成 ✓" >&2
