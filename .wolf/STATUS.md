# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **94** 轮 · **批 S2b**
> = **TODO-128 的 record-scoped 第二部分**：`records/{module}` 族 **14 个端点** + **审计工具跨模块盲区**）
> ⇒ 台账还开 **57** 条 · 已关闭 **190** 条 · ⚠️ **批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 commit 未 push**
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 94 轮 · 批 S2b · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2b-1 · 工具的洞（本批真发现）** | 审计工具 `scripts/audit_list_endpoints.py` 的间接守卫解析**只解析同模块的本地函数** ⇒ ⇒ ⇒ `record_edits.py` 的 `from app.api.v1.records_actions import load_record` 里的守卫**看不见** ⇒ ⇒ ⇒ `GET /records/{module}/{record_id}/edits` 被判成 `role_only` ⇒ ⇒ ⇒ ⇒ **掉出守卫台账 ⇒ 等于「有守卫却从没被测过」**（bug-2328）|
| **S2b-2 · 修法（三条约束防误配）** | 顺着 import 图走：**只认 `app.api.v1.*` 的 import** · **只解析确实被调用过的名字** · **解析到的守卫必须真在那个 helper 的体里** ⇒ ⇒ ⇒ 输出新增 `cross_module_guards` ⇒ ⇒ ⇒ **守卫端点 185 → 186**（**只翻 1 个** ⇒ 没引入同名误配）|
| **S2b-3 · 覆盖 14 个端点** | `records/{module}/{record_id}/*` 全族：`obsolete` · `request-reversal` · `reversal-decision` · `submit-approval` · `approval-step` · `abandon-change` · `comments`(GET/POST) · `initiate-change` · `apply-change` · `change-notice`(GET/POST) · `change-notice/cancel` · `edits` ⇒ ⇒ ⇒ **一个 `PipingResult` 种子 ⇒ 14 条断言**（`{module}` 取 `RECORD_TYPE_REGISTRY` 的**类名**）|
| **S2b-4 · 断言变强** | 负向：404 **且** `code == RECORD_NOT_FOUND`（业务自己抛的 404 混不进来）· 正向：断「**不是守卫的 404**」（**不能**写「非 404」⇒ `change-notice/cancel` 的业务 404 会绊倒正向对照）· ⚠️ **码不是万能的**（`load_record` 对「记录不存在」与「守卫拒绝」同码）⇒ ⇒ ⇒ **种子 + 码**缺一不可 |
| **S2b-5 · 规模修正（实测）** | 守卫端点 **185 → 186** ⇒ S1 **106** + S2 剩余 **47** + S2 已覆盖 **33** = **186** ⇒ ⇒ ⇒ S1 台账基线 **60 → 47**（`test_guard_matrix_strict.py`）|
| **变异自证 4 处** | M1「关掉跨模块解析」⇒ 审计 **2 红** + 矩阵自证 **1 红** · M2「删一条种子」⇒ 覆盖棘轮 **1 红** · M3「给无权者授权」⇒ 负向 **33 红** · M4「撤授权」⇒ 正向 **33 红** ⇒ ⇒ ⇒ 还原后 **98 passed** |
| **QA（5 车道 + 8 闸门 + 前端）** | 默认 **7140 passed / 245 skipped / 8 deselected / 1 xfailed**（16:17 · 上批 7108 ⇒ **+32** = 14×2 + 4）· pcs_test **103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** ⇒ ⇒ ⇒ **逐条跑过、逐条绿（EXIT 全 0）** · 8 闸门全绿 · 前端 typecheck/lint/单测（**136 files / 1208 tests**）全绿 |
| **文档** | CHANGELOG 批 S2b 条目（**无对外行为变化** · 无契约变更）· 解法文档 `docs/solutions/testing-issues/audit-tool-blind-spot-cross-module-guard.md` · 台账 **TODO-128 补 S2b 段**（**仍开着**）· cerebrum §C 两条（守卫 404 的**业务码** · 静态守卫发现要**顺着 import 图**）· buglog **bug-2328**（`fix_commit` `847e9a3`）|
| **提交（⚠️ 未 push）** | `test(backend)`（`847e9a3`）+ `docs(wolf)` 两个 commit |

