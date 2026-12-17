# PCS-NOTE — VESSEL 的 `type_code` **固定为 `V`**（2026-12-17 · 裁决 A3-②）

> **日期**: 2026-12-17
> **触发**: `TODOS.md` **TODO-304**（SPEC 的 TypeCode 字典把容器写成 `D/V/T/R` 四码并列 ⇒ 与实现的单一 `V` 不一致）
> · 裁决 `docs/ce-decisions/2026-12-17-open-item-rulings.md` **A3-②**（**人裁** 2026-12-17）
> · 实施计划 `docs/superpowers/plans/2026-12-17-cleanup-batch1-implementation.md` Task 5
> **代码载体**: `pcs-backend/app/services/equip_list/type_code_map.py::MODULE_TYPE_CODE_MAP`
> **影响范围**: `equipment_list.type_code` · **零行为变化**（实现本来就取 `V`）
> **状态**: ✅ SPEC 修订**登记**完成（`spec/` 原件**未改** ⇒ 改法见 §4 ⇒ 留待 SPEC 修订批机械应用）

按 PCS 项目规则「字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以
OpenAPI 为准并登记 SPEC 修订」——本文即该登记。**不修改 `spec/` 下的工艺室原件。**

---

## 0. 一句话

SPEC 的 TypeCode 字典把「容器/塔」写成 **`D/V/T/R` 四个码并列**（D=？ V=？ T=？ R=？）
⇒ ⇒ ⇒ 而实现的映射表里 **VESSEL 只有一个码 `V`** ⇒ ⇒ ⇒ **裁决：固定 `V`**（容器组默认码）
⇒ ⇒ ⇒ **零行为变化**（代码不动）。

## 1. SPEC 原件说（**待改处 · 精确到行**）

| # | 文件 | 行 | 现在写的 |
|---|---|---|---|
| ① | `spec/PCS-DICT-005：Streams组成与物性子结构字典.md`（PCS-DICT-008 §1.1「按 TypeCode 定义」） | **384** | `D/V/T/R（容器/塔）` ⇒ 设计参数字段 `volume_m3, diameter_mm, length_mm, design_press_mpag, design_temp_c, operating_press_mpag, operating_temp_c, moc, corrosion_allowance_mm` |

⚠️ **D / V / T / R 四个字母在 SPEC 里没有定义**（哪个是立式、哪个是球罐、哪个是反应器
——**没有一处给出判据**）⇒ ⇒ ⇒ 这不是「实现少实现了三个码」，而是「**词表本身没定义**」。

## 2. 代码真值

```python
# app/services/equip_list/type_code_map.py
MODULE_TYPE_CODE_MAP = {
    "PUMP": "P", "VESSEL": "V", "HEAT": "E", "PSV": "PSV",
    "CV": "CV", "COOL_TOWER": "CT", "PSYCHRO": "X", "OPEN_CHANNEL": "OC",
}
```

⇒ ⇒ ⇒ `source_module="VESSEL"` ⇒ **一律** `type_code="V"`
⇒ ⇒ ⇒ 与 `equipment_type_codes` 的复合 FK
（`(equipment_type_project_id, type_code) → equipment_type_codes(project_id, type_code)`）
对得上 ⇒ ⇒ ⇒ 项目字典里只要有 `V` 码即可。

## 3. 差异原因（**为什么不能顺手改成「按容器型式」**）

- 「按容器型式给码」⇒ ⇒ ⇒ 需要**新增一个判据字段**（设备表现在**没有「型式」这一列**）
  ⇒ ⇒ ⇒ 那是**另一条待裁**（不在本裁决范围内）⇒ ⇒ ⇒ 本批**不做**。
- 「四个码都保留」⇒ ⇒ ⇒ 等于让**没人能说出差别**的四个码进同一个字典
  ⇒ ⇒ ⇒ 与 `TODO-288` 同族的「死词表」。

## 4. 生效范围 + **待改处的确切改法**（SPEC 修订批机械应用）

⚠️ **本批不改 `spec/` 原件**（计划 Global Constraints）⇒ ⇒ ⇒ 以下是**改法**：

| # | 改成 |
|---|---|
| ① | `D/V/T/R（容器/塔）` → **`V（容器/塔）`**（设计参数字段清单**逐字保留**） |

⇒ ⇒ ⇒ 届时 `PCS-DICT-005` 走**版本 bump**（版本历史行加一条，注明本 NOTE）。

## 5. 不许动的东西（**边界**）

- **`equipment_type_codes` 是项目级字典表**（`project_id` 可空 = 公司级默认）
  ⇒ ⇒ ⇒ 用户**可以自己建** `D` / `T` / `R` 码 ⇒ ⇒ ⇒ 本裁决**不禁用**它们
  ⇒ ⇒ ⇒ 只约束「**从 VESSEL 同步过来的设备**用哪个码」⇒ ⇒ ⇒ 实现层不动。
- **零行为变化**：代码、契约、数据库**全不动** ⇒ ⇒ ⇒ 不需要迁移。
- ⚠️ **不动 `SPEC-P7 §4.3` 的其余两处不一致** —— 那是 `TODO-301`（状态联动口径）的范围
  ⇒ ⇒ ⇒ **按 SPEC 改实现**（裁决 A3-①）⇒ ⇒ ⇒ 属**批 2**，不在本批。

## 6. 残留（登记 ⇒ 不在本批闭）

- `spec/PCS-DICT-005:384` 的**实际改字 + 版本 bump** ⇒ ⇒ ⇒ 属 **SPEC 修订批**
  ⇒ ⇒ ⇒ 「用哪个码」**已定**（`V`）⇒ ⇒ ⇒ 无歧义 ✓ ⇒ ⇒ ⇒ 台账 `TODO-304` 记为
  **部分闭**（口径闭 · 字面修订留批）。
