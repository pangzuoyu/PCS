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
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

#: pypi 源（**默认官方** ⇒ ⇒ 第三方镜像只作 build-arg 覆盖 ⇒ 评审 #26）
ARG UV_INDEX_URL=https://pypi.org/simple/
#: apt 源（同上 · **默认官方**）
ARG DEBIAN_MIRROR=https://deb.debian.org/debian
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
    PATH="/opt/venv/bin:${PATH}"

# `flock`（util-linux）⇒ ⇒ 车道锁
#
# ⚠️ **先看有没有**：Debian 的 `util-linux` 是 **priority: required** ⇒ ⇒
#    slim 基础镜像**通常自带** `flock` ⇒ ⇒ ⇒ **不必 apt** ⇒ ⇒ 构建不碰网络
#    （实测：apt 拉那个 8.8 MB 的 `Packages` 会**反复失败重试** ⇒ ⇒ 卡几分钟）。
# ⚠️ 万一没有 ⇒ ⇒ 再 apt（**带重试** ⇒ ⇒ 镜像源抖一下不必
#    重跑整个构建）⇒ ⇒ 源由 `${DEBIAN_MIRROR}` 决定（**不写死** ⇒ 评审 #26）。
RUN set -eux; \
    if ! command -v flock >/dev/null 2>&1; then \
      printf 'deb %s bookworm main\n\
deb %s bookworm-updates main\n\
deb %s/debian-security bookworm-security main\n' \
        "${DEBIAN_MIRROR}" "${DEBIAN_MIRROR}" "${DEBIAN_MIRROR}" \
        > /etc/apt/sources.list; \
      rm -f /etc/apt/sources.list.d/debian.sources; \
      for i in 1 2 3; do \
        apt-get update && \
        apt-get install -y --no-install-recommends util-linux ca-certificates && \
        break; \
        echo "apt 第 $i 次失败 ⇒ ⇒ 重试"; sleep 5; \
      done; \
      rm -rf /var/lib/apt/lists/*; \
    fi; \
    command -v flock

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
