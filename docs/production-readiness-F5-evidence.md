# P10-F · F5 证据档（生产就绪 · **运维项**）· 2026-12-01

> 判据出处：`docs/superpowers/plans/2026-11-17-p10-batch-f-production-readiness.md` §F5
> （SPEC §3.2.7 的「监控告警演练 / 备份恢复演练 / 应急联系人 / 上线检查清单 / Go-No-Go」）
>
> 纪律（同 F4）：① **「真跑过」≠「按步骤跑通」**，措辞分开；② 演练批**不偷偷改产品代码**，要改的登记 TODO（本批 3 条：224/225/226）。

---

## F5-T1 · 监控告警演练（三条路径：**两条通、一条不通**）

| 路径 | 结果 | 证据 |
|---|---|---|
| **触发** | 通过 | `promtool test rules` **SUCCESS**（6 条规则全覆盖）；运行中的 `pcs-prometheus-1` 里 `BackendDown` **真的在 firing** |
| **恢复** | 通过 | 断言里 `up` 回 1 ⇒ 告警**消失**（合成输入）|
| **静默** | **不通** | `web.enable-admin-api = false` ⇒ `POST /api/v1/silences` ⇒ **404** |
| **升级** | **不通** | **无 Alertmanager**（人裁 2026-11-24 裁决 ⑤）⇒ 告警只在 Prometheus 面板上 |

### 新增的可执行断言

```bash
$ cd pcs-backend && bash scripts/check_alert_rules.sh
=== ① 规则语法检查（promtool check rules）
  SUCCESS: 6 rules found
=== ② 告警行为断言（promtool test rules）
  SUCCESS
[OK] 告警规则：语法合法 + 六条规则的触发/恢复行为都符合预期
```

- `deploy/prometheus/rules.test.yml`（新）：合成输入序列 ⇒ 断言「第几分钟 firing / 消失」
- `pcs-backend/tests/scripts/test_check_alert_rules.py`（4 例）：
  ① 每条规则都要有断言 ② 断言不许引用**不存在**的告警名 ③ 检查脚本不许动运行中的监控栈

### 为什么不去改运行中的 Prometheus

`web.enable-lifecycle = false` ⇒ 改规则**不能热重载** ⇒ 只能**重建容器** ⇒ 打断正在跑的监控。
改用**合成输入**（零副作用 · 可复跑 · 能进 CI）；运行中那个栈的证据另取（`BackendDown` 真在 firing）。

### 两个缺口（已裁决维持现状 · 见 README §2.7）

1. **静默**：admin API 关着 ⇒ 运维**没法静默告警**
2. **升级**：无 Alertmanager ⇒ 告警**不外发** ⇒ **没人被通知**

⇒ SPEC §3.2.7 验收标准第 6 条（「静默与升级验证」）**当前不可能达成** ⇒ 上线检查清单的第一条就是它。

---

## F5-T2 · 备份恢复演练（**真跑过**）

```bash
$ cd pcs-backend && uv run python scripts/backup_restore_drill.py \
      --keep-dump "../backups/pcs-$(date +%F-%H%M%S).dump"
[1/6] 数源库关键表行数（dump 之前）
      projects: 1 行 / users: 4 行 / user_projects: 4 行 / streams: 2 行 / workspaces: 2 行
[2/6] dump 源库 pcs → backups/pcs-2026-12-01-181857.dump   （0.71 MB · 恢复点已留存）
[3/6] 建临时库 pcs_backup_drill_ddc5a63d
[4/6] 恢复到 pcs_backup_drill_ddc5a63d
[5/6] 断言 ① 恢复库的 revision == code head
      revision = p10_007 == code head ✔   == 源库 revision(p10_007) ✔
[6/6] 断言 ②③ 行数一致 + alembic check
      projects 1 / users 4 / user_projects 4 / streams 2 / workspaces 2（全 ✔）
      alembic check exit 0 ✔
[OK] 备份演练通过 ⇒ 恢复出来的库可用
EXIT=0 · 耗时 7 秒
```

**结论**：

| 项 | 实测 | 目标 | 判定 |
|---|---|---|---|
| **RTO**（恢复耗时）| **7 秒** | ≤ 2 h | 通过（⚠️ 这是**恢复动作**的耗时，不含「发现故障 + 决策 + 取恢复点」的人工时间）|
| **恢复可用性** | revision == code head · 行数一致 · `alembic check` exit 0 | — | 通过 |
| **RPO** | **无界** | ≤ 30 min | **不通过 ⇒ 已裁决维持现状（见 README §2.7）** |

