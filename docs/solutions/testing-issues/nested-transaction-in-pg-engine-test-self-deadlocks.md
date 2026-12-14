---
module: pcs-backend 测试 — PG 引擎级用例（隔离 schema）
date: 2026-12-14
problem_type: testing_issue
component: testing_framework
severity: high
symptoms:
  - "`bash scripts/pytest_pg.sh` 只打出 `...` 就没有下文 ⇒ ⇒ ⇒ 墙钟 600 s 超时 ⇒ ⇒ ⇒ **判红**（且**没有任何断言消息**可看）"
  - "同一批里**别的** PG 用例都过了 ⇒ ⇒ ⇒ 看着像「环境问题」⇒ ⇒ ⇒ 其实是用例自己写死了"
  - "被墙钟杀掉的进程**没走 `finally`** ⇒ ⇒ ⇒ 隔离 schema `iso_<prefix>_<hex>` 留在 `pcs_pgtest` 里 ⇒ ⇒ ⇒ 下一轮又留一个"
root_cause: "断言「唯一约束必须拦下重复值」的那段 INSERT 跑在**外层 `engine.begin()` 事务还没提交**的时候 ⇒ ⇒ ⇒ 内层事务插**同一个唯一值** ⇒ ⇒ ⇒ 内层**等外层提交**（唯一索引上的行锁）⇒ ⇒ ⇒ 外层又在等内层结束 ⇒ ⇒ ⇒ **自死锁** ⇒ ⇒ ⇒ 表现是「挂死」而不是报错（连断言都到不了）"
resolution_type: test_fix
framework_version: SQLAlchemy 2.0 async / psycopg 3 / PostgreSQL 18
related_components:
  - testing
  - alembic
  - report
---

# 1. 症状：「车道挂死」长什么样

PG 车道有**墙钟守卫**（`PG_LANE_TIMEOUT`，默认 600 s ⇒ 正常一轮 ~70 s ⇒ 8 倍余量）。
挂死时它给出的信息只有一行：

```
FAIL: PG 车道挂死（墙钟超时 600s）⇒ ⇒ ⇒ 不可判定 ⇒ ⇒ ⇒ 判红
...
```

⚠️ **`...` 是 pytest 的进度点，不是输出** ⇒ ⇒ ⇒ 挂死时**看不到**是哪个用例
⇒ ⇒ ⇒ 排查只能靠「哪一批新增的用例最可疑」⇒ ⇒ ⇒ 很容易误判成环境问题。

# 2. 根因：**嵌套事务**在唯一约束上自锁

要验「`content_hash` 是 UNIQUE ⇒ 重复指针值必须被拦下」，最自然的写法是：

```python
async with engine.begin() as conn:      # ← 外层：插入成品 + 两个指针行（**未提交**）
    ...插入...
    try:
        async with engine.begin() as bad:   # ← 内层：插**同一个** content_hash
            await bad.execute(...重复值...)
    except IntegrityError:
        ...
```

⇒ ⇒ ⇒ 外层持有那几行的**行锁**且**没提交** ⇒ ⇒ ⇒ 内层的重复插入要等那个锁
⇒ ⇒ ⇒ 外层要等内层返回 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ PostgreSQL 的死锁检测**不报**
（同进程内两个连接互相等，detector 只在真正的锁环时报）⇒ ⇒ ⇒ **永久挂住**。

⚠️ 关键区别：**这不是「两个会话」的死锁** ⇒ ⇒ ⇒ `pg_stat_activity` 里看不出
死锁 ⇒ ⇒ ⇒ `lock_timeout` 默认 0（无限等）⇒ ⇒ ⇒ 只有墙钟能救。

# 3. 解法：**分段事务**（提交之后再做反例）

```python
async with engine.begin() as conn:      # 第一段：成品 + 两个指针行 ⇒ **提交**
    ...插入...

try:
    async with engine.begin() as bad:   # 第二段：**另开**事务做「重复值」反例
        await bad.execute(...重复值...)
except IntegrityError as exc:
    ...                                  # ⇒ 这时唯一冲突**立即**报出来
```

⇒ ⇒ ⇒ 前一段已提交 ⇒ ⇒ ⇒ 行锁已释放 ⇒ ⇒ ⇒ 第二段的重复插入**立刻**拿到
`UniqueViolation` ⇒ ⇒ ⇒ 断言照样验到「UNIQUE 拦下了重复值」⇒ ⇒ ⇒ 语义不变。

⚠️ **顺序反了会怎样**：先做反例（被 UNIQUE 拦下 ⇒ 事务回滚）**再**插指针行，
也能过 ⇒ ⇒ ⇒ 但那样就**没验**「两个不同指针值能共存」⇒ ⇒ ⇒ 断言语义要分清。

# 4. 可复用的判据

1. **要验「约束会拒绝什么」** ⇒ ⇒ ⇒ 反例的事务**必须**与被约束的数据**分开提交**
   ⇒ ⇒ ⇒ 否则你在测自己写的锁。
2. **同一进程里两个 `engine.begin()` 不是「两个事务」** ⇒ ⇒ ⇒ 后者会跟前者
   的未提交行锁互等 ⇒ ⇒ ⇒ **嵌套事务在 PG 上是自锁温床**。
3. **墙钟超时的信息量极少** ⇒ ⇒ ⇒ 新增用例后**先单独跑那一条**（可用例自身的
   `pg` 标记 + `-k` 缩小范围做**定位**，但**车道绿灯仍必须**经
   `scripts/pytest_pg.sh` 拿）。
4. **被墙钟杀掉的进程不会跑 `finally`** ⇒ ⇒ ⇒ 隔离 schema 会留在库里
   ⇒ ⇒ ⇒ 收尾要**手工** `DROP SCHEMA iso_* CASCADE`（只清自己那批前缀的）。

# 5. 相关

- 用例：`pcs-backend/tests/alembic/test_p10_020_report_files_dup_of.py`
- 脚手架：`pcs-backend/tests/alembic/pg_iso.py`（`create_schema` / `drop_schema` /
  `run_python` —— alembic 必须**独立进程**，因为 `settings` 是 pydantic 缓存实例）
- buglog：`bug-2380`
- 相关条目：`engine-level-migration-tests-skipif-pg.md`（为什么引擎级验证只能经 PG 车道）
