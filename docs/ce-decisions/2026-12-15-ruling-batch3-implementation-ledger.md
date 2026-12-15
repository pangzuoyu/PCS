# SDD ledger — plan: docs/superpowers/plans/2026-12-15-ruling-implementation-batch3.md

Plan: `docs/superpowers/plans/2026-12-15-ruling-implementation-batch3.md`（`TODO-238` · 裁决 A）
Spec/权威：ADR-0025（accepted）· SPEC P7 §4.3（设备同步触发规则）· SPEC P9 §3.2.5（系统参数）
· C4 裁决表 §13（`docs/ce-decisions/2026-12-13-c4-decision-sheet.md`）

## Pre-flight · 共享接口扫描

| 任务对 | 生产方 | 消费方 | 冲突？ |
|---|---|---|---|
| 1 → 2,3,4 | `app/services/equip_list/source_modules.py`（`SourceModuleSpec` / `get_source_spec` / `find_spec_by_record_type`） | Task 2（传播解析）· Task 3（逐模块清扫）· Task 4（自动同步判定） | 无 —— 消费方全部按 Task 1 的 Produces 写 |
| 2 → 3 | `CIAEngine.propagate_to_equipment(record_type, record_id)`（8 模块 · 审计计次） | Task 3 清扫对每条陈旧来源调它 | 无 |
| 3 → 4 | `app/services/equip_list/linkage.py::sync_equipment_sources`（一轮清扫） | Task 4 的自动创建**并入同一轮** | 无 —— 同一模块同一函数 |

⇒ 无冲突 ⇒ 无需任务前裁决。

## 计划内裁决（实现时逐条落账，见最终消息「Rulings I made」）

R1 真相源位置 · R2 HEAT id_col 修正 · R3 删 PIPING 死路径 · R4 `scan_attempts` 持久化在 `audit_logs`
· R5 联动方向 · R6 联动不自动恢复 · R7 `auto_sync_enabled` 接线 · R8 自动同步只创建不覆盖

## 任务

（待填）
Task 1: complete (commits 78724af..5faa7a6, tests: bash -lc 'cd pcs-backend && uv run pytest tests/services/equip_list tests/api/v1/test_equip_list.py tests/api/v1/test_equip_list_access.py tests/api/v1/test_equip_list_query_params.py tests/api/v1/test_equip_list_status_vocab.py tests/services/heat -q' → 163 passed, 4 skipped, 11 warnings in 23.05s)
Task 2: complete (commits 5faa7a6..034d5d8, tests: bash -lc 'cd pcs-backend && uv run pytest tests/test_cia.py tests/services/test_cia_propagation.py tests/services/test_cia_equipment_propagation.py tests/test_change_impact.py tests/services/equip_list -q' → 69 passed, 4 skipped, 11 warnings in 8.31s)

### Task 1 · Ruling

- Ruling: 真相源落 `app/services/equip_list/source_modules.py`（services 层）—— 设备联动与来源解析
  同属 services ⇒ 无跨层依赖 ⇒ 错则代价：搬一次文件 + 改 import。
- Ruling: `HEAT` 的 `id_col` 修正为 `heat_exchanger_id` —— `HeatResult` 无 `heat_id` 列
  （`heat_id` 只是 API 路径参数名）⇒ HEAT 设备同步此前**恒抛 AttributeError** ⇒ 错则代价：无。

### Task 2 · Ruling

- Ruling: 失败计数持久化在 `audit_logs`，且**每行携带单调 `seq`**（不靠 `occurred_at` 排序）——
  同一事务内 `now()` 相同（PG 事务时间戳 / SQLite 秒级）⇒ 排序不可靠 ⇒ 错则代价：
  连续计数在同事务内多次失败时可能算错（用 `seq` 即免疫）。
- Ruling: 「设备已在 STALE/CHANGE_PENDING/CHANGED/OBSOLETE」= **空操作**（不算失败、不写审计）
  —— 设备已不在当前态，无需处置 ⇒ 错则代价：稳态下不写审计 ⇒ 事后查不到「扫过但没动」。
