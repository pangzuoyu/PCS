# PCS 管理员手册

> **SPEC §3.2.5（P10-DOC-001）交付物 ②「管理员手册」**
> ⇒ ⇒ ⇒ 读者 = **系统管理员 / 运维**。
> ⇒ ⇒ ⇒ ⚠️ **运维动作**（起停 / 备份 / 故障处置）⇒ ⇒ ⇒ 大部分在
> [`../RUNBOOK.md`](../RUNBOOK.md) ⇒ ⇒ ⇒ 本册讲**管理动作**。

---

## 一、系统部署

### 1.1 依赖与起停

```bash
# 依赖（开发）
docker compose -f docker-compose.yml up -d postgres redis
# 后端
cd pcs-backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
# 前端
cd pcs-frontend && npm run dev
```

⇒ ⇒ ⇒ 完整的环境变量表见 [Runbook §5](../RUNBOOK.md#五环境变量速查)
⇒ ⇒ ⇒ 部署前置清单见 [`../deploy-prerequisites.md`](../deploy-prerequisites.md)。

### 1.2 生产**必须**配的三样（**缺一不可**）

| 项 | 缺了会怎样 | 怎么配 |
|---|---|---|
| `SECRET_KEY`（≥32 字节强随机）| **启动即失败**（fail-fast）| env |
| `ENV=production` | 生产行为（挂 mock 路由？**不挂**）⇒ ⇒ ⇒ 且**关闭**开发宽容项 | env |
| `METRICS_TOKEN` | `/metrics` 返回 **503**（fail-closed）| env + `deploy/prometheus/secrets/metrics_token` |

⚠️ **mock 登录是双闸**：`ENV != production` **且** `PCS_ENABLE_MOCK_LOGIN=true`
⇒ ⇒ ⇒ **两个都满足才挂** ⇒ ⇒ ⇒ ⇒ 生产**根本不存在**该端点。

⚠️ **口令不要写命令行** ⇒ ⇒ ⇒ 全部走 env / `.env` / secret 文件。

### 1.3 首次部署（每个环境各一次）

⇒ ⇒ ⇒ **严格按这个顺序**（[`../deploy-prerequisites.md`](../deploy-prerequisites.md) 有逐条命令）：

```text
⓪ 留恢复点（backup_restore_drill.py --keep-dump）
① 遗留账号迁移（migrate_legacy_user_ids.py）
② seed 项目授权行（seed_user_project_access.py）
③ 两库各跑一次 alembic check（独立进程）
④ 复核遗留账号行数 = 0
```

---

## 二、用户管理

### 2.1 两个**互不相干**的判定（**别混**）

| 判定 | 问的问题 | 查哪张表 | 判在哪 |
|---|---|---|---|
| **账号有效性** | 这个账号**还能不能登录 / 用旧 token 访问**？| `users.status` | `app/services/user_status_service.py` |
| **项目授权** | 这个用户**能不能看这个项目**？| `user_projects` 授权行 | `app/services/user_project_service.py` |

⇒ ⇒ ⇒ 「账号有效」**不等于**「有项目授权」⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 两者**分开判定** ⇒ ⇒ ⇒ 两套口径不会互相污染。

### 2.2 用户列表与停用（页面 <a id="route-/admin/users"></a>`/admin/users`）

| 动作 | 端点 | 说明 |
|---|---|---|
| 查用户 | `GET /api/v1/admin/users` | 分页 + 关键词 |
| **停用** | `PUT /api/v1/admin/users/{user_id}/disable` | ⇒ `status = DISABLED` |
| 手动 AD 同步 | `POST /api/v1/admin/users/sync` | ⇒ 目录没配 ⇒ **503**（不是静默成功）|

⚠️⚠️ **停用「立即生效」**（这是**每请求**判定，不是登录时判定）：

- **登录时**：`token_issuer.issue_tokens` 按 `username` 查 ⇒ ⇒ ⇒ **停用用户登不进来**。
- **访问时**：`is_account_disabled` 按 `users.user_id` 查 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **手里的旧 token 立刻失效** ⇒ ⇒ ⇒ ⇒ **401 `USER_DISABLED`**。
- ⚠️ 判定落在**它背后的 7 个端点**（`GET /auth/me` + 6 个）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 其余端点**不查账号状态**（只查项目授权）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ **停用不是「注销」** ⇒ ⇒ ⇒ ⇒ ⇒ 它挡的是「用身份」这条路径。
- ⚠️ **已知边界**（**真的存在，不要当不存在**）：遗留行（`user_id` ≠ 派生值）
  若是 `DISABLED` ⇒ ⇒ ⇒ **登录被拒**（按 username 查得到）
  ⇒ ⇒ ⇒ ⇒ **在手 token 仍可用**（按派生 id 查 ⇒ 无行 ⇒ 放行）
  ⇒ ⇒ ⇒ ⇒ ⇒ 暴露面很小（那个 id 对不上 ⇒ 物流面**处处 404**）⇒ ⇒ ⇒ ⇒ ⇒ 但它**是真的**。

### 2.3 AD 同步（**每日自动 + 手动**）

**做什么**（一次同步三件事）：

1. **建 / 更**：`users` 行按目录条目 upsert（姓名 / 邮箱 / 部门 + **组映射出的角色**）。
2. **离职**：目录里已不存在、且当前 `ACTIVE` 的用户 ⇒ `status = DISABLED`（`tv += 1`）。
3. 全部动作写 **`USER_SYNC`** 审计。

**自动**：`arq` cron **每日 02:17**（⚠️ **刻意避开 02:00** ⇒ ⇒ ⇒ 那是全网备份/定时任务最挤的整点）。

**手动**：`POST /api/v1/admin/users/sync`（页面 `/admin/users` 上的按钮）。

⚠️⚠️ **两条安全属性（写错就是生产事故）**：

| 情况 | 处置 | 理由 |
|---|---|---|
| **枚举抛异常**（目录连不上 / 凭据错）| `ok=False`，**不做任何写入** | **连不上 ≠ 没人** |
| **枚举结果为空** | `skipped_empty=True`，**不做任何写入** | 空目录 = filter / base_dn 配错 |

⇒ ⇒ ⇒ 共同形状：**只有「成功枚举到一个非空目录」才允许执行离职判定**
⇒ ⇒ ⇒ ⇒ 否则一次 filter 配错 ⇒ ⇒ ⇒ 全公司被停用且令牌全部作废。

**AD 相关配置**（全在 env）：

| 变量 | 默认 | 说明 |
|---|---|---|
| `ldap_url` | `ldap://localhost:389` | |
| `ldap_base_dn` | `DC=test,DC=local` | |
| `ldap_user_dn_template` | `cn={username},ou=Users,dc=test,dc=local` | |
| `ldap_group_role_map` | `DESIGNER_GROUP:DESIGNER,CHECKER_GROUP:CHECKER,REVIEWER_GROUP:REVIEWER,APPROVER_GROUP:APPROVER,ADMIN_GROUP:SYSTEM_ADMIN` | **组 ⇒ 角色** |
| `ldap_bind_dn` / `ldap_bind_password` | 空 | **服务账号**（`authenticate()` 是以终端用户身份 bind ⇒ ⇒ ⇒ 枚举读不到别人的条目）⇒ ⇒ ⇒ 留空 = 未配置 ⇒ 同步端点 503 + cron 记 WARN 后 no-op |
| `ldap_user_filter` | `(objectClass=person)` | AD 用 `(objectClass=user)` |
| `ldap_user_attrs` | `displayName,mail,department,memberOf` | |

⚠️ **filter 与属性名全部可配** ⇒ ⇒ ⇒ 写死就换不动目录。

### 2.4 角色分配（**两处，别只改一处**）

| 角色来源 | 怎么来的 | 改哪儿 |
|---|---|---|
| **目录组** | `ldap_group_role_map` 把 AD 组映射成角色 | env（**改完要重启**）|
| **项目内角色** | `user_projects` 授权行上的角色 | 页面 `/admin/projects` 或 `seed_user_project_access.py` |
| **全局角色（手工）** | `users.roles` 列 | `PUT /api/v1/admin/users/{user_id}/roles`（**SYSTEM_ADMIN**）|

⚠️ **目录组映射是「全项目」的** ⇒ ⇒ ⇒ 项目内角色是「这个项目的」
⇒ ⇒ ⇒ ⇒ ⇒ 二者**叠加** ⇒ ⇒ ⇒ ⇒ ⇒ 只配目录组 ⇒ ⇒ ⇒ ⇒ ⇒ 用户在**所有项目**里都有那个角色
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ ⇒ ⇒ ⇒ ⇒ ⇒ **组映射要按最小权限配**。

#### 2.4.1 手工改全局角色（`PUT /admin/users/{id}/roles`）

```bash
curl -X PUT http://<host>/api/v1/admin/users/<user_id>/roles \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role": "REVIEWER"}'
```

⚠️ **三条必须知道的**（否则会误判「改了没用」）：

1. ⚠️ **手工角色会被下次真实登录覆盖** —— 真实 LDAP 登录走
   `token_issuer._write_real_role` ⇒ **无条件覆盖** `roles=[role]`
   ⇒ ⇒ ⇒ ⇒ **下次登录即回到目录角色** ⇒ ⇒ ⇒ ⇒ 本端点是「**临时纠错 /
   临时授权**」，**不是**永久角色来源。
   （AD 全量同步在**组映射不到角色**时**保留**手工值 ⇒ 两条写入路径口径不同。）
2. ⚠️ **改角色 ≠ 立刻改权限** —— `users.roles` **不参与请求期鉴权**
   （`current_actor` 读的是 JWT 的 `role` claim）⇒ ⇒ ⇒ 在手 access token
   **仍按旧角色**通过 ⇒ ⇒ ⇒ 本端点让存量 refresh **全部 401**
   （`token_version += 1`）⇒ ⇒ ⇒ 用户**必须 refresh** ⇒ ⇒ ⇒ 而 refresh
   已改成**查库取角色** ⇒ ⇒ ⇒ ⇒ **下次 refresh 出来的 access 才是新角色**。
3. ⚠️ **角色词表 = `ALLOWED_ROLES`**（7 值：`DESIGNER` / `PROCESS_CONTROLLER` /
   `REVIEWER` / `APPROVER` / `SYSTEM_ADMIN` / `VIEWER` / `CHECKER`）
   ⇒ ⇒ ⇒ **`DATA_ADMIN` 不在其中**（它在审批链的 `ApprovalRole` 里）
   ⇒ ⇒ ⇒ ⇒ 传它 ⇒ **422 `INVALID_ROLE`**（这是**故意的** —— 收下它会让
   该用户下次 refresh 拿 403）。

⚠️ **禁改自己**（409 `SELF_ROLE_CHANGE_FORBIDDEN`）—— 否则 admin 能把自己
降级 ⇒ 把自己关在门外 ⇒ 只能靠别人救。

⚠️ 每次改都写审计（`USER_ROLE_UPDATED` · `detail` 带 `old_role` /
`new_role` / `actor_username`）⇒ ⇒ ⇒ 「谁把谁升/降了级」**可追溯**。

⚠️ **前端还没做** —— 本节写的是**直接调 API**；页面上的角色分配 UI
（`UserAdminPage.tsx`）**仍只展示角色列**。

### 2.5 项目授权（**最常见的「一片 404」根因**）

- **谁被授权** ⇒ ⇒ ⇒ `user_projects` 表 ⇒ ⇒ ⇒ 页面 <a id="route-/admin/projects"></a>`/admin/projects`。
- **给用户授权** ⇒ ⇒ ⇒ `POST /api/v1/user-projects` ⇒ ⇒ ⇒ 或脚本：
  ```bash
  cd pcs-backend
  uv run python scripts/seed_user_project_access.py --username alice --project <项目 UUID>
  ```
  ⇒ ⇒ ⇒ **幂等** ⇒ ⇒ ⇒ 可重复执行。
- ⚠️ **物流面 20 个端点/路径有项目级守卫** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **没授权 ⇒ ⇒ ⇒ 404（与「不存在」逐字同形）** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **枚举不出 UUID，但用不了**。
- ⚠️ **`POST /projects` 会自动授权创建者** ⇒ ⇒ ⇒ 自己建的项目不用手动 seed。
- ⚠️ **mock 登录不落 `users` 表** ⇒ ⇒ ⇒ seed 脚本会**建行**（`roles=[]`）
  ⇒ ⇒ ⇒ ⇒ dev 环境的 alice / bob / carol / dan **必须**靠它拿授权
  ⇒ ⇒ ⇒ ⇒ ⇒ 否则 dev 前端**全站 404**。

---

## 三、配置管理

### 3.1 配置页一览（`/config/*`）

| 页面 | 路径 | 管什么 | 影响面 |
|---|---|---|---|
| **审批面板** | <a id="route-/config/approval-panel"></a>`/config/approval-panel` | 审批链的展示配置 | 签署 UI |
| **公式编辑器** | <a id="route-/config/formula-editor"></a>`/config/formula-editor` | 计算公式 | ⚠️ **改公式 ⇒ 历史结果不重算** |
| **模板文件** | <a id="route-/config/template-file"></a>`/config/template-file` | 导入/导出模板 | 导入解析 |
| **系数编辑器** | <a id="route-/config/coefficient-editor"></a>`/config/coefficient-editor` | 系数表（按类别分）| ⚠️ **改系数 ⇒ 历史结果不重算** |
| **资产清单** | <a id="route-/config/asset-list"></a>`/config/asset-list` | 资产清单 | 设备/记录引用；**流转**（提交 / 审批 / 发布 / 下架）**按状态启用** —— 每行只有当前状态对应的那一个可点 |
| **项目模板** | <a id="route-/config/project-templates"></a>`/config/project-templates` | 项目模板**治理**（建模板 + 状态流转）| ⚠️ **仅 SYSTEM_ADMIN 可见**；向导的「选模板」只列**已发布**的模板 |

⚠️ **配置改动有「审计 + 生效范围」** ⇒ ⇒ ⇒ 配置类改动都写审计日志（见 §四）
⇒ ⇒ ⇒ ⇒ **回滚配置前先看审计里当时改了什么**。

⚠️⚠️ **改公式 / 改系数** ⇒ ⇒ ⇒ **已经算出来的结果不会自动重算**
⇒ ⇒ ⇒ ⇒ 历史记录的值还是旧值 ⇒ ⇒ ⇒ ⇒ ⇒ 追溯时会看到「公式变了但老记录没变」
⇒ ⇒ ⇒ ⇒ ⇒ 这是**设计如此**（重算会破坏已签署记录）⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 要重算 ⇒ ⇒ ⇒ ⇒ ⇒ **新建记录**。

### 3.2 系统参数（<a id="route-/admin/system-settings"></a>`/admin/system-settings`）

系统参数是**数据库里的键值对** ⇒ ⇒ ⇒ **运行时可改**（部分）⇒ ⇒ ⇒ ⇒
⚠️ **不是所有键都能运行时改** ⇒ ⇒ ⇒ 分两类：

| 类别 | 例子 | 改了要重启？ |
|---|---|---|
| **运行时开关**（DB）| `ai_enabled` · `ai_endpoint` · `session.timeout_minutes` · `edit_lock.ttl_minutes` | ❌ **立即生效** |
| **部署级配置**（env）| `internal_cidrs` · `ai_mask_person_name` · `SECRET_KEY` | ✅ **要重启** |

⚠️ **AI 的开关只有 `ai_enabled` 一个**（**单一真相源**）
⇒ ⇒ ⇒ **env 侧故意没有 `AI_ENABLED`** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 两个开关只能 AND ⇒ ⇒ ⇒ 管理员改了页面却**没生效**
⇒ ⇒ ⇒ ⇒ 「改了配置没用」是最难查的一类问题 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **别加第二个开关**。

### 3.3 签署矩阵（`/deliverables/signature-matrices`）

- **矩阵 = 「哪一步谁签」** ⇒ ⇒ ⇒ 项目绑定矩阵 ⇒ ⇒ ⇒ **换项目就是换批准链**。
- 绑定/解绑 ⇒ ⇒ ⇒ `POST /api/v1/signature-matrices/bind` · `DELETE`（解绑）。
- ⚠️ **改矩阵会影响以后的签署** ⇒ ⇒ ⇒ **已发起的签署按当时的快照走** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 改矩阵前先确认有没有在途的签署。
- ⚠️ **记录层与交付物层用不同的绑定**（`module='RECORD'` vs 交付物）⇒ ⇒ ⇒ 别绑错。

---

## 四、审计日志（<a id="route-/audit/logs"></a>`/audit/logs`）

| 端点 | 看什么 |
|---|---|
| `GET /api/v1/audit-logs` | 通用审计流水 |
| `GET /api/v1/audit-logs/config-audit` | **配置类**改动 |
| `GET /api/v1/audit-logs/equipment-deletion-audit` | **设备删除**审计 |

**审计覆盖的关键动作**（都在 service 层写 ⇒ ⇒ ⇒ **不会因为改了路由而漏**）：

- 记录状态迁移（提交 / 签署 / 退回 / 冲销 / 变更 / 作废）
- 配置改动（公式 / 系数 / 模板）
- **用户管理**（停用）
- **AD 同步**（`USER_SYNC`）
- 签署矩阵绑定 / 解绑

⚠️ **审计写入放在 service 层**（ADR-0047 §① 🔒 约束）⇒ ⇒ ⇒
⇒ ⇒ ⇒ AD 同步那条 cron 驱动的路径也**不会隐形且不报错**。

---

## 五、备份恢复

⚠️ **完整流程在 [Runbook §3.5](../RUNBOOK.md#35-备份恢复)** ⇒ ⇒ ⇒ 本册只列要点。

```bash
cd pcs-backend
uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
```

- 这个脚本**同时**是「演练」和「恢复点产出」⇒ ⇒ ⇒ 一次命令两件事。
- 脚本会**自证**：dump 前记行数 ⇒ ⇒ ⇒ 恢复后**重数** ⇒ ⇒ ⇒ **不一致 ⇒ 退出码 1**
  ⇒ ⇒ ⇒ ⇒ 再比 revision（**恢复后的必须等于 code head 且等于源库 revision**）。
- ⚠️ **恢复前必停写**（API + worker）⇒ ⇒ ⇒ 否则行数结论作废。
- ⚠️ **保留策略**：恢复点保留到**下一次演练成功**为止。

---

## 六、故障排查

⚠️ **完整处置在 [Runbook §二](../RUNBOOK.md#二故障处理按症状)** ⇒ ⇒ ⇒
本册只列**管理员最常撞到的 4 个**：

| 症状 | 一句话根因 | 去哪 |
|---|---|---|
| **登录后一片 404** | 没项目授权（或是遗留账号行）| [Runbook §2.2](../RUNBOOK.md#22-登录失败或登录后处处-404) |
| **改了设置没生效** | 那是 **env**（部署级）⇒ ⇒ ⇒ 要重启 | [§3.2](#32-系统参数admin-system-settings) |
| **报表一直「处理中」** | worker 挂了 / 任务被回收 | [Runbook §2.3](../RUNBOOK.md#23-报表卡在处理中或队列积压) |
| **AI 端点 501** | P10 阶段 AI 是**预留** ⇒ ⇒ ⇒ 端点**一律 501** | [Runbook §3.1](../RUNBOOK.md#31-ai_enabled-切换) |

---

## 七、关联

- **Runbook**（运维动作 / 故障处置 / 应急）⇒ ⇒ ⇒ [`../RUNBOOK.md`](../RUNBOOK.md)
- **部署前置清单** ⇒ ⇒ ⇒ [`../deploy-prerequisites.md`](../deploy-prerequisites.md)
- **用户手册** ⇒ ⇒ ⇒ [`user-guide.md`](user-guide.md) · **FAQ** ⇒ ⇒ ⇒ [`faq.md`](faq.md)
- **架构** ⇒ ⇒ ⇒ [`../ARCHITECTURE.md`](../ARCHITECTURE.md) · **ADR** ⇒ ⇒ ⇒ [`../adr/README.md`](../adr/README.md)
