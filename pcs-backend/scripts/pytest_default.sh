#!/usr/bin/env bash
# **默认车道**的唯一入口（TODO-319 · 裁决实施批 F · Task 5）。
#
# ## 为什么要有它
#
# 批 E 的默认车道前 3 轮的「绿」里，`test_edit_lock_api.py` 的 **8 个用例**
# 一直 `pytest.skip`（理由 = 真 Redis 没起）⇒ ⇒ ⇒ **那 8 条从来没真跑过**
# ⇒ ⇒ ⇒ Redis 一起来就集体 404 ⇒ ⇒ ⇒ **绿灯不携带信息**。
#
# ⇒ ⇒ ⇒ 默认车道补**同款 fail-closed 闸**（PG 车道那份形状）⇒ ⇒ ⇒
# 但**口径不同**（见下）。
#
# ## 四道闸（缺一条就等于没做）
#
# | 闸 | 判据 | 失败文案要点 |
# |---|---|---|
# | ① 外部服务前置 | `docker compose ps` 里 **redis** 在 running | 「redis 没起 ⇒ 依赖真 Redis 的用例会 skip ⇒ ⇒ ⇒ 绿灯不携带信息」 |
# | ② 收集到 0 | 收集数 > 0 | 「收集到 0 个测试不是通过」 |
# | ③ 墙钟超时 | 默认 2400s | 「挂死 ⇒ 不可判定 ⇒ 判红」 |
# | ④ **skip 预算** | `skipped` 数 ≤ `scripts/default_lane_skip_baseline.txt` | 「skip 数超预算 ⇒ 有用例从『跑过』变成『跳过』」 |
#
# ⚠️ **为什么不是「零 skip」**（PG 车道才是零 skip）—— 默认车道**故意** skip 掉
# 整批 `pg` / `e2e` 用例（`conftest.py::pytest_collection_modifyitems` 的规则 ②
# ⇒ 默认车道零连真 PG）⇒ ⇒ ⇒ 所以默认车道的闸是**预算**（≤ 基线），不是零。
#
# ⚠️ **不许**在这里 `export PCS_TEST_LANE=1` —— 那会让 `pg` / `e2e` 用例也跑
# ⇒ ⇒ ⇒ 默认车道「零连真 PG / 真 Redis 隔离」就没了 ⇒ ⇒ ⇒ **只加闸，不改隔离**。
#
# ⚠️ **deselected ≠ skipped**（那是 marker 过滤掉的）⇒ ⇒ ⇒ 只看**摘要行**。
#
# ## 用法
#
# `bash scripts/pytest_default.sh`
#
# ## 守门测试的覆盖入口（**不是**给人用的第二条路）
#
# - `DEFAULT_COMPOSE_PROJECT` —— 换 compose 项目名（用来模拟「redis 没起」）
# - `DEFAULT_PYTEST_TARGET` —— 换测试选择器（用来模拟「收集到 0 个」）
# - `DEFAULT_LANE_SKIP_BASELINE_FILE` —— 换基线文件（用来模拟「超预算」）
# - `DEFAULT_LANE_TIMEOUT` —— 换墙钟超时
# - `DEFAULT_LANE_TMP_DIR` —— 换输出目录（守门测试**隔离**用 ⇒ 不污染真实车道的 `.tmp/`）
set -euo pipefail

cd "$(dirname "$0")/.."

# compose 文件在**仓库根**（不是 pcs-backend/）⇒ 必须显式 -f。
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/docker-compose.yml"

# ⚠️ **不传 `-p` 时** compose 自己从 compose 文件所在目录推导项目名
#    ⇒ 脚本查的与用户起的是**同一个**项目 ⇒ 仓库换个目录名克隆也不会误判。
if [ -n "${DEFAULT_COMPOSE_PROJECT:-}" ]; then
  COMPOSE_PROJECT_ARGS=(-p "$DEFAULT_COMPOSE_PROJECT")
else
  COMPOSE_PROJECT_ARGS=()
fi

# ① redis 必须起着
# ⚠️ `-p` 可选但**语义必需**：设了它，「redis 没起」这条断言才能被单独触发
#    （守卫测不到它声称的东西）。
if ! docker compose -f "$COMPOSE_FILE" "${COMPOSE_PROJECT_ARGS[@]}" ps --status running \
     | grep -q "redis"; then
  echo "FAIL: redis 没起 ⇒ 依赖真 Redis 的用例会 skip ⇒ ⇒ ⇒ 绿灯不携带信息 ⇒ ⇒ ⇒ 先起 redis" >&2
  echo "      ⇒ docker compose up -d redis" >&2
  exit 1
fi

# 测试选择器（守门测试可覆盖 ⇒ 用来触发「收集到 0 个」那条闸）。
PYTEST_TARGET="${DEFAULT_PYTEST_TARGET:-}"
if [ -n "$PYTEST_TARGET" ]; then
  SELECT_ARGS=("$PYTEST_TARGET")
else
  SELECT_ARGS=()
fi

