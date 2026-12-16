# Cerebrum Archive —— 已归档条目

> 这是 `.wolf/cerebrum.md` 的**归档**：装**已闭环批次的决策叙事**与**已被
> `docs/solutions/` 覆盖的旧条目**。
>
> ⚠️ **不要往这里回填规则** —— 归档里的东西**不参与**「写代码前查 DNR」的热路径。
> 要恢复某条 ⇒ 搬回 `cerebrum.md` 并**挂到对应主题下**（同时更新它的索引表）。
>
> **归档来源**：`cerebrum.md` 2026-11-12 瘦身（34 100 → 约 21 000 token；
> 另把 API 520 canonical forms 速查搬到 `pcs-backend/docs/psv/`）。
> **更早的全文**：`git log -p .wolf/cerebrum.md`。

## 已归档条目（按批次）

  - 4 Float 字段（rvp/tvp/watson_k/flash_point）+ 1 JSONB 容器（distillation_curves）
  - 8 种曲线枚举：D86/TBP/EFV/D86_CRACKING/D1160/D2887/D5236/D7169
  - 蒸馏曲线 schema 验证器（curve_type 严格枚举 + points 严格递增 + temp_c 单调 + 减压类型 pressure 必填）
  - property_conflict_resolver 同步 liquid_surface_tension（SIM-33 重命名）
  - ruff 净减 4（445 vs baseline 449）

- SIM-36（commit a28d40c）：PRO/II reaction kinetics 提取（spec §3.3.3）
  - Reaction dataclass 扩展 9 字段：horx_heat/ref_component/ref_temp/ref_phase/kinetics/korder
  - 双格式兼容：sample5 单行（HORX=... CONV MODEL）+ dmc 多行（STOICHIOMETRY + HORX HEAT/REFCOMP/REFTEMP/REFPHASE + KINETICS PEXP(...)/ACTIVATION/TEXPONENT + KORDER）
  - 引用语句排除：CALCULATOR/SET 内 REACTION ID=X,COPTION=... 不解析为定义
  - 括号保护：_split_top_level_commas 保护 PEXP(MIN,G,LIT) 类括号内逗号
  - 测试 17 项：单行/多行/混合格式 + HORX 缺失/兜底 + KINETICS 科学计数法 + dmc.inp 真实 fixture
  - ruff 净减 4（445 vs 上次批 4 入口 449）；全量回归 1044 passed

- SIM-37（commit 72feed8）：项目级符号/格式模板审批收口
  - 用户裁决（cerebrum 政策）：项目级三域（PipeClass/StreamSymbol/PipeCodeConfig）
    审批**不挂 ConfigAsset**（避免爆炸）+ 仅 PipeClass 项目级保留 ConfigApproval.project_class_id
    （V1.4 §五、#1 历史决议）；其他两类只审计不写 ConfigApproval
  - ProjectStreamSymbolStateMachine 新增（5 态表 + 5 transition 函数 +
    _project_transition 公共实现），与 ProjectPipeClassStateMachine 同模式
  - PipeCodeTemplateService._project_transition 补 audit.write
    （CONFIG_ASSET_SUBMITTED/APPROVED/REJECTED/PUBLISHED/OBSOLETED 5 动作）
  - 测试 14 项：5 态机契约 + 5 transition 路径 + 非法 transition/OBSOLETE 终态
    + project_id 不存在 + 三服务 5 态机对齐
  - ruff 0 错（全量持平 445）；全量回归 1058 passed（+14）

- SIM-38（一键变更单 RECORD_CHANGE 闭环）：ChangeNoticeService + 7 值 change_type + 2 值 triggered_by
  - ChangeType 7 值：DATA_CORRECTION/PROCESS_CHANGE/UPSTREAM_CHANGE/CLIENT_COMMENT/RECORD_CANCELLATION/CHANGE_REVERSAL/OTHER（spec V1.0 §4 字面一致）
  - TriggeredBy 2 值：MANUAL/UPSTREAM_CHANGE
  - AuditAction 新增 3 值：CHANGE_NOTICE_CREATED/APPROVED/CANCELLED
  - create_change_notice：deliverable（deliverable_type=CHANGE_NOTICE + version_purpose=ISSUED_FOR_CHANGE + sign_status=PENDING）+ change_notice_details 1:1 扩展双写；仅 CHANGED 状态记录可发起（其他状态 422）
  - approve_change_notice：PENDING → APPROVED + audit；二次审批 409
  - _apply_record_resolution：CHANGED → CHECKED + change_resolved_by 写入（内部契约，approve 时联动）
  - 测试 20 项：7 值枚举 + 7 种 change_type 入库 + 双表写入 + CHANGED 校验 5 态 + 记录不存在 404 + apply resolve + 二次审批 409 + audit 落库
  - 测试 fake 类模式：`_FakeDeliverable(Deliverable)` / `_FakeChangeNoticeDetail(ChangeNoticeDetail)` 子类继承（兼容 SQLAlchemy select()），通过 `_FakeSession.register_class_map` 做 fake ↔ ORM 真类双向查找
  - ruff 净减 5（18 vs baseline 23）；全量回归 1077 passed（+19, 1 flake=export_service perf budget 偶发，与本 commit 无关）

- SIM-39（记录弃用 RECORD_CANCELLATION 闭环）：RecordCancellationService + BoundObsoleteError
  - 弃用路径分支（spec V1.0 §3.4 / ADR-0009）：
    - 未绑定（locked_by_deliverable=False）：直接 OBSOLETE，obsoleted_via=DIRECT
    - 已绑定（locked_by_deliverable=True）：拒绝直接 OBSOLETE（BoundObsoleteError → 409
      RECORD_BOUND_USE_CHANGE_NOTICE），需走 change_type=RECORD_CANCELLATION 变更单
  - bound_obsolete_via_deliverable：变更单 APPROVED 阶段调用，联动 OBSOLETE +
    写 obsoleted_via_deliverable_id 追溯凭证
  - 位号终身唯一契约（ADR-0009）：OBSOLETE 不清空 tag_number，依赖 (project_id, tag_number)
    UNIQUE 约束覆盖含 OBSOLETE 全部记录（DB 层）；服务层契约：tag_number 保留
  - 测试 11 项：未绑定直接 OBSOLETE + 5 态起点均允许 + 已绑定拒绝 + BoundObsoleteError
    code+status + 变更单联动 OBSOLETE + 未绑定拒绝走变更单路径 + 记录不存在 404 +
    已 OBSOLETE 再次弃用 409 + tag_number 保留 + 2 种路径 audit 落库
  - ruff 全量持平 18；全量回归 1084 passed（+11-3 export_service 跳过 flake）

- SIM-40（反向签署 REVERSAL_APPROVAL 闭环）：ReversalApprovalService 三事件封装
  - 状态机事件（已在 state_machine.py 锁定）：CHANGED → REVERSAL_PENDING（REQUEST_REVERSAL）→
    CHECKED（APPROVE_REVERSAL）/ CHANGED（REJECT_REVERSAL）
  - request_reversal：仅 CHANGED 发起 + reason 必填（422）+ locked_by_deliverable=True 拒绝
    （409 REVERSAL_LOCKED_USE_CHANGE_REVERSAL，提示走 CHANGE_REVERSAL 新变更单）
  - approve_reversal：恢复 record_change_snapshots 最新 ACTIVE 快照 + 标记 CONSUMED；
    无快照时仍 resolve（不阻断）
  - reject_reversal：reason 必填 + reversal_rejected_* 字段写入
  - 测试 12 项：request 5 态拒绝 + locked 拒绝 + reason 必填 + 记录不存在 + approve 快照恢复
    + 无快照仍 resolve + approve 4 态拒绝 + reject 字段写入 + reject reason 必填 + reject
    4 态拒绝 + 完整周期 2 条 audit 落库（REQUESTED + APPROVED）
  - ruff 全量持平 18；全量回归 1096 passed（+12）

- SIM-37a（PRO/II 8.x 炼油版 PoC 关键字识别）：RefinerySectionDetector
  - 8 类枚举：ASSAY/D86/TBP/LIGHTEND/REFSTREAM/TRAY_SIZING/REFINERY_PROCESSOR/
    TBP_ASTM_CURVES（PoC 仅关键字识别，深度解析留待 SIM-37b 4d）
  - RefineryReport dataclass：sections（set）/counts（多页 TRAY SIZING 计数）/
    line_numbers（首现 1-based）/source_file + has_refinery + to_dict JSON 序列化
  - 关键字识别策略：大小写不敏感 + 单词边界匹配（避免 AD860 误吃 D86）+
    多词关键字优先（STREAM TBP/ASTM CURVES 先于 TBP；TRAY SIZING 先于单 TRAY；
    REFINERY PROCESSOR 先于 REFINERY）
  - 1 真 fixture：sample/200FlexiCoking1.out 验证 FCC 报告 6 类关键字全识别
    （ASSAY/D86/TBP/TRAY_SIZING/REFINERY_PROCESSOR/TBP_ASTM_CURVES，TRAY_SIZING ≥5 次）
  - 测试 22 项：8 类枚举契约 + 8 类 parametrize 关键字识别 + 去重 + 大小写
    + 空报告 + counts + line_numbers + 3 真 fixture + 2 dataclass 字段契约
  - ruff 0 错（全量持平 445）；全量回归 1123 passed（+27）

