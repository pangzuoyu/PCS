# PCS 架构文档

> **SPEC §3.2.6（P10-KT-001）交付物 ①「架构文档：系统组件和交互」**
> ⇒ ⇒ ⇒ 本文件讲**系统由什么组成**、**它们怎么交互**、**怎么部署**。
>
> ⚠️ **配套文件**：
> - **模块依赖图**（代码级、可再生成）⇒ ⇒ ⇒ [`architecture/module-dependencies.md`](architecture/module-dependencies.md)
> - **运维手册**（日常运维 / 故障处理）⇒ ⇒ ⇒ [`RUNBOOK.md`](RUNBOOK.md)
> - **决策记录**（为什么这么设计）⇒ ⇒ ⇒ [`adr/`](adr/README.md)
> - **UI 契约**（字段 / 枚举 / 权限 / 错误码）⇒ ⇒ ⇒ [`PCS-UI-SPEC.md`](PCS-UI-SPEC.md)
> - **领域词汇**⇒ ⇒ ⇒ [`CONCEPTS.md`](../CONCEPTS.md)

---

## 一、系统组件

### 1.1 组件图

```mermaid
graph TB
    subgraph 浏览器["浏览器"]
        SPA["PCS 前端 SPA<br/>React 18 + antd v5 + Vite<br/>src/{api,pages,store,mocks}"]
    end

    subgraph 后端["PCS 后端（FastAPI · uvicorn）"]
        MW["中间件链<br/>trace_id → Prometheus → AI 审计 → CORS"]
        API["API 层 app/api/v1<br/>61 个 router"]
        SVC["业务层 app/services<br/>状态机 / 签署矩阵 / 交付物 / 血缘 / 计算"]
        MODEL["模型层 app/models<br/>ORM + 枚举"]
        CORE["核心层 app/core<br/>config / errors / metrics / security / AI 网关"]
    end

    subgraph 异步["异步执行"]
        REDIS[("Redis 7<br/>ARQ 队列")]
        WORKER["ARQ Worker<br/>报表生成 · 3 个 cron"]
    end

    subgraph 存储["数据与外部"]
        PG[("PostgreSQL 18<br/>pcs / pcs_pgtest")]
        LDAP["OpenLDAP 1.5<br/>AD / LDAP 认证"]
    end

    subgraph 观测["可观测性"]
        PROM["Prometheus v3.5<br/>抓 /metrics"]
        GRAF["Grafana 12.1<br/>pcs-overview 面板"]
    end

    SPA -->|"HTTP + Bearer JWT"| MW --> API
    SPA <-->|"WebSocket<br/>/notifications"| API
    API --> SVC --> MODEL --> PG
    API --> CORE
    SVC --> CORE
    API -->|"入队"| REDIS
    REDIS --> WORKER
    WORKER --> PG
    WORKER --> REDIS
    API -->|"LDAP bind"| LDAP
    PROM -->|"scrape /metrics"| API
    GRAF -->|"PromQL"| PROM
```

### 1.2 组件职责

| 组件 | 形态 | 职责 | 权威位置 |
|---|---|---|---|
| **前端 SPA** | 静态资源（Vite 构建） | 页面渲染 · 表单 · 状态展示 · WebSocket 通知 | `pcs-frontend/src/` |
| **API 层** | FastAPI router | **只**做协议层：鉴权依赖、参数校验、响应模型 | `pcs-backend/app/api/v1/`（61 个 router） |
| **业务层** | 普通 Python 函数 / 类 | 状态机 · 签署矩阵 · 交付物 · 血缘 · 计算 · 事务边界 | `pcs-backend/app/services/` |
| **模型层** | SQLAlchemy 2.0 ORM | 表结构 · 枚举 · 关系 | `pcs-backend/app/models/` |
| **核心层** | 无状态工具 | 配置 · 错误 · 指标 · 安全 · AI 出站网关 | `pcs-backend/app/core/` |
| **ARQ Worker** | 常驻进程 | 异步报表生成 · 定时扫描（3 个 cron） | `pcs-backend/app/workers/worker.py` |
| **PostgreSQL** | 18（compose 用 `postgres:18-alpine`） | 唯一持久化真相 | `pcs-backend/alembic/versions/` |
| **Redis** | 7-alpine | ARQ 队列（**持久卷** ⇒ 队列不随容器重建消失） | `docker-compose.yml` |
| **OpenLDAP** | 1.5.0 | 企业 AD / LDAP 认证源 | `app/services/ldap_client.py` |
| **Prometheus + Grafana** | v3.5 / 12.1 | 指标采集 · 看板 · 告警规则 | `deploy/prometheus/` · `deploy/grafana/` |

