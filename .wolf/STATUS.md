# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-06（第 75 轮 · **批 B = TODO-034**
> Excel 模板版本管理 —— ⛔ 先修「下发的模板导不进去」+ 版本标记/校验/落库）
> ⇒ 台账还开 **56** 条 · ⚠️ 本批**未 push**（等授权）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 75 轮 · 批 B · 2026-12-06 · ⚠️ **未 push**）—— TODO-034「Excel 模板版本」

| 任务 | 落地 |
|---|---|
| **⛔ 先修真缺陷** | **下发的模板今天根本导不进去**（实测）：模板写 `Temperature (°C)` / `Component Name (alias ok)`（附录 A 口径），parser 要求精确 `Temp (°C)` / `Component Name`（**spec §2.2**）⇒ 下载→上传必 **422 `SIM_IMPORT_PARSE_ERROR`**；而 `test_sim_imports_template_endpoint.py:150-166` **把错名字锁死了** ⇒ 本批改钉它 ⇒ 模板表头改 **§2.2** |
| **① 兼容性** | parser 加**列名别名表** `COLUMN_ALIASES`（三处都过别名：Sheet 1 必填列集 · `_row_to_dict` 键 · Sheet 2 `index()`）⇒ **存量文件（附录 A 口径）继续可导** |
| **② 版本从文件里读** | 模板新增第 4 个 sheet「**模板信息**」（`A1=template_version` · `B1=1`）⇒ parser 读出 ⇒ **缺 sheet / 缺键 / 空值 ⇒ 一律 `None`**（**不猜 "1"**）⇒ ⚠️ **不放请求表单**（请求字段可与文件脱节 ⇒ 校验被绕过）|
| **③ 校验 + 落库** | 版本 ≠ `STREAM_TEMPLATE_VERSION` ⇒ **字面量** `raise PcsError(code="STREAM_TEMPLATE_VERSION_MISMATCH", status=422)`（⚠️ `meta_service._scan_error_codes()` 只认 `ast.Name id=="PcsError"`）· **无版本 ⇒ 警告但接受** · 落库 `sim_imports.template_version`（迁移 `p10_009` + **同批**改 ORM ⇒ bug-137）· `SimImportDetailResponse.template_version`（标量 ⇒ 不触裸字段棘轮）|
| **④ 端点层不漏成 500** | `app/api/v1/imports.py` 的 excel preview 原来只 catch `ValueError` / `FileNotFoundError` ⇒ service 的 `PcsError` **落不进任何分支** ⇒ **422 漏成 500**（客户端拿不到错误码）⇒ 补 `except PcsError → _to_http(e)` |
| **⑤ 测试 14 例 + 1 处改钉** | `tests/services/test_excel_template_version.py` **11**（**往返**（模板产物 → 填一行 → parser 必须过）· 别名兼容 · 版本匹配/不匹配 · 无版本 warning · 落库 `"1"` / `None`）· `tests/api/v1/test_imports_excel_template_version.py` **3**（422 + `code` · 200 + 版本 · 200 + warning）· 改钉旧模板表头断言 |
| **⑥ 迁移三库核对** | `pcs` / `pcs_test` / `pcs_pgtest` **各起独立进程**（alembic `settings` 是 **pydantic 缓存实例** ⇒ 同进程换库**不生效**）⇒ 各自 `p10_009` + **直查**列存在 + `alembic check` **RC=0**（⚠️ 退出码 **255** 不是 1）|
| **闸门（车道逐条列名）** | 默认 **6405 passed / 202 skipped / 8 deselected / 1 xfailed**（763.92 s · 比批 A 多 **14** = 本批新用例）· **pcs_test 103 passed**（27.49 s）· PG **53 passed**（53.86 s）· E2E **40 passed**（18.05 s）· 视觉 **4 passed**（5.17 s）· 前端 typecheck clean · lint RC=0 · **vitest 1185 passed**（134 文件）· Playwright mock **23 passed** · **真后端 9 passed** · ruff 0 · SAST 0 · 裸字段 **71 = 基线 71** · OpenAPI `--check-baseline` **RC=0** · 迁移幂等 **0 violations / 148** · 文档闸 + 台账闸 RC=0（**还开 56 / 已闭 162**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **诚实记录** | **第一次默认车道是红的**：`1 failed` = `test_gen_compact_orm.py::test_generated_doc_is_in_sync_with_committed_file`（加了 ORM 列忘了重生成 `docs/schema_compact_orm.md` ⇒ 守门抓到 ✓）⇒ 重生成后该例绿（5 passed）⇒ **整条默认车道重跑** |
| **登记 4 条** | **TODO-241** 🟡 spec 自相矛盾（§2.2 vs 附录 A · `Component Name (alias ok)` **两份都没有**）· **TODO-242** 🟡 `STREAM_TEMPLATE_VERSION_MISMATCH` **一个码两个域**（spec P8:713/731 已预留给报表模板）· **TODO-243** 🟢 前端 `/sim/import` 仍是**纯骨架**（`ImportWizardPage.tsx` 自述「前端仅 UI 骨架」· 零网络调用）· **TODO-244** 🟡 多余列仍**静默丢弃** |

