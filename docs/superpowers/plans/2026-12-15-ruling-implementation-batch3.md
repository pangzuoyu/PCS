# 计划 · 裁决实施批 C（2026-12-15）—— `TODO-238` · ADR-0025 设备联动真跑起来

> **来源**：人裁 `docs/ce-decisions/2026-12-13-c4-decision-sheet.md` §13（`TODO-238` 裁决 **A**）
> **执行方式**：inline（`superpowers:executing-plans`）· 台账
> `.superpowers/sdd/2026-12-15-ruling-implementation-batch3/progress.md` · **TDD** · 批末走**批末 QA 闸门**。

## 全局约束（继承，不得违反）

- 台账/契约改了 ⇒ **滚产物**（`docs/openapi.json` · `docs/openapi-baseline.json` · 前端 `api.d.ts`）。
  ⚠️ **本批不改端点/响应体 ⇒ 契约零变化 ⇒ 不滚产物。**
- 迁移 ⇒ **两库各起独立进程**跑 `alembic check`（退出码 **255** = 漂移）⇒ ⇒ ⇒ **直查库**确认 revision。
  ⚠️ **本批不改 ORM ⇒ 无迁移 ⇒ 无 alembic 闸。**
- PG / E2E 车道**互斥** ⇒ 串行；入口只有 `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`。
- **不把口令写命令行**；**永不用** `Config.set_main_option('sqlalchemy.url', …)`；**绝不** `git checkout --detach`。
- **新闸的位置 = 契约**：放在**幂等探针之后、状态闸之后** ⇒ ⇒ ⇒ 既有码永远先赢 ⇒ 契约零变化。
- 批末闸门：四条车道**逐条列名**（跑没跑 + 多少 passed）· CRITICAL/HIGH 必修完。

## 断链点（本批要修的四条，实测依据见各 Task）

1. `cia_engine.propagate_to_equipment` 只认 `PipingResult` ⇒ 而设备行的 `source_module`
   只可能是 `_MODULE_DISPATCH` 的 8 个模块（**全仓无任何代码写 `source_module='PIPING'`**）
   ⇒ ⇒ ⇒ 传播**恒返回 0**。
2. cron（1 分钟增量 / 5 分钟全量）**只调 `scan_stale`** ⇒ 不调传播 ⇒ ADR-0025 的「≤5 分钟窗口」是空的。
3. `scan_attempts` **无调用方** ⇒ 「失败 3 次 ⇒ `NEED_RECALC`」永不触发。
4. `equip_list.auto_sync_enabled`（SPEC P9 §3.2.5 要求的总开关）**零消费方**。

---

## Task 1 · 共享真相源（`_MODULE_DISPATCH` 提成一张表）

**What**：新建 `app/services/equip_list/source_modules.py` ⇒ 一张 `SourceModuleSpec` 表
（`module` / `orm_cls` / `id_col` / `auto_sync`）⇒ `source_resolver` 与 CIA 引擎**共用**。

**How**：
1. `SourceModuleSpec(module, orm_cls, id_col, auto_sync)`（frozen dataclass）· 8 条：
   `PUMP/VESSEL/HEAT/PSV/CV/COOL_TOWER/PSYCHRO/OPEN_CHANNEL`。
2. ⚠️ **HEAT 的 `id_col` 修正**：`heat_id` → **`heat_exchanger_id`**
   （`HeatResult` **没有** `heat_id` 列 ⇒ 此前 `get_source_record("HEAT", …)` 抛 `AttributeError`
   ⇒ ⇒ ⇒ **HEAT 设备同步一直是坏的** ⇒ 本批顺手修好）。
3. `auto_sync`：PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER = **True**；
   PSYCHRO / OPEN_CHANNEL = **False**
   （SPEC P7 §4.3「C-16 甘醇脱水塔 **默认不自动进设备表**」+ §4.1 数据流只列 PUMP/VESSEL/HEAT/PSV/CV）。
