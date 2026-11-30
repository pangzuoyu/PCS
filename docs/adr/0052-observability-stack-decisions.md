# ADR-0052：观测栈的三条长期决策 —— `/metrics` 生产 fail-closed · `/status` 恒 200 · 车道锁同一 inode

- Status: **accepted**（2026-11-30 · 补 P10-E「补齐审计」第 8 行 · `TODOS.md` TODO-214）
- Date: 2026-11-30（决策发生于 2026-11-23~25 · P10-C 批）
- Deciders: PCS 架构组（单人开发，用户裁决）
- Consulted: `app/api/v1/metrics.py`、`app/core/config.py`、`app/api/v1/status.py`、
  `app/api/v1/auth.py`、`pcs-backend/scripts/compose_lane_lock.sh`、
  `pcs-backend/scripts/pytest_pg.sh`、`docker-compose.yml`
- Informed: 前端 `/status` 页（`src/pages/system/StatusPage.tsx`）· 部署与运维
  （`docs/deploy-prerequisites.md` · `docs/RUNBOOK.md`）
- Supersedes: —
- Superseded by: —
- Related: ADR-0047（workflow_progress 观测层）· ADR-0049（通知与待办数据模型）·
  SPEC §3.2.7（生产就绪）· `TODOS.md` TODO-214（本文的来由）· TODO-163（容器侧车道锁）·
  TODO-212（生产镜像未在本机重建）
- 状态说明：本文是**事后补记**（决策在 2026-11-23~25，本文在 2026-11-30）
  ⇒ ⇒ ⇒ ⇒ ⇒ 当时的三条决策**都已被评审逐条打过**（P10-C 评审批 29 条修复 · `cbb305d2`）
  ⇒ ⇒ ⇒ ⇒ ⇒ 下面的**权衡与证据**取自**评审原始发现**（`.wolf/buglog.json` 的
  bug-2227 / 2202 / 2219 / 2220 / 2233 / 2178）与**代码 docstring**
  ⇒ ⇒ ⇒ ⇒ ⇒ **不是**事后凭记忆编的。

---

## 背景

P10-C（部署与可观测性 · 2026-11-25 闭环）落地了三个**长期性**决策
⇒ ⇒ ⇒ 它们此前只落在**代码 docstring + 计划文件**里
⇒ ⇒ ⇒ ⇒ ⇒ 半年后要查「为什么状态页恒 200」⇒ ⇒ ⇒ 只能翻计划文件
⇒ ⇒ ⇒ ⇒ ⇒ 而计划文件会**被下一批的批次覆盖掉**。

三条决策的共同形状：**都在「可观测性」与「可用性 / 隔离」之间做取舍**
⇒ ⇒ ⇒ 且**每一条都有一个「看起来更省事、但更危险」的备选**
⇒ ⇒ ⇒ ⇒ ⇒ 把备选和否决理由写下来 ⇒ ⇒ ⇒ ⇒ ⇒ 后人才能判断**前提有没有变**。

---

## 决策

### D1 · `/metrics` 在生产里**没配令牌 ⇒ 503**（fail-closed），不是「先放开着」

`GET /metrics`（`app/api/v1/metrics.py`）的闸 = **共享密钥** `METRICS_TOKEN`：

| 环境 | `METRICS_TOKEN` | 行为 |
|---|---|---|
| 开发（`ENV != production`）| 留空 | **不拦**（本地 Prometheus 直接抓）|
| 开发 | 设了 | 要 `Authorization: Bearer <token>` |
| **生产** | **留空** | **503**（fail-closed）|
| 生产 | 设了 | 要 Bearer 令牌（`secrets.compare_digest` 常量时间比较）|

**为什么不是「没配就放开」**：

