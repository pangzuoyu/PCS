# 计划 · 裁决实施批 A（2026-12-14）—— 三条小口径 + 一条闭条

> **来源**：2026-12-14 的人裁（`docs/ce-decisions/2026-12-13-c4-decision-sheet.md` 文末「裁决记录」表
> + `docs/ce-decisions/2026-12-14-open-item-rulings.md`）。
> **裁决单不产代码** ⇒ 本批是它的**实施批**。
> **执行方式**：inline（`superpowers:executing-plans`）· 台账
> `.superpowers/sdd/2026-12-14-ruling-implementation-batch1/progress.md` · **TDD** · 批末走**批末 QA 闸门**。

## 全局约束（继承，不得违反）

- 台账/契约/迁移改了就**滚产物**（`openapi-baseline.json` · 前端 `api.d.ts` · `docs/schema_compact_orm.md`）。
- 迁移 ⇒ **两库各起独立进程**跑 `alembic check`（退出码 **255** = 漂移）⇒ ⇒ ⇒ **直查库**确认 revision。
- 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`（否则默认车道红）。
- PG / E2E 车道**互斥** ⇒ 串行；入口只有 `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`。
- **不把口令写命令行**；**永不用** `Config.set_main_option('sqlalchemy.url', …)`；**绝不** `git checkout --detach`。
- 批末闸门：四条车道**逐条列名**（跑没跑 + 多少 passed）· CRITICAL/HIGH 必修完。

---

## Task 1 · `TODO-291` #8 —— `deliverable_type` 权威词表（三处同引）

**What**：模型注释 / schema 描述 / 代码三处词表不一致 ⇒ 建**一份**权威词表，三处引用它。

**How**：
1. `app/core/enums.py` 新增 `DeliverableType(str, enum.Enum)` ——
   值域 = **合并数据字典** `DeliverableType` 行（`spec/…合并数据字典.md:880`）+ P0 的 `EQUIP_DATASHEET` / `PURCHASE_LIST`，
   其中 **`CALC_BOOK` 改写为 `CALCULATION_BOOK`**（**代码为准** · 裁决 #8）⇒ ⇒ ⇒ **须登记 SPEC 修订**。
   ⚠️ **不含** `DRAWING`（那是**签署矩阵的 `doc_type`**，不是交付物类型）· 不含 `REPORT`（测试里的任意值）。
2. `app/models/deliverable.py` 的列注释 ⇒ 改成**引用枚举**（不再列字面量清单）。
3. `app/schemas/deliverable.py` 的 `description` ⇒ **由枚举派生**（`"/".join(...)`）⇒ ⇒ ⇒ 单一真相源。
4. **守卫**（TDD）：schema 描述里的每个值都来自枚举 · 模型注释**不含**字面量清单 · 枚举**不含** `DRAWING`。

**Expected**：新用例**先红后绿**；`deliverable_type` 的**行为零变化**（仍 `str` · 不加校验 ⇒ #7 另议）。

**Ruling（待记）**：`#7`（自由字符串 ⇒ 枚举参数 ⇒ 非法值 422）**不在本批** ——
理由：词表刚统一、存量行值域未清（开发库 `deliverables` **0 行**，但生产可能有别的类型）⇒ ⇒ ⇒ **先统一，不收紧**。

---

## Task 2 · `TODO-291` #10 —— 403/422 信封码进 meta 词表（+ 域码）

**What**：`HTTP_403` / `VALIDATION_ERROR` 是**全局 handler** 产出的 ⇒ **不是** `raise PcsError(code=…)`
⇒ ⇒ ⇒ AST 扫描器（只认 `raise PcsError`）**看不见** ⇒ ⇒ ⇒ 前端按 `/meta/error-codes` **无分支可走**。

**How**：
1. `app/api/v1/config.py::require_roles` ⇒ 抛 `PcsError(code="ROLE_FORBIDDEN", status=403)`（**域码**）
   ⇒ ⚠️ 消息**逐字不动**（`需要角色 [...]`）⇒ ⚠️ RBAC 审计 + per-IP 限流**照旧**（`PcsError` handler 已有那两段）。
