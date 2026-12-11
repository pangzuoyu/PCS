# 批 A1 —— 10 条待人裁的裁决落地

## Context

批 T1 审计把 10 条标为「待人裁」（`092 139 147 148 150 221 224 225 226 242`）。本批核验后发现**多条前提已漂移**，用户 2026-12-11 逐条裁决：

| 条目 | 裁决 | 关键事实（核验实测） |
|---|---|---|
| `092` | **补端点 + refresh 查库取角色** | `users.roles` **不参与鉴权**（`current_actor` 读 JWT claim · `config.py:552,591`；refresh 沿用旧 claim · `auth.py:409`）⇒ 只被 `notification_recipients.py:88-93` 读 |
| `150` | **只定权限口径**（不动代码） | 5 端点无 `require_roles`；契约**无 403 分支**（`ai/routes.py:51-70`）|
| `147` | **维持现状** | 条目引的是**过时 spec**（V1.0 写死 1536；权威 V1.3.1 `:433` 禁止写死）· 全仓零 embedding 调用 |
| `242` | **改名** `SIM_TEMPLATE_VERSION_MISMATCH` | 报表侧代码**未写** ⇒ 零迁移窗口；契约不枚举错误码 ⇒ **不滚基线** |
| `139` | **闭** | 处置在两种裁决下都成立（tooltip + SPEC §7.7.2 + 契约 + 2 测试）|
| `148` | 机制已 100% 落地 ⇒ **补文档缺口**，条目留 | `.env.example` / `deploy-prerequisites.md` / compose `environment:` 三处都没有 `INTERNAL_CIDRS` |
| `221` `224` `225` `226` | **暂不落，只登记 + 订正过期事实** | 225 有 4 处「裁决 ④→⑤」错编号；224 脚本路径写错；221 漏了第二处 FROM |

**产出**：1 个新端点 + 1 处 token 路径改动 + 1 处错误码改名 + 文档补缺 + 8 条台账订正/关闭。

---

## T1 · `TODO-092` 角色分配端点（**唯一有代码风险的一块**）

### T1-a 新端点 `PUT /api/v1/admin/users/{user_id}/roles`

照 `admin_users.py` 的 **disable 端点**模式（`:94-120` + `admin_user_service.disable_user`）：

- 依赖 `Depends(current_actor)` + 函数体首行 `require_roles(actor, *_ADMIN_ROLES)`（`:30-32` 写死的唯一一份）
- **写入下沉 service**（`admin_user_service.py:1-6` ADR-0047 §① 强制）⇒ 同事务：`roles=[role]` → `token_version += 1` → `AuditService.write(...)` → `db.commit()`（照 `:70-83`）
- **具名 Pydantic 响应模型**（裸载荷棘轮 `check_openapi_payload_coverage.py` 会红）· 404 用 `PcsError(code="USER_NOT_FOUND", status=404)`

**请求体形状**（本文件**第一个带 body 的端点** ⇒ 新建 schema）：

```
{ "role": "DESIGNER" }        # 单值
```

⚠️ **单值，不收 list** —— 与既有两条写入路径同形状（`ad_sync.py:126,204` · `token_issuer.py:145,202` 都写 `roles=[role]`），且 JWT `role` claim 是单值 ⇒ 零歧义。

**校验词表 = `ALLOWED_ROLES`（`config.py:93-103`）**，⚠️ **不是** `ApprovalRole`（`records_actions.py:73`）：
`DATA_ADMIN` 在 `ApprovalRole` 里但**不在** `ALLOWED_ROLES` ⇒ 写进去会让该用户下次 refresh 拿 403 `INVALID_ROLE`（`config.py:568-573`）。

**两条守卫**（极简 · 不加新机制）：
1. **禁改自己**（`user_id == actor.user_id` ⇒ 409）—— 否则 admin 能把自己降级、锁死全系统
2. **非法 role ⇒ 422**（`PcsError(code="INVALID_ROLE", status=422)`）

**审计**：`AuditAction` 加 `USER_ROLE_UPDATED`（`enums.py:372+` · 列 `String(50)` ⇒ 零迁移 · 守卫 `test_audit.py:12` ≤50 字符 / `test_enums.py:19` ≥47 项都不红）· `detail={username, actor_username, old_role, new_role, token_version}`（照 `admin_user_service.py:72-82`）

