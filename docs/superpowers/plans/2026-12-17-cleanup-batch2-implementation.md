# 「完全清理」批 2 实施计划 · A 组裁决落地（后端 + 契约 · 严闸）（2026-12-17）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 A 组 **8 条**已裁口径落成代码与契约 ——
`TODO-311`（四类边界硬阻断）· `TODO-309`（`/report/generate` 拦 `EQUIPMENT_LIST`）·
`TODO-308`（设备一览表走**交付物签署矩阵**发布）· `TODO-299`（矩阵版本目的统一 13 值 + 第二道比对）·
`TODO-301`（SPEC P7 §4.3 状态联动三处偏差 ⇒ **按 SPEC 改实现**）· `TODO-306`（哈希扫描扩到 8 个来源模块）·
`TODO-150`（AI 端点权限 = 项目角色 + 补 403 契约）· `TODO-307`（**仅 M8** · `propagate_to_equipment` 放行非 `PipingResult`）。

**Architecture:** 一条**自下而上**的链 ⇒ 每一步都给上一步「可判定的输入」：
① **词表与矩阵**（`TODO-299`）⇒ 矩阵侧 `version_purpose` 与交付物**同一套 13 值** ⇒ 加第二道比对（409）；
② **闸与路**（`TODO-311` + `TODO-309` + `TODO-308`）⇒ 发布**只有一条路**（签署矩阵），
   路有**四道硬阻断**；③ **联动与恢复**（`TODO-306` → `TODO-301` → `TODO-307` M8）⇒
   来源状态**同状态**落到设备 ⇒ 哈希扫描先覆盖 8 模块 ⇒ 「重算哈希不变 ⇒ 自动恢复」才判得出来
   ⇒ ⇒ ⇒ `propagate_to_equipment` 最后才放行非 `PipingResult`（否则出现**行为窗口**）；
④ **AI 权限**（`TODO-150`）⇒ 独立线（不动前三条）⇒ 项目角色 + 403 进契约。
**唯一硬阻塞 = 人工**：存量签署矩阵的 `version_purpose` 归一映射**逐条人核**（Task 0）。

**Tech Stack:** FastAPI · SQLAlchemy 2.0 async · Alembic · PG18 · Vite/React/antd · vitest+MSW。

**Spec:** 总纲 = `docs/superpowers/plans/2026-12-17-full-cleanup-plan.md`（「批 2」段）
· 裁决记录 = `docs/ce-decisions/2026-12-17-open-item-rulings.md`（A1 / A2 / A3-① / A5 + 实施参数 **P1 / P3 / P4**）
· 台账 = `TODOS.md`（**唯一真相源** · 还开 **20** 条）

## Global Constraints

- **不改 `spec/` 原件** ⇒ SPEC 修订一律出 `docs/PCS-NOTE-SPEC-*.md`。
- **ADR-0002** ⇒ 只追加「修订记录」，不重写 ADR 正文。
- **契约真变**（本批：409 第二道比对 / 403 分支 / 发布端点接矩阵）⇒ G-08 闸 exit 1 ⇒ 滚 `pcs-backend/docs/openapi-baseline.json`
  ⇒ ⇒ ⇒ **连带重生成** `pcs-frontend/openapi.snapshot.json` 与 `src/types/api.d.ts`
  ⇒ ⇒ ⇒ **前端三闸必须重跑**（Task 12）。
- **第二道比对的位置**（`TODO-299`）⇒ 必须放在**幂等探针与状态闸之后** ⇒ ⇒ ⇒ **契约零变化**
  ⇒ ⇒ ⇒ 重复请求的错误码**仍**是 `DELIVERABLE_ALREADY_ISSUED`。
- **迁移改了 schema 而 ORM 未跟** ⇒ 单测照绿、真库会炸 ⇒ 改 `alembic/versions/*` **必须**手动核对 ORM 列同步。
- **两库各跑一次 `alembic check`**（`pcs` / `pcs_test`）⇒ **独立进程** ⇒ 直查 `alembic_version`。
- **新增/改模块 ⇒ 重生成** `docs/architecture/module-dependencies.md`
  （`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`）。
- **改 ORM 列 ⇒ 重生成** `docs/schema_compact_orm.md`。
- **口令只走 `DATABASE_URL` 环境变量**；**绝不** `Config.set_main_option('sqlalchemy.url', …)`。
- **PG 车道与 E2E 车道绝不并发**（同一 `pcs_pgtest` ⇒ DDL 等锁）。
- **每批末闸门**：五条车道**逐条列名 + 跑没跑 + 多少 passed + skip 数**（skip 只许减不许涨）
  ⇒ 16 条仓内闸门**逐条退出码** ⇒ 两库 `alembic check` ⇒ 前端三闸 ⇒ 浏览器回归。
- **不 push**；**不用** `git checkout <commit> --detach`。
- **`.gstack/` 报告不入库** ⇒ 关键结论同步进 `TODOS.md`（Task 13）。
- ⚠️ **严闸会拦下现有用法** ⇒ ⇒ ⇒ **不许偷偷放宽闸** ⇒ ⇒ ⇒ 存量里「本来就不该发的」**显式登记**给人核。

## Review Focus

本批最容易咬人的五类输入（逐条钉到拥有它的那个 Task）：

1. **存量矩阵是旧自由词表**（`DESIGN` / `PUBLISHED` / `DRAFT`）⇒ 加第二道比对会把它们**全部拦死**
   ⇒ Task 0/1/2 ⇒ 期望：**先出清单逐条人核** ⇒ 迁移**写清归一映射** ⇒ 未核完**不上迁移**。
2. **比对位置放错**（放在幂等探针**之前**）⇒ 重复请求的错误码从 `DELIVERABLE_ALREADY_ISSUED` 变成 409
   ⇒ Task 3 ⇒ 期望：**旧行为逐字未变**（有一条守卫专门断这个）。
3. **`OBSOLETE` 自动置位不可逆**（设备行签审状态被系统改掉 ⇒ 用户撤不回来）⇒ Task 8
   ⇒ 期望：**人工恢复路径**存在（独立端点 + 审计行）⇒ 没有它 ⇒ 本批**不能收口**。
4. **`STALE` 自动恢复判不出来**（哈希扫描只扫 `PipingResult` ⇒ 「重算哈希不变」永远不成立）
   ⇒ Task 7/9 ⇒ 期望：8 个来源模块**各一例**守卫 ⇒ 退回只扫 `PipingResult` ⇒ 7 例红。
5. **AI 端点只加 403 不落角色集合** ⇒ 前端按码分流的分支缺一个 403 ⇒ 错误提示退回兜底
   ⇒ Task 11 ⇒ 期望：角色集合**进 `/meta/error-codes` + 契约**（可查）。

---

## 落地图（8 条 → 13 个 Task）

| 条目 | Task | 一句话 |
|---|---|---|
| **人工前置** | 0 + 1 | 存量口径比对 ⇒ **清单落仓内** + **逐条人核** |
| `TODO-299` | 2 + 3 | 词表归一（迁移）⇒ 第二道比对（409）|
| `TODO-311` | 4 | 四类边界硬阻断（409 ×4）|
| `TODO-309` | 5 | `/report/generate` 拦 `EQUIPMENT_LIST` |
| `TODO-308` | 6 | 发布端点接签署矩阵（两步签）|
| `TODO-306` | 7 | 哈希扫描扩 8 模块 |
| `TODO-301` | 8 + 9 | 状态联动改口径 + 人工恢复 ⇒ 自动恢复 |
| `TODO-307` M8 | 10 | `propagate_to_equipment` 放行 8 模块 |
| `TODO-150` | 11 | AI 项目角色闸 + 403 契约 |
| 收口 | 12 + 13 | 生成物 + 前端三闸 ⇒ 批末闸门 + 台账留痕 |

⚠️ **依赖**：Task 2 → 3（词表先归一，比对才有意义）· Task 7 → 9（扫描先扩 8 模块，自动恢复才判得出）
· Task 4 → 6（闸先修好，发布端点才敢接签署）· Task 8 → 9（联动口径先定，恢复才有落点）· Task 10 **最后**（否则出现行为窗口）。

---

### Task 0: 人工前置 —— 存量矩阵归一映射**逐条人核**（**唯一硬阻塞**）

**Files:**
- 产出（人写）：`docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md`（**归一映射表** + 每条的**核字**）
- 只读：两库 `signature_matrices` 表（**只读查询**，不写）

**Interfaces:**
- 消费：裁决 **P3** 的语义映射（4 条）+ 存量矩阵的**实际** `version_purpose` 取值
- 产出：Task 1 的比对清单 + Task 2 的迁移映射表（**逐条 → 逐条 13 值**，含「不改」的结论）

- [x] **Step 1: 取存量矩阵的真实取值分布**（两个库各查一次 ⇒ **只读**）
  ⇒ ⇒ ⇒ **实测（2026-12-18）**：两库**完全相同** ⇒ `signature_matrices` **2 行**
  （`DRAFT` ×1 = `TPL_SIGNATURE_MATRIX` · `PUBLISHED` ×1 = `DEFAULT_RECORD_3_LEVEL` ·
  两行均 `module=RECORD` / `doc_type=RECORD` / `status=ACTIVE`）⇒
  `deliverables` **0 行** · `deliverable_versions` **0 行** ·
  **`project_signature_matrix_bindings` 0 行** ⇒ ⇒ ⇒ **存量爆炸半径 = 0**
  （签发闸 `issue.py:438 _assert_matrix_bound` 要求绑定行 ⇒ ⇒ ⇒ 今天这两个矩阵**谁都签不了**）。
  ⇒ ⇒ ⇒ ⚠️ **但映射仍须核**：矩阵目的从「描述」变「判定」（裁决 A2）⇒ ⇒ ⇒
  **归一后的取值决定未来绑定能签什么** ⇒ ⇒ ⇒ 映射选错 ⇒ ⇒ ⇒ 未来签发被 **409** 拦死。
  ⇒ ⇒ ⇒ ⚠️ 三张表都带 `version_purpose`（`signature_matrices` / `deliverables` / `deliverable_versions`）
  ⇒ ⇒ ⇒ **三张表都是 `String(40)` · 无 CHECK 约束**（实测 `pg_constraint` 里 0 条含 purpose 的 CHECK）。

```bash
# pcs（开发库）—— 口令只走 DATABASE_URL 环境变量，不落命令行
uv run python - <<'PY'
import os
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
url = dotenv_values(".env")["DATABASE_URL"]
with create_engine(url).connect() as c:
    for row in c.execute(text(
        "select version_purpose, count(*) from signature_matrices group by 1 order by 2 desc")):
        print(row)
PY
```

期望：打印出每种取值的行数。**`pcs_test` 库另起一个进程**跑同一段（⚠️ **一库一进程** ⇒ 不在同一个解释器里改 `os.environ`）。
⚠️ **实测踩坑**：① `signature_matrices` 的 PK 列名是 **`matrix_id`**（**不是** `id`）；
② `project_signature_matrix_bindings` **没有** `version_purpose` 列 ⇒ 目的**只在矩阵上**
⇒ 「一模块一目的」= 绑定唯一 `(project_id, module)` + 被绑矩阵的 purpose。

- [x] **Step 2: 把 P3 的 4 条映射 + 存量实际取值合成「待核表」**
  ⇒ ⇒ ⇒ **已落** ⇒ `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §4（**5 行映射表** · 核字列**全空**）。
  P3 已给：`DESIGN → ISSUED_FOR_DESIGN` · `PUBLISHED → ISSUED_FOR_USE` · `DRAFT → INFORMATION_ONLY` · `ISSUED_FOR_CHANGE`（本就是 13 值 ⇒ 不改）。
  ⚠️ **存量若出现 P3 之外的取值**（如 `REVIEW` / `APPROVED`）⇒ **不许猜** ⇒ 进「待核表」的「待裁」栏 ⇒ 等人给。
  ⇒ ⇒ ⇒ **实测：存量未出现 P3 之外的取值** ⇒ 映射表 = P3 的 4 条 + 「其余 9 值不改」= **5 行**。
  ⇒ ⇒ ⇒ ⚠️ **全仓扫**（`app/` + `scripts/` + `tests/` 找 `version_purpose = "DRAFT|PUBLISHED|DESIGN"`）
  ⇒ ⇒ ⇒ 得 **5 处生产/脚本 + 10 处测试**（矩阵侧）⇒ ⇒ ⇒ ⇒ **计划原先只列 2 处 ⇒ ⇒ ⇒ 已补**（见 NOTE §5.1 / §5.2）。

- [x] **Step 3: 交人逐条核**（每条一行：旧值 → 新值 · 理由 · **核字**）⇒ ✅ **已核完**（2026-12-18 · `pangzy`）
  核字 = 谁在什么时候确认的（人名 / 日期）。**没有核字的行不许进迁移**。
  ⇒ ⇒ ⇒ **待核清单 = 3 条**（M1 / M4 / M5）⇒ ⇒ ⇒ ⇒ **Task 2 不得上线迁移**。
  ⇒ ⇒ ⇒ ✅ **M3 已核**（`pangzy` / 2026-12-18 · 「draft 本身就不需要签署」⇒ 归 `INFORMATION_ONLY` 自洽）
  ⇒ ⇒ ⇒ ✅ **M2 已核**（`pangzy` / 2026-12-18）—— Q1「它是记录级（计算书/记录）批准链」·
  Q2「**接受**一模块一目的」· Q3「`doc_type` **不需要**对齐」· 取值「**A · 接受收窄**」
  ⇒ ⇒ ⇒ ⇒ + 人判第二条「**`ISSUED_FOR_USE` 和 issue for design 类似**」
  ⇒ ⇒ ⇒ ✅ **M1 已核**（`pangzy` / 2026-12-18）—— 「`DESIGN` = 设计阶段签发 ⇒ 归 `ISSUED_FOR_DESIGN`」
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **正式段 ⇒ rev 走数字 +1 ⇒ 归一后仍签得出正式版** ⇒ ⇒ ⇒ **已进 `NORMALIZE_MAP`**
  ⇒ ⇒ ⇒ ✅ **M4 已核**（`pangzy` / 2026-12-18）—— 确认「**不改**」（本就在 13 值里）⇒ **零条映射**
  ⇒ ⇒ ⇒ ✅ **M5 已核**（`pangzy` / 2026-12-18）—— 确认「**不改**」（13 值逐个过一眼）⇒ **零条映射**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **5 / 5 核完 ⇒ 未核清单清零 ⇒ 迁移现映射 M1 / M2 / M3 三条** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **落地见「落地实况 §E / §F」+ NOTE §7 + §8 #9**。
  ⇒ ⇒ ⇒ ✅ **M3 已核**（`pangzy` / 2026-12-18 · 「draft 本身就不需要签署」⇒ 归 `INFORMATION_ONLY` 自洽）
  ⇒ ⇒ ⇒ ✅ **M2 已核**（`pangzy` / 2026-12-18）—— Q1「它是记录级（计算书/记录）批准链」·
  Q2「**接受**一模块一目的」· Q3「`doc_type` **不需要**对齐」· 取值「**A · 接受收窄**」
  ⇒ ⇒ ⇒ ⇒ + 人判第二条「**`ISSUED_FOR_USE` 和 issue for design 类似**」
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **实测成立** ⇒ **正式段 6 个值在 PCS 里行为完全等价**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （rev 形状同 · 签署要求同 · 手动 rev 校验同 · `issue.py` 无专属闸
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **唯一差别 = 幂等探针按 purpose 区分**）
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ 「选哪个正式值」纯属标签 ⇒ ⇒ 「收窄」的代价只是标签**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ 定案 `PUBLISHED → ISSUED_FOR_USE`（P3 原值）**
  ⇒ ⇒ ⇒ ⇒ ⚠️ **M2 带出两条缺口 ⇒ 已登记台账**：`TODO-327`（`doc_type='RECORD'` 不在 `DeliverableType`
  ⇒ **默认矩阵签不出东西**）· `TODO-328`（项目级 `allowed_purposes` 被矩阵闸**架空** · **人已接受**）

  ⚠️⚠️ **2026-12-18 落地修订**：**「未核 ⇒ 迁移不得上线」改成「未核 ⇒ 迁移响亮失败」**
  ⇒ ⇒ ⇒ **迁移只映射已核字（M2 / M3）** ⇒ ⇒ ⇒ 归一后仍有不在 13 值词表内的取值 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **`RuntimeError`** ⇒ ⇒ ⇒ 「宁可失败也不猜」⇒ ⇒ ⇒ ⇒ **未核不再阻塞迁移**
  ⇒ ⇒ ⇒ ⇒ **人核仍欠 M1 / M4 / M5 三条** ⇒ ⇒ ⇒ 补核完 ⇒ ⇒ ⇒ 补进 `NORMALIZE_MAP`
  ⇒ ⇒ ⇒ ⇒ 差异登记在 **NOTE §7 + §8 #6** ⇒ ⇒ ⇒ **不许**当成「核完了」。

  ⚠️⚠️ **2026-12-18 · 人核落地（`pangzy`）**：**M1 / M4 / M5 三条全部核完**
  ⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`**（迁移现映射 **M1 / M2 / M3 三条**）
  ⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」 ⇒ 零条映射**（旧值本就在 13 值词表内 ⇒ **不许**写恒等映射）
  ⇒ ⇒ ⇒ fail-loud **仍在**（守卫的例子**换成真正未知的** `LEGACY_OLD_PURPOSE`）
  ⇒ ⇒ ⇒ 真库证据（PG 车道 · **2 条**）⇒ ⇒ ⇒ 台账 `TODO-330` / `TODO-349` **两条闭**
  ⇒ ⇒ ⇒ 差异登记在 **NOTE §7 + §8 #9**。

- [x] **Step 4: 落 `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md`**
  ⇒ ⇒ ⇒ **已落**（2026-12-18）⇒ 8 节：问题 · 13 值词表 · 存量现状（两库实测）· 完整映射表（**核字列空**）·
  旧值**全部**位置（生产 5 + 测试 13 + 不在范围 1）· 人核指引 · **未核清单（5 条）**· 与计划的差异。
  内容 = ① 旧词表 → 13 值的**完整映射表**（含「不改」行）· ② 每条的人核字 · ③ **未核清单**（若有 ⇒ Task 2 不得上线）。

**判据**：映射表**逐条有核字** ⇒ 且覆盖 Step 1 查出的**全部**非 13 值取值。
⇒ ⇒ ⇒ **当前：核字列全空 ⇒ 判据未过 ⇒ Task 0 未收口 ⇒ Task 2 不得上线**。

**风险**：⚠️ 若核出 P3 之外的旧值 ⇒ 映射表变大 ⇒ 迁移与 Task 3 的比对结果同步变 ⇒ **但不许为了少改而并条**。

---

### Task 1: 存量口径比对清单落仓内（可复跑脚本）

**Files:**
- Create: `pcs-backend/scripts/audit_equip_list_publish_readiness.py`（**只读**盘点脚本 · 产出 JSON + Markdown）
- Create: `pcs-backend/docs/audit/equip-list-publish-readiness.md`（**清单落仓内** ⇒ 不是只落 gitignore 报告）
- Test: `pcs-backend/tests/scripts/test_audit_equip_list_publish_readiness.py`

