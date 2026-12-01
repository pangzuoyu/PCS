#!/usr/bin/env python3
r"""SAST 闸门（P10-F · F4-T1）—— **高危必须为 0**（豁免要挂**活着的** TODO）。

## 为什么要有它

SPEC §3.2.7 的「安全扫描」若没有**可复跑的判据** ⇒ ⇒ ⇒ 那就只是一句口号
⇒ ⇒ ⇒ ⇒ 「我们扫过了」和「没人扫过」在交付物里长得一模一样。

⇒ ⇒ ⇒ 本脚本就是那个判据 ⇒ ⇒ ⇒ **有高危 ⇒ 非零退出** ⇒ ⇒ ⇒ 批末闸门能跑它。

## 判据（**故意不是「跑过就算」**）

| # | 检查 | 不满足时 |
|---|---|---|
| C1 | bandit 报出的 **HIGH** 发现 **全部**在豁免台账里 | FAIL（列出未豁免的发现）|
| C2 | 豁免台账里每条 **都还对应着一个 HIGH 发现** | FAIL（豁免过期 ⇒ 该删）|
| C3 | 每条豁免都**挂了编号**且台账格式对 | FAIL（豁免必须可追溯）|
| C4 | 每条豁免的编号在 `TODOS.md` 里**还开着** | FAIL（债还了 ⇒ 豁免必须删）|

⚠️ **C2 与 C4 是「豁免会过期」的两道闸** —— 没有它们，豁免台账只会越来越胖
⇒ ⇒ ⇒ 最后变成「所有高危都豁免了」的遮羞布 ⇒ ⇒ ⇒ 那不如不扫。

## 豁免的**门槛**（不是「看着没事」）

每条豁免必须写清：① `todo`（**活着的**债 ⇒ 债还在台账里）② `reason`（为什么不算高危）
③ `reachability`（**可达性** ⇒ 代码路径到底通不到哪里）——
⇒ ⇒ ⇒ 「代码在那儿」不等于「危险可达」⇒ ⇒ ⇒ 但**可达**的**必须修**。

## 用法

    python3 scripts/check_sast.py              # 退出码 0 = 过
    python3 scripts/check_sast.py --json       # 机器可读（CI / 证据落盘）

## ⚠️ 工具缺失 ⇒ **失败**（不是「跳过」）

`bandit` 装在 `pcs-backend/.venv`（dev 组）⇒ ⇒ ⇒ 缺了就是环境没配好
⇒ ⇒ ⇒ ⇒ 「跳过」与「没扫过」不可区分 ⇒ ⇒ ⇒ 所以这里 **fail-closed**。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
#: 被扫的目录（**后端生产代码**）⇒ ⇒ ⇒ 前端 / 测试 / 脚本不在 SAST 范围内
TARGET_REL = Path("pcs-backend") / "app"
EXEMPTIONS_REL = Path("scripts") / "sast_exemptions.json"
TODOS_REL = Path("TODOS.md")

#: 判据用的严重度档（bandit：`HIGH` / `MEDIUM` / `LOW`）
GATED_SEVERITY = "HIGH"


@dataclass
class Exemption:
    """一条「这条高危不算数」的**台账条目**。"""

    test_id: str
    path: str
    reason: str
    todo: str
    reachability: str = ""
    severity: str = GATED_SEVERITY
    extra: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.test_id}@{self.path}"


def find_bandit() -> list[list[str]]:
    """⇒ 返回 bandit 的**候选命令**（按优先级 · 每个候选是 argv 列表）。

    ⚠️ **venv 优先** ⇒ ⇒ ⇒ 闸门用**项目声明的那份** bandit（版本可追溯）
    ⇒ ⇒ ⇒ 退到 PATH 上的 ⇒ ⇒ ⇒ 那只是「本机恰好装了」。
    ⚠️ **候选必须是 argv 列表** ⇒ ⇒ ⇒ 拼成「一整个字符串」⇒ ⇒ ⇒ `subprocess`
    会把它当**可执行文件路径** ⇒ ⇒ ⇒ `FileNotFoundError`（本轮踩过）。
    """
    candidates: list[list[str]] = []
    venv_dir = ROOT / "pcs-backend" / ".venv" / "bin"
    if (venv_dir / "bandit").exists():
        candidates.append([str(venv_dir / "bandit")])
    which = shutil.which("bandit")
    if which:
        candidates.append([which])
    if (venv_dir / "python").exists():
        candidates.append([str(venv_dir / "python"), "-m", "bandit"])
    return candidates


def run_bandit(cmd: list[str]) -> dict:
    """跑 bandit（JSON 输出）⇒ ⇒ 返回解析后的结果。

    ⚠️ **退出码 1 是「有发现」**，不是「跑失败」⇒ ⇒ ⇒ **不看退出码**，
    只看**能不能解析出 JSON** ⇒ ⇒ ⇒ 否则第一次扫到高危就被当成「工具坏了」。
    ⚠️ **JSON 必须落文件再读** ⇒ ⇒ ⇒ bandit's**进度条**（`Working... ━━━ 100%`）
    也写 stdout ⇒ ⇒ ⇒ 直接解析 stdout ⇒ ⇒ ⇒ 必然不是 JSON（实测踩过）。
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        out_file = Path(tmpdir) / "bandit.json"
        proc = subprocess.run(
            [*cmd, "-r", str(TARGET_REL), "-f", "json", "-o", str(out_file)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        if not out_file.exists():
            raise RuntimeError(
                f"bandit 没有产出报告文件（退出码 {proc.returncode}）⇒ ⇒ ⇒ "
                f"stderr: {proc.stderr.strip()[:400]}"
            )
        text = out_file.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"bandit 的输出不是 JSON ⇒ ⇒ ⇒ {exc}") from exc


def normalize_path(raw: str) -> str:
    """bandit 给的路径 ⇒ ⇒ 变成**仓库相对路径**（`pcs-backend/app/...`）。

    ⚠️ **不能只靠 basename** —— 同名文件不止一个 ⇒ ⇒ ⇒ 会张冠李戴。
    ⚠️ **bandit 的路径基准跟着 `--cwd` 变**（本轮踩过 ⇒ 路径被拼成
    `pcs-backend/pcs-backend/app/...`）⇒ ⇒ ⇒ 所以先看「原样是不是仓库相对路径」
    ⇒ ⇒ ⇒ 是 ⇒ ⇒ ⇒ 原样用；不是 ⇒ ⇒ ⇒ 补上扫描根的前缀。
    """
    p = Path(raw)
    if p.is_absolute():
        try:
            return str(p.resolve().relative_to(ROOT))
        except ValueError:
            return str(p)
    if (ROOT / p).exists():
        return str(p)  # 已经是仓库相对路径
    return str(TARGET_REL.parent / p)


def load_exemptions(path: Path) -> list[Exemption]:
    """读豁免台账 ⇒ ⇒ 解析不了就**响亮失败**（不是「当作没有豁免」）。"""
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("exemptions") if isinstance(raw, dict) else raw
    if items is None:
        raise ValueError(f"{path} 里没有 `exemptions` 键")
    out: list[Exemption] = []
    for item in items:
        missing = [k for k in ("test_id", "path", "reason", "todo") if not item.get(k)]
        if missing:
            raise ValueError(f"{path} 里有条豁免缺字段 {missing} ⇒ ⇒ ⇒ {item}")
        out.append(
            Exemption(
                test_id=item["test_id"],
                path=item["path"],
                reason=item["reason"],
                todo=item["todo"],
                reachability=item.get("reachability", ""),
                severity=item.get("severity", GATED_SEVERITY),
            )
        )
    return out


def evaluate(
    findings: list[dict],
    exemptions: list[Exemption],
    todos_text: str,
) -> list[str]:
    """⇒ 返回**问题清单**（空 = 过）。"""
    problems: list[str] = []
    high = [f for f in findings if f.get("issue_severity") == GATED_SEVERITY]
    by_key: dict[str, dict] = {}
    for f in high:
        key = f"{f['test_id']}@{normalize_path(f['filename'])}"
        by_key[key] = f  # 同 key 多条 ⇒ 保留最后一条（key 相同 ⇒ 处置相同）
    exempt_by_key = {e.key: e for e in exemptions}

    # C1 未豁免的高危
    for key in sorted(set(by_key) - set(exempt_by_key)):
        f = by_key[key]
        problems.append(
            f"C1 高危未处置：`{key}`（{f['test_id']} · "
            f"{f.get('issue_text', '')[:70]}）⇒ ⇒ ⇒ 修掉，或在 "
            f"`{EXEMPTIONS_REL}` 里挂一条**带活着的 TODO**的豁免"
        )

    # C2 豁免指向的发现已经不在了
    for key in sorted(set(exempt_by_key) - set(by_key)):
        problems.append(
            f"C2 豁免 `{key}` **指向的高危已不存在**（修了？降级了？）⇒ ⇒ ⇒ "
            f"删掉这条豁免（豁免台账不许囤积）"
        )

    # C3/C4 豁免自身的形状 + 债还活着
    for e in exemptions:
        if not e.reachability:
            problems.append(
                f"C3 豁免 `{e.key}` 没写 `reachability` ⇒ ⇒ ⇒ "
                f"「为什么不算高危」必须落到**可达性**上"
            )
        if e.todo not in todos_text:
            problems.append(
                f"C4 豁免 `{e.key}` 挂的 `{e.todo}` **不在 `TODOS.md` 里** ⇒ ⇒ ⇒ "
                f"债已经还了（或编号写错）⇒ ⇒ ⇒ 删掉这条豁免"
            )
    return problems


def summarize(findings: list[dict]) -> dict:
    counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNDEFINED": 0}
    for f in findings:
        sev = f.get("issue_severity", "UNDEFINED")
        counts[sev] = counts.get(sev, 0) + 1
    return counts


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv

    todos_path = ROOT / TODOS_REL
    exemptions_path = ROOT / EXEMPTIONS_REL

    try:
        exemptions = load_exemptions(exemptions_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[FAIL] 豁免台账读不了 ⇒ ⇒ ⇒ {exc}")
        return 1

    candidates = find_bandit()
    if not candidates:
        print("[FAIL] 找不到 bandit ⇒ ⇒ ⇒ 装它：pip install bandit（或 `uv tool install bandit`）")
        return 1
    report: dict | None = None
    errors: list[str] = []
    for cmd in candidates:
        try:
            report = run_bandit(cmd)
            break
        except RuntimeError as exc:
            errors.append(f"{' '.join(cmd)} ⇒ ⇒ {exc}")
    if report is None:
        print("[FAIL] bandit **全部候选都跑不起来** ⇒ ⇒ ⇒")
        for e in errors:
            print(f"       · {e}")
        print("       ⇒ ⇒ ⇒ 装 bandit：pip install bandit（或 `uv tool install bandit`）")
        return 1

    findings = report.get("results", [])
    problems = evaluate(findings, exemptions, todos_path.read_text(encoding="utf-8"))
    counts = summarize(findings)
    gated = counts.get(GATED_SEVERITY, 0)
    exempt_n = len(exemptions)

    if as_json:
        print(
            json.dumps(
                {
                    "counts": counts,
                    "gated": gated,
                    "exemptions": exempt_n,
                    "problems": problems,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"[INFO] bandit 扫过 {TARGET_REL} ⇒ 命中 {len(findings)} 条")
        print(
            f"[INFO] 严重度分布：HIGH {gated} · MEDIUM {counts.get('MEDIUM', 0)} · "
            f"LOW {counts.get('LOW', 0)}（只有 HIGH 是判据）"
        )
        print(f"[INFO] 豁免台账 {EXEMPTIONS_REL}：{exempt_n} 条")
        for e in exemptions:
            print(f"       · {e.key} ⇒ {e.todo}")
        if problems:
            print("")
            print(f"[FAIL] SAST 闸门不通过（{len(problems)} 条）：\n")
            for p in problems:
                print(f"  · {p}")
            return 1
        print("")
        print(
            f"[OK] SAST：高危 {gated} 条（豁免 {exempt_n} 条 · "
            f"其余全部在判据内）⇒ ⇒ ⇒ 高危**未处置** = 0"
        )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
