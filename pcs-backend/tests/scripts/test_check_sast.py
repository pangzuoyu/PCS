"""`scripts/check_sast.py` 的守卫（P10-F · F4-T1）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（`tests/scripts/` 已经是「仓内脚本的守卫」的落点 · 先例：
`test_check_route_doc_coverage.py` / `test_check_todo_ledger.py`）。

## 本文件钉的规则

1. ⚠️ **守卫自己也要被验**（本仓纪律：写着「检测 X」不等于检测了 X）
   ⇒ ⇒ ⇒ 合成几份**造出来的**发现清单 ⇒ ⇒ ⇒ 每一处漂移都必须**被报出来**
   ⇒ ⇒ ⇒ ⇒ 否则「守卫永远绿」与「没有守卫」不可区分。
2. ⚠️ **豁免台账会过期** ⇒ ⇒ ⇒ C2（指向的发现没了）/ C4（债还了）两道闸
   ⇒ ⇒ ⇒ **必须有测试** ⇒ ⇒ ⇒ 否则豁免只会越囤越多。
3. ⚠️ **真跑一次**（`subprocess` 跑真脚本）⇒ ⇒ ⇒ 证明「脚本 + 真仓库」能过
   ⇒ ⇒ ⇒ 而不只是「函数在被单测里能过」。
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_sast.py"
EXEMPTIONS = REPO_ROOT / "scripts" / "sast_exemptions.json"
TODOS = REPO_ROOT / "TODOS.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_sast", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _finding(
    test_id: str = "B701",
    filename: str = "app/services/template_service.py",
    severity: str = "HIGH",
) -> dict:
    return {
        "test_id": test_id,
        "filename": filename,
        "issue_severity": severity,
        "issue_confidence": "HIGH",
        "issue_text": "synthetic finding",
        "line_number": 48,
    }


def _exemption(**over) -> mod.Exemption:
    base = {
        "test_id": "B701",
        "path": "pcs-backend/app/services/template_service.py",
        "reason": "不可达",
        "todo": "TODO-219",
        "reachability": "app/ 下零调用方",
    }
    base.update(over)
    return mod.Exemption(**base)


# ── 判据本身 ────────────────────────────────────────────────────────────


def test_clean_case_has_no_problems():
    findings = [_finding()]
    exemptions = [_exemption()]
    todos = "## TODO-219: 某条债\n"
    assert mod.evaluate(findings, exemptions, todos) == []


def test_unexempted_high_is_reported():
    problems = mod.evaluate([_finding()], [], "TODO-219\n")
    assert any(p.startswith("C1") for p in problems), problems


def test_medium_finding_is_not_gated():
    """判据只管 HIGH ⇒ ⇒ ⇒ MEDIUM 不该让闸门红。"""
    problems = mod.evaluate([_finding(severity="MEDIUM")], [], "TODO-219\n")
    assert problems == []


def test_stale_exemption_is_reported():
    """发现消失了（修了）⇒ ⇒ ⇒ 豁免必须被报出来（C2）⇒ ⇒ ⇒ 逼人删。"""
    problems = mod.evaluate([], [_exemption()], "TODO-219\n")
    assert any(p.startswith("C2") for p in problems), problems


def test_exemption_without_todo_is_reported():
    """债还了 / 编号写错 ⇒ ⇒ ⇒ 豁免过期（C4）。"""
    problems = mod.evaluate([_finding()], [_exemption()], "这里没有任何条目\n")
    assert any(p.startswith("C4") for p in problems), problems


def test_exemption_without_reachability_is_reported():
    """「为什么不算高危」必须落到**可达性**上（C3）。"""
    problems = mod.evaluate([_finding()], [_exemption(reachability="")], "TODO-219\n")
    assert any(p.startswith("C3") for p in problems), problems


def test_different_file_does_not_match_exemption():
    """⚠️ **同名文件不止一个** ⇒ ⇒ ⇒ 不能只比 basename。"""
    other = _finding(filename="app/services/other_service.py")
    problems = mod.evaluate([other], [_exemption()], "TODO-219\n")
    assert any(p.startswith("C1") for p in problems), problems


# ── 路径归一化 ──────────────────────────────────────────────────────────


def test_normalize_path_is_repo_relative():
    assert (
        mod.normalize_path("app/services/template_service.py")
        == "pcs-backend/app/services/template_service.py"
    )


def test_normalize_path_keeps_absolute_outside_repo():
    assert mod.normalize_path("/etc/passwd") == "/etc/passwd"


# ── 豁免台账的形状 ──────────────────────────────────────────────────────


def test_exemptions_file_parses():
    """台账**能解析** ⇒ ⇒ ⇒ 且每条都写齐三要素。

    ⚠️ **2026-12-16 · 裁决实施批 E · `TODO-219` 关闭** —— 台账**现在合法地
    是空的**（唯一那条 `B701@template_service.py` 的豁免**随着修复被删了**
    ⇒ ⇒ ⇒ 豁免不许囤积（E9）⇒ ⇒ ⇒ 「台账非空」**不再是**判据
    ⇒ ⇒ ⇒ 判据改成「**能解析 + 每条都写齐**」⇒ ⇒ ⇒ 空台账 = 合规。
    """
    exemptions = mod.load_exemptions(EXEMPTIONS)
    for e in exemptions:
        assert e.reason
        assert e.todo
        assert e.reachability


def test_exemptions_file_bad_shape_raises():
    tmp = Path("/tmp/_sast_bad_exemptions.json")
    tmp.write_text(json.dumps({"exemptions": [{"test_id": "B701"}]}), encoding="utf-8")
    try:
        with pytest.raises(ValueError):
            mod.load_exemptions(tmp)
    finally:
        tmp.unlink(missing_ok=True)


# ── 真跑一次（脚本 + 真仓库）──────────────────────────────────────────


def test_script_passes_on_real_repo():
    """真跑 ⇒ ⇒ ⇒ 证明「脚本 + 真仓库」这条链是通的。"""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"


def test_script_fails_when_stale_exemption_injected():
    """⚠️ **变异自证** ⇒ ⇒ ⇒ 塞一条**指向已不存在发现**的豁免 ⇒ ⇒ ⇒ 闸门必须**变红**。

    ⇒ ⇒ ⇒ 否则「闸门一直绿」可能只是「它什么都没查」。

    ⚠️ **2026-12-16 · 批 E · `TODO-219` 关闭** —— 原来的变异是
    「**清空**豁免台账」⇒ ⇒ ⇒ 那只证明「C1（高危未豁免）会红」
    ⇒ ⇒ ⇒ 而 `B701` **已修** ⇒ ⇒ ⇒ 真仓里**没有 HIGH 发现**⇒ ⇒ ⇒
    清空台账 ⇒ ⇒ ⇒ 闸门**本来就该绿** ⇒ ⇒ ⇒ 那个变异**变成空断言**。
    ⇒ ⇒ ⇒ 换成「**塞一条陈旧豁免**」⇒ ⇒ ⇒ 命中 **C2**（豁免指向的发现
    已经不在了 ⇒ 豁免台账不许囤积）⇒ ⇒ ⇒ 变异依然能证明闸门会红。
    """
    stale = {
        "exemptions": [
            {
                "test_id": "B701",
                "path": "pcs-backend/app/services/template_service.py",
                "reason": "变异自证用的陈旧豁免",
                "todo": "TODO-000-NOT-A-REAL-ONE",
                "reachability": "app/ 下零调用方",
            }
        ]
    }
    backup = EXEMPTIONS.read_text(encoding="utf-8")
    try:
        EXEMPTIONS.write_text(json.dumps(stale), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 1, f"stdout:\n{proc.stdout}"
        assert "C2" in proc.stdout
    finally:
        EXEMPTIONS.write_text(backup, encoding="utf-8")


def test_todos_contains_exemption_todos():
    """豁免挂的债 ⇒ ⇒ ⇒ 必须在 `TODOS.md` 里**还开着**。"""
    todos = TODOS.read_text(encoding="utf-8")
    for e in mod.load_exemptions(EXEMPTIONS):
        assert e.todo in todos, f"{e.todo} 不在 TODOS.md 里 ⇒ ⇒ ⇒ 豁免过期了"
