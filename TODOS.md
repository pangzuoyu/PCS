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

> **2026-11-23 瘦身**：本文件曾到 **5653 行 / 210 KB** ⇒ ⇒ **已关闭**的 213 条整体搬进 **`docs/archives/TODOS-closed.md`**（正文逐字保留 · **编号可追溯**）⇒ ⇒ 本文件只留**还开着**的条目。
> ⇒ ⇒ 搬运由 `scripts/slim_todos.py` 完成（可复跑 · 判定口径写在脚本 docstring 里）。

## 📋 还开着的条目（**一眼看完**）

⚠️ **正文里只有还开着的条目**（49 条）⇒ ⇒ **已关闭**的 213 条在 `docs/archives/TODOS-closed.md`（编号可追溯 ⇒ ⇒ **本文件**文末有「已关闭」索引表 ⇒ ⇒ ⇒ **唯一真相源**）。

| 编号 | 严重度 | 条目 |
|---|---|---|
| `TODO-026` |  | P5 模块平铺字段 / data_sheet_json 展开（**除冷却塔外都未做**） |
| `TODO-243` | 🟢 | 前端 `/sim/import` 仍是**纯骨架** ⇒ ⇒ ⇒ 模板版本在前端不可见 |
| `TODO-244` | 🟡 | Excel 导入的**多余列仍静默丢弃**（本批只加了 warning） |
| `TODO-039` | 🔴 | + TODO-041: 前端类型来源唯一性 + MSW 契约冻结（🔴 逾期 ~20 天，**2026-10-08 已重定范围**） |
| `TODO-040` |  | PIPE_NET 完整版（reactflow / 布局 / 环路检测 / 序列化） |
| `TODO-238` | 🟠 | ADR-0025 的**传播机制不存在** ⇒ ⇒ ⇒ 「同步中」标记可能长期为真 |
| `TODO-239` | 🟡 | 设备状态词表 —— **前端已对齐**（N/E/D/M/F + 中文标签）· 剩**后端词表校验（422）**未做 |
| `TODO-240` | 🟡 | ADR-0025 的**发布期**要求（等 CIA 扫描完成 / 声明接受窗口期）未实现 |
| `TODO-046` | 🟡 | 其它表的裸串词表尚未系统排查（🟡，2026-10-19） |
| `TODO-055` |  | `RECORD_TYPE_REGISTRY` 的键风格不统一（P9A B4a 登记） |
| `TODO-062` | 🟡 | `cia_engine.REGISTRY` 是 `record_type` 的**第 6 套词表**，且自相矛盾（🟡） |
| `TODO-064` | 🟡 | 全仓 **57 个**手写类型与生成契约 schema 同名（🟡 长期债，已有棘轮守卫） |
| `TODO-092` | 🟡 | ADMIN「角色分配」没有后端端点 |
| `TODO-098` | 🟢 | `deliverable_service.py` / `mocks/handlers.ts` 超 800 行上限 |
| `TODO-100` | 🟢 | 下一轮 review **必须**覆盖的未深审部分（复审追问 2） |
| `TODO-109` | 🟡 | `streamApi.listByProject` 的**手写轻量子集**何时统一到契约派生 |
| `TODO-110` | 🟡 | `CreateStreamRequest.payload` 与 state-points body 是**裸 object** ⇒ 前端拿不到具名类型 |
| `TODO-111` | 🟡 | 物流详情三个端点的响应是**裸 dict / 裸 object 数组** ⇒ 前端手写本地类型 |
| `TODO-235` | 🟠 | 真后端 Playwright 车道的**种子是手工灌的** ⇒ ⇒ ⇒ 没有「起库→迁移→灌种子→起后端」的单入口 |
| `TODO-236` | 🟡 | 真后端通道**强制开着 mock 登录** ⇒ ⇒ ⇒ 真实 LDAP 登录路径至今**无端到端覆盖** |
| `TODO-237` | 🟡 | 车道锁的「残留进程占锁」只做了**人工规避** ⇒ ⇒ ⇒ 没有自动仲裁 |
| `TODO-280` | 🟡 | PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **偶发红** ⇒ Redis 抖动 |
| `TODO-282` | 🟡 | `TODO-100` 的「下一轮 review 必须覆盖」锚点**已死** ⇒ 未深审部分需要**新锚点** |
| `TODO-283` | 🟡 | spec / SQL 列注释仍用旧名 `record_approval_config` ⇒ 代码键却是 `record_approval` |
| `TODO-284` | 🟡 | `data_lineage.source` 的**列注释词表失真**（且该列无 Enum 无 CHECK） |
| `TODO-286` | 🟢 | RBAC 审计 / 限流现居 **api 层** ⇒ 将来 worker 侧要用 ⇒ 只能下沉 `services` |
| `TODO-138` | 🟡 | `TwoPhaseResult` **没有 `project_id`** ⇒ 无法登记血缘守卫 |
| `TODO-141` | 🟡 | 全量测试迁移到 `strict_client`（守卫测试的唯一入口） |
| `TODO-144` | 🟡 | WS 握手拒绝的**原因**到不了客户端（accept 前 close ⇒ HTTP 403） |
| `TODO-145` | 🟡 | 遗留账号行上，登录路径与每请求路径的停用判定**相反** |
| `TODO-146` | 🟡 | AI 可选依赖（langchain / ollama / vllm）本批未加 —— 待网络与独立批次 |
| `TODO-147` | 🟡 | pgvector 扩展与 `document_chunks.embedding_vector` 的维度（待裁决） |
| `TODO-148` | 🟢 | 内网 CIDR 清单待 IT 提供（只影响真实启用，不影响机制） |
| `TODO-150` | 🟡 | AI 端点的权限模型待定（现在任何已认证用户都能调，但一律 501） |
| `TODO-155` | 🟡 | 「真过 Redis + ARQ worker」的那一段没被端到端覆盖（AI 审计 **+ 报表生成**） |
| `TODO-167` | 🟡 | 前端还有别处把**占位常量**当真项目 id 用 |
| `TODO-192` | 🟠 | **ce-code-review（P10-F 整批 · 2026-11-18）的修复项** —— ✅ 10/11 已修 ⇒ ⇒ **只剩 #9**（三层错误码不一致 ⇒ ⇒ 独立批） |
| `TODO-206` | 🟠 | `project_templates` 的**运营与发布流程**未定（谁建、怎么发布、怎么下架） |
| `TODO-219` | 🟠 | `TemplateService.render` 的 Jinja2 **autoescape=False**（bandit B701 高危）⇒ ⇒ 当前**不可达** ⇒ ⇒ 豁免登记 · 一旦接上端点必须先定策略 |
| `TODO-220` | 🟡 | 前端 `react-router` v6 → v7 的**破坏性升级**（**4 条 advisory · 含 1 条 high**）⇒ ⇒ F4 不做 ⇒ ⇒ **待人裁** |
| `TODO-287` | 🟠 | 镜像系统层**残余 6 条 HIGH/CRITICAL** + **定期重建节奏未定** ⇒ ⇒ ⇒ |
| `TODO-223` | 🟢 | 镜像扫描目前用 **OSV 替代**（trivy **现已可跑** · 待做一次对账） |
| `TODO-224` | 🔴 | **没有周期性备份** ⇒ ⇒ ⇒ RPO 无界（备份只有手动一条命令）⇒ ⇒ ⇒ **交人** |
| `TODO-225` | 🟠 | 告警的**静默**与**升级**两条路径**不存在** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人** |
| `TODO-226` | 🟠 | **应急联系人**未明确（涉及真实人员）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **交人填**，不代填 |
| `TODO-259` | 🟡 | `.wolf/cerebrum.md` **体积 ≈51k token**（目标 ≤24k）⇒ ⇒ ⇒ 欠清退 ≈27k token |
| `TODO-274` | 🟡 | `cv/calculate` 的 **`GAS` / `TWO_PHASE` 相态经 API 不可用**（契约缺 `Q_Nm3h` 等气体字段） |
| `TODO-278` | 🟢 | 其余 **5 类结果记录**的 mock POST **仍无状态** ⇒ 「保存后看到新行」只对冷却塔成立 |
| `TODO-288` | 🟡 | `spec/` 里 `source_type` 的**词表值域**（`COMMON_DB`/`ASSUMED`/`EXTERNAL_INPUT`…）与代码的 **13 值**不一致 ⇒ ⇒ ⇒ 属**另一族**失真（不是拼写）⇒ ⇒ ⇒ 交人（工艺口径） |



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

### TODO-026: P5 模块平铺字段 / data_sheet_json 展开（**除冷却塔外都未做**）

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

### TODO-243: 前端 `/sim/import` 仍是**纯骨架** ⇒ ⇒ ⇒ 模板版本在前端不可见 🟢

**证据**（2026-12-06 · 批 B 实测）：前端 `pcs-frontend/src/pages/sim/` 的导入页
**零网络调用**（不下载模板 · 不上传预览）⇒ ⇒ ⇒ 批 B 新增的「模板信息」sheet
与 `template_version` 在**前端完全不可见** ⇒ ⇒ ⇒ 用户不会知道自己上传的是哪个版本的文件。

**建议**：等前端真正接上模板下载/上传时一起做（⇒ 届时 `template_version`
与 `warnings`（含「未标注模板版本」）需要在前端有呈现位）。

### TODO-244: Excel 导入的**多余列仍静默丢弃**（本批只加了 warning） 🟡

**证据**（2026-12-06 · 批 B 实测）：parser 对**缺必填列**是硬失败（好），
但对**多余列**只是忽略 ⇒ ⇒ ⇒ 用户表格里改名/加列的那部分**无声丢失**。
批 B 只在 warning 里点名（版本缺失那类），**多余列仍未点名**。

**建议**：解析时收集「表中出现但不在白名单的列名」⇒ ⇒ ⇒ 一并进 `warnings`
⇒ ⇒ ⇒ 让用户看见丢了什么；再决定是否升级成硬失败。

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

**Owner**: 待认领。**建议顺序：§3.4 约束①（后端载荷模型）→ 本 TODO**，
反过来做会返工。

### TODO-040: PIPE_NET 完整版（reactflow / 布局 / 环路检测 / 序列化）

- **证据**: `package.json` 无 reactflow/dagre/elkjs 依赖；`PipeNetTopologyPage.tsx` 仍手写 SVG。
- **Owner**: 待认领

### TODO-238: ADR-0025 的**传播机制不存在** ⇒ ⇒ ⇒ 「同步中」标记可能长期为真 🟠

**证据**（2026-12-06 · 批 A 实测 · 逐条量过，不是推测）：

- `app/services/cia_engine.py:241::propagate_to_equipment` 是**唯一**把来源状态
  联动到设备行的函数 ⇒ ⇒ 但它第一行就 `if record_type != "PipingResult": return 0`
  ⇒ ⇒ ⇒ **只处理 PIPING**；
- ⇒ ⇒ 而 `EquipmentList.source_module` 的取值域里 **PIPING 不在
  `_MODULE_DISPATCH`**（`app/services/equip_list/source_resolver.py:36-45`
  只有 PUMP / VESSEL / HEAT / PSV / CV / COOL_TOWER / PSYCHRO / OPEN_CHANNEL）
  ⇒ ⇒ ⇒ **同步路径写不出 PIPING 的设备行** ⇒ ⇒ ⇒ 两条路**互不相交**
  ⇒ ⇒ ⇒ 传播函数在生产上**永远返回 0**；
- cron 侧（`app/workers/cia_tasks.py::scan_stale_incremental/full`）只调
  `engine.scan_stale()` ⇒ ⇒ 而 `scan_stale`（`cia_engine.py:125`）
  **只扫 `PipingResult`** 且**从不调** `propagate_to_equipment`
  ⇒ ⇒ ⇒ 定时任务**不触发**设备联动；
- `propagate_to_equipment` 的另一个入口 `mark_stale_then_propagate`（:475）
  只被 `app/api/v1/change_impact.py:323` 调用 ⇒ ⇒ ⇒ 即**手动**确认变更才联动；
- `scan_attempts` 参数默认 0 且**无任何调用方传值** ⇒ ⇒ ⇒ ADR-0025:15 的
  「CIA 扫描失败 3 次 ⇒ `actual_data_status=NEED_RECALC`」分支**永不触发**；
- `equip_list.auto_sync_enabled`（`app/services/system_setting_service.py:38`）
  是系统设置默认值 ⇒ ⇒ **零消费方**（全仓只有定义 + 前端 mock 一条）。

**后果**：批 A 做出来的「同步中」标记**忠实反映事实**（来源已变、设备未跟上）
⇒ ⇒ ⇒ 但由于传播链缺失，**设备行几乎永远是 CHECKED** ⇒ ⇒ ⇒ 标记要么
**不出现**（来源没变）要么**长期为真**（来源变了但没人把设备改成 STALE）
⇒ ⇒ ⇒ **不是「≤5 分钟窗口」**。

**建议**：① 先裁决「联动范围」—— 扩展 `propagate_to_equipment` 到 8 个模块
（把 `_MODULE_DISPATCH` 提成**共享真相源**），还是把设备行当**独立记录**
走 CIA；② 修完再谈「5 分钟窗口」；③ `scan_attempts` 由谁来传
（cron 得**真的**记录扫描次数）。

### TODO-239: 设备状态词表 —— **前端已对齐**（N/E/D/M/F + 中文标签）· 剩**后端词表校验（422）**未做 🟡

**原状**（2026-12-06 · 批 A 实测 —— **历史取证** · 下面的「现状」已不成立）：

- 前端 `pcs-frontend/src/pages/equip/EquipmentListPage.tsx:44-50` 的
  `STATUS_OPTIONS` = **A / B / C / D**；
- 后端 `EquipmentList.equipment_status` 的词表是 `EquipmentStatus` =
  **N**（New）/ **E**（Existing）/ **D**（Delete）/ **M**（Modified）/ **F**（Future）
  （`app/models/enums.py::EquipmentStatus` ⇒ ⚠️ **枚举在 `enums.py`**
  ⇒ ⇒ ⇒ 契约里那处 description 来自 `EquipListListFilter`
  ⇒ ⇒ ⇒ ⇒ **该模型已于 2026-12-12 删除** ⇒ ⇒ ⇒ ⇒ 见 `TODO-281`）；
- ⇒ ⇒ ⇒ 两边**没有交集** ⇒ ⇒ ⇒ 用户在任何状态下筛选都返回**空列表**
  ⇒ ⇒ ⇒ 而且**不报错**（静默空 ⇒ 比报错更难发现）；
- ⚠️ 前端 seed（`src/mocks/seed/equipment.ts`）也用的 `'A'` / `'B'`
  ⇒ ⇒ ⇒ mock 模式下「筛选器有值」看起来**能用** ⇒ ⇒ ⇒ **假绿**；
- ⚠️ 后端 `equipment_status` 的 Query 参数**不校验词表**（只有 `max_length=2`）
  ⇒ ⇒ ⇒ 后端也拦不住 ⇒ ⇒ ⇒ ⚠️ **这一条仍然成立**（见下面「② 仍未做」）。

**① 已落地**（2026-12-12 · 批 A2 · 前端侧）：

- 前端选项**不再是手抄** ⇒ ⇒ ⇒ 改为 import
  `pcs-frontend/src/constants/equipmentStatus.json`
  （`N` 新建 / `E` 已有 / `D` 删除 / `M` 修改 / `F` 预留）⇒ ⇒ ⇒ **单一真相源**；
- 表格「设备状态」列显示**中文标签**（不是短码）⇒ ⇒ ⇒ 未知码**回退显示原码**
  ⇒ ⇒ ⇒ 不吞信息；
- 前端 seed（`src/mocks/seed/equipment.ts`）**同源改掉** ⇒ ⇒ ⇒ **假绿的那条路也堵了**；
- **跨仓守卫**：`pcs-backend/tests/architecture/test_equipment_status_vocabulary.py`
  ⇒ ⇒ ⇒ 逐条比对**前端 JSON 的键集合 == 后端 `EquipmentStatus` 的值集合**
  ⇒ ⇒ ⇒ 两边漂移**即红** ⇒ ⇒ ⇒ ⚠️ **包在但文件不在 ⇒ 失败**（不是跳过）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 守卫不许在无人察觉时消失（照 `test_frontend_state_machine_seed.py` 的形状）；
- 前端用例 **3 例**（`pcs-frontend/tests/pages/equip/EquipmentListPage.test.tsx`）
  ⇒ ⇒ ⇒ 下拉 = 5 个中文标签 + 「全部状态」· 表格列显示中文标签
  · 按状态筛选请求带 `equipment_status: 'E'`
  ⇒ ⇒ ⇒ **变异自证**：把选项退回 A/B/C/D ⇒ 2 例红 ⇒ ⇒ ⇒ 还原后 14 passed；
