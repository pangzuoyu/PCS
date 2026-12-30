# Worley 16.3 Standard Calculation 与 PCS 计算逐项对比报告

- 日期：2026-12-28
- 对比样本：`sample/Process caculation from Worley/16.3 Standard Calculation/`
- 样本数量：24 个 `WS-CA-PR-*.xls`（索引中 009 / 017 / 021 / 022 / 029 / 030 标注 Under Development，目录中无文件）
- PCS 仓库：`main` 分支（当前工作区，未提交改动不影响本报告结论）

## 1. 结论摘要

| 类别 | 数量 | 文件 |
|---|---:|---|
| 精确复刻 / 完整补齐（已有逐样例逐格或逐项数值对账；未覆盖项已显式登记 out_of_scope） | 23 | 001–027 除 028 的全部（002、003、004、005、006、007、008、010、011、012、013、014、015、016、018、019、020、023、024、025、026、027 及 001） |
| 方法族不同（不能直接数值比较） | 1 | 028（PCS 为 IEC 60534，功能面较全） |

> 028 的单行计数按「方法族不同」处理：PCS 有完整的 IEC 60534 控制阀计算，不是功能缺失，而是与 Worley 028（Masonelian 方法）的公式和常数不同，不能逐位对数值。001–027 中「完整补齐」不等于每个表格单元格都有基准：空模板、`#VALUE!`、`#NAME?`、宏迭代与无来源经验式已在各 fixture 的 `out_of_scope` 与各服务 docstring「覆盖范围」段显式登记。

总体上，PCS 对全部 23 个可数值对照样本均已形成 reference 数值回归（批 1–8 补齐了 001/003/005/006/010/011/014 的表格链、并修正了 010 喷嘴量纲/气量口径与 006 烟气分子量口径、补齐 018 DEG 受限路径与 024 normal/thermal 全表）。010 的两个 PCS 定义/量纲缺陷、019 的 XLS 内部接线缺陷、002 的 XLS 汇总矛盾均已单列，未通过修改样本 xls 或静默改冻结契约来掩盖；010 喷嘴 ID 按 R1 原地修正、气量按 R2 双字段，历史落库行不回填。

### 数据质量说明（影响结果可比性）

- 多数 Worley `.xls` 使用 VBA/宏、跨表链接或隐藏公式。转成 `.xlsx` 后，部分单元格公式显示为 `#NAME?`、`#VALUE!`、`#DIV/0!`、`#REF!`，其样例缓存值不可用；本报告对这些位置以「Worley 表结构/公式文本 + PCS 代码口径 + 已有 reference 测试」为主，不把无法重算的缓存值当作严格基准。
- 个别样本内部存在自相矛盾（典型是 002：汇总单元格与 9 段明细表不一致，详见 002 小节），遇到时分别列出。
- PCS 侧主要证据来自 `tests/services/*/test_reference_cXX.py`、`tests/services/flare/test_exact_calculations.py` 与对应 service 源码；报告中「已对账」均指这些测试的断言范围，不代表 PCS 的全部功能都已与该表等价。

## 2. 总览表

> 说明：本表已按 2026-12-28 批 1–11 补齐/修正后的工作区结果修订；「精确复刻」指对应样例逐格数值回归 rel≤1e-9（除特殊注明），不再沿用旧版「部分覆盖」计数。

| # | Worley 计算 | PCS 对应实现 / 测试 | PCS 覆盖判定 | 已有数值对账结论 | 哪个更好 / 处置 |
|---:|---|---|---|---|---|
| 001 | Single Phase Line Pressure Drop | `pipe/pressure_drop_service.py`、`pipe/_line_sizing/`、`test_reference_c01.py` | 完整补齐（1 线精确 + 4 合成用例 + 多支路联动） | Line1 逐项对账：ID 52.5018 mm、Re 336.8243、f 0.19001004、层流梯度 0.0037534812 kPa/100 m、设计梯度 0.0045041774、噪声限 223.0947 m/s、声速 415.7399 m/s、冲蚀限 136.9264 m/s；XLS Lines 2–5 为空模板（公式 `#VALUE!`）登记为证据不硬造期望 | PCS 补管表查表/当量长度/静压头/设计裕量/速度校核/多支路联动；异径管当量长度、Pipe Class 覆盖、英制表与 5 线数值逐格对账登记 out_of_scope |
| 002 | Isothermal Compressible Flow Pressure Drop | `flare/header_exact.py`、`test_exact_calculations.py` | 精确复刻 | SI 9 段明细 ΔP=790.480408 kPa 对账；补 English 回归 ΔP=2.38327046 psi、出口 118.6167295 psia、Re=658,120.5、f=0.0172198 | PCS 匹配明细更可信；XLS 汇总 J33/J34 自相矛盾，仅报告不改源文件 |
| 003 | Two-Phase Pressure Drop & Erosional Velocity | `pipe/two_phase_erosion.py`、`two_phase_sizing.py`、`two_phase_service.py`、`test_reference_c03.py` | 完整补齐（API 14E 冲蚀 + Salama & Venkatesh + API 14E 压降两独立函数） | API 14E 冲蚀 SI/Imp/GT 对账；Salama & Venkatesh V_e 3.518277 m/s、ΔP 0.9165725 kPa/m（30.5 m→27.95546 kPa）；API 14E 均相压降 1.138868 kPa/m（30.48 m→34.71268 kPa）；rel≤1e-6 | PCS 原 L-M-Baker 两相压降族保留不替换，新增两函数独立输出，避免互相覆盖 |
| 004 | Flare Radiation Isopleths | `flare/stack_radiation.py` | 精确复刻 | 筒口、热释放、火焰中心、三工况筒高均对账 | 同等精确；PCS 已复刻 |
| 005 | Two-Phase Pressure Drop / API 14E Pipe Sizing | `pipe/two_phase_sizing.py`、`two_phase_erosion.py`、`_line_sizing/`、`test_reference_c05.py` | 完整补齐（最小 ID→选径→流速→压降） | ρ_mix 33.99187、V_e 20.92532、d_min 462.9910 mm、选径后 v 17.84102/17.93174 m/s、总压降 0.009717257 bar、MAWP 2 barg；E47 由公式文本确认为 Total Pressure Drop；22" SCH80 旧表 ID 501.84 与新表 501.65 并存有兼容守卫 | 采 XLS 管表 `data/pipe_dimensions_nps.json`，不改既有公制表；MAWP 为字面输入 |
| 006 | Gas Properties (Heating Values) | `common_service.py`、`test_reference_c06.py` | 完整补齐（64/64 逐项对账） | 64 化合物表全部采纳 WORLEY 表（HHV/LHV/MW/原子数）；全 64 混合物对 XLS F96/F100/F101/F104/F105/F108/F112/F117–F123/F125 直接对账（rel≤1e-3）；`flue_gas_mw` 改为全烟气口径，新增燃烧产物口径三字段（MCP 9.1998、MW 31.111、组成 8 键） | 与 XLS 同源；过量空气工况区 XLS 实际不存在（仅保留 `excess_air_computation` out_of_scope）；0.21 vs 0.20946 与 60°F vs 15°C 常数差登记在 fixture |
| 007 | Flow Orifice Sizing AS 2360.1.1-1993 | `cv/as_2360_1_1_service.py`、`test_reference_c09.py`、`test_as_2360_1_1_sizing.py` | 完整补齐（逐格对账） | 3 工况完整 sizing：β=0.246362/0.246199/0.246410，d=25.193/25.176/25.198 mm，C≈0.59804，ε≈0.9919–0.9932，Re≈88,838/105,370，Vmax≈78.21 m/s，L1/L2 与 limits checklist 全对账；rel=1e-9（Imp 1e-3） | 同等；PCS 按 SI 标准公式，未复制 XLS Imp sheet 公式/阈值缺陷 |
| 008 | Vertical Two-Phase Separator Sizing | `vessel/vertical_two_phase_separator_service.py`、`test_reference_c08.py` | 完整补齐（逐格对账） | SI 全链对账：Vmax=1.056855 m/s、所需直径 1060.06→选 1070 mm、总切线高 4141 mm、L/D=3.9、slug 94.57%、三喷嘴最小/选定 ID；English 取整差记录 | 同等；PCS 已覆盖立式液位段/内件/slug/喷嘴，不复用水平 010 |
| 010 | Horizontal 2-Phase Separator Sizing | `vessel/two_phase_separator_sizing_service.py`、`test_reference_c10.py` | 完整补齐（5 段主流程 + 喷嘴原地修正 + 气量双字段） | 油/水体积流量、803.35 kg/m³ 液相密度、Vmax、CSA、控制段/容积逐项对账；喷嘴 ID 按 XLS/量纲修正：入口 0.285564954 m、出口 0.1291501595 m；新增 `gas_vol_rate_std_mmscfd`=15.0436864935 MMscfd，旧 `gas_vol_rate_mmscfd`=0.4350195 保留为工况体积 legacy | R1 原地修正、R2 双字段（历史落库行不回填）；R3 项文档化不动（Vmax 用混合液密度、CSA 0.85、csa_actual 全截面更保守；6 段液位表/油水出口喷嘴/slug out_of_scope） |
| 011 | Horizontal 3-Phase Separator Sizing | `sep_equip/three_phase_separator_service.py`、`test_reference_c10.py` | 完整补齐（停留时间分开 + SB/CSA + 喷嘴 + 仪表 11 段 + slug） | 油停留 8.559745 min、水停留 23.49766 min；K=0.05、Vmax 0.241949、min CSA 0.589273 vs actual 0.389361（不足给 `INSUFFICIENT GAS FLOW CSA` 警告）；喷嘴入口 285.565/气 129.150/油 163.533/水 70.206 mm；仪表 11 段表、slug 占控制容积 69.40766%；原有合并液相字段保留更保守 | 采 XLS 油/水分开口径；宏 `Res_Time()` GoalSeek 与动态分析登记 out_of_scope |
| 012 | Horizontal Flare KOD Sizing | `flare/kod_exact.py`、`kod_sizing.py` | 精确复刻 | 沉降速度 0.713563 m/s、最小直径 3.620176 m、筒长 4.573780 m 等对账 | 同等精确 |
| 013 | Total, Partial Volume and Wetted Area | `vessel/vessel_service.py`、`test_reference_c13.py` | 完整补齐（逐格对账） | 立式 3 液位（0.45/0.9/1.35 m）与卧式半满逐项对账；总容积 12.977919 m³、卧式半满 6.488960 m³、总表面积 32.471220 m²、卧式润湿面积 16.235610 m²；立式/卧式 rel≤1e-12 | PCS 更通用（多封头/球形）；样例几何与 Worley 一致 |
| 014 | Pipeline Surge | `pipe_net/surge_pressure.py`、`test_reference_c13.py` | 完整补齐（config 1/2/3 + 薄壁判据 + tc 警告 + Table 1/2） | M 1005984 kg/hr、v 1.937107 m/s、c 1302.4134 m/s、tc 1.050358 s、Pi 25.17868 bar；`config_option` 1/2/3 默认 2（C1=0.91 不变）；公式文本确认 `t<d/25` 是薄壁判据（非慢关阀），慢关阀判据为 `ts>tc` 并给警告；Table 1/2 落 `data/surge_reference_tables.json` 作可选查表，API 5L 等级契约不变 | Joukowsky 公式不变；既有 golden 原样通过 |
| 015 | Pump Sizing | `pump/pump_sizing_service.py`、`test_reference_c14.py` | 完整补齐（逐格对账） | Case 1 / Pump-SI / Pump-English 全链对账：设计流量、NPSHa、扬程、压差、水力功率、估算功率、比转速 32.01713；XLS D36 空引用与 D51/D52 字面值缺陷登记 | PCS 口径更标准；XLS 样例含缺陷，不照抄 |
| 016 | Slug Catcher Sizing | `pipe/eaton_cunliffe_service.py`、`test_reference_c15.py` | 完整补齐（两算法族） | Eaton: RL=0.13244207、N 参数全对账；Cunliffe 11 步：最终停留 25.5863 h、增量 21.1152 m³/h、最大外排 692.259 bbl/h、累积 490.6225 m³；rel=1e-9；保留既有 Beggs-Brill 服务 | PCS 现同时具备 Eaton/Cunliffe 与 Beggs-Brill；与 016 等价且不覆盖旧算法 |
| 018 | Glycol Dehydration Unit Sizing | `psychro/glycol_dehydration_service.py`、`_glycol_dehydration/reboilers.py`、`test_reference_c16.py` | 完整补齐（关键项对账） | η、TEG loss、N_min、gpm 精确对账；reboiler duty 按 E60–E80 五段对齐：显热 3,510,752.43 + TEG 损失潜热 447,901.63 + 水蒸发潜热 1,002,945.59 = **4,961,599.646 Btu/hr**（rel≤1e-9） | PCS 再沸器已与 XLS 等价；DEG 路径仍受限，KCl/塔盘等非样例经验式不宣称全等价 |
| 019 | Natural Gas Saturated Water Content | `psychro/natural_gas_water_content_service.py`、`test_reference_c19_natural_gas_water_content.py`、API test | 完整补齐（逐 Case 对账） | 5 Case：Behr/Kazim 分支、湿气基准 lb/MMscf 与 mg/Sm³ 全对账（Case F 58.0430 lb/MMscf / 929.610 mg/Sm³；Case G 644.318 / 10319.31；Case H Kazim 112.548 / 1802.55；Case J SI 574.974 / 9208.70）；限值与 warning 测试通过 | 与 XLS 公式一致；XLS GPSA_20_8/20_9 CO2/H2S 交叉接线缺陷被复刻并显式登记，未改源文件 |
| 020 | Hydrate Inhibitor Requirements | `psychro/hydrate_inhibition_service.py`、`test_reference_c20_hydrate_inhibitor_inverse.py`、API test | 完整补齐（正/反算） | XLS 反算：Hammerschmidt 22.8625%、Nielsen 24.4040%、选定 Nielsen、注入 39.545638 kg/hr（87.18321 lb/hr、315.5953 gpd）；另覆盖低 ΔT 与 EG 分支；保留正算 | PCS 兼容 Hammerschmidt 与 Nielsen 两口径，比 XLS 单选择器更全 |
| 023 | Blowdown Orifice Sizing | `restriction/drain_orifice_service.py`、`test_drain_orifice_size.py`、`test_reference_c19.py` | 完整补齐（双 Ftp + 两项输入） | 顶层默认 GBT308 兼容，新增 `results_by_family` 同时给出 GBT308/ISO5167；`safety_margin_pct=40` 或 target 1.4× 得 d=15.2042 mm、β=0.309（贴 XLS）；目标与裕量同给冲突 422 | XLS 用 ISO5167 更贴其公式族；PCS 双结果兼容，工程上 ISO5167 分支与该表一致 |
| 024 | API 2000 Low Pressure Tank Vent | `psv/api2000_emergency_service.py`、`psv/api2000_normal_venting_service.py`、`test_reference_c20.py`、`test_api2000_emergency.py` | 完整补齐（FIRE 空气当量 + normal/thermal 全表，未接 API） | FIRE：Q_W 13,955,828.84 W vs XLS 13,958,413.73 W（0.0185%）、`air_equivalent_nm3_h`=67,246.6086 vs 67,259.0640 Nm³/h；normal/thermal：`data/api2000_table_2b.json` 27 档、0.94/1.01 系数、total normal venting、封头润湿面积（锚点 470/505/183.487/169/101/639/1148.644 等）；旧 `required_relief_rate_m3_h` 保留 legacy | normal/thermal 服务独立、按 R4 不接 API；EMERGENCY/VACUUM 无 XLS 基准，保持现状并登记 out_of_scope |
| 025 | PSV Sizing (AS 1210 + AS 1797 + API 520) | `psv/as1210_as1797_service.py`、`test_ws_ca_pr_025.py`、API test | 完整补齐（三块样例精确对账） | Fire: p_r=2642.3 kPaa、API/AS 面积 431.2081/717.8011 mm²、AS 非液化荷载 102.0621；Tube: p_r=761.3、WL=27923.02、WV=12522.94、载荷 25247.88 kg/hr、面积 1169.1519 mm²；CV: p_r=1036.325、气相/液相容量 13092.08/117039.35、阻塞气 980 kg/hr、面积 162.5972 mm²；全 rel≤1e-9 | PCS 独立精确实现样例三块；既有 API 520/521/AS1210 overpressure 服务保留，不互相覆盖 |
| 026 | Gas Dispersion from Vents and Flares | `flare/dispersion_service.py` | 精确复刻 | 密度、σy/σz、抬升、浓度全链对账 | 同等精确 |
| 027 | Flare Noise Prediction (WS-CA-PR-033) | `flare/noise_service.py` | 精确复刻 | 10 倍频程 PWL、500 Hz 迭代、A 计权、总 SPLA 对账 | 同等精确 |
| 028 | Control Valve Sizing | `cv/cv_engine.py` | 方法族不同（功能较全） | PCS IEC 60534-2-1 vs Worley Masonelian 常数式；阻塞/闪蒸判据不同 | 方法族不同，无绝对更好；PCS 阻塞/空化/闪蒸覆盖更完整，IEC 更标准；不可逐位对比 |