- Ruling: 稳态（无失败）**零审计行**；只在「失败」或「有未复位失败时的成功」写行
  —— 否则 5 分钟一档 × N 台 ⇒ 审计表暴涨 ⇒ 错则代价：一次失败 episode 最多 3 行。
- Ruling: `scan_attempts` 入参删除（计数归引擎自己）—— 旧入参无调用方 ⇒ 错则代价：无。

### Task 3 · Ruling

- Ruling: **`equip_list.auto_sync_enabled` 只闸「自动同步（创建）」，不闸状态联动清扫**
  （⚠️ **偏离计划 item 3**）—— SPEC P9 §3.2.5 该开关是「**CHECKED 触发同步**的总开关」，
  而状态联动是 **STALE 驱动**的；SPEC P7 §4.3 把「自动同步」与「状态联动」列成**两行**
  ⇒ ⇒ ⇒ 错则代价：关掉该开关的用户仍会看到设备被标 STALE（数据完整性联动不受开关影响）。
- Ruling: 清扫**只处理 CHECKED 的设备行**（DRAFT 等不碰、**不计失败**）—— 计划的动作列写
  「设备 CHECKED ⇒ MARK_STALE」；否则每 15 分钟（3 档）就把 DRAFT 设备打成 NEED_RECALC
  ⇒ ⇒ ⇒ 错则代价：DRAFT 设备不会被自动标 STALE（只能人工处置）。
- Ruling: 清扫**一次**取回全部设备行（1 条 SQL）+ 按模块批量取来源状态（≤8 条）
  —— 比「逐模块各查一次」更省 ⇒ 错则代价：无。
Task 3: complete (commits 034d5d8..d65cc7c, tests: bash -lc 'cd pcs-backend && uv run pytest tests/test_cia_tasks.py tests/services/equip_list/test_linkage.py tests/test_cia.py tests/services/test_cia_equipment_propagation.py tests/workers -q' → 99 passed, 8 warnings in 10.51s)

### Task 4 · Ruling

- Ruling: 「设备行缺失」必须查**两种键** —— `(source_module, source_record_id)` **和**
  `(project_id, tag_number)` —— 因为 `sync_from_source` 的 upsert 键是**后者** ⇒ 只查前者
  会漏掉「人工建过同位号设备」⇒ 那一次同步会把人工设备行的来源**改写掉**
  ⇒ ⇒ ⇒ 错则代价：人工设备行的来源被自动同步覆盖。
- Ruling: `SourceModuleSpec` 增 `source_service` 字段（写在**真相源**里，不另抄一张表）
  —— `equipment_list.source_service` 的取值必须与 SPEC V1.4 §3.2.1 一致
  ⇒ ⇒ ⇒ 错则代价：无（值错 ⇒ 设备行来源服务名错 ⇒ 已用 `test_source_modules.py` 守卫）。
- Ruling: 来源**无 `tag_number`** ⇒ **跳过**（不建、不算失败、不炸）—— `tag_number` 是
  `sync_from_source` 的 upsert 键 ⇒ 无位号**建不出**设备行 ⇒ ⇒ ⇒ 错则代价：无位号的
  CHECKED 来源不进设备表（与 V1.4 一致）。
- Ruling: 开关值**容错收窄** —— JSONB 可能是 bool / 字符串 `"false"` / 数字
  ⇒ 统一收窄成 bool；**键不存在 ⇒ True**（SPEC P9 §3.2.5 默认「启用」）
  ⇒ ⇒ ⇒ 错则代价：若产品要「默认手动」⇒ 需改 default + 登记 SPEC 修订。
- Ruling: 自动创建排在**联动之后**、读来源失败与单行创建失败**各带一层** `try/except`
  —— 一条坏数据不炸整轮（计划 item 3）⇒ ⇒ ⇒ 错则代价：一个模块的来源读失败会跳过
  该模块本轮的自动创建（状态联动不受影响）。
Task 4: complete (commits d65cc7c..1740039, tests: bash -lc 'cd pcs-backend && uv run pytest tests/services/equip_list/test_auto_sync.py tests/services/equip_list/test_linkage.py tests/services/equip_list/test_source_modules.py tests/test_cia.py tests/test_cia_tasks.py tests/services/test_cia_equipment_propagation.py -q' → 63 passed, 3 warnings in 6.16s)