**更早**：第 93 轮批 S2 = **TODO-128 的 record-scoped 第一部分**（19 个端点 · 共用件 · 三条断言）· 第 92 轮批 S1 = **TODO-128 的 S1 一半 + TODO-129 的工具盲区**（守卫覆盖数据驱动化 · 审计工具 126 → **185** · 修掉 4 个真缺陷）· 第 91 轮批 R = **TODO-270**（Merkel 独立页面 · bug-2323）· 第 90 轮批 Q = **TODO-269**（`p10_015` 加列 ⇒ **存量行 `record_hash` 全过期** · bug-2322）· 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 轮批 L · 第 84 轮批 K · 第 83 轮批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 S2（第三部分）—— 剩 47 个 record-scoped 端点**（TODO-128 未闭）⇒ **按模块分批**（各自需 ORM 种子）：
   `deliverables` 8 · `equipment` 6+1 · `cost-est` 4 · `imports` 3 · `report` 3 · `util` 3 · `change-impact` 3 · `flash` 3 · `heat` 2 · `workspaces` 2 · `records/piping` 6 · `checklist` 1 · `sep-equip` 1 · `workflow-progress` 1 · `equipment-list` 1。
   ⚠️ 已知要处理的坑：`PATCH /workspaces/{id}/archive` **要求 SYSTEM_ADMIN** ⇒ ⇒ ⇒ **bypass** 项目守卫 ⇒ ⇒ ⇒ 须进**显式豁免清单**（带理由）· `deliverables` 的 `matrix_id` **NOT NULL + FK** ⇒ ⇒ ⇒ 须先造 `SignatureMatrix` · `change-impact` 的 `{record_type}` **只认 `PipingResult`**。
2. ⏭ **TODO-129 的后半**：「逐个判 `role_only` / `none` 是不是真缺口」**没做完** ⇒ 守卫端点现在 **186** 个 ⇒ 余 **144**（`role_only` 139 + `none` 5）待判（守卫可能在 service 层 ⇒ **候选缺口 ≠ 真缺口**）。
3. ⏭ **TODO-272**（`POST /cv/calculate` 对缺省 `SG`/`dP_bar` 抛 TypeError ⇒ **500** —— 非守卫缺陷）· **TODO-273**（审计工具**看不见跨模块 service 层守卫** ⇒ `report-builder` 4 个端点被误判 ⇒ 本批用显式差集清单兜住；⚠️ 本批修的是 **api 层**跨模块，**service 层**盲区仍在）。
4. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
5. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⏭ **push 需另行授权**（批 Q 三个 + 批 R 四个 + 批 S1 两个 + 批 S2 两个 + 批 S2b 两个 = **13 个 commit** 待 push）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q + 批 R + 批 S1 + 批 S2 + 批 S2b 的 commit 全部未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**（pre-commit 的 **G-08 钩子会自动滚 + 查漂移**）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**（批 S1 的 M2 · 批 S2 的 M5 · 批 S2b 的 M3/M4 都是这个口径）。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ ⇒ ⇒ 只会「安静地少守一个端点」⇒ ⇒ ⇒ 修盲区时要问「有没有**反向用例**钉住它」（批 S2b：合成夹具 + **反向夹具** + 真模块回归）。
- ⚠️ **「台账/上一批报告里的规模」不可信 ⇒ 动手前先量**（批 L：6 ⇒ 实测 16 · 批 M：写死四处 ⇒ **只一处** · 批 N：一条 TODO **两件事** · 批 O：纯计算端点不落库 ⇒ 写路径扫描扫不到 · 批 P：**守卫代码存在** ≠ **守卫被测到** · 批 Q：台账说「收益 0」⇒ 用户裁决后**收益成立** · 批 R：台账说「9 例」⇒ 实测**收集 9 例但只有 7 个函数** · 批 S1：台账说 **129** ⇒ 工具只认 **126** ⇒ 实测 **185** · 批 S2：上一批报告的 **105 / 80** 是**棘轮上限** ⇒ 实测 **106 / 79** · 批 S2b：工具修好盲区 ⇒ **185 → 186** ⇒ 台账要跟着走）。
- ⚠️ **守卫写在条件分支里 ⇒ 它是 fail-open** ⇒ ⇒ ⇒ 但**条件守卫不一定都是洞** ⇒ ⇒ ⇒ 判据：**「不满足条件的那一支」若也 404 ⇒ 无害**（`/cost-est/results/{id}` 实测无害）。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **写路径一旦要读别的表 ⇒ 用 mock session 的老用例会红** ⇒ ⇒ ⇒ 修法是**给 mock 补上那个可 await 的读**（**不是**改生产代码迁就 mock）。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到 ⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
