# 批 K —— 解决批 J 残余 7 条（用户 2026-12-08「解决以上部分」）

## Context

批 J 落地后留 9 条残余（计划 §「尚未解决的问题（批 J 结束后）」）。
用户 2026-12-08 裁了 3 个点：

| 裁决 | 内容 |
|---|---|
| **K-D1**（item 2）| `projects.sequence_name` ⇒ **前端展示**（不是删列）|
| **K-D2**（item 6）| D-5 的「commit 拒 BLOCK」⇒ **外推到 Excel 路径**（新增错误码）|
| **K-D3**（item 1）| 落库用 **MPaG**；**按元数据单位换算** ⇒ 元数据是**绝对压力**就**转成表压** |

⚠️ **动手前实测推翻的三个前提**：

1. **item 1 不是「数据迁移」问题，是「代码违反契约」问题** ——
   `streams.press` 的权威口径**早就定了 = MPaG**
   （spec DICT-007-SUP-011 §4.4 `pressure_mpag → press` · ORM 注释 · schema 描述 ·
   前端标签「压力 MPaG」）⇒ ⇒ ⇒ **不是契约争议** ⇒ ⇒ ⇒
   **代码有 5 处违反它**（导入写 kPa · 手填按 kPa 折算 · pipe.py 把 MPaG 当 Pa 读 ·
   出口流把 Pa 写进 MPaG 列 · 管道落库把 Pa 当 MPaG）。
2. **没有存量压力值要迁移** ⇒ 实测 `pcs` 库 `streams` 2 行、`press` 非空 **0 行**
   ⇒ ⇒ ⇒ **无需数据迁移**（`pcs_test` 那 214 行是车道夹具数据）⇒ ⇒ ⇒
   本项的真解 = **堵住源头** + 登记。
3. **item 5 的前提是假的** ⇒ `sample/` 里 PRO/II 相关 5 个文件，**只有 `dmc.inp` 是 `.inp`**，
   而它**有** `STDPRES=1.03323` ⇒ **不走回落分支**；另外 4 个是纯 `.out`。
   ⇒ ⇒ ⇒ 且 **`dmc.out:71` 也回显了 `DIMENSION … STDPRES=`** ⇒ ⇒ ⇒
   回落口径可以拿 `.out` 兜底。

## 口径（**本批的单一口径**）

| 层 | 单位 | 说明 |
|---|---|---|
| **存储** `streams.press` / `stream_state_points.press` | **MPaG（表压）** | spec + ORM + schema + 前端标签 |
| **API 请求体** `press` | **MPaG（表压）** | 同上（手填路径原样落库）|
| **内部 SI** `ParsedStream.pressure_pa` | **绝对压力 Pa** | 解析器内部一律绝对 ⇒ 既有冲突规则语义不变 |
| **PRO/II `.inp`** `PRESSURE=` | 由 `DIMENSION … STDPRES=` 反推 ⇒ **绝对** | STDPRES = 该单位下的标准压力 ⇒ 绝对 |
| **Excel** `Pressure (kPa)` | **绝对压力 kPa**（默认）| 新增别名 `Pressure (kPaG)` = 表压 |

⇒ 转换只在**两个边界**发生：① 落库边界（绝对 Pa ⇒ 表压 MPaG）② 读取边界（表压 MPaG ⇒ 绝对 Pa）。

## 工作项

