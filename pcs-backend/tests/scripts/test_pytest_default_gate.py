"""`scripts/pytest_default.sh` 的 fail-closed 行为（TODO-319 · 裁决实施批 F · Task 5）。

## 为什么这个文件存在

「一键脚本」如果没有**强制力**，等于没有 —— 没人跑就等于没做
（同 `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md`）。

⚠️ **默认车道的闸与 PG 车道不同**：PG 车道是「**零 skip**」⇒ 默认车道是
「**skip 预算**」（≤ 基线）—— 因为默认车道**故意** skip 掉整批 `pg` / `e2e`
用例（`conftest.py::pytest_collection_modifyitems` 的规则 ② ⇒ 零连真 PG）。

## 四道闸分别被哪条用例钉住

| 闸 | 用例 |
|---|---|
| ① redis 没起 ⇒ 红灯 | `test_fails_when_redis_is_not_running` |
| ② 收集到 0 个 ⇒ 红灯 | `test_fails_when_zero_tests_are_collected` |
| ③ 墙钟超时 ⇒ 红灯 | `test_fails_on_wall_clock_timeout` |
| ④ skip 超预算 ⇒ 红灯 | `test_fails_when_skip_count_exceeds_budget` |
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from tests.scripts.lane_script_body import lane_script_body

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "pytest_default.sh"
BASELINE = Path(__file__).resolve().parents[2] / "scripts" / "default_lane_skip_baseline.txt"


def _fake_bin(tmp_path: Path, *, uv_body: str | None = None) -> str:
    """造一组**假 docker / uv**（PATH 前置）⇒ 让脚本走到**指定**的那道闸。

    ⚠️ **必须**这样造：不顶掉 ① 的话，脚本会在「redis 没起」那步就退出
    ⇒ ⇒ ⇒ 测的根本不是它声称的那条闸
    （`guard-test-fooled-by-lying-comment` 同款病）。
    """
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "docker").write_text("#!/bin/sh\necho 'pcs-redis-1 running'\nexit 0\n")
    (fake / "docker").chmod(0o755)
    if uv_body is not None:
        (fake / "uv").write_text(uv_body)
        (fake / "uv").chmod(0o755)
    return f"{fake}:{os.environ['PATH']}"


def _run(env_extra: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=SCRIPT.parents[1],
        env={**os.environ, **env_extra},
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_script_exists_and_is_executable():
    assert SCRIPT.exists(), "默认车道入口脚本不存在"
    assert os.access(SCRIPT, os.X_OK), "脚本不可执行"


def test_baseline_file_exists_and_holds_an_integer():
    """基线文件必须存在且**只放一个整数**（脚本按 `int` 读）。"""
    assert BASELINE.exists(), f"skip 预算基线文件不存在：{BASELINE}"
    numbers = [
        line.strip()
        for line in BASELINE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert numbers, "基线文件里没有整数"
    for n in numbers:
        assert n.isdigit(), f"基线文件里不是整数的行：{n!r}"


def test_fails_when_redis_is_not_running():
    """⚠️ **redis 没起 ⇒ 非零退出**（不是「跳过」）。

    ⇒ ⇒ ⇒ 依赖真 Redis 的用例会 skip ⇒ ⇒ ⇒ **绿灯不携带信息** ⇒ ⇒ ⇒ 判红。
    """
    r = _run({"DEFAULT_COMPOSE_PROJECT": "pcs_absent_project"})
    assert r.returncode != 0, "redis 没起却退出 0 ⇒ 假绿"
    assert "redis" in (r.stdout + r.stderr).lower()


def test_fails_when_zero_tests_are_collected(tmp_path):
    """收集到 0 个测试 ⇒ 非零退出（「收集到 0 个」不是「通过」）。"""
    r = _run(
        {
            "PATH": _fake_bin(tmp_path),
            "DEFAULT_PYTEST_TARGET": "tests/this_path_does_not_exist_xyz.py",
        }
    )
    assert r.returncode != 0
    assert "收集到 0 个测试" in (r.stdout + r.stderr)


def test_fails_when_skip_count_exceeds_budget(tmp_path):
    """⚠️ **skip 数超预算 ⇒ 非零退出**（④ 这道闸的核心）。

    ⇒ 用**假 uv**（收集报 3 个、正式跑报「2 passed, 9 skipped」）
    + **临时基线文件（0）**⇒ ⇒ ⇒ 走到第 ④ 道闸。
    """
    baseline = tmp_path / "baseline.txt"
    baseline.write_text("0\n")
    uv_body = (
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--collect-only*) echo '3 tests collected in 0.01s' ;;\n"
        "  *) echo '2 passed, 9 skipped in 0.02s' ;;\n"
        "esac\n"
        "exit 0\n"
    )
    r = _run(
        {
            "PATH": _fake_bin(tmp_path, uv_body=uv_body),
            "DEFAULT_LANE_SKIP_BASELINE_FILE": str(baseline),
        }
    )
    assert r.returncode != 0, "skip 超预算却退出 0 ⇒ 假绿"
    assert "skip" in (r.stdout + r.stderr)


def test_fails_on_wall_clock_timeout(tmp_path):
    """⚠️ **挂死 ⇒ 判红**（不可判定 ⇒ 不能算绿）。

    ⇒ 用**假 uv**（正式跑时 `sleep 30`）+ 极短超时（2s）⇒ ⇒ ⇒ 走到超时分支。
    """
    uv_body = (
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--collect-only*) echo '3 tests collected in 0.01s' ;;\n"
        "  *) sleep 30 ;;\n"
        "esac\n"
        "exit 0\n"
    )
    r = _run(
        {
            "PATH": _fake_bin(tmp_path, uv_body=uv_body),
            "DEFAULT_LANE_TIMEOUT": "2",
        }
    )
    assert r.returncode != 0, "挂死却退出 0 ⇒ 不可判定被判绿"
    assert "挂死" in (r.stdout + r.stderr) or "超时" in (r.stdout + r.stderr)


def test_skip_detail_is_persisted_on_failure(tmp_path):
    """⚠️ **失败路径也必须落 skip 明细**（TODO-324）。

    ⇒ ⇒ ⇒ 原先 `grep -E '^SKIPPED' … > "$SKIP_DETAIL"` 落在 `rc != 0` 分支**之后**
    ⇒ ⇒ ⇒ 车道红 / 超时 / skip 超预算 ⇒ 落的是**空文件（或上一轮残留）**
    ⇒ ⇒ ⇒ 而失败提示**恰恰指向它** ⇒ ⇒ ⇒ 「提示指向一份不存在的证据」。

    ⇒ 用**假 uv**（正式跑时输出一条 `SKIPPED` 行 + 退出码 1）⇒ ⇒ ⇒ 走 `rc != 0` 分支
    ⇒ ⇒ ⇒ 断言明细文件**非空**且含 `SKIPPED` 行。
    """
    uv_body = (
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--collect-only*) echo '3 tests collected in 0.01s' ;;\n"
        "  *) echo 'SKIPPED [1] reason: 真 Redis 没起' ;\n"
        "     echo '1 failed, 1 skipped in 0.02s' ; exit 1 ;;\n"
        "esac\n"
    )
    tmp_dir = tmp_path / "lane_tmp"
    r = _run(
        {
            "PATH": _fake_bin(tmp_path, uv_body=uv_body),
            "DEFAULT_LANE_TMP_DIR": str(tmp_dir),
        }
    )
    assert r.returncode != 0, "假 uv 跑失败却退出 0 ⇒ 测的不是失败路径"
    detail = tmp_dir / "default_lane_skips.txt"
    assert detail.exists(), f"失败路径没落 skip 明细文件：{detail}"
    text = detail.read_text(encoding="utf-8")
    assert "SKIPPED" in text, f"失败路径落的是空明细：{text!r}"


def test_script_does_not_enable_the_pg_lane():
    """⚠️ 默认车道**不许** `export PCS_TEST_LANE=1`。

    ⇒ 那会让 `pg` / `e2e` 用例也跑 ⇒ ⇒ ⇒ 默认车道「零连真 PG / 真 Redis 隔离」
    就没了 ⇒ ⇒ ⇒ **只加闸，不改隔离**。

    ⚠️ **只断可执行部分**（`lane_script_body` 剥注释）—— 注释里**提到**这个
    变量是**说明**，不是**行为** ⇒ ⇒ ⇒ 断全文会把「写清楚了」误判成「做了」。
    """
    body = lane_script_body(SCRIPT)
    assert "PCS_TEST_LANE" not in body, "默认车道不许导出 PCS_TEST_LANE=1"