⇒ 缺口：全仓**没有** cron / systemd timer / 备份服务 ⇒ 备份**只有手动一条命令** ⇒ RPO 无界。
⇒ 「恢复」这侧是好的，缺的只是「多久备一次」（周期 · 保留策略 · 存哪 ⇒ 同机 = 同一次故障就没了）。

---

## F5-T3 · 应急联系人（**模板已交，填表交人**）

- 模板落 [`docs/release-checklist.md`](release-checklist.md) §四（8 个角色：值班 / 升级 / 研发 / DBA / 运维 / 备份接收人 / 告警接收人 / 上线批准人）
- ⚠️ **涉及真实人员 ⇒ 本批不代填**（代填 = 编造）⇒ 上线前由负责人填（README §2.7）
- ⚠️ 两个接收人**不能空**：备份（无接收人 ⇒ 备份没人收）、告警（无接收人 ⇒ 面板没人看）

---

## F5-T4 · 上线检查清单

[`docs/release-checklist.md`](release-checklist.md)：

- §⓪ **当前状态：未满足上线条件**（3 项未达成：告警静默/升级 · 周期性备份 · 应急联系人）
- §一 **SPEC §3.2.7 的 9 条验收标准逐条**（每条带**命令** + **证据链接** + 结论）
- §二 **每个环境上线前必跑的命令**（按顺序；车道**逐条列名** ⇒ 不许只写「车道绿」）
- §三 镜像与部署物（不可变 tag · 健康探针恒 200 ⇒ 看 body 不只看码）
- §四 应急联系人模板（**待填**）
- §五 证据落在哪

⚠️ **不得写「CI 会跑 E2E」** ⇒ 既有裁决「不新建 CI 流水线」（D25）⇒ **本仓没有 CI**。

---

## F5-T5 · Go/No-Go 会议纪要模板

[`docs/go-no-go-template.md`](go-no-go-template.md)：

- 「决策」与「签字」栏**留空** ⇒ **不代填 / 不代签**（模板填出来的「Go」是**假凭证**）
- 逐条过 9 条验收标准（任一条「不过」⇒ 决策**只能** NO-GO）
- **回退条件**（上线前先说好）⇒ 回退动作 = 换上一个镜像 tag（演练过的）
- 填完**存进仓库** `docs/go-no-go/YYYY-MM-DD-<环境>.md`（只在聊天记录里 ⇒ 三个月后没人找得到）

---

## 未处置清单（本批**故意**不做 ⇒ 全部有编号）

| 编号 | 事项 | 为什么不动 |
|---|---|---|
| **TODO-224** | **没有周期性备份** ⇒ RPO 无界（要求 ≤ 30 min）| 周期 / 保留策略 / 存哪 = **运营决策** ⇒ 交人；2026-12-19 裁决**维持暂不做**，已迁移到 README §2.7 / Runbook §1.5 作上线前签认项 |
| **TODO-225** | 告警的**静默**与**升级**两条路径不存在 | 装不装 Alertmanager = **架构 + 运营决策** ⇒ 交人（开 admin API 会暴露 TSDB 删除面 ⇒ 代价大）；2026-12-19 裁决**维持不装**，已迁移到 README §2.7 / Runbook §1.5 |
| **TODO-226** | 应急联系人未明确 | 涉及**真实人员** ⇒ 不代填；上线前由实际负责人填写（见 `release-checklist.md` §四 / README §2.7）|

⚠️ 本批**没有**顺手做的事：没装 Alertmanager、没开 admin API、没加 cron、没填任何人的联系方式。

---

## 批末闸门（全绿）

| 闸门 | 结果 |
|---|---|
| 后端默认车道（`uv run pytest`） | **6319 passed, 166 skipped, 8 deselected, 1 xfailed** · EXIT=0 · 12m03s |
| PG 车道（`scripts/pytest_pg.sh`） | **48 passed** |
| E2E 车道（`scripts/pytest_e2e.sh`） | **40 passed** |
| 前端 typecheck / lint / vitest | clean · clean · **131 files / 1162 passed** |
| 文档闸（`scripts/check_docs_complete.sh`） | exit 0（新增 4 份必检文档）|
| TODO 台账闸 | exit 0（还开着 86 条）|
| SAST 闸 / 镜像扫描闸 | exit 0 / exit 0 |
| **告警规则闸**（`scripts/check_alert_rules.sh` · 新） | exit 0（6 条规则语法 + 行为断言）|
| 浏览器回归 | 6 条路由全通 · 控制台无 error · 网络无 404/500 |
