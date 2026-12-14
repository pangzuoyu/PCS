# C4 裁决单（2026-12-13）—— **只提问 · 不代填 · 不产代码**（✅ **已裁决 · 2026-12-14**）

> **性质**：这是给**人**看的提问清单。每条一行：**背景 · 可选项 · 影响面 · 需要你给的输入**。
> ⚠️ **本单不填答案**（代填 = 编造 ⇒ 台账对 `226` 明写「不代填」）⇒
> 「你的裁决」一栏**故意留空** ⇒ 请直接写在那一栏，或在文档末尾追加「裁决记录」段。
> ⇒ ⇒ ⇒ **回完另开一批**（本单本身不产生任何代码改动）。

> ✅ **2026-12-14：人已裁决**（18 项）⇒ 裁决记录见**文末「裁决记录」表**（逐条附「错则代价」）
> ⇒ ⇒ ⇒ 落地**另开一批**（本单**仍然不产生任何代码改动**）。
> ⇒ ⇒ ⇒ 清理计划收尾时另有的**六条开条目**口径裁决（`TODO-295` · `291` #8/#9/#10 · `294` · `296`）
> ⇒ ⇒ ⇒ 记在 `docs/ce-decisions/2026-12-14-open-item-rulings.md`。

> **事实来源**：`docs/ce-decisions/2026-12-13-c4-fact-dossier.md`（**只给事实**，15 节 + 2 附录 · 采集时点 2026-12-13 · HEAD `311d12b0`）。
> 本单只做**压缩与提问**；每个「背景 / 影响面」的**可核对出处**（文件:行号）都在底稿里 ⇒ 底稿是本单的证据底座。

---

## 一览（一条一行）

