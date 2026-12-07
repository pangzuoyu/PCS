# 批 J —— 解决批 I 遗留 + 跨批残余（TODO-245 / 246 / 247 / 258）

## Context

批 I 闭了 TODO-255/256/257，留 8 条遗留（对照表 §七）+ 4 条跨批残余。
用户 2026-12-08 裁了 4 个点，并定范围：

| 裁决 | 内容 |
|---|---|
| **D-4** | TODO-258「重发一版」⇒ **不做** ⇒ 登记为**已知限制**（不动状态机、不动审计链）|
| **D-5** | TODO-245 ⇒ **commit 拒 BLOCK**（PRO/II 22 条规则在 commit 生效）|
| **D-6** | `deliverable_versions.description` ⇒ **改名 `version_description`**（DB 列 + API 字段一起改）|
| **范围** | 机械落地那几条 + TODO-246/247 ⇒ **不含** T-08（大改）· **不含** P10-D（压测）|

⚠️ **动手前实测推翻的三个前提**：

1. **TODO-246 的「`unit_id` 从不填充」已过时** ⇒ 批 C 填了 **2 处**（PR-V13/V14 的单元级规则）
   ⇒ 余下 24 处里 **20 处是「流级」冲突**（PR-V01~V12 · 本就无 unit ⇒ `None` 正确）
   ⇒ ⇒ ⇒ 真正要补的是 **PRX-V01~V08 这 8 条单元级交叉规则**；
2. **TODO-247 的证据比条目说的更硬**：`sample/dmc.inp` 头行
   `DIMENSION METRIC, STDTEMP=0, STDPRES=1.03323` ⇒ **1.03323 = 1 atm（kg/cm²）**
   ⇒ ⇒ ⇒ 真实单位是 **kg/cm²**，而 parser 乘 `_KPA_TO_PA`（×1000）⇒ **差 ~98 倍**；
3. **TODO-245 不能在 commit 重跑规则**（文件已删）⇒ ⇒ ⇒ 只能吃 **preview 时算好的 `conflict_report`**
   ⇒ ⇒ ⇒ commit 读 `sim_imports` 的 preview JSON ⇒ blocks 非空 ⇒ 拒。

## 工作项

| # | 内容 | 落点 |
|---|---|---|
| **J-1** | SUP-004 §3.5 剩余 3 项配置：`sequence_name` / `enable_as_built` / `enable_information_only` ⇒ 新列 + **消费者**（两个 409 闸）| `projects` +3 列 · 迁移 `p10_013` · `ProjectSequenceConfig` |
| **J-2** | **版本代码手动指定**（§3.2）+ **版本代码校验器**（§5.1）⇒ 签发请求可选 `rev` ⇒ 校验「在有效序列内」⇒ 非法 ⇒ 409 `VERSION_CODE_INVALID` / `VERSION_CODE_NOT_IN_SEQUENCE` | `revision_sequence.py`（**纯函数**）· `DeliverableIssueRequest` · 前端输入框 |
| **J-3** | `description` ⇒ `version_description`（D-6）⇒ **DB 列 + ORM + 契约 + 前端**（请求与响应一起改）| 迁移 `p10_014`（`RENAME COLUMN`）· `deliverable_write.py` · 前端 `DeliverableSignDialog` |
| **J-4** | `-INFO` 前端展示 ⇒ 当前 Rev 列识别信息参考版 ⇒ 挂「信息参考」标记 | `DeliverableProgressPage` |
| **J-5** | TODO-245：commit 遇 BLOCK ⇒ 拒（D-5）⇒ 新错误码 `SIM_PROII_IMPORT_BLOCKED` | `commit_proii_stateful` · `imports.py` |
| **J-6** | TODO-246 三处债：`block_on_error` **真抛**（现在三个入口全 no-op）· `unit_id` 补进 **8 条单元级** PRX 规则 · `_StreamLike` **死代码删除** | `conflict_resolver.py` · `proii_rules.py` ⇒ ⚠️ **实际改成「删参数」**（见 §执行结果 · 偏差 1）|
| **J-7** | TODO-247：`.inp` 压力单位 ⇒ 从 `DIMENSION ... STDPRES=` **推导**（kg/cm² / kPa / bar / psia / mmHg）⇒ 缺声明 ⇒ 回落 kPa + warning | `proii_parser.py` |
| **J-8** | TODO-258 登记为**已知限制** + 台账闭项 + SPEC 修订登记 + QA 报告 | `TODOS.md` · `docs/PCS-NOTE-SPEC-SUP-004-…` |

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

