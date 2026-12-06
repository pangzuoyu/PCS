"""**车道守卫** —— 一处真相源。

## 这里有两个守卫

- `require_real_redis()` ⇒ 依赖**真 Redis 语义**的用例
  （判据：`settings.redis_url` 是否已被默认车道改成不可路由端口）
- `pcs_test_only()` ⇒ **真库专属**的用例（迁移验证 · drift 守卫 · G-07 落库）
  （判据：`settings.database_url` 的**库名**是不是 `pcs_test`）

## 为什么有 `pcs_test_only`

真库专属用例过去在**每个文件里各抄一份** `pytest.mark.skipif(...)`（22 处，
条件一字不差、只有 `reason` 不同）⇒ ⇒ 判据分叉风险 + **改一处漏 21 处**。

⇒ ⇒ 收敛到**这里**（一处真相源）⇒ ⇒ 每个文件只留一行
`_ONLY_PCS_TEST = pcs_test_only("...")`。

⚠️ **判据只看库名**（`.../pcs_test`）⇒ ⇒ 主机/端口**无关**
⇒ ⇒ 「5433 上的 pcs_test」与「5432 上的 pcs_test」都算命中
⇒ ⇒ 真库车道的库放哪儿都行（见 `scripts/pytest_pcs_test.sh`）。

⚠️ **判据只读 URL、绝不连接** ⇒ ⇒ 否则**导入期**就连一次真库
⇒ ⇒ 默认车道**又**连了开发库 ⇒ ⇒ 白隔离了。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

import pytest

F = TypeVar("F", bound=Callable[..., object])

#: 真库专属车道的目标库名（守卫只看**库名后缀** ⇒ 主机/端口无关）。
PCS_TEST_DB_NAME = "pcs_test"


def settings_redis_isolated() -> bool:
    """默认车道是否已把 `settings.redis_url` 指向**不可路由**端口。"""
    from app.core.config import get_settings

    url = get_settings().redis_url
    return ":1/0" in url or url.endswith(":1")


def pcs_test_db_active() -> bool:
    """当前连的库**是不是**真库车道的目标库（库名 = `pcs_test`）。

    ⚠️ 判据读的是 `get_settings().database_url`（**生效**的 URL）
    ⇒ ⇒ 不是 `os.environ` ⇒ ⇒ 与「代码实际连到哪儿」一致。

    ⚠️ **只读 URL、绝不连接** ⇒ ⇒ 导入期也不碰库。
    """
    from app.core.config import get_settings

    return get_settings().database_url.rstrip("/").endswith(PCS_TEST_DB_NAME)


def pcs_test_only(reason: str) -> Callable[[F], F]:
    """真库专属用例的统一守卫 —— **skipif 闸门 + 车道 marker 绑在一起**。

    两件事必须同时成立，缺一个就出问题：

    - **skipif**（安全闸）：当前 `DATABASE_URL` 的库名**不是** `pcs_test`
      ⇒ ⇒ 跳过 ⇒ ⇒ 默认车道（库名 = `pcs`）**永远跑不到**真库用例
      ⇒ ⇒ 绝不误伤开发库。
    - **`pcs_test` marker**（可达性）：`scripts/pytest_pcs_test.sh` 靠它
      **选中**这批用例 ⇒ ⇒ 否则它们仍然是「收集得到但永远 skip」的死用例
      （2026-12-06 实测：22 个文件 · 50 个用例 · **在任何车道都没跑过**）。

    ⚠️ **判据在装饰期求值**（导入期）⇒ ⇒ 与旧的 `pytest.mark.skipif(...)`
    写法**时机完全一致** ⇒ ⇒ 语义不变。

    ⚠️ `pcs_test` marker 必须注册在 `pyproject.toml` 的 `markers` 里
    ⇒ ⇒ 否则 pytest 报 `PytestUnknownMarkWarning`。
    """
    not_target = not pcs_test_db_active()

    def _decorate(func: F) -> F:
        guarded = pytest.mark.skipif(not_target, reason=reason)(func)
        return pytest.mark.pcs_test(guarded)

    return _decorate


def require_real_redis() -> None:
    """默认车道 ⇒ 跳过依赖真 Redis 语义的用例（⇒ 迁到 PG 车道）。

    ⚠️ **运行期**调用（不是导入期）⇒ ⇒ 此时 `settings` 已被会话 fixture
    改成不可路由端口 ⇒ ⇒ 判据才准。
    """
    if settings_redis_isolated():
        pytest.skip(
            "依赖真 Redis 语义 ⇒ 默认车道隔离后连不上"
            " ⇒ 迁到 scripts/pytest_pg.sh 车道（TODO-165）"
        )
