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
| `ht` | `1.2.0` | 换热器工艺计算（LMTD、Ft、ε-NTU、管内/管束传热、Kern 压降、布管数等），统一经 `chedl_wrapper.py` 封装（ADR-0030 V1.3） |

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
- **参数**：`Q_m3h`（液体体积流量，m³/h，请求字段）、`SG`（液体相对密度，以水=1 计，无量纲，请求字段）、`dP_bar`（阀前后压差 ΔP，bar，请求字段）、`P1`（阀入口绝对压力，bar，请求字段）、`Pv`（操作温度下液体饱和蒸气压，bar，请求字段）、`Pc`（液体热力学临界压力，bar，请求字段）、`FL`（压力恢复系数，无量纲，默认 0.9，请求/默认）、`FF`（临界压力比系数，无量纲，默认 0.96，请求/默认）、`mu`（液体动力黏度，Pa·s，请求字段）；公式符号：`ΔP`（同 `dP_bar`，阀前后压差，bar）、`ΔP_choked_bar`（阻塞流工况的允许压差上限 FL²(Pc−Pv)/FF²，bar）、`Cv`（阀门流量系数，美制定义：60°F 清水在 1 psi 压差下通过阀门的 US gal/min 流量）、`P2`（阀出口压力 P1−ΔP，bar，用于相态判定）。
- **第三方**：首选 `fluids==1.3.1` → `fluids.control_valve.size_control_valve_l(..., full_output=True)`（经 `chedl_wrapper.control_valve_size_liquid_fluids`）并 `Kv_to_Cv` 换算；异常/缺少参数时回退上述自算公式。
- **证据**：`cv/cv_engine.py:112-226,510-675`；`cv/cv_phase_rules.py:1-64`；`chedl_wrapper.py:1142-1182`。

### 1.2 气体/蒸汽工况 Cv（`_compute_Cv_gas`）
- **作用**：可压缩气体/蒸汽工况 Cv，含阻塞流判定。
- **公式**：`x = ΔP/P1`；`Fγ = γ/1.4`；`x_choked = Fγ·x_T`；`Y = 1 − x/(3·Fγ·x_T)`（阻塞时钳至 `2/3`）；`Cv = Q_Nm3h / (N9·P1_bar·Y·√(x/(M·T1·Z)))`，`N9 = 0.0865`。
- **来源**：IEC 60534 气体 Cv 式（代码未注明章节）。
- **参数**：`Q_Nm3h`（标准状态气体体积流量，Nm³/h，请求字段）、`M`（气体摩尔质量/分子量，kg/kmol，请求字段）、`Z`（气体压缩因子，无量纲，请求字段）、`γ`（气体绝热指数/比热比 cp/cv，无量纲，请求字段）、`T1`（阀入口绝对温度，K，请求字段）、`P1`（阀入口绝对压力，Pa，请求字段）、`dP_pa`（阀前后压差 ΔP，Pa，请求字段）、`xT`（临界压差比系数/阀门压差比系数，无量纲，由阀门类型给定，请求字段）；公式符号：`ΔP`（同 `dP_pa`）、`P1_bar`（`P1` 换算为绝对压力 bar，=P1/1e5）、`x`（压差比 ΔP/P1，无量纲）、`Fγ`（比热比校正系数 γ/1.4，无量纲，1.4 为空气绝热指数基准）、`x_choked`（阻塞流临界压差比 Fγ·x_T，无量纲，x 达到该值时流量阻塞）、`Y`（气体膨胀系数，1−x/(3·Fγ·x_T)，阻塞时钳至下限 2/3，无量纲）、`N9`（IEC 60534 单位换算常数 0.0865，常量）、`Cv`（阀门流量系数，美制定义同 §1.1）。
- **第三方**：首选 `fluids==1.3.1` → `fluids.control_valve.size_control_valve_g(...)`（经 `chedl_wrapper.control_valve_size_gas_fluids`）；异常时回退自算。
- **证据**：`cv/cv_engine.py:234-346`；`chedl_wrapper.py:341-409,1185+`。

### 1.3 噪声 SIL 估算（`_compute_noise_sil`）
- **作用**：控制阀气动噪声声压级估算。
- **公式**：`SIL = 10·log10(Kc·ΔP_pa·Q_m3h) + 10.0`（偏移 `_SIL_OFFSET_DB=10.0`）。
- **来源**：代码未注明标准号。
- **参数**：`Kc`（噪声修正系数，请求字段或默认值，无量纲）、`ΔP_pa`（阀前后压差，Pa，请求字段）、`Q_m3h`（液体体积流量，m³/h，请求字段）；结果：`SIL`（估算声压级，dB）、`_SIL_OFFSET_DB`（固定偏移常数 10.0 dB，常量）。
- **证据**：`cv/cv_engine.py:354-382`。

### 1.4 水的饱和蒸气压（回退）— `_water_saturation_pressure_kpa`
- **作用**：工况缺少 `Pv` 时按温度估算水的饱和蒸气压。
- **公式**：Antoine 两段 `log10(P_mmHg) = A − B/(C + T_C)`；低温段 `A=8.07131, B=1730.63, C=233.426`；高温段 `A=8.14019, B=1810.94, C=244.485`；`P_kPa = P_mmHg·0.133322`。
- **来源**：Antoine 方程标准常数（代码未注明具体文献版本）。
- **参数**：`T_C`（水温，°C，由请求工况带入）；公式符号：`P_mmHg`（该温度下水的饱和蒸气压，mmHg）、`P_kPa`（换算后的饱和蒸气压，kPa；换算系数 0.133322）、`A/B/C`（Antoine 方程常数，低温段与高温段各一组，常量）。
- **证据**：`cv/cv_engine.py:390-424`。

### 1.5 闪蒸/相态一致性校验 — `_validate_flash_consistency`
- **作用**：校验请求干度与压降后压力是否物理一致。
- **规则**：`x==0 且 P2<Pv` → 报错；`x>0 且 P2≥Pv` → 报错；`P1 < Pv·0.95` → 报错。
- **参数**：`x`（闪蒸干度，即气相质量分数，0–1，请求字段）、`P1`（阀入口绝对压力，与请求压力同单位）、`P2`（阀出口压力，通常 P1−ΔP）、`Pv`（操作温度下饱和蒸气压，同压力单位）；本项仅比较三者相对大小，不直接代入数值公式。
- **证据**：`cv/cv_engine.py:427-472`。

### 1.6 闪蒸修正与闪蒸蒸汽率（`flashing_correction`）
- **作用**：闪光工况下修正 FL，并估算闪蒸蒸汽质量流量。
- **公式**：
  - FL 修正：Masonelian 1973 `fl = FL·(1+0.5x)(1−x)/√(1−x²)`；Chapman & Jans `fl = FL·(1−x)²/(1−x²)`；Tong `fl = FL·√(1−x)`（x 为显式请求或 `ΔP/P1`）。
  - 闪蒸蒸汽率：`x_fraction = min((P1−P2)/max(P1−Pv,1)·0.05, 0.05)`；`rate = Q_m3h·(SG·1000)·x_fraction/3600`；`Pv ≥ P1` → `rate = Q_m3h·SG·1000/3600`；`P2 ≥ P1` → 0。
  - 阀库 `_VALVE_LIBRARY`：6 厂商 × 4 型号提供 `FL/FF/Cf`；`_validate_fl_ff` 要求 `0 ≤ FL < FF ≤ 1`。
- **来源**：函数名/常量名注明 Masonelian 1973、Chapman & Jans、Tong（代码未注明标准章节）。
- **参数**：`Q_m3h`（液体体积流量，m³/h，请求字段）、`SG`（液体相对密度，水=1，无量纲，请求字段）、`P1`（阀入口绝对压力，请求压力单位）、`P2`（阀出口压力，请求压力单位）、`Pv`（饱和蒸气压，同压力单位）、`FL`（压力恢复系数，无量纲，默认 0.9）、`FF`（临界压力比系数，无量纲，默认 0.96）、`vendor`（阀门厂商名，请求字段，用于查 `_VALVE_LIBRARY` 的 FL/FF/Cf）、`valve_model`（阀门型号，请求字段）、可选 `x`（显式闪蒸干度，无量纲，未给时取 `ΔP/P1`）；公式符号：`ΔP`（P1−P2，压差）、`fl`（按所选方法修正后的压力恢复系数，无量纲）、`x_fraction`（闪蒸蒸汽质量分数，钳制在 0–0.05）、`rate`（闪蒸蒸汽质量流量，kg/s）。
- **证据**：`cv/flashing_correction.py:135-443`。

### 1.7 AS 2360.1.1 差压上限校核 — `calc_as_2360_1_1_limit`
- **作用**：判断孔径/管径是否低于 AS 2360.1.1 限值并检查临界流。
- **公式**：`d_in = d/0.0254`；`d < 1 in` → 超限；声速 `a = √(γ·P1/ρ)`；临界压比 `r_c = (2/(γ+1))^(γ/(γ−1))`；`P2/P1 ≤ r_c` → 阻塞。
- **来源**：AS 2360.1.1（docstring）。
- **参数**：`d`（节流孔直径，m，请求字段）、`D`（管道内径，m，请求字段）、`γ`（气体绝热指数/比热比，请求字段）、`P1`（上游绝对压力，Pa，请求字段）、`P2`（下游绝对压力，Pa，请求字段）、`ρ`（上游气体密度，kg/m³，请求字段）；公式符号：`d_in`（孔板直径换算为英寸，=d/0.0254）、`a`（声速，m/s）、`r_c`（临界压比 (2/(γ+1))^(γ/(γ−1))，无量纲，P2/P1 不高于它即阻塞）。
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
- **参数**：`q_m`（质量流量，kg/s，请求字段）、`μ`（流体动力黏度，Pa·s，请求字段）、`ρ`（流体密度，kg/m³，请求字段）、`P1`（上游绝对压力，Pa，请求字段）、`ΔP`（孔板压差，Pa，请求字段）、`γ`（气体绝热指数，用于 ε 式，请求字段）、`k`（气体绝热指数，用于声速式，请求字段；与 γ 同义）、`D`（管道内径，m，请求字段）、`tapping`（取压方式：FLANGE/D_D2/CORNER，请求字段）；公式符号：`Re_D`（管径雷诺数，无量纲）、`t`（压力比 (P1−ΔP)/P1，无量纲，限值 t≥0.75）、`L1/L2`（取压口轴向距离系数，随取压方式而定）、`β`（直径比 d/D，无量纲）、`d`（迭代求得的孔板直径，m）、`C`（流出系数，无量纲）、`ε`（气体膨胀系数，无量纲；液体 ε=1）、`δω`（永久压力损失，Pa）。
- **证据**：`cv/as_2360_1_1_service.py:301-527`。

### 1.9 CV 相态必填参数校验 — `missing_phase_params`
- **参数**（规则表，非公式）：液体必填 `Q_m3h`（液体体积流量，m³/h）、`SG`（相对密度）、`dP_bar`（压差，bar）；气体/两相必填 `Q_Nm3h`（标准状态气体流量，Nm³/h）、`M`（分子量，kg/kmol）、`Z`（压缩因子）、`gamma`（绝热指数 γ）、`dP_pa`（压差，Pa）。缺任一则在校验阶段拦截。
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
- **参数**：`d`（节流件开孔直径，m，请求字段）、`D`（管道内径，m，请求字段）、`ΔP`（节流件前后压差，Pa，请求字段）、`P1`（上游绝对压力，Pa，请求字段）、`ρ`（流体密度，kg/m³，请求字段）、`μ`（流体动力黏度，Pa·s，请求字段）、`γ`（气体绝热指数，用于阻塞判定，请求字段）、`fluid`（流体名称，请求字段）、`T`（流体温度，请求字段）；公式符号：`β`（直径比 d/D，无量纲）、`Re_D`（以管径 D 计算的雷诺数，无量纲）、`C`（流出系数，无量纲，随器件类型与 β、Re_D 变化）、`ε`（膨胀系数，无量纲，气体可压缩性修正；液体为 1）、`G`（质量流量，kg/s）。
- **证据**：`restriction/restriction_engine.py:34-102,345-495`；`chedl_wrapper.py:412-580`。

### 2.2 HEM 均相平衡两相流 — `calc_restriction_hem`
- **作用**：闪蒸工况下用 HEM 模型计算两相质量通量与出口干度。
- **公式**：`ρ_HEM = 1/(x/ρ_v + (1−x)/ρ_l)`；热力学修正 `F_t = √((1−x) + x·√(ρ_l/ρ_v))`；`G = C_d·A·√(F_t²·ρ_HEM·ΔP)`；出口干度近似 `x = clamp(1 − P_out/P_sat, 0, 1)`。
- **来源**：HEM 模型（代码未注明标准号）。
- **参数**：`x`（两相混合物干度，即气相质量分数，0–1，请求/计算）、`ρ_l`（液相密度，kg/m³，请求字段或物性）、`ρ_v`（气相密度，kg/m³，请求字段或物性）、`C_d`（流量系数/排放系数，无量纲；ORIFICE 取 0.62，其余器件 0.97）、`A`（节流件流通面积 πd²/4，m²，由孔径 d 计算）、`ΔP`（节流件前后压差，Pa，请求字段）、`P_out`（下游/出口压力，Pa，请求字段）、`P_sat`（操作温度下流体饱和蒸气压，Pa；由 `flash_service.calc_pure_fluid_bubble_point_pa` 求，水用 IAPWS95，其他用 Wagner 方程）；公式符号：`ρ_HEM`（均相平衡模型两相混合密度，kg/m³）、`F_t`（两相热力学修正因子，无量纲）、`G`（两相质量通量/质量流量，按公式口径）。
- **证据**：`restriction/restriction_engine.py:147-235`；`flash/flash_service.py:381-509`。

### 2.3 闪蒸校核 — `check_flashing`
- 调 `flash_service.calc_pure_fluid_bubble_point_pa(fluid, T_K)`；`P_out < P_sat` → 闪蒸，模型切 HEM；否则走 ISO 5167。默认 `WATER`、298.15 K。
- **参数**：`fluid`（流体名称，默认 WATER，请求字段）、`T_K`（流体温度，K，默认 298.15，请求字段）、`P_out`（节流件出口压力，Pa，请求字段）；计算符号 `P_sat`（该温度下纯流体饱和蒸气压，Pa，由 IAPWS95/Wagner 求）。
- **证据**：`restriction/restriction_engine.py:238-306`。

### 2.4 排放孔板（闪蒸/临界流）— `calc_drain_orifice`
- **作用**：计算排放孔板最大流量与临界流判定。
- **公式**：`A=πd²/4`；热膨胀系数：GBT308 `F_tp = 1 − 0.0245·β^4.4`，ISO 5167 `F_tp = 1 + (k/2)·(2/(k+1))^((k+1)/(k−1))·β⁴`；临界压比 `r_c = (2/(γ+1))^(γ/(γ−1))`（γ 默认 1.4）；`P2/P1 ≤ r_c` → 阻塞；`v_max = √(2·ΔP_pa/ρ)`；`m_max = A·C_d·√Y_cr·F_tp·ρ·v_max`（默认 `C_d=1`、`√Y_cr=1`；`Y_cr² = (k/(k−1))·r^(2/k)·(1 − r^((k−1)/k))/(1−r)`）。
- **来源**：GB/T 308、ISO 5167。
- **参数**：`d`（排放孔板孔径，m，请求字段）、`D`（管道内径，m，请求字段）、`ΔP`（孔板前后压差，Pa，请求字段）、`ρ`（流体密度，kg/m³，请求字段）、`P1`（上游绝对压力，Pa，请求字段）、`P2`（下游绝对压力，Pa，请求字段）、`γ`（气体绝热指数，用于临界压比，默认 1.4，请求字段）、`k`（气体绝热指数，用于 F_tp 与 Y_cr，请求字段；与 γ 同义）、`C_d`（排放系数，无量纲，默认 1，请求字段）；公式符号：`A`（孔板面积 πd²/4，m²）、`β`（直径比 d/D，无量纲）、`F_tp`（热膨胀系数，无量纲，GBT308 或 ISO 5167 两式）、`r_c`（临界压比 (2/(γ+1))^(γ/(γ−1))，无量纲）、`v_max`（最大理论流速 √(2ΔP/ρ)，m/s）、`Y_cr`（临界膨胀因子，默认 √Y_cr=1）、`m_max`（最大排放质量流量，kg/s）。
- **证据**：`restriction/drain_orifice_service.py:157-265,358-394`。

### 2.5 排放孔板反算尺寸 — `calc_drain_orifice_size`
- **作用**：给定质量流量反算孔板直径 d。
- **公式**：气体密度 `ρ = MW·P_kpa·1000/(z·R·T·1000)`，`R=8.314462618`；临界判据 `P2/P1 ≤ r_c`；`v_max = √(2ΔP/ρ)`；迭代 `d_new = d·√(W/m_max)`，`β=d/D`，初值 0.015 m，残差容差 `tol·W`（默认 `1e-6`），最多 50 次；同时按 GBT308 与 ISO 5167 两套 `F_tp` 计算；设计流量 `W = relief_flow·(1 + margin_pct/100)` 或 `target_mass_flow`。
- **参数**：`W`/`relief_flow`（目标泄放/设计质量流量，kg/s，请求字段）、`margin_pct`（设计裕量，%，请求字段；设计流量 W=relief_flow×(1+margin_pct/100)）、`P1`（上游绝对压力，Pa）、`P2`（下游绝对压力，Pa）、`T`（气体温度，K）、`MW`（气体分子量，kg/kmol）、`z`（压缩因子，无量纲）、`γ`（绝热指数，用于临界压比）、`k`（绝热指数，用于 F_tp/Y_cr；与 γ 同义）、`D`（管道内径，m）、`ρ`（流体密度，kg/m³，液体请求字段或气体按状态方程算）；公式符号：`d`（迭代求得的孔板孔径，m，初值 0.015 m）、`β`（d/D）、`m_max`（按当前 d 算得的最大流量，kg/s）、`F_tp`（热膨胀系数，GBT308 与 ISO 5167 两套分别算）、`r_c`（临界压比）、`v_max`（最大流速，m/s）。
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
- **参数**（均为请求字段）：`fluid_phase`（流体相态：LIQUID/GAS）、`inlet_pressure_kpa`（入口绝对压力，kPa）、`viscosity_cp`（动力黏度，cP）、`inlet_temperature_c`（入口温度，°C）、`inner_diameter_mm`（管内径，mm）或 `nominal_size_mm`/`nominal_size_in`+`schedule`（公称管径与壁厚号，查 NPS/DN 管表得内外径）、`roughness_m`（管内壁绝对粗糙度，m）或 `pipe_material`（管材，用于取粗糙度）、`mass_flow_kg_h`（质量流量，kg/h）或 `volumetric_flow_m3_h`（体积流量，m³/h）、`density_kg_m3`（液体/气体密度，kg/m³）、`molecular_weight`（气体分子量，kg/kmol）、`compressibility`（气体压缩因子 Z，无量纲）、`gas_k`（气体绝热指数 k，无量纲）、`design_margin_pct`（设计裕量，%）、`straight_length_m`（直管长度，m）、`elevation_change_m`（高程变化，m，上升为正）、`fittings`（管件列表：`K` 局部阻力系数/`eq_length_key` 当量长度查表键/`quantity` 数量）、`fittings_method`（管件换算方法：K 或 EQ_LENGTH）、`pressure_drop_items_kpa`（用户自定义附加压降项，kPa）、`erosional_c_factor`（冲蚀速度常数 C，默认 122）、`linked_to_previous`（是否将上一条管线出口压力作为本条入口压力）；公式符号：`ρ`（密度，kg/m³）、`Q`/`m`（体积流量 m³/h / 质量流量 kg/h，互换）、`μ`（动力黏度，Pa·s=μ_cP×1e-3）、`v_in`/`v_out`（进口/出口流速，m/s）、`Re`（雷诺数，无量纲）、`f`（摩阻系数，无量纲）、`ΔP/100m`（每 100 m 压降，kPa/100m）、`L_eq`（管件当量长度，m）、`ΔP_f`（直管+管件摩阻压降，kPa）、`ΔP_f,design`（加裕量后的摩阻压降）、`ΔP_static`（静压头压降，kPa）、`ΔP_total`（总压降，kPa）、`P_out`（出口压力，kPa）、`v_noise`（噪声限速，m/s）、`v_sonic`（声速，m/s）、`v_e`（冲蚀限速，m/s）、`cumulative`（串联累计压降，kPa）。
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
- **参数**：单段 `PipeSegment`：`L_m`（管段长度，m）、`D_m`（管内径，m）、`roughness_m`（绝对粗糙度，m）、`fluid_density`（流体密度，kg/m³）、`fluid_viscosity`（动力黏度，Pa·s）、`flow_rate_m3s`（体积流量，m³/s）、`fittings`（管件列表）；管件 `Fitting`：`type`（管件类型名）、`K`（局部阻力系数，无量纲）、`quantity`（数量）、`eq_length_key`（当量长度查表键）；链式 `PipeChainInput`：`project_id`（项目 ID）、`workspace_id`（工作区 ID）、`source_stream_id`（来源物流 ID）、`tag_number`（管线号）、`segments`（管段列表）、`inlet_pressure_pa`（入口绝对压力，Pa）、`inlet_temperature_K`（入口温度，K）、`parallel_branches`（并联支路数，默认 1）；两相段补充：`surface_tension_n_m`（表面张力，N/m）、`liquid_density_kg_m3`（液相密度，kg/m³）、`liquid_viscosity_pa_s`（液相黏度，Pa·s）、`gas_density_kg_m3`（气相密度，kg/m³）、`gas_viscosity_pa_s`（气相黏度，Pa·s）、`liquid_mass_flow_kg_s`（液相质量流量，kg/s）、`gas_mass_flow_kg_s`（气相质量流量，kg/s）；均为请求字段或请求中的物性。公式符号：`A`（流通截面积 πD²/4，m²）、`v`（流速，m/s）、`Re`（雷诺数）、`f`（摩阻系数）、`f_lam`（层流摩阻 64/Re）、`f_turb`（Colebrook 湍流摩阻）、`α`（过渡区插值权重 (Re−2320)/(4000−2320)）、`K_sum`（管件局部阻力系数合计）、`ΔP_f`（沿程压降，Pa）、`ΔP_fittings`（管件压降，Pa）、`ΔP_total`（管段总压降，Pa）、`kPa/100m`（每百米压降，kPa/100m）、`dp_elev`（高程静压差 ρgΔz，Pa）、`gradient_kPa_m`（总压降梯度，kPa/m）。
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
- **参数**：`liquid_mass_flow_kg_s`（液相质量流量，kg/s）、`gas_mass_flow_kg_s`（气相质量流量，kg/s）、`liquid_density_kg_m3`（液相密度，kg/m³）、`gas_density_kg_m3`（气相密度，kg/m³）、`liquid_viscosity_pa_s`（液相动力黏度，Pa·s）、`gas_viscosity_pa_s`（气相动力黏度，Pa·s）、`surface_tension_n_m`（表面张力，N/m）、`pipe_diameter_m`（管内径，m）、`pipe_roughness_m`（绝对粗糙度，m）、`inclination_deg`（管道倾角，°，水平为 0）、`L_m`（管段长度，m）、`P1_pa`（入口压力，Pa，预留未入式）；均来自请求或调用方。公式符号：`v_sl`/`v_sg`（液相/气相表观流速，m/s）、`dpdz_l`/`dpdz_g`（液相/气相单独流动的压降梯度，Pa/m）、`X`（Lockhart-Martinelli 参数 √(液相/气相压降梯度)，无量纲）、`φ_l²`/`B_y`（两相压降乘子，无量纲）、`Bx`（1/X²，气相锁死判据，无量纲）、`ε_g`（气相份额/空泡率，无量纲）、`dpdz_tp`（两相压降梯度，Pa/m）。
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
- **参数**（均为请求字段，须 >0）：`pipe_diameter_m`（管内径，m）、`pressure_kpa_abs`（操作绝对压力 P，kPa）、`base_pressure_kpa_abs`（基准/标准绝对压力 Pb，kPa）、`gas_flow_m3_s`（气相体积流量 Q_g，m³/s）、`liquid_flow_m3_s`（液相体积流量 Q_l，m³/s）、`liquid_viscosity_pa_s`（液相动力黏度，Pa·s）、`liquid_density_kg_m3`（液相密度 ρ_l，kg/m³）、`surface_tension_n_m`（气液表面张力 σ，N/m）、`pipe_length_m`（管段长度 L，m）。公式符号：`A`（管内截面积 πD²/4，m²）、`v_sl`/`v_sg`（液相/气相表观流速，ft/s，先由 SI 换算）、`N_LV`/`N_GV`（液相/气相速度数，无量纲）、`N_D`（管径数，无量纲）、`N_L`（液相黏度数，无量纲）、`N_E`（Eaton 持液率相关参数，无量纲，适用 0.006–0.7）、`R_L`（截面持液率，无量纲）、`V`（持液体积，m³）。
- **第三方**：无。
- **证据**：`pipe/eaton_cunliffe_service.py:141-226`。

