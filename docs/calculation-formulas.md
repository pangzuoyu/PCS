# PCS 各模块计算公式参考

> 依据：`pcs-backend/app/services/` 当前实现（2026-12-30，`main`）。
> 口径：公式、常数与标准引用均以代码/docstring 为准；代码未注明来源的标为「代码未注明」，
> 不代表该公式没有标准出处。证据路径相对 `pcs-backend/app/services/`（API 路径除外）。
> 标准原文的逐条核对请以对应模块测试与 `docs/reports/` 对账报告为准。

## 0. 通用说明

### 0.1 第三方库与版本

版本锁定见 `pcs-backend/pyproject.toml`（精确版本）：

| 库 | 版本 | 主要用途 |
|---|---|---|
| `fluids` | `1.3.1` | 流体力学/物性（管路摩擦、two-phase、控制阀、安全阀、泵、Souders-Brown 等），统一经 `chedl_wrapper.py` 封装 |
| `CoolProp` | `6.6.0` | 湿空气/水物性（`HumidAirProp.HAPropsSI` 等） |
| `thermo` | `0.6.1` | 化学物性、混合物闪蒸（`flash` 等） |
| `chemicals` | `1.5.2` | 化合物基础物性（分子量、临界参数、饱和蒸气压、黏度关联式等） |

### 0.2 参数来源记号

- **请求字段**：来自对应 API 请求体（`app/schemas/*.py`）。
- **CONFIG 表**：来自数据库配置资产/种子表（`compound_*_*` 等，见各条注明）。
- **常量**：代码内硬编码常数（本表列出数值）。
- **结果表/上游模块**：由其他计算模块落库结果派生。
- **流体库**：由 `fluids` / `CoolProp` / `chemicals` 等接口返回的物性。

---

## 1. 控制阀（CV）

入口：`POST /api/v1/cv/calculate`、`POST /api/v1/cv/as-2360-limit/calculate`、`POST /api/v1/cv/as-2360-sizing/calculate`。

### 1.1 液体工况 Cv（`CvEngine.calculate` / `_compute_Cv_liquid`）
- **作用**：液体工况 Cv 计算（不可压缩/阻塞/汽蚀/闪蒸判断）。
- **公式**：基础式 `Cv = Q·√(SG/ΔP)`（Q m³/h，ΔP bar）。阻塞判据 `ΔP ≥ FL²(Pc − Pv)/FF²`（`FF=0.96` 默认）；阻塞时 `Cv = Q·√(SG/ΔP_choked_bar)`，`ΔP_choked_bar = FL²(Pc−Pv)/FF²/1e5`。汽蚀/闪蒸：`Pv/P1 ≥ 0.5` → FLASHING；否则 `ΔP/P1 ≥ (FL/FF)²` → CAVITATION。
- **来源**：IEC 60534 类液体 Cv 式（代码未注明章节）；`FL` 默认 0.9。
- **参数**：`Q_m3h`、`SG`、`dP_bar`、`P1`、`Pv`、`Pc`、`FL`、`mu`、`FF`（请求字段；缺失相态参数由 `cv_phase_rules` 拦截）。
- **第三方**：首选 `fluids==1.3.1` → `fluids.control_valve.size_control_valve_l(..., full_output=True)`（经 `chedl_wrapper.control_valve_size_liquid_fluids`）并 `Kv_to_Cv` 换算；异常/缺少参数时回退上述自算公式。
- **证据**：`cv/cv_engine.py:112-226,510-675`；`cv/cv_phase_rules.py:1-64`；`chedl_wrapper.py:1142-1182`。

### 1.2 气体/蒸汽工况 Cv（`_compute_Cv_gas`）
- **作用**：可压缩气体/蒸汽工况 Cv，含阻塞流判定。
- **公式**：`x = ΔP/P1`；`Fγ = γ/1.4`；`x_choked = Fγ·x_T`；`Y = 1 − x/(3·Fγ·x_T)`（阻塞时钳至 `2/3`）；`Cv = Q_Nm3h / (N9·P1_bar·Y·√(x/(M·T1·Z)))`，`N9 = 0.0865`。
- **来源**：IEC 60534 气体 Cv 式（代码未注明章节）。
- **参数**：`Q_Nm3h`、`M`、`Z`、`γ`、`T1`、`P1`、`dP_pa`、`xT`（请求字段）。
- **第三方**：首选 `fluids==1.3.1` → `fluids.control_valve.size_control_valve_g(...)`（经 `chedl_wrapper.control_valve_size_gas_fluids`）；异常时回退自算。
- **证据**：`cv/cv_engine.py:234-346`；`chedl_wrapper.py:341-409,1185+`。

### 1.3 噪声 SIL 估算（`_compute_noise_sil`）
- **作用**：控制阀气动噪声声压级估算。
- **公式**：`SIL = 10·log10(Kc·ΔP_pa·Q_m3h) + 10.0`（偏移 `_SIL_OFFSET_DB=10.0`）。
- **来源**：代码未注明标准号。
- **参数**：`Kc`（请求/默认）、`ΔP_pa`、`Q_m3h`。
- **证据**：`cv/cv_engine.py:354-382`。

### 1.4 水的饱和蒸气压（回退）— `_water_saturation_pressure_kpa`
- **作用**：工况缺少 `Pv` 时按温度估算水的饱和蒸气压。
- **公式**：Antoine 两段 `log10(P_mmHg) = A − B/(C + T_C)`；低温段 `A=8.07131, B=1730.63, C=233.426`；高温段 `A=8.14019, B=1810.94, C=244.485`；`P_kPa = P_mmHg·0.133322`。
- **来源**：Antoine 方程标准常数（代码未注明具体文献版本）。
- **参数**：`T_C` °C（由请求工况带入）。
- **证据**：`cv/cv_engine.py:390-424`。

### 1.5 闪蒸/相态一致性校验 — `_validate_flash_consistency`
- **作用**：校验请求干度与压降后压力是否物理一致。
- **规则**：`x==0 且 P2<Pv` → 报错；`x>0 且 P2≥Pv` → 报错；`P1 < Pv·0.95` → 报错。
- **证据**：`cv/cv_engine.py:427-472`。

### 1.6 闪蒸修正与闪蒸蒸汽率（`flashing_correction`）
- **作用**：闪光工况下修正 FL，并估算闪蒸蒸汽质量流量。
- **公式**：
  - FL 修正：Masonelian 1973 `fl = FL·(1+0.5x)(1−x)/√(1−x²)`；Chapman & Jans `fl = FL·(1−x)²/(1−x²)`；Tong `fl = FL·√(1−x)`（x 为显式请求或 `ΔP/P1`）。
  - 闪蒸蒸汽率：`x_fraction = min((P1−P2)/max(P1−Pv,1)·0.05, 0.05)`；`rate = Q_m3h·(SG·1000)·x_fraction/3600`；`Pv ≥ P1` → `rate = Q_m3h·SG·1000/3600`；`P2 ≥ P1` → 0。
  - 阀库 `_VALVE_LIBRARY`：6 厂商 × 4 型号提供 `FL/FF/Cf`；`_validate_fl_ff` 要求 `0 ≤ FL < FF ≤ 1`。
- **来源**：函数名/常量名注明 Masonelian 1973、Chapman & Jans、Tong（代码未注明标准章节）。
- **参数**：`Q_m3h`、`SG`、`P1`、`P2`、`Pv`、`FL`、`FF`、`vendor`、`valve_model`、可选 `x`（请求字段）。
- **证据**：`cv/flashing_correction.py:135-443`。

### 1.7 AS 2360.1.1 差压上限校核 — `calc_as_2360_1_1_limit`
- **作用**：判断孔径/管径是否低于 AS 2360.1.1 限值并检查临界流。
- **公式**：`d_in = d/0.0254`；`d < 1 in` → 超限；声速 `a = √(γ·P1/ρ)`；临界压比 `r_c = (2/(γ+1))^(γ/(γ−1))`；`P2/P1 ≤ r_c` → 阻塞。
- **来源**：AS 2360.1.1（docstring）。
- **参数**：`d`、`D`、`γ`、`P1`、`P2`、`ρ`（请求字段）。
- **证据**：`cv/as_2360_1_1_service.py:101-171`。

### 1.8 AS 2360.1.1 孔板完整计算 — `calc_as_2360_1_1_sizing`
- **作用**：给定流量反算孔板直径 β，校核 AS 2360.1.1 限值。
- **公式**：
  - `Re_D = 4·q_m/(π·μ·D)`；压比 `t = (P1−ΔP)/P1`。
  - 取压方式 `L1,L2`：法兰 `L1=L2=1/D_in`；D 与 D/2 `(1, 0.47)`；角接 `(0, 0)`。
  - 流出系数 `C = 0.5959 + 0.0312β^2.1 − 0.184β^8 + 0.0029β^2.5·(10⁶/Re_D)^0.75 + min(0.039, 0.09L1)·β⁴/(1−β⁴) − 0.0337·L2·β³`。
  - 膨胀系数：气体 `ε = 1 − (0.41 + 0.35β⁴)·ΔP/(γ·P1)`；液体 `ε=1`。
  - β 不动点迭代：`d = √(q_m·√(1−β⁴)/(ε·(π/4)·C·√(2·ΔP·ρ)))`；`β_new = d/D`；初值 0.25，容差 `1e-12`，最多 100 次。
  - 压力损失 `δω = (1 − β^1.9)·ΔP`；最大流速 `4q_m/(ρ·β²·π·D²·C)`；声速 `√(k·P1/ρ)`。
  - 限值：`t≥0.75`、`Re_D≥31500.75`、`d≥12.5mm`、`D∈[50,1000]mm`、`β∈[0.2,0.75]`、角接 Re 5000/10000、法兰 `Re ≥ 1260β²D_mm`。
- **来源**：AS 2360.1.1（docstring）；C/ε 形式同 ISO 5167 类 Reader-Harris/Stolz 式。
- **参数**：`q_m`、`μ`、`ρ`、`P1`、`ΔP`、`γ`、`k`、`D`、`tapping`（请求字段）。
- **证据**：`cv/as_2360_1_1_service.py:301-527`。

### 1.9 CV 相态必填参数校验 — `missing_phase_params`
- LIQUID 必填 `Q_m3h, SG, dP_bar`；GAS/TWO_PHASE 必填 `Q_Nm3h, M, Z, gamma, dP_pa`。非公式，仅规则表。
- **证据**：`cv/cv_phase_rules.py:1-64`。

---

## 2. 限流装置（restriction）

入口：`POST /api/v1/restriction/calculate`、`/hem/calculate`、`/drain-orifice/size` 等。
说明：核心节流换算在 `chedl_wrapper.flow_meter_*` 自实现，非第三方库调用。

### 2.1 节流孔板 / 文丘里 / 喷嘴 — `RestrictionEngine.calculate`
- **作用**：按器件类型计算流出系数 C、膨胀系数 ε 与质量流量，并做阻塞判定。
- **公式**（`β = d/D`，`G = C·ε·(πd²/4)·√(2ρΔP)`；单器件阻塞 `ΔP/P1 > 0.5`）：
  - 孔板（docstring ISO 5167-2 Reader-Harris/Gallagher 三项截断）：`C = 0.5961 + 0.0261β² − 0.216β⁸ + 0.000521·(10⁶β/Re_D)^0.7`；`ε = 1 − (0.351 + 0.256β⁴ + 0.93β⁸)·ΔP/P1`。
  - 文丘里（ISO 5167-3/4）：`C = 0.99`；`ε = 1 − (0.65β⁶ + 0.002)·ΔP/P1`。
  - 喷嘴（ISA 1932 / ISO 5167-3）：`C = 0.9900 − 0.2262β^4.1 − (0.00175β² − 0.0033β^4.15)·(10⁶/Re_D)^1.15`；`ε = 1 − (0.7β⁴ − 0.3β⁸)·ΔP/P1`。
  - 多级：`per_stage = ΔP_total/stages`；单级阻塞判据 `per_stage ≥ 0.7·ΔP_total` 或单级所需压差 > per_stage；C/ε 取孔板式。
- **来源**：ISO 5167-2/-3（docstring、`standard_profile_code=ISO-5167`）。
- **参数**：`d`、`D`、`ΔP`、`P1`、`ρ`、`μ`、`γ`、流体名、温度（请求字段）。
- **证据**：`restriction/restriction_engine.py:34-102,345-495`；`chedl_wrapper.py:412-580`。

### 2.2 HEM 均相平衡两相流 — `calc_restriction_hem`
- **作用**：闪蒸工况下用 HEM 模型计算两相质量通量与出口干度。
- **公式**：`ρ_HEM = 1/(x/ρ_v + (1−x)/ρ_l)`；热力学修正 `F_t = √((1−x) + x·√(ρ_l/ρ_v))`；`G = C_d·A·√(F_t²·ρ_HEM·ΔP)`；出口干度近似 `x = clamp(1 − P_out/P_sat, 0, 1)`。
- **来源**：HEM 模型（代码未注明标准号）。
- **参数**：`x`、`ρ_l`、`ρ_v`、`C_d`（ORIFICE 0.62，其余 0.97）、`A=πd²/4`、`ΔP`、`P_out`、`P_sat`（请求/计算；`P_sat` 由 `flash_service.calc_pure_fluid_bubble_point_pa` 求，水用 IAPWS95，其他用 Wagner 方程）。
- **证据**：`restriction/restriction_engine.py:147-235`；`flash/flash_service.py:381-509`。

### 2.3 闪蒸校核 — `check_flashing`
- 调 `flash_service.calc_pure_fluid_bubble_point_pa(fluid, T_K)`；`P_out < P_sat` → 闪蒸，模型切 HEM；否则走 ISO 5167。默认 `WATER`、298.15 K。
- **证据**：`restriction/restriction_engine.py:238-306`。

### 2.4 排放孔板（闪蒸/临界流）— `calc_drain_orifice`
- **作用**：计算排放孔板最大流量与临界流判定。
- **公式**：`A=πd²/4`；热膨胀系数：GBT308 `F_tp = 1 − 0.0245·β^4.4`，ISO 5167 `F_tp = 1 + (k/2)·(2/(k+1))^((k+1)/(k−1))·β⁴`；临界压比 `r_c = (2/(γ+1))^(γ/(γ−1))`（γ 默认 1.4）；`P2/P1 ≤ r_c` → 阻塞；`v_max = √(2·ΔP_pa/ρ)`；`m_max = A·C_d·√Y_cr·F_tp·ρ·v_max`（默认 `C_d=1`、`√Y_cr=1`；`Y_cr² = (k/(k−1))·r^(2/k)·(1 − r^((k−1)/k))/(1−r)`）。
- **来源**：GB/T 308、ISO 5167。
- **参数**：`d`、`D`、`ΔP`、`ρ`、`P1`、`P2`、`γ`、`k`、`C_d`（请求字段）。
- **证据**：`restriction/drain_orifice_service.py:157-265,358-394`。

### 2.5 排放孔板反算尺寸 — `calc_drain_orifice_size`
- **作用**：给定质量流量反算孔板直径 d。
- **公式**：气体密度 `ρ = MW·P_kpa·1000/(z·R·T·1000)`，`R=8.314462618`；临界判据 `P2/P1 ≤ r_c`；`v_max = √(2ΔP/ρ)`；迭代 `d_new = d·√(W/m_max)`，`β=d/D`，初值 0.015 m，残差容差 `tol·W`（默认 `1e-6`），最多 50 次；同时按 GBT308 与 ISO 5167 两套 `F_tp` 计算；设计流量 `W = relief_flow·(1 + margin_pct/100)` 或 `target_mass_flow`。
- **参数**：`W`/`relief_flow`、`margin`、`P1`、`P2`、`T`、`MW`、`z`、`γ`、`k`、`D`、`ρ`（请求字段）。
- **证据**：`restriction/drain_orifice_service.py:288-630`。

---

## 3. 管道与管网（pipe / pipe_net）

入口：`pipe_calc.py` 12 入口（`/api/v1/pipe/<name>/calculate|results`）：line-sizing、line-sizing/chain、eaton-holdup、cunliffe-slug-catcher、api14e-erosion-velocity、api14e-pressure-drop、salama-venkatesh-erosion、api14e-pipe-size、api14e-pipe-chain、beggs-brill、wall-thickness-seamless、wall-thickness-welded；另有 `POST /api/v1/pipe/calc-chain|results|sizing`、`POST /api/v1/pipe-net/solve`、`POST /api/v1/pipe-net/surge-pressure/calculate`。落库/血缘（`finalize_calc_record`）不属公式，不展开。

### 3.1 单相管线水力计算（line-sizing / line-sizing/chain）
- **入口**：`calc_line_sizing(inp)`、`calc_linked_lines(inputs)`。
- **作用**：单相液/气管线压降、出口压力、流速限值校核；多支路串联继承上游出口压力与累计压降。
- **公式**：
  - Gas 无可覆盖密度时 `ρ = P_kPa·MW/(8.3145·Z·(T+273.15))`；`Q = m/ρ`（m³/h），`m = Q·ρ`；`μ(Pa·s) = μ(cP)×1e-3`；`v_in = (Q/3600)/(πD²/4)`。
  - Re/f/流态复用 `calc_pressure_drop`（L=100 dummy、无管件，取同源 `dp_total_kpa_per_100m`）。
  - 摩擦梯度（XLS 原样）：`Re>2100` 时 `ΔP/100m = 625.3·f·10000·m_h²/(D_mm⁵·ρ)` kPa/100m；否则层流 `= 113.2·μ_cP·10000·m_h/(D_mm⁴·ρ)` kPa/100m（常数 113.2/625.3 为 XLS 取整值）。流态判定复用 `calc_pressure_drop.flow_regime`：`Re<2000` 层流、`2000≤Re≤4000` 过渡、`Re>4000` 湍流（与 XLS 单阈值 2100 的差异已在模块 docstring 登记）。
  - 当量长度：K 法 `L_eq = Σ K_i·D/f·qty_i`；EQ_LENGTH 法查 `fittings_equivalent_length.json`（含换算 K 项 `k_based_length_k`）。
  - 压降：`ΔP_f = gradient·(L_straight+L_eq)/100`；`ΔP_f,design = ΔP_f·(1+margin/100)`；静压头 `= ρ·9.81·Δz/1000` kPa；`ΔP_total = ΔP_f,design + ΔP_static + Σ自定义项`。
  - 出口：`P_out = P_in − ΔP_total`；Gas `ρ_out = P_out/P_in·ρ_in`，Liquid `ρ_out=ρ`；`v_out = (m/(ρ_out·3600))/A`；`cumulative = 上一条 cumulative + ΔP_total`（linked 时）。
  - 限值：噪声 `v_noise = 198.5·ρ^-0.506` m/s；声速 `v_sonic = √(k·8314.5/MW·(T+273.15))`；冲蚀 `v_e = C/√ρ`（C 默认 122）。警告：`v_out≥v_sonic`→SONIC；`v_in>v_noise`→NOISE；`v_in>v_e`→EROSION；`ΔP_total/P_in>10%`→DARCY EQN NOT VALID。
  - 联动：`i>0 && linked_to_previous` ⇒ 入口压力 = 上一条 `P_out`。
- **来源**：内部参考计算表（XLS `Final` sheet Line 1，E 列；代码未注明公开标准）。
- **参数**：`fluid_phase`、`inlet_pressure_kpa`（绝压）、`viscosity_cp`、`inlet_temperature_c`、`inner_diameter_mm`/`nominal_size_mm`/`nominal_size_in`+`schedule`（查 NPS/DN 管表 `_line_sizing/tables.py`）、`roughness_m` 或 `pipe_material`、`mass_flow_kg_h` 或 `volumetric_flow_m3_h`、`density_kg_m3`、`molecular_weight`(kg/kmol)、`compressibility` Z、`gas_k`、`design_margin_pct`、`straight_length_m`、`elevation_change_m`（上为正）、`fittings`（K/eq_length_key/quantity）、`fittings_method`（K|EQ_LENGTH）、`pressure_drop_items_kpa`、`erosional_c_factor`（默认 122）、`linked_to_previous`；均为请求字段。
- **第三方**：无直接调用；f/Re 经 `calc_pressure_drop`→`chedl_wrapper`→`fluids==1.3.1`。
- **证据**：`pipe/_line_sizing/line_sizing.py:1-49,255-261,289-484,532-563`；`pipe_calc.py:315,377`。

### 3.2 单段/链式管道压降（pressure_drop + pipe_chain）
- **入口**：`calc_pressure_drop(seg, P1_pa, fluid_phase)`、`calc_chain(inp)`；API `POST /pipe/calc-chain`。
- **公式**：
  - `A=πD²/4`，`v=Q/A`；`Re` 调 `chedl_wrapper.reynolds_fluids`（要求 `100≤Re≤1e8`）。
  - 流态：`Re<2000` LAMINAR；`≤4000` TRANSITION；否则 TURBULENT。
  - 摩擦因子：层流 `f=64/Re`；过渡 `f=f_lam+α·(f_turb−f_lam)`，`α=(Re−2320)/(4000−2320)`；湍流/过渡 `f_turb` 调 `friction_factor_fluids(Re, ε/D)`（fluids Colebrook）。
  - 直管压降：湍流调 `one_phase_dP_fluids`；层流/过渡 `ΔP_f = f·(L/D)·(ρv²/2)`。
  - 管件：`K_sum = Σ(K_explicit 或 get_fitting_k(type, D, Re).K)·qty`；`ΔP_fittings = K_sum·ρv²/2`（固定 K 表 `data/fittings_k_default.json`，Crane 值）。
  - 合计：`ΔP_total = ΔP_f+ΔP_fittings`；`kPa/100m = ΔP_total/1000·(100/L)`；两相判定 `need_two_phase = ΔP_total/P1 ≥ 0.10`（Crane TP-410 + Perry's 8th §6-18）。
  - 链式：两相段 `calc_two_phase`，`dp_seg = gradient_kPa_m·1000·L`；高程 `dp_elev=ρ_l·g·Δz`（单相用 ρ；`g=9.80665` ISO 80000-3）；单相 `dp_total=dp_friction+dp_fittings+dp_elev`；`total_dp=Σ`；`P_out=P_in−total_dp`；`gradient_kPa_m=total_dp/1000/total_length`；`confidence` worst-of。