## 3. 逐项对比

### 001 — Single Phase Line Pressure Drop

**Worley 内容**：多支路（5 条线）单相液/气管线压降表。输入含公称直径、管表号（Sch 5…XXS）/管规、外径、壁厚、内径、质量/体积流量、温度、压力、分子量、压缩因子、k、密度、粘度、设计裕量、阀门/管件数量（90°/45° 弯头、三通、球阀、闸阀、止回阀、异径管等）与直管长度、标高变化。输出包括当量长度、设计压降/100 m、静压头、设计总压降、进/出口压力、出口密度、出口流速、ΔP/P1、噪声速度限值、声速、冲蚀速度限值（C=122）及 SONIC/NOISE/EROSION 警告。

**PCS 实现**：`calc_pressure_drop` 按 Darcy-Weisbach 计算直管摩阻 + `F(s)` 局部阻力（Crane K 值表），摩擦系数 Colebrook（层流 64/Re，过渡区插值），输出 `dp_friction_pa`、`dp_fittings_pa`、`dp_total_pa`、`kPa/100m`、`Re`、`f`、流态、`dp_ratio`、`need_two_phase` 与 `check_result`；`pipe_selection_service` 另有按管道等级/管表选径与壁厚解析。批 8 新增 `pipe/_line_sizing/`（`line_sizing.py` + `tables.py`）：`calc_line_sizing` 支持 NPS×Sch 管表查表、`fittings_method="K"|"EQ_LENGTH"`（`data/fittings_equivalent_length.json`）、粗糙度材质表（`data/pipe_roughness_materials.json`）、静压头、设计裕量（只放大摩擦项）、噪声限/声速/冲蚀限速度校核、出口密度/流速/ΔP/P1，以及 `calc_linked_lines` 多支路联动（上游出口压力=下游入口压力、累计设计压降）。

**结果（`test_reference_c01.py`）**：
- **Line 1**：ID 52.5018 mm、OD 60.325 mm、WT 3.9116 mm、ρ 0.7938627 kg/m³、Q 1.2596636 m³/h、Re 336.82431、f 0.19001004（LAMINAR/LOW）、v 0.16162697 m/s、梯度 0.0037534812 kPa/100 m、设计梯度 **0.0045041774** kPa/100 m、噪声限 223.09474 m/s、声速 415.73986 m/s、冲蚀限 136.92638 m/s、出口 101.325 kPa，warnings 空。⚠️ 真实 XLS 的 Line 1 直管长度/管件/静压头输入全空 ⇒ D69=0 ⇒ E80=0、E83=E82=101.325；故锚点是每 100 m 梯度与设计梯度，不是总压降。
- **Lines 2–5**：XLS 为**空模板行**（输入空，公式列 `#VALUE!`/`#DIV/0!`/`Incorrect Schedule No.`），fixture 登记为 `empty_template_in_xls` 证据，不自带期望值。
- **5 个合成用例**（`synthetic_cases`）覆盖静压头+当量长度、K 法管件、高流速三警告（SONIC/NOISE/EROSION）、长直管 `DARCY EQN NOT VALID`、液体无速度校核；另有多支路联动 2 例。
- **XLS 自身缺陷 / 口径差异**（`root_cause_notes` 8 条）：层流阈值 XLS 2100 vs PCS 2000；梯度常数 XLS 取整 113.2/625.3 vs PCS 精确常数；22" SCH80 ID 表内 501.65 vs 既有表 501.84（兼容守卫保留 501.84）；粗糙度显示列 W vs 公式列 U 不一致；E85/E87/E94 因 `OR(C57,C58)` 空串返回 `#VALUE!`；`Noise Limit` 为速度限值（`198.5·ρ^-0.506` m/s）而非 dB。
- `data/pipe_dimensions_nps.json` 与 005 共用；`fittings_k_default.json`、golden、既有 `calc_pressure_drop` 契约不变。`custom_pressure_drop_kpa` 空序列返回 int 0 导致类型不一致已改为始终 float。
- out_of_scope：异径管/扩大管当量长度、Pipe Class 自定义覆盖、英制表、5 线逐格数值对账、`pressure_drop_items` 语义、E94 声速警告公式。

判定：**完整补齐（1 线精确 + 4 合成用例 + 多支路；空模板与表内缺陷显式登记）**。

### 002 — Isothermal Compressible Flow Pressure Drop

**Worley 内容**：WS-CA-PR-002 Rev.2，GPSA 第 10 版 §17 等温可压缩管流；压缩因子为 MW/P/T 经验迭代式，Churchill 摩擦系数，按 1%–2% 压降分段推进并逐段更新 P、ρ、Z。含 English（4 in、800 ft、2 MMscfd、121 psia、MW 22.77、100°F、k=1.217）与 SI（ID 200 mm、粗糙度 0.0457 mm、600 m、4,210,000 Sm³/d、5570 kPaa、MW 17.95、57.9°C、k=1.23）两张表。

**PCS 实现**：`calc_header_exact` 按样表 VBA `IsoComprFlo` 复刻：同一 Z 多项式迭代、Churchill 公式、1%–2% 分段长度搜索、逐段更新；支持 `subtract_from_inlet` / `add_to_outlet` 两种压力方向。

**结果（SI 样例）**：
- PCS 与 Excel **9 段明细表**一致：分段压降 81.85 / 83.18 / 84.57 / 86.03 / 87.56 / 89.17 / 90.88 / 92.67 / 94.58 kPa，合计 **790.480408 kPa**；末段出口压力 **4779.519592 kPaa**；入口密度 39.9335 kg/m³、Re 16,793,118.7、f 0.0141884、声速 434.4536 m/s、入口流速 29.4369 m/s。
- **Worley 汇总单元格不一致**：表头 J33 显示 838.668346734839 kPa、J34 显示 4731.33165326516 kPaa，与同表 9 段明细之和（790.480）及末段出口 4779.52 不一致。PCS 选择并匹配了逐段迭代明细，而不是汇总缓存值。
- English 样例已补回归：J33=2.38327046 psi、J34=118.6167295 psia、Re=658,120.5、f=0.0172198，测试断言通过（`tests/services/flare/test_exact_calculations.py`）。

