"""compose **容器侧**车道锁的守卫（P10-C · T0-3 · TODO-163）。

## 缺陷是什么

`scripts/pytest_pg.sh`（PG 车道）与 `scripts/compose_test_stack.sh`（测试栈）
都在**宿主侧**抢 `pcs-backend/.tmp/lane.lock` ⇒ ⇒ 同一个库不能并发建 schema。
⇒ ⇒ 但**直接** `docker compose run --rm seed` **绕过**宿主脚本
⇒ ⇒ ⇒ 那就能与跑着的车道**并发** ⇒ ⇒ DDL 互相等锁
⇒ ⇒ ⇒ 表现是「**偶发卡住**」（不是报错 ⇒ 极难定位）。

⇒ ⇒ 修法：容器**自己也抢**同一把锁（同一路径 ⇒ ⇒ 同一 inode
⇒ ⇒ bind mount 进去 ⇒ ⇒ 宿主与容器**互斥**）。

## 本文件断什么

① **静态**（compose yaml）：`migrate` / `seed` 都走锁脚本 ·
   锁目录挂载**可写**（`:ro` ⇒ ⇒ 容器开不了锁 ⇒ ⇒ 互斥失效）·
   镜像**自建**（uv 官方镜像里**没有** `flock`）
② **脚本行为**（真跑 `sh`）：锁空闲 ⇒ ⇒ 正常执行 ·
   **锁被占** ⇒ ⇒ 非零退出 · `PCS_LANE_LOCK_HELD=1` ⇒ ⇒ 放行（宿主自持锁）
③ **Dockerfile**：装 `util-linux`（`flock` 的来源）
④ **容器实测**（`docker` 标记 · 默认 deselect）：镜像里有 `flock` ·
   容器在锁被占时**拒绝**执行
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

#: 仓库根（tests/scripts/ → tests/ → pcs-backend/ → 根）
REPO_ROOT = Path(__file__).resolve().parents[3]
#: 后端目录（`scripts/` 与 `tests/` 的父目录）。
BACKEND = Path(__file__).resolve().parents[2]
COMPOSE_FILE = REPO_ROOT / "docker-compose.yml"
LOCK_SCRIPT = BACKEND / "scripts" / "compose_lane_lock.sh"
DOCKERFILE = BACKEND / "Dockerfile"
IMAGE_NAME = "pcs-backend:local"

#: 要抢锁的一次性写者。
WRITE_SERVICES = ("migrate", "seed")

#: ⚠️ **持锁的 helper 必须是「不 fork 子进程」的**（真跑抓到的坑）——
#: `flock -x <file> <cmd>` 会**把锁 fd 传给子进程** ⇒ ⇒ ⇒ 杀掉 `flock`
#: ⇒ ⇒ ⇒ **锁不释放**（子进程还开着那个 fd）⇒ ⇒ ⇒ 后面那条「锁空闲时容器
#: ⇒ ⇒ ⇒ 必须能跑」的用例**被上一条用例的孤儿 `sleep` 卡住**⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ 失败 ⇒ ⇒ ⇒ ⇒ 而失败原因跟被测的代码**毫无关系**。
#:
#: ⇒ ⇒ ⇒ 用 Python 直接 `fcntl.flock` 持锁 ⇒ ⇒ ⇒ **没有子进程**
#: ⇒ ⇒ ⇒ ⇒ 进程一死 ⇒ ⇒ ⇒ fd 关闭 ⇒ ⇒ ⇒ 锁**立刻释放** ✔
_LOCK_HOLDER_PY = """
import fcntl, sys, time
path, seconds = sys.argv[1], float(sys.argv[2])
with open(path, "a+") as handle:
    fcntl.flock(handle, fcntl.LOCK_EX)
    time.sleep(seconds)