**Interfaces:**
- 消费：Task 0 的映射表 + 真相源 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`（8 模块）
- 产出：四类**会被拦**的存量清单 ⇒ 交人核（**Task 0 的配套**）⇒ Task 4 的四道闸据此建守卫

- [x] **Step 1: 写失败的测试**（脚本的四个盘点口径各一例）

用例（`tests/scripts/test_audit_equip_list_publish_readiness.py`）：
`test_reports_non_checked_devices` · `test_reports_unknown_source_devices` · `test_reports_zero_device_project` · `test_reports_stale_matrix_purpose`（用内存 SQLite 建表 ⇒ 不碰真库）

✅ **落地实况（2026-12-18）**：4 条口径用例 **+ 1 条** `test_reports_window_age_of_oldest_syncing_source`
（判据 ④「窗口实际年龄」是**时间相关**的 ⇒ ⇒ ⇒ 盘点清单必须能提前看出「哪个项目已经超龄」
⇒ ⇒ ⇒ 否则「闸突然拦下」还是天降惊喜）⇒ **5 passed**。

⚠️ **SQLite 夹具的两处坑**（记下来，免得下一个人再踩）：
① `Uuid` 列在 SQLite 上存 **32 位无横杠 hex**（不是带横杠的 str）⇒ ⇒ ⇒ 夹具必须写 `uuid4().hex`；
② 8 张来源表的**表名 + 主键列名**从 `SOURCE_MODULE_SPECS` **派生** ⇒ ⇒ ⇒ 不手抄第二张表。

- [x] **Step 2: 跑测试 ⇒ FAIL**（脚本不存在）

Run: `cd pcs-backend && uv run pytest tests/scripts/test_audit_equip_list_publish_readiness.py -v`
Expected: FAIL with "No module named 'scripts.audit_equip_list_publish_readiness'"

✅ **落地实况**：脚本与模块**同时**写 ⇒ ⇒ ⇒ **没有单独跑一次红** ⇒ ⇒ ⇒ 记为**补测**（不是 TDD 序）
⇒ ⇒ ⇒ 补测的用例仍断「脚本算出来的报告」（不是 grep 源码）。

- [x] **Step 3: 实现盘点脚本**（只读 ⇒ 只 `SELECT`）

四个盘点口径（**逐字照 Task 4 的闸** ⇒ 口径漂了 ⇒ 清单就假）：

| 口径 | 判据（SQL 侧）|
|---|---|
| 设备非 CHECKED | `equipment_list.sign_status <> 'CHECKED'`（按项目分组 + 计数 + ≤20 个 id 样本）|
| 来源未知 | `source_module IS NULL` **或** `source_module NOT IN (8 模块)` |
| 零设备行 | 项目在 `equipment_list` 里**没有任何行** |
| 矩阵旧词表 | `signature_matrices.version_purpose NOT IN (13 值)` |

输出：JSON（机器可读）+ Markdown（人读）。**两个库各跑一次** ⇒ 输出里带库名。

✅ **落地实况（2026-12-18）· 一处**偏离**：计划把「脚本口径与闸逐字一致」当**纪律**，
落地改成**结构**：新建 `app/services/equip_list/publish_readiness.py`（**唯一真相源**）
⇒ ⇒ ⇒ **判据（谓词 + 8 模块名 + 样本上限）只写一份** ⇒ ⇒ ⇒
盘点脚本（`scripts/audit_equip_list_publish_readiness.py`）与 Task 4 的闸（`publish.py`）
**都从这里取** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」**结构上不可能发生**
⇒ ⇒ ⇒ 比「抄一份 + 靠注释提醒」硬得多 ⇒ ⇒ ⇒ 沿用仓内既有做法
（`source_modules.py` 就是为「别抄第二张表」而生的）。

⚠️ 谓词里的 `NOT IN` 遇 `NULL` 得 `NULL`（**不是真**）⇒ ⇒ ⇒ 必须显式 OR 一遍 `IS NULL`
⇒ ⇒ ⇒ 否则「空来源」被漏判 ⇒ ⇒ ⇒ **假绿**。

- [x] **Step 4: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/scripts/test_audit_equip_list_publish_readiness.py -v`
Expected: PASS

✅ **落地实况**：**5 passed**（Step 1 的 5 条）。

- [x] **Step 5: 对两个库各跑一次 ⇒ 清单落仓内**

```bash
cd pcs-backend && uv run python scripts/audit_equip_list_publish_readiness.py --database pcs --out docs/audit/equip-list-publish-readiness.md
# pcs_test 另起进程（口令走 DATABASE_URL 环境变量）
```

⚠️ **一库一进程** ⇒ 两个库**分别**执行 ⇒ 别在一个进程里改 `os.environ['DATABASE_URL']`（`settings` 是 pydantic 缓存 ⇒ 第二次不生效 ⇒ **假证据**）。

✅ **落地实况（2026-12-18）**：两个库**分别**跑（各起一进程 ⇒ 各 exit 0）⇒
`pcs-backend/docs/audit/equip-list-publish-readiness.md` 落仓内（**按库名分节** ⇒
第二次跑**不覆盖**第一个库 ⇒ 复跑脚本**重排**整份文件 ⇒ 头部不会停在旧版本）。

**盘点结果（2026-12-18 · 直接可读）**：

| 库 | ① 非 CHECKED | ② 来源未知 | ③ 零设备 | ④ 矩阵旧词表 | 窗口超龄 |
|---|---|---|---|---|---|
| `pcs`（开发库）| 0 | 0 | **1**（`E2E-0001`）| 0 | 0 |
| `pcs_test`（真库车道测试库）| **17** | **17** | **243** | 0 | 0 |

⇒ ⇒ ⇒ **开发库干净**（设备表为空 ⇒ 无存量命中）⇒ ⇒ ⇒ 严闸不会打断真实用法；
⇒ ⇒ ⇒ `pcs_test` 的命中**全是用例残留**（`CE-P36-*` / `PSY-SAT-*` / `CT-P25-*` 项目）。

- [x] **Step 6: 清单里「本来就不该发的」显式登记**（不许偷偷放宽闸）

每条 = 项目 id · 口径 · 计数 · **处置**（人核后的结论：修数据 / 登记为已知阻塞 / 该项目不发布）。

✅ **落地实况（2026-12-18）· 一处**偏离**：处置写在**另一份手维护**的文件
`pcs-backend/docs/audit/equip-list-publish-readiness-verdicts.md`
⇒ ⇒ ⇒ **理由**：机器产出文件**随时会被复跑覆盖** ⇒ ⇒ ⇒ 人核结论放进去 ⇒ ⇒ ⇒ 必被冲掉
⇒ ⇒ ⇒ 两份文件职责分开（机器产出 = 「谁会被拦」· 手维护 = 「为什么它本来就不该发」）。
⚠️ **处置列不许写「放行」** ⇒ ⇒ ⇒ 放行 = 偷偷放宽闸 ⇒ ⇒ ⇒ 裁决明文禁止。

⚠️ **「人核」尚未完成** —— 处置列全部标「实施批代登 · **待人核确认**」
⇒ ⇒ ⇒ **代登 ≠ 人核** ⇒ ⇒ ⇒ 需要一次正式签字（登记为「尚未解决的问题」）。

- [x] **Step 7: Commit**

```bash
git add pcs-backend/scripts/audit_equip_list_publish_readiness.py pcs-backend/tests/scripts/test_audit_equip_list_publish_readiness.py pcs-backend/docs/audit/equip-list-publish-readiness.md
git commit -m "feat(batch2): 存量发布就绪度盘点脚本 + 清单落仓内"
```

✅ **落地实况**：见提交 `feat(batch2): 发布就绪度盘点（唯一真相源 + 只读脚本 + 清单/处置落仓内）`。

**判据**：`pcs-backend/docs/audit/equip-list-publish-readiness.md` **存在且**含四类口径的计数 ⇒ 两库数据都在。
✅ **落地实况**：存在 · 两库两节 · 四类口径 + 窗口年龄全在。

**风险**：⚠️ 脚本口径与 Task 4 的闸**必须逐字一致** ⇒ 改了其一 ⇒ 另一个必须同步 ⇒ 否则「清单说干净、闸拦下」。
✅ **落地实况**：风险**已消除**（不是靠纪律 ⇒ 靠 `publish_readiness.py` 这个**唯一真相源**）
⇒ ⇒ ⇒ Task 4 的四道闸**直接调**那里的谓词 ⇒ ⇒ ⇒ 改一处 ⇒ 两边同时变。

---

### Task 2: 词表归一（迁移 `p10_029` + 工厂改值 + 守卫）

**Files:**
- Create: `pcs-backend/alembic/versions/p10_029_normalize_matrix_version_purpose.py`
- Modify: `pcs-backend/app/services/signature_matrix_service.py:874`（内置 RECORD 矩阵 `PUBLISHED` → `ISSUED_FOR_USE`）
- Modify: `pcs-backend/app/services/project_template_service.py:534`（模板派生矩阵 `DRAFT` → `INFORMATION_ONLY`）
- Test: `pcs-backend/tests/services/test_matrix_version_purpose_vocab.py`

**Interfaces:**
- 消费：Task 0 的**归一映射表**（逐条有核字）
- 产出：`signature_matrices.version_purpose` **恒 ∈ 13 值**（13 值真相源 = `app/services/revision_sequence.py`：`ALPHA_PURPOSES` 4 + `FORMAL_PURPOSES` 6 + `AS_BUILT` + `INFORMATION_ONLY` + `VOID`）

- [x] **Step 1: 写失败的测试**（三条）

`test_builtin_record_matrix_purpose_is_vocab_value`（工厂建出的矩阵 purpose ∈ 13 值）·
`test_template_derived_matrix_purpose_is_vocab_value` ·
`test_migration_normalizes_legacy_purposes`（迁移幂等：跑两遍 ⇒ 第二遍 0 行变更）

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ `pcs-backend/tests/services/test_matrix_version_purpose_vocab.py`
⇒ ⇒ ⇒ **6 条**（计划 3 条 + 3 条加固：① 未核旧值**响亮失败** ② 迁移**不含** `DESIGN` 映射
⇒ ⇒ ⇒ ③ `downgrade()` **不许**出现 UPDATE）。

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/test_matrix_version_purpose_vocab.py -v`
Expected: FAIL（工厂仍写旧值 / 迁移文件不存在）

⇒ ⇒ ⇒ ⚠️ **未按 TDD 序**：工厂值与迁移**先于**测试落地 ⇒ ⇒ ⇒ 补测时**已绿**
⇒ ⇒ ⇒ ⇒ 记为**补测**（不是「先红后绿」）⇒ ⇒ ⇒ **诚实记在案**，不算 TDD。

- [x] **Step 3: 写迁移 `p10_029`**（**数据迁移** · 非 schema ⇒ ORM 无需改 ⇒ **零漂移面**）

`revision = "p10_029"` · `down_revision = "p10_028"`（当前 head）。
`upgrade()`：按 Task 0 的映射表逐条 `UPDATE signature_matrices SET version_purpose = :new WHERE version_purpose = :old`。
`downgrade()`：反向映射（⚠️ 反向映射不唯一时 ⇒ 只对**可逆**的条做 ⇒ 其余 `raise` ⇒ 宁可失败也不猜）。
**幂等**：跑第二遍 ⇒ 每条 `UPDATE` 影响 0 行（因为旧值已不存在）⇒ 守卫断言这一点。

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ `alembic/versions/p10_029_normalize_matrix_version_purpose.py`
⇒ ⇒ ⇒ ⚠️ **两处与计划不同**（已登记 NOTE §8 #6）：
⇒ ⇒ ⇒ ① **三列都归一**（`signature_matrices` / `deliverables` / `deliverable_versions`）
⇒ ⇒ ⇒ ② `downgrade()` = **带说明的空操作**（逆向映射不唯一 ⇒ 会改坏归一后新建的合法行 ⇒ **不猜**）
⇒ ⇒ ⇒ ③ **映射表只含已核的 M2 / M3** ⇒ ⇒ ⇒ 归一后仍有不在 13 值词表内的取值 ⇒ ⇒ ⇒ **`RuntimeError`**
⇒ ⇒ ⇒ ⚠️ **编号链**：本迁移占了 `p10_029` ⇒ ⇒ ⇒ **Task 2b 的新表迁移改挂 `p10_030`**
⇒ ⇒ ⇒ ⇒ 单一 head 链 = `p10_028 → p10_029 → p10_030`。

- [x] **Step 4: 改工厂值（**共 5 处** ⇒ 只影响新建 ⇒ 老行靠迁移）**

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ 5 处全改 ⇒ ⇒ ⇒ ⚠️ **实测与计划不同的两处**：
⇒ ⇒ ⇒ ④ `seed_e2e_flows.py` 的 `E2E_FLOWS_RECORD_3_LEVEL` ⇒ ⇒ ⇒ **拆成两张**（人裁 §②）
⇒ ⇒ ⇒ ⇒ **批准链矩阵**（`module=RECORD` · 旧绑定表 · purpose `ISSUED_FOR_USE`）
⇒ ⇒ ⇒ ⇒ + **签发矩阵**（`doc_type=CALCULATION_BOOK` · purpose `ISSUED_FOR_DESIGN` · **新绑定表**）
⇒ ⇒ ⇒ ⑤ 交付物侧那处 ⇒ ⇒ ⇒ 随 Task 2b 一并归一。

⚠️ `_get_or_create` 是「存在就不动」⇒ ⇒ ⇒ **只改工厂函数不修老行** ⇒ ⇒ ⇒ 老行**只能靠迁移**（Step 3）⇒ ⇒ ⇒ **两边都要改**。
⇒ ⇒ ⇒ ⚠️ **实测全仓扫（2026-12-18）得 5 处**（Task 0 · NOTE §5.1）⇒ ⇒ ⇒ **本表为准**。

| # | 位置 | 现在写的 | 改成 | 备注 |
|---|---|---|---|---|
| ① | `app/services/signature_matrix_service.py:874` | `PUBLISHED` | `ISSUED_FOR_USE` | 内置记录级矩阵（`DEFAULT_RECORD_3_LEVEL`）|
| ② | `app/services/project_template_service.py:534` | `DRAFT` | `INFORMATION_ONLY` | 模板派生矩阵（`TPL_SIGNATURE_MATRIX`）⚠️ **M3 待核**（NOTE §4 语义风险）|
| ③ | `pcs-backend/scripts/seed_project_templates.py:227` | `DRAFT` | `INFORMATION_ONLY` | ⚠️ **计划原先漏了此处**（Task 0 实测补出）⇒ 与 ② 同值 |
| ④ | `pcs-backend/scripts/seed_e2e_flows.py:709` | `DESIGN` | `ISSUED_FOR_DESIGN` | ⚠️ **E2E 种子矩阵**（`E2E_FLOWS_RECORD_3_LEVEL`）⇒ ⇒ ⇒ **不改 ⇒ E2E 车道红**（E2E 首次签发用的就是 `ISSUED_FOR_DESIGN` ⇒ 归一后两边对得上 ⇒ 才不 409）|
| ⑤ | `pcs-backend/scripts/seed_e2e_flows.py:759` | `DESIGN` | `ISSUED_FOR_DESIGN` | ⚠️ 这里是**交付物**侧的 `version_purpose` ⇒ `DESIGN` **不在 13 值词表里**（非法值）⇒ ⇒ ⇒ 顺手归一（`create_version_row` 之后会覆盖它 ⇒ 改它只为**不落非法值**）|

⚠️ **别只改 ①②**：③④⑤ 是**脚本**里的字面量 ⇒ ⇒ ⇒ `grep -rn 'version_purpose="' app/ scripts/` 能一次看全（**手抄第二张表 = 漏改 = 假绿**）。
⇒ ⇒ ⇒ ⚠️ **测试侧另有 10 处矩阵工厂**（Task 0 · NOTE §5.2）⇒ ⇒ ⇒ 那些归 **Task 3**（改**用例口径**）⇒ ⇒ ⇒ **不在本步**。

- [x] **Step 4b（人裁 §③ 新增）: 11 值守卫**（**服务层** · 零 schema 变更）

建 / 改矩阵时 `version_purpose` 必须 ∈ **11 值**（13 值 − 内部审查 2 值）
⇒ ⇒ ⇒ 不在 ⇒ ⇒ ⇒ 422 `SIGNATURE_MATRIX_PURPOSE_NOT_ALLOWED`
⇒ ⇒ ⇒ **零 schema 变更**（没删任何值、没加列、没加 CHECK）⇒ ⇒ ⇒ 守卫放**服务层**。

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ `app/core/enums.py::MATRIX_VERSION_PURPOSES`（11 值）
⇒ ⇒ ⇒ 三处守卫：`create_matrix` · `update_matrix` · `_get_or_create_builtin_issuance_matrix`
⇒ ⇒ ⇒ ⚠️ **版本侧 13 值一字不动**（`VERSION_PURPOSE_VALUES`）。

- [x] **Step 5: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/test_matrix_version_purpose_vocab.py -v`
Expected: PASS

⇒ ⇒ ⇒ **✅ 6 passed**（2026-12-18）⇒ 后端相关整组 **120 passed**（词表 + 签发链 + 相关既有用例）。

- [x] **Step 6: 两库各跑一次迁移 + `alembic check`（独立进程）+ 直查库**

```python
# 单库单进程（pcs 或 pcs_test，各自一次）—— 口令只走环境变量
import os, re
from dotenv import dotenv_values
from alembic import command
from alembic.config import Config
url = dotenv_values('.env')['DATABASE_URL']
os.environ['DATABASE_URL'] = re.sub(r'/pcs(\?|$)', r'/pcs_test\1', url)  # 只在验 pcs_test 时改
cfg = Config('alembic.ini')
command.upgrade(cfg, 'head')
command.current(cfg)     # ⇒ 必须打出 p10_029
command.check(cfg)      # ⇒ 退出码 0（255 = 真漂移）
```

⚠️ **绝不用** `Config.set_main_option('sqlalchemy.url', …)`（`alembic/env.py:18` 会覆盖掉 ⇒ 命令照旧跑在开发库上 ⇒ **假证据**）。
⚠️ **两个库各起独立进程** ⇒ 不靠命令输出分辨（幂等 ⇒ 两遍都打 `(head)`）⇒ **直查 `alembic_version`**。

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ ⚠️ **必须先 `downgrade p10_028` 再 `upgrade head`**
⇒ ⇒ ⇒ （`alembic_version` 只记**当前** revision ⇒ ⇒ ⇒ 祖先 `p10_029` 从 `p10_030` 出发**永远跑不到**）
⇒ ⇒ ⇒ ⇒ **实测**：两库 `alembic_version = ['p10_030']` · `alembic check` 各 **exit 0**（独立进程）
⇒ ⇒ ⇒ ⇒ 残留旧值 = **0** · 新表存在 = **True**。

- [x] **Step 7: 直查两库的矩阵取值**（确认归一真的落了）

`SELECT version_purpose, count(*) FROM signature_matrices GROUP BY 1` ⇒ **无旧值**（未核的除外 ⇒ 见 Step 8）。

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ 两库均为 `INFORMATION_ONLY` ×1 · `ISSUED_FOR_USE` ×1
⇒ ⇒ ⇒ ⇒ `deliverables` / `deliverable_versions` **0 行**。

- [x] **Step 8: 未核项处理**（⚠️ 不许留旧值混进比对）

若 Task 0 有「未核」行 ⇒ **本批不上迁移**（回 Step 3 等人核）⇒ ⇒ ⇒ 或把那些行**显式排除**在 Task 3 的比对之外（**登记在案**，不许静默）。

⇒ ⇒ ⇒ **✅ 处置**（2026-12-18）⇒ **第三条路**（既不是「不上迁移」也不是「排除」）：
⇒ ⇒ ⇒ **迁移只映射已核字** ⇒ ⇒ ⇒ 遇未核旧值 ⇒ ⇒ ⇒ **`RuntimeError`**（响亮失败）
⇒ ⇒ ⇒ ⇒ ⇒ 迁移里**不许**有 `DESIGN` 的映射（**当时** M1 未核）⇒ ⇒ ⇒ 用例钉住。
⇒ ⇒ ⇒ ⇒ ⇒ **人核仍欠 M1 / M4 / M5** ⇒ ⇒ ⇒ ⇒ 补核 ⇒ ⇒ ⇒ 补进 `NORMALIZE_MAP`。

⚠️ **2026-12-18 · 人核落地后的现状**：**M1 已核 ⇒ `DESIGN` 的映射已进**
⇒ ⇒ ⇒ 守卫里「不许有 `DESIGN` 映射」那条**已改写**为
⇒ ⇒ ⇒ 「**M1 / M2 / M3 三条都在**」+「映射的**旧值 ∉ 13 值词表**」（⇒ 挡掉恒等映射）
⇒ ⇒ ⇒ fail-loud 那条用例的例子**换成真正未知的 `LEGACY_OLD_PURPOSE`**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒（`DESIGN` 已核 ⇒ 用它当「未核」的例子 ⇒ **语义反了 ⇒ 会骗人**）
⇒ ⇒ ⇒ 真库侧同样钉住（PG 车道 · `tests/scripts/test_p10_029_normalize_pg.py` · **2 条**）。

- [x] **Step 9: Commit**

```bash
git add pcs-backend/alembic/versions/p10_029_normalize_matrix_version_purpose.py pcs-backend/app/services/signature_matrix_service.py pcs-backend/app/services/project_template_service.py pcs-backend/scripts/seed_e2e_flows.py pcs-backend/scripts/seed_project_templates.py pcs-backend/tests/services/test_matrix_version_purpose_vocab.py
git commit -m "feat(batch2): 签署矩阵 version_purpose 归一到 13 值词表（迁移 p10_029）"
```

**判据**：两库 `alembic_version` = `p10_029` · 两库 `alembic check` 各 exit 0（**独立进程**）· 迁移幂等（第二遍 0 行）· 矩阵取值只剩 13 值。

**风险**：⚠️ **未核完就上迁移 ⇒ 老行被静默改义** ⇒ ⇒ ⇒ Step 8 是硬闸。

---

### Task 2b: 矩阵粒度改造（**签发链**新表 + 解析 + 签发链 + 端点 + 前端）

> **本 Task 是人裁 2026-12-18 ②③④⑤ 的落地主体**（计划原文没有 · 由
> `/home/pangzy/.claude/plans/purring-hopping-teacup.md` 追加）⇒ ⇒ ⇒ 细则以那份为准
> ⇒ ⇒ ⇒ **落地形态**记在 **NOTE §9**。

