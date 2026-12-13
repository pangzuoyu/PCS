#!/usr/bin/env bash
# 唯一的 PG 车道入口（TODO-099 · 委员会 2026-11-02 裁决 4）。
#
# ⚠️ **不得**在 README/CLAUDE.md 里教「也可以直接 DATABASE_URL=... pytest」——
#    那会重新引入「多条路径做同一件事」的分叉。
#
# 三条 fail-closed 约束（缺一条就等于没做）：
#   ① PG 实例没起 ⇒ FAIL（不是 skip）
#   ② 收集到 0 个 PG 测试 ⇒ FAIL（「收集到 0 个」不是「通过」）
#   ③ 测试被全 skip ⇒ FAIL（PG 起了但没真跑，与没起无法区分）
#
# ⚠️ `pg` marker 的用例平时被 `pytest.skip` 静默跳过 ⇒ 只有走这个脚本才会真跑。
#
# 用法：`bash scripts/pytest_pg.sh`（默认等价于 `pytest -m pg`，但多三道 fail-closed 闸）
set -euo pipefail

cd "$(dirname "$0")/.."

PG_PYTEST_MARK="${PG_PYTEST_MARK:-pg}"
PG_DB_NAME="${PG_DB_NAME:-pcs_pgtest}"
PG_PORT="${PG_PORT:-5433}"

# compose 文件在**仓库根**（不是 pcs-backend/）⇒ 必须显式 -f，
# 否则 `docker compose` 在 pcs-backend/ 下报「no configuration file」。
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/docker-compose.yml"

# ⚠️ **不传 `-p` 时** compose 自己从 compose 文件所在目录推导项目名
#    （= 仓库目录名的小写形式）⇒ 脚本查的与用户 `docker compose --profile pg up -d`
#    起的是**同一个**项目 ⇒ 仓库换个目录名克隆也不会「实例起着却报没起」。
#    需要显式指定时才设 PG_COMPOSE_PROJECT。
if [ -n "${PG_COMPOSE_PROJECT:-}" ]; then
  COMPOSE_PROJECT_ARGS=(-p "$PG_COMPOSE_PROJECT")
else
  COMPOSE_PROJECT_ARGS=()
fi

# ① PG 实例必须起着
# ⚠️ `-p` 可选但**语义必需**：设了它，「PG 没起」这条断言才能被单独触发
#    （守卫测不到它声称的东西）。
if ! docker compose -f "$COMPOSE_FILE" "${COMPOSE_PROJECT_ARGS[@]}" --profile pg ps --status running \
     | grep -q "postgres-pgtest"; then
  echo "FAIL: PG 测试实例未起 ⇒ docker compose --profile pg up -d" >&2
  exit 1
fi

# ⓛ 车道互斥锁（**不是** fail-closed 闸门，是并发保护）
#
# ⚠️ **PG 车道与 E2E 车道共用同一个库**（`pcs_pgtest`）⇒ 各自建隔离 schema
#    ⇒ 并发跑 ⇒ DDL 互相等锁 ⇒ 表现是「**偶发卡住**」而不是报错
#    ⇒ 排查成本极高 ⇒ 「别同时跑」必须是**机制**，不能只是一句叮嘱。
#
# ⚠️ **锁放在这个共享脚本里**（不是各自的薄封装里）⇒
#    ① 一次加锁 ⇒ 两条车道都生效（E2E 车道 exec 进这里 ⇒ 一样被锁）
#    ② 薄封装**不会**自己再抢一次 ⇒ 不会自己锁死自己。
#
# ⚠️ **锁文件在项目内**（不是 `/tmp`）—— P10-B 评审 #15 的第 ② 步：
#    `/tmp` 会被**清理**（tmpfs / 重启）⇒ ⇒ 锁文件的 inode 换新 ⇒ ⇒
#    ⇒ 正在跑的车道的锁**对新来的车道不可见** ⇒ ⇒ 互斥**静默失效**
#    ⇒ ⇒ 放项目内（`.tmp/` 不被清理 ⇒ inode 稳定）。
#    ⚠️ **绝对路径**（`$BACKEND_DIR`）⇒ ⇒ 从任何目录调脚本都锁**同一个**文件。
#    ⚠️ 守门测试用 `PCS_PGTEST_LANE_LOCK` **覆盖**它（见
#    `tests/scripts/test_pytest_pg_gate.py`）⇒ ⇒ 与真车道互不干扰。
BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOCK_FILE="${PCS_PGTEST_LANE_LOCK:-${BACKEND_DIR}/.tmp/lane.lock}"
mkdir -p "$(dirname "$LOCK_FILE")"
# ⚠️ **容器侧也要抢这把锁**（P10-C · T0-2）⇒ ⇒ 容器里的 uid 未必能写这个目录
# ⇒ ⇒ ⇒ 目录与锁文件都放开权限（`.tmp/` 已 gitignore ⇒ ⇒ 只是本机产物）
# ⇒ ⇒ ⇒ 不放开 ⇒ ⇒ 容器建的锁文件宿主改不动 ⇒ ⇒ 宿主脚本**开不了锁**。
# ⚠️ **但 chmod 失败要出声**（评审 #6 / #11）—— 以前是 `|| true`（静默吞掉）
# ⇒ ⇒ ⇒ 后面 `exec 9>` 才炸 ⇒ ⇒ ⇒ 报错与锁**毫无关系**（运维查错方向）。
# ⚠️ **chmod 需要属主** ⇒ ⇒ 容器（uid 10001）建的锁文件 ⇒ ⇒ 宿主
# **chmod 不掉** ⇒ ⇒ ⇒ 只能由**建文件的一方**放开权限（容器侧脚本已做）。
if ! chmod 777 "$(dirname "$LOCK_FILE")" 2>/dev/null; then
  echo "WARN: 锁目录 $(dirname "$LOCK_FILE") 权限放开失败（属主可能是容器 uid 10001）⇒ ⇒ 宿主脚本可能开不了锁" >&2
