"""`scripts/check_claude_md_gate_semantics.py` 的守卫（bug-2363 · **v2**）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓**只有后端这一套 pytest**
⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（先例：`test_check_claude_md_gate_paths.py` 守仓库根的同名脚本）。

## v1 ⇒ ⇒ ⇒ v2 变了什么

v1 靠**手写短语表**（`_DISCLAIMER_RE`）认「免责措辞」⇒ ⇒ ⇒ **换个说法就可能漏**
⇒ ⇒ ⇒ ⇒ 漏掉的方向恰恰最危险（教人忽略一个**真的**判据）。

v2 ⇒ ⇒ ⇒ **判据形态改由闭集标注承载**：

| 标注 | 含义 | 对应源码事实 |
|---|---|---|
| `〔判据=退出码〕` | 退出码就是判据 | `has_nonzero_exit` = 真 |
| `〔判据=读输出〕` | 退不出非零 ⇒ 必须逐条读输出 | `has_nonzero_exit` = 假 |
| `〔env=backend-venv〕` | 必须用后端 venv 的解释器 | `needs_backend_venv` = 真 |
| `〔env=any〕` | 解释器 / 目录随意 | `needs_backend_venv` = 假 |

⇒ ⇒ ⇒ **「换个说法」不再可能**（没有说法了 · 只有闭集标注）。

## 本文件钉的规则

- **S1**：闸门清单段落（`<!-- GATE-LIST:BEGIN -->` … `<!-- GATE-LIST:END -->`）里的
  每条闸门脚本**必须**带齐两个标注；
- **S2**：`〔判据=…〕` 必须与 `has_nonzero_exit` 一致；
- **S3**：`〔env=…〕` 必须与 `needs_backend_venv` 一致；
- **S4**：判据**散文**（概念词）不许出现在闸门脚本那几行 ⇒ ⇒ ⇒ 判据只由标注承载；
- **S5**：脚本需要后端 venv 时，调用上下文**必须**给出后端 venv 的跑法；
- ⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 没有闸门清单段落 / 段落里一条脚本都解析不到 ⇒ ⇒ ⇒ 判失败。

## 变异自证

见文件末尾 `test_mutation_*`：把守卫的判据改松 ⇒ 用例必须红。
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "check_claude_md_gate_semantics.py"
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"

BEGIN = "<!-- GATE-LIST:BEGIN -->"
END = "<!-- GATE-LIST:END -->"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_claude_md_gate_semantics", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


@pytest.fixture
def fake_repo(tmp_path: Path) -> Path:
    """一棵**假的仓库树** ⇒ ⇒ ⇒ 用例不依赖真仓库布局。

    ⚠️ 三个脚本**刻意复刻三种形状**：
    ① `payload.py` —— `return 1`（退出码是判据）+ `import app`（要后端 venv）；
    ② `always_zero.py` —— 退出码恒 0（**判据形态与①相反**）；
    ③ `plain.sh` —— `set -e` ⇒ 退出码也是判据（防「shell 一律不可信」）。
    """
    (tmp_path / "scripts").mkdir()
    (tmp_path / "pcs-backend" / "scripts").mkdir(parents=True)
    (tmp_path / "pcs-backend" / "app").mkdir()
    (tmp_path / "scripts" / "plain.sh").write_text(
        "#!/bin/sh\nset -euo pipefail\necho hi\n", encoding="utf-8"
    )
    (tmp_path / "pcs-backend" / "scripts" / "payload.py").write_text(
        "def main() -> int:\n"
        "    from app.main import app  # noqa: F401\n"
        "    return 1\n"
        "\n"
        "if __name__ == '__main__':\n"
        "    import sys\n"
        "    sys.exit(main())\n",
        encoding="utf-8",
    )
    (tmp_path / "pcs-backend" / "scripts" / "always_zero.py").write_text(
        "def main() -> int:\n    print('all good')\n    return 0\n", encoding="utf-8"
    )
    return tmp_path


def _gate(body: str) -> str:
    """把一段清单内容包进**定界标记**（v2 的闸门清单段落）。"""
    return f"前言\n\n{BEGIN}\n{body}\n{END}\n\n后记\n"


# === 真仓库 ===


def test_the_real_claude_md_agrees_with_the_scripts() -> None:
    """⚠️ **真 `CLAUDE.md`** ⇒ ⇒ ⇒ 关于脚本的说法不许与源码对不上。

    ⇒ 这条用例就是 bug-2363 的**原始形状**的守卫：
    一旦把「退出码恒 0」写回去 ⇒ ⇒ ⇒ 这条用例立刻红。
    """
    text = CLAUDE_MD.read_text(encoding="utf-8")
    problems = mod.check_text(text, REPO_ROOT)
    assert problems == [], problems


def test_the_real_guard_exits_zero() -> None:
    """跑真守卫 ⇒ 退出码 0（闸门本身不许是坏的）。"""
    assert mod.main([]) == 0


def test_the_guard_is_wired_into_the_docs_gate() -> None:
    """守卫必须挂在**批末闸门**里 ⇒ ⇒ ⇒ 否则它只是一段没人跑的代码。"""
    gate = (REPO_ROOT / "scripts" / "check_docs_complete.sh").read_text(encoding="utf-8")
    assert "check_claude_md_gate_semantics.py" in gate


def test_the_shipped_guard_is_referenced_in_claude_md() -> None:
    """守卫脚本自己也得在闸门清单里（否则没人知道它存在）。"""
    text = CLAUDE_MD.read_text(encoding="utf-8")
    assert "check_claude_md_gate_semantics.py" in text


def test_the_real_claude_md_has_the_section_markers() -> None:
    """⚠️ 真 `CLAUDE.md` 里**必须**有定界标记 ⇒ ⇒ ⇒ 否则守卫**根本不在管**。"""
    text = CLAUDE_MD.read_text(encoding="utf-8")
    assert BEGIN in text and END in text


# === S1 · 标注齐全 ===


def test_a_missing_verdict_annotation_is_reported(fake_repo: Path) -> None:
    """闸门脚本**缺**〔判据=…〕⇒ ⇒ ⇒ 判红（判据形态没被机器管）。"""
    text = _gate("- [ ] `cd pcs-backend && uv run python scripts/payload.py`〔env=backend-venv〕\n")
    problems = mod.check_text(text, fake_repo)
    assert problems, "缺标注居然判过了"
    assert "payload.py" in problems[0]


def test_a_missing_env_annotation_is_reported(fake_repo: Path) -> None:
    """闸门脚本**缺**〔env=…〕⇒ ⇒ ⇒ 判红。"""
    text = _gate("- [ ] `cd pcs-backend && uv run python scripts/payload.py`〔判据=退出码〕\n")
    problems = mod.check_text(text, fake_repo)
    assert problems, "缺 env 标注居然判过了"
    assert "payload.py" in problems[0]


def test_correct_annotations_pass(fake_repo: Path) -> None:
    """标注齐全且与源码一致 ⇒ ⇒ ⇒ 判过（别把对的判红）。"""
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕\n"
    )
    assert mod.check_text(text, fake_repo) == []


# === S2 · 判据形态与源码一致 ===


def test_a_wrong_verdict_annotation_is_reported(fake_repo: Path) -> None:
    """⚠️ 脚本**能**退非零 ⇒ ⇒ ⇒ 标〔判据=读输出〕⇒ ⇒ ⇒ 判红。

    ⇒ ⇒ ⇒ 这正是 v1 漏掉的方向（教人忽略一个真的判据 ⇒ ⇒ ⇒ 真回归被放过）。
    """
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=读输出〕〔env=backend-venv〕\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "错的判据标注居然判过了"
    assert "payload.py" in problems[0]


def test_a_script_that_cannot_fail_must_be_marked_read_output(fake_repo: Path) -> None:
    """脚本**退不出非零** ⇒ ⇒ ⇒ 必须标〔判据=读输出〕⇒ ⇒ ⇒ 否则判红。

    ⇒ ⇒ ⇒ 否则「exit 0 = 通过」= 假绿。
    """
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/always_zero.py`"
        "〔判据=退出码〕〔env=backend-venv〕\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "退不出非零的脚本被标成「退出码是判据」⇒ ⇒ ⇒ 守卫漏了"
    assert "always_zero.py" in problems[0]


def test_a_shell_script_with_set_e_is_trustworthy(fake_repo: Path) -> None:
    """⚠️ shell 脚本**有** `set -e` ⇒ ⇒ ⇒ 退出码也是判据 ⇒ ⇒ ⇒ 标〔判据=退出码〕。"""
    text = _gate("- [ ] `bash scripts/plain.sh`〔判据=退出码〕〔env=any〕\n")
    assert mod.check_text(text, fake_repo) == []


def test_a_shell_script_with_set_e_must_not_be_marked_read_output(fake_repo: Path) -> None:
    """`set -e` 的脚本标成〔判据=读输出〕⇒ ⇒ ⇒ 判红（守卫不能「一律不可信」）。"""
    text = _gate("- [ ] `bash scripts/plain.sh`〔判据=读输出〕〔env=any〕\n")
    problems = mod.check_text(text, fake_repo)
    assert problems, "`set -e` 的脚本被当成不可信 ⇒ ⇒ ⇒ 守卫误判"


# === S3 · 运行环境与源码一致 ===


def test_a_wrong_env_annotation_is_reported(fake_repo: Path) -> None:
    """脚本要后端 venv 却标〔env=any〕⇒ ⇒ ⇒ 判红。"""
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=any〕\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "env 标注错了居然判过了"
    assert "payload.py" in problems[0]


def test_a_plain_script_needs_no_backend_venv(fake_repo: Path) -> None:
    """不需要后端 venv 的脚本 ⇒ ⇒ ⇒ 别硬要求它 `cd pcs-backend`。"""
    text = _gate("- [ ] `bash scripts/plain.sh`〔判据=退出码〕〔env=any〕\n")
    assert mod.check_text(text, fake_repo) == []


# === S4 · 判据只能由标注承载 ===


def test_prose_about_the_verdict_is_reported(fake_repo: Path) -> None:
    """⚠️ 判据**散文**（概念词）出现在闸门脚本那几行 ⇒ ⇒ ⇒ 判红。

    ⇒ ⇒ ⇒ 散文会漂 ⇒ ⇒ ⇒ 而标注是机器核对的 ⇒ ⇒ ⇒ 两者会打架。
    """
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕（退出码恒 0 ⇒ 别拿退出码判它成功）\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "判据散文混在清单里 ⇒ ⇒ ⇒ 守卫没咬住"


def test_markdown_bold_does_not_hide_the_prose(fake_repo: Path) -> None:
    """⚠️ **粗体不许把守卫骗过去** ⇒ ⇒ ⇒ `**退出码恒 0**` 也得咬住。"""
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕（**退出码恒 0**）\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "粗体把判据散文藏起来了 ⇒ ⇒ ⇒ 守卫被骗了"


# === S5 · 后端 venv 的跑法 ===


def test_a_backend_venv_script_needs_a_backend_venv_invocation(fake_repo: Path) -> None:
    """⚠️ 脚本 `import app` ⇒ ⇒ ⇒ 必须用后端 venv 的解释器 ⇒ ⇒ ⇒ 没给跑法 ⇒ ⇒ ⇒ 判红。

    ⇒ ⇒ ⇒ 否则照抄 ⇒ `ModuleNotFoundError` ⇒ ⇒ ⇒ 闸门根本没启动 ⇒ ⇒ ⇒ 假绿。
    """
    text = _gate(
        "- [ ] `python3 scripts/payload.py`〔判据=退出码〕〔env=backend-venv〕\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "没给后端 venv 跑法居然判过了"
    assert "payload.py" in problems[0]


def test_a_backend_venv_script_is_accepted_with_cd_pcs_backend(fake_repo: Path) -> None:
    """给了 `cd pcs-backend` ⇒ ⇒ ⇒ 判过（别把对的判红）。"""
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕\n"
    )
    assert mod.check_text(text, fake_repo) == []


def test_a_backend_venv_script_is_accepted_with_explicit_project(fake_repo: Path) -> None:
    """`--project pcs-backend` 也是合法跑法 ⇒ ⇒ ⇒ 判过。"""
    text = _gate(
        "- [ ] `uv run --project pcs-backend python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕\n"
    )
    assert mod.check_text(text, fake_repo) == []


# === 判据的形状 ===


def test_a_document_without_the_markers_is_a_failure(fake_repo: Path) -> None:
    """⚠️ **没有定界标记** ⇒ ⇒ ⇒ 守卫**根本不知道哪段是清单** ⇒ ⇒ ⇒ 判失败。

    ⇒ ⇒ ⇒ 删掉标记 ⇒ ⇒ ⇒ 守卫空跑 ⇒ ⇒ ⇒ **假绿** ⇒ ⇒ ⇒ 必须打红。
    """
    text = "- [ ] `cd pcs-backend && uv run python scripts/payload.py`〔判据=退出码〕〔env=backend-venv〕\n"
    problems = mod.check_text(text, fake_repo)
    assert problems, "没有定界标记居然判过了 ⇒ ⇒ ⇒ 守卫空跑 = 假绿"


def test_a_section_without_any_gate_script_is_a_failure(fake_repo: Path) -> None:
    """段落里**一条闸门脚本都解析不到** ⇒ ⇒ ⇒ 判失败（空跑 = 假绿）。"""
    text = _gate("- [ ] 这一条里没有任何脚本路径\n")
    problems = mod.check_text(text, fake_repo)
    assert problems, "段落里没有闸门脚本居然判过了"


def test_non_script_references_are_ignored(fake_repo: Path) -> None:
    """非闸门脚本的引用（`app/` · `tests/` 下的模块）⇒ ⇒ ⇒ 不归本守卫管。"""
    text = _gate(
        "- [ ] 见 `app/services/calc_lineage.py` 的 docstring\n"
        "- [ ] `bash scripts/plain.sh`〔判据=退出码〕〔env=any〕\n"
    )
    assert mod.check_text(text, fake_repo) == []


# === 变异自证 ===


def test_mutation_blinding_the_verdict_fact(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把「退出码是不是判据」一律判成可信 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 S2 那条判据 **真的在管**。
    """
    original = mod.derive_facts

    def _mutated(path: Path):
        facts = original(path)
        return mod.ScriptFacts(facts.path, True, facts.needs_backend_venv)

    monkeypatch.setattr(mod, "derive_facts", _mutated)
    # ⚠️ env 标〔env=any〕⇒ ⇒ ⇒ 变异只影响「判据形态」那一条 ⇒ ⇒ ⇒
    # ⇒ ⇒ ⇒ 变异后应当**一条问题都没有** ⇒ ⇒ ⇒ 否则证明不了「这条判据在管」。
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/always_zero.py`"
        "〔判据=退出码〕〔env=any〕\n"
    )
    assert not mod.check_text(text, fake_repo), "守卫被改松了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_annotation_pattern(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把标注的匹配改成永不命中 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明「缺标注要判红」这条判据 **真的在管**。
    """
    monkeypatch.setattr(mod, "_ANN_VERDICT_RE", re.compile(r"(?!x)x"))
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕\n"
    )
    problems = mod.check_text(text, fake_repo)
    assert problems, "标注匹配被改瞎了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_concept_word_pattern(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把判据概念词的匹配改成永不命中 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 S4 那条判据 **真的在管**。
    """
    monkeypatch.setattr(mod, "_CONCEPT_WORD_RE", re.compile(r"(?!x)x"))
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=backend-venv〕（退出码恒 0）\n"
    )
    assert not mod.check_text(text, fake_repo), "概念词匹配被改瞎了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_backend_venv_fact(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把「后端 venv 的跑法」的匹配改成**永远命中** ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 S5（调用上下文必须给出后端 venv 的跑法）**真的在管**
    ⇒ ⇒ ⇒ （改瞎的方向是「**永远认得出**」⇒ ⇒ ⇒ 那条「没给跑法」的清单
    ⇒ ⇒ ⇒ ⇒ 就会被放过 ⇒ ⇒ ⇒ ⇒ 照抄 ⇒ `ModuleNotFoundError` ⇒ ⇒ ⇒ 假绿）。
    """
    monkeypatch.setattr(mod, "_VENV_RE", re.compile(r"x*"))
    text = _gate(
        "- [ ] `python3 scripts/payload.py`〔判据=退出码〕〔env=backend-venv〕\n"
    )
    assert not mod.check_text(text, fake_repo), "后端 venv 判据被改瞎了 ⇒ 那条用例必须红"


def test_mutation_blinding_the_env_fact(fake_repo: Path, monkeypatch) -> None:
    """⚠️ **变异自证**：把「要不要后端 venv」一律判成不要 ⇒ ⇒ ⇒ 用例必须红。

    ⇒ ⇒ ⇒ 证明 S3（`〔env=…〕` 必须与源码一致）**真的在管**
    ⇒ ⇒ ⇒ （源码要后端 venv 而清单标〔env=any〕⇒ ⇒ ⇒ 那条本该打红的清单被放过）。
    """
    original = mod.derive_facts

    def _mutated(path: Path):
        facts = original(path)
        return mod.ScriptFacts(facts.path, facts.has_nonzero_exit, False)

    monkeypatch.setattr(mod, "derive_facts", _mutated)
    text = _gate(
        "- [ ] `cd pcs-backend && uv run python scripts/payload.py`"
        "〔判据=退出码〕〔env=any〕\n"
    )
    assert not mod.check_text(text, fake_repo), "env 判据被改瞎了 ⇒ 那条用例必须红"
