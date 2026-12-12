#!/usr/bin/env python3
"""基础镜像的**digest 钉法**必须**逐处一致**（TODO-221）。

## 它守什么

基础镜像 `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` 在仓内被**多处**引用：

| # | 位置 | 形状 |
|---|---|---|
| 1 | `pcs-backend/Dockerfile` 的 `FROM` | **构建**生产镜像（`pcs-backend:local`）|
| 2 | `pcs-backend/Dockerfile.worker` 的 `FROM` | **构建**worker 镜像（`pcs-backend:worker`）|
| 3 | `docker-compose.yml` 的 `image:` | **直接拉**（若有人改回老布局）|

⇒ ⇒ ⇒ **各处都要钉** ⇒ ⇒ ⇒ 只钉一处 ⇒ ⇒ ⇒ 缝还留着
⇒ ⇒ ⇒ ⇒ 而「只钉了一处」这件事**没有任何闸门能发现** ⇒ ⇒ ⇒ ⇒ **假绿**。

## 四条判据

- **R1**：`FROM` 必须带 digest（`…@sha256:<64 位十六进制>`）⇒ ⇒ ⇒ 否则「今天构建与
  明天构建拿到的可能不是同一个基础镜像」；
- **R2**：**所有** Dockerfile 的 digest 必须**完全一样** ⇒ ⇒ ⇒ 否则「钉了」但钉的
  不是同一个东西 ⇒ ⇒ ⇒ 两个镜像的系统层**分叉** ⇒ ⇒ ⇒ 漏洞修法只覆盖一半；
- **R3**：compose 里若**直接引用**基础仓库的 `image:` ⇒ ⇒ ⇒ 必须**也**带 R2 那个
  digest ⇒ ⇒ ⇒ （老布局：worker 直接拉 ⇒ ⇒ ⇒ 浮动 tag ⇒ ⇒ ⇒ 缝还在）；
- **R4**：每个 `Dockerfile*` 都**必须**被 compose 的某个服务**用上**
  ⇒ ⇒ ⇒ 否则「新增了一个派生镜像」却没人构建 ⇒ ⇒ ⇒ ⇒ **「worker 已打补丁」是假的**
  ⇒ ⇒ ⇒ ⇒ 而这正是本仓反复出现的假绿形状。

⚠️ **本守卫不判断 digest 新不新** ⇒ ⇒ ⇒ 「钉的是不是最新的」是**发布节奏**问题
⇒ ⇒ ⇒ ⇒ 靠「重建后跑扫描」吸收（见 `scripts/scan_image_vulns.py`）。

⚠️ **钉 digest ≠ 修漏洞** ⇒ ⇒ ⇒ 钉住只是**冻结**（冻结住 28 条漏洞）
⇒ ⇒ ⇒ ⇒ 真正的修法是**构建时装安全更新**（`pcs-backend/scripts/docker_apt_security_upgrade.sh`）
⇒ ⇒ ⇒ ⇒ 那个由 `Dockerfile` / `Dockerfile.worker` 里的 `RUN` 承担。

## 用法

    python3 scripts/check_base_image_pin.py          # 退出码 0 = 过
    python3 scripts/check_base_image_pin.py --list   # 只列抽到的引用
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

#: 仓库根（`scripts/` 的上一级）
REPO_ROOT = Path(__file__).resolve().parents[1]

#: `FROM <image>`（只取第一个 FROM ⇒ ⇒ ⇒ 多阶段构建时以第一段为准）
_FROM_RE = re.compile(r"^FROM\s+(\S+)", re.MULTILINE)
#: compose 的 `image:` 行
_COMPOSE_IMAGE_RE = re.compile(r"^\s*image:\s*(\S+)\s*$", re.MULTILINE)
#: compose 的 `dockerfile:` 行（build 段里 ⇒ ⇒ ⇒ 指名用哪个 Dockerfile）
_COMPOSE_DOCKERFILE_RE = re.compile(r"^\s*dockerfile:\s*(\S+)\s*$", re.MULTILINE)
#: digest 的形状（sha256 + 64 位十六进制）
_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


@dataclass(frozen=True)
class Ref:
    """一处镜像引用。"""

    raw: str
    line: int
    repo: str
    digest: str | None


@dataclass(frozen=True)
class DockerfileRef:
    """一个 Dockerfile 里的一条 `FROM` 引用（带上文件身份）。"""

    file: str
    raw: str
    line: int
    repo: str
    digest: str | None


def _split_ref(raw: str) -> tuple[str, str | None]:
    """拆 `repo:tag@sha256:…` ⇒ ⇒ ⇒ (仓库部分 · digest 或 `None`)。"""
    name, _, digest = raw.partition("@")
    repo = name.split(":")[0]
    return repo, (digest or None)


def extract_dockerfile_refs_text(text: str) -> list[Ref]:
    """从 Dockerfile 正文抽 `FROM` 引用。"""
    refs: list[Ref] = []
    for index, line in enumerate(text.splitlines(), start=1):
        match = _FROM_RE.match(line)
        if match is None:
            continue
        raw = match.group(1)
        repo, digest = _split_ref(raw)
        refs.append(Ref(raw=raw, line=index, repo=repo, digest=digest))
    return refs


def extract_compose_refs_text(text: str) -> list[Ref]:
    """从 compose 正文抽 `image:` 引用。"""
    refs: list[Ref] = []
    for index, line in enumerate(text.splitlines(), start=1):
        match = _COMPOSE_IMAGE_RE.match(line)
        if match is None:
            continue
        raw = match.group(1)
        repo, digest = _split_ref(raw)
        refs.append(Ref(raw=raw, line=index, repo=repo, digest=digest))
    return refs


def extract_compose_dockerfiles_text(text: str) -> list[str]:
    """抽出 compose 里 `build.dockerfile:` 指名的 Dockerfile（**只取文件名**）。"""
    return [match.group(1) for match in _COMPOSE_DOCKERFILE_RE.finditer(text)]


def extract_dockerfile_refs(path: Path) -> list[DockerfileRef]:
    """抽一个 Dockerfile 里的 `FROM` 引用（带上文件名）。"""
    return [
        DockerfileRef(
            file=path.name,
            raw=ref.raw,
            line=ref.line,
            repo=ref.repo,
            digest=ref.digest,
        )
        for ref in extract_dockerfile_refs_text(path.read_text(encoding="utf-8"))
    ]


def extract_compose_refs(path: Path) -> list[Ref]:
    """抽出 compose 里所有 `image:` 引用。"""
    return extract_compose_refs_text(path.read_text(encoding="utf-8"))


def dockerfile_paths(repo_root: Path) -> list[Path]:
    """仓内**所有** Dockerfile（`pcs-backend/Dockerfile*`）⇒ ⇒ ⇒ 按名排序。"""
    backend = repo_root / "pcs-backend"
    if not backend.is_dir():
        return []
    return sorted(backend.glob("Dockerfile*"))


def check_text(
    dockerfiles: dict[str, str],
    compose_text: str,
    *,
    allow_empty: bool = False,
) -> list[str]:
    """核对各处引用 ⇒ 返回问题清单（空 = 过）。

    ⚠️ `allow_empty` 是**测试用的缝隙**（默认关）⇒ ⇒ ⇒ 只为让「变异自证」能
    把「空跑判失败」这条判据**改松** ⇒ ⇒ ⇒ 从而证明它**真的在管**。
    """
    problems: list[str] = []

    if not dockerfiles:
        if not allow_empty:
            problems.append("仓内**一个 Dockerfile 都没找到** ⇒ ⇒ ⇒ 空跑 ⇒ ⇒ ⇒ 判失败")
        return problems

    # ---- R1 / R2：每个 Dockerfile 的 FROM 都要钉 · 且全都一样 ----
    digests: dict[str, str] = {}
    base_repo: str | None = None
    for name, text in sorted(dockerfiles.items()):
        refs = extract_dockerfile_refs_text(text)
        if not refs:
            problems.append(f"`{name}` 里**一条 `FROM` 都没抽到** ⇒ ⇒ ⇒ 空跑 ⇒ ⇒ ⇒ 判失败")
            continue
        ref = refs[0]
        if ref.digest is None or not _DIGEST_RE.match(ref.digest):
            problems.append(
                f"`{name}` 第 {ref.line} 行的 `FROM {ref.raw}` **没钉 digest**"
                f"⇒ ⇒ ⇒ 基础镜像浮动 ⇒ ⇒ ⇒ 今天构建与明天构建可能不是同一个 ⇒ ⇒ ⇒ 缝还留着"
            )
            continue
        digests[name] = ref.digest
        if base_repo is None:
            base_repo = ref.repo
        elif ref.repo != base_repo:
            problems.append(
                f"`{name}` 用的是 `{ref.repo}`，而别的 Dockerfile 用 `{base_repo}`"
                f"⇒ ⇒ ⇒ 两个镜像**基础镜像不同** ⇒ ⇒ ⇒ 系统层分叉 ⇒ ⇒ ⇒ 修漏洞只覆盖一半"
            )

    if len(set(digests.values())) > 1:
        detail = "、".join(f"`{name}`={digest}" for name, digest in sorted(digests.items()))
        problems.append(
            f"各处钉的 digest **不一样**（{detail}）⇒ ⇒ ⇒ 钉了但不是同一个东西 ⇒ ⇒ ⇒ 缝还留着"
        )

    compose_refs = extract_compose_refs_text(compose_text)
    compose_dockerfiles = extract_compose_dockerfiles_text(compose_text)

    # ---- R3：compose 里**直接引用**基础仓库 ⇒ ⇒ ⇒ 必须钉同一个 digest ----
    if base_repo is not None:
        expected = digests.get(sorted(dockerfiles)[0]) if digests else None
        for ref in compose_refs:
            if ref.repo != base_repo:
                continue
            if ref.digest is None or not _DIGEST_RE.match(ref.digest):
                problems.append(
                    f"compose 第 {ref.line} 行的 `image: {ref.raw}` **没钉 digest**"
                    f"⇒ ⇒ ⇒ 那个服务**直接拉**（不 build）⇒ ⇒ ⇒ 浮动 tag ⇒ ⇒ ⇒ 缝还留着"
                )
            elif expected is not None and ref.digest != expected:
                problems.append(
                    f"compose 第 {ref.line} 行钉的是 `{ref.digest}`，"
                    f"而 Dockerfile 钉的是 `{expected}` ⇒ ⇒ ⇒ **两处不一致** ⇒ ⇒ ⇒ 缝还留着"
                )

    # ---- R4：每个 Dockerfile 都得有人构建 ----
    used = {Path(name).name for name in compose_dockerfiles}
    for name in sorted(dockerfiles):
        if name not in used:
            problems.append(
                f"`{name}` **没被 compose 的任何服务用上**（`build.dockerfile:` 里找不到它）"
                f"⇒ ⇒ ⇒ 没人构建它 ⇒ ⇒ ⇒ ⇒ 「这个镜像已打补丁」是**假的**"
                f"⇒ ⇒ ⇒ ⇒ 扫描闸只看得到构建出来的那个 ⇒ ⇒ ⇒ ⇒ 暴露被漏看（假绿）"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核对基础镜像的 digest 钉法（Dockerfile* + compose）")
    parser.add_argument("--root", default=None, help="仓库根（默认脚本所在仓库）")
    parser.add_argument("--list", action="store_true", help="只列抽到的引用")
    args = parser.parse_args(argv)

    repo_root = Path(args.root).resolve() if args.root else REPO_ROOT
    compose = repo_root / "docker-compose.yml"
    dockerfiles = dockerfile_paths(repo_root)

    if not compose.is_file():
        print(f"[FAIL] 文件不存在：{compose}", file=sys.stderr)
        return 1
    if not dockerfiles:
        print(f"[FAIL] 没找到任何 Dockerfile（{repo_root / 'pcs-backend' / 'Dockerfile*'}）", file=sys.stderr)
        return 1

    compose_refs = extract_compose_refs(compose)

    if args.list:
        for path in dockerfiles:
            for ref in extract_dockerfile_refs(path):
                print(
                    f"{path.name}:{ref.line}: {ref.raw} · repo={ref.repo} · digest={ref.digest or '—'}"
                )
        for ref in compose_refs:
            print(f"compose:{ref.line}: {ref.raw} · repo={ref.repo} · digest={ref.digest or '—'}")
        return 0

    print(f"=== 基础镜像 digest 钉法核对（{len(dockerfiles)} 个 Dockerfile）")
    problems = check_text(
        {path.name: path.read_text(encoding="utf-8") for path in dockerfiles},
        compose.read_text(encoding="utf-8"),
    )
    for problem in problems:
        print(f"[FAIL] {problem}", file=sys.stderr)
    if problems:
        print(
            "[FAIL] 基础镜像**没钉 digest** / **各处不一致** / **有镜像没人构建**"
            "⇒ ⇒ ⇒ 缝还留着 ⇒ ⇒ ⇒ 构建不可复现 ⇒ ⇒ ⇒ 漏洞修不掉也证明不了",
            file=sys.stderr,
        )
        return 1
    print("[OK]   所有 Dockerfile 钉的是同一个 digest，且都被 compose 用上")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
