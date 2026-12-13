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
# ⇒ ⇒ ⇒ 本脚本**只读** `/proc` 与 `fuser`/`lsof` ⇒ ⇒ ⇒ 零副作用。
#
# ## 怎么找持锁者
#
# ① `fuser <file>`（最省事）⇒ ② `lsof -t <file>` ⇒ ③ 扫 `/proc/*/fd`
#    （前两者可能**没装** ⇒ 容器（alpine）里就没有）。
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

pids=""
if command -v fuser >/dev/null 2>&1; then
  pids="$(fuser "$ABS_LOCK" 2>/dev/null | tr ' ' '\n' | grep -E '^[0-9]+$' || true)"
fi
if [ -z "$pids" ] && command -v lsof >/dev/null 2>&1; then
  pids="$(lsof -t "$ABS_LOCK" 2>/dev/null | grep -E '^[0-9]+$' || true)"
fi
if [ -z "$pids" ]; then
  # ⇒ ⇒ 扫 `/proc/*/fd`（`fuser` / `lsof` 都没装时的兜底）
  for fd in /proc/[0-9]*/fd/*; do
    [ -e "$fd" ] || continue
    target="$(readlink "$fd" 2>/dev/null || true)"
    [ "$target" = "$ABS_LOCK" ] || continue
    pid="$(echo "$fd" | cut -d/ -f3)"
    echo "$pid"
  done > /tmp/.lane_lock_pids.$$
  pids="$(sort -u /tmp/.lane_lock_pids.$$ | tr '\n' ' ')"
  rm -f /tmp/.lane_lock_pids.$$
fi

if [ -z "$(echo "$pids" | tr -d ' \n')" ]; then
  echo "      ⇒ ⇒ **看不到持锁者**（本进程命名空间里没有打开这个锁文件的进程）" >&2
  echo "      ⇒ ⇒ 若是**容器**侧报的 ⇒ 持锁者可能是**宿主**进程 ⇒ ⇒ ⇒ 宿主上跑：" >&2
  echo "      ⇒ ⇒   fuser -v $ABS_LOCK    # 或   lsof $ABS_LOCK" >&2
  exit 1
fi

echo "      ⇒ ⇒ **持锁者**（下面这些进程开着这个锁文件）：" >&2
for pid in $pids; do
  cmd="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  [ -n "$cmd" ] || cmd="（读不到命令行 · 进程可能已退出）"
  echo "      ⇒ ⇒   PID $pid : $cmd" >&2
done
echo "      ⇒ ⇒ ⚠️ **不要自动杀它** —— 可能是**别人正在跑的**车道 ⇒ ⇒ ⇒ 确认没人用再手工结束" >&2
exit 0
