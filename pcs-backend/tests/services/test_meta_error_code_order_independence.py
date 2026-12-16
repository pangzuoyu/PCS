"""错误码词表**与扫描顺序无关**（TODO-300 #5）。

## 为什么

词表的 `message` 早就是**确定性**选取（`_pick_message` · 众数优先 · 同频取
字典序最小）⇒ ⇒ ⇒ 但 `http` / `ui_behavior` 取的是「**先扫到的**那个」
⇒ ⇒ ⇒ **依赖 `glob` 的文件系统顺序** ⇒ ⇒ ⇒ 换台机器 / 目录顺序变了 ⇒ ⇒ ⇒
**同一份代码导出两份词表** ⇒ ⇒ ⇒ 前端按 `http` 分流（401 跳登录 / 403 禁用 /
422 行内报错 / 409 弹确认）⇒ ⇒ ⇒ 分流口径**静默漂移**。

⚠️ **实测证据**（本批改动前）：`SIGNATURE_MATRIX_NOT_ACTIVE` 的 `http` 随扫描
顺序在 **422 / 409** 之间跳（两处 raise：绑定路径 422 · 项目已绑路径 409 ⇒
多数派是 409 ⇒ 词表应当是 409）⇒ ⇒ ⇒ 「先扫到哪个」不是判据。

## 本文件钉两件事

1. **打乱文件顺序重扫 ⇒ 词表逐字段相同**（`http` / `ui_behavior` / `message`）；
2. **`ui_behavior` 与选中的 `http` 永远自洽**（由状态码派生 ⇒ 不会各说各话）。
"""

from __future__ import annotations

import random

from app.services.meta_service import _scan_error_codes


def _files() -> list[str]:
    import glob

    return sorted(glob.glob("app/**/*.py", recursive=True))


class TestOrderIndependence:
    def test_打乱扫描顺序_词表不变(self) -> None:
        base = _scan_error_codes()
        files = _files()
        assert files, "没扫到任何源文件 ⇒ 测试本身没意义（CWD 不对？）"

        for seed in (1, 7, 42):
            shuffled = list(files)
            random.Random(seed).shuffle(shuffled)
            assert _scan_error_codes(shuffled) == base, f"seed={seed} 时词表变了"

    def test_反向顺序_词表不变(self) -> None:
        base = _scan_error_codes()
        assert _scan_error_codes(list(reversed(_files()))) == base

    def test_ui_behavior由http派生(self) -> None:
        """⚠️ 两者若各写一份 ⇒ ⇒ ⇒ 迟早**对不上**（前端按 ui_behavior 分流，
        按 http 判断却是另一回事）⇒ ⇒ ⇒ 钉死「由 http 派生」。"""
        from app.services.meta_service import _UI_BEHAVIORS

        for entry in _scan_error_codes():
            expected = _UI_BEHAVIORS.get(entry["http"], "block_toast")
            assert entry["ui_behavior"] == expected, entry


class TestVocabContent:
    def test_多数派状态码胜出(self) -> None:
        """`SIGNATURE_MATRIX_NOT_ACTIVE`：两处 raise（绑定 422 · 项目已绑 409）
        ⇒ ⇒ ⇒ 众数 = **409** ⇒ ⇒ ⇒ 词表必须是 409（不是「先扫到的那个」）。"""
        codes = {e["code"]: e for e in _scan_error_codes()}
        entry = codes["SIGNATURE_MATRIX_NOT_ACTIVE"]
        assert entry["http"] == 409, entry
        assert entry["ui_behavior"] == "modal_confirm", entry
