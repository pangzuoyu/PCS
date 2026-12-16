"""配置资产**疑似垃圾**判定报告（`TODO-316` · 裁决实施批 I · T8）。

## 为什么只出报告、不删

`config_assets` 表里有一批**种子/测试遗留**的资产行（`name` 形如 `asset-%`、
`created_by IS NULL`、`category='CATEGORY_1'`、`status='DRAFT'`）⇒ ⇒ ⇒ 它们
既没有作者、也没有版本链 ⇒ ⇒ ⇒ 看着就是垃圾。

⚠️ **「看着像垃圾」≠「可以删」** ⇒ ⇒ ⇒ 删除动作**要人裁**（数据不可逆）
⇒ ⇒ ⇒ 本脚本**只报告**：逐个候选统计 **8 张子表**的引用数 ⇒ ⇒ ⇒ 输出
「可删（零引用）/ 不可删（有引用）」两份清单 ⇒ ⇒ ⇒ **删除留给裁决**。

## 候选判据（四条全中）

```
name LIKE 'asset-%'  AND  created_by IS NULL
AND category = 'CATEGORY_1'  AND  status = 'DRAFT'
```

## 引用统计（8 张子表）

`config_assets.asset_id` 的**全部**外键目标（ORM metadata 自动发现 ⇒ 不会漏）：

| 子表 | ORM |
|---|---|
| `config_versions` | `ConfigVersion` |
| `formula_definitions` | `FormulaDefinition` |
| `coefficient_tables` | `CoefficientTable` |
| `template_files` | `TemplateFile` |
| `project_templates` | `ProjectTemplate` |
| `pipe_classes` | `PipeClass` |
| `stream_symbols` | `StreamSymbol` |
| `pipe_code_templates` | `PipeCodeTemplate` |

## 用法

    cd pcs-backend
    uv run python scripts/report_config_asset_garbage.py

⚠️ **只读** ⇒ 本脚本**永不** DELETE / UPDATE。
⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import func, select  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402
from app.models.config_domain import (  # noqa: E402
    CoefficientTable,
    ConfigAsset,
    ConfigVersion,
    FormulaDefinition,
    PipeClass,
    ProjectTemplate,
    TemplateFile,
)
from app.models.pipe_code_template import PipeCodeTemplate  # noqa: E402
from app.models.stream_symbol import StreamSymbol  # noqa: E402

#: 引用 `config_assets.asset_id` 的 8 张子表（ORM 类）。
CHILD_TABLES = (
    ConfigVersion,
    FormulaDefinition,
    CoefficientTable,
    TemplateFile,
    ProjectTemplate,
    PipeClass,
    StreamSymbol,
    PipeCodeTemplate,
)

#: 候选判据的常量（改这里 ⇒ 改判据）。
NAME_PREFIX = "asset-%"
CATEGORY = "CATEGORY_1"
STATUS = "DRAFT"


def candidates_stmt():
    """候选判据的 SELECT（**只读**）。"""
    return select(ConfigAsset).where(
        ConfigAsset.name.like(NAME_PREFIX),
        ConfigAsset.created_by.is_(None),
        ConfigAsset.category == CATEGORY,
        ConfigAsset.status == STATUS,
    )


async def count_references(session, asset_id) -> dict[str, int]:
    """统计一个资产在 8 张子表里的引用数（**每表一条计数查询** ⇒ 不许 N+1×行）。"""
    counts: dict[str, int] = {}
    for model in CHILD_TABLES:
        counts[model.__tablename__] = (
            await session.execute(
                select(func.count())
                .select_from(model)
                .where(model.asset_id == asset_id)
            )
        ).scalar_one()
    return counts


async def build_report(session) -> dict:
    """产出判定报告（**只读**）。"""
    rows = (await session.execute(candidates_stmt())).scalars().all()
    deletable: list[dict] = []
    referenced: list[dict] = []
    for row in rows:
        counts = await count_references(session, row.asset_id)
        total = sum(counts.values())
        item = {
            "asset_id": str(row.asset_id),
            "name": row.name,
            "total_refs": total,
            "refs": {k: v for k, v in counts.items() if v},
        }
        if total == 0:
            deletable.append(item)
        else:
            referenced.append(item)
    return {
        "candidates": len(rows),
        "deletable": deletable,
        "referenced": referenced,
        "child_tables": [m.__tablename__ for m in CHILD_TABLES],
    }


async def _run(args: argparse.Namespace) -> int:
    factory = get_async_session_factory()
    async with factory() as session:
        report = await build_report(session)

    print(f"候选：{report['candidates']} 行（{args.reason}）")
    print(f"统计的子表（{len(report['child_tables'])}）：{', '.join(report['child_tables'])}")
    print()
    print(f"== 可删（零引用）{len(report['deletable'])} 行 ==")
    for item in report["deletable"]:
        print(f"  {item['asset_id']}  {item['name']}")
    print()
    print(f"== 不可删（有引用）{len(report['referenced'])} 行 ==")
    for item in report["referenced"]:
        detail = ", ".join(f"{k}={v}" for k, v in item["refs"].items())
        print(f"  {item['asset_id']}  {item['name']}  refs={item['total_refs']}  ({detail})")
    print()
    print(
        "[NOTE] 本脚本**只报告不删** ⇒ 删除动作**待人裁**"
        "（数据不可逆 ⇒ 不由脚本代劳）"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="配置资产疑似垃圾的判定报告（只读 · 不删）。",
    )
    parser.add_argument(
        "--reason",
        default="name like 'asset-%' AND created_by IS NULL "
        "AND category='CATEGORY_1' AND status='DRAFT'",
        help="判据说明（仅打印用）",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 报告失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