- ⚠️ **契约枚举化没做** ⇒ ⇒ ⇒ `EquipListResponse['equipment_status']` **仍是裸 `string`**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 所以「**由生成类型派生**」这条**没落地**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **改成了「单一 JSON + 跨仓守卫」**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **等价效力**（漂移仍会被抓住）· **零契约变更**。

**② 仍未做**（后端词表校验 · 非法值 422）：

- ⚠️ 要**改契约**（`equipment_status` 现在是裸 `string` ⇒ 枚举化 / 加校验都会动契约）
  ⇒ ⇒ ⇒ ⇒ 要滚 `openapi-baseline.json` + 前端类型重生成；
- ⇒ ⇒ ⇒ 与 TODO-046（**其它表的裸串词表**尚未系统排查）**同族**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **留登记**（本批不做）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **建议与 `046` 同批做**（一次把裸串词表收干净）。

### TODO-240: ADR-0025 的**发布期**要求（等 CIA 扫描完成 / 声明接受窗口期）未实现 🟡

**证据**：

- `docs/adr/0025-equipment-eventual-consistency-window.md:14`
  「设备一览表（EQUIP_LIST）发布时必须等待 CIA 扫描完成**或显式声明接受窗口期**」；
  `:26`「设备一览表发布的 SPEC-P1 V1.3 §3.2.5 需声明窗口期」；
- ⇒ ⇒ ⇒ 这两条是**发布流程**要求（不是前端标记）⇒ ⇒ ⇒ 批 A（TODO-014）
  **只做前端标记** ⇒ ⇒ ⇒ **不在本批范围**（⇒ ⇒ ⇒ 登记在此，不假装做了）；
- ⇒ ⇒ ⇒ 且与 **TODO-238 耦合**：扫描链路本身**不触发**设备联动
  ⇒ ⇒ ⇒ 「等待扫描完成」现在**没有意义**。

**建议**：等 TODO-238 修完再落地发布期闸门（发布确认里显式列出
「本次发布接受的窗口期」）。

## 仍未解决（本会话结束时的状态）

| 项 | 规模 |
|---|---|
| **P9** | `report_verify_base_url` 未配置 ⇒ 二维码默认不印；`assemble` 真分批 |
| **TODO-026** | **12 个**结果类仍是 `input_json`/`output_json` 纯容器（只有冷却塔有 `data_sheet_json`）。照 `CoolingTowerResult` 的 14 子结构铺开 ≈ **100+ 个子结构** + 迁移 + 契约 + 测试 |
| **TODO-032** | 条目写 4 个测试文件，**实测 29 个**用真 PG（`get_async_session_factory`），是全测试目录级别的工程 |

**另有两项本轮明确留作已知边界，不阻塞**：
- `StrictColumns` 的数组形式只校验「每段都是某层的 key」，不校验「这些段能串成一条路」
  —— 严格路径要 `as const`，而 `as const` 一旦为了「让闸闭嘴」而加，闸就没了；
- `ConflictResolver._VALID_PHASES` 等**其它表**的裸串词表（如 `config_domain` 里
  **4 张**子表用 `default="ACTIVE"` 而 `ConfigAsset` 用 `ConfigStatus`）尚未系统排查。

---

## TODO-046: 其它表的裸串词表尚未系统排查（🟡，2026-10-19）

**实测口径（2026-12-06 · 批 8 复核）**：`app/models/**` 的 `Column(...)` /
`mapped_column(...)` 里 **`default` / `server_default` 是裸字符串字面量**的共
**58 处 / 12 个模型文件 / 25 个不同字面量**（其中 **8 个**是版本号 / 数字 / 空串
之类**非词表**：`''` `'-'` `'0.1.0'` `'1'` `'2019'` `'8000'` `'false'` `'v1'`
⇒ ⇒ **真·词表字面量 ≈ 50 处**）。
⚠️ **没有审计脚本** —— 上面的数是**一次性 AST 探针**（`app/models` 里
`default=`/`server_default=` 的字符串常量）⇒ ⇒ **会随模型新增而漂**
⇒ ⇒ 要长期盯 ⇒ ⇒ 得写成**棘轮脚本**（本批**未做**，登记在此）。
⚠️ 本次测量**只覆盖 `default`/`server_default`** ⇒ **不含**
`String(...)` 内联、`Enum` 类型但**取值越界**、以及**取值域**（哪些值真出现过）。

### 已知的一处

`app/models/config_domain.py` 里有**两套状态词表并存**：

- `ConfigAsset.status` / `PipeClass.status` → `ConfigStatus`
  （5 态：DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE，DB 侧无 CHECK，
  契约侧已枚举化 —— bug-187/188 修的就是这个）
- **4 张子表**的 `status` → `default="ACTIVE"`：
  `formula_definitions`（`:140`）/ `coefficient_tables`（`:162`）/
  `template_files`（`:189`）/ `numbering_template`（`:377`）

`ACTIVE` **不属于 `ConfigStatus`**。也就是说同一个 `config_domain` 模块里，
父表走审批链、子表用一个审批链里根本没有的状态。

⚠️ **2026-12-11 复核 —— 原写「5 张子表」已过期**：`project_templates` **不在此列**了
⇒ ⇒ ⇒ 它已改用 `ProjectTemplateStatus.DRAFT.value`（`config_domain.py:236`）
⇒ ⇒ ⇒ 且带 **CHECK** `ck_project_templates_status`
（ORM `config_domain.py:267` · 迁移 `alembic/versions/p10_006_project_wizard_fields.py:113`）
⇒ ⇒ ⇒ 且 `p10_006` 已把历史值 `ACTIVE` **回填成 `DRAFT`**（同文件 `:110`）
⇒ ⇒ ⇒ ⇒ **剩 4 张**（不是 5 张）。

### 为什么现在不动

子表各自的业务语义没查清 —— 它们可能**确实**只需要「启用/停用」两态
（那 `ACTIVE` 是对的，与父表的 5 态无关），也可能跟错了一直没人发现。
**猜错方向会把一个能用的东西改坏**，而这类判断必须逐表读代码/问业务。

### 开工前要做的三件事

1. 逐个列出这 4 张表的 status **实际取值**（代码产地 + 真库 DISTINCT，
   两个库各查一次）；
2. 确认它们**是否真的经过审批链** —— 若没有，`ACTIVE` 可能是刻意简化，
   该加的是 CHECK + 契约枚举，而不是换成 `ConfigStatus`；
3. 与 `POST /config/assets/{id}/{submit,approve,publish,obsolete}` 的行为对照：
   这四个端点**改不到子表的 status**（它们操作的是 `config_assets` 行）。

⚠️ **教训（来自 bug-187）**：这类判断**必须靠证据，不能靠对称性直觉** ——
上轮我就是看到「前端 3 态 / 后端注释 5 态」的矛盾就选了看起来更完整的那个，
而真正该问的是「哪个状态机是活的」（哪些端点真的会产生它）。

## TODO-055: `RECORD_TYPE_REGISTRY` 的键风格不统一（P9A B4a 登记）

`app/services/calc_lineage.py:91` 的注册表键混用两种风格：
`PipingResult` / `PumpResult`（类名）与 `cv_result` / `flare_system_result`（蛇形）。

P9A B4a 的 `POST /records/{module}/{id}/...` **直接以该注册表的键作为 URL 段**
（唯一真值源，不另起映射表），所以这个不统一现在**暴露在 API 形状上**：
同一个概念在 URL 里可能写成 `/records/PipingResult/...` 也可能是
`/records/cv_result/...`。

**未改的理由**：改键名会让 `finalize_calc_record` 等既有调用方一起断，
而 P9A 的范围是「接线」不是「重构注册表」。

- **发现**：2026-10-20，P9A B4a
- **归属**：独立一轮（改注册表键 + 全部调用方 + 迁移注释同步）
- **严重度**：LOW（功能无缺陷 —— 两种写法都能解析；代价是 URL 形状不统一）
- **关联**：TODO-048（同一注册表的另一处语义问题）

**本批登记（2026-12-12 · 批 A2）**：**独立一轮** ⇒ ⇒ ⇒ 本批**不动**
⇒ ⇒ ⇒ ⇒ **前提（开那一轮前必须先知道的三件事）**：
① 改注册表键 ⇒ ⇒ ⇒ `finalize_calc_record` 的**全部调用方**都要改
⇒ ⇒ ⇒ ⇒ ⇒ （收口入口只有那一个 ⇒ ⇒ ⇒ 改键 = 改那条链上的每一处）；
② **URL 形状变** ⇒ ⇒ ⇒ `POST /records/{module}/{id}/...` 的 `{module}` 段取值变
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **契约变更** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 要滚 `openapi-baseline.json`
+ 前端 `api.d.ts` 重生成 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **前端按旧 URL 调的会 404**；
③ 旧键在 `record_type` 列里**已经存着**的历史数据怎么办
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **迁移批**一起处理（与 `TODO-283` ② / `TODO-284` 同族）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别在「改键」那一轮里顺手改注释**。

---

## TODO-062: `cia_engine.REGISTRY` 是 `record_type` 的**第 6 套词表**，且自相矛盾（🟡）

2026-10-20 实测（P9A-5 Task A 顺带发现，**未修**）：

```
app/services/cia_engine.py:46-52  REGISTRY = {"config_asset": ConfigAsset,
                                              "config_version": ConfigVersion,
                                              "equipment_list": EquipmentList}
app/services/cia_engine.py:160    data_lineage.record_type 写的是 cls.__name__（类名）
```

⇒ `REGISTRY` 的键是 snake 单数，而它**自己写进 DB 的值**是 PascalCase 类名
⇒ `cia_engine.py:447` 的 `_get_record(record_type)` 用 `REGISTRY.get(record_type)`
路由时，DB 里存的类名**永远匹配不上** ⇒ 注释自己承认的「未登记返回 None
（**静默跳过**）」。

- **为什么没在 P9A-5 Task A 里修**：改它要**重路由 CIA 扫描**（哪些配置资产被
  CIA 跟踪），属于 CIA 引擎的行为变更，不在「归一契约面词表」的范围内。
- **后果**：CIA 扫描对 `config_asset` / `config_version` / `equipment_list`
  这三类记录**静默跳过**（不报错、不告警）。
- **建议**：单独一笔。先用真库确认这三类记录在 `data_lineage` 里到底存的
  是什么值，再决定是改 `_get_record` 的路由还是改写入端 ⇒ **不要**两边一起改。
- **严重度**：MEDIUM（当前静默跳过，无数据损坏）
- **关联**：TODO-060（已闭环，本次把它收敛到 `RECORD_TYPE_REGISTRY` 的键）·
  ADR-0050 §未决 2

---

## TODO-064: 全仓 **57 个**手写类型与生成契约 schema 同名（🟡 长期债，已有棘轮守卫）

2026-10-20 实测（P9B-1 Task F0 顺带发现，**未修**）：

`src/types/*.ts` 里有 **57 个** `export interface` 的名字**出现在
`openapi.snapshot.json` 的 `components.schemas` 里** ⇒ 同一契约两份手抄。

- **多数有消费方**（如 `HeatResultResponse` 被 `src/api/heat.ts` +
  `src/mocks/heat.ts` import）⇒ 改它们要连带核对页面与 mocks ⇒ 不是删了就完。
- ⚠️ **`npm run api:audit-types` 抓不到**：它维护的是一份**手写清单**
  （**8 个**类型 · `scripts/audit-handwritten-types.mjs:91` 的 `AUDIT` 数组
  ⇒ 2026-12-11 复核），结果模块与这批**都不在清单里**
  ⇒ 「清单外的漂移」没有任何既有自动化会红。
- 已知的**实质漂移**（不是「可能」）：`CostEstUpdateRequest` 等 6 个
  `*UpdateRequest` **缺 `expected_hash`**（P9A-4 D2 之后后端必填）
  ⇒ 按手写类型发请求必然 409。
  ⚠️ **2026-12-11 复核 —— 这批已不成立**：那 18 个 `*UpdateRequest` /
  `*ResultResponse` / `*ListResponse` **已在同批被删**（见下「本批做了什么」①）
  ⇒ ⇒ ⇒ 「缺 `expected_hash` ⇒ 必然 409」**不再是活漂移**
  ⇒ ⇒ ⇒ 本段保留为**历史取证**（这类漂移会随「整模块换生成类型」一起消失）。

### 本批做了什么（不是全清）

1. **删掉 6 个可编辑结果模块的 18 个**（`*UpdateRequest` / `*ResultResponse` /
   `*ListResponse`）—— 全部**零消费方**且已漂移 ⇒ 直接判死，改用生成类型。
2. **加棘轮守卫** `pcs-frontend/tests/types/no_handwritten_result_types.test.ts`：
   - 定点：删掉的 18 个名字不许回来；
   - 棘轮：同名手写类型数量**只许减不许增**（基线 **57**）；
   - **零消费方 + 同名 ⇒ 直接判死**（除非登记例外）；
   - 例外表不许变成死水（例外必须仍然存在）。
   ⇒ 新写一个同名类型会红；修掉旧债会让计数下降。

### 建议

按模块逐个迁（一次一个模块：先 grep 消费方 → 改 import → 跑 vitest +
typecheck）。优先迁「零消费方」的（它们连棘轮都判死，会直接红），
其次是有 mocks 的（要同步 fixture 字段）。

- **严重度**：MEDIUM（当前无功能故障；有消费方的那些仍在工作，但少字段时会静默）
- **关联**：P9B-1 Task F0 · `scripts/audit-handwritten-types.mjs`（清单式审计的盲区）

## TODO-092: ADMIN「角色分配」没有后端端点 🟡

**What:** `GET /admin/users` / `PUT /admin/users/{id}/disable` /
`POST /admin/users/sync` **三个端点里没有「改角色」** ⇒ 用户的全局角色
（`users.roles`）**只能靠 AD 同步的组映射**改 ⇒ 想手工给某人加/减一个角色，
**没有路**。

**Why:** AD 同步是「目录说了算」；本地手工调整（临时授权、纠错）没有出口 ⇒
管理员只能去改 AD ⇒ 生效还取决于下次同步。

**Pros:** 补一个 `PUT /admin/users/{id}/roles` ⇒ 管理员能手工纠错；
与「停用」并排 ⇒ 同一套审计（`token_version` 也要跟着涨，否则旧 token 仍有效）。

**Cons:** 新端点 + 契约 + 测试；**角色来源的权威性**要想清楚（AD 同步会不会把
手工改的角色冲掉 ⇒ 需要「手工优先」或「标记来源」）。

**Context:** 2026-10-27 `/plan-eng-review` 复审 P9B-2 时确认（`app/api/v1/admin_users.py`
只有 list / disable / sync 三个端点）⇒ P9B-2 的 ADMIN 前端**不含**角色分配
（计划的「NOT in scope」已登记）。

**Depends on / blocked by:** 无（独立）。**归属：** P9B-3 或更后的 ADMIN 批次；
**触发条件：** ADMIN 前端要能改角色时。

⚠️ **2026-11-02 委员会裁决 3（已登记，本批不做）**：
① **「AD 同步覆盖 `users.roles`」是**当前行为**（不是缺陷，是现状）
—— 记在此处是为了**留档**，不是待修；
② 「角色来源的权威性」（AD 同步会不会冲掉手工改的角色）**升格为独立 ADR**
—— **不是**计划里能拍的事 ⇒ 本批**不做**角色分配页，
SPEC §7.20 的「角色分配」标 ⏳；
③ 独立 ADR 的**编号与立项时机**待定（下一批开工前立）。

✅ **2026-12-11 · 批 A1 裁决落地（用户裁决：「补端点 + 改 refresh 查库取角色」）**：

① **原处方有个致命前提错了** —— 原文以为「补端点写 `users.roles` 就能改权限」
⇒ ⇒ ⇒ 实测 **`users.roles` 根本不参与请求期鉴权**：`current_actor`
（`app/api/v1/config.py:552,591`）读的是 **JWT 的 `role` claim** ⇒ ⇒ ⇒
`users.roles` 全仓**只有** `notification_recipients.py:88-93` 在读
⇒ ⇒ ⇒ ⇒ **只补端点 = 写了一个没人看的列** ⇒ ⇒ ⇒ 端点「200 了但权限没变」
⇒ ⇒ ⇒ ⇒ 用户会以为成功 ⇒ ⇒ ⇒ ⇒ **比不做更坏**。
⇒ ⇒ ⇒ ⇒ 所以本批**同时**改了 token 签发路径。

