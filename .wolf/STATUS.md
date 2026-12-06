# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-07（第 76 轮 · **批 C = TODO-035**
> PRO/II 物流校验 22 条 —— ⛔ 动手前实测推翻了条目前提 ⇒ 真正要修的是**4 条既有规则的假交叉**）
> ⇒ 台账还开 **58** 条 · ⚠️ 本批**未 push**（等授权）。⚠️ 本文件 ~2k token。

---

## ✅ Done（第 76 轮 · 批 C · 2026-12-07 · ⚠️ **未 push**）—— TODO-035「物流校验 22 条」

| 任务 | 落地 |
|---|---|
| **⛔ 前提被推翻** | 条目点名的「饱和蒸汽压 / 临界压缩因子 / Cv 边界 / 热力学一致性」**不属于这 22 条**（22 条 = spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08）⇒ 且旧实现**只有 4 条 PRX** ⇒ ⇒ ⇒ 本批不是「补 18 条」，而是**先把 4 条修对** |
| **① 修好 4 条假交叉**（核心）| **bug-2289（高）** 4 条 PRX 规则读的「out 侧」**实为 inp 侧**（`parse_proii_files()` 的合并结果里 `out.components/unit_ops/streams` 全是 inp 侧）⇒ ⇒ ⇒ 「两侧一致」= 自己跟自己比 ⇒ **零校验力** ⇒ 规则层搬进新模块，out 侧一律从**只解析 `.out`** 的 `parse_proii_out_sections()` 取 |
| **② 修好真实文件导不进来** | **bug-2287（高）** `parse_proii_files()` 硬要求 banner ⇒ 真实 `.out` 首行是 ASCII logo ⇒ ValueError ⇒ preview 422 ⇒ 改为按**特征段**容错 · **bug-2288（高）** `.out` 的 COMPONENT DATA **永远 0 行**（目录页里就有该段 ⇒ 旧实现永远停在目录页）⇒ 改为「取行数最多的那段」⇒ dmc.out 实测 14 行 · **bug-2290（中）** `.out` 的 INDEX 页里也有 `UNIT n,'UID'` ⇒ 单元清单多出假单元（E02~E08 被误标 HCURVE）⇒ 只认**裸行** |
| **③ 扩展点（用户裁决）** | **模块级规则元组** `PROII_RULES`（`app/services/proii_rules.py` · 22 条）· ctx 一次装 `inp_text` / `out_text` / `parsed` / `out_sections` ⇒ 「要两个输入」「要原文」的规则不必特设形状 · `resolve_proii_import` 签名扩成 `(parsed, *, inp_text, out_text, out_sections)` |
| **④ 破循环依赖** | 新增 `app/services/conflict_types.py`（Conflict / ConflictLevel / ConflictReport）⇒ `conflict_types` ← `conflict_resolver` ← `proii_rules` **单向** ⇒ `conflict_resolver` **原样再导出** ⇒ 既有调用方**不用改 import**、`isinstance` 照旧成立 |
| **⑤ parser 补 out 侧** | 新增三张表 `mass_balance` / `unit_summary_index` / `stream_summary` · banner 容错 · 修好 `component_data` · `CSTR` 进单元正则 ⇒ 真实样本：58 uid（52+6 HCURVE）· 92 streams · 4 条 mass balance |
| **⑥ 接线** | `preview_proii` 真正调用 ⇒ 并入既有 `conflict_report`（桶是 `dict[str, Any]`）⇒ **零 OpenAPI 变更** · ⚠️ **只接预览**（`commit_proii` 不拒 BLOCK ⇒ **TODO-245**）|
| **⑦ 测试 52 例**（10 → 52）| 22 条各**一正一负真断言**（删掉 8 条 `hasattr` **自跳**的假用例 ⇒ ⇒ ⇒ 4 条既有规则**第一次被真正测过**）· 棘轮「22 个 rule_id 全在册且各被命中」· 真实样本冒烟 · 接线断言 · 合并统计 |
| **⑧ 自查修掉** | `_merge_reports` 的 `stats.update()` 会让**后一份覆盖前一份** ⇒ 合并后统计**说谎** ⇒ 改为按合并后的桶重算 · PR-V07 的「加和 ≈ 1.0」在 PRO/II 里是 **100**（百分数）|
| **⑨ 文档修正** | close-report 的**三处假闭环声明**已改 · AUDIT-V2 加更正块（PRX-V05 是 **ERROR** 不是 WARN）· TODOS.md 闭 TODO-035 + 开 TODO-245/246/247 · 归档正文 |
| **闸门（车道逐条列名）** | 默认 **6447 passed / 202 skipped / 8 deselected / 1 xfailed**（760.51 s · 比批 B 多 **42**）· **pcs_test 103 passed**（26.67 s）· PG **53 passed**（52.92 s）· E2E **40 passed**（18.14 s）· 视觉 **4 passed**（5.21 s）· 前端 typecheck 0 · lint 0 · **vitest 1185 passed**（134 文件）· Playwright mock **23 passed** · **真后端 9 passed** · ruff 0 · SAST 0 · 裸字段 **71 = 基线** · OpenAPI `--check-baseline` **RC=0** · 迁移幂等 **0 violations / 148** · 文档闸 + 台账闸 RC=0（**还开 58 / 已闭 163**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 |
| **顺手补了批 B 的漏** | `pcs_test@:5432` 停在 `p10_008`（批 B 只核了 `:5433` 的那个 ⇒ **有两个不同的 `pcs_test`**）⇒ 本批 `upgrade head` 补齐 ⇒ 四库**各起独立进程** `alembic check` **RC=0** + **直查库**确认 revision 与目标列 |
| **登记 3 条** | **TODO-245** 🟡 `commit_proii` 不拒 BLOCK · **TODO-246** 🟡 `block_on_error` 是 no-op / `unit_id` 从不填充 / `_StreamLike` 死代码 · **TODO-247** 🟡 `.inp` **压力单位歧义**（parser 假定 kPa · 真实 `DIMENSION METRIC` 是 kg/cm² ⇒ 存库的 `pressure_pa` 大 100 倍）|

