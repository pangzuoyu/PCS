"""前端治理面契约快照 ↔ 后端真身（裁决实施批 G · `TODO-326`）。

## 为什么要有这条

批 F 的评审**实测抄错四处**（401 域码 · CATEGORY_2 双段签 · 错误信封四件套 ·
`obsolete` 的三个来源态）⇒ ⇒ ⇒ 前端 mock 的状态机 / 错误码是**手抄的后端**
⇒ ⇒ ⇒ 后端一改，mock 就漂 ⇒ ⇒ ⇒ dev 里「能点」而生产 409。

⇒ ⇒ ⇒ 快照落成 `pcs-frontend/src/constants/configStateMachine.json`
（**后端生成** · 前端**导入**）⇒ ⇒ ⇒ 本测试逐条比对 ⇒ ⇒ ⇒ **漂移即红**。

## ⚠️ 跨包耦合 ⇒ **skipif**（不是失败）—— 但**只**在「前端包整个不在」时

⚠️ **跳过条件只能是「前端包整个不在」**（后端-only 的检出）⇒
**包在但文件不在 ⇒ 失败** ⇒ 否则守卫会在无人察觉的情况下消失
（照 `test_frontend_state_machine_seed.py` 的形状）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.config_contract import config_state_machine_contract
from app.services.meta_service import get_error_codes

#: 仓库根 = 本文件的上三级（tests/architecture/ → tests/ → pcs-backend/ → 根）
_REPO_ROOT = Path(__file__).resolve().parents[3]
#: 前端快照文件（**相对**路径 ⇒ 不写死绝对路径）
_SNAPSHOT_REL = (
    Path("pcs-frontend") / "src" / "constants" / "configStateMachine.json"
)

#: 前端**包**目录（相对仓库根）
_FRONTEND_DIR = _REPO_ROOT / "pcs-frontend"

pytestmark = pytest.mark.skipif(
    not _FRONTEND_DIR.is_dir(),
    reason="前端包不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _snapshot_path() -> Path:
    """快照文件路径（**存在性是守卫的一部分** ⇒ 缺文件 ⇒ 失败，不是跳过）。"""
    path = _REPO_ROOT / _SNAPSHOT_REL
    assert path.is_file(), (
        f"前端治理面契约快照不见了：{_SNAPSHOT_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ mock 与后端状态机 / 错误码的漂移"
        "从此没人抓 ⇒ 恢复这个文件，或同步删掉这条守卫。"
    )
    return path


def _snapshot() -> dict:
    return json.loads(_snapshot_path().read_text(encoding="utf-8"))


def test_frontend_snapshot_matches_backend() -> None:
    """前端快照与后端 `config_state_machine_contract()` **逐条一致**。"""
    snapshot = _snapshot()
    backend = config_state_machine_contract()

    assert snapshot == backend, (
        "前端治理面契约快照与后端漂移 ⇒ ⇒ ⇒ "
        "重新生成："
        "`uv run python -c \"import json;from pathlib import Path;"
        "from app.services.config_contract import config_state_machine_contract as c;"
        f"Path('{_SNAPSHOT_REL}').write_text(json.dumps(c(),"
        "ensure_ascii=False, indent=2) + '\\n')\"`"
    )


def test_snapshot_error_codes_exist_in_backend_vocabulary() -> None:
    """快照里的每个错误码**都在后端词表里**（⇒ 后端改名即红）。"""
    vocabulary = {entry["code"] for entry in get_error_codes()}
    codes = set(_snapshot()["error_codes"].values())
    missing = sorted(codes - vocabulary)

    assert not missing, (
        f"快照里的错误码后端**没有**：{missing} ⇒ ⇒ ⇒ "
        "前端会按不存在的码分流 ⇒ 错误永远落到兜底文案"
    )


def test_snapshot_contains_the_transitions_the_handwritten_table_missed() -> None:
    """回归守卫：**手写版漏掉的那两条**必须在快照里。

    ⚠️ 手写的前端表只有「每态一个动作」⇒ ⇒ ⇒ 漏了 `DRAFT→作废` /
    `APPROVED→作废`（后端 TRANSITIONS 明确允许）⇒ ⇒ ⇒ 一开入口就会 409。
    """
    transitions = _snapshot()["transitions"]

    assert "OBSOLETE" in transitions["DRAFT"], (
        "DRAFT → OBSOLETE 缺失 ⇒ 治理页藏掉了「草稿直接作废」入口"
    )
    assert "OBSOLETE" in transitions["APPROVED"], (
        "APPROVED → OBSOLETE 缺失 ⇒ 治理页藏掉了「已批准直接作废」入口"
    )
    assert transitions["OBSOLETE"] == [], (
        "OBSOLETE 应当**没有**出路口（终态）"
    )


def test_snapshot_double_signoff_covers_category_2() -> None:
    """双段签类别必须含 `CATEGORY_2`（公式资产要两次审批）。"""
    assert "CATEGORY_2" in _snapshot()["double_signoff_categories"]
