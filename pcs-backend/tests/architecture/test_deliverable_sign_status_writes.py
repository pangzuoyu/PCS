"""`deliverables.sign_status` 的**写点**架构棘轮（TODO-248 · TODO-249）。

## 为什么需要

`sign_status` 是**交付物签署状态机**的判据所在（`DRAFT / PENDING / APPROVED /
OBSOLETE`）⇒ ⇒ ⇒ **谁写它、谁在什么时候写**，就是这条状态机的全部。

批 D 把 `sign_step` 的**闸**与**写**都用 D 行锁焊死了（TODO-230）⇒ 但实测发现
**另外两条写路径不取 D 锁**（TODO-248 / TODO-249）：

| 写点 | 写什么 | 批 E 之后 |
|---|---|---|
| `sign_step` | APPROVED / DRAFT | ✅ 持 D 锁 |
| `issue` → `create_version_row` | PENDING | ✅ `issue` 持 D 锁 |
| `cancel_change_notice` | OBSOLETE | ✅ 持 D 锁 + 锁后重判 |

⇒ ⇒ ⇒ 本棘轮把这条**不变量**钉成**结构**：

> **写 `deliverables.sign_status` 的路径，要么持 D 行锁，要么写的是本事务
> 新建的行**（`create_change_notice` 里交付物刚 INSERT ⇒ 未提交 ⇒ 别的会话
> 看不见也改不了）。

## 三条规则

- **R1**：`X.sign_status = DeliverableSignStatus.*` 的**赋值点集合**必须**恰好**是
  已登记的那几个函数 ⇒ ⇒ ⇒ 新增一个写点 ⇒ **立刻红**（必须显式登记 + 显式判断
  它有没有 D 锁）。
- **R2**：`sign_step` / `issue` / `cancel_change_notice` 三个函数**必须**调
  `build_deliverable_for_update_stmt` ⇒ ⇒ ⇒ 有人把锁删了 ⇒ **立刻红**。
- **R3**：`create_version_row` 的调用方**只有** `issue` 与 `create_change_notice`
  ⇒ ⇒ ⇒ 第三个调用方（它写的是**已存在**的行 ⇒ 必须自己持锁）⇒ **立刻红**。

## ⚠️ 守卫必须**被看见红过**

扫描器带**负控**（造违例文件喂给它 ⇒ 断言它**确实**报出来）
⇒ ⇒ ⇒ 扫描器自己的灵敏度是**被测出来的**，不是被假设的。

⚠️ **只扫赋值**（`X.sign_status = ...`）⇒ ⇒ ⇒ 构造器实参
（`Deliverable(sign_status=...)`）**不算** ⇒ ⇒ ⇒ 那只可能是**新建行** ⇒ 无交错。
"""
from __future__ import annotations

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "app"

#: 允许写 `deliverables.sign_status` 的**函数**（`文件#类.方法`）。
#: ⚠️ 加一行必须写理由 —— 这是**显式放行**，不是顺手一提。
#: ⚠️ **TODO-098（纯重构）**：`deliverable_service.py` 拆成
#: `app/services/deliverable/` 下的五个 mixin 模块 ⇒ ⇒ ⇒ **路径变了**
#: ⇒ ⇒ ⇒ **限定名（`类名.方法名`）刻意不变**（各 mixin 的类名仍叫
#: `DeliverableService`）⇒ ⇒ ⇒ 本白名单**只改路径、不改限定名**。
ALLOWED_WRITE_SITES: frozenset[str] = frozenset(
    {
        "services/deliverable/issue.py#DeliverableService.create_version_row",
        "services/deliverable/sign.py#DeliverableService.sign_step",
        "services/change_notice_service.py#ChangeNoticeService.cancel_change_notice",
    }
)

#: **必须持 D 行锁**的函数（写 `sign_status` 或守护它的闸）。
MUST_LOCK: frozenset[str] = frozenset(
    {
        "services/deliverable/issue.py#DeliverableService.issue",
        "services/deliverable/sign.py#DeliverableService.sign_step",
        "services/change_notice_service.py#ChangeNoticeService.cancel_change_notice",
    }
)