### 3.5 Cunliffe 段塞捕集器（cunliffe-slug-catcher）
- **入口**：`calc_cunliffe_slug_catcher(inp)`；API `/pipe/cunliffe-slug-catcher/calculate`。
- **公式**：单位换算 gas MMsm³/d `×35.315`→MMscf/d；m³ `/0.1589`→bbl（XLS 常数）；`GOR(bbl/MMscf)=cond_bbl_h×24/gas_mmscf`；`L_total_m3_h = water+cond`；停留时间 `t_res(h)=holdup_m3/total_m3_h`；增量流量 `ΔQ_m3_h=(V_init−V_final)/t_res_final`；过渡流量 `Q_trans=ΔQ+Q_final_total`；最大流出 `Q_max_out=输入 m3/h /0.1589`；累积量 `V_acc=(Q_trans−Q_max_out)·t_res_final`。
- **来源**：内部参考计算表（formula_ref N39~N67 单元格；代码未注明公开标准）。
- **参数**（请求字段，初始/最终总液量须 >0）：`initial_gas_flow_mm3_d`/`final_gas_flow_mm3_d`（初始/最终产气量，MMsm³/d）、`initial_liquid_holdup_m3`/`final_liquid_holdup_m3`（初始/最终持液量，m³）、`initial_condensate_rate_m3_h`/`final_condensate_rate_m3_h`（初始/最终凝析液流量，m³/h）、`initial_water_rate_m3_h`/`final_water_rate_m3_h`（初始/最终水流量，m³/h，默认 0）、`max_liquid_outflow_rate_m3_h`（下游最大排液能力，m³/h，物理单位为 m³/h，代码中换算为 bbl/d）。公式符号：`GOR`（气油比，bbl/MMscf）、`L_total_m3_h`（总液量 water+cond，m³/h）、`t_res`（液体停留时间，h）、`ΔQ`（段塞增量流量，m³/h）、`Q_trans`（过渡流量，m³/h）、`Q_max_out`（最大流出流量，bbl/d）、`V_acc`（需捕集的段塞累积体积，bbl）。
- **第三方**：无。
- **证据**：`pipe/eaton_cunliffe_service.py:250-342`。

### 3.6 API 14E 冲蚀速度（api14e-erosion-velocity）
- **入口**：`calc_api14e_erosion_velocity(inp)`；API `/pipe/api14e-erosion-velocity/calculate`。
- **公式**：`V_e = C/√ρ_mix`；`q=m/ρ_mix`；`A=πD²/4`；`v=q/A`；`is_safe = v < V_e`。C 常量：CONTINUOUS=122、INTERMITTENT=152.5、CORROSIVE_CONTINUOUS=200、CORROSIVE_INTERMITTENT=305；显式 `c_factor` 覆盖；校验 `50≤C≤400`（注释：C 因子 CONFIG 表未建，为占位）。
- **来源**：`API 14E 5th Ed §4.3.2 Eq.4`；内部参考计算表。
- **参数**：`rho_mix_kg_m3`（两相混合密度 ρ_mix，kg/m³，请求字段）、`service_type`（工况类型：CONTINUOUS/INTERMITTENT/CORROSIVE_CONTINUOUS/CORROSIVE_INTERMITTENT，决定冲蚀常数 C，请求字段）、`c_factor`（显式冲蚀常数 C，覆盖 service_type 查表值，有效范围 50–400，请求字段）、`mass_flow_kg_s`（质量流量，kg/s，默认 0，请求字段）、`pipe_diameter_m`（管内径 D，m，默认 0.1，请求字段）、`imperial_units`（是否以英制单位返回，请求字段）；公式符号：`V_e`（冲蚀速度限值 C/√ρ_mix，m/s）、`q`（体积流量 m/ρ_mix，m³/s）、`A`（管截面积 πD²/4，m²）、`v`（实际流速，m/s）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:40-45,79-119`。

### 3.7 API 14E 压降（api14e-pressure-drop）
- **入口**：`calc_api14e_pressure_drop(inp)`；API `/pipe/api14e-pressure-drop/calculate`。
- **公式**：`mf_kg_h = m×3600`，`ID_mm=D×1000`；`ΔP/L(kPa/m) = 930.93·mf_kg_h²/(ID_mm⁵·ρ_mix)`；`ΔP = ΔP/L·Le`；imperial `psi/100ft = ΔP/L·(100·0.3048)/6.894757293168361`（常量 `_API14E_DP_SI_CONSTANT=930.93`，注释：等价 Darcy f≈0.01488）。
- **来源**：API 14E 5th Ed（内部参考表 L21/L22）。
- **参数**（均为请求字段）：`mass_flow_kg_s`（质量流量，kg/s）、`rho_mix_kg_m3`（混合密度，kg/m³）、`pipe_diameter_m`（管内径，m）、`equivalent_length_m`（当量管长 Le，m）、`imperial_units`（是否英制返回）；公式符号：`mf_kg_h`（质量流量换算为 kg/h，=m×3600）、`ID_mm`（内径换算为 mm，=D×1000）、`ΔP/L`（单位长度压降梯度，kPa/m；乘以 Le 得总压降 ΔP，kPa）、`psi/100ft`（英制压降梯度，psi/100 ft）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:127,153-199`。

### 3.8 Salama & Venkatesh 冲蚀速度（salama-venkatesh-erosion）
- **入口**：`calc_salama_venkatesh_erosion_velocity(inp)`；API `/pipe/salama-venkatesh-erosion/calculate`。
- **公式**：`V_e = √((h·9.8·P·A)/(K·0.65·Ws·b·A_dim))`（代码：`erosion_rate_mpy·9.8·material_hardness_kpa·A / (erosive_wear_coefficient·0.65·sand_flow_rate·impingement_angle_coefficient·dimensional_correction_factor)`，`A=πD²/4`）；实际流速 `v=m/(ρ_mix·A)`；`ΔP/L` 同 API14E 930.93 式；`is_safe = v < V_e`。重力取 `9.8`（XLS），粒子系数 `0.65`。
- **来源**：`Salama & Venkatesh, OTC 4485 (1983)`；formula_ref 内部参考表 `Sal&Vent (SI) L26-28`。
- **参数**（请求字段；除流量 ≥0 外其余须 >0）：`mass_flow_kg_s`（质量流量，kg/s）、`rho_mix_kg_m3`（混合密度，kg/m³）、`pipe_diameter_m`（管内径，m）、`equivalent_length_m`（当量管长，m）、`erosion_rate_mpy`（允许冲蚀速率 h，mils/year）、`material_hardness_kpa`（材料硬度 P，kPa）、`sand_flow_rate`（砂流量 Ws，kg/s 口径）、`erosive_wear_coefficient`（冲蚀磨损系数 K，无量纲）、`impingement_angle_coefficient`（冲击角系数 b，无量纲）、`dimensional_correction_factor`（量纲修正系数 A_dim，无量纲）、`imperial_units`（是否英制返回）；公式符号：`V_e`（Salama-Venkatesh 冲蚀速度限值，m/s）、`A`（管截面积 πD²/4，m²）、`v`（实际流速 m/(ρ_mix·A)，m/s）、`ΔP/L`（压降梯度，kPa/m）、`9.8`（重力加速度取整值，m/s²）、`0.65`（砂粒形状/携带系数，代码常数）。
- **第三方**：无。
- **证据**：`pipe/two_phase_erosion.py:230-307`。

### 3.9 API 14E 管径（api14e-pipe-size）
- **入口**：`calc_api14e_pipe_size(inp)`；API `/pipe/api14e-pipe-size/calculate`。
- **公式**：`ρ_mix = ρ_L·(1−ε)+ρ_V·ε`；`V_e = C/√ρ_mix`；`D_min = √(4m/(π·ρ_mix·V_e))`；Turner 夹带校核（`ε>0.5` 时）：`V_turner = 5.46·(σ·g·(ρ_L−ρ_V)/ρ_V²)^0.25`（`g=9.81`，`σ` 默认 0.02 N/m），`v_g = m/(ρ_V·πD_min²/4)`，`safe = v_g ≥ V_turner`；`ε≤0.5` 时 `V_turner=0, safe=True`。C 校验 `50≤C≤250`（与冲蚀入口 `[50,400]` 不同）。
- **来源**：`API 14E 5th §4.3.2 Eq.4`、连续性方程、`Turner 1966`（docstring）。
- **参数**：`mass_flow_kg_s`（质量流量，kg/s，请求字段）、`rho_L_kg_m3`（液相密度 ρ_L，kg/m³，请求字段）、`rho_V_kg_m3`（气相密度 ρ_V，kg/m³，请求字段）、`void_fraction`（截面含气率/空泡率 ε，0–1，请求字段）、`c_factor`（冲蚀常数 C，有效范围 50–250，请求字段）、`surface_tension_n_m`（表面张力 σ，N/m，默认 0.02，请求字段）、`imperial_units`（是否英制返回，请求字段）；公式符号：`ρ_mix`（混合密度 ρ_L(1−ε)+ρ_V·ε，kg/m³）、`V_e`（冲蚀速度限值 C/√ρ_mix，m/s）、`D_min`（按冲蚀限速算得的最小内径，m）、`V_turner`（Turner 临界携液/夹带速度，m/s，ε>0.5 时校核，ε≤0.5 时为 0）、`v_g`（按 D_min 算得的气相实际流速，m/s）。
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
- **参数**（均为请求字段）：`oil_flow_m3_d`（产油量，m³/d）、`gas_oil_ratio_m3_m3`（气油比 GOR，m³/m³）、`oil_specific_gravity`（原油相对密度 SG_o，水=1）、`gas_specific_gravity`（天然气相对密度 SG_g，空气=1）、`inlet_pressure_barg`（入口表压，barg）、`inlet_temperature_c`（入口温度，°C）、`gas_compressibility`（气体压缩因子 Z）、`c_factor`（冲蚀常数 C）、`nominal_size_in`（公称管径，in）、`schedule`（壁厚号，如 SCH40）、`equivalent_length_m`（当量管长，m）、`assumed_mawp_barg`（假定最大允许工作压力 MAWP，barg，默认 29/14.5）、`imperial_units`（是否英制返回）；公式符号：`oil_bbl_d`（产油量，bbl/d）、`GOR_scf_bbl`（换算后的气油比，scf/bbl）、`gas_mmscf_d`（产气量，MMscf/d）、`P_psig`/`P`（表压换算值/公式中的绝对压力项，psia）、`T_f`（温度，°F）、`ρ`/`ρ_kg_m3`（混合密度，lb/ft³ / kg/m³）、`h33`/`h34`（冲蚀速度换算中间量，lb/ft³ 口径）、`V_e`（冲蚀速度限值，m/s）、`D_min_in`/`D_min_mm`（最小内径，in/mm）、`ID_in`（选定管径的内径，in）、`ΔP_psi`/`ΔP_bar`（压降，psi/bar）、`bar/m`（压降梯度，bar/m）、`Q_g`/`Q_oil`（气/油体积流量，ft³/h）、`v_in`/`v_out`（进出口流速，m/s）、`mawp_barg`（最大允许工作压力，barg）。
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
- **参数**：`v_sl_m_s`（液相表观流速，m/s，请求字段）、`v_sg_m_s`（气相表观流速，m/s，请求字段）、`pipe_diameter_m`（管内径 D，m，请求字段）、`pipe_inclination_deg`（管道倾角 θ，−90–90°，水平为 0，请求字段）、`rho_L_kg_m3`（液相密度，kg/m³，请求字段）、`rho_V_kg_m3`（气相密度，kg/m³，请求字段）、`mu_L_pa_s`（液相黏度，Pa·s，请求字段，仅校验 >0 未入式）、`mu_V_pa_s`（气相黏度，Pa·s，请求字段，仅校验 >0 未入式）、`sigma_n_m`（表面张力，N/m，请求字段，仅校验 >0 未入式）、`imperial_units`（是否英制返回，请求字段）；公式符号：`v_m`（混合流速 v_sl+v_sg，m/s）、`λ_L`/`λ_V`（液/气相体积份额 Q_L/Q_m、Q_V/Q_m）、`Fr`（弗劳德数 v_m²/(gD)，无量纲）、`L1/L2/L3`（Mandhane 流型分区界限，无量纲）、`H_L(0)`（水平管持液率，无量纲）、`H_L(θ)`（倾角修正后持液率，无量纲）、`a/b/c`（Beggs-Brill 流型系数，无量纲）。
- **第三方**：无。
- **证据**：`pipe/holdup_correlation.py:95-216`。

### 3.12 管壁厚度（wall-thickness-seamless / wall-thickness-welded）
- **入口**：`calc_wall_thickness_seamless(P, D, S, E, Y)`、`calc_wall_thickness_welded(..., W)` + `nominal_thickness`、`round_to_schedule`；API `/pipe/wall-thickness-seamless|welded/calculate`。
- **公式**：无缝 `t = P·D/(2·(S·E + P·Y))`；焊接 `t = P·D/(2·(S·E·W + P·Y))`；`t_nom = t_calc + c`；圆整按 OD 查 `_SCHEDULE_TABLE`（ASME B36.10M/B36.19 2018），取首个 `≥t_nom` 的 schedule。许用应力 `get_allowable_stress(material, T)`→`CommonService.allowable_stress`（ASME B31.3 Table A-1 内置表 + 温度线性插值 38~500°C）。
- **来源**：`ASME B31.3 2018/2020 §304.1.2`、`§302.3.4`（W）、`Table A-1`；`ASME B36.10M/B36.19`。
- **参数**（请求字段）：`P`（设计内压，MPa）、`D`（管外径，mm）、`S`（材料许用应力，MPa，由 `get_allowable_stress(material,T)` 按 ASME B31.3 Table A-1 温度插值得到）、`E`（纵向焊缝/质量系数，无量纲）、`Y`（温度/材料系数，无量纲，ASME B31.3 表 304.1.2）、`W`（焊接接头系数，仅焊接管用，无量纲）、`c_mm`（腐蚀/机械附加裕量，mm）、`material`（材料名，用于查许用应力）、`T`（设计温度，°C，用于查许用应力）；公式/输出符号：`t`/`t_calc`（计算壁厚，mm）、`t_nom`（计算壁厚加裕量后的名义厚度，mm）、`_SCHEDULE_TABLE`（按外径查 ASME B36.10M/B36.19 schedule 壁厚表，取首个 ≥t_nom 的规格）。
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
- **参数**：`flow`（工况流量/密度/黏度的组合对象，由 `derive_flow_conditions` 从请求派生：`Q` 体积流量 m³/s、`ρ` 密度 kg/m³、`μ` 黏度 Pa·s、`phase` 相态）、`target_velocity_m_s`（目标流速，m/s，请求字段；默认按相态取 `_VELOCITY_TARGETS`：液体 2.0、气体 20.0、蒸汽 30.0、两相 8.0）、`allowable_dp_per_100m_kpa`（允许压降梯度，kPa/100m，请求字段）、`allowed_dns`（允许选用的 DN 列表，请求字段）、`schedule_for_dn`（各 DN 对应壁厚号映射，请求字段）、`pipe_class`/`pipe_class_id`（管道等级，查 `PipeClass` 的 `dn_series_json`/`sch_series_json` 得到允许 DN 与壁厚号）、`max_flow_factor`（最大流量系数，默认 1.1，请求字段）、`normal_mass_flow`（正常质量流量，请求字段）；公式符号：`A`（候选管截面积 πd²/4，m²）、`v`（流速，m/s）、`Re`（雷诺数 ρvd/μ）、`f`（Colebrook 摩阻系数，无量纲）、`ΔP/100m`（压降梯度 f·(100/d)·(ρv²/2)，kPa/100m，以 Pa 计再换算）、`D_mm`（流速法最小内径 1000·√(4Q/(πv_target))，mm）、`DN`（公称直径，mm）、`OD`/`ID`（外径/内径，mm，ID=OD−2·wall）。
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
- **参数**（请求字段）：`PipeNetworkInput`：`nodes`（节点列表）与 `edges`（管边列表）；每个 `NodeInput`：`node_id`（节点 ID）、`elevation_m`（节点标高，m）、`node_type`（节点类型：SOURCE/SINK/JUNCTION）、`demand_m3_s`（节点需求流量，m³/s）、`pressure_pa`（节点基准/指定压力，Pa）、`upstream_equipment_type`（上游设备类型）；每个 `EdgeInput`：`edge_id`（管边 ID）、`from_node`/`to_node`（起/止节点 ID）、`pipe_chain`（该边管段输入，结构同 §3.2 的 `PipeChainInput`）；`SolverConfig`：`tolerance_m3_s`（环流量收敛容差，m³/s，默认 1e-6）、`max_iterations`（最大迭代轮数，默认 100）；公式符号：`E`/`V`（边数/节点数）、`R`（管段阻力系数，= (total_dp−|elev|)/|Q_ref|^n）、`n`（阻力指数：全层流取 1，否则 2）、`h`（管段水头损失 R·|Q|^n）、`ΔQ`（环校正流量，m³/s）、`dp`（管段压降，由 `calc_chain` 算得，Pa）、`dp_elev`（高程静压项，Pa）、`v²/(2g)`（速度头，m）。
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
- **参数**（请求字段）：`fluid_density_kg_m3`（流体密度 ρ，kg/m³）、`fluid_bulk_modulus_pa`（流体体积弹性模量 K，Pa）、`pipe_diameter_m`（管内径 D，m）、`flow_velocity_m_s`（初始流速 V，m/s）、`valve_close_time_s`（阀门关闭时间 t_c_close，s）、`pipe_length_m`（管长 L，m，默认 1000）、`wall_thickness_m`（管壁厚度 e，m，默认 0，为 0 时不作管壁声速修正）、`pipe_material`（管材等级，默认 X65，用于查弹性模量 E）、`imperial_units`（是否英制返回）、`config_option`（锚固系数 B 的选项 1/2/3，默认 2）、`poisson_ratio`（泊松比 μ，默认 0.3）；公式符号：`a_f`（纯流体声速 √(K/ρ)，m/s）、`a`（含管壁弹性的压力波速，m/s）、`B`（管道锚固/支撑系数，无量纲，选项 1/2/3 分别为 1−μ/2、1−μ²、1 及厚壁修正）、`E`（管材弹性模量，Pa，从 `pipe_e_modulus` 表读取）、`ΔP`（Joukowsky 水击附加压力，Pa）、`t_c`/`t_c_critical`（临界关阀时间 2L/a，s）、`ΔV`（流速变化，m/s）。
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
- **参数**（均为请求字段）：`Q`（泵流量，m³/s，供比转速式；`fluids` 效率接口要求 0.00315–0.3155 m³/s，即 50–5000 GPM）、`H`（泵扬程，m）、`n`（泵转速，rpm，默认 2950）、`ρ`（液体密度，kg/m³）、`η`（泵效率，无量纲，0–1，未给时由效率关联式估算）；公式符号：`n_s`（比转速 n·√Q/H^0.75，无量纲；分级：<500 径向流 RADIAL、500–3000 混流 MIXED、≥3000 轴流 AXIAL，决定泵型）、`η`（效率：Corripio 关联式或回退拟合 0.55+0.00012·n_s，并钳制）、`P_w`（轴功率 ρgQH/η，W）、`g`（重力加速度 9.80665 m/s²，常量）、`_DEFAULT_ETA`（默认效率 0.7，仅在既未给 η 也不估效率时用，常量）。
- **第三方**：`fluids==1.3.1` → `fluids.pump.specific_speed`、`fluids.pump.Corripio_pump_efficiency`（经 `chedl_wrapper.pump_specific_speed_fluids` / `pump_efficiency_corripio_fluids`）。
- **证据**：`pump/pump_service.py:157-180,183-193,230-309`；`chedl_wrapper.py:1059-1067`。

### 4.2 泵曲线插值 — `curve_service.interpolate_curve`
- **作用**：给定运行流量 Q，在泵曲线（≥2 点）上线性插值 H、η、NPSHr，不外推。
- **公式**：`y = y0 + (x−x0)/(x1−x0)·(y1−y0)`；额定点 `math.isclose(Q, Q_rated, rel_tol=1e-9)`；偏差 `distance_pct = |Q−Q_rated|/Q_rated·100`。
- **参数**：`Q`（运行流量，m³/h，请求字段）、曲线点（用户输入的泵性能曲线离散点，至少 2 个，每点含流量与对应的扬程 H/效率 η/NPSHr）；公式符号：`x`（待插值流量 Q）、`x0`/`x1`（所在区间的左右流量节点）、`y0`/`y1`（对应节点上的 H/η/NPSHr 值）、`y`（线性插值结果）、`Q_rated`（额定点流量，用于判断是否命中额定点）、`distance_pct`（|Q−Q_rated|/Q_rated×100，偏离额定点百分比，%）。
- **证据**：`pump/curve_service.py:180-219`。

### 4.3 汽蚀余量 NPSHa — `npsha_service.calc_npsha`
- **作用**：计算装置有效汽蚀余量并与 NPSHr 比较。
- **公式**（docstring 引 ANSI/HI 9.6.6-2016）：`NPSHa = (Ps − Pv)/(ρ·g) − h_loss − h_elevation`；`h_loss = ΔP_total/(ρ·g)`（ΔP_total 来自 `pipe_chain_service.calc_chain`）；管件占比 `ratio_fittings = ΣK/(ΣK + f·L/D)`；`h_elevation = elevation_change_m`；裕量 `margin = NPSHa − NPSHr`、`margin_pct = margin/NPSHr·100`，`margin<0` → FAIL（NEGATIVE_MARGIN）；吸入工况 LOW confidence 或 Re 处于 TRANSITION → WARNING（SUCTION_LOW_RE_UNCERTAINTY）。
- **来源**：ANSI/HI 9.6.6-2016（docstring）。
- **参数**（请求字段；链式入口的 NPSHr 取自泵曲线插值）：`Ps`（吸入侧容器/液面绝对压力，Pa）、`Pv`（输送温度下液体饱和蒸气压，Pa）、`ρ`（液体密度，kg/m³）、`g`（重力加速度 9.80665 m/s²，常量）、`h_loss`（吸入管路总压降换算的扬程损失 ΔP_total/(ρg)，m；ΔP_total 来自 `pipe_chain_service.calc_chain`）、`h_elevation`（吸入侧几何高差/液位提升，m，来自 `elevation_change_m`）、`NPSHr`（泵必需汽蚀余量，m，请求字段或曲线值）；公式符号：`NPSHa`（装置有效汽蚀余量，m）、`ΔP_total`（吸入管路总压降，Pa）、`ratio_fittings`（管件压降占比 ΣK/(ΣK+f·L/D)，无量纲）、`margin`（裕量 NPSHa−NPSHr，m）、`margin_pct`（裕量百分比 margin/NPSHr×100，%）。
- **证据**：`pump/npsha_service.py:170-277`。