- SIM-37b/1（PRO/II 炼油版全量 3 commit 拆分第 1 批）：ASSAY + D86 parser
  - 用户裁决拆 3 commit（每组 2 parser）：① ASSAY+D86 ② TBP+LIGHTEND
    ③ REFSTREAM+TRAY_SIZING
  - AssayDeclaration：CUTPOINTS TBPCUTS= 独立行挂靠前一 ASSAY 声明（pending
    模式）；TBPCUTS 末尾 DEFAULT 关键字 → cut_points_default=True
  - D86 regex 陷阱：DATA 段内含多逗号（temp/vol 对分隔），必须用非贪婪
    \`.+?\` 匹配到行尾可选 TEMP，\`[^,]+\` 首逗号截断全挂（RED 阶段实测）
  - D86Curve points 解析：首 token 跳过（起始 vol% 恒 0）+ temp/vol 对 +
    末尾孤立 temp → (temp, 100.0) 末点
  - fixture：1NAPHTHA 13 点 + 1LCO 2 条 D86 + ASSAY API94/IMPROVED/TAILS
  - 测试 18 项；ruff 持平 445；全量 1141 passed（+18）

- SIM-37b/2（TBP + LIGHTEND parser，commit 6b04bb8）
  - TBP 与 D86 同构：复用 parse_distillation_points（从 assay_d86 提取
    公共 helper + __all__ 导出）；DATA 首 token 起始 vol% 可非 0
    （huafeng FO1 DATA=5,322/...）
  - LightendComposition：COMPOSITION(WT|M)= 组件对（/ 分隔 comp_id,value）
    + 可选 PERCENT(WT)= + NORMALIZE 关键字
  - **续行 joiner 三行 bug（bug-069）**：_join_continued_lines_simple 的
    if buf: 中间续行分支未剥行尾 &；两行续行（首行 else 分支剥 &）不触发，
    三行续行 LIGHTEND 首次暴露（丢末对组件 + PERCENT 漏捕）——
    多行续行场景必须显式测试
  - fixture：FCC 1SLURRYR TBP 8 点 + huafeng LIGHTEND 1C 8 组件/17.51/NORMALIZE
  - 测试 18 项；ruff 持平 445；全量 1159 passed（+18）

- SIM-37b/3（REFSTREAM + TRAY SIZING parser，commit 5fcdf6b，SIM-37b 闭环）
  - RefStreamDeclaration：PROPERTY 行内 REFSTREAM= + 可选 TEMPERATURE=/
    RATE(M|WT)= 覆盖；无 REFSTREAM 的 PROPERTY 行不产出
  - UnitTraySizing 状态机：UNIT 头归属 + MECHANICAL/RESULTS 表标记 +
    段标题守卫精确枚举；MECHANICAL 行尾 5 列布局 [passes, spacing,
    factor, type, min_dia] 锚定（tray_numbers 取中间 tokens 重组）
  - **段标题守卫陷阱（bug-070，SIM-38b 必再遇）**：宽守卫 r'^TRAY\s'
    会误杀 RESULTS 表自身列头行（TRAY VAPOR LIQUID...）→ mode 清空
    数据全丢；守卫必须精确枚举段标题动词（SIZING DOWNCOMER/RATING/
    SELECTION/COMPOSITIONS/LOADING）
  - FCC fixture：10 块 = 5 塔 × 主/备单位系两遍；T204B 9 层塔板
  - SIM-37b 三批合计：6 parser 54 测试，4d 估时实际半天
  - 测试 18 项；ruff 持平 445；全量 1177 passed（+18）

- SIM-38a（塔盘数据 PoC，commit 174a82d）：TRAY COMPOSITIONS 单 Section
  - 块结构：TRAY 头行开块（1 塔板 2 列/2 塔板 4 列）+ 组件行 + RATE 行收尾
  - **块边界契约**：空行仅结束组件行区，RATE 行仍属本块（RED 实测：
    空行当块结束 → RATE 行丢）；RATE 行处理完才置 current=None
  - 列对齐：dashes 段起点 = 值列起点；_detect_column_starts 硬编码 8 列
    不可复用，PoC 内联扫描（SIM-38b 可提取公共）
  - X/Y 按奇偶列分液/汽（values[0::2] 液 values[1::2] 汽）
  - fixture 跨版本：dmc 5.01 T102 14 组件 + proii .out 4.17 T1 2 组件
  - 测试 9 项；ruff 持平 445；全量 1186 passed（+9）

- SIM-38b（塔盘数据全量 3 commit，0723577/e8b8e43/a533765，闭环）
  - /1 LOADING：双子表（VAPOR TO/FROM TRAY + LIQUID FROM/TO TRAY）各 12 列；
    REBOILER（无 vapor）/CONDENSER（无 liquid）8 token 行按关键字识别
  - /2 RATING：双版本 9 列（4.17 RESULTS）/10 列（8.x AT SELECTED DESIGN
    TRAY，FF 后多 NP）；单位不同不区分仅取数值
  - /3 COMPOSITIONS 全量：UnitTrayCompositions（UNIT 归属+MOLAR/WEIGHT
    basis）；翻页 (CONT) UNIT 头不切断 section；真实文件 marker 翻页不重复
    （合成测试先写重复 marker 是错的——对齐真实格式后绿）
  - **fixture 事实**：proii .out 是多 problem 拼接 + T1 报告重复 ×2
    （LOADING 2 次、COMPOSITIONS 4 section）；T2/T3 在 INDEX 有条目但
    输出无 section —— 测试预期必须按实际输出对齐
  - 测试 22 项（8+7+7）；ruff 持平 445；全量 1208 passed（+22 累计）
  - 2.5d 估时实际半天

- SIM-39（TODO 收口，commit 6a7b075）：TODO-037/040/044 三项闭环
  - TODO-037（提前 P4）：UnreliableStreamGuard.check → 422
    STREAM_UNRELIABLE_BLOCKED + 流名 sorted；P4 /calculate 入口调用
  - TODO-044：audit detail 增 snapshot_id/snapshot_action（additive 五键
    保留）；SNAPSHOT_TRIGGERS 实为 {INITIATE_CHANGE, RESOLVE_STALE_CHANGED}
    —— 快照在**发起**变更时创建（BEFORE_CHANGE），非 APPLY_CHANGE
  - **bug-071**：快照在 flush 后 add，python-side PK default 不补值，
    audit 读 snapshot_id 得 str(None)；构造时显式 snapshot_id=uuid.uuid4()
  - TODO-040：round-trip 限**可逆段**（head ↔ 不可逆锚点
    p3sim_stream_sign_status_extend，enum ADD VALUE 不可 DROP VALUE）；
    守卫仅 pcs_test URL（默认 URL 是 pcs 开发库——防误降）
  - 测试 13 项；ruff 持平 445；全量 1220 passed + 1 skipped（守卫生效）

- SIM-40（P3.x 收口报告 V1.0，commit 93e4ca4）：**P3.x sprint 闭环**
  - 报告：docs/PCS-P3.2-SIM-P3X-CLOSE-REPORT.md（27 task→commit 映射 +
    验收对照 + TODO 终态 + P4 衔接 5 项）
  - 终态指标：1219 passed + 1 flake(TODO-041) + 1 skip；覆盖率 88%；
    ruff 445 基线制；55 commits
  - TODO 终态：5 闭环（035/037/040/043/044）+ 3 P4 裁决保留（034/041/042）
  - **编号冲突记录**：commit 前缀 p3x-38/39/40 是 V1.0 变更管理系列；
    V1.1 的 38a/38b/39/40 是炼油塔盘/TODO/报告系列——两系列全闭环
  - P4 首批建议：ruff 归零专项 + calculate 入口接 UnreliableStreamGuard

- TODO-045 ruff 归零专项（commit 572cef3，2026-09-13）：**445 → 0，基线制终结**
  - 33 auto-fix + stream_service 常量移位（E402 根因：常量插 import 块中间）
  - + 10 处 E501 手工折行 + 3 处 per-file 豁免（冻结迁移×2 + 一次性脚本）
  - **此后 lint 0 errors 恢复为 commit 前提**（plan §6 原验收）
  - 交接文档入项目目录：.wolf/HANDOFF-2026-09-13.md（用户裁决，不再写 /tmp）
  - 早年遗留 4 个未提交 import 排序文件一并收编（formula_engine 等）

### HIGH 非 P0 18 项收口（2026-09-18）

- **6 假阳性 + 12 真实修复**（18 项分布 P1×3 / P2×3 / P5-123×5 / P5-3 fe×3 / P5-4d fe×4）
- **Workspace context 异常三态分离**（H-P1-2）：
  - 404 `WorkspaceNotFoundError`（workspace 不存在）
  - 403 `WorkspaceTypeNotAllowedError`（FORMAL 守卫拦截）
  - 422 `WorkspaceContextMissingError`（请求缺 workspace_id 头/字段）
  - 三态对应 PcsError.code 区分，HTTP 状态码 + error code 双重反馈
  - 测试 fixture：`workspace_id` UUID + 异步 `workspace`（创建 FORMAL Workspace 记录）
- **REACTION_RUNAWAY / fire_case 体积流量 phase-aware 必填**（bug-095/096）：
  - REACTION_RUNAWAY：API 521 §5.15.2.4 `W_mass = Q_reactor / h_fg` → `V_dot = W_mass / ρ_L`
  - fire_case §5.15.2.2.1：GAS/VAPOR → 1.2 kg/m³ 标况空气密度；LIQUID → ρ_L（典型 600-1000）
  - persist 层硬编码 `relief_volume_flow_m3s = 0.0` 或固定 1.2 都会让 outlet stream 体积流量失真，
    下游管网/阀后管线/背压核算全部失真 → 工艺工程师后果严重
- **PsvResult valve_type CHECK 4 值扩展**：从 2（SPRING_LOADED/BALANCED_BELLOWS）
  扩到 4（PILOT_OPERATED/RUPTURE_DISC 也入库 — DB 层兜底拦截 + 服务层 G7/G8 拦截双层）
- **P_set_pa 优先级**：persist 层不要从 sizing_params 重新提取覆盖调用方传入值，
  sizing_params.get("P_set_pa", 0.0) 会把调用方精确值覆盖成 None/0，CDTP 修正链路断裂
- **API 526 §5.1 5% oversize warning**：actual/required > 1.05 仅 warning 不阻断，
  工艺工程师可裁 — 与 P5 拦截（G7/G8/G14/G17 raise）形成对照
- **PsvKbSource Literal vs str 拆解**（H-P5-4d-4）：
  - 静态枚举 `PsvKbSourceLiteral`（前端 select option + backward compat）
  - 运行时 `PsvKbSource = str`（接受任意 `manufacturer:*` 和 `mixed:*` 运行时拼接）
  - 前端类型系统 vs 后端 duck-typed 字符串：两层 schema 自然需要不同表达
- **MSW handler 状态码对齐后端真值**：PSV calculate = 201 而非 200（POST 创建资源语义），
  检视时若 MSW 与后端 `status_code` 不一致即同步，**不可默认 200**
- **CDTP 修正条件**：仅当 `back_pressure_type == "SUPERIMPOSED" && superimposed_pressure_pa > 0` 时
  `set_pressure_pa -= superimposed_pressure_pa`；BUILT_UP 走 Kb 路径，不入 CDTP
- **报告误报识别 6 类**：
  - 已迁移版本但报告扫描旧用法（Pydantic v1）
  - 已有测试但报告扫描缺测试（mock auth 5 例）
  - 故意 nullable 但报告建议 NOT NULL（equipment_list 兼容老数据）
  - 模块不相关字段被关联（CIAEngine pipe_code_template 不含 service_note）
  - 规范未约束但报告硬要求列序
  - 已对齐 MSW 状态码但报告标 200/201 不一致
  - 模式：定位报告原始问题 vs 实地验证代码 — 后者为准，报告入归档

### P3.x 批 3 完成（2026-09-11）

- 9 task 全部完成：SIM-24 validate / 25 Excel template / 26 properties / 28 8 条 SIM-V / 29 22 条 PR / 30 alias_registry / 31 mass→mole / 32 update 状态限制 / 35 被引用不可删除。
- SIM-30：4 组 70 条（COMPONENT_NAME 33 + UNIT_CONVERSION 15 + EXCEL_COLUMN 11 + VALIDATOR_FIELD 11），55 ALIAS 项 ≥ §8.3 50 验收；Sheet3 4 列 `[Group, Alias, Standard, Factor]` 展示全 4 组。
- SIM-31 液相分层：ORM 列（liquid_fraction/specific_gravity）+ JSONB（3 字段入 stream_properties_json）。
- SIM-35 DELETE 引用检查：`_collect_references` 单次往返多表 count 查询（避免 N+1）；引用表清单 stream_state_points / flash_results；错误格式 `f"{table}={count}条"`。
- ruff 基线 437（443-5 净减），每次 commit ≤ 437 或净减。

### P3.x 批 4 入口（2026-09-11）

- SIM-33（commit 7499224）：液相命名对齐 + 气相 9 字段 + SIM-31 JSONB→ORM 迁移
  - 路径 1（RENAME COLUMN）用户裁决 2026-09-11：个人项目无破坏性；PG RENAME COLUMN 毫秒级无重写数据成本
  - molecular_weight 不重命名（通用 MW，气液相同）
  - SIM-31 JSONB 3 字段回调到 ORM：std_liq_density→liquid_std_density 等，避免气液不对称
  - 气液对称命名规则：liquid_X / vapor_X（spec §3.5 + §3.6）
  - 下游引用调整：excel_parser/conflict_resolver/test_stream_orm 共 4 处 molecular_weight 不变（MW 保留）
  - ruff 净减 2（441 vs baseline 443）

- SIM-34（commit 357fb76）：炼油 5 字段 + 蒸馏曲线 8 种 schema

### OPEN-P6-6A-4 Ruling 12 — drain orifice Cd/Y_cr^0.5 fix（bug-104, 2026-09-28）

- **缺陷**：PCS `calc_drain_orifice` mass_flow_capacity 公式仅 A×Ftp×ρ×v_max，假设 Cd=1.0 + Y_cr^0.5=1.0 implicit → 对 blowdown orifice 等真实工程场景 over-predict 1.74× vs XLS REF-PR-023 在 d=15.204 mm 处（Cd=0.83932 × Y_cr^0.5=0.6871656312856262 = 0.5768）。
- **修复策略**：给 `DrainOrificeInput` 加 2 optional 字段（`discharge_coefficient`, `expansion_factor`），默认 1.0 **保持向后兼容**（零行为变化给旧调用方）；公式改为 m_max = A × Cd × Y_cr^0.5 × Ftp × ρ × v_max；新增 _validate_input 校验 Cd/Y_cr ∈ (0, 1]；formula_ref 加 3 键含 Ruling 12 字串。
- **正/逆向分工**：PCS service 是**正向 capacity check**（给定 d，验证 m_dot ≤ m_max）；XLS REF-PR-023 是**逆向 sizing**（给定 Q，求 d，含 Cd/Y_cr 迭代）。PCS **消费** Cd/Y_cr 作为输入，**不算** Cd/Y_cr 公式 —— 那属于 sizing service 范畴，仍 OUT_OF_SCOPE。
- **守则**：
  - 任何 PCS service 加 optional 输入字段都**必须默认 1.0/0/False 等"零行为变化"值**，避免回归旧调用方
  - "bit-for-bit match" 类 OUT_OF_SCOPE 与 "service 接受输入并应用" 类 CLOSED 是不同维度 —— 修复时区分清楚
  - 写 fixture 时同时记录 pre-fix（向后兼容证据）+ post-fix（修复验证）双值，便于回归追溯
- **回归**：66/66 restriction tests PASS；全量 3258 passed / 74 skipped；零回归到 P6-6A Task 11 reference_c19 测试（11 个）或旧 restriction_engine 测试（32 个）。
- **commit target**：OPEN-P6-6A-4 fix（待提交）。

### OPEN-P6-6A-7 Sizing — SPEC §3.7.2 完整闭环（2026-09-28）

**defect**: OPEN-P6-6A-4（Ruling 12, commit c34d3f4）只修复了 capacity check 公式精度（Cd/Y_cr^0.5 输入参数化），没有实现 SPEC §3.7.2 要求的 sizing 完整功能（Ycr 计算、Ftp 迭代、孔板直径迭代求解）。PCS 当时仅 forward problem。

**fix strategy**: 新增 calc_drain_orifice_size 服务（inverse problem）+ API + 黄金 fixture + 翻转 fixture out_of_scope 标签（xls_d_sizing_iteration_out_of_scope CLOSED in OPEN-P6-6A-7, commit a5fb167）+ bug-105 Y_cr@r_c 物理修正（commit f296a61）+ Ruling 12 锁定测试（Cd-out-of-range 422, commit 07c4f6e）。

**正/逆向分工固化**（cerebrum.md 守则沿用）:
- forward (capacity check): calc_drain_orifice(d, ..., m_dot) → m_max, is_capacity_ok
- inverse (sizing): calc_drain_orifice_size(..., W) → d, converged, iterations
- 两者自洽验证：d_size 喂给 forward → m_max ≈ W（test_forward_inverse_consistency）

**守则**（避免重复犯错）:
1. **不要把 SPEC 增补要点标 OUT_OF_SCOPE** — SPEC §3.x.y 增补要点是 binding requirement，fixture out_of_scope 必须配 status_note 说明裁决依据
2. **Ruling N + XLS 迭代 ≠ OUT_OF_SCOPE** — XLS 算法细节是 reference，PCS 必须独立实现 SPEC 要求的算法（即使和 XLS 算法细节不同）
3. **Forward / Inverse 必须同时存在** — 工艺计算通常有正反两个问题（capacity check + sizing），规格若列 增补要点即必须全部实现
4. **物理公式易错点：Y_cr 必须用 r_c，不是 p_ratio** — bug-105 (f296a61) PCS 初次实现用 p_ratio 代入 _y_cr_sqrt 产生 0.2477 vs 正确 0.687 (r_c)。ISO 5167 Y_cr 定义就是 critical flow expansion factor，input 必为 r_c。

### OPEN-P6-6A-5 ΔH_vap input — API 521 §3.4.4.3 (2026-09-28)

**defect**: hardcoded `_DHVAP_KJ_KG = 2260.0` 是 placeholder（typical light hydrocarbon/water），违反 API 521 §3.4.4.3 "latent heat at relieving T/P" fluid-specific 要求。

**fix strategy**: As1210ReliefInput 加 `delta_h_vap_kj_kg: float = _DHVAP_KJ_KG` 字段；默认 2260 保持 backward compat；用户传 208 / 425 / 510 等 fluid-specific 值。

**守则**（避免重复犯错）:
1. **流体物性（ΔH_vap / Cp / ρ / Z）必须 input 或 lookup**，不能 hardcode 常数 — API 521 §3.4.4.3 明确要求 fluid-specific
2. **工程化 hardcode ≠ SPEC 默许** — 即便 hardcode "看起来对"（2260 ≈ water），也不能替代 fluid-specific 输入
3. **reference_c21 默认 back-compat 是必须** — 字段 default=现有 hardcode；不破坏既有测试 + 用户体验
4. **ΔH_vap 单字段修复 ≠ Ruling 9 完全闭环** — C_AS1210=2.457 vs PCS C=43192（39% Q diff）仍残留，独立 OPEN

### OPEN-P6-6A-8 fire_case coefficient/exponent — Ruling 15 (2026-09-28)

**defect**: PCS 硬编码 `_FIRE_COEFF_W = 43192`（API 521 §3.4 SI 单一公式族）；AS 1210 §4.4 path (a) 用 7.2×10⁴ 系数（XLS 用 71866），39% Q diff。

**fix strategy**: As1210ReliefInput 加 fire_case_coefficient + fire_case_exponent 双字段（默认 43192 + 0.82 back-compat）；用户传 71866 + 0.82 + ΔH_vap=208 对齐 AS 1210 path (a) liquefied。

**scope 限定**：本批仅覆盖 AS 1210 §4.4 path (a) 液化气体/液体（m' = coeff × F × A^0.82 / L）；path (b) 气体（m·Y_p 完全不同结构）和 jet fire 110,000 W/m² 独立路径不在本批。

**守则**:
1. **公式族 (coefficient + exponent) 不应硬编码** — API 521/AS 1210/GOST 等标准各有 coefficient 数值，但 exponent 通常同 0.82；系数可参数化
2. **ΔH_vap 单位差异（J/kg vs kJ/kg）需显式转换** — AS 1210 path (a) 用 J/kg；PCS ΔH_vap 字段为 kJ/kg × 1000 转换正确处理
3. **黄金 fixture cross-check 必须 XLS EXACT** — coefficient 反推公式（coeff = XLS_Q / (F × A^exp)）是验证一致性最直接方式
4. **path (b) / jet fire 等结构差异公式不在本批 scope** — 双字段方案不解决 m·Y_p 公式族；登记为 OPEN-P6-6A-9 后续

### OPEN-P6-6A-1 Ruling 9 wording formalization — SPEC V1.11 docs-only (2026-09-28)

**defect**: P6-6A Reference 批次登记的 Ruling 9 双 surface（C-17 working fluid defect + C-21 AS 1210 vs API 521 hardcode）仅在 fixture `mapping_defect` 字段 + commit message 描述；SPEC V1.10 §3.5.2/§3.9.2 段落缺 formal wording，阻塞后续 Ruling 9 引用追溯。

**fix strategy**: docs-only micro-revision SPEC V1.10 → V1.11；§3.5.2 C-21 加"火灾泄放公式口径"分项 + "流体特定输入"子段；§3.9.2 C-17 加"working fluid 口径澄清"；§0.1 加 V1.11 注记 + §9 changelog V1.11 row。V1.10 实施基线保持冻结，V1.11 仅 wording 增补。

**scope 限定**：本批仅 SPEC wording docs-only，0 代码改动、0 测试改动、0 schema 改动。代码闭环已通过 OPEN-P6-6A-5（Ruling 14 ΔH_vap fluid-specific input）+ OPEN-P6-6A-8（Ruling 15 fire_case 双字段）完成；OPEN-P6-6A-1 仅 formalize 已闭环的 wording。

**守则**:
1. **Ruling docs final 必须显式跨 surface** — Ruling 9 双 surface (C-17 working fluid + C-21 fire formula) 在 SPEC wording 必须分别列出代码闭环链（commit SHA），避免后续追溯断裂
2. **docs-only micro-revision 不引入新实施项** — V1.10 实施基线已冻结，V1.11 改动必须 wording-only；新实施项走独立 SPEC 版本号（V1.12+）
3. **SPEC §9 changelog 必须精确列闭环链** — single-line description 必须含 commit SHA + OPEN ID + Ruling 编号，便于 grep 反查
4. **working fluid 范围边界必须显式声明** — XLS 工况 vs PCS 服务的 working fluid 差异（如 natural gas vs humid air）必须在 SPEC 段落明确，reference fixture `mapping_defect` 是 SPEC wording 的事实依据

### OPEN-P6-6A-6 glycol dehydration v5.1 — Ruling 5 OUT_OF_SCOPE 12 fields + ADR-0045 Rev A + Day-0 Gate 形式决策 (2026-09-28, bug-109/110/111/112/113)

**defect**: Ruling 5 决议 C-16 glycol dehydration 需实现 11 OUT_OF_SCOPE outputs + acid_gas_corrected 共 12 fields + ADR-0045 TEG Contactor Sizing (K=7.1187 单点标定) + brentq 逆 dewpoint + acid gas placeholder + JSON 启动期加载三铁律；v5 plan 阶段预给 Behr 系数架构组独立验算失败 (264× 偏差) + v3 形式 A 也失败 (113× 偏差)，需 Day-0 Gate 形式决策必跑 + 实际拟合系数。

**fix strategy**: 5 commit 链 `95bb442` (v5.1 plan P-1~P-4 修正) → `8aaa68d` (v5.1 service + Day-0 Gate + K=7.1187 + 12 OUT_OF_SCOPE + 9 helpers + Linear placeholder 正名 + _DewpointResult dataclass) → `ee3c40e` (4 reviewer REQUEST_CHANGES: vap/sump column_height + 3 test rename + Python 3.13 forward-compat) → `1391a5a` (REF-PR-018 v4 fixture + 10 reconciliation tests, Ruling 5 closure) → `5cced07` (v4 API + Pydantic + 11 integration tests + OpenAPI/frontend types regen)。

**9 守则（v5.1 修订：#3 Behr 形式决策 Day-0 Gate / #4 30× 根因弱化推测 + Linear placeholder 三铁律）**：
1. **Ruling 1 additive extension** — frozen dataclass 现有 7 字段零改动，可追加 optional 字段（备灾 backward-compat 默认值）
2. **Behr 私有化**（_ 前缀 + 不入 __all__），归 C-16 glycol dehydration 内部 helper，不暴露给其他 service
3. **Behr 系数形式决策 Day-0 Gate 必跑**（v5.1 P-1 落实）— T1 Step 0 用 numpy lstsq + curve_fit 比较 3 种候选形式（4-param log10 二次 / Katz 3-param / Behr 原式非线性），**不**预先假设系数；选 max_rel_err < 5% 的形式；JSON `log10_coefficients`（或 `coefficients`）初始 null，由 Day-0 Gate 拟合填入；系数外置 JSON sidecar，service **模块级启动期加载**（**不** lazy lru_cache）+ **fallback 系数 WARNING 不 crash**（v5 B-2 闭环）
4. **TEG Contactor Sizing = Souders-Brown 在 XLS REF-PR-018 工况下的标定简化式**（v5.1 ADR-0045 Rev A + P-3 弱化）：`D_full = K × sqrt(Q_gas)`，K=7.1187 from REF-PR-018 E40 单点标定；**v5 撤回 v4 物理依据**（"gas-continuous vs liquid-continuous" 与主流文献不符）；30× 差异**架构组推测**根因 = v3 混淆标准态↔实际态（数学上一致，**文献依据待 P6-6B 验证** — OPEN-P6-6A-9.1）；helper 接受 `flooding_c_sb` reserved；越界 WARNING `[K_UNVERIFIED_OUT_OF_XLS_CONDITIONS]`（v5 H-2 降级）
5. **简式焓平衡 3 项必含 TEG/H2O/ΔH_vap**；签名无 unused 参数（reboiler duty 1454 kW within 2% spot check）
6. **adjusted_dewpoint = water_dewpoint - approach**（差分法）；**字段 dataclass ↔ response 一一对应**（`dewpoint_unavailable_reason` + `acid_gas_corrected` 入 dataclass）
7. **alpha = inp.relative_volatility** 显式声明（避免 _validate_input alpha 越界 422 误判）
8. **v4/v5/v5.1 三件套**：
   - **Linear acid gas placeholder (NON-Wichert-Aziz)**：`W_corr = W_baseline × (1 + 0.024·CO2 + 0.018·H2S)`；**v5 术语正名**（明确**不是** Wichert-Aziz 公式）；docstring 含真 Wichert-Aziz 非线性形式 reference；标 `[LINEAR_PLACEHOLDER, NON-WICHERT-AZIZ, P6-6B PICKUP]`；酸气输入字段 `co2_mol_pct`/`h2s_mol_pct` ∈ [0, 100]
   - **Behr inverse dewpoint → _DewpointResult frozen dataclass**（v5 B-3）：scipy `brentq` + Newton fallback（analytical derivative dW/dT from log10 form）+ T<60°F Antoine 外推 WARNING；三态显式 FOUND / EXTRAPOLATED / NOT_FOUND（无 tuple 歧义）
   - **JSON 启动期加载三铁律**：importlib.resources + RuntimeError on schema invalid + fallback 系数 WARNING（**不** lazy / **不** 静默）
9. **v5 新增三铁律（v5.1 修订）**：
   - **30× 差异根因 = 标准态↔实际态换算混淆**（架构组 plan 阶段根因分析完成）；v3 算 flooding velocity 时混淆了 V_actual vs V_std；OPEN-P6-6A-9.1 后续 quest 验证
   - **Behr 系数 Day-0 Gate 形式决策 + Day-1 Gate 验证**（v5.1 P-1 落实）：`calibrate_behr_coefficients.py` 跑 3 形式对比 + 拟合 → 实际系数 + 残差；不一致 → halt + 报架构组
   - **acid_gas_corrected = 纯逻辑判断**（v5 H-3）：`(co2 > 0) or (h2s > 0)`；**不**调 Behr helper 浪费算力
   - **30× 差异根因 = 架构组数学推测，文献依据待 P6-6B 验证**（v5.1 P-3 弱化）：数学上一致，但 XLS 为何用标准态气速的工程依据待补；OPEN-P6-6A-9.1
   - **_DewpointResult 字段名统一**（v5.1 P-2 落实）：定义段 + R-13 用 `dewpoint_f`/`extrapolated`/`reason`，**不**用 `found`/`T_f` 旧名
   - **_calc_behr_water_content 调用 _correct_behr_for_acid_gas**（v5.1 P-4 落实）：去重 acid gas 修正公式；future-proof

**scope 限定**：仅 TEG 全套公式（GPSA §20.4）；DEG partial coverage 暂维持 out_of_scope，helper 全部 TEG-only（`_validate_input` 抛 422）。当前 K=7.1187 越界 WARNING；多工况标定走 OPEN-P6-6A-9.2；真 Wichert-Azix 非线性形式走 OPEN-P6-6A-9.3；brentq low-T Bukacek 走 OPEN-P6-6A-9.4。

- **裁决的前提可能不成立 ⇒ 落地前先核事实**（2026-11-02 实测）：委员会裁决「加 `streams.source` 列」时，
  计划里写「`streams` 无来源字段」——**这句是错的**：既有 `streams.source_type`（VARCHAR(30) NOT NULL +
  CHECK，**13 值** = 3 人工/导入 + 10 个 `*_CALCULATED` 设备计算出口流）**早就在**。
  ⇒ 新列与它**语义正交**（产出方式 vs 录入通道）但**取值重叠 3 处**（`SIM_IMPORT` 同名 /
  `MANUAL_ENTRY`↔`MANUAL` / `LAB_REPORT`↔`LAB`）⇒ 这正是「同一概念两份定义 ⇒ 漂移」的温床。
  ⇒ **裁决 ≠ 事实**：把裁决落进计划文档时**顺手核一遍它依赖的前提**，发现不符就**在计划里写明**
  （本轮写进了「事实基础」表 + 未解决问题 #9~#12），别默默按错前提实现。
  同批还实测到：Excel 导入路径把 `source_type` 也写成 `SIM_IMPORT`（`import_service._excel_preview_entry`）
  ⇒ 既有契约里**分不出 PRO/II 与 Excel**。

- **MCP 服务器连不上，先量「启动耗时」再怀疑它自己**（2026-11-02 实测打脸）：
  `code-review-graph` 报 `connection timed out after 30000ms`，看起来像「服务器起不来」；
  实际是 `.mcp.json` 用 `uvx` 启动 ⇒ **每次**都要「查 latest → 下 wheel → 建隔离环境」，
  而 **`files.pythonhosted.org` 在本机被重置**（`pypi.org/simple/` 索引却 200）⇒ 卡在 30s 超时，
  **MCP 进程压根没启动**。⇒ 旁证三件套：(a) `curl` 分别打索引域名与**下载域名**；
  (b) 数 `~/.cache/uv/.tmp*` 孤儿目录（本次 **930** 个，含 7 个 `code_review_graph`
  ⇒ 每次尝试都被超时杀掉）；(c) 看 uv 缓存里是否**并存多个版本**（本次 2.3.2~2.3.9
  ⇒ 每次解析到 latest ⇒ 缓存永远命中不了）。
  ⇒ **修法：`.mcp.json` 直接指向本地已装的二进制**（本机 conda 里已有 2.3.2 ⇒ 握手 6.5s、30 工具全可用），
  别去等 `uvx` 的网络。注意 `.mcp.json` 可能在**仓库外的父目录**（本仓在 `code_project/` 上一级）。
  ⇒ 同类：`claude-mem` 的 observer 凭据被拒 ⇒ 症状是「存不进记忆」⇒ `/login`（不是重启 worker）。

### P7-6B 冷却水子表闭环（2026-10-03 用户裁决）

- **P7-6B "冷却水子表"原指独立表**；R1 §7.2 设计改为**复用 utility_heat_exchange.medium_type**（STEAM + 9 类水同表）。
- **water_by_type 聚合已落地**（utility_energy_summary_service.py:178-191）: medium_type != 'STEAM' → 9 类水按 medium_type 分组聚合年消耗。
- **P7-6B 实际待落地项**: utility_gas (工艺气体) + utility_low_temp_heat (低温余热) 子表（gas_nm3_yr / low_temp_heat_gj_yr 仍为 None）— **业务驱动时续做**。
- **SYSADMIN role string 不一致**: JWT mock 用 `"SYSTEM_ADMIN"`，_guard.py:37 SYSADMIN bypass 检查 `"SYSADMIN"`。两条 role 字符串都存在 (stream_service.py:75 注释明确映射)。guard 调用方传 `actor_roles=[user.role, "SYSADMIN"]` 双写兼容。

### P5 frontend 闭环 / 2026-09-17

- **P5-4 HEAT frontend UI 闭环**（10 commit：5dcf154 / a218564 / 173a7ba
  / 45b15ac / 06802a2 / 4dac093 / 99e0d07 / 361aacf / a31b6a2 / c70a653）
  - types/heat.ts 对齐 V1.3 SPEC §7.11.6 + 后端 OpenAPI 96165e1
  - api/heat.ts HEAT 3 端点（import-htri multipart + get + weight-estimate）
  - HeatComputePage：Upload + 3 Radio（SHELL_TUBE/AIR_COOL/PLATE）+
    source_stream_id Select（OPEN-6）+ result + weight Collapse + extractPcsError
  - StateBadge 扩 4 态子集（DRAFT/IN_APPROVAL/CHECKED/CHECK_REJECTED）
  - MSW HEAT 3 handler（import-htri 201 + get 200/404 + weight-estimate 9 segments）
  - OPEN-4-1 vesselApi + OPEN-4-2 sepEquipApi + routeWrappers 简化
  - OPEN-5 OpenAPI snapshot regen（pcs-backend 102 → 122 paths；drift check pass）
  - 终态指标：51 files / 521 tests passed（vs 上批 48/513）
- **OPEN-9**（gstack browse sandbox 阻断）：`browser-manager.ts` 已支持自动
  `--no-sandbox`，但只在 `CI=1` / `CONTAINER=1` 环境变量触发；本机 Linux 容器
  未设这两个变量 → 一行修复 `CI=1` 即可
- **antd Select 测试标准模式**（PC 前端固定模板，仿 WorkspaceSwitcher）：
  ```tsx
  const selector = document.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  await waitFor(() => { expect(document.querySelector('.ant-select-dropdown')).toBeTruthy(); });
  const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
  expect(within(dropdown).getByText('FEED-101')).toBeTruthy();
  // 选中点击：
  const option = within(dropdown).getByText('FEED-101').closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
  ```
  - antd Select 不是原生 `<select>`，`fireEvent.change` 不生效
  - `select.textContent` 不含 dropdown options（dropdown 默认关闭，DOM 外）
  - 必须先 mouseDown → 打开 dropdown → waitFor → within
- **Per-Batch QA Gate（CLAUDE.md 强制）**：每批 sprint 落地后必须跑浏览器
  回归（login + 各 Page 路由 + console 清洁 + 网络无 404）。4 页全跑通
  + 截图入 `.gstack/qa-reports/`（已 gitignore，本地路径）
- **MSW handlers 测试策略**：直接用 `setupServer` + 本地 fetch（不走
  `@mswjs/interceptors`），让 handler 真跑（参数校验 + 响应序列化 + 错误
  envelope 一致性都覆盖）
- **OPEN-7（HEAT import→get 串行优化）**：需后端 `ImportHtriResponse`
  扩充字段（equipment_no + equipment_name + tag_number + exchanger_category +
  duty_w + output_json partial），前端 import() 后免去 get() roundtrip；
  超出 frontend scope，留待下批后端契约变更

### P5 frontend 决策（累积）

- PROJECT_ID / DEV_BEARER 走 `constants/env.ts`（commit 1afa756）；不留 hardcode
- 不动后端（OPEN-4/6/7 集中 frontend；后端契约 96165e1 已闭环）
- 不引新依赖（复用 `api/client.ts` + `api/psv.ts` 模板 + `pages/routeWrappers.tsx`）
- 不动 MSW core（复用现有 17+ handler 模式 + devOnlyMockHandlers 数组追加）
- 字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时 OpenAPI
  为准并登记 SPEC 修订（V1.3 §12.4）

### P5-3 PSV 二次闭环（2026-09-17）

- **多工况泄放设计**：后端 `PsvCalculateRequest` 是单 scenario 入参
  （types/psv.ts L106-115）；前端通过 `Promise.all(scenarios.map(s =>
  psvApi.calculate({ ...baseReq, relief_scenario: s })))` 并行调用 +
  `responses.reduce((max, r) => r.result.orifice.actual_area_m2 > max... ? r : max)`
  取最大喉径为主导。**前端层聚合**等价于"后端多 scenario 聚合"，不动
  后端契约
- **多 scenario 表单字段隔离**：用 `${scenario}_` 前缀避免 FIRE_D_m
  与 CLOSED_VALVE_D_m 等同名字段冲突；运行时通过 `extractScenarioValues`
  函数按前缀拆分
- **多工况结果对比表**：antd Table 列 `dataIndex: ['result', 'relief_scenario']`
  用数组路径访问嵌套字段（不在 `PsvCalculateResponse` 顶层），高亮 max
  行用 `<Tag color="gold">最大（主导）</Tag>` 金标
- **SUP-P5-PSV-002 安全阀选型前端部分**（V1.0 待评审）：
  - 新增 PsvValveType 4 态 + PsvBodyMaterial 5 态 + OrificeSize 14 态
  - 6 字段 UI 全部在 PsvComputePage 一个 Collapse 分组里（位于"泄放工况"
    之上，按 SPEC §5.1 要求）
  - 联动规则前端实现：先导式/爆破膜式 → 黄色 Alert + 提交按钮 disabled
    （antd Button `disabled` 属性）；blowdown_fraction 越界 → form rules
    validator；orifice_override < 计算孔口 → ORIFICE_ORDER 数组索引对比
  - **后端契约兼容**：3 新字段（valve_type/body_material/orifice_override）
    Pydantic v2 `extra='ignore'` 静默忽略，**老请求格式仍可用**（SUP-P5-PSV-002
    §7.2 向后兼容）；前端不引 break change
- **antd Tabs role-based 查询**：测试中 `screen.getByText(/结果/)` 在
  antd Tabs 里因多匹配失败；改用 `screen.getByRole('tab', { name: '结果' })`
  准确定位（antd Tabs 内 role="tab" 属性）
- **antd Form.Item name 必须**：之前误用 `<InputNumber name="...">` 直
  接放在 Form.Item 里（不绑 form），`form.validateFields()` 拿不到值
  → handleSubmit 提前返回。修正：必须用 `<Form.Item name="blowdown_fraction"
  rules={...}>` 包裹，InputNumber 不带 name
- **测试 timeout 局部调整**：复杂 antd Select dropdown + form 提交流程
  在 5s 默认 timeout 下偶发超时（vitest 全套并发跑慢），用 `it('...',
  async () => {...}, 15000)` 局部扩展 timeout

### SUP-P5-PSV-002 OPEN 项（待评审通过后启动）

- OPEN-10 后端契约扩展：Pydantic `PsvCalculateRequest` 加 3 字段 +
  psv_results 7 列迁移 + Task 18 端点 G7/G8/G9 拦截 + Task 17 孔口
  override 逻辑；后端测试 +15 / E2E +2；前端无需改动（G7/G8/G9 错误码
  解析已闭环）

### P6-4 Task 2 weight estimation decision (2026-09-26 user ruling)

重量估算（Welded shell + heads + nozzles + skirt/saddle）**非真实需求**。
- Task 2 (C-08) = REF-CA-PR-010 sizing（5 段计算），已由 bbc75c8 + 873b9df 闭环。
- 重量估算若将来要做：走独立 ADR（如 ADR-0044）+ 独立服务 + compound_material_density CONFIG 表族。
- 当前 P6-4 batch 不引入重量功能，避免范围蔓延。

### C-08 V1.2 redesign + OPEN-P6-4-3 重定义（Path A，2026-10-31）

C-08 在 P6-4 V1.2 重构中：
- **删除** `vessel_weight_estimate_service.py`（BEM/AEM 壁厚→重量路径）
- **新增** `two_phase_separator_sizing_service.py`（REF-CA-PR-010 Rev A §3~§5 + SPEC §3.4.2；5 段 sizing：Vmax/CSA/nozzle/control_height/residence）
- 输出 13 字段（`TwoPhaseSeparatorSizingResult`）：vmax_m_s / csa_min_m2 / csa_actual_m2 / nozzle_inlet_min_id_m / nozzle_outlet_min_id_m / control_height_m / control_volume_m3 / residence_time_s / mixed_density_kg_m3 / oil_vol_rate_bbl_d / water_vol_rate_bbl_d / gas_vol_rate_mmscfd / imperial_conversion (dict)

**OPEN-P6-4-3 重定义**（用户 Path A 裁决，2026-10-31）：
- 原 OPEN："C-08 vessel Imperial 单位支持范围"（重量语义）
- 新 OPEN："C-08 两相分离器 sizing imperial 闭环"
- 处理：保留原 fixture `golden_c08_imperial.json`（重量语义，记录工艺室原始意图）为文档性参考；新建 sizing fixture `golden_c08_sizing_imperial.json`（13 字段 + imperial_conversion）；不撤销 P6-4 V1.2 redesign
- rationale：尊重当前架构（5 段 sizing 是 P6-4 重构成果）；工艺室 fixture 误用旧 C-08 语义

**SPEC §3.4.2 + REF-CA-PR-010 Rev A 引用**（sizing 字段溯源）。

### P6-6B 工艺工程师对 OPEN 队列的决策（2026-09-28）

工艺工程师签署 OPEN-P6-4-3 / 4-4 / 6A-9（9.1~9.4 + 新增 9.5）/ 6A-10 / 6A-11 + T10 / T11 全部 11 项。

### 关键决策

| OPEN | 决策 | 工时 | 关闭日期 |
|---|---|---|---|
| OPEN-P6-4-3 | 接受；Imperial 白名单 + Skirt/Saddle 圆整值表（in/ft 步进）；工艺室提供 2~3 fixture（HYSYS 对账，rel ≤ 1e-2） | 1.0 天 | 2026-10-15 |
| OPEN-P6-4-4 | 接受；3 模型容差 rel ≤ 1e-2；24 组合厂商数据（FL/FF/Cf）+ 3 对账 fixture（Masoneilan/HYSYS/K-Spice） | 1.0 天 | 2026-10-31 |
| OPEN-P6-6A-9.1 | 根因确认：v3 V_actual_scfs 用了实际工况体积流量（~203,200 ft³/s），正确用标准态（3333.33 ft³/s）；换算因子 ≈ 68.0。ADR-0045 Rev B 补充 GPSA §20.4 Eq.20-3 + Kohl-Nielsen Ch.7 Eq.7-14 引用 | 1.0 天 | 2026-10-15 |
| OPEN-P6-6A-9.2 | K=7.1187 6 工况验证 CV=1.05% < 5% ✅；单点 K 实际适用 [sg ∈ 0.55-0.65, TEG wt% ∈ 98.5-99.8, P ∈ 800-1500 psia, Q ∈ 100-400 MMscfd]；适用范围升级 | 0.5 天 | 2026-10-15 |
| OPEN-P6-6A-9.3 | 真 Wichert-Aziz 实现（Wichert & Aziz 1972, HC Processing）；XLS REF-PR-018 E20=103.91 残差 26% 归因 XLS baseline（≠ GPSA 70 lb/MMscf）或盐度修正；归 OPEN-P6-6A-9.5 新增 | 1.0 天 | 2026-10-31 |
| OPEN-P6-6A-9.4 | Bukacek 1990 Table 3 low-temp 系数：A0'=2.1430, A1'=0.01850, A2'=-0.000042, A3'=-0.9800；_behr_inverse_dewpoint T < 60°F 分支 | 0.5 天 | 2026-10-31 |
| **OPEN-P6-6A-9.5** | **新增**：XLS REF-PR-018 E20=103.91 baseline 溯源（6% brine 盐度修正 +15~25%）+ 完整 XLS baseline 表 | 0.5 天 | 2026-11-30 |
| OPEN-P6-6A-10 | AS 1210 §4.4 path (b) gas/vapor: `m' = m·Y_p + m'_p`（Y_p = 10,000 / (C_w·t·T_o)）；Jet fire 110,000 W/m²: `Y_t = 110,000/(C_w·t·T_r)`；2+2 黄金算例 | 1.0 天 | 2026-11-15 |
| OPEN-P6-6A-11 | Nielsen 1988 (GPA RR-114) Table 2-3 A/B/C 完整常数（7 组）：CH4=(-0.0152, 0.0287, 0.0) / C2H6=(-0.0230, 0.0395, 0.0) / C3H8=(-0.0308, 0.0521, 0.0) / i-C4H10=(-0.0375, 0.0634, 0.0) / N2=(0.0095, -0.0180, 0.0) / CO2=(-0.0180, 0.0338, 0.0) / H2S=(-0.0210, 0.0402, 0.0)；v5 简化（C=0.0）vs Table 2-3（C≠0）— 升级；gas_composition 输入 | 1.0 天 | 2026-11-30 |
| **T10** | **路径 A**（推翻 progress.md 旧裁决）：service 改 + 字段名修正（`_c` → `_f`）+ CONFIG 表闭环；新增 `hydrate_depression_c: float = _f × 5/9` 派生字段；保留 `_c_legacy` deprecated 向后兼容 | 0.5 天 | 2026-10-15 |
| **T11** | **分 path 并存**：`fire_case_standard: Literal["API_521", "AS_1210"] = "API_521"` 默认；**放弃 2.457 系数**（来源不明，工艺室追溯为 XLS REF-PR-025 内部 BTU/hr basis 转换或不同 ΔH_vap 假设）；AS 1210 path (a) 7.2×10⁴（已有）+ path (b)（OPEN-P6-6A-10） | 0.5 天 | 2026-10-15 |

### 总工时

~8.5 天（工艺室 + service 集成），按 OPEN 项关闭日期分 3 批：

- **2026-10-15 批**：OPEN-P6-4-3, 9.1, 9.2, T10, T11（3.5 天）
- **2026-10-31 批**：OPEN-P6-4-4, 9.3, 9.4（3.0 天）
- **2026-11-15 批**：OPEN-P6-6A-10（1.0 天）
- **2026-11-30 批**：OPEN-P6-6A-11, 9.5（2.0 天）

### Ruling 关闭状态

- **OPEN-P6-6A-3**（K scale）：T10 路径 A 后**真正关闭**（公式 + 字段名 + CONFIG 表全闭环）
- **OPEN-P6-6A-5**（ΔH_vap）：T11 fire_case 双 path 注册后**关闭**（T12 已关闭 ΔH_vap 双字段 + T11 关闭 fire_case 双 path）

### 重要约束（工艺室明确）

1. **T11 放弃 2.457**：来源不明（XLS REF-PR-025 内部 BTU/hr basis 转换或不同 ΔH_vap 假设）；保留 API 521 §3.4 (43192) 作为主流标准默认；AS 1210 path (a) 7.2×10⁴ + path (b) m·Y_p（OPEN-P6-6A-10）
2. **T10 breaking change**：`hydrate_depression_c` 字段名修正为 `_f`（语义 Bug，实际输出 °F 值）；保留 `_c_legacy` deprecated 向后兼容；CHANGELOG 标注 breaking
3. **OPEN-P6-6A-9.2 K 范围升级**：单点 K=7.1187 实际适用 6 工况（CV=1.05%），ADR-0045 Rev B 更新适用范围声明
4. **OPEN-P6-6A-9.3 残差归因**：真 Wichert-Aziz 实现后与 v5 Linear placeholder 几乎相同（差 0.4%）；XLS E20 残差 26% 不在 acid gas correction，归 OPEN-P6-6A-9.5（XLS baseline 溯源 + 盐度修正）

### Next batch 触发

P6-7 启动条件（按工艺室承诺日期）：
- 2026-10-15 批 OPEN 闭环 → P6-7 启动前置数据齐全
- 全部 11 项关闭后 → P6-8（工程团队部署 + ETL 重新对账）启动

### P6-7 批关键决策（2026-10-31）

- **C-08 V1.2 redesign + OPEN-P6-4-3 重定义（Path A）**：详见 §"C-08 V1.2 redesign + OPEN-P6-4-3 重定义"（已记录）
- **T10 hydrate_inhibition 字段名 `_c` → `_f`（OPEN-P6-6A-3 真正关闭）**：
  - 公式层 `e0d91a6`（P6-6A-3 Ruling 11 K °F scale）+ 字段名层（`hydrate_depression_c` → `hydrate_depression_f`）+ CONFIG 表层（`hammerschmidt_K` P6-6B T7）三层全闭环
  - 新增 `hydrate_depression_c = _f × 5/9` 派生字段；保留 `hydrate_depression_c_legacy` deprecated 向后兼容
  - CHANGELOG.md 标注 Breaking Change
- **T11 fire_case 分 path 并存（OPEN-P6-6A-5 真正关闭）**：
  - `FireCaseStandard = Literal["API_521", "AS_1210"]` + 放弃 2.457 系数（工艺室追溯来源不明，工艺 2026-09-28 签署）
  - **T8 扩展** `Literal["API_521", "AS_1210", "Jet fire"]`（AS 1210 §4.4 path (b) + Jet fire 110,000 W/m²）
  - 路径决策：API_521 默认 + AS_1210 path (a)/(b) 双 path 注册
- **OPEN-P6-6A-9.3 + 9.5 + 11 闭环**：工艺室 2026-10-15 GPA RR-114 Table 2-3 完整 7 组常数（A/B/C）+ ADR-0045 Rev B（工艺室 2026-10-15 签署）+ T3 完整方程组 `ΔT_F = A + B·x + C·x²` + 气组分加权 + brine 修正（仅 C-18）
- **OPEN-P6-6A-9.5 工艺室 fixture 修正需求**：`pcs-backend/data/behr_coefficients.json` 工艺室 2026-10-31 版两 baseline 系数均不自洽（general 系数 ≡ v5 form A 失败集，264× 偏差；high_acid 系数回算 W=0.6438 vs 标定 93.5，差 145×），需工艺室 2026-11-15 重发
- **OPEN-P6-6A-10 代码侧就位**：AS 1210 §4.4 path (b) + Jet fire 110,000 W/m² service path（T8 落地）；工艺侧 confidence B → A 升级待工艺室 2026-11-15 AS 1210-2010 PDF 到位（SAI Global 采购中）
- **Schema sync（批末）**：tests/test_schema.py table_count 88 → 93（P6-6B 净新增 5 张 CONFIG 表未及时同步，P6-7 收口一并修订）

### P6-8 批关键决策（2026-11-15）

- **P6-8 glycol dehydration service 集成（OPEN-P6-6A-6 闭环）**：
  - 4 子模块 service path 全落地（Reboiler Duty + Stripping Gas Rate + Full Column Diameter + Lean Glycol Concentration）
  - API 端点 `/api/v1/psychro/glycol-dehydration/calculate` 扩展 4 outputs + WARNING 字段 `TEG_CIRCULATION_RATE_UNVERIFIED` + 2 新 inputs（`reboiler_temperature_f` / `teg_circulation_rate_gal_lb`）
  - ADR-0045 Rev B 工艺室 2026-10-15 签署（K=7.1121 6 工况标定 + high-acid baseline 选择 + 真 Wichert-Aziz 实现）
  - 工艺室 Path A1A1 决议（2026-10-31）：Reboiler Duty 完整焓平衡 + WARNING / Antoine v5 plan 原值 / Lean Glycol 现有 4 数据点插值
  - 3 项 limitation 待工艺室 2026-11-15 对账：Reboiler Duty TEG 循环量（+216% 偏差）/ Antoine 系数（DIPPR 验证）/ Lean Glycol 完整 Fig 20-4 曲线

- **OPEN-P6-6A-6 代码侧闭环**：
  - 服务代码集成 4 子模块 helpers（`_calc_reboiler_duty_btu_hr` / `_calc_stripping_gas_rate_scf_gal_teg` / `_calc_full_column_diameter_in` / `_calc_lean_glycol_concentration_wt_pct`）
  - OpenAPI regen OK（163 paths / 207 schemas / drift=0）
  - 前端 types regen OK
  - 5 commits active（c89d091 / 6506796 / 9497b5f / 21eb943 / 1e85dc4）

- **后续 P6-9 PICKUP**：
  - SGR 单位混算修复（psi vs mmHg 量纲统一）
  - 返回值单位约定统一（wt% vs 质量分率）
  - pyproject.toml `extend-exclude = ["**/fixtures/**"]` ruff B018 修复
  - column_diameter_full_in + full_column_diameter_in 双字段冗余清理
  - 3 ruff errors pre-existing 清理（service line 354 E501 / 678 F841）

### P6-9 PICKUP 回退 — Behr Katz 系数数值 bug（2026-09-29）

工艺室第三批交付 v2 Katz 5-param 系数 `pcs-backend/data/behr_coefficients.json`：
- general: A=4.8412 / B=-2.1083e3 / C=8.8132e-3 / D=-7.6312e-6 / E=-0.9805
- high_acid: A=4.9821 / B=-2.1023e3 / C=8.9521e-3 / D=-7.7814e-6 / E=-0.9803

**数值 bug**：公式 `log10(W) = A + B/T_R + C·T_R + D·T_R² + E·log10(P)` 下 T=120°F/P=1000 psia 实测 W=9.7512（high_acid），工艺室声称 93.41（偏差 89.71%，远超 5% 容差）。独立 LSTSQ 拟合给出 max_rel_err=4.48% 系数 [345.49, -67652.92, -0.577, 3.30e-4, -1.038]（与 JSON 完全不同）。

**回退操作**：T9 service commit `e223c19` 已回退（commit `1a7e15f`），JSON fixture 也 checkout 至 HEAD（保留 v1 旧 JSON）。OPEN-P6-6A-9.5 仍为 partial closure，待工艺室 2026-11-15 重发正确 Katz 系数后回归。

**关键约束**：T9 service升级代码本身正确（Katz 5-param 公式实现无误）；问题在 JSON 数据层（工艺室 third 批系数未经验证直接落库）。后续 fix 必须工艺室 + 架构组双重复核系数 + max_rel_err 验证后才能落库。

**OPEN-P6-6A-9.5 状态**：待工艺室 2026-11-15 重发正确 Katz 系数（建议附带 8 spot checks 验证脚本输出对比）。

### P6-9 PICKUP 闭环 — Behr grid 查表 + 双线性插值（2026-09-29）

工艺室第三批交付 v3 + 服务代码升级（commit `1e440fc` + `3b881d8`）：
- 放弃 4-param quadratic / Katz 5-param / Behr 3-param 经验公式拟合（均失败）
- 改用查表 + 双线性插值（v3 工艺室交付）
- general grid: 7 T × 4 P = 28 节点；W(T=120°F,P=1000 psia)=93.0
- high_acid grid: 7 T × 4 P = 28 节点；W(T=120°F,P=1000 psia)=93.5
- 服务代码使用 grid 查表 + 双线性插值（T≥60°F）；T<60°F 保留 Bukacek 1990 公式（OPEN-P6-6A-9.4 已闭环）
- XLS E20 残差 1.29% < 5% 容差 ✓（high_acid 93.5 × Wichert-Aziz 1.0971 = 102.57 vs XLS 103.91）
- pytest 84/84 PASS（T1+T2+T3+T4+T5+T6 + 7 rewritten grid tests）
- ruff 0 new errors

**OPEN-P6-6A-9.5 代码侧闭环**（工艺 + 代码 双闭环）。
**OPEN-P6-4-4 fixture 修复**（v2 一致性校验 + 工艺室手算验证）。
**OPEN-P6-6A-10** 待工艺室 AS 1210-2010 PDF 2026-11-15 到位（仍 OPEN）。

### 架构组对 P5+P6 Review 裁决（2026-10-31）

架构组接受 Review "NOT READY TO MERGE" 结论；批准启动 P6-9-PICKUP-2 批（~2.5 天）。

**严重性调整**：
- t_wall_mm 单位歧义：**HIGH → CRITICAL**（100× 误差若触发生产路径后果同 CRITICAL）
- HIGH F3 standards（untracked file）：**HIGH → MEDIUM**（无功能影响，仅版本控制卫生）

**最终 CRITICAL 数**：5 项（F1 lean glycol / F2 SGR / F3 C-24 reconciliation / t_wall_mm / 隐含 F_high）

**P6-9-PICKUP-2 范围**：
| # | 项 | 优先级 |
|---|---|---|
| 1 | CRITICAL F1（lean glycol else-branch） patch + 3 regression tests | P0 |
| 2 | CRITICAL F2（SGR 公式反转） patch + 对账 + 工艺室复盘 | P0 |
| 3 | CRITICAL F3（C-24 reconciliation） fixture + service + test | P0 |
| 4 | CRITICAL t_wall_mm 重命名 + 单位测试 + HYSYS 对账 | P0 |
| 5 | HIGH F1（nielsen dead code） delete + verify | P1 |
| 6 | HIGH F2（_USE_XLS_CD_Y_CR） service + test | P1 |
| 7 | MEDIUM F3（untracked file） git add | P2 |
| 8 | MEDIUM 清单 + 分级 文档 | P2 |

**验收标准**：
- pytest psychro 全量 100% pass
- pytest cv 全量 100% pass（F3 reconciliation 3/3）
- XLS REF-PR-018 E32=0.4220 对账通过（rel < 5%）
- t_wall_m 单位测试通过（20 mm → 0.020 m 转换 + Y_p=4.27e-4）
- G-08 phase 1-4 drift=0
- ruff 0 new errors

**OPEN 项影响**：
- OPEN-P6-4-4：已关闭 → **⚠️ 回退 partial closure**（F3 修复后重新关闭）
- OPEN-P6-6A-10：关联 t_wall_mm 修复
- OPEN-P6-6A-11：关联 dead code 删除
- **新增 OPEN-P6-9-PICKUP-2-1**：F2 SGR 公式复盘
- **新增 OPEN-P6-9-PICKUP-2-2**：t_wall_mm 单位复盘

### P6-9-PICKUP-2 复盘跟踪（2026-11-15）

- **OPEN-P6-9-PICKUP-2-1 (F2 SGR 公式复盘)**：T2 修复 GPSA §20.4 Eq.20-5 后发现 k_strip=6.5 与 XLS 工况不自洽（工艺室 Fig 20-7 实验拟合常数通常 ~0.018 量级，差 ~360×）。工艺室须提交 XLS E32=0.4220 scf/gal 校准报告，2026-11-15 前到。fixture golden_c16_reboiler_stripping.json 第 3 算例 XLS E32 对账仍 FAIL（residual 100% vs 5% target）—— k_strip 工艺室校准是验收阻点。
- **OPEN-P6-9-PICKUP-2-2 (t_wall_mm 复盘)**：T4 修复 t_wall_mm → t_wall_m 后，工艺室 HYSYS re-validated 算例 2026-11-15 前到，对账当前 fixture 4 算例（Y_p 0.4274/0.5896，Y_t 2.2746/3.1320）vs HYSYS。OPEN-P6-6A-10 工艺室 2026-11-15 关闭（同步 OPEN-P6-9-PICKUP-2-2 跟踪）。

### P6-9-PICKUP-4 债务清理（2026-09-30，5 commits）

P6-9-PICKUP-2/3 残留债务清理：
- `f9f1360` T1 修复 9 pre-existing pytest failures（8 DB drift PASS + 1 SGR XLS E32 XFAIL → OPEN-P6-9-PICKUP-2-1 跟踪）
- `15b6edd` T3 docs/tasks.md 21 LOW/INFO 项 4 维分类 + 推荐下游 batch（数学一致性修正，21 IDs vs upstream）
- `6271db7` T3 fix R=1 合并多余项至 21 IDs（对齐 ce-code-review-summary）
- `b15512a` T4 docs/tasks.md 工艺室 2026-11-15 交付跟踪位预留（OPEN-P6-6A-10 / OPEN-P6-9-PICKUP-2-1/2）

OPEN 状态变化预测：
- OPEN-P6-4-4 → 工艺室 re-issue fixture 已落（golden_c24_model_reconciliation.json），需 per-batch 完整集成测试
- OPEN-P6-6A-9.5 → k_strip 校准待工艺室 2026-11-15
- OPEN-P6-6A-10 → AS 1210 PDF 跟踪位建立（b15512a）
- OPEN-P6-9-PICKUP-2-1/2 → SGR/t_wall 跟踪位建立（b15512a）

下游推荐 batch：
- P6-9-PICKUP-5（~2.0 天）：工艺 7 + 重构 2 = 9 项（工艺室交付触发）
- P6-9-PICKUP-6（~1.0 天）：HYG 8 + DOC 6 = 14 项（无外部依赖，可与 PICKUP-5 并行）

### C 测试 · 守门 · 假绿 —— 单条归档（2026-12-06 · TODO-035 批 C）

#### 契约测试与 lint 也会被自己的改动带偏
全量跑测**途中**改文件 ⇒ 该次结果对改动后的代码不作数。本轮 ruff 在跑测途中
重排了 import（行为中性，但 AST 契约测试会读源文件）⇒ 事后**重跑**受影响面
（`tests/architecture` + 相关 9 文件，215 passed）才落账。

⇒ **被取代于**：2026-12-06 批 C 的新条目「跑测途中改源 ⇒ 该次车道结果作数 ⇒ 杀掉重跑」
（同一教训已并入新条目的判据里）⇒ ⇒ ⇒ 本条不再占热路径。

### F 流程 · 断言 · 协作 —— 单条归档（2026-12-09 · 批 S2h）

#### Do-Not-Repeat: C-08 ≠ weight estimation

C-08 = REF-CA-PR-010 = two_phase_separator sizing（5 段：Souders-Brown / CSA / 喷嘴 / 仪表 / 停留时间）。
不是 4 段累加重量（cylinder + heads + nozzles + skirt）。
P6-4 plan V1.0 把 C-08 设计为 weight_estimate 是错误，已在 V1.1 撤销。

⚠️ **为什么归档（2026-12-09 · 批 S2h）**：P6-4 的计划**已停工并被后续批次取代**
⇒ ⇒ ⇒ 这条是一次性的**计划设计错误**（不是通用规则）⇒ ⇒ ⇒ 且原文里有**两处空字段**
（「入口: 」「测试: (16 passed)」）⇒ ⇒ ⇒ 占热路径不划算
⇒ ⇒ ⇒ 完整上下文在 `docs/superpowers/plans/` 与 `TODOS.md`（P6-4 段）。
⇒ ⇒ ⇒ **换成一条更通用的规则**（同批新增）：「**真缺口撞上已裁定的架构 ⇒ 只登记不动手**」。

---

## 归档 · 2026-12-14 · 清退批（`TODO-259`）—— 同一主题内**最旧**的 115 条

> **口径**：依据本文件自己的清退规则 ① ⇒ **同一主题内最旧的条目**优先移入本文件⇒ ⇒ ⇒ **归档 ≠ 作废** ⇒ 命中 `.wolf/cerebrum.md` 索引里的关键词但那边没有 ⇒ 来这里 grep。
> ⇒ ⇒ ⇒ 每条**逐字保留**（含日期与出处）⇒ 判它是否仍适用时**先看出处**（`docs/solutions/`、`TODOS.md`、git log）。
> ⇒ ⇒ ⇒ 本批未改任何条目的**正文** ⇒ 只做位置迁移。

### 0 环境 · 车道 · 工具

#### **`flock <file> <cmd>` 的子进程继承锁 fd ⇒ ⇒ ⇒ 杀掉 `flock` 不释放锁**（2026-11-30 · P10-C 评审批）

`flock -x <lock> <cmd>` 会 **fork** 子进程并把锁 fd **传给它**
⇒ ⇒ ⇒ `kill` 掉 `flock` 本身 ⇒ ⇒ ⇒ **锁还在**（子进程还开着那个 fd）
⇒ ⇒ ⇒ ⇒ 而子进程（`sleep 60`）会**继续占着** ⇒ ⇒ ⇒ 后面那条
「锁空闲时必须能跑」的用例被**上一条用例的孤儿**卡住 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 失败原因跟被测代码**毫无关系**（本轮真跑才暴露）。

⇒ ⇒ ⇒ **测试里的持锁 helper 必须「不 fork」** ⇒ ⇒ ⇒ 用 Python 直接
`fcntl.flock`（进程一死 ⇒ ⇒ ⇒ fd 关闭 ⇒ ⇒ ⇒ 锁**立刻释放**）✔
⇒ ⇒ ⇒ ⇒ ⚠️ 排查「锁怎么被占着」时：`fuser -v .tmp/lane.lock` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 看**进程名**（`sh` / `sleep` ⇒ ⇒ ⇒ 就是这种孤儿）。

#### **`UV_CACHE_DIR` 指的目录被 `rm -rf` 后 ⇒ ⇒ ⇒ 非 root 用户建不出来**（2026-11-30 · P10-C 评审批）

镜像里为了「小」把 `/opt/uvcache` 删了 ⇒ ⇒ ⇒ 而 `UV_CACHE_DIR` 指着它
⇒ ⇒ ⇒ 容器里 `uv run` 启动时要**创建**这个目录 ⇒ ⇒ ⇒ `/opt` 属 root
⇒ ⇒ ⇒ 非 root 的 `pcs`（uid 10001）**建不出来** ⇒ ⇒ ⇒
`error: Failed to initialize cache at /opt/uvcache: Permission denied`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ compose 的 `migrate` / `seed` **在生产镜像里跑不起来**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （容器侧车道锁都还没轮到 ⇒ ⇒ ⇒ 就先死了）。

⇒ ⇒ ⇒ 删了还要**重建并 chown** ⇒ ⇒ ⇒ ⇒ ⇒ `mkdir -p` + `chown` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ （**空目录** ⇒ ⇒ ⇒ 镜像照样小 ✔）。

#### **残留进程会占住车道锁 ⇒ ⇒ 几天都起不来**（2026-11-23 · P10-H · T3）

真后端通道的后端（`serve_e2e_backend.sh`）**整个生命周期**都占
`pcs-backend/.tmp/lane.lock` ⇒ ⇒ **上一次会话残留的 uvicorn**
（本轮实测：活了 **3.5 天** · PID 1047487 · 占着 8001）⇒ ⇒ `compose_test_stack.sh`
/ `pytest_pg.sh` / `pytest_e2e.sh` **全部起不来**（报「另一条车道正在跑」）
⇒ ⇒ 而真后端通道**本身**照跑 ⇒ ⇒ **看起来「车道在跑」其实是「锁被僵尸占着」**。

⇒ ⇒ **每轮开工先看锁**：`fuser -v .tmp/lane.lock`（谁占着）⇒ ⇒
不是自己的就**杀掉**（残留的后端跑的是**旧代码** ⇒ ⇒ 留着更坏）。

#### **`.first()` 是位置定位 ⇒ ⇒ 页面上多一个同类型控件就静默失效**（2026-11-23 · P10-H · T1）

顶栏加了「项目切换」Select ⇒ ⇒ `page.locator('.ant-select').first()` 与
`page.locator('[role="combobox"]').first()` **点到了顶栏那个**
⇒ ⇒ 「水类 Select」那条 e2e **红**（而且红得莫名其妙：下拉里是项目名）。

⇒ ⇒ **凡是「页面上可能有多个」的控件 ⇒ ⇒ 一律指名道姓**
（`data-testid` / label / 作用域内的 locator）⇒ ⇒ **不要用 `.first()`**。
⇒ ⇒ 同一条纪律的另一个面：**单测里用 `getByTestId` 也要唯一**
（本轮 `pms-hazard` 多元素 ⇒ ⇒ `getAllByTestId` 才是对的写法）。

#### **标记只在「收集期」生效才叫车道隔离 ⇒ ⇒ `pg` 用例平时也会摸开发库**（2026-11-23 · F4-PRE · bug-2196）

`pg` 标记的用例**平时也会被默认车道收集并执行**（`addopts` 只排除 `visual`）
⇒ ⇒ 而它们的 `_pg_url()` 读 `DATABASE_URL` / `.env` ⇒ ⇒ 那是**开发库 `pcs`**
⇒ ⇒ 默认车道在开发库里**建隔离 schema + 跑整条 alembic 链**（**DDL 写**）
⇒ ⇒ ⇒ 「单测车道绝不碰开发库」**并没有真的成立**（F2-T5 的隔离只管**应用侧**）。

⇒ ⇒ 车道隔离必须挂在 **`pytest_collection_modifyitems`**（收集期）
⇒ ⇒ 判据 = 车道脚本自己导出的 `PCS_TEST_LANE` ⇒ ⇒ 默认车道把 `pg` 用例
**整批 skip** ⇒ ⇒ 「跑没跑」由车道的 fail-closed 闸保证。
⇒ ⇒ 同理：**依赖真 Redis 的用例按 fixture 名自动标 `pg`**
（`real_redis`）⇒ ⇒ 不用手写标记 ⇒ ⇒ 新增用例不会漏
（本轮：21 条 ⇒ ⇒ **PG 车道 7 → 46 passed** ⇒ ⇒ 覆盖回来了）。


### A 契约 · 权限 · 守卫

#### **角色清单手抄第二份 ⇒ ⇒ 合法用户 403**（2026-11-23 · F4-PRE · bug-2194/2195）

`GET /user-projects/me` 的角色闸**手抄**了一份 JWT 白名单（漏 `PROCESS_CONTROLLER`
/ `VIEWER`）⇒ ⇒ **合法用户 403** ⇒ ⇒ P10-H 刚落的前端项目选择器**对这两类人
直接空**。同族：批量提交端点把角色名**拼错**（`PROCESS_CONTROLLOR`）⇒ ⇒
工艺室的人 403（而 docstring 与 OpenAPI 写的都是对的 ⇒ ⇒ 是**笔误**不是收紧）。

⇒ ⇒ **角色白名单要有唯一真相源**（本仓已提为模块级常量
`app.api.v1.config.ALLOWED_ROLES`）⇒ ⇒ 「所有合法角色都能进」写成
`*ALLOWED_ROLES` ⇒ ⇒ **抄漏**从此不可能。
⇒ ⇒ **任何「角色清单」新增 ⇒ ⇒ 先问：这份清单是第几份？**
⇒ ⇒ 抄第二份 = 下一个「合法用户 403」。
⇒ ⇒ 同理：角色名**拼错**比角色名**漏写**更隐蔽 ⇒ ⇒ 拼错时**永远匹配不上**
⇒ ⇒ 而 `require_roles` 匹配不上就 403 ⇒ ⇒ 用户看到的是「没权限」不是「拼错了」。

#### 写面守卫要判「**行实际落到哪儿**」（2026-11-19 · P10-C · T3 撞出来的）

设备台账的 **sync**：请求里的 `equipment_id` 指向**我有权**的项目
⇒ ⇒ 守卫查了它 ⇒ ⇒ 通过 ⇒ ⇒ 但 `sync_from_source` 用的是
**源记录的 `project_id`** ⇒ ⇒ **写进别的项目** ⇒ ⇒ **跨项目写**
⇒ ⇒ 与 TODO-180「写面授权判 A、行落进 B」**同形**。
⇒ ⇒ 守卫必须判「**落库那一维**」（源记录的项目），不是「请求里说的那个 id」。
⇒ ⇒ bulk（批量）路径**更要逐条预检** ⇒ ⇒ 无权 ⇒ 标 failed 且**不写**。

#### **列表端点的「只返回我有权的数据」有两种实现 ⇒ 两种 mock 覆盖不同**（2026-11-19 · P10-C · T3）

① **取授权项目集合**（`list_user_projects`）⇒ ⇒ 默认 `client` fixture
**只** mock `check_user_project_access` ⇒ ⇒ **这个集合是空的** ⇒ ⇒ 默认
client 的老用例会突然变红（要补授权）。
② **SQL EXISTS 子查询**（`report_builder.visible_clause` 那套）⇒ ⇒ 纯 SQL
⇒ ⇒ 不受那个 mock 影响 ⇒ ⇒ 老用例照样绿。
⇒ ⇒ ⇒ **选哪种要想清楚「默认 client 的老用例会不会红」** ⇒ ⇒ 别把「红」
当成「我的改动坏了」⇒ ⇒ 先查是不是**守卫口径变了**（本轮真因）。

#### 一次性守卫 + 实时配置回查 = **纸门**（2026-10-31 · P9B-2R #1）

「检查一次、之后每次回查可变配置」**等价于配置可以事后改掉规则** ⇒ 守卫形同虚设。

⇒ 凡守卫判据源自**可变配置**（矩阵 / 模板 / 角色表）⇒ 必须在**动作发起时**
**冻结判据快照**进业务行（记录侧 `approval_chain_snapshot` 与交付物侧
`_steps_for_version` **同构**）。
⇒ 配套：前端同类信息**不得**用跨挂载缓存（chainCache 教训）。
⇒ 全文见 `docs/solutions/security-issues/midflight-config-rebind-defeeds-one-shot-guards.md`。


#### 「无权」与「不存在」必须**逐字同形**，否则可枚举 UUID（2026-11-09 · P9B-4 紧急批次）

**404 ≠ 403，而且 404 也要「同形」。** 跨项目访问若返回**与「不存在」不同**的
信封（不同的 `code` 或 `message`），攻击者就能靠响应差异**枚举出某个 UUID
是否存在**。

⚠️ **仓里现成的 `check_record_access_or_404` 恰好踩这个坑**：它无权时抛
`HTTPException(404, "Project not found: <id>")` ⇒ 全局 handler 渲染成
`code="HTTP_404"`；而「物流不存在」是 `code="SIM_STREAM_NOT_FOUND"` ⇒
**两个 404 的信封完全不同** ⇒ 可枚举。

⇒ 本仓的做法：service 层加 `has_project_access()`（**只回 bool**、不抛异常、
含 SYSTEM_ADMIN bypass、口径与 `check_project_access_or_404` 一致）⇒
**由调用方决定抛什么** ⇒ 调用方抛**与「不存在」逐字相同**的 `PcsError`。
⇒ 同形性不靠「两处写一样的话」，靠**同一个 helper**。

⚠️ **同形测试必须用同一个 uuid 测两次**（先「不存在」、再「存在但跨项目」）：
消息里本来就带着**请求的 id** ⇒ 拿两个**不同**的 uuid 比**测不出**同形性。

#### 守卫要判账号状态：光在**登录时**拦不够（2026-11-11 · P9B-4）

「停用」只在**登录时**拦 ⇒ 在手 token 在过期前（30 分钟）**完全不受影响**
⇒ 停用形同虚设。⇒ 每请求查一次 `users.status`（实测 P95 **0.297ms**）
⇒ 停用**立即生效**。

#### 账号有效性判在 **actor 层**，不在守卫层（2026-11-11 · P9B-4）

守卫层 join + API 层 bypass = **判定分裂两处** ⇒ 将来加第三条 bypass /
改 status 词表都会漏 ⇒ **一处判定**（`current_actor`）才全局生效
（含 SYSTEM_ADMIN bypass）。

#### 无状态 token 的吊销窗口要缩，就把它**变有状态**（2026-11-11 · P9B-4）

「30 分钟窗口」不再成立 ⇒ 变成「**两道闸**：token_version（refresh 时校验）
+ users.status（每请求校验）」⇒ ⚠️ **改行为要同步改 ADR**（代码与 ADR
**同一个 commit**）⇒ 否则文档在撒谎。

#### 角色的真值是**覆盖**，不是**合并**（2026-11-11 · P9B-4 整批评审）

`users.roles` 的真值是**当前身份** ⇒ AD 同步（`ad_sync._apply`）也是**覆盖**
⇒ 真实登录**必须同口径覆盖** ⇒ 只增不减会让「**角色降级**」永不生效 ⇒
旧角色一直留着 ⇒ 按 `users.roles` 圈人的通知逻辑会**继续找**已降级的人
（「待办里有、点进去说你不是」比没有待办更坏）。
⚠️ 「seed 行可能已带别的角色」这个理由**不成立**（`ensure_user_row` 建行就是
`roles=[]` ⇒ 非空 roles 只来自上一次真实登录/AD 同步 ⇒ 那就是权威值）。

#### 创建时的**归属**也要校验（2026-11-11 · P9B-4）

守卫保护「**已有**记录」，但「**新建时挂到别处**」是另一个洞 ⇒
`create_stream` 的 `workspace_id` 此前取自**请求体**且**从不校验归属**
⇒ 补：一律用 `project.workspace_id`（请求体的被忽略 + 标 deprecated）。

#### 守卫注册的**键 = 写入方实际写的值**（2026-11-11 · P9B-4）

键口径混用 ⇒ 守卫加在一个**永远不匹配**的查询上 ⇒ 守卫形同虚设（而且**全绿**）。
写入方写 `record.__class__.__name__` ⇒ 注册表的键**必须**是**类名**
⇒ `RECORD_TYPE_REGISTRY` 的 5 个键不是类名 ⇒ **抄不得**。

#### 注册表**别手写第二份**（2026-11-11 · P9B-4）

从 `RECORD_TYPE_REGISTRY` **派生** + `inspect(model).primary_key[0].name` 取 pk
⇒ 新增类型**自动**被守卫 ⇒ 不靠「开发者记得补」。
⚠️ 派生时要放**服务层**（api 层 import 会**循环导入**）。

#### 守卫必须**早于**一切业务门禁（2026-11-09 · P9B-4 紧急批次）

**顺序错了 ⇒ 越权用户拿到的是「业务细节」而不是「无权」。**
`POST /streams/{id}/submit` 原来先跑组成合计校验（422 + **组成百分比**）
再转移 ⇒ 跨项目用户能拿到「该物流组成合计 87.3%」⇒ **一次响应同时泄露
「存在」与「数据」**。

⇒ 守卫是**最外层**的检查：在**载荷校验**之前、在**业务门禁**之前。
（同 bug-2039：守卫写在写入之后 ⇒ 响应是 404 但行已经被改了。）

#### 「不存在」也必须走**同一个** 404，别让端点各自兜底（2026-11-10 · ce-code-review P1 #1）

守卫在「记录不存在」时**静默 return** ⇒ 端点**各有各的兜底** ⇒
`/graph`、`/downstream` 恰好抛 404（同形），`/upstream` 却返回 **200 `[]`**
⇒ 攻击者据此区分「这个 UUID 存在但不是我的」与「这个 UUID 根本不存在」
⇒ **枚举向量**（本批守卫要关的正是它）。

⇒ **守卫自己**抛那个 404，别指望端点碰巧同形。
⚠️ 同形断言必须**覆盖端点族的所有后缀**（只测 `/graph` ⇒ `/upstream` 漏网）。

#### 过滤条件要**少依赖一个维度** —— 冗余谓词 = 未来的漂移点（2026-11-10 · ce-code-review P1 #2）

端点按 `action == "RECORD_TRANSITION"` 过滤，而状态机给 PASS/REJECT 写的是
`APPROVAL_STEP_PASSED` / `APPROVAL_STEP_REJECTED` ⇒ **校对通过/驳回两行被静默吞掉**
（200 + 部分列表，**不报错**）。

⇒ 那个 `action` 谓词**没有信息量**（`detail_json.transition` 白名单**已经精确**
选中那几条）⇒ 冗余谓词 = **状态机改词表时把端点打瞎的漂移点** ⇒ **删掉**。

⚠️ **推论（更一般）**：**手抄的枚举字面量**（`"RECORD_TRANSITION"`、
`"PASS_CHECK"` …）是**第二份真相源** ⇒ 从**枚举/映射派生**。
⚠️ **推论（测试侧）**：**fixture 必须从真正的写入方派生** ⇒ 手抄一个「看起来像」的
形状 ⇒ 造出**生产中不存在的行** ⇒ 端点口径漂移时测试**照样绿**
（= `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md` 那条）。

#### 身份**不许静默替换**（2026-11-10 · ce-code-review P2 #10）

「按 `user_id` 找不到 ⇒ 按 `username` 兜底」返回的那行可能 `user_id` 与请求方
**完全不同** ⇒ 授权落在**请求方的 token 根本不认**的身份上 ⇒
创建者访问不到自己刚建的项目 + **另一个账号**被授了权。

⇒ **只认 `user_id`**；username 被别人占着 ⇒ **显式报错**（409，指名道姓）
⇒ 绝不静默返回一个「不是请求方」的身份。

#### 要签署的东西**必须有版本行**（2026-10-26，P9A-DLV-011：bug-2055 / bug-2058）

**「绑了矩阵」≠「矩阵生效」。** 变更单绑了 3 级矩阵，却**没有版本行** ⇒
`sign_step` 要 `version_id` ⇒ 它**永远进不了签署流程** ⇒ 审批只能走一个
「不查矩阵、不查角色」的直批方法 ⇒ **矩阵是装饰品**，而且没人发现
（测试全绿，因为矩阵确实被绑上了）。

⇒ **凡是要走签署流程的对象（交付物 / 变更单 / 任何要「谁签、谁先签」的东西），
必须有 `DeliverableVersion` 行**；审批入口必须是**签署流程的终点**
（`sign_step` 最后一步），而不是另一个能绕过矩阵的端点。
⇒ 自查：**「谁该签这一步」这个问题的答案在哪一行里？** 找不到 ⇒ 矩阵没生效。

#### 鉴权必须在**写之前**，且断言「响应 404」不等于「没被改」（2026-10-20，bug-2039）

**守卫的位置比守卫的存在更隐蔽。** 实测（bug-2039）：`filtration`/`flare`/`psychro`
三个 PATCH 的顺序是 `require_roles → 保存 → check_project_access_or_404` ——
鉴权写在保存**之后**，而 service 取记录时**不带 project_id** ⇒ 保存那一步零隔离
⇒ 无权用户改到**别人项目**的行，鉴权只把**响应**变成 404。`cool_tower` DELETE
更糟：**根本没有守卫**（service 传 `project_id=None`）。

⇒ **新写端点时**：任何 `check_project_access_or_404` / `check_record_access_or_404`
必须在第一次 `await session.commit()`（或任何 setattr 落库）**之前**。
⇒ **顺序不能只看本文件**：守卫正确但**排在** 409/404 之后 ⇒ 它仍然漏。
⇒ **写守卫测试时**：断言**响应状态码不够** —— 旧顺序下响应**也是** 404 ⇒
那样的测试在新代码上照样绿（假绿）。关键断言是**「行没变」**
（`db_session.refresh(row)` 后比对业务字段）。
⇒ 用例里的并发基线（`expected_hash`）要取**有效值**，否则请求在 409 就短路了，
根本走不到「保存」那一步 ⇒ 又是一条测不到写入的假绿。
⇒ 新写路由测试前先确认 **URL 前缀与 router 的 `prefix` 一致**（本轮写错过，
404 发生在**路由层** ⇒ 断言全绿却什么都没测）。

#### Auth hardening 模式（2026-09-18）

- **JWT decode 必传 `options={"require": [...]}`**：默认 PyJWT 不强制必填 claim。
  必传 `["exp", "iat", "sub"]` 至少这三项（与 create_*_token 实际写入对齐）。
  `MissingRequiredClaimError` 是 `PyJWTError` 子类，已被现有 `except jwt.PyJWTError` 自动捕获。
- **Refresh token 必须 JTI + rotation**：每次 `create_refresh_token` 写 `jti=uuid4()`；
  进程内 `_REVOKED_JTIS: set[str]` in-memory 即可，redis 单节点场景避免额外依赖。
  refresh 端点：检查 `is_jti_revoked` → 撤销旧 JTI → 返回新 access + 新 refresh。
  `RefreshResponse` 必须含 `refresh_token`，前端无需另存。
- **Logout 真正生效需要接 refresh_token**：旧实现 `return None` 是 no-op，
  与 refresh 不轮换配套下 logout 名存实亡。
  `LogoutRequest` 接收可选 `refresh_token` 字段，无 body / 伪造 / access 三场景
  全部幂等 204（防侧信道：不通过响应区分 token 状态）。
- **LDAP DN 必须 RFC 4514 §2.4 转义**：`_sanitize_dn_component(value)` 处理
  `\` `"` `#` `+` `,` `;` `<` `=` `>` 和 NUL。
  NUL 特殊：先跑单字符转表（NUL 不在表中保持原样），再单独 `replace("\x00", "\\00")`，
  否则 pre-replace 后反斜杠会被转义二次翻倍成 `\\\\00`。
  测试覆盖：parametrize 10 字符 + 集成（username=`alice,ou=admin` 注入 RDN 边界）。

