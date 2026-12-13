"""`pyproject.toml` 的 **AI 可选依赖组**（TODO-146 · 清理计划 §146）守卫。

## 为什么要有它

AI 依赖（`langchain` / `ollama`）是**可选**的 ⇒ ⇒ ⇒ 它们必须待在
`[project.optional-dependencies]` 里 ⇒ ⇒ ⇒ **默认环境零影响**
（`uv sync` / `uv run` 不装它们）⇒ ⇒ ⇒ 运行时与镜像体积都不受影响。

⚠️ **vllm 故意不在这个组里** —— 实测 `vllm>=0.8` 要求 `numpy<2.5`
⇒ ⇒ ⇒ 而本仓锁定的 numpy 是 2.5.2 ⇒ ⇒ ⇒ 两者不可同时满足 ⇒ ⇒ ⇒
把它放进来 ⇒ uv 必须把 numpy 降到 <2.5 ⇒ ⇒ ⇒ **默认环境被连带改**
⇒ ⇒ ⇒ 那正是「可选组不影响默认环境」要避免的事。
⇒ ⇒ ⇒ 代价：想用 vllm 得**另开一个锁**（降 numpy 或单独锁）⇒ ⇒ ⇒ **交人裁**。

## 这条守卫守什么

① `ai` 组存在，且恰好是 `langchain` + `ollama`（不多不少）⇒ 漂移会红。
② **`vllm` 不在任何一个可选组里** ⇒ ⇒ ⇒ 有人手滑加进来 ⇒ numpy 被连带降 ⇒ 红。
③ `uv.lock` 里这两个包挂在 **`[package.optional-dependencies]`** 下
（不是 `dependencies`）⇒ ⇒ ⇒ 默认环境不会被装上 ⇒ 红。
"""
from __future__ import annotations

import tomllib
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _pyproject() -> dict:
    return tomllib.loads((BACKEND_ROOT / "pyproject.toml").read_text())


def _lock() -> dict:
    return tomllib.loads((BACKEND_ROOT / "uv.lock").read_text())


def test_ai_extra_group_holds_langchain_and_ollama() -> None:
    extras = _pyproject()["project"]["optional-dependencies"]
    assert "ai" in extras, "缺少 `ai` 可选依赖组（TODO-146）"
    assert sorted(extras["ai"]) == ["langchain>=0.3", "ollama>=0.4"]


def test_vllm_is_not_in_any_optional_group() -> None:
    """vllm 会把 numpy 拖到 <2.5 ⇒ ⇒ ⇒ 不得进任何可选组。"""
    extras = _pyproject()["project"]["optional-dependencies"]
    offenders = [
        spec
        for specs in extras.values()
        for spec in specs
        if spec.split(">")[0].split("=")[0].strip().lower() == "vllm"
    ]
    assert offenders == [], f"vllm 不得进可选组（会连带降 numpy）：{offenders}"


def test_ai_dependencies_are_not_in_the_default_dependency_list() -> None:
    """默认依赖里出现 AI 包 ⇒ ⇒ ⇒ 「可选」名不副实。"""
    deps = _pyproject()["project"]["dependencies"]
    names = {d.split(">")[0].split("=")[0].split("[")[0].strip().lower() for d in deps}
    assert "langchain" not in names
    assert "ollama" not in names


def test_lock_records_ai_packages_as_optional() -> None:
    """锁里两个 AI 包必须挂在 `optional-dependencies` 下 ⇒ ⇒ ⇒ 默认环境不装。"""
    lock = _lock()
    root = next(p for p in lock["package"] if p["name"] == "pcs-backend")
    optional = root.get("optional-dependencies", {}).get("ai", [])
    assert sorted(o["name"] for o in optional) == ["langchain", "ollama"]
    default_names = {d["name"] for d in root.get("dependencies", [])}
    assert "langchain" not in default_names
    assert "ollama" not in default_names