### 4.4 泵尺寸估算（`calc_pump_sizing`）
- **作用**：按上下游边界计算设计流量、吸入/排出压力、压差、扬程、NPSHa、功率并调用选型。
- **公式与常数**（`g=9.81`，注意与 `_G=9.80665` 不同，代码已登记差异）：
  - 工况流量：质量流量时 `Q = m/ρ`；设计流量 `Q_design = Q_normal·(1+margin_pct/100)`，÷3600 得 m³/s。
  - 吸入侧静压 `p_static = (level−centre)·g·ρ/1000`（kPa）；`p_suction = p_vessel + p_static − ΔP_equip − ΔP_line`；`H_suc = p_suction·1000/(g·ρ)`；`NPSHa_kPa = p_suction − p_vapor`；`NPSHa_m = NPSHa_kPa·1000/(g·ρ)`；`npsh_margin_kPa = margin_m·g·ρ/1000`；`available_design = NPSHa_m − margin_m`；`margin_to_required = available_design − NPSHr`；`available_design_m>0 且 margin_to_required≥0`（或 NPSHr 缺省）→ PASS。
  - 排出侧同构（密度可选排出介质）；`ΔP = p_discharge − p_suction`；`ΔP_bar = ΔP_kPa/100`；`ΔH = H_dis − H_suc` 须 >0。
  - 水力功率 `P_hydraulic_kW = Q_design_m3_h·ΔP_kPa/3600`；选型 `select_pump` 得 ns/效率/泵型，`η = pump_efficiency or selection.estimated_efficiency`，`P_est = P_hydraulic/η`。
- **来源**：内部参考计算表（`formula_ref` 注明 Excel 单元格 `D47 / D50–D53`；代码未注明公开标准）。
- **参数**（均请求字段，该服务不查库）：吸入/排出侧容器压力、液位与设备中心标高、液体密度、动力黏度、流量（质量或体积流量）、设计裕量 `margin_pct`（%）、所需汽蚀余量 `NPSHr`、排出侧介质密度（可选）；公式符号：`Q`（工况体积流量，m³/h；质量流量时 Q=m/ρ）、`Q_design`（设计流量 Q_normal×(1+margin_pct/100)，m³/h）、`g`（重力加速度，取 9.81 m/s²，与 `_G=9.80665` 的差异已登记）、`p_static`（液柱静压 (level−centre)·g·ρ/1000，kPa）、`p_suction`（吸入侧压力 p_vessel+p_static−ΔP_equip−ΔP_line，kPa）、`H_suc`（吸入侧折算扬程 p_suction·1000/(gρ)，m）、`NPSHa_kPa`（p_suction−p_vapor，kPa）、`NPSHa_m`（NPSHa_kPa·1000/(gρ)，m）、`margin_m`（给定 NPSH 余量，m）、`available_design`（NPSHa_m−margin_m，m）、`margin_to_required`（available_design−NPSHr，m）、`ΔP`/`ΔP_kPa`/`ΔP_bar`（排出压−吸入压，kPa / bar）、`ΔH`（排出侧与吸入侧扬程差 H_dis−H_suc，m，须 >0）、`P_hydraulic_kW`（水力功率 Q_design·ΔP_kPa/3600，kW）、`P_est`（估算轴功率 P_hydraulic/η，kW）。
- **证据**：`pump/pump_sizing_service.py:182-348`。

### 4.5 泵系统 — `calc_pump_system`
- **作用**：含管路/设备/流量元件/控制阀的泵系统压降与所需扬程。
- **公式**：排出管径 `pipe_selection_service.size_pipe`；管线压降 `pressure_drop_service.calc_pressure_drop`（LIQUID）；`p_suction = p_vessel_MPa·1000 + ρ·g·(level−centre)/1000 − ΔP_line − ΔP_equip − ΔP_strainer`（g=9.80665）；`ΔP_non_valve = ΔP_line + ΔP_equip(不含 "control_valve") + ΔP_flow_element`；控制阀压降 `ΔP_cv = ΔP_non_valve·S/(1−S)`，`S = CONTROL_VALVE_PRESSURE_SHARE = 1/3`（即 0.5 倍非阀压降）；`p_discharge = p_vessel + p_static + ΔP_non_valve + ΔP_cv`；`ΔP = p_dis − p_suc`；`net_head = ΔP·1000/(ρ·9.80665)`（m）；`design_head = net_head·(1+margin_pct/100)`；`valve_Kv = Q_m3_h/√(ΔP_cv_kPa)`。
- **参数**（请求字段）：容器压力、液位、设备中心标高、液体密度与动力黏度、质量/体积流量、管长及管件、设备压降、滤网（strainer）压降、流量元件压降、设计裕量 `margin_pct`（%）；公式符号：`p_vessel`（容器压力，MPa 口径，×1000 得 kPa）、`p_static`（液位静压 ρg(level−centre)/1000，kPa）、`p_suction`（吸入压力 kPa）、`ΔP_line`/`ΔP_equip`/`ΔP_strainer`/`ΔP_flow_element`（管线/设备/滤网/流量元件压降，kPa）、`ΔP_non_valve`（不含控制阀的压降合计 ΔP_line+ΔP_equip+ΔP_flow_element，kPa）、`ΔP_cv`（控制阀分配压降 ΔP_non_valve·S/(1−S)，kPa）、`S`（控制阀压降份额 `CONTROL_VALVE_PRESSURE_SHARE`=1/3，常量）、`p_discharge`（排出压力，kPa）、`ΔP`（总压差 p_dis−p_suc，kPa）、`net_head`（净扬程 ΔP·1000/(ρg)，m）、`design_head`（设计扬程 net_head×(1+margin_pct/100)，m）、`valve_Kv`（控制阀所需 Kv Q_m3_h/√(ΔP_cv_kPa)）、`g`（9.80665 m/s²）。
- **证据**：`pump/pump_system_service.py:188-243`。

### 4.6 泵链 — `calc_pump_chain`
- **作用**：串联选型 → 曲线插值 → NPSHa 校核。
- **规则**：NPSHr 取自曲线插值；NPSHa FAIL→FAIL，WARNING→WARNING；`deviation_from_rated_pct > 20.0` → WARNING（DEVIATION_FROM_RATED），否则 PASS；confidence 取最差。
- **参数**：`NPSHr`（由 §4.2 曲线插值得到的必需汽蚀余量，m）、`NPSHa`（由 §4.3 算得的有效汽蚀余量，m）、`deviation_from_rated_pct`（运行流量偏离额定流量百分比，%，阈值 20%）；本项为规则链，无独立公式。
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
- **参数**（请求字段）：气/液相质量流量或体积流量、液体（油/水）与气相密度、气相分子量 MW、Souders-Brown 系数 K、停留时间、喷嘴动量限值（入口/出口）、容器数量、筒体直径/封头类型与尺寸等；公式符号：`Q_L`/`Q_g`（液/气相体积流量 m/ρ，m³/s）、`bbl/d`（液体流量换算 bbl/d，÷0.1589873）、`MMscf/d`（气量换算 MMscf/d，÷28316.85）、`Q_g_std`（气相标准体积流量，MMscf/d，= (m_g/MW)·V_m·35.315/1e6）、`V_m`（标况摩尔体积 8.314·(15.6+273)/101.325，m³/kmol）、`ρ_mix`/`ρ_L`（气液混合密度 / 油水混合液密度，kg/m³）、`V_max`（Souders-Brown 最大允许气速 K·√((ρ_L−ρ_V)/ρ_V)，m/s）、`CSA_min`（气相所需最小截面积 Q_gas/(V_max×0.85)，m²）、`CSA_actual`（实际截面积 πD²/4，m²）、`0.85`（`_CSA_UTILIZATION_FACTOR` 截面利用率，常量）、`v`（喷嘴流速 √(N/ρ)，m/s）、`N`（喷嘴动量限值，kg/(m·s²)）、`ID`（喷嘴内径 √(4Q/(πv))，m）、`H_c`（仪表控制高度 t_c·Q_total/(3600·CSA_actual)，m）、`t_c`（仪表控制时间）、`V_total_per_vessel`（单台总容积，m³）、`n_vessels`（容器台数）。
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
- **参数**（请求字段）：标准/操作压力（Pa）与温度（K）、气相标准流量、油/水/液质量或体积流量、各相密度、Souders-Brown 系数 K、停留时间、液位设定值、段塞体积、接管动量限值/流速限值、是否手动指定直径；常量 `R=8.314`（通用气体常数 J/(mol·K)）、`273`（标准温度 0°C 换算）；公式符号：`m_v`（气相质量流量 Q_std·(P_std·MW/(R·(273+T_std)))，kg/s）、`V`（体积 m/ρ，m³）、`ρ_L`（混合液密度 (m_o+m_w)/(V_o+V_w)，kg/m³）、`ρ_mix`（入口混合密度 m_total/V_total，kg/m³）、`sqrt_ratio`（密度比因子 √((ρ_L−ρ_V)/ρ_V)，无量纲）、`V_max`（最大气速 K·sqrt_ratio，m/s）、`A`（所需截面积 Q_v_s/V_max，m²）、`D`（直径 1000·√(4A/π)，mm，按 10 mm 向上取整）、`K_actual`（实际 K 值 Q_v_s/(sqrt_ratio·CSA)，m/s）、`CSA`（实际截面积 πD²/4/1e6，m²）、`slug_pct`（段塞体积占液位段容积百分比，%）、`L/D`（切线高/直径比）。
- **第三方**：无。
- **证据**：`vessel/vertical_two_phase_separator_service.py:218-509`。

### 5.3 通用容器尺寸 — `calc_vessel_sizing`
- **入口**：`POST /api/v1/vessel/calculate`。
- **公式**：`V_max = chedl_wrapper.v_Souders_Brown(K, ρ_L, ρ_V)`（→ `fluids.v_Souders_Brown`）；代码用手写公式交叉校验（`|manual−fluids| ≤ 1%`）；`D_min = √(4·Q_v/(π·V_max))`；`V_liq = Q_L·t·60`（m³，t 分钟，默认取停留时间中点）；K 分类 HIGH/MEDIUM → PASS/WARNING。
- **参数**：`K`（Souders-Brown 分离系数，m/s，请求字段）、气/液密度 `ρ_V`/`ρ_L`（kg/m³，请求字段）、`Q_v`（气相体积流量，m³/s，请求字段）、`Q_L`（液体体积流量，m³/h，请求字段）、`t`（液体停留时间，min，默认取停留时间中点，请求字段）、容器类型（立式/卧式，请求字段）；公式符号：`V_max`（最大允许气速，m/s，由 `fluids.v_Souders_Brown` 算并与手写式交叉校验误差 ≤1%）、`D_min`（最小容器直径 √(4·Q_v/(π·V_max))，m）、`V_liq`（液相体积 Q_L·t·60，m³）。
- **第三方**：`fluids==1.3.1` → `fluids.v_Souders_Brown`（经 `chedl_wrapper.py:77-88`）。
- **证据**：`vessel/vessel_service.py:136-169,172-228`。

### 5.4 容器水力学 — `calc_vessel_hydraulics`
- **公式**：排空时间 `chedl_wrapper.time_to_empty`（回退式 `t=(A_tank/(Cd·A_orifice))·√(2h0/g)`，`g=9.80665`）；溢流能力 `Q_overflow = Cd·A_orif·√(2·9.80665·h)`；液位-容积曲线 11 点调 `calc_partial_volume`（封头 `2:1_ELLIPTICAL`）；呼吸阀通气能力（docstring：API 2000 7th §4.3.3 + ISO 28300:2008 §6）：`Q_vent = 1.2·thermal_factor·V_total/3600`，`V_total=π(D/2)²·L`。
- **参数**：`A_tank`（容器横截面积，m²）、`A_orifice`（排放孔口面积，m²）、`Cd`（孔口流量系数，无量纲，默认 0.62）、`h0`（初始液位高度，m）、`h`（瞬时液位，m）、`D`（容器直径，m）、`L`（容器长度，m）、`thermal_factor`（热呼吸因子，无量纲）、`V_total`（容器总容积 π(D/2)²·L，m³）；公式符号：`t`（排空时间 s）、`Q_overflow`（溢流排放能力 m³/s）、`Q_vent`（呼吸阀所需通气量 1.2·thermal_factor·V_total/3600，m³/s）、`g`（重力加速度 9.80665 m/s²）。
- **证据**：`vessel/vessel_service.py:308-448`；`chedl_wrapper.py:184-220`。

### 5.5 容器几何（部分容积/润湿面积/质量迭代）
- **入口**：`calc_partial_volume`、`calc_wetted_area`、`mass_iteration_loop`（`vessel/vessel_service.py`）。
- **公式**：
  - 封头深度：半球 `D/2`、椭圆 `D/4`、碟形(TORI) `0.169D`、平盖 0。全容积：半球 `πD³/12`、2:1 椭圆 `πD³/24`、碟形 `0.0806D³`。全表面积：半球 `πD²/2`、2:1 椭圆 `πD²·(0.25 + ln(2+√3)/(8√3))`、碟形 `1.20D²`。
  - 部分容积：半球 `πZ²(R−Z/3)`；2:1 椭圆 `πZ(3D²−16Z²)/12`；碟形 `V_full·(Z/b)²`。部分润湿：半球 `πDZ`；2:1 椭圆闭式；碟形 `A_full·Z/b`。
  - 数值积分/圆缺：`_trapz`；圆缺面积（`_circular_segment_area_r_h`、`_circular_segment_area_h_m`）；球缺体积 `πH²(3R−H)/3`；卧式封头部分容积/润湿面积数值积分 n=200。
  - 入口：VERTICAL/HORIZONTAL/SPHERICAL 部分容积；`calc_wetted_area`：卧式筒体 `A_cyl = D·L·(π − acos((H−R)/R))`，球 `2πRH`。
  - 质量迭代 `mass_iteration_loop`：`m = ρ_L·V_partial(H) + ρ_V·(V_total−V_partial(H))`；初值 VERTICAL `H=D`、HORIZONTAL `H=D/2`、SPHERICAL `H=D`；牛顿法中心差分 h=1e-4 最多 20 步，失败改二分；容差 `1e-6 kg`、`max_iter=50`、步长容差 `1e-5`。
- **参数**（请求字段）：`D`（容器直径，m）、`L`（筒体长度，m）、封头类型 `head_type`（HEMISPHERICAL/SEMI_ELLIPSOIDAL/TORISPHERICAL/FLAT）、液位高度 `H`（m）、容器数、液相/气相密度 `ρ_L`/`ρ_V`（kg/m³）；公式符号：`Z`（部分容积公式中的液位高度变量，m）、`R`（半径 D/2，m）、`V_full`（封头全容积，m³）、`A_full`（封头全表面积，m²）、`b`（封头深度，m）、`V_partial(H)`（液位 H 下的容积，m³）、`A_cyl`（卧式筒体润湿面积 D·L·(π−acos((H−R)/R))，m²）、`m`（气液总质量 ρ_L·V_partial + ρ_V·(V_total−V_partial)，kg）。
- **证据**：`vessel/vessel_service.py:580-1258,1471-1571`。

### 5.6 旋流分离器 — `calc_cyclone`
- **入口**：`POST /api/v1/sep-equip/calculate`（`device_type=CYCLONE`）。
- **作用**：三种压降模型计算旋流器压降（效率为占位 None）。
- **公式**（`V_in = Q/A_in`，`ρ` 气体密度）：
  - Lapple：`C_f = 16·a·b/D_e²`；`ΔP = C_f·(ρ/2)·V_in²`。
  - Swift：`φ = D_e/D_cyc`；`ΔP = (1 + 2φ²)·(ρ/2)·V_in²`。
  - Barth：`K_b = 4·a·b/(D_e·D_cyc)`；`ΔP = K_b·(ρ/2)·V_in²`。
- **来源**：模型名即文献名（Lapple/Swift/Barth）；docstring 未写标准章节。
- **参数**（请求字段；几何尺寸单位 m）：`a`（切向入口高度，m）、`b`（入口宽度，m）、`D_e`（排气管/芯管直径，m）、`D_cyc`（旋风筒体直径，m）、`Q`（处理气体体积流量，m³/s）、`ρ`（气体密度，kg/m³）；公式符号：`V_in`（入口流速 Q/A_in，m/s）、`A_in`（入口截面积 a·b，m²）、`C_f`（Lapple 压降系数 16ab/D_e²，无量纲）、`φ`（Swift 直径比 D_e/D_cyc，无量纲）、`K_b`（Barth 系数 4ab/(D_e·D_cyc)，无量纲）、`ΔP`（旋流器压降，Pa）。
- **证据**：`sep_equip/cyclone_service.py:132-202`。

### 5.7 重力分离器 — `calc_gravity_separator`
- **入口**：`POST /api/v1/sep-equip/calculate`（device_type=GRAVITY/VANE/FIBER）。
- **公式**：终端沉降速度 `V_t = chedl_wrapper.v_terminal(D, ρ_p, ρ_f, μ)`；`Re_p = ρ_f·V_t·D/μ`；分区 Stokes `Re<0.1`、过渡 `<1000`、牛顿 `≥1000`；腔长 `L_chamber = H·V_h/V_t·eff`，eff：PLAIN 1.0、VANE 0.5、FIBER 0.3；`W = 0.5·H`。
- **参数**（请求字段）：`D`（液滴/颗粒直径，m）、`ρ_p`（颗粒密度，kg/m³）、`ρ_f`（连续相流体密度，kg/m³）、`μ`（流体动力黏度，Pa·s）、`V_h`（腔室水平气体流速，m/s）、`H`（腔室高度，m）；公式符号：`V_t`（终端沉降速度，m/s，由 `fluids.v_terminal` 算）、`Re_p`（颗粒雷诺数 ρ_f·V_t·D/μ，无量纲；<0.1 Stokes、<1000 过渡、≥1000 牛顿区）、`L_chamber`（所需腔长 H·V_h/V_t·eff，m）、`eff`（分离效率系数：PLAIN 1.0、VANE 0.5、FIBER 0.3，随设备类型查表）、`W`（腔室宽度 0.5·H，m）。
- **第三方**：`fluids==1.3.1` → `fluids.v_terminal(D, rhop, rho, mu, Method=None)`（经 `chedl_wrapper.py:147-165`）。
- **证据**：`sep_equip/gravity_separator_service.py:138-203`。

### 5.8 雾沫夹带器 — `calc_mist_eliminator`
- **入口**：`POST /api/v1/sep-equip/calculate`（device_type=MIST_ELIMINATOR）。
- **公式**：`A=πD²/4`；`V_g=Q/A`；K 限值：标准 0.107 m/s、高效 0.085 m/s（`_resolve_pad_params`，厚度 100/150 mm）；`ΔP_dry = 2.5·ρ·V_g²·thickness_m`；液量因子 `= 1 + 0.125·liquid_load`；`velocity_ok = V_g < K`。
- **参数**（请求字段）：`D`（分离器直径，m）、`Q`（气体体积流量，m³/s）、`pad_type`（丝网除雾器类型：标准/高效，决定 K 限值与厚度）、`liquid_load`（液体负荷，kg/(m²·s) 口径，无量纲修正用）；查表常量：`K`（最大允许气速，标准 0.107 m/s、高效 0.085 m/s）、`thickness_m`（丝网厚度，标准 100 mm、高效 150 mm）、`2.5` 与 `0.125`（干压降式与液量修正系数，代码常数，代码未注明标准出处）；公式符号：`A`（截面积 πD²/4，m²）、`V_g`（表观气速 Q/A，m/s）、`ΔP_dry`（干丝网压降 2.5·ρ·V_g²·thickness_m，Pa，其中 ρ 为气体密度）、液量因子（1+0.125·liquid_load）、`velocity_ok`（V_g < K 为合格）。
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
- **参数**（请求字段）：油/水/气质量或体积流量、油/水/气密度、操作压力与温度、直径/长度/封头、堰高 `weir` 与各液位设定、停留时间、段塞体积；公式符号：`Q`（各相体积流量，m³/s 或 m³/d 视式）、`H_ow`（油水界面高度/堰高，m）、`H_total`（总液位高度 H_ow·(ρ_w−ρ_g)/(ρ_w−ρ_oil)，m）、`rho_w`/`rho_oil`/`rho_g`（水/油/气密度，kg/m³）、`t_L`（液相停留时间 V_liq/Q_liq·1440，min，≥5）、`t_g`（气相停留时间 V_total/Q_gas·86400，s，≥10）、`V_max`（最大气速 0.05·√((ρ_oil−ρ_gas)/ρ_gas)，m/s）、`CSA_min`（气相最小截面积 Q_gas_s/V_max，m²）、`v`（接管流速 √(N/ρ)，m/s）、`N`（动量限值：入口 1000、气相出口 3750、液相出口按 1.0 m/s 上限控制）、`ID`（接管内径 √(4Q/(πv))，m）、`Vband_RT`/`Vband_Inst`（上游段/整容器体积带，m³）、`slug_pct`（段塞占比 slug·100/CV(NLL–LAH)，%）。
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
- **参数与来源**（`ReliefAreaInput` `:72-115`）：`relief_mass_flow_kgs`（泄放质量流量 W，kg/s，来自聚合结果 `psv_persist.py:464`）；`phase`（泄放相态：GAS/LIQUID/TWO_PHASE）；`P_back_pa`（背压，Pa）；`rho_L_kg_m3`（液相/液体密度，kg/m³）；`T_k`（泄放温度，K）；`M_kg_per_mol`（气体摩尔质量，kg/kmol，接口内转 ×1000 为 kg/mol 口径）；`Z`（气体压缩因子，无量纲）；`k_cp_ratio`（气体绝热指数 k=cp/cv，无量纲）；`omega`（API 520 两相 Omega 系数，无量纲）；`rho_g_kg_m3`（气相密度，kg/m³）；`P_relief_pa`（泄放绝对压力，Pa）；`P_set_pa`（整定压力，Pa）；`overpressure_pct`（允许超压百分数，%，HG 容器 10%、管道 25%，由 `compute_psv_calculate` 覆写）；`installation_type`（安装类型：容器/管道，决定 HG 液体 C0）；`discharge_coefficient`（流量系数 K_d/C_d，默认 0.95）；`gas_characteristic_X`（HG 气体特性系数 X，默认 520·√[k(2/(k+1))^((k+1)/(k-1))]）；`Kb`（背压修正系数）、`Ksh`（过热蒸汽修正）、`KN`（过热/湿度修正）、`Kp`（HG 液体压力修正）、`Kw`（HG 液体背压修正）、`Kv`（API 液体粘度修正，默认 0.975），均来自请求 `sizing_params`。公式符号：`P_relief`（泄放压力 101325+P_set·(1+overpressure_pct)，Pa）、`A`（所需泄放面积，m² 或 mm²，按标准而异）、`C`（API 520 气体特性系数 0.03948·√[k(2/(k+1))^((k+1)/(k-1))]）、`K_d`（有效泄放系数）、`K_c`（组合修正）、`K_b`（背压修正）、`P_1`（泄放压力/入口压力，Pa 或 MPa）、`T`（泄放温度，K）、`M`（摩尔质量）、`G_c`（GB/T 12241 临界质量通量）、`P_back`（背压，Pa）、`C0`（HG 流量系数，容器 0.65/管道 0.62）、`W_kg_h`（质量流量 kg/h）、`K_v`（API 液体粘度修正）、`ρ_L`/`ΔP`（液体密度与压差）、`A_TP`（两相所需面积）、`A_gas`（同工况气相面积）、`ω`（两相 Omega）、`ρ_g`/`ρ_l`（气/液密度）。默认：`R=8.314`（J/(mol·K)）。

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
- **参数**（请求字段）：`mass_flow_kgs`（泄放质量流量 W，kg/s）、`P_relieving_pa`（泄放绝对压力 P_o，Pa）、`P_backpressure_pa`（背压 P_a，Pa）、`v_inlet_m3_per_kg`（入口两相混合物比容 v_o，m³/kg）、`v_vapor_0_9Po_m3_per_kg`（0.9P_o 处蒸汽相比容 v_g，m³/kg）、`K_d`（有效泄放系数，默认 0.85）、`K_b`（背压修正，默认 1.0）、`K_c`（组合修正，默认 1.0）、`K_v`（粘度修正，默认 1.0）；公式符号：`ω`（两相 Omega 系数，无量纲，ω=9(v_g/v_o−1)，<0 报错）、`η_c`（临界压比 P_c/P_o，无量纲，解 ω 方程得，ω=0 取 0.5）、`P_c`（临界压力 η_c·P_o，Pa）、`η_a`（背压下压比 P_a/P_o）、`G`（质量通量，kg/(m²·s)；临界用 Eq C.18、亚临界用 Eq C.19）、`A_mm²`/`A_m²`（所需泄放面积，mm²/m²；277.8=1e6/3600 为单位换算常数）、`W_kg_h`（质量流量换算值 kg/h）。
- **证据**：`psv/two_point_omega.py:57-307`。

