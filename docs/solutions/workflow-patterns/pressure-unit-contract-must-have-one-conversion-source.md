---
module: pcs-backend 的压力单位（`streams.press` / `stream_state_points.press`）
date: 2026-12-08
problem_type: workflow_pattern
component: backend
severity: high
symptoms:
  - "同一个物理压力，在**五条不同的路径**上落库值差 **10³ ~ 10⁶ 倍**（有的当 kPa · 有的当 Pa · 有的除 1e6）⇒ ⇒ ⇒ 而**没有任何一条规则抓得到**（规则判的是换算**之后**的值）"
  - "字段标签、ORM 注释、schema description、前端标签**全都写 MPaG**（spec `PCS-DICT-007-SUP-011` §4.4）⇒ ⇒ ⇒ **契约早就是 MPaG** ⇒ ⇒ ⇒ 五处代码各自在违约 ⇒ ⇒ ⇒ 读代码的人看不出来"
  - "内部 SI（`ParsedStream.pressure_pa`）**到底该是绝对还是表压**没人定 ⇒ ⇒ ⇒ 每加一条路径就多一次猜测 ⇒ ⇒ ⇒ 冲突规则（SIM-V03 ≤100 MPa）的语义跟着漂"
root_cause: multiple_unit_assumptions_without_single_conversion_source
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - backend
  - api_contract
  - frontend
tags:
  - unit-contract
  - import
  - stream
---

# 压力单位：契约只写在标签上 ⇒ 代码可以各写各的

> **一句话**：单位的权威口径**必须是一段可执行的代码**（单一换算真源），
> 而不是散落在标签 / 注释 / schema 描述里的**文字**。

## 背景

`streams.press` 的口径在**五个地方**都写着「MPaG（表压）」——
ORM 列注释 · schema description · OpenAPI · 前端表单标签 · SPEC 字典
⇒ ⇒ ⇒ **看起来毫无争议**。

但**代码**里五处各写各的：

| 落点 | 此前**当成** | 实际契约 | 差 |
|---|---|---|---|
| `import_service._pa_to_kpa` | kPa | MPaG | **10³ 倍** |
| `stream_service._to_parsed_stream` | kPa | MPaG | **10³ 倍** |
| `stream_service._to_parsed_state_point` | kPa | MPaG | **10³ 倍** |
| `pipe.py`（读源流 `press` 当入口压力）| Pa | MPaG | **10⁶ 倍** |
| `pipe_chain_persist`（`norm_oper_press` 等）| Pa ÷ 1e6 | MPaG 表压 | 差一个大气压 |

⚠️ **为什么没人发现**：冲突规则判的是**换算后**的 Pa
⇒ ⇒ ⇒ 「换错了」这件事在规则看来**完全合法** ⇒ ⇒ ⇒ 绿灯一路到底。

## 处置

### ① 一段代码当唯一真源

`app/services/pressure_unit.py`：

```python
STANDARD_ATMOSPHERE_PA: float = 101325.0
PA_PER_MPA: float = 1_000_000.0

def pa_abs_to_mpag_gauge(pa_abs: float) -> float: ...
def mpag_gauge_to_pa_abs(mpag_gauge: float) -> float: ...
def kpa_abs_to_pa_abs(kpa_abs: float) -> float: ...
def kpa_gauge_to_pa_abs(kpa_gauge: float) -> float: ...
```

⇒ ⇒ ⇒ **任何新路径**只许调这四个函数 ⇒ ⇒ ⇒ 不许再手写 `* 1000` / `/ 1e6`。

### ② 三条不变量（写进 docstring + 测试）

1. **存储** = **MPaG 表压**；
2. **API 请求体** = **MPaG 表压**；
3. **内部 SI** = **绝对压力 Pa**。

⚠️ **第 3 条是刻意选的**：内部 SI 若也用表压 ⇒ ⇒ ⇒
「绝对压力 0.1 MPa」会变成「表压 0.1 MPa」⇒ ⇒ ⇒
**低于大气压的工况会算出负的绝对压力** ⇒ ⇒ ⇒
SIM-E02（`≤ 0` ⇒ BLOCK）会**误报** ⇒ ⇒ ⇒ **得放宽规则**（⇒ ⇒ ⇒ 规则语义漂移）。
⇒ ⇒ ⇒ 选「内部绝对」⇒ ⇒ ⇒ **既有规则一字不改**。