| # | 条目 | 要人裁什么（背景） | 可选项 | 影响面 | 需要你给的输入 |
|---|---|---|---|---|---|
| 1 | `220` | react-router **v6.30.6** · 4 条 advisory（**1 high = ReDoS**）⇒ 前 3 条**实测不可达**、第 4 条**可达但未量化** | **A** 升 v7（破坏性）· **B** 豁免 + 登记（high 那条写「可达但未量化」）· **C** 只做影响面量化（测最坏匹配耗时 / 网关加 URL 长度上限） | `package.json` + 锁文件 · `App.tsx` 55 条路由 · 8 个用导航的页面 · 批末浏览器回归 · `docs/production-readiness-F4-evidence.md` 处置表 | 升级**时间窗**（有无冻结期）· 有无**网关/反代**可加 URL 长度限制（决定 C 可行）· 有无外部可控跳转入口 |
| 2 | `219` | `TemplateService` 用 Jinja2 默认 `autoescape=False` ⇒ bandit **B701(HIGH)**；**HTTP 路径上不可达**（只在 3 个测试文件里实例化） | **A** 纯文本（显式 `autoescape=False` + `# nosec B701` ⇒ **必须同步删 `sast_exemptions.json` 那条豁免**，否则 `check_sast.py` C2 红）· **B** HTML（开 autoescape ⇒ 现有断言 `P&ID`→`P&amp;ID` 会红）· **C** 按产物分型 | `template_service.py` · 其测试 · `scripts/sast_exemptions.json`（**唯一真相源**）· `check_sast.py` 的 C2/C4 判据连带 | **模板产物的真实消费方式**（前端是否当 HTML 渲染）· 模板文件里是否有**故意的 HTML 片段** |
| 3 | `147` | `embedding_vector` 现在是 **JSONB**；compose 用 `postgres:18-alpine` **不带 vector**；仓内零 embedding 调用 | **A** 继续不装（维持现状 · 2026-12-11 已裁）· **B** 只装扩展、列仍 JSONB · **C** 装扩展 + 改列类型 + 定维度 | `docker-compose.yml` 两处 · `models/system.py:183` · 新迁移 · `docs/RUNBOOK.md` §3.3 · 部署拓扑 | **维度数值**（只能由将来真用的 embedding 模型定）· 是否已有 **GPU / Ollama / vLLM** 设施（依赖 `P10-OPEN-001`） |
| 4 | `150` | 5 个 AI 端点**零角色闸**（只有认证 + 出口守卫）⇒ 契约里**没有 403**；仓内**三份角色词表**未收敛（7 / 6 / ADR-0050 8 行含 `DATA_ADMIN`）；ADR-0050 仍是 **proposed** | **A** 复用全局 `ALLOWED_ROLES`（实际不拦）· **B** 全局角色子集（新增常量）· **C** 项目角色 + 项目授权（端点签名要变）· **D** 与 ADR-0050 能力位对齐（串行） | `ai/routes.py` 5 端点 + `_AI_501` 契约表 · `config.py` 常量 · OpenAPI + 前端 `api.d.ts` 滚基线 · SPEC §3.2.1(1.1) | **AI 能力挂哪个角色** · **是否按项目隔离** · ADR-0050 的评审/落地时序 |
| 5 | `206` | `project_templates` 只有 **3 态**（DRAFT/PUBLISHED/OBSOLETE）· **无发布端点**（唯一写 PUBLISHED 的是 seed）· 两库 0 行 | **A** 模板独立运营（补建/发布/下架端点 + 角色闸）· **B** 挂 config 资产（复用 5 态机）· **C** 继续只由 seed 写（不可审计）· **D** 下架语义（OBSOLETE / 软删 / 从 GET 排除） | `models/config_domain.py` · `api/v1/project_templates.py` · `api/v1/config.py` · `seed_project_templates.py` · OpenAPI + `api.d.ts` · 迁移 | **谁建 / 谁发布 / 谁审**（仓内两个先例并存：`SYSTEM_ADMIN` vs `PROCESS_CONTROLLER`/`SYSTEM_ADMIN`）· **要不要走审批** · **下架后已应用模板的项目怎么办** |
| 6 | `224` | 备份只有**一条手动命令**；全仓无 cron/systemd/备份服务；RTO 实测 7 秒达标、**RPO 无界** | **A** 宿主 cron · **B** systemd timer · **C** compose 加 `backup` 服务（worker 镜像**没有 `pg_dump`**）· **D** WAL 归档 + 周期全量（按 SPEC `P10-OPEN-004`）· **E** 维持现状 | `docker-compose.yml` · `backup_restore_drill.py` · `RUNBOOK.md` · `deploy-prerequisites.md` ⓪ · Postgres 配置（D） | **备份存哪**（本机 / 异机 / 对象存储）· 有无**能跑 cron/systemd 的宿主** · 要不要 **PITR** · 保留份数/天数 |
| 7 | `225` | compose 只有 **Prometheus + Grafana**，`prometheus.yml` **无 `alerting:` 段** ⇒ 告警只落面板；admin-api 关 ⇒ **静默路径也不存在** | **A** 装 Alertmanager（一次解决静默+升级）· **B** 只开 `--web.enable-admin-api`（能静默，但**仍无升级** + 暴露 TSDB 删除面）· **C** 维持现状（SPEC 第 6 条验收不达成）· **D** 装 Alertmanager 但先不配接收器 | `docker-compose.yml` · `deploy/prometheus/prometheus.yml` · 新 `alertmanager.yml` · `rules.test.yml` · `RUNBOOK.md` · 发布清单 | **告警外发通道**（SMTP/webhook/IM）与凭据（`P10-OPEN-003` 待确认）· **告警接收人角色**（`P10-OPEN-005` 待确认 · 与 `226` 耦合）· 是否有外部监控平台接管 |
| 8 | `226` | 发布清单 §四「应急联系人」8 行模板**全空** | **A** 只填角色（名字后补）· **B** 全表填实名 · **C** ①②③⑤ 先填 + ④（备份/告警接收人）标注「待 `224`/`225` 落地」 | `docs/release-checklist.md` §四（**唯一落点**）· `production-readiness-F5-evidence.md` · 清单里的 ❌ 标记 | **真实姓名 + 联系方式**（**不许代填**）· 响应时限是否照模板（15/30/60 min）· **Go/No-Go 签字人** |
| 9 | `287` | 镜像系统层残余 **6 条 HIGH/CRITICAL**（gzip / libtasn1-6 / libgcrypt20 · openssl×3）⇒ 其中 3 条**修复只在 trixie**；系统层**没有「=0」的闸** ⚠️ **2026-12-14 口径订正**：这「6 条」是 **OSV 口径** ⇒ ⇒ ⇒ **trivy 口径 = 71 条发现 / 25 个 CVE / 15 个包**（krb5 家族 56 条 OSV 一条都没有 ⇒ **OSV 不是全量口径**）⇒ ⇒ ⇒ **裁的时候请按 trivy 口径** | **A** 换发行版到 trixie（改两个 Dockerfile + 重解 digest + 全量回归）· **B** 显式接受（**零代码**，登记在证据文档）· **C** 接受 + 定**定期重建节奏**（人工 · 仓内无 CI）· **D** 接受 + 换镜像变体（不换发行版） | `Dockerfile` · `Dockerfile.worker` · `scripts/check_base_image_pin.py`（期望 digest + 「同一 digest」判据）· `docker-compose.yml` · 证据文档 · `RUNBOOK.md` | **重建节奏** · 单人开发下**能否承担发行版升级的回归** · trixie 上依赖可用性（需实测） |
| 10 | `148` | 机制 **100% 已落地**（`core/ai_cidr.py` + 每次请求的 `_ai_egress_guard`）；`.env.example` 那行是 **RFC1918 示例值** | **A** 沿用示例值（= 私有网随便发）· **B** 填真实内网网段（IT 给）· **C** 填更窄的清单（只填 AI 服务所在网段） | `.env.example` · `deploy-prerequisites.md`「附 · AI 内网出口配置」· **每环境**部署 env | **真实内网网段**（IT 提供 · `P10-OPEN-010` 待确认）· AI 服务将部署在哪个网段 |
| 11 | `026` | 13 个结果类里**只有 `CoolingTowerResult`** 有 `data_sheet_json` ⇒ **12 个**待做；SPEC 原清单是 **9 表**（⇒ 剩 8 表）⇒ **两个集合不是同一个** | **A** 按 SPEC 做完 8 表 · **B** 按仓内 12 类全做（**超 SPEC** ⇒ 需 SPEC 修订登记）· **C** 先只做「平铺字段」子集（不加 JSONB）· **D** 按模块开发顺带（⇒ 当前无排期 = 不落地） | `models/calc.py` · `alembic/versions/`（多次迁移）· `PCS-DICT-007-SUP-*`（JSON 结构来源）· 前端 `api.d.ts` · 裸字段基线 | **哪些模块现在就要用**（无查询需求 ⇒ 展开即无用债）· **平铺字段 vs JSONB**（可查询 vs 保结构）· 各模块 JSON 结构**是否已在 SUP 文档定义** |
| 12 | `040` | 前端 232 行**手写 SVG**、无 reactflow/dagre/elkjs、校验是 **mock**（只查孤立点+重复 tag）⇒ 但**后端已有** `validate_topology` + 环路检测 + Hardy-Cross 求解器（只有 `POST /solve`，模型只有 input/output_json） | **A** 只做前端图形层（reactflow + dagre + 环路高亮）· **B** 图形层 + 拓扑持久化端点（前后端同批 · 需迁移）· **C** 先只对齐契约（定拓扑 JSON 形状 · 三容器落地）· **D** 维持现状 | `package.json` + 锁文件 · `PipeNetTopologyPage.tsx` · `types/pipeNet.ts` → `api.d.ts` · `api/v1/pipe_net.py` · `models/calc.py` · SPEC 两份 | **「完整版」含哪些**（图形编辑 / 持久化 / 求解器前端化）· **拓扑 JSON 的权威形状**（SPEC 三容器 vs 仓里两容器）· 是否有真实管网项目要用 |
| 13 | `238` | `propagate_to_equipment` 只处理 PIPING，而 `_MODULE_DISPATCH` 8 模块**不含 PIPING** ⇒ **恒返回 0**；cron 只调 `scan_stale`（只扫 PipingResult）**不调传播**；`scan_attempts` **无调用方** ⇒ 「失败 3 次 ⇒ NEED_RECALC」永不触发 | **A** 扩展传播到 8 个模块（`_MODULE_DISPATCH` 提成共享真相源）· **B** 设备行当**独立记录**走 CIA · **C** 混合（逐模块裁决）· 附属：`scan_attempts` 存哪 / `auto_sync_enabled`（零消费）接线还是废弃 | `cia_engine.py` · `equip_list/source_resolver.py` · `workers/cia_tasks.py` · `change_impact.py:323` · `models/equipment.py` · 前端「同步中」标记语义 | **联动范围**（产品语义）· **设备行是「派生」还是「独立事实」**（决定 A/B）· `scan_attempts` 的**持久化位置** |
| 14 | `240` | ADR-0025（accepted）要求「发布时等扫描完成或显式声明窗口期」；但**设备一览表侧无发布端点** ⇒ **闸无处可挂**（与 `238` 强耦合） | **A** 等 `238` 修完再做（顺序 238→240）· **B** 只在发布清单加一条**人工声明**（零代码）· **C** 新增发布端点并挂闸（范围可能显著超出）· **D** 改 SPEC-P1 §3.2.5 的口径（若已漂移） | `api/v1/equip_list.py`（若加端点）· 交付物发布链 · `release-checklist.md` · `go-no-go-template.md` · ADR-0025 符合性 | **「设备一览表发布」在仓里的确切机制**（走交付物？走导出？）· **窗口期长度**与**批准人** · `238` 的联动范围裁决（前置） |
| 15 | `286` | 三个函数现居 `api/v1/_rbac_audit.py`（159 行）⇒ 全是 I/O ⇒ 不属 `core`；层图**七层 · 例外清单为空**；**workers 与 api 平级 ⇒ worker 不能 import api** | **A** 现在下沉到 `services`（零层图改动 · 零行为变化 · 但**为一个不存在的消费者建层**）· **B** 维持现状（等真需要再搬）· **C** 现在下沉且给 worker 接上 | `_rbac_audit.py` → `services/rbac_audit.py` · `_exception_handlers.py`（注册处一起搬）· `tests/test_rbac_audit.py`（import 路径）· 层图**不变** | **worker 侧是否会需要 RBAC 审计/限流**（触发条件）· 若会 —— **具体是哪个任务、哪类拒绝** |