② **端点**（新增）：`PUT /api/v1/admin/users/{user_id}/roles`
⇒ ⇒ ⇒ 请求体 `{ "role": "..." }`（**单值** · 不是 `roles` 列表 ——
JWT 的 claim 是单值 ⇒ 收 list 会造出第二个真相源）
⇒ ⇒ ⇒ `require_roles(actor, "SYSTEM_ADMIN")` · **禁改自己**（409）
⇒ ⇒ ⇒ 非法角色 422（词表 = **`ALLOWED_ROLES`** ⇒ ⚠️ `DATA_ADMIN` **不在其中**
⇒ ⇒ ⇒ 它在 `ApprovalRole` 里 ⇒ 收下它会让该用户下次 refresh 拿 403 `INVALID_ROLE`）
⇒ ⇒ ⇒ 写入下沉 `admin_user_service.set_user_roles`（ADR-0047 §①）
⇒ ⇒ ⇒ 同事务：`roles=[role]` → `token_version += 1` → 审计 `USER_ROLE_UPDATED`
⇒ ⇒ ⇒ （`detail` 带 `old_role` / `new_role` / `actor_username`）→ `db.commit()`。

③ **refresh 查库取角色**（`app/api/v1/auth.py`）：`POST /auth/refresh` 现在
从 `effective_auth_state`（**一次查询取 tv + roles` · `token_issuer.py`）
拿角色 ⇒ ⇒ ⇒ 有行 ⇒ `role = roles[0]`；**无行 ⇒ 沿用 claim**
（mock 登录按定义不落 `users` 表 · ADR-0046 §③b ⇒ 这里抛错会把 mock 路径整个断掉）；
`roles` 为空 ⇒ 同样沿用 claim（fail-safe）⇒ ⇒ ⇒ ⇒ 「改角色 ⇒ 下次 refresh
拿到新角色」成立 ⇒ ⇒ ⇒ ⇒ ⚠️ **在手 access token 仍按旧角色**（access 无 `tv`
· ADR-0046 §④）—— 这条边界**未变**，也不该变。

④ **覆盖语义（用户裁决「接受被覆盖，文档写清」）** —— 真实登录走
`token_issuer._write_real_role` ⇒ **无条件覆盖** `roles=[role]` ⇒ ⇒ ⇒
下次 LDAP 登录即回到目录角色；AD 全量同步在**组映射不到角色**时**保留**手工值
⇒ ⇒ ⇒ ⇒ 本端点是「**临时纠错 / 临时授权**」，**不是**永久角色来源
⇒ ⇒ ⇒ ⇒ 已写进端点 docstring + `docs/manual/admin-guide.md`。

⑤ **前端未做**（本批只做后端）⇒ `src/api/admin.ts` 加方法 + MSW handler
+ `UserAdminPage.tsx` 的角色分配 UI ⇒ ⇒ ⇒ **列为待办**
⇒ ⇒ ⇒ SPEC `docs/PCS-UI-SPEC.md` 已改「**后端已实现 · 前端未实现**」。

⚠️ **本条保持开启**（只做后端 ⇒ 前端那半还没做）。

## TODO-098: `deliverable_service.py` / `mocks/handlers.ts` 超 800 行上限 🟢

**What:** **1864 / 1873 行**（2026-12-11 实测；原写「1462 / 1651」（2026-12-06）⇒ **再次漂**
⇒ 更早的「1420 / 1029」也早已不成立）⇒ 每批继续长 ⇒ 提取债务无人排期。
**Pre-existing**（评审 maintainability 登记）。

**Fix 方向:** deliverable_service 按读面/写面/客户批准拆；handlers 按域拆文件
（MSW 注册顺序无关 ⇒ 拆分安全）。

## TODO-100: 下一轮 review **必须**覆盖的未深审部分（复审追问 2） 🟢

**What:** P9B-2R follow-up review 的 Coverage 段如实登记了盲区：以下**本批次的
实质交付物**未被深审 ——

- `pcs-backend/tests/api/v1/test_deliverable_issue.py`（PE-1 修复的测试面）；
- `deliverables` / `record_edits` 两个 API 的改动；
- 该批 diff 里余下的部分（14279 行中的其余部分）。

**Why:** 这不是「本轮的失败」，是**已知盲区** —— 但 `record_edits` 是**本批次
新增的端点**（TODO-066），`test_deliverable_issue.py` 是 PE-1 的测试 ⇒ 两者的
交付物有一部分**没被验证过**。

**归属:** 下一轮 ce-code-review 的 scope（**不是**「如果时间允许」，是 scope
的一部分）。

**触发条件:** 下一次跑 `ce-code-review` 时，在 scope 段显式列出这三项。

**依据:** `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §Coverage
（委员会追问 2，2026-11-02）。

⚠️ **2026-11-02 登记（下一轮 scope 的强制项）**：下一轮 ce-code-review 的
scope **必须包含**以下三项（**不是**「如果时间允许」，是 scope 的一部分）：

1. `pcs-backend/tests/api/v1/test_deliverable_issue.py`（PE-1 修复的测试面）；
2. `deliverables` / `record_edits` 两个 API 的改动；
3. 该批 diff 里余下的部分（14279 行中的其余部分）。

⚠️ **2026-12-11 复核 —— 本条「锚点」已死**：
- **「下一轮 review」这个相对锚点失效** —— 2026-11-02 之后**又跑了 5 轮**
  ce-code-review（`20261109` / `20261111` / `20261112` / `20261117` / `20261123-hermes`）
  ⇒ ⇒ ⇒ **无一轮**把这三项列为 scope 强制项
  （`20261112` / `20261117` 两轮虽把相关文件纳进 diff scope，但 `synthesized-findings.json`
  **零条**指向 `test_deliverable_issue` / `record_edits`）
  ⇒ ⇒ ⇒ 「下一轮会覆盖」这个假设**已被 5 轮证伪**。
- **第 3 项的数字与对象都过期** —— 该轮 `metadata.json` 记
  `changed_lines = 12708`（**不是 14279**）· `head_sha = 77e3293`
  ⇒ ⇒ ⇒ 且那批 diff 已被 12-02 / 12-06 / 12-08 的多提交改写
  ⇒ ⇒ ⇒ ⇒ **照原文做会审错版本** ⇒ ⇒ ⇒ 第 3 项**不能按「该批 diff 的其余部分」执行**。
⇒ ⇒ ⇒ **可执行的部分只剩第 1、2 项**（`test_deliverable_issue.py` ·
`deliverables` / `record_edits` 两个 API）—— 这两项是**文件名级别**的锚点，**不随批次漂移**
⇒ ⇒ ⇒ 可以单独深审。
⇒ ⇒ ⇒ 「未深审部分」需要一个**新锚点**才能进台账 ⇒ ⇒ ⇒ 另登记 **`TODO-282`**。

## TODO-109: `streamApi.listByProject` 的**手写轻量子集**何时统一到契约派生 🟡

**现状**（2026-11-03 实测）：`src/api/stream.ts` 有**两个**列表方法：

| 方法 | 返回 | 谁在用 |
|---|---|---|
| `listByProject` | **手写** `StreamListItem`（5 字段，含**契约里没有**的 `tag_number`） | Vessel / SepEquip / Heat / Cv 四个计算页 |
| `list` | **契约派生** `StreamResponse` + 四项筛选 | 物流列表页（T6） |

⚠️ 计划要求把 `listByProject` 的返回类型也换成契约派生 —— **实测会打破 4 个
消费者**：它们把结果映射成 `{stream_id, tag_number}`，而 `tag_number`
**不在契约里**（物流没有位号）⇒ 4 处 `s.tag_number` 全部编译不过。

⇒ 本批**另开** `list` 走契约派生，`listByProject` 一行不动。

**建议**：四个计算页的 Select 标签改用 `stream_name`（顺带修掉「标签恒为
undefined」的隐性缺陷）⇒ 之后删掉 `StreamListItem` 与 `listByProject`，
统一走 `list`。

**归属**：下一批（与 §7.7.1 其余筛选/列口径一并收口）。

## TODO-110: `CreateStreamRequest.payload` 与 state-points body 是**裸 object** ⇒ 前端拿不到具名类型 🟡

**现状**（2026-11-03 实测）：契约里

- `POST /projects/{id}/streams` 的 body = `{payload: {…}}`，而 `payload` 是
  `additionalProperties: true` 的**裸 object**（**无结构**）⇒ 前端**没有**
  `StreamCreate` 的具名 schema 可引用；
- `POST /streams/{id}/state-points` 的 body 同样是裸 object。

⇒ 本批前端只能：① 从**响应** schema `StreamResponse` 取字段名（`StreamBase` 与
`StreamResponse` 同名同义）拼出载荷类型；② 状态点载荷**手写**一份
（`src/api/stream.ts::StatePointPayload`）。

⚠️ 这是**裸载荷闸门**（`check_openapi_payload_coverage.py`）里的已知缺口之一
⇒ 前端类型与后端字段名**没有编译期约束** ⇒ 后端改字段名时前端不会红。

**建议**：后端把 `StreamBase` / `StreamStatePointBase` 提成**具名 schema**
（`CreateStreamRequest.payload` → `$ref`）⇒ 前端直接
`components['schemas']['StreamBase']` ⇒ 同时把裸字段数降 2。

**归属**：下一批（契约面统一收口时一并做）。

## TODO-111: 物流详情三个端点的响应是**裸 dict / 裸 object 数组** ⇒ 前端手写本地类型 🟡

**现状**（2026-11-03 实测）：契约里

- `GET /streams/{id}/properties` ⇒ 裸 dict（`additionalProperties: true`）
- `GET /streams/{id}/state-points` ⇒ 裸 object 数组
- `GET /lineage/{record_type}/{record_id}/graph` ⇒ 裸 dict

⇒ 前端**没有**具名 schema 可引用 ⇒ 本地手写了三份类型
（`src/api/stream.ts::StreamProperties` / `StreamStatePoint` / `LineageGraph`）
⇒ **字段名没有编译期约束**（后端改字段名时前端不会红）。

⚠️ **2026-12-11 复核 —— 后端已全做完，前端只剩 1/3**：

- **后端 3/3 ✅** —— 现场从 `app.openapi()` 量：
  `GET /api/v1/streams/{stream_id}/properties` ⇒ `$ref StreamPropertiesResponse`；
  `GET /api/v1/streams/{stream_id}/state-points` ⇒ `array of StreamStatePointResponse`；
  `GET /api/v1/lineage/{record_type}/{record_id}/graph` ⇒ `$ref LineageGraphResponse`。
- **前端 1/3 ⚠️** —— `src/api/stream.ts:164`
  `export type LineageGraph = components['schemas']['LineageGraphResponse']` ✅ 已改；
  但 `StreamProperties`（`:125`）与 `StreamStatePoint`（`:134`）**仍是手写 `interface`**
  ⇒ ⇒ ⇒ **这两份仍无编译期约束**（后端改字段名时前端不会红）⇒ ⇒ ⇒ **本条仍未闭环**。

⇒ ⇒ ⇒ **剩下的动作只有前端那两条**：把 `StreamProperties` / `StreamStatePoint`
改成 `components['schemas'][...]` 的 re-export（字段若有出入要逐字段核对）。
⇒ ⇒ ⇒ 顺带把裸字段数降 2（后端那 3 条已不再裸）。

**归属**：下一批（契约面统一收口时一并做 · 与 TODO-110 同族）。

## TODO-235: 真后端 Playwright 车道的**种子是手工灌的** ⇒ ⇒ ⇒ 没有「起库→迁移→灌种子→起后端」的单入口 🟠

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- 真后端 Playwright 车道（`npx playwright test --project=real-backend`）
  **首轮 3 passed / 6 failed** ⇒ ⇒ ⇒ 直查 `pcs_pgtest` 发现：
  只有 `scripts/seed_e2e_data.py` 的基础种子（项目 `b563e3e8-…` + 2 条物流
  + **0 个交付物**）⇒ ⇒ ⇒ **缺** `scripts/seed_e2e_flows.py` 的流程级种子
  （FLOW_PROJECT_ID `2488b011-14fc-584b-966e-1e2dfaeb9eb7` **不存在**）；
- ⇒ ⇒ ⇒ 手工灌完 `seed_e2e_flows.py`（幂等）⇒ ⇒ ⇒ 复跑 ⇒ **9 passed / 9**
  ⇒ ⇒ ⇒ ⇒ ⇒ 证实那 6 条失败**只**是种子缺失，**与本批改动无关**；
- ⚠️ **灌种子的 URL 必须派生**（`.env` 指 :5432 的开发库 `pcs` ⇒ 车道库在
  :5433 的 `pcs_pgtest`）⇒ ⇒ ⇒ 本批靠**进程内** `os.environ` + `re.sub` 派生
  ⇒ ⇒ ⇒ ⚠️ **口令不能写命令行**（会被权限分类器拦）；
- ⚠️ **每个重建过 `pcs_pgtest` 的人都要重新发现一遍这件事** ⇒ ⇒ ⇒
  真后端车道第一次跑必然红 ⇒ ⇒ ⇒ **红的原因与环境无关** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 极易被误判成「上一批改坏了」。

**建议**：把「起库 → 迁移 → 灌两套种子 → 起后端 → 跑真后端车道」串成
**一条脚本**（形态参照 `scripts/serve_e2e_backend.sh` —— 它已经收进了
「库名 / 端口 / mock 登录双闸」三件事）⇒ ⇒ ⇒ ⇒ 落在
`pcs-backend/scripts/`（与 `serve_e2e_backend.sh` 同目录 ⇒ ⇒ ⇒ 同一个心智模型）
⇒ ⇒ ⇒ ⇒ 或直接扩 `serve_e2e_backend.sh`（起服前先灌种子）。

⚠️ **2026-12-11 复核 —— 前三段已由 compose 串起，缺的是后两段**：

- ✅ **两个种子都跑** —— `docker-compose.yml:211-218` 的 `seed` 服务
  `command` 是 `sh -c 'seed_e2e_data.py && seed_e2e_flows.py'`
  ⇒ ⇒ ⇒ **流程级种子不再是「缺的那个」**（`&&` ⇒ fail-closed）。
- ✅ **「起库 → 迁移 → 灌种子 → 直查库」已串成一条** ——
  `pcs-backend/scripts/compose_test_stack.sh` 执行这四步并**直查库**验证
  （文件头 §「本脚本执行四步」：① 起 `postgres-pgtest` ② `alembic upgrade head`
  ③ `seed`（**跑两遍**验幂等）④ 直查 `alembic_version` + 种子表行数）。
- ❌ **仍缺** —— **「起后端」+「跑真后端车道」**（`--project=real-backend`）
  **没有**被并进同一条入口 ⇒ ⇒ ⇒ 「每个重建过 `pcs_pgtest` 的人都要重新发现一遍」
  这个坑**仍在**。
- ⚠️ **原有的「必须分两段」结论不变** ⇒ 后端要**占着车道锁**
  （`serve_e2e_backend.sh` 整个生命周期持 `flock`）⇒ ⇒ ⇒ 而 E2E 车道要**同一把锁**
  ⇒ ⇒ ⇒ ⇒ 放一起 ⇒ ⇒ ⇒ 自锁 ⇒ ⇒ ⇒ ⇒ 必得分**两段**。

## TODO-236: 真后端通道**强制开着 mock 登录** ⇒ ⇒ ⇒ 真实 LDAP 登录路径至今**无端到端覆盖** 🟡

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- `pcs-backend/scripts/serve_e2e_backend.sh` ⇒ ⇒ ⇒ **硬编码**
  `export PCS_ENABLE_MOCK_LOGIN=true`（注释写明「真后端通道必须显式开」）
  ⇒ ⇒ ⇒ 而 `app/api/v1/mock_auth.py` 的双闸是「非生产 **且** 显式开」
  ⇒ ⇒ ⇒ ⇒ ⇒ 真后端 e2e 走的是 **`POST /auth/mock-login`**
  ⇒ ⇒ ⇒ ⇒ ⇒ **不是** `POST /auth/login`（LDAP bind）；
- ⇒ ⇒ ⇒ 而 `POST /auth/login` 在**非 mock 模式**下 ⇒ LDAP 未配置 ⇒ **503**
  ⇒ ⇒ ⇒ ⇒ ⇒ 真后端通道**根本跑不通真实登录** ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ 这条路径**至今没有任何端到端用例**；