- **来源**：Crane TP-410、Perry's 8th §6-18、White *Viscous Fluid Flow* 3rd §3-3（层流阈值）、Nikuradse（过渡下界 2320）。
- **参数**：`PipeSegment(L_m, D_m, roughness_m, fluid_density, fluid_viscosity, flow_rate_m3s, fittings)`；`Fitting(type, K, quantity, eq_length_key)`；`PipeChainInput(project_id, workspace_id, source_stream_id, tag_number, segments, inlet_pressure_pa, inlet_temperature_K, parallel_branches=1)`；两相段 `surface_tension_n_m, liquid_density_kg_m3, liquid_viscosity_pa_s, gas_density_kg_m3, gas_viscosity_pa_s, liquid_mass_flow_kg_s, gas_mass_flow_kg_s`（均为请求字段/来自请求物性）。
- **第三方**：`fluids==1.3.1`，经 `chedl_wrapper.py:977-1000`：`reynolds_fluids`→`fluids.friction.Reynolds`；`friction_factor_fluids`→`fluids.friction.friction_factor(Method="Colebrook")`；`one_phase_dP_fluids`→`fluids.friction.one_phase_dP(Method="Colebrook")`。
- **证据**：`pipe/pressure_drop_service.py:216-283,305-344,483-689`；`pipe/pipe_chain_service.py:89-131,228-253,285-454`。

### 3.3 两相流 Lockhart-Martinelli-Baker（two_phase_service）
- **入口**：`calc_two_phase(inp)`（由 `calc_chain` 两相段调用，无独立 API）。
- **公式**：
  - `v_sl=m_l/(ρ_l·A)`、`v_sg=m_g/(ρ_g·A)`；`dpdz_l=f_l·ρ_l·v_sl²/(2D)`、`dpdz_g=f_g·ρ_g·v_sg²/(2D)`；`X=√(dpdz_l/dpdz_g)`。
  - `φ_l² = B_y = 1 + C/X + 1/X²`，`C=21.0`（Chisholm 1983 §4 湍流-湍流）；`Bx = 1/X²`。
  - 压降梯度：`m_total>0` 且 `m_gas>0` 时调 `chedl_wrapper.two_phase_dP_fluids(m, x=m_g/X, …, Method="Lockhart_Martinelli")`，`gradient=dp_pa/L/1000` kPa/m；失败或无气回退 `dpdz_tp=dpdz_l·B_y`，`gradient=dpdz_tp/1000`。
  - 空泡率 `ε_g = 1/(1+(1/X)^(2/3)·(ρ_g/ρ_l)^(1/3))`（Chisholm）。
  - 流型：水平（|incl|≤1°）调 `two_phase_regime_fluids`（Mandhane 1975）映射 MIST/ANNULAR/BUBBLE 等；异常回退局部判据。校核：MIST→FAIL；`Bx≥100`→FAIL；`Bx≥10`→WARNING。
  - 摩擦因子：Re<2300 `64/Re`，否则 `sizing_service._colebrook_f`。
- **来源**：Lockhart-Martinelli-Baker；Chisholm 1983 §4；Mandhane (1975)。
- **参数**：`liquid_mass_flow_kg_s, gas_mass_flow_kg_s, liquid_density_kg_m3, gas_density_kg_m3, liquid_viscosity_pa_s, gas_viscosity_pa_s, surface_tension_n_m, pipe_diameter_m, pipe_roughness_m, inclination_deg, L_m, P1_pa`（来自请求/调用方；`P1` 预留）。
- **第三方**：`fluids==1.3.1`：`fluids.two_phase.two_phase_dP`（`Method="Lockhart_Martinelli"`）、`fluids.two_phase.Mandhane_Gregory_Aziz_regime`（经 `chedl_wrapper.py:1003-1056`）。
- **证据**：`pipe/two_phase_service.py:145-277,285-444`。

### 3.4 Eaton 持液率（eaton-holdup）
- **入口**：`calc_eaton_holdup(inp)`；API `/pipe/eaton-holdup/calculate`。
- **公式**：SI→US 换算后 `A=πD²/4`；`v_sl=Q_l/A`、`v_sg=Q_g/A`；
  - `N_LV = 1.938·v_sl(ft/s)·(ρ_l/σ)^0.25`；`N_GV = 1.938·v_sg·(ρ_l/σ)^0.25`；
  - `N_D = (120.87/12)·D_in·(ρ_l/σ)^0.5`；`N_L = 0.1573·μ_cP·(1/(ρ_l·σ³))^0.25`；
  - `N_E = (N_LV^0.575/(N_GV·N_D^0.0277))·(P/Pb)^0.05·(N_L/0.00226)^0.1`，适用 `0.006<N_E<0.7`；
  - `ln_a=ln(N_E)`；`R_L = 0.7726 + 0.264·ln_a + 0.005081·ln_a² − 0.005968·ln_a³ − 0.0005052·ln_a⁴`；持液体积 `V = R_L·L·A`。
- **来源**：内部参考计算表（formula_ref H25-H30/H33；代码未注明公开标准）。
- **参数**：`pipe_diameter_m`、`pressure_kpa_abs`、`base_pressure_kpa_abs`、`gas_flow_m3_s`、`liquid_flow_m3_s`、`liquid_viscosity_pa_s`、`liquid_density_kg_m3`、`surface_tension_n_m`、`pipe_length_m`（请求字段，>0）。
- **第三方**：无。
- **证据**：`pipe/eaton_cunliffe_service.py:141-226`。

### 3.5 Cunliffe 段塞捕集器（cunliffe-slug-catcher）
- **入口**：`calc_cunliffe_slug_catcher(inp)`；API `/pipe/cunliffe-slug-catcher/calculate`。
- **公式**：单位换算 gas MMsm³/d `×35.315`→MMscf/d；m³ `/0.1589`→bbl（XLS 常数）；`GOR(bbl/MMscf)=cond_bbl_h×24/gas_mmscf`；`L_total_m3_h = water+cond`；停留时间 `t_res(h)=holdup_m3/total_m3_h`；增量流量 `ΔQ_m3_h=(V_init−V_final)/t_res_final`；过渡流量 `Q_trans=ΔQ+Q_final_total`；最大流出 `Q_max_out=输入 m3/h /0.1589`；累积量 `V_acc=(Q_trans−Q_max_out)·t_res_final`。
- **来源**：内部参考计算表（formula_ref N39~N67 单元格；代码未注明公开标准）。
- **参数**：`initial/final_gas_flow_mm3_d`、`initial/final_liquid_holdup_m3`、`initial/final_condensate_rate_m3_h`、`initial/final_water_rate_m3_h`（默认 0）、`max_liquid_outflow_rate_m3_h`（默认 0）；请求字段；初始/最终总液量须 >0。
- **第三方**：无。
- **证据**：`pipe/eaton_cunliffe_service.py:250-342`。

### 3.6 API 14E 冲蚀速度（api14e-erosion-velocity）
- **入口**：`calc_api14e_erosion_velocity(inp)`；API `/pipe/api14e-erosion-velocity/calculate`。
- **公式**：`V_e = C/√ρ_mix`；`q=m/ρ_mix`；`A=πD²/4`；`v=q/A`；`is_safe = v < V_e`。C 常量：CONTINUOUS=122、INTERMITTENT=152.5、CORROSIVE_CONTINUOUS=200、CORROSIVE_INTERMITTENT=305；显式 `c_factor` 覆盖；校验 `50≤C≤400`（注释：C 因子 CONFIG 表未建，为占位）。
- **来源**：`API 14E 5th Ed §4.3.2 Eq.4`；内部参考计算表。
- **参数**：`rho_mix_kg_m3`、`service_type`、`c_factor`、`mass_flow_kg_s`（默认 0）、`pipe_diameter_m`（默认 0.1）、`imperial_units`（请求字段）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:40-45,79-119`。

### 3.7 API 14E 压降（api14e-pressure-drop）
- **入口**：`calc_api14e_pressure_drop(inp)`；API `/pipe/api14e-pressure-drop/calculate`。
- **公式**：`mf_kg_h = m×3600`，`ID_mm=D×1000`；`ΔP/L(kPa/m) = 930.93·mf_kg_h²/(ID_mm⁵·ρ_mix)`；`ΔP = ΔP/L·Le`；imperial `psi/100ft = ΔP/L·(100·0.3048)/6.894757293168361`（常量 `_API14E_DP_SI_CONSTANT=930.93`，注释：等价 Darcy f≈0.01488）。
- **来源**：API 14E 5th Ed（内部参考表 L21/L22）。
- **参数**：`mass_flow_kg_s`、`rho_mix_kg_m3`、`pipe_diameter_m`、`equivalent_length_m`、`imperial_units`（请求字段）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:127,153-199`。