### T1-b `POST /auth/refresh` 查库取角色（**改 token 签发路径**）

`app/api/v1/auth.py:409` 现在 `role = payload.get("role")`（沿用旧 claim）⇒ 改为：

- 查 `users` 行取 `(token_version, roles)` —— **合并 `effective_token_version` 那次查询**（`token_issuer.py:206-234`）⇒ 不新增往返
- 有行 ⇒ `role = roles[0]`（**单值 claim 形状不变** ⇒ 零契约变化）
- **无行 ⇒ 沿用 claim**（mock 路径不落 `users` 表 · ADR-0046 §③b ⇒ 绝不能破坏）
- `roles` 为空 ⇒ 沿用 claim（fail-safe，避免把用户锁在外面）
- ⚠️ 仍走 `sign_with_tv(sub, role, ..., tv=current_tv)`（`token_issuer.py:237-259`）—— 漏 `tv` 的症状是「第二次 refresh 必 401」

⚠️ **必须保留的既有行为**：`tv` 比对在 revoke JTI **之前**（`auth.py:427-435` 注释：先比对再消耗 JTI，否则一次被拒的刷新会烧掉用户手里仍有效的令牌）。

### T1-c 连带

- **契约三件套**：`export_openapi.py` → `pcs-frontend/scripts/gen-api-types.sh`（`openapi.snapshot.json` + `src/types/api.d.ts`）→ `check-api-drift.sh`（新增 path 计入 drift ⇒ exit 1）⇒ **批末手动滚** `pcs-backend/docs/openapi-baseline.json`（`docs/solutions/workflow-patterns/new-module-must-regenerate-the-generated-docs.md:69-78`）
- **前端**：本批**只做后端**（前端 `UserAdminPage.tsx:183-186` 的 roles 列只展示）⇒ `src/api/admin.ts` 加方法 + MSW `mocks/signFlow.ts` 加 handler **列为待办**，不做 UI
- **文档**：`admin_users.py` docstring + `docs/manual/admin-guide.md:122-131`（§2.4）写清「**手工角色会被下次 LDAP 登录 / AD 全量同步覆盖**」（`ad_sync.py:204` `role=None` 时**保留**手工值 · `token_issuer.py:202` 无条件覆盖）
- **SPEC**：`docs/PCS-UI-SPEC.md:2443` 「角色分配（⏳ 未实现）」→ 改为「后端已实现 · 前端未实现」+ §12.4 修订记录加行 + `:4` 版本号 V2.23 → V2.24

---

## T2 · `TODO-242` 错误码改名（**6 行代码 + 2 行 spec**）

| 文件 | 改什么 |
|---|---|
| `app/services/import_service.py:781` | `code="SIM_TEMPLATE_VERSION_MISMATCH"` —— ⚠️ **必须保持字面量 `raise PcsError(code=…)`**（`meta_service._scan_error_codes` 是 AST 扫描 · `:329-339` ⇒ 用别名/工厂函数会**静默漏注册**）|
| `app/api/v1/imports.py:208` | 注释里的码名 |
| `tests/services/test_excel_template_version.py:230,246` | docstring + 断言 |
| `tests/api/v1/test_imports_excel_template_version.py:5,101` | docstring + 断言 |
| `spec/…Web版 P8.md:713,731` | 报表域改用 `REPORT_TEMPLATE_VERSION_MISMATCH`（**去掉**「复用 TODO-034 错误码」）|

⚠️ **常量 `STREAM_TEMPLATE_VERSION`（`import_service.py:972`）不动** —— 是另一个符号，牵动模板 sheet 写入 + 6 处测试。
⚠️ **历史档只加注记不改史实**：`docs/archives/TODOS-closed.md` · `docs/superpowers/plans/2026-12-06-todo-014-034-035.md` · `.gstack/qa-reports/…todo-034.md`。
⚠️ **契约零变化**：OpenAPI 不枚举错误码（`ErrorCodeItem.code` 是裸 `str`）⇒ **不滚基线**；前端零命中；`_UI_BEHAVIORS` 按 HTTP 状态派生 ⇒ `inline_field_error` 不变；meta 清单里该条目**位置前移**（`SIM_` < `STREAM_`）。