- `/metrics` **原来无鉴权**，理由是「只暴露计数器与延迟 ⇒ ⇒ 不映射到宿主端口
  ⇒ ⇒ 只在容器内网可达」⇒ ⇒ ⇒ **那个前提在本批引入的部署里不成立**
  —— 生产镜像绑 `0.0.0.0:8000` 且业务 API **必须**发布 ⇒ ⇒ ⇒ `/metrics`
  跟着一起发布 ⇒ ⇒ ⇒ 凡能访问宿主 8000 的（**整个局域网**）都读得到；
- 它是**侦察面**：`pcs_http_requests_total` 的 `path` 标签
  **枚举了每一条 API 路由模板** ⇒ ⇒ ⇒ 相当于一张拓扑图
  ⇒ ⇒ ⇒ 另有错误率 / 延迟分位 / DB 池规格 / 队列深度；
- ⇒ ⇒ ⇒ **fail-closed 的收益**：运维一看 503 就知道「**要配令牌**」
  ⇒ ⇒ ⇒ 而不是「指标怎么没了」（那两种现象长得一样 ⇒ ⇒ ⇒ 排查成本天差地别）。

**为什么「开发环境留空 ⇒ 不拦」是安全的**：开发态没有生产拓扑可泄漏
⇒ ⇒ ⇒ 且本地 Prometheus 需要零配置就能抓 ⇒ ⇒ ⇒ 闸若在开发也 fail-closed
⇒ ⇒ ⇒ ⇒ 「忘了配令牌」会变成**本地起不来** ⇒ ⇒ ⇒ ⇒ 反而让人绕过闸。

**被否决的替代方案**

| 方案 | 为什么否决 |
|---|---|
| 生产**没配也放开**（fail-open）| 与「显式失败」相反 ⇒ ⇒ ⇒ 指标消失时无法区分「没配令牌」与「后端挂了」⇒ ⇒ ⇒ 排查成本不可接受 |
| 生产**强制 401**（而非 503）| 401 的语义是「**你的令牌不对**」⇒ ⇒ ⇒ 而这里的真相是「**服务没配好**」⇒ ⇒ ⇒ 503 + 明确文案更贴 |
| **不校验令牌**（只在内网可达时可信）| 生产部署形态**已经变了**（绑 0.0.0.0 + 必须发布）⇒ ⇒ ⇒ 旧前提不再成立 |
| 把 `/metrics` 挪到**独立端口** | 一次多一个端口 ⇒ ⇒ ⇒ 一次多一套发布 / 网络策略 ⇒ ⇒ ⇒ 与「共享密钥」相比**成本高、收益是同一条** |
| `/metrics` **登记进 OpenAPI** | 它**不是业务契约** ⇒ ⇒ ⇒ 进契约会让前端类型生成多一个端点 ⇒ ⇒ ⇒ ⇒ `include_in_schema=False` ⇒ ⇒ ⇒ 契约零变化 |

### D2 · `/status` **恒 200**（组件挂了也 200），且**与 DB 解耦**

`GET /api/v1/status`（`app/api/v1/status.py`）= **给人看的**状态页
⇒ ⇒ ⇒ 与 `/health`（**liveness probe**）**分成两个端点**。

**恒 200 的含义（范围要说死）**：

- **组件**（DB / Redis / LDAP / worker / 队列）挂了 ⇒ ⇒ ⇒ **仍 200**
  ⇒ ⇒ ⇒ 那个组件的 `status` 字段才是红的 ⇒ ⇒ ⇒ 页面本身**必须能打开**
  ⇒ ⇒ ⇒ 否则「Redis 挂了」这件事**根本显示不出来**（页面都打不开）；
- **没登录** ⇒ ⇒ ⇒ **仍 401** ⇒ ⇒ ⇒ ⇒ ⇒ 两个「恒 200」说的是**不同的事**。

**为什么鉴权与 DB 解耦**（`app/api/v1/auth.py::current_user_no_db_check`）：

