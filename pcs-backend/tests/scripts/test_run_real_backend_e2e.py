"""真后端 Playwright 车道**一条脚本**跑完五步（TODO-235）。

## 这条测试在钉什么

真后端通道以前**散在 README 的一段 bash 里** ⇒ ⇒ ⇒ 复现要靠人记得
**五件事同时对**（起库 / 迁移 / 种子 / 起后端 / 跑车道）⇒ ⇒ ⇒ 少一件
⇒ 「登录失败」或「表格永远没行」⇒ ⇒ ⇒ **极难定位**
⇒ ⇒ ⇒ 而且**每个重建过 `pcs_pgtest` 的人都要重新发现一遍**
⇒ ⇒ ⇒ 真后端车道**第一次跑必然红** ⇒ ⇒ ⇒ 红的原因**与环境无关**
⇒ ⇒ ⇒ **极易被误判成「上一批改坏了」**。

⇒ ⇒ ⇒ 守卫：**五步**必须**在同一条脚本里**，且**顺序固定**。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
SCRIPT = BACKEND / "scripts" / "run_real_backend_e2e.sh"


def _body() -> str:
    """**去掉注释行**的正文 —— 守卫要看的是「**代码**干了什么」
    ⇒ ⇒ ⇒ 不是「注释里提到了什么」（否则改个注释就红/就绿 ⇒ ⇒ ⇒ 假信号）。"""
    lines = SCRIPT.read_text(encoding="utf-8").splitlines()
    return "\n".join(ln for ln in lines if not ln.lstrip().startswith("#"))


def test_脚本存在且可执行():
    """⚠️ 不可执行 ⇒ 「一条入口」这句话是假的（调用点全是空转）。"""
    assert SCRIPT.exists(), "run_real_backend_e2e.sh 不存在 ⇒ 没有单入口"
    assert os.access(SCRIPT, os.X_OK), (
        "run_real_backend_e2e.sh 不可执行 ⇒ ⇒ ⇒ 调用者跑不起来"
    )


def test_脚本语法正确():
    """⚠️ 语法错 ⇒ 入口**当场炸**⇒ ⇒ ⇒ 复现者先卡在 shell 语法上。"""
    r = subprocess.run(
        ["bash", "-n", str(SCRIPT)], capture_output=True, text=True, timeout=30
    )
    assert r.returncode == 0, f"语法错：\n{r.stderr}"


def test_五步都在这条脚本里():
    """⚠️ **五步缺一不可** ⇒ ⇒ ⇒ 少一步 ⇒ ⇒ ⇒ 复现者还得自己补。"""
    body = _body()
    for needle, why in [
        ("scripts/compose_test_stack.sh", "① 起库 → 迁移 → 灌种子 → 直查"),
        ("scripts/serve_e2e_backend.sh", "② 起后端"),
        ("npm run e2e:real", "③ 跑真后端 Playwright 车道"),
        ("/api/v1/health", "② 等后端就绪（不许「跑到一半才炸」）"),
    ]:
        assert needle in body, f"单入口里**没有**「{why}」（找 `{needle}`）"


def test_五步的顺序固定():
    """⚠️ **顺序错 ⇒ 必错**：种子没灌就起后端 ⇒ 表格永远没行 ⇒ 假绿。"""
    body = _body()
    i_stack = body.index("compose_test_stack.sh")
    i_serve = body.index("serve_e2e_backend.sh")
    i_play = body.index("npm run e2e:real")
    assert i_stack < i_serve < i_play, (
        f"顺序错了（stack={i_stack} serve={i_serve} playwright={i_play}）"
        "⇒ ⇒ ⇒ 必须是「起库+种子 → 起后端 → 跑车道」"
    )


def test_后端就绪判据在跑车道之前():
    """⚠️ 没等就绪 ⇒ 车道在前端侧**打到还没起来的后端**⇒ ⇒ ⇒ 报「登录失败」。"""
    body = _body()
    assert body.index("/api/v1/health") < body.index("npm run e2e:real"), (
        "就绪判据在跑车道**之后**⇒ ⇒ ⇒ 车道会打到还没起来的后端"
    )


def test_收尾只结束自己起的后端():
    """⚠️⚠️ **只 kill 自己起的那个 PID** ⇒ ⇒ ⇒ 绝不碰别人的车道
    （TODO-237 的口径：不自动杀占锁进程 —— 那是别人正在跑的车道）。"""
    body = _body()
    assert "trap cleanup EXIT" in body, "没有收尾 ⇒ 后端会**一直占着车道锁**"
    assert 'kill "$backend_pid"' in body, "收尾没有结束自己起的后端 ⇒ 锁不释放"
    # ⇒ ⇒ ⇒ **禁止**按模式批量杀（pkill / killall / kill $(pgrep …)）
    for forbidden in ("pkill", "killall", "pgrep"):
        assert forbidden not in body, (
            f"收尾里出现了 `{forbidden}` ⇒ ⇒ ⇒ 会**误杀别人的车道**"
        )


def test_不碰_pytest_e2e_那条车道():
    """⚠️ **后端整个生命周期占着车道锁** ⇒ ⇒ ⇒ 与 E2E 车道**互斥**
    ⇒ ⇒ ⇒ 放同一条脚本里 ⇒ ⇒ ⇒ **自锁** ⇒ ⇒ ⇒ 必得分两段。"""
    body = _body()
    assert "pytest_e2e.sh" not in body, (
        "单入口里调了 `pytest_e2e.sh` ⇒ ⇒ ⇒ 与自己起的后端**自锁**"
    )
