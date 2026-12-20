"""**设备一览表发布就绪度盘点**（只读 · 可复跑）—— 批 2 Task 1（`TODO-311` 前置）。

## 为什么要有这个脚本

批 2 裁决 A1（`TODO-311`）给设备一览表发布加**四类边界硬阻断** ⇒ ⇒ ⇒
严闸会**拦下现有用法**（设备还没签审 / 来源手工录入 / 项目没设备 …）
⇒ ⇒ ⇒ 裁决原话：「实施批须先跑一遍**存量**口径比对 ⇒ 把『存量里本来就不该发的』
**显式登记** ⇒ ⇒ ⇒ **不要偷偷放宽闸**」。

⇒ ⇒ ⇒ 本脚本就是那次**存量口径比对** ⇒ ⇒ ⇒ 产出落仓内
（`pcs-backend/docs/audit/equip-list-publish-readiness.md`）⇒ ⇒ ⇒
不是只落在 gitignore 的本地报告里 ⇒ ⇒ ⇒ 随仓库分发给同事。

## 口径与闸**同源**（不许抄两份）

判据全部取自 `app/services/equip_list/publish_readiness.py` ⇒ ⇒ ⇒
闸（`app/services/equip_list/publish.py`）与本脚本**逐字一致**
⇒ ⇒ ⇒ 「清单说干净、闸拦下」这件事**不可能发生**。

⚠️ 本脚本**只 `SELECT`** ⇒ ⇒ ⇒ 不写库 ⇒ ⇒ ⇒ 跑几遍结果一样
⇒ ⇒ ⇒ 可以随时复跑核对。

## 用法

```bash
cd pcs-backend
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs \\
    --out docs/audit/equip-list-publish-readiness.md
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs_test \\
    --out docs/audit/equip-list-publish-readiness.md
```

⚠️ **一库一进程** —— 每个进程只盘点**一个**库（`--database` 只给**库名**）
⇒ ⇒ ⇒ 口令从 `.env` 读、URL 在**进程内**拼 ⇒ ⇒ ⇒ **口令不进命令行**
⇒ ⇒ ⇒ 也不进 shell 历史。

⚠️ `--out` 指向同一个 Markdown 时**按库名分节** ⇒ ⇒ ⇒ 第二次跑不会覆盖
第一次的库 ⇒ ⇒ ⇒ 两个库的结果**同文件**并存。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:  # pragma: no cover - 脚本自举
    sys.path.insert(0, str(BACKEND))

from app.models.equipment import EquipmentList  # noqa: E402
from app.models.project import Project  # noqa: E402
from app.services.equip_list.publish_readiness import (  # noqa: E402
    SAMPLE_LIMIT,
    SOURCE_MODULE_NAMES,
    need_recalc_predicate,
    non_checked_predicate,
    stale_matrix_purpose_stmt,
    unknown_source_predicate,
    window_age_by_project_stmt,
    window_age_seconds,
    zero_device_projects_stmt,
)

#: Markdown 里的分节标记（按库名）⇒ ⇒ ⇒ 复跑时**替换同库分节**、不动别的库。
SECTION_FMT = "<!-- AUDIT-SECTION:{db} BEGIN -->"


# ---------------------------------------------------------------------------
# 取数（口径全部来自共享真相源）
# ---------------------------------------------------------------------------


def _per_project_counts(conn, predicate) -> dict[uuid.UUID, int]:
    """按项目分组的**全量计数**（口径 = 传入的谓词）。"""
    stmt = (
        select(EquipmentList.project_id, func.count())
        .where(predicate)
        .group_by(EquipmentList.project_id)
    )
    return {row[0]: int(row[1]) for row in conn.execute(stmt)}


def _per_project_samples(conn, predicate) -> dict[uuid.UUID, list[uuid.UUID]]:
    """按项目分组的 id 样本（**每项目 ≤ `SAMPLE_LIMIT`** 条）。"""
    stmt = select(
        EquipmentList.project_id,
        EquipmentList.equipment_id,
        func.row_number().over(
            partition_by=EquipmentList.project_id,
            order_by=EquipmentList.equipment_id,
        ),
    ).where(predicate)
    out: dict[uuid.UUID, list[uuid.UUID]] = {}
    for project_id, equipment_id, rank in conn.execute(stmt):
        if rank <= SAMPLE_LIMIT:
            out.setdefault(project_id, []).append(equipment_id)
    return out


def audit_database(engine: Engine, *, database_name: str) -> dict:
    """盘一个库 ⇒ 返回**机器可读**的报告 dict。"""
    now = datetime.now(UTC)
    with engine.connect() as conn:
        project_rows = conn.execute(
            select(Project.project_id, Project.project_no).order_by(Project.project_no)
        ).all()
        projects = {row[0]: row[1] for row in project_rows}

        non_checked_counts = _per_project_counts(conn, non_checked_predicate())
        non_checked_samples = _per_project_samples(conn, non_checked_predicate())
        need_recalc_counts = _per_project_counts(conn, need_recalc_predicate())
        need_recalc_samples = _per_project_samples(conn, need_recalc_predicate())
        unknown_counts = _per_project_counts(conn, unknown_source_predicate())
        unknown_samples = _per_project_samples(conn, unknown_source_predicate())

        zero_device = [
            {"project_id": str(row[0]), "project_no": row[1]}
            for row in conn.execute(zero_device_projects_stmt())
        ]

        stale_matrices = [
            {
                "matrix_id": str(row[0]),
                "matrix_name": row[1],
                "version_purpose": row[2],
            }
            for row in conn.execute(stale_matrix_purpose_stmt())
        ]

        ages = []
        for project_id, oldest in conn.execute(window_age_by_project_stmt()):
            age = window_age_seconds(oldest, now)
            ages.append(
                {
                    "project_id": str(project_id),
                    "project_no": projects.get(project_id, ""),
                    "window_age_seconds": age,
                    "oldest_change_at": oldest.isoformat() if oldest else None,
                }
            )

    def _rows(counts, samples) -> list[dict]:
        return [
            {
                "project_id": str(project_id),
                "project_no": projects.get(project_id, ""),
                "count": counts[project_id],
                "equipment_ids": [str(i) for i in samples.get(project_id, [])],
            }
            for project_id in sorted(counts, key=lambda p: projects.get(p, ""))
        ]

    return {
        "database": database_name,
        "generated_at": now.isoformat(),
        "source_modules": list(SOURCE_MODULE_NAMES),
        "sample_limit": SAMPLE_LIMIT,
        "criteria": {
            "need_recalc": _rows(need_recalc_counts, need_recalc_samples),
            "non_checked": _rows(non_checked_counts, non_checked_samples),
            "unknown_source": _rows(unknown_counts, unknown_samples),
            "zero_device": zero_device,
            "stale_matrix_purpose": stale_matrices,
        },
        "window_age": sorted(ages, key=lambda r: r["project_no"]),
    }


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------


#: 表格里**最多列几行**（超了只给计数 ⇒ ⇒ ⇒ 文件不被测试残留淹没
#: ⇒ ⇒ ⇒ 全量用 `--json` 出 ⇒ ⇒ ⇒ 复跑即可拿回全部行）。
MAX_TABLE_ROWS = 100


def _md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    if not rows:
        return ["_（本库无此类）_", ""]
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out.extend("| " + " | ".join(row) + " |" for row in rows[:MAX_TABLE_ROWS])
    if len(rows) > MAX_TABLE_ROWS:
        out.append(f"| _共 {len(rows)} 行 · 本表只列前 {MAX_TABLE_ROWS} 行_ | | |")
    out.append("")
    return out


#: 「处置」登记所在的**手维护**文件 ⇒ ⇒ ⇒ 本文件（机器产出）可随时重生成
#: ⇒ ⇒ ⇒ 人核结论不会被复跑冲掉。
VERDICTS_FILE = "equip-list-publish-readiness-verdicts.md"


def render_section(report: dict) -> str:
    """一个库 ⇒ 一节 Markdown。"""
    db = report["database"]
    crit = report["criteria"]
    lines: list[str] = []
    lines.append(SECTION_FMT.format(db=db))
    lines.append(f"## 库 `{db}`")
    lines.append("")
    lines.append(f"- 生成时刻：`{report['generated_at']}`")
    lines.append(
        f"- 来源模块真相源（{len(report['source_modules'])} 个）："
        + " · ".join(f"`{m}`" for m in report["source_modules"])
    )
    lines.append(f"- 样本上限：每项目 {report['sample_limit']} 个 id")
    lines.append("")

    lines.append("### 口径 ① 设备 `sign_status` ≠ `CHECKED`")
    lines.append("")
    lines.append("⇒ 闸：`EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED`（409）")
    lines.append("")
    lines.extend(
        _md_table(
            ["项目号", "项目 id", "计数", "id 样本"],
            [
                [
                    r["project_no"],
                    f"`{r['project_id']}`",
                    str(r["count"]),
                    " ".join(f"`{i}`" for i in r["equipment_ids"]) or "—",
                ]
                for r in crit["non_checked"]
            ],
        )
    )

    lines.append("### 口径 ⑤ 设备 `actual_data_status == NEED_RECALC`")
    lines.append("")
    lines.append("⇒ 闸：`EQUIP_LIST_PUBLISH_RECALC_REQUIRED`（409）")
    lines.append("")
    lines.extend(
        _md_table(
            ["项目号", "项目 id", "计数", "id 样本"],
            [
                [
                    r["project_no"],
                    f"`{r['project_id']}`",
                    str(r["count"]),
                    " ".join(f"`{i}`" for i in r["equipment_ids"]) or "—",
                ]
                for r in crit["need_recalc"]
            ],
        )
    )

    lines.append("### 口径 ② 来源未知（模块为空 / 不在 8 模块内）")
    lines.append("")
    lines.append("⇒ 闸：`EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN`（409）")
    lines.append("")
    lines.extend(
        _md_table(
            ["项目号", "项目 id", "计数", "id 样本"],
            [
                [
                    r["project_no"],
                    f"`{r['project_id']}`",
                    str(r["count"]),
                    " ".join(f"`{i}`" for i in r["equipment_ids"]) or "—",
                ]
                for r in crit["unknown_source"]
            ],
        )
    )

    lines.append("### 口径 ③ 项目零设备行")
    lines.append("")
    lines.append("⇒ 闸：`EQUIP_LIST_PUBLISH_NO_EQUIPMENT`（409）")
    lines.append("")
    lines.extend(
        _md_table(
            ["项目号", "项目 id"],
            [[r["project_no"], f"`{r['project_id']}`"] for r in crit["zero_device"]],
        )
    )

    lines.append("### 口径（词表侧）矩阵 `version_purpose` ∉ 13 值")
    lines.append("")
    lines.append("⇒ 迁移 `p10_029` 归一；**未核旧值** ⇒ 迁移**响亮失败** ⇒ 需人核")
    lines.append("")
    lines.extend(
        _md_table(
            ["矩阵名", "矩阵 id", "旧 `version_purpose`"],
            [
                [r["matrix_name"], f"`{r['matrix_id']}`", f"`{r['version_purpose']}`"]
                for r in crit["stale_matrix_purpose"]
            ],
        )
    )

    lines.append("### 附：窗口实际年龄（**时间相关** · 判据 ④）")
    lines.append("")
    lines.append(
        "⇒ 闸：`EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`（409）· "
        "上限 = `MAX_WINDOW_SECONDS`（300 秒）· **声明不能覆盖**"
    )
    lines.append("")
    lines.extend(
        _md_table(
            ["项目号", "项目 id", "最老未收敛来源", "窗口年龄（秒）", "超限？"],
            [
                [
                    r["project_no"],
                    f"`{r['project_id']}`",
                    r["oldest_change_at"] or "—",
                    "—" if r["window_age_seconds"] is None else str(r["window_age_seconds"]),
                    "**是**" if (r["window_age_seconds"] or 0) > 300 else "否",
                ]
                for r in report["window_age"]
            ],
        )
    )

    lines.append(f"<!-- AUDIT-SECTION:{db} END -->")
    lines.append("")
    return "\n".join(lines)


#: 一节 = `<!-- AUDIT-SECTION:<库名> BEGIN --> … END -->` ⇒ ⇒ ⇒ 可按库名切分。
SECTION_RE = re.compile(
    r"<!-- AUDIT-SECTION:(?P<db>[^\s]+) BEGIN -->.*?"
    r"<!-- AUDIT-SECTION:(?P=db) END -->",
    re.S,
)


def merge_sections(existing: str, section: str, db: str) -> str:
    """把**本库**那一节替换掉（别的库分节原样保留）⇒ ⇒ ⇒ 整份文件重排。

    ⚠️ **头部每次都重写** ⇒ ⇒ ⇒ 脚本改文案后复跑 ⇒ 头部不会停在旧版本
    ⇒ ⇒ ⇒ 免得「文件头说的和脚本说的不是一回事」。
    """
    sections: dict[str, str] = {}
    order: list[str] = []
    for match in SECTION_RE.finditer(existing):
        name = match.group("db")
        if name not in sections:
            order.append(name)
        sections[name] = match.group(0)
    if db not in sections:
        order.append(db)
    sections[db] = section.rstrip()
    body = "\n\n".join(sections[name].rstrip() for name in order)
    return HEADER.rstrip() + "\n\n" + body + "\n"


HEADER = f"""# 设备一览表发布就绪度盘点（批 2 · Task 1 · `TODO-311` 前置）