fi
if ! touch "$LOCK_FILE" 2>/dev/null; then
  echo "WARN: 锁文件 $LOCK_FILE 建不出来 ⇒ ⇒ 请先 mkdir -p pcs-backend/.tmp && chmod 777 pcs-backend/.tmp" >&2
fi
if ! chmod 666 "$LOCK_FILE" 2>/dev/null; then
  echo "WARN: 锁文件 $LOCK_FILE 权限放开失败（属主可能是容器 uid 10001 · 模式 0644）⇒ ⇒ 宿主以**写**方式打开会失败" >&2
fi
# ⚠️ **必须能「写」打开**（评审 #6）—— `flock` 的**独占**锁要求 fd 以写方式
#    打开 ⇒ ⇒ ⇒ 容器建的 0644 锁文件 ⇒ ⇒ 宿主**只读**打开**也不够**
#    ⇒ ⇒ ⇒ 只能由容器侧放开权限（`compose_lane_lock.sh` 里 touch + chmod 666）。
if ! ( exec 9>"$LOCK_FILE" ) 2>/dev/null; then
  echo "FAIL: 锁文件 $LOCK_FILE 打不开（写方式）⇒ ⇒ 它的属主可能是容器 uid 10001（模式 0644）" >&2
  echo "      ⇒ ⇒ 修一次：sudo chmod 666 $LOCK_FILE（或删掉它让宿主重建）" >&2
  exit 1
fi
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "FAIL: 另一条车道（PG 车道 / E2E 车道）正在跑 ⇒ 同一个库不能并发建 schema" >&2
  # ⚠️ **报出持锁者**（TODO-237）—— 只说「另一条车道在跑」⇒ ⇒ ⇒ 不知道**是谁**
  # ⇒ ⇒ ⇒ 排查成本高（「怎么又锁住了？」）⇒ ⇒ ⇒ 打印 PID + 命令行 ⇒ ⇒ ⇒ 一眼看出
  # ⇒ ⇒ ⇒ ⚠️ **只报告，不动手**（绝不自动杀 ⇒ 可能是别人正在跑的车道）。
  sh "$(dirname "$0")/lane_lock_holder.sh" "$LOCK_FILE" >&2 || true
  exit 1
fi

# 口令**只在环境变量里**（不上命令行 —— 会被权限分类器拦，且进 shell 历史）
PG_USER="${POSTGRES_USER:-pcs}"
PG_PASS="${POSTGRES_PASSWORD:-pcs_dev}"
export DATABASE_URL="postgresql+psycopg://${PG_USER}:${PG_PASS}@localhost:${PG_PORT}/${PG_DB_NAME}"
export TEST_DATABASE_URL="$DATABASE_URL"