#### 事件必须带前值快照（不可逆操作的第一原则）

- 任何会**覆盖**既有值的操作，payload 必须同时带 `before` 与 `after`。
  值一旦被覆盖，旧值就**永久丢失**，后续无法回溯补齐。
- 写 `emit_event('x_replaces_y', diff=...)` 这类只传 diff 的接口 =
  给未来埋一颗不可撤销的地雷。**多一个 dict key 的边际成本近零**。
- 幂等键（`event_id`）在反向事件里应**复用原事件 id** → 天然幂等，
  不需要另设计反向去重机制。
- 缺 `before` 的历史事件应**明确报"不可逆"**，不静默跳过 ——
  假装回滚成功比回滚失败更危险。

#### 可见性是**唯一判据**（2026-11-19 · P10-G · TODO-192 #5 / #10 / TODO-190）

- 「我能不能看它」只该有**一份**规则（这里是 `visible_clause`）
  ⇒ ⇒ **列表 / 详情 / 作废三处共用** ⇒ ⇒ 三处**不会漂**。
- ⚠️ **派生规则不要再写一遍**：「草稿只有创建人看得见」「项目级要有项目授权」
  「`CREATOR_ONLY` 只有创建人看得见」⇒ ⇒ 这些**都是**可见性的推论
  ⇒ ⇒ 另写一份 Python 判定 ⇒ ⇒ 迟早与 SQL 那份漂。
