# 上线检查清单（**每个环境各跑一次** · P10-F · F5-T4）

> **用法**：上线前逐项核对 ⇒ ⇒ ⇒ **每项都要能指出「证据在哪」**
> ⇒ ⇒ ⇒ 没证据 ⇒ ⇒ ⇒ 那一项就是**未完成**（不是「应该没问题」）。
>
> ⚠️ **不得写「CI 会跑 E2E」** ⇒ ⇒ ⇒ 既有裁决「**不新建 CI 流水线**」（D25）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本仓没有 CI** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

---

## ⓪ 当前状态：**❌ 未满足上线条件**

⚠️ SPEC §3.2.7 说「**全部通过后才允许上线**」⇒ ⇒ ⇒ 而现在**有 3 项需上线前处理/签认**：

| # | 未达成项 | 证据 | 上线前处置 |
|---|---|---|---|
| 1 | **告警的「静默」与「升级」两条路径不存在**（验收标准第 6 条）| `web.enable-admin-api=false` ⇒ `/api/v1/silences` **404** · **无 Alertmanager** | 已裁决**不装 Alertmanager**（维持现状）⇒ 上线前由发布负责人签认，并以人工巡检/接收兜底（README §2.7 / Runbook §1.5）|
| 2 | **没有周期性备份** ⇒ ⇒ ⇒ **RPO 无界**（要求 ≤ 30 min）| 全仓**无** cron / timer / 备份服务 | 已裁决**暂不做周期备份**（维持现状）⇒ 上线前签认风险；运营按需外挂调度（README §2.7 / Runbook §1.4）|
| 3 | **应急联系人未明确**（验收标准第 8 条）| §四 的表格**空着** ⇒ ⇒ ⇒ **本批不代填**（涉及真实人员）| 上线前由实际负责人填写 §四 |

⇒ ⇒ ⇒ **⇒ 前两项须上线前签字接受已知风险，第三项须填实；未完成前不要上线**（⇒ ⇒ ⇒ 不是「风险可控」，是**验收标准没达成**）。

---

## 一 · 验收标准逐条核对（SPEC §3.2.7 的 9 条）

| # | SPEC 条目 | 判据（**命令**） | 证据 | 结果 |
|---|---|---|---|---|
| 1 | 安全扫描通过 | `python3 scripts/check_sast.py` | 应用层 SAST 闸：bandit **HIGH 未处置 = 0**（豁免台账 `scripts/sast_exemptions.json` · 每条挂活着的 TODO）| ✅ |
| 2 | 依赖漏洞扫描通过 | `cd pcs-backend && uv audit --no-dev`<br>`cd pcs-frontend && npm audit --production` | 后端 **no known vulnerabilities**（112 → 0）· 前端剩 2 moderate（**豁免 + TODO-220** · 不可达）| ✅ |
| 3 | 容器镜像扫描通过 | `python3 scripts/scan_image_vulns.py --image <tag>` | 应用层 **HIGH/CRITICAL 未处置 = 0**（处置前 44 → 0）· 系统层 **29 → 6**（2026-12-12 批 A6 · 钉 digest + 构建时装安全更新）⇒ 残余 6 条 ⇒ **TODO-287** | ⚠️ **有条件通过**（见 §三）|
| 4 | 回滚演练成功 | 见 `docs/production-readiness-F4-evidence.md` §F4-T4 | 代码 `git revert` + 镜像 **v2→v1→v2** 真跑（每次 `/api/v1/health` 200 + `database:up`）| ✅ |
| 5 | 数据迁移演练成功 | 见同档 §F4-T5 | 隔离 schema 上 `upgrade→downgrade→upgrade` · **直查 revision 真变** | ✅ |
| 6 | 监控告警演练成功，**静默与升级验证** | `bash pcs-backend/scripts/check_alert_rules.sh` | **触发/恢复 ✅**（`promtool test rules` SUCCESS · 6 条规则全覆盖）· **静默/升级按裁决维持不存在** | ⚠️ 上线前签认（人工巡检/接收兜底）|
| 7 | 备份恢复演练成功，记录模板完整 | `cd pcs-backend && uv run python scripts/backup_restore_drill.py --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump` | 实测 **7 秒** · 恢复库 revision == code head · 5 张关键表行数一致 · `alembic check` exit 0 · 恢复点已留存 | ✅（**RPO 无界按裁决维持 ⇒ 上线前签认**）|
| 8 | 应急联系人明确 | —— | §四 的表格**空着** | ❌ 上线前负责人填 |
| 9 | 上线检查清单 + Go/No-Go 模板输出 | —— | **本文件** + [`go-no-go-template.md`](go-no-go-template.md) | ✅ |