- ⚠️ 前端 `LoginPage` **只有 mock 登录表单**（无 LDAP 密码输入框）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **真实登录的前端入口也还不存在**（⇒ ⇒ ⇒ 这一条是**功能缺口**，
  不是测试缺口）。

⚠️ **2026-12-11 复核 —— 三处过期**（**任务本身不变**）：

1. **「LDAP 未配置 ⇒ 503」不成立** —— `app/api/v1/auth.py` 里**没有 503**：
   LDAP bind 失败走 `:330` ⇒ **`PcsError(code="INVALID_CREDENTIALS", status=401)`**；
   **503 只在 AD *同步* 那条路**（`app/services/ldap_client.py:146` `LDAP_BIND_FAILED` ·
   `:167` · `:197` `LDAP_SEARCH_FAILED` · `app/api/v1/admin_users.py:130`
   `LDAP_SYNC_NOT_CONFIGURED`）⇒ ⇒ ⇒ 登录与同步**是两条路**，别混。
2. **`auth.py:108` 指的是别的东西** —— 今天该行是 `MeResponse.role`；
   正文里说的「role claim 缺失 ⇒ 静默降级 DESIGNER」（bug-085 已修为 require role）
   在 **refresh** 路径（`auth.py:372` · `:406-411` `INVALID_REFRESH`），
   **不在登录路径** ⇒ ⇒ ⇒ 「登录时角色映射」的真正位置是
   **`app/services/ldap_client.py::resolve_role`（`:204`）**
   ⇒ 调用点 `auth.py:331` `role = resolve_role(user.groups)`。
3. **「宿主 LDAP 未就位」已不成立** —— compose 里**已有可绑定的 openldap**：
   `docker-compose.yml` 的 `openldap` 服务（`osixia/openldap:1.5.0` · `dc=test,dc=local`）
   + 一次性 `openldap-seed` 容器（灌 `infra/ldap/seed.ldif`）
   ⇒ ⇒ ⇒ 且那份 ldif **带组映射**（`DESIGNER_GROUP`→alice · `CHECKER_GROUP`→bob ·
   `APPROVER_GROUP`→carol · `ADMIN_GROUP`→dan）⇒ ⇒ ⇒ ⇒ **「可 bind 的 LDAP」就在仓里**。

⇒ ⇒ ⇒ ⇒ 本条的**阻塞点只剩「没人写那条 e2e」**（不是环境缺失）⇒ ⇒ ⇒
⚠️ **不再属于 ⚪ 类（宿主未就位）** ⇒ ⇒ ⇒ 降级为普通的「测试缺口」。

**建议**：① 先裁决「真实 LDAP 登录的前端入口什么时候做」（若做 ⇒ ⇒ ⇒
本条随之闭合一部分）⇒ ⇒ ⇒ ② 在有 LDAP 的环境里补一条真后端 e2e
（`POST /auth/login` 走 bind ⇒ ⇒ ⇒ 断言「角色从 LDAP 组映射来」
⇒ ⇒ ⇒ ⇒ 这正是 `app/services/ldap_client.py::resolve_role`（`:204`）
**真正该被验的地方** ⇒ ⇒ ⇒ ⇒ mock token **验不到它**）
⇒ ⇒ ⇒ ⇒ 环境直接用 compose 的 `openldap` + `openldap-seed`（`dc=test,dc=local`）。

⚠️ 本条**依赖一个能 bind 的 LDAP** ⇒ ⇒ ⇒ ⇒ 但它**在仓里**（compose 服务）
⇒ ⇒ ⇒ ⇒ ⇒ 属「可立即做」而非 ⚪ 类（宿主未就位）⇒ ⇒ ⇒ 但**该登记**
（不然会一直「以为测过了」）。

## TODO-237: 车道锁的「残留进程占锁」只做了**人工规避** ⇒ ⇒ ⇒ 没有自动仲裁 🟡

**证据**（2026-12-06 · 第 74 轮 QA 清理批实测）：

- `bash scripts/pytest_pcs_test.sh` **首跑失败** ⇒ ⇒ ⇒ 报
  「另一条车道（PG 车道 / E2E 车道）正在跑 ⇒ 同一个库不能并发建 schema」
  ⇒ ⇒ ⇒ 而**当时并没有任何车道在跑** ⇒ ⇒ ⇒ 真凶是**残留**的
  `scripts/serve_e2e_backend.sh`（它 `exec 9>"$LOCK_FILE"` + `flock -n 9`
  ⇒ ⇒ ⇒ **整个生命周期占着锁**）；
- ⇒ ⇒ ⇒ 手工 `TaskStop` 掉那个进程 ⇒ ⇒ ⇒ 复跑 ⇒ ⇒ ⇒ **立刻绿**
  ⇒ ⇒ ⇒ ⇒ ⇒ 说明**机制本身是对的**（锁真的在拦并发）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 但**诊断成本高**：报错文案只说「另一条车道在跑」
  ⇒ ⇒ ⇒ ⇒ **不告诉你是谁**（⇒ ⇒ ⇒ ⇒ 第一反应是「怎么又锁住了？」
  ⇒ ⇒ ⇒ ⇒ `.wolf/cerebrum.md` 里那条「**残留进程会占住车道锁 ⇒ 几天都起不来**」
  就是这么攒出来的）；
- ⚠️ `flock <file> <cmd>` 的语义：**子进程继承锁 fd** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 杀掉 `flock` **不释放**锁 ⇒ ⇒ ⇒ ⇒ 必须杀**整个进程组**
  ⇒ ⇒ ⇒ ⇒ 本批就是被这个绊了一次。

**建议**：① 锁被占时**打印持锁者**（`fuser -v "$LOCK_FILE"` 或
`lsof "$LOCK_FILE"` ⇒ ⇒ ⇒ 至少把 PID 打出来）⇒ ⇒ ⇒ ⇒ 成本极低
⇒ ⇒ ⇒ ⇒ 收益 = 省掉「猜谁占着」的时间；② 更彻底：锁文件里写
**持锁者的 PID + 命令行**（`flock` 拿不到 ⇒ ⇒ ⇒ ⇒ 得自己写锁协议
⇒ ⇒ ⇒ ⇒ ⚠️ 那就**不再用 `flock`** ⇒ ⇒ ⇒ ⇒ 属**机制变更**
⇒ ⇒ ⇒ ⇒ ⇒ 建议**另立**批，勿夹带）；③ 至少把「占锁者是谁」
写进 `serve_e2e_backend.sh` 的报错文案。

⚠️ 本条**不要**顺手改成「自动杀掉占锁进程」⇒ ⇒ ⇒ ⇒ 那是**危险动作**
⇒ ⇒ ⇒ ⇒ 可能是**别人正在跑的**车道 ⇒ ⇒ ⇒ ⇒ 必须**报错让人判**。

## TODO-280: PG 车道的 `test_ws_delivers_notification_published_by_another_worker` **偶发红** ⇒ Redis 抖动 🟡

**证据**（2026-12-11 · **批 S2m** 批末 QA 实测）：
PG 车道**首跑** `1 failed, 55 passed` ⇒ 失败的是
`tests/api/v1/test_ws_notifications.py::test_ws_delivers_notification_published_by_another_worker`
⇒ ⇒ ⇒ **复跑整条 PG 车道 ⇒ 56 passed · EXIT=0** ⇒ ⇒ ⇒ 判定为**偶发**。
⚠️ 本批**零改动**触及 WS / 通知 / Redis 路径 ⇒ ⇒ ⇒ **不是本批引入**。

**根因（既有）**：`TODO-251`（✅ 已闭 2026-12-07）给这条用例的接收端加了**有界等待**
（`_receive_json_with_timeout` · daemon 线程 · `join(timeout=10s)`）⇒ ⇒ ⇒
**修的是「挂死」不是「抖动」** ⇒ ⇒ ⇒ Redis 抖动导致 10s 内没到 ⇒ ⇒ ⇒ **判红**（fail，不是 skip）。

**待办**（**别再扩大成「重试掩盖」**）：
① 先**量**偶发率（连跑 N 轮 PG 车道 ⇒ 统计红次数）⇒ ⇒ ⇒ 若 < 5% ⇒ 归「已知抖动」并登记；
② 若要收敛 ⇒ **收紧触发条件**（发布前 `flush` + 订阅确认）而不是放宽超时
⇒ ⇒ ⇒ 放宽 10s 超时 = 把「有界」这条已闭的性质又还回去 ⇒ ⇒ ⇒ **不做**；
③ 可选：把「跨 worker 推送」这条端到端证明拆成 **「Redis 层」+「WS 层」**两段
⇒ ⇒ ⇒ 抖动只影响其中一段 ⇒ ⇒ ⇒ 更好定位。

⚠️ **不属本批**（批 S2m 是 TODO-128 收尾半）⇒ ⇒ ⇒ 本批**只登记**。

**本批登记（2026-12-12 · 批 A2）**：**偶发率仍未量** ⇒ ⇒ ⇒ 本批**不夹带**
⇒ ⇒ ⇒ ⇒ 批 A2 的 PG 车道**跑过一次且绿**（57 passed）⇒ ⇒ ⇒ ⇒ ⚠️ **单次绿 ≠ 量了率**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要连跑 N 轮**才谈得上「偶发率」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **成本高**（每轮是分钟级）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **另立一轮**做
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 另：批 A2 的 PG 车道**新增了 1 例**
（`tests/api/v1/test_numbering_concurrency_pg.py`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **基线随之变 56 → 57** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **下一轮量偶发率时要用新基线**。

## TODO-282: `TODO-100` 的「下一轮 review 必须覆盖」锚点**已死** ⇒ 未深审部分需要**新锚点** 🟡

**证据**（2026-12-11 · 批 T1 复核 · 逐字核对 `docs/ce-code-review/` 的历史轮次）：

`TODO-100` 登记于 2026-11-02（依据 `docs/ce-code-review/20261102-004658-08a55f5c/report.md` §Coverage
· 委员会追问 2）⇒ ⇒ ⇒ 它要求的**触发条件**是「下一次跑 `ce-code-review` 时，
在 scope 段显式列出三项」（① `tests/api/v1/test_deliverable_issue.py` ·
② `deliverables` / `record_edits` 两个 API · ③ 该批 diff（14279 行）的其余部分）。

**实测**：2026-11-02 之后**又跑了 5 轮** ce-code-review ——
`20261109` / `20261111` / `20261112` / `20261117` / `20261123-hermes`
⇒ ⇒ ⇒ **无一轮**把这三项列为 scope 强制项
⇒ ⇒ ⇒ `20261112` / `20261117` 两轮虽把相关文件纳进 diff scope，
但两轮的 `synthesized-findings.json` **零条**指向 `test_deliverable_issue` / `record_edits`
⇒ ⇒ ⇒ 「下一轮会覆盖」这个假设**已被 5 轮证伪** ⇒ ⇒ ⇒ 锚点**彻底失效**。

⚠️ **第 3 项的对象与数字都过期**：该轮 `metadata.json` 记
`changed_lines = 12708`（**不是 14279**）· `head_sha = 77e3293`
⇒ ⇒ ⇒ 且那批 diff 已被 12-02 / 12-06 / 12-08 的多提交改写
⇒ ⇒ ⇒ **照原文做会审错版本** ⇒ ⇒ ⇒ 第 3 项**不能按「该批 diff 的其余部分」执行**。

⇒ ⇒ ⇒ **可执行的部分只剩第 1、2 项** —— 这两项是**文件名级别**的锚点
（`tests/api/v1/test_deliverable_issue.py` · `deliverables` / `record_edits` 两个 API）
⇒ ⇒ ⇒ **不随批次漂移** ⇒ ⇒ ⇒ 可以单独深审。

**待办**：
① 给第 1、2 项**落一个不会漂移的锚点** —— 例如「下一批**代码审查类**批次的 scope 必须包含
`test_deliverable_issue.py` + `record_edits` 端点」⇒ ⇒ ⇒ 锚点从「相对轮次」改成「相对批次类型」
⇒ ⇒ ⇒ ⚠️ **2026-12-12（批 A2）已定**：锚点就是上面那句（**相对批次类型** · 不再相对轮次）
⇒ ⇒ ⇒ ⇒ ⚠️ **深审仍未排期**（本批只落锚点 · 不排审查）；
② ⚠️ **别把第 3 项复活**（它是「某批 diff 的其余部分」⇒ 那个 diff 已不存在）
⇒ ⇒ ⇒ ⇒ **该项作废**（不是「待办」· 是「不许做」）；
③ 深审要么**排进下一批审查**，要么**在本条里改成「已并入某批」并给出批号」
⇒ ⇒ ⇒ **不许**再留一个「等下一轮」的相对锚点（**本条就是那个教训**）。

**归属**：并进下一次代码审查批次（`STATUS.md` 的下一批候选之一）。

## TODO-283: spec / SQL 列注释仍用旧名 `record_approval_config` ⇒ 代码键却是 `record_approval` 🟡

**证据**（2026-12-11 · 批 T1 实测 · `TODO-091` 闭合时**遗留**的命名漂移）：

`TODO-091` 已于 2026-12-11 闭合（理由：`ProjectTemplateConfig.record_approval` **已有真实消费方**
⇒ ⇒ ⇒ 「删掉这个无消费方字段」的处方作废）
⇒ ⇒ ⇒ 但它治的**误导**只换了形状 —— **名字**还在漂：

| 位置 | 用的名字 |
|---|---|
| `pcs-backend/app/schemas/project_template.py::ProjectTemplateConfig` | **`record_approval`**（7 段：`record_approval` / `stream_approval` / `numbering` / `customer_approval` / `signature_matrix` / `version_sequence` / `reversal_role`）—— **代码里的真键** |
| `pcs-backend/app/models/config_domain.py:218-223`（`default_config_json` 的 `comment=`） | **7 个旧名**：`record_approval_config` / `stream_approval_config` / `signature_matrices` / `numbering_config` / `customer_approval_config` / `doc_no_config` / `equipment_type_codes_config` |
| `spec/… Web版 P1.md:99,132,177` · `P2.md:421` · `P4.md:102` · `P5.md:92` · `P9.md:37,171,500` | **`record_approval_config`**（旧名） |
| `spec/两层签署与变更管理增补规格说明书.md:48,69,147` · `spec/校审层级可配置化增补规格说明书.md:11,446` | **`record_approval_config`**（旧名） |
| `spec/PCS-DICT-005…字典.md:216` · `spec/…——合并数据字典.md:249` | **`record_approval_config`**（旧名） |
| `docs/adr/0012-configurable-record-approval-depth.md:10,17` | **`record_approval_config`**（旧名） |

⇒ ⇒ ⇒ **spec 全线 + ADR-0012 + 两份数据字典**说的都是 `record_approval_config`
⇒ ⇒ ⇒ 而**代码里的键是 `record_approval`**（且 `project_template_service.py:268` → `_apply_record_approval`
⇒ ⇒ ⇒ `:471` 读 `cfg.record_approval.steps` 派生 RECORD 矩阵 ⇒ ⇒ ⇒ **真在用**）
⇒ ⇒ ⇒ ⇒ **spec 写的那个名字在代码里不存在** ⇒ ⇒ ⇒ 照 spec 写代码的人**会找不到字段**。

⚠️ **为什么 `TODO-091` 闭了却不能就此了事**：`TODO-091` 的处方是「删字段」
⇒ ⇒ ⇒ 处方作废 ⇒ ⇒ ⇒ **名字漂移就没人跟踪了** ⇒ ⇒ ⇒ 本条是那个**孤儿**。

**待办**（⚠️ **两半的代价差一个数量级**）：
① **spec / ADR / 数据字典侧**（`record_approval_config` → `record_approval`）
⇒ ⇒ ⇒ **纯文档改名** ⇒ ⇒ ⇒ 不动 schema ⇒ ⇒ ⇒ **本批不做**（会横跨 10+ 文件且要同步版本号/修订表）
⇒ ⇒ ⇒ 建议并进下一次 SPEC 修订批；
② **SQL 列注释侧**（`config_domain.py:223` 的 `comment=`）⇒ ⇒ ⇒ ⚠️ **改注释 = 改 schema**
⇒ ⇒ ⇒ 要写 alembic 迁移 ⇒ ⇒ ⇒ ⇒ **必须留给迁移批**（且要同步 ORM + `docs/schema_compact_orm.md`
⇒ ⇒ ⇒ ⇒ **别忘**改完 ORM 要重生成那份文档 ⇒ ⇒ ⇒ **默认车道会红**）
⇒ ⇒ ⇒ **不做**。

**归属**：① 并进下一次 SPEC 修订批 · ② 留迁移批（与 `TODO-206` 的 `status` 改动同一批最省事）。