- 契约变更 ⇒ 滚 `docs/openapi-baseline.json` + 重生成前端类型；
- 改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`；
- 新增模块/改依赖 ⇒ 滚 `docs/architecture/module-dependencies.md`；
- 每条棘轮做一次**变异**看它红；
- commit（**不 push**，除非另行授权）· QA 报告落 `.gstack/qa-reports/`。

## 尚未解决的问题（执行前就要知道）

1. **`sequence_name` 的消费者只能是「回显」** ⇒ 落库后若前端不显示 ⇒ 就是批 I 刚清掉的「死配置」形状
   ⇒ ⇒ ⇒ 必须给它一个**真的读点**（项目配置回显端点）⇒ 否则**不做这列**。
2. **J-2 的「有效序列内」是本批自定的口径**（SPEC 只写「必须在有效序列内」）⇒
   我裁：**允许跳号 / 不允许重复或回退 / 段必须与版本目的匹配** ⇒ 若与产品预期不同 ⇒ 改口径要改测试。
3. **J-3 改名会同时改请求体字段**（`description` ⇒ `version_description`）⇒ **前端 + mocks 必须同批改**
   ⇒ ⇒ ⇒ 漏一处 ⇒ `tsc` 红（生成类型强制）⇒ 这是好事。
4. **J-5 只拦 PRO/II**（Excel 路径不拦）⇒ 用户裁的是 PRO/II ⇒ 不外推。
5. **J-6 的 `block_on_error` 变真抛 ⇒ 影响面**：`resolve_batch` 现有 5 个调用方**全部显式传 `False`**
   ⇒ ⇒ ⇒ 改成真抛**不改变既有行为**（但 `resolve_proii_import` 的默认是 `True` ⇒ 预览路径必须显式传 `False`）。
6. **J-7 只改 `.inp` 的 `PRESSURE=`**（`.out` 的 `PRESSURE, KG/CM2` 本来就带单位）⇒
   ⚠️ **存量已入库的压力值不会自动订正**（历史数据仍是错的）⇒ 本批只保证**新导入正确** ⇒ 登记。
7. **T-08 / P10-D / TODO-224/225/226**（上线前置，**交人**）⇒ 本批**不做** ⇒ 维持登记。

---

## 执行结果（2026-12-08 · 批 J 落地）

| # | 落地 | 落点 |
|---|---|---|
| **J-1** | `sequence_name` / `enable_as_built` / `enable_information_only` 三列 + 迁移 `p10_013` + 两个 409 闸 + **回显端点** `GET /projects/{id}/version-sequence` | `app/models/project.py` · `app/services/deliverable_service.py` · `app/api/v1/projects.py` · `app/schemas/project.py` |
| **J-2** | 手动版本代码：`revision_sequence.validate_manual_rev`（**纯函数**）· 签发请求可选 `rev` ⇒ 409 `VERSION_CODE_INVALID` / `VERSION_CODE_NOT_IN_SEQUENCE` · 前端输入框 | `app/services/revision_sequence.py` · `app/schemas/deliverable_write.py` · `DeliverableSignDialog.tsx` |
| **J-3** | `description` ⇒ `version_description`（**DB 列 + 请求 + 响应 + 前端 + mocks**）· 迁移用 `RENAME COLUMN`（保数据保类型）| `p10_013` · `app/schemas/deliverable.py` · `app/schemas/deliverable_write.py` · 前端 |
| **J-4** | `-INFO` 标记 ⇒ 「当前 Rev」列挂「信息参考」标记 | `DeliverableProgressPage.tsx` · `src/api/deliverables.ts::INFO_MARKER` |
| **J-5** | commit 遇 BLOCK ⇒ 422 `SIM_PROII_IMPORT_BLOCKED`（闸位在 404/409/410 之后 ⇒ 既有码先赢） | `app/services/import_service.py` |
| **J-6** | `block_on_error` **删参数**（不是「真抛」）· `unit_id` 填进 PRX-V02/V03/V05/V06（归属唯一才填）· `_StreamLike` 删除 | `app/services/conflict_resolver.py` · `app/services/proii_rules.py` |
| **J-7** | `.inp` 压力单位从 `DIMENSION … STDPRES=` 推导（5 个单位 + 容差 0.5%）· 缺声明 ⇒ 回落 kPa **+ 警告** | `app/services/proii_parser.py` |
| **J-8** | TODO-245/246/247/258 **闭**（台账 + 归档）· D-4 登记为**已知限制** · SPEC 修订登记（§5）· QA 报告 | `TODOS.md` · `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` |

**新增测试**：后端 **65 例**（`p10_013` 迁移 9 · PRO/II 压力单位 13 · commit 拒 BLOCK 5 ·
冲突契约债 12 · 版本序列契约 12 · `validate_manual_rev` +14）
⇒ ⚠️ **65 = 默认车道 6636 − 批 I 的 6571** ⇒ ⇒ ⇒ **与车道增量逐例对齐**（不是估的）
⇒ 前端 **3 例**（`version_description` 请求体 · `rev` 传/不传 · `-INFO` 标记）。

### 与计划的**偏差**（⚠️ 逐条登记）

1. **J-6 改成「删参数」而非「真抛」** ⇒ 理由：本仓拦截点**只有两处**
   （流级 `StreamService.create` · PRO/II 级 commit）⇒ 让 resolver 也抛 ⇒
   **第三个拦截点** ⇒ 那是**新债**（谁拦 · 抛什么码 · 谁转换 三处各自为政）
   ⇒ 口径改为「**resolver 只出报告**」⇒ 行为**完全不变**（原参数是 no-op）。
2. **J-3 的迁移并进 `p10_013`**（计划写的是独立的 `p10_014`）⇒ 理由：改名与加列
   属同一次「版本序列配置」变更 ⇒ 一次迁移少一次版本号 ⇒ ⚠️ 代价：`p10_013`
   同时含「加 3 列」与「改名」⇒ 回滚时两件事一起退。
3. **J-1 的 `sequence_name` 消费者是**回显端点**（API）⇒ **前端暂未消费**
   ⇒ ⇒ ⇒ 用户界面**看不到**序列名（只 API 能读）⇒ 登记为已知限制。
4. **J-7 只覆盖 `.inp`**（`.out` 的 `PRESSURE, KG/CM2` 本来就带单位）⇒
   **存量已入库的压力值不会自动订正** ⇒ 登记为已知限制。

## 尚未解决的问题（批 J 结束后）

1. ⚠️ **存量压力值仍是错的**（J-7 只保证**新导入**正确）⇒ ⇒ ⇒ 要订正需**数据迁移**
   （按项目单位重算 `pressure_pa`）⇒ ⇒ ⇒ **未做** ⇒ 须另立 TODO。
2. ⚠️ **`sequence_name` 前端不可见**（只有 API 回显）⇒ ⇒ ⇒ 要么前端加展示
   （项目配置页）⇒ 要么**删掉这列**（否则是「只有 API 消费者」的半死配置）⇒ **未裁**。
3. ⚠️ **手动版本代码的「有效序列内」是 PCS 自定口径**（三条判据 · 见 SPEC 修订登记
   §5.5）⇒ ⇒ ⇒ 若产品预期不同 ⇒ 改口径要改测试。
4. ⚠️ **PRX-V03 在 `.out` **完全没有** UNIT SUMMARY 时整段跳过** ⇒ ⇒ ⇒
   「`.inp` 有单元而 `.out` 一条都没有」**判不出来**（既有短路 · 未改）。
5. ⚠️ **PRO/II 压力单位靠 `STDPRES` 猜**（认不出 ⇒ kPa + 警告）⇒ ⇒ ⇒
   真实文件若**不写** `STDPRES` ⇒ 仍按 kPa（**迁移前行为**）⇒ ⇒ ⇒
   存量 6 个样本文件全走回落分支。
6. ⚠️ **Excel 导入路径不拦 BLOCK**（D-5 只裁了 PRO/II）⇒ ⇒ ⇒ 不外推。
7. ⚠️ **T-08 / P10-D / TODO-224/225/226**（上线前置）⇒ 本批**不做** ⇒ 维持登记。
8. ⚠️ **批 J 未 push**（授权只覆盖批 G+H）⇒ ⇒ ⇒ 需用户授权。
9. ⚠️ **TODO-069 冲突仍在**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）
   ⇒ ⇒ ⇒ D-4 已裁「不做」⇒ ⇒ ⇒ 但**旧裁决本身**未被推翻 ⇒ 将来要改 ⇒ 须先写计划。

### ⚠️ 批 J **自己打回自己**的一次（**「绿灯」不可信**）

**改 ORM 列名（`description` ⇒ `version_description`·D-6）⇒ 默认车道 **101 例红**。**

- **现象**：红的**是** `test_todos` / `test_workflow_progress_api` / `test_record_publication_gate` 等
  **与改动看起来无关**的用例 ⇒ ⇒ ⇒ 全是
  `TypeError: 'description' is an invalid keyword argument for DeliverableVersion`；
- **根因**：ORM 改名 ⇒ ⇒ ⇒ 全仓 `DeliverableVersion(description=…)` **构造点**同时断
  ⇒ ⇒ ⇒ 而 `grep description=` 给出 **37 处**（只有 15 处是该模型 ⇒ 其余是别的模型的同名字段）；
- **修法**：**AST 判据**（判据落在**类名**上 ⇒ `kw.value.lineno` 定位）⇒ 只改 15 处
  ⇒ ⇒ ⇒ 其余同名字段**一个不碰**（解法已回写：
  `docs/solutions/workflow-patterns/rename-orm-column-breaks-all-constructor-call-sites.md`）；
- ⚠️ **失败原因唯一**（101 个失败**同一句** TypeError）⇒ ⇒ ⇒ 排除「环境/依赖坏了」
  ⇒ ⇒ ⇒ 一处根因 ⇒ 一次修完；
- ⚠️ **代价**：改名当天才知道全仓断点 ⇒ ⇒ ⇒ 下次横切式改名 ⇒ **先跑 AST 扫描**再动 ORM。

