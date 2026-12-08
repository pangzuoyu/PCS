---
module: pcs-backend 的计算血缘（`app/services/calc_lineage.py`）
date: 2026-12-08
problem_type: database_issue
component: data_model
severity: high
symptoms:
  - "给带 `record_hash` 的表**加一列** ⇒ ⇒ ⇒ 存量行的哈希**静默过期**（库里存的还是加列**前**算的）"
  - "过期**不报错**：写入路径照算照存 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED 走「哈希变了 ⇒ 有人改过」分支 ⇒ ⇒ ⇒ **误报** `hash_changed`"
  - "默认车道**全绿**：单测是内存 SQLite 从 ORM metadata 建表 ⇒ ⇒ ⇒ **压根没有存量行** ⇒ ⇒ ⇒ 漂移盲区"
  - "迁移本身**没错**（列加对了）⇒ ⇒ ⇒ `alembic check` **也 exit 0** ⇒ ⇒ ⇒ 没有任何自动化能抓"
root_cause: record_hash_covers_all_columns_so_schema_change_changes_every_payload
resolution_type: workaround
framework_version: SQLAlchemy 2.0.52 / PostgreSQL 18.6 / SQLite (test)
related_components:
  - data_model
  - testing_framework
tags:
  - record-hash
  - add-column
  - stale-hash
  - backfill
  - false-green
  - 迁移
  - 血缘
---

# 给带 `record_hash` 的表**加列** ⇒ ⇒ ⇒ 存量行的哈希**全部过期** ⇒ ⇒ ⇒ 必须回填

## 1. 现象

批 Q 给 `psychro_results` / `cooling_tower_results` 加了快照列 `atmosphere_pa`
（迁移 `p10_015`）。迁移跑完、ORM 同步、单测全绿 —— 但**存量行的 `record_hash`
从此全是过期的**。

## 2. 根因

`app/services/calc_lineage.py::compute_record_hash` 的载荷是
「**该表的全部列**（除主键与 `_EXCLUDED_KEYS`）」：

```python
_EXCLUDED_KEYS = {"record_hash", "created_at", "created_by", "updated_at", "updated_by"}
```

⇒ ⇒ ⇒ **加一列 ⇒ 每一条既有行的哈希载荷都变了** ⇒ ⇒ ⇒ 库里存的 `record_hash`
是**旧载荷**算的 ⇒ ⇒ ⇒ 与当前行内容**对不上**。

`record_hash` 是**并发令牌**（乐观锁）+ **变更检测**的依据：

- `STALE_RESOLVED`（批 J 的作废→重开流程）比对新旧哈希 ⇒ ⇒ ⇒ **首次**比较
  必然「变了」⇒ ⇒ ⇒ **误报 `hash_changed`** ⇒ ⇒ ⇒ 审计链上凭空多一条
  「有人改过这行」的假记录。

⚠️ **加列这件事本身没有任何地方会报**：

- 迁移**不**做数据回填（迁移不得 import app 代码）⇒ ⇒ ⇒ 迁移跑完一切正常；
- `alembic check` 只比 ORM ↔ 迁移 ⇒ ⇒ ⇒ **列对上了 ⇒ exit 0**；
- 单测用内存 SQLite 从 ORM metadata 建表 ⇒ ⇒ ⇒ **没有存量行** ⇒ ⇒ ⇒ **测不到**。

⇒ ⇒ ⇒ 三道闸门**全部看不见** ⇒ ⇒ ⇒ 只能**自己**记得。

## 3. 处置

**回填脚本里一并重算**（不是只填新列）：

```python
# app/services/atmosphere.py::backfill_calc_results_atmosphere_pa
await db.commit()                       # 先落新列
from app.services.calc_lineage import backfill_record_hash   # 延迟 import
await backfill_record_hash(session, PsychroResult)          # ⚠️ 全表，不只是填了的行
await backfill_record_hash(session, CoolingTowerResult)
await db.commit()
```

⚠️ **必须是「全表」而不是「只重算填了的那几行」** ⇒ ⇒ ⇒ **没填新列的行**
（存量行里 `atmosphere_pa` 恰好**非空**的、或未来别的列先加过）**同样过期**。

脚本：`pcs-backend/scripts/backfill_calc_results_atmosphere_pa.py`（**幂等** · `--dry-run`）
⇒ ⇒ ⇒ 已列入 `docs/deploy-prerequisites.md` ⑥（**上线前置**）。

## 4. 棘轮

`pcs-backend/tests/services/test_calc_results_atmosphere_pa.py::test_backfill_fills_null_rows_and_recomputes_hash`
⇒ ⇒ ⇒ 把 `record_hash` 改成 `"deadbeefdeadbeef"` ⇒ ⇒ ⇒ 断言 `record_hash == compute_record_hash(record)`
**红** ⇒ ⇒ ⇒ 证明回填**真的重算了**。

⚠️ 该用例还钉住 `result["psychro_results_hashes"] >= 1` ⇒ ⇒ ⇒ 防止有人
「只填新列、不重算哈希」而用例照样绿。

## 5. 推论（下次加列前先想）

| 问自己 | 答 |
|---|---|
| 这张表有 `record_hash` 吗 | 有 ⇒ ⇒ ⇒ **存量行哈希过期** ⇒ ⇒ ⇒ 回填脚本**必须**含 `backfill_record_hash` |
| 这张表有 `data_lineage` 血缘行吗 | 有 ⇒ ⇒ ⇒ 同样要检查「血缘载荷」是否也含全列 |
| 只加**可空**列就没事吗 | ❌ **不是** —— 可空只保证**行不报错**，不保证**哈希载荷**不变 |
| 把新列加进 `_EXCLUDED_KEYS` 就没事吗 | ⚠️ **也不行** ⇒ ⇒ ⇒ 那会改**哈希语义** ⇒ ⇒ ⇒ 既有行哈希**同样**变（只是载荷项少了）⇒ ⇒ ⇒ 一样要回填 |
| 存量行为 0 行就不用管吗 | ⚠️ **看库** —— dev 库 `psychro_results` / `cooling_tower_results` 实测均 **0 行** ⇒ ⇒ ⇒ **dev 上看不出任何异常** ⇒ ⇒ ⇒ 换库就炸 ⇒ ⇒ ⇒ 这正是「漂移盲区」|

## 6. 相关

- `app/services/calc_lineage.py`（`compute_record_hash` · `apply_record_hash` · `backfill_record_hash`）
- `pcs-backend/alembic/versions/p10_015_calc_results_atmosphere_pa.py`
- `pcs-backend/scripts/backfill_calc_results_atmosphere_pa.py`
- `docs/deploy-prerequisites.md` ⑥
- 同类：`.wolf/cerebrum.md` 的「漂移盲区」条目（改迁移 ⇒ 必须手动核对 ORM 列同步）