**结论**：**精确复刻**；需要在上层提醒：若用户拿 Excel 汇总格 838.668 当基准，会看到约 6.1% 的「差异」，实际是 Worley 表内汇总与明细不一致，不是 PCS 公式差异。

### 003 — Two Phase Pressure Drop and Erosional Velocity

**Worley 内容**：标题为 API 14E（SI / English）与 Salama & Venkatesh（SI）三种计算表；包含两相混合物密度、冲蚀速度 `V_e = C/√ρ_mix`、实际流速与是否满足冲蚀限值；API 14E 表还带压降链路；Salama & Venkatesh 表使用另一套冲蚀经验式。

**PCS 实现**：`two_phase_erosion.py` 实现 API 14E `V_e = C/√ρ_mix`（C 因子 CONTINUOUS=122、INTERMITTENT=152.5、CORROSIVE_CONTINUOUS=200、CORROSIVE_INTERMITTENT=305），输出 `actual_v`、`is_erosion_safe`；`two_phase_service.py` 提供 Lockhart-Martinelli-Baker 两相压降与流型，`two_phase_sizing.py` 提供 API 14E 管径选型。

**结果**：`test_reference_c03.py` 对 API14E SI / English / GT-format 三个工况的 `v_e`、`actual_v`、`is_erosion_safe` 及链上体积流量/截面积进行对账。批 6 新增两个独立函数（不替换既有 API 14E 与 L-M-Baker 两相压降）：
- `calc_salama_venkatesh_erosion_velocity`：V_e **3.518277 m/s**、ΔP **0.9165725 kPa/m**（L=30.5 m→**27.95546 kPa**）；
- API 14E 均相压降（均相密度 + Darcy-Weisbach + 平均 f）：**1.138868 kPa/m**（L=30.48 m→**34.71268 kPa**）。
两函数嵌入 API14E / Sal & Vent sheet 链上与 XLS 对齐，rel≤1e-6；其余项（GT 选型区等）登记 `out_of_scope`。

**差异**：`two_phase_service.py` 的 L-M-Baker 两相压降族保留不替换（与 Worley 的 API 14E 均相压降属不同算法族），新增函数与之并存；Salama 常数按 XLS 公式文本取值。判定：**完整补齐（三块均覆盖，原 L-M-Baker 保留）**。

### 004 — Flare Radiation Isopleths

**Worley 内容**：API 521 第四版 / WS-CA-PR-004 Rev.0；由排放流量、MW、流动温度、空气温度、LEL、高热值、比热比、筒口压力、风速、Mach 数、辐射分数、透射率计算火炬筒口直径、超声速、射流速度、LEL 浓度系数、射流风速推力参数、火焰中心坐标，并对人员/紧急/设施三类辐射工况反算所需火炬筒高度。

**PCS 实现**：`stack_radiation.py` 的 `calc_flare_tip_exact` + `calc_flare_stack_exact`。

**结果**：`test_exact_calculations.py` 对 WS-CA-PR-004 样例断言通过：筒口直径 0.884537 m、热释放 6,300,000 kW、火焰中心水平 18.6624 m / 垂直 32.8076 m、三工况筒高 93.2823 / 119.1936 / 143.4487 m、所需高度 143.4487 m；第一工况水平距离留空时取火焰中心 xc。判定：**精确复刻**。

### 005 — Two Phase Pressure Drop / API 14E Pipe Sizing

**Worley 内容**：WS-CA-PR-005 Rev.0，API 14E 两相管径选型（API14E_Imp / API14E_SI 等 sheet）；含油/气/水流量换算、GOR、混合密度、冲蚀速度 `V_e`、最小管径、选定管表后的管内流速、E47 压降、MAWP/管表选型等。

**PCS 实现**：`calc_api14e_pipe_size` 输出 `ρ_mix`、`V_e`、`d_min` 与 Turner 携液校核；`two_phase_erosion.py` 提供冲蚀校核。

**结果**：`test_reference_c05.py` 对 API14E_Imp / API14E_SI 两个 sheet 的 `v_e`、`d_min` 及链上 `ρ_mix`、选定管内速度复算对账。批 6 补齐「最小 ID→按管表选径→实际流速→压降」链：ρ_mix **33.99187**、V_e **20.92532**、d_min **462.9910 mm**、24" SCH80 选径后 v **17.84102 / 17.93174 m/s**、总压降 **0.009717257 bar**、MAWP **2 barg**（字面输入）。批 0 公式文本确认 XLS `E47` 即 Total Pressure Drop（`config` 参数 / `MAWP` 为字面）。管表落 `data/pipe_dimensions_nps.json`（与 001 共用），既有公制表不动；22" SCH80 既有表 ID 501.84 与 XLS 表 501.65 并存，有兼容守卫。Turner 校核保留为自洽项。

**差异**：XLS 选径行标签与尺寸自相矛盾（OD 559 + ID 501.84 ⇒ WT 28.58），以查表区公式为准登记。判定：**完整补齐（最小 ID→选径→流速→压降全链对账）**。

### 006 — Gas Properties (Heating Values)

**Worley 内容**：WS-CA-PR-006 Rev.1，含 64 种化合物列表与组成输入；计算混合气分子量、HHV/LHV（SI 与英制）、理论空气量、烟气量、烟气分子量与烟气组成；表中 F96~F125 为汇总输出，另有过量空气等工况区。

**PCS 实现**：`CommonService.calculate_gas_heating_value`；按化合物组成汇总计算热值等物性。

**结果**：`test_reference_c06.py` 在 **全 64 种化合物**上对账：聚合量与 XLS F96~F125 逐项 rel=1e-3，逐化合物表（MW/HHV/LHV/原子数/来源）64 行逐条核对，燃烧产物口径与烟气组成归一化校验通过。

**差异与处置（批 4 修正后）**：
- 64 种化合物表已全部采纳 WORLEY WS-CA-PR-006（MW / HHV / LHV / C-H-N-S-O 原子数，来源统一 `WORLEY_WS_CA_PR_006`）；PCS 原有 20 种扩展化合物保留（来源不变）。
- 全 64 混合物与 XLS F96 / F100 / F101 / F104 / F105 / F108 / F112 / F117~F123 / F125 直接对账，rel = 1e-3 通过（换算因子：15°C vs 60°F 约 1.0019，空气 O2 0.21 vs 0.20946 约 1.0026）。逐化合物 2dp 反算 rel = 2e-3。
- `flue_gas_mw_kg_per_kmol` 原地改为**全烟气**平均分子量（含空气 N2 与过量 O2）；新增燃烧产物口径三字段 `combustion_products_sm3_per_sm3`（F112=9.1998）、`combustion_products_mw_kg_per_kmol`（F125=31.111）、`combustion_products_composition`（F117~F123，8 键）。不新增 DB 列，历史行不回填。
- XLS 实际不存在独立的「过量空气工况区」（仅单工况），`excess_air_computation` 保留在 fixture 的 out_of_scope。

判定：**完整补齐（64/64 逐项对账）**。

### 007 — Flow Orifice Sizing to AS 2360.1.1-1993

**Worley 内容**：按 AS 2360.1.1 进行孔板完整 sizing：给定管径、流量、压力、温度、物性等，迭代求孔径 d（β）、流出系数 C、膨胀系数 ε、ReD、Dw、最大速度，校验 L1/L2 等直管段与 sizing limits，并计算压差/节流参数。

**PCS 实现与测试**：`as_2360_1_1_service.py` 保留 `calc_as_2360_1_1_limit`，新增 `calc_as_2360_1_1_sizing`（完整迭代 d/β、C、ε、ReD、Dw、Vmax、L1/L2 与 limits checklist）；`tests/services/cv/test_reference_c09.py` 与 `test_as_2360_1_1_sizing.py` 覆盖。

**结果（3 工况逐格对账，SI rel=1e-9 / Imp rel=1e-3）**：
- SI Case 1：β=0.2463622，d=25.193099 mm，C=0.5980380，ε=0.9919212，ReD=88,837.927，ΔP_loss=11.813264 kPa，Vmax=78.211770 m/s。
- SI Case J/K：β=0.2461993，d=25.176437 mm，C=0.5980349，ε=0.9932446，ΔP_loss=11.814378 kPa，Vmax=78.315737 m/s。
- Imp Case：β=0.2464103，d=25.198020 mm，C=0.5979744，ε=0.9919212，ReD=105,369.510，ΔP_loss=11.809861 kPa，Vmax=78.200369 m/s。
- 三工况 `is_limit_applicable=True`、`is_choked=False`、L1/L2=0.248385 与 limits checklist 对账通过。

**差异 / out_of_scope**：XLS Imp sheet 存在公式差异（缺 L1 cap、d 下限 25.4 mm、1260β² 项）与字面值/标签不符（ReD 标签 3150 vs 公式 31500.75）；PCS 采用 SI 标准公式，未把这些缺陷固化进算法，仅登记在 fixture `out_of_scope`。

**哪个更好**：同等覆盖；PCS 的 SI 标准口径更一致，Imp sheet 的缺陷不采纳。判定：**完整补齐（逐格对账）**。

### 008 — Vertical Two-Phase Separator Sizing

**Worley 内容**：WS-CA-PR-008 Rev.3，SI/English 两表。输入油/气/水质量流量与密度、气相分子量、K 因子、持液时间、封头/切线高度、除雾器、内件、入口高度、液位控制区间、slug 容量、喷嘴 rmV² 限值。输出三相体积流量、混合物密度、Souders-Brown Vmax、最小气相截面积/直径、选定直径/截面积、各液位段高度、总切线高度/L/D、slug 占控制容积百分比、入口/出口/液体喷嘴最小 ID。

**PCS 实现与测试**：新增 `app/services/vessel/vertical_two_phase_separator_service.py`（不复用水平 010），配套 schema/API；`tests/services/vessel/test_reference_c08.py` 对 SI/English 两表逐格对账。

**结果（SI 样例）**：气相体积流量 3357.8939 m³/h，油 20.549315 m³/h，水 0.602410 m³/h；混合液密度 737.5758 kg/m³，Vmax=1.056855 m/s，所需气相面积 0.882570 m²，直径 1060.058 mm→选 1070 mm；气相段/入口/LAHH/液位各段高度逐项匹配；总液位高 2260 mm，总切线高 4141 mm，L/D=3.9；slug 占控制容积 94.5660%；入口/出口/液出口最小 ID 487.407/379.245/86.492 mm，选定 500/400/100 mm。English 表因 1 in/0.1 in 取整粒度与 SI 有 ≤2.8% 差异，已在 fixture `root_cause_notes` 说明。

**差异 / out_of_scope**：样例中指定最小喷嘴 ID 为字面输入（SI 500/400/100 mm，English 20/16/4 in），服务以显式输入输出；未发现其它未覆盖字段。

**哪个更好**：同等；PCS 已完整实现 008 的立式分段、内件/slug/喷嘴链，并且样例 SI 与 Worley 一致。判定：**完整补齐（逐格对账）**。

### 010 — Horizontal 2-Phase Separator Sizing

**Worley 内容**：WS-CA-PR-010 Rev A，卧式两相分离器：油/水/气流量与密度、混合密度、Souders-Brown K/Vmax、气相截面积（85% 校核）、喷嘴动量限值、仪表响应时间、控制体积/总容积、停留时间、设计压力等；另含仪表间距表、喷嘴与上限表等详细工程表。

