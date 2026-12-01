"""`uv.lock` 里**不许有第三方索引/镜像 URL**（P10-F · F4-T2 收尾）。

## 为什么要有它

本仓的既有决策（`pyproject.toml` 的注释 + `Dockerfile` 的 build-arg 设计）：
**不写死镜像源** ⇒ ⇒ ⇒ 官方源是默认，第三方镜像只作为**可覆盖的 build-arg**
⇒ ⇒ ⇒ ⇒ 「仓库里不留镜像」（写死第三方源是**信任决策**，不是开发便利）。

⚠️ **2026-12-01 实测抓到过**：P10-E 手工搬包块进锁时（`attrs` / `interrogate` /
`py` / `tabulate`）⇒ ⇒ ⇒ **把镜像 URL 一起搬进去了** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 12 处 `mirrors.aliyun.com` 留在**锁文件**里 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 后果：① 违反上面的决策 ② **`docker build --frozen` 会去那个镜像拉包**
⇒ ⇒ ⇒ ⇒ ⇒ 镜像不可达的环境里**构建直接失败**（而 Dockerfile 的注释明说
⇒ ⇒ ⇒ ⇒ ⇒ 「依赖的**下载**走 `files.pythonhosted.org`（实测可达）⇒ 不受影响」）。

⇒ ⇒ ⇒ **所以要一条守卫**：锁里出现**任何非官方域名** ⇒ ⇒ ⇒ ⇒ **红**。

## 判据（两条，都要）

1. `source = { registry = "…" }` ⇒ ⇒ ⇒ 域名必须是 **`pypi.org`**
2. `sdist` / `wheels` 的 `url = "…"` ⇒ ⇒ ⇒ 域名必须是 **`files.pythonhosted.org`**

⚠️ **不许只看 `registry`** ⇒ ⇒ ⇒ 包体 URL 才是**真正下载**的地方
⇒ ⇒ ⇒ ⇒ 只断 registry ⇒ ⇒ ⇒ ⇒ 包体 URL 仍可能指着镜像。
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "uv.lock"

#: 官方域名（**唯一**允许出现在锁里的两个）
ALLOWED_REGISTRY_HOSTS = {"pypi.org"}
ALLOWED_FILE_HOSTS = {"files.pythonhosted.org"}

REGISTRY_RE = re.compile(r'source = \{ registry = "https?://([^/"]+)/')
URL_RE = re.compile(r'url = "https?://([^/"]+)/')


def _lock_text() -> str:
    assert LOCK.exists(), f"找不到 {LOCK}"
    return LOCK.read_text(encoding="utf-8")


def test_lock_has_no_third_party_registry():
    text = _lock_text()
    bad = sorted(
        {m.group(1) for m in REGISTRY_RE.finditer(text)}
        - ALLOWED_REGISTRY_HOSTS
    )
    assert not bad, (
        f"uv.lock 的 registry 指着**非官方域名** {bad} ⇒ ⇒ ⇒ "
        f"违反「不写死镜像源」⇒ ⇒ ⇒ 且 `docker build --frozen` 会去那儿拉包 "
        f"⇒ ⇒ ⇒ 镜像不可达的环境里构建直接失败"
    )


def test_lock_has_no_third_party_package_urls():
    text = _lock_text()
    bad = sorted({m.group(1) for m in URL_RE.finditer(text)} - ALLOWED_FILE_HOSTS)
    assert not bad, (
        f"uv.lock 的包体 URL 指着**非官方域名** {bad} ⇒ ⇒ ⇒ "
        f"（包体 URL 才是**真正下载**的地方 ⇒ ⇒ ⇒ 只断 registry 不够）"
    )


@pytest.mark.parametrize("marker", ["mirrors.aliyun.com", "pypi.tuna.tsinghua.edu.cn"])
def test_lock_has_no_known_mirror_hosts(marker):
    """具体的镜像域名也钉一遍（换域名时**别以为能躲开**）。"""
    assert marker not in _lock_text(), f"uv.lock 里出现了镜像域名 `{marker}`"


def test_lock_still_has_real_packages():
    """⚠️ **不许锁空** ⇒ ⇒ ⇒（空锁 ⇒ ⇒ ⇒ 上面的两条都会「绿」）。"""
    text = _lock_text()
    assert text.count("[[package]]") > 50, "锁里的包块少得离谱 ⇒ ⇒ ⇒ 锁是不是空了？"