### 6.3 泄放工况聚合（`relief_aggregator_service.py`）
`calc_relief_aggregate`：取 **max `relief_mass_flow_kgs`** 为 `max_relief_mass_flow_kgs`，并取主导工况的 `relief_volume_flow_m3s` 与 `dominant_scenario`；**不做加和**。来源：API 521 7th §5.15.4。输入 `cases`（`ReliefCase`：scenario / W / Q / formula_ref），W/Q 不得为负，scenario 在 11 项 `BUILTIN_SCENARIOS`。证据 `psv/relief_aggregator_service.py:117-159`。
- **参数**：`cases`（泄放工况列表，每项 `ReliefCase`：`scenario` 情景名、`W` 质量流量 kg/s、`Q` 体积流量 m³/s、`formula_ref` 公式/标准引用，均来自请求）；输出符号：`max_relief_mass_flow_kgs`（各工况中最大的泄放质量流量，kg/s，不是求和）、`relief_volume_flow_m3s`（主导工况对应的体积流量，m³/s）、`dominant_scenario`（取得最大流量的主导情景名）。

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
- **参数**：`FireCaseInput`（`:35-67`）字段来自请求 `scenario_params`：`D_m`（容器直径，m）、`H_m`（容器长度/高度，m）、`liquid_level_fraction`（液位占容器高度比例，0–1）、`environment_factor_F`（环境因子 F，保温/排水等修正，无量纲）、`h_fg_j_per_kg`（泄放压力下汽化潜热，J/kg）、`vessel_type`（容器类型：立式/卧式/球罐）、`head_type`（封头型式：半球/椭圆/平盖）、`adequate_drainage_and_firefighting`（是否有排水和消防设施，决定系数 C 取 43200 或 70900）、`bottom_elevation_m`（底部距地面高度，m）、保温参数（保温层厚度 δ、热导率 λ、保温效率等）、`phase`（介质相态）、`rho_L_kg_m3`（液体密度，kg/m³）。公式符号：`Q_W`（外部火灾热输入，W；API 521 式 Q_W=C·A_w^0.82·F）、`C`（热输入系数：43200 有排水消防 / 70900 无，或 GB 式归并常数）、`A_w`（润湿面积，m²，按立式/卧式/球罐几何式算）、`F`（环境因子）、`W`（泄放质量流量，kg/s = Q/h_fg）、`Ws_kg_h`（GB/HG 式泄放量，kg/h）、`q_kJ_kg`（汽化潜热，kJ/kg）、`t_rel`（泄放温度，°C）、`λ`（保温层热导率）、`δ`（保温层厚度）、`0.82`（面积指数，固定常量）、`7.6 m`（API 521 润湿高度上限，常量）。

### 6.5 液体热膨胀（`other_cases_service.py`）
| 标准 | 表达式 | 来源 | 证据 |
|---|---|---|---|
| API 521 | `q_m3s = α_v·Φ/(1000·d·c)`；`W = q·ρ_L` | API 521 7th §4.4.12 Eq.2 | `:105-125` |
| HG/T 20570.2 | `Q_kJ_h=Φ·3.6`；`c_kJ=c/1000`；`V_m3h=α_v·Q_kJ_h/(ρ_L·c_kJ)`；`q=V/3600`；`W=q·ρ_L` | HG/T 20570.2-95 §7.0.1 | `:128-151` |
- **参数**（`ThermalExpansionInput` `:33-48`；来自请求 `scenario_params`/源流密度默认，`psv_persist.py:238-265`）：`alpha_v_per_c`（液体体积膨胀系数 α_v，1/°C）、`heat_input_w`（吸收的热量输入 Φ，W）、`specific_heat_j_per_kg_k`（液体比热容 c，J/(kg·K)，默认 4186.8）、`relative_density`（相对密度 d，缺省 ρ_L/1000）与 `rho_L_kg_m3`（液体密度 ρ_L，kg/m³，缺省 d×1000）至少提供一项。公式符号：`q_m3s`/`q`（体积膨胀流量，m³/s）、`Φ`（热输入，W 或 kJ/h）、`d`（相对密度）、`c`（比热，J/(kg·K) 或 kJ/(kg·K)）、`Q_kJ_h`（热输入换算 kJ/h，=Φ·3.6）、`V_m3h`（HG 式体积流量，m³/h）、`W`（泄放质量流量 q·ρ_L，kg/s）。分发 `calc_thermal_expansion_case` `:154-166`。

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
- **参数**：各输入 dataclass 字段来自请求 `scenario_params`；`_scenario_input` 用源流 `liquid_density`（液相密度，kg/m³）、`vapor_density`（气相密度，kg/m³）、`temp`（温度，K）、`vapor_mw`（气相分子量）、`vapor_z`（气相压缩因子）补默认（`psv_persist.py:228-265`；`R_GAS=8.314462618` J/(mol·K)）。公式符号：`W`（泄放质量流量，kg/s）、`max_normal_flow_kgs`（正常最大流量，kg/s）、`max_vapor_flow_kgs`/`normal_max_vapor_flow_kgs`（最大/正常最大气相流量，kg/s）、`vapor_inflow_kgs`（停泵后气相回流/倒流，kg/s）、`Q`（体积流量，m³/s）、`Cv`/`Cv1/Cv2`（控制阀流量系数，无量纲）、`P_h`（高压侧压力，psia 口径）、`G_g`（气体相对密度，空气=1）、`T`（温度，°R 或 K，按式）、`SG`（液体相对密度 ρ_L/1000）、`ΔP_MPa`（管段压差，MPa）、`ΔP`（P_high−P_low，MPa/Pa 视式）、`d`（管孔/破裂口直径，mm 或 m）、`A`（流通面积 π(d/1000)²/4，m²）、`r_crit`/`r`（临界压比与背压比，无量纲）、`G`（质量通量，kg/(m²·s)）、`Cd`（排放系数）、`W_max_kgh`/`W_relief`（最大通过能力与所需泄放量，kg/h / kg/s）、`Q_full_m3h`（控制阀全开流量，m³/h）、`h_fg`（汽化潜热，J/kg）、`Q_excess`（过量热输入，W）、`kinetics_relief_mass_flow_kgs`（动力学计算的泄放质量流量，kg/s）。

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
- **参数**（`Api2000ReliefInput`）：`tank_volume_m3`（罐容积，m³）、`wetted_area_m2`（润湿面积，m²，可覆盖几何计算）、`design_pressure_kpa`（设计压力，kPa）、`vacuum_pressure_kpa`（设计真空度，kPa）、`fire_heat_input_w`（火灾热输入，W，可覆盖 FIRE 式结果）、`vessel_geometry`（容器几何对象，用于算润湿面积）、`environment_factor`（环境因子 F，默认 1.0）、`scenario`（工况：FIRE/VACUUM/EMERGENCY/NORMAL）、`imperial_units`（英制输出）、`latent_heat_kj_kg`（汽化潜热，kJ/kg）、`relieving_temp_c`（泄放温度，°C）、`molecular_weight_g_mol`（气体摩尔质量，g/mol）。公式符号：`Q_W`（火灾/紧急热输入，W；43192·F·A^0.82 或 ×1.5）、`A_wetted`（润湿面积，m²）、`Q_m3h`（紧急通气量，m³/h，=Q_W×0.86）、`Q_air_Nm3_h`（空气当量通气量，Nm³/h）、`L_kJ_kg`（汽化潜热，kJ/kg）、`MW_g_mol`（分子量，g/mol）、`T_°C`（泄放温度，°C）、`0.86`（W 与 m³/h 的换算相关系数，常量）、`881.55`（空气当量换算常数，内部参考表 F24）。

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
- 参数（`Api2000NormalVentingInput` `:126-140`；`Api2000WettedAreaInput` `:269-278`）：容量、最大流入/流出 m³/h、闪点标志、可选 thermal 值；几何为 mm 的 `tank_type/diameter_mm/shell_length_mm/elevation_mm/head_type/base_exposed_pct`；`_FIRE_HEIGHT_MM=9140`。
- **参数释义**：`capacity`（储罐容量，m³）、`max_inflow_m3_h`/`max_outflow_m3_h`（最大流入/流出流量，m³/h，分别驱动吸气/呼气需求）、`flash_point`（闪点标志，判断是否需热呼吸）、可选 `thermal` 值（热呼吸量，m³/h）；几何字段（均为 mm 或枚举）：`tank_type`（储罐型式：立式/卧式）、`diameter_mm`（罐直径，mm）、`shell_length_mm`（筒体长度，mm）、`elevation_mm`（安装标高/离地高度，mm）、`head_type`（封头型式：椭圆/碟形/锥形等）、`base_exposed_pct`（底部暴露占比，%）；`_FIRE_HEIGHT_MM=9140`（API 2000 火灾暴露高度上限 9140 mm ≈ 30 ft 之常数）；`thermal_breathing_factor`（热呼吸放大系数，默认 1.0）。

### 6.9 呼吸阀选型（`breathing_valve_service.py`）
- `calc_breathing_valve_api2000`：`pressure_setting_pa = 0.9·P_design_pa`；`vacuum_setting_pa = 0.05·P_design_pa`；`required_in/out = flow×thermal_breathing_factor`；从尺寸能力表 `2/3/4/6/8/10/12`（吸气 250/600/1100/2500/4500/7000/10000，呼气 350/850/1500/3500/6000/9500/13500 m³/h）选同时覆盖需求的最小尺寸；超出选 12" 并 `capacity_sufficient=False`。来源 API 2000 7th §5.4（docstring）。证据 `:59-67,135-184`。
- `calc_breathing_valve_from_normal_venting`：调 024 正常/热呼吸，以 `total_normal_inbreathing/outbreathing_m3_h` 为需求，`thermal_breathing_factor=1.0`（避免双重放大）。证据 `:187-206`。
- **参数**：`P_design_pa`（储罐设计压力，Pa）、`flow`（所需通气流量，m³/h）、`thermal_breathing_factor`（热呼吸放大系数，无量纲，默认 1.0）；公式符号：`pressure_setting_pa`（呼吸阀正压设定 0.9·P_design_pa，Pa）、`vacuum_setting_pa`（负压（真空）设定 0.05·P_design_pa，Pa）、`required_in`/`required_out`（所需吸气/呼气能力，m³/h）；尺寸能力表中的规格 2/3/4/6/8/10/12 为阀门口径（英寸），吸气/呼气能力单位为 m³/h。

### 6.10 CDTP 与选型/规则（无公式或查表）
- **CDTP 修正**（`cdtp.py:23-75`）：`CDTP = set_pressure_pa − superimposed_ba_pa`；校验 `set_pressure>0`、`superimposed>=0`、`CDTP>0`。来源 SUP-P5-PSV-002 V1.14 §4.4；启用条件 `back_pressure_type=="SUPERIMPOSED" and superimposed_pressure_pa>0`（`valve_validation.py:218-223`）。
- **API 526 孔口选型**（`orifice_service.py:148-202`）：遍历表 D~T（in² 表值 `:60-75`，`1 in²=0.00064516 m²`），选面积 ≥ 所需的最小孔口；`oversize_ratio=actual/required`；`>1.05` 生成 `oversize_warning`（不阻断）；超过 T 抛错。`formula_ref = API_526 / 7th / Table 1 / Table 2`。
- **孔口-法兰映射**（`orifice_flange.py`）：API 526 常量（`:42-90`）；`size_to_meter` 英寸→米 `×0.0254`；`get_candidate_orifices` 反向映射+高压档过滤（`:166-208`）；高温低分子量限制 `T>177°C 且 MW<10`（`:268-293`，API 520 §5.3.4）；法兰等级-孔口约束矩阵未填（None，仅 Warning）。
- **背压修正 Kb**（`kb_service.py:160-207`）：4 阶段——`SPRING_LOADED+bp_pct<=0→(1.0,"none")`；指定品牌且 `_KB_DATA`（LESER/Consolidated/Anderson_Greenwood 合成表，10/16/21% 点）线性插值；mixed 品牌 `mfr1+mfr2` 各插值算术平均；回退保守曲线 10%→1.00、16%→0.93、21%→0.87（`api520_fig30`）；`PILOT_OPERATED` 走保守回退并标 `en4126`；`_interpolate_kb` 超端点钳位（`:73-100`）。来源 SUP-P5-PSV-002 V1.14 §4.3；数据为 `SYNTHETIC_TEST_DATA`（待工艺工程师替换）。`SUPERIMPOSED` 的 `bp_for_kb` 置 0 后查 Kb（`valve_validation.py:226-235`）。
- **规则校验**（无公式）：`bellows_compat.py`（6 材料×ASTM+禁用子串；材料手册/NACE MR0175/API 571）；`valve_selection_rules.py`（HG/T 20570.2 资料 3.1–3.8 阈值 `set_pressure>3MPa`、`T>235°C`、`back_pressure_pct>10%`）；`valve_validation.py:82-329`（G7–G25 校验）。
- **参数/符号**：`set_pressure_pa`（整定压力，Pa）、`superimposed_ba_pa`（叠加背压，Pa）、`CDTP`（冷态试验/设定压差，=整定压力−叠加背压，Pa）、`back_pressure_type`（背压类型：ATMOSPHERIC/SUPERIMPOSED）、`superimposed_pressure_pa`（叠加压力，Pa）、`bp_pct`/`back_pressure_pct`（背压占整定压力百分比，%）、`Kb`（背压修正系数，无量纲）、`oversize_ratio`（所选孔口面积/所需面积，无量纲，>1.05 告警）、`T`（温度，°C）、`MW`（分子量）、`mfr`（阀品牌，用于 Kb 查表）。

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
   - **参数**：`FireReliefInput`（`:39-78`）来自请求：`P_design_kpag`（设计表压，kPa(g)）、`P_op`（操作压力）、`T_op`（操作温度，°C）、`overpressure_pct`（允许超压，%，∈[0,21]）、`insulation_factor`（保温系数/保温因子，∈[0,1]）、`compressibility`（压缩因子 Z，∈(0,1]）、`k`（绝热指数，∈(0.1,2]）、`level`/`tan_line`/`centerline`/`top`/`tt`/`od`/`wall`/`shell_wall_thickness_mm`（液位/切线/中心线/顶部/壁厚/外径等几何，mm）、`d`（直径，mm）、`L_kJ_kg`（汽化潜热，kJ/kg）、`C`（流量特性系数，API/AS 不同）、`Kd`（泄放系数）、`Kb`（背压修正）、`Z`/`MW`（压缩因子/分子量）、`F`（环境因子）。管破裂与阀失效部分符号：`P_high_op`/`P_high_design`/`P_low_design`/`P_back_kpaa`（高压操作/设计压力、低压设计压力、背压，kPa(a)）、`P_low_relief`（低压侧泄放压力）、`r_crit`（临界压比）、`P_crit`（临界流压力）、`inner_d`/`CSA`（内径与截面积）、`wl`/`wv`（液/气泄放量，kg/h）、`ΔP`（压差）、`ρ_L`/`ρ_g`（液/气密度）、`Y`（膨胀/保压泄放因子，随 T 或 P 敏感两式）、`x100`/`x101`（闪蒸两相分配系数）、`W_liq`/`W_vap`（液/气相泄放量）、`GPM`（加仑/分）、`A_in²`（泄放面积，in²）、`SG`（相对密度）、`Cv`/`Cf`（控制阀 Cv 与临界流系数 Cf）、`P1_bara`/`P2_bara`（阀前/阀后绝压，bara）、`Y_corr`（膨胀因子修正值）、`threshold`（液体临界压差阈值，bara）、`Pv`/`Pc`（饱和蒸气压/临界压力）。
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
- **参数**：`MAWP`（最大允许工作压力，与 `pressure_factor` 同单位）、`pressure_factor`（整定压力系数，TUBE_RUPTURE 1.05–1.30，CONTROL_VALVE_FAILURE 按失效类型 Air 1.10/Signal 1.20/Power 1.15，供 `set_p=pressure_factor·MAWP`）、`capacity_basis`（容量取值基准：`relief_sizing`/`fire_case`/`max`）、`tube_rupture_mass_kg_s`（管破裂泄放量，kg/s；控制阀失效容量取其 0.5 倍）、`coeff`/`fire_case_coefficient`（火灾热输入系数：API 521 默认 43192、AS 1210 72000、Jet fire 110000）、`F`（环境因子）、`A`（润湿面积，m²）、`exp`（面积指数，默认 0.82）、`ΔH_vap`（汽化潜热，kJ/kg，默认 2260，XLS 口径 208）、`L_kJ_kg`（潜热，kJ/kg）、`Q_W`/`Q`（火灾热输入，W）、`capacity`（所需泄放质量流量，kg/s）、`m`（质量流量）、`m'`/`m'_p`（保压泄放修正流量与初始流量）、`Y_p`/`Y_t`（压力敏感/温度敏感保压泄放常数）、`C_w`（材料比热/壁厚修正系数）、`t_m`（壁厚，mm）、`T_o`/`T_r`（操作/泄放温度，R 或 K 口径）、`set_p`（整定压力）。
- TUBE_RUPTURE：`set_p=pressure_factor·MAWP`（factor 1.05~1.30），capacity=输入管破裂流量；CONTROL_VALVE_FAILURE：factor AIR 1.10/SIGNAL 1.20/POWER 1.15，`capacity=tube_rupture_mass_kg_s·0.5`；FIRE_CASE：`Q_W=coeff·F·A^exp`（默认 0.82），`capacity=Q/(ΔH_vap·1000)`（`:43-47,247-267`）。
- 系数：API_521→CONFIG `FIRE_COEFF_DEFAULT`（fallback 43192）；AS_1210→7.2e4；Jet fire→110000；用户显式 `fire_case_coefficient != 43192` 时优先用户值（`:149-172,242-245`）。ΔH_vap 默认 2260 kJ/kg；`use_xls_convention=True` 取 CONFIG `XLS_CONVENTION_208`（208 kJ/kg），表不可用回落 2260（`:129-146,233-237`）。
- path (b) 气/汽 `m'=m·Y_p+m'_p`，`Y_p=10000/(C_w·t_m·T_o)`；Jet fire `m'=m·Y_t+m'_p`，`Y_t=110000/(C_w·t_m·T_r)`；既有 path (a)/API 521：`Q=(43192 API 或 7.2e4 AS)·F·A^0.82`，`m=Q/(L_kJ/kg·1000)`（`:363-417,507-515`）。
- 组合入口 `calc_as1210_overpressure` 按 `capacity_basis`：`relief_sizing`/`fire_case`/`max`；imperial `psig=set_p·0.1450377`、`lb/s=capacity·2.20462`（`:60-62,269-274,540-568`）。
- **参数**：`set_p`（整定压力，pressure_factor·MAWP）、`capacity`（泄放质量流量，kg/s，按 `capacity_basis` 取 relief_sizing/fire_case/max）、`fire_case_coefficient`（用户显式火灾系数，区别于默认 43192 时优先）、`pressure_factor`（压力系数）、`imperial`（是否输出英制，psig / lb/s）。

### 6.13 PSV 进出口管线压降（`line_pressure_drop.py`）
- 复用 `app.services.pipe.pressure_drop_service.calc_pressure_drop`（本模块构造 `PipeSegment`）。
- 入口上游 `P1_in = 101325 + set_pressure·(1+overpressure_pct)`；出口 `P1_out = 101325 + superimposed + set_pressure·max(back_pressure_pct,0)/100`；流量缺省 `W/ρ`；`dp_pct_of_set = dp_total/set_pressure×100`；阈值：入口 ≤3%，出口 SPRING_LOADED ≤10% / BALANCED_BELLOWS ≤50%（`:31-35,153-171`）；两相流返回 WARNING（`:157-161`）。理想气体密度兜底 `ρ=P·M/1000/(Z·8.314·T_K)`（`:57-72`）；物性兜底：液体 `ρ=1000,μ=1e-3`；两相 `ρ=500,μ=1e-4`；气体 `μ=1e-5`（`:75-100`）；默认入口管长/局部阻力 5 m/0.5、出口 10 m/1.5、粗糙度 4.6e-5 m（`:28-46`）。来源注释 API 520（`:284`）。
- **参数**：`P1_in`（入口侧计算压力 101325+set_pressure·(1+overpressure_pct)，Pa）、`P1_out`（出口侧计算压力 101325+superimposed+set_pressure·max(back_pressure_pct,0)/100，Pa）、`set_pressure`（整定压力，Pa）、`overpressure_pct`（超压，%）、`superimposed`（叠加背压，Pa）、`back_pressure_pct`（背压百分比，%）、`W`（泄放质量流量，kg/s）、`ρ`（流体密度，kg/m³；缺省时按理想气体 `ρ=P·M/1000/(Z·8.314·T_K)` 兜底，M 为分子量 kg/kmol、T_K 为绝对温度 K）、`dp_total`（管线总压降，Pa，由 `calc_pressure_drop` 算得）、`dp_pct_of_set`（压降占整定压力百分比，%）、`local_resistance`（局部阻力系数）、`roughness`（粗糙度，默认 4.6e-5 m）；判定阈值：入口 ≤3%，出口弹簧载荷式 SPRING_LOADED ≤10%、平衡波纹管式 BALANCED_BELLOWS ≤50%。
- 证据：`psv/line_pressure_drop.py:28-291`。

---

## 7. 火炬（flare）

### 7.1 火炬头马赫数/质量通量（`flare_tip.py`）
- **入口**：`calc_flare_tip(FlareTipInput)`（`POST /flare/tip` 默认模式）。
- **作用**：按目标马赫数算火炬头流速、实际马赫数、质量通量。
- **公式**（`_R_UNIVERSAL=8314.462618 J/(kmol·K)`，CODATA 2018）：`rho = P·MW/(R·T)`；`a = √(k·R·T/MW)`；`A=π·D²/4`；`v = M_target·a`；`M_actual = v/a`；`G = rho·v`。
- **来源**：API 521 7th Ed. §5.15.6（`formula_ref="API_521_§5.15.6"`）。
- **参数**：`D`（火炬头直径 header_diameter_m，m）、`MW`（气体分子量 mw_kg_kmol，kg/kmol）、`T`（火炬头温度 tip_temperature_k，K）、`P`（火炬头压力 tip_pressure_pa，Pa）、`k`（比热比 specific_heat_ratio，>1，无量纲）、`M_target`（目标马赫数 target_mach，默认 0.2，范围 0.05–1.0）；公式符号：`rho`（气体密度 P·MW/(R·T)，kg/m³）、`R`（通用气体常数 8314.462618 J/(kmol·K)，常量）、`a`（当地声速 √(kRT/MW)，m/s）、`A`（火炬头截面积 πD²/4，m²）、`v`（按目标马赫数得到的设计流速 M_target·a，m/s）、`M_actual`（实际马赫数 v/a，无量纲）、`G`（质量通量 rho·v，kg/(m²·s)）。
- **第三方**：无。
- **证据**：`flare/flare_tip.py:25,142-157`。