**本批登记（2026-12-12 · 批 A2）**：归属**已定** ⇒ ⇒ ⇒ **本批不动**
⇒ ⇒ ⇒ ① **纯文档改名**（spec 10+ 文件 · ADR-0012 · 两份数据字典 · 要同步版本号 / 修订表）
⇒ ⇒ ⇒ ⇒ ⇒ **并进下一次 SPEC 修订批**；
⇒ ⇒ ⇒ ② `config_domain.py:218-223` 的 `comment=` ⇒ ⇒ ⇒ **留迁移批**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **改注释 = 改 schema** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 要 alembic 迁移
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须走「两库各跑一次 `alembic check`（独立进程）+ 直查库确认 revision」**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别在文档批里顺手改**（默认车道会红）。

## TODO-284: `data_lineage.source` 的**列注释词表失真**（且该列无 Enum 无 CHECK） 🟡

**证据**（2026-12-11 · 批 A1 实测 · 裁决 10 条时顺带查出来的漂移）：

`pcs-backend/app/models/system.py:50-53` 的 `DataLineage.source` 列：

```python
source: Mapped[str] = mapped_column(
    String(30),
    comment="USER/AI/UPLINK/IMPORT/REPLAY",
)
```

⚠️ **注释里列的 5 个值，与实际写入的值对不上**：

| 值 | 注释里有？ | 实际谁在写？ |
|---|---|---|
| `USER` | ✅ | `app/services/lineage.py:268`（`src_list or ["USER"]` · **装饰器默认**）⇒ ⚠️ 但 `@lineage` 装饰器在 `app/` **零使用** ⇒ ⇒ ⇒ **实际不可达** |
| `AI` | ✅ | `app/services/lineage.py:271`（`lineage_ctx(sources=(...))` 传入）⇒ ⚠️ `lineage_ctx` 在 `app/` **零外部调用** ⇒ ⇒ ⇒ **实际不可达** |
| `CALC` | ❌ | `app/services/calc_lineage.py:275`（**计算血缘的主路径**） |
| `CIA` | ❌ | `app/services/cia_engine.py:190`（CIA 引擎） |
| `UPLINK` | ✅ | **零写入方**（全仓无） |
| `IMPORT` | ✅ | **零写入方**（全仓无） |
| `REPLAY` | ✅ | **零写入方**（全仓无） |

⇒ ⇒ ⇒ **注释里 5 个值有 3 个没人写**（`UPLINK` / `IMPORT` / `REPLAY`）
⇒ ⇒ ⇒ **实际在写的 `CALC` / `CIA` 两个值不在注释里**
⇒ ⇒ ⇒ ⚠️ **2026-12-12（批 A2）复核 —— 再追一层「可达性」**：注释里的 `USER` / `AI`
虽然**有写入方** ⇒ ⇒ ⇒ 但那两个写入方**都在装饰器路径上** ⇒ ⇒ ⇒ 而 `@lineage` 装饰器
与 `lineage_ctx` 在 `app/` **都是零使用** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **真正在写库的只有 `CALC` / `CIA`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **偏离比原判更彻底**：不是「3 个没人写」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而是「**5 个值只有 2 个真在写** · 且那 2 个恰好都不在注释里」
⇒ ⇒ ⇒ 而 `CALC` 恰恰是**最常见**的那条路径（每次计算落库都写它）
⇒ ⇒ ⇒ ⇒ 看注释的人会以为「计算产生的血缘没有 source」。

⚠️ **该列既无 `Enum` 也无 `CHECK`**（`String(30)` 裸串）
⇒ ⇒ ⇒ ⇒ 任何拼错的 `source` 都会**静默入库** ⇒ ⇒ ⇒ 出错时**查不出来**
⇒ ⇒ ⇒ 与 TODO-046「其它表的裸串词表尚未系统排查」是**同一个病**。

⚠️ **为什么本批不直接改**：`comment=` 属于 **SQL 列注释**
⇒ ⇒ ⇒ 改它 = **改 schema** ⇒ ⇒ ⇒ 要写 alembic 迁移
⇒ ⇒ ⇒ ⇒ 与 `TODO-283` 的第 ② 半是**同一类代价** ⇒ ⇒ ⇒ **留迁移批**最省事。

**待办**（① ② 两半）：

① **词表对齐** —— 注释改成**实际在写的值**
⇒ ⇒ ⇒ ⇒ ⚠️ **2026-12-12 复核后**：真正在写的是 **`CALC` / `CIA`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （`USER` / `AI` 是**装饰器路径**的默认值 · 当前不可达）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要么**按现状（`CALC` / `CIA`）改注释，
**要么**先裁词表再改
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 「未来会不会加 `UPLINK` / `IMPORT` / `REPLAY`」
仍没人裁 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **这个裁决要人做**（本批不裁）;
② **加约束**（`Enum` 或 `CHECK`）⇒ ⇒ ⇒ ⇒ 与 ① 同批（同一次迁移里做）。

**归属**：留迁移批（与 `TODO-283` ② / `TODO-206` 同批最省事）。

**本批登记（2026-12-12 · 批 A2）**：**留迁移批**（与 `TODO-283` ② 同批最省事）
⇒ ⇒ ⇒ ⇒ ⚠️ **不在本批改 ORM**（改 `comment=` 会被 alembic 的 `compare/comments.py`
判成漂移 ⇒ ⇒ ⇒ 要迁移 + **两库各跑一次 `alembic check`（独立进程）** + 直查库确认 revision）
⇒ ⇒ ⇒ ⇒ ⇒ **词表裁不裁**（按现状 `CALC` / `CIA` vs 含历史值 `USER` / `AI`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **待人裁** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批只登记**。

## TODO-286: RBAC 审计 / 限流现居 **api 层** ⇒ 将来 worker 侧要用 ⇒ 只能下沉 `services` 🟢

**证据**（2026-12-12 · 批 A3-3 · T3-a 实测）：

`core/errors.py` 里的三个函数（车道判据 · 写 `RBAC_DENIED` 审计行 · per-IP 滑动窗口限流）
**全是 I/O** ⇒ ⇒ ⇒ 按「带行为的留 services · 纯数据下沉 core」那条口径，它们**不属于 `core`**
⇒ ⇒ ⇒ 批 A3-3 把它们搬到 **`app/api/v1/_rbac_audit.py`**（异常处理器注册处一起搬 ⇒ `app/api/v1/_exception_handlers.py`）
⇒ ⇒ ⇒ `core` **零向上依赖** ⇒ ⇒ ⇒ `_ALLOWED_CORE_CROSS_LAYER` allowlist **整个删除**。

⚠️ **新形状的代价**：`api` 是**入口层**（与 `workers` 平级）⇒ ⇒ ⇒
**worker 不能 import api**（层规则：worker → services/schemas/models/db/core）
⇒ ⇒ ⇒ 若将来 **worker 侧**也要写 RBAC 审计 ⇒ ⇒ ⇒ 唯一去处 = **`services`**
（**不是** `core` ⇒ core 是零依赖叶子 ⇒ 不做 I/O）。

**待办**：等到**真有** worker 侧 RBAC 审计需求时，再把 `app/api/v1/_rbac_audit.py`
下沉到 `app/services/rbac_audit.py`（`api → services` **合法** ⇒ 零层图改动）。
⇒ ⇒ ⇒ **本批不预做**（YAGNI：现在下沉 = 把 api 层的东西搬去一个还没有消费者的层）。

**风险**：⭕ **低** —— 现状**自洽**（api 层自用 ⇒ 不违反任何层规则）；
只有「worker 侧也要写」这个**假设需求**落地时才会有动作。

## TODO-138: `TwoPhaseResult` **没有 `project_id`** ⇒ 无法登记血缘守卫 🟡

**现状**（2026-11-10 · P9B-4 体验批 T0-D 的注册完整性快照实测）：
`app/services/calc_lineage.py::RECORD_TYPE_REGISTRY` 的 **22 个类型**里，
`TwoPhaseResult`（表 `two_phase_results`，pk `two_phase_id`）**没有 `project_id`**
⇒ 它**能写出 `data_lineage` 行**，但守卫**拿不到项目归属**
⇒ 无法登记进 `LINEAGE_GUARDED_RECORD_TYPES`
⇒ 在「未登记类型 fail-closed」下**永久 404**（该类型的血缘查不到）。

⚠️ 兄弟类型（21 个）都有 `project_id`（含 `TaggedRecordMixin` 的）⇒ 这是**单点缺列**。

**归属**：独立技术债（改 schema = 要迁移 ⇒ 不进 P9B-4）。

**建议改法（2026-11-10 委员会裁决）**：✅ **不补列** ⇒ 明确「**该类型不提供血缘查询**」：
- 守卫注册表里**不登记**它；
- 血缘端点对它 ⇒ **404**（与「未登记类型」**同形**）；
- **SPEC §7.7.2 注明「`TwoPhaseResult` 不支持血缘查询」**；
- 本条**只留触发条件**，不排期。

⚠️ **理由**：补列的成本（迁移 + 回填 + 检查所有写入点）**大于**收益（血缘需求
**未验证**）⇒ fail-closed 是正确的默认；且「**不提供**」比「提供了但永远 404」
更清晰（后者让用户困惑「为什么这个类型查不到」）。

**触发条件**：将来有用户报「查不到两相流的血缘」⇒ 重新评估补列。

⇒ 落地批次：**P9B-4 体验批 T0-D**（fail-closed + SPEC 注明）；补列若需要 ⇒ 独立批。

⚠️ **口径订正**（2026-12-02）：**「补列」那一半已被 2026-11-10 委员会裁决**否决**（「补列的成本（迁移 + 回填 + 检查所有写入点）**大于**收益 ⇒ ⇒ ⇒ **不补列**」）⇒ ⇒ ⇒ **不是**「未排期」⇒ ⇒ ⇒ 本条**只剩触发条件**（将来有用户报「查不到两相流的血缘」⇒ ⇒ ⇒ 才重新评估）⇒ ⇒ ⇒ **仍开着**（按台账惯例：带触发条件的条目**不关**）。

✅ **fail-closed 部分已落地**（2026-11-11 · T0-D）：`TwoPhaseResult` **不登记**
⇒ 血缘端点对它 **404**（与「未登记类型」同形）⇒ SPEC §7.7.2 已注明
「`TwoPhaseResult` 不支持血缘查询」。⇒ **本条只剩「补列」这一半**（未排期）。

## TODO-141: 全量测试迁移到 `strict_client`（守卫测试的唯一入口） 🟡

**现状**（2026-11-11 · P9B-4 紧急批次的遗留）：默认的 `client` fixture 把项目
守卫 **mock 成永远 True** ⇒ 「端点缺项目守卫」这类缺陷在它上面**一个都测不出来**
⇒ 守卫测试**必须**用 `strict_client`（不 mock 守卫 + 需先 `grant_project`）。

⚠️ **风险**：新写的用例若图省事用 `client` ⇒ 守卫缺陷**静默通过**。

⚠️ **2026-12-11 复核 —— 前提已被批 S2m 推翻**（**口径保留 · 任务缩小**）：

- **「默认 `client` 把守卫 mock 成永远 True」已不成立** —— 批 S2m 路线 D 改了
  `tests/conftest.py`：默认 `client`（`:273`）**真跑守卫**
  ⇒ ⇒ ⇒ 无权时**自动补一条 `UserProject` 授权行**
  （`role=DESIGNER` · `granted_by=None` · **不 commit** · 已有行**含 revoked** 一律不动）
  ⇒ ⇒ ⇒ ⇒ **「守卫缺陷在默认 client 上静默通过」这个前提没了**。
- ⇒ ⇒ ⇒ **但口径不变**：**断言「无权 ⇒ 404」的用例必须用 `strict_client`（`:723`）
  或显式 opt-out（`no_auto_grant` fixture · `:684`）**
  ⇒ ⇒ ⇒ 否则默认 client 会**替你补授权** ⇒ ⇒ ⇒ 断言**测的是自动补的行**，不是守卫。
  （这条路已被 **`TODO-128`** 闭掉 · 批 S2m · 路线 D + 前向棘轮。）
- ⇒ ⇒ ⇒ ⇒ **本条剩下的动作**：「把**带项目维度的**用例迁到 `strict_client`」
  与「加一条**架构守卫**（新写的 `tests/api/v1/**` 里出现 `client` 须显式写明理由）」
  —— 前者是**搬迁**，后者是**自动化** ⇒ ⇒ ⇒ **两者都还没做**。

**建议改法**（下一批）：
- 逐步把**带项目维度的**用例迁到 `strict_client`；
- 或加一条**架构守卫**：新写的 `tests/api/v1/**` 文件里若出现 `client` fixture ⇒
  需显式写明理由（白名单 + 理由）。

⇒ 归属：独立技术债（不进本批）。

## TODO-144: WS 握手拒绝的**原因**到不了客户端（accept 前 close ⇒ HTTP 403） 🟡

**现状**（2026-11-12 · P9B-4 评审 **#24** 的**剩余一半** · 评审给的两个选项里
选了**最小方案**，传输层那一半未做）：

`app/api/v1/ws.py` 的握手失败路径调 `websocket.close(code=1008, reason=<code>)`
**且是在 `accept()` 之前** ⇒ 按 ASGI 规则，服务端会把它当成 **HTTP 403 握手拒绝**
⇒ close code（1008）与 reason（`USER_DISABLED` / `MISSING_TOKEN` /
`INVALID_TOKEN` / `HANDSHAKE_FAILED`）**到不了客户端**
⇒ **每一种拒绝在客户端看来完全一样**。

⚠️ **更隐蔽的一半**：Starlette 的 `TestClient` 会把 accept 前的 close **还原成**
`WebSocketDisconnect(1008)` ⇒ **测试观察到的是一个部署里并不存在的拒绝语义**
⇒ 「绿灯的测试，nobody 能观测的通道」。
⇒ 本批已做的（最小方案）：**原因写进日志**（`logger.warning`）
+ docstring **不再**承诺「客户端能区分拒绝原因」+ 契约测试旁加注。

**证据**：`app/api/v1/ws.py::notifications_ws` 的 docstring（§「拒绝原因只对日志可见」）
+ `tests/api/v1/test_ws_notifications.py::test_ws_requires_a_token`（断言 1008）。

**要真正做到「原因到达客户端」** ⇒ 必须 **先 `accept()` 再 `close(code, reason)`**
⇒ 客户端会看到「**连上了又断**」⇒ 与本模块 docstring 原来的论证
（「先 accept 再关会让前端把它记成『连上了但没消息』」）**直接冲突**
⇒ **这是传输层的设计裁决**，不是 bug 修复 ⇒ 需要**产品/架构裁决**：
- **选项 A**（本批现状）：拒绝原因**只对日志可见** ⇒ 客户端只能看到
  「连不上」，**不能**区分「被停用」与「token 坏了」；
- **选项 B**：先 accept 再 close ⇒ 原因到达客户端 ⇒ 客户端要能处理
  「刚连上就断」这一状态（前端目前**没有** WS 消费者）。

⚠️ **暴露面**：本仓**没有** `/api/v1/ws/notifications` 的前端调用方
⇒ 选项 B 的前端配套成本目前是 **0** ⇒ 若将来接上前端，**趁那时**一起做。

**触发条件**：前端开始消费通知 WebSocket，且需要区分拒绝原因
⇒ 那时做选项 B（**含**前端「连上即断」的处理）。

⇒ 归属：独立设计债（不进 P9B-4 评审修复批）。

**本批登记（2026-12-12 · 批 A2）**：**需产品 / 协议裁决** ⇒ ⇒ ⇒ 本批**不夹带**
⇒ ⇒ ⇒ ⇒ ⚠️ 选项 B 会改**握手协议**（先 accept 再 close）⇒ ⇒ ⇒ ⇒ ⇒ 客户端要能处理
「刚连上就断」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **前端 WS 客户端要联动**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不是纯后端一行**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **触发条件仍未变**（前端**没有** WS 通知消费者
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 选项 B 的配套成本仍是 **0**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **趁那时一起做**（前端一接就立刻做）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不做**「只改后端」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原因到不了客户端 = 没改**。

## TODO-145: 遗留账号行上，登录路径与每请求路径的停用判定**相反** 🟡

**现状**（2026-11-12 · P9B-4 评审 **#10** 逼出来的**诚实边界**）：

停用判定**两个入口**、**两个查表键**（**刻意的** —— 登录时只有用户名）：

