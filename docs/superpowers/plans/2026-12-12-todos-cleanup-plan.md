# TODOS 剩余 51 条 · 清理计划（**2 批** · 2026-12-12 经 `/plan-eng-review` 修订）

> **排序**：能自裁的在前 · 必须人裁的在后（**不占批**）· **分批 = 2**。
> **用户裁决（2026-12-12 · 首轮）**：① `105/106/107` **合并**；② `192` #9 读完再写；③ **最多 2 批**；④ `259` 放最后一批。
> **工程评审裁决（2026-12-12 · `/plan-eng-review` · D1~D13）**：
> **D2** 批 1 收窄到主线 · **D3** **不合并**两列、改为**统一重叠值拼写** · **D4** 先全量清点守卫调用点 ·
> **D5** 加「枚举 ↔ CHECK」守卫（实测：**扩展既有** `tests/alembic/test_p8_011_streams_vocab.py`）·
> **D6** `046/055/062` 三条共用**一个审计脚本 + 棘轮** · **D7** `064` 三档机械判据 + 纳入 `api:audit-types` 棘轮 ·
> **D8** `274` 重新框成**缺陷修复**（非产品裁决）· **D9** 守卫矩阵同批更新 + 补正向断言 ·
> **D10** 迁移级验证进 **PG 车道** + 两库 `alembic check` + 直查库 · **D11** CIA 路由**先量规模**再**改注册表键**（零数据迁移）·
> **D12** `not_found_message` 传 dict 的 3 处**本批直接修** · **D13** `055` **直接改名不兼容** + 前端同批改。

---

## 批 1 · 词表 · 守卫 · 契约（**主线 3 条 + 必须同批的尾巴**）

### 1.0 批 1 收窄后的边界（D2）

| 进批 1 | 出批 1（→ 批 2）|
|---|---|
| `105` `106` `107`（词表拼写）· `192` #9（守卫码）· `110` `111` `274`（契约）· `055` `062` `046` `064`（词表治理）· `284` `283`（同族尾巴）| `138`（`TwoPhaseResult.project_id` ⇒ 血缘守卫）· `239`（设备状态 422）|

⚠️ 出批的两条**都不阻塞**主线 ⇒ `138` / `239` 进批 2。

---

### 1.1 词表拼写统一（D3-A：**不合并**，只统一重叠值的拼写）

**事实**（实测）：

| 项 | 事实 |
|---|---|
| `streams.source` | 4 值（`MANUAL`/`SIM_IMPORT`/`EXCEL`/`LAB`）· 录入通道 · `String(20)` · CHECK `ck_streams_source_valid` |
| `streams.source_type` | 13 值（3 人工/导入 + 10 `*_CALCULATED`）· 产出方式 · `String(30)` · CHECK `ck_streams_source_type` |
| 台账 `105` 自述 | **两列语义正交**；选项①「收窄 = 破坏既有契约，不划算」 ⇒ **采纳选项②** |
| 重叠且**拼写不同** | `MANUAL_ENTRY`↔`MANUAL` · `LAB_REPORT`↔`LAB`（`SIM_IMPORT` 已同名）⇒ **3 处** |
| 出口流 | `source` **继承上游录入通道**（不造第 5 值 · 台账 `107`）· `source_type = *_CALCULATED` |
| Excel 行 | `source=EXCEL` 但 `source_type=SIM_IMPORT` ⇒ **有意为之**（台账 `106`：按 `source` 区分）|

**动作**：

1. **枚举改名**（`app/core/enums.py`）：`StreamSourceType.MANUAL_ENTRY → MANUAL` · `LAB_REPORT → LAB`
   ⇒ ⚠️ **成员名与值同时改** ⇒ 两列的 3 个重叠概念从此**拼写一致** ⇒ 「同一概念两份拼写」消失，**列仍正交**。
   ⇒ ⚠️ **作用域只有 3 处**（**禁全局 grep 替换** · 局外声音实测）：
   `StreamSourceType` 枚举 · `streams.source_type` 列 · `stream_state_points.source_type` 列
   （`app/schemas/stream.py:411` 明写「与 `Stream.source_type` **同一词表**」）⇒ **同名不同词表**的
   `checklist.source_type`（`LAB_REPORT` 是其**合法值** · `app/schemas/checklist.py:55`）
   与 `StreamStatePoint.source_type` 的**列注释**（列的是另一套子集 · `app/models/project.py:760`）
   ⇒ **一个字都不许动**。
2. **ORM CHECK 同步**：`ck_streams_source_type` 的字面量文本随枚举改（**必须与迁移逐字一致** ⇒ 否则 `alembic check` 报漂移）。
3. **迁移 `p10_017`（新增 · 4 步 · 顺序不可换）**：
   ① `DROP CONSTRAINT ck_streams_source_type`（**期间不受约束**）；
   ② `UPDATE streams SET source_type='MANUAL' WHERE source_type='MANUAL_ENTRY'`；
   ③ 同上 `LAB_REPORT → LAB`；
   ④ 按**枚举取值**重建 `ck_streams_source_type`（由 `StreamSourceType` 迭代生成 ⇒ 迁移里**不写死字面量**）；
   ⇒ ⚠️ **不动 `ck_streams_source_valid`**（4 值未变 ⇒ 无需重建 ⇒ 少一次全表锁）。
   ⇒ ⚠️ **顺序不可换的原因**（2026-12-12 **在开发库 `pcs` 上实测校正**）：
   PG 的 CHECK **即时校验** ⇒ 两侧都被夹死 ——
   - 先 UPDATE 后换约束 ⇒ 旧值域（只有 `MANUAL_ENTRY`/`LAB_REPORT`）**当场拒写**新值
     ⇒ `IntegrityError: violates check constraint`（实测炸过）；
   - 先建新约束后 UPDATE ⇒ PG 建约束时**校验存量行** ⇒ 存量旧值违反新约束 ⇒ `ADD CONSTRAINT` 失败。
   ⇒ 唯一可行顺序：**DROP → UPDATE → ADD**（alembic 单事务 ⇒ 原子）。
   ⇒ ⚠️ **历史档不改**：`p9_015` 的硬编码**保留原样**（不追改已发布迁移）⇒ 由「守卫」保证「head 链上重建该 CHECK 的迁移必须从枚举取值」。
   ⇒ ⚠️ 回填里的**旧值字面量**（`'MANUAL_ENTRY'`）是**历史取值**、不是词表定义 ⇒ 守卫必须能区分二者。
