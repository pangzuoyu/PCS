# 批 H —— 批 G 残余收口（TODO-252 / 253 / 255① / 257）

- 日期：2026-12-07 · 批次 H · **不 push**（等授权）
- 起点：批 G 闭 TODO-254 后我列的 4 条残余
- 验收：四条残余里**工程上可解的三条**落地 + 第四条产出**决策就绪的对照表**

---

## 零、先量后动（**三条 TODO 的性质被实测推翻**）

| 预设 | 实测 |
|---|---|
| TODO-255/256/257 是「产品裁决 · 无规格可依」 | **错**：PCS 自己有 `spec/版本与版次管理增补规格说明书.md`（SUP-004 **V1.1** · 2026-08-28）⇒ Alpha/数字/复合/AS-BUILT/VOID/Info **规格早已写死** ⇒ ⇒ ⇒ 三条是「**规格已定 · 实现债**」 |
| `version_purpose` 词表要新建 | **已实现**：`VersionPurpose` **13 值**与 SUP-004 §3.3.10.8 **逐条对齐**（含 `VOID`）⇒ 缺的是**产出者**，不是词表 |
| 项目级版本序列配置没实现 | **半残桩**：`projects.version_sequence_skip_alpha_versions` + `_allowed_purposes`（**旧词表** DRAFT/PUBLISHED/CHANGE_NOTICE）⇒ **从不被读**（死配置）⇒ SUP-004 §3.5 的 8 个配置项一个没有 |
| 交付物创建路径多样 | **只有 1 条**：`ChangeNoticeService.create_change_notice` ⇒ 交付物目前只以**变更单**形态存在 |
| REF-STD-038 全文未知 | **已抽全文**（`/mnt/win_d/.../REF-STD-0038….docx`）⇒ 条款可逐条对照 |

⇒ ⇒ ⇒ **本批的定位变了**：不是「替产品做决定」，是「**把规格已定的部分做掉** + **把剩下的差距量化**」。

---

## 一、H1 · TODO-252：`issue` 拒绝从 APPROVED / OBSOLETE 签发

- **洞**：`issue` 的幂等闸只问「有没有同 `version_purpose` 的版本」⇒ 换个目的即绕过 ⇒
  `create_version_row` **无条件**写 `sign_status = PENDING` ⇒ **已批准/已作废的交付物被降回「签署中」**
  ⇒ 而记录早已被 `close_on_approved` 关成 `CHECKED` ⇒ **单与记录对不上**
- **修法**（TODO-252 自己登记的建议 ①）：`issue` 前置闸加「状态 ∈ {DRAFT, PENDING}」
  ⇒ **APPROVED / OBSOLETE 拒绝**（新 409 码 `DELIVERABLE_NOT_REISSUABLE`）
- ⚠️ **闸放在幂等探针之后** ⇒ 同目的重复签发仍返回**原码** `DELIVERABLE_ALREADY_ISSUED`
  ⇒ ⇒ ⇒ **既有契约零变化**
- ⚠️ **PENDING 仍放行**：既有测试 `test_second_purpose_gets_rev_two` 明写「不同版本目的是不同版本
  ⇒ rev 递增」⇒ PENDING 下再签发是**既定语义**，不是洞
- **取舍（必须让用户知道）**：本闸会让「**已批准 → 再签发另一个版本目的**」返回 409
  ⇒ ⇒ ⇒ 若产品要这个流 ⇒ 必须**连带重开绑定记录**（否则单与记录对不上）⇒ ⇒ ⇒ 另立 TODO
- **测**：service 2 例（APPROVED 拒 / OBSOLETE 拒）· API 1 例（409 + code）· 反向 1 例（退回后 DRAFT 仍可再签发）

## 二、H2 · TODO-253：`close_on_approved` 的记录行改**持锁读**

- **洞**：批 E 把「作废 vs 签署」在**交付物行**上互斥了 ⇒ 但 `close_on_approved` 读**记录行不加锁**
  ⇒ ⇒ ⇒ 记录状态闸读**陈旧行**（identity map · bug-2122 的 C-1 形态）⇒ ⇒ ⇒ **可能复活已作废的记录**
- **修法**：
  1. 记录行读改走**持锁读**（`apply_row_lock` ⇒ `with_for_update` + `populate_existing`）
  2. 抽出共用 builder（`app/api/v1/records_actions.py::_locked_select` 现居 API 层 ⇒ **service 不得 import api**）
     ⇒ 落 `app/db/locking.py`（**零 `app.*` import** ⇒ 不新增分层边；`app.db` 不在 `LAYERS` 里 ⇒ 不触分层棘轮）
  3. **绑定按 `(record_type, record_id)` 排序**再逐条加锁 ⇒ 防两条变更单以**不同顺序**锁同一批记录 ⇒ 死锁
- **ADR-0053 更新**（明写本路径未合规的那条限制 ⇒ 改成「已合规」+ 新锁边 **D → V → 记录行** + 无环证明）
- **无环证明**：新边 = `D → V → 记录行`；既有边 = `记录行 → Seq`（records_actions 建变更单）·
  `D → Seq`；**没有** `Seq → D` ⇒ 无环
- **测**：陈旧读用例（预读记录进 identity map → 另一 session 改成 OBSOLETE 并提交 ⇒ 必须 409 而不是复活成 CHECKED）
  + 排序确定性用例 + 锁点棘轮登记

## 三、H3 · TODO-255①：`current_rev` 词表订正（**把「骗人的词表」改成真的**）

- **现状**：ORM 列注释 + API 字段描述都写着「A/B/0/1/AS-BUILT/X」⇒ **实际只可能落到 `'0'`（草稿位）
  与 `'1'/'2'/…`（数字 rev）** ⇒ ⇒ ⇒ **契约在骗人**
- **修法**：列注释 / `Field(description=…)` / `_next_rev` docstring 三处改成**实际词表**
  ⇒ ⚠️ **契约变化** ⇒ 滚 `openapi-baseline.json` + 前端重生成类型
- **不做**：补字母版产出者（= 实现 SUP-004 §3.1/§3.2 整套序列器 ⇒ 改动大 ⇒ 另批）

## 四、H4 · TODO-257：REF-STD-038 ↔ SUP-004 ↔ PCS 实现 **三方对照表**

- 产出 `docs/revision-sequence-gap-analysis.md`（分析文档，不是决策 ⇒ 不进 `docs/adr/`）
- 每行：REF-STD-038 条款 → SUP-004 条款 → PCS 现状 → 差距 → 建议（做 / 不做 / 待裁决）
- **把 TODO-255/256/257 从「产品裁决」改写为「规格已定 · 实现债 · 建议拆批」**
  ⇒ ⇒ ⇒ **产品的裁决点被压缩到最少**（真要裁的只剩「做不做 / 什么时候做」）

## 五、闸门与车道（逐条列名 · 跑没跑 + 多少 passed）

默认（内存 SQLite）· `pcs_test` · PG · E2E · 视觉 · 前端 typecheck/lint/test ·
ruff · SAST · payload coverage · gate_08 · migration idempotency · docs+台账闸 ·
module deps · alert rules · image scan · 三库 `alembic check`（**各独立进程** + 直查库）

## 六、尚未解决的问题

见批末报告（本文件随批末更新）