---

## 二 · 每个环境上线前**必跑**的命令（按顺序）

```bash
# ① 契约（改了 OpenAPI 才需要）
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline
uv run python pcs-backend/scripts/check_openapi_payload_coverage.py      # 裸载荷不涨
# ② 迁移（改了 alembic/versions 才需要 ⇒ **一库一个进程**）
uv run python pcs-backend/scripts/check_schema_parity.py                  # 每个库 == code head
uv run python pcs-backend/scripts/check_migration_idempotency.py
# ③ 车道（**逐条列** ⇒ 每条都要写出「跑没跑 + 多少 passed」）
cd pcs-backend && bash scripts/pytest_pg.sh                              # PG 车道
cd pcs-backend && bash scripts/pytest_e2e.sh                             # E2E 车道
cd pcs-backend && uv run pytest                                          # 默认车道
cd pcs-backend && uv run pytest -m visual                               # 视觉车道
cd pcs-frontend && npm run typecheck && npm run lint && npm run test
cd pcs-frontend && npm run e2e:real && npm run e2e
# ④ 生产就绪闸（改了 app/ 或依赖或镜像就要跑）
python3 scripts/check_sast.py
python3 scripts/scan_image_vulns.py --image <tag>
bash pcs-backend/scripts/check_alert_rules.sh
# ⑤ 备份与恢复演练（**留恢复点**）
cd pcs-backend && uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
# ⑥ 浏览器回归报告 ⇒ 落 .gstack/qa-reports/（gitignored ⇒ **关键结论进 TODOS/STATUS**）
# ⑦ 本环境部署（按 docs/deploy-prerequisites.md「有序部署命令序列」）
#    - 预检：alembic current/heads 无漂移、每库 pgvector 可用、document_chunks 坏 embedding=0、
#      version_purpose 三表词表外（含旧值 DESIGN/PUBLISHED/DRAFT 之外）= 0（不通过就停）
#    - 迁移后：current=p10_035、check exit 0（每库独立进程 + 直查）、新列/索引存在、
#      每项目有 (EQUIP_LIST, ISSUED_FOR_USE) 绑定、回填幂等
#    - ⚠️ 哈希回填后只回滚代码会产生假 hash_changed/STALE/409 ⇒ 回滚须代码+schema 一致退版或恢复 dump；
#      p10_029 downgrade 空操作（旧标签不可恢复）
```

⚠️ **两条车道互斥** ⇒ ⇒ ⇒ ⇒ **不许并发跑**（同一个库 ⇒ DDL 等锁 ⇒「偶发卡住」）
⚠️ **PG 车道 / E2E 车道是唯一入口** ⇒ ⇒ ⇒ ⇒ **不得**在别处教「直接 DATABASE_URL=… pytest」
⚠️ **口令不要写命令行** ⇒ ⇒ ⇒ 所有脚本从 `.env` 读

### 二·bis · 测试库的**测试残留**（`pcs_pgtest` 的 public schema · TODO-154）

⚠️ **`pcs_pgtest` 是**测试库**，但它的 public schema 里会留下**流程级测试数据**
⇒ ⇒ ⇒ **那不是业务数据** ⇒ ⇒ ⇒ 以后有人查这个库会看到它们 ⇒ ⇒ ⇒ 分不清 ⇒ ⇒ ⇒
**这一节就是用来消歧的**：

| 残留 | 特征 | 来自 |
|---|---|---|
| 流程级用户 | `users.username LIKE 'e2e-%'`（`e2e-admin` / `e2e-designer` / `e2e-checker` / `e2e-reviewer` / `e2e-approver` / `e2e-outsider`）| `scripts/seed_e2e_flows.py` |
| 流程级项目 | `projects.project_no LIKE 'E2E-FLOW%'`（`E2E-FLOW-0001`）| 同上 |
| 其余（交付物 · 签署矩阵 · 报表定义 · 观测行）| 挂在那个项目下 | 同上 |

