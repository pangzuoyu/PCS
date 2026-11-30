"""**代码注释覆盖率**闸门（双 gate）—— P10-E · E3 · SPEC §3.2.6（P10-KT-001）。

## 为什么要有它

SPEC §3.2.6 的交付物「代码注释」要求：
**interrogate 统计 · 核心模块 ≥50% · CI gate** ⇒ ⇒ ⇒ **E7（评审 E7）还要求
「**双 gate**」** ⇒ ⇒ ⇒ 全仓库一个阈值 + 核心模块**独立**一个阈值
⇒ ⇒ ⇒ ⇒ 两边都过才算过 ⇒ ⇒ ⇒ ⇒ 防止**非核心代码稀释**核心模块的达标。

⚠️ **阈值与核心目录的唯一真相源 = `pyproject.toml` 的 `[tool.interrogate]`**
⇒ ⇒ ⇒ 本脚本**读它**再把阈值**显式**传给 CLI
⇒ ⇒ ⇒ ⇒ 不依赖 interrogate 自己的配置解析（它的 `-c` 对 `fail-under` 的
读取在不同版本上不一致 ⇒ ⇒ ⇒ 实测：给了 `fail-under = 50` 仍报 minimum 80）
⇒ ⇒ ⇒ ⇒ ⇒ **唯一真相源必须在本仓这边**。

## ⚠️ **为什么「工具没装」= 失败**（不是跳过）

本仓的纪律：**守门没跑 ≠ 通过**（`alembic check` 那次教训 —— 守门整个被
「DB 落后 head」堵住 ⇒ ⇒ ⇒ 于是「有漂移」也照样绿）。
⇒ ⇒ ⇒ interrogate 缺失 ⇒ ⇒ ⇒ 闸门**根本没跑** ⇒ ⇒ ⇒ ⇒ **fail-closed**
⇒ ⇒ ⇒ ⇒ （提示怎么装）⇒ ⇒ ⇒ ⇒ 而不是「静默放行」。

## 用法

    cd pcs-backend
    uv run python scripts/check_docstring_coverage.py

退出码：0 = 两个 gate 都过 · 非 0 = 任一个没过（含「工具没装」）。
"""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.run_gate import run_capture  # noqa: E402

#: 全仓 gate 的扫描根（`tests` 等由 interrogate 的 exclude 排除）
REPO_ROOT = BACKEND_DIR / "app"

#: ⚠️ **核心模块目录**（偏离登记 **D-E1**）——
#: SPEC 写的是 `app/core` · `app/modules` · `app/services` · `app/api`
#: ⇒ ⇒ ⇒ **本仓没有 `app/modules`**（实际分层：api · core · db · models ·
#: schemas · seeds · services · workers）⇒ ⇒ ⇒ ⇒ 核心集合取
#: **`app/core` · `app/services` · `app/api`**（三个都存在且是「业务逻辑层」）
#: ⇒ ⇒ ⇒ ⇒ 另**加测** `app/models`（ORM 层 ⇒ ⇒ ⇒ 也是核心）
CORE_DIRS = ("app/core", "app/services", "app/api", "app/models")

#: 阈值下限（`[tool.interrogate]` 里没写时的兜底）⇒ ⇒ ⇒ SPEC 的 50
DEFAULT_FAIL_UNDER = 50


def _interrogate_config() -> dict:
    """读 `pyproject.toml` 的 `[tool.interrogate]`（**唯一真相源**）。"""
    pyproject = BACKEND_DIR / "pyproject.toml"
    with pyproject.open("rb") as handle:
        data = tomllib.load(handle)
    return data.get("tool", {}).get("interrogate", {})


def _fail_under(config: dict) -> int:
    """阈值（`fail-under` / `fail_under` 两种拼法都认 ⇒ ⇒ ⇒ 兜底 50）。"""
    for key in ("fail-under", "fail_under"):
        value = config.get(key)
        if isinstance(value, int):
            return value
    return DEFAULT_FAIL_UNDER


def _core_dirs(config: dict) -> tuple[str, ...]:
    """核心目录（配置里可覆盖 ⇒ ⇒ ⇒ 目录改名时改一处即可）。"""
    configured = config.get("core-paths") or config.get("core_paths")
    if isinstance(configured, list) and configured:
        return tuple(str(p) for p in configured)
    return CORE_DIRS


def _run_gate(label: str, paths: list[str], threshold: int) -> bool:
    """跑一个 interrogate gate ⇒ ⇒ ⇒ 返回「过了没有」。"""
    argv = [
        "uv", "run", "interrogate",
        "--fail-under", str(threshold),
        "--ignore-init-module",
        "--ignore-init-method",
        "--ignore-magic",
        "--ignore-semiprivate",
        "--ignore-private",
        "--ignore-property-decorators",
        "--ignore-nested-functions",
        "--exclude", "tests,migrations,venv,.venv",
        *paths,
    ]
    print(f"\n=== gate · {label}（阈值 {threshold}%）· {' '.join(paths)}")
    code, out = run_capture(argv, cwd=str(BACKEND_DIR))
    if code == 127:
        print(
            "[ERROR] `interrogate` 不可用 ⇒ ⇒ ⇒ 闸门**根本没跑** ⇒ ⇒ ⇒ fail-closed"
            "\n        装它：uv sync --group dev（它在 pyproject 的 dev 依赖里）",
            file=sys.stderr,
        )
        return False
    for line in out.splitlines():
        if line.startswith("RESULT") or "Total Docstring Coverage" in line:
            print(line)
    if code != 0:
        print(f"[FAIL] {label} 未过（exit {code}）⇒ ⇒ ⇒ 补注释或调阈值", file=sys.stderr)
        return False
    print(f"[OK] {label} 过")
    return True


def main(argv: list[str] | None = None) -> int:
    config = _interrogate_config()
    threshold = _fail_under(config)
    core_dirs = _core_dirs(config)

    ok_repo = _run_gate("全仓库", [str(REPO_ROOT.relative_to(BACKEND_DIR))], threshold)
    ok_core = _run_gate(
        "核心模块",
        [d for d in core_dirs if (BACKEND_DIR / d).is_dir()],
        threshold,
    )
    if ok_repo and ok_core:
        print("\n[OK] 注释覆盖率双 gate 全过")
        return 0
    print("\n[FAIL] 注释覆盖率闸门未过 ⇒ ⇒ ⇒ 详见上面的 RESULT 行", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
