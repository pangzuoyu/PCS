"""`scripts/check_base_image_pin.py` 的守卫（TODO-221）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_claude_md_gate_paths.py` / `test_check_claude_md_gate_semantics.py`）。

## 本文件钉的规则

- **R1**：每个 Dockerfile 的 `FROM` 必须**钉 digest**；
- **R2**：**所有** Dockerfile 钉的 digest 必须**完全一样**
  ⇒ ⇒ ⇒ 否则两个镜像的基础镜像分叉 ⇒ ⇒ ⇒ 漏洞修法只覆盖一半；
- **R3**：compose 里若**直接引用**基础仓库 ⇒ ⇒ ⇒ 必须钉**同一个** digest；
- **R4**：每个 Dockerfile 都**必须**被 compose 用上 ⇒ ⇒ ⇒ 否则「新增了一个派生镜像」
  却没人构建 ⇒ ⇒ ⇒ ⇒ 「worker 已打补丁」是**假的** ⇒ ⇒ ⇒ 扫描闸看不到 ⇒ ⇒ ⇒ 假绿。
- ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一个 Dockerfile 都没找到 ⇒ ⇒ ⇒ 判失败。

## 变异自证

见文件末尾 `test_mutation_*`：把守卫的判据改松 ⇒ 用例必须红。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_base_image_pin.py"

#: 一个**合法的** digest（构造用 ⇒ ⇒ ⇒ 与真值无关）
DIGEST = "sha256:" + "a" * 64
OTHER_DIGEST = "sha256:" + "b" * 64
BASE = "ghcr.io/astral-sh/uv:python3.12-bookworm-slim"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_base_image_pin", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _dockerfile(*, digest: str | None = DIGEST) -> str:
    suffix = f"@{digest}" if digest else ""
    return f"FROM {BASE}{suffix}\nRUN echo hi\n"


def _compose(*, dockerfile: str = "Dockerfile", image: str = "pcs-backend:local") -> str:
    return (
        "services:\n"
        "  api:\n"
        f"    image: {image}\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        f"      dockerfile: {dockerfile}\n"
    )


def _compose_both() -> str:
    """compose 里**两个** Dockerfile 都用上 ⇒ ⇒ ⇒ R4 不会被误判。"""
    return (
        "services:\n"
        "  api:\n"
        "    image: pcs-backend:local\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile\n"
        "  worker:\n"
        "    image: pcs-backend:worker\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile.worker\n"
    )


# === 真仓库 ===


def test_the_real_repo_passes_the_guard() -> None:
    """⚠️ **真仓库**必须过 ⇒ ⇒ ⇒ （钉歪了 / 有镜像没人构建 ⇒ ⇒ ⇒ 立刻打红）。"""
    assert mod.main([]) == 0


def test_the_real_repo_has_at_least_two_dockerfiles() -> None:
    """生产镜像**与** worker 镜像都要有 Dockerfile ⇒ ⇒ ⇒ 否则 worker 的系统层没人管。"""
    names = {path.name for path in mod.dockerfile_paths(REPO_ROOT)}
    assert {"Dockerfile", "Dockerfile.worker"} <= names


def test_the_guard_is_wired_into_the_docs_gate() -> None:
    """守卫必须挂在**批末闸门**里 ⇒ ⇒ ⇒ 否则它只是一段没人跑的代码。"""
    gate = (REPO_ROOT / "scripts" / "check_docs_complete.sh").read_text(encoding="utf-8")
    assert "check_base_image_pin.py" in gate


def test_the_shipped_guard_is_referenced_in_claude_md() -> None:
    """守卫脚本自己也得在闸门清单里（否则没人知道它存在）。"""
    text = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "check_base_image_pin.py" in text


# === R1 · 钉 digest ===


def test_a_dockerfile_without_a_digest_is_reported() -> None:
    """⚠️ `FROM` 没钉 digest ⇒ ⇒ ⇒ 判红（基础镜像浮动）。"""
    problems = mod.check_text({"Dockerfile": _dockerfile(digest=None)}, _compose())
    assert problems, "没钉 digest 居然判过了"
    assert "没钉 digest" in problems[0]


def test_a_malformed_digest_is_reported() -> None:
    """digest 形状不对（不是 64 位十六进制）⇒ ⇒ ⇒ 判红。"""
    problems = mod.check_text(
        {"Dockerfile": _dockerfile(digest="sha256:xyz")}, _compose()
    )
    assert problems, "畸形 digest 居然判过了"


def test_a_pinned_dockerfile_passes() -> None:
    """钉了 digest ⇒ ⇒ ⇒ 判过。"""
    assert mod.check_text({"Dockerfile": _dockerfile()}, _compose()) == []


# === R2 · 所有 Dockerfile 一致 ===


def test_two_dockerfiles_with_different_digests_are_reported() -> None:
    """⚠️ 两个 Dockerfile 钉得不一样 ⇒ ⇒ ⇒ 判红（系统层分叉 ⇒ 修法只覆盖一半）。"""
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(digest=DIGEST),
            "Dockerfile.worker": _dockerfile(digest=OTHER_DIGEST),
        },
        _compose(dockerfile="Dockerfile"),
    )
    assert problems, "两处 digest 不一致居然判过了"
    assert any("不一样" in problem for problem in problems)


def test_two_dockerfiles_with_the_same_digest_pass() -> None:
    """两个 Dockerfile 钉同一个 digest ⇒ ⇒ ⇒ 判过。"""
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(),
            "Dockerfile.worker": _dockerfile(),
        },
        _compose_both(),
    )
    assert problems == [], problems


def test_two_dockerfiles_with_different_base_repos_are_reported() -> None:
    """⚠️ 两个 Dockerfile 用**不同基础镜像** ⇒ ⇒ ⇒ 判红。"""
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(),
            "Dockerfile.worker": f"FROM python:3.12-slim@{DIGEST}\n",
        },
        _compose(dockerfile="Dockerfile"),
    )
    assert problems, "基础镜像不同居然判过了"


# === R3 · compose 里直接引用基础仓库 ===


def test_compose_pulling_the_base_unpinned_is_reported() -> None:
    """⚠️ compose 直接拉基础仓库（不 build）且**没钉 digest** ⇒ ⇒ ⇒ 判红。"""
    compose = (
        "services:\n"
        "  worker:\n"
        f"    image: {BASE}\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile\n"
    )
    problems = mod.check_text({"Dockerfile": _dockerfile()}, compose)
    assert problems, "compose 直接拉浮动 tag 居然判过了"


def test_compose_pulling_the_base_with_a_different_digest_is_reported() -> None:
    """compose 钉的 digest 与 Dockerfile 不一样 ⇒ ⇒ ⇒ 判红。"""
    compose = (
        "services:\n"
        "  worker:\n"
        f"    image: {BASE}@{OTHER_DIGEST}\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile\n"
    )
    problems = mod.check_text({"Dockerfile": _dockerfile()}, compose)
    assert problems, "两处 digest 不一致居然判过了"


def test_compose_pulling_the_base_with_the_same_digest_passes() -> None:
    """compose 钉**同一个** digest ⇒ ⇒ ⇒ 判过。"""
    compose = (
        "services:\n"
        "  worker:\n"
        f"    image: {BASE}@{DIGEST}\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile\n"
    )
    assert mod.check_text({"Dockerfile": _dockerfile()}, compose) == []


# === R4 · 每个 Dockerfile 都得有人构建 ===


def test_an_unused_dockerfile_is_reported() -> None:
    """⚠️ 新增了一个 Dockerfile 却**没人构建** ⇒ ⇒ ⇒ 判红（「已打补丁」是假的）。"""
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(),
            "Dockerfile.worker": _dockerfile(),
        },
        _compose(dockerfile="Dockerfile"),
    )
    assert problems, "没人构建的 Dockerfile 居然判过了"
    assert any("没被 compose" in problem for problem in problems)


def test_both_dockerfiles_being_used_passes() -> None:
    """两个 Dockerfile 都被 compose 用上 ⇒ ⇒ ⇒ 判过。"""
    compose = (
        "services:\n"
        "  api:\n"
        "    image: pcs-backend:local\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile\n"
        "  worker:\n"
        "    image: pcs-backend:worker\n"
        "    build:\n"
        "      context: ./pcs-backend\n"
        "      dockerfile: Dockerfile.worker\n"
    )
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(),
            "Dockerfile.worker": _dockerfile(),
        },
        compose,
    )
    assert problems == [], problems


# === 空跑 = 假绿 ===


def test_no_dockerfile_at_all_is_a_failure() -> None:
    """⚠️ 一个 Dockerfile 都没找到 ⇒ ⇒ ⇒ 空跑 ⇒ ⇒ ⇒ 判失败。"""
    problems = mod.check_text({}, _compose())
    assert problems, "空跑居然判过了 ⇒ ⇒ ⇒ 假绿"


def test_a_dockerfile_without_from_is_a_failure() -> None:
    """Dockerfile 里一条 `FROM` 都没有 ⇒ ⇒ ⇒ 判失败（抽不到 = 没在管）。"""
    problems = mod.check_text({"Dockerfile": "RUN echo hi\n"}, _compose())
    assert problems, "空 FROM 居然判过了"


# === 变异自证 ===


def test_mutation_ignoring_the_digest_requirement(monkeypatch) -> None:
    """⚠️ **变异自证**：把「钉 digest」这条判据改松 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 R1 **真的在管**（否则「今天构建与明天构建拿到的可能不是同一个」没人拦）。
    """
    original = mod.extract_dockerfile_refs_text

    def _mutated(text: str):
        refs = original(text)
        return [mod.Ref(raw=ref.raw, line=ref.line, repo=ref.repo, digest=DIGEST) for ref in refs]

    monkeypatch.setattr(mod, "extract_dockerfile_refs_text", _mutated)
    problems = mod.check_text({"Dockerfile": _dockerfile(digest=None)}, _compose())
    assert not problems, "钉 digest 的判据被改松了 ⇒ 那条用例必须红"


def test_mutation_ignoring_the_unused_dockerfile(monkeypatch) -> None:
    """⚠️ **变异自证**：把「没人构建的 Dockerfile」这条判据改松 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 R4 **真的在管**（否则「worker 已打补丁」可能只是纸面事实）。
    """
    original = mod.check_text

    def _mutated(dockerfiles, compose_text, **kwargs):
        problems = original(dockerfiles, compose_text, **kwargs)
        return [problem for problem in problems if "没被 compose" not in problem]

    monkeypatch.setattr(mod, "check_text", _mutated)
    problems = mod.check_text(
        {
            "Dockerfile": _dockerfile(),
            "Dockerfile.worker": _dockerfile(),
        },
        _compose(dockerfile="Dockerfile"),
    )
    assert not problems, "「没人构建」的判据被改松了 ⇒ 那条用例必须红"
