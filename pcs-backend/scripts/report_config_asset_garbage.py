"""配置资产**疑似垃圾**判定报告（`TODO-316` · 裁决实施批 I · T8 · 口径修于批 J）。

## 为什么只出报告、不删

`config_assets` 表里有一批**种子/测试遗留**的资产行（`name` 形如 `asset-%`、
`created_by IS NULL`、`category='CATEGORY_1'`、`status='DRAFT'`）⇒ ⇒ ⇒ 它们
既没有作者、也没有版本链 ⇒ ⇒ ⇒ 看着就是垃圾。

⚠️ **「看着像垃圾」≠「可以删」** ⇒ ⇒ ⇒ 删除动作**要人裁**（数据不可逆）
⇒ ⇒ ⇒ 本脚本**只报告**：逐个候选统计 **8 张子表**的引用数 ⇒ ⇒ ⇒ 输出
「可删（零真引用）/ 不可删（有真引用）」两份清单 ⇒ ⇒ ⇒ **删除留给裁决**。

## 候选判据（四条全中）

```
name LIKE 'asset-%'  AND  created_by IS NULL
AND category = 'CATEGORY_1'  AND status = 'DRAFT'
```

## ⚠️ 口径修正（2026-12-17 · 裁决实施批 J · 用户裁决「全留，只修判定口径」）

**原口径把「自引用对」算成了真引用** ⇒ ⇒ ⇒ 1276 行候选**全部**判「不可删」
⇒ ⇒ ⇒ 结论「零可删」是**假象**：它们其实只被**同批残留行**引用。

⇒ 事实（2026-12-17 真库实测）：

| 候选 asset | 引用者 | 引用者的性质 |
|---|---|---|
| 1276 行（`pcs`）/ 34 行（`pcs_test`） | **各 1 条 `template_files` 行** | 同样是**测试残留**（`name` ∈ {`tpl1.xlsx`,`tpl2.xlsx`} · `file_path` 全在 `/tmp/seq_test/` · 文件早不存在） |

⇒ ⇒ ⇒ **垃圾单元是「一对」**（asset + 它那条模板文件行）⇒ ⇒ ⇒ 引用者
**自己也是残留** ⇒ ⇒ ⇒ 它**不构成真引用**。

⇒ ⇒ ⇒ **新口径**：

- **真引用** = 来自**非残留行**的引用；
- **残留签名**按表给定（见 `RESIDUE_SIGNATURES`）⇒ ⇒ ⇒ 「什么算残留」是
  **数据事实**（临时目录里的文件），**不是**结构推导；
- 候选的**真引用为 0** ⇒ 判「可删」⇒ 并附「簇内残留子行数」⇒ ⇒ ⇒
  **删除时 asset 与那些子行要一起删**（成对删 ⇒ 才不破 FK）。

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
from collections.abc import Callable, Sequence
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.sql.elements import ColumnElement  # noqa: E402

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

#: **残留签名**（按表）：命中 ⇒ 该子行**本身也是残留** ⇒ 它对候选 asset 的
#: 引用**不算真引用**（垃圾单元是「一对」⇒ 成对删）。
#:
#: ⚠️ **只有 `template_files` 有签名** ⇒ ⇒ ⇒ 其它 7 张表的行**一律算真引用**
#: ⇒ ⇒ ⇒ 口径**偏保守**（宁可少判可删，不可把业务行误判成残留）。
#:
#: ⚠️ **签名的含义 = 「物理文件在临时目录」** ⇒ ⇒ ⇒ 该文件早已不存在 ⇒ ⇒ ⇒
#: 它的存在只可能是**测试/脚本遗留**。
RESIDUE_SIGNATURES: dict[str, Callable[[], ColumnElement[bool]]] = {
    "template_files": lambda: TemplateFile.file_path.like("/tmp/%"),
}

#: 候选判据的常量（改这里 ⇒ 改判据）。
NAME_PREFIX = "asset-%"
CATEGORY = "CATEGORY_1"
STATUS = "DRAFT"

#: `IN (...)` 分块大小（SQLite 变量上限 ⇒ 一次别塞太多）。
_CHUNK = 400


def candidates_stmt():
    """候选判据的 SELECT（**只读**）。"""
    return select(ConfigAsset).where(
        ConfigAsset.name.like(NAME_PREFIX),
        ConfigAsset.created_by.is_(None),
        ConfigAsset.category == CATEGORY,
        ConfigAsset.status == STATUS,
    )


def _chunks(items: Sequence, size: int = _CHUNK):
    for i in range(0, len(items), size):
        yield items[i : i + size]


async def _count_by_asset(session, model, asset_ids: Sequence) -> dict:
    """`(asset_id, count)` 分组计数（**每表每块一条查询** ⇒ 不许 N+1×行）。"""
    out: dict = {}
    if not asset_ids:
        return out
    for chunk in _chunks(list(asset_ids)):
        rows = (
            await session.execute(
                select(model.asset_id, func.count())
                .select_from(model)
                .where(model.asset_id.in_(chunk))
                .group_by(model.asset_id)
            )
        ).all()
        for asset_id, cnt in rows:
            out[asset_id] = out.get(asset_id, 0) + int(cnt)
    return out


async def _count_residual_by_asset(session, model, asset_ids: Sequence) -> dict:
    """**残留签名**命中的引用计数（无签名 ⇒ 空 dict）。"""
    signature = RESIDUE_SIGNATURES.get(model.__tablename__)
    if signature is None or not asset_ids:
        return {}
    out: dict = {}
    for chunk in _chunks(list(asset_ids)):
        rows = (
            await session.execute(
                select(model.asset_id, func.count())
                .select_from(model)
                .where(model.asset_id.in_(chunk), signature())
                .group_by(model.asset_id)
            )
        ).all()
        for asset_id, cnt in rows:
            out[asset_id] = out.get(asset_id, 0) + int(cnt)
    return out


async def build_report(session) -> dict:
    """产出判定报告（**只读**）。

    口径（批 J 修正）：**真引用** = 引用总数 − 残留签名命中的引用数。
    """
    rows = (await session.execute(candidates_stmt())).scalars().all()
    asset_ids = [row.asset_id for row in rows]

    refs_by_table: dict[str, dict] = {}
    residual_by_table: dict[str, dict] = {}
    for model in CHILD_TABLES:
        refs_by_table[model.__tablename__] = await _count_by_asset(
            session, model, asset_ids
        )
        residual_by_table[model.__tablename__] = await _count_residual_by_asset(
            session, model, asset_ids
        )

    deletable: list[dict] = []
    referenced: list[dict] = []
    for row in rows:
        asset_id = row.asset_id
        refs: dict[str, int] = {}
        residual: dict[str, int] = {}
        real_total = 0
        for model in CHILD_TABLES:
            table = model.__tablename__
            total = refs_by_table[table].get(asset_id, 0)
            if not total:
                continue
            res = residual_by_table[table].get(asset_id, 0)
            real = total - res
            refs[table] = total
            if res:
                residual[table] = res
            real_total += real
        item = {
            "asset_id": str(asset_id),
            "name": row.name,
            "total_refs": sum(refs.values()),
            "real_refs": real_total,
            "refs": refs,
            "residual_refs": residual,
        }
        if real_total == 0:
            deletable.append(item)
        else:
            referenced.append(item)

    residual_rows = sum(
        sum(item["residual_refs"].values()) for item in deletable
    )
    return {
        "candidates": len(rows),
        "deletable": deletable,
        "referenced": referenced,
        "residual_rows_in_deletable": residual_rows,
        "child_tables": [m.__tablename__ for m in CHILD_TABLES],
    }


async def _run(args: argparse.Namespace) -> int:
    factory = get_async_session_factory()
    async with factory() as session:
        report = await build_report(session)

    print(f"候选：{report['candidates']} 行（{args.reason}）")
    print(f"统计的子表（{len(report['child_tables'])}）：{', '.join(report['child_tables'])}")
    print(
        "口径：真引用 = 引用总数 − 残留签名命中数"
        "（残留签名 = 物理文件在临时目录 ⇒ 该子行本身也是测试遗留）"
    )
    print()
    print(f"== 可删（零真引用）{len(report['deletable'])} 行 ==")
    print(
        f"   其中含簇内残留子行 {report['residual_rows_in_deletable']} 行"
        " ⇒ 删除时**与 asset 成对删**（否则破 FK）"
    )
    for item in report["deletable"]:
        detail = ", ".join(f"{k}={v}" for k, v in item["residual_refs"].items())
        print(f"  {item['asset_id']}  {item['name']}  残留子行: {detail or '无'}")
    print()
    print(f"== 不可删（有真引用）{len(report['referenced'])} 行 ==")
    for item in report["referenced"]:
        detail = ", ".join(f"{k}={v}" for k, v in item["refs"].items())
        print(
            f"  {item['asset_id']}  {item['name']}  "
            f"refs={item['total_refs']} 真引用={item['real_refs']}  ({detail})"
        )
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
