"""pgvector 的 `vector` 列类型（**自实现** · `TODO-147`）。

## 为什么自己实现（不装 `pgvector` 包）

`pgvector` 的 Python 包会给 `vector` 列加上**带维度**的类型（`Vector(1536)`）
⇒ ⇒ ⇒ **维度一旦定死就写进 DDL** ⇒ ⇒ ⇒ 而本批的裁决是
「**只落机制 · 维度后定**」⇒ ⇒ ⇒ 维度**不许**进 DDL
⇒ ⇒ ⇒ 本模块**不锁维度**（列类型就是 `vector`，没有 typmod）。

⇒ ⇒ ⇒ 另一个理由：`pgvector` 包会**动 `uv.lock`** ⇒ ⇒ ⇒ 本批的镜像重建
（Task 7）要「依赖运行时现装」⇒ ⇒ ⇒ 少一个外部依赖少一份风险。

## 类型在 DDL 里长什么样

`get_col_spec()` 返回 `"VECTOR"` ⇒ ⇒ ⇒ 建表 / 改列都是 `vector`
⇒ ⇒ ⇒ **无 typmod** ⇒ ⇒ ⇒ PG 侧任意维度都能存
⇒ ⇒ ⇒ 将来定维度时，只要**数据本身是那个维度**就能直接加 typmod（`ALTER … TYPE vector(1536)`）。

## ⚠️ **扩展由迁移尝试建，失败响亮报错**

`CREATE EXTENSION vector` 要 **superuser** ⇒ ⇒ ⇒ 应用账号（`pcs`）通常**建不了**
⇒ ⇒ ⇒ 本模块**不建扩展**；迁移 `p10_028` 会按库执行
`CREATE EXTENSION IF NOT EXISTS vector`（已装 ⇒ 幂等空操作）⇒ ⇒ ⇒
未装且权限不足时**不静默跳过**，而是抛 `RuntimeError` 指去
`docs/adr/signatures/dba-pgvector-install-request.md` 的 DBA 清单
⇒ ⇒ ⇒ 且按 `pg_extension.extnamespace` 解析扩展所在 schema（不硬编码 `public`）。
⇒ ⇒ ⇒ 前置清单见 `docs/deploy-prerequisites.md`。

## Python 侧的取值形状

`list[float]`（Python）⇄ PG 的 `vector` 列 ⇒ ⇒ ⇒ 本模块提供
`bind_processor` / `result_processor` 做双向转换
⇒ ⇒ ⇒ 业务代码**不需要**知道 PG 的字面量格式。

⚠️ **写入端必须发「浮点数组」而不是「字符串」**（实测 · psycopg 3.3.4）：
`psycopg.types.string.StrDumper.oid == 25`（`text`）⇒ ⇒ ⇒ 传 `str`
⇒ ⇒ ⇒ PG 收的是 **`text`** ⇒ ⇒ ⇒ 而 pgvector **没有** `text → vector` 的 cast
⇒ ⇒ ⇒ 实测报错：`column "embedding_vector" is of type vector but expression is of type text`。
⇒ ⇒ ⇒ 但 pgvector **有** `double precision[] → vector` 的**赋值** cast（`castcontext='a'`）
⇒ ⇒ ⇒ 所以本模块的 `bind_processor` **返回 `list[float]`**（psycopg 会适配成
`float8[]`）⇒ ⇒ ⇒ 由 PG 的赋值 cast 转成 `vector` ✓
⇒ ⇒ ⇒ ⚠️ 代价：赋值 cast 只在**赋值上下文**成立（INSERT / UPDATE）
⇒ ⇒ ⇒ ⇒ **不能**写成 `WHERE embedding_vector = $1`（那是表达式上下文
⇒ ⇒ ⇒ ⇒ ⇒ 没有 `vector = float8[]` 运算符 ⇒ ⇒ ⇒ 会报错）
⇒ ⇒ ⇒ ⇒ ⇒ 将来检索侧要用 `embedding_vector <-> $1` 之类 ⇒ ⇒ ⇒ 需另设计绑定方式
⇒ ⇒ ⇒ ⇒ ⇒（本批**不落检索**：机制只到「能存能取」）。
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.types import UserDefinedType


class Vector(UserDefinedType):
    """PG 的 `vector` 类型（**不限维度**）。

    ⚠️ **没有 typmod** ⇒ ⇒ ⇒ 维度**不在 DDL 里** ⇒ ⇒ ⇒ 「维度后定」成立 ✓。
    """

    #: ⚠️ **必须显式声明** —— 自定义类型默认 `cache_ok = None`
    #: ⇒ ⇒ ⇒ 每次编译语句都会打 `SAWarning: UserDefinedType ... will not produce
    #: a cache key` ⇒ ⇒ ⇒ 日志被刷 ⇒ ⇒ ⇒ 显式 `True`（本类型**无实例状态** ⇒ 安全）。
    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        """DDL 片段 = `VECTOR`（**不带维度**）。"""
        return "VECTOR"

    def bind_processor(self, dialect: Any) -> Any:
        """`list[float]` → **浮点数组**（psycopg 适配成 `float8[]` ⇒ PG 赋值 cast → `vector`）。"""

        def process(value: Any) -> list[float] | None:
            if value is None:
                return None
            if isinstance(value, str):
                # 容忍调用方直接给 PG 字面量（`'[1,2,3]'`）⇒ 解析成浮点数组。
                raw = value.strip().strip("[]")
                if not raw:
                    return []
                return [float(part) for part in raw.split(",")]
            return [float(v) for v in value]

        return process

    def result_processor(self, dialect: Any, coltype: Any) -> Any:
        """PG 取回的 `vector`（psycopg 未知 OID ⇒ **字符串**）→ `list[float]`。"""

        def process(value: Any) -> list[float] | None:
            if value is None:
                return None
            if isinstance(value, (list, tuple)):
                return [float(v) for v in value]
            text = str(value).strip()
            if not text or text == "[]":
                return []
            return [float(part) for part in text.strip("[]").split(",")]

        return process


__all__ = ["Vector"]