4. **写入点**：Excel ⇒ `source=EXCEL` + `source_type=SIM_IMPORT`（**不动**）· PRO/II ⇒ `SIM_IMPORT` · 手工 ⇒ `MANUAL` · 出口流 ⇒ `source` 继承上游 + `source_type=*_CALCULATED`。
5. **契约**：`StreamResponse.source_type` 的 description 枚举值更新（**字段名不变** ⇒ 前端零改动）⇒ 滚 `openapi-baseline.json` + 前端快照 + `api.d.ts`（**本批一次滚**，与 1.3 / 1.4 / 1.5 的契约变更**合并**）。
6. **ADR**：写明「两列正交 + 重叠概念单一拼写」⇒ 闭 `105`（选项②）· `106`（口径定：不扩 `source_type`）· `107`（口径定：出口流继承上游，不造第 5 值）。

```
回填规则（更具体者胜）
  source = 'EXCEL' | 'LAB'          ⇒ 保留 source（更具体）
  否则                                ⇒ source = 映射后的 source_type
                                        MANUAL_ENTRY→MANUAL · LAB_REPORT→LAB · 其余同名
  ⚠️ EXCEL 行：source=EXCEL ∧ source_type=SIM_IMPORT ⇒ 两列**不同是有意的**
```

---

### 1.2 守卫码统一（`192` #9）+ 守卫参数形状修复（D12-C）

**读码结论**：无权（项目）当前有 **3 个 code** ⇒ 前端按 `code` 分流 ⇒ 仍能枚举存在性：

| 层 | 现状 | 位置 |
|---|---|---|
| ① API 守卫**默认分支** | `HTTPException(404, "Project not found: {id}")` ⇒ 信封 `code="HTTP_404"` | `app/api/v1/_guard.py:70-76` |
| ② 守卫 `not_found_code` 分支 | `PcsError(code=<各自>)` | `deliverables` / `report` / `records_actions`（各 3 处）|
| ③ 守卫 `not_found_message` 分支 | `HTTPException(404, detail=<文案>)` ⇒ 仍 `HTTP_404` | 38 处调用点 |
| ④ 服务层 | `PcsError(code="PROJECT_NOT_FOUND")` · message **中文** | `app/services/user_project_service.py:404` |
| ⑤ 端点自抛族 | `PcsError(code=PROJECT_NOT_FOUND/pms/bedd/...)` | `pms` / `bedd` / `projects` |

**清点先行（D4）**：**200 处** `check_project_access_or_404` 调用点 ⇒ 38 处传 `not_found_message` · 9 处传 `not_found_code`（含与 message 同传的）⇒ **默认分支 ≈ 162 处** ⇒ 逐处归类后才动代码。

**动作**：

1. **默认分支改抛** `PcsError(code="PROJECT_NOT_FOUND", message="Project not found: {project_id}", status=404)`
   ⇒ 124+ 处调用点**零改动** · ⚠️ 默认文案**一个字都不改**。
   ⇒ ⚠️ **钉子用例必须同批改写**（局外声音实测 · 不可当「自动绿」）：
   `tests/api/v1/test_404_message_alignment.py:60-76` 断言的是**异常类型**
   （`pytest.raises(HTTPException)`）⇒ 而 `PcsError` **不是** `HTTPException` 子类 ⇒ 必红
   ⇒ 改写为「断言 `PcsError.code == "PROJECT_NOT_FOUND"` **且** `message == f"Project not found: {project_id}"`」
   ⇒ **钉子语义不变**（文案一个字都不改），只是从异常类型改成信封字段。
2. **端点自抛族**逐个归一为 `code="PROJECT_NOT_FOUND"` + 同一句 message（逐字同形 ⇒ 不可区分）。
3. **服务层 message 改英文同形**（中文文案会让文本层可区分 ⇒ 枚举向量仍在）。
4. **批量端点族**（207 · `PROJECT_ACCESS_DENIED`）**不在本条范围** ⇒ 登记说明（逐字同形只做到同层内）。
5. **⚠️ 前端零处依赖 `HTTP_404`**（`src/api/errors.ts:62` 只判 `HTTP_403`）⇒ 前端零改动；MSW mock 已是 `PROJECT_NOT_FOUND`。
6. **守卫参数形状修复（D12-C）**：`sim_imports_query.py:353/390/450` 把 `not_found_message` 传成 **dict** ⇒ 信封 `message` 成了 Python 字面量 ⇒ **本批改传字符串** + **守卫入口加断言**（`not_found_message` 必须是 `str` ⇒ 传 dict **当场报错** ⇒ 机器挡住复发）。

---

### 1.3 词表治理三件套（D6-A：一个审计脚本 + 棘轮 · 三条共用）

