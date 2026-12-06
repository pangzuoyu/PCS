---
module: pcs-backend 真库车道（tests/lane_guards.py · scripts/pytest_pcs_test.sh）
date: 2026-12-06
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "22 个文件 / 50 个用例带 `_ONLY_PCS_TEST` 守卫 ⇒ ⇒ **在任何车道都没跑过**（默认车道库名 `pcs` ⇒ 永远 skip；PG / E2E 车道库名 `pcs_pgtest` ⇒ 也永远 skip）"
  - "守卫条件在 **22 个文件里各抄一份**（一字不差、只有 `reason` 不同）⇒ ⇒ 改一处漏 21 处"
  - "第 **3 份**判据藏在 `tests/services/equip_list/test_sync_service.py`（读 `os.environ`）⇒ ⇒ 两处判据**不等价**"
  - "默认车道另有 **23 个用例**裸调 `get_async_session_factory()` ⇒ ⇒ **每次跑漏 2 行 `config_assets` 进开发库 `pcs`**"
root_cause: guard_condition_had_no_lane_to_live_in
resolution_type: test_and_source_fix
framework_version: pytest 8.x / SQLAlchemy 2.x async / PostgreSQL 18
related_components:
  - testing_framework
  - database
tags:
  - never-run-test
  - guard-single-source
  - lane-isolation
  - false-green
  - dev-db-pollution
---

# 守卫**没有车道可住** ⇒ 它守护的用例永远不跑 —— 判据必须与「可达性」绑在一起

## 1. 现象：50 个用例在**任何**车道都没跑过

`tests/` 下 22 个文件带同一个守卫：

```python
_ONLY_PCS_TEST = pytest.mark.skipif(
    not get_settings().database_url.rstrip("/").endswith("pcs_test"),
    reason="…",
)
```

守卫的判据是「**当前连的库名**是不是 `pcs_test`」。
而仓里有三条车道，库名分别是：

| 车道 | 入口 | 库名 | 这 50 个用例 |
|---|---|---|---|
| 默认 | `uv run pytest` | `pcs`（开发库） | **skip**（库名不匹配） |
| PG | `bash scripts/pytest_pg.sh` | `pcs_pgtest` | **skip**（库名不匹配） |
| E2E | `bash scripts/pytest_e2e.sh` | `pcs_pgtest` | **skip**（库名不匹配） |

⇒ ⇒ **没有一条车道的库名叫 `pcs_test`** ⇒ ⇒ 这 50 个用例
**收集得到、永远跳过** ⇒ ⇒ 它们守护的是「迁移验证 / drift / G-07 落库」
—— 也就是说，**这些断言从来没被真正执行过一次**。

⚠️ **更隐蔽的一半**：守卫**只**是 `skipif` ⇒ ⇒ pytest **没有任何办法选中它们**
⇒ ⇒ 即使有人手工把 `DATABASE_URL` 指到 `pcs_test`，也**跑不起来**
（默认车道没有 `-m` 过滤，但它们仍会 skip）。

## 2. 根因：**守卫只有「拦」，没有「放」**

`skipif` 是**安全闸**（防误伤开发库），**不是**可达性机制。
守卫要同时满足两件事，缺一不可：

1. **安全闸**（`skipif`）：库名不匹配 ⇒ ⇒ 跳过 ⇒ ⇒ 绝不误伤开发库；
2. **可达性**（`marker` + 一条真跑得起来的车道）：车道的库名**必须命中**判据
   ⇒ ⇒ 用例被**选中**并**真的执行**。

只有第 1 条 ⇒ ⇒ 一道**永远关着的门** ⇒ ⇒ 门后面的测试是**死代码**。

## 3. 做法：让**库名**去迁就守卫，而不是让守卫去迁就车道

守卫的判据只看**库名后缀**（`.../pcs_test`）⇒ ⇒ **主机/端口无关**
⇒ ⇒ 只要有一条车道的库**叫 `pcs_test`**，22 个文件**一个字都不用改**就能激活。

⇒ ⇒ 在 PG 车道的实例（`:5433`）上建一个**名为 `pcs_test`** 的库
⇒ ⇒ 新增 `pcs_test` marker（让车道能**选中**这批用例）
⇒ ⇒ 唯一入口 `scripts/pytest_pcs_test.sh`：

```bash
export PG_PYTEST_MARK=pcs_test     # ① 用例靠这个 marker 被选中
export PG_DB_NAME=pcs_test          # ② 库名命中守卫判据
uv run python scripts/ensure_lane_db.py   # ③ 幂等自检：建库 + 对齐 head
exec bash scripts/pytest_pg.sh      # ④ 复用 PG 车道的三道 fail-closed 闸门
```

`pytest_pg.sh` 本来就**已经参数化**（`PG_PYTEST_MARK` / `PG_DB_NAME` / `PG_PORT`）
⇒ ⇒ 新车道只是**一层薄包装** ⇒ ⇒ 车道互斥锁、三道闸门、`PCS_TEST_LANE=1`
**全部白拿**。

