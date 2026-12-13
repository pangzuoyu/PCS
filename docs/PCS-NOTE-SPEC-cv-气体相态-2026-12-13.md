# PCS-NOTE — `cv/calculate` **支持气体相态**的 **SPEC 修订登记**（2026-12-13 · 清理计划 §1.4）

> **日期**: 2026-12-13（清理计划批 1 · §1.4）
> **触发**: `TODOS.md` TODO-274（重新框成**缺陷修复** · 工程评审裁决 **D8-A**）·
> `docs/superpowers/plans/2026-12-12-todos-cleanup-plan.md` §1.4
> **代码载体**: `pcs-backend/app/schemas/cv.py`（`CvCalculateRequest`）·
> `pcs-backend/app/services/cv/cv_phase_rules.py`（**新** · 按相态的必填参数表）·
> `pcs-backend/app/api/v1/cv.py`（端点级校验）· `pcs-backend/app/services/cv/cv_engine.py`
> **前端载体**: `pcs-frontend/src/pages/cv/CvComputePage.tsx` · `pcs-frontend/src/mocks/handlers.ts`
> **影响范围**: `POST /api/v1/cv/calculate` 的**请求体**（`Q_m3h` 由**必填**改可选 · 新增 `Q_Nm3h`）
> 与**响应体**（新增 `approximation_note`）⇒ ⇒ ⇒ **契约破坏性变更**（前端须同批上线）
> **状态**: 已落代码并测试（批 1 · §1.4）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。

---

## 0. 一句话

**引擎早就实现了气相公式**（`_compute_Cv_gas` · `cv_engine.py`）⇒ 但**契约里只有
`Q_m3h`**（液体实流量）⇒ ⇒ ⇒ **GAS / TWO_PHASE 经 API 恒 422** ⇒ ⇒ ⇒
本次把**气相字段**补进契约 ⇒ ⇒ ⇒ **气相相态可用**（`TWO_PHASE` 走**同一条气相分支**
⇒ 结果是**近似值** ⇒ 响应里**必须标注**）。

---

## 1. 契约改了什么

| 字段 | 改前 | 改后 |
|---|---|---|
| `Q_m3h` | **必填**（`required`） | **可选**（`float \| None = None`）⇒ ⇒ ⇒ **仅 LIQUID 路径必填** |
| `Q_Nm3h` | **不存在** | **新增**（`float \| None = None`）⇒ ⇒ ⇒ **GAS / TWO_PHASE 路径必填** |
| `approximation_note`（响应）| **不存在** | **新增**（`str \| None = None`）⇒ ⇒ ⇒ **仅 TWO_PHASE 非空** |

⚠️ **相态必填参数**（`app/services/cv/cv_phase_rules.py`）：

| 相态 | 必填参数 |
|---|---|
| `LIQUID` | `Q_m3h` · `SG` · `dP_bar` |
| `GAS` | `Q_Nm3h` · `M` · `Z` · `gamma` · `dP_pa` |
| `TWO_PHASE` | `Q_Nm3h` · `M` · `Z` · `gamma` · `dP_pa`（**同气相分支**）|

⚠️ **缺参数 ⇒ 422 `CV_INVALID_INPUT`**（**不是** `VALIDATION_ERROR`）⇒ ⇒ ⇒
错误信封与既有 `cv/calculate` 用例**逐字一致**（`CV_INVALID_INPUT` 是 cv 族的约定码）。

⚠️ **为什么校验放在端点、不放在 Pydantic `model_validator`** ⇒ ⇒ ⇒ 放模型里会得到
`VALIDATION_ERROR` ⇒ ⇒ ⇒ **破坏**既有测试钉住的 `CV_INVALID_INPUT` ⇒ ⇒ ⇒
故采用「**契约层放宽 + 端点层按相态点名**」的两段式。

---

## 2. `TWO_PHASE` 的口径（**人裁点默认口径①**）

引擎的分流是「**LIQUID ⇒ 液体公式；其余（GAS / VAPOR / TWO_PHASE）⇒ 气相公式**」
（`cv_engine.py`「TwoPhase 详细法留 P6+」）⇒ ⇒ ⇒

- 本次**放开** `GAS` ⇒ ⇒ ⇒ **顺带**放开了 `TWO_PHASE` ⇒ ⇒ ⇒
- ⇒ ⇒ ⇒ `TWO_PHASE` 的结果**是近似值** ⇒ ⇒ ⇒ 响应里**必须**带 `approximation_note`
  ⇒ ⇒ ⇒ 前端**必须**显示它（否则用户把近似值当精确值用 ⇒ **静默降级**）。

⚠️ **本口径是「默认①」，不是终裁** ⇒ ⇒ ⇒ 清理计划的「尚未解决 10」仍开着
（`TWO_PHASE` 归属最终由人裁）。

---

## 3. 前端同步（**契约破坏性变更 ⇒ 前后端必须同批上线**）

`pcs-frontend/src/pages/cv/CvComputePage.tsx`：

- **GAS / TWO_PHASE 路径**发 `Q_Nm3h`（新增输入框）· **不发** `Q_m3h`；
- **LIQUID 路径**发 `Q_m3h` · **不发** `Q_Nm3h`；
- **TWO_PHASE 的表单**走**气相字段**（与后端同一分支 ⇒ 此前发液相字段 ⇒ 必 422）；
- 结果区新增**近似说明**（`approximation_note` ⇒ antd `Alert`）。

⚠️ **mock 同步**（`src/mocks/handlers.ts`）：`TWO_PHASE` 的 `isLiquid` 口径**改正**
（此前把 `TWO_PHASE` 当液相 ⇒ 与后端不一致 ⇒ 前端在 mock 下「能算」而真后端 422），
并按同一张必填表返回 422。

---

## 4. 错误文案（**只列不合格的参数**）

`cv_engine.py` 的两条报错过去把**全部参数**都列进「必须为正数」清单
⇒ ⇒ ⇒ 用户分不清是**哪个**坏了 ⇒ ⇒ ⇒ 本次改为**只列不合格的那些**：

```
_compute_Cv_gas 参数必须为正数：Q_Nm3h=0.0
```

---

## 5. 登记的**剩余失真**（**不在本批范围**）

- ⚠️ **`rho` 与 `SG` 的「二选一」口径** —— 契约里两者并存（`rho` 是 kg/m³ · `SG` 是 ρ/1000）
  ⇒ ⇒ ⇒ 后端实际只认 `SG`（`rho` 落库但不参与公式）⇒ ⇒ ⇒ 「二选一」的说法**不成立**
  ⇒ ⇒ ⇒ **本批不动**（改它要动公式口径 ⇒ 超出缺陷修复范围）。
- ⚠️ **`VAPOR` 相态** —— 引擎支持（分流里与 GAS 同支）⇒ 但**契约的 `fluid_phase`
  只有 3 值**（`LIQUID` / `GAS` / `TWO_PHASE`）⇒ ⇒ ⇒ 本批不动。
- ⚠️ **两相流详细法** —— 留 **P6+**（引擎注释原文）。