4. `get_source_spec(module)` / `find_spec_by_record_type(record_type)`（**按类名反查** ⇒ CIA 引擎要）。
5. `source_resolver.py` 改为**派生**（`_MODULE_DISPATCH` 由真相源生成）⇒ 现有 import **不破**
   （`UnsupportedSourceModuleError` 仍从 `source_resolver` 导得）。
6. **守卫（TDD）**：每个 spec 的 `id_col` 必须**真在** ORM 类上（钉死 HEAT 那类错）；
   `auto_sync` 集合 **== SPEC §4.3 词表**。

**Expected**：新用例**先红后绿**（HEAT 那条在改代码前**红**：`AttributeError`）。

---

## Task 2 · 传播扩到 8 个模块 + `scan_attempts` **持久化**

**What**：`propagate_to_equipment` 改成**按真相源解析**（类名 → 模块 → 设备行）⇒ 不再恒 0。

**How**：
1. `find_spec_by_record_type(record_type)` ⇒ 无 ⇒ 返回 0。
2. 匹配 `EquipmentList.source_module == spec.module AND source_record_id == record_id`。
3. ⚠️ **删掉 PIPING 死路径**（`source_module='PIPING'` 全仓无人写 ⇒ 恒 0）。
4. **`scan_attempts` 持久化位置 = `audit_logs`**（ADR-0025「**零 Schema 变更**」⇒ 不加列）：
   - 每次传播**一条** `CIA_NOTIFIED` 审计：`detail.reason` = `PROPAGATED`（成功）/ `SCAN_FAILED`（失败）；
   - **连续**失败数 = 自上一条 `PROPAGATED` 之后的 `SCAN_FAILED` 条数 ⇒ **≥3** ⇒
     `actual_data_status=NEED_RECALC`（复用 P0 已有枚举值）。
   - 成功也写 `PROPAGATED` ⇒ **复位**连续计数。
5. **失败判定**：FSM 拒绝 `MARK_STALE` **且**设备不在
   {STALE / CHANGE_PENDING / CHANGED / OBSOLETE}（那些是「已经不是当前态」⇒ **空操作**，不算失败）
   ⇒ ⇒ ⇒ 只有 DRAFT / IN_APPROVAL / CHECK_REJECTED 算失败。
6. **删掉** `scan_attempts` 入参（计数归引擎自己）⇒ 既有两条用例改写成「真模块 + 连打 3 次」。

**Expected**：新用例**先红后绿**；`confirm-recalc` 端点契约**零变化**（`equipment_affected` 语义不变）。

---

## Task 3 · cron 接线（状态联动清扫）

**What**：新 `app/services/equip_list/linkage.py::sync_equipment_sources(session)` ⇒
cron 每轮把「来源状态」与「设备状态」对齐 ⇒ ADR-0025 的 ≤5 分钟窗口**有内容**。

**How**：
1. 逐模块（8）：取该模块的设备行（`source_module == M` 且 `source_record_id` 非空）⇒
   **批量**取来源状态（`get_source_sign_statuses` ⇒ ≤ 模块数条查询，**不许 N+1**）⇒ 判定：
   | 来源状态 | 设备动作 |
   |---|---|
   | `STALE` / `CHANGED` | 设备 `CHECKED` ⇒ `MARK_STALE` → `STALE` |
   | `CHANGE_PENDING` | **不动**（设备数据仍与来源一致 ⇒ 前端「同步中」标记**正确显示**） |
   | `OBSOLETE` | **不动**（FSM 里 `OBSOLETE` 是**终态** ⇒ 自动置位**不可逆** ⇒ 留 TODO） |
   | `CHECKED` | **不动**（联动**不自动恢复** ⇒ 见 Ruling R6） |
2. `app/workers/cia_tasks.py`：**5 分钟兜底 cron**（`scan_stale_full`）调它 ⇒ 窗口 ≤5 分钟（ADR-0025）。
   ⇒ 1 分钟增量 cron **不**调（窗口由兜底周期保证）。
