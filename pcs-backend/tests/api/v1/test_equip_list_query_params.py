"""`GET /api/v1/equipment-list` 的查询参数 —— **唯一真相是活端点**（TODO-281）。

## 为什么要有这条

批 A2 删掉了 `app/schemas/equip_list.py::EquipListListFilter` —— 那个模型
**全仓零引用**（活端点**手写**了同样 7 个查询参数）⇒ ⇒ ⇒ 于是同一组参数
曾有**两份真相**：

- 死模型那份：还写着 `F=Frozen`（而后端枚举里 `F` = **Future**）⇒ ⇒ ⇒
  **错文案在契约之外** ⇒ ⇒ ⇒ 没人被它坑到，但它是**下一次漂移**的种子；
- 活端点那份：**唯一**真正生效的。

⇒ ⇒ ⇒ 删死模型后 ⇒ ⇒ ⇒ **活端点的 7 个参数必须逐字不变**
⇒ ⇒ ⇒ 本测试把它们**钉死**（名字 + 边界）⇒ ⇒ ⇒
谁改了查询面 ⇒ ⇒ ⇒ **即红**（而不是「偷偷加一个参数」）。

## 为什么**不**断言「死模型不存在」

死模型删了就是删了；再写一条「它必须不存在」的断言 ⇒ ⇒ ⇒ 将来有人**复用**
这个名字（重新定义一个真在用的过滤模型）⇒ ⇒ ⇒ 那条断言会**误红**
⇒ ⇒ ⇒ 反而制造「删断言」的压力。

⇒ ⇒ ⇒ 本测试只钉**真正生效**的那一份（活端点）⇒ ⇒ ⇒ 契约面才是真相。

## 契约面（为什么**顺带**钉它）

`EquipListListFilter` **不在** OpenAPI 里 ⇒ ⇒ ⇒ 活端点的 7 个查询参数
就是**契约**本身 ⇒ ⇒ ⇒ 参数改名/加参数 = **契约变更**
⇒ ⇒ ⇒ 必须走「滚 `openapi-baseline.json`」那条路 ⇒ ⇒ ⇒ 而**静默**改掉
是最坏的一种 ⇒ ⇒ ⇒ 钉住。

⚠️ **刻意不钉 `equipment_status` 的取值形状**（枚举化 / `maxLength`）
⇒ ⇒ ⇒ 那是 `TODO-239②`（后端词表校验 422）要做的**契约变更**
⇒ ⇒ ⇒ 提前钉死会把那条路**堵死** ⇒ ⇒ ⇒ 本文件只守**参数名与分页边界**。
"""

from __future__ import annotations

_QUERY_ONLY = "query"


def _list_params() -> dict[str, dict]:
    """契约里 `GET /equipment-list` 的**查询**参数（name → 参数片段）。

    ⚠️ 必须按 `in == "query"` 过滤：契约里还有 `authorization` 这个
    **header** 参数（FastAPI 的依赖注入产物）⇒ ⇒ ⇒ 不过滤会把它算进来。
    """
    from app.main import create_app

    spec = create_app().openapi()
    op = spec["paths"]["/api/v1/equipment-list"]["get"]
    return {
        p["name"]: p for p in op.get("parameters", []) if p.get("in") == _QUERY_ONLY
    }


def _schema_of(param: dict) -> dict:
    """取参数的 schema（把 `anyOf` 里的**真身**那一支摊开）。

    ⚠️ 可空参数在契约里是 `anyOf: [{...}, {"type": "null"}]`
    ⇒ ⇒ ⇒ 直接读 `schema["maxLength"]` 会**读不到** ⇒ ⇒ ⇒ 必须先摊开。
    """
    schema = param["schema"]
    if "anyOf" in schema:
        branches = [b for b in schema["anyOf"] if b.get("type") != "null"]
        assert len(branches) == 1, f"非预期的 anyOf 形状：{schema}"
        return branches[0]
    return schema


def test_list_endpoint_query_params_are_exactly_the_seven() -> None:
    """活端点的 7 个查询参数**逐字不变**（删死模型不许动契约）。"""
    params = _list_params()
    assert set(params) == {
        "project_id",
        "workspace_id",
        "source_module",
        "sign_status",
        "equipment_status",
        "limit",
        "offset",
    }, (
        f"活端点的查询参数变了：{sorted(params)} ⇒ ⇒ ⇒ "
        "删死模型不该动契约 ⇒ ⇒ ⇒ 若**故意**改 ⇒ ⇒ ⇒ 先滚 "
        "`openapi-baseline.json` 并更新前端类型"
    )


def test_all_query_params_are_optional() -> None:
    """7 个参数**全是可选的** ⇒ ⇒ ⇒ 传不传都能列 ⇒ ⇒ ⇒ 不许有一个变必填。"""
    required = sorted(n for n, p in _list_params().items() if p.get("required"))
    assert not required, f"这些查询参数变成必填了：{required}"


def test_limit_and_offset_keep_their_bounds() -> None:
    """`limit`（1..500）与 `offset`（≥0）的边界 —— 分页面不许漂。"""
    params = _list_params()
    limit = _schema_of(params["limit"])
    offset = _schema_of(params["offset"])
    assert (limit.get("minimum"), limit.get("maximum")) == (1, 500), limit
    assert offset.get("minimum") == 0, offset
