#!/usr/bin/env python3
r"""镜像漏洞扫描（P10-F · F4-T3）—— **OSV + 镜像内真实清单**。

## 为什么不用 trivy

F4-T3 原计划用 `trivy`（官方建议）⇒ ⇒ ⇒ **本机拿不到它**：
① `docker.io` 不可达（`docker pull` 拉不动）⇒ ⇒ ⇒ 装不了 trivy 容器；
② GitHub release 的 tarball 下载**中途断流**（实测 HTTP/2 error 92，536 KB 处断）
⇒ ⇒ ⇒ ⇒ 拿不到 trivy 二进制。
⇒ ⇒ ⇒ 而 `ghcr.io` 上 trivy 的**漏洞库**同样要下 ⇒ ⇒ ⇒ 就算二进制到手，
库下不来也是空谈。

⇒ ⇒ ⇒ **替代方案**：**OSV.dev**（`api.osv.dev`）⇒ ⇒ ⇒ **本机实测可达（200）**
⇒ ⇒ ⇒ ⇒ 且它收录 **PyPI** 与 **Debian** 两个生态 ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 本脚本做两件事：

1. **从镜像里列出真实装的包**（不是从 lock 文件推的）⇒ ⇒ ⇒ 扫的是**产物**不是**声明**
2. **逐包查 OSV** ⇒ ⇒ ⇒ 拿到 advisory · CVE · 严重度 · 修复版本

⇒ ⇒ ⇒ **它替代不了 trivy 的一切**（没有镜像层 diff、没有 reachability、
没有 SBOM 签名）⇒ ⇒ ⇒ ⇒ 但对「这个镜像里装的东西有没有已知漏洞」这个问题
⇒ ⇒ ⇒ ⇒ 它给的是**可复跑、可核对**的答案。

## 判据

| 层 | 判据 |
|---|---|
| **应用层**（PyPI · 镜像 venv 里的 Python 包） | **HIGH / CRITICAL = 0**（豁免要挂活着的 TODO）|
| **系统层**（Debian · 镜像里的 dpkg 包） | 报告**全部**；处置结论写进证据文档（基础镜像按 tag 走 ⇒ ⇒ ⇒ 见 TODO-221）|

⚠️ **系统层不设「= 0」的闸** ⇒ ⇒ ⇒ 理由：Debian bookworm-slim 的安全更新
由**重建镜像**吸收 ⇒ ⇒ ⇒ 而本仓的基础镜像**现在钉了 digest**（TODO-221 · 批 A6）
⇒ ⇒ ⇒ ⇒ 「系统层必须 0」仍然写成闸 ⇒ ⇒ ⇒ ⇒ 会逼人做**假的承诺**
⇒ ⇒ ⇒ ⇒ 那正是本批要消灭的东西。

## 用法

    python3 scripts/scan_image_vulns.py --image pcs-backend:local
    python3 scripts/scan_image_vulns.py --image pcs-backend:local --json out.json
    python3 scripts/scan_image_vulns.py --image pcs-backend:worker --system-only

⚠️ **要 docker**（本脚本**进容器列清单**）⇒ ⇒ ⇒ 没 docker ⇒ ⇒ ⇒ 直接失败
（不是「跳过」—— 「跳过」与「没扫过」不可区分）。

## ⚠️ `--system-only`（**只扫系统层**）

`pcs-backend:worker`（`pcs-backend/Dockerfile.worker`）**不烤应用层**
⇒ ⇒ ⇒ 依赖是**运行时**现装的（`uv run --frozen`）⇒ ⇒ ⇒ 镜像里**没有** venv
⇒ ⇒ ⇒ ⇒ 本脚本的应用层闸**对它无意义** ⇒ ⇒ ⇒ ⇒ 而应用层清单**是空的**
⇒ ⇒ ⇒ ⇒ 「扫了个空」按现有逻辑会被**当成失败**（那是对的：对生产镜像而言）。

⇒ ⇒ ⇒ ⇒ `--system-only` **只**跳掉应用层 ⇒ ⇒ ⇒ 系统层照扫照报
⇒ ⇒ ⇒ ⇒ ⚠️ **但它不许把失败降级成通过** ⇒ ⇒ ⇒ 系统层的 HIGH/CRITICAL
**照旧**打印出来 ⇒ ⇒ ⇒ ⇒ （系统层没有「= 0」的闸 ⇒ ⇒ ⇒ ⇒ 退出码仍以
**应用层**为准 ⇒ ⇒ ⇒ ⇒ `--system-only` 时**恒 0** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **别把它当成「worker 干净了」的证明** —— 它只证明**扫过了**。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OSV_QUERY = "https://api.osv.dev/v1/query"
EXEMPTIONS_REL = Path("scripts") / "image_vuln_exemptions.json"

#: 严重度分档（OSV 的 `database_specific.severity` · GitHub 提供）
HIGH_SEVERITIES = {"HIGH", "CRITICAL"}
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MODERATE": 2, "LOW": 3, "UNKNOWN": 4}


def _docker_run(image: str, script: str) -> str:
    """在镜像里跑一段 shell ⇒ ⇒ 返回 stdout。"""
    proc = subprocess.run(
        ["docker", "run", "--rm", "--entrypoint", "sh", image, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"docker run 失败（退出码 {proc.returncode}）⇒ ⇒ ⇒ {proc.stderr.strip()[:400]}"
        )
    return proc.stdout


def python_packages(image: str, *, allow_empty: bool = False) -> list[tuple[str, str]]:
    """⇒ 镜像 venv 里的 Python 包（名 · 版本）。

    ⚠️ **不认死 python3.12** ⇒ ⇒ ⇒ site-packages 目录名带版本号
    ⇒ ⇒ ⇒ 用通配找 ⇒ ⇒ ⇒ 否则镜像换 Python 版本就扫成「0 个包」。
    ⚠️ **空清单 = 危险** ⇒ ⇒ ⇒ 找不到 site-packages ⇒ ⇒ ⇒ 直接报错
    ⇒ ⇒ ⇒ 「扫了 0 个包」与「没扫」不可区分。
    ⚠️ `allow_empty` **只**给 `--system-only` 用 ⇒ ⇒ ⇒ 那种镜像**本来就没有**
    应用层 ⇒ ⇒ ⇒ ⇒ 它的「空」是**事实**，不是「扫漏了」。
    """
    out = _docker_run(
        image,
        "for d in /opt/venv/lib/python*/site-packages /usr/lib/python*/site-packages; do "
        '[ -d "$d" ] || continue; '
        'for p in "$d"/*.dist-info; do [ -d "$p" ] || continue; '
        'n=$(basename "$p"); n=${n%%-*}; '
        'v=$(basename "$p"); v=${v#*-}; v=${v%.dist-info}; '
        'echo "$n|$v"; done; done',
    )
    items = []
    for line in out.splitlines():
        if "|" not in line:
            continue
        name, version = line.split("|", 1)
        name = name.strip()
        version = version.strip()
        if not name or not version:
            continue
        items.append((name.lower().replace("_", "-"), version))
    if not items and not allow_empty:
        raise RuntimeError(
            f"{image} 里**没列出任何 Python 包** ⇒ ⇒ ⇒ 扫了个空 ⇒ ⇒ ⇒ 不可信"
        )
    return sorted(set(items))


def debian_packages(image: str) -> list[tuple[str, str]]:
    """⇒ 镜像里的 Debian 包（名 · 版本）。"""
    out = _docker_run(
        image,
        "dpkg-query -W -f='${Package}|${Version}\\n' 2>/dev/null || true",
    )
    items = []
    for line in out.splitlines():
        if "|" not in line:
            continue
        name, version = line.split("|", 1)
        name = name.strip()
        version = version.strip()
        if not name or not version:
            continue
        items.append((name.lower(), version))
    return sorted(set(items))


def debian_release(image: str) -> str:
    """⇒ 镜像的 Debian 大版本（bookworm ⇒ 12）⇒ ⇒ ⇒ OSV 生态名 `Debian:12`。"""
    out = _docker_run(image, ". /etc/os-release 2>/dev/null; echo ${VERSION_ID:-}")
    return out.strip().splitlines()[-1].strip() if out.strip() else ""


def osv_query(name: str, version: str, ecosystem: str) -> list[dict]:
    """⇒ 单包查 OSV ⇒ ⇒ 返回 advisory 列表。

    ⚠️ **必须用单查（`/v1/query`）而不是批查（`/v1/querybatch`）**
    ⇒ ⇒ ⇒ 批查返回的是**裁剪过的**对象 ⇒ ⇒ ⇒ **没有 `database_specific`**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而严重度就在那个字段里 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 批查 ⇒ ⇒ ⇒ 所有条目严重度都变 `UNKNOWN` ⇒ ⇒ ⇒ 判据形同虚设
    ⇒ ⇒ ⇒（本轮踩过 ⇒ ⇒ ⇒ **「0 条 HIGH」原来只是「读不到严重度」**）。
    """
    proc = subprocess.run(
        [
            "curl",
            "-sS",
            "-X",
            "POST",
            OSV_QUERY,
            "-H",
            "Content-Type: application/json",
            "-d",
            json.dumps(
                {"package": {"name": name, "ecosystem": ecosystem}, "version": version}
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"OSV 查询失败（{name}）⇒ ⇒ ⇒ {proc.stderr.strip()[:300]}")
    payload = json.loads(proc.stdout)
    return payload.get("vulns") or []


def osv_query_all(items: list[tuple[str, str]], ecosystem: str) -> dict[str, list[dict]]:
    """⇒ 并发查全部包 ⇒ ⇒ 返回 `{包名: [advisory, …]}`。"""
    if not items:
        return {}
    results: dict[str, list[dict]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {
            pool.submit(osv_query, name, version, ecosystem): name
            for name, version in items
        }
        for future in as_completed(futures):
            name = futures[future]
            vulns = future.result()
            if vulns:
                results.setdefault(name, []).extend(vulns)
    return results


def cvss3_base_score(vector: str) -> float | None:
    """⇒ CVSS v3.1 向量 ⇒ ⇒ base 分（官方公式 · 算不出来的返回 None）。

    ⚠️ **为什么自己算**：OSV 的 Debian 公告**没有** `database_specific.severity`
    ⇒ ⇒ ⇒ 只有 `severity[].score`（CVSS 向量）⇒ ⇒ ⇒ 不算 ⇒ ⇒ ⇒ 全部落 `UNKNOWN`
    ⇒ ⇒ ⇒ ⇒ 而 `UNKNOWN` **既不是 HIGH 也不是 LOW** ⇒ ⇒ ⇒ ⇒ 判据对系统层形同虚设。
    """
    if not vector.startswith("CVSS:3."):
        return None
    metrics = {}
    for part in vector.split("/")[1:]:
        if ":" in part:
            key, value = part.split(":", 1)
            metrics[key] = value
    try:
        av = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}[metrics["AV"]]
        ac = {"L": 0.77, "H": 0.44}[metrics["AC"]]
        ui = {"N": 0.85, "R": 0.62}[metrics["UI"]]
        scope = metrics["S"]
        if scope == "U":
            pr = {"N": 0.85, "L": 0.62, "H": 0.27}[metrics["PR"]]
        else:
            pr = {"N": 0.85, "L": 0.68, "H": 0.5}[metrics["PR"]]
        cia = {"H": 0.56, "L": 0.22, "N": 0.0}
        c, i, a = cia[metrics["C"]], cia[metrics["I"]], cia[metrics["A"]]
    except KeyError:
        return None
    iss = 1 - ((1 - c) * (1 - i) * (1 - a))
    if scope == "U":
        impact = 6.42 * iss
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    if impact <= 0:
        return 0.0
    exploitability = 8.22 * av * ac * pr * ui
    raw = min((impact + exploitability), 10) if scope == "U" else min(
        1.08 * (impact + exploitability), 10
    )
    # 官方 roundup（向上取整到 1 位小数）
    scaled = int(round(raw * 100000))
    if scaled % 10000 == 0:
        return scaled / 100000.0
    return (scaled + 10000 - scaled % 10000) / 100000.0


def score_to_severity(score: float | None) -> str:
    """⇒ CVSS base 分 ⇒ ⇒ 档位（CVSS v3.1 的标准分档）。"""
    if score is None:
        return "UNKNOWN"
    if score >= 9.0:
        return "CRITICAL"
    if score >= 7.0:
        return "HIGH"
    if score >= 4.0:
        return "MODERATE"
    if score > 0:
        return "LOW"
    return "NONE"


def severity_of(vuln: dict) -> str:
    """⇒ advisory 的严重度。

    ⚠️ **两级来源**（缺一不可）：

    1. `database_specific.severity`（GitHub 提供的档位 ⇒ 最准）
    2. **CVSS 向量自算**（Debian 公告只有这个 ⇒ ⇒ ⇒ 不算 ⇒ ⇒ ⇒ 全落 UNKNOWN）
    """
    sev = (vuln.get("database_specific") or {}).get("severity")
    if isinstance(sev, str) and sev:
        return sev.upper()
    for entry in vuln.get("severity") or []:
        score = cvss3_base_score(entry.get("score", ""))
        if score is not None:
            return score_to_severity(score)
    return "UNKNOWN"


def fixed_versions(vuln: dict) -> list[str]:
    """⇒ advisory 里给出的修复版本。"""
    out: list[str] = []
    for affected in vuln.get("affected", []):
        for rng in affected.get("ranges", []):
            for event in rng.get("events", []):
                if event.get("fixed"):
                    out.append(event["fixed"])
    return sorted(set(out))


def cve_ids(vuln: dict) -> list[str]:
    """⇒ CVE 编号（`aliases` 里的 `CVE-*`）。"""
    return [a for a in vuln.get("aliases", []) if a.startswith("CVE-")]


def summarize(packages: list[tuple[str, str]], results: dict[str, list[dict]]) -> list[dict]:
    """⇒ 把 OSV 结果压成**逐条**记录（包 · 版本 · advisory · 严重度 · 修复版本）。"""
    rows: list[dict] = []
    versions = dict(packages)
    for name, vulns in results.items():
        for vuln in vulns:
            rows.append(
                {
                    "package": name,
                    "version": versions.get(name, ""),
                    "id": vuln.get("id", ""),
                    "cves": cve_ids(vuln),
                    "severity": severity_of(vuln),
                    "summary": (vuln.get("summary") or "").strip()[:200],
                    "fixed": fixed_versions(vuln),
                }
            )
    rows.sort(
        key=lambda r: (
            SEVERITY_ORDER.get(r["severity"], 9),
            r["package"],
            r["id"],
        )
    )
    return rows


def load_exemptions(path: Path) -> dict[str, str]:
    """⇒ 豁免台账 `{advisory_id: todo}`。"""
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("exemptions", raw) if isinstance(raw, dict) else raw
    return {i["id"]: i.get("todo", "") for i in items}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", default="pcs-backend:local")
    parser.add_argument("--json", dest="json_out", default="")
    parser.add_argument(
        "--system-only",
        action="store_true",
        help="只扫系统层（给**不烤应用层**的镜像用 · 如 pcs-backend:worker）",
    )
    args = parser.parse_args(argv)

    try:
        py = python_packages(args.image, allow_empty=args.system_only)
        deb = debian_packages(args.image)
        release = debian_release(args.image)
    except RuntimeError as exc:
        print(f"[FAIL] {exc}")
        return 1

    print(f"[INFO] 镜像 {args.image} ⇒ Python 包 {len(py)} 个 · Debian 包 {len(deb)} 个")
    try:
        py_results = osv_query_all(py, "PyPI")
        deb_results = osv_query_all(deb, f"Debian:{release}" if release else "Debian:12")
    except (RuntimeError, json.JSONDecodeError) as exc:
        print(f"[FAIL] OSV 查询失败 ⇒ ⇒ ⇒ {exc}")
        return 1

    py_rows = summarize(py, py_results)
    deb_rows = summarize(deb, deb_results)

    exemptions = load_exemptions(ROOT / EXEMPTIONS_REL)
    todos_text = (ROOT / "TODOS.md").read_text(encoding="utf-8")

    # 应用层：HIGH / CRITICAL 必须为 0（豁免要挂活着的 TODO）
    blocking = []
    for row in py_rows:
        if row["severity"] not in HIGH_SEVERITIES:
            continue
        todo = exemptions.get(row["id"], "")
        if not todo:
            blocking.append(f"{row['package']} {row['version']} · {row['id']} · {row['severity']}")
        elif todo not in todos_text:
            blocking.append(
                f"{row['package']} {row['version']} · {row['id']} · 豁免挂的 `{todo}` 不在 TODOS.md 里（债还了 ⇒ 豁免过期）"
            )

    if args.system_only:
        print("")
        print("=== 应用层（PyPI）· **跳过**（--system-only）")
        print("[INFO] 这个镜像**不烤应用层** ⇒ ⇒ ⇒ 依赖是运行时现装的 ⇒ ⇒ ⇒ "
              "应用层清单为空是**事实** ⇒ ⇒ ⇒ ⇒ 应用层的闸对它**无意义**")
        print("[INFO] ⚠️ **别把它当成「这个镜像干净了」的证明** —— 它只证明**扫过了**")
    else:
        print("")
        print("=== 应用层（PyPI）· HIGH / CRITICAL ===")
        if not blocking:
            print(f"[OK] 0 条（应用层 HIGH/CRITICAL 共 "
                  f"{sum(1 for r in py_rows if r['severity'] in HIGH_SEVERITIES)} 条，全部在豁免台账内）")
        else:
            for b in blocking:
                print(f"  · {b}")

        print("")
        print("=== 应用层（PyPI）· 全部发现 ===")
        for row in py_rows:
            cves = (" · " + ",".join(row["cves"])) if row["cves"] else ""
            fixed = (" · 修复版本 " + ",".join(row["fixed"])) if row["fixed"] else ""
            print(f"  [{row['severity']:8}] {row['package']}=={row['version']} · {row['id']}{cves}{fixed}")

    print("")
    print(f"=== 系统层（Debian:{release or '?'}）· 汇总 ===")
    deb_high = [r for r in deb_rows if r["severity"] in HIGH_SEVERITIES]
    print(f"  发现 {len(deb_rows)} 条 · 其中 HIGH/CRITICAL {len(deb_high)} 条")
    for row in deb_high:
        cves = (" · " + ",".join(row["cves"])) if row["cves"] else ""
        fixed = (" · 修复版本 " + ",".join(row["fixed"])) if row["fixed"] else ""
        print(f"  [{row['severity']:8}] {row['package']}=={row['version']} · {row['id']}{cves}{fixed}")

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.write_text(
            json.dumps(
                {
                    "image": args.image,
                    "python_packages": len(py),
                    "debian_packages": len(deb),
                    "debian_release": release,
                    "app_layer": py_rows,
                    "os_layer": deb_rows,
                    "blocking": blocking,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print("")
        print(f"[INFO] 报告落 {out_path}")

    if blocking:
        print("")
        print("[FAIL] 应用层有未处置的 HIGH / CRITICAL")
        return 1
    print("")
    print("[OK] 镜像扫描：应用层 HIGH/CRITICAL 未处置 = 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
