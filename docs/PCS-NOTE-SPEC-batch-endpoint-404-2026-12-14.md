# PCS-NOTE — 批量端点族「跨项目 / 不存在」条目 **整体改 404** 的 SPEC 修订登记（2026-12-14 · 裁决实施批 A）

> **日期**: 2026-12-14
> **触发**: `TODOS.md` **TODO-294**（批量端点族的跨项目条目按 207/200 返回 ⇒ 与单对象端点口径不一致）
> · 裁决 `docs/ce-decisions/2026-12-14-open-item-rulings.md`（**人裁** 2026-12-14 §5）
> · 实施计划 `docs/superpowers/plans/2026-12-14-ruling-implementation-batch1.md` Task 4
> **代码载体**: `pcs-backend/app/api/v1/stream_batch.py` · `pcs-backend/app/api/v1/equip_list.py` ·
> `pcs-backend/app/services/stream_batch_service.py` · `pcs-backend/app/services/equip_list/persist_service.py`
> **影响范围**: 两个批量端点 + 单对象 sync 端点 + 前端 `streamApi.batchSubmitForReview`
> **状态**: 已落代码并测试

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

批量端点族此前「批次里有跨项目 / 不存在的条目」时仍回 **2xx**（207 / 200）
⇒ ⇒ ⇒ 「无权」与「不存在」之间留着**枚举缝** ⇒ ⇒ ⇒ 改为 **404**
（**响应体不变** ⇒ 仍是批次结果）⇒ ⇒ ⇒ 与**单对象端点同一条规则**。

---

## 1. 改了什么

| 端点 | 改前 | 改后 |
|---|---|---|
| `POST /streams/batch-submit` | 恒 **207** | 有「不存在 / 跨项目」条目 ⇒ **404**（体仍是 `{batch_id,total,succeeded[],failed[],dry_run}`）|
| `POST /equipment-list/bulk-sync` | 恒 **200** | 同上（体仍是 `{succeeded[],failed[]}`）|
| `POST /equipment-list/{id}/sync`（单对象）| 源记录不存在 ⇒ 兜底 **500** | **404**（与「跨项目」**逐字同形**）|

⚠️ **失败项的码与文案也归一**（此前跨项目那项写的是「无权同步项目 {project_id} 的设备」
⇒ **直接泄漏 project_id**）：

| 端点族 | 失败码 | 文案 |
|---|---|---|
| 物流批量 | `reason=SIM_STREAM_NOT_FOUND` | `物流 {id} 不存在` |
| 设备批量 | `error_code=SOURCE_RECORD_NOT_FOUND` | `Source record not found: {id}` |

⚠️ **失败清单按请求顺序排列** ⇒ ⇒ ⇒ 顺序**不携带**信息（否则「跨项目项恒排在前面」
就成了一条枚举信道）。

---

## 2. 为什么

- **枚举向量**：跨项目条目与「真不存在」条目必须**逐字同形**（同码 + 同文案 + 同顺序位）
  ⇒ ⇒ ⇒ 否则攻击者拿一批 id 试探即可判定**哪些 id 真实存在**。
- **口径归一**：单对象端点一直是 404 ⇒ ⇒ ⇒ 批量端点回 2xx ⇒ **两层口径相反**
  ⇒ ⇒ ⇒ 族内两条规则 ⇒ 迟早有人照着错的那条写。
- **代价（人裁已知账）**：部分成功的批次也回 404 ⇒ ⇒ ⇒ 客户端**从状态码**看不出
  「部分成功」⇒ ⇒ ⇒ 前端改为**从响应体**读清单。

---

## 3. 前端怎么改

⚠️ **axios 默认只收 2xx** ⇒ ⇒ ⇒ 404 会抛异常 ⇒ ⇒ ⇒ **失败清单整份丢失**
⇒ ⇒ ⇒ 用户看不到「哪几条没成」⇒ ⇒ ⇒ 重试入口也就没了。

⇒ ⇒ ⇒ `streamApi.batchSubmitForReview` 显式收 **207 与 404**
（`validateStatus`）+ **形状守卫**（响应体必须是批次结果，否则按错误信封抛）。

---

## 4. 同步更新的文档点（评审 Important · I-2）

| 位置 | 改前 | 改后 |
|---|---|---|
| `CLAUDE.md`（物流面项目守卫段）| 批量端点 ⇒ 207 | 批量端点 ⇒ 404（体不变）|
| `docs/PCS-UI-SPEC.md` §7.7.1 | 「响应 207」 | 「**整体状态码 404**（体不变）」+ V2.30 修订行 |
| `docs/solutions/testing-issues/audit-tool-blind-spot-service-layer-guard.md` | 批量端点 = 失败项（207 / 200）| 批量端点 = 失败项（**404**）|
| `pcs-backend/tests/api/v1/test_guard_matrix_s2.py` docstring | 「bulk-sync ⇒ 200」| 「bulk-sync ⇒ 404」|

---

## 5. 契约

- OpenAPI 响应码集合：`batch-submit` = `['207','403','404','422']` ·
  `bulk-sync` = `['200','404','422']` ⇒ ⇒ ⇒ **两个码都列了**（动态状态码在 OpenAPI 里
  只能同时登记）⇒ ⇒ ⇒ 契约生成的前端类型**拿得到 404**。
- ⚠️ **404 的响应体在 OpenAPI 里没有 content schema**（两个端点都是）⇒ ⇒ ⇒
  前端只能运行时做形状检查（已做）⇒ ⇒ ⇒ **已知缺口**（契约登记 · 评审 Minor）。