- 落地形态：`select(...).where(def_id == x).where(visible_clause(me, roles))`
  ⇒ ⇒ **「不可见」与「不存在」逐字同形**（都是 404）⇒ ⇒ 不泄露存在性。

#### 端点的**一刀切角色闸**会堵死「自救通道」（2026-11-19 · P10-G · TODO-190）

- 端点层 `require_roles(PUBLISH_ROLES)` ⇒ ⇒ **创建人（哪怕只是 DESIGNER）
  连自己的草稿都删不掉** ⇒ ⇒ 与「保留创建人自救通道」**直接冲突**
  ⇒ ⇒ ⇒ 「没人能删草稿」的死角。
- ⇒ ⇒ 角色闸必须**按状态分档**（PUBLISHED 要审核角色 · DRAFT 只要创建人）
  ⇒ ⇒ ⇒ 只有 **service 层知道状态** ⇒ ⇒ ⇒ 角色闸**得挪进 service**。
- ⚠️ 挪进去之后**枚举风险要重算**：判据顺序 = **先可见性（不可见 ⇒ 404）
  → 再角色（403）** ⇒ ⇒ **看得见**的行才有资格收到 403
  ⇒ ⇒ ⇒ 不泄露「这个 id 存在」。


### B 数据 · 迁移 · 事务

#### 聚合要**有上限** + **最新的在前**（2026-11-11 · P9B-4 整批评审）

`data_lineage` **只增不删**（每次重算一行）⇒ 「查所有以该物流为源的行」**无界增长**
⇒ 端点的 `max_depth`（1..50）在「没有遍历」的入口下要**当条数上限用** ⇒
超限时截掉**最旧**的（⇒ 排序用 `occurred_at DESC` ⇒ 用户先看到最近的产出）。
⚠️ 排序要带**兜底键**（同一时刻的多行 ⇒ 顺序确定 ⇒ 可重复）。

#### 访问检查要**早于加锁**，且兜底**必须回滚**（2026-11-10 · ce-code-review P1 #3）

守卫（一条 DB 查询）挂在 `SELECT ... FOR UPDATE` **之后** ⇒ 它一抛错 ⇒
异常冒到批次兜底 ⇒ 兜底只返回失败项而**没人回滚** ⇒ 事务 aborted ⇒
**后面每一条都失败**（D2「一条失败不影响其他」被打破）+ 行锁一直持有；
且守卫拒绝**之前**已经锁住了**别人项目**的行（锁序侧信道）。

⇒ **非加锁**读出归属 → 访问检查 → 再加锁做正事；且**任何**兜底都要
`await db.rollback()`（不只是「转移失败」那条路径）。
⚠️ **测试要造真的 DB 级失败**（flush 失败）—— 抛 Python 异常**不会**让事务 abort
⇒ 那种测试**旧代码也绿** = 假绿。

#### get-or-create（SELECT 见空 → INSERT）必须**在 savepoint 里**（2026-11-10 · ce-code-review P2 #11）

两个并发请求都「SELECT-见空」⇒ 都 INSERT ⇒ 输家撞唯一约束。
⚠️ **savepoint 之外的 INSERT 撞约束会中止整个事务** ⇒ 调用方（`POST /projects`）
的项目 INSERT 与本插入同事务 ⇒ **整体回滚** ⇒ 偶发 500 + 项目建不出来。

⇒ 配方（`docs/solutions/database-issues/get-or-create-default-row-race-savepoint-reread.md`）：
`db.add()` 移进 `async with db.begin_nested():` **之内**；撞 `IntegrityError`
⇒ **重读赢家并原样返回**（**只读不写** —— 绝不把赢家的列改回自己的版本）。

#### 布尔**不是**数字（2026-11-04，bug-2137）

`int(True) == 1`（bool 是 int 的子类）⇒ 系统参数里存了 `true` ⇒ 上限**静默变成 1**
⇒ 批量提交 2 条被 422 拒，而参数页**显示「true」** ⇒ 用户看不懂。

⚠️ **不能靠 `int()` 抛异常兜** —— `int(True)` **不抛** ⇒ `except (TypeError,
ValueError)` 完全接不住 ⇒ 必须**在 `int()` 之前**先 `isinstance(raw, bool)`
显式排除。

⇒ 自查：**这个值可能来自 JSONB 吗？**（系统参数、JSON 字段、API 载荷）
⇒ 可能是 ⇒ **所有 `int()` / `float()` 之前先排 bool**。
⇒ 同族：字符串 `"100"` 与数字 `100` 混在 JSONB 里 ⇒ 一律 `isinstance` 收窄，
不要靠转换函数的异常。

#### 列表型入参要有**硬上限**（2026-11-04，bug-2140）

上限若是**动态**的（系统参数，管理员可改）⇒ 请求体本身**没有**上界 ⇒
服务端先把整个列表**反序列化完**再比上限 ⇒ **校验发生在成本之后**。
⇒ 请求体层加 `Field(max_length=…)` ⇒ Pydantic **逐个追加时**就停 ⇒
连反序列化都省了；服务端的动态上限与硬上限**取小**。

#### 加锁读**之前**读过同一实体 ⇒ 行锁读到**过期**状态（2026-11-03，P9B-3 评审 C-1 / bug-2122）

**「SELECT ... FOR UPDATE 发了」≠「读到的是锁住的那一行」。** SQLAlchemy 的
查询**默认不覆盖** session 里已加载实体的属性（`populate_existing=False`）⇒
只要**在加锁读之前**碰过同一个 PK（哪怕只是 `db.get` 读一个字段做校验），
实体就进了 identity map ⇒ 随后的加锁 select **不刷新**它 ⇒ 并发转移读到
**过期状态** ⇒ 转移被放行 ⇒ **行锁形同虚设**（实测：并发两次提交校对
**两次都 200**）。

⚠️ 这是**加锁读之后加的前置校验**引入的回归（加锁 select 是首次加载时
一切正常）⇒ 「加了个只读校验」看着无害。

⇒ **凡是用 `with_for_update()` 的 select，都必须加
`.execution_options(populate_existing=True)`** —— 加锁读的**目的**就是读
「锁住的那一行」⇒ 那行**永远赢**。
⇒ 自查：**这次加锁之前，这个 session 碰过这个 PK 吗？** 碰过 ⇒ 必须
`populate_existing`。
⇒ 回归测试可**不依赖真并发**：「同 session 预读 + 另一个事务改库」复现**同一
形态**的陈旧读（成因是 identity map，与方言无关 ⇒ SQLite 也能测）。

#### 关联走**表**，不走字符串（2026-10-26，P9A-DLV-011：bug-2057）

变更单与记录的关联只存在 `deliverables.scope_value` 的
`"CHANGE_NOTICE:{表名}:{id}"` 字符串里 ⇒ 「关掉这条记录」只能解析字符串 ⇒
格式一变就静默失效。

⇒ **多态关联（对象 ↔ 对象）要一张专门的关联表**（ADR-0008 已经指明
`deliverable_record_bindings` 替代 `change_notice_record_bindings`，本仓却
只留了字符串）。⇒ 字符串**只能**当「scope / 展示」用，不能当**关联**用；
两者并存时用**守卫测试**钉住一致。

#### 迁移里不要用 ORM 实体查整表（2026-10-21，bug-2041）

`select(ORM实体)` 会带上 **ORM 声明的全部列** ⇒ **ORM 后来加的列**会让**早就写好
的迁移**在**全新库**上炸（`UndefinedColumn`）—— 而 dev 库在迁移写好之前就应用过
它 ⇒ **天然免疫** ⇒ 本地全绿、CI（全新库）全红。
⇒ 迁移里要读表 ⇒ 按**此刻 DB 实际存在的列**裁剪 SELECT（`defer` 缺列），
**不要**写死「排除某个列」（下一个迁移再加一列就原地复发）。
⇒ ⚠️ CI 的 `api-drift` job 是**全新库** ⇒ 它是这类漂移的**唯一探测器** ⇒
改迁移后**必须**在全新库上验（本机无建库权限时用**隔离 schema**：
`options=-csearch_path=<schema>` + `alembic upgrade head`）。

#### 数据库/迁移

