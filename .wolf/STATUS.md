# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **95** 轮 · **批 S2c**
> = **TODO-128 的 record-scoped 第三部分**：`records/piping` 族 **6 个端点** +
> `change-impact` 族 **3 个端点**）
> ⇒ 台账还开 **57** 条 · 已关闭 **190** 条 · ⚠️ **批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 + 批 S2c 两个 commit 未 push**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 95 轮 · 批 S2c · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2c-1 · 覆盖 9 个端点** | `records/piping` 族 **6**（列表 / 详情 / 新建 / 转移 / 废弃 / 快照）· `change-impact` 族 **3**（`confirm-recalc` / `confirm` / `manual-adjust`）⇒ ⇒ ⇒ **复用已存在的 `PipingResult` 种子 ⇒ 零新增 ORM 种子**|
| **S2c-2 · 守卫端点不变** | 本批**无工具改动** ⇒ 守卫端点仍 **186**（`role_only` 132 · `none` 11）⇒ ⇒ ⇒ S2 已覆盖 **33 → 42** · S2 剩余台账 **47 → 38** ⇒ ⇒ ⇒ **186 = 106 + 38 + 42**（无一遗漏）|
| **S2c-3 · 三个新坑** | ① `records/piping` 的守卫在「**工作区**」上（`WORKSPACE_NOT_FOUND`）⇒ 且 `workspace_id` 是**必填 query** ⇒ ⇒ ⇒ 新增 `query_from_seed` ② 「零写入」的**快照法对新建型端点恒真**（看不见新建的行 ⇒ 假绿）⇒ ⇒ ⇒ 改断**行数**（`zero_write="count"`）③ `change-impact` 的守卫码与业务码**逐字同形**（都是 `HTTP_404`，TODO-187b 防枚举）⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**|
| **变异自证 6 处** | M1「删一条种子」⇒ 覆盖棘轮 + 台账棘轮 **2 红** · M2「给无权者授权」⇒ 负向 **42 红** · M3「撤授权」⇒ 正向 **42 红** · M4「守卫码改成 `HTTP_404`」⇒ **6 红**（证明码层在承重）· M5「去掉 `workspace_id` query」⇒ **6 红**（证明 query 在承重）· M6「让新建端点真写进去」⇒ 「零写入」**行数**断言 **红**（1 → 2）（证明它非恒真）⇒ ⇒ ⇒ 还原后 **269 passed / 40 skipped**|
| **QA（5 车道 + 8 闸门 + 前端）** | 默认 **7158 passed / 245 skipped / 8 deselected / 1 xfailed**（**跑 3 次**：2 次完整 + 1 次分两段 ⇒ 数目一致）· pcs_test **103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** ⇒ ⇒ ⇒ **逐条跑过、逐条绿（EXIT 全 0）** · 8 闸门全绿 · 前端 typecheck/lint/单测（**136 files / 1208 tests**）全绿 ⇒ 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-09-batch-s2c.md`|
| **文档** | CHANGELOG 批 S2c 条目（**无对外行为变化** · 无契约变更）· 解法文档 `docs/solutions/testing-issues/zero-write-snapshot-is-vacuous-for-create-endpoints.md` · 台账 **TODO-128 补 S2c 段**（**仍开着**）· cerebrum §C 补 3 条（快照法对新建型端点恒真 · 守卫可能在工作区上 · 码分不出时靠种子）⇒ ⇒ ⇒ **无新增 buglog 条目**（生产端点侧本批**没发现缺陷**）|
| **提交（⚠️ 未 push）** | `test(backend)` + `docs(wolf)` 两个 commit |

**更早**：第 94 轮批 S2b = **TODO-128 的 record-scoped 第二部分**（`records/{module}` 族 14 个端点 + **审计工具跨模块盲区** · bug-2328）· 第 93 轮批 S2 = **record-scoped 第一部分**（19 个端点）· 第 92 轮批 S1 = **TODO-128 的 S1 一半 + TODO-129 的工具盲区**（守卫覆盖数据驱动化 · 审计工具 126 → **185**）· 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 轮批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 S2（第四部分）—— 剩 38 个 record-scoped 端点**（TODO-128 未闭）⇒ **按模块分批**（各自需 ORM 种子）：
   `deliverables` 8 · `equipment` 6+1 · `cost-est` 4 · `imports` 3 · `report` 3 · `util` 3 ·
   `flash` 3 · `heat` 2 · `workspaces` 2 · `checklist` 1 · `sep-equip` 1 ·
   `workflow-progress` 1 · `equipment-list` 1。
   ⚠️ 已知要处理的坑：`PATCH /workspaces/{id}/archive` **要求 SYSTEM_ADMIN** ⇒ ⇒ ⇒ **bypass** 项目守卫 ⇒ ⇒ ⇒ 须进**显式豁免清单**（带理由）· `deliverables` 的 `matrix_id` **NOT NULL + FK** ⇒ ⇒ ⇒ 须先造 `SignatureMatrix`。
2. ⏭ **TODO-129 的后半**：「逐个判 `role_only` / `none` 是不是真缺口」**没做完** ⇒ 守卫端点现在 **186** 个 ⇒ 余 **143**（`role_only` **132** + `none` **11**）待判（守卫可能在 service 层 ⇒ **候选缺口 ≠ 真缺口**）。
3. ⏭ **TODO-272**（`POST /cv/calculate` 对缺省 `SG`/`dP_bar` 抛 TypeError ⇒ **500** —— 非守卫缺陷）· **TODO-273**（审计工具**看不见跨模块 service 层守卫** ⇒ `report-builder` 4 个端点被误判 ⇒ 靠显式差集清单兜住；⚠️ 批 S2b 修的是 **api 层**跨模块，**service 层**盲区仍在）。
4. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
5. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⏭ **push 需另行授权**（批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 + 批 S2c 两个 = **15 个 commit** 待 push · `origin/main` = `d38ddf57`）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q + R + S1 + S2 + S2b + S2c 的 commit 全部未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出文件 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈16 分钟）必须带这个参数。⚠️ **别用 `ps` 判后台任务死活** ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ 计数恒 0 ⇒ **假「没跑」** ⇒ ⇒ ⇒ 判据用**车道脚本自己的锁**（再起一条 PG/E2E 车道会被「另一条车道正在跑」挡下 ⇒ 那是有效证据）。
- ⚠️ **闸门脚本别与任何车道并发跑**（本批自撞过：`check_sast.py` 与默认车道同时跑 ⇒ 默认车道里 `test_check_sast.py` 报 **2 条假红** ⇒ ⇒ ⇒ 隔离复跑 14 passed ⇒ 不是代码缺陷 ⇒ ⇒ ⇒ 真出假红**先隔离复跑**再动代码）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（pre-commit 的 **G-08 钩子会自动滚 + 查漂移**）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**（批 S1 的 M2 · 批 S2 的 M5 · 批 S2b 的 M3/M4 · 批 S2c 的 M2/M3 都是这个口径）。
- ⚠️ **「整条断言有牙」≠「每一层都在承重」** ⇒ ⇒ ⇒ 批 S2c 补了 M4/M5/M6 三处**逐层**变异（码层 / query 参数 / 零写入的行数判据）⇒ ⇒ ⇒ 各自单独打掉一层。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ ⇒ ⇒ 只会「安静地少守一个端点」⇒ ⇒ ⇒ 修盲区时要问「有没有**反向用例**钉住它」（批 S2b：合成夹具 + **反向夹具** + 真模块回归）。
- ⚠️ **「台账/上一批报告里的规模」不可信 ⇒ 动手前先量**（批 L · 批 M · 批 N · 批 O · 批 P · 批 Q · 批 R · 批 S1 · 批 S2 · 批 S2b 各有实例）。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **写路径一旦要读别的表 ⇒ 用 mock session 的老用例会红** ⇒ ⇒ ⇒ 修法是**给 mock 补上那个可 await 的读**（**不是**改生产代码迁就 mock）。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到 ⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