### 1.3 后端代码分层（**有守卫**）

```mermaid
graph LR
    API["api"] --> SVC["services"]
    SVC --> MODEL["models"]
    MODEL --> CORE["core"]
    API --> MODEL
    API --> CORE
    SVC --> CORE
```

- **允许**：`api → services → models / core`（同层互引也允许）。
- **禁止**：`services → api` · `models → services / api` · `core → api / services / models`。
- ⚠️ 这条规则**由测试强制**，不是口头约定 ⇒ ⇒ ⇒
  `pcs-backend/tests/architecture/test_imports.py`（AST 扫 `import`）
  ⇒ ⇒ ⇒ ⇒ 违反 ⇒ ⇒ ⇒ CI 红。
- 代码级的**真实依赖**（可再生成）⇒ ⇒ ⇒
  [`architecture/module-dependencies.md`](architecture/module-dependencies.md)
  ⇒ ⇒ ⇒ 由 `pcs-backend/scripts/gen_module_dependencies.py` 从代码扫出
  ⇒ ⇒ ⇒ ⇒ `uv run python scripts/gen_module_dependencies.py --check` 守着它不过期。

### 1.4 计算内核覆盖（2026-12-22）

业务代码不直接 `import fluids.*`，统一经 `app/services/chedl_wrapper.py` 调用
PyPI 钉住版本（`fluids==1.3.1` 等）的现成函数；`vendor/` 为参考源码，不入 `sys.path`。

| 模块 | 现成库内核（chedl_wrapper） | PCS 保留逻辑 |
|---|---|---|
| Pipe 单相 | `fluids.friction`（Re、Colebrook f、one_phase_dP） | 分段/管网聚合、K 表、流态/置信度/校核 |
| Pipe 两相 | `fluids.two_phase`（two_phase_dP、Mandhane 流型） | 输入物性、落库、置信度、错误映射 |
| Pump | `fluids.pump`（比转速、Corripio 效率） | 曲线、NPSHa、功率、选型/API610 |
| PSV | `fluids.safety_valve`（API520 gas/liquid/steam、round_size） | GB12241/两相/火灾/候选/档案 |
| CV | `fluids.control_valve`（IEC 60534-2-1 liquid/gas sizing） | 口径选型、汽蚀/闪蒸/噪声/厂商型号 |
| Heat | 无对应评级入口（`ht` 未引入） | HTRI 解析、重量估算、热虹吸 |
| Vessel/分离/闪蒸/物性 | `chedl_wrapper` 的 fluids 函数 / chemicals | 选型聚合、校核、落库 |
| 明渠/过滤/节流 | vendor 无对应子模块 | 现有自研公式 |

---

## 二、组件交互

### 2.1 请求链路（同步）

```mermaid
sequenceDiagram
    autonumber
    participant U as 浏览器
    participant M as 中间件链
    participant A as API 层
    participant S as 业务层
    participant D as PostgreSQL

    U->>M: HTTP + Authorization: Bearer <JWT>
    M->>M: trace_id 写入 contextvar + request.state
    M->>M: Prometheus 计数（标签=路由模板）
    M->>A: 路由
    A->>A: 鉴权依赖（JWT 解码 · 项目级授权守卫）
    A->>S: 调用业务函数
    S->>D: 事务（async session）
    D-->>S: 结果
    S-->>A: 领域对象
    A-->>M: 响应模型（**命名模型** ⇒ 无裸字段）
    M-->>U: JSON + trace_id
```

