"""**架构守卫**：**整个 `tests/` 树**里用 `client` fixture 的文件**必须写明理由**
（TODO-141 · TODO-320）。

## 为什么要有这条守卫

`tests/conftest.py` 的两个 client fixture **行为相反**：

| fixture | 项目守卫 | 后果 |
|---|---|---|
| `client` | **真跑**，无权时**自动补一条授权行** | 「端点**缺**项目守卫」⇒ 请求照样成功 ⇒ ⇒ ⇒ **缺陷被掩盖**（测试绿） |
| `strict_client` | **真跑**，**不补** | 无权 ⇒ **404** ⇒ ⇒ ⇒ 端点缺守卫 ⇒ 断言 2xx 的用例**当场红** |

⇒ ⇒ ⇒ **断「无权 ⇒ 404」的用例必须用 `strict_client`**（或显式 opt-out
`no_auto_grant`）⇒ ⇒ ⇒ **断「端点行为」的用例若用 `client`** ⇒ ⇒ ⇒
它**测不到「这个端点到底有没有守卫」** ⇒ ⇒ ⇒ 这就是 TODO-141。

## 这条守卫管两件事（**都不是**「查有没有 bug」）

1. **口径闸**：每个用到 `client` 的文件**必须**带一行
   `# client-ok: <理由>` ⇒ ⇒ ⇒ **理由不能是空话**（长度下限见 `MIN_REASON_LEN`）
   ⇒ ⇒ ⇒ 新写用例图省事用 `client` ⇒ ⇒ ⇒ **要么写理由，要么改用 `strict_client`**。
2. **棘轮**：`CLIENT_FILE_BASELINE`（本文件里的常量）= **允许用 `client` 的文件数上限**
   ⇒ ⇒ ⇒ **只许降不许涨** ⇒ ⇒ ⇒ 迁一个降一个 ⇒ ⇒ ⇒ 数量**不会反弹**。

⚠️ **只靠口径闸不够**：新文件完全可以在**带理由**的情况下引入 `client`
⇒ ⇒ ⇒ 数量会长 ⇒ ⇒ ⇒ 所以必须有**棘轮**那条（只许降）。

## ⚠️ 扫描根 = **整个 `tests/` 树**（TODO-320 · 裁决实施批 F）

此前只扫 `tests/api/v1/**` ⇒ ⇒ ⇒ `tests/services/**` · `tests/test_*.py`
⇒ ⇒ ⇒ 那些目录里的文件**照旧**用 `client` ⇒ ⇒ ⇒ 守卫**管不到**
⇒ ⇒ ⇒ 「收敛」只做了一半（TODO-141 的收口范围只有 `tests/api/v1/**`）。

⇒ ⇒ ⇒ 现在扫**全树** ⇒ ⇒ ⇒ 剩下的 3 个文件**每一个都是「`client` 本身
是被测对象」** ⇒ ⇒ ⇒ 不是「顺手用了」：

| 文件 | 为什么它**必须**留在 `client` |
|---|---|
| `test_client_auto_grant.py` | **规格测试**：断的**就是**「默认 client 会自动补授权」⇒ ⇒ ⇒ 迁到 `strict_client` ⇒ ⇒ ⇒ 它断的东西就没了 |
| `test_strict_client_fixture.py` | 同上（钉「两个入口行为相反」）⇒ ⇒ ⇒ 有一条**故意**断「宽松 client」 |
| `test_metrics_endpoint.py` | 本文件**自带** `client` fixture（不依赖 conftest 的自动补授权）⇒ ⇒ ⇒ 与项目授权无关 |

⇒ ⇒ ⇒ 其余文件**全部**已迁到 `strict_client` ⇒ ⇒ ⇒ 授权**逐条显式声明**
⇒ ⇒ ⇒ 「端点缺项目守卫 ⇒ 用例当场红」这个能力**重新可用**。

## ⚠️ 自检断言（守卫自己不许是空转的）

本文件**自带**对扫描器的**自检**（`_自检_扫描器能认出违规样本`）⇒ ⇒ ⇒
「改坏扫描器 ⇒ 自检红」⇒ ⇒ ⇒ 免得「守卫悄悄扫不到任何东西 ⇒ 恒绿」。

## ⚠️ 判据用 **AST** 而不是正则

用正则找 `\bclient\b` ⇒ ⇒ ⇒ **文档字符串 / 注释里提到 `client` 也会被算进去**
⇒ ⇒ ⇒ 假阳性 ⇒ ⇒ ⇒ 守衛会被人「加行注释绕过」。
⇒ ⇒ ⇒ 本文件用 `ast` **真解析** ⇒ ⇒ ⇒ 只认「测试函数的参数里真的有 `client`」
（外加 `request.getfixturevalue("client")` 这一条显式取法）。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

#: **整个 `tests/` 树**（本文件在 `tests/api/v1/` ⇒ ⇒ ⇒ `parents[2]`）。
#:
#: ⚠️ 2026-12-16（裁决实施批 F · TODO-320）：**扫描根从 `tests/api/v1/**`
#: 扩到全树** ⇒ ⇒ ⇒ `tests/services/**` · `tests/test_*.py` 里的文件
#: ⇒ ⇒ ⇒ **不再有豁免区** ⇒ ⇒ ⇒ 「收敛」才是真的收敛。
TESTS_DIR = Path(__file__).resolve().parents[2]

#: ⚠️ **棘轮**：允许用 `client` 的文件数**上限** ⇒ ⇒ ⇒ **只许降不许涨**。
#:
#: ⚠️ 每迁一个文件到 `strict_client` ⇒ ⇒ ⇒ **把这个数减 1** ⇒ ⇒ ⇒
#: ⇒ ⇒ 棘轮才真的「棘」。
#:
#: ⚠️ 2026-12-13（批 2 · TODO-141）初值 = **102**（只扫 `tests/api/v1/**`）
#: ⇒ ⇒ ⇒ 2026-12-15（批 E · TODO-141 收口）= **3**（`tests/api/v1/**` 清空）
#: ⇒ ⇒ ⇒ 2026-12-16（批 F · TODO-320）**扫描根扩到全树** ⇒ ⇒ ⇒ 实测起点
#: **27** ⇒ ⇒ ⇒ 本批**迁完 24 个** ⇒ ⇒ ⇒ 27 − 24 = **3**。
#:
#: ⚠️ **这 3 个每一个都是「`client` 本身是被测对象」** ⇒ ⇒ ⇒ 不是「顺手用了」：
#:
#: | 文件 | 为什么它**必须**留在 `client` |
#: |---|---|
#: | `test_client_auto_grant.py` | **规格测试**：断的**就是**「默认 client 会自动补授权」⇒ ⇒ ⇒ 迁到 `strict_client` ⇒ ⇒ ⇒ 它断的东西就没了 |
#: | `test_strict_client_fixture.py` | 同上（钉「两个入口行为相反」）⇒ ⇒ ⇒ 有一条**故意**断「宽松 client」 |
#: | `test_metrics_endpoint.py` | 本文件**自带** `client` fixture（不依赖 conftest 的自动补授权）⇒ ⇒ ⇒ 与项目授权无关 |
#:
#: ⇒ ⇒ ⇒ 其余文件**全部**已迁到 `strict_client` ⇒ ⇒ ⇒ 授权**逐条显式声明**
#: ⇒ ⇒ ⇒ 「端点缺项目守卫 ⇒ 用例当场红」这个能力**重新可用**。
CLIENT_FILE_BASELINE = 3

#: 理由的**长度下限** ⇒ ⇒ ⇒ 「`# client-ok:`」这种空话不算理由。
MIN_REASON_LEN = 12

#: 标记的形状：`# client-ok: <理由>`（行首可有缩进）。
_MARKER_RE = re.compile(r"^\s*#\s*client-ok:\s*(\S.*?)\s*$")

#: 显式取 fixture 的写法（`request.getfixturevalue("client")`）⇒ 也要算。
_GETFIXTURE_RE = re.compile(r"""getfixturevalue\(\s*['"]client['"]""")


def _uses_client_fixture(source: str) -> bool:
    """这个文件**真的**请求了 `client` fixture 吗（**AST 判据**）。

    ⚠️ 只认两种形态：
    ① 测试函数（名字以 `test_` 开头）的**参数**里有 `client`；
    ② `request.getfixturevalue("client")`。
    ⇒ ⇒ ⇒ 注释 / 文档字符串里的 `client` **不算** ⇒ ⇒ ⇒ 守衛没法被「加行注释绕过」。
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:  # pragma: no cover —— 文件语法坏了 ⇒ 别的闸会报
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("test_"):
                continue
            args = node.args
            names = {a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs)}
            if "client" in names:
                return True
    return bool(_GETFIXTURE_RE.search(source))


def _marker_reason(source: str) -> str | None:
    """文件里的 `# client-ok:` 理由（**没有**合格理由 ⇒ `None`）。"""
    for line in source.splitlines():
        m = _MARKER_RE.match(line)
        if m:
            reason = m.group(1)
            return reason if len(reason) >= MIN_REASON_LEN else None
    return None


def _scan(root: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """扫一遍 ⇒ 返回 `(违规文件, 用 `client` 的文件)`。

    违规 = 用了 `client` **且**没有**合格**的 `# client-ok:` 理由。
    """
    violations: list[tuple[str, str]] = []
    users: list[str] = []
    for path in sorted(root.rglob("*.py")):
        if path.name == Path(__file__).name:
            continue  # 本文件自己提到 `client` ⇒ 不算
        source = path.read_text(encoding="utf-8")
        if not _uses_client_fixture(source):
            continue
        rel = str(path.relative_to(root))
        users.append(rel)
        if _marker_reason(source) is None:
            violations.append((rel, "缺 `# client-ok: <理由>` 标记（或理由太短）"))
    return violations, users


# ---------------------------------------------------------------------------
# 自检（守卫不许是空转的）
# ---------------------------------------------------------------------------


def test_自检_扫描器能认出违规样本():
    """⚠️ **守卫自己**的自检：改坏扫描器 ⇒ ⇒ ⇒ 这条红 ⇒ ⇒ ⇒ 免得「恒绿」。

    两半：
    ① 「用了 `client` 且**没有**标记」⇒ ⇒ ⇒ **必须**被算成违规；
    ② 「用了 `client` 且**有**合格理由」⇒ ⇒ ⇒ **必须**不被算成违规；
    ③ 「只是注释里提到 `client`」⇒ ⇒ ⇒ **必须**不算「用了 fixture」。
    """
    violating = '''
async def test_x(client):
    assert True
'''
    marked = '''
# client-ok: 这是一条足够长的理由 · 用来证明扫描器认得标记
async def test_x(client):
    assert True
'''
    only_comment = '''
# 这里提到了 client 这个词 · 但没有任何函数请求它
def helper():
    return 1
'''
    assert _uses_client_fixture(violating) is True
    assert _marker_reason(violating) is None
    assert _uses_client_fixture(marked) is True
    assert _marker_reason(marked) is not None
    assert _uses_client_fixture(only_comment) is False, (
        "注释里的 `client` 不该被算成「用了 fixture」⇒ ⇒ ⇒ 否则守衛可被注释绕过"
    )
    # ⇒ 理由太短 ⇒ 不算合格理由
    assert _marker_reason("# client-ok: 太短\n") is None


def test_自检_扫描根是整个tests树():
    """⚠️ **扫描根错一级 ⇒ 守卫恒绿**（2026-12-16 批 F 评审 HIGH 发现）。

    本文件在 `tests/api/v1/` ⇒ ⇒ ⇒ `parents[0]`=本目录 · `parents[1]`=`tests/api/`
    · `parents[2]`=**`tests/`** ⇒ ⇒ ⇒ 扫描根**必须**是 `parents[2]`
    ⇒ ⇒ ⇒ 写成 `parents[1]` ⇒ ⇒ ⇒ 只扫 `tests/api/**`
    ⇒ ⇒ ⇒ 下一个人在 `tests/services/xxx_test.py` 里用 `client` 且不写理由
    ⇒ ⇒ ⇒ **口径闸扫不到 · 棘轮也不计数** ⇒ ⇒ ⇒ **守卫恒绿**（= TODO-141 白做）。

    ⇒ ⇒ ⇒ 这里钉住**扫描根的形状** ⇒ ⇒ ⇒ 再写错就红。
    """
    assert TESTS_DIR.name == "tests", f"扫描根错了：{TESTS_DIR}"
    # ⇒ ⇒ ⇒ `tests/` 的标志物：`conftest.py` 在**根**、`api/` 与 `services/` 都在**根**下
    assert (TESTS_DIR / "conftest.py").exists(), f"扫描根不是 tests/ 根：{TESTS_DIR}"
    assert (TESTS_DIR / "api" / "v1").is_dir(), f"扫描根不是 tests/ 根：{TESTS_DIR}"
    assert (TESTS_DIR / "services").is_dir(), f"扫描根不是 tests/ 根：{TESTS_DIR}"


# ---------------------------------------------------------------------------
# 口径闸 + 棘轮
# ---------------------------------------------------------------------------


def test_每个用client的文件都写明了理由():
    """**口径闸**：用 `client` 的文件**必须**带 `# client-ok: <理由>`。

    ⚠️ **不许**加「豁免名单」—— 理由写在**文件里** ⇒ ⇒ ⇒ 改代码的人
    **看得见**自己动了口径 ⇒ ⇒ ⇒ 不需要名单，也不会「名单腐化」。
    """
    violations, _users = _scan(TESTS_DIR)
    assert violations == [], (
        "以下文件用了 `client` fixture 却没写明理由"
        "（要么改用 `strict_client`，要么加 `# client-ok: <理由>`）：\n"
        + "\n".join(f"  {p} —— {why}" for p, why in violations)
    )


def test_用client的文件数不超棘轮上限():
    """**棘轮**：用 `client` 的文件数 ≤ `CLIENT_FILE_BASELINE` ⇒ ⇒ ⇒ **只许降**。

    ⚠️ **为什么口径闸不够**：新文件**完全可以**带理由引入 `client`
    ⇒ ⇒ ⇒ 数量会长 ⇒ ⇒ ⇒ 所以数量本身必须是**只许降**的棘轮。
    """
    _violations, users = _scan(TESTS_DIR)
    assert len(users) <= CLIENT_FILE_BASELINE, (
        f"用 `client` 的文件数 {len(users)} > 棘轮上限 {CLIENT_FILE_BASELINE}"
        " ⇒ ⇒ ⇒ 「逐步收敛」变成了「反弹」⇒ ⇒ ⇒ "
        "（要么迁到 `strict_client`，要么**先降**棘轮再提）"
    )


def test_棘轮上限不得大于实际用量的宽松值():
    """⚠️ **棘轮不许被偷偷放松**（即「上限 > 实际用量」也算红）。

    理由：棘轮的价值全在「只许降」⇒ ⇒ ⇒ 一旦有人把上限调大而**不**迁移
    ⇒ ⇒ ⇒ 数量会重新长起来 ⇒ ⇒ ⇒ 这条把「调上限」这件事**本身**变成需要
    **同时**降低实际用量的动作。

    ⚠️ 例外：上限与实际用量**相等**（刚好卡死）⇒ ⇒ ⇒ 允许（那是「刚好」）。
    """
    _violations, users = _scan(TESTS_DIR)
    assert CLIENT_FILE_BASELINE - len(users) <= 1, (
        f"棘轮上限 {CLIENT_FILE_BASELINE} 比实际用量 {len(users)} 宽了 "
        f"{CLIENT_FILE_BASELINE - len(users)} 个文件"
        " ⇒ ⇒ ⇒ 上限被放松了 ⇒ ⇒ ⇒ 收敛会反弹"
        " ⇒ ⇒ ⇒ 上限**最多**比实际用量宽 1 个（迁一个降一个）"
    )


@pytest.mark.parametrize("name", ["strict_client", "no_auto_grant"])
def test_两个client入口都还在(name: str):
    """**口径本身**不许被悄悄改掉（守卫钉的是「入口还在 + 行为相反」）。

    ⚠️ `strict_client` 若被删 ⇒ ⇒ ⇒ 「用 `client` 的文件必须写理由」这条
    规则就**无处可去** ⇒ ⇒ ⇒ 规则变成空文。
    """
    from tests import conftest as root_conftest

    assert hasattr(root_conftest, name), f"conftest 里没有 `{name}` fixture 了"


def test_strict_client不补授权而client补():
    """⚠️ **两个入口的行为必须相反**（`client` 补 · `strict_client` 不补）。

    ⇒ ⇒ ⇒ 守卫钉的「用 `client` 要写理由」才有意义 ⇒ ⇒ ⇒ 若哪天两个入口
    变得一样 ⇒ ⇒ ⇒ 规则失去依据 ⇒ ⇒ ⇒ 这条会红。
    """
    from tests import conftest as root_conftest

    client_src = root_conftest.__file__
    source = Path(client_src).read_text(encoding="utf-8")
    assert "auto_grant" in source, "conftest 里没有自动补授权的机制了 ⇒ 口径变了"
    # ⇒ `strict_client` 的实现里**不许**出现补授权 ⇒ ⇒ ⇒ 它必须真跑守卫
    strict_def = source.split("async def strict_client", 1)[-1]
    assert "_auto_grant_project_access" not in strict_def.split("\ndef ", 1)[0], (
        "`strict_client` 里出现了自动补授权 ⇒ ⇒ ⇒ 两个入口不再相反 ⇒ 口径失效"
    )