⚠️ **闸门③「不许有 skip」是关键** —— 它保证「选中 ⇒ 真跑」。
实测：连跑 3 次都是 **99 passed / 0 skipped / 0 failed**（完全一致 ⇒ 与数据无关）。

## 4. 顺带堵掉的另一半：**默认车道写开发库**

守卫只覆盖了「已经打算被跳过」的用例；**另有 23 个用例**根本没写守卫，
裸调 `get_async_session_factory()` ⇒ ⇒ 每次跑默认车道都往开发库 `pcs`
写 **2 行 `config_assets`**。

⇒ ⇒ 补守卫（`_ONLY_PCS_TEST`）+ 加 **AST 棘轮**
（`tests/architecture/test_no_unguarded_real_db.py`）：凡是「会碰到真 factory」
的测试函数（直接或经 helper / fixture / 跨模块 import）**必须**带守卫 ⇒ ⇒
**删掉守卫就红** ⇒ ⇒ 「铁律由结构保证，不靠人记住」。

⚠️ **实测**（2026-12-06）：跑完整条默认车道（12 分钟）前后
`config_assets` **1276 → 1276**、`max(created_at)` **一字不变**
⇒ ⇒ **零写入**；而在修复前，每次跑都漏 2 行。

## 5. 判据必须**一处真相源**（否则改一处漏一处）

守卫条件被抄在 22 个文件里，后来又冒出**第 3 份**（读 `os.environ`，
而其余 22 份读 `get_settings()`）⇒ ⇒ 两份判据**不等价**
⇒ ⇒ 「改一处忘了另一处」是**必然**的。

⇒ ⇒ 收敛到 `tests/lane_guards.py`：

```python
def pcs_test_db_active() -> bool:
    """当前连的库是不是真库车道的目标库（库名 = `pcs_test`）。"""
    from app.core.config import get_settings
    return get_settings().database_url.rstrip("/").endswith(PCS_TEST_DB_NAME)

def pcs_test_only(reason: str) -> Callable[[F], F]:
    """真库专属用例的统一守卫 —— skipif 闸门 + 车道 marker 绑在一起。"""
    not_target = not pcs_test_db_active()
    def _decorate(func: F) -> F:
        guarded = pytest.mark.skipif(not_target, reason=reason)(func)
        return pytest.mark.pcs_test(guarded)      # ← 可达性跟着一起走
    return _decorate
```

⇒ ⇒ **守卫 = 闸门 + marker**（两件事绑死，拆不开）
⇒ ⇒ 文件侧只留一行 `_ONLY_PCS_TEST = pcs_test_only("…")`。

⚠️ **判据在装饰期求值**（导入期）⇒ ⇒ 与旧写法**时机完全一致** ⇒ ⇒ 语义不变。

⚠️ **判据只读 URL、绝不连接** ⇒ ⇒ 否则**导入期就连一次真库**
⇒ ⇒ 默认车道**又**连了开发库 ⇒ ⇒ 白隔离了。

## 6. 棘轮（防止形状复发）

三条 AST 规则（`tests/architecture/test_no_unguarded_real_db.py`）：

1. **守卫缺失**：会碰到真 factory 的测试函数**必须**带 `_ONLY_PCS_TEST`
   / `pcs_test_only` / `pytest.mark.e2e`；
2. **守卫手抄**：`_ONLY_PCS_TEST` **只能**来自 `pcs_test_only(...)`；
3. **判据手抄**：凡是用 `pcs_test` 做判据的 `skipif`，**必须**引用
   `pcs_test_db_active` / `pcs_test_only`。

三条规则**各做过变异验证**（改坏 ⇒ 必须红）：
去掉守卫 ⇒ 红 · 手抄守卫 ⇒ 红 · 手抄判据 ⇒ 红。

## 7. 剩余债（实测就 1 个）

`tests/services/equip_list/test_sync_service.py::test_sync_from_source_concurrent_same_tag_serializes`
—— 并发 advisory lock 用例 ⇒ 它的 `db_engine`/`db_session` 是 **SQLite**
⇒ ⇒ 结构上跑不了（SQLite 无 `pg_advisory_xact_lock`）
⇒ ⇒ 需要**车道专用的真 PG session 对**（两个真连接）
⇒ ⇒ 判据已统一，缺的是「给它一个真 PG 的 session 对」。

## 8. 可复用的结论

- **守卫必须自带可达性** —— `skipif` 只保证「不误伤」，**不保证「会跑」**。
  ⇒ ⇒ 守卫与 marker **绑在一起**（`pcs_test_only` 一个函数干两件事）。
- **判据只看库名** ⇒ ⇒ 主机/端口无关 ⇒ ⇒ **改库名就能激活一批用例**，
  比「改 22 个文件」便宜两个数量级。
- **「收集得到」≠「跑过」** ⇒ ⇒ 判定「这个用例到底跑没跑过」**不能看收集数**
  ⇒ ⇒ 要看**车道的 passed 数**（`pytest_pcs_test.sh` 的闸门③已经保证）。
- **门后面的代码可能是死代码** ⇒ ⇒ 定期用「某条车道的 passed 数」反查，
  别用「收集数」。