### 7.2 火炬总管管径（`header_sizing.py`）
- **入口**：`calc_header_sizing(HeaderSizingInput)`（`POST /flare/header-sizing` 默认模式）。
- **公式**（`_R=8314.462618`）：`rho = P·MW/(R·T)`；`a=√(k·R·T/MW)`；`A = W/(M_target·rho·a)`；`D=√(4A/π)`；`M_actual = W/(A·rho·a)`；`v=M_actual·a`；`G=W/A`。
- **来源**：API 521 7th Ed. §5.15.4（`formula_ref="API_521_§5.15.4"`）。
- **参数**：`W`（火炬总管泄放质量流量 relief_mass_flow_kgs，kg/s，源于 `aggregate_flare_load`）、`T`（平均温度 avg_temperature_k，K）、`P`（平均压力 avg_pressure_pa，Pa）、`MW`（气体分子量，kg/kmol）、`k`（比热比，无量纲）、`M_target`（目标马赫数，默认 0.5，无量纲）；公式符号：`rho`（气体密度 P·MW/(R·T)，kg/m³）、`R`（通用气体常数 8314.462618 J/(kmol·K)）、`a`（声速 √(kRT/MW)，m/s）、`A`（所需流通截面积 W/(M_target·rho·a)，m²）、`D`（总管内径 √(4A/π)，m）、`M_actual`（实际马赫数 W/(A·rho·a)，无量纲）、`v`（实际流速 M_actual·a，m/s）、`G`（质量通量 W/A，kg/(m²·s)）。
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
- **参数**：`D_in`（管内径，in）、`roughness`/`ε`（管壁绝对粗糙度，in）、`L`（管段长度，ft）、`q_mmscfd`（标况体积流量，MMscf/d）、`P`/`p1`（管段绝对压力，kPa / psia）、`MW`（气体分子量，lb/lbmol 口径）、`T`/`t_f`（气体温度，°C / °F）、`μ_cp`（动力黏度，cP）、`k`（比热比）、`pressure_mode`（已知压力取入口 `subtract_from_inlet` 默认，或取出口 `add_to_outlet`）；公式符号：`p_psia`（压力，psia）、`t_f`（温度，°F）、`t1=t_f+460`（绝对温度，°R）、`d1/d2/d3/a4..a8`（Z 因子多项式与 Newton 迭代中间量，Z 为压缩因子，无量纲）、`Re`（雷诺数）、`f`（Churchill 摩阻系数，无量纲）、`a`/`b`（Churchill 中间量）、`v_st`（标准状态比容，ft³/lbmol 口径）、`w`（质量流量，lb/h）、`c`（声速，ft/s 口径）、`v`（气体比容，ft³/lb）、`A_ft2`（管截面积，ft²）、`s`（质量通量，lb/(ft²·s)，与声速 c 比较判超音速）、`Δp_psi`（分段压降，psi，步长按 Δp∈[1%,2%]·p1 自动增缩）。
- **证据**：`flare/header_exact.py:20,68-108,111-221`。

### 7.4 分液罐 K 值法 + 水封（`kod_sizing.py`）
- **入口**：`calc_kod(KodInput)`、`calc_water_seal(WaterSealInput)`、`calc_kod_sizing`（`POST /flare/kod-sizing` 默认模式）。
- **公式**：`u_perm = K·√((ρ_L−ρ_V)/ρ_V)`；`A=W/(ρ_V·u_perm)`；`D=√(4A/π)`；`u_act=W/(ρ_V·A)`；`limit_ratio=u_act/u_perm`。水封 `Δp=(P_header+P_surge)−P_seal_pot`；`h_seal=Δp/(ρ_water·g)`；`h_design=h_seal·safety_factor`。
- **来源**：API 521 7th Ed. §5.15.3（K 法）与 §5.15.5（水封）。
- **参数**：`K`（Souders-Brown 分离常数，m/s，默认 0.3，请求字段）、`ρ_L`（液相密度，kg/m³）、`ρ_V`（气相密度，kg/m³）、`W`（气体质量流量，kg/s）、`g`（重力加速度，9.81 m/s²，常量）、`ρ_water`（水密度，1000 kg/m³，常量）、`safety_factor`（水封高度安全系数，默认 1.5，API 521 推荐 1.25–2.0）、`P_header`（火炬总管压力，Pa）、`P_surge`（浪涌/波动压力，Pa，默认 0）、`P_seal_pot`（水封罐液位对应的静压/设计压力，Pa）；公式符号：`u_perm`（允许气速 K·√((ρ_L−ρ_V)/ρ_V)，m/s）、`A`（所需截面积 W/(ρ_V·u_perm)，m²）、`D`（分液罐直径 √(4A/π)，m）、`u_act`（实际气速 W/(ρ_V·A)，m/s）、`limit_ratio`（实际气速/允许气速，无量纲）、`Δp`（水封需平衡的压差，Pa）、`h_seal`（计算水封高度 Δp/(ρ_water·g)，m）、`h_design`（设计水封高度 h_seal·safety_factor，m）。
- **证据**：`flare/kod_sizing.py:21-24,160-272`。

### 7.5 卧式分液罐精确尺寸（`kod_exact.py`）
- **入口**：`calc_kod_exact(KodExactInput)`（`POST /flare/kod-sizing` `calculation_mode="exact"`）。
- **公式**：`q_l=m_l/(ρ_l·3600)`；`q_v=m_v/(ρ_v·3600)`；`d=micron·1e-6`；`C_Re²=0.13e8·ρ_v·d³·(ρ_l−ρ_v)/μ_v_cp²`；沉降速度 `u_c=1.15·√(g·d·(ρ_l−ρ_v)/(ρ_v·C_D))`（默认 `C_D=1.3,g=9.8`）；`A_req=q_v/u_c`；`D_min=√(4A_req/π)`；`V_liq=q_l·holdup_min·60+V_slops`；`L_gas=max(D_min,1.0)`；`L_min=(V_liq−π·D_min³/24)·4/(π·D_min²)+L_gas`。给定 D、L 后：`A_tot=πD²/4`；`A_slops=V_slops/L`；`A_liq=q_l·holdup·60/L`；`A_gas=A_tot−(A_slops+A_liq)`；圆弓面积二分 200 次反解 `h_liq`；`h_gas=D−h_liq`；`t_drop=h_gas/u_c`；`u_v=q_v/(n_pass·A_gas)`；`L_min_drop=u_v·t_drop·n_pass`；`L/D`。
- **来源**：内部参考计算表 Rev.1（代码未注明公开标准）。
- **参数**（除注明默认外均请求字段）：`m_l`（液相质量流量，kg/h）、`m_v`（气相质量流量，kg/h）、`ρ_l`（液相密度，kg/m³）、`ρ_v`（气相密度，kg/m³）、`μ_v_cp`（气相黏度，cP）、`micron`（需分离液滴直径，μm）、`n_pass`（气相流程数，默认 `vapor_passes=1`）、`V_slops`（污液/残液体积 slops_volume_m3，m³，默认 0）、`holdup_min`/`liquid_holdup_min`（液体停留时间，min，默认 30）、`D`/`L`（给定罐直径与长度，m）、`C_D`（液滴阻力系数，默认 1.3）、`g`（重力加速度，默认 9.8 m/s²）；公式符号：`q_l`/`q_v`（液/气体积流量，m³/s）、`d`（液滴直径，m，=μm×1e-6）、`C_Re²`（液滴雷诺数平方，无量纲）、`u_c`（液滴终端沉降速度 1.15·√(g·d(ρ_l−ρ_v)/(ρ_v·C_D))，m/s）、`A_req`（气相所需截面积 q_v/u_c，m²）、`D_min`（最小直径，m）、`V_liq`（所需液相体积 q_l·holdup·60+V_slops，m³）、`L_gas`（气相段长度，m，至少 1.0 m）、`L_min`（最小总长度，m）、`A_tot`/`A_slops`/`A_liq`/`A_gas`（总截面/污液段/液位段/气相截面积，m²）、`h_liq`/`h_gas`（液位/气相高度，m）、`t_drop`（液滴沉降时间 h_gas/u_c，s）、`u_v`（气相流速 q_v/(n_pass·A_gas)，m/s）、`L_min_drop`（按沉降校核的最小长度，m）、`L/D`（长径比）。
- **证据**：`flare/kod_exact.py:15,60-82,107-166`。

### 7.6 简化火炬高度 + 辐射校核（`stack_design.py`）
- **入口**：`calc_stack_height`、`calc_radiation_check`、`calc_stack_design`（`POST /flare/stack-design` 默认模式）。
- **公式**：浮力抬升 `= 1.5·√(Q_total_mw)`；`H_eff=h_min+浮力抬升·dispersion_factor`；`H_stack=max(h_min,H_eff)`；`h_flame=flame_height_m`（缺省 `0.5·H_stack`）；`z_center=H+h_flame·cos(tilt)/2`；`r_slant=√(R²+z_center²)`；`q_w=Q_rad·1e6·cos(tilt)/(4π·r_slant²)`；`q_kWm2=q_w/1000`。
- **来源**：API 521 7th §7.4.2.2（`API_521_§7.4.2.2`）；§7.4.2.3+BEDD（`API_521_§7.4.2.3+BEDD`，BEDD 限值说明引 GB 50489 / API 521）。
- **参数**：`q`（热辐射允许限值：工艺管线 4.73、人员 6.31、应急 12.6 kW/m²，请求字段）、稳定度系数 A=1.5、B=1.3、C=1.15、D=1.0、E=0.85、F=0.7（按大气稳定度选，默认 D）、`h_min`（最小火炬高度，默认 10 m）、`dispersion_factor`（扩散/抬升修正系数，请求字段）、`Q_total_mw`（总放热负荷，MW，请求字段）、`flame_height_m`（火焰高度，m，缺省 0.5·H_stack）、`flame_height_frac`（火焰高度系数，默认 0.5）、`fraction_rad`（辐射热分数，默认 0.20）、`Q_rad`（辐射放热负荷，MW）、`tilt`（火焰倾角，°）、`H`（火炬筒高度，m）、`R`（接收点水平距离，m）、`wind_speed`（风速，仅校验未入式）；公式符号：浮力抬升（=1.5·√Q_total_mw，m）、`H_eff`（有效高度 h_min+浮力抬升·dispersion_factor，m）、`H_stack`（取 max(h_min,H_eff) 的火炬筒高度，m）、`h_flame`（火焰长度，m）、`z_center`（火焰中心标高 H+h_flame·cos(tilt)/2，m）、`r_slant`（接收点到火焰中心的斜距 √(R²+z_center²)，m）、`q_w`（到达接收点的热辐射通量 Q_rad·1e6·cos(tilt)/(4π·r_slant²)，W/m²）、`q_kWm2`（换算为 kW/m²，与限值 q 比较）。
- **证据**：`flare/stack_design.py:29-36,171-286`。

### 7.7 精确火炬高度（`stack_radiation.py`）
- **入口**：`calc_flare_stack_exact`、`calc_flare_tip_exact`（stack-design/tip 端点 `calculation_mode="exact"`）。
- **作用**：内部参考表（API 521 Chart C-2A/C-3B 拟合 UDF）算火焰中心、允许热辐射距离与所需高度/火炬头直径。
- **公式**：`w = 101.325/(8.3144·288.15)·MW·Q_sm3h`（kg/h）；`HVN_kg=HVN_MJ_sm3·(8.314·288.0)/(101.3·MW)`；`D_j=√(0.1161·(w/3600)/(P_kPa·Mach)·√(T_j/(k·MW)))`；`u_sonic=91.2·√(k·T_j/MW)`；`u_j=u_sonic·Mach`；`u_∞=wind_kmh/3.6`；`CL'=LEL/100·(u_j/u_∞)·(MW/28.966)`；`D_jr=D_j·(u_j/u_∞)·√(288.0·MW/T_j)`；`Q_kW=(w/3600)·HVN_kg·1000`；`X_c=_chart_x(D_jr,CL')`、`Y_c=_chart_y(...)`（查图拟合分段对数多项式，返回 m）；每工况 `k_net=k_allow−q_solar`；`R=√(τ·F·Q_kW/(4π·k_net))`；给定水平距离 `r` 则 `Δ=r−X_c`；`H=√(max(0,R²−Δ²))−Y_c`，取各工况最大 H。
- **来源**：`API RP 521 4th Ed. Para C.3` / 内部参考计算表。
- **参数**：`T_j`（火炬气喷出温度，K，=flowing_temp_c+273）、`MW`（气体分子量，kg/kmol）、`k`（比热比）、`Mach`（设计马赫数）、`P_kPa`（火炬头压力，kPa）、`Q_sm3h`（标况排放流量，sm³/h）、`LEL`（可燃下限，vol%）、`wind_kmh`（风速，km/h）、`HVN_MJ_sm3`（体积净热值，MJ/sm³）、`flowing_temp_c`（流动温度，°C）；各工况 `τ`（大气透射率，无量纲）、`F`（辐射系数/辐射分数，无量纲）、`q_solar`（太阳辐射，kW/m²）、`k_allow`（允许热辐射强度，kW/m²）来自请求；`r`（给定接收点水平距离，m）；公式符号：`w`（质量流量 101.325/(8.3144·288.15)·MW·Q_sm3h，kg/h）、`HVN_kg`（质量净热值 HVN_MJ_sm3×(8.314×288.0)/(101.3·MW)，MJ/kg）、`D_j`（火炬头直径 √(0.1161·(w/3600)/(P_kPa·Mach)·√(T_j/(k·MW)))，m）、`u_sonic`（声速 91.2·√(k·T_j/MW)，m/s）、`u_j`（喷出速度 u_sonic·Mach，m/s）、`u_∞`（环境风速 wind_kmh/3.6，m/s）、`CL'`（无量纲浓度下限 LEL/100·(u_j/u_∞)·(MW/28.966)，无量纲）、`D_jr`（有效/稀释火炬头直径 D_j·(u_j/u_∞)·√(288.0·MW/T_j)，m）、`Q_kW`（放热功率 (w/3600)·HVN_kg·1000，kW）、`X_c`/`Y_c`（查 API 521 Chart C-2A/C-3B 拟合得到的火焰中心相对接收点水平/垂直偏移，m）、`k_net`（净允许辐射强度 k_allow−q_solar，kW/m²）、`R`（允许热辐射距离 √(τ·F·Q_kW/(4π·k_net))，m）、`Δ`（水平差 r−X_c，m）、`H`（所需火炬高度 √(max(0,R²−Δ²))−Y_c，m，各工况取最大）。
- **证据**：`flare/stack_radiation.py:20,80-140,143-292`。

### 7.8 高斯扩散 + 热辐射（`dispersion_service.py`）
- **入口**：`calc_dispersion(DispersionInput)`（`POST /flare/dispersion` 默认）；`calc_exact_dispersion(ExactDispersionInput)`（同端点 exact）。
- **公式（默认）**：Briggs `σ_y(x)=a_y·x·√(1/(1+b_y·x))`，`σ_z` 同式（A–F 表，可由 DB `compound_pasquill_sigma` 覆盖）；`Q_mol/s = m(kg/s)/MW·1000`；`C = Q_mol/(π·σ_y·σ_z·u)·exp(−H²/(2σ_z²))`；`Q_comb_W = m·50·1e6`（`_HEAT_OF_COMBUSTION_MJ_PER_KG=50`）；`q(r)=Q_comb_W/(4π·r²)/1000` kW/m²；`r_injury=√(Q_comb_W/(4π·4.7·1000))`、`r_lethality` 同式用 12.6 kW/m²（阈值可被 DB `compound_api521_thresholds` 覆盖）。
- **公式（精确，API 931 Ch.6 / 内部参考计算表 Rev.1）**：`ρ_air=0.1·P_mbar·28.96/(8.3144·T_a)`；`ρ_gas=0.1·P_mbar·MW/(8.3144·T_s)`；`v_exit=m/(ρ_gas·πD²/4)`；`Δh_plume=(v_exit·D/u)·(1.5+2.68·(0.001·P_mbar)·D·(T_s−T_a)/T_s)`；`h_eff=H+Δh`；`C(x,y,z)=q·(1/(2πσ_yσ_z u))·exp(−y²/(2σ_y²))·[exp(−(z−h_eff)²/(2σ_z²))+exp(−(z+h_eff)²/(2σ_z²))]`；地面 `=q/(2πσ_yσ_z u)·2·exp(−h_eff²/(2σ_z²))`；`C_max=2q/(e·π·u·h_eff²)·(σ_z/σ_y)`；σ_y/σ_z 用 `_SIGMA_Y_TABLE/_SIGMA_Z_TABLE` 分段幂律/对数二次表。
- **来源**：默认 API 521 §5.15 / Briggs 1973（点源高斯，含地面反射）；API 521 §5.15 Table 5-15；精确 `API 931 Ch.6`（内部参考表 Rev.1）。
- **参数**：释放速率 `m`（kg/s）、`MW`（分子量）、`u`（环境风速，m/s）、大气稳定度（Pasquill A–F，决定 σ_y/σ_z 系数）、`H`（释放高度，m）、`T_a`（环境温度，K）、`T_s`（排放/烟羽温度，K）、`D`（烟囱/释放口直径，m）、`P_mbar`（环境压力，mbar）、接收点 `x`/`y`/`z`（下风向距离/横向/高度，m）等（请求字段；默认版与 exact 版字段名不同）；公式符号（默认）：`σ_y`/`σ_z`（大气扩散标准差，m；Briggs a_y/b_y 参数表）、`Q_mol`（摩尔释放速率 m/MW·1000，mol/s）、`C`（地面浓度，mol/m³ 或 ppm 口径）、`Q_comb_W`（燃烧放热功率 m·50·1e6，W，50 为 `_HEAT_OF_COMBUSTION_MJ_PER_KG` 常量）、`q(r)`（距离 r 处热辐射，kW/m²）、`r_injury`/`r_lethality`（达到 4.7 / 12.6 kW/m² 阈值的距离，m）。精确版：`ρ_air`/`ρ_gas`（环境空气/排放气体密度，kg/m³）、`v_exit`（出口流速，m/s）、`Δh_plume`（烟羽抬升高度，m）、`h_eff`（有效释放高度 H+Δh，m）、`C(x,y,z)`（三维浓度分布，含地面反射双项）、`C_max`（轴线地面最大浓度）。
- **证据**：`flare/dispersion_service.py:30-62,112-325`。

### 7.9 火炬噪声（`noise_service.py`）
- **入口**：`calc_flare_noise(FlareNoiseInput)`（`POST /flare/noise` 默认）；`calc_exact_flare_noise(ExactFlareNoiseInput)`（exact）。
- **公式（默认）**：`L_w = 145 + 10·log10(Q_kW/10)`；`L_p = L_w − 20·log10(r) − A(r)·r/1000 + D`（A 默认 1.5 dB/km，可 DB 覆盖；D 指向性默认 3 dB）；`L_eq = L_p + 10·log10(T_min·N/1440)`。
- **公式（精确，内部参考表）**：`Q_kW = Q_btu/h/3412`；声功率 `W_ac=1000·Q_kW·η`（η 默认 1e-6）；`PWL_total=10·log10(W_ac/1e-12)`；频带偏移 <500 Hz `−n_oct·8.5`，>500 Hz `−log2(f/500)·2.8`，500 Hz 0；`PWL_500=PWL_total−10·log10(Σ10^(offset/10))`；`r=hypot(H_ft,R_ft)`；`atten=20·log10(r)+0.5`；每带 `SPL=PWL−atten`，`SPLA=SPL+A_weight`；总 `SPLA=10·log10(Σ10^(SPLA/10))`；频带 31.5…16000 Hz（10 带）、A 计权 `(−39,−26,−16,−9,−3,0,1,1,−1,−6.6)`。
- **来源**：API 521 §6.4（10 MW 参考 145 dB(A)）、ISO 9613-2、ISO 1996 Leq,24h；精确计算按内部参考表（Flare Noise Prediction）。
- **参数**：`Q_MW`（放热负荷，MW）、`r`（接收点到火炬的距离，m）、`event_duration_min`（单次排放持续时间，默认 1 min）、`n_events`（每日事件次数，默认 1）；精确版：`MMscfd`（标况流量，MMscf/d）或 `lb/h`（质量流量，lb/h）、`LHV`（低热值）、`H_ft`（火炬高度，ft）、`R_ft`（水平距离，ft）、`thermoacoustic_efficiency`（热声效率 η，默认 1e-6）、`freq falloff`（频率衰减参数）；公式符号：`L_w`（声功率级 145+10·log10(Q_kW/10)，dB）、`L_p`（接收点声压级 L_w−20log10(r)−A(r)·r/1000+D，dB）、`A(r)`（大气吸收衰减系数，默认 1.5 dB/km）、`D`（指向性修正，默认 3 dB）、`L_eq`（按事件持续时间与次数折算的等效声级，dB）、`Q_kW`（放热功率，kW，精确版 Q_btu/h/3412）、`W_ac`（声功率 W，1000·Q_kW·η）、`PWL_total`（总声功率级 10·log10(W_ac/1e-12)，dB）、`PWL_500`（500 Hz 基准声功率级）、`offset`/`n_oct`（频带相对 500 Hz 的偏移与倍频程数）、`SPL`（各频带声压级）、`SPLA`（A 计权声压级）、`A_weight`（各频带 A 计权修正值）、`atten`（距离衰减 20log10(r)+0.5，dB）。
- **证据**：`flare/noise_service.py:78-128,140-141,171-218`。

### 7.10 聚合与自动填充（无独立公式）
- `relief_aggregator.aggregate_flare_load`：纯 DB 聚合——对每个 `selected_psv_id` 取 `required_relief_area` 最大工况为 dominant，再按情景求和（`flare/relief_aggregator.py:1-215`）。
- `auto_fill.build_flare_auto_fill`：输入建议/单位换算（m/s→km/h ×3.6；W/m²→kW/m² ÷1000；flow×24→sm³/d；粘度→cP ×1000；压力→kPa abs；LHV/MW 调 `CommonService.calculate_gas_heating_value`，LEL 调 `CommonService.safety_data`；混合 LEL 用 Le Chatelier：`1/LEL_mix=Σ(x_i/LEL_i)`，代码 `denom += frac/lel; mixed = 1/(denom/covered)`）（`flare/auto_fill.py:103-105,251-268`）。
- **参数（7.10）**：`selected_psv_id`（选中的 PSV ID）、`required_relief_area`（所需泄放面积，m²，取最大工况作 dominant）、情景汇总字段；混合 LEL 公式符号：`LEL_mix`（混合气可燃下限，vol%）、`x_i`/`frac`（第 i 组分摩尔分数）、`LEL_i`（第 i 组分可燃下限，vol%）、`denom`（Σx_i/LEL_i，Le Chatelier 累加项）、`covered`（已覆盖组分分数合计）。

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
- **参数**：`_CHEDL_VERSION`（fluids 库版本号 `1.3.1`，常量）、`_COOLPROP_VERSION`（CoolProp 版本号 `6.6.0`，常量）、`_G`（重力加速度 9.80665 m/s²，常量）；自研 fallback 符号：`t`（罐放空时间，s）、`A_tank`（罐截面积，m²）、`C_d`（排放孔流量系数，默认 0.62，无量纲）、`A_orifice`/`A`（孔口面积，m²）、`h0`（初始液位，m）、`h`（瞬时液位，m）、`g`（重力加速度，m/s²）、`Q`（排放体积流量，m³/s）、`V`（液体体积，m³）、`D`（罐直径，m）、`h_head`（椭圆封头高度 =D/4，m）、`V_head_full`（封头满容积 πD³/24，m³）、`x`（封头内液位高度 h 与 h_head 之比，无量纲）、`V_head`（部分充满封头容积）；控制阀符号：`Cv`（美制流量系数）、`Q`（体积流量，gpm 口径）、`SG`（液体相对密度，水=1）、`ΔP`（阀前后压差，psi 口径）、`Kv`（公制流量系数）、`ρ`（液体密度，kg/m³）、`x`（压差比 ΔP/P1）、`P1`/`P1_bar`（阀入口绝压 Pa / bar）、`F_γ`（比热比校正系数 γ/1.4）、`γ`（气体比热比 cp/cv）、`x_T`（临界压差比系数）、`Y`（气体膨胀系数 1−x/(3·F_γ·x_T)，下限 2/3）、`N9`（单位换算常数 0.0865）、`F_p`（管道几何修正系数，默认 1）、`M`（气体分子量）、`T1`（入口绝对温度，K）、`Z`（压缩因子）；明渠符号：`Q`（流量，m³/s）、`n`（Manning 糙率）、`A`（过水面积，m²）、`R_h`（水力半径，m）、`S`（底坡）、`V`（流速，m/s）、`y_c`（临界水深，m）、`g`（重力加速度）、`b`（渠底宽，m）、`y1`/`y2`（跃前/跃后水深，m）、`Fr1`（跃前 Froude 数）；湿空气符号：`W`（含湿量/湿度比，kg 水/kg 干空气）、`T`/`T_K`（干球温度 °C / K）、`RH`（相对湿度，%）、`P`/`P_Pa`（总压，Pa）、`"D"`（露点温度）、`"B"`（湿球温度）、`H`（比焓）、`"V"`（比容）、`Q_sensible`（显热负荷）、`Q_latent`（潜热负荷）、`T_in`/`T_out`（进/出风温度，°C）、`H_in`/`H_out`（进/出风比焓）、`1006.0`（干空气定压比热 J/(kg·K)，常量）。