⚠️ **两条易踩的规则**：

1. **裸载荷棘轮**：新增端点**必须**用**命名响应模型**
   ⇒ ⇒ ⇒ 裸字段上限 **71**（TODO-209 · **常设纪律**）
   ⇒ ⇒ ⇒ 校验脚本 `pcs-backend/scripts/check_openapi_payload_coverage.py`。
2. **鉴权与 DB 解耦**：`GET /api/v1/status` 承诺**恒 200**
   ⇒ ⇒ ⇒ 它用 `current_user_no_db_check`（**只解 JWT，不查库**）
   ⇒ ⇒ ⇒ ⇒ DB 挂了状态页**仍然可用**（这正是它的用途）。

### 2.2 记录签署流（核心业务流）

```mermaid
sequenceDiagram
    autonumber
    participant U as 提交人
    participant A as API 层
    participant SM as 状态机 state_machine
    participant SIG as 签署矩阵 signature_matrix_service
    participant D as PostgreSQL

    U->>A: 提交记录（记录层）
    A->>SM: StateTransition.SUBMIT_FOR_CHECK
    SM->>D: DRAFT → IN_APPROVAL + 审计 + 快照
    U->>A: 复核 / 退回
    A->>SM: CHECK / CHECK_REJECT
    SM->>SIG: 解析签署矩阵（两层：记录层 / 交付物 Rev）
    SIG-->>A: 下一签署人（代录 / 多级）
    A->>D: 写签署行 + 审计
```

- **记录层 9 态**（`app/core/enums.py::RecordSignStatus9`）：
  `DRAFT` · `IN_APPROVAL` · `CHECKED` · `CHECK_REJECTED` · `STALE` ·
  `CHANGE_PENDING` · `CHANGED` · `REVERSAL_PENDING` · `OBSOLETE`。
- **配置层 5 态**：`DRAFT` · `PENDING` · `APPROVED` · `PUBLISHED` · `OBSOLETE`。
- ⚠️ **状态迁移表是派生的**（`ALLOWED_TRANSITIONS`）⇒ ⇒ ⇒ 状态集改了 ⇒ ⇒ ⇒ 迁移表跟着改
  ⇒ ⇒ ⇒ 前端用 **meta API** 拿状态色与可用动作（**不**在前端硬编码）。

### 2.3 异步报表流

```mermaid
sequenceDiagram
    autonumber
    participant U as 浏览器
    participant A as API 层
    participant R as Redis（ARQ）
    participant W as ARQ Worker
    participant D as PostgreSQL

    U->>A: 发起报表生成
    A->>D: 建任务行（PENDING）
    A->>R: enqueue(generate_report_task)
    A-->>U: 202 + task_id
    U->>A: 轮询任务状态
    A-->>U: PENDING / RUNNING / DONE / FAILED
    R->>W: 取出任务
    W->>D: 更新 RUNNING → 生成文件 → DONE（产物路径落库）
    Note over W: 崩溃 ⇒ 任务卡 PENDING<br/>⇒ cron 每 10 分钟回收僵死任务
```

- ⚠️ **队列是持久状态** ⇒ ⇒ ⇒ Redis **挂卷**（`redisdata`）
  ⇒ ⇒ ⇒ ⇒ 没挂卷的话 `docker compose down` 会把待执行的 job 一起清掉，
  而 API 已经回过 202 ⇒ ⇒ ⇒ ⇒ 那些任务就此凭空消失且无人知晓。
- ⚠️ **僵尸回收**：`reclaim-stale-report-tasks` cron（阈值 15 分钟 · 每 10 分钟扫一次）。

### 2.4 认证

| 通道 | 用途 | 说明 |
|---|---|---|
| **JWT（Bearer）** | 日常登录 | `app/services/token_issuer.py` 签发 · 前端 `Authorization` 头 |
| **LDAP / AD** | 企业身份源 | `app/services/ldap_client.py` bind 校验 |
| **mock 登录** | **仅非生产** | `main.py` 在 `not is_production` 时挂载 ⇒ ⇒ ⇒ 生产**不存在**该端点 |