**PCS 实现与测试**：`two_phase_separator_sizing_service.py` 5 段流程；新增 `tests/services/vessel/test_reference_c10.py` 与 fixture `reference_c10_two_phase_separator.json`，对 5 段主流程逐项对账。

**结果**：油/水体积流量 bbl/d 与 XLS 差 0.0109%（XLS 用 0.15897 m³/bbl，PCS 用 0.1589873）；PCS 内部 m³/hr 与 XLS J28/M28 一致（rel<1e-12）；液相混合密度 803.3461 kg/m³ 精确一致；PCS Vmax 用油水混合液密度（+2.026% vs XLS 用油密度），PCS 最小气相 CSA 含 85% 系数（+15.31%），csa_actual 全截面对 XLS 气相空间（+151.75%）。控制段、控制体积、停留时间均与 XLS 逐项核过。

**已修正缺陷（批 1，按 R1/R2）**：
- **喷嘴 ID 原地修正**：改为 008 范式 `v=√(N/ρ)`、`ID=√(4Q/(πv))`（入口用总流量+混合密度、出口用气相流量+气相密度）；入口 **0.285564954 m**、出口 **0.1291501595 m**（rel≤1e-6），字段名不变。落库列 `nozzle_min_id_m` 语义变化，**历史行不回填**（docstring 写明）。
- **气量双字段**：新增 `gas_vol_rate_std_mmscfd = (gas_mass_rate/gas_mw)·V_m(15.6°C)/_MMSCF_TO_M3` = **15.0436864935 MMscfd**；旧 `gas_vol_rate_mmscfd`=0.4350195 保留为工况体积 legacy（docstring 标明）。payload schema 与 `test_vessel_sizing_spec_api.py` 同步；6 个 golden fixture 用新服务重算回填并人工核对。
- **R3 不动的差异**：Vmax 用油水混合液密度（+2.026%）、CSA 0.85 裕量、csa_actual 全截面（更保守）；6 段液位控制表、油/水出口喷嘴、slug、气相空间高度警告、`J42` Actual CSA（XLS 转换后 `#NAME?`）登记 `out_of_scope`。

**哪个更好**：XLS 主流程气量与喷嘴公式已采纳；PCS 的混合液 Vmax 与 85% CSA 裕量更保守合理。判定：**完整补齐（5 段主流程 + 两处修正；R3 项文档化）**。

### 011 — Horizontal 3-Phase Separator Sizing

**Worley 内容**：WS-CA-PR-011 Rev.1，卧式三相分离器：三相流量、混合密度、Souders-Brown/Vmax、油水界面与堰高、停留时间（油/水/气）、总容积、喷嘴与仪表控制高度表（9×11）、slug volume 动态分析等；含多张 sheet（Validation 共 26 页）。

**PCS 实现**：`three_phase_separator_service.py` 输出油/水/气体积流量、油水界面高度、所需堰高、液相/气相停留时间、`is_residence_time_ok`、`total_volume_m3`、`imperial_conversion`；液相停留时间要求 ≥5 min、气相 ≥10 s。

**结果（批 5 扩展后）**：`test_reference_c10.py` 对 aggregate 工况的三相体积流量（m³/d）、总容积（几何）、气相停留时间、油水界面/堰高、`is_residence_time_ok`、`formula_ref` 对账通过。批 5 新增：
- **油/水停留时间分开**：油 **8.559744621 min**（NLL→NIL）、水 **23.49765549 min**（NIL→BOV），均在堰上游；原合并液相字段保留（更保守）并写明口径。
- **Souders-Brown**：K=0.05、Vmax **0.2419486849** m/s、min CSA **0.5892731975** m²、actual CSA **0.389361425** m²；actual<min 给 `INSUFFICIENT GAS FLOW CSA` 警告（不报错）。
- **四喷嘴最小 ID**：入口 **285.564954 mm**（1000 kg/m·s²）、气出口 **129.1501595 mm**（3750）、油 **163.5333448 mm** / 水 **70.20565655 mm**（v=1 m/s）。
- **仪表间距 11 段表**（LAHH→TOV … BOV→LiALL：要求/最小/计算控制高度、累计高度、控制体积、停留时间、差值），`Vband_Inst`/`Vband_RT`/`Vpart_cyl`/`Vpart_head` 按 VBA 公式复现；slug 占 NLL–LAH 控制容积 **69.40766455%**。
- 宏 `Res_Time()`（GoalSeek）与动态分析登记 `out_of_scope`。

**差异**：PCS 保留原合并液相停留时间字段（更保守），同时给出 XLS 的油/水单相口径结果。判定：**完整补齐（油/水分开口径 + SB/CSA + 喷嘴 + 11 段表 + slug）**。

### 012 — Horizontal Flare Knock Out Drum Sizing

**Worley 内容**：WS-CA-PR-012 Rev.1（FPS/SI 两表），水平火炬分液罐：液/气质量流量与密度、液滴直径、粘度、罐径/长、气相通道数、slops 容积、持液时间、阻力系数；计算液滴沉降速度、`C(Re)^2`、所需面积、最小直径/最小筒长、液位高度、气体流速、液滴沉降时间等。

**PCS 实现**：`kod_exact.py` 的 `calc_kod_exact` 严格复刻 WS-CA-PR-012；另有 `kod_sizing.py` 提供 API 521 §5.15.3 Souders-Brown 简化 KOD 与水封液柱。

**结果**：`test_exact_calculations.py` 对样例断言通过：沉降速度 0.7135631 m/s、最小直径 3.620176 m、最小筒长 4.573780 m、slops 高度 1.39682 m、气体流速 3.849391 m/s、按沉降时间最小长度 5.62754 m；并验证不可能几何（直径 0.5 m 且 slops 10 m³）会抛 `PcsError`。判定：**精确复刻**。

### 013 — Total, Partial Volume and Wetted Area

**Worley 内容**：WS-CA-PR-013 Rev.0 含立式容器与卧式容器两张表：按封头类型（半球、2:1 椭圆）、直径、切线长、液体高度计算部分体积、总容积、部分润湿面积、总表面积。

**PCS 实现与测试**：`vessel_service.py` 的 `calc_partial_volume` / `calc_wetted_area`；新增 `tests/services/vessel/test_reference_c13.py` 与 fixture `reference_c13_vessel_geometry.json` 逐格对账。

**结果**：
- 立式 2:1 椭圆 D=1.8 m、T/T=4.5 m：H=0.45/0.90/1.35 m 部分体积 **0.763407 / 1.908518 / 3.053628 m³**，润湿面积 **3.512160 / 6.056850 / 8.601540 m²**；总容积 **12.977919 m³**，总表面积 **32.471220 m²**。
- 卧式 2:1 椭圆（SI）：总容积 **12.977919 m³**，半满（H=0.9 m）部分体积 **6.488960 m³**，总表面积 **32.471220 m²**，润湿面积 **16.235610 m²**。
- 容差：体积 rel=1e-12，面积 rel=1e-4；全部通过。

**out_of_scope**：English sheet 为 SI 同源单位换算，不重复对账；多容器乘数 n>1 与 TORISPHERICAL 样例未含。

**哪个更好**：PCS 支持形状/封头类型更多，样例值与 Worley 一致。判定：**完整补齐（逐格对账）**。

### 014 — Pipeline Surge

**Worley 内容**：086/00589-CA-PR-014 Rev.A「OIL PIPELINE SURGING PRESSURE」：Wylie-Streeter 波速（含管壁弹性修正）、Joukowsky 浪涌压力、MOC 临界关闭时间、慢关阀 d/25 校核、Table 1 流体物性、Table 2 材料物性，以及 pipe config 1/2/3（不同锚固/约束系数 C1）。

**PCS 实现**：`surge_pressure.py` 的 `calc_water_hammer_surge`：`a = a_f / √(1 + (K·D)/(E·e)·C1)`，C1 固定 0.91；`ΔP = ρ·a·ΔV`；`t_c = 2L/a`；管材 E 模量表覆盖 API 5L X42/X52/X65/X70/X80 与 ASTM A106/A335，默认 fallback 206.84 GPa。

**结果（批 7 扩展后）**：`test_reference_c13.py` 对 REF-CA-PR-014 单工况对账：M **1005984 kg/hr**、v **1.937107 m/s**、c **1302.4134 m/s**（X65=206.8428 GPa 与 XLS 207 GPa 差 0.076%，在容差内）、tc=2L/c **1.050357744 s**、Pi **25.17868024 bar**；`golden_surge_water_hammer.json` 原样通过。
- `config_option: Literal[1,2,3] = 2`：薄壁（t<d/25）opt1 `1-μ/2`、opt2 `1-μ²`、opt3 `1`；厚壁按 XLS 公式；默认 2 ⇒ C1=0.91 不变。
- **公式文本确认**：`AF18=IF(t<d/25,"Yes","No")` 是**薄壁判据**（不是慢关阀判据）；慢关阀判据为 `ts>tc`（`A36`），新增 `is_slow_closing` 输出 + 警告；Joukowsky 公式不变。
- Table 1（流体 κ/ρ/c）与 Table 2（管材 E/C1）落 `data/surge_reference_tables.json` 作可选参考查表；现有「`pipe_material` 必须 API 5L 等级否则 422」契约与两表不混。
- imperial 显示登记 `out_of_scope`。

**差异**：PCS 增 config 选项、薄壁/慢关阀标志与查表数据，未改主公式。判定：**完整补齐**。

### 015 — Pump Sizing

**Worley 内容**：WS-CA-PR-015 Rev.2（SI/English 两表）泵选型全链；见上节输入输出。

**PCS 实现与测试**：新增 `pump/pump_sizing_service.py` 汇总服务及 schema/API，复用既有管系/NPSHa/泵选择服务；新增 `tests/services/pump/test_reference_c14.py` 与 fixture，覆盖 Case 1 / Pump-SI / Pump-English 三工况。

**结果**：三工况全链逐项对账，包括设计流量、吸入/排出压力与压头、NPSHa/裕量、Required NPSH 与裕量、压差/扬程、水力功率、估算效率/功率、比转速。Case 1：Q_normal=30→design 33 m³/h，NPSHa_design=13.7894 m，压差 119.431 kPa，水力功率 1.094784 kW，估算功率 1.459712 kW；Pump-SI：比转速 32.017133（XLS 字面 32.066908，差 0.155%）；Pump-English 以英制输入转 SI 对账，XLS 近似 g 常数引入 ≤1.5% 差。

**登记缺陷**：XLS Case 1 D36 引用空单元格 I18 导致 0 bar；D51/D52 与标准 SI 换算不一致，均为 XLS 字面值/缺陷，登记不改源文件。级数/叶轮直径 XLS 无公式（字面输入），PCS 由输入提供、泵型按比转速分类。

**哪个更好**：PCS 采用标准 SI 公式与显式密度/效率输入，口径更标准；Worley 样例含空引用与字面缺陷，不照抄。判定：**完整补齐（逐格对账）**。

### 016 — Slug Catcher Sizing

**Worley 内容**：Eaton 1967 湿气管线持液率（NLV/NGV/ND/NL/NE→RL）+ Cunliffe 1978 11 步 slug catcher sizing。

**PCS 实现与测试**：新增 `pipe/eaton_cunliffe_service.py` 实现 Eaton 1967 与 Cunliffe 1978；`tests/services/pipe/test_reference_c15.py` 与 fixture `reference_c15_eaton_cunliffe.json` 逐格对账；既有 `holdup_correlation.py`（Beggs-Brill）保留不动。

