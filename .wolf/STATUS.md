# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **91** 轮 · **批 R** =
> **Merkel 冷却数接前端**（台账 **TODO-270** · 用户裁决 = 独立新页面 + 契约补 `atmosphere_source`））
> ⇒ 台账还开 **55** 条 · 已关闭 **190** 条 · ⚠️ **批 Q 三个 commit + 批 R 四个 commit 未 push**
> ⇒ ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 91 轮 · 批 R · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **R-1 · TODO-270 闭**（用户裁决 = 独立新页面 + 契约补 `atmosphere_source`）| **后端**：`app/api/v1/cool_tower.py::calculate_merkel` 改用 `resolve_atmosphere_basis(db, req.project_id)` ⇒ 响应补 `atmosphere_source`（`PROJECT_BEDD` / `STANDARD`）⇒ **契约变更** ⇒ 已滚 `openapi.json` + `openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts`。**前端**：`src/api/coolTower.ts`（新）+ `src/pages/cool_tower/MerkelPage.tsx`（新）⇒ t1/t2/ia/L-G + 项目作用域 ⇒ 结果卡 `KaV/L`（precision 4）· 生效基准（**Pa → kPa** · precision 3）· 来源标签 · `formula_ref`；接线 `App.tsx` 路由 `cool-tower/merkel` · `routeWrappers.tsx::MerkelRoute` · `MainLayout.tsx` 菜单「工艺计算」组 |
| **R-2 · 两条硬口径** | ① **项目必填** —— `MerkelRequest.project_id` 在契约里是 `required` ⇒ 它既做**访问守卫**又是**基准来源** ⇒ ⇒ ⇒ **没选项目 ⇒ 报错且不发请求**（测试断言 `called === 0`）② **基准取服务端** ⇒ **请求体不含气压字段** ⇒ 客户端**无法伪造**基准（与批 Q 同一口径）|
| **R-3 · 两条容易踩的坑** | ⚠️ **类型只能 `export type … = components['schemas'][…]`** —— 手写 `interface` 会撞 `tests/types/no_handwritten_result_types.test.ts` 的 `SAME_NAME_BASELINE` 棘轮（该正则**看不见 type alias**）⇒ ⇒ ⇒ 契约类型一律 type alias。⚠️ **MSW 精确等式清单** —— `tests/mocks/handlers.test.ts` 的 devOnly ∩ 契约是**精确等式** ⇒ 加 handler **必须**同步改，否则 mock 棘轮红 |
| **R-4 · 棘轮** | **后端 9 例**（`test_cool_tower_merkel_api.py` · 批 N 的 7 例 + 2 例来源断言）⇒ ⚠️ **必须用 `strict_client` + `grant_project`**（`client` fixture 把守卫 mock 成永远 True ⇒ 守卫测试**恒绿**）⇒ **无权 ⇒ 404**。**前端 8 例**（`MerkelPage.test.tsx` · 含「没选项目 ⇒ 不发请求」+「请求体不含 `atmosphere_pa`」）。**mock 2 例**（ajv POST 形状校验 + `atmosphere_source` 必在）|
| **R-5 · 变异自证 6 处** | 全部**实测红**后**还原复绿**（还原后与 `/tmp/*.bak` 逐字一致）：M1 手写 interface ⇒ 类型棘轮红 · M2 去掉项目守卫 ⇒ 「不发请求」例红 · M3 请求体多传气压 ⇒ 形状例红 · M4 mock 删 `atmosphere_source` ⇒ ajv 红 · M5 漏改精确等式清单 ⇒ mock 棘轮红 · M6 删手册路由锚点 ⇒ `check_route_doc_coverage.py` **RC=1**。⚠️ **M6 的教训**：脚本输出 `| tail` 后 `$?` 是 **tail 的退出码（0）** ⇒ ⇒ ⇒ 必须**重定向到文件**再取**脚本自己的**退出码 |
| **闸门（车道逐条列名）** | 默认 **6870 passed**（205 skipped · 8 deselected · 1 xfailed · 871 s）⇒ 基线 6868 **+2** · **pcs_test 103 passed**（27 s）· PG **56 passed**（67 s）· E2E **40 passed**（18 s）· 视觉 **4 passed**（5 s）⇒ 三条 ±0 · 前端 typecheck 0 · lint 0 · **vitest 1208 passed / 136 files**（基线 1198 / 135 ⇒ +10 / +1）· ruff 0 · SAST 未处置高危 0 · 裸字段 **71 ≤ 71** · **G-08 全 5 段通过**（baseline 无漂移）· 迁移幂等 **0 violations / 154** · 文档闸 + 台账闸 RC=0（**还开 55 / 已闭 190**）· 告警规则 RC=0 · 镜像扫描 RC=0 |
| **浏览器回归** | 端口 **5175**（5173/5174 被旧 vite 占）⇒ login **200** ⇒ dashboard 渲染 ⇒ 菜单可点 ⇒ **新路由可达** ⇒ 计算返回 **KaV/L 0.9811** · 基准 **101.325 kPa** · 来源 **STANDARD** · `formula_ref` 齐全 ⇒ **控制台无 error** ⇒ **无 404/500**。⚠️ 抓到 **LOW 缺陷**：UI 文案里**混进了 markdown 的 `**`** ⇒ 单测抓不到（不断言文案）⇒ 只有截图能看见 ⇒ 已修 · **bug-2323** |
| **文档 / 台账** | CHANGELOG 批 R 条目（**发布说明**表：契约 +1 必填字段 + 基准取服务端 + 项目必填收紧）· 计划 `docs/superpowers/plans/2026-12-09-batch-r-merkel-frontend.md` · 手册 §3.10 路由行 + **§3.10.2**（+ 路由锚点 ⇒ `check_route_doc_coverage.py` 要）· 台账 **TODO-270 已闭**（正文搬进归档 + 已关闭索引表 +1 行）· **TODO-271 新开** |
| **提交（⚠️ 未 push）** | `df4359a9` feat(backend) · `f35b5bd8` feat(frontend) · `add9006d` docs(batch-r) · `docs(wolf)`（buglog `bug-2323` + STATUS）|