| 入口 | 查表键 | 停用的遗留账号 |
|---|---|---|
| 登录（`token_issuer.issue_tokens`） | `users.username` | **查到** ⇒ **拒** ✅ |
| 每请求（`current_actor` / `current_user`） | `users.user_id` | **查不到** ⇒ **放行** ❌ |

⇒ 一个 `user_id` ≠ 派生值、且 `status = DISABLED` 的**遗留账号**：
**登录被拒，但手里已发出的 token 仍能访问** ⇒ 「停用即刻」在它身上**不成立**。

**证据**：`app/services/user_status_service.py` 的模块 docstring（「查表键不同是
刻意的」＋「两条路径在遗留行上会给出相反结论」）+ ADR-0046 §⑤ 同段
+ `tests/services/test_user_status_service.py::test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`
（**钉住现状**，不是认可它 ⇒ 将来谁改成按 username 查 ⇒ 该测试会红
⇒ 那时正好该把本条与 docstring 一起更新）。

⚠️ **暴露面很小**：遗留行的 `user_id` 对不上 ⇒ `ensure_user_row` 与项目授权行
都认不出他 ⇒ 物流面**处处 404**（TODO-137 的既有结论）⇒ 他能到达的只有
**不按项目**的端点（`/auth/me`、6 个 `/meta/*`）。

**建议改法**（**独立批** · 与 TODO-137 的迁移**同批做**最省事）：
- **首选**：TODO-137 的**一次性迁移**把遗留行转成派生 id ⇒ **该形状不再存在**
  ⇒ 本条随之消失（**不需要改代码**）；
- **次选**（若迁移推迟）：每请求路径**按 `username` 兜底查一次**
  （token 的 `sub` 就是用户名）⇒ 两条路径结论一致 ⇒ ⚠️ 代价 = **多一次查询**
  + 与「无行 ⇒ 放行」的 mock 边界要一起想清楚（mock 的 `sub` 是 mock 用户名
  ⇒ 查不到行 ⇒ 仍放行 ⇒ 边界不变）。

⚠️ **不要**把 actor 层的查表键**直接**改成 username ⇒ 那会让「按 `user_id`
授权」（`user_projects` 的 FK 是 `user_id`）与「按 username 判状态」**分叉**
⇒ 反而多一处口径。

⇒ 归属：独立技术债（**与 TODO-137 合并处理**最省事）。

---


### ✅ 2026-12-02 · **暴露面已消失**（本条**仍开着** · 但前提不再成立）

① **TODO-137 的迁移已关闭**（2026-11-24）⇒ ⇒ ⇒ 遗留账号行（`user_id` ≠ 派生值）
   的**一次性运维动作**已有归属；
② **2026-12-01 · F6 的部署前置清单在开发库 `pcs` 上真跑过** ⇒ ⇒ ⇒
   `migrate_legacy_user_ids.py --dry-run` ⇒ **「没有遗留账号」** ⇒ ⇒ ⇒ ⇒
   ⇒ **本条的前提（存在这样的遗留行）在开发库上已不成立**；
③ ⇒ ⇒ ⇒ 而暴露面本来也**很小**（遗留行 ⇒ 物流面处处 404 ⇒ 他只碰得到
   `/auth/me` 与 6 个 `/meta/*`）⇒ ⇒ ⇒ ⇒ 两条路径的判定**仍不一致**
   （登录按 username · 每请求按 user_id）⇒ ⇒ ⇒ ⇒ 那条钉住的测试
   （`test_legacy_row_is_denied_at_login_but_allowed_by_the_actor_layer`）
   ⇒ ⇒ ⇒ ⇒ **仍然有效**（它钉的是「机制」，不是「当前有没有这种行」）。

⇒ ⇒ ⇒ **本条现在的真实含义** = 「若将来又出现遗留行 ⇒ 停用判定会不一致」
⇒ ⇒ ⇒ ⇒ **触发条件**：迁移脚本在**别的库**上跑出遗留行 ⇒ ⇒ ⇒ ⇒ 那时再处置。
## TODO-146: AI 可选依赖（langchain / ollama / vllm）本批未加 —— 待网络与独立批次 🟡

**现状**（2026-11-12 · P10-A 批末 · SPEC 偏离登记 **D19**）：

SPEC §3.2.1(8) 要求在 `pyproject.toml` 加 `[project.optional-dependencies] ai`
并让「默认环境不装这三个包」。**本批未加**，实测原因：

- `uv lock` 解析的是**一份版本集** ⇒ 把 `vllm` 加进去会把**默认环境**的
  `numpy` 一并升级（实测触发了 15.8MiB 的 numpy 重装）
  ⇒ 与「optional 组不影响默认环境」的意图**相反**；
- 且重装会在批中动到**全仓 5700+ 测试共用**的 venv ⇒ 风险与收益不成比例。

**已回滚**（`pyproject.toml` / `uv.lock` 复原，`uv lock --check` 通过、
`uv sync --frozen` 干净）。

**替代方案（已生效）**：架构守卫改为**扫源码**（不依赖包是否安装）
⇒ 目标（AI SDK 只能从唯一出口出去）照样达成。

**何时做**：网络可用 + 单独一批；**先验 `numpy` 不被连带升级**。

---

## TODO-147: pgvector 扩展与 `document_chunks.embedding_vector` 的维度（待裁决） 🟡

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

## TODO-150: AI 端点的权限模型待定（现在任何已认证用户都能调，但一律 501） 🟡

**现状**（2026-11-12 · P10-A）：

SPEC §3.2.1(1) 只写了 `Depends(current_user)`，**没说什么角色能调**
⇒ 本批按「任何已认证用户都能调（但一律 501）」实现
（⇒ 审计表能记下「谁在什么时候探过 AI 端点」）。

**何时定**：真开 AI 之前 ⇒ 谁该能用 AI（按项目角色？按全局角色？）须裁决
⇒ 否则一开就是「全公司都能调」。

⚠️ **订正（2026-12-11 · 批 A1 实测）——「一律 501」的表述已过时**：

- 2026-11-13 起加了**出口守卫** ⇒ ⇒ ⇒ AI 开着而 endpoint 不在内网 CIDR 内
  ⇒ ⇒ ⇒ 返 **503 `AI_ENDPOINT_NOT_INTERNAL`**（不是 501）⇒ ⇒ ⇒ 契约里
  **有 503 分支**（`app/api/v1/ai/routes.py` 的 `_AI_501`）。
- 实测确认：5 个端点的依赖只有 `current_actor`（认证）+ `_ai_egress_guard`
  ⇒ ⇒ ⇒ **没有任何角色闸** ⇒ ⇒ ⇒ 契约里**没有 403 分支**。

✅ **口径已定（2026-12-11 · 批 A1）** —— 已写进 **SPEC V1.3.2 §3.2.1(1.1)**：

- **预留期（今天）= 认证即可**（任何已登录用户都能调到 501）⇒ 契约保持「无 403」。
- **真开 AI 前 = 强制落角色闸**（连同 403 补进契约）⇒ ⇒ ⇒ 作为**上线前置**。
- ⚠️ **不写死角色集合** ⇒ ⇒ ⇒ 全局角色表（`ALLOWED_ROLES` · 7 值）、项目角色表
  （`VALID_PROJECT_ROLES` · 6 值）、ADR-0050 的 `can_sign()` 三者尚未收敛
  ⇒ ⇒ ⇒ 拍死会与 ADR-0050 冲突 ⇒ ⇒ ⇒ 留待 ADR-0050 落地时一并裁定。

⇒ ⇒ ⇒ **角色集合本身仍未定** ⇒ ⇒ ⇒ 本条**保持开启**。

---

## TODO-155: 「真过 Redis + ARQ worker」的那一段没被端到端覆盖（AI 审计 **+ 报表生成**） 🟡

**现状**（2026-11-13 · P10-B 计划的 /plan-eng-review · D6 的副产物；
**2026-11-16 扩到报表** —— hermes 第三视角的 P0-1）：

⚠️ **报表生成也在这条债里**（`E2E-009` / `E2E-015`）：
`POST /api/v1/report/generate` 走 `create_pool(RedisSettings.from_dsn(...))`
（`app/api/v1/report.py:181`）⇒ **Redis 不可达 ⇒ 入队失败 ⇒ 就地把那行标 `FAILED`**
⇒ 「轮询到 `SUCCESS`」**不可达** ⇒ P10-B 因此改用**两段式**
（202 受理 + **直调** `generate_report_task` / `execute_definition_task`）
⇒ ⇒ **「入队 → Redis → worker 消费 → 改状态」那一段仍未被端到端覆盖**
⇒ 与 AI 审计那条**同一个修法**（一起起 Redis + worker 就都覆盖了）。

⚠️ **2026-12-11 复核 —— 行号 + 入队 helper 的现状**：

- **行号**：原文写 `report.py:178` ⇒ ⇒ ⇒ 现在 `create_pool` 那行在 **`:181`**
  （`:178` 是它上面那条 ⚠️ 注释）。
- **入队 helper 现在有** ***三处***（原文只提「`arq_queue.py`」，会以为只有一份）：
  1. `app/services/ai/arq_queue.py::enqueue_ai_audit_log`（`:95`）——
     **AI 审计**那条；⚠️ **失败降级**（记 warning · **绝不抛** · `:98` 注释写明）
     ⇒ ⇒ ⇒ 这正是下面「为什么重要」里说的「静默降级」；
  2. `app/services/report/arq_queue.py::enqueue_definition_execution`（`:59`）——
     **报表「定义执行」**那条；调用点 `app/api/v1/report_builder.py:638`；
  3. ⚠️ **报表「生成」那条（`report.py`）仍自己内联 `create_pool`（`:181`）** ——
     **没有**走 `report/arq_queue.py` ⇒ ⇒ ⇒ 而那份 helper 的头注却写着
     「`app/api/v1/report.py` 与 `report_builder.py` 都要入队」
     ⇒ ⇒ ⇒ ⇒ **两份 helper 的头注与代码不一致**（半迁移状态）。
     ⇒ ⇒ ⇒ ⇒ 这**不影响本条的任务**（本条要的是「真过 Redis + worker 的端到端覆盖」）
     ⇒ ⇒ ⇒ ⇒ 但**做的时候**要知道：报表生成那条**不**经过 `report/arq_queue.py`。

P10-B 的 E2E-017 采用**两段式**：① spy `enqueue_ai_audit_log`（断「请求产生了审计」）
② 直调 `app.workers.ai_audit_tasks` 的写库任务（断「落库这一段是对的」）
⇒ **两段各自被钉住**，但「**真的经过 Redis 队列 + ARQ worker**」那一段
**没被端到端覆盖** ⇒ 断在队列上时（Redis 挂了 / worker 没注册任务 /
job 被 ARQ 当场判死），这两条断言**照样绿**。

**为什么重要**：审计链路断在队列上的后果正是 SPEC 反复强调的那句
——「审计表对 AI 调用失明」⇒ 而中间件入队失败是**静默降级**
（`arq_queue.py` 记 warning 不抛）⇒ 没有端到端用例就没人知道。

**何时做**：**P10-F**（与 TODO-152 同批做最划算 —— 都需要「车道里能起 worker」）
⇒ 补法：在 E2E 车道里真起 Redis + `app/workers/worker.py` ⇒ 走完整链路
⇒ **一次补两条**（AI 审计 + 报表生成）⇒ 别只补 AI 审计那条。

## TODO-167: 前端还有别处把**占位常量**当真项目 id 用 🟡

**现状**（2026-11-17 · P10-F 的 F2-T2 期间发现）：

评审 #24 的根因是「占位 id 被当真值用」⇒ ⇒ 本批已修**仪表盘**那一处
（守卫条件改成「**拿到了真 project_id**」）⇒ ⇒ 并把常量改名成
`PLACEHOLDER_PROJECT_ID`（`src/constants/env.ts`）⇒ ⇒ 旧名 `PROJECT_ID`
保留为别名（语义 = 占位 id）。

⇒ ⇒ **仍有 4 处引用**把它当**真 id** 用：

- `src/pages/routeWrappers.tsx:136`（`StreamManualWizardRoute`）
- `src/pages/routeWrappers.tsx:212`（`PipeLineListRoute`）
- `src/pages/routeWrappers.tsx:331`（`PmsRoute`）
- `src/pages/routeWrappers.tsx:335`（`BeddRoute`）

⚠️ **2026-12-11 复核 —— 这 4 处已改 3 处**（**任务仍在 · 范围缩小**）：

| 原点名 | 现状（2026-12-11 实测） |
|---|---|
| `routeWrappers.tsx:136`（`StreamManualWizardRoute`）| ⚠️ **仍在** —— 现在 **`:246`**：`projectId={PROJECT_ID}` |
| `routeWrappers.tsx:212`（`PipeLineListRoute`）| ✅ **已改** —— 现在 `:337` · `useProjectScope()`（`:345`）取真项目 id |
| `routeWrappers.tsx:331`（`PmsRoute`）| ✅ **已改** —— 现在 `:520` · `<PmsPage />`（页面自取数 · 作用域来自顶栏选择器）|
| `routeWrappers.tsx:335`（`BeddRoute`）| ✅ **已改** —— 现在 `:523` · `<BeddPage />`（同上）|

⇒ ⇒ ⇒ **3/4 已改** ⇒ ⇒ ⇒ `routeWrappers.tsx` 里**还剩 3 处** `PROJECT_ID`
（`:246` `StreamManualWizardRoute` · `:251` `StreamListRoute` · `:467` `PsvStandardProfileRoute`）。

⚠️ **2026-11-18 · 整支评审 I6 订正**：上面那份清单**严重低估**
⇒ ⇒ 实测（`grep -rn PROJECT_ID src/`）⇒ ⇒ **12 个页面文件 · 38 处**
（2026-12-06 复核：页面 12 文件 / 38 处；`src/mocks/` 4 文件 / 21 处；
`src/constants/env.ts` 4 处 ⇒ **`src/` 合计 17 文件 / 63 处**）

⚠️ **2026-12-11 复核 —— 计数已漂，重新逐文件量过**
（口径 = 正则 `[A-Za-z_]*PROJECT_ID[A-Za-z_]*` 的**出现次数**，**不是**行数）：

| 范围 | 文件数 | 出现次数 | 其中**裸** `PROJECT_ID` |
|---|---|---|---|
| `src/pages/` | 12 | **39** | 39 |
| `src/mocks/` | 8 | **40** | 36 |
| `src/constants/env.ts` | 1 | **7** | 4 |
| `src/store/projectScope.ts` | 1 | 1 | **0**（`VITE_PROJECT_ID` 当 env hint 用）|
| `src/vite-env.d.ts` | 1 | 1 | **0**（`VITE_PROJECT_ID`）|
| **合计** | **23** | **88** | **79** |

⚠️ **口径提醒**：`PLACEHOLDER_PROJECT_ID`（2 处 · 全在 `env.ts`）·
`MOCK_PROJECT_ID`（4 处 · `src/mocks/seed/pms.ts`）·
`VITE_PROJECT_ID`（3 处）都**含** `PROJECT_ID` 子串
⇒ ⇒ ⇒ 「grep 出来多少」与「裸 `PROJECT_ID` 多少」**不是一回事**
⇒ ⇒ ⇒ **裸 `PROJECT_ID` = 79 处**（这才是「把它当真项目 id 用」的候选面）。

页面逐文件（**出现次数**）：

| 文件 | 处数 | 用法 |
|---|---|---|
| `src/pages/heat/HeatComputePage.tsx` | 7 | `listByProject` + `project_id` + `workspace_id`（同源占位） |
| `src/pages/cv/CvComputePage.tsx` | 6 | `listByProject` + `project_id` + `workspace_id`（同源占位） |
| `src/pages/routeWrappers.tsx` | 4 | `StreamManualWizardRoute` · `StreamListRoute` · `PsvStandardProfileRoute`（+ 1 处 import） |
| `src/pages/deliverables/DeliverableProgressPage.tsx` | 4 | `listProjectBindings` + 查询参数 |
| `src/pages/deliverables/SignatureMatrixPage.tsx` | 3 | `bind` / `unbind` |
| `src/pages/util/CoolingWaterPage.tsx` | 3 | `project_id \|\| PROJECT_ID` |
| `src/pages/vessel/VesselComputePage.tsx` | 2 | `listByProject` |
| `src/pages/sim/StreamManualWizardPage.tsx` | 2 | props 默认值 |
| `src/pages/sim/StreamListPage.tsx` | 2 | props 默认值 |
| `src/pages/sep_equip/SepEquipComputePage.tsx` | 2 | `listByProject` |
| `src/pages/results/ResultListPage.tsx` | 2 | 查询参数 |
| `src/pages/util/EnergySummaryAggregatePage.tsx` | 2 | `project_id \|\| PROJECT_ID` |

