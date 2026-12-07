"""压力单位口径（**单一真源** · 批 K · K-1）。

## 为什么要有这个模块

`streams.press` 的权威口径**早就定了 = MPaG（表压）**：

- spec `PCS-DICT-007-SUP-011` §4.4：`pressure_mpag → press`
- ORM 注释（`app/models/project.py`）：`press` = "MPaG"
- schema 描述（`app/schemas/stream.py`）："压力 MPaG"
- 前端标签（`StreamBasicTab.tsx` / `StreamManualWizardPage.tsx`）："压力 MPaG"

⇒ ⇒ ⇒ **不是契约争议** ⇒ ⇒ ⇒ 是**代码有 5 处违反它**（批 K 修）：

| 旧行为 | 位置 | 违反 |
|---|---|---|
| 导入写 **kPa** | `import_service._pa_to_kpa` | 小 1000 倍 |
| 手填按 **kPa** 折算 | `stream_service._to_parsed_stream` | 小 1000 倍 |
| 管道读 **MPaG 当 Pa** | `api/v1/pipe.py` | 大 10⁶ 倍 |
| 管道落库写 **Pa 进 MPaG 列** | `pipe/pipe_chain_persist.py` | 大 10⁶ 倍 |
| 管道工况把 **Pa 直接当 MPaG** | `pipe/pipe_chain_persist.py` | 口径含糊 |

## 本模块的三条不变量

1. **存储层**（`streams.press` / `stream_state_points.press`）= **MPaG 表压**；
2. **API 请求体** `press` = **MPaG 表压**（手填路径原样落库 ⇒ 无歧义）；
3. **内部 SI**（`ParsedStream.pressure_pa`）= **绝对压力 Pa**
   ⇒ ⇒ ⇒ 解析器内部一律绝对 ⇒ ⇒ ⇒ 「压力 ≤ 0 ⇒ 绝对真空」等既有冲突规则**语义不变**。

⇒ 换算只在**两个边界**发生：落库边界（绝对 Pa ⇒ 表压 MPaG）· 读取边界（表压 MPaG ⇒ 绝对 Pa）。

## 大气压常量

`STANDARD_ATMOSPHERE_PA = 101325.0`（标准大气压 101.325 kPa）
⇒ ⇒ ⇒ 绝对压力 ⇒ 表压 的换算减去它。

⚠️ **用的是标准大气压，不是站点海拔气压** ⇒ 现场大气压 ≠ 标准时会有偏差
⇒ ⇒ ⇒ 已登记为已知限制（本批不读 `meteorology.pressure` 配置）。
"""

from __future__ import annotations

#: 标准大气压 Pa（= 101.325 kPa）。
STANDARD_ATMOSPHERE_PA: float = 101325.0

#: Pa → MPa 的除数。
PA_PER_MPA: float = 1_000_000.0


def pa_abs_to_mpag_gauge(pa_abs: float) -> float:
    """**绝对压力 Pa** → **表压 MPaG**。

    ⇒ 表压 = (绝对压力 − 标准大气压) / 10⁶
    """
    return (pa_abs - STANDARD_ATMOSPHERE_PA) / PA_PER_MPA


def mpag_gauge_to_pa_abs(mpag_gauge: float) -> float:
    """**表压 MPaG** → **绝对压力 Pa**。

    ⇒ 绝对压力 = 表压 × 10⁶ + 标准大气压
    """
    return mpag_gauge * PA_PER_MPA + STANDARD_ATMOSPHERE_PA


def kpa_abs_to_pa_abs(kpa_abs: float) -> float:
    """绝对压力 kPa → 绝对压力 Pa。"""
    return kpa_abs * 1000.0


def kpa_gauge_to_pa_abs(kpa_gauge: float) -> float:
    """**表压 kPa** → **绝对压力 Pa**（内部 SI 一律绝对）。"""
    return kpa_gauge * 1000.0 + STANDARD_ATMOSPHERE_PA