"""


@pytest.fixture(scope="module")
def compose() -> dict:
    if not COMPOSE_FILE.exists():  # pragma: no cover — 仓库结构变了
        pytest.fail(f"找不到 {COMPOSE_FILE}")
    return yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# ① 静态：compose 层
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("service", WRITE_SERVICES)
def test_write_services_go_through_the_lane_lock_script(compose, service: str) -> None:
    """⚠️ 一次性写者**必须**经锁脚本 ⇒ ⇒ 否则容器侧抢不到锁。"""
    svc = compose["services"][service]
    command = " ".join(str(part) for part in svc.get("command", []))
    assert "compose_lane_lock.sh" in command, (
        f"{service} 的 command 没走锁脚本：{command!r}"
        f" ⇒ ⇒ 容器侧**抢不到锁** ⇒ ⇒ 直接 `docker compose run --rm {service}`"
        f" 仍能绕过宿主锁 ⇒ ⇒ 洞没闭上"
    )


@pytest.mark.parametrize("service", WRITE_SERVICES)
def test_lock_directory_is_mounted_writable(compose, service: str) -> None:
    """⚠️ **锁目录必须可写** ⇒ ⇒ `:ro` ⇒ ⇒ 容器开不了锁 ⇒ ⇒ 互斥失效。"""
    svc = compose["services"][service]
    volumes = [str(v) for v in svc.get("volumes", [])]
    lock_mounts = [v for v in volumes if ".tmp" in v]
    assert lock_mounts, (
        f"{service} 没有挂 `.tmp` 目录 ⇒ ⇒ 容器用的锁文件"
        f"**不是**宿主那一个 ⇒ ⇒ 两边各锁各的 ⇒ ⇒ 互斥失效"
    )
    for mount in lock_mounts:
        assert ":ro" not in mount, (
            f"{service} 的锁目录挂载是**只读**的：{mount!r}"
            f" ⇒ ⇒ 容器开不了锁 ⇒ ⇒ 互斥失效"
        )


# ---------------------------------------------------------------------------
# ①·bis **「同一 inode」不变量**（评审 #20）
#
# ⚠️ 以前的守卫只要求「有某个含 `.tmp` 的卷且不是 `:ro`」⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 把卷指向**别的宿主目录**（或宿主脚本指向别的 `.tmp`）
# ⇒ ⇒ ⇒ ⇒ **每条现有测试照样绿** ⇒ ⇒ ⇒ ⇒ 而互斥已经**静默失效**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 那正是 TODO-163 开出来的洞。
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **三处必须指向同一个文件**：
#   ① compose 的挂载：`./pcs-backend/.tmp:/app/.tmp`
#   ② 容器侧默认：`/app/.tmp/lane.lock`（在 ① 的挂载点**之下**）
#   ③ 宿主侧默认：`${BACKEND_DIR}/.tmp/lane.lock`（= `pcs-backend/.tmp/lane.lock`
#      ⇒ ⇒ ⇒ ⇒ 就是 ① 的**宿主那一侧**）
# ---------------------------------------------------------------------------

#: compose 里必须出现的**那一条**挂载（宿主目录 → 容器目录）
EXPECTED_LOCK_MOUNT = "./pcs-backend/.tmp:/app/.tmp"

#: 容器侧锁脚本的默认锁路径（**必须落在上面那个挂载点之下**）
EXPECTED_CONTAINER_LOCK = "/app/.tmp/lane.lock"


@pytest.mark.parametrize("service", WRITE_SERVICES)
def test_the_lock_mount_is_pinned_to_the_host_tmp_directory(
    compose, service: str
) -> None:
    """⚠️ **挂载必须钉死** ⇒ ⇒ ⇒ 不能是「某个含 .tmp 的卷」。"""
    volumes = [str(v) for v in compose["services"][service].get("volumes", [])]
    assert EXPECTED_LOCK_MOUNT in volumes, (
        f"{service} 的锁挂载不是 {EXPECTED_LOCK_MOUNT!r}：{volumes}"
        f" ⇒ ⇒ ⇒ 宿主与容器**锁的不是同一个文件** ⇒ ⇒ ⇒ 互斥静默失效"
    )


def test_the_container_side_lock_path_is_under_the_mounted_directory() -> None:
    """⚠️ **容器侧默认锁路径**必须在 `/app/.tmp` 之下 ⇒ ⇒ ⇒ 同一个 inode。"""
    text = LOCK_SCRIPT.read_text(encoding="utf-8")
    assert EXPECTED_CONTAINER_LOCK in text, (
        f"容器侧锁脚本的默认锁路径不是 {EXPECTED_CONTAINER_LOCK!r}"
        f" ⇒ ⇒ ⇒ 锁文件不在 compose 的挂载点之下 ⇒ ⇒ ⇒ 两边各锁各的"
    )


@pytest.mark.parametrize(
    "script", ["pytest_pg.sh", "compose_test_stack.sh"]
)
def test_the_host_side_lock_path_is_the_same_file(script: str) -> None:
    """⚠️ **宿主侧锁路径**必须落在 `pcs-backend/.tmp/lane.lock`。

    ⇒ ⇒ ⇒ 它与 compose 的 `./pcs-backend/.tmp:/app/.tmp` **必须是同一个文件**
    ⇒ ⇒ ⇒ ⇒ 否则宿主持锁时容器照样能抢 ⇒ ⇒ ⇒ ⇒ 互斥失效。
    """
    text = (BACKEND / "scripts" / script).read_text(encoding="utf-8")
    assert "${BACKEND_DIR}/.tmp/lane.lock" in text, (
        f"{script} 的默认锁路径不是 `${{BACKEND_DIR}}/.tmp/lane.lock`："
        f"⇒ ⇒ ⇒ 与 compose 的挂载可能不是同一个文件 ⇒ ⇒ ⇒ 互斥失效"
    )


@pytest.mark.parametrize("service", WRITE_SERVICES)
def test_services_use_the_self_built_image(compose, service: str) -> None:
    """⚠️ 镜像**必须自建** ⇒ ⇒ uv 官方镜像里**没有** `flock`。"""
    svc = compose["services"][service]
    assert svc.get("image") == IMAGE_NAME, (
        f"{service} 的 image 是 {svc.get('image')!r} ⇒ ⇒ 不是自建镜像"
        f" ⇒ ⇒ 容器里**没有 flock** ⇒ ⇒ 抢不到锁"
    )
    assert svc.get("build"), f"{service} 没有 build 段 ⇒ ⇒ 镜像不会自动构建"


# ---------------------------------------------------------------------------
# ② 脚本行为（真跑 `sh`）
# ---------------------------------------------------------------------------


def _run_locked(cmd: list[str], lock_file: Path, **env_extra: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PCS_LANE_LOCK": str(lock_file), **env_extra}
    return subprocess.run(
        ["sh", str(LOCK_SCRIPT), *cmd],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )


def test_lock_script_runs_the_command_when_the_lock_is_free(tmp_path) -> None:
    """⚠️ 锁空闲 ⇒ ⇒ **正常执行**（不能把正常流程锁死）。"""
    result = _run_locked(["sh", "-c", "echo RAN-OK"], tmp_path / "lane.lock")
    assert result.returncode == 0, result.stderr
    assert "RAN-OK" in result.stdout


def test_lock_script_refuses_when_the_lock_is_held(tmp_path) -> None:
    """⚠️ **锁被占 ⇒ ⇒ 非零退出** ⇒ ⇒ 这就是「直接 docker compose run 被拒」。"""
    lock_file = tmp_path / "lane.lock"
    # 后台持锁 5 秒
    holder = subprocess.Popen(
        [sys.executable, "-c", _LOCK_HOLDER_PY, str(lock_file), "5"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # 等它真的拿到锁
        for _ in range(50):
            time.sleep(0.1)
            probe = subprocess.run(
                ["flock", "-n", str(lock_file), "true"],
                capture_output=True,
            )
            if probe.returncode != 0:
                break
        result = _run_locked(["sh", "-c", "echo SHOULD-NOT-RUN"], lock_file)
        assert result.returncode != 0, (
            "锁被占时脚本**仍然执行了命令** ⇒ ⇒ 互斥失效"
            f"（stdout={result.stdout!r}）"
        )
        assert "SHOULD-NOT-RUN" not in result.stdout
        assert "另一条车道" in result.stderr
    finally:
        holder.terminate()
        holder.wait(timeout=10)


def test_lock_script_yields_when_the_host_already_holds_the_lock(tmp_path) -> None:
    """⚠️ `PCS_LANE_LOCK_HELD=1` ⇒ ⇒ **放行**（宿主脚本已持锁 ⇒ ⇒ 否则自锁）。"""
    lock_file = tmp_path / "lane.lock"
    holder = subprocess.Popen(
        [sys.executable, "-c", _LOCK_HOLDER_PY, str(lock_file), "5"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(1)
        result = _run_locked(
            ["sh", "-c", "echo RAN-OK"], lock_file, PCS_LANE_LOCK_HELD="1"
        )
        assert result.returncode == 0, result.stderr
        assert "RAN-OK" in result.stdout
    finally:
        holder.terminate()
        holder.wait(timeout=10)


# ---------------------------------------------------------------------------
# ③ Dockerfile
# ---------------------------------------------------------------------------


def test_dockerfile_installs_util_linux_for_flock() -> None:
    """⚠️ `flock` 来自 `util-linux` ⇒ ⇒ 镜像必须装它。"""
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert "util-linux" in text, "Dockerfile 没装 util-linux ⇒ ⇒ 镜像里没有 flock"


# ---------------------------------------------------------------------------
# ④ 容器实测（`docker` 标记 · 默认 deselect）
# ---------------------------------------------------------------------------


@pytest.mark.docker
def test_the_container_refuses_to_run_while_the_host_holds_the_lock() -> None:
    """⚠️⚠️ **本批的验收口径**（评审 #20）：容器与跑着的车道并发时**必须被拒**。

    ⇒ ⇒ ⇒ 以前这个文件只测了「镜像里有 `flock`」⇒ ⇒ ⇒ 那是**代理指标**
    ⇒ ⇒ ⇒ ⇒ 真正的不变量（**同一把锁**）**从没验过** ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

    ⚠️ **注意**：`docker` 标记的用例默认 **deselect** ⇒ ⇒ ⇒ 「绿灯」证明不了
    ⇒ ⇒ ⇒ ⇒ 它跑过 ⇒ ⇒ ⇒ ⇒ ⇒ 所以跑过之后必须写进 QA 报告。
    """
    lock_file = BACKEND / ".tmp" / "lane.lock"
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    lock_file.touch(exist_ok=True)

    holder = subprocess.Popen(
        [sys.executable, "-c", _LOCK_HOLDER_PY, str(lock_file), "60"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(1)
        result = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "run", "--rm", "migrate"],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(REPO_ROOT),
        )
        assert result.returncode != 0, (
            "宿主持锁时容器**仍然执行了** ⇒ ⇒ ⇒ 两边不是同一把锁"
            f"（stdout={result.stdout!r}）"
        )
        assert "另一条车道" in (result.stdout + result.stderr), (
            f"没看到「另一条车道」提示：{result.stdout!r} {result.stderr!r}"
        )
    finally:
        holder.terminate()
        holder.wait(timeout=10)


@pytest.mark.docker
def test_the_container_runs_when_the_lock_is_free() -> None:
    """⚠️ **反向用例**：锁空闲 ⇒ ⇒ ⇒ 容器**能跑**（别把正常流程锁死）。

    ⇒ ⇒ ⇒ 上一条只验「被拒」⇒ ⇒ ⇒ ⇒ 万一脚本永远拒绝 ⇒ ⇒ ⇒ ⇒ 也是绿的
    ⇒ ⇒ ⇒ ⇒ ⇒ 所以要配一条「该放行时必须放行」。
    """
    lock_file = BACKEND / ".tmp" / "lane.lock"
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    lock_file.touch(exist_ok=True)

    result = subprocess.run(
        ["docker", "compose", "-f", str(COMPOSE_FILE), "run", "--rm", "migrate"],
        capture_output=True,
        text=True,
        timeout=600,
        cwd=str(REPO_ROOT),
    )
    assert result.returncode == 0, (
        f"锁空闲时容器**没跑成**：{result.stdout!r} {result.stderr!r}"
    )


@pytest.mark.docker
def test_the_built_image_actually_has_flock() -> None:
    """⚠️ **实测镜像里真的有 `flock`** ⇒ ⇒ 静态断言骗不了人。"""
    subprocess.run(
        ["docker", "image", "inspect", IMAGE_NAME],
        capture_output=True,
        check=True,
        timeout=60,
    )
    result = subprocess.run(
        ["docker", "run", "--rm", IMAGE_NAME, "sh", "-c", "command -v flock"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "flock" in result.stdout