---

## 逐条细节（含选项的客观后果）

> 每条只列**做法与代价**，**不排序、不推荐**（推荐 = 替人做决定）。

### 1 · `220` —— react-router v6 → v7

- **现状**：v6.30.6（`package.json` `^6.26.0`）· `App.tsx:60` `createBrowserRouter` · **55 条 path** · 无 `matchPath`/`matchRoutes` 直调（但 `createBrowserRouter` 内部就走 `matchRoutes`）· `redirect()` **零调用** · `useNavigate`/`<Link>` 共 16 处。
- **4 条 advisory**：3 条 moderate（open redirect / SSR 构造器注入 / `redirect()` tab 绕过）**当前不可达**；**`GHSA-x8j4-g9rr-8j87`（high · ReDoS）** —— 路由匹配跑在 `matchRoutes` 上 ⇒ **地址栏路径用户可控 ⇒ 可达但未量化**。
- **A 升 v7**：破坏性（`fixAvailable` = `react-router-dom@7.18.7` · `isSemVerMajor`）· 需逐条核对 55 条路由 + future flag 行为差异 · 需全量 vitest + typecheck + lint + **浏览器回归**。
- **B 豁免 + 登记**：**4 条逐条写实**（前 3 条写「当前不可达」+ 触发条件；**high 那条写「可达但未量化」**）⇒ 零代码、零回归；代价 = high 那条长期挂在台账上。
- **C 只量化**：测「多长尾斜杠 URL ⇒ 最坏匹配耗时」/ 定 URL 长度上限（**网关/反代层**）⇒ 把 #4 从「未量化」变有数据。⚠️ 仓内**当前没有**这类测量代码，且**无网关配置**。

### 2 · `219` —— 模板产出是纯文本还是 HTML

- **现状**：`template_service.py:48` `Environment(undefined=StrictUndefined)` ⇒ **未传 `autoescape`** ⇒ Jinja2 默认 `False` ⇒ bandit **B701(HIGH)**。
- **可达性**：`app/` 里的 `TemplateService(` **零命中**（只有同名词 `PipeCodeTemplateService` / `ProjectTemplateService`）⇒ 真实例化只在 **3 个测试文件** ⇒ `app/api/v1/` 下**零** `template_files` 端点 ⇒ **HTTP 路径不可达**。
- **闸门耦合**：豁免台账 `scripts/sast_exemptions.json` 是**唯一真相源**（现只有这 1 条）⇒ `check_sast.py` **C2**（豁免指向的 HIGH 若已不存在 ⇒ 失败）· **C4**（豁免挂的 TODO 必须还开着 ⇒ **本条一旦从 `TODOS.md` 移除，闸门会红** ⇒ 台账被裁时必须同步删豁免）。
- **A 纯文本**：显式 `autoescape=False` + 理由注释 + `# nosec B701` ⇒ bandit 不再报 ⇒ **必须同步删豁免台账那条**（否则 C2 红）。
- **B HTML**：开 autoescape ⇒ 上下文里的 `&`/`<`/`>` 被转义 ⇒ 现有断言（`P&ID` ⇒ `P&amp;ID`）会红 ⇒ 影响面 = service + 测试 + 下游渲染消费方。
- **C 按产物分型**：需在 service 上加参数/按扩展名分流 ⇒ 引入第三种口径（产物类型）。