- 「只读 ⇒ ⇒ 无需角色闸」被读成了「**无需登录**」⇒ ⇒ ⇒ 端点匿名可读
  ⇒ ⇒ ⇒ 队列深度 / worker 心跳 / LDAP 主机 / DB 与 Redis 延迟
  ⇒ ⇒ ⇒ 等于给外人一张**内部拓扑图** ⇒ ⇒ ⇒ ⇒ 所以**必须登录**；
- 但**普通**鉴权依赖 `current_user` 会查 `users` 表（`is_account_disabled`）
  ⇒ ⇒ ⇒ DB 异常 ⇒ ⇒ ⇒ 依赖解析失败 ⇒ ⇒ ⇒ 落到全局 500 handler
  ⇒ ⇒ ⇒ ⇒ ⇒ 那时 **`database.status == 'down'` 这个分支在真实 DB 故障下不可达**
  ⇒ ⇒ ⇒ ⇒ ⇒ 状态页恰恰在**最需要它的时候**打不开 ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 所以鉴权**只解 JWT、不查库**。

**为什么 `/status` 不复用 `/health`**（ADR-0049 §⑥ 约束 1）：
`/health` **已经在同步探测 DB** ⇒ ⇒ ⇒ 再叠一个阻塞依赖（Redis / LDAP）
⇒ ⇒ ⇒ 会拖慢探针 ⇒ ⇒ ⇒ Redis 抖动时探针超时 ⇒ ⇒ ⇒ **服务重启循环**
⇒ ⇒ ⇒ ⇒ ⇒ `/status` 慢一点没关系（**人点的**，不是探针）。

**被否决的替代方案**

| 方案 | 为什么否决 |
|---|---|
| `/status` **复用 `/health`** | 探针被拖慢 ⇒ ⇒ ⇒ **服务重启循环**（ADR-0049 §⑥ 约束 1）|
| 组件挂了 ⇒ ⇒ 返 **503** | 页面打不开 ⇒ ⇒ ⇒ 「哪个组件坏了」这条信息**丢失** ⇒ ⇒ ⇒ 状态页的职责是**报告**不是**拒绝** |
| `/status` **匿名可读** | 队列深度 / 心跳 / LDAP 主机 = 内部拓扑图 ⇒ ⇒ ⇒ ⇒ 必须登录 |
| `/status` 用**普通** `current_user`（查库）| DB 挂了 ⇒ ⇒ ⇒ 500 ⇒ ⇒ ⇒ **恰恰在最需要时打不开** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ |
| 恒 200 **包括匿名** | 「恒 200」说的是**组件**状态 ⇒ ⇒ ⇒ 不是**身份**状态 ⇒ ⇒ ⇒ 两者混起来就漏了 |

### D3 · 车道锁**同一 inode**（宿主与容器互斥），锁文件在**项目内**

`flock` 锁的是**inode** ⇒ ⇒ ⇒ ⇒ **锁文件路径必须与挂载路径一致**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 宿主与容器**指向同一个文件** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 互斥才成立。

- 宿主侧：`pcs-backend/.tmp/lane.lock`（`scripts/pytest_pg.sh` · `compose_test_stack.sh`）；
- 容器侧：默认 `/app/.tmp/lane.lock` ⇒ ⇒ ⇒ compose **bind mount**
  `./pcs-backend/.tmp:/app/.tmp` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **同一 inode**。

**为什么锁文件在项目内、不在 `/tmp`**：锁放在 `/tmp` ⇒ ⇒ ⇒ 被清理后
**inode 换新** ⇒ ⇒ ⇒ 正在跑的车道的锁对新车道**不可见** ⇒ ⇒ ⇒ 互斥
**静默失效** ⇒ ⇒ ⇒ 两条车道并发建 schema ⇒ ⇒ ⇒ 症状是「**偶发卡住**」
（不是报错 ⇒ ⇒ ⇒ 极难定位）。

**为什么容器也要抢这把锁**：**直接** `docker compose run --rm seed`
**绕过**宿主脚本 ⇒ ⇒ ⇒ 那就能与跑着的车道**并发** ⇒ ⇒ ⇒ ⇒ ⇒ 洞闭上。