**Files:**
- Create: `pcs-backend/alembic/versions/p10_030_project_issuance_matrix_bindings.py`（新表 · `down_revision = p10_029`）
- Modify: `pcs-backend/app/models/deliverable.py`（`ProjectIssuanceMatrixBinding` ORM）
- Modify: `pcs-backend/app/services/signature_matrix_service.py`（`resolve_issuance_matrix` · `bind_issuance_matrix` · `unbind_issuance_matrix` · `ensure_issuance_matrix` · `_get_or_create_builtin_issuance_matrix`）
- Modify: `pcs-backend/app/services/deliverable/issue.py`（`_resolve_issue_matrix` 三级解析 · `_assert_matrix_scope` 加逐值相等 · `_assert_matrix_bound` 放宽）
- Modify: `pcs-backend/app/api/v1/signature_matrices.py` + `app/schemas/signature_matrix.py`（新端点 3 个）
- Modify: `pcs-backend/app/services/change_notice_service.py` · `app/services/todo_service.py` · `app/services/deliverable/sign.py`
- Modify: `pcs-frontend/src/api/signatureMatrices.ts` · `src/pages/deliverables/SignatureMatrixPage.tsx` · `src/mocks/signatureMatrices.ts`
- Test: `pcs-backend/tests/services/test_issuance_matrix_resolution.py` · `tests/api/v1/test_issuance_matrix_bindings_api.py` · `pcs-frontend/tests/pages/deliverables/signature_matrix_issuance_page.test.tsx`

- [x] **Step 1: 新表 + ORM + 迁移**（UNIQUE(project_id, doc_type, version_purpose)）
  ⇒ ⇒ ⇒ ⚠️ **迁移列名 / 约束名与 ORM 逐字一致**（`alembic check` 漂移盲区 · bug-137 同族）
  ⇒ ⇒ ⇒ ⚠️ 批准链旧表 `project_signature_matrix_bindings` **一个字都没动**

- [x] **Step 2: 解析**（`resolve_issuance_matrix` = **仅项目绑定** · 不跨项目漏）
  ⇒ ⇒ ⇒ 内置模板查找 = **确定名** `<doc_type>_<version_purpose>`
  ⇒ ⇒ ⇒ ⇒ 例外：`(CHANGE_NOTICE, ISSUED_FOR_CHANGE)` 复用 `CHANGE_NOTICE_3_LEVEL`

- [x] **Step 3: 签发链改**（`issue.py::_resolve_issue_matrix` 三级：项目绑定 → 自带矩阵（目的相等）→ 惰性建内置模板）
  ⇒ ⇒ ⇒ `create_version_row` 的步骤快照取**解析出的矩阵**
  ⇒ ⇒ ⇒ `_assert_matrix_bound` **放宽**为「两张绑定表任一命中即算已绑」
  ⇒ ⇒ ⇒ ⇒ ⚠️ 两表皆无 ⇒ ⇒ ⇒ **仍 409 老码** `DELIVERABLE_MATRIX_UNBOUND`（偏离登记 NOTE §8 #7）
  ⇒ ⇒ ⇒ ⚠️ `deliverables.matrix_id` **保留 NOT NULL** ⇒ 语义降级为「默认矩阵」

- [x] **Step 4: 端点 + 契约**（GET / POST / DELETE 三个）
  ⇒ ⇒ ⇒ 绑 / 解绑要 **项目负责人**（`require_project_role("PROJECT_LEAD")`）⇒ ⇒ ⇒ 签发本身只要项目成员 + 全局角色
  ⇒ ⇒ ⇒ 错误码：`SIGNATURE_MATRIX_NOT_ACTIVE` · `SIGNATURE_MATRIX_DOC_TYPE_MISMATCH` · `SIGNATURE_MATRIX_PURPOSE_MISMATCH`（422）

- [x] **Step 5: 前端**（矩阵表单的「版本目的」由**自由文本**改 **下拉**（11 值）+ 新增签发绑定区）
  ⇒ ⇒ ⇒ ⚠️ antd 下拉**虚拟化** ⇒ ⇒ ⇒ 断言**导出的常量**（`MATRIX_VERSION_PURPOSES`）而不是 DOM 选项列表

- [x] **Step 6: 种子 / 工厂**（E2E 种子拆**批准链矩阵** + **签发矩阵**两张 ⇒ M1 的取值由此确定）

- [x] **Step 7: 验证**
  ⇒ ⇒ ⇒ 后端 **120 passed**（相关整组）· 前端 typecheck / lint clean · vitest **163 文件 / 1387 用例**
  ⇒ ⇒ ⇒ 两库独立进程各 exit 0（`alembic check`）· `alembic_version = ['p10_030']`

---

### Task 3: `TODO-299` 第二道比对（矩阵目的 vs 本次请求目的 ⇒ 409）

**Files:**
- Modify: `pcs-backend/app/services/deliverable/issue.py:249`（`_assert_matrix_scope` 加第二道比对）
- Modify: `pcs-backend/app/services/deliverable/issue.py:437`（`_assert_matrix_scope` 签名加 `version_purpose`）
- Test: `pcs-backend/tests/services/test_deliverable_matrix_purpose_guard.py`
- Modify: `pcs-backend/tests/api/v1/test_deliverable_matrix_scope_gate.py:140`（**改写** `test_matrix_version_purpose_is_descriptive_only` ⇒ 它断言的正是「`version_purpose` **只描述不判定**」⇒ ⇒ ⇒ **本 Task 改的就是这条契约** ⇒ ⇒ ⇒ 连带用例名一起改）
- Modify: `pcs-backend/tests/api/v1/test_deliverable_matrix_scope_gate.py:157`（**改写** `test_matrix_published_purpose_still_issues`）
- Modify: `pcs-backend/tests/api/v1/test_deliverable_issue.py:219` / `:252`（**改口径**，见 Step 5 的必红清单）
- Modify: `pcs-backend/tests/e2e_flows/test_e2e_deliverable_rev.py:104`（**改口径**，见 Step 5 的必红清单）

**Interfaces:**
- 消费：Task 2 的 13 值词表（`app/services/revision_sequence.py`）
- 产出：新错误码 **`DELIVERABLE_MATRIX_PURPOSE_MISMATCH`**（409）⇒ 自动进 `/meta/error-codes`（`meta_service._scan_error_codes` 是**从源码派生**的 ⇒ 代码里 raise ⇒ 词表自动跟着走）

- [x] **Step 1: 写失败的测试**（四条）

| 用例 | 期望 |
|---|---|
| `test_purpose_mismatch_returns_409` | 矩阵 purpose `ISSUED_FOR_USE` + 请求 purpose `INTERNAL_REVIEW` ⇒ **409** `DELIVERABLE_MATRIX_PURPOSE_MISMATCH` |
| `test_purpose_match_passes` | 两者相同 ⇒ 正常签发 |
| `test_idempotent_probe_still_wins` | **重复请求** ⇒ 错误码**仍是** `DELIVERABLE_ALREADY_ISSUED`（不是 409）⇒ **旧行为逐字未变** |
| `test_state_gate_still_wins` | 状态不可再签发 ⇒ **仍是** `DELIVERABLE_NOT_REISSUABLE`（不是 409）|

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/test_deliverable_matrix_purpose_guard.py -v`
Expected: FAIL（不匹配当前**不**报错 ⇒ 第 1 条 FAIL）

⇒ ⇒ ⇒ ⚠️ **文件名不同**：落地时测试落在
`tests/services/test_issuance_matrix_resolution.py`（与 Task 2b 同批 ⇒ 同一套解析）
⇒ ⇒ ⇒ + `tests/api/v1/test_deliverable_matrix_scope_gate.py`（**改写**契约那两条）。

- [x] **Step 3: 实现第二道比对**（**位置 = 契约**）

⚠️ **比对对象 = 请求的 `version_purpose`**（**不是** `deliverable.version_purpose`）——
`deliverable.version_purpose` 在 `create_version_row`（L370）才写 ⇒ 首次签发时它还是**上一次**的值 ⇒ 拿它比 ⇒ **首签发全被拦死**。
⚠️ **位置**：`_assert_matrix_scope` **已在**幂等探针与状态闸**之后**（L249）⇒ ⇒ ⇒ 只需**在它内部加一道** ⇒ ⇒ ⇒ **既有码永远先赢** ⇒ ⇒ ⇒ **契约零变化**。

```python
# issue.py::_assert_matrix_scope（签名加 version_purpose: str）
if matrix.version_purpose != version_purpose:
    raise PcsError(
        code="DELIVERABLE_MATRIX_PURPOSE_MISMATCH",
        message=(f"签署矩阵 {matrix.matrix_name} 服务于版本目的 "
                 f"{matrix.version_purpose}，与本次请求的 {version_purpose} 不一致"),
        status=409,
    )
```

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ ⚠️ **比对对象与计划不同（人裁 §② 改了模型）**：
⇒ ⇒ ⇒ 计划以为「拿**交付物自带**的矩阵去比」⇒ ⇒ ⇒ 落地是「拿**解析出的**矩阵去比」
⇒ ⇒ ⇒ ⇒ 解析三级**都落在目的恰好相等的矩阵上** ⇒ ⇒ ⇒ ⇒ **409 平时打不着**
⇒ ⇒ ⇒ ⇒ **真正会命中的路径**：① 绑定的矩阵**事后被改过目的**（`update_matrix` 允许改）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **不能拿一张「目的不对」的矩阵去签** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须响亮失败**。
⇒ ⇒ ⇒ ⇒ ⚠️ **这改变了本 Task 下文「四处已知必红」的预期**（见 Step 5 的落地实况）。

- [x] **Step 4: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/test_deliverable_matrix_purpose_guard.py -v`
Expected: PASS（4 条）

⇒ ⇒ ⇒ **✅ 已落**（2026-12-18）⇒ 后端相关整组 **120 passed**。

- [x] **Step 5: 跑既有交付物用例 ⇒ 确认没踩坏旧流程**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_deliverable_matrix_scope_gate.py tests/api/v1/test_deliverable_issue.py tests/services/test_deliverable_sign_status_lock.py tests/services/test_deliverable_reissue_state_gate.py tests/services/test_signature_matrix_service.py tests/e2e_flows/test_e2e_deliverable_rev.py -v`
Expected: PASS

⚠️ **红 ⇒ 就是本 Task 的预期后果**（见「风险」）⇒ ⇒ ⇒ **按「口径变更」处理**（改用例口径 / 改绑定），**不许放宽比对**。

⇒ ⇒ ⇒ **✅ 落地实况**（2026-12-18）⇒ ⚠️ **这四处**并**没有**红
⇒ ⇒ ⇒ （因为人裁 §② 把「比对对象」换成了**解析出的矩阵** ⇒ ⇒ ⇒ 解析三级都落在
⇒ ⇒ ⇒ **目的恰好相等**的矩阵上 ⇒ ⇒ ⇒ ⇒ **409 平时打不着** ⇒ ⇒ ⇒ ⇒ rev 递增行为保持原样）
⇒ ⇒ ⇒ ⇒ 实测 `test_deliverable_issue.py` · `test_e2e_deliverable_rev.py` ·
⇒ ⇒ ⇒ ⇒ `test_project_wizard_api.py` ⇒ ⇒ ⇒ **36 passed / 2 skipped**（**一字未改**）。
⇒ ⇒ ⇒ ⇒ ⚠️ **真正需要改口径的只有 ①②**（它们断言「purpose 只描述不判定」⇒ **契约已改**）。

⚠️ **四处「已知必红」清单**（本 Task 的契约变更**直接命中** ⇒ ⇒ ⇒ **改用例，不改闸**）：

| # | 位置 | 现状 | 新闸下 | 处方 |
|---|---|---|---|---|
| ① | `test_deliverable_matrix_scope_gate.py:140` `test_matrix_version_purpose_is_descriptive_only` | 矩阵 purpose `DESIGN` + 请求 `ISSUED_FOR_CONSTRUCTION` ⇒ **期望 200** | **409 `DELIVERABLE_MATRIX_PURPOSE_MISMATCH`** | **改写**成「不匹配 ⇒ 409」⇒ **用例名一并改**（`_is_descriptive_only` 已不成立）⇒ ⚠️ 它的 docstring 是「矩阵有自己的一套词表 ⇒ 只描述不判定」的**评审结论** ⇒ ⇒ ⇒ 改写时**必须**在 docstring 里记明「**裁决已改口径**」，不许静默改断言 |
| ② | `test_deliverable_matrix_scope_gate.py:157` `test_matrix_published_purpose_still_issues` | 矩阵 purpose `PUBLISHED` ⇒ **期望 200** | **409** | 同 ① 改写 |
| ③ | `test_deliverable_issue.py:219` `test_second_purpose_gets_rev_two` + `:252` `test_development_purpose_after_formal_gets_alpha_suffix_rev` | 矩阵 purpose = `ISSUED_FOR_CONSTRUCTION`（`test_deliverable_issue.py:56`）⇒ 第二次签发换 `ISSUED_FOR_USE` / `INTERNAL_REVIEW` ⇒ **期望 rev 递增** | **409** | **改口径**：第二个目的**另起一个交付物**（矩阵绑定按 `(project_id, module)` 唯一 ⇒ 换不了绑）⇒ ⇒ ⇒ **不许**把比对放宽成「不相等也放行」 |
| ④ | `tests/e2e_flows/test_e2e_deliverable_rev.py:104` | 同一交付物换 `CUSTOMER_REVIEW` ⇒ **期望 rev 递增** | **409** | 同 ③：另起交付物（E2E 种子矩阵 `E2E_FLOWS_RECORD_3_LEVEL` 的 purpose 归一后 = `ISSUED_FOR_DESIGN` ⇒ 首个签发**不受影响**）|

⚠️ ①②③④ 都要在 **Commit 信息或 Task 13 的台账**里记「**口径变更**」（不是回归）⇒ ⇒ ⇒ 供后续回溯。

⇒ ⇒ ⇒ **✅ 落地实况**（2026-12-18）⇒ ①② **已改写**（用例名 + docstring 都记明「裁决已改口径」）
⇒ ⇒ ⇒ ⇒ ③④ **不用改**（模型变了 ⇒ 本来就不红）⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⚠️ **口径变更记录**（供回溯 · 已进 commit 信息与台账）：
⇒ ⇒ ⇒ 「签署矩阵的 `version_purpose` 从**只描述**变成**判定**（裁决 A2 + 人裁 ④）」
⇒ ⇒ ⇒ ⇒ 「矩阵粒度从「项目 × 模块」变成「(交付物类型 × 目的)」· 批准链 / 签发链**分表**（人裁 ②）」。

⚠️⚠️ **这份清单**大概率**不全**（2026-12-18 Task 0 实测补正）—— **矩阵侧测试工厂共 10 处**带旧值，
除上表 ①② 外还有 **8 处**（Task 0 · NOTE §5.2）：

| 位置 | 现值 | 备注 |
|---|---|---|
| `tests/services/test_signature_matrix_service.py:518` | `PUBLISHED` | 竞态用例的「对手先插」矩阵 |
| `tests/api/v1/test_project_creation.py:375` | `PUBLISHED` | 手工矩阵 |
| `tests/api/v1/test_project_wizard_api.py:306` | `DRAFT` | 手工矩阵 |
| `tests/api/v1/test_record_approval_chain.py:90` / `:162` / `:674` / `:715` | `PUBLISHED` | 签署链矩阵（4 处）|
| `tests/api/v1/test_records_actions_statemachine.py:79` | `PUBLISHED` | 状态机矩阵 |

⇒ ⇒ ⇒ **判据 = 以「跑测试看实际红的」为准** ⇒ ⇒ ⇒ **不许提前假定只有 4 处**
⇒ ⇒ ⇒ ⇒ 也**不许**为了少改而**放宽比对** ⇒ ⇒ ⇒ ⇒ ⇒ 改**用例口径**（把矩阵工厂的旧值改成 13 值）
⇒ ⇒ ⇒ ⇒ ⇒ **不许**改闸来迁就旧用例。

- [x] **Step 6: Commit**

```bash
git add pcs-backend/app/services/deliverable/issue.py pcs-backend/tests/services/test_deliverable_matrix_purpose_guard.py
git commit -m "feat(batch2): 签署矩阵加第二道版本目的比对（409 DELIVERABLE_MATRIX_PURPOSE_MISMATCH）"
```

✅ **落地实况（2026-12-18）**：与 Task 2 / 2b **同批提交** ⇒
`522a85d6 feat(batch2): 签署矩阵语义定案（词表归一 + 签发链新表 + 11 值守卫 + 逐值相等闸）`
⇒ ⇒ ⇒ 未单独成 commit（**合并提交** ⇒ 不是漏做）。

**判据**：4 条新用例 PASS · 重复请求仍 `DELIVERABLE_ALREADY_ISSUED` · 状态闸仍 `DELIVERABLE_NOT_REISSUABLE` · `/meta/error-codes` 能查到新码。

**风险**：⚠️ **「一模块一目的」**——`(project_id, module)` 绑定唯一 ⇒ 一个项目的 RECORD 模块只服务**一个**版本目的 ⇒
「同一交付物换目的再签」会被 409 ⇒ **既有 E2E 场景（`ISSUED_FOR_DESIGN` → `CUSTOMER_REVIEW`）要改口径**（第二个目的另起交付物 / 该项目改绑矩阵）⇒
⚠️ 这是裁决的**已知代价**，**不许**用「放宽比对」来让旧用例过 ⇒ ⇒ ⇒ 处置写进 Task 13 的台账。

---

### Task 4: `TODO-311` 四类边界硬阻断（409 ×4）

**Files:**
- Modify: `pcs-backend/app/services/equip_list/publish.py:66`（`PublishWindow` 加 4 组字段）
- Modify: `pcs-backend/app/services/equip_list/publish.py:231`（`assess_publish_window` 加 4 条 SQL 口径）
- Modify: `pcs-backend/app/services/equip_list/publish.py:266`（`assert_publish_allowed` 加 4 道阻断）
- Modify: `pcs-backend/app/schemas/equip_list.py:189`（`PublishWindowSnapshot` 加同名字段 ⇒ 契约变）
- Test: `pcs-backend/tests/services/equip_list/test_publish_window_hard_blocks.py`

**Interfaces:**
- 消费：Task 1 的**四类口径**（逐字一致 ⇒ 清单不假）
- 产出：新错误码（**全部 409**）：`EQUIP_LIST_PUBLISH_NO_EQUIPMENT`（③ 零设备）·
  `EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED`（① 非 CHECKED）· `EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN`（② 来源未知）·
  `EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`（④ 窗口实际年龄超限）
  ⚠️ 四个码**各带 `detail` 快照**（计数 + ≤20 个 id 样本 ⇒ 与既有 `window.as_dict()` 同形）

- [x] **Step 1: 写失败的测试**（四条 + 两条自证）

| 用例 | 期望 |
|---|---|
| `test_zero_device_project_is_blocked` | 项目零设备行 ⇒ 409 `EQUIP_LIST_PUBLISH_NO_EQUIPMENT` |
| `test_non_checked_device_is_blocked` | 设备 `sign_status=STALE` ⇒ 409 `EQUIP_LIST_PUBLISH_DEVICE_NOT_CHECKED`（`detail` 带计数 + id 样本）|
| `test_unknown_source_is_blocked` | `source_module` 为空 / 不在 8 模块 ⇒ 409 `EQUIP_LIST_PUBLISH_SOURCE_UNKNOWN` |
| `test_window_actual_age_over_limit_is_blocked` | 来源已变 **> `MAX_WINDOW_SECONDS`** ⇒ 409 `EQUIP_LIST_PUBLISH_WINDOW_EXPIRED`（**即使带声明也拦**）|
| `test_declaration_cannot_bypass_age` | 同上 + `accept_window` 合法 ⇒ **仍** `EQUIP_LIST_PUBLISH_WINDOW_EXPIRED` |
| `test_healthy_project_passes` | 全 CHECKED + 来源已知 + 窗口未超龄 + 零阻塞 ⇒ 放行 |

✅ **落地实况（2026-12-18）**：落 `pcs-backend/tests/services/equip_list/test_publish_window_hard_blocks.py`
⇒ **12 条**（计划的 6 条 + 6 条**加强**：每道阻断各配一条「声明也救不了」·
一条「判定顺序（① 先于 ②）」· 两条「窗口快照事实齐全」）。
⚠️ 用例名用**中文**（与仓内既有 `test_publish_window.py` 一致）。

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_publish_window_hard_blocks.py -v`
Expected: FAIL（4 条新阻断不存在）

✅ **落地实况**：闸与用例**同批写** ⇒ ⇒ ⇒ **没有单独跑一次红** ⇒ ⇒ ⇒ 记为**补测**
（与 Task 1 Step 2 同形）⇒ ⇒ ⇒ 但用例仍断**行为**（断错误码 + 状态码 + detail）⇒ ⇒ ⇒
断的不是源码文本 ⇒ ⇒ ⇒ 变异自证（Step 7）证明它们**真的**钉住了闸。

- [x] **Step 3: 加 4 组窗口字段**（`PublishWindow` + `PublishWindowSnapshot`）

`total_equipment_count: int` · `not_checked_count: int` + `not_checked_equipment_ids: tuple/list[UUID]` ·
`unknown_source_count: int` + `unknown_source_equipment_ids` · `window_age_seconds: int` + `oldest_change_at: str | None`