```sql
-- ① 先看清有哪些残留（**只读** ⇒ 可随时跑）
SELECT username FROM users WHERE username LIKE 'e2e-%';
SELECT project_no, project_id FROM projects WHERE project_no LIKE 'E2E-FLOW%';
```

⚠️⚠️⚠️ **项目判据必须是 `E2E-FLOW%`，不能是 `E2E-%`**（2026-12-02 实测订正）——
**PG 车道自己的种子项目叫 `E2E-0001`**（`scripts/seed_e2e_data.py`）⇒ ⇒ ⇒
`LIKE 'E2E-%'` **把它也框进来** ⇒ ⇒ ⇒ 按那条判据去清 ⇒ ⇒ ⇒ **PG 车道自己的种子
被删** ⇒ ⇒ ⇒ ⇒ **PG 车道下次跑不起来**（而本节下面那条警告说的正是这件事
⇒ ⇒ ⇒ ⇒ **自己踩自己写的坑**）。
⇒ ⇒ ⇒ ⇒ 两个种子的号码**必须分得开**：`E2E-FLOW-*`（流程级）· `E2E-0001`（PG 车道）。

⚠️⚠️ **不要 `TRUNCATE` 整个 schema** ⇒ ⇒ ⇒ **`pcs_pgtest` 的 public schema 里还住着
PG 车道自己的种子**（`scripts/seed_e2e_data.py` ⇒ workspaces / projects / users /
user_projects / streams）⇒ ⇒ ⇒ 全清 ⇒ ⇒ ⇒ **PG 车道下次跑不起来**
⇒ ⇒ ⇒ ⇒ 要清就**只清流程级那一组**（按 `project_id` 逐表删 ⇒ ⇒ ⇒ **顺序要按外键**）。

### 二·bis·bis · 清理脚本（**已交付** · 2026-12-02）

```bash
cd pcs-backend
uv run python scripts/clean_e2e_residue.py            # 干跑（打印**逐行**身份）
uv run python scripts/clean_e2e_residue.py --apply    # 真删
```

⚠️ **默认干跑** ⇒ ⇒ ⇒ 干跑打印什么、真删就删什么 ⇒ ⇒ ⇒ 建议**先看一遍干跑**。

| 能力 | 说明 |
|---|---|
| **范围** | 只删 `E2E-FLOW%` 的项目 + `e2e-%` 的用户**挂着的行** ⇒ ⇒ ⇒ **PG 车道自己的 `E2E-0001` / `alice` / 物流一行不动** |
| **外键顺序** | **自动算**（从 ORM metadata 推导子表 ⇒ 广度扩散 ⇒ 按真依赖拓扑排序 ⇒ 子表先删）⇒ ⇒ ⇒ 不用人排 |
| **循环引用** | `projects ↔ workspaces` **互指** ⇒ ⇒ ⇒ 脚本先**改指**再删（可空就置 NULL · 否则改指到存活行）|
| **库白名单** | 开发库 `pcs` **一律拒绝**（fail-closed）|
| **原子性** | 整个删除在**一个事务**里 ⇒ ⇒ ⇒ 中途失败 ⇒ **一条都不删** |

⇒ ⇒ ⇒ ✅ **首次真删已执行**（2026-12-02 · 用户明确授权）⇒ ⇒ ⇒ **删掉 25 行** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 直查库核验：E2E-FLOW 项目 **0** · `e2e-%` 用户 **0** · 交付物 **0**
⇒ ⇒ ⇒ ⇒ ⚠️ **PG 车道自己的完好**（`E2E-0001` / `alice,bob,carol,dan,erin` / `E2E-S-001,002`）
⇒ ⇒ ⇒ ⇒ ⇒ **两条车道复跑全绿**（PG **51** · E2E **40**）⇒ ⇒ ⇒ ⇒ 共享测试库**照常跑**。

