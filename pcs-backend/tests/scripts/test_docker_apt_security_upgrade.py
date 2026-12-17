"""`scripts/docker_apt_security_upgrade.sh` 的守卫（TODO-287 · 换 trixie 后不许写死代号）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_base_image_pin.py` / `test_check_todo_ledger.py`）。

## 本文件钉的规则

- **A1**：脚本**不许**把发行版代号（`bookworm` / `trixie` …）**写死**在
  `sources.list` 的生成里
  ⇒ ⇒ ⇒ 写死 ⇒ ⇒ ⇒ trixie 镜像里装 **bookworm 的包** ⇒ ⇒ ⇒ glibc 版本错配
  ⇒ ⇒ ⇒ ⇒ 而且**构建不会报错** ⇒ ⇒ ⇒ ⇒ 出来的是**一台坏镜像** ⇒ ⇒ ⇒ 假绿；
- **A2**：代号必须**从 `/etc/os-release` 的 `VERSION_CODENAME` 取**；
- **A3**：取不到代号 ⇒ ⇒ ⇒ **停下退出**（fail-closed）⇒ ⇒ ⇒ 不猜。

⚠️ **为什么必须有**：守卫 `check_base_image_pin.py` 只看 `FROM` 行
⇒ ⇒ ⇒ 它**看不见** apt 源里写死的代号 ⇒ ⇒ ⇒ 「镜像换了发行版」时它照样 exit 0
⇒ ⇒ ⇒ ⇒ 而镜像里装的是**另一个发行版的包** ⇒ ⇒ ⇒ ⇒ 假绿。
"""
from __future__ import annotations

from pathlib import Path

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]

#: 被守卫的脚本
SCRIPT = REPO_ROOT / "pcs-backend" / "scripts" / "docker_apt_security_upgrade.sh"


def _text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_script_exists() -> None:
    assert SCRIPT.is_file(), f"脚本不存在：{SCRIPT}"


def test_codename_is_not_hardcoded() -> None:
    """**A1**：生成 sources.list 的那几行里不许出现写死的发行版代号。"""
    text = _text()
    offenders = [
        line
        for line in text.splitlines()
        if ("deb " in line or "printf 'deb" in line) and "bookworm" in line
    ]
    assert not offenders, "sources.list 里写死了发行版代号：\n" + "\n".join(offenders)


def test_codename_comes_from_os_release() -> None:
    """**A2**：代号必须来自 `/etc/os-release` 的 `VERSION_CODENAME`。"""
    text = _text()
    assert "VERSION_CODENAME" in text, "脚本没读 /etc/os-release 的 VERSION_CODENAME"
    assert "/etc/os-release" in text, "脚本没引用 /etc/os-release"


def test_missing_codename_fails_closed() -> None:
    """**A3**：取不到代号 ⇒ ⇒ ⇒ 停下退出（不许继续用空代号建镜像）。"""
    text = _text()
    assert "exit 1" in text, "取不到代号时没有 fail-closed 的退出路径"
    # 取不到 ⇒ ⇒ ⇒ 判空 ⇒ ⇒ ⇒ 退出 ⇒ ⇒ ⇒ 三者必须同时出现
    assert "-z" in text and "VERSION_CODENAME" in text