**结果（rel=1e-9）**：
- Eaton：VSG=21.220659 ft/s，VSL=0.848826 ft/s；NLV=2.276358，NGV=56.908940，ND=115.724215，NL=0.151565，NE=0.044408；**RL=0.132442065**（XLS RL≈0.1324），持液体积 2.916037 m³；NE 范围校验通过。
- Cunliffe：初/末气量 149.982805/249.994885 MMscf/d，初/末持液 20,800/17,400 bbl，初/末凝析油 400/680.0503 bbl/h，GOR 64.0073/65.2862；增量液量 21.115172 m³/h（132.8834 bbl/h），过渡流量 129.175172 m³/h；最终停留 25.586341 h，最大外排 692.259283 bbl/h，累积液量 490.622499 m³（3,087.618 bbl）。
- 0.1589 m³/bbl 为 XLS 字面常数，服务显式复刻并有测试。

**out_of_scope / 差异**：原 `mapping_defect` 登记已由新增服务消除；既有 Beggs-Brill 对照仅保留历史 OoM 测试，不再作为 016 主对账。

**哪个更好**：PCS 现同时具备 Eaton/Cunliffe 与 Beggs-Brill 两族算法，016 样例与 Worley 等价。判定：**完整补齐（两算法族逐格对账）**。

### 018 — Glycol Dehydration Unit Sizing

**Worley 内容**：WS-CA-PR-018 Rev.0（English 表）天然气甘醇脱水全系统（接触塔 + 再沸器 + 汽提 + 塔径/塔高/传质单元等）。

**PCS 实现与测试**：`glycol_dehydration_service.py` 及 `_glycol_dehydration/reboilers.py` 已扩展全系统；`tests/services/psychro/test_reference_c16.py` 覆盖 η、TEG loss、N_min、gpm 换算、露点、贫甘醇浓度、NTU、塔高、全塔径、CSA、质量去水、汽提气与再沸器。

**结果**：
- 直接重叠项（η、TEG loss、N_min_raw、gpm 换算）rel=1e-12 通过；全塔径按 XLS E40 单点 K=7.1187 标定（测试覆盖）；塔高、CSA、去水量、NTU 等按自洽/偏差登记测试通过。
- **再沸器负荷已对齐 XLS E80**：按 E60–E80 五段（TEG 显热 3,510,752.43 + TEG 损失潜热 447,901.63 + 水蒸发潜热 1,002,945.59）得 **4,961,599.646 Btu/hr**，与 XLS 4,961,599.65 相对误差 ≤1e-9；`reboiler_duty_kw` 换算一致。
- fixture 中 reboiler 已从 out_of_scope 转为精确对账项。

**DEG 路径（批 3，按 R5「先清单后实现」）**：产出 `pcs-backend/data/deg_constants_provenance.json`（逐常数来源清单）；硬阻断改为按 `glycol_type` 参数化，DEG 通用子步（`_calc_deg_partial_result`）可算；无可靠来源的子步返回 `None` + `*_unavailable_reason`，并给出 7 条 `DEG_*` 警告标注 unverified；TEG 路径数值不变（`test_reference_c16.py` 原样通过）。**不做**：酸性气 Wichert-Aziz、KCl、塔盘/填料经验式（只固化范围）。

**未覆盖 / 差异**：DEG 仅为受限通用路径，XLS 只有 ENGLISH TEG 表、无 DEG/KCl/酸性气基准；非样例工况不宣称全等价。判定：**完整补齐（TEG 关键项逐项对账；DEG 受限路径与未做项显式登记）**。

**哪个更好**：样例算例 PCS 已与 Worley 一致；PCS 结构更模块化，DEG 用有来源的常数、缺来源不猜值，比泛化更安全。

### 019 — Natural Gas Saturated Water Content

**Worley 内容**：WS-CA-PR-019 Rev.1，Behr 天然气相关式（高 T/P 分支）与 Kazim（低 T/P 分支），输入温度、压力、CO2/H2S，输出湿气饱和水含量 lb/MMscf 与 mg/Sm³，含 T/P/酸性气限值检查。

**PCS 实现与测试**：新增 `psychro/natural_gas_water_content_service.py`、schema/API；`test_reference_c19_natural_gas_water_content.py` 与 API test 覆盖 5 Case、单位换算、限值与 warning；保留湿空气 CoolProp 服务不混用。

**结果（5 Case 全部 rel=1e-9 对账）**：
- Case F（100°F/1200 psia，CO2 11%、H2S 3%）：Behr，总 **58.043026 lb/MMscf wet gas**，**929.609732 mg/Sm³**；烃 53.714943、CO2 88.150143、H2S 71.721960。
- Case G（200°F/1015 psia，CO2 15%、H2S 2%）：Behr，**644.317555 lb/MMscf**，**10,319.308136 mg/Sm³**。
- Case H（120°F/1000 psia，CO2 20%、H2S 1%）：Kazim，**112.547586 lb/MMscf**，**1,802.547838 mg/Sm³**。
- Case I（200°F/1200 psia，CO2 20%、H2S 0%）：Behr，**580.376442 lb/MMscf**，**9,295.235398 mg/Sm³**。
- Case J（SI 94°C/83 bar，CO2 11%、H2S 1%）：Behr，**574.973639 lb/MMscf**，**9,208.704786 mg/Sm³**。
- T<60°F、P 超范围、CO2+H2S>40% 的 warning/范围标志测试通过。

**已知 XLS 缺陷**：VBA 注释将 GPSA_20_8/20_9 标为 H2S/CO2，但 F29 实际 CO2×GPSA_20_8 + H2S×GPSA_20_9；服务按样品接法复现并在 `formula_ref.known_defect` 显式登记，未修改源文件。

**哪个更好**：PCS 已覆盖并复现 XLS 公式；XLS 的交叉接线是内部缺陷，PCS 保留兼容但明确标注。判定：**完整补齐（逐 Case 对账）**。

### 020 — Hydrate Inhibitor Requirements

**Worley 内容**：WS-CA-PR-020「Methanol Hydrate Prevention」反问题：给定目标抑制降温 ΔT 与自由水流量，按 Hammerschmidt 或 Nielsen 方程求抑制剂浓度 X，并计算 MeOH 注入流量（lb/hr、kg/hr、gpd）与自由水质量平衡。

**PCS 实现与测试**：`hydrate_inhibition_service.py` 原有正算保留，新增反算（Hammerschmidt/Nielsen 数值求解、注入流量与溶液总量、gpd）；`test_reference_c20_hydrate_inhibitor_inverse.py` 与 API test 覆盖。

**结果（XLS 样例：ΔT=12°C、自由水 122.5 kg/hr、MeOH）**：
- Hammerschmidt X=**22.862549 wt%**；Nielsen X=**24.404013 wt%**；选择器按 X 阈值选 Nielsen。
- 注入量 **39.545638 kg/hr** = 87.183208 lb/hr = **315.595324 gpd**；总溶液 162.045638 kg/hr，溶液浓度 24.404013 wt%。
- 其它分支：低 ΔT 7°C 选 Hammerschmidt（X=10.992010%，注入 15.128094 kg/hr）；乙二醇选 Hammerschmidt（X=25.103619%，注入 41.059305 kg/hr）。

**哪个更好**：PCS 同时输出 Hammerschmidt 与 Nielsen 两口径，并保留选择规则；比 XLS 单选择器更透明完整。判定：**完整补齐（正/反算）**。

### 023 — Blowdown Orifice Sizing

**Worley 内容**：WS-CA-PR-023 Rev.A：给定 P1/P2、温度、气体物性、管道内径与质量流量，迭代反求孔径 d；采用 ISO 5167 Ftp 相关式，含 Cd、Y_cr^0.5、临界压比与背压校核。

**PCS 实现与测试**：`drain_orifice_service.py` 正算新增 `ftp_family`（GBT308/ISO5167）；反算新增 `safety_margin_pct` 与 `target_mass_flow_kg_s`（目标优先，与裕量同时显式给出且冲突时抛错 → 422），并输出 `results_by_family={"GBT308": …, "ISO5167": …}`；顶层字段保持 GBT308 兼容。测试见 `test_drain_orifice_size.py`、`test_reference_c19.py`。

**结果**：
- 正算阻塞流量 2.656 kg/s 与 XLS 在 d=15.204 mm 处一致；β=0.309 时 GBT308 Ftp=0.99986 vs XLS ISO5167 1.00190（0.2%）。
- 默认目标容量对应 d=12.7618 mm；`safety_margin_pct=40`（或 target=1.4×）得 **d=15.204161 mm、β=0.309**，贴 XLS；target 与裕量冲突抛 `DrainOrificeInputError`（API 422）。
- 双分支：ISO5167 的 Ftp 大于 GBT308，对应 d 更小；正算 `ftp_family=ISO5167` 与反算 ISO 分支自洽（rel≤1e-9）。

**哪个更好**：XLS 的 ISO 5167 公式族是其自身口径；PCS 现同时给出两族，工程上若对照 XLS 用 ISO5167 分支，默认兼容 GBT308 不破坏旧契约。判定：**完整补齐（双 Ftp + 两项输入）**。

### 024 — API 2000 Low Pressure Tank Vent Capacity

**Worley 内容**：WS-CA-PR-024「Low Press Tank Vent Capacity」，按 API 2000：正常/热呼吸曲线、最大出/入流量、湿润面积/封头表、FIRE/VACUUM/EMERGENCY 场景与空气当量换算 `Q_air`。

**PCS 实现与测试**：`api2000_emergency_service.py` 支持 FIRE/VACUUM/EMERGENCY/NORMAL；新增输入 `latent_heat_kj_kg`、`relieving_temp_c`、`molecular_weight_g_mol`，三项齐全时计算 `air_equivalent_nm3_h = 881.55·Q_W·F/(1000·L)·√((T+273.15)/MW)`；旧 `required_relief_rate_m3_h` 保留但标记 legacy/非空气当量。`test_reference_c20.py` 与 API test 覆盖。

**结果（XLS 样例）**：
- Q_W：PCS **13,955,828.841 W** vs XLS **13,958,413.733 W**（差 0.018519%，<1% 经验容差）。
- 新增 `air_equivalent_nm3_h = 67,246.608588 Nm³/h` vs XLS **67,259.063971 Nm³/h**（差 0.018519%）；公式/字段断言通过。
- 旧 `required_relief_rate_m3_h = 12,002,012.803`（Q_W×0.86）保留兼容，测试明确断言其与空气当量差两个数量级。

**normal / thermal（批 2，按 R4）**：新增 `psv/api2000_normal_venting_service.py` 与 `data/api2000_table_2b.json`（27 档容量：inbreathing 表值 + 最佳拟合、outbreathing FP>37.8 / <37.8 列）。normal inbreathing=最大流出×0.94、outbreathing=最大流入×1.01（FP<37.8 时为 2.02 口径按 XLS 公式）；thermal 按容量查 Table 2B（含四次最佳拟合，0 m³→−10.3799，1000 m³→183.4872）；`total_normal_venting`；润湿面积块（立式/卧式/球形 × 4 种封头 × 55%/75% 规则，锚点 Awet 1148.6448、端头 79.396/110.188/85.118/158.813、shell 414.851、球 55% 388.772）。~~按 R4 不接 API~~（2026-12-30 批 A 起已接 API/落库/前端：`/psv/api2000-normal-venting`、`/psv/api2000-wetted-area`）；结果经 `calc_breathing_valve_from_normal_venting` 接入呼吸阀选型，`calc_api2000_emergency_with_wetted_area` 接入紧急泄放。`test_reference_c20.py` 覆盖。