| 条目 | 动作 |
|---|---|
| `046` | **一个审计脚本**（`scripts/check_vocab_consistency.py`）+ 棘轮：① 裸串词表清单（`app/models/**` 的 `default`/`server_default` 字符串常量）② `RECORD_TYPE_REGISTRY` 键风格一致性 ③ `cia_engine.REGISTRY` 键 ↔ 写库值一致性 ⇒ 越界即红 |
| `055` | **键统一到 PascalCase**（5 个蛇形键 → 类名：`cv_result`→`CvResult` · `restriction_result`→`RestrictionResult` · `flare_system_result`→`FlareSystemResult` · `cooling_tower_result`→`CoolingTowerResult` · `psychro_result`→`PsychroResult`）⇒ ⚠️ **直接改名，不兼容**（D13-C）⇒ **数据迁移 + 前端同批改** |
| `062` | **先量规模**（两库各查 `data_lineage` 里 `record_type IN ('ConfigAsset','ConfigVersion','EquipmentList')` 的行数 + 直接下游数）⇒ 再把 `cia_engine.REGISTRY` 的 **3 个键改成类名**（`ConfigAsset`/`ConfigVersion`/`EquipmentList`）⇒ ⚠️ **只改一侧**（不改写库端）⇒ ⚠️ **「零数据迁移」只对 `data_lineage` 成立**（它存**类名**）⇒ 若 `data_lineage` 里混有**表名风格**的存量行（如 `app/api/v1/cool_tower.py:470,506` 那类写手）⇒ **必须回填 + 正向断言** ⇒ 否则仍是**静默跳过**（`cia_engine.py:452-454`）|

**`055` 的连带（必须同批）**：

- ⚠️ **`record_type` 列有「两套取值」**（局外声音实测 · 必须分清）：
  | 列 | 存什么 | 例 |
  |---|---|---|
  | `data_lineage.record_type` | **类名**（写库端 `cls.__name__` · `app/services/lineage.py:109`）| `ConfigAsset` / `PipingResult` |
  | `record_comment` / `record_edits` / `lock` / `edit_conflict` | **注册表键** | `cooling_tower_result` / `PipingResult` |
  ⇒ ⇒ ⇒ **回填只动「存注册表键」的列** ⇒ 动错列 = 把血缘链打断（静默）。
- **数据迁移**（`p10_017` 追加 ⑤⑥）：`UPDATE <存键的列> SET record_type='CvResult' WHERE record_type='cv_result'`（**5 个键逐个** × 每张列）⇒ ⚠️ 列清单**先清点再写迁移**（ORM 侧 `String(50)` + 无 CHECK ⇒ 改值不受约束）。
- **契约**：`record_type` 的字面量联合（`api.d.ts:26428` 等）随枚举改 ⇒ 随本批**同一次**滚基线。
- **前端**：调用点按新键改（`src/mocks/seed/signFlow.ts:150` · `src/mocks/handlers.ts:131,242` 等）+ `src/types/api.d.ts` 重生成 ⇒ ⚠️ **前端零兼容期**（D13-C）⇒ 后端与前端**必须同批上线**。

---

### 1.4 契约具名模型（`110` `111` `274`）

| 条目 | 动作 |
|---|---|
| `110` | `CreateStreamRequest.payload` → `$ref StreamBase`；`state-points` body → `$ref StreamStatePointBase` ⇒ 裸载荷 **-2** |
| `111` | 后端 **3/3 已具名**（`StreamPropertiesResponse` / `StreamStatePointResponse` / `LineageGraphResponse`）⇒ 本批只改**前端** `src/api/stream.ts:125/134` 两条手写 `interface` → `components['schemas'][…]` 的 re-export ⇒ 前端拿到编译期约束 |
| `274` | **重新框成缺陷修复**（D8-A）：引擎**已实现** `_compute_Cv_gas`（`app/services/cv/cv_engine.py:206`）⇒ API 恒 422 是**缺口** ⇒ 动作：契约补 `Q_Nm3h`/`M`/`Z`/`gamma`/`xT`/`dP_pa`；`Q_m3h` 由**必填**改「**LIQUID 路径必填**」；错误文案**只列不合格的参数**；SPEC 记「cv 计算支持气体相态」<br>⚠️ **`TWO_PHASE` 走的是同一条气相分支**（`cv_engine.py:571-583`「TwoPhase 详细法留 P6+」）⇒ 放开 `GAS` 会**顺带放出 `TWO_PHASE` 的近似结果** ⇒ ⚠️ **人裁点**（见「尚未解决」10）|

⚠️ 本批**契约变更一次滚**（`openapi-baseline.json` + 前端快照 + `api.d.ts`）⇒ 裸载荷棘轮**不许涨**（上限 **71**）。

---

### 1.5 守卫与棘轮（D5-A / D6-A / D7-A）

| 守卫 | 内容 | 位置 |
|---|---|---|
| **扩展既有**枚举 ↔ CHECK 守卫 | `tests/alembic/test_p8_011_streams_vocab.py` **已覆盖** `phase`/`data_mode`/`source_type`（含「迁移里不得硬编码取值」的 AST 断言）⇒ 本批**扩展**：① 加 `ck_streams_source_valid`（4 值 · `p9_015` 硬编码 ⇒ 由 head 链上的新迁移重建 + 断言两者等价）② 加**双向**断言（`CHECK ⊆ 枚举` ⇒ 不许有枚举外的值）③ 断言「head 链上重建该 CHECK 的迁移**从枚举取值**」⇒ **历史档 `p9_015` 不改** | `tests/alembic/` |
| **词表一致性审计** | 裸串词表清单 + 两个注册表的键一致性（`046`/`055`/`062` 三条共用） | `scripts/check_vocab_consistency.py`（新）⇒ 挂进 `scripts/check_docs_complete.sh` |
| **前端类型棘轮** | 57 个手写类型**三档判据**（D7-A）：① 无消费方且与生成 schema 一致 ⇒ 删 ② 有消费方 ⇒ 改 re-export（消费者零改动）③ 字段不一致 ⇒ 人工核清单；全部纳入 `npm run api:audit-types` 的棘轮清单（**不许涨**） | `pcs-frontend/scripts/audit-handwritten-types.mjs` |
| **守卫正向断言** | 默认分支码 **必须** `== "PROJECT_NOT_FOUND"`（D9-A）⇒ 有人改回 `HTTP_404` 当场红 | `tests/api/v1/test_guard_matrix_strict.py` |

