#!/usr/bin/env python3
"""清理 **E2E 流程级测试残留**（`pcs_pgtest` 的 public schema）—— TODO-154 剩的那一半。

## 为什么需要它

`scripts/seed_e2e_flows.py` 会把**流程级**的种子（项目 / 物流 / 交付物 /
签署矩阵 / 报表定义 / 授权行 / `e2e-*` 用户）灌进 **`pcs_pgtest` 的 public
schema** ⇒ ⇒ ⇒ 那个库里从此**住着测试数据** ⇒ ⇒ ⇒ 以后有人查这个库
⇒ ⇒ ⇒ 分不清哪行是业务数据、哪行是测试残留
⇒ ⇒ ⇒ `docs/release-checklist.md` §「二·bis」就是**给人看的消歧说明**，
**本脚本**是**动手清的那一半**。

## ⚠️⚠️ **范围必须窄**（本脚本最容易踩的坑）

**PG 车道自己的种子也住在这个库里**（`scripts/seed_e2e_data.py` ⇒
workspaces / projects / users / user_projects / streams）⇒ ⇒ ⇒ **清狠了 ⇒ ⇒ ⇒
PG 车道下次跑不起来**。

⇒ ⇒ ⇒ 两个种子必须**分得开**：

| 种子 | 项目号 | 用户名 |
|---|---|---|
| **E2E 流程级**（本脚本的目标） | `E2E-FLOW-0001` ⇒ 判据 **`E2E-FLOW%`** | `e2e-*`（`alice` / `erin` **不是** —— 它们是 UI 通道用的）|
| **PG 车道自己的**（⚠️ **不许动**） | `E2E-0001` ⇒ ⚠️ **不**匹配 `E2E-FLOW%` | `alice` / `bob` / …（**不**匹配 `e2e-%`）|

⚠️ **`LIKE 'E2E-%'` 是错的判据** —— 它会框住 PG 车道自己的 `E2E-0001`
⇒ ⇒ ⇒ 按它清 ⇒ ⇒ ⇒ **PG 车道自己的种子被删** ⇒ ⇒ ⇒ ⇒ 自己踩自己写的坑。

## 删除顺序：**按外键**（自动算，不手抄）

本脚本**从 ORM metadata 推导**删除顺序（不是手写表清单）⇒ ⇒ ⇒
新增一张引用项目的表 ⇒ ⇒ ⇒ **自动**被覆盖 ⇒ ⇒ ⇒ 不会「漏删 ⇒ FK 报错」。

算法（**广度优先 + 逆序删除**）：

1. **种子**：目标项目 id（`project_no LIKE 'E2E-FLOW%'`）+ 目标用户 id
   （`username LIKE 'e2e-%'`）；
2. **扩散**：凡是**外键指向**已知目标的行 ⇒ 也是目标（逐层往下）；
3. **删除**：按**发现的逆序**删 ⇒ ⇒ ⇒ 子表先删、父表后删 ⇒ ⇒ ⇒ 不撞外键。

## 安全

- **默认干跑**（只打印计划）⇒ 要真删必须显式 `--apply`；
- **库白名单**（`app.core.db_guard`）⇒ **开发库 `pcs` 一律拒绝**（fail-closed）；
- 只删**被目标引用**的行 ⇒ ⇒ ⇒ 业务行（别的项目 / 别的用户）**碰不到**；
- 干跑与真删**跑同一套计划** ⇒ ⇒ ⇒ 干跑打印什么、真删就删什么。

## 用法

```bash
cd pcs-backend
uv run python scripts/clean_e2e_residue.py            # 干跑（打印计划）
uv run python scripts/clean_e2e_residue.py --apply    # 真删
```
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from typing import Any

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

#: ⚠️ **共用核心**（TODO-227）—— 删除顺序 / 广度扩散 / 断环**只有一份实现**
#: ⇒ ⇒ ⇒ `seed_e2e_flows.py --reset` 与本脚本**同一套**机制
#: ⇒ ⇒ ⇒ 不会再出现「一边手抄清单、另一边手抄清单」的漏表。
#:
#: ⚠️ 两种导入路径：被当**模块**导入时走 `scripts._purge`；
#: ⚠️ **直接跑脚本**时（`sys.path[0]` = `scripts/`）走 `_purge`。
try:
    from scripts import _purge
except ImportError:  # pragma: no cover —— 直接跑脚本时路径可能不在
    import _purge  # type: ignore[no-redef]

#: **流程级项目**的判据 ⇒ ⚠️ **不能**写成 `E2E-%`（会框住 PG 车道自己的 `E2E-0001`）。
FLOW_PROJECT_NO_PATTERN = "E2E-FLOW%"

#: **流程级用户**的判据 ⇒ ⚠️ **不含** `alice` / `erin`（UI 通道共用 ⇒ 不能删）。
FLOW_USERNAME_PATTERN = "e2e-%"

#: 广度扩散的**上限**（防御性：万一 metadata 里有环 ⇒ 不会无限转）。
_MAX_ROUNDS = 12


async def _seed_targets(db: AsyncSession) -> dict[tuple[str, tuple[str, ...]], set[tuple]]:
    """种子目标：流程级项目 + 流程级用户。

    ⇒ 返回 `{("表名", ("引用列", …)): {值元组, …}}` —— **值是元组**
    ⇒ ⇒ ⇒ 因为**复合外键**（`equipment_list` → `equipment_type_codes`）
    ⇒ ⇒ ⇒ 的匹配键**不止一列** ⇒ ⇒ ⇒ 单列键表达不了。
    """
    from app.models.project import Project, User

    project_ids = (
        (
            await db.execute(
                select(Project.project_id).where(
                    Project.project_no.like(FLOW_PROJECT_NO_PATTERN)
                )
            )
        )
        .scalars()
        .all()
    )
    user_ids = (
        (
            await db.execute(
                select(User.user_id).where(User.username.like(FLOW_USERNAME_PATTERN))
            )
        )
        .scalars()
        .all()
    )
    targets: dict[tuple[str, tuple[str, ...]], set[tuple]] = {
        ("projects", ("project_id",)): {(pid,) for pid in project_ids},
        ("users", ("user_id",)): {(uid,) for uid in user_ids},
    }

    # ⚠️ **两张没有外键的表** ⇒ 扩散**够不着**它们 ⇒ ⇒ ⇒ 显式加种子。
    #    判据**直接取种子的常量**（单一真相源 ⇒ 种子改了这里跟着改）。
    #
    # ⚠️ `pipe_classes` 是 `piping_results.material_class` 的**父表**
    # ⇒ ⇒ ⇒ 它的子行（`piping_results` / `project_template_pipe_classes`）
    # ⇒ ⇒ ⇒ 由扩散负责**先删** ⇒ ⇒ ⇒ 顺序不会撞外键。
    try:
        from seed_e2e_flows import FLOW_MATRIX_ID, FLOW_PIPE_CLASS_ID
    except ImportError:  # pragma: no cover —— 直接跑脚本时路径可能不在
        from scripts.seed_e2e_flows import FLOW_MATRIX_ID, FLOW_PIPE_CLASS_ID
    targets[("signature_matrices", ("matrix_id",))] = {(FLOW_MATRIX_ID,)}
    targets[("pipe_classes", ("class_id",))] = {(FLOW_PIPE_CLASS_ID,)}

    return targets


def _children_of(metadata: Any) -> dict[str, list[tuple[str, tuple[str, ...], tuple[str, ...]]]]:
    """`{父表: [(子表, 子表列, 父表列), …]}` —— **按外键约束**分组（支持复合外键）。"""
    out: dict[str, list[tuple[str, tuple[str, ...], tuple[str, ...]]]] = {}
    for table in metadata.tables.values():
        for constraint in table.foreign_key_constraints:
            child_cols = tuple(fk.parent.name for fk in constraint.elements)
            parent_table = constraint.elements[0].column.table.name
            parent_cols = tuple(fk.column.name for fk in constraint.elements)
            out.setdefault(parent_table, []).append((table.name, child_cols, parent_cols))
    return out


async def _collect_doomed(
    db: AsyncSession, metadata: Any
) -> dict[str, set[tuple]]:
    """算出**要删的行**（`{表名: {主键元组, …}}`）—— **本脚本的范围**。

    ⚠️ **范围** = 流程级项目（`E2E-FLOW%`）+ 流程级用户（`e2e-%`）
    ⇒ ⇒ ⇒ 计算在 `_purge.collect_doomed`（**共用核心**）里做
    ⇒ ⇒ ⇒ 本函数只负责**给出种子**。

    ⚠️ **不要在这里手抄删除顺序** ⇒ ⇒ ⇒ 顺序由 `_purge` 从 ORM metadata 算。
    """
    seeds = await _seed_targets(db)
    return await _purge.collect_doomed(db, metadata, seeds)


#: 干跑时**给人看**的一行身份（哪一列能代表「这是哪一行」）。
_IDENTITY_COLUMN = {
    "projects": "project_no",
    "users": "username",
    "streams": "stream_name",
    "workspaces": "workspace_type",
    "deliverables": "title",
    "report_definitions": "name",
    "signature_matrices": "name",
    "pipe_classes": "class_id",
}


async def _identity(
    db: AsyncSession, metadata: Any, table_name: str, pk: tuple
) -> str:
    """一行的人话身份（`项目 E2E-FLOW-0001 (uuid)`）⇒ 干跑时**看得懂**。"""
    table = metadata.tables[table_name]
    pk_cols = tuple(c.name for c in table.primary_key.columns)
    col = _IDENTITY_COLUMN.get(table_name)
    if col is not None and col in table.c:
        rows = (
            await db.execute(
                select(table.c[col]).where(
                    tuple_(*[table.c[c] for c in pk_cols]).in_([pk])
                )
            )
        ).all()
        if rows:
            return f"{rows[0][0]!r} · {pk}"
    return f"{pk}"


async def _main(apply: bool) -> int:
    import app.models  # noqa: F401 —— 导入即注册全部表（metadata 要 mapper 就绪）
    from app.core.db_guard import (
        assert_allowed_lane_database,
        current_database_name,
    )
    from app.db.base import Base
    from app.db.session import get_async_session_factory

    factory = get_async_session_factory()
    async with factory() as session:
        # ⚠️ **库白名单**（fail-closed）—— 开发库 `pcs` 一律拒绝
        assert_allowed_lane_database(
            await current_database_name(session), purpose="E2E 残留清理脚本"
        )
        doomed = await _collect_doomed(session, Base.metadata)
        edges = await _purge.edge_rows(session, Base.metadata, doomed)
        order, cycles = _purge.delete_order(doomed, edges)
        print(f"删除计划（{len(doomed)} 张表 · {len(edges)} 条内部引用）：")
        for table_name in order:
            print(f"  · {table_name} ← {len(doomed[table_name])} 行")
            for pk in sorted(doomed[table_name], key=str):
                print(f"      · {await _identity(session, Base.metadata, table_name, pk)}")
        for child, ccols, parent, pcols, _pks in cycles:
            print(
                f"  ⚠️ 断环：{child}({', '.join(ccols)}) → {parent}"
                f"({', '.join(pcols)}) —— 互指 ⇒ 真删时先**改指**再删"
            )
        if not apply:
            print("\n干跑（未删任何东西）⇒ 要真删请加 --apply")
            return 0
        # ⚠️ **断环之后重算边** ⇒ ⇒ ⇒ 剩下的才是真依赖 ⇒ ⇒ ⇒ ⇒ 才有拓扑序
        edges, break_notes = await _purge.break_circular_refs(
            session, Base.metadata, doomed, edges
        )
        for note in break_notes:
            print(f"  （断环）{note}")
        deleted = await _purge.apply(session, Base.metadata, doomed, edges)
        await session.commit()
        print(f"\n已删除 {deleted} 行")
    return 0


if __name__ == "__main__":  # pragma: no cover — 脚本入口
    from app.core.db_guard import LaneDatabaseNotAllowed

    parser = argparse.ArgumentParser(
        description="清理 E2E 流程级测试残留（默认干跑）"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="真删（默认只干跑：打印删除计划）",
    )
    args = parser.parse_args()
    try:
        raise SystemExit(asyncio.run(_main(args.apply)))
    except LaneDatabaseNotAllowed as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