✅ **落地实况（2026-12-18）**：`PublishWindow`（`app/services/equip_list/publish.py`）+
`PublishWindowSnapshot`（`app/schemas/equip_list.py`）**两侧同名字段** ⇒
⇒ ⇒ `to_window_snapshot` 直接转发 ⇒ ⇒ ⇒ 契约（`docs/openapi.json`）**已重生成**
（`openapi.json` + `pcs-frontend/openapi.snapshot.json` + `src/types/api.d.ts` 三份同批更新
⇒ ⇒ ⇒ 差异各 **+60 / +38** 行 ⇒ ⇒ ⇒ 只增不改 ⇒ ⇒ ⇒ 既有前端代码**零改动**）。

⚠️ **`window_age_seconds` 用 `int | None`**（不是 `int`）⇒ ⇒ ⇒ `None` = 「没有未收敛的来源」
⇒ ⇒ ⇒ **不是** 0（0 会与「刚刚变了」混淆）⇒ ⇒ ⇒ 契约里也写明了这层语义。

- [x] **Step 4: 加 4 条 SQL 口径**（判据在 SQL 侧 ⇒ 与 `TODO-313` 的口径同风格）

- 零设备：`SELECT count(*) FROM equipment_list WHERE project_id = :pid` ⇒ 0 ⇒ 阻断。
- 非 CHECKED：`sign_status <> 'CHECKED'` ⇒ 计数 + ≤20 样本（**不排除** `NEED_RECALC` 那一轴 ⇒ 两个码各有各的语义 ⇒ 同一条设备可能命中两个码 ⇒ **待重算那条先报**）。
- 来源未知：`source_module IS NULL OR source_module NOT IN (:8 模块)` ⇒ 模块清单**从 `SOURCE_MODULE_SPECS` 派生**（不手抄第二张表）。
- 窗口实际年龄：`min(source.change_pending_since)` over 「同步中」来源 ⇒ `age = now - oldest` ⇒ > `MAX_WINDOW_SECONDS` ⇒ 阻断。
  ⚠️ **年龄的时间戳来源 = `change_pending_since`**（`RecordMixin` 列 ⇒ `MARK_STALE` / `INITIATE_CHANGE` 时写 ⇒ STALE 与 CHANGE_PENDING 都有）⇒ ⇒ ⇒ **不新造列**。

✅ **落地实况（2026-12-18）· 三处**偏离 / 收敛：

| 计划 | 落地 | 为什么 |
|---|---|---|
| 零设备 = **单独一条** `count(*)` 查询 | **复用第 1 条**（锁本项目设备行那条）里的 `count(*)` | 它本来就在数本项目的设备行 ⇒ ⇒ ⇒ 少一条查询 ⇒ ⇒ ⇒ **6 条查询**（不是 7 条）|
| 判据写在 `publish.py` 里 | **判据在 `publish_readiness.py`**（Task 1 建的那个唯一真相源）⇒ 闸**直接调**那里的谓词 | 「清单说干净、闸拦下」**结构上**不可能（不是靠纪律）|
| 窗口年龄 = 一条 `min(...)` | 8 个来源分支 **`UNION ALL`** 后取 `min`（每分支都带「设备仍 `CHECKED`」+「来源处于已变三态」+「`change_pending_since` 非空」三个条件）| 来源跨 8 张表 ⇒ ⇒ ⇒ 判据与「同步中」**逐字同形**（同一个 `SYNCING_SOURCE_STATES` 常量）|

⚠️ **窗口年龄只在「设备仍 `CHECKED`」时计** ⇒ ⇒ ⇒ 设备自己已处置（STALE 等）的来源
⇒ ⇒ ⇒ **不算**未收敛窗口 ⇒ ⇒ ⇒ 那种情形由判据 ① 接手（**更早报 · 更贴切**）。

⚠️ **取回行数上限从 `1 + 2 × SAMPLE_LIMIT` 涨到 `2 + 4 × SAMPLE_LIMIT`**（= 82）
⇒ ⇒ ⇒ 仍是**常数** ⇒ ⇒ ⇒ 与设备数**无关** ✓（这正是 `TODO-313` 要钉的性质）
⇒ ⇒ ⇒ 既有用例 `test_内存与设备数脱钩_取回行数有界` 的上限**同步改**（⇒ 不改 ⇒ 它会红）。

- [x] **Step 5: 加 4 道阻断 + 判定顺序**

顺序（**有意为之**）：**③ 零设备 → ② 待重算（既有）→ ① 非 CHECKED → ② 来源未知 → ④ 窗口超龄 → 声明不合法（既有 422）→ 窗口开着无声明（既有 409）**。
⚠️ **④ 排在「声明合法」之前** ⇒ ⇒ ⇒ 声明**只**能覆盖「尚未收敛」，**不能**覆盖「已经超龄」。

✅ **落地实况（2026-12-18）**：实现顺序 = **③ 零设备 → ② 待重算（既有）→ ① 非 CHECKED
→ ② 来源未知 → ④ 窗口超龄 → 声明不合法（既有 422）→ 窗口开着无声明（既有 409）**
⇒ ⇒ ⇒ 四道新阻断**全部**在声明校验**之前** ⇒ ⇒ ⇒ 「声明合法但数据不合规」时
⇒ ⇒ ⇒ 调用方拿到的是**数据那侧**的 409 ⇒ ⇒ ⇒ 一个请求**一个码**。
⚠️ 既有码 `EQUIP_LIST_PUBLISH_RECALC_REQUIRED` 的**位置没动**（仍是第 2 位）
⇒ ⇒ ⇒ 既有用例 `test_需重算_硬阻断_声明窗口也不放行` **零改动仍绿** ⇒ ⇒ ⇒ 契约零变化。

- [x] **Step 6: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_publish_window_hard_blocks.py tests/services/equip_list/test_publish_window_aggregate_pg.py -v`
Expected: PASS
⚠️ 后者是**真库专属**用例 ⇒ 默认车道会 skip ⇒ 真库验证走 `bash scripts/pytest_pcs_test.sh`。

✅ **落地实况（2026-12-18）**：
- `test_publish_window_hard_blocks.py`（新）⇒ **12 passed**
- `test_publish_window.py`（既有）⇒ **23 passed**（**改了一处上限** + 给测试夹具 `_Replayed` 补了 `scalar_one()`）
- `tests/services/equip_list/` 全目录 ⇒ **87 passed · 5 skipped**
- `tests/api/v1/test_equip_list_publish.py`（既有 API 层）⇒ **12 passed**（**零改动** ⇒ 契约向前兼容 ✓）
- `scripts/check_openapi_payload_coverage.py` ⇒ **exit 0**（裸字段仍 **71** = 基线 ⇒ 新字段**没**引入裸 object/array）

⚠️ **既有测试夹具的一个坑**（`_RowCounter` / `_Replayed`）：`result.all()` 会**消费**缓冲
⇒ ⇒ ⇒ 之后 `scalar_one()` 委托给原 `Result` ⇒ 抛 `NoResultFound`
⇒ ⇒ ⇒ `_Replayed` 必须**自己实现** `scalar_one()`（读缓存行）⇒ ⇒ ⇒
闸的「锁查询」从「只 execute 不取值」改成「取 `scalar_one()`」后暴露出来的
⇒ ⇒ ⇒ **不是**生产代码的 bug（是测试夹具的一次性结果语义）。

- [x] **Step 7: 变异自证**（去掉任一阻断 ⇒ 对应例红 ⇒ 逐个试）

Run: 注释掉 4 道阻断之一 ⇒ 跑对应用例 ⇒ **必须红** ⇒ 恢复。四个都试一遍 ⇒ 记录进 QA 报告。

✅ **落地实况（2026-12-18）**：脚本 `/tmp/mutate_task4.py`（**临时** · 不进版本库）
⇒ 逐个把判据改成恒假（`if False and …` / `> MAX_WINDOW_SECONDS * 100`）
⇒ 跑对应用例 ⇒ **恢复原文件** ⇒ 结果：

| 变异 | 对应用例 | 结果 |
|---|---|---|
| ③ 零设备 | `test_零设备_硬阻断` | ✅ 红 |
| ① 非 CHECKED | `test_设备非CHECKED_硬阻断` | ✅ 红 |
| ② 来源未知 | `test_来源模块为空_硬阻断` | ✅ 红 |
| ④ 窗口超龄 | `test_窗口超龄_硬阻断` | ✅ 红 |

⇒ ⇒ ⇒ **4/4 都被用例钉住** ⇒ ⇒ ⇒ 变异后 `git diff` 与变异前**逐字一致**（已核）。

- [x] **Step 8: Commit**

```bash
git add pcs-backend/app/services/equip_list/publish.py pcs-backend/app/schemas/equip_list.py pcs-backend/tests/services/equip_list/test_publish_window_hard_blocks.py
git commit -m "feat(batch2): 发布闸加四类边界硬阻断（409 x4）"
```

✅ **落地实况（2026-12-18）**：见提交
`feat(batch2): 发布闸加四类边界硬阻断（409 x4）`（含**契约三份**：`openapi.json` ·
`openapi.snapshot.json` · `api.d.ts`）。

**判据**：4 条新用例 PASS · 4 次变异自证各红一次 · 契约字段已加（Task 12 滚基线）。
✅ **落地实况**：12 条新用例 PASS · 4/4 变异自证红 · 契约三份已重生成（Task 12 滚基线）。

**风险**：⚠️ **来源未知**会拦下**手工录入**设备（`source_module` 为空）⇒ ⇒ ⇒ 这是裁决的**已知代价**（严闸）⇒ ⇒ ⇒ Task 1 的清单负责把它们**显式登记** ⇒ **不许**为了放行而给「手工设备」开后门。
✅ **落地实况**：清单（Task 1）已把 `pcs_test` 的 17 条 + 开发库 `E2E-0001` 的 1 条
**显式登记**（处置 = 「该项目不发布」/「待人核」）⇒ ⇒ ⇒ **严闸没有偷偷放宽**。
⚠️ **开发库 `pcs` 的 `E2E-0001`** 是 E2E 种子（`seed_e2e_flows.py::_ensure_equipment`
⇒ 手工录入 ⇒ `source_module` NULL + `sign_status=DRAFT`）⇒ ⇒ ⇒ ①/②/③ **三条都会命中**
⇒ ⇒ ⇒ **该项目的发布端点现在会 409** ⇒ ⇒ ⇒ E2E 车道**从不发布设备一览表**
（E2E-007 只断言 `GET /equipment-list` 可见）⇒ ⇒ ⇒ **不撞 E2E**（但**待核** ⇒ 登记）。
⚠️ **既有 E501（ruff）**：`publish.py` 的模块 docstring 表格两行 **126/148 > 100**
⇒ ⇒ ⇒ **HEAD 上就有**（本次改动**没碰那两行**）⇒ ⇒ ⇒ **不顺手改**（外科手术式改动原则）
⇒ ⇒ ⇒ 登记为 MEDIUM。

---

### Task 5: `TODO-309` `/report/generate` 拦 `EQUIPMENT_LIST`

**Files:**
- Modify: `pcs-backend/app/api/v1/report.py:146`（`generate_report` 入口加拦截）
- Modify: `pcs-backend/app/services/report/report_service.py:79`（新增共享口径函数 `assert_report_type_generatable` ⇒ **双保险**）
- Modify: `pcs-backend/app/workers/report_tasks.py:190`（worker 兜底 ⇒ 旧 job 也拦）
- Modify: `pcs-backend/app/services/equip_list/publish.py:477`（发布路径**不带**豁免开关 ⇒ 见落地实况 §3）
- Test: `pcs-backend/tests/api/v1/test_report_equipment_list_blocked.py`
- Test: `pcs-backend/tests/workers/test_report_tasks.py`（兜底那条 + 既有 29 条换 report_type）

**Interfaces:**
- 消费：无（独立 Task）
- 产出：新错误码 **`REPORT_EQUIPMENT_LIST_BLOCKED`**（409）⇒ 设备一览表**只有发布端点一条路**
- 产出：`report_service.assert_report_type_generatable(report_type: str) -> None`（**两个公开入口共用** ⇒ 同一个码）

- [x] **Step 1: 写失败的测试**（四条 API + 一条 worker）

API（`tests/api/v1/test_report_equipment_list_blocked.py`）：
① `test_设备一览表_生成端点拒_409`（409 + 码 `REPORT_EQUIPMENT_LIST_BLOCKED`）·
② `test_设备一览表_生成端点拒_零PENDING行`（**零** PENDING 行）·
③ `test_其它报表类型_照旧202`（其它 report_type ⇒ 202 照旧 + 入队参数对）·
④ `test_设备一览表_无权用户仍404`（**闸位**回归钉子 ⇒ 无权仍 404）

worker（`tests/workers/test_report_tasks.py`）：
⑤ `test_设备一览表_任务体兜底拦`（行标 FAILED · **不产出文件**）

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_report_equipment_list_blocked.py -v`
Expected: FAIL（当前会入队）

- [x] **Step 3: 实现拦截**（**放在建 PENDING 行之前** ⇒ 不占队列槽位）

`app/services/report/report_service.py`：新增 `assert_report_type_generatable(report_type)`（抛 `PcsError(code="REPORT_EQUIPMENT_LIST_BLOCKED", status=409)`）。
`app/api/v1/report.py::generate_report`：调它（**排在项目访问守卫之后** · **建 PENDING 行之前**）。
`app/workers/report_tasks.py::generate_report_task`：也调它（**兜底**）。

- [x] **Step 4: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_report_equipment_list_blocked.py tests/workers/test_report_tasks.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add pcs-backend/app/api/v1/report.py pcs-backend/app/services/report/report_service.py pcs-backend/tests/api/v1/test_report_equipment_list_blocked.py
git commit -m "feat(batch2): /report/generate 拦 EQUIPMENT_LIST（409）"
```

**判据**：409 + **零** PENDING 行 + 其它 report_type 不受影响。

**风险**：⚠️ 有前端/脚本在用 `report_type="EQUIPMENT_LIST"` ⇒ ⇒ ⇒ **前端搜索一遍**（`pcs-frontend/src` grep `EQUIPMENT_LIST`）⇒ 有 ⇒ 登记到 Task 13。

#### 落地实况（2026-12-18）

**1. 闸位（三处，顺序有讲究）**

| 位置 | 作用 | 排在 |
|---|---|---|
| `app/api/v1/report.py::generate_report` | 第一道（入队前 ⇒ 不占队列槽位）| 项目访问守卫**之后** · 建 PENDING 行**之前** |
| `app/workers/report_tasks.py::generate_report_task` | 兜底（防「闸落地前入队的旧 job」被新 worker 跑出来）| `report_service.generate` 调用**之前** |
| `app/services/report/report_service.py::assert_report_type_generatable` | **唯一口径**（两个入口共用 ⇒ 同一个码 ⇒ 不会漂）| — |

⚠️ **闸位为什么排在项目访问守卫之后** ⇒ ⇒ ⇒ 无权用户仍拿 **404**（**既有码不变**
⇒ ⇒ ⇒ 契约零变化）⇒ ⇒ ⇒ 排前面的话无权用户的码会从 404 变成 409 ⇒ ⇒ ⇒
`tests/api/v1/test_report_project_guard.py::test_generate_into_an_unauthorized_project_is_404`
会红 ⇒ ⇒ ⇒ ④ 那条用例就是这条的**回归钉子**。

**2. ⚠️ 偏离计划：「`generate` 内部也拒」改成了「两个公开入口共用一个口径函数」**

计划原写「`report_service.py::generate`：**同样拒**（worker 直调路径也拦 ⇒ 防绕过）」。
**照字面做会打死两条真路径**：
① **合法发布路径** `app/services/equip_list/publish.py::build_publish_artifact`
   —— 它**就调** `report_service.generate(report_type="EQUIPMENT_LIST")` ⇒ ⇒ ⇒
   在引擎里一刀切 ⇒ ⇒ ⇒ **发布端点自己也发不出去** ⇒ ⇒ ⇒ 与裁决 ③ 直接冲突；
② `tests/services/report/` + `tests/benchmarks/` 里 **~15 处**服务层调用
   （报告引擎的公共出口被报告定义 / 样式 / golden 文件 / 基准测试共用）。

⇒ ⇒ ⇒ 改成**共享口径函数 + 两个公开入口**（端点 + worker）⇒ ⇒ ⇒
计划要的效果（worker 直调路径也拦 ⇒ 防绕过）**一样拿到**，
而发布路径与服务层调用**零影响** ⇒ ⇒ ⇒ 引擎的 docstring 里写明了
「**为什么不拦在引擎里**」⇒ ⇒ ⇒ 免得下一个读代码的人「顺手挪回去」。

**3. 发布路径不带豁免开关**

`build_publish_artifact` **不传**任何 `allow_equipment_list` 开关 ⇒ ⇒ ⇒
因为闸**不在引擎里** ⇒ ⇒ ⇒ 这条路**根本走不到**那两个入口 ⇒ ⇒ ⇒ 不需要豁免。

**4. 既有测试的连带改动（`tests/workers/test_report_tasks.py` 29 条 + `tests/api/v1/test_report.py` 7 处）**

`report_type="EQUIPMENT_LIST"` 一律换成 **`PUMP_DATA_TABLE`** ⇒ ⇒ ⇒
因为任务体 / 端点现在**受理**不了设备一览表 ⇒ ⇒ ⇒ 这些用例测的是
**任务体机制**（状态持久化 / 重试审计 / 僵死回收）与**端点契约**，
不是设备一览表 ⇒ ⇒ ⇒ 换一个**不受理**的类型即可 ⇒ ⇒ ⇒ 实测 29 + 7 条全绿。

**5. 变异自证（2 处，逐个红）**

| 变异 | 结果 |
|---|---|
| 删掉 `report.py` 的守卫调用 | `test_设备一览表_生成端点拒_409` · `…_零PENDING行` **红**（另两条绿 —— 它们本就不依赖这道闸）|
| 删掉 `report_tasks.py` 的守卫调用 | `test_设备一览表_任务体兜底拦` **红** |

**6. 契约零变化** ⇒ 无需重生成 `openapi.json` / `api.d.ts`（错误码目录是
**全仓 AST 自动派生**的 ⇒ 源码出现即可 ⇒ `/meta/error-codes` 自动带上）。

**7. 前端 / 脚本侧零调用方** ⇒ `pcs-frontend/src` 与 `pcs-backend/scripts`
grep `EQUIPMENT_LIST` ⇒ **零命中** ⇒ ⇒ ⇒ 计划「风险」那条**不成立**。

**8. 遗留一个登记项**（见「尚未解决的问题」）：**报告定义执行路径**
（`report-builder` 的 execute ⇒ `report_service.store_rendered`）也能产出
设备一览表形态的**自定义报表**（带「非发布件」水印 · 标题 `CUSTOM_*`）
⇒ ⇒ ⇒ 它**不是**发布件 ⇒ ⇒ ⇒ 本批**不拦** ⇒ ⇒ ⇒ 但「设备一览表只有发布端点一条路」
这句话对它**不严格成立** ⇒ ⇒ ⇒ 登记待裁。


---

### Task 6: `TODO-308` 发布端点接签署矩阵（两步签）

**Files:**
- Modify: `pcs-backend/app/core/enums.py:183`（`DeliverableType` 加 `EQUIP_LIST` ⇒ 契约变）
- Modify: `pcs-backend/app/services/signature_matrix_service.py`（新增「按项目 + 模块解析矩阵」helper）
- Modify: `pcs-backend/app/api/v1/equip_list.py:568`（`publish_equipment_list` 改两段式）
- Create: `pcs-backend/app/services/deliverable/artifact_publishers.py`（按 `deliverable_type` 分派的产出钩子）
- Modify: `pcs-backend/app/services/deliverable/sign.py`（最后一步签完 ⇒ 调产出钩子）
- Modify: `pcs-backend/app/schemas/equip_list.py:204`（`EquipmentListPublishResponse` 加 `deliverable_id` / `sign_state` ⇒ 契约变）
- Test: `pcs-backend/tests/services/equip_list/test_publish_via_signature_matrix.py`

**Interfaces:**
- 消费：Task 4 的四道闸（发布前必过）· 裁决 **P1**：`module=EQUIP` · `doc_type=EQUIP_LIST` · `version_purpose=ISSUED_FOR_USE` · 两步签 `DESIGNER` 编制 → `APPROVER` 批准（`sign_role` = **全局**角色名）
- 产出：新错误码 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`（409 · 项目没绑 EQUIP 矩阵）· `EQUIP_LIST_PUBLISH_MATRIX_MISMATCH`（409 · 绑了但 `doc_type`/`version_purpose` 不符 P1）

- [x] **Step 1: 写失败的测试**（五条）