---

### 1.6 批 1 的验证面（逐条）

```
① 台账闸   python3 scripts/check_todo_ledger.py              exit 0
② 文档闸   bash scripts/check_docs_complete.sh               exit 0（含路径/语义/钉法 + 新词表闸）
③ 语义闸   python3 scripts/check_claude_md_gate_semantics.py exit 0
④ 车道（逐条列名 · **PG 与 E2E 严格串行** · 跑车道期间不改源码）
   默认 uv run pytest（≥ 7505）· PG scripts/pytest_pg.sh · E2E scripts/pytest_e2e.sh · 视觉 -m visual
⑤ 契约     export_openapi.py → gen-api-types.sh → check-api-drift.sh
           ⇒ 批末 cp openapi.json openapi-baseline.json
   裸载荷   check_openapi_payload_coverage.py ⇒ ≤ 71（不许涨）
⑥ 迁移     **两库各一次** `alembic check`（**独立进程** + **直查库** `alembic_version` · 退出码 **255**）
           ⇒ ⚠️ pydantic settings 缓存 ⇒ 同进程切 URL = **假绿**
⑦ 迁移级用例（D10-A）⇒ tests/alembic/ 加一条：真 PG 上跑完 p10_017 后
           ① streams 无 'MANUAL_ENTRY'/'LAB_REPORT' ② record_type 无 5 个旧蛇形键
           ③ 值域 == 新枚举  ⇒ 进 **PG 车道**（scripts/pytest_pg.sh · 唯一入口）
⑧ 守卫矩阵（D9-A）⇒ 受影响用例的 guard_code 期望值同批更新 + 补「默认分支码 == PROJECT_NOT_FOUND」正向断言
⑨ 变异自证   每条新守卫都要「改坏 ⇒ 打红」（/tmp 副本 · 零生产源码改动）
⑩ 前端     npm run typecheck / lint（--max-warnings 0）/ test（≥ 139 文件 1227 测试）
            + **浏览器回归**（login 200 + dashboard + 各路由 + 无 console error）
```

---

### 1.7 批 1 覆盖图（测试审 · ASCII）

```
CODE PATHS（批 1 改动）                                   USER FLOWS
[+] 词表拼写统一                                          [+] 物流列表「来源」列
  ├── 枚举改名 (MANUAL_ENTRY→MANUAL)                       ├── [★★ TESTED] 4 录入通道 + 10 出口流标签
  │   ├── [★★ TESTED] 枚举成员 == CHECK 字面量             └── [GAP] 旧拼写残留 ⇒ 列表不 500
  │   └── [GAP] CHECK ⊆ 枚举（不许有枚举外的值）        [+] 创建物流 ⇒ 列表出现新行
  ├── 迁移 p10_017 (4+2 步)                                └── [★  TESTED] source=MANUAL
  │   ├── [GAP→PG] 回填后无旧值                           [+] cv/calculate 气体工况
  │   ├── [GAP→PG] 值域 == 新枚举                          ├── [GAP→E2E] GAS ⇒ 200 + 数值（此前恒 422）
  │   └── [GAP→PG] record_type 旧键回填                   └── [GAP] 多参数不合格 ⇒ 文案只列不合格项
  ├── [★★ TESTED] 出口流继承上游 source（既有钉子）      [+] 无权访问他项目
  └── [★  TESTED] Excel 行 source≠source_type（有意）      ├── [★  TESTED] 404
[+] 守卫码统一 (192 #9)                                     └── [GAP] 无权 vs 不存在 ⇒ 响应体逐字相等
  ├── 默认分支 ⇒ PROJECT_NOT_FOUND
  │   ├── [★  TESTED] 124 处零改动（既有矩阵）             [+] 记录模块 URL（055 改名）
  │   ├── [GAP] 端点自抛族归一                             ├── [GAP→E2E] 旧蛇形键 ⇒ 422（不兼容是预期的）
  │   ├── [GAP] 服务层 message 英文同形                   └── [GAP→E2E] 新键 ⇒ 200
  │   └── [GAP] 矩阵 guard_code 期望值同批更新
  ├── not_found_message 分支（38 处 · 仍 HTTP_404）
  └── not_found_message 传 dict ⇒ 守卫入口断言
[+] 词表治理                                                LLM integration: 无
  ├── CIA REGISTRY 键改类名（先量规模）
  │   ├── [GAP→PG] 三类 record_type 行数 + 下游规模
  │   └── [GAP] 打开后标记范围正确（不多标）
  ├── 审计脚本 + 棘轮（046/055/062）
  └── 前端 57 类型三档判据 + 棘轮

COVERAGE（批 1 计划态）: 已覆盖 6 / 新增缺口 18
GAPS: 18（6 →PG · 5 →E2E · 7 →单测）
```

---

## 批 2 · 守卫 · 测试 · 前端 · 杂项（**`259` 放最后**）