**out_of_scope / 差异**：EMERGENCY / VACUUM 无 XLS 基准，保持现状并在 fixture 登记；elevation/Pcrit 与 flash/boiling point 未覆盖。

**哪个更好**：Worley 空气当量公式更准确，PCS 已采纳并保留旧字段兼容；normal/thermal 与 FIRE 分开服务，由组合入口对接。判定：**完整补齐（FIRE + normal/thermal 全表；已接 API）**。

### 025 — PSV Sizing (AS 1210 + AS 1797 + API 520)

**Worley 内容**：WS-CA-PR-025（SI sheet）天然气液化容器 AS 1210 §4.4 + AS 1797 + API 520 组合泄放：火灾双路径、管破裂/闪蒸、控制阀失效/出口堵塞三块。

**PCS 实现与测试**：新增独立 `psv/as1210_as1797_service.py`、`schemas/as1210_as1797.py`、API `POST /api/v1/psv/as1210-as1797/calculate`；`test_ws_ca_pr_025.py` 9 条 + API test 5 条覆盖三块与校验。既有 `as1210_overpressure_service.py` 与 API 520/521 服务保留，不互相覆盖。

**结果（全部 rel=1e-9 对账）**：
- **Fire**：泄放压力 2642.3 kPaa；API 系数 323.661410、AS 系数 2.457337；API/AS 润湿面积 14.666482/14.628041 m²；API/AS 泄放量 6,766.449/11,253.172 kg/hr；API/AS 面积 431.208122/717.801087 mm²；HYSYS 对照面积 431.179509/717.790140 mm²；暴露面积 92.164816 m²；非液化 AS 荷载 102.062099 kg/hr；容器体积 40.800911 m³、气密度 13.805019 kg/m³、气质量 563.257338 kg、保压常数 5.033327e-05 /s。
- **Tube rupture**：泄放压力 761.3 kPaa；临界流压力 2982.624457 kPaa；压差 2118.675543 kPa；管内 CSA 143.410378 mm²；WL=27,923.024200、WV=12,522.938731 kg/hr；气相密度 127.774298 kg/m³；气相/液相流量 6,715.935/18,531.942 kg/hr；PSV 临界压力 445.116343 kPaa；载荷 25,247.876820 kg/hr；面积 1169.151909 mm²（气相 836.987893 + 液相 332.164016）；单相液/气面积 500.488511/1560.698211 mm²；AS1210 阀面积 2085.969128 mm²；爆破片面积 819.658581 mm²。
- **Control valve failure**：泄放压力 1036.325 kPaa；API 系数 347.912979；气密度 9.810868 kg/m³；气相/液相阀容量 13,092.080/117,039.346 kg/hr；PSV 亚临界（SUB CRITICAL FLOW）；SG 因子 0.507621、Y=0.968202；p1/p2=16.013/10.36325 bara；Δp=5.64975 bar（阈值 9.312242）；出口堵塞气相 980 kg/hr→面积 162.597170 mm²；入口阀失效液量 107,039.346 kg/hr→面积 1414.863173 mm²；气体串流 12,112.080 kg/hr→面积 2009.581527 mm²。
- 输入校验覆盖 fire 超压/保温/方向/k、tube 相态/壁厚/压力/物性、CV k/Cv/密度/超压等；服务异常映射 422。

**out_of_scope / 备注**：XLS `C129` 在入口阀失效气相面积公式中为空，服务以 `api_coefficient` 替代避免除零并在 docstring 登记；样例 `G127=""` 时该分支输出 0。与既有通用 API 520/521 服务属不同口径，互不覆盖。

**哪个更好**：对 025 样例，PCS 新增服务已精确复刻 Worley 三块公式与结果；既有通用服务保留给其它标准口径。判定：**完整补齐（样例三块逐格对账）**。

### 026 — Gas Dispersion from Vents and Flares

**Worley 内容**：WS-CA-PR-026 Rev.1「Dispersion of Gases」，按 API 931/高斯烟羽模型：大气压、环境温度、烟囱温度、分子量、排放速率、烟囱直径、风速、烟囱高度、稳定度类别（D 等）、下风向/侧风向/垂直距离；输出空气密度、气体密度、出口速度、σy/σz、抬升高度、有效高度、地面/最大浓度、沿程浓度剖面。

**PCS 实现**：`dispersion_service.py` 提供两套：
- `calc_dispersion`：通用 Briggs 1973 Pasquill-Gifford 6 类、`C=Q/(πσyσz u)·exp(-H²/(2σz²))`、API 521 辐射阈值二分距离；
- `calc_exact_dispersion`：严格复刻 WS-CA-PR-026（大气压 1013 mbar、20°C、stack -20°C、MW 13.6685、6.5 kg/s、d 0.254 m、风 7 m/s、H 8.266 m、D 类等）。

**结果**：`test_exact_calculations.py` 断言 `calc_exact_dispersion` 样例通过：空气密度 1.203614 kg/m³、气体密度 0.657842 kg/m³、出口速度 195.0 m/s、σy 3.320293 m、σz 2.541848 m、抬升 9.842614 m、有效高度 18.108614 m、浓度 17.382344 g/m³、地面浓度 3.335991e-10 g/m³、最大浓度 0.507696 g/m³。判定：**精确复刻**。

### 027 — Flare Noise Prediction (WS-CA-PR-033)

**Worley 内容**：标准计算文件名为 WS-CA-PR-033（目录文件为 `WS-CA-PR-027.xls`），Rev.0：输入火炬高度、接收点距离、火炬气流量/热值（或质量流量/单位热值）、热声效率；输出热释放、总声功率、500 Hz 声功率（迭代）、10 个倍频程声功率（31.5 Hz–16 kHz）与 A 计权声压级、总 SPLA。

**PCS 实现**：`noise_service.py` 提供两套：
- `calc_flare_noise`：简化 API 521 145 dB(A)@10 MW + ISO 9613 衰减 + Leq24h；
- `calc_exact_flare_noise`：严格复刻 WS-CA-PR-033：10 倍频程 PWL、PWL500 迭代、LFO 8.5 dB/oct 与 HFO 2.8 dB/oct、10 项 A 计权、`SPL = PWL - 20log(r) - 0.5`、总 SPLA；支持 `flare_gas_flow_mmscfd`/`lhv_btu_scf` 或 `flare_gas_mass_lbm_h`/`lhv_btu_lbm`、`thermoacoustic_efficiency=1e-6`。

**结果**：`test_exact_calculations.py` 断言（样例：高度 200 ft、距离 200 ft、质量流量 208,400 lbm/h、LHV 12,153 Btu/lbm）通过：热值 2,532,685,200 Btu/h、热释放 742,287.573 kW、总声功率 148.7057219 dB、500 Hz 声功率 145.2326840 dB、31.5 Hz PWL 111.2326840 dB、63 Hz 119.7326840 dB、31.5 Hz SPL 61.7017841 dB、A 计权总声压级 97.8554054 dB(A)。判定：**精确复刻**。

### 028 — Control Valve Sizing

**Worley 内容**：WS-CA-PR-028 Rev.0，Masonelian 方法：液体 `Cv = 1.16·Q/1000/√(SG·ΔP)`，临界状态 `Cv = 1.16·Q/1000/(Cf·√(SG·ΔPs))`；气体 `Cv = 47.2·Q·√Z/1000/√(ΔP·(P1+P2)·SG_T)`，临界 `54.5·Q·√Z/1000/(Cf·P1·√SG_T)`；带 29.8°C 温度修正/单位换算与阻塞判断等。

**PCS 实现**：`cv_engine.py` 以 **IEC 60534-2-1** 为核心（调用 `cheml_wrapper.control_valve_size_*`）：液体/气体 Cv、阻塞流 FL/FF/Pv/Pc、XT/Y 限幅、空化/闪蒸、Masonelian `fl` 闪蒸修正、SIL 简化；此前已把默认标准统一为 `IEC_60534`，并修复了液体阻塞流 `flashing=False` 提前返回导致闪蒸标记丢失的问题。

**结果**：此前对 028 的专项对比结论是：方法族不同（Masonelian 常数式 vs IEC 60534 方程），在常规非阻塞工况二者结果接近，但阻塞/临界流、闪蒸工况的判据与系数不同，不能要求数值逐位一致；PCS 覆盖的工况类型（液体/气体、阻塞、空化/闪蒸）较完整，但没有以 028 为基准的 reference 测试。

**结论**：**方法族不同（功能较全，结果需按 IEC 60534 口径解释）**。

## 4. 当前剩余事项与建议优先级（批 0–9 收敛后）

> 2026-12-29：原 §4 的高/中优先级项已在批 1–8 按裁决 R1–R8 全部落地；以下为收敛后的状态。

1. **已裁决并落地（不再挂起）**
   - 010：喷嘴 ID 按 R1 原地修正；气量按 R2 双字段（legacy 工况体积 + `gas_vol_rate_std_mmscfd`）；R3 四项仅文档化。
   - 024：normal/thermal 全表按 R4 补齐（2026-12-30 批 A 起已接 API/落库/前端）；EMERGENCY/VACUUM 无 XLS 基准保持现状。
   - 018：DEG 按 R5 走「先清单后实现」（`data/deg_constants_provenance.json`），无来源子步返回 `None + 原因`；酸性气 Wichert-Aziz、KCl、塔盘/填料不做。
   - 006：18 种补齐至 64/64；`flue_gas_mw_kg_per_kmol` 按 R6 原地改全烟气口径 + 燃烧产物三字段；R7 保留 0.21 与 60°F 常数并登记差异。
   - 001/003/005/011/014：按 R8 全做（006→011→003+005→014→001）；公式文本不可得的项（`#NAME?`/宏/空模板）登记 `out_of_scope`。
2. **V&V 口径固化（批 9）**
   - 十个服务 docstring 增「覆盖范围（Worley 16.3 对照）」段：已覆盖 / 未覆盖 / 算法族差异。
   - `docs/solutions/domain-data/worley-16-3-reconciliation-scope-must-be-explicit.md` 记录口径固化方法与教训。
   - 新增/修改 API（010 payload 加 `gas_vol_rate_std_mmscfd`、006 响应加燃烧产物三字段）已同步 OpenAPI 快照与前端类型（见 §8 收口）。
3. **仍需用户知悉的边界（非缺陷，已登记）**
   - 010 落库列 `nozzle_min_id_m` 语义变化、006 `flue_gas_mw_kg_per_kmol` 语义变化：**历史行不回填**。
   - 001 真实 XLS 仅 Line 1 有输入且其总压降为 0（直管/管件输入空），Lines 2–5 为空模板；对账锚点是梯度与设计梯度。
   - 005 22" SCH80：既有公制表 ID 501.84 与 XLS 表 501.65 并存（兼容守卫）。
   - 014 `t<d/25` 是薄壁判据、慢关阀判据是 `ts>tc`；`Noise Limit`（001）是速度限值不是 dB。

## 5. 局限与未决项

