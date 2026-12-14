"""批 S2 —— **记录级**（record-scoped）守卫矩阵。

## ⚠️ 为什么要有这个文件（S1 的断言对记录级端点**恒真**）

S1 的两条断言是「**无权 ⇒ 404**」+「**有权 ⇒ 非 404**」。
⇒ ⇒ ⇒ 但对**记录级**端点（项目从**记录**反查）⇒ ⇒ ⇒
守卫抛的 404 与端点自己抛的「记录不存在」404 **逐字同形**
⇒ ⇒ ⇒ 只看状态码**分不出**「被守卫拒绝」与「记录不存在」
⇒ ⇒ ⇒ 「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ **测了等于没测**（bug-2198）。

⇒ ⇒ ⇒ 本文件的做法：**记录必须真的存在**
⇒ ⇒ ⇒ 无权 ⇒ 404 ⇒ ⇒ ⇒ 此时 404 **只能**来自守卫（记录明明在）
⇒ ⇒ ⇒ 有权 ⇒ 非 404 ⇒ ⇒ ⇒ 断言**才有牙**。

## ⚠️ 三个实测踩到的坑（同 S1）

1. **`client` fixture 把守卫 mock 成永远 True** ⇒ ⇒ ⇒ 越权断言**恒绿**
   ⇒ ⇒ ⇒ 必须用 **`strict_client`**。
2. **角色闸在项目守卫之前** ⇒ ⇒ ⇒ 挑错角色 ⇒ ⇒ ⇒ **403 盖住 404**
   ⇒ ⇒ ⇒ 角色**运行时探测**（挨个试 ⇒ 遇角色闸就换下一个）。
3. **`SYSTEM_ADMIN` 会 bypass 项目守卫** ⇒ ⇒ ⇒ 兜底角色**绝不能**是它。

## ⚠️ 写端点还要多断言一条：**零写入**

被拒的请求**不许留下任何写痕迹** ⇒ ⇒ ⇒ 否则「先写后鉴权」的缺陷
（例如 bug-2039：软删前不鉴权）就抓不到 ⇒ ⇒ ⇒ 只看状态码看不出区别。
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from tests.guard_matrix_common import (
    ROLE_CANDIDATES,
    S2_COVERED,
    S2_SPECS,
    S2Spec,
    build_body,
    build_url,
    seed_aux_row,
    seed_project_workspace,
    token_subject,
    user_id_of,
)

# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def _case_id(spec: S2Spec) -> str:
    return f"{spec.method} {spec.path}"


async def _seed(
    db: Any, spec: S2Spec
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, Any, dict[str, uuid.UUID]]:
    """⇒ ⇒ ⇒ `(project_id, workspace_id, record_pk, record, aux_pks)`。

    ⚠️ **项目与工作区都是新建的** ⇒ ⇒ ⇒ 调用者对它**没有**任何授权
    ⇒ ⇒ ⇒ 「无权 ⇒ 404」的 404 **只能**来自守卫。

    ## ⚠️ 批 S2e 的三种主记录形态

    | 形态 | 怎么造 | 例子 |
    |---|---|---|
    | 普通 | `model` + `fields` + `project_id`/`workspace_id` | `cost-est` 的 `EquipmentList` |
    | **就是工作区** | `pk_from_workspace=True` | `GET /workspaces/{id}` |
    | **造不出来** | `prepare` 钩子返回那一行 | `flash` 的 `Stream`（要 `StreamService.create`）|
    """
    project_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    ws = await seed_project_workspace(db, project_id, workspace_id, owner=uuid.uuid4())
    resolved: dict[str, uuid.UUID] = {}
    # ⚠️ **先造 pre_seeds**（FK 前置）⇒ ⇒ ⇒ 主记录才能引用它们的 PK
    # ⇒ ⇒ ⇒ （`Deliverable.matrix_id` ← `SignatureMatrix.matrix_id`）。
    for aux in spec.pre_seeds:
        resolved[aux.name] = await seed_aux_row(
            db,
            aux,
            resolved=resolved,
            project_id=project_id,
            workspace_id=workspace_id,
        )
    if spec.pk_from_workspace:
        record = ws
        pk = getattr(ws, spec.pk_attr)
    elif spec.prepare is not None:
        # ⚠️ **`prepare` 返回 `None`** ⇒ ⇒ ⇒ 主记录照常用 `model` + `fields` 造
        # ⇒ ⇒ ⇒ （`report` 族：钩子只负责在**存储根**里落一个真文件）。
        record = await spec.prepare(db, project_id, workspace_id)
        pk = getattr(record, spec.pk_attr) if record is not None else None
    else:
        record = None
        pk = None
    if record is None:
        extra: dict[str, Any] = {"project_id": project_id}
        if spec.workspace:
            extra["workspace_id"] = workspace_id
        for col, aux_name in spec.main_refs.items():
            if aux_name not in resolved:
                raise KeyError(f"{_case_id(spec)} 的 main_refs 引用了未造的 {aux_name}")
            extra[col] = resolved[aux_name]
        record = spec.model(**spec.fields, **extra)
        db.add(record)
        await db.flush()
        pk = getattr(record, spec.pk_attr)
    resolved["main"] = pk
    # ⚠️ **再造 post_seeds**（引用主记录）⇒ ⇒ ⇒ 请求体里能拿到它们的 PK
    # ⇒ ⇒ ⇒ （`sign-step` 的 `version_id`）。
    for aux in spec.post_seeds:
        resolved[aux.name] = await seed_aux_row(
            db,
            aux,
            resolved=resolved,
            project_id=project_id,
            workspace_id=workspace_id,
        )
    await db.commit()
    return project_id, workspace_id, pk, record, resolved


def _snapshot(record: Any) -> dict[str, Any]:
    """⇒ ⇒ ⇒ 行的**全部列**快照（用于「零写入」断言）。

    ⚠️ 用 **ORM 的属性名**（`mapper.columns` 的 key）⇒ ⇒ ⇒ 不是列名
    ⇒ ⇒ ⇒（有的列名是 Python 关键字 ⇒ 属性名带下划线，如 `pass` ⇒ `pass_`）。
    """
    return {
        key: getattr(record, key) for key in record.__mapper__.columns.keys()
    }


async def _send(
    client: Any,
    spec: S2Spec,
    pk: uuid.UUID,
    seeded: dict[str, uuid.UUID],
    role: str,
    aux_pks: dict[str, uuid.UUID] | None = None,
) -> Any:
    """发一次请求（**角色闸 403** 与其它 403 区分开）。"""
    from app.core.security import create_access_token
    from app.services._sliding_window_rate_limit import clear_all_rate_limits

    token = create_access_token(subject=token_subject(spec.method, spec.path), role=role)
    headers = {"Authorization": f"Bearer {token}"}
    clear_all_rate_limits()
    return await client.request(
        spec.method,
        build_url(spec, pk, seeded),
        json=build_body(spec, seeded, pk=pk, aux_pks=aux_pks),
        headers=headers,
    )


def _is_role_gate(resp: Any) -> bool:
    """403 且文案是「需要角色 …」⇒ ⇒ ⇒ **角色闸**（不是业务 403）。"""
    return resp.status_code == 403 and "需要角色" in resp.text


def _error_code(resp: Any) -> str | None:
    """错误信封里的业务码（`ErrorResponse.code`）⇒ ⇒ ⇒ 取不到 ⇒ `None`。"""
    try:
        return resp.json().get("code")
    except Exception:  # noqa: BLE001 —— 非 JSON 响应 ⇒ 没有码
        return None


async def _send_with_role_probe(
    client: Any,
    spec: S2Spec,
    pk: uuid.UUID,
    seeded: dict[str, uuid.UUID],
    aux_pks: dict[str, uuid.UUID] | None = None,
) -> Any:
    """挨个试兜底角色 ⇒ ⇒ ⇒ 遇到**角色闸**就换下一个 ⇒ ⇒ ⇒ 拿到**业务**响应。

    ⚠️ **`spec.roles` 优先**（批 S2h）：端点的角色闸**只允许** `SYSTEM_ADMIN`
    ⇒ ⇒ ⇒ 兜底角色挨个撞 403 ⇒ ⇒ ⇒ 探针会把最后一个 403 当成业务响应
    ⇒ ⇒ ⇒ 断言恒红 ⇒ ⇒ ⇒ 那种端点必须**显式**给 `roles`。
    """
    resp = None
    for role in spec.roles or ROLE_CANDIDATES:
        resp = await _send(client, spec, pk, seeded, role, aux_pks)
        if not _is_role_gate(resp):
            break
    assert resp is not None
    return resp


async def _row_count(db: Any, model: Any) -> int:
    """该表的**行数**（「新建」型端点的「零写入」判据）。"""
    from sqlalchemy import func, select

    return int(
        (await db.execute(select(func.count()).select_from(model))).scalar_one()
    )


def _dig(item: Any, path: tuple[str, ...]) -> Any:
    """按路径取值（`("entry", "source_record_id")` ⇒ 两层）。"""
    cur = item
    for key in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def _batch_failed_items(resp: Any) -> list[Any]:
    """批量响应里的**失败清单**。"""
    try:
        payload = resp.json()
    except Exception:  # noqa: BLE001 —— 非 JSON ⇒ 没有清单
        return []
    failed = payload.get("failed") if isinstance(payload, dict) else None
    return list(failed) if isinstance(failed, list) else []


def _count_model(spec: S2Spec) -> Any | None:
    """⇒ ⇒ ⇒ 「零写入」要数**行数**的那张表（`None` = 不数行数）。

    ⚠️ **写面 ≠ 种子表** ⇒ ⇒ ⇒ 必须用 `zero_write_model`
    （`cost-est` 写 `CostEstResult` · `flash` 写 `FlashResult`
    ⇒ ⇒ ⇒ `sep-equip` 写 `SepEquipResult`）。
    """
    if spec.zero_write not in ("count", "row+count"):
        return None
    return spec.zero_write_model or spec.model


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", S2_SPECS, ids=_case_id)
@pytest.mark.asyncio
async def test_ungranted_caller_gets_404(spec: S2Spec, strict_client, db_session):
    """⚠️ **无权 ⇒ 404**（记录**真的存在** ⇒ ⇒ ⇒ 404 只能来自守卫）。

    ⚠️ **批量端点不走这一条**（`mode="batch"`）⇒ ⇒ ⇒ 守卫以**失败项**表达
    ⇒ ⇒ ⇒ 断言见 `test_ungranted_caller_entry_is_reported_as_failed`。
    """
    if spec.mode == "batch":
        pytest.skip("批量端点 ⇒ 守卫以失败项表达 ⇒ 走另一条断言")
    project_id, workspace_id, pk, record, aux_pks = await _seed(db_session, spec)
    seeded = {"project_id": project_id, "workspace_id": workspace_id}
    # ⚠️ **先 refresh 再快照** ⇒ ⇒ ⇒ 快照是**库里那个形状**
    # ⇒ ⇒ ⇒ （SQLite 存的是 naive UTC ⇒ 与内存里的 tz-aware 值不等 ⇒
    # ⇒ ⇒ ⇒ ⇒ 不然「零写入」断言会被**时区**误报）
    await db_session.refresh(record)
    before = _snapshot(record)
    count_model = _count_model(spec)
    before_count = (
        await _row_count(db_session, count_model) if count_model is not None else None
    )
    resp = await _send_with_role_probe(strict_client, spec, pk, seeded, aux_pks)
    assert resp.status_code == 404, (
        f"{_case_id(spec)} 无权时返回 {resp.status_code}（期望 404）⇒ ⇒ "
        f"要么守卫没触发，要么请求没过框架层校验（{resp.text[:200]}）"
    )
    # ⚠️ **断到「码」这一层** ⇒ ⇒ ⇒ 端点**自己**抛的 404（码不同）
    # ⇒ ⇒ ⇒ **混不进来** ⇒ ⇒ ⇒ 「无权 ⇒ 404」才不是恒真。
    if spec.guard_code is not None:
        assert _error_code(resp) == spec.guard_code, (
            f"{_case_id(spec)} 404 的错误码是 {_error_code(resp)}"
            f"（期望守卫的 {spec.guard_code}）⇒ ⇒ "
            f"⇒ 这个 404 可能**不是**守卫抛的（业务自己也会抛 404）"
            f"⇒ ⇒ ⇒ 断言恒真 ⇒ ⇒ ⇒ 测了等于没测（{resp.text[:200]}）"
        )
    # ⚠️ **零写入**：被拒的请求**不许**留下任何写痕迹
    # ⇒ ⇒ ⇒ 否则「先写后鉴权」的缺陷（bug-2039 那种）就抓不到
    # ⇒ ⇒ ⇒ 只看状态码看不出区别。
    # ⚠️ **GET 也要断**（批 S2e 扩的）⇒ ⇒ ⇒ `GET /workspaces/{id}`
    # ⇒ ⇒ ⇒ 会写 `last_accessed_at` ⇒ ⇒ ⇒ 「守卫先于写」才断得住。
    if spec.zero_write in ("row", "row+count"):
        await db_session.refresh(record)
        assert _snapshot(record) == before, (
            f"{_case_id(spec)} 被拒却改了记录 ⇒ ⇒ ⇒ 守卫在**写之后**"
            f"（先写后鉴权）⇒ ⇒ ⇒ 越权用户能改别人的记录"
        )
    if count_model is not None:
        # ⚠️ **新建**型端点 ⇒ ⇒ ⇒ 快照**看不见**新建的行
        # ⇒ ⇒ ⇒ 改断**行数**（否则这条断言恒真 ⇒ ⇒ ⇒ 假绿）。
        after_count = await _row_count(db_session, count_model)
        assert after_count == before_count, (
            f"{_case_id(spec)} 被拒却**新建了行**（{before_count} → {after_count}）"
            f"⇒ ⇒ ⇒ 守卫在**写之后**（先写后鉴权）"
            f"⇒ ⇒ ⇒ 越权用户能往别人项目里塞数据"
        )


@pytest.mark.parametrize("spec", S2_SPECS, ids=_case_id)
@pytest.mark.asyncio
async def test_ungranted_caller_entry_is_reported_as_failed(
    spec: S2Spec, strict_client, db_session
):
    """⚠️ **批量端点**：无权 ⇒ **整体 404**（**体不变**），但**我们那条**落在 `failed` 里。

    ## ⚠️ 为什么批量端点要单独一档

    `POST /streams/batch-submit` 的跨项目条目按「**不存在**」处理
    ⇒ ⇒ ⇒ 表达成 `failed[]` 里的一条；
    `POST /equipment-list/bulk-sync` ⇒ 同上。

    ⚠️⚠️ **2026-12-14 修订**（TODO-294 · 裁决实施批 A）—— 两个批量端点此前回
    **207 / 200**（整体 2xx）⇒ ⇒ ⇒ 「无权」与「不存在」之间留着枚举缝
    ⇒ ⇒ ⇒ 改为：批次里有「不存在 / 跨项目」条目 ⇒ **整体 404**
    （**响应体不变** ⇒ 仍是批次结果）⇒ ⇒ ⇒ 与单对象端点**同一条规则**。

    ⇒ ⇒ ⇒ 「无权 ⇒ 404」在批量端点上**恒不成立**（它是「整批 404」，
    **不是**「单条 404」）⇒ ⇒ ⇒ 断言必须改成
    ⇒ ⇒ ⇒ 「**我们那条**在 `failed` 里」+「码是**守卫**那个」
    ⇒ ⇒ ⇒ + 「**没有**任何一条被写成成功」。

    ⚠️ **码必须对得上**：`SIM_STREAM_NOT_FOUND`（与「真不存在」**同码** ⇒
    枚举不出存在性 —— 这正是设计）· `SOURCE_RECORD_NOT_FOUND`（bulk-sync）。
    """
    if spec.mode != "batch":
        pytest.skip("非批量端点 ⇒ 走「无权 ⇒ 404」那条")
    project_id, workspace_id, pk, record, aux_pks = await _seed(db_session, spec)
    seeded = {"project_id": project_id, "workspace_id": workspace_id}
    await db_session.refresh(record)
    before = _snapshot(record)
    count_model = _count_model(spec)
    before_count = (
        await _row_count(db_session, count_model) if count_model is not None else None
    )
    resp = await _send_with_role_probe(strict_client, spec, pk, seeded, aux_pks)
    assert resp.status_code == spec.batch_status, (
        f"{_case_id(spec)} 无权时返回 {resp.status_code}"
        f"（期望 {spec.batch_status}）⇒ ⇒ {resp.text[:300]}"
    )
    failed = _batch_failed_items(resp)
    ours = [
        item
        for item in failed
        if str(_dig(item, spec.batch_fail_id_path)) == str(pk)
    ]
    assert ours, (
        f"{_case_id(spec)} 无权时**我们那条不在 failed 里** ⇒ ⇒ "
        f"⇒ 守卫没生效（或它偷偷放行了）⇒ ⇒ failed={failed}"
    )
    assert ours[0].get(spec.batch_fail_code_field) == spec.batch_fail_code, (
        f"{_case_id(spec)} 失败项的码是 {ours[0].get(spec.batch_fail_code_field)!r}"
        f"（期望守卫的 {spec.batch_fail_code!r}）⇒ ⇒ ⇒ ⇒ 这个失败**可能不是**"
        f"⇒ ⇒ ⇒ ⇒ 守卫抛的 ⇒ ⇒ ⇒ ⇒ 断言恒真 ⇒ ⇒ ⇒ ⇒ 测了等于没测"
    )
    # ⚠️ **一条都不许成功** ⇒ ⇒ ⇒ 否则「部分放行」会被这条断言放过。
    payload = resp.json()
    assert not payload.get("succeeded"), (
        f"{_case_id(spec)} 无权时却**成功了几条** ⇒ ⇒ ⇒ 守卫漏了"
        f"（{payload.get('succeeded')}）"
    )
    # ⚠️ **零写入**（与普通端点同口径）
    if spec.zero_write in ("row", "row+count"):
        await db_session.refresh(record)
        assert _snapshot(record) == before, (
            f"{_case_id(spec)} 被拒却改了记录 ⇒ ⇒ ⇒ 守卫在**写之后**"
        )
    if count_model is not None:
        after_count = await _row_count(db_session, count_model)
        assert after_count == before_count, (
            f"{_case_id(spec)} 被拒却**新建了行**（{before_count} → {after_count}）"
            f"⇒ ⇒ ⇒ 守卫在**写之后**"
        )


@pytest.mark.parametrize("spec", S2_SPECS, ids=_case_id)
@pytest.mark.asyncio
async def test_granted_caller_is_not_guard_404(
    spec: S2Spec, strict_client, db_session, grant_project
):
    """⚠️ **正向对照** —— 有权 ⇒ **不是**守卫的 404。

    ⚠️ 只测「无权 ⇒ 404」的话，**「永远拒绝」的端点也能过** ⇒ ⇒ ⇒
    ⇒ ⇒ 这一条是那一条的**牙齿**。
    """
    project_id, workspace_id, pk, _record, aux_pks = await _seed(db_session, spec)
    seeded = {"project_id": project_id, "workspace_id": workspace_id}
    user_id = user_id_of(spec.method, spec.path)
    await grant_project(user_id, project_id)
    resp = await _send_with_role_probe(strict_client, spec, pk, seeded, aux_pks)
    # ⚠️ 断的是「**不是守卫的 404**」⇒ ⇒ ⇒ 端点**自己**抛的 404
    # ⇒ ⇒ ⇒ （码与守卫的不同 ⇒ 例：`CHANGE_NOTICE_NOT_FOUND`）**允许**
    # ⇒ ⇒ ⇒ 断言才不会被业务错误码绊倒。
    if spec.mode == "batch":
        # ⚠️ 批量端点：有权 ⇒ **我们那条不许落在 failed 里**。
        failed = _batch_failed_items(resp)
        ours = [
            item
            for item in failed
            if str(_dig(item, spec.batch_fail_id_path)) == str(pk)
        ]
        assert not ours, (
            f"{_case_id(spec)} 有授权时仍被守卫判成失败 ⇒ ⇒ 守卫恒拒"
            f"（或种子不足）（{failed}）"
        )
    else:
        guard_404 = resp.status_code == 404 and (
            spec.guard_code is None or _error_code(resp) == spec.guard_code
        )
        assert not guard_404, (
            f"{_case_id(spec)} 有授权时仍被守卫 404 ⇒ ⇒ 守卫恒拒（或种子不足）"
            f"（{resp.text[:200]}）"
        )
    if spec.positive_status is not None:
        assert resp.status_code == spec.positive_status, (
            f"{_case_id(spec)} 有授权时返回 {resp.status_code}"
            f"（期望 {spec.positive_status}）⇒ ⇒ {resp.text[:200]}"
        )


# ---------------------------------------------------------------------------
# 棘轮
# ---------------------------------------------------------------------------


def test_s2_covered_never_shrinks() -> None:
    """⚠️ **S2 覆盖只许增不许减**（删一条 = 悄悄少守一个端点）。

    ⚠️ **批 S2g**：79 → **103**（审计工具修好 service 层盲区 ⇒ 新露出 24 条
    ⇒ ⇒ ⇒ 那些端点**从没有过任何断言** ⇒ ⇒ ⇒ 补上）。

    ⚠️ **批 S2h**：103 → **106**（审计工具再补一条**服务层 classmethod**
    ⇒ ⇒ ⇒ `equip_list` 的 GET/DELETE ⇒ ⇒ ⇒ 此前**从没有过任何断言**
    ⇒ ⇒ ⇒ + `POST /equip-lib/settle`（修完真缺口后**新露出的** record-scoped）。

    ⚠️ **批 S2i**：106 → **109**（`locks` 的 acquire/renew/release
    ⇒ ⇒ ⇒ **TODO-275 修完真缺口**（用户裁决「甲」· 加守卫）⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 它们从 `role_only` 变成 `authz` ⇒ ⇒ ⇒ 此前**一条断言都没有**）。

    ⚠️ **批 S2m**：109 → **112**（`report/styles` 族 ×3
    ⇒ ⇒ ⇒ 审计工具修好「类方法里的守卫」盲区 ⇒ ⇒ ⇒ `revise` / `activate`
    ⇒ ⇒ ⇒ + 收紧读面 ⇒ ⇒ ⇒ `GET /styles/{style_id}`
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 三条此前**一条断言都没有**）。
    """
    assert len(S2_COVERED) >= 112, (
        f"S2 覆盖从 112 条变成了 {len(S2_COVERED)} 条 ⇒ ⇒ "
        f"⇒ 要么补回断言，要么写清理由"
    )


def test_every_s2_covered_endpoint_really_has_a_guard() -> None:
    """⚠️ **自证**：S2 覆盖的每一条**确实**被审计工具判成 `authz`。

    ⚠️ **为什么要自证**：清单会**静默过期** ⇒ ⇒ ⇒ 端点被重命名/删除后，
    ⇒ ⇒ ⇒ 这份清单还留着它 ⇒ ⇒ ⇒ 覆盖数看着在涨、实际端点已经没人守。
    """
    from scripts.audit_list_endpoints import enumerate_endpoints

    authz = {
        (r["method"], r["path"])
        for r in enumerate_endpoints()
        if r["state"] == "authz"
    }
    missing = S2_COVERED - authz
    assert not missing, (
        f"这些端点已不在「有项目守卫」的清单里 ⇒ ⇒ "
        f"⇒ 请从 S2 覆盖里删掉（或它们是端点重命名 ⇒ 同步改路径）：{sorted(missing)}"
    )


def test_s2_covered_does_not_overlap_s1_matrix() -> None:
    """⚠️ **S1 与 S2 不许重叠**（重叠 = 同一条被算两遍，覆盖数虚高）。"""
    from tests.api.v1.test_guard_matrix_strict import S1_CASES

    s1 = {(c.method, c.path) for c in S1_CASES}
    overlap = S2_COVERED & s1
    assert not overlap, f"端点同时被算进 S1 和 S2：{sorted(overlap)}"
