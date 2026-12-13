#!/bin/sh
# 一次性写者（compose 的 `migrate` / `seed`）的**容器侧**车道锁。
#
# ## 为什么容器也要抢这把锁（TODO-163）
#
# `scripts/pytest_pg.sh`（PG 车道）与 `scripts/compose_test_stack.sh`（测试栈）
# 都在**宿主侧**抢 `pcs-backend/.tmp/lane.lock` ⇒ ⇒ 同一个库不能并发建 schema。
# ⇒ ⇒ 但**直接** `docker compose run --rm seed` **绕过**宿主脚本
# ⇒ ⇒ ⇒ 那就能与跑着的车道**并发** ⇒ ⇒ ⇒ DDL 互相等锁
# ⇒ ⇒ ⇒ 表现是「**偶发卡住**」（不是报错 ⇒ 极难定位）。
#
# ⇒ ⇒ 本脚本让**容器自己**也抢**同一把锁**（同一路径、同一 inode
# ⇒ ⇒ bind mount 进去 ⇒ ⇒ 宿主与容器**互斥**）⇒ ⇒ ⇒ 洞闭上。
#
# ## ⚠️ `PCS_LANE_LOCK_HELD=1` = 宿主已持锁 ⇒ ⇒ 容器**不再抢**
#
# `compose_test_stack.sh` 自己持锁 ⇒ ⇒ 若容器再抢 ⇒ ⇒ **同锁自锁**
# ⇒ ⇒ ⇒ 必死（`flock -n` 立刻失败）⇒ ⇒ ⇒ 宿主调容器时显式放行。
# ⇒ ⇒ ⇒ 这个开关**只能**由宿主脚本设 ⇒ ⇒ ⇒ 手动设它 = 主动绕过锁
# （与「直接 docker compose run」是同一个洞 ⇒ ⇒ ⇒ 属运维动作 ⇒ ⇒ 文档写明）。
#
# ⚠️ **这个开关必须被 compose 的服务 `environment:` 声明**（评审 #4）——
# 宿主脚本 `PCS_LANE_LOCK_HELD=1 dc run …` 设的是**宿主**环境变量 ⇒ ⇒ ⇒
# Compose **只**把服务 `environment:` 里声明的变量送进容器 ⇒ ⇒ ⇒ 不声明
# ⇒ ⇒ ⇒ 容器**收不到** ⇒ ⇒ ⇒ 容器照抢锁 ⇒ ⇒ ⇒ 与宿主**自锁** ⇒ ⇒ ⇒
# 测试栈第 ② 步就死，还甩锅给「幻影并发车道」。
#
# 用法（compose 里）：
#     command: ["sh", "/app/scripts/compose_lane_lock.sh", "alembic", "upgrade", "head"]
set -eu

#: 锁路径（容器内）⇒ ⇒ 必须与宿主 `${BACKEND_DIR}/.tmp/lane.lock` **同一个文件**
#: ⇒ ⇒ 靠 `./pcs-backend/.tmp` 的**可写**挂载 ⇒ ⇒ 同一个 inode ⇒ ⇒ 互斥成立。
LOCK_FILE="${PCS_LANE_LOCK:-/app/.tmp/lane.lock}"
LOCK_DIR="$(dirname "$LOCK_FILE")"

if [ "${PCS_LANE_LOCK_HELD:-0}" = "1" ]; then
  # ⚠️ 宿主已持锁 ⇒ ⇒ 直接跑（**不**再抢 ⇒ ⇒ 否则同锁自锁）
  exec "$@"
fi

# ⚠️ **目录不可写 ⇒ ⇒ 先说清楚**（评审 #11）—— 全新克隆里 `.tmp/` 不存在 ⇒ ⇒
#    Docker 以 **root** 建 bind mount 源目录 ⇒ ⇒ ⇒ 容器（uid 10001）建不出
#    锁文件 ⇒ ⇒ ⇒ `flock` 报「cannot open lock file: Permission denied」⇒ ⇒ ⇒
#    走**不到**下面那条「另一条车道」提示 ⇒ ⇒ ⇒ 运维只看到一个**权限错**
#    （却以为是自己并发冲突）。
if ! mkdir -p "$LOCK_DIR" 2>/dev/null || [ ! -w "$LOCK_DIR" ]; then
  echo "FAIL: 锁目录 $LOCK_DIR 不可写 ⇒ ⇒ 容器（uid 10001）开不了锁" >&2
  echo "      ⇒ ⇒ 宿主先跑一次：mkdir -p pcs-backend/.tmp && chmod 777 pcs-backend/.tmp" >&2
  exit 1
fi

# ⚠️ **建文件的一方负责放开权限**（评审 #6）—— 容器创建 ⇒ ⇒ 容器是**属主**
# ⇒ ⇒ ⇒ `chmod 666` **一定成功** ⇒ ⇒ ⇒ 宿主随后也能**写**打开
# （⚠️ `flock` 的**独占**锁要求 fd 以**写**方式打开 ⇒ ⇒ ⇒ 只读打开**不行**）。
: > "$LOCK_FILE" 2>/dev/null || true
chmod 666 "$LOCK_FILE" 2>/dev/null || true

# ⚠️ **别用退出码区分「锁冲突」与「命令失败」**（评审 #22）——
#    原来的 `flock -n -E 99` 里，99 会与**被包裹命令自己**的 99 **撞车**
#    ⇒ ⇒ ⇒ 真因（命令失败）被报成「另一条车道在跑」⇒ ⇒ ⇒ 排查方向被带偏。
#    ⇒ ⇒ 改成：**锁挂在 fd 8 上**（`flock -n 8` 拿不到就退出 ⇒ fail-fast）
#    ⇒ ⇒ ⇒ 命令**原样执行** ⇒ ⇒ ⇒ 它的退出码**原样透传**（不需要 `-E`）。
exec 8>"$LOCK_FILE"
if ! flock -n 8; then
  echo "FAIL: 另一条车道（PG 车道 / E2E 车道 / 测试栈）正在跑" >&2
  echo "      ⇒ ⇒ 同一个库不能并发建 schema（锁：$LOCK_FILE）" >&2
  # ⚠️ **报出持锁者**（TODO-237）—— 容器里**可能看不到宿主进程**
  # ⇒ ⇒ ⇒ 看不到时脚本会**如实说**「看不到」⇒ **不猜**。
  sh "$(dirname "$0")/lane_lock_holder.sh" "$LOCK_FILE" >&2 || true
  exit 1
fi

# 锁已在手（fd 8）⇒ ⇒ ⇒ 整段命令期间**一直持锁**⇒ ⇒ ⇒ 命令退出码原样透传。
"$@"
rc=$?
exit "$rc"
