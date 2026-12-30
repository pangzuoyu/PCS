---
module: pcs-backend Worley 16.3 对照服务（pipe / vessel / sep_equip / common / psychro / psv）
date: 2026-12-29
problem_type: domain_data_integrity
component: backend
severity: medium
symptoms:
  - "用户拿 PCS 结果和 Worley `WS-CA-PR-*.xls` 对照 ⇒ ⇒ ⇒ 数字对不上，却分不清是「PCS 算错」「XLS 算错」还是「两边口径/方法族不同」"
  - "XLS 同一单元格显示值与公式路径不一致（粗糙度 W 列 vs U 列、取整换算常数 113.2/625.3）⇒ ⇒ ⇒ 照显示值复现就永远差 0.02%"
  - "XLS 空模板行（001 Lines 2–5）与 #VALUE! / #DIV/0! 单元格被当成有效基准 ⇒ ⇒ ⇒ 测试对着垃圾值断言"
root_cause: reference_spreadsheet_scope_and_units_must_be_pinned_in_code_not_only_in_report
resolution_type: docs_and_coverage_fix
framework_version: n/a
related_components:
  - backend
  - docs
  - testing
tags:
  - worley
  - reconciliation
  - coverage-scope
  - reference-fixtures
  - unit-conversion
---

# 对账样例的「口径边界」必须固化进服务 docstring + fixture，不能只写在报告里

## 1. 现象

2026-12-28 的 Worley 16.3 逐项对比报告（`docs/reports/worley-standard-calculation-comparison-2026-12-28.md`）
完成后，001/003/005/006/010/011/014/018/024 九个样例仍存在三类问题：

1. **只对了一半**：核心公式有 reference 测试，但表格链/扩展字段缺口没有统一登记；
2. **口径差异被当成 bug**：层流阈值（XLS 2100 vs PCS 2000/2320/4000）、
   噪声限单位（m/s 速度限而非 dB）、设计裕量只作用摩擦项；
3. **XLS 自身缺陷/空模板**：001 Lines 2–5 无输入、E85/E87/E94 因 `OR(空串)`
   返回 `#VALUE!`、22" SCH10 ID > OD、粗糙度显示列与公式列不一致。

## 2. 固化方式（每个样例三件事）

### 2.1 服务 docstring 增「覆盖范围」段

固定三段：**已覆盖** / **未覆盖（out_of_scope）** / **算法族或常数差异**。
涉及文件：

- 001：`app/services/pipe/_line_sizing/line_sizing.py`
- 003：`app/services/pipe/two_phase_erosion.py`
- 005：`app/services/pipe/two_phase_sizing.py`
- 006：`app/services/common_service.py`
- 010：`app/services/vessel/two_phase_separator_sizing_service.py`
- 011：`app/services/sep_equip/three_phase_separator_service.py`
- 014：`app/services/pipe_net/surge_pressure.py`
- 018：`app/services/psychro/glycol_dehydration_service.py`
- 024：`app/services/psv/api2000_emergency_service.py`、
  `app/services/psv/api2000_normal_venting_service.py`

### 2.2 fixture 里保留证据链，不只留期望数字

- `tolerance_policy`：为何是 1e-6（同常数、同公式链）或 1e-3（XLS 内部常数不可恢复）。
- `root_cause_notes`：XLS 自身缺陷 / 取整常数 / 空模板 / 显示列不一致，逐条写处置
  （「按公式路径采用、不改源 xls」）。
- `out_of_scope`：无基准或表为空的部分登记成集合，测试断言集合不漂移。
- 关键「兼容器」：005 的 22" SCH80 旧表 ID=501.84 与新表 501.65 并存，
  测试显式守卫 `resolve_nps_pipe` 不被新表污染。

### 2.3 复现到锚点，但不改通用算法

- 001 梯度按 XLS E77 取整常数 113.2/625.3 单独计算，复用 `calc_pressure_drop`
  只取 f/Re/流态/confidence；不改 `calc_pressure_drop` 自身。
- 006 `flue_gas_mw_kg_per_kmol` 原地改为全烟气口径，另加燃烧产物三字段，
  不新增 DB 列；0.21 vs 0.20946、60°F vs 15°C 常数差保留并登记。
- 010 喷嘴 ID 原地按 XLS/量纲修正；`gas_vol_rate_mmscfd` 保留工况体积 legacy，
  新增 `gas_vol_rate_std_mmscfd` 标准体积字段。
- 018 DEG 只算有来源的通用子步，其余返回 `None + *_unavailable_reason`；
  酸性气 Wichert-Aziz / KCl / 塔盘填料不做。
- 024 normal/thermal 补全表，但按裁决 R4 不接 API；EMERGENCY/VACUUM 保持现状。

## 3. 教训

- **XLS 缓存值 ≠ 公式路径**：先取公式文本，再决定复现哪个；`data_only=False`
  的公式路径与 `data_only=True` 的缓存值不一致时，在 fixture 里写明选谁。
- **空模板不是基准**：只有部分线有输入时，把其余线登记成「空模板证据」，
  不硬造期望值。
- **口径差不是缺陷**：算法族差异、更保守的 PCS 选择（如 CSA 0.85）、
  全局常数历史选择，写进覆盖范围段比悄悄改成对账值更安全。

## 4. 参考

- 对账计划：`docs/reports/worley-standard-calculation-comparison-2026-12-28.md` §7–§8
- 典型 fixture：`pcs-backend/tests/services/pipe/fixtures/reference_c01_line_sizing.json`
- 典型测试：`pcs-backend/tests/services/pipe/test_reference_c01.py`
