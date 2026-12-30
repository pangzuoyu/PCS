#!/usr/bin/env python3
"""词表一致性审计闸（TODO-046 · TODO-055 · TODO-062 · 清理计划 §1.3 · D6-A）。

## 为什么要有它

本仓的「记录类型」「配置资产类型」有**三份**清单，而且**互相不一致**：

| # | 清单 | 位置 | 写进库的值 |
|---|---|---|---|
| ① | `RECORD_TYPE_REGISTRY` | `app/services/calc_lineage.py` | 注册表**键** |
| ② | `cia_engine.REGISTRY` | `app/services/cia_engine.py` | 反向传播路由的**键** |
| ③ | `TABLE_CAPABILITIES` | `app/services/edit_guard.py` | 同 ① |

而**写库那一侧**（`app/services/lineage.py`）写的是 **`record.__class__.__name__`**
⇒ ⇒ ⇒ 键**必须**是**类名**才匹配得上。

⇒ 2026-11-10 实测：`RECORD_TYPE_REGISTRY` 的键有 **5 个不是类名**
（`cv_result` / `restriction_result` / `flare_system_result` /
`cooling_tower_result` / `psychro_result`）
⇒ ⇒ ⇒ 那 5 个类型的**血缘行永远查不到**（`lineage_registry.py` 只能绕开
⇒ ⇒ ⇒ 用 `model.__name__` 派生 ⇒ ⇒ ⇒ 等于「键」这个概念在两处不是一个东西）。

⚠️ 而且这类漂移**没有任何闸门能发现** ⇒ ⇒ ⇒ 词表会继续漂 ⇒ ⇒ ⇒
本脚本就是那道闸。

## 闸门判什么（4 条 · 任一不满足 ⇒ 退出码 1）

| # | 检查 | 越界的样子 |
|---|---|---|
| C1 | `app/models/**` 的 `default` / `server_default` **裸串词表**逐条登记 | 新增一个裸串而**没登记** ⇒ 词表静默膨胀 |
| C2 | `RECORD_TYPE_REGISTRY` 的键 **== 值（类名）** | `cv_result: CvResult` ⇒ 键与写库值不同形 |
| C3 | `cia_engine.REGISTRY` 的键 **== 值（类名）** | `config_asset: ConfigAsset` ⇒ 路由**永远查不到** |
| C4 | `TABLE_CAPABILITIES` 的键 **== 它引用的注册表键** | 键与 `RECORD_TYPE_REGISTRY[...]` 里的字符串不同形 |

⚠️ **C1 是「不许涨」的棘轮**：新增裸串 ⇒ 必须**有意**登记（并写下它属哪套词表）
⇒ ⇒ ⇒ 词表不会在没人注意的时候变大。

⚠️ **C2/C3/C4 是「形状」检查**，不是「值域」检查 ⇒ ⇒ ⇒ 它们只断
「键与写库那一侧是否**逐字同形**」⇒ ⇒ ⇒ 值的**业务合法性**由各族的枚举守卫管。

## 为什么用 **AST** 而不是 import

① 脚本要能被 **纯 `python3`** 跑（`check_docs_complete.sh` 在没有后端 venv 的机器上
⇒ ⇒ ⇒ 会退化成 `python3`）⇒ ⇒ ⇒ import `app.*` 会 **ModuleNotFoundError**；
② import 会**执行**被审计的模块 ⇒ ⇒ ⇒ 审计脚本自己有副作用 ⇒ ⇒ ⇒ 不可信。

⇒ ⇒ ⇒ 一律 AST 静态解析 ⇒ ⇒ ⇒ 无依赖、无副作用、跨机器一致。

## 用法

    python3 scripts/check_vocab_consistency.py          # 退出码 0 = 词表一致
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND = REPO_ROOT / "pcs-backend"
APP = BACKEND / "app"

# ---------------------------------------------------------------------------
# C1 · 裸串词表（**已登记** ⇒ 不许涨）
# ---------------------------------------------------------------------------
#
# ⚠️ 这张表是**棘轮**不是快照：删一条 = 有人**有意**去掉了那个默认值
# ⇒ ⇒ ⇒ 该条从表里删掉（否则「登记了但没人用」也漂）。
#
# 「词表值」= 模型列上 `default="X"` / `server_default="X"` 的**字符串字面量**
# ⇒ ⇒ ⇒ 数字 / `text(...)` / `func.now()` **不算**（它们不是词表）。
#
# 每条都要写**它属哪套词表** ⇒ ⇒ ⇒ 这样「这个值从哪来」不是靠记忆。

ALLOWED_BARE_VOCAB: dict[str, str] = {
    # —— 非词表（占位 / 数值 / 版本号）——
    "": "空串占位（不是词表）",
    "-": "占位符（不是词表）",
    "1": "数值（不是词表）",
    "8000": "数值默认（不是词表）",
    "2019": "数值默认（不是词表）",
    "false": "布尔字面量（不是词表）",
    "0.1.0": "版本号（不是词表）",
    "v1": "版本号（不是词表）",
    "TOE-V1.0": "版本号（不是词表）",
    "USD": "币种码（不是枚举词表）",
    "RMB": "币种码（不是枚举词表）",
    "NA": "容差状态 NA/OK/EXCEEDED 族（util.py）",
    "API_521": "标准族代码（不是枚举词表）",
    "ASHRAE_FUND_2021": "标准族代码（不是枚举词表）",
    "CTI_ATC_105": "标准族代码（不是枚举词表）",
    "IEC_60534": "标准族代码（不是枚举词表）",
    "GPSA_FIG_23_2": "标准族代码（calc.py · 气体热值标准档）",
    "GAS_HEATING_VALUE": "计算类型族（calc.py · 气体热值）",
    "PSV_BREATHING_VALVE": "计算类型族（calc.py · PSV 呼吸阀选型）",
    "API2000_NORMAL_VENTING": "计算类型族（calc.py · API 2000 正常/热呼吸）",
    "API2000_WETTED_AREA": "计算类型族（calc.py · API 2000 润湿面积）",
    "API2000_EMERGENCY": "计算类型族（calc.py · API 2000 紧急泄放）",
    "AS1210_OVERPRESSURE": "计算类型族（calc.py · AS 1210 超压）",
    "PIPE_LINE_SIZING": "计算类型族（calc.py · 单相管线水力计算）",
    "PIPE_LINKED_LINES": "计算类型族（calc.py · 串联管线水力计算）",
    "PIPE_EATON_HOLDUP": "计算类型族（calc.py · Eaton 持液率）",
    "PIPE_CUNLIFFE_SLUG_CATCHER": "计算类型族（calc.py · Cunliffe 集液器）",
    "PIPE_API14E_EROSION": "计算类型族（calc.py · API14E 冲蚀速度）",
    "PIPE_API14E_PRESSURE_DROP": "计算类型族（calc.py · API14E 压降）",
    "PIPE_SALAMA_VENKATESH": "计算类型族（calc.py · Salama-Venkatesh 冲蚀速度）",
    "PIPE_API14E_PIPE_SIZE": "计算类型族（calc.py · API14E 最小管径）",
    "PIPE_API14E_PIPE_CHAIN": "计算类型族（calc.py · API14E 选径链）",
    "PIPE_BEGGS_BRILL": "计算类型族（calc.py · Beggs-Brill 持液率）",
    "PIPE_WALL_THICKNESS_SEAMLESS": "计算类型族（calc.py · 无缝管壁厚）",
    "PIPE_WALL_THICKNESS_WELDED": "计算类型族（calc.py · 焊接管壁厚）",
    "PIPE_NET_SURGE_PRESSURE": "计算类型族（calc.py · 管道浪涌压力）",
    "SEP_THREE_PHASE_SEPARATOR": "计算类型族（calc.py · 三相分离器）",
    "CV_AS_2360_LIMIT": "计算类型族（calc.py · AS 2360 限制压差）",
    "CV_AS_2360_SIZING": "计算类型族（calc.py · AS 2360 选型）",
    "RESTRICTION_HEM": "计算类型族（calc.py · 限流装置 HEM）",
    "COOL_TOWER_TOWER_CURVE": "计算类型族（calc.py · 冷却塔特性曲线）",
    "CREATOR_ONLY": "可见性族（report.py）",
    "LOW": "优先级族（pms.py）",
    "NATURAL_GAS": "流体族（util.py）",
    "CALCULATION": "来源族（util.py · EXCEL_REFERENCE / XLS_REFERENCE 同一族）",
    "MANUAL": "来源族（util.py / project.py · 同上）",
    "ACTIVE": "状态族（config_domain / equipment / system）",
    "DRAFT": "状态族（config_domain / report / pipe_code_template / stream_symbol）",
    "NOT_STARTED": "状态族（system.py · 任务状态）",
    "QUEUED": "状态族（report.py · 任务状态）",
    "SUCCEEDED": "状态族（report.py · 任务状态）",
}


def _bare_vocab_hits() -> list[tuple[str, str, str]]:
    """扫 `app/models/**` 的 `default` / `server_default` 字符串字面量。

    ⇒ ⇒ ⇒ 返回 `(文件相对路径, 行号, 值)` 三元组列表。
    """
    hits: list[tuple[str, str, str]] = []
    for path in sorted((APP / "models").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if func not in ("mapped_column", "Column"):
                continue
            for kw in node.keywords:
                if kw.arg not in ("default", "server_default"):
                    continue
                if not (isinstance(kw.value, ast.Constant)
                        and isinstance(kw.value.value, str)):
                    continue
                rel = path.relative_to(REPO_ROOT).as_posix()
                hits.append((rel, str(node.lineno), kw.value.value))
    return hits


def check_c1() -> list[str]:
    """C1 · 裸串词表必须逐条登记（不许涨）。"""
    problems: list[str] = []
    hits = _bare_vocab_hits()
    values = sorted({v for _, _, v in hits})
    for value in values:
        if value not in ALLOWED_BARE_VOCAB:
            where = sorted({f"{f}:{ln}" for f, ln, v in hits if v == value})
            problems.append(
                f"C1 裸串词表越界：{value!r} 未登记 ⇒ ⇒ ⇒ 用处 "
                f"{', '.join(where)} ⇒ ⇒ ⇒ 把它登记进 "
                f"ALLOWED_BARE_VOCAB（或改用枚举）"
            )
    stale = sorted(set(ALLOWED_BARE_VOCAB) - set(values))
    if stale:
        print(
            f"[WARN] C1 登记里有**已不再使用**的条目（删掉登记即静默）："
            f"{', '.join(repr(s) for s in stale)}"
        )
    print(f"[INFO] C1 裸串词表：{len(values)} 个取值 · {len(hits)} 处使用")
    return problems


# ---------------------------------------------------------------------------
# C2 / C3 / C4 · 注册表键 == 类名（**逐字同形**）
# ---------------------------------------------------------------------------


def _dict_literal_items(path: Path, var_name: str) -> dict[str, ast.expr] | None:
    """取模块级 `VAR = { "key": <值节点>, ... }` 的键 → 值节点。

    ⚠️ 只取**字面量键**（`ast.Constant`）⇒ ⇒ ⇒ 动态键（`f(...)`）不参与审计
    ⇒ ⇒ ⇒ 审计不会因「键是算出来的」而误报。
    """
    if not path.exists():
        return None
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        # ⚠️ 注册表都是**带注解**的赋值（`X: dict[str, type] = {...}`）
        # ⇒ ⇒ ⇒ `ast.AnnAssign` **不是** `ast.Assign` ⇒ ⇒ ⇒ 两种都要认。
        if isinstance(node, ast.AnnAssign):
            target_name = getattr(node.target, "id", None)
            value = node.value
        elif isinstance(node, ast.Assign):
            target_name = next(
                (t.id for t in node.targets if isinstance(t, ast.Name)), None
            )
            value = node.value
        else:
            continue
        if target_name != var_name:
            continue
        if not isinstance(value, ast.Dict):
            return None
        out: dict[str, ast.expr] = {}
        for k, v in zip(value.keys, value.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                out[k.value] = v
        return out
    return None


def _registry_ref_key(value: ast.expr) -> str | None:
    """从值节点里取出 `RECORD_TYPE_REGISTRY["<key>"]` 的 `<key>`。

    ⚠️ 两种形态都要认：
    - 直接下标：`RECORD_TYPE_REGISTRY["X"]`
    - 构造调用：`TableCapability(model=RECORD_TYPE_REGISTRY["X"], …)`
    """
    node = value
    if isinstance(node, ast.Call):
        func = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if func not in ("TableCapability",):
            return None
        model_kw = next((kw.value for kw in node.keywords if kw.arg == "model"), None)
        if model_kw is None:
            return None
        node = model_kw
    if not isinstance(node, ast.Subscript):
        return None
    if getattr(node.value, "id", None) != "RECORD_TYPE_REGISTRY":
        return None
    sl = node.slice
    if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
        return sl.value
    return None


def _check_registry_keys(
    label: str,
    path: Path,
    var_name: str,
    *,
    value_form: str,
) -> list[str]:
    """断「键 == 值」。

    - `value_form="name"` ⇒ 值的源码就是**类名** ⇒ 键必须与之逐字相同
    - `value_form="registry"` ⇒ 值引用 `RECORD_TYPE_REGISTRY["<key>"]` ⇒
      键必须与 `<key>` 逐字相同
    """
    mapping = _dict_literal_items(path, var_name)
    if mapping is None:
        return [f"{label} · 没找到 `{var_name}` 的字面量字典 ⇒ ⇒ ⇒ 审计**失效**（假绿）"]
    problems: list[str] = []
    for key, value_node in sorted(mapping.items()):
        if value_form == "name":
            expected = ast.unparse(value_node)
        elif value_form == "registry":
            expected = _registry_ref_key(value_node)
            if expected is None:
                problems.append(
                    f"{label} · 键 {key!r} 的值 {ast.unparse(value_node)!r} 不是"
                    f"`RECORD_TYPE_REGISTRY[...]` 形态 ⇒ ⇒ ⇒ 审计不到它"
                )
                continue
        else:  # pragma: no cover —— 调用方写错了
            raise ValueError(value_form)
        if key != expected:
            problems.append(
                f"{label} · 键 {key!r} 与它指向的类名 {expected!r} **不同形**"
                f" ⇒ ⇒ ⇒ 写库那一侧（`record.__class__.__name__`）永远匹配不上"
                f" ⇒ ⇒ ⇒ 这条类型的血缘行 / 并发令牌**查不到**"
            )
    print(f"[INFO] {label} · {len(mapping)} 个键")
    return problems


def check_c2() -> list[str]:
    """C2 · `RECORD_TYPE_REGISTRY` 的键 == 类名。"""
    return _check_registry_keys(
        "C2 RECORD_TYPE_REGISTRY",
        APP / "services" / "calc_lineage.py",
        "RECORD_TYPE_REGISTRY",
        value_form="name",
    )


def check_c3() -> list[str]:
    """C3 · `cia_engine.REGISTRY` 的键 == 类名（写库值 = `cls.__name__`）。"""
    problems = _check_registry_keys(
        "C3 cia_engine.REGISTRY",
        APP / "services" / "cia_engine.py",
        "REGISTRY",
        value_form="name",
    )
    # ⚠️ 「键 ↔ **写库值**一致」的另一半：**写库那一侧**必须写类名。
    #    若哪天有人改成写表名 ⇒ ⇒ ⇒ 这里的键也要跟着改 ⇒ ⇒ ⇒ 两边一起错。
    writer = APP / "services" / "lineage.py"
    if writer.exists():
        src = writer.read_text(encoding="utf-8")
        if "__class__.__name__" not in src:
            problems.append(
                "C3 写库那一侧变了：`app/services/lineage.py` 不再写 "
                "`record.__class__.__name__` ⇒ ⇒ ⇒ 注册表的键必须跟着改"
                " ⇒ ⇒ ⇒ 审计到这里红 ⇒ ⇒ ⇒ 请同时更新两侧并说明"
            )
    return problems


def check_c4() -> list[str]:
    """C4 · `TABLE_CAPABILITIES` 的键 == 它引用的注册表键。"""
    return _check_registry_keys(
        "C4 TABLE_CAPABILITIES",
        APP / "services" / "edit_guard.py",
        "TABLE_CAPABILITIES",
        value_form="registry",
    )


def main() -> int:
    problems: list[str] = []
    problems += check_c1()
    problems += check_c2()
    problems += check_c3()
    problems += check_c4()
    if problems:
        print("", file=sys.stderr)
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        print(
            f"[FAIL] 词表一致性审计：{len(problems)} 处越界 ⇒ ⇒ ⇒ "
            f"词表与写库那一侧不同形 ⇒ ⇒ ⇒ 血缘 / 并发令牌会**静默查不到**",
            file=sys.stderr,
        )
        return 1
    print("[OK] 词表一致性审计通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