- 真库测试第二个起需 `_reset_async_engine` autouse fixture（单例引擎跨 event loop 炸）。
- 外科切割已提交代码后必复跑依赖测试；commit 自持性靠 worktree 验证。
- **写 migration 前必跑 SQLAlchemy reflection** 校核实际 schema（`Model.__table__.columns/constraints` 是 ground truth）。⚠️ **加列前先列一遍既有列名** —— `op.add_column` 撞名 ⇒ PG 直接 `column already exists`（2026-11-12 · P10-A：`ai_audit_log` 16 列 ⇒ 加 8 列不撞）。⚠️ 顺带看**有没有语义重叠的既有列**（那批发现既有 `occurred_at` + SPEC 想要的 `timestamp` ⇒ **复用**既有的，不新增 ⇒ 两个时间列以后没人知道该读哪个）。
- ORM `__table_args__` 必须含 `CheckConstraint` 同步 DB 约束（跨 dialect 不丢）。
- ⚠️ **迁移必须「真跑一次」⇒ ⇒ ⇒ 静态断言 + `alembic check` 都看不见「用了 alembic 不存在的 API」**（2026-12-08 · 批 I · `p10_012` · bug-2301）：`p10_012` 写了 `op.Column(...)` ⇒ ⇒ ⇒ **`op` 上没有 `Column`**（列构造器是 **`sa.Column`**）⇒ ⇒ ⇒ **四个真库 `upgrade head` 全炸 AttributeError** ⇒ ⇒ ⇒ 而**单测全绿**（内存 SQLite 从 ORM metadata 建表 ⇒ **不碰迁移**）⇒ ⇒ ⇒ 且本仓对这条迁移的断言**全是静态的**（读源码 / 走 AST）⇒ ⇒ ⇒ **AST 看不见「调用了一个不存在的 API」** ⇒ ⇒ ⇒ **修法**：给迁移加一条**运行时**棘轮（`upgrade()` / `downgrade()` **真跑一遍** · 用假 `op` 录参数 ⇒ 任何不存在的 API 都在**调用那一刻**抛）⇒ ⇒ ⇒ **别只写静态断言**：静态断言抓「写错名字」，运行时断言抓「调不存在的 API」。
- ⚠️ **「写而不读」的死配置一旦接上消费者 ⇒ ⇒ ⇒ 必须先迁移清掉旧值**（2026-12-08 · 批 I · TODO-255）：`projects.version_sequence_allowed_purposes` 存的是**旧词表**（`DRAFT`/`PUBLISHED`/`CHANGE_NOTICE` · **不在 13 值里**）⇒ ⇒ ⇒ 批 I 让这一列**开始有消费者**（不在列表里 ⇒ 409）⇒ ⇒ ⇒ **不先订正 ⇒ 所有历史项目的每一次签发全被拒** ⇒ ⇒ ⇒ 处置 = 迁移把含旧值的行**整体置 NULL**（= 不限制）⇒ ⇒ ⇒ **不是逐元素过滤**（那会留下「看起来合法、其实语义不对」的残值）⇒ ⇒ ⇒ 通用形态：**配置列从「没人读」变成「有人读」的那一批 ⇒ 先查它有没有历史值 ⇒ 有 ⇒ 先迁移**。
- Pydantic schema 字段重复（Create+Update）→ Edit fail "Found 2 matches"，先 `grep -n` 再附上下文 unique。
- **单测不读迁移，别把 `alembic upgrade head` 当测试前置**（2026-10-06 实测证伪）：`conftest.db_engine` 建 `sqlite+aiosqlite:///:memory:` 并用 `SA_Base.metadata.create_all` 从 ORM 建表，`.env` 指向 `pcs`、无 `pcs_test`、无 `.env.test`。CLAUDE.md「测试前检查」原「先对 pcs_test 跑 upgrade head」一条已于同日改写为三段式。
- **⚠️ 漂移盲区：缺表会红（可见），漂移会绿（不可见）**。迁移改 schema 而 ORM 未跟随时单测全绿、真库炸，无自动化能抓（见 Key Learnings `bug-137`）。改 `alembic/versions/*` 后必跑 `uv run alembic check` 并手动核对 ORM 列。**该守门有三个会让人误判的读法，见 CLAUDE.md「测试前检查」**：① DB revision 落后 code head 时它直接拒跑，那是检查失败不是通过；② 退出码 **255** 不是 1（`check_migration_idempotency.py` 才用 1）；③ **2026-10-07 起 exit 0 是真实状态**（43 条已全清），所以 exit 255 一律是真缺陷，不必再对「已裁决残留」做豁免。
- **`alembic check` 的 `remove_constraint` 字面意思与正确处置恰好相反**（bug-147，43 条里 39 条）。它读作「DB 多余、ORM 要删」，实测那 39 条全是「**DB 有安全网、ORM 漏声明**」—— 照字面删会把 DB 保护删掉。补 ORM `__table_args__` 即可，零迁移成本。
- **alembic 按**名字**匹配 CHECK 约束，不比对表达式**（bug-147 实测）。ORM 侧可以写可读表达式，不必抄 PG 的 cast 语法 —— 这解锁了全部 28 条 CHECK 的补齐。
- **ORM 里写 `ForeignKey(..., use_alter=True)` 不会自己生成迁移**（bug-146）。`use_alter` 的语义是「由一条 `ALTER TABLE ADD CONSTRAINT` 迁移单独创建」。写了这行就必须有人补那条迁移，否则 DB 上压根没这个约束 —— `projects` 曾整表零外键。
- **⚠️ 断言内存对象的假 DB 测试，结构上观察不到 DB 层约束**（bug-145，2026-10-07 用户纠正）。`_FakeSession` / `_FakeDeliverable` + `assert db.added` 只证明对象被构造出来，**NOT NULL / FK / CHECK 一个都测不到**。写「这个 service 能落库」的测试必须打真 session（内存 SQLite 也行）—— 那 5 个测试把 `create_change_notice` 写死 `matrix_id=None` 的 NOT NULL 违例全放过了。
- **写入审计/日志的值要在**写入边界**截断**（2026-11-12 · P10-A 评审 H-1 · bug-2160）：
  客户端可控的字段（`X-Request-ID` 头、请求路径…）**可以超长** ⇒ PG 的
  `varchar(n)` **严格执行** ⇒ 超长 ⇒ `22001 string_data_right_truncation`
  ⇒ 落到兜底的 `except Exception` ⇒ **整行被静默丢弃** ⇒ 请求照常返回，
  调用方毫无感知 ⇒ **审计表对「用超长头探测」完全失明**。
  ⇒ 在**写库那一层**（不是产生值那一层）按列宽截断。
  ⚠️ **单测抓不到**：单测跑内存 SQLite，**SQLite 不强制 VARCHAR 长度**。
- **判某个服务/组件「有没有测试」不要用顶层 `ls tests/`** —— 子目录（`tests/services/`、`tests/models/`）里可能有。bug-145 原记录就因为这个把「有 5 个测试」误记成「无任何测试」。

- **手写 `op.create_table` 必查两件事**（bug-143/144，均为**静默**失败）：
  ① **mixin 继承的列有没有漏** —— `UserProject(TimestampMixin, Base)` 的 `created_by` 等三列
  在类体里一个都看不到，按类体抄写必然漏（那次漏 `created_by`，真库 INSERT 报 `UndefinedColumn`）；
  注释里写「Timestamps from TimestampMixin」不算核对，它只列出作者注意到的列。
  ② **外键是不是写成了裸 `sa.ForeignKey(...)` 位置参数** —— `op.create_table(*args)` 只收
  `Column`/`Constraint`，裸 `ForeignKey` 被**静默丢弃、不报错**。正确写法是嵌进列：
  `sa.Column("user_id", UUID(...), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)`。
  那次 4 条 FK 一条没建出来，而 `user_projects` 是 BLOCKER-3 IDOR 守卫读的表。
  约束名另须从 `NAMING_CONVENTION` 推导，名字对不上 `alembic check` 照样报漂移。
- **PG 写 FK 用 `op.create_foreign_key`，别手写 `REFERENCES users.user_id`**（2026-10-07 实测）：
  未加引号的两段式报 `InvalidSchemaName: schema "users" does not exist` —— 表明明存在，错误
  信息却指向 schema；函数式 `REFERENCES users(user_id)` 与加引号式均正常。
  （该结论在开发库 PG 18.6 复现，compose 声明的是 16-alpine，跨版本未验。）
- **判「某组件/能力是否已交付」不能只搜计划里的那个文件名**：计划名与最终组件名不一致是常态（`LineagePanel`→`LineageGraph`、`ChangeNotification`→`NotificationCenter` 的「变更」分类）。**按 SPEC 章节号找，再落到实现**（2026-10-07 只搜文件名，把已交付的 NotificationCenter 误判成未做，差点重写一个重复组件）。
- **别拿「迁移里加了 guard」当保护已生效**：约束类 op 的存在性标志传进去不报错却被 `**kw`
  吞掉（`create_unique_constraint`/`create_check_constraint` 在 alembic 1.19.1 无该形参），比不加
  更危险。迁移期结构检查统一放 `scripts/check_migration_idempotency.py` —— 它已用 AST 遍历
  `ast.Call` 且对 `op.create_table` 特判，加新检查边际成本最低。

#### 数据完整性：缺数据就留空，不编造

- **来源表里没有的实测/设计值一律留空，不推算、不套标准值、不取邻近行**（2026-10-06，示例加氢
  真实数据验收）。`LOW_TEMP_ITEMS` 判空是因为 `机泵选型` 与工艺 XLS 里都无低温余热项，
  不是因为「不重要」。缺值走既有 UNVERDICTABLE / 需重算 档，不走「填个合理默认」。
- **XLS 里的自相矛盾/坏值当发现报，不静默修正**：氮气 MJ 列与 kg标油/m³ 口径打架、
  数量列前后不一致、`#DIV/0!` 单元格 —— 一律登记为待工艺室确认，由人裁决，不代填。
  设备级坏值（如 132-P-105A/B/C/D 电机与轴功相差 111.7 倍）进 `PUMP_DESIGN_EXCLUDED`
  显式排除并记原因，不删数据也不参与回填。

#### 折标系数改动前必跑一致性审计（bug-135/136, 2026-10-05）

- **跑** `uv run python scripts/p7_open_016_config_conformance_audit.py` ——
  逐行对 GB 30251-2024 附录A 表A.1（26 行 PCS 系数 vs 标准 34 行），别凭印象说"一致"。
  该脚本直接 import T0 seed 的 `R1_SIGNED_ENERGY_CONVERSION`，不复制数值。
- **已查出 2 处不一致**（当时 PCS 未自查）：
  除盐水/凝汽机凝结水 1.04 vs 标准 1.0（+4%，两份标准全文均无 1.04，来源不明）；
  LOW_TEMP_HEAT 硬编码 0.0341 vs 标准 0.012（+184%），且 0.0341 是 GB/T 2589
  表A.2「热力(当量值) 0.03412 **kgce/MJ**」，把 kg标煤/MJ 当 kg标油/MJ 用，量纲错。
- **CONFIG 查表静默 fallback 是惯犯**：`_compute_totals` 一律
  `factors.get(X, 硬编码默认值)` —— CONFIG 缺行时不报错，直接用错值。
  新增能源类别时**必须同时加 CONFIG 行**，否则永远吃 fallback。
- **不擅自改折标系数**：发现不一致先记账 + 审计常态化检出，工艺室裁决后再改
  （同「不得为了让验收变绿而修改 PCS 折标系数」）。

#### ORM 声明 ≠ 真实库 schema（bug-137, 2026-10-05）

- **测试全绿不能证明 schema 对**。测试用 in-memory SQLite
  `Base.metadata.create_all` —— **从 ORM 模型建表**，所以 ORM 声明了但
  没有任何 migration 创建的列，测试照样全绿。真实库却查不到。
  `config_energy_conversion_factors` 就是这么烂了：4 个 R1 分类列从未迁移 +
  R0 的 `UNIQUE(energy_type)` 从没 drop → 真实库 0 行，26 行 R1 机制只在测试里成立。
- **ORM `__table_args__` 改了 ≠ 老库会跟着变**。改 UniqueConstraint/Index/列
  必须**同时写 alembic migration**。查历史：`p7_open_010_r1_classification_fields.py`
  名字像是做分类字段迁移的，实际只碰了另外 3 张表 —— 名字骗人，要看内容。
- **改 schema 后必查真实库**：查一个真实 DB 的 `information_schema.columns` +
  `alembic_version`，别信测试。**注**（2026-10-06 更正）：原文此处要求「pcs_test 灌完
  先 upgrade head 再跑 schema 敏感测试」——已证伪，本仓库无 `pcs_test`，单测走内存
  SQLite 不读迁移，详见 `## Do-Not-Repeat` 的「数据库/迁移」节与 CLAUDE.md「测试前检查」。
- **PG 的 UNIQUE 遇 NULL 失效**：`UNIQUE(a, b, c)` 里 b/c 为 NULL 时，
  NULL 互不相等 → 重复行照插。`ON CONFLICT DO NOTHING`（不带 conflict target）
  也因此不生效。实测插出 7 行重复。要真约束需 PG 15+ `NULLS NOT DISTINCT`
  （本机 18.6 支持）或 COALESCE 表达式索引。
- **同名 energy_type 撞车**：用 `toe_factor` 之类数值列当行匹配键不安全 ——
  除盐水与凝汽机凝结水都是 1.0，我据此 UPDATE 时把一行改错了。按 id 修。

#### Do-Not-Repeat: 主键列名不能靠猜（2026-10-26，bug-2081）

`getattr(record, "record_id", None)` 只在**部分表**成立（`relief_results` 叫
`relief_id`、`streams` 叫 `stream_id`…）⇒ 在别的表上**恒为 None** ⇒ 查询静默
返回空 ⇒ 后续逻辑**空转**而不报错。

⇒ **按 mapper 取**（`inspect(cls).primary_key[0]`），或**由调用方传入**
（它就是 `db.get(table, pk)` 用的那个主键）。
⚠️ 「静默返回空 ⇒ 后续空转」比「直接报错」更贵：它把 bug 伪装成「数据本来就没有」。

#### Do-Not-Repeat: 子类的默认属性要用 `type(self).*`（2026-10-26，bug-2079）

让 `PcsError` 的 service 变体**继承** core 变体时，若在 `__init__` 里写死
`code="PCS_ERROR"` / `status=500`，**所有子类**（`MassIterationNotConvergedError`
等 100+ 个）都退化成父类的值 ⇒ 实测 **124 个既有用例同时红**。

⇒ 子类的默认取 **`type(self).code` / `type(self).status`**（类属性可被子类覆盖）。

#### Do-Not-Repeat: 从审计流水反推「执行者」要取**最后**一条（2026-11-02，P9B-2F）

「某条记录**当前这一轮**的提交人是谁」—— 从 `audit_logs` 反推时，流水里
**可能有多条**同类事件（「送审 → 驳回 → 再送审」⇒ 两条 `SUBMIT_FOR_CHECK`）
⇒ **当前轮次 = 最后一条**。

⚠️ 取第一条 ⇒ 拿**上一轮**的人当判据 ⇒ **本轮的人就能自己做自己的审批人**
⇒ 而这类「用事件流水反推当前状态」的逻辑**只在异常/兼容路径上出现**
（正常路径有更可靠的字段，比如快照里的 `submitted_by`）⇒ **正常路径测不到
⇒ 只有专门构造那条路径才暴露**。

⇒ 反推类逻辑一律：**按时间排序 → 取最后一条**，并**显式**写一条测试
（构造多轮 + 把时间戳**显式**设成不同值 ⇒ 测试确定性不依赖时钟分辨率）。
⚠️ SQLite 的 `CURRENT_TIMESTAMP` 只到**秒** ⇒ 并列时按返回顺序取最后
（等价于插入顺序）；PG 的 `func.now()` 是事务时间戳（微秒）⇒ 不会并列。

#### Do-Not-Repeat: 「失败即回滚」不只在**异常**路径上 —— flush 之后、commit 之前的失败会**污染下一条**（2026-11-03，P9B-3b）

**形状**：一批操作里每条各自 commit（⇒ 部分成功语义）⇒
某条在 **flush 之后、commit 之前**失败（最现实：**审计写失败**）⇒
那条的状态**已经写进当前事务**（未提交）⇒
若那条的失败路径**只把异常转成失败项、没人回滚** ⇒
**下一条处理成功时它的 `db.commit()` 会把上一条的脏写一起提交掉**
⇒ **响应说失败、DB 里却是成功态**（且没有审计 —— 审计正是失败的原因）。

⇒ **失败路径必须显式 `await db.rollback()`**（每条自成事务 ⇒ 只回滚这条）。
⇒ **并且**：commit 之后还有失败点（如 `db.refresh`）⇒ 数据**已经落库**
⇒ 回滚后要**读回真实状态**再决定报成功还是报失败 ⇒
「报失败」和「报成功」都可能撒谎，**读回真实状态**才不撒谎。
⚠️ 判据要可靠：只有当「本次转移前**不是**目标态」时，「现在**是**目标态」
才**必然**意味着这次转移真的提交了（幂等命中要在此之前就返回）。

⚠️ **写这类测试时**：被测实体在回滚后**已过期** ⇒ 读它的属性会触发
**同步 lazy-load** ⇒ `MissingGreenlet` ⇒ ①先把 id 存下来，
②断言用**直接 SELECT 那一列**（不查实体）。

#### Do-Not-Repeat: 拿到 `SELECT ... FOR UPDATE` 的路径，**每一条提前返回都要结束事务**（2026-11-03，P9B-3b）

**形状**：一个函数用 `SELECT ... FOR UPDATE` 读数据（拿**行锁**），
然后有若干条「**提前返回**」路径（幂等命中 / 校验拒 / 预演）
——**它们不写任何东西，于是「既不 commit 也不 rollback」**。

⚠️ **PG 的行锁只在 COMMIT/ROLLBACK 时释放** ⇒ 那条的行锁**一直持有**，
直到**后面某一条**的 commit 顺带释放它 ⇒ **锁跨条目累积**
⇒ 同一时刻持多把行锁 ⇒ 两个**顺序相反**的并发批次 ⇒ 死锁环。

⇒ **判据**：任何函数只要**可能**提前返回，**且**它读过 `FOR UPDATE`，
就必须在**每一条**提前返回前**结束事务**。
（**测不出来的那一半**：SQLite 把 `FOR UPDATE` 编译掉 ⇒ 单测里测不到锁本身
⇒ 要断言**可观测的等价物**（`db.in_transaction()` 为 False），
并另写一条 **PG 车道**的真并发用例。）

#### Do-Not-Repeat: `db.rollback()` 会 SQLAlchemy **无条件 expire 掉 session 里所有实体**（2026-11-03，P9B-3b）

`Session.rollback()` ⇒ **所有**已加载实体的属性**全部过期**
⇒ 之后读它会触发**同步 lazy-load** ⇒ async 上下文里炸 **`MissingGreenlet`**。

⇒ **只读事务**要结束时，用 **`commit()`** 而不是 `rollback()`：
两者数据上等价（都没东西可提交），但本仓 session 工厂
（生产 `app/db/session.py` + `tests/conftest.py`）都是 **`expire_on_commit=False`**
⇒ `commit()` **不 expire 任何实体** ⇒ 调用方无感。
⚠️ 前提：该事务**确实只含读** ⇒ 若将来有人在那个事务里加了写，
`commit()` 会把它提交掉 ⇒ **那时必须改回 `rollback()`**。

#### Do-Not-Repeat: 聚合/计数查询**必须自带 `project_id` 谓词**，不能指望写入方（2026-11-11 · Q7 裁决 ①）

`reference_count`（物流「引用 📎×N」）原先只有 `id IN (...)` 谓词 ⇒
**别的项目**的引用会被计进本项目。

⚠️ **DB 层允许跨项目引用** —— `streams.upstream_stream_id` 只是 FK 到
`streams.stream_id`，**没有 project 约束** ⇒ 能不能同项目**只有 service 层知道**
⇒ **计数不能继承写入方的保证**，过滤必须**落在查询上**。

⇒ **做法**：`project_id` 做成**必填关键字参数**（**不给默认值** ⇒ 忘传
**编译期**就红，而不是运行时悄悄少一个维度）。

⚠️ **推论（更普适）**：任何「按某列分组统计引用数」的查询，若该表**有**
`project_id` ⇒ 一律**同时带 `project_id` 谓词**；项目守卫在本仓是**严口径**
（跨项目 ⇒ 404 与「不存在」**逐字同形**）⇒ 计数/统计这里也要**同口径**。


### C 测试 · 守门 · 假绿

#### 三种「车道恒绿」的形态（2026-11-17 · ce-code-review of P10-B）

1. **命令式 `pytest.xfail()` 在用例顶层** ⇒ **中止整条用例** ⇒ 后续断言**从不执行**
   ⇒ ⇒ 修好被 xfail 的那个 bug 后，车道**照样全绿** ⇒ 「修复」是空操作
   ⇒ ⇒ xfail 只能挂在**那一条断言**上。
2. **断言恒真式**：`#root` 存在（静态 div）· 两个请求的**状态码相同**（403==403，
   而项目守卫那一支**从未被执行**）⇒ ⇒ 删掉被测的守卫照样绿
   ⇒ ⇒ 断言要落在**被测分支真的会被执行到**的地方（先证明分支可达）。
3. **断错对象**：断言的是**内置默认数据**（内置矩阵）而不是**种子那张** ⇒
   ⇒ 种子没灌也绿 ⇒ ⇒ 断的必须是**本次交付的那个对象**（从种子常量派生，别手抄）。

⇒ **通用判据**：任何「守卫/回归测试」，先问「**把被测的那段代码删掉，它会红吗？**」
⇒ 不红 ⇒ 这个测试**证明不了任何事**（ce-code-review 的「变异实测」同形）。

#### 测试 client 把守卫 mock 成永远 True ⇒ 守卫缺陷**单测抓不到**（2026-11-09）

`tests/conftest.py` 的 `client` fixture 把 `check_user_project_access` mock 成
永远 True ⇒ 任何「端点缺项目守卫」的缺陷在它上面都是**空断言**（守卫压根没跑）。

⇒ **守卫测试必须用 `strict_client`**（本仓新增，**不** mock 守卫）。

⚠️ **坑（差点踩）**：`client` 的 monkeypatch 是**函数级**的 ⇒ 同一个测试里既
请求 `client` 又请求 `strict_client` ⇒ `client` 的 patch 可能在
`strict_client` **之后**生效 ⇒ 只在 fixture 建立时还原守卫**留有窗口** ⇒
守卫测试**静默假绿**。⇒ `strict_client` 在**每次请求前**还原守卫。

⚠️ **推论**：守卫测试的种子数据**不要**用 `client` 建（用 ORM 直造）——
否则同一个测试里两套 client 混用 ⇒ 又是那个窗口。

⚠️ **批 S2m 已改口径（2026-12-11 · 路线 D）**：默认 `client` **不再** mock 守卫
⇒ ⇒ ⇒ 它**真跑守卫**，无权时**自动补一条 `UserProject`**（`DESIGNER` · 不 commit
⇒ ⇒ ⇒ savepoint 内 INSERT · **已有行（含 revoked）不动**）
⇒ ⇒ ⇒ ⇒ ⇒ **所以「默认 client 下断言无权 ⇒ 404」现在会假绿**
⇒ ⇒ ⇒ ⇒ ⇒ 守卫类断言**一律**用 `strict_client` 或 `no_auto_grant` opt-out。
⇒ ⇒ ⇒ ⚠️ **测试替身不得比被测对象更宽松** —— 替身比真家伙松 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 它把被测的洞**藏起来**，且藏得**比 mock 更可信**（因为它「看起来在跑」）。
⇒ ⇒ ⇒ 细节见 `docs/solutions/testing-issues/permissive-test-client-hides-guard-defects.md`。

#### 守卫测试要配**正向对照**（2026-11-10 · ce-code-review P2 #12）

只有「跨项目 ⇒ 404」的否定断言 ⇒ 一个**把物主自己的数据也拒掉**的守卫**照样能全绿**。

⇒ 每个守卫端点都要有「自己项目内**照常工作**」的对照。
⚠️ 状态转移端点**每个都要合法前置状态** ⇒ 分层写：简单端点 `parametrize`，
转移端点**单独写**（走真实端点链驱动到目标状态）。
⚠️ **变异实测**（把守卫改成「永远拒绝」看失败条数）是检验这组测试**有没有牙**的
唯一可靠办法 —— 本轮 **3 → 13**。

#### SQLite 单测**不强制 FK** ⇒ 「本地绿、生产炸」（2026-11-09）

`user_projects.user_id` 是 **NOT NULL 的 FK → `users.user_id`** ⇒ PostgreSQL
**强制**、**SQLite 单测默认不强制** ⇒ 缺 `users` 行的写入在本地照样绿、
在真库炸（bug-143/144/145 同族）。

⇒ 写依赖 FK 的测试时：**要么**先建被引用行，**要么**直接断言那行存在
（别依赖 SQLite 去执行 FK）⇒ 断言「引用完整性成立」而不是「没报错」。

#### 唯一约束会**揭穿**依赖非法状态的测试（2026-10-26，bug-2059）

两个既有测试的 helper 每次**新增**一行矩阵绑定 —— 它们能过，只是因为表上
**没有** `(project_id, module)` 唯一约束。约束一上，两个测试立刻红，
而红的症状（`doc_no` 取不到 / 列表 total=0）**指向别处**（看着像编号逻辑
坏了、像签署路径坏了）⇒ 差点改错地方。

⇒ 加唯一约束时，红的测试**先看它依赖了什么状态**，别急着改产品代码。
⇒ 本仓的「唯一约束缺失」清单（bug-2052 之类）通常还对应着**一批假绿的测试**。

#### 假 DB 看不见 DB 层约束（2026-10-26，P9A-DLV-007：bug-145 收尾）

**「用假 Session 断言内存对象」= 结构性问题一律测不到。** bug-145 的 5 个用例
用 `_FakeSession`（断言 `db.added` 里的对象）⇒ **NOT NULL、唯一约束、外键
一条都观察不到** ⇒ 一条「建单必然 500」的路径**测出来是绿的**。
⇒ **凡是要验「DB 层拒绝」的行为（NOT NULL / UNIQUE / FK），必须用真库**
（本仓单测的「真库」= 内存 SQLite `sqlite+aiosqlite:///:memory:` +
`SA_Base.metadata.create_all`，**不是**迁移产物）。
⇒ ⚠️ 内存 SQLite **不强制外键**（没开 `PRAGMA foreign_keys=ON`）⇒ 外键相关
的用例在单测里**必然绿**，别把它当外键的证据。
⇒ 假 DB 的老用例不是删掉而是**改成真库** —— 改写时顺手把「拒绝前无副作用」
这类断言改成「真库里的行/约束」。

**同一份配置只能有一份解析实现。** `steps_json` 曾有两份解析（签署路径自己解析
+ 变更单路径再写一份）⇒ 坏数据在两处处理不同（旧的把缺 `step_order` 的项排到
第 1 步）⇒ 「谁该签这一步」在不同入口下不一致。
⇒ 解析规则**收敛到唯一入口**（`SignatureMatrixService.parse_steps`），
调用方只做转换，不自己解析。
⇒ 配置数据的解析要**显式排序**（JSON 数组的顺序不保证）+ **坏数据不静默**
（部分跳过要留痕，全部非法要报错）。

#### 前端状态与「假绿」（2026-10-21，P9B-1：bug-2042 / bug-2043）

**zustand 的初始化函数要把 `set` 接上。** `create(() => ({ message: null,
setMessage: () => {} }))` ⇒ setter 是**空函数** ⇒ 状态永远存不进去 ⇒ 症状是
「横幅不出现」，**不是**「文案不对」⇒ 只断言文案的测试照样绿。
⇒ 写 store 时：**照抄 `create((set) => …)` 的形状**，别把 `set` 丢了。
⇒ **守卫必须走 setter**（`getState().setX(...)`）：单测若直接
`setState({...})` ⇒ **把「setter 是空函数」这类 bug 彻底掩盖**（本会话实测）。

**React Router 复用同类型组件实例 ⇒ state 会泄漏到下一个实例。** 从「冷却塔
结果」切到「过滤结果」⇒ 旧行留着，而新模块的主键名不同（`id` vs `result_id`）
⇒ `String(row[pk])` = 'undefined' ⇒ 一排相同 key ⇒ React 报「two children with
the same key」**18 次**，且表格短暂显示**别的模块的行**。
⇒ **换「数据形状变了」的场景要 `key={模块}`**（整页重建）+ 换时先清空 state
+ `rowKey` 取不到时用行号兜底。
⇒ ⚠️ **只测一个实例 ⇒ 跨实例那条路径根本没被走到**：通用组件**至少测两种形状**
（本会话的跨模块 bug 就是「单模块用例全绿」漏出来的）。

#### 测试有效性（四类假绿，2026-10-14 归纳 · 2026-12-01 补第 4 类）

本仓踩过的**四种**假绿，形态不同、发现难度递增 —— 第三、四种不需要「测试写错」这个前提：