### 3.8 Salama & Venkatesh 冲蚀速度（salama-venkatesh-erosion）
- **入口**：`calc_salama_venkatesh_erosion_velocity(inp)`；API `/pipe/salama-venkatesh-erosion/calculate`。
- **公式**：`V_e = √((h·9.8·P·A)/(K·0.65·Ws·b·A_dim))`（代码：`erosion_rate_mpy·9.8·material_hardness_kpa·A / (erosive_wear_coefficient·0.65·sand_flow_rate·impingement_angle_coefficient·dimensional_correction_factor)`，`A=πD²/4`）；实际流速 `v=m/(ρ_mix·A)`；`ΔP/L` 同 API14E 930.93 式；`is_safe = v < V_e`。重力取 `9.8`（XLS），粒子系数 `0.65`。
- **来源**：`Salama & Venkatesh, OTC 4485 (1983)`；formula_ref 内部参考表 `Sal&Vent (SI) L26-28`。
- **参数**：`mass_flow_kg_s, rho_mix_kg_m3, pipe_diameter_m, equivalent_length_m, erosion_rate_mpy, material_hardness_kpa, sand_flow_rate, erosive_wear_coefficient, impingement_angle_coefficient, dimensional_correction_factor, imperial_units`（请求字段，除流量≥0 余 >0）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:230-307`。

### 3.9 API 14E 管径（api14e-pipe-size）
- **入口**：`calc_api14e_pipe_size(inp)`；API `/pipe/api14e-pipe-size/calculate`。
- **公式**：`ρ_mix = ρ_L·(1−ε)+ρ_V·ε`；`V_e = C/√ρ_mix`；`D_min = √(4m/(π·ρ_mix·V_e))`；Turner 夹带校核（`ε>0.5` 时）：`V_turner = 5.46·(σ·g·(ρ_L−ρ_V)/ρ_V²)^0.25`（`g=9.81`，`σ` 默认 0.02 N/m），`v_g = m/(ρ_V·πD_min²/4)`，`safe = v_g ≥ V_turner`；`ε≤0.5` 时 `V_turner=0, safe=True`。C 校验 `50≤C≤250`（与冲蚀入口 `[50,400]` 不同）。
- **来源**：`API 14E 5th §4.3.2 Eq.4`、连续性方程、`Turner 1966`（docstring）。
- **参数**：`mass_flow_kg_s, rho_L_kg_m3, rho_V_kg_m3, void_fraction(ε), c_factor, surface_tension_n_m(默认0.02), imperial_units`（请求字段）。
- **第三方**：无。
- **证据**：`pipe/two_phase_sizing.py:86-143`。

### 3.10 API 14E 选径链（api14e-pipe-chain）
- **入口**：`calc_api14e_pipe_chain(inp)`；API `/pipe/api14e-pipe-chain/calculate`。
- **公式/算法**（API 14E；内部参考表 L20–L47）：
  - `oil_bbl_d = oil_m3_d/0.1589873`；`GOR_scf_bbl = GOR_m3_m3×5.614583`；`gas_mmscf_d = oil_bbl_d·GOR_scf_bbl/1e6`；`P_psig = barg×14.50377`；`T_f = C×1.8+32`。
  - 混合密度（lb/ft³）：`ρ = (12409·SG_o·(P+14.7) + 2.7·GOR·SG_g·(P+14.7)) / (198.7·(P+14.7) + GOR·(T_f+460)·Z)`；`ρ_kg_m3 = ×16.01846`。
  - `h33 = C·0.819737`；`h34 = h33/√ρ_lbft3`；`V_e(m/s) = h34·0.3048`。
  - 气体膨胀系数 `= 9.35 + Z·(GOR·(T_f+460))/(21.25·(P+14.7))`；`D_min_in = √((膨胀系数/h34)·(oil_bbl_d/1000)·(4/π))`；`D_min_mm = ×25.4`。
  - 质量流 `mass_lb_h = (oil_bbl_d/24)·62.3·35.31·0.15899·SG_o + (gas_mmscf_d·1e6/24)·SG_g·0.076288`；`kg/h = ×0.4535924`。
  - 压降 `ΔP_psi = (5·mass_lb_h²)/(1e6·ID_in⁵·ρ_lbft3)·(L_ft/100)`；`ΔP_bar = ×0.06894757`；`bar/m = ΔP_bar/Le`。
  - 进/出口气体积（ft³/h）：`Q_g = ((gas_mmscf_d·1e6/24)·(460+T_f)·14.7)/(520·(14.7+P))·Z`（出口用 `P−ΔP_psi`）；`v = ((Q_g+Q_oil)·144·4)/(3.14·ID_in²·3600)`，`×0.3048`→m/s。
  - `is_erosion_safe = v_in≤V_e 且 v_out≤V_e`；`mawp_barg = assumed_mawp_barg`（默认 `29/14.5`，formula_ref E36「MAWP=29/14.5 barg (assumed)」）。
  - 管径查表：`resolve_nps_pipe(nominal_size_in, schedule)`。
- **参数**：`oil_flow_m3_d, gas_oil_ratio_m3_m3, oil_specific_gravity, gas_specific_gravity, inlet_pressure_barg, inlet_temperature_c, gas_compressibility, c_factor, nominal_size_in, schedule, equivalent_length_m, assumed_mawp_barg, imperial_units`（请求字段）。
- **第三方**：无。
- **证据**：`pipe/two_phase_sizing.py:176-177,232-357`；`pipe/pipe_selection_service.py:277-330`。

### 3.11 Beggs-Brill 持液率（beggs-brill）
- **入口**：`calc_beggs_brill_holdup(inp)`；API `/pipe/beggs-brill/calculate`。
- **公式**：
  - `v_m=v_sl+v_sg`；`λ_L=Q_L/Q_m`、`λ_V=Q_V/Q_m`；`Fr=v_m²/(g·D)`（`g=9.81`）。
  - 流型（Mandhane 1975）：`L1=316·ρ_L^0.302`、`L2=0.000925·(ρ_L·ρ_V)^0.305`、`L3=0.1·ρ_L^(−0.447)`；判定 SEGREGATED/INTERMITTENT/DISTRIBUTED/TRANSITION。
  - 水平持液率 `H_L(0)=a·λ_L^b/Fr^c`（Beggs-Brill 1973 Eq.6，Table 1）：SEGREGATED (0.980,0.4846,0.0868)、INTERMITTENT (0.845,0.5351,0.0173)、DISTRIBUTED (1.065,0.5824,0.0609)；TRANSITION 取 (0.913,0.5100,0.0521)（代码注释「S/D 平均（Brief 锁定）」）；`Fr≤0` 返回 clamp(λ_L,0,1)。
  - 倾角修正（docstring：BG-B 1973 Eq.14-16 简化）：`H_L(θ)=clamp(H_L(0)·(1 ± 0.5·|sinθ|^1.5),0,1)`：`θ>0` 用 `+`，`θ<0` 用 `−`（代码系数 `+1`/`−0.5`）。
  - 有效域：Eaton-Flanning (1967) `0.01≤Fr≤10`。
- **来源**：Beggs & Brill (1973) Eq.6/14-16 + Table 1；Mandhane (1975)；Eaton-Flanning (1967)。
- **参数**：`v_sl_m_s, v_sg_m_s, pipe_diameter_m, pipe_inclination_deg(-90~90), rho_L_kg_m3, rho_V_kg_m3, mu_L_pa_s, mu_V_pa_s, sigma_n_m, imperial_units`（请求字段；`mu_L/mu_V/sigma` 仅校验 >0，未参与公式）。
- **第三方**：无。
- **证据**：`pipe/holdup_correlation.py:95-216`。

### 3.12 管壁厚度（wall-thickness-seamless / wall-thickness-welded）
- **入口**：`calc_wall_thickness_seamless(P, D, S, E, Y)`、`calc_wall_thickness_welded(..., W)` + `nominal_thickness`、`round_to_schedule`；API `/pipe/wall-thickness-seamless|welded/calculate`。
- **公式**：无缝 `t = P·D/(2·(S·E + P·Y))`；焊接 `t = P·D/(2·(S·E·W + P·Y))`；`t_nom = t_calc + c`；圆整按 OD 查 `_SCHEDULE_TABLE`（ASME B36.10M/B36.19 2018），取首个 `≥t_nom` 的 schedule。许用应力 `get_allowable_stress(material, T)`→`CommonService.allowable_stress`（ASME B31.3 Table A-1 内置表 + 温度线性插值 38~500°C）。
- **来源**：`ASME B31.3 2018/2020 §304.1.2`、`§302.3.4`（W）、`Table A-1`；`ASME B36.10M/B36.19`。
- **参数**：`P_MPa, D_mm, S_MPa, E`（质量系数）、`Y`（温度系数）、`W`（焊缝系数）、`c_mm`（腐蚀裕量）；请求字段；`round_to_schedule` 内 `DN_mm` 实为外径 mm。
- **第三方**：无。
- **证据**：`pipe/wall_thickness_service.py:322-541`；`common_service.py:195-240`。

### 3.13 管径选择（pipe_selection_service / sizing_service）
- **入口**：`size_pipe(inputs, methods, pipe_class)` → `size_by_velocity` / `size_by_dp`；API `POST /pipe/sizing`。
- **公式/算法**：
  - 工况：单相 `max_mass_flow=normal_mass_flow×max_flow_factor(默认1.1)`；`Q=m_h/3600/ρ`；`visc = viscosity_cp×1e-3`（或 `cst×ρ/1000`）；两相 `Q=Q_g+Q_l`、`ρ=homogeneous_density` 或 `Σm/Q`。
  - 候选评价：`A=πd²/4`，`v=Q/A`，`Re=ρvd/μ`，`f=_colebrook_f(...)`，`ΔP/100m = f·(100/d)·(ρv²/2)`。
  - `_colebrook_f`：`Re<2300 → 64/Re`；否则 `scipy.optimize.brentq` 解 Colebrook `1/√f + 2·log10(ε/(3.7D) + 2.51/(Re√f))=0`，区间 `[1e-3,1e-1]`；失败回退 Swamee-Jain `f=0.25/[log10(ε/(3.7D)+5.74/Re^0.9)]²`。
  - 流速法：`D_mm = 1000·√(4Q/(π·v_target))`；按 DN 升序取首个内径 `≥D_mm`。压降法：取首个 `ΔP/100m ≤ allowable`。
  - DN 圆整 `_round_dn`：取首个 DN≥D，若 D≤(prev+dn)/2 取 prev，否则 dn（HG/T 20570.6-95 越档+安全裕度）；`_DN_STANDARD_MM` 15~500（GB/T 1047-2005）；`_VELOCITY_TARGETS`：LIQUID 2.0、GAS 20.0、STEAM 30.0、TWO_PHASE 8.0 m/s（HG/T 20570.6-95 表 5.1）。
  - 管径解析：`resolve_pipe_size(dn, schedule)` → `ID=round(OD−2·wall,2)`；`resolve_nps_pipe` 读 `data/pipe_dimensions_nps.json`；表 `PIPE_OD_MM`/`PIPE_WALL_BY_SCHEDULE`（ASME B36.10M/B36.19）。
- **来源**：HG/T 20570.6-95 表 5.1、GB/T 1047-2005、ASME B36.10M/B36.19、Crane TP-410（默认粗糙度 0.045 mm）。
- **参数**：`flow`（由 `derive_flow_conditions` 派生）、`target_velocity_m_s`、`allowable_dp_per_100m_kpa`、`allowed_dns`、`schedule_for_dn`、`pipe_class`（`pipe_class_id` 查 `PipeClass` 的 `dn_series_json`/`sch_series_json`，`allowed_dns_for_pipe_class`）。
- **第三方**：`scipy.optimize.brentq`（本地 Python 包）。
- **证据**：`pipe/pipe_selection_service.py:31-122,206-356,364-595`；`pipe/sizing_service.py:71-96,129-296,407`。

### 3.14 管网 Hardy-Cross 求解（pipe_net/solver_service）
- **入口**：`solve_network(inp, SolverConfig)`；API `POST /api/v1/pipe-net/solve`。
- **算法**：
  - 拓扑校验 `validate_topology`（`pipe_net/topology_service.py:225-328`：ID 唯一、端点存在、≥1 SOURCE/SINK、全连通 BFS、节点≤500/边≤1000；纯校验）。
  - 独立环数 `= E−V+1`（BFS 树 + chord）。
  - 初值：`EVEN_DEMAND_PROPORTIONAL`（Kahn 拓扑序，SOURCE `total_demand/nsource`，每节点 outgoing 均分）。
  - 阻力：对边调 `calc_chain` 得 `dp`，分离静态项 `dp_elev=Σρ·g·Δz`（两相用液相密度），`R=(total_dp−|elev|)/|Q_ref|^n`；`n=1`（任一段 LAMINAR/Poiseuille）否则 `n=2`（Darcy-Weisbach）。
  - 迭代（标准 Hardy-Cross）：每环 `ΔQ = −Σ(h_i·sign_i)/Σ(n_i·h_i/|Q_i|)`，`h=R·|Q|^n`，`Q += ΔQ·sign`；收敛 `max|ΔQ| < tolerance_m3_s`（默认 `1e-6`，最多 100 轮），否则 `NetworkConvergenceError`。
  - 节点压力回推：从锚定 SOURCE `P_v = P_u − sign(Q)·dp`（每边最终 Q 重算 `calc_chain`）；速度头 `v²/(2g)`；confidence/check worst-wins。
- **来源**：Hardy-Cross 经典管网水力计算；`g=9.80665` ISO 80000-3。
- **参数**：`PipeNetworkInput(nodes: NodeInput[node_id, elevation_m, node_type, demand_m3_s, pressure_pa, upstream_equipment_type], edges: EdgeInput[edge_id, from_node, to_node, pipe_chain])`；`SolverConfig(tolerance_m3_s, max_iterations)`；请求字段。
- **第三方**：无（纯 Python）。
- **证据**：`pipe_net/solver_service.py:202-277,339-446,476-636,644-723,826-963`。

### 3.15 浪涌压力（pipe_net/surge_pressure）
- **入口**：`calc_water_hammer_surge(inp)`；API `POST /api/v1/pipe-net/surge-pressure/calculate`。
- **公式/算法**：
  - 纯流体声速 `a_f = √(K/ρ)`；含管壁修正（Wylie & Streeter 1993）：`a = a_f/√(1 + (K·D)/(E·e)·B)`。
  - 锚固系数 B（XLS AF18/AF26）：薄壁 `e<D/25` 时 `option1=1−μ/2`、`option2=1−μ²`、`option3=1`；厚壁 `axial=2e(1+μ)/D`，三选项分别加 `D(1−μ/2)/(D+e)` / `D(1−μ²)/(D+e)` / `D/(D+e)`（默认 option=2、μ=0.3 → B=0.91）。
  - Joukowsky 1898：`ΔP = ρ·a·ΔV`；临界关阀 `t_c = 2L/a`；`t_c_close < t_c_critical` ⇒ Joukowsky 适用，否则 `is_slow_closing` + XLS A36 警告。
  - `E` 从 `pipe_e_modulus` 表读取（5 min TTL 缓存，DB 不可达回退 X42~X80 圆整 `30e6 psi`），`pipe_material` 仅接受该表等级。
- **来源**：Wylie & Streeter 1993、Joukowsky 1898、MOC `2L/a`、`SPEC §3.2.3 V1.8`、内部参考表。
- **参数**：`fluid_density_kg_m3, fluid_bulk_modulus_pa, pipe_diameter_m, flow_velocity_m_s, valve_close_time_s, pipe_length_m(默认1000), wall_thickness_m(默认0), pipe_material(默认X65), imperial_units, config_option(1/2/3), poisson_ratio(默认0.3)`（请求字段）。
- **第三方**：无。
- **证据**：`pipe_net/surge_pressure.py:193-280`。

### 3.16 管道/管网第三方库调用
| 库/版本 | 封装入口 | 底层接口 | 使用位置 |
|---|---|---|---|
| fluids==1.3.1 | `chedl_wrapper.reynolds_fluids` | `fluids.friction.Reynolds` | `pipe/pressure_drop_service.py:592-596` |
| fluids==1.3.1 | `chedl_wrapper.friction_factor_fluids` | `fluids.friction.friction_factor(Method="Colebrook")` | `pipe/pressure_drop_service.py:305-344,627-631` |
| fluids==1.3.1 | `chedl_wrapper.one_phase_dP_fluids` | `fluids.friction.one_phase_dP(Method="Colebrook")` | `pipe/pressure_drop_service.py:634-642` |
| fluids==1.3.1 | `chedl_wrapper.two_phase_dP_fluids` | `fluids.two_phase.two_phase_dP(Method="Lockhart_Martinelli")` | `pipe/two_phase_service.py:403-419` |
| fluids==1.3.1 | `chedl_wrapper.two_phase_regime_fluids` | `fluids.two_phase.Mandhane_Gregory_Aziz_regime` | `pipe/two_phase_service.py:241-265` |
| CoolProp / thermo / chemicals | — | 管道/管网模块未使用 | — |

---

## 4. 泵（pump）

### 4.1 泵选型 — `pump_service.select_pump`（`POST /api/v1/pump/sizing-summary` 内部调用）
- **作用**：按比转速判定叶轮形式与泵型，估算效率与功率。
- **公式**：
  - 比转速 `n_s = n·√Q/H^0.75`（Q m³/s、H m、n rpm）；分级 `ns<500`→RADIAL（CENTRIFUGAL，API 610 OH2）；`500≤ns<3000`→MIXED（MIXED_FLOW，BB3）；`ns≥3000`→AXIAL（AXIAL，VS1）。
  - 效率：`0.00315≤Q≤0.3155 m³/s`（50–5000 GPM）→ `fluids.pump.Corripio_pump_efficiency(Q=Q_m3_s)`，clamp 到 `[0.05,0.95]`；区间外回退 `η = 0.55 + 0.00012·n_s`，clamp 到 `[0.55,0.88]`（docstring：Pump Handbook 4th 表 6.1 简化拟合）。默认 `_DEFAULT_ETA=0.7` 仅在未指定且不估效率时使用。
  - 功率：`P_w = ρ·g·Q·H/η`，`g=9.80665`。
- **来源**：`fluids` 文档接口；效率拟合注明 Pump Handbook 4th 表 6.1；分级/泵型映射代码未注明标准号。
- **参数**：`Q`、`H`、`n`（默认 2950 rpm）、`ρ`、`η` 均为请求字段。
- **第三方**：`fluids==1.3.1` → `fluids.pump.specific_speed`、`fluids.pump.Corripio_pump_efficiency`（经 `chedl_wrapper.pump_specific_speed_fluids` / `pump_efficiency_corripio_fluids`）。
- **证据**：`pump/pump_service.py:157-180,183-193,230-309`；`chedl_wrapper.py:1059-1067`。

### 4.2 泵曲线插值 — `curve_service.interpolate_curve`
- **作用**：给定运行流量 Q，在泵曲线（≥2 点）上线性插值 H、η、NPSHr，不外推。
- **公式**：`y = y0 + (x−x0)/(x1−x0)·(y1−y0)`；额定点 `math.isclose(Q, Q_rated, rel_tol=1e-9)`；偏差 `distance_pct = |Q−Q_rated|/Q_rated·100`。
- **参数**：Q（请求字段，m³/h）、曲线点（用户输入）。
- **证据**：`pump/curve_service.py:180-219`。

### 4.3 汽蚀余量 NPSHa — `npsha_service.calc_npsha`
- **作用**：计算装置有效汽蚀余量并与 NPSHr 比较。
- **公式**（docstring 引 ANSI/HI 9.6.6-2016）：`NPSHa = (Ps − Pv)/(ρ·g) − h_loss − h_elevation`；`h_loss = ΔP_total/(ρ·g)`（ΔP_total 来自 `pipe_chain_service.calc_chain`）；管件占比 `ratio_fittings = ΣK/(ΣK + f·L/D)`；`h_elevation = elevation_change_m`；裕量 `margin = NPSHa − NPSHr`、`margin_pct = margin/NPSHr·100`，`margin<0` → FAIL（NEGATIVE_MARGIN）；吸入工况 LOW confidence 或 Re 处于 TRANSITION → WARNING（SUCTION_LOW_RE_UNCERTAINTY）。
- **来源**：ANSI/HI 9.6.6-2016（docstring）。
- **参数**：`Ps`、`Pv`、`ρ`、`g=9.80665`、`h_loss`、`h_elevation`、`NPSHr`（请求字段；链式入口 NPSHr 取曲线值）。
- **证据**：`pump/npsha_service.py:170-277`。

### 4.4 泵尺寸估算（`calc_pump_sizing`）
- **作用**：按上下游边界计算设计流量、吸入/排出压力、压差、扬程、NPSHa、功率并调用选型。
- **公式与常数**（`g=9.81`，注意与 `_G=9.80665` 不同，代码已登记差异）：
  - 工况流量：质量流量时 `Q = m/ρ`；设计流量 `Q_design = Q_normal·(1+margin_pct/100)`，÷3600 得 m³/s。
  - 吸入侧静压 `p_static = (level−centre)·g·ρ/1000`（kPa）；`p_suction = p_vessel + p_static − ΔP_equip − ΔP_line`；`H_suc = p_suction·1000/(g·ρ)`；`NPSHa_kPa = p_suction − p_vapor`；`NPSHa_m = NPSHa_kPa·1000/(g·ρ)`；`npsh_margin_kPa = margin_m·g·ρ/1000`；`available_design = NPSHa_m − margin_m`；`margin_to_required = available_design − NPSHr`；`available_design_m>0 且 margin_to_required≥0`（或 NPSHr 缺省）→ PASS。
  - 排出侧同构（密度可选排出介质）；`ΔP = p_discharge − p_suction`；`ΔP_bar = ΔP_kPa/100`；`ΔH = H_dis − H_suc` 须 >0。
  - 水力功率 `P_hydraulic_kW = Q_design_m3_h·ΔP_kPa/3600`；选型 `select_pump` 得 ns/效率/泵型，`η = pump_efficiency or selection.estimated_efficiency`，`P_est = P_hydraulic/η`。
- **来源**：内部参考计算表（`formula_ref` 注明 Excel 单元格 `D47 / D50–D53`；代码未注明公开标准）。
- **参数**：压力、液位、密度、粘度、流量（质量或体积）、所需 NPSHr、余量，均请求字段（该服务不查库）。
- **证据**：`pump/pump_sizing_service.py:182-348`。

### 4.5 泵系统 — `calc_pump_system`
- **作用**：含管路/设备/流量元件/控制阀的泵系统压降与所需扬程。
- **公式**：排出管径 `pipe_selection_service.size_pipe`；管线压降 `pressure_drop_service.calc_pressure_drop`（LIQUID）；`p_suction = p_vessel_MPa·1000 + ρ·g·(level−centre)/1000 − ΔP_line − ΔP_equip − ΔP_strainer`（g=9.80665）；`ΔP_non_valve = ΔP_line + ΔP_equip(不含 "control_valve") + ΔP_flow_element`；控制阀压降 `ΔP_cv = ΔP_non_valve·S/(1−S)`，`S = CONTROL_VALVE_PRESSURE_SHARE = 1/3`（即 0.5 倍非阀压降）；`p_discharge = p_vessel + p_static + ΔP_non_valve + ΔP_cv`；`ΔP = p_dis − p_suc`；`net_head = ΔP·1000/(ρ·9.80665)`（m）；`design_head = net_head·(1+margin_pct/100)`；`valve_Kv = Q_m3_h/√(ΔP_cv_kPa)`。
- **参数**：容器压力/液位/中心高、密度、粘度、流量、管长/管件/设备压降/滤网压降/流量元件压降、余量（请求字段）。
- **证据**：`pump/pump_system_service.py:188-243`。

### 4.6 泵链 — `calc_pump_chain`
- **作用**：串联选型 → 曲线插值 → NPSHa 校核。
- **规则**：NPSHr 取自曲线插值；NPSHa FAIL→FAIL，WARNING→WARNING；`deviation_from_rated_pct > 20.0` → WARNING（DEVIATION_FROM_RATED），否则 PASS；confidence 取最差。
- **证据**：`pump/pump_chain_service.py:188-296`。

---

## 5. 容器与分离设备（vessel / sep_equip）

### 5.1 两相分离器尺寸（`calc_two_phase_separator_sizing`）
- **入口**：`S/vessel/two_phase_separator_sizing_service.py`（API 见 vessel 端点）。
- **作用**：五阶段卧式两相（气/液）分离器尺寸计算。
- **公式/阶段**：
  1. 体积流量 `Q_L=m_L/ρ_L`、`Q_g=m_g/ρ_g`；`bbl/d = Q/0.1589873`；`MMscf/d = Q_g/28316.85`；气相标准体积 `Q_g_std = (m_g/MW)·V_m·35.315/1e6`，`V_m = 8.314·(15.6+273)/101.325`（`_FT3_PER_M3=35.315`）。
  2. 混合密度：体积加权 `ρ_mix`、油水体积加权 `ρ_L`。
  3. Souders-Brown：`V_max = K·√((ρ_L−ρ_V)/ρ_V)`；K 典型范围（常量）：立式 (0.01,0.05)、卧式 (0.05,0.11)、带除雾器 (0.04,0.10)。
  4. 截面积：`CSA_min = Q_gas_m3_s/(V_max·0.85)`（`_CSA_UTILIZATION_FACTOR=0.85`）；`CSA_actual=πD²/4`。
  5. 喷嘴/控制/停留：喷嘴 `v=√(N/ρ)`、`ID=√(4Q/(πv))`（入口总流量+混合密度，出口气相流量+气相密度；N 取请求 `nozzle_inlet_momentum_limit_kg_m_s2`/`nozzle_outlet_momentum_limit_kg_m_s2`，内部参考表 §5.1）；仪表控制高度 `H_c = t_c·Q_total_m3_h/(3600·CSA_actual)`；控制体积调 `calc_partial_volume` 得总容积 `× n_vessels`；停留时间 `V_total_per_vessel/(Q_total/n_vessels)`。
- **来源**：内部参考计算表 Rev A / §5.1（代码未注明公开标准）。
- **参数**：质量/体积流量、密度、MW、K、停留时间、喷嘴动量限值、容器数、筒径/封头等（请求字段）。
- **第三方**：无。
- **证据**：`vessel/two_phase_separator_sizing_service.py:251-413,416-553`。

### 5.2 立式两相分离器（`calc_vertical_two_phase_separator`）
- **入口**：`POST /api/v1/vessel/vertical-two-phase-separator/sizing`。
- **作用**：立式气液分离器 SI 单位尺寸（直径/各段高度/接管/长径比）。
- **公式**：
  - 气相质量流量 `m_v = Q_std·(P_std·MW/(R·(273+T_std)))`，`R=8.314`；体积 `V=m/ρ`；混合液密度 `ρ_L=(m_o+m_w)/(V_o+V_w)`；入口混合密度 `ρ_mix=m_total/V_total`；密度比 `sqrt_ratio=√((ρ_L−ρ_V)/ρ_V)`。
  - Souders-Brown：`V_max = K·sqrt_ratio`；`A=Q_v_s/V_max`；`D=1000·√(4A/π)`；直径按 10 mm 向上取整（Excel `ROUNDUP(...,-1)`）除非手动指定；`K_actual = Q_v_s/(sqrt_ratio·CSA)`，`CSA=πD²/4/1e6`。
  - 高度规则（Excel 风格 `_excel_round`/`_excel_round_up`）：除雾器到顶 `max(150, round(0.15·D))` mm；入口到顶 `round(max(600, 0.85·D+150−demister_allowance−height))`；无除雾器 `max(900, 0.7·D)`；LAHH 到入口 `roundup(max(300, 0.3·D, min))`；液位段 `h = round((Q_liq_m3_h/60)·1000·t_min/CSA)` 并带最小钳制，总液高为各段之和；段塞占比 `slug_pct = slug_volume·100/(CSA·h_NLL_to_LAHH/1000)`；总切线高求和；`L/D = round(...,1)`。
  - 接管：`v=√(limit/ρ)`、`ID=1000·√(4Q/(πv))`；液体出口流速上限 1.0 m/s。
- **来源**：内部参考计算表（`formula_ref` 对应单元格 L422-449；代码未注明公开标准）。
- **参数**：标准/操作压力、温度、流量（气相标准流量、油/水/液质量或体积）、密度、K、停留时间、液位设定、段塞体积、接管动量限值/流速限值、是否手动直径（请求字段）；常量 `R=8.314`、`273`。
- **第三方**：无。
- **证据**：`vessel/vertical_two_phase_separator_service.py:218-509`。

### 5.3 通用容器尺寸 — `calc_vessel_sizing`
- **入口**：`POST /api/v1/vessel/calculate`。
- **公式**：`V_max = chedl_wrapper.v_Souders_Brown(K, ρ_L, ρ_V)`（→ `fluids.v_Souders_Brown`）；代码用手写公式交叉校验（`|manual−fluids| ≤ 1%`）；`D_min = √(4·Q_v/(π·V_max))`；`V_liq = Q_L·t·60`（m³，t 分钟，默认取停留时间中点）；K 分类 HIGH/MEDIUM → PASS/WARNING。
- **参数**：`K`、气/液密度、气相体积流量 `Q_v`、液体体积流量 `Q_L`、停留时间 `t`、容器类型（请求字段）。
- **第三方**：`fluids==1.3.1` → `fluids.v_Souders_Brown`（经 `chedl_wrapper.py:77-88`）。
- **证据**：`vessel/vessel_service.py:136-169,172-228`。

### 5.4 容器水力学 — `calc_vessel_hydraulics`
- **公式**：排空时间 `chedl_wrapper.time_to_empty`（回退式 `t=(A_tank/(Cd·A_orifice))·√(2h0/g)`，`g=9.80665`）；溢流能力 `Q_overflow = Cd·A_orif·√(2·9.80665·h)`；液位-容积曲线 11 点调 `calc_partial_volume`（封头 `2:1_ELLIPTICAL`）；呼吸阀通气能力（docstring：API 2000 7th §4.3.3 + ISO 28300:2008 §6）：`Q_vent = 1.2·thermal_factor·V_total/3600`，`V_total=π(D/2)²·L`。
- **证据**：`vessel/vessel_service.py:308-448`；`chedl_wrapper.py:184-220`。

### 5.5 容器几何（部分容积/润湿面积/质量迭代）
- **入口**：`calc_partial_volume`、`calc_wetted_area`、`mass_iteration_loop`（`vessel/vessel_service.py`）。
- **公式**：
  - 封头深度：半球 `D/2`、椭圆 `D/4`、碟形(TORI) `0.169D`、平盖 0。全容积：半球 `πD³/12`、2:1 椭圆 `πD³/24`、碟形 `0.0806D³`。全表面积：半球 `πD²/2`、2:1 椭圆 `πD²·(0.25 + ln(2+√3)/(8√3))`、碟形 `1.20D²`。
  - 部分容积：半球 `πZ²(R−Z/3)`；2:1 椭圆 `πZ(3D²−16Z²)/12`；碟形 `V_full·(Z/b)²`。部分润湿：半球 `πDZ`；2:1 椭圆闭式；碟形 `A_full·Z/b`。
  - 数值积分/圆缺：`_trapz`；圆缺面积（`_circular_segment_area_r_h`、`_circular_segment_area_h_m`）；球缺体积 `πH²(3R−H)/3`；卧式封头部分容积/润湿面积数值积分 n=200。
  - 入口：VERTICAL/HORIZONTAL/SPHERICAL 部分容积；`calc_wetted_area`：卧式筒体 `A_cyl = D·L·(π − acos((H−R)/R))`，球 `2πRH`。
  - 质量迭代 `mass_iteration_loop`：`m = ρ_L·V_partial(H) + ρ_V·(V_total−V_partial(H))`；初值 VERTICAL `H=D`、HORIZONTAL `H=D/2`、SPHERICAL `H=D`；牛顿法中心差分 h=1e-4 最多 20 步，失败改二分；容差 `1e-6 kg`、`max_iter=50`、步长容差 `1e-5`。
- **参数**：直径 D、长度 L、封头类型、液位 H、容器数、液/气密度（请求字段）。
- **证据**：`vessel/vessel_service.py:580-1258,1471-1571`。

### 5.6 旋流分离器 — `calc_cyclone`
- **入口**：`POST /api/v1/sep-equip/calculate`（`device_type=CYCLONE`）。
- **作用**：三种压降模型计算旋流器压降（效率为占位 None）。
- **公式**（`V_in = Q/A_in`，`ρ` 气体密度）：
  - Lapple：`C_f = 16·a·b/D_e²`；`ΔP = C_f·(ρ/2)·V_in²`。
  - Swift：`φ = D_e/D_cyc`；`ΔP = (1 + 2φ²)·(ρ/2)·V_in²`。
  - Barth：`K_b = 4·a·b/(D_e·D_cyc)`；`ΔP = K_b·(ρ/2)·V_in²`。
- **来源**：模型名即文献名（Lapple/Swift/Barth）；docstring 未写标准章节。
- **参数**：`a` 入口高、`b` 入口宽、`D_e` 排气管径、`D_cyc` 筒径、`Q`、`ρ`（请求字段，m）。
- **证据**：`sep_equip/cyclone_service.py:132-202`。

### 5.7 重力分离器 — `calc_gravity_separator`
- **入口**：`POST /api/v1/sep-equip/calculate`（device_type=GRAVITY/VANE/FIBER）。
- **公式**：终端沉降速度 `V_t = chedl_wrapper.v_terminal(D, ρ_p, ρ_f, μ)`；`Re_p = ρ_f·V_t·D/μ`；分区 Stokes `Re<0.1`、过渡 `<1000`、牛顿 `≥1000`；腔长 `L_chamber = H·V_h/V_t·eff`，eff：PLAIN 1.0、VANE 0.5、FIBER 0.3；`W = 0.5·H`。
- **参数**：液滴粒径 D、颗粒密度、流体密度、粘度、气体流速 `V_h`、高度 H（请求字段）。
- **第三方**：`fluids==1.3.1` → `fluids.v_terminal(D, rhop, rho, mu, Method=None)`（经 `chedl_wrapper.py:147-165`）。
- **证据**：`sep_equip/gravity_separator_service.py:138-203`。

### 5.8 雾沫夹带器 — `calc_mist_eliminator`
- **入口**：`POST /api/v1/sep-equip/calculate`（device_type=MIST_ELIMINATOR）。
- **公式**：`A=πD²/4`；`V_g=Q/A`；K 限值：标准 0.107 m/s、高效 0.085 m/s（`_resolve_pad_params`，厚度 100/150 mm）；`ΔP_dry = 2.5·ρ·V_g²·thickness_m`；液量因子 `= 1 + 0.125·liquid_load`；`velocity_ok = V_g < K`。
- **参数**：D、Q、pad_type、liquid_load（请求字段）；K/厚度按 pad_type 查表；2.5 与 0.125 为代码常数（代码未注明标准出处）。
- **证据**：`sep_equip/mist_eliminator_service.py:130-183`。

### 5.9 三相分离器 — `calc_three_phase_separator`
- **入口**：`POST /api/v1/sep-equip/three-phase-separator/calculate`。
- **作用**：卧式油气水三相分离器尺寸/内构件/停留时间/接管。
- **公式**：
  - 体积流量 `Q=m/ρ`；油水界面/堰高 `H_total = H_ow·(ρ_w−ρ_g)/(ρ_w−ρ_oil)`（docstring 引 SPEC §3.4.3 Eq.1），校核最大几何高度 `h_max`。
  - 停留时间（GPSA §4.4）：液相 `t_L = V_liq/Q_liq·1440`（min，≥5）；气相 `t_g = V_total/Q_gas·86400`（s，≥10）。
  - 部分容积/弧段：调 `calc_partial_volume` 及 `_circular_segment_area`、`_horizontal_head_partial_one`、`_upstream_band_volume`、`_full_band_volume`。
  - 内部参考表扩展（常量）：`V_max = 0.05·√((ρ_oil−ρ_gas)/ρ_gas)`；`CSA_min = Q_gas_s/V_max`；实际气相高度 `= D−(weir+0.7)` 的圆缺面积。
  - 接管流速 `v=√(N/ρ)`：入口 `N=1000` 用混合密度；气相出口 `3750` 用气相密度；液相出口速度上限 1.0 m/s；`ID=√(4Q/(πv))`。
  - 仪表控制表 11 行：给定各液位高度与体积带（`Vband_RT` 上游段、`Vband_Inst` 整容器）；油/水停留时间 `t = Vband_RT·1440/Q`；段塞占比 `slug_pct = slug·100/CV(NLL–LAH)`；英制换算 `ft³/d×35.3147`。
- **参数**：油/水/气质量或体积流量、密度、操作压力温度、直径/长度/封头、堰高/液位设定、停留时间、段塞体积（请求字段）。
- **证据**：`sep_equip/three_phase_separator_service.py:53-65,190-248,250-551`。

---

## 6. 安全阀与泄放（PSV）

入口总览：`POST /api/v1/psv/calculate`（另 `/results`，`compute_psv_calculate` 聚合全链）；`/as1210-as1797/calculate`（火灾/管破裂/控制阀失效）；`/breathing-valve/calculate`；`/api2000-normal-venting/calculate`；`/api2000-wetted-area/calculate`；`/api2000-emergency/calculate`；`/as1210-overpressure/calculate`。第三方库仅 `fluids==1.3.1`（经 `chedl_wrapper.py`）用于 API 520 气/液面积；其余模块未使用 CoolProp/thermo/chemicals。

### 6.1 泄放面积与泄放压力（`relief_area_service.py`）
模块 docstring 声明标准：`API STD 520 Part I 9th Ed. (2014-07)`、`GB/T 12241`、`HG/T 20570.2-95`。
- **泄放压力**（`calc_relieving_pressure_pa`）：`P_relief = 101325 + P_set·(1+overpressure_pct)`；若传 `P_relief_pa` 直接采用。来源 HG/T 20570.2-95（容器 10% 超压、管道 25%）。证据 `:167-190`。
- **API 520 气体**（`calc_relief_area_api520_gas`）：文档 `A = W/(C·K_d·P_1·K_b·K_c)·√(T·Z/M)`，`C=0.03948·√[k·(2/(k+1))^((k+1)/(k-1))]`；**实际调用 fluids**（`chedl_wrapper.api520_area_gas_fluids`→`fluids.safety_valve.API520_A_g`，`MW=M_kg_per_mol×1000`、`Kd=0.975,Kb=1,Kc=1,edition="10E"`）。来源 API 520 9th §5.6.3.1.1 Eq(5)/Eq(9)。证据 `:204-293`；`chedl_wrapper.py:1074-1092`。
- **API 520 液体**（`calc_relief_area_api520_liquid`）：文档 `A = W/(K_v·√(2ρ_LΔP))`；**实际调用 fluids**（`chedl_wrapper.api520_area_liquid_fluids`→`fluids.safety_valve.API520_A_l`）。来源 API 520 9th §5.6.4。证据 `:299-335`；`chedl_wrapper.py:1094-1120`。
- **API 520 两相简化**（`calc_relief_area_api520_two_phase`）：`A_TP = A_gas/√((1−ω)+ω·ρ_g/ρ_l)`；`ρ_g = ρ_g,in>0 ? ρ_g,in : P_back·M/(Z·8.314462618·T)`。来源 API 520 9th Annex C.2.2（注释：Leung 1996 简化，非完整 Eq C.12–C.21）。证据 `:341-431`。
- **GB/T 12241 气体**（`calc_relief_area_gb12241`）：`G_c = 0.95·1.0·P_back·√(M/(Z·8.314462618·T))·√[k·(2/(k+1))^((k+1)/(k-1))]`；`A = W/G_c`（注意用 `P_back` 而非泄放压力）。来源 GB/T 12241（注释版本 2021 §4.3.1）。证据 `:437-483`。
- **HG 气体**（`_hg_gas_area_mm2`）：`A = 13.16·W_kg_h·√(Z·T/M_kmol)/(C0·X·P_relief_MPa·K_b)`，`X` 默认 `520·√[k·(2/(k+1))^((k+1)/(k-1))]`；临界 `P_b ≤ P_relief·(2/(k+1))^(k/(k-1))`。来源 HG/T 20570.2-95 §8.0.3-2。证据 `:489-530`。
- **HG 蒸汽**（`_hg_steam_area_mm2`）：`A = 0.19·W_kg_h/(C0·P_relief_MPa·K_sh·K_N)`。来源 HG/T 20570.2-95 §8.0.3-5。证据 `:533-544`。
- **HG 液体**（`_hg_liquid_area_mm2`）：`A = 0.196·(W/ρ_L·3600)/(C0·K_p·K_w·K_v)·√(ρ_L/ΔP_MPa)`。来源 HG/T 20570.2-95 §8.0.3-6。证据 `:547-569`。
- **等效孔径**（`_build_area_result`）：`d = √(4A/π)`（几何反算，代码未注明标准）。证据 `:641-660`。
- **入口分发** `calc_relief_area`：按标准/相态路由（API→gas/liquid/two_phase；GB/HG→`calc_relief_area_hg20570`，两相 HG 报错）。证据 `:610-635`。
- **参数与来源**（`ReliefAreaInput` `:72-115`）：`relief_mass_flow_kgs`（来自聚合结果 `psv_persist.py:464`）；`phase`、`P_back_pa`、`rho_L_kg_m3`、`T_k`、`M_kg_per_mol`、`Z`、`k_cp_ratio`、`omega`、`rho_g_kg_m3`、`P_relief_pa`、`overpressure_pct`、`installation_type`、`discharge_coefficient`、`gas_characteristic_X`、`Kb/Ksh/KN/Kp/Kw/Kv`（请求 `sizing_params`）；`P_set_pa`/`overpressure_pct`/`P_relief_pa` 由 `compute_psv_calculate` 覆写（`psv_persist.py:458-469`）。默认：`R=8.314`、API/GB `C_d=0.95`、API 液体 `K_v=0.975`、HG 液体 `C0=0.65`（容器）/`0.62`（管道）。

### 6.2 API 520 9th Annex C.2.2 完整 Two-Point Omega（`two_point_omega.py`）
- **入口**：`calc_two_point_omega`（`TwoPointOmegaInput`）。
- **公式**：
  - `ω = 9·(v_g/v_o − 1)`（Eq C.12；`v_o` 为入口两相比容，`v_g` 为 `0.9P_o` 处蒸汽比容；`ω<0` 报错）。
  - 临界压比 η_c 解 `η_c² + (ω²−2ω)(1−η_c)² + 2ω² ln η_c + 2ω²(1−η_c) = 0`（Eq C.14；二分 `[1e-6,0.999999]`，容差 `1e-12`，最多 200 次；`ω=0` 返回 0.5）。
  - `P_c = η_c·P_o`（Eq C.13）；`η_a = P_a/P_o`。
  - 临界（Eq C.18）：`G = η_c·√(P_o/(v_o·ω))`。
  - 亚临界（Eq C.19）：`G = √(−2[ω ln η_a + (ω−1)(1−η_a)])/[ω(1/η_a−1)+1] × √(P_o/v_o)`。
  - 面积（Eq C.21）：`A_mm² = 277.8·W_kg_h/(K_d·K_b·K_c·K_v·G)`，`W_kg_h=W_kg_s×3600`，`A_m²=A_mm²×1e-6`（277.8=1e6/3600）。
- **来源**：API STD 520 Part I 9th Ed. Annex C.2.2（`formula_ref = API_520 / 9th / Annex C.2.2`）。
- **参数**：`mass_flow_kgs`、`P_relieving_pa`、`P_backpressure_pa`、`v_inlet_m3_per_kg`、`v_vapor_0_9Po_m3_per_kg`、`K_d=0.85`、`K_b=K_c=K_v=1.0`（请求字段）。
- **证据**：`psv/two_point_omega.py:57-307`。

### 6.3 泄放工况聚合（`relief_aggregator_service.py`）
`calc_relief_aggregate`：取 **max `relief_mass_flow_kgs`** 为 `max_relief_mass_flow_kgs`，并取主导工况的 `relief_volume_flow_m3s` 与 `dominant_scenario`；**不做加和**。来源：API 521 7th §5.15.4。输入 `cases`（`ReliefCase`：scenario / W / Q / formula_ref），W/Q 不得为负，scenario 在 11 项 `BUILTIN_SCENARIOS`。证据 `psv/relief_aggregator_service.py:117-159`。

### 6.4 外部火灾泄放量（`fire_case_service.py`）
| 公式 | 表达式 | 来源 | 证据 |
|---|---|---|---|
| API 521 热输入/泄放量 | `Q_W = C·A_w^0.82·F`，`C=43200`（有排水消防）或 70900；`W = Q/h_fg` | API 521 7th §4.4.13.2.4.2 Eq.7/8 & Table 5 | `:191-216` |
| GB/HG 无保温 | `Ws_kg_h = 2.55e5·F·A_w^0.82/q_kJ_kg`；`W=Ws/3600` | GB/T 150.1-2011 附录 B.7.4 / 2024 附录 B / HG/T 20570.2-95 §7.0.10 | `:219-303` |
| GB/HG 有保温 | `Ws = 2.61·max(0, 650−t_rel)·λ·A_w^0.82/(δ·q_kJ_kg)` | 同上 | `:238-261` |
| 体积流量 | LIQUID `W/ρ_L`；否则 `W/1.2` | 代码未注明（气相用常数 1.2 kg/m³） | `:185-188` |
| 立式润湿面积 | `A = π·D·max(0, min(H·液位比, 7.6−底部高度))` | API 521 §4.4.13.2.4.2（7.6 m 上限） | `:129-138` |
| 卧式润湿面积 | `f=min(1,eff_h/D)·液位比`；`θ=2·acos(1−2f)`；`A_cyl=0.5·θ·D·H`；`A_head=2·A_end·f`；`A=A_cyl+A_head` | 同上 | `:139-150` |
| 封头面积 | 半球 `πD²/2`；椭圆 `1.084·D²`；平盖 `πD²/4` | 几何近似（代码未注明标准） | `:119-126` |
| 球罐（API） | `A = max(1.57·D², π·D·min(D, 7.6−底部高度))` | API 521 | `:151-157` |
| 润湿面积（GB） | 立式 `π·D·H·液位比`；卧式 `π·D·L_eff`（椭圆 `L+0.3D`）；球罐 `max(1.57D², πD·min(D, 7.5−底高))` | GB/T 150.1 B.7.4 / HG §7.0.10 | `:160-182` |
- **参数**：`FireCaseInput`（`:35-67`）`D_m`、`H_m`、`liquid_level_fraction`、`environment_factor_F`、`h_fg_j_per_kg`、`vessel_type`、`head_type`、`adequate_drainage_and_firefighting`、`bottom_elevation_m`、保温参数、`phase`/`rho_L_kg_m3`，来自请求 `scenario_params`；指数固定 0.82。

### 6.5 液体热膨胀（`other_cases_service.py`）
| 标准 | 表达式 | 来源 | 证据 |
|---|---|---|---|
| API 521 | `q_m3s = α_v·Φ/(1000·d·c)`；`W = q·ρ_L` | API 521 7th §4.4.12 Eq.2 | `:105-125` |
| HG/T 20570.2 | `Q_kJ_h=Φ·3.6`；`c_kJ=c/1000`；`V_m3h=α_v·Q_kJ_h/(ρ_L·c_kJ)`；`q=V/3600`；`W=q·ρ_L` | HG/T 20570.2-95 §7.0.1 | `:128-151` |
- **参数**（`ThermalExpansionInput` `:33-48`）：`alpha_v_per_c`（1/°C）、`heat_input_w`（W）、`specific_heat_j_per_kg_k`（默认 4186.8）、`relative_density`（缺省 `ρ_L/1000`）与 `rho_L_kg_m3`（缺省 `d×1000`）至少一项；来自请求 `scenario_params`/源流密度默认（`psv_persist.py:238-265`）。分发 `calc_thermal_expansion_case` `:154-166`。

### 6.6 HG/T 20570.2-95 §7 事故工况（`hg20570_cases_service.py`）
| 工况/入口 | 表达式 | 章节 | 证据 |
|---|---|---|---|
| 阀门误关闭 OUTLET_CLOSED | `W = max_normal_flow_kgs` | §7.0.1.1 | `:150-163` |
| 同上 BOTH_EMERGENCY_CLOSED | 调热膨胀公式 | §7.0.1 | `:164-188` |
| 循环水故障 / 不凝气 | `W=max_vapor_flow_kgs`；`Q=W/ρ`（有 ρ 时） | §7.0.2 / §7.0.4.1 | `:203-222` |
| 电力故障 | PUMP_STOP：`W=vapor_inflow_kgs`；无百叶空冷器：`W=0.75×normal_max_vapor_flow_kgs` | §7.0.3.1 / §7.0.3.2 | `:238-254` |
| 控制阀故障 OUTLET_CLOSED | `W=normal_flow_kgs` | §7.0.5.1 | `:283-292` |
| 控制阀故障 INLET_FAIL_OPEN_GAS | `w_kg_h = 3171.3·(Cv1−Cv2)·P_h·√(G_g/T)`；`W=w/3600`；`Q=W/G_g`；前置低压侧设计压力 `<2/3` 高压侧 | §7.0.5.2(1) Eq.(7.0.5) | `:294-316` |
| 控制阀故障 INLET_FAIL_OPEN_LIQUID | `Q_full_m3h = 2.735·Cv·√(ΔP_MPa/SG)`，`SG=ρ_L/1000`；`W_max_kgh=1.1·Q_full·ρ_L`；`W_relief=(W_max_kgh−normal_flow·3600)/3600` | §7.0.5.2(2)（IEC 60534-2-1 液体公式 +10% 裕量） | `:318-356` |
| 过度热量输入 VAPORIZATION | `W = Q_excess/h_fg` | §7.0.6 | `:384-394` |
| 过度热量输入 LIQUID_EXPANSION | 调热膨胀公式 | §7.0.6（§7.0.1） | `:395-419` |
| 管破裂液相 | `ΔP=P_high−P_low`；`W_kgh = 5.6·d²·√(ρ_L·ΔP_MPa)`；`W_kgs=W/3600`；与高压侧正常流量取较小值 | §7.0.8.2-§7.0.8.3 Eq.(7.0.8) | `:460-498` |
| 管破裂气相 | `A=π(d/1000)²/4`；`r_crit=(2/(k+1))^(k/(k-1))`；临界 `G=Cd·P1·√(M/(ZRT))·√[k(2/(k+1))^((k+1)/(k-1))]`；亚临界 `G=Cd·P1·√(M/(ZRT)·(2k/(k−1))·(r^(2/k)−r^((k+1)/k)))`；`W=G·A`；与高压侧正常流量取较小值；`ρ_g=P1·M/(ZRT)` | HG §7.0.8 + API 520 §5.6.3 | `:501-563` |
| 管破裂触发条件 | 低压侧设计压力 `< (2/3)·高压侧设计压力` 才适用 | §7.0.8.1 | `:112-130,566-571` |
| 易挥发物料进入 | 抛 `PSV_RUPTURE_DISC_REQUIRED`（应设爆破片） | §7.0.7.2 | `:584-588` |
| 化学反应失控 | 无批准动力学则抛爆破片错误；否则 `W=kinetics_relief_mass_flow_kgs` | §7.0.9.1 / §7.0.9.2 | `:599-615` |
- **参数**：各输入 dataclass 字段来自请求 `scenario_params`；`_scenario_input` 用源流 `liquid_density`/`vapor_density`/`temp`/`vapor_mw`/`vapor_z` 补默认（`psv_persist.py:228-265`；`R_GAS=8.314462618`）。

### 6.7 API 2000 7th 储罐紧急通风（`api2000_emergency_service.py`）
| 工况 | 公式 | 来源 | 证据 |
|---|---|---|---|
| FIRE | `Q_W=43192·F·A_wetted^0.82`；`Q_m3h=Q_W·0.86` | API 2000 7th §3.4 | `:192-195` |
| VACUUM | `Q_m3h=1013·A_wetted`；`Q_W=Q_m3h/0.86` | API 2000 7th §3.6 | `:196-199` |
| EMERGENCY | `Q_W=1.5·43192·F·A^0.82`；`Q_m3h=Q_W·0.86` | API 2000 §3.5 | `:200-204` |
| NORMAL | 返回 0（委派 `breathing_valve_service`） | 代码约定 | `:205-208` |
| 空气当量 | `Q_air_Nm3_h=881.55·Q_W·F/(1000·L_kJ_kg)·√((T_°C+273.15)/MW_g_mol)` | 内部参考表 F24 | `:210-225` |
| imperial | Btu/hr=`Q_W·3.41214`；gal=`V·264.172`；ft²=`A·10.7639` | 单位换算 | `:228-233` |
- 润湿面积覆盖：`vessel_geometry` 非空调 C-12 `calc_wetted_area`；`Api2000ReliefInput`（`:73-92`）：`tank_volume_m3`、`wetted_area_m2`、`design_pressure_kpa`、`vacuum_pressure_kpa`、`fire_heat_input_w`、`vessel_geometry`、`environment_factor`（默认 1.0，须 ∈[0,1]）、`scenario`、`imperial_units`、`latent_heat_kj_kg`、`relieving_temp_c`、`molecular_weight_g_mol`。

### 6.8 API 2000 正常/热呼吸 + 润湿面积（`api2000_normal_venting_service.py`）
来源：API 2000 5th Ed Table 2B（内部参考计算表）。
- 正常吸气 `normal_in = 0.94·max_liquid_outflow_m3_h`（XLS F29）；正常呼气 `normal_out = (1.01 若闪点>37.8°C 否则 2.02)·max_liquid_inflow_m3_h`（XLS F32）（`:187-193`）。
- 热吸气 F34：容量 ≤10→1.69；≤20→3.37；≤100→16.9；≤200→33.7 Nm³/h；>200 用四次最佳拟合（Table 2B C 列，Horner 降幂系数 `data/api2000_table_2b.json`）（`:57-62,88-93,113-118`）。
- 热呼气 F36：闪点 <37.8°C 时等于 F34；否则查 Table 2B D 列（线性插值、越界钳位）（`:199-208`）。Table 2B 27 档按 `capacity_m3` 线性插值（`:96-110`）。
- Total Normal Venting F38：`total_in = thermal_in_selected + normal_in`；`total_out = thermal_out_selected + normal_out`；取较大者及 basis（`:210-228`）。
- 卧式润湿面积 F18：壳 `h+diam≤9140` 时 `π·diam·tan/1e6`；否则 `tan·diam/1e6·acos((diam−2(9140−h))/diam)`；封头按 S25–S28；`to_9140=head+shell`；`total_75=0.75·(π·diam·tan/1e6+2·head_full)`；取 `max(total_75,to_9140)`（`:367-398`）。
- 立式润湿面积：`base=π·d²/4·base_exposed_pct/100`；按 `h==0` / `tan+h≥9140` / 否则取 `π·diam·高度/1e6 (+base)`（`:400-425`）。
- 球罐：`ac15=0`（h≥9140）/`π·d²`（h+diam≤9140）/`π·diam/1000·(9140−h)/1000`；`ac16=0.55·π·d²`；取 `max(ac16,ac15)`（`:427-453`）。
- 封头 S25–S28：全浸平盖 `2·πD²/4`、其他 `2·factor·D²`；部分浸平盖弓形面积，其他 `_head_partial_area`：`x=clamp(2(h_below−D/2)/D)`，`angle=acos(x)`，`segment=π/4−1/8(2angle−sin2angle)`，`A=segment·(D/1000)²·2·factor·4/π`；部分因子 `SEMI_ELLIPSOIDAL=1.09, TORISPHERICAL=0.842, HEMISPHERICAL=1.571`（`:69-73,314-354`）。
- 参数（`Api2000NormalVentingInput` `:126-140`；`Api2000WettedAreaInput` `:269-278`）：容量、最大流入/流出 m³/h、闪点标志、可选 thermal 值；几何为 mm 的 `tank_type/diameter_mm/shell_length_mm/elevation_mm/head_type/base_exposed_pct`；`_FIRE_HEIGHT_MM=9140`。

### 6.9 呼吸阀选型（`breathing_valve_service.py`）
- `calc_breathing_valve_api2000`：`pressure_setting_pa = 0.9·P_design_pa`；`vacuum_setting_pa = 0.05·P_design_pa`；`required_in/out = flow×thermal_breathing_factor`；从尺寸能力表 `2/3/4/6/8/10/12`（吸气 250/600/1100/2500/4500/7000/10000，呼气 350/850/1500/3500/6000/9500/13500 m³/h）选同时覆盖需求的最小尺寸；超出选 12" 并 `capacity_sufficient=False`。来源 API 2000 7th §5.4（docstring）。证据 `:59-67,135-184`。
- `calc_breathing_valve_from_normal_venting`：调 024 正常/热呼吸，以 `total_normal_inbreathing/outbreathing_m3_h` 为需求，`thermal_breathing_factor=1.0`（避免双重放大）。证据 `:187-206`。

### 6.10 CDTP 与选型/规则（无公式或查表）
- **CDTP 修正**（`cdtp.py:23-75`）：`CDTP = set_pressure_pa − superimposed_ba_pa`；校验 `set_pressure>0`、`superimposed>=0`、`CDTP>0`。来源 SUP-P5-PSV-002 V1.14 §4.4；启用条件 `back_pressure_type=="SUPERIMPOSED" and superimposed_pressure_pa>0`（`valve_validation.py:218-223`）。
- **API 526 孔口选型**（`orifice_service.py:148-202`）：遍历表 D~T（in² 表值 `:60-75`，`1 in²=0.00064516 m²`），选面积 ≥ 所需的最小孔口；`oversize_ratio=actual/required`；`>1.05` 生成 `oversize_warning`（不阻断）；超过 T 抛错。`formula_ref = API_526 / 7th / Table 1 / Table 2`。
- **孔口-法兰映射**（`orifice_flange.py`）：API 526 常量（`:42-90`）；`size_to_meter` 英寸→米 `×0.0254`；`get_candidate_orifices` 反向映射+高压档过滤（`:166-208`）；高温低分子量限制 `T>177°C 且 MW<10`（`:268-293`，API 520 §5.3.4）；法兰等级-孔口约束矩阵未填（None，仅 Warning）。
- **背压修正 Kb**（`kb_service.py:160-207`）：4 阶段——`SPRING_LOADED+bp_pct<=0→(1.0,"none")`；指定品牌且 `_KB_DATA`（LESER/Consolidated/Anderson_Greenwood 合成表，10/16/21% 点）线性插值；mixed 品牌 `mfr1+mfr2` 各插值算术平均；回退保守曲线 10%→1.00、16%→0.93、21%→0.87（`api520_fig30`）；`PILOT_OPERATED` 走保守回退并标 `en4126`；`_interpolate_kb` 超端点钳位（`:73-100`）。来源 SUP-P5-PSV-002 V1.14 §4.3；数据为 `SYNTHETIC_TEST_DATA`（待工艺工程师替换）。`SUPERIMPOSED` 的 `bp_for_kb` 置 0 后查 Kb（`valve_validation.py:226-235`）。
- **规则校验**（无公式）：`bellows_compat.py`（6 材料×ASTM+禁用子串；材料手册/NACE MR0175/API 571）；`valve_selection_rules.py`（HG/T 20570.2 资料 3.1–3.8 阈值 `set_pressure>3MPa`、`T>235°C`、`back_pressure_pct>10%`）；`valve_validation.py:82-329`（G7–G25 校验）。

### 6.11 AS 1210 / AS 1797 三类计算（`as1210_as1797_service.py`）
来源：模块 docstring 标明内部参考计算表（`.xls` SI sheet）；内部未逐条注明标准章节（写「内部参考表口径」）。
1. **火灾泄放 `calc_fire_relief`（`:340-555`）**
   - `P_kpaa = P_design_kpag·(1+overpressure_pct/100)+101.3`；API 系数 `k==1→315`，否则 `520·√[k·(2/(k+1))^((k+1)/(k-1))]`；AS 系数 `k==1→2.4`，否则 `3.948·√[同项]`。
   - API 润湿面积：`head=1.09·d²`；立式 `πd·((min(level,7500)−tan_line)/1000)+head`；卧式 `(π−α)·d·tt/1000 + head_h`，`α=acos(2(top−centerline)/d_mm)`，`head_h=(π/4−1/8(2α−sin2α))·d²·2·1.09·4/π`；`wetted_vessel=False` 取 0（`:252-277,350-358`）。
   - AS 润湿面积：`level<7620` 时 `πd(tt+0.5d+0.19d)`；立式 `πd((7500−tan_line+0.25·d_mm)/1000+0.19d/2)`；卧式 `(π−α)d·tt + 同式封头`，`α=acos(2(7500−centerline)/d_mm)`（`:222-249`）。
   - 热吸收：API `Q=(43.2 有排水 else 70.9)·F·A^0.82` kW；AS `Q=(43.2 有排水 else 72.0)·F·A^0.82` kW；`load_kg_h=Q/L_kJ_kg×3600`（`:368-380`）。
   - API 面积 `A_mm² = √((T_°C·9/5+492)·Z/MW)·load/(0.45359·C·Kd·(P_kpaa/6.8948)·Kb)·645.16`（`:280-295`）；AS 面积 `A = load/(0.9117·C·Kb·Kd·√((P_kpaa/1000)/(Z·8.314·(T_°C+273.15)/(MW·P_kpaa))))`（`:298-318`）。
   - 暴露面积 `π·D_m·t_m + 2·1.09·D_m²`；泄放温度缺省 `relief_T = P_kpaa/(P_op+101.3)·(T_op+273)−273`（`:426-437`）。
   - 非液化气 API 负荷 `0.45359·[0.1406·√(MW·P_psia)·(A_exp_ft²·(T_wall_R−T_rel_R)^1.25/T_rel_R^1.1506)]`（仅非润湿容器；`T_R=T_°C·1.8+32+460`，`P_psia=P_kpaa/6.8948`）（`:438-455`）。
   - 容器气容积/密度 `V=π·D_in³/12 + π·D_in²/4·(tt_mm/1000)`，`D_in=od−2·shell_wall_thickness_mm`；`ρ_g=P_kpaa·MW/(8.314·Z·(T_gas+273.1))`；`m_gas=V·ρ_g`（`:458-470`）。
   - 保压泄放常数：T 敏感 `Y=110000/(C_w·t_mm·(T_gas+273.1))`；P 敏感 `Y=10000/(C_w·t_mm·(273.1+T_min_dp))`（`:471-482`）。
   - AS 非液化气负荷 `(m_gas·Y + vessel_inlet_flow_lb_s)·3600`；非液化气面积 API `√((T_F+492)·Z/MW)·load/(0.4536·C·fire_kd·P_psia·fire_kb)·645.2`；AS `load/(0.9117·C·fire_kd·√(P_kpaa/1000·ρ_g))`（`:483-517`）。
   - 参数 `FireReliefInput`（`:39-78`）来自请求；`overpressure_pct∈[0,21]`、`insulation_factor∈[0,1]`、`compressibility∈(0,1]`、`k∈(0.1,2]`。
2. **管破裂 `calc_tube_rupture`（`:571-763`）**
   - `P_low_relief = P_low_design·(1+op%/100)+101.3`；`r_crit=(2/(k+1))^(k/(k-1))`；`P_crit=r_crit·(P_high_op+101.3)`；ΔP：液相 `P_high_op+101.3−P_low_relief`；气相/两相 `P_crit>P_low_relief` 时 `P_high_op+101.3−P_crit`，否则 `P_high_op+101.3−P_low_relief`（`:574-593`）。
   - `inner_d=od−2·wall`；`CSA=π·inner_d²/4`；液体 `wl = 2·1.265·inner_d²·C·√((ΔP/100)·ρ_L)` kg/h；气体密度 `ρ_g=(P_high_design+101.3)·MW/(8.314·(T+273)·Z)`；气体 `wv = 2·1.265·Y·inner_d²·C·√((ΔP/100)·ρ_g)` kg/h（`:595-624`）。
   - 闪蒸两相分配：`w86=1.265·d²·C·√(((P_high_op+101.3−P_low_relief)/100)·ρ_L)/CSA`；`w87=1.265·Y·d²·C·√((ΔP/100)·ρ_g)/CSA`；`w88=2·CSA`；`ratio=vf%/100`；`av=ratio·w87`；`al=ratio·w86`；`x100=w88·al/(w87+al−av)`；`x101=w88−x100`；`W_liq=w86·x101`；`W_vap=w87·x100`；负荷 L/V/B 对应 `wl`/`wv`/`W_liq+W_vap`（`:626-667`）。
   - 液体面积（英制）：`GPM=wl/ρ_L/60·1000/3.7854`；`ΔP_psi=(1.25·P_low_design−(P_back_kpaa−101.3))/6.8948`；`A_in²=GPM/38/0.62/Kb/Kv·√(SG/ΔP_psi)`；`×25.4²→mm²`（`:670-683`）。
   - 气体面积：`A_in² = wv·2.204622622/(C·Kd·(P_low_relief/6.8948)·Kb)·√((T_°C·1.8+492)·Z/MW)·25.4²`（`:684-693`）。
   - 两相面积 = `vapor_area + liquid_area`（`liquid_area` 无 `25.4²`，总 `×25.4²`，`:694-720`）。
   - AS 阀面积 `CSA·2/1.1·((P_high_design/1000+0.1)/(P_low_design/1000+0.1))`；爆破片面积 `2·CSA·√((P_high_design−P_low_design)/P_low_design)`（仅 `liquid_full_both_sides`）（`:722-740`）。
3. **控制阀失效 `calc_control_valve_failure`（`:779-960`）**
   - `P_relief=P_design·(100+op%)/100+101.325`；`ρ_g=(P_vessel+101.3)·MW/(8.314·(T+273)·Z)`；`SG=MW/28.9·288/(273+T)`；`P1_bara=(P_vessel+101.3)/100`；`P2_bara=P_relief/100`；`ΔP_bar=P1−P2`。
   - 膨胀因子 `Y=1.63/Cf·√(max(0,(P1−P2)/P1))`；`Y_corr=Y−0.148Y³`（Y<1.5）否则 1.0；气相阀容量 `Cv·Cf·P1·√SG·Y_corr/√Z/54.5·1000` kg/h。
   - 液体临界阈值 `threshold = P1 − (0.96−0.28·√(Pv/Pc))·Pv`（bara）；`ΔP<threshold` 时 `Cv/1.16·√(SG·ΔP)·1000`，否则 `Cv·Cf/1.16·√(SG·threshold)·1000` kg/h。
   - 各失效负荷：出口堵塞=`normal_vapor_rate`；入口液体失效 `max(liq_cap−normal_liq,0)`；入口气相失效/气体串流 `max(vap_cap−normal_vap,0)`（按 `normal_liquid_rate<=0` 分支）。
   - 面积因子 `2.2046/(C·Kd·Kb·(P_relief/6.8948))·√((T·1.8+492)·Z/MW)·645.2`；入口阀气相面积 `load·2.2046/(C·Kd·((P_relief−101.3)·0.14314+14.7)·Kb)·√((T·1.8+492)·Z/MW)·645.2`；入口阀液相面积 `GPM/(38·0.62·Kb·Kv)·√(SG/(1.25·set_psia−back_psia))·645.2`。

### 6.12 AS 1210 设定压力 + 火灾容量（`as1210_overpressure_service.py`）
来源注释：AS 1210 §4.3.1/§4.3.2/§4.4 + API 521 §3.4；CONFIG 表 `compound_delta_h_vap_natural_gas`、`compound_api521_thresholds`。
- TUBE_RUPTURE：`set_p=pressure_factor·MAWP`（factor 1.05~1.30），capacity=输入管破裂流量；CONTROL_VALVE_FAILURE：factor AIR 1.10/SIGNAL 1.20/POWER 1.15，`capacity=tube_rupture_mass_kg_s·0.5`；FIRE_CASE：`Q_W=coeff·F·A^exp`（默认 0.82），`capacity=Q/(ΔH_vap·1000)`（`:43-47,247-267`）。
- 系数：API_521→CONFIG `FIRE_COEFF_DEFAULT`（fallback 43192）；AS_1210→7.2e4；Jet fire→110000；用户显式 `fire_case_coefficient != 43192` 时优先用户值（`:149-172,242-245`）。ΔH_vap 默认 2260 kJ/kg；`use_xls_convention=True` 取 CONFIG `XLS_CONVENTION_208`（208 kJ/kg），表不可用回落 2260（`:129-146,233-237`）。
- path (b) 气/汽 `m'=m·Y_p+m'_p`，`Y_p=10000/(C_w·t_m·T_o)`；Jet fire `m'=m·Y_t+m'_p`，`Y_t=110000/(C_w·t_m·T_r)`；既有 path (a)/API 521：`Q=(43192 API 或 7.2e4 AS)·F·A^0.82`，`m=Q/(L_kJ/kg·1000)`（`:363-417,507-515`）。
- 组合入口 `calc_as1210_overpressure` 按 `capacity_basis`：`relief_sizing`/`fire_case`/`max`；imperial `psig=set_p·0.1450377`、`lb/s=capacity·2.20462`（`:60-62,269-274,540-568`）。

### 6.13 PSV 进出口管线压降（`line_pressure_drop.py`）
- 复用 `app.services.pipe.pressure_drop_service.calc_pressure_drop`（本模块构造 `PipeSegment`）。
- 入口上游 `P1_in = 101325 + set_pressure·(1+overpressure_pct)`；出口 `P1_out = 101325 + superimposed + set_pressure·max(back_pressure_pct,0)/100`；流量缺省 `W/ρ`；`dp_pct_of_set = dp_total/set_pressure×100`；阈值：入口 ≤3%，出口 SPRING_LOADED ≤10% / BALANCED_BELLOWS ≤50%（`:31-35,153-171`）；两相流返回 WARNING（`:157-161`）。理想气体密度兜底 `ρ=P·M/1000/(Z·8.314·T_K)`（`:57-72`）；物性兜底：液体 `ρ=1000,μ=1e-3`；两相 `ρ=500,μ=1e-4`；气体 `μ=1e-5`（`:75-100`）；默认入口管长/局部阻力 5 m/0.5、出口 10 m/1.5、粗糙度 4.6e-5 m（`:28-46`）。来源注释 API 520（`:284`）。
- 证据：`psv/line_pressure_drop.py:28-291`。

---

## 7. 火炬（flare）

### 7.1 火炬头马赫数/质量通量（`flare_tip.py`）
- **入口**：`calc_flare_tip(FlareTipInput)`（`POST /flare/tip` 默认模式）。
- **作用**：按目标马赫数算火炬头流速、实际马赫数、质量通量。
- **公式**（`_R_UNIVERSAL=8314.462618 J/(kmol·K)`，CODATA 2018）：`rho = P·MW/(R·T)`；`a = √(k·R·T/MW)`；`A=π·D²/4`；`v = M_target·a`；`M_actual = v/a`；`G = rho·v`。
- **来源**：API 521 7th Ed. §5.15.6（`formula_ref="API_521_§5.15.6"`）。
- **参数**：`D` header_diameter_m、`MW` mw_kg_kmol、`T` tip_temperature_k、`P` tip_pressure_pa、`k` specific_heat_ratio（>1）、`M_target` target_mach（默认 0.2，∈[0.05,1.0]）。
- **第三方**：无。
- **证据**：`flare/flare_tip.py:25,142-157`。

### 7.2 火炬总管管径（`header_sizing.py`）
- **入口**：`calc_header_sizing(HeaderSizingInput)`（`POST /flare/header-sizing` 默认模式）。
- **公式**（`_R=8314.462618`）：`rho = P·MW/(R·T)`；`a=√(k·R·T/MW)`；`A = W/(M_target·rho·a)`；`D=√(4A/π)`；`M_actual = W/(A·rho·a)`；`v=M_actual·a`；`G=W/A`。
- **来源**：API 521 7th Ed. §5.15.4（`formula_ref="API_521_§5.15.4"`）。
- **参数**：`W` relief_mass_flow_kgs（源于 `aggregate_flare_load`）、`T` avg_temperature_k、`P` avg_pressure_pa、`MW`、`k`、`M_target`（默认 0.5）。
- **第三方**：无。
- **证据**：`flare/header_sizing.py:86,144-156`。

### 7.3 等温可压缩流分段压降（`header_exact.py`）
- **入口**：`calc_header_exact(HeaderExactInput)`（`POST /flare/header-sizing` 且 `calculation_mode="exact"`）。
- **作用**：按内部参考 VBA `IsoComprFlo` 复刻分段可压缩管流压降、声速校核（英制中间量）。
- **公式**：
  - Z 因子 `_z_factor(p_psia,t_f,mw)`：15 系数多项式 + Newton `a6=d3³·p8/d2−d3²+d3·a5−a4`，`a7=3·p8·d3²/d2−2·d3+a5`，`a8=d3−a6/a7`，`|a8−d3|<1e-4`，返回 `p8·a8/d2`（`t1=t_f+460`，`d1=10.73·t1^1.5`，`d2=10.73·t1`，`d3=10.73·t1/p8`）。
  - Churchill 摩阻 `a=(−2.457·ln((7/Re)^0.9+0.27·ε/D))^16`；`b=(37530/Re)^16`；`f=8·((8/Re)^12+1/(a+b)^1.5)^(1/12)`。
  - `v_st=10.7316·(60+459.67)/(14.7·MW)`；`w=q_mmscfd·1e6/(24·v_st)`；声速 `c=223·√(k·(t_f+460)/MW)`；比容 `v=10.7316·(459.67+t_f)·Z/(p1·MW)`；`A_ft2=0.25·π·(D_in/12)²`；质量通量 `s=(w·v/3600)/A`；`Re=(D_in/12)·(1/v)·s/(μ_cp/1000·0.671969)`；`Δp_psi=(w²·v)·(0.000336·(L/100)·f/D_in^5)`（分段步长按 Δp∈[1%,2%]·p1 自动增缩；`s>c+0.1` 报超音速）。
- **来源**：`GPSA 10th Ed. §17 (Isothermal Compressible Flow)`；内部参考计算表 Rev.2。
- **参数**：管径/粗糙度/长度、标况流量 sm³/d、绝压 kPa、MW、气温 °C、粘度 cP、k、pressure_mode（`subtract_from_inlet` 默认 / `add_to_outlet`）。
- **证据**：`flare/header_exact.py:20,68-108,111-221`。

### 7.4 分液罐 K 值法 + 水封（`kod_sizing.py`）
- **入口**：`calc_kod(KodInput)`、`calc_water_seal(WaterSealInput)`、`calc_kod_sizing`（`POST /flare/kod-sizing` 默认模式）。
- **公式**：`u_perm = K·√((ρ_L−ρ_V)/ρ_V)`；`A=W/(ρ_V·u_perm)`；`D=√(4A/π)`；`u_act=W/(ρ_V·A)`；`limit_ratio=u_act/u_perm`。水封 `Δp=(P_header+P_surge)−P_seal_pot`；`h_seal=Δp/(ρ_water·g)`；`h_design=h_seal·safety_factor`。
- **来源**：API 521 7th Ed. §5.15.3（K 法）与 §5.15.5（水封）。
- **参数**：`K` 默认 0.3；`g=9.81`；`ρ_water=1000`；`safety_factor=1.5`（API 521 推荐 1.25–2.0）；surge 默认 0。
- **证据**：`flare/kod_sizing.py:21-24,160-272`。

### 7.5 卧式分液罐精确尺寸（`kod_exact.py`）
- **入口**：`calc_kod_exact(KodExactInput)`（`POST /flare/kod-sizing` `calculation_mode="exact"`）。
- **公式**：`q_l=m_l/(ρ_l·3600)`；`q_v=m_v/(ρ_v·3600)`；`d=micron·1e-6`；`C_Re²=0.13e8·ρ_v·d³·(ρ_l−ρ_v)/μ_v_cp²`；沉降速度 `u_c=1.15·√(g·d·(ρ_l−ρ_v)/(ρ_v·C_D))`（默认 `C_D=1.3,g=9.8`）；`A_req=q_v/u_c`；`D_min=√(4A_req/π)`；`V_liq=q_l·holdup_min·60+V_slops`；`L_gas=max(D_min,1.0)`；`L_min=(V_liq−π·D_min³/24)·4/(π·D_min²)+L_gas`。给定 D、L 后：`A_tot=πD²/4`；`A_slops=V_slops/L`；`A_liq=q_l·holdup·60/L`；`A_gas=A_tot−(A_slops+A_liq)`；圆弓面积二分 200 次反解 `h_liq`；`h_gas=D−h_liq`；`t_drop=h_gas/u_c`；`u_v=q_v/(n_pass·A_gas)`；`L_min_drop=u_v·t_drop·n_pass`；`L/D`。
- **来源**：内部参考计算表 Rev.1（代码未注明公开标准）。
- **参数**：默认 `vapor_passes=1`、`slops_volume_m3=0`、`liquid_holdup_min=30`、`C_D=1.3`、`g=9.8`。
- **证据**：`flare/kod_exact.py:15,60-82,107-166`。

### 7.6 简化火炬高度 + 辐射校核（`stack_design.py`）
- **入口**：`calc_stack_height`、`calc_radiation_check`、`calc_stack_design`（`POST /flare/stack-design` 默认模式）。
- **公式**：浮力抬升 `= 1.5·√(Q_total_mw)`；`H_eff=h_min+浮力抬升·dispersion_factor`；`H_stack=max(h_min,H_eff)`；`h_flame=flame_height_m`（缺省 `0.5·H_stack`）；`z_center=H+h_flame·cos(tilt)/2`；`r_slant=√(R²+z_center²)`；`q_w=Q_rad·1e6·cos(tilt)/(4π·r_slant²)`；`q_kWm2=q_w/1000`。
- **来源**：API 521 7th §7.4.2.2（`API_521_§7.4.2.2`）；§7.4.2.3+BEDD（`API_521_§7.4.2.3+BEDD`，BEDD 限值说明引 GB 50489 / API 521）。
- **参数**：`q ∈ {4.73 工艺管线, 6.31 人员, 12.6 应急} kW/m²`；稳定度系数 A=1.5,B=1.3,C=1.15,D=1.0,E=0.85,F=0.7（默认 D）；`h_min` 默认 10 m；`fraction_rad=0.20`；`flame_height_frac=0.5`；风速仅校验未入式。
- **证据**：`flare/stack_design.py:29-36,171-286`。

### 7.7 精确火炬高度（`stack_radiation.py`）
- **入口**：`calc_flare_stack_exact`、`calc_flare_tip_exact`（stack-design/tip 端点 `calculation_mode="exact"`）。
- **作用**：内部参考表（API 521 Chart C-2A/C-3B 拟合 UDF）算火焰中心、允许热辐射距离与所需高度/火炬头直径。
- **公式**：`w = 101.325/(8.3144·288.15)·MW·Q_sm3h`（kg/h）；`HVN_kg=HVN_MJ_sm3·(8.314·288.0)/(101.3·MW)`；`D_j=√(0.1161·(w/3600)/(P_kPa·Mach)·√(T_j/(k·MW)))`；`u_sonic=91.2·√(k·T_j/MW)`；`u_j=u_sonic·Mach`；`u_∞=wind_kmh/3.6`；`CL'=LEL/100·(u_j/u_∞)·(MW/28.966)`；`D_jr=D_j·(u_j/u_∞)·√(288.0·MW/T_j)`；`Q_kW=(w/3600)·HVN_kg·1000`；`X_c=_chart_x(D_jr,CL')`、`Y_c=_chart_y(...)`（查图拟合分段对数多项式，返回 m）；每工况 `k_net=k_allow−q_solar`；`R=√(τ·F·Q_kW/(4π·k_net))`；给定水平距离 `r` 则 `Δ=r−X_c`；`H=√(max(0,R²−Δ²))−Y_c`，取各工况最大 H。
- **来源**：`API RP 521 4th Ed. Para C.3` / 内部参考计算表。
- **参数**：`T_j`=flowing_temp_c+273；`τ`、`F`、`q_solar`、`k_allow` 各工况来自请求；`MW`、`k`、`Mach`、`P_kPa`、`LEL` vol%、风速 km/h、`HVN` MJ/sm³。
- **证据**：`flare/stack_radiation.py:20,80-140,143-292`。

### 7.8 高斯扩散 + 热辐射（`dispersion_service.py`）
- **入口**：`calc_dispersion(DispersionInput)`（`POST /flare/dispersion` 默认）；`calc_exact_dispersion(ExactDispersionInput)`（同端点 exact）。
- **公式（默认）**：Briggs `σ_y(x)=a_y·x·√(1/(1+b_y·x))`，`σ_z` 同式（A–F 表，可由 DB `compound_pasquill_sigma` 覆盖）；`Q_mol/s = m(kg/s)/MW·1000`；`C = Q_mol/(π·σ_y·σ_z·u)·exp(−H²/(2σ_z²))`；`Q_comb_W = m·50·1e6`（`_HEAT_OF_COMBUSTION_MJ_PER_KG=50`）；`q(r)=Q_comb_W/(4π·r²)/1000` kW/m²；`r_injury=√(Q_comb_W/(4π·4.7·1000))`、`r_lethality` 同式用 12.6 kW/m²（阈值可被 DB `compound_api521_thresholds` 覆盖）。
- **公式（精确，API 931 Ch.6 / 内部参考计算表 Rev.1）**：`ρ_air=0.1·P_mbar·28.96/(8.3144·T_a)`；`ρ_gas=0.1·P_mbar·MW/(8.3144·T_s)`；`v_exit=m/(ρ_gas·πD²/4)`；`Δh_plume=(v_exit·D/u)·(1.5+2.68·(0.001·P_mbar)·D·(T_s−T_a)/T_s)`；`h_eff=H+Δh`；`C(x,y,z)=q·(1/(2πσ_yσ_z u))·exp(−y²/(2σ_y²))·[exp(−(z−h_eff)²/(2σ_z²))+exp(−(z+h_eff)²/(2σ_z²))]`；地面 `=q/(2πσ_yσ_z u)·2·exp(−h_eff²/(2σ_z²))`；`C_max=2q/(e·π·u·h_eff²)·(σ_z/σ_y)`；σ_y/σ_z 用 `_SIGMA_Y_TABLE/_SIGMA_Z_TABLE` 分段幂律/对数二次表。
- **来源**：默认 API 521 §5.15 / Briggs 1973（点源高斯，含地面反射）；API 521 §5.15 Table 5-15；精确 `API 931 Ch.6`（内部参考表 Rev.1）。
- **参数**：释放速率、MW、风速、大气稳定度、释放高度、环境/排放温度、烟囱高/径、P_mbar、接收点 y/z 等（请求字段）。
- **证据**：`flare/dispersion_service.py:30-62,112-325`。

### 7.9 火炬噪声（`noise_service.py`）
- **入口**：`calc_flare_noise(FlareNoiseInput)`（`POST /flare/noise` 默认）；`calc_exact_flare_noise(ExactFlareNoiseInput)`（exact）。
- **公式（默认）**：`L_w = 145 + 10·log10(Q_kW/10)`；`L_p = L_w − 20·log10(r) − A(r)·r/1000 + D`（A 默认 1.5 dB/km，可 DB 覆盖；D 指向性默认 3 dB）；`L_eq = L_p + 10·log10(T_min·N/1440)`。
- **公式（精确，内部参考表）**：`Q_kW = Q_btu/h/3412`；声功率 `W_ac=1000·Q_kW·η`（η 默认 1e-6）；`PWL_total=10·log10(W_ac/1e-12)`；频带偏移 <500 Hz `−n_oct·8.5`，>500 Hz `−log2(f/500)·2.8`，500 Hz 0；`PWL_500=PWL_total−10·log10(Σ10^(offset/10))`；`r=hypot(H_ft,R_ft)`；`atten=20·log10(r)+0.5`；每带 `SPL=PWL−atten`，`SPLA=SPL+A_weight`；总 `SPLA=10·log10(Σ10^(SPLA/10))`；频带 31.5…16000 Hz（10 带）、A 计权 `(−39,−26,−16,−9,−3,0,1,1,−1,−6.6)`。
- **来源**：API 521 §6.4（10 MW 参考 145 dB(A)）、ISO 9613-2、ISO 1996 Leq,24h；精确计算按内部参考表（Flare Noise Prediction）。
- **参数**：Q_MW、距离 r、`event_duration_min`（默认 1）、`n_events`（默认 1）；精确版：MMscfd 或 lb/h、LHV、H_ft、R_ft、thermoacoustic_efficiency、freq falloff 等。
- **证据**：`flare/noise_service.py:78-128,140-141,171-218`。

### 7.10 聚合与自动填充（无独立公式）
- `relief_aggregator.aggregate_flare_load`：纯 DB 聚合——对每个 `selected_psv_id` 取 `required_relief_area` 最大工况为 dominant，再按情景求和（`flare/relief_aggregator.py:1-215`）。
- `auto_fill.build_flare_auto_fill`：输入建议/单位换算（m/s→km/h ×3.6；W/m²→kW/m² ÷1000；flow×24→sm³/d；粘度→cP ×1000；压力→kPa abs；LHV/MW 调 `CommonService.calculate_gas_heating_value`，LEL 调 `CommonService.safety_data`；混合 LEL 用 Le Chatelier：`1/LEL_mix=Σ(x_i/LEL_i)`，代码 `denom += frac/lel; mixed = 1/(denom/covered)`）（`flare/auto_fill.py:103-105,251-268`）。

---

## 8. 物性、防冻与脱水（psychro）

> 注：`chedl_wrapper.py` 位于 `pcs-backend/app/services/chedl_wrapper.py`（不在 `psychro/` 下），为全后端第三方物性库统一封装；`psychro/_glycol_dehydration/` 下另有 `behr.py`、`dewpoint.py`、`reboilers.py`。

### 8.1 第三方库统一封装（`chedl_wrapper.py`）
- **库版本**：`fluids==1.3.1`（`_CHEDL_VERSION`）、`CoolProp==6.6.0`（`_COOLPROP_VERSION`）；`_G=9.80665`。
- **fluids 透传接口**（`~977-1230`）：`v_Souders_Brown`→`fluids.v_Souders_Brown`；`K_separator_Watkins`→`fluids.K_separator_Watkins`；`K_separator_demister_York`→`fluids.K_separator_demister_York`；`K_Souders_Brown_theoretical`→`fluids.K_Souders_Brown_theoretical`；`v_terminal`→`fluids.v_terminal`；`API520_round_size`→`fluids.API520_round_size`；`reynolds_fluids`→`fluids.friction.Reynolds`；`friction_factor_fluids`→`fluids.friction.friction_factor`（Colebrook）；`one_phase_dP_fluids`→`fluids.friction.one_phase_dP`；`two_phase_dP_fluids`→`fluids.two_phase.two_phase_dP`；`two_phase_regime_fluids`→`fluids.two_phase.Mandhane_Gregory_Aziz_regime`；`pump_specific_speed_fluids`→`fluids.pump.specific_speed`；`pump_efficiency_corripio_fluids`→`fluids.pump.Corripio_pump_efficiency`；`motor_round_size_fluids`→`fluids.pump.motor_round_size`；`api520_area_gas_fluids`→`fluids.safety_valve.API520_A_g`；`api520_area_liquid_fluids`→`API520_A_l`；`api520_area_steam_fluids`→`API520_A_steam`；`control_valve_size_liquid_fluids`→`fluids.control_valve.size_control_valve_l`（+`Kv_to_Cv`）；`control_valve_size_gas_fluids`→`size_control_valve_g`（+`Kv_to_Cv`）。
- **自研 fallback（fluids 无接口）**：`time_to_empty` `t=(A_tank/(C_d·A_orifice))·√(2h0/g)`，`Q=C_d·A·√(2gh)`（`C_d=0.62`，`:184-220`）；`tank_level_to_volume` 平底 `V=π(D/2)²h`，2:1 椭圆封头 `h_head=D/4`、`V_head_full=πD³/24`、`h≤D/4` 时 `V_head=V_full·x²(3−x)`（`:223-265`）。
- **控制阀（SPEC §3.2.1 自研）**：`Cv=Q·√(SG/ΔP)`；`Kv=Q·√(ρ/(1000·ΔP))`；气体 `x=ΔP/P1`、`F_γ=γ/1.4`、`Y=1−x/(3·F_γ·x_T)`、`Cv=Q/(N9·F_p·P1_bar·Y·√(x/(M·T1·Z)))`（`N9=0.0865,F_p=1`）（`:289-409`）。
- **流量计（SPEC §3.2.2 自研）**：孔板/文丘里/喷嘴的 C、ε 公式见 §2.1（`:412-577`）。
- **明渠（SPEC §3.2.6）**：Manning `Q=(1/n)·A·R_h^(2/3)·√S`、`V=(1/n)·R_h^(2/3)·√S`；矩形临界水深 `y_c=(Q²/(g·b²))^(1/3)`；水跃 `y2=0.5·y1·(√(1+8Fr1²)−1)`（`:601-749`）。
- **湿空气（CoolProp 6.6.0 `HumidAirProp.HAPropsSI` 直接调用）**：`W=HAPropsSI("W","T",T_K,"R",RH,"P",P_Pa)`（湿度比）、`"D"`（露点）、`"B"`（湿球）、`"H"`（焓）、`"V"`（比容）；盘管 `Q_sensible=1006.0·(T_in−T_out)`，`Q_latent=(H_in−H_out)−Q_sensible`（引 ASHRAE Handbook Fundamentals 2021 §1.2）（`:776-969`）。
- **证据**：`pcs-backend/app/services/chedl_wrapper.py:1-1611`。

### 8.2 饱和水含量（`saturation_water_content_service.py`）
- **入口**：`calc_saturation_water_content`、`calc_saturation_water_content_metric`（`POST /psychro/saturation-water-content/calculate`）。
- **作用**：RH=100% 下每标方干空气饱和水含量。
- **公式**：核心 `W_raw = HAPropsSI("W","T",T_c+273.15,"R",1.0,"P",P_kpa·1000)`（经 `chedl_wrapper.humid_air_humidity_ratio`）；酸性气体修正（ISO 18453 简式）：`x_acid=CO2+H2S`，若 `>0.40` 则 `f=min(1.05, 1+0.05·(x_acid−0.40)/0.60)`，`W=W_raw·f`；单位换算 `mg/Sm³ = W·1.2923·1e6`（干空气密度 1.2923 kg/Sm³，ASHRAE Fundamentals 2021 §1.1）；`lb/MMscf = mg/Sm³·0.062428`。
- **来源**：ASHRAE RP-1845 / Fundamentals 2021 + CoolProp（`formula_ref="ASHRAE_RP-1845_CoolProp"`）；SPEC §3.2.5 P6-PSY-001；酸性修正标 ISO 18453 简式。
- **参数**：T ∈ [−50,100] °C；P ≤ 1.01325e7 Pa；`_FORMULA_VERSION="SATURATION_W_v1.0-p6-4-task4"`；lru_cache 4096。仅湿空气，不含天然气。
- **第三方**：CoolProp `HumidAirProp.HAPropsSI`（经 wrapper）。
- **证据**：`psychro/saturation_water_content_service.py:190-396`。

### 8.3 天然气水含量（`natural_gas_water_content_service.py`）
- **入口**：`calc_natural_gas_water_content(Spec)`（`POST /psychro/natural-gas-water-content/calculate`）。
- **作用**：按温度压力选 Bukacek/Behr 与 Kazim 关联式并做 CO2/H2S 加权。
- **公式**：`t_f=9/5·T_c+32`；`P_psia=(P_kpa/100)·14.50377`；输出 `mg/Sm³ = lb/MMscf·35.315/2.205`。
  - Behr：`ln W = −17.48151 + (−4528899.1/T_k²) + (753855200.0/T_k³) + 14.96074·lnP + (−2.187018)(lnP)² + 0.0990396(lnP)³ + 0.390777(ln(P/T_k))² + (−0.101408)(ln(P/T_k))³`（`T_F+460`）。
  - Kazim（T≤180°F）：`x=(P_psia−350)/600`；`a=a0+a1x+a2x²+a3x³`，`b=b0+b1x+b2x²+b3x³`；`W=a·b^T_F`（<100°F 与 ≤180°F 两套系数；>180 返回 0）。
  - GPSA_20_8：`a=1.28071e-6·lnP−3.96623e-5`、`b=−0.00128209·lnP+0.0395002`、`c=−0.271936·lnP+3.6719`，`W=exp(aT²+bT+c)`；GPSA_20_9：`a=1.16889e-6·lnP−3.81435e-5`、`b=−0.00107905·lnP+0.0378967`、`c=−0.0523487·(lnP)³+1.10222·(lnP)²−7.92621·lnP+20.9942`，`W=exp(aT²+bT+c)`。
  - 选式：`P>1100 psia 或 T>180°F` 用 Behr，否则 Kazim；混合 `W=(hc%·W_hc + CO2%·W_CO2 + H2S%·W_H2S)/100`，`hc%=100−CO2%−H2S%`。
  - 酸性气体映射（已纠正 XLS 交叉接线）：CO2 走 GPSA 20-9，H2S 走 GPSA 20-8，即 `CO2%·W_GPSA_20_9 + H2S%·W_GPSA_20_8`（XLS 原表把两张图接反，服务按图题纠正；fixture `known_xls_defects` 记录该缺陷）。
- **来源**：内部参考计算表 F29/F30（代码未注明公开标准）；适用 60–300°F、300–2000 psia、酸性气体 ≤40 mol%。
- **参数**：温度、压力、CO2/H2S mol%；`_LB_MMSCF_TO_MG_SM3`。
- **证据**：`psychro/natural_gas_water_content_service.py:116-239`。

### 8.4 水合物抑制（`hydrate_inhibition_service.py`）
- **入口**：`calc_hydrate_inhibition`（正向）、`calc_hydrate_inhibition_inverse`（`POST /psychro/hydrate-inhibition/inverse/calculate`）。
- **作用**：抑制剂注入量与所需浓度。
- **公式**：
  - Hammerschmidt：`ΔT_°F = K·X/(M·(1−X))`，`X=wt%/100`；K 默认 MEOH=2335、EG=2220、DEG=2335、TEG=2500、NaCl=1297（可 DB 表 `compound_hammerschmidt_K` 覆盖）。
  - Nielsen 1988：`ΔT_F = Σ(y_i·(A_i+B_i·x+C_i·x²))/Σy_i`（CH4/C2H6/C3H8/iC4H10/N2/CO2/H2S，C=0），盐水修正 `−0.0015·brine_wt%·T_F`；`ΔT_C=ΔT_F·5/9`。
  - 正算注入：`water_removed_lb/d=Q_mmscfd·(W_in−W_out)`；`injection_lb/d=water_removed/X`；`injection_gpd=injection_lb/D/ρ(lb/gal)`（密度：MEOH 6.63、EG 9.26、DEG 9.36、TEG 9.35、NaCl 10.5）。
  - 反算（内部参考表）：`wt%_H = 100·M·ΔT_°C/(K·5/9+ΔT_°C·M)`（XLS G53）；`wt%_N = (1−e^(−ΔT/72))·M/((1−e^(−ΔT/72))·M+e^(−ΔT/72)·18)·100`（I53）；E58 选择：仅 MEOH 且 Hammerschmidt>20 wt% 用 Nielsen；`注入 kg/h = 游离水·W/(C_in−W)`，`lb/h=kg/h·2.20462262185`，`gpd=lb/h·24/ρ`。
- **来源**：Hammerschmidt 1934；Nielsen 1988 / GPA RR-114 Table 2-3（工艺室 2026-10-15）；GPSA §20.3；反算按内部参考表（G53/I53/E58/E41:G46）。
- **参数**：QS、W_in/W_out（lb/MMscf）、抑制剂类型/分子量/密度、盐浓度、目标降凝点等；`_INHIBITOR_MW`（32.04 等）、`_XLS_020_INHIBITORS` 表。
- **证据**：`psychro/hydrate_inhibition_service.py:72-117,236-445,489-606`。

### 8.5 甘醇脱水（`glycol_dehydration_service.py`）
- **入口**：`calc_glycol_dehydration`（`POST /psychro/glycol-dehydration/calculate`）。
- **作用**：TEG/DEG 脱水塔效率、理论级数、塔径、高度、再沸器负荷、贫甘醇浓度、露点。
- **公式**：
  - `η = 1 − W_out/W_in`；`water_lb/d=(W_in−W_out)·Q`；`glycol_gal/d=GPM·1440`；`water_gal/d=water_lb/d/8.34`；`L/V = glycol_gal/d / water_gal/d`。
  - 修正：`|L/V−242|/242 ≤ 0.05` 系数 1.0；否则 `r=(L/V)/242`，`c_N=r^(−0.5)`，`c_D=r^(0.5)`。
  - `N_min = max(1, ceil(ceil(ln(1/(W_out/W_in))/ln α)·c_N))`；设计 α 默认 TEG 4.5、DEG 2.8（`:399-495`）。
  - TEG 损失 `0.5·Q_mmscfd` gal/d；接触塔径 `D_in = (12 + 2·Q^(1/3)·1.5)·c_D`。
  - NTU（Kremser）：`NTU=(W_in/W_out−1)/(α−1)`；高度 `H=NTU·HETP+vapour_space+sump`（HETP 默认 4 ft；>200 ft 报错）；满塔径 `D_full_in=7.1187·√Q`（K=120.76/√288 XLS 标定，Q∈[144,432] 外告警）。
  - 露点（Behr 反解）：`f(T)=W_baseline(T,P)−W_target=0`，brentq [60,200]°F（无解扩到 [−100,300]），失败回退牛顿法；`T_dew_adjusted=T_dew−approach`（默认 5°F，XLS E25）。
  - 再沸器汽提气占位：`SGR=1.5·(T_F+459.67)/P_psia·(1−x)/x`（x=lean 默认 0.99）；`duty_kW=Q_btu/h·0.000293071`。
  - **Behr 系数**（`_glycol_dehydration/behr.py`，`data/behr_coefficients.json` 7T×4P）：`T<60°F`：`log10W=A0+A1·T_F+A2·T_F²+A3·log10P`（2.1430, 0.01850, −0.000042, −0.9800，Bukacek 1990 Table 3）；否则双线性插值。酸性修正（general / high_acid 统一）：Wichert & Aziz 1972 `ε=120·[(y_CO2+y_H2S)^0.9−(y_CO2+y_H2S)^1.6]+15·[y_H2S^0.5−y_H2S^4]`（`y` 为摩尔分率），`W_corr=W·(1+ε/100)`。
  - **再沸器/汽提**（`_glycol_dehydration/reboilers.py`）：`Cp_teg=d·T²+e·T+f`（d/e/f 为含水量 wt% 的二次多项式，XLS UDF）；`P_teg=(exp(−34.422488194)·t_c^7.3126052367/7.5)·0.145113214186` psia；`m_glycol=water_removal·circulation(gal/lb)·ρ_teg`；`water_in_lean=(1−lean)·m_glycol`；总液 `m_glycol+water_removal`；汽液平衡分率 `d_w=c_w·200`、`d_t=c_t·P_teg`、`e_w=d_w/(d_w+d_t)`；气相摩尔分率 `f_w=(e_w·18)/(e_w·18+e_t·150.17)`；`teg_loss=water_removal/f_w−water_removal`；`Q_sensible=Cp_teg·m_total·(T_reboiler−T_enter)`；`Q_vap_teg=238·teg_loss`；`Q_vap_h2o=845·water_removal`；`Q_total=Q_vap_h2o+Q_vap_teg+Q_sensible`（无 +10% 裕量）；汽提气 `SGR=6.5·(P_sat_mmHg/P_total_mmHg)·(1−X)/X`；`log10(P_sat_mmHg)=15.30−8500/T_K`（Antoine）；`P_total_mmHg=P_psia·51.7149`；贫甘醇浓度 GPSA Fig 20-4 离散点 (380°F,0%,98.8)、(400,0,99.3)、(400,3,99.7)、(400,6,99.9) 分段线性。
- **来源**：GPSA §20.4 + Campbell 2000（SPEC §3.9.1）；参考内部计算表（XLS E23/E25/E40/E58/E60–E80）、GPSA Eq.20-5、Fig 20-4；Bukacek 1990；Wichert & Aziz 1972 HP 51(4) 119-122。
- **参数**：入/出口水含量 lb/MMscf、气量 MMscfd、GPM、塔板数、relative_volatility、HETP、reboiler T、contactor P/T 等；默认 `_TEG_DENSITY_LB_PER_GAL=9.3876`、`_WATER_DENSITY=8.34`、`_LV_REFERENCE=242`、`_FULL_COLUMN_K_DEFAULT=7.1187`、`_STRIPPING_K_DEFAULT=1.5`。
- **第三方**：`scipy.optimize.brentq`（露点反解）。
- **证据**：`psychro/glycol_dehydration_service.py:322-935`；`_glycol_dehydration/behr.py:109-267`；`_glycol_dehydration/dewpoint.py:1-129`；`_glycol_dehydration/reboilers.py:126-394`。

### 8.6 CoolProp 版本与湿空气端点
- `coolprop_version.get_coolprop_version()` 仅运行时查 CoolProp 版本（`CoolProp.get_global_param_string("version")`，回退 `__version__`/`"unknown"`），无计算公式（`psychro/coolprop_version.py:1-49`）。
- `POST /psychro/{humidity-ratio,dew-point,wet-bulb,enthalpy,specific-volume,cooling-coil}` 直接调 `chedl_wrapper.humid_air_*`（CoolProp `HAPropsSI` 对应 W/D/B/H/V；盘管显热/潜热式见 §8.1；`app/api/v1/psychro.py:139-372`）。

---

## 9. 闪蒸（flash）

### 9.1 热力学后端与物性（`thermo_factory.py`）
- **入口**：`build_thermo(system_type, zs, cass)`；`THERMO_METHOD_MAP`：`LIGHT_HYDROCARBON→PRMIX`、`GAS_PROCESSING→SRKMIX`、`POLAR→NRTL`、`WATER_STEAM→CoolProp`。
- **公式/实现**：
  - `Psat`：水 → `_water_Psat`（chemicals iapws95）；轻烃/甲醇 → Wagner_original `ln(P_sat/P_c) = (aτ + bτ^1.5 + cτ^3 + dτ^6)/(1−T/T_c)`（τ=1−T/Tc，系数 `_WAGNER_TABLE`，来自 chemicals Wagner Original McGarry.tsv）。
  - `Tsat`：水 `iapws95_Tsat`；其余 50 次牛顿反演 `T ← T − (P_calc−P)/dWagner_dT`，初值 `max(0.9·T_b,100)`，收敛 1e-3（Pa）。
  - `FlashPT`：调用 thermo 0.6.1 `FlashVL` / `FlashPT` 物性闪蒸（PRMIX 含 ChemSep PR `kij`；SRKMIX 不含 kij；NRTL 用 ChemSep NRTL 参数 + IdealGas；CoolProp 用 PropsSI），返回 `(vfrac, y, x)`；单组分直接构相态（Wagner Psat 或 CoolProp 饱和压力判相）。
  - `H_PT` / `S_PT`：取 thermo 物性闪蒸的 `H()` / `S()`（J/mol、J/mol·K）；CoolProp 无解时回退 `chemicals.iapws.iapws95_properties` 的 H/S（质量基 × MW）。
  - `FlashPH` / `FlashPS`：`_solve_flash_P` 用 `FlashPT` 的 VF 单调性对数二分定位 `P_dew`/`P_bubble`，在两相区/单相区分支用 `brentq` 解 `H(P)=target` 或 `S(P)=target`（xtol=1e-5 Pa）。
  - `_validate_and_normalize_zs` 非负/有限并归一化（`|Σ−1|>1e-6` 自动除以和）。
- **来源**：Peng-Robinson / SRK / NRTL 立方型与活度系数模型；Wagner 方程注释引 `chemicals/vapor_pressure/Wagner Original McGarry.tsv`；物性实现基于 thermo 0.6.1。
- **参数**：`_CRITICAL_TABLE`（Tc,Pc,ω）、`_CP_GAS_TABLE`/`_CP_LIQ_TABLE`（仅保留兼容 `Cp_gas`/`Cp_liq` 接口，不再用于 H/S）、`_TB_TABLE`、`_MW_TABLE`、`_FLUID_NAME_TO_CAS`（WATER/METHANE/ETHANE/PROPANE/N_BUTANE/ISOPENTANE/N_HEXANE/METHANOL）。
- **第三方**：`thermo==0.6.1`（`ChemicalConstantsPackage`、`CEOSGas/CEOSLiquid`、`IdealGas/GibbsExcessLiquid`、`NRTL`、`PRMIX/SRKMIX`、`FlashVL/FlashPT`、`IPDB`）；`CoolProp==6.6.0`（`PropsSI`）；`chemicals==1.5.2`（`Wagner_original`、`dWagner_dT`、`iapws.iapws95_*`、`Clapeyron`）。
- **证据**：`flash/thermo_factory.py`（`_WagnerBaseThermo`、`PRMIXThermo`、`SRKMIXThermo`、`NRTLThermo`、`CoolPropThermo`、`_solve_flash_P`、`build_thermo`）。

### 9.2 闪蒸求解器（`flash_service.py`）
- **入口**：`POST /flash/calculate`（PT_FLASH/PH_FLASH/PS_FLASH/SATURATION）、`POST /flash/bubble`、`POST /flash/dew`（BUBBLE_P/BUBBLE_T/DEW_P/DEW_T）；`calc_pure_fluid_bubble_point_pa` 供限流装置节流闪蒸校核。
- **公式/算法**：
  - `PT_FLASH(zs,T,P)`：直接调 `thermo.FlashPT`（thermo 0.6.1 PRMIX/SRKMIX/NRTL/CoolProp）。
  - `BUBBLE_P=Σ z_i·P_sat_i(T)`；`DEW_P=1/Σ(z_i/P_sat_i(T))`。
  - `BUBBLE_T`：`brentq` 解 `Σ z_i·P_sat_i(T)−P=0`，T∈[200,600] K，xtol 1e-10；`DEW_T`：`brentq` 解 `1/Σ(z_i/P_sat_i(T))−P=0`。
  - `PH_FLASH`：`_solve_flash_P(...,"H")` 按 VF 定位两相区后 `brentq` 解 `H_PT(PT_FLASH(zs,T,P))−H=0`（xtol=1e-5 Pa），失败抛 `FlashConvergenceError`。
  - `PS_FLASH`：`_solve_flash_P(...,"S")` 用 `brentq`（非单调回退 65 点网格）解 `S_PT(PT_FLASH(zs,T,P))−S=0`。
  - `SATURATION(fluid,P|T)`：水 → `_water_Tsat/_water_Psat` + Clapeyron 汽化焓 `h_fg=T·(V_g−V_l)·dPsat/dT`（iapws95，J/kg）；轻烃 → Wagner 牛顿反演（初值 `max(0.9·T_b,100)`，1 Pa 收敛，[50,Tc·0.999] 截断）+ `chemicals.phase_change.Clapeyron(T,Tc,Pc,dZ=1.0,Psat)`（J/mol 再除 MW）；P>Pc 或 T>Tc 抛 `SaturationRangeError`。
- **来源**：thermo 0.6.1 物性闪蒸（PR/SRK/NRTL）+ CoolProp 6.6.0（水）；SATURATION water→iapws95、hydrocarbon→Wagner+Clapeyron。
- **参数**：zs（已归一化）、T(K)、P(Pa)、H(J/mol)、S(J/mol·K)、fluid 名或 CAS。
- **第三方**：`scipy.optimize.brentq`；`thermo==0.6.1`；`CoolProp==6.6.0`；`chemicals==1.5.2`（`dWagner_dT`、`Clapeyron`、`iapws.*`）。
- **证据**：`flash/flash_service.py`；`flash/thermo_factory.py::_solve_flash_P`。

### 9.3 饱和水含量对账 helper（`saturation_helper.py`）
- **入口**：`flash_saturation_water_content(T_c,P_kpa)`、`verify_saturation_w`、`get_golden_saturation_w_kg_kg`。
- **作用**：flash 模块与 ASHRAE 黄金 fixture 对账的薄封装；生产口径委托 `psychro.saturation_water_content_service`。
- **公式**：`W = calc_saturation_water_content_metric(T_c, P_kpa).saturation_w_kg_kg`（内部 `HAPropsSI("W")`）；容差 `|w−golden|/golden ≤ 1%`；数据 `pcs-backend/data/golden_saturation_w_ashrae.json`。
- **来源**：ASHRAE Fundamentals 2021 Table 1（V1.2 D2）；ASHRAE RP-1845 / CoolProp（`formula_ref="ASHRAE_RP-1845_CoolProp"`）。
- **第三方**：CoolProp 6.6.0 `HumidAirProp.HAPropsSI`（经 `chedl_wrapper`）。
- **证据**：`flash/saturation_helper.py`；`psychro/saturation_water_content_service.py`。

---

## 10. 换热器（heat）

### 10.1 热虹吸循环安装高度（`thermosiphon_service.py`）
- **入口**：`POST /thermosiphon/calculate` → `calc_thermosiphon_circulation(ThermosiphonCirculationInput)`；`pipe_friction_head_m(...)` 辅助。
- **作用**：壳程压力平衡求汽包与换热器标高差及最终安装高度。
- **公式**：单相 Darcy 摩阻 `P11 = f·(L_eq/D_i)·v²/(2g)`（`_G=9.81`）；驱动项 `driving_coeff=(ρ_drum−ρ_shell)/ρ_drum`（m 液柱/m）；两项式（调用方传入 XLS P11/P12）：`ΣP11=inlet_const+outlet_const+shell_const`，`ΣP12=inlet_coeff+outlet_coeff+shell_coeff`；`Hx=ΣP11/(driving_coeff−ΣP12)`；`Hxo=safety_factor·Hx`（默认 1.5）；复核 `drive_ratio=driving_coeff·Hxo/(ΣP11+ΣP12·Hxo)`，≥1 PASS；分母≤0 或无密度驱动差 → 422。
- **来源**：`GPSA 20.4` — "Thermosiphon Circulation / Shell-side Pressure Balance"；source "XLS 132汽包安装高度计算(2014.6.12) P11/P12 两项式；SUP-010 §3.5"。出口两相/壳程沸腾关联式不在服务内重建（XLS/工艺室职责）。
- **参数**：`circulation_type` HORIZONTAL/VERTICAL、Ds、D_drum、H1、ρ_drum、ρ_shell、T（仅校验）、三项 P11/P12、safety_factor（请求字段）。
- **证据**：`heat/thermosiphon_service.py:7-45,68-71,161-199,261-335`。

### 10.2 换热器重量估算（`weight_estimate_service.py`）
- **入口**：`estimate_weight(WeightEstimateInput)`（`POST /heat/{heat_id}/weight-estimate`）。
- **作用**：5 段壳体+管束+折流板+管箱重量。
- **公式**（`ρ` 按材质：carbon_steel 7850，SS304/316/316L 8000）：
  - 筒体 `W=π·D·L·t·ρ`；封头 `A=πD²/4+π·D·h_straight`，`W=A·t·ρ·N_heads`。
  - 法兰查表（ASME B16.5/HG/T 20592 简化 `(class,DN)` kg/件，默认 50 kg）×件数。
  - 接管 `OD` 查表（B16.9 Sch40S），`ID=0.85·OD`；`W_single=π/4·(OD²−ID²)·0.2·ρ`；总 `×N×1.4`（补强系数）。
  - 鞍座查表（NB/T 47065-2018，kg/件，默认 100 kg）×件数。
  - 管束 `W=N·π/4·(OD²−ID²)·L·ρ`（`ID=OD−2t`）；折流板 `W=N·π/4·D²·t·ρ`。
  - 管箱（BEM/AEL/BEM_FIXED）：`W=2·W_head_single·0.7`；其余 0。总重 `= shell_total+tube+baffle+channels`；`shell_total=cylinder+heads+flanges+nozzles+saddles`。
- **来源**：TEMA 9th Ed. §5；ASME VIII-1 UG-32（2:1 椭球封头）、ASME B16.5、ASME B16.9、NB/T 47065-2018；简化版供 MVP（docstring 明示生产应查表）。
- **参数**：TEMA 几何/件数/材质；默认 `head_count=2`、`head_straight_m=0.025`、`flange_count=2`、`nozzle_count=4`、`saddle_count=2`。
- **证据**：`heat/weight_estimate_service.py:27-60,147-297`（源码明示 fluids/chemicals 无对应函数，全部自研）。

### 10.3 换热数据落库与 HTRI 映射（`heat_data_service.py`）
- 仅持久化 `HeatCalcInput`（47+ 字段）到 `HeatResult`（`save_heat_calc_result`）、`AcheParams`/`EnthalpyTable` 校验（≥10 温度点、t_k 严格升序、50–1500 K）与 `map_htri_to_heat_input` 字段映射/单位换算（shell_dia_m→mm、baffle_spacing_m→mm、K−273.15→°C、`_pick` Excel 优先）；无计算公式。
- 来源：`_FORMULA_VERSION="HTv1.0-p5-4-2"`；`ADR-0027`、`SUP-009 §3.1`、DICT V3.7 §3.1.1–3.1.6。
- **证据**：`heat/heat_data_service.py:25-26,117-319,450-567`。

---

## 11. 明渠（open_channel）

### 11.1 Manning 均匀流
- **入口**：`calc_manning_flow`（`open_channel/manning.py:155-230`）；`POST /api/v1/open-channel/manning/calculate`（`app/api/v1/open_channel.py:86-130`）。
- **作用**：已知断面/水深/坡度/糙率求流量、流速、水力半径。
- **公式**：`Q=(1/n)·A·R^(2/3)·√S`；`R=A/P`；`v=Q/A`。断面几何：矩形 `A=b·h`、`P=b+2h`；梯形 `A=(b+m·h)·h`、`P=b+2h·√(1+m²)`；圆形 `θ=2·arccos(1−2h/d)`、`A=(d²/4)·(θ−sinθ)/2`、`P=d·θ`。
- **来源**：SPEC §3.2.6 第一项；`formula_ref="MANNING_§3.2.6"`（代码未注明外部标准章节）。
- **参数**：`Q` m³/s；`n` Manning 糙率（默认 0.013）；`A` m²；`P` m；`R` m；`S` 坡度；`b`、`h`、`m`、`d`、`θ`（请求字段 `cross_section_json`、`depth`、`manning_n`、`slope`）。
- **第三方**：无（`fluids` 未调用，见 P6-OPEN-001 / ADR-0030 V1.2 决策 7）。
- **证据**：`open_channel/manning.py:125-230`。

### 11.2 最优水力断面
- **入口**：`calc_optimal_section`（`section.py:186-280`）；`POST /api/v1/open-channel/section/calculate`。
- **公式**：矩形 `k=Q·n/√S`；`h=(k/2^(1/3))^(3/8)`；`b=2h`；Manning 反算 `Q_check`。梯形 `denom=2√(1+m²)−m`；`h=(k·2^(2/3)/denom)^(3/8)`；`b=2h(√(1+m²)−m)`（即 `b/h=2(√(1+m²)−m)`）。圆形：二分法求 `h∈(1e-6,d)`，容差 `1e-9·d`，最多 200 次；先算满管 `q_full`，`q_target>q_full·1.001` 报错；`q_target>q_full·0.9999` 返回 `h=d`。
- **来源**：SPEC §3.2.6 第二项；`formula_ref="SECTION_§3.2.6"`；docstring 最优水力条件 `RECT b/h=2, R=h/2`；`TRAP b/h=2(√(1+m²)−m)`。
- **参数**：`Q`、`n`、`S`、`m`、`d`、`b,h,A,P,R`（请求字段）。
- **第三方**：无。
- **证据**：`open_channel/section.py:153-280`。

### 11.3 临界水深与 Froude 数
- **入口**：`calc_critical_depth`、`calc_froude_number`（`critical.py:112-188`）；`POST /api/v1/open-channel/critical/calculate`。
- **公式**：`q=Q/b`；`h_c=(q²/g)^(1/3)`；`A=b·h`；`v=Q/A`；`Fr=v/√(g·h)`。流态：`|Fr−1|≤1e-3` 临界；`Fr<1` 缓流；否则急流。
- **来源**：SPEC §3.2.6 第三项；`formula_ref="CRITICAL_§3.2.6"`；`GRAVITY=9.80665 m/s²`（CODATA 2018，`critical.py:51`）。
- **参数**：`Q`、`b`、`h`、`g`、`q`、`A`、`v`（请求字段 `flow_rate`、`cross_section_json.bottom_width`、`depth`）。
- **第三方**：无。
- **证据**：`open_channel/critical.py:51,112-188`。

### 11.4 水跃（Bélanger）
- **入口**：`calc_hydraulic_jump`、`_classify_jump`（`jump.py:132-202`）；`POST /api/v1/open-channel/jump/calculate`。
- **公式**：`Fr1=v1/√(g·h1)`（要求 `Fr1≥1−1e-3`）；`h2=(h1/2)(√(1+8·Fr1²)−1)`；`ΔE=(h2−h1)³/(4·h1·h2)`；`v2=v1·h1/h2`。跃型阈值：`Fr1<1.0` WAVY；`<1.7` WAVY；`<2.5` WEAK；`<4.5` OSCILLATING；`<9.0` STEADY；否则 STRONG。
- **来源**：SPEC §3.2.6 第四项；`formula_ref="JUMP_§3.2.6"`。
- **参数**：`h1`、`v1`、`Fr1`、`h2`、`ΔE`、`g=9.80665`（请求字段 `depth`、`velocity`）。
- **第三方**：无。
- **证据**：`open_channel/jump.py:132-202`。

---

## 12. 过滤（filtration）

### 12.1 Ruth 恒压过滤
- **入口**：`calc_ruth_constant_pressure`（`filtration/ruth_constant_pressure.py:124-217`）；`POST /api/v1/filtration/ruth-constant-pressure/calculate`（`app/api/v1/filtration.py:79-127`）。
- **作用**：恒压过滤滤液体积/平均流量。
- **公式**：有滤饼（`α>0 且 c0>0`）：`k=2ΔP/(μ·α·c0)`；`v0=μ·Rm·A/(α·c0)`；`V=√(k·A²·t+v0²)−v0`（下限 0）；`Q_avg=V/t`。无滤饼：`k=2ΔP/μ`，`v0=0`，`Q_avg=V/t`。
- **来源**：Ruth 1935；SPEC §3.2.7 第一项；`formula_ref="RUTH_CONST_PRESSURE_§3.2.7"`。
- **参数**：`A` 过滤面积 m²；`ΔP` Pa；`μ` Pa·s；`α` 滤饼比阻 m/kg；`c0` 固体浓度；`Rm` 介质阻力；`t` 过滤时间 s；`V` m³；`Q_avg` m³/s。来源：请求 + API 默认（API 固定 `μ=1e-3`、`c0=10.0`，缺省 `α=1e10`、`Rm=1e10`，`cycle_time×3600`，`filtration.py:99-107`）。
- **第三方**：无。
- **证据**：`filtration/ruth_constant_pressure.py:124-217`。

### 12.2 Ruth 恒速过滤
- **入口**：`calc_ruth_constant_rate`（`ruth_constant_rate.py:101-177`）；`POST /api/v1/filtration/ruth-constant-rate/calculate`。
- **作用**：恒速过滤所需压差。
- **公式**：`V=Q·t`；`R_total=α·c0·V/A+Rm`；`ΔP=μ·Q·R_total/A²`。
- **来源**：SPEC §3.2.7 第二项；`formula_ref="RUTH_CONST_RATE_§3.2.7"`。
- **参数**：`Q` 恒速流量 m³/s；`V` m³；`t` s；`A` m²；`α` m/kg；`c0`；`Rm`；`μ` Pa·s；`ΔP` Pa。请求 + API 默认（`Q=(filter_velocity or 1e-4)·A`；API 固定 `μ=1e-3`、`c0=10.0` 等，`filtration.py:150-159`）。
- **第三方**：无。
- **证据**：`filtration/ruth_constant_rate.py:101-177`。

### 12.3 Ergun 填充床压降
- **入口**：`calc_ergun_pressure_drop`（`ergun.py:130-224`）；`POST /api/v1/filtration/ergun/calculate`。
- **作用**：多孔介质/滤饼床层压降。
- **公式**：层流项 `150·μ·(1−ε)²/ε³·v_s/d_p²`；湍流项 `1.75·ρ·(1−ε)/ε³·v_s²/d_p`；`dp/dL=层流项+湍流项`；`ΔP=(dp/dL)·L`；`Re_p=ρ·v_s·d_p/(μ·(1−ε))`。校验 `ε∈(0,1)`、`d_p/μ/ρ/L>0`、`v_s≥0`。
- **来源**：Ergun 方程（1952）；SPEC §3.2.7 第三项；`formula_ref="ERGUN_§3.2.7"`；注释适用域 `Re_p∈[0.001,1000]`。
- **参数**：`ε` 空隙率；`d_p` 颗粒直径 m；`v_s` 表观流速 m/s；`μ` Pa·s；`ρ` kg/m³；`L` 床层长度 m；`Re_p`。请求 + API 默认（`v_s=filter_velocity or 1e-3`、`ε=porosity_eps or 0.4`、`d_p=0.5e-3`、`μ=1e-3`、`ρ=1000`、`L=1.0`，`filtration.py:200-207`）。
- **第三方**：无。
- **证据**：`filtration/ergun.py:130-224`。

---

## 13. 冷却塔（cool_tower）

### 13.1 Merkel 冷却数 KaV/L
- **入口**：`calc_merkel_kav_l`、`_iw_sat_kj_kg`、`air_enthalpy_kj_kg`（`cool_tower/merkel.py:89-185`）；`POST /api/v1/cool-tower/merkel`（`app/api/v1/cool_tower.py:240-316`）。
- **作用**：Chebyshev 4 点法求冷却塔 Merkel 数。
- **公式**：
  - 饱和空气焓（`:89-109`）：`p_ws=611.2·exp(17.67·T/(T+243.5))` Pa（Magnus）；`w_s=0.622·p_ws/(p_atm−p_ws)`；`i_w=1.005·T+w_s·(2501+1.88·T)` kJ/kg。
  - Chebyshev 节点 `(-0.794498, -0.187985, 0.187985, 0.794498)`（`:40`）；`Δt=t1−t2`；`T_water=t2+(node+1)·Δt/2`；`KaV/L=(4.187/l_g_ratio)·(Δt/4)·Σ[1/(i_w(T_water,p_atm)−i_a)]`。
  - 进塔空气焓：API 取项目 BEDD 温湿度 → `air_enthalpy_kj_kg` → `chedl_wrapper.humid_air_enthalpy(T+273.15, RH/100, P)`，缺气象时用请求 `ia_kj_kg`（`cool_tower.py:264-301`）。
- **来源**：docstring 引 CTI ATC-105、SPEC §3.2.4.1、Magnus 式（0~50°C 误差 <2%）；`formula_ref="API_CTI_ATC-105_§3.2.4.1"`；`_C_WATER=4.187`（`merkel.py:41`）。
- **参数**：`t1/t2` 进/出塔水温 °C；`i_a` 进塔空气焓 kJ/kg；`l_g_ratio` 液气比；`p_atm` 项目大气压 Pa（缺省 101325）；`T`、`p_ws`、`w_s`、`i_w`。来源：请求字段 + BEDD 气象（`resolve_project_air_state`）。
- **第三方**：`CoolProp==6.6.0` → `CoolProp.HumidAirProp.HAPropsSI("H","T",T_K,"R",RH,"P",P_pa)` J/kg 干空气 `/1000`（`chedl_wrapper.py:864-890`）。
- **证据**：`cool_tower/merkel.py:40-185`。

### 13.2 风机功率
- **入口**：`calc_fan_power`（`fan_power.py:72-113`）；`POST /api/v1/cool-tower/fan-power`。
- **公式**：`P_fan_kW = Q_air_m3_s·Δp_total_pa/(η_fan·η_motor·1000)`。
- **来源**：docstring 写 SPEC §3.2.4.6、CTI 1492 经验值；`formula_ref="API_CTI_1492_§3.2.4.6"`（docstring / formula_ref 已统一）。
- **参数**：`Q_air_m3_s`、`Δp_total_pa`、`η_fan`、`η_motor`、`P` kW（请求字段）。
- **第三方**：无。
- **证据**：`cool_tower/fan_power.py:72-113`。

### 13.3 换热负荷汇总
- **入口**：`aggregate_heat_duty`（`heat_aggregator.py:82-147`）；`POST /api/v1/cool-tower/heat-load-aggregator`。
- **作用**：按项目汇总换热器 duty。
- **算法**：SQL 对 `heat_results` 按 `exchanger_category` 分组 `SUM(duty)`、`COUNT(*)`，默认过滤 `exchanger_category IN ('SHELL_TUBE','PLATE')`、`sign_status IN (DRAFT,CHECKED)`；拒绝 `AIR_COOL`；`H_aggregate_kW=Σ各组 SUM`。
- **来源**：SPEC §3.2.4.5、SUP-007 §3.1；`formula_ref="API_521_§3.2.4.5"`。
- **参数**：`duty` kW、分类名、状态（来源 DB `heat_results` + 请求过滤）。
- **第三方**：无。
- **证据**：`cool_tower/heat_aggregator.py:82-147`。

### 13.4 冷却塔特性曲线
- **入口**：`calc_tower_curve_kav_l`（`tower_curve.py:69-101`）。
- **公式**：`KaV/L = C·(L/G)^(−m)`。
- **来源**：SPEC §3.2.4.2 / CTI ATC-105；典型 `C 1.0~2.0`、`m 0.6~0.8`（逆流）/`0.5~0.7`（横流）；`formula_ref="API_CTI_ATC-105_§3.2.4.2"`。
- **参数**：`C`、`m`、`L/G`、`curve_source`（`CTI`/`MANUFACTURER`）；来源 CONFIG/请求。
- **第三方**：无。
- **证据**：`cool_tower/tower_curve.py:69-101`。

### 13.5 循环水量与水量平衡
- **入口**：`calc_water_flow`、`calc_water_balance`（`water_balance.py:141-249`）；`POST /api/v1/cool-tower/water-balance`。
- **公式**：循环水 `q_w_m3_s = H/(ρ_w·c_p,w·ΔT)`，`q_w_m3_h=q_w_m3_s·3600`；水量平衡 `E = q_w·ΔT·c_p,w/h_vap`；`D = drift_fraction·q_w`；`B = E/(cycle_ratio−1)−D`（负值截 0）；`M = E+D+B`。
- **来源**：SPEC §3.2.4.3/§3.2.4.4，§3.2.4.7 验收蒸发 ≤5%；`formula_ref="API_CTI_ATC-105_§3.2.4.3"` / `"…§3.2.4.4"`。
- **参数与缺省**（`water_balance.py:28-33`）：`H` 热负荷 kW；`ρ_w=1000 kg/m³`；`c_p,w=4.187 kJ/(kg·K)`；`h_vap=2400 kJ/kg`；`cycle_ratio=4.0`；`drift_fraction=0.001`（上限 0.1）；`ΔT` K；请求字段。
- **第三方**：无。
- **证据**：`cool_tower/water_balance.py:141-249`。

---

## 14. 造价估算（cost_est）

### 14.1 六成法则（Six-Tenths Rule）
- **入口**：`calc_six_tenths_rule`（`cost_est/six_tenths_rule.py:55-88`）；`POST /api/v1/cost-est/six-tenths-rule/calculate`（`app/api/v1/cost_est.py:156-201`）。
- **公式**：`C2 = C1·(S2/S1)^n`，默认 `n=0.6`，有效域 `(0,1.5]`。
- **来源**：SPEC §3.2.8 第一项；`formula_ref="SIX_TENTHS_RULE_§3.2.8"`；注明误差 ±30%。
- **参数**：`C1` 基准成本；`S1/S2` 基准/目标规模；`n`（请求字段；当前 API 传 `reference_scale=1, target_scale=1`，见 `cost_est.py:176-181`）。
- **第三方**：无。
- **证据**：`cost_est/six_tenths_rule.py:55-88`。

### 14.2 CEPCI 时间调整
- **入口**：`calc_cepci_adjustment`（`cepci_adjustment.py:55-80`）；`POST /api/v1/cost-est/cepci-adjustment/calculate`。
- **公式**：`ratio=CEPCI_target/CEPCI_reference`；`C_target=C_reference·ratio`。docstring 联合式 `C_target=C_base·(S_target/S_base)^0.6·(CEPCI_target/CEPCI_base)`。
- **来源**：SPEC §3.2.8 第二项；`formula_ref="CEPCI_ADJUSTMENT_§3.2.8"`；指数来自 CONFIG `cepci_index_series`。
- **参数**：`C_reference`、CEPCI 指数、币种/年份（请求字段 + CONFIG 表）。
- **第三方**：无。
- **证据**：`cost_est/cepci_adjustment.py:55-80`。

### 14.3 成本关联式查表
- **入口**：`lookup_cost_correlation`（`cost_correlation_lookup.py:87-126`）；`POST /api/v1/cost-est/cost-correlation/calculate`。
- **公式**：`C = a + b·S^n`；校验 `S` 在 `valid_range`。
- **来源**：SPEC §3.2.8 第三项；`formula_ref="COST_CORRELATION_§3.2.8"`；来源 `cost_correlations` CONFIG 表；硬编码种子表 `_COST_CORRELATIONS`（`cost_correlation_lookup.py:59-84`）：

| 类型 | a | b | n | S 单位 | 范围 |
|---|---|---|---|---|---|
| TOWER | 15000 | 25000 | 0.85 | D(m) | 0.3~8.0 |
| VESSEL | 8000 | 12000 | 0.70 | V(m³) | 0.1~200 |
| HEAT_EXCHANGER | 5000 | 3500 | 0.65 | A(m²) | 1~2000 |
| PUMP | 3000 | 1200 | 0.55 | Q(m³/h) | 0.5~5000 |
| COMPRESSOR | 25000 | 18000 | 0.75 | P(kW) | 5~20000 |
| PIPING | 200 | 80 | 0.90 | L·D | 10~5000 |

`correlation_id="CC-{type}-v1"`。
- **参数**：`a,b,n,S`（请求 `equipment_type`、`scale_parameter`）；来源 CONFIG 表 / 硬编码兜底。
- **第三方**：无。
- **证据**：`cost_est/cost_correlation_lookup.py:59-126`。

---

## 15. 公用工程汇总（util）

### 15.1 13 类公用工程 + 折标（`summary_service.py`）
- **入口**：`summarize`（`util/summary_service.py:29-109`）；`GET /api/v1/util/summary`、`/energy-consumption`、`/water-balance`（`app/api/v1/util.py:230-367`）。
- **作用**：13 类消耗按折标系数汇总 TOE 与标煤。
- **算法**：校验 13 类 key；缺省补 0；`toe_total += qty·toe_conversion_factor`；`standard_coal_total += qty·standard_coal_factor`。仅 6 个能源类参与折标：`ELECTRICITY`、4 类蒸汽（`STEAM_HP/MP/LP`、`CONDENSATE`）、`FUEL_GAS`；非能源跳过；系数由 `ToeConversionService.query_by_fuel_year_batch(db, fuel_types, year)` 查（默认 year=2026）；缺系数只告警跳过。
- **来源**：遵循 F-P1-015；API 注释称与 `toe_total` 口径一致。
- **参数**：`consumption_json` 各类量；`toe_conversion_factor`、`standard_coal_factor`（CONFIG/默认表）；`year`；来源 `UtilResults` 行 + `ToeConversion` 配置。
- **第三方**：无。
- **证据**：`util/summary_service.py:29-109`。

### 15.2 综合能耗年度汇总（`utility_energy_summary_service.py`）
- **入口**：`summarize_energy_year`（`:815-1002`）；`POST /api/v1/util/energy-summary/aggregate`（`util.py:732-777`）。
- **作用**：聚合 6 类能源消耗，换算年总能耗/TOE/标煤，并与 XLS 参考对比。
- **常数**：`KWH_TO_MJ=3.6`、`GJ_LOW_TEMP_TO_MJ=1000`、`TOE_TO_MJ=41.868`（ISO 1 toe=41.868 MJ）。
- **算法与公式**（`_aggregate_util_subtables` `:197-347`；`_compute_totals` `:511-812`）：
  - 电量：`EQUIVALENT_VALUE` 时 `E_MJ=kWh·e_toe·41.868`；否则 `E_MJ=kWh·3.6`（默认 `e_toe` 0.086 EQUIVALENT / 0.21 EQUIVALENT_VALUE）。
  - 水：`W_MJ=Σ_water_type(t·toe_factor·41.868)`（兜底 `water_t_yr·w_toe·41.868`，默认 0.06）。
  - 工艺气体：`gas_toe_kg += nm3·toe_factor`；`gas_coal_kg += nm3·coal`；`gas_MJ=gas_toe_kg·41.868`；未知介质 422 `GAS_MEDIUM_UNKNOWN`；映射 `_GAS_MEDIUM_TO_CONFIG`（`:59-65`）。
  - 低温热：`low_temp_MJ=low_temp_gj·(h_toe·1000)·41.868`；缺系数 500 `CONFIG_FACTOR_MISSING`（GB 30251-2024 附录 A 序号 34=0.012 kg 标油/MJ）；默认 0.012。
  - 燃料气：`fuel_gas_MJ=Σ_source(nm3·toe_factor·41.868)`（兜底 `fuel_gas_nm3_yr·0.85·41.868`）。
  - 蒸汽：`steam_MJ=Σ_pressure_level(t·toe_factor·41.868)`（兜底 `steam_t_yr·76.0·41.868`）。
  - `annual_total_energy = E_MJ + fuel_gas_MJ + steam_MJ + water_MJ + gas_MJ + low_temp_MJ`；`total_toe_kg = elec·e_toe + fuel_toe + steam_toe + water_toe + gas_toe + low_temp_gj·(h_toe·1000)`；`total_toe=total_toe_kg/1000`；`total_coal_kg` 同结构用 coal 系数；回算系数 `toe_conversion_factor=total_toe·1000/annual_total_energy`、`standard_coal_factor=total_coal_kg/annual_total_energy`（总能耗≤0 时均 `1e-9`）。
  - 容差：`tolerance_pct=|(total_toe−xls_reference.total_toe)/xls_reference.total_toe·100|`；`≤tolerance_pct_max` OK 否则 EXCEEDED；无参考 NA；`DEFAULT_TOLERANCE_PCT=2.0`（P7-OPEN-009 §6）。
  - 电量价值类型（`:68-143`）：`REFINING/ETHYLENE` 强制 `EQUIVALENT_VALUE`（0.21 kg 标油/kWh），其他 `EQUIVALENT`（0.086）；显式请求冲突 422 `ELECTRICITY_VALUE_TYPE_MISMATCH`；依据 GB 30251-2024 §6.1.5。
  - 系数表按类别键（`:387-480`）：ELECTRICITY→value_type、FUEL_GAS/INSTRUMENT_AIR→sub_type、STEAM→pressure_level、WATER→water_type、其余→energy_type；5 分钟 TTL 缓存。
- **来源**：GB 30251-2024 §6.1.5/附录 A；P7-OPEN-009 §6；常量见代码注释。
- **参数**：6 类年消耗；分类（气源/压力等级/水种/介质）；CONFIG 系数（toe/coal）；`tolerance_pct_max`；XLS 参考值；来源子表 `UtilityPowerItem/FuelGas/HeatExchange/GasMedia/LowTempHeat` + CONFIG + 请求。
- **第三方**：无。
- **证据**：`util/utility_energy_summary_service.py:59-143,197-347,387-480,511-1002`。

### 15.3 源模块 → 公用工程聚合（`source_aggregator.py`）
- **入口**：`aggregate_consumption`（`:158-191`）；`POST /api/v1/util/aggregate`。
- **公式**：泵（`:51-69`）`total_kWh += selected_motor_power_kw·8000`（取 CHECKED PumpResult）；换热（`:72-110`）时耗取 `output_json.steam_consumption_t` 或 `duty_legacy`，`annual_t=时耗·8000`，压力分级 `≥4.0 STEAM_HP`、`≥1.0 STEAM_MP`、`≥0.1 STEAM_LP`、否则 `CONDENSATE`；冷却塔（`:113-127`）`Σ water_flow_m3h·8000` → `COOLING_WATER`；明渠（`:130-147`）`Σ flow_rate·3600·8000`（按 ρ=1，m³/s→t/h）→ `MAKEUP_WATER`。默认年运行小时 `_DEFAULT_OPERATING_HOURS_PER_YEAR=8000`（`:48`，SPEC V1.4 §4.4）。
- **参数**：设备功率 kW、蒸汽量 t/h、水量 m³/h 或 m³/s、年运行小时 8000；来源各模块结果表。
- **证据**：`util/source_aggregator.py:48-191`。

### 15.4 TOE 默认系数与年用电接口换算（`toe_conversion_service.py`）
- **入口**：`seed_defaults` / 查询方法（`:36-171`）；`POST /api/v1/util/power-items`、`fuel-gas-items`、`heat-exchange-items`、`gas-media-items`、`low-temp-heat-items`（`util.py:464-486`）。
- **默认系数** `(toe_conversion_factor, standard_coal_factor)`：`GAS(1.0000,1.2143)`、`DIESEL(1.4571,1.7714)`、`COAL(0.7143,0.8667)`、`STEAM(0.1429,0.1714)`、`ELECTRICITY(0.1229,0.1486)`、`OTHER(1.0000,1.2143)`，`effective_year=2026`，来源文本 `"GB 2589-2020 / 综合能耗计算通则"`；查询含生效期过滤 + 过期告警。
- **API 年消耗派生**：电 `motor_power_kw·operating_hours·load_factor`；燃料气 `consumption_nm3_h·operating_hours`；蒸汽 `steam_consumption_t_h·operating_hours`（覆盖值偏差 >0.5% 报 422 `ANNUAL_CONSUMPTION_OVERRIDE_REJECTED`，`util.py:662-680`）；工艺气体 `consumption_nm3_h·hours`；低温热 `heat_recovery_gj_h·hours`。
- **来源**：GB 2589-2020（默认表注释）；T1/T2/T3 派生见 API 注释。
- **参数**：各系数；设备时耗；年运行小时；负荷率；来源 `ToeConversion` CONFIG + 请求字段。
- **证据**：`util/toe_conversion_service.py:36-171`；`api/v1/util.py:662-680`。

---

## 16. 通用计算与单位换算（common / petroleum / toe / unit / atmosphere）

### 16.1 石油馏分物性估算（`petroleum_service.py`）
> 注：仓内无 `petrochemical_service.py`，该模块文件名为 `app/services/petroleum_service.py`。

- **入口**：`estimate`（`:60-123`）及切割函数（`cut_fraction`，默认宽度 25°C，每段中途取 `estimate(mid, sg)`；缺省 `SG=0.85`）；校验 `SG∈(0.5,1.2)`、`Tb∈(-100,800)°C`。
- **作用**：由沸点/比重估算分子量、临界温度/压力、偏心因子、黏度、蒸汽压、切割馏分。
- **公式**：
  - `Tb_R = (Tb_C + 273.15)·9/5`；
  - RD80：`θ = a·Tb_R^b·SG^c`
    - MW `(4.5673e-5, 2.1962, -1.0164)` → g/mol
    - Tc `(24.078, 0.58848, 0.35936)` → °R（×5/9 转 K）
    - Pc `(3.1228e9, -2.3125, 2.3201)` → psia（/14.5038 转 bar，/10 转 MPa）
  - Kesler-Lee：`f0(Tr) = 5.92714 − 6.09648/Tr − 1.28862·lnTr + 0.169347·Tr^6`；`f1(Tr) = 15.2518 − 15.6875/Tr − 13.4721·lnTr + 0.43577·Tr^6`；`Tr = Tb_K/Tc_K`；`ω = (ln(1.01325/Pc_bar) − f0(Tr))/f1(Tr)`；
  - 黏度：调用 `chemicals.viscosity.Twu_1985_internal(T=293.15·1.8, Tb=(Tb_C+273.15)·1.8, SG=SG)`；
  - 蒸汽压：`Tr = (T_C+273.15)/Tc_K`（要求 `0.3<Tr<1.0`），`ln Pr = f0(Tr) + ω·f1(Tr)`，`P = exp(ln Pr)·Pc_MPa`。
- **来源**：RD80 Riazi & Daubert (1980)；Kesler-Lee (1975)；ASTM D86 / D2887；ADR-0019。
- **参数**：`Tb_C` 常压沸点（来自 ASTM D86/D2887 或用户输入）；`SG` 相对密度（输入/切割缺省 0.85）；`T_C` 温度（蒸汽压）；`a,b,c` RD80 相关系数。
- **第三方**：`chemicals==1.5.2` → `chemicals.viscosity.Twu_1985_internal`。
- **证据**：`petroleum_service.py:60-123`。

### 16.2 化学品检索与物性（`common_service.py`）
- **入口**：`search_material` / `get_material`（`:87-193`）。
- **作用**：按名称/CAS 检索化学品，水的物性取 IAPWS-IF97 实现。
- **接口与常数**：
  - 检索：`chemicals.search_chemical`；标识：`chemicals.identifiers.int_to_CAS` / `CAS_to_int`；
  - 水（CAS 7732-18-5）：`chemicals.iapws.iapws95_MW`、`_Tc`、`_Pc`、`_Tsat(101325.0)`、`_Tt`（代码来源标注 `"IAPWS-IF97"`）。
- **来源**：`chemicals` 库；水 IAPWS-IF97。
- **第三方**：`chemicals==1.5.2` → `search_chemical`、`identifiers`、`iapws`。
- **证据**：`common_service.py:87-193`。

### 16.3 许用应力查表（ASME B31.3 Table A-1）
- **入口**：`get_allowable_stress`（`:195-240`）。
- **作用**：按材料×温度取许用应力（MPa），供壁厚等计算使用。
- **公式**：线性插值 `stress = y_prev + (T−T_prev)/(T_next−T_prev)·(y_next−y_prev)`；超温度表范围 422。
- **来源**：`formula_ref="ASME_B31.3_TABLE_A1"`；表 `_ASME_B31_3_A1`（`:42-50`）。
- **参数**：内置 5 材料（A106-GrB、A53-GrB、304-SS、316-SS、A240-304L）× 温度节点（38, 100, 200, 300, 400, 500°C），单位 MPa；来源 ASME B31.3 Table A-1。
- **第三方**：无。
- **证据**：`common_service.py:42-50,195-240`。

### 16.4 安全数据（毒性 / 爆炸极限）
- **入口**：按 CAS 查 `_SAFETY_DATA`（`:243-261`）。
- **数据**：15 条 CAS 的毒性、LFL/UFL（`:61-80`），注释来源 `"NFPA 68 / Crowl_Louvar"`；不含公式。
- **证据**：`common_service.py:61-80,243-261`。

### 16.5 气体热值与燃烧烟气（`common_service.py`）
- **入口**：气体热值/烟气计算（`:266-450`）。
- **作用**：由组分摩尔分数计算混合气分子量、HHV/LHV、理论空气量与烟气组成。
- **公式**：
  - 归一化 `norm_i = mol_frac_i / Σmol_frac`；
  - `MW_mix = Σ norm_i·MW_i`；
  - `HHV = Σ norm_i·HHV_i·MW_i`、`LHV = Σ norm_i·LHV_i·MW_i`（MJ/kmol）；
  - Mendeleev 理论需氧量：`O2_stoich = C + H/4 + S − O/2`；
  - 产物：`CO2 = C`、`H2O = H/2`、`SO2 = S`、`N2 = N/2` + `_INERT_PRODUCTS`；
  - 理论空气：`air = O2_stoich/_AIR_O2_FRACTION`，`N2_from_air = air·_AIR_N2_FRACTION`（`_AIR_O2_FRACTION=0.20946`、`_AIR_N2_FRACTION=0.79054`）；过量氧 `excess_O2 = O2_stoich·excess_air_pct/100`；
  - 烟气平均分子量 `product_MW = Σmass / Σmoles`；
  - 单位：`SCF_PER_KMOL = 836.6`、`SM3_PER_KMOL = SCF_PER_KMOL·0.0283168`、`BTU_PER_KJ = 1/1.05506`；
  - `HHV_MJ/SM3 = HHV / SM3_PER_KMOL`；`HHV_BTU/scf = HHV·1000·BTU_PER_KJ / SCF_PER_KMOL`。
- **数据与来源**：`_HARDCODED_COMPOUND_DATA` 84 组分（64 条内部基准数据 + 20 条 `GPSA_23-2 / API_5B6 / MENDELEEV_FALLBACK`），基准 60°F、14.696 psia；空气 O2/N2 体积分数取 0.20946 / 0.79054（与 XLS 一致）；5 分钟 TTL 缓存。来源：GPSA FIG. 23-2 + API 5B6、C-06 + 内部基准数据（代码内标记）。
- **第三方**：无（纯 python）/ 数据表硬编码。
- **证据**：`common_service.py:266-450`。

### 16.6 压力单位换算（`pressure_unit.py`）
- **入口**：`:46-94`。
- **公式**：`STANDARD_ATMOSPHERE_PA = 101325.0`、`PA_PER_MPA = 1e6`；`MPaG = (Pa_abs − atm)/1e6`；`Pa_abs = MPaG·1e6 + atm`；`Pa_abs = kPa_abs·1000`；`Pa_abs = kPa_gauge·1000 + atm`。
- **来源**：标准大气压 101325 Pa；代码常量。
- **证据**：`pressure_unit.py:46-94`。

### 16.7 大气压与气象基准（`atmosphere.py`）
- **入口**：`bedd_pressure_kpa` 等（`:116-279`）。
- **作用**：从 BEDD 读大气压与温湿度基准，供后续计算统一到 Pa / °C / %。
- **算法**：从 `bedd_json["meteorology"]["pressure"]` 读 kPa（不认扁平键）；缺/非法/≤0 返回 `None`；`atmosphere_pa = kpa·1000`，否则 `101325`；`resolve_atmosphere_basis` 返回 `(Pa, "PROJECT_BEDD"|"STANDARD")`；温度拒 ≤ −273.15°C；湿度限 [0,100]；`PA_PER_KPA = 1000.0`（`:79`）。
- **来源**：标准大气压 101325 Pa；BEDD 项目气象数据。
- **参数**：`bedd_json.meteorology.pressure`（kPa）；温度（°C）；湿度（%）。
- **证据**：`atmosphere.py:79,116-279`。

### 16.8 US 显示单位换算（`unit_conversion.py`）
- **入口**：`:61-100`。
- **公式**：`display = canonical·factor + offset`；写回 `canonical = (display − offset)/factor`。
- **换算表** `US_DISPLAY`：压力/背压 `(1/PSI_IN_KPA, 0, "psi")`、温度 `(9/5, +32, "degF")`、风速 `(1/FT_IN_M, "ft/s")`、海拔 `(1/FT_IN_M, "ft")`、降雨等 `(1/(IN_IN_M·1000), "in/a")`；常量 `PSI_IN_KPA = 6.894757293168361`、`FT_IN_M = 0.3048`、`IN_IN_M = 0.0254`。
- **来源**：SPEC §7.5；SI/US 定义换算。
- **证据**：`unit_conversion.py:61-100`。

### 16.9 其他
- **`coefficient_service.py`**：系数配置 CRUD 与种子（`category3_defaults.json`），无计算公式。
- **`app/services/chedl_wrapper.py`**：`fluids / CoolProp / thermo` 统一封装与 fallback，见 §8.1 与 §0.1。
- **`app/services/calc_lineage.py`**：结果落库血缘/哈希收口（`finalize_calc_record`），非物性计算。
- **`app/services/common/` 其他文件**：单位/常量辅助，无独立公式。