### 8.2 饱和水含量（`saturation_water_content_service.py`）
- **入口**：`calc_saturation_water_content`、`calc_saturation_water_content_metric`（`POST /psychro/saturation-water-content/calculate`）。
- **作用**：RH=100% 下每标方干空气饱和水含量。
- **公式**：核心 `W_raw = HAPropsSI("W","T",T_c+273.15,"R",1.0,"P",P_kpa·1000)`（经 `chedl_wrapper.humid_air_humidity_ratio`）；酸性气体修正（ISO 18453 简式）：`x_acid=CO2+H2S`，若 `>0.40` 则 `f=min(1.05, 1+0.05·(x_acid−0.40)/0.60)`，`W=W_raw·f`；单位换算 `mg/Sm³ = W·1.2923·1e6`（干空气密度 1.2923 kg/Sm³，ASHRAE Fundamentals 2021 §1.1）；`lb/MMscf = mg/Sm³·0.062428`。
- **来源**：ASHRAE RP-1845 / Fundamentals 2021 + CoolProp（`formula_ref="ASHRAE_RP-1845_CoolProp"`）；SPEC §3.2.5 P6-PSY-001；酸性修正标 ISO 18453 简式。
- **参数**：`T_c`（温度，°C，请求字段，范围 −50~100 °C）、`P_kpa`（总压，kPa，请求字段，上限 1.01325e7 Pa≈10132.5 kPa）、`W_raw`（RH=100% 下未修正饱和水含量，kg 水/kg 干空气）、`W`（修正后饱和水含量，kg 水/kg 干空气）、`mg/Sm³`（每标方干空气饱和水含量质量浓度，mg/Sm³）、`x_acid`（酸性气体总摩尔分数 CO2+H2S，请求字段）、`f`（酸性修正系数，1~1.05）、`1.2923`（干空气标准状态密度 kg/Sm³，常量）、`0.062428`（mg/Sm³ → lb/MMscf 换算系数，常量）、`CO2`/`H2S`（二氧化碳/硫化氢摩尔分数，mol%，请求字段）、`_FORMULA_VERSION`（公式版本号字符串）、lru_cache 4096（结果缓存条数上限）。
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
- **参数**：`T_c`（温度，°C，请求字段）、`P_kpa`（压力，kPa，请求字段）、`CO2`/`H2S`（CO2/H2S 摩尔分数，mol%，请求字段）、`hc%`（烃类占比 =100−CO2−H2S，mol%）、`t_f`/`T_F`（华氏温度，°F）、`T_k`（绝对温度，K）、`P_psia`（绝对压力，psia）、`lnP`（压力的自然对数）、`W`（水含量，lb/MMscf）、`W_hc`（烃类基准水含量）、`W_CO2`（CO2 用 GPSA 20-9 水含量）、`W_H2S`（H2S 用 GPSA 20-8 水含量）、输出 `mg/Sm³ = lb/MMscf·35.315/2.205`、`_LB_MMSCF_TO_MG_SM3`（lb/MMscf → mg/Sm³ 换算常数 35.315/2.205≈16.018）、Kazim 符号 `x`（压力归一化变量 (P_psia−350)/600）、`a`/`b`（Kazim 系数多项式值）、`a0..a3`/`b0..b3`（<100°F 与 ≤180°F 两套拟合系数）、GPSA 符号 `a`/`b`/`c`（对 lnP 的线性系数）、`T`/`T_F`（温度，°F）。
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
- **参数**：`QS`（气体流量，MMscfd，请求字段）、`W_in`/`W_out`（进/出口水含量，lb/MMscf，请求字段）、抑制剂类型 `inhibitor`（MEOH/EG/DEG/TEG/NaCl，请求字段）、抑制剂分子量 `M`（g/mol，来自 `_INHIBITOR_MW`，如 MEOH 32.04）、密度 `ρ`（lb/gal：MEOH 6.63、EG 9.26、DEG 9.36、TEG 9.35、NaCl 10.5）、盐浓度 `brine_wt%`（盐水质量百分比，%）、目标降凝点/温降 `ΔT_°C`（°C，请求字段）、注入浓度 `X`/`wt%`（抑制剂质量分数，%）；公式符号：`ΔT_°F`/`ΔT_F`（华氏温降，°F）、`K`（Hammerschmidt 常数：MEOH 2335、EG 2220、DEG 2335、TEG 2500、NaCl 1297）、`y_i`（气相组分 i 的摩尔分数）、`A_i`/`B_i`/`C_i`（Nielsen 各组分系数，C_i=0）、`water_removed_lb/d`（脱除水量，lb/d）、`injection_lb/d`（抑制剂注入质量，lb/d）、`injection_gpd`（抑制剂注入体积，gal/d）、`wt%_H`/`wt%_N`（Hammerschmidt/Nielsen 反算质量浓度，%）、`游离水`（需抑制的游离水量）、`C_in`（注入液中抑制剂初始浓度）；`_XLS_020_INHIBITORS`（内部参考表抑制剂名与物性清单）。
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
- **参数**：`W_in`/`W_out`（进/出口气水含量，lb/MMscf，请求字段）、`Q`/`Q_mmscfd`（处理气量，MMscfd，请求字段）、`GPM`（甘醇循环量，gal/min，请求字段）、`N`（理论/实际塔板数）、`α`/`relative_volatility`（相对挥发度，TEG 默认 4.5、DEG 2.8）、`HETP`（等板高度，默认 4 ft）、`reboiler T`/`T_reboiler`（再沸器温度，°F）、`T_enter`（进再沸器温度）、`contactor P/T`（接触塔压力/温度）、`approach`（露点逼近温差，默认 5°F）、`lean`/`x`（贫甘醇浓度，默认 0.99 质量分数）、默认常量：`_TEG_DENSITY_LB_PER_GAL=9.3876`（TEG 密度，lb/gal）、`_WATER_DENSITY=8.34`（水密度，lb/gal）、`_LV_REFERENCE=242`（参考液气比，gal 甘醇/gal 水）、`_FULL_COLUMN_K_DEFAULT=7.1187`（满塔径关联常数）、`_STRIPPING_K_DEFAULT=1.5`（汽提气 SGR 常数）；公式符号：`η`（脱水效率，%）、`water_lb/d`（脱除水量，lb/d）、`glycol_gal/d`（甘醇日耗量，gal/d）、`water_gal/d`（脱除水体积，gal/d）、`L/V`（液气比 gal/gal）、`r`（L/V 与 242 之比）、`c_N`/`c_D`（塔板数与塔径修正系数）、`N_min`（最小理论级数）、`α`（相对挥发度）、`D_in`（接触塔径，in）、`D_full_in`（满塔径，in）、`NTU`（传质单元数）、`H`（塔高，ft）、`vapour_space`（塔顶气相空间高度，ft）、`sump`（塔底积液高度，ft）、`T_dew`（露点，°F）、`T_dew_adjusted`（经 approach 修正的露点，°F）、`SGR`（汽提气比，scf/gal）、`duty_kW`（再沸器负荷，kW）、`Q_btu/h`（再沸器负荷，Btu/h）、`T_F`（温度，°F）、`P_psia`（压力，psia）、`P_sat_mmHg`/`P_total_mmHg`（饱和蒸气压/总压，mmHg）、`T_K`（温度，K）、`W`（水含量，lb/MMscf）、`ε`（Wichert-Aziz 酸性修正，%）、`y_CO2`/`y_H2S`（CO2/H2S 摩尔分率）、`Cp_teg`（TEG 比热）、`P_teg`（TEG 蒸气压，psia）、`m_glycol`（甘醇质量流量）、`water_in_lean`（贫甘醇带水）、`m_total`/总液（甘醇+水总质量）、`d_w`/`d_t`（水/TEG 的汽液分配量）、`e_w`/`e_t`（水/TEG 汽化分率）、`f_w`（气相水摩尔分率）、`teg_loss`（TEG 损失量）、`Q_sensible`（显热负荷）、`Q_vap_teg`（TEG 汽化潜热负荷）、`Q_vap_h2o`（水汽化潜热负荷）、`Q_total`（再沸器总负荷）、38/400°F 表格点（GPSA Fig 20-4 贫甘醇浓度表）。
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
- **参数**：`system_type`（物性体系类型：LIGHT_HYDROCARBON/GAS_PROCESSING/POLAR/WATER_STEAM，决定 EOS/活度模型）、`zs`（组分摩尔分数向量，请求字段，自动归一化）、`cas`（组分 CAS 号列表，与 zs 等长）、`T`（温度，K）、`P`（压力，Pa）、`H`（焓，J/mol）、`S`（熵，J/mol·K）、`vfrac`/`VF`（汽化率/气相摩尔分率，0~1）、`y`/`x`（平衡气相/液相组成摩尔分数）、`T_b`（常压沸点，K）、`T_c`/`P_c`/`ω`（临界温度 K、临界压力 Pa、偏心因子，来自 `_CRITICAL_TABLE`）、`a,b,c,d`（Wagner 蒸气压方程系数，来自 `_WAGNER_TABLE`，来自 chemicals Wagner Original McGarry.tsv）、`τ`（对比温度 1−T/T_c）、`P_sat`（饱和蒸气压，Pa）、`T_sat`（饱和温度，K）、`Cp_gas`/`Cp_liq`（气相/液相定压热容，仅兼容保留，来自 `_CP_GAS_TABLE`/`_CP_LIQ_TABLE`）、`MW`（摩尔质量，kg/kmol，来自 `_MW_TABLE`）、`_TB_TABLE`（常压沸点表）、`_FLUID_NAME_TO_CAS`（流体名→CAS 映射：WATER/METHANE/ETHANE/PROPANE/N_BUTANE/ISOPENTANE/N_HEXANE/METHANOL）；`_solve_flash_P` 中 `P_dew`/`P_bubble`（露点/泡点压力，Pa）、`xtol`（求解容差 1e-5 Pa）；Wagner 符号 `ln(P_sat/P_c)`（饱和压比的自然对数）。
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
- **参数**：`zs`（已归一化的组分摩尔分数，请求字段）、`T`（温度，K，请求字段）、`P`（压力，Pa，请求字段）、`H`（比焓，J/mol，PH_FLASH 请求字段）、`S`（比熵，J/mol·K，PS_FLASH 请求字段）、`fluid`（单组分流体名或 CAS，SATURATION 请求字段）、`z_i`（组分 i 摩尔分数）、`P_sat_i(T)`（组分 i 在温度 T 下的饱和蒸气压，Pa）、`P_sat`（饱和压力，Pa）、`T_sat`（饱和温度，K）、`h_fg`（汽化焓 J/kg 或 J/mol）、`T_c`/`P_c`（临界温度/压力）、`dZ`（Clapeyron 压缩因子差，取 1.0）、`V_g`/`V_l`（饱和气/液比容）、`dPsat/dT`（蒸气压对温度导数）、`brentq` 的 `xtol`（1e-10 K / 1e-5 Pa）与温度区间 `[200,600] K`；P>Pc 或 T>Tc 抛 `SaturationRangeError`；迭代初值 `max(0.9·T_b,100)`。
- **第三方**：`scipy.optimize.brentq`；`thermo==0.6.1`；`CoolProp==6.6.0`；`chemicals==1.5.2`（`dWagner_dT`、`Clapeyron`、`iapws.*`）。
- **证据**：`flash/flash_service.py`；`flash/thermo_factory.py::_solve_flash_P`。

### 9.3 饱和水含量对账 helper（`saturation_helper.py`）
- **入口**：`flash_saturation_water_content(T_c,P_kpa)`、`verify_saturation_w`、`get_golden_saturation_w_kg_kg`。
- **作用**：flash 模块与 ASHRAE 黄金 fixture 对账的薄封装；生产口径委托 `psychro.saturation_water_content_service`。
- **公式**：`W = calc_saturation_water_content_metric(T_c, P_kpa).saturation_w_kg_kg`（内部 `HAPropsSI("W")`）；容差 `|w−golden|/golden ≤ 1%`；数据 `pcs-backend/data/golden_saturation_w_ashrae.json`。
- **参数**：`T_c`（温度，°C）、`P_kpa`（压力，kPa）、`w`（计算得到的饱和水含量，kg 水/kg 干空气）、`golden`（ASHRAE 黄金参考值，kg/kg）、容差阈值 1%（相对误差）；输出字段 `saturation_w_kg_kg`。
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
- **参数**：`circulation_type`（循环型式：HORIZONTAL 卧式 / VERTICAL 立式，请求字段）、`D_i`（管内径，m，用于 Darcy 摩阻）、`D_s`（壳体内径，m，请求字段）、`D_drum`（汽包直径，m，请求字段）、`H1`（初始/假定标高，m，请求字段）、`ρ_drum`（汽包内流体密度，kg/m³，请求字段）、`ρ_shell`（壳程流体密度，kg/m³，请求字段）、`T`（温度，°C，仅校验用，请求字段）、`L_eq`（等效管长，m）、`f`（Darcy 摩阻系数，无量纲）、`v`（管内流速，m/s）、`g`/`_G`（重力加速度 9.81 m/s²，常量）、`safety_factor`（安全系数，默认 1.5，请求字段）；公式符号：`P11`/`ΣP11`（静压/摩阻损失之和，由 inlet_const+outlet_const+shell_const 组成）、`P12`/`ΣP12`（与高度成比例的损失系数之和，由 inlet_coeff+outlet_coeff+shell_coeff 组成）、`driving_coeff`（密度差驱动系数 (ρ_drum−ρ_shell)/ρ_drum，m 液柱/m）、`Hx`（计算所需标高差，m）、`Hxo`（经安全系数放大后的最终安装高度，m）、`drive_ratio`（复核驱动比 driving_coeff·Hxo/(ΣP11+ΣP12·Hxo)，≥1 为 PASS）。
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
- **参数**：TEMA 几何/件数/材质（请求字段）：`D`/`shell_dia_m`（壳体内径，m）、`L`（筒体/管长，m）、`t`/`thickness_m`（壁厚，m）、`ρ`（材质密度：碳钢 7850、SS304/316/316L 8000 kg/m³）、`head_count`（封头件数，默认 2）、`head_straight_m`（封头直边高度，m，默认 0.025）、`h_straight`（封头直边高度）、`flange_count`（法兰件数，默认 2）、按 `(class,DN)` 查表每件重量（默认 50 kg）、`nozzle_count`（接管件数，默认 4）、`OD`（接管外径，m，B16.9 Sch40S 表）、`ID=0.85·OD`（接管内径估算，m）、`saddle_count`（鞍座件数，默认 2）、NB/T 47065-2018 查表每件重量（默认 100 kg）、`N`（管数/折流板数）、`t`（换热管壁厚，ID=OD−2t）、管箱型式 `head_type`（BEM/AEL/BEM_FIXED）；公式符号：`W`（重量，kg）、`W_single`（单个件重量）、`W_head_single`（单封头重量）、`A`（封头表面积 πD²/4+πD·h_straight，m²）、`N_heads`（封头数量）、`shell_total`（壳体段总重：筒体+封头+法兰+接管+鞍座）、`tube`（管束重量）、`baffle`（折流板重量）、`channels`（管箱重量）、`shell_total+tube+baffle+channels`=总重；`1.4`（接管补强系数）、`0.7`（管箱折减系数）、`0.2`（接管长度系数，m）。
- **证据**：`heat/weight_estimate_service.py:27-60,147-297`（源码明示 fluids/chemicals 无对应函数，全部自研）。

### 10.3 换热数据落库与 HTRI 映射（`heat_data_service.py`）
- 仅持久化 `HeatCalcInput`（47+ 字段）到 `HeatResult`（`save_heat_calc_result`）、`AcheParams`/`EnthalpyTable` 校验（≥10 温度点、t_k 严格升序、50–1500 K）与 `map_htri_to_heat_input` 字段映射/单位换算（shell_dia_m→mm、baffle_spacing_m→mm、K−273.15→°C、`_pick` Excel 优先）；无计算公式。
- **参数**：`HeatCalcInput`（47+ 字段请求输入，含壳程/管程工艺参数、几何尺寸、物性）、`AcheParams`（空冷器参数，校验 ≥10 温度点、`t_k` 50–1500 K 严格升序）、`EnthalpyTable`（焓表，≥10 温度点）、HTRI 映射字段：`shell_dia_m`（壳径 m→mm）、`baffle_spacing_m`（折流板间距 m→mm）、`t_k`（温度 K−273.15→°C）、`duty`（热负荷）、`_pick`（Excel 优先取值）；`_FORMULA_VERSION="HTv1.0-p5-4-2"`。
- 来源：`_FORMULA_VERSION="HTv1.0-p5-4-2"`；`ADR-0027`、`SUP-009 §3.1`、DICT V3.7 §3.1.1–3.1.6。
- **证据**：`heat/heat_data_service.py:25-26,117-319,450-567`。

### 10.4 换热器工艺计算（`heat_calc_service.py` · `POST /api/v1/heat/calculate`）
- **入口**：`POST /heat/calculate` → `calc_heat_exchanger(HeatCalcInput)`；纯计算不落库；所有 `ht.*` 内核经 `chedl_wrapper.py` 调用（`ht==1.2.0`，ADR-0030 决策 6/8）。
- **作用**：按 `LMTD`、`EPSILON_NTU`、`RATING` 三种方法计算热负荷、端温、LMTD/Ft/MTD、效能/NTU；提供管壳式几何与两侧物性时进一步计算管程/壳程传热系数、总传热系数、管程/壳程压降、传热面积余量与布管数校核；提供 `air_cooler` 几何时按空冷器翅片管束模型计算管程（工艺流体）与空气侧（横掠翅片管束）传热系数、管程/空气侧压降、以裸管外表面积为基准的总传热系数及面积校核（热侧工艺流体走管程，冷侧为空气）。
- **公式**：
  - 热容流率与热平衡：`C_h = m_h·Cp_h`，`C_c = m_c·Cp_c`，`C_min = min(C_h,C_c)`，`C_max = max(C_h,C_c)`，`Cr = C_min/C_max`；已知四端温时 `Q_h = C_h·(T_h,in − T_h,out)`，`Q_c = C_c·(T_c,out − T_c,in)`，`Q = (Q_h + Q_c)/2`，`balance_err = |Q_h − Q_c|/max(|Q|,1e-12)·100%`；偏差 > `_ENERGY_BALANCE_WARN_PERCENT=5.0%` 仅告警不报错。
  - LMTD 与修正：逆流/并流/管壳式基准温差由 `ht.core.LMTD(Thi,Tho,Tci,Tco,counterflow=...)` 计算；并流 `Ft = 1.0`，逆流 `Ft = 1.0`，管壳式 `Ft = ht.hx.F_LMTD_Fakheri(Thi,Tho,Tci,Tco,shells=shell_count)`；`MTD = LMTD·Ft`（要求 `Ft > 0` 且 ≤ 1）；`UA_required = Q/MTD`；`ε = Q/(C_min·(Thi − Tci))`；由 `ht.hx.NTU_from_effectiveness(ε,Cr,subtype,n_shell_tube=shell_count)` 反算 NTU。
  - ε-NTU 方法：`UA_available` 取显式 `ua_w_k` 或几何算得的 `U_service·A_available`；`NTU = ht.hx.NTU_from_UA(UA_available, C_min)`；`ε = ht.hx.effectiveness_from_NTU(NTU,Cr,subtype,n_shell_tube=shell_count)`（`subtype` 为 `"counterflow"` / `"parallel"` / `"S&T"`）；`Q = ε·C_min·(Thi − Tci)`；`Tho = Thi − Q/C_h`，`Tco = Tci + Q/C_c`；方法要求不提供出口温度。`RATING` 仅在提供四端温时走 LMTD 校核，仅提供入口温度时走 ε-NTU 几何预测。
  - 管程几何与传热：`Di = Do − 2·t`；可用面积 `A_available = N·π·Do·L`；管程流通面积 `A_flow = N·π/4·Di²`；`v_t = m_t/(ρ_t·A_flow)`；`Re_t = ρ_t·v_t·Di/μ_t`；`Pr_t = Cp_t·μ_t/k_t`；`Nu_t = ht.conv_internal.Nu_conv_internal(Re_t,Pr_t,eD=roughness/Di,Di=Di)`；`h_t = Nu_t·k_t/Di`；`h_t,outer = h_t·Di/Do`。管程摩擦压降 `ΔP_f = fluids.friction.one_phase_dP_fluids(m_t/N, ρ_t, μ_t, Di, roughness, L=L·N_tp)`，回弯/进出口局部压降 `ΔP_minor = 4·N_tp·0.5·ρ_t·v_t²`，管程总压降 `ΔP_t = ΔP_f + ΔP_minor`。
  - 壳程几何与传热：`clearance = ht.hx.shell_clearance(DShell=D_shell)`，`D_bundle = D_shell − clearance`；管间距按布管角映射：30°/60° `SL = 0.866·p, ST = p`，45° `SL = ST = p/√2`，90° `SL = ST = p`；壳程横流面积 `A_cross = D_shell·(ST − Do)·B/ST`；`v_s = m_s/(ρ_s·A_cross)`；`Re_s = ρ_s·v_s·Do/μ_s`；`Pr_s = Cp_s·μ_s/k_s`；管排数 `tube_rows = max(1, floor(D_bundle/SL))`；`Nu_s = ht.conv_tube_bank.Nu_Grimison_tube_bank(Re_s,Pr_s,Do,tube_rows,SL,ST)`；`h_s = Nu_s·k_s/Do`。折流板数默认 `N_b = max(0, floor(L/B)−1)`（也可显式给出）；壳程压降 `ΔP_s = ht.conv_tube_bank.dP_Kern(m_s,ρ_s,μ_s,D_shell,B,p,Do,N_b)`。
  - 总传热系数（以管外表面为基准）：管壁热阻 `R_wall = Do·ln(Do/Di)/(2·k_wall)`；管程污垢热阻折算到外表面 `R_f,tube,outer = R_f,tube·Do/Di`；`R_clean = 1/h_t,outer + R_wall + 1/h_s`，`R_service = R_clean + R_f,tube,outer + R_f,shell`；`U_clean = 1/R_clean`，`U_service = 1/R_service`。
  - 面积校核（LMTD/四端温路径且有几何）：`UA_available = U_service·A_available`；`U_required = UA_required/A_available`；`A_required = UA_required/U_service`；`margin = (A_available − A_required)/A_required·100%`；`area_check = A_available >= A_required`。
  - 管数校核：`N_max = ht.hx.Ntubes_Phadkeb(D_bundle, Do, p, N_tp, angle=layout_angle_deg)`；`tube_count_check = N <= N_max`，超限仅告警。
  - 空冷器几何与两侧传热（`arrangement="air_cooler"`，必须提供 `air_cooler` 且不得同时提供管壳式 `geometry`）：翅片管束几何由 `fluids.geometry.AirCooledExchanger` 计算，得到总扩展面积 `A_air`（翅片+裸管可见面积）、最小流通面积 `A_min`、迎风面积 `A_face`、裸管外表面积 `A_bare`、面积增加比 `A_increase`、流通收缩比、翅片直径/高度、裸管段长度与管距等。管程（工艺流体）按每程管数 `N_pp = N_total / N_tp` 计算：`A_flow,t = N_pp·π/4·Di²`；`v_t = m_process/(ρ_p·A_flow,t)`；`Re_t = ρ_p·v_t·Di/μ_p`；`Pr_p = Cp_p·μ_p/k_p`；`Nu_t = ht.conv_internal.Nu_conv_internal(Re_t,Pr_p,eD=roughness/Di,Di=Di)`；`h_t,tube = Nu_t·k_p/Di`；折算到裸管外表面 `h_t,outer = h_t,tube·Di/Do`。管程压降 `ΔP_f,t = fluids.friction.one_phase_dP_fluids(m_process/N_pp, ρ_p, μ_p, Di, roughness, L=L·N_tp)`；回弯/进出口局部压降 `ΔP_minor,t = 4·N_tp·0.5·ρ_p·v_t²`；管程总压降 `ΔP_t = ΔP_f,t + ΔP_minor,t`。
  - 空冷器空气侧：`v_air = m_air/(ρ_a·A_min)`；`Re_air = ρ_a·v_air·Do/μ_a`；`Pr_air = Cp_a·μ_a/k_a`；按 `air_side_correlation` 选择 `ht.air_cooler` 关联式：`esdu_high_fin→h_ESDU_high_fin`、`esdu_low_fin→h_ESDU_low_fin`、`briggs_young→h_Briggs_Young`、`ganguli_vdi→h_Ganguli_VDI`，得到空气侧传热系数 `h_air`（以裸管外表面积为基准，关联式已内含翅片效率与扩展面积修正）。空气侧压降：`esdu_low_fin` 用 `ht.air_cooler.dP_ESDU_low_fin`，其余关联式用 `ht.air_cooler.dP_ESDU_high_fin`，得到 `ΔP_air`（Pa，管束空气侧压降）。
  - 空冷器总传热系数（裸管外表面积基准）：管壁热阻 `R_wall = Do·ln(Do/Di)/(2·k_wall)`；管程污垢折算 `R_f,tube,outer = R_f,process·Do/Di`；空气侧污垢直接按外表面积 `R_f,air`；`R_clean = 1/h_t,outer + R_wall + 1/h_air`；`R_service = R_clean + R_f,tube,outer + R_f,air`；`U_clean = 1/R_clean`，`U_service = 1/R_service`；可用传热面积 `A_available = A_bare`（裸管外表面积，m²）；`UA_available = U_service·A_bare`。空冷器不做管数上限校核（`tube_count_check_passed=null`），壳程压降为 `null`。
  - 空冷器 LMTD 修正：基准温差仍为逆流 `LMTD`；`Ft = ht.air_cooler.Ft_aircooler(Thi,Tho,Tci,Tco,Ntp=N_tp,rows=N_rows)`；该关联式为拟合式，个别工况可能略高于 1（约 ≤5%），空冷器分支对 `1 < Ft ≤ 1.05` 截断为 `1.0`，超过 1.05 报错；`MTD = LMTD·Ft`。
  - 空冷器 ε-NTU（`EPSILON_NTU` 或 `RATING` 无出口温度）：以工艺流体（热侧，stream 1）为基准，`R1 = C_hot/C_cold = C_process/C_air`，`NTU1 = UA_available/C_hot = UA/C_process`；`P1 = ht.hx.temperature_effectiveness_air_cooler(R1, NTU1, rows=N_rows, passes=N_tp, coerce=False)`；`Q = P1·C_hot·(Thi − Tci)`；`ε = Q/(C_min·(Thi − Tci))`；`Tho = Thi − Q/C_hot`，`Tco = Tci + Q/C_cold`。`coerce=False` ⇒ 仅支持 `ht` 内置的 P-NTU 管排/管程组合（单排单程、N 排 N 程至 5 排、4 排 2 程），其他组合报错。报告 `ntu = UA/C_min`（`ht.hx.NTU_from_UA`）。