**更早**：第 90 轮批 Q = **TODO-269**（`p10_015` · 加列 ⇒ **存量行 `record_hash` 全过期** ⇒ 回填须一并重算 · bug-2322）· 第 89 轮批 P = merkel 守卫用例**真测** · 第 88 轮批 O = **TODO-268** · 第 87 轮批 N = **TODO-265/266/267** · 第 86 轮批 M = **TODO-264** · 第 85 轮批 L = **TODO-260~263** · 第 84 轮批 K · 第 83 轮批 J · 第 82 轮 I · 第 81 轮 H · 第 80 轮 G · 第 79 轮 F · 第 78 轮 E · 第 77 轮 D · 第 76 轮 C · 第 75 轮 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 S1 —— TODO-128 全量守卫（基建 + 102 个 request-pid 端点）**：修审计工具盲区（`AUTHZ_GUARDS` 不认 `check_record_access_or_404` · 不认经本地 helper 的间接守卫 ⇒ 148 里 46 条被误判）· 加**反向棘轮**（有守卫的端点必须登记 —— merkel 就是这样漏的）· `AUDITED_PROJECT_SCOPED_ENDPOINTS_MIN` 15→19 · URL 扫描扩到 `@pytest.mark.parametrize` · 泛型守卫套件（**无权 ⇒ 404** + **有权 ⇒ 非守卫 404 正向对照** ⇒ 只测 404 的话「永远拒绝」也能过）⇒ 造不出最小合法请求的进**显式手工清单**（不许静默跳过）。
2. ⏭ **批 S2+ —— 46 个 record-scoped / 间接端点**：records_actions 13 · deliverables 8 · cost_est 7 · supplier 6 · change_impact 3 · cool_tower 3 · open_channel 3 · heat 2 · checklist 1（各自需 ORM 种子 ⇒ S1 结束先给分组确认表）。
3. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
4. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（批 Q 三个 + 批 R 四个 commit 待 push）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q + 批 R 的 commit 全部未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` 在**仓库根** `scripts/`（不在 pcs-backend/scripts）。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**（pre-commit 的 **G-08 钩子会自动滚 + 查漂移** ⇒ 契约类改动**不必手动跑**）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的**（`| tail` 会把 `$?` 换成 tail 的 0）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量**（批 L：6 ⇒ 实测 16 · 批 M：写死四处 ⇒ **只一处** · 批 N：一条 TODO **两件事** · 批 O：**纯计算端点不落库 ⇒ 写路径扫描扫不到** · 批 P：**守卫代码存在** ≠ **守卫被测到** · 批 Q：台账说「收益 0」⇒ 用户裁决后**收益成立** · 批 R：台账说「9 例」⇒ 实测**收集 9 例但只有 7 个函数**（2 个参数化）⇒ ⇒ ⇒ **台账是线索不是事实**）。
- ⚠️ **写路径一旦要读别的表 ⇒ 用 mock session 的老用例会红** ⇒ ⇒ ⇒ 修法是**给 mock 补上那个可 await 的读**（**不是**改生产代码迁就 mock）。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到（不断言文案）⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
