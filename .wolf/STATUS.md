# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **92** 轮 · **批 S1** =
> **TODO-128 的 S1 一半 + TODO-129 的工具盲区** —— 守卫覆盖**数据驱动化**）
> ⇒ 台账还开 **57** 条 · 已关闭 **190** 条 · ⚠️ **批 Q 三个 + 批 R 四个 + 批 S1 一个 commit 未 push**
> ⇒ ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 92 轮 · 批 S1 · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S1-1 · 泛型守卫矩阵**（新） | `pcs-backend/tests/api/v1/test_guard_matrix_strict.py` ⇒ 端点集合**从审计脚本 + `docs/openapi.json` 自动派生** ⇒ ⇒ ⇒ **新端点自动进矩阵** ⇒ ⇒ ⇒ 漏不掉（merkel 就是人工台账漏掉的）。**两条断言缺一不可**：① **无权 ⇒ 404**（与「不存在」逐字同形）② **有权 ⇒ 非守卫 404**（**正向对照** ⇒ 只测 ① 的话「**永远拒绝**」的端点也能过 ⇒ ⇒ ⇒ ② 是 ① 的**牙齿**）|
| **S1-2 · 审计工具的 3 条盲区** | `scripts/audit_list_endpoints.py`：`AUTHZ_GUARDS` 补 `check_record_access_or_404` · 新增 `indirect_guards`（**递归**解析本地 helper）· `conditional_guards`（分支里的守卫）· `required_roles` ⇒ ⇒ ⇒ 守卫端点 **126 → 185**（台账说 129 ⇒ **不可信**）|
| **S1-3 · 棘轮** | ① 有守卫的端点必须落在 S1 矩阵 ∪ S2 台账 ∪ **显式豁免清单**（每条带理由）⇒ **新端点不登记就红** ② 台账下限 **15 → 19**（= 实际 ⇒ 此前**可静默删 4 条**）③ 人工台账 ↔ 矩阵的**漂移闸**（差集每条带理由 + 自证「差集里确实没有端点级守卫」）④ `strict_client` 的 URL 扫描扩到 `@pytest.mark.parametrize`（⚠️ **只算本测试自己用到的那张表** ⇒ 否则同文件别的测试的 URL 被误算 ⇒ **棘轮变空转** ⇒ 空转的棘轮＝没有棘轮）|
| **S1-4 · 修掉的 4 个真缺陷** | ① `GET /util/results` 不传 `project_id` ⇒ **返回全表**（跨项目读）⇒ 改按**调用者的授权项目集合**过滤 ② 三个 util「取最新一条」端点取的是**全局**最新 ⇒ 改为限死在被授权项目内 ③ `POST /change-impact/{type}/{id}/confirm-recalc` **记录不存在时守卫整段不跑** ⇒ 端点照样 200 ⇒ 随后跑**全局** CIA 扫描 ⇒ **越权用户能触发别人项目的 STALE 标记** ⇒ 「不存在」自己抛 404（与守卫**逐字同形**）+ 守卫**无条件**执行 ④ `POST /util/aggregate` **恒 500**（`source_aggregator` 读的 ORM 列名不存在）|
| **S1-5 · 规模（实测 ⇒ 台账不可信）** | 带项目守卫的端点 **185** ⇒ **S1 · request-pid 105**（本批已覆盖）+ **S2 · record-scoped 80**（归批 S2+）⇒ ⇒ ⇒ **无一遗漏**（反向棘轮守着）|
| **S1-6 · 暂缓清单**（带原因，不许静默跳过）| 无权 ⇒ 404 **7**（multipart 3 + 仅 SYSTEM_ADMIN 4）· 正向对照 **26**（需领域种子 25 + 引擎 500 一条）⇒ ⇒ ⇒ **只许减不许增** |
| **闸门（车道逐条列名）** | 默认 **7067 passed**（245 skipped · 8 deselected · 1 xfailed · 912 s）· **pcs_test 103 passed**（46 s）· PG **56 passed**（68 s）· E2E **40 passed**（18 s）· 视觉 **4 passed**（6 s）⇒ 四条 ±0 · 前端 typecheck 0 · lint 0 · **vitest 1208 passed / 136 files** · ruff（`app tests`）0 · SAST 未处置高危 0 · 裸字段 **71 ≤ 71** · **G-08 全 5 段通过**（已滚 baseline）· 迁移幂等 **0 violations / 154** · 文档闸 + 台账闸 RC=0（**还开 57 / 已闭 190**）· 告警规则 RC=0 · 镜像扫描 RC=0 |
| **变异自证 3 处**（全部实测红 ⇒ 还原复跑绿）| M1 守卫**恒拒** ⇒ 正向对照 **73 红** · M2 守卫**恒放**（测试侧：给调用者也授权 ⇒ 守卫理应不拒）⇒ 「无权 ⇒ 404」**74 红** · M3 矩阵**漏一条** ⇒ 反向棘轮 **2 红** ⇒ ⇒ ⇒ 还原后 **182 passed / 40 skipped** |
| **文档 / 台账** | CHANGELOG 批 S1 条目（**发布说明**：4 条行为收紧）· 解法文档 `docs/solutions/security-issues/conditional-guard-is-fail-open.md` · 台账 **TODO-128 / TODO-129 补 S1 段**（两条**仍开着**）· **TODO-272 / TODO-273 新开** |
| **提交（⚠️ 未 push）** | `3e22935` feat(backend) · `docs(wolf)`（buglog `bug-2324…2327` + cerebrum 两条 + STATUS）|