### 批末自检（评审在跑时）· 自采发现

- Finding（自采 · **待修复轮**）: 联动过程抛**非预期异常**时被 `propagate_equipment_rows`
  吞掉（记日志后 `continue`）⇒ **不写失败审计** ⇒ ⇒ ⇒ 而清扫路径**只选 CHECKED 的设备行**
  ⇒ ⇒ ⇒ 状态机不会拒绝 ⇒ ⇒ ⇒ **唯一能产生「扫描失败」的场合就是异常**
  ⇒ ⇒ ⇒ ADR-0025「扫描失败 3 次 ⇒ NEED_RECALC」在**生产的清扫路径上永不触发**。
  守卫（**RED 已看到**）：`test_联动抛非预期异常_算扫描失败_连续三次置NEED_RECALC`
  ⇒ 1 failed / 8 passed。

### Final review（整支 · 78724af4..17400393 · reviewer `a304ecaa8c28c760d`）

评审结论：**With fixes**（1 Critical + 8 Important + 8 Minor + 6 declined）。

#### 重新分级（按「合进去用户拿到什么」，不按评审标签）

| 编号 | 评审标签 | 我的判定 | 理由 |
|---|---|---|---|
| C1 异常被吞 ⇒ 升级路径不可达 | Critical | **修** | ADR-0025 硬要求；且台账/buglog 已声称「已修」⇒ 假绿 |
| I1 VESSEL `source_service` 与 SPEC P7 §4.3 冲突 | Important | **修** | 该列**存在的目的**就是区分 VESSEL 子服务 ⇒ 写通用值 = 把字段废掉 |
| I2 「只创建不覆盖」有 TOCTOU 窗口 | Important | **修** | 错则代价正是「绕过人工 STALE 处置」 |
| I3 逐行 except 不回滚 ⇒ 一条坏数据炸整轮 | Important | **修** | 直接违反计划 item 3 |
| I4 `sync_from_source` 在清扫事务中途自己 commit | Important | **修**（被迫） | I2/I3 的 savepoint 要求 `commit=False` ⇒ ⇒ ⇒ 顺带解决「一轮 = 一个事务」 |
| I5 无界 `IN (...)` 不分块 | Important | **修** | 设备量上来整轮炸 |
| I6 cron 可重叠 + 清扫无锁 + `seq` 可撞 | Important | **部分修** | 清扫入口取全局 advisory lock ⇒ 两轮串行 ⇒ `seq` 不撞；「cron 改 `unique=True`」**不改**（改调度配置影响面更大 ⇒ 登记 TODO） |
| I7 「+ 告警」没实现 | Important | **部分修** | 落 `logger.warning`（运维可见）；**真正的通知通道未接** ⇒ 登记 TODO |
| I8 SPEC P7 §4.3 三处偏差未登记 | Important | **修** | 批末写进 `TODOS.md`（TODO-301/302/303 + 新增） |
| M1 NOOP 复位失败计数 / M2 `REVERSAL_PENDING` 算失败 / M4 覆盖缺口 / M5 mock 型断言 / M7 JSONB null / M8 `propagate_to_equipment` 死路径 | Minor | **deferred** | 台账登记 |
| M3 审计行按 `occurred_at` 排序（flaky） | Minor | **修** | 本批**自己新写**的测试 ⇒ 自己造成的 flaky ⇒ 自己的 mess |
| M6 文档引用「SPEC P9 §3.2.5」不准 | Minor | **修** | 本批**自己新写**的引用 ⇒ 改成真实出处 |

#### 修复轮（ONE pass）

- Final: fixed C1 联动异常被吞 ⇒ 异常记 `FAILED`（照常写失败审计）+ 审计写入逐行 try
  —— `test_联动抛非预期异常_算扫描失败_连续三次置NEED_RECALC` RED→GREEN，suite 91 passed
- Final: fixed I2 只创建不覆盖（TOCTOU）—— `sync_from_source(create_only=True)` 锁内复查
  ⇒ 已有行**原样返回 None** —— `test_create_only_已有设备行_不覆盖不拉回` RED→GREEN