### 3 · `147` —— pgvector + 维度

- **现状**：`document_chunks.embedding_vector` = **JSONB**（`models/system.py:183` 注释「pgvector 落库后转 vector」）· 仓内唯一 `CREATE EXTENSION` 是 `btree_gist` · compose `postgres:18-alpine`（**不带 vector**）· `RUNBOOK.md` §3.3 有「pgvector 迁移失败」一节，明写「本仓当前没有 pgvector 依赖」。
- **SPEC**：V1.3.1 **V1.1 修订明确「pgvector 不写死 1536」**；`P10-OPEN-002` 维度选择**待确定**（责任人=数据库工程师）⇒ 旧 SPEC 的 `vector(1536)` 与权威版**冲突**。
- **A 继续不装**（2026-12-11 已裁）· **B 装扩展但列仍 JSONB**（换镜像 ⇒ 部署拓扑改动 + 全库回归）· **C 一次做完**（需先定维度；维度**不可从仓内推导**）。

### 4 · `150` —— AI 端点的权限模型

- **现状**：5 个端点（`ai/routes.py:131/148/164/180/196`）的依赖**只有** `current_actor` + `_ai_egress_guard` ⇒ **零角色闸** ⇒ 契约**无 403 分支**（只有 401/501/503）。
- **三份角色词表**：`ALLOWED_ROLES` = 7 值（`config.py:93-103`）· `VALID_PROJECT_ROLES` = 6 值（`user_project_service.py:42-49`）· ADR-0050 §② 能力表 8 行（含 **`DATA_ADMIN` 不在 `ALLOWED_ROLES`**）⇒ ADR-0050 状态 **proposed** ⇒ `can_sign()` 尚未落地。
- **SPEC 已落的口径**（§3.2.1(1.1)）：**预留期 = 认证即可**；**真开 AI 前 = 强制落角色闸**（连同 403 补进契约）作**上线前置**；**不写死角色集合**。
- **A/B/C/D** 见一览表；注意 **C** 需要项目上下文（端点当前**无 `project_id` 概念**）⇒ 端点签名要变；**D** 依赖 ADR-0050 先落地（时间串行）。

### 5 · `206` —— `project_templates` 的运营与发布流程

- **现状**：3 态词表 + CHECK · `asset_id` **nullable** ⇒ 本批模板**不挂** config 资产 · **无发布/下架端点** · `GET /project-templates` **只列 PUBLISHED**（`:60-62` 注释：避免用户选到「没人审核过」的模板）· 唯一写 PUBLISHED 的是 `seed_project_templates.py` · 两库 **0 行**。
- **仓内已有一套「谁发布」的先例**：config 资产 = 建/提交 `DESIGNER`/`PROCESS_CONTROLLER`/`SYSTEM_ADMIN`；**批准/发布/下架 = `PROCESS_CONTROLLER`/`SYSTEM_ADMIN`**。
- **B** 需要定义 `ProjectTemplate.status`（3 值）与 `ConfigAsset.status`（5 态）的**单一真相源**（或明确「派生」）。

### 6 · `224` —— 周期性备份

- **现状**：唯一手段 = `pcs-backend/scripts/backup_restore_drill.py --keep-dump …`（`RUNBOOK.md:96-98`）⇒ **要人去跑** ⇒ 无 cron/systemd/compose 备份服务 · 演练脚本默认 dump 落**临时目录** ⇒ **产不出可留存的备份**（`deploy-prerequisites.md:11-12`）⇒ 必须显式 `--keep-dump`。
- **SPEC 既有口径**（`P10-OPEN-004` · **已确认**）：**每日全量 + 每 15 分钟 WAL** · RPO ≤ 30 min · 责任人=运维工程师。
- ⚠️ **worker 镜像里没有 `pg_dump`** ⇒ 不能把备份塞进 ARQ worker 的 cron ⇒ 必须跑在**宿主或专用备份容器**。
- **RTO** 实测 7 秒达标 · **RPO 无界**（`production-readiness-F5-evidence.md:73`）。

### 7 · `225` —— Alertmanager / 静默 / 升级路径

- **现状**：无 Alertmanager 容器 · `prometheus.yml` 全文无 `alerting:` 段（明写「告警不外发」· 人裁 2026-11-24）· 6 条规则有 `promtool test rules` 断言（可执行）· `web.enable-admin-api` 默认 false ⇒ **静默路径不存在**（`POST /api/v1/silences` 404）· `web.enable-lifecycle` 默认 false ⇒ 改规则**不能热重载**。
- ⚠️ 运行中栈的现场证据**已不可复现**（2026-12-12 订正）⇒ 重新演练必须**重跑**。
- **B** 的代价：`/api/v1/admin/tsdb/*` **可删 TSDB** ⇒ 但 Prometheus **不映射宿主端口** ⇒ 暴露面限于 compose 内网 ⇒ 且**仍无升级路径**。

### 8 · `226` —— 应急联系人（**不代填**）

- **落点**：`docs/release-checklist.md:147-164` §四（8 行表格 · 全空）。
- ⚠️ **④（备份/告警接收人）被 `224` + `225` 阻塞** ⇒ 现在填**也收不到** ⇒ **①②③⑤ 可先填**。
- 台账口径：「**『按角色』先定下来**（名字可后补）⇒ 但**接收人不能空**」。

### 9 · `287` —— 镜像系统层残余 6 条

