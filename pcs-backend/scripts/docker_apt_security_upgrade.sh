#!/bin/sh
# 把 **Debian 的安全更新**吸收进镜像层（TODO-221）。
#
# ## 为什么要有它
#
# 基础镜像 `ghcr.io/astral-sh/uv:python3.12-<发行版>-slim` 的 tag 长期没动过
# ⇒ ⇒ ⇒ 里面的 Debian 包停在旧版本 ⇒ ⇒ ⇒ 系统层扫描出一批 HIGH/CRITICAL
# ⇒ ⇒ ⇒ （openssl 20 · util-linux 2 · dpkg 2 · libcap2 1 · gzip / libtasn1 / libgcrypt20 3）
#
# ⚠️ **发行版代号必须动态取**（TODO-287 · 换 trixie 之后**不许**再写死 `bookworm`）
# ⇒ ⇒ ⇒ 写死 ⇒ ⇒ ⇒ trixie 镜像里会装 **bookworm 的包** ⇒ ⇒ ⇒ glibc 版本错配
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 取不到代号 ⇒ ⇒ ⇒ **停下**（fail-closed）⇒ ⇒ ⇒ 不猜。
#
# ⚠️ **钉 digest 修不了这个** ⇒ ⇒ ⇒ 钉住只是**冻结**（冻结住 28 条漏洞）
# ⇒ ⇒ ⇒ 真正把漏洞**修掉**的是「**重建时把安全更新装上**」⇒ ⇒ ⇒ 就是本脚本。
#
# ## 关键口径
#
# - **fail-closed** ⇒ ⇒ ⇒ apt 连续失败 ⇒ ⇒ ⇒ **构建失败** ⇒ ⇒ ⇒
#   绝不允许「apt 拉不动 ⇒ 悄悄出一份带旧安全包的镜像」（那正是假绿）；
# - **镜像源不写死** ⇒ ⇒ ⇒ 默认**官方源**（评审 #26）⇒ ⇒ ⇒
#   第三方镜像只作 **build-arg 覆盖**（本机 `pypi.org` / `deb.debian.org` 不稳 ⇒ ⇒ ⇒
#   构建时传 `--build-arg DEBIAN_MIRROR=… --build-arg DEBIAN_SECURITY_MIRROR=…`）；
# - ⚠️ **安全仓的路径与主仓不同** ⇒ ⇒ ⇒ `…/debian` 与 `…/debian-security` 是**两个**源
#   ⇒ ⇒ ⇒ （旧写法 `${DEBIAN_MIRROR}/debian-security` ⇒ ⇒ ⇒ 对阿里云这种镜像站**是错的**
#   ⇒ ⇒ ⇒ ⇒ 实测报 `does not have a Release file`）⇒ ⇒ ⇒ ⇒ 两个 ARG 分开。
set -eu

MAIN="${DEBIAN_MIRROR:-https://deb.debian.org/debian}"
SEC="${DEBIAN_SECURITY_MIRROR:-https://deb.debian.org/debian-security}"

#: ⚠️ **发行版代号** —— 从 `/etc/os-release` 取（`bookworm` / `trixie` / …）
CODENAME="$(. /etc/os-release && printf '%s' "${VERSION_CODENAME:-}")"
if [ -z "${CODENAME}" ]; then
    echo "[FAIL] /etc/os-release 里没有 VERSION_CODENAME ⇒ ⇒ ⇒ 不猜 ⇒ ⇒ ⇒ 停下" >&2
    exit 1
fi

printf 'deb %s %s main\ndeb %s %s-updates main\ndeb %s %s-security main\n' \
    "${MAIN}" "${CODENAME}" "${MAIN}" "${CODENAME}" "${SEC}" "${CODENAME}" \
    >/etc/apt/sources.list
rm -f /etc/apt/sources.list.d/debian.sources

for attempt in 1 2 3; do
    if apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y -qq; then
        rm -rf /var/lib/apt/lists/*
        exit 0
    fi
    echo "[WARN] apt 第 ${attempt} 次失败 ⇒ ⇒ 重试" >&2
    sleep 5
done

echo "[FAIL] apt 连续 3 次失败 ⇒ ⇒ ⇒ 不允许带着旧的安全包出镜像" >&2
exit 1