#: `create_version_row` 的允许调用方（其余都要自己持 D 锁）。
ALLOWED_CREATE_VERSION_CALLERS: frozenset[str] = frozenset(
    {
        "services/deliverable/issue.py#DeliverableService.issue",
        "services/change_notice_service.py#ChangeNoticeService.create_change_notice",
    }
)

LOCK_BUILDER = "build_deliverable_for_update_stmt"
VERSION_ROW_BUILDER = "create_version_row"
SIGN_STATUS_ENUM = "DeliverableSignStatus"


def _python_files() -> list[Path]:
    return sorted(p for p in APP_ROOT.rglob("*.py"))


def _rel(path: Path) -> str:
    return str(path.relative_to(APP_ROOT))


def _iter_functions(tree: ast.AST) -> list[tuple[str, ast.AST]]:
    """`(限定名, 函数节点)` 列表。

    限定名 = `类名.方法名`（嵌套函数再往后接）⇒ 用来定位「哪个函数干的」。
    """
    out: list[tuple[str, ast.AST]] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                visit(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qual = f"{prefix}{child.name}"
                out.append((qual, child))
                visit(child, f"{qual}.")
            else:
                visit(child, prefix)

    visit(tree, "")
    return out


def _is_sign_status_assign(node: ast.Assign) -> bool:
    """`X.sign_status = DeliverableSignStatus.<成员>` ？"""
    value = node.value
    if not (
        isinstance(value, ast.Attribute)
        and isinstance(value.value, ast.Name)
        and value.value.id == SIGN_STATUS_ENUM
    ):
        return False
    return any(
        isinstance(t, ast.Attribute) and t.attr == "sign_status" for t in node.targets
    )


def _calls_name(fn: ast.AST, name: str) -> bool:
    """函数体内**是否**调用了 `name`（裸名或属性名都算）。"""
    for node in ast.walk(fn):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == name:
            return True
        if isinstance(func, ast.Attribute) and func.attr == name:
            return True
    return False


def write_sites(path: Path) -> set[str]:
    """该文件里写 `sign_status` 的**限定名**集合。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return {
        qual
        for qual, fn in _iter_functions(tree)
        if any(
            isinstance(node, ast.Assign) and _is_sign_status_assign(node)
            for node in ast.walk(fn)
        )
    }


def lock_users(path: Path) -> set[str]:
    """该文件里**调了加锁 builder** 的限定名集合。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return {
        qual for qual, fn in _iter_functions(tree) if _calls_name(fn, LOCK_BUILDER)
    }


def create_version_callers(path: Path) -> set[str]:
    """该文件里**调了 `create_version_row`** 的限定名集合。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return {
        qual
        for qual, fn in _iter_functions(tree)
        if _calls_name(fn, VERSION_ROW_BUILDER)
    }


# ---------------------------------------------------------------------------
# R1 —— 写点集合
# ---------------------------------------------------------------------------


def test_only_known_functions_write_deliverable_sign_status() -> None:
    """写 `sign_status` 的赋值点**必须**是登记过的那几个函数。"""
    found: set[str] = set()
    for path in _python_files():
        for qual in write_sites(path):
            found.add(f"{_rel(path)}#{qual}")

    assert found == set(ALLOWED_WRITE_SITES), (
        "写 `deliverables.sign_status` 的函数集合变了："
        f"多出来 {sorted(found - set(ALLOWED_WRITE_SITES))} · "
        f"少了 {sorted(set(ALLOWED_WRITE_SITES) - found)}"
        "⇒ ⇒ ⇒ 新增写点必须**显式登记**，并**自己持 D 行锁**"
        "（否则并发下会与 `sign_step` 交错）"
    )


def test_the_guard_detects_an_unregistered_write_site(tmp_path: Path) -> None:
    """⚠️ **负控** —— 多一个写点必须被抓到。"""
    offender = tmp_path / "offender.py"
    offender.write_text(
        "from app.core.enums import DeliverableSignStatus\n"
        "\n"
        "\n"
        "class S:\n"
        "    @classmethod\n"
        "    async def oops(cls, db, deliverable):\n"
        "        deliverable.sign_status = DeliverableSignStatus.APPROVED\n",
        encoding="utf-8",
    )

    assert write_sites(offender) == {"S.oops"}, (
        "扫描器没抓到新增的 sign_status 写点 ⇒ 守卫是空壳"
    )


def test_the_guard_does_not_flag_record_sign_status(tmp_path: Path) -> None:
    """⚠️ **别误伤** —— `RecordSignStatus9` 是**记录**的枚举，不是交付物的。"""
    innocent = tmp_path / "innocent.py"
    innocent.write_text(
        "from app.core.enums import RecordSignStatus9\n"
        "\n"
        "\n"
        "def f(record):\n"
        "    record.sign_status = RecordSignStatus9.CHECKED\n",
        encoding="utf-8",
    )

    assert write_sites(innocent) == set()


# ---------------------------------------------------------------------------
# R2 —— 持锁的三个函数
# ---------------------------------------------------------------------------


def test_the_lock_taking_functions_use_the_d_lock_builder() -> None:
    """写 `sign_status`（或守护它的闸）的函数**必须**走 D 行锁 builder。"""
    missing: list[str] = []
    for key in sorted(MUST_LOCK):
        rel, qual = key.split("#", 1)
        path = APP_ROOT / rel
        assert path.exists(), f"登记的函数 {key} 不存在（文件 {rel} 没了？）"
        if qual not in lock_users(path):
            missing.append(key)

    assert not missing, (
        f"这些函数没走 `{LOCK_BUILDER}`：{missing}"
        "⇒ ⇒ ⇒ 写 `sign_status` 与 `sign_step` 之间**没有原子性**"
        "（并发下会交错）"
    )


def test_the_guard_detects_a_function_without_the_lock(tmp_path: Path) -> None:
    """⚠️ **负控** —— 不调 builder 的函数必须**不在** `lock_users` 里。"""
    offender = tmp_path / "offender2.py"
    offender.write_text(
        "def build():\n"
        "    return select(X).where(X.id == 1)\n",
        encoding="utf-8",
    )

    assert lock_users(offender) == set(), "扫描器把没锁的函数算成锁了 ⇒ 守卫是空壳"


# ---------------------------------------------------------------------------
# R3 —— `create_version_row` 的调用方
# ---------------------------------------------------------------------------


def test_create_version_row_has_only_two_callers() -> None:
    """`create_version_row` 写 `sign_status` ⇒ 它的调用方**必须**可证安全。

    - `issue` ⇒ **已持 D 锁**（R2）；
    - `create_change_notice` ⇒ 交付物是**本事务新建**的（未提交 ⇒ 无人能改）。
    ⇒ ⇒ ⇒ 第三个调用方 = 它写的是**已存在**的行 ⇒ **必须**自己持锁 ⇒ 登记。
    """
    found: set[str] = set()
    for path in _python_files():
        for qual in create_version_callers(path):
            found.add(f"{_rel(path)}#{qual}")

    assert found == set(ALLOWED_CREATE_VERSION_CALLERS), (
        "`create_version_row` 的调用方变了："
        f"多出来 {sorted(found - set(ALLOWED_CREATE_VERSION_CALLERS))} · "
        f"少了 {sorted(set(ALLOWED_CREATE_VERSION_CALLERS) - found)}"
        "⇒ ⇒ ⇒ 新调用方要么自己持 D 行锁，要么只写本事务新建的行"
    )


def test_the_guard_detects_an_extra_create_version_caller(tmp_path: Path) -> None:
    """⚠️ **负控** —— 多一个调用方必须被抓到。"""
    offender = tmp_path / "offender3.py"
    offender.write_text(
        "class S:\n"
        "    async def oops(self, db, deliverable):\n"
        "        await S.create_version_row(db, deliverable=deliverable)\n",
        encoding="utf-8",
    )

    assert create_version_callers(offender) == {"S.oops"}, (
        "扫描器没抓到 `create_version_row` 的调用方 ⇒ 守卫是空壳"
    )