⚠️ **mock 登录不落 `users` 表**（ADR-0046 §③b）⇒ ⇒ ⇒ 开发环境的
alice / bob / carol / dan **必须**靠 seed 脚本拿项目授权行 ⇒ ⇒ ⇒
否则**全站 404**（连列表页都空）。

---

## 三、部署拓扑

### 3.1 compose 拓扑

```mermaid
graph TB
    B["浏览器"] -->|"5173 (dev: vite)"| V["前端<br/>vite dev server / 静态资源"]
    V -->|"proxy /api → :8000"| API["pcs-backend<br/>uvicorn :8000"]
    API -->|"5432"| PG[("postgres:18-alpine<br/>pcs")]
    API -->|"6379"| RD[("redis:7-alpine<br/>挂卷 redisdata")]
    API -->|"389"| LD["openldap:1.5"]
    RD --> WK["worker<br/>ARQ（uv 官方镜像 · 挂源码）"]
    WK --> PG
    PROM["prometheus:v3.5.0"] -->|"/metrics"| API
    GRAF["grafana:12.1.0"] --> PROM
    MIG["migrate（一次性 · profile test）"] --> PG
    SEED["seed（一次性 · profile test）"] --> PG
```

### 3.2 服务清单

| 服务 | 镜像 / 来源 | 端口（宿主） | 卷 | profile |
|---|---|---|---|---|
| `postgres` | `postgres:18-alpine` | 5432 | `pgdata` → `/var/lib/postgresql/data` | — |
| `postgres-pgtest` | `postgres:18-alpine` | 5433 | `pgtestdata` → `/var/lib/postgresql` | `pg` · `test` |
| `redis` | `redis:7-alpine` | 6379 | `redisdata` → `/data` | — |
| `worker` | `pcs-backend:worker`（自建 · 基础镜像**钉 digest** + Debian 安全更新）| — | 源码只读挂载 | — |
| `migrate` | `pcs-backend:local`（自建） | — | — | `test` |
| `seed` | `pcs-backend:local`（自建） | — | — | `test` |
| `prometheus` | `prom/prometheus:v3.5.0` | — | `promdata` | — |
| `grafana` | `grafana/grafana:12.1.0` | — | `grafanadata` | — |
| `openldap` | `osixia/openldap:1.5.0` | 389 | — | — |

⚠️ **`postgres-pgtest` 是独立实例**（不是复用开发库那个 postgres）⇒ ⇒ ⇒
PG 车道跑迁移 / 降级环 / 并发用例 ⇒ ⇒ ⇒ 绝不能污染开发数据。
⚠️ 它的卷**必须挂在 `/var/lib/postgresql`**（不是 `…/data`）⇒ ⇒ ⇒
PG 18 官方镜像把 `PGDATA` 设为 `/var/lib/postgresql/18/docker`，
挂在 `data` 上会直接 `Exited(1)`（实测 2026-11-02）。

⚠️ **`migrate` / `seed` 只在 `test` profile** ⇒ ⇒ ⇒
日常 `docker compose up` **不**起它们 ⇒ ⇒ ⇒ ⇒（一次性任务不占日常车道）。
⇒ ⇒ ⇒ 但它们**抢车道锁**（`scripts/compose_lane_lock.sh`）⇒ ⇒ ⇒
抢不到 ⇒ ⇒ ⇒ 非零退出（防两个任务同时改同一套 schema）。

---

## 四、数据与一致性