| 条目 | 动作 |
|---|---|
| `141` | 全量测试迁到 `strict_client`（守卫测试唯一入口）⇒ 机械迁移 + 棘轮 |
| `145` | 遗留账号行：**登录路径**与**每请求路径**停用判定**相反** ⇒ 对齐 + 双向回归 |
| `144` | WS 握手拒绝原因到不了客户端（accept 前 close ⇒ 403）⇒ 让原因可达 |
| `280` | PG 车道 WS 用例偶发红 ⇒ **量化偶发率**（连跑 N 次）+ 加固 |
| `237` | 车道锁「残留进程占锁」⇒ **自动仲裁**（stale 锁超时清理）|
| `235` | 真后端 Playwright 车道**单入口**（起库→迁移→灌种子→起后端）|
| `236` | 真实登录路径 E2E（**不靠 mock 登录** ⇒ 覆盖真 JWT 签发路径）|
| `155` | 「真过 Redis + ARQ worker」端到端（AI 审计 + 报表生成）|
| `100`+`282` | 深审锚点已落 ⇒ 本批**实际排一次深审**（`test_deliverable_issue.py` + `record_edits`）⇒ 闭条目 |
| `092` | 后端端点 + refresh 查库**已落**（批 A1）⇒ 剩**前端角色分配 UI** + 文档 ⇒ 补 UI ⇒ 闭 |
| `138` | `TwoPhaseResult` 加 `project_id` ⇒ 血缘守卫可登记（迁移 + 血缘用例）⇒ ⚠️ **存量行无从推导**（该表**连 `workspace_id` 都没有** · `app/models/calc.py:631-665`）⇒ 只能 **nullable + 后补** ⇒ 见「尚未解决」11 |
| `239` | 设备状态**后端**词表校验（非法 ⇒ **422**）|
| `243` | `/sim/import` 纯骨架 ⇒ 模板版本在前端可见 |
| `278` | 其余 **5 类**结果记录的 mock POST 有状态（「保存后看到新行」）|
| `167` | 前端占位常量当项目 id（`src/pages` 已清零 ⇒ 余 `src/mocks` 36 + `env.ts` 4）⇒ 收口或改名 `MOCK_*` |
| `109` | `streamApi.listByProject` 手写轻量子集 ⇒ 统一到**契约派生** + 棘轮 |
| `244` | Excel 多余列：warning ⇒ **显式忽略 + 报告里列出**（不是静默丢弃）|
| `098` | 超 800 行文件拆分（`deliverable_service.py` / `mocks/handlers.ts`）|
| `223` | trivy 与 OSV **对账**（⚠️ **首次要联网拉漏洞库** ⇒ 单独跑，不混车道）|
| `146` | AI 可选依赖（`langchain`/`ollama`/`vllm`）进 optional-dependencies |
| **`259`** | **`.wolf/cerebrum.md` 清退（51k → ≤24k token）⇒ ⚠️ **本批最后一步** ⇒ ⇒ ⇒ **单独一次提交**（规则会被误删 ⇒ 不与其它步骤并发）|

⚠️ 本批**前端有改动** ⇒ 批末**浏览器回归**。

---

## C4 · **交人**（**不是批次** · 只出裁决单 · 不产代码）

⇒ 一条一行的提问清单（含背景 · 选项 · 影响面）⇒ 用户逐条回 ⇒ 回完另开批。
⚠️ 代填 = 编造（`226` 明写「不代填」）。

| 条目 | 要人裁什么 |
|---|---|
| `220` | react-router v6 → v7（**破坏性** · 4 条 advisory 含 1 high）⇒ 做不做 / 何时做 |
| `219` | 模板产出是**纯文本**还是 **HTML** ⇒ 决定 `autoescape`（**当前不可达** ⇒ 触发即做）|
| `147` | 是否引入 pgvector + `embedding_vector` 维度 |
| `150` | AI 端点的**权限模型**（角色集合 ⇒ 与 ADR-0050 `can_sign()` 一起定）|
| `206` | `project_templates` 的运营与发布流程（谁建 / 怎么发布 / 怎么下架）|
| `224` | 周期性备份（RPO ≤ 30 min）⇒ 运维资源 |
| `225` | 装不装 Alertmanager（告警静默 / 升级路径）|
| `226` | 应急联系人（**真实人员** ⇒ 不代填）|
| `287` | 残余 6 条 HIGH/CRITICAL：换发行版（trixie）vs 显式接受 + 定期重建节奏 |
| `148` | 内网网段（IT 提供 ⇒ 只影响真实启用）|
| `026` / `040` | P5 平铺字段 / PIPE_NET 完整版 —— **范围**裁决 |
| `238` / `240` | ADR-0025 的传播机制 + 发布期窗口 |
| `286` | RBAC 审计 / 限流下沉 `services`（**触发条件未到** ⇒ 等 worker 真要写时再做）|

---

## NOT in scope（**本计划明确不做** · 各带一行理由）

| 不做 | 理由 |
|---|---|
| **合并** `streams.source` 与 `source_type` | 台账 `105` 自述两列**语义正交** ⇒ 合并 = 破坏既有契约（选项①已明写「不划算」）⇒ 改为统一拼写（D3-A）|
| **批量端点族**（207 · `PROJECT_ACCESS_DENIED`）纳入统一 | 逐字同形只做到**同层内** ⇒ 跨族统一 = 扩大面 ⇒ 单独登记 |
| **改写历史迁移 `p9_015`** 的硬编码取值 | 历史档只加注记不改史实 ⇒ 由 head 链上的新迁移重建 + 守卫断言等价 |
| **旧 `record_type` 键的兼容期**（别名双解析） | D13-C 裁决：**直接改名不兼容** ⇒ 前端同批改 ⇒ 后端与前端**必须同批上线** |
| **CI/CD 流水线** | 单人开发裁决（`PCS CI/CD dropped`）⇒ 闸门走本地批末流程 |
| **前端浏览器回归**放在批 1 之外 | 本批**有前端改动** ⇒ 浏览器回归**含在批 1 的验证面 ⑩** |
| `026` / `040` / `147` / `150` 等 14 条 | 需人裁 ⇒ 进 C4 清单，**不占批** |
| **自动删旧守卫 / 放宽既有守卫** | 不许为了造证据而削弱生产守卫（`CLAUDE.md` 纪律）⇒ 新守卫一律**追加** |

---

## What already exists（**已有资产 · 本计划复用而非重建**）