- **来源**：`ht==1.2.0`（ChEDL）函数库（`ht.core.LMTD`、`ht.hx.F_LMTD_Fakheri`、`ht.hx.effectiveness_from_NTU`、`ht.hx.NTU_from_effectiveness`、`ht.hx.NTU_from_UA`、`ht.conv_internal.Nu_conv_internal`、`ht.conv_tube_bank.Nu_Grimison_tube_bank` / `dP_Kern`、`ht.hx.Ntubes_Phadkeb` / `shell_clearance`、`ht.air_cooler.Ft_aircooler`、`ht.hx.temperature_effectiveness_air_cooler`、`ht.air_cooler.h_ESDU_high_fin` / `h_ESDU_low_fin` / `h_Briggs_Young` / `h_Ganguli_VDI` / `dP_ESDU_high_fin` / `dP_ESDU_low_fin`）；管程压降复用 `fluids` 的 `one_phase_dP_fluids`；空冷器几何由 `fluids.geometry.AirCooledExchanger` 计算；来源注释：Fakheri Ft、Kern 法、Grimison 管束、Phadkeb 布管、ESDU 翅片管束关联式、Briggs-Young、Ganguli-VDI；ADR-0030 V1.3。
- **参数**：请求字段（`app/schemas/heat_calc.py`）：`project_id`（项目 UUID，守卫校验）、`method`（`LMTD` / `EPSILON_NTU` / `RATING`）、`arrangement`（`counterflow` / `parallel` / `shell_and_tube` / `air_cooler`）、`shell_count`（串联壳程数，默认 1）、`hot_inlet_c`/`cold_inlet_c`（热/冷侧入口温度，°C）、`hot_outlet_c`/`cold_outlet_c`（出口温度，°C；LMTD 必填，RATING 需成对给出）、`ua_w_k`（显式总传热系数·面积 UA，W/K）、`hot`/`cold`（两侧物流参数：`mass_flow_kg_s` 质量流量 kg/s、`cp_j_kg_k` 比热容 J/(kg·K)、`rho_kg_m3` 密度 kg/m³、`mu_pa_s` 动力粘度 Pa·s、`k_w_m_k` 导热系数 W/(m·K)、`fouling_m2_k_w` 污垢热阻 m²·K/W；几何计算时 `rho`/`mu`/`k` 必填）、`geometry`（管壳式几何：`tube_od_m` 管外径 Do m、`tube_thickness_m` 管壁厚 t m、`tube_length_m` 管长 L m、`tube_count` 管数 N、`pitch_m` 管中心距 p m、`shell_id_m` 壳体内径 m、`baffle_spacing_m` 折流板间距 B m、`tube_passes` 管程数 N_tp、`layout_angle_deg` 布管角 30/45/60/90、可选 `baffle_count` 折流板数、`wall_conductivity_w_m_k` 管壁导热系数 k_wall W/(m·K)（默认 16）、`tube_side` 走管程物流 `hot`/`cold`、`tube_roughness_m` 管壁粗糙度 m）；`air_cooler`（空冷器翅片管束几何，`arrangement=air_cooler` 时必填且与 `geometry` 互斥：`tube_od_m` 换热管外径 Do m、`tube_thickness_m` 管壁厚 m、`tube_length_m` 有效管长 L m、`tube_rows` 沿空气流动方向管排数 N_rows、`tubes_per_row` 每排管数、`tube_passes` 管程数 N_tp、`pitch_normal_m` 垂直气流方向管中心距 m、`pitch_parallel_m` 平行气流方向管中心距 m、`fin_height_m` 翅片高度（自裸管外壁起）m、`fin_thickness_m` 翅片厚度 m、`fin_density_per_m` 翅片密度 片/m、`fin_conductivity_w_m_k` 翅片导热系数 k_fin W/(m·K)（默认 205）、`wall_conductivity_w_m_k` 管壁导热系数 k_wall W/(m·K)（默认 16）、`parallel_bays` 并联跨数（默认 1）、`bundles_per_bay` 每跨管束数（默认 1）、`corbels` 是否设置侧挡板（默认 false）、`tube_roughness_m` 管内壁绝对粗糙度 m、`air_side_correlation` 空气侧关联式（`esdu_high_fin`/`esdu_low_fin`/`briggs_young`/`ganguli_vdi`，默认 `esdu_high_fin`））。结果字段含 `duty_w`（换热量 Q，W）、`lmtd_k`（对数平均温差，K）、`ft_correction`（LMTD 修正系数 Ft，无量纲）、`mtd_k`（修正平均温差 MTD=LMTD·Ft，K）、`effectiveness`（效能 ε）、`ntu`（传热单元数 NTU）、`h_tube_w_m2_k` / `h_tube_outer_w_m2_k` / `h_shell_w_m2_k`（管程内/外表面基准与壳程对流传热系数 W/(m²·K)）、`u_clean_w_m2_k` / `u_service_w_m2_k`（清洁/运行总传热系数 W/(m²·K)）、`tube_pressure_drop_pa` / `shell_pressure_drop_pa`（管程/壳程压降 Pa）、`area_available_m2` / `area_required_m2` / `area_margin_percent` / `area_check_passed`（面积及校核）、`tube_count` / `tube_count_max` / `tube_count_check_passed`（管数校核）、`h_air_w_m2_k`（空气侧传热系数，裸管外表面积基准、已含翅片效率，W/(m²·K)）、`air_side_area_m2`（空气侧总扩展面积 翅片+裸管，m²）、`air_min_flow_area_m2`（空气侧最小流通面积 A_min，m²）、`air_face_area_m2`（空气侧迎风面积 A_face，m²）、`air_area_increase_ratio`（空气侧总表面积/裸管外表面积，无量纲）、`air_velocity_m_s`（空气侧最小流通截面流速 v_air，m/s）、`reynolds_air`（空气侧雷诺数 Re_air）、`prandtl_air`（空气侧普朗特数 Pr_air）、`air_pressure_drop_pa`（空气侧管束压降 ΔP_air，Pa）、`warnings`（告警列表）、`formula_ref`（来源标记）。
- **证据**：`heat/heat_calc_service.py:813-1119`（管壳式 `_calc_geometry` 436-596；空冷器 `_calc_air_cooler_geometry` 597-812；ε-NTU 空冷器分支 897-913）；包装层 `chedl_wrapper.py:1267-1700`；API `app/api/v1/heat.py`（`/calculate`）。

---

## 11. 明渠（open_channel）

### 11.1 Manning 均匀流
- **入口**：`calc_manning_flow`（`open_channel/manning.py:155-230`）；`POST /api/v1/open-channel/manning/calculate`（`app/api/v1/open_channel.py:86-130`）。
- **作用**：已知断面/水深/坡度/糙率求流量、流速、水力半径。
- **公式**：`Q=(1/n)·A·R^(2/3)·√S`；`R=A/P`；`v=Q/A`。断面几何：矩形 `A=b·h`、`P=b+2h`；梯形 `A=(b+m·h)·h`、`P=b+2h·√(1+m²)`；圆形 `θ=2·arccos(1−2h/d)`、`A=(d²/4)·(θ−sinθ)/2`、`P=d·θ`。
- **来源**：SPEC §3.2.6 第一项；`formula_ref="MANNING_§3.2.6"`（代码未注明外部标准章节）。
- **参数**：`Q`（流量，m³/s，输出）、`n`/`manning_n`（Manning 糙率系数，无量纲，默认 0.013，请求字段）、`A`（过水断面积，m²）、`P`（湿周长度，m）、`R`（水力半径 A/P，m）、`S`/`slope`（渠底坡度/水力坡度，m/m，请求字段）、`v`（平均流速 Q/A，m/s，输出）、`b`（矩形/梯形渠底宽，m，请求字段 `cross_section_json`）、`h`/`depth`（水深，m，请求字段）、`m`（梯形边坡系数 水平/垂直，无量纲，请求字段）、`d`（圆形管径，m，请求字段）、`θ`（圆形断面水面所对应圆心角，rad，=2·arccos(1−2h/d)）。
- **第三方**：无（`fluids` 未调用，见 P6-OPEN-001 / ADR-0030 V1.2 决策 7）。
- **证据**：`open_channel/manning.py:125-230`。

### 11.2 最优水力断面
- **入口**：`calc_optimal_section`（`section.py:186-280`）；`POST /api/v1/open-channel/section/calculate`。
- **公式**：矩形 `k=Q·n/√S`；`h=(k/2^(1/3))^(3/8)`；`b=2h`；Manning 反算 `Q_check`。梯形 `denom=2√(1+m²)−m`；`h=(k·2^(2/3)/denom)^(3/8)`；`b=2h(√(1+m²)−m)`（即 `b/h=2(√(1+m²)−m)`）。圆形：二分法求 `h∈(1e-6,d)`，容差 `1e-9·d`，最多 200 次；先算满管 `q_full`，`q_target>q_full·1.001` 报错；`q_target>q_full·0.9999` 返回 `h=d`。
- **来源**：SPEC §3.2.6 第二项；`formula_ref="SECTION_§3.2.6"`；docstring 最优水力条件 `RECT b/h=2, R=h/2`；`TRAP b/h=2(√(1+m²)−m)`。
- **参数**：`Q`（设计流量，m³/s，请求字段）、`n`（Manning 糙率，请求字段）、`S`（渠底坡度，请求字段）、`m`（梯形边坡系数，请求字段）、`d`（圆形管径，m，请求字段）、`k`（水力要素组合量 Q·n/√S）、`h`（最优水深，m，输出）、`b`（最优底宽，m，输出）、`A`/`P`/`R`（最优断面过水面积 m²、湿周 m、水力半径 m）、`denom`（梯形分母 2√(1+m²)−m）、`Q_check`（Manning 回算流量，m³/s）、圆形二分法 `h∈(1e-6,d)`、容差 `1e-9·d`、最多 200 次、`q_full`（满管流量）、`q_target`（目标流量）。
- **第三方**：无。
- **证据**：`open_channel/section.py:153-280`。

### 11.3 临界水深与 Froude 数
- **入口**：`calc_critical_depth`、`calc_froude_number`（`critical.py:112-188`）；`POST /api/v1/open-channel/critical/calculate`。
- **公式**：`q=Q/b`；`h_c=(q²/g)^(1/3)`；`A=b·h`；`v=Q/A`；`Fr=v/√(g·h)`。流态：`|Fr−1|≤1e-3` 临界；`Fr<1` 缓流；否则急流。
- **来源**：SPEC §3.2.6 第三项；`formula_ref="CRITICAL_§3.2.6"`；`GRAVITY=9.80665 m/s²`（CODATA 2018，`critical.py:51`）。
- **参数**：`Q`/`flow_rate`（流量，m³/s，请求字段）、`b`/`cross_section_json.bottom_width`（矩形渠底宽，m，请求字段）、`h`/`depth`（水深，m，请求字段）、`g`（重力加速度，9.80665 m/s²，常量 CODATA 2018）、`q`（单宽流量 Q/b，m²/s）、`h_c`（临界水深 (q²/g)^(1/3)，m）、`A`（过水面积 b·h，m²）、`v`（断面平均流速 Q/A，m/s）、`Fr`（Froude 数 v/√(g·h)，无量纲；<1 缓流、=1 临界、>1 急流，判定容差 1e-3）。
- **第三方**：无。
- **证据**：`open_channel/critical.py:51,112-188`。

### 11.4 水跃（Bélanger）
- **入口**：`calc_hydraulic_jump`、`_classify_jump`（`jump.py:132-202`）；`POST /api/v1/open-channel/jump/calculate`。
- **公式**：`Fr1=v1/√(g·h1)`（要求 `Fr1≥1−1e-3`）；`h2=(h1/2)(√(1+8·Fr1²)−1)`；`ΔE=(h2−h1)³/(4·h1·h2)`；`v2=v1·h1/h2`。跃型阈值：`Fr1<1.0` WAVY；`<1.7` WAVY；`<2.5` WEAK；`<4.5` OSCILLATING；`<9.0` STEADY；否则 STRONG。
- **来源**：SPEC §3.2.6 第四项；`formula_ref="JUMP_§3.2.6"`。
- **参数**：`h1`/`depth`（跃前水深，m，请求字段）、`v1`/`velocity`（跃前流速，m/s，请求字段）、`Fr1`（跃前 Froude 数 v1/√(g·h1)，要求 ≥1−1e-3）、`h2`（跃后共轭水深，m）、`v2`（跃后流速 v1·h1/h2，m/s）、`ΔE`（水跃能量损失 (h2−h1)³/(4·h1·h2)，m）、`g`（重力加速度 9.80665 m/s²，常量）；跃型按 Fr1：<1.0/1.0~1.7 WAVY、<2.5 WEAK、<4.5 OSCILLATING、<9.0 STEADY、≥9.0 STRONG。
- **第三方**：无。
- **证据**：`open_channel/jump.py:132-202`。

---

## 12. 过滤（filtration）

### 12.1 Ruth 恒压过滤
- **入口**：`calc_ruth_constant_pressure`（`filtration/ruth_constant_pressure.py:124-217`）；`POST /api/v1/filtration/ruth-constant-pressure/calculate`（`app/api/v1/filtration.py:79-127`）。
- **作用**：恒压过滤滤液体积/平均流量。
- **公式**：有滤饼（`α>0 且 c0>0`）：`k=2ΔP/(μ·α·c0)`；`v0=μ·Rm·A/(α·c0)`；`V=√(k·A²·t+v0²)−v0`（下限 0）；`Q_avg=V/t`。无滤饼：`k=2ΔP/μ`，`v0=0`，`Q_avg=V/t`。
- **来源**：Ruth 1935；SPEC §3.2.7 第一项；`formula_ref="RUTH_CONST_PRESSURE_§3.2.7"`。
- **参数**：`A`（过滤面积，m²，请求字段）、`ΔP`（过滤压差，Pa，请求字段）、`μ`（滤液动力黏度，Pa·s，API 固定默认 1e-3）、`α`（滤饼比阻，m/kg，缺省 1e10）、`c0`（滤浆固体浓度，kg/m³ 或体积分数口径，API 固定默认 10.0）、`Rm`（过滤介质阻力，1/m，缺省 1e10）、`t`（过滤时间，s，=`cycle_time×3600`）、`V`（所得滤液体积，m³，输出）、`Q_avg`（平均过滤速率 V/t，m³/s，输出）、`k`（过滤常数 2ΔP/(μ·α·c0)，无滤饼时 2ΔP/μ）、`v0`（等效滤液体积 μ·Rm·A/(α·c0)，m³；无滤饼时 0）。
- **第三方**：无。
- **证据**：`filtration/ruth_constant_pressure.py:124-217`。

### 12.2 Ruth 恒速过滤
- **入口**：`calc_ruth_constant_rate`（`ruth_constant_rate.py:101-177`）；`POST /api/v1/filtration/ruth-constant-rate/calculate`。
- **作用**：恒速过滤所需压差。
- **公式**：`V=Q·t`；`R_total=α·c0·V/A+Rm`；`ΔP=μ·Q·R_total/A²`。
- **来源**：SPEC §3.2.7 第二项；`formula_ref="RUTH_CONST_RATE_§3.2.7"`。
- **参数**：`Q`（恒速过滤流量，m³/s，=`filter_velocity` 或默认 1e-4 乘以面积 A）、`V`（累计滤液体积 Q·t，m³）、`t`（过滤时间，s，请求字段）、`A`（过滤面积，m²，请求字段）、`α`（滤饼比阻，m/kg，缺省 1e10）、`c0`（固体浓度，API 固定 10.0）、`Rm`（介质阻力，缺省 1e10）、`μ`（黏度，Pa·s，API 固定 1e-3）、`ΔP`（所需压差，Pa，输出）、`R_total`（总过滤阻力 α·c0·V/A+Rm，1/m）。
- **第三方**：无。
- **证据**：`filtration/ruth_constant_rate.py:101-177`。

### 12.3 Ergun 填充床压降
- **入口**：`calc_ergun_pressure_drop`（`ergun.py:130-224`）；`POST /api/v1/filtration/ergun/calculate`。
- **作用**：多孔介质/滤饼床层压降。
- **公式**：层流项 `150·μ·(1−ε)²/ε³·v_s/d_p²`；湍流项 `1.75·ρ·(1−ε)/ε³·v_s²/d_p`；`dp/dL=层流项+湍流项`；`ΔP=(dp/dL)·L`；`Re_p=ρ·v_s·d_p/(μ·(1−ε))`。校验 `ε∈(0,1)`、`d_p/μ/ρ/L>0`、`v_s≥0`。
- **来源**：Ergun 方程（1952）；SPEC §3.2.7 第三项；`formula_ref="ERGUN_§3.2.7"`；注释适用域 `Re_p∈[0.001,1000]`。
- **参数**：`ε`/`porosity_eps`（床层空隙率，无量纲，0<ε<1，默认 0.4）、`d_p`（颗粒直径，m，默认 0.5e-3）、`v_s`/`filter_velocity`（表观流速，m/s，默认 1e-3）、`μ`（流体黏度，Pa·s，默认 1e-3）、`ρ`（流体密度，kg/m³，默认 1000）、`L`（床层长度，m，默认 1.0）、`ΔP`（床层压降，Pa，输出）、`dp/dL`（单位长度压降，Pa/m）、`Re_p`（颗粒雷诺数 ρ·v_s·d_p/(μ·(1−ε))，适用域 0.001~1000）；层流项 `150·μ·(1−ε)²/ε³·v_s/d_p²`，湍流项 `1.75·ρ·(1−ε)/ε³·v_s²/d_p`。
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
- **参数**：`t1`/`t2`（进/出塔水温，°C，请求字段）、`i_a`/`ia_kj_kg`（进塔空气焓，kJ/kg 干空气；由 BEDD 温湿度经 CoolProp 算得，缺气象时用请求字段）、`l_g_ratio`（液气比 L/G，kg 水/kg 干空气，请求字段）、`p_atm`（项目大气压，Pa，缺省 101325）、`T`（温度，°C）、`p_ws`（饱和水蒸气压，Pa，Magnus 式 611.2·exp(17.67T/(T+243.5))）、`w_s`（饱和含湿量，kg 水/kg 干空气，0.622·p_ws/(p_atm−p_ws)）、`i_w`（饱和空气焓，kJ/kg，1.005T+w_s(2501+1.88T)）、`node`（Chebyshev 节点 −0.794498/−0.187985/0.187985/0.794498，无量纲）、`Δt`（水温降 t1−t2，K）、`T_water`（各节点对应的水温，°C）、`KaV/L`（Merkel 冷却数/特性数，无量纲，输出）、`4.187`/`_C_WATER`（水的比热 kJ/(kg·K)，常量）、`RH`（相对湿度 %）、`T_K`（温度 K）、`P`（压力 Pa）。
- **第三方**：`CoolProp==6.6.0` → `CoolProp.HumidAirProp.HAPropsSI("H","T",T_K,"R",RH,"P",P_pa)` J/kg 干空气 `/1000`（`chedl_wrapper.py:864-890`）。
- **证据**：`cool_tower/merkel.py:40-185`。