> ⚠️ **本文件由脚本生成** ⇒ ⇒ ⇒ 复跑命令见下 ⇒ ⇒ ⇒ 手工改动会被覆盖。

**为什么有这份清单**：批 2 裁决 A1 给发布加**四类边界硬阻断**（严闸）
⇒ ⇒ ⇒ 严闸会拦下现有用法 ⇒ ⇒ ⇒ 裁决要求「先跑存量口径比对 ⇒ 把『本来就不该发的』
**显式登记** ⇒ **不许偷偷放宽闸**」⇒ ⇒ ⇒ 这份清单就是那次比对。

**口径与闸同源**：判据取自 `pcs-backend/app/services/equip_list/publish_readiness.py`
⇒ ⇒ ⇒ 闸（`publish.py`）与盘点脚本**逐字一致** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」不可能发生。

**复跑**：

```bash
cd pcs-backend
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs \\
    --out docs/audit/equip-list-publish-readiness.md
uv run python scripts/audit_equip_list_publish_readiness.py --database pcs_test \\
    --out docs/audit/equip-list-publish-readiness.md
```

⚠️ **一库一进程**（`--database` 只给库名 ⇒ 口令从 `.env` 读 ⇒ 不进命令行）。

**「处置」不在本文件里** —— 本文件是**机器产出**（随时可重生成）⇒ ⇒ ⇒
人核结论写在**手维护**的 [`{VERDICTS_FILE}`](./{VERDICTS_FILE}) ⇒ ⇒ ⇒ 复跑不会冲掉人核。