**为什么宿主持锁时容器不能再抢**（`PCS_LANE_LOCK_HELD=1`）：
`compose_test_stack.sh` **自己**持锁 ⇒ ⇒ ⇒ 若容器再抢 ⇒ ⇒ ⇒ **同锁自锁**
⇒ ⇒ ⇒ `flock -n` 立刻失败 ⇒ ⇒ ⇒ 必死 ⇒ ⇒ ⇒ ⇒ 宿主调容器时**显式放行**
⇒ ⇒ ⇒ ⚠️ 这个开关**只能**由宿主脚本设 ⇒ ⇒ ⇒ 手动设它 = **主动绕过锁**
⇒ ⇒ ⇒ ⇒ ⇒ 与「直接 docker compose run」是**同一个洞** ⇒ ⇒ ⇒ 属运维动作
⇒ ⇒ ⇒ ⇒ ⇒ 文档写明。

**被否决的替代方案**

| 方案 | 为什么否决 |
|---|---|
| 锁放 `/tmp` | inode 会换 ⇒ ⇒ ⇒ 互斥**静默失效** ⇒ ⇒ ⇒ 「偶发卡住」极难定位 |
| 宿主与容器**各锁各的** | 两把锁**互不知情** ⇒ ⇒ ⇒ 并发照样发生 |
| 容器侧**不抢锁**（只靠宿主脚本自律）| `docker compose run --rm seed` **直接绕过** ⇒ ⇒ ⇒ 洞还在 |
| 宿主持锁时容器**也抢**（不设开关）| **同锁自锁** ⇒ ⇒ ⇒ `flock -n` 立刻失败 ⇒ ⇒ ⇒ 测试栈第 ② 步就死 |
| 锁文件放 **DB**（`pg_advisory_lock`）| 跨进程/跨容器要用**连接**⇒ ⇒ ⇒ 连接池 / 事务 / 断线重连都会影响锁的持有 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 文件锁的「进程死了锁自动释放」语义更简单 |

✅ **已实现的约束（不是残留）**：`compose` 的 `environment:` **已显式声明**
`PCS_LANE_LOCK_HELD`（`docker-compose.yml` 的 `migrate` / `seed` 两个服务）
⇒ ⇒ ⇒ 否则宿主设的环境变量**到不了容器**⇒ ⇒ ⇒ 容器照抢 ⇒ ⇒ ⇒ 同锁自锁
⇒ ⇒ ⇒ 该声明是**实现约束**（不是决策）⇒ ⇒ ⇒ ⇒ ⇒ 出处：bug-2220（评审批 #4）
⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **默认 `0`** ⇒ ⇒ ⇒ ⇒ ⇒ 裸 `docker compose run --rm seed`
⇒ ⇒ ⇒ ⇒ ⇒ 仍抢锁 ⇒ ⇒ ⇒ ⇒ ⇒ **保护不被削弱**。

---

## 后果

**正面**

- 三条决策**升格为 ADR** ⇒ ⇒ ⇒ 「为什么」不再只活在计划文件里
  ⇒ ⇒ ⇒ ⇒ ⇒ 计划文件会被下一批覆盖，ADR 不会；
- 补齐审计第 8 行 **❌ → ✅** ⇒ ⇒ ⇒ 「关键决策有 ADR」这条口径**真的闭合**
  ⇒ ⇒ ⇒ ⇒ ⇒ 而不是靠人记。

**代价 / 欠账**

- 本 ADR 是**事后补记** ⇒ ⇒ ⇒ ⇒ ⇒ 「决策当时的权衡」取自**评审原始发现**
  ⇒ ⇒ ⇒ ⇒ ⇒ **不是**第一手记录 ⇒ ⇒ ⇒ ⇒ ⇒ 若今后再改这三条
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **应当新建 ADR 并 supersede 本文** ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒；
- D1 的 **fail-closed 有运维成本**：生产**必须**配 `METRICS_TOKEN`
  ⇒ ⇒ ⇒ 漏配 ⇒ ⇒ ⇒ 指标 503 ⇒ ⇒ ⇒ ⇒ ⇒ 这是**故意的**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 但**部署清单必须写明这一条**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒；
