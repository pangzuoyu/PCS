# PCS 后端**生产镜像**（P10-C · T0-1 · TODO-163 的容器侧前提）
#
# ## 这个镜像解决什么
#
# ① **`flock`**（`util-linux`）⇒ ⇒ compose 的 `migrate` / `seed` 两个
#    **一次性写者**要抢**同一把车道锁**（`pcs-backend/.tmp/lane.lock`）
#    ⇒ ⇒ 否则直接 `docker compose run --rm seed` 能**绕过**宿主侧的锁
#    ⇒ ⇒ 与跑着的 PG 车道**并发**建 schema ⇒ ⇒ DDL 互相等锁 ⇒ ⇒
#    表现是「**偶发卡住**」（不是报错 ⇒ 极难定位）。
#    ⇒ ⇒ 见 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`。
#
# ② **预装依赖**（`uv sync --frozen`）⇒ ⇒ 容器**起得来不靠网络**
#    ⇒ ⇒ 部署时不需要「进容器再装一遍」。
#
# ## ⚠️ **不装 `fonts-noto-cjk`**（PDF 渲染的坑）
#
# `reportlab` 要求 TrueType **轮廓** ⇒ ⇒ apt 的 `fonts-noto-cjk` 装出来是
# `.ttc` + CFF 轮廓 ⇒ ⇒ 报 `TTFError: postscript outlines are not supported`
# ⇒ ⇒ 真正管用的是**宿主主机**的 `pcs-backend/fonts/NotoSansSC-Regular.ttf`
# （`uv run python scripts/build_report_font.py` 生成 · gitignore）
# ⇒ ⇒ ⇒ **装进镜像反而制造第二个坏候选** ⇒ ⇒ 不装。
#
# ## ⚠️ **镜像源不写死**（本仓的既有决策 · 评审 #26）
#
# `pyproject.toml` 写着：「**不写死镜像源** ⇒ ⇒ 写进仓库 ⇒ ⇒ 全仓依赖的
# URL 都指向第三方镜像 ⇒ ⇒ 那是**信任决策**，不是开发便利」⇒ ⇒ ⇒ 本文件
# **默认走官方源**，第三方镜像只作为**可覆盖的 build-arg** ⇒ ⇒ ⇒
# 由运营侧在构建时指定。
#
# ⚠️ **本机例外**（实测）：`pypi.org` **本机不可达** ⇒ ⇒ ⇒ 本机构建要显式
# 覆盖 ⇒ ⇒ ⇒
#
#     docker build --build-arg UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
#         --build-arg DEBIAN_MIRROR=https://mirrors.aliyun.com/debian \
#         -t pcs-backend:local pcs-backend
#
# ⇒ ⇒ `uv.lock` 里的哈希**对同一份包不变** ⇒ ⇒ `--frozen` 仍然成立。
#
# ## ⚠️ **`.dockerignore` 是「不装凭据」的闸**（评审 #3 · P0/P1）
#
# `COPY . /app` 拷的是**构建上下文 = 工作目录** ⇒ ⇒ ⇒ **`.gitignore` 不管用**
# ⇒ ⇒ ⇒ 没有 `.dockerignore` 时 `.env`（库口令 + **JWT 签名密钥** +
# `ENV=development` + mock 登录开关）**会被烘进镜像层** ⇒ ⇒ ⇒ 可签任意 JWT。
# ⇒ ⇒ ⇒ **`pcs-backend/.dockerignore` 必须存在** ⇒ ⇒ ⇒ 别删它。
#
# ## ⚠️ **默认 `ENV=production`**（fail-closed · 评审 #1）
#
# 镜像默认**生产模式** ⇒ ⇒ ⇒ 生产断言（`SECRET_KEY` 必填 · CORS · JWT
# iss/aud）**全部生效** ⇒ ⇒ ⇒ 没配 `SECRET_KEY` ⇒ ⇒ **容器直接起不来**
# ⇒ ⇒ ⇒ **这正是要的**（fail-closed）⇒ ⇒ ⇒ compose 的 `migrate` / `seed`
# 两个**一次性写者**显式声明 `ENV=development`（它们不发令牌 ⇒ ⇒ 不需要
# 那些断言 ⇒ ⇒ ⇒ 别让它们去触发生产断言）。
#
# ## 用法
#
#     docker build --network host -t pcs-backend:local pcs-backend
#     docker run --rm -p 8000:8000 -e SECRET_KEY=<>=32 字节> -e DATABASE_URL=... \
#         pcs-backend:local
#
# ⚠️ **本机要覆盖镜像源**（`pypi.org` / `deb.debian.org` 在本机不稳 ⇒ 实测
# `deb.debian.org` 拉 8.8 MB 的 `Packages` 会**连接重置** ⇒ 11 分钟后失败）：
#
#     docker build --network host \
#         --build-arg UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
#         --build-arg DEBIAN_MIRROR=https://mirrors.aliyun.com/debian \
#         --build-arg DEBIAN_SECURITY_MIRROR=https://mirrors.aliyun.com/debian-security \
#         -t pcs-backend:local pcs-backend
#
# ⚠️⚠️ **`--network host` 是必需的**（2026-12-01 · P10-F · F4 实测）：
# 锁里的包体 URL 指的是 **`files.pythonhosted.org`**（官方域名 ⇒ ⇒ ⇒ 「不写死镜像源」）
# ⇒ ⇒ ⇒ 而 docker build 默认走**bridge 网络** ⇒ ⇒ ⇒ 实测**从 bridge 拉不动
# `files.pythonhosted.org`**（构建被静默中断）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须** `--network host`
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （`docker-compose.yml` 的 `build.network: host` **已经这么设了** ✔
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 但**手工 docker build** 这条命令以前没写 ⇒ ⇒ ⇒ ⇒ ⇒ 补上）。
#
# ⚠️ **不要**再 `--env-file pcs-backend/.env` ⇒ ⇒ 那正是把开发态（含
# `PCS_ENABLE_MOCK_LOGIN=true`）灌进「生产镜像」的路径（评审 #1）⇒ ⇒ ⇒
# 生产镜像**只认显式 `-e` 的变量**。
#
# ⚠️ 源码 baked in ⇒ ⇒ **改代码要重新构建** ⇒ ⇒ 日常开发仍用
# `docker-compose.yml` 里的**源码挂载**（本镜像也可只当「带 flock 的
# uv 环境」用 ⇒ ⇒ 挂载覆盖 `/app` 即可）。
FROM ghcr.io/astral-sh/uv:python3.12-trixie-slim@sha256:aaa014c13a1440b307ca45e18a8e70258f3045b48ca5f54ad29b90bd83446eb2

