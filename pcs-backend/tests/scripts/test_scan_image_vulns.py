"""`scripts/scan_image_vulns.py` 的守卫（P10-F · F4-T3）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根** ⇒ ⇒ ⇒ 本仓只有后端这一套 pytest ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_sast.py` / `test_check_todo_ledger.py`）。

## 本文件钉的规则

1. ⚠️ **CVSS base 分要算对** ⇒ ⇒ ⇒ 判据（HIGH/CRITICAL）整个建在它上面
   ⇒ ⇒ ⇒ 算错 ⇒ ⇒ ⇒ 「0 条 HIGH」是**假的 0**（本轮踩过：先用 OSV 的
   `querybatch` ⇒ ⇒ ⇒ 拿不到 `database_specific` ⇒ ⇒ ⇒ 严重度全落 UNKNOWN
   ⇒ ⇒ ⇒ ⇒ 闸门当时是「绿」的 —— 但它其实**什么都没判**）。
2. ⚠️ **严重度要能回落**：`database_specific.severity` 优先 ⇒ ⇒ ⇒ 没有就用
   CVSS 向量自算 ⇒ ⇒ ⇒ 再没有才 UNKNOWN。
3. ⚠️ **空清单 = 危险** ⇒ ⇒ ⇒ 扫出 0 个包必须**报错**，不能「0 条漏洞 · 通过」。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "scan_image_vulns.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("scan_image_vulns", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


# ── CVSS v3.1 base 分 ────────────────────────────────────────────────────
#
# ⚠️ 三个向量都是 **CVSS v3.1 规范里的官方例子** ⇒ ⇒ ⇒ 期望值不是「我算出来的」
# ⇒ ⇒ ⇒ 而是「规范里写的」⇒ ⇒ ⇒ 这样公式写错了也会红。


@pytest.mark.parametrize(
    ("vector", "expected"),
    [
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8),
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H", 7.5),
        ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L", 5.3),
    ],
)
def test_cvss3_base_score_matches_spec_examples(vector, expected):
    assert mod.cvss3_base_score(vector) == pytest.approx(expected)


def test_cvss3_base_score_rejects_non_cvss3():
    assert mod.cvss3_base_score("") is None
    assert mod.cvss3_base_score("AV:N/AC:L") is None


def test_cvss3_base_score_rejects_incomplete_vector():
    assert mod.cvss3_base_score("CVSS:3.1/AV:N/AC:L") is None


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (9.8, "CRITICAL"),
        (7.5, "HIGH"),
        (5.3, "MODERATE"),
        (3.1, "LOW"),
        (None, "UNKNOWN"),
    ],
)
def test_score_to_severity(score, expected):
    assert mod.score_to_severity(score) == expected


# ── 严重度来源的优先级 ──────────────────────────────────────────────────


def test_severity_prefers_database_specific():
    vuln = {
        "database_specific": {"severity": "HIGH"},
        "severity": [{"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L"}],
    }
    assert mod.severity_of(vuln) == "HIGH"


def test_severity_falls_back_to_cvss_vector():
    """Debian 公告**没有** `database_specific.severity` ⇒ ⇒ ⇒ 只能自算。"""
    vuln = {
        "severity": [
            {"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"}
        ]
    }
    assert mod.severity_of(vuln) == "CRITICAL"


def test_severity_unknown_when_nothing_available():
    assert mod.severity_of({"id": "X"}) == "UNKNOWN"


# ── 解析 ────────────────────────────────────────────────────────────────


def test_fixed_versions_collected():
    vuln = {
        "affected": [
            {
                "ranges": [
                    {
                        "events": [
                            {"introduced": "0"},
                            {"fixed": "2.15.0"},
                        ]
                    }
                ]
            }
        ]
    }
    assert mod.fixed_versions(vuln) == ["2.15.0"]


def test_cve_ids_only_cve():
    vuln = {"aliases": ["CVE-2026-1", "PYSEC-2026-2", "GHSA-x"]}
    assert mod.cve_ids(vuln) == ["CVE-2026-1"]


def test_empty_package_list_is_an_error():
    """⚠️ 「扫出 0 个包」必须**报错** ⇒ ⇒ ⇒ 否则「没扫」与「没漏洞」同形。"""
    with pytest.raises(RuntimeError):
        mod.python_packages("pcs-backend:nonexistent-image-xyz")


# ── 真跑（要 docker + 网络 ⇒ 标 docker ⇒ 默认车道不跑）─────────────────


@pytest.mark.docker
def test_scan_real_image_passes():
    """真扫生产镜像 ⇒ ⇒ ⇒ 应用层 HIGH/CRITICAL 未处置 = 0。

    ⚠️ **标 `docker`** ⇒ ⇒ ⇒ 默认车道不跑 ⇒ ⇒ ⇒ 但**跑它时必须记进 QA 报告**
    ⇒ ⇒ ⇒（CLAUDE.md 的规矩：绿灯证明不了它跑过）。
    """
    proc = __import__("subprocess").run(
        [
            sys.executable,
            str(SCRIPT),
            "--image",
            "pcs-backend:local",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
