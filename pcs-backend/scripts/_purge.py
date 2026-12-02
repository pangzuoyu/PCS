"""按外键**自动**算出删除顺序 ⇒ 删掉「种子集合」的行（**共用核心**）。

## 为什么把它抽出来（TODO-227）

两个脚本需要**同一套**机制：

- **`clean_e2e_residue.py`** ⇒ 删 `pcs_pgtest` public schema 里的
  **E2E 流程级残留**（范围窄：`E2E-FLOW%` / `e2e-%`）；
- **`seed_e2e_flows.py --reset`** ⇒ 删**种子自己造的**行（重灌前清干净）
  ⇒ ⚠️ 硬约束：**`users` 表一个都不删**（`user_id` 是**派生值**
  ⇒ ⇒ ⇒ 与真实 LDAP 账号**完全相同** ⇒ ⇒ ⇒ 按 id 删 = **删真实账号**）。

⇒ ⇒ ⇒ 各写一份 ⇒ ⇒ ⇒ **迟早分叉** ⇒ ⇒ ⇒ 且手抄清单**会漏表**
⇒ ⇒ ⇒ ⇒ 本仓已实测：`pms_items`（引用 `projects`）不在手抄清单里
⇒ ⇒ ⇒ ⇒ ⇒ 真库上一删就炸（`ForeignKeyViolation`）⇒ ⇒ ⇒ ⇒ 而这条路径**从没被跑到过**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （E2E 车道**不走** `--reset`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人知道**。

⇒ ⇒ ⇒ 本模块 = **那份已经验证过的机制**（`clean_e2e_residue.py` 的核心）：

1. **从 ORM metadata 推导**「哪些表引用了目标表」⇒ ⇒ ⇒ 删除顺序**自动算**；
2. **广度扩散**：凡是外键指向 doomed 行的行也是 doomed ⇒ ⇒ ⇒ 新表**自动**被覆盖；
3. **拓扑排序**（Kahn）⇒ 子表先删 ⇒ ⇒ ⇒ 不撞外键；
4. **断环**（`projects ↔ workspaces` **互指**）⇒ 可空就置空、否则**改指**到存活的行。

## 唯一的**范围差异**：**受保护的表**（`protected_tables`）

`seed_e2e_flows.py` 的硬约束是**`users` 表一个都不删** ⇒ ⇒ ⇒ 本模块支持
`protected_tables` ⇒ ⇒ ⇒ **扩散跳过**它们（不把它们的行算成 doomed）
⇒ ⇒ ⇒ **删除也跳过**（它们压根不在 doomed 集合里）⇒ ⇒ ⇒ 用户的 `user_projects`
授权行照删（那是 doomed 的）⇒ ⇒ ⇒ **人**留着。

⚠️ **这不是「保护用户数据」的通用机制** ⇒ 它保护的是**表** ⇒ ⇒ ⇒
`clean_e2e_residue.py` 不传它（那边**就是要**删 `e2e-%` 用户）。

## 用法

```python
from scripts._purge import purge_scope

deleted, notes = await purge_scope(
    db,
    Base.metadata,
    seeds={("projects", ("project_id",)): {(flow_project_id,)}},
    protected_tables=frozenset({"users"}),
)
```
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

#: 广度扩散的**上限**（防御性：万一 metadata 里有环 ⇒ 不会无限转）。
MAX_ROUNDS = 12

#: 一条「边」：`(子表, 子表列, 父表, 父表列, 子表主键元组集合)`
Edge = tuple[str, tuple[str, ...], str, tuple[str, ...], set[tuple]]


async def select_pks(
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


async def select_values(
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


async def collect_doomed(
    db: AsyncSession,
    metadata: Any,
    seeds: dict[tuple[str, tuple[str, ...]], set[tuple]],
    *,
    protected_tables: frozenset[str] = frozenset(),
) -> dict[str, set[tuple]]:
    """算出**要删的行**（`{表名: {主键元组, …}}`）。

    ## 算法（广度优先 + 不动点）

    ① **种子**：调用方给定的 `{("表名", ("列", …)): {值元组, …}}`；
    ② **扩散**：凡是**外键指向** doomed 行的行 ⇒ 也是 doomed（逐层往下
       ⇒ ⇒ ⇒ 新表**自动**被覆盖）；
    ③ 迭代到**不动点**（每轮只加 ⇒ ⇒ ⇒ 必然收敛）。

    ⚠️ **必须按「主键」记**（不是按列组）⇒ ⇒ ⇒ 因为同一张表可以因
    **不同的外键列**被判死刑 ⇒ ⇒ ⇒ 列组记法会把它们混在一起
    ⇒ ⇒ ⇒ ⇒ 删错行 / 顺序算错（实测踩过）。

    ⚠️ **`protected_tables` 里的表**：种子**不算**、扩散**跳过**
    ⇒ ⇒ ⇒ 它们的行永远不在 doomed 集合里 ⇒ ⇒ ⇒ 删除时自然跳过。
    """
    doomed: dict[str, set[tuple]] = {}
    for (table_name, cols), values in seeds.items():
        if table_name in protected_tables:
            continue
        pks = await select_pks(db, metadata, table_name, cols, values)
        if pks:
            doomed.setdefault(table_name, set()).update(pks)

    for _round in range(MAX_ROUNDS):
        changed = False
        for table in metadata.tables.values():
            tname = table.name
            if tname in protected_tables:
                continue
            for constraint in table.foreign_key_constraints:
                parent = constraint.elements[0].column.table.name
                if parent not in doomed:
                    continue
                parent_cols = tuple(e.column.name for e in constraint.elements)
                child_cols = tuple(e.parent.name for e in constraint.elements)
                src = await select_values(
                    db, metadata, parent, doomed[parent], parent_cols
                )
                if not src:
                    continue
                matched = await select_pks(db, metadata, tname, child_cols, src)
                new = matched - doomed.get(tname, set())
                if new:
                    doomed.setdefault(tname, set()).update(new)
                    changed = True
        if not changed:
            break
    return doomed


async def edge_rows(
    db: AsyncSession, metadata: Any, doomed: dict[str, set[tuple]]
) -> list[Edge]:
    """doomed 集合**内部**的引用边（子表 → 父表）⇒ 用来算删除顺序。"""
    edges: list[Edge] = []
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
            src = await select_values(
                db, metadata, parent, doomed[parent], parent_cols
            )
            if not src:
                continue
            child_pks = await select_pks(db, metadata, tname, child_cols, src)
            if child_pks:
                edges.append((tname, child_cols, parent, parent_cols, child_pks))
    return edges


def delete_order(
    doomed: dict[str, set[tuple]], edges: list[Edge]
) -> tuple[list[str], list[Edge]]:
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


def _pick_cycle_edge(cycles: list[Edge], metadata: Any) -> Edge:
    """从环边里挑一条**好断的**。

    ⚠️ **优先「子列可空」的那条** ⇒ ⇒ ⇒ 置 NULL 就断掉了
    ⇒ ⇒ ⇒ **不需要**「存活的父行」可改指。

    ⚠️ **为什么必须优先它**（实测踩过）：`projects.workspace_id` 是 **NOT NULL**
    ⇒ ⇒ ⇒ 它指向 `workspaces`；而 `workspaces.project_id`（**可空**）又指向
    `projects` ⇒ ⇒ ⇒ **互指**。
    ⇒ ⇒ ⇒ 「reset 自己的行」场景里**所有** workspaces 行都是 doomed
    ⇒ ⇒ ⇒ ⇒ **没有存活的父行可改指** ⇒ ⇒ ⇒ ⇒ 若先断 NOT NULL 那条
    ⇒ ⇒ ⇒ ⇒ ⇒ 直接失败（`RuntimeError`）。
    ⇒ ⇒ ⇒ ⇒ 断**可空**的那条（`workspaces.project_id = NULL`）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 环就断了 ⇒ ⇒ ⇒ 剩下的边（`projects → workspaces`）是**真依赖**
    ⇒ ⇒ ⇒ ⇒ 拓扑序 = 先删 `projects` · 后删 `workspaces` ✔
    """
    for edge in cycles:
        child_table, child_cols = edge[0], edge[1]
        table = metadata.tables[child_table]
        if all(table.c[c].nullable for c in child_cols):
            return edge
    return cycles[0]


async def _alive_parent_row(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    parent: str,
    parent_cols: tuple[str, ...],
) -> tuple | None:
    """`parent` 表里**还活着**的一行（不在 doomed 里）⇒ 没有则 `None`。"""
    rows = (
        await db.execute(select(*[metadata.tables[parent].c[c] for c in parent_cols]))
    ).all()
    alive = [tuple(r) for r in rows if tuple(r) not in doomed[parent]]
    return alive[0] if alive else None


async def _break_edge(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    edge: Edge,
) -> str:
    """断**一条**环边 ⇒ 返回说明。

    ⇒ ⇒ ⇒ **可空** ⇒ 置 NULL；**NOT NULL** ⇒ 改指到一个存活的父行
    ⇒ ⇒ ⇒ ⇒ 没有存活的父行 ⇒ ⇒ ⇒ **明确失败**（不猜、不硬删）。
    """
    child_table, child_cols, parent, parent_cols, child_pks = edge
    table = metadata.tables[child_table]
    pk_cols = tuple(c.name for c in table.primary_key.columns)
    if all(table.c[c].nullable for c in child_cols):
        values = {c: None for c in child_cols}
        how = "置空"
    else:
        alive = await _alive_parent_row(db, metadata, doomed, parent, parent_cols)
        if alive is None:
            raise RuntimeError(
                f"{child_table}.{'、'.join(child_cols)} → {parent}："
                f"doomed 集合内部成环，且 {parent} 没有存活的行可改指 ⇒ 无法安全删除"
            )
        values = {c: alive[idx] for idx, c in enumerate(child_cols)}
        how = "改指"
    await db.execute(
        update(table)
        .where(tuple_(*[table.c[c] for c in pk_cols]).in_(list(child_pks)))
        .values(values)
    )
    return f"{child_table}.{'、'.join(child_cols)} → {parent}（{how} · 断环）"


async def break_circular_refs(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    edges: list[Edge],
) -> tuple[list[Edge], list[str]]:
    """解开「doomed 集合**内部**的循环引用」⇒ 返回 `(重算后的边, 解开说明)`。

    ## 为什么需要

    `projects.workspace_id → workspaces.workspace_id` **且**
    `workspaces.project_id → projects.project_id` ⇒ ⇒ ⇒ **互指**
    ⇒ ⇒ ⇒ 删哪一个都会被另一个挡 ⇒ ⇒ ⇒ ⇒ 而 `projects.workspace_id`
    是 **NOT NULL** ⇒ ⇒ ⇒ ⇒ 不能置空 ⇒ ⇒ ⇒ ⇒ 只能**改指**到还活着的行
    ⇒ ⇒ ⇒ ⇒ **或者**断**另一边**（可空的那条 ⇒ 置 NULL）。

    ⇒ ⇒ ⇒ 处置：**一次只断一条**（断最少够用的 ⇒ 每断一条都是一次写库）
    ⇒ ⇒ ⇒ ⇒ 断完**重算**边 ⇒ ⇒ ⇒ ⇒ 剩下的才是真依赖 ⇒ ⇒ ⇒ ⇒ 才有拓扑序
    ⇒ ⇒ ⇒ ⇒ 循环到「没有环」为止。
    """
    notes: list[str] = []
    current = edges
    for _ in range(MAX_ROUNDS):
        _order, cycles = delete_order(doomed, current)
        if not cycles:
            return current, notes
        edge = _pick_cycle_edge(cycles, metadata)
        notes.append(await _break_edge(db, metadata, doomed, edge))
        current = await edge_rows(db, metadata, doomed)
    raise RuntimeError(
        f"断环迭代超过上限（{MAX_ROUNDS}）⇒ 拒绝继续删（宁可失败也不留下半截状态）"
    )


async def apply(
    db: AsyncSession,
    metadata: Any,
    doomed: dict[str, set[tuple]],
    edges: list[Edge],
) -> int:
    """按 doomed 集合**真删** ⇒ 返回删掉的行数。"""
    total = 0
    order, cycles = delete_order(doomed, edges)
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


async def purge_scope(
    db: AsyncSession,
    metadata: Any,
    seeds: dict[tuple[str, tuple[str, ...]], set[tuple]],
    *,
    protected_tables: frozenset[str] = frozenset(),
) -> tuple[int, list[str]]:
    """**一条调用**完成「算集合 → 算边 → 断环 → 按拓扑序删」。

    ⇒ ⇒ ⇒ 返回 `(删掉的行数, 断环说明列表)`。
    ⇒ ⇒ ⇒ ⚠️ **不 commit**（调用方决定事务边界）⇒ ⇒ ⇒ 中途失败 ⇒ 一条都不删。
    """
    doomed = await collect_doomed(
        db, metadata, seeds, protected_tables=protected_tables
    )
    edges = await edge_rows(db, metadata, doomed)
    # ⚠️ **断环之后重算边** ⇒ ⇒ ⇒ 剩下的才是真依赖 ⇒ ⇒ ⇒ ⇒ 才有拓扑序
    edges, notes = await break_circular_refs(db, metadata, doomed, edges)
    deleted = await apply(db, metadata, doomed, edges)
    return deleted, notes