# ⚠️ **基础镜像钉 digest**（TODO-221）⇒ ⇒ ⇒ 今天构建与明天构建**拿到的同一个**基础镜像
# ⇒ ⇒ ⇒ ⚠️ **但钉 digest 修不了漏洞** ⇒ ⇒ ⇒ 它只是**冻结**（冻结住旧 Debian 包）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 真正的修法在下面那一步：「**重建时把安全更新装上**」
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **刷新 digest 的流程**：改这个 sha256 ⇒ ⇒ ⇒ 重跑本文件的构建
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

#: pypi 源（**默认官方** ⇒ ⇒ 第三方镜像只作 build-arg 覆盖 ⇒ 评审 #26）
ARG UV_INDEX_URL=https://pypi.org/simple/
#: apt 主仓源（同上 · **默认官方**）
ARG DEBIAN_MIRROR=https://deb.debian.org/debian
#: ⚠️ **apt 安全仓源** —— 与主仓**不是同一个路径** ⇒ ⇒ ⇒ `${DEBIAN_MIRROR}/debian-security`
#: ⇒ ⇒ ⇒ 对镜像站（阿里云等）**是错的** ⇒ ⇒ ⇒ ⇒ 实测报 `does not have a Release file`
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
ARG DEBIAN_SECURITY_MIRROR=https://deb.debian.org/debian-security

#: ⚠️ **下载超时 / 重试次数**（**可按网络状况调** · TODO-212）
#: ⇒ ⇒ ⇒ 默认 600 s / 10 次是给「**慢但通**」的网络留的 ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ 而**网络不稳**时（实测本轮：单个 wheel 600 s 超时 × 重试 ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ 一轮构建 > 25 分钟仍没下完）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **失败快比重试久好** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
ARG UV_HTTP_TIMEOUT=600
ARG UV_HTTP_RETRIES=10

