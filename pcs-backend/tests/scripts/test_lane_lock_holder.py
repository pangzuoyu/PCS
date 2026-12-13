"""车道锁**冲突时报出持锁者**（TODO-237）。

## 这条测试在钉什么

锁被占时，旧文案只说「另一条车道在跑」⇒ ⇒ ⇒ **不告诉你是谁**
⇒ ⇒ ⇒ 第一反应是「怎么又锁住了？」⇒ ⇒ ⇒ **诊断成本高**
⇒ ⇒ ⇒ `.wolf/cerebrum.md` 里那条「**残留进程会占住车道锁 ⇒ 几天都起不来**」
就是这么攒出来的。

⇒ ⇒ ⇒ 锁冲突时**打印持锁者的 PID + 命令行** ⇒ ⇒ ⇒ 一眼看出是谁。

## ⚠️ 口径：**只报告，不动手**

⚠️⚠️ **绝不自动杀占锁进程** —— 那可能是**别人正在跑的**车道
⇒ ⇒ ⇒ 属**危险动作** ⇒ ⇒ ⇒ 必须「**报错让人判**」（TODO-237 明写）。
⇒ ⇒ ⇒ 本文件**只断「报出来了」**，**不**给任何「自动清理」的行为开口子。
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
HOLDER_SCRIPT = BACKEND / "scripts" / "lane_lock_holder.sh"

#: 四个**抢这把锁**的脚本 ⇒ ⇒ ⇒ 冲突时**都要**报持锁者。
LOCK_TAKERS = [
    "scripts/pytest_pg.sh",
    "scripts/serve_e2e_backend.sh",
    "scripts/compose_test_stack.sh",
    "scripts/compose_lane_lock.sh",
]


@pytest.fixture
def held_lock(tmp_path):
    """一把**真的被占着**的锁（占锁进程 = `flock` 自己 ⇒ PID 已知）。"""
    lock_file = tmp_path / "lane.lock"
    holder = subprocess.Popen(
        ["flock", "-n", str(lock_file), "sleep", "30"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            probe = subprocess.run(
                ["flock", "-n", str(lock_file), "true"],
                capture_output=True,
                text=True,
            )
            if probe.returncode != 0:
                break
            time.sleep(0.1)
        else:  # pragma: no cover — 环境异常
            pytest.fail("占锁进程没拿到锁 ⇒ 测不了")
        yield lock_file, holder.pid
    finally:
        holder.terminate()
        holder.wait(timeout=10)


def test_持锁者脚本报出占用者的PID与命令行(held_lock):
    """⚠️ **报出 PID + 命令行** ⇒ ⇒ ⇒ 一眼看出是谁占着。"""
    lock_file, pid = held_lock
    r = subprocess.run(
        ["sh", str(HOLDER_SCRIPT), str(lock_file)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = r.stdout + r.stderr
    assert str(pid) in out, (
        f"持锁者的 PID（{pid}）没被报出来 ⇒ ⇒ ⇒ 仍然不知道是谁占着：\n{out}"
    )
    assert "持锁者" in out, f"文案里没有「持锁者」：\n{out}"


def test_持锁者脚本在没人占锁时如实说看不到(tmp_path):
    """⚠️ **没人占 ⇒ 如实说「看不到」** ⇒ ⇒ ⇒ **不猜**。"""
    lock_file = tmp_path / "lane.lock"
    lock_file.touch()
    r = subprocess.run(
        ["sh", str(HOLDER_SCRIPT), str(lock_file)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = r.stdout + r.stderr
    assert "看不到持锁者" in out, f"没人占锁时不该报出持锁者：\n{out}"


def test_持锁者脚本不杀任何进程(held_lock):
    """⚠️⚠️ **绝不自动杀占锁进程** —— 可能是**别人正在跑的**车道。"""
    lock_file, pid = held_lock
    subprocess.run(
        ["sh", str(HOLDER_SCRIPT), str(lock_file)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    # ⇒ 占锁进程**必须还活着**
    assert Path(f"/proc/{pid}").exists(), (
        "持锁者脚本把占锁进程**杀了** ⇒ ⇒ ⇒ 危险动作 ⇒ ⇒ ⇒ 那是别人正在跑的车道"
    )


@pytest.mark.parametrize("rel", LOCK_TAKERS)
def test_每个抢锁脚本在冲突时都报持锁者(rel):
    """⚠️ **四个抢锁点都要报** ⇒ ⇒ ⇒ 漏一个 = 漏一条诊断路径。"""
    body = (BACKEND / rel).read_text(encoding="utf-8")
    assert "lane_lock_holder.sh" in body, (
        f"{rel} 在锁冲突时**不报持锁者** ⇒ ⇒ ⇒ 仍然只知道「另一条车道在跑」"
    )
    # ⇒ ⇒ ⇒ 必须在 `flock -n` **之后**调用（冲突分支）⇒ ⇒ ⇒ 顺序不能反
    assert body.index("flock -n") < body.index("lane_lock_holder.sh"), (
        f"{rel} 在**抢锁之前**就调持锁者脚本 ⇒ ⇒ ⇒ 那是抢到锁时的路径 ⇒ ⇒ ⇒ 无效"
    )


def test_持锁者脚本在宿主上可用():
    """⚠️ 脚本必须**可执行**（否则四个调用点全是空转）。"""
    assert HOLDER_SCRIPT.exists()
    assert os.access(HOLDER_SCRIPT, os.X_OK), (
        "lane_lock_holder.sh 不可执行 ⇒ ⇒ ⇒ 四个调用点全是空转"
    )
