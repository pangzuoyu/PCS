---
module: pcs-backend tests/seeds/test_detail_templates.py
date: 2026-12-06
problem_type: testing_issue
component: testing_framework
severity: medium
symptoms:
  - "每次跑真库车道 ⇒ `template_version_seq` 永久 +2 ⇒ ⇒ 序号单调增长"
  - "用例建的 `template_files` / `config_assets` 行留在真库里 ⇒ ⇒ 纯垃圾数据"
  - "本用例只断言「第二次比第一次大 1」⇒ ⇒ 对「有没有推高全局序号」**不敏感**"
root_cause: test_leaves_rows_behind_and_global_sequence_is_max_plus_one
resolution_type: test_and_source_fix
framework_version: pytest 8 / pytest-asyncio
related_components:
  - testing_framework
  - database
tags:
  - test-isolation
  - sequence
  - cleanup
---

# 测试留下的行会**永久**推高全局序号

## 一句话

`template_version_seq` 是**全局** `max(template_version_seq) + 1`
⇒ ⇒ ⇒ 用例不删自己建的行 ⇒ ⇒ ⇒ 每跑一次车道就把序号**永久**推高。

## 事实

`app/services/template_service.py` 的续号逻辑是**全局**取 `max` 再 +1
⇒ ⇒ **不是**按 asset / project 分段
⇒ ⇒ ⇒ 表里只要留一行，本表的下一次续号就比原来大。

后果：
- 序号单调增长（对真库是**不可逆**的脏）；
- 每跑一次车道就多一条垃圾 `template_files` + `config_assets`；
- ⚠️ 用例原本只断言 `second == first + 1` ⇒ ⇒ ⇒ **对「全局序号有没有被推高」完全不敏感**。

## 正确做法

```python
seq_before = await _max_seq(factory)          # 用例前
try:
    ...建行 + 上传...
finally:
    async with factory() as session:
        await session.execute(delete(TemplateFile).where(...))
        await session.execute(delete(ConfigAsset).where(...))
        await session.commit()
assert await _max_seq(factory) == seq_before    # ⇒「没推高」被钉住
```

两条要点：

1. **清理放 `finally`** ⇒ ⇒ 用例中途失败也不留垃圾；
2. **断言回到原值**（而不是「断言变大」）⇒ ⇒ ⇒ 这条断言**才**对
   「序号被推高」这个缺陷敏感。

删除顺序：**先删子表（`template_files`）再删父表（`config_assets`）** —— FK 方向。

## 附带的第二个坑：跨 event loop 的全局引擎

`get_async_session_factory()` 是**模块级单例** ⇒ ⇒ pytest-asyncio 默认
**function 级** loop ⇒ ⇒ 引擎活过它创建的 loop ⇒ ⇒ 下个用例 dispose 它时
⇒ ⇒ asyncpg 报 `got Future attached to a different loop` / `Event loop is closed`。

⇒ ⇒ 每个用真库 session 的文件加一条 autouse 夹具：

```python
@pytest_asyncio.fixture(autouse=True)
async def _reset_async_engine():
    await dispose_engines_async()
    yield
    await dispose_engines_async()
```

（与 `tests/seeds/test_category3_seeds.py` 同款。）

## 关联

- `docs/solutions/testing-issues/autouse-fixture-must-be-lane-scoped.md`
- `docs/solutions/testing-issues/guard-without-a-lane-never-runs.md`