### 13.2 风机功率
- **入口**：`calc_fan_power`（`fan_power.py:72-113`）；`POST /api/v1/cool-tower/fan-power`。
- **公式**：`P_fan_kW = Q_air_m3_s·Δp_total_pa/(η_fan·η_motor·1000)`。
- **来源**：docstring 写 SPEC §3.2.4.6、CTI 1492 经验值；`formula_ref="API_CTI_1492_§3.2.4.6"`（docstring / formula_ref 已统一）。
- **参数**：`Q_air_m3_s`（风机风量，m³/s，请求字段）、`Δp_total_pa`（风机全压升，Pa，请求字段）、`η_fan`（风机效率，无量纲，请求字段）、`η_motor`（电机效率，无量纲，请求字段）、`P_fan_kW`/`P`（风机轴功率/输入功率，kW，输出）、`1000`（W→kW 换算常数）。
- **第三方**：无。
- **证据**：`cool_tower/fan_power.py:72-113`。

### 13.3 换热负荷汇总
- **入口**：`aggregate_heat_duty`（`heat_aggregator.py:82-147`）；`POST /api/v1/cool-tower/heat-load-aggregator`。
- **作用**：按项目汇总换热器 duty。
- **算法**：SQL 对 `heat_results` 按 `exchanger_category` 分组 `SUM(duty)`、`COUNT(*)`，默认过滤 `exchanger_category IN ('SHELL_TUBE','PLATE')`、`sign_status IN (DRAFT,CHECKED)`；拒绝 `AIR_COOL`；`H_aggregate_kW=Σ各组 SUM`。
- **来源**：SPEC §3.2.4.5、SUP-007 §3.1；`formula_ref="API_521_§3.2.4.5"`。
- **参数**：`duty`（换热器热负荷，kW，来自 `heat_results.duty`）、`exchanger_category`（换热器类别：仅计入 SHELL_TUBE 与 PLATE，拒绝 AIR_COOL）、`sign_status`（校核状态：仅 DRAFT/CHECKED）、`H_aggregate_kW`（项目换热总负荷，kW，=Σ各组 SUM(duty)）、`COUNT(*)`（每组设备台数）；来源 DB `heat_results` + 请求过滤条件。
- **第三方**：无。
- **证据**：`cool_tower/heat_aggregator.py:82-147`。

### 13.4 冷却塔特性曲线
- **入口**：`calc_tower_curve_kav_l`（`tower_curve.py:69-101`）。
- **公式**：`KaV/L = C·(L/G)^(−m)`。
- **来源**：SPEC §3.2.4.2 / CTI ATC-105；典型 `C 1.0~2.0`、`m 0.6~0.8`（逆流）/`0.5~0.7`（横流）；`formula_ref="API_CTI_ATC-105_§3.2.4.2"`。
- **参数**：`C`（特性曲线系数，典型 1.0~2.0，来自 CONFIG/请求）、`m`（特性曲线指数，逆流 0.6~0.8 / 横流 0.5~0.7，来自 CONFIG/请求）、`L/G`（液气比，kg 水/kg 干空气）、`KaV/L`（冷却数，无量纲，输出）、`curve_source`（曲线来源：CTI 标准曲线 / MANUFACTURER 厂家曲线）。
- **第三方**：无。
- **证据**：`cool_tower/tower_curve.py:69-101`。

### 13.5 循环水量与水量平衡
- **入口**：`calc_water_flow`、`calc_water_balance`（`water_balance.py:141-249`）；`POST /api/v1/cool-tower/water-balance`。
- **公式**：循环水 `q_w_m3_s = H/(ρ_w·c_p,w·ΔT)`，`q_w_m3_h=q_w_m3_s·3600`；水量平衡 `E = q_w·ΔT·c_p,w/h_vap`；`D = drift_fraction·q_w`；`B = E/(cycle_ratio−1)−D`（负值截 0）；`M = E+D+B`。
- **来源**：SPEC §3.2.4.3/§3.2.4.4，§3.2.4.7 验收蒸发 ≤5%；`formula_ref="API_CTI_ATC-105_§3.2.4.3"` / `"…§3.2.4.4"`。
- **参数与缺省**（`water_balance.py:28-33`）：`H`（换热热负荷，kW，请求字段）、`ρ_w`（循环水密度，1000 kg/m³，常量）、`c_p,w`（循环水比热，4.187 kJ/(kg·K)，常量）、`h_vap`（水的汽化潜热，2400 kJ/kg，常量）、`cycle_ratio`（浓缩倍数，默认 4.0）、`drift_fraction`（风吹损失率/漂水率，默认 0.001，上限 0.1）、`ΔT`（进出塔水温差，K，请求字段）；公式符号：`q_w_m3_s`（循环水量，m³/s）、`q_w_m3_h`（循环水量，m³/h）、`E`（蒸发损失水量）、`D`（风吹损失水量）、`B`（排污损失水量，负值截 0）、`M`（总补水量 =E+D+B）。
- **第三方**：无。
- **证据**：`cool_tower/water_balance.py:141-249`。

---

## 14. 造价估算（cost_est）

### 14.1 六成法则（Six-Tenths Rule）
- **入口**：`calc_six_tenths_rule`（`cost_est/six_tenths_rule.py:55-88`）；`POST /api/v1/cost-est/six-tenths-rule/calculate`（`app/api/v1/cost_est.py:156-201`）。
- **公式**：`C2 = C1·(S2/S1)^n`，默认 `n=0.6`，有效域 `(0,1.5]`。
- **来源**：SPEC §3.2.8 第一项；`formula_ref="SIX_TENTHS_RULE_§3.2.8"`；注明误差 ±30%。
- **参数**：`C1`（基准规模下的已知成本，请求字段货币单位）、`C2`（目标规模下的估算成本，输出）、`S1`/`reference_scale`（基准规模参数，请求字段；当前 API 传 1）、`S2`/`target_scale`（目标规模参数，请求字段；当前 API 传 1）、`n`（规模指数/能力指数，默认 0.6，请求字段，有效域 (0,1.5]）。
- **第三方**：无。
- **证据**：`cost_est/six_tenths_rule.py:55-88`。

### 14.2 CEPCI 时间调整
- **入口**：`calc_cepci_adjustment`（`cepci_adjustment.py:55-80`）；`POST /api/v1/cost-est/cepci-adjustment/calculate`。
- **公式**：`ratio=CEPCI_target/CEPCI_reference`；`C_target=C_reference·ratio`。docstring 联合式 `C_target=C_base·(S_target/S_base)^0.6·(CEPCI_target/CEPCI_base)`。
- **来源**：SPEC §3.2.8 第二项；`formula_ref="CEPCI_ADJUSTMENT_§3.2.8"`；指数来自 CONFIG `cepci_index_series`。
- **参数**：`C_reference`（基准年份成本，请求字段）、`C_target`（调整后目标年份成本，输出）、`C_base`（docstring 联合式中的基准成本）、`CEPCI_reference`/`CEPCI_base`（基准年 CEPCI 指数，来自 CONFIG `cepci_index_series`）、`CEPCI_target`（目标年 CEPCI 指数，来自 CONFIG）、`ratio`（指数比 CEPCI_target/CEPCI_reference，无量纲）、`S_base`/`S_target`（docstring 联合式中基准/目标规模参数）、`0.6`（六成法则指数）、币种/年份（请求字段与 CONFIG 表字段）。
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
- **参数**：`C`（设备估算成本，输出）、`a`（成本关联式常数项，基础费用）、`b`（规模系数项前的乘数）、`n`（规模指数）、`S`/`scale_parameter`（设备规模参数，如直径 m / 容积 m³ / 面积 m² / 流量 m³/h / 功率 kW / L·D，须在 `valid_range` 内）、`equipment_type`（设备类型，决定查哪行系数：TOWER/VESSEL/HEAT_EXCHANGER/PUMP/COMPRESSOR/PIPING，请求字段）、`correlation_id`（关联式标识 `CC-{type}-v1`）、`valid_range`（S 的有效范围）。
- **第三方**：无。
- **证据**：`cost_est/cost_correlation_lookup.py:59-126`。

---

## 15. 公用工程汇总（util）

### 15.1 13 类公用工程 + 折标（`summary_service.py`）
- **入口**：`summarize`（`util/summary_service.py:29-109`）；`GET /api/v1/util/summary`、`/energy-consumption`、`/water-balance`（`app/api/v1/util.py:230-367`）。
- **作用**：13 类消耗按折标系数汇总 TOE 与标煤。
- **算法**：校验 13 类 key；缺省补 0；`toe_total += qty·toe_conversion_factor`；`standard_coal_total += qty·standard_coal_factor`。仅 6 个能源类参与折标：`ELECTRICITY`、4 类蒸汽（`STEAM_HP/MP/LP`、`CONDENSATE`）、`FUEL_GAS`；非能源跳过；系数由 `ToeConversionService.query_by_fuel_year_batch(db, fuel_types, year)` 查（默认 year=2026）；缺系数只告警跳过。
- **来源**：遵循 F-P1-015；API 注释称与 `toe_total` 口径一致。
- **参数**：`consumption_json`（13 类公用工程消耗量字典，键为类别 key，请求字段/UtilResults 行）、`toe_conversion_factor`（吨标油折标系数，toe/单位量）、`standard_coal_factor`（标煤折标系数，kgce/单位量）、`year`（折算系数适用年份，默认 2026）、`toe_total`（总折标油量，TOE，输出）、`standard_coal_total`（总折标煤量，输出）、`qty`（某类消耗量）；仅 6 个能源类参与：ELECTRICITY、STEAM_HP/MP/LP/CONDENSATE、FUEL_GAS（`ToeConversionService.query_by_fuel_year_batch` 查 CONFIG `ToeConversion` 表）。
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
- **参数**：6 类年消耗：`kWh`（年用电量，kWh）、`water_t_yr`（年用水量，t）、各水种 `t`（分水种水量）、`nm3`（工艺气体/燃料气标况体积，Nm³）、`low_temp_gj`（低温热回收量，GJ）、`steam_t_yr`/各压力等级 `t`（蒸汽量，t）；分类：气源/压力等级/水种/介质；CONFIG 系数 `e_toe`/`toe_factor`/`coal`/`w_toe`/`h_toe`（toe 与标煤折标系数）；`tolerance_pct_max`（与 XLS 参考值允许偏差，默认 2.0%）；XLS 参考值 `xls_reference.total_toe`；公式符号：`KWH_TO_MJ=3.6`（1 kWh=3.6 MJ）、`GJ_LOW_TEMP_TO_MJ=1000`（1 GJ=1000 MJ）、`TOE_TO_MJ=41.868`（1 toe=41.868 MJ）、`E_MJ`（电折标能耗，MJ）、`W_MJ`（水折标能耗，MJ）、`gas_toe_kg`/`gas_coal_kg`/`gas_MJ`（工艺气体折油 kg/折煤 kg/能量 MJ）、`low_temp_MJ`（低温热折能，MJ）、`fuel_gas_MJ`/`fuel_gas_nm3_yr`（燃料气折能 MJ、年用气 Nm³）、`steam_MJ`（蒸汽折能，MJ）、`annual_total_energy`（年总能耗，MJ）、`total_toe_kg`/`total_toe`（总折油 kg / toe）、`total_coal_kg`（总折煤 kg）、`tolerance_pct`（偏差百分比）；类型 `REFINING/ETHYLENE` 用电按 `EQUIVALENT_VALUE`（0.21 kg toe/kWh），其余 `EQUIVALENT`（0.086）。
- **第三方**：无。
- **证据**：`util/utility_energy_summary_service.py:59-143,197-347,387-480,511-1002`。

### 15.3 源模块 → 公用工程聚合（`source_aggregator.py`）
- **入口**：`aggregate_consumption`（`:158-191`）；`POST /api/v1/util/aggregate`。
- **公式**：泵（`:51-69`）`total_kWh += selected_motor_power_kw·8000`（取 CHECKED PumpResult）；换热（`:72-110`）时耗取 `output_json.steam_consumption_t` 或 `duty_legacy`，`annual_t=时耗·8000`，压力分级 `≥4.0 STEAM_HP`、`≥1.0 STEAM_MP`、`≥0.1 STEAM_LP`、否则 `CONDENSATE`；冷却塔（`:113-127`）`Σ water_flow_m3h·8000` → `COOLING_WATER`；明渠（`:130-147`）`Σ flow_rate·3600·8000`（按 ρ=1，m³/s→t/h）→ `MAKEUP_WATER`。默认年运行小时 `_DEFAULT_OPERATING_HOURS_PER_YEAR=8000`（`:48`，SPEC V1.4 §4.4）。
- **参数**：`selected_motor_power_kw`（泵配套电机功率，kW，来自 CHECKED 状态 PumpResult）、`steam_consumption_t`（换热器蒸汽时耗，t/h，来自 `output_json`）或 `duty_legacy`（换热负荷）、`water_flow_m3h`（冷却塔循环水量，m³/h）、`flow_rate`（明渠流量，m³/s）、`_DEFAULT_OPERATING_HOURS_PER_YEAR=8000`（默认年运行小时，h/a，常量；SPEC V1.4 §4.4）、`total_kWh`（泵年耗电量，kWh）、`annual_t`（设备年消耗量，t）、`STEAM_HP/MP/LP/CONDENSATE`（蒸汽压力分级：≥4.0 MPa 高压、≥1.0 MPa 中压、≥0.1 MPa 低压、否则凝液）、`COOLING_WATER`/`MAKEUP_WATER`（循环水/补水类别键）、`ρ=1`（水密度取 1 t/m³ 换算 m³/s→t/h）。
- **证据**：`util/source_aggregator.py:48-191`。

### 15.4 TOE 默认系数与年用电接口换算（`toe_conversion_service.py`）
- **入口**：`seed_defaults` / 查询方法（`:36-171`）；`POST /api/v1/util/power-items`、`fuel-gas-items`、`heat-exchange-items`、`gas-media-items`、`low-temp-heat-items`（`util.py:464-486`）。
- **默认系数** `(toe_conversion_factor, standard_coal_factor)`：`GAS(1.0000,1.2143)`、`DIESEL(1.4571,1.7714)`、`COAL(0.7143,0.8667)`、`STEAM(0.1429,0.1714)`、`ELECTRICITY(0.1229,0.1486)`、`OTHER(1.0000,1.2143)`，`effective_year=2026`，来源文本 `"GB 2589-2020 / 综合能耗计算通则"`；查询含生效期过滤 + 过期告警。
- **API 年消耗派生**：电 `motor_power_kw·operating_hours·load_factor`；燃料气 `consumption_nm3_h·operating_hours`；蒸汽 `steam_consumption_t_h·operating_hours`（覆盖值偏差 >0.5% 报 422 `ANNUAL_CONSUMPTION_OVERRIDE_REJECTED`，`util.py:662-680`）；工艺气体 `consumption_nm3_h·hours`；低温热 `heat_recovery_gj_h·hours`。
- **来源**：GB 2589-2020（默认表注释）；T1/T2/T3 派生见 API 注释。
- **参数**：各系数 `(toe_conversion_factor, standard_coal_factor)`（单位消耗的折油/折煤系数，来自 `ToeConversion` CONFIG 表）：GAS(1.0000,1.2143)、DIESEL(1.4571,1.7714)、COAL(0.7143,0.8667)、STEAM(0.1429,0.1714)、ELECTRICITY(0.1229,0.1486)、OTHER(1.0000,1.2143)，`effective_year=2026`；设备时耗：`motor_power_kw`（电机功率，kW）、`consumption_nm3_h`（燃料气/工艺气体时耗，Nm³/h）、`steam_consumption_t_h`（蒸汽时耗，t/h）、`heat_recovery_gj_h`（低温热回收时耗，GJ/h）；`operating_hours`（年运行小时，h）、`load_factor`（负荷率，无量纲）、`annual_consumption`（派生年消耗量：电=功率×小时×负荷率，其余=时耗×小时）；覆盖值偏差 >0.5% 报 422 `ANNUAL_CONSUMPTION_OVERRIDE_REJECTED`。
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
- **参数**：`Tb_C`（常压沸点，°C，来自 ASTM D86/D2887 或用户输入，范围 (−100,800)）、`SG`（相对密度 15.6/15.6°C，无量纲，范围 (0.5,1.2)，输入/切割缺省 0.85）、`T_C`（求蒸汽压的温度，°C）、`Tb_R`/`Tb_K`（沸点 °R / K）、`Tr`（对比温度 Tb_K/Tc_K 或 (T_C+273.15)/Tc_K，无量纲）、`Tc_K`（临界温度，K）、`Pc_bar`/`Pc_MPa`（临界压力，bar/MPa）、`a,b,c`（RD80 关联式系数，三组分别用于 MW/Tc/Pc）、`θ`（RD80 物性估算值占位：MW g/mol、Tc °R、Pc psia）、`MW`（分子量，g/mol，输出）、`f0(Tr)`/`f1(Tr)`（Kesler-Lee 偏心因子与蒸汽压函数）、`ω`（偏心因子，无量纲，输出）、`ln Pr`（对比蒸气压的自然对数）、`P`（蒸汽压，MPa）；切割 `cut_fraction` 的宽度默认 25°C、每段取中点 `estimate(mid,sg)`。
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
- **参数**：`material`（材料牌号，内置 5 种：A106-GrB、A53-GrB、304-SS、316-SS、A240-304L，请求字段）、`T`（设计温度，°C，请求字段）、`stress`（插值得到的许用应力，MPa，输出）、`T_prev`/`T_next`（温度表相邻节点 38/100/200/300/400/500°C）、`y_prev`/`y_next`（对应节点的许用应力，MPa，来自 `_ASME_B31_3_A1`）；超温度表范围返回 422。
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
- **参数**：`mol_frac_i`（组分 i 原始摩尔分数，请求字段）、`norm_i`（归一化后摩尔分数）、`MW_i`（组分 i 分子量）、`HHV_i`/`LHV_i`（组分 i 高位/低位热值）、`MW_mix`（混合气平均分子量，kg/kmol）、`HHV`/`LHV`（混合气高位/低位热值，MJ/kmol）、`C`/`H`/`S`/`O`/`N`（燃料分子中碳、氢、硫、氧、氮原子数）、`O2_stoich`（理论需氧量 kmol O2/kmol 燃料，Mendeleev 式 C+H/4+S−O/2）、`CO2`/`H2O`/`SO2`/`N2`（燃烧产物理论量）、`_INERT_PRODUCTS`（惰性产物补充项）、`air`（理论空气量）、`_AIR_O2_FRACTION=0.20946`/`_AIR_N2_FRACTION=0.79054`（空气中 O2/N2 体积分数）、`N2_from_air`（随空气带入 N2）、`excess_air_pct`（过量空气百分比，请求字段）、`excess_O2`（过量氧量）、`product_MW`（烟气平均分子量，g/mol）、`SCF_PER_KMOL=836.6`（1 kmol 标况体积 ft³）、`SM3_PER_KMOL=836.6×0.0283168`（1 kmol 标况体积 m³）、`BTU_PER_KJ=1/1.05506`（kJ→Btu 换算）、`HHV_MJ/SM3`（体积高位热值，MJ/Sm³）、`HHV_BTU/scf`（体积高位热值，Btu/scf）；基准 60°F、14.696 psia。
- **第三方**：无（纯 python）/ 数据表硬编码。
- **证据**：`common_service.py:266-450`。

### 16.6 压力单位换算（`pressure_unit.py`）
- **入口**：`:46-94`。
- **公式**：`STANDARD_ATMOSPHERE_PA = 101325.0`、`PA_PER_MPA = 1e6`；`MPaG = (Pa_abs − atm)/1e6`；`Pa_abs = MPaG·1e6 + atm`；`Pa_abs = kPa_abs·1000`；`Pa_abs = kPa_gauge·1000 + atm`。
- **参数**：`Pa_abs`（绝对压力，Pa）、`MPaG`（兆帕表压，MPa(g)）、`kPa_abs`（千帕绝压，kPa(a)）、`kPa_gauge`（千帕表压，kPa(g)）、`atm`/`STANDARD_ATMOSPHERE_PA=101325.0`（标准大气压，Pa，常量）、`PA_PER_MPA=1e6`（1 MPa=10⁶ Pa，常量）、`1000`（kPa→Pa 换算常数）。
- **来源**：标准大气压 101325 Pa；代码常量。
- **证据**：`pressure_unit.py:46-94`。

### 16.7 大气压与气象基准（`atmosphere.py`）
- **入口**：`bedd_pressure_kpa` 等（`:116-279`）。
- **作用**：从 BEDD 读大气压与温湿度基准，供后续计算统一到 Pa / °C / %。
- **算法**：从 `bedd_json["meteorology"]["pressure"]` 读 kPa（不认扁平键）；缺/非法/≤0 返回 `None`；`atmosphere_pa = kpa·1000`，否则 `101325`；`resolve_atmosphere_basis` 返回 `(Pa, "PROJECT_BEDD"|"STANDARD")`；温度拒 ≤ −273.15°C；湿度限 [0,100]；`PA_PER_KPA = 1000.0`（`:79`）。
- **来源**：标准大气压 101325 Pa；BEDD 项目气象数据。
- **参数**：`bedd_json.meteorology.pressure`（项目基础设计数据中的大气压，kPa，缺失/非法/≤0 返回 None 并回退 101325 Pa）、`atmosphere_pa`（换算得到的大气压，Pa）、`PA_PER_KPA=1000.0`（kPa→Pa 换算常量）、`resolve_atmosphere_basis` 返回的 basis（来源标记 `PROJECT_BEDD` 或 `STANDARD`）、温度（°C，须 > −273.15）、湿度（%，范围 0~100）。
- **证据**：`atmosphere.py:79,116-279`。

### 16.8 US 显示单位换算（`unit_conversion.py`）
- **入口**：`:61-100`。
- **公式**：`display = canonical·factor + offset`；写回 `canonical = (display − offset)/factor`。
- **换算表** `US_DISPLAY`：压力/背压 `(1/PSI_IN_KPA, 0, "psi")`、温度 `(9/5, +32, "degF")`、风速 `(1/FT_IN_M, "ft/s")`、海拔 `(1/FT_IN_M, "ft")`、降雨等 `(1/(IN_IN_M·1000), "in/a")`；常量 `PSI_IN_KPA = 6.894757293168361`、`FT_IN_M = 0.3048`、`IN_IN_M = 0.0254`。
- **参数**：`display`（界面显示值，US 单位）、`canonical`（内部标准 SI 值）、`factor`（显示值/标准值比例系数）、`offset`（显示值偏移量，如温度 +32）、`PSI_IN_KPA=6.894757293168361`（1 psi 对应的 kPa，常量）、`FT_IN_M=0.3048`（1 ft 对应的 m，常量）、`IN_IN_M=0.0254`（1 in 对应的 m，常量）、`US_DISPLAY`（换算表：压力/背压 psi、温度 degF、风速 ft/s、海拔 ft、降雨 in/a 等）；公式符号：`display=canonical·factor+offset`，反算 `canonical=(display−offset)/factor`。
- **来源**：SPEC §7.5；SI/US 定义换算。
- **证据**：`unit_conversion.py:61-100`。

### 16.9 其他
- **`coefficient_service.py`**：系数配置 CRUD 与种子（`category3_defaults.json`），无计算公式。
- **`app/services/chedl_wrapper.py`**：`fluids / CoolProp / thermo` 统一封装与 fallback，见 §8.1 与 §0.1。
- **`app/services/calc_lineage.py`**：结果落库血缘/哈希收口（`finalize_calc_record`），非物性计算。
- **`app/services/common/` 其他文件**：单位/常量辅助，无独立公式。