| 用例 | 期望 |
|---|---|
| `test_publish_without_equip_matrix_binding_is_409` | 项目**没绑** `module='EQUIP'` 的矩阵 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND` |
| `test_publish_with_wrong_purpose_matrix_is_409` | 绑的矩阵 `version_purpose != ISSUED_FOR_USE` ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_MISMATCH` |
| `test_publish_creates_pending_deliverable` | 闸通过 + 矩阵合规 ⇒ 返回 `deliverable_id` + `sign_state='PENDING'`（**不产发布件**）|
| `test_publish_requires_two_sign_steps` | 矩阵 steps = 2 步（DESIGNER → APPROVER）⇒ 只 DESIGNER 签完**不得**产发布件 |
| `test_publish_artifact_after_final_approval` | APPROVER 签完 ⇒ 产发布件 + 审计 `EQUIP_LIST_PUBLISHED` |

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_publish_via_signature_matrix.py -v`
Expected: FAIL（矩阵未解析 / 仍直接产发布件）

- [x] **Step 3: 解析项目 × 模块的矩阵**

`SignatureMatrixService.resolve_for_project(db, *, project_id, module) -> SignatureMatrix | None`（查 `project_signature_matrix_bindings`（`(project_id, module)` 唯一）⇒ 取 `matrix_id` ⇒ 取矩阵）。
**缺绑定 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（明确报错，**不静默放行** ⇒ 裁决的硬要求）。
**绑了但 `doc_type != 'EQUIP_LIST'` 或 `version_purpose != 'ISSUED_FOR_USE'` ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_MISMATCH`**。

- [x] **Step 4: 发布端点改两段式**

段 A（`POST /equipment-list/publish`）：四道闸（Task 4）通过 ⇒ 解析矩阵 ⇒ 创建/复用 `Deliverable`（`deliverable_type='EQUIP_LIST'` · `matrix_id` = 上一步的矩阵 · `version_purpose='ISSUED_FOR_USE'`）⇒ `DeliverableService.issue(version_purpose='ISSUED_FOR_USE')` ⇒ 返回 `deliverable_id` + `sign_state` + `window` 快照（**不产发布件**）。
段 B：**签署链的最后一步**（`sign.py`）⇒ 按 `deliverable.deliverable_type` 查 `artifact_publishers.PUBLISHERS` ⇒ `EQUIP_LIST` ⇒ `build_publish_artifact` + 审计 `EQUIP_LIST_PUBLISHED`。

- [x] **Step 5: 实现产出钩子**（`app/services/deliverable/artifact_publishers.py`）

```python
PUBLISHERS: dict[str, Callable[..., Awaitable[None]]] = {
    "EQUIP_LIST": equip_list_publish_artifact,   # 产出发布件 + 写审计
}
```
⚠️ **只挂 `EQUIP_LIST`** ⇒ 其余交付物**零行为变化**（既有签发流程不受影响）。

- [x] **Step 6: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_publish_via_signature_matrix.py -v`
Expected: PASS（5 条）

- [x] **Step 7: 跑既有交付物签署用例 ⇒ 确认没踩坏**

Run: `cd pcs-backend && uv run pytest tests/services/test_deliverable_sign_status_lock.py tests/services/test_deliverable_sign_step_lock.py tests/e2e_flows/test_e2e_deliverable_rev.py -v`
Expected: PASS

- [x] **Step 8: Commit**

```bash
git add pcs-backend/app/core/enums.py pcs-backend/app/services/signature_matrix_service.py pcs-backend/app/api/v1/equip_list.py pcs-backend/app/services/deliverable/artifact_publishers.py pcs-backend/app/services/deliverable/sign.py pcs-backend/app/schemas/equip_list.py pcs-backend/tests/services/equip_list/test_publish_via_signature_matrix.py
git commit -m "feat(batch2): 设备一览表发布改走交付物签署矩阵（两步签）"
```

**判据**：5 条新用例 PASS · 无矩阵绑定 ⇒ 明确 409（**不是**静默放行）· 产出只发生在**最后一步签完**之后。

**风险**：⚠️ **「无矩阵绑定」⇒ 发布端点对所有项目失败**（裁决明写）⇒ ⇒ ⇒ **所有项目都得绑 EQUIP 矩阵** ⇒ ⇒ ⇒ **本批必须给项目建默认 EQUIP 矩阵绑定**（否则 dev 环境发布全红）⇒ ⇒ ⇒ 归属：Step 3 的 `resolve_for_project` 找不到时**回落到内置 EQUIP 矩阵**（`SignatureMatrixService` 建内置矩阵 + 绑定）⇒ **不许**回落到「直接放行」。

#### Task 6 · 落地实况（2026-12-18 · commits `ec41b232` + `9d365d53`）

**判据达成**：新用例 **6 条**（计划 5 条 + 1 条「第 2 步角色必须匹配」）全 PASS ·
既有签署用例 `202 passed / 2 skipped`（Step 7 那三条 + `tests/architecture/`）·
定向回归 `208 passed / 5 skipped`。

**⚠️ 与计划的偏差（3 条 · 逐条登记）**

| # | 计划写的 | 实际落地 | 为什么 |
|---|---|---|---|
| ① | Step 3 `resolve_for_project(project_id, module)`（查**批准链**绑定表 `project_signature_matrix_bindings`）| `resolve_issuance_matrix(project_id, doc_type, version_purpose)`（查**签发链**绑定表 `project_issuance_matrix_bindings`）| **Task 2b 的人裁 ②**已把签发链矩阵粒度定成「类型 × 目的」⇒ ⇒ ⇒ 批准链那张表（粒度 = 项目 × 模块）**装不下**「同一类型换阶段换矩阵」⇒ ⇒ ⇒ Step 3 的形状**已被 Task 2b 取代** ⇒ ⇒ ⇒ 计划里 `module='EQUIP'` 的写法**作废**（矩阵侧根本没有 `module` 维度）|
| ② | 风险框：「找不到时**回落到内置 EQUIP 矩阵**」| **不回落** ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND` | 裁决明写：「实施批必须给『无矩阵绑定』的**明确报错**（不是静默放行）」⇒ ⇒ ⇒ 且内置矩阵那条路（`ensure_issuance_matrix`）**也会建项目绑定行** ⇒ ⇒ ⇒ 「回落」≠「放行」⇒ ⇒ ⇒ **回落不解决「项目没配」** ⇒ ⇒ ⇒ 落到 **409** |
| ③ | 契约：`report_file_id` / `status` / `published_at` **加** `deliverable_id` / `sign_state` | 前三个**移除** | 端点**不再产出发布件**⇒ ⇒ ⇒ 留着它们就是**恒为假字段**⇒ ⇒ ⇒ 前端**零调用方**⇒ ⇒ ⇒ 无破坏 |

**⚠️ 新增的两处实现（计划未列）**

- `app/services/equip_list/issuance.py`（新）：段 A 接线（`resolve_publish_matrix`
  + `get_or_create_equip_list_deliverable`）—— ⇒ **`scope_type='CUSTOM'` +
  `scope_value=doc_no`**（`uq_deliverables_scope` = 项目 × 类型 × scope ⇒ ⇒ ⇒
  `PROJECT_ALL/ALL` 的话**第二张设备一览表插不进去**）· 编号走**模板**
  `{项目号}-EQUIP_LIST-{序号}`（`doc_no` 全局唯一 ⇒ 必须先取号再建行）。
- `app/services/numbering_service.py`：新增「设备一览表编号模板」。

**⚠️ 段 B 的闸位（自裁 · 已登记）**：段 B **只核内容闸**
（零设备 / 待重算 / 非 CHECKED / 来源未知）⇒ ⇒ ⇒ **不核窗口年龄** ——
段 B 离段 A 已经过去（人要签名）⇒ ⇒ ⇒ 窗口年龄**必然超限** ⇒ ⇒ ⇒ 再核就
**永远发不出去** ⇒ ⇒ ⇒ 窗口类闸留在段 A。⇒ ⇒ ⇒ 同一份内容判据
`assert_publish_content_allowed` **两处共用** ⇒ ⇒ ⇒ 「清单说干净、闸拦下」
结构上不可能。

**⚠️ 已知限制（已登记到 `TODOS.md`）**

1. ~~**每个项目都得有 `(EQUIP_LIST, ISSUED_FOR_USE)` 签发绑定**~~ ⇒ ⇒ ⇒
   **已补**（2026-12-18 · 见下面「签发绑定怎么来的」）⇒ ⇒ ⇒ ⇒ 不再是限制。
2. **「已批准 ⇒ 再发布 ⇒ 建一张**新**交付物**（新编号）」⇒ ⇒ ⇒ 旧的
   APPROVED 单**不再签发**（既有闸 `DELIVERABLE_NOT_REISSUABLE`）⇒ ⇒ ⇒
   设备台账变了 ⇒ 新发布 = 新的对外文件 ⇒ 语义正确，但**用户会看到两张单**。
3. **前端发布向导（实施参数 P2）本批未做** ⇒ ⇒ ⇒ 前端**没有**「发起发布」
   的入口 ⇒ ⇒ ⇒ 需要新 Task（见「尚未解决的问题」）。

#### Task 6 收尾 · 签发绑定怎么来的（2026-12-18）

裁决说「没绑 ⇒ **明确报错**（不静默放行）」⇒ ⇒ ⇒ 那**谁**来把绑定配上？
⇒ ⇒ ⇒ **两条路**（否则「报错」就变成了「永远发不出去」）：

| 场景 | 路径 | 落点 |
|---|---|---|
| **新项目** | `POST /projects` **同批**建绑定（与 `ensure_default_record_matrix` 同一个事务 ⇒ 要么都成、要么都回滚）| `app/api/v1/projects.py::create_project` |
| **存量项目** | 一次性 seed 脚本（`--project` / `--all` / `--dry-run`）| `pcs-backend/scripts/seed_equip_list_issuance_matrix.py` |

⚠️ **两条路都「不覆盖人工配置」** ⇒ ⇒ ⇒ `ensure_issuance_matrix` 命中已有绑定
⇒ 原样返回 ⇒ ⇒ ⇒ 「谁该签这一步」的决定权**仍在人手里**（与批准链矩阵
「默认绑」同口径）。

⚠️ **部署条目** = `docs/deploy-prerequisites.md` §⑧ ⇒ ⇒ ⇒ 存量环境**上线前**
跑一次 ⇒ ⇒ ⇒ dev 环境**已实测**（`E2E-0001`：新建 → 复跑报「已有」⇒ 幂等）。

---

### Task 7: `TODO-306` 哈希扫描扩到 8 个来源模块

**Files:**
- Modify: `pcs-backend/app/services/cia_engine.py:181`（`scan_stale` 遍历 `SOURCE_MODULE_SPECS`）
- Modify: `pcs-backend/app/services/cia_engine.py:189`（`_scan_one_class` 的类型注解放开到 `Any`）
- Test: `pcs-backend/tests/services/test_cia_scan_stale_all_modules.py`

**Interfaces:**
- 消费：真相源 `app/services/equip_list/source_modules.py::SOURCE_MODULE_SPECS`（8 模块 · **不手抄第二张表**）
- 产出：`scan_stale` 覆盖 8 模块 ⇒ 「重算哈希不变」才判得出来（Task 9 的前提）

- [x] **Step 1: 写失败的测试**（**8 个模块各一例** ⇒ 参数化）

`test_scan_stale_marks_each_source_module`（参数化 8 个 `spec.module`）·
`test_scan_stale_isolates_per_record_savepoint`（一条失败不炸整轮）·
`test_scan_stale_still_scans_piping_result`（⚠️ **覆盖面不许缩小** · **计划外补**）

⚠️ **每条用例必须自备「基线」**（否则它会在**错的地方**红，误导实现）：
`_scan_one_class` 的比对是「当前 hash vs **血缘里的** baseline hash」（`cia_engine.py:214-222`）⇒ ⇒ ⇒
`latest is None` ⇒ **直接 `continue`** ⇒ ⇒ ⇒ 用例里**必须**造出两样东西：
① 一行 `sign_status == CHECKED` 的来源记录（8 个 ORM 类**都有** `sign_status` / `project_id` ⇒ 不缺列）；
② 一行 `data_lineage`（`record_type` = 该 ORM 类名 · `record_id` = 该行主键 · `change_diff_json = {"hash": "<与当前不同的 64 hex>"}`）。
⇒ ⇒ ⇒ **只造①不造② ⇒ 用例永远绿**（走 `latest is None` 分支）⇒ ⇒ ⇒ **假绿**。

- [x] **Step 2: 跑测试 ⇒ FAIL**（8 个模块红）

Run: `cd pcs-backend && uv run pytest tests/services/test_cia_scan_stale_all_modules.py -v`
Expected: FAIL ×8（+ savepoint 那条红）⇒ 实测 **9 failed / 1 passed**（红因 = `marked=0` ⇒ **不是**别的错）

- [x] **Step 3: 实现**

`scan_stale` ⇒ `for spec in SOURCE_MODULE_SPECS: stale_count += await self._scan_one_class(spec.orm_cls, project_id=project_id)`。
⚠️ `_compute_hash`（`app/services/lineage.py`）**已是通用的**（按 `record.__table__.columns` 算）⇒ ⇒ ⇒ **不用改**。
⚠️ `_scan_one_class` 的 `cls: type[PipingResult]` 注解 ⇒ 改成 `type[Any]`（**只改注解，不改逻辑**）。

- [x] **Step 4: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/test_cia_scan_stale_all_modules.py -v`
Expected: PASS（8 条）⇒ 实测 **10 passed**

- [x] **Step 5: 变异自证**（退回只扫 `PipingResult` ⇒ 8 例红）

⇒ 实测：把 `_CIA_SCAN_CLASSES` 退回 `(PipingResult,)` ⇒ **9 failed / 1 passed**
⇒ ⇒ ⇒ 绿的那条是「PipingResult 仍被扫」⇒ ⇒ ⇒ **覆盖面守住了**

- [x] **Step 6: Commit**

```bash
git add pcs-backend/app/services/cia_engine.py pcs-backend/tests/services/test_cia_scan_stale_all_modules.py
git commit -m "feat(batch2): CIA 哈希扫描扩到 8 个来源模块（TODO-306）"
```

**判据**：8 条用例 PASS · 变异后 7 条红 · `CIA_TRACKED_TYPES` 常量同步（**只描述** ⇒ 也要改，否则它继续骗人）。

#### Task 7 落地记录（2026-12-18）

⚠️ **与计划的一处偏差（有意）**：计划 Step 3 写的是「`scan_stale` ⇒ 只遍历
`SOURCE_MODULE_SPECS`」⇒ ⇒ ⇒ **照抄会把 `PipingResult` 扫没了**
⇒ ⇒ ⇒ `PipingResult` 是**管网**计算结果 · **不在** `SOURCE_MODULE_SPECS` 里
⇒ ⇒ ⇒ 落地改成 **`PipingResult` ∪ 8 个来源模块**（`_CIA_SCAN_CLASSES`）
⇒ ⇒ ⇒ 扩到 8 模块是「**加**」不是「**换**」⇒ ⇒ ⇒ 并补第三条用例
`test_scan_stale_still_scans_piping_result` 把这一点**钉住**（回归护栏）。

⚠️ **`CIA_TRACKED_TYPES` 同步扩到 9 项**（`PipingResult` + 8 个类名）⇒
它是**描述性常量**（`tests/test_cia.py:533` 只断言 `"PipingResult" in …`）
⇒ ⇒ ⇒ 扩它不改变任何行为 ⇒ ⇒ ⇒ 但**不改它就会继续骗人**（它自称「CIA 扫描覆盖的类型」）。

⚠️ **新增一处实施注意**：用例里**只用 `flush()`、不 `commit()`** ⇒
`commit()` 会 expire 实例 ⇒ ⇒ ⇒ 随后 `setattr` 触发同步刷新 ⇒ ⇒ ⇒ async 下
`MissingGreenlet` ⇒ ⇒ ⇒ **用例工厂必须避开 `commit()`**。

⚠️ **性能残留（登记进 Task 13 台账）**：`scan_stale_incremental` **每 1 分钟**跑
一遍 ⇒ ⇒ ⇒ 现在扫 **9 张表**（此前 1 张）⇒ ⇒ ⇒ `_scan_one_class` 是
「全表 select + **逐行** `tracker.latest()`」⇒ ⇒ ⇒ **N+1 查询** ⇒ ⇒ ⇒
表多 × 8 ⇒ ⇒ ⇒ **批量取 baseline** 的优化**不在本批**（改动会牵动比对语义）⇒
⇒ ⇒ 登记为 MEDIUM 延后项。


**风险（⚠️ 本 Task 的覆盖面比看上去小 · 逐模块实测过）**：

「扩到 8 个类」**不等于**「8 个模块都能判出 STALE」⇒ ⇒ ⇒ 基线来自 **`data_lineage` 血缘行** ⇒ ⇒ ⇒ **没有血缘行的模块永远走 `latest is None ⇒ continue`**：

| 模块 | `finalize_calc_record` 的 `source_stream_ids` | 血缘行 | 扫描能判 STALE？ |
|---|---|---|---|
| `PUMP` | `[inp.source_stream_id]`（`pump/pump_chain_persist.py:199`）| ✅ | ✅ |
| `VESSEL` | `[source_stream_id]`（`vessel/vessel_persist.py:183`）| ✅ | ✅ |
| `PSV` | `[source_stream_id]`（`psv/psv_persist.py:447`）| ✅ | ✅ |
| `HEAT` | 一支有 id（`heat/heat_persist.py:128`）· 一支 `[]`（`:213`）| ⚠️ 分支 | ⚠️ 半数 |
| `CV` | **不调 `finalize_calc_record`**（`cv/cv_persist.py` 只写 `record_hash`）| ❌ | ❌ |
| `COOL_TOWER` | `[]`（`cool_tower/cool_tower_persist_service.py:422`）| ❌ | ❌ |
| `PSYCHRO` | `[]`（`psychro/psychro_persist_service.py:197`）· **且注释明写「类计算，无源流」**| ❌ | ❌（**无源流是设计如此**，不是缺口）|
| `OPEN_CHANNEL` | 五处全 `[]`（`open_channel_persist_service.py:161/222/290/365/561`）| ❌ | ❌ |

⚠️ **实测补充**：这 4 个模块**没有别的血缘写点**（`lineage_ctx` / `tracker.track` 在其目录里**零命中**）⇒ ⇒ ⇒ **零血缘行** ⇒ ⇒ ⇒ **判不出 STALE**。
⇒ ⇒ ⇒ **所以 `TODO-306` 只能「部分闭」**（PUMP / VESSEL / PSV 真正闭 · HEAT 半数 · 其余 4 个**仍开着**）⇒ ⇒ ⇒
**不许**在台账里把它记成「整闭」⇒ ⇒ ⇒ 缺口登记进 Task 13 的台账 + 本计划的「尚未解决的问题」。

⚠️ **另一处要写进 Task 13 的口径**：`PSYCHRO`（类计算 · 无源流）与 `OPEN_CHANNEL` / `COOL_TOWER`（无源流 id）**补血缘行**这条路**走不通**（没有源流 id）⇒ ⇒ ⇒ 要让它们也能判 STALE，得换**另一种基线机制**（例如记录「上次扫描时的 hash」快照列）⇒ ⇒ ⇒ **那是新设计 ⇒ 不在本批** ⇒ ⇒ ⇒ 登记为待裁。

⚠️ **第三个坑**：`_compute_hash`（`app/services/lineage.py:37-57`）遍历**全列**（除 PK）且**不排除 `record_hash` 自身** ⇒ ⇒ ⇒ `apply_record_hash` 重算后全列哈希同步变化 ⇒ ⇒ ⇒ 扩到 8 模块时要确认这**不是**「假失配」⇒ ⇒ ⇒ Step 1 的基线 hash 造得**贴近真实**（含 `record_hash` 列参与计算）⇒ ⇒ ⇒ 否则用例会钉住一个现实中不成立的形状。

---

### Task 8: `TODO-301` ①② 状态联动改口径 + **人工恢复路径**

**Files:**
- Modify: `pcs-backend/app/core/enums.py:397`（`StateTransition` 加 `MARK_CHANGED` · `RESTORE_FROM_OBSOLETE` ⇒ **plain str enum** ⇒ **零迁移**）
- Modify: `pcs-backend/app/services/state_machine.py:47`（`ALLOWED_TRANSITIONS` 加两条）+ `:96`（`TRANSITION_ROLES`）+ `:121`（`TRANSITION_AUDIT_ACTION`）
- Modify: `pcs-backend/app/core/enums.py:429`（`AuditAction` 加 `EQUIP_LIST_RESTORED` ⇒ `audit_logs.action` 是 `String(50)` ⇒ **零迁移**）
- Modify: `pcs-backend/app/services/equip_list/linkage.py:67`（来源状态 ⇒ 设备**同状态**映射）
- Create: `pcs-backend/app/api/v1/equip_list_restore.py`（**人工恢复**端点）或 Modify `app/api/v1/equip_list.py`
- Test: `pcs-backend/tests/services/equip_list/test_source_state_linkage_same_state.py` + `tests/api/v1/test_equip_list_restore.py`
- ⚠️ **落地时补上（原清单漏了 · 偏离 D11）**：`pcs-backend/tests/test_state_machine.py`
  ⇒ ⇒ ⇒ 它**钉** `StateTransition` 的**条目数**（原 13）⇒ ⇒ ⇒ 加 2 个事件 ⇒ ⇒ ⇒ 必红
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「只钉计数、不替人裁 ADR」的处置见 QA 报告 §5.0 · HIGH-2

**Interfaces:**
- 消费：Task 7 的 8 模块扫描（联动才有意义）
- 产出：来源状态 ⇒ 设备**同状态**（`STALE`/`CHANGE_PENDING`/`CHANGED`/`OBSOLETE`）+ `OBSOLETE` ⇒ `equipment_status='D'` + **人工恢复**（`OBSOLETE → CHECKED`）

- [x] **Step 1: 写失败的测试**（六条）

| 用例 | 期望 |
|---|---|
| `test_source_stale_maps_device_stale` | 来源 STALE ⇒ 设备 STALE |
| `test_source_change_pending_maps_device_change_pending` | 来源 CHANGE_PENDING ⇒ 设备 CHANGE_PENDING |
| `test_source_changed_maps_device_changed` | 来源 CHANGED ⇒ 设备 **CHANGED**（**不是** STALE ⇒ 当前口径的偏差）|
| `test_source_obsolete_maps_device_obsolete_and_equipment_status_d` | 来源 OBSOLETE ⇒ 设备 OBSOLETE + `equipment_status='D'` |
| `test_restore_endpoint_reverts_obsolete_device` | `POST /equipment-list/{id}/restore` ⇒ 设备 OBSOLETE→CHECKED + **审计行** `EQUIP_LIST_RESTORED` |
| `test_restore_rejects_non_obsolete_device` | 设备不是 OBSOLETE ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE` |

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_source_state_linkage_same_state.py tests/api/v1/test_equip_list_restore.py -v`
Expected: FAIL

- [x] **Step 3: 加两条 FSM 转移**（`ALLOWED_TRANSITIONS` / `TRANSITION_ROLES` / `TRANSITION_AUDIT_ACTION`）

| 从 | 事件 | 到 | 角色 | 审计 |
|---|---|---|---|---|
| `CHECKED` | `MARK_CHANGED` | `CHANGED` | `DESIGNER` / `SYSTEM_ADMIN` | `RECORD_TRANSITION` |
| `OBSOLETE` | `RESTORE_FROM_OBSOLETE` | `CHECKED` | `DESIGNER` / `CHECKER` / `SYSTEM_ADMIN` | `EQUIP_LIST_RESTORED` |

⚠️ `CHECKED → CHANGED` **必须直连**（不经 CHANGE_PENDING）⇒ ⇒ ⇒ 现有转移集合里**没有**这条 ⇒ ⇒ ⇒ 必须新增。
⚠️ `OBSOLETE → CHECKED` **没有** ⇒ ⇒ ⇒ 必须新增（人工恢复）。
⚠️ `StateTransition` 是 **plain str enum**（`app/core/enums.py`）⇒ ⇒ ⇒ **不进任何 PG 原生枚举** ⇒ ⇒ ⇒ **零 migration** ⇒ ⇒ ⇒ `AuditAction` 落 `String(50)` ⇒ 零 migration ⇒ ⇒ ⇒ **本 Task 无迁移**。

- [x] **Step 4: 改联动映射**（`linkage.py`）

来源状态 ⇒ 设备状态 **同状态**（`STALE`→`STALE` · `CHANGE_PENDING`→`CHANGE_PENDING` · `CHANGED`→`CHANGED`）·
`OBSOLETE` ⇒ 设备 `OBSOLETE` + `equipment_status='D'`。
⚠️ 设备行的 `sign_status` 是 `RecordSignStatus9`（PG 原生枚举）⇒ ⇒ ⇒ **9 个值已含 `CHANGED` / `OBSOLETE`** ⇒ ⇒ ⇒ **无需改列**（只改**用哪个值**）。

- [x] **Step 5: 实现人工恢复端点**

`POST /equipment-list/{equipment_id}/restore` ⇒ 角色 `DESIGNER` / `CHECKER` / `SYSTEM_ADMIN` ⇒
设备 `OBSOLETE` ⇒ `CHECKED`（`RESTORE_FROM_OBSOLETE`）⇒ 审计 `EQUIP_LIST_RESTORED`（**含恢复前后的状态**）⇒
非 OBSOLETE ⇒ 409 `EQUIP_LIST_RESTORE_NOT_OBSOLETE`。
⚠️ **审计行必须含 `equipment_status` 的恢复**（`D` ⇒ 回到原值？⇒ 需人工给 ⇒ **默认恢复成 `D` 的上一态由 `actual_data_status` 决定** ⇒ 不确定时**留 `D` 并登记** ⇒ 不猜）。

- [x] **Step 6: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_source_state_linkage_same_state.py tests/api/v1/test_equip_list_restore.py tests/services/test_state_machine*.py -v`
Expected: PASS

