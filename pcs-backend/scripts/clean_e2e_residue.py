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

from sqlalchemy import delete, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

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


async def _select_pks(
    db: AsyncSession,
    metadata: Any,
    table_name: str,
    match_cols: tuple[str, ...],
    values: set[tuple],
) -> set[tuple]:
    """「这张表里，这些列匹配给定值的行」⇒ 返回它们的**主键元组**。"""
    table = metadata.tables[table_name]
    pk_cols = tuple(c.name for c in table.primary_key.columns)
    rows = (
        await db.execute(
            select(*[table.c[c] for c in pk_cols]).where(
                tuple_(*[table.c[c] for c in match_cols]).in_(list(values))
            )
        )
    ).all()
    return {tuple(r) for r in rows}


async def _select_values(
    db: AsyncSession,
    metadata: Any,
    table_name: str,
    pk_values: set[tuple],
    cols: tuple[str, ...],
) -> set[tuple]:
    """「这张表里这些主键的行」⇒ 返回它们在 `cols` 上的值元组。"""
    table = metadata.tables[table_name]
    pk_cols = tuple(c.name for c in table.primary_key.columns)
    rows = (
        await db.execute(
            select(*[table.c[c] for c in cols]).where(
                tuple_(*[table.c[c] for c in pk_cols]).in_(list(pk_values))
            )
        )
    ).all()
    return {tuple(r) for r in rows}


async def _collect_doomed(
    db: AsyncSession, metadata: Any
) -> dict[str, set[tuple]]:
    """算出**要删的行**（`{表名: {主键元组, …}}`）。

    ## 算法（广度优先 + 不动点）

    ① **种子**：`E2E-FLOW%` 的项目 · `e2e-%` 的用户 · 种子自己的
       签署矩阵 / 管级（判据取 `seed_e2e_flows` 的常量 ⇒ 单一真相源）；
    ② **扩散**：凡是**外键指向** doomed 行的行 ⇒ 也是 doomed
       （逐层往下 ⇒ ⇒ ⇒ 新表**自动**被覆盖）；
    ③ 迭代到**不动点**（每轮只加 ⇒ ⇒ ⇒ 必然收敛）。

    ⚠️ **必须按「主键」记**（不是按列组）⇒ ⇒ ⇒ 因为同一张表可以因
    **不同的外键列**被判死刑 ⇒ ⇒ ⇒ 列组记法会把它们混在一起
    ⇒ ⇒ ⇒ ⇒ 删错行 / 顺序算错（实测踩过）。
    """
    doomed: dict[str, set[tuple]] = {}
    seeds = await _seed_targets(db)
    for (table_name, cols), values in seeds.items():
        pks = await _select_pks(db, metadata, table_name, cols, values)
        if pks:
            doomed.setdefault(table_name, set()).update(pks)

    for _round in range(_MAX_ROUNDS):
        changed = False
        for table in metadata.tables.values():
            tname = table.name
            for constraint in table.foreign_key_constraints:
                parent = constraint.elements[0].column.table.name
                if parent not in doomed:
                    continue
                parent_cols = tuple(e.column.name for e in constraint.elements)
                child_cols = tuple(e.parent.name for e in constraint.elements)
                src = await _select_values(
                    db, metadata, parent, doomed[parent], parent_cols
                )
                if not src:
                    continue
                matched = await _select_pks(db, metadata, tname, child_cols, src)
                new = matched - doomed.get(tname, set())
                if new:
                    doomed.setdefault(tname, set()).update(new)
                    changed = True
        if not changed:
            break
    return doomed


async def _edge_rows(
    db: AsyncSession, metadata: Any, doomed: dict[str, set[tuple]]
) -> list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]]:
    """doomed 集合**内部**的真实引用边。

    ⇒ `(子表, 子列, 父表, 父列, 那些子行的主键)` —— 只收「子行**确实**指向
    doomed 父行」的边 ⇒ ⇒ ⇒ **断环之后重算一次** ⇒ ⇒ ⇒ 剩下的就是真依赖。

    ⚠️ **为什么用「数据」而不是「metadata 的静态图」** —— metadata 说的是
    「表之间有 FK」⇒ ⇒ ⇒ 而**表级**的 FK 图**有环**
    （`projects ↔ workspaces` 互指）⇒ ⇒ ⇒ 静态图排不出顺序
    ⇒ ⇒ ⇒ ⇒ 真依赖得看**行**。
    """
    edges: list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]] = []
    for table in metadata.tables.values():
        tname = table.name
        if tname not in doomed:
            continue
        for constraint in table.foreign_key_constraints:
            parent = constraint.elements[0].column.table.name
            if parent not in doomed:
                continue
            parent_cols = tuple(e.column.name for e in constraint.elements)
            child_cols = tuple(e.parent.name for e in constraint.elements)
            src = await _select_values(
                db, metadata, parent, doomed[parent], parent_cols
            )
            if not src:
                continue
            child_pks = await _select_pks(db, metadata, tname, child_cols, src)
            if child_pks:
                edges.append((tname, child_cols, parent, parent_cols, child_pks))
    return edges