---

## T3 · 文档（无代码）

- **`150`**：P10 spec `§3.2.1(1)`（`:359-383`）加一段权限口径 —— **只写「预留期 = 认证即可（现状）」+「真开 AI 前必须落角色闸」作为上线前置** ⇒ ⚠️ **不写死角色集合**（`ALLOWED_ROLES` 全局 7 值 / `VALID_PROJECT_ROLES` 项目 6 值 / ADR-0050 `can_sign()` 仍是 proposed ⇒ 现在拍死会与 ADR-0050 冲突）。升版 V1.3.1 → V1.3.2 + 修订记录 `:15` 后加行。⚠️ 只改 `V1.3.1` 那份（同目录有旧副本）。
- **`148`**：`pcs-backend/.env.example` 补 `INTERNAL_CIDRS` + `AI_ENDPOINT`（照 `RUNBOOK.md:499` 的默认值/重启语义）· `docs/deploy-prerequisites.md` 加一节（照 `:62-76` 四段式：为什么 → 配置片段 → ⚠️ 语义）· ⚠️ **顺手修** `.env.example:9` 的 `ADMIN_GROUP:SYSADMIN` → `SYSTEM_ADMIN`（`config.py:565` 注明历史双写已收敛；示例写错会让人配错）。
- **`147`**：订正条目 —— spec 引用改 V1.3.1（`:388,432,433,1413`）+ 补「全仓零 embedding 调用 · 架构守卫 `test_no_direct_ai_sdk.py` 禁止 import」。
- **`221`**：订正 —— 补 `docker-compose.yml:63` 第二处同款未钉 + 「仓内无第一方 digest 先例（唯一在 vendor）」。
- **`224`**：订正 —— 脚本真实路径 `pcs-backend/scripts/backup_restore_drill.py`（仓根 `scripts/` 无此文件）+ 「worker 镜像无 `pg_dump` ⇒ 不能复用 ARQ cron」。
- **`225`**：**4 处「裁决 ④」→「⑤」**（`TODOS.md` · `docs/production-readiness-F5-evidence.md:17` · SPEC `:1526` · `deploy/prometheus/prometheus.yml:40` 注释）—— 原始记录 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md:88` 明确 ⑤=告警出口、④=备份演练。+ 「运行中的 prometheus 现场证据已不可复现」。
- **`226`**：订正 —— 「告警接收人」格子仍被 225 阻塞（225 本批不落）⇒ 保持「待人填」。

---

## T4 · 台账

- **闭 `TODO-139`**（处置已中立落地）· **闭 `TODO-242`**（裁决落地）
- **新登记 1 条**：`data_lineage.source` 的 ORM 注释词表失真 —— `system.py:50-53` 注释写 `USER/AI/UPLINK/IMPORT/REPLAY`，实际写入 `CALC`（`calc_lineage.py:275`）· `CIA`（`cia_engine.py:190`）· `AI`/`USER`（`lineage.py:291,269`）⇒ 注释里 3 个值**零写入方**、实际 2 个值**不在注释里**，且该列**无 Enum 无 CHECK**。
- `092` `147` `148` `150` `221` `224` `225` `226` **一律不闭**（只订正事实）
- ⚠️ 改条目时避开 C9 两种标记形状 + `⏸`/「本条不关闭」（`slim_todos.is_closed` 会 veto）

---

## 验证

```
① scripts/check_todo_ledger.py            exit 0
② bash scripts/check_docs_complete.sh     exit 0
③ pcs-backend/scripts/check_sast.py       exit 0
④ 车道（逐条列名 · PG 与 E2E 串行不并发 · 跑车道期间不改源码）
   默认 uv run pytest ≥ 7408（基线）· PG scripts/pytest_pg.sh · E2E scripts/pytest_e2e.sh · 视觉 -m visual
