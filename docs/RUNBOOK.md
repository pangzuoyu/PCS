# PCS Runbook（运维手册）

> **SPEC §3.2.6（P10-KT-001）交付物 ④「Runbook：日常运维 · 故障处理 · 应急」**
>
> ⚠️ **本册的「每条命令必须能跑」纪律**：下面每条命令都标了
> **✅ 已验（日期）** 或 **⚠️ 未验** ⇒ ⇒ ⇒ **未验的命令在用之前请先在测试环境跑一遍**。
> ⇒ ⇒ ⇒ 未验 ≠ 有错，只是**没在本机跑过**。
>
> ⚠️ **口令不要写命令行** ⇒ ⇒ ⇒ 所有连库命令都从 `.env` 的 `DATABASE_URL` 读
> ⇒ ⇒ ⇒ ⇒ `psql` 手工连库时**不要** `-W`（避免口令进 shell 历史）。

---

## 〇、速查表

| 我要…… | 去哪节 |
|---|---|
| 看服务是不是活着 | [§1.2 巡检](#12-日常巡检) |
| 后端起不来 / 一片 500 | [§2.1](#21-后端起不来或大面积-500) |
| 登录不上 / 登录后处处 404 | [§2.2](#22-登录失败或登录后处处-404) |
| 报表卡在「处理中」 | [§2.3](#23-报表卡在处理中或队列积压) |
| 迁移失败 / 怀疑 schema 漂移 | [§2.5](#25-迁移失败或怀疑-schema-漂移) |
| **开关 AI** | [§3.1](#31-ai_enabled-切换) |
| **AI 的 CIDR 校验报错** | [§3.2](#32-cidr-校验失败) |
| **pgvector 迁移失败** | [§3.3](#33-pgvector-迁移失败) |
| **PgBouncer 故障** | [§3.4](#34-pgbouncer-故障) |
| **从备份恢复** | [§3.5](#35-备份恢复) |
| **回滚一个版本** | [§3.6](#36-回滚) |

---

## 一、日常运维

### 1.1 起停

#### 本地开发（宿主直接跑）

```bash
cd pcs-backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000   # ✅ 已验（2026-11-30 · `alembic current` / 测试跑通）
uv run arq app.workers.worker.WorkerSettings              # ⚠️ 未验（需 Redis 在跑）
```

⚠️ **`--host 0.0.0.0` 不是可选项** ⇒ ⇒ ⇒ uvicorn 默认只绑 `127.0.0.1`
⇒ ⇒ ⇒ ⇒ 容器（Prometheus）经 host-gateway 访问宿主的 127.0.0.1 **连不上**
⇒ ⇒ ⇒ ⇒ 抓取目标永远 down ⇒ ⇒ ⇒ ⇒ 指标告警全哑。

#### 前端

```bash
cd pcs-frontend
npm run dev        # 5173
```

#### 真后端通道（E2E 车道的后端）· mock 登录开关

```bash
cd pcs-backend
bash scripts/serve_e2e_backend.sh                        # 默认：mock 登录**开**
PCS_ENABLE_MOCK_LOGIN=false bash scripts/serve_e2e_backend.sh   # 关掉 mock 登录
```

⚠️ **默认是开**（`${PCS_ENABLE_MOCK_LOGIN:-true}`）⇒ ⇒ ⇒ 车道既有行为不变
⇒ ⇒ ⇒ 但**外部能关**（`TODO-290` · 裁决 A6 的「通道开关」那一半）
⇒ ⇒ ⇒ 关掉后 mock 登录端点返回 **403 `MOCK_DISABLED`**（**不是 404**）
⇒ ⇒ ⇒ ⇒ 那条路只走 **LDAP**（用户名 / 口令）。

⚠️⚠️ **已知缺口 / 上线前待定**：前端 `LoginPage` **只有 mock 登录表单** ⇒ ⇒ ⇒ **真通道下前端
仍填不了 LDAP 口令** ⇒ ⇒ ⇒ 「关掉 mock」只能从**接口层**用（curl / Swagger）
⇒ ⇒ ⇒ 真实 LDAP 表单**推迟到上线前**再定交互（裁决 2026-12-19）⇒ 见 [§1.5](#15-上线前待定--已知运营缺口)。

#### 依赖服务（compose）

```bash
docker compose -f docker-compose.yml up -d postgres redis   # ✅ 已验（2026-11-30 · 当时在跑）
docker compose -f docker-compose.yml ps                    # ✅ 已验（2026-11-30）
docker compose -f docker-compose.yml up -d prometheus grafana  # ✅ 已验（2026-11-30 · 当时在跑）
```

⚠️ **`postgres-pgtest` 不在默认 profile** ⇒ ⇒ ⇒ 起它要 `--profile pg` 或 `--profile test`
⇒ ⇒ ⇒ ⇒ `depends_on` **不会**隐式启动不在启用 profile 内的服务。

### 1.2 日常巡检

| 看什么 | 怎么看 | 正常值 |
|---|---|---|
| **存活** | `curl -s localhost:8000/api/v1/health` | 200 |
| **分项状态**（DB / Redis / worker / LDAP） | `curl -s localhost:8000/api/v1/status` | **恒 200**（设计如此）⇒ ⇒ ⇒ 看 `body` 里的分项，**不是看状态码** |
| **指标** | `curl -s localhost:8000/metrics \| grep pcs_` | 有输出 |
| **队列深度** | 指标里的 `pcs_arq_queue_depth` | 无积压 |
| **DB 连接池** | `pcs_db_pool_checkedout` vs `pcs_db_pool_size` | 未打满 |
| **看板** | Grafana `pcs-overview`（8 面板） | 无红 |

⚠️ **`/api/v1/status` 恒 200 是**承诺**，不是故障 ⇒ ⇒ ⇒
它只解 JWT、**不查库**（`current_user_no_db_check`）⇒ ⇒ ⇒
**DB 挂了状态页仍然可用** ⇒ ⇒ ⇒ ⇒ 这正是它的用途 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 看到 200 **不代表服务健康** ⇒ ⇒ ⇒ ⇒ 必须看 body 的分项。

⚠️ **生产必须配 `METRICS_TOKEN`** ⇒ ⇒ ⇒ 没配 ⇒ ⇒ ⇒ `/metrics` 返回 **503**
（fail-closed，不是静默放行）⇒ ⇒ ⇒ 配了但令牌不对 ⇒ ⇒ ⇒ 401。

### 1.3 日志

- **本地**：uvicorn 直接打在终端。
- **容器**：`docker compose logs -f <service>`。
- **trace_id**：每个 HTTP 请求一个 UUID hex ⇒ ⇒ ⇒ 贯穿日志（contextvar）
  ⇒ ⇒ ⇒ 排查时用 trace_id 串起一条请求的多行日志。

### 1.4 备份（手动 · ⚠️ 无周期机制）

```bash
cd pcs-backend
mkdir -p ../backups
uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump   # ✅ 实测通过（2026-12-01 · F5-T2 · 7 秒）
```

⇒ ⇒ ⇒ `--keep-dump` 指定的文件**不会被删** ⇒ ⇒ ⇒ 那是**可留存的恢复点**
⇒ ⇒ ⇒ 恢复步骤见 [§3.5](#35-备份恢复)。

⚠️⚠️ **无周期备份（已裁决暂不做）**：

- 上面的命令**要人去跑** ⇒ ⇒ ⇒ 全仓**没有** cron / systemd timer / 备份服务
  ⇒ ⇒ ⇒ ⇒ **RPO 无界**（SPEC §3.2.7 要求 **≤ 30 min**）⇒ ⇒ ⇒ 作为**已知风险保留**（裁决 2026-12-11 / 2026-12-19）
- **恢复**那一侧是好的（F5-T2 实测 **7 秒** ⇒ 远低于 RTO ≤ 2h）
  ⇒ ⇒ ⇒ ⇒ **缺的只有「多久备一次」**（周期 · 保留策略 · 存哪 ⇒ ⇒ ⇒ 同机 = 同一次故障就没了）
- **上线前**由运营决定是否在外层加 cron/timer、保留期与异地存放，并在 Go/No-Go 中签认（见 [§1.5](#15-上线前待定--已知运营缺口)）。

### 1.5 上线前待定 / 已知运营缺口

⚠️ 以下事项**已裁决，不挂开发 TODO**；上线前由 IT / 运营 / 发布负责人确定或签认：

| 事项 | 现状 / 裁决 | 上线前动作 |
|---|---|---|
| **应急联系人 / Go-No-Go 签字人** | 模板已备（`release-checklist.md` §四），真实人员**不代填** | 实际负责人填值班、升级、备份/告警接收人、上线批准人 |
| **周期备份 / RPO** | 裁决暂不做周期备份；仅手动命令，**RPO 无界**为已知风险（[§1.4](#14-备份手动--无周期机制)）| 运营决定调度/保留/异地并签认；恢复演练照常保留恢复点 |
| **告警静默 / 升级** | 裁决不装 Alertmanager；无 silence；告警只在 Prometheus 面板，**不会自动通知**（[§2.6](#26-监控栈prometheus--grafana不可用)）| 落实人工巡检与接收人；上线前签认无自动外发路径 |
| **内网 CIDR 清单（真开 AI 前）** | 机制已完整；网段清单待 IT 提供（[§3.2](#32-cidr-校验失败)）| IT 给真实网段 ⇒ 写 `INTERNAL_CIDRS` 并重启；只填 AI 服务真实网段 |
| **pgvector / embedding 维度** | 扩展、`vector` 列与迁移 `p10_028` 已落，列不锁维度，当前零 embedding 调用（[§3.3](#33-pgvector-迁移失败)）| 真正接入 embedding 时按所选模型定维度 |
| **真实 LDAP 前端表单** | 本阶段前端仅 mock 表单；真后端通道只能接口层登录（[§1.1](#11-起停)）| 上线前确定用户名/口令交互并补前端表单 |

---

## 二、故障处理（按症状）

### 2.1 后端起不来或大面积 500

**先看启动日志的三类硬失败**（都是 **fail-fast**，故意不让它半死不活地跑）：

| 启动时看到 | 含义 | 处置 |
|---|---|---|
| `SECRET_KEY 环境变量必须在 production 设置` | 生产没配密钥 | 配 `SECRET_KEY`（≥32 字节强随机）|
| `非法的内网 CIDR 配置：…` | `INTERNAL_CIDRS` 写错 | 见 [§3.2](#32-cidr-校验失败) |
| `CORS …` 自检失败 | 生产 CORS 配置不合格 | 修 `cors_allow_origins` |

**大面积 500 的排查顺序**：

```bash
cd pcs-backend
docker compose -f docker-compose.yml ps          # ✅ 已验（2026-11-30）
uv run alembic current                            # ✅ 已验（2026-12-20 · 本机 = p10_035 (head)；2026-11-30 旧记录为 p10_007）
```

⇒ ⇒ ⇒ 本机实测 revision = **`p10_035 (head)`** ⇒ ⇒ ⇒ 与 code 侧一致
⇒ ⇒ ⇒ 若你的环境**落后** ⇒ ⇒ ⇒ 先 [§2.5](#25-迁移失败或怀疑-schema-漂移)。

### 2.2 登录失败或登录后处处 404

⚠️ **这是本系统最容易误判的一类故障** ⇒ ⇒ ⇒ 「404」在这里**不是**「东西不存在」
⇒ ⇒ ⇒ ⇒ 而是「**你没这个项目的授权**」⇒ ⇒ ⇒ ⇒ 与「不存在」**逐字同形**
⇒ ⇒ ⇒ ⇒ ⇒ 枚举不出 UUID，但**用不了**。

**排查顺序**：

1. **遗留账号行**（登录用 id 是派生值 `uuid5(NAMESPACE_DNS, username)`）：

   ```bash
   cd pcs-backend
   uv run python scripts/migrate_legacy_user_ids.py --dry-run   # ⚠️ 未验（脚本存在 · 需连库）
   ```

   ⇒ ⇒ ⇒ 输出「没有遗留账号」= 通过
   ⇒ ⇒ ⇒ ⚠️ 若有遗留行 ⇒ ⇒ ⇒ 登录时建行撞唯一约束 ⇒ ⇒ ⇒ 显式 **409 `USER_ID_CONFLICT`**
   ⇒ ⇒ ⇒ ⇒ 而那个用户**处处 404**。

2. **项目授权行**（物流面 20 个端点/路径）：

   ```bash
   uv run python scripts/seed_user_project_access.py \
       --username alice --project <项目 UUID>     # ⚠️ 未验（脚本存在）
   ```

   ⇒ ⇒ ⇒ 脚本**幂等** ⇒ ⇒ ⇒ 可重复执行。
   ⇒ ⇒ ⇒ ⚠️ **mock 登录不落 `users` 表** ⇒ ⇒ ⇒ 开发环境的 alice / bob / carol / dan
   ⇒ ⇒ ⇒ ⇒ **必须**靠它拿授权 ⇒ ⇒ ⇒ ⇒ 否则 dev 前端**全站 404**（连列表页都空）。
   ⇒ ⇒ ⇒ ⇒ `POST /projects` 会**自动授权创建者**（无需手动 seed 自己建的项目）。

3. **mock 登录被闸住**：`PCS_ENABLE_MOCK_LOGIN` 默认 **false** ⇒ ⇒ ⇒ 双闸
   （① 非生产 ② 显式开）⇒ ⇒ ⇒ 生产**根本不存在**该端点。

### 2.3 报表卡在「处理中」或队列积压

| 现象 | 可能原因 | 处置 |
|---|---|---|
| 任务一直 `PENDING` | **worker 挂了** | `docker compose ps` 看 worker ⇒ ⇒ ⇒ 起它 |
| 任务一直 `PENDING`（worker 在跑）| ARQ 进程被 OOM kill ⇒ ⇒ ⇒ 任务卡死 | 等 cron 回收（**10 分钟一次**，阈值 15 分钟）⇒ ⇒ ⇒ ⇒ 手工可查 `reclaim_stale_report_tasks` |
| 任务 `FAILED` | 业务异常 | 看 worker 日志的 trace_id |
| 队列深度高 | worker 慢 / 死 | 看 `pcs_arq_queue_depth` 指标 + worker 日志 |

⚠️ **队列是持久状态** ⇒ ⇒ ⇒ Redis **挂了卷**（`redisdata`）
⇒ ⇒ ⇒ ⇒ 没挂卷的话 `docker compose down` 会把待执行的 job 一起清掉
⇒ ⇒ ⇒ ⇒ 而 API 已经回过 202 ⇒ ⇒ ⇒ ⇒ 那些任务就此凭空消失且无人知晓。

### 2.4 DB 连接池打满

- **池上限 = `pool_size + max_overflow`**（异步引擎：10 + 20；同步引擎：5 + 45）
  ⇒ ⇒ ⇒ 指标 `pcs_db_pool_size` 报的就是**上限**（不是 pool_size）。
- ⚠️ **`alembic check` / 迁移 / 备份**这类**长事务**会把池占满 ⇒ ⇒ ⇒ ⇒ 别和业务高峰撞。

### 2.5 迁移失败或怀疑 schema 漂移

```bash
cd pcs-backend
uv run alembic current     # DB 当前 revision   ✅ 已验（2026-12-20 · 本机 p10_035 (head)）
uv run alembic heads       # code 侧 head       ✅ 已验（2026-11-30 · p10_007）
uv run alembic check       # ORM ↔ 迁移漂移检查 ⚠️ 未验
```

⚠️⚠️ **`alembic check` 的四条读法，缺一条就会误判**：

1. **先确认它跑了** —— DB revision 落后 code head 时它**直接拒绝**
   （"Target database is not up to date"）⇒ ⇒ ⇒ 那是**检查失败**，不是通过
   ⇒ ⇒ ⇒ ⇒ ⇒ 历史上真有一次：守门**根本没跑**，却因为被堵住而**没报**。
2. **退出码是 255**，不是 1 ⇒ ⇒ ⇒ 按 `== 1` 写的封装会把真实检出当通过。
3. **它只在「当前连的那个库」上成立** ⇒ ⇒ ⇒ `pcs` 与 `pcs_test` **各跑一次**。
4. **「无输出」不等于「一致」** ⇒ ⇒ ⇒ `exit 0` 才是。

⚠️⚠️ **一库一个进程**（alembic 的 `settings` 是 **pydantic 缓存实例**
⇒ ⇒ 同一进程内第二次改 `DATABASE_URL` **不生效**）
⇒ ⇒ ⇒ ⇒ 两库各起独立进程 ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **且必须直查库的 `alembic_version`**，不能只信命令输出。

⚠️ **改迁移后必须手工核对 ORM 列同步** ⇒ ⇒ ⇒ 单测照绿、真库会炸
⇒ ⇒ ⇒ **缺表会红（可见）· 漂移会绿（不可见）** ⇒ ⇒ ⇒ 后者没有自动化能抓。

⚠️ **`ORM 里写 ForeignKey(..., use_alter=True)` 不会自己生成迁移**
⇒ ⇒ ⇒ 那条延迟迁移**得有人手写**，否则 DB 上压根没这个约束。

### 2.6 监控栈（Prometheus / Grafana）不可用

| 症状 | 处置 |
|---|---|
| Prometheus 容器起不来 | ⚠️ **`prometheus.yml` 是模板**（占位符 `__PCS_BACKEND_TARGET__`）⇒ ⇒ ⇒ 由 `deploy/prometheus/entrypoint.sh` 用 `sed` 渲染（busybox 镜像没有 `envsubst`）⇒ ⇒ ⇒ ⇒ YAML 缩进错 ⇒ ⇒ ⇒ Prometheus **拒绝启动** |
| 抓取目标 down | 后端没绑 `0.0.0.0`（见 [§1.1](#11-起停)）⇒ ⇒ ⇒ 或改 `PCS_BACKEND_TARGET` |
| Grafana 报 `Datasource provisioning error: data source not found` | 数据源现在**钉了 `uid: prometheus`** ⇒ ⇒ ⇒ 旧卷里那条 uid 是随机生成的 ⇒ ⇒ ⇒ ⇒ 处置：删旧卷（`docker compose down -v grafana`）或删掉旧数据源 |
| `ArqQueueUnmeasurable` 告警响 | 队列深度是 **scrape 时现读 Redis** ⇒ ⇒ ⇒ 读不到 ⇒ ⇒ ⇒ **序列不产出**（不是报 0）⇒ ⇒ ⇒ ⇒ 「测不到」与「真的是 0」可区分 |

⚠️ **告警规则共 6 条**（后端不可达 · 5xx 率 · P95 延迟 · 队列积压 · **队列测不到** · 状态机失败）
⇒ ⇒ ⇒ ⚠️ 本机 docker.io 不可达 ⇒ ⇒ ⇒ 6 条规则**未经 promtool 复核** ⇒ ⇒ ⇒ ⇒ 表达式改过要**手工**复核。

⚠️ **告警静默 / 升级路径不存在**（已裁决不装 Alertmanager）：`web.enable-admin-api=false` ⇒ silence API 404；
告警只落在 Prometheus `/alerts` 面板 ⇒ **需人工巡检/接收** ⇒ 见 [§1.5](#15-上线前待定--已知运营缺口)。

---

## 三、应急（**SPEC 点名的 6 条**）

### 3.1 AI_ENABLED 切换

⚠️⚠️ **AI 开关的单一真相源 = `system_settings.ai_enabled`**
⇒ ⇒ ⇒ **env 侧故意没有 `AI_ENABLED`**（偏离登记 D13）⇒ ⇒ ⇒
⇒ ⇒ ⇒ 两个开关只能 AND ⇒ ⇒ ⇒ 管理员在页面上翻了**却没生效**
⇒ ⇒ ⇒ ⇒ 「改了配置没用」是最难查的一类问题。

**开**（管理员在参数页改，或走 API）：

```bash
# 读当前值
curl -s -H "Authorization: Bearer $TOKEN" localhost:8000/api/v1/system-settings
# 改（PUT 整批）
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"settings":[{"key":"ai_enabled","value":true}]}' \
     localhost:8000/api/v1/system-settings
```

⚠️ **AI 端点在 P10 是「预留」** ⇒ ⇒ ⇒ 5 个端点**一律 501**
⇒ ⇒ ⇒ ⇒ 开关打开**不会**让 AI 真的工作 ⇒ ⇒ ⇒ 它的作用是
⇒ ⇒ ⇒ ⇒ 打开**启动校验**（见下）与**审计链路**。

**开 AI 前必须满足**（否则**启动即失败**，故意 fail-fast）：

| 检查 | 不满足的症状 |
|---|---|
| `ai_endpoint` 非空 | `AI_ENDPOINT_NOT_CONFIGURED`（503）|
| endpoint 解析到的 IP **落在 `INTERNAL_CIDRS` 内** | `AI_ENDPOINT_NOT_INTERNAL`（503）|

⇒ ⇒ ⇒ endpoint 取值顺序：`system_settings.ai_endpoint` ⇒ ⇒ ⇒ 为空则回退 env 的 `AI_ENDPOINT`。

**关**（把 `ai_enabled` 改回 `false` ⇒ ⇒ ⇒ 立即生效，**不需要重启**）。

### 3.2 CIDR 校验失败

**症状 A（启动就挂）**：

```
非法的内网 CIDR 配置：'10.0.0.0/33'（...）—— INTERNAL_CIDRS 必须是逗号分隔的 CIDR，例：10.0.0.0/8,192.168.0.0/16
```

⚠️ **这是配置写错** ⇒ ⇒ ⇒ **故意在启动时失败**（不是降级）
⇒ ⇒ ⇒ 因为「解析失败」与「解析到公网」处置**完全不同**
⇒ ⇒ ⇒ ⇒ 混成一个空列表 = 把两种故障压成一种。

**处置**：

1. 修 env `INTERNAL_CIDRS`（逗号分隔的 CIDR，例 `10.0.0.0/8,192.168.0.0/16`）
   ⇒ ⇒ ⇒ 改完**重启**（它是部署级配置）。
   ⚠️ **真实网段清单由 IT 上线前提供**；机制已完整，未拿到清单前不启用 AI（见 [§1.5](#15-上线前待定--已知运营缺口)）。
2. 解析在 **`app/core/ai_cidr.parse_cidrs`**（**单一解析点**）⇒ ⇒ ⇒
   非法值能报出清晰错误，而不是散落在各处各解析一次。

**症状 B（运行时 503）**：

| 错误码 | 含义 | 处置 |
|---|---|---|
| `AI_INTERNAL_CIDRS_INVALID` | `INTERNAL_CIDRS` 非法 | 同上 |
| `AI_ENDPOINT_NOT_INTERNAL` | endpoint 解析到的 IP **不在**内网 CIDR 内 | 改 endpoint 或放宽 CIDR |
| `AI_ENDPOINT_NOT_CONFIGURED` | 开了 AI 但没有 endpoint | 填 `ai_endpoint` |

⚠️ **endpoint 不在内网 ⇒ 503（拒绝）**，不是「先放行再说」⇒ ⇒ ⇒
这是 SPEC §2.5「私有化强制」⇒ ⇒ ⇒ **AI 永远不许打到公网**。

### 3.3 pgvector 迁移失败

⚠️ **本仓现在有 pgvector 依赖了**（2026-12-17 · 迁移 `p10_028`）：
⇒ ⇒ ⇒ 列**不锁维度**、当前无 embedding 调用；真正接入 embedding 时再按模型定维度（见 [§1.5](#15-上线前待定--已知运营缺口)）。
`document_chunks.embedding_vector` 列的 DB 类型是 **`vector`**（**不带 typmod**
⇒ ⇒ ⇒ 维度不锁 ⇒ ⇒ ⇒ 「维度后定」的裁决成立）⇒ ⇒ ⇒
⇒ ⇒ ⇒ `p10_028` 会**自己** `CREATE EXTENSION IF NOT EXISTS vector`
⇒ ⇒ ⇒ **但那需要 superuser** ⇒ ⇒ ⇒ 应用账号不是 superuser ⇒ ⇒ ⇒ 迁移**报人话错误**
⇒ ⇒ ⇒ ⇒ **不是静默跳过** ✓

**先分清是哪种**：

| 现象 | 判定 | 处置 |
|---|---|---|
| `must be superuser to create extension "vector"` | 库里**没有** `vector` 扩展，且应用账号不是 superuser | DBA 先 `CREATE EXTENSION IF NOT EXISTS vector;` ⇒ ⇒ ⇒ ⇒ 清单见 `docs/adr/signatures/dba-pgvector-install-request.md` ⇒ ⇒ ⇒ ⇒ 判定命令见 `docs/deploy-prerequisites.md`「附 · pgvector 扩展」 |
| `type "vector" does not exist` | 同上（扩展没装） | 同上 ⇒ ⇒ ⇒ ⇒ 再 `alembic upgrade head` |
| `btree_gist` 相关失败 | ⚠️ **本仓真实依赖的扩展** | 见下 |

⚠️ **`btree_gist` 是本仓真实需要的扩展**（`alembic/versions/p5_0_5_psv_multi_standard.py`
里 `CREATE EXTENSION IF NOT EXISTS btree_gist`）⇒ ⇒ ⇒
它装不上 ⇒ ⇒ ⇒ 那条迁移**必挂** ⇒ ⇒ ⇒ ⇒ 需要 DBA 先装
⇒ ⇒ ⇒ ⇒（历史：2026-09-16 为它**有意**装过一个 16 集群，见 `docs/adr/signatures/`）。

⚠️ **PG 扩展是 per-database 的** ⇒ ⇒ ⇒ 「在一个库里装过」**不覆盖**别的库
⇒ ⇒ ⇒ scratch 库（`test_alembic_roundtrip.py` 每次现建）也要能建
⇒ ⇒ ⇒ ⇒ 那正是 `p10_028` **自己建扩展**的原因（车道的实例里 `pcs` 是 superuser ✓）。

**通用处置（扩展类失败）**：

```bash
# 1. 先看当前 revision 与 code head 是否一致
cd pcs-backend
uv run alembic current
uv run alembic heads
# 2. 装扩展（需要超级用户）
psql -d pcs -c 'CREATE EXTENSION IF NOT EXISTS btree_gist;'
# 3. 重跑迁移（幂等）
uv run alembic upgrade head
# 4. 复核（注意退出码是 255 不是 1）
uv run alembic check
```

⚠️ **`alembic upgrade head` 只跑一遍** ⇒ ⇒ ⇒ 若中途失败，DB 停在半路
⇒ ⇒ ⇒ ⇒ **先 `alembic current` 看它停在哪个 revision** ⇒ ⇒ ⇒ ⇒ 别盲目重跑。

### 3.4 PgBouncer 故障

⚠️⚠️ **本仓的 compose 里**没有** PgBouncer 服务**
⇒ ⇒ ⇒ P10 SPEC 把它定成部署拓扑的一部分
（`edoburu/pgbouncer:1.22.1` · **transaction 池** · `max_prepared_statements=200` · 支撑 ≥200 并发）
⇒ ⇒ ⇒ ⇒ **本仓尚未落地该服务** ⇒ ⇒ ⇒ ⇒ 本节是**给部署了 PgBouncer 的环境**的处置。

**典型症状与处置**：

| 症状 | 判定 | 处置 |
|---|---|---|
| `server login failed: too many clients` | PgBouncer 达到 `max_client_conn` | 提 `max_client_conn` / `default_pool_size` |
| `prepared statement "s1" already exists` | **transaction 池**下服务端预处理语句没被清理 | 开 `max_prepared_statements=200`（SPEC 已定）⇒ ⇒ ⇒ ⇒ **不要**用 session 池糊过去 |
| `sorry, too many clients already` | 连接风暴打满 PgBouncer | 查后端池上限（[§2.4](#24-db-连接池打满)）⇒ ⇒ ⇒ ⇒ 长事务是元凶 |
| 连接超时 / `connect() failed` | PgBouncer 挂了或网络不通 | 起 PgBouncer ⇒ ⇒ ⇒ ⇒ ⚠️ **后端直连 PG 是退路**（改 `DATABASE_URL` 绕过池）⇒ ⇒ ⇒ ⇒ ⇒ 但会**绕过池的复用** ⇒ ⇒ ⇒ ⇒ ⇒ 高并发下**不要**这么干 |

⚠️ **绕过 PgBouncer 直连 PG** ⇒ ⇒ ⇒ 池参数（`pool_size` / `max_overflow`）会**直接打到 PG**
⇒ ⇒ ⇒ ⇒ 本仓异步引擎 `10 + 20 = 30` 条连接 ⇒ ⇒ ⇒ ⇒ 确认 PG 的 `max_connections` 够用再这么干。

⚠️ **本仓的连接池是 SQLAlchemy 侧的** ⇒ ⇒ ⇒ PgBouncer **transaction 池**下
⇒ ⇒ ⇒ ⇒ **事务内**的连接是独占的 ⇒ ⇒ ⇒ ⇒ ⇒ 事务越长 ⇒ ⇒ ⇒ ⇒ ⇒ 占用越久 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 池越小越容易打满。

### 3.5 备份恢复

⚠️ **恢复点从哪来** ⇒ ⇒ ⇒ `scripts/backup_restore_drill.py --keep-dump` 产出的 `.dump`
（演练脚本**自证**行数一致 ⇒ ⇒ ⇒ dump 可信）。

**流程**：

```bash
cd pcs-backend
# ① 演练 + 留恢复点（会 dump、恢复、比对行数、比对 revision）
uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump   # ⚠️ 未验（需 pg_dump/pg_restore · 本机已装）

# ② 真要恢复时：把 dump 灌回去
pg_restore -h <host> -p <port> -U <user> -d <db> --no-owner ../backups/<file>.dump   # ⚠️ 未验
```

⚠️⚠️ **恢复前必做**：

1. **先在演练库验一遍**（脚本就是干这个的）⇒ ⇒ ⇒ 别拿生产库当试验田。
2. **停写**（API + worker）⇒ ⇒ ⇒ 否则恢复后行数结论作废。
3. **确认恢复的 revision** ⇒ ⇒ ⇒ 脚本会核对：**恢复后的 revision 必须等于**
   **① code head ② 源库的 revision** ⇒ ⇒ ⇒ 两者都要相等。

⚠️ **演练脚本现在做 6 步**（不是 5）：dump 前记行数（`before`）⇒ ⇒ ⇒ 恢复后**重数**（`after`）
⇒ ⇒ ⇒ ⇒ **不一致 ⇒ 退出码 1** ⇒ ⇒ ⇒ ⇒ ⇒ 再比 revision ⇒ ⇒ ⇒ ⇒ ⇒ 再跑 `alembic check`。

### 3.6 回滚

> ✅ **本节已在 P10-F · F4-T4 真跑过一遍**（2026-12-01）⇒ ⇒ ⇒ 命令 + 输出见
> [`production-readiness-F4-evidence.md`](production-readiness-F4-evidence.md) ⇒ ⇒ ⇒
> 下面标「**实测**」的都是**真跑过**的（不是「按步骤跑通」）。

#### 回滚**代码**（不碰 schema）

```bash
cd pcs-backend
git log --oneline -10                  # 找到要回到的 commit
git revert <commit>                   # ✅ 实测可用（推荐：revert 而不是 reset）
```

⚠️ **不要 `git reset --hard`**（丢未提交的工作）⇒ ⇒ ⇒ ⇒ 用 `revert` 生成反向提交
⇒ ⇒ ⇒ ⇒ ⇒ 历史可追溯 ⇒ ⇒ ⇒ ⇒ ⇒ 这在有 CI 闸门的仓里是硬要求。

⚠️⚠️ **哈希回填后不能只回滚代码**：`backfill_data_sheet_json_record_hash.py`
把 `record_hash` / 血缘 `change_diff_json.hash` / `content_hash` 刷成了
**含 `data_sheet_json` 列**的新载荷 ⇒ 只 `git revert` 代码而不退 schema/不恢复备份
⇒ 旧代码重算哈希时缺列 ⇒ **误报 `hash_changed` / STALE / 409 `RECORD_EDIT_CONFLICT`**。
⇒ ⇒ ⇒ 要么**代码 + schema 一致回退**（逐版本 `alembic downgrade`），要么**恢复部署前 dump**。
`p10_029` 的 `downgrade()` 是空操作（旧 `DESIGN`/`PUBLISHED`/`DRAFT` 无法恢复）。

⚠️ **本仓的纪律**：**不在 agent 会话里 `git checkout <commit> --detach`**
⇒ ⇒ ⇒ 历史上切 HEAD 把会话卡死过 ⇒ ⇒ ⇒ ⇒ 要验某个 commit ⇒ ⇒ ⇒ ⇒ ⇒ **用 worktree 或新克隆**。

⚠️⚠️ **实测踩到的坑（新克隆里 revert 会失败）**：

- 本仓的 `user.name` / `user.email` 是**仓库级配置**（`git config --local`）
  ⇒ ⇒ ⇒ **新克隆里没有** ⇒ ⇒ ⇒ `git revert` 直接报
  `fatal: 无法自动探测邮件地址` ⇒ ⇒ ⇒ **revert 失败**。
- ⚠️ **更要命的是**：它在**提交之前**失败 ⇒ ⇒ ⇒ 但**工作区已经被改了**
  （反向修改已进暂存区）⇒ ⇒ ⇒ ⇒ 再跑一次 `git revert` ⇒ ⇒ ⇒
  报 `error: 您的本地修改将被 还原 覆盖` ⇒ ⇒ ⇒ ⇒ ⇒ **看起来像「revert 不能用」**
  ⇒ ⇒ ⇒ ⇒ 其实是「上一次的残留还没清」。
- ⇒ ⇒ ⇒ **正解**：先配身份，再清残留：
  ```bash
  git config user.name  "<你的名字>"
  git config user.email "<你的邮箱>"
  git reset --hard HEAD     # ⚠️ 只在**演练克隆**里做（会丢未提交的工作）
  git revert --no-edit <commit>
  ```

#### 回滚**迁移**（改 schema）

```bash
cd pcs-backend
uv run alembic current                              # 先看现在在哪
uv run alembic history --verbose                    # 看清这条链
uv run alembic downgrade -1                         # 退一版   ✅ 实测可用
```

⚠️⚠️ **回滚迁移前必做**：

1. **先留恢复点**（[§1.4](#14-备份周期)）⇒ ⇒ ⇒ 有些迁移是**删行式**的 ⇒ ⇒ ⇒ **不可回滚**。
2. **确认降级路径存在** ⇒ ⇒ ⇒ 很多迁移只写了 `upgrade` ⇒ ⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ ⇒ `downgrade()` 是 `pass` ⇒ ⇒ ⇒ ⇒ ⇒ **退不回去** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能靠备份恢复。
3. **降级后必须复核**：
   ```bash
   uv run alembic current      # 确认 revision 真变了（别只信命令输出）
   uv run alembic check        # 退出码 255 = 真有漂移
   ```
4. ⚠️ **一库一个进程**（[§2.5](#25-迁移失败或怀疑-schema-漂移)）。

⚠️⚠️⚠️ **实测结论（2026-12-01 · F4-T5）—— `downgrade base` 走不到底**：

- 整链 **146** 条迁移里，**143** 条的 `downgrade()` 有实际动作、**3** 条是空操作
  （`pass` ⇒ ⇒ ⇒ revision 会退、schema 不会退）、**1** 条**显式拒绝**
  （`p3sim_stream_sign_status_extend` ⇒ ⇒ ⇒ `NotImplementedError`：
  「PG enum ADD VALUE 不可逆」）。
- ⇒ ⇒ ⇒ **`alembic downgrade base` 必然失败**（实测：退到第 116 条时炸）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **回滚只能逐版本退**（`downgrade -1` 循环）⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 退到哪一版**由人定**，别指望一条命令回到原点。
- ✅ **好消息**：PostgreSQL 是**事务性 DDL** + alembic 一次 `downgrade` 跑**一个事务**
  ⇒ ⇒ ⇒ ⇒ 上面那次失败**整个回滚**（实测当时：revision 仍是 `p10_007`、109 张表原样在；当前 head 为 `p10_035`）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不会留下「半截 schema」** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 这是安全网。

#### 回滚**镜像**（换部署物）

```bash
# 演练过的手法（2026-12-01 · F4-T4）：两个 tag 换着起 + 健康探针
docker run --rm -d --name pcs-drill --network host \
    -e ENV=production -e SECRET_KEY=... -e DATABASE_URL=... \
    pcs-backend:<上一个 tag> uvicorn app.main:app --host 127.0.0.1 --port 8011
curl -s http://127.0.0.1:8011/api/v1/health     # ⇒ {"status":"ok","database":"up",...}
```

⚠️ **`/api/v1/health` 恒 200**（职责是**报告**不是**拒绝**）⇒ ⇒ ⇒
**别只看 HTTP 码** ⇒ ⇒ ⇒ 要看 body 里的 `status` / `database` 两个字段。

---

## 四、发布流程（简版）

⚠️ 完整清单在 [`deploy-prerequisites.md`](deploy-prerequisites.md)（**每个环境各跑一次**）。

**有序序列**：冻结写库（停 API + worker）→ 留恢复点 → 阻断预检（`version_purpose`
零容忍、pgvector 可用、`document_chunks` 坏 embedding=0、alembic 无漂移）→
`alembic upgrade head` → 迁移后验证 → 回填 / seed → 启动新镜像 → 5 分钟内复核。
⚠️ **脚本顺序依赖迁移**：`seed_equip_list_issuance_matrix.py` 需 `p10_030`；
`backfill_data_sheet_json_record_hash.py` 需 `p10_031` + `p10_032` 已升级。

```bash
cd pcs-backend
# ① 冻结写库后留恢复点（演练会校验无并发写）
uv run python scripts/backup_restore_drill.py --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
# ② 阻断预检（详见 deploy-prerequisites.md「③ 前预检」；不通过就停）
uv run alembic current && uv run alembic heads          # 单 head p10_035
# ③ 迁移（单 PG 事务）
uv run alembic upgrade head
# ④ 迁移后验证（每个库独立进程）：current / heads / check exit 0 + 直查列/词表
uv run alembic current && uv run alembic check
# ⑤ 遗留账号迁移 + 无遗留账号行
uv run python scripts/migrate_legacy_user_ids.py --dry-run && uv run python scripts/migrate_legacy_user_ids.py
uv run python scripts/migrate_legacy_user_ids.py --dry-run
# ⑥ seed 授权行（每个实际使用者）
uv run python scripts/seed_user_project_access.py --username alice --project <UUID>
# ⑦ 存量数据回填 / 绑定 seed（先 dry-run 再真跑；顺序：大气压三件 → 签发绑定 → data_sheet_json 哈希）
uv run python scripts/backfill_atmosphere_pa.py --dry-run
uv run python scripts/backfill_calc_results_atmosphere_pa.py --dry-run
uv run python scripts/backfill_calc_results_atmosphere_source.py --dry-run
uv run python scripts/seed_equip_list_issuance_matrix.py --all --dry-run
uv run python scripts/backfill_data_sheet_json_record_hash.py --dry-run
# ⑧ 启动新 API + worker 镜像；5 分钟内按 deploy-prerequisites「部署后验证」复核
```

⚠️ **`backfill_data_sheet_json_record_hash.py` 运维特征**：一次性把全部行读入内存、
对最新血缘逐行查询（N+1）、**整个回填在单个事务内** ⇒ ⇒ ⇒ **必须在停写窗口内跑**；
大库先评估内存与锁时长。⚠️ **哈希回填后只回滚代码会导致假 `hash_changed` / STALE /
409 `RECORD_EDIT_CONFLICT`** ⇒ 回滚要么代码+schema 一致退版，要么恢复部署前 dump。

⚠️ **第 ④ 条必须两库各跑一次**（`pcs` / `pcs_test`）⇒ ⇒ ⇒
**一库一个进程** ⇒ ⇒ ⇒ ⇒ 且**直查库**确认 revision 真的变了
⇒ ⇒ ⇒ ⇒ （历史上「两库都到 head 且 check exit 0」是**假证据** ⇒ ⇒ ⇒ ⇒ 第二库其实停在旧 revision）。

---

## 五、环境变量速查

| 变量 | 作用 | 默认 | 改了要重启？ |
|---|---|---|---|
| `ENV` | `production` ⇒ 生产模式（挂 mock 路由？**不挂**）| 非 production | ✅ |
| `SECRET_KEY` | JWT 密钥（生产必填，≥32 字节）| 开发自动生成 | ✅ |
| `INTERNAL_CIDRS` | 内网 CIDR 串（逗号分隔）⇒ ⇒ AI endpoint 必须落在里面 | `""` | ✅ |
| `AI_ENDPOINT` | AI 服务端点（回退值；DB 里的 `ai_endpoint` 优先）| `None` | ✅ |
| `AI_MASK_PERSON_NAME` | 人名脱敏开关 | `false` | ✅ |
| `METRICS_TOKEN` | `/metrics` 的 Bearer 令牌（生产不配 ⇒ 503）| `None` | ✅ |
| `PCS_ENABLE_MOCK_LOGIN` | mock 登录开关（**双闸**之一）| `false` | ✅ |
| `DATABASE_URL` | 数据库连接串（**口令别写命令行**）| — | ✅ |

---

## 关联

- **架构**：[`ARCHITECTURE.md`](ARCHITECTURE.md) · **部署前置**：[`deploy-prerequisites.md`](deploy-prerequisites.md)
- **决策**：[`adr/README.md`](adr/README.md) · **UI 契约**：[`PCS-UI-SPEC.md`](PCS-UI-SPEC.md)
- **管理员手册**：[`manual/admin-guide.md`](manual/admin-guide.md) · **FAQ**：[`manual/faq.md`](manual/faq.md)
- **计划**：`docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`（监控栈）
  · `docs/superpowers/plans/2026-11-30-p10-batch-e-docs-knowledge-transfer.md`（本册）