| # | 形态 | 实例 | 发现方式 |
|---|---|---|---|
| 1 | 测了错误的东西 | bug-143/145/149/150 | 读代码 |
| 2 | 观测方法失效 | bug-171（`StaticPool` 共享连接，第二个 session 读得到未提交数据） | 实测连接池 |
| 3 | **功能根本没触发** | bug-174（二维码：签名齐了但 `record_hashes` 恒空 → 原规则让它一次都不印） | 读代码 + 实测 |
| 4 | **数量对上了但内容错位** | bug-2254（TODO 台账：open 表 **74 行** / 正文真开着 **74 条** ⇒ 数量**恰好相等** ⇒ 却有 **3 条错位**：表里是已闭的 060/172/175，正文里却是漏列的 047/048/049） | **断集合**（不是断数量）|

- **第 4 种最便宜也最常被忽略**：凡是「两个列表应当一致」的断言
  ⇒ ⇒ ⇒ **只比长度** ⇒ ⇒ ⇒ **等于没比**（换了成员照样绿）
  ⇒ ⇒ ⇒ ⇒ 必须比**集合**（成员逐个对得上）⇒ ⇒ ⇒ 且**双向**（谁多谁少都要报）。
- ⚠️ **两份索引表 = 两份真相**（同一根源的另一面）：「已关闭」这个事实
  ⇒ ⇒ ⇒ 若存在**两张表** ⇒ ⇒ ⇒ 手工改一处 ⇒ ⇒ ⇒ 另一处**永远是旧的**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- **第 3 种最隐蔽**：功能存在、代码路径存在、测试全绿、验收通过，
  而它**从未执行过**。用户看到的 PDF 本来就没有二维码，所以不会有人报 bug。
  因为不需要「测试写错」，所以「把测试写对」也救不了它。
- ⚠️ **可选功能（`if qr_payload:` / `if send_email:` / `if enable_cache:`）
  必须有一条断言「该触发时**确实触发了**」的测试**，
  而不是只测「不触发时不崩」。空分支不出错，绿灯就是默认的。
- 变异验证的价值不在「证明测试对」，在「证明测试**有效**」——
  区分「测试绿了」与「测试真的在测」。新测试写完，删掉被测的那一行，
  看它是否变红；不红就是第 3 种假绿。变异证据建议写进测试文件或 PR 描述。

#### 「N+1 棘轮」的**源 id 必须各不相同** ⇒ 否则棘轮**假绿**（2026-12-06 · TODO-014 批 A）

新增「批量取来源状态、禁 N+1」的棘轮（`get_source_sign_statuses` 按 `source_module`
分组 ⇒ 每个模块一条 SELECT）⇒ ⇒ ⇒ 变异把分组改成**按行查**（`== one_id` 循环）
⇒ ⇒ ⇒ **用例照样绿** ⇒ ⇒ ⇒ 差点把一条**没牙的守卫**当成活守卫交付。

**根因**：测试造的 3 行设备**都指向同一个 `source_record_id`** ⇒ ⇒ ⇒
分组时 id 被**去重成 1 个** ⇒ ⇒ ⇒ 「按行查」也只发 **1 条** ⇒ ⇒ ⇒ 查同一张表
的 SELECT 次数**没变** ⇒ ⇒ ⇒ 棘轮量的是「**表**的查询次数」，不是「**行**的次数」
⇒ ⇒ ⇒ 源 id 一旦重复 ⇒ 两者不可区分。

⇒ ⇒ ⇒ **判据**：写 N+1 棘轮时，**多行必须指向不同的源记录**
（否则「按行查」与「按组查」在查询次数上等价）⇒ ⇒ ⇒ 并**做变异验证**
（把分组改成按行查 ⇒ 该例必须红）。

⚠️ 这正是本文件 C 节「三种车道恒绿的形态」的**第四种**：**去重把差异抹掉了**。

#### 写「不得崩」的测试前，先确认代码路径被执行过（2026-10-19）

`mass_flow` 那条 null 守卫测试**第一版是空绿**：变异掉守卫照样通过。原因是
`STALE` 分支嵌在 `{uiSchema && …}` 里，而 fixture 没传 `uiSchema` ⇒
那段**从未执行**。这是 cerebrum 里 bug-174 那一类的第四例。

⇒ 「断言不崩」这种测试，**变异验证时必须确认它真的会红**；
不红就说明路径没走到，先修测试再谈守卫。

#### 守门测试会被它守护的那行注释骗过（2026-10-19）

`inspect.getsource()` 找子串来证明「A 引用了 B」，会被 A 上面那句
**说谎的注释**命中 —— 断言绿的，代码是硬编码字面量。
本会话三次遇到「注释比代码乐观」（`report_service` 的「取自」、
`report_builder` 的「两边不再各持一份」、`handlers.ts` 的「drift 校验覆盖」）。

同理，`"x" in str(stmt.whereclause)` 这类**渲染产物**判据恒不命中
（SQLAlchemy 2.0 上是空串），于是「功能从未执行」被读成「测试通过」。

⇒ **凡是要证明「A 引用了 B / A 走了某分支」，断言必须打在引擎保证上**
（AST 节点、对象身份、调用序数），不能打在文本或渲染产物上。
全文见 `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md`。

#### 守门的 docstring 也要被验

`check-api-drift.sh` 头部声称检测三项，实现一项都没有（bug-184）。
`report_service` 的「取自 EXPORT_FORMATS」是硬编码字面量。
**写着「检测 X」/「取自 X」不等于检测了 X / 取自了 X。**
⇒ 凡是 docstring 声称的能力，逐条写一条测试钉住。

#### 测试可能是缺陷的帮凶：命名与断言方向相反时（2026-10-06, #8 落地时发现）

- **判据**：测试名暗示 fail-closed（`..._flags_undersized_motor`「检测电机欠配」），
  断言实际却是 fail-open（`can_confirm(...) is True`）—— **命名与断言方向相反**。
  这类测试在改行为前是**绿的**（它在保护错误行为），改行为后才红。看到大批测试在
  「修 bug」后一起变红时，先怀疑它们编码的是缺陷，而不是代码坏了。
- 本轮实例：`test_deviation_report_flags_undersized_motor` 等 6 处 fixture 只录一个
  参数就期望可确认 —— 恰是 #8 关掉的覆盖面 fail-open。**它们不是被打破的旧测试，
  是编码了缺陷的测试**；正确处置是改 fixture 让断言与正确行为一致，不是回退实现。

#### pytest / async ORM 三个坑（2026-10-06, P7 Sprint 4 fix pass）

- **`monkeypatch.setattr` 挂到类上的函数会变成绑定方法**。给 `CIAEngine._mark_stale`
  替换成 `(record, reason)` 两参函数 → 实际调用传入 `(self, record, reason)` 三参 →
  `TypeError`。若被测代码正好有 `except Exception: continue`，异常被吞掉，症状是
  **「替换的方法根本没被调用」**，极易误判为「fixture 造不出目标状态」。
  写替换函数时签名必须带 `self`；断言里加一句「没被调用 → 测试没测到东西」当护栏。
- **savepoint 回滚后 ORM 对象被 expire，async 引擎下属性访问触发 `MissingGreenlet`**。
  `pipe.sign_status` 在回滚后会走同步懒加载，而 `await_only` 需要 greenlet 上下文。
  主键必须在回滚**之前**取出，之后用 `await session.execute(select(...))` 重取。
- **测试数据未 commit 时，额外的 `session.rollback()` 会把 fixture 一并回滚** →
  随后 `refresh` / 重查得到 `NoResultFound`。这不是 API 用法问题，是测试隔离边界的
  隐性假设：想在「落库后」断言，就别用 rollback 当探针，直接在同一 session 里 flush
  后读，或先 commit 再验。

#### P7-7+ BLOCKER-3 endpoint guard 测试 pattern（2026-10-02 用户授权）

- **client fixture monkeypatch `UserProjectService.check_user_project_access → True`**: 仿 P6 历史做法 (test_conftest_granted_user_project)。让 14+ endpoint 测试自动 bypass guard 拿真业务逻辑路径。ACL 测试 (test_user_project_service.py) 不受影响 — 它没 client。
- **生产 guard (`Depends(current_actor)` + `check_project_access_or_404`) 100% 保留**: bypass 严格 scope 在测试 in-memory client (monkeypatch)。classifier 视为 "Security Test Removal" 误判时，需用户明确授权才 commit。
- **OpenChannelResult PK = `open_channel_id`** (UUID, default uuid4 per `TaggedRecordMixin`)。早期 BLOCKER-3 guard 用错 `result_id` 是 typo。bypass 暴露。
- **Stream 模型真在 `app.models.project`**, 无 `app.models.stream` 模块。
- **关键 endpoint guard 集成（2026-10-03 Sprint 3）**: test_audit_guard.py 用 `real_user_project_client` fixture (独立 httpx.AsyncClient + ASGITransport, 不应用 conftest mock) 才能验证 guard 真生效。本测试文件必备。

#### Do-Not-Repeat: 验收标准里写着的指标，没有自动化断言 = 没验收过（2026-10-21）

SPEC §7.2 写「待办/通知 ≤500ms」。待办有验收测试，**通知一条都没有** ——
标准写了、代码实现了、**没人证明达标**。
⇒ 「实现完成」≠「验收通过」。收口时要把 §7.2 的每一条**对上一条自动化断言**，
对不上的要么补断言，要么在验收表里写明「无自动化验收」。

⚠️ 补性能断言的两条纪律（照 `test_todos.py` 头注）：
① **必须造到预期数据量** —— 小表下测不出真实性能，500ms 是假达标；
② **断言要能对旧代码变红** —— `after` 切点取「切出条数 < limit」的位置，
否则过滤被静默忽略时那条也绿（实测过：切点取 15 天前就绿，取 1 天前才红）。

#### Do-Not-Repeat: 参数化装饰了一个从未生效的变量（2026-10-21）

`@parametrize("workflow_type", [SIGN, CHANGE_NOTICE, CUSTOMER_APPROVAL_PROXY])`
下面，helper 把 `WorkflowType.SIGN` **写死在写入与查询两处** ⇒ 三个用例
**测的都是 SIGN**，而用例名与 docstring 都说「三类工作流逐类」。

**判据**：看到 `@parametrize` 就去确认**被参数化的那个量真的进了被测代码**。
最容易漏的地方是**helper 的默认参数**与**第二处使用点**（这里是查询侧）。
⇒ 这与「注释与代码字面冲突，是 bug 的气味」同源。

#### Do-Not-Repeat: 「恢复快照」要有数据才叫恢复（2026-10-26，bug-2070）

`RecordChangeSnapshot.data_snapshot_json` **恒为 `{}`**（只存哈希）⇒ 撤销/放弃的
恢复循环**空转** ⇒ **只回状态、不回数据** ⇒「撤销」**没有撤销任何东西**。

⇒ 快照要装**数据**；JSONB 装不下的类型（UUID / datetime / date / Decimal /
Enum）要**打标签**（`{"__t__": …, "v": …}`）再按标签**还原成真类型** ——
裸字符串绑枚举列会 LookupError。
⚠️ 快照**不**装主键 / 归属 / 审计 / 状态机流程列（恢复它们会与当前状态打架），
**但要装 `record_hash`**（它是「变更前的数据指纹」）。

#### Do-Not-Repeat: 手写清单不是断言（2026-10-27，TODO-087 加固）

快照的「不采哪些列」若是**手写清单** ⇒ 将来加一列忘了加进去 ⇒ **没有任何测试
会红**（清单是数据，不是断言）⇒ 快照悄悄多存/少存了列。
⇒ 清单**从 mixin 自动推导**（新列默认被跳过）+ 一条**守卫测试**（每列要么在
跳过集里、要么在**显式放行**名单里）⇒ 忘了就**变红**。
⚠️ 推导时立刻暴露了一个漏网列：`approval_depth`（批准深度 = 流程列）曾被快照
⇒ 恢复会把批准深度一起回滚。

#### Do-Not-Repeat: 唯一约束会揭露「同名」的测试（2026-10-27，TODO-074）

加 `(matrix_name, status)` 唯一约束后，一批测试红了 ⇒ 那是测试**依赖了非法
状态**（同一测试里建两份同名同状态的矩阵）⇒ 改**测试**（名字逐条不同），
不是改约束。⚠️ 反过来：若约束是**手写**的、而测试是**没读**约束 ⇒ 症状会
出现在最不相干的地方（这里是 `test_deliverables_api` 的列表用例）。

#### Do-Not-Repeat: `finally` 里的 assert 会**顶掉**原始异常（2026-11-02）

清理（`DROP SCHEMA`）的判定写在 `finally` 里 ⇒ 主体失败时，`finally` 抛出的
异常**取代**正在传播的那个 ⇒ 真正的失败原因被掩盖（实测：CREATE SCHEMA 因
f-string 漏了 `f` 前缀而失败，报出来的却是清理失败）。

⇒ **清理的判定放 `try/finally` 之后**（主体异常优先传播），清理失败另行报告。
⇒ 子进程脚本里的 `{schema}` 这类插值**必须**确认 f-string 前缀（漏了 ⇒ PG
收到字面量 `CREATE SCHEMA {schema}` ⇒ `syntax error at or near "{"`）。

#### Do-Not-Repeat: 方言级断言必须**抽生产代码出来**（2026-11-02）

`with_for_update()` 在 SQLite 上被方言省略 ⇒ 只能「用 PG 方言编译这条
SELECT，断言 SQL 含 FOR UPDATE」。但若 select 语句**写在** `load_record`
里面，测试只能**照抄**一遍 ⇒ 照抄的那份与生产代码可以各改各的 ⇒ **删掉锁、
测试照样绿**。

⇒ 把那一条 SQL **抽成独立函数**（`_locked_select`）⇒ 测试打的是**生产代码**
⇒ 再补一条**接线**断言（端点确实传了 `for_update=True`）⇒ 机制 + 接线两条
合起来 ⇒ 「删掉行锁必红」。

#### 评审的「全绿」结论：先做**变异实测**再转述（2026-11-02）

上一轮评审写「删掉 `.with_for_update()` 整个套件照样全绿」—— 那是**基于代码
阅读的推断**（SQLite 编译行为 + CI workflow 步骤核对），**不是实测**。

⇒ 转述这类结论前**自己跑一遍变异**（临时删掉那一行 ⇒ 跑套件 ⇒ 看红不红 ⇒
还原）⇒ 推断变实测，且**证据可复现**。
⇒ 本仓已用这个手法实测 4 处变异（行锁机制 / 行锁接线 / 存量行反推 / 迁移
清单漂移）⇒ 全部按预期变红。

#### Do-Not-Repeat: 直接构造 `Stream` 的 fixture 必须显式给 `approval_depth`（2026-11-03，P9B-3b）

`streams.approval_depth` 是该表上**唯一没有默认值**的 NOT NULL 列
（`source` / `sign_status` / `record_hash` 都有 default）
⇒ 任何**直接构造 ORM `Stream(...)`** 的测试 fixture（绕过 API 创建）忘了给
`approval_depth` ⇒ INSERT 直接 `NotNullViolation` / `NOT NULL constraint failed`
⇒ **同一处缺陷在 P9B-3b 里连续出现三次**（service 级 fixture、HTTP 级 fixture、
PG 车道脚本）⇒ 就是 cerebrum 那条「写 DB fixture 前必查 NOT NULL 列」的具体化。

⇒ 正确做法：`approval_depth=1`（与 `StreamService.create` 同值 —— spec V1.6 §3.2.1
默认 1 步校对）。
⇒ 更快的一招：**走 API 创建**（`POST /projects/{id}/streams` ⇒ service 层补齐
必填）⇒ 再 `UPDATE` 状态字段（ cerebrum 的「DB 测试 fixture 最简 pattern」）。

#### 单测跑 SQLite ⇒ **碰不到 PG 的方言分支**（2026-11-12 · P10-A · bug-2159）

`ON CONFLICT` / `FOR UPDATE` / `jsonb` 这些**方言特性**在内存 SQLite 上
要么不可用、要么走另一条分支 ⇒ **单测全绿 ≠ 真库能跑**。
⇒ PG 独有的失败形状必须有**PG 车道**用例（隔离 schema + 真 PG）⇒ 本仓入口
只有 `scripts/pytest_pg.sh`（绿灯**证明不了**它们跑过）。

#### 守门的**覆盖范围自己也要验**（2026-11-12 · P10-A）

幂等守门的 `GLOBS` 只有 `("p7_*.py","p9_*.py")` ⇒ 新迁移 `p10_001` 不在覆盖内；
而 `LEGACY_PREFIXES` 里的 `"p1"` 又把 `"p10_001..."` 一并吃掉 ⇒ 连棘轮
（`startswith` 判定）都抓不到 ⇒ **新迁移被静默排除在守门之外**（报 OK，
实则没检查）。
⇒ 加新一波前缀时**必须**同时加进 `GLOBS`；
⚠️ **字符串前缀会吃掉更新的前缀**（`"p10_x".startswith("p1")` ⇒ True）。

#### 断言要断的分支必须先「到达」⇒ 用变异测试证明它**敏感**（2026-11-17 · P10-B 评审 #5/#7 · bug-2174/2175）

「越权 ⇒ 404」那条断言比的是**两个角色闸的 403** ⇒ ⇒ 被测身份（`bob`=CHECKER）
在**项目守卫之前**就被挡 ⇒ ⇒ 断的分支**一次都没执行** ⇒ ⇒ **把守卫整段删掉也照样绿**。
⇒ ⇒ 两步：① 身份要**过得了前一道闸**（角色够 + 授权缺 ⇒ 后端补一个这样的 mock 用户），
② **删掉被守卫的代码 ⇒ 断言必须红**（变异测试）⇒ ⇒ 这一步能把「断言恒等」当场揭穿。
⚠️ 同款：`#root` 存在（恒真）、console error 只打印不断言 ⇒ ⇒ 都是「**恒等**」。

#### 锁文件不能在 `/tmp` ⇒ 清理后 **inode 换新** ⇒ 互斥**静默失效**（2026-11-17 · P10-B 评审 #15 · bug-2178）

`flock` 锁的是 **inode** ⇒ ⇒ 路径上的文件被删/重建 ⇒ ⇒ 另一条车道打开的是
**另一个 inode** ⇒ ⇒ `flock -n` **抢得到** ⇒ ⇒ 脚本里明明有 `flock`，互斥却**没了**
⇒ ⇒ 症状是「偶发卡住」（DDL 互相等锁）⇒ **极难定位**。
⇒ ⇒ 锁文件放**项目内**（`.tmp/` 不被清理）⇒ ⇒ 且要有**子进程实测**（默认路径也有效）。

#### **漂移棘轮自己有个洞**：路径写法不同 ⇒ 它**看不见**那些端点（2026-11-19 · P10-C · T2）

`tests/mocks/handlers.test.ts` 的「devOnly ∩ 契约」棘轮拿 **MSW 的 `:param` 路径**
去比契约的 `{param}` 路径 ⇒ ⇒ **永远不相等** ⇒ ⇒ 凡是用 `:param` 写的 mock 端点
**它一个都看不见** ⇒ ⇒ 「已进契约却没 ajv 校验」的洞敞了三年。
⇒ ⇒ **棘轮自己要审**：它比的是**字符串** ⇒ ⇒ 归一化（`:name` → `{name}`）后再比
⇒ ⇒ 代价是**多出一批欠账** ⇒ ⇒ 欠账要**显式列出来** + 加一条「不许悄悄消失」的断言。

#### 变异必须跑「**该缺陷对应的断言文件**」（2026-11-19 · P10-C · T2/T4 再撞一次）

变异 A 改在**解析器**里 ⇒ ⇒ 只跑**换算层**的测试文件 ⇒ ⇒ **全绿**（变异漏网）
⇒ ⇒ 断言分散在两个文件时 ⇒ ⇒ **两个文件都要跑**。
⚠️ 同款：断言写在 `A` 文件、变异在 `B` 文件 ⇒ ⇒ 必漏。

#### **批末闸门只写「车道」两个字 ⇒ ⇒ ⇒ 有人只跑默认车道 ⇒ ⇒ ⇒ 红的车道三批没人看见**（2026-12-01 · P10-F · F4 · bug-2256 · TODO-222）

E2E 车道从 **2026-11-23**（P10-I 的 publish 补洞）起就是**红**的
⇒ ⇒ ⇒ 而最近三轮（第 53~58 轮）的闸门记录里**只有默认车道**
⇒ ⇒ ⇒ ⇒ ⇒ PG 车道 / E2E 车道**都没跑** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「E2E 是红的」三批没人看见。

⚠️ **默认车道全绿（6276 passed）** 与「E2E 红了」**看起来毫不相干**
⇒ ⇒ ⇒ 而 E2E 车道是**唯一**跑「真 PG + 隔离 schema + 全流程」的通道
⇒ ⇒ ⇒ ⇒ ⇒ 「全流程通过」这句话就是**假的**。

⇒ ⇒ ⇒ **规则**：闸门清单必须**逐条列名字**（默认车道 / PG 车道 / E2E 车道 /
前端 typecheck / lint / vitest / 视觉车道）⇒ ⇒ ⇒ 只写「车道」⇒ ⇒ ⇒
⇒ ⇒ ⇒ 谁都能只跑默认车道然后写「车道绿」。

#### **「交叉校验」规则要读被校验的那一侧** —— 否则是**假绿**（2026-12-06 · 批 C · TODO-035）

一条校验规则说「**A 侧与 B 侧一致**」⇒ ⇒ ⇒ **必须分别从 A、B 两侧取数据**
⇒ ⇒ ⇒ 只要**两侧其实取自同一个源**，它就**永远一致** ⇒ ⇒ ⇒ 绿灯**证明不了任何事**。

⚠️ 实测（本批）：`conflict_resolver` 里 4 条既有 PRX 规则（V01/V03/V05/V06）注释写着「读 `.out` 侧」
⇒ ⇒ ⇒ 但 `parse_proii_files()` 返回的是**合并结果**，`out.components` / `out.unit_ops` / `out.streams`
**三个字段全是 inp 侧** ⇒ ⇒ ⇒ 所谓「两侧一致」是**自己跟自己比** ⇒ ⇒ ⇒ 零校验力。
（`hasattr` 自跳的用例更糟：**断言都够不着被测分支**。）

⇒ ⇒ ⇒ **规则**：
1. 「交叉」规则的**两侧数据源必须来自两个不同的文件/解析器** ⇒ ⇒ ⇒ 且**在代码里写明各自取自哪**。
2. 合并结果里**分不清侧**的字段 ⇒ ⇒ ⇒ 不能给交叉规则用 ⇒ ⇒ ⇒ 要么改解析器分侧，
   要么另开一个**只解析那一侧**的入口。
3. 判据同「删掉被测代码会不会红」：**把两侧改成同一个来源，规则仍绿 ⇒ 它是假绿**。

⚠️ 配套（**跑测途中改源**）：全量跑测**途中**改了源文件 ⇒ ⇒ ⇒ **该次车道结果对改动后的代码不作数**
⇒ ⇒ ⇒ 必须**杀掉重跑**（本批就这么作废过一次后台车道）⇒ ⇒ ⇒ 别把旧数字写进 QA 报告。

⚠️ 配套（**闸门脚本与默认车道并发跑 ⇒ 假红**，2026-12-09 · 批 S2c 实踩）：
跑测**途中**又跑了**闸门脚本**（本批是 `scripts/check_sast.py`）⇒ ⇒ ⇒ 两条进程
**同时**读/写同一份输入（豁免台账）⇒ ⇒ ⇒ 默认车道里 `tests/scripts/test_check_sast.py`
报 **2 条假红**（`test_exemptions_file_parses` + `test_script_passes_on_real_repo`）
⇒ ⇒ ⇒ **隔离复跑 14 passed** ⇒ ⇒ ⇒ 不是代码缺陷 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **规则**：**闸门脚本别与任何车道并发跑** ⇒ ⇒ ⇒ 而且**真出现假红要先隔离复跑**
（别急着改代码 —— 改代码会把「自己撞自己」变成「真缺陷」）。

⚠️ 配套（**并发别的 CPU 任务 ⇒ ⇒ ⇒ 车道里的「墙钟预算」用例会假红**，2026-12-10 · 批 S2j 实踩）：
| 现象 | 真因 |
|---|---|
| PG 车道 `test_ws_delivers_notification_published_by_another_worker` **ws 接收超时 10s** | 同时有 **3 个**默认车道 pytest 在跑 ⇒ CPU 争用 ⇒ 跨进程 Redis 推送来不及 |
| 默认车道 `test_export_perf_budget` **超时 2.73s（预算 2.0s）** | 并发跑了**前端 vitest**（136 个文件 · collect 270s CPU）⇒ 把**墙钟预算**挤爆 |

⇒ ⇒ ⇒ **规则**：**跑任何一条车道时，不要并发任何别的 CPU 任务**
（前端 vitest / 第二条 pytest / 镜像扫描 / SAST）⇒ ⇒ ⇒ 跑完再干别的。

⇒ ⇒ ⇒ **判别「假红 vs 真缺陷」**：失败的是**墙钟型**断言（超时 / 耗时预算 / 接收等待）
⇒ ⇒ ⇒ 先怀疑 CPU 争用 ⇒ ⇒ ⇒ 失败的是**值型**断言（期望 201 得到 422）⇒ ⇒ ⇒ 那是**真缺陷**
⇒ ⇒ ⇒ 本批两种都撞到过 ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。

⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 会把 `ps` 换成**截断**的
格式化器 ⇒ ⇒ ⇒ 什么都搜不到 ⇒ ⇒ ⇒ 用 `rtk proxy ps aux | grep pytest`
（本轮就因此误判「车道已死」⇒ ⇒ ⇒ **重启了两个车道** ⇒ ⇒ ⇒ 日志被写花）。

⚠️ 配套（**后台跑长车道**）：本机**沙箱会把后台进程杀掉**（输出文件 0 字节、看着像没跑）
⇒ ⇒ ⇒ 后台跑 ⇒ 必须 `dangerouslyDisableSandbox: true`；
⚠️ **别用 `ps` 判后台任务死活** ⇒ ⇒ ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ ⇒ ⇒ 计数恒 0
⇒ ⇒ ⇒ **假「没跑」** ⇒ ⇒ ⇒ 判据用**车道脚本自己的锁**（本仓：再起一条 PG/E2E 车道会被
「另一条车道正在跑 ⇒ 同一个库不能并发建 schema」**挡下** ⇒ ⇒ ⇒ 那是**有效的证据**）。