**「处置」的填法**（人核后逐条写）：`修数据` / `登记为已知阻塞` / `该项目不发布`
⇒ ⇒ ⇒ **不许**写「放行」⇒ ⇒ ⇒ 放行 = 偷偷放宽闸 ⇒ ⇒ ⇒ 那是裁决禁止的。
"""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _engine_for(database_name: str) -> Engine:
    """按**库名**建引擎（口令从 `.env` 读 ⇒ 不进命令行）。

    ⚠️ URL 在**进程内**拼 ⇒ ⇒ ⇒ 口令既不落盘也不进命令行。
    """
    from dotenv import dotenv_values

    raw = dotenv_values(str(BACKEND / ".env"))["DATABASE_URL"]
    url = make_url(raw)
    if url.get_backend_name() == "postgresql" and url.get_driver_name() == "asyncpg":
        url = url.set(drivername="postgresql+psycopg")
    url = url.set(database=database_name)
    return create_engine(url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        default="pcs",
        help="库名（**只给库名** ⇒ 口令从 .env 读，不进命令行）",
    )
    parser.add_argument("--out", default=None, help="Markdown 输出路径（按库名分节）")
    parser.add_argument("--json", dest="json_out", default=None, help="JSON 输出路径")
    args = parser.parse_args(argv)

    engine = _engine_for(args.database)
    try:
        report = audit_database(engine, database_name=args.database)
    finally:
        engine.dispose()

    print(json.dumps(report, ensure_ascii=False, indent=2))

    if args.json_out:
        json_path = Path(args.json_out)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        existing = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        out_path.write_text(
            merge_sections(existing, render_section(report), args.database),
            encoding="utf-8",
        )
        print(f"[OK] 已写 {out_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