| # | 内容 | 落点 |
|---|---|---|
| **K-1** | **压力单位契约落地**：新建 `app/services/pressure_unit.py`（单一真源：`pa_abs_to_mpag_gauge` / `mpag_gauge_to_pa_abs` / `STANDARD_ATMOSPHERE_PA`）⇒ 修 5 处违规 + Excel 模板口径（`Pressure (kPa)`=绝对 · 新增 `Pressure (kPaG)` 别名）| `pressure_unit.py`（新）· `import_service.py` · `stream_service.py` · `pipe.py` · `pipe_chain_persist.py` · `excel_parser.py` |
| **K-2** | `sequence_name` **前端展示** | 前端 `api/projects.ts` + `DeliverableProgressPage.tsx` + 测试 |
| **K-3** | Excel commit **也拒 BLOCK** ⇒ 新错误码 `SIM_IMPORT_BLOCKED`（闸位在 404/409/410 之后 ⇒ 既有码先赢）| `import_service.py` |
| **K-4** | **PRX-V03 不再静默短路**：`.out` 存在但**无 UNIT SUMMARY 段** ⇒ 报冲突（不再整段跳过）| `proii_rules.py` |
| **K-5** | **STDPRES 回落兜底**：`.inp` 无 STDPRES ⇒ 改查 `.out` 的 DIMENSION 行 ⇒ 两边都没有才回落 kPa + 警告 | `proii_parser.py` |
| **K-6** | 手动 rev「有效序列内」口径**文档化核对**（已写进 SPEC 修订登记 §5.5 ⇒ 核对齐全即可）| `docs/PCS-NOTE-SPEC-SUP-004-…` |
| **K-7** | **TODO-069 冲突登记**：写 NOTE（冲突内容 + D-4「不做」+「旧裁决未被推翻，将来要改须先写计划」）+ 归档条目加交叉引用 + 台账登记 | `docs/PCS-NOTE-…-TODO-069-…` · `docs/archives/TODOS-closed.md` · `TODOS.md` |

## 每批共同验证（**车道逐条列名 + 跑没跑 + 多少 passed**）

```bash
cd pcs-backend
uv run pytest -q                                   # 默认（内存 SQLite）· ⚠️ 必须在本目录下
bash scripts/pytest_pcs_test.sh                    # pcs_test @ :5433
bash scripts/pytest_pg.sh                          # PG（pcs_pgtest）· ⚠️ 与 E2E 互斥
bash scripts/pytest_e2e.sh                         # E2E
uv run pytest -m visual -q
uv run ruff check app tests
cd .. && uv run python scripts/check_sast.py
uv run python pcs-backend/scripts/check_openapi_payload_coverage.py
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline
bash pcs-backend/scripts/check_migration_idempotency.py
bash scripts/check_docs_complete.sh
cd pcs-frontend && npm run typecheck && npm run lint && npm run test
```

- 每条棘轮做一次**变异**看它红；
- commit（**不 push**，除非另行授权）· QA 报告落 `.gstack/qa-reports/`。

## 尚未解决的问题（执行前就要知道）

1. **K-1 会改变既有 API 行为**：手填 `press` 现在按 **kPa** 折算 ⇒ 改成 **MPaG**
   ⇒ ⇒ ⇒ 一个「填 200（以为是 kPa）」的请求现在会被 **SIM-V03 BLOCK**（> 100 MPa）
   ⇒ ⇒ ⇒ 这是**故意**的（契约一直是 MPaG）⇒ 但**存量调用方**会撞 ⇒ 须登记。
2. **K-1 的绝对/表压换算用**标准大气压 101325 Pa**（写死常量）⇒
   **不读**项目的 `meteorology.pressure` 配置（站点海拔）⇒ 现场大气压 ≠ 标准时会有偏差 ⇒ 登记。
3. **K-3 会把 Excel 导入从「逐条跳过 BLOCK 流」改成「整单拒」**
   ⇒ 语义与 PRO/II 对齐（用户裁的「也拦」）⇒ 但比现状严格 ⇒ 登记。
4. **K-4 报什么级别**：PRX-V03 是 **WARN** ⇒ 「`.out` 无 UNIT SUMMARY」也报 WARN
   ⇒ **不拦入库** ⇒ 它是「看得见的缺口」，不是闸 ⇒ 登记。
5. **K-2 的前端消费点**选**交付物进度页**（版本代码校验已在那条链路上）⇒
   ⇒ 「项目配置页」本批**不做**。