# ⚠️ **`ENV=production` 是 fail-closed 的闸**（评审 #1）⇒ ⇒ ⇒ 没配
# `SECRET_KEY` ⇒ ⇒ 容器**起不来**（生产断言在 `app/core/config.py` 里）
ENV ENV=production \
    UV_INDEX_URL=${UV_INDEX_URL} \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_CACHE_DIR=/opt/uvcache \
    UV_HTTP_TIMEOUT=${UV_HTTP_TIMEOUT} \
    UV_HTTP_RETRIES=${UV_HTTP_RETRIES} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_INDEX_URL=${UV_INDEX_URL} \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH="/opt/venv/bin:${PATH}"

# ⚠️ **Debian 的安全更新**（TODO-221）⇒ ⇒ ⇒ 系统层 28 条 HIGH/CRITICAL 的**真正修法**
#
# ⚠️ **钉 digest 修不了它** ⇒ ⇒ ⇒ 钉住只是**冻结**（冻结住 28 条漏洞）
# ⇒ ⇒ ⇒ 真正修掉的是「**重建时把安全更新装上**」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **fail-closed** ⇒ ⇒ ⇒ apt 连续失败 ⇒ ⇒ ⇒ **构建失败**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 绝不允许「apt 拉不动 ⇒ 悄悄出一份带旧安全包的镜像」
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （那正是假绿）
#
# ⚠️ **本机实测**（2026-12-12）：`deb.debian.org` 在容器里拉 8.8 MB 的 `Packages`
# ⇒ ⇒ ⇒ 会**连接重置** ⇒ ⇒ ⇒ 实测 **11 分钟后失败** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 换**国内镜像站**（阿里云）⇒ ⇒ ⇒ 同一脚本**秒级**完成
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ⚠️ **构建要显式覆盖镜像源**（本机 `pypi.org` / `deb.debian.org` 都不稳）：
#
#     docker build --network host \
#         --build-arg UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
#         --build-arg DEBIAN_MIRROR=https://mirrors.aliyun.com/debian \
#         --build-arg DEBIAN_SECURITY_MIRROR=https://mirrors.aliyun.com/debian-security \
#         -t pcs-backend:local pcs-backend
#
# ⚠️ **安全仓的路径与主仓不同** ⇒ ⇒ ⇒ 阿里云是 `…/debian` + `…/debian-security` 两个源
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
COPY scripts/docker_apt_security_upgrade.sh /tmp/docker_apt_security_upgrade.sh
RUN set -eux; \
    sh /tmp/docker_apt_security_upgrade.sh; \
    rm -f /tmp/docker_apt_security_upgrade.sh; \
    if ! command -v flock >/dev/null 2>&1; then \
      apt-get update -qq && \
      apt-get install -y --no-install-recommends util-linux ca-certificates; \
    fi; \
    command -v flock

# ⚠️ **升级 `pip` 自身**（TODO-293）⇒ ⇒ ⇒ 基础镜像里烤的是 **pip 25.0.1**
# ⇒ ⇒ ⇒ 那个版本**自身**带 CVE（扫描闸的 `python-pkg` 段会报出来）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **钉 digest 修不了它**（跟 Debian 那批一样：钉住 = 冻结旧的）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ⚠️ **源跟着 `UV_INDEX_URL` 走**（上面 ENV 里的 `PIP_INDEX_URL`）⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 本机构建覆盖 `UV_INDEX_URL` ⇒ ⇒ ⇒ 这一步也跟着走镜像源（不写死第三方源）。
RUN pip install --no-cache-dir -U pip \
    && pip --version

WORKDIR /app

# ⚠️ **先拷源码**（生产镜像 = 源码 baked in）
# ⚠️ ⚠️ **源码必须先于 `uv sync`** —— hatchling 的 `force-include` 要读
#    `app/services/psychro/data/behr_coefficients.json`（实测：先 sync
#    ⇒ ⇒ FileNotFoundError: Forced include not found）。
# ⚠️ ⚠️ **`COPY` 前必须有 `.dockerignore`** —— 它是「`.env` 不进镜像层」的
#    唯一闸（评审 #3）⇒ ⇒ ⇒ **别删 `pcs-backend/.dockerignore`**。
COPY . /app