3. **总开关**：`equip_list.auto_sync_enabled == False` ⇒ **整个清扫跳过**。
4. **守卫（TDD）**：来源 STALE ⇒ 设备变 STALE；来源 CHECKED ⇒ 设备不动；
   开关关 ⇒ 清扫不生效；**别的模块的设备行不被牵连**。

**Expected**：新用例**先红后绿**；`cia_tasks` 既有两条用例**仍绿**。

---

## Task 4 · `auto_sync_enabled` **接线**（自动同步）

**What**：SPEC P9 §3.2.5 要求的「**CHECKED 触发同步的总开关**」⇒ 接线（不是废弃）。

**How**：
1. 同一轮清扫里：来源 `CHECKED` 且模块 `auto_sync=True` 且**设备行缺失** ⇒
   `sync_from_source(...)` ⇒ **自动创建设备行**（继承批准深度，SPEC P7 §4.3）。
2. ⚠️ **只创建、不覆盖**：已有设备行的 `sign_status` **不动**
   （`sync_from_source` 的更新路径会把 `STALE` 设备拉回 `CHECKED` ⇒ **绕过人工 STALE 处置** ⇒ 禁）。
3. 逐行 `try/except` ⇒ 一条坏数据**不炸**整轮清扫（记日志继续）。
4. **守卫（TDD）**：来源 CHECKED + 无设备行 ⇒ 自动创建；`auto_sync=False` 的模块**不**创建；
   已有 `STALE` 设备行**不被拉回** `CHECKED`。

**Expected**：新用例**先红后绿**。

---

## 批末 QA 闸门

- 后端四条车道**逐条列名**（默认 / PG / E2E / 视觉 · **PG 与 E2E 串行**）。
- 闸门脚本：`check_docs_complete.sh` · `check_claude_md_gate_paths.py` · `check_claude_md_gate_semantics.py` ·
  `check_todo_ledger.py` · `check_sast.py` · `scan_image_vulns.py`（两个镜像）· `check_base_image_pin.py` ·
  `check_alert_rules.sh` · `check_openapi_payload_coverage.py` · `check_migration_idempotency.py`。
- 前端：`typecheck` · `lint` · `vitest` · 浏览器回归。
- 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch3.md`（本地 · gitignored）
  ⇒ ⇒ ⇒ **关键结论同步进 `TODOS.md`**。

---

## 裁决（**待记进台账** · 含「错则代价」）

| # | 裁决 | 错则代价 |
|---|---|---|
| R1 | 真相源放 `app/services/equip_list/source_modules.py`（services 层） | 若层规则要求 core ⇒ 搬家 |
| R2 | HEAT `id_col` = `heat_exchanger_id`（修正 `heat_id`） | 无（`heat_id` 列不存在） |
| R3 | **删掉 PIPING 死路径** | 库里若有历史 `source_module='PIPING'` 的设备行 ⇒ 不再被联动（实测全仓无写入路径） |
| R4 | `scan_attempts` 持久化在 **`audit_logs`**（零 Schema 变更） | 审计行被清理 ⇒ 连续计数失真（退化为本次计数） |
| R5 | 联动方向：来源 `STALE`/`CHANGED` ⇒ 设备 `STALE`；`CHANGE_PENDING`/`OBSOLETE` **不动** | 与 SPEC P7 §4.3「进入**相同状态**」有偏差 ⇒ 登记 TODO / SPEC 修订 |
| R6 | 联动**不自动恢复**（设备 `STALE`→`CHECKED` 不由 cron 做） | 依据 ADR-0025「按**正常状态机路径**自然回到」⇒ 设备停在 STALE 需人工处置 |
| R7 | `auto_sync_enabled` = **接线**（不是废弃） | 若产品要「默认手动」⇒ 需改默认值 + SPEC 修订 |
| R8 | 自动同步**只创建不覆盖** | 已有行的字段更新仍要手动同步 |