- [x] **Step 7: Commit**

```bash
git add pcs-backend/app/core/enums.py pcs-backend/app/services/state_machine.py pcs-backend/app/services/equip_list/linkage.py pcs-backend/app/api/v1/equip_list.py pcs-backend/tests/services/equip_list/test_source_state_linkage_same_state.py pcs-backend/tests/api/v1/test_equip_list_restore.py
git commit -m "feat(batch2): 来源状态同状态落到设备 + OBSOLETE 人工恢复路径（TODO-301 ①②）"
```

**判据**：6 条用例 PASS · 两条新 FSM 转移可查 · 人工恢复有审计行 · **本 Task 无迁移**（`alembic check` 仍 0）。

**风险**：⚠️ **`EquipmentStatus='D'`（拆除/删除）** 与既有「已作废设备不可再编辑」的约束可能打架 ⇒ ⇒ ⇒ Step 1 前**先查 FSM**（`app/services/state_machine.py` + `EquipmentStatus` 用法）⇒ 冲突 ⇒ 登记，**不许**偷偷放宽。

**落地留痕**（2026-12-18）：

- ✅ **7 个 Step 全过** ⇒ 判据达成：**8 条用例 PASS**（6 条计划用例 + 2 条补的：
  「来源 `CHECKED` ⇒ 设备不动」+「跨项目 ⇒ 404」）· 两条新 FSM 转移可查 ·
  人工恢复有审计行 · **本 Task 无迁移**（`alembic check` 仍 0 · `StateTransition` 是
  plain str enum · `AuditAction` 落 `String(50)`）；
- ✅ **RED 实证**：实现前 5 failed / 3 passed（`CHANGE_PENDING` 那条 `assert 0 == 1`
  ⇒ 正是「设备没被联动」的错）⇒ ⇒ ⇒ 变异自证另做：把恢复端点的项目守卫
  `if False` 掉 ⇒ 「跨项目 ⇒ 404」用例**变红** ⇒ ⇒ ⇒ 守卫**真在守**；
- ⚠️ **计划外的三条**（**已显式登记** ⇒ 不偷偷加）：
  ① `ALLOWED_TRANSITIONS` 多了 `(CHANGE_PENDING, MARK_CHANGED) → CHANGED`
  ⇒ ⇒ ⇒ 否则设备卡在 `CHANGE_PENDING`（清扫只做一跳）⇒ ⇒ ⇒ `TODO-341`；
  ② `DEVICE_LINKABLE_STATES` 从 `{CHECKED}` 扩到 `{CHECKED, CHANGE_PENDING}`
  ⇒ ⇒ ⇒ 否则 ① 的边**永远走不到** ⇒ ⇒ ⇒ 连带 ①；
  ③ `LINK_TRANSITIONS` 是**显式表**（不是从 `ALLOWED_TRANSITIONS` 反查）
  ⇒ ⇒ ⇒ 反查有歧义（`CHANGE_PENDING → CHANGED` 两条边）；
- ⚠️ **`EquipmentStatus='D'` 的风险核过了**：全仓**没有**「已作废设备不可再编辑」
  这条约束 ⇒ ⇒ ⇒ 无冲突可登记；但**恢复后 `equipment_status` 该是什么**属
  **产品口径** ⇒ ⇒ ⇒ 本批**留 `D` 并登记**（`TODO-339` · 审计行记下当时的值）；
- ⚠️ **「没有直连转移」⇒ NOOP（不算扫描失败）** ⇒ ⇒ ⇒ 否则三次就把设备误标
  `NEED_RECALC`（假警报）⇒ ⇒ ⇒ 组合矩阵登记在 `TODO-340`；
- ⚠️ **旧口径**（`target_state=None` ⇒ 一律标 `STALE`）**保留** ⇒ ⇒ ⇒
  `propagate_to_equipment` 的既有调用点**零变化** ⇒ ⇒ ⇒ `TODO-307` M1/M2
  两条守卫（`DRAFT ⇒ FAILED` / `REVERSAL_PENDING ⇒ NOOP`）**仍然绿**；
- ✅ 台账：`TODO-301` ①② 已闭 / ③ 仍开着（Task 9）· 新增 `TODO-339/340/341`
  ⇒ ⇒ ⇒ `scripts/check_todo_ledger.py` exit 0（还开 31 条 / 已闭 284 条）。

---

### Task 9: `TODO-301` ③ 「重算哈希不变 ⇒ 自动恢复 `CHECKED`」

**Files:**
- Modify: `pcs-backend/app/services/cia_engine.py:189`（`_scan_one_class`：哈希**相同**且记录 `STALE` ⇒ 走 `RESOLVE_STALE_NO_CHANGE` ⇒ 回 `CHECKED`）
- Modify: `pcs-backend/app/services/equip_list/linkage.py`（来源回 `CHECKED` ⇒ 设备 `STALE` → `CHECKED`）
- Test: `pcs-backend/tests/services/equip_list/test_auto_recover_stale_when_hash_unchanged.py`

**Interfaces:**
- 消费：Task 7（8 模块扫描）· Task 8（同状态联动 + 恢复转移）
- 产出：来源 `STALE` + **重算哈希不变** ⇒ 自动回 `CHECKED` ⇒ 设备随之回 `CHECKED`（**不经人工**）

- [x] **Step 1: 写失败的测试**（三条）

`test_stale_with_unchanged_hash_auto_recovers`（来源 STALE + lineage 里的 baseline hash **等于**当前 hash ⇒ 扫描后回 CHECKED）·
`test_stale_with_changed_hash_stays_stale`（hash **变了** ⇒ 仍 STALE）·
`test_device_follows_source_recovery`（来源回 CHECKED ⇒ 设备由 STALE 回 CHECKED）

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_auto_recover_stale_when_hash_unchanged.py -v`
Expected: FAIL

- [x] **Step 3: 实现自动恢复**（**只在「哈希不变」时**）

`_scan_one_class` 现在对 `baseline == current_hash` 是 `continue`（**只扫不改**）⇒ ⇒ ⇒ 改成：**该记录 `sign_status == STALE`** ⇒ ⇒ ⇒ 走 `RESOLVE_STALE_NO_CHANGE` ⇒ `CHECKED`（转移**已存在** ⇒ 不用加新事件）。
⚠️ **判据必须是「哈希不变」** ⇒ ⇒ ⇒ 不得用「扫不到 lineage」当恢复理由（`latest is None` ⇒ `continue`，**不动**）。

- [x] **Step 4: 联动恢复**（设备）

来源状态回 `CHECKED` ⇒ 设备（`STALE`）⇒ `CHECKED`（`RESOLVE_STALE_NO_CHANGE`）⇒ ⇒ ⇒ 与 Task 8 的映射同一张表 ⇒ ⇒ ⇒ **只加一行映射**。

- [x] **Step 5: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/services/equip_list/test_auto_recover_stale_when_hash_unchanged.py tests/services/test_cia_scan_stale_all_modules.py -v`
Expected: PASS

- [x] **Step 6: Commit**

```bash
git add pcs-backend/app/services/cia_engine.py pcs-backend/app/services/equip_list/linkage.py pcs-backend/tests/services/equip_list/test_auto_recover_stale_when_hash_unchanged.py
git commit -m "feat(batch2): 重算哈希不变 ⇒ 来源与设备自动恢复 CHECKED（TODO-301 ③）"
```

**判据**：3 条用例 PASS · 「哈希变了仍 STALE」这条**不许**被顺手改绿。

**风险**：⚠️ 设备 `STALE → CHECKED` 会**跳过人工复核**（这正是裁决要的「自动」）⇒ ⇒ ⇒ 但**只在哈希不变**时 ⇒ ⇒ ⇒ 守卫用例钉死这个前提。
⚠️ **覆盖面同 Task 7**：判据「哈希不变」= 当前 hash vs **血缘里的** baseline ⇒ ⇒ ⇒ **没有血缘行的模块**（`CV` / `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` ⇒ 见 Task 7 的逐模块表）⇒ ⇒ ⇒ **自动恢复对它们永不触发** ⇒ ⇒ ⇒ `TODO-301`③ 同样**只能部分闭** ⇒ ⇒ ⇒ 台账照实写，**不许**记成整闭。

**落地偏离（2026-12-18 · 实测后改口径 · 三处）**：

① **设备恢复由 CIA 扫描驱动，不是清扫** ⇒ ⇒ ⇒ `linkage.py` 的
`SOURCE_TO_DEVICE_STATE` **不动**（清扫只看来源状态 ⇒ 判据不足）⇒ ⇒ ⇒
恢复路径 = `cia_engine._scan_one_class` 的 `STALE` 分支 ⇒ ⇒ ⇒ 来源恢复后
**同一轮**把设备（`STALE`）拉回 `CHECKED`（`propagate_to_equipment` 新增
`target_state` 参数 ⇒ 既有调用点零变化）⇒ ⇒ ⇒ 映射表 `LINK_TRANSITIONS`
**只加一行** `(STALE, CHECKED) → RESOLVE_STALE_NO_CHANGE`。
⚠️ 理由：来源**人工**恢复时**不许**把设备拉回来（否则绕过人工 `STALE` 处置
⇒ 见 `test_source_state_linkage_same_state.py::test_source_checked_does_not_move_device`）。

② **恢复后必须刷新基线** ⇒ ⇒ ⇒ `_compute_hash` **含** `sign_status` 列 ⇒ ⇒ ⇒
不刷新的话**下一轮扫描**会把它又标回 `STALE` ⇒ ⇒ ⇒ 抖动 ⇒ ⇒ ⇒
`_auto_recover` 里 `refresh` 后重写一行带 `hash` 的血缘 ⇒ ⇒ ⇒
守卫用例 `test_recovered_record_does_not_flap_back_to_stale`。

③ **用例从 3 条加到 5 条** ⇒ ⇒ ⇒ 计划原文的 3 条 + 「没血缘 ⇒ 不动」
（`latest is None` 不许当恢复理由）+ 「恢复后不许抖动」。

⇒ ⇒ ⇒ 台账：`TODO-301`③ **已落地 · 部分** + 新登记 `TODO-342`（原地重算路径
不存在 ⇒ 恢复几乎不可达）· `TODO-343`（判据口径 = 计划口径 ⇒ 重算改了内容
也会恢复 ⇒ 待人核）· `TODO-344`（CIA 血缘行无 `hash` 键 ⇒ 遮蔽 CALC 基线 ⇒
既有缺陷）· `TODO-345`（来源人工恢复 ⇒ 设备不跟着 ⇒ 可能长期停 `STALE`）。

---

### Task 10: `TODO-307`（**仅 M8**）`propagate_to_equipment` 放行 8 个来源模块

**Files:**
- Modify: `pcs-backend/app/api/v1/change_impact.py:296`（`confirm_recalc` 放开 `record_type` 白名单）
- Modify: `pcs-backend/app/api/v1/change_impact.py:142`（`_load_record` 按真相源解析 8 模块）
- Test: `pcs-backend/tests/api/v1/test_change_impact_all_modules.py`

**Interfaces:**
- 消费：Task 7（8 模块）+ Task 8（同状态联动）
- 产出：M8 闭 —— `propagate_to_equipment` **不再是死路径**（8 个模块都能走通）

- [x] **Step 1: 写失败的测试**（**8 个模块各一例**）

`test_confirm_recalc_propagates_for_each_source_module`（参数化 8 个模块的类名）·
`test_confirm_recalc_for_unknown_record_type_is_noop`（不在 8 模块 ⇒ 仍返回 `note="not in CIA scope"` 的 noop，**不** 404）

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_change_impact_all_modules.py -v`
Expected: FAIL（7 个模块红 ⇒ 当前只放行 `PipingResult`）

- [x] **Step 3: 放开白名单**

`confirm_recalc`：`if record_type not in {"PipingResult"}` ⇒ 改成「按 `SOURCE_MODULE_SPECS` 的 **类名集合** + `PipingResult`」判断 ⇒
`_load_record` 的 `RECORD_TYPE_REGISTRY` ⇒ 补 8 个来源类名 ⇒（**真相源派生**，不手抄）。
⚠️ **`propagate_to_equipment` 已经按 `find_spec_by_record_type` 路由**（`cia_engine.py:320`）⇒ ⇒ ⇒ **它不是问题** ⇒ ⇒ ⇒ 问题在**调用方只放行 `PipingResult`** ⇒ ⇒ ⇒ 本 Task 只改**白名单 + 路由表**。
⚠️ **`PipingResult` 不在 8 模块里** ⇒ ⇒ ⇒ 旧白名单的那条记录**恒返回 0**（死路径的根因）⇒ ⇒ ⇒ 放开后 `PipingResult` 走「找不到 spec ⇒ 返回 0」⇒ ⇒ ⇒ **行为不变** ⇒ ⇒ ⇒ 不许借机改它。

⚠️ **待核（本 Task 要动的就是这个端点 ⇒ 顺手核一下）**：
`confirm_recalc`（`change_impact.py:333`）调的是 **`engine.scan_stale()`（**无** `project_id`）**
⇒ ⇒ ⇒ **全局扫描** ⇒ ⇒ ⇒ 「一个有权访问记录 X 的用户」会**连带**把**别的项目**的
陈旧记录标 STALE（9 张表全扫）⇒ ⇒ ⇒ 这是**既有**行为（此前扫 1 张表）
⇒ ⇒ ⇒ Task 7 把它**放大到 9 张表** ⇒ ⇒ ⇒ **不是本 Task 引入的**
⇒ ⇒ ⇒ 但**本 Task 正好改这个端点** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **顺带核**：
要不要把扫描**收窄到该记录的 `project_id`**（`scan_stale(project_id=…)` **参数本来就存在**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **影响既有行为** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **显式登记**（`TODO-338`）⇒ ⇒ ⇒ **待人核**
⇒ ⇒ ⇒ **不许**在本 Task 顺手改（不在裁决范围 ⇒ 不代裁）。

- [x] **Step 4: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_change_impact_all_modules.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add pcs-backend/app/api/v1/change_impact.py pcs-backend/tests/api/v1/test_change_impact_all_modules.py
git commit -m "feat(batch2): propagate_to_equipment 放行 8 个来源模块（TODO-307 M8）"
```

**判据**：8 条用例 PASS · `PipingResult` 的旧行为**逐字未变**。

**风险**：⚠️ 这是**最后一个** Task 才放行 ⇒ ⇒ ⇒ 中途（Task 7/8 已落、Task 10 未落）会有一小段「8 模块已标 STALE · 设备联动按旧口径」的**行为窗口** ⇒ ⇒ ⇒ **本批内闭环** ⇒ ⇒ ⇒ **不许**把 Task 10 推到下一批。

**落地偏离（2026-12-18 · 实测后改口径 · 四处）**

① **白名单按「真相源派生」** ⇒ 计划写「按 `SOURCE_MODULE_SPECS` 的类名集合 +
`PipingResult`」⇒ ⇒ ⇒ 落地成 `CIA_PROPAGATE_RECORD_TYPES`（**frozenset** · 派生）
⇒ ⇒ ⇒ **不许**用「`RECORD_TYPE_REGISTRY` 里的一切」（那是**血缘**注册表 ·
`CostEstResult` 等**不是**设备来源模块 ⇒ 放行它们会让 `propagate_to_equipment`
走「找不到 spec ⇒ 返回 0」⇒ ⇒ ⇒ **看似成功、实则没联动**）⇒ ⇒ ⇒ 用例钉住
（`test_confirm_recalc_for_unknown_record_type_is_noop` ⇒ 仍 noop · **不** 404）。

② **取记录改成复用 `_load_record`** ⇒ 计划只写「`RECORD_TYPE_REGISTRY` 补 8 个
来源类名」⇒ ⇒ ⇒ 实测发现**只缺 1 个**（`PsvResult`）⇒ ⇒ ⇒ 落地：
`confirm_recalc` 里原先硬编码的 `PipingResult` + `pipe_id` 查询改成
`_load_record(session, record_type, record_id)`（按 `record_type` 解析模型 +
PK 列）⇒ ⇒ ⇒ `PipingResult` 的查询**逐字未变**（PK 列 = `pipe_id`）⇒ ⇒ ⇒
且 404 文案与 `confirm` / `manual-adjust` **同形**（存在性不泄露）。