- D3 的 `PCS_LANE_LOCK_HELD` **是绕过锁的后门** ⇒ ⇒ ⇒ ⇒ ⇒ 只应由宿主脚本设置
  ⇒ ⇒ ⇒ ⇒ ⇒ 它的滥用**无法被技术手段拦住** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒；
- ⚠️ **D1 的前提绑在「生产镜像绑 0.0.0.0」上** ⇒ ⇒ ⇒ ⇒ ⇒ 若将来生产改成
  「只在内网暴露 + 反代收口」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本 ADR 需要复审**（共享密钥**仍然合理**
  ⇒ ⇒ ⇒ ⇒ ⇒ 但「fail-closed」的**必要性**要重新评估）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒。

---

## 附录 A · 复核命令（2026-11-30）

```bash
# D1 · /metrics 的四种环境行为
#   开发 + 留空 ⇒ 200（不拦）· 开发 + 设了 ⇒ 401（令牌不对）
#   生产 + 留空 ⇒ 503（fail-closed）· 生产 + 设了 ⇒ 200
#   ⇒ ⇒ ⇒ 注意：pydantic settings 是**缓存实例**⇒ ⇒ ⇒ 同一进程内改 env 不生效
#   ⇒ ⇒ ⇒ ⇒ 四种行为要么分进程，要么直接调 _is_production/_metrics_token
#   ⇒ ⇒ ⇒ 四条用例（**逐条点名** ⇒ ⇒ ⇒ 别只写文件名）：
#   ⇒ ⇒ ⇒   test_metrics_fails_closed_in_production_without_a_token   ← 503
#   ⇒ ⇒ ⇒   test_metrics_requires_the_bearer_token_when_configured   ← 401
#   ⇒ ⇒ ⇒   test_metrics_is_open_in_development_without_a_token       ← 开发不拦
uv run pytest tests/api/v1/test_metrics_endpoint.py -v

# D2 · 组件挂了仍 200；DB 挂了仍 200；没登录仍 401
#   ⇒ ⇒ ⇒ 「DB 挂了仍 200」靠「鉴权不查库」⇒ ⇒ ⇒ users 查询被 patch 成抛异常
#   ⇒ ⇒ ⇒ 三条用例（**逐条点名**）：
#   ⇒ ⇒ ⇒   test_status_stays_200_when_the_database_is_down          ← 恒 200
#   ⇒ ⇒ ⇒   test_status_does_not_query_the_database_for_authentication ← 鉴权不查库
#   ⇒ ⇒ ⇒   test_status_requires_authentication                     ← 401
uv run pytest tests/api/v1/test_status_endpoint.py -v

# D3 · 同一 inode（静态守卫钉死三处路径）+ 容器实测（docker 标记 · 默认 deselect）
uv run pytest tests/scripts/test_compose_lane_lock.py -v
bash scripts/pytest_pg.sh          # PG 车道（唯一入口）
```

---

## 相关文件

- 端点：`pcs-backend/app/api/v1/metrics.py` · `pcs-backend/app/api/v1/status.py`
- 鉴权解耦：`pcs-backend/app/api/v1/auth.py::current_user_no_db_check`
- 配置：`pcs-backend/app/core/config.py::metrics_token`
- 车道锁：`pcs-backend/scripts/compose_lane_lock.sh` ·
  `pcs-backend/scripts/pytest_pg.sh` · `docker-compose.yml`
- 前端：`pcs-frontend/src/pages/system/StatusPage.tsx`
- 计划：`docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`
- 评审原始发现：`.wolf/buglog.json`（bug-2227 · 2202 · 2219 · 2220 · 2233 · 2178）
