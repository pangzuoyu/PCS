# PCS BLOCKER-2 状态登记 — 示例加氢 XLS 提取

> ✅ **2026-10-05 关闭**：BLOCKER-2 的两项依赖均已解除 ——
> ① T6 catalyst_loading fixture → 该功能**取消不建**（用户裁决,
>    `docs/PCS-NOTE-catalyst_loading-取消-2026-10-05.md`）
> ② Sprint 4 综合能耗验收 ≤2% 无法判定 → 已由 T5 封版关闭，基准改为
>    **GB 30251-2024 附录A 独立重算**（不再依赖工艺室 2026-10-15 签署的 XLS），
>    见 `docs/PCS-SIGN-T5-2026-10-05.md`
> 本文档保留为历史记录。

- **编号**: PCS-NOTE-BLOCKER-2-2026-10-01
- **登记**: 2026-10-01 (P7 Sprint 2 BLOCKER-2 解锁尝试)
- **关联**: P7 Sprint 2 T5 (≤2% 综合能耗验收) + T6 (catalyst_loading fixture)
- **数据源**: `sample/SAMPLE-01_示例加氢装置计算 - 副本.xlsm` (260 万吨/年示例加氢)
- **对比源**: `sample/Cal-SAMPLE-02.xlsm` (340 万吨/年示例加氢)

---

## 一、BLOCKER-2 现状态：部分解锁

原 STATUS 登记：BLOCKER-2 = XLS 示例加氢未读 → 全部 deferred。

2026-10-01 提取后状态：

| Sprint 2 子任务 | XLS 数据 | 状态 |
|---|---|---|
| T1 utility_power_items | ✅ 电耗 sheet 19 行有效 | **可 fixture** |
| T2 utility_fuel_gas | ✅ 燃料消耗校核 sheet 设计/正常两工况 | **可 fixture** |
| T3 utility_heat_exchange | ✅ 汽耗 sheet 1.0MPa 蒸汽 13.69 t/h | **可 fixture** |
| T4 auxiliary_consumption | ✅ 辅助剂用量 sheet (MDEA/破乳剂/缓蚀剂/DMDS) | **可 fixture** |
| T5 综合能耗 ≤2% 验收 | ⚠️ 能耗 sheet 公式断（电 #REF!, 标准燃料 #VALUE!） | **需重算** |
| T6 catalyst_loading | ❌ 辅助剂用量 催化剂装填量字段空 | **待工艺室** |

---

## 二、XLS 公式断链问题

两 XLS 文件均存在相同公式 bug：

- **示例加氢**: 电 kWh/h 单位能耗 = #REF!（公式引用源失效），标准燃料 = #VALUE!
- **示例加氢**: 电 kWh/h = #REF!，含硫/含盐污水 = #REF!

**根因**: 公式跨 sheet 引用在 XLS 编辑过程中被破坏（手动 delete row 或 rename sheet 引发）。非工艺室故意。

**对策**: 不依赖 XLS 公式链。Python 独立读取原始消耗量（电耗/燃料/汽耗/水耗 sheet），按统一公式重算每项 MJ/t 原料 + 折标 kg 标油/t 原料。

---

## 三、单位体系映射（XLS MJ → PCS kg 标油）

| 能源 | XLS 单位 | XLS 系数 | XLS MJ/t 原料 | PCS 工艺室签字 kg 标油/t | 偏差 |
|---|---|---|---|---|---|
| 电 | MJ/kWh | 10.89 | (待算) | 0.1229 /kWh | 需换算 |
| 1.0MPa 蒸汽 | MJ/t | 3182 | 348.62 (示例加氢) | 94.4 /t (per-tonne) | **+24.0%** |
| 循环水 | MJ/t | 4.19 | 18.39 (示例加氢) | 0.1 /t (per-tonne 工艺室) | 偏差待算 |
| 除氧水 | MJ/t | 385.19 | -34.53 | — | — |

**单位换算因子**: 1 kg 标油 = 41.868 MJ（per GB/T 50441-2016 附录 A）

**关键偏差**: XLS 蒸汽 3182 MJ/t = 75.99 kg 标油/t（XLS 体系）vs PCS 94.4 kg 标油/t（GB/T 50441-2016）= **+24% 偏差**（PCS 偏高）

**结论**: XLS 用工艺简化系数（基于不同时期标准），PCS 用 GB/T 50441-2016 附录 A。两者都是工艺室合法选择，但 **PCS ≤2% 验收** 需明确对比基准：
- 选项 A: PCS vs XLS 直接 MJ → kg 标油转换（基准 XLS 计算书）
- 选项 B: PCS vs XLS 都按 GB/T 50441 折算（基准国标）
- 选项 C: PCS vs 工艺室独立手算（基准人脑）

**待工艺室 2026-10-15 拍板**。

---

## 四、未决问题

1. **T5 ≤2% 验收基准**（选项 A/B/C）— 工艺室 2026-10-15 裁决
2. **催化剂装填量** — 工艺室原始数据未填
3. **XLS 单位体系偏差 +24%** — 工艺室是否调整 PCS 系数或保持 GB/T 50441 严格口径
4. **XLS 公式修复** — 是否工艺室手动修复（仅影响 XLS 阅读体验，不影响 PCS fixture）

---

## 五、下一步

1. ✅ **A 已落**（本文档）
2. **B 重算 XLS 数据**（本批内 Python 脚本，独立计算每项 MJ/t 原料 + 折标 kg 标油）
3. **C 单位体系映射**（待工艺室 2026-10-15 拍板验收基准后落地）
4. **D 示例加氢 fixture**（用 B 重算结果，落 T1-T4 fixture）
5. **E T5 ≤2% 验收**（等 C 落地后跑 PCS vs XLS 对账）

---

## 六、对比源（示例加氢 Cal-SAMPLE-02）

| 项 | 示例加氢 SAMPLE-01 | 示例加氢 SAMPLE-02 |
|---|---|---|
| 公称规模 | 260 万吨/年 | 340 万吨/年 |
| 燃料 sheet | ✅ | ❌ 缺失 |
| 辅助剂 sheet | ✅ | ❌ 缺失 |
| 公式断 | 电 kWh/h + 标准燃料 | 电 kWh/h + 含硫/含盐污水（更广） |
| 蒸汽 1.0MPa | 13.69 t/h | 1.22 t/h |
| 电耗有效行 | 19 行 | 4 行 |

**结论**: 示例加氢 SAMPLE-01 是更完整的 PCS fixture 源；示例加氢 SAMPLE-02 可作 cross-check 但数据太残。

---

**当前 BLOCKER-2 状态**: 部分解锁（T1-T4 可 fixture，T5 需工艺室裁决基准，T6 仍待工艺室填催化剂数据）