**更早**：第 75 轮批 A = **TODO-014**（设备「同步中」标记）· 第 74 轮 = **QA 遗留清理**（docstring raw 化 + mock 会话恢复）· 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **批 C = TODO-035（物流校验 22 条）**（计划：`docs/superpowers/plans/2026-12-06-todo-014-034-035.md` 批 C 节）
   - 用户已裁决：**扩 `resolve_proii_import` 签名带原文**（`inp_text` / `out_text`）· **模块级规则元组**（`PROII_RULES`）· **接线**改 parser + 接上 `preview_proii`。
   - 18 条待做（已实现 4 条 PRX-V01/V03/V05/V06）⇒ ⇒ ⇒ ⚠️ **连带发现**：现存 PRX-V01/V03/V05 读的「out 侧」其实**全是 inp 侧** ⇒ 改正后可能让真实工程**从绿变红**（BLOCK 级）⇒ ⇒ ⇒ **接线前先在 `sample/dmc.inp`/`dmc.out` 上跑一遍**。
   - ⚠️ PR-V06（PETRO 三元组）在唯一真实样本上**恒真**（`dmc.inp` 零 `PETRO`）⇒ 必须合成文本。
   - ⚠️ PRX-V02/V04/V08 依赖一个**还不存在**的 out 侧解析器（`MASS BALANCE` 定宽表）⇒ 新解析代码只有 `dmc.out` 一个真实样本可验。
2. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行）⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ **须经用户批准**才能执行）
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. ⚠️ **推送**：第 74 轮**已 push**（`origin/main` = `7140c25e`）⇒ **批 A（3 个）+ 批 B 的 commit 未 push** ⇒ **需用户授权**才推
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改 ORM 列**时）：`pcs-backend/docs/schema_compact_orm.md`
   （`cd pcs-backend && uv run python scripts/gen_compact_orm.py` ⇒ ⚠️ **漏了它 ⇒ 默认车道那条守门会红**）
   · `pcs-backend/docs/openapi-baseline.json`（`gate_08` 会重生成 `openapi.json` + 前端类型 ⇒ 再 `cp` 覆盖 baseline）

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（**每条都得单独跑**，`pg`/`e2e`/`pcs_test` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **改了 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**（本批踩过 ⇒ 守门确实在咬）。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ ⇒ ⇒ 中途改文件 ⇒ 那次结果**不可信**（本批已因此**重跑两次**）。
- ⚠️ **默认车道测不到 PG 原生枚举** ⇒ ⇒ ⇒ 跨库 enum/str 的代码**必须**另写 **pcs_test 车道**的用例。
- ⚠️ **N+1 棘轮的源 id 必须各不相同** ⇒ ⇒ ⇒ 否则「按行查」与「按组查」**不可区分** ⇒ ⇒ ⇒ 棘轮**假绿**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ ⇒ ⇒ 每条棘轮都要**做一次变异**看它**红**（bug-2105：别把错值锁进基线）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**（本批：TODO-034 写「加版本字段」，真缺陷是**模板导不进去**）。
- ⚠️ **生成物 ↔ 解析器必须有往返用例** ⇒ ⇒ ⇒ spec 自相矛盾时只有它抓得住（本批新增的 Do-Not-Repeat）。
- ⚠️ **端点只 catch `ValueError` ⇒ service 抛的 `PcsError` 漏成 500** ⇒ ⇒ ⇒ 每个抛 `PcsError` 的端点都要显式接住（本批新增的 Do-Not-Repeat）。
- ⚠️ **E501 按显示宽度算**（CJK 2 列）⇒ ⇒ ⇒ `len()` / `awk length` **都骗人** ⇒ ⇒ ⇒ 只信 `ruff check`。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死** ⇒ 先查 `dbsize`
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **真后端通道的后端跑完即停**（`scripts/serve_e2e_backend.sh` **整个生命周期占着车道锁** ⇒ PG / E2E 车道起不来）
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· **新测试文件不许自建 ASGI client**（strict_client 棘轮）
- ⚠️ **计划要放项目目录**（`docs/superpowers/plans/`）⇒ ⇒ ⇒ 不是 `~/.claude/plans/`。
