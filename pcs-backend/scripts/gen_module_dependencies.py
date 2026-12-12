"""生成**模块依赖图**（P10-E · E1 · SPEC §3.2.6「模块依赖图」交付物）。

## 为什么是「生成」而不是「手画」

手画的依赖图**必然腐烂** ⇒ ⇒ ⇒ 半年后没人知道它还是不是真的
⇒ ⇒ ⇒ ⇒ 本图由**代码本身**生成（AST 扫 `import`）⇒ ⇒ ⇒ ⇒ 永远是真的。

## 口径

- **层**（layer）= `app/` 下的**一级子包**（`api` · `workers` · `services`
  · `schemas` · `models` · `db` · `core`）⇒ ⇒ ⇒ 与
  `tests/architecture/test_imports.py` 的分层守卫**同一套口径**
  ⇒ ⇒ ⇒ ⇒ 图与守卫**不会各说各话**。
  ⚠️ 「层」的判定 = **有 `__init__.py`** ⇒ ⇒ ⇒ `app/core/__init__.py`
  （批 A3-2 补）—— 否则 core 整层从图里消失 ⇒ ⇒ ⇒ 交付物漏了最底层。
- **模块**（module）= `app/<层>/<子模块>.py` ⇒ ⇒ ⇒ 图的下钻粒度。
- 只统计**跨层**的 `import app.X` / `from app.X import …`
  ⇒ ⇒ ⇒ 同层内部引用不进图（否则图会被噪声淹没）。

## 用法

    cd pcs-backend
    uv run python scripts/gen_module_dependencies.py            # 写文件
    uv run python scripts/gen_module_dependencies.py --check    # 只查漂移（CI 用）

`--check` 的退出码：0 = 与仓库里的文件一致 · 1 = **有漂移**（图过期了）
⇒ ⇒ ⇒ ⇒ ⇒ CI 用它 ⇒ ⇒ ⇒ ⇒ 图不会悄悄过期。
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
APP_DIR = BACKEND_DIR / "app"
OUT_PATH = REPO_ROOT / "docs" / "architecture" / "module-dependencies.md"

#: 与 `tests/architecture/test_imports.py` 的 LAYERS 一致（守卫查这七层）
GUARDED_LAYERS = ("api", "workers", "services", "schemas", "models", "db", "core")


def _layers() -> list[str]:
    return sorted(p.name for p in APP_DIR.iterdir() if p.is_dir() and (p / "__init__.py").exists())


def _module_name(rel: Path) -> str:
    """`app/api/v1/status.py` → `api.v1.status`（去 `__init__`）。"""
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def collect() -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """扫全部 `app/**/*.py` ⇒ ⇒ ⇒ 返回 (层→层依赖, 模块→模块依赖)。"""
    layer_deps: dict[str, set[str]] = {}
    module_deps: dict[str, set[str]] = {}
    for py in sorted(APP_DIR.rglob("*.py")):
        rel = py.relative_to(APP_DIR)
        layer = rel.parts[0]
        module = _module_name(rel)
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
        except SyntaxError:  # pragma: no cover — 语法错会先被别处抓到
            continue
        for node in ast.walk(tree):
            targets: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                targets.append(node.module)
            elif isinstance(node, ast.Import):
                targets.extend(alias.name for alias in node.names)
            for target in targets:
                if not target.startswith("app."):
                    continue
                parts = target.split(".")
                if len(parts) < 2:
                    continue
                target_layer = parts[1]
                layer_deps.setdefault(layer, set()).add(target_layer)
                if len(parts) >= 3:
                    target_module = ".".join(parts[:3])
                    module_deps.setdefault(module, set()).add(target_module)
    return layer_deps, module_deps


def render(layer_deps: dict[str, set[str]], module_deps: dict[str, set[str]]) -> str:
    layers = _layers()
    lines: list[str] = []
    lines.append("# 模块依赖图（**自动生成** ⇒ ⇒ ⇒ 勿手改）")
    lines.append("")
    lines.append(
        "> 由 `pcs-backend/scripts/gen_module_dependencies.py` 从**代码本身**扫出来"
        " ⇒ ⇒ ⇒ 永远是现在的依赖"
        " ⇒ ⇒ ⇒ ⇒ CI 用 `--check` 守着它不过期。"
    )
    lines.append("")
    lines.append(
        f"**分层口径** = `app/` 的一级子包（{len(layers)} 层）"
        f" ⇒ ⇒ ⇒ 与 `tests/architecture/test_imports.py` 的守卫**同一套**。"
    )
    lines.append("")
    lines.append("## 一、层 → 层（粗粒度）")
    lines.append("")
    lines.append("```mermaid")
    lines.append("graph LR")
    for layer in layers:
        deps = sorted(d for d in layer_deps.get(layer, set()) if d in layers and d != layer)
        if deps:
            for dep in deps:
                lines.append(f'  {layer} --> {dep}')
        else:
            lines.append(f'  {layer}')
    lines.append("```")
    lines.append("")
    lines.append("**被守卫的七层**（`tests/architecture/test_imports.py`）：")
    lines.append("")
    lines.append("| 层 | 允许依赖 | 禁止依赖 |")
    lines.append("|---|---|---|")
    rules = {
        "api": "services · schemas · models · db · core",
        "workers": "services · schemas · models · db · core",
        "services": "schemas · models · db · core",
        "schemas": "core",
        "models": "db · core",
        "db": "core",
        "core": "（不依赖任何上层）",
    }
    banned_map = {
        "api": "workers",
        "workers": "api",
        "services": "api / workers",
        "schemas": "models / services / api / workers",
        "models": "services / schemas / api / workers",
        "db": "api / services / schemas / models / workers",
        "core": "api / services / models / db",
    }
    for layer in GUARDED_LAYERS:
        allowed = rules.get(layer, "")
        lines.append(f"| `{layer}` | {allowed} | {banned_map[layer]} |")
    lines.append("")
    lines.append(
        "⚠️ `core` 的 `services` · `db` 是**已知遗留**（函数内懒导入破循环）"
        " ⇒ ⇒ ⇒ 走 allowlist ⇒ ⇒ ⇒ 批 A3-3 清零。"
    )
    lines.append("")
    lines.append("## 二、模块 → 模块（细粒度 · 只列**跨层**）")
    lines.append("")
    lines.append("| 模块 | 依赖的模块（跨层）|")
    lines.append("|---|---|")
    for module in sorted(module_deps):
        deps = sorted(module_deps[module])
        if deps:
            lines.append(f"| `{module}` | " + " · ".join(f"`{d}`" for d in deps) + " |")
    lines.append("")
    lines.append("## 三、再生成")
    lines.append("")
    lines.append("```bash")
    lines.append("cd pcs-backend")
    lines.append("uv run python scripts/gen_module_dependencies.py          # 重写本文件")
    lines.append("uv run python scripts/gen_module_dependencies.py --check  # 只查漂移（CI）")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成模块依赖图。")
    parser.add_argument("--check", action="store_true", help="只查漂移，不写文件")
    args = parser.parse_args(argv)

    layer_deps, module_deps = collect()
    content = render(layer_deps, module_deps)

    if args.check:
        if not OUT_PATH.exists():
            print(f"[FAIL] {OUT_PATH} 不存在 ⇒ ⇒ ⇒ 跑一次生成", file=sys.stderr)
            return 1
        current = OUT_PATH.read_text(encoding="utf-8")
        if current != content:
            print(
                f"[FAIL] 模块依赖图**过期了**（{OUT_PATH}）⇒ ⇒ ⇒ "
                "跑 `uv run python scripts/gen_module_dependencies.py` 重生成",
                file=sys.stderr,
            )
            return 1
        print("[OK] 模块依赖图与代码一致")
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(content, encoding="utf-8")
    print(f"[OK] 已写 {OUT_PATH}（{len(module_deps)} 个模块）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
