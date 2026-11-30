"""注释覆盖率闸门脚本的守卫（P10-E · E3 · SPEC §3.2.6）。

## 本文件断什么

1. ⚠️ **阈值与核心目录的「唯一真相源」= `pyproject.toml` 的 `[tool.interrogate]`**
   ⇒ ⇒ ⇒ 脚本**读它** ⇒ ⇒ ⇒ 改 pyproject ⇒ ⇒ ⇒ 脚本自动跟着变
   ⇒ ⇒ ⇒ （脚本里**不许**再抄一份阈值 ⇒ ⇒ ⇒ 否则两处会漂）
2. ⚠️ **核心目录必须都存在** ⇒ ⇒ ⇒ 目录改名 ⇒ ⇒ ⇒ 这里**红**
   （SPEC 写的 `app/modules` 在本仓**不存在** ⇒ ⇒ ⇒ 偏离 **D-E1** 已登记）
3. ⚠️ **工具缺失 ⇒ ⇒ ⇒ fail-closed** ⇒ ⇒ ⇒ 「守门没跑」**不等于**「通过」
   ⇒ ⇒ ⇒ 那正是 `alembic check` 那次的教训（守门被「DB 落后 head」堵住
   ⇒ ⇒ ⇒ ⇒ ⇒ 于是有漂移也照样绿）
4. ⚠️ **覆盖率低于阈值 ⇒ ⇒ ⇒ 退出码非 0** ⇒ ⇒ ⇒ 且消息里点名那个 gate
"""
from __future__ import annotations

import pytest

from scripts import check_docstring_coverage as gate


def test_threshold_and_core_dirs_come_from_pyproject() -> None:
    """⚠️ **唯一真相源 = pyproject** ⇒ ⇒ ⇒ 脚本里不许抄第二份。"""
    config = gate._interrogate_config()
    assert config, "pyproject 里缺 `[tool.interrogate]` ⇒ ⇒ ⇒ 闸门没有真相源"
    assert gate._fail_under(config) == config.get("fail-under", 50)
    assert gate._core_dirs(config) == tuple(config["core-paths"])


def test_the_configured_core_dirs_all_exist() -> None:
    """⚠️ **核心目录必须都在** ⇒ ⇒ ⇒ 目录改名 ⇒ ⇒ ⇒ 这里红（不是静默少跑一个）。"""
    config = gate._interrogate_config()
    for rel in gate._core_dirs(config):
        assert (gate.BACKEND_DIR / rel).is_dir(), (
            f"核心目录 {rel} 不存在 ⇒ ⇒ ⇒ 闸门会**静默少跑**它 ⇒ ⇒ ⇒ "
            f"⇒ ⇒ 覆盖率被稀释 ⇒ ⇒ ⇒ ⇒ 偏离 D-E1 的清单要同步改"
        )


def test_fail_under_is_at_least_the_spec_threshold() -> None:
    """⚠️ SPEC 要求 **≥50** ⇒ ⇒ ⇒ 阈值不许被调低到 50 以下。"""
    assert gate._fail_under(gate._interrogate_config()) >= 50


def test_a_failing_gate_returns_non_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """⚠️ **任一 gate 没过 ⇒ ⇒ ⇒ 退出码非 0**（且消息点名那个 gate）。"""
    calls: list[list[str]] = []

    def _fake_run_capture(argv, *, cwd=None, timeout=1800):  # noqa: ANN001, ANN202
        calls.append(list(argv))
        label = "全仓库" if "app" == argv[-1] else "核心模块"
        if label == "全仓库":
            return 1, "RESULT: FAILED (minimum: 50.0%, actual: 10.0%)"
        return 0, "RESULT: PASSED (minimum: 50.0%, actual: 92.3%)"

    monkeypatch.setattr(gate, "run_capture", _fake_run_capture)
    rc = gate.main([])
    assert rc == 1
    # ⇒ ⇒ ⇒ 两个 gate 都**跑了**（不是一个过了就当全过）
    assert len(calls) == 2


def test_a_missing_tool_is_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """⚠️⚠️ **工具缺失 ⇒ ⇒ ⇒ fail-closed**（不是「跳过」）。

    ⇒ ⇒ ⇒ `run_capture` 对不存在的命令返回 **127** ⇒ ⇒ ⇒ 脚本必须判它为失败
    ⇒ ⇒ ⇒ ⇒ 否则「闸门没跑」会被报成「通过」。
    """
    monkeypatch.setattr(
        gate, "run_capture", lambda *a, **k: (127, "命令不存在：uv")
    )
    assert gate.main([]) == 1


def test_both_gates_pass_returns_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """⚠️ **两个 gate 都过 ⇒ ⇒ ⇒ 退出码 0**。"""
    monkeypatch.setattr(
        gate,
        "run_capture",
        lambda *a, **k: (0, "RESULT: PASSED (minimum: 50.0%, actual: 92.9%)"),
    )
    assert gate.main([]) == 0
