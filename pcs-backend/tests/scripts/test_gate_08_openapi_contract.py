"""`gate_08_openapi_contract.sh` 的**接线**守卫（TODO-209）。

## 为什么要有这条

裸载荷棘轮（`check_openapi_payload_coverage.py` · 基线 **71**）**已经顶满**
⇒ ⇒ ⇒ 「下一批新增端点**必须**跑覆盖率脚本」这条纪律**只写在文档里**
⇒ ⇒ ⇒ ⇒ 没人跑 ⇒ ⇒ ⇒ ⇒ 基线就能被悄悄越过（**新增端点带裸载荷 ⇒ 绿灯**）。

⇒ ⇒ ⇒ 正解：**把它接进 A-08 闸门**（A-08 本来就在 `app/api/v1/` 改动时触发
⇒ ⇒ ⇒ ⇒ 正好就是「新增端点」的时刻）⇒ ⇒ ⇒ ⇒ 于是这条纪律**由闸门执行**。

⚠️ **本文件断的是「接线」** ⇒ ⇒ ⇒ 不是断「覆盖率检查本身对不对」
（那件事由 `test_check_openapi_payload_coverage.py` 负责）。
"""
from __future__ import annotations

from pathlib import Path

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
GATE = REPO_ROOT / "pcs-backend" / "scripts" / "gate_08_openapi_contract.sh"


def _script() -> str:
    return GATE.read_text(encoding="utf-8")


def test_gate_calls_the_payload_coverage_check() -> None:
    """闸门脚本**必须**调覆盖率检查（否则这条纪律只是文档里的一句话）。"""
    assert "check_openapi_payload_coverage.py" in _script()


def test_payload_coverage_is_mandatory_not_baseline_only() -> None:
    """⚠️ 覆盖率检查**不能**只在 `--check-baseline`（批末）时跑。

    ⇒ ⇒ ⇒ 它必须在**每次** A-08 触发时都跑 ⇒ ⇒ ⇒ ⇒ 否则「新增端点」那一刻
    （= pre-commit 触发的那一刻）**照样没人跑它** ⇒ ⇒ ⇒ ⇒ 基线照样被越过。

    ⇒ ⇒ ⇒ 判据 = **调用点在 `--check-baseline` 块之前**。
    """
    script = _script()
    call_at = script.find("check_openapi_payload_coverage.py")
    baseline_at = script.find('CHECK_BASELINE" = "1"')

    assert call_at > 0, "闸门脚本里找不到覆盖率检查的调用"
    assert baseline_at > 0, "闸门脚本里找不到 --check-baseline 的判断块"
    assert call_at < baseline_at, (
        "覆盖率检查**落在** `--check-baseline` 块**之后** ⇒ ⇒ ⇒ ⇒ "
        "它就只��批末跑 ⇒ ⇒ ⇒ ⇒ 「新增端点」那一刻**没人跑它** ⇒ ⇒ ⇒ ⇒ 基线可被越过"
    )


def test_gate_still_has_the_contract_drift_check() -> None:
    """⚠️ 加了一道闸**不许**把原有的几道挤掉 ⇒ ⇒ ⇒ 逐条断言还在。"""
    script = _script()
    for needle, why in (
        ("export_openapi.py", "后端 openapi.json 重新生成"),
        ("gen-api-types.sh", "前端 snapshot + api.d.ts 重新生成"),
        ("check-api-drift.sh", "前后端契约漂移检查"),
        ("openapi-baseline.json", "批末的 baseline diff"),
    ):
        assert needle in script, f"闸门里少了「{why}」（{needle}）"