⇒ ⇒ ⇒ ⚠️ **以后再跑 `--apply`**：脚本**幂等**（没残留就什么都不删）⇒ ⇒ ⇒ 可随时跑。
⇒ ⇒ ⇒ ⇒ ⚠️ **删完之后 E2E 车道不受影响**（它在隔离 schema 里自己灌种子）· **PG 车道不受影响**（它用自己那套种子）。

⚠️ **别删 `alice` / `erin`** —— `seed_e2e_flows.py` 也建了这两个用户（UI 通道用），
但它们**与流程级残留无关** ⇒ ⇒ ⇒ 清理判据只认 `e2e-%`（`alice` / `erin` 不匹配）✓。

---

## 三 · 镜像与部署物

| 项 | 判据 | 备注 |
|---|---|---|
| 镜像 tag | **不可变**（`pcs-backend:<git-sha>`）⇒ ⇒ ⇒ 不用 `latest` | 回滚 = 换 tag（演练已验）· ⚠️ **当前 compose 用的是 `pcs-backend:local`（可变）** ⇒ ⇒ ⇒ ⇒ ⇒ 要改成 `<git-sha>` 才满足本行 |
| 基础镜像 | ✅ **已钉 digest**（`pcs-backend/Dockerfile` + `pcs-backend/Dockerfile.worker` · **同一个** `sha256:e5b65587…`）⇒ 守卫 `scripts/check_base_image_pin.py` | 系统层 **29 → 6** ⇒ 残余 6 条（修复**只在 trixie**）⇒ **TODO-287** |
| 构建命令 | `docker build --network host --build-arg UV_HTTP_TIMEOUT=1800 …` | ⚠️ **bridge 拉不动官方 CDN** · 默认 600 s 不够 |
| 健康探针 | `GET /api/v1/health` ⇒ ⇒ ⇒ **恒 200** ⇒ ⇒ ⇒ 看 body 的 `status` / `database` | 恒 200 ⇒ **不能只看 HTTP 码** |

---

## 四 · 应急联系人（**模板 · 待人填** ⇒ ⇒ ⇒ 本批**不代填**）

⚠️ **涉及真实人员** ⇒ ⇒ ⇒ **代填 = 编造** ⇒ ⇒ ⇒ ⇒ ⇒ **上线前由实际负责人填写**（见 README §2.7）。

| 角色 | 姓名 | 联系方式（电话 / IM） | 响应时限 | 备注 |
|---|---|---|---|---|
| 值班工程师（一线）| | | | 首响 ≤ 15 min | |
| 升级联系人（二线）| | | | ≤ 30 min | |
| 研发负责人（三线）| | | | ≤ 60 min | |
| DBA（库 / 迁移）| | | | | |
| 运维（部署 / 镜像）| | | | | |
| **备份接收人** | | | | ⚠️ **无周期备份（已裁决维持）** ⇒ 手动备份需有人接收 |
| **告警接收人** | | | | ⚠️ **无 Alertmanager** ⇒ 告警只在面板上，需人工巡检接收 |
| **上线批准人**（Go/No-Go 签字）| | | | 见 [`go-no-go-template.md`](go-no-go-template.md) |

⇒ ⇒ ⇒ **「按角色」先定下来**（名字可后补）⇒ ⇒ ⇒ 但**接收人不能空**
⇒ ⇒ ⇒ ⇒ ⇒ 尤其**备份**与**告警**这两条 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 没人收 ⇒ ⇒ ⇒ ⇒ ⇒ 等于没有。

---

## 五 · 证据落在哪（**别只写「已验证」**）

| 证据 | 位置 |
|---|---|
| 生产就绪技术项（F4）| [`docs/production-readiness-F4-evidence.md`](production-readiness-F4-evidence.md) |
| 生产就绪运维项（F5）| [`docs/production-readiness-F5-evidence.md`](production-readiness-F5-evidence.md) |
| 部署前置清单 | [`docs/deploy-prerequisites.md`](deploy-prerequisites.md) |
| 运维手册（回滚 / 应急）| [`docs/RUNBOOK.md`](RUNBOOK.md) |
| 浏览器回归报告 | `.gstack/qa-reports/`（**gitignored** ⇒ ⇒ ⇒ 关键结论要抄进 `TODOS.md` / `.wolf/STATUS.md`）|
| 未完成的事 | `TODOS.md`（**唯一真相源**）|
