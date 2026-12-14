# 计划 · 裁决实施批 B（2026-12-14）—— 矩阵闸 + 三个计数 + 七条 MINOR

> **来源**：人裁 `docs/ce-decisions/2026-12-14-open-item-rulings.md` §3（#9）· §6（#296）+
> 批 A 评审登记的 **`TODO-298`**（7 条 MINOR）。
> **执行方式**：inline（`superpowers:executing-plans`）· 台账
> `.superpowers/sdd/2026-12-14-ruling-implementation-batch2/progress.md` · **TDD** · 批末走**批末 QA 闸门**。

## 全局约束（继承，不得违反）

- 台账/契约改了 ⇒ **滚产物**（`docs/openapi.json` · `docs/openapi-baseline.json` · 前端 `api.d.ts` + `openapi.snapshot.json`）。
- 迁移 ⇒ **两库各起独立进程**跑 `alembic check`（退出码 **255** = 漂移）⇒ ⇒ ⇒ **直查库**确认 revision。
  ⚠️ **本批不改 ORM ⇒ 无迁移 ⇒ 无 alembic 闸。**
- PG / E2E 车道**互斥** ⇒ 串行；入口只有 `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`。
- **不把口令写命令行**；**永不用** `Config.set_main_option('sqlalchemy.url', …)`；**绝不** `git checkout --detach`。
- **新闸的位置 = 契约**：放在**幂等探针之后、状态闸之后** ⇒ ⇒ ⇒ 既有码永远先赢 ⇒ 契约零变化。
- 批末闸门：四条车道**逐条列名**（跑没跑 + 多少 passed）· CRITICAL/HIGH 必修完。

---

## Task 1 · `TODO-291` #9 —— 签署矩阵的 `doc_type` / `version_purpose` 不再是死词表

**What**：矩阵这两列**只被回显** ⇒ 「矩阵按版本目的选步骤」在实现里是空的 ⇒ 裁决 = **在闸里比对**，不匹配 ⇒ **409**。

**止损点（已跑，结论入台账）**：存量比对脚本（只读 · 口令只从 `.env` 读）跑开发库 ⇒
**交付物 0 行 · 矩阵 2 张 · `version_purpose` 不匹配 0 · `deliverable_type != doc_type` 0 · 未绑定 0**
⇒ ⇒ ⇒ 严格闸**不打断任何现有数据**。

