# TODO-271 —— `merkel_integral` 的落库口径（**须用户裁决**）

> **状态**：计划已写 · **未获批准** ⇒ ⇒ ⇒ **不得改实现**。
> **来源**：2026-12-09 · 批 R 关闭 TODO-270 时的范围外残留。

## 一句话

`cooling_tower_results.merkel_integral` 这一列**仍是客户端手填** ⇒ ⇒ ⇒
与批 Q「落库行钉死基准（`atmosphere_pa` 服务端算 · 客户端传值忽略）」的口径**不一致**。

## 现状（实测 · 2026-12-09）

| 事实 | 位置 |
|---|---|
| `POST /cool-tower/merkel` **只算不落库** ⇒ 返回 `kav_l` / `atmosphere_pa` / `atmosphere_source` / `formula_ref` | `app/api/v1/cool_tower.py:232` |
| `cooling_tower_results.merkel_integral`（`Float` · nullable）**由客户端提交** | `app/models/calc.py:1040` |
| `cooling_tower_results.atmosphere_pa`（批 Q 钉死 · 服务端写） | `app/models/calc.py:1032` |
| `cooling_tower_results` **没有** `atmosphere_source` 列（只有 `psychro_results.atmosphere_pa`，同样没有 source） | 同上 |
| 落库请求体 `CoolingTowerResultCreateRequest` **平铺** `merkel_integral` ⇒ 客户端传啥就存啥 | `app/schemas/cool_tower.py:293` |

⚠️ **关键障碍**：结果行**没有存 merkel 的入参**（`t1_c` / `t2_c` / `ia_kj_kg` / `l_g_ratio`）
⇒ ⇒ ⇒ **服务端现在算不出 `merkel_integral`** ⇒ ⇒ ⇒ 「服务端钉死」必须先解决
「入参存哪」。

## 三个裁决点（**都要用户拍**）

### D1 —— 落库形态（**最关键**）

| 选项 | 内容 | 代价 |
|---|---|---|
| **A（推荐）** | **新增 4 列**（`merkel_t1_c` / `merkel_t2_c` / `merkel_ia_kj_kg` / `merkel_l_g_ratio`）+ 服务端算 `merkel_integral`（客户端传值忽略）| 迁移 + ORM + 契约 + 前端类型 + 回填脚本 |
| B | 入参塞进**现有** `input_json`（不新增列）+ 服务端从中读 | 不改 schema，但 `input_json` **没有列级约束** ⇒ 键名写错 ⇒ 静默算不出 ⇒ **漂移盲区** |
| C | **不落库**（保持手填）⇒ 只补 `formula_ref` / `atmosphere_source` 之类的**溯源**字段 | 最小，但**口径不一致**仍在 ⇒ TODO-271 只算「降级闭」 |

### D2 —— 手填路径怎么处置

- **甲（推荐，与 D1-A 同批）**：**禁用手填** —— 请求体**不再收** `merkel_integral`
  ⇒ 服务端算 ⇒ 客户端传了也**忽略**（照批 Q 的 `atmosphere_pa` 先例）。
- **乙**：**先算后填** —— 前端必须先调 `POST /cool-tower/merkel` 拿到 `kav_l` 再提交
  ⇒ 服务端**校验**提交值与重算值一致（不一致 ⇒ 409）。
  ⇒ 代价：前端多一次往返 + 服务端要重算（**必须有入参** ⇒ 依赖 D1）。
- **丙**：**两者都留**（手填 + 服务端重算并存）⇒ ⇒ ⇒ 冲突时以谁为准？⇒ **不建议**。

### D3 —— 要不要连 `atmosphere_source` 一起落

- 现状：两张表都只有 `atmosphere_pa`，**没有** source ⇒ ⇒ ⇒
  「这行算的是项目 BEDD 还是标准回落」**落库后不可见**（只在计算响应里可见）。
- **甲（推荐）**：**一起落** —— 两张表各加 `atmosphere_source`（`String(16)`）⇒
  与「行自带基准」的意图一致（批 Q 只钉了值、没钉来源 ⇒ 那是**半截**口径）。
- **乙**：**不落** ⇒ 保持现状 ⇒ 审计时看不到基准来源。

## 若批准（D1-A + D2-甲 + D3-甲）—— 实施计划

1. **迁移** `alembic/versions/p10_0xx_merkel_inputs.py`：`cooling_tower_results`
   加 4 列（Float · nullable）+ `atmosphere_source`（String(16) · nullable）；
   `psychro_results` 加 `atmosphere_source`。
   ⚠️ **迁移与 ORM 必须同批改**（漂移盲区 · bug-137）。
2. **ORM**：`app/models/calc.py::CoolingTowerResult` + `PsychroResult` 同步加列。
3. **服务端钉死**：`app/services/cool_tower/cool_tower_persist_service.py::save_cool_tower_result`
   ⇒ 若 4 个入参**齐了** ⇒ 调 `calc_merkel_kav_l` 算 `merkel_integral`
   ⇒ 同时写 `atmosphere_pa` + `atmosphere_source`
   （**沿用**批 Q 的 `resolve_atmosphere_basis`）⇒ ⇒ ⇒ 客户端传值**一律忽略**。
4. **契约**：请求体**去掉** `merkel_integral` ⇒ 响应保留 ⇒ 滚
   `docs/openapi.json` + `docs/openapi-baseline.json` + 前端 `openapi.snapshot.json` / `api.d.ts`。
5. **回填**：`scripts/backfill_cooling_tower_merkel.py` ⇒ **只填 NULL** ⇒
   幂等 ⇒ 列入 `docs/deploy-prerequisites.md` ⇒ ⚠️ 入参不全的行**填不了**
   ⇒ 只能留 NULL ⇒ **要能说清「填不了」的比例**。
6. **前端**：`MerkelPage` 加「存为结果」⇒ 先算 ⇒ 带上 4 个入参提交 ⇒
   结果页 `merkel_integral` 变**只读**（服务端给）。
7. **测试**：后端（入参齐 ⇒ 值与手算一致 · 客户端传值被忽略 · 入参缺 ⇒ NULL ·
   `atmosphere_source` 两个来源各一例 · 回填脚本幂等）· 前端（页面 8 例 → 加「保存」一例）。
8. **闸门**：5 条车道 + 8 条闸门 + 变异自证 ⇒ QA 报告 ⇒ 闭 TODO-271。

## 验收口径

- `merkel_integral` 在**库里**的值 = 服务端重算值（客户端传值**不能**改它）。
- 每一行**自带** `atmosphere_pa` **和** `atmosphere_source` ⇒ 事后审计能答
  「这行算的是哪个基准」。
- 单测：客户端传 `merkel_integral=999` ⇒ 库里**不是** 999。

## 尚未解决的问题

1. **D1 / D2 / D3 都要用户拍** ⇒ ⇒ ⇒ 未拍之前**不动实现**。
2. **入参不全的历史行** ⇒ 回填脚本填不了 ⇒ 留 NULL ⇒ 「比例多少」要**实测**才知道。
3. **PATCH 路径**（`PATCH /cool-tower/results/{id}` 改 `merkel_integral`）——
   与批 Q 的 PATCH 重钉规则同形 ⇒ 需**同批**决定（我取「改了入参 ⇒ 重算；没改 ⇒ 不动」）。
4. **前端 `MerkelPage` 的「保存」**需要项目作用域 + 位号 ⇒ 与现有结果页的保存流程
   是否共用一套？⇒ **待看**。