| 已有 | 位置 | 本计划怎么用 |
|---|---|---|
| **枚举 ↔ CHECK 守卫**（含「迁移里不得硬编码」的 AST 断言）| `tests/alembic/test_p8_011_streams_vocab.py` | **扩展**（加 `source` + 双向断言 + 新迁移取值来源）⇒ **不新写一套** |
| **守卫矩阵**（审计脚本产出的端点集 + `guard_code` 期望 + 棘轮）| `tests/guard_matrix_*.py` · `tests/api/v1/test_guard_matrix_strict.py` | **复用**：只改受影响的期望值 + 加一条正向断言 |
| **裸载荷棘轮**（上限 71）| `pcs-backend/scripts/check_openapi_payload_coverage.py` | **复用**：批 1 只许降不许涨 |
| **`api:audit-types` 棘轮**（手写清单 8 个类型）| `pcs-frontend/scripts/audit-handwritten-types.mjs` | **扩展**：清单扩到 57 个 ⇒ 不许涨 |
| **契约三件套**（`export_openapi.py` → `gen-api-types.sh` → `check-api-drift.sh`）| 仓内已有 | **复用**：本批**一次**滚基线（合并 1.1/1.3/1.4 的契约变更）|
| **迁移级用例先例**（`tests/alembic/` · 静态断言 + PG 引擎级）| `tests/alembic/test_p8_011_streams_vocab.py` 等 | **复用**：D10-A 的新用例照此形状写 |
| **词表守卫族**（路径闸 / 语义闸 / 钉法闸）| `scripts/check_claude_md_gate_*.py` · `scripts/check_base_image_pin.py` | **复用**：新词表闸照同族写法（判据形态由规范标注承载）|
| **引擎侧气体路径**（`_compute_Cv_gas`）| `app/services/cv/cv_engine.py:206` | **复用**：D8-A 只是**接上 API**，不新造能力 |
| **前端 re-export 手法**（`LineageGraph` 已改）| `pcs-frontend/src/api/stream.ts:164` | **复用**：`111` 的两条照抄此形状 |

---

## 失败模式（**每个新路径一条 · 生产里真会怎么坏**）

| 新路径 | 生产失败场景 | 有测试？| 有错误处理？| 用户看得见？| 判定 |
|---|---|---|---|---|---|
| 迁移 `p10_017` 回填 | 回填漏了某键 ⇒ 老数据带着旧值，新 CHECK 拒写 ⇒ 列表接口报错 | ✅ PG 车道用例（计划）| ❌ | ✅ 500 | **临界** ⇒ 用例必须真跑 PG |
| 迁移回填 `record_type` | 漏改某张表的 `record_type` 列 ⇒ 血缘 Tab 查不到记录 | ⚠️ 列清单靠清点 | ❌ | ✅ 空列表 | **临界** ⇒ 先清点列再写迁移 |
| 守卫默认分支改码 | 某端点前端按 `code` 分流 ⇒ 走错分支 | ✅ 矩阵 + 前端零耦合（实测）| ❌ | ⚠️ | 中 ⇒ 批末浏览器回归 |
| 守卫参数断言 | 有人传 dict ⇒ 断言在**生产**抛错 ⇒ 500 | ✅ 单测 | ✅ 断言 | ⚠️ 500 | 中 ⇒ 断言改 `TypeError` 前置校验 ⇒ 只影响误用 |
| CIA 路由打开 | 打开后大批记录被标 STALE ⇒ 用户看到一堆待重签 | ⚠️ 先量规模（D11-A）| ❌ | ✅ 状态变化 | **临界** ⇒ 量规模 + 采样 |
| `055` 改名 | 前端未同批改 ⇒ 旧键 422 ⇒ 功能坏 | ✅ 契约漂移闸 | ✅ 422 `RECORD_MODULE_UNKNOWN` | ✅ 明确报错 | 中 ⇒ **同批上线**（硬约束）|
| 枚举 ↔ CHECK 守卫 | 守卫只查 `枚举 ⊆ CHECK` ⇒ 枚举外的旧值留在 CHECK ⇒ 不红 | ✅ 本批加**双向**断言 | ❌ | ⚠️ | 中 |
| 词表审计脚本 | 脚本只查它认得的列 ⇒ 清单外的漂移不红（`api:audit-types` 同族教训）| ✅ 脚本自带自检（改坏⇒打红）| ❌ | ⚠️ | 中 ⇒ 脚本必须有**自检断言**（改坏 ⇒ 脚本自己红）|
| 前端 re-export（`111`）| 字段有出入 ⇒ 前端编译红 ⇒ 才发现 | ✅ typecheck | ✅ 编译期 | ✅ 编译报错 | 低 |
| `274` 气体路径 | `Q_m3h` 由必填改可选 ⇒ 液体路径漏传 ⇒ 引擎算错 | ✅ 422 校验（引擎已有）| ✅ | ✅ 422 | 低 |

**临界缺口**：**3 条**（迁移回填 · `record_type` 列漏改 · CIA 打开范围）⇒ **必须在本批内有测试或量化兜底**才可开批 2。

---

## 并行化（**worktree**）

| 步骤 | 模块 | 依赖 |
|---|---|---|
| S1 词表拼写统一 + 迁移 `p10_017` | `pcs-backend/app/core` · `app/models` · `app/services` · `alembic/versions` · `tests/alembic` | — |
| S2 守卫码统一 + 参数断言 | `pcs-backend/app/api/v1` · `app/services` · `tests/api/v1` · `tests/guard_matrix_*` | — |
| S3 词表治理（`046`/`055`/`062` + 审计脚本 + `055` 改名）| `pcs-backend/app/services` · `scripts/` · `pcs-frontend/src` | S1（共用迁移文件）|
| S4 契约具名 + 气体（`110`/`111`/`274`）| `pcs-backend/app/schemas` · `pcs-backend/app/api/v1` · `pcs-frontend/src/types` | — |
| S5 前端 57 类型三档（`064`）| `pcs-frontend/src/types` · `pcs-frontend/scripts` | S4（共用 `api.d.ts`）|
| S6 闸门接入 + 台账 + 报告 | `scripts/` · `TODOS.md` · `.gstack/qa-reports/` | S1~S5 |

