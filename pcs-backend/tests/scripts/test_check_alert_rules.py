"""告警规则断言的守卫（P10-F · F5-T1）。

## 为什么这个文件在 `pcs-backend/tests/` 下

那个脚本在 `pcs-backend/scripts/`（仓内脚本）⇒ ⇒ ⇒ 守卫放同目录的 `tests/scripts/` ✔

## 本文件钉的规则

1. ⚠️ **每条告警规则都要有行为断言** ⇒ ⇒ ⇒ 新加规则却没写测试 ⇒ ⇒ ⇒ **红**
   ⇒ ⇒ ⇒ 否则新规则可能**永远不响**而没人知道（规则文件里看不出对错）。
2. ⚠️ **断言文件里出现的告警名必须在规则文件里存在** ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ 否则改规则名 ⇒ ⇒ ⇒ 断言**悄悄失效**（`promtool` 不报错 · 它只测列出来的）。
3. ⚠️ **检查脚本不许碰运行中的监控栈** ⇒ ⇒ ⇒ 演练**不该**打断正在跑的监控
   ⇒ ⇒ ⇒ ⇒ 脚本里不许出现 `docker compose` / `docker restart` / `docker stop`。
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "pcs-backend" / "scripts" / "check_alert_rules.sh"
RULES = REPO_ROOT / "deploy" / "prometheus" / "rules.yml"
RULE_TESTS = REPO_ROOT / "deploy" / "prometheus" / "rules.test.yml"


def _rule_names() -> set[str]:
    text = RULES.read_text(encoding="utf-8")
    return set(re.findall(r"^\s*- alert: (\w+)", text, re.M))


def _tested_names() -> set[str]:
    text = RULE_TESTS.read_text(encoding="utf-8")
    return set(re.findall(r"alertname:\s*(\w+)", text))


def test_every_alert_rule_has_a_behaviour_assertion():
    rules = _rule_names()
    tested = _tested_names()
    missing = sorted(rules - tested)
    assert not missing, (
        f"这些告警规则**没有行为断言**：{missing} ⇒ ⇒ ⇒ "
        f"规则表达式写错 ⇒ ⇒ ⇒ 线上**静默失灵**而没人知道 ⇒ ⇒ ⇒ "
        f"⇒ ⇒ ⇒ 去 `deploy/prometheus/rules.test.yml` 给每条加一组"
        f"（合成输入 + 断言第几分钟 firing / 消失）"
    )


def test_assertions_only_reference_existing_rules():
    """⚠️ 断言里写一个**不存在**的告警名 ⇒ ⇒ ⇒ `promtool` **不报错**（它只测列出来的）
    ⇒ ⇒ ⇒ ⇒ 改规则名 ⇒ ⇒ ⇒ 断言**悄悄失效** ⇒ ⇒ ⇒ ⇒ 这里把它挡住。
    """
    rules = _rule_names()
    unknown = sorted(_tested_names() - rules)
    assert not unknown, f"断言里引用了不存在的告警名 {unknown} ⇒ ⇒ ⇒ 断言已失效"


def test_check_script_does_not_touch_running_stack():
    """⚠️ 演练**不该**打断正在跑的监控 ⇒ ⇒ ⇒ 脚本里不许有 compose / restart / stop。"""
    text = SCRIPT.read_text(encoding="utf-8")
    for forbidden in ("docker compose", "docker restart", "docker stop", "docker rm"):
        assert forbidden not in text, (
            f"检查脚本里出现了 `{forbidden}` ⇒ ⇒ ⇒ 它会**动运行中的监控栈** "
            f"⇒ ⇒ ⇒ 演练不该打断正在跑的监控 ⇒ ⇒ ⇒ 用 `docker run --rm` 跑一次性容器"
        )


def test_check_script_uses_promtool_in_container():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "--entrypoint promtool" in text, "必须用容器里的 promtool（宿主没装）"
    assert "test rules" in text and "check rules" in text, "两条都要：语法 + 行为"