# ⚠️ **「我在车道里」的标记**（P10-F · 整支评审 I1/I2）——
# 默认车道（`uv run pytest`）有一层「绝不碰开发库 / 真 Redis」的隔离
# ⇒ ⇒ 它由**根 conftest 的 autouse fixture**施加 ⇒ ⇒ 而那个 fixture 对
# `-m pg` / `-m e2e` **同样生效** ⇒ ⇒ 车道自带隔离 schema，却会被那层盖掉：
#   ① 车道里任何走 `get_engine()` 的路径**静默指向 SQLite**（假绿）
#   ② 依赖真 Redis 的用例在**所有**车道都被跳过（覆盖全丢）
# ⇒ ⇒ 判据 = **车道脚本自己导出的**这个变量 ⇒ ⇒ 一处生效、跨车道一致。
export PCS_TEST_LANE=1

# ② 收集到的 PG 测试数必须 > 0
# ⚠️ pytest 的 `-q --collect-only` 摘要是「N/M tests collected (K deselected)」
#    —— 第一个数才是**选中**的（N），第二个是总数（M）⇒ 取第一个。
collected="$(uv run pytest -m "$PG_PYTEST_MARK" --collect-only -q 2>/dev/null \
  | grep -oE '[0-9]+(/[0-9]+)? tests? collected' | head -1 \
  | cut -d/ -f1 | grep -oE '[0-9]+' | head -1 || true)"
if [ "${collected:-0}" -eq 0 ]; then
  echo "FAIL: 收集到 0 个 PG 测试（标记缺失 / 全部 skip）" >&2
  exit 1
fi

# ③ 正式执行；输出里必须有「至少 1 passed」，且**不能有 skip**
#
# ⚠️ **挂墙钟超时**（TODO-251）—— 挂死必须变成**红灯**，不是无限等待。
# ⇒ 起因：Redis 抖动 ⇒ ws 用例的接收（当时无界）永久挂起 ⇒ 整条车道挂死
#   ⇒ ⇒ ⇒ 批末闸门「跑不完」⇒ 「车道绿不绿」**不可判定**。
# ⇒ 这里加的是**兜底**：真正的修法是「接收端有界」（见
#   `tests/api/v1/test_ws_notifications.py::_receive_json_with_timeout`）。
# ⇒ ⚠️ `timeout` 的 TERM 会**连带**杀掉 `uv run` 的 pytest 子进程（实测无残留）
#   ⇒ ⇒ ⇒ 车道不会在超时后留下一个还占着库的孤儿进程。
# ⇒ 正常一轮 **~70s** ⇒ 默认 600s = **8 倍余量** ⇒ 不会误杀。
PG_LANE_TIMEOUT="${PG_LANE_TIMEOUT:-600}"
set +e
out="$(timeout --signal=TERM --kill-after=30 "$PG_LANE_TIMEOUT" \
        uv run pytest -m "$PG_PYTEST_MARK" -q 2>&1)"
rc=$?
set -e
if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
  echo "FAIL: PG 车道挂死（墙钟超时 ${PG_LANE_TIMEOUT}s）⇒ ⇒ ⇒ 不可判定 ⇒ ⇒ ⇒ 判红" >&2
  echo "$out"
  exit 1
fi
[ "$rc" -ne 0 ] && { echo "$out"; exit 1; }
echo "$out"
if ! echo "$out" | grep -qE '[1-9][0-9]* passed'; then
  echo "FAIL: PG 车道没有实际执行任何测试（全部 skip？）" >&2
  exit 1
fi
# ⚠️ **部分 skip 也算假绿**（P10-B 评审 #16 · P1）——
# 原先只要求「≥1 passed」⇒ ⇒「30 条里跑 1 条、29 条被 skip」也是绿的
# ⇒ ⇒ 车道绿灯**不携带信息**（验证机制的失败模式就是假绿）。
# ⇒ ⇒ 只看**摘要行**（`tail -1`）⇒ 免得用例输出里的 "skipped" 字样误伤。
# ⚠️ **deselected 不算 skip**（那是 marker 过滤掉的，不是 skip）。
summary="$(echo "$out" | tail -1)"
if echo "$summary" | grep -qE '[0-9]+ skipped'; then
  echo "FAIL: PG 车道有测试被 skip ⇒ fail-closed（skip 的用例不算「跑过」）: $summary" >&2
  exit 1
fi
