---
module: pcs-backend signature_matrix_service
date: 2026-10-31
problem_type: database_issue
component: database / concurrency
severity: medium
tags: [get-or-create, unique-constraint, savepoint, IntegrityError, race, P9B-2]
symptoms: 并发首建时 POST /projects 随机 500（UNIQUE constraint failed …），整个项目创建回滚；同文件兄弟方法同场景却正常
root_cause: lock-free「SELECT 见空 ⇒ INSERT」的 get-or-create：READ COMMITTED 下两个并发事务都见空、都插入，输家撞 `(matrix_name, status)` 唯一约束且无人捕获；且调用方的业务 INSERT 与它同事务 ⇒ 整体回滚
---

# get-or-create 默认行的并发兜底：savepoint 内插 + 撞约束重读赢家

## 形状

「首次触发才建全局默认行」（默认矩阵 / 默认模板 / 默认配置）的 get-or-create，
在**库为空 + 并发首建**时必然出现窗口。症状是偶发 500（难复现），而单测
（SQLite StaticPool 单连接）永远串行 ⇒ 测不出。

## 解法（`_get_or_create_default_record_matrix`，bug-2062 修正版模式）

```python
try:
    async with db.begin_nested():      # ⚠️ savepoint：输家只回滚这一段
        db.add(row)                    # ⚠️ add 必须在 savepoint **之内**
        await db.flush()
except IntegrityError:
    winner = (await db.execute(select(Model).where(<唯一键>))).scalars().first()
    if winner is None:
        raise                          # 撞的不是预期的唯一约束 ⇒ 别吞
    return winner                      # 只读不写：不覆盖赢家的任何列
```

三个缺一不可的细节：

1. **`db.add` 在 `begin_nested()` 之内** —— savepoint 建立时会先 flush 一次
   pending，外面的 INSERT 不受保护（bug-2062 的原坑：写了 savepoint 但 add
   在外面 ⇒ 整个事务照旧中止）；
2. **恢复分支只读不写** —— 撞约束后重读赢家返回，绝不 update（否则把赢家
   的列改回自己的版本 = 第二种数据损坏）；
3. **别用裸 `db.rollback()`** —— 调用方（如 POST /projects 的项目 INSERT）
   与本插入同事务，裸 rollback 会把人家的行一起回滚掉。

## 检测

真并发在 SQLite 上不可表达（见 [[midflight-config-rebind-defeeds-one-shot-guards]]）
⇒ 用 execute 拦截注入竞态：patch `db.execute`，让方法自己的 SELECT 返回空、
同时插进「对手行」⇒ 方法的 INSERT 撞约束 ⇒ 断言返回赢家的行且全表仍只有
一行（`test_get_or_create_default_matrix_recovers_from_concurrent_insert`）。

## 教训

- 同文件已有修好的同族方法（`_ensure_binding`）而新方法没抄 —— **评审时按
  「模式 grep」查同文件的同形方法**，别只看单方法；
- 这是本仓 solutions 语料第二次记同族（前次：`dialect-options-invisible-on-sqlite`
  symptom 2）⇒ 新写 get-or-create 时直接来查这条。

---

## 同族第二个实例（2026-12-12 · `TODO-231` · `numbering_service.next_value`）

第二个实例**多一层**：恢复分支**要写**（自增 `current_value`）⇒ ⇒ ⇒
重读之后**必须重新加锁**再改 ⇒ ⇒ ⇒ 用
`build_sequence_for_update_stmt`（`app/services/numbering_service.py` · 内部走
共享核心 `app/db/locking.py::apply_row_lock` ⇒ ⇒ ⇒ `FOR UPDATE` +
`populate_existing`）重读
⇒ ⇒ ⇒ ⇒ **不能**用普通 `select` 重读（那读到的是**未加锁**的行 ⇒ ⇒ ⇒
两个输家会同时自增 ⇒ ⇒ ⇒ **丢号**）。

⚠️ **触发窗口的成因与本条不同**：`SELECT ... FOR UPDATE` 锁的是**已存在的行**
⇒ ⇒ ⇒ 行不存在时**锁不到任何东西** ⇒ ⇒ ⇒ 两个并发首调**都**走到 INSERT
⇒ ⇒ ⇒ 撞 `uq_doc_no_sequences_proj_template_scope` ⇒ ⇒ ⇒ 此前 `IntegrityError`
**没被捕获** ⇒ ⇒ ⇒ 冒到 API 层 ⇒ ⇒ ⇒ **500**
⇒ ⇒ ⇒ 而「**首次取号**」是最常见的路径（每个新 scope 的第一次）。

**检测**：SQLite 表达不了真并发 ⇒ ⇒ ⇒ 用 **PG 车道**用例
（`pcs-backend/tests/api/v1/test_numbering_concurrency_pg.py` · 两个独立连接 ·
同一 scope 的首调）⇒ ⇒ ⇒ 断言 `sorted(结果) == ["1", "2"]`
（**赢家拿 1 · 输家重读后拿 2** ⇒ ⇒ ⇒ **不丢号**）⇒ ⇒ ⇒ 终值 == 2。

⚠️ 断言**不是**「两个都是 1」—— 那是**丢号**的症状；本条要的是**两个不同的号**。

**教训**

- 同文件的兄弟方法（`get_or_create_change_notice_template`）**早就修好了**
  ⇒ ⇒ ⇒ 「**模式 grep** 同文件同形方法」这条教训**第二次生效**
  ⇒ ⇒ ⇒ 写新的 get-or-create 前先 grep 本文件有没有修好的同族；
- **恢复分支要写** ⇒ ⇒ ⇒ 「只读不写」那条不适用 ⇒ ⇒ ⇒ 但**「只改自己那一个字段」
  + 「改之前重新加锁」**两条仍然适用 ⇒ ⇒ ⇒ ⇒ 照抄时别把「只读不写」也照抄过来。