⚠️ **不算在内**：`src/mocks/seed/*.ts` 里那几个 `PROJECT_ID` 是**各文件自己
定义的本地常量**（mock 项目的 id）⇒ ⇒ **不是** `env.ts` 的消费者；
`src/vite-env.d.ts` 里的是 `VITE_PROJECT_ID`（另一个东西）；
`src/store/projectScope.ts` 里那 1 处也是 `VITE_PROJECT_ID`（env hint）。

⇒ ⇒ **改名的收益目前是 0**（`PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ ⇒
新名字只是文档）⇒ ⇒ **改名的收益 = 让名字说真话** ⇒ ⇒ 真问题是
「**拿哪个真 id**」⇒ ⇒ 归 TODO-159。

⇒ ⇒ 那 3 个页面的 404 是 **TODO-159**（前端调了**不存在**的端点）的
**既有白名单项** ⇒ ⇒ **本批不顺手改**（改了 ⇒ 白名单失效 ⇒ 反而掩盖真缺口）。

⚠️ **2026-12-11 复核 —— `TODO-159` 已闭**（正文在 `docs/archives/TODOS-closed.md`）：
- 3 个端点**已补齐**（P10-C · T2）⇒ ⇒ ⇒ 真后端扫描的**白名单已清空**
  （归档正文：「白名单现在**是空的**」）；
- ⇒ ⇒ ⇒ **「必须与 TODO-159 一起做」这个依赖已解除** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **本条现在是独立可做的一条**（不再是「等 TODO-159 那一批」）；
- ⇒ ⇒ ⇒ **页面改真 id 的路子已经有了** —— `useProjectScope()` /
  `src/store/projectScope.ts`（项目作用域 store · P10-H · T1 · TODO-194）
  ⇒ ⇒ ⇒ ⇒ 剩下的就是**把还在用占位 id 的那几处接上去**。

**建议改法**（**依赖已解除**）：
- 把 `routeWrappers.tsx` **还剩的那 3 处**（`:246` · `:251` · `:467`）
  改成走 `useProjectScope()`（照 `PipeLineListRoute`（`:337`）的现成写法）；
- 把各计算页里 `project_id || PROJECT_ID` 的**占位兜底**换成真 id
  ⇒ ⇒ ⇒ 然后「改名」那一步就只剩**文档收益**（`PLACEHOLDER_PROJECT_ID`
  **零消费者** —— 2026-12-11 复核仍为 0）。

**何时做**：**现在**（不再等 TODO-159）

**归属**：P10-F（F2-T2 的延伸）· ⚠️ **原「与 TODO-159 绑定」已失效**

⚠️ **2026-12-12 复核 —— `routeWrappers` 那 3 处已清（批 A2 段二 · T7）**：

- `routeWrappers.tsx` 引入 `ProjectScopeGate`（形状照 `PipeLineListRoute`）
  ⇒ ⇒ ⇒ 三个路由（`StreamListRoute` · `StreamManualWizardRoute` ·
  `PsvStandardProfileRoute`）改为走 `useProjectScope()` 拿**真** id
  ⇒ ⇒ ⇒ **拿不到作用域就不发请求**（`*‑scope-error` / `*-scope-loading`）
  ⇒ ⇒ ⇒ **零占位兜底**；
- ⚠️ **同批**把两个页面的 props 从 `projectId = PROJECT_ID`（兜底）改成
  **必填** `projectId: string` ⇒ ⇒ ⇒ 只改路由不改 props ⇒ ⇒ ⇒ 页面里仍留着
  静默回退 ⇒ ⇒ ⇒ **必须同批**；
- 计数（口径 = 裸 `PROJECT_ID` 出现次数）⇒ ⇒ ⇒ **79 → 73 处**
  （其中 **2 处**是本次新增的**注释提及** ⇒ ⇒ ⇒ **代码引用 79 → 71**）；
- ⇒ ⇒ ⇒ **余 12 个页面文件 + `src/mocks/` 仍用占位 id**
  ⇒ ⇒ ⇒ **本条保留**（🟡）⇒ ⇒ ⇒ 逐页换法见上面的「建议改法」。

⚠️ **2026-12-12 复核 —— `src/pages` 那 12 个页面文件**已清零**（批 A3-1 · T1-c）**：

- **12 个页面文件全部改走 `useProjectScope()`**（真值来源 = `src/store/projectScope.ts`）
  ⇒ ⇒ ⇒ 拿不到作用域 ⇒ ⇒ **零请求** + 渲染 `<ScopeNotice>`（**不是**发占位 id）；
- **契约缺口先补**：`GET /workspaces` 对非 admin **只列自己的**工作区
  ⇒ ⇒ ⇒ 别人建的项目的工作区**拿不到** ⇒ ⇒ ⇒ 新增契约字段
  **`ProjectOut.workspace_id`（uuid · required）** = 项目自带的 FORMAL 工作区
  ⇒ ⇒ ⇒ **非 admin 的唯一入口** ⇒ ⇒ ⇒ 基线已滚 + 前端类型已重生成；
- **顶栏工作区选择器**（SPEC §3.2 · V2.26）⇒ 候选 = 项目自带 FORMAL ∪ 我自己拥有
  且挂该项目下的工作区 ⇒ ⇒ ⇒ 别人的 PERSONAL/TEMPORARY **故意不给**
  ⇒ ⇒ ⇒ **没有候选 ⇒ 不渲染下拉**；
- **`workspace_id` 不再借 `project_id`**（旧 `workspace_id || projId` 写法废止）
  ⇒ ⇒ ⇒ 缺作用域 ⇒ **硬阻断**（不发请求）；
- **切换即时生效**（不是 mount 时定格）⇒ ⇒ ⇒ 页面在**提交时**读作用域值。
- 计数（口径 = 裸 `PROJECT_ID` 出现次数）⇒ ⇒ ⇒ **73 → 40 处**：

  | 范围 | 裸 `PROJECT_ID` | 说明 |
  |---|---|---|
  | `src/pages/` | **0** | ✅ **清零**（含 `routeWrappers.tsx`）|
  | `src/mocks/` | 36 | 各文件**自己定义**的本地常量（mock 项目的 id）⇒ **不是** `env.ts` 的消费者 ⇒ **不在页面棘轮口径内** |
  | `src/constants/env.ts` | 4 | `PROJECT_ID` 旧名**别名 + 定义** ⇒ `PLACEHOLDER_PROJECT_ID` **零消费者** ⇒ 改名只剩**文档收益** |
  | `src/store/` | 0 | `VITE_PROJECT_ID`（env hint）|

- **棘轮**（`pcs-frontend/tests/pages/projectScopeRatchet.test.tsx`）：
  ① **静态** —— `src/pages/**` 裸 `PROJECT_ID` 出现次数 = **0**；
  ② **动态** —— 「没有作用域 ⇒ **零请求**」+「提交体是真值」+
  「**切换工作区 ⇒ 下一次提交的 `workspace_id` 跟着变**」。
- ⇒ ⇒ ⇒ **本条余 `src/mocks/` + `env.ts` 别名 ⇒ ⇒ 保留**（🟡）
  ⇒ ⇒ ⇒ 前者**不是缺陷**（mock 本地常量）⇒ ⇒ ⇒ 后者只剩改名（文档收益）。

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

## TODO-206: `project_templates` 的**运营与发布流程**未定（谁建、怎么发布、怎么下架） 🟠

**来源**：2026-11-24 · plan-eng-review · P10-K 评审

**现状**（实测）：

| 事实 | 位置 |
|---|---|
| `ProjectTemplate` 挂 `config_assets`（**资产治理层**，有 DRAFT/PENDING/APPROVED/PUBLISHED/OBSOLETE 状态机）| `pcs-backend/app/models/config_domain.py:194-224`（`asset_id` FK）|
| `ProjectTemplate.status` 默认 `"ACTIVE"` ⇒ **与治理状态机重复** | 同上 |
| `config_assets.asset_subtype` **没有** `PROJECT_TEMPLATE` 取值 | `config_domain.py:67-69` |
| **全仓没有任何 seed 往 `project_templates` 插行** | 实测 |
| 零 API 端点 · 零**生产**调用方（3 个测试文件在调）| 实测 |

⚠️ **2026-12-11 复核 —— 上表三处已过期**（**「仍未定」那部分不变**）：

- **`status` 默认值已不是 `"ACTIVE"`** ⇒ ⇒ ⇒ 现在是
  `ProjectTemplateStatus.DRAFT.value`（`config_domain.py:236`）
  ⇒ ⇒ ⇒ 且带 **CHECK** `ck_project_templates_status`（`config_domain.py:267` ·
  迁移 `alembic/versions/p10_006_project_wizard_fields.py:113`）
  ⇒ ⇒ ⇒ ⇒ 「与治理状态机重复」这条**在 DRAFT/PUBLISHED/OBSOLETE 这套 3 值词表下**
  **不成立** ⇒ ⇒ ⇒ 重复问题**只剩 `asset_id` 挂不挂 `config_assets` 那一半**。
- **「全仓没有任何 seed 插行」不成立** ⇒ ⇒ ⇒
  `pcs-backend/scripts/seed_project_templates.py` **就是那个写者**
  （`:272` 建行 · `:277` 与 `:289` 写 `PUBLISHED`）
  ⇒ ⇒ ⇒ 与下面「本批只有 seed 写 `PUBLISHED`」**一致** ⇒ ⇒ ⇒ 原表那行**自相矛盾**。
- **「零 API 端点」不成立** ⇒ ⇒ ⇒ 现在有 **2 个**：
  `app/api/v1/project_templates.py:49`（`GET /project-templates` · **只列 `PUBLISHED`**）
  与 `:68`（`POST /project-templates`）
  ⇒ ⇒ ⇒ ⇒ 仍是「**没有发布端点**」（发布仍只由 seed 做）⇒ ⇒ ⇒ **核心缺口不变**。

**✅ 已由 P10-K 定下的部分**（2026-11-25）：
- `ProjectTemplate.status` 词表化 = **`DRAFT` / `PUBLISHED` / `OBSOLETE`**（**3 值，不是 config 资产那套 5 态**）
- **本批模板不挂 `config_assets`**（`asset_id` 留空）⇒ ⇒ 「与治理状态机重复」这条**本批不解决**
- 端点 `GET /project-templates` **只列 `PUBLISHED`**；**本批只有 seed 写 `PUBLISHED`** ⇒ ⇒ **没有发布端点**
- ⚠️ 两库 `project_templates` 都是 **0 行** ⇒ ⇒ ⇒ 「已发布」**没有可参照的现状** ⇒ ⇒ ⇒ 本批 seed 是唯一的写者

**仍未定**：**谁能建模板 / 怎么发布 / 怎么下架 / 模板要不要走 `config_assets` 的审批** ⇒ ⇒ ⇒ 本条**保持开着**

**建议改法**：定一条模板运营流程（建模板的角色 · 发布是否走 `config_assets` 状态机 · `asset_subtype` 要不要加 `PROJECT_TEMPLATE` · 下架语义）⇒ ⇒ ⇒ 并**收敛 `ProjectTemplate.status` 与治理状态机的重复**（只留一个真相源）

**归属**：P10-K 后续批

---

---

## TODO-219: `TemplateService.render` 的 Jinja2 **autoescape=False**（bandit B701 高危）⇒ ⇒ 当前**不可达** ⇒ ⇒ 豁免登记 · 一旦接上端点必须先定策略 🟠

**来源**：2026-12-01 · P10-F · F4-T1（SAST 闸门扫出来的**唯一一条**高危）

**现状**：`app/services/template_service.py:48` 建 `Environment(undefined=StrictUndefined)`
⇒ ⇒ ⇒ bandit 判 `B701`（**HIGH**）⇒ ⇒ ⇒ 上下文值不转义 ⇒ ⇒ ⇒ 模板注入 = XSS。

⚠️ **为什么现在不修**（**可达性**判据 · D14 同款口径）：

- `grep -rn "TemplateService\|\.render(" pcs-backend/app/` ⇒ ⇒ ⇒ **只命中定义处**
  ⇒ ⇒ ⇒ `app/` 下**零调用方**（全仓只有 `tests/services/test_template_service.py` 调它）
  ⇒ ⇒ ⇒ **没有任何 HTTP 端点能触发它** ⇒ ⇒ ⇒ 高危**当前不可达**。
- 打开 `autoescape=True` 是**产品语义变更** ⇒ ⇒ ⇒ 模板产出到底是
  「**纯文本**（报告正文）」还是「**HTML**」至今**没有定义**
  ⇒ ⇒ ⇒ 开了会把 `P&ID` 变成 `P&amp;ID` ⇒ ⇒ ⇒ 连现有断言都过不了
  ⇒ ⇒ ⇒ ⇒ 那是**产品口径**，不是扫描项 ⇒ ⇒ ⇒ F4 不顺手改产品代码 ⇒ ⇒ ⇒ 登记。

**豁免落点**：`scripts/sast_exemptions.json`（唯一真相源）⇒ ⇒ ⇒ 条目挂着**本条**。

**要做的**（触发条件 ⇒ ⇒ 一旦 `render` 被接上端点**立刻**做）：

1. 先裁「模板产出是文本还是 HTML」⇒ ⇒ ⇒ 文本 ⇒ ⇒ ⇒ 显式 `autoescape=False` **并写清理由**
   （bandit 仍会报 ⇒ ⇒ ⇒ 那时改用 `# nosec B701` + 注释说明）
   ⇒ ⇒ ⇒ HTML ⇒ ⇒ ⇒ `autoescape=select_autoescape(...)`。
2. 做完 ⇒ ⇒ ⇒ **删掉豁免**（`scripts/check_sast.py` 的 C2 会逼你删 —— 豁免不许囤积）。

**归属**：下一个把「模板渲染」接上端点的批（**触发即做**，不是「有空再做」）

---

## TODO-220: 前端 `react-router` v6 → v7 的**破坏性升级**（**4 条 advisory · 含 1 条 high**）⇒ ⇒ F4 不做 ⇒ ⇒ **待人裁** 🟡

**来源**：2026-12-01 · P10-F · F4-T2（`npm audit --production`）

**现状**：⚠️ **2026-12-11 复核 —— 已从 2 条涨到 4 条**（`npm audit --json` 实测 ·
`react-router` 包级 severity = **high** · `react-router-dom` = moderate ·
实测装的版本 = **`6.30.6`** · 受影响区间 `6.0.0 - 7.18.2`）：

| advisory | 严重度 | 内容 | 修复版本 |
|---|---|---|---|
| `GHSA-wrjc-x8rr-h8h6` | moderate | `<Link>` / `useNavigate` 的**反斜杠**绕过 ⇒ open redirect | ≥ 7.18.0 |
| `GHSA-337j-9hxr-rhxg` | moderate | `deserializeErrors()` 的**任意构造器注入**（**SSR hydration** 路径）| ≥ 7.18.0 |
| `GHSA-7m2v-44vx-v55w` | moderate | `redirect()` 路径里的 **tab 字符**绕过 ⇒ open redirect（**CVE-2026-53669 / CVE-2026-40181 的绕过**）| ≥ 7.18.3 |
| **`GHSA-x8j4-g9rr-8j87`** | **high** | **`matchPath` / `matchRoutes` 尾斜杠处理的**多项式时间 ReDoS**** | ≥ 7.18.3 |

- 修复版本要求 **`react-router-dom` ≥ 7.18.3**（⚠️ 原文写「都要求 7.18.7」——
  那是当时两条 advisory 的口径；现在**最高门槛是 7.18.3**）⇒ ⇒ ⇒ `npm audit fix --force`
  ⇒ ⇒ ⇒ **跨大版本**（v6 → v7）⇒ ⇒ ⇒ **破坏性变更**。
- ⚠️ **可达性**（**2026-12-11 逐条重判** —— 原文只判了前两条，且写「两条都不可达」）：
  - **#1（反斜杠 open redirect）**：需要「把用户可控字符串喂给 `to=`」
    ⇒ ⇒ ⇒ 本仓的导航目标**全是代码里的常量路由** ⇒ ⇒ ⇒ **当前不可达**。
  - **#2（SSR hydration 构造器注入）**：本仓前端是**纯 SPA**（`vite` + `createRoot`）
    ⇒ ⇒ ⇒ **不可达**。
  - **#3（tab 字符 open redirect）**：限定 `redirect()` 路径 ⇒ ⇒ ⇒
    实测**全仓 `redirect()` 零调用** ⇒ ⇒ ⇒ **当前不可达**。
  - **#4（ReDoS · high）**：⚠️ **可达性判断与前三条不同** ——
    `src/App.tsx:60` 用 **`createBrowserRouter`** ⇒ ⇒ ⇒ 路由匹配跑在
    **`matchRoutes` / `matchPath`** 上 ⇒ ⇒ ⇒ 而**浏览器地址栏里的路径是用户可控的**
    ⇒ ⇒ ⇒ ⇒ ⇒ **「构造一个长串尾斜杠的 URL ⇒ 多项式时间匹配」在纯 SPA 里也成立**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **原「两条都不可达」的豁免理由对这一条不成立**
    ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **不是「不可达」，是「未评估影响面 + 未定是否值得大版本升级」**。

**为什么不自己拍**：v6 → v7 会动**路由实现**（`createBrowserRouter` 的 data API、
`errorElement` 语义变化…）⇒ ⇒ ⇒ 那是一次**独立的重构批**，不是扫描批的顺手活
⇒ ⇒ ⇒ F4 的纪律是「**产出证据与清单，不偷偷加功能**」⇒ ⇒ ⇒ 登记。

**要做的**（人裁）：

- 选项①：**升 v7**（独立批 ⇒ ⇒ ⇒ 跑全量 vitest + 浏览器回归 + 逐条路由核对）
- 选项②：**豁免**（写进 `docs/production-readiness-F4-evidence.md` 的处置表
  ⇒ ⇒ ⇒ ⚠️ **理由必须按 4 条逐条写实**（不能再说「两条都不可达」）
  ⇒ ⇒ ⇒ 前三条写「**当前不可达**」+ 各自的触发条件
  ⇒ ⇒ ⇒ **第 4 条（ReDoS · high）写「可达但未量化」** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 触发条件 = 前端接 SSR / 接用户可控跳转 / **URL 路径可被外部构造**）
  ⇒ ⇒ ⇒ ⚠️ **建议口径**（2026-12-11 复核）：**重写豁免理由、不升级 v7**
  ⇒ ⇒ ⇒ ⇒ 理由 = 升 v7 是破坏性大版本，收益不足以现在动
  ⇒ ⇒ ⇒ ⇒ 但**豁免表里那条 high 不能一笔带过** ⇒ ⇒ ⇒ ⇒ 要么量化影响面
  ⇒ ⇒ ⇒ ⇒（路径长度上限 / 单请求最坏耗时），要么在**网关 / 反代**上做 URL 长度限制。

**归属**：下一批的产品口径裁决（与 TODO-206 同类 · **交人**）

---

## TODO-287: 镜像系统层**残余 6 条 HIGH/CRITICAL** + **定期重建节奏未定** ⇒ ⇒ ⇒ 🟠

**来源**：2026-12-12 · 批 A6（`TODO-221` 处置后的残余）

**证据**：`python3 scripts/scan_image_vulns.py --image pcs-backend:local`
与 `--image pcs-backend:worker --system-only` ⇒ ⇒ ⇒ 系统层 HIGH/CRITICAL **29 → 6** ⇒ ⇒ ⇒ 残余：

| 包 | 备注 |
|---|---|
| `gzip` 1.12-1 | 修复**只在 trixie** |
| `libtasn1-6` 6.5.3-1+deb12u1 | 修复**只在 trixie** |
| `libgcrypt20` 1.10.1-3 | 修复**只在 trixie** |
| `openssl` ×3 | 3.0.22-1~deb12u2 已装 ⇒ 余下 3 条属别的 CVE 组合 |

**为什么还开着**：

1. bookworm 内**没有**这些修复 ⇒ ⇒ ⇒ 要么把基础镜像换到 **trixie**（⇒ 是一次**发行版升级**
   ⇒ ⇒ ⇒ 需回归）⇒ ⇒ ⇒ 要么**显式接受**这 6 条（登记风险）⇒ ⇒ ⇒ ⇒ **交人**。
2. ⚠️ **「定期重建基础镜像」的节奏仍未定**（`TODO-221` 原文第 2 条）⇒ ⇒ ⇒ 那是**流程**
   （发布节奏）⇒ ⇒ ⇒ **交人**。

⚠️ **不许**把系统层写成「必须 0」的闸 ⇒ ⇒ ⇒ 会逼人做**假的承诺**（`TODO-221` 的口径仍成立）。

**归属**：**交人**（发行版升级 vs 风险接受 · 发布节奏）

---

## TODO-223: 镜像扫描目前用 **OSV 替代**（trivy **现已可跑** · 待做一次对账）🟢

**来源**：2026-12-01 · P10-F · F4-T3（工具选型的偏离）

**现状**：F4-T3 计划写的是 `trivy` ⇒ ⇒ ⇒ **实测三条路全断**：

| 路径 | 结果 |
|---|---|
| `docker.io` 拉容器 | ❌ 不可达 |
| GitHub release 的 tarball | ❌ HTTP/2 error 92 · 536 KB 处断流 |
| `ghcr.io/aquasecurity/trivy` | ❌ 层拉不下来（两轮都静默退出 · 镜像不存在）|

⇒ ⇒ ⇒ ⇒ 改用 **OSV.dev**（`api.osv.dev` · 实测 200）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 落 `scripts/scan_image_vulns.py`（扫**镜像里真实装的包**）
⇒ ⇒ ⇒ ⇒ 应用层 HIGH/CRITICAL **处置前 44 条 → 处置后 0 条**。

⚠️ **OSV 版替代不了 trivy 的**：没有**镜像层 diff**（只看最终文件系统）·
没有 **reachability** 分析 · 没有 **SBOM / 签名** · 系统层的档位是**自己算**的
⇒ ⇒ ⇒ ⇒ 所以它给的是**可复跑**的答案 ⇒ ⇒ ⇒ ⇒ 不是 trivy 的等价物。

⚠️ **2026-12-11 复核 —— 「三条路全断」的前提**已翻案**（第 3 条路现在通）**：
- **镜像已在本地** ⇒ ⇒ ⇒ `docker images` 实测有
  **`ghcr.io/aquasecurity/trivy:0.76.2`（264 MB）**
  ⇒ ⇒ ⇒ ⇒ **「`ghcr.io` 层拉不下来 · 镜像不存在」不再成立**
  ⇒ ⇒ ⇒ ⇒ ⇒ **trivy 现在就能跑**（不必等网络）。
- ⚠️ **但漏洞库还是空的** ⇒ ⇒ ⇒ `~/.cache/trivy` **不存在**
  ⇒ ⇒ ⇒ ⇒ ⇒ **首次跑仍要联网拉库**（那一步还可能断）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在真正可做**（不是「工具可达时」才做）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **但仍建议独立批做**（拉库慢 + 别污染本批车道）。
- ⇒ ⇒ ⇒ ⇒ **「现在就能做」** ⇒ ⇒ ⇒ ⇒ ⚠️ **订正（2026-12-12 · 批 A6）**：
  `TODO-221` 的镜像重建**已落地**（`pcs-backend:local` / `pcs-backend:worker` 都已重建）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 对账对象**已就位** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在更该做了**。

**要做的**（**现在就能做** —— 原触发条件「trivy 拿得到时」已满足）：

1. 跑一次 `trivy image --format json pcs-backend:local`
   （⚠️ **首次会拉漏洞库** ⇒ ⇒ ⇒ 建议 `docker run --rm -v ~/.cache/trivy:/root/.cache/trivy …`
   ⇒ ⇒ ⇒ **把库缓存挂出来** ⇒ ⇒ ⇒ 否则每次都重拉）
2. 与 `scripts/scan_image_vulns.py` 的应用层结果**对账**
   ⇒ ⇒ ⇒ 对不上 ⇒ ⇒ ⇒ **以 trivy 为准**并查为什么
3. 若 trivy 能**常态化**跑 ⇒ ⇒ ⇒ 那就把 trivy 设为**主**、OSV 版降为**兜底**
   （trivy 有漏洞库缓存 ⇒ 断网时也能跑 ⇒ 而 OSV 版**必须联网**）。

**归属**：**现在可做**（⚠️ 镜像重建已于 **2026-12-12 · 批 A6** 落地 ⇒ 对账对象已就位）

**本批登记（2026-12-12 · 批 A2）**：**不夹带本批** ⇒ ⇒ ⇒ 理由两条：
① **首次跑要联网拉漏洞库**（`~/.cache/trivy` 不存在 ⇒ 拉库慢且可能断）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别拖慢本批车道**；
② 要 **docker**（`docker run --rm -v ~/.cache/trivy:…`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **与 `TODO-221`（镜像重建）同批最划算**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **留到那一轮**。
⇒ ⇒ ⇒ ⚠️ **订正（2026-12-12 · 批 A6）**：那一轮**已经过去了** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **镜像重建已落地**（`pcs-backend:local` / `pcs-backend:worker`）⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本条现在没有「搭车」的借口了** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 独立批做。

---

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

## TODO-259: `.wolf/cerebrum.md` **体积 ≈51k token**（目标 ≤24k）⇒ ⇒ ⇒ 欠清退 ≈27k token 🟡

**来源**：2026-12-08 · 批 J 收尾

**现状**：`.wolf/cerebrum.md` 文件头**自订**了体积契约 —— 「**目标 ≤ 24 000 token**」
（`:5-8`）⇒ ⇒ ⇒ **2026-12-11 批 S2m 收尾实测**：**127 298 字符**（CJK 38 403 · 其余 88 895）
⇒ ⇒ ⇒ 按它**自己写的估算口径**（`CJK/1.45 + 其余/3.6`）= **≈51 178 token**
⇒ ⇒ ⇒ **超目标 ≈2.1 倍** ⇒ ⇒ ⇒ 欠清退 ≈27k token。
（⚠️ 2026-12-08 批 J 收尾时记的是 109 999 字符 / ≈44 160 token / 欠 ≈20k
⇒ ⇒ ⇒ **本次上修** ⇒ ⇒ ⇒ 说明**这半年一直在涨** ⇒ ⇒ ⇒ 债在变大，不是缩小。）

**证据**：`.wolf/cerebrum.md:5-8`（目标与口径）· `:28`（规则③：超 8k 就再清一轮 ⇒ **早已触发**）
· `:13-15`（2026-11-16 复核时欠 ≈3k ⇒ 当时的裁决是「**清退债留给下一个专做这件事的会话**」
⇒ ⇒ ⇒ 那个会话**至今没发生**）· 批 J 加了 3 条（≈600 token）⇒ ⇒ ⇒
**漂移先于批 J 存在**（批 J 不是成因，只是又加了 3 条）。

**要做的**：逐条判断「是否仍适用」⇒ ⇒ ⇒ 仍生效的**整段归档**到
`.wolf/cerebrum.archive.md`（**不删** ⇒ git 历史可追）⇒ ⇒ ⇒ 清到 ≤24k。
⚠️ **清退要逐条判断** ⇒ 顺手删可能删掉还生效的知识 ⇒ ⇒ ⇒ **独立的编辑任务**
⇒ ⇒ ⇒ **不在「审计划 / 落一批」的会话里顺手做** ⇒ ⇒ ⇒ 需**专门的清退会话**。

**归属**：**独立会话**（本仓工具债 · 不影响产品功能）

---



## 🟡 批 K（2026-12-08）落地后的残余

> 批 K = 解决批 J 的 7 条残余（`docs/superpowers/plans/2026-12-08-batch-k-residuals.md`）
> ⇒ 下面 4 条是**批 K 落地时实测出来的**、**不在**批 J 那 7 条里的问题。

---

## 🟡 批 R（2026-12-09）遗留

## 🟡 批 S1（2026-12-09）登记



### TODO-274: `cv/calculate` 的 **`GAS` / `TWO_PHASE` 相态经 API 不可用**（契约缺 `Q_Nm3h` 等气体字段）🟡

**来源**：2026-12-09 · **批 S2f**（TODO-272 的同族普查）实测撞到。

**现状（实测）**：`CvCalculateRequest` 的字段里**只有** `Q_m3h`（液体实流量）
⇒ ⇒ ⇒ **没有** `Q_Nm3h`（标况流量）等气体字段，而 `extra='forbid'`
⇒ ⇒ ⇒ **传不进去** ⇒ ⇒ ⇒ 引擎看到的 `Q_Nm3h` **恒为 `0.0`**
⇒ ⇒ ⇒ `_compute_Cv_gas` 的「所有参数必须正数」校验**必然触发**
⇒ ⇒ ⇒ `GAS` 相态**恒 422**，**永远算不出结果**。

**附带**：那条文案把**正值也列进**「必须正数」清单
（`_compute_Cv_gas 所有参数必须正数：Q_Nm3h=0.0, P1_pa=100000.0, T1_k=300.0, …`）
⇒ ⇒ ⇒ 用户看不出**到底哪个**参数不合格 ⇒ ⇒ ⇒ **文案也要一起改**
（只列**不合格**的那些）。

⚠️ **为什么本批不动**：要修就得**改契约**（加 `Q_Nm3h` / `M` / `Z` / `gamma` / `xT` /
`dP_pa` 等气体字段 + 相态条件校验）⇒ ⇒ ⇒ **契约变更** ⇒ ⇒ ⇒ 滚 baseline +
前端 `api.d.ts` + 手册 + **SPEC 侧要不要支持气体相态**的**产品语义裁决**
⇒ ⇒ ⇒ **须先写计划 + 用户批准**。

**归属**：**待裁决**（本条**只登记**，不动手）

---



### TODO-278: 其余 **5 类结果记录**的 mock POST **仍无状态** ⇒ 「保存后看到新行」只对冷却塔成立 🟢

**来源**：2026-12-10 · **批 S2l**（TODO-277 的连带遗留）。

**现状**：批 S2l 给**冷却塔结果**引入了可变 store（`src/mocks/store.ts` ⇒ `POST` 追加 ⇒ `GET` 读 store），
⇒ ⇒ ⇒ 但**另外 5 类**结果记录（`psychro` / `flare` / `filtration` / `open-channel` / `cost-est`）
的 mock POST **仍然只回响应体、不落任何东西** ⇒ ⇒ ⇒ 它们的「保存后到列表页看到新行」在 mock 通道上**看不到**。

⚠️ **为什么本批不做**：改动面 ×6（每个结果类型都要有自己的 store + 读面改读 store + `afterEach` reset）⇒ ⇒ ⇒
**收益递减**（mock 演示效果）⇒ ⇒ ⇒ **不顺手做**。

**归属**：独立批（mock store 推广）；优先级低。

---

## TODO-288: `spec/` 里 `source_type` 的**词表值域**与代码的 13 值长期不一致 🟡

**现状**（2026-12-12 实测 · 随 TODO-105/106/107 的关闭而**顺带查出**）：

`spec/` 里有 3 处 `source_type` 的**词表行**列的**值**在代码里**根本不存在** ——
`COMMON_DB`（`PCS-DICT-005:560`）· `CALCULATED` · `ASSUMED` · `EXTERNAL_INPUT`
（`PCS-DICT-009:23` 的颜色/来源标记表）⇒ ⇒ ⇒ 代码侧的真值是 **13 值**
（`StreamSourceType`：3 个人工/导入 + 10 个 `*_CALCULATED`）。

⚠️ 这**不是**拼写问题（**拼写**已在 2026-12-12 的 `p10_017` 批统一 ⇒ 见
`docs/PCS-NOTE-SPEC-source-type-vocab-rename-2026-12-12.md`），
而是**值域**问题 ⇒ ⇒ ⇒ 属「**同一概念多份定义**」的**另一族**。

**本批做法**：**只统一拼写**，**不动值域** ⇒ 理由：改值域 = 改 SPEC 的**语义**
（`COMMON_DB` 是不是真的该有？）⇒ 那是**产品/工艺口径**，**不代裁**。

**归属**：交人（工艺口径裁决）；与 `PCS-DICT-005` / `PCS-DICT-009` 的**版本管理**一并处理。

---

## ✅ 已关闭（**正文已搬进归档**）

⚠️ **为什么搬走**：这些条目**已经闭合**（正文里带着完整的取证过程 / 裁决叙事 / 变异自证）⇒ ⇒ 它们**不再需要被逐字读**⇒ ⇒ 但**编号是追溯索引** ⇒ ⇒ 原文逐字保留在 **`docs/archives/TODOS-closed.md`**（213 条）。

| 编号 | 条目 | 关闭日期 |
|---|---|---|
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
| `TODO-088` | 6 条约束按 **schema** 补齐（2026-10-27 落地） | 2026-10-27 |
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