③ **注册表 22 → 23 类** ⇒ ⇒ ⇒ 连带改 `tests/architecture/test_p5_0_2_heat_extend.py`
的**计数钉子**（== 22 ⇒ == 23）⇒ ⇒ ⇒ `scripts/check_vocab_consistency.py` C2
（键 == 类名）仍 exit 0（23 个键）⇒ ⇒ ⇒ **零迁移**。

④ **用例从 2 条（8 参数化 + 1 noop）实际是 9 条** ⇒ ⇒ ⇒ 计划原文说「8 条用例
PASS」⇒ ⇒ ⇒ 实际 8 个参数化 + 1 noop = **9 条** ⇒ ⇒ ⇒ 全部 PASS
⇒ ⇒ ⇒ RED 实证：**8 failed / 1 passed** ⇒ ⇒ ⇒ GREEN：**9 passed**。

⚠️ **不在本 Task 顺手改**（登记 ⇒ 待人核）：`confirm_recalc` 调的
`engine.scan_stale()` 仍是**全局**（**无** `project_id`）⇒ ⇒ ⇒ 跨项目连带标
STALE ⇒ ⇒ ⇒ 计划明写「**不许**在本 Task 顺手改（不在裁决范围 ⇒ 不代裁）」⇒
⇒ ⇒ 已登记 `TODO-338`（Task 7 起就在）⇒ ⇒ ⇒ **仍开着**。


---

### Task 11: `TODO-150` AI 端点 = **项目角色** + 契约 403 分支

**Files:**
- Modify: `pcs-backend/app/api/v1/ai/routes.py:73`（新增 `_ai_project_role_guard` 依赖）
- Modify: `pcs-backend/app/api/v1/ai/routes.py:51`（`_AI_501` ⇒ 加 **403** 分支）
- Modify: `pcs-backend/app/schemas/ai.py:50`（`AiKnowledgeSearchRequest` 加 `context: AiContext | None`）
- Test: `pcs-backend/tests/api/v1/test_ai_project_role_guard.py`
- Modify: `pcs-backend/tests/api/v1/test_ai_routes.py`（**四处既有函数会被新闸拦成 403** ⇒ 见下方「已知必红」清单 ⇒ **改夹具，不改断言语义**）
- ⚠️ **落地时补上（原清单漏了 · 偏离 D10）**：`pcs-backend/tests/api/v1/test_ai_audit_middleware.py`
  ⇒ ⇒ ⇒ **8 条**要走到路由的请求（断 501 / 422）在加闸后全变 **403**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「改夹具、不改断言语义」的**同一类**问题 ⇒ ⇒ ⇒ 但**清单里没列** ⇒ ⇒ ⇒ 默认车道首跑 **8 failed**

**Interfaces:**
- 消费：裁决 **P4**（项目 6 角色里 **`DESIGNER` + `PROJECT_LEAD`** 可调 AI · 其余 **403**）
- 产出：403 错误码 **`PROJECT_ROLE_FORBIDDEN`**（**复用既有域码** —— `app/api/v1/_guard.py::require_project_role` 已在用它 ⇒ ⇒ ⇒ **不新造近义码**）⇒
  角色集合进**文案** ⇒ ⇒ ⇒ 自动进 `/meta/error-codes` 的 `message` ⇒ ⇒ ⇒ 前端可查。

- [x] **Step 1: 写失败的测试**（**五个端点各一例** + 两条边界）

`test_ai_endpoints_allow_designer` / `test_ai_endpoints_allow_project_lead`（参数化 5 个端点 ⇒ 通过 ⇒ **仍是 501**（未实现）⇒ 但**不是** 403）·
`test_ai_endpoints_forbid_checker_approver_reviewer_viewer`（参数化 4 角色 × 5 端点 ⇒ **403** `PROJECT_ROLE_FORBIDDEN`）·
`test_ai_without_project_context_is_403`（无 `context.project_id` ⇒ 403）·
`test_ai_role_set_is_in_meta_error_codes`（`/meta/error-codes` 里 `PROJECT_ROLE_FORBIDDEN` 的 message **含** `DESIGNER` 与 `PROJECT_LEAD`）

- [x] **Step 2: 跑测试 ⇒ FAIL**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_ai_project_role_guard.py -v`
Expected: FAIL（当前任何已认证用户都能进）

- [x] **Step 3: 实现项目角色闸**

`app/api/v1/ai/routes.py` 新增依赖 `_ai_project_role_guard`：
① 取 `request.context.project_id` ⇒ **缺 ⇒ 403**（无项目 ⇒ 无项目角色 ⇒ 不可调）⇒
② `check_project_access_or_404`（无权 ⇒ **404**，与「不存在」同形）⇒
③ `require_project_role(db, user_id=..., project_id=..., allowed_roles=("DESIGNER", "PROJECT_LEAD"))` ⇒ 不在 ⇒ **403** `PROJECT_ROLE_FORBIDDEN`。
⚠️ **闸必须跑在 501 之前** ⇒ ⇒ ⇒ 才有「403 优先于 501」的**可观测**语义。
⚠️ **② 与 ③ 都必须有**：`require_project_role` 在「**没有授权行**」时是**放行**的（`app/api/v1/_guard.py:267-269`）⇒ ⇒ ⇒ 只上 ③ ⇒ ⇒ ⇒ **跨项目用户直接穿过**（参照 `app/api/v1/signature_matrices.py:295-306` 的既有写法）。
⚠️ `SYSTEM_ADMIN` 全局 bypass（`require_project_role` 自带）⇒ ⇒ ⇒ **保留**（与既有守卫一致）。
⚠️ **`project_id` 是 `str` 不是 `UUID`**（`app/schemas/ai.py:36`）⇒ ⇒ ⇒ 解析失败（不是合法 UUID）⇒ ⇒ ⇒ **422 `VALIDATION_ERROR`**（**不是** 403：403 的语义是「你没这个项目的角色」；解析失败 = **请求体坏了**）⇒ ⇒ ⇒ 解析**成功**才进 ② ③。
⚠️ **四个请求体已有 `context`**（`AiIntentRequest` / `AiEquipmentRecommendRequest` / `AiExplainRequest` / `AiDocumentExtractRequest`）⇒ ⇒ ⇒ **只有 `AiKnowledgeSearchRequest` 缺** ⇒ ⇒ ⇒ 别把五个都改。

- [x] **Step 3.5: 既有 4 处 AI 用例改夹具（**不改断言语义**）**

⚠️ 新闸把「无项目上下文的已认证请求」从 **501** 变成 **403** ⇒ ⇒ ⇒ `tests/api/v1/test_ai_routes.py` 的**四处函数**会红：

| # | 用例 | 现状断言 | 新闸下 | 处方 |
|---|---|---|---|---|
| ① | `test_ai_intent_returns_501`（:46）| 501 + 信封三字段 | **403** | 加项目上下文 ⇒ 仍断言 501 |
| ② | `test_ai_routes_return_501`（:70 · 参数化 4 个路径）| 501 | **403** | 同 ① |
| ③ | `test_ai_knowledge_search_accepts_topK_alias`（:100）| 501（只为证「**不是** 422」）| **403** | 同 ①（仍能证「不是 422」）|
| ④ | `test_ai_egress_guard_rejects_a_public_endpoint`（:213）| **503** `AI_ENDPOINT_NOT_INTERNAL` | **503**（闸序决定）| ⚠️ **闸序要显式定**：**依赖顺序 = `current_actor`(401) → `_ai_egress_guard`(503) → `_ai_project_role_guard`(403) → 501** ⇒ ⇒ ⇒ 先判「这台机器有没有出网条件」（503）⇒ ⇒ ⇒ **再**判「你能不能用」（403）⇒ ⇒ ⇒ ④ **不用改** ✓ ⇒ ⇒ ⇒ ①②③ 因角色闸 ⇒ 403 ⇒ **给它们补项目上下文** |

**夹具配方（照抄既有范式）**：
```python
await grant_actor_project("test-designer", project_id)   # 项目内角色 = DESIGNER（默认）
payload = {"text": "...", "context": {"projectId": str(project_id)}}
headers = {"Authorization": f"Bearer {create_access_token(subject='test-designer', role='DESIGNER')}"}
```
⚠️ token 的 `sub` 必须是 `"test-designer"`（= `grant_actor_project` 用的用户名 ⇒ ⇒ ⇒ 派生 user_id 一致 ⇒ ⇒ ⇒ `check_project_access_or_404` 才认）。
⚠️ `strict_client` **不自动补授权** ⇒ ⇒ ⇒ **必须**显式 `grant_actor_project`（用 `client` fixture 会自动补 ⇒ ⇒ ⇒ 那样测不到守卫 ⇒ ⇒ ⇒ **用 `strict_client`**）。

- [x] **Step 4: 给 `AiKnowledgeSearchRequest` 加 `context`**

⚠️ 该端点**原本没有** `context` ⇒ ⇒ ⇒ 无法按项目判角色 ⇒ ⇒ ⇒ **加字段**（契约变 ⇒ Task 12 滚基线）。

- [x] **Step 5: 契约补 403 分支**

`_AI_501`（`responses=` 字典）⇒ 加 `403: {"model": ErrorResponse, "description": "项目角色不足（DESIGNER / PROJECT_LEAD）"}` ⇒
⇒ ⇒ ⇒ 五个端点**各**带 ⇒ ⇒ ⇒ 前端按码分流的分支**有 403 可走**。

- [x] **Step 6: 跑测试 ⇒ PASS**

Run: `cd pcs-backend && uv run pytest tests/api/v1/test_ai_project_role_guard.py tests/api/v1/test_ai_routes.py -v`
Expected: PASS（新文件 + 改过夹具的既有文件）

- [x] **Step 7: Commit**

```bash
git add pcs-backend/app/api/v1/ai/routes.py pcs-backend/app/schemas/ai.py pcs-backend/tests/api/v1/test_ai_project_role_guard.py pcs-backend/tests/api/v1/test_ai_routes.py
git commit -m "feat(batch2): AI 端点按项目角色分权 + 契约补 403 分支（TODO-150）"
```

**判据**：5 端点 × 6 角色矩阵全绿 · 无项目上下文 ⇒ 403 · `/meta/error-codes` 里角色集合**可查**。

**风险**：⚠️ 裁决写的码名是 `ROLE_FORBIDDEN`，本仓既有域码是 `PROJECT_ROLE_FORBIDDEN` ⇒ ⇒ ⇒ **复用既有码**（避免一个语义两个码）⇒ ⇒ ⇒ **偏离登记**进 Task 13。

---

### Task 12: 生成物重生成 + 基线滚动 + 前端三闸

**Files:**
- Modify: `pcs-backend/docs/openapi.json`（**当前 spec** · 由 `export_openapi.py` 重生成）
- Modify: `pcs-backend/docs/openapi-baseline.json`（**滚基线** = 上一行的副本）
- Regenerate: `pcs-frontend/openapi.snapshot.json` · `pcs-frontend/src/types/api.d.ts` · `pcs-backend/docs/architecture/module-dependencies.md` · `pcs-backend/docs/schema_compact_orm.md`

**Interfaces:**
- 消费：Task 3~11 的**契约变更**（409 域码进 `/meta/error-codes` · 发布响应体变 · `DeliverableType.EQUIP_LIST` · AI 403 分支 · `AiKnowledgeSearchRequest.context`）
- 产出：基线与生成物一致 ⇒ 前端三闸 clean

- [x] **Step 1: 重生成模块依赖图 + ORM 摘要**

```bash
cd pcs-backend && uv run python scripts/gen_module_dependencies.py
```

⚠️ 本批**不改 ORM 列** ⇒ ⇒ ⇒ `schema_compact_orm.md` **应无 diff** ⇒ ⇒ ⇒ 有 diff ⇒ **停**（说明有人改了列没登记）。

- [x] **Step 2: 滚 openapi 基线**（⚠️ **基线 = 当前 spec 的副本** ⇒ 滚法 = `cp`）

```bash
cd pcs-backend && uv run python scripts/export_openapi.py     # 重生成 docs/openapi.json
bash pcs-frontend/scripts/gen-api-types.sh                     # 重生成前端 snapshot + api.d.ts
cp pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline   # 期望 exit 0
```
⚠️ `gate_08_openapi_contract.sh` **没有** `--update-baseline` ⇒ ⇒ ⇒ 滚基线的动作就是上面的 `cp`（与批 1 同款）。
⚠️ 重生成后 `git diff` 若**空** ⇒ ⇒ ⇒ 无契约漂移 ⇒ ⇒ ⇒ **不滚基线**（省一次无谓的 diff）。

- [x] **Step 3: 前端 snapshot 与后端 spec 不得漂移**

```bash
bash pcs-frontend/scripts/check-api-drift.sh   # 期望 exit 0
```

- [x] **Step 4: 前端三闸**

```bash
cd pcs-frontend && npm run typecheck    # 期望 clean
cd pcs-frontend && npm run lint         # 期望 clean（自带 --max-warnings 0 与 . 范围）
cd pcs-frontend && npm run test > .tmp/fe-test.log 2>&1; echo "exit=$?"   # ⚠️ 判退出码不许接管道
```
⚠️ **判退出码必须绕过管道**（`| tail` ⇒ `$?` 是 `tail` 的 ⇒ **假绿**）。
⚠️ `npm run test` ≥ 上批 baseline（批 1：162 文件 / 1383 用例）。

- [x] **Step 5: 契约体检闸**

```bash
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py   # 裸字段 ≤ 71
```

- [x] **Step 6: Commit**

```bash
git add pcs-backend/docs/openapi.json pcs-backend/docs/openapi-baseline.json pcs-frontend/openapi.snapshot.json pcs-frontend/src/types/api.d.ts pcs-backend/docs/architecture/module-dependencies.md
git commit -m "chore(batch2): 滚 openapi 基线 + 重生成前端类型与生成物"
```

**判据**：三闸 clean · 裸字段 ≤ 71 · 基线 `--check-baseline` exit 0。

**风险**：⚠️ 前端**本批无 UI 改动**（发布向导在批 3 = `TODO-312`）⇒ ⇒ ⇒ 前端只需**类型**跟上 ⇒ ⇒ ⇒ 但契约变 ⇒ ⇒ ⇒ **三闸必重跑**。

#### 落地实况（2026-12-18 · commit `542c7a38`）

| Step | 结果 |
|---|---|
| 1 | `gen_module_dependencies.py` ⇒ **无 diff**（Task 10 已在 `583d039c` 滚过）· `gen_compact_orm.py` ⇒ **有 diff**（109 表）|
| 2 | `export_openapi.py` ⇒ **无 diff**（Task 11 的契约改动已在 `583d039c` 那次重生成里进去了）· 基线落后 3 路径 + 5 schema ⇒ `cp` 滚 ⇒ `gate_08 --check-baseline` **exit 0** |
| 3 | `check-api-drift.sh` ⇒ **exit 0**（snapshot 与 spec 完全一致）|
| 4 | `typecheck` **exit 0** · `lint` **exit 0** · `test` **exit 0**（**163 文件 / 1387 用例** ⇒ 比批 1 baseline 162/1383 **+1 文件 +4 用例**）|
| 5 | `check_openapi_payload_coverage.py` ⇒ **exit 0**（裸字段 **71** = 基线上限 71 · 未涨）|

⚠️ **落地偏离（两处）**：
1. **Step 1 说「本批不改 ORM 列 ⇒ `schema_compact_orm.md` 应无 diff」⇒ 但有 diff** ⇒
   **不是**「有人改了列没登记」⇒ 是 **Task 2b 的新表** `project_issuance_matrix_bindings`
   （`522a85d6` 加了 ORM + `p10_030` 迁移 ⇒ 但当时**没重生成这份摘要**）⇒
   ⇒ ⇒ 本次补上（108 → **109** 表）⇒ ⇒ ⇒ **计划原文漏了 Task 2b 这条**。
2. **前端 vitest 首跑 1 红** ⇒ `ProjectTemplatePage.test.tsx` 的 RF-6（`waitFor` 超时）
   ⇒ ⇒ ⇒ **单跑该文件 ⇒ 9/9 PASS** ⇒ ⇒ ⇒ **全量重跑 ⇒ 163/163 全绿 exit 0**
   ⇒ ⇒ ⇒ ⇒ 判为**负载型 flake**（非本批引入：该文件最后一次改在 batch-g · 本批前端只动了
   `openapi.snapshot.json` / `api.d.ts` / mock seed）⇒ ⇒ ⇒ **登记到 `TODOS.md`（MEDIUM）**。

---

### Task 13: 批末闸门 + 台账留痕

**Files:**
- Modify: `TODOS.md`（8 条的结论 + 关键结论块）
- Modify: `docs/archives/TODOS-closed.md`（闭掉的条目搬进归档）
- Create（本地，不入库）: `.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md`（⚠️ **实际文件名** · 计划原文写的是 `…-2026-12-17-cleanup-batch2.md` ⇒ 与落地不一致 ⇒ **以实际为准**）

**Interfaces:**
- 消费：本批全部 Task 的产出
- 产出：QA 报告（本地）+ 台账留痕（**入库**）

- [x] **Step 1: 五条车道（**逐条列名 + 跑没跑 + 多少 passed + skip 数**）**

```bash
cd pcs-backend && bash scripts/pytest_default.sh      # 默认车道（skip ≤ 388）
cd pcs-backend && bash scripts/pytest_pg.sh          # PG 车道（pcs_pgtest @5433）
cd pcs-backend && bash scripts/pytest_e2e.sh         # E2E 车道
cd pcs-backend && bash scripts/pytest_pcs_test.sh    # 真库车道
cd pcs-backend && uv run pytest -m visual            # 视觉车道
```
⚠️ **PG 与 E2E 绝不并发** ⇒ ⇒ ⇒ **串行**。
⚠️ 默认车道的结论**必须写 skip 数** ⇒ ⇒ ⇒ 与上批（388）比 ⇒ ⇒ ⇒ skip **只许减不许涨**（涨了必须解释）。
⚠️ `pg` / `e2e` 标记的用例平时被**静默跳过** ⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**它们跑过 ⇒ ⇒ ⇒ 必须走上面两个脚本。

- [x] **Step 2: 11 条仓内闸门（**逐条退出码**；+ 5 条车道 = 16）**

```bash
bash scripts/check_docs_complete.sh
python3 scripts/check_claude_md_gate_paths.py
python3 scripts/check_claude_md_gate_semantics.py
python3 scripts/check_sast.py
python3 scripts/scan_image_vulns.py --image pcs-backend:local
python3 scripts/scan_image_vulns.py --image pcs-backend:worker --system-only
python3 scripts/check_base_image_pin.py
bash pcs-backend/scripts/check_alert_rules.sh
cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py
python3 pcs-backend/scripts/check_migration_idempotency.py
bash pcs-backend/scripts/gate_08_openapi_contract.sh --check-baseline
```
⚠️ `check_migration_idempotency.py` 在 **`pcs-backend/scripts/`** ⇒ ⇒ ⇒ **路径要带 `pcs-backend/` 前缀**（仓根裸跑会报 No such file）。

- [x] **Step 3: 两库 `alembic check`（**独立进程** + **直查库**）**

按 Task 2 Step 6 的配方 ⇒ `pcs` 一次 · `pcs_test` 一次 ⇒ 各 exit 0 ⇒ 各直查 `alembic_version` = `p10_029`。
⚠️ **退出码是 255**（不是 1）⇒ ⇒ ⇒ 判据**只由〔判据=退出码〕承载** ⇒ ⇒ ⇒ 别按 `== 1` 写。

- [x] **Step 4: 浏览器回归**

`npm run dev`（5173）⇒ 登录 200 + 仪表盘渲染 + 各路由可达 + 控制台无 antd/React/TS error + 核心 mock 端点无 404。
⚠️ 本批**改了发布响应体** ⇒ ⇒ ⇒ `/equipment-list` 页**若**调发布端点 ⇒ 契约变 ⇒ ⇒ ⇒ 断言按新形状。

- [x] **Step 5: 台账留痕（**入库**）**

`TODOS.md`：8 条各写结论（闭 / 部分闭 + 理由）⇒ `docs/archives/TODOS-closed.md` 搬进去 ⇒
⇒ ⇒ ⇒ **`scripts/check_todo_ledger.py` exit 0**（还开数 = 20 − 本批闭掉的）⇒ ⇒ ⇒ **不许**手改计数。

- [x] **Step 6: 偏离登记（**必须写**）**

本批**已知偏离**（写进 `TODOS.md` 与 QA 报告）：
① `ROLE_FORBIDDEN` ⇒ 复用 `PROJECT_ROLE_FORBIDDEN`（Task 11）·
② 第二道比对的「一模块一目的」后果（Task 3 风险）·
③ 来源未知 ⇒ 拦下手工设备（Task 4 风险）·
④ `EquipmentStatus='D'` 的恢复值待人工（Task 8）·
⑤ 未核完的矩阵旧值（Task 2 Step 8）。

- [x] **Step 7: Commit**

```bash
git add TODOS.md docs/archives/TODOS-closed.md
git commit -m "chore(batch2): 台账留痕 + 批末闸门结论（8 条 A 组落地）"
```

**判据**：五条车道逐条有结论（含 skip 数）· 16 闸门逐条 exit 0 · 两库 `alembic check` 各 0（独立进程 + 直查）· 前端三闸 clean · 浏览器回归全绿 · 台账闸 exit 0。

**风险**：⚠️ `.gstack/` 已 gitignore ⇒ ⇒ ⇒ 报告**只落本地** ⇒ ⇒ ⇒ **关键结论必须同步进 `TODOS.md`**（Step 5）。

---

## 落地实况（2026-12-18 · 批末回填）

> **QA 报告**（本地 · `.gstack/` 已 gitignore）：`.gstack/qa-reports/qa-report-pcs-backend-2026-12-18-batch2.md`
> ⇒ ⇒ ⇒ ⚠️ **文件名与本计划 Task 13 的「Files」段不一致**（计划写 `…-2026-12-17-cleanup-batch2.md`）⇒ ⇒ ⇒ **以实际为准**。

### A · 五条车道（逐条列名 · 跑没跑 · 多少 passed · skip 数）

| # | 车道 | 跑没跑 | 结果 | 退出码 |
|---|---|---|---|---|
| 1 | 默认 `pytest_default.sh` | ✅ | **8056 passed** · **392 skipped**（= 预算 392 · 上批 388 ⇒ **+4 skip** ⇒ 逐条定位 = **加覆盖**，见报告 §1.1）· 8 deselected · 1 xfailed · **1314.99s（0:21:54 · 批末干净串行复跑）** | **0** |
| 2 | PG `pytest_pg.sh` | ✅ | **64 passed** · 8393 deselected · 83.06s | **0** |
| 3 | E2E `pytest_e2e.sh` | ✅ | **56 passed** · 8401 deselected · 23.89s | **0** |
| 4 | 真库 `pytest_pcs_test.sh` | ✅ | **104 passed** · 8353 deselected | **0** |
| 5 | 视觉 `pytest -m visual` | ✅ | **4 passed** · 8453 deselected | **0** |

⇒ ⇒ ⇒ **PG 与 E2E 串行**（同库 ⇒ DDL 等锁）⇒ ⇒ ⇒ 真库串行 ⇒ ⇒ ⇒ 视觉最后。

### B · ⚠️ 「批末 HIGH = 0」是**修出来的**（批内 **5 个 HIGH**）

**三条车道首跑都红** ⇒ ⇒ ⇒ 共 **5 个 HIGH** ⇒ ⇒ ⇒ **全部**「首跑红 ⇒ 定位 ⇒ 批内修 ⇒ 复跑绿」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没有一条是「把断言改松 / 放宽闸」**：

| # | 车道 | 失败 | 根因 | 处置 |
|---|---|---|---|---|
| HIGH-1 | 默认 | **8** | Task 11 加项目角色闸 ⇒ 「已认证 + 无项目上下文」从 501/422 变 **403** ⇒ 计划文件清单**漏了** `tests/api/v1/test_ai_audit_middleware.py` | 补**放行的项目上下文** ⇒ 断言语义不变 ⇒ **D10** |
| HIGH-2 | 默认 | **1** | Task 8 加 2 个状态事件 ⇒ 枚举 13 ≠ 15 ⇒ 计划文件清单**漏了** `tests/test_state_machine.py` | 计数钉 **15** ⇒ **D11** |
| HIGH-3 | E2E | **2** | 同 HIGH-1 ⇒ 两条 E2E 送 `"context": None` ⇒ **403** ⇒ 计划漏了**两个 E2E 文件** | 补 `e2e_seed` 的 `context.projectId` ⇒ 501 / 审计行断言不动 ⇒ **D12** |
| HIGH-4 | PG | **2** | **PG 测试栈 `pcs_pgtest` 停在 `p10_028`** ⇒ 旧种子行的 `version_purpose='DESIGN'` ⇒ `p10_029` 的残留检查**按设计** `raise RuntimeError` ⇒ `p10_030` 上不去 ⇒ 新表不存在 | **只删测试栈里的过时种子行** ⇒ ⚠️ **没有**给 `DESIGN` 加映射（**M1 未核 ⇒ 不代裁产品口径**）⇒ 登记 **`TODO-349`** ⇒ **D13** |
| HIGH-5 | PG | **1** | `p10_030` 新增一张表 ⇒ `tests/test_schema.py::test_table_count` 仍钉 **109**（该用例是 `@pytest.mark.pg` ⇒ 默认车道看不见） | 钉 **110** + 注释记来由 |

### C · 偏离（**13 条** · D1~D13）

⇒ ⇒ ⇒ **D12 / D13 是批末新增的**（D12 = 计划 Task 11 文件清单漏两个 E2E 文件 · D13 = 计划 Task 13 车道清单没覆盖「PG 测试栈可能是旧种子状态」）
⇒ ⇒ ⇒ 完整表见 QA 报告 §6。

### D · 台账

**还开 20 → 37** · **已闭 280 → 286**（`scripts/check_todo_ledger.py` ⇒ exit 0）
⇒ ⇒ ⇒ **不按计划写的「12」硬凑** ⇒ ⇒ ⇒ 本批 **6 条整闭** + **2 条部分闭**
⇒ ⇒ ⇒ 落地过程**显式登记 23 条**待裁 / 已知缺口（严闸的代价 · **不许偷偷放宽**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 含批末新增 **`TODO-349`**（PG 测试栈存量旧值 ⇒ 需要**可脚本化**的清理路径）

### E · ✅ 人核**已补齐**（2026-12-18 · `pangzy`）

**M1 / M4 / M5 三条全部核字**（`pangzy` / 2026-12-18）⇒ ⇒ ⇒ **未核清单清零**
⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`**（迁移现映射 **M1 / M2 / M3 三条**）
⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」 ⇒ 零条映射**（旧值本就在 13 值词表内 ⇒ **不许**写恒等映射）
⇒ ⇒ ⇒ ⚠️ **原「M1 补核前 `DESIGN` 一行都不能进库」的限制解除** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 存量 `DESIGN` 行**归一而不炸**（原先 fail-loud 当场炸 ⇒ 这是**设计意图**，不是故障）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **实测已证**：PG 测试栈里**真的**有过 `DESIGN` 行（⇒ 不是理论风险）⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **现在由迁移自己归一** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **真库证据已补**（PG 车道 · **2 条**）。

