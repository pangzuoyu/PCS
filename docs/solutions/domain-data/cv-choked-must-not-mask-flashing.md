---
module: pcs-backend 调节阀计算（`cv`）
date: 2026-12-28
problem_type: domain_data_integrity
component: cv_engine
severity: high
symptoms:
  - "`WS-CA-PR-028` 液体工况 `Pv=P1=105 bara`、`P2=37.6 bara`：`choked=true` 但 `flashing=false`，与 `flash_steam_rate_kg_s` 非零矛盾"
  - "液体阻塞流分支提前返回 `False, False`，导致空化/闪蒸判定被跳过"
root_cause: choked_early_return_skipped_cavitation_and_flashing_classification
resolution_type: code_and_test
related_components:
  - pcs-backend/app/services/cv/cv_engine.py
  - pcs-backend/tests/services/cv/test_cv_engine.py
  - pcs-frontend/src/types/cv.ts
tags: [cv, flashing, choked, iec-60534, masonelian, ws-ca-pr-028, bug]
fix_commit: 4e37a6fb
---

# 液体阻塞流不能提前返回 `flashing=False`

## 现象

对照 `sample/Process caculation from Worley/16.3 Standard Calculation/WS-CA-PR-028.xls`
液体工况：`P1=105 bara`、`P2=37.6 bara`、`Pv=105 bara`、`Cf=0.85`。
PCS 计算 `Cv≈141.12`、`choked=true`，但 `flashing=false`；
同时 Masonelian 闪蒸修正又给出非零 `flash_steam_rate_kg_s`，两处口径自相矛盾。

## 根因

`_compute_Cv_liquid` 在阻塞判定后写了：

```python
if choked:
    return Cv_calculated, True, False, False
```

⇒ ⇒ ⇒ 阻塞流与闪蒸不是互斥状态：`Pv/P1 >= 0.5` 的闪蒸判据与阻塞判据可同时成立。
提前返回把 `cavitation`/`flashing` 强制清成 `False`，后续闪蒸修正仍按 `Pv/P1`
判定 ⇒ ⇒ 同一结果里 `flashing` 与 `flash_steam_rate_kg_s` 对不上。

## 修法

移除提前返回，阻塞与非阻塞走同一套 `cavitation`/`flashing` 判定，返回真实
`choked` 值；新增 `WS-CA-PR-028` 工况回归测试断言
`choked is True`、`flashing is True`、`cavitation is False`。

## 相关口径差异

- **前端默认标准代码**：`DEFAULT_STANDARD_PROFILE_CODE` 曾为 `API-60534`，
  与后端 `IEC_60534`（C-07 裁决）不一致，同批一并修正。
- **Masonelian 样表 vs IEC 60534-2-1**：
  - 液相：样表 `Cf` 可近似映射为 PCS `FL`；`Cv` 仅因 Kv→Cv 常数
    （`1.16` vs `1.15628`）差约 `-0.29%`。
  - 气相：样表用 `kg/h`、`SG`、`Cf` 的 Masonelian 式，PCS 用 IEC 的
    `Nm³/h`、`M`、`Z`、`gamma`、`xT`。`Cf` **不能**直接当 `xT`；
    默认 `gamma=1.4`、`xT=0.7` 下与样表相差约 `-7%`。
  - 样表中间量 `DP/DPs/Cf²·DPs/0.5·Cf²·P1` 当前未由 PCS API 单独返回。