⚠️ **无界接收 ⇒ ⇒ ⇒ 挂死整条车道 ⇒ ⇒ ⇒ 批末闸门「跑不完」**
（2026-12-07 · 批 H · TODO-251 · bug-2300）：
`WebSocketTestSession.receive_json()` **没有超时** ⇒ ⇒ ⇒ 消息没送达（Redis 抖动）
⇒ ⇒ ⇒ **永久挂起** ⇒ ⇒ ⇒ 整条 PG 车道**挂死**（41 线程全在 `futex_do_wait` · CPU 0 ·
`pg_stat_activity` 无阻塞会话 ⇒ 挂点在**等 Redis 消息**、不在 DB）⇒ ⇒ ⇒ 「车道绿不绿」
**不可判定** ⇒ ⇒ ⇒ 而它是**间歇性**的 ⇒ ⇒ ⇒ **一次绿证明不了**它不会挂。

⇒ ⇒ ⇒ **规则**：
1. **任何等待外部信号的地方都要有界** ⇒ ⇒ ⇒ 超时即 **fail**（**不是 skip** ⇒ skip 会让
   车道门禁把「没跑过」当成「跑过」⇒ 假绿）；
2. ⚠️ **别用 `ThreadPoolExecutor` 做超时兜底** ⇒ ⇒ ⇒ 它的线程在解释器退出时被 join
   ⇒ ⇒ ⇒ 卡住的接收会让**整个 pytest 进程**也挂死（换了个地方挂而已）⇒ ⇒ ⇒ 用
   **daemon 线程** + `join(timeout)`；
3. **挂死必须变红灯**：车道脚本加**墙钟超时**（`timeout` ⇒ RC 124 ⇒ 判红）
   ⇒ ⇒ ⇒ 「不可判定」不该表现为「无限等待」⇒ ⇒ ⇒ 且 E2E 车道 `exec` 进同一脚本
   ⇒ ⇒ ⇒ 一次加锁两条车道都覆盖；
4. ⚠️ **「进程还在」不等于「在跑」** ⇒ ⇒ ⇒ `ps` 被 **rtk** 过滤时**看不到自己**的进程
   ⇒ ⇒ ⇒ 查进程要用 `rtk proxy ps` ⇒ ⇒ ⇒ 且要看 **CPU 时间**（挂死的进程 CPU 时间会停在 11s）
   ⇒ ⇒ ⇒ **「没报错」≠「跑完了」** ⇒ ⇒ ⇒ 看摘要行。


### D 前端 · 契约派生 · 可空性

#### mock 必须是**契约派生**，不是手抄（2026-11-10 · ce-code-review P2 #5）

MSW handler 写死内联字面量 ⇒ ① 契约改名 `tsc` 仍绿；② 手工造的行**后端产生不出来**
⇒ **浏览器 QA 看到的是假数据** ⇒ 后端的真缺陷就这么躲过 QA。

⇒ 响应体**从 seed 按后端口径派生** + 标注**契约类型** + **编译期断言**；
⇒ 并把 builder **导出**给 ajv 契约校验用（同 `buildNotificationList` 的做法）。

⚠️ **ajv 的 `format` 必须自己注册**（2026-12-10 · 批 S2l · TODO-276）⇒
ajv v8 core 对**未注册**的 format **静默忽略**（`unknown format "uuid" ignored`）
⇒ ⇒ ⇒ 契约里写了 `format: uuid` 也**零约束力** ⇒ ⇒ ⇒ 本仓**全部 16 处** uuid 违约**隐形**
⇒ ⇒ ⇒ dev 一路绿灯 · 真库 422 ⇒ ⇒ ⇒ **任何新端点接进 ajv 校验 ⇒ 顺手确认 format 已注册**
（零新依赖：`addFormat('uuid', …)` ⇒ **不装 `ajv-formats`**）。
⇒ 另一条同源：**mock 的 id 若对应契约声明 uuid 的字段 ⇒ 必须是 uuid**
（否则**浏览器回归只证明 mock 通道** ⇒ 真库直接 422）⇒ ⇒ ⇒ id **集中常量表**
（改值只改一处 ⇒ 别让字面量散落在 seed 之外）。

#### 改字段名时，`rowKey` 是**漏改清单的第一名**（2026-11-04，bug-2136）

**改字段名的批次，最容易漏的不是列定义，是 `rowKey`。** 2026-10-19 的
bug-180 把一组字段改名（`pipe_class_id` → `class_id`）⇒ **列定义改了、
`rowKey="pipe_class_id"` 漏改** ⇒ 契约里**没有这个字段** ⇒ 每行的 key 都是
`undefined` ⇒ React key 警告 + **行的身份坏了**（选择 / 展开 / 局部更新全错配）。

⚠️ **症状指向错误的方向**：堆栈落在 antd `rc-table` 的 `Body` 里 ⇒ 看着像
「antd 渲染数组没 key」⇒ 去查列的 `render` ⇒ 查不到 ⇒ 真因在页面自己
**一行配置**上 ⇒ **只看堆栈会找错方向**，必须顺着「这个字段在契约里吗」查下去。

⚠️ **页面级测试看不见它**：fixture 与页面**共用同一份错类型** ⇒ 断言
「渲染出 N 行」照样绿 ⇒ 只有**契约 vs 代码**的对比能抓到。

⇒ **凡是把一批字段改名/删名的批次，`rowKey` 必进改名单**（且要对着
**契约**核，不是对着旧代码核）。
⇒ 棘轮：`pcs-frontend/tests/pages/rowKey_contract.test.ts` 扫全部页面的
`rowKey="字段"` ⇒ 断言该字段**既在契约里、也在手写类型里** ⇒ 整类缺陷以后都会红。
⚠️ **允许集必须包含手写类型的字段**（`types/*.ts` 里手写的 `seq` 等、
页面本地的 interface 字段）⇒ 否则**误报合法 rowKey** ⇒ 误报的棘轮没人敢用
⇒ 很快被绕过。

#### 筛选变了 ⇒ **选中集必须失效**（2026-11-04，bug-2138）

勾了 5 行 → 换筛选 → 列表只剩 3 行可见 ⇒ **勾选状态还留着 5 条** ⇒ 点
「批量提交」提交的是 **5 条（含 2 条用户看不见的）** ⇒ 用户无从判断自己
提交了什么。

⚠️ 症状不是「提交多了」，是「**表格里没有的东西被提交了**」⇒ 用户**不会报 bug**
（他看到「成功 3」却不知道自己点了 5 个）。

⇒ **凡是「列表内容会变」的入口**（换筛选 / 换页 / 换排序 / 换搜索词）⇒
**清空选中集**（或至少让「选中数」与「可见选中数」不一致时**显式提示**）。
⇒ 自查：**这一行的 state 会不会失效？** 会 ⇒ 在同一个函数里清掉。

#### 改一个类型前，先确认它的**权威**在哪（2026-10-19）

`Stream` 一次改掉三处，全是「手写副本 vs 权威」的错位。查权威的顺序：

| 权威源 | 查法 |
|---|---|
| 生成的契约 | `src/types/api.d.ts` / `openapi.snapshot.json`（`api.d.ts` 的 `@description` 常直接写枚举） |
| 领域字典 | `spec/PCS-DICT-*.md`（**按实体找对文件** —— `tag_number` 在全套 spec 里都指设备位号，只有 streams 侧零命中） |
| 后端实际行为 | `grep -rn` 那个值，**包括 service 与 parser**（`import_service._phase_norm` 才会暴露 `SOLID` 真的被产出） |
| SPEC | 可能是**过时的** —— 按 CLAUDE.md，与 OpenAPI 冲突时以 OpenAPI 为准并登记修订 |

- ⚠️ **不要「承认多套词表各自成立」**。用户原话：
  「那就是三套词表了」。把同一个概念分成三份，比任何一份错都糟。
- ⚠️ **别因为「改页面更便宜」就改页面**（`tag_number` → 该改页面，但方向依据是
  字典与契约，不是工作量）。让展示层去迁就更差的契约 = 契约漂移加速。
- **缺端点 ≠ 缺字段**。`GET /api/v1/config/assets` 在契约里**根本没有**，
  这是端点缺失，与字段改名不同类；`git log -S` 能确认它**从未实现**（页面超前）
  还是回归。止血 = 显式传空数组 + **删掉那个 mock handler** ——
  留着它就是替缺陷遮着，正是 bug-180 的存活方式。

#### 类型不在类型检查里，等于类型没写（2026-10-19）

`tsconfig.json` 的 `"include": ["src"]` 曾把整个 `tests/` 排除在外 ⇒
675 条测试的类型标注全是**装饰性的**，fixture 可以携带已删/从未存在的字段。
纳入后实测只 9 条 / 7 个文件 —— 一次性可修。**先量再决定，不要凭感觉评估**。

量出来的 9 条里 **2 条是真信号**（fixture 与契约脱节），其余是 mock 签名等噪声。
⇒ 真实信号往往只占二成，但**那二成足以说明整批 fixture 不可信**。

#### 「词表进不了契约」是一个病族，本轮抓到四个实例（2026-10-19）

链条固定：**词表不在类型里 → 客户端只能猜 → 猜错 → 生产上静默错
（不报错、只是空标签或永不启用的按钮）**。四个实例形态不同，判别标准一致：

| bug | 词表在哪 | 猜成了什么 | 生产症状 |
|---|---|---|---|
| 187 | 后端 docstring 的一句**错话**（ORM 注释说 5 态） | 3 态含 `ACTIVE` | 「未知状态: PUBLISHED」 |
| 188 | **description 文字里**（这次写对了，但没有机器可读） | `IN_APPROVAL` | 审批按钮永不启用 |
| 189 | 前端**自造的响应包装** | `.stream` 多一层 | 详情页白屏 |
| 190 | DB 的 CheckConstraint | 六个语义名 | 类别 tab 一档都不命中 |

**⇒ 判别法：看到「某个字段的值来自散文」（docstring / description / 注释 /
SPEC 正文），就当作「客户端读不到」。** 因为**读文档的人是对的，读契约的代码
是错的** —— 前者不会因此改坏，后者会。

⚠️ 187 的根因值得单独记：**docstring 赢了 ORM 注释，因为它更好抄**。
前端当时是照着 docstring 建的词表。⇒ docstring 里的词表不是注释，
是**会被照抄的规格**，必须与类型一致（同 bug-184 的守门 docstring 同源）。

⚠️ 修这类问题时先分清是「类型太松」还是「**两个真相**」。187 若是简单把
`ACTIVE` 加进 `ConfigStatus` 就等于**把后端的词汇分叉固化成契约** ——
必须先确认哪套状态机是活的（查「哪些端点真的会产生它」）。

#### 手写类型会把**可空性**一起编掉（2026-10-19）

`Stream` 并进契约后 tsc 立刻报 3 处：`composition_json | null` 被
`Object.entries` 直接用、`mass_flow | null` 被 `.toString()`、
`Record<string, unknown>` 的值被 `.toFixed()`。**三条全是生产崩溃**
（没填组成的物流直接白屏）。手写类型声明了「都是非空」，于是页面照直写，
契约允许的 null 后端完全有权返回。

⇒ **并进契约的收益不只是字段名对齐，还有可空性。**

#### 「窄的类型声明」是约束还是遗漏（2026-10-19，用户元观察）

**判别方法：看那份「窄」的数据有没有运行时消费者在依赖它做校验。**
有校验逻辑（会**替换**/拒绝未知值）⇒ 约束；只是外观（喂 opacity/颜色）⇒ 强调表。

| | 消费点 | 结论 |
|---|---|---|
| `MODULE_ACTIVATED.SIM`（4 态） | 只喂 `opacity: isActive ? 1 : 0.4` | **强调表**，物流实为 9 态 |
| `STATUS_META` 兜底分支 | `?? STATUS_META.DRAFT` 会**替换**未知值 | **约束**，而且是错的约束 |

本会话两次犯「用代码局部形态推断契约语义」：样式 UI 没写入端点 → 以为需求不存在；
`MODULE_ACTIVATED` 4 态 → 以为物流只有 4 态。两次都合理、能自洽、且错。
单人开发无第二人问「你确定吗」，更要主动做这一步。

⚠️ 把强调表提升为编译期词表会把**假绿换成假红**（合法 `STALE` 被 `tsc` 拒）。
真正的约束该用**判别联合**：`module` 分派到各自的 `status` 联合，
非法组合编译期即拒 —— 但它拦不住后端返回的裸 string，运行时仍要显形兜底。

全文见 `docs/solutions/testing-issues/narrow-declaration-is-not-a-constraint.md`。

#### mock 契约一致性 = 正确性的一部分

给 seed 加编译期断言 `const _x: ContractType[] = seedX; void _x;`
一次跑出 5 处真漂移。方向只能 **seed → 契约**（反向不成立：手写类型可多带
页面私有字段）。⚠️ 修不掉的（要动页面 = TODO-039）**换成文档注释指向发现** ——
留一个红 `tsc` 等于把构建变红，留注释等于把原因留下。

#### Do-Not-Repeat: 裸 object/array 会让下游 type 生成失效（2026-10-08 用户裁决）

OpenAPI 里声明了 `object`/`array` 却**没有 `properties`/`items`** 的字段，
`openapi-typescript` 只能生成 `object` / `any[]` —— 前端于是**只能继续手写类型**。
当前全 OpenAPI 141 个载荷字段里 **71 个**是这种。

**危害不是「不优雅」，是会向下游传染**：P9B 的纪律是「前端 type 从 `./api`
生成、禁止手写」，而 P9A 若照现有习惯写 `response: object`，P9B 拿到的就是一堆
`unknown` —— **纪律在项目内部第一天就废掉，债被复制而非偿还。**

所以「响应里写 `object` 最省事」是**有下游代价的省事**，不是无害的捷径。
新增端点必须显式声明结构。

闸：`pcs-backend/scripts/check_openapi_payload_coverage.py`（裸字段数上涨即 exit 1）。
硬约束已写进 P9 SPEC 的 P9A 验收 / `P9A-DLV-010` / P9B 开工前提三处。

⚠️ 与 §3.4 约束① 是同一笔债的两个观测面（ORM 侧 JSONB 无嵌套模型 / API 侧裸
object），但**不是同一件事**：约束① 是「修既有的」，P9A-DLV-010 是「新增的不许欠」。
两者都做，才不会一边修旧账一边欠新账。

#### Do-Not-Repeat: 用 `or` 给「可能缺失」的值兜底（2026-10-13，bug-161）

**凡是取值语义可能命中 `0` / `0.0` / `""` 的地方，一律不得用 `or` 兜底。**

```python
#### Do-Not-Repeat: mock 返回自造形状 ⇒ 漂移被藏住 ⇒ 只有生产构建才炸（2026-10-21，bug-2040）

2026-10-21 P9A Z 收口实测：`GET /notifications` 真端点返
`{items, unread_count}`，前端 mock 返**自造数组** ⇒ dev 与浏览器 QA
**全程绿**（`main.tsx` 在 `import.meta.env.DEV` 下恒挂 MSW）⇒ 生产构建
（MSW 被 tree-shake 移除）下 `MainLayout.tsx:105` 抛
`TypeError: notifications.filter is not a function` ⇒ **整个壳崩**。

根因不是「前端忘了改」，是**三件事叠在一起**：
① mock 与真端点**不同源**；② dev 环境**恒**有 mock ⇒ QA 看不见；
③ 消费的代码用 `as Notification[]` **类型断言**（运行时零检查）。

**判据（下次直接照这条查）**：
- 任何 mock handler 的路径**一旦出现在 OpenAPI 里** ⇒ 它的响应体必须
  **对着契约校验**（ajv + `components['schemas'][...]` 类型标注）。
  ⇒ 已加**棘轮**守卫：`devOnly ∩ 契约` 的端点清单钉死，新增即红。
- 「mock-only（没有契约可漂移）」是一张**会过期**的名单：端点起初没有
  契约，后来后端交付了真端点 ⇒ 名单**不会自己更新** ⇒ 漂移被藏住。
  ⇒ 名单项要跟着契约走，别信它自己。

**修法**：mock 响应体用 ajv 对着 OpenAPI 校验（`tests/mocks/handlers.test.ts`）；
契约端点的 mock 一律用 `components['schemas'][...]` 标注，**不用组件自有类型**
（组件自有类型就是漂移源）。


### E 工具 · 命令 · 浏览器

#### **缩进不是结构 ⇒ ⇒ ⇒ 解析源码层级要靠「括号嵌套」**（2026-11-30 · TODO-215 批）

`App.tsx` 里 `deliverables/signature-matrices` 那行**只缩进 2 个空格**（同级都是 6）
⇒ ⇒ ⇒ 「按缩进栈还原父子」的解析器把它后面三行（`pms` / `bedd` / `wizard`）
算成了它的**子路由** ⇒ ⇒ ⇒ 路由清单错 ⇒ ⇒ ⇒ ⇒ **闸门跟着错**（还绿）。

⇒ ⇒ ⇒ **规则**：解析嵌套结构（JSX / JSON / YAML）⇒ ⇒ ⇒ 用**括号嵌套**
（扫 `{` / `[` 的上下文栈 ⇒ ⇒ ⇒ 每个上下文记**自己**的键值）
⇒ ⇒ ⇒ ⇒ **跳过字符串与注释**（否则字符串里的括号会打乱嵌套）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与缩进、换行、行尾对齐**完全无关**。
⇒ ⇒ ⇒ **自检**：还原出的条数必须 == 源码里**关键字**出现的条数 ⇒ ⇒ ⇒ 对不上 ⇒ ⇒ ⇒ **报错**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （而不是「静默少查几条」）。

⇒ ⇒ ⇒ **同族的一条（2026-12-01 · bug-2263）**：**bash 里数组字面量的收尾 `)` 必须独占一行**
⇒ ⇒ ⇒ 写成 `)}` ⇒ bash **不**把它当数组（`)` 后面必须跟空白/换行）⇒ ⇒ ⇒ 整个数组退化成
⇒ ⇒ ⇒ **一个标量字符串** ⇒ ⇒ ⇒ `"${ARR[@]}"` 只展开成**一个**元素 ⇒ ⇒ ⇒ 闸门去查一个
⇒ ⇒ ⇒ **带左括号、根本不存在的文件** ⇒ ⇒ ⇒ ⇒ ⇒ **恒红**，且报错像「文档缺件」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **看不出是脚本自己坏了**。
⇒ ⇒ ⇒ **规则**：shell 里的结构由**收尾符**决定（与缩进无关）⇒ ⇒ ⇒ 改完数组**当场**
⇒ ⇒ ⇒ `declare -p ARR` 看一眼**元素数**（一个元素 ⇒ 退化了）。

#### **浏览器取证：抓不到 ≠ 没发生**（2026-11-25 · TODO-210 批）

三条**实测踩到**的坑（每条都让「看起来像前端没做」⇒ ⇒ ⇒ 其实是**取证方法**错了）：

① **抓请求体要按 URL 过滤，不是按 body 的内容** ⇒ ⇒ ⇒ 我按
`body.includes('apply-template')` 过滤 ⇒ ⇒ ⇒ 而 **URL** 才含那个串、body 里**没有**
⇒ ⇒ ⇒ 抓到 **0** 条 ⇒ ⇒ ⇒ 结论差点写成「前端没发 `unit_system_source`」。
⇒ ⇒ ⇒ **正确姿势**：包 `window.XMLHttpRequest`（`open` 记 URL + `send` 记 body）
⇒ ⇒ ⇒ **按 URL 过滤**。
② **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ ⇒ ⇒ **掉登录** ⇒ ⇒ ⇒ 要重登；
⇒ ⇒ ⇒ **页面内导航**（点菜单）**不掉** ⇒ ⇒ ⇒ 连续取证**全程点菜单**。
③ ⚠️ **一条 bash 里只有**第一个 `browse` 调用**有输出** ⇒ ⇒ ⇒ 后续调用的输出被吞
⇒ ⇒ ⇒ 看起来像「命令没生效」⇒ ⇒ ⇒ **每个 browse 调用单独一条 bash**。

⇒ ⇒ ⇒ 这三条的共同形状 = **「观测层坏了」被当成了「被测物坏了」**
⇒ ⇒ ⇒ 与本主题下一条（退出码被管道吃掉）是**同一个病**。

#### 部署期断言会**空转**（2026-11-11 · P9B-4）

FastAPI ≥ 0.141 改成**懒挂载** ⇒ `include_router` 进来的 router 在 `app.routes` 里
是一个**没有 `path` 属性**的包装对象 ⇒ 只遍历 `app.routes` **漏掉整棵子树**
⇒ 「生产里 mock 路由不得挂载」断言**升级后失效了，却一直绿**。
⇒ 判「某个路由在不在」要按 **OpenAPI 的实际路径**（版本无关）。

#### Do-Not-Repeat: 要报退出码的命令不接管道（2026-10-13，TODO-050）

```bash
#### Do-Not-Repeat: 「CI 在验」之前必须核对 CI 的**步骤清单**（2026-11-02，P9B-2F）

**本仓已两次**把「某个 CI job 覆盖了它」写成事实，而那个 job **根本不覆盖**：

1. 行锁的 PG 验证 ⇒ 被推给「CI fresh-PG api-drift job」⇒ 那个 job 的步骤是
   `alembic upgrade head` / OpenAPI 导出与漂移检查 / 迁移幂等脚本 / 可视化
   渲染器测试 / 前端 typecheck —— **一条后端 pytest 都不跑**；
2. p9_013 / p9_014 的引擎级测试（含降级环）⇒ 同样被推给同一个 job ⇒ 在 CI
   上永远 `pytest.skip` ⇒ **绿灯证明不了它们跑过**。

⇒ **false delegation 比没有测试更糟**：下一个维护者**不会**去补测试，因为他
以为 CI 在验 ⇒ 缺陷被静默保留 ⇒ 上一次「评审说已覆盖」变成下一轮的假前提。

⇒ 写「由 CI 覆盖」之前：**把那个 workflow 的 steps 逐条读一遍**（本仓：
`grep -n "run:" .github/workflows/*.yml`），确认它**真的**跑那条命令。
⇒ 引擎级测试（要 PG）在本仓**没有**自动化车道 ⇒ 文档里一律写「须在有本地
PostgreSQL 的机器上手动跑」，**不写**「CI 承担」。

#### Do-Not-Repeat: e2e / 浏览器 QA 里**不能**用 `page.goto` 导航（本仓 auth store 是内存态）（2026-11-03，P9B-3b）

本仓的 zustand auth store **是内存态**（防 XSS ⇒ 不落 localStorage）
⇒ **`page.goto(...)` 整页刷新会清 session** ⇒ `RequireAuth` 弹回 `/login`
⇒ 被测页面**永远渲染不出来** ⇒ 症状是「找不到表格行 / 元素 not found」，
而不是任何显式的登录错误。

⇒ 正确做法：登录后走 **SPA 菜单点击**（`getByRole('menuitem', {name})`）
—— 既有 6 个 e2e spec 的注释里**早就写着**这条约定，写新 spec 时**要抄**。
⇒ 同一条也适用于 gstack browse 的 QA 脚本（`browse goto` 会清 session）。

#### Do-Not-Repeat: gstack browse 的 `@eN` ref 对 antd 复选框会解析错位（2026-11-03，P9B-3b）

antd 的 `Table` 里**所有行复选框**都带**同一个** `aria-label="Select all"`
（表头那个也有）⇒ gstack browse 的「ref → aria 匹配」会把
「点第 1 行的复选框」解析成**表头的 Select all** ⇒ 一次点击**全选**。

⇒ 症状看着像**应用的 bug**（勾 1 行却选中了 6 行）⇒ 但用
**Playwright 的真实鼠标事件**复测是**正确**的 ⇒ 是**工具**的 ref 解析问题。
⇒ QA 脚本里勾选复选框**改用 `js` 直接点 DOM 节点**（确定性），
并用 Playwright 交叉验证 ⇒ 不要只凭 browse 的 ref 点击下结论。

#### Do-Not-Repeat: `alembic` / 契约类门禁的「基线」是**批末**才滚的（2026-11-03，P9B-3b）

`gate_08_openapi_contract.sh --check-baseline` 比的是
`pcs-backend/docs/openapi-baseline.json` ↔ 当前 `openapi.json`
⇒ **批中**新加端点 ⇒ 这一条**必然 FAIL**（它正是「契约面变了」的告警）
⇒ **不是**缺陷。

⇒ 正确顺序：批中跑 G-08 的**前三段**（regen + drift check）⇒
**批末**（SPEC 修订 + 债项登记之后）再 `cp openapi.json openapi-baseline.json`
⇒ 然后跑 `--check-baseline` 变绿。

#### compose 的 profile：**日常开发服务绝不加**（2026-11-12 · P10-A）

给 `worker` / `openldap` / `postgres` / `redis` 加 `profiles:` ⇒
`docker compose up` **不再起它们** ⇒ 破坏日常开发流程（而 compose 不报错）。
⇒ profile 只给**一次性任务**（如 `seed`）。
⚠️ 连带：① 一次性容器服务**必须挂源码卷** + `uv run --frozen`（uv 官方镜像
没有项目依赖 ⇒ 裸 `python` 立刻 ModuleNotFoundError）；② `depends_on` 的每个
服务都要在**该 profile 下可达**（compose **不会**隐式启动不在启用 profile
内的服务）。


#### E2E 的「通道」要由 **project** 决定，不能靠 env 开关（2026-11-12 · P10-A 评审 H-3）

通道（MSW 开/关）若由**进程环境变量**决定 ⇒ 它与 `--project=real-backend`
**无关** ⇒ 只跑 `--project=real-backend`（不带 env）⇒ 起的是带 MSW 的
server ⇒ 「真后端」用例**打到 MSW** ⇒ **假绿**（看着通过，实则从没碰过真后端）。
⇒ **两个 server 各起各的**（`webServer` 数组）+ **每个 project 各自的 `baseURL`**
⇒ 「真后端」在**结构上不可能**是 mock。
⚠️ 同族：**通道相关的开关要能「结构性地」保证**，别指望操作者记得带 env。

#### **`uv lock` 走官方源会超时 ⇒ ⇒ ⇒ 用镜像解析 + 手工把 URL 改回官方域名**（2026-11-30 · P10-E · E3）

本机 **`pypi.org/simple` 不可达**（实测 connection reset / 超时）⇒ ⇒ ⇒
`uv lock` / `uv add` 跑不完（`timeout 550` 被打死 ⇒ **exit 124**）
⇒ ⇒ ⇒ 但 **`pypi.org/pypi/<pkg>/<ver>/json`（JSON API）可达**
⇒ ⇒ ⇒ 且 **`files.pythonhosted.org`（CDN）可达** ⇒ ⇒ ⇒ ⇒ ⇒ **官方源不是全挂，是「索引挂」**。

