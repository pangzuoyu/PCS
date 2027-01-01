# anatomy.md

> Auto-maintained by OpenWolf. Last scanned: 2027-01-01T13:03:02.359Z
> Files: 2581 tracked | Anatomy hits: 0 | Misses: 0

## ./

- `.gitattributes` — Git attributes (~43 tok)
- `.gitignore` — Git ignore rules (~296 tok)
- `CHANGELOG.md` — PCS Project Changelog (~19752 tok)
- `CLAUDE.md` — OpenWolf (~3095 tok)
- `CONCEPTS.md` — Concepts (~2240 tok)
- `CONTEXT.md` — PCS（工艺专用综合计算软件） (~1524 tok)
- `docker-compose.yml` — Docker Compose services (~4865 tok)
- `NOTICE` (~156 tok)
- `pcs-p5-start-baseline.txt` — PCS P5 启动基线快照（2026-09-16） (~371 tok)
- `README.md` — Project documentation (~2831 tok)
- `THIRD_PARTY_NOTICES.md` — 第三方依赖声明 (~829 tok)
- `TODOS.md` — TODOS.md — PCS 延后工作清单 (~46215 tok)

## .claude/rules/

- `openwolf.md` (~265 tok)

## .claude/worktrees/s4-0-events/

- `CLAUDE.md` — OpenWolf (~286 tok)

## .claude/worktrees/s4-0-events/.superpowers/sdd/sprint4-plan-2026-10-05/

- `progress.md` — SDD ledger — plan: docs/sprint4-plan-2026-10-05.md (~3137 tok)

## .claude/worktrees/s4-0-events/docs/

- `PCS-NOTE-SPEC-3.2.4-电机功率规则修订-2026-10-06.md` — PCS-NOTE — SPEC §3.2.4(2) 电机额定功率判定规则修订 (~1040 tok)
- `PCS-NOTE-SPEC-3.2.4(3)-结论档数修订-2026-10-06.md` — PCS-NOTE — SPEC §3.2.4(3) 结论档数修订（3 档 → 4 档，新增「不可判」） (~691 tok)
- `PCS-SIGN-T5-2026-10-05.md` — T5 综合能耗验收 — 正式封版 (2026-10-05) (~2017 tok)
- `sprint4-plan-2026-10-05.md` — Sprint 4 计划：供应商数据闭环 + 事件骨架 + 真实算例验收 (2026-10-05) (~3331 tok)

## .claude/worktrees/s4-0-events/docs/ce-code-review/20261006-sprint4/

- `metadata.json` (~957 tok)

## .claude/worktrees/s4-0-events/pcs-backend/

- `.bench_report.py` (~131 tok)

## .claude/worktrees/s4-0-events/pcs-backend/alembic/versions/

- `p7_s4_001_event_idempotency.py` — p7_s4_001: event_idempotency 表（事件幂等凭据 / D4 裁决 4A 落地前置）. (~521 tok)
- `p7_s4_002_actual_data_jsonb.py` — p7_s4_002: equipment_list.actual_data_json (供应商实测值本体). (~333 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/api/v1/

- `__init__.py` (~1443 tok)
- `supplier.py` — 供应商实际数据录入 API (P7 Sprint 4 S4-1 / ADR-0025). (~2480 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/core/

- `events.py` — 事件骨架 — emit_event / register_listener / 幂等去重。 (~1711 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/schemas/

- `supplier.py` — 供应商实际数据录入 API schemas (P7 Sprint 4 S4-1 / ADR-0025). (~1080 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/services/

- `cia_engine.py` — CIA 变更影响分析引擎（Sprint 3）。 (~4767 tok)
- `events.py` — 事件骨架 — emit_event / register_listener / 幂等去重。 (~3040 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/services/equip_list/

- `pump_design_data.py` — 泵设计参数（P7 Sprint 4 · S4-2 设计值缺口收口）. (~1878 tok)

## .claude/worktrees/s4-0-events/pcs-backend/app/services/supplier/

- `__init__.py` — 供应商侧服务（P7 Sprint 4）。 (~97 tok)
- `actual_data_service.py` — 供应商实际数据录入（手动）— P7 Sprint 4 S4-1 / ADR-0025. (~1101 tok)
- `confirmation_service.py` — 供应商核算与更新流程 (P7 Sprint 4 Task S4-3 / SPEC V1.4 §3.2.4(4)(5)(6)). (~1882 tok)
- `deviation_report.py` — 偏差报告组装 + 确认门禁 + 导出 (P7 Sprint 4 S4-2 / SPEC V1.4 §3.2.4). (~3899 tok)
- `deviation_service.py` — 供应商偏差判定引擎 (P7 Sprint 4 S4-2 / SPEC V1.4 §3.2.4(2)). (~2901 tok)
- `excel_import_service.py` — 供应商实际数据 Excel 批量导入 — P7 Sprint 4 S4-1. (~1384 tok)

## .claude/worktrees/s4-0-events/pcs-backend/scripts/

- `_tmp_base_probe.py` — 临时探查: 基础设计表数据质量 (不入 git, 用完即删). (~455 tok)
- `_tmp_cerebrum.py` — 把本次 fix pass 学到的 pytest 坑与裁决写进 cerebrum Do-Not-Repeat。 (~447 tok)
- `_tmp_check10.py` — 临时：验证 #10 的测试可失败（撤掉 savepoint 包裹 -> 跑 -> 还原）. (~289 tok)
- `_tmp_check9.py` — 临时：#9 的 RED 测试 —— 转移中途失败不得把半应用状态提交。 (~595 tok)
- `_tmp_detailed_probe.py` — 临时探查: 详细设计表列结构 (不入 git, 用完即删). (~220 tok)
- `_tmp_falsifiability_check.py` — 临时：验证 #22 的 AST 守卫确实可失败（注入 → 跑 → 还原）. (~384 tok)
- `_tmp_fix_spec11.py` — #11: SPEC 公开 API 表的供应商数据面端点路径与实际发布不一致 —— 登记修订。 (~591 tok)
- `_tmp_fix_stale_gap.py` — One-shot: 修正被本分支自己推翻的「设计值无写入方」过期注释（审查 #18）. (~773 tok)
- `_tmp_fix_uispec.py` — 不可判**\n" (~432 tok)
- `_tmp_pump_ratio_probe.py` — 临时探查: 机泵选型两张表的轴功率/电机功率关系 (不入 git, 用完即删). (~424 tok)
- `_tmp_reg2.py` — 登记: 测试编码缺陷的判据 + buglog 重号导致 max+1 算错号。 (~467 tok)
- `check_migration_idempotency.py` — 检查 alembic migrations 是否用 if_exists / if_not_exists (F-P3-002 fix). (~778 tok)
- `p7_open_012_t5_r1_verification.py` — P7 Sprint 2 T5 ≤2% 验收脚本（示例加氢 XLS R1 重算对比）。 (~7056 tok)
- `p7_s4_003_seed_pump_design.py` — 把泵设计参数写入 `EquipmentList.design_parameters_json`（P7 Sprint 4 S4-2 配套）. (~1573 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/

- `test_cia_event_decoupling.py` — CIAEngine 3 处直调 state_machine 改走事件触发 (P7 Sprint 4 S4-0 Step 5). (~2281 tok)
- `test_errors.py` — 全局异常信封测试：404 / 405 / 422 均走 ErrorResponse 信封（code/trace_id 字段断言）。 (~512 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/api/v1/

- `test_actual_data_confirmation_api.py` — 核算与更新流程 API (P7 Sprint 4 Task S4-3). (~2526 tok)
- `test_deviation_report_api.py` — 偏差报告 API (P7 Sprint 4 Task S4-2). (~1592 tok)
- `test_supplier_actual_data_api.py` — 供应商实际数据录入 API — 手工 UI 路径 (P7 Sprint 4 Task S4-1). (~2024 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/core/

- `test_events.py` — 事件骨架 emit_event / listener / 幂等去重 (P7 Sprint 4 Task S4-0). (~2425 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/scripts/

- `test_t5_case4_gas_media.py` — T5 Case 4 扩类 — 氮气 / 净化压缩空气 / 低温余热走真实子表 (P7 Sprint 4 Task S4-4). (~1197 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/services/equip_list/

- `test_pump_design_data.py` — 泵设计参数接线 (P7 Sprint 4 · S4-2 设计值缺口收口). (~2724 tok)

## .claude/worktrees/s4-0-events/pcs-backend/tests/services/supplier/

- `test_actual_data_service.py` — 供应商实际数据录入 — 手工 UI 路径 (P7 Sprint 4 Task S4-1). (~1788 tok)
- `test_confirmation_service.py` — 供应商核算与更新流程 (P7 Sprint 4 Task S4-3 / SPEC V1.4 §3.2.4(4)(5)(6)). (~4738 tok)
- `test_deviation_report.py` — 偏差报告组装 + 确认门禁 + 导出 (P7 Sprint 4 Task S4-2). (~3230 tok)
- `test_deviation_service.py` — 供应商偏差报告引擎 (P7 Sprint 4 Task S4-2 / SPEC V1.4 §3.2.4). (~1946 tok)
- `test_error_code_registry.py` — 供应商域错误码必须出现在 meta 错误码注册表里（审查 #4）. (~410 tok)
- `test_motor_tier_rule.py` — 电机功率判定改为「对轴功率卡分档下限」 (P7 Sprint 4 S4-2 规则修订). (~1331 tok)

## .code-review-graph/

- `.gitignore` — Git ignore rules (~38 tok)

## .git/

- `COMMIT_MSG_077.txt` (~366 tok)
- `COMMIT_MSG_078.txt` (~425 tok)
- `COMMIT_MSG_080_087.txt` (~1306 tok)
- `COMMIT_MSG_080.txt` (~728 tok)
- `COMMIT_MSG_084.txt` (~539 tok)
- `COMMIT_MSG_087.txt` (~535 tok)
- `COMMIT_MSG_FIX1.txt` (~316 tok)
- `COMMIT_MSG_T1_PLAN.txt` (~135 tok)
- `COMMIT_MSG_T1.txt` (~353 tok)
- `COMMIT_MSG_T2.txt` (~228 tok)
- `COMMIT_MSG_T2T3.txt` (~247 tok)
- `COMMIT_MSG_T3.txt` (~310 tok)
- `COMMIT_MSG_T4.txt` (~319 tok)
- `COMMIT_MSG_T5.txt` (~335 tok)

## .githooks/

- `pre-commit` — A-08 G-08 OpenAPI 契约自动化门禁（pre-commit hook） (~452 tok)
- `README.md` — Project documentation (~590 tok)

## .github/workflows/

- `check-api-drift.yml` — F-P3-002 集成: check-api-drift.sh + check_migration_idempotency.sh CI (~1832 tok)

## .gstack/

- `alembic_check_one_db.py` — 单库 alembic 核验（**一库一进程** · 口令不出现在命令行）。 (~184 tok)
- `browse-audit.jsonl` (~37227 tok)
- `browse.json` (~66 tok)
- `qa_e2e_arq_chain.py` — QA：P8 真实异步链路端到端（Redis + ARQ worker 都真跑）。 (~1295 tok)
- `qa_e2e_failure_injection.py` — QA：ARQ **失败注入**（TODO-016 剩下的 DLQ 部分）。 (~1727 tok)
- `qa_e2e_fixed_types.py` — QA：固定 10 类报表的**真实异步链路**（Redis + ARQ worker）。 (~1282 tok)
- `qa_failure_worker.py` — QA 专用 worker：只为失败注入验一个「必然失败」的任务函数。 (~177 tok)
- `qa_filter_group_roundtrip.py` — QA 临时：过滤条件组在真后端的往返保真（TODO-060 的端到端证明）。 (~1066 tok)
- `qa_report_builder_chain.py` — QA：P8 b10–b12 / c6 主链端到端验证（临时脚本，跑完即弃）。 (~1180 tok)
- `qa_role_compare.py` — QA 临时：对比不同角色对 report-builder 端点的可见性。 (~304 tok)
- `qa_seed_project.py` — QA 前置：种一个项目 + 两条设备行，打印 project_id。 (~534 tok)
- `scan-p6-6a-6-spec-v12-candidates.md` — P6-6A-6 SPEC V1.12 修订前置扫描报告 (~1549 tok)
- `spec-v12-implementer-report.md` — P6-6A-6 SPEC V1.12 修订实施报告 (~662 tok)
- `spec-v12-review-report.md` — V1.12 wording-only micro-revision 评审报告 (~508 tok)

## .gstack/qa-reports/

- `_dashboard-snapshot.txt` — - BEGIN UNTRUSTED EXTERNAL CONTENT (source: http://localhost:5173/) --- (~536 tok)
- `qa-report-pcs-backend-2026-10-13-arq-chain.md` — QA 报告：P8 异步链路真跑（Redis + ARQ worker） (~774 tok)
- `qa-report-pcs-backend-2026-11-24-p10c-t0.md` — QA 报告 · P10-C · T0（容器侧车道锁 + 部署前置清单）· 2026-11-24 (~861 tok)
- `qa-report-pcs-backend-2026-11-24-p10c-t1.md` — QA 报告 · P10-C · T1（exporters · 状态页 · 监控栈 · 备份演练）· 2026-11-24 (~1433 tok)
- `qa-report-pcs-backend-2026-11-30-p10c-image.md` — QA 报告 · TODO-212 生产镜像真机验证 · 2026-11-30（补 · canonical 重建） (~1402 tok)
- `qa-report-pcs-backend-2026-12-01-p10f-f4.md` — QA 报告 —— PCS 后端 + 前端 · P10-F「F4 批（生产就绪 · 技术项）」 (~1123 tok)
- `qa-report-pcs-backend-2026-12-01-p10f-f5.md` — QA 报告 —— PCS 后端 + 前端 · P10-F「F5 批（生产就绪 · 运维项）」 (~594 tok)
- `qa-report-pcs-backend-2026-12-01-p10f-f6.md` — QA 报告 —— PCS 后端 + 前端 · P10-F「F6 批（生产就绪 · 收口）」 (~694 tok)
- `qa-report-pcs-backend-2026-12-01-todo-cleanup-1.md` — QA 报告 —— PCS 后端 + 前端 · **TODO 清理批 1**（2026-12-01） (~734 tok)
- `qa-report-pcs-backend-2026-12-01-todo-cleanup-2.md` — QA 报告 —— PCS 后端 + 前端 · **TODO 清理批 2**（2026-12-01） (~464 tok)
- `qa-report-pcs-backend-2026-12-01-todo217.md` — QA 报告 · TODO-217 台账一致性 · 2026-12-01 (~633 tok)
- `qa-report-pcs-backend-2026-12-01-todo218.md` — QA 报告 · TODO-218 归档判据改成「唯一判据」· 2026-12-01 (~678 tok)
- `qa-report-pcs-backend-2026-12-02-todo-227.md` — QA 报告 —— PCS 后端 · TODO-227 闭合批 (~745 tok)
- `qa-report-pcs-backend-2026-12-02-todo-cleanup-3.md` — QA 报告 —— PCS 后端 + 前端 · **TODO 清理批 3**（2026-12-02） (~648 tok)
- `qa-report-pcs-backend-2026-12-02-todo-cleanup-4.md` — QA 报告 —— PCS 后端 + 前端 · **TODO 清理批 4**（2026-12-02） (~729 tok)
- `qa-report-pcs-backend-2026-12-02-todo-cleanup-5.md` — QA 报告 —— PCS 后端 · **TODO 清理批 5**（2026-12-02） (~652 tok)
- `qa-report-pcs-backend-2026-12-02-todo-cleanup-6.md` — QA 报告 —— PCS 后端 · **TODO 清理批 6 + 批 7**（2026-12-02） (~1238 tok)
- `qa-report-pcs-backend-2026-12-05-todo-229.md` — QA 报告 —— PCS 后端 · TODO-229 闭合批 (~1005 tok)
- `qa-report-pcs-backend-2026-12-06-qa-cleanup-docstring-and-mock-session.md` — QA 报告 —— PCS 后端 + 前端 · 2026-12-06 · QA 遗留清理（docstring raw + mock 会话恢复） (~1341 tok)
- `qa-report-pcs-backend-2026-12-06-todo-014.md` — QA 报告 —— PCS 后端 + 前端 · 2026-12-06 · 批 A（TODO-014 设备「同步中」标记） (~1639 tok)
- `qa-report-pcs-backend-2026-12-06-todo-034.md` — QA 报告 —— PCS 后端 + 前端 · 2026-12-06 · 批 B（TODO-034 Excel 模板版本管理） (~2038 tok)
- `qa-report-pcs-backend-2026-12-06-todo-119.md` — QA 报告 —— PCS 后端 · TODO-119 闭合批 (~1713 tok)
- `qa-report-pcs-backend-2026-12-06-todo-cleanup-batch8.md` — QA 报告 —— PCS 后端 · TODO 清理批 8 (~1052 tok)
- `qa-report-pcs-backend-2026-12-06-todo-cleanup-batch9.md` — QA 报告 · pcs-backend · TODO 清理批 9（2026-12-06） (~1292 tok)
- `qa-report-pcs-backend-2026-12-07-batch-h.md` — QA 报告 · PCS 后端 · 批 H（批 G 残余收口 · TODO-252 / 253 / 255① / 257 + **顺手清 TODO-251**） (~2075 tok)
- `qa-report-pcs-backend-2026-12-07-todo-035.md` — QA 报告 —— pcs-backend · 批 C（TODO-035 物流校验 22 条） (~2338 tok)
- `qa-report-pcs-backend-2026-12-07-todo-248-249.md` — QA 报告 · PCS 后端 · TODO-248 + TODO-249（批 E） (~1516 tok)
- `qa-report-pcs-backend-2026-12-07-todo-250-batch-f.md` — QA 报告 · PCS 后端 · 批 F（TODO-250 · 锁序落 ADR + 统一 409 口径） (~876 tok)
- `qa-report-pcs-backend-2026-12-07-todo-254-batch-g.md` — QA 报告 · PCS 后端 · 批 G（TODO-254 · 「同一交付物内**数字 rev** 唯一」下沉到 DB） (~1940 tok)
- `qa-report-pcs-backend-2026-12-08-batch-i.md` — QA 报告 · PCS 后端 · 批 I（版本序列落地 · TODO-255 / 256 / 257） (~1783 tok)
- `qa-report-pcs-backend-2026-12-08-batch-j.md` — QA 报告 · PCS 后端 · 批 J（解决批 I 遗留 + 跨批残余） (~1962 tok)
- `qa-report-pcs-backend-2026-12-08-batch-k.md` — QA 报告 —— 批 K（批 J 残余 7 条） (~1915 tok)
- `qa-report-pcs-backend-2026-12-08-batch-l.md` — QA 报告 —— 批 L（批 K 残余 4 条：TODO-260 / 261 / 262 / 263） (~1780 tok)
- `qa-report-pcs-backend-2026-12-08-batch-m.md` — QA 报告 · pcs-backend · **批 M**（2026-12-08） (~1202 tok)
- `qa-report-pcs-backend-2026-12-08-batch-n.md` — 批 N QA 报告 —— 基准大气压暴露到 API · Merkel 端点接线 · flash helper 平反 (~1400 tok)
- `qa-report-pcs-backend-2026-12-08-batch-o.md` — 批 O QA 报告 —— psychro 饱和水含量端点/页面**接项目 BEDD 基准**（TODO-268） (~1491 tok)
- `qa-report-pcs-backend-2026-12-08-batch-p.md` — 批 P QA 报告 —— Merkel 端点守卫用例**真测**（TODO-128 归属债） (~1203 tok)
- `qa-report-pcs-backend-2026-12-08-batch-q.md` — 批 Q QA 报告 —— 计算结果表**写入时钉死基准大气压**（TODO-269 · 裁决 B） (~1485 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s1.md` — QA 报告 · pcs-backend · 批 S1（2026-12-09） (~1436 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2.md` — QA 报告 · pcs-backend · 批 S2（2026-12-09） (~1251 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2b.md` — QA 报告 · pcs-backend · 批 S2b（2026-12-09） (~1488 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2c.md` — QA 报告 · pcs-backend · 批 S2c（2026-12-09） (~1577 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2f.md` — QA 报告 · pcs-backend · 批 S2f（2026-12-09） (~1694 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2g.md` — QA 报告 · pcs-backend · 批 S2g（2026-12-09） (~1420 tok)
- `qa-report-pcs-backend-2026-12-09-batch-s2h.md` — QA 报告 · pcs-backend · 批 S2h（2026-12-09） (~2116 tok)
- `qa-report-pcs-backend-2026-12-10-batch-s2i.md` — QA 报告 · pcs-backend · 批 S2i（2026-12-10） (~1911 tok)
- `qa-report-pcs-backend-2026-12-10-batch-s2j.md` — QA 报告 · pcs-backend · 批 S2j（2026-12-10） (~2354 tok)
- `qa-report-pcs-backend-2026-12-11-batch-a1.md` — QA 报告 — PCS 批 A1（TODO 裁决批 · 落地 10 条「待人裁」）· 2026-12-11 (~1161 tok)
- `qa-report-pcs-backend-2026-12-11-batch-s2m.md` — QA 报告 · pcs-backend · 批 S2m（2026-12-11） (~2259 tok)
- `qa-report-pcs-backend-2026-12-11-batch-t1.md` — QA 报告 — PCS 批 T1（TODO 清理批 10）· 2026-12-11 (~818 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a2-seg2.md` — QA 报告 —— PCS 批 A2 · 段二（2026-12-12） (~1508 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a2.md` — QA 报告 · pcs-backend + pcs-frontend · 批 A2 段一（2026-12-12） (~1692 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a3-seg1.md` — QA 报告 —— 批 A3 段一（前端作用域收口 + 顶栏工作区选择器） (~1845 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a3-seg2.md` — QA 报告 —— 批 A3 段二（schemas 下沉 + enums 全量迁移 + 七层守卫） (~2417 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a3-seg3.md` — QA 报告 —— 批 A3 段三（`core` 零向上依赖 + allowlist 删除 + 行为回归） (~1920 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a4.md` — QA 报告 —— 批 A4（`TODO-285` 闭合 · `CLAUDE.md` 闸门清单路径订正 + **同源守卫**） (~1871 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a5.md` — QA 报告 —— 批 A5（`bug-2363` 闭合 · `CLAUDE.md` 闸门清单的**说法** ⇒ 从脚本源码**派生**） (~2057 tok)
- `qa-report-pcs-backend-2026-12-12-batch-a6.md` — QA 报告 —— 批 A6（`TODO-221` 闭合 · 镜像 **钉 digest + 构建时装安全更新** · 语义守卫 **v2**） (~1516 tok)
- `qa-report-pcs-backend-2026-12-13-batch1-todos-cleanup.md` — QA 报告 · 后端 + 前端 · TODOS 清理计划 **批 1**（词表 · 守卫 · 契约） (~1946 tok)
- `qa-report-pcs-backend-2026-12-14-ruling-batch1.md` — QA 报告 —— PCS 后端 · 裁决实施批 A（2026-12-14） (~1374 tok)
- `qa-report-pcs-backend-2026-12-14-todos-cleanup-batch2.md` — QA 报告 · pcs-backend · TODOS 清理计划（批 1 + 批 2）· 2026-12-14 (~2391 tok)
- `qa-report-pcs-backend-2026-12-15-ruling-batch2.md` — QA 报告 · 裁决实施批 B（2026-12-15） (~907 tok)
- `qa-report-pcs-backend-2026-12-15-ruling-batch3.md` — QA 报告 · PCS 后端 · 裁决实施批 C（`TODO-238`） (~1726 tok)
- `qa-report-pcs-backend-2026-12-15-ruling-batch4.md` — QA 报告 · PCS 后端 · 裁决实施批 D（`TODO-240` 发布端点 + 发布期闸） (~1729 tok)
- `qa-report-pcs-backend-2026-12-16-ruling-batch5.md` — QA 报告 · PCS 后端 · 裁决实施批 E（**配置面批**） (~3126 tok)
- `qa-report-pcs-backend-2026-12-16-ruling-batch6.md` — QA 报告 —— 裁决实施批 F（前端治理批）· 2026-12-16 (~1398 tok)
- `qa-report-pcs-backend-2026-12-16-ruling-batch7.md` — QA 报告 —— 裁决实施批 G（未解决问题 1~5 收口批）· 2026-12-16 (~2163 tok)
- `qa-report-pcs-backend-2026-12-16-ruling-batch8.md` — QA 报告 —— 裁决实施批 H（ADR 措辞 + 列注释迁移 + 脚本 + mock 角色）· 2026-12-16 (~382 tok)
- `qa-report-pcs-backend-2026-12-16-ruling-batch9.md` — QA 报告 · 裁决实施批 I（2026-12-16） (~2249 tok)
- `qa-report-pcs-backend-2026-12-17-cleanup-batch1.md` — QA 报告 · PCS 后端「完全清理」批 1（2026-12-17） (~1976 tok)
- `qa-report-pcs-backend-2026-12-17-ruling-batch10.md` — QA 报告 · PCS 后端 · 裁决实施批 J（2026-12-17） (~1633 tok)
- `qa-report-pcs-backend-2026-12-18-batch2.md` — QA 报告 —— 「完全清理」批 2（A 组 8 条裁决落地） (~5348 tok)
- `qa-report-pcs-backend-2026-12-19-batch4-cleanup.md` — QA 报告 —— 批 4 残余清理（A6 载荷 · 闸口径 · ORM 注解 · flake · 台账收口） (~2117 tok)
- `qa-report-pcs-backend-2026-12-19-batch4-todo039.md` — QA 报告 —— 批 4 收口 · `TODO-039` 残余 32 裸字段清零 (~1819 tok)
- `qa-report-pcs-backend-2026-12-19-batch4a.md` — QA 报告 —— 「完全清理」批 4a（后端载荷 schema · `TODO-039` 第 1 部分） (~2851 tok)
- `qa-report-pcs-backend-2026-12-19-batch4b.md` — QA 报告 —— 「完全清理」批 4b（`data_sheet_json` 展开 · `TODO-026` 试点 + 铺开） (~2765 tok)
- `qa-report-pcs-backend-2026-12-19-batch6.md` — QA 报告 —— 「完全清理」批 6（状态联动 / 自动恢复 · 7 条） (~1816 tok)
- `qa-report-pcs-backend-2026-12-19-batch7.md` — QA 报告 —— 「完全清理」批 7（无血缘模块 hash 快照基线 · 2 条） (~1786 tok)
- `qa-report-pcs-backend-2026-12-20-batch10.md` — QA 报告 · 后端 · 2026-12-20 · 完全清理批 10（剩余 TODO 清零 · 上线前事项迁移） (~1540 tok)
- `qa-report-pcs-backend-2026-12-20-batch8.md` — QA 报告 —— 「完全清理」批 8（发布与签署矩阵 · 6 条） (~1919 tok)
- `qa-report-pcs-backend-2026-12-20-batch9.md` — QA 报告 · 后端 · 2026-12-20 · 完全清理批 9（TODO-353 预览计数后端化） (~1799 tok)
- `qa-report-pcs-backend-2026-12-24-bedd-import.md` — QA 报告 · 后端 · 2026-12-24 · BEDD 多格式导入 + 字段扩展 + 版本审批（按项目流程补跑） (~1725 tok)
- `qa-report-pcs-backend-2026-12-30-backend-only-calc-batchA.md` — QA 报告 —— 后端-only 计算接 API 批 A（PSV 4 服务 · 2026-12-30） (~644 tok)
- `qa-report-pcs-backend-2026-12-30-backend-only-calc-batchB.md` — QA 报告 —— 后端-only 计算接 API 批 B（PIPE 6 模块 · 2026-12-30） (~1276 tok)
- `qa-report-pcs-backend-2026-12-30-backend-only-calc-batchC.md` — QA 报告 —— 后端-only 计算接 API 批 C（其余 5 模块 · 2026-12-30） (~1365 tok)
- `qa-report-pcs-frontend-2026-09-16.md` — PCS Frontend QA Report (~1153 tok)
- `qa-report-pcs-frontend-2026-09-17-p5-4-frontend.md` — QA Report — pcs-frontend — P5-4 HEAT frontend UI 闭环 (~2385 tok)
- `qa-report-pcs-frontend-2026-09-25-p6-2-batch.md` — QA Report — pcs-frontend — P6-2 batch 批末 (~2123 tok)
- `qa-report-pcs-frontend-2026-10-01-sprint2.md` — Sprint 2 batch-end QA report (~1214 tok)
- `qa-report-pcs-frontend-2026-10-02-sprint2-batch.md` — QA Report: pcs-frontend 2026-10-02 Sprint 2 批末 (~1014 tok)
- `qa-report-pcs-frontend-2026-10-13-report-builder.md` — QA 报告 — P8 REPORT_BUILDER 前端（b10–b12 / c6 第一批） (~926 tok)
- `qa-report-pcs-frontend-2026-10-21-p9a-z-closeout.md` — QA 报告 — pcs-frontend — P9A Z 收口（2026-10-21） (~606 tok)
- `qa-report-pcs-frontend-2026-10-21-p9b-1.md` — QA 报告 — PCS 前端 P9B-1（结果记录页 + 编辑锁） (~1469 tok)
- `qa-report-pcs-frontend-2026-10-27-p9a-dlv-011-debt2.md` — QA 报告 —— PCS 前端（P9A-DLV-011 收尾批 #2） (~548 tok)
- `qa-report-pcs-frontend-2026-10-27-p9b-2.md` — QA Report: pcs-frontend 2026-10-27 P9B-2（签署流程 + ADMIN 前端） (~835 tok)
- `qa-report-pcs-frontend-2026-10-28-p9b-2-minors.md` — QA Report: pcs-frontend 2026-10-28 P9B-2 延后的 minor 批（B~F） (~763 tok)
- `qa-report-pcs-frontend-2026-11-01-p9b2-review-fixes.md` — QA 报告 — P9B-2 评审修复批（P9B-2R） (~358 tok)
- `qa-report-pcs-frontend-2026-11-02-p9b2f.md` — QA 报告 — P9B-2F（follow-up 评审修复批） (~1034 tok)
- `qa-report-pcs-frontend-2026-11-03-p9b3.md` — QA Report: pcs-frontend / pcs-backend P9B-3（系统参数 + SIM 物流前端）批末 (~1406 tok)
- `qa-report-pcs-frontend-2026-11-03-p9b3b.md` — QA 报告 —— P9B-3b 批量「提交校对」 (~1395 tok)
- `qa-report-pcs-frontend-2026-11-04-p9b3b-minors.md` — QA 报告 —— PCS 前端 · P9B-3b 评审 Minor 清理 (~566 tok)
- `qa-report-pcs-frontend-2026-11-04-p9b4.md` — QA 报告 —— P9B-4 体验批（T0-A~T0-F + T1 + T2） (~1034 tok)
- `qa-report-pcs-frontend-2026-11-09-stream-guard.md` — QA 报告 — PCS 前端 · 物流面项目守卫 + review-log（2026-11-09） (~549 tok)
- `qa-report-pcs-frontend-2026-11-10-review-log-fix.md` — QA 报告 — PCS 前端 · 校核记录 Tab 修复后回归（2026-11-10） (~651 tok)
- `qa-report-pcs-frontend-2026-11-12-p9b4-review-fixes.md` — QA 报告 —— P9B-4 评审修复批（2026-11-12） (~1211 tok)
- `qa-report-pcs-frontend-2026-11-17-p10b-review-fixes.md` — PCS Frontend QA Report — P10-B **评审修复批**（2026-11-17） (~1180 tok)
- `qa-report-pcs-frontend-2026-11-17-p10b.md` — PCS Frontend QA Report — P10-B 全流程 E2E 批（2026-11-16 ~ 2026-11-17） (~1263 tok)
- `qa-report-pcs-frontend-2026-11-17-p10f-f1.md` — QA 报告 —— PCS 前端 · P10-F 批 1（F1） (~1130 tok)
- `qa-report-pcs-frontend-2026-11-18-p10f-f2.md` — QA 报告 —— PCS 前端 · P10-F 批 2（F2） (~809 tok)
- `qa-report-pcs-frontend-2026-11-18-p10f-final-review.md` — QA 报告 —— PCS 前端 + 后端 · P10-F 整支评审的修复批 (~995 tok)
- `qa-report-pcs-frontend-2026-11-23-p10f-f4pre.md` — QA 报告 —— PCS 后端 · P10-F「F4 前置批（F4-PRE）」 (~1525 tok)
- `qa-report-pcs-frontend-2026-11-23-p10h.md` — QA 报告 —— PCS 前端 + 后端 · P10-H「项目作用域批」（TODO-194 / 195 / 193） (~1352 tok)
- `qa-report-pcs-frontend-2026-11-23-p10i-t1.md` — QA 报告 · P10-I · T1（待我审核队列 + publish 补洞）· 2026-11-23 (~1873 tok)
- `qa-report-pcs-frontend-2026-11-24-p10j-t2.md` — QA 报告 · P10-J · T2（「打回」动作）· 2026-11-24 (~1089 tok)
- `qa-report-pcs-frontend-2026-11-25-p10j-t1.md` — QA 报告 —— P10-J-T1 公司级模板「执行时选项目」（2026-11-25） (~1686 tok)
- `qa-report-pcs-frontend-2026-11-25-p10k.md` — QA 报告 —— P10-K（SPEC §7.5 项目向导 · 25 个任务）（2026-11-25） (~1929 tok)
- `qa-report-pcs-frontend-2026-11-25-todo210.md` — QA 报告 —— TODO-210 批（D1 模板默认单位制 + D3 BEDD 默认值落库）（2026-11-25） (~1058 tok)
- `qa-report-pcs-frontend-2026-11-30-p10c-review-fixes.md` — QA 报告 —— P10-C 评审修复批（ce-code-review 的 29 条发现）（2026-11-30） (~15492 tok)
- `qa-report-pcs-frontend-2026-11-30-p10e-docs.md` — QA 报告 · P10-E（用户文档 + 知识转移）· 2026-11-30 (~1270 tok)
- `qa-report-pcs-frontend-2026-11-30-todo213-214-215.md` — QA 报告 · TODO-213 / 214 / 215 三条零散债清理 · 2026-11-30 (~1291 tok)
- `qa-report-pcs-frontend-2026-12-05-todo-045.md` — QA 报告 —— PCS 前端 · TODO-045 闭合批 (~820 tok)
- `qa-report-pcs-frontend-2026-12-10-batch-s2k.md` — QA 报告 · pcs-frontend（+ 后端 D5 补丁）· 批 S2k（2026-12-10） (~1578 tok)
- `qa-report-pcs-frontend-2026-12-10-batch-s2l.md` — QA 报告 · pcs-frontend · 批 S2l（2026-12-10） (~2329 tok)
- `qa-report-pcs-frontend-2026-12-19-batch3.md` — QA 报告 —— 「完全清理」批 3（前端入口 + 依赖升级 · 3 条） (~2639 tok)
- `qa-report-pcs-frontend-2026-12-19-batch4c.md` — QA 报告 —— 「完全清理」批 4c（85 个同名手写类型迁契约 · `TODO-289`） (~2255 tok)
- `qa-report-pcs-frontend-2026-12-19-batch4d.md` — QA 报告 —— 「完全清理」批 4d（PIPE_NET 完整版 · `TODO-040`） (~2365 tok)
- `qa-report-pcs-frontend-2026-12-19-batch5.md` — QA 报告 —— 「完全清理」批 5（批 2/3 遗留清理 · 5 条） (~1817 tok)
- `qa-report-pcs-frontend-2026-12-24-bedd-utilities.md` — QA 报告 · BEDD 对比度 / 字段扩展 / 公用工程结构化 / 设备动力引用 · 2026-12-24 (~386 tok)
- `qa-report-pcs-frontend-2027-01-01-equipment-code.md` — QA 报告 —— 设备编号模板导入与计算校验（全量覆盖） · 2027-01-01 (~2325 tok)
- `qa-report-pcs-frontend-per-batch-2026-09-16.md` — PCS Frontend Per-Batch QA Report (~1293 tok)

## .superpowers/sdd/

- `.gitignore` — Git ignore rules (~1 tok)

## .superpowers/sdd/2026-09-30-p5-0-1b-5-tables/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-09-30-p5-0-1b-5-tables.md (~398 tok)
- `task-1-brief.md` — Task 1 Brief: thermosiphon_circulation_results 表实现 (T1) (~1340 tok)
- `task-1-report.md` — Task 1 Report: thermosiphon_circulation_results (P5-0-1b T1) (~2441 tok)

## .superpowers/sdd/2026-10-01-p7-complete-sprint/

- `plan-path` (~15 tok)
- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-10-01-p7-complete-sprint.md (~6260 tok)
- `review-496b84d..92b4478.diff` — Review package: 496b84d..HEAD (~3855 tok)
- `task-1-brief.md` (~0 tok)
- `task-4-brief.md` (~0 tok)
- `task-s1-2-brief.md` — Task S1-2: EquipmentList ORM model（含 SourceService V1.4 新字段） (~1128 tok)
- `task-s1-2-report.md` — Task S1-2 Report — EquipmentList ORM model（含 SourceService V1.4 字段） (~3504 tok)
- `task-s1-3-brief.md` — ## Task S1-3: EquipmentTypeCodes CONFIG seed（CATEGORY_5，不建独立 ORM） (~232 tok)
- `task-s1-4-brief.md` — pcs-backend/app/services/equip_list/sync_service.py (~939 tok)
- `task-s1-5-brief.md` — tests/services/util/test_summary_service.py (~506 tok)

## .superpowers/sdd/2026-10-08-p8-report-and-report-builder/

- `_phase1_close.md` — Phase 1 收口 (~537 tok)
- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-10-08-p8-report-and-report-builder.md (~410 tok)

## .superpowers/sdd/2026-11-03-p9b-3b-batch-submit/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-11-03-p9b-3b-batch-submit.md (~852 tok)

## .superpowers/sdd/2026-11-04-p10-batch-a-preflight-ai-reserve/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-11-04-p10-batch-a-preflight-ai-reserve.md (~1062 tok)

## .superpowers/sdd/2026-11-04-stream-project-guard/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-11-04-stream-project-guard.md (~177 tok)

## .superpowers/sdd/2026-11-13-p10-batch-b-fullflow-e2e/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-11-13-p10-batch-b-fullflow-e2e.md (~754 tok)

## .superpowers/sdd/2026-11-15-p6-8-glycol-dehydration-extensions/

- `plan-path` (~20 tok)
- `review-3b881d8..2b27e00.diff` — Review package: 3b881d8..2b27e00 (~10117 tok)

## .superpowers/sdd/2026-11-17-p10-batch-f-production-readiness/

- `audit-f3-t2a.md` — F3-T2a 审计结论 —— `config.py`(11) + `report_builder.py`(9) = **20 端点** (~1732 tok)
- `audit-f3-t2b.md` — F3-T2b 审计结论 —— `report.py`(10) + `records.py`(6) = **16 端点** (~2799 tok)
- `audit-f3-t3a.md` — F3-T3a 审计结论 —— `psychro.results`(5) + `workspaces`(4) + `user_projects`(4) + `admin_users`(3) = **16 (~2412 tok)
- `audit-f3-t3b.md` — F3-T3b 审计结论 —— `audit`(3) + `system_settings`(2) + `meta`(6) = **11 端点** (~1702 tok)
- `commit-drift-fix.txt` (~245 tok)
- `commit-f1-batch-end.txt` (~212 tok)
- `commit-f1-t1.txt` (~376 tok)
- `commit-f1-t2.txt` (~325 tok)
- `commit-f1-t3.txt` (~394 tok)
- `commit-f1-t4.txt` (~437 tok)
- `commit-f2-batch-end.txt` (~237 tok)
- `commit-f2-t1.txt` (~433 tok)
- `commit-f2-t2.txt` (~513 tok)
- `commit-f2-t3.txt` (~332 tok)
- `commit-f2-t4.txt` (~370 tok)
- `commit-f2-t5.txt` (~483 tok)
- `task-f3-t2a-brief.md` — Task F3-T2a brief —— `config.py`(11) + `report_builder.py`(9) = **20 端点** (~485 tok)
- `task-f3-t2b-brief.md` — Task F3-T2b brief —— `report.py`(10) + `records.py`(6) = **16 端点** (~560 tok)

## .superpowers/sdd/2026-11-17-p10-batch-f-production-readiness/proposals/

- `guard-coverage-scope-proposal.md` — 守卫覆盖审计 · **范围提案 + 初判**（F3-T1 · TODO-129） (~2847 tok)

## .superpowers/sdd/2026-12-12-todos-cleanup-plan/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md (~662 tok)

## .superpowers/sdd/2026-12-14-ruling-implementation-batch2/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-12-14-ruling-implementation-batch2.md (~917 tok)

## .superpowers/sdd/2026-12-15-ruling-implementation-batch3/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-12-15-ruling-implementation-batch3.md (~263 tok)

## .superpowers/sdd/2026-12-15-ruling-implementation-batch4/

- `progress.md` — SDD ledger — plan: docs/superpowers/plans/2026-12-15-ruling-implementation-batch4.md (~387 tok)

## .superpowers/sdd/PCS-PLAN-P4-CORE-ENGINE/

- `p2-bug-fix-report.md` — P2 Bug Fix Report — allowable_stress 邻接节点方向取反 (~788 tok)
- `p4-2-3-r1-fix-report.md` — P4-2-3 R1 fix 报告 (~1250 tok)
- `p4-2-5-r2-report.md` — P4-2-5 R2 修复报告 (~618 tok)
- `p4-2-5-r3-report.md` — P4-2-5 R3 修复报告 — test_sup008 fixture 同源 bug (~520 tok)
- `p4-3-3-r1-report.md` — P4-3-3 r1 修复报告 (~174 tok)
- `p4-4-1-r1-report.md` — P4-4-1 R1 Fix Report (~165 tok)
- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P4-CORE-ENGINE.md (~5930 tok)
- `review-882f581..e72116f.diff` — Review package: 882f581..HEAD (~5491 tok)
- `task-1-brief.md` — Task P4-0-1 Brief: 审计字段迁移 + lineage helper (~876 tok)
- `task-1-fix-r1-report.md` — P4-0-1 R1 修复报告 (~376 tok)
- `task-1-report.md` — Task P4-0-1 Report: 审计字段迁移 + lineage helper (~847 tok)
- `task-10-report.md` — Task 10 Report — P4-2-3 single phase pressure drop (~1386 tok)
- `task-11-report.md` — Task 11 Report: P4-2-4 两相压降（Lockhart-Martinelli-Baker + 流型判定 + 落库） (~1663 tok)
- `task-11-review-report.md` — Task 11 审查报告：P4-2-4 两相压降 (~903 tok)
- `task-12-report.md` — Task-12 Report: P4-2-5 链式管道 + 出口物流 (~3890 tok)
- `task-13-report.md` — Task 13 — P4-3-1 管网拓扑模型 报告 (~858 tok)
- `task-13-review-report.md` — Task 13 审查报告：P4-3-1 管网拓扑模型 (~1580 tok)
- `task-14-report.md` — Task 14 — P4-3-2 管网 Hardy-Cross 求解器 报告 (~1868 tok)
- `task-14-review-report.md` — Task 14 审查报告：P4-3-2 管网 Hardy-Cross 求解器 (~1888 tok)
- `task-15-report.md` — Task 15 — P4-3-3 管网 API + 落库 + outlet_stream Literal 扩展 报告 (~934 tok)
- `task-15-review-report.md` — Task 15 审查报告：P4-3-3 管网 API + 落库 + outlet_stream Literal 扩展 (~2184 tok)
- `task-16-report.md` — P4-4-1 PUMP 泵选型 — 任务报告 (~290 tok)
- `task-16-review-report.md` — Task-16 Review Report — P4-4-1 PUMP 泵选型 (~734 tok)
- `task-17-report.md` — task-17 P4-4-2 NPSHa 计算 R1 报告 (~291 tok)
- `task-17-review-report.md` — Task-17 Review Report — P4-4-2 NPSHa 计算 (~1000 tok)
- `task-18-report.md` — P4-4-3 泵曲线插值 实施报告 (~158 tok)
- `task-18-review-report.md` — P4-4-3 泵曲线插值 审查报告 (~751 tok)
- `task-19-report.md` — Task P4-4-4 报告 (~70 tok)
- `task-19-review-report.md` — Task-19 Review Report — P4-4-4 PUMP 链 + 出口物流 (~500 tok)
- `task-2-report.md` — Task P4-0-2 Report: OPEN-008 表扩展（SUP-008 V1.1） (~1555 tok)
- `task-20-report.md` — Task-20 P4-TASK0 本体论落地报告 (~611 tok)
- `task-20-review-report.md` — P4-TASK0 Ontology Closure Review (~418 tok)
- `task-3-report.md` — Task P4-0-3 Report: 计算入口守卫接线（CHECKED + unreliable） (~1031 tok)
- `task-4-report.md` — Task P4-1-1 Report: Thermo 封装层（thermo_factory） (~814 tok)
- `task-5-step1-report.md` — P4-1-2 Step 1 Report (~599 tok)
- `task-5-step2-report.md` — P4-1-2 step 2 报告 (~866 tok)
- `task-5-step3-report.md` — P4-1-2 step 3 报告 (~1015 tok)
- `task-6-report.md` — Task 6 Report — P4-1-3 flash api + persistence + outlet stream (~309 tok)
- `task-7-report.md` — Task 7 Report — P4-1-4 flash writeback to stream (~751 tok)
- `task-8-report.md` — Task 8 Report — P4-2-1 pipe sizing (velocity + dp methods) (~1141 tok)
- `task-9-report.md` — Task 9 Report — P4-2-2 wall thickness (ASME B31.3) (~1491 tok)

## .superpowers/sdd/PCS-PLAN-P9-PREP/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9-PREP.md (~1857 tok)

## .superpowers/sdd/PCS-PLAN-P9A-2-交付物写面/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9A-2-交付物写面.md (~1733 tok)

## .superpowers/sdd/PCS-PLAN-P9A-3-通知待办/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9A-3-通知待办.md (~1651 tok)

## .superpowers/sdd/PCS-PLAN-P9A-4-编辑锁与CIA/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9A-4-编辑锁与CIA.md (~1399 tok)

## .superpowers/sdd/PCS-PLAN-P9A-DLV-007-签署矩阵与变更单观测/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9A-DLV-007-签署矩阵与变更单观测.md (~772 tok)

## .superpowers/sdd/PCS-PLAN-P9A-DLV-011-变更单闭环与签署矩阵管理面/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9A-DLV-011-变更单闭环与签署矩阵管理面.md (~310 tok)

## .superpowers/sdd/PCS-PLAN-P9B-1-结果记录页与编辑锁/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9B-1-结果记录页与编辑锁.md (~1310 tok)

## .superpowers/sdd/PCS-PLAN-P9B-2-签署流程与ADMIN前端/

- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9B-2-签署流程与ADMIN前端.md (~1240 tok)
- `run-migration-checks.sh` — 迁移漂移守门（CLAUDE.md「漂移盲区」纪律）： (~559 tok)

## .superpowers/sdd/PCS-PLAN-P9B-3-系统参数与SIM物流前端/

- `brief.sh` — 本计划的 task-brief 变体：计划的标题是 `## Task T0` / `## Task T2.5`， (~240 tok)
- `progress.md` — SDD ledger — plan: docs/PCS-PLAN-P9B-3-系统参数与SIM物流前端.md (~338 tok)

## .tmp/

- `buglog_p10c.py` — 把本批（ce-code-review 29 条发现）的修复登记进 `.wolf/buglog.json`。 (~19115 tok)

## .vite/vitest/

- `results.json` (~39 tok)

## deploy/grafana/dashboards/

- `pcs-overview.json` (~1805 tok)

## deploy/grafana/provisioning/dashboards/

- `dashboards.yml` — Grafana 仪表盘预置（P10-C · T1d · SPEC §10.4）。 (~88 tok)

## deploy/grafana/provisioning/datasources/

- `prometheus.yml` — Grafana 的 Prometheus 数据源预置（P10-C · T1d · SPEC §10.4）。 (~89 tok)

## deploy/prometheus/

- `entrypoint.sh` — Prometheus 容器的**入口脚本**（P10-C · 评审 #9 / #13）。 (~559 tok)
- `prometheus.yml` — Prometheus 抓取配置（P10-C · T1d（监控栈）· 计划 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.m (~633 tok)
- `rules.test.yml` — 告警规则的**可执行断言**（P10-F · F5-T1 · 2026-12-01） (~1613 tok)
- `rules.yml` — 告警规则（P10-C · T1d（监控栈）· 计划 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`）。 (~933 tok)

## docker/

- `pgvector-init.sql` — pgvector 扩展初始化（TODO-147） (~221 tok)

## docs/

- `ARCHITECTURE.md` — PCS 架构文档 (~2839 tok)
- `calculation-formulas.md` — PCS 各模块计算公式参考 (~36552 tok)
- `ce-code-review-p5-p6-summary.md` — ce-code-review P5+P6 全范围 Summary (~1831 tok)
- `deploy-prerequisites.md` — 部署前置清单（每个环境各跑一次 · P10-C · T0-5） (~5295 tok)
- `go-no-go-template.md` — Go/No-Go 会议纪要模板（P10-F · F5-T5） (~811 tok)
- `P45-BATCH3-TYPE-MIGRATION.md` — P45 BATCH3 前端类型手动迁移登记 (~248 tok)
- `P6-9-PICKUP-4.md` — P6-9-PICKUP-4 — ce-code-review P5+P6 残留 debt 闭环 (~2054 tok)
- `P6-9-PICKUP-6.md` — P6-9-PICKUP-5 工艺债务批 archive (~2281 tok)
- `P7-OPEN-007-physical-semantics-evaluation.md` — P7-OPEN-007 — physical_semantics 三元决策评估报告 (~1381 tok)
- `P7-OPEN-008-rule-registry-form-evaluation.md` — P7-OPEN-008 — 规则清单形态评估报告 (~1175 tok)
- `P7-OPEN-009-SUP-010-5table-migration-schedule.md` — P7-OPEN-009 — SUP-010 5 表 + catalyst_loading + auxiliary_consumption 4 字段 迁移排期 (~2011 tok)
- `P7-REV-01-04-mock-decisions.md` — P7-REV-01~04 — 启动前裁决清单 mock 决议 (~1290 tok)
- `PCS-CALC-BLOCKER-2-RECALC-2026-10-01.md` — PCS BLOCKER-2 重算结果 — 示例加氢 XLS 独立计算 (~803 tok)
- `PCS-NOTE-3.4-描述文本契约-2026-10-07.md` — §3.4 约束①② 的对比契约定义（2026-10-07） (~869 tok)
- `PCS-NOTE-镜像漏洞扫描-口径对账-2026-12-14.md` — 镜像漏洞扫描 · 口径对账（trivy ↔ OSV） (~1141 tok)
- `PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` — NOTE —— 批 L：压力**基准大气压**接项目 BEDD · 错误信封**消息不再为空** · 相态**词表**列举 (~1497 tok)
- `PCS-NOTE-BLOCKER-2-2026-10-01.md` — PCS BLOCKER-2 状态登记 — 示例加氢 XLS 提取 (~710 tok)
- `PCS-NOTE-catalyst_loading-取消-2026-10-05.md` — catalyst_loading 功能取消 — 该表不建，此功能先不做 (2026-10-05) (~925 tok)
- `PCS-NOTE-CIA-反向恢复-推到P8-2026-10-05.md` — CIA 反向恢复推迟到 P8 — 落地路径 (2026-10-05) (~933 tok)
- `PCS-NOTE-equipment_lib-废弃-2026-10-06.md` — PCS-NOTE: `equipment_lib` 表废弃裁决（2026-10-06） (~782 tok)
- `PCS-NOTE-P8-错误信封统一-2026-10-18.md` — PCS-NOTE：P8 错误信封统一为 PcsError（发布说明） (~683 tok)
- `PCS-NOTE-P8前置清单与3项修订-2026-10-07.md` — P8 前置清单与 3 项修订 —— 2026-10-07 裁决 (~1315 tok)
- `PCS-NOTE-P9-Prep-MFA决议-2026-10-19.md` — P9-Prep MFA 决议备忘 (~1110 tok)
- `PCS-NOTE-P9-Prep-P1端点交付面清单-2026-10-19.md` — 《P1 实际交付面清单》—— P9-Prep 交付物 (~1604 tok)
- `PCS-NOTE-SPEC-7.8-三查询页改为查询驱动-2026-11-19.md` — PCS-NOTE — SPEC §7.8 COMMON 物性库：三查询页改为「查询驱动」+ §7.11.2 一览表列清单落地 (~834 tok)
- `PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md` — PCS-NOTE — 批量端点族「跨项目 / 不存在」条目 **整体改 404** 的 SPEC 修订登记（2026-12-14 · 裁决实施批 A） (~698 tok)
- `PCS-NOTE-SPEC-cv-气体相态-2026-12-13.md` — PCS-NOTE — `cv/calculate` **支持气体相态**的 **SPEC 修订登记**（2026-12-13 · 清理计划 §1.4） (~818 tok)
- `PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md` — PCS-NOTE-SPEC · `data_sheet_json` 展开（批 4b · `TODO-026`） (~2015 tok)
- `PCS-NOTE-SPEC-deliverable-type-vocab-2026-12-14.md` — PCS-NOTE — `deliverables.deliverable_type` 词表统一的 **SPEC 修订登记**（2026-12-14 · 裁决实施批 A） (~675 tok)
- `PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md` — PCS-NOTE — 设备一览表**发布期闸**（ADR-0025）的 SPEC 修订登记（2026-12-15 · 裁决实施批 D） (~1399 tok)
- `PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` — PCS-NOTE — 设备表**发布向导页**（前端）的 SPEC 修订登记（2026-12-19 · 裁决 B3-1 / B3-2） (~1406 tok)
- `PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md` — SPEC 修订：项目模板配置键改名（`record_approval_config` → `record_approval`） (~854 tok)
- `PCS-NOTE-SPEC-record-type-vocab-unification-2026-12-12.md` — PCS-NOTE — `record_type` 词表「键 == 类名」归一的 **SPEC 修订登记**（2026-12-12 · 清理计划 §1.3） (~1029 tok)
- `PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` — SPEC 修订说明 · 签署矩阵 `version_purpose` 归一到 13 值版本目的词表 (~5546 tok)
- `PCS-NOTE-SPEC-source-type-vocab-2026-12-17.md` — PCS-NOTE — `streams.source_type` 的**值域**以代码为准（13 值）（2026-12-17 · 裁决 A4） (~1011 tok)
- `PCS-NOTE-SPEC-source-type-vocab-rename-2026-12-12.md` — PCS-NOTE — `streams.source_type` 词表拼写统一的 **SPEC 修订登记**（2026-12-12 · 清理计划 §1.1） (~758 tok)
- `PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` — PCS-NOTE — SUP-004 §3.1/§3.2/§3.5 版本序列的 **PCS 口径**（批 I · 2026-12-07 · **批 J 修订 2026-12-08**） (~3025 tok)
- `PCS-NOTE-SPEC-template-governance-proxy-gate-2026-12-15.md` — PCS-NOTE — 模板治理面（运营角色 / 状态词表）与**客户批准代录闸**的 SPEC 修订登记（2026-12-15 · 裁决实施批 E） (~1902 tok)
- `PCS-NOTE-SPEC-vessel-typecode-2026-12-17.md` — PCS-NOTE — VESSEL 的 `type_code` **固定为 `V`**（2026-12-17 · 裁决 A3-②） (~680 tok)
- `PCS-NOTE-T5-MJ-基准口径裁决-2026-10-05.md` — T5 综合能耗验收 — 电折标口径按 GB 30251-2024 修正，基准重建 (2026-10-05) (~3938 tok)
- `PCS-NOTE-TODO-069-变更单唯一性与重发-2026-12-08.md` — NOTE —— TODO-069「一条记录同时只有一张变更单」与「交付物**重发一版**」的冲突 (~584 tok)
- `PCS-NOTE-UI-SPEC-7.16-设备库检索延后-2026-10-07.md` — UI-SPEC §7.16 设备库检索 —— 本版本不实现，推迟到下一版本（2026-10-07） (~591 tok)
- `PCS-P2-CLOSE-REPORT.md` — PCS P2 Sprint Close Report（2026-09-08） (~2039 tok)
- `PCS-P3.2-SIM-AUDIT-REPORT.md` — PCS P3.2 SIM 全量审计报告 V1.0 (~1983 tok)
- `PCS-P3.2-SIM-AUDIT-V2.md` — PCS P3.2 SIM 全量审计报告 V2.0（Post-SIM-13 闭环） (~5976 tok)
- `PCS-P3.2-SIM-CLOSE-REPORT.md` — PCS P3.2 SIM Sprint 收口报告 V1.1 (~2145 tok)
- `PCS-P3.2-SIM-P3X-CLOSE-REPORT.md` — PCS P3.x SIM 收口报告 V1.0 (~1545 tok)
- `PCS-P3.3-COMMON-CLOSE-REPORT.md` — PCS P3.3 COMMON 平 收口报告（2026-09-08） (~790 tok)
- `PCS-P4-CLOSE-REPORT.md` — PCS-P4 验收报告（核心引擎） (~1106 tok)
- `PCS-P5-PLAN.md` — PCS P5 批计划锚点（2026-09-16 / 末次修订 2026-09-17） (~2208 tok)
- `PCS-P5-START-CHECKLIST.md` — PCS P5 启动前检查清单（12 项） (~2491 tok)
- `PCS-PLAN-P3.2-SIM-P3X.md` — PCS P3.2 SIM P3.x 续推计划 V1.1 (~2629 tok)
- `PCS-PLAN-P3.2-SIM.md` — PCS P3.2 SIM 实施 Writing-Plan（V1.0，2026-09-08） (~7883 tok)
- `PCS-PLAN-P4-CORE-ENGINE.md` — P4 核心计算引擎（第一批）实施计划 V1.1 (~2992 tok)
- `PCS-PLAN-P5-DEVICE-EQUIPMENT.md` — P5 设备计算模块（第二批）实施计划 V1.10 (~20627 tok)
- `PCS-PLAN-P9-PREP.md` — P9-Prep 实施计划（alembic 闸门 + 4 份 ADR + P1 端点清单 + MFA 决议） (~14616 tok)
- `PCS-PLAN-P9A-5-债项清理.md` — P9A-5 计划：`record_type` 词表归一（TODO-060）+ cost_est 项目隔离（TODO-061） (~1158 tok)
- `PCS-PLAN-P9A-DLV-007-签署矩阵与变更单观测.md` — P9A-DLV-007 + TODO-057 实施计划：签署矩阵的取得 + 变更单的观测写入点 (~4934 tok)
- `PCS-PLAN-P9A-DLV-011-变更单闭环与签署矩阵管理面.md` — P9A-DLV-011 实施计划：变更单闭环（HTTP 面）+ 签署矩阵管理面 (~2970 tok)
- `PCS-PLAN-P9A.md` — P9A 实施计划（交付物写面 + 身份模型 + 观测层 + 通知待办 + 编辑锁） (~3834 tok)
- `PCS-PLAN-P9B-1-结果记录页与编辑锁.md` — P9B-1 实施计划：结果记录页 + 编辑锁前端（SPEC §6.21 / §6.7.1 / §6.22~§6.24） (~12788 tok)
- `PCS-PLAN-P9B-2-签署流程与ADMIN前端.md` — P9B-2 实施计划：签署流程前端 + ADMIN 前端（SPEC §6.3 / §6.17~§6.19 / §7.19 / §7.20） (~14672 tok)
- `PCS-PLAN-P9B-3-系统参数与SIM物流前端.md` — P9B-3 实施计划：本地 PG 车道 + 系统参数 + SIM 物流前端（SPEC §7.7 / §7.20） (~10581 tok)
- `PCS-PLAN-SUP-002-SPRINT SUP-002 Sprint Writing-Plan.md` — p2_sup_sprint_pc1_pipe_class_upgrade.py (~17953 tok)
- `PCS-SIGN-F-P0-001-2026-10-08-R1.md` — PCS 折标系数正式签字确认书（修订版） (~1470 tok)
- `PCS-SIGN-F-P0-001-2026-10-08.md` — PCS 折标系数正式签字确认书 (~1611 tok)
- `PCS-SIGN-T5-2026-10-05.md` — T5 综合能耗验收 — 正式封版 (2026-10-05) (~1431 tok)
- `PCS-T5-R1-ACCEPTANCE-2026-10-02.md` — PCS T5 ≤2% 验收报告 — F-P0-001 R1 综合能耗汇总 (~978 tok)
- `PCS-UI-SPEC.md` (~25643 tok)
- `PROD-CHECKLIST-F-P3-001-2026-10-02.md` — F-P3-001 Production 前置 Checklist (~1321 tok)
- `production-readiness-F4-evidence.md` — P10-F · F4 证据档（生产就绪 · **技术项**）· 2026-12-01 (~5043 tok)
- `production-readiness-F5-evidence.md` — P10-F · F5 证据档（生产就绪 · **运维项**）· 2026-12-01 (~1154 tok)
- `production-readiness-F6-closeout.md` — P10-F · F6 收口（生产就绪 · **收口批**）· 2026-12-01 (~1150 tok)
- `release-checklist.md` — 上线检查清单（**每个环境各跑一次** · P10-F · F5-T4） (~2098 tok)
- `revision-sequence-gap-analysis.md` — 版本序列三方对照 —— REF-STD-0038 ↔ SUP-004 ↔ PCS 实现 (~2794 tok)
- `RUNBOOK.md` — PCS Runbook（运维手册） (~4824 tok)
- `sprint3-plan-2026-10-02.md` — Sprint 3 计划: Production 前置 + Audit 可观测性 (~5668 tok)
- `sprint4-plan-2026-10-05.md` — Sprint 4 计划：供应商数据闭环 + 事件骨架 + 真实算例验收 (2026-10-05) (~2408 tok)
- `tasks.md` — tasks.md — PCS 工艺计算 + 代码债务分类跟踪 (~4357 tok)

## docs/adr/

- `0001-two-layer-signing-model.md` — 签署与版本采用两层模型：计算记录无 Rev，交付物承载全部发布语义 (~248 tok)
- `0002-changed-lifecycle-and-change-notice.md` — 已发布记录的修改走 CHANGED 生命周期 + 变更单机制，不回退 DRAFT、不写时复制 (~224 tok)
- `0003-upstream-change-stale-and-hash.md` — 上游变更命中锁定记录走 STALE 标记 + 哈希判定，替换 P1 的作废重建规则 (~237 tok)
- `0004-gate-formal-workspace-only.md` — 校核门禁与交付物仅存在于正式工作区，个人/临时区记录永远 DRAFT (~158 tok)
- `0005-equipment-sync-on-checked.md` — 设备记录在来源 CHECKED 时同步创建，状态随来源联动；哈希只覆盖设计参数 (~211 tok)
- `0006-configurable-deliverable-numbering.md` — 交付物 doc_no 由项目模板级可配置的编号模板生成，不硬编码编码规则 (~200 tok)
- `0007-customer-approval-proxy-recording.md` — 客户批准采用凭证代录：客户在系统外批准，内部授权人在系统内代录闭环 CUSTOMER 签署步骤 (~199 tok)
- `0008-change-notice-as-deliverable-subtype.md` — 变更单是交付物的子类型（deliverable_type=CHANGE_NOTICE），不是平行实体 (~233 tok)
- `0009-obsolete-and-tag-lifetime-uniqueness.md` — OBSOLETE = 人工弃用（分级凭证）；位号终身唯一，弃用不复用 (~232 tok)
- `0010-graded-change-reversal.md` — 变更撤销以"是否已对外生效"为界分级处理，新增 REVERSAL_PENDING 状态 (~211 tok)
- `0011-demo-license-active-record-counting.md` — 演示版模块限制按活记录计数（OBSOLETE 不计），交付物与变更单不限量 (~145 tok)
- `0012-configurable-record-approval-depth.md` — 记录层批准深度可配置；CHECKED = 全部配置步骤通过，是交付物绑定的唯一准入状态 (~218 tok)
- `0013-lineage-hash-anchor-drop-history.md` — 血缘以 record_id + 哈希锚定，删除全部 xxx_History 快照流水表 (~208 tok)
- `0014-stream-lightweight-gate.md` — 物流（streams）采用简化门禁：初次引入须校对，后续修改知情管理不重校对 (~208 tok)
- `0019-streams-manual-entry.md` — Streams 必须支持手动创建（含炼油油品特殊输入），与模拟导入并列且走同一校对流程 (~181 tok)
- `0020-two-phase-and-state-points.md` — 两相流必须同时保存总组成与气液相组成；T/P 变化通过新建状态点表达，不修改原值 (~165 tok)
- `0021-state-point-equipment-links.md` — （已被替代）状态点之间通过设备关联，设备计算自动产生下游状态点 (~106 tok)
- `0022-independent-stream-chains.md` — 物流与设备的连接模型：独立物流链——一条物流=一个管段，设备是物流间的转换函数 (~244 tok)
- `0024-snapshot-only-before-data-modification.md` — 快照仅在"数据即将被修改"瞬间创建，移除 STALE 自动存盘 (~394 tok)
- `0025-equipment-eventual-consistency-window.md` — 设备联动最终一致性窗口 ≤ 5 分钟（CIA 异步传播） (~933 tok)
- `0027-heat-results-dual-track.md` — P5-4 实施状态：duty 双轨字段已就位（决策 5 跟踪项闭环） (~1794 tok)
- `0028-psv-multi-standard-engine.md` — PSV 多标准引擎：项目级显式配置 + 双路径隔离 + 公式溯源 (~2827 tok)
- `0029-toe-conversion-and-detail-htri-templates.md` — ADR-0029：折标煤系数组与 DETAIL/HTRI 模板入库 (~361 tok)
- `0030-chedl-version-lock.md` — ChEDL 版本锁定：pyproject.toml 单一来源 + 包装层隔离 + dir() 前置核验 (~5219 tok)
- `0031-p4-task0-exemption.md` — P4 计算链条件启动：本体论 Task 0 全量后置 (~315 tok)
- `0032-vessel-process-calculation.md` — VESSEL 工艺计算架构（P5-1 容器计算） (~2158 tok)
- `0040-c-12-vessel-geometry-service-interface-freeze.md` — ADR-0040：C-12 vessel_service 公共接口 6 个月冻结 (~3027 tok)
- `0041-c-12-vessel-6-path-coverage.md` — ADR-0041：C-12 vessel_service 12 路径覆盖补全（Q4 2026） (~6559 tok)
- `0046-user-identity-model-migration.md` — ADR-0046：用户身份模型迁移 —— uuid5(username) 派生改为 users 表持久化主键 (~3031 tok)
- `0047-workflow-progress-observation-layer.md` — ADR-0047：workflow_progress 观测层 —— 写入点、同步性与事务边界 (~1660 tok)
- `0048-edit-lock-storage.md` — ADR-0048：编辑锁 —— Redis 为主 + DB 审计留痕 (~4852 tok)
- `0049-notification-and-todo-data-model.md` — ADR-0049：通知与待办数据模型 —— 通知建表 / 待办实时计算 (~2557 tok)
- `0050-sign-responsibility-and-task-participation.md` — ADR-0050：签署职责与任务参与 —— 词表分层、资格上限、项目生命周期 (~5162 tok)
- `0051-report-execution-scope-resolution.md` — ADR-0051：报表执行的项目作用域解析 —— 公司级模板「执行时选项目」 (~1821 tok)
- `0052-observability-stack-decisions.md` — ADR-0052：观测栈的三条长期决策 —— `/metrics` 生产 fail-closed · `/status` 恒 200 · 车道锁同一 inode (~2014 tok)
- `0053-deliverable-row-lock-order.md` — ADR-0053：交付物行锁的**锁序**与**行锁使用规约** (~1432 tok)
- `0054-stream-source-vs-source-type-vocabulary.md` — ADR-0054：`streams.source` 与 `streams.source_type` **两列正交** + **重叠概念单一拼写** (~1147 tok)
- `0055-notification-channel-options.md` — ADR-0055：ADR-0025「**+ 告警**」的**通知通道**（**accepted** · 通道 = 站内信） (~1210 tok)
- `ADR-0023：EquipmentTypeCode项目级可配置.md` (~927 tok)
- `ADR-P8-004：报表任务队列与文件生命周期.md` — ADR-P8-004：报表任务队列隔离与文件生命周期 (~1231 tok)
- `README.md` — Project documentation (~1064 tok)

## docs/adr/signatures/

- `0028-acceptance-resolution.md` — ADR-0028 V1.1 评审委员会决议（接受） (~1218 tok)
- `0028-v1.1-标准对比分析.md` — 标准对比分析：API 521 vs GB/T 150.1 附录 B 火灾工况 (~1694 tok)
- `0030-acceptance-resolution.md` — ADR-0030 V1.1 评审委员会决议（接受） (~1589 tok)
- `0030-v1.2-coolprop-extension.md` — ADR-0030 V1.2 修订说明：CoolProp 纳入锁定（D3 反向决议） (~1346 tok)
- `dba-btree-gist-install-confirmation.md` — DBA 执行确认：btree_gist 扩展预装（两库） (~563 tok)
- `dba-btree-gist-install-request.md` — DBA 执行请求：预装 btree_gist 扩展（两库） (~794 tok)
- `dba-pgvector-install-confirmation.md` — DBA 执行确认：pgvector 扩展已装（宿主机 apt 集群 18-main · 两库 + 车道实例） (~658 tok)
- `dba-pgvector-install-request.md` — DBA 执行请求：安装 pgvector 扩展（宿主机 apt 集群 18-main · 两库） (~1282 tok)
- `dmc-component-cas-signoff.md` — DMC 装置 10 条组分 CAS 号 —— 工艺签字确认表 (~869 tok)
- `psv-gas-area-independent-verification.md` — PSV 气体泄放面积独立工程复算（C6 关闭报告） (~2360 tok)

## docs/archives/

- `TODOS-closed.md` — TODOS 归档 —— **已关闭**的条目（正文逐字保留） (~89834 tok)

## docs/ce-code-review/

- `CLOSURE-P2-P3-2026-10-02.md` — ce-code-review P2/P3 收口报告 v2 (2026-10-02 修订) (~1123 tok)

## docs/ce-code-review/20261001-174422-16a356de/

- `adversarial.json` — Declares is (~9747 tok)
- `correctness.json` (~5662 tok)
- `data-migration.json` — Declares column (~6834 tok)
- `files.txt` (~394 tok)
- `finish-input.json` (~1148 tok)
- `metadata.json` (~112 tok)
- `raw-returns.json` (~139 tok)
- `report.md` — P7 Sprint 2 — ce-code-review Report (~1951 tok)
- `security.json` — Declares PMS (~4035 tok)
- `stages.jsonl` (~43 tok)
- `synthesized-findings.json` (~5396 tok)

## docs/ce-code-review/20261001-sprint1-d8f67f72/

- `adversarial.json` — Declares output (~9060 tok)
- `api-contract.json` — Declares safety (~2612 tok)
- `correctness.json` — Declares match (~7458 tok)
- `data-migration.json` — Declares mismatch (~5284 tok)
- `files.txt` (~436 tok)
- `full.diff` (~105444 tok)
- `metadata.json` (~113 tok)
- `raw-returns.json` (~194 tok)
- `report.md` — P7 Sprint 1 — ce-code-review Report (~2211 tok)
- `security.json` (~11141 tok)
- `stages.jsonl` (~68 tok)
- `synthesized-findings.json` (~4946 tok)

## docs/ce-code-review/20261014-005528-981d772a/

- `deployment-verification.md` — Deployment Checklist: P8 报表与输出 — migrations p8_001..p8_007 (~2912 tok)
- `README.md` — Project documentation (~562 tok)
- `report.md` — 代码评审结果 (~9583 tok)

## docs/ce-code-review/20261028-074842-e15c26e8/

- `README.md` — Project documentation (~504 tok)
- `ROLLBACK-RUNBOOK.md` — P9B-2 Roll-forward Runbook（追问 1 补件） (~664 tok)

## docs/ce-code-review/20261102-004658-08a55f5c/

- `README.md` — Project documentation (~736 tok)

## docs/ce-code-review/20261109-181644-6f6ddca3/

- `CLOSURE-2026-11-10.md` — ce-code-review 收口报告 —— P9B-4 紧急批次（2026-11-10） (~1086 tok)
- `README.md` — Project documentation (~603 tok)

## docs/ce-code-review/20261111-181548-7b8a5dca/

- `README.md` — Project documentation (~793 tok)
- `ROUND-2-ADDENDUM.md` — 第二轮补正（2026-11-12）—— maintainability 迟交并入 + 跨模型对抗审查 (~1670 tok)

## docs/ce-code-review/20261112-181851-76e48fc4/

- `.probe.txt` (~2 tok)
- `adversarial.json` (~7119 tok)
- `api-contract.json` — Declares therefore (~5892 tok)
- `ce-final.md` — Code Review Results (~15433 tok)
- `correctness.json` — of: database (~2310 tok)
- `data-migration.json` (~1625 tok)
- `finish-input.json` — Declares hit (~3090 tok)
- `hermes-third-perspective.md` — 跨模型第三视角对抗性审查 —— hermes（GLM-5.2 / Z.AI） (~1153 tok)
- `intent.md` — Stage 2 — Intent & Plan Discovery (P10-A) (~592 tok)
- `learnings-researcher.md` — Institutional Learnings Search Results (~7300 tok)
- `maintainability.json` — Declares takes (~5634 tok)
- `metadata.json` (~47 tok)
- `performance.json` — Declares AiIntentRequest (~5090 tok)
- `project-standards.json` (~2150 tok)
- `reliability.json` (~3297 tok)
- `report.md` — Code Review Results (~12362 tok)
- `ROUND-2-ADDENDUM.md` — ROUND-2-ADDENDUM — P10-A 评审的两轮叠加（2026-11-12） (~916 tok)
- `security.json` — Declares of (~3982 tok)
- `testing.json` (~4362 tok)
- `validator-verdicts.json` — Declares of (~3817 tok)
- `validator-verdicts.round2.json` — Declares invoked (~1296 tok)

## docs/ce-code-review/20261112-181851-76e48fc4/shared/

- `reviewer-brief.md` — Reviewer Brief — P10-A batch review (shared) (~1682 tok)
- `standards-paths.md` — Standards paths (Stage 3b) — criteria files that govern this diff (~1142 tok)

## docs/ce-code-review/20261117-013829-7e9fbabe/

- `hermes-adjudication.md` — 第三方裁决意见（hermes / learnings 人格）—— 6 条人未裁决的发现 (~7104 tok)
- `report.md` — PCS ce-code-review — P10-B 批（全流程 E2E） (~3721 tok)

## docs/ce-code-review/20261123-hermes-p10i-p10j/

- `hermes-adjudication.md` — 第三方裁决意见（hermes / learnings 人格）—— 三条**人未裁决**的项 (~1092 tok)

## docs/ce-decisions/

- `2026-12-13-c4-decision-sheet.md` — C4 裁决单（2026-12-13）—— **只提问 · 不代填 · 不产代码**（✅ **已裁决 · 2026-12-14**） (~5718 tok)
- `2026-12-13-c4-fact-dossier.md` — C4 裁决单 · 事实底稿（2026-12-13） (~10764 tok)
- `2026-12-14-open-item-rulings.md` — 裁决记录 · 清理计划收尾后的**开条目**口径裁决（2026-12-14） (~1067 tok)
- `2026-12-17-open-item-rulings-request.md` — 裁决请求单 · 台账剩余 30 条的**口径裁决**（2026-12-17） (~1744 tok)
- `2026-12-17-open-item-rulings.md` — 裁决记录 · 台账剩余开条目的**口径裁决**（2026-12-17） (~2014 tok)
- `2026-12-19-open-item-rulings.md` — 裁决记录 · 台账剩余开条目的口径裁决（2026-12-19） (~853 tok)

## docs/contracts/

- `p45-contract-reconciliation-2026-09-16.md` — 后端 ↔ PCS-UI-SPEC 契约对账报告 (~1285 tok)

## docs/manual/

- `admin-guide.md` — PCS 管理员手册 (~2524 tok)
- `faq.md` — PCS 常见问题（FAQ） (~2173 tok)
- `user-guide.md` — PCS 用户手册 (~7194 tok)

## docs/p6-gate-reports/

- `gate-01-open-channel-api.json` (~179 tok)
- `gate-03-cepci-confirmation.md` — G-03 CEPCI 数据确认（占位；工艺室签字待补） (~588 tok)
- `gate-04-cooling-tower-curves-confirmation.md` — G-04 冷却塔特性曲线数据确认（占位；工艺室签字待补） (~771 tok)
- `gate-04-cv-deviation.md` — G-04: CV/RESTRICTION 偏差验收报告（2026-09-24） (~1049 tok)
- `gate-05-filtration-media-library-confirmation.md` — G-05 过滤介质物性数据确认（占位；工艺室签字待补） (~877 tok)
- `gate-06-flare-radiation-limits-confirmation.md` — G-06 火炬地面辐射热通量 BEDD 限值数据确认（占位；工艺室签字待补） (~771 tok)
- `p6-open-001-decision.md` — P6-OPEN-001 裁决：OPEN_CHANNEL 模块自研兜底（fluids.open_channel API 缺失） (~620 tok)

## docs/reports/

- `worley-standard-calculation-comparison-2026-12-28.md` — Worley 16.3 Standard Calculation 与 PCS 计算逐项对比报告 (~11557 tok)

## docs/solutions/database-issues/

- `adding-column-invalidates-record-hash.md` — 给带 `record_hash` 的表**加列** ⇒ ⇒ ⇒ 存量行的哈希**全部过期** ⇒ ⇒ ⇒ 必须回填 (~878 tok)
- `alembic-create-table-silently-drops-schema-elements.md` — Hand-written `op.create_table` silently drops inherited columns and foreign keys (~3849 tok)
- `dialect-options-invisible-on-sqlite.md` — Dialect-specific constraint options: three ways SQLite tests go blind (or lie) (~1224 tok)
- `get-or-create-default-row-race-savepoint-reread.md` — get-or-create 默认行的并发兜底：savepoint 内插 + 撞约束重读赢家 (~772 tok)
- `information-schema-not-scoped-by-search-path.md` — `information_schema` 不受 `search_path` 约束 —— 隔离 schema 测试的隐形跨库计数 (~584 tok)
- `multi-row-lock-must-be-globally-ordered.md` — 读业务状态做闸 ⇒ ⇒ ⇒ 必须**持锁重读**；逐条加锁 ⇒ ⇒ ⇒ 必须**全局定序** (~834 tok)
- `new-filter-dimension-must-update-every-read-path.md` — 加一个**筛选维度** ⇒ ⇒ ⇒ **所有读路径**都要跟着改 (~761 tok)
- `response-enum-nullable-must-match-db-nullability.md` — 响应的可空性必须与 DB 列**一致** —— 窄声明就是 500 (~489 tok)
- `row-lock-must-include-populate-existing.md` — 行锁必须**连同** `populate_existing` 一起写 ⇒ ⇒ ⇒ 靠**结构**保证，不靠人记住 (~1238 tok)
- `vocab-rename-migration-must-cover-every-column.md` — 词表改名的迁移必须按**词表**（不是按列）枚举落点 (~615 tok)

## docs/solutions/domain-data/

- `cas-numbers-must-be-verified-not-recalled.md` — CAS 号不能凭记忆填 —— 用「三关」自证（bug-2197） (~603 tok)
- `cv-choked-must-not-mask-flashing.md` — 液体阻塞流不能提前返回 `flashing=False` (~459 tok)
- `dedup-must-happen-before-render-pointer-row-keeps-contract-id.md` — 1. 症状：两个形状，**同一个根因的两半** (~854 tok)
- `worley-16-3-reconciliation-scope-must-be-explicit.md` — 对账样例的「口径边界」必须固化进服务 docstring + fixture，不能只写在报告里 (~791 tok)

## docs/solutions/framework-integration-issues/

- `arq-028-worker-silent-failure-modes.md` — ARQ 0.28 worker: five silent failure modes from misread framework semantics (~1515 tok)
- `openapi-422-shape-must-match-the-runtime-envelope.md` — 契约里的 **422 形状**必须与**运行时**一致 —— FastAPI 的默认值**不是**你的信封 (~1338 tok)
- `serialization-must-go-through-the-response-model.md` — 序列化**必须走声明好的响应模型** —— 否则字段会**静默**少掉 (~739 tok)
- `websocket-subscribe-before-handshake.md` — WebSocket：**订阅先于握手** · 拒绝时**先 accept 再 close** (~739 tok)

## docs/solutions/frontend-issues/

- `cross-repo-vocabulary-must-have-one-source.md` — 跨仓词表：**前端各写一份** ⇒ ⇒ ⇒ 筛选永远筛不出（且 mock **假绿**） (~605 tok)
- `in-memory-token-session-cannot-survive-reload.md` — token 只存内存 ⇒ 整页刷新必然掉登录 ⇒ 「恢复」要靠**不是凭据**的东西 (~829 tok)
- `placeholder-project-id-fallback-hides-real-404.md` — 占位 project id 兜底 ⇒ ⇒ ⇒ **把「没有作用域」变成静默 404** (~1019 tok)
- `raw-fetch-bypasses-axios-token-interceptor.md` — 裸 `fetch` 绕开了 axios 拦截器 ⇒ 两条取数通道 ⇒ 只有一条被测过 (~503 tok)
- `type-gate-only-covers-what-is-under-it.md` — 类型闸只管「**已经在闸下**的东西」⇒ ⇒ ⇒ 覆盖面要**另有一条**闸 (~780 tok)

## docs/solutions/observability-issues/

- `metric-must-have-a-real-feed.md` — 指标「定义了」≠「有值」—— 三种**假零** (~634 tok)

## docs/solutions/security-issues/

- `conditional-guard-is-fail-open.md` — 条件守卫是 fail-open —— 而审计工具只看得见「名字」 (~1113 tok)
- `guard-coverage-audit-logistics-adjacent-modules.md` — 守卫覆盖审计 —— A/B/D 档 63 个端点逐个回答 (~5970 tok)
- `guard-coverage-audit-scope-proposal.md` — 守卫覆盖审计 · **范围提案 + 初判**（F3-T1 · TODO-129） (~965 tok)
- `midflight-config-rebind-defeeds-one-shot-guards.md` — 中途配置重绑绕过一次性守卫 —— 审批链必须在提交时冻结（快照） (~580 tok)
- `role-vocabulary-must-have-one-source.md` — 角色白名单**手抄第二份** ⇒ ⇒ 合法用户 403（拼错比漏写更隐蔽） (~506 tok)
- `two-404-messages-leak-existence.md` — 两种 404 文案就是存在性预言机 —— 让守卫**照抄**端点自己那条 (~783 tok)
- `users-roles-column-does-not-drive-authorization.md` — `users.roles` 这一列**不参与请求期鉴权** ⇒ ⇒ ⇒ 列名在骗人 (~621 tok)
- `workspace-access-guard-project-or-owner.md` — 工作区访问权：项目授权 or owner —— 「登录」是下限，不是授权 (~1315 tok)

## docs/solutions/testing-issues/

- `assertion-must-be-sensitive-to-named-defect.md` — 断言必须对它**命名的那个缺陷**敏感 —— 用变异测试证明 (~516 tok)
- `audit-tool-blind-spot-cross-module-guard.md` — 审计工具的**第四条盲区**：守卫**跨模块** ⇒ ⇒ ⇒ 端点掉出台账 ⇒ ⇒ ⇒ 从没被测过 (~730 tok)
- `audit-tool-blind-spot-router-vars-and-class-methods.md` — 审计工具的**第八/九条盲区**：路由变量**不叫 `router`** · 守卫在**类方法**里 ⇒ ⇒ ⇒ 端点掉出台账 (~938 tok)
- `audit-tool-blind-spot-service-layer-guard.md` — 审计工具的**第五/六/七条盲区**：守卫在 **service 层** · 在**类方法**里 · 是**谓词** ⇒ ⇒ ⇒ 端点掉出台账 (~1299 tok)
- `autouse-fixture-must-be-lane-scoped.md` — autouse fixture 会作用于**所有**车道 ⇒ ⇒ 隔离必须**按车道限定** (~646 tok)
- `candidate-gap-is-not-a-real-gap.md` — 候选缺口**不是**真缺口 ⇒ ⇒ ⇒ 判定必须**独立成表** · 过滤型列表**不是** 404 守卫 · 与 ADR 冲突 ⇒ **只登记** (~1571 tok)
- `concurrency-assertion-does-not-prove-the-lock.md` — 并发用例的断言 ≠ 并发机制被证明 (~718 tok)
- `engine-level-migration-tests-skipif-pg.md` — 引擎级迁移测试：隔离 schema + 子进程 alembic（本仓无自动化 PG 通道） (~736 tok)
- `explicit-null-and-absent-are-the-same-shape.md` — 「显式 `null`」与「不传」在 `model_dump()` 里同形 ⇒ 必填校验被静默绕过 ⇒ 500 (~1222 tok)
- `guard-patched-definition-site-consumer-imported-by-value.md` — 守卫 patch 了「定义处」，而消费者是「按值导入」的 ⇒ 守卫是空壳 (~981 tok)
- `guard-test-fooled-by-lying-comment.md` — 守门测试会被它所守护的那行注释骗过 (~926 tok)
- `guard-test-must-use-its-own-lane-lock.md` — 守门测试必须与**它守护的那把锁**隔离 (~436 tok)
- `guard-without-a-lane-never-runs.md` — 守卫**没有车道可住** ⇒ 它守护的用例永远不跑 —— 判据必须与「可达性」绑在一起 (~1291 tok)
- `layer-guard-must-allowlist-real-cycles.md` — 分层守卫遇到**真双向依赖**时：只能 allowlist，不能禁 (~1616 tok)
- `narrow-declaration-is-not-a-constraint.md` — 「窄的类型声明」是有意的约束，还是无意的遗漏？ (~842 tok)
- `nested-transaction-in-pg-engine-test-self-deadlocks.md` — 1. 症状：「车道挂死」长什么样 (~710 tok)
- `new-endpoint-must-be-born-with-strict-client.md` — 新端点**必须**一出生就用 `strict_client` —— 否则它的守卫**从未被测到** (~866 tok)
- `optional-query-record-id-and-put-zero-write-gap.md` — 记录 id 在 **query** 里 · 「零写入」漏了 `PUT` · 同族**角色闸**不同 (~1183 tok)
- `permissive-test-client-hides-guard-defects.md` — 「宽松的测试替身」把**被测的授权控制**藏起来了 ⇒ ⇒ ⇒ 默认 `client` 必须**真跑守卫** (~1040 tok)
- `record-scoped-guard-assertion-needs-real-seed.md` — 记录级守卫的「无权 ⇒ 404」**恒真** ⇒ ⇒ ⇒ 必须造 ORM 种子 + 加**零写入** (~959 tok)
- `sqlite-staticpool-hides-uncommitted.md` — `sqlite+aiosqlite:///:memory:` is StaticPool: "read it from another session" proves nothing (~1111 tok)
- `test-lane-driver-must-match-production-driver.md` — 测试车道的驱动必须与生产**同一个** —— 否则一整类缺陷隐形 (~534 tok)
- `test-must-clean-up-global-sequences.md` — 测试留下的行会**永久**推高全局序号 (~542 tok)
- `zero-write-snapshot-is-vacuous-for-create-endpoints.md` — 「零写入」快照法对**新建**型端点恒真 · 守卫可能在**工作区**上 (~979 tok)

## docs/solutions/workflow-patterns/

- `closing-ledger-entry-must-flatten-subheadings.md` — 闭台账条目前 ⇒ ⇒ ⇒ 必须先把它的**子标题压平** (~586 tok)
- `commit-gate-must-read-preview-stored-report.md` — commit 阶段的闸 ⇒ ⇒ ⇒ 只能吃 **preview 时存下的那份报告** (~738 tok)
- `enum-vocabulary-must-have-one-source.md` — 枚举词表**抄了两份** ⇒ ⇒ ⇒ 一层认了、另一层没认（**用户看到矛盾而非错误**） (~748 tok)
- `gate-list-paths-must-be-machine-checked.md` — 闸门清单是**手抄**的 ⇒ ⇒ ⇒ 手抄就会漂 ⇒ ⇒ ⇒ **清单里的每条路径都得由守卫核对** (~818 tok)
- `gate-list-semantics-must-be-derived-from-source.md` — 清单里对脚本的**说法**也得机器化 ⇒ ⇒ ⇒ 而且**只能从脚本自己的源码派生** (~1169 tok)
- `import-gate-must-not-reject-legal-input.md` — 导入闸门：**先证明合法输入不被拒**，再上线 (~983 tok)
- `ledger-anchor-must-not-be-relative.md` — 台账里的「**相对锚点**」会静默失效 ⇒ ⇒ ⇒ 锚点必须落在**文件名**上 (~592 tok)
- `memory-file-archive-is-not-void.md` — 记忆文件可以「**归档**」而不是「**作废**」—— 但**别用行号引用** (~515 tok)
- `mutable-project-parameter-must-be-pinned-at-write-time.md` — 项目参数**可改** ⇒ ⇒ ⇒ 依赖它的历史数据必须**在写入时钉死** (~681 tok)
- `new-endpoint-must-update-guard-candidate-verdicts.md` — 新增端点 ⇒ ⇒ ⇒ 审计候选**判定表** + **两条棘轮基线** 三处必须同步 (~857 tok)
- `new-guard-must-not-steal-existing-error-code.md` — 新加的前置闸 ⇒ ⇒ ⇒ **不许抢**既有错误码 ⇒ ⇒ ⇒ 位置决定契约 (~744 tok)
- `new-module-must-regenerate-the-generated-docs.md` — 新增模块 ⇒ ⇒ ⇒ **可再生成的图**必须重生成（否则批末闸红在一个**不相干**的测试上） (~613 tok)
- `physical-constant-must-come-from-project-data.md` — 物理常量**写死在代码里** ⇒ ⇒ ⇒ 项目里已有的那个值**永远不参与** (~856 tok)
- `pressure-unit-contract-must-have-one-conversion-source.md` — 压力单位：契约只写在标签上 ⇒ 代码可以各写各的 (~1014 tok)
- `publish-gate-must-lock-its-criterion-table.md` — 发布/签署类闸 ⇒ ⇒ ⇒ 判据所在的表**必须自己被锁** (~940 tok)
- `rename-orm-column-breaks-all-constructor-call-sites.md` — 改 ORM 列名 ⇒ ⇒ ⇒ **全仓「构造点」一起断**（用 AST 找，别用 grep） (~659 tok)
- `ruff-e501-measures-display-width.md` — ruff E501 按**显示宽度**算，不按字符数 (~374 tok)
- `zero-caller-helper-may-be-a-frozen-stub.md` — 「零生产调用方」⇒ ⇒ ⇒ **先判死代码还是冻结 stub**，再决定删还是接 (~683 tok)

## docs/superpowers/plans/

- `2026-08-29-p0-skeleton-schema.md` — P0 骨架 + Schema 实施计划 (~24883 tok)
- `2026-09-01-p1-cross-cutting-framework.md` — P1 横切关注点框架 实施计划 (~6155 tok)
- `2026-09-02-p2-implementation-plan.md` — P2 Implementation Plan (~20209 tok)
- `2026-09-03-p2-sprint-1.8-and-1.10.md` — P2 Sprint 1.8 闭环 + Sprint 1.10 V1.4 收敛实施计划 (~16448 tok)
- `2026-09-04-p2-sprint-1.9.md` — P2 Sprint 1.9（配置层收尾）Implementation Plan (~13285 tok)
- `2026-09-16-p45-frontend-sprint-batch3.md` — P4.5 批 3：P3/P4 计算页面 实施计划 (~5231 tok)
- `2026-09-16-p45-frontend-sprint.md` — P4.5 前端补课 Sprint 实施计划 (~6176 tok)
- `2026-09-17-p5-4-frontend-heat-ui.md` — P5-4 HEAT 前端 UI 实施计划（V1.3 对齐） (~13441 tok)
- `2026-09-19-p6-batch.md` — P6 高级计算模块（第三批）8 模块实施计划 (~6661 tok)
- `2026-09-25-p6-4-batch.md` — P6-4 单批实施计划 — C-06 / C-08 / C-12 / C-17 / C-24 五项 🔴 必做（V1.2） (~8272 tok)
- `2026-09-25-p6-4-batch.v0.md` — P6-4 单批实施计划 — C-06 / C-08 / C-12 / C-17 / C-24 五项 🔴 必做 (~7937 tok)
- `2026-09-25-p6-4-batch.v1.1.md` — P6-4 单批实施计划 — C-06 / C-08 / C-12 / C-17 / C-24 五项 🔴 必做（V1.2） (~8027 tok)
- `2026-09-26-p6-5-batch.md` — P6-5+ 13 项工艺计算增补 — 三批并行实施计划 (~32314 tok)
- `2026-09-26-p6-5-frontend-3pages.md` — P6-5 前端补课：3 计算页（heating-value / saturation-water-content / cv） (~213 tok)
- `2026-09-27-p6-6a-reference-reconciliation.md` — P6-6A 实施计划 — Reference XLS 算例对账批（24 个真实工程算例） (~1227 tok)
- `2026-09-27-p6-6b-data-source-replacement.md` — P6-6B 数据源替换批 — 9 CONFIG 表 + 4 内联常量 (~2415 tok)
- `2026-09-28-p6-6a-5-dhvap.md` — OPEN-P6-6A-5 Implementation Plan — ΔH_vap as input field (~1641 tok)
- `2026-09-28-p6-6a-6-glycol-full.md` — P6-6A-6 实施计划 — C-16 甘醇脱水 FULL 系统（关 Ruling 5 mapping defect）v5.1 (~18644 tok)
- `2026-09-28-p6-6a-6-glycol-full.v1.md` — P6-6A-6 实施计划 — C-16 甘醇脱水 FULL 系统（关 Ruling 5 mapping defect） (~7680 tok)
- `2026-09-28-p6-6a-7-c19-sizing.md` — P6-6A-7 C-19 排污孔板 Sizing 完整实现 — 单批计划 (~5961 tok)
- `2026-09-28-p6-6a-8-fire-coeff.md` — OPEN-P6-6A-8 Implementation Plan — fire_case_coefficient + fire_case_exponent (~1751 tok)
- `2026-10-01-p7-complete-sprint.md` — P7 Complete Implementation Plan (~12688 tok)
- `2026-10-08-p8-report-and-report-builder.md` — P8 报表与输出 Implementation Plan (~12333 tok)
- `2026-10-15-p6-7-service-integration.md` — P6-7 服务集成批 — 工艺室 4 批交付物集成 (~3166 tok)
- `2026-10-31-p6-9-pickup-2-critical-fixes.md` — P6-9-PICKUP-2 — 4 CRITICAL + 2 HIGH 修复批 (~1794 tok)
- `2026-11-03-p9b-3b-batch-submit.md` — P9B-3b 批量「提交校对」实施计划 (~28888 tok)
- `2026-11-04-p10-batch-a-preflight-ai-reserve.md` — P10-A 实施计划：前置与测试左移（10.0）+ AI 预留接口（10.1） (~9278 tok)
- `2026-11-04-p10-master-plan.md` — P10 总纲：AI 预留 + 测试左移 + 部署可观测（批次划分与执行顺序） (~5435 tok)
- `2026-11-04-p9b-4-ux-batch.md` — P9B-4 实施计划：批量体验收口（TODO-116 只重试失败项 + TODO-108 引用 📎×N） (~14652 tok)
- `2026-11-04-stream-project-guard.md` — 物流面项目守卫补齐 + review-log 端点 实施计划（紧急批次） (~12205 tok)
- `2026-11-13-p10-batch-b-fullflow-e2e.md` — P10-B 实施计划：全流程 E2E（10.2） (~16021 tok)
- `2026-11-15-p6-8-glycol-dehydration-extensions.md` — P6-8 批 — Glycol Dehydration Service 扩展（OPEN-P6-6A-6 关闭） (~2024 tok)
- `2026-11-15-p6-9-pickup-3-debt-cleanup.md` — P6-9-PICKUP-3 — Debt cleanup (DB orphan + schema drift + ruff 18 + 21 LOW/INFO) (~736 tok)
- `2026-11-17-p10-batch-f-production-readiness.md` — P10-F 实施计划：生产就绪评审（10.7）· 2026-11-17 (~20193 tok)
- `2026-11-18-p10-c-frontend-closure.md` — P10-C 子批「前端收口」：P10-B 扫描留下的四条缺口 · 2026-11-18 (~1699 tok)
- `2026-11-18-p10-f-guard-hole-batch.md` — P10-F「守卫补洞批」：ce-code-review 出的 3 条 P1 + 8 条 P2 · 2026-11-18 (~1464 tok)
- `2026-11-23-p10-c-deploy-observability.md` — P10-C 主体 · 部署与可观测性 · 计划 (~1580 tok)
- `2026-11-23-p10-h-project-scope.md` — P10-H · 项目作用域批（TODO-194 → TODO-195 → TODO-193）· 2026-11-23 (~796 tok)
- `2026-11-23-p10-i-guard-hardening.md` — P10-I · 守卫补洞批（Guard Hardening）—— 计划 (~461 tok)
- `2026-11-23-p10-i-report-review-publish.md` — P10-I · 报表审核发布 + 守卫文案收口批 —— 计划 (~3185 tok)
- `2026-11-23-p10-j-feature-backlog.md` — P10-J · 功能批（产品语义 · **待人裁决**）—— 计划 (~1574 tok)
- `2026-11-24-p10-j-t1-company-template-execute.md` — P10-J-T1 · 公司级模板「执行时选项目」 —— 计划 (~5081 tok)
- `2026-11-24-p10-j-t2-reject-action.md` — P10-J-T2 · 「拒绝 / 打回」动作 —— 计划 (~873 tok)
- `2026-11-24-p10-k-spec75-project-wizard.md` — P10-K · SPEC §7.5 项目向导 —— 计划 (~8421 tok)
- `2026-11-30-p10-batch-e-docs-knowledge-transfer.md` — P10-E 实施计划：用户文档 + 知识转移（10.5 + 10.6）· 2026-11-30 (~2241 tok)
- `2026-12-06-todo-014-034-035.md` — 第 75~77 轮 —— push + TODO-014 / TODO-034 / TODO-035 三批 (~3356 tok)
- `2026-12-07-batch-h-residuals.md` — 批 H —— 批 G 残余收口（TODO-252 / 253 / 255① / 257） (~1414 tok)
- `2026-12-07-batch-i-version-sequence.md` — 批 I —— 版本序列落地（TODO-255 / 256 / 257） (~1771 tok)
- `2026-12-07-todo-230-sign-step-lock.md` — TODO-230 —— `sign_step` 的 `deliverable.sign_status` 闸读陈旧行（+ TODO-233 同批） (~932 tok)
- `2026-12-07-todo-248-249-sign-status-locks.md` — 批 E —— TODO-248 / TODO-249：写 `sign_status` 的路径不取 D 锁 (~926 tok)
- `2026-12-07-todo-250-lock-order-adr.md` — 批 F —— TODO-250（锁序落 ADR）+ 统一「已关闭」口径为 409 (~673 tok)
- `2026-12-07-todo-254-numeric-rev-unique.md` — 批 G —— TODO-254「`deliverable_versions` 的 rev 唯一性下沉到 DB」 (~1148 tok)
- `2026-12-08-batch-j-remaining-debts.md` — 批 J —— 解决批 I 遗留 + 跨批残余（TODO-245 / 246 / 247 / 258） (~2009 tok)
- `2026-12-08-batch-k-residuals.md` — 批 K —— 解决批 J 残余 7 条（用户 2026-12-08「解决以上部分」） (~1486 tok)
- `2026-12-08-batch-l-todo-260-263.md` — 批 L —— 批 K 的 4 条残余（TODO-260 / 261 / 262 / 263） (~915 tok)
- `2026-12-08-batch-m-todo-264-and-3-residuals.md` — 批 M —— 批 L 的 4 条残余（TODO-264 + 遗留 1/2/3） (~1265 tok)
- `2026-12-08-batch-n-todo-265-266-267.md` — 批 N —— 批 M 的 3 条残余（TODO-265 / 266 / 267） (~1217 tok)
- `2026-12-08-batch-o-todo-268.md` — 批 O —— TODO-268（psychro 饱和水含量接项目 BEDD 基准） (~1743 tok)
- `2026-12-08-batch-p-merkel-guard.md` — 批 P —— merkel 端点守卫用例（TODO-128 归属债）+ 「计算端点钉不钉基准」的裁决 (~1450 tok)
- `2026-12-08-batch-q-todo-269-pin-basis.md` — 批 Q —— TODO-269 裁决 B：计算结果表**写入时钉死基准大气压** (~691 tok)
- `2026-12-09-batch-r-merkel-frontend.md` — 批 R —— merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`） (~713 tok)
- `2026-12-09-todo-271-merkel-integral.md` — TODO-271 —— `merkel_integral` 的落库口径（**须用户裁决**） (~946 tok)
- `2026-12-10-batch-s2k-merkel-save-result.md` — 批 S2k（前端）—— MerkelPage「存为结果」 (~1575 tok)
- `2026-12-10-batch-s2l-mock-seed-uuid.md` — 批 S2l（前端）—— mock seed 的 id 契约化 + uuid 格式棘轮 + TODO-277 (~2135 tok)
- `2026-12-10-batch-s2m-todo128-strict-client.md` — 批 S2m —— TODO-128 收尾半：「默认 `client` 改严格」到底还剩多大 (~1490 tok)
- `2026-12-11-todo-cleanup-batch-a2.md` — 批 A2 —— 清理批 12：八处「做」+ 四条订正 + 三条登记 (~3992 tok)
- `2026-12-11-todo-cleanup-batch-t1.md` — 批 T1 —— TODO 清理批 10（56 条全量核验后的第一批） (~2246 tok)
- `2026-12-12-todo-cleanup-batch-a3.md` — 批 A3 —— 三条「例外 / 占位」清零（含未解决 1-6 **全部**本批解决） (~4117 tok)
- `2026-12-12-todos-cleanup-plan.md` — TODOS 剩余 51 条 · 清理计划（**2 批** · 2026-12-12 经 `/plan-eng-review` 修订） (~6002 tok)
- `2026-12-14-ruling-implementation-batch1.md` — 计划 · 裁决实施批 A（2026-12-14）—— 三条小口径 + 一条闭条 (~1110 tok)
- `2026-12-14-ruling-implementation-batch2.md` — 计划 · 裁决实施批 B（2026-12-14）—— 矩阵闸 + 三个计数 + 七条 MINOR (~1123 tok)
- `2026-12-15-ruling-implementation-batch3.md` — 计划 · 裁决实施批 C（2026-12-15）—— `TODO-238` · ADR-0025 设备联动真跑起来 (~1553 tok)
- `2026-12-15-ruling-implementation-batch4.md` — 裁决实施批 D —— `TODO-240`（设备一览表**发布端点 + 发布期闸**） (~702 tok)
- `2026-12-15-ruling-implementation-batch5.md` — 裁决实施批 E —— **配置面批**（`TODO-206` + `customer_approval` 代录闸 + `TODO-219`） (~1797 tok)
- `2026-12-16-ruling-implementation-batch6.md` — 裁决实施批 F（前端治理批）Implementation Plan (~3938 tok)
- `2026-12-16-ruling-implementation-batch7.md` — 裁决实施批 G —— 未解决问题 1~5 收口（2026-12-16） (~2334 tok)
- `2026-12-16-ruling-implementation-batch8.md` — 裁决实施批 H —— ADR 措辞 + 列注释迁移 + 脚本 + mock 角色（2026-12-16） (~1994 tok)
- `2026-12-16-ruling-implementation-batch9.md` — 裁决实施批 I · 计划（2026-12-16） (~3894 tok)
- `2026-12-17-cleanup-batch1-implementation.md` — 「完全清理」批 1 实施计划 · 基础设施 + 技术债 + 文档口径（2026-12-17） (~9570 tok)
- `2026-12-17-cleanup-batch2-implementation.md` — 「完全清理」批 2 实施计划 · A 组裁决落地（后端 + 契约 · 严闸）（2026-12-17） (~22135 tok)
- `2026-12-17-full-cleanup-plan.md` — PCS 台账「完全清理」总计划（2026-12-17 · 少批版） (~4149 tok)
- `2026-12-17-ruling-implementation-batch10.md` — 裁决实施批 J —— TODO-305 站内信通道 + TODO-316 判定口径 (~1233 tok)
- `2026-12-19-cleanup-batch3-implementation.md` — 完全清理 · 批 3 实施计划（前端入口 + 依赖升级） (~5579 tok)
- `2026-12-19-cleanup-batch4-implementation.md` — 批 4（载荷债 + 数据展开 + 类型迁移 + 图形层）· 实施计划 (~8700 tok)
- `2026-12-20-cleanup-batch10-implementation.md` — 批 10 · 剩余 TODO 清理（生产前事项迁移到 README / Runbook） (~249 tok)
- `2026-12-20-cleanup-batch8-implementation.md` — 清理批 8 · 发布与签署矩阵实施计划（TODO-327/332/333/334/335/346） (~756 tok)
- `2026-12-20-cleanup-batch9-implementation.md` — 完全清理批 9 · TODO-353 预览计数后端化实施计划 (~413 tok)

## docs/superpowers/specs/

- `2026-09-02-p2-plan-design.md` — P2 Plan Design (~2715 tok)

## docs/training/

- `course-outline.md` — PCS 培训课件大纲 (~1456 tok)
- `instructor-guide.md` — PCS 培训讲师手册 (~1168 tok)
- `practice-data.md` — PCS 培训练习数据（**指针**） (~932 tok)
- `video-script.md` — PCS 操作视频脚本 (~1150 tok)

## infra/ldap/

- `seed.ldif` (~452 tok)

## neqsim/

- `.cursorrules` — Cursor Rules for NeqSim (~303 tok)
- `.dockerignore` — Docker ignore rules (~183 tok)
- `.gitattributes` — Git attributes (~180 tok)
- `.gitignore` — Git ignore rules (~715 tok)
- `.pre-commit-config.yaml` (~300 tok)
- `.windsurfrules` — Windsurf Rules for NeqSim (~304 tok)
- `AGENTS.md` — NeqSim — Agent Instructions (~33899 tok)
- `azure-pipelines.yml` — Build your Java project and run tests with Apache Maven. (~235 tok)
- `CHANGELOG_AGENT_NOTES.md` — NeqSim API Changelog — Agent Notes (~90450 tok)
- `CITATION.cff` (~240 tok)
- `CLAUDE.md` — Claude Code Instructions for NeqSim (~99 tok)
- `CODE_OF_CONDUCT.md` — Contributor Covenant Code of Conduct (~1301 tok)
- `CODEOWNERS` — Merging to this repo requires approval from (~18 tok)
- `community-agents.yaml` — /*.agent.md", "agents/**/AGENT.md"] (~932 tok)
- `community-skills.yaml` — /SKILL.md"  # fallback when no catalog is found (~544 tok)
- `CONTEXT.md` — NeqSim — Industrial Agentic Engineering (~4481 tok)
- `CONTRIBUTING.md` — Contributing (~2505 tok)
- `Dockerfile` — Docker container definition (~651 tok)
- `GOVERNANCE.md` — NeqSim Governance (~845 tok)
- `install.cmd` (~1377 tok)
- `install.ps1` — install.ps1 - Bootstrap the NeqSim devtools package on Windows. (~3655 tok)
- `install.sh` — install.sh - Bootstrap the NeqSim devtools package on macOS/Linux. (~2810 tok)
- `LICENSE` — Project license (~3023 tok)
- `MAINTAINERS.md` — NeqSim Maintainers (~522 tok)
- `mvnw` — or more contributor license agreements.  See the NOTICE file (~3144 tok)
- `mvnw.cmd` — Declares Directory (~2262 tok)
- `pom.xml` — Maven project configuration (~4209 tok)
- `pomJava8.xml` — Declares execution (~3250 tok)
- `README.md` — Project documentation (~8231 tok)
- `SECURITY.md` (~232 tok)
- `VISION_AGENTS.md` — NeqSim Agent & Skill Vision (~1485 tok)

## neqsim/.config/

- `checkstyle_neqsim.xml` — Declares name (~5285 tok)
- `eclipse-java-google-style.xml` (~10287 tok)
- `neqsim_formatter.xml` (~10976 tok)

## neqsim/.devcontainer/

- `devcontainer-lock.json` (~181 tok)
- `devcontainer.json` — NeqSim Development Container Configuration (~1035 tok)
- `Dockerfile` — Docker container definition (~265 tok)

## neqsim/.github/

- `CODEOWNERS` — NeqSim repository ownership (~485 tok)
- `copilot-instructions.md` — Quick Orientation (~14581 tok)
- `dependabot.yml` (~237 tok)
- `external-skill-refs.txt` — Skills referenced from neqsim agent/instruction markdown that live in a (~157 tok)
- `neqsim-septic.code-workspace` (~55 tok)
- `pull_request_template.md` — Pull Request (~166 tok)

## neqsim/.github/ISSUE_TEMPLATE/

- `agent_bug.md` — Which agent or skill? (~267 tok)
- `bug_report.md` — Python example (~232 tok)
- `config.yml` (~100 tok)
- `feature_request.md` (~149 tok)
- `good_first_issue.md` — Summary (~271 tok)
- `newrelease.md` (~38 tok)
- `skill_contribution.md` — Skill / Agent name (~316 tok)

## neqsim/.github/agents/

- `capability.scout.agent.md` — When to Use This Agent (~4976 tok)
- `ccs.hydrogen.agent.md` — Primary Objective (~2695 tok)
- `consequence.analysis.agent.md` — Loaded skills (~1929 tok)
- `control.system.agent.md` — Skills to Load (~1912 tok)
- `documentation.agent.md` — Primary Objective (~2068 tok)
- `dynamic.equipment.agent.md` — Mission (~1105 tok)
- `emissions.environmental.agent.md` — Skills to Load (~3461 tok)
- `engineering.deliverables.agent.md` — Core Functionality (~4566 tok)
- `extract.process.agent.md` — Core Principle (~4043 tok)
- `field.development.agent.md` — Core Expertise (~4703 tok)
- `flow.assurance.agent.md` — Primary Objective (~3661 tok)
- `gas.quality.agent.md` — Primary Objective (~1965 tok)
- `literature.scout.agent.md` — When to Use (~2068 tok)
- `mechanical.design.agent.md` — Primary Objective (~4247 tok)
- `neqsim.test.agent.md` — Primary Objective (~2959 tok)
- `notebook.example.agent.md` — Primary Objective (~2238 tok)
- `optimize.agent.md` — Skills to Load (~1260 tok)
- `optimize.processmodel.agent.md` — Loaded skills (~2100 tok)
- `paperlab.agent.md` — Primary Objective (~1274 tok)
- `plant.data.agent.md` — Primary Objective (~2973 tok)
- `process.model.agent.md` — Primary Objective (~4060 tok)
- `pvt.simulation.agent.md` — Primary Objective (~1363 tok)
- `reaction.engineering.agent.md` — Skills to Load (~1356 tok)
- `README.md` — Project documentation (~5839 tok)
- `review.agent.md` — When to Use (~1651 tok)
- `root.cause.agent.md` — Skills to Load (~2746 tok)
- `router.agent.md` — Routing Decision Table (~3749 tok)
- `safety.depressuring.agent.md` — Primary Objective (~3917 tok)
- `solve.process.agent.md` — 1 ── WORKFLOW (follow this exactly) (~2091 tok)
- `solve.task.agent.md` — ⚠️ MANDATORY FIRST ACTION — CREATE TASK FOLDER (DO NOT SKIP) (~33742 tok)
- `standards.review.agent.md` — Primary Objective (~2580 tok)
- `technical.reader.agent.md` — Core Principle (~4060 tok)
- `thermo.fluid.agent.md` — Primary Objective (~1886 tok)
- `unisim.reader.agent.md` — MANDATORY: Load Skill First (~5814 tok)
- `utility.design.agent.md` — Skills to Load (~1282 tok)

## neqsim/.github/instructions/

- `thermodynamic-initialization.instructions.md` — Minimal thermodynamic initialization level (~520 tok)

## neqsim/.github/metrics/

- `dependabot-metrics.json` (~24 tok)
- `security-metrics.json` (~29 tok)

## neqsim/.github/skills/

- `README.md` — Project documentation (~5776 tok)
- `skill-index.json` (~10495 tok)

## neqsim/.github/skills/analyze_convergence/

- `SKILL.md` — Skill: Analyze Convergence (~1892 tok)

## neqsim/.github/skills/analyze_gibbs_convergence/

- `SKILL.md` — Skill: Analyze Gibbs Convergence (~2551 tok)

## neqsim/.github/skills/book_creation/

- `SKILL.md` — Skill: Book Creation in PaperLab (~6595 tok)

## neqsim/.github/skills/design_flash_benchmark/

- `SKILL.md` — Skill: Design Flash Benchmark (~1392 tok)

## neqsim/.github/skills/design_reactor_benchmark/

- `SKILL.md` — Skill: Design Reactor / Chemical Equilibrium Benchmark (~2298 tok)

## neqsim/.github/skills/figure-discussion/

- `SKILL.md` — Skill: Figure Discussion (observation → mechanism → implication → recommendation) (~2073 tok)

## neqsim/.github/skills/generate_publication_figures/

- `SKILL.md` — Skill: Generate Publication-Quality Figures (~4530 tok)

## neqsim/.github/skills/journal_formatting/

- `SKILL.md` — Skill: Journal Formatting (~4107 tok)

## neqsim/.github/skills/neqsim-agent-handoff/

- `SKILL.md` — NeqSim Agent Handoff Schema (~2219 tok)

## neqsim/.github/skills/neqsim-agentic-process-optimization/

- `SKILL.md` — Agentic Process-Model Optimization (~7678 tok)

## neqsim/.github/skills/neqsim-api-patterns/

- `SKILL.md` — NeqSim API Patterns (~13818 tok)

## neqsim/.github/skills/neqsim-autonomous-investigation/

- `SKILL.md` — NeqSim Autonomous Investigation Skill (~2715 tok)

## neqsim/.github/skills/neqsim-capability-map/

- `SKILL.md` — NeqSim Capability Map (~11291 tok)

## neqsim/.github/skills/neqsim-ccs-hydrogen/

- `SKILL.md` — CCS and Hydrogen Systems with NeqSim (~3845 tok)

## neqsim/.github/skills/neqsim-compressor-antisurge-recycle/

- `SKILL.md` — NeqSim Compressor Anti-Surge & Minimum-Speed Recycle Control Skill (~1810 tok)

## neqsim/.github/skills/neqsim-consequence-analysis/

- `SKILL.md` — NeqSim Consequence Analysis Skill (~2808 tok)

## neqsim/.github/skills/neqsim-controllability-operability/

- `SKILL.md` — NeqSim Controllability & Operability Skill (~2801 tok)

## neqsim/.github/skills/neqsim-depressurization-mdmt/

- `SKILL.md` — NeqSim Depressurization & MDMT Skill (~4209 tok)

## neqsim/.github/skills/neqsim-distillation-design/

- `SKILL.md` — Distillation Design Rules (~3257 tok)

## neqsim/.github/skills/neqsim-document-intelligence-extraction/

- `SKILL.md` — Document Intelligence Extraction (~2162 tok)

## neqsim/.github/skills/neqsim-dynamic-equipment-implementation/

- `SKILL.md` — Dynamic Equipment Implementation (~2219 tok)

## neqsim/.github/skills/neqsim-dynamic-simulation/

- `SKILL.md` — Dynamic Simulation Guidance (~9177 tok)

## neqsim/.github/skills/neqsim-electrolyte-systems/

- `SKILL.md` — Electrolyte Systems Guide (~3253 tok)

## neqsim/.github/skills/neqsim-eos-regression/

- `SKILL.md` — EOS Parameter Regression Workflow (~2444 tok)

## neqsim/.github/skills/neqsim-equipment-cost-estimation/

- `SKILL.md` — NeqSim Equipment Cost Estimation Skill (~3483 tok)

## neqsim/.github/skills/neqsim-field-development/

- `SKILL.md` — NeqSim Field Development Skill (~4551 tok)

## neqsim/.github/skills/neqsim-field-economics/

- `SKILL.md` — NeqSim Field Economics Skill (~2664 tok)

## neqsim/.github/skills/neqsim-flow-accelerated-corrosion/

- `SKILL.md` — NeqSim Flow-Accelerated Corrosion and High-Temperature pH Skill (~4007 tok)

## neqsim/.github/skills/neqsim-flow-assurance/

- `SKILL.md` — Flow Assurance Analysis with NeqSim (~17575 tok)

## neqsim/.github/skills/neqsim-hazid-fmea-eta-fta/

- `SKILL.md` — NeqSim HAZID / FMEA / ETA / FTA Skill (~3895 tok)

## neqsim/.github/skills/neqsim-heat-integration/

- `SKILL.md` — NeqSim Heat Integration Skill (~1541 tok)

## neqsim/.github/skills/neqsim-hydrogen-production/

- `SKILL.md` — Hydrogen Production with NeqSim (~4916 tok)

## neqsim/.github/skills/neqsim-input-validation/

- `SKILL.md` — NeqSim Input Validation Rules (~1732 tok)

## neqsim/.github/skills/neqsim-java8-rules/

- `SKILL.md` — Java 8 Compatibility Rules for NeqSim (~1285 tok)

## neqsim/.github/skills/neqsim-literature-search/

- `SKILL.md` — Literature & Web Search for Engineering Tasks (~1964 tok)

## neqsim/.github/skills/neqsim-model-calibration-and-data-reconciliation/

- `SKILL.md` — Model Calibration and Data Reconciliation (~2003 tok)

## neqsim/.github/skills/neqsim-notebook-patterns/

- `SKILL.md` — Jupyter Notebook Patterns for NeqSim (~5717 tok)

## neqsim/.github/skills/neqsim-optimization-and-doe/

- `SKILL.md` — NeqSim Process Optimization & DoE Skill (~4833 tok)

## neqsim/.github/skills/neqsim-pdf-ocr/

- `SKILL.md` — NeqSim PDF OCR Skill (~2673 tok)

## neqsim/.github/skills/neqsim-phase-envelope/

- `neqsim-phase-envelope-readme.md` — NeqSim PT Phase Envelopes (~497 tok)
- `SKILL.md` — NeqSim PT Phase Envelopes (~2996 tok)

## neqsim/.github/skills/neqsim-physics-explanations/

- `SKILL.md` — NeqSim Physics Explanations (~2759 tok)

## neqsim/.github/skills/neqsim-pid-process-operations/

- `SKILL.md` — P&ID to Process Operations (~7438 tok)

## neqsim/.github/skills/neqsim-pipeline-survey-processing/

- `SKILL.md` — Pipeline Survey Processing (~3678 tok)

## neqsim/.github/skills/neqsim-plant-data/

- `SKILL.md` — Plant Data Integration with Tagreader (~8821 tok)

## neqsim/.github/skills/neqsim-platform-modeling/

- `SKILL.md` — NeqSim Production Platform Modeling (~11844 tok)

## neqsim/.github/skills/neqsim-power-generation/

- `SKILL.md` — Power Generation with NeqSim (~7168 tok)

## neqsim/.github/skills/neqsim-process-extraction/

- `SKILL.md` — NeqSim Process Extraction Skill (~22492 tok)

## neqsim/.github/skills/neqsim-process-modeling/

- `SKILL.md` — NeqSim Process Modeling Skill (~4562 tok)

## neqsim/.github/skills/neqsim-process-safety/

- `SKILL.md` — NeqSim Process Safety Skill (~7819 tok)

## neqsim/.github/skills/neqsim-production-optimization/

- `SKILL.md` — NeqSim Production Optimization Skill (~7444 tok)

## neqsim/.github/skills/neqsim-professional-reporting/

- `SKILL.md` — NeqSim Professional Reporting Skill (~6269 tok)

## neqsim/.github/skills/neqsim-reaction-engineering/

- `SKILL.md` — Reaction Engineering Patterns (~2992 tok)

## neqsim/.github/skills/neqsim-regression-baselines/

- `SKILL.md` — NeqSim Regression Baseline Management (~1695 tok)

## neqsim/.github/skills/neqsim-relief-flare-network/

- `SKILL.md` — NeqSim Relief & Flare Network Skill (~3533 tok)

## neqsim/.github/skills/neqsim-root-cause-analysis/

- `SKILL.md` — NeqSim Root Cause Analysis Skill (~6200 tok)

## neqsim/.github/skills/neqsim-self-heating-ignition/

- `SKILL.md` — NeqSim Self-Heating and Spontaneous Ignition Skill (~2517 tok)

## neqsim/.github/skills/neqsim-standards-lookup/

- `SKILL.md` — NeqSim Standards Lookup (~6826 tok)

## neqsim/.github/skills/neqsim-stid-retriever/

- `SKILL.md` — Document Retrieval Skill for Engineering Tasks (~5942 tok)

## neqsim/.github/skills/neqsim-subsea-and-wells/

- `SKILL.md` — NeqSim Subsea & Wells Skill (~5444 tok)

## neqsim/.github/skills/neqsim-technical-document-reading/

- `SKILL.md` — Technical Document Reading Skill (~14372 tok)

## neqsim/.github/skills/neqsim-thermodynamic-initialization/

- `SKILL.md` — NeqSim thermodynamic initialization (~932 tok)

## neqsim/.github/skills/neqsim-trapped-liquid-fire-rupture/

- `SKILL.md` — Fire Rupture Study (~5978 tok)

## neqsim/.github/skills/neqsim-troubleshooting/

- `SKILL.md` — NeqSim Troubleshooting Playbook (~6907 tok)

## neqsim/.github/skills/neqsim-unisim-reader/

- `SKILL.md` — UniSim Design / HYSYS → NeqSim Conversion Skill (~19140 tok)

## neqsim/.github/skills/neqsim-utilities-specification/

- `SKILL.md` — NeqSim Utilities Specification Skill (~2407 tok)

## neqsim/.github/skills/neqsim-utility-design/

- `SKILL.md` — NeqSim Utility Design Skill (~2078 tok)

## neqsim/.github/skills/neqsim-water-hammer/

- `SKILL.md` — Water Hammer and Liquid Hammer Screening (~1296 tok)

## neqsim/.github/skills/neqsim-wax-calculations/

- `SKILL.md` — NeqSim Wax Calculations (~2882 tok)

## neqsim/.github/skills/neqsim_in_writing/

- `SKILL.md` — NeqSim integration for scientific writing (~2445 tok)

## neqsim/.github/skills/neqsim_standard_requirement_extraction/

- `SKILL.md` — Skill: NeqSim Standard Requirement Extraction (~606 tok)

## neqsim/.github/skills/paperlab_book_release_orchestration/

- `SKILL.md` — PaperLab Book Release Orchestration (~468 tok)

## neqsim/.github/skills/paperlab_book_to_paper_extraction/

- `SKILL.md` — PaperLab Book to Paper Extraction (~350 tok)

## neqsim/.github/skills/paperlab_journal_positioning/

- `SKILL.md` — PaperLab Journal Positioning (~338 tok)

## neqsim/.github/skills/paperlab_neqsim_api_claim_verification/

- `SKILL.md` — PaperLab NeqSim API Claim Verification (~581 tok)

## neqsim/.github/skills/paperlab_notebook_regression_baselines/

- `SKILL.md` — PaperLab Notebook Regression Baselines (~525 tok)

## neqsim/.github/skills/paperlab_paper_to_book_chapter/

- `SKILL.md` — PaperLab Paper to Book Chapter (~386 tok)

## neqsim/.github/skills/paperlab_publication_opportunity_mining/

- `SKILL.md` — PaperLab Publication Opportunity Mining (~530 tok)

## neqsim/.github/skills/paperlab_reproducibility_capsule/

- `SKILL.md` — PaperLab Reproducibility Capsule (~331 tok)

## neqsim/.github/skills/paperlab_scientific_traceability_audit/

- `SKILL.md` — PaperLab Scientific Traceability Audit (~911 tok)

## neqsim/.github/skills/paperlab_student_readability/

- `SKILL.md` — PaperLab Student Readability (~948 tok)

## neqsim/.github/skills/run_flash_experiments/

- `SKILL.md` — Skill: Run Flash Experiments (~1858 tok)

## neqsim/.github/skills/write_methods_section/

- `SKILL.md` — Skill: Write Methods Section (~1760 tok)

## neqsim/.github/workflows/

- `codeql.yml` — /*.sarif (~534 tok)
- `convert_notebooks.yml` — CI: Convert Notebooks to Markdown (~706 tok)
- `devcontainer_prebuild.yml` — CI: Prebuild Dev Container (~497 tok)
- `devtools_tests.yml` — CI: Devtools tests (~392 tok)
- `documentation-search.yml` — CI: Documentation search coverage (~413 tok)
- `energy-notebook-execution.yml` — CI: Execute Energy Network Notebooks (~1480 tok)
- `engineering-diagram-performance.yml` — CI: Engineering diagram performance (~535 tok)
- `execute-complete-pid-notebook.yml` — CI: Execute complete P&ID synthesis notebook (~1024 tok)
- `execute-ncs-hazop-safety-notebook.yml` — CI: Execute NCS HAZOP and safety engineering notebook (~1891 tok)
- `execute-offshore-engineering-notebook.yml` — CI: Execute complete offshore engineering notebook (~2004 tok)
- `execute-process-to-engineering-simulator.yml` — CI: Execute process-to-engineering simulator notebook (~1134 tok)
- `install_smoke_test.yml` — CI: Install smoke test (~1607 tok)
- `mcp_protocol_qualification.yml` — CI: MCP protocol qualification (~1176 tok)
- `mcp_server_release.yml` — CI: Build MCP Server Release (~1141 tok)
- `paperlab_replication_gate.yml` — or books/<slug>/**. Performs: (~1853 tok)
- `precommit.yml` — CI: Pre-commit checks (~515 tok)
- `publish_javadoc.yml` — CI: Deploy Javadoc (~175 tok)
- `publish_neqsim_image.yml` — CI: Publish NeqSim Image (~565 tok)
- `publish_to_maven_central.yml` — CI: Publish package to the Maven Central Repository (~749 tok)
- `release_with_jars.yml` — CI: Create release (draft) (~2725 tok)
- `research-scan.yml` — CI: Daily Research Scan (~1069 tok)
- `security-metrics.yml` — CI: Security Metrics Badge (~1028 tok)
- `skills_agents_lint.yml` — CI: Skills and agents lint (~572 tok)
- `spotless-format-patch.yml` — CI: Spotless format patch (~166 tok)
- `task_nip_issues.yml` — /neqsim_improvements.md" (~1228 tok)
- `task_quality_gate.yml` — CI: Task quality gate (~917 tok)
- `verify_build.yml` — CI: Run build, test and javadoc (~2089 tok)

## neqsim/.mvn/

- `maven.config` (~63 tok)

## neqsim/.mvn/wrapper/

- `maven-wrapper.properties` (~45 tok)

## neqsim/.openapi/

- `codex.yaml` (~132 tok)

## neqsim/devtools/

- `agent_search.py` — URL configuration (~3690 tok)
- `audit_report.py` — Audit Word and HTML report consistency after generation. (~1048 tok)
- `check_agent_skill_catalogs.py` — Check NeqSim agent and skill catalogs across sibling repositories. (~1473 tok)
- `check_documentation_search.py` — Validate NeqSim documentation sources and generated site-search coverage. (~4975 tok)
- `consistency_checker.py` — class: run (~7436 tok)
- `ensure_on_path.py` — Ensure the directory containing the installed ``neqsim`` console script is on (~3876 tok)
- `explore_unisim_com.py` — safe_get, safe_getvalue, explore_components, explore_stream + 3 more (~3680 tok)
- `generate_agent_skill_map.py` — Generate ``docs/development/AGENT_SKILL_MAP.md`` from agent files. (~1466 tok)
- `generate_equipment_documentation_catalog.py` — Generate the source-backed process-equipment documentation catalog. (~3633 tok)
- `generate_skill_index.py` — Generate the shared skill-id index consumed by the agent manifest validators. (~1337 tok)
- `generate_sources_md.py` — Organize collected task documents into per-source folders and generate a (~5392 tok)
- `industrial_sm_benchmark.py` — Run, aggregate, and validate the industrial S/M optimization benchmark. (~5976 tok)
- `install_agent.py` — /*.agent.md", (~31465 tok)
- `install_skill.py` — /SKILL.md" (~28925 tok)
- `neqsim_cli.py` — URL configuration (~1159 tok)
- `neqsim_contribute.py` — /*.md for dead links)") (~2438 tok)
- `neqsim_dev_setup.py` — URL configuration (~4966 tok)
- `neqsim_doctor.py` — URL configuration (~5741 tok)
- `neqsim_try.py` — URL configuration (~2584 tok)
- `new_skill.py` — URL configuration (~2067 tok)
- `new_task.py` — URL configuration (~45637 tok)
- `onboard.py` — URL configuration (~5179 tok)
- `paperlab_install.py` — Install PaperLab agents and skills for VS Code Chat. (~3233 tok)
- `pdf_ocr.py` — URL configuration (~3630 tok)
- `pdf_to_figures.py` — pdf_to_pngs, pdf_folder_to_pngs, main (~1783 tok)
- `pyproject.toml` — Python project configuration (~172 tok)
- `README.md` — Project documentation (~3844 tok)
- `run_spotless.py` — Cross-platform Spotless runner for pre-commit hooks. (~327 tok)
- `run_spotless.sh` — Cross-platform Maven wrapper selector for spotless (~72 tok)
- `skill_search.py` — search, main (~3067 tok)
- `stid_download.py` — URL configuration (~3220 tok)
- `task_audit.py` — find_task_folders, check_results_json, check_notes, check_notebooks + 7 more (~3176 tok)
- `task_search.py` — Cross-task keyword search across all task_solve/ folders. (~2204 tok)
- `test_agent_search.py` — Regression tests for devtools/agent_search.py semantic agent discovery. (~1441 tok)
- `test_check_documentation_search.py` — Unit tests for the documentation notebook-link audit. (~932 tok)
- `test_complete_offshore_engineering_study.py` — Contract and committed-execution checks for the offshore engineering study. (~1318 tok)
- `test_engineering_documentation.py` — Contract checks for the process-to-engineering documentation bundle. (~629 tok)
- `test_industrial_sm_benchmark.py` — Unit tests for industrial S/M benchmark aggregation and validation. (~1847 tok)
- `test_install_agent.py` — /*.agent.md", "agents/**/AGENT.md"] (~19900 tok)
- `test_install_skill.py` — /SKILL.md", (~11642 tok)
- `test_neqsim_studio.py` — Pure-Python tests for the NeqSim Studio package. (~2886 tok)
- `test_onboard.py` — Regression tests for the onboarding wizard. (~264 tok)
- `test_paperlab_install.py` — Tests: iter_paperlab_assets_find_definitions, iter_paperlab_assets_include_internal_when_requested, cmd_install_exports_to_explicit_vscode_dirs, cm... (~1130 tok)
- `test_render_engineering_pid.py` — Tests for the dependency-light DEXPI documentation renderer. (~905 tok)
- `test_report_gen.py` — Quick integration test for the generate_report.py template in new_task.py. (~4656 tok)
- `test_report_workflow.py` — Regression tests for the Solution Workflow report section. (~1059 tok)
- `test_skill_search.py` — Regression tests for devtools/skill_search.py sibling-repo skill indexing. (~813 tok)
- `test_unisim_outputs.py` — Test all UniSimToNeqSim output modes with a synthetic model. (~18720 tok)
- `test_validate_dexpi_interoperability.py` — Tests: csv_findings_are_typed_and_deterministically_sorted, run_requires_exact_checkout_and_retains_findings, baseline_comparison_checks_provenance... (~1836 tok)
- `test_validate_engineering_diagram_performance.py` — Contracts for engineering-diagram performance evidence validation. (~838 tok)
- `test_verify_agent_skill_refs.py` — Regression tests for the combined cross-repo skill-ref check in (~1113 tok)
- `test_verify_skills_agents.py` — Focused tests for the skill and agent verifier. (~474 tok)
- `unisim_neqsim_bridge.py` — class: max_deviation_pct, has_significant_deviation, to_dict, to_json + 4 more (~4206 tok)
- `unisim_reader.py` — class: component_names, has_critical_properties, write_e300 (~99636 tok)
- `unisim_writer.py` — class: warnings, parse (~18327 tok)
- `update_liquid_conductivity.py` — URL configuration (~1958 tok)
- `validate_dexpi_interoperability.py` — Validate a generated NeqSim DEXPI package with optional external importers. (~3653 tok)
- `validate_engineering_diagram_performance.py` — Validate deterministic engineering-diagram benchmark evidence and CI budgets. (~1864 tok)
- `validate_task_results.py` — /results.json. (~4551 tok)
- `verify_agent_schema_sync.py` — Guard the shared agent- and skill-manifest schemas against cross-repo drift. (~1058 tok)
- `verify_agent_skill_refs.py` — URL configuration (~4978 tok)
- `verify_mcp_tool_references.py` — Verify that MCP tool names referenced by skills and agents actually exist. (~1905 tok)
- `verify_notebooks.py` — Verify Jupyter notebooks are executed and error-free. (~1986 tok)
- `verify_skill_mirror.py` — Detect drift between the core ``.github/skills`` mirror and the source repos. (~1476 tok)
- `verify_skills_agents.py` — Lint .github/skills/ and .github/agents/ for structural integrity. (~2916 tok)

## neqsim/devtools/baselines/

- `engineering_diagram_performance.json` (~133 tok)

## neqsim/devtools/neqsim_dev_setup.egg-info/

- `entry_points.txt` (~11 tok)
- `PKG-INFO` (~123 tok)

## neqsim/devtools/neqsim_runner/

- `__init__.py` — submit_job, run_supervisor, job_status, list_jobs (~1078 tok)
- `__main__.py` — Entry point for: python -m neqsim_runner (~26 tok)
- `agent_bridge.py` — AgentBridge: submit_notebook, submit_script, submit_parametric_sweep, run_all + 6 more (~6145 tok)
- `cli.py` — cmd_submit, cmd_run, cmd_go, cmd_status + 3 more (~2084 tok)
- `job_helpers.py` — get_args, get_output_dir, save_checkpoint, load_checkpoint + 3 more (~1152 tok)
- `models.py` — JobStatus: to_dict, from_dict, is_retryable, set_status + 4 more (~1981 tok)
- `progress.py` — TaskProgress: is_resuming, current_phase, next_action, completed_milestones + 13 more (~3260 tok)
- `README.md` — Project documentation (~2921 tok)
- `store.py` — JobStore: save_job, get_job, list_jobs, get_pending_jobs + 5 more (~1985 tok)
- `supervisor.py` — Supervisor: run, stop (~2708 tok)
- `worker.py` — URL configuration (~2808 tok)

## neqsim/devtools/neqsim_runner/bootstrap/

- `__init__.py` (~0 tok)
- `notebook_executor.py` — Notebook executor - runs a .ipynb in a Jupyter kernel subprocess. (~2241 tok)
- `script_executor.py` — Worker bootstrap - runs inside the isolated subprocess. (~1442 tok)

## neqsim/devtools/neqsim_runner/examples/

- `_test_job.py` — Minimal test job that doesn't require NeqSim — tests the runner machinery. (~202 tok)
- `example_monte_carlo.py` — run_single_simulation, main (~1740 tok)
- `example_pipeline.py` — main (~563 tok)
- `example_simple.py` — main (~588 tok)

## neqsim/devtools/neqsim_runner/tests/

- `__init__.py` (~0 tok)
- `test_runner.py` — Tests for neqsim_runner package — covers critical fixes and core logic. (~5265 tok)

## neqsim/devtools/neqsim_studio/

- `__init__.py` — NeqSim Studio — a Python-first, newcomer-friendly way to build process models. (~926 tok)
- `build.py` — JSON build bridge for NeqSim Studio. (~856 tok)
- `core.py` — Core objects for NeqSim Studio. (~6295 tok)
- `edit.py` — Edit-by-chat helpers for NeqSim Studio (Proposal #4). (~3282 tok)
- `fluids.py` — Fluid helpers for NeqSim Studio. (~1540 tok)
- `gallery.py` — Recipe gallery / cookbook for NeqSim Studio (Proposal #5). (~1690 tok)
- `jsonspec.py` — Pure-Python flowsheet JSON spec builder for NeqSim Studio. (~3423 tok)
- `README.md` — Project documentation (~2642 tok)
- `templates.py` — Template recipes for NeqSim Studio (Proposal #2). (~3410 tok)
- `text.py` — Natural-language flowsheet builder for NeqSim Studio (Proposal #1). (~2750 tok)
- `wizard.py` — Guided wizard for NeqSim Studio (Proposal #3). (~1517 tok)

## neqsim/devtools/presentations/

- `generate_agent_skill_overview.py` — Generate a PowerPoint overview of the NeqSim agent and skill ecosystem. (~9142 tok)

## neqsim/devtools/task_template/

- `README.md` — Project documentation (~350 tok)
- `study_config.yaml` — Study configuration for NeqSim task solver. (~795 tok)
- `user_input.md` — User Input Log (~635 tok)

## neqsim/devtools/task_template/step1_scope_and_research/

- `analysis.md` — Deep Analysis & Solution Design (~721 tok)
- `capability_assessment.md` — Capability Assessment & Implementation Plan (~1245 tok)
- `neqsim_improvements.md` — NeqSim Improvement Proposals (NIPs) (~353 tok)

## neqsim/devtools/task_template/step2_analysis/starters/

- `README.md` — Project documentation (~381 tok)
- `starter_field_economics.ipynb` (~3016 tok)
- `starter_flow_assurance.ipynb` (~2198 tok)
- `starter_process_sim.ipynb` (~2760 tok)
- `starter_pvt_study.ipynb` (~2489 tok)

## neqsim/devtools/task_template/step3_report/

- `generate_report.py` — URL configuration (~40824 tok)

## pcs-backend/

- `.dockerignore` — ⚠️ **这个文件是「镜像不装凭据」的闸**（P10-C · 评审 #3 · P0/P1） (~782 tok)
- `.tmp_probe_write.txt` (~2 tok)
- `CHANGELOG.md` — PCS Backend Changelog (~658 tok)
- `Dockerfile` — Docker container definition (~3042 tok)
- `Dockerfile.worker` — PCS **worker 镜像**（ARQ worker · 异步报表 + 3 个 cron）—— TODO-221 (~593 tok)
- `pyproject.toml` — ", "**/migrations/**"] (~1702 tok)
- `uv.lock` (~177880 tok)

## pcs-backend/.tmp/

- `add_buglog_todo119.py` — 把 TODO-119 收口批的 2 条 buglog 追加进 `.wolf/buglog.json`。 (~1846 tok)
- `add_bugs_batch_c.py` — 把批 C（TODO-035）的 4 条 bug 追加进 .wolf/buglog.json。 (~1485 tok)
- `add_bugs_batch_e.py` — 把批 E（TODO-248 + TODO-249）的 2 条 bug 追加进 .wolf/buglog.json。 (~1187 tok)
- `add_bugs_batch_f.py` — 把批 F（TODO-250）的 1 条 bug 追加进 .wolf/buglog.json。 (~742 tok)
- `add_bugs_batch_g.py` — 把批 G（TODO-254）的 bug 追加进 .wolf/buglog.json。 (~1220 tok)
- `alembic_batch1.py` — 批 1 收口用：**一库一进程**跑 alembic upgrade + check + 直查库取证。 (~677 tok)
- `alembic_one_db.py` — 在**一个进程**里把 alembic 跑到**一个库**上，并直查库取证。 (~551 tok)
- `alembic_pcs_test.py` — 对 **pcs_test**（宿主机集群 5432）跑 alembic upgrade + check（**独立进程** ⇒ 不复用 pcs 的进程）。 (~218 tok)
- `check_lane_migration.py` — 一库一进程 · 迁移核对（临时工具，不入 git）。 (~680 tok)
- `guard_unguarded.py` — **一次性机械改写**：给 5 个文件里**裸调真 factory** 的用例加 (~1074 tok)
- `ledger_batch_g.py` — 批 G（TODO-254）的台账改写：闭 254 · 登记 255/256/257。 (~2761 tok)
- `pcs_test_probe.py` — 只读探针：`pcs_test` 库的 alembic revision（口令不落命令行、不落盘）。 (~114 tok)
- `pg_one.sh` — 临时：只跑一个真库用例（口令只在本文件里 ⇒ 不进命令行） (~122 tok)
- `probe_default_lane_db.py` — **只读探针**：默认车道里，`get_async_session_factory()` 到底连哪个库？ (~199 tok)
- `probe_default_lane_leak.py` — **只读探针**：默认车道里，哪些测试文件**真的**连了开发库 `pcs`？ (~399 tok)
- `probe_dev_db_residue.py` — **只读探针**：默认车道跑完之后，开发库 `pcs` 里留下了什么？ (~363 tok)
- `probe_dev_db_write.py` — **只读探针**：默认车道跑一个「会写」的文件 ⇒ 开发库 `pcs` 里多几行？ (~147 tok)
- `probe_drift_only.py` — **只读探针**：只跑 drift 守卫（**不跑 roundtrip** —— 那个会改库）。 (~158 tok)
- `probe_leak_exact.py` — **只读探针**：逐个文件测「默认车道往开发库写了多少行」。 (~473 tok)
- `probe_locks.py` — 探针：waiter 被 D 行锁挡住时，它的 pg_locks 长什么样（固定版 vs 变异版）。 (~1328 tok)
- `probe_pcs_test_guards.py` — **只读探针**：把「永远不跑的守卫」在 `pcs_test` 上真跑一次。 (~220 tok)
- `probe_per_test_factory.py` — **只读探针**：**逐个测试函数**判定它是否会裸调真 factory（= 默认车道连开发库）。 (~514 tok)
- `probe_pgtest.py` (~296 tok)
- `probe_pgvector.py` (~275 tok)
- `probe_realtest_failures.py` — **只读**：把 8 个失败的 `_ONLY_PCS_TEST` 用例的失败原因打出来。 (~374 tok)
- `probe_realtest_lane.py` — **只读为主**的探针：把 `_ONLY_PCS_TEST` 的 22 个文件**指向 `pcs_test`** 跑一遍。 (~524 tok)
- `probe_roundtrip_scratch.py` — **只读性探针**：在**一次性 scratch 库**上验「roundtrip 的 CS-STD FK 违规」是不是**数据依赖**的。 (~619 tok)
- `probe_test_gating.py` — **只读探针**：逐个测试文件数「装饰的 vs 没装饰的」+ 「有没有裸用真 factory」。 (~528 tok)
- `probe_vec_bind.py` — Declares or (~283 tok)
- `probe_vec_casts.py` (~334 tok)
- `rewrite_guards.py` — **一次性机械改写**：把 22 个文件里各抄一份的 `_ONLY_PCS_TEST` 收敛到 (~816 tok)
- `verify_vec.py` — 直查库：alembic_version + 列类型 + 列注释 + 行数（**一库一进程** ⇒ 传库名参数）。 (~404 tok)

## pcs-backend/alembic/

- `env.py` — alembic 同步迁移。Base 来源于 app.db.base（全部 ORM 已注册）. (~730 tok)

## pcs-backend/alembic/versions/

- `dd47298c9c38_v3_1_full_schema_53_tables_adr_0023.py` — v3.1 full schema (53 tables, ADR-0023). (~34452 tok)
- `p10_001_ai_audit_request_fields.py` — 给 `ai_audit_log` 加 P10 的**请求审计** 8 列（P10-A · Task T7）。 (~931 tok)
- `p10_003_backfill_workspace_project.py` — p10_003：回填 `workspaces.project_id`（P10-F 评审的 P0 修 · 2026-11-18） (~634 tok)
- `p10_004_pms_items.py` — p10_004：pms_items 表（P10-H · T2 · TODO-195）。 (~1944 tok)
- `p10_005_report_definition_rejection.py` — p10_005：给 `report_definitions` 加「被退回」三列（P10-J · T2 · TODO-197b）。 (~600 tok)
- `p10_006_project_wizard_fields.py` — p10_006：项目向导的字段 —— 单位制词表 + 项目两态 + 模板落库的 7 列（P10-K）。 (~1335 tok)
- `p10_007_template_unit_and_bedd_defaults.py` — p10_007：模板的「默认单位制」+「BEDD 默认值」两列（P10-K · TODO-210 · D1/D3 裁决）。 (~603 tok)
- `p10_008_lineage_and_stream_indexes.py` — p10_008：两处**缺索引**的聚合查询（TODO-143）。 (~546 tok)
- `p10_009_sim_imports_template_version.py` — p10_009：`sim_imports.template_version`（TODO-034 · Excel 模板版本管理）。 (~302 tok)
- `p10_010_deliverable_versions_numeric_rev_unique.py` — p10_010：`deliverable_versions` 的「同一交付物内**数字 rev** 唯一」下沉为 DB 不变量。 (~1035 tok)
- `p10_011_deliverable_current_rev_comment.py` — p10_011：`deliverables.current_rev` 的**列注释**改成实际词表（TODO-255①）。 (~564 tok)
- `p10_012_version_sequence_config_and_description.py` — p10_012：版本序列三处落地（批 I · TODO-255 / 256 / 257） (~1067 tok)
- `p10_013_version_sequence_flags_and_version_description.py` — p10_013：批 J —— 版本序列配置三项 + `version_description` 改名（TODO-255/246/247 批） (~974 tok)
- `p10_014_streams_atmosphere_pa.py` — p10_014：批 M —— 基准大气压**快照列**（TODO-264） (~610 tok)
- `p10_015_calc_results_atmosphere_pa.py` — p10_015：批 Q —— 计算结果表的**基准大气压快照列**（TODO-269） (~720 tok)
- `p10_016_merkel_inputs_atmosphere_source.py` — p10_016：批 S2j —— TODO-271：`merkel_integral` 的**落库口径**（用户裁决 D1-A / D2-乙 / D3-甲） (~1003 tok)
- `p10_017_stream_source_vocab_rename.py` — `streams.source_type` 词表改名（`MANUAL_ENTRY`→`MANUAL` · `LAB_REPORT`→`LAB`）。 (~2434 tok)
- `p10_018_streams_source_check_from_enum.py` — 按 `StreamSource` 枚举重建 `streams.source` 的 CHECK（`ck_streams_source_valid`）。 (~849 tok)
- `p10_019_stream_state_points_source_vocab.py` — `stream_state_points.source_type` 的词表收口（回填 + 装 CHECK）。 (~1042 tok)
- `p10_020_report_files_dup_of.py` — `report_files.dup_of` —— **复用指针**列（评审 IMPORTANT · bug-2374 遗留 ①）。 (~527 tok)
- `p10_021_deliverable_type_comment.py` — p10_021：`deliverables.deliverable_type` 的**列注释**改成「指向唯一词表」（TODO-291 #8）。 (~709 tok)
- `p10_022_report_files_file_sha256.py` — p10_022：`report_files` 加 `file_sha256` 列（渲染后字节的摘要 · TODO-295）。 (~540 tok)
- `p10_023_project_template_config_asset.py` — p10_023：项目模板挂进配置治理层（`TODO-206` · 裁决实施批 E · E1/E2/E5）。 (~1723 tok)
- `p10_024_template_attachment_required_true.py` — p10_024：`customer_approval.attachment_required` 归一为 `true`（TODO-315）。 (~941 tok)
- `p10_025_column_comments.py` — p10_025：两处**列注释**对齐真实词表（`TODO-283` ② + `TODO-284` ①）。 (~983 tok)
- `p10_026_data_lineage_source_check.py` — p10_026：`data_lineage.source` 加 **CHECK 约束**（TODO-284 ② · 裁决 R1）。 (~932 tok)
- `p10_027_audit_logs_resource_index.py` — p10_027：`audit_logs` 加 **(resource_type, resource_id) 复合索引**（TODO-291 #11a）。 (~454 tok)
- `p10_028_document_chunks_embedding_vector.py` — p10_028：`document_chunks.embedding_vector` 由 **JSONB ⇒ `vector`**（TODO-147）。 (~1818 tok)
- `p10_029_normalize_matrix_version_purpose.py` — P10 · 批 2 Task 2：`version_purpose` **归一到 13 值版本目的词表**（**数据迁移**）。 (~1265 tok)
- `p10_030_project_issuance_matrix_bindings.py` — P10 · 批 2：新增 `project_issuance_matrix_bindings`（**签发链**矩阵绑定）。 (~1323 tok)
- `p10_031_add_data_sheet_json.py` — p10_031：批 4b —— 4 张结果表加 `data_sheet_json` 列（TODO-026 · B4-3 试点） (~912 tok)
- `p10_034_hash_snapshot.py` — p10_034：无血缘来源模块加 `hash_snapshot` 扫描基线列（`TODO-336`）. (~391 tok)
- `p10_035_cia_scan_indexes.py` — p10_035：CIA 扫描 / 最新基线查询索引（批 R3 · #15/#16）. (~282 tok)
- `p10_036_stream_energy_density_fields.py` — p10_036：streams 增补能流 / 焓流率 / 摩尔密度列. (~368 tok)
- `p10_037_stream_obsolete_fields.py` — p10_037：streams 增补作废元数据列. (~676 tok)
- `p10_039_bedd_revisions.py` — p10_039: create bedd_revisions table (BEDD import/manual revision approval). (~1648 tok)
- `p10_041_utility_record_workflow.py` — p10_041: add RecordMixin columns to utility_heat_exchange / utility_energy_summary. (~1569 tok)
- `p10_042_stream_pending_obsolete.py` — p10_042：streams 增补待审作废字段. (~286 tok)
- `p10_043_psv_calc_results.py` — p10_043: create PSV calculation result tables (batch A). (~4430 tok)
- `p10_044_pipe_calc_results.py` — p10_044: create PIPE calculation result tables (batch B). (~7929 tok)
- `p10_045_batch_c_calc_results.py` — p10_045: create batch C calculation result tables (6 tables). (~4650 tok)
- `p10_047_pipe_code_template_sequences.py` — p10_047: add pipe_code_template_sequences counter table. (~297 tok)
- `p10_048_equipment_code_templates.py` — p10_048: add equipment numbering template tables. (~1069 tok)
- `p7_s3_001_workspace_status.py` — F-P3-003 Sprint 3: workspaces.status 列 + 索引 (2-state ACTIVE/ARCHIVED). (~394 tok)
- `p7_s3_002_project_product_category.py` — p7_s3_002: projects.product_category — GB 30251-2024 §6.1.5 电折标口径判据. (~526 tok)
- `p7_s3_003_energy_config_classification_cols.py` — p7_s3_003: config_energy_conversion_factors 补 R1 分类列 (从未迁移的 schema drift). (~1788 tok)
- `p7_s3_003_energy_config_gb30251_a1.py` — p7_s3_003: 折标系数对齐 GB 30251-2024 附录A 表A.1. (~1360 tok)
- `p7_s3_005_gas_media_and_low_temp_heat.py` — p7_s3_005: utility_gas_media + utility_low_temp_heat (P7-6B 收尾). (~1802 tok)
- `p7_s5_001_drop_equipment_lib.py` — p7_s5_001: 删除 `equipment_lib` 死表（设备库实际由 ConfigAsset CATEGORY_6 承载）. (~775 tok)
- `p7_s5_002_sign_status_indexes.py` — p7_s5_002: 补 4 张表的 sign_status 索引（历史迁移遗漏，非有意设计）. (~484 tok)
- `p7_s5_003_created_by_uuid_and_jsonb.py` — p7_s5_003: 修正 2 张表的 created_by 列类型 + 1 张表的 JSON 列类型. (~783 tok)
- `p7_s5_004_config_assets_category_guard.py` — p7_s5_004: config_assets 加 category CHECK 约束 + (category,status) 复合索引. (~449 tok)
- `p7_s5_005_nullable_align.py` — p7_s5_005: 对齐 23 列的可空性 —— 消除 `alembic check` 的 modify_nullable 漂移. (~1094 tok)
- `p7_s5_006_user_projects_created_by.py` — p7_s5_006: 补 user_projects.created_by —— ORM 继承来的列，真库缺失，导致授权必失败. (~602 tok)
- `p7_s5_007_user_projects_fks.py` — p7_s5_007: 补 user_projects 的 4 个外键 —— 建表迁移把它们静默丢弃了（bug-144）. (~1069 tok)
- `p7_s5_008_projects_workspace_fk.py` — p7_s5_008: 补 projects.workspace_id 外键 —— ORM 用 use_alter 声明，DB 侧从未建成. (~320 tok)
- `p8_001_report_tables.py` — P8 报表 4 张表. (~1907 tok)
- `p8_002_report_file_doc_no_rev.py` — P8：report_files 加 doc_no / rev。 (~220 tok)
- `p8_003_heat_spec_confirmed_fields.py` — P8c：heat_results 加用户 2026-12-12 裁决要进规格书的 3 组字段。 (~385 tok)
- `p8_005_execution_task_link.py` — P8c：执行日志补 `task_id` / `report_file_id`（b11 前后端时序契约）。 (~536 tok)
- `p8_006_report_files_task_id.py` — P8：report_files 补 `task_id`（固定 10 类报表的 202 → 文件桥）。 (~356 tok)
- `p8_007_execution_log_status.py` — P8：report_execution_logs 补 `status` 列（TODO-064 的回收器需要它）。 (~390 tok)
- `p8_008_future_dated_chk.py` — 补 `project_calculation_standard_profiles.future_dated_forbidden_chk`。 (~604 tok)
- `p8_009_nulls_distinct_unique.py` — 把两条含可空 `project_id` 的唯一约束改成 `NULLS NOT DISTINCT`（p8_009）。 (~821 tok)
- `p8_010_one_active_style.py` — `report_styles` 的「每个作用域至多一个 ACTIVE」下沉为数据库不变量（p8_010）。 (~541 tok)
- `p8_011_streams_vocab_constraints.py` — `streams` 的 phase / data_mode / source_type 加 CHECK + 新增 `raw_phase`。 (~1158 tok)
- `p9_001_users_token_version.py` — P9A 身份迁移：users.token_version + CHECK >= 1。 (~289 tok)
- `p9_002_workflow_progress.py` — P9A 观测层迁移：workflow_progress 表 + 2 个 PG enum（ADR-0047 观测层）。 (~1270 tok)
- `p9_005_notifications.py` — P9A C0：notifications 表 + 部分索引（ADR-0049 §①/§③）。 (~918 tok)
- `p9_006_cost_est_record_hash.py` — P9A-4 D0：cost_est_results 补 record_hash（并发令牌）+ 回填。 (~1161 tok)
- `p9_007_cost_est_project_id.py` — P9A-5 Task B：cost_est_results 补 project_id（项目隔离键）。 (~1191 tok)
- `p9_008_project_matrix_binding_unique.py` — P9A-DLV-011 T2：`project_signature_matrix_bindings` 加 (project_id, module) 唯一约束。 (~532 tok)
- `p9_009_numbering_template_name_unique.py` — P9A-DLV-011 收官批：`numbering_templates.template_name` 加唯一约束（TODO-073）。 (~471 tok)
- `p9_010_matrix_name_status_unique.py` — P9A-DLV-011 收官批：`signature_matrices` 加 (matrix_name, status) 唯一约束（TODO-074）。 (~546 tok)
- `p9_011_schema_aware_constraints.py` — 把 6 条约束**按 schema** 补齐（TODO-088）。 (~1208 tok)
- `p9_012_drop_parent_deliverable_id.py` — 删死列 `deliverables.parent_deliverable_id`（P9B-2 · T-2 · 用户 2026-10-27 裁决）。 (~406 tok)
- `p9_013_bind_default_record_matrix.py` — 给**存量项目**回填默认的 RECORD 签署矩阵（P9B-2 · Batch F）。 (~975 tok)
- `p9_014_record_approval_chain_snapshot.py` — 给全部记录表加 `approval_chain_snapshot`（P9B-2 评审 #1 · 委员会裁决：快照）。 (~571 tok)
- `p9_015_stream_source.py` — 给 `streams` 加 `source` 列（SPEC §7.7.1「来源」· P9B-3 · T2.5 · 用户裁决 1a）. (~476 tok)

## pcs-backend/app/

- `main.py` — FastAPI 应用入口（lifespan + 路由挂载 + 异常处理器注册）。 (~3555 tok)

## pcs-backend/app/api/

- `deps.py` — FastAPI 依赖（Sprint 2）。 (~629 tok)

## pcs-backend/app/api/v1/

- `__init__.py` (~2440 tok)
- `_errors.py` — 工作流家族的 **4xx 响应声明**（TODO-096）。 (~1152 tok)
- `_exception_handlers.py` — 全局异常处理器注册（`install_exception_handlers`）。 (~1679 tok)
- `_guard.py` — API endpoint 守卫 helper（BLOCKER-3 修复共享函数）。 (~2873 tok)
- `_rbac_audit.py` — RBAC 拒绝事件的**审计写入** + **per-IP 滑动窗口限流**（F-P3-001 #5）。 (~1448 tok)
- `admin_users.py` — ADMIN 用户管理端点（SPEC P9A-ADM-001/002，ADR-0046 §⑤）。 (~1256 tok)
- `audit.py` — Audit Query API (F-P2-009 Sprint 3 / Issue 7 混合 RBAC). (~2535 tok)
- `auth.py` — POST /api/v1/auth/login + GET /me + POST /refresh + POST /logout。 (~4376 tok)
- `batch_c_calc.py` — 批 C 计算 API：6 入口 × (calculate / results / GET results) + 1 参考端点。 (~6652 tok)
- `bedd.py` — BEDD 文档 API（导入 / 版本 / 审批 · SPEC §7.5）。 (~2965 tok)
- `change_impact.py` — Change Impact API（Sprint 3 + P9A-4 D3）。 (~4657 tok)
- `checklist.py` — Checklist API（Sprint 1）。 (~1678 tok)
- `config.py` — Config API — 7 端点（Task 2.8 / P2 Sprint 1.7）。 (~6330 tok)
- `cool_tower.py` — P6-2 COOL_TOWER API：Task 25 heat-load-aggregator + fan-power + (~5996 tok)
- `cost_est_aace.py` — AACE Class 4 全投资估算 + 风险概率分析 API。 (~2054 tok)
- `cost_est.py` — P6-3 COST_EST API（SPEC §3.2.8 + Task 36）。 (~5955 tok)
- `cv.py` — P6-1 Task 10 调节阀 Cv 计算 API：POST /api/v1/cv/calculate 端点契约。 (~1788 tok)
- `deliverables.py` — 交付物读端点（P1-7+ D 模块 / P8 前置 / P9A B4d 动作时间线）。 (~5386 tok)
- `equip_lib.py` — equip-lib 端点（Task 1.9.5 / P2-EQL-001）。 (~1654 tok)
- `equip_list.py` — S1-4b EQUIP_LIST API endpoints。 (~10683 tok)
- `equipment_codes.py` — 设备编号模板 API（公司级 + 项目级 + 校验）。 (~4516 tok)
- `filtration.py` — P6-3 FILTRATION API（SPEC §3.2.7 + Task 34）。 (~4976 tok)
- `flare.py` — P6-2 FLARE_SYS API：Task 20 header_sizing + Task 21 kod_sizing + (~11479 tok)
- `flash.py` — P4-1-3 FLASH API：只算不落库 + 保存计算结果。 (~3320 tok)
- `health.py` — Health endpoint（async via check_database_async，Sprint 1）。 (~1932 tok)
- `heat.py` — P5-4-5 HEAT API：HTRI 导入 + 详情读 + 重量估算 3 端点契约。 (~5174 tok)
- `imports.py` — P3.2 SIM-10 + P3.x SIM-14：PRO/II + Excel 导入 stateful preview/commit API。 (~3256 tok)
- `lineage.py` — Lineage API（Sprint 3）。 (~3735 tok)
- `locks.py` — 编辑锁 API（ADR-0048 §①⑤ · SPEC §6.21 EditLockIndicator）。 (~2924 tok)
- `meta.py` — Meta API 路由 — 4 端点 + 1 CSV 导出（enums / permissions / error-codes / (~2075 tok)
- `metrics.py` — `GET /metrics` —— Prometheus 抓取端点（P10-C · T1a（exporters）· 计划 `docs/superpowers/plans/2026-11-23-p10- (~932 tok)
- `mock_auth.py` — Mock 登录：仅 env != production 时挂载。固定 4 个角色账号，无 LDAP 依赖。 (~816 tok)
- `notifications.py` — 通知读 / 标已读 API（SPEC P9A-NOT-001/005 / ADR-0049 §① + §⑤ 约束 1）。 (~654 tok)
- `open_channel.py` — P6-3 OPEN_CHANNEL API（SPEC §3.2.6 + Task 32）。 (~5114 tok)
- `petroleum.py` — 石油馏分物性估算 API（PetroleumService 接入面）。 (~767 tok)
- `pipe_calc.py` — PIPE 批 B 计算 API：12 入口 × (calculate / results / GET results) = 36 端点。 (~12256 tok)
- `pipe_classes.py` — 管道等级端点（Task 1.9.2 / P2-STD-001）。 (~5962 tok)
- `pipe_codes.py` — 管道代码 API（FMT-4 / SUP-002 §11.5/§12）。 (~8266 tok)
- `pipe_line_list.py` — 管道一览表（**项目作用域**）—— P10-C · T2（TODO-159）。 (~1377 tok)
- `pipe_net.py` — P4-3-3 管网 Hardy-Cross 计算 + 落库 + outlet_stream API。 (~3646 tok)
- `pipe.py` — P4-2-5 PIPE 计算链 API。 (~2763 tok)
- `pms.py` — PMS 管道材料规格 API（P10-H · T2 · TODO-195）。 (~1389 tok)
- `project_templates.py` — 项目模板 API（P10-K · W-3 / W-3d · SPEC §7.5 项目向导第 3 步）。 (~2664 tok)
- `projects.py` — 项目 API —— product_category 口径判据 + **项目创建**（P9B-2 · T-1）。 (~5358 tok)
- `psv_standard_profiles.py` — P5-3-6 PSV 项目标准配置 API。 (~2584 tok)
- `psv.py` — P5-3-6 PSV API：POST /calculate 端点契约。 (~12322 tok)
- `psychro.py` — P6-2 PSYCHRO API：Task 26 6 calc endpoints + psychro_persist CRUD endpoints。 (~9474 tok)
- `pump.py` — P4-4-4 PUMP 链 API。 (~5522 tok)
- `record_edits.py` — 记录编辑审计读端点（TODO-066 · P9B-2 · T1）。 (~1053 tok)
- `records_actions.py` — records 写端点（P9A B4）—— `/records/{module}/{id}/<action>`。 (~11783 tok)
- `records.py` — Records API（Sprint 2）。 (~3916 tok)
- `report_builder.py` — `/api/v1/report-builder` 路由（Phase 2，REPORT_BUILDER）。 (~7058 tok)
- `report.py` — `/api/v1/report` 路由。 (~6722 tok)
- `restriction.py` — P6-1 Task 14 + P6-2 S-01 限制装置计算 API + (~2402 tok)
- `sep_equip.py` — P5-2-4 SEP_EQUIP API：POST /calculate 端点契约。 (~1768 tok)
- `signature_matrices.py` — 签署矩阵管理端点（TODO-070 · P9A-DLV-011 T3）。 (~4527 tok)
- `sim_imports_query.py` — P3.x SIM-27：sim_imports 9 类查询端点（spec §5.5）。 (~4812 tok)
- `status.py` — `GET /status` —— **系统状态页**的数据源（P10-C · T1b · SPEC §7.22）。 (~3202 tok)
- `stream_batch.py` — 批量「提交校对」的端点（P9B-3b）。 (~1082 tok)
- `stream_symbols.py` — 物流符号表端点（SYM-3 / SUP-002 §8）。 (~5636 tok)
- `streams.py` — P3.2 SIM-6 + SIM-8 + SIM-24：物流 / 状态点手工表单 API（spec V1.6 §3.2）。 (~11373 tok)
- `supplier.py` — 供应商实际数据录入 API (P7 Sprint 4 S4-1 / ADR-0025). (~2527 tok)
- `system_settings.py` — 系统参数端点（§7.20.1）。 (~586 tok)
- `user_projects.py` — UserProject 管理 API（P7-7+ BLOCKER-3 admin 端点）。 (~1358 tok)
- `util.py` — S1-5b UTIL API endpoints。 (~11049 tok)
- `vessel.py` — P5-1-4 VESSEL API：POST /calculate 端点契约。 (~5082 tok)
- `workspaces.py` — Workspace API（Sprint 1）。 (~2234 tok)
- `ws.py` — WebSocket 实时推送端点（ADR-0049 §⑤ / P9-OPEN-006 关键路径）。 (~2689 tok)

## pcs-backend/app/api/v1/ai/

- `__init__.py` — AI 预留路由组（P10-A · Task T9）。 (~84 tok)
- `routes.py` — AI 预留路由（P10-A · Task T9）—— **一律 501**。 (~2895 tok)

## pcs-backend/app/core/

- `__init__.py` — core 层 —— 全仓**最底层**：配置 · 错误 · 安全 · 日志 · 指标 · 常量 · 枚举。 (~173 tok)
- `acl.py` — ACL 工具（基于 user 对象的 duck-typing）。 (~542 tok)
- `ai_audit_middleware.py` — AI 请求的**审计中间件**（P10-A · Task T11）—— 纯 ASGI。 (~2919 tok)
- `ai_cidr.py` — AI 端点的**内网 CIDR 校验**（P10-A · Task T5）。 (~1260 tok)
- `ai_errors.py` — AI 侧的异常类型（P10-A · Task T8）。 (~220 tok)
- `ai_sanitizer.py` — AI 请求的**递归脱敏** + 规范化哈希（P10-A · Task T6）。 (~1485 tok)
- `config.py` — 应用全局配置（pydantic-settings + 环境变量 + .env 兜底）。 (~3496 tok)
- `db_guard.py` — 目标库白名单守卫 —— E2E 车道 / 种子脚本（P10-B 评审 #8 · P1）。 (~1183 tok)
- `enums.py` — 业务枚举（项目/角色/状态等数据库可空字符串字段的 Python 枚举映射）。 (~7915 tok)
- `errors.py` — 统一 `PcsError` + 错误信封（**`core` 叶子层 · 零向上依赖**）。 (~4162 tok)
- `formats.py` — 导出**格式**清单 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。 (~231 tok)
- `limits.py` — **实现上限**常量 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。 (~198 tok)
- `metrics.py` — Prometheus 指标（**exporters**）—— P10-C · T1a（exporters）· 计划 `docs/superpowers/plans/2026-11-23-p10-c-d (~2076 tok)
- `openapi_envelope.py` — 契约里的 **422 形状**必须与**运行时**一致（TODO-229）。 (~2006 tok)
- `outbound_ai_client.py` — **唯一**允许调 AI 端点的出口（P10-A · Task T8）。 (~716 tok)
- `property_fields.py` — **物性字段表** —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。 (~330 tok)
- `security.py` — JWT 编解码 + 密码哈希 + JTI 吊销。HS256，密钥由 Settings.secret_key 提供。 (~1249 tok)
- `task_names.py` — ARQ **任务名**常量 —— 零依赖（`core` 是叶子层）⇒ ⇒ ⇒ 任何层都能引。 (~348 tok)

## pcs-backend/app/db/

- `locking.py` — 加锁读的**共用核心** —— `with_for_update()` + `populate_existing=True` **绑在一起**。 (~1167 tok)
- `session.py` — 双引擎：sync（P0 auth/health/migration）+ async（P1 端点/ARQ）。 (~1490 tok)

## pcs-backend/app/models/

- `__init__.py` — 全部 ORM 模型。alembic/env.py 依赖本包导入即注册全部表。 (~381 tok)
- `bedd.py` — BEDD 版本记录（导入/手工保存 → 审批 → 生效）。 (~550 tok)
- `calc.py` — 计算结果 ORM 模型（P5-3 计算引擎持久化）。 (~18347 tok)
- `config_domain.py` — 配置域 ORM 模型（公司/工程级共享配置）。 (~5286 tok)
- `config.py` — 成本指数 / 元数据型 CONFIG 表（与 config_domain 的业务配置域区分）。 (~11754 tok)
- `deliverable.py` — 交付物 ORM 模型（P5-3 报告/文档输出）。 (~4426 tok)
- `enums.py` — 业务枚举（项目/角色/状态等数据库可空字符串字段的 Python 枚举映射）。 (~6202 tok)
- `equipment_code_template.py` — 设备编号模板 ORM（公司级 + 项目级）。 (~670 tok)
- `equipment.py` — 设备/器材库 ORM 模型（P5-2-4 / P5-3 选型库）。 (~3384 tok)
- `mixins.py` — ORM mixin 集合（公用字段 + 状态机 hook）。 (~1453 tok)
- `notification.py` — notifications ORM（ADR-0049 §① 通知建表）。 (~896 tok)
- `pipe_code_template.py` — 管道代码模板 ORM（SUP-002 §11.1/§11.2）。 (~1110 tok)
- `pms.py` — PMS 管道材料规格（PMS = Pipe Material Specification）· P10-H · T2 · TODO-195。 (~584 tok)
- `project.py` — 项目/工作区/成员 ORM 模型（核心租户隔离维度）。 (~9673 tok)
- `psv_standards.py` — PSV 多标准配置 ORM（P5-0-5 Task 24a，SUP-P5-PSV-001 §3.1 + ADR-0028 V1.1）。 (~1824 tok)
- `record_comment.py` — record_comments ORM（P9A B4c）。 (~631 tok)
- `report.py` — P8 报表与输出 ORM（ADR-P8-001 全直接生成路线）。 (~3942 tok)
- `sim_import.py` — P3.x SIM-14: sim_imports + sim_import_warnings 表（stateful preview，D-4 等价闭环）。 (~1398 tok)
- `sim_unit_op.py` — P3.x SIM-15: sim_unit_op_results + 6 专用结果表（单元 SUMMARY 存档）。 (~2006 tok)
- `system.py` — 系统支撑 ORM 模型（审计/血缘/导入历史）。 (~4301 tok)
- `util.py` — S1-5 R1: UtilResults ORM (util_results 单表) + jsonb_deprecated marker。 (~8361 tok)
- `vector_type.py` — pgvector 的 `vector` 列类型（**自实现** · `TODO-147`）。 (~965 tok)
- `workflow_progress.py` — workflow_progress ORM（ADR-0047 观测层 / SPEC P9A-OBS-001）。 (~1042 tok)

## pcs-backend/app/schemas/

- `ai.py` — AI 预留接口的请求/响应 schema（P10-A · Task T9）。 (~928 tok)
- `as1210_as1797.py` — AS 1210 / AS 1797（WS-CA-PR-025）请求/响应模型。 (~2904 tok)
- `audit.py` — Audit Query Pydantic schemas (F-P2-009 Sprint 3 / Issue 5). (~782 tok)
- `batch_c_calc.py` — 批 C 计算结果 Pydantic 请求/响应模型（6 入口）。 (~6198 tok)
- `bedd.py` — BEDD 文档结构（P10-H · T2 · TODO-195 · SPEC §7.5）。 (~3544 tok)
- `calc_results.py` — A6 计算链结果载荷 schema（`TODO-039` / `TODO-355`）。 (~2788 tok)
- `common.py` — COMMON API schemas（Pydantic v2；P3.3 / spec §3.2.3）。 (~2853 tok)
- `config.py` — Config API request/response schemas（Pydantic v2；Task 2.8）。 (~1194 tok)
- `cool_tower.py` — COOL_TOWER Pydantic 请求/响应模型。 (~5110 tok)
- `cost_est.py` — COST_EST Pydantic 请求/响应模型（SPEC §3.2.8 P6-3 Task 36）。 (~3384 tok)
- `cv.py` — 调节阀 Cv 计算 Pydantic schema（P6-1 Task 10 / SPEC §3.2.1 / P6-1.5 C-07）。 (~2218 tok)
- `data_sheet.py` — PCS-DICT-007 数据表子结构（批 4b · `TODO-026`）。 (~1963 tok)
- `deliverable_progress.py` — 交付物工作流进度聚合响应（TODO-065 · P9B-2 · T0）。 (~552 tok)
- `deliverable_write.py` — 交付物写面 schema（P9A B1 `issue` 端点）。 (~1573 tok)
- `deliverable.py` — 交付物 API schema（P1-7+ D 模块 / P8 前置）。 (~1618 tok)
- `edit_conflict.py` — 编辑冲突的请求/响应契约（ADR-0048 §⑥ §⑦ · SPEC §6.21 P9A-LCK-005）。 (~775 tok)
- `equip_lib.py` — equip-lib 沉淀 schemas（Task 1.9.5 / P2-EQL-001 + P7 §3.2.3(4) 标准化要求）。 (~850 tok)
- `equip_list.py` — S1-4b EQUIP_LIST API schemas。 (~2996 tok)
- `equipment_code.py` — 设备编号模板导入响应模型。 (~139 tok)
- `filtration.py` — FILTRATION Pydantic 请求/响应模型（SPEC §3.2.7 P6-3 Task 34）。 (~2963 tok)
- `flare.py` — FLARE_SYS Pydantic 请求/响应模型。 (~12802 tok)
- `heat_calc.py` — 换热器工艺计算请求/响应模型（POST /api/v1/heat/calculate）。 (~2987 tok)
- `heat.py` — HEAT 模块载荷 schema（批 4a · `TODO-039` · A2/A3 簇）。 (~1820 tok)
- `lineage.py` — 血缘图的契约（**具名 schema**）—— P9B-4 T0-D（TODO-136 · TODO-111 的一半）。 (~831 tok)
- `lock.py` — 编辑锁 API 的响应 schema（ADR-0048 §①⑤ · SPEC §6.21）。 (~404 tok)
- `notification.py` — 通知读 / 标已读 API 的响应 schema（SPEC P9A-NOT-001/005）。 (~1072 tok)
- `open_channel.py` — OPEN_CHANNEL Pydantic 请求/响应模型（SPEC §3.2.6 P6-3 Task 32）。 (~3706 tok)
- `payload_base.py` — 载荷 schema 的公共基座（批 4a · `TODO-039`）。 (~324 tok)
- `petroleum.py` — 石油馏分物性估算与虚拟组分切割请求/响应模型。 (~1596 tok)
- `pipe_calc.py` — PIPE 批 B 计算结果 Pydantic 请求/响应模型（12 入口）。 (~10737 tok)
- `pipe_class.py` — PipeClass API schemas（Pydantic v2；Task 1.9.1 / P2-STD-001）。 (~1561 tok)
- `pipe_import.py` — 管道编号规格与介质代码导入的响应模型。 (~177 tok)
- `pipe_line_list.py` — 管道一览表响应 schema（P10-C · T2 · TODO-159）。 (~1068 tok)
- `pms.py` — PMS 管道材料规格的请求/响应契约（P10-H · T2 · TODO-195）。 (~491 tok)
- `project_template.py` — Pydantic: ApprovalStep (~2934 tok)
- `project.py` — 项目 schema —— product_category 口径判据 + **项目创建**（P9B-2 · T-1）。 (~1513 tok)
- `property.py` — 物性相关的**具名**契约（P10-H · TODO-199）。 (~1124 tok)
- `psv_calc.py` — PSV 批 A 计算结果 Pydantic 请求/响应模型。 (~6850 tok)
- `psychro.py` — PSYCHRO Pydantic 请求/响应模型（P6-2 Task 26）。 (~10672 tok)
- `record_edits.py` — 编辑审计读端点的响应（TODO-066 · P9B-2 · T1）。 (~336 tok)
- `records_actions.py` — records 写端点的请求/响应 schema（P9A B4）。 (~2161 tok)
- `report_builder.py` — `/api/v1/report-builder` 的请求/响应模型（Phase 2）。 (~2072 tok)
- `report_style.py` — 报表**样式模型**（ADR-P8-001：样式驱动生成，替代 .dotx/.xltx 模板）。 (~1098 tok)
- `report.py` — `/api/v1/report` 的请求/响应模型。 (~1867 tok)
- `restriction.py` — 限制装置计算 Pydantic schema（P6-1 Task 14 / SPEC §3.2.2 + P6-2 S-01 闪蒸联动 + (~3151 tok)
- `signature_matrix.py` — 签署矩阵管理面的 schema（TODO-070 · P9A-DLV-011 T3）。 (~1556 tok)
- `stream_batch.py` — 批量「提交校对」的请求/响应契约（P9B-3b · D1~D6）。 (~814 tok)
- `stream_review_log.py` — 物流「校核记录」的响应契约（TODO-112 · P9B-4 紧急批次 T6）。 (~194 tok)
- `stream.py` — P3.2 SIM Stream / StreamStatePoint Pydantic v2 Schema（spec V1.6 §3.2 + §5.3）。 (~5892 tok)
- `system_settings.py` — 系统参数（§7.20.1）。 (~428 tok)
- `util.py` — S1-5b UTIL API schemas。 (~4466 tok)
- `workspace.py` — Workspace Pydantic schemas（Sprint 1）。 (~711 tok)

## pcs-backend/app/services/

- `actors.py` — `Actor` —— **最小 actor 包装**（从 `app/api/v1/config.py` 下沉 · TODO-286 + TODO-318 L1）。 (~339 tok)
- `ad_sync.py` — AD 同步（SPEC P9A-USR-001/002/003，ADR-0046 §⑤）。 (~1791 tok)
- `admin_user_service.py` — ADMIN 用户管理的**写入层**（SPEC P9A-ADM-002，ADR-0046 §⑤）。 (~681 tok)
- `advisory_lock.py` — Postgres advisory lock（事务级）防止并发状态转移。 (~1294 tok)
- `alias_registry.py` — P3.x SIM-30：组分别名注册表（spec §8.3：≥50 项常见别名）。 (~2899 tok)
- `atmosphere.py` — 项目**基准大气压**（批 L · TODO-260 · 裁决 L-D1「接项目 BEDD 气压」）。 (~4345 tok)
- `audit_service.py` — AuditService：审计统一入口（Issue 6 锁定）。 (~610 tok)
- `batch_c_calc_persist.py` — 批 C 计算结果落库 service（6 张表）。 (~3695 tok)
- `bedd_import.py` — BEDD / Basis of Design 多格式导入解析。 (~12830 tok)
- `bedd_version_service.py` — BEDD 版本：展平 / 差异 / 导入合并 / 创建送审 / 批准发布。 (~2945 tok)
- `broadcaster.py` — Redis pub/sub 实时推送（ADR-0049 §⑤）。 (~3013 tok)
- `calc_entry.py` — P4-0-3 计算入口守卫接线（TODO-038）。 (~1292 tok)
- `calc_lineage.py` — P4-0-1 统一计算记录收口（ADR-0031）。 (~5504 tok)
- `change_notice_service.py` — ChangeNoticeService — 变更单（RECORD_CHANGE）闭环（ADR-0008）。 (~12830 tok)
- `chedl_wrapper.py` — ChEDL 包装层（F-13-2 落地 + V1.9 GSTACK P0 修正）。 (~19614 tok)
- `cia_engine.py` — CIA 变更影响分析引擎（Sprint 3）。 (~11592 tok)
- `common_service.py` — CommonService — 物性查询 + 许用应力插值 + 介质安全数据 + 气体热值（P3.3 + P6-4 / spec §3.2.3）。 (~11529 tok)
- `component_cas.py` — 组分别名 → CAS 号（**域数据**）—— P10-C · T4（TODO-156）。 (~1393 tok)
- `component_name_resolver.py` — 组分名 → 规范名 + CAS（Excel / .out 导入共用）。 (~620 tok)
- `config_contract.py` — 配置 / 模板治理面 —— **跨语言契约快照**（裁决实施批 G · `TODO-326`）。 (~1390 tok)
- `conflict_resolver.py` — P3.2 SIM-7：三级冲突检测服务（spec V1.6 §3.4）。 (~7813 tok)
- `conflict_types.py` — 冲突检测的**公共类型**（Conflict / ConflictLevel / ConflictReport）。 (~686 tok)
- `deliverable_service.py` — 交付物读服务（P1-7+ D 模块 / P8 前置）。 (~2630 tok)
- `edit_guard.py` — 编辑冲突 guard：**能力声明 + 阶梯判定 + 编辑审计**（ADR-0048 §⑥ §⑦）。 (~3357 tok)
- `edit_lock.py` — 编辑锁：Redis 层的**悲观**互斥（ADR-0048 §①~⑤）。 (~2813 tok)
- `equip_lib_similarity.py` — 设备库相似度计算（UI-SPEC §7.16 / P7 S3-2）。 (~1485 tok)
- `equipment_code_import.py` — 设备编号模板导入（.doc/.docx/.xlsx/.xls/.txt）与标准模板下载。 (~3365 tok)
- `equipment_code_template_service.py` — EquipmentCodeTemplateService — 公司级 + 项目级设备编号模板服务。 (~5064 tok)
- `equipment_code_validator.py` — 设备编号格式验证规则（EQP-V01..V08）与编号校验。 (~2683 tok)
- `excel_parser.py` — P3.2 SIM-5：Excel 批量导入解析器（spec 第二部分）。 (~4464 tok)
- `excel_transposed_parser.py` — SIM Excel 单工作表转置格式解析器（样品 ``stream test.xlsx`` 口径）。 (~7277 tok)
- `exceptions.py` — PCS service 层统一异常。 (~1750 tok)
- `import_service.py` — P3.2 SIM-10：PRO/II + Excel 导入预览与落库服务（spec V1.6 §3.2 + §5.5）。 (~13187 tok)
- `ldap_client.py` — LDAP 简易封装。Task 9 用，Task 10 引入 mock 旁路。 (~1910 tok)
- `lineage_registry.py` — 血缘守卫的记录类型注册表（**派生**，不手抄）—— P9B-4 T0-D（TODO-136）。 (~778 tok)
- `lineage.py` — 血缘追踪（Sprint 3）。 (~3864 tok)
- `meta_service.py` — Meta API 服务层 — 枚举字典 + 状态机 + 权限码 + 错误码（P4.5 V1.1）。 (~6369 tok)
- `notification_query_service.py` — 通知读 / 标已读（ADR-0049 §① + §⑤ 约束 1）。 (~938 tok)
- `notification_recipients.py` — 角色 → 收件人解析（通知接线 C1b 与待办实时计算 C4 的**共用** helper）。 (~808 tok)
- `numbering_service.py` — NumberingService — 文档编号原子自增 + UNIQUE 约束防并发（Task 2.7）。 (~2473 tok)
- `outlet_stream.py` — P4-1-3 出口物流创建 helper（ADR-0022 集成点）。 (~1869 tok)
- `petroleum_stream.py` — 石油物流虚拟组分物性解析（PetroleumService 的物流/下游接入层）。 (~2233 tok)
- `phase_vocab.py` — 相态词表（**单一真源** · 批 L · TODO-263 · 裁决 L-D2「额外允许中文」）。 (~710 tok)
- `pipe_class_service.py` — PipeClassService — 管道等级 CRUD + 项目分配（Task 1.9.1 / P2-STD-001）。 (~8622 tok)
- `pipe_code_generator.py` — PipeCodeGenerator — 管道代码生成/验证（SUP-002 §11.5 + FMT-OPEN-01 scope）。 (~5188 tok)
- `pipe_import.py` — 介质代码（XLS/XLSX）与管道编号规格（DOC/DOCX/XLSX）导入。 (~6573 tok)
- `pms_service.py` — PMS 管道材料规格的数据访问（P10-H · T2 · TODO-195）。 (~1300 tok)
- `pressure_unit.py` — 压力单位口径（**单一真源** · 批 K · K-1）。 (~724 tok)
- `proii_composition.py` — PRO/II 组成 → **摩尔分率**（P10-C · T4 · TODO-156）。 (~958 tok)
- `proii_out_import.py` — PRO/II ``.out`` 单文件导入解析（无 ``.inp`` 时的尽力解析）。 (~4100 tok)
- `proii_parser.py` — P3.2 SIM-2：PRO/II .inp + .out 双文件解析器（spec V1.6 §3.2 + §3.3.2）。 (~34624 tok)
- `proii_rules.py` — TODO-035：PRO/II 导入校验规则（spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08 · 共 22 条）。 (~8681 tok)
- `project_template_service.py` — import: validate_config, load, get_default_pipe_class_ids, get_pipe_code_template_id + 4 more (~10811 tok)
- `property_auto_complete.py` — P3.2 SIM-21：物性自动补全（spec V1.6 §5.6 + §5.3）。 (~3108 tok)
- `record_capabilities.py` — 记录能力谓词（TODO-058 裁决，2026-10-20）。 (~922 tok)
- `record_snapshot_codec.py` — 记录快照的**数据编解码**（TODO-087）。 (~1917 tok)
- `record_submission.py` — 记录送审（DRAFT / CHECK_REJECTED → IN_APPROVAL）的共用 service。 (~1033 tok)
- `reversal_approval_service.py` — ReversalApprovalService — 反向签署 (REVERSAL_APPROVAL) 闭环（ADR-0010 + ADR-0002）。 (~3082 tok)
- `revision_sequence.py` — 版本序列计算（**纯函数** · 零 `app.*` import）。 (~3722 tok)
- `secondary_auth.py` — 二次认证（MFA 决议路径 B：AD 密码二次输入）。 (~882 tok)
- `signature_matrix_service.py` — 签署矩阵服务（P9A-DLV-007 · SUP-005 · ADR-0008）。 (~15523 tok)
- `state_machine.py` — 状态机（Sprint 2 核心）。 (~7631 tok)
- `stream_batch_service.py` — 批量「提交校对」（P9B-3b · 委员会裁决 5 的 D1~D6）。 (~5771 tok)
- `stream_review_log_service.py` — 读物流的「校核记录」（TODO-112 · P9B-4 紧急批次 T6）。 (~966 tok)
- `stream_service.py` — P3.2 SIM-4 + SIM-8 + SIM-13：StreamService 物流 / 状态点 CRUD + 状态机（spec V1.6 §3.2.3）。 (~13653 tok)
- `system_setting_service.py` — 系统参数读写（§7.20.1 · T4）。 (~1799 tok)
- `template_service.py` — TemplateService — 模板文件上传 + sha256 + Jinja2 渲染（Task 2.6）。 (~2353 tok)
- `todo_service.py` — 待办**实时计算**（ADR-0049 §② / SPEC P9A-NOT-002）。 (~2476 tok)
- `token_issuer.py` — 登录签发的**唯一**路径（ADR-0046 §③）。 (~2574 tok)
- `ui_schema_service.py` — uiSchema 服务 — 表单节点契约（P45-2-0 / Task 18.5）。 (~3261 tok)
- `unit_conversion.py` — 单位制换算因子（P10-K · W-1 · SPEC §7.5 单位制切换）。 (~944 tok)
- `user_project_service.py` — UserProjectService — 用户-项目关联管理 + 访问守卫 (P7-7+ BLOCKER-3 修复)。 (~3762 tok)
- `user_status_service.py` — 用户**账号状态**判定（P9B-4 T0-B · TODO-132 · 评审 #10）。 (~1246 tok)
- `workflow_progress_writer.py` — workflow_progress 的**唯一**写入口（ADR-0047 §① 🔒 / P9A-OBS-002）。 (~1082 tok)
- `workspace_service.py` — WorkspaceService（Sprint 1）。 (~2712 tok)

## pcs-backend/app/services/ai/

- `__init__.py` — AI 侧的服务层（P10-A · Task T10）。 (~47 tok)
- `arq_queue.py` — AI 审计的**入队**（P10-A · Task T10）—— **失败降级，不抛**。 (~1047 tok)

## pcs-backend/app/services/cool_tower/

- `cool_tower_persist_service.py` — COOL_TOWER CoolingTowerResult ORM 落库 service。 (~5816 tok)
- `fan_power.py` — COOL_TOWER 风机功率计算（§3.2.4.6）。 (~824 tok)

## pcs-backend/app/services/cost_est/

- `cost_est_persist_service.py` — COST_EST 计算结果持久化服务（SPEC §3.2.8，P6-3 Task 36）。 (~6023 tok)

## pcs-backend/app/services/cv/

- `cv_engine.py` — cv_engine IEC 60534-2-1 控制阀 Cv 计算核心（P6-1 Task 8）。 (~6999 tok)
- `cv_persist.py` — cv_persist 调节阀 Cv 计算结果落库 + 出口物流（P6-1 Task 9 / ADR-0022 / P6-1.5 C-07）。 (~2508 tok)
- `cv_phase_rules.py` — Cv 计算的**按相态必填参数**规则（TODO-274 · 清理计划 §1.4 · D8-A）。 (~582 tok)

## pcs-backend/app/services/deliverable/

- `artifact_publishers.py` — 交付物的**产出钩子**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。 (~790 tok)
- `issue.py` — 交付物**签发面**（签发簇 · TODO-098 拆分）。 (~7205 tok)
- `proxy.py` — 交付物**代录面 + 动作时间线**（TODO-098 拆分）。 (~3325 tok)
- `sign.py` — 交付物**签署面**（签署簇 · TODO-098 拆分）。 (~6048 tok)

## pcs-backend/app/services/equip_list/

- `issuance.py` — 设备一览表的**签发链接线**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。 (~1960 tok)
- `linkage.py` — 设备联动清扫（ADR-0025 · 裁决实施批 C · `TODO-238` Task 3）。 (~3579 tok)
- `persist_service.py` — S1-4b EQUIP_LIST persist service（bulk_sync + update + list helper）。 (~1900 tok)
- `publish_readiness.py` — **发布就绪度口径**（唯一真相源）—— 批 2 Task 1（盘点脚本）与 Task 4（发布闸）**共用**。 (~2247 tok)
- `publish.py` — 设备一览表的**发布期闸**（ADR-0025 · 裁决实施批 D · `TODO-240` · 批 2 `TODO-311`）。 (~5795 tok)
- `source_modules.py` — **来源模块共享真相源**（2026-12-15 · 裁决实施批 C · `TODO-238`）。 (~1250 tok)
- `source_resolver.py` — S1-4 R3: SourceModule → ORM class dispatcher。 (~1102 tok)
- `sync_service.py` — S1-4 EQUIP_LIST 同步服务（sync_from_source）。 (~1903 tok)

## pcs-backend/app/services/filtration/

- `filtration_persist_service.py` — FILTRATION 计算结果持久化服务（SPEC §3.2.7）。 (~4202 tok)

## pcs-backend/app/services/flare/

- `__init__.py` — P6-FLR 火炬系统 FLARE_SYS 模块。 (~1538 tok)
- `auto_fill.py` — 火炬计算输入自动取值（BEDD / 物流 / 热值 / 安全数据）。 (~3613 tok)
- `flare_persist_service.py` — FLARE_SYS FlareSystemResult ORM 落库 service。 (~3029 tok)
- `header_exact.py` — 严格按 WS-CA-PR-002 Rev.2 的等温可压缩气体管流压降计算。 (~2214 tok)
- `kod_exact.py` — 严格按 WS-CA-PR-012 的水平式火炬分液罐（KOD）尺寸与液滴沉降计算。 (~1529 tok)
- `noise_service.py` — C-23 FLARE 噪声（API 521 §6.4 + ISO 9613-2 + A 加权声压级）。 (~2188 tok)
- `stack_radiation.py` — 严格按 API RP 521 4th Ed. Para C.3 / WS-CA-PR-004 的火炬高度与辐射计算。 (~2081 tok)

## pcs-backend/app/services/flash/

- `flash_persist.py` — P4-1-3 FLASH 计算落库 + 状态点联动 + 出口物流（service 层）。 (~9432 tok)
- `saturation_helper.py` — P6-4 Task 4 (C-17) flash 端 saturation 交叉对账 stub（最小实现 / SPEC §3.2.5 §3.9.2）。 (~1402 tok)
- `thermo_factory.py` — thermo 抽象层 + 工厂（真实物性后端：thermo 0.6.1 + CoolProp 6.6.0）。 (~11599 tok)

## pcs-backend/app/services/heat/

- `heat_calc_service.py` — 换热器工艺计算 service（LMTD / ε-NTU / 传热与压降 / 面积与管数校核）。 (~11927 tok)
- `heat_data_service.py` — HeatResultsService 落库（P5-4-2 / Task 20）。 (~6229 tok)
- `htri_excel_parser.py` — HTRI 报表的 **Excel 版**解析。 (~3488 tok)

## pcs-backend/app/services/notifications/

- `__init__.py` — 通知写侧包（ADR-0049 §①）。 (~163 tok)
- `channel.py` — `NotificationChannel` 协议与 `DeliveryResult`（ADR-0049 §①）。 (~315 tok)
- `in_app.py` — `InAppChannel` —— 本版唯一的通知通道（ADR-0049 §①）。 (~556 tok)
- `notify.py` — 通知的**唯一写侧入口**（ADR-0049 §① + 用户 2026-10-20 裁决）。 (~1217 tok)
- `payload.py` — 通知载荷与 `detail_json` 的字段级 schema（ADR-0049 §① / P9A-DLV-010）。 (~722 tok)

## pcs-backend/app/services/open_channel/

- `open_channel_persist_service.py` — OPEN_CHANNEL 计算结果持久化服务（SPEC §3.2.6 P6-OPEN-001）。 (~5003 tok)

## pcs-backend/app/services/pipe/

- `__init__.py` — Pipe 计算服务包（P4-2+）。 (~772 tok)
- `eaton_cunliffe_service.py` — WS-CA-PR-016 湿气管线持液率与 slug catcher sizing（Eaton 1967 + Cunliffe 1978）。 (~3327 tok)
- `pipe_calc_persist.py` — PIPE 批 B 计算结果落库 service（12 张表）。 (~7282 tok)
- `pipe_chain_persist.py` — P4-2-5：链式管道压降落库 helper + 出口物流（piping_results + outlet_stream）。 (~3050 tok)
- `pipe_chain_service.py` — P4-2-5：链式管道压降服务（串/并联管段汇总 + 高程修正 + 单/两相路由）。 (~4545 tok)
- `pressure_drop_service.py` — P4-2-3：单相压降服务（Darcy-Weisbach + Colebrook + fittings K 值表 + 路由）。 (~6371 tok)
- `two_phase_persist.py` — P4-2-4：两相压降落库 helper（two_phase_results 表）。 (~800 tok)

## pcs-backend/app/services/pipe/_line_sizing/

- `__init__.py` — WS-CA-PR-001 单相管线水力计算子包（001 口径扩展）。 (~288 tok)
- `line_sizing.py` — Worley WS-CA-PR-001 单相管线水力计算（SI 口径）。 (~5671 tok)
- `tables.py` — Worley WS-CA-PR-001 单相管线参考表查表（管表 / 当量长度 / 粗糙度）。 (~2526 tok)

## pcs-backend/app/services/pipe_net/

- `__init__.py` — P4-3+ 管网计算服务包。 (~492 tok)
- `surge_pressure.py` — PIPE_NET 浪涌压力计算（SPEC §3.2.3 V1.8）。 (~2796 tok)

## pcs-backend/app/services/psv/

- `__init__.py` — P5-3 PSV 安全阀模块。 (~1989 tok)
- `api2000_emergency_service.py` — API 2000 7th Ed 储罐通风（emergency/fire/vacuum）工况（SPEC §3.5.1 V1.4）。 (~2635 tok)
- `api2000_normal_venting_service.py` — API 2000 储罐正常呼吸 / 热呼吸 + 润湿面积（Worley WS-CA-PR-024 对账补齐）。 (~4665 tok)
- `as1210_as1797_service.py` — WS-CA-PR-025 AS 1210 / AS 1797 主路径计算。 (~8327 tok)
- `as1210_overpressure_service.py` — AS 1210/1797 + 管破裂 + 控制阀失效工况（SPEC §3.7.2 V1.4）。 (~5970 tok)
- `breathing_valve_service.py` — P5-3-5 PSV 呼吸阀（API 2000 Venting Atmospheric and Low-Pressure Storage Tanks）。 (~1980 tok)
- `fire_case_service.py` — PSV 外部火灾工况泄放量计算。 (~3380 tok)
- `hg20570_cases_service.py` — HG/T 20570.2-95 §7 事故工况泄放量计算（除外部火灾外）。 (~6397 tok)
- `other_cases_service.py` — PSV 其他有标准闭式解的泄放工况。 (~1428 tok)
- `psv_calc_persist.py` — PSV 批 A 计算结果落库 service（5 张表）。 (~6134 tok)
- `psv_persist.py` — P5-3-6 PSV 计算落库 + outlet 流（service 层）。 (~9105 tok)
- `relief_aggregator_service.py` — P5-3-3 PSV 多工况叠加聚合。 (~1240 tok)
- `relief_area_service.py` — P5-3-4 PSV 泄放面积（API 520 + GB/T 12241 双路径 + ω 法两相流）。 (~6322 tok)
- `valve_selection_rules.py` — 安全阀选型规则校验 / 选型建议（HG/T 20570.2 资料 3.1–3.8）。 (~3146 tok)
- `valve_selection_types.py` — SUP-P5-PSV-002 V1.14 §3.2 类型定义 + ValidatedParams 容器。 (~2462 tok)
- `valve_validation.py` — SUP-P5-PSV-002 V1.14 §4.2 validate_valve_params（G7-G25 全拦截/警告）。 (~3739 tok)

## pcs-backend/app/services/psychro/

- `__init__.py` — PSYCHRO 湿空气计算 service（§3.2.5 P6-PSY-001）。 (~1237 tok)
- `glycol_dehydration_service.py` — TEG/DEG 甘醇脱水 service 主入口（P6-5 C-16 / P6-6A-6 / SPEC §3.9.1 V1.1）。 (~10543 tok)
- `hydrate_inhibition_service.py` — 水合物抑制（SPEC §3.9.4 V1.8）。 (~6013 tok)
- `natural_gas_water_content_service.py` — 天然气饱和水含量 service（对齐 WS-CA-PR-019）。 (~2224 tok)
- `psychro_persist_service.py` — PSYCHRO PsychroResult ORM 落库 service（P6-2 Task 26）。 (~3458 tok)

## pcs-backend/app/services/psychro/_glycol_dehydration/

- `reboilers.py` — 再沸器负荷 + 汽提气率 + 贫甘醇浓度子模块（P6-8 T1 / T4）。 (~4133 tok)

## pcs-backend/app/services/pump/

- `__init__.py` — P4-4-1 泵选型服务包 + P4-4-2 NPSHa 计算 + P4-4-3 泵曲线插值 + P4-4-4 PUMP 链。 (~353 tok)
- `pump_chain_service.py` — P4-4-4：PUMP 链核心算法（select_pump + calc_npsha + interpolate_curve 串联）。 (~2677 tok)
- `pump_sizing_service.py` — WS-CA-PR-015 泵选型汇总（设计流量 → 吸/排压力与压头 → NPSH → 功率 → 选型）。 (~3505 tok)
- `pump_system_service.py` — 泵排出口系统计算：管径选型、压降汇总、调节阀压降与净扬程。 (~2570 tok)

## pcs-backend/app/services/report/

- `arq_queue.py` — ARQ 入队 helper —— 把「怎么建 pool、传什么参数」收在一处。 (~1181 tok)
- `blocks.py` — 三个渲染器共用的中间表示（Block）。 (~600 tok)
- `builder_service.py` — REPORT_BUILDER 执行引擎（P8b b7）。 (~3541 tok)
- `collector.py` — 10 类报表的**声明**（SPEC §3.2.1(2)）。 (~1502 tok)
- `datasource_registry.py` — 数据源注册表 —— REPORT_BUILDER 可选数据源的**纯元数据**。 (~8487 tok)
- `definition_service.py` — 报表定义管理（REPORT_BUILDER 的定义侧，Phase 2 b2/b3）。 (~10586 tok)
- `detail_level.py` — detail_level 分级（ADR-0028「detail_level 选择」）。 (~785 tok)
- `paths.py` — 报表文件路径解析 —— **唯一**拼路径的地方。 (~414 tok)
- `qr.py` — 二维码内容组装 —— SPEC §3.2.1(3)。 (~822 tok)
- `query_engine.py` — 取数引擎 —— 过滤/排序/字段选择/NULL 处理的**唯一实现**。 (~3650 tok)
- `renderer_docx.py` — DOCX 渲染器 —— python-docx 直接构建。 (~1533 tok)
- `renderer_pdf.py` — PDF 渲染器 —— ReportLab Platypus 直接生成。 (~3712 tok)
- `renderer_xlsx.py` — XLSX 渲染器 —— XlsxWriter 流式写入。 (~1142 tok)
- `report_service.py` — 报表生成编排 —— 取数 → 渲染 → 落盘 → 记 `ReportFile` → 审计。 (~8468 tok)
- `style_service.py` — c6：样式写入 —— 版本化 + 回滚 + 两档权限（用户 2026-10-13 裁决）。 (~2574 tok)
- `style.py` — 报表样式的**行为**部分 —— ADR-P8-001：样式驱动生成，替代 .dotx/.xltx 模板。 (~1130 tok)
- `watermark.py` — 导出水印与格式分发（P8b b8）。 (~1326 tok)

## pcs-backend/app/services/restriction/

- `drain_orifice_service.py` — 排污孔板（drain orifice）计算（SPEC §3.6.2 + §3.7.2 V1.1）。 (~6219 tok)

## pcs-backend/app/services/sep_equip/

- `sep_equip_persist.py` — P5-2-4 sep_equip 计算落库 + outlet 流（service 层）。 (~1838 tok)

## pcs-backend/app/services/supplier/

- `deviation_report.py` — 偏差报告组装 + 确认门禁 + 导出 (P7 Sprint 4 S4-2 / SPEC V1.4 §3.2.4). (~3949 tok)

## pcs-backend/app/services/util/

- `persist_service.py` — S1-5b UTIL persist service。 (~1373 tok)
- `source_aggregator.py` — S1-5b SourceModule → 13 类公用工程 consumption_json 聚合。 (~1848 tok)
- `utility_energy_summary_service.py` — P7 Sprint 2 T5: 综合能耗汇总 service (utility_energy_summary). (~10715 tok)

## pcs-backend/app/services/vessel/

- `vertical_two_phase_separator_service.py` — WS-CA-PR-008 立式两相分离器 sizing（纯计算）。 (~4899 tok)
- `vessel_persist.py` — P5-1-4 vessel 计算落库 + outlet 流（service 层）。 (~2810 tok)
- `vessel_service.py` — P5-1 vessel_service（Souders-Brown + 流体力学）。 (~14096 tok)

## pcs-backend/app/workers/

- `ad_sync_tasks.py` — AD 同步的 ARQ 任务（SPEC P9A-USR-002 的「定时任务」）。 (~282 tok)
- `ai_audit_tasks.py` — AI 审计的**写库**任务（P10-A · Task T10）—— **幂等**。 (~2029 tok)
- `cia_tasks.py` — ARQ CIA 定时任务（Sprint 3）。 (~943 tok)
- `edit_guard_tasks.py` — 并发令牌自检（ADR-0048 §⑥ 的残留风险，ARQ cron）。 (~226 tok)
- `notification_tasks.py` — 通知保留期清理（ADR-0049 §④ / SPEC P9A-NOT-004，ARQ cron）。 (~332 tok)
- `report_builder_tasks.py` — ARQ：自定义报表定义执行任务（b7）。 (~2890 tok)
- `report_tasks.py` — ARQ 报表异步生成任务。 (~4341 tok)
- `worker.py` — ARQ WorkerSettings（Sprint 1 + Sprint 3）。 (~3112 tok)

## pcs-backend/data/

- `deg_constants_provenance.json` (~987 tok)
- `surge_reference_tables.json` (~673 tok)

## pcs-backend/docs/audit/

- `equip-list-publish-readiness-verdicts.md` — 发布就绪度盘点 · **处置登记**（批 2 · Task 1 · `TODO-311` 前置） (~556 tok)

## pcs-backend/scripts/

- `_alembic_on_db.py` — 在**指定库**上跑 alembic（**一库一进程** · 裁决实施批 I 闸门用）。 (~460 tok)
- `_apply_guard_msgs.py` — **一次性**工具：给 29 处守卫调用补 `not_found_message` / `not_found_code`。 (~1376 tok)
- `_purge.py` — 按外键**自动**算出删除顺序 ⇒ 删掉「种子集合」的行（**共用核心**）。 (~3495 tok)
- `_qa_alembic_one_db.py` — QA 辅助：**一库一进程**跑 alembic check + 直查库确认 revision。 (~594 tok)
- `_tmp_dbchk.py` (~151 tok)
- `_tmp_dbq.py` (~124 tok)
- `_tmp_grant_migrate.py` — 临时工具：给指定测试文件里的「带 project_id 参数的测试」补 (~586 tok)
- `_verify_batch_i_dbs.py` — 直查库验证（裁决实施批 I 批末闸门用 · **一库一进程**）。 (~485 tok)
- `audit_equip_list_publish_readiness.py` — **设备一览表发布就绪度盘点**（只读 · 可复跑）—— 批 2 Task 1（`TODO-311` 前置）。 (~3709 tok)
- `audit_guard_candidates.py` — TODO-129 后半 —— **候选 ⇄ 判定表**的对账闸（可复跑）。 (~1169 tok)
- `audit_list_endpoints.py` — **守卫覆盖审计**的端点枚举（P10-F · F3）。 (~10480 tok)
- `backfill_atmosphere_pa.py` — 把**存量行**的基准大气压**冻结**（批 M · TODO-264 · 幂等）。 (~977 tok)
- `backfill_calc_results_atmosphere_pa.py` — 把**存量计算结果行**的基准大气压**冻结**（批 Q · TODO-269 · 幂等）。 (~1175 tok)
- `backfill_calc_results_atmosphere_source.py` — 把**存量计算结果行**的**基准来源**补齐（批 S2j · TODO-271 · 幂等）。 (~1413 tok)
- `backfill_data_sheet_json_record_hash.py` — 把批 4b（`TODO-026`）加列后的**存量行**并发令牌 + CIA 基线刷回来（幂等）。 (~2215 tok)
- `backfill_report_file_sha256.py` — 回填存量 `report_files.file_sha256`（`TODO-297` · 裁决实施批 I · T8）。 (~1369 tok)
- `backup_restore_drill.py` — 备份**演练**：把库 dump 出来 ⇒ 再恢复到一个临时库 ⇒ ⇒ **验证恢复出来的库能用**。 (~3350 tok)
- `build_report_font.py` — 从 OFL 可变字体派生 reportlab 能用的静态 CJK 字体。 (~995 tok)
- `check_alert_rules.sh` — 告警规则的**可执行断言**（P10-F · F5-T1 · 2026-12-01） (~448 tok)
- `check_docstring_coverage.py` — **代码注释覆盖率**闸门（双 gate）—— P10-E · E3 · SPEC §3.2.6（P10-KT-001）。 (~1223 tok)
- `check_migration_idempotency.py` — 检查 alembic migrations 是否用 if_exists / if_not_exists (F-P3-002 fix). (~1778 tok)
- `check_openapi_payload_coverage.py` — API 载荷结构覆盖率闸 —— 前端类型能不能自动生成，就看这里。 (~1912 tok)
- `check_payload_model_coverage.py` — 描述文本覆盖率闸 —— 本体论 §3.4 约束② 的可落地形态. (~1620 tok)
- `check_report_font.py` — 部署侧报表字体自检（TODO-045）。 (~715 tok)
- `check_schema_parity.py` — 两库 schema 版本**与代码 head** 对齐的发布前闸门 —— P10-B 评审 **#20 / #21**。 (~1644 tok)
- `clean_e2e_residue.py` — 清理 **E2E 流程级测试残留**（`pcs_pgtest` 的 public schema）—— TODO-154 剩的那一半。 (~2417 tok)
- `compose_lane_lock.sh` — 一次性写者（compose 的 `migrate` / `seed`）的**容器侧**车道锁。 (~692 tok)
- `compose_test_stack.sh` — **真跑一遍**测试栈（migrate + seed）并**直查库**验证结果。 (~1298 tok)
- `default_lane_skip_baseline.txt` (~2324 tok)
- `docker_apt_security_upgrade.sh` — 把 **Debian 的安全更新**吸收进镜像层（TODO-221）。 (~572 tok)
- `ensure_lane_db.py` — 真库车道的**库自检**（幂等）—— 建库 + 对齐到 head。 (~478 tok)
- `gate_alembic_check.py` — alembic 漂移闸门（ORM ↔ 迁移漂移）—— P9-Prep PP-5。 (~638 tok)
- `gen_compact_orm.py` — 从 ORM metadata 生成 `docs/schema_compact_orm.md`（TODO-103 · P9B-3 · T1）。 (~1644 tok)
- `gen_module_dependencies.py` — /*.py` ⇒ ⇒ ⇒ 返回 (层→层依赖, 模块→模块依赖)。""" (~1971 tok)
- `guard_candidate_verdicts.py` — TODO-129 后半 —— **审计候选的逐条判定表**（`role_only` / `none` 两态）。 (~6258 tok)
- `lane_db.py` — 真库车道的**库管理**（建库 · 删库 · 跑 alembic）—— 一处真相源。 (~827 tok)
- `lane_lock_holder.sh` — 打印**持锁者**（PID + 命令行）⇒ 锁冲突时**一眼看出是谁占着**（TODO-237）。 (~863 tok)
- `migrate_legacy_user_ids.py` — 迁移「遗留账号」（`user_id` ≠ 派生值）⇒ ⇒ 授权与审计都转到派生 id。 (~4854 tok)
- `p6_6_extract_reference.py` — P6-6A Task 0：Reference 24 XLS（OLE2 .xls）全量提取 → JSON dump。 (~1729 tok)
- `p7_open_009_t0_seed_energy_conversion_factors.py` — t**) GB 30251-2024 附录A 序号4 — " (~3764 tok)
- `p7_open_012_t5_r1_verification.py` — P7 Sprint 2 T5 ≤2% 验收脚本（示例加氢 XLS R1 重算对比）。 (~4491 tok)
- `p7_open_016_config_conformance_audit.py` — PCS 折标系数 vs GB 30251-2024 附录A 表A.1 一致性审计. (~3146 tok)
- `p7_s3_003_backfill_config_audit.py` — F-P0-001 R1 audit backfill (P7 Sprint 3 / Issue 6). (~1249 tok)
- `pytest_default.sh` — **默认车道**的唯一入口（TODO-319 · 裁决实施批 F · Task 5）。 (~1331 tok)
- `pytest_e2e.sh` — E2E 车道（隔离 schema · 真 PG）的唯一入口 —— P10-B。 (~422 tok)
- `pytest_pcs_test.sh` — 真库专属车道（库名 `pcs_test`）的唯一入口。 (~327 tok)
- `pytest_pg.sh` — 唯一的 PG 车道入口（TODO-099 · 委员会 2026-11-02 裁决 4）。 (~1574 tok)
- `report_config_asset_garbage.py` — 配置资产**疑似垃圾**判定报告（`TODO-316` · 裁决实施批 I · T8 · 口径修于批 J）。 (~2541 tok)
- `report_heat_coverage.py` — c5：HEAT DETAIL 字段覆盖率（目标 ≥95%）。 (~6477 tok)
- `run_gate.py` — 跑一条闸门命令并报告**它自己**的退出码（TODO-050）。 (~752 tok)
- `run_real_backend_e2e.sh` — 真后端 Playwright 车道 —— **一条脚本**跑完五步（TODO-235）。 (~813 tok)
- `seed_e2e_data.py` — E2E 种子数据（P10-A · Task T2）—— **幂等**。 (~2797 tok)
- `seed_e2e_flows.py` — 流程级 E2E 种子 —— P10-B（`scripts/seed_e2e_flows.py`）。 (~11091 tok)
- `seed_equip_list_issuance_matrix.py` — 给项目补「设备一览表 · 签发」矩阵绑定（幂等）—— 批 2 Task 6 · `TODO-308`。 (~1548 tok)
- `seed_project_templates.py` — 种**项目模板** + 一个**未占用的 FORMAL 工作区**（幂等）—— P10-K · W-0。 (~3614 tok)
- `seed_user_project_access.py` — 给「指定用户名 × 指定项目」授权（幂等）—— P9B-4 紧急批次 T0。 (~1468 tok)
- `serve_e2e_backend.sh` — 真后端通道的**后端**起服脚本 —— P10-B 评审 #23。 (~730 tok)
- `verify_component_cas.py` — **联网**核对 `component_cas.py` 的 CAS 号（TODO-196 · bug-2197）。 (~2784 tok)

## pcs-backend/tests/

- `conftest.py` — Sprint 1 + P2 共享测试 fixtures。 (~13238 tok)
- `guard_matrix_common.py` — 守卫矩阵的**共用件**（S1 · request-pid 与 S2 · record-scoped 共用）。 (~5908 tok)
- `guard_matrix_s2e_specs.py` — 批 S2e —— **最后 25 个** record-scoped 端点的种子规格。 (~7603 tok)
- `guard_matrix_s2g_specs.py` — 批 S2g —— **TODO-273**（审计工具的跨模块 service 层盲区）修完后**新露出的**端点。 (~4355 tok)
- `guard_matrix_s2h_specs.py` — 批 S2h —— **TODO-129 后半**：工具补盲后**新露出的** record-scoped 端点。 (~1369 tok)
- `guard_matrix_s2i_specs.py` — 批 S2i —— **TODO-275**：`locks` ×3 的 record-scoped 规格。 (~750 tok)
- `guard_matrix_s2m_specs.py` — 批 S2m —— **`report/styles` 族**（3 条）的 record-scoped 规格。 (~724 tok)
- `guard_matrix_s2n_specs.py` — 批 S2n —— **`POST /equipment-list/{equipment_id}/restore`**（1 条）的 record-scoped 规格。 (~523 tok)
- `guard_matrix_s2o_specs.py` — 批 S2o —— PSV / Vessel calculate/results（4 条）record-scoped 规格。 (~1007 tok)
- `guard_matrix_s2p_specs.py` — 批 S2p —— AACE Class 4 估算记录级端点（2 条）的种子规格。 (~591 tok)
- `guard_matrix_s2q_specs.py` — 批 S2q —— 石油虚拟组分物流级端点（3 条）record-scoped 规格。 (~509 tok)
- `guard_matrix_spec.py` — 守卫矩阵的**框架件**（`S2Spec` + 种子构造 + URL/请求体构造）。 (~4725 tok)
- `lane_guards.py` — **车道守卫** —— 一处真相源。 (~755 tok)
- `lock_seed.py` — `/locks` 端点的**记录种子**（批 S2i · TODO-275）。 (~804 tok)
- `merkel_inputs.py` — Merkel 的 4 个入参 + 服务端重算值（批 S2j · TODO-271）。 (~217 tok)
- `migration_chain.py` — 迁移链解析 —— 「head 链上最后一次动某条 CHECK 的迁移是哪一条」的机械答案。 (~1162 tok)
- `mutation.py` — 变异测试的元断言工具（用户 2026-10-09 审查引入；2026-10-13 扩充）。 (~1499 tok)
- `pms_doc_fixtures.py` — 测试用迷你 PMS Word 模板生成器（不使用 sample/ 下的真实文档）。 (~888 tok)
- `test_audit_guard.py` — P7-7+ BLOCKER-3 guard 集成测试 — /equipment-deletion-audit 端点. (~1038 tok)
- `test_audit_query.py` — F-P2-009 Sprint 3: Audit Query 后端测试 (Issue 5 错误路径 + Issue 7 混合 RBAC). (~4099 tok)
- `test_batch1_guard_mutation.py` — 批 1 新守卫的**变异自证**（清理计划 §1.6 ⑨ · 2026-12-13）。 (~3671 tok)
- `test_cia_event_decoupling.py` — CIAEngine 3 处直调 state_machine 改走事件触发 (P7 Sprint 4 S4-0 Step 5). (~2906 tok)
- `test_cia_tasks.py` — CIA ARQ 定时任务测试（Sprint 3）。 (~2184 tok)
- `test_cia.py` — CIA 引擎 + 链式传播 + 设备联动测试（Sprint 3）。 (~5538 tok)
- `test_deliverable_type_vocabulary.py` — CALC_BOOK**/…` | **笔误**（代码里没有这个值）| (~1498 tok)
- `test_deliverables_api.py` — 交付物读端点测试（P1-7+ D 模块 / P8 前置）。 (~3116 tok)
- `test_errors.py` — 全局异常信封测试：404 / 405 / 422 均走 ErrorResponse 信封（code/trace_id 字段断言）。 (~525 tok)
- `test_health.py` — 健康检查端点测试：database up/down 与未捕获异常均走 ErrorResponse 信封。 (~773 tok)
- `test_jwt_production.py` — F-P3-001 Sprint 3: JWT production hardening + LDAP fail-closed 测试. (~3253 tok)
- `test_lane_isolation.py` — **默认车道**的隔离性（P10-F · F2-T5 · 评审期间新发现）。 (~2089 tok)
- `test_lineage_api.py` — Lineage API 端到端测试（Sprint 3）。 (~2363 tok)
- `test_lineage.py` — Lineage 单元/集成测试（Sprint 3）。 (~5878 tok)
- `test_mock_auth.py` — Mock auth + 生产环境禁用契约 + **双闸**（T0-F · TODO-135）。 (~2399 tok)
- `test_pyproject_optional_deps.py` — `pyproject.toml` 的 **AI 可选依赖组**（TODO-146 · 清理计划 §146）守卫。 (~711 tok)
- `test_rbac_audit.py` — F-P3-001 checklist #5: RBAC 401/403 audit log + per-IP rate limit 测试. (~3449 tok)
- `test_records.py` — Records API 端到端（Sprint 2）。 (~2260 tok)
- `test_schema.py` — V3.1 Schema 层契约：表数量、关键约束、ADR-0023 复合键。 (~3734 tok)
- `test_sqlite_check_constraint_overrides.py` — conftest 里 SQLite CHECK 替身与 PostgreSQL 原式的**语义等价性**。 (~1860 tok)
- `test_state_machine.py` — Sprint 2 状态机守卫测试（ALLOWED_TRANSITIONS 矩阵）。 (~4498 tok)
- `test_strict_client_ratchet.py` — **`strict_client` 覆盖的棘轮**（P10-F · F3 · 2026-11-18 人裁决）。 (~2242 tok)
- `test_token_issuer_endpoints.py` — 两个签发端点 + refresh 的 tv 比对 —— service 层的断言不够，端点才是真实入口。 (~1009 tok)
- `test_token_issuer.py` — `issue_tokens()` 的测试 —— ADR-0046 §③ 的三条断言在两条路径上都要成立。 (~2889 tok)
- `test_workspace_archive.py` — F-P3-003 Sprint 3: Workspace archive PATCH 端点测试. (~1272 tok)
- `test_workspace.py` — Workspace API/服务测试。 (~819 tok)
- `tmp_probe_counts.py` — 临时探针 —— 打印两个「禁 N+1」用例的真实 SELECT 列表（用完删）。 (~404 tok)
- `tmp_probe_counts2.py` — 临时探针 —— 打印 progress aggregate 用例的真实 SELECT（用完删）。 (~365 tok)
- `tmp_probe_revise.py` — 临时探针：项目级 ACTIVE 样式的 revise 会不会撞部分唯一索引。 (~313 tok)

## pcs-backend/tests/alembic/

- `pg_iso.py` — 真 PG 上的**隔离 schema** 工具（引擎级迁移验证用 · 2026-12-13）。 (~1070 tok)
- `test_p10_001_ai_audit_fields.py` — `p10_001`（ai_audit_log 加 P10 请求审计列）的迁移形状断言 —— P10-A Task T7。 (~1819 tok)
- `test_p10_010_numeric_rev_unique.py` — p10_010 的 schema 断言 —— 「同一交付物内**数字 rev** 唯一」（TODO-254）。 (~1748 tok)
- `test_p10_011_current_rev_comment.py` — p10_011 的断言 —— `deliverables.current_rev` 的**列注释**改成实际词表 (~1261 tok)
- `test_p10_012_version_sequence_config_and_description.py` — p10_012 的断言 —— 版本序列三处落地（批 I · TODO-255 / 256 / 257）。 (~2619 tok)
- `test_p10_013_version_sequence_flags_and_version_description.py` — p10_013 的断言 —— 版本序列配置三项 + `version_description` 改名（批 J）。 (~2046 tok)
- `test_p10_014_streams_atmosphere_pa.py` — p10_014 的断言 —— 基准大气压**快照列** `atmosphere_pa`（批 M · TODO-264）。 (~1922 tok)
- `test_p10_015_calc_results_atmosphere_pa.py` — p10_015 的断言 —— 计算结果表的**基准大气压快照列**（批 Q · TODO-269）。 (~2045 tok)
- `test_p10_017_registry_key_backfill.py` — p10_017 步骤 ⑤⑥：**注册表键 → 类名**的回填守卫（TODO-055 / TODO-062）。 (~3599 tok)
- `test_p10_017_stream_source_vocab_rename.py` — p10_017：`streams.source_type` 词表改名（`MANUAL_ENTRY`→`MANUAL` · `LAB_REPORT`→`LAB`）。 (~4742 tok)
- `test_p10_019_stream_state_points_source_vocab.py` — `p10_019`（`stream_state_points.source_type` 回填 + 装 CHECK）的结构与引擎级自检。 (~2036 tok)
- `test_p10_020_report_files_dup_of.py` — `p10_020`（`report_files.dup_of` 复用指针列）的结构与引擎级自检。 (~2195 tok)
- `test_p10_026_data_lineage_source_check.py` — `p10_026`（`data_lineage.source` 的 CHECK 约束）的结构与引擎级自检。 (~2247 tok)
- `test_p10_035_cia_scan_indexes.py` — p10_035：CIA 扫描 / 最新基线查询索引（批 R3 · #15/#16）。 (~378 tok)
- `test_p10_036_stream_energy_density_fields.py` — p10_036：streams 能流 / 焓流率 / 摩尔密度列。 (~365 tok)
- `test_p8_011_streams_vocab.py` — `streams` 词表 CHECK 的迁移（p8_011）的结构自检。 (~2876 tok)
- `test_p9_001_users_token_version.py` — P9A 迁移基座的 schema 断言 —— 防「ORM 写了但没迁移」与「迁移写了但 ORM 没跟上」。 (~389 tok)
- `test_p9_002_workflow_progress.py` — P9A 迁移基座的 schema 断言 —— workflow_progress（SPEC P9A-OBS-001 + ADR-0047）。 (~1500 tok)
- `test_p9_005_notifications.py` — P9A C0 迁移基座的 schema 断言 —— notifications（ADR-0049 §①/§③）。 (~2183 tok)
- `test_p9_006_backfill_schema_drift.py` — p9_006 的回填必须在「ORM 比迁移先加了列」的 schema 上也能跑。 (~1530 tok)
- `test_p9_006_cost_est_record_hash.py` — P9A-4 D0 迁移基座的 schema 断言 —— cost_est_results.record_hash（ADR-0048 §⑥）。 (~1740 tok)
- `test_p9_007_cost_est_project_id.py` — `p9_007`（cost_est_results 补 project_id）的迁移形状断言 —— P9A-5 Task B。 (~981 tok)
- `test_p9_008_project_matrix_binding_unique.py` — P9A-DLV-011 T2 迁移基座的 schema 断言 —— (project_id, module) 唯一约束。 (~1072 tok)
- `test_p9_013_bind_default_record_matrix.py` — `p9_013`（存量项目回填默认 RECORD 矩阵）的迁移形状断言 —— P9B-2 · Batch F。 (~3809 tok)
- `test_p9_014_record_approval_chain_snapshot.py` — `p9_014`（记录表加 `approval_chain_snapshot`）的迁移形状断言 —— P9B-2F（评审 #5）。 (~3580 tok)

## pcs-backend/tests/api/v1/

- `test_404_message_alignment.py` — **404 文案逐字同形**（2026-11-23 · P10-I · T2 · TODO-187b）。 (~4093 tok)
- `test_a3_3_layering_regression.py` — 批 A3-3（T3 + T4-b/c）的**行为回归**—— 搬家不许改行为。 (~1576 tok)
- `test_actual_data_confirmation_api.py` — 核算与更新流程 API (P7 Sprint 4 Task S4-3). (~2767 tok)
- `test_admin_user_roles.py` — ADMIN「角色分配」端点（TODO-092 · 批 A1）。 (~2709 tok)
- `test_admin_users.py` — ADMIN 用户端点（SPEC P9A-ADM-001/002，ADR-0046 §⑤）。 (~1181 tok)
- `test_ai_audit_middleware.py` — AI 审计中间件（P10-A · Task T11 · Review Focus #1 #2）。 (~4139 tok)
- `test_ai_project_role_guard.py` — AI 端点的**项目角色闸**（批 2 Task 11 · `TODO-150`）。 (~2307 tok)
- `test_ai_routes.py` — AI 路由骨架（P10-A · Task T9）。 (~2950 tok)
- `test_batch_c_calc_api.py` — 批 C：6 个入口 × calculate / results / GET results + 参考端点契约测试。 (~2446 tok)
- `test_batch_endpoints_404_contract.py` — 两个批量端点的 **404 响应体必须在契约里有形状**（评审 MINOR · M-7）。 (~757 tok)
- `test_bedd_api.py` — BEDD 版本 / 导入 / 审批 API 测试。 (~5211 tok)
- `test_calc_outlet_lookup.py` — 同一源流**算两次** ⇒ 计算端点必须仍然成功（2026-12-13 · 清理计划 §1.7 收口时发现）。 (~1674 tok)
- `test_change_impact_all_modules.py` — `confirm-recalc` 放行 8 个来源模块（批 2 Task 10 · `TODO-307` **仅 M8**）。 (~1466 tok)
- `test_change_impact_confirm.py` — CIA 哈希判定分流 + manual-adjust 的端到端测试 —— P9A-4 D3（P9A-CIA-001/002）。 (~2805 tok)
- `test_change_impact_manual_restore_equipment.py` — 显式人工恢复来源 STALE 时联动设备回 CHECKED（批 6 · TODO-345）。 (~849 tok)
- `test_change_notice_api.py` — 变更单闭环端点测试（TODO-068 · P9A-DLV-011 T4 · ADR-0002 / ADR-0008）。 (~10097 tok)
- `test_client_auto_grant.py` — 批 S2m · T4 —— **路线 D 的规格测试**：默认 `client` 的「自动补授权」语义。 (~1927 tok)
- `test_client_fixture_usage_guard.py` — ` ⇒ ⇒ ⇒ `tests/services/**` · `tests/test_*.py` (~2818 tok)
- `test_compute_endpoints_no_5xx.py` — 纯计算端点「缺省输入 ⇒ **不许 5xx**」棘轮（TODO-272 ③）。 (~808 tok)
- `test_config_assets_list.py` — `GET /api/v1/config/assets` 列表端点（2026-10-19，TODO-040）。 (~2281 tok)
- `test_config_role_gates.py` — `config.py` **每一条**角色闸都要有 403 断言（TODO-173）。 (~1585 tok)
- `test_cool_tower_api.py` — P6-2 Task 25 COOL_TOWER API 端点契约测试。 (~4113 tok)
- `test_cool_tower_merkel_api_s2j.py` — 批 S2j —— TODO-271：`merkel_integral` 落库口径的**契约层**断言。 (~976 tok)
- `test_cool_tower_merkel_api.py` — POST /api/v1/cool-tower/merkel（批 N · TODO-267 接线；批 P · 守卫用例真测）。 (~2250 tok)
- `test_cool_tower_tag_duplicate_s2k.py` — 批 S2k · D5 —— `cooling_tower_results.tag_number` 重复 ⇒ **409**（不是 500）。 (~2042 tok)
- `test_cost_est_aace_api.py` — AACE Class 4 全投资估算 API 测试。 (~1600 tok)
- `test_cost_est_project_isolation.py` — `CostEstResult` 的项目隔离 —— P9A-5 Task B（TODO-061）。 (~3301 tok)
- `test_customer_approval_proxy_gate.py` — 代录**闸**（`customer_approval.proxy_allowed`）的测试（裁决实施批 E · E6/E7）。 (~1654 tok)
- `test_cv_api.py` — P6-1 Task 10: cv_api POST /api/v1/cv/calculate 端点契约测试。 (~3399 tok)
- `test_cv_gas_phase.py` — Cv 计算的**气体相态**路径（TODO-274 · 清理计划 §1.4 · D8-A）。 (~1940 tok)
- `test_deliverable_actions.py` — `GET /deliverables/{id}/actions` 测试（P9A B4d）。 (~2733 tok)
- `test_deliverable_customer_approval_proxy.py` — 代录客户批准端点测试（P9A B3 / SPEC P9A-DLV-008 / ADR-0007）。 (~4358 tok)
- `test_deliverable_issue.py` — 交付物 issue 端点测试（P9A B1 / SPEC P9A-DLV-001·002·003）。 (~6979 tok)
- `test_deliverable_matrix_scope_gate.py` — 签署矩阵的 `doc_type` / `version_purpose` **不再���死词表**（`TODO-291` #9）。 (~3360 tok)
- `test_deliverable_sign_concurrency_pg.py` — `sign_step` 并发的**真行锁**验证（PG 车道 · TODO-093）。 (~2984 tok)
- `test_deliverable_sign_status_vocabulary.py` — 交付物 `sign_status` 的**词表必须在契约产物里** —— P9B-2F（评审 #6）。 (~674 tok)
- `test_deliverable_sign_step.py` — 交付物 sign-step 端点测试（P9A B2 / SPEC P9A-DLV-007）。 (~9106 tok)
- `test_deliverable_type_enum.py` — `GET /deliverables?deliverable_type=` 的**词表校验**（TODO-291 #7）。 (~1574 tok)
- `test_deliverables_current_version.py` — 交付物「当前版本 id」（P9B-1 Task T0）。 (~3212 tok)
- `test_deliverables_progress_aggregate.py` — TODO-065 聚合进度端点（`GET /deliverables/{id}/progress`）—— P9B-2 · T0。 (~4505 tok)
- `test_disabled_user_endpoints.py` — **停用覆盖面**：`current_user` 背后的 7 个端点（P9B-4 评审 #16）。 (~1044 tok)
- `test_edit_acl_order.py` — 编辑端点的**鉴权顺序**守卫 —— P9A-4 D2 修的既有越权洞。 (~1157 tok)
- `test_edit_conflict.py` — 编辑冲突的**接线**测试 —— P9A-4 D2（ADR-0048 §⑥ §⑦）。 (~2340 tok)
- `test_edit_lock_api.py` — 编辑锁 API 测试 —— P9A-4 D1（ADR-0048 §①⑤ · SPEC §6.21）。 (~2885 tok)
- `test_equip_lib.py` — test_settle_creates_category6_draft, test_settle_validation_missing_material, test_search_returns_on (~3212 tok)
- `test_equip_list_access.py` — **设备台账的项目授权**（P10-C · T3 · 2026-11-19）。 (~4442 tok)
- `test_equip_list_publish.py` — **发布端点**（ADR-0025 · 裁决实施批 D · `TODO-240` Task 2）。 (~5009 tok)
- `test_equip_list_query_params.py` — `GET /api/v1/equipment-list` 的查询参数 —— **唯一真相是活端点**（TODO-281）。 (~840 tok)
- `test_equip_list_restore.py` — **人工恢复**已作废设备（批 2 Task 8 · `TODO-301` ② · 裁决 A3-①）。 (~2624 tok)
- `test_equip_list_status_vocab.py` — `GET /api/v1/equipment-list` 的 `equipment_status` **词表校验**（TODO-239②）。 (~1414 tok)
- `test_equip_list.py` — S1-4b EQUIP_LIST API 测试（in-memory SQLite + httpx async client）。 (~7575 tok)
- `test_equipment_codes.py` — 设备编号模板 API 集成测试。 (~1864 tok)
- `test_error_envelope_convergence.py` — 错误信封收敛（批 L · TODO-262）的棘轮。 (~2416 tok)
- `test_execution_poll_contract.py` — b11：执行时序契约 —— `task_id` 必须能查到 `report_file_id`。 (~663 tok)
- `test_filtration_api.py` — P6-3 Task 34 FILTRATION API 端点契约测试（SPEC §3.2.7）。 (~4213 tok)
- `test_flare_exact_api.py` — 火炬精确模式（WS-CA-PR 样表）与自动取值 API 契约测试。 (~4078 tok)
- `test_flare_persist_api.py` — P6-2 Task 23 FLARE_SYS flare_persist + flare_tip API 端点契约测试。 (~3966 tok)
- `test_flash_api.py` — P4-1-3 FLASH API + 落库 + 状态点联动 + 出口物流 集成测试。 (~8593 tok)
- `test_gas_media_and_low_temp_heat_api.py` — 工艺气体 / 低温热 CRUD API 测试 (P7-6B 收尾). (~2722 tok)
- `test_guard_code_unification.py` — **守卫码统一**（TODO-192 #9）+ **守卫参数形状修复**（D12-C） (~1812 tok)
- `test_guard_gaps_s2h.py` — 批 S2h —— TODO-129 后半：**4 条真缺口**的手写守卫断言（`strict_client`）。 (~3994 tok)
- `test_guard_matrix_s2.py` — 批 S2 —— **记录级**（record-scoped）守卫矩阵。 (~4589 tok)
- `test_guard_matrix_strict.py` — **泛型守卫矩阵**（批 S1 · TODO-128）。 (~12274 tok)
- `test_health_ai.py` — `GET /api/v1/health/ai`（P10-A · Task T12）。 (~1282 tok)
- `test_heat_import_excel.py` — `POST /heat/import-htri` 接受 HTRI 的 **Excel 版**报表。 (~1281 tok)
- `test_imports_api.py` — P3.2 SIM-10 + P3.x SIM-14：PRO/II + Excel 导入 stateful preview/commit API 测试。 (~6248 tok)
- `test_imports_excel_template_version.py` — TODO-034：Excel 模板版本的**端点层**契约（API 层）。 (~1164 tok)
- `test_issuance_matrix_bindings_api.py` — **签发链**矩阵绑定的端点面（批 2 · Task 2b）。 (~2873 tok)
- `test_lineage_by_source_ref.py` — 物流血缘的「按源引用查」+ 合成 root —— P9B-4 T0-D（TODO-136）。 (~6157 tok)
- `test_lineage_guard.py` — 血缘端点的项目守卫 —— P9B-4 紧急批次 T5（TODO-114）。 (~1817 tok)
- `test_lineage_review_fixes.py` — P9B-4 评审的**血缘面**修复（#3 / #4 / #9 / #11）。 (~3964 tok)
- `test_locks_guard_s2i.py` — 批 S2i —— TODO-275：`locks` ×3 的**记录归属守卫**（`strict_client`）。 (~2345 tok)
- `test_meta.py` — Meta API 测试（P4.5 P45-0-4 / P45-0-4.5 V1.1）。 (~3128 tok)
- `test_metrics_endpoint.py` — `/metrics` 端点的守卫（P10-C · T1a（exporters）· 计划 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observab (~1425 tok)
- `test_notification_list_budget.py` — P9A 收口：通知列表的 500ms 预算（ADR-0049 §③ / SPEC §7.2「待办/通知 ≤500ms」）。 (~1813 tok)
- `test_numbering_concurrency_pg.py` — `next_value` 并发**首调**的真行锁验证（PG 车道 · TODO-231）。 (~2265 tok)
- `test_open_channel_api.py` — P6-3 Task 32 OPEN_CHANNEL API 端点契约测试（SPEC §3.2.6）。 (~4641 tok)
- `test_open_channel_payload_schema.py` — OPEN_CHANNEL 载荷结构契约（批 4a · `TODO-039` · A1 簇）。 (~1740 tok)
- `test_openapi_error_envelope.py` — **全端点**的 422 契约形状必须与**运行时**一致（TODO-229 · 全局守卫）。 (~1963 tok)
- `test_p9a_dlv_011_authorization.py` — P9A-DLV-011 新端点的**项目授权**测试（评审 I-6）。 (~2299 tok)
- `test_payload_schema_clusters.py` — 载荷结构契约 · A2/A3/A4/A5/A7 簇（批 4a）与 A6 簇（批 4 收口 · `TODO-039`）。 (~2899 tok)
- `test_petroleum_api.py` — 石油馏分物性估算 / 虚拟组分切割 API 契约测试。 (~2566 tok)
- `test_pipe_calc_api.py` — PIPE 批 B：12 个入口 × calculate / results / GET results 端点契约测试。 (~3973 tok)
- `test_pipe_import_api.py` — 介质代码 / 管道编号导入与标准模板下载 API 测试。 (~1732 tok)
- `test_pipe_line_list.py` — **管道一览表端点**（`GET /projects/{project_id}/pipe-line-list`）—— P10-C · T2。 (~1977 tok)
- `test_pms_bedd_api.py` — PMS / BEDD 端点（P10-H · T2 · TODO-195）。 (~3304 tok)
- `test_probe_stale_read.py` — 临时探针：验证 T3 引入的 identity map 陈旧读（C-1）。**不提交**。 (~604 tok)
- `test_project_constraints_pg.py` — 项目**词表 CHECK 约束**在真 PG 上的行为（P10-K · W-2 / W-2c / W-3b）。 (~2143 tok)
- `test_project_creation.py` — 项目创建 API（`POST /projects`）+ 默认绑 RECORD 矩阵 —— P9B-2 · T-1。 (~6090 tok)
- `test_project_owner_access.py` — 「建项目 ⇒ 自动授权创建者」—— P9B-4 紧急批次 T0。 (~2165 tok)
- `test_project_product_category.py` — 项目产品类别 API (product_category, GB 30251-2024 §6.1.5 电折标口径判据). (~2174 tok)
- `test_project_scope_forward_ratchet.py` — 批 S2m · T2 —— **前向棘轮**：「新端点漏项目守卫 ⇒ 立刻红」。 (~3174 tok)
- `test_project_template_defaults_api.py` — 模板的「默认单位制」（D1）+「BEDD 默认值」（D3）—— P10-K · TODO-210。 (~2290 tok)
- `test_project_template_governance_api.py` — 模板**治理面**端点测试（裁决实施批 E · TODO-206 · E2/E3）。 (~3011 tok)
- `test_project_wizard_api.py` — 项目向导的后端面（P10-K · W-2b/W-2d/W-3/W-3d/W-8）。 (~4096 tok)
- `test_psv_api.py` — P5-3-6 PSV API + 落库 + outlet_stream + 标准 profile 集成测试。 (~10206 tok)
- `test_psv_as1210_as1797_api.py` — WS-CA-PR-025 AS 1210 / AS 1797 API 端点测试。 (~920 tok)
- `test_psv_calc_api.py` — PSV 批 A：5 个入口 × calculate / results / GET results 端点契约测试。 (~3676 tok)
- `test_psychro_api.py` — P6-2 Task 26 PSYCHRO API 端点契约测试。 (~6873 tok)
- `test_psychro_hydrate_inhibition_inverse_api.py` — WS-CA-PR-020 水合物抑制剂反算 API 端点测试。 (~471 tok)
- `test_psychro_natural_gas_water_content_api.py` — WS-CA-PR-019 天然气饱和水含量 API 端点测试。 (~464 tok)
- `test_psychro_saturation_project_basis.py` — POST /psychro/saturation-water-content/calculate 的**基准大气压**（批 O · TODO-268）。 (~2318 tok)
- `test_pump.py` — P4-4-4 PUMP 链 API 测试（in-memory SQLite + httpx async client）。 (~4319 tok)
- `test_record_approval_chain.py` — 记录级送审批准链**从项目矩阵推导**（TODO-054 · P9B-2 · T2 · R-17）。 (~9033 tok)
- `test_record_edits_endpoint.py` — 记录编辑审计读端点（`GET /records/{module}/{record_id}/edits`）—— P9B-2 · T1。 (~3528 tok)
- `test_record_edits_responses.py` — `GET /records/{module}/{record_id}/edits` 的**契约声明**与**读角色**（TODO-291 #6/#13）。 (~716 tok)
- `test_record_type_vocabulary.py` — `record_type` **只有一套词表** —— P9A-5 Task A（TODO-060）。 (~3177 tok)
- `test_records_actions_statemachine.py` — records 写端点 · 状态机面 3 个（P9A B4b）。 (~4975 tok)
- `test_records_actions_wired.py` — records 写端点 · 接线面测试（P9A B4a）。 (~5497 tok)
- `test_records_comments.py` — 记录批注测试（P9A B4c）。 (~2224 tok)
- `test_report_builder.py` — `/api/v1/report-builder` 路由契约（Phase 2）。 (~30057 tok)
- `test_report_definition_publish_duty.py` — **publish 的职责分离**（人裁决 2026-11-18 · TODO-172 / TODO-178）。 (~1815 tok)
- `test_report_definition_reject.py` — 「打回」动作 —— **被退回**标记（P10-J · T2 · TODO-197b · 2026-11-24 人裁）。 (~3693 tok)
- `test_report_definition_review_queue.py` — 「待我审核」队列 —— **只读视图**（2026-11-23 · P10-I · T1 · TODO-197）。 (~3594 tok)
- `test_report_definition_ruling_2026_11_19.py` — **2026-11-19 人裁决落地** —— 报表定义的可见性 / 作废 / 工作区守卫。 (~3939 tok)
- `test_report_definition_scope_uniqueness_pg.py` — 公司级报表定义的**同名唯一性**（PG 车道 · P10-J-T1 · T1-6）。 (~2371 tok)
- `test_report_equipment_list_blocked.py` — `POST /report/generate` 拦 `EQUIPMENT_LIST`（`TODO-309` · 批 2 Task 5）。 (~1539 tok)
- `test_report_project_guard.py` — `report.py` 的**项目守卫**必须真的拦住无权用户（TODO-181）。 (~1327 tok)
- `test_report_style_read_scope.py` — 报表样式的**读**面作用域 —— **已收紧**（批 S2m · 用户裁决 2026-12-10）。 (~2575 tok)
- `test_report_styles_project_filter.py` — `GET /report/styles` 的 `project_id` **不再是死参数**（TODO-184）。 (~948 tok)
- `test_report_styles_write.py` — c6：样式写入端点契约。 (~2536 tok)
- `test_report.py` — `/api/v1/report` 路由契约。 (~7412 tok)
- `test_restriction_api.py` — P6-1 Task 14 + P6-2 S-01: restriction_api POST /api/v1/restriction/calculate 端点契约测试。 (~5832 tok)
- `test_reviewer_visibility.py` — 校对/审核视角可见性测试。 (~2646 tok)
- `test_sep_equip.py` — P5-2-4 SEP_EQUIP API 集成测试。 (~2901 tok)
- `test_signature_matrix_api.py` — 签署矩阵管理面端点测试（TODO-070 · P9A-DLV-011 T3）。 (~2526 tok)
- `test_sim_imports_template_endpoint.py` — P3.x SIM-25：GET /imports/excel/template 模板下载端点测试。 (~1818 tok)
- `test_state_points_api.py` — P3.2 SIM-8：状态点 API 集成测试。 (~3134 tok)
- `test_status_endpoint.py` — `GET /status` 的守卫（P10-C · T1b · SPEC §7.22）。 (~1183 tok)
- `test_stream_approval_chain.py` — 物流多级校审链：提交 → 校核 → 审核（→ 审定）。 (~2834 tok)
- `test_stream_atmosphere_exposure.py` — 基准大气压快照列**暴露到 API**（批 N · TODO-265）。 (~1754 tok)
- `test_stream_batch_concurrency_pg.py` — 批量/单条「提交校对」的**真并发**（PG 车道 · P9B-3b · T4）。 (~3466 tok)
- `test_stream_batch_submit.py` — 批量「提交校对」的 HTTP 面（P9B-3b · T3）。 (~3316 tok)
- `test_stream_checker_read.py` — CHECKER 可读已提交校对的物流（只读）。 (~1620 tok)
- `test_stream_composition_sum.py` — 物流组成合计校验（SPEC §7.7.2「底部合计校验（100±0.5%）」）。 (~1901 tok)
- `test_stream_list_filters.py` — 物流列表的四项筛选（SPEC §7.7.1 · P9B-3 · 评审 I-4）。 (~1346 tok)
- `test_stream_list_reference_count.py` — 物流列表的「引用 📎×N」字段（P9B-4 · TODO-108）。 (~1524 tok)
- `test_stream_payload_named_models.py` — 物流写入载荷的**具名模型**（TODO-110 · 清理计划 §1.4）。 (~1698 tok)
- `test_stream_project_guard.py` — 物流面**项目守卫** —— P9B-4 紧急批次 T2（10 个端点）。 (~7510 tok)
- `test_stream_review_log.py` — `GET /streams/{id}/review-log` —— P9B-4 紧急批次 T6（TODO-112）。 (~3795 tok)
- `test_stream_source.py` — `streams.source` 列（用户裁决 1a · P9B-3 · T2.5）。 (~2312 tok)
- `test_stream_symbols.py` — StreamSymbol API 集成测试（SYM-3 / SUP-002 §8）。 (~2424 tok)
- `test_stream_typed_responses.py` — 4 条端点的**具名**响应契约（P10-H · TODO-199）。 (~1783 tok)
- `test_stream_workspace_ownership.py` — 物流创建的 **workspace 归属** —— P9B-4 T0-C（TODO-133）。 (~2016 tok)
- `test_streams_api.py` — P3.2 SIM-6：物流手工表单 API 集成测试。 (~4674 tok)
- `test_streams_delete_reference_blocking.py` — P3.x SIM-35：DELETE /streams/{id} 被引用时不可删除。 (~2641 tok)
- `test_streams_state_machine_api.py` — P3.2 SIM-13：物流状态机 6 端点 API 测试（闭环审计 D-1）。 (~4131 tok)
- `test_streams_update_status_restriction.py` — P3.x SIM-32：PATCH /streams/{id} 端点状态限制。 (~2175 tok)
- `test_strict_client_fixture.py` — `strict_client` fixture 本身的测试 —— P9B-4 紧急批次 T1。 (~1215 tok)
- `test_subtable_duplicate_conflict.py` — 既有子表 POST 端点的 UNIQUE 冲突处理 (2026-10-05). (~1608 tok)
- `test_system_settings.py` — 系统参数 CRUD（§7.20.1 · P9B-3 · T4）。 (~1963 tok)
- `test_todos.py` — P9A C4：待办实时计算（ADR-0049 §② / SPEC P9A-NOT-002）。 (~3325 tok)
- `test_user_disabled_guard.py` — 禁用用户不得访问物流面 —— P9B-4 T0-B（TODO-132）。 (~3212 tok)
- `test_user_projects_me_roles.py` — `GET /user-projects/me` 的**角色闸**与**角色白名单唯一真相源**（TODO-188）。 (~983 tok)
- `test_util_results_project_scope.py` — ⚠️ **`GET /api/v1/util/results` 的跨项目读**（批 S1 · TODO-128）。 (~1284 tok)
- `test_util_sprint2.py` — P7 Sprint 2 T7: UTIL 5 表 API 端点测试. (~2127 tok)
- `test_util_workflow.py` — 公用工程记录接入通用 9 态校审工作流测试。 (~1317 tok)
- `test_version_sequence_contract.py` — 批 J 的**契约层**用例：J-1 三个配置项 · J-2 手动版本代码 · J-3 改名（D-6）。 (~3576 tok)
- `test_vessel_api.py` — P5-1-4 VESSEL API + 落库 + 出口物流 集成测试。 (~3402 tok)
- `test_vessel_sizing_spec_api.py` — P6-4 T2 C-08 两相分离器 sizing API 集成测试（SPEC §3.4.2 V1.2）。 (~3539 tok)
- `test_workflow_error_responses.py` — 工作流家族的 4xx 响应**必须**在契约里声明成 `ErrorResponse`（TODO-096）。 (~1362 tok)
- `test_workflow_progress_api.py` — 观测层读 API 测试（P9A B5 / SPEC P9A-OBS-003）。 (~2564 tok)
- `test_workspace_access_guard.py` — **工作区访问守卫** —— P10-F · F3 修复批（TODO-179 / 180 / 182 / 185 / 186）。 (~5646 tok)
- `test_workspace_type_guard.py` — **工作区类型门禁**的覆盖面（TODO-076 · UI-SPEC §5.3）。 (~2401 tok)
- `test_ws_notifications.py` — P9A C2：WebSocket 推送 + 断线兜底 API + `/health` 降级信号 (~7797 tok)
- `test_zz_demo_scope_gap.py` — ⚠️ **演示测试**（F3-T2a · TODO-174 的取证）—— **不是**仓库资产，用完移走。 (~635 tok)
- `test_zz_demo_t2b_gap.py` — ⚠️ **演示测试**（F3-T2b · 取证）—— **不是**仓库资产，用完移走。 (~1622 tok)
- `test_zz_demo_t3a_gap.py` — ⚠️ **演示测试**（F3-T3a · 取证）—— **不是**仓库资产，用完移走。 (~867 tok)
- `test_zz_guard_probe.py` — ⚠️ **临时探针**（批 S1 一次性用，跑完即删 / 或转成正式配方表）。 (~1856 tok)
- `test_zz_positive_probe.py` — ⚠️ **临时探针**（批 S1 一次性用，跑完即删）：正向对照发现。 (~360 tok)
- `test_zz_probe_500.py` — 临时探针：扫一遍 S1 矩阵的**全部**格子 ⇒ 找「缺省 ⇒ 500」的端点（TODO-272 ③）。 (~392 tok)
- `test_zz_probe_cross_project.py` — 临时探针（**不提交**）：验证 TODO-113 / TODO-114 的越权是否**真实可达**。 (~885 tok)
- `test_zz_probe_cv.py` — 临时探针：确认 `POST /cv/calculate` 缺省 SG / dP_bar ⇒ 500（TODO-272）。 (~924 tok)
- `test_zz_probe_s2d.py` — ⚠️ 临时探针（批 S2d）—— 打印新 12 个端点正/负向的真实状态码 ⇒ ⇒ 跑完即删。 (~482 tok)

## pcs-backend/tests/architecture/

- `test_admin_role_vocabulary.py` — 前端角色词表 ↔ 后端 `ALLOWED_ROLES`（TODO-092）。 (~639 tok)
- `test_change_request_schema.py` — 变更动作的**入参 schema 名字**必须说得清（TODO-084 第 5 条）。 (~508 tok)
- `test_deliverable_sign_status_writes.py` — `deliverables.sign_status` 的**写点**架构棘轮（TODO-248 · TODO-249）。 (~2742 tok)
- `test_edit_conflict_contract.py` — 编辑冲突的 409 契约必须**在 OpenAPI 里**（P9A-5 追加）。 (~962 tok)
- `test_equip_publish_roles.py` — 前端**发布角色表** ↔ 后端发布闸（批 3 · `TODO-312` · 裁决 B3-1）。 (~2540 tok)
- `test_equip_source_modules.py` — 前端设备台账来源词表 ↔ 后端 `SOURCE_MODULE_SPECS`（批 5 · `TODO-350`）。 (~776 tok)
- `test_equipment_status_vocabulary.py` — 前端设备状态词表 ↔ 后端 `EquipmentStatus` 枚举（TODO-239）。 (~612 tok)
- `test_frontend_config_contract.py` — 前端治理面契约快照 ↔ 后端真身（裁决实施批 G · `TODO-326`）。 (~920 tok)
- `test_frontend_state_machine_seed.py` — 前端 MSW 的状态机 seed ↔ 后端真身（P9B-2 · T10 · R-19）。 (~648 tok)
- `test_imports.py` — /*.py，返回 {file_relpath: {imported_top_modules}}。 (~3150 tok)
- `test_lock_no_third_party_index.py` — `uv.lock` 里**不许有第三方索引/镜像 URL**（P10-F · F4-T2 收尾）。 (~699 tok)
- `test_no_direct_ai_sdk.py` — AI SDK 的**架构守卫**（P10-A · Task T14 · 评审 #7 修过）。 (~2063 tok)
- `test_no_hand_rolled_for_update.py` — 行锁的**架构棘轮**：只有共用核心能写 `with_for_update()`（TODO-119）。 (~1922 tok)
- `test_no_runtime_tests_path.py` — 架构守卫：**运行时代码不许去读 `tests/` 树**（TODO-212 / TODO-216）。 (~1906 tok)
- `test_no_unguarded_real_db.py` — 棘轮：默认车道**不许**碰真库。 (~2450 tok)
- `test_p5_0_2_heat_extend.py` — P5-0-2 Task 2: heat_results 双轨字段扩展 + REGISTRY 10 类 contract 测试。 (~2800 tok)
- `test_record_hash_invariant.py` — record_hash 不变式的**集合关系**契约（P9A-4 D0 · ADR-0048 §⑥）。 (~1536 tok)
- `test_sim_spec_template_columns.py` — SIM 导入 spec 的**附录 A 列名** ↔ **§2.2 模板格式**（TODO-241）。 (~1239 tok)
- `test_ws_receive_must_be_bounded.py` — ws 接收的**架构棘轮**：`receive_json()` 只许出现在有界 helper 里（TODO-251）。 (~982 tok)

## pcs-backend/tests/benchmarks/

- `test_report_perf.py` — SPEC §3.3.1 性能指标 —— **绝对阈值断言**。 (~915 tok)

## pcs-backend/tests/core/

- `test_ai_cidr.py` — `app/core/ai_cidr.py` 的测试（P10-A · Task T5）。 (~1047 tok)
- `test_ai_sanitizer.py` — `app/core/ai_sanitizer.py` 的测试（P10-A · Task T6）。 (~979 tok)
- `test_db_guard.py` — 目标库白名单守卫（P10-B 评审 #8 · P1）。 (~1278 tok)
- `test_outbound_ai_client.py` — `AINotImplementedError` + 全局 501 handler + `OutboundAIClient`（P10-A · Task T8）。 (~1123 tok)
- `test_pcs_error_unified.py` — **全仓只有一个 `PcsError`**（TODO-089）。 (~1134 tok)
- `test_validation_echo_truncation.py` — 422 信封的**回显深度截断**（TODO-151 · bug-2161）。 (~746 tok)

## pcs-backend/tests/db/

- `test_locking.py` — 加锁读**共用核心**的守卫（TODO-119）。 (~1548 tok)
- `test_pool_metrics.py` — DB 连接池指标的守卫（P10-C · 评审 #25）。 (~656 tok)
- `test_server_generated_columns.py` — 服务端生成列：为什么必须 `await db.refresh(row)`（TODO-049）。 (~1364 tok)
- `test_session_expire_on_flush.py` — 生产 session 的 `expire_on_flush` —— TODO-049。 (~943 tok)

## pcs-backend/tests/e2e/

- `test_sim_three_entry_consistency.py` — P3.2 SIM-11：三入口（PRO/II + Excel + 手工 API）E2E 集成测试。 (~4973 tok)

## pcs-backend/tests/e2e_flows/

- `conftest.py` — E2E 车道（隔离 schema · 真 PG）的 fixture —— P10-B · T1。 (~4904 tok)
- `helpers.py` — E2E 场景共用的调用 helper —— P10-B（T3）。 (~5411 tok)
- `test_e2e_ai_audit.py` — E2E-017：AI 端点 501 + 审计行落库（P10-B · T6）。 (~961 tok)
- `test_e2e_arq_worker.py` — TODO-155：**真 Redis + 真 ARQ worker** 的端到端覆盖（AI 审计 + 报表生成）。 (~2703 tok)
- `test_e2e_calc_chains.py` — E2E-003~006：计算链（管道 / 泵 / 安全阀 / 容器）—— P10-B · T3。 (~1115 tok)
- `test_e2e_change_impact.py` — WF-PATH-01C + E2E-013：上游变更 ⇒ 下游 STALE ⇒ 确认重算（P10-B · T5 补做）。 (~1901 tok)
- `test_e2e_deliverable_rev.py` — WF-PATH-02/03 + E2E-011/012：交付物 Rev 与代录客户批准（P10-B · T5）。 (~1850 tok)
- `test_e2e_equipment_util.py` — E2E-007/008：设备表 · 能耗汇总（P10-B · T4）。 (~929 tok)
- `test_e2e_global_session_isolation.py` — 进程级 session factory 的隔离 —— P10-B 评审 **#19** · P1。 (~1171 tok)
- `test_e2e_ldap_login.py` — **真 LDAP** 登录路径 E2E（TODO-236）。 (~2088 tok)
- `test_e2e_permission_matrix.py` — E2E-016 + AUTH-E2E-01~10 + WF-PATH-04：权限矩阵（P10-B · T6）。 (~2532 tok)
- `test_e2e_pipe_class_lookup.py` — 种子管级「按 id 查不 500」（P10-F · 评审 #17）。 (~607 tok)
- `test_e2e_project_config.py` — E2E-001：项目创建 → 输入清单（P10-B · T3）。 (~1056 tok)
- `test_e2e_record_workflow.py` — WF-PATH-01A/01B/01D/01E + E2E-010：记录层状态机（P10-B · T5）。 (~1754 tok)
- `test_e2e_report.py` — E2E-009/015：计算书 · 自定义报表（P10-B · T4）。 (~2295 tok)
- `test_e2e_schema_parity.py` — E2E-018：两库 schema 版本一致（P10-B · T6）。 (~614 tok)
- `test_e2e_sim_import.py` — E2E-002：PRO/II 导入 → 物流 → 物性补全（P10-B · T3）。 (~914 tok)
- `test_e2e_supplier.py` — E2E-014：供应商实际值 → 偏差报告（P10-B · T4）。 (~698 tok)
- `test_e2e_vocab_contracts.py` — 清理计划 §1.7 覆盖图的**三个 `[GAP→E2E]`**（词表改名 · 契约 · 记录模块 URL）。 (~1070 tok)
- `test_e2e_workspaces_visible.py` — 种子工作区在切换器里**可见**（P10-F · F2-T2 · 评审 #24）。 (~646 tok)
- `test_lane_smoke.py` — E2E 车道的自检（隔离 schema · 真 PG）—— P10-B · T1。 (~3978 tok)

## pcs-backend/tests/fixtures/proii/sample6_composition/

- `sample6_composition.inp` (~272 tok)
- `sample6_composition.out` (~458 tok)

## pcs-backend/tests/fixtures/report/

- `__init__.py` — P8 报表 Golden 基线包。 (~7 tok)
- `seed.py` — Golden 测试的种子数据 —— 每种报表 2–3 组。 (~2426 tok)

## pcs-backend/tests/models/

- `test_alembic_roundtrip.py` — P3.x SIM-39 / TODO-040: Alembic migration round-trip 单测（可逆段）。 (~1484 tok)
- `test_data_sheet_json.py` — 批 4b（`TODO-026`）· `data_sheet_json` 透传容器 —— **试点 4 类**。 (~5509 tok)
- `test_nulls_not_distinct_pg.py` — `postgresql_nulls_not_distinct` 的**真库**守卫（PG 车道 · TODO-207）。 (~1049 tok)
- `test_report_models.py` — P8 报表 4 张表的 ORM 契约。 (~439 tok)
- `test_required_indexes_pg.py` — **两处缺索引的聚合查询**（TODO-143）—— 真库守卫（PG 车道）。 (~1422 tok)
- `test_sim_tower_model.py` — P3.x SIM-16: sim_tower_results 表 + COLUMN SUMMARY 解析 测试。 (~1470 tok)
- `test_sim_unit_op_model.py` — P3.x SIM-15: sim_unit_op_results + 6 专用结果表 测试。 (~2888 tok)
- `test_stream_state_points_source_vocab.py` — `stream_state_points.source_type` 的词表守卫（批 1 · 覆盖图 GAP「旧拼写残留 ⇒ 列表不 500」）。 (~1132 tok)
- `test_streams_sim_fields.py` — P3.x SIM-17 + SIM-18: streams 表 8 字段扩展 测试。 (~1426 tok)
- `test_sup008_result_fields.py` — P4-0-2 SUP-008 表扩展迁移验证测试。 (~6088 tok)

## pcs-backend/tests/schemas/

- `test_config_asset_schema.py` — AssetResponse.status 的词表（2026-10-19，bug-188）。 (~376 tok)
- `test_deliverable_progress_schema.py` — 交付物聚合进度段的 schema 契约（P9B-2 · 延后的 minor · Batch E）。 (~450 tok)
- `test_pipe_class_schema.py` — PipeClass schema 的 status 词表（2026-10-19，bug-187）。 (~892 tok)
- `test_project_template_schema.py` — 项目模板 Pydantic schema 验证测试（app/schemas/project_template.py）。 (~1435 tok)
- `test_stream_vocabulary.py` — `Stream` 四个词表字段必须在契约里（2026-10-19，TODO-042 / bug-191）。 (~1362 tok)

## pcs-backend/tests/scripts/

- `lane_script_body.py` — 脚本「可执行部分」的**一处真相源**（P10-F · 评审 #27）。 (~419 tok)
- `test_audit_equip_list_publish_readiness.py` — **发布就绪度盘点脚本**的四个盘点口径（批 2 · Task 1）。 (~2035 tok)
- `test_audit_guard_candidates.py` — TODO-129 后半 —— **候选 ⇄ 判定表**的对账闸的**棘轮测试**。 (~2132 tok)
- `test_audit_list_endpoints.py` — 守卫覆盖审计的端点枚举脚本（P10-F · F3）的守卫。 (~9797 tok)
- `test_backfill_data_sheet_json_record_hash.py` — 批 4b 回填脚本（`TODO-026`）· 加列后把过期的哈希 / 血缘基线刷回来。 (~3388 tok)
- `test_backfill_report_file_sha256.py` — `scripts/backfill_report_file_sha256.py` 的单测（`TODO-297` · 裁决实施批 I · T8）。 (~1285 tok)
- `test_backup_restore_drill.py` — 备份演练脚本的守卫（P10-C · T1 · 评审 #18 / #21 / #27）。 (~2297 tok)
- `test_base_image_trixie.py` — 基础镜像必须钉在 **trixie** 发行版（TODO-287 / TODO-293）。 (~917 tok)
- `test_check_alert_rules.py` — 告警规则断言的守卫（P10-F · F5-T1）。 (~693 tok)
- `test_check_base_image_pin.py` — `scripts/check_base_image_pin.py` 的守卫（TODO-221）。 (~2686 tok)
- `test_check_claude_md_gate_paths.py` — `scripts/check_claude_md_gate_paths.py` 的守卫（TODO-285）。 (~1499 tok)
- `test_check_claude_md_gate_semantics.py` — `scripts/check_claude_md_gate_semantics.py` 的守卫（bug-2363 · **v2**）。 (~3731 tok)
- `test_check_docs_complete.py` — `scripts/check_docs_complete.sh` 的守卫（P10-F · F6 收口）。 (~652 tok)
- `test_check_docstring_coverage.py` — 注释覆盖率闸门脚本的守卫（P10-E · E3 · SPEC §3.2.6）。 (~814 tok)
- `test_check_migration_idempotency.py` — F-P3-002 fix: 测试 check_migration_idempotency 脚本行为. (~1748 tok)
- `test_check_openapi_payload_coverage.py` — API 载荷结构覆盖率闸的测试. (~1811 tok)
- `test_check_payload_model_coverage.py` — 覆盖率闸 check_payload_model_coverage 的测试. (~975 tok)
- `test_check_report_font.py` — `scripts/check_report_font.py` —— 部署侧字体自检（TODO-045）。 (~870 tok)
- `test_check_route_doc_coverage.py` — `scripts/check_route_doc_coverage.py` 的守卫（P10-E · TODO-215）。 (~1692 tok)
- `test_check_sast.py` — `scripts/check_sast.py` 的守卫（P10-F · F4-T1）。 (~1890 tok)
- `test_check_schema_parity.py` — `scripts/check_schema_parity.py` 的测试 —— 它唯一的产出是「一个退出码」。 (~764 tok)
- `test_check_todo_ledger.py` — `scripts/check_todo_ledger.py` 的守卫（TODO-217）。 (~5272 tok)
- `test_clean_e2e_residue.py` — `scripts/clean_e2e_residue.py` 的守卫（TODO-154 剩的那一半）。 (~2287 tok)
- `test_compose_lane_lock.py` — compose **容器侧**车道锁的守卫（P10-C · T0-3 · TODO-163）。 (~1968 tok)
- `test_compose_test_profile.py` — `docker-compose.yml` 的 **test profile** 守卫（P10-A · Task T1）。 (~2723 tok)
- `test_compose_test_stack_pg.py` — **执行级**的测试栈守卫（评审 #22 · 2026-11-12）。 (~1330 tok)
- `test_docker_apt_security_upgrade.py` — `scripts/docker_apt_security_upgrade.sh` 的守卫（TODO-287 · 换 trixie 后不许写死代号）。 (~585 tok)
- `test_gate_08_openapi_contract.py` — `gate_08_openapi_contract.sh` 的**接线**守卫（TODO-209）。 (~577 tok)
- `test_gate_alembic_check.py` — `scripts/gate_alembic_check.py` 的测试 —— 它唯一的产出是「一个退出码」。 (~469 tok)
- `test_gen_compact_orm.py` — `scripts/gen_compact_orm.py` 的行为（TODO-103 · P9B-3 · T1）。 (~901 tok)
- `test_lane_lock_holder.py` — 车道锁**冲突时报出持锁者**（TODO-237）。 (~1297 tok)
- `test_lane_script_body.py` — `lane_script_body` 的**剥注释口径**（P10-F · 评审 #27）。 (~530 tok)
- `test_migrate_legacy_user_ids.py` — 「遗留账号迁移」脚本的守卫（TODO-137 · P10-C · T0-4）。 (~3871 tok)
- `test_p10_029_normalize_pg.py` — PG 车道的**真库**证据：`p10_029` 在**真 PG** 上归一存量旧值。 (~2692 tok)
- `test_prometheus_entrypoint.py` — Prometheus 容器入口脚本的守卫（P10-C · 评审 #9 / #13）。 (~1124 tok)
- `test_pytest_default_gate.py` — `scripts/pytest_default.sh` 的 fail-closed 行为（TODO-319 · 裁决实施批 F · Task 5）。 (~1698 tok)
- `test_pytest_e2e_gate.py` — `scripts/pytest_e2e.sh` 的形状守卫（P10-B · T1）。 (~875 tok)
- `test_pytest_pg_gate.py` — scripts/pytest_pg.sh 的 fail-closed 行为（T0 · TODO-099 · 裁决 4 约束 1）。 (~2387 tok)
- `test_report_config_asset_garbage.py` — `scripts/report_config_asset_garbage.py` 的单测（`TODO-316` · 裁决实施批 J）。 (~1009 tok)
- `test_report_heat_coverage.py` — c4/c5：HEAT DETAIL 覆盖率工具的测试。 (~2226 tok)
- `test_run_gate.py` — `scripts/run_gate.py` 的测试 —— 它唯一的产出是「一个退出码」。 (~817 tok)
- `test_run_real_backend_e2e.py` — 真后端 Playwright 车道**一条脚本**跑完五步（TODO-235）。 (~804 tok)
- `test_scan_image_vulns.py` — `scripts/scan_image_vulns.py` 的守卫（P10-F · F4-T3）。 (~1262 tok)
- `test_seed_e2e_data.py` — `scripts/seed_e2e_data.py` 的测试 —— 核心是**幂等**（P10-A · Review Focus #4）。 (~966 tok)
- `test_seed_e2e_flows_reset_pg.py` — `seed_e2e_flows.py --reset` 的**真 PG** 守卫（TODO-227 · PG 车道）。 (~1669 tok)
- `test_seed_e2e_flows_reset.py` — `seed_e2e_flows.py --reset` 的守卫（TODO-227）。 (~1746 tok)
- `test_seed_e2e_flows.py` — 流程级种子（P10-B · T2）的守卫。 (~5750 tok)
- `test_serve_e2e_backend_lock.py` — 真后端通道的**后端**也要进车道锁（P10-F · 整支评审 I3）。 (~930 tok)
- `test_serve_e2e_backend_mock_login_switch.py` — 真后端通道的 **mock 登录开关必须可由环境变量覆盖**（`TODO-290` 的「通道开关」那一半）。 (~464 tok)
- `test_slim_todos.py` — `scripts/slim_todos.py` 的守卫（2026-12-15 · 批 B 台账更新时踩到）。 (~747 tok)

## pcs-backend/tests/seeds/

- `test_detail_templates.py` — DETAIL 模板资产入库测试（Task 1.10.2, V1.4 P2-OPEN-005）。 (~1370 tok)
- `test_project_templates_seed.py` — `scripts/seed_project_templates.py` 的测试（裁决实施批 E · H3）。 (~964 tok)

## pcs-backend/tests/services/

- `test_actors.py` — `Actor` 下沉到 `app/services/actors.py`（TODO-286 + TODO-318 L1/L2）。 (~1129 tok)
- `test_ad_sync.py` — AD 同步（SPEC P9A-USR-001/002/003，2026-10-19 用户裁决：加服务账号配置）。 (~2406 tok)
- `test_advisory_lock_pg.py` — advisory lock 在**真 PG** 上的行为（PG 车道 · TODO-047）。 (~726 tok)
- `test_advisory_lock.py` — advisory lock 的**跨进程一致性**守卫（TODO-047）。 (~1222 tok)
- `test_ai_settings.py` — AI 开关与配置（P10-A · Task T4）。 (~893 tok)
- `test_atmosphere_snapshot.py` — 批 M · TODO-264：**基准大气压写入时钉死**（快照列 `atmosphere_pa`）。 (~5002 tok)
- `test_atmosphere.py` — 批 L · TODO-260：**基准大气压接项目 BEDD 气压**（用户裁决 L-D1）。 (~2548 tok)
- `test_audit_resource_index.py` — `audit_logs` 的 **(resource_type, resource_id) 复合索引**（TODO-291 #11a/#11b）。 (~888 tok)
- `test_bedd_import.py` — BEDD/BOD 多格式导入解析测试（xlsx / docx / pdf 文本层 / OCR 回退）。 (~2828 tok)
- `test_bedd_version_service.py` — BEDD 版本服务测试：展平 / 差异 / 导入合并 / 创建送审 / 批准发布。 (~4098 tok)
- `test_broadcaster.py` — P9A C2：Redis pub/sub 推送（ADR-0049 §⑤ 的四条约束）。 (~2647 tok)
- `test_calc_lineage.py` — P4-0-1 calc_lineage 收口单测（fake session，无 DB）。 (~3057 tok)
- `test_calc_results_atmosphere_pa.py` — 批 Q · TODO-269 —— 计算结果表写入时**服务端钉死**基准大气压。 (~3186 tok)
- `test_calc_results_atmosphere_source.py` — 批 S2j —— TODO-271：`atmosphere_source` 的**回填口径**（幂等 + 哈希兜底）。 (~1528 tok)
- `test_change_notice_cancel_status_codes.py` — 作废变更单的**报错口径**（批 F · 用户裁决「统一成 409」）。 (~1774 tok)
- `test_change_notice_close_real_db.py` — 变更单**关闭路径**的真库用例（TODO-080 第 2 条 · TODO-081）。 (~3056 tok)
- `test_change_notice_notification.py` — 变更单审批触发通知（真 DB 路径，P9A C1b / 用户 2026-10-20 最小接线集合）。 (~991 tok)
- `test_change_notice_numbering.py` — 变更单的**可读编号**（TODO-073）。 (~1393 tok)
- `test_change_notice_observation.py` — 变更单的观测写入点（ADR-0047 §① 写入点 2a / 2b · TODO-057 · P9A-DLV-007）。 (~1476 tok)
- `test_change_notice_project_guard.py` — 变更单 service 层的**项目一致性**守卫（TODO-084 第 2 条）。 (~1063 tok)
- `test_change_notice_service.py` — P3.x SIM-38: 一键变更单 (RECORD_CHANGE) 闭环。 (~8472 tok)
- `test_change_notice_void_note.py` — 作废附记（批 I · TODO-256 · 用户 2026-12-07 裁决 **D-1**）。 (~1220 tok)
- `test_change_reversal_escape_hatch.py` — 「已对外生效」的**逃生口**：CHANGE_REVERSAL 反向变更单（TODO-082 的已知代价）。 (~1988 tok)
- `test_chedl_wrapper.py` — P5-0-7 Task 26: ChEDL 包装层测试（ADR-0030 V1.1 决策 6/9 + V1.9 GSTACK P0/P2）。 (~14151 tok)
- `test_cia_alert_notification.py` — CIA 告警接**站内信**（ADR-0055 · `TODO-305` · 裁决实施批 J · T3）。 (~2272 tok)
- `test_cia_equipment_propagation.py` — CIA → 设备联动传播（ADR-0025 · 裁决实施批 C · `TODO-238` Task 2）。 (~2714 tok)
- `test_cia_incremental_scan.py` — CIA 增量扫描（since）与 latest_baseline_many SQL 一致性（批 R3 · #15/#16）。 (~1320 tok)
- `test_cia_propagation_pg.py` — CIA 路由在**真 PG** 上：三类 `record_type` 的**行数 + 下游规模** + **标记范围**。 (~2771 tok)
- `test_cia_propagation.py` — CIAEngine 反向传播测试（P2 Sprint 3 Task 4.1）。 (~2924 tok)
- `test_cia_scan_hash_snapshot.py` — 无血缘来源模块的 hash 快照扫描基线（批 7 · TODO-336 / TODO-306）. (~3403 tok)
- `test_cia_scan_stale_all_modules.py` — CIA 哈希扫描扩到**全部 8 个来源模块**（批 2 Task 7 · `TODO-306`）。 (~3020 tok)
- `test_cia_workflow_baseline.py` — CIA 扫描按 content_hash 比较 + 审批流转刷新基线（批 R1 · #3）。 (~628 tok)
- `test_close_on_approved_record_lock.py` — `close_on_approved` 的**记录行持锁读** + **绑定定序**（TODO-253）。 (~2614 tok)
- `test_component_cas.py` — `CAS_BY_COMPONENT` 的**离线棘轮** —— 每个 CAS 号都必须站得住。 (~1105 tok)
- `test_conflict_contract_debts.py` — TODO-246（批 J）：冲突契约三处债的收口。 (~2220 tok)
- `test_conflict_resolver.py` — P3.2 SIM-7：三级冲突检测服务契约测试（spec V1.6 §3.4）。 (~2410 tok)
- `test_deliverable_create_version_row.py` — `DeliverableService.create_version_row` 的守卫（P9A-DLV-011 · T1）。 (~1196 tok)
- `test_deliverable_matrix_guard.py` — 交付物**矩阵闸**的防御性分支（TODO-300 #6）。 (~573 tok)
- `test_deliverable_reissue_state_gate.py` — `issue` 的**状态闸** —— 已批准 / 已作废的交付物**不再签发新版本** (~2606 tok)
- `test_deliverable_sign_status_lock_pg.py` — 写 `deliverables.sign_status` 的三条路径 —— **真 PG** 上的原子性验证 (~4323 tok)
- `test_deliverable_sign_status_lock.py` — 写 `deliverables.sign_status` 的三条路径 —— **必须**在 D 行锁下 (~3878 tok)
- `test_deliverable_sign_step_lock.py` — `sign_step` 的**行锁守卫**（TODO-119 · 站点 3）。 (~4467 tok)
- `test_deliverable_sign_step_pg.py` — `sign_step` 的**原子性**在**真 PG** 上的验证（PG 车道 · TODO-230 + TODO-233）。 (~4908 tok)
- `test_deliverable_version_sequence_batch_i.py` — 批 I 的**版本序列**与**版本目的闸**（TODO-255 / 256 · SUP-004 §3.1/§3.2/§3.5）。 (~4623 tok)
- `test_deliverable_versions_numeric_rev_unique_pg.py` — 「同一交付物内**数字 rev** 唯一」—— **真 PG** 上的谓词语义与并发 (~3689 tok)
- `test_deliverable_versions_numeric_rev_unique.py` — 「同一交付物内**数字 rev** 唯一」的**运行时**行为（TODO-254 · p10_010）。 (~1129 tok)
- `test_edit_guard.py` — 编辑冲突 guard 的**阶梯**测试 —— P9A-4 D2（ADR-0048 §⑥）。 (~3662 tok)
- `test_edit_lock.py` — 编辑锁（Redis 层）测试 —— P9A-4 D1（ADR-0048 §①~⑤）。 (~3260 tok)
- `test_equip_linkage_coverage.py` — 设备联动清扫的**覆盖缺口**（`TODO-307` · 裁决实施批 I · T7）。 (~4010 tok)
- `test_equipment_code_validator.py` — 设备编号模板解析与校验测试。 (~894 tok)
- `test_excel_commit_blocked.py` — TODO-260（批 K · K-3）：Excel 导入路径的 **commit 拒 BLOCK**（用户裁决 K-D2）。 (~1770 tok)
- `test_excel_extra_columns.py` — Excel 导入的**多余列**必须**显式点名**（TODO-244）。 (~1103 tok)
- `test_excel_phase_normalization.py` — 批 K（K-3 的连带缺陷）：Excel `Phase` 列的**相态归一**。 (~1536 tok)
- `test_excel_template_version.py` — TODO-034：Excel 模板版本管理（parser + 模板 + service 三层）。 (~2886 tok)
- `test_excel_transposed_parser.py` — SIM Excel 单 Sheet 转置格式解析（sample/stream test.xlsx 口径）。 (~2212 tok)
- `test_import_service.py` — P3.2 SIM-10：ImportService PRO/II + Excel 导入契约测试（spec V1.6 §5.5）。 (~4733 tok)
- `test_issuance_matrix_resolution.py` — **签发链**矩阵解析（批 2 · Task 2b · 人裁 2026-12-18 §②③④）。 (~4279 tok)
- `test_matrix_version_purpose_vocab.py` — `version_purpose` **词表守卫**（批 2 · Task 2 · 人裁 2026-12-18 §①③）。 (~2812 tok)
- `test_meta_error_code_message_quality.py` — 词表的 **message 质量**（评审 MINOR · M-3 / M-4）。 (~1298 tok)
- `test_meta_error_code_order_independence.py` — /*.py", recursive=True)) (~607 tok)
- `test_meta_error_code_vocabulary.py` — meta 错误码词表**必须**含**全局 handler** 产出的信封码（TODO-291 #10）。 (~1224 tok)
- `test_notification_triggers.py` — P9A C1b：通知**触发接线**（用户 2026-10-20 裁决的最小集合）。 (~1502 tok)
- `test_notifications_channel.py` — P9A C1：通知通道抽象（ADR-0049 §①）。 (~2860 tok)
- `test_numbering_lock_guard.py` — `NumberingService` 的**行锁守卫**（TODO-119 · 站点 4）。 (~1977 tok)
- `test_numbering_service.py` — NumberingService tests (Task 2.7). (~1930 tok)
- `test_phase_vocab.py` — 批 L · TODO-263：**相态词表单一真源**（用户裁决 L-D2「额外允许中文」）。 (~2220 tok)
- `test_pipe_code_generator.py` — PipeCodeGenerator 集成测试（FMT-3）。 (~2836 tok)
- `test_pipe_import.py` — 介质代码 / 管道编号规格导入服务测试。 (~2784 tok)
- `test_pms_doc_parser.py` — PMS Word 模板解析测试（python-docx 生成迷你模板）。 (~1127 tok)
- `test_pms_index.py` — PMS 实时索引推导测试（不落库）。 (~905 tok)
- `test_pr_v_and_prx_v_rules.py` — TODO-035：PR-V01~V14 + PRX-V01~V08 共 22 条 PRO/II 校验规则。 (~4243 tok)
- `test_pressure_unit_contract.py` — 批 K（K-1 · 用户裁决 K-D3）：压力单位契约 —— 落库 / 读入口一律 **MPaG 表压**。 (~2796 tok)
- `test_pressure_unit_hint.py` — 批 L · TODO-261：**压力单位提示**（用户裁决 L-D3「加单位提示」）。 (~1154 tok)
- `test_proii_commit_blocked.py` — TODO-245（批 J · 用户裁决 D-5）：PRO/II 的 **commit 拒 BLOCK**。 (~1604 tok)
- `test_proii_composition_mole.py` — PRO/II 组成 → **摩尔分率**（P10-C · T4 · TODO-156）。 (~1367 tok)
- `test_proii_out_import.py` — PRO/II `.out` 单文件导入解析（仅 .out，无 .inp）。 (~2122 tok)
- `test_proii_pressure_unit.py` — TODO-247（批 J）：`.inp` **压力单位**从 `DIMENSION … STDPRES=` 推导。 (~2323 tok)
- `test_proii_reaction_kinetics.py` — P3.2 SIM-36: PRO/II reaction kinetics 提取（spec V1.6 §3.3.3）。 (~3021 tok)
- `test_project_template_attachment_required.py` — `customer_approval.attachment_required=false` ⇒ **422 TEMPLATE_CONFIG_INVALID**。 (~1042 tok)
- `test_record_capabilities.py` — `record_capabilities` 测试（TODO-058 裁决的落地契约）。 (~1308 tok)
- `test_record_hash_invariant.py` — record_hash 不变式（P9A-4 D0 · ADR-0048 §⑥）。 (~3104 tok)
- `test_record_publication_gate.py` — 「记录已对外生效」的两道门（TODO-082）。 (~2044 tok)
- `test_record_snapshot_codec.py` — 记录快照**数据编解码**（TODO-087）。 (~1629 tok)
- `test_revision_sequence.py` — `app/services/revision_sequence.py` 的**纯函数**测试（批 I · TODO-255）。 (~1951 tok)
- `test_secondary_auth.py` — 二次认证单测（MFA 决议 §4：路径 B = AD 密码二次输入 + `SIGN_2FA_FALLBACK`）。 (~2054 tok)
- `test_signature_matrix_service.py` — 签署矩阵服务的守卫（P9A-DLV-007 · SUP-005 · ADR-0008）。 (~5024 tok)
- `test_stream_batch_service.py` — 批次「提交校对」的地基能力（P9B-3b · T1）。 (~11176 tok)
- `test_stream_reference_count.py` — 物流「被引用数」的口径（P9B-4 · TODO-108）。 (~2544 tok)
- `test_stream_service.py` — P3.2 SIM-4：StreamService 物流 CRUD 契约测试（spec V1.6 §3.2.3）。 (~2619 tok)
- `test_stream_transition.py` — P3.2 SIM-13：StreamService.transition() 状态机集成测试（闭环审计 D-1）。 (~2982 tok)
- `test_template_service.py` — TemplateService tests (Task 2.6). (~1287 tok)
- `test_user_status_service.py` — **账号停用判定**的单一判定点（P9B-4 评审 #10）。 (~2760 tok)
- `test_workflow_progress_acceptance.py` — P9A-OBS-004 验收：写入 → 可查的 p99 ≤ 500ms（ADR-0047 §②）。 (~1270 tok)
- `test_workflow_progress_writer.py` — workflow_progress_writer 测试（ADR-0047 观测层的**唯一写入口**）。 (~2094 tok)
- `test_zz_dryrun_probe.py` — 探针：dry_run 对「状态不允许提交」的物流是否给出**假绿**。 (~629 tok)
- `test_zz_probe.py` — 探针：条目 1 在 flush 之后、commit 之前抛非预期异常 ⇒ session 处于脏状态 (~941 tok)
- `test_zz_probe2.py` — 探针 2：DB 级错误（flush 失败）⇒ session 被污染 ⇒ 后续条目还能不能处理？ (~765 tok)
- `test_zz_probe3.py` — 探针 3：预检的行锁在「提前返回」路径上有没有释放？ (~603 tok)

## pcs-backend/tests/services/ai/

- `test_ai_audit_task_pg.py` — AI 审计写库的**真 PG** 幂等（PG 车道 · P10-A · T10 的补充）。 (~2295 tok)
- `test_ai_audit_task.py` — AI 审计的**入队**与**幂等写库**（P10-A · Task T10 · Review Focus #3）。 (~2154 tok)

## pcs-backend/tests/services/common/

- `test_reference_c06.py` — 批 4：C-06 气体热值 vs Worley 16.3 WS-CA-PR-006 全 64 化合物对账测试。 (~2845 tok)

## pcs-backend/tests/services/cool_tower/

- `test_cool_tower_persist_service.py` — P6-2 Task 25 COOL_TOWER cool_tower_persist_service 测试 (~4921 tok)

## pcs-backend/tests/services/cost_est/

- `test_aace_class4.py` — AACE Class 4 全投资估算 + 风险概率分析服务单测。 (~1230 tok)
- `test_cost_est_persist_service.py` — P6-3 Task 36 COST_EST cost_est_persist_service 测试（SPEC §3.2.8）。 (~6111 tok)

## pcs-backend/tests/services/cv/

- `test_cv_engine.py` — P6-1 Task 8: cv_engine IEC 60534-2-1 Cv 计算核心测试。 (~2501 tok)
- `test_flashing_correction.py` — P6-4 Task 5 (C-24): cv/flashing_correction 单元测试 + 黄金 fixture + 集成测试。 (~4876 tok)

## pcs-backend/tests/services/equip_list/

- `test_auto_recover_stale_when_hash_unchanged.py` — 「重算哈希不变 ⇒ 自动恢复 `CHECKED`」（批 2 Task 9 · `TODO-301` ③ · 裁决 A3-①）。 (~2210 tok)
- `test_auto_sync.py` — 自动同步接线（SPEC P9 §3.2.5「CHECKED 触发同步的总开关」· `TODO-238` Task 4）。 (~1978 tok)
- `test_linkage.py` — 设备联动清扫（ADR-0025 · 裁决实施批 C · `TODO-238` Task 3）。 (~1604 tok)
- `test_publish_lock_order_pg.py` — 真 PG 车道：发布段 A 与最终签署的锁序无死锁（批 R3 · #13）。 (~3466 tok)
- `test_publish_via_signature_matrix.py` — 设备一览表**走交付物签署矩阵发布**（批 2 Task 6 · `TODO-308` · 裁决 2026-12-17 A1③）。 (~3618 tok)
- `test_publish_window_aggregate_pg.py` — **真库专属**：发布期闸的**行锁**在**真 PG** 上还生效（`TODO-313`）。 (~2035 tok)
- `test_publish_window_hard_blocks.py` — 发布期**四类边界硬阻断**（批 2 Task 4 · `TODO-311` · 裁决 A1 ① · 严闸）。 (~2935 tok)
- `test_publish_window.py` — 发布期闸（ADR-0025 · 裁决实施批 D · `TODO-240` Task 1）。 (~4862 tok)
- `test_recalc_content_recovery.py` — 追加式重算的内容哈希恢复（批 6 · TODO-342/343 · 裁决 A 口径）。 (~2181 tok)
- `test_source_modules.py` — 共享真相源 `source_modules` 的守卫（2026-12-15 · 裁决实施批 C · `TODO-238`）。 (~1312 tok)
- `test_source_sign_statuses_pg.py` — **真库专属**：`get_source_sign_statuses` 在**真 PG** 上的枚举语义。 (~1623 tok)
- `test_source_state_linkage_same_state.py` — **来源状态 ⇒ 设备同状态**联动（批 2 Task 8 · `TODO-301` ①② · 裁决 A3-①）。 (~1594 tok)
- `test_sync_service_concurrent_pg.py` — **真 PG 车道专属**：并发 `sync_from_source` 同 tag ⇒ advisory lock 串行化。 (~2739 tok)

## pcs-backend/tests/services/filtration/

- `test_filtration_persist_service.py` — P6-3 Task 34 FILTRATION filtration_persist_service 测试（SPEC §3.2.7）。 (~6151 tok)

## pcs-backend/tests/services/flare/

- `test_auto_fill.py` — 火炬输入自动取值服务测试（BEDD / 物流 / 热值 / 安全数据）。 (~1834 tok)
- `test_exact_calculations.py` — WS-CA-PR-002 / 004 / 012 / 026 / 033 样表精确计算回归测试。 (~2922 tok)
- `test_flare_persist_service.py` — P6-2 Task 23 FLARE_SYS flare_persist_service 测试（SPEC §3.2.3 P6-FLR-004）。 (~4885 tok)

## pcs-backend/tests/services/heat/

- `test_ache_params_keys.py` — `ache_params` JSONB 的**唯一键名契约**。 (~1042 tok)
- `test_htri_excel_parser.py` — htri 报表的 **Excel 版**解析。 (~2213 tok)

## pcs-backend/tests/services/open_channel/

- `test_open_channel_persist_service.py` — P6-3 Task 32 OPEN_CHANNEL open_channel_persist_service 测试（SPEC §3.2.6）。 (~6099 tok)

## pcs-backend/tests/services/pipe/

- `test_pipe_chain.py` — P4-2-5 PipeChainService 单元测试 + 落库 + API 集成。 (~11430 tok)
- `test_reference_c01.py` — WS-CA-PR-001 单相管线（SI 口径）参考对账测试。 (~3635 tok)
- `test_reference_c15.py` — P6-6A Task 7：C-15 PIPE 持液率 vs Reference 真实算例 REF-CA-PR-016 对账测试。 (~3401 tok)

## pcs-backend/tests/services/pipe/fixtures/

- `reference_c01_line_sizing.json` (~5410 tok)
- `reference_c15_eaton_cunliffe.json` (~1343 tok)
- `reference_c15_holdup.json` (~4147 tok)

## pcs-backend/tests/services/pipe_net/

- `test_reference_c13.py` — P6-6A Task 6 + P6-6B T3：C-13 PIPE_NET 浪涌压力 vs Reference 真实算例 REF-CA-PR-014 对账测试。 (~3976 tok)
- `test_surge_pressure.py` — P6-5+C-13 PIPE_NET 浪涌压力（水锤 + 段塞）单元测试。 (~4511 tok)

## pcs-backend/tests/services/pipe_net/fixtures/

- `reference_c13_surge_pressure.json` (~4240 tok)

## pcs-backend/tests/services/psv/

- `test_api2000_emergency_with_area.py` — 批 A 服务层：024 润湿面积 → API 2000 紧急泄放组合入口。 (~688 tok)
- `test_as1210_overpressure_composite.py` — 批 A 服务层：AS 1210 超压聚合（sizing / fire_case / max 三选一）。 (~763 tok)
- `test_breathing_valve_selection.py` — 批 A 服务层：024 normal/thermal 通风量 → 呼吸阀选型组合入口。 (~1117 tok)
- `test_fire_case.py` — PSV 外部火灾工况测试（API 521 / GB/T 150.1 / HG/T 20570.2）。 (~3098 tok)
- `test_hg20570_cases.py` — HG/T 20570.2-95 §7 事故工况泄放量公式单元测试。 (~3242 tok)
- `test_other_cases.py` — PSV 其他工况测试：仅保留有标准闭式解的液体热膨胀工况。 (~1008 tok)
- `test_psv_persist.py` — P5-3-6 PSV 落库 service dispatcher + helpers 单元测试。 (~3305 tok)
- `test_reference_c20.py` — P6-6A Task 12 + 2026-12-28 Worley 024 修订: C-20 PSV API 2000 7th 储罐通风 vs REF-CA-PR-024 对账。 (~4808 tok)
- `test_relief_aggregator.py` — PSV 多工况叠加聚合测试（仅支持有标准公式的工况）。 (~1167 tok)
- `test_relief_area.py` — PSV 泄放面积测试（API 520 / HG/T 20570.2-95 / 两相流）。 (~3813 tok)
- `test_valve_selection_rules.py` — HG/T 20570.2 资料 3.1–3.8 选型规则建议 / 校验测试。 (~1996 tok)
- `test_ws_ca_pr_025.py` — WS-CA-PR-025 AS 1210 / AS 1797 主路径逐格对账测试。 (~1626 tok)

## pcs-backend/tests/services/psv/fixtures/

- `reference_c20_api2000.json` — Declares areas (~9917 tok)
- `reference_c21_ws_ca_pr_025.json` (~1740 tok)

## pcs-backend/tests/services/psychro/

- `test_glycol_dehydration_api.py` — P6-6A-6 (Ruling 5 closure, v4) FULL 甘醇脱水系统 API 集成测试。 (~3691 tok)
- `test_glycol_dehydration.py` — P6-5 Task C1 (C-16 PSYCHRO 甘醇脱水) glycol_dehydration_service 单元测试。 (~9916 tok)
- `test_psychro_persist_service.py` — P6-2 Task 26 PSYCHRO psychro_persist_service + coolprop_version 测试 (~5963 tok)
- `test_reference_c19_natural_gas_water_content.py` — WS-CA-PR-019 天然气饱和水含量（Behr/Kazim + GPSA 酸气项）逐格对账测试。 (~1561 tok)
- `test_reference_c20_hydrate_inhibitor_inverse.py` — WS-CA-PR-020 水合物抑制剂反算逐格对账测试。 (~1141 tok)

## pcs-backend/tests/services/psychro/fixtures/

- `reference_c19_natural_gas_water_content.json` (~1924 tok)
- `reference_c20_hydrate_inhibitor_inverse.json` (~1196 tok)

## pcs-backend/tests/services/pump/

- `test_pump_system.py` — 泵排出口系统计算单测：DN 选型 / 调节阀压降派生 / 净扬程。 (~851 tok)
- `test_reference_c14.py` — WS-CA-PR-015 泵选型汇总对账测试（Case 1 / Pump-SI / Pump-English）。 (~1515 tok)

## pcs-backend/tests/services/pump/fixtures/

- `reference_c14_pump_sizing.json` (~3665 tok)

## pcs-backend/tests/services/report/

- `test_collector.py` — 10 类报表 collector —— SPEC §3.2.1(2) 的类型表。 (~1095 tok)
- `test_concurrent_upsert_transaction.py` — 并发同内容导出不得连带回滚调用方的事务（评审 #22）。 (~1828 tok)
- `test_datasource_registry.py` — 数据源注册表契约（纯元数据）。 (~1167 tok)
- `test_golden.py` — 10 类报表的 Golden 基线 —— 输出**稳定性**的回归闸。 (~948 tok)
- `test_join_project_scope.py` — JOIN 的项目隔离 —— b6 遗漏（用户 2026-10-13 分析发现）。 (~3086 tok)
- `test_margins.py` — **页边距单位契约** —— 三个渲染器共用。 (~369 tok)
- `test_output_format_whitelists.py` — 四份输出格式白名单必须是同一份（评审 #19）。 (~834 tok)
- `test_query_engine.py` — 取数引擎契约 —— 过滤/排序/字段选择/NULL 处理的**唯一实现**。 (~1333 tok)
- `test_renderer_pdf.py` — PDF 渲染器契约。 (~3143 tok)
- `test_renderer_visual.py` — **像素级**验证：关键模板元素必须真的画在纸上。 (~1393 tok)
- `test_renderers.py` — DOCX / XLSX 渲染器契约。 (~2382 tok)
- `test_report_service.py` — 生成编排契约 —— 二维码载荷 + 取数 + 渲染 + 内容哈希存储 + 审计。 (~3824 tok)
- `test_style_service.py` — c6：样式写入服务（版本 + 回滚 + 两档权限 + 审计）。 (~3032 tok)
- `test_style_wiring.py` — `resolve()` 接进生成路径。 (~1684 tok)
- `test_style.py` — ReportStyle 四级优先级合并的契约测试。 (~884 tok)
- `test_verify_secret_strength.py` — `REPORT_VERIFY_SECRET` 必须有长度下限（评审 #29）。 (~990 tok)
- `test_zz_debug_scope.py` — test_debug_collect (~386 tok)

## pcs-backend/tests/services/restriction/

- `test_drain_orifice_size.py` — P6-6A-7 SPEC §3.7.2 C-19 排污孔板 sizing inverse problem tests. (~2744 tok)

## pcs-backend/tests/services/util/

- `test_electricity_value_type_policy.py` — 电折标口径按项目产品类别强制 (用户裁决 2026-10-05「按 project 产品类型强制」). (~2934 tok)
- `test_energy_mj_from_config.py` — 耗能工质 MJ 从 CONFIG 推导 (Q2, 用户裁决 2026-10-05). (~1419 tok)
- `test_gas_media_and_low_temp_heat.py` — 工艺气体 / 低温热子表聚合 (P7-6B 收尾). (~2512 tok)
- `test_gb30251_config_conformance.py` — GB 30251-2024 附录A 表A.1 折标系数一致性回归 (2026-10-05). (~1427 tok)
- `test_utility_energy_summary.py` — P7 Sprint 2 T5: utility_energy_summary service 测试. (~9819 tok)

## pcs-backend/tests/services/vessel/

- `test_reference_c08.py` — WS-CA-PR-008 立式两相分离器 sizing 逐格对账测试（2026-12-28 批 7）。 (~1419 tok)
- `test_reference_c10.py` — WS-CA-PR-010 Rev A 两相分离器 sizing 逐格对账测试（2026-12-28 批 3）。 (~2545 tok)
- `test_reference_c13.py` — 2026-12-28 Worley 013 逐格对账测试：WS-CA-PR-013 容器部分容积 / 润湿面积。 (~1206 tok)
- `test_two_phase_separator_sizing.py` — P6-4 T2 C-08 两相分离器 sizing 单元测试（SPEC §3.4.2 V1.2）。 (~6511 tok)

## pcs-backend/tests/services/vessel/fixtures/

- `reference_c10_two_phase_separator.json` (~3012 tok)
- `reference_c13_vessel_geometry.json` (~1412 tok)

## pcs-backend/tests/workers/

- `test_cron_unique.py` — cron 的 `unique=True` 守卫（`TODO-307` I6）。 (~534 tok)
- `test_notification_cleanup.py` — P9A C3：通知 30 天保留清理（ADR-0049 §④ / SPEC P9A-NOT-004）。 (~893 tok)
- `test_report_tasks.py` — ARQ 报表异步任务 —— 状态持久化 + 重试审计 + 僵死回收。 (~10293 tok)
- `test_worker_registers_all_enqueued_tasks.py` — 每个入队的函数都必须在 ARQ worker 注册 —— 2026-10-13 实测发现。 (~6392 tok)

## pcs-frontend/

- `.pw-qa.config.ts` (~157 tok)
- `package.json` — Node.js package manifest (~536 tok)
- `playwright.config.ts` — Playwright E2E 配置 (P7-6B frontend / R1 §7 闭环). (~994 tok)
- `tsconfig.json` — TypeScript configuration (~191 tok)
- `vite.config.ts` — `/api` 代理目标 —— **可用 env 覆盖**（`VITE_API_PROXY_TARGET`）。 (~329 tok)
- `vitest.config.ts` (~356 tok)

## pcs-frontend/.gstack/qa-reports/

- `qa-report-pcs-frontend-2026-10-03-sprint3-batch2.md` — PCS Frontend QA Report — Sprint 3 Batch 2 (2026-10-03) (~1424 tok)

## pcs-frontend/docs/

- `handwritten-types-verdicts.md` — 同名手写类型逐条裁决（批 4c · TODO-289 · B4-2） (~1540 tok)

## pcs-frontend/e2e/

- `approval_flow.spec.ts` — 批 A 审批流转 UI 自动化（mock 通道）。 (~2419 tok)
- `audit_log.spec.ts` — AuditLogPage e2e (F-P2-009 Sprint 3 / Issue 7). (~864 tok)
- `channel-config.ts` — 真后端通道的**共享常量** —— P10-B 评审 #23。 (~353 tok)
- `cooling_water.spec.ts` — P7-6B CoolingWaterPage 端到端测试 (Playwright / R1 §7.2 9 类水). (~966 tok)
- `deliverable_sign.spec.ts` — 交付物级签署写面（Playwright e2e · P9B-2 · T8 / T10）。 (~830 tok)
- `energy_summary.spec.ts` — P7 Sprint 2 T5 EnergySummaryAggregatePage 端到端测试 (Playwright / R1 §7). (~1139 tok)
- `fixtures.ts` — Playwright e2e fixtures (F-P2-009 Sprint 3 / Issue 7). (~1031 tok)
- `global-setup.ts` — Playwright `globalSetup` —— 真后端通道的 **fail-fast**（P10-B 评审 #23）。 (~369 tok)
- `real_backend_flows.spec.ts` — 真后端通道的 **5 条 UI 流**（P10-B · Task T7）。 (~1733 tok)
- `real_backend_route_sweep.spec.ts` — 真后端通道的**路由可达性扫描**（P10-B · T8 QA · 可重复跑的 QA 工具）。 (~2835 tok)
- `real_backend_smoke.spec.ts` — 真后端通道的**冒烟**（P10-A · Task T3 · 评审 #8 改过）。 (~540 tok)
- `record_actions.spec.ts` — 记录操作栏（Playwright e2e · P9B-2 · T10）。 (~658 tok)
- `result_edit_conflict.spec.ts` — 编辑冲突 409 分流（Playwright e2e · P9B-1 T7）。 (~518 tok)
- `stream_batch_submit.spec.ts` — 批量提交校对的 e2e（P9B-3b · D6-A）。 (~806 tok)
- `tmp_debug.spec.ts` — Declares info (~189 tok)
- `tmp_route_sweep.spec.ts` — 临时：批末**路由可达性**扫描（P10-B · T8 QA）。 (~765 tok)

## pcs-frontend/scripts/

- `audit-handwritten-types.mjs` — 手写类型 vs 生成契约的漂移审计（2026-10-19，TODO-039 审计） (~2625 tok)
- `handwritten-types-inventory.d.mts` — `handwritten-types-inventory.mjs` 的类型声明（给 TS 侧用）。 (~639 tok)
- `handwritten-types-inventory.mjs` — 手写类型 × 生成契约的**同名清单**（TODO-064 · 清理计划 §1.5 · D7-A）。 (~2749 tok)

## pcs-frontend/src/

- `App.tsx` — 治理页的**允许角色**（照后端 `require_roles`）。 (~2729 tok)
- `main.tsx` — Dev 环境挂载 MSW worker；prod 构建时本 if 块被 tree-shake 移除 (~280 tok)
- `vite-env.d.ts` — 是否挂 MSW（评审 #23 · 2026-11-12）。 (~196 tok)

## pcs-frontend/src/api/

- `admin.ts` — ADMIN 用户管理客户端 —— P9B-2 · SPEC §7.20 / P9A-ADM-001/002。 (~382 tok)
- `audit.ts` — Audit Query API 客户端 (F-P2-009 Sprint 3 / Issue 7). (~994 tok)
- `batchCCalc.ts` — 批 C 计算 API 客户端（6 入口 × 3 端点 + 1 参考表端点）。 (~1698 tok)
- `batchCCalcTypes.ts` — 批 C 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`）。 (~900 tok)
- `changeImpact.ts` — 变更影响（CIA）客户端（P9B-1 · SPEC §6.7.1 · ADR-0048）。 (~717 tok)
- `changeNotices.ts` — 变更单闭环 API 客户端（TODO-083 · P9A-DLV-011 T4 的前端面）。 (~714 tok)
- `client.ts` — 401 里**表示会话结束**的错误码。 (~940 tok)
- `common.ts` — COMMON 计算 API 客户端（P6-5 前端补课 / 3 计算页）。 (~713 tok)
- `configAssets.ts` — 配置资产（`config_assets`）的动作客户端（裁决实施批 F · Task 4）。 (~725 tok)
- `coolTower.ts` — COOL_TOWER 计算 API 客户端（批 R · TODO-270 · 批 S2k「存为结果」）。 (~487 tok)
- `costEst.ts` — COST_EST 计算 API 客户端（six-tenths rule / CEPCI adjustment / cost correlation）。 (~875 tok)
- `deliverables.ts` — 交付物读面客户端 —— P9B-2 · SPEC §6.24 / §7.19。 (~1437 tok)
- `equipList.ts` — 设备台账 API 客户端（EQUIP_LIST · SPEC §7.13 · P10-C · T3）。 (~1162 tok)
- `equipmentCodes.ts` — 设备编号模板 API 客户端（公司级模板 + 项目级配置 + 校验）。 (~1944 tok)
- `errors.ts` — 统一错误信封的解析（P9B-1 · SPEC §6.21 P9A-LCK-006）。 (~1318 tok)
- `flare.ts` — FLARE 计算 API 客户端（header sizing / KOD + water seal / stack + radiation / tip）。 (~591 tok)
- `flash.ts` — FLASH 计算 API 客户端（P4-1-3 契约 + 只算不落库）。 (~2014 tok)
- `health.ts` — 健康检查客户端（P9B-1 · SPEC §6.23 / P9A-NOT-006）。 (~189 tok)
- `heat.ts` — P5-4 HEAT 计算 + 重量估算 API 客户端（V1.3 SPEC §7.11.6）。 (~921 tok)
- `imports.ts` — SIM 导入 API 客户端（Excel 模板下载 / 预览 / 提交）· TODO-243。 (~592 tok)
- `locks.ts` — 编辑锁**操作**客户端（P9B-1 · SPEC §6.21 · ADR-0048）。 (~941 tok)
- `meta.ts` — Meta API 客户端（状态机 + 权限矩阵）—— P9B-2 · T4 的数据源。 (~590 tok)
- `notifications.ts` — 通知 API 客户端（P9A Z 收口 · SPEC §6.20 · ADR-0049 §①）。 (~662 tok)
- `petroleum.ts` — 石油馏分物性估算 API 客户端（PetroleumService 契约）。 (~470 tok)
- `pipeCalc.ts` — PIPE 批 B 计算 API 客户端（12 个入口 × 3 端点）。 (~1354 tok)
- `pipeCalcTypes.ts` — PIPE 批 B 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`）。 (~1329 tok)
- `pipeCodes.ts` — 管道代码格式配置 API 客户端（公司级模板 + 项目级配置）。 (~2100 tok)
- `pms.ts` — PMS / BEDD API 客户端（P10-H · T2 · TODO-195）。 (~644 tok)
- `projects.ts` — 项目 API 客户端（P9B-2 · 延后的 minor · Batch F）。 (~2349 tok)
- `projectTemplates.ts` — 项目模板**治理**客户端（裁决实施批 F · TODO-314）。 (~476 tok)
- `psvCalc.ts` — PSV 批 A 计算 API 客户端（5 个入口 × 3 端点）。 (~1528 tok)
- `psychro.ts` — PSYCHRO 计算 API 客户端（P6-5 前端补课 / 3 计算页）。 (~334 tok)
- `recordActions.ts` — 记录级写面客户端（9 态动作 + 批注）—— P9B-2 · SPEC §6.3 / §7.19.1。 (~1178 tok)
- `records.ts` — 记录域 API 客户端（P9B-1 · SPEC §6.21 · ADR-0048）。 (~1507 tok)
- `reportBuilder.ts` — REPORT_BUILDER 前端客户端（b10–b12 + c6）。 (~2374 tok)
- `restriction.ts` — 限制装置既有端点客户端： (~224 tok)
- `signatureMatrices.ts` — 签署矩阵管理 API 客户端（TODO-070 · P9A-DLV-011 T3 的前端面）。 (~1648 tok)
- `status.ts` — 系统状态客户端（P10-C · T1b · SPEC §10.4）。 (~356 tok)
- `stream.ts` — SIM 物流 API 客户端（P9B-3 · T6/T7/T8 扩展）。 (~2865 tok)
- `streamSymbols.ts` — 管道编号及物流代码 API 客户端（项目作用域符号表）。 (~813 tok)
- `systemSettings.ts` — 系统参数客户端（§7.20.1 · P9B-3）。 (~263 tok)
- `todos.ts` — 待办 API 客户端（P9A Z 收口 · SPEC §6.22 · ADR-0049 §②）。 (~182 tok)

## pcs-frontend/src/components/

- `ProjectCreateForm.tsx` — 建项目表单（P10-K · W-6c）—— **项目页与向导共用**。 (~1700 tok)
- `RequireAuth.tsx` — 登录闸：没有 token ⇒ 跳 `/login`。 (~637 tok)
- `RequireRole.tsx` — 角色闸：**直接敲 URL** 进治理面时的兜底（裁决实施批 I · T4）。 (~248 tok)

## pcs-frontend/src/components/common/

- `ChangeImpactPanel.tsx` — ChangeImpactPanel — 变更影响分析面板（P45-1-8 / Task 13）。 (~3965 tok)
- `CommentPanel.tsx` — 批注面板（P9B-2 · T5 · SPEC §7.19.1「批注面板：右侧抽屉」）。 (~1391 tok)
- `EditConflictModal.tsx` — EditConflictModal —— 409 保存冲突弹窗（P9B-1 · SPEC §6.21 P9A-LCK-005）。 (~1222 tok)
- `EditLockIndicator.tsx` — EditLockIndicator —— 编辑锁状态提示（P9B-1 · SPEC §6.21 P9A-LCK-003）。 (~527 tok)
- `NotificationCenter.tsx` — NotificationCenter — 通知中心（P45-1-13 建 · P9A Z 收口按契约重绑）。 (~1844 tok)
- `PageHeader.tsx` — PageHeader — 统一页面头部（P45-3-0 / Task 27）。 (~793 tok)
- `ProjectSelector.tsx` — `ProjectSelector` —— 顶栏的**项目切换**（P10-H · T1 · TODO-194） (~1000 tok)
- `RealtimeStatusBanner.tsx` — RealtimeStatusBanner —— 通知实时推送的状态与降级（P9B-1 · SPEC §6.23）。 (~381 tok)
- `RecordActions.tsx` — RecordActions —— 记录操作按钮组（P9B-2 · T4 · SPEC §6.3）。 (~3443 tok)
- `RecordTimeline.tsx` — 记录状态时间线（P9B-2 · T5 · SPEC §7.19.1「状态时间线」）。 (~750 tok)
- `SchemaForm.tsx` — SchemaForm — 通用动态表单（P45-1-14 / Task 19）。 (~2480 tok)
- `ScopeNotice.tsx` — `ScopeNotice` —— 「**没有项目作用域**」的提示（批 A3 · T1-c · TODO-167）。 (~228 tok)
- `StateBadge.tsx` — StateBadge — 9 态工程状态徽章组件（P45-1-1 / Task 6）。 (~3260 tok)
- `StateBadgeBoundary.tsx` — 状态徽章的**局部**错误边界 —— 一个未知状态**不能打挂整页**。 (~576 tok)
- `TodoPanel.tsx` — TodoPanel —— 我的待办（P9B-1 · SPEC §6.22 · ADR-0049 §②）。 (~787 tok)
- `WorkflowProgressPanel.tsx` — WorkflowProgressPanel —— 一条工作流的步骤进度（P9B-1 · SPEC §6.24）。 (~2176 tok)
- `workflowTabs.ts` — 工作流类型 tab 的**词表**（P9B-1 · SPEC §6.24）。 (~506 tok)

## pcs-frontend/src/components/deliverables/

- `DeliverableSignDialog.tsx` — DeliverableSignDialog —— 交付物级签署**写面**（P9B-2 · T8 · SPEC §7.19）。 (~4149 tok)

## pcs-frontend/src/constants/

- `configStateMachine.ts` — 治理面（**配置资产** + **项目模板**）的状态机 / 错误码 —— **唯一真相源**。 (~904 tok)
- `env.ts` — 前端常量统一来源（P5 frontend 收口 checklist 收口项 #1）。 (~294 tok)
- `equipmentStatus.json` (~20 tok)
- `equipPublish.ts` — 设备表发布的**角色口径**（批 3 · `TODO-312` · 裁决 B3-1）。 (~506 tok)
- `equipPublishRoles.json` (~32 tok)
- `equipSourceModules.json` (~29 tok)

## pcs-frontend/src/hooks/

- `useComputeStreams.ts` — 契约字段（管段物流号）；旧测试 fixture 可能只带 tag_number。 (~2102 tok)
- `useEditBaseline.ts` — 三档并发基线判定（P9B-1 · SPEC §6.21 P9A-LCK-006 · ADR-0048 §⑥）。 (~824 tok)
- `useEditLock.ts` — 编辑锁 hook（P9B-1 · SPEC §6.21 P9A-LCK-001~005 · ADR-0048）。 (~1439 tok)
- `useProjectScope.ts` — `useProjectScope` —— 当前**项目作用域**（P10-H · T1 · TODO-194）。 (~813 tok)

## pcs-frontend/src/layouts/

- `MainLayout.tsx` — 设计/计算模块的后端 ACL 白名单（各计算 / 配置端点同口径）。 (~4580 tok)

## pcs-frontend/src/lib/

- `csv.ts` — CSV 导出工具（P9B-2 · T7）。 (~470 tok)
- `pipeClassSch.ts` — 管子等级 `sch_series_json`（DN → Sch 映射）的展示摘要。 (~1299 tok)

## pcs-frontend/src/mocks/

- `auth.ts` — MSW mock —— **角色判定**（`TODO-325` · 裁决实施批 H · Task 3）。 (~933 tok)
- `browser.ts` — MSW browser worker — dev 环境挂载（P45-0-5） (~418 tok)
- `changeNotices.ts` — 变更单闭环的 MSW handlers（TODO-083 · P9A-DLV-011 T4 的前端）。 (~2150 tok)
- `configAssets.ts` — MSW mock —— 配置资产（`config_assets`）的**状态流转**四端点（裁决实施批 F）。 (~2903 tok)
- `fixtures.ts` — MSW mock 的**共享 fixture / helper**（TODO-098 拆分产物）。 (~7661 tok)
- `handlers.ts` — MSW handlers —— 离线 mock server 的**聚合模块**（P45-0-5 + QA 2026-09-16） (~1552 tok)
- `heat.ts` — P5-4 HEAT MSW handlers + fixtures — 单一来源（防 P5c MEDIUM 双份维护漂移）。 (~1463 tok)
- `imports.ts` — SIM 导入 MSW handlers（Excel 模板 / 预览 / 提交）· TODO-243。 (~634 tok)
- `mode.ts` — **mock 通道**的判定（一处真相源）。 (~133 tok)
- `projectTemplates.ts` — MSW mock —— 项目模板**治理**面（裁决实施批 F · TODO-314）。 (~1870 tok)
- `reportBuilder.ts` — REPORT_BUILDER 的 MSW handlers + fixtures（b10–b12 / c6）。 (~3384 tok)
- `results.ts` — 6 类结果记录的 mock **POST**（TODO-278）。 (~2179 tok)
- `signatureMatrices.ts` — 签署矩阵的 seed + MSW handlers（TODO-079 · P9A-DLV-011 T3 的前端）。 (~3318 tok)
- `signFlow.ts` — 签署流程 + ADMIN 的 MSW handlers（P9B-2 · T10）。 (~5427 tok)
- `store.ts` — mock 的**内存 store**（批 S2l · TODO-277）。 (~881 tok)
- `systemSettings.ts` — 系统参数的 seed + MSW handlers（P9B-3 · T5）。 (~1051 tok)

## pcs-frontend/src/mocks/domains/

- `approvalStore.ts` — MSW mock —— 计算类记录的批准链内存态（dev / e2e 用）。 (~1208 tok)
- `auth.ts` — MSW mock —— **认证**（dev-only）。 (~509 tok)
- `batchCCalc.ts` — MSW mock —— 批 C 六个入口（每入口 calculate / results POST / results GET） (~6095 tok)
- `calc.ts` — MSW mock —— **计算类端点**（dev-only）。 (~4561 tok)
- `calcModules.ts` — MSW mock —— FLARE / FILTRATION / OPEN_CHANNEL / COST_EST 计算端点。 (~7163 tok)
- `config.ts` — MSW mock —— **配置域**（dev-only）。 (~2530 tok)
- `contract.ts` — MSW mock —— **OpenAPI 契约端点组**（`handlers`）。 (~9034 tok)
- `equipmentCodes.ts` — MSW mock —— 公司级 / 项目级设备编号模板与编号校验。 (~5896 tok)
- `flash.ts` — MSW mock —— FLASH 计算/保存端点（P4-1-3 契约 + 只算不落库）。 (~1780 tok)
- `pipeCalc.ts` — MSW mock —— PIPE 批 B 十二个入口（每入口 calculate / results POST / results GET）。 (~5493 tok)
- `pipeCodes.ts` — MSW mock —— 项目级管道代码格式配置与生成/校验。 (~7990 tok)
- `psvCalc.ts` — MSW mock —— PSV 批 A 五个入口（每入口 calculate / results POST / results GET）。 (~6655 tok)
- `streams.ts` — MSW mock —— **物流（SIM）**（dev-only）。 (~2808 tok)
- `streamSymbols.ts` — MSW mock —— **管道编号及物流代码**（项目作用域符号表，dev + 测试共用）。 (~3741 tok)

## pcs-frontend/src/mocks/seed/

- `deliverables.ts` — 交付物的 seed（P9B-1 · SPEC §6.24 · 交付物进度页）。 (~680 tok)
- `equipment.ts` — 设备台账 seed — 3 行（P10-C · T3 · TODO-157） (~743 tok)
- `ids.ts` — mock seed 的 **id 常量**（批 S2l · TODO-276）。 (~1828 tok)
- `meta.ts` — Meta seed fixture — 与 pcs-backend Task 4.5 V1.1 一致（P45-0-5） (~3260 tok)
- `pipe-classes.ts` — PipeClass seed — 4 条（QA 11 组件实例化 P1） (~1043 tok)
- `pipe-line.ts` — PipeLineList seed — 5 行（QA 11 组件实例化 P1 · **P10-C · T2 重塑**） (~1872 tok)
- `pms.ts` — PMS / BEDD seed（P10-H · T2 · TODO-195）。 (~5390 tok)
- `projects.ts` — 项目 + 我的授权 seed（P10-H · T1 · TODO-194 · 项目选择器的数据源）。 (~518 tok)
- `results.ts` — 6 类可编辑结果记录的 seed（P9B-1 · SPEC §6.21）。 (~2332 tok)
- `signFlow.ts` — 签署流程 + ADMIN 的 seed（P9B-2 · T10）。 (~1309 tok)
- `streams.ts` — Stream seed — 5 条 SIM 物流（QA 11 组件实例化 P1） (~2380 tok)
- `workspaces.ts` — 工作区 + 清单 seed — 3 + 10 条（QA 11 组件实例化 P1） (~1957 tok)

## pcs-frontend/src/pages/

- `DashboardPage.tsx` — DashboardPage (~584 tok)
- `LoginPage.tsx` — MOCK_ACCOUNTS — renders form (~857 tok)
- `NotFoundPage.tsx` — 未知路由的 404 页（TODO-352）—— 替换 React Router 的默认开发者错误页。 (~150 tok)
- `routeWrappers.tsx` — 路由层默认 fixtures 包装器（QA fix / ISSUE-002 + 11 组件实例化） (~14654 tok)

## pcs-frontend/src/pages/admin/

- `ProjectAdminPage.tsx` — ADMIN 建项目页（P9B-2 · 延后的 minor · Batch F · SPEC §7.20）。 (~1899 tok)
- `SystemSettingsPage.tsx` — 系统参数页（§7.20.1 · P9B-3 · T5）。 (~1906 tok)
- `UserAdminPage.tsx` — ADMIN 用户管理页（P9B-2 · T7 · SPEC §7.20「用户管理（AD 同步）」/ P9A-ADM-001/002）。 (~3413 tok)

## pcs-frontend/src/pages/audit/

- `AuditLogPage.tsx` — AuditLogPage — 审计日志查询（F-P2-009 Sprint 3 / Issue 7 · **P9B-2 扩展**）。 (~5248 tok)

## pcs-frontend/src/pages/bedd/

- `BeddPage.tsx` — BeddPage — BEDD 文档（P10-H · T2 · TODO-195 · SPEC §7.5）。 (~7208 tok)
- `UnitSystemSwitch.tsx` — 单位制切换（P10-K · W-4 · SPEC §7.5 单位制切换）。 (~1220 tok)
- `UtilityEditors.tsx` — BEDD 公用工程结构化编辑器（UtilityStreams / ElectricalSpecs）。 (~5912 tok)

## pcs-frontend/src/pages/common/

- `AllowableStressPage.tsx` — AllowableStressPage — 许用应力（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~1574 tok)
- `propertyFavorites.ts` — 物性收藏的本地持久化。 (~346 tok)
- `PropertySearchPage.tsx` — PropertySearchPage — 组分物性查询（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~1506 tok)
- `ToxicityExplosivityPage.tsx` — ToxicityExplosivityPage — 毒性爆炸（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~1782 tok)

## pcs-frontend/src/pages/config/

- `ApprovalPanelPage.tsx` — ApprovalPanelPage — CONFIG 审批面板（P45-2-7 / Task 25）。 (~2667 tok)
- `AssetListPage.tsx` — AssetListPage — CONFIG 资产列表 + 详情（P45-2-3 / Task 21）。 (~3236 tok)
- `coefficientMapping.ts` — 系数表页面模型 ↔ `ConfigVersion.content_json` 映射。 (~430 tok)
- `FormulaEditorPage.tsx` — FormulaEditorPage — 公式编辑器（P45-2-4 / Task 22）。 (~3906 tok)
- `formulaMapping.ts` — 公式页面模型 ↔ `ConfigVersion.content_json` 映射。 (~1192 tok)
- `ProjectTemplatePage.tsx` — ProjectTemplatePage —— 项目模板**治理页**（裁决实施批 F · TODO-314）。 (~2974 tok)

## pcs-frontend/src/pages/cool_tower/

- `MerkelPage.tsx` — COOL_TOWER Merkel 冷却数计算页（批 R · TODO-270）。 (~4302 tok)
- `TowerCurvePage.tsx` — 冷却塔特性曲线页（`calc_tower_curve_kav_l`）： (~2928 tok)

## pcs-frontend/src/pages/cost_est/

- `AaceClass4Page.tsx` — AACE Class 4 全投资估算 + 风险概率分析页。 (~8033 tok)

## pcs-frontend/src/pages/cv/

- `As2360Page.tsx` — AS 2360.1.1 控制阀页（两 Tab，各自独立计算 / 保存 / 列表 / 校审）： (~8568 tok)
- `CvComputePage.tsx` — CV 控制阀 Cv 计算页（P6-5 前端补课 / 3 计算页之三）。 (~6616 tok)

## pcs-frontend/src/pages/deliverables/

- `DeliverableProgressPage.tsx` — DeliverableProgressPage —— 交付物的签署进度（P9B-1 · SPEC §6.24 · P9B-2 扩展）。 (~7309 tok)
- `SignatureMatrixPage.tsx` — SignatureMatrixPage —— 签署矩阵管理面（TODO-079 · P9A-DLV-011 T3 的前端）。 (~5899 tok)

## pcs-frontend/src/pages/equip/

- `EquipListPublishPage.tsx` — EquipListPublishPage —— 设备表发布向导（ADR-0025 · 批 3 · `TODO-312`）。 (~3378 tok)
- `EquipmentListPage.tsx` — EquipmentListPage — 设备台账（SPEC §7.13 · **P10-C · T3 新建**）。 (~5354 tok)

## pcs-frontend/src/pages/equipment_code/

- `EquipmentCodeDesignerPage.tsx` — 设备编号模板设计器（公司级 / 项目级）。 (~10420 tok)
- `equipmentCodeFormat.ts` — 设备编号格式定义 —— 归一化、EQP-V01..V08 校验、示例预览、编号匹配。 (~3585 tok)
- `useEquipmentCodeFormat.ts` — 读取当前项目生效的设备编号格式：项目级 PUBLISHED 优先，否则公司级 PUBLISHED。 (~507 tok)

## pcs-frontend/src/pages/flare/

- `FlareComputePage.tsx` — FLARE 火炬系统计算页（总管 / KOD + 水封 / 火炬高度与热辐射 / 火炬头）。 (~14467 tok)

## pcs-frontend/src/pages/flash/

- `FlashComputePage.tsx` — FlashComputePage — FLASH 计算界面（P45-3-4 / Task 31）。 (~4199 tok)

## pcs-frontend/src/pages/heat/

- `HeatCalcPanel.tsx` — HeatCalcPanel — 换热器工艺计算面板（POST /api/v1/heat/calculate）。 (~8185 tok)
- `HeatComputePage.tsx` — HeatComputePage — 换热器计算界面（V1.3 SPEC §7.11.6）。 (~5562 tok)

## pcs-frontend/src/pages/petroleum/

- `PetroleumComputePage.tsx` — 石油馏分物性估算页（PetroleumService + 物流虚拟组分）。 (~4434 tok)

## pcs-frontend/src/pages/pipe/

- `PipeComputePage.tsx` — PipeComputePage — PIPE 计算界面（接入后端 /pipe/calc-chain）。 (~23487 tok)
- `pipeExtraConfig.ts` — PIPE 批 B 扩展计算面板的入口配置（纯数据 + 请求构造，无 JSX）。 (~8777 tok)
- `PipeExtraEntry.tsx` — PIPE 批 B 通用入口面板：输入 Form + 计算 / 保存 / 提交校审 + 结果 + 历史记录。 (~2883 tok)
- `PipeExtraPanel.tsx` — PIPE 扩展计算面板（挂在 PipeComputePage「扩展计算」Tab）。 (~6401 tok)
- `PipeLineListPage.tsx` — PipeLineListPage — 管道一览表（P45-3-5 / Task 32 · **P10-C · T2 改：列清单对齐 SPEC**）。 (~2121 tok)

## pcs-frontend/src/pages/pipe_class/

- `codeFormat.ts` — 管道代码格式定义 —— 归一化、FMT 9 条规则校验、示例预览。 (~2671 tok)
- `CodeFormatDesignerPage.tsx` — 代码格式设计器（SPEC §7.9.5 · 项目作用域 / 公司级模板管理）。 (~10431 tok)
- `PipeClassListPage.tsx` — PipeClassListPage — PIPE_CLASS 等级列表（P45-3-2 / Task 29）。 (~1592 tok)
- `SymbolTablePage.tsx` — 管道编号及物流代码（原「符号表」，SPEC §7.9.4）。 (~5273 tok)

## pcs-frontend/src/pages/pipe_net/

- `cycleDetection.ts` — PIPE_NET 环路检测（TODO-040）。 (~404 tok)
- `layout.ts` — PIPE_NET 自动布局（TODO-040）：dagre，rankdir LR。 (~366 tok)
- `PipeNetTopologyPage.tsx` — PipeNetTopologyPage — PIPE_NET 拓扑编辑器（TODO-040 完整版）。 (~3356 tok)
- `serialize.ts` — PIPE_NET 图序列化（TODO-040）：`{nodes, edges}` ⇄ JSON。 (~452 tok)
- `SurgePressurePage.tsx` — 管网浪涌压力页（PIPE_NET）。 (~4908 tok)

## pcs-frontend/src/pages/pms/

- `PmsDetailDrawer.tsx` — PMS 等级明细 Drawer：查看 / 编辑等级头（SERVICE/C.A./PWHT/BRANCH TABLE）、 (~3098 tok)
- `PmsPage.tsx` — PmsPage — PMS 管道材料规格（P10-H · T2 · TODO-195）。 (~4261 tok)

## pcs-frontend/src/pages/psv/

- `Api2000EmergencyPage.tsx` — PSV API 2000 紧急泄放页。 (~6169 tok)
- `Api2000NormalVentingPage.tsx` — PSV API 2000 正常/热呼吸 + 润湿面积页（两个 Tab，各自独立的计算/保存/记录）。 (~7724 tok)
- `As1210OverpressurePage.tsx` — PSV AS 1210/1797 超压页（sizing + 火灾工况 + 容量口径三选一）。 (~6814 tok)
- `BreathingValveHubPage.tsx` — PSV 呼吸阀选型（API 2000）合并页 —— 同一页面按工况分 4 个 Tab： (~600 tok)
- `BreathingValvePage.tsx` — PSV 呼吸阀选型页（024 normal/thermal → API 2000 选型）。 (~4820 tok)
- `psvCalcShared.tsx` — PSV 批 A 计算页共用组件：记录表格 / 公式溯源标签 / 键值表。 (~677 tok)
- `psvCalcUtils.ts` — PSV 批 A 计算页共用工具（纯函数 + hook，与组件文件分开以过 react-refresh 规则）。 (~972 tok)
- `PsvComputePage.tsx` — PsvComputePage — PSV 安全阀计算界面（V1.2 SPEC §7.11.5）。 (~35144 tok)

## pcs-frontend/src/pages/psychro/

- `SaturationWaterContentPage.tsx` — PSYCHRO 饱和水含量计算页（P6-5 前端补课 / 3 计算页之二）。 (~5074 tok)

## pcs-frontend/src/pages/pump/

- `PumpComputePage.tsx` — PumpComputePage — PUMP 计算界面（接入后端 /pump/calc-chain）。 (~26324 tok)

## pcs-frontend/src/pages/records/

- `PendingApprovalsPage.tsx` — PendingApprovalsPage —— 计算类记录的「待审核」汇总队列。 (~1988 tok)

## pcs-frontend/src/pages/report/

- `definitionBody.ts` — 定义体 ⇄ 编辑态的纯函数转换。 (~1072 tok)
- `FilterTreeEditor.tsx` — 过滤条件树编辑器（第二批）。 (~2529 tok)
- `JoinPicker.tsx` — JOIN 白名单选择器（b6 第二批）。 (~724 tok)
- `ReportDefinitionEditorPage.tsx` — ReportDefinitionEditorPage — 定义编辑器（b10）。 (~4376 tok)
- `ReportDefinitionListPage.tsx` — ReportDefinitionListPage — REPORT_BUILDER 定义管理列表（b12）。 (~1595 tok)
- `ReportExecutePage.tsx` — ReportExecutePage — 执行面板（b11）。 (~5091 tok)
- `ReportReviewQueuePage.tsx` — ReportReviewQueuePage —— **「待我审核」队列**（P10-I · T1 · TODO-197）。 (~2190 tok)
- `ReportStylePage.tsx` — ReportStylePage — 样式管理（c6）。 (~3019 tok)
- `reviewIgnored.ts` — 「忽略」的本地存储 —— P10-I · T1（人裁 ④ · 2026-11-23）。 (~721 tok)

## pcs-frontend/src/pages/restriction/

- `RestrictionPage.tsx` — 限制装置页（三 Tab）： (~11569 tok)

## pcs-frontend/src/pages/results/

- `ChangeNoticeAction.tsx` — ChangeNoticeAction —— 结果记录行上的**变更动作**（TODO-083 · P9A-DLV-011 T4 的前端）。 (~1407 tok)
- `RecordDetailDrawer.tsx` — 记录详情抽屉（P9B-2 · T5 · SPEC §7.19.1）。 (~628 tok)
- `ResultEditDrawer.tsx` — ResultEditDrawer —— 通用编辑抽屉（P9B-1 · SPEC §6.21 P9A-LCK-001~006）。 (~2821 tok)
- `ResultListPage.tsx` — ResultListPage —— 通用结果列表页（P9B-1 · SPEC §6.21）。 (~2587 tok)
- `resultModules.ts` — 6 个可编辑结果模块的**类型化描述符**（P9B-1 · SPEC §6.21）。 (~3518 tok)

## pcs-frontend/src/pages/sep_equip/

- `SepEquipComputePage.tsx` — SepEquipComputePage — SEP_EQUIP 分离设备计算界面（P5-2-4 / Task 12）。 (~4406 tok)
- `ThreePhaseSeparatorPage.tsx` — 三相分离器计算页（SEP_EQUIP）。 (~5926 tok)

## pcs-frontend/src/pages/sim/

- `ImportWizardPage.tsx` — ImportWizardPage — SIM 物流导入向导（P45-3-1 / Task 28 极简版 · **TODO-243 接上真链路**）。 (~3302 tok)
- `streamDetailData.ts` — 物流详情页可选数据块映射。 (~1445 tok)
- `StreamDetailPage.tsx` — StreamDetailPage — SIM 物流详情（SPEC §7.7.2 · P9B-3 · T8）。 (~1888 tok)
- `StreamListPage.tsx` — SIM 物流列表页（SPEC §7.7.1 · P9B-3 · T6）。 (~7913 tok)
- `StreamManualWizardPage.tsx` — 物流手动创建向导（SPEC §7.7.3「手工」分支 · P9B-3 · T7）。 (~5784 tok)

## pcs-frontend/src/pages/sim/hooks/

- `useStreamBatchSubmit.ts` — 批次「提交校对」的状态持有者（P9B-4 · TODO-116）。 (~1064 tok)

## pcs-frontend/src/pages/sim/tabs/

- `StreamBasicTab.tsx` — 物流详情 —— 「基本信息」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~1518 tok)
- `StreamCompositionTab.tsx` — 物流详情 —— 「组成」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~806 tok)
- `StreamConnectionsTab.tsx` — 物流详情 —— 「设备连接」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~334 tok)
- `StreamLineageTab.tsx` — 物流详情 —— 「血缘」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~1376 tok)
- `StreamPropertiesTab.tsx` — 物流详情 —— 「物性」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~944 tok)
- `StreamReviewLogTab.tsx` — 物流详情 —— 「校核记录」Tab（SPEC §7.7.2 · P9B-3 · T8 · TODO-112 改）。 (~1054 tok)
- `StreamStatePointsTab.tsx` — 物流详情 —— 「状态点」Tab（SPEC §7.7.2 · P9B-3 · T8）。 (~836 tok)

## pcs-frontend/src/pages/system/

- `StatusPage.tsx` — 系统状态页（P10-C · T1b · SPEC §10.4）。 (~1418 tok)

## pcs-frontend/src/pages/util/

- `CoolingWaterPage.tsx` — CoolingWaterPage — P7-6B 冷却水子表 UI（P7 Sprint 2 R1 §7.2）。 (~3516 tok)
- `EnergySummaryAggregatePage.tsx` — EnergySummaryAggregatePage — 综合能耗聚合 UI（P7 Sprint 2 T5 / R1 §7）。 (~3544 tok)

## pcs-frontend/src/pages/vessel/

- `VesselComputePage.tsx` — VesselComputePage — VESSEL 容器计算界面（P5-1-4 / Task 5）。 (~5084 tok)

## pcs-frontend/src/pages/wizard/

- `ProjectWizardPage.tsx` — ProjectWizardPage — 项目向导（P10-K · W-6 · SPEC §7.5）。 (~3820 tok)

## pcs-frontend/src/store/

- `auth.ts` — Zustand auth store 形状（双 token + 用户身份 + setSession 写入 + clear 清理）。 (~935 tok)
- `degradation.ts` — 降级横幅的全局状态（P9B-1 · SPEC §6.21 P9A-LCK-004）。 (~182 tok)
- `projectScope.ts` — 项目作用域 store（P10-H · T1 · TODO-194）。 (~3241 tok)

## pcs-frontend/src/styles/

- `theme.ts` — PCS AntD 5 主题映射 — 完整 15+ token + components 段 (~705 tok)

## pcs-frontend/src/types/

- `aace-class4.ts` — AACE Class 4 全投资估算 + 风险概率分析类型（由 OpenAPI 生成类型转出）。 (~370 tok)
- `configAsset.ts` — CONFIG 资产类型定义（P45-2-3 / Task 21）。 (~888 tok)
- `cool_tower.ts` — COOL_TOWER 模块类型（P6-2 frontend / Task 27）。 (~2107 tok)
- `cv.ts` — PCS 调节阀 Cv 计算模块类型（SPEC §3.2.1）。 (~414 tok)
- `flare.ts` — FLARE_SYS 模块类型（P6-2 frontend / Task 27）。 (~2984 tok)
- `flash.ts` — FLASH 模块类型（P45-3-4 / Task 31）。 (~434 tok)
- `heat.ts` — HEAT 模块类型（P5-4 frontend / Task 1）。 (~1432 tok)
- `pipe.ts` — PIPE 模块类型（P45-3-5 / Task 32）。 (~1208 tok)
- `pipeClass.ts` — PIPE_CLASS 模块类型（P45-3-2 / Task 29）。 (~444 tok)
- `psv.ts` — PSV 模块类型（P5-3 frontend / Task 1）。 (~5152 tok)
- `psvCalc.ts` — PSV 批 A 前端类型 —— 全部取自生成的 OpenAPI schema（`src/types/api.d.ts`）， (~720 tok)
- `psychro.ts` — PSYCHRO 模块类型（P6-2 frontend / Task 27）。 (~2021 tok)
- `pump.ts` — PUMP 模块类型（P45-3-7 / Task 34，按详细计算表补充输入项）。 (~1882 tok)
- `stream.ts` — Stream 类型定义（P45-3-1 / Task 28）。 (~1025 tok)
- `strictColumns.ts` — `dataIndex` 的编译期闸（2026-10-19，TODO-041）。 (~1699 tok)

## pcs-frontend/src/utils/

- `computeApi.ts` — 计算页共用：从 axios 错误里取后端业务错误码/消息。 (~233 tok)
- `fittings.ts` — 管件默认 K 值（与后端 data/fittings_k_default.json 对齐；Crane TP-410）。 (~659 tok)
- `pipeSizes.ts` — 管道公称直径 / 标准壁厚 / 内径推导。 (~2211 tok)
- `pipeSizing.ts` — 管道选管径计算（纯函数，前端即时反馈）。 (~2018 tok)
- `units.ts` — 单位制换算（P10-K · W-5 / W-19 · SPEC §7.5 单位制切换）。 (~1175 tok)

## pcs-frontend/tests/

- `routing_petroleum.test.tsx` — APP_TSX (~358 tok)
- `setup.ts` — 全量 suite 并发跑时默认 1s 的 waitFor/findBy 等待线在 CPU 争抢下偶发超时 (~1054 tok)

## pcs-frontend/tests/api/

- `admin_api.test.ts` — ADMIN 客户端的**方法与路径**（P9B-2 · T3 · SPEC §7.20 / P9A-ADM-001/002）。 (~782 tok)
- `audit_api.test.ts` — Audit API 客户端测试 (F-P2-009 Sprint 3 / Issue 7). (~512 tok)
- `change_notices_api.test.ts` — 变更单闭环 API 客户端的**请求契约**（TODO-083 · P9A-DLV-011 T4 的前端）。 (~1146 tok)
- `coolTower.test.ts` — COOL_TOWER API 客户端测试（批 R · TODO-270 · 批 S2k「存为结果」）。 (~1284 tok)
- `deliverables_api.test.ts` — 交付物读面客户端的**端点形状**（P9B-2 · T3）。 (~1991 tok)
- `edit_lock_api.test.ts` — 编辑锁 / 编辑冲突的**请求契约**（P9B-1 Task F0）。 (~1274 tok)
- `equipList.publish.test.ts` — `equipListApi.publish` 的**端点形状**（完全清理批 3 · `TODO-312`）。 (~2005 tok)
- `errors.test.ts` — api/errors —— 共享错误格式化器（评审 #7：errorText 统一到 api 层后需直测）。 (~291 tok)
- `flash.test.ts` — `flashApi` 端点形状与结果映射测试。 (~2600 tok)
- `heat_api.test.ts` — HEAT API 客户端测试（P5-4 frontend / Task 2）。 (~1592 tok)
- `notifications.test.ts` — 通知 `kind` 的**呈现映射**（ADR-0055 · `TODO-305` · 裁决实施批 J · T3）。 (~393 tok)
- `petroleum_api.test.ts` — Declares actual (~762 tok)
- `project_templates_api.test.ts` — 项目模板治理客户端的**方法与路径**（裁决实施批 F · TODO-314）。 (~979 tok)
- `record_actions_api.test.ts` — 记录级写面客户端的**请求契约**（P9B-2 · T3 · SPEC §6.3 / §7.19.1）。 (~1631 tok)
- `records_api.test.ts` — 记录域 API 客户端的**请求契约**（P9B-1 Task T1）。 (~1821 tok)
- `session_over_codes.test.ts` — 401「会话结束码」白名单（P9B-4 评审 #1）。 (~1244 tok)
- `signature_matrices_api.test.ts` — 签署矩阵管理 API 客户端的**请求契约**（TODO-079 · P9A-DLV-011 T3 的前端）。 (~1650 tok)
- `stream_api_contract.test.ts` — `streamApi` 的**手写轻量子集**收口（TODO-109）。 (~1691 tok)
- `stream_api.test.ts` — streamApi 真跑测试（P5 frontend 全栈收口 / OPEN-6 · TODO-109 收口后）。 (~848 tok)
- `stream_batch_api.test.ts` — `streamApi.batchSubmitForReview` 的**形状守卫**必须**带上信封**（TODO-298 · M-2）。 (~672 tok)

## pcs-frontend/tests/components/

- `require_auth.test.tsx` — `RequireAuth` —— 登录闸 + dev 的 **mock 会话恢复**（2026-12-06）。 (~869 tok)
- `RequireRole.test.tsx` — `RequireRole` —— 治理页的角色闸（裁决实施批 I · T4）。 (~960 tok)

## pcs-frontend/tests/components/common/

- `CommentPanel.test.tsx` — 批注面板（P9B-2 · T5 · SPEC §7.19.1）。 (~1075 tok)
- `EditConflictModal.test.tsx` — 409 冲突弹窗的守卫（P9B-1 Task T2 · SPEC §6.21 P9A-LCK-005）。 (~2012 tok)
- `EditLockIndicator.test.tsx` — EditLockIndicator 的守卫（P9B-1 Task T2 · SPEC §6.21 P9A-LCK-003）。 (~607 tok)
- `NotificationCenter.test.tsx` — NotificationCenter 测试（P45-1-13 建 · P9A Z 收口按契约重绑）。 (~2283 tok)
- `ProjectSelector.test.tsx` — `ProjectSelector` 测试（P10-H · T1 · TODO-194 · SPEC §3.2 TopBar「项目切换」）。 (~1322 tok)
- `RealtimeStatusBanner.test.tsx` — RealtimeStatusBanner 的守卫（P9B-1 Task T5 · SPEC §6.23）。 (~499 tok)
- `RecordActions.test.tsx` — RecordActions —— 记录操作按钮组（P9B-2 · T4 · SPEC §6.3）。 (~4828 tok)
- `RecordTimeline.test.tsx` — 记录状态时间线（P9B-2 · T5 · SPEC §7.19.1）。 (~811 tok)
- `StateBadge.test.tsx` — StateBadge 测试（P45-1-1 / Task 6）。 (~3158 tok)
- `TodoPanel.test.tsx` — TodoPanel 的守卫（P9B-1 Task T5 · SPEC §6.22）。 (~575 tok)
- `WorkflowProgressPanel.test.tsx` — WorkflowProgressPanel 的守卫（P9B-1 Task T5 · SPEC §6.24）。 (~2850 tok)
- `workspaceSelector.test.tsx` — **工作区选择器**测试（批 A3 · T1-b · TODO-167 · SPEC §3.2 TopBar）。 (~1787 tok)

## pcs-frontend/tests/constants/

- `configStateMachine.test.ts` — 治理面**跨语言契约** —— 前端快照 ↔ 后端真身（裁决实施批 G · `TODO-326`）。 (~2047 tok)

## pcs-frontend/tests/hooks/

- `useComputeStreams.test.tsx` — list (~1138 tok)
- `useEditBaseline.test.ts` — 三档基线判定的守卫（P9B-1 Task T2）。 (~1294 tok)
- `useEditLock.test.tsx` — 编辑锁 hook 的守卫（P9B-1 Task T2 · SPEC §6.21 P9A-LCK-001~005）。 (~1877 tok)
- `useProjectScope.test.tsx` — `useProjectScope` 测试（P10-H · T1 · TODO-194）。 (~2245 tok)

## pcs-frontend/tests/layouts/

- `MainLayout.test.tsx` — MainLayout 的通知接线测试（TODO-065 · P9A Z 收口实测发现）。 (~3988 tok)

## pcs-frontend/tests/lib/

- `csv.test.ts` — CSV 导出工具的**转义**规则（P9B-2 · T7 · RFC 4180）。 (~464 tok)
- `pipeClassSch.test.ts` — `summarizeSchSeries` —— 把 `sch_series_json`（DN → Sch 映射）压成 (~1021 tok)
- `project_id_constants.test.ts` — 「占位项目 id」常量的**收口**（TODO-167）。 (~1088 tok)

## pcs-frontend/tests/mocks/

- `adminAcl.test.ts` — mock 通道的**多角色 ACL** 真跑测试（裁决实施批 I · T3 · TODO-325 续）。 (~1540 tok)
- `batch-submit-404.test.ts` — mock 的 **batch-submit 404 分支**必须有机器校验（评审 MINOR · M-6）。 (~1451 tok)
- `bedd_revision_flow.test.ts` — BEDD 版本 MSW handlers 状态流转测试。 (~1107 tok)
- `bedd_ui_schema_drift.test.ts` — **前端 mock 的 BEDD uiSchema ↔ 后端字段表**的漂移守卫（P10-H · T2 · TODO-195）。 (~1501 tok)
- `change_notice_cancel.test.ts` — MSW 变更单 mock 的**作废报错口径**（批 F · 用户裁决「统一成 409」）。 (~998 tok)
- `configAssetTransitions.test.ts` — MSW mock —— 配置资产**流转四端点**（裁决实施批 F · TODO-312）。 (~1650 tok)
- `configSeedSemantics.test.ts` — mock 种子的**类别 / 子类语义**（裁决实施批 G · `TODO-323`）。 (~679 tok)
- `contract_debt_193.test.ts` — **14 条 mock ↔ 契约欠账已还**（TODO-193 · P10-H · T3）。 (~2881 tok)
- `contract_uuid_fields_s2l.test.ts` — 契约声明 `format: uuid` 的字段 —— **批末审计补漏**（批 S2l · TODO-276）。 (~1183 tok)
- `coolTowerStore.test.ts` — mock 的**内存 store**（批 S2l · TODO-277）。 (~1098 tok)
- `handlers.test.ts` — MSW seed + handler shape 验证 — 防 MSW ↔ OpenAPI drift (P45-0-5) (~12185 tok)
- `import_handlers.test.ts` — SIM 导入 MSW handlers 真跑测试（TODO-243）。 (~909 tok)
- `mockRoleGuard.test.ts` — MSW mock —— **角色判定**（`TODO-325` · 裁决实施批 H · Task 3）。 (~777 tok)
- `projectTemplateTransitions.test.ts` — MSW mock —— 项目模板**治理**面的状态流转（裁决实施批 F · TODO-314）。 (~1341 tok)
- `reportBuilderStatusFilter.test.ts` — MSW 的 `/report-builder/definitions` 必须**遵守 `status` 查询参数**。 (~782 tok)
- `resultPosts.test.ts` — 6 类结果记录的 mock POST（TODO-278）。 (~2376 tok)
- `signFlow.test.ts` — mock 保真度（P9B-2 · 延后的 minor · Batch D）。 (~1878 tok)
- `systemSettings.test.tsx` — 系统参数 MSW handlers 真跑测试（P9B-3 · T5 · 评审 I-2）。 (~816 tok)

## pcs-frontend/tests/pages/

- `DashboardPage.test.tsx` — 仪表盘的**守卫条件**（评审 #24 · P10-F · F2-T2）。 (~1140 tok)
- `equipListPublish.test.tsx` — EquipListPublishPage 测试（批 3 · `TODO-312` · ADR-0025 · 裁决 B3-1）。 (~2867 tok)
- `NotFoundPage.test.tsx` — 未知路由 404 页（TODO-352）。 (~513 tok)
- `pipeNetTopology.test.tsx` — PIPE_NET 完整版纯函数测试（TODO-040）： (~1176 tok)
- `projectScopeRatchet.test.tsx` — **项目 / 工作区作用域**的棘轮（批 A3 · T1-d · TODO-167）。 (~2079 tok)
- `routeWrappers.fetch.test.tsx` — `useFetch` 的失败态 + **401 与 axios 通道共用一份真相源**（P10-F · 评审 #9）。 (~3576 tok)
- `routeWrappers.projectScope.test.tsx` — 「项目作用域」路由层测试（P10-C · T2 · TODO-159）。 (~2276 tok)
- `rowKey_contract.test.ts` — **棘轮**：antd `Table` 的 `rowKey` 必须是**契约里真实存在的字段**。 (~1406 tok)

## pcs-frontend/tests/pages/admin/

- `project_admin.test.tsx` — ADMIN 建项目页（P9B-2 · 延后的 minor · Batch F）。 (~1530 tok)
- `systemSettings.test.tsx` — 系统参数页（§7.20.1 · P9B-3 · T5）。 (~1441 tok)
- `user_admin.test.tsx` — ADMIN 用户管理页（P9B-2 · T7 · SPEC §7.20 / P9A-ADM-001/002）。 (~3029 tok)

## pcs-frontend/tests/pages/audit/

- `AuditLogPage.export.test.tsx` — 审计日志的**筛选 + CSV 导出**（P9B-2 · T7 · SPEC §7.20）。 (~2364 tok)
- `AuditLogPage.test.tsx` — AuditLogPage 组件测试 (F-P2-009 Sprint 3). (~598 tok)

## pcs-frontend/tests/pages/bedd/

- `BeddPage.test.tsx` — `BeddPage` 测试（P10-H · T2 · TODO-195 · SPEC §7.5）。 (~4118 tok)
- `UnitSystemSwitch.test.tsx` — `UnitSystemSwitch` 的**词表来源**测试（TODO-213 · P10-K 验收唯一未达成项）。 (~870 tok)
- `UtilityEditors.test.tsx` — BEDD 公用工程结构化编辑器测试（UtilityStreams / ElectricalSpecs）。 (~839 tok)

## pcs-frontend/tests/pages/common/

- `AllowableStressPage.test.tsx` — AllowableStressPage 测试（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~929 tok)
- `HeatingValuePage.test.tsx` — HeatingValuePage 测试（P6-5 前端补课 / 3 计算页之一）。 (~945 tok)
- `PropertySearchPage.test.tsx` — PropertySearchPage 测试（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~1150 tok)
- `ToxicityExplosivityPage.test.tsx` — ToxicityExplosivityPage 测试（P45-3-3 / Task 30 · **P10-C · T1 改：查询驱动**）。 (~1085 tok)

## pcs-frontend/tests/pages/config/

- `ApprovalPanelRoute.test.tsx` — ApprovalPanelRoute —— 审批面板接入真实配置资产端点。 (~1124 tok)
- `AssetListPage.flow.test.tsx` — 配置资产的**状态流转**动作（裁决实施批 F · Task 4）。 (~1631 tok)
- `AssetListPage.test.tsx` — AssetListPage 测试（P45-2-3 / Task 21）。 (~3158 tok)
- `CoefficientEditorRoute.test.tsx` — CoefficientEditorRoute —— 系数表编辑器接入配置资产端点。 (~1952 tok)
- `FormulaEditorRoute.test.tsx` — FormulaEditorRoute —— 公式编辑器接入配置资产端点。 (~1818 tok)
- `ProjectTemplatePage.test.tsx` — 项目模板**治理页**的守卫（裁决实施批 F · TODO-314）。 (~2587 tok)

## pcs-frontend/tests/pages/cool_tower/

- `MerkelPage.test.tsx` — MerkelPage 测试（批 R · TODO-270）。 (~4368 tok)
- `TowerCurvePage.test.tsx` — TowerCurvePage —— 计算 / 保存 / 提交校审 / 校验。 (~848 tok)

## pcs-frontend/tests/pages/cost_est/

- `AaceClass4Page.test.tsx` — AaceClass4Page — 全投资估算输入、计算、保存与已保存列表。 (~1729 tok)

## pcs-frontend/tests/pages/cv/

- `As2360Page.test.tsx` — As2360Page —— 两 Tab（Limit / Sizing）各自计算 / 保存 / 提交校审。 (~1408 tok)
- `CvComputePage.test.tsx` — CvComputePage 测试（P6-5 前端补课 / 3 计算页之三）。 (~3324 tok)

## pcs-frontend/tests/pages/deliverables/

- `deliverable_progress.test.tsx` — 交付物进度页的守卫（P9B-1 Task T6 · SPEC §6.24 · **P9B-2 改为聚合端点**）。 (~4850 tok)
- `deliverable_sign.test.tsx` — 交付物级签署**写面**（P9B-2 · T8 · SPEC §7.19）。 (~3295 tok)
- `signature_matrix_issuance_page.test.tsx` — **签发链**矩阵绑定的前端守卫（批 2 · Task 2b · 人裁 2026-12-18 §②③④）。 (~1776 tok)
- `signature_matrix_page.test.tsx` — 签署矩阵管理页的守卫（TODO-079 · P9A-DLV-011 T3 的前端）。 (~1308 tok)

## pcs-frontend/tests/pages/equip/

- `EquipmentListPage.test.tsx` — EquipmentListPage 测试（P10-C · T3 · TODO-157）。 (~4148 tok)

## pcs-frontend/tests/pages/flare/

- `FlareComputePage.test.tsx` — FlareComputePage — 计算不落库、保存与提交校审。 (~2195 tok)

## pcs-frontend/tests/pages/flash/

- `FlashComputePage.backend.test.tsx` — FlashComputePage — 接入真实 /flash/calculate（只算不落库）、 (~2586 tok)

## pcs-frontend/tests/pages/heat/

- `HeatCalcPanel.test.tsx` — HeatCalcPanel 测试：换热器工艺计算（含空冷器）表单与结果渲染。 (~1036 tok)
- `HeatComputePage.test.tsx` — HeatComputePage 测试（P5-4 frontend / Task 4）。 (~1614 tok)

## pcs-frontend/tests/pages/petroleum/

- `PetroleumComputePage.test.tsx` — estimateStreamMock (~1964 tok)

## pcs-frontend/tests/pages/pipe/

- `PipeComputePage.advanced.test.tsx` — PipeComputePage 步骤③高级模式：原「扩展计算 → 单相管线」并入主页面， (~2086 tok)
- `PipeComputePage.backend.test.tsx` — PipeComputePage — 后端计算只算不落库，保存/提交校审链路回归测试。 (~1276 tok)
- `PipeComputePage.pipeCode.test.tsx` — PipeComputePage — 管道编号自动生成 / 管径只读 / 材料与等级来自等级表。 (~3303 tok)
- `PipeComputePage.test.tsx` — PipeComputePage 测试（P45-3-5 / Task 32）。 (~4159 tok)
- `PipeExtraPanel.test.tsx` — PipeExtraPanel（批 B 扩展计算）—— 6 组 Tab 可达 / 计算 / 保存 / 提交校审 / (~2360 tok)
- `PipeLineListPage.test.tsx` — PipeLineListPage 测试（P45-3-5 / Task 32 · **P10-C · T2 改：列清单对齐 SPEC**）。 (~2142 tok)

## pcs-frontend/tests/pages/pipe_class/

- `codeFormat.test.ts` — codeFormat 工具测试：FMT-V01..V09 校验、示例预览、保存归一化。 (~1383 tok)
- `CompanyTemplateManagePage.test.tsx` — 公司级管号模板管理测试。 (~3871 tok)
- `PipeClassListPage.test.tsx` — PipeClassListPage 测试（P45-3-2 / Task 29；2026-10-19 按契约重写）。 (~1893 tok)
- `SymbolTablePage.test.tsx` — SymbolTablePage（管道编号及物流代码）测试。 (~4196 tok)
- `zz_probe_key.test.tsx` — 探针：PipeClassListPage 的 React key 警告到底来自哪儿？ (~202 tok)

## pcs-frontend/tests/pages/pipe_net/

- `PipeNetTopologyPage.test.tsx` — PipeNetTopologyPage 测试（P45-3-6 / Task 33）。 (~2353 tok)
- `SurgePressurePage.test.tsx` — SurgePressurePage —— 参考表 + 计算 / 保存 / 提交校审 / 409 撞号。 (~1349 tok)

## pcs-frontend/tests/pages/pms/

- `PmsPage.test.tsx` — `PmsPage` 测试（P10-H · T2 · TODO-195）。 (~3600 tok)

## pcs-frontend/tests/pages/psv/

- `Api2000EmergencyPage.test.tsx` — Api2000EmergencyPage — 手填润湿面积 / 几何块二选一、计算/保存/提交校审。 (~1327 tok)
- `Api2000NormalVentingPage.test.tsx` — Api2000NormalVentingPage — 两个 Tab：正常/热呼吸 与 润湿面积。 (~1361 tok)
- `As1210OverpressurePage.test.tsx` — As1210OverpressurePage — 容量口径三选一 + 显示两个原始值与所选值。 (~1095 tok)
- `BreathingValvePage.test.tsx` — BreathingValvePage — 计算 / 12" 回落能力不足 / 保存 / 提交校审 / 错误。 (~1648 tok)
- `PsvComputePage.test.tsx` — PsvComputePage 测试（P5-3-6 + 多工况 P5-3-7，对齐 V1.2 SPEC §7.11.5）。 (~9061 tok)

## pcs-frontend/tests/pages/psychro/

- `SaturationWaterContentPage.backend.test.tsx` — SaturationWaterContentPage — 计算只算不落库、保存与提交校审回归测试。 (~1843 tok)
- `SaturationWaterContentPage.test.tsx` — SaturationWaterContentPage 测试（P6-5 前端补课 / 3 计算页之二）。 (~1534 tok)

## pcs-frontend/tests/pages/pump/

- `PumpComputePage.backend.test.tsx` — PumpComputePage — 接入后端 /pump/calc-chain 回归测试。 (~1583 tok)
- `PumpComputePage.test.tsx` — PumpComputePage 测试（P45-3-7 / Task 34）。 (~2489 tok)

## pcs-frontend/tests/pages/report/

- `ReportDefinitionEditorPage.publishHint.test.tsx` — 「保存并发布」对**创建人自己**是死按钮（2026-11-19 人裁决 · TODO-191）。 (~1187 tok)
- `ReportDefinitionListPage.rejected.test.tsx` — 报表定义列表页 —— 「**被退回**」标记（P10-J · T2 · TODO-197b）。 (~802 tok)
- `ReportExecutePageDefinitionRace.test.tsx` — ReportExecutePage 的**定义拉取**竞态 —— 评审 #10。 (~1318 tok)
- `ReportExecutePageProjectScope.test.tsx` — ReportExecutePage 的**「执行时选项目」**行为（P10-J-T1 · 公司级模板）。 (~2228 tok)
- `ReportReviewQueuePage.test.tsx` — 「待我审核」队列页 —— P10-I · T1 · TODO-197。 (~1672 tok)
- `ReportStylePage.test.tsx` — 样式修订入口（评审 #12，用户裁决：**放** —— 后端端点已存在， (~1250 tok)

## pcs-frontend/tests/pages/restriction/

- `RestrictionPage.test.tsx` — RestrictionPage —— 三 Tab：限制装置计算 / 排污孔板 Sizing / HEM。 (~1851 tok)

## pcs-frontend/tests/pages/results/

- `change_notice_action.test.tsx` — 结果记录行上的**变更动作**（TODO-083 · P9A-DLV-011 T4 的前端）。 (~492 tok)
- `change_notice_cancel.test.tsx` — 变更单的「**作废**」入口（TODO-085 之后的前端接线项）。 (~1459 tok)
- `record_detail.test.tsx` — 记录详情抽屉（P9B-2 · T5 · SPEC §7.19.1）。 (~1146 tok)
- `result_page.test.tsx` — 通用结果页 + 编辑抽屉的守卫（P9B-1 Task T3 · SPEC §6.21）。 (~5747 tok)
- `resultModules.test.tsx` — 结果模块描述符的**守卫测试**（P9B-2 · T4 · TODO-067 #2）。 (~462 tok)

## pcs-frontend/tests/pages/sep_equip/

- `SepEquipComputePage.test.tsx` — SepEquipComputePage 测试（P5-2-4 / Task 12）。 (~1909 tok)
- `ThreePhaseSeparatorPage.test.tsx` — ThreePhaseSeparatorPage —— 计算 / 仪表间距表 / 保存 / 缺上下文。 (~964 tok)

## pcs-frontend/tests/pages/sim/

- `ImportWizardPage.alert.test.tsx` — ImportWizardPage 的**导入结果 Alert 类型**（TODO-300 #8）。 (~1333 tok)
- `ImportWizardPage.counts.test.tsx` — ImportWizardPage 的**导入结果三个计数**（`TODO-296`）。 (~1172 tok)
- `ImportWizardPage.import.test.tsx` — ImportWizardPage 的**导入链路**（TODO-243）。 (~3684 tok)
- `ImportWizardPage.test.tsx` — ImportWizardPage 测试（P45-3-1 / Task 28 下半）。 (~675 tok)
- `StreamDetailObsolete.test.tsx` — 物流详情页「弃用」按钮 ⇒ 作废流程（POST /streams/{id}/obsolete）。 (~1160 tok)
- `StreamDetailOptionalBlocks.test.tsx` — 物流详情页可选块路由接线： (~1505 tok)
- `StreamDetailPage.test.tsx` — StreamDetailPage 测试（P45-3-1 / Task 28 下半）。 (~1900 tok)
- `StreamDetailSubmit.test.tsx` — 物流详情页「返回」与「提交批准」路由接线 (~1268 tok)
- `streamDetailTabs.test.tsx` — 物流详情页 7 Tab 测试（SPEC §7.7.2 · P9B-3 · T8）。 (~1956 tok)
- `StreamListPage.test.tsx` — SIM 物流列表页测试（SPEC §7.7.1 · P9B-3 · T6）。 (~11044 tok)
- `streamManualWizard.test.tsx` — 物流手动创建向导测试（SPEC §7.7.3「手工」分支 · P9B-3 · T7）。 (~2214 tok)
- `useStreamBatchSubmit.test.ts` — 批次「提交校对」hook 的失败清单语义（P9B-4 · TODO-116）。 (~2399 tok)

## pcs-frontend/tests/pages/sim/tabs/

- `StreamLineageTab.test.tsx` — 「血缘」Tab 测试（P9B-4 T0-D · TODO-136）。 (~768 tok)
- `StreamReviewLogTab.test.tsx` — 「校核记录」Tab 测试（TODO-112 · P9B-4 紧急批次 T6）。 (~1276 tok)

## pcs-frontend/tests/pages/system/

- `StatusPage.test.tsx` — 系统状态页的守卫（P10-C · T1b · SPEC §10.4）。 (~682 tok)

## pcs-frontend/tests/pages/vessel/

- `VesselComputePage.test.tsx` — VesselComputePage 测试（P5-1-4 / Task 5）。 (~2569 tok)

## pcs-frontend/tests/pages/wizard/

- `ProjectWizardPage.test.tsx` — ProjectWizardPage —— **4 步向导**（P10-K · W-6 / W-15 · SPEC §7.5）。 (~2540 tok)

## pcs-frontend/tests/report/

- `definitionBody.test.ts` — 定义体 ⇄ 编辑态转换的单测。 (~3334 tok)
- `filterTreeNodeIdentity.test.ts` — 过滤条件行必须有**稳定身份**，不能拿数组下标当 React key（评审 #26）。 (~1034 tok)
- `missingSourceNotFabricated.test.ts` — 缺 `source` 的条件**不得被伪造**成 `EQUIP_LIST` —— 评审 #30。 (~767 tok)

## pcs-frontend/tests/store/

- `mock_session.test.ts` — dev-only mock 会话标记（2026-12-06）。 (~629 tok)

## pcs-frontend/tests/styles/

- `theme.test.ts` — AntD 主题色值回归守护。 (~915 tok)

## pcs-frontend/tests/types/

- `configAsset.test.ts` — CONFIG 资产的**两张词表**必须与契约**逐字一致**（bug-190 · 2026-12-02）。 (~879 tok)
- `handwritten_types_verdict.test.ts` — 同名手写类型的**三档判据**与**棘轮**（TODO-064 · 清理计划 §1.5 · D7-A）。 (~876 tok)
- `no_handwritten_result_types.test.ts` — 防漂移：`src/types/` 的手写类型 vs 生成的契约（P9B-1 Task F0）。 (~1470 tok)
- `strictColumns.test.ts` — `dataIndex` 闸的自检（2026-10-19，TODO-041）。 (~851 tok)

## pcs-frontend/tests/utils/

- `pipeSizes.test.ts` — Declares list (~720 tok)
- `pipeSizing.test.ts` — Declares PipeFlowConditions (~1150 tok)
- `units.test.ts` — 单位制换算（`src/utils/units.ts`）—— P10-K · W-5 / W-19。 (~948 tok)

## scripts/

- `check_base_image_pin.py` — 基础镜像的**digest 钉法**必须**逐处一致**（TODO-221）。 (~2644 tok)
- `check_claude_md_gate_paths.py` — `CLAUDE.md` 里提到的**每个脚本路径**都必须真实存在（TODO-285）。 (~1586 tok)
- `check_claude_md_gate_semantics.py` — `CLAUDE.md` 闸门清单里每条脚本的**判据形态**必须与脚本源码一致（bug-2363 · v2）。 (~3961 tok)
- `check_docs_complete.sh` — 文档交付物完整性闸门（P10-E · E8 · SPEC §3.2.5 / §3.2.6） (~1923 tok)
- `check_route_doc_coverage.py` — 前端路由 → 用户手册落点 的**覆盖闸**（P10-E · D-E4 · `TODOS.md` TODO-215）。 (~2608 tok)
- `check_sast.py` — class: key, find_bandit, run_bandit, normalize_path + 4 more (~2616 tok)
- `check_todo_ledger.py` — ParseProblem: parse_ledger, check (~3035 tok)
- `check_vocab_consistency.py` — ` 的 `default` / `server_default` **裸串词表**逐条登记 | 新增一个裸串而**没登记** ⇒ 词表静默膨胀 | (~3480 tok)
- `sast_exemptions.json` (~232 tok)
- `scan_image_vulns.py` — python_packages, debian_packages, debian_release, osv_query (~4255 tok)
- `slim_todos.py` — TODOS.md 瘦身 —— 把**已关闭**的条目搬进归档文件，正文只留**还开着**的。 (~4601 tok)

## spec/

- `工艺专用综合计算软件需求规格说明书 Web版 P8.md` (~6023 tok)
- `P10 AI预留与测试部署开发规格说明书.md` — app/api/v1/ai/__init__.py (~5187 tok)
- `PCS-DICT-009.md` — Declares enum (~3798 tok)
- `PCS-DICT-ALL-003 V3.6.md` — Declares seed (~3318 tok)
- `PCS-REQ-2026-002-SPEC-P9 P9 工作流与权限开发规格说明书（修订版）.md` — 变更	原因 (~12092 tok)
- `PCS-SPEC-P10 V1.3.1 P10 AI预留与测试部署开发规格说明书.md` (~12130 tok)
- `PCS-SPEC-P3-SIM SIM 模块 输入.md` — Declares VAPOR (~14371 tok)
- `SUP-P5-PSV-001 PSV 多标准.md` (~14093 tok)
- `SUP-P5-PSV-002 PSV 安全阀选型.md` — V1.15：资料 3.1–3.8 选型属性 (~10153 tok)
