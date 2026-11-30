"""Prometheus 容器入口脚本的守卫（P10-C · 评审 #9 / #13）。

## 为什么这个文件在 `pcs-backend/tests/` 下

`deploy/prometheus/entrypoint.sh` 在**仓库根**（不在后端包里）⇒ ⇒ ⇒ 而本仓
**只有后端这一套 pytest** ⇒ ⇒ ⇒ ⇒ 仓库根的脚本没有别的落点 ⇒ ⇒ ⇒ 放这儿
⇒ ⇒ ⇒（`tests/scripts/` 已经是「仓内脚本的守卫」的落点）。

## 本文件断什么

1. ⚠️ **抓取目标可配**（评审 #9）—— 模板里的 `__PCS_BACKEND_TARGET__`
   ⇒ ⇒ ⇒ 会被 `PCS_BACKEND_TARGET` 替换 ⇒ ⇒ ⇒ 换端口**不用改仓库**。
2. ⚠️ **令牌文件在 ⇒ ⇒ ⇒ 才加 `bearer_token_file`**（评审 #13）
   ⇒ ⇒ ⇒ 不在 ⇒ ⇒ ⇒ 那行保持**注释** ⇒ ⇒ ⇒ YAML 依然合法
   ⇒ ⇒ ⇒ ⇒（Prometheus 见到不存在的 `bearer_token_file` 会**拒绝启动**）。
3. ⚠️ **模板缺失 ⇒ ⇒ ⇒ 响亮地退出**（不是渲染出半截配置）。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

#: 仓库根（`tests/scripts/` ⇒ ⇒ ⇒ 上三级）
REPO_ROOT = Path(__file__).resolve().parents[3]
ENTRYPOINT = REPO_ROOT / "deploy" / "prometheus" / "entrypoint.sh"
TEMPLATE = REPO_ROOT / "deploy" / "prometheus" / "prometheus.yml"


def _render(tmp_path: Path, **env: str) -> str:
    """跑一遍渲染（`PROM_RENDER_ONLY=1` ⇒ ⇒ ⇒ 不 exec prometheus）。"""
    out = tmp_path / "prometheus.rendered.yml"
    proc = subprocess.run(
        [
            "sh",
            str(ENTRYPOINT),
        ],
        env={
            "PATH": "/usr/bin:/bin:/usr/local/bin",
            "PROM_TEMPLATE": str(TEMPLATE),
            "PROM_OUT": str(out),
            "PROM_RENDER_ONLY": "1",
            **env,
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"渲染失败：{proc.stderr}"
    return out.read_text(encoding="utf-8")


def test_the_template_still_carries_the_placeholder() -> None:
    """⚠️ 模板里必须留着占位符 ⇒ ⇒ ⇒ 否则替换是**静默无效**的。"""
    text = TEMPLATE.read_text(encoding="utf-8")
    assert "__PCS_BACKEND_TARGET__" in text, (
        "模板里没有 `__PCS_BACKEND_TARGET__` ⇒ ⇒ ⇒ 抓取目标**写死**了"
        " ⇒ ⇒ ⇒ 换个端口就得改仓库里的 YAML（评审 #9 要修的正是这个）"
    )


def test_the_target_is_substituted(tmp_path: Path) -> None:
    """⚠️ **`PCS_BACKEND_TARGET` 能替换抓取目标** ⇒ ⇒ ⇒ 换端口不改仓库。"""
    rendered = _render(tmp_path, PCS_BACKEND_TARGET="host.docker.internal:8010")
    assert "__PCS_BACKEND_TARGET__" not in rendered
    assert "host.docker.internal:8010" in rendered


def test_the_default_target_is_the_documented_one(tmp_path: Path) -> None:
    """⚠️ 默认值 = `host.docker.internal:8000` ⇒ ⇒ ⇒ 与文档一致。"""
    rendered = _render(tmp_path)
    assert "host.docker.internal:8000" in rendered


def test_bearer_token_line_stays_commented_without_a_token_file(
    tmp_path: Path
) -> None:
    """⚠️ **没有令牌文件 ⇒ ⇒ ⇒ 那行保持注释** ⇒ ⇒ ⇒ YAML 合法。

    ⇒ ⇒ ⇒ Prometheus 见到**不存在**的 `bearer_token_file` 会**拒绝启动**
    ⇒ ⇒ ⇒ ⇒ ⇒ 所以不能无条件加。
    """
    rendered = _render(tmp_path)
    assert "# __METRICS_BEARER__" in rendered
    # ⇒ ⇒ ⇒ 只看「**生效的** YAML 键」⇒ ⇒ ⇒ 文件头的说明性注释里
    #    也会出现 `bearer_token_file` 这个词 ⇒ ⇒ ⇒ 不能整篇搜字符串。
    active_keys = [
        line
        for line in rendered.split("\n")
        if line.strip().startswith("bearer_token_file:")
    ]
    assert not active_keys, f"没有令牌文件却加了 bearer_token_file：{active_keys}"


def test_bearer_token_file_is_added_when_the_token_exists(tmp_path: Path) -> None:
    """⚠️ 令牌文件在 ⇒ ⇒ ⇒ 自动加 `bearer_token_file` ⇒ ⇒ ⇒ 与后端对齐。"""
    token = tmp_path / "metrics_token"
    token.write_text("s3cr3t", encoding="utf-8")
    rendered = _render(tmp_path, PROM_METRICS_TOKEN_FILE=str(token))
    assert "bearer_token_file:" in rendered
    assert str(token) in rendered


def test_the_rendered_config_is_valid_yaml_with_a_token(tmp_path: Path) -> None:
    """⚠️⚠️ **渲染结果必须是合法 YAML**（真跑抓到的坑）。

    ⇒ ⇒ ⇒ 第一次实现把占位符放在**列 0** ⇒ ⇒ ⇒ 替换后
    ⇒ ⇒ ⇒ `bearer_token_file` 落在 job **之外** ⇒ ⇒ ⇒ YAML 层级错
    ⇒ ⇒ ⇒ ⇒ ⇒ Prometheus 直接**拒绝启动**（"did not find expected '-' indicator"）
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

    ⇒ ⇒ ⇒ ⇒ ⇒ **字符串断言看不出这个错** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 必须**解析**一遍。
    """
    import yaml

    token = tmp_path / "metrics_token"
    token.write_text("s3cr3t", encoding="utf-8")
    rendered = _render(tmp_path, PROM_METRICS_TOKEN_FILE=str(token))
    config = yaml.safe_load(rendered)  # ⇒ ⇒ 解析失败 ⇒ ⇒ 这里直接抛
    job = next(
        j for j in config["scrape_configs"] if j["job_name"] == "pcs-backend"
    )
    assert job["bearer_token_file"] == str(token), (
        "bearer_token_file 没落在 job **里面** ⇒ ⇒ ⇒ YAML 层级错"
        f" ⇒ ⇒ ⇒ Prometheus 会拒绝启动（{job}）"
    )


def test_the_rendered_config_is_valid_yaml_without_a_token(tmp_path: Path) -> None:
    """⚠️ **没有令牌文件时**渲染结果也必须是合法 YAML（那行保持注释）。"""
    import yaml

    config = yaml.safe_load(_render(tmp_path))
    job = next(
        j for j in config["scrape_configs"] if j["job_name"] == "pcs-backend"
    )
    assert "bearer_token_file" not in job


def test_a_missing_template_fails_loudly(tmp_path: Path) -> None:
    """⚠️ 模板缺失 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 别带着坏配置去跑。"""
    proc = subprocess.run(
        ["sh", str(ENTRYPOINT)],
        env={
            "PATH": "/usr/bin:/bin:/usr/local/bin",
            "PROM_TEMPLATE": str(tmp_path / "does-not-exist.yml"),
            "PROM_OUT": str(tmp_path / "out.yml"),
            "PROM_RENDER_ONLY": "1",
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode != 0, "模板缺失却渲染成功 ⇒ ⇒ ⇒ 会带着半截配置启动"
    assert "FAIL" in proc.stderr
