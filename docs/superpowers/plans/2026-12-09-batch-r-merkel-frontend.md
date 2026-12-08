# 批 R —— merkel 端点**接前端**（独立新页面 + 契约补 `atmosphere_source`）

**日期**：2026-12-09 · **台账**：TODO-270（批 P 登记）· **裁决**：用户 2026-12-08 = **独立新页面** + **契约补 `atmosphere_source`**

---

## 1. 背景

批 N 给了 `POST /api/v1/cool-tower/merkel`（`§3.2.4.1` P6-CT-001 Chebyshev 4 点法），
响应带 `atmosphere_pa`（Pa）⇒ **「这次算的是哪个基准」用户看不见**（源 ∈ `PROJECT_BEDD` / `STANDARD`
两个值混在一起 ⇒ 前端无法区分）；且前端**无**冷却塔计算页 ⇒ 端点**无调用方**。

`app/services/atmosphere.py::resolve_atmosphere_basis(db, project_id)` **现成**返回 `(pa, source)`
⇒ 契约补一个字段即可（**零迁移**、**零写路径改动**）。

## 2. 裁决（2 条）

| # | 内容 |
|---|---|
| R-1 | **独立新页面**（不是并进别页）⇒ 路由 `/cool-tower/merkel` + 菜单「工艺计算」组 |
| R-2 | **契约补 `atmosphere_source`**（`MerkelResponse`）⇒ 响应形状变更 ⇒ baseline + 前端类型全滚 |

⚠️ **基准取服务端**（与批 Q 的 Q-2 同一口径）：**请求体不含气压字段** ⇒ 客户端无法伪造基准。

## 3. 落地清单

### 后端

| # | 内容 |
|---|---|
| R-3 | `app/api/v1/cool_tower.py::calculate_merkel` ⇒ 改用 `resolve_atmosphere_basis(db, req.project_id)` |
| R-4 | `app/schemas/cool_tower.py` ⇒ `MerkelResponse` 补 `atmosphere_source: str` |
| R-5 | 契约滚：`docs/openapi.json` + `docs/openapi-baseline.json` + 前端 `openapi.snapshot.json` + `src/types/api.d.ts` |
| R-6 | 测试 `tests/api/v1/test_cool_tower_merkel_api.py`（**9 例**）⇒ **必须用 `strict_client` + `grant_project`**（`client` fixture 把守卫 mock 成永远 True ⇒ 守卫测试**恒绿**）⇒ **无权 ⇒ 404** · BEDD/STANDARD 各一例 |

### 前端

| # | 内容 |
|---|---|
| R-7 | `src/api/coolTower.ts`（新）· `src/pages/cool_tower/MerkelPage.tsx`（新 · 照 `SaturationWaterContentPage` 模式）|
| R-8 | 接线：`src/App.tsx` 路由 · `src/pages/routeWrappers.tsx::MerkelRoute` · `src/layouts/MainLayout.tsx` 菜单 |
| R-9 | 类型**只能** `export type … = components['schemas'][…]`（`src/types/cool_tower.ts`）⚠️ **手写 `interface` 会撞 `SAME_NAME_BASELINE` 棘轮** |
| R-10 | MSW `src/mocks/handlers.ts` ⇒ POST handler 进 `devOnlyMockHandlers` ⇒ **同步改 `tests/mocks/handlers.test.ts` 的精确等式清单** + 加 ajv POST 形状校验 |
| R-11 | 测试 `tests/pages/cool_tower/MerkelPage.test.tsx`（**8 例**）|
| R-12 | 手册 `docs/manual/user-guide.md` §3.10 路由行 + **§3.10.2**（+ `<a id="route-/cool-tower/merkel"></a>` 锚点 ⇒ `check_route_doc_coverage.py` 要）|

### 页面的两条硬口径

1. **项目必填** —— `MerkelRequest.project_id` 在契约里是 `required` ⇒ 它既做**访问守卫**又是**基准来源**
   ⇒ ⇒ ⇒ **没选项目 ⇒ 报错且不发请求**（不发 422 白跑一趟）。
2. **Pa → kPa** —— 响应是 Pa ⇒ 页面换算成 kPa 显示（与物流列表页「基准 (kPa)」列同口径）。

## 4. 验收（每条都要「跑没跑 + 多少 passed」）

- 后端 5 车道（默认 / pcs_test / PG / E2E / 视觉）· **PG 与 E2E 互斥 ⇒ 顺序跑**。
- 闸门：`check_docs_complete.sh`（含台账闸）· `check_sast.py` · `scan_image_vulns.py` ·
  `check_alert_rules.sh` · `check_openapi_payload_coverage.py`。
- 前端：`npm run typecheck` / `npm run lint` / `npm run test` + **浏览器回归**（登录 200 · dashboard ·
  新页可达 · 控制台无 error · 无 404）。
- **变异自证 6 处**（见 QA 报告）⇒ 全部实测变红后还原复绿。

## 5. 遗留

- ⚠️ **`merkel_integral` 仍无落库路径**（页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填**）
  ⇒ ⇒ ⇒ **另开 `TODO-271`**（产品语义裁决 ⇒ 须先写计划 + 用户批准）。
- TODO-128 全量守卫 ⇒ **批 S1 / S2+**。
- **push 需另行授权**（本批 commit 停在本地）。