# ② 收集到的测试数必须 > 0
# ⚠️ pytest 的 `-q --collect-only` 摘要是「N/M tests collected (K deselected)」
#    —— 第一个数才是**选中**的（N）⇒ 取第一个。
collected="$(uv run pytest "${SELECT_ARGS[@]}" --collect-only -q 2>/dev/null \
  | grep -oE '[0-9]+(/[0-9]+)? tests? collected' | head -1 \
  | cut -d/ -f1 | grep -oE '[0-9]+' | head -1 || true)"
if [ "${collected:-0}" -eq 0 ]; then
  echo "FAIL: 收集到 0 个测试（收集到 0 个不是通过）" >&2
  exit 1
fi

# ④ 的预算基线（**只许降不许涨** ⇒ skip 数涨了 = 有用例从「跑过」变成「跳过」）
BASELINE_FILE="${DEFAULT_LANE_SKIP_BASELINE_FILE:-scripts/default_lane_skip_baseline.txt}"
if [ ! -f "$BASELINE_FILE" ]; then
  echo "FAIL: skip 预算基线文件不存在：$BASELINE_FILE" >&2
  exit 1
fi
baseline="$(grep -Eo '^[0-9]+' "$BASELINE_FILE" | head -1 || true)"
if [ -z "$baseline" ]; then
  echo "FAIL: skip 预算基线文件里没有整数：$BASELINE_FILE" >&2
  exit 1
fi

# 正式执行 —— ③ 墙钟超时 + ④ skip 预算
#
# ⚠️ **超时必须变成红灯**（TODO-251 同款）：挂死 ⇒ 「车道绿不绿」**不可判定**
# ⇒ ⇒ ⇒ 默认 2400s（批 E 实测 20:24 ⇒ 2 倍余量）。
DEFAULT_LANE_TIMEOUT="${DEFAULT_LANE_TIMEOUT:-2400}"
# ⚠️ `DEFAULT_LANE_TMP_DIR` —— 守门测试要**隔离**输出目录
#    ⇒ ⇒ ⇒ 否则守门测试里「假 uv」的输出会写进**真实车道的** `.tmp/`
#    ⇒ ⇒ ⇒ （车道中途崩了 ⇒ 日志里躺着的是假数据 ⇒ ⇒ ⇒ 证据被污染）。
TMP_DIR="${DEFAULT_LANE_TMP_DIR:-.tmp}"
mkdir -p "$TMP_DIR"
RUN_LOG="$TMP_DIR/default_lane_run.log"
SKIP_DETAIL="$TMP_DIR/default_lane_skips.txt"

set +e
out="$(timeout --signal=TERM --kill-after=30 "$DEFAULT_LANE_TIMEOUT" \
        uv run pytest "${SELECT_ARGS[@]}" -q -rs 2>&1)"
rc=$?
set -e
printf '%s\n' "$out" > "$RUN_LOG"

# ⚠️ **skip 明细落盘** —— 「多少 passed」看不出「该跑的没跑」⇒ ⇒ ⇒ 明细可查。
# ⚠️ **必须落在任何 `rc` 判定之前**（TODO-324）：原先它在 `rc != 0` 分支**之后**
#    ⇒ ⇒ ⇒ 失败路径（超时 / 车道红 / skip 超预算）落的是**空文件或上一轮残留**
#    ⇒ ⇒ ⇒ 而失败提示恰恰指向它 ⇒ ⇒ ⇒ 「提示指向一份不存在的证据」。
grep -E '^SKIPPED' <<<"$out" > "$SKIP_DETAIL" || true

if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
  echo "FAIL: 默认车道挂死（墙钟超时 ${DEFAULT_LANE_TIMEOUT}s）⇒ ⇒ ⇒ 不可判定 ⇒ ⇒ ⇒ 判红" >&2
  echo "$out"
  exit 1
fi
[ "$rc" -ne 0 ] && { echo "$out"; exit 1; }
echo "$out"

if ! echo "$out" | grep -qE '[1-9][0-9]* passed'; then
  echo "FAIL: 默认车道没有实际执行任何测试（全部 skip？）" >&2
  exit 1
fi

# ④ skip 预算 —— **只看摘要行**（`tail -1`）⇒ 免得用例输出里的 "skipped" 字样误伤。
#    ⚠️ **deselected 不算 skip**（那是 marker 过滤掉的，不是 skip）。
summary="$(echo "$out" | tail -1)"
skipped="$(grep -oE '[0-9]+ skipped' <<<"$summary" | grep -oE '[0-9]+' | head -1 || true)"
skipped="${skipped:-0}"
if [ "$skipped" -gt "$baseline" ]; then
  echo "FAIL: 默认车道 skip 数超预算（$skipped > $baseline）⇒ ⇒ ⇒ 有用例从「跑过」变成「跳过」" >&2
  echo "      ⇒ ⇒ ⇒ 解释它，或改基线 scripts/default_lane_skip_baseline.txt" >&2
  echo "      ⇒ ⇒ ⇒ skip 明细：$SKIP_DETAIL"
  exit 1
fi

echo ""
echo "OK 默认车道：summary = $summary"
echo "   skip 数 = $skipped（预算 $baseline）· 明细：$SKIP_DETAIL"