6. **不 push**：批 I / 批 J / 批 K 都等用户授权。

---

## 执行结果（2026-12-08）

**QA 报告**：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-08-batch-k.md`（gitignore ⇒ 落本地）

| 项 | 结果 |
|---|---|
| 默认车道 | **6683 passed**, 205 skipped, 8 deselected, 1 xfailed（848.96 s）⇒ 批 J 6636 ⇒ **+47** |
| `pcs_test` | **103 passed**, 6794 deselected（26.74 s）|
| PG | **56 passed**, 6841 deselected（67.53 s）⇒ 第 1 次并发跑时 `test_ws_delivers_notification_published_by_another_worker` 红 1 例 ⇒ **单独重跑 ⇒ 56 全绿** ⇒ **负载导致的时序抖动，非批 K 回归**（本批未碰 websocket/Redis）|
| E2E | **40 passed**, 6857 deselected（18.55 s）|
| 视觉 | **4 passed**, 6893 deselected（5.32 s）|
| 闸门 | ruff · openapi 裸字段 · G-08 契约基线 · SAST · 告警规则 · 镜像漏洞 · 迁移幂等 · 文档完整性 ⇒ **全绿**；alembic check 在 `pcs` / `pcs_test` **各一独立进程** ⇒ **均 `p10_013 (head)` + exit 0 + 直查库确认** |
| 前端 | typecheck clean · lint clean · **vitest 1193 passed** · 浏览器：`版本序列` 的 `Tag` 可见 · `version-sequence` 200 · 控制台 0 error |
| 变异自证 | **9 次**，每次都红并恢复（⚠️ M4 第一次**打偏** ⇒ 命中同名先出现的 PRO/II 闸门 ⇒ 改锚点后命中 K-3 ⇒ 3 例红）|

**本批额外修掉的缺陷**：
① 🔴 Excel **合法文件**被 SIM-V04 判非法（归一时机两条路径不一致 ⇒ 已在解析层归一）⇒
`docs/solutions/workflow-patterns/import-gate-must-not-reject-legal-input.md`；
② 🟡 `_to_http` 用 `str(err)` ⇒ core 风格 `PcsError` 的 `args` 为空 ⇒ **消息丢失**（只修了 `streams.py` 那一份 ⇒ 其余 6 份 ⇒ **TODO-262**）；
③ 🟡 存量 kPa 口径夹具 ⇒ **84 例红** ⇒ 夹具改 MPaG 口径（不放宽断言）。

**新增台账**：TODO-260（标准大气压写死）· TODO-261（K-1 改 API 语义）· TODO-262（`_to_http` 副本）· TODO-263（Excel `Phase` 词表无文档）。

### 尚未解决的问题（批 K 结束后）

1. **TODO-260** 压力换算写死 101325 Pa ⇒ 不读站点海拔。
2. **TODO-261** K-1 改了 API 语义 ⇒ 存量调用方会撞。
3. **TODO-262** 6 个路由的 `_to_http` 副本仍丢消息。
4. **TODO-263** Excel `Phase` 合法词表无文档。
5. ⚠️ **PG 车道有一条时序敏感的 ws 用例** ⇒ 并发跑会红 ⇒ 车道**顺序**跑（不得与默认车道并发解读）。
6. ⚠️ **未 push**：批 I / 批 J / 批 K 都等用户授权。
7. ⚠️ **K-4 是 WARN ⇒ 不拦入库**（只是「看得见的缺口」）⇒ 若要拦 ⇒ 须另裁。
8. ⚠️ **K-2 只做了交付物进度页**（「项目配置页」未做）⇒ 登记为可选后续。
9. ⚠️ **K-6 只做了文档核对** ⇒ 「手动 rev 有效序列」口径**未加运行时校验** ⇒ 后续若要拦 ⇒ 须另裁 + 先写计划。