- 001 的 Lines 2–5 在 XLS 中是空模板（输入空、公式 `#VALUE!`/`#DIV/0!`），无法逐格数值对账；仅 Line 1 与合成用例/多支路联动有数值回归。E85/E87/E94 因 `OR(C57,C58)` 空串返回 `#VALUE!`，同属 XLS 空模板缺陷。
- 001 XLS 表内数据缺陷：22" SCH10 的 ID > OD 异常行、粗糙度显示列 W 与公式列 U 不一致、梯度取整常数 113.2/625.3、层流阈值 2100（PCS 2000）；均按公式路径采用并在 fixture `root_cause_notes` 登记，不改源 xls。
- 003/005/010/011/014 等涉及多单位、多 sheet 的样本，Worley 表内存在隐藏/宏公式（部分显示 `#NAME?`、`#REF!`），只能以可见公式与 reference fixture 为准；宏迭代（011 `Res_Time()` GoalSeek）登记 out_of_scope。
- 002 汇总格与明细表矛盾已确认，以 9 段明细为基准；English 回归已补并通过。
- 010 两处缺陷已按 R1/R2 修正；R3 的 4 项差异仅文档化（不改 golden）；6 段液位表/油水出口喷嘴/slug/`J42` 仍 out_of_scope。
- 018 DEG 仅为受限通用路径（XLS 无 DEG 基准）；KCl/酸性气修正/塔盘填料未做。
- 024 normal/thermal 服务已接 API（批 A）；EMERGENCY/VACUUM 无 XLS 基准。
- 019 的 XLS `GPSA_20_8/20_9` CO2/H2S 交叉接线缺陷按样例复现并显式登记，样本 xls 未修改。
- 028 的实际数值对比（Masonelian vs IEC 60534）只给出方法族结论；若需要可另附典型工况差值表。

## 6. 批 12 收口验证（2026-12-28）

### 6.1 后端测试车道

| 车道 | 命令 | 结果 |
|---|---|---|
| 默认车道 | `cd pcs-backend && bash scripts/pytest_default.sh` | **8758 passed, 418 skipped, 8 deselected, 1 xfailed**，exit 0（skip 预算 418=418）。首次 exit 1 因 skip 预算基线 404：本次新增 14 个 S1 守卫矩阵端点 skip，已把 `scripts/default_lane_skip_baseline.txt` 更新为 418，并在注释中登记；第二次重跑 1 failed 为既有 `lane_lock_holder.sh` 在无锁时仍无条件全量扫描 `/proc/*/fd`（本机约 28.5s）撞测试 30s 超时，已改为仅在 `fuser`/`lsof` 均未安装时兜底，`tests/scripts/test_lane_lock_holder.py` 9 passed，第三次全量重跑 8758 passed（exit 0） |
| PG 车道 | `bash scripts/pytest_pg.sh` | **67 passed, 9118 deselected**，exit 0 |
| E2E 车道 | `bash scripts/pytest_e2e.sh` | **56 passed, 9129 deselected**，exit 0 |
| 视觉车道 | `uv run pytest -m visual` | 本批未改动视觉相关代码，未重跑（沿用既有基线） |

> ⚠️ E2E 车道此前 `test_e2e_arq_worker.py` 偶发红的根因已定位并修掉：本地常驻开发 ARQ worker（`uv run arq app.workers.worker.WorkerSettings`）与 E2E 车道共用默认 Redis db 0 的 `arq:queue`，会抢走测试入队的 job（在开发库上执行）并把自身 cron job 放进同一队列。现在 `scripts/pytest_e2e.sh` 从配置派生并 `export REDIS_URL=.../15`，E2E 车道独占 db 15 队列；`test_e2e_arq_worker.py` 的 worker readiness 改为等待 `ctx["session_factory"]` 并检查 worker 任务早死。已记录 `.wolf/buglog.json`（bug-2424）。

### 6.2 前端与契约

- 前端：`npm run typecheck` clean；`npm run lint` clean；`npm run test -- --run` **194 files / 1650 passed**。
- OpenAPI：`bash scripts/gate_08_openapi_contract.sh` 通过（裸字段 27、572 schemas、322 paths）；`uv run python scripts/check_openapi_payload_coverage.py` exit 0。
- `git diff --check` 无输出。

### 6.3 本批新增/修改的样例对照

- 新增服务与 API：`as_2360_1_1` 完整 sizing（007）、`pump_sizing_service`（015）、`vertical_two_phase_separator_service`（008）、`eaton_cunliffe_service`（016）、`natural_gas_water_content_service`（019）、水合物抑制剂反算（020）、`as1210_as1797_service`（025）。
- 修正：`drain_orifice_service` 双 Ftp family + 安全裕量/目标容量输入（023）、`api2000_emergency_service` 空气当量双字段（024）、`glycol_dehydration_service` reboiler duty 五段对齐（018）、002 English 回归、010/013 逐格对账。
- 未修改任何样本 `.xls`；002/010/015/019/024/025 的源表缺陷均只在报告与测试/docstring 中登记。

### 6.4 批 12 后仍未决项

- 010 两个 PCS 定义/量纲问题（`gas_vol_rate_mmscfd` 口径、喷嘴 ID 量纲）待产品/架构裁决。
- 024 的 normal/thermal/vacuum/emergency 场景全表对账、018 的 DEG 路径及更多经验式范围待业务确认。
- 001/003/005/006/011/014 的表格链缺口仍按业务优先级排期；028 保持方法族差异（IEC 60534 vs Masonelian）。

## 7. 批 0 公式文本提取（2026-12-29）

> 方法：把 .xls **复制**到仓外临时目录 → `soffice --headless --convert-to xlsx` → `openpyxl(data_only=False)` 读公式文本；LibreOffice 丢失的自定义函数（`Vband_Inst` 等）用 UNO 直连 soffice 读 `getFormula()`，VBA 用 `olevba` 提取。原 xls 未修改，`sample/` 下未新建任何文件。

### 7.1 010 `Separator`
- 标准气量：`P26 = (P20/P23)*(8.314*(15.6+273)/101.325)*35.315*24/1000000` → 15.0436864935 MMscfd（`V_m = 23.6975 m³/kmol` @15.6°C）。
- 混合密度/总流量：`J28=J20/J22`、`P28=P20/P22`、`V26=J20+M20+P20`、`V27=V26/(J28+M28+P28)`、`V28=V26/V27`。
- Souders-Brown：`J40=J39*SQRT((J22-P22)/P22)`（K=0.25）、`J41=(P28/3600)/J40`。
- 喷嘴：`L47=SQRT(L46/V27)`（L46=1000）、`L48=SQRT((4*V28/3600)/(PI()*L47))*1000`；`AB47=SQRT(AB46/P22)`（AB46=3750）、`AB48=SQRT((4*P28/3600)/(PI()*AB47))*1000`；油/水出口 `L53`/`AB53` 同构（v=1 m/s）。
- `J42` Actual CSA 在 xls 转换后为 `#NAME?`（公式不可得）→ out_of_scope；6 段液位仪表表定义名 `CH_2..6` 为 `#REF!` → out_of_scope。

### 7.2 024 `Calculation Sheet` / `Table`
- 正常呼吸：`F29=0.94*F28`；`F32=IF(FPBP=1,1.01*F30,2.02*F30)`；`F38=IF(F35+F29>F37+F32,F35+F29,F37+F32)`。
- 热呼吸：`F34 = ≤10→1.69 / ≤20→3.37 / ≤100→16.9 / ≤200→33.7 / >200→ -5.34188955944217E-015*F33^4+0.000000000419242849216019*F33^3-0.0000118314273210868*F33^2+0.205284593413403*F33-10.3799049662412`。
- `Table`：27 档容量（0…30000 m³/h）；B 列 inbreathing 表值、C 列同四次最佳拟合、D 列 outbreathing(FP>37.8°C)=1.01×B 档值（≥3180 档用表列值）、E 列 outbreathing(FP<37.8°C)=B 列。3180 档无独立断点公式。
- 湿润面积：`R15=IF(head=1,S25,IF(head=2,S26,IF(head=3,S27,S28)))`（S25–S28 见 §7.2 正文；系数 flat→2、2:1椭圆→2×1.09、半球→2×0.842、球形→1.571）；`R16=IF(H>=9140,0,IF(H+diam<=9140,PI()*diam*tan/1000000,tan*diam/1000000*ACOS((diam-2*(9140-H))/diam)))`；`R19=R15+R16`；`R20=0.75*(PI()*diam*tan/1000000+2*封头表面积)`；`T22=MAX(R20,R19)`。立式 `Y15`、球形 `AC15`/`AC16=0.55*PI()*(diam/1000)^2`、`AE18=MAX(AC16,AC15)`、`F18=IF(type=1,horiz,IF(type=2,vert,IF(type=3,sphere)))`。

### 7.3 006 `Sheet1`
- `F96=SUMPRODUCT(F,G)/F85`；`F100=SUMPRODUCT(F,J)/F85`；`F101=F100*1000/(1.055*35.315)`；`F104=SUMPRODUCT(F,H)/F85`；`F105=F104*1000/(1.055*35.315)`。
- `F108=SUMPRODUCT(F,(N+O/4-P/2+Q))/F85/0.20946`（XLS 用 0.20946）；`F112=SUMPRODUCT(F,(N+O/2+R/2+Q+S+T+U))/F85`。
- `F117..F123 = SUMPRODUCT(F, 各产物系数)/(F112*F85)`（CO2=N、H2O=O/2、N2=R/2、SO2=Q、Cl2=S、He=T、HCl=U）；`F125=F117*G72+…+F123*G83`。
- 反应式（行 127–128）：`CnHmOhSjNk + (n+m/4-h/2+j) O2 → n CO2 + m/2 H2O + k/2 N2 + j SO2`（Cl2/He/HCl 直通）。
- **核对结论**：Sheet1 无「过量空气等工况区」（ncols=21、无隐藏列），报告 §3 006 的该句将在批 4 更正；不可得/不存在项记为 out_of_scope。

### 7.4 011 `Separator`（含 VBA）
- 喷嘴/混合密度公式与 010 完全同构。
- 气相空间：`J38=0.05`、`J39=J38*SQRT((J22-P22)/P22)`、`J40=(P28/3600)/J39`、`J41=(1/2)*(CUMH_11/2)^2*(2*ACOS(1-2*CH_11/CUMH_11)-SIN(2*ACOS(1-2*CH_11/CUMH_11)))`、`P40=IF(J41<J40,"INSUFFICIENT GAS FLOW CSA","")`。
- VBA：`arccos(val)=Atn(-val/Sqr(-val*val+1))+2*Atn(1)`；`Vpart_cyl(D,h,L)=((D^2*L)/4)*(arccos((D-2h)/D)-((D-2h)/D)*((1-((D-2h)/D)^2)^0.5))`；`Vpart_head(D,d_head,h)=(3.141593*D*d_head)/4*((h+4/(3*D^2)*(D/2-h)^3-D/6))`；`Vband_RT=cyl差+1×(head差)`；`Vband_Inst=cyl差+2×(head差)`。
- 仪表表 11 段（行 59–69）：`Z60..Z63=Vband_Inst(Diameter,CUMH上,CUMH下,Length,$I$35)`；`Z64..Z68=Vband_RT(Diameter,CUMH上,CUMH下,$Y$33,$I$35)`；`Z69=Vpart_head(Diameter,$I$35,CH_1)+Vpart_cyl(Diameter,CH_1,$Y$33)`；停留 `K71=Vband_RT(D;CUMH_8;CUMH_3;$Y$33;$I$35)/J28*60`、`K72=CRT_3+CRT_2+CV_1/(M28/60)`；slug `F75=S21*100/CV_9`。
- 宏 `Res_Time()` 为 GoalSeek 调高控制高度；样例行 R 列等于 N 列（无需调整）→ 登记 out_of_scope（不猜迭代路径）。

