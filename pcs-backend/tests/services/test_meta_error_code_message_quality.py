"""词表的 **message 质量**（评审 MINOR · M-3 / M-4）。

## M-3 · f-string 的 detail 不被认 ⇒ 文案是**空串**

`raise HTTPException(status_code=422, detail=f"请求体不合法: {exc.detail}")`
⇒ 此前扫描器只认**字面量** ⇒ ⇒ ⇒ `HTTP_422` 的 message = **""**
⇒ ⇒ ⇒ 前端按词表分流时拿到**空文案** ⇒ ⇒ ⇒ 与 `PcsError` 分支**质量不一致**。

⇒ 规则：两个分支**共用** `_msg_text`（字面量 + f-string 都认）。

## M-4 · 同码多处的文案选择必须是**确定性**的

此前「同码最长」⇒ ⇒ ⇒ 长度相同时取「**先扫到的**」
⇒ ⇒ ⇒ 依赖 `glob` 的文件系统顺序 ⇒ ⇒ ⇒ 同一份代码在不同机器上
可能给出**不同文案** ⇒ ⇒ ⇒ 词表不是确定的。

⇒ 规则：非空优先 → **众数** → 同频取**字典序最小** ⇒ ⇒ ⇒ 与扫描顺序**无关**。
"""
from __future__ import annotations

import pytest

from app.services import meta_service
from app.services.meta_service import get_error_codes


def _pick_message(messages: list[str]) -> str:
    """取实现里的确定性选择函数（**故意不在 import 时绑定** ⇒ 缺实现时是**失败**不是**收集错误**）。"""
    fn = getattr(meta_service, "_pick_message", None)
    assert fn is not None, "meta_service 还没有 `_pick_message` ⇒ 同码多处的文案选择仍不确定"
    return fn(messages)


def _codes() -> dict[str, dict]:
    return {c["code"]: c for c in get_error_codes()}


# ---------------------------------------------------------------------------
# M-3
# ---------------------------------------------------------------------------


def test_http_422_message_is_not_empty() -> None:
    """⚠️ `HTTP_422` 的文案**不许是空串**（f-string 的 detail 也算）。

    ⇒ 词表里应当是 **f-string 的常量段 + `...` 占位**（插值段运行时才有值）。
    """
    message = _codes()["HTTP_422"]["message"]
    assert message, "HTTP_422 的 message 是空串 ⇒ 前端拿到空文案"
    assert "..." in message, f"HTTP_422 的文案 = {message!r} ⇒ f-string 没被读出来"


def test_f_string_detail_is_read() -> None:
    """⚠️ f-string 的 detail ⇒ 常量段照抄 + 插值段占位 `...`。"""
    fn = getattr(meta_service, "_msg_text", None)
    assert fn is not None, "meta_service 还没有 `_msg_text` ⇒ f-string 的 detail 读不出来"
    node = _fstring_node('请求体不合法: {exc.detail}')
    assert fn(node) == "请求体不合法: ..."


def _fstring_node(template: str):
    """造一个 f-string 的 AST 节点（字面量段 + 一个插值）。"""
    import ast

    tree = ast.parse(f'f"{template}"')
    return tree.body[0].value  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# M-4
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        ([], ""),
        (["", ""], ""),
        (["", "x"], "x"),
        (["a", "a", "b"], "a"),
        (["b", "a"], "a"),
        (["b", "a", "c"], "a"),
        # ⚠️ **最长优先于众数**（评审 Important ③）：一条长的代表性文案
        #   不该被「重复了两次的短文案」挤掉。
        (["空文件", "空文件", "v1 和 v2 不能相同"], "v1 和 v2 不能相同"),
        (["xx", "xx", "y"], "xx"),
    ],
)
def test_pick_message_is_deterministic(messages: list[str], expected: str) -> None:
    """规则：非空优先 → **最长** → 最长组里的众数 → 同频取字典序最小 ⇒ ⇒ ⇒ **与顺序无关**。"""
    assert _pick_message(messages) == expected
    assert _pick_message(list(reversed(messages))) == expected


def test_generic_codes_keep_their_representative_text() -> None:
    """⚠️ 通用码（`HTTP_400` / `HTTP_404` / `HTTP_409`）的文案**不许**退化成
    「某个窄场景的短句」⇒ ⇒ ⇒ 评审实测过：众数规则把 `HTTP_400` 选成了
    「空文件」（重复两次的 3 字串）⇒ ⇒ ⇒ 通用码的文案是**最长的那条**。
    """
    assert _codes()["HTTP_400"]["message"] == "v1 和 v2 不能相同"


def test_the_vocabulary_message_of_a_multi_site_code_is_stable() -> None:
    """⚠️ 同码多处的码（`HTTP_403` 有三处）⇒ 文案必须是**确定**的那一条。

    三处文案（`audit.py` / `workspaces.py` × 2）互不相同 ⇒ 各一条、频次相同
    ⇒ ⇒ ⇒ 规则落到「字典序最小」⇒ ⇒ ⇒
    `listing other users' workspaces requires SYSTEM_ADMIN`。
    """
    assert (
        _codes()["HTTP_403"]["message"]
        == "listing other users' workspaces requires SYSTEM_ADMIN"
    )


def test_codes_without_any_message_are_the_ones_that_really_have_none() -> None:
    """⚠️ 词表里**空文案**的码 ⇒ 必须是「**源码里本来就没有 message**」的那些。

    ⇒ ⇒ ⇒ 「源码有文案（哪怕是 f-string）但词表空」才是缺陷
    ⇒ ⇒ ⇒ 这条断言守住：**修好之后**空文案集合**不再扩大**。
    """
    empties = {code for code, entry in _codes().items() if not entry["message"]}
    # ⚠️ 这些码的 `raise` 处**确实没有 message**（运行时由 `PcsError` 给默认文案）
    expected_empty = {
        "EQUIPMENT_CODE_FORMAT_INVALID",
        "EQUIPMENT_CODE_TEMPLATE_BAD_TRANSITION",
        "EXPIRED_REFRESH",
        "EXPIRED_TOKEN",
        "HTTP_410",
        "INVALID_CREDENTIALS",
        "INVALID_TOKEN",
        "LDAP_BIND_FAILED",
        "LDAP_SEARCH_FAILED",
        "PIPE_CODE_TEMPLATE_BAD_TRANSITION",
        "RECORD_MODULE_UNSUPPORTED",
        "REPORT_STYLE_PERMISSION",
        "STREAM_SYMBOL_BAD_TRANSITION",
        "VERSION_CODE_INVALID",
        "VERSION_CODE_NOT_IN_SEQUENCE",
    }
    assert empties == expected_empty, (
        f"空文案集合变了：多出 {sorted(empties - expected_empty)} · "
        f"少了 {sorted(expected_empty - empties)}"
    )