**更早**：第 75 轮批 B = **TODO-034**（Excel 模板版本管理）· 批 A = **TODO-014**（设备「同步中」标记）· 第 74 轮 = QA 遗留清理 · 第 73 轮 = TODO 清理批 9 · 第 72 轮 = 批 8 · 第 71 轮 = TODO-119 · 第 70 轮 = TODO-045 · 第 69 轮 = TODO-229 · 第 68 轮 = TODO-227 · 第 67 轮 = 批 6+7 · 第 66 轮 = 批 5 · 第 62~65 轮 = 批 1~4 · 第 58~61 轮 = **P10-F**。

---

## 🚀 Next quest

1. ⏭ **TODO-230**（`sign_step` 的 `deliverable.sign_status` 闸读**陈旧**行）⇒ ⇒ ⇒ 修它要动**锁序** ⇒ ⇒ ⇒ **独立批 + 先量死锁面**。
2. ⏭ **TODO-245/246/247**（本批新开）⇒ ⇒ ⇒ 若要**一次做完 245+246**（契约债）需**用户裁决**：PRO/II 导入**只提示不拦截**，还是 commit 时**拒 BLOCK**？
3. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划** ⇒ **须经用户批准**才能执行）
4. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人
5. ⚠️ **推送**：第 74 轮**已 push**（`origin/main` = `7140c25e`）⇒ **批 A + 批 B + 批 C 的 commit 全部未 push** ⇒ **需用户授权**才推
6. ⚠️ **批末要手动滚两个产物**（**新增模块 / 改 ORM 列**时）：`pcs-backend/docs/schema_compact_orm.md`
   （`cd pcs-backend && uv run python scripts/gen_compact_orm.py`）· `pcs-backend/docs/openapi-baseline.json`
   （`gate_08` 会重生成 `openapi.json` + 前端类型 ⇒ 再 `cp` 覆盖 baseline）—— ⚠️ **本批两者都无变更 ⇒ 不用滚**

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（**每条都得单独跑**，`pg`/`e2e`/`pcs_test` marker 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· **pcs_test `bash scripts/pytest_pcs_test.sh`（库名 `pcs_test` @ :5433）**
  · PG `bash scripts/pytest_pg.sh`（库名 `pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **有两个不同的 `pcs_test`**：`:5432/pcs_test`（与开发库 `pcs` 同实例）· `:5433/pcs_test`（**车道库**）
  ⇒ ⇒ ⇒ 核迁移时**说清是哪个**，否则「三库都核过了」可能是**假证据**。
- ⚠️ **改了 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ ⇒ ⇒ 中途改文件 ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（本批已因此重跑一次）。
- ⚠️ **「断言」≠「机制被证明」** ⇒ ⇒ ⇒ 每条棘轮都要**做一次变异**看它**红**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ ⇒ ⇒ **TODO 的标题只是线索，不是事实**
  （本批：TODO-035 写「补 22 条」，真缺陷是**4 条既有规则读错了侧**）。
- ⚠️ **交叉校验规则要读被校验的那一侧** ⇒ ⇒ ⇒ 否则是**自己跟自己比** ⇒ **零校验力**（本批新增的 Do-Not-Repeat）。
- ⚠️ **生成物 ↔ 解析器必须有往返用例** ⇒ ⇒ ⇒ spec 自相矛盾时只有它抓得住。
- ⚠️ **端点只 catch `ValueError` ⇒ service 抛的 `PcsError` 漏成 500**。
- ⚠️ **E501 按显示宽度算**（CJK 2 列）⇒ ⇒ ⇒ 只信 `ruff check`。
- ⚠️ **环境事实**：`docker.io` **不可达** ⇒ **只起 `postgres-pgtest` + `redis`** ⇒ ⚠️ **Redis DB 9 陈旧状态会让 PG 车道挂死**
- ⚠️ **后台 pytest 可能被杀 / 日志随会话丢** ⇒ 长跑测试落**项目内**（`pcs-backend/.tmp/*.log`）再读
- ⚠️ `.env` 口令不要写命令行 ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· **退出码 255 不是 1**
- ⚠️ **真后端通道的后端跑完即停**（`scripts/serve_e2e_backend.sh` **整个生命周期占着车道锁** ⇒ PG / E2E 车道起不来）
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· **新测试文件不许自建 ASGI client**（strict_client 棘轮）
- ⚠️ **计划要放项目目录**（`docs/superpowers/plans/`）⇒ ⇒ ⇒ 不是 `~/.claude/plans/`。
