#!/bin/sh
# 打印**持锁者**（PID + 命令行）⇒ 锁冲突时**一眼看出是谁占着**（TODO-237）。
#
# ## 为什么要有它（TODO-237 · 2026-12-13）
#
# 锁被占时，旧文案只说「另一条车道在跑」⇒ ⇒ ⇒ **不告诉你是谁**
# ⇒ ⇒ ⇒ 第一反应是「怎么又锁住了？」⇒ ⇒ ⇒ **诊断成本高**
# （`.wolf/cerebrum.md` 里那条「**残留进程会占住车道锁 ⇒ 几天都起不来**」
# 就是这么攒出来的 —— 排查「谁占着」比「怎么占着」贵得多）。
#
# ## ⚠️ 口径：**只报告，不动手**
#
# ⚠️⚠️ **绝不自动杀占锁进程** —— 那可能是**别人正在跑的**车道
# ⇒ ⇒ ⇒ 属**危险动作** ⇒ ⇒ ⇒ 必须「**报错让人判**」（TODO-237 明写）。
# ⇒ ⇒ ⇒ 本脚本**只读** `/proc` 与 `lslocks`/`fuser`/`lsof` ⇒ ⇒ ⇒ 零副作用。
#
# ## 怎么找持锁者
#
# ① `lslocks` —— **唯一知道「flock 锁」的**工具 ⇒ ⇒ ⇒ **首选**
#    （`fuser` / `lsof` / `/proc` 只能看出「**打开着这个文件**」⇒ ⇒ ⇒
#    **抢锁失败的 contender 也算**（它 `exec 9>` 打开了锁文件却**没拿到锁**）
#    ⇒ ⇒ ⇒ 报出来是**假持锁者** ⇒ ⇒ ⇒ 害人去杀无辜进程）
# ② `fuser <file>`（没装 `lslocks` 时）
# ③ `lsof -t <file>`
# ④ 扫 `/proc/*/fd`（容器里前两者可能都没装）
#
# ⚠️ **容器里的可见性有限**：容器只能看到**自己命名空间内**的进程
# ⇒ ⇒ ⇒ 持锁者若是**宿主**进程 ⇒ **看不到** ⇒ ⇒ ⇒ 这时如实说「看不到」，
# **不猜**。
#
# 用法：`lane_lock_holder.sh <锁文件路径>`
# 退出码：0 = 找到了至少一个持锁者；1 = 没找到（**不是**错误）。

set -u

LOCK_FILE="${1:-}"
if [ -z "$LOCK_FILE" ]; then
  echo "用法：$0 <锁文件路径>" >&2
  exit 1
fi

#: 锁文件的**绝对路径**（`/proc/*/fd` 的 readlink 给的是绝对路径 ⇒ 要对齐）
ABS_LOCK="$(cd "$(dirname "$LOCK_FILE")" 2>/dev/null && pwd)/$(basename "$LOCK_FILE")"

#: **自己**不算持锁者（报告自己 ⇒ 误导）
SELF_PID="$$"

#: 候选 PID 集合
pids=""
method=""

# ① `lslocks` —— 真正的 flock 持锁者（`flock -n` 失败的那个 contender **不在**里面）
if command -v lslocks >/dev/null 2>&1; then
  pids="$(lslocks -n -o PID,PATH 2>/dev/null \
          | awk -v lock="$ABS_LOCK" '$2 == lock { print $1 }' | tr '\n' ' ')"
  [ -n "$(echo "$pids" | tr -d ' \n')" ] && method="lslocks"
fi

# ② ③ ④ 兜底（`lslocks` 没找到 ⇒ 才退到「打开着这个文件」的粗口径）
if [ -z "$(echo "$pids" | tr -d ' \n')" ]; then
  method="fuser/lsof//proc（粗口径：只知『打开着这个文件』）"
  if command -v fuser >/dev/null 2>&1; then
    pids="$(fuser "$ABS_LOCK" 2>/dev/null | tr ' ' '\n' | grep -E '^[0-9]+$' || true)"
  fi
  if [ -z "$pids" ] && command -v lsof >/dev/null 2>&1; then
    pids="$(lsof -t "$ABS_LOCK" 2>/dev/null | grep -E '^[0-9]+$' || true)"
  fi
  # ④ 只在 fuser / lsof 都没装时兜底；两者都在且已返回空 ⇒ 已确认没人打开锁文件
  if [ -z "$pids" ] && ! command -v fuser >/dev/null 2>&1 && ! command -v lsof >/dev/null 2>&1; then
    for fd in /proc/[0-9]*/fd/*; do
      [ -e "$fd" ] || continue
      target="$(readlink "$fd" 2>/dev/null || true)"
      [ "$target" = "$ABS_LOCK" ] || continue
      pid="$(echo "$fd" | cut -d/ -f3)"
      echo "$pid"
    done > "/tmp/.lane_lock_pids.$$"
    pids="$(sort -u "/tmp/.lane_lock_pids.$$" | tr '\n' ' ')"
    rm -f "/tmp/.lane_lock_pids.$$"
  fi
  pids="$(echo "$pids" | tr '\n' ' ')"
fi

# ⇒ ⇒ ⇒ 剔掉**自己**
pids="$(echo "$pids" | tr ' ' '\n' | grep -E '^[0-9]+$' | grep -v "^${SELF_PID}\$" | tr '\n' ' ')"

if [ -z "$(echo "$pids" | tr -d ' \n')" ]; then
  echo "      ⇒ ⇒ **看不到持锁者**（本进程命名空间里没有锁住这个文件的进程）" >&2
  echo "      ⇒ ⇒ 若是**容器**侧报的 ⇒ 持锁者可能是**宿主**进程 ⇒ ⇒ ⇒ 宿主上跑：" >&2
  echo "      ⇒ ⇒   lslocks | grep $(basename "$ABS_LOCK")    # 或   fuser -v $ABS_LOCK" >&2
  exit 1
fi

echo "      ⇒ ⇒ **持锁者**（下面这些进程**真的锁着**这个锁文件 · 口径=$method）：" >&2
for pid in $pids; do
  cmd="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  [ -n "$cmd" ] || cmd="（读不到命令行 · 进程可能已退出）"
  echo "      ⇒ ⇒   PID $pid : $cmd" >&2
done
echo "      ⇒ ⇒ ⚠️ **不要自动杀它** —— 可能是**别人正在跑的**车道 ⇒ ⇒ ⇒ 确认没人用再手工结束" >&2
exit 0