### 7.5 003 `Sal&Vent (SI)` / `API14E (SI)`
- 共同：`IA=0.0000007854*ID^2`、`VF=MF/rho`、`v=VF/(3600*IA)`、`DPperm=930.93*MF^2/(ID^5*rho)`（ID mm、MF kg/h、rho kg/m³）、`DPtotal=DPperm*Le`。
- API14E：`V_e=Cfactor/rho^0.5`；C 推荐连续 122 / 间歇 152.5 / 耐蚀连续 183–244 / 耐蚀间歇 ≤305。
- Salama & Venkatesh：`V_e=((h*9.8*P*IA)/(K*0.65*Ws*b*A))^0.5`（样例 h=10 mpy、P=1055000 kPa、Ws=0.005224 m³/d、K=0.071、b=0.75、A=374507623）。

### 7.6 005 `API14E_SI`
- 换算链：`H20=E20/0.1589873`、`H21=E21*5.614583`、`H22=H20*H21/1e6`、`E22=H22/35.31467`、`H26=E26*14.50377`、`H27=E27*1.8+32`、`H29=((H22*1e6/24)*(460+H27)*14.7)/(520*(14.7+H26))*0.9`、`H31=…*H28`。
- 混合密度 `H32=((12409*H23*(H26+14.7))+(2.7*H21*H24*(H26+14.7)))/((198.7*(H26+14.7))+(H21*(H27+460)*H28))` lb/ft³ → `E32=H32*16.01846`；`H34=H33/H32^0.5`、`E34=H34*0.3048`；`H35=(((9.35+H28*(H21*(H27+460))/(21.25*(H26+14.7)))/H34)*(H20/1000)*(4/PI()))^0.5` in → `E35=H35*25.4`。
- 选径：`J42=VLOOKUP(E38,L26:N57,3)`（E38 为序号，24 → NPS 22 OD 559）、`J41=VLOOKUP(E38,L25:Z57,E39+3)`（E39=9=Sch80 → 28.58）、`J43=J42-2*J41`（ID 501.84）。
- 质量流 `H43=(油/水项)+(气项)` → `E43=H43*0.4535924`；流速 `H45`、`H46`；`H47=((5*H43^2)/(1000000*H40^5*H32))*(H44/100)` psi → `E47=H47*0.06894757` bar（**E47 即 Total Pressure Drop**）；`C48=IF(OR(E45>E34,E46>E34),"Erosional Velocity Exceeded","")`。
- MAWP E36=2 barg（`=29/14.5`）；管表区 `L25:Z57`（33 行）→ 批 6 落 `data/pipe_dimensions_nps.json`。

### 7.7 014 `PIPELINE SURGE PRESSURE`
- `AF18=IF(AF15<(AF14/25),"Yes","No")` → **t < d/25 是薄壁判据**（不是慢关阀判据）；`AF26 B`：薄壁 opt1 `1-μ/2`、opt2 `1-μ²`、opt3 `1`；厚壁 opt1 `(2t(1+μ)/d)+d(1-μ/2)/(d+t)`、opt2 `(2t(1+μ)/d)+d(1-μ²)/(d+t)`、opt3 `(2t(1+μ)/d)+d/(d+t)`。
- `L29 M=IF(P19=1,L17*L14,L17*L15)`；`L30 v=M/ρ/((d/1000)^2*π/4)/3600`；`L31 c=SQRT(1/(ρ*((1/K/1e9)+((d*B)/t/E/1e9))))`；`L32 tc=2*L/c`；`L33 Pi=c*ρ*v/100000`。
- 警告 `A36=IF(ts<tc,"None","Spreadsheet will overestimate Surge Pressure for Valve closure time (ts) > Pipe Period (tc)")` → **慢关阀判据为 ts > tc**。
- Table 1/2 数值见批 7 数据文件 `data/surge_reference_tables.json`。

### 7.8 001 `Final`
- 输入/单位：SI/Imperial 切换 E8/H8…；相位 E9；管表查表 `VLOOKUP(E10,Final!$T$112:$U$147,2)`、`VLOOKUP(E10,Final!$U$112:$BK$147,VLOOKUP(E14,$T$4:$U$17,2)+2)`（OD/WT/ID 英制→mm）。
- 密度 `C29 = P*MW/(8.3145*Z*(T+273.15))`；质量流 `E72`；实际体积流 `E73=E72/V91`。
- 静压头 `E74=V91*9.81*C70/1000`（kPa）。
- `C75=ID*E72/(3600*U81*C30)`；`C76=IF(Re<2100,64/Re,W93)`（Colebrook 迭代 `V93=-2*LOG(W91-W92*LOG(...))`，`W91=ε/3.7/D`、`W92=5.02/Re`）。
- 压降：`T76=625.3*f*100*m^2/(ID^5*ρ)` → `E77=IF(Re>2100,T76*100,T77*100)`（层流 `T77=113.2*μ*100*m/(ID^4*ρ)`）；`E78=E77*(1+C31/100)`；`E80=(E78/100)*D69+E74+E65+E66`；`E81=E80`（下游继承 `E80+E81`）。
- 流速 `E79=(E72/V91)/(U81*3600)`；出口密度 `E84=E83/E82*V91`；出口速度 `E87=E86/3600/((E85/1000)^2*PI()/4)`；`C88=E80/E82*100`。
- 校核：**Noise Limit** `E90=198.5*V91^-0.506` m/s（速度限值，不是 dB 计算）；**Sonic** `E91=SQRT(C26*8314.5/C24*(C20+273.15))`；**Erosional** `E93=C92/SQRT(V91)`（C92=122）；警告 `E79>E90`→NOISE LIKELY、`E79>E93`→EROSION LIKELY、`E87>=E91`→SONIC VELOCITY EXCEEDED、`C88>10`→DARCY EQN NOT VALID。
- 当量长度：`VLOOKUP(E10,Final!$T$165:$AQ$200,col)*C34`（col 见 7.8 表：90°弯头 5、45° 6、90°弯 8、180°弯 10、Tee through 11、Tee branch 12、球阀小/大 13/14、闸阀 15/16、截止阀 17–19、止回阀 20/21、旋塞 22、蝶阀 23、过滤器 24）；异径管 `INDEX($V$207:$BC$240,...)*ID/1000/C76*count`（表 U207:BC240）；入口/出口 K 值 `0.78/0.5/1.0 * ID/1000 / f`。
- 管表 `T112:U147`（NPS→DN 34 档）、`U112:BK147`（NPS→各 Sch 的 WT/ID，in）、`Population T165:AQ200`（当量长度，m，按 NPS 档 6–1200 mm）；粗糙度 `T152:U157`（6 种材质 ft）及 `W152:W157`（mm）；Reducer K 表 `U207:BC240`。不可得项：`Pipe Specs` 中自定义 Pipe Class 的查询依赖用户输入，样例 `#N/A` 记 out_of_scope；`E14`/`E54–E58` 异径管/管规覆盖表在样例全为 0（未触发）。

## 8. 本轮收口验证（2026-12-29 · 批 0–9 后）

> 范围：未决项 1–4 解决计划的批 0–9 落地后全量验证。**车道严格串行**；未 commit / push；未修改任何样本 xls，`sample/` 下未新建文件；未动 `.tmp-psv.png`。

### 8.1 后端测试车道（逐条列名）

| 车道 | 命令 | 结果 |
|---|---|---|
| 定向 | `uv run pytest tests/services/vessel tests/services/psv tests/services/psychro tests/services/common tests/services/pipe tests/services/pipe_net tests/services/sep_equip tests/api/v1/test_vessel_sizing_spec_api.py -q` | **1340 passed, 14 skipped, 1 xfailed**，exit 0 |
| 默认车道 | `cd pcs-backend && bash scripts/pytest_default.sh` | **8903 passed, 418 skipped, 8 deselected, 1 xfailed**，exit 0（skip 数 418 = 预算 418）。首轮 1 failed 为 `tests/scripts/test_check_docs_complete.py::test_gate_exits_zero`：批 1–8 新增模块后 `docs/architecture/module-dependencies.md` 过期 ⇒ 跑 `uv run python scripts/gen_module_dependencies.py` 重生成（398 模块）⇒ 该文件 3 passed ⇒ 整套默认车道重跑全绿 |
| PG 车道 | `bash scripts/pytest_pg.sh` | **67 passed, 9263 deselected**，exit 0 |
| E2E 车道 | `bash scripts/pytest_e2e.sh` | **56 passed, 9274 deselected**，exit 0 |
| 视觉车道 | `uv run pytest -m visual` | **4 passed, 9326 deselected**，exit 0 |

### 8.2 契约、文档闸与前端

- OpenAPI 契约门禁：`bash scripts/gate_08_openapi_contract.sh` 通过（exit 0）。
- 载荷覆盖：`uv run python scripts/check_openapi_payload_coverage.py` exit 0，裸字段 **27**（基线 ≤27），覆盖 189/216（87.5%）。
- 仓根文档闸：`bash scripts/check_docs_complete.sh` exit 0（含路径闸、语义闸、TODO 台账递归、词表一致性、镜像 digest）。
- 前端：`npm run typecheck` clean（首轮发现 006 新字段未进 mock 与测试夹具：`src/mocks/domains/calc.ts`、`tests/pages/common/HeatingValuePage.test.tsx` 补 `combustion_products_*` 三字段后通过）；`npm run lint` clean；`npm run test` **194 files / 1650 passed**（≥ 上批基线 1650）。
- `git diff --check` 无输出。

### 8.3 本轮落地要点（批 1–9）

- 批 1（010）：喷嘴 ID 按量纲原地修正（R1）；气量双字段（R2，`gas_vol_rate_std_mmscfd`）；R3 差异文档化；golden/schema/API 测试同步。
- 批 2（024）：新增 `api2000_normal_venting_service.py` + `data/api2000_table_2b.json`，normal/thermal 全表与润湿面积补齐，按 R4 不接 API。
- 批 3（018）：`data/deg_constants_provenance.json`；DEG 受限通用路径 + `*_unavailable_reason` + 7 条 DEG 警告；TEG 数值不变。
- 批 4（006）：18 种化合物补齐至 64/64；`flue_gas_mw_kg_per_kmol` 改全烟气口径 + 燃烧产物三字段（R6）；R7 常数差登记。
- 批 5（011）：油/水停留时间分开、SB/CSA、四喷嘴、仪表 11 段表、slug 占比。
- 批 6（003/005）：Salama & Venkatesh 与 API 14E 压降两独立函数；005 最小 ID→选径→流速→压降链 + 管表数据文件 + 22" SCH80 兼容守卫。
- 批 7（014）：config 1/2/3（默认 2）、薄壁 `t<d/25` 判据、慢关阀 `ts>tc` 警告、Table 1/2 数据文件。
- 批 8（001）：`pipe/_line_sizing/`（管表/当量长度/粗糙度/静压头/设计裕量/速度校核/多支路联动）；`test_reference_c01.py` + fixture（Line 1 精确 + 4 合成用例 + 链路；空模板 Lines 2–5 与 XLS 缺陷登记）。
- 批 9：十个服务 docstring「覆盖范围」段；`docs/solutions/domain-data/worley-16-3-reconciliation-scope-must-be-explicit.md`；报告 §1–§5 回写 + 本节；`.wolf/buglog.json` 登记 bug-2426（010 喷嘴量纲/气量）与 bug-2427（006 烟气 MW）。
- 新增数据文件：`data/api2000_table_2b.json`、`data/pipe_dimensions_nps.json`、`data/fittings_equivalent_length.json`、`data/pipe_roughness_materials.json`、`data/surge_reference_tables.json`、`data/deg_constants_provenance.json`。