- **Lane A**：S1 → S3（**共用 `alembic/versions/` ⇒ 串行**）
- **Lane B**：S2（独立）
- **Lane C**：S4 → S5（**共用 `api.d.ts` ⇒ 串行**）
- **Lane D**：S6（最后，合闸）
- **执行顺序**：A + B + C 并行起 ⇒ 全部合并后跑 S6 + 车道。
- ⚠️ **冲突旗标**：A 与 C 都可能改 `app/api/v1`（S2 改 `_guard.py` 与端点 · C 改 cv 端点）⇒ **同目录 ⇒ 建议 S2 与 C 顺序执行或先合 S2**。
- ⚠️ **迁移文件只能有一个 lane 写** ⇒ `p10_017` 归 Lane A，S3 的 `record_type` 回填**追加进同一迁移**（不另开文件）。

---

## 尚未解决

1. **`055` 改名的上线耦合** —— 后端改键 + 前端改调用点**必须同批上线**（D13-C 选了「不兼容」）⇒ 若分两次部署 ⇒ 中间态旧键全 422 ⇒ **谁来保证同批**？（人定）
2. **`record_type` 存量列清单未清点** —— 哪些表/列存了旧键（`data_lineage` · `record_comment` · `lock` · `edit_conflict` · …）⇒ **本批清点**（迁移前必须出清单）。
   ⚠️ **且有两套取值并存**：`data_lineage.record_type` 存**类名**（`cls.__name__` · `app/services/lineage.py:109`），
   而 `record_comment`/`record_edits`/`lock`/`edit_conflict` 存**注册表键**（5 个 snake_case）⇒
   ⚠️ `app/api/v1/cool_tower.py:470,506` **直接写 snake_case** ⇒ **混合行已存在**
   ⇒ 回填必须**只改注册表键那套**，且 `cia_engine.py:452-454` 的静默跳过意味着
   **不回填 ⇒ 传播链断裂且不报错** ⇒ 必须补**正向断言**（改后确有 STALE 标记）。
3. **CIA 路由打开后的影响规模未知** —— 必须在两库量出来（D11-A）⇒ 量完才知道要不要**分批打开**。
4. **`192` #9 的批量端点族**（207 · `PROJECT_ACCESS_DENIED`）**未纳入统一** ⇒ 同层内逐字同形 ⇒ 要不要一并统一（属扩大面）。
5. **`046` 的 4 张子表 `status`（`ACTIVE`）语义未查清** —— 台账明写「猜错方向会把能用的东西改坏」⇒ 审计脚本只**列出**，不自动改 ⇒ 语义判定仍需逐表读码/问业务。
6. **`110`/`111`/`274` 的具名模型形状由执行者定**（仓内既有形状为准）⇒ 可能与 SPEC 冲突 ⇒ 以 OpenAPI 为准 + 登记 SPEC 修订。
7. **`259` 清退 `cerebrum` 会误删规则** ⇒ 放批 2 **最后一步** + **单独一次提交** ⇒ 仍可能被误删（⇒ 建议同时保留归档副本）。
8. **`026` / `040` 范围大** ⇒ 裁完可能**再拆 2–3 批** ⇒ 不承诺一批做完。
9. **`audit-types` 清单扩到 57 个后**，若发现某些类型**字段与生成 schema 不一致** ⇒ 需人工逐字段核（D7-A 第③档）⇒ 人工量未知。
10. **`274` 的 `TWO_PHASE` 归属未裁** —— `cv_engine.py:571-583`「GAS / VAPOR / TWO_PHASE 走**同一条气相分支**（TwoPhase 详细法留 P6+）」⇒ 放开 `GAS` 会**顺带放出 `TWO_PHASE` 的近似结果** ⇒ 两种处置：① `GAS` 放开 + `TWO_PHASE` **另案**（明确标注「近似值」）· ② `GAS` 放开 + `TWO_PHASE` **暂时 422**（需新增分支）⇒ **人裁**（本批默认按 ① 走 + 响应里标注）。
11. **`138` 的存量行无从推导** —— `TwoPhaseResult` 表**连 `workspace_id` 都没有**（`app/models/calc.py:631-665`）⇒ `project_id` **存量行推不出来** ⇒ 只能 **nullable + 后补** ⇒ 「血缘守卫可登记」在存量行上**不成立** ⇒ 需人裁：是否接受「存量行不追溯」，还是先跑一次**从上游物流反查**的补数脚本。
12. **守卫码统一后的码层分流** —— 统一为 `PROJECT_NOT_FOUND` 后，「**无权**」（项目级守卫）与「**记录不存在**」（`HTTP_404`）在**错误码层**可分流（消息逐字相同、码不同）⇒ 是否构成**跨项目枚举向量**？⇒ 人裁：是否把「记录不存在」也归一到同一码（**代价**：`HTTP_404` 的通用语义被污染 ⇒ 现有 35 处 `HTTP_404` 期望要一起改）。
13. **`record_type` 回填的目标列清单未清点** —— 见「尚未解决」2（两套取值并存 + `cool_tower.py` 写 snake_case ⇒ 混合行）⇒ **迁移前必须出清单**（含每个列的取值分布）。
14. **「最多 2 批」的容量承压** —— 批 1 **13 条** + 批 2 **22 条**（`259` 最后）+ 交人 **15 条** ⇒ 批 1 一条里含**词表改名列 + 迁移 + 守卫改码 200 处 + 契约滚动 + 前端类型**⇒ 单条改动面极大 ⇒ **若批 1 落地后再发现新缺口，是否仍守 2 批？**（建议：**允许批 1 拆成 1a/1b** ⇒ 1a 数据+迁移 · 1b 守卫+契约 ⇒ 但这违反「最多 2 批」裁决 ⇒ **需人裁**）

