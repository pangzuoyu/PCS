"""REPORT_BUILDER 执行引擎（P8b b7）。

把一份 `ReportDefinition` 变成一张表：**声明来自定义，执行走 `query_engine`**
（15 个操作符与 JOIN 白名单只有一份实现）。

## 三条不能省的边界

1. **MaxRows 是硬闸，截断必须明说。** 静默截断 = 用户拿到少了几千行的
   报表却毫无察觉。结果里带 `truncated`，导出件上也要看得见（b8）。
2. **临时过滤条件绝不回写定义。** 执行面板允许用户临时筛一下再导出，
   那是一次性的操作；写回 `definition_json.FilterConditions` 会让下一个
   打开这份定义的人继承别人的一次临时筛选。快照进审计，不进定义。
3. **审计必写，且带条件快照。** `report_execution_logs` 是执行的账本；
   只存 `def_id` 的话，定义改过之后就再也复现不出当时查了什么。

## 多源：每源一次 SELECT + Python 组装（用户 2026-10-09 裁决）

主源先查（带过滤 + 排序 + MaxRows），从源按白名单关联键
`WHERE key IN (...)` **一次批量查**，再在 `query_engine.assemble` 里
dict lookup 关联。**不生成 SQL JOIN** —— 白名单是声明，不是让用户拼
任意笛卡尔积的口子。
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import ReportDefinition, ReportExecutionLog
from app.services.exceptions import PcsError
from app.services.report import query_engine as qe
from app.services.report.datasource_registry import DATASOURCES, join_key_for
from app.services.user_project_service import require_project_access_or_404

#: 从源批量查询的分批大小。IN 列表过长会让语句膨胀到不可用。
_BATCH_SIZE = 5000


@dataclass(frozen=True)
class ExecutionResult:
    """一次执行的产出（渲染前）。

    `headers` / `rows` 是给渲染器的中间表示；`truncated` 单独带出来是
    因为「截断了」必须在成品上可见，不能只存在于返回值里。
    """

    headers: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool
    def_version: str
    snapshot: dict[str, Any] = field(default_factory=dict)


def _visible_fields(defn: dict[str, Any]) -> list[tuple[str, str, str]]:
    """取出要渲染的字段，**跳过 `visible=False`**，按 `order` 排。

    返回 `(source, field, 表头)`。表头取别名，别名为空则退回注册表 label
    —— 用户在字段树里看到的 label 就是默认表头，别名是覆盖它。

    ⚠️ 排序键用 `order` 而不是列表下标：SPEC §3.2.2(3) 有「拖拽排序」，
    拖拽产生的 `order` 未必等于当前数组位置（前端可能只重排 order）。
    按下标排会让「拖了没反应」。
    """
    out: list[tuple[int, str, str, str]] = []
    for i, sel in enumerate(defn.get("SelectedFields") or []):
        if not sel.get("visible", True):
            continue
        src, fname = sel["source"], sel["field"]
        alias = (sel.get("alias") or "").strip()
        label = alias or DATASOURCES[src].fields[fname].label
        out.append((sel.get("order", i), src, fname, label))
    out.sort(key=lambda t: (t[0], t[1], t[2]))
    return [(src, fname, label) for _o, src, fname, label in out]


async def _fetch_source(db: AsyncSession, source: str, fields: list[str],
                        filter_spec: dict | None, sort_fields: list[str],
                        limit: int) -> list[dict]:
    """单源取数，产出 list[dict]（键是字段名）。

    顺序：先 `build_select` 再 `where` —— `apply_filters` 返回的是
    ColumnElement（布尔表达式）而不是 Select，顺序反了会得到
    `'Comparator' object has no attribute 'order_by'`。
    """
    stmt = qe.build_select(source, fields)
    stmt = stmt.where(qe.apply_filters(filter_spec))
    if sort_fields:
        stmt = qe.apply_sort(stmt, sort_fields)
    stmt = qe.paginate(stmt, limit=limit)
    result = await db.execute(stmt)
    columns = list(result.keys())
    return [dict(zip(columns, row, strict=True)) for row in result.all()]


async def _fetch_join_rows(db: AsyncSession, *, source: str, join_field: str,
                           keys: list, scope: uuid.UUID | None) -> list[dict]:
    """从源批量查（`WHERE key IN (...)`），不是 N 次查询。

    ## 项目隔离是**从表侧**也必须带的（2026-10-13 修）

    位号的唯一性是**项目内**唯一（`TaggedRecordMixin`：tag_number NOT NULL
    且 unique per project）。原先这里只按关联键 `IN (...)` 取数，于是
    **两个项目用同一个位号**时会把别人项目的行也捞进来。

    而 `query_engine.assemble` 对重复键是 `{k: row}` —— **取最后一条**，
    不报错也不告警。所以症状不是「行数爆炸」，而是**悄悄挂上别人项目的
    那一行**：报表 200、行数正常、列也齐，只是某个字段的值来自另一个项目。
    这比报错严重得多 —— 报错会让人停下，串数据不会。

    ## 公司级目录是例外，且有意

    `SUPPLIERS` 供应商名录没有 `project_id` 列（它本来就是公司级共享目录），
    对它加项目过滤会**永远查不出任何行**。故按「该源有没有 project_id」
    分支，而不是硬编码源名 —— 将来某个源从公司级变成项目级，行为自动跟着变。

    ⚠️ 这里**不**走 `apply_filters`：那是用户条件的通道，而项目过滤是
    **越权边界**。两者混在一起，将来有人改条件构造时有机会把它挤掉，
    而挤掉之后报表仍然跑得通、仍然返回 200 —— 只是多了别人的数据
    （与主源那条条件同一个理由）。
    """
    if not keys:
        return []
    cols = list(DATASOURCES[source].fields)
    stmt = qe.build_select(source, cols)
    project_col = ("project_id" in DATASOURCES[source].fields)
    out: list[dict] = []
    for i in range(0, len(keys), _BATCH_SIZE):
        chunk = keys[i:i + _BATCH_SIZE]
        where = _attr(source, join_field).in_(chunk)
        if project_col:
            where = and_(where, _attr(source, "project_id") == scope)
        result = await db.execute(stmt.where(where))
        names = list(result.keys())
        out.extend(dict(zip(names, r, strict=True)) for r in result.all())
    return out


def _attr(source: str, field_name: str):
    """数据源表上的一列（JOIN 关联键必须是最外层的真实列）。"""
    ds = DATASOURCES[source]
    model = qe._model_for(ds)          # noqa: SLF001 —— 同模块，刻意复用解析逻辑
    return getattr(model, field_name)


async def execute_definition(
    db: AsyncSession, *, def_id: uuid.UUID, user_id: uuid.UUID | None,
    project_id: uuid.UUID | None = None,
    temporary_filters: dict[str, Any] | None = None,
    temporary_max_rows: int | None = None,
    output_format: str | None = None,
    task_id: str | None = None,
    actor_roles: Sequence[str] | None = None,
) -> ExecutionResult:
    """执行一份定义并写执行日志。**纯查询 + 审计，不写 report_files**。

    文件渲染与 `report_files` 由调用方（ARQ 任务体）接上 —— 这里是
    「取到什么」与「渲染成什么」的分界。

    ## 项目作用域是硬边界，不是过滤条件

    `report_definitions.project_id` 可空（NULL = 公司级模板）。若就此放行，
    执行会**不带任何项目过滤**地全表扫描 —— 用户把一份公司级模板拖进执行
    面板，得到的是全库所有项目的数据。解析不到项目时直接 400，
    不「那就不筛吧」。
    """
    row = await db.get(ReportDefinition, def_id)
    if row is None:
        raise PcsError(f"报表定义不存在：{def_id}",
                       code="REPORT_DEFINITION_NOT_FOUND", status=404)
    if row.status != "PUBLISHED":
        raise PcsError(
            f"只有已发布的定义可执行，该定义当前是 {row.status}。",
            code="REPORT_DEFINITION_STATE", status=409,
        )
    scope = project_id or row.project_id
    if scope is None:
        raise PcsError(
            "该报表定义未绑定项目（公司级模板），执行时必须指定 project_id。"
            "**不能默认全库查询** —— 那会把别的项目的数据一起导出去。",
            code="REPORT_PROJECT_SCOPE_REQUIRED", status=400,
        )

    # ⚠️⚠️ **scope 项目必须对执行者有授权**（P10-F · TODO-174 · 跨项目读 · high）
    # ⇒ ⇒ 位置**必须**在这里：`scope` 算出来之后、**任何取数之前**
    # ⇒ ⇒ 早一点就是「先取数再判无权」⇒ ⇒ 那等于没判。
    # ⇒ ⇒ 为什么需要：定义**可见**（②a 资源 id）≠ **能取它的 scope 项目的数据**
    # ⇒ ⇒ （②b 作用域 id）⇒ ⇒ 两者都要授权判定。
    # ⇒ ⇒ 无权 ⇒ ⇒ **404**（与「不存在」同形 ⇒ ⇒ 不泄露项目存在性）。
    #
    # ⚠️⚠️ **fail-closed**（2026-11-18 · ce-code-review · TODO-192 #7）：
    # 此前是 `if scope is not None and user_id is not None:` ⇒ ⇒ `user_id` 为
    # **None** 时 ⇒ ⇒ **整段授权判定被跳过** ⇒ ⇒ ⇒ 执行照跑 ⇒ ⇒
    # ⇒ ⇒ **跨项目读**（fail-open）⇒ ⇒ 方向与本批的守卫口径相反。
    # ⇒ ⇒ ⇒ 现在：**不知道执行者是谁 ⇒ ⇒ 拒绝执行**（不取任何数）。
    if user_id is None:
        raise PcsError(
            "执行者身份未知 ⇒ ⇒ 拒绝执行（否则会跳过项目授权判定 ⇒ ⇒ 跨项目读）",
            code="REPORT_EXECUTOR_UNKNOWN", status=400,
        )
    await require_project_access_or_404(
        db, user_id=user_id, project_id=scope, actor_roles=actor_roles,
    )

    defn = dict(row.definition_json or {})
    selected = _visible_fields(defn)
    if not selected:
        raise PcsError("定义里没有可显示的字段（SelectedFields 全是 visible=false）",
                       code="REPORT_DEFINITION_INVALID", status=400)

    sources = [s.get("source") for s in defn.get("DataSources") or []]
    primary = sources[0]
    limit = temporary_max_rows or row.max_rows or 10000

    fields_by_source: dict[str, list[str]] = {}
    for src, fname, _label in selected:
        fields_by_source.setdefault(src, []).append(fname)

    # 项目过滤与用户条件**合并**成一个 AND 组。
    # ⚠️ 项目过滤不是「用户条件的一部分」：它是越权边界。把它拼进用户
    # 可编辑的条件列表里，意味着将来有人改条件构造时有机会把它挤掉，
    # 而挤掉之后报表仍然跑得通、仍然返回 200 —— 只是多了别人的数据。
    # 故这里**独立地**与用户条件合并，两者都是必需项，谁也替代不了谁。
    base_conds = defn.get("FilterConditions") or []
    conditions: list[dict[str, Any]] = [
        # ⚠️ value 必须是**原生 UUID**，不能是字符串。本仓的 `Uuid` 列
        # bind processor 直接调 `.hex`，传 str 会炸
        # `AttributeError: 'str' object has no attribute 'hex'` ——
        # 而 `apply_filters` 不校验类型，所以这个错一路冒到 SQL 才炸。
        {"operator": "EQ", "source": primary,
         "field": _project_field(primary), "value": scope},
    ]
    conditions += ([temporary_filters] if temporary_filters else base_conds)
    group = {"operator": "AND", "conditions": conditions}

    # ⚠️ **带上 direction**（2026-10-14 修，评审 P2 #9）。原先只取 `field`，
    # 于是 `ReportDefSort.direction` 在 schema 里声明、在 UI 里可选、在执行时
    # **从不读** —— 用户存 DESC、导出升序，全程无任何一层说话。
    #
    # 过滤仍按 field 走（排序目标必须是**主源已选出的**列），
    # 但保留下来的条目保留整个 dict，方向才不会在这里被吃掉。
    sort_fields = [f for f in (defn.get("SortBy") or [])
                   if f.get("field") in fields_by_source.get(primary, [])]

    main_rows = await _fetch_source(
        db, primary, fields_by_source[primary], group, sort_fields, limit + 1)
    truncated = len(main_rows) > limit
    main_rows = main_rows[:limit]

    rows_by_source: dict[str, list[dict]] = {primary: main_rows}
    join_keys: list[tuple[str, str, str, str]] = []
    for extra in sources[1:]:
        a_key, b_key = join_key_for(primary, extra)     # 白名单外 → 400
        join_keys.append((primary, a_key, extra, b_key))
        rows_by_source[extra] = await _fetch_join_rows(
            db, source=extra, join_field=b_key, scope=scope,
            keys=[r.get(a_key) for r in main_rows if r.get(a_key) is not None])

    merged = qe.assemble(rows_by_source, join_keys, primary, fields_by_source)
    headers = [label for _s, _f, label in selected]
    table = [[r.get(fname if src == primary else f"{src}.{fname}")
              for src, fname, _l in selected] for r in merged]

    snapshot = {
        **defn,
        "def_id": str(def_id),
        "FilterConditions": [temporary_filters] if temporary_filters else base_conds,
        "project_id": str(scope),
        "max_rows": limit,
        "output_format": output_format or row.output_format,
    }
    # b11：把 task_id 记在执行日志上，任务体稍后回填 report_file_id。
    # 两者构成 `/execute`(202) 与 `/report/{file_id}/status` 之间唯一的桥。
    #
    # ⚠️ **入队时已经建过一行**（2026-10-13 修，见 report_builder.py 的
    # `execute_definition_endpoint`）：不建的话「202 已返回、worker 还没
    # 消费」这段窗口里轮询端点只能 404，而前端把任何错误都当终态失败。
    # 所以这里**就地更新**那一行，而不是再插一条 —— 否则每次执行留两条日志，
    # 而 `test_execute_writes_execution_log_with_snapshot` 断言的是 1 条。
    log_row = None
    if task_id:
        log_row = (await db.execute(
            select(ReportExecutionLog).where(ReportExecutionLog.task_id == task_id)
        )).scalar_one_or_none()
    if log_row is None:
        db.add(ReportExecutionLog(
            def_id=row.def_id, def_version=row.version,
            condition_snapshot=snapshot, row_count=len(table),
            output_format=output_format or row.output_format,
            executed_by=user_id,
            is_temporary_adjust=temporary_filters is not None,
            task_id=task_id,
        ))
    else:
        # 覆盖快照：入队时那一版只有「申报了什么」，执行后这一版才是
        # 「实际查了什么」—— 后者才是可复现的那一份（模块 docstring 第 3 条）。
        log_row.condition_snapshot = snapshot
        log_row.def_version = row.version
        log_row.row_count = len(table)
        log_row.output_format = output_format or row.output_format
        log_row.executed_by = user_id
        log_row.is_temporary_adjust = temporary_filters is not None
    await db.flush()

    return ExecutionResult(
        headers=headers, rows=table, row_count=len(table),
        truncated=truncated, def_version=row.version, snapshot=snapshot,
    )


def _project_field(source: str) -> str:
    """数据源的项目列名。

    各源统一叫 `project_id`（`RecordMixin` 的 declared_attr），但仍从注册表
    取而不是硬编码：注册表是「哪些字段可查询」的真相来源，硬编码会在有人
    重命名某张表的列时静默失效 —— 而失效的表现是**少一个过滤条件**，
    不是报错。
    """
    ds = DATASOURCES[source]
    if "project_id" not in ds.fields:
        # ⚠️ **错误码不复用 `REPORT_PROJECT_SCOPE_REQUIRED`**（2026-11-25）：
        # 那个码表示「公司级模板没选项目」⇒ ⇒ ⇒ 复用 ⇒ ⇒ ⇒ 用户看到
        # 「请选一个项目」、而他**选了也没用**（这个源压根不支持按项目
        # 隔离）⇒ ⇒ ⇒ 必须**可区分**。
        # ⇒ ⇒ ⇒ 且公司级模板**建的时候**就该被拒（`definition_service
        # ._assert_primary_source_project_scopable`）⇒ ⇒ ⇒ 到这里的是
        # **存量**定义 ⇒ ⇒ ⇒ 至少要说实话。
        raise PcsError(
            f"数据源 {source} 没有 project_id 列，无法按项目隔离执行"
            "（这条模板的主数据源不支持按项目选数据）。",
            code="REPORT_DATASOURCE_NOT_PROJECT_SCOPED", status=400,
        )
    return "project_id"


__all__ = ["ExecutionResult", "execute_definition"]