# ⚠️ **装项目本体** ⇒ ⇒ 容器内 `uv run --frozen` **不需要**构建后端
# ⇒ ⇒ ⇒ 也不碰网络（hatchling 已在镜像里 ⇒ ⇒ 不用现装）。
# ⚠️ **但挂载源码时不能被它盖住** ⇒ ⇒ `PYTHONPATH=/app`（见上面 ENV）
# ⇒ ⇒ ⇒ PYTHONPATH 排在 site-packages **之前** ⇒ ⇒ ⇒ 挂载的源码优先 ✔
#
# ⚠️⚠️ **BuildKit 缓存挂载**（TODO-212）—— 这一步要下 ~150 MB 的 wheel
# （numpy 15.9MB / scipy / pandas / chemicals 21.3MB …）
# ⇒ ⇒ ⇒ **构建中途失败 / 被 harness 杀掉** ⇒ ⇒ ⇒ 没有缓存 ⇒ ⇒ ⇒ **下次从零再下**
# ⇒ ⇒ ⇒ ⇒ ⇒ （实测：一次构建 > 10 分钟 ⇒ ⇒ ⇒ 失败率不低 ⇒ ⇒ ⇒ 重下是**分钟级**浪费）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `--mount=type=cache` ⇒ ⇒ ⇒ 下载缓存**跨构建保留**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⚠️ **缓存挂载**不进镜像层 ⇒ ⇒ ⇒ 镜像**照样小** ✔（与下面 `rm -rf /opt/uvcache` 不冲突：
# 那一步在**另一个 RUN** 里 ⇒ ⇒ ⇒ 操作的是镜像里的**空目录** ⇒ ⇒ ⇒ 不是缓存本身）。
#
# ⚠️⚠️ **缓存挂载是「跨构建共享」的 ⇒ ⇒ ⇒ 并发构建会互踩 uv 的锁**（实测 · TODO-212）
# ⇒ ⇒ ⇒ ⇒ ⇒ 两个构建**并发** ⇒ ⇒ ⇒ ⇒ ⇒ 第二个报
# ⇒ ⇒ ⇒ ⇒ ⇒ `Failed to acquire lock on the distribution cache` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⚠️ ⇒ ⇒ ⇒ **构建必须串行**（CI 天然串行 ⇒ ⇒ ⇒ 没问题）
# ⚠️ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⚠️ ⇒ ⇒ ⇒ **本机实测：缓存没保住下载**（每轮都在重下）⇒ ⇒ ⇒ 原因未查明
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
RUN --mount=type=cache,target=/opt/uvcache uv sync --frozen --no-dev

# 非 root 运行（生产镜像的基线）
#
# ⚠️ **删掉 uv 缓存** ⇒ ⇒ ① 镜像小 ② `chown -R` 快（缓存里是上万个文件）
# ⇒ ⇒ ⇒ 实测 `chown -R /opt/uvcache` 要好几分钟）⇒ ⇒ ⇒ 运行时用不到它。
# ⚠️⚠️ **`/opt/uvcache` 删了之后必须**重建**（真跑抓到的坑 · 评审批次）——
#    `UV_CACHE_DIR=/opt/uvcache`（上面的 ENV）⇒ ⇒ ⇒ 容器里 `uv run`
# ⇒ ⇒ ⇒ 启动时要**创建**这个目录 ⇒ ⇒ ⇒ 而 `/opt` 属 root ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 非 root 的 `pcs`（uid 10001）**建不出来** ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ `error: Failed to initialize cache at /opt/uvcache: Permission denied`
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ compose 的 `migrate` / `seed` **在生产镜像里跑不起来**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （容器侧车道锁都还没轮到 ⇒ ⇒ ⇒ 就先死了）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ⇒ ⇒ ⇒ ⇒ ⇒ **空目录**（不是缓存内容）⇒ ⇒ ⇒ 镜像照样小 ✔
RUN rm -rf /opt/uvcache \
 && mkdir -p /opt/uvcache \
 && useradd --create-home --uid 10001 pcs \
 && chown -R pcs:pcs /app /opt/venv /opt/uvcache
USER pcs

EXPOSE 8000

# ⚠️ **不用 `uv run`** ⇒ ⇒ venv 已装好 ⇒ ⇒ 启动**不碰网络**
# ⚠️ `--host 0.0.0.0` ⇒ ⇒ 容器外可达 ⇒ ⇒ ⇒ **无鉴权的 `/metrics` 也可达**
# ⇒ ⇒ ⇒ 生产部署要么**不映射宿主端口**，要么给 `/metrics` 配共享密钥闸
# （`METRICS_TOKEN` ⇒ 见 `app/api/v1/metrics.py` · 评审 #13）。
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