- Final: fixed I3 一条坏数据炸整轮 —— 逐行 `session.begin_nested()` savepoint
  —— `test_清扫遇坏数据_不炸整轮_其余照常创建` RED→GREEN
- Final: fixed I1 VESSEL 子服务 —— sizing 6 列 ⇒ `source_service=two_phase_separator_sizing_service`
  —— `test_VESSEL_sizing子服务_source_service取专用名` RED→GREEN
- Final: fixed I5 `IN (...)` 分块 —— `get_source_sign_statuses` 按 500/批切
  —— `test_大批id_分块查询_结果仍完整` RED→GREEN
- Final: fixed I6 清扫重叠 —— 清扫入口取全局 advisory lock
  —— `test_清扫取全局锁_两轮不重叠` RED→GREEN
- Final: fixed I7 告警 —— 达阈值记 WARNING 日志
  —— `test_连续失败三次_记告警日志` RED→GREEN
- Final: fixed M3 审计行排序 —— 按 `detail_json.seq` 排（不按 `occurred_at`）
- Final: fixed M6 文档引用 —— 「SPEC P9 §3.2.5」⇒ `docs/PCS-PLAN-P9B-3-系统参数与SIM物流前端.md`
- Final: fixed I4 一轮 = 一个事务 —— 清扫内 `commit=False`（由调用方统一提交）

#### Final: minor (deferred)

- Final: minor (deferred): M1 · NOOP（设备已在 STALE/CHANGE_PENDING/CHANGED/OBSOLETE）也写
  `PROPAGATED` ⇒ 会复位未复位的失败 streak —— 清扫路径只选 `CHECKED` 行 ⇒ 实际难触发
- Final: minor (deferred): M2 · `REVERSAL_PENDING` 不在 `_DEVICE_NOT_CURRENT_STATES`
  ⇒ 会被记成扫描失败（清扫路径选不到它）
- Final: minor (deferred): M4 · 覆盖缺口（多模块同位号、来源无 `tag_number`、中途 commit、
  `source_service` 取值、`get_source_sign_statuses` 分块边界）
- Final: minor (deferred): M5 · `test_full_runs_equipment_linkage` 只断言 mock 被调用
- Final: minor (deferred): M7 · `_auto_sync_enabled` 对 JSONB `null` 也回落「启用」
- Final: minor (deferred): M8 · `propagate_to_equipment` 在生产上仍是死路径
  （`change_impact.py` 只放行 `PipingResult`）⇒ 契约不变（计划内），登记 TODO
- Final: minor (deferred): I6 余项 · cron 仍 `unique=False`（改调度配置影响面更大 ⇒ 登记 TODO）

#### Final: Ruling（评审「Declined to judge」项 ⇒ 我的裁决）

- Final: Ruling: 前端「同步中」标记语义 —— 本批**无前端改动** ⇒ 不判
  —— 用户拿到的是：设备行状态与来源状态的**后端事实**已对齐，前端标记语义沿用既有实现
  —— 错则代价：前端「同步中」标记可能仍按旧口径渲染（前端批处理）
- Final: Ruling: `scan_stale` / `_load_record` 仍只覆盖 `PipingResult` ⇒ 8 个来源模块
  **不会**被哈希扫描自动标 STALE ⇒ 联动的现实触发源只有 API 变更生命周期
  —— **先前既有**，不在本批 4 条断链点内 ⇒ 不在本批修 ⇒ 登记 TODO（限定「窗口有内容」的边界）
  —— 错则代价：来源记录若只经由「哈希变化」变陈旧 ⇒ 设备行不会跟着变 ⇒ 窗口名义存在
- Final: Ruling: 手动同步端点的 UPDATE 语义 —— **先前既有**，不在本 diff ⇒ 不动
- Final: Ruling: 自动同步默认开/关 —— 产品裁决（SPEC P7-OPEN-004 仍「待确认」）
  ⇒ 本批按 SPEC 默认「启用」⇒ 错则代价：默认开 ⇒ 用户可能没预期设备行自动出现
- Final: Ruling: 批末 QA 闸门 —— 不在评审范围 ⇒ 走批末闸门流程（车道逐条列名）
- Final: Ruling: `actual_data_status=NEED_RECALC` 的前端/接口呈现 —— **先前既有** ⇒ 不动
