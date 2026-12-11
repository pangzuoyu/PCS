"""前端设备状态词表 ↔ 后端 `EquipmentStatus` 枚举（TODO-239）。

## 为什么要有这条

`equipment_status` 在契约里是**裸 `string`** ⇒ ⇒ ⇒ **类型级派生不出来**
⇒ ⇒ ⇒ 两边各写一份 ⇒ ⇒ ⇒ **两份真相**。

而前端此前写的是 **A/B/C/D** ⇒ ⇒ ⇒ 后端是 **N/E/D/M/F** ⇒ ⇒ ⇒
**完全不同** ⇒ ⇒ ⇒ 前端「按状态筛选」**永远筛不出东西**
⇒ ⇒ ⇒ 而 mock 模式**也筛不出**（seed 与选项表**同源错**）
⇒ ⇒ ⇒ **假绿**：功能「看起来能用」，实际后端一换就死。

⇒ ⇒ ⇒ 现在：前端词表落成 `pcs-frontend/src/constants/equipmentStatus.json`
⇒ ⇒ ⇒ 本测试逐条比对 ⇒ ⇒ ⇒ **两边漂移即红**。

## ⚠️ 跨包耦合 ⇒ **skipif**（不是失败）—— 但**只**在「前端包整个不在」时

⚠️ **跳过条件只能是「前端包整个不在」**（后端-only 的检出）⇒
**包在但文件不在 ⇒ 失败** ⇒ 否则守卫会在无人察觉的情况下消失
（照 `test_frontend_state_machine_seed.py` 的形状）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.models.enums import EquipmentStatus

#: 仓库根 = 本文件的上三级（tests/architecture/ → tests/ → pcs-backend/ → 根）
_REPO_ROOT = Path(__file__).resolve().parents[3]
#: 前端词表文件（**相对**路径 ⇒ 不写死绝对路径）
_VOCAB_REL = Path("pcs-frontend") / "src" / "constants" / "equipmentStatus.json"

#: 前端**包**目录（相对仓库根）
_FRONTEND_DIR = _REPO_ROOT / "pcs-frontend"

pytestmark = pytest.mark.skipif(
    not _FRONTEND_DIR.is_dir(),
    reason="前端包不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _vocab_path() -> Path:
    """词表文件路径（**存在性是守卫的一部分** ⇒ 缺文件 ⇒ 失败，不是跳过）。"""
    path = _REPO_ROOT / _VOCAB_REL
    assert path.is_file(), (
        f"前端设备状态词表不见了：{_VOCAB_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ 前后端词表漂移从此没人抓 ⇒ "
        "恢复这个文件，或同步删掉这条守卫。"
    )
    return path


def test_frontend_vocabulary_keys_match_backend_enum() -> None:
    """前端词表的**码值集合** == 后端枚举的**值集合**。"""
    vocab = json.loads(_vocab_path().read_text(encoding="utf-8"))
    backend = {e.value for e in EquipmentStatus}

    assert set(vocab) == backend, (
        f"前后端设备状态词表漂移："
        f"前端多出 {sorted(set(vocab) - backend)} / "
        f"前端缺 {sorted(backend - set(vocab))} ⇒ ⇒ ⇒ "
        "前端筛选会漏（后端有的状态选不出来）或多（选了后端不认的值）"
    )


def test_frontend_vocabulary_labels_are_non_empty() -> None:
    """每个码都有**非空标签** ⇒ ⇒ ⇒ 界面上不会露出空 Tag。"""
    vocab = json.loads(_vocab_path().read_text(encoding="utf-8"))
    empty = [code for code, label in vocab.items() if not str(label).strip()]
    assert not empty, f"这些状态没有标签：{empty}"
