"""基础镜像必须钉在 **trixie** 发行版（TODO-287 / TODO-293）。

## 为什么 `scripts/check_base_image_pin.py` 不够

那个脚本只判四件事：**钉了 digest** · **所有 Dockerfile 的 digest 相同** ·
**compose 直接引用基础仓库时也钉同一个** · **每个 Dockerfile 都被 compose 用上**（R1~R4）
⇒ ⇒ ⇒ 它**不判发行版**
⇒ ⇒ ⇒ ⇒ 全部钉在 `bookworm` 上时它照样 exit 0
⇒ ⇒ ⇒ ⇒ 「钉住了**旧的、含已知 CVE 的**发行版」是**假绿**
⇒ ⇒ ⇒ ⇒ 本文件补上「发行版 = trixie」这条判据。

## 本文件钉的规则

- **T1**：每个 Dockerfile 的 `FROM` **标签**（`:tag`）里含 `trixie`；
- **T2**：所有 Dockerfile 钉的 digest **完全一样**
  ⇒ ⇒ ⇒ 否则两个镜像的基础镜像分叉 ⇒ ⇒ ⇒ 漏洞修法只覆盖一半；
- **T3**：**每个 Dockerfile 都必须钉 digest**（不许浮动 tag）
  ⇒ ⇒ ⇒ 否则「今天构建」与「明天构建」拿到的基础镜像不同。

⚠️ **空跑 = 假绿** ⇒ ⇒ ⇒ 一个 Dockerfile 都没找到 ⇒ ⇒ ⇒ 判失败。

## 落点

仓库根的脚本没有别的 pytest 落点 ⇒ ⇒ ⇒ 放 `pcs-backend/tests/scripts/`
（先例：`test_check_base_image_pin.py`）。
"""
from __future__ import annotations

import re
from pathlib import Path

#: 仓库根（`pcs-backend/tests/scripts/` ⇒ ⇒ ⇒ 上三层）
REPO_ROOT = Path(__file__).resolve().parents[3]

#: 后端构建上下文目录（两个 Dockerfile 都在这儿）
BACKEND_DIR = REPO_ROOT / "pcs-backend"

#: 必须被 compose 用上 ⇒ ⇒ ⇒ 这两个
EXPECTED_DOCKERFILES = ("Dockerfile", "Dockerfile.worker")

#: `FROM <image>[:<tag>][@<digest>]`
_FROM_RE = re.compile(r"^\s*FROM\s+(?P<ref>\S+)", re.MULTILINE)


def _dockerfiles() -> list[Path]:
    found = sorted(p for p in BACKEND_DIR.glob("Dockerfile*") if p.is_file())
    assert found, "pcs-backend/ 下一个 Dockerfile 都没找到 ⇒ 守卫空跑 ⇒ 判失败"
    return found


def _from_refs(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return [m.group("ref") for m in _FROM_RE.finditer(text)]


def _split(ref: str) -> tuple[str, str | None, str | None]:
    """⇒ ⇒ ⇒ 返回 `(repo, tag, digest)`；缺 tag / digest 时对应位置为 `None`。"""
    digest = None
    if "@" in ref:
        ref, digest = ref.rsplit("@", 1)
    tag = None
    # 只切**最后一段**里的冒号（`host:5000/repo` 里的冒号不是 tag）
    head, _, last = ref.rpartition("/")
    if ":" in last:
        last, _, tag = last.partition(":")
        ref = f"{head}/{last}" if head else last
    return ref, tag, digest


def test_every_dockerfile_is_found() -> None:
    """⇒ ⇒ ⇒ 守卫必须覆盖**两个** Dockerfile（少一个 = 漏洞没被钉住）。"""
    names = {p.name for p in _dockerfiles()}
    assert set(EXPECTED_DOCKERFILES) <= names, f"少了 Dockerfile：{names}"


def test_from_tags_contain_trixie() -> None:
    """**T1**：发行版 = trixie（bookworm 有已知系统层 CVE ⇒ TODO-287）。"""
    offenders = []
    for path in _dockerfiles():
        for ref in _from_refs(path):
            _, tag, _ = _split(ref)
            if tag is None or "trixie" not in tag:
                offenders.append(f"{path.name}: {ref}")
    assert not offenders, "基础镜像不是 trixie：\n" + "\n".join(offenders)


def test_all_dockerfiles_pin_identical_digest() -> None:
    """**T2 + T3**：每个都钉 digest ⇒ ⇒ ⇒ 且**所有** Dockerfile 的 digest 相同。"""
    digests: dict[str, str] = {}
    missing: list[str] = []
    for path in _dockerfiles():
        for ref in _from_refs(path):
            _, _, digest = _split(ref)
            if digest is None:
                missing.append(f"{path.name}: {ref}")
                continue
            digests[f"{path.name}: {ref}"] = digest
    assert not missing, "有 FROM 没钉 digest（浮动 tag）：\n" + "\n".join(missing)
    assert len(set(digests.values())) == 1, f"digest 分叉了：{digests}"