**How**：
1. `app/services/deliverable/issue.py` 新增 `_assert_matrix_scope(db, *, deliverable)`：
   - 取 `SignatureMatrix` 行 ⇒ `matrix.doc_type != deliverable.deliverable_type`
     ⇒ 409 **`DELIVERABLE_MATRIX_TYPE_MISMATCH`**；
   - `matrix.version_purpose` ∉ **`VersionPurpose` 13 值词表**（`app/schemas/deliverable_write.py`）
     ⇒ 409 **`DELIVERABLE_MATRIX_PURPOSE_INVALID``**（词表外 = 不是「版本目的」= 这张矩阵不服务于版本签发）。
2. **位置**：**版本目的闸之后**（即幂等探针 → 状态闸 → 版本目的闸 → **本闸**）⇒ ⇒ ⇒ 既有码永远先赢。
3. **守卫（TDD）**：
   - `doc_type` 不匹配 ⇒ 409 + 码 `DELIVERABLE_MATRIX_TYPE_MISMATCH`；
   - 矩阵 `version_purpose='PUBLISHED'`（词表外）⇒ 409 + 码 `DELIVERABLE_MATRIX_PURPOSE_INVALID`；
   - **既有码优先**：矩阵不匹配 **且** 同目的重复签发 ⇒ 仍 `DELIVERABLE_ALREADY_ISSUED`（幂等探针先赢）；
   - 既有 fixture（`doc_type=CALCULATION_BOOK` == `deliverable_type` · `version_purpose=ISSUED_FOR_CONSTRUCTION` ∈ 词表）⇒ **既有用例全绿**。

**Expected**：新用例**先红后绿**；`issue` 的**既有行为零变化**（除新闸命中的两处 409）。

**Ruling（待记）**：**不比**「矩阵的 `version_purpose` == 本次请求的 `version_purpose`」——
既有契约 `test_second_purpose_gets_rev_two`（同一交付物换目的 ⇒ rev 递增）**要求**换目的合法
⇒ ⇒ ⇒ 严格相等 = **把合法流程拦死**（裁决自己写的「错则代价」）⇒ ⇒ ⇒ 改成「矩阵声明的目的必须是真目的」。

---

## Task 2 · `TODO-296` —— 导入结果**三个计数全显示**（零值也显示）

**What**：后端 `StreamImportResult` 已有 `committed_count` / `unreliable_count` / `skipped_count`
⇒ ⇒ ⇒ 前端**只显示**了 `committed_count` ⇒ 另两个数**用户看不到**。

**How**（**纯前端 · 零契约改动**）：
1. `pcs-frontend/src/pages/sim/ImportWizardPage.tsx` ⇒ 结果区显示**三个计数**（**零值也显示**），
   **非零**项高亮（成功=绿 · 不可靠=橙 · 跳过=灰）。
2. `handleConfirm` 存**整个** `StreamImportResult`（不是只存 `committed_count`）⇒ ⇒ ⇒ 三个数都有。
3. **守卫（TDD · vitest）**：三个计数**都渲染**（含 0）· 非零项带强调样式标记。

**Expected**：新用例**先红后绿**；契约**零变化** ⇒ 不滚 `api.d.ts`。

---

## Task 3 · `TODO-298` —— 批 A 评审的 **7 条 MINOR**（M-5 本批已完）

**How（按依赖序）**：
1. **M-7**：两个批量端点的 404 在 OpenAPI 里**登记 `model`**（`StreamBatchSubmitResponse` /
   `EquipListBulkSyncResponse`）⇒ ⇒ ⇒ 契约生成器拿得到 404 体 ⇒ ⇒ ⇒ **滚 `openapi.json` +
   `openapi-baseline.json` + 前端 `api.d.ts` / `openapi.snapshot.json`**。
2. **M-1**：`stream_batch.py` 的 `response.status_code = 404` ⇒ 改 `status.HTTP_404_NOT_FOUND`
   （与 `equip_list.py` 同写法）⇒ 纯风格 · 无行为差。
3. **M-6**（前端）：mock 的 404 体**按新契约**做 ajv 校验（`tests/mocks/handlers.test.ts` 加一条）⇒
   ⇒ ⇒ 404 分支**有机器校验**（此前 404 无 content schema ⇒ 无从校验）。
4. **M-2**（前端）：`src/api/stream.ts` 的形状守卫**抛裸 `Error`** ⇒ 页面渲染成 `HTTP_500：批量提交校对失败`
   ⇒ ⇒ ⇒ 改为**带上信封**（`code` / `message` 透传）⇒ 页面显示**真码真消息**，不再编 `HTTP_500`。
5. **M-3**（后端）：`meta_service._scan_error_codes` 的 `raise HTTPException` 分支**处理 f-string**
   （与 `PcsError` 分支同质量）⇒ `HTTP_422` 的 message 不再是空串。
6. **M-4**（后端）：**同码多处**的 message 选择**确定性**：众数优先 → 同频取字典序最小
   ⇒ ⇒ ⇒ 不再依赖 `glob` 顺序（现状：同长时取「先扫到的」⇒ 不确定）。

**Expected**：每条**先红后绿**；契约产物与 `api.d.ts` **同步滚**（⇒ 前端 `api:check` 绿）。

---

## 批末 QA 闸门

- 后端四条车道**逐条列名**（默认 / PG / E2E / 视觉 · **PG 与 E2E 串行**）。
- 闸门脚本：`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` ·
  `check_todo_ledger.py` · `check_sast.py` · `scan_image_vulns.py`（两个镜像）· `check_base_image_pin.py` ·
  `check_alert_rules.sh` · `check_openapi_payload_coverage.py` · `check_migration_idempotency.py`。
- 前端：`typecheck` · `lint` · `vitest` · `npm run api:check`（契约漂移）· 浏览器回归。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-14-ruling-batch2.md`（本地 · gitignored）
  ⇒ ⇒ ⇒ **关键结论同步进 `TODOS.md`**。