- **现状**：两个 Dockerfile **同 digest**（`uv:python3.12-bookworm-slim`）· 构建时装 apt 安全更新（**fail-closed**）⇒ 残余 6 条（**29 → 6**）· 其中 **gzip / libtasn1-6 / libgcrypt20 三条的修复只在 trixie**。
- ⚠️ **口径订正（2026-12-14 · `TODO-223` 对账）**：上条「6 条」是 **OSV 口径** ⇒ ⇒ ⇒ **trivy 口径下系统层 HIGH/CRITICAL = 71 条发现 / 25 个 CVE / 15 个包**（`libkrb5-3` / `libkrb5support0` / `libk5crypto3` / `libgssapi-krb5-2` **共 56 条**在 OSV 的 Debian 数据里**一条都没有**）⇒ ⇒ ⇒ 对账全文：`docs/PCS-NOTE-镜像漏洞扫描-口径对账-2026-12-14.md` ⇒ ⇒ ⇒ **可修复性口径两工具一致**（6 条在 bookworm 都**无修复版本** ⇒ 修复版本是 `deb13u1` = trixie）⇒ ⇒ ⇒ **本条的取舍不变，只是数字变大了**。
- **闸门事实**：系统层**不设「= 0」的闸**（脚本 docstring：会逼人做**假的承诺**）⇒ **「显式接受」这条路零代码改动**。
- ⚠️ 钉法守卫 R1–R4：**每个 Dockerfile 必须钉 digest · 全部同一 digest · compose 引用的也要 · 每个 Dockerfile 都被 compose 用上** ⇒ 换发行版要同步改并保持一致。
- ⚠️ 基础镜像来自 `ghcr.io/astral-sh/uv`（**不是** Debian 官方）⇒ 「换 trixie」= 找 `uv:python3.12-trixie-slim` 变体（**存在与否需实测**）。

### 10 · `148` —— 内网网段

- **机制已 100% 落地**（`core/ai_cidr.py:53` 解析 + 每次请求的 `_ai_egress_guard` + 非法即启动报错）⇒ **本条只剩「内容」**。
- ⚠️ 网段**越宽越危险**（它决定「AI 能不能把数据发出去」）⇒ 填 RFC1918 全段 = 「私有网随便发」。

### 11 · `026` —— P5 结果类的 `data_sheet_json` / 平铺字段

- **实测**：13 个结果类带 `input_json`/`output_json`，**只有 `CoolingTowerResult`** 另有 `data_sheet_json` ⇒ **12 个待做**（`FlashResult`·`PipeNetworkResult`·`PumpResult`·`FlareSystemResult`·`VesselResult`·`TwoPhaseResult`·`SepEquipResult`·`HeatResult`·`CvResult`·`RestrictionResult`·`PsychroResult`·`ThermosiphonCirculationResult`）。
- **SPEC 原清单 = 9 表**（⇒ 剩 8 表）⇒ **与仓内 13 类不是同一个集合**（仓内还有 `Flash`/`TwoPhase`/`Thermosiphon` 不在 P5 清单里）⇒ **「范围」的歧义正在这里**。
- JSON 结构**不是所有模块都已定义**（需逐个查 `PCS-DICT-007-SUP-*`）⇒ 未定义的需先补 SPEC。
- 「平铺字段」= 真·列（可查可索引）vs「`data_sheet_json`」= JSONB 容器（查询受限）⇒ **取舍由查询需求驱动**。

### 12 · `040` —— PIPE_NET 完整版

- **前端**：232 行手写 SVG（文件头明写「**不引入 reactflow**（依赖 ~200KB，留 PIPE_NET 完整功能时再装）」）· 校验是 **mock**（只查孤立点 + 重复 tag；**环路检测前端没有**）· `types/pipeNet.ts` 是 **mock props shape**（TODO：待 `api.d.ts` 替换）。
- **后端已有**：`validate_topology` + `_find_independent_loops` + Hardy-Cross 求解器 ⇒ 但**只有 `POST /solve`**（无拓扑 CRUD/序列化端点）· `PipeNetworkResult` 只有 `input_json`/`output_json` 两个 JSONB 容器。
- **真正缺的是**：前端 reactflow 图形编辑 + 自动布局 + 环路可视化 + **拓扑持久化/序列化端点** + 与 `api.d.ts` 对齐（SPEC 的拓扑要含 `pipe_record_id` 引用 `PipingResults` ⇒ 前端节点/边模型**当前没有**这个字段）。

### 13 · `238` —— ADR-0025 的传播机制

- **断链点**：`cia_engine.py:262` 只处理 `PipingResult` ⇒ `_MODULE_DISPATCH`（8 模块，**不含 PIPING**）写不出 PIPING 设备行 ⇒ **两条路互不相交** ⇒ 传播**恒返回 0** · cron（1 分钟增量 / 5 分钟全量）**只调 `scan_stale`**（只扫 `PipingResult`）**不调传播** · `scan_attempts` **无调用方** ⇒ 「失败 3 次 ⇒ `NEED_RECALC`」**永不触发** · `auto_sync_enabled` **零消费方**。
- ⚠️ ADR-0025 是 **accepted** ⇒ 当前实现让「≤5 分钟窗口」在**语义上是空的**。

### 14 · `240` —— ADR-0025 的发布期要求

- **现状**：`equip_list.py` 的端点 = `GET` · `GET /{id}` · `DELETE /{id}` · `POST /{id}/sync` · bulk_sync ⇒ **无 publish/release 端点** ⇒ 「发布时等扫描」**无处可挂**。
- **顺序依赖**：**`240` 依赖 `238`**（扫描链路不触发设备联动 ⇒ 「等扫描完成」现在没有意义）。
- ⚠️ ADR 引用的 `SPEC-P1 V1.3 §3.2.5` 在 `spec/` 里**未搜到** ⇒ 版本号可能已漂移（需核对）。

### 15 · `286` —— RBAC 审计 / 限流下沉