**更早**：第 91 轮批 R = **TODO-270**（Merkel 独立页面 + `atmosphere_source` · bug-2323）· 第 90 轮批 Q = **TODO-269**（`p10_015` 加列 ⇒ **存量行 `record_hash` 全过期** ⇒ 回填须一并重算 · bug-2322）· 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 轮批 L · 第 84 轮批 K · 第 83 轮批 J · 第 82 轮 I · 第 81 轮 H · 第 80 轮 G · 第 79 轮批 F · 第 78 轮批 E · 第 77 轮批 D · 第 76 轮批 C · 第 75 轮批 B · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **批 S2+ —— 80 个 record-scoped 端点**（TODO-128 的另一半）：records_actions 13 · deliverables 8 · cost_est 7 · supplier 6 · change_impact 3 · cool_tower 3 · open_channel 3 · heat 2 · checklist 1。⚠️ **bug-2198 的口径**：记录级端点的守卫 404 与「记录不存在」404 **逐字同形** ⇒ ⇒ ⇒ 只看状态码**恒真** ⇒ ⇒ ⇒ **必须造 ORM 种子**才能分 ⇒ ⇒ ⇒ 逐模块做（先给分组确认表）。
2. ⏭ **TODO-129 的后半**：「逐个判 `role_only` / `none` 是不是真缺口」**没做完** ⇒ 329 个端点里现在 **185** 个 `authz` ⇒ 余 **144**（`role_only` 139 + `none` 5）待判（守卫可能在 service 层 ⇒ **候选缺口 ≠ 真缺口**）。
3. ⏭ **TODO-272**（`POST /cv/calculate` 对缺省 `SG`/`dP_bar` 抛 TypeError ⇒ **500** —— 非守卫缺陷）· **TODO-273**（审计工具**看不见跨模块 service 层守卫** ⇒ `report-builder` 4 个端点被误判 ⇒ 本批用显式差集清单兜住）。
4. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
5. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
6. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⏭ **push 需另行授权**（批 Q 三个 + 批 R 四个 + 批 S1 一个 commit 待 push）。

---

## Context

- 分支 `main` · 上游 `origin/main` = `d38ddf57`（**批 Q + 批 R + 批 S1 的 commit 全部未 push**）。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` 在**仓库根** `scripts/`（不在 pcs-backend/scripts）；`check_sast.py` 也在**仓库根**。
- ⚠️ **`.env` 口令不要写命令行**（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**（pre-commit 的 **G-08 钩子会自动滚 + 查漂移** ⇒ 契约类改动**不必手动跑**）；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的**（`| tail` 会把 `$?` 换成 tail 的 0）⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量**（批 L：6 ⇒ 实测 16 · 批 M：写死四处 ⇒ **只一处** · 批 N：一条 TODO **两件事** · 批 O：纯计算端点不落库 ⇒ 写路径扫描扫不到 · 批 P：**守卫代码存在** ≠ **守卫被测到** · 批 Q：台账说「收益 0」⇒ 用户裁决后**收益成立** · 批 R：台账说「9 例」⇒ 实测**收集 9 例但只有 7 个函数** · 批 S1：台账说 **129** ⇒ 工具只认 **126** ⇒ 实测 **185**）。
- ⚠️ **守卫写在条件分支里 ⇒ 它是 fail-open**（`if project_id is not None:` / `if record is not None:`）⇒ ⇒ ⇒ **按名字找守卫的静态工具看不见位置** ⇒ ⇒ ⇒ 必须同时报「无条件守卫」与「条件守卫」两个集合。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **写路径一旦要读别的表 ⇒ 用 mock session 的老用例会红** ⇒ ⇒ ⇒ 修法是**给 mock 补上那个可 await 的读**（**不是**改生产代码迁就 mock）。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到 ⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
