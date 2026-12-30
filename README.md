# PCS — 工艺专用综合计算软件

> Web 版工艺计算平台：**数据导入 → 工艺计算 → 校审签章 → 计算书自动生成**。
>
> 面向工艺室场景的管道、泵、安全阀、闪蒸等全流程系统，按**两层模型**组织：
> **计算记录**（数据正确性门禁）与**交付物**（发布签署）。
> 术语见 [`CONTEXT.md`](./CONTEXT.md) · [`CONCEPTS.md`](./CONCEPTS.md)。

| 你是谁 | 先看哪份 |
|---|---|
| **工艺工程师**（算 + 签）| [用户手册](docs/manual/user-guide.md) · [FAQ](docs/manual/faq.md) |
| **项目负责人**（授权 + 矩阵）| [管理员手册](docs/manual/admin-guide.md) |
| **运维**（部署 + 值班）| [Runbook](docs/RUNBOOK.md) · [部署前置清单](docs/deploy-prerequisites.md) |
| **新同事**（要会操作）| [培训材料](docs/training/course-outline.md) |
| **开发** | 本文件末尾「[开发者入口](#九开发者入口本地开发--简版)」· [架构文档](docs/ARCHITECTURE.md) |

---

## 一、这个系统做什么

```text
① 配置（管道等级 / 公式 / 系数 / 模板）
② 物流 Stream（物料从哪来到哪去）──▶ ③ 工艺计算（泵 / 容器 / 安全阀 / 闪蒸 …）
                                          │
                                          ▼
                                    计算记录（9 态签署）──▶ ④ 交付物 Rev ──▶ 报表 / 计算书
```

⚠️ **算完 ≠ 有效** ⇒ ⇒ ⇒ 计算记录必须走完签署（`DRAFT → IN_APPROVAL → CHECKED`）
⇒ ⇒ ⇒ 改动已签记录 ⇒ 它**自动失效**（`STALE`）⇒ ⇒ ⇒ 要新值就**新建记录**。

### 1.1 能力清单

| 域 | 能力 | 依据 |
|---|---|---|
| **管道** | PMS / 管道等级 / 符号表 / 编号格式（导入、模板、草稿、校审、发布）· 管径选型（目标流速 / 允许压降）· 管线清单 · 管网拓扑（Hardy-Cross）| HG/T 20570.6-95 · ASME B31.3 · Crane TP-410 |
| **泵** | 系统条件计算（出口管径 / 静扬程 / 净扬程与设计扬程 / 调节阀压降分配）· 选型（曲线交点）· NPSHa · 保存结果与提交校审 · 出口物流自动创建 | — |
| **容器** | 立 / 卧 / 球 × 4 封头 · 重量 · 部分体积 · 壁厚 · 保存与校审 | — |
| **换热器** | 负荷与面积 · 9 段重量估算 · 提交校审 | — |
| **安全阀** | 11 工况泄放（API 520/521 · AS 1210 · HG/T 20570.2）· 选型建议 · API 526 尺寸推导 · API 520 管线压降校核 · 标准廓线查表 · 保存与校审 | API 520/521 · AS 1210 · HG/T 20570.2 |
| **调节阀** | IEC 60534-2-1（默认 profile `IEC_60534`；液体 / 气体 / 噪音 SIL；阻塞流仍判空化/闪蒸）· Masonelian fl/闪蒸修正 · 保存与校审 | IEC 60534-2-1 |
| **闪蒸 / 湿空气** | PT / PH / PS / 泡点 / 露点 · 汽液平衡（4 体系）· 饱和含湿量 · 冷却塔 Merkel · 甘醇脱水 · 水合物抑制 · 保存与校审 | ASHRAE RP-1845 · GPSA |
| **火炬 / 过滤 / 明渠 / 成本估算** | 火炬总管、KOD+水封、高度与热辐射、Tip、扩散、噪声（exact 口径、自动取值）· Ruth 恒压/恒速与 Ergun 过滤 · Manning / 临界水深 / 水跃 · 六成法则 / CEPCI / 成本关联式（仅保存） | API 521 · GPSA · Manning · CEPCI |
| **公用工程** | 冷却水 · 综合能耗聚合 · 提交校审 | — |
| **物流** | Excel / PRO/II `.out`/`.inp` 导入（自动映射、冲突阻断）· 7 步手工向导 · 详情增强 · 批量提交校对 · 多级校审与作废审批 | — |
| **数据与文档** | BEDD/BOD 多格式导入（PDF/DOCX/XLSX · 差异预览 · 版本审批）· PMS 完整导入 · 介质代码 / 管道编号规格导入 | — |
| **签署** | 记录层 9 态 + 交付物 Rev 层 · 签署矩阵 · 多级校审逐级推进 · 客户代录（凭证 + 二次认证）| ADR-0001 / ADR-0007 |
| **报表** | 定义 → 发布 → 异步执行 → 下载 · 样式版本链 · 二维码验签 | ADR-P8-001 |
| **协作** | 通知与待办（WebSocket）· 编辑锁 · 审计流水 · 数据血缘 | ADR-0048 / ADR-0047 / ADR-0049 |

### 1.2 界面预览

> 截图由本地开发环境（MSW mock 数据 · alice / DESIGNER 账号）在 1440×900 视口下采集，仅用于展示界面结构；实际数据与按钮可用性随项目、角色和记录状态变化。完整操作说明见 [用户手册](docs/manual/user-guide.md)。

| 登录 | 仪表盘 / 项目工作区 |
|:---:|:---:|
| ![登录页](docs/images/screenshots/login.png) | ![仪表盘](docs/images/screenshots/dashboard.png) |
| **物流列表（SIM）** | **物流导入向导（SIM）** |
| ![物流列表](docs/images/screenshots/streams.png) | ![物流导入向导](docs/images/screenshots/sim-import.png) |
| **设备台账** | **设备表发布** |
| ![设备台账](docs/images/screenshots/equipment-list.png) | ![设备表发布](docs/images/screenshots/equipment-publish.png) |
| **管道计算（PIPE）** | **管道等级** |
| ![管道计算](docs/images/screenshots/pipe.png) | ![管道等级](docs/images/screenshots/pipe-class.png) |
| **安全阀（PSV）** | **容器（VESSEL）** |
| ![安全阀](docs/images/screenshots/psv.png) | ![容器](docs/images/screenshots/vessel.png) |
| **泵（PUMP）** | **控制阀（CV）** |
| ![泵计算](docs/images/screenshots/pump.png) | ![控制阀](docs/images/screenshots/cv.png) |
| **换热器（HEAT）** | **闪蒸（FLASH）** |
| ![换热器](docs/images/screenshots/heat.png) | ![闪蒸](docs/images/screenshots/flash.png) |
| **公用工程 · 冷却水** | **湿空气 · 饱和水含量** |
| ![冷却水](docs/images/screenshots/cooling-water.png) | ![饱和水含量](docs/images/screenshots/psychro.png) |
| **报表定义** | **交付物签署进度** |
| ![报表定义](docs/images/screenshots/report-definitions.png) | ![交付物签署进度](docs/images/screenshots/deliverables-progress.png) |
| **配置资产（设备一览）** | **BEDD 文档** |
| ![配置资产](docs/images/screenshots/config-asset-list.png) | ![BEDD 文档](docs/images/screenshots/bedd.png) |

### 1.3 模块功能说明

> 计算页统一采用「计算只算不落库 → 保存结果 → 提交校审」流程（成本估算仅保存），保存后的记录纳入通用 9 态签署工作流。计算输入区以颜色区分值来源：手工输入白色、引用字段绿色、计算值蓝色。

| 模块 | 页面 | 详细功能 |
|---|---|---|
| **登录与工作区** | `/login` · `/` | Mock 账号（开发）或 LDAP 账号登录；顶栏选择项目与工作区（FORMAL / PERSONAL / TEMPORARY）。仪表盘展示项目输入清单完成率、各状态计数、假设数据清单和缺失/阻塞项；未选工作区时显示引导提示。 |
| **基础配置与资产** | `/config/*` | 设备一览（ConfigAsset：公式、模板、系数表、管道等级等资产的版本/状态/审批/发布/下架）；审批面板接入真实资产详情与通过/驳回；公式编辑器接入资产读写与版本保存；系数表编辑器接入资产读写与版本对比；模板文件管理支持上传、占位符解析与版本列表；项目模板（仅 SYSTEM_ADMIN）。配置资产按版本管理，发布后才能被业务引用。 |
| **物流 SIM** | `/sim/streams` · `/sim/streams/new` · `/sim/streams/:id` · `/sim/import` | 物流列表支持按工况、相态、状态、来源筛选，展示温度、压力（MPaG）、基准 kPa、流量、状态和引用数；支持导入、新建向导、导出、批量提交校对、查看、校对、作废、发起变更、查看血缘/引用。导入向导为“上传 → 字段映射 → 预览 → 确认”四步，支持 Excel 与 PRO/II `.out`/`.inp`，展示自动字段映射、冲突预览并阻断 BLOCK 级导入；手动向导按步骤录入物性与工况。详情页按 Schema 展示表单、签署矩阵/审批链/签署记录/物性冲突及变更影响块（血缘下游 + 最近变更）；非 DRAFT 物流作废进入审批，最终批准后为 OBSOLETE，驳回恢复原状态。 |
| **设备台账与发布** | `/equipment-list` · `/equipment-list/publish` | 设备台账汇总各模块同步的设备主数据（位号、类型、厂家、型号、来源、采购/安装/设备/签署状态、同步状态），可按来源与状态筛选；发布前检查扫描窗口，支持“等待来源扫描完成”或“显式声明接受窗口期（≤300 秒）”，并展示发布前分类预览与 409 窗口快照。 |
| **管道材料规格 PMS** | `/pms` | 维护 `pms_no`、描述、`pms_class`、危险等级与状态；支持从 Word 模板完整导入管道等级明细（等级头 / P-T / 组件 / 备注，写入 `spec_json`，跳过已存在编号），等级索引由明细实时推导并在新建/编辑/删除后自动更新，适用流体按列表以「或」展示；页面提供导入、索引列、等级明细查看/编辑 Drawer 与 DRAFT 删除。 |
| **管道等级与管道** | `/pipe-class/*` · `/pipe` · `/pipe/line-list` · `/pipe-net` | 管道等级维护等级号、材料标准、壁厚、DN 范围、设计压力/温度、腐蚀余量及发布状态；符号表维护介质/服务/相态/毒性映射；「管道编号及物流代码」支持介质代码 XLS/XLSX 与管道编号规格 DOC/DOCX/XLSX 导入（解析预览不落库、标准模板下载、继承公司符号复制）、草稿保存、批量提交校审、审核通过/退回与发布；代码格式设计器按段配置编号规则、实时预览并保存/另存草稿；项目级配置写操作为 `PROCESS_CONTROLLER`/`SYSTEM_ADMIN`，`DESIGNER` 只读，审核为 `REVIEWER`/`SYSTEM_ADMIN`。管道计算输入 CHECKED 物流、管道号、起终点、P&ID 参考、几何、设计条件、绝热/伴热，管径由后端按目标流速或允许压降（kPa/100m）选型，输出管径、壁厚、流速、压降、流型/两相流参数并支持写回与保存/校审；「扩展计算」页签提供 6 组计算（单相/串联管线、Eaton 持液率与 Cunliffe 段塞捕集器、API 14E 冲刷/压降与 Salama-Venkatesh 冲刷、API 14E 管径/串联管径、Beggs-Brill 持液率、无缝/焊接壁厚含许用应力查询），各入口支持计算、保存记录与提交校审。管道一览表提供 BASIC（12 列）/DETAIL（45 列）两种列集及筛选；管网拓扑支持节点/管道边、自动布局、环路检测高亮、JSON 导入/导出，并将编辑状态本地持久化、进入路由时恢复。 |
| **工艺计算 · 闪蒸** | `/flash` | 基于 CHECKED 物流进行闪蒸/相平衡：支持 PR、SRK、NRTL、IAPWS-IF97 热力学方法，计算类型含 PT / PH / PS 闪蒸、泡点、露点，输入温度、压力及组成，输出相态与平衡结果；计算只算不落库，支持保存结果并提交校审。 |
| **工艺计算 · 泵** | `/pump` | 分吸入口、排出口、流量/效率等输入块：选择 CHECKED 物流，填写容器压力、液位、管径、排出液位标高、管道长度、管件/设备/流量元件压降与设计流量/泵效率、电机效率；排出口管径按设计流量与目标流速（默认 3.0 m/s）由后端选型，静扬程按排出液位与泵中心线标高自动计算，调节阀压降按阀权度 S≈1/3（`ΔPv = 0.5 × 其余出口动态压降`）自动分配，三者只读。结果按工程计算书结构展示当量长度表、吸入/排出压降汇总、NPSH、差压、净扬程/设计扬程、设计压力、轴功率、调节阀压降与 Kv；支持保存结果、提交校审与计算后创建出口物流。 |
| **工艺计算 · 容器** | `/vessel` | 包含 Sizing（立式/卧式/带除沫器，气液密度与流量、停留时间、K 因子）与 Hydraulics（直径、长度、液位、孔口/溢流参数、朝向）两组计算；输出尺寸、容积/壁厚/重量及 `orientation_warning` 等校核提示；支持保存结果并提交校审。 |
| **工艺计算 · 分离设备** | `/sep-equip` | 支持旋风分离器、丝网除沫器、重力沉降器、叶片分离器、纤维分离器等设备类型，输入几何、入口/出口尺寸、流速、密度、黏度、颗粒密度、圈数及 Lapple/Swift/Barth 方法，输出分离性能与尺寸结果；支持保存结果并提交校审。 |
| **工艺计算 · 安全阀** | `/psv` · `/psv/standard-profile` | 多工况泄放计算（11 个工况可多选并行提交，取最大所需孔口为主导工况，并展示全部工况明细：FIRE / THERMAL_EXPANSION / CLOSED_VALVE / COOLING_FAILURE / POWER_FAILURE / NON_CONDENSABLE / CV_FAILURE / EXCESSIVE_HEAT_INPUT / VOLATILE_INGRESS / TUBE_RUPTURE / REACTION_RUNAWAY，覆盖 HG/T 20570.2-95 §7.0.1–§7.0.9，火灾工况超压统一 21%）；支持 API 520/521、GB/T 150.1 + HG/T 20570.2、HG/T 20570.2-95 标准切换；从源物流自动带出相态/温度/分子量/Z/密度并派生介质；阀体型式（弹簧载荷式/平衡波纹管式/先导式/爆破膜式）、阀体材料、进出口尺寸（按 API 526 自动推导）、法兰等级、孔口候选/自动选型、背压类型与百分比、超压/回座/Blowdown、Kb 修正、爆破膜位置、防火保护和特殊介质校验；按 HG/T 20570.2 规则 3.1–3.8 输出选型建议 `selection_recommendations`，并提供 API 520 管线压降校核；支持保存结果、提交校审及生成出口物流。标准廓线页维护项目级 PSV 标准配置与标准引用。 |
| **工艺计算 · 换热器** | `/heat` | 导入 HTRI `.txt` 文件，填写设备位号、业务 tag、换热器类型（管壳式/空冷/板式）及可选源流；输出热负荷、出口流（HEAT_CALCULATED）和 9 段重量估算。重量估算输入 TEMA 类型、材料、壳体直径/长度/壁厚，结果含总重、壳体总重与 `record_hash`；支持提交校审。 |
| **工艺计算 · 控制阀** | `/cv` | 按 IEC 60534-2-1 计算液体/气体控制阀（默认 `standard_profile_code=IEC_60534`）：输入源物流、相态、流量、阀前后绝压、温度及相态参数（液体：SG、dP、Pv、Pc、FL；气体：M、Z、γ、dP、xT），支持从源物流自动带出相态/流量/压力/温度及物性参数；输出计算 Cv、标准系列选定 Cv、噪音 dB(A)、阻塞流/空化/闪蒸判定、Masonelian fl 修正和闪蒸蒸汽量。阻塞流下仍继续判定空化/闪蒸，二者可同时成立；支持保存结果并提交校审；与 Masonelian 样表（`WS-CA-PR-028`）的输入/公式差异见[用户手册](docs/manual/user-guide.md) §3.8。 |
| **湿空气与冷却塔** | `/psychro/saturation-water-content` · `/cool-tower/merkel` | 饱和水含量：按干球温度、压力（可选手工气压或项目 BEDD 基准）、CO₂/H₂S 摩尔分率和单位制计算，支持酸性气校正，支持保存结果并提交校审；冷却塔 Merkel 冷却数：输入进出水温度、空气焓、水气比，基准大气压由项目 BEDD 解析并回显来源，支持保存结果。 |
| **工艺计算 · 火炬系统** | `/flare` | 六个页签：总管尺寸、KOD+水封、火炬高度/热辐射、火炬头（Tip）、扩散、噪声；输入采用 exact 口径并支持 `legacy` 字段展示，可从 BEDD、物流、热值与安全数据自动取值并标注来源、允许手工覆盖；六个页签均支持保存结果并提交校审；扩散/噪声的输入与结果分别保存于 `input_json`/`output_json`。 |
| **工艺计算 · 过滤** | `/filtration` | 支持 Ruth 恒压过滤、Ruth 恒速过滤与 Ergun 深层过滤计算；展示过滤面积、压降、滤饼/介质阻力等结果，支持保存结果并提交校审。 |
| **工艺计算 · 明渠** | `/open-channel` | 支持 Manning 正常水深/流量、断面水力要素、临界水深与 Froude 数、水跃计算；断面形状含矩形 / 梯形 / 圆形，水跃类型含自由 / 淹没；支持保存结果并提交校审。 |
| **工艺计算 · 成本估算** | `/cost-est` | 支持六成法则、CEPCI 指数调整与成本关联式三类估算方法；输出估算成本、规模指数、参考/目标 CEPCI 及关联式来源；仅支持保存结果，不接入校审工作流。 |
| **物性查询** | `/common/properties` · `/common/stress` · `/common/toxicity` · `/common/heating-value` | 组分物性查询（name/formula/CAS），支持收藏切换并本地持久化；材料许用应力按牌号与温度查询；毒性/爆炸分类按 CAS 查询；气体热值按组分、CAS、摩尔分数和过量空气百分比计算，结果用于燃烧与安全评估，支持保存结果并提交校审。 |
| **公用工程** | `/util/cooling-water` · `/util/energy-summary` | 冷却水子表按 9 类水维护设备位号、小时消耗、年操作小时，汇总年消耗/折标油/折标煤；综合能耗聚合按压力等级蒸汽、燃料气来源、水类型分类聚合，输出总能耗 MJ、折标油、折标煤及容差校验；均支持提交校审。 |
| **BEDD 基本设计数据** | `/bedd` | 维护气象 / 水文地质 / 地震 / 公用工程 / 排放限值 / 设计准则 / 安全消防 / 火炬 / 界面条件 9 分组字段并支持单位制切换；支持 PDF / DOCX / XLSX 导入（扫描 PDF 经本机 PaddleOCR 兜底），已有数据时先高亮差异预览再确认；手工保存与导入均创建待审批 `BeddRevision`，最终批准才写入生效文档并同步公用工程流，退回可重提或新建版本，版本历史可查。 |
| **报表** | `/report/definitions` · `/report/definitions/:defId` · `/report/execute/:defId` · `/report/review` · `/report/styles` | 报表定义支持数据源、字段、连接/过滤（首批 EQ）、排版与版本/审核/共享范围；发布后异步执行并轮询任务、下载结果；待我审核队列提供发布/打回/忽略；报表样式支持版本历史、生效/取代、修订与回滚，二维码与字体等版式参数可配置。 |
| **交付物与签署** | `/deliverables/progress` · `/deliverables/signature-matrices` | 交付物页按 STANDARD 版本序列展示编号、当前 Rev、状态，支持签发、签署、客户代录；签署矩阵页维护矩阵步骤、项目×模块记录绑定及交付物类型×目的签发绑定，绑定决定批准链。 |
| **结果记录** | `/results/*` | 各计算模块的结果列表（冷却塔/过滤/火炬/明渠/湿空气/成本估算等），展示位号、状态、记录哈希、核心结果字段，支持查看详情、编辑、复制、发起变更与查看记录时间线和审批步骤。 |
| **系统与项目文档** | `/status` · `/audit/logs` · `/admin/*` · `/wizard` | 系统状态页探测数据库、Redis、任务队列、LDAP、Worker 心跳；审计日志；用户/项目/系统参数管理；项目向导按建项目→人员→模板→确认四步完成初始化。 |

---

## 二、部署

### 2.1 服务拓扑（`docker-compose.yml`）

| 服务 | 镜像 | 宿主端口 | 用途 |
|---|---|---|---|
| `postgres` | `postgres:18-alpine` | 5432 | **唯一持久化真相** |
| `postgres-pgtest` | `postgres:18-alpine` | 5433 | **独立实例**（PG / E2E 车道用）· profile `pg`/`test` |
| `redis` | `redis:7-alpine` | 6379 | ARQ 队列（**挂卷** ⇒ 队列不随容器重建消失）|
| `worker` | `pcs-backend:worker`（自建 · 从**钉了 digest** 的基础镜像派生 + Debian 安全更新）| —— | ARQ worker（异步报表 + 3 个 cron）|
| `migrate` / `seed` | `pcs-backend:local`（自建）| —— | **一次性任务** · profile `test` · **抢车道锁** |
| `prometheus` | `prom/prometheus:v3.5.0` | —— | 抓 `/metrics`（**模板渲染**，`PCS_BACKEND_TARGET` 给抓取目标）|
| `grafana` | `grafana/grafana:12.1.0` | —— | `pcs-overview` 看板（8 面板，**预置**）|
| `openldap` | `osixia/openldap:1.5.0` | 389 | 企业 AD / LDAP 认证源（dev 用）|
| `openldap-seed` | `osixia/openldap:1.5.0` | —— | **一次性任务** · 把 `infra/ldap/seed.ldif` 灌进目录 |

```bash
docker compose -f docker-compose.yml up -d postgres redis worker
docker compose -f docker-compose.yml up -d prometheus grafana    # 监控栈
```

⚠️ **LDAP（真登录路径）要单独起 + 灌种**：

```bash
docker compose -f docker-compose.yml up -d openldap
docker compose -f docker-compose.yml run --rm openldap-seed
```

⇒ ⇒ ⇒ **E2E 车道的登录用例要求目录起着且已灌种**
（`tests/e2e_flows/test_e2e_ldap_login.py`：真 bind → 组映射 → 真 JWT）
⇒ ⇒ ⇒ **LDAP 不可达 ⇒ 直接判红（不 skip）** ⇒ ⇒ ⇒ 跑 E2E 车道前先把上面两条跑掉。
⚠️ 目录里的用户落在 **`ou=Users`** ⇒ ⇒ ⇒ `LDAP_USER_DN_TEMPLATE` 默认值
（`cn={username},ou=Users,dc=test,dc=local`）与之匹配 ⇒ ⇒ ⇒ **AD 部署要显式改**它。

⚠️ **一次性任务只在 `test` profile** ⇒ ⇒ ⇒ 日常 `docker compose up` **不**起它们
⇒ ⇒ ⇒ ⇒ 防止「建 schema」的任务混进日常车道。

⚠️ **`postgres-pgtest` 的卷必须挂在 `/var/lib/postgresql`**（不是 `…/data`）
⇒ ⇒ ⇒ PG 18 官方镜像的 `PGDATA` 在别处 ⇒ ⇒ ⇒ 挂错 ⇒ ⇒ ⇒ **容器直接 Exited(1)**。

### 2.2 环境变量（**大小写不敏感**）

| 变量 | 默认 | 说明 |
|---|---|---|
| `ENV` | `development` | `production` ⇒ 生产模式（**不挂** mock 登录 · 生产自检开启）|
| `SECRET_KEY` | 开发自动生成 | **生产必填**（≥ 32 字节强随机）⇒ 否则**启动即失败** |
| `DATABASE_URL` | `postgresql+psycopg://pcs:pcs_dev@localhost:5432/pcs` | ⚠️ **口令别写命令行** |
| `REDIS_URL` | `redis://localhost:6379/0` | 队列 + 通知 pub/sub |
| `CORS_ALLOW_ORIGINS` | `http://localhost:5173` | 生产**必填**（逗号分隔的域名列表）⇒ **空或 `*` ⇒ 启动即失败**（fail-fast）· 写错域名 ⇒ 浏览器侧被拦 |
| `METRICS_TOKEN` | 无 | `/metrics` 的 Bearer 令牌 ⇒ 生产**不配 ⇒ 503**（fail-closed）|
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | 访问令牌有效期 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | 刷新令牌有效期 |
| `JWT_ISSUER` / `JWT_AUDIENCE` | 无 | 配了**才**校验 iss/aud |
| `LDAP_URL` / `LDAP_BASE_DN` / `LDAP_USER_DN_TEMPLATE` | `ldap://localhost:389` · `DC=test,DC=local` · `cn={username},ou=Users,…` | 目录定位 |
| `LDAP_BIND_DN` / `LDAP_BIND_PASSWORD` | 空 | **服务账号**（AD 同步要用）⇒ 空 ⇒ 同步端点 **503** |
| `LDAP_GROUP_ROLE_MAP` | `DESIGNER_GROUP:DESIGNER,…,ADMIN_GROUP:SYSTEM_ADMIN` | **组 ⇒ 角色**（**全项目**生效）|
| `LDAP_USER_FILTER` / `LDAP_USER_ATTRS` | `(objectClass=person)` / `displayName,mail,department,memberOf` | AD 用 `(objectClass=user)` |
| `REPORT_STORAGE_DIR` | `./var/reports` | 报表产物落盘位置 |
| `REPORT_FONT_DIR` | `./fonts` | PDF 字体（**必须**是 TTF ⇒ 见 Runbook）|
| `REPORT_VERIFY_SECRET` | 无 | 二维码验签密钥（不配 ⇒ verify 端点全 403）|
| `REPORT_VERIFY_BASE_URL` | 空 | 扫码后跳转的基址 |
| `REPORT_DEMO_MODE` | `false` | 演示版模式 |
| `PCS_ENABLE_MOCK_LOGIN` | `false` | mock 登录开关（**双闸**之一）|
| `INTERNAL_CIDRS` | 空 | 内网 CIDR 串（逗号分隔）⇒ AI endpoint 必须落在里面 ⇒ **真实网段由 IT 提供**（见 §2.7）|
| `AI_ENDPOINT` | 无 | AI 服务端点（回退值）|
| `AI_MASK_PERSON_NAME` | `false` | 人名脱敏（默认关 ⇒ 开了会把几乎每个中文词都遮掉）|

### 2.3 生产**必配**的三样（**缺一不可**）

| 项 | 缺了会怎样 |
|---|---|
| `SECRET_KEY`（≥32 字节强随机）| **启动即失败**（fail-fast）|
| `ENV=production` | 生产行为（不挂 mock 路由）+ 生产自检**不开启** |
| `METRICS_TOKEN` | `/metrics` **503**（fail-closed，不是静默放行）|

⚠️ **mock 登录是双闸**：`ENV != production` **且** `PCS_ENABLE_MOCK_LOGIN=true`
⇒ ⇒ ⇒ 生产**根本不存在**该端点 ⇒ ⇒ ⇒ 它给固定用户名签发**任意角色**的 token
⇒ ⇒ ⇒ ⇒ **一条完整的鉴权旁路** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **生产开它 = 全站失守**。

### 2.4 部署前置清单（**每个环境各跑一次** · 按顺序）

```text
⓪ 留恢复点（不可跳过）
① 遗留账号迁移（dry-run → 真跑）
② seed 项目授权行
③ 两库各跑一次 alembic check（独立进程 + 直查库）
④ 复核遗留账号行数 = 0
```

⇒ ⇒ ⇒ **逐条命令见 [`docs/deploy-prerequisites.md`](docs/deploy-prerequisites.md)**。

⚠️ ③ 必须是**两库各一个独立进程** ⇒ ⇒ ⇒ alembic 的 `settings` 是 **pydantic 缓存实例**
⇒ ⇒ ⇒ 同进程第二次改 `DATABASE_URL` **不生效** ⇒ ⇒ ⇒ ⇒ ⇒ 两遍都打同一个 `(head)`
⇒ ⇒ ⇒ ⇒ ⇒ **输出无法区分** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须直查库**确认 revision 真变了。

### 2.5 迁移与种子

```bash
cd pcs-backend
uv run alembic upgrade head      # 迁移（幂等）
uv run alembic check             # ORM ↔ 迁移 漂移检查（退出码 **255** ≠ 1）
```

⚠️ **改迁移后必须手工核对 ORM 列同步** ⇒ ⇒ ⇒ 单测照绿、真库会炸
⇒ ⇒ ⇒ **缺表会红（可见）· 漂移会绿（不可见）** ⇒ ⇒ ⇒ 后者没有自动化能抓。

⚠️ **项目授权行必须 seed** ⇒ ⇒ ⇒ 物流面 20 个端点/路径有**项目级守卫**
⇒ ⇒ ⇒ ⇒ 没授权 ⇒ ⇒ ⇒ **404**（与「不存在」**逐字同形**）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **用不了**。
⚠️ **`POST /projects` 会自动授权创建者** ⇒ ⇒ ⇒ 自己建的项目不用手动 seed。

### 2.6 前端（⚠️ **仓里没有前端镜像**）

⚠️⚠️ **本仓没有 `pcs-frontend/Dockerfile`，也没有 nginx 编排** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **「一条命令起全栈」这件事目前不存在** ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 现状：前端 `npm run build` 产出静态资源 ⇒ ⇒ ⇒ **由运营侧自行托管**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **静态托管方式与 API 的同源/跨域策略由部署方决定**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 两种口径：**① 同源反代** ⇒ ⇒ ⇒ ⇒ CORS 不是问题
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ② **分域** ⇒ ⇒ ⇒ ⇒ ⇒ 必须把前端域名写进 `CORS_ALLOW_ORIGINS`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒（漏了 ⇒ 全站 403）。

### 2.7 上线前待定事项与已知运营缺口

⚠️ 以下事项**已裁决，不挂开发 TODO**：属于**上线前**由 IT / 运营 / 发布负责人确定或签认的内容 ✅

| 事项 | 当前状态 / 裁决 | 上线前动作 | 运维落点 |
|---|---|---|---|
| **应急联系人 / 上线批准人** | 模板已备，涉及真实人员**不代填** | 由实际负责人填 `release-checklist.md` §四（值班、升级、备份/告警接收人、Go/No-Go 签字人）| [上线检查清单](docs/release-checklist.md) |
| **周期备份 / RPO** | 裁决暂不做周期备份：仅手动备份命令，**RPO 无界**作为已知风险保留 | 运营决定是否外挂 cron/timer、保留期与异地存放；上线前签认风险；**恢复演练**已有命令且实测 7 秒 | [Runbook §1.4](docs/RUNBOOK.md#14-备份手动--无周期机制) · [§3.5](docs/RUNBOOK.md#35-备份恢复) |
| **告警静默 / 升级** | 裁决不装 Alertmanager；`enable-admin-api=false` ⇒ 无 silence；告警仅在 Prometheus 面板 | 运营落实人工巡检/告警接收人；上线前签认无自动外发路径 | [Runbook §1.5](docs/RUNBOOK.md#15-上线前待定--已知运营缺口) · [§2.6](docs/RUNBOOK.md#26-监控栈prometheus--grafana不可用) |
| **内网 CIDR 清单（AI 真启用前）** | 校验机制已完整（启动 + 每次请求出口守卫）；**网段清单待 IT 提供** | IT 给出真实内网网段 ⇒ 写入 `INTERNAL_CIDRS`（只填 AI 服务真实网段）| [部署前置 · AI 配置](docs/deploy-prerequisites.md) · [Runbook §3.2](docs/RUNBOOK.md#32-cidr-校验失败) |
| **pgvector / embedding 维度** | 扩展、`vector` 列类型与迁移 `p10_028` 已闭；列**不锁维度**；当前零 embedding 调用 | 真正接入 embedding 时按所选模型确定维度再裁决（无需为本阶段阻塞）| [部署前置 · pgvector](docs/deploy-prerequisites.md) · [Runbook §3.3](docs/RUNBOOK.md#33-pgvector-迁移失败) |
| **真实 LDAP 前端登录表单** | 后端 `POST /api/v1/auth/login` 与 E2E 已有；**前端 `LoginPage` 仍只有 mock 表单** | 真上线前确定用户名/口令交互并补表单（当前真通道只能接口层登录）| [Runbook §1.1](docs/RUNBOOK.md#11-起停) · [§1.5](docs/RUNBOOK.md#15-上线前待定--已知运营缺口) |

---

## 三、运行与运维

### 3.1 健康检查与状态页

| 端点 | 用途 | 注意 |
|---|---|---|
| `GET /api/v1/health` | 存活（容器编排用）| —— |
| `GET /api/v1/status` | **分项**：DB / Redis / worker / LDAP | ⚠️ **恒 200**（设计如此）⇒ ⇒ ⇒ **看 body，不看状态码** |

⚠️ **`/status` 恒 200 是承诺，不是故障** ⇒ ⇒ ⇒ 它只解 JWT、**不查库**
⇒ ⇒ ⇒ ⇒ **DB 挂了它照样 200** ⇒ ⇒ ⇒ ⇒ 这正是它的用途
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **DB 挂没挂 ⇒ ⇒ ⇒ ⇒ 看 body 里的 `database.status`**。

### 3.2 监控栈

```bash
docker compose -f docker-compose.yml up -d prometheus grafana
PCS_BACKEND_TARGET=host.docker.internal:8010 docker compose -f docker-compose.yml up -d prometheus
```

- **抓取目标可配**（`PCS_BACKEND_TARGET`）⇒ ⇒ ⇒ 端口不必与仓库一致
  ⇒ ⇒ ⇒ `deploy/prometheus/prometheus.yml` 是**模板** ⇒ ⇒ ⇒ 由 `entrypoint.sh` 用 `sed` 渲染。
- ⚠️ **宿主后端必须绑 `0.0.0.0`** ⇒ ⇒ ⇒ uvicorn 默认只绑 `127.0.0.1`
  ⇒ ⇒ ⇒ ⇒ 容器经 host-gateway **连不上** ⇒ ⇒ ⇒ ⇒ 抓取目标永远 down ⇒ ⇒ ⇒ ⇒ ⇒ 四条指标告警全哑。
- **告警 6 条**：后端不可达 · 5xx 率 · P95 延迟 · 队列积压 · **队列测不到** · 状态机失败。
  ⇒ ⇒ ⇒ 「后端不可达」那条是**兜底** ⇒ ⇒ ⇒ ⇒ 没有它 ⇒ ⇒ ⇒ 后端整体挂掉时**其余五条全静默**。
- ⚠️ **队列深度是 scrape 时现读 Redis** ⇒ ⇒ ⇒ 读不到 ⇒ ⇒ ⇒ **序列不产出**（不是报 0）
  ⇒ ⇒ ⇒ ⇒ 「测不到」与「真的是 0」**可区分**。
- ⚠️ **无 Alertmanager / 无静默接口**（已裁决维持现状）⇒ ⇒ ⇒ 告警只落在 Prometheus `/alerts` 面板
  ⇒ ⇒ ⇒ **不会自动外发通知**；上线前由运营落实人工巡检与接收人（见 §2.7 / Runbook §1.5）。

### 3.3 备份恢复

```bash
cd pcs-backend
uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
```

一个命令**两件事**：**演练** + **产出恢复点**（`--keep-dump` 的文件不会被删）。
脚本会**自证**：dump 前记行数 ⇒ ⇒ ⇒ 恢复后**重数** ⇒ ⇒ ⇒ **不一致 ⇒ 退出码 1**
⇒ ⇒ ⇒ ⇒ 再比 revision（恢复后的必须**等于** code head **且等于**源库 revision）。

⇒ ⇒ ⇒ **恢复流程与应急处置见 [Runbook §3.5 / §3.6](docs/RUNBOOK.md)**。

⚠️ **无周期性备份**（已裁决暂不做）⇒ ⇒ ⇒ 只有手动命令 ⇒ ⇒ ⇒ **RPO 无界**为已知风险；
上线前由运营决定是否外挂定时调度并签认（见 §2.7 / Runbook §1.4）。

### 3.4 车道互斥（同一时刻只有一条能建 schema）

| 谁 | 怎么抢锁 |
|---|---|
| PG 车道 | `bash scripts/pytest_pg.sh`（**唯一入口**）|
| E2E 车道 | `bash scripts/pytest_e2e.sh` |
| 测试栈 | `bash scripts/compose_test_stack.sh` |
| 一次性 seed 容器 | ✅ **也抢锁** ⇒ 抢不到 ⇒ 非零退出 |

⇒ ⇒ ⇒ 锁文件 `pcs-backend/.tmp/lane.lock`（同一 inode ⇒ 宿主与容器互斥）。

### 3.5 出问题了

| 症状 | 先看 |
|---|---|
| 登录后**一片 404** | [Runbook §2.2](docs/RUNBOOK.md#22-登录失败或登录后处处-404)（**不是**「页面不存在」⇒ 是**没项目授权**）|
| 后端起不来 | [Runbook §2.1](docs/RUNBOOK.md#21-后端起不来或大面积-500)（生产的三处 fail-fast）|
| 报表卡在「处理中」| [Runbook §2.3](docs/RUNBOOK.md#23-报表卡在处理中或队列积压) |
| 怀疑 schema 漂移 | [Runbook §2.5](docs/RUNBOOK.md#25-迁移失败或怀疑-schema-漂移) |
| AI / CIDR / pgvector / PgBouncer | [Runbook §三](docs/RUNBOOK.md#三应急spec-点名的-6-条) |

---

## 四、身份与权限

| 机制 | 说明 |
|---|---|
| **LDAP / AD 登录** | 终端用户身份 bind ⇒ 签发 JWT（access 30 min + refresh 7 天）⇒ ⚠️ 前端真 LDAP 表单待上线前补（见 §2.7）|
| **AD 同步** | 每日 **02:17** cron：建/更用户 · **离职 ⇒ 停用** · 全部写 `USER_SYNC` 审计 |
| **组 ⇒ 角色** | `LDAP_GROUP_ROLE_MAP` ⇒ **全项目**生效 ⇒ ⇒ ⇒ **按最小权限配** |
| **项目内角色** | `user_projects` 授权行上的角色（6 值：`DESIGNER` / `CHECKER` / `APPROVER` / `REVIEWER` / `VIEWER` / `PROJECT_LEAD`）|
| **停用立即生效** | actor 层**每请求**判 `users.status` ⇒ ⇒ ⇒ 在手旧令牌**立刻** 401 `USER_DISABLED` |

⚠️⚠️ **「404」在本系统里 =「你没这个项目的授权」** ⇒ ⇒ ⇒ 与「资源不存在」**逐字同形**
⇒ ⇒ ⇒ ⇒ ⇒ **枚举不出 UUID**，但**用不了** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ ⇒ ⇒ ⇒ **报障前先查授权**。

⚠️ **AD 同步的两条安全属性**：目录**连不上** 或 **枚举结果为空** ⇒ ⇒ ⇒ **不做任何写入**
⇒ ⇒ ⇒ ⇒ ⇒ 否则一次 filter 配错 ⇒ ⇒ ⇒ ⇒ ⇒ 全员被停用且令牌全部作废。

---

## 五、接口与契约

| 东西 | 位置 | 门禁 |
|---|---|---|
| **OpenAPI** | `pcs-frontend/openapi.snapshot.json` · 后端 `GET /openapi.json` | `pcs-frontend/scripts/check-api-drift.sh`（**每批必跑**）|
| **UI 契约**（字段 / 枚举 / 权限 / 错误码）| [`docs/PCS-UI-SPEC.md`](docs/PCS-UI-SPEC.md) | 与 OpenAPI 冲突时**以 OpenAPI 为准**并登记 SPEC 修订 |
| **命名响应模型** | —— | ⚠️ **裸载荷上限 71**（TODO-209 常设纪律）⇒ 新端点**一律**用命名模型 |
| **模块依赖图** | [`docs/architecture/module-dependencies.md`](docs/architecture/module-dependencies.md) | **由代码生成** + `--check` 漂移闸 |

---

## 六、文档地图

| 想知道 | 看哪 |
|---|---|
| **怎么用** | [用户手册](docs/manual/user-guide.md) |
| **怎么管**（用户 / 项目 / 矩阵 / 参数 / 审计）| [管理员手册](docs/manual/admin-guide.md) |
| **报错了** | [FAQ（33 条）](docs/manual/faq.md) |
| **怎么值班 / 怎么救火** | [Runbook](docs/RUNBOOK.md) |
| **上线前做什么** | [部署前置清单](docs/deploy-prerequisites.md) |
| **系统由什么组成** | [架构文档](docs/ARCHITECTURE.md) |
| **为什么这么设计** | [ADR 索引（43 份）](docs/adr/README.md) |
| **公式与来源**（各模块公式 / 参数 / 标准 / 第三方库版本） | [计算公式参考](docs/calculation-formulas.md) |
| **要会操作** | [培训材料](docs/training/course-outline.md) |
| **术语** | [CONTEXT.md](./CONTEXT.md) · [CONCEPTS.md](./CONCEPTS.md) |
| **改了什么 / 欠什么** | [CHANGELOG.md](./CHANGELOG.md) · [TODOS.md](./TODOS.md) |

---

## 七、已知限制（**别假装没有**）

| # | 限制 | 影响 |
|---|---|---|
| 1 | **前端没有生产镜像 / 没有 nginx 编排** | 静态托管由运营侧决定 ⇒ ⇒ ⇒ CORS 要按「分域 or 同源」配 |
| 2 | **PgBouncer 未落地**（SPEC 定了 `edoburu/pgbouncer:1.22.1` · transaction 池）| 当前直连 PG ⇒ ⇒ ⇒ 池参数直接打到 PG 的 `max_connections` |
| 3 | **AI 是「预留」** | 5 个端点**一律 501** ⇒ ⇒ ⇒ 开关打开也不会让 AI 真的工作 |
| 4 | **pgvector 暂无 embedding 调用** | 扩展与 `vector` 列已落（不锁维度）；真正接入 embedding 时按模型定维度（见 §2.7）|
| 5 | **报表过滤器第一批只开放 `EQ`** | 其余 14 个操作符未接（**有意分批**，不是 bug）|
| 6 | **PRO/II 解析器不抽组成** | 导入的物流 `composition_json is None` ⇒ ⇒ ⇒ 进不了计算链（TODO-156）|
| 7 | **无周期性备份（RPO 无界）** | 仅有手动备份命令；已裁决暂不做周期机制，上线前由运营决定并签认（见 §2.7）|
| 8 | **告警无静默 / 无升级通道** | 不装 Alertmanager，告警仅在 Prometheus 面板，不会自动通知（见 §2.7）|
| 9 | **真实 LDAP 前端表单未做** | 前端本阶段只有 mock 登录表单；真后端通道只能接口层登录，上线前补（见 §2.7）|
| 10 | 若干**工艺对账项**待工艺室确认 | 见 `TODOS.md` 的 OPEN 队列 |
| 11 | **控制阀采用 IEC 60534-2-1 口径** | 与 Masonelian 样表（`WS-CA-PR-028`）的 `Cf`/经验式口径不同：液体 `Cf` 可近似对应 `FL`，气体 `Cf` 不能直接当作 `xT`；详见用户手册 §3.8 |
| 12 | **成本估算仅保存、不接入校审** | `CostEstResult` 无签署流程；需审批的结果应改用其他计算模块或线下流程 |
| 13 | **BEDD 扫描 PDF 依赖本机 OCR** | 需配置 `BEDD_OCR_PYTHON` 指向装有 PaddleOCR 的解释器，未配置或不可用时返回 422 `BEDD_IMPORT_OCR_UNAVAILABLE`；导入版本只存文件名、提取文本与告警，不保存原始附件 |

---

## 八、当前状态

| 批 | 范围 | 状态 |
|---|---|---|
| P4 ~ P6-9 | 数据层 · 工艺计算全线（闪蒸 / 管道 / 管网 / 泵 / 容器 / 换热 / 安全阀 / 调节阀 / 湿空气 / 公用工程）| **CLOSED** |
| P8 | 报表生成 + REPORT_BUILDER | **CLOSED 2026-10-13** |
| P9A / P9B | 身份与权限 · 交付物签署 · 通知待办 · 编辑锁 · 物流面守卫与 UX | **CLOSED 2026-11-11** |
| P10-A ~ P10-K | AI 预留 · 测试与部署 · E2E · 模板执行 · 拒绝动作 · 项目向导 | **CLOSED 2026-11-25** |
| P10-C | 部署与可观测性（监控栈 · 备份演练 · 车道锁 · 状态页）| **CLOSED 2026-11-30** |
| P10-E | 用户文档 + 知识转移 | **CLOSED 2026-11-30** |

⇒ ⇒ ⇒ **逐批收口报告**见 `docs/PCS-P*-CLOSE-REPORT.md`
⇒ ⇒ ⇒ **还开着的**工作项见 [`TODOS.md`](./TODOS.md)（当前 0 条 OPEN · 编号是追溯索引）；上线前待定事项见 §2.7。

---

## 九、开发者入口（本地开发 · 简版）

> 完整开发规约见 [`CLAUDE.md`](./CLAUDE.md) 与 `.claude/rules/`。

```bash
# 后端（本地）
cd pcs-backend && uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000

# 前端（本地）
cd pcs-frontend && npm install && npm run dev        # 5173

# worker（异步报表 + cron）
cd pcs-backend && uv run arq app.workers.worker.WorkerSettings
```

⚠️ **mock 登录默认关** ⇒ ⇒ ⇒ dev 要用 ⇒ `.env` 里加 `PCS_ENABLE_MOCK_LOGIN=true`
（**双闸**：还要 `ENV != production`）⇒ ⇒ ⇒ 否则 **403 `MOCK_DISABLED`**。

```bash
# 测试
cd pcs-backend && uv run pytest -q && uv run ruff check .
cd pcs-frontend && npm run test && npm run typecheck && npm run lint
# PG 专属用例 —— 唯一入口（平时被静默 skip ⇒ 绿灯证明不了它们跑过）
bash pcs-backend/scripts/pytest_pg.sh
# 文档 / 注释闸门（P10-E 新增）
bash scripts/check_docs_complete.sh
cd pcs-backend && uv run python scripts/check_docstring_coverage.py
```

⚠️ **E2E 有两条通道**（`npm run e2e` = mock · `npm run e2e:real` = 真后端）
⇒ ⇒ ⇒ **两个 server 各起各的**（`playwright.config.ts` 的 `webServer` 数组）
⇒ ⇒ ⇒ ⇒ 「真后端」通道在**结构上不可能**是 mock
⇒ ⇒ ⇒ ⇒ 起法与坑（端口 / 库 / 种子）见 `pcs-frontend/e2e/channel-config.ts` 与 `global-setup.ts`。

⚠️ **`uv lock` 走官方源在本机不可达** ⇒ ⇒ ⇒ 用镜像解析 + **手工把 URL 改回官方域名**
⇒ ⇒ ⇒ ⇒ 详见 `.wolf/cerebrum.md` 的 E 段（配方在那边）。

---

## 十、第三方依赖与许可证

> 完整依赖树以 `pcs-backend/uv.lock` 与 `pcs-frontend/package-lock.json` 为准；本节登记**直接依赖**及其用途，并提示需要注意的传递依赖许可。升级依赖时同步更新本节。
>
> 第三方库按各自许可证使用，未将第三方源码复制进本仓库（ChEDL 三库与 CoolProp 均从 PyPI 安装并锁定版本，见 [ADR-0030](docs/adr/0030-chedl-version-lock.md)）。再分发源码或镜像时，保留各包附带的版权声明与许可证文本。

### 10.1 工艺计算与物性核心（后端）

| 依赖 | 声明版本 | 许可证 | 在 PCS 中的用途 / 上游 |
|---|---|---|---|
| **chemicals** | `1.5.2` | MIT | Caleb Bell 维护的 ChEDL 化学品物性库。用于 CAS/名称检索与 CAS 校验、分子量、临界性质（Tc/Pc）、偏心因子、Rackett 液体摩尔体积、气体粘度/导热系数估算、Wagner 蒸气压、IAPWS-95、Clapeyron 相变及闪蒸内循环等；调用点如 `common_service.py`、`property_auto_complete.py`、`flash/thermo_factory.py`、`flash_service.py`、`petroleum_service.py`。上游：<https://github.com/CalebBell/chemicals> |
| **fluids** | `1.3.1` | MIT | Caleb Bell 的流体与设备关联式库。用于分离器尺寸（Souders-Brown / Watkins / York）、颗粒终端速度、API 520 安全阀尺寸圆整等；统一经 `app/services/chedl_wrapper.py` 包装调用。上游：<https://github.com/CalebBell/fluids> |
| **thermo** | `0.6.1` | MIT | ChEDL 锁定依赖（当前业务计算主要直接使用 `chemicals`，`thermo` 由安装环境与版本/冒烟测试校验）。包内 ChemSep 交互参数带 Artistic-2.0 许可文件，分发时保留其许可与版权声明。上游：<https://github.com/CalebBell/thermo> |
| **CoolProp** | `6.6.0` | MIT | 湿空气物性 `HumidAirProp.HAPropsSI`（PSYCHRO 模块）及后备 `PropsSI`；版本经 `app/services/psychro/coolprop_version.py` 核验。上游：<http://www.coolprop.org/> |

### 10.2 后端 Web / 数据 / 基础设施

| 依赖 | 声明版本 | 许可证 | 用途 |
|---|---|---|---|
| FastAPI | `>=0.115` | MIT | HTTP API 框架 |
| Uvicorn | `>=0.30` | BSD-3-Clause | ASGI 服务器 |
| SQLAlchemy | `>=2.0.30` | MIT | ORM / 数据库访问 |
| Alembic | `>=1.13` | MIT | 数据库迁移 |
| Pydantic · pydantic-settings | `>=2.13` · `>=2.2` | MIT | 请求/响应模型与配置 |
| psycopg[binary] | `>=3.1` | **LGPL-3.0-only** | PostgreSQL 驱动（含 `psycopg-binary`，见 10.5） |
| asyncpg | `>=0.29` | Apache-2.0 | PostgreSQL 异步驱动 |
| greenlet | `>=3.0` | MIT AND PSF-2.0 | SQLAlchemy 异步调度依赖 |
| arq · redis | `>=0.25` · `>=5.0` | MIT | 异步任务队列与 Redis 客户端 |
| ldap3 | `>=2.9` | **LGPL-3.0-or-later** | LDAP / AD 认证（见 10.5） |
| PyJWT | `>=2.8` | MIT | JWT 认证 |
| python-multipart | `>=0.0.32` | Apache-2.0 | 文件上传表单解析 |
| Jinja2 | `>=3.1` | BSD-3-Clause | 模板渲染 |
| prometheus-client | `>=0.26.0` | Apache-2.0 AND BSD-2-Clause | 指标暴露 |

### 10.3 文档 / Excel / 报表

| 依赖 | 声明版本 | 许可证 | 用途 |
|---|---|---|---|
| openpyxl | `>=3.1.5` | MIT | `.xlsx` 读写 |
| xlrd | `>=2.0` | BSD-3-Clause | `.xls` 读取 |
| xlsxwriter | `>=3.2` | BSD-2-Clause | Excel 写出 |
| reportlab | `>=4.0` | BSD-3-Clause（ReportLab） | PDF 报表生成 |
| python-docx | `>=1.1` | MIT | `.docx` 文档生成 |

⚠️ **报表字体**：PDF 使用的中文字体由 `scripts/build_report_font.py` 从 **SIL OFL 1.1** 授权的 Noto Sans SC / Source Han Sans 派生，产物不入 Git、部署时生成；分发该字体文件时保留 OFL 许可文本。`reportlab` 包内自带的字体按其各自许可证保留声明。

### 10.4 前端

| 依赖 | 声明版本 | 许可证 | 用途 |
|---|---|---|---|
| react · react-dom | `^18.3.0` | MIT | UI 运行时 |
| react-router-dom | `^7.18.8` | MIT | 路由 |
| antd | `^5.20.0` | MIT | 组件库 |
| reactflow | `^11.11.4` | MIT | 流程/拓扑图编辑 |
| zustand | `^4.5.0` | MIT | 前端状态管理 |
| axios | `^1.7.0` | MIT | HTTP 客户端 |
| dagre | `^0.8.5` | MIT | 图布局算法 |

开发/构建依赖主要包括 Vite、Vitest、ESLint、MSW、Testing Library（MIT），TypeScript、Playwright（Apache-2.0），`openapi-typescript`（MIT）等。前端锁文件中的传递依赖另含 MPL-2.0（如构建工具 `lightningcss`）、CC-BY-4.0（`caniuse-lite` 数据）及 ISC/BSD 等；这些工具通常不进入生产 bundle，但分发源码/构建环境时应保留相应声明。

### 10.5 关键传递依赖与分发注意事项

- **LGPL（弱 copyleft）**：`psycopg` / `psycopg-binary`（LGPL-3.0-only）与 `ldap3`（LGPL-3.0-or-later）。本项目按**未修改的独立依赖包**使用，不将其源码复制或改写进项目代码；分发源码、镜像或二进制交付物时，保留许可证与版权声明，并按要求提供对应库的源码获取方式（或随附源码副本）。修改这些库本身会触发 LGPL 源码义务。
- **MPL-2.0**：后端 `certifi`（传递依赖）、开发用 `hypothesis` / `pathspec`，前端构建用 `lightningcss`。MPL 为**文件级** copyleft：保留声明；修改其文件时需公开该修改文件源码。
- **CC-BY-4.0**：前端 `caniuse-lite` 数据（构建期）。再分发时保留署名。
- **Artistic-2.0 / OFL**：`thermo` 包内 ChemSep 交互参数（Artistic-2.0）与上报字体（OFL 1.1）按上游声明保留许可文本。
- **当前许可结论**：后端默认安装依赖与前端运行时依赖中**未发现 GPL/AGPL**；主要科学计算依赖（`chemicals` / `fluids` / `thermo` / `CoolProp`）均为 MIT。存在上述 LGPL/MPL 传递依赖，只要保持独立包使用并履行声明义务，不要求本项目整体采用 copyleft 许可证。
- **不在仓库/不属依赖的内容**：`sample/` 为 PRO/II 工程实例（**不入 git**，不随项目分发）；根目录的 `rdkit/`、`neqsim/` 为本地参考副本（已在 `.gitignore` 中忽略，未列入 `pyproject.toml` / `package.json`，不是运行依赖）。若将来引入，需分别按其许可证补充登记（RDKit 为 BSD-3-Clause，NeqSim 为 Apache-2.0）。

### 10.6 本项目许可证

本项目原创代码及随仓库分发的文档采用 **Apache License 2.0**，完整条款见根目录 [`LICENSE`](./LICENSE)。

- 许可覆盖本项目原创内容；第三方依赖仍按其各自许可证分发，版权归各自作者所有（见 10.1–10.5）。完整依赖清单见 [`docs/third-party-dependency-licenses.md`](docs/third-party-dependency-licenses.md)。
- `sample/` 中的 PRO/II 工程实例（**不入 git**）、本地参考目录 `rdkit/` / `neqsim/`、第三方数据/字体不属于本项目原创内容，不因本项目采用 Apache-2.0 而改变其原有许可或权利状态。
- Apache-2.0 与当前依赖栈兼容：核心科学计算库为 MIT，其余主要为 MIT / BSD / Apache-2.0，未发现 GPL/AGPL 运行时依赖；`psycopg` / `ldap3` 的 LGPL 依赖按独立、未修改的依赖包使用并保留其许可声明。
- 再分发本项目或其镜像时，请保留 [`LICENSE`](./LICENSE)、[`NOTICE`](./NOTICE)、[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)、[`docs/third-party-dependency-licenses.md`](docs/third-party-dependency-licenses.md) 以及第三方依赖的版权与许可证文本。
- Apache-2.0 包含明确专利授权与专利诉讼终止条款，但不授予商标权；项目名称与标识的使用不随代码许可自动授权。

> 以上为基于当前仓库依赖清单的说明，不构成法律意见。PRO/II 工程实例位于 `sample/`（**不入 git**），不属本项目许可范围。