- **现状**：三个函数在 `api/v1/_rbac_audit.py`（159 行）· 限流参数 `RBAC_DENIED_LIMIT=5` / `WINDOW=60s` · 搬家理由 = 「全是 I/O ⇒ 不属 `core`」· **现状自洽**（api 层自用不违反层规则）⇒ 风险 ⭕ **低**。
- **层图推论**：`workers` 是顶层（与 `api` 平级）⇒ **worker 不能 import api** ⇒ worker 侧要写 RBAC 审计的**唯一去处 = `services`**（不是 `core`）。
- **触发条件**：worker 侧出现 RBAC 审计/限流需求 ⇒ 仓内 `app/workers/` 目前**无**此调用。

---

## 附 · 本批深审追加的一条（同属「要人裁」，**不在原 15 条内**）

> 来源：`docs/ce-code-review/2026-12-13-todo100-deep-review/report.md` 发现 #1（**HIGH**）· 深审任务 `TODO-100` / `TODO-282` 暴露 ⇒ **含意图歧义 ⇒ 先裁决后修码**。

| # | 条目 | 要人裁什么（背景） | 可选项 | 影响面 | 需要你给的输入 |
|---|---|---|---|---|---|
| 16 | **交付物代录角色闸**（深审 #1 · 与 ADR-0007 冲突） | `POST /deliverables/{id}/customer-approval/proxy` 的角色闸是 `_ISSUE_ROLES` = **DESIGNER / SYSTEM_ADMIN**（作者侧）；而 ADR-0007 点名的代录人是**项目负责人 / 文控 / 审定**（`PROCESS_CONTROLLER` / `REVIEWER` / `APPROVER`）⇒ ⇒ ⇒ 这三类人调该端点**一律 403**；而 DESIGNER 若正是该版本的签发人 ⇒ service 层再拒（`PROXY_RECORDER_IS_DESIGNER`）⇒ ⇒ ⇒ **含 CUSTOMER 步骤的签署矩阵在正常账号下无路可走**（全仓无 `CUSTOMER` 全局角色 ⇒ `sign_step` 也无法代签 ⇒ **代理端点是唯一闭环，而它的闸是死的**）· ⚠️ ADR-0007 要求的「代录权限在 `customer_approval_config` 中配置」**至今未实现**（该串全仓只出现在 `models/config_domain.py:211` 的「尚未拆出」注释里） | **A** 角色闸改成 ADR-0007 的**代录角色**（项目负责人/文控/审定）· **B** 落地 `customer_approval_config`（按项目配置代录权限）· **C** 在 ADR-0007 上记一条「v1 暂用固定角色集」的裁决（代码不动 · 偏离登记） | `api/v1/deliverables.py:87/391`（`_ISSUE_ROLES` + 闸）· `services/deliverable/proxy.py` · ADR-0007 · 契约（403 分支） | **代录权限到底属于作者侧还是治理侧**（产品语义）· 是否现在就做**按项目配置**（范围更大） |

---

## 附二 · 清理计划 §146 / §223 暴露的两条（同属「要人裁」，**不在原 15 条内**）

| # | 条目 | 要人裁什么（背景） | 可选项 | 影响面 | 需要你给的输入 |
|---|---|---|---|---|---|
| 17 | **vllm 与 numpy 的取舍**（§146 · 已登记为 `TODO-146` 的注释） | AI 可选依赖组 `[project.optional-dependencies].ai` 现在只有 `langchain` + `ollama`（**已落地**：锁文件只 +26 包 · base 84 包**逐字不动** ⇒ 默认环境零影响）⇒ ⇒ ⇒ **vllm 故意不在里面**：实测 `vllm>=0.8` 要求 `numpy<2.5`（vllm<0.20 ⇒ numpy<2.3；vllm≥0.20 ⇒ numba 0.65 ⇒ numpy<2.5）⇒ ⇒ ⇒ 而本仓锁定的 numpy 是 **2.5.2** ⇒ ⇒ ⇒ `uv pip compile` 报 **requirements are unsatisfiable** ⇒ ⇒ ⇒ 放进去 ⇒ uv 必须**把 numpy 降到 <2.5** ⇒ ⇒ ⇒ **默认环境被连带改** ⇒ ⇒ ⇒ 那正是「可选组不影响默认环境」要避免的事 | **A** vllm **另开一套锁 / 独立环境**（默认环境不动 · 但部署多一套）· **B** 降 numpy 到 <2.5（**动默认环境** ⇒ 需回归 CoolProp / numpy 依赖面）· **C** 暂不用 vllm（**维持现状** · 只用 ollama）· **D** vllm 进可选组但**锁里固定 numpy <2.5**（⇒ 默认组 numpy 仍 2.5.2 ⇒ 需 uv 的 fork 特性） | `pcs-backend/pyproject.toml`（`ai` 组）· `pcs-backend/uv.lock`（numpy 2.5.2 那一条 + 26 个新包）· 镜像体积与构建时长 · AI 服务的部署形态 | **将来是否真要 vllm**（GPU 设施有无 · 与 `P10-OPEN-001` 耦合）· **能否接受两套锁** · numpy 降级的影响面谁来回归 |
| 18 | **镜像里 vendored Rust GUI 的 `Cargo.lock`**（§223 · `TODO-292`） | trivy 在 `pcs-backend:local` 里扫出 **9 条 Rust 漏洞**（**1 CRITICAL `zip` CVE-2026-115905** + **1 HIGH `zip` CVE-2026-115909** + 7 MEDIUM/LOW），来源是 `app/vendor/CoolProp/wrappers/GUI/src-tauri/Cargo.lock` ⇒ ⇒ ⇒ ⚠️ **不是运行面**（那是 vendored 的 CoolProp **GUI 包装器**（Rust/Tauri），本仓**不构建它**）⇒ ⇒ ⇒ 但字节**在镜像里** ⇒ ⇒ ⇒ ⚠️ **OSV 脚本看不见这一类**（它只扫 PyPI + Debian）⇒ ⇒ ⇒ ⇒ 「扫描已过」不能只看 OSV | **A** 构建镜像时**排除该目录**（瘦身 + 扫描面干净）· **B** 升级 vendored 里的 crate（**改 vendor 内容** ⇒ 与 ADR-0030「取消 vendoring」的方向相反）· **C** **显式接受**（登记风险 · 不是运行面）· **D** 把 GUI 目录从仓库里移走（最彻底 · 但动 vendor 布局） | `pcs-backend/Dockerfile` · `pcs-backend/Dockerfile.worker` · `app/vendor/CoolProp/wrappers/GUI/` · 镜像构建上下文与体积 · `scripts/scan_image_vulns.py` 的扫描范围说明 | **是否还有人用那个 GUI 包装器**（vendor 里带进来是历史原因）· **扫描闸门要不要把 Cargo 纳入**（纳入则要引入 Rust 生态的扫描口径） |