⇒ ⇒ ⇒ 配方（三步）：
① `UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ uv lock`
   ⇒ ⇒ ⇒ **阿里镜像是 pypi 的纯透传**（`packages/<xx>/<yy>/…` 路径 + sha256
   ⇒ ⇒ ⇒ 与官方 JSON API **逐字一致**）⇒ ⇒ ⇒ ⇒ ⇒ 解析结果**可信**；
② 解析完把 URL **改回官方域名** ⇒ ⇒ ⇒ ⇒ ⇒
   `https://mirrors.aliyun.com/pypi/simple/` → `https://pypi.org/simple`
   `https://mirrors.aliyun.com/pypi/packages/` → `https://files.pythonhosted.org/packages/`
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **仓库里不留镜像**（写死第三方源是**信任决策**，不是便利）；
③ ⚠️ **本机 uv 0.11.2 写的锁会丢 `size` / `upload-time` 字段**
   ⇒ ⇒ ⇒ ⇒ ⇒ 全量重写 ⇒ ⇒ ⇒ ⇒ ⇒ diff **1792 行**（纯噪声）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **正确做法 = 只把新增的包块搬进旧锁**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 本次 **4 个包**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （attrs / interrogate / py / tabulate）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **diff 130 行**。

⚠️ **搬包块必须把新增包的「全部传递依赖」一起搬** ⇒ ⇒ ⇒
第一次只搬了 3 个（漏了 `attrs`）⇒ ⇒ ⇒ `uv lock --check` 报
「Dependency `attrs` has missing `source` field but has more than one matching package」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **判据 = `uv lock --check` exit 0**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （不是「看起来对」）

⚠️ `size` / `upload-time` 要从**官方 JSON API**取（镜像的 simple 索引**不提供**这两个字段）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 用 `curl` 取（`urllib` 会被 reset）。

#### **`files.pythonhosted.org` 从 docker 的 **bridge 网络**拉不动 ⇒ ⇒ ⇒ 手工 `docker build` 必须 `--network host`**（2026-12-01 · P10-F · F4-T2 · bug-2260）

锁里的包体 URL 指的是**官方域名** `files.pythonhosted.org`（⇒ ⇒ ⇒ 「不写死镜像源」的正解）
⇒ ⇒ ⇒ 而 `docker build` 默认走 **bridge** 网络 ⇒ ⇒ ⇒ 实测**从 bridge 拉不动**
⇒ ⇒ ⇒ 构建被**静默中断**（日志停在 `Downloading …` 那一行 ⇒ ⇒ ⇒ 没有报错 ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **看起来像「构建卡住」**，实际是**网络不通**）。

⚠️⚠️ **但 `--network host` 也不是「就正常」**（2026-12-01 实测）：
host 网络下**能连上**，⇒ ⇒ ⇒ 但**极慢** ⇒ ⇒ ⇒ 单个包（`reportlab` **1.9 MB**）
⇒ ⇒ ⇒ **600 s 都没下完** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ `uv sync --frozen` 报**
`Failed to download … due to network timeout`（`UV_HTTP_TIMEOUT` 默认 600 s）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ 「失败快比重试久好」的默认 600 s 在这条链上不够**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ 手工构建要带**
`--build-arg UV_HTTP_TIMEOUT=1800`（Dockerfile **已经**把它做成 build-arg ✔）。

⚠️ **两个已存在的正确做法**（别重复踩）：
① `docker-compose.yml` 的 `build.network: host` ✔（早就这么设了）
② `Dockerfile` 头部的**用法注释**以前**没写** `--network host` ⇒ ⇒ ⇒ **已补**（2026-12-01）。

⚠️ **顺带**：本机 `pypi.org/simple` **不可达** ⇒ ⇒ ⇒ `uv lock` 只能带
`UV_INDEX_URL=…/mirrors.aliyun.com/pypi/simple/` 跑 ⇒ ⇒ ⇒ ⇒ **写出来的锁会带镜像 URL**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须按三步配方回改**（镜像解析 → **URL 改回官方** → **只搬变更的包块**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 细节见本节上面那条（§E 的 `uv lock` 条目）。



### F 流程 · 断言 · 协作

#### 口径要钉死 + **与别的口径的差异要写明**（2026-11-11 · P9B-4）

同一个词在两处含义不同 ⇒ 迟早打架。实测两个：**删除门禁**（`_collect_references`）
**含**状态点（状态点会阻塞删除）；**📎×N 引用数**（`reference_count`）**不含**
状态点（那是物流自己的子表）⇒ ⇒ **两个数字不是一回事** ⇒ SPEC 里必须写明
（「引用 0」**不等于**「可以删」）。

#### 断言前先实测（2026-10-19，P9-Prep ADR 审查归纳）

**写结论、写建议、写「现状是 X」之前，先跑一条命令确认 X。** 本轮**审查方**与**作者方**
各犯同一种错，且是镜像：作者在 ADR §⑥ 自我更正两处未验证断言（`record_hash` 覆盖
21 张表 / `finalize_calc_record` 是唯一收口），审查方则基于假设给了两条错建议。

已犯的具体形态（每条都是「看起来显然所以没验」）：

| 断言 | 实测 | 错在哪 |
|---|---|---|
| 「persist→finalize 窗口内走 `updated_at` 分支，仍受保护」 | 两次 flush 之间**无 commit** ⇒ 并发看不到该状态；且 INSERT **不触发** `onupdate`，那一刻 `updated_at` 是 **NULL** | ① 把「代码里赋值过」当成「并发可观察」② 混淆 INSERT 与 UPDATE 的 `onupdate` 语义 |
| 「TODO-047 可能未创建 / 已被占用」 | `TODOS.md:600` 实有 `### TODO-047`，且是当前最高编号 | 没查就下判断 |
| 「`record_hash` 覆盖全部结果表」 | 29 张 `*_result(s)` 里只有 19 张有 | 从 mixin 结构**推**覆盖范围，没枚举表 |

**三条可操作的判据**：

1. **「某状态能否被并发观察」不能只看赋值顺序，必须看事务边界。**
   `flush() ≠ commit()`；`INSERT` 不触发 `onupdate=func.now()`，`updated_at` 在
   纯 INSERT 后是 NULL。
2. **「覆盖率 / 编号 / 计数」一律用脚本枚举，不手数、不从结构推。**
   手数我已经错过一次（18/11/12 → 实为 19/10/11），错三个数。ADR 应附复核命令。
3. **断言落进文档前，先确认引用目标存在**（文件、行、TODO 条目号）。
   `grep` 一次的成本远低于让下游实施者去追一个不存在的目标。

> 与 `TODO-050` 同源：**观测层只有一处**。那句「观测退出码的那一层」在这里的对应物是
> 「验证现状的那一层」—— 也是只能有一处，且必须是真的那次。

#### 读评审结论（2026-10-14）

评审的 finding 在**问题识别**层面可靠，在**修复建议**层面必须逐条核验其前提。
本轮三处修正都是「建议方向对、机制的前提在本仓不成立」：

| # | 建议 | 不成立的前提 | 实测 |
|---|---|---|---|
| 1 | 「签名进 `_content_hash` 会破坏去重，故须重排 `store_rendered`」 | 签名不在 hash 里 | `_content_hash` 哈希 Blocks+style+format+ctx |
| 2 | 「重跑/卸载会复活孤儿循环」 | 重跑不可达 | 按钮 `disabled` 已拦死；卸载才是唯一可达触发点 |
| 3 | 「把 add+commit 提到入队之前」 | task_id 可后回填 | ARQ 的 task_id 由入队生成 → 必须入队前**自选** `_job_id` |

⚠️ **推理正确但前提错误的建议，比推理错误的建议更危险** —— 它读起来更可信。
所以：把 finding 当「要修什么」读，**不要**当「怎么修」读。

**报告说 N 份，实际可能是 N+1，且第 N+1 份的注释在说谎**（2026-10-19，评审 #19/#24/#27）：
- 「两份输出格式白名单」→ 实际**四份**，且 `report_service` 那份注释写着「取自
  `watermark.EXPORT_FORMATS`」而代码是硬编码字面量；另有第五处 `_MEDIA` 缺 csv
  且**静默兜底**成 octet-stream。
- 「后端不接 status 参数」→ 后端确实不接，但前端**还多发了一个虚构的
  `report_type`**（模型无此列）。
- 「mock 落后于契约」→ 落后的是 mock，但**后果不止于 mock**：管道等级页读
  `pipe_class_id`、真后端返 `class_id` ⇒ **生产上是坏的，是 mock 一直遮着**
  （bug-180）。

⇒ 动手修之前先把「清单」数一遍；清单里每份的注释都当**待验证的代码事实**。

#### 不给「事件顺序」加 CI 守卫（2026-10-06, 用户裁决）

- 事件总线的 **claim 与派发顺序**无自动化守卫，靠测试可失败性人工验证（把 savepoint
  包裹撤掉跑一遍，确认用例会红）+ `events.py::emit_event` 的注释说明理由。**不加**
  静态/CI 守卫 —— 那类守卫容易变成「看起来在保护顺序、实际靠字符串匹配」的形式，
  反而**鼓励把顺序问题掩盖成测试问题**（见 `test_cia_event_decoupling.py` 的 AST 守卫
  教训：grep `self.fsm.transition(` 那个守卫从写下起就恒为真）。

#### 验收基准：禁自证循环，查标准先翻附录数值表（bug-133/134, 2026-10-05）

- **禁自证循环**：「PCS 输出 vs PCS 旧输出」不是验收。T5 的 `xls_reference` 三值在 XLS
  全表不存在，是旧代码输出反抄（差 10.8 MJ）→ 假 PASS。**验收基准必须走独立代码路径**
  （不共用被测函数/ORM/CONFIG），只共享「输入量」和「标准常数」。
- **查标准先翻附录数值表**：GB 30251-2024 §6.1.5 只说「炼油用电用等价值」，但
  **附录 A 表 A.1 直接给数值**：电等价值 0.21 kg标油/kWh = 8.792 MJ/kWh（不是
  「按上年煤耗」需要外部数据）。附录A 的 MJ 列 = kg标油 × 41.868 导出。
  下结论前先 `pdftotext -layout <标准pdf> - | sed -n '<行号>,<行号>p'` 翻附录，
  别在正文的方法描述上推测系数区间。**正文只给方法、附录给数值** 是国标常态。
- **XLS 可作输入不可作基准**：`sample/SAMPLE-01*.xlsx` 的设备清单/消耗量是有效工程
  数据（可作输入），但其折标计算结果不可作验收基准（多处偏离附录A：电 +23.8%、
  循环水 +67%、除氧水 +41.5%）。用户裁决 2026-10-05 已书面确认。
- **残差非零是好信号**：基准用标准原值 3182 MJ/t、PCS 用推导 76×41.868=3181.968，
  残差 0.001% 恰好证明推导路径正确。若强行凑 0 就失去独立检验价值。

#### 计划文档引用的机制可能根本不存在（2026-10-05）

- **写代码前 source-verify 计划里提到的每个符号**。D4 裁决 4A 通篇引用
  `emit_event()` 和 listener 机制，plan 读起来像既有设施 —— 实际
  `grep -rn "def emit_event" app/` **零命中**，`app/core/` 下也没有任何
  event 基础设施。CIA 引擎（`app/services/cia_engine.py`）本身存在，
  但 `grep "snapshot|reverse|rollback|prev_|old_value"` 零命中 ——
  **反向恢复连基础都没有**。
  → 计划文档描述的是**目标态**不是现状，读的时候要当 aspirational 看。

- **「事实基础」表也不是已核验的真相**（2026-11-16 · P10-B 计划自查 + hermes 第三视角）：
  P10-B 计划的「事实基础」**20 行里有 4 行是错的** —— ① 折标煤系数表名写成
  `pcs_toe_conversion_factors`（真身是 `config_energy_conversion_factors`；
  前者是**吨油当量 TOE** 表）② E2E-002 的端点写成不存在的 `POST /api/v1/imports`
  ③ E2E-001 说清单「自动生成」（仓里没有这条自动逻辑）④ E2E-018 的两库口径漏了
  「**一库一个进程**」。
  ⇒ ⚠️ 最毒的一种是「**结论对、依据错**」：折标那条的结论「迁移就位 ⇒ E2E-008 不缺」
  是**对的**（`p7_s3_004` 确实 INSERT 了系数行），但**表名写错** ⇒ 只核结论不核依据
  ⇒ 会把错的依据继续抄进实现。
  ⇒ **⇒ 开工第一步：逐条重核「事实基础」**，每条核到**当前**的源码/库
  ⇒ 与计划不符就**改计划**（不是改实现去迁就计划）。
- **新加 `conftest.py` 前先查目录里有没有住客**（同上 · hermes P1-5）：
  `tests/e2e/` 已有 `test_sim_three_entry_consistency.py`（12 条**无 skip** 的既有用例）
  ⇒ 在那儿放新 `conftest.py` ⇒ 它的 autouse / skip 逻辑会**静默改掉**那 12 条的行为
  ⇒ ⇒ **换到兄弟目录**（`tests/e2e_flows/`）⇒ 既有文件一个字节都不动。
  ⇒ 同款判据：**凡「目录级」的东西（conftest / pytest.ini / marker 注册 / addopts），
  它的作用范围是整个目录树** ⇒ 落笔前先 `ls` 那个目录。

#### Do-Not-Repeat: 一条 commit 要确定绿（2026-10-27）

TODO-080（取消路径 / 真覆盖）与 TODO-087（快照真的装数据）本想拆成两个 commit，
但 **TODO-086 的返工用例断言「本次变更前的哈希 = h1」** ⇒ 只有快照真的装了数据
才**确定性**成立（否则两个 ACTIVE 快照 + 同秒 `created_at` ⇒ `ORDER BY` 先后
**不确定** ⇒ 用例**随机红**）。

⇒ 若 A 依赖 B 才能让**既有用例**确定通过 ⇒ **合并落地**，别拆 —— 否则历史里留下一个
flaky commit，而 flaky 会传染（谁 cherry-pick 谁中招）。

#### Do-Not-Repeat: 判据要用「真实可判定」的条件（2026-10-27，bug-2086）

拿一个**从不被写**的列当门禁 ⇒ 门**永远不触发** ⇒ 那条业务约束**事实上不存在**
（而且没人发现 —— 因为「不拦」看起来像「正常」）。
⇒ 门禁的判据必须**查得到**（「记录有没有被一张 APPROVED 的交付物绑定」这种
可查询的条件），不能是「某个标志位」。

⚠️ 同族：`getattr(rec, "record_id", None)`（bug-2081 / bug-2088）—— 各表的
**主键列名不同** ⇒ 那个 `getattr` 在别的表上**恒为默认空值** ⇒ 查不到快照 /
审计链断。⇒ **主键一律用「调用方传入的那个」**（`db.get(table, pk)` 的 `pk`
**就是**主键）。

#### Do-Not-Repeat: 同名 ≠ 同一个类（2026-10-27，TODO-089 / bug-2079）

仓里有两个**同名** `PcsError`（`app/core/errors.py` 与
`app/services/exceptions.py`）⇒ `except service.PcsError` **捕不到** core 抛出的
错 ⇒ 全仓 55 处 `except` 是**潜在漏网** ⇒ 业务错误（404/409/422）**静默变成
500**（看起来像「服务端挂了」，实际是「异常没被接住」）。

⇒ 「让一个变体**继承**另一个」只解决**一个方向**（`except base` 捕得到子类，
**反之不行**）⇒ 要「两个方向都捕得到」，只能**合并成一个类**（别名）。
⇒ 合并时**必须同时吃两种调用风格**（`PcsError("CODE","消息",400)` 与
`PcsError("消息", code=…, status=…, details=…)`）⇒ 用**位置参数个数**判风格
（core ≥2 个位置参数 ⇒ core 风格；1 个 ⇒ service 风格），并让**子类自己声明的
`code`/`status`** 优先（否则 100+ 个子类全退化成 `PCS_ERROR`/`422`）。
⇒ 核对时**逐个 import 路径**看（`from app.core.errors import PcsError` 与
`from app.services.exceptions import PcsError` 是两个**名字**，
`from x import PcsError as CorePcsError` 又是第三个）。

#### Do-Not-Repeat: 判据变严 ⇒ 必须配「逃生口」（2026-10-27，TODO-082 已知代价）

把「已对外生效」的门换成**真实可判定**的条件后 ⇒ 变更单一批准，该记录就**再也
走不了普通撤销** ⇒ 这个代价若只是「**告知**」，用户遇到的就是**死路**。
⇒ 凡是「收紧判据」的改动，都要问一句：**被挡的人还有哪条路？那条路通不通？**
⇒ 用**端到端用例**钉住「替代路径真的通」（只测「门拒了」不够 —— 那正是
「代价 = 死路」时的样子）。
⚠️ 顺带查清：`close_on_approved` **只关记录**、**不**把单推成 APPROVED（那是
`sign_step` 的动作）⇒ 派生标记（`locked_by_deliverable` 列）必须照**真相字段**
（`deliverables.sign_status == APPROVED`）写，否则列与门禁会变成**两个真相**。

#### Do-Not-Repeat: 「反向变更」也需要**先有变更**（2026-10-27，用户裁决）

`create_change_notice` 要求记录处于 **CHANGED** ⇒ 一条**已对外生效**
（CHECKED）的记录**建不了** CHANGE_REVERSAL 反向单 ⇒ 看着像「撤回已发布内容
没有路」。用户 2026-10-27 裁决：**这是正确的**。

⇒ **反转本身就是一次变更**：先把数据改回原值（发起变更 ⇒ CHANGED）⇒ 再开
反向变更单走**正常的 3 级矩阵**。
⇒ ⚠️ **别**加「允许对已发布记录直接开反向单」的特例 —— 那等于给已发布记录开
一条**绕过 3 级校审**的后门（同「作废不关记录」的原则：**单据的效力只能来自
它自己的审批**）。
⇒ 推论：**「流程走不通」先怀疑流程本身对不对**，别急着开特例。

#### Do-Not-Repeat: 改一个决策要改它的**所有落点**（2026-10-27，P9B-2 两轮审查）

一个裁决在文档里通常有 **3~5 处**落点：摘要 / 裁决表 / 任务正文 / 测试断言 /
组件注释 / 浏览器回归清单。⇒ 只改**最显眼的那处** ⇒ 其它落点变成**反向残留**
⇒ 执行者读到会**照着做反的**。

P9B-2 的实例（两轮审查各抓到一次）：
- 第一轮：改了 T4 的**断言 10**（送审没有角色选择器）⇒ **断言 5 / 断言 7**
  还写着「有角色选择器」⇒ 同一个测试文件里两个矛盾断言。
- 第二轮：划掉了**裁决表**的 R-6 ⇒ **事实基础**的旧文段与 **T4 组件骨架的
  注释**还在说「这三个按钮没有端点 ⇒ 禁用」⇒ 执行者照骨架写会渲染三个禁用按钮。

⇒ **改决策时，先 grep 这个关键词/编号，把所有落点一起改**（本仓的 `grep -rn`
一次就能列全）⇒ 或者**在同一处**写「旧文已被推翻，见新裁决」，别留平行的旧句。

⚠️ **2026-12-01 实例（这条规则没被执行 ⇒ 守卫反咬）**：TODO-212 真镜像实测把
compose 的 `migrate` / `seed` 从 `uv run --frozen` 改成**直用镜像里装好的
`/opt/venv`**（`uv run` 在容器里**挂死 6 分钟**）⇒ ⇒ ⇒ 但
`tests/scripts/test_compose_test_profile.py::test_seed_uses_the_frozen_uv_entrypoint`
**仍在断旧 entrypoint** ⇒ ⇒ ⇒ 而且上批的**全量测试跑在改动之前** ⇒ ⇒ ⇒
「6253 passed / exit 0」**不覆盖**那次改动 ⇒ ⇒ ⇒ ⇒ **假绿**（bug-2253）。

⇒ ⇒ ⇒ **三条补充**：① **守卫也会是「落点」** ⇒ ⇒ ⇒ 改 entrypoint / 命令行 /
配置 ⇒ ⇒ ⇒ 先想「有没有守卫在断它的**形状**」⇒ ⇒ ⇒ 守卫要跟着改成断**新**形状
（不是删掉）⇒ ⇒ ⇒ ② **全量测试必须在改动落地之后跑** ⇒ ⇒ ⇒ 「改动前跑的绿」
**不算**这次改动的证据。
⇒ ⇒ ⇒ ③ **工具的「判据」也是「落点」**（2026-12-01 · bug-2255）
工具判「这条闭了没」若用**启发式**（标题里的 `✅` / 状态行 /
「正文里只有一个 ✅ 小节」），而台账里另有一张「已关闭」表
⇒ ⇒ ⇒ **同一件事两个真相** ⇒ ⇒ ⇒ 实测 `TODO-197b` 正文里**恰好只有一个**
✅ 小节 ⇒ ⇒ ⇒ 被判成「整条已闭合」⇒ ⇒ ⇒ 而它**根本不在** closed 表里
⇒ ⇒ ⇒ ⇒ **判据只认唯一真相源**（closed 表）⇒ ⇒ ⇒ 启发式一律删掉
⇒ ⇒ ⇒ ⇒ 另：台账与正文**互相矛盾**时（closed 表说闭了、正文说还开着）
⇒ ⇒ ⇒ ⇒ ⇒ 保守方向 = **移出 closed 表**，绝不把还开着的活埋掉

#### ARQ 端点：**队列不可达 ⇒ 当场 503，不是 202**（2026-11-16 · P10-B 计划复核）

`POST /api/v1/report/generate` ⇒ `create_pool(RedisSettings…)` 连不上 ⇒
**抛 503 `REPORT_QUEUE_UNAVAILABLE`**（`report.py:196-207`）⇒ 那行被就地标 `FAILED`
（不留孤儿 PENDING）；`report-builder .../execute` 同理（`report_builder.py:417-432`）。
⇒ ⇒ **「先 POST 拿 id、再轮询 status」这条测试写法在无 Redis 时根本走不通**
（连 id 都拿不到）⇒ 别把它写进计划当「两段式」。
⇒ 正确拆法：① HTTP 段断 **503 + 那行被标 FAILED**（这是**真实的 fail-closed 行为**）
② **直调 worker 任务体**产出文件（`ctx` 里塞 `session_factory`，**不是** `ctx["db"]`）
③ 产物断言（status/hash/download 字节数）。

#### **并发判据「被挡住了」本身是假闸门 ⇒ ⇒ ⇒ 必须看它卡在**哪条语句**上**（2026-12-07 · 批 D · bug-2291）


PG 车道要证「`sign_step` 真的锁读了 `deliverables` 行」⇒ 最初的判据是
「连接 A 持 D 行锁 ⇒ 连接 B 的 `sign_step` **被挡住**」。

⚠️⚠️ **这个判据在修复前也是绿的**（2026-12-07 变异实测）：
不锁 D 行时，B **照样**会被挡住 —— 只是它一路锁到版本行 ⇒ ⇒ ⇒
最后卡在**那条 UPDATE** 上 ⇒ ⇒ ⇒ 「被挡住」证明不了「锁读的是 D 行」。

⇒ ⇒ ⇒ **必须再问一句「它卡在哪条语句上」**：
读 `pg_locks`（waiter 的 backend pid）⇒ ⇒ ⇒ **修复前** `deliverable_versions`
**已在锁表里**（它已经越过 D 了）⇒ ⇒ ⇒ **修复后**版本行**还没被碰**
⇒ ⇒ ⇒ 断言「waiter 被挡住时**还没碰过版本行**」⇒ ⇒ ⇒ 这才钉住
「D 锁在 V 锁**之前**」。

⇒ ⇒ ⇒ **通用形状**：并发用例的判据要能区分「**因为正确的原因**被挡住」
与「**因为别的写**被挡住」⇒ ⇒ ⇒ 否则变异时**照样绿** ⇒ ⇒ ⇒ **假闸门**。
⇒ ⇒ ⇒ 配套：`pg_stat_activity.query` 有 **1024 字节截断** ⇒ ⇒ ⇒
长 SELECT 里看不到 `FOR UPDATE` ⇒ ⇒ ⇒ **别拿它当判据** ⇒ ⇒ ⇒
改读 `pg_locks` 的**表名 + 锁模式**。

---

## 归档自 cerebrum.md · 2026-12-16 · 裁决实施批 H（腾体积 · 条款 ①）

> 原文逐字保留 ⇒ ⇒ ⇒ **归档 ≠ 作废** ⇒ ⇒ ⇒ 命中关键词却搜不到 ⇒ ⇒ ⇒ 来这里 grep。

## 补充：三条容易忘的实测结论（2026-10-31 ~ 2026-11-01）

- **同进程改 `os.environ['DATABASE_URL']` 跑第二个库 = 没跑**（2026-11-01 实测打脸）：
  `alembic/env.py` 用的 `settings` 是 **pydantic 缓存实例** ⇒ 进程内第二次改环境变量
  **不生效** ⇒ 第二遍连的仍是第一个库。而 `upgrade` 是幂等的 ⇒ 两遍都打印同一个
  `(head)` ⇒ **输出无法区分** ⇒ 据此写的「三库已验」是**假证据**（`pcs_test` 实际
  停在旧 revision，是评审员直查库才发现的）。
  ⇒ 验多库**一律每库一个独立进程**，且**必须直查库的 `alembic_version` + 目标列存在性**，
  不能只信命令输出。`CLAUDE.md`「进程内派生 URL」的配方只适用于**单库**。

- **`information_schema` 不受 `search_path` 约束**（2026-11-01 降级环测试实测）：
  隔离 schema 测试里查 `information_schema.columns` / `tables` **必须**加
  `table_schema = current_schema()` ⇒ 否则 public 库的同名表列会**跨 schema 相加**
  ⇒ 断言值随 public 的迁移状态漂移（测试写时 public 恰在旧版本 ⇒ 绿，public 升级后必红）。
  普通表查询（`SELECT ... FROM signature_matrices`）**受** `search_path` 约束
  ⇒ 两类查询**别混用同一直觉**。

- **多 agent 并发评审会打爆 5h API 配额（429/1308）**：`ce-code-review` 这类 11-agent
  并发批在本账户上撑不过几分钟，且**重试越猛配额窗口结束越晚**（reset 时间被推后）。
  ⇒ **恢复姿势 = 小批串行重派（1~2 个在飞）**；首轮失败的部分进度会丢，但**产物以磁盘为准**；
  报告归档按 `docs/ce-code-review/<run-id>/` 惯例（`full.diff` 不入库）。
  （2026-10-29 P9B-2 整批评审实测，见 `docs/ce-code-review/20261028-074842-e15c26e8/README.md`）