---

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 0 | — | 未跑（用户裁决走 `/office-hours` 分支 → 跳过）|
| Codex Review | `/codex review` | Independent 2nd opinion | 0 | — | `codex` 未安装 ⇒ 改用 **Claude 子代理**（局外声音）|
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | issues_open | **13 issues · 3 critical gaps**（架构 4 · 代码质量 3 · 测试 2 · 性能 1 · TODOS 更新 2 · 范围 1）|
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | 非 UI 计划（仅前端类型层）|
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | 非 DX 计划 |

- **CROSS-MODEL**：codex 不可用 ⇒ 局外声音由 **Claude 子代理**承担（同一模型族 ⇒ 独立性弱于异构模型 ⇒ 结论按「弱证据」采信）。
- **UNRESOLVED**：**14**（见「尚未解决」1~14；其中 **需人裁决**：1 `055` 上线耦合 · 10 `TWO_PHASE` 归属 · 11 `138` 存量行 · 12 守卫码码层分流 · 14 「最多 2 批」承压）
- **VERDICT**：**ENG issues_open** —— 13 条裁决已全部落进本计划，但 **3 条临界缺口**（迁移回填 · `record_type` 列漏改 · CIA 打开范围）必须在本批内被测试/量化兜住 ⇒ **才可开批 2**。
- **关键裁决记录**（编号 = 评审问答编号）：
  - **D2** 批 1 收窄到主线（`138`/`239` 出批）
  - **D3** **不合并**两列 ⇒ 改为统一 3 个重叠值的拼写（`105` 选台账选项②）
  - **D4** 改守卫前**先全量清点 200 处调用点**
  - **D5** 加枚举 ↔ CHECK 守卫 ⇒ 实测**扩展既有** `test_p8_011_streams_vocab.py`（含 `source` + 双向断言）
  - **D6** `046`/`055`/`062` ⇒ **一个审计脚本 + 棘轮**
  - **D7** `064` ⇒ **三档机械判据** + 纳入 `api:audit-types` 棘轮
  - **D8** `274` ⇒ 从「待裁决」重框为**缺陷修复**
  - **D9** 守卫矩阵期望值**同批更新** + 补正向断言
  - **D10** 迁移级验证进 **PG 车道** + 两库 `alembic check` + 直查库
  - **D11** CIA 路由**先量规模** + **改注册表键**（零数据迁移）
  - **D12** `not_found_message` 传 dict ⇒ **本批直接修** + 守卫入口断言
  - **D13** `055` ⇒ **直接改名不兼容** + 前端同批改

### 局外声音（Claude 子代理）· 6 条发现 → 4 条已折进计划

| # | 发现 | 处置 |
|---|---|---|
| 1 | 计划文件仍是裁决前版本 | ✅ 已全文重写 |
| 2 | 「`124` 处零改动 ⇒ 钉子用例自动绿」**错** —— `tests/api/v1/test_404_message_alignment.py:60-76` 断言的是 **异常类型**（`pytest.raises(HTTPException)`）⇒ `PcsError` **不是** `HTTPException` 子类 ⇒ 必红 | ✅ 折进 §1.2 ⇒ **同批改写**该用例（断言 `PcsError.code == "PROJECT_NOT_FOUND"` + `message == f"Project not found: {project_id}"`）|
| 3 | 「`062` 零数据迁移」**过宽** —— `data_lineage.record_type` 存**类名**，但其它 `record_type` 列存**注册表键**，且 `cool_tower.py:470,506` 写 snake_case ⇒ **混合行已存在** | ✅ 折进 §1.3 ⇒ 回填 + **正向断言**（否则 `cia_engine.py:452-454` 仍静默跳过）|
| 4 | 改名作用域需**钉死**（禁全局 grep 替换）⇒ `checklist.source_type` 的 `LAB_REPORT` 是**合法值**、不可动 | ✅ 折进 §1.1（作用域仅 3 处 + 2 处禁改清单）|
| 5 | `274` 的 `TWO_PHASE` 与 `GAS` **共用气相分支** | ✅ 折进 §1.4 ⇒ 记为「尚未解决 10」|
| 6 | `record_type` **两套词表**并存 | ✅ 折进 §1.3 的对照表 + 「尚未解决 2 / 13」|

⚠️ **自审修正记录**（本轮评审推翻了我自己先前的说法，**不静默改写**）：
① `105` **不是**「同一概念两份定义 ⇒ 合并」—— 台账自述两列**语义正交** ⇒ 改口为「统一 3 个重叠值的拼写」（D3-A）；
② 「`124` 处零改动 ⇒ 钉子用例自动绿」**作废**（见上 #2）；
③ 「`062` 零数据迁移」**作废**（见上 #3）。

### 规模（本次评审清点）

| 批 | 条数 | 说明 |
|---|---|---|
| 批 1 | **13** | `105` `106` `107` `192`#9 `110` `111` `274` `055` `062` `046` `064` `284` `283` |
| 批 2 | **23** | 表内 21 行（`100`+`282` 合并计 2 条）+ `259` 最后 |
| 交人 | **15** | `220` `219` `147` `150` `206` `224` `225` `226` `287` `148` `026` `040` `238` `240` `286` |

⚠️ 三项合计 51 ⇒ 与「剩余 51 条」台账口径一致（**本表是清点结果，不是台账生成物** ⇒ 若台账变动须重清）。
- **本轮自我纠错**：初版计划把 `105` 描述成「同一概念两份定义 ⇒ 合并」，**与台账自述（两列语义正交）矛盾** ⇒ 读码后由 **D3-A** 推翻 ⇒ 计划已按「正交 + 统一拼写」重写。