---

## 裁决记录（**2026-12-14 已填**）

> 本表由**人**裁决填入（2026-12-14）⇒ ⇒ ⇒ **本单不产生任何代码改动** ⇒ ⇒ ⇒
> 落地**另开一批**（走批末 QA 闸门：四条车道逐条列名）。
> 每条附「**错则代价**」—— 那是口径裁决的真正风险面。

| # | 条目 | 裁决 | 补充说明（含错则代价） |
|---|---|---|---|
| 1 | `220` | **A** | 升 **react-router v7**（破坏性升级）⇒ 需逐条核对 55 条路由 + future flag 行为差异 + 全量 vitest/typecheck/lint + **浏览器回归**。⚠️ 错则代价：路由行为差异 ⇒ 用户走错页面（比 advisory 本身更痛）⇒ ⇒ ⇒ 升级必须**连带浏览器回归**（53 路由逐条 200）|
| 2 | `219` | **B** | 模板产出按 **HTML** ⇒ 开 `autoescape` ⇒ 现有断言（`P&ID` ⇒ `P&amp;ID`）会红 ⇒ **连带改断言**。⚠️ ⚠️ **豁免台账是耦合点**：`scripts/sast_exemptions.json` 是唯一真相源 ⇒ `check_sast.py` 的 **C2**（豁免指向的 HIGH 若已不存在 ⇒ 失败）⇒ ⇒ ⇒ **改完必须同步删那条豁免**，否则闸门红。错则代价：产物实为纯文本 ⇒ 转义后**字段不可用**（`&` 变 `&amp;` ⇒ 下游解析错）|
| 3 | `147` | **A** | 继续**不装** pgvector（维持现状 · 2026-12-11 已裁）⇒ 列仍 JSONB。理由：维度**不可从仓内推导**（只由将来的 embedding 模型定）⇒ ⇒ ⇒ 装扩展+改列型是**空转**。错则代价：将来真要向量检索时**多一次迁移 + 全库回归**|
| 4 | `150` | **D** | 与 **ADR-0050 能力位对齐**（**串行** ⇒ 依赖 ADR-0050 先落地）⇒ 端点补 **403 分支**进契约。⚠️ ADR-0050 现在仍是 **proposed** ⇒ ⇒ ⇒ 本条**不能先做**。错则代价：角色集先定死 ⇒ 与 ADR-0050 落地后不一致 ⇒ **返工**（⇒ 等 ADR 是更省的路）|
| 5 | `206` | **B** | `project_templates` **挂 config 资产**（复用 5 态机）⇒ 需定义 `ProjectTemplate.status`（3 值）与 `ConfigAsset.status`（5 态）的**单一真相源**（或明确「派生」）⇒ 模板由资产侧发布。错则代价：两套状态机并存 ⇒ 「谁能发布模板」仍有两个答案 ⇒ 审计不清|
| 6 | `224` | **本版本先不实现备份** | 维持现状（**E** 路线）⇒ 但**必须在 `README` / `deploy-prerequisites.md` 里记档**：备份只有**一条手动命令**（`backup_restore_drill.py --keep-dump …`）⇒ **RPO 无界**（RTO 实测 7 秒达标）。⚠️ worker 镜像**无 `pg_dump`** ⇒ 不能塞进 ARQ cron。错则代价：**数据库坏了没有可回滚的备份**（RPO 无界）⇒ ⇒ ⇒ 这是**已知接受的风险**，不是已解决|
| 7 | `225` | **C** | 维持现状（**不装** Alertmanager · 不开 admin-api）⇒ ⇒ ⇒ **SPEC 第 6 条验收明确不达成**（须在证据文档里写明）。⚠️ 现状：告警只落面板 · **静默路径不存在** · 规则**不能热重载**。错则代价：告警**没人收到** ⇒ 故障靠人盯着面板发现 ⇒ MTTR 无界|
| 8 | `226` | **A** | 应急联系人**只填角色**（名字后补）⇒ 但**接收人不能空**。⚠️ ④（备份/告警接收人）被 `224`/`225` 阻塞 ⇒ 先填 **①②③⑤**。⚠️ **实名与联系方式不许代填**。错则代价：出事时**按角色找不到人**（⇒ 角色名要能映射到当班人）|
| 9 | `287` | **A** | 基础镜像换 **trixie**（改两个 Dockerfile + 重解 digest + **全量回归**）⇒ ⚠️ 钉法守卫 R1–R4 要求**每个 Dockerfile 钉 digest · 全部同一 digest · compose 引用的也要** ⇒ ⇒ ⇒ 换发行版要同步改并保持一致。⚠️ 基础镜像来自 `ghcr.io/astral-sh/uv`（**不是 Debian 官方**）⇒ **变体是否存在需实测**。⚠️ **按 trivy 口径**（71 条发现 / 25 CVE / 15 包 · krb5 家族 56 条 OSV 看不见）。错则代价：trixie 上依赖不可用 ⇒ **镜像构建失败 / 运行期行为差异** ⇒ ⇒ ⇒ 必须全量回归（⇒ 单人开发下这笔回归要单独排时间窗）|
| 10 | `148` | **本版本 AI 仅占位接口** | 5 个 AI 端点一律 **501** ⇒ ⇒ ⇒ **内网网段的内容本版本不填**（机制 100% 已落地：解析 + 每次请求的 `_ai_egress_guard` + 非法即启动报错）⇒ ⇒ ⇒ `.env.example` 的 RFC1918 示例值**先留着**。⚠️ 真开 AI 前**必须**换成真实网段（越宽越危险 ⇒ 填 RFC1918 全段 = 「私有网随便发」）。错则代价：将来真开 AI 时**忘了改** ⇒ 数据可发到任意私有网 ⇒ ⇒ ⇒ 已在本条登记为**上线前置**|
| 11 | `026` | **B** | 按仓内 **12 类**全做 `data_sheet_json`（**超 SPEC**：SPEC 原清单是 9 表 ⇒ 剩 8 表 ⇒ 与仓内 13 类**不是同一个集合**）⇒ ⇒ ⇒ **必须登记 SPEC 修订**。⚠️ 各模块 JSON 结构**不是都已在 `PCS-DICT-007-SUP-*` 定义** ⇒ 未定义的**先补 SPEC**。错则代价：JSONB 容器**查询受限** ⇒ 没有查询需求时展开即**无用债**（⇒ ⇒ ⇒ 实施前先确认哪个模块要用）|
| 12 | `040` | **B** | **图形层 + 拓扑持久化端点**（前后端同批 · 需迁移）⇒ 前端 reactflow + 自动布局 + 环路可视化（现在 232 行手写 SVG · 校验是 **mock** · 无环路检测）⇒ 后端补拓扑 CRUD/序列化端点（现在**只有** `POST /solve`）⇒ ⇒ ⇒ 与 `api.d.ts` 对齐（拓扑要含 `pipe_record_id` ⇒ 前端节点/边模型**当前没有**这个字段）。错则代价：手写 SVG 与后端模型**长期两套真相** ⇒ 拓扑画得对但算不对|
| 13 | `238` | **A** | 传播**扩展到 8 个模块**（`_MODULE_DISPATCH` 提成共享真相源）⇒ 修掉「只处理 `PipingResult` ⇒ 恒返回 0」⇒ cron 也要**调传播**（现在只调 `scan_stale`）⇒ ⇒ ⇒ 附属：`scan_attempts` 的**持久化位置** + `auto_sync_enabled`（零消费）**接线还是废弃**。错则代价：ADR-0025（**accepted**）的「≤5 分钟窗口」**继续是空的** ⇒ 「同步中」标记可能长期为真|
| 14 | `240` | **C** | **新增发布端点并挂闸**（范围可能显著超出）⇒ ⚠️ **强依赖 `238`** ⇒ ⇒ ⇒ 实施顺序 **238 → 240**。⚠️ ADR 引用的 `SPEC-P1 V1.3 §3.2.5` 在 `spec/` 里**未搜到** ⇒ 版本号可能已漂移（需核对 ⇒ 若是漂移 ⇒ 另登记 SPEC 修订）。错则代价：无发布闸 ⇒ 发布时**不等扫描** ⇒ 设备一览表带着**陈旧状态**发布出去|
| 15 | `286` | **B** | **维持现状**（等真需要再搬）⇒ 三个函数继续住 `api/v1/_rbac_audit.py`。理由：现状自洽（api 层自用不违反层规则）⇒ 风险低；`workers` 是顶层 ⇒ worker 侧真要用时**唯一去处 = `services`**（不是 `core`）⇒ ⇒ ⇒ 届时再搬。错则代价：搬运滞后 ⇒ **worker 侧只能复制一份**（⇒ 两份逻辑漂移）|
| 16 | 交付物代录角色闸（深审 #1） | **B** | 落地 **`customer_approval_config`**（**按项目配置**代录权限）⇒ 不再用 `_ISSUE_ROLES`（作者侧）一刀切 ⇒ ⇒ ⇒ 含 CUSTOMER 步骤的签署矩阵在正常账号下**才有路可走**。⚠️ 范围更大（新增配置面 + 迁移 + 角色解析）。错则代价：代录权限**授权给谁**含糊 ⇒ 代录记录**审计不清**（谁代谁签说不清）|
| 17 | vllm 与 numpy 的取舍（§146） | **C** | **暂不用 vllm**（维持现状 · 只用 `ollama`）⇒ `[project.optional-dependencies].ai` 保持 `langchain` + `ollama`（**已落地**：锁文件只 +26 包 · base 84 包逐字不动 ⇒ 默认环境零影响）。⚠️ vllm 要求 `numpy<2.5` 而本仓锁 **numpy 2.5.2** ⇒ 放进去 ⇒ uv 必须降 numpy ⇒ **默认环境被连带改**。错则代价：将来真要 vllm ⇒ 得**另开一套锁 / 独立环境**（部署多一套）⇒ ⇒ ⇒ 现在不背这个成本是对的|
| 18 | vendored Rust GUI 的 Cargo.lock（§223） | **A** | 构建镜像时**排除该目录**（瘦身 + 扫描面干净）⇒ ⇒ ⇒ 改 `pcs-backend/Dockerfile` + `Dockerfile.worker` 的构建上下文。⚠️ 它**不是运行面**（vendored 的 CoolProp **GUI 包装器** · 本仓不构建它）⇒ ⇒ ⇒ 排除**无功能损失**。⚠️ **扫描闸门**要相应说明（Cargo 面已排除 ⇒ 「扫描已过」不再漏这一类）。错则代价：镜像里**少**一个没人用的目录 ⇒ 无代价 ⇒ 唯一的成本是**改 Dockerfile 要重跑镜像构建与扫描**|