def _delete_order(
    doomed: dict[str, set[tuple]],
    edges: list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]],
) -> tuple[list[str], list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]]]:
    """⇒ 返回 `(删除顺序, 需要断开的环边)`。

    ⚠️ **Kahn 算法**：反复取「**没有子表指向它**」的表
    ⇒ ⇒ ⇒ 叶子先删 ⇒ ⇒ ⇒ ⇒ 子表一定排在父表**前面**。
    """
    indeg: dict[str, int] = {name: 0 for name in doomed}
    adjacency: dict[str, set[str]] = {name: set() for name in doomed}
    for child, _ccols, parent, _pcols, _pks in edges:
        if parent in indeg and child in indeg:
            indeg[parent] += 1
            adjacency[child].add(parent)
    ready = sorted(n for n in doomed if indeg[n] == 0)
    order: list[str] = []
    while ready:
        name = ready.pop(0)
        order.append(name)
        for parent in sorted(adjacency.get(name, ())):
            indeg[parent] -= 1
            if indeg[parent] == 0:
                ready.append(parent)
                ready.sort()
    if len(order) < len(doomed):
        missing = set(doomed) - set(order)
        # ⚠️ **排不出来 = 有环** ⇒ ⇒ ⇒ 把环**内部的边**挑出来（⇒ 要断的）
        cycles = [e for e in edges if e[0] in missing and e[2] in missing]
        if not cycles:
            raise RuntimeError(
                f"删除顺序排不出来，且找不到环边：{sorted(missing)}"
            )
        # ⚠️ **环上的表排不出来** ⇒ ⇒ ⇒ 它们的**子表**已经排完 ⇒ ⇒ ⇒
        #    ⇒ 把它们**放到最后** ⇒ ⇒ ⇒ ⇒ 断环之后就能删了
        order.extend(sorted(missing))
        return order, cycles
    return order, []


async def _break_circular_refs(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    edges: list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]],
) -> list[str]:
    """解开「doomed 集合**内部**的循环引用」⇒ 返回解开说明（供打印）。

    ## 为什么需要

    `projects.workspace_id → workspaces.workspace_id` **且**
    `workspaces.project_id → projects.project_id` ⇒ ⇒ ⇒ **互指**
    ⇒ ⇒ ⇒ 删哪一个都会被另一个挡 ⇒ ⇒ ⇒ ⇒ 而 `projects.workspace_id`
    是 **NOT NULL** ⇒ ⇒ ⇒ ⇒ 不能置空 ⇒ ⇒ ⇒ ⇒ 只能**改指**到还活着的行。

    ⇒ ⇒ ⇒ 处置：把**子方**那一列**改指**（可空就置 NULL · 否则改指到
    ⇒ ⇒ ⇒ ⇒ 一个存活的父行）⇒ ⇒ ⇒ ⇒ 这些行反正要删 ⇒ ⇒ ⇒ ⇒ 改指无副作用。
    ⇒ ⇒ ⇒ 断环之后**重算**边 ⇒ ⇒ ⇒ 剩下的就是真依赖 ⇒ ⇒ ⇒ ⇒ 才有拓扑序。
    """
    notes: list[str] = []
    for child_table, child_cols, parent, parent_cols, child_pks in edges:
        table = metadata.tables[child_table]
        pk_cols = tuple(c.name for c in table.primary_key.columns)
        for idx, col in enumerate(child_cols):
            column = table.c[col]
            if column.nullable:
                stmt = (
                    update(table)
                    .where(tuple_(*[table.c[c] for c in pk_cols]).in_(list(child_pks)))
                    .values({col: None})
                )
            else:
                # ⇒ 改指到一个**还活着**的父行（NOT NULL ⇒ 不能置空）
                alive = (
                    await db.execute(
                        select(*[metadata.tables[parent].c[c] for c in parent_cols])
                    )
                ).all()
                alive = [r for r in alive if tuple(r) not in doomed[parent]]
                if not alive:
                    raise RuntimeError(
                        f"{child_table}.{col} → {parent}：doomed 集合内部成环，"
                        f"且 {parent} 没有存活的行可改指 ⇒ 无法安全删除"
                    )
                stmt = (
                    update(table)
                    .where(tuple_(*[table.c[c] for c in pk_cols]).in_(list(child_pks)))
                    .values({col: alive[0][idx]})
                )
            await db.execute(stmt)
            notes.append(f"{child_table}.{col} → {parent}（改指 · 断环）")
    return notes


async def _apply(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    edges: list[tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]],
) -> int:
    """按 doomed 集合**真删** ⇒ 返回删掉的行数。"""
    total = 0
    order, cycles = _delete_order(doomed, edges)
    if cycles:
        raise RuntimeError(f"还有没断开的环：{[(c[0], c[2]) for c in cycles]}")
    for table_name in order:
        table = metadata.tables[table_name]
        pk_cols = tuple(c.name for c in table.primary_key.columns)
        stmt = delete(table).where(
            tuple_(*[table.c[c] for c in pk_cols]).in_(list(doomed[table_name]))
        )
        result = await db.execute(stmt)
        total += result.rowcount or 0
    return total


#: 每张表用哪个列当「人看的身份」（⇒ 干跑时能看懂要删的是**哪一行**）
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
    from app.core.db_guard import (
        LaneDatabaseNotAllowed,
        assert_allowed_lane_database,
        current_database_name,
    )
    from app.db.session import get_async_session_factory

    import app.models  # noqa: F401 —— 导入即注册全部表（metadata 要 mapper 就绪）
    from app.db.base import Base

    factory = get_async_session_factory()
    async with factory() as session:
        # ⚠️ **库白名单**（fail-closed）—— 开发库 `pcs` 一律拒绝
        assert_allowed_lane_database(
            await current_database_name(session), purpose="E2E 残留清理脚本"
        )
        doomed = await _collect_doomed(session, Base.metadata)
        edges = await _edge_rows(session, Base.metadata, doomed)
        order, cycles = _delete_order(doomed, edges)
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
        notes = await _break_circular_refs(session, Base.metadata, doomed, cycles)
        for note in notes:
            print(f"  （断环）{note}")
        # ⚠️ **断环之后重算边** ⇒ ⇒ ⇒ 剩下的才是真依赖 ⇒ ⇒ ⇒ ⇒ 才有拓扑序
        edges = await _edge_rows(session, Base.metadata, doomed)
        deleted = await _apply(session, Base.metadata, doomed, edges)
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
