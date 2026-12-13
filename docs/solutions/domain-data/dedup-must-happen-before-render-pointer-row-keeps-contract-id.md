---
module: pcs-backend 报表生成（去重 · 登记 · 端点解析）
date: 2026-12-14
problem_type: domain_data_integrity
component: report
severity: high
symptoms:
  - "同内容**重复生成** ⇒ 端点 202 里回的 `report_file_id` **永久 404**（轮询不到终态）⇒ ⇒ ⇒ 契约「`report_file_id` 是**轮询的必需品**」被违反"
  - "同内容重复生成 ⇒ **已交付的那份文件被原地覆盖**（含文件里的二维码签名）⇒ ⇒ ⇒ 现场核验到的不是自己手里那份"
  - "端点拿到的「哈希」是 `\"dup:...\"` / `\"pending:...\"` ⇒ ⇒ ⇒ **既不是哈希也不是空**"
root_cause: dedup_happened_after_render_and_duplicate_rows_were_deleted
resolution_type: code_change_plus_migration
framework_version: FastAPI + SQLAlchemy 2.x + Alembic（PostgreSQL 18）
related_components:
  - report
  - worker
  - migration
---

# 1. 症状：两个形状，**同一个根因的两半**

同内容重复生成（用户**再点一次**即可触发，不需要任何异常状态）时：

① **端点建的行被删了** ⇒ 202 里回的那个 id 从此不存在 ⇒ 轮询 `/status` 永久 404；
② **已交付的文件被覆盖** ⇒ 文件按**内容指纹**寻址 ⇒ 同内容 ⇒ 同路径 ⇒ 写回即覆盖。

⚠️ 两条都**很难被看见**：

- ① 既有断言是「**最后只剩一行**、它是 SUCCEEDED」⇒ ⇒ ⇒ **哪一行它不管**
  ⇒ ⇒ ⇒ 「占位行被删、成品行换了 id」**照样绿**（**空洞绿灯**）；
- ② 单测里**没有**一条断言「磁盘字节未变」⇒ ⇒ ⇒ 覆盖**照样绿**。

# 2. 根因：去重发生在**渲染之后**，且重复行**被删**

- `store_rendered` 原本是「**先渲染** ⇒ 再算 `content_hash` ⇒ 再 upsert」
  ⇒ ⇒ ⇒ 去重判断**晚了** ⇒ ⇒ ⇒ 重复生成照样渲染 ⇒ ⇒ ⇒ digest 寻址路径被写回；
- worker 的去重分支 `db.delete(row)`：内容指纹已有既存行时**复用那一行**
  ⇒ ⇒ ⇒ 端点建的那一行**没有对应成品** ⇒ ⇒ ⇒ 被删 ⇒ ⇒ ⇒ 202 的 id 失效。

# 3. 解法（两半各治一处）

## 3.1 去重**提到渲染之前**

`_content_hash` 只哈希 **Blocks + style + format + ctx**（**不**哈希渲染后的字节）
⇒ ⇒ ⇒ **算它不需要先渲染** ⇒ ⇒ ⇒ 查重可以提前：

```
digest = _content_hash(...)
existing = SELECT ... WHERE content_hash = digest
if existing: 记录审计(deduplicated=True) → 直接复用 ⇒ **不渲染、不落盘**
```

⇒ ⇒ ⇒ 重复生成的代价从「重渲染 + 覆盖」降到「一次查询」⇒ ⇒ ⇒ **已交付的文件原样不动**。

## 3.2 重复行**不删**，改成**指针行**

删行 = 破坏 202 契约 ⇒ ⇒ ⇒ 改成**就地改写**那一行：

| 列 | 值 |
|---|---|
| `content_hash` | `"dup:" + <指针行自己的 uuid hex>` |
| `dup_of` | **成品**那一行的 id（新增列） |
| `file_path` / `file_format` / `size_bytes` / `status` / `doc_no` / `rev` | **沿用成品** |

⇒ ⇒ ⇒ 端点回的 id **一直有效** ⇒ ⇒ ⇒ 端点侧 `_resolve_artifact()` **跟到成品**
（带**链长上限 + 环保护**）⇒ ⇒ ⇒ verify / hash 两个端点拿到的是**成品的**状态与哈希。

⚠️ **指针值必须逐行唯一**：`content_hash` 是 **UNIQUE** ⇒ ⇒ ⇒ 塞不下两个 uuid
（68+ 字符 > 64 的列宽）⇒ ⇒ ⇒ 目标 id **另开一列**（`dup_of`）⇒ ⇒ ⇒ 指针值用
**自己的** uuid ⇒ ⇒ ⇒ 同内容的第 N 次重复**各写各的** ⇒ ⇒ ⇒ 永不撞唯一约束。

⚠️ **自引用列刻意不加 FK**：`dup_of → report_files.report_file_id` 的 FK
会让**成品连同指针一起被级联删掉** ⇒ ⇒ ⇒ 迁移里**不写** `REFERENCES`，ORM 里
**不声明** `ForeignKey` ⇒ ⇒ ⇒ 两侧一致 ⇒ ⇒ ⇒ `alembic check` 才 0。

# 4. 可复用的判据

1. **契约里写了「这个 id 是必需品」** ⇒ ⇒ ⇒ **任何删行都要先问一句**：
   调用方手里握着这个 id 吗？（占位行 / 指针行 / 租约行 ⇒ **都不是可以删的东西**）
2. **文件按内容寻址** ⇒ ⇒ ⇒ 「先渲染、后查重」**必然**覆盖 ⇒ ⇒ ⇒
   查重要么提到渲染前，要么就别复用同一路径。
3. **UNIQUE 列装不下两个 id** ⇒ ⇒ ⇒ 另开列（`nullable` + **刻意无 FK**），
   别去拼字符串。
4. **占位符与真值前缀**（`pending:` / `dup:`）**刻意不是十六进制** ⇒ ⇒ ⇒
   真内容指纹是 64 位 hex ⇒ ⇒ ⇒ 长得像就容易被误认（也会引发「撞唯一键」的想象风险）。

# 5. 验证口径（别只跑单测）

- **单测**：指针行指对成品 · 重复生成**不覆盖**已交付文件（断言磁盘字节未变）·
  端点解析到成品；
- **迁移**：静态形状（链 / 幂等 / **无 FK** / ORM 一致）+ **引擎级**（真 PG 上
  列出现 / 可空 / 两个指针行指同一成品**不撞** UNIQUE / 重复指针值被 UNIQUE 拦下）
  ⇒ ⇒ ⇒ `pg` 标记的用例在默认车道被**静默 skip** ⇒ ⇒ ⇒ 必须走 `scripts/pytest_pg.sh`；
- **两库**：迁移改了 schema ⇒ ⇒ ⇒ `pcs` 与 `pcs_test` **各一个独立进程**
  跑 `alembic upgrade` + `check`，并**直查** `information_schema`（**不只信命令输出**）。

# 6. 相关

- 改动：`app/workers/report_tasks.py::_finalize` · `app/services/report/report_service.py::store_rendered`
  · `app/models/report.py` · `app/api/v1/report.py::_resolve_artifact`
  · 迁移 `alembic/versions/p10_020_report_files_dup_of.py`
- 台账：`TODOS.md` 的 `TODO-295`（同一处的**另一面**：`verify` 的 `match` 恒 false）
- buglog：`bug-2376`（删行破契约）· `bug-2377`（覆盖已交付文件）