2. `app/services/meta_service.py::_scan_error_codes` ⇒ **扩扫描面**：
   ① `raise HTTPException(status_code=N)` ⇒ 产出 `HTTP_<N>`（**派生**，不硬编码）；
   ② `ErrorResponse(code="<字面量>")` ⇒ 产出该码（`VALIDATION_ERROR` 由此进表）。
   ⇒ ⇒ ⇒ 词表仍是**全仓派生**，不是手工名单。
3. **守卫**：词表含 `ROLE_FORBIDDEN` / `HTTP_403` / `VALIDATION_ERROR`（**并含** `http` 与 `ui_behavior`）。

**Expected**：新用例**先红后绿**；403 信封码从 `HTTP_403` 变 `ROLE_FORBIDDEN`（**前端按 HTTP 状态码判权限** ⇒ 不受影响）·
既有断言 `HTTP_403` 的用例**逐条更新**（e2e 权限矩阵 · rbac 审计）。

---

## Task 3 · `TODO-295` —— `verify` 的 `match` 不再恒 false（新增 `file_sha256` 列）

**What**：`content_hash` 是 **canonical 内容摘要**（去重键）⇒ ⇒ ⇒ 不能拿来比**文件字节** ⇒ ⇒ ⇒ `match` **恒 false**。

**How**：
1. **迁移** `p10_021_report_files_file_sha256`：`ADD COLUMN IF NOT EXISTS file_sha256 VARCHAR(64) NULL`（**可空** ⇒ 存量行不阻塞）。
2. ORM 加 `file_sha256: Mapped[str | None]`。
3. `store_rendered` ⇒ **渲染落盘后**用**同一份字节**算 sha256 ⇒ 与行**同事务**写入。
4. `_file_intact` ⇒ 比 `target.file_sha256`；该列为 **NULL（存量行）** ⇒ 返回 **`None`（无法校验）**，**不是 false**。
5. `ReportVerifyResponse.match` ⇒ `bool | None`（**字段集合不变** ⇒ `test_verify_endpoint_returns_verdict_only` 仍要过）。
   ⚠️ **不得**加哈希字段（用户 2026-10-08 裁决：校验结论不含任何哈希）。

**Expected**：新用例**先红后绿**（含：文件被改 ⇒ match=false · 没改 ⇒ match=true · 存量行（NULL）⇒ match=None）。

**Ruling（待记）**：`GET /{id}/hash` 的 `record_hash_digest` **仍返回 `content_hash`**（**不改**）——
它是**审计**端点、字段名是「record hash」⇒ ⇒ ⇒ 与「现场完整性校验」是**两个**语义 ⇒ ⇒ ⇒ 本批只修 verify。

---

## Task 4 · `TODO-294` —— **不改码**，闭条（写回证据）

代码事实：跨项目与真不存在的**失败项逐字相同**（`reason=SIM_STREAM_NOT_FOUND` · `detail=物流 {id} 不存在`）⇒
⇒ ⇒ **枚举向量早已守住**；**207 是「任何部分失败」的通用码** ⇒ ⇒ ⇒ **不泄露**跨项目 ⇒ ⇒ ⇒
改 404 只会**破坏 207 多状态契约**（一条跨项目 ⇒ 整批 404 ⇒ 丢掉其余条目结果）⇒ ⇒ ⇒ **不改码**，把证据写回台账。

---

## 批末 QA 闸门

- 后端四条车道**逐条列名**（默认 / PG / E2E / 视觉 · **PG 与 E2E 串行**）。
- 闸门脚本：`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` ·
  `check_sast.py` · `scan_image_vulns.py`（两个镜像）· `check_base_image_pin.py` · `check_alert_rules.sh` ·
  `check_openapi_payload_coverage.py` · `check_migration_idempotency.py`。
- 迁移 ⇒ **两库各跑一次** `alembic check`（**独立进程**）⇒ ⇒ ⇒ **直查库**。
- 前端：`typecheck` · `lint` · `vitest` ⇒ 若契约滚了 ⇒ 前端**契约产物**同步。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-YYYY-MM-DD-ruling-batch1.md`（本地 · gitignored）。