### ③ 转换只发生在**两个边界**

- **落库边界**（绝对 Pa → 表压 MPaG）：导入预览条目 · 管道出口流；
- **读取边界**（表压 MPaG → 绝对 Pa）：手动录入 · 状态点 · 管道入口。

⇒ ⇒ ⇒ 中间的业务代码**只碰绝对 Pa** ⇒ ⇒ ⇒ 不用各自判断口径。

### ④ 棘轮钉住**两个边界 + 换算本身**

`tests/services/test_pressure_unit_contract.py`（20 例）+
`tests/services/pipe/test_pipe_chain.py`（2 例 API 端到端）
⇒ ⇒ ⇒ 变异自证：把 `mpag_gauge_to_pa_abs` 改成 `* 1e3` ⇒ ⇒ ⇒ **多例红**。

### ⑤ ⚠️ **夹具棘轮**（这一条挡住本批 **56 处 kPa 残留**）

改完口径第一次跑默认车道 ⇒ ⇒ ⇒ **84 例红** ⇒ ⇒ ⇒ 根因**不是代码**，
是**测试夹具**写着 kPa 时代的值（`200` / `200_000`）⇒ ⇒ ⇒ 一个一个改太慢
⇒ ⇒ ⇒ **下一次还会有人写**。

⇒ ⇒ ⇒ 故加一条**元棘轮**（`test_no_test_fixture_carries_a_kpa_scale_pressure`）：
**扫描 `tests/**/*.py`** ⇒ ⇒ ⇒ 任何 `press=<数字>` **> 100** 的
（= 超出 SIM-V03 上限）**必须显式标注越界意图**（同行含 `SIM-V03` / `越界`）
⇒ ⇒ ⇒ 否则判红 ⇒ ⇒ ⇒ **kPa 残留当场被抓住**，而不是等 84 例红才发现。

⚠️ **它挡的是「量级」不是「语义」** ⇒ ⇒ ⇒ 真要写一个 200 MPa 的夹具
⇒ ⇒ ⇒ **必须写明越界意图**（这一句就是它的全部意义）。

## ⚠️ 连带结论（**别只记住正面**）

1. ⚠️ **改口径会撞存量调用方**：手填 `press=200`（本意 kPa = 0.2 MPa）
   ⇒ ⇒ ⇒ 新口径下是 **200 MPa** ⇒ ⇒ ⇒ SIM-V03（≤100 MPa）**BLOCK**
   ⇒ ⇒ ⇒ 这是**故意**的（契约一直是 MPaG）⇒ ⇒ ⇒ 但**必须登记**；
   ⚠️ **实测代价**：本仓 **56 处夹具**是 kPa 时代的 ⇒ ⇒ ⇒ **84 例红**
   ⇒ ⇒ ⇒ 改法 = 夹具值换算成 MPaG（`200` ⇒ `0.2`）**并逐处留注释**
   ⇒ ⇒ ⇒ **不是**改断言、**不是**放宽规则；
2. ⚠️ **标准大气压写死 101325 Pa** ⇒ ⇒ ⇒ 站点的 `meteorology.pressure`
   （海拔修正）**不参与** ⇒ ⇒ ⇒ 现场大气压 ≠ 标准时**有偏差** ⇒ 登记；
3. ⚠️ **PRO/II 的 `.inp` 单位靠 `DIMENSION … STDPRES=` 反推**
   ⇒ ⇒ ⇒ `.inp` 缺声明时**可以查 `.out`**（它回显同一行）
   ⇒ ⇒ ⇒ 两边都没有 ⇒ ⇒ ⇒ 回落 kPa + **警告**（**不猜**）;

## 关联

- 代码：`pcs-backend/app/services/pressure_unit.py` ·
  `import_service.py` · `stream_service.py` · `excel_parser.py` ·
  `api/v1/pipe.py` · `services/pipe/pipe_chain_persist.py`；
- 计划：`docs/superpowers/plans/2026-12-08-batch-k-residuals.md`（K-1 · K-5）；
- 口径登记：`docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md` §6.3；
- 相关解法：`docs/solutions/workflow-patterns/commit-gate-must-read-preview-stored-report.md`
  （同一个批次的另一条：**契约要落在可执行的地方**）。
