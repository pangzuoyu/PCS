"""TODO-129 后半 —— **候选 ⇄ 判定表**的对账闸（可复跑）。

## 为什么要有这个脚本

`scripts/audit_list_endpoints.py` 的 `role_only` / `none` 两态 = **候选**
（「工具认为这里没有项目守卫」）⇒ ⇒ ⇒ 但**候选缺口 ≠ 真缺口**
⇒ ⇒ ⇒ 必须**逐条判定** ⇒ ⇒ ⇒ 判定表在 `scripts/guard_candidate_verdicts.py`。

⚠️ **判定表与工具输出必须**逐条相等** ⇒ ⇒ ⇒ 否则：
- 工具**新露出的**端点 ⇒ 没判定 ⇒ **没人知道它需不需要守卫**
- 工具**修好了**的端点 ⇒ 表里还挂着 ⇒ 判定**过期**

⇒ ⇒ ⇒ 这个脚本就是那条**同步闸**：不同步 ⇒ 退出码 ≠ 0。

## 用法

```bash
cd pcs-backend
uv run python scripts/audit_guard_candidates.py          # 摘要
uv run python scripts/audit_guard_candidates.py --list   # 逐条列出（含理由）
```

退出码：`0` = 同步；`1` = 不同步（多/少/重复）。

## ⚠️ 它**不**检查「判定对不对」

它只保证**判定表与工具输出同步** ⇒ ⇒ ⇒ 判定**对不对**靠**人读理由**
⇒ ⇒ ⇒ 理由写得含糊 ⇒ 就是在骗自己 ⇒ ⇒ ⇒ 理由必须具体到
「哪张表 · 哪一行代码 · 为什么没有归属概念」。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:  # pragma: no cover - 脚本自举
    sys.path.insert(0, str(BACKEND))

from scripts.audit_list_endpoints import enumerate_endpoints  # noqa: E402
from scripts.guard_candidate_verdicts import (  # noqa: E402
    RESOLVED,
    VERDICT_CODES,
    VERDICT_LABELS,
    VERDICTS,
)

#: 候选 = 工具判成这两态的端点。
CANDIDATE_STATES = ("role_only", "none")


def candidate_keys() -> set[str]:
    """候选端点集合 ⇒ `{"METHOD /path"}`。

    ⚠️ 与判定表的键**同形** ⇒ ⇒ ⇒ 可以直接比集合。
    """
    out: set[str] = set()
    for row in enumerate_endpoints():
        if row["state"] in CANDIDATE_STATES:
            out.add(f"{row['method']} {row['path']}")
    return out


def audit() -> tuple[list[str], list[str], list[str], list[str]]:
    """对账 ⇒ ⇒ `(未判定, 已过期, 非法判定码, 已修却仍在候选)`。

    - **未判定** = 工具说是候选 · 表里没有 ⇒ ⇒ ⇒ **新露出的端点**
    - **已过期** = 表里有 · 工具说它不再是候选 ⇒ ⇒ ⇒ **工具修好了 ⇒ 要重判**
      （⚠️ 判成 `RESOLVED` 的**不算**过期 —— 那是**修完留痕**）
    - **已修却仍在候选** = 判成 `RESOLVED` · 工具却还说它是候选
      ⇒ ⇒ ⇒ **守卫被删掉了** ⇒ ⇒ ⇒ **回归** ⇒ ⇒ ⇒ 必须报红
    """
    candidates = candidate_keys()
    judged = set(VERDICTS)
    unjudged = sorted(candidates - judged)
    stale = sorted(
        key
        for key in judged - candidates
        if VERDICTS[key][0] != RESOLVED
    )
    regressed = sorted(
        key
        for key in judged & candidates
        if VERDICTS[key][0] == RESOLVED
    )
    bad_codes = sorted(
        f"{key} => {verdict[0]}"
        for key, verdict in VERDICTS.items()
        if verdict[0] not in VERDICT_CODES
    )
    return unjudged, stale, bad_codes, regressed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="守卫候选 ⇄ 判定表 对账")
    parser.add_argument("--list", action="store_true", help="逐条列出判定（含理由）")
    args = parser.parse_args(argv)

    unjudged, stale, bad_codes, regressed = audit()
    candidates = candidate_keys()

    if args.list:
        for key in sorted(VERDICTS):
            code, reason = VERDICTS[key]
            print(f"{code:18} {key}\n{'':18} └─ {reason}")
        print(f"\n候选 {len(candidates)} 条 · 判定 {len(VERDICTS)} 条")

    if unjudged or stale or bad_codes or regressed:
        if unjudged:
            print(f"[FAIL] 新露出的候选（**没判定**）：{len(unjudged)} 条")
            for key in unjudged:
                print(f"  + {key}")
        if stale:
            print(f"[FAIL] 表里已不是候选（**判定过期**）：{len(stale)} 条")
            for key in stale:
                print(f"  - {key}")
        if regressed:
            print(
                f"[FAIL] 判成 {RESOLVED} 却**还在候选里**（守卫被删了）："
                f"{len(regressed)} 条"
            )
            for key in regressed:
                print(f"  x {key}")
        if bad_codes:
            print(f"[FAIL] 非法判定码：{len(bad_codes)} 条")
            for item in bad_codes:
                print(f"  ! {item}")
        return 1

    counts: dict[str, int] = {}
    for code, _reason in VERDICTS.values():
        counts[code] = counts.get(code, 0) + 1
    print(f"[OK] 候选 ⇄ 判定表 同步 · 候选 {len(candidates)} 条 · 判定 {len(VERDICTS)} 条")
    for code in VERDICT_CODES:
        print(f"  {code:18} {counts.get(code, 0):>4}  {VERDICT_LABELS[code]}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