| 主题 | 规则 | 位置 |
|---|---|---|
| **迁移** | Alembic；**改迁移必须手工核对 ORM 列同步** | `pcs-backend/alembic/versions/` |
| **漂移闸门** | `uv run alembic check`（退出码 **255** ≠ 1）⇒ ⇒ ⇒ **两库各跑一次、独立进程** | `CLAUDE.md`「测试前检查」 |
| **事务** | 业务写操作走 `app/core/commit_or_rollback.py` ⇒ ⇒ ⇒ **异常必回滚** | `app/core/` |
| **并发编辑** | 乐观并发令牌（乐观锁）+ 扫描空哈希的并发自检 | `app/services/edit_lock.py` |
| **单测数据源** | **内存 SQLite**（`sqlite+aiosqlite:///:memory:` + ORM metadata 建表）⇒ ⇒ ⇒ **不读 Postgres / 不读迁移产物** | `tests/conftest.py` |
| **PG 车道** | **唯一入口** `bash scripts/pytest_pg.sh` ⇒ ⇒ ⇒ `pg` marker 用例平时被**静默跳过** ⇒ ⇒ ⇒ ⇒ 绿灯**证明不了**它们跑过 | `scripts/pytest_pg.sh` |

---

## 五、可观测性

| 面 | 手段 | 位置 |
|---|---|---|
| **指标** | `GET /metrics`（**服务根**，不是 `/api/v1/metrics`）⇒ ⇒ ⇒ 请求量 / 延迟 / 在飞数 / DB 池 / ARQ 队列深度 | `app/api/v1/metrics.py` · `app/core/metrics.py` |
| **指标标签** | 用**路由模板**（不是原始 URL）⇒ ⇒ ⇒ 基数有上界 | `app/core/metrics.py` |
| **指标鉴权** | 生产环境**未设 token ⇒ 503 fail-closed**（不是静默放行）⇒ ⇒ ⇒ 设置了 token 但不匹配 ⇒ 401 | `app/core/config.py::metrics_token` |
| **日志** | `trace_id` 贯穿（contextvar ⇒ 任意代码路径可读） | `app/core/logging.py` |
| **看板** | `pcs-overview`（8 面板：速率 / 5xx / P95 / 队列 / DB 池 / 状态机失败 / 在飞 / up） | `deploy/grafana/dashboards/pcs-overview.json` |
| **告警** | `BackendDown`（`up == 0` · 2 分钟 · critical）· `ArqQueueUnmeasurable` | `deploy/prometheus/rules.yml` |
| **健康检查** | `GET /api/v1/health`（存活）· `GET /api/v1/status`（**恒 200** · DB / Redis / worker / LDAP 分项） | `app/api/v1/health.py` · `status.py` |

---

## 六、前端结构

```
pcs-frontend/src/
├── api/        ← 每域一个 client（axios，baseURL=/api/v1）
├── components/ ← 复用组件
├── constants/  ← 常量
├── hooks/      ← 自定义 hook
├── layouts/    ← 布局
├── lib/        ← 纯函数工具
├── mocks/      ← MSW handlers（**mock 通道**；真后端通道由 vite proxy 切换）
├── pages/      ← 页面（按域分目录：admin / config / psychro / sim / wizard …）
├── store/      ← 状态（zustand）
├── styles/     ← 样式
└── types/      ← TS 类型
```

⚠️ **前端不得硬编码枚举 / 权限 / 字段** ⇒ ⇒ ⇒ 一切从 **OpenAPI + meta API** 取
⇒ ⇒ ⇒ 与 SPEC 冲突时**以 OpenAPI 为准**并登记 SPEC 修订。

---

## 七、相关文档

| 想知道 | 看哪 |
|---|---|
| 这个功能**为什么**这么做 | [`adr/README.md`](adr/README.md)（40 份决策） |
| 出问题了**怎么办** | [`RUNBOOK.md`](RUNBOOK.md) |
| **部署前**要做什么 | [`deploy-prerequisites.md`](deploy-prerequisites.md) |
| 我**怎么用** | [`manual/user-guide.md`](manual/user-guide.md) |
| 我**怎么管** | [`manual/admin-guide.md`](manual/admin-guide.md) |
| **报错了** | [`manual/faq.md`](manual/faq.md) |
| **代码怎么依赖** | [`architecture/module-dependencies.md`](architecture/module-dependencies.md) |
| 字段 / 枚举 / 权限 / 错误码 | [`PCS-UI-SPEC.md`](PCS-UI-SPEC.md) |
| 领域词汇 | [`../CONCEPTS.md`](../CONCEPTS.md) |
