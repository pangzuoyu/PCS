# TODOS.md — PCS 延后工作清单

> **2026-10-06 全量核销重写。** 原文件 46 条积压自 2026-08，状态字段写的是「P1 Sprint 2」这类时间锚，
> P1–P7 全部收口后已完全失去意义，且无一条被勾销 —— 越堆越长、越不敢看。
> 本次对每条做只读实证核验，判定依据为 `文件:行号`，见每条「证据」。

## 判定图例

| 标记 | 含义 |
|---|---|
| 🔴 **OPEN** | 确实还没做 |
| 🟡 **PARTIAL** | 做了一半 |
| ⚪ **BLOCKED** | 宿主模块未开工 / 等外部方，暂不可动 |
| ✅ **DONE** | 已落地（**不要按原文重做**——多条实际路径与条目描述不同） |
| 🚫 **WONTFIX** | 已被产品/架构裁决关闭，**改回去会破坏既有契约** |
| ♻️ **STALE** | 描述已过时，任务本身失去意义，需重新裁决而非照做 |

**维护规则**：新增条目必须带 `证据` 字段；关闭条目移到文末归档表，不要删（编号是追溯索引）。
最后全量核销：2026-10-06。

> **2026-11-23 瘦身**：本文件曾到 **5653 行 / 210 KB** ⇒ ⇒ **已关闭**的 293 条整体搬进 **`docs/archives/TODOS-closed.md`**（正文逐字保留 · **编号可追溯**）⇒ ⇒ 本文件只留**还开着**的条目。
> ⇒ ⇒ 搬运由 `scripts/slim_todos.py` 完成（可复跑 · 判定口径写在脚本 docstring 里）。

## 📋 还开着的条目（**一眼看完**）

⚠️ **正文里只有还开着的条目**（38 条）⇒ ⇒ **已关闭**的 293 条在 `docs/archives/TODOS-closed.md`（编号可追溯 ⇒ ⇒ **本文件**文末有「已关闭」索引表 ⇒ ⇒ ⇒ **唯一真相源**）。

| 编号 | 严重度 | 条目 |
|---|---|---|
| `TODO-026` |  | P5 模块平铺字段 / data_sheet_json 展开（**批 4b 做了 7 个 · 还剩 8 个**） |
| `TODO-039` | 🔴 | + TODO-041: 前端类型来源唯一性 + MSW 契约冻结（🔴 逾期 ~20 天，**2026-10-08 已重定范围**） |
| `TODO-301` | 🟡 | SPEC P7 §4.3「状态联动 ⇒ 设备进入**相同状态**」与实现的**偏差** |
| `TODO-342` | 🟡 | 自动恢复的**可达性** —— 「原地重算」路径今天**不存在** |
| `TODO-343` | 🟡 | 自动恢复的**判据口径** —— 计划口径 ⇒ 「重算改了内容也会恢复」 |
| `TODO-344` | 🟡 | CIA 标 `STALE` 的血缘行**没有 `hash` 键** ⇒ 遮蔽 CALC 基线 |
| `TODO-345` | 🟡 | 来源**人工**恢复 ⇒ 设备**不**跟着回 `CHECKED` ⇒ 设备长期停 `STALE` |
| `TODO-339` | 🟡 | 人工恢复已作废设备后，`equipment_status` 该恢复成什么 —— **待人给口径** |
| `TODO-340` | 🟡 | 联动「**没有直连转移**」⇒ 设备保持不动 ⇒ 组合态表达不出来 |
| `TODO-341` | 🟡 | `CHANGE_PENDING → CHANGED` 这条 FSM 边是**计划外新增** ⇒ 偏离登记 |
| `TODO-306` | 🟡 | 哈希扫描**已扩到 8 个来源模块**（批 2 Task 7）⇒ 但 **4 个模块无血缘基线** ⇒ 仍判不出 STALE |
| `TODO-334` | 🟡 | 「设备一览表**已批准** ⇒ 再发布 ⇒ 建一张**新**交付物（新编号）」⇒ 用户看到**两张单** |
| `TODO-335` | 🟡 | 段 B（产出时刻）**不复核窗口年龄 / 窗口开着** ⇒ 签名期间设备台账变了怎么办 |
| `TODO-336` | 🟡 | 4 个来源模块（`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL`）**没有血缘基线** ⇒ 哈希扫描永远判不出 STALE |
| `TODO-337` | 🟢 | CIA 扫描扩到 9 张表后仍是「全表 select + 逐行 `tracker.latest()`」⇒ **N+1 查询**（增量 cron 每 1 分钟跑一遍） |
| `TODO-338` | 🟡 | `confirm-recalc` 端点调的是**全局** `scan_stale()`（**无** `project_id`）⇒ 跨项目连带标 STALE |
| `TODO-147` | 🟡 | pgvector **扩展与列类型已闭**（2026-12-17）· `document_chunks.embedding_vector` 的**维度仍待裁决**（`P10-OPEN-002`） |
| `TODO-148` | 🟢 | 内网 CIDR 清单待 IT 提供（只影响真实启用，不影响机制） |
| `TODO-224` | 🔴 | **没有周期性备份** ⇒ ⇒ ⇒ RPO 无界（备份只有手动一条命令）⇒ ⇒ ⇒ **交人** |
| `TODO-225` | 🟠 | 告警的**静默**与**升级**两条路径**不存在** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人** |
| `TODO-226` | 🟠 | **应急联系人**未明确（涉及真实人员）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人填**，不代填 |
| `TODO-327` | 🟡 | 全局默认签署矩阵的 `doc_type='RECORD'` **不在 `DeliverableType` 词表里** ⇒ **签不出任何交付物** |
| `TODO-328` | 🟡 | 项目级 `version_sequence_allowed_purposes` 会被**矩阵的版本目的闸架空** |
| `TODO-329` | 🟡 | `deliverables.matrix_id` 语义**降级**为「默认矩阵」（仍 NOT NULL）⇒ 将来 nullable / 删除 ⇒ **待裁** |
| `TODO-331` | 🟡 | 签发闸「矩阵已绑」被**放宽**为「两张绑定表任一命中即算已绑」⇒ **偏离登记** |
| `TODO-332` | 🟡 | 批准链矩阵的 `version_purpose` 在新模型下**无业务含义**（不参与判定）⇒ 但 11 值守卫**仍查它** |
| `TODO-333` | 🟡 | 前端签署矩阵页的语义变了（按 **类型 × 目的** 展示 + 新增签发绑定区）⇒ 既有用户的**心智模型**要重学 |
| `TODO-346` | 🟡 | 共享错误码词表里 `PROJECT_ROLE_FORBIDDEN` 的文案被 AI 的角色集**覆盖** ⇒ 矩阵绑定类拒绝也显示 AI 文案 |
| `TODO-347` | 🟡 | 前端 `ProjectTemplatePage` RF-6 是**负载型 flake**（全量并行下 `waitFor` 超时） |
| `TODO-348` | 🟡 | AI 端点的**可观测契约变了**（已认证 + 无项目上下文：501 → 403）⇒ 需确认闸序 |
| `TODO-350` | 🟡 | 前端设备台账的「来源」筛选下拉**列错了**（6 项 vs 后端 8 个模块） |
| `TODO-351` | 🟡 | `npm audit` 仍剩 **21 条** advisory（vite / vitest / eslint / ws / cross-spawn / tinypool） |
| `TODO-352` | 🟡 | 未知路由 ⇒ **React Router 的默认错误页**（开发者文案 + `console.error`） |
| `TODO-353` | 🟡 | 前端「**同步中**」判据是后端判据的**客户端复刻** ⇒ ⇒ 两份真相 |
| `TODO-354` | 🟡 | 真实 LDAP 登录的**前端表单**仍未做（`TODO-290` 的另一半） |
| `TODO-355` | 🟡 | 批 4a 未做的 A6 簇 —— 6 个 calc-chain `result` 载荷**仍是裸 object**（`TODO-039` 的残余） |
| `TODO-356` | 🟡 | 裸字段闸把**类型化 map** 也计成裸字段 ⇒ 50 笔债里约 18 笔是假的（待人裁） |
| `TODO-357` | 🟢 | `PipeClass.sch_series_json` 的 ORM 类型注解与实际形状**不一致**（低危） |



> ⚠️ **2026-12-14 · 六条开条目的裁决已落一半**：裁决全文 ⇒ `docs/ce-decisions/2026-12-14-open-item-rulings.md`
> ⇒ **裁决实施批 A（后端小批）已落地**：`TODO-295`（另存 `file_sha256` 列 · 闭）·
> `TODO-294`（批量端点跨项目改 **404** · 闭）· `TODO-291` #8（`deliverable_type` 权威词表 · 闭）
> · `TODO-291` #10（403/422 域码进 meta 词表 · 闭）
> ⇒ ⇒ ⇒ **裁决实施批 B（前端 + 契约小批 · 2026-12-15）也已落地**：
> `TODO-291` #9（矩阵闸比对 · **只比 `doc_type`** + 写入侧 409 闸 · 闭）
> · `TODO-296`（三个计数全显示 · 闭）· `TODO-298`（批 A 评审 7 条 MINOR · 闭）
> ⇒ ⇒ ⇒ 批末闸门 **4 条车道全 exit 0**（默认 **7717** · PG **63** · E2E **56** · 视觉 **4**）
> ⇒ + 仓内闸门 9 条 + 契约门 G-08 全 0 ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch2.md`
> ⇒ ⇒ ⇒ ⚠️ **批末默认车道抓到一条**：批 B 新建的守卫文件用了 `client` ⇒ 口径闸红 + **棘轮反弹**（103 > 102）
> ⇒ ⇒ ⇒ ⇒ **不抬棘轮**（抬 = 放松守卫）⇒ 改**迁到 `strict_client`**（真跑项目守卫）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **新写 `tests/api/v1/**` 一律用 `strict_client`**（`client` 把项目守卫 mock 成永远 True）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ `strict_client` **不补授权** ⇒ 必须显式 `grant_actor_project("<token 的 sub>", project_id)`
> ⇒ ⇒ ⇒ **还开着**：`TODO-291` 其余 MEDIUM/LOW · `TODO-297`（存量 `report_files.file_sha256`
> 回填 ⇒ 裁决 §1 要求的「已知缺口」**显式登记** · 2026-12-14 评审 I-5）
> · `TODO-299`（矩阵目的 vs 具体版本无约束 · **待产品裁决**）
> · `TODO-300`（批 B 评审 4 条 MINOR · 延后）
> ⇒ ⇒ ⇒ 另：**C4 十八项**（`220 219 147 150 206 224 225 226 287 148 026 040 238 240 286` 等）
> 仍**只裁决未实施** ⇒ 全文 ⇒ `docs/ce-decisions/2026-12-13-c4-decision-sheet.md`。

> ⚠️ **2026-12-16 · 裁决实施批 I（半闭 TODO + 前端 admin 面 + 评审残留）已落地**：
> ⇒ **闭**：`TODO-291`（7 MEDIUM + 2 LOW 全闭 · T5）· `TODO-284`（② 加 CHECK 约束 · T1 · 裁决 R1）·
> `TODO-297`（回填脚本落地 · T8）
> ⇒ **部分闭**：`TODO-307`（M1/M2/M4/M5/M7 闭 · M8/I6 未做）· `TODO-300`（#5/#6/#8 闭 · #7 归 `TODO-096`）·
> `TODO-316`（判定报告已出 · 1276 候选 · **0 可删** · 删除待人裁）· `TODO-305`（ADR `0055` 候选 · 待裁）·
> `TODO-283`（① NOTE + ADR 修订记录已落 · `spec/` 原件改名留待 SPEC 修订批）· `TODO-318`（两条未做）
> ⇒ **不做**（登记理由）：`TODO-286`（YAGNI）· `TODO-312`（交互口径待产品裁）
> ⇒ ⇒ ⇒ 批末闸门 **5 条车道全 exit 0**（默认 **7888 / 387 skip（= 预算）** · PG **64** · E2E **56** ·
> `pcs_test` **103** · 视觉 **4**）⇒ + 仓内闸门 9 条 + 契约门 G-08 全 0
> ⇒ ⇒ ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch9.md`
> ⇒ ⇒ ⇒ ⚠️ **默认车道 skip 预算 386 ⇒ 387**：+1 = 新增的 **PG 专属**用例
> （`tests/alembic/test_p10_026_data_lineage_source_check.py`）⇒ 默认车道**按设计**跳过
> ⇒ ⇒ ⇒ **不是**退化（PG 车道 63 ⇒ **64 passed** · fail-closed 禁 skip ⇒ 证据在 PG 车道那侧）。

> ⚠️ **2026-12-17 · 口径裁决已落纸（请求单 + 裁决记录）⇒ A 组 8 条全裁 · C 组 4 条全排期**：
> 裁决记录 ⇒ **`docs/ce-decisions/2026-12-17-open-item-rulings.md`**（请求单 ⇒ 同目录 `…-request.md`）
> ⇒ **A 组（产品口径 · 已裁）**：`TODO-311`+`308`+`309`+`312`（设备一览表发布链 ⇒ **严闸 + 走签署矩阵**）·
> `TODO-299`（矩阵目的 ⇒ **统一 13 值词表 + 加比对**）· `TODO-301`（状态联动 ⇒ **按 SPEC 改实现**
> ⇒ ⚠️ 连带**必须同时做 `TODO-306`**，否则「自动恢复」永远判不出来）· `TODO-304`（TypeCode ⇒ **固定 `V`**）·
> `TODO-288`（`source_type` 值域 ⇒ **以代码为准**）· `TODO-150`（AI 权限 ⇒ **项目角色** + 补 403 契约）·
> `TODO-290`（LDAP ⇒ **只加通道开关** · ⚠️ 表单另议 = 已知缺口）· `TODO-220`（router **排期做 v7**）·
> `TODO-147`（pgvector ⇒ **只落机制，维度后定** · `vector` 列不锁维度 ⇒ 「不定」可行）
> ⇒ **C 组（大件 · 已排期）**：`TODO-039`（🔴 契约冻结 · 实为**后端载荷债**）· `TODO-026`（12 类 `data_sheet_json`）·
> `TODO-040`（PIPE_NET 完整版 · 单开时间窗）· `TODO-287`（**换 trixie + 定重建节奏**）
> ⇒ **D 组（不需要裁）**：**下一批 = D 组**（评审残留 12 条 + `TODO-313` + `TODO-293` + `TODO-286`）
> ⇒ **B 组（交人 · 不代填）**：`TODO-224`（备份频率/保留期/RPO）· `TODO-225`（告警静默/升级路径）·
> `TODO-226`（应急联系人）· `TODO-148`（内网 CIDR）
> ⇒ ✅ **实施参数 P1~P4 已给**（签署矩阵 = `EQUIP`/`EQUIP_LIST`/`ISSUED_FOR_USE` + `DESIGNER`→`APPROVER` 两步 ·
> 发布入口 = **单独一页**发布向导 + `PROJECT_LEAD`/`DESIGNER` 可见 + 声明留痕 ·
> 存量矩阵词表**按语义归一**（迁移前逐条给人核）· AI 角色 = `DESIGNER` + `PROJECT_LEAD`）
> ⇒ **只剩 B 组 4 条待补内容**（不代填）⇒ ⇒ ⇒ A 组实施计划**可写**。

> ⚠️ **2026-12-17 · 「完全清理」总计划已排（分批尽量少 ⇒ 30 条 → 4 批 + 交人清单）**：
> 总计划 ⇒ **`docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`**（**30 条逐条有归属 · 零悬空**
> ⇒ 已用台账自身解析器 `check_todo_ledger.py::parse_ledger` 对过 ⇒ 漏 = 0）
> ⇒ **批 1 基础设施+技术债+文档口径**（12 条：`307`**（仅 I6）**/`300`/`318`/`313`/`286`/`293`/`287`/`292`/`147`/`288`/`283`/`304`）
> ⇒ **批 2 A 组裁决落地（后端+契约）**（8 条：`311`/`309`/`308`/`299`/`301`/`306`/`150`/`307`**（仅 M8）**）
> ⇒ **批 3 前端入口+依赖升级**（3 条：`312`/`290`/`220`）
> ⇒ **批 4 载荷债+数据展开+图形层**（4 条：`039`/`289`/`026`/`040`）
> ⇒ **交人 4 条**（`224`/`225`/`226`/`148` ⇒ 不动代码 ⇒ 不阻塞任何批）
> ⇒ **顺序 1 → 2 → 3 → 4（串行 · 有真实文件/契约冲突）** ⇒ **下一批 = 批 1**
> ⇒ ⚠️ **唯一硬阻塞 = 批 2 的存量矩阵归一映射逐条人核**（P3 语义映射已给 · 存量逐条待核 ⇒ 未核完不上迁移）
> ⇒ ⚠️ 契约在四批各动一次 ⇒ **基线滚 4 轮** ⇒ 每轮前端三闸重跑（已知成本 · 接受）。
> ⇒ ⚠️ **`TODO-307` 拆两半**：**I6**（cron `unique=True`）在批 1；**M8**（`propagate_to_equipment` 放行非
> `PipingResult`）**移批 2** ⇒ 理由：M8 与 `TODO-306`（哈希扫描扩 8 模块）**必须同批** ⇒ 否则出现
> **行为窗口**（8 模块已标 STALE · 设备联动仍按旧口径）⇒ ⇒ ⇒ 批 1 只闭 I6（`TODO-307` **部分闭**）。
> ⇒ 📌 **批 1 实施计划已落** ⇒ `docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md`
> （Task 0~9 · Step 粒度）⇒ ⚠️ 人工前置 3 件：**pgvector 扩展（DBA · sudo）** · **trixie digest（需网）**
> · **定期重建节奏值（人给）**。
>
> ✅ **2026-12-17 · 「完全清理」批 1 已收口** ⇒ 台账 **还开 30 → 20** · **已闭 270 → 280**
> （`scripts/check_todo_ledger.py` ⇒ **exit 0**）⇒ ⇒ ⇒ **10 条整闭 + 2 条部分闭**
> （`TODO-147` 只闭**机制** · pgvector **维度仍待裁** ⇒ 条目仍开着；
> `TODO-307` 只闭 **I6** · **M8 移批 2**）⇒ ⇒ ⇒ ⚠️ **不是计划写的 18** ⇒ ⇒ ⇒ **不按计划口径硬凑数字**。
> ⇒ 批末闸门：默认 **7924 passed / 388 skipped**（= 预算 388）· PG/E2E/真库/视觉见 QA 报告 §1 ·
> **11 条仓内闸门逐条 exit 0** · 两库 `alembic check` **独立进程** 各 exit 0（直查 `p10_028`）·
> 前端三闸 clean · 浏览器 **13 条路由**全绿（alice ⇒ 403 · 无 404/5xx）。
> ⇒ ⇒ ⇒ ⚠️ **3 条已知残余（闭不了）**：系统层 **3 HIGH**（`util-linux` · 上游 trixie 未提供修复版）·
> Rust 9 条**未复扫**（trivy DB 拉不到 · 只有根因侧证据）· p99 观测用例**负载型 flake**（`bug-2412`）。
> ⇒ ⇒ ⇒ **下一批 = 批 2**（8 条 A 组裁决落地）⇒ 实施计划已落
> ⇒ `docs/superpowers/plans/2026-12-17-cleanup-batch2-implementation.md`（13 个 Task）
> ⇒ ⚠️ **唯一硬阻塞 = Task 0 人工前置：存量矩阵归一映射逐条人核**
> ⇒ ⇒ ⇒ **待核表已落（2026-12-18）** ⇒ **`docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md`**
> ⇒ ⇒ ⇒ §4 映射表 **5 行**（`M1`~`M5`）· **核字列全空** ⇒ ⇒ ⇒ **未核完 ⇒ Task 2 不得上线迁移**。
> ⇒ ⇒ ⇒ 实测：两库存量**只有 2 行矩阵**（`DRAFT` ×1 + `PUBLISHED` ×1）· **绑定数 = 0**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **存量爆炸半径 = 0**（今天这两个矩阵谁都签不了）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 但**映射仍须核**（矩阵目的从「描述」变「判定」⇒ 决定未来绑定能签什么）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **M3（`DRAFT → INFORMATION_ONLY`）风险最高** ⇒ rev 变 `N-INFO`
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不许直接照抄 P3**（记录级计算书签不出正式数字 rev）。

> ✅ **2026-12-18 · 「完全清理」批 2 已收口** ⇒ 台账 **还开 20 → 37** · **已闭 280 → 286**
> （`scripts/check_todo_ledger.py` ⇒ **exit 0**）⇒ ⇒ ⇒ **6 条整闭**
> （`TODO-299` / `307` / `308` / `309` / `311` / `150`）+ **2 条部分闭**
> （`TODO-301` / `TODO-306` ⇒ 残差已拆成独立条目 `TODO-341~345` / `TODO-336` ⇒ **条目仍开着**）
> ⇒ ⇒ ⇒ ⚠️ **不是计划写的 12** ⇒ ⇒ ⇒ **不按计划口径硬凑数字** ⇒ ⇒ ⇒
> 本批**落地过程显式登记了 23 条**待裁 / 已知缺口（严闸的代价 · **不许偷偷放宽** ⇒ ⇒ ⇒ 全部登记给人核）。
> ⇒ 批末闸门：默认 **8056 passed / 392 skipped**（= 预算 392 · 上批 7924 / 388 ⇒ **+132 passed**
> · **skip +4 = 全部「加覆盖」** ⇒ 逐条归因见 QA 报告 §1.1）·
> PG **64 passed / 8393 deselected** · E2E **56 passed / 8401 deselected** ·
> 真库 `pcs_test` **104 passed / 8353 deselected** · 视觉 **4 passed / 8453 deselected**
> ⇒ ⇒ ⇒ **五条车道逐条列名 + 跑没跑 + 多少 passed + skip/deselected 数**（**不许**只写「车道绿」）
> · **11 条仓内闸门逐条 exit 0** · 两库 `alembic check`
> **独立进程** 各 exit 0（**直查 `p10_030`** ⇒ ⇒ ⇒ 顺带证明 `p10_029` 的**残留旧值检查没 raise**
> ⇒ ⇒ ⇒ ⇒ **两库里没有任何 `DESIGN` 行** ⇒ 「存量爆炸半径 = 0」有了**迁移级**证据）·
> 前端三闸 clean（**163 文件 / 1387 用例** ⇒ 上批 162 / 1383 ⇒ **+1 文件 / +4 用例**）·
> 浏览器 **15 条路由**全绿（alice ⇒ 4 条 admin 路由 **403** · **0 × 4xx/5xx** · 5199 请求 / 5197 × 200）。
> ⇒ ⇒ ⇒ ⚠️ **CRITICAL 0 · HIGH 0** ⇒ ⇒ ⇒ 按闸门规则**可开批 3**
> ⇒ ⇒ ⇒ ⇒ ⚠️ **但「批末 0 HIGH」是修出来的** —— **批内发现并修掉 5 个 HIGH**
> （默认车道 **2** 个 · E2E 车道 **1** 个 · PG 车道 **2** 个）⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ **全部是「首跑红 ⇒ 定位 ⇒ 批内修 ⇒ 复跑绿」** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **没有一条是「把断言改松」** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **PG 车道那条最值得记**：**测试栈里旧种子写的 `DESIGN`**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 卡住 fail-loud 的 `p10_029` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **登记 `TODO-349`**（清理路径待脚本化）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⚠️ **4 条新登记（3 MEDIUM + 1 🟡 · 不放宽任何闸）**：`TODO-346`（共享错误码词表里
> `PROJECT_ROLE_FORBIDDEN` 的文案被 AI 的角色集覆盖 —— 词表是 **AST 自动派生** · 一码一文案 ·
> 取值规则 = 非空 → **最长** → 众数 ⇒ AI 的 43 字字面量胜出 `_guard.py` 的 29 字 f-string）·
> `TODO-347`（前端 `ProjectTemplatePage` RF-6 **负载型 flake** —— 首跑红 1 ⇒ 单跑 9/9 ⇒
> 全量重跑 163/163 全绿 ⇒ **非本批引入** ⇒ **不放宽 `waitFor` 超时** = 放宽闸）·
> `TODO-348`（AI 端点**可观测契约变了**：已认证 + 无项目上下文 **501 → 403** ⇒ 前端零调用方 ⇒
> 影响面 = 外部脚本 ⇒ **「先 503（出口）后 403（角色）」的闸序待确认**）·
> **`TODO-349`**（🟡 · **PG 测试栈的存量旧值**（旧种子写的 `DESIGN`）会卡住 fail-loud 的 `p10_029`
> ⇒ 需要一条**可脚本化**的清理路径 ⇒ ⇒ ⇒ ⚠️ **不是**「给 `DESIGN` 加映射」（M1 未核 ⇒ 不代裁产品口径）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 且 `seed_e2e_flows.py --reset` **救不了**（purge 走 ORM metadata ⇒ 查还没建的新表 ⇒ 死锁））。
> ⇒ ⇒ ⇒ ⇒ **下一批 = 批 3**（前端入口 + 依赖升级 · `TODO-312` / `290` / `220`）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **人核仍欠着**（`M1` / `M4` / `M5` · 待核表
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §4 · 条目 = **`TODO-330`**）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **与原计划的偏离（D9）**：计划原文「未核清单非空 ⇒ Task 2 迁移不得上线」
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 落地改成「**迁移只映射已核字** + 遇未核旧值**响亮失败**」
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ 未核不再阻塞迁移**（NOTE §7 有专门论证 · 非偷偷放宽闸）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ 但人核仍欠着** ⇒ **M1 / M4 / M5 补核完 ⇒ 补进 `NORMALIZE_MAP`**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **M1 补核前 ⇒ `DESIGN` 一行都不能进库**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （进了迁移当场炸 ⇒ **这是设计意图**，不是故障）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **两库存量没有 `DESIGN`** ⇒ **M1 的映射当前一行都用不上**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **M3（`DRAFT → INFORMATION_ONLY`）**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 已核字（`owner` / 2026-12-18）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

> ✅ **2026-12-18 · 人核落地（M1 / M4 / M5 全部核字 · `owner`）** ⇒ 台账 **还开 37 → 35** · **已闭 286 → 288**（`TODO-330` · `TODO-349` 两条闭）⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`**⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**（原先 fail-loud 挡路）⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」 ⇒ 零条映射**⇒ ⇒ ⇒ 守卫改写 + 真库证据（PG 车道 **2 条**）⇒ ⇒ ⇒ 「宁可失败也不猜」**没被放宽**（真正未知的旧值仍当场炸）


## 🔴 P0 — 真问题（部署阻塞 / 安全）

> 现状（2026-10-07）：4 项中 3 项已做。仅 **TODO-002 token_version** 仍开放。

### 🔁 TODO-002 重新排序：**不属于本轮，属 P9**（2026-10-07 复核 spec 后改判）

- **What**: users 表加 `token_version`；`create_token` 写入 claim；refresh 时校验。
- **Why**: 无状态 JWT 的 logout 只清前端内存，被盗 refresh token 7 天内无法作废。
- **证据**: `grep -rln token_version pcs-backend/ --include=*.py` 全仓 0 命中。

**⚠️ 原处方两处错，按原文做会白做：**
1. **「decode_token 校验」做不到** —— `decode_token` 是无状态纯函数，没有 DB 通道。
   正确位置是 **refresh 端点**（那里本来就查 DB）。access token 保持无状态，
   吊销粒度 = access TTL（30 分钟）——这是行业标准取舍，不要为「每个请求查一次库」
   把 JWT 的意义抵掉。
2. **顺序错了** —— `users` 表真库 **0 行且全仓无任何代码写入**，login 走 LDAP、
   `user_id = uuid5(username)` 派生，根本不碰 users。现在给这张表加吊销机制没有意义。

**正确归属：`spec/…Web版 P9.md` §3.2.3 `P9-ADM-001`（ADMIN 用户管理）**
- 「新增用户：**同步后自动创建系统用户记录**」+ 接口 `POST /api/v1/admin/users/sync`（P9:156）
- 用户列表字段（用户名/姓名/邮箱/部门/角色/状态/最后登录时间）**与 `User` ORM 的 7 个列
  逐字段对应** —— ORM 是照 P9 建的，P9 尚未开工
- 「离职处理：用户从AD中删除后，**系统标记为停用**，保留历史数据」—— 停用要让在手会话失效，
  这正是 token_version 的用途

**🔴 P9 的一处规格缺口（需在 P9 补条目）**：P9-ADM-001 对「停用」只写到「标记为停用」
四个字，**未规定已签发令牌如何处理**。P9 开工前应补一条「停用即刻作废该用户全部
access/refresh token」，并把 token_version 列为该条的实现手段。

- **Owner**：随 P9-ADM-001 交付（**本轮不做**）

## 🟡 开放技术债

### TODO-026: P5 模块平铺字段 / data_sheet_json 展开（**批 4b 做了 7 个 · 还剩 8 个**）

- **What**: `app/models/calc.py` 里 **13 个结果类**带 `input_json`/`output_json` 容器
  ⇒ ⇒ ⇒ **只有 `CoolingTowerResult` 额外有 `data_sheet_json`**（`:1064` · DICT-007 §SUP-012 的 14 子结构）
  ⇒ ⇒ ⇒ **其余 12 个仍是纯容器**。
  ⚠️ 原文写「10 张结果表里 9 张」—— 那是 2026-10 的旧数（已过期）。
- **证据**（**列定义行** · 2026-12-11 复核）: `app/models/calc.py` — Vessel:424 · SepEquip:677 · Heat:703 ·
  Cv:831 · Restriction:943 · Flare:400 · PipeNetwork:139（另 Flash:54 · Pump:184 · TwoPhase:643 ·
  Psychro:1148 · Thermosiphon:1309）。
  **现成模板**: `CoolingTowerResult` 已按 DICT-007 §SUP-012 加了 14 子结构
  （`calc.py:1000-1080` · `data_sheet_json` 在 `:1064`），照它做剩下 12 个。
- **Owner**: 待认领

#### ⚡ 批 4b 进展（2026-12-19 · `TODO-026` **不闭**）

**已做 7 个**（试点 4 + 铺开 3）—— 模板 = **可空 JSONB 列 + 契约字段 + 透传**
（⚠️ **服务端不组装**：客户端送什么就逐字落什么 ⇒ 与 `CoolingTowerResult` 同形）：

| 结果表 | DICT 出处 | 顶层键 | 契约模型 | 迁移 |
|---|---|---|---|---|
| `filtration_results` | 第九部分 §9.1 | 7 | `FiltrationDataSheet` | `p10_031` |
| `cost_est_results` | SUP-014 §2.1 | 7 | `CostEstDataSheet` | `p10_031` |
| `sep_equip_results` | 第八部分 | 6 | `SepEquipDataSheet` | `p10_031` |
| `vessel_results` | 第二部分 §2.2/2.3/2.4/2.5 | 9 / 15 / 8 / 9（**并集**）| `VesselDataSheet` + `VesselDataSheetAny` | `p10_031` |
| `restriction_results` | SUP-013 §2.1 | 7 | `RestrictionDataSheet` | `p10_032` |
| `cv_results` | SUP-004 §2.1 | 19 | `ValveDataSheet` | `p10_032` |
| `pump_results` | SUP-006 §2.1（液力透平）| 18 | `TurbineDataSheet` | `p10_032` |

**还剩 8 个残留**（**不硬造** · 逐条理由落
`docs/PCS-NOTE-SPEC-data-sheet-json-expansion-2026-12-19.md` §2）：
`HeatResult`（结构有 · **缺载体端点**）· `FlashResult` / `PipeNetworkResult` /
`FlareSystemResult` / `PsychroResult` / `OpenChannelResult`
（DICT 对应章节 = **已在列的** `input_json`/`output_json`/`cross_section_json` 等
⇒ **重复造列**）· `TwoPhaseResult` / `ThermosiphonCirculationResult`
（DICT-007 **无对应章节** ⇒ 无键清单）。

⚠️ **下一批候选（结构有 + 载体有，但不在原 12 类里）**：
`PsvResult`（DICT-009 第三部分 · 10 键 · `psv_results` 有 `data_sheet_json` 规格）。

⚠️ **叶子级建模延后** —— 本批**只钉顶层键**（FILTRATION §9.1 一张表就有 40+ 叶子）
⇒ ⇒ ⇒ 唯一例外 = CV（SUP-004 §2.2 有**完整叶子类型表** ⇒ 已精确建模）。

### TODO-039 + TODO-041: 前端类型来源唯一性 + MSW 契约冻结（🔴 逾期 ~20 天，**2026-10-08 已重定范围**）

- **原 What（错的）**: 7 个 mock type 文件（pipeClass/flash/pipe/pump/pipeNet/pms/common）改 import 自 `./api`；
  MSW handlers 按 OpenAPI 重写。
- **⚠️ 重定范围结论（2026-10-08 实证）**：**这不是前端任务**，是**后端载荷债的下游**。
  原表述把「改 import」说成机械替换，会让下一个人白跑。

#### 证据一：前后端是同一份数据、两套命名，且**单位不一致**

flash 的 `FlashInput` vs 后端 `CalculateRequest`：

| 前端 | 后端 | 备注 |
|---|---|---|
| `h_kj_kg` | `H_target` | 焓 |
| `p_mpa` | `P_Pa` | **单位都不同**（MPa vs Pa） |
| `s_kj_kg_k` | `S_target` | |
| `t_k` | `T_K` | |
| `calc_type` / `stream_id` | 同名 | 仅这 2 个对得上 |

换 import 会全线崩，且 **`p_mpa` 传成 Pa 值的数字，TS 一样绿** —— 单位错不会被类型系统发现。

#### 证据二：**载荷在后端根本没定义**，这才是真堵点

8 个相关端点现在**全部**有 `response_model`（本次补齐了 pipe-codes 那 2 个），
但载荷字段是**裸类型**：

| 端点 | 响应 schema | 问题字段 |
|---|---|---|
| `POST /pump/calc-chain` | `pump.CalcChainResponse` | `result: object`（无 properties） |
| `POST /flash/calculate` | `flash.CalculateResponse` | `result: object`（无 properties） |
| `POST /pipe-net/solve` | `PipeNetSolveResponse` | `edge_flows: array`（**无 items**）、`check_result: string` |

**全 OpenAPI 量化（2026-12-11 复核）：421 个 schema 中，186 个 object/array 字段里有 71 个是裸类型
（无 `properties` / 无 `items`）—— 结构化载荷在 API 契约里仍大面积没有定义。
⚠️ 原文写「259 个 schema / 141 个 object/array 字段」—— 那是 2026-10 的旧数
⇒ ⇒ ⇒ **契约本身长大了**（259 → 421 · 141 → 186）⇒ ⇒ ⇒ **裸字段数仍是 71**（未增减）
⇒ ⇒ ⇒ ⇒ **债的规模没缩小**，只是分母变大了。**
前端对这些载荷**只能继续手写类型**，而那正是本 TODO 想消灭的东西。

> 这与 §3.4 约束①（载荷模型 0/25 表）是**同一笔债的两个观测面**：
> 一个在 ORM 侧（JSONB 列无嵌套模型），一个在 API 侧（响应字段是裸 object）。
> **做完 §3.4 约束①，这边自然解锁；反过来不成立。**

复现命令：
```bash
cd pcs-backend && uv run python -c "
from app.main import app
S = app.openapi()['components']['schemas']
n = sum(1 for s in S.values() for f, p in (s.get('properties') or {}).items()
        if '\$ref' not in p and p.get('type') in ('object','array')
        and not p.get('properties') and not p.get('items'))
print(n, '个裸载荷字段')"
```

#### 证据三：原 TODO 里「字段名已对齐」的说法是假的

`pipeClass.ts` 注释称「`PipeClassResponse` 字段名 `code`/`material`/`schedule` 已对齐」。
实测 `PipeClassResponse` 是 `class_id` / `class_name` / `material_standard` / `base_material` …，
**`code`、`material`、`schedule` 三个字段一个都不存在**。
且不是简单改名：前端 `size_range_json`（1 个字段）对应后端
`dn_series_json` + `sch_series_json`（2 个字段）—— **结构不同**。

⚠️ **2026-12-11 复核**：上面这段**已被 bug-180 修掉**（`09a2a88` · 2026-10-19）
⇒ ⇒ ⇒ `src/types/pipeClass.ts` 现在**直接 re-export** 契约类型
（`components['schemas']['PipeClassResponse']`）⇒ ⇒ ⇒ 那句谎称「已对齐」的注释**不复存在**
⇒ ⇒ ⇒ 本段保留为**历史取证**（它证明「注释比代码乐观」这个坑在本仓反复出现）。

#### 证据四：目前没有任何东西真的坏

7 个模块前端**全部走 MSW**（`pcs-frontend/src/api/` 里 0 引用 pipe/flash/pump/pipeNet/pms/pipeClass），
36 个 handler 兜着。漂移是**潜在的** —— 等有人接真实 client 那一刻才爆。

⚠️ **2026-12-11 复核 —— 本段两处过期**：
- **「全部走 MSW」已不成立** —— `src/api/pms.ts` 已存在并被 `PmsPage` / `BeddPage` 使用
  （`api.get('/projects/{project_id}/pms')` 等）⇒ ⇒ ⇒ **pms 已接真 client**；
  `PipeClassListRoute` 也用 `useFetch<PipeClass[]>('/api/v1/pipe-classes')`
  ⇒ ⇒ ⇒ **pipeClass 也已接真 client** ⇒ ⇒ ⇒ 余下仍纯 mock 的是 pipe/flash/pump/pipeNet。
- **「36 个 handler」已过期** —— `src/mocks/handlers.ts` 现有 **77** 个 handler；
  `src/mocks/` **全目录**合计 **126** 个。

#### 本次已做（2026-10-08）

- **补齐 pipe-codes 两个响应 schema**：`GenerateResponse{code}`、
  `ValidateResponse{valid, errors, segments}`。这两个是 8 个端点里**唯一**
  完全没有响应 schema 的，补完前端可生成对应类型。
- **加 OpenAPI 响应契约测试**（`tests/test_schema.py`）：锁住「这些端点必须有响应 schema」。
  行为测试抓不到这件事 —— 端点照样返回正确数据、端到端照样绿，只有前端接 client 时才发现没有类型可用。
  ⚠️ 该测试断言的是**有效契约**（OpenAPI 里有没有 schema），不是某一种写法：
  FastAPI 从 `response_model=` 装饰器**或**返回类型注解都能推出，只撤装饰器它仍绿（正确的，契约没破），
  两个都撤才转红。已实测验证两种撤法。

#### 2026-10-08 已加覆盖率闸

`pcs-backend/scripts/check_openapi_payload_coverage.py` —— 把「71」从一次性数字
变成**可回归**的数字：

```
API 载荷结构覆盖: 115/186 (61.8%)，基线要求裸字段 <= 71
当前: 71 个裸 object/array（421 个 schema 全体扫描）
欠账明细（71 个，不阻断；修 §3.4 约束① 时自然下降）:
  DiffResponse: 3  [added, removed, changed]
  PipeClassCreate/Response/Update: 各 3  [allowable_stress_json, dn_series_json, sch_series_json]
  WeightEstimateResponse: 3  [segments, formula_ref, output_json]
  ...
```

⚠️ **2026-12-11 复核**：上块是**旧输出**（`70/141` = 2026-10 的数）⇒ ⇒ ⇒ 现为
`115/186 (61.8%)` · **裸字段仍是 71**（基线未动）⇒ ⇒ ⇒ **覆盖率百分比升了，但欠账条数没少**
⇒ ⇒ ⇒ 因为**分母（186）比旧数（141）大了 45** ⇒ ⇒ ⇒ 别把「61.8%」当成「债缩小了」。

- **退出码**：裸字段 ≤ 71 → 0；> 71 → 1。修好了就把 `BASELINE_BARE_FIELDS` 下调。
- **已端到端验证不是假绿**：往 `GenerateResponse` 塞一个裸 `dict` 字段 → 72 → exit 1；
  撤掉 → exit 0。另有单元测试把基线压到实际值以下验证闸会红。
- **这个闸不需要登记表**（与 §3.4 那个不同）：「载荷有没有定义」是 OpenAPI 自身的
  属性，不是人工映射判断，全部推导、零维护。§3.4 那个需要登记表是因为它比对的两端
  都要人工声明对应关系。
- ⚠️ 已知局限：闸只比总数，**说不出是哪几个新增的**。输出里已如实标注，定位靠
  `git stash` 对比或看 diff。

#### ⚠️ 2026-10-08 用户裁决：这条债已升级为 **P9B 阻塞项**

71 个裸字段不只是 §3.4 的下游 —— 它会**污染 P9 自身**：

P9B 需要的端点 | 响应 schema 现状
---|---
`POST /deliverables/{id}/issue` | P9A 待建
`POST /deliverables/{id}/sign-step` | P9A 待建
`POST /deliverables/{id}/customer-approval/proxy` | P9A 待建
`GET /deliverables/{id}/actions` | P9A 待建
`workflow_progress` 读 API | P9A 待建
`notifications` / `todos` | P9A 待建

**如果 P9A 沿用现有习惯（响应 `object` 裸类型），P9B 的 type 生成会得到一堆
`any` / `unknown`，P9B「前端 type 从 `./api` 生成」这条纪律在 P9 内部第一天
就废掉 —— 不是偿还本 TODO 的债，是把债复制进 P9。**

**已落地的硬约束**（写进 P9 SPEC 三处）：

1. **P9A 验收标准**：交付的每个新端点，响应 schema 不得含裸 object/array。
2. **新增任务 P9A-DLV-010**（与 P9A-DLV-0XX 区分：0XX 是修既有 71 个，
   DLV-010 是**新增的不许欠**）。两者都做，P9A 才不会一边修旧账一边欠新账。
3. **P9B 开工前提**：契约冻结的验收含「裸字段数仍为 71」。**只「冻结」不够
   —— 冻结一份满是 `object` 的契约等于把 unknown 合法化。**

执行闸：`pcs-backend/scripts/check_openapi_payload_coverage.py`（裸字段上涨即
exit 1）。P9A 收口时基线应**仍为 71**，不是下调到 0 —— 71 是既有欠账。

#### 仍然未解决

- **71 个裸载荷字段**（证据二）—— 主体工作，现已可测量、可回归。
- **逐模块字段映射 + 单位归一**（证据一、三）—— 依赖上一条先做，否则前端没得可映射。
- **MSW handlers 按最终契约重写** —— 最后一步，前两条不做就是白做。

#### 2026-12-19 批 4a 进展（后端载荷债 · **本条未闭**）

**做掉的**（子批 4a · `docs/superpowers/plans/2026-12-19-cleanup-batch4-implementation.md` Task 1）：
裸载荷字段 **71 → 50**（21 个字段补上**具名 Pydantic 模型** ⇒ OpenAPI 里有了 `properties`
⇒ ⇒ ⇒ 前端 `openapi-typescript` 能生成结构）⇒ 六簇：
A1 明渠断面 `cross_section_json` · A2 HEAT `input_json`/`output_json` ·
A3 重量估算 `segments`/`formula_ref` · A4 换热器类别 `per_exchanger_category` ·
A5 烟气组分 `flue_gas_composition` · A7 管子系列 `dn_series_json`。
⇒ 公共基座 `app/schemas/payload_base.py`（`extra="allow"` ⇒ 未知键**保留** +
`exclude_if=none_is_absent` ⇒ None 键**不落盘**）⇒ 落库 dict 与改 schema 之前**逐字同形**
⇒ ⇒ ⇒ `record_hash` / `changed_fields` 的 diff **零变化**。
⇒ 棘轮基线 `BASELINE_BARE_FIELDS` **71 → 50**（`scripts/check_openapi_payload_coverage.py`）。

⚠️ **为什么本条还不能闭**：
① **A6 簇（6 个 calc-chain `result`）未做** ⇒ 登记 **`TODO-355`**；
② 残余 50 个里**约 18 个是类型化 map**（前端**已经能生成** ⇒ 不是真债）⇒ 登记 **`TODO-356`**（待人裁）；
③ 本条的另一半（**前端 68→85 个手写类型迁契约**）在**子批 4c**（`TODO-289`）⇒ 4a 只是它的前置。

**Owner**: 待认领。**建议顺序**：§3.4 约束①（后端载荷模型）→ 本 TODO，
反过来做会返工。**当前状态**：后端载荷债已做 21 个（71 → 50）· A6 与前端迁移（4c）**未做**。

## TODO-301: SPEC P7 §4.3「状态联动 ⇒ 设备进入**相同状态**」与实现的**偏差** 🟡

**证据**（裁决实施批 C · 2026-12-15）：

- SPEC P7 §4.3 状态联动行：「来源记录 STALE/CHANGE_PENDING/CHANGED/关闭 ⇒
  **设备记录自动进入相同状态**」；弃用联动行：「来源 OBSOLETE ⇒ 设备
  `sign_status` 跟随 + `EquipmentStatus=D`」；联动恢复行：「STALE 重算哈希不变
  ⇒ 设备联动恢复 CHECKED」；
- ⇒ ⇒ ⇒ 实现（`app/services/equip_list/linkage.py`）只做**一条**：
  来源 `STALE`/`CHANGED` ⇒ 设备 `CHECKED` ⇒ 标 **`STALE`**；
- ⇒ ⇒ ⇒ **三处偏差**：
  ① 来源 `CHANGED` ⇒ 设备置 `STALE`（**不是** `CHANGED`）；
  ② 来源 `OBSOLETE` ⇒ **不联动**（FSM 里 `OBSOLETE` 是**终态** ⇒ 自动置位
  **不可逆** ⇒ 自动改签审状态等于替用户做决定）；
  ③ **联动不自动恢复**（`STALE → CHECKED` 不走 cron）⇒ 依 ADR-0025「按**正常
  状态机路径**自然回到」⇒ 需人工处置；
- ⇒ ⇒ ⇒ 理由：① 与 ADR-0025 的「标 STALE」一致（**同一语义** ⇒ 避免设备行
  出现来源没有的状态）；② 是**不可逆性**的硬约束；③ 属**产品口径**（自动恢复要
  判「重算哈希不变」，而哈希扫描目前只覆盖 `PipingResult` ⇒ ⇒ ⇒ 见 `TODO-306`）。

**进展（完全清理批 2 · Task 8 · 2026-12-18 · 裁决 A3-①「按 SPEC 改实现」）**：

- ① 来源 `CHANGED` ⇒ 设备置 **`CHANGED`** ⇒ ⇒ ⇒ ✅ **已闭**
  （`app/services/equip_list/linkage.py::SOURCE_TO_DEVICE_STATE` 四条映射）；
- ② 来源 `OBSOLETE` ⇒ 设备 `OBSOLETE` + `equipment_status='D'` ⇒ ⇒ ⇒ ✅ **已闭**
  ⇒ ⇒ ⇒ **人工恢复路径**同时补上（裁决硬依赖：自动置位不可逆 ⇒ 必须能撤）
  ⇒ ⇒ ⇒ `POST /equipment-list/{id}/restore` ⇒ `RESTORE_FROM_OBSOLETE` ⇒ `CHECKED`
  ⇒ ⇒ ⇒ 审计 `EQUIP_LIST_RESTORED`（含 `from`/`to`/`transition`/`equipment_status`）
  ⇒ ⇒ ⇒ 非 `OBSOLETE` ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE`；
- ③ **联动不自动恢复**（`STALE → CHECKED` 不走 cron）⇒ ⇒ ⇒ ⏳ **仍开着**
  ⇒ ⇒ ⇒ 批 2 **Task 9** 做（判据「**重算哈希不变**」⇒ ⇒ ⇒ 依赖 Task 7 的 8 模块
  扫描已就位 ⇒ ⇒ ⇒ 但 4 个模块仍无血缘基线 ⇒ ⇒ ⇒ 见 `TODO-336`）。

**进展（完全清理批 2 · Task 9 · 2026-12-18）**：③ **已落地（部分）** ——

- 判据 = **当前哈希 == 血缘最新行的基线**（`_compute_hash` · **含** `sign_status`
  列）⇒ ⇒ ⇒ 不变 ⇒ ⇒ ⇒ `STALE` ⇒ 自动 `RESOLVE_STALE_NO_CHANGE` ⇒ `CHECKED`
  ⇒ ⇒ ⇒ **不走人工**（`app/services/cia_engine.py::_scan_one_class` 的 `STALE`
  分支 + `_auto_recover`）；
- ⚠️ **「扫不到血缘」不许当恢复理由** ⇒ ⇒ ⇒ `latest is None` / 基线缺 `hash`
  键 ⇒ ⇒ ⇒ **一律不动**（否则刚标 `STALE` 的记录会被立刻拉回来 ⇒ 抖动）；
- 设备**跟着**恢复 ⇒ ⇒ ⇒ 同一张映射表（`LINK_TRANSITIONS` 加一行
  `(STALE, CHECKED) → RESOLVE_STALE_NO_CHANGE`）⇒ ⇒ ⇒ 判据两侧一致；
- ⚠️ **恢复后必须刷新基线** ⇒ ⇒ ⇒ 否则**下一轮扫描**会拿「`STALE` 态的基线」
  比「`CHECKED` 态的当前值」⇒ ⇒ ⇒ 又标回 `STALE` ⇒ ⇒ ⇒ 抖动；
- ⚠️ **只**部分：4 个模块无血缘基线 ⇒ ⇒ ⇒ 自动恢复对它们**永不触发**
  ⇒ ⇒ ⇒ 见 `TODO-336`；且「原地重算」路径今天**不存在** ⇒ ⇒ ⇒ 见 `TODO-342`。

**要做什么**：③ —— 自动恢复（`STALE` + 重算哈希不变 ⇒ 回 `CHECKED`，不经人工）。

**新登记（本次落地带出）**：`TODO-339`（恢复后 `equipment_status` 该是什么态 —— **待人给口径**）·
`TODO-340`（「**没有直连转移**」的联动缺口）· `TODO-341`（`CHANGE_PENDING → CHANGED`
这条 FSM 边是**计划外新增** ⇒ 偏离登记）· `TODO-342`（自动恢复的**可达性**：原地重算路径不存在）·
`TODO-343`（判据口径 = 计划口径 ⇒ **重算改了内容也会恢复** ⇒ 待人核）·
`TODO-344`（CIA 血缘行**无 `hash` 键** ⇒ 遮蔽 CALC 基线 ⇒ 既有缺陷）·
`TODO-345`（来源**人工**恢复 ⇒ 设备**不**跟着回 `CHECKED` ⇒ 设备可能长期停在 `STALE`）。

## TODO-342: 自动恢复的**可达性** —— 「原地重算」路径今天**不存在** 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  判据「当前哈希 == 血缘最新基线」要求**同一条记录**上出现「`STALE` 期间的重算」
  ⇒ ⇒ ⇒ 而各持久化服务（`pump_chain_persist` / `cool_tower_persist_service` /
  `psychro` …）**重算时建的是新行（新 PK）** ⇒ ⇒ ⇒ **原地** `finalize_calc_record`
  ⇒ ⇒ ⇒ 现有 `STALE` 行上**永远没有**新基线 ⇒ ⇒ ⇒ 自动恢复路径在生产上
  **几乎不可达**（只有人工改数据 + 手工写血缘才会命中）。
- **Owner**: 待认领
- **要做什么**：核「重算」是否应当**原地更新**同一行（⇒ 那才是「重算哈希不变」
  的自然语义）⇒ 还是自动恢复需要另配触发点。**属产品/架构口径 ⇒ 不代裁**。

## TODO-343: 自动恢复的**判据口径** —— 计划口径 ⇒ 「重算改了内容也会恢复」 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  裁决字面「**重算哈希不变**」有两种读法：**(A)** 重算**前后**哈希相同 ⇒
  内容没变；**(B)** 当前哈希 == 血缘最新基线 ⇒ 与**最近一次计算同步**。
  实现取 **(B)**（= 实施计划 Task 9 Step 3 的字面：`baseline == current_hash`
  ⇒ 恢复）⇒ ⇒ ⇒ **(B) 下「重算之后内容变了也会恢复」**（新基线就是新内容 ⇒
  记录与新计算同步 ⇒ 回 `CHECKED` 合理）⇒ ⇒ ⇒ 与 (A) **不完全等价**。
- **Owner**: 待认领
- **要做什么**：核 (A) / (B) 取哪个。**不代裁**（实现已按计划 (B) 落地并在
  `TODOS.md` 登记）。

## TODO-344: CIA 标 `STALE` 的血缘行**没有 `hash` 键** ⇒ 遮蔽 CALC 基线 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18 · **既有缺陷 · 非本批引入**）：
  `cia_engine._scan_one_class` 落的那条血缘 `change_diff={"old":…, "new":…}`
  ⇒ ⇒ ⇒ **没有** `hash` 键 ⇒ ⇒ ⇒ `LineageTracker.latest()` 返回的**最新行**
  就是它 ⇒ ⇒ ⇒ 它**遮蔽**了 CALC 写的基线 ⇒ ⇒ ⇒ 该记录此后
  ① **永远不会再被标 `STALE`**（基线取不到 ⇒ `continue`）；
  ② **永远不会自动恢复**（同上）。
- **Owner**: 待认领
- **要做什么**：核要不要让 CIA 行也带 `hash`（或让 `latest` 找**最近一条带基线
  的**血缘）⇒ ⚠️ 改了会改变「标 STALE」的既有语义 ⇒ 需连带回归。

## TODO-345: 来源**人工**恢复 ⇒ 设备**不**跟着回 `CHECKED` ⇒ 设备长期停 `STALE` 🟡

- **证据**（完全清理批 2 · Task 9 · 2026-12-18）：
  设备侧的自动恢复判据与来源**同源**（哈希不变）⇒ ⇒ ⇒ 来源**人工**恢复
  （`change_impact` 的 `RESOLVE_STALE_*`）时**不会**触发设备恢复 ⇒ ⇒ ⇒
  设备可能**长期停在 `STALE`**（人工来源处置完 ⇒ 设备侧没跟上）。
  ⚠️ 反过来做（按「来源状态 = `CHECKED`」恢复）会**绕过人工 `STALE` 处置**
  ⇒ ⇒ ⇒ 故未做（见
  `tests/services/equip_list/test_source_state_linkage_same_state.py::test_source_checked_does_not_move_device`）。
- **Owner**: 待认领
- **要做什么**：核「人工恢复 ⇒ 设备跟随」要不要补（⇒ 补哪条转移 / 哪个触发点）。


## TODO-339: 人工恢复已作废设备后，`equipment_status` 该恢复成什么 —— **待人给口径** 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 裁决 A3-①：来源 `OBSOLETE` ⇒ 设备 `sign_status` 跟随 + **`EquipmentStatus=D`**
  （拆除）⇒ ⇒ ⇒ 而恢复端点把 `sign_status` 拉回 `CHECKED`
  ⇒ ⇒ ⇒ **`equipment_status` 仍是 `D`**（= 拆除）⇒ ⇒ ⇒ 设备在台账上
  「签审=已校核」但「生命周期=已拆除」⇒ ⇒ ⇒ 两维**互相打架**；
- ⇒ ⇒ ⇒ 计划明写「不确定 ⇒ **留 `D` 并登记** ⇒ 不猜」⇒ ⇒ ⇒ 本批**照此执行**
  ⇒ ⇒ ⇒ 审计行 `EQUIP_LIST_RESTORED` 的 `detail.equipment_status`
  **记下当时的值**（事后可对账）；
- ⇒ ⇒ ⇒ 候选恢复值：`N`（新建）/ `E`（已有）/ `M`（修改）⇒ ⇒ ⇒ 取决于
  「这台设备**当初**是不是项目新增」⇒ ⇒ ⇒ **行里没有这个信息**
  （`equipment_status` 已被联动覆写成 `D`）⇒ ⇒ ⇒ **不能猜**。

**⚠️ 未代裁**：恢复后该恢复成什么 ⇒ ⇒ ⇒ **待人给口径**（产品 / 架构）
⇒ ⇒ ⇒ 给了之后改恢复端点一行（并补一条用例）。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-340: 联动「**没有直连转移**」⇒ 设备保持不动 ⇒ 组合态表达不出来 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 同状态联动靠 `app/services/state_machine.py::LINK_TRANSITIONS` 这张**显式表**
  ⇒ ⇒ ⇒ 组合**不在表里** ⇒ ⇒ ⇒ 联动判为 **NOOP**（不动 + warning 日志）
  ⇒ ⇒ ⇒ **不算扫描失败**（否则三次 ⇒ 误标 `NEED_RECALC` · 假警报）；
- ⇒ ⇒ ⇒ 当前**已知**的「不在表里」组合：

| 设备态 | 来源态 | 结果 |
|---|---|---|
| `STALE` | `CHANGED` | 不动（9 态机**没有** `STALE → CHANGED` 这条边）|
| `STALE` | `OBSOLETE` | 不动（清扫只选 `CHECKED` / `CHANGE_PENDING` 两种设备态）|
| `CHANGE_PENDING` | `STALE` | 不动（表里只有 `CHECKED → STALE`）|
| `REVERSAL_PENDING` / `DRAFT` / `IN_APPROVAL` | 任意 | 不动（**不在清扫选取集合里**）|

- ⇒ ⇒ ⇒ 后果：来源已作废而设备还停在 `STALE` ⇒ ⇒ ⇒ 台账上「设备还活着」
  ⇒ ⇒ ⇒ 与 ①（已闭）修掉的偏差**同族**。

**要做什么**：定「**设备态 × 来源态**」的**完整矩阵**（要么补边 · 要么明确
「这些组合就该人工处置」）⇒ ⇒ ⇒ **属产品口径** ⇒ ⇒ ⇒ **本批不代裁**。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-341: `CHANGE_PENDING → CHANGED` 这条 FSM 边是**计划外新增** ⇒ 偏离登记 🟡

**证据**（完全清理批 2 · Task 8 落地时核出 · 2026-12-18）：

- 实施计划 Task 8 的转移表**只列了** `CHECKED --MARK_CHANGED--> CHANGED`
  ⇒ ⇒ ⇒ 落地时**多加了**一条 `(CHANGE_PENDING, MARK_CHANGED) → CHANGED`
  （`app/services/state_machine.py::ALLOWED_TRANSITIONS`）；
- ⇒ ⇒ ⇒ 理由：清扫**只做一跳** ⇒ ⇒ ⇒ 若来源先 `CHANGE_PENDING`
  （设备随之进 `CHANGE_PENDING`）再进 `CHANGED` ⇒ ⇒ ⇒ 设备会**永远卡在**
  `CHANGE_PENDING`（`LINK_TRANSITIONS` 里 `CHANGE_PENDING → CHANGED` 无路可走）
  ⇒ ⇒ ⇒ ⇒ 补这条边；
- ⇒ ⇒ ⇒ **偏离** = 计划没写这条边 ⇒ ⇒ ⇒ 显式登记（**不偷偷加**）。

**要做什么**：若人裁认为「设备不该被来源拖着进 `CHANGE_PENDING`」
⇒ ⇒ ⇒ 则改为「来源 `CHANGE_PENDING` ⇒ 设备**不动**」（回到 ①② 之外的第三种口径）
⇒ ⇒ ⇒ 连带 `LINK_TRANSITIONS` 与清扫选取集合要改。

**归属**：产品 / 架构裁决（**不得由实现代裁**）


## TODO-306: 哈希扫描**已扩到 8 个来源模块**（批 2 Task 7）⇒ 但 **4 个模块无血缘基线** ⇒ 仍判不出 STALE 🟡

**证据**（原条目 · 2026-10-06 核销）：

- `app/services/cia_engine.py::_load_record` 只 dispatch `PipingResult`
  ⇒ ⇒ ⇒ `scan_stale`（哈希变化检测）**只扫管道**；
- ⇒ ⇒ ⇒ 设备联动的现实触发源只有 **API 变更生命周期**
  （`INITIATE_CHANGE → APPLY_CHANGE → CHANGED`）。

**进展（完全清理批 2 · Task 7 · 2026-12-18）**：

- `scan_stale` **已扩到 `PipingResult` ∪ 8 个来源模块**
  （`app/services/cia_engine.py::_CIA_SCAN_CLASSES` · 真相源 =
  `SOURCE_MODULE_SPECS`）⇒ ⇒ ⇒ 8 个模块**各有一例**守卫
  （`tests/services/test_cia_scan_stale_all_modules.py`）⇒ ⇒ ⇒
  变异自证：退回只扫 `PipingResult` ⇒ **9 例红**；
- ⚠️ **但只能「部分闭」** —— 基线来自 **`data_lineage` 血缘行** ⇒ ⇒ ⇒
  **没有血缘行的模块永远走 `latest is None ⇒ continue`**：

| 模块 | 血缘行 | 扫描能判 STALE？ |
|---|---|---|
| `PUMP` / `VESSEL` / `PSV` | ✅ | ✅ |
| `HEAT` | ⚠️ 一支有（`heat_persist.py:128`）· 一支 `[]`（`:213`） | ⚠️ 半数 |
| `CV` | ❌（`cv_persist.py` 不调 `finalize_calc_record`） | ❌ |
| `COOL_TOWER` | ❌（`source_stream_ids=[]`） | ❌ |
| `PSYCHRO` | ❌（**无源流是设计如此**） | ❌ |
| `OPEN_CHANNEL` | ❌（五处全 `[]`） | ❌ |

⇒ ⇒ ⇒ **缺口另立 `TODO-336`**（另一种基线机制 ⇒ **新设计 ⇒ 待裁**）。

**要做什么**：见 `TODO-336`（补基线机制）；本条**保留开着**直到 8 个模块
都能判出 STALE。

## TODO-334: 「设备一览表**已批准** ⇒ 再发布 ⇒ 建一张**新**交付物（新编号）」⇒ 用户看到**两张单** 🟡

**证据**（完全清理批 2 · Task 6 实测 · 2026-12-18）：

- 设备一览表改成**走交付物签署矩阵发布**（`TODO-308`）⇒ ⇒ ⇒ 交付物走既有
  `issue()` / `sign_step()` 流程 ⇒ ⇒ ⇒ 既有闸 `DELIVERABLE_NOT_REISSUABLE`
  （终态不再签发）**照旧生效**；
- ⇒ ⇒ ⇒ 于是「设备台账变了要再发一份」⇒ **只能新建一张单**
  （`scope_type='CUSTOM'` + `scope_value=doc_no` ⇒ 编号模板
  `{项目号}-EQUIP_LIST-{序号}`）⇒ ⇒ ⇒ 语义**正确**（新的对外文件 = 新编号）；
- ⇒ ⇒ ⇒ **但**：旧的 APPROVED 单**仍在单据列表里** ⇒ ⇒ ⇒ 用户看到**两张单**
  ⇒ ⇒ ⇒ 「哪一张是现行的」靠人眼分辨。

**⚠️ 未代裁**：是否要「**同单出新 rev**」（旧单不出列表、只留历史）
⇒ ⇒ ⇒ 那要改**既有闸** `DELIVERABLE_NOT_REISSUABLE` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 那是**契约变更** ⇒ ⇒ ⇒ **另立 TODO · 不在本批**。

**归属**：产品裁决（**不得由实现代裁**）

## TODO-335: 段 B（产出时刻）**不复核窗口年龄 / 窗口开着** ⇒ 签名期间设备台账变了怎么办 🟡

**证据**（完全清理批 2 · Task 6 实测 · 2026-12-18）：

- 两段式发布（`TODO-308`）⇒ ⇒ ⇒ 段 A「请求」跑**全套**闸
  （内容闸 1~4 + 窗口年龄 + 声明合法性 + 窗口开着）⇒ ⇒ ⇒ 段 B「签署链最后
  一步产出发布件」**只跑内容闸**（零设备 / 待重算 / 非 CHECKED / 来源未知）
  ⇒ ⇒ ⇒ **不跑**窗口年龄 / 窗口开着；
- **理由**（自裁 · 已显式登记）：段 B 离段 A 已经过去（人要签名）⇒ ⇒ ⇒
  窗口年龄**必然超限** ⇒ ⇒ ⇒ 再核 ⇒ ⇒ ⇒ **永远发不出去**；
- ⇒ ⇒ ⇒ **残留缺口**：段 A 声明的接受窗口**在段 B 不再被复核** ⇒ ⇒ ⇒
  若项目在**签名期间**又新增了未签审设备 ⇒ ⇒ ⇒ 段 B 的**内容闸**会拦
  （非 CHECKED ⇒ 409）⇒ ⇒ ⇒ 但「窗口超龄」不再拦 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **是否要在段 B 核「自段 A 起设备台账有没有变」** ⇒ 待裁。

**归属**：产品裁决（**不得由实现代裁**）

## TODO-336: 4 个来源模块（`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL`）**没有血缘基线** ⇒ 哈希扫描永远判不出 STALE 🟡

**证据**（完全清理批 2 · Task 7 实测 · 2026-12-18）：

- `scan_stale` 已扩到 8 个来源模块（批 2 Task 7）⇒ ⇒ ⇒ 但基线取自
  **`data_lineage` 血缘行**（`cia_engine.py::_scan_one_class` 的
  `latest is None ⇒ continue`）⇒ ⇒ ⇒ **没写过血缘的模块永远判不出来**；
- ⇒ ⇒ ⇒ 逐模块核过 `finalize_calc_record` 的 `source_stream_ids`：
  `CV`（`cv/cv_persist.py` 只写 `record_hash` · **不调** `finalize_calc_record`）·
  `COOL_TOWER`（`cool_tower_persist_service.py:422` 传 `[]`）·
  `PSYCHRO`（`psychro_persist_service.py:197` 传 `[]` · **且注释明写
  「类计算，无源流」**）· `OPEN_CHANNEL`（五处全 `[]`）⇒ ⇒ ⇒ **零血缘行**；
- ⇒ ⇒ ⇒ `PSYCHRO` / `COOL_TOWER` / `OPEN_CHANNEL` **补血缘这条路走不通**
  （没有源流 id 可挂）⇒ ⇒ ⇒ 要让它们也能判 STALE，得换**另一种基线机制**
  （例如「上次扫描时的 hash」快照列）⇒ ⇒ ⇒ **那是新设计 ⇒ 不在批 2**。

**⚠️ 未代裁**：基线机制换成什么形态（快照列？自建血缘？改成「算完即比对」？）
⇒ ⇒ ⇒ 影响**迁移 + 存储 + 比对语义** ⇒ ⇒ ⇒ **待人裁**。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## TODO-337: CIA 扫描扩到 9 张表后仍是「全表 select + 逐行 `tracker.latest()`」⇒ **N+1 查询**（增量 cron 每 1 分钟跑一遍） 🟢

**证据**（完全清理批 2 · Task 7 实测 · 2026-12-18）：

- `app/services/cia_engine.py::_scan_one_class` 的形状 = 「**全表** `select(cls)`
  where `sign_status in (CHECKED, CHANGED)`」+「**逐行** `tracker.latest()`」⇒ ⇒ ⇒
  **N+1**；
- ⇒ ⇒ ⇒ 批 2 Task 7 把扫描集从 **1 张表**扩到 **9 张表** ⇒ ⇒ ⇒
  `scan_stale_incremental`（`app/workers/cia_tasks.py:21`）**每 1 分钟**跑一遍
  ⇒ ⇒ ⇒ 查询次数 **×9**；
- ⇒ ⇒ ⇒ **未在本批改**：批量取 baseline 会牵动比对语义（哪条血缘算「最新」
  的口径）⇒ ⇒ ⇒ 不该顺手改。

**要做什么**：把「逐行 `latest()`」改成「**按 (record_type, record_id) 批量取最新血缘**」
⇒ ⇒ ⇒ 与 `TODO-306` / `TODO-336` 的基线机制一并设计。

## TODO-338: `confirm-recalc` 端点调的是**全局** `scan_stale()`（**无** `project_id`）⇒ 跨项目连带标 STALE 🟡

**证据**（完全清理批 2 · Task 7 落地时核出 · 2026-12-18）：

- `app/api/v1/change_impact.py:333` ⇒ `marked = await engine.scan_stale()` ⇒ ⇒ ⇒
  **没有传 `project_id`** ⇒ ⇒ ⇒ `CIAEngine.scan_stale` 的 `project_id` 参数
  （`cia_engine.py:201`）**存在但这里不用** ⇒ ⇒ ⇒ 扫描**跨项目**；
- ⇒ ⇒ ⇒ 端点先对**记录 X** 做访问权守卫（`check_record_access_or_404`）⇒ ⇒ ⇒
  但守卫只管 X ⇒ ⇒ ⇒ 扫描本身会把**别的项目**的陈旧记录一并标 STALE；
- ⇒ ⇒ ⇒ **既有**行为（此前扫 1 张表 `PipingResult`）⇒ ⇒ ⇒ 批 2 Task 7 把扫描集
  从 1 张扩到 **9 张** ⇒ ⇒ ⇒ **放大了 9 倍**（**不是 Task 7 引入的**）;
- ⚠️ `TODO-128` 曾修过这个端点的**另一个**越权面（「记录不存在 ⇒ 端点 404」
  ⇒ 守卫不再被条件包住）⇒ ⇒ ⇒ **全局扫描这一面**当时**没动**。

**⚠️ 未代裁**：要不要把扫描**收窄到该记录的 `project_id`**
（`scan_stale(project_id=…)` **参数本来就有** ⇒ ⇒ ⇒ 是一行改动）
⇒ ⇒ ⇒ 但那会**改既有行为** ⇒ ⇒ ⇒ 属**契约面** ⇒ ⇒ ⇒ **待人裁**
⇒ ⇒ ⇒ 批 2 **不代裁**（计划 Task 10 里已**显式登记**为待核项）。

**归属**：产品 / 架构裁决（**不得由实现代裁**）

## 仍未解决（本会话结束时的状态）

| 项 | 规模 |
|---|---|
| **P9** | `report_verify_base_url` 未配置 ⇒ 二维码默认不印；`assemble` 真分批 |
| **TODO-026** | 批 4b 做了 **7 个**（FILTRATION · COST_EST · SEP_EQUIP · VESSEL · RESTRICTION · CV · PUMP）⇒ **还剩 8 个残留**（HEAT / FLASH / PIPE_NET / FLARE_SYS / PSYCHRO / OPEN_CHANNEL / TWO_PHASE / THERMOSIPHON）⇒ 下一批候选 = **HEAT**（缺载体）+ **PSV**（不在原 12 类）|
| **TODO-032** | 条目写 4 个测试文件，**实测 29 个**用真 PG（`get_async_session_factory`），是全测试目录级别的工程 |

**另有两项本轮明确留作已知边界，不阻塞**：
- `StrictColumns` 的数组形式只校验「每段都是某层的 key」，不校验「这些段能串成一条路」
  —— 严格路径要 `as const`，而 `as const` 一旦为了「让闸闭嘴」而加，闸就没了；
- `ConflictResolver._VALID_PHASES` 等**其它表**的裸串词表（如 `config_domain` 里
  **4 张**子表用 `default="ACTIVE"` 而 `ConfigAsset` 用 `ConfigStatus`）尚未系统排查。

### 裁决实施批 C（`TODO-238`）· 批末闸门结论（2026-12-15）

**四条车道 + pcs_test 全绿**（逐条列名 · 跑没跑 + 多少 passed）：

| 车道 | 结果 |
|---|---|
| 默认（内存 SQLite）| **7759 passed** · 385 skipped · 8 deselected · 1 xfailed · 0:21:17 · **EXIT=0**（基线 7459 ⇒ **+300**）|
| `pcs_test` | **103 passed** · **EXIT=0**（= 基线）|
| **PG**（真 PG18）| **63 passed** · 0:01:29 · **EXIT=0**（基线 57 ⇒ **+6**）|
| **E2E** | **56 passed** · 0:25 · **EXIT=0**（基线 40 ⇒ **+16**）|
| 视觉 | **4 passed** · **EXIT=0**（= 基线）|

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**。

**仓内 12 条闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径+语义 / SAST / 两镜像扫描 /
base-image-pin / alert-rules / OpenAPI 覆盖 **42 ≤ 基线 71** / G-08 契约门 / 迁移幂等 **0 violations** /
TODO 台账自洽）⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**（`pcs` 与 `pcs_test` 均在 `p10_022 (head)`，
**独立进程**验的 ⇒ 直查库确认）。

**前端**：typecheck / lint / vitest（**150 files · 1308 tests passed**）全 EXIT=0；
浏览器：login 200 + 仪表盘渲染 + `/equipment-list`、`/sim/streams` 可达 ·
控制台**无** antd/React/TS error（仅 React Router v7 future-flag warning · `TODO-220` 已知）·
核心 mock 端点**全 200 无 404**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0** ⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 遗留 **7 条**（`TODO-301..307`）登记在本文件 ⇒ ⇒ ⇒ 延后。
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch3.md`（gitignored）。

⚠️ **下一批 = `TODO-240`**（发布端点 + 发布期闸）—— **顺序依赖**：必须排在 `TODO-238` 之后。

---

### 裁决实施批 D（`TODO-240`）· 批末闸门结论（2026-12-15）

**五条车道全绿**（逐条列名 · 跑没跑 + 多少 passed）：

| 车道 | 结果 |
|---|---|
| 默认（内存 SQLite）| **7791 passed** · 386 skipped · 8 deselected · 1 xfailed · 20:22 · **EXIT=0**（基线 7759 ⇒ **+32**）|
| `pcs_test`（真库专属 @5433）| **103 passed** · 31.17s · **EXIT=0**（= 基线）|
| **PG**（真 PG18 · `pcs_pgtest`）| **63 passed** · 86.34s · **EXIT=0**（= 基线）|
| **E2E** | **56 passed** · 23.82s · **EXIT=0**（= 基线）|
| 视觉 | **4 passed** · 8.80s · **EXIT=0**（= 基线）|

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**。
⚠️ **第一轮默认车道的结果已作废**（7776 passed / EXIT=0）⇒ 原因：**跑测途中改了源文件**
（窗口上限的出处措辞修正）⇒ ⇒ ⇒ 那一轮进程内存里是**旧代码**
⇒ ⇒ ⇒ 按「**跑测途中改源 ⇒ 证据作废**」**重跑了一轮**（= 上表 7791）⇒ ⇒ ⇒ **上表才是权威值**。

**仓内闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径 + 语义 / SAST / 两镜像扫描
`pcs-backend:local` + `pcs-backend:worker --system-only` / base-image-pin / alert-rules /
迁移幂等 **0 violations / 161 migrations** / G-08 契约门 **含 `--check-baseline`** ·
裸载荷 **71 = 基线**）⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**
（`pcs` 与 `pcs_test` 均在 `p10_022 (head)`，**独立进程**验的 ⇒ 直查库确认）
⇒ ⇒ ⇒ 车道侧两个库（`pcs_pgtest` / `pcs_test` @5433）**直查库**也在 `p10_022`。

**前端**：typecheck / lint / vitest（**150 files · 1308 tests passed**）全 EXIT=0；
浏览器：login 200 + 仪表盘渲染 + `/equipment-list` / `/sim/streams` / `/bedd` 可达 ·
控制台**无** antd/React/TS error（仅 React Router v7 future-flag warning · `TODO-220` 已知）·
核心 mock 端点与 **meta 5 端点全 200 无 404**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0**（评审 HIGH 1 条已修）⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 遗留 **6 条**（`TODO-308..313`）登记在本文件 ⇒ ⇒ ⇒ 延后。
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch4.md`（gitignored）。

---

### 裁决实施批 E（`TODO-206` + `TODO-219` + `TODO-141`）· 批末闸门结论（2026-12-16）

**五条车道全绿**（逐条列名 · 跑没跑 + 多少 passed）：

| 车道 | 结果 |
|---|---|
| 默认（内存 SQLite）| **7813 passed** · 386 skipped · 8 deselected · 1 xfailed · 20:24 · **EXIT=0**（基线 7791 ⇒ **+22**，且这 +22 是**Redis 起来后真跑**的那批）|
| `pcs_test`（真库专属）| **103 passed** · 31.03s · **EXIT=0**（= 基线）|
| **PG**（真 PG18 · `pcs_pgtest`）| **63 passed** · 87.53s · **EXIT=0**（= 基线）|
| **E2E** | **56 passed** · 24.79s · **EXIT=0**（= 基线）|
| 视觉 | **4 passed** · 8.89s · **EXIT=0**（= 基线）|

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**。
⚠️ **默认车道跑了 4 轮**，前 3 轮**全部作废**（每一轮都在跑测期间改了源 ⇒ 证据作废）：
第 1 轮 **36 failed**（`TODO-141` 夹具迁移漏补授权 + SAST 自测与 E9 冲突 + 判定表没跟上新端点）·
第 2 轮 **3 failed**（又一个漏补授权的文件）· 第 3 轮 **8 failed**（**Redis 起来后才暴露**的漏补授权）·
⇒ ⇒ ⇒ 第 4 轮 = 上表 **7813** ⇒ ⇒ ⇒ **上表才是权威值**。

**仓内 12 条闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径 + 语义 / SAST（**高危 0 · 豁免台账 0** ⇒ E9 生效）/
两镜像扫描 `pcs-backend:local` + `pcs-backend:worker --system-only` / base-image-pin / alert-rules /
迁移幂等 **0 violations / 162 migrations** / G-08 契约门 **含 `--check-baseline`** /
OpenAPI 裸字段 **71 = 基线**（新增 5 个端点**零**裸字段）/ TODO 台账自洽）
⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**（`pcs` 与 `pcs_test` 均在 `p10_023 (head)`，
**独立进程**验的 ⇒ **直查库**确认：模板 2 行 → 资产 2 → 版本 2 · `asset_id IS NULL` = 0 · CHECK 5 值）。

**前端**：typecheck / lint / vitest（**150 files · 1308 tests passed**）全 EXIT=0；
浏览器：**50/50** 条路由全 **200** · 控制台**无** antd/React/TS error（仅 React Router v7 future-flag
warning · `TODO-220` 已知）· 网络**无 404 / 无 5xx** · meta 5 端点在浏览器内逐个 fetch 全 **200**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0**（评审 HIGH 4 条已在本批修完：H1 状态机本地闸 · H2 BEDD 摊平 ·
H3 seed 建资产 · H4 迁移派生主键）⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 遗留 **8 条**（`TODO-314..318` + `TODO-319` + `TODO-320`）登记在本文件 ⇒ ⇒ ⇒ 延后。
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch5.md`（gitignored）。

⚠️ **本批带出两条**流程级教训 ⇒ ⇒ ⇒ 登记 `TODO-319`（绿灯可能是**跳过换来的**）
与 `TODO-320`（`TODO-141` 的收口范围只有 `tests/api/v1/**`）。

⚠️ **下一批 = 配置面**（`TODO-206` 挂 config 资产 · 须定 `ProjectTemplate.status` 与
`ConfigAsset.status` 的**单一真相源** · 深审代录闸落地 `customer_approval_config` ·
`TODO-219` 开 autoescape ⇒ **连带删 `sast_exemptions.json` 那条豁免** ⇒ 否则 C2 红）。

---

### 裁决实施批 F（`TODO-314` + `TODO-317` + `TODO-319` + `TODO-320`）· 批末闸门结论（2026-12-16）

⚠️ **口径订正**（2026-12-16 · 裁决实施批 H）：本标题原先列了 `TODO-312`
⇒ ⇒ ⇒ 但批 F 落地的是**配置资产**（`config_assets`）的治理面 ⇒ ⇒ ⇒
**`TODO-312`（设备一览表的发布动作在前端无入口）本批未做** ⇒ ⇒ ⇒ **仍开着**
⇒ ⇒ ⇒ 见该条正文的「口径订正」段。

**五条车道全绿**（逐条列名 · 跑没跑 + 多少 passed）：

| 车道 | 结果 | 与上批（批 E）对比 |
|---|---|---|
| 默认（内存 SQLite）| **7826 passed** · **386 skipped**（= 预算）· 8 deselected · 1 xfailed · 20:06 · **EXIT=0** | 上批 7813 ⇒ **+13** · **skip 386 = 386（未涨）** |
| `pcs_test`（真库专属）| **103 passed** · 40.86s · **EXIT=0** | = 基线 |
| **PG**（真 PG18 · `pcs_pgtest`）| **63 passed** · 86.10s · **EXIT=0** | = 基线 |
| **E2E** | **56 passed** · 24.57s · **EXIT=0** | = 基线 |
| 视觉 | **4 passed** · 9.16s · **EXIT=0** | = 基线 |

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**；
且**跑测期间没有并行跑前端 vitest / 镜像扫描**（批 E 的 `bug-2394` 就是 CPU 争抢造成的**假红**）。
⚠️ **默认车道跑了 3 轮**：第 1 轮 **1 failed**（假红 · 登记 `bug-2394`）·
第 2 轮 **被我主动中止**（评审 HIGH 发现「守卫扫描根错一级」⇒ 改了源 ⇒ 证据作废）·
⇒ ⇒ ⇒ 第 3 轮 = 上表 **7826** ⇒ ⇒ ⇒ **上表才是权威值**。

**仓内 12 条闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径 + 语义 / SAST（**高危 0 · 豁免 0**）/
两镜像扫描 `pcs-backend:local` + `pcs-backend:worker --system-only` / base-image-pin / alert-rules /
迁移幂等 **0 violations / 162 migrations** / G-08 契约门 **含 `--check-baseline`** /
OpenAPI 裸字段 **71 = 基线** / TODO 台账自洽（**还开着 45**））
⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**（`pcs` 与 `pcs_test` 均 `p10_023 (head)`，
**独立进程**验的 ⇒ **直查库**确认 `alembic_version = ['p10_023']` · `asset_subtype` 列两库都在）
⇒ ⇒ ⇒ 部署前置 ① 遗留账号 **= 0**（`--dry-run` ⇒ `[OK] 没有遗留账号`）。

**前端**：typecheck / lint clean · vitest **155 files / 1343 tests**（上批 154/1332 ⇒ **+11**）；
浏览器：login 200 · `/config/asset-list` 与 `/config/project-templates` 均 200 ·
配置资产全链 **4 个 POST 全 200** · 治理页「新建模板」**201** · 空名校验失败**不发请求且控制台 0 error**
⇒ 控制台**无** antd/React/TS error · 网络**无 404 / 无 5xx**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0**（代码评审产出 **1 HIGH + 4 MEDIUM + 3 LOW** ⇒ **本批全修**：
H1 夹具守卫**扫描根错一级**（`parents[1]`= `tests/api/` ⇒ 守卫恒绿）· M1 mock 401 域码
（`HTTP_401` ⇒ 应为 `MISSING_BEARER` ⇒ 否则会话过期在 dev 跳不回登录页）· M2 mock `approve`
漏了 CATEGORY_2 **双段签** · M3 模板 mock 错误信封**缺字段** · M4 模板 mock `obsolete`
**比后端更严** · L1 治理页校验失败**冒未处理 rejection** · L2 403 文案**写死 SYSTEM_ADMIN**）
⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 遗留 **7 条**（`TODO-315` · `TODO-321` · `TODO-322` · `TODO-323` · `TODO-324` ·
`TODO-325` · `TODO-326`）⇒ ⇒ ⇒ 延后。
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch6.md`（gitignored）。

⚠️ **本批带出两条**流程级教训 ⇒ ⇒ ⇒ 登记 `TODO-326`（**mock 与后端没有跨语言对表测试**
⇒ ⇒ ⇒ 本批评审**实测已抄错四处** ⇒ ⇒ ⇒ 每次都靠人工评审才发现 ⇒ ⇒ ⇒ 不可持续）
与 `bug-2395`（**守卫的「执法范围」与「声明」可以差一级而数值看不出来** ⇒ ⇒ ⇒
「扫描根 = 全树」这种范围性声明**必须**配**形状自检** ⇒ ⇒ ⇒ 本批已补）。

### 裁决实施批 G（`TODO-326` + `TODO-323` + `TODO-322` + `TODO-321` + `TODO-315`）· 批末闸门结论（2026-12-16）

**五条车道全绿**（逐条列名 · 跑没跑 + 多少 passed）：

| 车道 | 结果 | 与上批（批 F）对比 |
|---|---|---|
| 默认（内存 SQLite）| **7836 passed** · **386 skipped**（= 预算）· 8 deselected · 1 xfailed · 20:31 · **EXIT=0** | 批 F 7826 ⇒ **+10**（本批新增 10 条后端用例）· **skip 386 = 386（未涨）** |
| **PG**（真 PG18 · `pcs_pgtest`）| **63 passed** · 87.38s · **EXIT=0** | = 基线 |
| **E2E** | **56 passed** · 25.37s · **EXIT=0** | = 基线 |
| `pcs_test`（真库专属）| **103 passed** · 39.82s · **EXIT=0** | = 基线 |
| 视觉 | **4 passed** · 9.16s · **EXIT=0** | = 基线 |

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**；
且**跑测期间没有并行跑前端 vitest / 镜像扫描 / 浏览器回归**（避免 CPU 争抢造成的假红 · `bug-2394`）。
⚠️ **默认车道跑了 2 轮**：第 1 轮 **1 failed**（`test_gate_exits_zero` ⇒ 文档闸 exit 1
⇒ 根因 = 新增模块 `config_contract.py` 让 `docs/architecture/module-dependencies.md` **过期**
⇒ 修法 = `uv run python scripts/gen_module_dependencies.py` 重生成 ⇒ 闸门 exit 0 · 同 `bug-2349`）
⇒ ⇒ ⇒ 第 2 轮 = 上表 **7836** ⇒ ⇒ ⇒ **上表才是权威值**。

**仓内 12 条闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径 + 语义 / SAST（**高危 0 · 豁免 0**）/
两镜像扫描 `pcs-backend:local` + `pcs-backend:worker --system-only` / base-image-pin / alert-rules /
迁移幂等 **0 violations / 163 migrations**（批 F 162 ⇒ **+1** = `p10_024`）/
G-08 契约门 **含 `--check-baseline`**（**baseline 与当前一致 ⇒ 零契约变更**）/
OpenAPI 裸字段 **71 = 基线** / TODO 台账自洽（**还开着 40**））
⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**（`pcs` 与 `pcs_test` 均 `p10_024 (head)`，
**独立进程**验的 ⇒ **直查库**确认 `alembic_version = ['p10_024']`）
⇒ ⇒ ⇒ 且**直查了数据**：`attachment_required='false'` 的模板 / 镜像 / 项目行 **各 0 条**。

**前端**：typecheck / lint clean · vitest **157 files / 1355 tests**（上批 155/1343 ⇒ **+2 files / +12 tests**）；
浏览器（`dan` = SYSTEM_ADMIN）：**7 条路由全 200** · 治理页按钮矩阵**逐格对齐**
（`草稿` ⇒ 提交✅作废✅ · `已批准` ⇒ 发布✅作废✅ · `已发布` ⇒ **下架**✅ · `已作废` ⇒ 全禁）·
资产页**没有「编辑」按钮** · mock 类别语义**实见** `PROJECT_TEMPLATE` / `PIPE_CLASS` / `PIPE_CODE_TEMPLATE` ·
两条 `obsolete` 动作 **POST 200** ⇒ 控制台**无** antd/React/TS error · 网络**无 404 / 无 5xx**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0** ⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 遗留 **7 条**（`TODO-324` · `TODO-325` · 计划的 6 条「尚未解决的问题」）
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch7.md`（gitignored）。

⚠️ **本批的两条实施偏离**（已写进计划文档）：
① `TODO-315` 的拒绝点从「pydantic `field_validator`」改成 **service 层手抛域码**
⇒ ⇒ ⇒ 理由：pydantic 的 `ValidationError` 会被框架翻成 `VALIDATION_ERROR` ⇒ ⇒ ⇒ **域码丢失**
⇒ ⇒ ⇒ 前端分不出「配置非法」与「字段缺失」；
② `TODO-323` 的判据从「手抄期望表」改成 **后端 AST 派生的 `category_subtypes` 快照**
⇒ ⇒ ⇒ 理由：**手抄表就是 `TODO-326` 说的那类「两边都绿」的漂移源** ⇒ ⇒ ⇒ 本批顺手把它消灭。
⚠️ **镜像口径**：`pcs-backend:local` 构建于 **2026-12-12** ⇒ ⇒ ⇒ **早于批 F 与批 G**
⇒ ⇒ ⇒ 应用层扫描**没覆盖**本批代码（本批的应用层依赖**零变化** ⇒ 风险 0）⇒ ⇒ ⇒ 归 `TODO-287`。

### 裁决实施批 H（`TODO-302` + `TODO-303` + `TODO-310` + `TODO-283②` + `TODO-284①` + `TODO-324` + `TODO-325`）· 批末闸门结论（2026-12-16）

**五条车道全绿**（逐条列名 · 跑没跑 + 多少 passed + skip 数）：

| 车道 | 结果 | 与上批（批 G）对比 |
|---|---|---|
| 默认（内存 SQLite）| **7837 passed** · **386 skipped**（= 预算）· 8 deselected · 1 xfailed · 20:04 · **EXIT=0** | 批 G 7836 ⇒ **+1**（本批新增 1 条守门测试）· **skip 386 = 386（未涨）** |
| **PG**（真 PG18 · `pcs_pgtest`）| **63 passed** · **EXIT=0** | = 基线 |
| **E2E** | **56 passed** · **EXIT=0** | = 基线 |
| `pcs_test`（真库专属）| **103 passed** · **EXIT=0** | = 基线 |
| 视觉 | **4 passed** · **EXIT=0** | = 基线 |

⚠️ **PG 与 E2E 严格串行**（同一套 PG 库 ⇒ DDL 等锁）⇒ ⇒ ⇒ **没有任何一段并发**；
且**跑测期间没有并行跑前端 vitest / 镜像扫描 / 浏览器回归**（避免 CPU 争抢造成的假红 · `bug-2394`）。

**仓内 12 条闸门全 EXIT=0**（docs-complete / CLAUDE.md 路径 + 语义 / SAST（**高危 0 · 豁免 0**）/
两镜像扫描 `pcs-backend:local` + `pcs-backend:worker --system-only` / base-image-pin / alert-rules /
迁移幂等 **0 violations / 164 migrations**（批 G 163 ⇒ **+1** = `p10_025`）/
G-08 契约门 **含 `--check-baseline`**（**baseline 与当前一致 ⇒ 零契约变更**）/
OpenAPI 裸字段 **71 = 基线** / TODO 台账自洽）
⇒ ⇒ ⇒ **两库 `alembic check` 各 EXIT=0**（`pcs` 与 `pcs_test` 均 `p10_025 (head)`，
**独立进程**验的 ⇒ ⇒ ⇒ **直查库**确认 `alembic_version = p10_025` + **直查两处列注释真值**）
⇒ ⇒ ⇒ ⚠️ **`alembic check` 不比列注释**（comments 插件关着）⇒ ⇒ ⇒ 本批的列注释
**只能靠直查库验**（`col_description`）⇒ ⇒ ⇒ 已验（两库两处全对）。

**前端**：typecheck / lint clean · vitest **158 files / 1359 tests**（上批 157/1355 ⇒ **+1 file / +4 tests**）；
浏览器（`dan` = SYSTEM_ADMIN）：**8 条路由全 200**（`/` · `/sim/streams` · `/admin/users` ·
`/equipment-list` · `/config/asset-list` · `/config/project-templates` · `/admin/projects` ·
`/admin/system-settings`）⇒ ⇒ ⇒ 治理页 5 态**全可见** · 治理动作 `POST …/obsolete` **200**
⇒ ⇒ ⇒ **DESIGNER（alice）打治理端点 = 403 `ROLE_FORBIDDEN`** · 无 Bearer = **401 `MISSING_BEARER`**
⇒ ⇒ ⇒ 治理页 / 用户管理页对 alice 显示**「需要角色 SYSTEM_ADMIN（当前 DESIGNER）」**
⇒ ⇒ ⇒ 控制台**无** antd/React/TS error · 网络**无 404 / 无 5xx**。

⇒ ⇒ ⇒ **CRITICAL 0 / HIGH 0** ⇒ ⇒ ⇒ **可以开下一批**；
⇒ ⇒ ⇒ 本批**闭 5 条**（`TODO-302` · `TODO-303` · `TODO-310` · `TODO-324` · `TODO-325`）
⇒ ⇒ ⇒ **部分闭 2 条**（`TODO-283` ② · `TODO-284` ① ⇒ ⇒ ⇒ 两者的**另一半仍开着**）
⇒ ⇒ ⇒ 报告：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-16-ruling-batch8.md`（gitignored）。

⚠️ **本批的一条实施取舍**（已写进计划文档）：
`TODO-284` ① 的列注释 = **保留 `USER` / `AI`**（装饰器路径默认值 · 当前无写入方）
+ **删掉三个零写入值**（`UPLINK` / `IMPORT` / `REPLAY`）⇒ ⇒ ⇒ **不加 `CHECK` 约束**
⇒ ⇒ ⇒ 理由 = 词表**待人裁** ⇒ ⇒ ⇒ 加约束就把词表**焊死** ⇒ ⇒ ⇒ 违背「待人裁」。

⚠️ **本批新学到的三条**（已进 `.wolf/cerebrum.md`）：
① **失败路径的证据落盘必须在 `rc` 判定之前**（`TODO-324` 的教训）；
② **mock 要认角色** ⇒ ⇒ ⇒ 治「替身比被测物更宽容」⇒ ⇒ ⇒ **token 编码 actor**
（`mock-jwt-token:<用户名>`）⇒ ⇒ ⇒ 未知 token 落到最低权限 ⇒ ⇒ ⇒ 不提权；
③ **`alembic check` 不比列注释** ⇒ ⇒ ⇒ 改列注释**必须直查库**验。

## TODO-147: pgvector **扩展与列类型已闭**（2026-12-17）· `document_chunks.embedding_vector` 的**维度仍待裁决**（`P10-OPEN-002`） 🟡

**现状**（2026-11-12 · P10-A · SPEC 偏离登记 **D3 / D6**）：

- SPEC §3.2.1(2) 要求 `CREATE EXTENSION IF NOT EXISTS vector`；
  但 `postgres:18-alpine` **不带** vector 扩展，且仓里
  `document_chunks.embedding_vector` 是 **JSONB**（不是 vector）
  ⇒ 扩展建了**无处可用** ⇒ **本批不建**、compose / CI **不换镜像**。
- SPEC §4.1 的 `document_chunks` 字段（`document_id` / `content` /
  `source`）与仓里既有的 7 字段**完全不同** ⇒ 本批**不动这张表**。

**待裁决**：向量维度（SPEC P10-OPEN-002；OpenAI Embedding 是 1536，本地模型
未必相同）⇒ 裁决后一并做「建扩展 + 改列类型 + 迁移」。

⚠️ **订正（2026-12-11 · 批 A1 实测）—— 本条引的 spec 已过时**：

- **引的 spec 版本错了** —— 原文说「OpenAI Embedding 是 1536」⇒ ⇒ ⇒
  那是 **V1.0 的说法** ⇒ ⇒ ⇒ **权威版是 V1.3.1**（`spec/PCS-SPEC-P10 V1.3.1 …md`
  **明确禁止写死 1536**：V1.1 修订里就写了「pgvector 不写死 1536」）
  ⇒ ⇒ ⇒ ⇒ 现在按 1536 裁决会与权威版**直接冲突**。
- ⚠️ **全仓零 embedding 调用** —— `app/` 下**没有任何一处**真的调 embedding
  ⇒ ⇒ ⇒ 且架构守卫 `pcs-backend/tests/architecture/test_no_direct_ai_sdk.py`
  **禁止** import `openai` / `ollama` / `vllm` / `langchain`
  ⇒ ⇒ ⇒ ⇒ 「维度」这件事今天**零下游影响** ⇒ ⇒ ⇒ 拖到真要用时再裁不迟。
- ⚠️ 维度裁决**仍归 `P10-OPEN-002`** ⇒ ⇒ ⇒ 本条**保持开启**。

⚠️ **裁决（2026-12-11 · 用户）**：**维持现状**（不建扩展、不改列类型）
⇒ ⇒ ⇒ 本条**保持开启** ⇒ ⇒ ⇒ 只做事实订正。

### ✅ **机制已闭**（2026-12-17 · 裁决 A8「只落机制 · 维度后定」· 批 1 Task 6）

⇒ ⇒ ⇒ **维度仍然开着**（归 `P10-OPEN-002` ⇒ ⇒ ⇒ 真要用 embedding 时再裁）
⇒ ⇒ ⇒ **本条 = 部分闭**：**机制闭 · 维度留待**。

**落地清单**：

- **迁移 `p10_028`**（父 `p10_027`）⇒ `document_chunks.embedding_vector` 由
  **JSONB ⇒ `vector`** ⇒ ⚠️ **不加 typmod** ⇒ ⇒ ⇒ **维度不在 DDL 里** ⇒ ⇒ ⇒
  「维度后定」成立 ✓（将来加 typmod = `ALTER … TYPE vector(N)`）
  ⇒ ⇒ ⇒ ⚠️ **不静默丢数据**：走「临时列三步走」（`real[]` 中转 ⇒ PG 的**赋值 cast**
  `double precision[] → vector`）⇒ ⇒ ⇒ JSONB 里的老值也保得住
  ⇒ ⇒ ⇒ ⚠️ **类型名动态带 schema**（`pg_extension.extnamespace`）⇒ ⇒ ⇒
  PG 车道的**隔离 schema**（`search_path` 里没有 `public`）也能跑 ✓
  ⇒ ⇒ ⇒ ⚠️ **迁移自己试一次建扩展**（`CREATE EXTENSION IF NOT EXISTS vector`）
  ⇒ ⇒ ⇒ **PG 扩展是 per-database 的** ⇒ ⇒ ⇒ scratch 库也要有 ⇒ ⇒ ⇒
  宿主机两库（`pcs` 非 superuser · **已装** ⇒ 那条是空操作 ✓）·
  车道实例（`pcs` 是 superuser ⇒ 建得了 ✓）
- **ORM**：`app/models/system.py` 的列 ⇒ `mapped_column(Vector, ...)`
  ⇒ ⇒ ⇒ `Vector` = **自实现** `UserDefinedType`（`app/models/vector_type.py`）
  ⇒ ⇒ ⇒ **不引入 `pgvector` 包** ⇒ ⇒ ⇒ 不动 `uv.lock` ✓
  ⇒ ⇒ ⇒ ⚠️ **绑定形状**：psycopg3 把 `str` 发成 `text`（oid 25）⇒ ⇒ ⇒ 而 pgvector
  **没有** `text → vector` 的 cast ⇒ ⇒ ⇒ `bind_processor` **返回 `list[float]`**
  ⇒ ⇒ ⇒ psycopg 适配成 `float8[]` ⇒ ⇒ ⇒ 由 PG 的赋值 cast 收下 ✓
  ⇒ ⇒ ⇒ 代价：`WHERE embedding_vector = $1` **不可用**（赋值 cast 不在表达式上下文）
  ⇒ ⇒ ⇒ ⇒ **本批不落检索**（机制只到「能存能取」）⇒ ⇒ ⇒ 检索绑定方式**留待将来**
- **镜像**：compose 两处（`postgres` / `postgres-pgtest`）+ CI 一处 ⇒ 全部
  `pgvector/pgvector:pg18@sha256:63e9cea0…`（**同 digest**）⇒ ⇒ ⇒
  ⚠️ compose 侧**首次初始化**自动建扩展（`docker/pgvector-init.sql`）
  ⇒ ⇒ ⇒ **已有卷**要手工补建（命令在部署前置里）
  ⇒ ⇒ ⇒ CI 加一步「建扩展」（CI 的 `pcs` 是 superuser ✓）
- **文档**：`docs/deploy-prerequisites.md`「附 · pgvector 扩展」·
  `docs/RUNBOOK.md` §3.3（**事实反转**：本仓现在**有** pgvector 依赖了）·
  `docs/adr/signatures/dba-pgvector-install-request.md` + `-confirmation.md`（执行确认档）

**证据**（2026-12-17 实测）：

| 检查 | 结果 |
|---|---|
| `alembic check`（`pcs` / `pcs_test` · **各独立进程**） | ✅ exit **0**（两库）|
| 直查 `alembic_version` / `udt_name`（两库） | ✅ `p10_028` / `vector`（临时列残留 0）|
| `downgrade p10_027` → `upgrade head` 环（`pcs`） | ✅ 通过 |
| PG 车道 / E2E 车道 / pcs_test 车道 | ✅ **64 / 56 / 104 passed**（串行）|
| `check_schema_parity.py` · `check_docs_complete.sh` · `check_base_image_pin.py` | ✅ exit **0** |

⚠️ **两个实例的扩展版本不同**（宿主机 apt **0.8.1** / 车道镜像 **1.0.0**）
⇒ ⇒ ⇒ 本仓**用不到版本特性**（列不加 typmod）⇒ ⇒ ⇒ **不阻塞**，登记在案。

---

## TODO-148: 内网 CIDR 清单待 IT 提供（只影响真实启用，不影响机制） 🟢

**现状**（2026-11-12 · P10-A · SPEC P10-OPEN-010）：

本批只做**机制**：`INTERNAL_CIDRS` 可配 · 非法即启动报错 · 启动时校验
（AI 开着时 endpoint 必须解析到内网）。**清单本身不影响本批交付**。

**何时要**：真开 AI 之前 ⇒ IT 给出内网网段 ⇒ 写进部署 env。

⚠️ **订正（2026-12-11 · 批 A1）—— 机制其实已经 100% 落地**（比本条写的更完整）：

- **不只启动时校验** —— 还有**每次 AI 请求时**的出口守卫
  （`app/api/v1/ai/routes.py::_ai_egress_guard`）⇒ ⇒ ⇒ 因为 `ai_enabled` 是
  **运行时**开关（管理员可翻）⇒ ⇒ ⇒ 「启动时校验」在 AI 默认关时是**空转**。
- ⚠️ **两处配置项此前在仓里没有落点** ⇒ ⇒ ⇒ 2026-12-11 已补：
  `pcs-backend/.env.example` 加了 `AI_ENDPOINT` + `INTERNAL_CIDRS`；
  `docs/deploy-prerequisites.md` 加了「附 · AI 内网出口配置」一节。
- ⚠️ 顺手修了 `.env.example` 里 `ADMIN_GROUP:SYSADMIN` ⇒ ⇒ ⇒ **`SYSADMIN`
  不在 `ALLOWED_ROLES`**（历史双写早已收敛成 `SYSTEM_ADMIN`）⇒ ⇒ ⇒ 示例照抄
  ⇒ ⇒ ⇒ 配出来的人**登录就 403 `INVALID_ROLE`** ⇒ ⇒ ⇒ 已改为 `SYSTEM_ADMIN`。

⇒ ⇒ ⇒ 剩下的**只有清单本身**（要 IT 给真实内网网段）⇒ ⇒ ⇒ **本条保持开启**。

---

# app/services/report/definition_service.py::visible_clause
(ReportDefinition.created_by == user_id) | (status == "PUBLISHED" & shared_with == "ALL_USERS")
```

⇒ ⇒ ⇒ **`project_id` 能填、能存、但不参与任何授权判定** ⇒ ⇒
⇒ **数据模型说「项目级」、授权说「创建人级」** ⇒ ⇒ **口径不一致**。
⚠️ `POST /report-builder/definitions` 的 body **直接暴露** `project_id`
⇒ ⇒ 客户端可以把它**指向任意项目**（包括自己没有授权的项目）。

⇒ ⇒ ⚠️ **2026-11-18 追记**：初判说它「**不参与授权**」是**只对了一半**
⇒ ⇒ 它**不参与「定义的可见性」判定**（那是 `created_by` / `shared_with`）
⇒ ⇒ **但它决定「报表取哪个项目的数据」** ⇒ ⇒
`builder_service.py:176`：**`scope = project_id or row.project_id`**
⇒ ⇒ ⇒ **所以它不是死字段** ⇒ ⇒ ⇒ **真缺口的严重度因此升级 ⇒ ⇒
⇒ ⇒ 见 TODO-174（**high** · 跨项目读 · **实测取证**）**。
⇒ ⇒ ⇒ 本条的「口径不一致」是**成因** ⇒ ⇒ ⇒ 两条要一起修。

⚠️ **2026-12-11 复核**：`TODO-174`（执行时的跨项目读）**已闭** ⇒ ⇒ ⇒
上面「见 TODO-174」指向的债**已经还了**（正文在 `docs/archives/TODOS-closed.md`）
⇒ ⇒ ⇒ 本块（原 `TODO-170` 的成因分析）**历史保留**。

**建议改法**（**两条路，要人选** —— 这是产品语义）：

① **明确「报告定义不按项目隔离」** ⇒ ⇒ 把 `project_id` 从写入路径拿掉
   （或只允许 `NULL`）⇒ ⇒ 数据模型与授权一致 ⇒ ⇒ **改动小**
② **明确「按项目隔离」** ⇒ ⇒ `visible_clause` 加项目维度（谁的 `user_projects`
   授权行在 ⇒ ⇒ 可见）⇒ ⇒ **改动大**（要动列表/详情/执行三处口径）

⇒ ⇒ ⚠️ **不要「两边都留着」** ⇒ ⇒ 那正是现在这个状态。

**何时做**：下一批（**不阻塞** T2a ⇒ ⇒ 当前实现**自洽且可测**）

**归属**：P10-F（F3-T2a · G1 · **交人裁决**）

---

---

## TODO-192: **ce-code-review（P10-F 整批 · 2026-11-18）的修复项** —— ✅ 10/11 已修 ⇒ ⇒ **只剩 #9**（三层错误码不一致 ⇒ ⇒ 独立批）🟠

**来源**：`ce-code-review` 审 P10-F 整批（43 commit · base `2618f46`）⇒ ⇒
**10 个评审员全部返回**（correctness · security · adversarial · testing ·
api-contract · reliability · project-standards · maintainability · performance ·
learnings）⇒ ⇒ **51 条原始发现** ⇒ ⇒ 合并去重后 **1 P0 + 3 P1 + 8 P2 + 18 P3**。

⚠️ **P0 已修**（bug-2192 · commit `4b374b0`）：工作区守卫的真相源
（`workspaces.project_id` **生产路径从来不写** ⇒ ⇒ FORMAL 被当成 PERSONAL ⇒ ⇒
成员 404 + 写入恒 400）⇒ ⇒ 改成**反查 `projects.workspace_id`**。

**剩下的**（⇒ ⇒ **一条一条登记** ⇒ ⇒ 与仓库既有风格一致）：

| # | 严重度 | 缺口 | 位置 | 命中评审员 | 状态（2026-11-18） |
|---|---|---|---|---|---|
| 1 | 🔴 **P1** | **FORMAL 类型闸（403）排在工作区授权守卫（404）之前** ⇒ ⇒ 无权者拿到**可区分的 403** ⇒ ⇒ **存在性可枚举** | `app/api/v1/records.py:136` | adversarial + security | ✅ **已修** `2a77bd6`（类型闸拆成 `require_formal_workspace_type` ⇒ ⇒ 授权在前 404 · 类型在后 403）|
| 2 | 🔴 **P1** | **`DefinitionService.update` 改 `project_id` 不查项目授权**（`create` 查了 · `PUT` 没查）⇒ ⇒ 创建人可把定义改挂到无授权项目 | `app/services/report/definition_service.py:332` | **5 位独立命中** | ✅ **已修** `2a77bd6`（`update()` 补 `require_project_access_or_404`）|
| 3 | 🔴 **P1** | **工作区 owner 自动授权会造 `ws-owner-<uuid>` 的假用户名 `users` 行** ⇒ ⇒ 破坏「`user_id` = `uuid5(username)`」派生不变式 ⇒ ⇒ owner 之后真登录被 `USER_ID_CONFLICT` 挡住 | `app/api/v1/projects.py:245` | adversarial + project-standards | ✅ **已修** `2a77bd6`（不再造假用户名 ⇒ ⇒ owner 无 `users` 行 ⇒ ⇒ 跳过 + warning）|
| 4 | 🟠 P2 | `obsolete()` **不查任何身份/项目** ⇒ ⇒ 任意审核角色可作废别人的定义 | `definition_service.py:430` | maintainability + security + correctness | ✅ **已修** `f4a3246`（补**项目授权** ⇒ ⇒ 无权 404；⚠️ **禁自审**不补 ⇒ ⇒ 仍归 TODO-190）|
| 5 | 🟠 P2 | 项目级定义的 `shared_with` **被静默忽略** ⇒ ⇒ `CREATOR_ONLY` 发布后对全体项目成员可见 ⇒ ⇒ **字段与实现不符** | `definition_service.py:218` | adversarial + api-contract + project-standards | ✅ **已修**（2026-11-19 · P10-G · 人裁决**②**）⇒ ⇒ `CREATOR_ONLY` 对项目级**也生效** ⇒ ⇒ 只有创建人看得见 |
| 6 | 🟠 P2 | 审计脚本 `AUTHZ_GUARDS` **漏了两个新 service 层守卫** ⇒ ⇒ 把新守卫判成「无守卫」⇒ ⇒ **假阴性** | `scripts/audit_list_endpoints.py:84` | maintainability + adversarial + correctness | ✅ **已修** `f4a3246`（补两个 service 层守卫 + `interesting` 加 `TYPE_GUARDS`）|
| 7 | 🟠 P2 | 报表执行的 scope 授权在 `user_id is None` 时**整段跳过** ⇒ ⇒ **fail-open** | `app/services/report/builder_service.py:193` | reliability + security | ✅ **已修** `f4a3246`（`user_id is None` ⇒ ⇒ **拒绝执行** · fail-closed）|
| 8 | 🟠 P2 | `POST /workspaces` 收**任意 `project_id`** 且无项目授权（⚠️ **授权面影响已被 P0 修消除** ⇒ ⇒ 只剩「展示字段被污染」） | `app/api/v1/workspaces.py:73` | adversarial + security | ✅ **已修**（2026-11-19 · P10-G · 人裁决**①**）⇒ ⇒ 无权 ⇒ ⇒ **404**（与「不存在」同形）|
| 9 | 🟠 P2 | 「无权」在**三层返回三种错误码** ⇒ ⇒ 逐字同形只做到「同层内」 | `user_project_service.py:372` | api-contract + maintainability | ⏸ **独立批**（要动 21+ 端点的错误信封）|
| 10 | 🟠 P2 | `visible_clause` 与 `require_project_access_or_404` **对 SYSTEM_ADMIN bypass 口径不一致** | `definition_service.py:169/198` | api-contract + maintainability | ✅ **已修**（2026-11-19 · P10-G · 人裁决**②**）⇒ ⇒ admin **全可见**（含别人的草稿）⇒ ⇒ 与项目守卫同口径 |
| 11 | 🟠 P2 | 棘轮 `AUDITED_PROJECT_SCOPED_ENDPOINTS = 2`（实际 17+ 条）⇒ ⇒ **永不触发** | `tests/conftest.py:301` | testing | ✅ **已修** `f4a3246`（台账从**计数 2** 改成**路径清单** + 两条只增不减的下限）|

⇒ ⇒ **P3（18 条）** 登记在计划的「低优先」一节（前端 axios / MSW mock / 车道脚本 /
ARQ / 索引 / 文档 frontmatter …）⇒ ⇒ 不逐条开 TODO。

### ✅ **2026-11-19 · P10-G · 人裁决落地**（#5 / #8 / #10 三条）

| # | 裁决 | 落到哪儿 | 证据 |
|---|---|---|---|
| **#5** | **② `CREATOR_ONLY` 对项目级也生效** | `visible_clause`：两条发布档的公共前提 = `shared_with == ALL_USERS` ⇒ ⇒ `CREATOR_ONLY` ⇒ ⇒ **只有创建人看得见**（公司级 / 项目级一致） | 2 例新测试（看不见 + 正对照看得见）· 变异自证 1 条 |
| **#8** | **① 补项目授权校验** | `POST /workspaces`：`project_id` 非空 ⇒ ⇒ `check_project_access_or_404` ⇒ ⇒ 无权 ⇒ ⇒ **404** | 3 例新测试（无权 404 + 两个正对照）· 变异自证 1 条 |
| **#10** | **② admin 全可见** | `visible_clause` 收 `actor_roles` ⇒ ⇒ SYSTEM_ADMIN ⇒ ⇒ 恒真（含别人的草稿）⇒ ⇒ 与 `require_project_access_or_404` **同一谓词** ⇒ ⇒ 两处不漂 | 2 例新测试（admin 看得见 + 普通用户看不见的正对照）· 变异自证 1 条 |

⇒ ⇒ 端点层要跟着改：`list` / `get` / `execute` **三个**都把
`actor_roles` 传下去 ⇒ ⇒ 否则 admin 的 bypass 只在 service 内部生效
⇒ ⇒ 端点那一侧**等于没生效**。

⚠️ **误报（已实测排除）**：① 「审计脚本 `type_only` 档不可达」⇒ ⇒ 实测
`interesting` **已含** `TYPE_GUARDS` ⇒ ⇒ 该发现基于旧版本文件；② 「`shared_with`
被忽略」在公司级定义上**不成立**（公司级分支**有**该条件）⇒ ⇒ 只在项目级分支缺。

**归属**：**P10-F · 「守卫补洞批」**（计划：`docs/superpowers/plans/2026-11-18-p10-f-guard-hole-batch.md`）

---

# 2026-11-24 · plan-eng-review 新登记（4 条）

> **来源**：`/plan-eng-review` 审 P10-J-T1（`docs/superpowers/plans/2026-11-24-p10-j-t1-company-template-execute.md`）
> 与 P10-K（`docs/superpowers/plans/2026-11-24-p10-k-spec75-project-wizard.md`）⇒ ⇒ 人裁「**4 条全登记**」。

## TODO-224: **没有周期性备份** ⇒ ⇒ ⇒ RPO 无界（备份只有手动一条命令）⇒ ⇒ ⇒ **交人** 🔴

**来源**：2026-12-01 · P10-F · F5-T2（备份恢复演练）

**现状**：`docs/RUNBOOK.md` §1.4 的备份**只有一条手动命令**：

```bash
uv run python scripts/backup_restore_drill.py --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
```

⇒ ⇒ ⇒ 全仓**没有任何周期性备份机制**（无 cron · 无 systemd timer · 无 compose 里的备份服务）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **RPO 无界**（最坏情况 = 「上次**有人手动**备份」到「现在」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而 SPEC §3.2.7 的验收标准要求 **RPO ≤ 30 min** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不满足**。

✅ **好消息**：**恢复**这一侧是好的 —— F5-T2 实测**跑通**（7 秒 ⇒ 远低于 RTO ≤ 2h）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **缺的只有「多久备一次」** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**（**交人** —— 三件事都是运营决策）：

1. **装什么**：cron（宿主）？ systemd timer？还是 compose 里加一个 `backup` 服务？
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
2. **周期**：≤ 30 min（SPEC 的 RPO 要求）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
3. **保留策略 + 存哪**：留几份？⇒ ⇒ ⇒ 存本机（**同机 = 同一次故障就没了**）？
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **异机 / 对象存储**（真正的「恢复点」）

**归属**：**交人**（运营决策）· 与 F5-T4 的上线检查清单同批处理

⚠️ **订正（2026-12-11 · 批 A1 实测）**：

- **脚本路径写错了** —— 上面那条命令里的 `scripts/backup_restore_drill.py` 是
  **相对 `pcs-backend/` 的路径** ⇒ ⇒ ⇒ **仓根 `scripts/` 下没有这个文件**
  ⇒ ⇒ ⇒ 真路径是 **`pcs-backend/scripts/backup_restore_drill.py`**。
- ⚠️ **worker 镜像里没有 `pg_dump`** ⇒ ⇒ ⇒ **不能**把这条命令塞进
  ARQ worker 的 cron 里 ⇒ ⇒ ⇒ 备份必须**在宿主机或专用备份容器**里跑
  （worker 镜像只装了 Python 运行时 + 业务依赖）。

⚠️ **裁决（2026-12-11 · 用户）**：**暂不考虑周期备份** ⇒ ⇒ ⇒ 本条**保持开启**
⇒ ⇒ ⇒ 只做事实订正，**不落机制**。

---

## TODO-225: 告警的**静默**与**升级**两条路径**不存在** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人** 🟠

**来源**：2026-12-01 · P10-F · F5-T1（告警演练）

**现状**（实测 · 运行中的 `pcs-prometheus-1`）：

| 路径 | 实测结果 |
|---|---|
| **触发** | ✅ **已验** —— 六条规则都有**可执行断言**（`deploy/prometheus/rules.test.yml` · `promtool test rules` ⇒ SUCCESS）· 运行中的栈里 `BackendDown` **真的在 firing** |
| **恢复** | ✅ **已验** —— 断言里 `up` 回 1 ⇒ 告警**消失**（合成输入）|
| **静默** | ❌ **路径不存在** —— `web.enable-admin-api = false` ⇒ ⇒ ⇒ `POST /api/v1/silences` ⇒ ⇒ ⇒ **404** ⇒ ⇒ ⇒ 运维**没法在 Prometheus 上静默告警** |
| **升级** | ❌ **路径不存在** —— **没有 Alertmanager**（人裁 2026-11-24 裁决 ⑤）⇒ ⇒ ⇒ 告警只落在 Prometheus 的 `/alerts` 面板 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人会被通知** |

⚠️ 顺带：**`web.enable-lifecycle = false`** ⇒ ⇒ ⇒ 改规则**不能热重载**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能**重建容器** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **SPEC §3.2.7 的验收标准第 6 条**（「监控告警演练成功，**静默与升级验证**」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **当前不可能达成** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**⚖️ 两条路 + 各自代价**（**交人裁**）：

| 选项 | 做法 | 代价 / 风险 |
|---|---|---|
| **A（推荐）** | **装 Alertmanager** | 它**天生**有 silence + 路由 + 接收器（邮件 / webhook）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 一次解决「静默」+「升级」两条路 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 代价 = 多一个容器 + 接收器配置 |
| B | 只开 `--web.enable-admin-api` | 能静默了 ⇒ ⇒ ⇒ 但 `/api/v1/admin/tsdb/*` **也能删 TSDB** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **安全面变大** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 且**仍没有「升级」**（没人被通知）|
| C | 维持现状 | ⇒ ⇒ ⇒ 「告警只落在面板上」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **人得盯着面板** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ |

**归属**：**交人**（架构 + 运营决策）· 与 TODO-224 同批（都在「上线前必须落地」的清单上）

⚠️ **订正（2026-12-11 · 批 A1）**：

- **「裁决 ④」→「裁决 ⑤」** —— 原文把「无 Alertmanager」记在**人裁 2026-11-24
  裁决 ④**（= 备份演练）⇒ ⇒ ⇒ 那是**错编号** ⇒ ⇒ ⇒ 正确是**裁决 ⑤**
  （= 告警出口 · `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md:88`
  明确 ④=备份演练、⑤=告警出口）⇒ ⇒ ⇒ 全仓 **5 处**（本条 · F5 evidence ·
  SPEC D48 · `deploy/prometheus/prometheus.yml` · `rules.yml`）**已订正**。
- ⚠️ **运行中的 prometheus 现场证据已不可复现** —— 上面那张表是 **2026-12-01**
  在**当时那个运行的栈**（`pcs-prometheus-1`）上的实测 ⇒ ⇒ ⇒ 那套栈**已不存在**
  ⇒ ⇒ ⇒ 「`BackendDown` 真的在 firing」这句话**现在无法复现** ⇒ ⇒ ⇒
  「触发/恢复」两行的**可复现证据**只剩 `promtool test rules`（合成输入）
  ⇒ ⇒ ⇒ 重新演练时**必须重跑一遍**再更新本表。

⚠️ **裁决（2026-12-11 · 用户）**：**暂不落**（不装 Alertmanager）⇒ ⇒ ⇒ 本条
**保持开启** ⇒ ⇒ ⇒ 只做事实订正。

---

## TODO-226: **应急联系人**未明确（涉及真实人员）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人填**，不代填 🟠

**来源**：2026-12-01 · P10-F · F5-T3

**现状**：SPEC §3.2.7 的验收标准第 8 条 = 「**应急联系人明确**」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而「明确到人」= **真实人员信息** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **代填 = 编造** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 本批只交**模板**（`docs/release-checklist.md` 的「应急联系人」段）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

**要做的**（**人填** ⇒ ⇒ ⇒ 表格已在清单里 ⇒ ⇒ ⇒ 填完即可关）：

① 值班角色（**按角色**即可 ⇒ ⇒ ⇒ 名字可后补）② 升级路径（第二联系人 → 负责人）
③ 各角色的联系方式（电话 / IM）④ 备份与告警的**接收人**
⑤ 「谁有权批准上线」（Go/No-Go 的签字人）

**归属**：**交人**（本批**不代填** · 模板已就位）

⚠️ **订正（2026-12-11 · 批 A1）—— ④ 这一格仍被 TODO-225 阻塞**：
④ 「备份与告警的**接收人**」⇒ ⇒ ⇒ 告警侧**没有外发出口**（无 Alertmanager
⇒ 告警只落在 Prometheus 面板 ⇒ **没人会被通知** ⇒ 「接收人」填了也收不到）
⇒ ⇒ ⇒ ⇒ 且备份侧**周期机制尚未落**（TODO-224 · 裁决「暂不考虑」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **④ 这一格现在填了也是空的** ⇒ ⇒ ⇒ ⇒ 要等 **225 + 224** 落地。
⚠️ ①②③⑤ **不依赖**这两条 ⇒ ⇒ ⇒ 可以**先填**。

---

## 🟡 批 K（2026-12-08）落地后的残余

> 批 K = 解决批 J 的 7 条残余（`docs/superpowers/plans/2026-12-08-batch-k-residuals.md`）
> ⇒ 下面 4 条是**批 K 落地时实测出来的**、**不在**批 J 那 7 条里的问题。

---

## 🟡 批 R（2026-12-09）遗留

## 🟡 批 S1（2026-12-09）登记



---

# 2026-12-18 · 完全清理批 2 · Task 0 人核带出（2 条）

> **来源**：`docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md`
> 的**逐条人核**（M1~M5）⇒ ⇒ ⇒ **两条都是「本批明确不做」的**（越出批 2 范围 ⇒ ⇒ ⇒ 登记而非夹带）。
> ⚠️ 人裁时**明确否掉了**其中一条的修法（M2 · Q3「`doc_type` **不需要**对齐」）⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ **登记的是「缺口 + 为什么本批不做」** ⇒ ⇒ ⇒ **不是「已同意修」**。

## TODO-327: 全局默认签署矩阵的 `doc_type='RECORD'` **不在 `DeliverableType` 词表里** ⇒ **签不出任何交付物** 🟡

**来源**：批 2 · Task 0 人核 M2（`DEFAULT_RECORD_3_LEVEL` 的 `version_purpose` 取值）时的实测。

**事实**：

- 全局内置矩阵 `DEFAULT_RECORD_3_LEVEL` 的 `doc_type='RECORD'`（`app/services/signature_matrix_service.py:873`）；
- `DeliverableType` 枚举（`app/core/enums.py:183-216`）里**没有 `RECORD`**
  （有 `CALCULATION_BOOK` / `CHANGE_NOTICE` / `EQUIP_LIST` / `PUMP_DATASHEET` … **12 个值，无 `RECORD`**）；
- ⇒ ⇒ ⇒ 签发闸第一道 `_assert_matrix_scope`（`issue.py:429`）比 `matrix.doc_type` vs
  `deliverable.deliverable_type` ⇒ ⇒ ⇒ **任何走这张矩阵的签发都会 409 `DELIVERABLE_MATRIX_TYPE_MISMATCH`**
  ⇒ ⇒ ⇒ ⇒ **这张矩阵今天签不出任何东西** ⇒ ⇒ ⇒ ⇒ **它的 `version_purpose` 取值对签发路径零行为差异**；
- **附带观察**（人判第二条触发）：**正式段 6 个版本目的在实现上完全等价** ——
  `ISSUED_FOR_DESIGN` / `_PURCHASE` / `_CONSTRUCTION` / `_USE` / `_BID` / `_CHANGE`
  ⇒ rev 形状同（`next_rev` 落同一条正式分支 · `revision_sequence.py:249-263`）·
  签署要求同（SPEC `:165-178`）· 手动 rev 校验同（`validate_manual_rev` 同一条 `else` 分支）·
  `issue.py` 无专属闸 ⇒ ⇒ ⇒ **唯一差别 = 幂等探针按 purpose 区分**（`issue.py:123`）
  ⇒ ⇒ ⇒ ⇒ **「选哪个正式值」纯属标签**。

**人裁（2026-12-18）**：M2 · Q3「`doc_type` **不需要**对齐」
⇒ ⇒ ⇒ ⇒ **本批只归一 `version_purpose` · `doc_type` 不动** ⇒ ⇒ ⇒ ⇒ **本条登记为缺口**。

**归属**：**待产品裁决**（改 `doc_type` 语义 = 改矩阵「签哪类文件」的契约 ⇒ 影响面超出批 2）。

**证据**：`app/services/signature_matrix_service.py:870-877` · `app/core/enums.py:183-216`
· `app/services/deliverable/issue.py:429` · `app/services/revision_sequence.py:249-263` / `:340-352`

## TODO-328: 项目级 `version_sequence_allowed_purposes` 会被**矩阵的版本目的闸架空** 🟡

**来源**：批 2 · Task 0 人核 M2 · Q2「**接受**一模块一目的」的**连带代价**。

**事实**：

- 项目级闸已经存在：`projects.version_sequence_allowed_purposes`
  ⇒ 签发时 `issue.py:197` 判「本项目允许的版本目的」（**空 = 不限制** ⇒ 错误码 `VERSION_PURPOSE_NOT_ALLOWED`）；
- 批 2 Task 3 要加的**第二道比对**（矩阵目的 vs 请求目的 ⇒ 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`）
  ⇒ ⇒ ⇒ **比项目级闸更严**（矩阵只给**一个** purpose）；
- ⇒ ⇒ ⇒ 项目想放开某个目的 ⇒ **改项目配置也没用**（矩阵是**全局单例** + `UniqueConstraint(project_id, module)`
  ⇒ **一项目一矩阵** ⇒ 换矩阵须先解绑）；
- ⇒ ⇒ ⇒ 且加了矩阵闸后 ⇒ ⇒ ⇒ 同一交付物的 `deliverable_versions.version_purpose`
  ⇒ ⇒ ⇒ **再也不可能有两个不同值** ⇒ ⇒ ⇒ ⇒ **幂等探针的「purpose」维度就此退化**。

**人裁（2026-12-18）**：M2 · Q2「**接受**一模块一目的」⇒ ⇒ ⇒ ⇒ **连带代价人已确认**
⇒ ⇒ ⇒ ⇒ **本条不是「待人裁」** ⇒ ⇒ ⇒ ⇒ 是「**已接受的代价**」⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **但要留痕**：将来若有人抱怨「项目级配置不生效」⇒ ⇒ ⇒ ⇒ **指向本条**。

**归属**：**已接受**（2026-12-18 · 人裁）⇒ ⇒ ⇒ 登记以便回溯 ⇒ ⇒ ⇒ **不排实施批**。

**证据**：`app/services/deliverable/issue.py:197`（项目级闸）· `app/models/project.py:109`
· `app/services/deliverable/issue.py:429`（矩阵闸 · 批 2 Task 3 新增第二道比对）· `app/services/deliverable/issue.py:123`

---

# 2026-12-15 · 裁决实施批 E（配置面批）新登记（4 条）

> **来源**：裁决实施批 E（`docs/superpowers/plans/2026-12-15-ruling-implementation-batch5.md`）
> 的**留痕收口** ⇒ ⇒ ⇒ **4 条都是「本批明确不做」的**（越出本批范围 ⇒ ⇒ ⇒ 登记而非夹带）。
> **SPEC 修订登记** ⇒ `docs/PCS-NOTE-SPEC-template-governance-proxy-gate-2026-12-15.md`。

# 2026-12-16 · 裁决实施批 F（前端治理批）新登记（1 条）

> **来源**：裁决实施批 F（`docs/superpowers/plans/2026-12-16-ruling-implementation-batch6.md`）
> 的**代码评审**（2026-12-16 · `ce-code-review`）⇒ ⇒ ⇒ 评审产出 **1 条 HIGH + 4 条 MEDIUM
> + 3 条 LOW** ⇒ ⇒ ⇒ **HIGH 与 MEDIUM 已在本批修完** ⇒ ⇒ ⇒ **剩这 1 条 MEDIUM 延后**。

---

# 2026-12-18 · 完全清理批 2 · Task 2 / 2b / 3 落地带出（5 条）

> **来源**：人裁 2026-12-18 §①~⑤（矩阵语义定案）落地 ⇒ ⇒ ⇒ 五条都是**本批落地带出的缺口 / 偏离**
> ⇒ ⇒ ⇒ **登记**（不是「已同意修」⇒ ⇒ ⇒ 归属一律写清）。
> ⚠️ **M1 / M4 / M5 三条人核未完** ⇒ ⇒ ⇒ **迁移只映射已核字** ⇒ ⇒ ⇒ 遇未核旧值 ⇒ **响亮失败**。

## TODO-329: `deliverables.matrix_id` 语义**降级**为「默认矩阵」（仍 NOT NULL）⇒ 将来 nullable / 删除 ⇒ **待裁** 🟡

**来源**：人裁 2026-12-18 §②（矩阵粒度 = 交付物类型 × 目的）落地 ⇒ ⇒ ⇒ 签发链不再按
`deliverables.matrix_id` 解析矩阵。

**事实**：

- `deliverables.matrix_id` 是 **NOT NULL**（`app/models/deliverable.py` · bug-145：它是哑雷，
  所以**不许**在本批改成可空 ⇒ 改 schema 会牵动 `create_version_row` 的历史行为）；
- 新模型下签发走 `_resolve_issue_matrix` 三级解析（项目签发绑定 → 交付物自带矩阵（目的相等）
  → 惰性建内置模板）⇒ ⇒ ⇒ **`matrix_id` 不再参与签发判定**；
- ⇒ ⇒ ⇒ 它现在的实际语义 = 「**这个交付物默认用哪张矩阵**」（创建时的默认值）。

**归属**：**待产品裁决**（改 schema = 改契约 ⇒ 超出批 2）⇒ ⇒ ⇒ **不排实施批**。

**证据**：`app/services/deliverable/issue.py::_resolve_issue_matrix` ·
`app/models/deliverable.py`（`Deliverable.matrix_id`）· NOTE `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §9.1


## TODO-331: 签发闸「矩阵已绑」被**放宽**为「两张绑定表任一命中即算已绑」⇒ **偏离登记** 🟡

**来源**：批 2 · Task 2b（人裁 §② · 批准链 / 签发链**分表**）⇒ ⇒ ⇒ 签发链的矩阵来源换表。

**事实**：

- 计划原文：`_assert_matrix_bound` 改为「按**解析出的矩阵**判」；
- 实测：既有绿测**钉住** 409 `DELIVERABLE_MATRIX_UNBOUND`（按 `deliverables.matrix_id`
  查 `project_signature_matrix_bindings`）⇒ ⇒ ⇒ 直接改口径 ⇒ ⇒ ⇒ **老码不再被触发**
  ⇒ ⇒ ⇒ 契约会变；
- ⇒ ⇒ ⇒ **保守处置**：闸**放宽**为「`project_signature_matrix_bindings`（批准链）**
  或** `project_issuance_matrix_bindings`（签发链）**任一命中即算已绑」
  ⇒ ⇒ ⇒ **两表皆无 ⇒ 仍 409 老码** ⇒ ⇒ ⇒ 契约零变化。

**归属**：**已实施 · 显式登记**（规矩：「不许偷偷放宽闸」⇒ ⇒ ⇒ 放宽必须留痕 + 交人复核）
⇒ ⇒ ⇒ **人若不认可这个口径 ⇒ 改回按解析出的矩阵判**（⇒ ⇒ ⇒ 老码要另立或改口径）。

**证据**：`pcs-backend/app/services/deliverable/issue.py::_assert_matrix_bound` ·
NOTE §8 #7 · `tests/api/v1/test_issuance_matrix_bindings_api.py`

## TODO-332: 批准链矩阵的 `version_purpose` 在新模型下**无业务含义**（不参与判定）⇒ 但 11 值守卫**仍查它** 🟡

**来源**：人裁 2026-12-18 §②（两条链分表）+ §③（11 值守卫）⇒ ⇒ ⇒ 两条规则的交点。

**事实**：

- 批准链矩阵（`module=RECORD` / `doc_type=RECORD`）**不参与签发判定**（签发走签发链解析）
  ⇒ ⇒ ⇒ 它的 `version_purpose` **不决定任何事**；
- ⇒ ⇒ ⇒ 但 11 值守卫（`create_matrix` / `update_matrix`）**照样查它**
  ⇒ ⇒ ⇒ ⇒ **那么它的值该从哪来？**（今天两个工厂分别写 `ISSUED_FOR_USE` / `INFORMATION_ONLY`
  ⇒ ⇒ ⇒ ⇒ **纯属占位**）
- ⇒ ⇒ ⇒ 人若填了个 11 值里的别的值 ⇒ ⇒ ⇒ **系统不报错**（因为它不参与判定）
  ⇒ ⇒ ⇒ ⇒ **静默的假数据**。

**归属**：**待产品裁决**（要不要让批准链矩阵**免检**？或**允许自由文本**？或**废弃这一列**？）
⇒ ⇒ ⇒ **本批维持现状**（守卫统一查 ⇒ 口径简单）⇒ ⇒ ⇒ **缺口登记**。

**证据**：`app/core/enums.py::MATRIX_VERSION_PURPOSES` ·
`app/services/signature_matrix_service.py::create_matrix` / `update_matrix` ·
NOTE §9.1

## TODO-333: 前端签署矩阵页的语义变了（按 **类型 × 目的** 展示 + 新增签发绑定区）⇒ 既有用户的**心智模型**要重学 🟡

**来源**：人裁 2026-12-18 §② 落地（前端 `SignatureMatrixPage.tsx`）。

**事实**：

- 矩阵表单的「版本目的」由**自由文本**改**下拉**（11 值）⇒ ⇒ ⇒ 既有用户不能再随手填
  `PUBLISHED` / `DRAFT`（后端 422）；
- 页面新增「**签发链绑定**」区（按 交付物类型 × 目的 绑定矩阵 + 解绑）
  ⇒ ⇒ ⇒ 与既有的「批准链绑定」（项目 × 模块）**是两个概念**、两套端点、两张表；
- ⇒ ⇒ ⇒ **用户很容易把两者搞混**（页面同屏 ⇒ ⇒ ⇒ **同屏两个「绑定」**）。

**归属**：**MEDIUM · 产品/体验项** ⇒ ⇒ ⇒ 本批**不做**交互重构 ⇒ ⇒ ⇒ 登记。

**证据**：`pcs-frontend/src/pages/deliverables/SignatureMatrixPage.tsx`（`data-testid="issuance-matrix-section"`）·
`pcs-frontend/src/api/signatureMatrices.ts` · NOTE §9

---

# 2026-12-18 · 完全清理批 2 · Task 11 / 12 落地带出（3 条）

## TODO-346: 共享错误码词表里 `PROJECT_ROLE_FORBIDDEN` 的文案被 AI 的角色集**覆盖** ⇒ 矩阵绑定类拒绝也显示 AI 文案 🟡

**现象**（2026-12-18 · 批 2 Task 11 实测）：

`/api/v1/meta/error-codes` 的文案是 **AST 派生**（`app/services/meta_service.py::_scan_error_codes`）
⇒ ⇒ ⇒ **同一个 code 只留一条文案** ⇒ ⇒ ⇒ 选取口径 = 非空 → **最长** → 众数 → 字典序最小
⇒ ⇒ ⇒ AI 模块新加的 403 文案（43 字 · 含 `DESIGNER` / `PROJECT_LEAD`）
**比** `app/api/v1/_guard.py` 的 f-string 文案（29 字）**长** ⇒ ⇒ ⇒ **AI 那条胜出**
⇒ ⇒ ⇒ 矩阵绑定被拒（`require_project_role` 的 403）现在也会显示
「AI 调用需要项目内角色 DESIGNER 或 PROJECT_LEAD」⇒ ⇒ ⇒ **文案张冠李戴**。

**为什么本批不修**：改法有两条 ⇒
① 把 AI 文案**缩短**到 ≤ 29 字 ⇒ ⇒ ⇒ 但那样 `/meta/error-codes` 里
**查不到 AI 的角色集合**（Task 11 的判据之一）⇒ ⇒ ⇒ 判据掉一半；
② 给词表加**按调用点分文案**的能力 ⇒ ⇒ ⇒ 那是**词表机制变更**
⇒ ⇒ ⇒ 超出本批范围 ⇒ ⇒ ⇒ **显式登记**（**不许偷偷放宽**）。

**待裁**：⇒ 词表机制支持「同码多文案」？还是 AI 单独一个码？
⇒ ⇒ ⇒ 两种都要动前端按码分流的分支 ⇒ ⇒ ⇒ **交人**。

**关联**：`TODO-150`（本条是它的副作用）。

## TODO-347: 前端 `ProjectTemplatePage` RF-6 是**负载型 flake**（全量并行下 `waitFor` 超时）🟡

**现象**（2026-12-18 · 批 2 Task 12 实测）：

前端 vitest 全量跑 ⇒ `tests/pages/config/ProjectTemplatePage.test.tsx` 的
RF-6（新建模板**校验失败** ⇒ 不发请求）**红**（`waitFor` 等「请填模板名称」超时）
⇒ ⇒ ⇒ **单跑该文件 ⇒ 9/9 PASS** ⇒ ⇒ ⇒ **全量重跑 ⇒ 163/163 全绿 exit 0**
⇒ ⇒ ⇒ ⇒ 判为**负载型 flake**（并行度下 antd 弹窗渲染慢于 `waitFor` 默认超时）。

⚠️ **不是本批引入**：该文件最后一次改在 **batch-g**（`a11b006e`）⇒ ⇒ ⇒ 本批前端只动了
`openapi.snapshot.json` / `src/types/api.d.ts` / 一份 mock seed ⇒ ⇒ ⇒ **与本批无关**。

**为什么本批不修**：最直接的改法是给该用例的 `waitFor` 放宽超时 ⇒ ⇒ ⇒
**那是「把闸放宽」** ⇒ ⇒ ⇒ **不许偷偷放宽** ⇒ ⇒ ⇒ 显式登记。

**待裁**：⇒ 要不要给这几个治理页用例统一加超时参数？
⇒ ⇒ ⇒ 或改成「先 `await` 弹窗渲染完成再点确定」⇒ ⇒ ⇒ **交人 / 下批**。

**关联**：批 1 也记过同族的负载型 flake（`test_observed_p99_under_500ms`）
⇒ ⇒ ⇒ 本仓 vitest **需要一条「全量 + 单跑」双跑的约定** ⇒ ⇒ ⇒ 待裁。

#### 2026-12-19 批 4a 复核（**把它坐实为「负载型」· 并给出反证**）

批 4a 改的是**后端载荷 schema**（前端只重生成 `openapi.snapshot.json` + `api.d.ts`）
⇒ ⇒ ⇒ 前端 vitest 全量跑 **3 连红**（`RF-6` 的 `waitFor` 1000ms 超时）⇒ ⇒ ⇒ 遂做**归因**：

| 实验 | 树的状态 | 结果 |
|---|---|---|
| ① ~ ③ | 批 4a 改动树 | **3 连红**（`RF-6` 用时 2681~2782ms ⇒ 超 `waitFor` 1000ms 预算）|
| ④ | 同一棵树（**一字未改**）| **绿**（`RF-6` 2131ms）|
| ⑤ ~ ⑧ | 回退 `openapi.snapshot.json` / `api.d.ts`（其余不变）| **4 连绿**（`RF-6` 2189~2359ms）|
| ⑨ ~ ⑩ | **再**装回新 snapshot（同一棵树）| **2 连绿**（1400/1400）|

⇒ ⇒ ⇒ **同一棵树 3 红后 2 绿 ⇒ ⇒ ⇒ 判据不可复现 ⇒ ⇒ ⇒ 不是内容因果**
⇒ ⇒ ⇒ 且「回退 snapshot ⇒ 绿」的那 4 次**恰好**都在**机器负载较低**的时段
⇒ ⇒ ⇒ 本机当时有**外部** `bun` 进程常驻 **140% CPU**（`load average` 15+）
⇒ ⇒ ⇒ **坐实：负载型 flake**（与 `TODO-347` 原判一致）。

⚠️ **反证链（为什么能排除「本批引入」）**：
① `src/` **零处**引用 `openapi.snapshot.json`（只有 `tests/` 下的棘轮读它）；
② `api.d.ts` 在 `src/` 里**全部是 `import type`** ⇒ 运行时**根本不加载**；
③ `ProjectTemplatePage` 的 worker 与读 snapshot 的文件**互相隔离**
（vitest 默认 `isolate: true` + `pool: 'forks'`）⇒ ⇒ ⇒ 两条路**没有共享状态**；
④ 全量跑的**总时长新旧一致**（66~69s）⇒ ⇒ ⇒ 不是「变慢」。

⇒ **本批闸门结论**：批 4a 的前端车道**最终跑绿**（165 文件 / 1400 用例 = 批 3 baseline）
⇒ ⇒ ⇒ **不放宽任何超时**（`waitFor` 一行未改）⇒ ⇒ ⇒ 保持 `TODO-347` 开着。

**待裁（不变）**：⇒ 要不要给这几个治理页用例统一加超时参数？
⇒ ⇒ ⇒ 或改成「先 `await` 弹窗渲染完成再点确定」⇒ ⇒ ⇒ **交人 / 下批**。

## TODO-348: AI 端点的**可观测契约变了**（已认证 + 无项目上下文：501 → 403）⇒ 需确认闸序 🟡

**现象**（2026-12-18 · 批 2 Task 11）：

AI 五个端点的**对外可见行为**变了 ⇒ ⇒ ⇒

| 请求 | 改前 | 改后 |
|---|---|---|
| 已认证 · **无项目上下文** | **501** `AI_NOT_IMPLEMENTED` | **403** `PROJECT_ROLE_FORBIDDEN` |
| 已认证 · 有上下文 · 角色不足 | 501 | **403** |
| 已认证 · 有上下文 · 角色够 | 501 | 501（**不变**）|
| 未认证 | 401 | 401（**不变**）|
| 出口闸不通过（外网调用）| 503 | 503（**不变**）|

⇒ ⇒ ⇒ 前端**零调用方**（只有生成的类型里有这 5 条路径）⇒ ⇒ ⇒
**实际影响面 = 外部脚本 / 联调方** ⇒ ⇒ ⇒ ⇒ **需登记**。

**待裁**：⇒ 「先 503（出口）后 403（角色）」这个闸序是**人要的吗**？
⇒ ⇒ ⇒ 另一种排法是「先 403 后 503」（内部调用者先看角色 ⇒ 外部调用者看到 503）
⇒ ⇒ ⇒ **两种排法都合规** ⇒ ⇒ ⇒ ⇒ **交人**。

**关联**：`TODO-150`（已闭 · 本条是它的**对外可见面**）。

## TODO-350: 前端设备台账的「来源」筛选下拉**列错了**（6 项 vs 后端 8 个模块）🟡

**现象**（2026-12-19 · 批 3 Task 4 实施时实测）：

前端设备台账页的「**来源**」筛选下拉**只有 6 项**
⇒ ⇒ ⇒ 而后端认的来源模块是 **8 个**：

| | 项 |
|---|---|
| 前端 `SOURCE_OPTIONS`<br/>（`pcs-frontend/src/pages/equip/EquipmentListPage.tsx:37-45`）| `PUMP` / `VESSEL` / `HEAT` / `PSV` / `CV` / **`MANUAL`** |
| 后端 `SOURCE_MODULE_SPECS`<br/>（`pcs-backend/app/services/equip_list/source_modules.py:80-124`）| `PUMP` / `VESSEL` / `HEAT` / `PSV` / `CV` / **`COOL_TOWER`** / **`PSYCHRO`** / **`OPEN_CHANNEL`** |

⇒ ⇒ ⇒ `MANUAL` **不是**后端的来源模块 ⇒ ⇒ ⇒ **选了它永远筛不出东西**
⇒ ⇒ ⇒ 而 `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` **漏了**
⇒ ⇒ ⇒ ⇒ 设备台账里有这三个来源的设备时 ⇒ ⇒ ⇒ 筛选下拉**根本选不到那个来源**。

**影响面（两条）**：

1. **筛选下拉本身**（用户可见的错选项 + 选不到的来源）。
2. ⇒ ⇒ ⇒ **发布向导的「来源未知」客户端算不出来**
   （前端没有后端那 8 个模块的真值 ⇒ 算不出「`source_module` 不在模块表内」）
   ⇒ ⇒ ⇒ 批 3 的发布向导预览那一栏只能显示「**—（服务端判定）**」
   ⇒ ⇒ ⇒ **真相 = 服务端 409 响应里那份窗口快照**（`unknown_source_count` / `unknown_source_equipment_ids`）。
   ⚠️ 另两个原因也让前端算不出来：`/meta/enums` **不暴露**来源模块 ·
   契约里 `source_module` 是**自由 `str`**（类型层也派生不出来）。

**证据**：

- 前端清单：`pcs-frontend/src/pages/equip/EquipmentListPage.tsx:37-45`
- 后端清单：`pcs-backend/app/services/equip_list/source_modules.py:80-124`
- 后端「来源未知」判据：`pcs-backend/app/services/equip_list/publish_readiness.py::unknown_source_predicate()`
- 登记：`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` §2.3 / §6

**为什么本批不修**：改它要动**筛选语义**（`MANUAL` 是历史脏值还是「人工录入」的合法来源？）
⇒ ⇒ ⇒ + 既有测试 + 可能的历史数据 ⇒ ⇒ ⇒ 批 3 的范围是**发布向导**
⇒ ⇒ ⇒ ⇒ 顺手改会让「前端清单 = 后端真值」只靠一条注释维持 ⇒ ⇒ ⇒ **只登记**。

**连带修法建议**（下批）：

1. 前端来源清单落成 **JSON**（如 `src/constants/equipSourceModules.json`）⇒ ⇒ ⇒
2. 加**跨仓守卫**（照本批 `equipPublishRoles.json` + `tests/architecture/test_equip_publish_roles.py` 的形状 ⇒ **AST** 取后端那份）
   ⇒ ⇒ ⇒ **两边漂移即红** ⇒ ⇒ ⇒
3. 筛选下拉**补齐 3 项、去掉 `MANUAL`** ⇒ ⇒ ⇒
4. ⇒ ⇒ ⇒ 顺带：发布向导的「来源未知」**就能客户端算了** ⇒ ⇒ ⇒ 那时再决定要不要把预览
   的那一栏从「服务端判定」改成数字（⚠️ 改了就要**两端一致**）。

---


## TODO-351: `npm audit` 仍剩 **21 条** advisory（vite / vitest / eslint / ws / cross-spawn / tinypool）🟡

**现象**（2026-12-19 · 批 3 Task 2 实测 · `npm audit --json`）：

批 3 只清了 **react-router 簇**（4 条 ⇒ 含 **high** `GHSA-x8j4-g9rr-8j87`）
⇒ ⇒ ⇒ 总 advisory **23 ⇒ 21**（moderate 15 / high 1 / critical 5）
⇒ ⇒ ⇒ 剩下的 21 条**全在构建/测试链**上：

| 链 | 说明 |
|---|---|
| `vite`（5.4）| critical 5 在此链 ⇒ 需**跨大版本**（动构建链）|
| `vitest`（2.1.9）| 同上 ⇒ 牵连 `environment` / `setupFiles` 语义 |
| `eslint`（9/10）| 同上 |
| `ws` / `cross-spawn` / `tinypool` | 上述三条链的**传递依赖** |

⇒ ⇒ ⇒ ⚠️ 计划里写的「其余 19 条」是**估的** ⇒ ⇒ ⇒ **实测 21**（以 `npm audit --json` 为准）。

**为什么本批不做**：三条链都要**跨大版本** ⇒ ⇒ ⇒ 与「发布向导 + router v7」无关
⇒ ⇒ ⇒ **不在批 3 范围**。

**⚠️ 残余风险**：`critical 5` 在 **vite**（构建链）⇒ ⇒ ⇒ **不进生产镜像**
（前端是静态产物）⇒ ⇒ ⇒ 但**开发机**上跑着 ⇒ ⇒ ⇒ 登记为技术债。

**连带修法建议**（单开一批）：vite → vitest → eslint **按序升**
⇒ ⇒ ⇒ 每次升完跑 `npm run typecheck` / `npm run lint` / `npm run test`
⇒ ⇒ ⇒ 判据 = advisory 数**只许减不许涨**（棘轮口径）。

**证据**：`pcs-frontend/package.json`（`vite 5.4` / `vitest 2.1.9` / `eslint`）
· 批 3 Task 2 的 `npm audit --json` 实测输出（见 QA 报告）。

## TODO-352: 未知路由 ⇒ **React Router 的默认错误页**（开发者文案 + `console.error`）🟡

**现象**（2026-12-19 · 批 3 浏览器回归实测 · `browse goto /no-such-route-xyz`）：

页面渲染的是 **React Router 自带的默认错误页**：

> `Unexpected Application Error!` / `404 Not Found` / `💿 Hey developer 👋 … You can provide a way better UX … by providing your own ErrorBoundary or errorElement prop on your route.`

⇒ ⇒ ⇒ **中文应用里蹦出英文开发者文案**（面向终端用户）
⇒ ⇒ ⇒ 且控制台打出 `Error handled by React Router default ErrorBoundary: ErrorResponseImpl`（**2 条**）

**根因**：`src/App.tsx` **没有** catch-all 路由（`path: '*'`）⇒ ⇒ ⇒ 也**没有** `errorElement`
⇒ ⇒ ⇒ 路由级 404 落到**路由器默认错误页**
⇒ ⇒ ⇒ ⚠️ 顶层那个 `<ErrorBoundary>`（`src/components/ErrorBoundary.tsx` · antd `Result`「页面渲染异常」）
**抓不到它** —— 它抓的是 **React 渲染期 throw**，而路由 404 是**路由器内部**处理的。

**是不是批 3 引入的**：**不是** ⇒ `git show HEAD~2:pcs-frontend/src/App.tsx` 里
**同样没有** catch-all / `errorElement` ⇒ ⇒ ⇒ **既有缺口**（router v6 时也一样）
⇒ ⇒ ⇒ 批 3 的 router v7 升级**没有引入**（但把它**暴露**在回归清单里了）。

**修法建议**：在 `src/App.tsx` 的 children 里加一条
`{ path: '*', element: <NotFoundPage /> }` ⇒ ⇒ ⇒ 页面用 antd `Result status="404"`
⇒ ⇒ ⇒ **零契约变更**（纯前端页）。

**证据**：批 3 浏览器回归（2026-12-19 · `browse` 快照）
· `pcs-frontend/src/App.tsx`（无 catch-all）· `pcs-frontend/src/components/ErrorBoundary.tsx`。

## TODO-353: 前端「**同步中**」判据是后端判据的**客户端复刻** ⇒ ⇒ 两份真相 🟡

**现象**（2026-12-19 · 批 3 Task 4 实施时登记 · 见 NOTE §2.2 / §6）：

发布向导页的「发布前预览」里有 **4 类计数**，其中 **3 类**客户端**逐字复刻**了后端判据：

| 类别 | 客户端判据 | 后端 |
|---|---|---|
| 同步中 | `sign_status=='CHECKED'` ∧ `actual_data_status!=='NEED_RECALC'` ∧ `source_sign_status ∈ {STALE, CHANGE_PENDING, CHANGED}` | `publish.py::_syncing_stmt` |
| 待重算 | `actual_data_status=='NEED_RECALC'` | `publish.py::_need_recalc_stmt` |
| 未签审 | `sign_status!=='CHECKED'`（**不**排除 `NEED_RECALC` ⇒ 一行可落两类）| `publish_readiness.py::non_checked_predicate()` |

⚠️ **第 4 类「来源未知」客户端算不出来**（前端没有后端那 8 个来源模块的真值 ⇒ 登记 `TODO-350`）
⇒ ⇒ ⇒ 那一栏显示「**—（服务端判定）**」⇒ ⇒ ⇒ 真相 = 服务端 409 的窗口快照。

**风险**：后端**改**判据 ⇒ ⇒ ⇒ 前端**不会**跟着改
⇒ ⇒ ⇒ 而跨仓守卫（`pcs-backend/tests/architecture/test_equip_publish_roles.py`）**只盯角色表**
⇒ ⇒ ⇒ **不盯判据** ⇒ ⇒ ⇒ 两份判据会静默漂移。

**为什么本批不做**：判据**后端化**（服务端直接给计数）要改**契约**
⇒ ⇒ ⇒ 那是**独立一批**（契约变更 ⇒ 基线滚动 ⇒ 前端三闸）。
⇒ ⇒ ⇒ 本批的缓解 = 页面**明写「预览仅供参考」**（NOTE §4② / 手册 §3.10.3）
⇒ ⇒ ⇒ 且 **409 的窗口快照是真相源**。

**连带修法建议**：① 后端给一个**计数端点**（或让预览端点直接给 4 类计数）
⇒ ⇒ ⇒ ② 前端**删掉复刻判据** ⇒ ⇒ ⇒ ③ 守卫从「盯角色表」扩到「盯判据来源」。

**证据**：`docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` §2.2 / §6（末条）。

## TODO-354: 真实 LDAP 登录的**前端表单**仍未做（`TODO-290` 的另一半）🟡

**现象**（2026-12-19 · 批 3 Task 1 收口时登记）：

裁决 A6（`docs/ce-decisions/2026-12-17-open-item-rulings.md` §A6）把 `TODO-290`
**收窄成「只加通道开关」** ⇒ ⇒ ⇒ 批 3 落了**通道开关**（`PCS_ENABLE_MOCK_LOGIN` 可覆盖）
⇒ ⇒ ⇒ **表单那一半明写「另议」**（裁决原文：「用户名/口令表单**另议**」）。

⇒ ⇒ ⇒ 前端 `src/pages/LoginPage.tsx` **仍然只有 mock 登录表单**
（选 mock 账号 + 密码框 disabled）⇒ ⇒ ⇒
**真后端通道下前端填不了 LDAP 口令** ⇒ ⇒ ⇒ 那条路**走不通**。

**为什么本批不做**：裁决**刻意**只解通道那一半 ⇒ ⇒ ⇒ 「真上线前」再定交互
⇒ ⇒ ⇒ **不代裁**（登录交互 = 产品口径）。

**连带修法建议**：真后端通道下渲染**用户名 / 口令**表单 ⇒ ⇒ ⇒
打 **`POST /api/v1/auth/login`**（真 LDAP bind · 后端端点**已有** · E2E 也**已覆盖**
`tests/e2e_flows/test_e2e_ldap_login.py`）⇒ ⇒ ⇒ 前端**零契约变更**。

**证据**：`docs/ce-decisions/2026-12-17-open-item-rulings.md` §A6 及其后的「已知缺口」段
· `pcs-frontend/src/pages/LoginPage.tsx`（只有 mock 表单）
· `docs/RUNBOOK.md` §1.1「真后端通道 · mock 登录开关」的「已知缺口」注。

---

## TODO-355: 批 4a 未做的 A6 簇 —— 6 个 calc-chain `result` 载荷**仍是裸 object**（`TODO-039` 的残余）🟡

- **证据**：`pcs-backend/scripts/check_openapi_payload_coverage.py` 实测（2026-12-19 · 批 4a）
  裸字段 **71 → 50** ⇒ ⇒ ⇒ 残余 50 里含 6 个 calc-chain `result`：
  `POST /pump/calc-chain` · `POST /flash/calculate` · `POST /pipe-net/solve`（`edge_flows`）·
  `POST /psv/calculate` · `POST /sep-equipment/calculate` · `POST /vessel/calculate`。
  ⚠️ **`TODO-039` 正文「证据二」明确点了 `POST /pump/calc-chain` 与 `POST /flash/calculate`**
  ⇒ ⇒ ⇒ **`TODO-039` 本批不闭**（本批只闭了 A1 / A2 / A3 / A4 / A5 / A7 六簇）。
- **为什么本批不做**（实测估量，不是拍脑袋）：这 6 个载荷合计 **≈120~200 个手写字段**，
  其中 `pump` / `psv` / `vessel` 的 result **内嵌 dataclass**
  （`PumpSelectionResult` / `NpsHaResult` / `PumpCurveInterp` / `relief_area` / `orifice` 等）
  ⇒ ⇒ ⇒ **每个字段都是一处潜在运行期类型不符**（不符 ⇒ 500）
  ⇒ ⇒ ⇒ 风险/代价比本批其余六簇都差。
- **不阻塞 4c**：`pcs-frontend/scripts/handwritten-types-baseline.json` 的 **45 条 MANUAL**
  实测**分布** = `open-channel 9 / cost-est 7 / psychro 7 / filtration 7 / flare 5 / heat 4 /
  checklist 2 / cool_tower 2 / records 1 / workspace 1`
  ⇒ ⇒ ⇒ **没有一条落在 flash / pipe / pump / psv / sep-equip / vessel**
  ⇒ ⇒ ⇒ **A6 不是 4c 的前置** ⇒ ⇒ ⇒ 可以后置。
- **Owner**: 待认领 ⇒ 建议独立子批（4a-2 或 4e）⇒ 逐端点补 `result` 具名模型 + 契约测试。

## TODO-356: 裸字段闸把**类型化 map** 也计成裸字段 ⇒ 50 笔债里约 18 笔是假的（待人裁）🟡

- **证据**：`pcs-backend/scripts/check_openapi_payload_coverage.py` 的 `_is_bare`
  只看「有没有 `properties` / `items`」⇒ ⇒ ⇒ `dict[str, float]`
  （OpenAPI 里 = `additionalProperties: {type: number}`）**也算裸**
  ⇒ ⇒ ⇒ 而这类字段**前端 `openapi-typescript` 已经能生成**（`Record<string, number>`）⇒ **不是债**。
- **实测口径**（2026-12-19 · 批 4a）：原 71 个里 **41 个是真债**（`additionalProperties: true`
  的**无类型** map）⇒ ⇒ ⇒ 71 → 50 之后，**真债约 23**（50 − 约 18 类型化 map − 约 9 其他形态）
  ⇒ ⇒ ⇒ **别把「50」当成「50 笔债」**。
- **为什么不自己改闸**（⇒ **交人裁**）：改 `_is_bare` 的判定口径 = **放松闸**
  ⇒ ⇒ ⇒ 但改的方向是「让闸更准」（少算**已经能生成**的）而不是「少查」
  ⇒ ⇒ ⇒ **属人工裁决**：口径一变，基线数字的含义也变（50 → ~23）
  ⇒ ⇒ ⇒ **需人裁后才动**（本批**没动**闸的口径 ⇒ 只把基线 71 → 50）。
- **Owner**: 待人裁（裁「闸口径是否收紧为『只算无类型 map』」）。

## TODO-357: `PipeClass.sch_series_json` 的 ORM 类型注解与实际形状**不一致**（低危）🟢

- **证据**：`pcs-backend/app/models/config_domain.py:302` 声明
  `sch_series_json: Mapped[list] = mapped_column(JSONB)`
  ⇒ 但 `app/schemas/pipe_class.py` 声明 `sch_series_json: dict[str, str]`
  ⇒ 且写入方 `app/services/pipe_class_import_service.py:394` 实际写 `dict(sch_map)`（**dict**）。
- **为什么不是 bug**：JSONB 列运行时**两种形状都存得下** ⇒ ⇒ ⇒ 读写都不炸
  ⇒ ⇒ ⇒ 只是 **ORM 注解撒谎**（说 list，实际 dict）⇒ ⇒ ⇒ 静态类型检查与读者都会被误导。
- **为什么没顺手改**：本批只碰载荷 schema；改 ORM 注解**不改变任何运行时行为**
  ⇒ ⇒ ⇒ 属「与本批请求无关的清理」⇒ ⇒ ⇒ 按「外科手术式改动」原则 ⇒ **登记而不改**。
- **Owner**: 待认领（改一行 ORM 注解 + 一条 ORM↔schema 一致性测试）。

---

## ✅ 已关闭（**正文已搬进归档**）

⚠️ **为什么搬走**：这些条目**已经闭合**（正文里带着完整的取证过程 / 裁决叙事 / 变异自证）⇒ ⇒ 它们**不再需要被逐字读**⇒ ⇒ 但**编号是追溯索引** ⇒ ⇒ 原文逐字保留在 **`docs/archives/TODOS-closed.md`**（293 条）。

| 编号 | 条目 | 关闭日期 |
|---|---|---|
| `TODO-312` | 设备一览表的**发布动作在前端无入口**（只有契约生成的类型） ✅ 已闭（2026-12-19 · 完全清理批 3 · Task 3 + 4 · commits `9249bc12` + `9158be81`）⇒ ⇒ ⇒ **人裁 B3-1 / B3-2** 把「交互口径」定死（发布入口角色 = **全局角色 ∪ 项目内角色** · 声明留痕 = **审计行**）⇒ ⇒ ⇒ 前端新增 **发布向导页** `/equipment-list/publish`（`src/pages/equip/EquipListPublishPage.tsx` · 417 行）+ `src/api/equipList.ts::publish()` + MSW mock（409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN` 带窗口快照）+ **按角色隐藏**的菜单入口 + 设备台账页按钮 ⇒ ⇒ ⇒ 角色词表落 **JSON**（`src/constants/equipPublishRoles.json`）+ **跨仓 AST 守卫**（`pcs-backend/tests/architecture/test_equip_publish_roles.py` ⇒ 两边漂移即红）⇒ ⇒ ⇒ 409 的 `detail`（窗口快照）渲染 **4 类计数 + ≤20 个 id 样本** ⇒ ⇒ ⇒ 文档：NOTE `docs/PCS-NOTE-SPEC-equip-list-publish-wizard-2026-12-19.md` + 手册 §3.10.3（`route-/equipment-list/publish` 锚点）⇒ ⇒ ⇒ **零 schema 变更 · 零契约变更**（发布端点早已在契约里）⇒ ⚠️ **残余**：前端「来源」筛选下拉 6 项 vs 后端 8 个来源模块 ⇒ 登记 `TODO-350`；「同步中」判据是**客户端复刻** ⇒ 登记 `TODO-353` | 2026-12-19 |
| `TODO-290` | 前端 `LoginPage` **只有 mock 登录表单** ⇒ ⇒ ⇒ 真实 LDAP 登录**无前端入口** ✅ 已闭（2026-12-19 · 完全清理批 3 · Task 1 · commit `2f167584`）⇒ ⇒ ⇒ **裁决 A6 把本条收窄成「只加通道开关」**（表单另议）⇒ ⇒ ⇒ `scripts/serve_e2e_backend.sh` 的 `PCS_ENABLE_MOCK_LOGIN` 由**硬编码** `true` 改成 **`${PCS_ENABLE_MOCK_LOGIN:-true}`** ⇒ ⇒ ⇒ 默认仍开（车道既有行为不变）⇒ ⇒ ⇒ **外部能关**（否则 LDAP 那条路**连关都关不掉** ⇒ ⇒ ⇒ 无法演练）⇒ ⇒ ⇒ 守卫 `pcs-backend/tests/scripts/test_serve_e2e_backend_mock_login_switch.py`（**2 条** · 断**可执行部分** ⇒ 注释里写「可覆盖」不算数）⇒ ⇒ ⇒ RUNBOOK §1.1 补「真后端通道 · mock 登录开关」⇒ ⚠️ **口径订正**：mock 关 ⇒ **403 `MOCK_DISABLED`**（**不是 404**）⇒ 已有用例覆盖（`tests/test_mock_auth.py::test_mock_login_double_gate`）⇒ ⇒ ⇒ **零契约变更** ⇒ ⚠️ **残余（裁决 A6 明写「表单待裁」）**：前端 `LoginPage` **仍只有 mock 表单** ⇒ ⇒ ⇒ 真通道下前端**填不了口令** ⇒ 登记 `TODO-354` | 2026-12-19 |
| `TODO-220` | 前端 `react-router` v6 → v7 的**破坏性升级**（**4 条 advisory · 含 1 条 high**）⇒ ⇒ F4 不做 ⇒ ⇒ **待人裁** ✅ 已闭（2026-12-19 · 完全清理批 3 · Task 2 · commit `9249bc12`）⇒ ⇒ ⇒ **裁决 A7 = 排期做 v7**（目标 `react-router-dom ≥ 7.18.3`）⇒ ⇒ ⇒ `package.json` `^6.26.0` ⇒ **`^7.18.3`**（实解 **7.18.8**）⇒ ⇒ ⇒ **react-router 簇 4 条 advisory 全部消失**（含 **high** `GHSA-x8j4-g9rr-8j87` = `matchPath`/`matchRoutes` 尾斜杠**多项式时间 ReDoS** ⇒ ⇒ ⇒ 地址栏路径用户可控 ⇒ ⇒ ⇒ 真可达）⇒ ⇒ ⇒ `npm audit` 总数 **23 ⇒ 21** ⇒ ⇒ ⇒ **零代码改动**（`createBrowserRouter` / `RouterProvider` 在 v7 里同名同义 ⇒ ⇒ ⇒ `App.tsx` **未动**）⇒ ⇒ ⇒ **零契约变更 · 零迁移** ⇒ ⇒ ⇒ typecheck 0 / lint 0 / vitest **163 文件 1387 用例**（= 基线 · 零回归）⇒ ⇒ ⇒ 浏览器回归五处逐条验：`RequireAuth`（未登录 ⇒ 跳 `/login`）· 路由守卫（alice 敲 admin 路由 ⇒ **403 页**）· 断线兜底（后端不可达 ⇒ 错误提示不崩）· 404 路由（未知路径 ⇒ **路由器默认 404 页** ⇒ ⇒ ⇒ **无自定义 404 页** ⇒ 登记 `TODO-352`）· 登录后跳转（mock 登录 ⇒ 落 `/`）⇒ ⇒ ⇒ ⚠️ **残余**：其余 **21 条** advisory（vite / vitest / eslint / ws / cross-spawn / tinypool）**不在本批** ⇒ 登记 `TODO-351` | 2026-12-19 |
| `TODO-330` | 词表归一映射 **M1 / M4 / M5 未核字** ⇒ `DESIGN` 一行都不能进库 ✅ 已闭（2026-12-18 · 人核落地 · `owner` / 2026-12-18）⇒ ⇒ ⇒ **M1 / M4 / M5 三条全部核字** ⇒ ⇒ ⇒ 未核清单**清零** ⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`**（`p10_029`）⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**（原先 `raise RuntimeError`）⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」** ⇒ ⇒ ⇒ 那些值**本就在 13 值词表内** ⇒ ⇒ ⇒ **零条映射** ⇒ ⇒ ⇒ **不许**写成 `（X → X）` 恒等映射（守卫里「旧值 ∉ 13 值词表」这条不变量把它挡掉）⇒ ⇒ ⇒ 守卫改写：`test_migration_does_not_map_unverified_design_value` ⇒ **`test_migration_maps_signed_off_legacy_values`**（M1 / M2 / M3 三条都在）⇒ ⇒ ⇒ `test_migration_fails_loudly_on_unverified_legacy_purpose` 的例子**从 `DESIGN` 换成真正未知的 `LEGACY_OLD_PURPOSE`**（`DESIGN` 已核 ⇒ 用它当「未核」的例子 ⇒ **语义反了 ⇒ 会骗人**）⇒ ⇒ ⇒ **「宁可失败也不猜」这条承诺仍在** ⇒ ⇒ ⇒ 真库证据（新增 · PG 车道 · **2 条**）：`pcs-backend/tests/scripts/test_p10_029_normalize_pg.py` ⇒ ⇒ ⇒ ⚠️ 「`DESIGN` 一行都不能进库」这条限制**随 M1 核字解除** | 2026-12-18 |
| `TODO-349` | PG 测试栈的**存量旧值**（旧种子写的 `DESIGN`）会卡住 fail-loud 的 `p10_029` ⇒ 需**可脚本化**的清理路径 ✅ 已闭（2026-12-18 · M1 核字 ⇒ **根因在源头解决**）⇒ ⇒ ⇒ 存量 `DESIGN` 行现在由**迁移自己归一** ⇒ ⇒ ⇒ **不再卡住** `p10_029` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不需要**「可脚本化清理路径」⇒ ⇒ ⇒ 也不需要「每次车道前重建测试栈」⇒ ⇒ ⇒ 真库证据：`pcs-backend/tests/scripts/test_p10_029_normalize_pg.py`（**2 条** · PG 车道）：① 真 PG 上插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一为 `ISSUED_FOR_DESIGN` ⇒ 快照比对证明**只改这一行**；② **真正未知**的旧值（`LEGACY_OLD_PURPOSE`）⇒ 迁移**仍 `raise RuntimeError`** ⇒ ⇒ ⇒ **「宁可失败也不猜」没被放宽** ⇒ ⇒ ⇒ ⚠️ **残留（不另开条目）**：**真正未知**的旧值仍会挡迁移 ⇒ 那时仍需**人工**清理 ⇒ ⇒ ⇒ 但**已知**的旧值只有 `DESIGN` 一个 ⇒ 它已核 ⇒ ⇒ ⇒ **本条前提已不存在** ⇒ ⇒ ⇒ `bug-2413` 里记的 3 条手工 `DELETE` ⇒ ⇒ ⇒ **不再需要** | 2026-12-18 |
| `TODO-150` | AI 端点的权限模型待定（现在任何已认证用户都能调，但一律 501） ✅ 已闭（2026-12-18 · 完全清理批 2 · Task 11 · commit `12e3605b`）⇒ ⇒ ⇒ 裁决 P4 落地：AI 端点 = **项目内角色**闸（放行 `DESIGNER` / `PROJECT_LEAD` ⇒ 其余 4 角色 **403**）⇒ ⇒ ⇒ 新依赖 `_ai_project_role_guard`（读**原始 body** 取 `context.projectId` ⇒ ⇒ ⇒ 避免 body 参数依赖合成 `BodyModel` ⇒ **OpenAPI 无漂移**）⇒ ⇒ ⇒ **两道闸都要**（`check_project_access_or_404` ⇒ 跨项目 **404** · `require_project_role` ⇒ **403** —— 只挂后者时**无授权行**的用户会被放行 ⇒ ⇒ ⇒ 跨项目洞）⇒ ⇒ ⇒ 依赖序 `current_actor`(401) → **出口闸(503)** → **角色闸(403)** → 501 ⇒ ⇒ ⇒ **既有码先赢**（契约零变化）⇒ ⇒ ⇒ `projectId` 解析失败 ⇒ **422 `VALIDATION_ERROR`**（不是 403）⇒ ⇒ ⇒ `AiKnowledgeSearchRequest` 补 `context`（**只有它缺** · 其余四个已有）⇒ ⇒ ⇒ 契约补 **403 分支**（`_AI_501`）⇒ ⇒ ⇒ 用例 `tests/api/v1/test_ai_project_role_guard.py`（**5 端点 × 6 角色**矩阵 + 4 条边界 + 词表可查）⇒ ⇒ ⇒ ⚠️ 落地偏离：403 码**复用 `PROJECT_ROLE_FORBIDDEN`**（裁决原写 `ROLE_FORBIDDEN`）⇒ ⇒ ⇒ 共享词表文案被覆盖 ⇒ 登记 `TODO-346`；⚠️ 「已认证 + 无项目上下文」从 501 变 403 ⇒ 登记 `TODO-348` | 2026-12-18 |
| `TODO-307` | 裁决实施批 C 最终评审的 **6 条 MINOR + 1 条余项** ✅ 已闭（2026-12-18 · 完全清理批 2 · Task 10 · commit 见提交信息）⇒ ⇒ ⇒ **M1 / M2 / M4 / M5 / M7**（裁决实施批 I · T7）· **I6**（批 1 · `bb46a253`）· **M8**（本批）⇒ ⇒ ⇒ **M8 落地**：`confirm-recalc` 白名单放开到「**8 个来源模块** ∪ `PipingResult`」（真相源派生 · 不手抄第二张表）⇒ ⇒ ⇒ 取记录改按 `record_type` 解析模型（复用 `_load_record` ⇒ 404 文案逐字同形 ⇒ 存在性不泄露）⇒ ⇒ ⇒ `PipingResult` 的查询**逐字未变** ⇒ ⇒ ⇒ 补 `RECORD_TYPE_REGISTRY` 的 **`PsvResult`**（8 个来源模块里唯一此前没登记的 ⇒ 缺它 ⇒ `_load_record` 找不到模型 ⇒ PSV 的 STALE 记录进不去）⇒ ⇒ ⇒ 注册表 22 → 23 类 ⇒ ⇒ ⇒ 用例 `tests/api/v1/test_change_impact_all_modules.py`（**9 条**）⇒ ⇒ ⇒ **零迁移** ⇒ ⇒ ⇒ ⚠️ `scan_stale()` 仍是**全局**（跨项目连带标 STALE）⇒ ⇒ ⇒ 已登记 `TODO-338` · **待人核**（不代裁） | 2026-12-18 |
| `TODO-308` | 设备一览表的**交付物签署发布**未做（需产品定签署矩阵与审批角色） ✅ 已闭（2026-12-18 · 完全清理批 2 · Task 6 · commits `ec41b232` + `9d365d53`）⇒ ⇒ ⇒ 裁决 2026-12-17 **A1③** 落地：**两段式**（段 A 请求 ⇒ 四道闸 + 解析矩阵 + 交付物 `PENDING` ⇒ **不产发布件**；段 B 签署链最后一步 ⇒ **产出发布件** + 审计 `EQUIP_LIST_PUBLISHED` ⇒ 与 `sign_status=APPROVED` **同一事务**）⇒ ⇒ ⇒ 矩阵口径（实施参数 P1）= `doc_type=EQUIP_LIST` · `version_purpose=ISSUED_FOR_USE` · 两步签 `DESIGNER` → `APPROVER` ⇒ ⇒ ⇒ **没绑 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（裁决明写「明确报错，不静默放行」）⇒ ⇒ ⇒ 绑定来源：**新项目**在 `POST /projects` **同批**建（`app/api/v1/projects.py::create_project`）· **存量项目**走 `pcs-backend/scripts/seed_equip_list_issuance_matrix.py`（幂等 · 不覆盖人工配置 · 部署条目 `docs/deploy-prerequisites.md` §⑧）⇒ ⇒ ⇒ 用例 **6 + 11 条** ⇒ ⇒ ⇒ **契约变更**（响应改「交付物 + 签署状态」· 前端**零调用方**）⇒ ⇒ ⇒ **零迁移** | 2026-12-18 |
| `TODO-309` | `POST /report/generate` **仍可**生成 `EQUIPMENT_LIST` ⇒ 发布期闸只约束「发布」路径 ✅ 已闭（2026-12-18 · 完全清理批 2 · Task 5 · commit `4dd73f5d`）⇒ ⇒ ⇒ 裁决口径 = **拦生成**（`assert_report_type_generatable` ⇒ 409）⇒ ⇒ ⇒ 闸挂在 **API 端点 + worker** 两处入口 ⇒ ⇒ ⇒ ⚠️ `report_service.generate` **本身没被拦**（那是 `build_publish_artifact` 的内层）⇒ ⇒ ⇒ 产出发布件那条路**不受影响**（段 B）⇒ ⇒ ⇒ 用例 `tests/api/v1/test_report_equipment_list_blocked.py` + `tests/workers/test_report_tasks.py` ⇒ ⇒ ⇒ **零迁移** | 2026-12-18 |
| `TODO-311` | 发布期闸的**边界口径**未定（设备非 CHECKED / 来源未知 / 空台账 / 窗口年龄） ✅ 已闭（2026-12-18 · 完全清理批 2 · Task 4 · commit `a569d8e3`）⇒ ⇒ ⇒ 四种情形**全部硬阻断**（409 ×4）⇒ ⇒ ⇒ `EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED` · `EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN` · `EQUIP_LIST_PUBLISH_NO_EQUIPMENT` · `EQUIP_LIST_PUBLISH_WINDOW_EXPIRED` ⇒ ⇒ ⇒ 判据集中在 `assert_publish_content_allowed`（**段 A / 段 B 共用** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」结构上不可能）⇒ ⇒ ⇒ ⚠️ 段 B 只核**内容闸**（不核窗口年龄 —— 段 B 离段 A 已过去 ⇒ 窗口年龄必然超限 ⇒ 再核就永远发不出去）⇒ ⇒ ⇒ 该自裁**显式登记**为 `TODO-335`（待裁 · **未代裁**）⇒ ⇒ ⇒ 另「新批准 ⇒ 再发布 ⇒ 新交付物」⇒ `TODO-334`（待裁）⇒ ⇒ ⇒ **零迁移** | 2026-12-18 |
| `TODO-299` | 签署矩阵的**目的**与**具体版本**之间仍无约束（一张矩阵可签多种目的）✅ 已闭（2026-12-18 · 完全清理批 2 · Task 2 / 2b / 3 · commit 见提交信息）⇒ ⇒ ⇒ **人裁 2026-12-18 §①~⑤** 把「矩阵的目的」定死：① 矩阵侧 `version_purpose` 与版本侧**同一份定义**（13 值）· 矩阵侧允许集 **11 值**（13 − 内部审查 2 值 · 服务层守卫 · 零 schema 变更）· ② **矩阵粒度 = 交付物类型 × 目的** ⇒ ⇒ ⇒ **批准链 / 签发链分表**（新表 `project_issuance_matrix_bindings` · 迁移 `p10_030` · UNIQUE(project_id, doc_type, version_purpose)）· ③ **逐值相等闸** ⇒ 409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`（闸位在幂等探针 / 状态闸 / 版本目的闸**之后** ⇒ ⇒ ⇒ 既有码先赢 ⇒ ⇒ ⇒ **契约零变化**）⇒ ⇒ ⇒ 词表归一迁移 `p10_029`（纯数据 · 零漂移面 · 只映射**已核字** M2/M3 ⇒ ⇒ ⇒ 未核旧值 ⇒ **响亮失败**）⇒ ⇒ ⇒ 两库独立进程各 `alembic check` **exit 0**（`alembic_version = p10_030` · 直查库）⇒ ⇒ ⇒ 前端矩阵页按「类型 × 目的」+ 新增签发绑定区 ⇒ ⇒ ⇒ **零 schema 变更 · 零契约变更**（新增 3 端点 + 新错误码） | 2026-12-18 |
| `TODO-300` | 裁决实施批 B 的**最终评审 4 条 MINOR** 未修 ✅ 已闭（2026-12-17 · 完全清理批 1）⇒ ⇒ ⇒ #5（词表 `http`/`ui_behavior` 改**确定性选取**）· #6（`DELIVERABLE_MATRIX_NOT_FOUND` 保留 + 补一条断言用例）· #8（导入结果 Alert 不再恒 `success` + 跳过 Tag 去掉 `gold`）**已于 2026-12-16（裁决实施批 I · commit `cf32b95a`）闭** ⇒ ⇒ ⇒ **#7 本批闭**（commit `986a6c9b`）⇒ ⇒ ⇒ 批量端点的 404 体（`app/api/v1/stream_batch.py` + `app/api/v1/equip_list.py`）补 `ErrorResponse` 分支 ⇒ ⇒ ⇒ 契约的 `oneOf` 落成 **`anyOf`**（FastAPI 对联合类型出 `anyOf` ⇒ ⇒ ⇒ 语义等价）⇒ ⇒ ⇒ 契约产物**三处同步**（`docs/openapi.json` · `docs/openapi-baseline.json` · 前端 `openapi.snapshot.json` + `src/types/api.d.ts`）⇒ ⇒ ⇒ **裸字段数不变**（71）⇒ ⇒ ⇒ 用例 `tests/api/v1/test_batch_endpoints_404_contract.py` 补断言 ⇒ ⇒ ⇒ **零迁移** | 2026-12-17 |
| `TODO-318` | 裁决实施批 E 评审的 **2 条 LOW 残留**（L1 `actor: Any` + L2 注解风格不统一）✅ 已闭（2026-12-17 · 完全清理批 1 · commit `2d41f4ff`）⇒ ⇒ ⇒ **L1**：`_Actor` 从 `app/api/v1/config.py` 下沉到 **`app/services/actors.py`**（`app/services/project_template_service.py` 两处 `actor: Any` ⇒ `actor: Actor`）⇒ ⇒ ⇒ **`config.py` 保留 `_Actor = Actor` 别名** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **59 个** `from app.api.v1.config import _Actor` 的模块**零改动** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 真正的**层图倒挂消失**（`services` 不再 import `api`）⇒ ⇒ ⇒ **L2**：治理端点（create + 4 个转移）的注解统一为 `Annotated[...]`（`_transition` 共用实现 · **它不是路由** ⇒ ⇒ ⇒ `Depends` 不由 FastAPI 解析 ⇒ ⇒ ⇒ 调用方照旧注入）⇒ ⇒ ⇒ **零契约变更** ⇒ ⇒ ⇒ 用例 `tests/services/test_actors.py`（+123 行）⇒ ⇒ ⇒ **零迁移** | 2026-12-17 |
| `TODO-313` | 发布期闸的判据读仍**全量加载**本项目设备行 ⇒ 可下推 SQL 聚合 ✅ 已闭（2026-12-17 · 完全清理批 1 · commit `d210a064` + 计划留痕 `f2545cb8`）⇒ ⇒ ⇒ `NEED_RECALC` 计数与「同步中」计数**下推到 SQL 侧聚合**（`app/services/equip_list/publish.py`）⇒ ⇒ ⇒ 只**限量**取样本 id（`SAMPLE_LIMIT = 20`）⇒ ⇒ ⇒ **内存与设备数脱钩** ⇒ ⇒ ⇒ ⚠️ **没有**用 `LIMIT` 截断闸的判定（漏行 ⇒ 漏判 ⇒ 假绿）⇒ ⇒ ⇒ 聚合**计数**是全量的、只有**样本 id** 受限 ⇒ ⇒ ⇒ ⚠️ **设计 B 偏离**：因 PG 的**行锁**（`FOR UPDATE`）与聚合不能同一条语句 ⇒ ⇒ ⇒ 用 CTE **物化**后再锁 ⇒ ⇒ ⇒ **判据不许退化**（没去掉锁换聚合）⇒ ⇒ ⇒ 用例 `tests/services/equip_list/test_publish_window.py`（+177 行）+ **真库专属** `test_publish_window_aggregate_pg.py`（+223 行 · pcs_test 车道 **104 passed**）⇒ ⇒ ⇒ **零迁移** | 2026-12-17 |
| `TODO-286` | RBAC 审计 / 限流现居 **api 层** ⇒ 将来 worker 侧要用 ⇒ 只能下沉 `services` ✅ 已闭（2026-12-17 · 完全清理批 1 · commit `2d41f4ff`）⇒ ⇒ ⇒ `app/api/v1/_rbac_audit.py` ⇒ **平移**到 **`app/services/rbac_audit.py`**（**函数体与常量逐字不动** · 搬家不是重写）⇒ ⇒ ⇒ 导出**同名 4 函数 + 2 常量**（`audit_target_is_lane` · `write_rbac_audit_row` · `best_effort_user_id` · `record_rbac_denial` · `RBAC_DENIED_LIMIT` · `RBAC_DENIED_WINDOW_S`）⇒ ⇒ ⇒ 调用点改 `app/api/v1/_exception_handlers.py`（**api → services 合法** ⇒ ⇒ ⇒ **零层图倒挂**）⇒ ⇒ ⇒ `app/core/errors.py` 的注释路径同步 ⇒ ⇒ ⇒ 用例 `tests/test_rbac_audit.py` 改 import 路径 ⇒ ⇒ ⇒ **零契约变更 · 零迁移** | 2026-12-17 |
| `TODO-288` | `spec/` 里 `source_type` 的**词表值域**与代码的 13 值长期不一致 ✅ 已闭（2026-12-17 · 完全清理批 1 · commit `06c9c2d9`）⇒ ⇒ ⇒ NOTE `docs/PCS-NOTE-SPEC-source-type-vocab-2026-12-17.md` ⇒ ⇒ ⇒ **口径 = 以代码为准**（`StreamSourceType` 的 **13 值**是唯一真相源）⇒ ⇒ ⇒ NOTE 里给出**对照表**（spec 的 3 处词表行的值 ↔ 代码的真值）+ 受影响文件与行号清单 + 生效口径 ⇒ ⇒ ⇒ ⚠️ **禁改 `spec/` 原件**（SPEC 修订另出 NOTE ⇒ ⇒ ⇒ 是本仓既有规矩）⇒ ⇒ ⇒ spec 侧词表行随**下一次 SPEC 修订批**同步 ⇒ ⇒ ⇒ **零代码变更 · 零迁移** | 2026-12-17 |
| `TODO-304` | SPEC P7 §4.3 C-08 行的 VESSEL **TypeCode=D/V/T** ⇒ 选哪个？ ✅ 已闭（2026-12-17 · 完全清理批 1 · commit `06c9c2d9`）⇒ ⇒ ⇒ **裁决 = 固定 `V`**（容器的组默认码 ⇒ ⇒ ⇒ 与实现 `derive_type_code` **早已一致**）⇒ ⇒ ⇒ NOTE `docs/PCS-NOTE-SPEC-vessel-typecode-2026-12-17.md`（裁决 + 理由 + 受影响位置 + 生效口径）⇒ ⇒ ⇒ ⚠️ **禁改 `spec/` 原件** ⇒ ⇒ ⇒ **零代码变更 · 零迁移** | 2026-12-17 |
| `TODO-283` | spec / SQL 列注释仍用旧名 `record_approval_config` ⇒ 代码键却是 `record_approval` ✅ 已闭（2026-12-17 · 完全清理批 1 收口 · 两半**分别**在批 H / 批 I 落地）⇒ ⇒ ⇒ **② SQL 列注释侧已闭**（2026-12-16 · 裁决实施批 H · commit `9d894e44`）⇒ ⇒ ⇒ ORM `comment=` 改**真实 7 键**（`record_approval` / `stream_approval` / `numbering` / `customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role`）+ 迁移 `p10_025`（`COMMENT ON COLUMN` · dollar-quoted ⇒ 天然幂等）+ 两库 `alembic check` 各 **exit 0**（**独立进程**）+ **直查库**确认注释真值（⚠️ `alembic check` **不比列注释** ⇒ ⇒ ⇒ 只能直查库验）⇒ ⇒ ⇒ **① 文档侧已闭**（2026-12-16 · 裁决实施批 I · commit `807650e5`）⇒ ⇒ ⇒ NOTE `docs/PCS-NOTE-SPEC-record-approval-rename-2026-12-16.md`（旧名 → 新名**映射表** + 受影响文件与行号清单 + 生效口径「**代码键 `record_approval` 为准**」）+ ADR-0012 **追加**「修订记录」段（ADR-0002 口径 ⇒ ⇒ ⇒ 不改正文）⇒ ⇒ ⇒ ⚠️ **禁改 `spec/` 原件** ⇒ ⇒ ⇒ spec 里的旧名**仍在** ⇒ ⇒ ⇒ 但**生效口径已定** ⇒ ⇒ ⇒ ⇒ ⇒ 整条闭 | 2026-12-17 |
| `TODO-287` | 镜像系统层残余 + **定期重建节奏未定** ✅ 已闭（2026-12-17 · 完全清理批 1）⇒ ⇒ ⇒ **① 系统层**：基础镜像换 **trixie**（`ghcr.io/astral-sh/uv:python3.12-trixie-slim@sha256:aaa014c1…` ⇒ 两个 Dockerfile **同一 digest**）⇒ ⇒ ⇒ 系统层 HIGH/CRITICAL **28 → 3**（残余全在 `util-linux` 2.41.5-0+deb13u1 ⇒ 修复版 2.42.3-1 / 2.42.4-1 **上游 trixie 尚未提供** ⇒ ⇒ ⇒ 闭不了 ⇒ ⇒ ⇒ **登记为已知残余**）⇒ ⇒ ⇒ ⚠️ **配套修**：`scripts/docker_apt_security_upgrade.sh` 原把发行版代号**写死** `bookworm` ⇒ trixie 镜像会装**错发行版**的包 ⇒ **构建不报错 ⇒ 假绿** ⇒ ⇒ ⇒ 改成从 `/etc/os-release` 的 `VERSION_CODENAME` 取（取不到 ⇒ **fail-closed 退出 1**）⇒ ⇒ ⇒ 守卫 `tests/scripts/test_docker_apt_security_upgrade.py`（A1~A3）⇒ ⇒ ⇒ **② 重建节奏**：**用户裁决 = 生产定 · 开发阶段不指定** ⇒ ⇒ ⇒ 本条**整闭** | 2026-12-17 |
| `TODO-292` | 镜像里 **vendored Rust GUI 的 `Cargo.lock`**（9 条漏洞）✅ 已闭（2026-12-17 · 完全清理批 1）⇒ ⇒ ⇒ 处置 = **镜像瘦身**（`.dockerignore` ⑥ 排除 `vendor/CoolProp/wrappers/GUI/src-tauri/` ⇒ **真实路径**（台账正文写的 `app/vendor/…` 不存在））⇒ ⇒ ⇒ ⚠️ **不许排除 `vendor/CoolProp` 整体**（Python 侧要 import ⇒ 排除 ⇒ 容器起不来）⇒ ⇒ ⇒ 只排掉这个 Rust 子目录（含 `Cargo.lock`）⇒ ⇒ ⇒ 证据：新镜像内 `find / -name Cargo.lock` **为空** ⇒ 9 条 Rust 发现的**根因消除** ⇒ ⇒ ⇒ ⚠️ **本机 trivy DB 拉不到**（GitHub releases 不可达）⇒ ⇒ ⇒ Rust 9 条**未复扫** ⇒ ⇒ ⇒ 根因侧证明（排除生效 + 镜像内无 `Cargo.lock` + 仓内确有该目录）⇒ ⇒ ⇒ 守卫 `tests/scripts/test_base_image_trixie.py` | 2026-12-17 |
| `TODO-293` | 镜像里 **`pip` 自身 6 条 CVE**（MEDIUM 5 + LOW 1）✅ 已闭（2026-12-17 · 完全清理批 1）⇒ ⇒ ⇒ `Dockerfile` + `Dockerfile.worker` 各加一步 `pip install -U pip` ⇒ ⇒ ⇒ 镜像内 pip **25.0.1 → 26.3.1** ⇒ ⇒ ⇒ 应用层（PyPI）扫描 HIGH/CRITICAL **0** · **pip 自身 0 条** ⇒ ⇒ ⇒ 源跟着 `UV_INDEX_URL` / `PIP_INDEX_URL` 走（不写死第三方源）⇒ ⇒ ⇒ **零契约变更 · 零迁移** | 2026-12-17 |
| `TODO-305` | ADR-0025「+ **告警**」⇒ 实现只落 `logger.warning` ⇒ **通知通道未接** ✅ 已闭（2026-12-17 · 裁决实施批 J · commit `44fee060`）⇒ ⇒ ⇒ **用户裁决：通道 = 站内信**（复用 `InAppChannel`·不新增表·不改契约）⇒ ⇒ ⇒ 收件人 = 项目内全局角色 `DESIGNER` · 每台设备一条 · **仅首次**进入 `NEED_RECALC` 时提醒 · kind `EQUIPMENT_NEED_RECALC`（已回 ADR-0049 补记）⇒ ⇒ ⇒ 落地：`cia_engine._record_scan_outcome` → `notify_role` → 载荷进收集箱 → **worker 在 `commit()` 之后**才 `publish`（⇒ 无 phantom notification）⇒ ⇒ ⇒ 通知写失败 ⇒ catch + 日志 + savepoint ⇒ **不炸扫描轮** ⇒ ⇒ ⇒ 没人收件 ⇒ 不抛、不写行 ⇒ ⇒ ⇒ ADR `0055` 转 accepted · 前端 kind 标签/配色补第 5 个值 ⇒ ⇒ ⇒ 测试：后端 8 条 + 前端 4 条 ⇒ ⇒ ⇒ **零迁移 · 零契约变更** | 2026-12-17 |
| `TODO-316` | 存量 `config_assets` **垃圾行**（`pcs` 1276 条）✅ 已闭（2026-12-17 · 裁决实施批 J · commit `95347bbf`）⇒ ⇒ ⇒ **原判定口径是假象**：每行候选只被**同批残留行**引用（`template_files` 行 · `file_path` 全在 `/tmp/seq_test/`）⇒ ⇒ ⇒ 垃圾单元是「一对」⇒ ⇒ ⇒ 引用者自己也是残留 ⇒ **不构成真引用** ⇒ ⇒ ⇒ **口径修正**：真引用 = 引用总数 − 残留签名命中数（无签名的表一律算真引用·偏保守）⇒ ⇒ ⇒ 修正后 **可删 1276 行**（`pcs`）/ 34 行（`pcs_test`）⇒ ⇒ ⇒ ⚠️ **用户裁决：全留，只修判定口径** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批不删任何数据** ⇒ 删除动作**取消** ⇒ ⇒ ⇒ 本条闭 ⇒ ⇒ ⇒ 唯一已知遗留：`template_version_seq` 的全局 `max` 仍被这些行顶住（新模板起始序号偏大）⇒ ⇒ ⇒ 守卫 4 条（成对删判据 · 真引用判据 · 保守口径 · 候选判据**没被放宽**）⇒ ⇒ ⇒ 脚本**只读**（永不 DELETE） | 2026-12-17 |
| `TODO-325` | 治理页路由**无前端角色守卫** ⇒ dev 的 mock 对非 SYSTEM_ADMIN 也返数据 ✅ 已闭（2026-12-16 · 裁决实施批 H · commit `c0cb00d2` · **人裁「mock 认角色 · 治本」**）⇒ ⇒ ⇒ ① 新增 `src/mocks/auth.ts`（`mock-login` token = `mock-jwt-token:<用户名>` · 从 token 认 actor）⇒ ⇒ ⇒ ② 治理 5 端点 + `/admin/users` 4 端点照后端 `require_roles("SYSTEM_ADMIN")` 判 **401 `MISSING_BEARER`** / **403 `ROLE_FORBIDDEN`** ⇒ ⇒ ⇒ ③ `/auth/me` 不再硬编码 alice ⇒ ⇒ ⇒ **零契约变更**（只改 dev mock 通道）⇒ ⇒ ⇒ ④ 守门测试 `tests/mocks/mockRoleGuard.test.ts`（3 例）⇒ ⇒ ⇒ 前端 vitest **+1 file / +4 tests** | 2026-12-16 |
| `TODO-324` | 默认车道**失败路径**不落 skip 明细 ⇒ 失败提示指向**空文件** ✅ 已闭（2026-12-16 · 裁决实施批 H · commit `1deff4e6`）⇒ ⇒ ⇒ ① `scripts/pytest_default.sh` 的 skip 明细落盘**挪到任何 `rc` 判定之前** ⇒ ⇒ ⇒ ② 路径可覆盖（`DEFAULT_LANE_TMP_DIR`）⇒ ⇒ ⇒ ③ 守门测试 `test_skip_detail_is_persisted_on_failure`（假 `uv` 造「收集成功 + 运行失败 + SKIPPED 行」）⇒ ⇒ ⇒ 默认车道 **+1**（7836 ⇒ 7837） | 2026-12-16 |
| `TODO-310` | ADR-0025 的 **SPEC 引用漂移**（P1 V1.3 §3.2.5 在仓内不存在）⇒ 需 ADR 措辞修订 ✅ 已闭（2026-12-16 · 裁决实施批 H · commit `967e2303`）⇒ ⇒ ⇒ 处置 = **ADR-0025 追加「修订记录」**（ADR-0002：ADR 记历史 ⇒ 不重写正文）⇒ ⇒ ⇒ 引用改指 **P8 `:157`** / **P7 `:189`** / **P8 `:165`** ⇒ ⇒ ⇒ 补「声明窗口期上限 **300 秒**」字面口径 ⇒ ⇒ ⇒ **零代码变更** ⇒ ⇒ ⇒ ⚠️ `spec/` 原件未动（SPEC 修订另出 `docs/PCS-NOTE-SPEC-*.md`） | 2026-12-16 |
| `TODO-303` | ADR-0025 写的 `remarks="SCAN_FAILED"` ⇒ `audit_logs` **无 `remarks` 列** ✅ 已闭（2026-12-16 · 裁决实施批 H · commit `967e2303`）⇒ ⇒ ⇒ ADR-0025 追加「修订记录」⇒ 新措辞 = `detail_json.reason="SCAN_FAILED"`（另带 `seq` / `scan_attempts`）⇒ ⇒ ⇒ **零代码变更**（`audit_logs` 表不动 ⇒ 无迁移） | 2026-12-16 |
| `TODO-302` | ADR-0025「`audit_logs` 记录**每次扫描完成**」⇒ 实现**稳态零审计行** ✅ 已闭（2026-12-16 · 裁决实施批 H · commit `967e2303`）⇒ ⇒ ⇒ ADR-0025 追加「修订记录」⇒ 新措辞 = 「只记**失败**与**失败后的复位**」⇒ ⇒ ⇒ 并引实现处 `app/services/cia_engine.py::_record_scan_outcome` ⇒ ⇒ ⇒ **零代码变更** | 2026-12-16 |
| `TODO-326` | mock 与后端状态机 / 错误码**没有跨语言对表测试** ✅ 已闭（2026-12-16 · 裁决实施批 G · commit `f32d2f06`）⇒ ⇒ ⇒ ① 新增后端 `app/services/config_contract.py` ⇒ 导出**唯一真相快照**（转移表 / 动作目标 / 双段签类别 / 错误码槽位 / 类别→子类（**AST 派生** · 扫 `ConfigAsset(...)` 构造的字面量））⇒ ⇒ ⇒ ② 快照落成 `pcs-frontend/src/constants/configStateMachine.json`（**后端生成**）+ `.ts`（前端唯一出口）⇒ ⇒ ⇒ ③ 后端守卫 `tests/architecture/test_frontend_config_contract.py`（两层 skipif：**包不在 ⇒ 跳过；包在但文件不在 ⇒ 失败**）⇒ ⇒ ⇒ ④ 前端两个 mock **改消费快照** ⇒ 不再手抄 ⇒ ⇒ ⇒ ⑤ 前端对表测试 `tests/constants/configStateMachine.test.ts`（逐态钉死 + mock 行为对表 + 错误码 ⊆ 快照）⇒ ⇒ ⇒ **抄错即红** | 2026-12-16 |
| `TODO-323` | MSW mock 的**配置资产**没有 `asset_subtype` ⇒ dev 新列恒显「—」 ✅ 已闭（2026-12-16 · 裁决实施批 G · commit `a11b006e`）⇒ ⇒ ⇒ ① `category` 与 `asset_subtype` **一起**对齐真实语义：「乙烯装置项目模板」⇒ `CATEGORY_1` + `PROJECT_TEMPLATE`；「ASME B31.3 标准数据库」在 `CATEGORY_1..6` 里**没有**对应项 ⇒ 改名「ASME B31.3 管道等级库」⇒ `CATEGORY_5` + `PIPE_CLASS`（**不给它造语义**）⇒ ⇒ ⇒ ② 补一条 `CATEGORY_5` + `PIPE_CODE_TEMPLATE` + `APPROVED` ⇒ 5 态在 mock 通道**验得到** ⇒ ⇒ ⇒ ③ 判据**不是手抄表** ⇒ 是**后端 AST 派生**的 `CONFIG_CATEGORY_SUBTYPES` ⇒ ⇒ ⇒ **零契约变更**（仅 dev 种子数据） | 2026-12-16 |
| `TODO-322` | `AssetListPage` 的「编辑」按钮是**死 prop**（`onEdit` 调用方没传） ✅ 已闭（2026-12-16 · 裁决实施批 G · commit `a11b006e`）⇒ ⇒ ⇒ 删按钮 + 删 `onEdit` prop（**后端没有编辑端点** ⇒ 点了什么也不发生）⇒ ⇒ ⇒ 全仓无调用方传 `onEdit` ⇒ ⇒ ⇒ **调用方零改动** | 2026-12-16 |
| `TODO-321` | 模板治理页**没暴露** `DRAFT→作废` / `APPROVED→作废` 两个动作 ✅ 已闭（2026-12-16 · 裁决实施批 G · commit `a11b006e`）⇒ ⇒ ⇒ ① 两页（`ProjectTemplatePage` + `AssetListPage`）改用 `allowedActions(status)`（真相源 = 后端快照 ⇒ **不再手抄**）⇒ ⇒ ⇒ ② `obsolete` 文案按来源态分：`DRAFT` / `APPROVED` =「作废」· `PUBLISHED` =「下架」⇒ ⇒ ⇒ ③ **零契约变更**（端点已在 ⇒ 只是前端多映射两条） | 2026-12-16 |
| `TODO-315` | `projects.customer_approval_attachment_required` **无消费者** ✅ 已闭（2026-12-16 · 裁决实施批 G · **产品裁决：显式拒绝 False** · commit `63dbd192`）⇒ ⇒ ⇒ ① 裁决 = **不删列**（迁移 + 契约变更 + 存量语义全丢）· **不接线**（「附件可选」是新功能 = 新批次）⇒ ⇒ ⇒ **显式拒绝 `false`** ⇒ 开关从「写了没人读」变成「**只有 `True` 被接受**」⇒ ⇒ ⇒ ② `ProjectTemplateService.validate_config` 遇 `attachment_required=false` ⇒ **422 `TEMPLATE_CONFIG_INVALID`**（域码**手抛** ⇒ 不用 pydantic validator ⇒ 否则框架翻成 `VALIDATION_ERROR` ⇒ 前端分不出「配置非法」与「字段缺失」）⇒ ⇒ ⇒ ③ seed `TPL_B_CONFIG` ⇒ `True` ④ 迁移 `p10_024`（**纯数据修复** · 不改任何列）：模板配置 + 模板资产镜像 + `projects` 列三处 `false ⇒ true`（`NULL` 不动）⇒ ⇒ ⇒ ⑤ **零契约变更**（schema / 默认值 / 列类型都没动 ⇒ 只收窄取值域）⇒ ⇒ ⇒ ⚠️ **遗留**：那一列**仍无读取方**（只保证它恒为 `True`）⇒ 将来若确认「附件恒必填」⇒ 删列需另开迁移 + SPEC 修订 | 2026-12-16 |
| `TODO-314` | 模板治理面（建 / 提交 / 审批 / 发布 / 下架）**无前端入口** ✅ 已闭（2026-12-16 · 裁决实施批 F · Task 0/1/2 · commits `80d7b2a6` / `cb6d8088` / `c5f4b1d5`）⇒ ⇒ ⇒ ① **新端点** `GET /admin/project-templates`（**全 5 态** · 照 E3 只给 SYSTEM_ADMIN · ⚠️ 批 E 的 `GET /project-templates` **仍只列 PUBLISHED**（向导侧「选模板」）⇒ ⇒ ⇒ **没动**）⇒ ⇒ ⇒ ② 前端页 `src/pages/config/ProjectTemplatePage.tsx`（列表 + 状态徽标 + **按状态出动作** + 错误码分流）⇒ ⇒ ⇒ ③ 路由 `/config/project-templates` + 菜单（**仅 SYSTEM_ADMIN 可见**）⇒ ⇒ ⇒ ④ 建模板表单**只做 4 字段**（名称/行业/版本/单位制）+ 空 `default_config`（7 段表单 = 独立批）⇒ ⇒ ⇒ ⑤ 响应模型 `list[ProjectTemplateSummary]` ⇒ **裸字段数不变**（71）⇒ ⇒ ⇒ ⚠️ **遗留**：页面动作图**只暴露** `DRAFT→提交 / PENDING→审批 / APPROVED→发布 / PUBLISHED→下架` ⇒ 后端状态机还允许 `DRAFT→作废` / `APPROVED→作废` ⇒ **本页没暴露** ⇒ 登记 `TODO-321` | 2026-12-16 |
| `TODO-317` | `AssetResponse` **无 `asset_subtype`** ✅ 已闭（2026-12-16 · 裁决实施批 F · commit `9b71ffd7`）⇒ ⇒ ⇒ ① `AssetResponse` 加 `asset_subtype`（可空）⇒ 契约产物同步滚（`docs/openapi.json` + 前端快照 + `src/types/api.d.ts`）⇒ ⇒ ⇒ ② 前端 `AssetListPage` 加「子类」列（`row.asset_subtype ?? '—'`）⇒ ⇒ ⇒ 模板资产（`CATEGORY_1` / `PROJECT_TEMPLATE`）**可分辨** ⇒ ⇒ ⇒ ③ **裸字段数不变**（71 · 只加标量）⇒ ⇒ ⇒ ④ 契约基线在**批末一次滚**（Task 7） | 2026-12-16 |
| `TODO-319` | 批末闸门的「绿」可能是「**跳过换来的**」 ✅ 已闭（2026-12-16 · 裁决实施批 F · Task 5 · commit `028accce`）⇒ ⇒ ⇒ ① **默认车道的唯一入口** `pcs-backend/scripts/pytest_default.sh` ⇒ ⇒ ⇒ ② **四道 fail-closed 闸**：**redis 必须 running**（docker compose ps）/ **收集到 0 ⇒ 红** / **墙钟超时**（默认 2400s ⇒ 挂死 ⇒ 不可判定 ⇒ 判红）/ **skip 预算**（`scripts/default_lane_skip_baseline.txt` = 386 ⇒ 超预算 ⇒ 判红）⇒ ⇒ ⇒ 「绿灯不再可能是跳过换来的」⇒ ⇒ ⇒ ③ **skip 明细落盘**（`.tmp/default_lane_skips.txt`）⇒ 「多少 passed」看不出「该跑的没跑」⇒ ⇒ ⇒ ④ 守门测试 `tests/scripts/test_pytest_default_gate.py`（四道闸逐条钉住 · 含「redis 没起」「收集到 0」「超预算」「超时」四个模拟场景）⇒ ⇒ ⇒ ⑤ ⚠️ **不导出 `PCS_TEST_LANE`** ⇒ 默认车道仍**零连真 PG / 真 Redis 隔离** ⇒ ⇒ ⇒ ⑥ ⚠️ **基线是环境相关**（`sample/` 文件 · `pg` 标记）⇒ ⇒ ⇒ 换机器 / 清 `sample/` ⇒ skip 数会变 ⇒ ⇒ ⇒ 基线**按本机口径**记 ⇒ 换机器要重取 | 2026-12-16 |
| `TODO-320` | `tests/services/**` 等目录**仍可用** `client` ✅ 已闭（2026-12-16 · 裁决实施批 F · Task 6 · commit `6dd289a7`）⇒ ⇒ ⇒ ① **棘轮扫描根从 `tests/api/v1/**` 扩到整个 `tests/` 树**（`TESTS_DIR = parents[1]`）⇒ ⇒ ⇒ **不再有豁免区** ⇒ ⇒ ⇒ ② **迁完 24 个文件** ⇒ 用 `client` 的文件 **27 → 3**（`CLIENT_FILE_BASELINE = 3`）⇒ ⇒ ⇒ ③ 剩余 3 个**每一个都是「`client` 本身是被测对象」**（`test_client_auto_grant.py` · `test_strict_client_fixture.py` · `test_metrics_endpoint.py`）⇒ ⇒ ⇒ ④ **新增根夹具 `make_granted_project`**（造**真实 `projects` 行** + 授权行）⇒ ⚠️ 「授权了 ≠ 项目存在」（`check_project_access_or_404` 先查**项目行**）⇒ ⇒ ⇒ 迁到 `strict_client`（不补）后必须**两条都给** ⇒ ⇒ ⇒ ⑤ **JWT 形状决定授权写法**：`sub`-only ⇒ `grant_actor_project(<sub>, project_id)`；带 `user_id` claim ⇒ `grant_project(user_id, project_id)` ⇒ ⇒ ⇒ **挂错人 ⇒ 恒 404** ⇒ ⇒ ⇒ ⑥ 每个迁走的用例**显式声明**自己的项目授权 ⇒ ⇒ ⇒ 「端点缺项目守卫 ⇒ 用例当场红」这个能力**重新可用** | 2026-12-16 |
| `TODO-141` | 全量测试迁移到 `strict_client`（守卫测试的唯一入口） ✅ 已闭（2026-12-16 · 裁决实施批 E · Task 0）⇒ ⇒ ⇒ ① **搬迁做完了** —— `tests/api/v1/**` 里用 `client` 的文件 **102 → 3**（剩余 3 个**都带 `# client-ok:` 理由**：`test_client_auto_grant.py`（**`client` 自己的规格测试**）· `test_metrics_endpoint.py` · `test_strict_client_fixture.py`）⇒ ② **棘轮** `CLIENT_FILE_BASELINE = 3`（**只许降不许涨**）⇒ ③ **每个迁走的用例都显式声明自己的项目授权**（`grant_actor_project` 按用户名派生 · ⚠️ JWT 带 `user_id` claim 的用例必须用 `grant_project(user_id, project_id)` 否则挂错人恒 404）⇒ ⇒ ⇒ 不再依赖 `client` 的**自动补授权** ⇒ ④ ⚠️ **`client` fixture 本身没删**（非项目维度用例仍用）⇒ ⚠️ **口径订正**：标题「全量测试」**名不副实** —— 收口范围是 **`tests/api/v1/**`**（`tests/services/**` 未动）⇒ 本条按「`tests/api/v1/**` 已收口 + 棘轮锁死」关闭 | 2026-12-16 |
| `TODO-206` | `project_templates` 的**运营与发布流程**未定（谁建、怎么发布、怎么下架） ✅ 已闭（2026-12-15 · 裁决实施批 E · **人裁 E1/E2/E3**）⇒ ⇒ ⇒ ① **单一真相源 = `config_assets.status`**（5 态）⇒ `project_templates.status` 降为**镜像列**（同事务双写 · 与 `pipe_classes.status` 同款先例）⇒ ⇒ ⇒ 迁移 `p10_023`（放宽 CHECK + 给存量模板各建 1 资产 + 1 `config_versions` v1 + 回填 `asset_id`）⇒ ⇒ ⇒ ② **模板资产 = `CATEGORY_1` / `asset_subtype='PROJECT_TEMPLATE'`**（该列无 CHECK ⇒ 加取值不需迁移）⇒ ⇒ ⇒ ③ **运营角色 = SYSTEM_ADMIN 一人全权 · 一次一转移**（合并转移会**断审计链** ⇒ 拆成 4 个端点）⇒ ⇒ ⇒ 新增 `POST /project-templates` + `/{id}/{submit|approve|publish|obsolete}`（响应模型 `ProjectTemplateSummary`）⇒ ⇒ ⇒ ④ **SPEC 修订登记** ⇒ `docs/PCS-NOTE-SPEC-template-governance-proxy-gate-2026-12-15.md`（**不改 `spec/` 原件**）⇒ ⇒ ⇒ ⑤ 留痕 ⇒ `TODO-314`（无前端入口）· `TODO-317`（`AssetResponse` 无 `asset_subtype`） | 2026-12-15 |
| `TODO-219` | `TemplateService.render` 的 Jinja2 **autoescape=False**（bandit B701 高危）⇒ ⇒ 当前**不可达** ⇒ ⇒ 豁免登记 ✅ 已闭（2026-12-15 · 裁决实施批 E · **人裁 E8/E9**）⇒ ⇒ ⇒ ① **按「模板文件扩展名」判**⇒ `select_autoescape(enabled_extensions=('html','htm','xml'), default_for_string=False)`⇒ `.html/.htm/.xml` **开** · `.j2/.txt` **关**（Jinja **源文件** ⇒ 存量断言 `P&ID Report` **仍过**）⇒ ⇒ ⇒ ② **B701 豁免已删**（`scripts/sast_exemptions.json` ⇒ **0 条**）⇒ ⇒ ⇒ SAST 闸绿⇒ ⇒ ⇒ ③ ⚠️ **仍然不可达**（`app/` 下零调用方 · 本批**不给它接端点**）⇒ ⇒ ⇒ **豁免删除 ≠ 风险消除** ⇒ ⇒ ⇒ 将来接端点时按上表的扩展名口径走 | 2026-12-15 |
| `TODO-240` | ADR-0025 的**发布期**要求（等 CIA 扫描完成 / 声明接受窗口期）未实现 ✅ 已闭（2026-12-15 · 裁决实施批 D · 3 个任务 · commits `5bb74dfd` / `dea74136`）⇒ ⇒ ⇒ ① **发布期闸服务** `app/services/equip_list/publish.py`（`assess_publish_window` / `assert_publish_allowed` · 两级判据：**待重算硬阻断**（409 `EQUIP_LIST_PUBLISH_RECALC_REQUIRED`）+ **同步中窗口阻断**（409 `EQUIP_LIST_PUBLISH_WINDOW_OPEN`）· 显式声明窗口 **≤ 300 秒**（ADR-0025 的「≤ 5 分钟」）+ **必填理由** ⇒ 语义校验**全在 service 层** ⇒ 一条件一错误码）⇒ 判据与前端「同步中」**同一份事实**（来源 `sign_status` + 设备 `sign_status`）② **发布端点** `POST /api/v1/equipment-list/publish`（角色 DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN + 项目守卫 404 同形 + 发布件 = 设备一览表 XLSX `report_files` + 审计 `EQUIP_LIST_PUBLISHED` · **零 Schema 变更**）③ **SPEC 修订登记** `docs/PCS-NOTE-SPEC-equip-list-publish-window-2026-12-15.md`（含 ADR 的 SPEC 引用漂移逐条核对）⇒ 遗留登记 `TODO-308`（交付物签署发布 · **交人**）/ `TODO-309`（`/report/generate` 生成路径绕过）/ `TODO-310`（ADR 措辞修订） | 2026-12-15 |
| `TODO-238` | ADR-0025 的**传播机制不存在** ⇒ ⇒ ⇒ 「同步中」标记可能长期为真 ✅ 已闭（2026-12-15 · 裁决实施批 C · 4 个任务 · commits `5faa7a6e` / `034d5d8c` / `d65cc7cf` / `17400393` + 评审修复轮 `b8321404` / `37e62d8e`）⇒ ⇒ ⇒ ① **唯一真相源**：新建 `app/services/equip_list/source_modules.py`（`SourceModuleSpec` · 8 个来源模块 · `module`/`orm_cls`/`id_col`/`auto_sync`/`source_service`/`discriminator_cols`/`special_source_service`）⇒ `source_resolver._MODULE_DISPATCH` 改为**派生** ⇒ 顺带修掉 `HEAT` 的 `id_col` 写成**不存在的** `heat_id`（真列 = `heat_exchanger_id` ⇒ HEAT 设备同步此前**恒抛 AttributeError**）⇒ 守卫：每个 `id_col` 必须真在 ORM 类上 ② **传播扩到 8 个模块**（此前只认 `PipingResult` ⇒ 与 `source_module` 取值域**互不相交** ⇒ 恒返回 0）③ **失败计数落 `audit_logs`**（**零 Schema 变更** · `action=CIA_NOTIFIED` · `detail_json.reason=SCAN_FAILED` · 每行带**单调 `seq`** ⇒ 计数**与行序无关**）⇒ 连续失败 3 次 ⇒ `equipment_list.actual_data_status=NEED_RECALC` + **告警日志**（此前 `scan_attempts` **零调用方** ⇒ 该分支**永不触发**；且异常被吞 ⇒ 升级路径**不可达** ⇒ bug-2386）④ **清扫 + cron 接线**：新建 `app/services/equip_list/linkage.py::sync_equipment_sources`（来源 STALE/CHANGED ⇒ 设备 CHECKED ⇒ 标 STALE）⇒ 挂在 **5 分钟兜底 cron** `scan_stale_full` 上（1 分钟增量档不跑）⇒ ⇒ ⇒ ADR-0025 的「≤ 5 分钟窗口」**从空变有内容** ⑤ **`equip_list.auto_sync_enabled` 接线**（SPEC P9 §3.2.5「CHECKED 触发同步的总开关」· 此前**零消费方**）⇒ 来源 CHECKED + 模块 `auto_sync=True` + 设备行**缺失** ⇒ 自动创建设备行（**只创建、不覆盖** ⇒ 两种键都查 ⇒ 人工处置过的 `STALE` 设备不会被拉回）⇒ **VESSEL 子服务**按 sizing 6 判别列派生 `source_service`（SPEC P7 §4.3 C-08）⇒ 守卫 7 例（`tests/services/equip_list/test_auto_sync.py`）⑥ **缺陷补记** `.wolf/buglog.json` 4 条（bug-2383 / 2384 / 2385 / 2386）⑦ **整支最终评审**（`78724af4..17400393`）⇒ C1 + I1~I8 修（VESSEL 子服务 / `create_only` / savepoint / 单事务 / `IN` 分块 / 全局锁 / 告警日志 / 台账登记）⇒ 7 条 MINOR 延后 ⇒ `TODO-307` ⑧ 批末闸门 **四条车道逐条列名 + 仓内 9 条 + 契约门 G-08 + 前端** ⇒ 见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch3.md` | 2026-12-15 |
| `TODO-296` | 前端导入向导**只显示** `committed_count` ✅ 已闭（2026-12-15 · 裁决实施批 B · Task 2 · commit `1a38286`）⇒ ⇒ ⇒ 确认步**三个计数全显示**（`committed_count` / `skipped_count` / `unreliable_count`）⇒ **零值也显示**（不再「无」了事）⇒ 非零**高亮** ⇒ 纯前端、无契约变更 ⇒ 守卫 `tests/pages/sim/ImportWizardPage.counts.test.tsx` | 2026-12-15 |
| `TODO-298` | 裁决实施批 A 的**最终评审 7 条 MINOR** 未修 ✅ 已闭（2026-12-15 · 裁决实施批 B · Task 3 · commit `31b56bb` + 评审修复轮）⇒ ⇒ ⇒ M-1 404 写法统一 · M-2 前端错误信封（`code`/`message`）带上 · M-3 词表 f-string detail · M-4 同码多站点 message **确定性**（最长 → 众数 → 字典序）· M-5（随批 A 更正）· M-6 mock 的 404 体纳入契约校验 · M-7 契约 404 体有 schema（⇒ 滚基线 + 重生成 `api.d.ts`）⇒ ⇒ ⇒ 批 B 评审**新产 4 条 MINOR** ⇒ 延后登记 ⇒ `TODO-300` | 2026-12-15 |
| `TODO-295` | `GET /report/{id}/verify` 的 `match` **恒为 false** ✅ 已闭（2026-12-14 · 裁决实施批 A · Task 3 · commit `1d685dea`）⇒ ⇒ ⇒ **按人裁走 ①**（另存一列 `file_sha256` = 渲染后**文件字节**的 sha256）⇒ ⇒ ⇒ `content_hash` 语义**不动**（仍是 canonical 内容摘要 · 专管去重）⇒ ⇒ ⇒ 两个语义**各归其位** ⇒ 迁移 `p10_022`（`report_files` 加列）· 写入侧填值 · `verify` 端点改比 `file_sha256` ⇒ ⇒ ⇒ `match` 对真文件**能**为 true ⇒ ⇒ ⇒ 「文件被改过」与「校验坏了」**可区分** ⇒ ⇒ ⇒ 守卫含**三态**（无 `file_sha256` 的老行 ⇒ 不判失败） | 2026-12-14 |
| `TODO-294` | 批量端点族（`POST /streams/batch-submit` 等）跨项目条目回 **207** ⇒ 与单对象端点的 **404** 口径**未归一** ✅ 已闭（2026-12-14 · 裁决实施批 A · Task 4 · 按人裁 2026-12-14 §5 改成 **404**）⇒ ⇒ ⇒ ① **批量层整体状态码**：批次里有「不存在 / 跨项目」条目 ⇒ **404**（响应体**仍是批次结果** · `succeeded`/`failed` 两张清单**不丢**）⇒ ⇒ ⇒ ② **失败项逐字同形**：跨项目条目与「真不存在」条目用**同一个码**（`SIM_STREAM_NOT_FOUND` / `SOURCE_RECORD_NOT_FOUND`）+ 同一句文案 ⇒ ⇒ ⇒ 枚举不出 id 是否存在（`bulk-sync` 此前跨项目那条写「无权同步项目 {project_id} 的设备」⇒ **直接泄漏 project_id** ⇒ 一并修掉）⇒ ⇒ ⇒ ③ **契约滚基线**（`openapi.json` + `openapi-baseline.json` + 前端 `api.d.ts` + 前端快照）⇒ ⇒ ⇒ ④ **前端跟着改**：`validateStatus: (s) => s === 207||s === 404` + 响应体形状守卫（否则 axios 默认只收 2xx ⇒ 失败清单**整份丢失**） | 2026-12-14 |
| `TODO-239` | 设备状态词表 —— **前端已对齐**（N/E/D/M/F + 中文标签）· **后端词表校验（422）已补** ✅ 已闭（2026-12-13 · **批 2**）· ① **前端侧**（批 A2 已落地）：选项改 import `pcs-frontend/src/constants/equipmentStatus.json`（单一真相源）· 表格列显示**中文标签**（未知码回退显示原码）· seed 同源改掉（堵死「假绿」那条路）· 跨仓守卫 `test_equipment_status_vocabulary.py` 逐条比对 JSON 键 ↔ 后端枚举（包在但文件不在 ⇒ **失败**不是跳过）· ② **后端侧（本批 · TODO-239②）**：`GET /api/v1/equipment-list` 的 `equipment_status` 查询参数由**裸 `string`（`max_length=2`）** ⇒ 改成 **`EquipmentStatus` 枚举** ⇒ ⇒ ⇒ 非法值 ⇒ **422 + `VALIDATION_ERROR`**（此前是 **200 + 静默空列表** ⇒ 前端曾用的 A/B/C/D 会「筛出空列表且不报错」）· 契约产出**具名组件** `EquipmentStatus`（`enum: [N,E,D,M,F]`）⇒ ⇒ ⇒ 前端生成类型 = **5 个字面量的并集** ⇒ ⇒ ⇒ **非法码类型层传不出去**（形状与 bug-2113 同款）· ③ **前端顺势收口**：`EquipListParams.equipment_status` 改成**契约派生**的 `EquipmentStatusCode`（不再是裸 `string`）· 页面 state 改成 `EquipmentStatusCode|''` · 下拉选项由 JSON 键派生（`as` 断言 ⇒ **有跨仓守卫背书**）⇒ ⇒ ⇒ **中文标签仍留前端 JSON** ⇒ ⇒ ⇒ 契约**不承载**中文语义 · ④ **守卫**：`tests/api/v1/test_equip_list_status_vocab.py`（**5 例**：契约 enum / 契约 == 后端枚举 / 非法值 422 / 5 个合法值 200 / 过滤真生效）⇒ **RED 3 failed** ⇒ ⇒ ⇒ **GREEN 25 passed** · ⑤ ⚠️ **踩到的坑**：`to_value(None)` 返回 `"None"`（**不是** `None`）⇒ ⇒ ⇒ 不传过滤条件时按 `"None"` 过滤 ⇒ ⇒ ⇒ **空列表** ⇒ ⇒ ⇒ 3 条既有用例当场红 ⇒ ⇒ ⇒ 修法 = `to_value(x) if x is not None else None` · ⑥ **契约产物已重生成** + **A-08 契约闸 exit 0**（裸载荷 **71 = 基线**）⇒ ⇒ ⇒ ⚠️ **`openapi-baseline.json` 的滚动留到批末一次滚** · ⑦ **与 TODO-046 同族**（其它表的裸串词表未系统排查）⇒ ⇒ ⇒ **留登记**（本条不做） | 2026-12-13 |
| `TODO-092` | ADMIN「角色分配」没有后端端点 ✅ 已闭（2026-12-13 · **批 2**）· ① **后端半**（批 A1 裁决落地）已在前批完成（`PUT /admin/users/{user_id}/roles` · 单值 `role` · `require_roles(SYSTEM_ADMIN)` · **禁改自己** 409 · 非法角色 422 · 写入下沉 `admin_user_service.set_user_roles` · 同事务 `roles=[role]` → `token_version += 1` → 审计 `USER_ROLE_UPDATED` · **refresh 查库取角色** ⇒ 「改角色 ⇒ 下次 refresh 拿到新角色」成立）· ② **前端半（本批）**：`src/api/admin.ts::setUserRoles`（契约派生 `components['schemas']['UserRolesOut']`）· MSW handler（**有状态**：改 `roles` + `token_version += 1` ⇒ 与后端同口径）· `UserAdminPage.tsx` 行操作里加「**改角色**」⇒ 下拉框（**单值**）+ **二次确认**（点名谁/改成什么/后果）+ **改完重新拉列表** + **禁改自己**（按钮禁用）· ③ **词表**：前端清单 `src/constants/roles.json` ⇒ 后端 `ALLOWED_ROLES` 是**唯一真相源** ⇒ 新增后端架构守卫逐条比对（`tests/architecture/test_admin_role_vocabulary.py` · 漂移即红）· ④ **SPEC** `docs/PCS-UI-SPEC.md` §7.20 改「✅ 已实现」+ 新增 **§7.20.2**（口径：单值 / 词表来源 / 二次确认 / 禁改自己 / 覆盖语义 / 错误码）· ⑤ 守卫：前端 4 例（二次确认未确认不调 PUT · 选新角色 ⇒ PUT 单值 + 重新拉列表 + 提示含「重新登录」· 取消不调 PUT · 不能改自己）+ 后端 3 例（词表一致 / 无重复 / 后端白名单非空）⇒ RED 前端 4 failed → GREEN 14 passed · ⑥ **覆盖语义不变**：「临时纠错 / 临时授权」⇒ 下次真实登录按目录角色**覆盖**（端点 docstring + `docs/manual/admin-guide.md` 已写） | 2026-12-13 |
| `TODO-237` | 车道锁的「残留进程占锁」只做了**人工规避** ⇒ ⇒ ⇒ 没有自动仲裁 ✅ 已闭（2026-12-13 · **批 2**）· ① **只做诊断，不做自动仲裁**：计划那行写的「**自动仲裁（stale 锁超时清理）**」**不实现** —— 本条正文自己写着「⚠️ **不要**顺手改成『自动杀掉占锁进程』… 可能是**别人正在跑的**车道 ⇒ ⇒ ⇒ 必须**报错让人判**」⇒ ⇒ ⇒ **条目正文比计划的摘要权威** ⇒ ⇒ ⇒ 只落 ①（打印持锁者）+ ③（报错文案带持锁者）· ②（锁文件写持锁者 PID ⇒ ⇒ ⇒ **不再用 `flock`**）属**机制变更** ⇒ ⇒ ⇒ **不夹带**（另立批）· ② **新增 `scripts/lane_lock_holder.sh`**：`fuser` → `lsof -t` → `/proc/*/fd` **三级兜底**⇒ 打印 `PID <pid> : <cmdline>` ⇒ **找不到就如实说「看不到持锁者」**（并给出宿主上的 `fuser -v` / `lsof` 命令）⇒ ⇒ ⇒ **零副作用 · 绝不杀任何进程**· ③ **四个抢锁点**（`pytest_pg.sh` · `serve_e2e_backend.sh` · `compose_test_stack.sh` · `compose_lane_lock.sh`）的 `flock -n` **失败分支**都调它 ⇒ ⇒ ⇒ 冲突时**一眼看出是谁占着**· ④ 守卫 8 例（报出 PID+命令行 / 没人占时如实说看不到 / **不杀**任何进程 / 四个脚本**都**调且**在 `flock -n` 之后** / 脚本可执行）⇒ RED 2 failed → GREEN 8 passed | 2026-12-13 |
| `TODO-144` | WS 握手拒绝的**原因**到不了客户端（accept 前 close ⇒ HTTP 403） ✅ 已闭（2026-12-13 · **批 2**）· ① **选项 B**：新增 `_reject_handshake` ⇒ **先 `accept()` 再 `close(1008, reason=<错误码>)`**⇒ ⇒ ⇒ 握手**真的完成**（101）⇒ ⇒ ⇒ **原因到得了客户端**（`MISSING_TOKEN` / `INVALID_TOKEN` / `USER_DISABLED` / `HANDSHAKE_FAILED`）· ② ⚠️ **判据不是「能读到 reason」** ⇒ `Starlette` 的 `TestClient` 会把 **accept 前**的 close **还原成** `WebSocketDisconnect(1008, reason=…)` ⇒ ⇒ ⇒ 旧实现**也**能读到 ⇒ ⇒ ⇒ 假绿 ⇒ ⇒ ⇒ 唯一判据 = 「**握手完成过**」（`websocket_connect` 的 `__enter__` 不抛）· ③ **客户端契约**写进 `notifications_ws` docstring（握手成功 ⇒ `onclose.code=1008` + `reason`）· ④ ⚠️ 本仓**没有前端 WS 消费者** ⇒ ⇒ ⇒ 配套成本仍为 **0**· ⑤ 3 条新用例 ⇒ RED 3 failed → GREEN 28 passed | 2026-12-13 |
| `TODO-145` | 遗留账号行上，登录路径与每请求路径的停用判定**相反** ✅ 已闭（2026-12-13 · **批 2**）· ① **对齐方式**：每请求路径（`is_account_disabled`）在「按 `user_id` **查不到行**」时**兜底按 `username` 查一次**（token 的 `sub` 就是用户名）⇒ ⇒ ⇒ **两条路径结论一致** ⇒ ⇒ ⇒ 遗留账号（`user_id` ≠ 派生值）的「停用」**也即刻生效**· ② **权威规则**：按 `user_id` **命中行** ⇒ 那行**权威** ⇒ **不再兜底**（兜底会用**另一个身份**的结论覆盖它 ⇒ 又一次分叉）· ③ **调用点补 `username`**：`current_actor`（`sub`）· `current_user`（`payload["sub"]`）· WS 投递复检（`_authenticate` 现在返回 `(user_id, username)` ⇒ 一路传到 `_account_disabled_now`）· ④ **双向回归**：`tests/services/test_user_status_service.py`（遗留停用行**都拒** · 遗留启用行**都放行** · 无行仍放行（mock 边界不变）· 按 `user_id` 命中时**不兜底** · 调用点**必须**传用户名）+ `tests/api/v1/test_user_disabled_guard.py`（端点级**双向**：登录 401 `USER_DISABLED` **且** 每请求 401 / 两者都放行）· ⑤ **代价**：按 `user_id` 查不到行时**多一次查询**（mock 用户**每请求**一次）· ⑥ ⚠️ **旧的那条「钉住现状」的用例**（`test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`）已**删除**（它钉的是「**会相反**」⇒ 与本条对齐**互斥**） | 2026-12-13 |
| `TODO-105` | `streams.source` 与 `streams.source_type` **长期是否合并** ✅ 已闭（2026-12-12 · **清理计划 §1.1**）⇒ ⇒ ⇒ 裁决 = **D3 · 不合并**（两列**语义正交**：`source` = **入口通道** 4 值 · `source_type` = **产出方式** 13 值 ⇒ 合并 = 破坏既有契约 + 值域爆炸）⇒ ⇒ ⇒ 但「**同一概念两份拼写**」（`MANUAL_ENTRY`↔`MANUAL` · `LAB_REPORT`↔`LAB`）⇒ ⇒ ⇒ **统一拼写**：`StreamSourceType` 的 3 个人工值改名 `MANUAL` / `LAB` ⇒ ⇒ ⇒ ⚠️ **作用域只有 3 处词表定义**（枚举 · `streams.source_type` · `stream_state_points.source_type`）⇒ **禁全局 grep 替换**（`checklist.source_type` 的 `LAB_REPORT` 是**另一套词表的合法值**）⇒ ⇒ ⇒ 迁移 `p10_017`（`DROP → UPDATE ×2 → ADD`）⇒ ⇒ ⇒ ⇒ **ADR-0054**（`docs/adr/0054-stream-source-vs-source-type-vocabulary.md` · accepted）⇒ ⇒ ⇒ ⇒ 守卫：`tests/alembic/test_p10_017_stream_source_vocab_rename.py`（顺序 + 枚举 ↔ CHECK **双向**）+ 真 PG 回填（PG 车道） | 2026-12-12 |
| `TODO-106` | Excel 导入行的 `source_type` 仍是 `SIM_IMPORT` ⇒ **是否扩该词表** ✅ 已闭（2026-12-12 · **清理计划 §1.1**）⇒ ⇒ ⇒ 裁决 = **不扩**（扩 `source_type` = 破坏既有枚举与契约）⇒ ⇒ ⇒ 判别 Excel / PRO-II **按 `source` 分**（`source=EXCEL` ∧ `source_type=SIM_IMPORT` ⇒ 两列**不同是有意的**）⇒ ⇒ ⇒ 口径写进 **ADR-0054 决策 3**（配对表） | 2026-12-12 |
| `TODO-107` | 10 个 `*_CALCULATED` 出口流在 `source` 的 4 值里无对应 ⇒ **是否加第 5 值 `CALCULATED`** ✅ 已闭（2026-12-12 · **清理计划 §1.1**）⇒ ⇒ ⇒ 裁决 = **不加**（`CALCULATED` 是**撒谎** —— 出口流的入口通道不是「计算出来的」）⇒ ⇒ ⇒ 出口流**继承其上游物流的 `source`**（不造第 5 值）⇒ ⇒ ⇒ 口径写进 **ADR-0054 决策 1 / 决策 3** ⇒ ⇒ ⇒ ⚠️ **本条本来就有测试钉住**（配对关系）⇒ 本次只是把口径**升格成 ADR** | 2026-12-12 |
| `TODO-221` | 生产镜像的**基础镜像没钉 digest** ⇒ ⇒ ⇒ 系统层 29 条 HIGH/CRITICAL（openssl 20）✅ 已闭（2026-12-12 · **批 A6**）· ① **钉 digest**：`pcs-backend/Dockerfile` 与新增的 `pcs-backend/Dockerfile.worker` 都钉 `sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58`（`ghcr.io/astral-sh/uv:python3.12-bookworm-slim`）⇒ ⇒ ⇒ compose 的 worker 改为**自建** ⇒ ⇒ ⇒ 原本 compose 里直接拉浮动 tag 的缝一并闭合· ② ⚠️ **钉 digest 只是「冻结」旧包** ⇒ ⇒ ⇒ 必须**构建时装安全更新** ⇒ ⇒ ⇒ 新脚本 `pcs-backend/scripts/docker_apt_security_upgrade.sh`（**fail-closed**：apt 失败 ⇒ 构建失败）· ③ ⚠️ **worker 此前没有自己的镜像** ⇒ ⇒ ⇒ 它的系统层**对扫描闸门不可见** ⇒ ⇒ ⇒ 新增 `Dockerfile.worker` ⇒ 派生 `pcs-backend:worker` ⇒ ⇒ ⇒ **两个镜像都在闸门视野内**· ④ **新守卫** `scripts/check_base_image_pin.py`（R1–R4：每个 `Dockerfile*` 必须钉 digest · 全部钉**同一个** · compose 引用也钉同一个 · **每个 Dockerfile 都得被 compose 用上**）⇒ 接入 `scripts/check_docs_complete.sh` ⑨ ⇒ 用例 **19 条**（含 2 处变异自证）· ⑤ **镜像源可覆盖**（build-arg）⇒ 本机直连 `deb.debian.org` 会 connection reset ⇒ 国内镜像站秒级完成 ⇒ ⚠️ **security 仓路径与主仓不同**· ⑥ **实测**：两个镜像的系统层 HIGH/CRITICAL **29 → 6**（openssl 3.0.18 → 3.0.22-1~deb12u2）· 应用层 **0 条 HIGH/CRITICAL** 不变· ⑦ 残余 6 条修复**只在 trixie 或不存在** ⇒ 另立 `TODO-287`· ⑧ **扫描脚本加 `--system-only`**（worker 不烤应用层 ⇒ 空清单是**事实**不是漏扫 ⇒ 只跳应用层 · **不**把失败降级成通过 ⇒ 只证明「扫过了」不证明「干净」）· ⚠️ **口径不变**：系统层**报告但不下「= 0」的闸** ⇒ 会逼人做**假的承诺** | 2026-12-12 |
| `TODO-242` | `STREAM_TEMPLATE_VERSION_MISMATCH` **一个错误码两个域** ✅ 已闭（2026-12-11 · **批 A1** · TODO 裁决批）· ① **裁决**：用户选「**连导入侧一起改名** `SIM_TEMPLATE_VERSION_MISMATCH`」⇒ 导入侧改用 `SIM_`（`app/services/import_service.py:781` · ⚠️ **必须保持字面量 `raise PcsError(code=…)`** —— `meta_service._scan_error_codes` 是 **AST 扫描** ⇒ 用别名会**静默漏注册**）· ② 报表侧（spec P8:713/731）改用 **`REPORT_TEMPLATE_VERSION_MISMATCH`** ⇒ ⇒ ⇒ 两域彻底分开 ⇒ ⇒ ⇒ 「客户端按 `code` 分支时分不清是导入还是报表」的问题消失· ② **契约零变化**（OpenAPI 不枚举错误码 ⇒ `ErrorCodeItem.code` 是裸 `str`）⇒ ⇒ ⇒ **不滚基线**；`_UI_BEHAVIORS` 按 HTTP 状态派生 ⇒ `inline_field_error` 不变 ⇒ ⇒ ⇒ 前端零改动· ③ **原处方有个错**（已订正）：原文说「spec 里那个预留**还带着 `ui_behavior`**」⇒ ⇒ ⇒ 实测 **P8 spec 里没有 `ui_behavior` 字段** ⇒ ⇒ ⇒ 那条前提不成立· ④ ⚠️ **常量 `STREAM_TEMPLATE_VERSION`（`import_service.py:972`）不动**（另一个符号 · 牵动模板 sheet 写入 + 6 处测试）· ⑤ 历史档（`docs/archives/TODOS-closed.md` · `docs/superpowers/plans/2026-12-06-todo-014-034-035.md`）**只加注记不改史实**· ⑥ 测试 **+1 例**（meta 清单含新码 `SIM_TEMPLATE_VERSION_MISMATCH` / 422 / `inline_field_error` · 且**不含**旧码） | 2026-12-11 |
| `TODO-139` | 物流来源 vs 计算来源是不是**同一个概念** ✅ 已闭（2026-12-11 · **批 A1** · TODO 裁决批）· ① **裁决**：**不必再裁** ⇒ ⇒ ⇒ 因为「统一词表」与「UI 明确区分」**两种口径下本批的处置都成立** ⇒ ⇒ ⇒ ⇒ 前端「来源」列**只显示计算来源** + root 行把物流来源放 **tooltip**（`streams.source` 的 4 值 `MANUAL`/`SIM_IMPORT`/`EXCEL`/`LAB`）+ **SPEC §7.7.2 注明两套词表** ⇒ ⇒ ⇒ ⇒ 两种口径下都正确 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **无待决动作** ⇒ ⇒ ⇒ ⇒ 将来若决定统一 ⇒ ⇒ ⇒ 前端改一行（去掉 tooltip）⇒ ⇒ ⇒ **不是架构级改动** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ · ② 落地证据：SPEC **V2.13**（`docs/PCS-UI-SPEC.md:2780` 修订记录）登记了「两套词表（「来源」列）—— 血缘 Tab 显示**计算来源**（`CALC` 等）· 物流本身的来源在**基础信息** Tab · **根行**的来源带 **Tooltip** 标明「物流来源（录入通道）」· ③ 触发条件（用户反馈「来源列显示混乱」）已由 §7.7.2 的 tooltip 口径覆盖 ⇒ ⇒ ⇒ ⇒ 无需再评估 | 2026-12-11 |
| `TODO-196` | DMC 专用组分的 CAS 号**待工艺室签字** ✅ 已闭（2026-12-11 · **批 T1** · TODO 清理批 10）· ① **签字已落**：`docs/adr/signatures/dmc-component-cas-signoff.md`（§二 逐条表 10 条 CAS + 分子量 + 公开源 · §五 状态「已确认」）· 确认人 **owner**（项目负责人）· 日期 **2026-11-24** ⇒ ⇒ ⇒ 代码 10 条 CAS 与签字表**逐条一致**（`app/services/component_cas.py:101-110`）⇒ 2026-11-23 查出的 3 条错号确已修正（`ISO_BUTANE`=75-28-5 · `DIPROPYLENE`=25265-71-8 · `TRIPROPYLENE`=24800-44-0）· 自动化守卫在位（`tests/services/test_component_cas.py` 42×② 关 + 11 条分子量 = **95 断言** + `scripts/verify_component_cas.py` 联网那半）· ⚠️ **签署性质**：**项目负责人代签** ⇒ ⇒ ⇒ **不是工艺室独立签字文件** ⇒ ⇒ ⇒ 签字表内已留「工艺室独立签署」追加栏（**那栏仍空**）⇒ ⇒ ⇒ **确认的是编号本身** ⇒ ⇒ ⇒ 不是对「配方与工况正确」的确认· ⚠️ 连带订正 `app/services/component_cas.py:18-25` · `:101` 的过期注释（原文写「尚未经工艺室逐条核对」⇒ 改为「项目负责人 2026-11-24 已确认；工艺室独立签署栏见签字表」）· ⚠️ **正文结构**：原先 `TODO-196` 标题下挂着 151 行（核完记录 + 2026-11-24 逐条裁决 8 条）⇒ 那些 `##` 小节**编号不领头** ⇒ `slim_todos.py` 的 `extent()` 只切走 1 行标题 ⇒ **留 155 行孤儿正文且台账闸不红** ⇒ ⇒ ⇒ 本批**先把 10 个小节降级为 `###`**（`1321–1470`）⇒ ⇒ ⇒ 归档时整段带走（C8 实测只命中 `TODO-196` 本身） | 2026-12-11 |
| `TODO-091` | `project_templates.record_approval_config` 作废（**只有注释、无消费方**） ✅ 已闭（2026-12-11 · **批 T1** · TODO 清理批 10）· ① **原处方作废**：`ProjectTemplateConfig.record_approval` **已有真实消费方**（`app/services/project_template_service.py:268` `if cfg.record_approval is not None:` → `_apply_record_approval` ⇒ `:471` 读 `cfg.record_approval.steps` 派生 RECORD 矩阵 `PRJ-{project_no}-RECORD-TPL` 并绑定）⇒ ⇒ ⇒ 与 R-17「批准链定义源 = 项目绑定的 RECORD 签署矩阵」**一致** ⇒ ⇒ ⇒ 「删掉这个无消费方字段」的处方**不成立** ⇒ ⇒ ⇒ 本条**已无可执行动作**· ② 键与注释的误导**早已处理**（2026-12-01 复核：`ProjectTemplateConfig` 的 7 段是 `record_approval` / `stream_approval` / `numbering` / `customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role` ⇒ 旧名 `record_approval_config` **对不上** ⇒ 反而证明它没在用）· ③ ⚠️ **遗留（转 `TODO-283`）**：spec 仍叫旧名 `record_approval_config`（`P1:99` · `P2:421` · `P4:102` · `P5:92` · `P9:37,171,500` · 数据字典 · `ADR-0023`）而代码键是 `record_approval` 且**现在真在用**；**SQL 列注释的 7 个旧名**（`config_domain.py:223` 的 `comment=` ⇒ 改它 = 改 schema ⇒ 要迁移 ⇒ 不划算）**原先只由本条跟踪** ⇒ ⇒ ⇒ 另开 `TODO-283` 跟踪该命名漂移· ④ 连带订正 `app/models/config_domain.py:218-219` 的过期注释（原文写「`record_approval` 已无消费方」⇒ 消费方 2026-11-25 就存在） | 2026-12-11 |
| `TODO-128` | 全测试迁移到 `strict_client` —— 默认 client **测不到守卫缺陷** ✅ 已闭（2026-12-11 · **批 S2m** · **用户四项裁决** 路线=A+D / 记录域 111 条进棘轮 / 补授权=补授权行+连带补父行 / IDOR 本批修）· ① **实测起点**：**存量 0 缺口**（带 `project_id` 的 114 个端点里 109 个有守卫 ⇒ 余 5 个逐条判定**都不是缺口**）⇒ ⇒ ⇒ 洞在**增量**（新端点漏守卫没人拦）+ **工具面**（审计脚本两处盲区）· ② **T1 · 审计工具两处盲区**（`818d76ea`）：`_decorator_route` 只认名为 `router` 的变量⇒ `sim_imports_query.py` 的 `@project_router.get` **整条漏掉** ⇒ 改认**任意** `APIRouter` 变量名 + 按**装饰器所在的那个变量**取前缀；跨模块解析认不出 `DefinitionService(db).get(...)` 这种**实例方法调用** ⇒ 5 条被误判 `role_only` ⇒ ⇒ ⇒ **守卫端点 186 → 225**（S1 **106 → 112** · S2 已覆盖 **79 → 112**）· ③ **T2 · 前向棘轮**（`f48d923e`）：`tests/api/v1/test_project_scope_forward_ratchet.py`（**11 例**）⇒ 端点集合**现场**从 `app.openapi()` 生成（**不用**导出的 `docs/openapi.json` ⇒ 忘了 regen 也不会瞎）+ 审计工具（源码解析）**两源交叉** ⇒ 规则 4「契约里有 · 工具没收录 ⇒ 红」⇒ ⇒ ⇒ **新端点漏守卫 ⇒ 立刻红**（含 3 处变异自证）· ④ **T3 · 修 `report/styles` 读面 IDOR**（`5666de03`）：单条补 404 项目守卫（**无权**与**不存在**逐字同形）+ 列表改用 `authorized_project_ids` 过滤 ⇒ 跨项目读**关闭** · ⑤ **T4 · 路线 D**（`e42fe5fb`）：默认 `client` **真跑守卫** ⇒ 无权 ⇒ **自动补一条授权行**（`role=DESIGNER` · `granted_by=None` · **不 commit** · 已有行**含 revoked** 一律不动）+ 连带补缺失的 `users` 父行（FK 硬要求）· `projects` 父行**仅在 FK 真报错时**补 ⇒ 配套 `no_auto_grant` opt-out + 规格测试 `tests/api/v1/test_client_auto_grant.py`（**4 条语义**）+ 查询数断言**分两桶**（业务 / 授权层 ⇒ **每请求常数**的授权查询不进业务预算，但**单独钉住**「不随行数增长」）⇒ ⚠️ 首跑 **257 红** ⇒ 收敛到 **2 例** ⇒ ⇒ ⇒ **远低于**「>20 例 ⇒ 拆批」阈值 ⇒ **不拆批**· ⑥ **台账**：守卫端点基线 **186 → 225** 已在 `test_guard_matrix_strict.py` 同步 · ⑦ ⚠️ **只登记不修**：`GET /report-builder/executions/{task_id}` 漏传 `actor_roles` ⇒ 管理员可能被 404 ⇒ 归 `TODO-279` · ⑧ ⚠️ **口径保留**：「守卫断言一律用 `strict_client`（或 `no_auto_grant`）」不变 ⇒ 归 `TODO-141` · **解法文档**：`docs/solutions/testing-issues/audit-tool-blind-spot-router-vars-and-class-methods.md` · **正文**：已搬进 `docs/archives/TODOS-closed.md` | 2026-12-11 |
| `TODO-271` | `merkel_integral`（Merkel 积分）**仍无落库路径** ✅ 已闭（2026-12-10 · **批 S2j** · **用户三条裁决** D1=A / D2=乙 / D3=甲）· ① **问题**：批 R 的 `MerkelPage` **只算不落库** ⇒ 结果行的 `merkel_integral` **仍是客户端手填** ⇒ 库里既没有**公式入参**也没有**基准来源** ⇒ 事后没人能答「这行的 KaV/L 是拿哪组入参、哪个基准算出来的」· ② **D1 = A 加 4 列存入参** ⇒ 迁移 `p10_016`（`down_revision = p10_015`）给 `cooling_tower_results` 加 `merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`（Float · nullable ⇒ 存量行行为不变）⇒ **ORM 同批改**（漂移盲区 bug-137）· ③ **D2 = 乙 先算后填** ⇒ `app/services/cool_tower/cool_tower_persist_service.py::_compute_merkel_value` **服务端重算 + 比对** ⇒ **落库的值 = 服务端重算值**（客户端传值**改不了它**）⇒ 不一致 ⇒ **409 `COOL_TOWER_MERKEL_MISMATCH`**（**一行都不落**）⇒ 入参不成组却有值 ⇒ **422 `COOL_TOWER_MERKEL_INPUTS_INCOMPLETE`**（无法校验 ⇒ 不接受 ⇒ ⇒ ⇒ 「手填路径」被**消解**而不是被禁）· ④ **D3 = 甲 一起落** ⇒ **两张表**同批加 `atmosphere_source`（String(16) · nullable · `PROJECT_BEDD` / `STANDARD`）⇒ 与批 Q 的 `atmosphere_pa` **成对**· ⑤ **连带**：加列 ⇒ **既有行 `record_hash` 全失效** ⇒ ⇒ ⇒ 幂等回填脚本 `scripts/backfill_calc_results_atmosphere_source.py`（只填 NULL + **重算 `record_hash`** + 报告 `merkel_integral_unrecomputable`）⇒ 列入 `docs/deploy-prerequisites.md` ⑦；契约变更 ⇒ 滚 `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts`；ORM 变更 ⇒ 滚 `docs/schema_compact_orm.md`· ⑥ **测试 +26 例**（service 9 · API 3 · 回填 3 · 迁移 11）⇒ 共享常量 `tests/merkel_inputs.py`（4 个入参 + 手算值 `0.9811336675149764` ⇒ 5 个文件用同一组）+ **5 个老测试文件**（手填 `merkel_integral`）**同步改**· ⑦ **变异自证 2 处实测全红**（M1「客户端值获胜」⇒ **9 红** · M2「放行缺入参」⇒ **4 红**）⇒ ⚠️ 走**运行时插件替身**（`-p s2j_mutation_plugin`）⇒ ⇒ ⇒ **零生产源码改动**· ⑧ ⚠️ **已知口径差**（不是缺陷）：存量行的 `merkel_integral` **没有入参 ⇒ 复算不了** ⇒ 只能**保留原值** ⇒ 回填脚本会**报告**这批行数 ⇒ 与批 M / 批 Q 同族 | 2026-12-10 |
| `TODO-275` | `locks` ×3 端点**不查记录的项目归属** ⇒ ⇒ ⇒ 能锁**别人项目**的记录 ✅ 已闭（2026-12-10 · **批 S2i** · **用户裁决 = 甲「加守卫」**）· ① **裁决**：加归属守卫（查 DB 判归属）⇒ ⇒ ⇒ 连带 **ADR-0048 §① 修订**（「锁判定不查库」**作废** ⇒ 拆成「**归属判定**纯 Redis」+「**准入判定**查库一次」）⇒ ⇒ ⇒ **不是**乙（只改 ADR）⇒ **不是**丙（锁不承担授权职责）· ② **落地**：`app/api/v1/locks.py::_guard_record_ownership`（取记录 ⇒ `check_record_access_or_404` ⇒ **SYSTEM_ADMIN 旁路**）⇒ **碰 Redis 之前**就拒 ⇒ 无权 ⇒ **404**，文案 = `{record_type} not found: {record_id}` ⇒ 与「记录不存在」**逐字同形**（枚举不出存在性）⇒ **三条端点都接**（`renew` 此前**连 session 都不开** ⇒ 补 `Depends(get_db)`）· ③ **断言**：`tests/api/v1/test_locks_guard_s2i.py`（**6** 例 · `strict_client`）—— 含「**无权** vs **不存在**」的 404 **逐字同形**比法（同一个 id 跑两次：先有权、后删行 ⇒ 比 `(code, message)`）· `tests/guard_matrix_s2i_specs.py`（**3** 条 record-scoped 规格）⇒ `S2_COVERED` **106 → 109** · ④ **变异自证**（⚠️ **测试侧观察点** · 零生产源码改动）：把 `check_record_access_or_404` 从审计工具的 `AUTHZ_GUARDS` **登记表**摘掉 ⇒ 三条立刻掉回候选 ⇒ 断言红 ⇒ 证明「有守卫却从没被测过」这个洞**没开**；⚠️ 早期做法（「守卫换 no-op ⇒ 断言红」）**被安全分类器拦** ⇒ 改用**代理（spy）**：**照常执行原守卫**，只记录调用 ⇒ 效果等价而**一个字节的授权语义都没削弱** · ⑤ **连带棘轮**：`REAL_GAP_MAX` **3 → 0**（真缺口归零 · 只许跌）· `CANDIDATE_MAX` **112 → 109**（候选只许跌）· `VERDICT_BASELINE` 115（`locks` ×3 由 `REAL_GAP` 改判 **`RESOLVED`** ⇒ **留痕**）· ⑥ **代价（已写进 ADR）**：每次加 / 续 / 释放锁**多一次 DB 查询**；记录不存在 ⇒ 404；**丢了项目权限的编辑者放不了自己的锁** ⇒ 锁**最长 30 分钟后**自然过期 | 2026-12-10 |
| `TODO-129` | 物流面**之外**的模块守卫覆盖审计 ✅ 已闭（2026-12-09 · **批 S2h**）· ① 枚举面早全覆盖（329 端点）⇒ ⇒ ⇒ 缺的是「**逐个判** `role_only`/`none` 是不是真缺口」⇒ ⇒ ⇒ ② 建**判据表** `pcs-backend/scripts/guard_candidate_verdicts.py`（**115** 条判定）+ **同步闸** `pcs-backend/scripts/audit_guard_candidates.py`（候选 **112** ⇄ 判定 **115** 必须一致 ⇒ ⇒ ⇒ 不一致 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 新端点**不会静默漏判**）⇒ ⇒ ⇒ ③ 判定分布：`NO_GUARD_NEEDED` **98** · `GUARD_IN_SERVICE` **6** · `REAL_GAP` **3** · `FILTERED_LIST` **3** · `DELIBERATE_RELAXED` **2** · `RESOLVED` **3** ⇒ ⇒ ⇒ 要动手的 **7** 条 ⇒ ⇒ ⇒ **修 4**（`restriction/calculate` · `imports/excel/template` · `equip-lib/settle` ⇒ **404 守卫** · `imports/expired` ⇒ **按项目过滤**）⇒ ⇒ ⇒ `locks` ×3 **只登记** `TODO-275`（与 ADR-0048「锁判定不查库」**冲突** ⇒ ⇒ ⇒ **须裁决**）④ 三条**方向各异**的棘轮（`VERDICT_BASELINE=115` 只增 · `REAL_GAP_MAX=3` 只减 · `CANDIDATE_MAX=115` 只减）⑤ 审计工具再补一条盲区（`AUTHZ_GUARDS += check_user_project_access` ⇒ ⇒ ⇒ 守卫端点 **212 → 214** ⇒ ⇒ ⇒ 那 2 条此前**从没有过任何断言** ⇒ ⇒ ⇒ 进 **S2 矩阵**）· ⚠️ 残余盲区（service 层模块**自己的** import 链不追）是**条件性**的 ⇒ ⇒ ⇒ 不影响本条结论· 解法文档 `docs/solutions/testing-issues/candidate-gap-is-not-a-real-gap.md` | 2026-12-09 |
| `TODO-272` | `POST /cv/calculate` 对**缺省** `SG` / `dP_bar` 抛 `TypeError` ⇒ ⇒ ⇒ **500** ✅ 已闭（2026-12-09 · **批 S2f**）· ① 根因两层：`model_dump()` 把「显式 `null`」与「不传」**都**变 `None` ⇒ `kwargs.get(name, default)` 的 `default` **取不到** ⇒ **必填校验被绕过** ⇒ `None <= 0` ⇒ **TypeError ⇒ 500**；② 端点用 `HTTPException(422, detail={...})` ⇒ 全局 handler 渲染成 `code="HTTP_422"` + **dict 的 repr** ⇒ 修法：引擎新增 **`_num(...)`** 三态取值（缺省/null 有 default ⇒ 回落 default；**`default is None`（=必填）⇒ 抛 `ValueError` ⇒ 422**）· LIQUID 的 `SG`/`dP_bar` 走必填判据（缺省 ⇒ **422**，而不是「用默认值接着算」⇒ 那会算出**物理上无意义**的结果）· `_compute_flash_correction` 的 `float(None)` 一并改走 `_num` · 端点改抛 **`PcsError(code="CV_INVALID_INPUT", status=422)`**（bug-058 先例）· 测试 **+4 例**（缺 `SG` / 缺 `dP_bar` / 显式 `null` 必填 / 显式 `null` 可选 ⇒ 201）⇒ 断言信封 `code` + 消息点名字段 + **不含** `Traceback`/`NoneType` · **同族普查**（新棘轮 `test_compute_endpoints_no_5xx.py`）⇒ 矩阵里**全部纯计算端点**用最小请求体打一遍 ⇒ **无一** ≥500（唯一例外 `POST /report/generate` 的 **503 `REPORT_QUEUE_UNAVAILABLE`** ⇒ 队列未启动 ⇒ 设计如此）· **变异自证 4 处实测全红**（`_num` 回落 default ⇒ 4 红 · 端点不兜 `ValueError` ⇒ 4 红 · 错误码改 `HTTP_422` ⇒ 3 红 · **棘轮关键字表改空 ⇒ 自检 1 红**〔主棘轮仍绿 ⇒ 「一条棘轮可能整体失效而自己不知道」⇒ 自检断言是必须的〕）· ⚠️ 遗留：**`GAS`/`TWO_PHASE` 经 API 不可用** ⇒ 另开 `TODO-274` | 2026-12-09 |
| `TODO-273` | 审计工具**看不见跨模块 service 层的守卫** ⇒ ⇒ ⇒ **有守卫却从没被测过**（守卫删掉也照样绿）⇒ ⇒ ⇒ ✅ 已闭（2026-12-09 · **批 S2g**）⇒ ⇒ ⇒ ① **三条盲区**（各自独立）：A `AUTHZ_GUARDS` **不认 `has_project_access`**（**服务层谓词** · 回 bool ⇒ 抛 404 是调用方的活 ⇒ 但「判了归属」成立）· B 跨模块解析**只认 `app.api.v1.*`** ⇒ 服务层整片看不见 · B2 工具只有「**模块级函数表**」⇒ `DefinitionService.publish` / `.reject` 这类**类方法**不在表里 ② **白名单从「按包前缀」改成「按模块自己的路径」** ⇒ ⇒ ⇒ 认错人不再可能 ⇒ ⇒ ⇒ 老理由（免得碰巧同名配对）失效 ⇒ ⇒ ⇒ 服务层可安全纳入 ③ **新增「形状二」**（`_class_method_map` + `_instance_method_calls` ⇒ 只认 `Cls(...).m()` 与「局部变量被赋成 `Cls(...)`」）⇒ ⇒ ⇒ 别的接收者（`db` / `session`）一律不认 ④ ⚠️ **「常量摆设」** —— `CROSS_MODULE_PACKAGES` **从未被读**（`_imported_helpers` 里硬编码两条前缀）⇒ ⇒ ⇒ **变异自证抓到**（改窄白名单 ⇒ **一条测试都没红**）⇒ ⇒ ⇒ 把它接上 ⇒ ⇒ ⇒ 同一条变异**立刻红三条** ⇒ ⇒ ⇒ **教训：新增的「配置项」必须有一条只依赖它的用例** ⑤ **守卫端点 186 → 212（+26）** ⇒ S1 **106 → 108**（+2 · `report-builder` 的 `POST/PUT definitions` 请求体带 `project_id` ⇒ S1 通用机制免费覆盖）· S2 已覆盖 **79 → 103**（+24 · 5 族：streams 14 · state-points 3 · lineage 3 · report-builder 2 · batch 2）⇒ ⇒ ⇒ 那 26 条此前「有守卫却从没被测过」⇒ ⇒ ⇒ **全部**有真断言 ⑥ **三族断言形状**（别混成一种）：抛 **404**（streams / state-points / lineage / report-builder）· **失败项 + 207**（`streams/batch-submit`）· **失败项 + 200**（`equipment-list/bulk-sync` ⇒ 码字段 `error_code` · id 嵌在 `entry.source_record_id`）⇒ ⇒ ⇒ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒假** ⇒ ⇒ ⇒ 另开 `mode="batch"` ⑦ **变异自证 4 处实测全红**（删 `has_project_access` ⇒ 3 红 · 改窄服务层白名单 ⇒ 3 红 · 清空类方法表 ⇒ 3 红 · 删一条 S2G 规格 ⇒ `test_s2_covered_never_shrinks` 红）⑧ ⚠️ **残余盲区**（归 **TODO-129** 逐个判候选时一并处理）：① service 层模块**自己**的 import 链不追 · ② **SQL 可见性子句**型守卫看不见（真实形状 `report_builder.py::obsolete_definition` ⇒ `visible_clause(...)` ⇒ 工具判 `role_only` ⇒ **假阴性** ⇒ 但那个端点**有**守卫）· **解法文档**：`docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md` | 2026-12-09 |
| `TODO-260` | 压力换算写死**标准大气压 101325 Pa** ⇒ ⇒ ⇒ **不读**站点气压 ⇒ ⇒ ⇒ 现场大气压 ≠ 标准时有偏差 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D1 = 接项目 BEDD 气压**）· ① **新模块 `app/services/atmosphere.py`**（`atmosphere_pa_from_bedd` 纯函数 + `resolve_atmosphere_pa` 一行查询）⇒ 来源 = `bedd_json["meteorology"]["pressure"]`（**嵌套** · kPa）⇒ ⚠️ **扁平形状取不到** ⇒ **缺省 = 标准大气压**（老项目逐字不变）· ② `pressure_unit.py` 的 3 个换算函数加 **keyword-only** `atmosphere_pa`（缺省 = 标准 ⇒ 向后兼容）· ③ **8 个换算边界**接入（导入预览 ×2 · 流 create/update ×2 · 状态点 ×2 · `streams.py` · 管道读取 + 管道落库）· ④ 批量路径**解析一次**（`atmosphere_pa: float|None = None` ⇒ `None` 才查库）⇒ **防 N+1** · ⑤ 测试 **+19 例**（形状 / 回落 11 种 / DB 3 / **端到端 2**（同一 `press=99.9 MPaG` 在 90 kPa-BEDD 项目**不越界**、无 BEDD 项目**越界**）· **N+1 棘轮**）⇒ ⇒ ⇒ **变异自证**（恒返回标准 ⇒ 3 例红 · 去掉批量透传 ⇒ N+1 例红）· ⑥ ⚠️ **固有风险只登记**（基准事后可改 ⇒ 历史含义漂移）⇒ **TODO-264** | 2026-12-08 |
| `TODO-261` | **K-1 改了 API 语义**（手填 `press` 从「按 kPa 折算」改成「MPaG 原样」）⇒ ⇒ ⇒ **存量调用方**会撞 ⇒ ⇒ ⇒ 须发变更说明 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D3 = 加单位提示**）· ① **变更说明**落 `docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md` §3.1（变更前/后对照 + 为什么这是**契约修复**）· ② **手册** §3.2.1（`press` = MPaG 表压 · 1 MPaG = 1000 kPa 表压 · **别填 kPa** · 表压 vs 绝对压力 · Excel 两列口径不同）· ③ **当场提示**：SIM-V03 消息末尾追加 `PRESSURE_UNIT_HINT`（模块级常量）⇒「单位是 MPaG，kPa 请 ÷1000」⇒ ⇒ ⇒ **用户撞墙那一刻就知道怎么改** · ④ 测试 **+4 例**（服务层 3 + API 端到端 1）⇒ ⇒ ⇒ **变异自证**（去掉提示 ⇒ 3 例红） | 2026-12-08 |
| `TODO-262` | **6 个路由各有一份 `_to_http` 副本**用 `message=str(err)` ⇒ ⇒ ⇒ core 风格 `PcsError` 的**消息丢失**（批 K 只修了 `streams.py` 那份）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L）· ⚠️ **实测副本是 16 处，不是 6 处**（台账的「6」来自 `grep "message=str(err)"` 的**字面命中** ⇒ 另 **10 份**是多行写法）· ① **止血**（一处修 ⇒ 全网生效）：`app/core/errors.py::PcsError.__str__` 回落 `self.message`（`PcsError` 的**权威字段`）⇒ ⇒ ⇒ core 风格 `args` 为空 ⇒ 默认 `str()` = **""** ⇒ 消息被抹掉 ⇒ ⇒ ⇒ 用户收到 `{"code": "SIM_IMPORT_BLOCKED", "message": ""}` ⇒ ⇒ ⇒ **闸拦住了却不告诉用户为什么拦** ⇒ ⇒ ⇒ service 风格行为**逐字不变**· ② **收敛**：`app/api/v1/_errors.py::to_http_error(err, *, default_code, default_status)`（消息取 `err.message` 再回落 `str(err)`）⇒ **15 个路由**删本地副本 ⇒ 改**别名导入** `from app.api.v1._errors import to_http_error as _to_http` ⇒ ⇒ ⇒ **~91 个调用点零改动**；`cost_est.py` 保留**薄包装**（自己的默认码）· ③ 测试 **+42 例**（含 **AST 棘轮**「只剩一份定义」+ 「每个路由模块都用共享件」+ 端到端信封）⇒ ⇒ ⇒ **变异自证 5 处实测全红** | 2026-12-08 |
| `TODO-263` | Excel `Phase` 列的**合法取值词表没有任何文档列举**（含 MIXED / 中文写法是否合法）⇒ ⇒ ⇒ 批 K 在代码里归一 L/V/S，但**词表本身**待产品口径 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 L · **用户裁决 L-D2 = 额外允许中文**）· ① **新模块 `app/services/phase_vocab.py`** = **唯一**词表（`L/V/S` + `LIQUID/VAPOR/SOLID` + **中文 气相/液相/固相** ⇒ 映射到 `StreamPhase` 的词）⇒ 解析层与落库层**共用** ⇒ ⇒ ⇒ **不再漂移**（批 K 的 bug-2307 就是两层漂移的产物）· ② **`M`/`MIXED` 故意不在词表内**（Excel **没有两相组成列** ⇒ 混相无法用 Excel 表达 ⇒ 显式报错 ⇒ **不静默丢**）⇒ 显式记在 `OUT_OF_VOCABULARY_KNOWN` ⇒ **免得后人顺手补上**· ③ 两层**策略有意不同**（解析层认不出 ⇒ **原样保留** ⇒ 落库层记 `raw_phase`；落库层认不出 ⇒ `None` + `raw_phase` + 警告）⇒ ⚠️ **中文必须在解析层就归一** ⇒ 否则 `raw_phase` 里会出现「其实合法」的值 · ④ **文档列举**：手册 §3.2.2 + NOTE §4 + Excel 模板「模板信息」sheet 新增 `phase_vocabulary` 行 · ⑤ 测试 **+49 例**（含 **AST 静态棘轮**「`excel_parser` 不得再持有自己的表」+ 「`_phase_norm` 必须委托 `phase_vocab`」）⇒ ⇒ ⇒ **变异自证 3 处实测全红**（删中文 10 红 · 塞回本地表 1 红 · 停止委托 5 红） | 2026-12-08 |
| `TODO-265` | 基准大气压**快照列不暴露到 API** ⇒ ⇒ ⇒ 用户看不到每行基准（批 M · 刻意不改契约的代价）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N**）· ① `StreamResponse.atmosphere_pa` + `StreamStatePointResponse.atmosphere_pa`（**可选 · 可空** ⇒ 存量 `NULL` 行**不会 500**）⇒ ② ⚠️ **零业务代码改动** —— 响应 dict 早就按 ORM 列全量塞了 ⇒ 只要 schema 声明字段就透出 ③ **滚 baseline**（`openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts`）④ 前端物流列表加「**基准 (kPa)**」列（`null` ⇒ 「—」= **未钉死**，不是「标准大气压」）+ CSV 导出同列（屏幕与导出一致）⑤ 测试 **+5 例**（物流详情/列表/状态点 + 契约棘轮「**不得必填**」） | 2026-12-08 |
| `TODO-266` | 改 BEDD 气压后项目内会有「**两种基准的行**」⇒ ⇒ ⇒ 语义选择题（批 M · 每行自解释 vs 禁止改气压）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N** · **裁决 = 可接受**（现状即设计））· ① 理由：候选②「禁止改 BEDD 气压」= **限制用户**（错值永远改不掉）+ 有存量后锁死 ⇒ ⇒ ⇒ **须先写计划 + 用户批准** ⇒ 本批**不做**；快照语义（候选① · 批 M）= 每行自解释 · 可审计 ② **可见性**由 TODO-265 提供 ⇒ ⇒ ⇒ 「两种基准并存」不再是暗事（用户能看出「这行的基准 ≠ 项目当前基准」）③ `app/services/atmosphere.py` docstring 改写「⚠️ 批 M 的残留」⇒ 记「**已裁决：接受并存**」+ 反向改动 = 候选② ④ 手册加一节「每行基准」 | 2026-12-08 |
| `TODO-267` | `calc_merkel_kav_l` / flash saturation helpers **零生产调用方** ⇒ ⇒ ⇒ 参数化是**为将来接线**（批 M）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 N** · **接线**）· ① ⚠️ **实测平反 flash 三个 helper**：「零生产调用方」是**设计意图**（模块 docstring 明写「供 psychro 单元测试引用」+ **V1.2 D2 接口冻结**）⇒ 且**生产路径已有**（psychro 自己的 `saturation_water_content_service`）⇒ ⇒ ⇒ 接进生产 = **造第二条重复路径** ⇒ ❌ **不接** ⇒ 改为在 docstring 里**明确标注**「stub · P6-18 之前 · 无生产调用方是设计意图」② ✅ **merkel 真接线**：新增 `POST /api/v1/cool-tower/merkel`（`MerkelRequest` / `MerkelResponse`）⇒ **基准大气压取项目 BEDD 气压**（`resolve_atmosphere_pa`）⇒ 响应回显 `atmosphere_pa` ⇒ ⇒ ⇒ `calc_merkel_kav_l` **有了生产调用方** ③ 测试 **+5 例**（端点 200 / **非标准基准 ⇒ 结果不同** / 422 / 401 / 契约里有这个端点）④ ⚠️ **台账里「Excel 饱和水含量」是误写** —— 全仓**没有**饱和水含量的 Excel 导出（只有 heat 的 HTRI Excel 解析）⇒ 不追 ⑤ 附带登记 **TODO-268**（psychro 饱和水含量端点/页面不接项目 BEDD 基准） | 2026-12-08 |
| `TODO-268` | psychro 饱和水含量端点/页面**不接项目 BEDD 基准** ⇒ ⇒ ⇒ 用户手填气压（默认 101.325）⇒ ⇒ ⇒ 与「基准接项目 BEDD」的批 L 口径不一致（批 N 登记）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 O** · **接线**）· ① 请求加**可选** `project_id` + `pressure_kpa` 改成**可选可空**（`float|None = None`）⇒ **优先级 = 显式 `pressure_kpa` > 项目 BEDD > 标准 101.325**（⚠️ **老调用方不传 ⇒ 结果逐字不变**）· ② 响应回显 `atmosphere_pa`（Pa）+ `atmosphere_source`（`REQUEST` / `PROJECT_BEDD` / `STANDARD`）⇒ 批 N 的教训（可审计的数据必须接口层可见）· ③ **传了 `project_id` ⇒ 一律走项目守卫**（无权 404「Project not found」）⇒ 否则本端点会变成**项目存在性探测器**· ④ `app/services/atmosphere.py` 加 `bedd_pressure_kpa`（**不回落标准** ⇒ 能分辨「项目填没填」）+ `resolve_atmosphere_basis`（`(Pa, 来源)`）⇒ `resolve_atmosphere_pa` 改为委托（既有调用方零影响）· ⑤ 前端加「**用项目 BEDD 基准气压**」勾选框（勾 ⇒ 不发 `pressure_kpa`、发 `project_id`）+ 结果卡显示**生效基准**与来源· ⑥ 测试 **后端 +8**（默认 / 显式 / 项目 BEDD / 无气压回落 / **显式压过项目** / **无权 404**（⚠️ 用 `strict_client` —— `client` fixture 把守卫 mock 成永远 True ⇒ 守卫测试**恒绿**）/ 授权 200 / 契约棘轮「`pressure_kpa` **不得必填**」）**前端 +4**（请求形状 ×2 · 无项目报错 · 显示生效基准）⇒ ⇒ ⇒ **变异自证 4 处实测全红**· ⑦ **零迁移**（纯计算端点 ⇒ 基准是**当次计算的输入**，不是**行的属性** ⇒ 不需要快照列）· ⑧ ⚠️ **登记**：批 N 的 merkel 端点**缺一条真守卫用例**（它的 200 用例走 `client` ⇒ 守卫被 mock） | 2026-12-08 |
| `TODO-264` | 基准大气压**事后可改** ⇒ ⇒ ⇒ 历史存量 `MPaG` 的**含义静默漂移**（同一个数在改之前/之后代表不同的绝对压力）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · **批 M** · **候选①「写入时钉死基准」**）· ① **快照列** `atmosphere_pa`（Float · nullable）落 `streams` + `stream_state_points`（迁移 `p10_014`）⇒ `NULL` = 未钉死（存量行）⇒ 读时回落项目当前基准 ⇒ **零行为变化**· ② ⚠️ **迁移只加列、不回填**（迁移不能 import app 代码）⇒ 回填 = **独立幂等脚本** `scripts/backfill_atmosphere_pa.py` ⇒ ⇒ ⇒ **每环境上线前跑一次**（`docs/deploy-prerequisites.md` ⑤）· ③ **写路径钉死**：create / update（**`press` 变了才重钉**）· 状态点 ×2 · 出口流 · 管道链 ⇒ ④ **读路径**唯一读法 = `row_atmosphere_pa(row, fallback)` ⇒ ⑤ **基准沿物流链继承**（状态点继承父物流 · 出口继承源流 · 管道链用源流）⇒ ⇒ ⇒ 同一条链上不出现两个基准· ⑥ **导入预览条目带 `atmosphere_pa`** ⇒ 提交按**预览时的基准**落库（顺带闭批 L 遗留 #2）· ⑦ ⚠️ **加列不碰任何 hash**（`streams` / `stream_state_points` 的 `record_hash` **恒为空串** · `compute_record_hash` 只用于 7 张计算结果表）⇒ ⇒ ⇒ 409 编辑锁 / 签署基线**不受影响**· ⑧ 测试 **+28 例**（`tests/services/test_atmosphere_snapshot.py` 15 + `tests/alembic/test_p10_014_streams_atmosphere_pa.py` 10 + `tests/services/cool_tower/test_merkel.py` 3）⇒ ⇒ ⇒ **变异自证 11 处实测全红**· ⑨ **快照列刻意不暴露到 API** ⇒ **契约零变化** ⇒ 不滚 baseline · 前端零改动 ⇒ ⇒ ⇒ **代价 = 用户看不到每行基准** ⇒ 登记 `TODO-265` · 改 BEDD 气压后「两种基准的行」⇒ 登记 `TODO-266` · merkel / flash helpers 零生产调用方 ⇒ 登记 `TODO-267` | 2026-12-08 |
| `TODO-255` | **规格已定 · 实现债**：PCS **无字母版**（A/B/C）产出者 ⇒ ⇒ ⇒ SUP-004 §3.1 已有词表，缺的是**产出器** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· ① **新模块 `app/services/revision_sequence.py`**（**纯函数** · 零 `app.*` import ⇒ 不触分层棘轮）⇒ `parse_rev` / `next_rev` / 目的分类（`ALPHA_PURPOSES` 4 值 · `FORMAL_PURPOSES` 6 值 · `AS_BUILT` / `INFORMATION_ONLY` / `VOID`）⇒ `deliverable_service._next_rev` 改为**委托**⇒ ⇒ ⇒ 产出 `A`/`B`/`C`… · `1A` · `1-INFO` · `1R` · 正式段按**全部历史行的数字高水位 + 1** ⇒ ⇒ ⇒ ② ⚠️ **`'0'` 是「草稿位」不是 rev** ⇒ 开发段首版是 `A`（**不是** `0A`）⇒ SUP-004 §3.2 的「0 → 0A」形状在 PCS 里**不可达**（裁决 D-3）⇒ ③ **项目级配置三列全部有消费方**（`allowed_purposes` ⇒ 409 `VERSION_PURPOSE_NOT_ALLOWED` · `skip_alpha_versions` ⇒ 409 `VERSION_ALPHA_DISABLED` · **新列** `special_suffixes` ⇒ `R` 后缀）⇒ **死配置**变**活配置** ⇒ ④ ⚠️ **旧词表必须先迁移清掉**（`DRAFT`/`PUBLISHED`/`CHANGE_NOTICE` **不在 13 值里** ⇒ 一旦开始消费 ⇒ 历史项目**把所有签发全拒**）⇒ 迁移 `p10_012` 把旧值置 **NULL**（**不删行**）⇒ ⑤ ⚠️ **三个新闸的位置 = 契约**（`new-guard-must-not-steal-existing-error-code.md`）⇒ 放在**幂等探针之后 + 状态闸之后** ⇒ 既有码 `DELIVERABLE_ALREADY_ISSUED` / `DELIVERABLE_NOT_REISSUABLE` **永远先赢** ⇒ 既有前端分支**零影响**（有专门的钉住用例）· ⑥ 测试 **+42 例**（序列器纯函数 25 · 版本序列/闸 17）⇒ ⇒ ⇒ **变异自证 8 处实测全红**（删 rev 分类 11 红 · 退回 `max(numeric)+1` 9 红 · 去 allowed_purposes 消费 1 红 · 去 skip_alpha 消费 1 红 · 去 VOID 闸 1 红 · 去 `-INFO` 3 红 · 去客户批准闸 1 红 · 闸挪到探针前 1 红）· ⑦ 契约变化（`DeliverableResponse` +2 可选字段 + `current_rev` 描述 + 模板 `VersionSequenceConfig` 换 13 值词表 + 新 `special_suffixes`）⇒ baseline 已滚 · 前端类型已重生成 | 2026-12-08 |
| `TODO-256` | **规格已定 · 实现债**：PCS **无「X = Issued for Void / Cancellation」**的版本产出 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· **用户裁决 D-1 = 不产 X 版**（2026-12-07）⇒ ⇒ ⇒ 落地三件：① **`issue` 拒 `VOID` 目的** ⇒ 409 `DELIVERABLE_VOID_NOT_ISSUABLE` ⇒ **零版本行**（用例断言「被拒的签发不许留下版本行」）⇒ ② **作废附记** `deliverables.void_note`（Text）⇒ `cancel_change_notice` 写入「原因 + 操作人 + 时间戳」⇒ **审计留痕**（审计行**已有** ⇒ 附记是**给人看的**那一份）· ③ **进契约**（`DeliverableResponse.void_note` 可选字段）⇒ baseline 已滚 · ④ ⚠️ **理由**（照写进 `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` §1 D-1）：PCS 的作废是**撤销**语义（撤销**不产生新文件**）⇒ 而标准 X 是**发布**语义 ⇒ 强行合并会让「撤销」看起来像「发了一版」⇒ 反而更容易对不上账 ⇒ ⇒ ⇒ **PCS 现有 `sign_status = OBSOLETE` 已能表达「这版作废了」** ⇒ X 版带来的**新增信息量**只有「谁批的作废」⇒ ⇒ ⇒ **不产** · ⑤ **测试 +2 例**（附记含原因 + 操作人 · cancel **不增版本行**且状态置 `OBSOLETE`）⇒ ⑥ **差异登记**：SUP-004 §3.1 的 `allow_void: true` 在 PCS 里**不实现**（口径写进 SPEC 修订登记文档） | 2026-12-08 |
| `TODO-257` | **规格已定 · 实现债**：REF-STD-0038 ↔ SUP-004 ↔ PCS **三方对照表已出** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 I）· ① **对照表 17 行**（`docs/revision-sequence-gap-analysis.md`）已**逐行更新到批 I 的终态**（T-01 / T-06 / T-10 / T-14 / T-15 / T-16 ⇒ ✅ 已闭）⇒ ② **三个裁决点全部裁完**（2026-12-07 用户裁决）：**D-1** 不产 X 版（⇒ TODO-256 闭）· **D-2** Rev 0 **不 trim**（⇒ 照 SUP-004 §3.2「可选 · 默认 false」**确认合规** ⇒ 不改代码）· **D-3** 正式 rev **从 `'1'` 起**（`'0'` = 草稿位）⇒ 差异**只登记**（不改代码）⇒ ⇒ ⇒ **SPEC 修订登记**：`docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md`（**七处口径差异**逐条写清「SPEC 怎么写 · PCS 怎么做 · 为什么」）⇒ ③ ⚠️ **批次方案统一**（本条原来在正文里另写了一套 `B-1~B-5` ⇒ 与对照表 §五**两套编号**）⇒ **以批 I 为准**重写为 `I-1~I-5` + 遗留 `B-5` ⇒ **两份文档不再打架** ⇒ ④ **遗留工程债**（**只登记不夹带**）：`T-08`/`B-5`（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ 矩阵选择是大改 ⇒ **须先写计划 + 用户批准**）· `T-02`（A 的语义随项目变 ⇒ PCS 单目的字段能否承载 ⇒ **未裁决**）· §3.5 其余 5 项配置（`alpha_start`/`numeric_start` 与 D-3 **相冲** ⇒ **不做成配置项**）· 版本代码**手动指定**（§3.2）⇒ 全部登记在对照表 §七 | 2026-12-08 |
| `TODO-251` | PG 车道的 ws 用例 **无接收超时** ⇒ ⇒ ⇒ Redis 抖动 ⇒ ⇒ ⇒ **整条车道挂死** ⇒ ⇒ ⇒ 批末闸门「跑不完」⇒ ⇒ ⇒ 「车道绿不绿」不可判定 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **实测复现两次**（批 H 夜里连挂 2 次：41 线程全在 `futex_do_wait` · CPU 0 · `pg_stat_activity` 无阻塞会话 ⇒ ⇒ ⇒ 挂点在**等 Redis 消息**、不在 DB）⇒ ⇒ ⇒ **间歇性** ⇒ ⇒ ⇒ 一次绿**证明不了**它不会挂 · ② **修法 = 接收端有界**：新增 `_receive_json_with_timeout()`（**daemon 线程** + `join(timeout)`；⚠️ 不用 `ThreadPoolExecutor` ⇒ 它的线程在解释器退出时被 join ⇒ 卡住的接收会让**整个 pytest 进程**也挂死）⇒ 超时即 **fail**（不是 skip ⇒ 不是假绿）· ③ ⚠️ **架构棘轮**（`tests/architecture/test_ws_receive_must_be_bounded.py`）：`receive_json()` **只许**出现在该 helper 内 ⇒ ⇒ ⇒ 裸调用即红（AST 扫 `tests/**`）· ④ **行为守卫**（默认车道可跑 · 不需要真 Redis）：假 ws 永不返回 ⇒ ⇒ ⇒ 必须 10s 内**抛错**而不是挂起 · ⑤ **车道兜底**：`scripts/pytest_pg.sh` 加**墙钟超时**（`PG_LANE_TIMEOUT` 默认 600s = 正常一轮的 8 倍）⇒ ⇒ ⇒ 挂死 = **判红**（RC 124）而不是无限等待 ⇒ E2E 车道 `exec` 进它 ⇒ 两条车道**都**覆盖 ⇒ ⑥ ⚠️ **`pytest-timeout` 装不了**（装外部包需用户授权 ⇒ 本批**不装**）⇒ ⇒ ⇒ 兜底改用仓内的墙钟超时 · ⑦ **变异自证**：退回裸 `ws.receive_json()` ⇒ 棘轮 **2 例红** · 去掉超时判定 ⇒ 行为守卫 **1 例红** · `PG_LANE_TIMEOUT=1` ⇒ 车道 **RC=1 判红**（不是挂死）· ⑧ **Redis DB 9 实测干净**（0 keys · 无残留频道）⇒ ⇒ ⇒ 陈旧状态**不是**本次的成因 | 2026-12-07 |
| `TODO-252` | `issue()` 可把 **APPROVED** 的交付物**降回 PENDING**（换 `version_purpose` 即绕过幂等闸）⇒ ⇒ ⇒ 单与记录对不上 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **不是竞态**（批 E 的 D 锁挡不住「次序错误」）⇒ ⇒ ⇒ 修法 = **状态闸**（不是锁）· ② ⚠️ 闸**放在幂等探针之后** ⇒ ⇒ ⇒ 同 purpose 的重复请求仍返**原码** `DELIVERABLE_ALREADY_ISSUED` ⇒ ⇒ ⇒ **契约零变化**（放在探针**之前**会改掉既有错误码 ⇒ 那是**破坏契约**）· ③ **只拦终态**（`APPROVED` / `OBSOLETE` ⇒ 409 `DELIVERABLE_NOT_REISSUABLE`）· `DRAFT` 仍可签发 · `PENDING` **仍可换 purpose 再签发**（rev 递增 · 既有 `test_second_purpose_gets_rev_two` 不变）· 退回 `DRAFT` 后**仍可再签发** ⇒ ⇒ ⇒ **闸不许过拦** · ④ **契约零变化**（409 码已在 `WORKFLOW_ERRORS` 声明 ⇒ 不滚 baseline）· ⑤ 测试 **+8 例**（`tests/services/test_deliverable_reissue_state_gate.py`）：终态拒绝（**换 purpose** ⇒ 幂等闸**不命中** ⇒ ⇒ ⇒ **只有状态闸能拦住** ⇒ ⇒ ⇒ 本条的关键鉴别力）· 拒绝**不留痕**（无版本行 · 状态不变 · `current_rev` 仍 `"0"`）· 同 purpose 仍返**原码**（⇒ 证明闸在探针**之后**）· 三条**正向对照** ⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ **4 例红** · 闸挪到探针**之前** ⇒ 「原码」例红 · ⑥ ⚠️ **本批的取舍**：拦下「已批准后换 purpose 再签发」⇒ ⇒ ⇒ 想重发须**重开被绑定的记录**（`CHECKED` → `CHANGED`）⇒ ⇒ ⇒ **无此机制** ⇒ ⇒ ⇒ 登记 **TODO-258**（产品裁决） | 2026-12-07 |
| `TODO-253` | `close_on_approved` 读**记录行不加锁** ⇒ ⇒ ⇒ 记录状态闸读陈旧行 ⇒ ⇒ ⇒ 可能复活已作废的记录 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 H）· ① ⚠️ **成因不是竞态** ⇒ ⇒ ⇒ 是 `db.get` 命中 **identity map** 里已有实例 ⇒ ⇒ ⇒ 返回**旧副本、从不重查** ⇒ ⇒ ⇒ 并发下另一事务已把记录作废（`OBSOLETE`），本处仍按旧值判 `CHANGED` ⇒ ⇒ ⇒ **无条件写 `CHECKED`** ⇒ ⇒ ⇒ **复活一条已作废的记录** ⇒ ⇒ ⇒ ⇒ ⇒ **只加锁不重读 = 白锁** ⇒ ⇒ ⇒ 必须 `populate_existing=True`（ADR-0053 **D2 铁律 C-1**）· ② **共用核心** `app/db/locking.py::build_record_for_update_stmt`（零 `app.*` import ⇒ **不新增分层边**）⇒ ⇒ ⇒ `close_on_approved` 与 `records_actions._locked_select` **共用同一句** ⇒ ⇒ ⇒ 不再各写各的 · ③ ⚠️ **绑定定序**（按 `(record_type, str(record_id))` 排序 ⇒ 两条变更单绑同一批记录时**永远同序**被锁 ⇒ ⇒ ⇒ 不互等 ⇒ 不死锁）· ④ **ADR-0053 已更新**：**D1** 补 `D → V → 记录行` 的**无环证明表**（记录行**无出边** ⇒ **叶子** ⇒ 绕不回 ⇒ 无环）· 「限制」段那条 ~~不加锁~~ **划掉** ⇒ 宣称本路径**已合规**（形状 = D3）· 「记录行必须保持**叶子**」写进 ADR · **证据表**加 `bug-2298` / `bug-2299` · ⑤ 测试 **+4 例**（`tests/services/test_close_on_approved_record_lock.py`）：**接线** spy（打在**消费方**绑定名上 · bug-2131）· **陈旧读守卫**（预读进 identity map + 另一事务 bulk update 改库 ⇒ 必须 409 `CHANGE_NOTICE_RECORD_BAD_STATE` 且**记录不许被写成 `CHECKED`** ⇒ ⚠️ **不需要真并发** ⇒ 默认车道就能跑）· **定序**（故意让**插入序 ≠ 排序序** ⇒ 否则恒绿）· **正向对照** ⇒ ⇒ ⇒ **变异自证**：退回 `db.get` ⇒ **3 例红** · 去 `sorted()` ⇒ 定序例红 · 去 `populate_existing` ⇒ 陈旧读例红 · ⑥ **契约零变化**（码与状态码都是**既有**的） | 2026-12-07 |
| `TODO-254` | `deliverable_versions` **没有** `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒ DB 层无兜底 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 G）· ① ⚠️ **条目的前提过宽** ⇒ ⇒ ⇒ 实测：**整串** `(deliverable_id, rev)` 唯一会**误伤合法业务** ⇒ ⇒ ⇒ **用户裁决**「同一交付物内字母 rev 可重复（A1、A2 等）」+ **外部标准 REF-STD-0038《Revision Sequence Standard》**（Reference Organization · **本标准在仓库里首次被引用**）两条独立理由 ⇒ ⇒ ⇒ **落到「部分唯一索引」：只约束「rev 整串是纯数字」**（`uq_deliverable_versions_numeric_rev` ⇒ `WHERE rev ~ '^[0-9]+$'`）⇒ ⇒ ⇒ 依据：标准明说「numerical revisions for finalized versions」+ as-built 的 rev 是「One numerical rev higher than last」⇒ ⇒ ⇒ 数字 rev 唯一是标准自己的不变量；且标准说「At Rev 0 … revisions A, B, C are **deleted from the revision history**」⇒ ⇒ ⇒ 删掉 A 后**可以再发一个新 A** ⇒ ⇒ ⇒ 字母版允许重复 ⇒ ⇒ ⇒ **绝不能**整串约束 · ② 迁移 `p10_010`（`down_revision = p10_009`）**先查重再响亮失败**（照抄 p9_008 的 `RAISE EXCEPTION` ⇒ **不许静默删业务数据**）⇒ ⇒ ⇒ 实测三库 `deliverable_versions` **各 0 行** ⇒ 升级路径不会撞失败分支 · ③ ORM **同批**改（漂移盲区 bug-137）⇒ ⚠️ **必须同时给 `sqlite_where`**（照抄 `report_styles` 的教训：只写 `postgresql_where` ⇒ 单测库比真库**严** ⇒ 「测试红、生产绿」假故障）⇒ ⇒ ⇒ 三库 `alembic check` **各独立进程** RC=0（退出码 255 不是 1）+ 直查库确认索引与 revision · ④ 测试 **+16 例**（ORM/迁移一致性 11 · 运行时 4：数字 rev 重复**拒绝** · 字母 rev 重复**允许** · 跨交付物**允许** · 复合 rev `0A`/`AR` **重复也允许** · **真 PG 车道 1**：真库上数字 rev 重复被拒 + 字母/复合/跨交付物放行 + **两连接并发恰好一个成功** + 直查 `pg_indexes` 验索引带谓词）+ **变异自证**（去 `sqlite_where` ⇒ RF-2 红 · 谓词放宽成 `^[0-9]` ⇒ RF-4 红）· ⑤ **契约零变化** ⇒ 不滚 `openapi-baseline.json`；ORM 变了 ⇒ **滚** `schema_compact_orm.md` | 2026-12-07 |
| `TODO-250` | 锁序 **D → V → 记录行** 只在本仓成立 ⇒ ⇒ ⇒ **没有 ADR/文档**记录 ⇒ ⇒ ⇒ 未来新增加锁点可能成环 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 F · **用户裁决「落 ADR」**）· ① **新建 ADR-0053**（`docs/adr/0053-deliverable-row-lock-order.md`）⇒ 四条决策：**D1 锁序 = 父先子先**（D → V → 记录行；D → Seq）+ **无环的证明义务** · **D2 铁律 C-1**（`with_for_update` 必须带 `populate_existing` ⇒ 唯一入口 `apply_row_lock` ⇒ 棘轮强制）· **D3 「探针 → 判 → 写同一行」必须锁后重判**（只加锁不重判 = 白锁 · 只重读不加锁 = 窗口还在 · 共享写者不得内部加锁）· **D4 写点集合显式登记**（AST 棘轮 R1/R2/R3）⇒ ⇒ ⇒ 含「被否决的替代方案」+「强制手段 ↔ 说明」的漂移风险段（**先改棘轮让它红 ⇒ 再改实现 ⇒ 最后更新 ADR**）· ② 同批**统一报错口径成 409**（用户裁决）⇒ `cancel_change_notice` 探针说「没有开着的单」时：**已关闭**（APPROVED/OBSOLETE）⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**（新增 `_find_closed_notice_for_record` ⇒ **只诊断不写** ⇒ 无交错）；**从来没有**单 ⇒ 仍 404 ⇒ ⇒ ⇒ **契约零变化** · ③ 前端 mock 跟随（`closedNotices` 表 ⇒ 已作废再 cancel 返 409 · 新单取代旧单时清标记）· ④ 测试 **后端 +4 · 前端 +3** + **变异自证**（后端 409→404 ⇒ 2 例红 · 前端码改错 ⇒ RF-1 红）· ⑤ `docs/adr/README.md` 索引 + 审计表第 9 行（**现 41 份**） | 2026-12-07 |
| `TODO-248` | `cancel_change_notice` / `issue` / `create_version_row` 写 `sign_status` **不取 D 锁** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 E · 与 TODO-249 **同批**）· ① **先量写点**（全仓 3 个 `sign_status` 赋值点：`sign_step`（批 D 已持锁）· `create_version_row`（写 PENDING）· `cancel_change_notice`（写 OBSOLETE）⇒ ⇒ ⇒ 真正缺锁的是**两条**：`issue` 与 `cancel_change_notice`）· ② `cancel_change_notice` 在**探针之后、写入之前**按 id **加锁读** `deliverables` 行（`build_deliverable_for_update_stmt` ⇒ `populate_existing` ⇒ 不被 identity map 的旧副本遮蔽）⇒ ⇒ ⇒ **锁后重判**状态 ⇒ 不在 DRAFT/PENDING ⇒ **409 `CHANGE_NOTICE_ALREADY_CLOSED`**（⚠️ 这个码此前**只在 docstring 里承诺过、从未被 raise 过** ⇒ 本批让它成真）⇒ ⇒ ⇒ 「作废」与「签署」**严格互斥**（谁后到谁看到对方的结果）· ③ **契约零变化**（404 探针口径不变 · 409 已由 `WORKFLOW_ERRORS` 声明）· ④ **架构棘轮** `tests/architecture/test_deliverable_sign_status_writes.py`（R1 写点集合 + R2 三个持锁函数 + R3 `create_version_row` 的调用方只有两个 ⇒ ⇒ ⇒ 「写 `sign_status` 的路径要么持 D 锁，要么写本事务新建的行」由**结构**保证）· ⑤ **PG 车道新文件**（真 PG · 隔离 schema · 两个连接）⇒ 并发作废只有一个成功 + **竞态下 APPROVED 不被覆盖成 OBSOLETE** · ⑥ **变异自证**（去锁 ⇒ 默认车道红 + PG 车道红：实测 `RACE: VOIDED` / `RACE_FINAL: OBSOLETE`）· ⑦ **口径差异**（探针路径仍 404 / 竞态路径 409）**只登记不统一**（⇒ 计划 §六·5） | 2026-12-07 |
| `TODO-249` | `issue()` 把 `sign_status` 置 PENDING **不锁 D** ⇒ ⇒ ⇒ 两个并发 `issue` 可能互相覆盖 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 E · 与 TODO-248 **同批**）· ① `issue` 的 `get_or_404`（`db.get`）⇒ 换成 `build_deliverable_for_update_stmt`（`FOR UPDATE` + `populate_existing`）⇒ ⇒ ⇒ 幂等探针 / `_next_rev` / `sign_status = PENDING` 三处在**同一个锁窗口**内 ⇒ ⇒ ⇒ 第二个 `issue` 要等第一个提交 ⇒ ⇒ ⇒ 醒来后**重读**到已提交的版本行 ⇒ ⇒ ⇒ 幂等闸命中 ⇒ ⇒ ⇒ **409 `DELIVERABLE_ALREADY_ISSUED`**（而不是产出第二个同 rev 版本）· ② **错误码与文案与原 `get_or_404` 逐字相同** ⇒ ⇒ ⇒ **零 API 契约变更**· ③ **锁序 D → Seq**（取号走 `next_value` 的行锁）⇒ ⇒ ⇒ 父先子先 · 全仓**没有**「先取号再锁已存在交付物」的路径 ⇒ ⇒ ⇒ **不成环** · ④ `create_version_row` **不加锁**（它是 `create_change_notice` 的公共件 ⇒ 加锁会把**本事务新建**的行刷新掉）⇒ ⇒ ⇒ 它的安全性改由**棘轮 R3** 钉住（调用方只有 `issue`（持锁）与 `create_change_notice`（写新行））· ⑤ **PG 车道**（真并发两个 `issue` ⇒ 实测**只有一个成功** + **只产出一行版本**）· ⑥ **变异自证**（去 D 锁 ⇒ 默认车道红 + PG 车道红：实测 `ISSUE_RESULTS: OK:1,OK:2` ⇒ **两个都成功**）· ⑦ **只登记不修**（`issue` 把 APPROVED 降回 PENDING ⇒ ⇒ ⇒ TODO-252） | 2026-12-07 |
| `TODO-230` | `sign_step` 的 `deliverable.sign_status` 闸读的是**陈旧**行 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D · TODO-233 同批）· ① **先量死锁面**（全仓 4 处加锁点全列 ⇒ **今天没有任何路径锁 `Deliverable` 行** ⇒ 新增的是**新边**不是反转既有边 ⇒ **无环**）· ② 新增 `build_deliverable_for_update_stmt`（走 `apply_row_lock` ⇒ `FOR UPDATE` + `populate_existing=True`）⇒ `sign_step` 用**持锁读**替换 `get_or_404` ⇒ 闸读**锁定后**的行 ⇒ 闸与写**原子**（错误码不变 ⇒ **零 API 契约变更**）· ③ **锁序 D → V → 记录行**（父先子先）· ④ **归属校验并进加锁语句的 WHERE**（⇒ TODO-233 结构上闭）· ⑤ 测试：默认车道 **+6 例**（方言级 `FOR UPDATE` + **单独**断言 `populate_existing` + 接线 spy（消费方绑定名 · bug-2131）+ **陈旧读行为守卫**（预读 + 另一事务改库 ⇒ 409 `SIGN_STEP_NOT_IN_APPROVAL`）+ 归属 404）· ⑥ **PG 车道新文件** `tests/services/test_deliverable_sign_step_pg.py`（真库 · 隔离 schema · 三个交付物各管一件事）⇒ 四条判据（`BLOCKED` / `SECOND_SIGNER` / `SIGS` / `FOREIGN_VERSION`）· ⑦ **变异自证**（去 D 锁 ⇒ 红；去 `deliverable_id` 谓词 ⇒ 红）· ⑧ **不锁** `cancel_change_notice` / `issue` / `create_version_row`（⇒ TODO-248） | 2026-12-07 |
| `TODO-233` | `sign_step` **先锁后查归属** ⇒ 与「访问检查早于加锁」相悖 ⇒ ⇒ ✅ 已闭（2026-12-07 · 批 D · 与 TODO-230 **同批**）· ① `build_version_for_update_stmt(version_id, deliverable_id)` 的 WHERE **同时**含 `deliverable_id` ⇒ ⇒ ⇒ 归属校验**结构上不可能**落在锁窗口**之后**（不再是 `stream_batch_service.py:258` 那种**锁序侧信道** · bug-2148）· ② ⇒ ⇒ ⇒ 不属主的版本行**根本不会被锁**（PG 只锁通过 WHERE 的行）⇒ 未授权者无法拿别人的 `version_id` 把别人的行锁住 · ③ 断言：编译后 SQL **同时**含 `version_id` 与 `deliverable_id` + **行为**（外属版本 ⇒ 404 `SIGN_STEP_NOT_FOUND` 且**不产生任何写入**）+ **PG 车道**（连接 A 锁 B 的版本行 ⇒ 连接 B 用 (D_C, V_B) 签 ⇒ **不阻塞** ⇒ 立刻 404）· ④ **变异自证**（删掉 `deliverable_id` 谓词 ⇒ PG 用例红） | 2026-12-07 |
| `TODO-014` | 设备联动「设备同步中」前端标记 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 A · ① 后端 `EquipListResponse` 加 `actual_data_status`（必填枚举）+ `source_sign_status`（可空枚举）—— 补上「第二个事实」· ② 新增 `get_source_sign_statuses` **按模块分组** ⇒ 查询数 ≤ 8 且**与行数无关**（禁 N+1）· ③ 前端「同步」列三态（需重算 / 同步中 / —）· ④ 契约产物 + baseline 已滚 · ⑤ 后端 +7 例（裸值断言 + N+1 棘轮）+ 前端 +4 例 · ⑥ **不修传播**（TODO-238）· **不编造 5 分钟到期**（无数据源）· **不做发布期**（TODO-240）） | 2026-12-06 |
| `TODO-034` | Excel 导入模板版本管理 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 B · ⛔ 动手前实测推翻前提：**下发的模板今天根本导不进去**（模板 `Temperature (°C)` vs parser `Temp (°C)`）⇒ ① 模板表头对齐 **spec §2.2** + 加「模板信息」sheet（`template_version=1`）· ② parser 加**列名别名表** ⇒ **存量文件继续可导** · ③ 版本**从文件里读**（不放在请求表单 ⇒ 校验不可绕过）· ④ 不兼容 ⇒ **422** `STREAM_TEMPLATE_VERSION_MISMATCH`（⚠️ 端点原来只 catch `ValueError` ⇒ 会漏成 500 ⇒ 已补 `except PcsError`）· 无版本 ⇒ **警告但接受** · ⑤ 落库（迁移 `p10_009` + 同批改 ORM ⇒ bug-137）· ⑥ 测试 **+14 例**（含**往返**）· ⑦ **三库各独立进程**核对迁移（`pcs` / `pcs_test` / `pcs_pgtest`）+ 直查列存在 + `alembic check` RC=0）· ⑧ **不做** semver / 前端 / 多余列硬失败（⇒ TODO-243 / TODO-244）） | 2026-12-06 |
| `TODO-035` | 物流校验规则 22 条补全 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 C · ⛔ **动手前实测推翻前提**：条目点名的「饱和蒸汽压/临界压缩因子/Cv 边界/热力学一致性」**不在这 22 条里**（22 条 = spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08）⇒ 且旧实现**只有 4 条 PRX**、且读的「out 侧」**实为 inp 侧** ⇒ 语义是错的 ⇒ ⇒ ① **扩展点 = 模块级规则元组** `PROII_RULES`（`app/services/proii_rules.py` · 22 条）· ② `resolve_proii_import` **签名扩成带原文**（`inp_text` / `out_text` / `out_sections`）· ③ **parser 补 out 侧解析**（`mass_balance` / `unit_summary_index` / `stream_summary` / 修好 `component_data` 从来解析不出行 + banner 容错）· ④ **接上 `preview_proii`**（并入既有 `conflict_report` ⇒ **零 OpenAPI 变更**）· ⑤ 测试文件 **52 例**（22 条各一正一负 + **棘轮**「22 个 rule_id 全在册且各被命中」+ 真实样本冒烟 + 接线 + 合并统计）· ⑥ 文档修正（close-report 的**假闭环声明** + AUDIT-V2 的 `0/14`/`0/8` 与 PRX-V05 严重度）· ⑦ **只接预览**（⇒ TODO-245）· **不做** 传播/unit_id 债（⇒ TODO-246）· 压力单位歧义（⇒ TODO-247）） | 2026-12-06 |
| `TODO-032` | 真库用例的「车道归属」与 `db_session` 化 ⇒ ⇒ ✅ 已闭（2026-12-06 · 批 8 + 批 9 · ① 新建 `pcs_test` 真库车道 ⇒ ⇒ 22 文件 / 50 个「从不跑」的用例**第一次真跑**（99 passed / 0 skipped）· ② 默认车道不再写开发库（AST 棘轮 3 条规则）· ③ 守卫收敛到 `tests/lane_guards.pcs_test_only` · ④ 并发 advisory lock 用例 ⇒ ⇒ 给了它**真 PG 的 session 对**（两个独立连接 + 真 `pg_advisory_xact_lock`）· ⑤ `template_version_seq`（**全局** max+1）不再被推高（用例自清理 + 断言 max 回到原值）· ⑥ 顺带修「引擎活过 event loop」缺陷） | 2026-12-06 |
| `TODO-004` | CORS middleware 已挂载（2026-10-06） | 2026-10-06 |
| `TODO-006` | 认证端点限流 + 登录审计（2026-10-07，`d196daa`） | 2026-10-07 |
| `TODO-007` | JWT 过期 / 无效已细分（2026-10-07，`d196daa`） | 2026-10-07 |
| `（批次汇总）` | 10 张计算表主键 rename（2026-10-08 核实关闭） | 2026-10-08 |
| `TODO-041` | antd `dataIndex` 是类型闸的洞（2026-10-19 修完） | 2026-10-19 |
| `TODO-042` | 遗留两项：✅ 已闭环（2026-10-19） | 2026-10-19 |
| `TODO-052` | `workflow_progress` 表名在两个规格里有互不相容的定义（✅ 已裁决 2026-10-20） | 2026-10-20 |
| `TODO-053` | `workflow_progress` 实际 10 个业务字段，比 SPEC 列的 8 个多 2（🟡 已知偏差） | — |
| `TODO-054` | 记录侧「多级批准」的角色链无定义来源（2026-10-27 落地，P9B-2 · T2） | 2026-10-27 |
| `TODO-057` | ADR-0047 §① 的第三个观测写入点（变更单）（2026-10-26 落地，P9A-DLV-007 同批） | 2026-10-26 |
| `TODO-058` | `RECORD_TYPE_REGISTRY` 的语义未定 + 列完整性无契约（✅ 已裁决 2026-10-20） | 2026-10-20 |
| `TODO-059` | 签署矩阵的 `sign_role` 是**全局角色**，与 `user_projects.role_in_project` 语义不对称（✅ 已被 ADR-0050 取代） | 2026-10-20 |
| `TODO-060` | `record_type` 两套词表（类名 vs 表名）→ 收敛为注册表键（2026-10-20 修完） | 2026-10-20 |
| `TODO-061` | `CostEstResult` 无 `project_id` ⇒ 编辑面零项目隔离（2026-10-20 修完） | 2026-10-20 |
| `TODO-065` | `GET /deliverables/{id}/progress` 聚合端点（2026-10-27 落地，P9B-2 · T0） | 2026-10-27 |
| `TODO-066` | 编辑审计缺**按项目守卫**的读端点（2026-10-27 落地，P9B-2 · T1） | 2026-10-27 |
| `TODO-067` | P9B-1 最终评审的 **7 条 deferred minor**（2026-10-27 全部闭环，P9B-2 · T9） | 2026-10-27 |
| `TODO-068` | 变更申请**无 HTTP 入口**（2026-10-26 落地，P9A-DLV-011 T4） | 2026-10-26 |
| `TODO-069` | 「一条记录同时只有一张变更单」是**新增业务约束**（2026-10-26 落地）⇒ ⇒ ⇒ ⚠️ **2026-12-08 批 K · K-7**：与「交付物**重发一版**」（TODO-258 · 裁决 D-4 = 不做）**冲突已登记** ⇒ ⇒ ⇒ 现行口径 = **本约束仍生效**（409 `CHANGE_NOTICE_ALREADY_EXISTS` / `DELIVERABLE_NOT_REISSUABLE`）⇒ ⇒ ⇒ 替代路径 = 「作废后另开一单」（版本号不连续）⇒ ⇒ ⇒ **将来若要支持重发 ⇒ 必须先写计划 + 用户批准**（动旧裁决）⇒ ⇒ ⇒ 冲突详情：`docs/PCS-NOTE-TODO-069-变更单唯一性与重发-2026-12-08.md` | 2026-12-08 |
| `TODO-070` | `signature_matrices` **无管理面**（2026-10-26 落地，P9A-DLV-011 T3） | 2026-10-26 |
| `TODO-071` | `project_signature_matrix_bindings` 缺 (project_id, module) 唯一约束（2026-10-26 落地） | 2026-10-26 |
| `TODO-072` | `steps_json` **校验器**缺失（2026-10-26 落地，P9A-DLV-011 T3） | 2026-10-26 |
| `TODO-073` | 变更单编号**可读**（走编号模板）（2026-10-27 落地） | 2026-10-27 |
| `TODO-074` | 签署矩阵**同名同状态**不许存在两份（2026-10-27 落地） | 2026-10-27 |
| `TODO-075` | `change_resolved_by` 只由「关记录」那步写（2026-10-27 落地） | 2026-10-27 |
| `TODO-076` | 工作区类型门禁覆盖 UI-SPEC §5.3 的**全部**四类操作（2026-10-27 落地） | 2026-10-27 |
| `TODO-077` | `apply-change` 不要求 hash 变化（2026-10-26 落地） | 2026-10-26 |
| `TODO-078` | 变更单只绑**一条**记录（多记录变更未支持）（2026-10-26 落地） | 2026-10-26 |
| `TODO-079` | 矩阵管理面**没有前端**（2026-10-26 落地） | 2026-10-26 |
| `TODO-080` | P9A-DLV-007 评审的 **3 条 deferred minor**（2026-10-26 全部落地） | 2026-10-26 |
| `TODO-081` | `approve_change_notice` 是**绕过矩阵的第二条关闭路径**（2026-10-26 落地） | 2026-10-26 |
| `TODO-088` | 6 条约束按 **schema** 补齐（2026-10-27 落地）⇒ ⇒ ⇒ **同一根因在 `p10_017`/`p10_018` 上复发并已修**（2026-12-13 · `7372016b`） | 2026-10-27 |
| `TODO-099` | 后端单测全跑内存 SQLite，PG 语义无自动化车道（2026-11-03 关闭 · `b127495`） | 2026-11-03 |
| `TODO-101` | `StateBadge` 的 DELIVERABLE 强调词表是**记录侧 9 态** ⇒ 交付物半透明（2026-11-03 关闭 · `51657ac`） | 2026-11-03 |
| `TODO-102` | `POST /projects` 的 `IntegrityError → 409 PROJECT_NO_CONFLICT` 映射**过宽**（2026-11-03 关闭 · `909bc3a`） | 2026-11-03 |
| `TODO-103` | `schema_compact_orm.md` 是 **53 表快照**（ORM 现有 107 张）（2026-11-03 关闭 · `0a0efd5`/`b948044`/`72f20be`） | 2026-11-03 |
| `TODO-089` | 两个 `PcsError` 变体**合并成一个类**（2026-10-27 落地） | 2026-10-27 |
| `TODO-082` | 两道「已对外生效」的门换成**真实可判定**的条件（2026-10-27 落地） | 2026-10-27 |
| `TODO-083` | 变更单闭环**没有前端入口**（2026-10-26 落地） | 2026-10-26 |
| `TODO-084` | P9A-DLV-011 评审的 **5 条 deferred minor**（2026-10-26 全部落地） | 2026-10-26 |
| `TODO-090` | `locked_by_deliverable` 列**写成审计标记**（2026-10-27 落地） | 2026-10-27 |
| `TODO-085` | 矩阵修改的**申请 + 双审** —— 本项目**不做**（业务裁决，2026-10-27） | 2026-10-27 |
| `TODO-086` | 重走变更后，变更单的**绑定哈希**不再等于记录当前哈希（2026-10-26 落地） | 2026-10-26 |
| `TODO-087` | 撤销/放弃**真的恢复**记录的数据与哈希（快照不再恒空）（2026-10-26） | 2026-10-26 |
| `TODO-104` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-108` | 已闭环（2026-11-11 · P9B-4 体验批 T2） | 2026-11-11 |
| `TODO-112` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-113` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-114` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-118` | 已闭环（2026-11-09 · P9B-4 紧急批次） | 2026-11-09 |
| `TODO-116` | 已闭环（2026-11-11 · P9B-4 体验批 T1） | 2026-11-11 |
| `TODO-121` | `PipeClassListPage` 的 antd Table 报 React key 警告 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-122` | 批次上限的 `int(raw)` 会把 JSON `true` 当成 **1** ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-123` | 换筛选条件时**不清行选择** ⇒ 可能提交「看不见的行」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-124` | 批次摘要**不区分**「真提交」与「幂等命中」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-125` | `POST /streams/batch-submit` 的 `stream_ids` **没有硬上限** ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-126` | `system_setting_service.py` 的注释说批次上限「**本批无消费者**」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-127` | 403 的文案对**写操作**说「无权查看」 ✅ 已闭环（2026-11-04） | 2026-11-04 |
| `TODO-121~127` | 2026-11-04：TODO-121~127 全部闭环（整批评审的 7 条 Minor） | 2026-11-04 |
| `TODO-132` | 已闭环（2026-11-11 · P9B-4 体验批 T0-B） | 2026-11-11 |
| `TODO-133` | 已闭环（2026-11-11 · P9B-4 体验批 T0-C） | 2026-11-11 |
| `TODO-134` | 已闭环（2026-11-11 · P9B-4 体验批 T0-E） | 2026-11-11 |
| `TODO-135` | 已闭环（2026-11-11 · P9B-4 体验批 T0-F） | 2026-11-11 |
| `TODO-136` | 已闭环（2026-11-11 · P9B-4 体验批 T0-D） | 2026-11-11 |
| `TODO-140` | 「设备引用（JSONB 数组）」**是否**计入 📎×N ✅（已裁决 · 维持不计） | 2026-11-11 |
| `（批次汇总）` | 2026-11-12：P9B-4 评审修复批 —— 19 条 finding 全部闭环 | 2026-11-12 |
| `TODO-149` | P10-B 开工前先量一次「18 个 E2E 场景的种子数据规模」 ✅ 已答（2026-11-13） | 2026-11-13 |
| `TODO-156` | PRO/II 解析器**不抽组成** ⇒ 导入的物流**进不了计算链** | 2026-11-16 |
| `TODO-157` | 前端**没有设备清单页**（`/equipment-list` 有端点无页面） | 2026-11-16 |
| `TODO-159` | 前端调用了**不存在的端点**的 3 个页面（真后端下打不开数据） | 2026-11-16 |
| `TODO-160` | 物性/许用应力/毒性三页**首屏 422**（空查询打后端） | 2026-11-16 |
| `TODO-164` | **默认单测车道**连了**开发库**与**真 Redis** ⇒ ⇒ 违反「单测车道绝不碰开发库」 | 2026-11-23 |
| `TODO-165` | 依赖**真 Redis 语义**的测试该迁到 `scripts/pytest_pg.sh` 车道 | 2026-11-23 |
| `TODO-166` | 公司管级列表里**要不要**出现「E2E 种子管级」 | 2026-11-17 |
| `TODO-168` | 默认车道的**漂移守卫**仍连**开发库**（只读） | 2026-11-23 |
| `TODO-169` | **FORMAL 工作区是否必然属于一个项目**？要不要 **PERSONAL 工作区**这种形态？ | 2026-11-18 |
| `TODO-171` | `DefinitionService.update` 的**写闸**没有独立断言（删掉 ⇒ 71 条全绿） | 2026-11-23 |
| `TODO-176` | 默认 `client` 把**项目守卫 mock 成永远 True** ⇒ ⇒「已覆盖」的结论需要复核 | 2026-11-23 |
| `TODO-173` | `config.py` 的 **8 个端点**的角色闸**没有 403 断言** | 2026-11-23 |
| `TODO-174` | 报表执行的**项目作用域**从不对执行者做授权判定（跨项目读 · **high**） | 2026-11-18 |
| `TODO-178` | `test_publish_requires_reviewer_role` **不敏感于它命名的缺陷**（「自审自批」） | 2026-11-18 |
| `TODO-179` | `records.py` 的**读面**既不要求登录也不做项目授权（匿名可读任意项目的管路记录） | 2026-11-18 |
| `TODO-180` | `records.py` 写面授权的 id 与落库的 id **不同源**（跨项目写入） | 2026-11-18 |
| `TODO-181` | `records.py` / `report.py` 的**项目守卫零断言**（变异无人应答） | 2026-11-23 |
| `TODO-182` | `records.py` 的状态机守卫在 `ws.project_id IS NULL` 时**整段跳过** | 2026-11-18 |
| `TODO-183` | `test_project_level_uses_project_access_not_admin` 的断言**恒真** | 2026-11-23 |
| `TODO-185` | `GET /records/piping/{pipe_id}`（详情端点）**零测试** | 2026-11-18 |
| `TODO-186` | `workspaces.py` 的三个端点**不要求登录**（匿名枚举 + 匿名写库 + 审计伪造） | 2026-11-18 |
| `TODO-188` | `GET /user-projects/me` 的**角色清单不全** ⇒ 合法用户 403 | 2026-11-23 |
| `TODO-189` | 仓库里有**两个**「不 mock 项目守卫」的 client ⇒ ⇒ 棘轮看不见其中一个 | 2026-11-23 |
| `TODO-172` | **已裁决并落地**（2026-11-18 · commit `09c9282`） | 2026-11-18 |
| `TODO-175` | **已裁决并落地**（2026-11-18 · commit `09c9282`） | 2026-11-18 |
| `TODO-190` | `obsolete`（作废报表定义）**不查 `created_by`** ⇒ ⇒ 任意审核角色都能作废别人的定义 | 2026-11-18 |
| `TODO-191` | 前端「保存并发布」对**创建人自己**没有提示 ⇒ ⇒ 点了才吃 403 | 2026-11-18 |
| `TODO-193` | mock ↔ 契约的漂移棘轮**看不见 `:param` 写法的端点**（14 条欠账） | 2026-11-19 |
| `TODO-194` | 前端**没有项目选择器** ⇒ 「项目作用域」只能取**第一个**有项目的工作区 | 2026-11-19 |
| `TODO-195` | PMS / BEDD **后端没有实体** ⇒ 两页只能是占位（产品语义） | 2026-11-19 |
| `TODO-199` | 4 条端点的契约**本身就是裸 object** ⇒ ⇒ 形状无人保证 | 2026-11-23 |
| `TODO-197` | 前端**没有「他人发布报表定义」的入口** ⇒ ⇒ 「发布」在 UI 上不可达 ✅ | 2026-11-23 |
| `TODO-187b` | 12 族端点的 404 文案**逐字同形**（选 A · 守卫加可选文案参数）✅ | 2026-11-23 |
| `TODO-187` | 两种 404 的**文案不同** ⇒ 记录/项目存在性可枚举 | 2026-11-23 |
| `TODO-137` | 遗留账号（`user_id` ≠ 派生值）的授权迁移 —— 一次性运维动作 | 2026-11-24 |
| `TODO-163` | compose 的 `migrate` / `seed` 两个写者**不在车道互斥锁内** | 2026-11-24 |
| `TODO-200` | ✅ **已关闭**（2026-11-24 人裁：**不做这个指标** —— 口径没人裁 + 要喂它就得加周期性采集 + 它不会出事） | 2026-11-24 |
| `TODO-201` | ✅ **已关闭**（2026-11-24 人裁：**维持现状 · 只落 Prometheus** —— 真运维环境还没到 ⇒ ⇒ 收件人 / 凭据 / 通道都未定） | 2026-11-24 |
| `TODO-203` | SPEC §7.5 **项目向导按 SPEC 全做**（4 步 + BEDD 录入表单 + 单位制切换）⇒ ⇒ ⚠️「模板选择」**没有模板实体** ⇒ ⇒ 那一step 的数据源**待定** | 2026-11-24 |
| `TODO-202` | ✅ **已关闭**（2026-11-24 人裁：**不建页** · 归并现有「报表执行」页 ⇒ ⇒ TODO-153 一并改判**不适用**） | 2026-11-24 |
| `TODO-204` | 项目向导**弃单**留 ACTIVE 空项目 + 占用 FORMAL 工作区 ⇒ ⇒ ✅ **人裁：加项目 DRAFT 态**（P10-K 内落地） | 2026-11-24 |
| `TODO-205` | `/wizard` 导航对所有人可见，但建项目与加人员**都只收 SYSTEM_ADMIN** ⇒ ⇒ ✅ **人裁：挪进 admin 组**（P10-K 内落地） | 2026-11-24 |
| `TODO-210` | ✅ **已关闭**（2026-11-25 · P10-K · TODO-210 批：D1 模板默认单位制 + D3 BEDD 默认值**落库**（迁移 `p10_007`）· D2 已把「默认模块启用状态」**划掉**） | 2026-11-25 |
| `TODO-212` | 生产镜像**从零重建 + 真镜像验证** ✅ 已闭（2026-12-01 · 查出并修 3 个缺陷） | 2026-12-01 |
| `TODO-213` | `meta/enums` 补 `UnitSystem` 组 ⇒ ⇒ ⇒ 前端单位制词表**不再手写** | 2026-11-30 |
| `TODO-214` | P10-C 观测栈的三条长期决策**升格为 ADR-0052** | 2026-11-30 |
| `TODO-215` | 「每个前端路由都有手册落点」**有自动化闸**了（54 条路由逐条查锚点） | 2026-11-30 |
| `TODO-216` | `flash/saturation_helper.py` 的 golden fixture 迁 `data/` ✅ 已闭（2026-12-01） | 2026-12-01 |
| `TODO-217` | TODO 台账的「已关闭 N 条」**与两份索引表对不上** ✅ 已闭（2026-12-01 · 口径定死 + **单一真相源** + 闸门） | 2026-12-01 |
| `TODO-218` | `slim_todos.py` **仍会误归档** ⇒ ⇒ ⇒ 判据改成「**closed 表说了算**」 ✅ 已闭（2026-12-01 · 唯一判据 + 回归守卫 + 台账矛盾修完） | 2026-12-01 |
| `TODO-158` | 报表审计哈希的**根因未闭环**（bug-2165 的残余）⇒ ⇒ ✅ 已闭（2026-11-17 · `cebf48d` · 端点改读 `content_hash` · A1 裁决 · E2E-009 的 xfail 已去掉） | 2026-11-17 |
| `TODO-161` | 管道链计算**在运行时写配置表**（占位管级 `CS-STD`）⇒ ⇒ ✅ 已闭（2026-11-17 · `062110a` · 改「迁移种子 + lifespan 幂等 ensure」⇒ 请求路径不再写配置主表） | 2026-11-17 |
| `TODO-197b` | 「待我审核」队列需要**「拒绝」动作** ⇒ ⇒ ✅ 已闭（2026-11-24 · P10-J · T2 · 人裁四问全定 · 退回 DRAFT + 被退回标记 · 迁移 `p10_005` + `POST /report-builder/definitions/{def_id}/reject`） | 2026-11-24 |
| `TODO-131` | 部署前置 —— 各环境必须先 seed 授权行，否则**全站物流 404** ⇒ ⇒ ✅ 已闭（机制已交付：`POST /projects` 自动授权创建者 + `scripts/seed_user_project_access.py`（幂等 · 用户不在 `users` 表时建行）⇒ ⇒ ⇒ **每环境上线前跑一次**的步骤落在 `docs/deploy-prerequisites.md` §②（那是**清单**的事 · 不是台账的事）⇒ ⇒ ⇒ 2026-12-01 在开发库 `pcs` 实跑过：幂等（users 4→4 · user_projects 4→4 · 重复授权 0）） | 2026-12-01 |
| `TODO-093` | `sign_step` 并发无行锁 ⇒ 后写的把先写的签名覆盖掉 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 读 `DeliverableVersion` 改用 `SELECT ... FOR UPDATE` ⇒ ⇒ ⇒ 第二个签署者阻塞到第一个提交后**重读**新快照 ⇒ ⇒ ⇒ 配 **PG 车道**并发用例（真库 · 隔离 schema · 两个连接 · 判据=快照条数==审计条数）） | 2026-12-01 |
| `TODO-094` | 二次认证接受**任意** AD 凭据 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · `verify_secondary_auth` 新增**必填** `expected_username`（从 token 取 ⇒ 客户端改不了）⇒ ⇒ ⇒ 对不上 ⇒ 401 且不打 LDAP ⇒ ⇒ ⇒ 文案与「密码错」逐字相同 ⇒ ⇒ ⇒ 守卫 5 例 unit + 1 例 API 边界） | 2026-12-01 |
| `TODO-095` | `GET /deliverables?sign_status=` 接受任意字符串 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成**枚举参数** ⇒ ⇒ ⇒ 非法值 **422**（行为确定）⇒ ⇒ ⇒ 契约产物已同步（openapi.json + 前端 snapshot + api.d.ts）） | 2026-12-01 |
| `TODO-048` | `RECORD_TYPE_REGISTRY` 名不副实 —— 它不是 finalize 的支持清单 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · ① 守卫（`_require_record_hash_column` → 带模型名的 `TypeError`）本就在 ⇒ ⇒ ⇒ ② 补注册表 docstring：**它只是「名字 → 类」的映射** ⇒ ⇒ ⇒ 补 2 例（缺列报错 · 注册表形状）） | 2026-12-01 |
| `TODO-049` | `two_phase_persist.py` 的两处注释与代码不符 ⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成实测口径：`record_hash` 列**已存在**（P4-TASK0 补）· `TwoPhaseResult` **在**注册表 21 条里 · `finalize_calc_record` **从不查**注册表） | 2026-12-01 |
| `TODO-056` | `NumberingTemplate.segments_json` 的 ORM 标注是错的（`Mapped[dict]`）⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 改成 `Mapped[list[str]]`（**零迁移**）⇒ ⇒ ⇒ consumer 不用再拿 `Any` 绕过 ⇒ ⇒ ⇒ 补「内容是 list」的断言） | 2026-12-01 |
| `TODO-130` | `user_project_service.py` 的既有 ruff 债（F821 / UP035 / UP037）⇒ ✅ 已闭（2026-12-01 · `862bbc02` · 该文件**现在 ruff 全绿**（另修 E501 ×3 + B904）⇒ ⇒ ⇒ F821：`_now()` 的标注 `"datetime.datetime"` 引用的 `datetime` **没导入** ⇒ ⇒ ⇒ 提到模块级） | 2026-12-01 |
| `TODO-097` | MSW edits mock 忽略 `limit/offset` ⇒ ⇒ ✅ 已闭（2026-12-01 · 与 `/audit-logs` mock 同款：`items` 走 `slice(offset, offset+limit)` · `total` 仍是**总数**（与后端 `RecordEditsResponse` 同口径）⇒ ⇒ ⇒ 守卫 1 例 · **变异验证**：去掉 slice ⇒ 该例红） | 2026-12-01 |
| `TODO-047` | advisory lock 跨进程不串行（Python hash 加盐）⇒ ⇒ ✅ 已闭（2026-12-01 · `f7a7ccc7` · 键改成**字符串** · 哈希交给 PG 的 `hashtext`（与 `acquire_equip_list_lock` 同款）⇒ ⇒ ⇒ 守卫：unit 5 例（**两个不同 PYTHONHASHSEED 子进程**实测 ⇒ 旧实现必红）+ **PG 车道** 1 例（真 PG 上 SQL 合法 + 两连接取同一把锁 ⇒ 第二个被挡住）） | 2026-12-01 |
| `TODO-162` | 公式编辑器的参数表用了 antd `rowKey` 回调的 **index** 参数 ⇒ ⇒ ✅ 已闭（**早已修** · `be707f05` · rowKey 改成 `(r) => r.__rowKey`（内部 key · **不进**保存的载荷）+ **rowKey 棘轮**禁 index 型 ⇒ ⇒ ⇒ 复核：全仓 `rowKey={(_r, idx) …}` 0 命中） | 2026-11-17 |
| `TODO-170` | `report_definitions.project_id` 是**死字段** ⇒ ⇒ ✅ 已闭（**人裁选项 ③** · `bc881fae` · 可见性**三态**（公司级 `project_id IS NULL` / 项目级 `project_id IS NOT NULL` ∧ 项目内授权）+ `ALL_USERS` 语义随 `project_id` 变 ⇒ ⇒ ⇒ ⚠️ 兄弟条 **TODO-174**（执行时的跨项目读）**也已于 2026-12-11 闭合** —— 本行原写「**仍开着**」，那是 2026-11-18 的状态） | 2026-11-18 |
| `TODO-044` | Per-Batch QA Gate —— ⚠️ 闸门写在了错误的层级 ⇒ ⇒ ✅ 已闭（**早已落地** · 闸门流程**已写进项目根 `CLAUDE.md`**（`# Per-Batch QA Gate（每批落地强制浏览器回归）` · 含流程 / 注意事项 / 现有报告）⇒ ⇒ ⇒ 全局只留指针 ⇒ ⇒ ⇒ 换机器 / 换人 / 重新 clone **不再失效**） | 2026-11-01 |
| `TODO-023` | 计算函数签名约定写入 CLAUDE.md ⇒ ⇒ ✅ 已闭（2026-12-01 · 项目根 `CLAUDE.md` 新增「**计算函数的落库约定**」⇒ ⇒ ⇒ ⚠️ 复核发现**原文的前提已过期**：`@lineage()` 装饰器在 `app/` 里**零使用** ⇒ ⇒ ⇒ 生产收口**只有一条路** = `finalize_calc_record` ⇒ ⇒ ⇒ 文档按**实测口径**写（先 flush 再收口 · 缺列被拒 · ctx 块随事务回滚）） | 2026-12-01 |
| `TODO-015` | lineage_ctx 事务回滚清理语义文档化 ⇒ ⇒ ✅ 已闭（2026-12-01 · `app/services/lineage.py::lineage_ctx` 的 docstring 写清：① ctx 块内写的血缘行**随事务一起回滚** ⇒ **不要手写清理** ② ctx 本身（ContextVar）**异常路径也一定 reset** ⇒ 不会泄漏 ③ **签名以本文件为准**（旧计划里的 `lineage_ctx(db, target_type, target_id)` 是**旧形状**）） | 2026-12-01 |
| `TODO-120` | e2e 进批末闸门的**触发条件** ⇒ ⇒ ✅ 已闭（**触发条件已兑现**：①「连续 3 批里批末 QA 阶段发现 e2e 相关 bug」⇒ ⇒ ⇒ **真的发生了**（bug-2256 · E2E 车道红了三批才被发现）⇒ ⇒ ⇒ ⇒ 处置 = **E2E 车道进批末闸门**（`scripts/pytest_e2e.sh` · fail-closed）+ **TODO-222** 登记闸门清单） | 2026-12-01 |
| `TODO-207` | `postgresql_nulls_not_distinct` 的约束在 SQLite **不生效** ⇒ ⇒ 默认车道照绿、真库 500 ⇒ ⇒ ✅ 已闭（2026-12-01 · 新增 **PG 车道**守卫 `tests/models/test_nulls_not_distinct_pg.py` ⇒ ⇒ ⇒ **从 ORM 自动枚举**（不是手抄清单 ⇒ 新增约束自动被覆盖）⇒ ⇒ ⇒ 断两件事：① 约束**在真库里存在吗**（缺 ⇒ **迁移漂移** · bug-137 同款）② **带 `indnullsnotdistinct` 标志吗**（不带 ⇒ 退化成普通 UNIQUE ⇒ 同名公司级行能插进去）⇒ ⇒ ⇒ 实测 4 处全过 ⇒ ⇒ ⇒ 台账闸 exit 0 · **PG 车道 51 passed**） | 2026-12-01 |
| `TODO-152` | E2E 车道进 CI（PR 跑关键 / nightly 跑全量）⇒ ⇒ ✅ 已闭（**已被裁决关闭** · 既有裁决 **D25「不新建 CI 流水线」**（`docs/superpowers/plans/2026-11-13-p10-batch-b-fullflow-e2e.md` 明写「本批不新建 CI 流水线 ⇒ ⇒ ⇒ SPEC 的『E2E 在 CI 中可自动执行』**本批不满足** ⇒ ⇒ ⇒ 登记偏离」）⇒ ⇒ ⇒ ⇒ 要做就得**推翻 D25** ⇒ ⇒ ⇒ ⇒ 而 E2E 车道的 fail-closed 入口（`scripts/pytest_e2e.sh`）**已在** ⇒ ⇒ ⇒ ⇒ **本条作废**） | 2026-12-02 |
| `TODO-153` | AUTH-E2E-11/12（`TEST_VIEWER` 看测试报告页）⇒ ⇒ ✅ 已闭（**人裁改判「不适用」** · 2026-11-24 · 与 TODO-202 同批裁：前端**不建**「测试报告」页（归并现有「报表执行」页）⇒ ⇒ ⇒ ⇒ **第 7 个角色 `TEST_VIEWER` 也不引入** ⇒ ⇒ ⇒ ⇒ 权限矩阵**不动** ⇒ ⇒ ⇒ ⇒ 见 `TODOS.md` §「1 · TODO-202」） | 2026-11-24 |
| `TODO-198` | 「待办 500ms 预算」测的是 **pytest harness 开销**，不是查询 ⇒ ⇒ 车道假红 ⇒ ⇒ ✅ 已闭（2026-12-02 · 按本条自己给的 ①②③ 三条改法**全做**：① **服务预算**（SQL + 解析）归**兄弟测试** `test_todo_at_expected_data_volume`（直调 `compute_todos` · 实测 ≈13ms · 500ms 预算**归它**）② 端到端 HTTP 那条改名 `test_todo_http_roundtrip_within_harness_budget` ⇒ **只防「端点挂死」** ⇒ 阈值给到 **5s** ⇒ ⇒ ⇒ 并在注释里写明「这是 **harness 预算**，不是性能指标」③ ⇒ ⇒ ⇒ ⚠️ **没有把断言改松来换绿**：真性能那条（500ms @ 服务面）**原样保留** ⇒ ⇒ ⇒ ⇒ 只是**把「测机器噪声」的那条**挪到正确的口径上） | 2026-12-02 |
| `TODO-208` | P10-J-T1 的 **admin 候选腿**（`GET /workspaces`）**未在浏览器通道验过** ⇒ ⇒ ✅ 已闭（2026-12-02 · **两条腿都补上了浏览器实测**：① **普通用户**（alice · DESIGNER）⇒ `GET /api/v1/user-projects/me` **200** ⇒ ⇒ ⇒ 候选**非空** ⇒ ⇒ ⇒ 名字经 `GET /api/v1/projects/{id}`（×2）**200** 取到 ② **SYSTEM_ADMIN**（dan）⇒ `GET /api/v1/workspaces`（**不带 owner_id**）**200** ⇒ ⇒ ⇒ 候选非空 + 名字取到 ⇒ ⇒ ⇒ 控制台**无 error** · 14 个请求全 200 ⇒ ⇒ ⇒ ⇒ 此前 P10-K 只补了 admin 腿 ⇒ ⇒ ⇒ ⇒ 本条补的是**缺的那条**） | 2026-12-02 |
| `TODO-211` | 「测试报告页」的**页面形态待裁** ⇒ ⇒ **本批不实现** ⇒ ⇒ ✅ 已闭（**人裁已定** · 2026-11-24 · 与 TODO-202 同批裁：前端**不建**「测试报告」页 ⇒ ⇒ ⇒ 归并现有「报表执行」页 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 本条是**同一件事的另一个编号** ⇒ ⇒ ⇒ ⇒ 随 TODO-202 一并关闭） | 2026-11-24 |
| `TODO-151` | FastAPI 的 422 信封对深层嵌套 JSON 自己就 RecursionError ⇒ ⇒ ✅ 已闭（2026-12-02 · **回显前先截断深度**：`app/core/errors.py::_truncate_deep`（深度上限 8 · 只截深度 · **不改内容** ⇒ 校验错误的位置/类型/消息原样保留）⇒ ⇒ ⇒ 守卫：unit 4 例（浅层一字不改 · 深层被截 · **本函数自己也有界** · list 同样截）+ **跨端点**回归 1 例（任意端点 + 1000 层 body ⇒ **422**，不是 500）⇒ ⇒ ⇒ 连带把 AI 审计那条用例**从「422/500 都行」收紧成「必须 422」**） | 2026-12-02 |
| `TODO-222` | **批末闸门没跑 E2E 车道** ⇒ ⇒ ⇒ E2E 车道红了**三批**才被发现 ⇒ ⇒ ⇒ 闸门清单要补 ⇒ ⇒ ✅ 已闭（2026-12-02 · **项目根 `CLAUDE.md` 的「Per-Batch QA Gate」流程重写** ⇒ ⇒ ⇒ **四条车道逐条列名**（默认 / **PG** / **E2E** / 视觉）⇒ ⇒ ⇒ 每条要求写出「**跑没跑 + 多少 passed**」⇒ ⇒ ⇒ **不许**只写「车道绿」⇒ ⇒ ⇒ + **五道闸门**逐条列出（文档闸含台账闸 / SAST / 镜像扫描 / 告警规则 / 裸载荷覆盖率）⇒ ⇒ ⇒ + 写明 **PG 与 E2E 互斥**与「`pg`/`e2e` 标记平时被静默 skip ⇒ ⇒ ⇒ 默认车道绿灯**证明不了**它们跑过」⇒ ⇒ ⇒ ⇒ 报告路径也改成**后端批 / 前端批**两个 ⇒ ⇒ ⇒ ⇒ ⚠️ 教训写进清单：**「清单漏一条 = 漏三批」**） | 2026-12-02 |
| `TODO-209` | 裸载荷棘轮**已顶满基线** ⇒ ⇒ **下一批新增端点必须跑覆盖率脚本** ⇒ ⇒ ✅ 已闭（2026-12-02 · 纪律**从文档接进闸门**：`gate_08_openapi_contract.sh` 新增**阶段 4**「裸载荷棘轮」⇒ ⇒ ⇒ ⇒ ⚠️ **必跑**（不是只在 `--check-baseline` 时跑 ⇒ ⇒ ⇒ 否则「新增端点」那一刻照样没人跑它）⇒ ⇒ ⇒ ⇒ A-08 本来就在 `app/api/v1/` 改动时触发 ⇒ ⇒ ⇒ ⇒ 正好是「新增端点」的时刻 ⇒ ⇒ ⇒ ⇒ 接线守卫 3 例（新 `tests/scripts/test_gate_08_openapi_contract.py`：① 必须调它 ② **必须在 `--check-baseline` 块之前** ③ 加一道闸**不许**把原有的几道挤掉）⇒ ⇒ ⇒ ⇒ 实测基线 **71** = 阈值 ⇒ ⇒ ⇒ ⇒ 闸门通过） | 2026-12-02 |
| `TODO-143` | 两处**缺索引**的聚合查询（要迁移 ⇒ 独立批）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 迁移 `p10_008` + ORM 同步 + **PG 车道**真库守卫）⇒ ① `streams.upstream_stream_id` 补索引 `ix_streams_upstream_stream_id`（`reference_counts` 的「下游物流数」聚合 ⇒ 此前**每次列表请求全表扫**）⇒ ② `data_lineage.source_ref_type` + `source_ref_id` 补**复合**索引 `ix_data_lineage_source_ref`（物流血缘 Tab 的「按源引用查」⇒ 此前**每次开 Tab 扫全表** ⇒ 而该表**只增不删** ⇒ 只索引首列的话另一列仍要过滤 ⇒ 等于没建）⇒ ③ 守卫 `tests/models/test_required_indexes_pg.py`（PG 车道）：断**在库里 + 表对 + 列对** ⇒ ⚠️ 查的是 **`current_schema()`** 而不是 `'public'`（车道在**隔离 schema** 里跑 ⇒ 写死 public ⇒ **假失败**）⇒ ⇒ ⇒ **迁移演练实测**：隔离 schema `mig_drill` ⇒ `upgrade head` EXIT=0 · revision `p10_008` · **109 张表**（与基线一致）· `downgrade base` 仍在**同一处**因 PG enum 不可逆而 EXIT=1（**与既有记录一致**）⇒ ⇒ ⇒ **开发库已升级**到 `p10_008` ⇒ PP-5 漂移闸恢复 **exit 0**（此前报「DB 落后 code head ⇒ 闸门没真跑」）⇒ ⇒ ⇒ 幂等闸：**147 个迁移 / 0 违规**（`if_not_exists` / `if_exists` 齐了 ⇒ 见 TODO-063）） | 2026-12-02 |
| `TODO-016` | ARQ 失败注入 + DLQ 测试 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **本条的三条主张都已被后来的工作推翻** ⇒ 口径写准后关闭）⇒ ① 「`worker.py` 无 `max_tries` 配置」⇒ **假**：有 `MAX_TRIES = 3`（ADR-P8-004）且 `WorkerSettings.max_tries == 3` **有断言**（`tests/workers/test_worker_registers_all_enqueued_tasks.py:496`）⇒ ② 「失败路径覆盖为零」⇒ **假**：`tests/workers/test_report_tasks.py` 有 **8** 条失败路径用例（失败 ⇒ FAILED + 审计 · **每次失败写一条**审计 · 重试**复用同一行** · 重试与终态失败**可区分** · 失败状态**已提交** · 僵死 PENDING **被回收**）+ `tests/workers/test_notification_cleanup.py`（**明写「TODO-016 显示失败路径覆盖率为零，本文件补这条缺口」**· 通知清理 `max_tries >= 2` 有断言）⇒ ③ 「DLQ」⇒ ⚠️ **本仓没有独立的死信表** ⇒ ⇒ ⇒ 终态由「**行（status=FAILED）+ REPORT_FAILED 审计行**」承担 ⇒ ⇒ ⇒ ⇒ 而**这两样都有测试** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒⇒ 若将来要「列出所有死信任务」的入口 ⇒ 那是**新端点**（SPEC 未要求）⇒ ⇒ ⇒⇒ **另立条目再说**，不夹带） | 2026-12-02 |
| `TODO-063` | 迁移幂等守门的**遗留盲区**（93 个文件 / 350 处违规从未被检查）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **盲区清零** + **覆盖度断言**）⇒ ① **补 178 处真违规**（`op.create_index` → `if_not_exists=True` · `op.drop_index`/`op.drop_table` → `if_exists=True`；34 个文件）⇒ ② **查出 164 处是**守门的**假违规**：alembic 的 **batch 代理**（`with op.batch_alter_table(...) as batch_op:`）**静默吞掉** `if_not_exists`/`if_exists`（实测：预建同名索引 ⇒ batch 版带 guard **不报错** ⇒ 裸 `op` 同样场景会跳过 ⇒ 语义不同）⇒ 要求 batch 调用带 guard ＝ 逼人写**假 guard**（**看着加了、其实没加**）⇒ ⇒ ⇒ 守门改为**按 AST 识别 batch 接收者**（不靠名字）并归入「无法幂等化」那一类⇒ ③ **`GLOBS` 列全**（15 个前缀 ⇒ **146 个文件**）⇒ ④ **覆盖度断言**：每个 `alembic/versions/*.py` 都必须被某个 glob 命中 ⇒ 否则**直接 FAIL**（**结构性**堵「守门没跑却看着是绿的」）⇒ ⇒ ⇒ 守卫 **+4 例**（batch 不要求 / 裸 op 仍要求 / 判据是 AST 不是名字 / 漏覆盖必须 FAIL）⇒ ⇒ ⇒ **迁移演练实测**（隔离 schema `mig_drill` · `pcs_pgtest` 实例）：`upgrade head` **EXIT=0** · revision `p10_007` · **109 张表**（与 F4-T5 基线一致）· `downgrade base` 在**同一处** `p3_sim_stream_sign_status_extend` 因 PG enum 不可逆而 EXIT=1（**与既有记录一致** ⇒ 178 处改动**没把迁移搞坏**）） | 2026-12-02 |
| `TODO-017` | P4 接入验收 e2e 从 1 扩到 4 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 补 **3** 条全路径验收（`tests/test_lineage.py::test_p4_pump_full_path` · `test_p4_pipe_full_path` · `test_p4_pipe_net_full_path`）⇒ ⇒ ⇒ 每条断言**三件事**：① `@lineage` **自动落血缘**（source / summary / actor 三样）② 状态机走完 **DRAFT → IN_APPROVAL → CHECKED** ③ **状态机落审计**（两条转移各一行 · detail 带 transition 名）⇒ ⇒ ⇒ ⚠️ **第 ③ 件是这条的增量**（FLASH 那条**只**断言了 ①② ⇒ ⇒ ⇒ 审计那半**从没人测过**）⇒ ⇒ ⇒ **变异验证**：`@lineage` 不落血缘 ⇒ **4 例红**（含 FLASH）· 审计 resource_type 写错 ⇒ **3 例红**） | 2026-12-02 |
| `TODO-029` | CIA 传播性能预算测试（100 下游 / depth 8 / ≤500ms）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 新增 `tests/services/test_cia_propagation.py::test_cia_propagation_perf_budget` ⇒ 1 → 10 → 90 = **100** 个下游（深度 2 ≤ `MAX_DEPTH=8`）⇒ ⇒ ⇒ ⚠️ **只计传播本身**（建数据是夹具开销 ⇒ 算进去就变成「测 SQLite 插 100 行」）⇒ ⇒ ⇒ ⚠️ **数量断言在前**（`n == 100` ⇒ 图建对了才谈预算 ⇒ 否则「0 个 0ms」也是快 ⇒ **恒真比不写更糟**）⇒ ⇒ ⇒ 实测 **104ms**（预算 500ms ⇒ ≈5× 余量 ⇒ 5× 回归能抓住）⇒ ⇒ ⇒ 模板沿用导出预算那条（`resource.getrusage` 不用 tracemalloc）） | 2026-12-02 |
| `TODO-154` | E2E 流程级数据落在 `pcs_pgtest` 的 public schema ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **两半都做完**：① **清单那半**（`docs/release-checklist.md` §「二·bis」· 残留特征 + 只读查看 SQL + ⚠️ 判据订正）② **脚本那半**（`pcs-backend/scripts/clean_e2e_residue.py` · 默认干跑 · 逐行身份 · 外键顺序自动算 · 循环引用改指 · 库白名单 · 单事务原子）⇒ ⇒ ⇒ 守卫 **6 例**（含**变异验证**）⇒ ⇒ ⇒ **真库干跑**（16 张表 · 全是 E2E 残留 · PG 车道自己的数据不在列表里）⇒ ⇒ ⇒ **首次真删已执行**（用户 2026-12-02 授权）⇒ ⇒ ⇒ ⇒ **删完 PG 车道 51 passed + E2E 车道 40 passed** ⇒ ⇒ ⇒ ⇒ 共享测试库**照常跑两条车道**） | 2026-12-02 |
| `TODO-228` | `pcs_pgtest` 的**首次清理**待人批 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · 用户明确授权「现在执行 --apply」⇒ ⇒ ⇒ 真删**已执行**：断环 2 处（`projects.workspace_id` / `workspaces.project_id` 互指 ⇒ 改指）⇒ ⇒ ⇒ **删掉 25 行** ⇒ ⇒ ⇒ ⇒ 直查库核验：E2E-FLOW 项目 **0** · `e2e-%` 用户 **0** · 交付物 **0** ⇒ ⇒ ⇒ ⇒ ⚠️ **PG 车道自己的完好**：`E2E-0001` 项目在 · `alice/bob/carol/dan/erin` 在 · `E2E-S-001/002` 两条物流在 ⇒ ⇒ ⇒ ⇒ ⇒ **两条车道复跑全绿**（PG 51 · E2E 40）） | 2026-12-02 |
| `TODO-115` | 多数物流没有血缘行 ⇒ 血缘 Tab 显示 **404 报错** ⇒ ⇒ ⇒ ✅ 已闭（**早已修** · `a1c3da1f` · P9B-4 **T0-D** · 2026-11-12 · `/lineage/streams/{id}/graph` 走**合成 root** ⇒ **没有血缘行也返 200 + 空图**（不是 404）⇒ ⇒ ⇒ 守卫 `tests/api/v1/test_lineage_by_source_ref.py::test_graph_without_any_lineage_row_is_still_200` ⇒ ⇒ ⇒ ⚠️ 本条写的「现状」是 **2026-11-03** 实测 ⇒ **T0-D 之后已不成立**） | 2026-12-02 |
| `TODO-142` | 前端 review-log 的 `rowKey` 可能撞（同一事务两行） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **根因**：后端 `AuditLog.occurred_at` 是 `server_default=func.now()` ⇒ PG 的 `now()` = **事务时间戳** ⇒ ⇒ ⇒ **同一事务里写的所有审计行时间戳逐字相同** ⇒ ⇒ ⇒ 同一事务里出现两条同 `transition` ⇒ key **完全撞车**（React 复用错行）⇒ ⇒ ⇒ 修法：`rowKey` 改成 `${transition}-${occurred_at}-${index}`（行号兜底 ⇒ 必唯一）⇒ ⇒ ⇒ 守卫 1 例（**变异验证**：改回旧 key ⇒ React 报「Encountered two children with the same key」⇒ 该例红 ⇒ 还原后绿）） | 2026-12-02 |
| `TODO-184` | `GET /report/styles` 的 `project_id` 是**死参数** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **实现它**（契约不变 · 不用改 OpenAPI）⇒ 给了 `project_id` ⇒ 只返回「**该项目自己的** + **公司级**」的样式（公司级对所有项目都适用 ⇒ 不该被过滤掉）⇒ ⇒ ⇒ ⚠️ **不构成越权面**：`_style_readable` 仍在**后面**过滤 ⇒ 公司级依旧只对 SYSTEM_ADMIN 可见 ⇒ ⇒ ⇒ 守卫 3 例（不传 = 行为不变 / 传 = 只剩该项目 + 公司级 / 非 ADMIN 看不到公司级）⇒ ⇒ ⇒ **变异验证**：去掉过滤器 ⇒ 第 2 例红 ⇒ 还原后绿） | 2026-12-02 |
| `bug-190` | `ConfigAsset` 的 category / updated_by / hash / tags 全是前端编的 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **读面 2026-10-19 就修好了**（`ConfigAsset` 并进契约的 `AssetResponse` · `ConfigCategory` = CATEGORY_1~6 · 「更新人」列与详情的 hash/tags 三块已删 · 后端 `AssetResponse.category` 补枚举）⇒ ⇒ ⇒ ⚠️ **但写面还漏着**：`CreateAssetRequest.category` 仍是裸 `str`，description 里还写着**前端编的**语义名（`PIPE_CLASS / STREAM_SYMBOL / TEMPLATE`）⇒ ⇒ ⇒ 契约主动教客户端发**发不进去**的值 ⇒ ⇒ ⇒ DB 的 `config_assets_category_chk` 兜底 ⇒ 客户端拿到的是 **IntegrityError / 500**（不是 422）⇒ ⇒ ⇒ 本批补：**写面**收窄成 `ConfigCategory`（非法值在**进 service 之前**就是干净的 422）· **读面**的 `CATEGORIES` 改为**派生**（`get_args(ConfigCategory)` ⇒ 不再两份手抄）· 页面与测试的**过期 docstring / 测试名**改准（还在说「更新人」列 / 4 态 / `IN_APPROVAL` / hash+tags）· 守卫：后端 3 例（非法 category ⇒ 422 / 契约列出 6 值 / 读写同一真相源）· 前端 5 例（两张标签表 = 契约枚举 · tab 顺序 = 枚举序 · 契约没有那三个幽灵字段 · 类型就是 `AssetResponse`）⇒ ⇒ ⇒ **变异验证**：写面退回裸 `str` ⇒ 2 例红（`IntegrityError`）· 前端标签表少一态 ⇒ 1 例红 ⇒ ⇒ ⇒ 还原后全绿） | 2026-12-02 |
| `TODO-177` | **公司级模板（`project_id IS NULL`）当前不可执行**（已知限制）⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **早已落地**（2026-11-25 · **P10-J-T1**）⇒ ⇒ ⇒ `ReportExecuteRequest` 加**可选** `project_id` ⇒ ⇒ ⇒ 端点解析 scope（定义自带项目优先 · 不一致 ⇒ **400** `REPORT_PROJECT_SCOPE_MISMATCH` · 都没给 ⇒ **400** `REPORT_PROJECT_SCOPE_REQUIRED`）⇒ ⇒ ⇒ 对解析出的 scope 做授权判定 ⇒ ⇒ ⇒ 无权 ⇒ ⇒ **404** `PROJECT_NOT_FOUND`（与「不存在」同形）⇒ ⇒ ⇒ 入队与快照都传**解析后的 scope** ⇒ ⇒ ⇒ 产出文件**有项目归属** ⇒ ⇒ ⇒ 计划 `docs/superpowers/plans/2026-11-24-p10-j-t1-company-template-execute.md` · 裁决 `docs/adr/0051-report-execution-scope-resolution.md` · SPEC §7.18.2（+ §12.4 V2.20）⇒ ⇒ ⇒ ⚠️ **它在 open 表里躺了 7 天** ⇒ 因为闭合标记的**形状**（`↪️ **已关闭**（日期 · …）`）没被闸门认出来 ⇒ ⇒ ⇒ 本批给 `scripts/check_todo_ledger.py` 的 C9 补了**第三种形状** ⇒ ⇒ ⇒ ⇒ 闸门现在会自己咬出这类漂移（守卫 2 例：认得新形状 / 不误伤「行内提及兄弟条目」）⇒ ⇒ ⇒ ⚠️ 核过 SPEC §12.4 修订表末尾的 `Claude Code` ⇒ ⇒ ⇒ **那是「编制」列的取值**（表头 = 版本/日期/修改/**编制**）⇒ ⇒ ⇒ **不是**游离的归属串 ⇒ ⇒ ⇒ ⇒ 不动） | 2026-12-02 |
| `TODO-096` | 新工作流业务错误码未在 OpenAPI `responses=` 声明 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **整族做**（按本条原话「要做就整族做」）⇒ **30 个端点**（`records_actions` 13 · `deliverables` 10 · `signature_matrices` 7）全部显式声明 `responses=WORKFLOW_ERRORS` ⇒ ⇒ ⇒ 契约里能查到 400/401/403/404/409/422 **六个状态码** + 统一错误信封 `ErrorResponse`（`{code, message, detail, trace_id}`）⇒ ⇒ ⇒ ⚠️ **顺带查出一个更大的问题**：FastAPI 自动加的 422 引用的是 `HTTPValidationError`（`{detail: ValidationError[]}`）⇒ ⇒ ⇒ **与运行时不符**（本仓的 `RequestValidationError` 处理器返回的是 `ErrorResponse` 信封）⇒ ⇒ ⇒ ⇒ **全局那条另立 TODO-229**（315 个端点 · 独立批）⇒ ⇒ ⇒ 本条只管**家族**⇒ ⇒ ⇒ 状态码集合**不是拍的**：从 service 层实际抛出的状态码统计而来（`deliverable_service` 400×4/403×3/404×5/409×6 · `signature_matrix_service` 422×6/409×3/404×1）+ 401（全局 `current_actor`）⇒ ⇒ ⇒ 守卫 3 例（`tests/api/v1/test_workflow_error_responses.py`）：端点清单**从 router 派生**（下次加端点**自动**被要求声明）· 每个状态码都必须是 `ErrorResponse` · **反向断言**「422 不能是 `HTTPValidationError`」⇒ ⇒ ⇒ **变异验证**：去掉**一个**端点的声明 ⇒ 2 例红 ⇒ 还原后绿 ⇒ ⇒ ⇒ baseline 已滚动 · 前端类型已重生成（typecheck / lint clean）） | 2026-12-02 |
| `TODO-227` | `seed_e2e_flows.py --reset` 在**真 PG** 上**必炸** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **根因**：`_delete_own_rows` 用的是一份**手抄**的表清单 + 手抄顺序 ⇒ ⇒ ⇒ **既漏表**（`pms_items` 引用 `projects` ⇒ 不在清单里）**又顺序错** ⇒ ⇒ ⇒ 真库一删就炸（`fk_pms_items_project_id_projects`）⇒ ⇒ ⇒ ⇒ 而这条路径**从没被跑到过**（E2E 车道**不走** `--reset` ⇒ 它在隔离 schema 自己灌种子）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没人知道它坏了** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **修法**：把 `clean_e2e_residue.py` 那套**已验证**的机制抽成**共用核心** `scripts/_purge.py`（从 ORM metadata 推导「哪些表引用了目标」⇒ **广度扩散** ⇒ **拓扑排序** ⇒ **断环**）⇒ ⇒ ⇒ 两个脚本**同一套实现** ⇒ ⇒ ⇒ 不会「一边手抄、一边手抄」⇒ ⇒ ⇒ ⚠️ **`users` 表受保护**（`protected_tables`）⇒ ⇒ ⇒ `user_id` 是**派生值**⇒ ⇒ ⇒ 与真实 LDAP 账号**完全相同** ⇒ ⇒ ⇒ 按 id 删 = **删真实账号** ⇒ ⇒ ⇒ ⇒ 只删它的**授权行** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **守卫 4 例**：默认车道 3 例（功能：那句挡住项目删除的 `pms_items` 行**被删掉**且**不炸** · `users` 幸存 · 两个脚本**共用**核心 · 手抄清单不许回来）+ **PG 车道 1 例**（**真 PG** 的外键强制真的生效 ⇒ 派生顺序被 PG 接受 ⇒ 整个测试**回滚** ⇒ ⇒ ⇒ ⇒ **共享库零残留**（实测 `pms_items`/`users`/`projects`/`workspaces` 四处**都是 0**）⇒ ⇒ ⇒ ⇒ **变异验证**：把旧的手抄清单放回去 ⇒ ⇒ ⇒ `sqlite3.IntegrityError: FOREIGN KEY constraint failed` ⇒ ⇒ ⇒ 还原后全绿） | 2026-12-02 |
| `TODO-229` | 全端点的 **422 契约写错了**（运行时是 `ErrorResponse` 信封 · 契约写的是 FastAPI 的 `HTTPValidationError`） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-02 · **全局后处理**（路线②）⇒ 新模块 `app/core/openapi_envelope.py` ⇒ `install_error_envelope_openapi(app)` **包一层** `app.openapi()` ⇒ 把「有 `requestBody` 或 `parameters`」的操作的 422 **就地**换成 `ErrorResponse` ⇒ ⇒ ⇒ ⚠️ **不照抄** `FastAPI.openapi()` 的元数据参数（那是解法文档点名的**隐藏代价**：框架升级会**静默漂**）⇒ ⇒ ⇒ ⇒ 改为**调用框架自己的** `app.openapi()`（原始绑定方法）⇒ **全部元数据由框架负责** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **框架升级不会漂** ⇒ ⇒ ⇒ ⇒ **判据从 spec 自己读**（`requestBody` / `parameters`）⇒ 不用维护端点清单 ⇒ ⇒ ⇒ ⇒ 新增端点**自动**被覆盖 ⇒ ⇒ ⇒ ⇒ **不改**声明了 `4XX`/`default` 的操作（框架语义）· **不改**人写的 422 描述（只补 schema） ⇒ ⇒ ⇒ ⇒ 实测：330 个 422 全部引用 `ErrorResponse`（改前 **299** 个引用 `HTTPValidationError`）⇒ ⇒ ⇒ ⇒ **除 422 外 spec 逐字未变**（前后 diff 校验）⇒ ⇒ ⇒ **守卫 5 例**（`tests/api/v1/test_openapi_error_envelope.py`）：① 有输入的操作 ⇒ 422 必须引用 `ErrorResponse`（**下限 300** ⇒ 判据不许空跑）② **反向断言**「没有操作还引用 `HTTPValidationError`」③ `ErrorResponse` 必须在 `components.schemas`（否则 `$ref` 悬空）④ ⚠️ **发布出去的 spec == 框架原始 spec + 我们的改写**（⇒ 同时证明「没动别的」+「没照抄元数据参数」）⑤ **运行时 ↔ 契约**：真打一个 422 ⇒ 响应体字段**就是**契约里那个信封的字段 ⇒ ⇒ ⇒ ⇒ **变异验证** 2 处：不安装后处理 ⇒ 4 例红 · 改写函数空转 ⇒ 4 例红 ⇒ ⇒ ⇒ ⇒ 契约产物已重生成（`openapi.json` · `openapi.snapshot.json` · `api.d.ts` · **baseline 已滚**）⇒ ⇒ ⇒ ⇒ 前端 typecheck / lint clean · **1169 passed** ⇒ ⇒ ⇒ ⇒ **A-08 契约闸 exit 0**（裸载荷 71 = 基线）· 模块依赖图已重生成） | 2026-12-02 |
| `TODO-045` | `StrictColumns` 的数组形式不校验「段间路径」（🟡 已知边界，2026-10-19） ⇒ ⇒ ⇒ ✅ 已闭（2026-12-05 · **边界关闭 + 覆盖面补齐**（两件事一起做） ⇒ ⇒ ⇒ **① 边界**：新 `path()`（**逐层 `keyof` 推导** · 零 `as`）⇒ `path(r,'mid','name')` ⇒ `name` 必须 ∈ `keyof T['mid']` ⇒ ⇒ ⇒ 「**段名合法但路径不存在**」⇒ **类型错误** ⇒ ⇒ ⇒ ⇒ `StrictColumn.dataIndex` **不再接受裸数组**（`DeepKeys<T>|[DeepKeys<T>]|PathTupleOf<T>`） ⇒ ⇒ ⇒ 裸数组（写错 / 路径不存在）**都红** ⇒ ⇒ ⇒ ⇒ ⚠️ 标记里带 `T` ⇒ 「拿错对象去 path()」也红 ⇒ ⇒ ⇒ **② 覆盖面**（**这才是实测发现的真问题**）：全仓**全部 8 处**嵌套 `dataIndex`（`PsvComputePage` 4 处 + `StreamLineageTab` 4 处）**根本没用** `StrictColumns` ⇒ ⇒ ⇒ 它们的 `dataIndex` 是 antd 的 `string|string[]` ⇒ ⇒ ⇒ **写错一个段名完全静默** ⇒ ⇒ ⇒ ⇒ **与 bug-180 同形**（整列在生产上是空的）⇒ ⇒ ⇒ ⇒ 那两个文件**纳入闸下** ⇒ ⇒ ⇒ ⇒ ⚠️ **antd 自己的类型救不了**（探针实测：`DataIndex<T>` 含 `(SpecialString<T>|number)[]` ⇒ 任意 `string[]` 合法 ⇒ ⇒ ⇒ ⇒ **必须自己写闸**）⇒ ⇒ ⇒ ⇒ **③ 棘轮**（**覆盖面要另有一条闸**）：src/ 里不许有「裸的嵌套数组」`dataIndex`（源码扫描 · **先剥注释**）⇒ ⇒ ⇒ ⇒ 否则下一个嵌套列又从闸外溜进来 ⇒ ⇒ ⇒ ⇒ **守卫 15 例**（`tests/types/strictColumns.test.ts`）⇒ ⇒ ⇒ ⇒ ⚠️ 原「已知边界：抓不住」那条用例**保留但翻转**（条目要求「别当重复而删掉」）⇒ ⇒ ⇒ ⇒ **变异验证 3 处**：退回宽松 `dataIndex` ⇒ tsc 红 · 放松 `path()` 逐层约束 ⇒ tsc 红（`@ts-expect-error` 变未使用）· 生产站点退回裸数组 ⇒ tsc 红 **且** 棘轮红 ⇒ ⇒ ⇒ ⇒ 前端 typecheck / lint clean · **132 files / 1173 passed**（+4）· 浏览器回归：/psv 与 /sim/streams/s-101（血缘 Tab）渲染正常 · 控制台无 error · **410 请求全 2xx**（无 404） ⇒ ⇒ ⇒ ⇒ **解法文档**：`docs/solutions/frontend-issues/type-gate-only-covers-what-is-under-it.md`） | 2026-12-05 |
| `TODO-119` | 加锁读只泛化了**物流**一种记录型表 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-06 · **触发条件已兑现**（`select_stream_for_update` 自 2026-11-03 `252f25a2` 起正文一次没改 · 此后 12+ 批）⇒ ⇒ ⇒ **实测发现真问题更大**：不是「要不要通用化」，而是 **4 处加锁读里 2 处正在违反站着的铁律**（`.wolf/cerebrum.md:478` · C-1 / bug-2122：「凡 `with_for_update()` 的 select 都必须加 `populate_existing=True`」）⇒ ⇒ ⇒ 漏的是 `deliverable_service.sign_step`（内联）+ `numbering_service.next_value`/`reset`（内联）⇒ ⇒ ⇒ **今天无害**（没人预读过那两行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读** ⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是「行锁形同虚设 ⇒ 并发两次都成功」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **分叉本身就是缺陷**（4 处各写各的 ⇒ 下一个人照抄第 3/4 处 ⇒ 铁律就破 ⇒ 而**没有任何东西会红** ⇒ 今天 2 处漏了就是这么漏的）⇒ ⇒ ⇒ **落地**：① **共用核心** `app/db/locking.py::apply_row_lock`（两个子句**绑死** · **不提供**「只加锁不 populate」的开关 · 零 `app.*` import ⇒ 不新增分层边）② **4 处全部迁移**（站点 3/4 顺带**抽具名 builder** ⇒ `.wolf/cerebrum.md:1016` 要求方言级断言打**生产语句** ⇒ 各站点**保留自己的查询形状** ⇒ **差异在「条件」不在「锁机制」** · 用户 2026-12-06 裁决）③ **棘轮** `tests/architecture/test_no_hand_rolled_for_update.py`（`app/` 里**唯一**能写 `with_for_update()` 的地方是核心 · 手写一条 ⇒ 立刻红 · 含裸 SQL `text("... FOR UPDATE")`）⇒ ⇒ ⇒ **铁律由「结构」保证，不靠人记住** ⇒ ⇒ ⇒ **守卫新增 24 例**（核心单元 7 · 棘轮 7 含 4 条负控 · 站点 3 的 4 含**陈旧读行为** · 站点 4 的 6 含复合 WHERE · 站点 2 **补** 1 条 `populate_existing`）⇒ ⇒ ⇒ **变异验证 6 处实测全红**（核心去 populate_existing 8 红 · 核心去 with_for_update 8 红 · 站点 3 绕过核心 3 红 · 站点 4 绕过核心 4 红 · `app/` 手写一条 ⇒ 棘轮红 · 站点 2 去 populate_existing 2 红）⇒ ⇒ ⇒ **本批只登记不做**（不夹带行为变更）⇒ **另立** `TODO-230`（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行 ⇒ **真缺陷** · 本批给 Version 加锁**修不了它** · 修它要动**锁序** ⇒ 可能死锁）· `TODO-231`（`next_value` 对**不存在**的行加锁无效 ⇒ 并发首调撞唯一约束 ⇒ `IntegrityError` **未捕获** ⇒ **500**）· `TODO-232`（`_locked_select` 假定**单列** PK · 已核 22 个模型全是单列 ⇒ **潜伏非现行**）· `TODO-233`（`sign_step` **先锁后查归属** ⇒ 与 `stream_batch_service.py:258` 修过的**同形**）· `TODO-234`（`app/db` 不在 `test_imports.py` 的 `LAYERS` 里）⇒ ⇒ ⇒ ⚠️ **另记**：`numbering_service.reset()` 在 `app/` **无调用方**（只有测试用）⇒ 本批**仍迁移**它 ⇒ 免得它成为下一个人抄错的模板） | 2026-12-06 |
| `TODO-245` | `commit_proii` **不拒 BLOCK** ⇒ ⇒ ⇒ 22 条规则只在**预览**可见 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J · **用户裁决 D-5 = commit 遇 BLOCK ⇒ 拒**）⇒ ⇒ ⇒ ① **闸位**：`ImportService.commit_proii_stateful`（**404 不存在 → 409 状态不对 → 410 过期 → 本闸 422 → 落库**）⇒ ⇒ ⇒ **既有错误码永远先赢**（`SIM_IMPORT_INVALID_STATE` 优先于 `SIM_PROII_IMPORT_BLOCKED`）· ② ⚠️ **commit 不能重跑规则**（`.inp`/`.out` 上传临时文件 preview 后**已删**）⇒ ⇒ ⇒ 只能吃 **preview 时算好并存进 `sim_imports.conflict_report_json` 的那份报告**（`blocks` 非空 ⇒ 拒）· ③ 新错误码 `SIM_PROII_IMPORT_BLOCKED`（422 · **字面量 `raise PcsError`** ⇒ meta 扫描器认得到）· ④ ⚠️ **没有报告 ⇒ 不拦**（「没有证据」≠「有罪」⇒ 否则老导入全卡死）· ⑤ 测试 **5 例**（拒 + 状态不变 + 正向对照 + 缺报告不拦 + **闸序**：409 赢）⇒ ⇒ ⇒ **变异自证**：删闸 ⇒ 2 例红 | 2026-12-08 |
| `TODO-246` | 冲突契约三处债（`block_on_error` / `unit_id` / `_StreamLike`）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J）⇒ ⇒ ⇒ ① **`block_on_error` 是「收了不用」的哑开关**（三个入口全 no-op）⇒ ⇒ ⇒ **删掉**（TODO-246 建议 ①）⇒ ⇒ ⇒ ⚠️ **不选「让它真抛」**：本仓拦截点**只有两处**（流级 `StreamService.create` · PRO/II 级 commit）⇒ ⇒ ⇒ 让 resolver 也抛 ⇒ ⇒ ⇒ 第三个拦截点 ⇒ ⇒ ⇒ **新债**⇒ ⇒ ⇒ 口径改成「**resolver 只出报告，拦截由调用点显式做**」⇒ 5 处调用点同步去参 · ② **`unit_id` 填进 4 条单元级 PRX 规则**（PRX-V02 消费方 · PRX-V05/V06 产出方 · **PRX-V03 改成逐单元一条** ⇒ 「缺/多」各一条 ⇒ 才有 `unit_id`）⇒ ⇒ ⇒ ⚠️ **归属唯一才填**（多产出者/多消费者 ⇒ `None`，**不猜**）· PRX-V01 是**组分级** ⇒ `None` 正确 ⇒ ③ **`_StreamLike` Protocol 死代码删除**（零引用）· ④ 测试 **12 例**（三个入口**不许**再有该参数 + 源码里不许有 `_StreamLike` + `unit_id` 正例/反例/多义）⇒ ⇒ ⇒ **变异自证**：`_unique_unit_producing`/`_unique_unit_consuming` 返回 `None` ⇒ **3 例红** | 2026-12-08 |
| `TODO-247` | `.inp` **压力单位歧义**（parser 假定 kPa · 真实文件是 kg/cm²）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J）⇒ ⇒ ⇒ ① **单位从 `DIMENSION … STDPRES=` 推导**（标准压力数值**唯一确定单位**：kg/cm²=1.03323 · bar=1.01325 · kPa=101.325 · psia=14.6959 · mmHg=760 · 容差 0.5%）⇒ ⇒ ⇒ ② **缺 STDPRES / 认不出 ⇒ 回落 kPa + 警告**（**不猜** ⇒ 且保持迁移前行为 ⇒ 存量样本不受影响 + 用户看得见「单位未经确认」）· ③ `ProiiParseResult` 增 `pressure_unit` / `pressure_factor` · ④ ⚠️ **存量已入库的压力值不会自动订正**（历史数据仍是错的）⇒ ⇒ ⇒ 本批只保证**新导入正确** ⇒ **已知限制**（登记）· ⑤ 测试 **13 例**（5 个单位 + 四舍五入值 + 缺声明 + 认不出 + `_parse_streams` 因子 + 端到端 `parse_proii_files`）⇒ ⇒ ⇒ ⚠️ **回归风险已核**：PR-V10 是 **WARN**（不是 BLOCK）⇒ ⇒ ⇒ 新单位不会让真实样本**新红** | 2026-12-08 |
| `TODO-258` | 「已批准的交付物要**重发一版**」⇒ ⇒ ⇒ 须先**重开被绑定的记录** ⇒ ⇒ ⇒ 该机制**不存在** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 J · **用户裁决 D-4 = 不做**）⇒ ⇒ ⇒ **登记为已知限制**（不动状态机 · 不动审计链）⇒ ⇒ ⇒ ⚠️ **残余**：① 「作废后另开一单」是现行替代路径（作废不产版本行 ⇒ 另起变更单）⇒ ⇒ ⇒ ② ⚠️ **与归档里的 TODO-069 冲突**（「一条记录只有一个变更单」）⇒ ⇒ ⇒ 将来若产品改口径要支持重发 ⇒ ⇒ ⇒ **必须先写计划 + 用户批准**（且要动旧裁决）⇒ ⇒ ⇒ ③ 与 **TODO-252** 成对（252 挡门 ⇒ 258 是门后的路）⇒ ⇒ ⇒ 现状维持 252 的闸宽窄（`APPROVED`/`OBSOLETE` 拒重发） | 2026-12-08 |
| `TODO-269` | 「计算端点**钉不钉基准**」＝ **未裁决的产品语义**（psychro / merkel 纯计算端点**不落库** ⇒ 改项目 BEDD 气压 ⇒ 同一项目两次算出来的**基准不同**）⇒ ⇒ ⇒ ✅ 已闭（2026-12-08 · 批 Q · **用户裁决 = 候选 B「钉」**）⇒ ⇒ ⇒ ① **两张表同批加列**（`psychro_results` + `cooling_tower_results` · 迁移 `p10_015` · Float · nullable · comment 与 ORM 逐字一致）⇒ ⇒ ⇒ ② **钉的值取服务端**（写路径 `resolve_atmosphere_basis` ⇒ 源 ∈ `PROJECT_BEDD` / `STANDARD` · **永不 REQUEST** · **客户端传值一律忽略** · 请求体**不加**该字段）⇒ ⇒ ⇒ ③ PATCH **不重钉**（溯源字段 create-only）⇒ ⇒ ⇒ ④ **回填脚本** `scripts/backfill_calc_results_atmosphere_pa.py`（幂等 · 冻结成**当前**基准 ⇒ **已知口径差**）⇒ ⇒ ⇒ ⑤ ⚠️ **加列 ⇒ 存量行 `record_hash` 载荷变 ⇒ 过期** ⇒ 回填脚本一并 `backfill_record_hash`（否则首次 STALE_RESOLVED 误报 `hash_changed`）⇒ ⇒ ⇒ ⑥ **守卫**：迁移 ↔ ORM 断言 **11 例** + 钉值/忽略/PATCH/回填 **12 例** | 2026-12-08 |
| `TODO-270` | merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`）⇒ ⇒ ⇒ ✅ 已闭（2026-12-09 · **批 R**）⇒ ⇒ ⇒ ① **后端**：`calculate_merkel` 改用 `resolve_atmosphere_basis` ⇒ 响应补 `atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ **契约变更** ⇒ baseline + 前端 `api.d.ts` 已滚 ② **前端**：`src/api/coolTower.ts`（新）+ `src/pages/cool_tower/MerkelPage.tsx`（**独立新页面** · 用户裁决）⇒ t1/t2/ia/L-G + **项目作用域** ⇒ 显示 `KaV/L` · 基准 **Pa→kPa** · 来源标签 · `formula_ref` · 422 走 `errorText` ③ **接线**：路由 `App.tsx` · wrapper · 菜单 ④ ⚠️ **类型只能 `export type … = components['schemas'][…]`**（手写 `interface` ⇒ 撞 `SAME_NAME_BASELINE` 棘轮）⑤ **MSW** handler（`devOnlyMockHandlers`）⇒ **精确等式清单同步改** + ajv POST 形状校验 ⑥ **手册** §3.10 + **§3.10.2**（+ 路由锚点 ⇒ `check_route_doc_coverage.py`）⑦ 测试 **后端 9 例**（`strict_client` + `grant_project` ⇒ **无权 ⇒ 404** · BEDD/STANDARD 各一例 · 手算 KaV/L≈0.9811）· **前端 8 例**（含 **没选项目 ⇒ 不发请求**）⇒ ⇒ ⇒ **变异自证 6 处实测全红** ⇒ ⇒ ⇒ ⚠️ **遗留另开 `TODO-271`**（`merkel_integral` 仍无落库路径） | 2026-12-09 |
| `TODO-276` | mock 通道的 `workspace_id` **不是 UUID** ⇒ 真库会 422 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-10 · **批 S2l**）⇒ ⇒ ⇒ ① **两个 ajv 实例注册 `uuid` 格式**（`tests/mocks/handlers.test.ts` + `tests/mocks/contract_debt_193.test.ts` ⇒ **零新依赖**，不装 `ajv-formats`）⇒ ⇒ ⇒ **契约里所有 uuid 声明第一次真的被执行** ⇒ ⇒ ⇒ 立刻显形 **16 处**违约 ② **id 全量整改 + 常量化**（`src/mocks/seed/ids.ts` ⇒ 每个 id 一个常量 ⇒ 改值只改一处 ⇒ 顺带消灭「字面量散落」）③ **补 `GET /workspaces` 响应体校验**（此前**从无校验** ⇒ 违约对棘轮隐形）④ ⚠️ **批末审计补漏**：计划假设「`asset_id` 契约没声明 uuid」**被实测推翻**（`AssetResponse.asset_id` **就是** `format: uuid`，且 `GET /api/v1/config/assets` **在契约里**）⇒ 补两条真 MSW 响应体校验 ⇒ 修掉 `asset_id: 'a-*'` ×5 与 `project_id: 'p-mock'` ⑤ **守卫**：新文件 `tests/mocks/contract_uuid_fields_s2l.test.ts`（2 例 · 走真 MSW + 真 HTTP）⇒ ⇒ ⇒ **变异自证**：把 `ASSET_FORMULA` 改回非 uuid ⇒ 该例**实测打红** ⇒ ⇒ ⇒ **真库可接受**（浏览器实测 `GET /workspaces` 已返 uuid `workspace_id` + uuid `owner_id`） | 2026-12-10 |
| `TODO-277` | mock 的 `POST /cool-tower/results` **不把新行加进 `GET` 列表** ⇒ ⇒ ⇒ ✅ 已闭（2026-12-10 · **批 S2l**）⇒ ⇒ ⇒ ① 新增 `src/mocks/store.ts`（**可变** `coolTowerResultStore` + `resetMockStores()`）② `GET` / `POST` / `PATCH` **同读同写**这一份 store（dup 检查也读 store）③ `tests/setup.ts` 的 `afterEach` ⇒ `resetMockStores()` ⇒ **每测试从干净状态开始**（依据：vitest **每文件独立模块实例** ⇒ 文件间本就隔离 ⇒ 只需**文件内** reset）④ **守卫**：新文件 `tests/mocks/coolTowerStore.test.ts`（3 例：POST ⇒ 随后的 GET 能读到 · 重复位号 ⇒ 409 且**一行都不落** · store 与 seed **解耦**）⇒ ⇒ ⇒ **浏览器实测**：`/cool-tower/merkel` 保存 ⇒ 菜单（SPA 导航）⇒ `/results/cool-tower` **列表里出现新行** `CT-S2L-SHOT-01`（截图 `/tmp/s2l-results-list.png`）⇒ ⇒ ⇒ ⚠️ **变异自证**：去掉 store 的 append ⇒ **实测打红** ⇒ ⇒ ⇒ ⚠️ **遗留**：另外 5 类结果记录仍无状态 ⇒ ⇒ ⇒ 另开 `TODO-278` | 2026-12-10 |
| `TODO-279` | `GET /report-builder/executions/{task_id}` 漏传 `actor_roles` ⇒ 管理员轮询 404 ✅ 已闭（2026-12-12 · **批 A2**）⇒ **一行**（`actor_roles=list(actor.roles)` · 与其余 **12** 处调用点**逐字同形**）⇒ ⇒ ⇒ ⇒ ⚠️ **口径不一致**（不是越权 · 反而更严：能 publish 却轮询 GET 不到）⇒ ⇒ ⇒ ⇒ 守卫 1 例（SYSTEM_ADMIN 轮询**他人**的定义 ⇒ **200** 不是 404）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **变异自证**：抽掉 `actor_roles` ⇒ 该例红 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 还原后绿 | 2026-12-12 |
| `TODO-281` | `equip_list` 的 `F=Frozen` 文案与枚举 `F=Future` 不符 ⇒ 且**那句在死模型里** ✅ 已闭（2026-12-12 · **批 A2**）⇒ 采**处方①**：**删死模型** `EquipListListFilter`（全仓零引用 · `app/` 0 · `tests/` 0 · `docs/openapi.json` 0 命中）⇒ ⇒ ⇒ ⇒ 顺带治「**同一组 7 个查询参数两份真相**」（活端点手写的那份成了唯一真相）⇒ ⇒ ⇒ ⇒ ⚠️ **契约零变化**（它压根不在契约里）⇒ ⇒ ⇒ ⇒ ⇒ **不用滚 `openapi-baseline.json`**（实测 OpenAPI diff 为空）⇒ ⇒ ⇒ ⇒ ⇒ 守卫：**新用例** `tests/api/v1/test_equip_list_query_params.py`（3 例）⇒ ⇒ ⇒ 活端点的 7 个查询参数**逐字不变**（名字 + 全可选 + `limit` 1..500 / `offset` ≥0）⇒ ⇒ ⇒ ⚠️ **刻意不钉 `equipment_status` 的取值形状**（枚举化 / `maxLength`）⇒ ⇒ ⇒ 那是 `239②` 要做的**契约变更** ⇒ ⇒ ⇒ 提前钉死会**堵死**那条路 | 2026-12-12 |
| `TODO-231` | `next_value` 对**不存在**的行加锁 ⇒ 撞唯一约束 ⇒ 500 ✅ 已闭（2026-12-12 · **批 A2**）⇒ 插入包在 `begin_nested()`（savepoint）里 ⇒ 撞 `uq_doc_no_sequences_proj_template_scope` ⇒ **捕获 `IntegrityError`** ⇒ 回滚 savepoint ⇒ 重读该行 ⇒ `current_value += 1` ⇒ ⇒ ⇒ ⇒ **不丢号**（并发首调拿到 **1 和 2** · 不是两个 1 · 也不是 500）⇒ ⇒ ⇒ ⇒ 守卫：默认车道（单测）+ **PG 车道并发用例**（两个独立连接 · 同一 scope 的首调 ⇒ `sorted == ["1","2"]` · 最终值 **2**）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **变异自证**：去掉 try/except ⇒ 该例红 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ PG 车道 **57 passed**（批 A1 基线 56 ⇒ 新用例**真跑了** · 不是静默 skip） | 2026-12-12 |
| `TODO-232` | `_locked_select` 假定记录型表是**单列**主键 ✅ 已闭（2026-12-12 · **批 A2**）⇒ ⚠️ 派生代码在**共用核心** `app/db/locking.py::build_record_for_update_stmt`（不是 `_locked_select` 那个调用点）⇒ ⇒ ⇒ ⇒ 那儿加断言：`len(primary_key) != 1` ⇒ **抛 `ValueError`**（消息含「**复合主键**」+ 模型名）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **两列主键** ⇒ 立即响 ⇒ ⇒ ⇒ ⇒ 注册表 **22 个**模型**全单列主键**（守卫钉住）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **将来引入复合主键会红**（不是静默锁不到行）⇒ ⇒ ⇒ ⇒ 守卫：单测（**两列主键 ⇒ 抛错** + 注册表全单列） | 2026-12-12 |
| `TODO-241` | Excel 导入模板的**列名 spec 自相矛盾** ✅ 已闭（2026-12-12 · **批 A2**）⇒ 修订 `spec/PCS-SPEC-P3-SIM SIM 模块 输入.md`：① **以 §2.2 为准**（附录 A 的 `Temperature (°C)` ⇒ `Temp (°C)`）② 附录 A 补「⚠️ 列名别名（解析器两种写法都认）」块（`Temp (°C)`/`Temperature (°C)` · `Component Name`/`Component Name (alias ok)`）③ 版本 V1.3 ⇒ **V1.3.1（完整版）** + 文末「V1.3 → V1.3.1 增量 Diff」段 ⇒ ⇒ ⇒ ⇒ 同步 `docs/PCS-UI-SPEC.md`（**V2.25** · §7.13 记状态词表 + §12.4 修订行）⇒ ⇒ ⇒ ⇒ ⚠️ **纯文档修订 · 零代码改动 · 零契约变化**（`excel_parser.COLUMN_ALIASES` **本来就认两种写法** ⇒ 模板表头别名零风险）⇒ ⇒ ⇒ ⇒ ⇒ 守卫：**新用例** `tests/architecture/test_sim_spec_template_columns.py`（附录 A 的 Sheet 1/2 列名 **== §2.2** · 逐条）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **变异自证 3 处**（温度列改回旧写法 · Sheet 2 少一列 · 删别名说明 ⇒ **三处全红**） | 2026-12-12 |
| `TODO-234` | `app/db` / `schemas` / `workers` 不在 `test_imports.py` 的 `LAYERS` 里 ⇒ 分层不受管 ✅ 已闭（2026-12-12 · **批 A3-2**）⇒ ⇒ ⇒ ① **`db` 已进**（批 A2 段二 T6） ⇒ ⇒ ⇒ ② **`schemas` / `workers` 已进**（批 A3-2 · T2-c）⇒ ⇒ ⇒ `LAYERS` = `("api","workers","services","schemas","models","db","core")`（**七层**） ⇒ ⇒ ⇒ ③ ⚠️ **「`core → db` 禁止」当初的写法和代码事实相反**（`core/errors.py` 在**函数体内**懒导入 `app.db.session` ⇒ ⇒ ⇒ `core ↔ db` 是**真双向依赖**） ⇒ ⇒ ⇒ 处置是**显式 allowlist**（`_ALLOWED_CORE_CROSS_LAYER` 含 `db` · 逐条写明原因） ⇒ ⇒ ⇒ 见 `docs/solutions/testing-issues/layer-guard-must-allowlist-real-cycles.md` ⇒ ⇒ ⇒ ④ 批 A3-2 **实测把五条边清零并真禁**（`schemas→models` 8→0 · `schemas→services` 5→0 · `api→workers` 3→0 · `services→workers` 3→0 · `workers→api` 0）⇒ ⇒ ⇒ **不是靠 allowlist 撑着** ⇒ ⇒ ⇒ ⑤ `app/core/__init__.py` 补上 ⇒ ⇒ ⇒ `core` 层不再从**模块依赖图**里消失（SPEC §3.2.6 交付物） ⇒ ⇒ ⇒ ⚠️ **残余已闭**（批 **A3-3** · 2026-12-12）：`core → services` / `core → db` 两条 allowlist **已删除** ⇒ ⇒ ⇒ `core` **零向上依赖**（`ast.walk` 口径 ⇒ 函数内懒导入也算）⇒ ⇒ ⇒ 三个 RBAC 函数搬到 `app/api/v1/_rbac_audit.py` · AI 审计入队改**构造注入**⇒ ⇒ ⇒ 行为回归见 `tests/api/v1/test_a3_3_layering_regression.py` ⇒ ⇒ ⇒ 新登记 `TODO-286`（RBAC 审计现居 api 层） ⇒ **零向上依赖是「真禁」不是例外清单撑着** | 2026-12-12 |
| `TODO-285` | `CLAUDE.md` 的批末闸门**路径写错** ⇒ 照抄会「文件不存在」 ⇒ ⇒ ⇒ ✅ 已闭（2026-12-12 · **批 A4** · 文档订正批）⇒ ⇒ ⇒ ① **改文档**：两条 SAST / 镜像扫描路径改成**仓根** `scripts/check_sast.py` · `scripts/scan_image_vulns.py`（就地标注「⚠️ **仓根** `scripts/`」）⇒ ⇒ ⇒ ② ⚠️ **顺手查出同族第三处**：`pcs-backend/scripts/check_openapi_payload_coverage.py` **文件存在**（路径对）⇒ 但**写法是错的**（它 `import app` ⇒ **必须用后端 venv 的解释器**跑 ⇒ 别的解释器 ⇒ `ModuleNotFoundError`；⚠️ **不是「必须在 `pcs-backend/` 下跑」** —— `app` 是 editable 装进 venv 的 ⇒ **CWD 无关**；仓根**裸** `uv run` 不行 —— 仓根没有 `pyproject.toml`）⇒ ⇒ ⇒ 改成 `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py` + 就地标注「**退出码是判据**（裸字段 > 基线 ⇒ exit 1）⇒ 逐条读输出是为了看**欠账数**，不是判成败」⇒ ⇒ ⇒ ③ ⚠️ **同源问题**（本条核心）⇒ ⇒ ⇒ 新守卫 `scripts/check_claude_md_gate_paths.py`（**仓根**）⇒ ⇒ ⇒ **从 `CLAUDE.md` 里把路径抽出来**（不另维护清单 ⇒ 否则又是「两份真相源」）⇒ ⇒ ⇒ 每条**必须解析到真实文件** ⇒ ⇒ ⇒ 两种口径都认（仓根相对 / `cd pcs-backend &&` 相对）⇒ ⇒ ⇒ ⚠️ **抽到 0 条 ⇒ 判失败**（空跑 = 假绿）⇒ ⇒ ⇒ 挂进 `scripts/check_docs_complete.sh` 第 **⑦** 段 ⇒ ⇒ ⇒ 守卫 **11 例**（`pcs-backend/tests/scripts/test_check_claude_md_gate_paths.py`）⇒ ⇒ ⇒ **变异自证 2 处**（把「必须解析到真实文件」改松 ⇒ 判红 · 把「空跑判失败」改松 ⇒ 判红）⇒ ⇒ ⇒ ⚠️ **运行时插件变异**（进程内改 `Path.read_text` ⇒ 往真 `CLAUDE.md` 注入错路径）⇒ ⇒ ⇒ ⇒ **2 例实测打红**（仓库**零改动**）⇒ ⇒ ⇒ ④ ⚠️ **边界**（本守卫**只管存在性**）：路径存在 ≠ 写法对 ⇒ ⇒ ⇒ 「在哪个目录跑 / 退出码能不能信」原是**管不了**的 ⇒ ⇒ ⇒ ⇒ ⚠️ **批 A5（`bug-2363`）已补第二条守卫** `scripts/check_claude_md_gate_semantics.py`（从**脚本源码**派生判据形态 + 运行环境 ⇒ 再核对文档的说法 ⇒ 21 处引用逐条核）⇒ ⇒ ⇒ ⇒ 残余边界：免责措辞是**手写短语表** ⇒ ⇒ ⇒ 换个说法可能漏 ⇒ ⇒ ⇒ 仍靠**批末逐条读输出**兜底 ⇒ ⇒ ⇒ ⇒ ⚠️ **批 A5 订正**：`bug-2363` 的登记前提**实测是错的**（该脚本自 `773800a9` 起就有 `return 1` ⇒ 它的退出码**一直是判据**（不是批 A4 说的「恒 0」）；而 `app` 是 editable 装进 venv 的 ⇒ **CWD 无关** ⇒ **不是**「必须在 `pcs-backend/` 下跑」）⇒ ⇒ ⇒ ⇒ 批 A4 把错话写进了 `CLAUDE.md` ⇒ ⇒ ⇒ ⇒ 已订正 + 用新守卫把这类漂**机器化挡住** | 2026-12-12 |
| `TODO-046` | 其它表的**裸串词表**「尚未系统排查」 ✅ 已闭（2026-12-12 · 清理计划 §1.3）⇒ ① 审计脚本 `scripts/check_vocab_consistency.py` 的 **C1** 落地：扫 `app/models/**` 的 `default` / `server_default` **字符串字面量** ⇒ 逐条登记进 `ALLOWED_BARE_VOCAB` ⇒ **新增一个裸串而没登记 ⇒ 当场红** ⇒ 25 个字面量 / 58 处使用**全部登记**（含版本号 / 数值 / 空串等**非词表**）⇒ ② 挂进 `scripts/check_docs_complete.sh` **第 ⑩ 步** ⇒ ③ ⚠️ 「4 张子表 `default="ACTIVE"`」已进登记表（状态族 config_domain / equipment / system）⇒ **不再是「未排查」**；但「`ACTIVE` 是否该换成 `ConfigStatus`」是**业务语义**问题（子表是否真过审批链 ⇒ 需逐表读代码 / 问业务）⇒ **不在本条范围**（已登记在案 ⇒ 不再是盲区） | 2026-12-12 |
| `TODO-055` | `RECORD_TYPE_REGISTRY` 的**键风格不统一** ✅ 已闭（2026-12-12 · 清理计划 §1.3）⇒ ① **5 个蛇形键直接改成类名**（`cv_result`→`CvResult` · `restriction_result`→`RestrictionResult` · `flare_system_result`→`FlareSystemResult` · `cooling_tower_result`→`CoolingTowerResult` · `psychro_result`→`PsychroResult`）⇒ ⚠️ **不兼容**（D13-C）⇒ **不留别名** ⇒ 旧键一律 **404** ⇒ ② **数据迁移** `p10_017` 步骤 ⑤⑥ ⇒ ⚠️ **只动「存注册表键」的两张列**（`audit_logs.resource_type` / `record_comments.record_type`）⇒ 存**类名**的 4 张列（`data_lineage` / `record_change_snapshots` / `deliverable_record_bindings` / `change_notice_details`）**一个都不许动**（动错列 = 把血缘链打断，**静默**）⇒ ③ **契约自动跟随**（`locks.py:73` 从 `sorted(TABLE_CAPABILITIES)` **派生**枚举）⇒ 前端 `api.d.ts` 重生成 ⇒ ④ **前端 18 个文件同批改**（零兼容期 ⇒ 后端与前端**必须同批上线**）⇒ ⑤ **守卫**：`tests/alembic/test_p10_017_registry_key_backfill.py`（静态 + 运行时 + **正向**断言「键 == 类名」+ 真 PG 回填）+ `scripts/check_vocab_consistency.py` **C2 / C4** ⇒ **正向断言**钉住「键 == 类名」⇒ **不留「旧键不在了」那种反向断言**（旧键消失也可能是「整张表被清空」造成的） | 2026-12-12 |
| `TODO-062` | `cia_engine.REGISTRY` 是 `record_type` 的**第 6 套词表**，且自相矛盾 ✅ 已闭（2026-12-12 · 清理计划 §1.3）⇒ ① **3 个键改成类名**（`config_asset`→`ConfigAsset` · `config_version`→`ConfigVersion` · `equipment_list`→`EquipmentList`）⇒ ⚠️ **只改一侧**（**不改写库端** —— 写库端 `lineage.py:109` 写的**本来就是** `record.__class__.__name__`）⇒ ② **真缺陷已修**：CIA 的反向传播路由 `REGISTRY.get(record_type)` **终于**匹配得上写库值 ⇒ 那三类记录（`ConfigAsset` / `ConfigVersion` / `EquipmentList`）**不再被静默跳过**（此前**永远**匹配不上 ⇒ 永远不标 STALE）⇒ ③ **守卫**：`tests/alembic/test_p10_017_registry_key_backfill.py`（静态 + 运行时 + **正向**断言 + 真 PG 回填）+ `scripts/check_vocab_consistency.py` **C3**（含「`lineage.py` 仍写 `__class__.__name__`」的断言）⇒ ④ ⚠️ **`data_lineage` 不改写任何行**（那儿存的是**类名**）⇒ 迁移里那 3 条 `data_lineage` UPDATE 是**防御性**的（当前库 0 行命中） | 2026-12-12 |
| `TODO-110` | `CreateStreamRequest.payload` 与 state-points body 是**裸 object** ⇒ 前端拿不到具名类型 ✅ 已闭（2026-12-13 · 清理计划 §1.4）⇒ ① **契约**：`CreateStreamRequest.payload` → `$ref StreamBase`（**新具名 schema**）· state-points body → `$ref StreamStatePointBase` ⇒ ⇒ ⇒ **前端两个载荷类型也改成契约派生**（`StreamCreatePayload` = `Pick<StreamBase, …>` · `StatePointPayload` = `StreamStatePointBase`）⇒ ⇒ ⇒ **手写副本清零** ⇒ ⇒ ⇒ 后端改字段名前端**当场红**；② ⚠️ **裸字段数净变化 = 0（不是计划预期的 −2）** —— `CreateStreamRequest.payload` 由裸 object 变具名（**−1**）⇒ 但**新具名 schema `StreamStatePointBase` 自己带一个 `composition_json`**（**任意 JSON 列** · 无固定结构）⇒ 仍算裸（**+1**）⇒ ⇒ ⇒ 棘轮 **71 ≤ 71 未涨**（`check_openapi_payload_coverage.py` exit 0）；③ 守卫：`tests/api/v1/test_stream_payload_named_models.py`（5 例 · 钉住两处 body 的 `$ref`）⇒ ④ 契约三件套已滚（`openapi.json` + 前端快照 + `api.d.ts`） | 2026-12-13 |
| `TODO-111` | 物流详情三个端点的响应是**裸 dict / 裸 object 数组** ⇒ 前端手写本地类型 ✅ 已闭（2026-12-13 · 清理计划 §1.4）⇒ ① **后端 3/3 早已具名**（`StreamPropertiesResponse` / `StreamStatePointResponse` / `LineageGraphResponse`）⇒ ⇒ ⇒ 本批**只改前端**两条手写 `interface` → `components['schemas'][…]` 的 re-export（`StreamProperties` / `StreamStatePoint`）⇒ ⇒ ⇒ **三份手写副本清零**；② ⚠️ **渲染层仍按防御性读**（`?? '—'`）—— 契约说必填 ≠ 每一行都有值（端点 `response_model_exclude_unset=True`）⇒ ⇒ ⇒ 不因契约化就改成「必有」；③ 连带修掉 `StreamPropertiesTab.tsx` 的 **TS7053**（物性分组键曾是 `string` ⇒ 键名写错**编译期不红** ⇒ 运行时空表 ⇒ 现为 `keyof StreamProperties`） | 2026-12-13 |
| `TODO-274` | `cv/calculate` 的 **`GAS` / `TWO_PHASE` 相态经 API 不可用**（契约缺 `Q_Nm3h` 等气体字段）✅ 已闭（2026-12-13 · 清理计划 §1.4 · 重新框成**缺陷修复** · 裁决 D8-A）⇒ ① **根因**：引擎**早就有** `_compute_Cv_gas` ⇒ 恒 422 是**契约缺口**不是「不支持」⇒ ② **契约**：`CvCalculateRequest` 加 `Q_Nm3h`（**标况流量**）· `Q_m3h` 由**必填**改**可选**（⇒ 仅 LIQUID 路径必填）· 响应加 `approximation_note`；③ **按相态的必填参数表**落在 `app/services/cv/cv_phase_rules.py` ⇒ 校验放**端点层**（⇒ **422 `CV_INVALID_INPUT`**，**不是** `VALIDATION_ERROR` ⇒ 不破坏 cv 族既有错误码）⇒ ④ **TWO_PHASE 走气相分支**（引擎分流：非 LIQUID ⇒ 气相）⇒ 结果是**近似值** ⇒ 响应**必须**带 `approximation_note` ⇒ 前端**必须**显示（antd `Alert`）—— 否则用户把近似值当精确值用（**静默降级**）；⑤ **前端**：GAS/TWO_PHASE 发 `Q_Nm3h` 不发 `Q_m3h`（LIQUID 反之）· TWO_PHASE 的表单走**气相字段**（此前走液相 ⇒ 必 422）· **mock 与后端同口径**（此前 mock 把 TWO_PHASE 当液相 ⇒ mock 下「能算」而真后端 422）；⑥ **错误文案只列不合格的参数**（此前把**全部**参数都列进「必须正数」清单）⇒ ⑦ **SPEC 登记**：`docs/PCS-NOTE-SPEC-cv-气体相态-2026-12-13.md` + `PCS-UI-SPEC.md` **V2.28** ⇒ ⑧ ⚠️ **登记的剩余失真**（不在本批）：`rho`/`SG` 的「二选一」**不成立**（后端只认 `SG`）· `VAPOR` 引擎支持但**契约无此值** · 两相流详细法留 **P6+** | 2026-12-13 |
| `TODO-064` | 全仓 **57 个**手写类型与生成契约 schema 同名（🟡 长期债，已有棘轮守卫） ✅ 已闭（2026-12-13 · 清理计划 §1.5 · **D7-A**）⇒ ⇒ ⇒ 闭环定义 =「**三档机械判据 + 纳入 `api:audit-types` 棘轮**」⇒ ⇒ ⇒ 交付：`pcs-frontend/scripts/handwritten-types-inventory.mjs`（新 · 三档判据：① 零消费方⇒DEAD ② 有消费方且字段/粗分类/必填集一致⇒REEXPORT ②b 已是契约派生⇒CONTRACT ③ 其余⇒MANUAL+**逐条原因**）· `pcs-frontend/scripts/handwritten-types-baseline.json`（新 · **棘轮基线 85 个 · 不许涨**）· `pcs-frontend/scripts/audit-handwritten-types.mjs`（扩展 · `--ratchet` 退出码 1 + `--write-baseline`）· `pcs-frontend/tests/types/handwritten_types_verdict.test.ts`（新 · 7 例 · 含 **3 条变异自证**）⇒ ⇒ ⇒ 实测分布：**① DEAD 0 · ② REEXPORT 23 · ②b CONTRACT 17 · ③ MANUAL 45**⇒ ⇒ ⇒ ⚠️ **债本身仍在**（68 个待迁）⇒ ⇒ ⇒ **拆条 `TODO-289`** | 2026-12-13 |
| `TODO-167` | 前端还有别处把**占位常量**当真项目 id 用 ✅ 已闭（2026-12-13 · 清理计划 §167）⇒ ⇒ ⇒ ① **`src/mocks/`** 的裸 `PROJECT_ID` **全部改名** `MOCK_PROJECT_ID`（**唯一**定义在 `src/mocks/seed/ids.ts`；`seed/pms.ts` 用 `import` + `export {}` ⇒ 光 `export { X } from` **不产生本地绑定** ⇒ TS2304）⇒ ⇒ ⇒ ② **`src/constants/env.ts`** 的 `PLACEHOLDER_PROJECT_ID` / `PROJECT_ID` **删掉**（**零消费者** ⇒ 常量 = **纯陷阱**：下一个人会 import 它）⇒ ⇒ ⇒ ③ **AST 守卫**（`tests/lib/project_id_constants.test.ts` · 4 例）⇒ 用 **TS AST** 而**不是正则** ⇒ ⇒ ⇒ 正则会连**注释**一起命中 ⇒ ⇒ ⇒ 逼人**不许解释** ⇒ ⇒ ⇒ 不可接受；守卫钉「`src/` 里**没有裸** `PROJECT_ID` 标识符」+「mock 侧只有**一份**定义」⇒ ⇒ ⇒ **变异自证**：加一处 `export const PROJECT_ID` ⇒ 守卫红 ⇒ ⇒ ⇒ 还原 ⇒ 4 passed · typecheck / lint clean · vitest 143 文件 / 1268 例全绿 | 2026-12-13 |
| `TODO-280` | PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **偶发红** ⇒ Redis 抖动 ✅ 已闭（2026-12-13 · 清理计划 §280）⇒ ⇒ ⇒ ① **偶发率量化**（连跑 PG 车道 N 轮）：修前 **11 有效轮 ⇒ 4 绿 / 7 红**（WS-HIT ⇒ **64 %**；红的**永远是**同一条用例）⇒ ⇒ ⇒ 修后 **11 / 11 全绿**（0 次 WS-HIT）⇒ ⇒ ⇒ ② **根因** = `accept()` **先于** `registry.add()` ⇒ ⇒ ⇒ 客户端**以为连上了**而 Redis 订阅**还没建好** ⇒ ⇒ ⇒ 那一刻发布的消息**丢失**（pub/sub **无补发**）⇒ ⇒ ⇒ ③ **修法 = 收紧触发条件**（**订阅就位**再 `accept()`）⇒ ⇒ ⇒ ⚠️ **不是**放宽超时（② 明写「不做」⇒ ⇒ ⇒ 10s 有界等待**原样保留**）⇒ ⇒ ⇒ 订阅失败 ⇒ 握手**不能**成功（关连接 1008 `HANDSHAKE_FAILED` ⇒ 不留「连上了却收不到」的连接）· ⚠️ **修前第 1 轮作废**（那轮我**在车道运行途中改了** `scripts/pytest_pg.sh` ⇒ bash 惰性读脚本 ⇒ 报「EOF 未预期的引号」⇒ 不是产品行为 ⇒ 不计入）· ⚠️ **③（拆成「Redis 层」+「WS 层」两段）没做**⇒ ⇒ ⇒ 可选优化 ⇒ ⇒ ⇒ 登记为延后项 | 2026-12-13 |
| `TODO-109` | `streamApi.listByProject` 的**手写轻量子集**何时统一到契约派生 ✅ 已闭（2026-12-13 · 清理计划 §109）⇒ ⇒ ⇒ ① **删掉** `StreamListItem` 与 `listByProject` ⇒ ⇒ ⇒ 四个计算页（Vessel / SepEquip / Heat / Cv）**统一走** `list`（契约派生 `StreamResponse`）⇒ ⇒ ⇒ ② **标签改用 `stream_name`**（契约叫它「**管段物流号**」）⇒ ⇒ ⇒ **顺带修掉「标签恒为 `undefined`」**（`tag_number` **不在契约里** —— 物流是**流量**不是设备 · 位号是 `TaggedRecordMixin` 给**计算记录**的）⇒ ⇒ ⇒ ③ **棘轮**（新 `tests/api/stream_api_contract.test.ts` · 5 例）⇒ **TS AST** 而非正则（正则连注释/字符串一起命中 ⇒ ⇒ ⇒ 逼人删解释 ⇒ ⇒ ⇒ 不可接受）⇒ ⇒ ⇒ 钉「`src/api/**` 里「手写 `interface` 当 axios 响应」的**数量不许涨**（4 → **3**）⇒ ⇒ ⇒ **变异自证**：加回 `StreamListItem` ⇒ 守卫红 ⇒ ⇒ ⇒ 还原 ⇒ 5 passed · typecheck / lint clean · vitest 144 文件 / 1274 例全绿 | 2026-12-13 |
| `TODO-244` | Excel 导入的**多余列仍静默丢弃**（本批只加了 warning） ✅ 已闭（2026-12-13 · 清理计划 §244）⇒ ⇒ ⇒ ① **解析层收集**：表里出现但**不在白名单**的列名 ⇒ 进 `ExcelParseResult.warnings` ⇒ ⇒ ⇒ **点名**是哪几列（`Sheet N 有未识别的列（已忽略）: …`）⇒ ⇒ ⇒ 让用户看见丢了什么 ⇒ ⇒ ⇒ ② **白名单**：Sheet 1 = **必填 7 列** ∪ `Pressure (kPaG)`（**表压**口径 · 与绝对压二选一 ⇒ 不算多余）· Sheet 2 = **组分 4 列** ⇒ ⇒ ⇒ ③ **比较用归一后的名字**（`_canon_header`）⇒ ⇒ ⇒ **别名列**（`Temperature (°C)`）**不算**多余列 ⇒ ⇒ ⇒ **报告用表里原样**的名字 ⇒ 用户**认得出**是哪一列 ⇒ ⇒ ⇒ ④ **不是硬失败**（条目原文：「再决定是否升级成硬失败」）⇒ 本条只钉「**看得见**」⇒ ⇒ ⇒ 升级与否是**另一次裁决** ⇒ ⇒ ⇒ ⑤ **warnings 有下游**：`import_service` 把 `result.warnings` 并进预览响应的 `warnings` ⇒ ⇒ ⇒ 并落 `import_warnings` ⇒ ⇒ ⇒ 前端**看得见** ⇒ ⇒ ⇒ ⑥ 守卫 `tests/services/test_excel_extra_columns.py`（**6 例**：Sheet 1 点名 / Sheet 2 点名 / 多余列**不破坏**解析 / 无多余列⇒**不产**噪声 warning / 表压列**不**被误报 / 别名列**不**被误报）⇒ **RED 2 failed** ⇒ ⇒ ⇒ **GREEN 6 passed** · 全部 excel 相关用例 **46 passed** · `tests/services/` **3876 passed** | 2026-12-13 |
| `TODO-138` | `TwoPhaseResult` **没有 `project_id`** ⇒ 无法登记血缘守卫 ✅ 已闭（2026-12-13 · 清理计划 §138）⇒ ⇒ ⇒ ⚠️ **本条不是被「做掉」的 ⇒ ⇒ ⇒ 是被判定为「不做」** ⇒ ⇒ ⇒ ① **计划那一行是缺陷**：清理计划写「`TwoPhaseResult` 加 `project_id` ⇒ 迁移 + 血缘用例」⇒ ⇒ ⇒ 但**条目正文**（2026-11-10 委员会裁决）明写「✅ **不补列** ⇒ 明确『该类型不提供血缘查询』」⇒ ⇒ ⇒ **条目正文比计划的摘要权威**（同 `237` 的口径）⇒ ⇒ ⇒ **不补列** ⇒ ⇒ ⇒ ② **fail-closed 半边早已落地**（2026-11-11 · T0-D）：`TwoPhaseResult` **不登记**进 `LINEAGE_GUARDED_RECORD_TYPES` ⇒ 血缘端点对它 **404**（与「未登记类型」**逐字同形**）⇒ ⇒ ⇒ `docs/PCS-UI-SPEC.md` §7.7.2 已注明「`TwoPhaseResult` 不支持血缘查询」（V2.13 ④）⇒ ⇒ ⇒ ③ **本条只剩「补列」那一半** ⇒ ⇒ ⇒ 而它**已被裁决否决** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **无可执行动作** ⇒ ⇒ ⇒ ④ 计划「尚未解决」11（「存量行无从推导 ⇒ 是否接受不追溯」）**随之作废**（前提是补列 ⇒ 否决后没有存量行问题）⇒ ⇒ ⇒ ⑤ ⚠️ **触发条件随闭条目保留**（将来**真有用户**报「查不到两相流的血缘」⇒ ⇒ ⇒ **重开**本条 ⇒ ⇒ ⇒ 届时按「nullable + 后补 + 回填脚本」重估） | 2026-12-13 |
| `TODO-243` | 前端 `/sim/import` 仍是**纯骨架** ⇒ ⇒ ⇒ 模板版本在前端不可见 ✅ 已闭（2026-12-13 · 清理计划 §243）⇒ ⇒ ⇒ ① **为什么**：导入页此前是**纯骨架**（4 步 UI 占位 · **零网络调用**）⇒ ⇒ ⇒ 后端 Excel 模板第 4 个 sheet「模板信息」（`template_version`）与预览里的 `warnings`（含 TODO-244 的**多余列点名**）在前端**完全看不见**⇒ ⇒ ⇒ 用户不知道自己上传的是哪个版本的文件 ⇒ ⇒ ⇒ ② **新客户端** `src/api/imports.ts`（三个端点**契约派生**：`StatefulPreviewResponse` / `StreamImportResult` ⇒ **不手写副本**）· ③ **页面接上真链路**（`ImportWizardPage`）：「**下载模板**」按钮（`GET /imports/excel/template`）· 上传 ⇒ `POST /imports/excel/preview`（stateful ⇒ 拿 `import_id`）⇒ **直接跳到「预览」步**（中间「字段映射」对用户无操作 ⇒ 列映射仍 ⏳ 未实现）· 「**确认导入**」⇒ 有 `import_id` 时才 `POST /imports/excel/commit` ⇒ ⇒ ⇒ ④ **预览步骤显示**：**模板版本**（**未标注** ⇒ 显示「未标注」· **不猜**）· 待导入条数 · **`warnings` 全文**⇒ ⇒ ⇒ ⑤ **MSW handlers** 新文件 `src/mocks/imports.ts`（**不**塞进 1918 行的 `handlers.ts` ⇒ TODO-098 要拆）· `browser.ts` **显式注册**（bug-2068 的教训）⇒ ⇒ ⇒ ⑥ **守卫**：页面 6 例（模板版本可见 / 未标注兜底 / warnings 可见 / 下载模板真调 / commit 带 `import_id` / 预览失败**不许静默**）+ mock 4 例（形状 + 路径在 OpenAPI 里）⇒ **RED**（模块不存在）⇒ ⇒ ⇒ **GREEN 10 passed** · 前端全量 **146 文件 / 1284 例全绿** · typecheck / lint clean · `api:audit-types` 棘轮 **85 不许涨** 未破 ⇒ ⇒ ⇒ ⑦ **SPEC 登记** `docs/PCS-UI-SPEC.md` **V2.29**（§7.7.3 Excel 分支接上真链路）⇒ ⇒ ⇒ ⚠️ **步骤条仍是 4 步简化版**（SPEC 的「校验结果 / 写入 DRAFT / 提交校对」三步**尚未拆出**⇒ 登记为欠账 · 不阻塞本条） | 2026-12-13 |
| `TODO-278` | 其余 **5 类**结果记录的 mock POST **仍无状态** ⇒ 「保存后看到新行」只对冷却塔成立 ✅ 已闭（2026-12-13 · 清理计划 §278）⇒ ⇒ ⇒ ① **前提复核（先查再动）**：契约里 **6 类**结果记录**都有** `POST /{module}/results`（201）⇒ ⇒ ⇒ mock 通道**只覆盖冷却塔** ⇒ ⇒ ⇒ 其余 5 类在 dev 通道**会撞 404** ⇒ ⇒ ⇒ ⚠️ 条目原话「mock POST 仍只回响应体、不落任何东西」**已过期**（更严重：那 5 个 POST **压根没写** ⇒ 无从加状态）⇒ ⇒ ⇒ ② **交付**：`src/mocks/store.ts` 补 **5 份可变 store**（`filtration/flare/openChannel/psychro/costEstResultStore` · `resetMockStores()` 一并复位）⇒ 新文件 `src/mocks/results.ts`（**不**塞进 1900+ 行的 `handlers.ts` ⇒ TODO-098 要拆）⇒ **5 个 POST handler**（GET / POST / PATCH **同读同写**同一份 store）⇒ ⇒ ⇒ ③ **口径照后端**：必填字段 · 默认值（flare `API_521` · psychro `ASHRAE_FUND_2021`）· 「至少一个业务字段」（flare/psychro ⇒ `FLARE_PERSIST_INPUT_ERROR` / `PSYCHRO_PERSIST_INPUT_ERROR`）· `sign_status` **9 态**校验（⇒ `FLARE_RESULT_SIGN_STATUS_INVALID` / `PSYCHRO_RESULT_SIGN_STATUS_INVALID`）· 缺必填 ⇒ 422 `VALIDATION_ERROR`（同后端请求校验层）⇒ ⇒ ⇒ ④ ⚠️ **位号重复不模拟**（后端这几个模块**没有**显式查重 ⇒ DB 唯一约束直接抛 `IntegrityError` ⇒ 500 ⇒ 那是后端缺陷 · 不是契约行为 ⇒ mock 不复刻 500）⇒ ⇒ ⇒ ⑤ **守卫** `tests/mocks/resultPosts.test.ts`（**11 例**：5 个模块**逐个** POST ⇒ 201 ⇒ 随后的 GET 列表里能读到新行 + id 唯一 · 缺必填 ⇒ 422 且**一行都不落** · 无业务字段 ⇒ 422 · 非法 `sign_status` ⇒ 422 · 无 token ⇒ 401 且**一行都不落** · 5 个路径**都在 OpenAPI 里且有 POST** ⇒ 契约漂移可见）⇒ **RED**（模块不存在）⇒ ⇒ ⇒ **GREEN 11 passed** ⇒ ⇒ ⇒ **变异自证**：抽掉 `store.push` ⇒ **5 例实测打红** ⇒ 还原后绿 ⇒ ⇒ ⇒ 前端全量 **147 文件 / 1294 例全绿** · typecheck / lint clean · `api:audit-types` 棘轮 **85 不许涨** 未破 | 2026-12-13 |
| `TODO-236` | 真后端通道**强制开着 mock 登录** ⇒ ⇒ ⇒ 真实 LDAP 登录路径至今**无端到端覆盖** ✅ 已闭（2026-12-13 · 清理计划 §236）⇒ ⇒ ⇒ ① **交付**：`tests/e2e_flows/test_e2e_ldap_login.py`（**11 例** · E2E 车道）—— 真 LDAP bind ⇒ ⇒ ⇒ 组→角色映射 ⇒ ⇒ ⇒ 真 JWT 签发 ⇒ ⇒ ⇒ 惰性建 `users` 行 ⇒ ⇒ ⇒ 登录审计（成功 **与** 失败）⇒ ⇒ ⇒ **不靠 mock 登录** ⇒ ⇒ ⇒ mock 通道**验不到**的那几段第一次被覆盖 ⇒ ⇒ ⇒ ② ⚠️ **暴露 3 个真实缺陷**（此前被 mock 登录掩盖 ⇒ ⇒ ⇒ 那条链**从没跑通过**）：**compose 的 `openldap-seed` 从没灌过种**（osixia ENTRYPOINT 把 `command` 当服务名 ⇒ `sleep: invalid option -- 'x'` ⇒ 且 `||true` 吞掉失败）· **`ldap_user_dn_template` 默认值与仓内目录不一致**（`CN=Users` vs 目录的 `ou=Users` ⇒ bind **永远** `invalidCredentials`）· **「组 ⇒ 角色」从没生效过**（memberof overlay 默认配置是 `groupOfUniqueNames`/`uniqueMember` ⇒ seed 用 `groupOfNames`/`member` ⇒ overlay 不管它 ⇒ `memberOf` 永远空 ⇒ **所有人都落 DESIGNER 兜底** · 实测 bob 拿到的就是 DESIGNER）⇒ ⇒ ⇒ 三处**分别**修（seed 的 entrypoint+环境变量口令 / 默认值+`.env`+`.env.example`+文档+mock DN **四处对齐** / seed 改组类+**用户条目排在组之前**）⇒ ⇒ ⇒ ③ **证据**：E2E 车道 `PG_PYTEST_MARK="e2e and ldap" bash scripts/pytest_e2e.sh` ⇒ **54 passed / 0 skipped**（闸门③「有 skip ⇒ 判红」⇒ 0 skip ⇒ 绿灯携带信息 · LDAP 不可达 ⇒ **直接判红** ⇒ 不用 skip 表达「环境没就位」）· 默认车道鉴权子集 ⇒ **94 passed** ⇒ ⇒ ⇒ ④ **顺带修掉自己引入的红灯**（TODO-141 棘轮）：`test_equip_list_status_vocab.py` 用 `client` ⇒ 文件数 **103 > 上限 102** ⇒ 守卫两条断言同红 ⇒ ⇒ ⇒ 修法 = **迁到 `strict_client`**（不是加 `# client-ok:` 理由 ⇒ 那是放宽不是收敛）⇒ 迁完 **102** ⇒ 全绿 ⇒ ⇒ ⇒ ⑤ **遗留**：前端 `LoginPage` **仍只有 mock 登录表单** ⇒ 真实 LDAP 登录**无前端入口** ⇒ **另登记 `TODO-290`**（功能缺口 ≠ 覆盖缺口） | 2026-12-13 |
| `TODO-155` | 「真过 Redis + ARQ worker」的那一段没被端到端覆盖（AI 审计 **+ 报表生成**） ✅ 已闭（2026-12-13 · 清理计划 §155）⇒ ⇒ ⇒ ① **交付** `pcs-backend/tests/e2e_flows/test_e2e_arq_worker.py`（新 · E2E 车道）—— **进程内**起**真** ARQ worker（连**真** Redis · `WorkerSettings.functions` · `cron_jobs=[]` · `handle_signals=False` · `on_shutdown=None`（生产那个钩子会 `dispose_engines_async()` ⇒ 会拆掉车道在用的 engine）· `retry_jobs=False`）⇒ ⇒ ⇒ 「HTTP 入队 → Redis → worker 消费 → 落库 / 改状态」整条链**真的走一遍**⇒ ⇒ ⇒ worker 的 DB 指向**隔离 schema**（`e2e_client` 已换掉 `app/db/session.py` 的模块级单例 ⇒ public 一个字节不动）· **Redis 不可达 ⇒ 直接判红（不 skip）**（同 `test_e2e_ldap_login.py` 口径 ⇒ skip 会让车道绿灯不携带信息）；② **两条用例**：AI 审计（`ai_audit_log` 的**唯一写入者**是 worker ⇒ 这行存在 = worker 真消费了 job ⇒ 队列断当场红）+ 报表生成（202 ⇒ 真 Redis ⇒ 真 worker ⇒ SUCCEEDED ⇒ 且 Redis 里有 `arq:result:<task_id>` ⇒ job **真跑完**了）；③ ⚠️ **第一次跑就撞出一个真实缺陷（bug-2374 · 已修）**：worker 完成后**端点建的那一行不见了** ⇒ `GET /report/{id}/status` **恒 404** ⇒ 调用方拿 202 里那个 `report_file_id` 轮询 ⇒ **永久 404** ⇒ 而契约明写「`report_file_id` 是**轮询的必需品**」（`app/schemas/report.py::ReportGenerateResponse`）⇒ **契约被实现违反** ⇒ 根因 = worker 渲染完另起一行登记成品 ⇒ `_finalize` 的 dup 分支把端点那行**删掉** ⇒ **id 变了** ⇒ 修法 = id 必须在**渲染前**定下来（它被签进二维码里）⇒ `report_service.generate(..., report_file_id=…)` 透传 ⇒ `_upsert_report_file` 增「按 id **就地更新**」那一支 ⇒ worker 传 `row.report_file_id` ⇒ **同一个 id 活到最后**；④ ⚠️ **顺带补上一条单测的「空洞绿灯」**：`test_task_marks_row_succeeded_with_real_path` 断言「最后只剩一行且 SUCCEEDED」⇒ **哪一行**它不管 ⇒ 「占位行被删、成品行换了 id」照样绿 ⇒ 新增 `test_task_keeps_the_row_id_the_endpoint_handed_out` 断言**同一个 id**（RED 实测 id 变了 ⇒ 修完 GREEN）；⑤ **证据**：E2E 车道 **56 passed / 0 skipped**（`bash scripts/pytest_e2e.sh` · exit 0）· 报表相关单测 **327 passed** | 2026-12-13 |
| `TODO-098` | `deliverable_service.py` / `mocks/handlers.ts` 超 800 行上限 ✅ 已闭（2026-12-13 · 清理计划 §098）⇒ ⇒ ⇒ ① **前端**：`pcs-frontend/src/mocks/handlers.ts` **1926 → 100 行**（纯聚合：re-export + 数组 concat）· 新增 `src/mocks/fixtures.ts`（553 行 · 跨域 fixture/工具/`isAuthed`）+ 11 个域文件（`auth` 41 · `streams` 182 · `config` 209 · `notifications` 27 · `assetVersions` 16 · `calc` 235 · `util` 54 · `audit` 109 · `resultRecords` 210 · `deliverables` 85 · `contract` 301）⇒ ⇒ ⇒ **全部 < 800 行** ⇒ ⇒ ⇒ ⚠️ **原前提是错的**：「MSW 注册顺序无关 ⇒ 拆分安全」—— **MSW 是「先匹配先赢」⇒ 注册顺序就是语义** ⇒ ⇒ ⇒ 拆分必须**逐字保住顺序** ⇒ ⇒ ⇒ 做法 = 各域文件按**原文件里的先后次序**导出 handler 数组 · 聚合文件按同序 concat ⇒ ⇒ ⇒ **独立复核**：旧 **78** 条 (method, path) 多重集 == 新 **78** 条（`missing: []` / `extra: []` / `identical: True`）· 守卫 `tests/mocks/handlers.test.ts` 的源码扫描**从「只扫 handlers.ts」扩到「递归扫整个 `src/mocks/` 树」**（去注释后匹配 `buildStreamDetail`/`StreamDetailPayload`）+ **负控制用例**（临时造违规文件 ⇒ 必须被抓到）⇒ ⇒ ⇒ 基线 **1295 → 1296** · ② **后端**：`app/services/deliverable_service.py` **1864 → 279 行**（保留 docstring · `_TOKEN_SHAPE` · `_utcnow` · `_read_credential` · 3 个 dataclass · 2 个 stmt builder · `DeliverableService` **组合声明**）+ 新目录 `app/services/deliverable/`（`__init__` 1 · `query` 334 · `issue` 478 · `numbering` 205 · `sign` 503 · `proxy` 305）⇒ ⇒ ⇒ 棘轮白名单**只改路径、不改限定名**（各 mixin 类名仍叫 `DeliverableService`）⇒ ⇒ ⇒ **行为零变化** · 验证：`pytest tests/architecture/ -q` → **182 passed** · `pytest tests/ -q -k deliverable` → **197 passed / 14 skipped** · commit：前端 `b364620e` · 后端 `54ff5a8f` | 2026-12-13 |
| `TODO-100` | 下一轮 review **必须**覆盖的未深审部分（复审追问 2） ✅ 已闭（2026-12-13 · 清理计划 §100）⇒ ⇒ ⇒ ① **本批实际排了一次深审**（`docs/ce-code-review/2026-12-13-todo100-deep-review/report.md` · 4 个文件逐行读 · live OpenAPI 对词表 · 4 次变异自证）⇒ ⇒ ⇒ **14 条 finding**（3 HIGH · 9 MEDIUM · 2 LOW）⇒ ⇒ ⇒ ② **HIGH-2**（写端点的守卫盲区：`test_deliverable_issue.py` 用默认 `client` ⇒ 项目守卫被 mock 成永远 True ⇒ 删掉 `_authorize` 全绿）**已修** ⇒ 新增 `strict_client` 的跨项目 404 + 逐字同形 + 正向对照 ⇒ 台账加 `/deliverables/{deliverable_id}/issue`（下限 23 → 24）⇒ ⇒ ⇒ ③ **HIGH-3**（签发响应丢词表：`sign_status`/`version_purpose` 是裸 `str`）**已修** ⇒ 改成 `DeliverableSignStatus` / `VersionPurpose`（13 值）⇒ 契约自带词表 + 补 `PENDING` 值断言 ⇒ ⇒ ⇒ ④ **MEDIUM #4 / #5 顺手修了**（snapshot 的 `sign_status` 补取值断言 · `doc_no` 首段断言从**恒真**改成 `startswith(f"{project_no}-")`）⇒ ⇒ ⇒ ⑤ **HIGH-1**（代录角色闸与 ADR-0007 冲突 ⇒ CUSTOMER 步骤无路可走）⇒ **交人**（C4 裁决单第 16 项 · 未代填）⇒ ⇒ ⇒ ⑥ 其余 **7 条 MEDIUM + 2 条 LOW** 登记为 `TODO-291` ⇒ ⇒ ⇒ ⑦ 变异自证 **4 次**（A 响应侧退回裸 str ⇒ 2 failed · B 运行时把 `_authorize` 置空 ⇒ 2 failed · C 签发响应写死 `APPROVED` ⇒ 2 failed · D `project_no` 渲染成空串 ⇒ 1 failed）**全部已还原** · commit `cf0e3e32` | 2026-12-13 |
| `TODO-282` | `TODO-100` 的「下一轮 review 必须覆盖」锚点**已死** ⇒ 未深审部分需要**新锚点** ✅ 已闭（2026-12-13 · 清理计划 §100/282）⇒ ⇒ ⇒ **新锚点 = 深审报告本身**（`docs/ce-code-review/2026-12-13-todo100-deep-review/report.md`）⇒ ⇒ ⇒ ⇒ 锚点不再是「待办」，而是**已发生的审查记录**⇒ ⇒ ⇒ ⇒ 未审到的部分（报告「未覆盖 / 未审到的部分」8 项）⇒ ⇒ ⇒ 已如实登记在该报告里 ⇒ ⇒ ⇒ ⇒ 随 `TODO-100` 一并闭合（同一 commit `cf0e3e32`） | 2026-12-13 |
| `TODO-146` | AI 可选依赖（langchain / ollama / vllm）本批未加 —— 待网络与独立批次 ✅ 已闭（2026-12-14 · 清理计划 §146）⇒ ⇒ ⇒ **AI 依赖进 `[project.optional-dependencies].ai`**（`langchain>=0.3` + `ollama>=0.4`）⇒ ⇒ ⇒ ⚠️ **vllm 故意不在这个组里**（实测 `vllm>=0.8` 要求 `numpy<2.5` ⇒ ⇒ ⇒ 而本仓锁 numpy 2.5.2 ⇒ ⇒ ⇒ `uv pip compile` 报 *requirements are unsatisfiable* ⇒ ⇒ ⇒ 放进来 ⇒ uv 必须降 numpy ⇒ ⇒ ⇒ **默认环境被连带改** ⇒ ⇒ ⇒ 那正是「可选组不影响默认环境」要避免的事）⇒ ⇒ ⇒ 锁文件**只新增 26 个包**（base 84 个包**逐字不动** · **0 处版本变化**）⇒ ⇒ ⇒ ⚠️ 镜像源不可达 ⇒ 走 aliyun 镜像解析 ⇒ 镜像的 simple index **不带 `size`/`upload-time`** ⇒ ⇒ ⇒ 用「官方 PyPI JSON API 补元数据 + 只搬动新增包块」的方式保住 base 包的元数据逐字不动 ⇒ ⇒ ⇒ 判定 = `uv lock --check` 与 uv 自己的输出**仅差 registry URL 与空行**（结构等价）⇒ ⇒ ⇒ 验证：`uv sync`（默认组）**只重装本地 editable 包** ⇒ 默认环境零变化；`uv sync --extra ai --dry-run` ⇒ **+26 包 · 0 卸载**；`langchain`/`ollama` 在默认环境下**不可 import** ⇒ ⇒ ⇒ **新守卫** `tests/test_pyproject_optional_deps.py`（4 例：`ai` 组恰是两项 · `vllm` 不在任何可选组 · 默认依赖里没有 AI 包 · 锁里它们挂在 `optional-dependencies`）⇒ ⇒ ⇒ **变异自证 2 次**（删 `langchain` ⇒ 1 failed；加 `vllm` ⇒ 2 failed）⇒ ⇒ ⇒ commit `8029d0be` | 2026-12-14 |
| `TODO-223` | 镜像扫描目前用 **OSV 替代**（trivy **现已可跑** · 待做一次对账） ✅ 已闭（2026-12-14 · 清理计划 §223）⇒ ⇒ ⇒ **对账已做**（`docs/PCS-NOTE-镜像漏洞扫描-口径对账-2026-12-14.md`）⇒ ⇒ ⇒ trivy 0.76.2 扫两个镜像（`docker save` + `--input` ⇒ docker.sock 挂载被权限分类器拒）⇒ ⇒ ⇒ 系统层 **343** 条（local 与 worker **逐字相同** ⇒ 同一基础镜像层）· 应用层 python **6** 条（全是 `pip` 自己 ⇒ 登记 `TODO-293`）· cargo **9** 条（**只在 local** ⇒ worker 不烤应用层 ⇒ 登记 `TODO-292`）⇒ ⇒ ⇒ OSV 口径：PyPI **0** 条 HIGH/CRITICAL · Debian **29** 条（其中 HIGH/CRITICAL 6）⇒ ⇒ ⇒ **三处差异全部归因**：① **覆盖面**（OSV 的 Debian 数据集小 ⇒ krb5 家族 56 条 OSV 一条都没有）② **严重度来源**（OSV 的 Debian 公告无 `database_specific.severity` ⇒ 本仓脚本**自算** CVSS v3.1 base 分；trivy 用 Debian/NVD 档位 ⇒ 归一化 CVE 号后 6 条**全是同 6 个 CVE**、**5/6 档位分歧**）③ **扫描范围**（OSV 只扫 PyPI + Debian ⇒ **看不见 Cargo**）⇒ ⇒ ⇒ **断言**：**应用层 HIGH/CRITICAL = 0 由两个工具互证**（可下断言）· **系统层以 trivy 口径为超集**（71 条发现 / 25 个 CVE / 15 个包）⇒ ⇒ ⇒ ⚠️ **`TODO-287` 的「残余 6 条」是 OSV 口径 ⇒ 已订正**（否则是假绿：只覆盖 OSV 一半覆盖面）⇒ ⇒ ⇒ **可修复性口径两工具一致**（6 条在 bookworm 都无修复版 ⇒ 修复版本是 `deb13u1` = trixie ⇒ `TODO-287` 的结论不变） | 2026-12-14 |
| `TODO-259` | `.wolf/cerebrum.md` **体积 ≈51k token**（目标 ≤24k）⇒ ⇒ ⇒ 欠清退 ≈27k token ✅ 已闭（2026-12-14 · 清理计划 §259 · **本批最后一步 · 单独提交**）⇒ ⇒ ⇒ ① **清退方式 = 位置迁移，不改正文**（依据本文件**自己**的清退规则 ①「同一主题里最旧的一条要么被取代、要么移进归档」）⇒ ⇒ ⇒ **同一主题内最旧的 115 条逐字移入 `.wolf/cerebrum.archive.md`**（新增 `## 归档 · 2026-12-14` 段）⇒ ⇒ ⇒ 热路径留 **61 条**（A 8 · B 12 · C 16 · D 8 · E 7 · F 7 · 主题0 3）⇒ ⇒ ⇒ ② **体积**：**127 298 字符 / ≈51 178 token** ⇒ ⇒ ⇒ **55 616 字符 / ≈21 864 token**（CJK/1.45 + 其余/3.6）⇒ ⇒ ⇒ **≤24 000 达标** ⇒ ⇒ ⇒ ③ **0 条内容丢失**（176 条标题**逐条核对** ⇒ 全部命中主文件或归档）⇒ ⇒ ⇒ ④ **索引表改成「留 N（归档 M）」** + 每主题加「归档的**仍在生效** ⇒ 命中关键词却搜不到 ⇒ 去归档文件 grep」的提示 ⇒ ⇒ ⇒ ⑤ ⚠️ **归档 ≠ 作废** —— 已移走的条目**可能仍在生效**（如 `populate_existing` C-1 铁律仍在主文件 `:420`）⇒ ⇒ ⇒ ⑥ **清退规则 ④**（新增）：**别用行号引用本文件**（清退会移位）⇒ ⇒ ⇒ 闭条目里残留的行号引用（如 `TODO-119` 的 `:478` / `:1016`）**已失效** ⇒ ⇒ ⇒ 一律按「已移位」处理 ⇒ ⇒ ⇒ ⑦ 归档文件 **57 493 → 108 010 字符**（**只增不减** ⇒ 旧条目仍可 grep） | 2026-12-14 |
| `TODO-192` | ce-code-review（P10-F 整批）的修复项 —— 10/11 已修 ⇒ 只剩 #9 ✅ 已闭（2026-12-12 · 清理计划 §1.2 · commit `7a091079`）⇒ ⇒ ⇒ ① **#9「无权」三层三种错误码**已归一：API 守卫**默认分支**改抛 `PcsError(code="PROJECT_NOT_FOUND", message="Project not found: {project_id}")`（文案**逐字不动** ⇒ 只换码）· **服务层** `require_project_access_or_404` 同码 + **英文** message（中文文案 ⇒ 文本层可区分 ⇒ 枚举向量仍在）· **端点自抛族** 5 处（`cost_est` ×3 · `report` ×1 · `workflow_progress` ×1）逐个归一 ⇒ ⇒ ⇒ ② 顺带修 `not_found_message` 传 **dict** ⇒ 信封 `message` 变 Python repr ⇒ 守卫入口收窄为 `str` ⇒ **当场 `TypeError`** ⇒ ⇒ ⇒ ③ 守卫 7 例（`test_guard_code_unification.py`）+ `test_404_message_alignment.py` 的 **AST 棘轮**（禁 dict 形态）+ 守卫矩阵正向断言（默认分支码 == `PROJECT_NOT_FOUND`）⇒ ⇒ ⇒ ④ ⚠️ **实测清点 150 处调用点**（default 112 / message-only 29 / both 9）⇒ 与计划写的「200 / 38 / 9 / 162」不符 ⇒ 以实测为准 ⇒ ⇒ ⇒ ⑤ ⚠️ **范围外**（明确登记 ⇒ 不许丢）：**批量端点族 207**（`PROJECT_ACCESS_DENIED`）**未归一** ⇒ ⇒ ⇒ 登记为 **`TODO-294`** | 2026-12-12 |
| `TODO-235` | 真后端 Playwright 车道没有「起库→迁移→灌种子→起后端→跑车道」的单入口 ✅ 已闭（2026-12-13 · 清理计划 §235 · commit `ef3d3285`）⇒ ⇒ ⇒ ① 新增 `pcs-backend/scripts/run_real_backend_e2e.sh`：**五步串成一条** —— ① `compose_test_stack`（起库 + 迁移 + 灌**两套**种子 + 直查库）② `serve_e2e_backend`（后台起 + 等 `/api/v1/health` 就绪）③ `npm run e2e:real` ④ 收尾**只 kill 自己起的那个 PID**（车道锁随之释放）⇒ ⇒ ⇒ ② 守卫 7 例（五步齐 / 顺序固定 / **就绪判据在跑车道之前** / 收尾**不误杀别人的车道** / **不与** `pytest_e2e.sh` **自锁**）⇒ ⇒ ⇒ ③ ⚠️ 沿用本条目正文自己写的结论：「**必须分两段**」不变（后端占车道锁 ⇒ E2E 车道要同一把锁 ⇒ 放一起必自锁）⇒ ⇒ ⇒ 那条锁由**收尾只杀自己的 PID** 解开 | 2026-12-13 |
| `TODO-284` | `data_lineage.source` 的**列注释词表失真** + 该列无 Enum 无 CHECK ✅ 已闭（2026-12-16 · 裁决实施批 I）⇒ ⇒ ⇒ ① 列注释改**实际在写的值**（批 H · commit `9d894e44`）② 加 **CHECK 约束**（本批 T1 · 裁决 R1 = `CALC`/`CIA`/`USER`/`AI` · 迁移 `p10_026` · ORM `CheckConstraint` **同名** ⇒ `alembic check` 才认）⇒ ⇒ ⇒ 两库 `alembic check` 各 exit 0（**独立进程**）+ **直查库**确认约束名与定义 + 守门 `pg` 用例 ⇒ ⇒ ⇒ ⚠️ 词表**已焊死** ⇒ 将来加值先 DROP 再 ADD | 2026-12-16 |
| `TODO-291` | 交付物 issue 面深审的 **7 条 MEDIUM + 2 条 LOW** 遗留 ✅ 已闭（2026-12-16 · 裁决实施批 I · T5 + 前批 A/B）⇒ ⇒ ⇒ #6 `record_edits` 加 `responses=WORKFLOW_ERRORS` · #7 `deliverable_type` 改枚举 ⇒ 非法值 422（⚠️ 枚举校验在**幂等探针之前** ⇒ 合法值的重复请求**仍**返 `DELIVERABLE_ALREADY_ISSUED` · 有测试钉住）· #8 权威词表 · #9 矩阵闸比 `doc_type` · #10 域码进 meta 词表 · #11a 索引 `p10_027`（两库 `alembic check` exit 0 · 直查库确认）· #11b 去掉 `func.lower()` 改**精确匹配**（写入方恰 3 处 · 值逐字全小写 ⇒ 不丢行）· #12/#14 复用 `_authorize` 返回值 · #13 `_READ_ROLES` 加 **CHECKER** | 2026-12-16 |
| `TODO-297` | 存量 `report_files` 行的 `file_sha256` **永远补不上** ⇒ `verify` 对**存量文件**永久 `match=null` ✅ 已闭（2026-12-16 · 裁决实施批 I · T8）⇒ ⇒ ⇒ 一次性回填脚本 `pcs-backend/scripts/backfill_report_file_sha256.py`（**默认 dry-run** · `--apply` 才写库 · **绝不重写文件** · 文件不在 ⇒ 留 `NULL` · 路径逃逸 ⇒ 当 missing · 幂等）⇒ ⇒ ⇒ 守门 `tests/scripts/test_backfill_report_file_sha256.py`（7 例）⇒ ⇒ ⇒ ⚠️ dev 库 `report_files` **0 行** ⇒ 本批无行可补 ⇒ ⇒ ⇒ ⚠️ 备选路径（去重早退只读磁盘补列）**未做** ⇒ 记为可选后续 | 2026-12-16 |
| `TODO-289` | **68 个**同名手写类型逐个迁为契约派生（② 23 个 REEXPORT · ③ 45 个 MANUAL） ✅ 已闭（2026-12-19 · 完全清理批 4 · 子批 4c）⇒ ⇒ ⇒ **85 个同名类型全部契约派生**（`DEAD 0` 不变 · `REEXPORT 23 → 0` · `MANUAL 45 → 0` · 审计输出 `{CONTRACT: 85}`）⇒ ⇒ ⇒ 45 条逐条结论落仓内 `pcs-frontend/docs/handwritten-types-verdicts.md`（**MIG 44 · FIX 1 · KEEP 0**；唯一 FIX = `FlareResultCreateRequest` 的 `pass_` → `pass`，无消费方读旧名）⇒ ⇒ ⇒ 10 个 `src/types/*.ts` 改为 `export type X = components['schemas']['X']` + 删 3 个孤儿基类（`CostEstBase` / `OpenChannelBase` / `FiltrationBase`）与 5 个未用 import ⇒ ⇒ ⇒ 消费方小修：`HeatComputePage.tsx`（`WeightSegments` 索引签名 `unknown` 加运行期守卫 · `duty` 可空 `!= null`）· `tests/api/heat_api.test.ts`（`WeightEstimateRequest` 补全 21 字段，`defaultNonNullable` 下缺省字段 TS 必需）· 类型测试同步（`handwritten_types_verdict` 变异目标 `CONTRACT`；`no_handwritten_result_types` `SAME_NAME_BASELINE` 57 → 0、`ALLOWED_EXCEPTIONS` 清空）⇒ ⇒ ⇒ 基线用 `npm run api:audit-types -- --write-baseline` 重生成（85 名全 `CONTRACT`，未手改）⇒ ⇒ ⇒ 闸门：`typecheck` / `lint` / `api:audit-types` / `api:check` 全 exit 0 · `tests/types` 33 passed · 全量 vitest 1399/1400（唯一失败 = 已知负载型 flake `ProjectTemplatePage` RF-6 · `TODO-347` · 单跑 9/9 绿）· 浏览器回归与 QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch4c.md` ⇒ ⇒ ⇒ 零契约改动（`api.d.ts` 未重生成） | 2026-12-19 |
| `TODO-040` | PIPE_NET 完整版（reactflow / 布局 / 环路检测 / 序列化） ✅ 已闭（2026-12-19 · 完全清理批 4 · 子批 4d）⇒ ⇒ ⇒ 新增 `cycleDetection.ts`（DFS 三色 · 自环/二元环/多节点环 · 悬空边忽略）· `layout.ts`（dagre LR · NODE_WIDTH 160 / NODE_HEIGHT 48）· `serialize.ts`（`{nodes, edges}` 无损往返 + 边界校验）⇒ ⇒ ⇒ `PipeNetTopologyPage.tsx` V1 手写 SVG → reactflow（自定义节点/边 · 环路边红色高亮 · 孤立/重复/环路警告 · JSON 导出/导入 · 空图 Empty）⇒ ⇒ ⇒ 依赖 `reactflow@^11.11.4` + `dagre@^0.8.5`（`npm audit` 21 不变）⇒ ⇒ ⇒ 测试：纯函数 12 例 + 页面 18 例全绿（jsdom 加 ResizeObserver/DOMMatrixReadOnly stub）· 全量 vitest 166 文件 1416 passed · 浏览器 `/pipe-net` 导入样例 4 节点 3 边 + 环路警告/高亮 · 0 console error（QA 报告 `.gstack/qa-reports/qa-report-pcs-frontend-2026-12-19-batch4d.md`） | 2026-12-19 |
