# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **99** 轮 · **批 S2g**
> = **TODO-273 闭**：审计工具的 **service 层盲区** ⇒ 守卫端点 **186 → 212**
> ⇒ 那 **26** 个端点此前「**有守卫却从没被测过**」⇒ 现在全部有真断言）
> ⇒ 台账还开 **56** 条 · 已关闭 **192** 条 · ⚠️ **待 push = 6 个 commit**（批 S2e 两个 + 批 S2f 两个 + 批 S2g 两个；⚠️ 批 S2d 及以前**已 push** ⇒ `origin/main` = `5b67198f`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 99 轮 · 批 S2g · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2g-1 · 三条盲区** | 审计工具 `scripts/audit_list_endpoints.py` 补三条**各自独立**的盲区：① `AUTHZ_GUARDS` 不认 `has_project_access`（**服务层谓词**）② 跨模块解析**只认 `app.api.v1.*`** ⇒ 扩到 `app.services.*`（**按模块自己的路径**解析 ⇒ 认错人不再可能）③ 只有「**模块级函数表**」⇒ `DefinitionService.publish`/`.reject` 这类**类方法**不在表里 ⇒ 新增「形状二」（`_class_method_map` + `_instance_method_calls`）|
| **S2g-2 · 实测影响** | 守卫端点 **186 → 212**（**+26**）⇒ S1 矩阵 **106 → 108** · S2 已覆盖 **79 → 103**（+24 · 5 族：streams 14 · state-points 3 · lineage 3 · report-builder 2 · 批量 2）|
| **S2g-3 · 三族断言形状** | 抛 **404**（streams / state-points / lineage / report-builder）· 失败项 + **207**（`streams/batch-submit`）· 失败项 + **200**（`equipment-list/bulk-sync`）⇒ ⇒ ⇒ **批量端点「无权 ⇒ 404」恒假** ⇒ 另开 `mode="batch"` 一档 |
| **S2g-4 · 变异自证 4 处** | M1 删 `has_project_access` ⇒ **3 红** · M2 改窄服务层白名单 ⇒ **3 红** · M3 清空类方法表 ⇒ **3 红** · M4 删一条 S2G 规格 ⇒ 棘轮红 ⇒ ⇒ ⇒ ⚠️ **M2 抓到「常量摆设」**（`CROSS_MODULE_PACKAGES` 声明了却**从未被读** ⇒ 白名单形同虚设 ⇒ 改窄白名单**一条都没红**）|
| **QA（5 车道 + 8 闸门 + 前端）** | **车道逐条**：默认 **7295 passed** · pcs_test **103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** ⇒ 全 EXIT=0 · **闸门 8 道全 EXIT=0**（ruff · SAST 高危未处置 0 · 告警 6 规则行为符合 · 文档+台账 56/192/168 · 载荷裸字段 71 ≤ 基线 71 · G-08 无漂移 · 迁移 154 迁移 0 violation · 镜像应用层未处置 0）· **前端** typecheck/lint/vitest 全 EXIT=0（**136 files / 1208 tests passed**）⇒ 见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-09-batch-s2g.md` |
| **文档** | CHANGELOG 批 S2g 条目 · 解法文档 `docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md` · 台账 **TODO-273 已闭**（正文搬进 `docs/archives/TODOS-closed.md`）· **新登记 `TODO-274`**（`GAS`/`TWO_PHASE` 经 API 不可用 ⇒ 契约变更 ⇒ 须先写计划 + 用户批准）· buglog **`bug-2330`**（`fix_commit` = `27d6de51`）|
| **提交（⚠️ 未 push）** | `fix(backend)` + `docs(wolf)` 两个 commit |

**更早**：第 98 轮批 S2f = **TODO-272**（`cv` 缺省 ⇒ 422 而非 500）+ **③ 同族普查**· 第 97 轮批 S2e（TODO-128 的 record-scoped 第五部分（收尾））· 第 96 轮批 S2d · 第 95 轮批 S2c · 第 94 轮批 S2b · 第 93 轮批 S2 · 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **TODO-273 已闭（批 S2g）** ⇒ ⇒ ⇒ **TODO-129 的后半** = 「逐个判 `role_only` / `none` 是不是真缺口」
⇒ ⇒ ⇒ **判据表已写完**（115 条候选逐条判成 ①不需要 / ②有守卫但工具看不见 / ③真缺口 / ④按项目过滤 / ⑤刻意放宽）
⇒ ⇒ ⇒ ⇒ **7 条真缺口**（`equip-lib/settle` · `imports/excel/template` · `locks` ×3 · `restriction/calculate` · `imports/expired`）
⇒ ⇒ ⇒ ⇒ **锁那 3 条与 ADR-0048「锁判定不查库」冲突** ⇒ ⇒ ⇒ **须裁决** ⇒ ⇒ ⇒ 只登记不动手。

1. ⏭ **批 S2h（TODO-129 后半 · 落地）**：① 审计工具再补一条盲区（`check_user_project_access` · **服务层 classmethod**）⇒ 守卫端点 **212 → 214**（`equip_list` 的 GET/DELETE）② 那 2 条端点**进 S2 矩阵**（此前**从没有过任何断言**）③ 修 4 条真缺口（`equip-lib/settle` · `imports/excel/template` · `restriction/calculate` ⇒ 补 404 守卫 · `imports/expired` ⇒ 改按项目过滤）④ `locks` ×3 **只登记**（ADR-0048 冲突 ⇒ 须裁决）。
2. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：**计划已写** `docs/superpowers/plans/2026-12-09-todo-271-merkel-integral.md`（D1 落库形态 / D2 手填路径 / D3 `atmosphere_source` 是否一起落）⇒ ⇒ ⇒ **未获批准前不得改实现**。
3. ⏭ **TODO-274**（`GAS`/`TWO_PHASE` 契约缺字段 ⇒ 恒 422 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）。
4. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」）· **T-08 / B-5**（大改 · 须先写计划）· **T-02**（未裁决）· **P10-D 压测** · **TODO-259**（cerebrum 清退）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（⚠️ **实测 6 个 commit** 待 push ⇒ ⇒ ⇒ 台账里那个「19 个」是**过期数字** ⇒ ⇒ ⇒ **动手前先量**）。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`5b67198f`**（批 S2d docs）⇒ ⇒ ⇒ **待 push = 6 个**。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；`check_migration_idempotency.py` 在 **`pcs-backend/scripts/`**（不在仓库根 ⇒ 根目录跑会 file-not-found）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`；**`alembic` 走 `uv run python`**。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈17~20 分钟）必须带这个参数。⚠️ **别用 `ps` 判后台任务死活** ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ 计数恒 0 ⇒ **假「没跑」**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 假红）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ 修盲区时要问「有没有**反向用例**钉住它」⇒ ⇒ ⇒ 批 S2g 的 M2 抓到「**常量摆设**」（声明了却从未被读 ⇒ 改窄白名单**一条都没红**）⇒ ⇒ ⇒ **新增的「配置项」必须有一条只依赖它的用例**。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它（⚠️ 但 `UserProjectService.check_user_project_access` **没有**这个 bypass ⇒ 那类端点**可以**用 SYSTEM_ADMIN 过角色闸）。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