### F · 人核落地的**补记**（2026-12-18 · 批 2 收口**之后**）

| 项 | 内容 |
|---|---|
| **迁移** | `NORMALIZE_MAP` 加 `("DESIGN", "ISSUED_FOR_DESIGN")`（**M1 ✅**）⇒ 仍只映射 **M1 / M2 / M3** ⇒ **M4 / M5 零条映射** ⇒ fail-loud 那条检查**没删** ⇒ 「宁可失败也不猜」**仍在** |
| **守卫改写** | `test_migration_does_not_map_unverified_design_value` ⇒ **`test_migration_maps_signed_off_legacy_values`**（M1 / M2 / M3 三条都在 + **不变量「映射的旧值 ∉ 13 值词表」** ⇒ 挡掉恒等映射）⇒ ⇒ ⇒ `test_migration_fails_loudly_on_unverified_legacy_purpose` 的例子**从 `DESIGN` 换成真正未知的 `LEGACY_OLD_PURPOSE`**（`DESIGN` 已核 ⇒ 用它当「未核」的例子 ⇒ **语义反了 ⇒ 会骗人**）|
| **真库证据** | 新增 `pcs-backend/tests/scripts/test_p10_029_normalize_pg.py`（**2 条** · PG 车道）⇒ ① 真 PG 上插一行 `DESIGN` ⇒ 跑迁移 ⇒ 归一 ⇒ **快照比对证明只改这一行**；② 真正未知的旧值 ⇒ 迁移**仍 `raise RuntimeError`** |
| **台账** | `TODO-330`（M1/M4/M5 未核字）**闭** · `TODO-349`（PG 测试栈存量旧值 ⇒ 要可脚本化清理路径）**闭**（⇒ **根因在源头解决** ⇒ 不再需要清理脚本）⇒ **还开 37 → 35 · 已闭 286 → 288** |
| **偏离** | 计划原文「未核清单非空 ⇒ Task 2 不得上线迁移」⇒ 落地改成「只映射已核字 + 响亮失败」⇒ ⇒ ⇒ **现在人核补齐 ⇒ 映射补齐** ⇒ 登记 **NOTE §8 #9** |

---

## 尚未解决的问题

1. ~~**存量矩阵归一映射仍待人核**（Task 0）~~ ⇒ ⇒ ⇒ ✅ **已闭**（2026-12-18 · 人核落地 · `pangzy` / 2026-12-18）—— **M1 / M4 / M5 三条全部核字**（**5 / 5**）⇒ ⇒ ⇒ **M1（`DESIGN → ISSUED_FOR_DESIGN`）已进 `NORMALIZE_MAP`** ⇒ ⇒ ⇒ **M4 / M5 = 「确认不改」 ⇒ 零条映射** ⇒ ⇒ ⇒ 迁移现映射 **M1 / M2 / M3 三条** ⇒ ⇒ ⇒ **未核清单清零** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **本批的唯一硬阻塞解除** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **Task 2 的迁移不再受「人核」阻塞** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （详见「落地实况 §E / §F」）。
   ⇒ ⇒ ⇒ **2026-12-18 实测**：两库存量只有 **2 行矩阵**（`DRAFT` ×1 + `PUBLISHED` ×1）·
   **绑定数 = 0** ⇒ ⇒ ⇒ **存量爆炸半径 = 0**（今天这两个矩阵谁都签不了）
   ⇒ ⇒ ⇒ **待核表已落** ⇒ `docs/PCS-NOTE-SPEC-signature-matrix-purpose-vocab-2026-12-17.md` §4（**5 行** · **核字列现已全满**）
   ⇒ ⇒ ⇒ ⚠️ **M3（`DRAFT → INFORMATION_ONLY`）风险最高** ⇒ rev 变 `N-INFO`
   ⇒ ⇒ ⇒ ⇒ 模板派生的**记录级计算书**矩阵就**签不出正式数字 rev** ⇒ ⇒ ⇒ ⇒ **不许直接照抄 P3**（⇒ **人已接受**）。
2. **「一模块一目的」的绑定唯一性**（Task 3 风险）—— `(project_id, module)` 绑定唯一 ⇒ 一个模块只服务一个版本目的 ⇒ 「同一交付物换目的再签」被 409 ⇒ 是否要给绑定加 `purpose` 维度 ⇒ **待裁**。⚠️ **实测命中 4 处**（Task 3 的「已知必红」清单）：`test_deliverable_matrix_scope_gate.py:140/:157` + `test_deliverable_issue.py:219/:252` + `test_e2e_deliverable_rev.py:104` ⇒ ⇒ ⇒ 本批**改口径**（另起交付物）⇒ ⇒ ⇒ **不改闸**。⇒ ⇒ ⇒ ⚠️ **2026-12-18 补正**：矩阵侧测试工厂共 **10 处**带旧值（除上述 4 处外还有 **8 处**）⇒ ⇒ ⇒ ⇒ **以「跑测试看实际红的」为准** ⇒ ⇒ ⇒ ⇒ **不许**放宽比对来迁就旧用例。
3. **`ROLE_FORBIDDEN` vs `PROJECT_ROLE_FORBIDDEN`**（Task 11）—— 裁决写的是前者，本仓既有域码是后者 ⇒ 本批**复用既有码** ⇒ 若人要求字面照裁决 ⇒ 需另开一条（改码 = 前端分流分支要跟着改）。
4. **`OBSOLETE` 人工恢复时 `equipment_status='D'` 恢复成什么**（Task 8）—— 设备状态可回 `CHECKED`，但「拆除/删除」标志**回哪个值**没有真相源 ⇒ 本批**留 `D` 并登记** ⇒ 待人给口径。
5. **来源未知 ⇒ 拦下手工录入设备**（Task 4）—— `source_module` 为空的设备**无法发布** ⇒ 是否给「人工设备」单列口径 ⇒ **待裁**（本批按裁决严闸，**没开后门**）。
6. **没有血缘的来源永远判不出 STALE**（Task 7 风险 · **逐模块实测过**）—— 基线来自 `data_lineage` 血缘行 ⇒ `latest is None ⇒ continue` ⇒ ⇒ ⇒ **8 个模块里只有 `PUMP` / `VESSEL` / `PSV` 真有血缘**（`HEAT` 一支有一支没有 · `CV` 根本不调 `finalize_calc_record` · `COOL_TOWER` / `PSYCHRO` / `OPEN_CHANNEL` 全 `[]`）⇒ ⇒ ⇒ ⇒ **`TODO-306` 与 `TODO-301`③ 都只能「部分闭」** ⇒ ⇒ ⇒ ⇒ 剩下 4 个模块要判 STALE ⇒ ⇒ ⇒ 得换**基线机制**（血缘行走不通：它们**没有源流 id** · `PSYCHRO` 注释明写「类计算，无源流」）⇒ ⇒ ⇒ ⇒ **新设计 ⇒ 待裁**（⇒ ⇒ ⇒ **已登记 `TODO-336`**）。
7. **`EquipmentStatus='D'` 与「已作废设备不可再编辑」的既有约束**是否打架（Task 8 风险）⇒ 本批只做 FSM 侧 ⇒ 若真库有约束 ⇒ 待查。
8. ~~**`/report/generate` 的 `EQUIPMENT_LIST` 现有调用方**（Task 5 风险）~~ ⇒ ⇒ ⇒ **2026-12-18 实测**：`pcs-frontend/src` + `pcs-backend/scripts` grep `EQUIPMENT_LIST` ⇒ **零命中** ⇒ ⇒ ⇒ 风险**不成立** ⇒ ⇒ ⇒ 只改后端即可。
9. **`TODO-312`（前端发布向导）在批 3** ⇒ 本批发布端点**没有前端入口** ⇒ 严闸落地后**前端暂时发不出去**（只能 curl）⇒ 批 3 补。
10. **`TODO-147`（pgvector 维度）与 `TODO-307`（M8 之外的余项）** ⇒ 仍开着 ⇒ 不在本批。
11. **批 1 的默认车道曾红 1 条**（`test_observed_p99_under_500ms[SIGN]` ⇒ p99 3637ms > 500ms）⇒ 单跑绿 ⇒ **负载型 flake** ⇒ 本批的车道结论**必须写 skip 数 + 是否复跑** ⇒ 别把它当「稳定的绿」。
12. **AI 端点的可观测契约变了**（Task 11）—— 「已认证 + **无项目上下文**」从 **501** 变成 **403** ⇒ ⇒ ⇒ 这是**对外可见的**行为变更（虽然**前端零调用方** · 只有生成的类型里有这 5 条路径 ⇒ ⇒ ⇒ 实际影响面 = 外部脚本 / 联调方）⇒ ⇒ ⇒ **需在台账登记**，并确认「**先 503（出口）后 403（角色）**」这个闸序是人要的。
13. **计划漏了一处工厂，已补**（Task 0 实测 · 2026-12-18）—— `scripts/seed_project_templates.py:227` 的 `version_purpose="DRAFT"`（**矩阵侧**）⇒ ⇒ ⇒ 计划原先只列 2 处 ⇒ ⇒ ⇒ ⇒ 现为 **5 处**（NOTE §5.1）⇒ ⇒ ⇒ ⇒ **教训**：手抄「工厂清单」⇒ ⇒ ⇒ **必扫全仓**（`grep -rn 'version_purpose="' app/ scripts/`）⇒ ⇒ ⇒ ⇒ **漏改 = 假绿**。
14. **报告侧的 `DESIGN` 不在归一范围**（Task 0 实测）—— `tests/services/report/test_qr_signature.py:64/:85/:103/:120` 的 `version_purpose="DESIGN"` 是 `build_qr_payload` 的**自由文本**（报告二维码载荷）⇒ ⇒ ⇒ **不是版本目的**⇒ ⇒ ⇒ **不许顺手改**（越界）⇒ ⇒ ⇒ 已在 NOTE §5.4 登记。
15. **「设备一览表只有发布端点一条路」对**报告定义执行路径**不严格成立**（Task 5 实测）—— `report-builder` 的 execute ⇒ `report_service.store_rendered`（**不是** `generate`）⇒ ⇒ ⇒ 它能产出设备一览表形态的**自定义报表**（标题 `CUSTOM_*` · 带「非发布件」水印）⇒ ⇒ ⇒ 本批**不拦**它（它**不是发布件**）⇒ ⇒ ⇒ 但那句话对它**不成立** ⇒ ⇒ ⇒ **是否要拦 ⇒ 待裁**（拦 ⇒ 自定义报表里就不能引用设备表做数据源；不拦 ⇒ 「一条路」的说法要改成「**普通报表生成**只有发布端点一条路」）。
16. ~~**每个项目都得有 `(EQUIP_LIST, ISSUED_FOR_USE)` 签发绑定**~~ —— ✅ **已补**（2026-12-18 · Task 6 收尾）—— 裁决明写「无矩阵绑定 ⇒ 明确报错」⇒ ⇒ ⇒ **没绑 ⇒ 发布 409** ⇒ ⇒ ⇒ ⇒ **存量项目全部发不出去** ⇒ ⇒ ⇒ ⇒ **两条路都补上了**：
    - **新项目** ⇒ `app/api/v1/projects.py::create_project` **同批**建绑定（与 `ensure_default_record_matrix` 同一个事务）⇒ ⇒ ⇒ 用例 `tests/api/v1/test_project_creation.py::test_create_project_binds_equip_list_issuance_matrix`（断言绑定落在**新表** `project_issuance_matrix_bindings` · 维度 `(EQUIP_LIST, ISSUED_FOR_USE)` · 两步签 `DESIGNER → APPROVER`）。
    - **存量项目** ⇒ 新脚本 `pcs-backend/scripts/seed_equip_list_issuance_matrix.py`（`--project` / `--all` / `--dry-run` · **幂等且不覆盖人工配置** · 口令只走 `DATABASE_URL`）⇒ ⇒ ⇒ 部署条目 = `docs/deploy-prerequisites.md` §⑧。
17. **`confirm-recalc` 的扫描是**全局**的**（Task 7 落地时核出 · 2026-12-18）—— `app/api/v1/change_impact.py:333` 调 `engine.scan_stale()` **不传 `project_id`** ⇒ ⇒ ⇒ 一个有权访问**记录 X** 的用户会**连带**把**别的项目**的陈旧记录标 STALE ⇒ ⇒ ⇒ **既有**行为（此前扫 1 张表）⇒ ⇒ ⇒ Task 7 把它**放大到 9 张表** ⇒ ⇒ ⇒ **不是本批引入的** ⇒ ⇒ ⇒ `scan_stale(project_id=…)` **参数本来就存在** ⇒ ⇒ ⇒ 收窄是一行改动 ⇒ ⇒ ⇒ **但会改既有行为 ⇒ 待人裁** ⇒ ⇒ ⇒ **已登记 `TODO-338`** ⇒ ⇒ ⇒ 批 2 **不代裁**。
    ⇒ ⇒ ⇒ dev 环境**实测**：seed 跑过 ⇒ `E2E-0001` 绑定从「将新建」变「已有」（幂等复跑无害）。
18. **「已批准 ⇒ 再发布 ⇒ 建一张**新**交付物**（新编号）」（Task 6 实测）** —— 既有闸 `DELIVERABLE_NOT_REISSUABLE`（终态不再签发）⇒ ⇒ ⇒ 设备台账变了要再发 ⇒ 只能**新建一张单** ⇒ ⇒ ⇒ 语义正确（新的对外文件）⇒ ⇒ ⇒ **但用户会看到两张单** ⇒ ⇒ ⇒ **是否要「同单出新 rev」⇒ 待裁**（要 ⇒ 得改既有闸 ⇒ ⇒ ⇒ 那是**契约变更** ⇒ ⇒ ⇒ 另立 TODO）。
19. **段 B（产出时刻）的闸位是自裁**（Task 6 实测）—— 段 B **只核内容闸**（不核窗口年龄 / 窗口开着）⇒ ⇒ ⇒ 理由：段 B 离段 A 已经过去（人要签名）⇒ ⇒ ⇒ 窗口年龄**必然超限** ⇒ ⇒ ⇒ 再核窗口就**永远发不出去** ⇒ ⇒ ⇒ ⚠️ **但「段 A 声明接受窗口」这件事在段 B 不再被复核** ⇒ ⇒ ⇒ 若项目在签名期间**又**新增了未签审设备 ⇒ ⇒ ⇒ 段 B 的**内容闸**会拦（严）⇒ ⇒ ⇒ 但「窗口超龄」不再拦 ⇒ ⇒ ⇒ ⇒ **是否要在段 B 核「自段 A 起设备台账有没有变」⇒ 待裁**。