⑤ 前端 npm run typecheck / lint（脚本口径 --max-warnings 0）/ test ≥ 139 文件 1227 测试
⑥ 契约：export_openapi.py → gen-api-types.sh → check-api-drift.sh → check_openapi_payload_coverage.py
   ⇒ 批末 cp openapi.json openapi-baseline.json
⑦ 新增用例（先写测试 · RED→GREEN）：
   - roles 端点：SYSTEM_ADMIN 才能调（403）· 非法 role 422 · 未知用户 404 · 禁改自己 409
     · tv+1 · 写审计 USER_ROLE_UPDATED · 旧 refresh 401
   - refresh 查库：改 roles 后 refresh 拿到**新**角色 · 无 users 行（mock）沿用 claim · roles 空沿用 claim
   - 错误码：meta 清单含 SIM_TEMPLATE_VERSION_MISMATCH（422 / inline_field_error）且**不含**旧码
⑧ 变异自证（/tmp 副本）：把 refresh 的查库改回沿用 claim ⇒ 「改角色后 refresh 拿新角色」用例必须红
```

---

## 落地结果（2026-12-12 收口）

**代码**：
- `PUT /api/v1/admin/users/{user_id}/roles`（`app/api/v1/admin_users.py`）·
  写入下沉 `app/services/admin_user_service.py`（同事务 `roles=[role]` + `token_version += 1` + 审计 `USER_ROLE_UPDATED`）
- `POST /auth/refresh` 查库取角色（`app/api/v1/auth.py` + `app/services/token_issuer.py`）⇒ 无 `users` 行 / `roles` 空 ⇒ 沿用旧 claim（fail-safe）
- 错误码改名 `SIM_TEMPLATE_VERSION_MISMATCH`（`app/services/import_service.py`）

**台账**：闭 `139` / `242` · 订正 8 条 · 登记 `284`
**文档**：`admin-guide.md` §2.4.1 · `PCS-UI-SPEC.md` V2.24 · P10 spec V1.3.2 ·
`deploy-prerequisites.md` AI 内网出口节 · 2 份新解法文档

**批末闸门**（全绿）：
| 车道 | 结果 | EXIT |
|---|---|---|
| 默认 | 7421 passed · 362 skipped | 0 |
| PG | 56 passed | 0 |
| E2E | 40 passed | 0 |
| 视觉 | 4 passed | 0 |
| 台账 / 文档 / SAST / 契约漂移 / 载荷覆盖 / 迁移幂等 | 全过 | 0 |
| 前端 typecheck / lint / vitest | clean · clean · 139 文件 1227 测试 | 0 |

⚠️ **批末闸抓到一次真红**：新增端点漏了「审计候选判定表」⇒ 默认车道红 4 条
⇒ ⇒ ⇒ 修法 = 判定表 + `CANDIDATE_MAX` + `VERDICT_BASELINE` **三处联动**
⇒ ⇒ ⇒ 已回写 `docs/solutions/workflow-patterns/new-endpoint-must-update-guard-candidate-verdicts.md`。

⚠️ **本批零迁移**（新审计动作 `USER_ROLE_UPDATED` 用 `String(50)`）⇒ ⇒ ⇒ 无需两库 `alembic check`。

---

## 尚未解决

1. **`150` 的角色集合仍未定** —— 本批只写「预留期=认证即可 + 真开 AI 前必须落闸」，**不写死**（ADR-0050 `can_sign()` 仍是 proposed）
2. **`147` 维度 P10-OPEN-002 仍未裁** —— 条目保留
3. **`148` 仍待 IT 给内网网段** —— 条目保留
4. **`221` `224` `225` `226` 四条仍未落** —— 只订正事实；`release-checklist.md:15` 仍判 ❌ 未满足上线条件
5. **前端角色分配 UI 未做** —— `UserAdminPage.tsx` 的 roles 列仍只展示
6. **`092` 端点的手工角色仍会被 LDAP 登录覆盖** —— 已接受（文档写清），非缺陷
7. **`DATA_ADMIN` 不在 `ALLOWED_ROLES`** —— 端点拒收该值；与 `ApprovalRole` 的词表漂移**未解决**（属 ADR-0050 P4）
8. **批 S2l / S2m / T1 仍未 push**（`origin/main` = `ea0e8e34`）⇒ 需另行授权
