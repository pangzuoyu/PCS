"""TODO-035：PRO/II 导入校验规则（spec §4.3 PR-V01~V14 + §4.4 PRX-V01~V08 · 共 22 条）。

**扩展点 = 模块级规则元组** `PROII_RULES`（不用注册表 / 不用装饰器 / 不建 validator 类）——
每条规则 = `ProiiRule(rule_id, level, check)`；`check(ctx, report)` 往报告里加冲突。

规则分两侧：
- **PR-V01~V14**：只看 `.inp`（PR-V11 例外 —— 它看 `.out` 有没有 RUN STATISTICS）。
- **PRX-V01~V08**：`.inp` × `.out` 交叉。

严重度映射（spec 用 ERROR/WARN/INFO，代码用 BLOCK/WARN/INFO）：**ERROR → BLOCK**。

⚠️ **三处口径裁决**（spec 没写死，按实测定的；改口径请连带改测试）：
1. **PR-V07 只管「没有 NORMALIZE」的组成**：PRO/II 的 `NORMALIZE` 会把组成按比例归一
   （实测 dmc.inp 的 S50 原始加和 104.09%、CAT 只有 20%）⇒ 带 NORMALIZE 的流**不报**，
   由 PR-V08 以 INFO 记「已交给 PRO/II 归一」。
2. **PRX-V02 只比「外部进料」**：被单元产出（PRODUCT / CALCULATOR 的 SEQUENCE）的流，
   其 `.inp` 速率只是**初值**（实测 ME1/ME2/ME3/PC 都是这样）⇒ 比了就是假阳性。
   且只比**质量基准**的速率（`RATE(W)` / `RATE(WT)`）—— 摩尔基准（`RATE(M)`）没有
   可靠的 MW 换算口径，不比。
3. **PRX-V04 用 REACTOR MASS BALANCE 的 TOTAL 行**，**不**用 CALCULATION HISTORY 里的
   "OVERALL MATERIAL BALANCE NOT SATISFIED"（实测 dmc.out 有 201 条 ⇒ 会变成 201 条假冲突）。
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from app.services.conflict_types import Conflict, ConflictLevel, ConflictReport
from app.services.proii_parser import ProiiParseResult

# ---------------------------------------------------------------------------
# 上下文
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProiiRuleContext:
    """一条规则能看到的全部输入。

    - `inp_text` / `out_text`：原始文本（PR-V01~V14 大多靠它）
    - `parsed`：`parse_proii_files()` 的**合并**结果（inp 侧结构化 + out 侧零流量/反应）
    - `out_sections`：`parse_proii_out_sections()` 的返回（out 侧结构化）
    """

    inp_text: str
    out_text: str | None
    parsed: ProiiParseResult
    out_sections: Mapping[str, Any] = field(default_factory=dict)

    def out(self, key: str, default: Any = None) -> Any:
        return self.out_sections.get(key, default)


@dataclass(frozen=True)
class ProiiRule:
    """一条规则：id + 严重度 + 检查函数。"""

    rule_id: str
    level: ConflictLevel
    check: Callable[[ProiiRuleContext, ConflictReport], None]


# ---------------------------------------------------------------------------
# .inp 文本辅助
# ---------------------------------------------------------------------------

# .inp 段头（缩进 + 全大写）
_INP_SECTION_NAMES = frozenset({
    "TITLE", "DIMENSION", "TOLER", "COMPONENT DATA", "THERMODYNAMIC DATA",
    "STREAM DATA", "UNIT OPERATIONS", "RXDATA", "END",
})
# 首行允许的关键字（PR-V01 的白名单）
_INP_FIRST_KEYWORDS = frozenset({
    "TITLE", "DIMENSION", "TOLER", "COMPONENT", "THERMODYNAMIC", "STREAM",
    "UNIT", "RXDATA", "LIBID", "PRINT", "SET", "END", "DESCRIPTION", "CASE",
    "DATE", "USER", "LIBRARY", "RECYCLE", "ACCE",
})
# .inp 单元定义行：<TYPE> UID=<uid>
_INP_UNIT_RE = re.compile(r"^\s+(?P<type>[A-Z][A-Z ]*?)\s+UID=(?P<uid>\S+)", re.IGNORECASE)
# FEED= 形态：HOT  FEED=S8, M=S6, DP=0.1
_INP_FEED_EQ_RE = re.compile(r"\bFEED\s*=\s*(?P<sid>[^,\s]+)", re.IGNORECASE)
# PRODUCT 行的 KEY=VALUE 形态：PRODUCT  OVHD(WT)=A2,10,BTMS(WT)=B2
_INP_KV_RE = re.compile(r"(?:^|[\s,])[A-Z][A-Z0-9()]*\s*=\s*(?P<v>[A-Z][A-Z0-9]*)")
# 组成引用：COMPOSITION(M)=1,0.01/2,99.9/14,0.09
_INP_COMPOSITION_RE = re.compile(r"COMPOSITION(?:\([A-Z]+\))?\s*=\s*(?P<spec>[^\n]*)")
# LIBID 定义：LIBID 1,H2O/2,PO/...
_INP_LIBID_RE = re.compile(r"(\d+)\s*,\s*([A-Za-z0-9_]+)")
# 不是物流 id 的词（FEED 列表里的分隔标记等）
_NOT_STREAM_TOKENS = frozenset({
    "SEPA", "SEP", "V", "L", "M", "W", "WT", "DRAW", "OVHD", "BTMS", "ALL",
    "NONE", "AND", "OR",
})


def _inp_section(text: str, name: str) -> list[str]:
    """取 `.inp` 某段的行（到下一个段头为止）。"""
    lines: list[str] = []
    inside = False
    for line in text.splitlines():
        upper = line.strip().upper()
        if not inside:
            if upper == name:
                inside = True
            continue
        if upper in _INP_SECTION_NAMES:
            break
        lines.append(line)
    return lines


def _join_continued(lines: list[str]) -> list[str]:
    """把 `&` 续行拼成一行（PRO/II 的续行符）。"""
    out: list[str] = []
    buf = ""
    for line in lines:
        stripped = line.strip()
        if buf:
            buf += " " + stripped
        else:
            buf = stripped
        if buf.rstrip().endswith("&"):
            buf = buf.rstrip()[:-1]
            continue
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return out


@dataclass
class InpUnit:
    """`.inp` 一个单元块。"""

    uid: str
    type: str
    params: set[str] = field(default_factory=set)
    feeds: list[str] = field(default_factory=list)
    products: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)


def _clean_uid(raw: str) -> str:
    """uid 归一：`CA1,NAME=SET` → `CA1`（PRO/II 允许 uid 后跟其它属性）。"""
    return raw.split(",", 1)[0].strip().upper()


def _stream_tokens(text: str) -> list[str]:
    """从一段文本里抠出像物流 id 的 token（`S23,9,SEPA/S25` → S23, S25）。"""
    out: list[str] = []
    for chunk in text.replace("/", " ").split(","):
        token = chunk.strip().split()[0] if chunk.strip() else ""
        if not token:
            continue
        if token in _NOT_STREAM_TOKENS:
            continue
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", token):
            continue
        out.append(token.upper())
    return out


def _inp_units(text: str) -> dict[str, InpUnit]:
    """`.inp` UNIT OPERATIONS 段 → {uid: InpUnit}。"""
    units: dict[str, InpUnit] = {}
    current: InpUnit | None = None
    for line in _inp_section(text, "UNIT OPERATIONS"):
        stripped = line.strip()
        if not stripped or stripped.startswith("$"):
            continue
        m = _INP_UNIT_RE.match(line)
        if m:
            uid = _clean_uid(m.group("uid"))
            current = InpUnit(uid=uid, type=m.group("type").strip().upper())
            units[uid] = current
            continue
        if current is None:
            continue
        current.lines.append(stripped)
        keyword_match = re.match(r"^[A-Za-z][A-Za-z0-9]*", stripped)
        keyword = keyword_match.group(0).upper() if keyword_match else ""
        if keyword:
            current.params.add(keyword)
        if keyword == "FEED" and "=" not in stripped.split(None, 1)[-1]:
            current.feeds.extend(_stream_tokens(stripped.split(None, 1)[1]))
        meq = _INP_FEED_EQ_RE.search(stripped)
        if meq:
            sid = meq.group("sid").strip().upper()
            if re.fullmatch(r"[A-Z][A-Z0-9]*", sid):
                current.feeds.append(sid)
        if keyword in ("PRODUCT", "OVHD", "BTMS"):
            for kv in _INP_KV_RE.finditer(stripped):
                current.products.append(kv.group("v").upper())
    return units


def _inp_component_ids(text: str) -> set[int]:
    """COMPONENT DATA 段 LIBID 定义的组分 id。"""
    joined = " ".join(_join_continued(_inp_section(text, "COMPONENT DATA")))
    m = re.search(r"^\s*LIBID\s+(?P<body>.*)$", joined, re.IGNORECASE)
    if not m:
        return set()
    return {int(i) for i, _ in _INP_LIBID_RE.findall(m.group("body"))}


def _inp_composition_refs(text: str) -> set[int]:
    """STREAM DATA 段里 COMPOSITION 引用到的组分 id。"""
    joined = " ".join(_join_continued(_inp_section(text, "STREAM DATA")))
    refs: set[int] = set()
    for m in _INP_COMPOSITION_RE.finditer(joined):
        for group in m.group("spec").split("/"):
            gm = re.match(r"\s*(\d+)\s*,", group)
            if gm:
                refs.add(int(gm.group(1)))
    return refs


def _inp_normalized_streams(text: str) -> set[str]:
    """带 NORMALIZE 标志的物流（PRO/II 会替它归一化组成）。"""
    joined = " ".join(_join_continued(_inp_section(text, "STREAM DATA")))
    out: set[str] = set()
    for chunk in joined.split("PROPERTY "):
        m = re.search(r"STREAM\s*=\s*(?P<tag>[A-Za-z0-9_]+)", chunk)
        if m and "NORMALIZE" in chunk.upper():
            out.add(m.group("tag").upper())
    return out


def _inp_rates(text: str) -> dict[str, float]:
    """`.inp` 质量基准速率 {stream: kg/h}（`RATE(W)` / `RATE(WT)`）。"""
    joined = " ".join(_join_continued(_inp_section(text, "STREAM DATA")))
    rates: dict[str, float] = {}
    for chunk in joined.split("PROPERTY "):
        tag_m = re.search(r"STREAM\s*=\s*(?P<tag>[A-Za-z0-9_]+)", chunk)
        if not tag_m:
            continue
        rate_m = re.search(
            r"RATE\s*\(\s*W(?:T)?\s*\)\s*=\s*(?P<rate>[\d.]+(?:[eE][+-]?\d+)?)",
            chunk,
            re.IGNORECASE,
        )
        if rate_m:
            rates[tag_m.group("tag").upper()] = float(rate_m.group("rate"))
    return rates


# ---------------------------------------------------------------------------
# 规则实现
# ---------------------------------------------------------------------------


def _rule_pr_v01(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V01：`.inp` 以有效关键字开头。"""
    for line in ctx.inp_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("$"):
            continue
        keyword = re.match(r"^[A-Za-z]+", stripped)
        word = keyword.group(0).upper() if keyword else ""
        if word not in _INP_FIRST_KEYWORDS:
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PR-V01",
                message=f".inp 首行不是有效关键字：{stripped[:40]}",
                field="inp_text",
            ))
        return


def _rule_pr_v02(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V02：必须有 COMPONENT DATA 段。"""
    if not _inp_section(ctx.inp_text, "COMPONENT DATA"):
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V02",
            message=".inp 缺 COMPONENT DATA 段",
            field="inp_text",
        ))


def _rule_pr_v03(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V03：必须有 STREAM DATA 段且至少一个 `STREAM=`。"""
    lines = _inp_section(ctx.inp_text, "STREAM DATA")
    if not lines:
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V03",
            message=".inp 缺 STREAM DATA 段",
            field="inp_text",
        ))
        return
    joined = " ".join(_join_continued(lines))
    if not re.search(r"\bSTREAM\s*=", joined, re.IGNORECASE):
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V03",
            message=".inp STREAM DATA 段没有 STREAM= 定义",
            field="inp_text",
        ))


def _rule_pr_v04(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V04：必须有 UNIT OPERATIONS 段。"""
    if not _inp_section(ctx.inp_text, "UNIT OPERATIONS"):
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V04",
            message=".inp 缺 UNIT OPERATIONS 段",
            field="inp_text",
        ))


def _rule_pr_v05(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V05：组成里引用的组分 id 必须在 COMPONENT DATA 里定义过。"""
    defined = _inp_component_ids(ctx.inp_text)
    if not defined:
        return
    missing = sorted(_inp_composition_refs(ctx.inp_text) - defined)
    if missing:
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V05",
            message=f"组成引用了未定义的组分 id：{','.join(str(i) for i in missing)}",
            field="components",
        ))


def _rule_pr_v06(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V06：PETRO 组分必须有 NBP/API/MW 三元组。

    ⚠️ 唯一真实样本（sample/dmc.inp）**零 PETRO** ⇒ 本规则的正/负例都用合成文本。
    """
    for line in ctx.inp_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("$"):
            continue
        if not re.search(r"\bPETRO\b", stripped, re.IGNORECASE):
            continue
        missing = [
            key
            for key in ("NBP", "API", "MW")
            if not re.search(rf"\b{key}\b", stripped, re.IGNORECASE)
        ]
        if missing:
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PR-V06",
                message=f"PETRO 组分缺 {','.join(missing)}：{stripped[:40]}",
                field="components",
            ))


def _rule_pr_v07(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V07：物流组成加和应等于 **100**（容差 1%）。

    ⚠️ spec 写的是「≈ 1.0」⇒ ⇒ ⇒ 但 **PRO/II 的组成是百分数（0~100）**
    ⇒ ⇒ ⇒ 拿 1.0 比会把**每一条**组成都判成偏差 ⇒ ⇒ ⇒ 这里比 100。

    只管**没带 NORMALIZE** 的流（PRO/II 会归一化带 NORMALIZE 的 ⇒ 见 PR-V08）。
    """
    normalized = _inp_normalized_streams(ctx.inp_text)
    for tag, comp in ctx.parsed.compositions.items():
        if tag.upper() in normalized:
            continue
        total = sum(comp.fractions.values())
        if abs(total - 100.0) > 1.0:
            report.add(Conflict(
                level=ConflictLevel.WARN,
                code="PR-V07",
                message=f"物流 {tag} 组成加和 {total:.4f}（应为 100）",
                stream_name=tag,
                field="compositions",
            ))


def _rule_pr_v08(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V08：带 NORMALIZE 且原始加和 ≠ 100 ⇒ INFO（PRO/II 会归一化）。"""
    normalized = _inp_normalized_streams(ctx.inp_text)
    for tag, comp in ctx.parsed.compositions.items():
        if tag.upper() not in normalized:
            continue
        total = sum(comp.fractions.values())
        if abs(total - 100.0) <= 1e-6:
            continue
        report.add(Conflict(
            level=ConflictLevel.INFO,
            code="PR-V08",
            message=f"物流 {tag} 带 NORMALIZE，组成原始加和 {total:.4f}，由 PRO/II 归一化",
            stream_name=tag,
            field="compositions",
        ))


def _rule_pr_v09(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V09：行继续符 `&` 后面必须有内容。"""
    lines = ctx.inp_text.splitlines()
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("$"):
            continue
        if not stripped.endswith("&"):
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not nxt or nxt.startswith("$"):
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PR-V09",
                message=f"第 {i + 1} 行续行符 & 之后没有内容",
                field="inp_text",
            ))


def _rule_pr_v10(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V10：温度/压力在合理范围。"""
    for tag, s in ctx.parsed.streams.items():
        if s.temperature_k is not None and not (0.0 < s.temperature_k <= 2000.0):
            report.add(Conflict(
                level=ConflictLevel.WARN,
                code="PR-V10",
                message=f"物流 {tag} 温度 {s.temperature_k:.1f} K 超出合理范围",
                stream_name=tag,
                field="temperature_k",
            ))
        if s.pressure_pa is not None and not (0.0 <= s.pressure_pa <= 1e9):
            report.add(Conflict(
                level=ConflictLevel.WARN,
                code="PR-V10",
                message=f"物流 {tag} 压力 {s.pressure_pa:.1f} Pa 超出合理范围",
                stream_name=tag,
                field="pressure_pa",
            ))


def _rule_pr_v11(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V11：`.out` 若存在，必须能检测到 RUN STATISTICS。"""
    if ctx.out_text is None:
        return
    if "RUN STATISTICS" not in ctx.out_text.upper():
        report.add(Conflict(
            level=ConflictLevel.WARN,
            code="PR-V11",
            message=".out 里检测不到 RUN STATISTICS 段",
            field="out_text",
        ))


def _rule_pr_v12(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V12：RXDATA 段若存在，反应集 id 唯一、每个反应定义完整。"""
    lines = _inp_section(ctx.inp_text, "RXDATA")
    if not lines:
        return
    rxset_ids = re.findall(r"RXSET\s+ID\s*=\s*(?P<id>\S+)", " ".join(lines), re.IGNORECASE)
    seen: set[str] = set()
    dup: set[str] = set()
    for rid in rxset_ids:
        if rid in seen:
            dup.add(rid)
        seen.add(rid)
    if dup:
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V12",
            message=f"RXSET ID 重复：{','.join(sorted(dup))}",
            field="rxdata",
        ))
    # 每个 REACTION ID= 后面必须跟着 STOICHIOMETRY
    current: str | None = None
    complete = True
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("$"):
            continue
        m = re.match(r"REACTION\s+ID\s*=\s*(?P<id>\S+)", stripped, re.IGNORECASE)
        if m:
            current = m.group("id")
            complete = False
            continue
        if current and re.match(r"STOICHIOMETRY", stripped, re.IGNORECASE):
            complete = True
            current = None
    if current and not complete:
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PR-V12",
            message=f"反应 {current} 缺 STOICHIOMETRY 定义",
            field="rxdata",
        ))


def _rule_pr_v13(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V13：STCA 的 FOVH 三元组格式正确（组分 id, 位置, 数值）。"""
    for unit in _inp_units(ctx.inp_text).values():
        if unit.type != "STCA":
            continue
        for line in unit.lines:
            if not line.upper().startswith("FOVH"):
                continue
            body = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
            for triple in body.split("/"):
                parts = [p.strip() for p in triple.split(",") if p.strip() != ""]
                if len(parts) != 3 or not all(
                    re.fullmatch(r"-?[\d.]+(?:[eE][+-]?\d+)?", p) for p in parts
                ):
                    report.add(Conflict(
                        level=ConflictLevel.BLOCK,
                        code="PR-V13",
                        message=f"单元 {unit.uid} 的 FOVH 三元组格式错：{triple.strip()[:30]}",
                        unit_id=unit.uid,
                        field="FOVH",
                    ))


# 每个单元类型的必填参数（实测 dmc.inp：HX 有 OPER 或 DEFINE DUTY 两种写法 ⇒ 都算）
_REQUIRED_PARAMS: dict[str, tuple[str, ...]] = {
    "CALCULATOR": ("SEQUENCE",),
    "COMPRESSOR": ("FEED", "PRODUCT", "OPERATION"),
    "CSTR": ("FEED", "PRODUCT", "OPERATION"),
    "FLASH": ("FEED", "PRODUCT"),
    "MIXER": ("FEED", "PRODUCT"),
    "PUMP": ("FEED", "PRODUCT", "OPERATION"),
    "REACTOR": ("FEED", "PRODUCT", "OPERATION"),
    "SPLITTER": ("FEED", "PRODUCT"),
    "STCA": ("FEED", "OVHD", "BTMS", "FOVH"),
}
# HX 特殊：必须有 HOT/COLD 之一 + (OPER 或 DEFINE)
_HX_ALT = (("HOT", "COLD"), ("OPER", "DEFINE"))


def _rule_pr_v14(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PR-V14：单元必填参数存在（按类型区分）。"""
    for unit in _inp_units(ctx.inp_text).values():
        required = _REQUIRED_PARAMS.get(unit.type)
        if required:
            missing = [p for p in required if p not in unit.params]
        elif unit.type == "HX":
            missing = []
            if not any(p in unit.params for p in _HX_ALT[0]):
                missing.append("HOT/COLD")
            if not any(p in unit.params for p in _HX_ALT[1]):
                missing.append("OPER/DEFINE")
        else:
            continue
        if missing:
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PR-V14",
                message=f"单元 {unit.uid}（{unit.type}）缺必填参数 {','.join(missing)}",
                unit_id=unit.uid,
                field="unit_params",
            ))


def _out_component_names(ctx: ProiiRuleContext) -> set[str]:
    """`.out` COMPONENT DATA 段的组分名集合。"""
    rows = ctx.out("component_data") or []
    return {str(r.get("name", "")).strip().upper() for r in rows if r.get("name")}


# ---------------------------------------------------------------------------
# `Conflict.unit_id` 的填充（TODO-246 · 批 J）
# ---------------------------------------------------------------------------
# ⚠️ **口径**：`unit_id` = 该冲突**归属的单元 uid**（`.inp` 的 UNIT OPERATIONS 段）。
# ⇒ ⇒ ⇒ **只有当归属唯一时才填**（多单元产出/消费同一物流 ⇒ 填不出来 ⇒ `None`）
# ⇒ ⇒ ⇒ **不猜**（猜一个 ⇒ 客户端按它定位会指错单元 ⇒ 比 `null` 更坏）。
# ⇒ ⇒ ⇒ **流级/文件级冲突（PRX-V01 组分不一致）本就没有单元** ⇒ `None` 是对的。


def _unique_unit_producing(ctx: ProiiRuleContext, tag: str) -> str | None:
    """物流 tag → **产出**它的唯一单元 uid（多产出者 ⇒ None）。"""
    target = tag.strip().upper()
    owners = [
        unit.uid
        for unit in _inp_units(ctx.inp_text).values()
        if target in {p.upper() for p in unit.products}
    ]
    return owners[0] if len(owners) == 1 else None


def _unique_unit_consuming(ctx: ProiiRuleContext, tag: str) -> str | None:
    """物流 tag → **消费**它的唯一单元 uid（多消费者 ⇒ None）。"""
    target = tag.strip().upper()
    owners = [
        unit.uid
        for unit in _inp_units(ctx.inp_text).values()
        if target in {f.upper() for f in unit.feeds}
    ]
    return owners[0] if len(owners) == 1 else None


def _rule_prx_v01(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V01：`.inp` 组分与 `.out` COMPONENT DATA 一致。"""
    out_names = _out_component_names(ctx)
    if not out_names:
        return
    inp_names = {c.strip().upper() for c in ctx.parsed.components}
    diff = inp_names ^ out_names
    if diff:
        report.add(Conflict(
            level=ConflictLevel.BLOCK,
            code="PRX-V01",
            message=f".inp/.out 组分不一致：{','.join(sorted(diff))}",
            field="components",
        ))


def _rule_prx_v02(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V02：`.inp` 进料设定与 `.out` 结果一致（容差 1%）。

    只比**外部进料**（不被任何单元产出）的**质量基准**速率 —— 见模块 docstring 的口径 2。
    """
    units = _inp_units(ctx.inp_text)
    produced: set[str] = set()
    feeds: set[str] = set()
    for unit in units.values():
        produced.update(unit.products)
        feeds.update(unit.feeds)
        if unit.type == "CALCULATOR":
            for line in _inp_section(ctx.inp_text, "UNIT OPERATIONS"):
                if f"UID={unit.uid}" not in line:
                    continue
                for chunk in re.findall(r"SEQUENCE\s+STREAM\s*=\s*(?P<s>[^\s]+)", line):
                    produced.update(_stream_tokens(chunk))
    out_streams = ctx.out("stream_summary") or {}
    rates = _inp_rates(ctx.inp_text)
    for tag, rate in rates.items():
        if tag in produced or tag not in feeds:
            continue
        row = out_streams.get(tag)
        if not row:
            continue
        out_rate = row.get("rate_kgph")
        if not out_rate:
            continue
        if abs(rate - out_rate) / max(abs(out_rate), 1e-9) > 0.01:
            report.add(Conflict(
                level=ConflictLevel.WARN,
                code="PRX-V02",
                message=(
                    f"进料 {tag} 的 .inp 速率 {rate:g} 与 .out 结果 {out_rate:g} "
                    f"偏差超过 1%"
                ),
                stream_name=tag,
                unit_id=_unique_unit_consuming(ctx, tag),
                field="mass_flow_kg_h",
            ))


def _rule_prx_v03(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V03：`.inp` 单元操作与 `.out` UNIT SUMMARY 一致（双向）。

    ⚠️ **逐单元一条冲突**（批 J · TODO-246）⇒ ⇒ ⇒ `unit_id` 能填上
    ⇒ ⇒ ⇒ 客户端可直接定位到「哪个单元对不上」（此前是**一条聚合冲突**
    ⇒ ⇒ ⇒ `unit_id` 只能为空）。

    ⚠️ **批 K（K-4）**：此前「`.out` 一条单元都没有」⇒ ⇒ ⇒ **整段静默跳过**
    ⇒ ⇒ ⇒ 「`.inp` 有单元而 `.out` 一条没有」**判不出来**（缺口不可见）
    ⇒ ⇒ ⇒ 现在**报一条 WARN**（缺口可见）⇒ ⇒ ⇒ 级别仍是 WARN（**不拦入库**）。
    ⇒ ⇒ ⇒ 但**没有 `.out` 文件**（`out_text` 为空）⇒ ⇒ ⇒ 合法跳过（不是缺口）。
    """
    out_units = ctx.out("unit_summary_index") or {}
    if not out_units:
        if not ctx.out_text:
            # 没有 `.out` 文件 ⇒ 无从核对 ⇒ **不是缺口** ⇒ 跳过
            return
        report.add(Conflict(
            level=ConflictLevel.WARN,
            code="PRX-V03",
            message=(
                "`.out` 里没有解析出任何单元汇总（UNIT SUMMARY 类页）"
                "⇒ 无法核对 `.inp` 的单元与 `.out` 是否一致"
            ),
            unit_id=None,
            field="unit_ops",
        ))
        return
    inp_units = {
        uid: unit.type
        for uid, unit in _inp_units(ctx.inp_text).items()
    }
    for uid in sorted(set(inp_units) - set(out_units)):
        report.add(Conflict(
            level=ConflictLevel.WARN,
            code="PRX-V03",
            message=f".out UNIT SUMMARY 缺单元 {uid}",
            unit_id=uid,
            field="unit_ops",
        ))
    for uid in sorted(set(out_units) - set(inp_units)):
        report.add(Conflict(
            level=ConflictLevel.WARN,
            code="PRX-V03",
            message=f".out UNIT SUMMARY 多出单元 {uid}",
            unit_id=uid,
            field="unit_ops",
        ))


def _rule_prx_v04(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V04：`.out` 物料平衡偏差 ≤ 0.1%。"""
    for mb in ctx.out("mass_balance") or []:
        feed = mb.get("feed_kg_h")
        change = mb.get("change_kg_h") or 0.0
        product = mb.get("product_kg_h")
        if feed is None or product is None:
            continue
        if abs(feed) < 1e-9:
            continue
        deviation = abs(feed + change - product) / abs(feed)
        if deviation > 0.001:
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PRX-V04",
                message=(
                    f"单元 {mb.get('unit_uid')} 物料平衡偏差 {deviation * 100:.3f}% "
                    f"超过 0.1%"
                ),
                unit_id=mb.get("unit_uid"),
                field="mass_balance",
            ))


def _rule_prx_v05(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V05：`.out` 中每个物流都有温度/压力/流量。"""
    out_streams = ctx.out("stream_summary") or {}
    for tag, row in out_streams.items():
        missing = [
            name
            for name in ("temperature_c", "pressure_kgcm2", "rate_kgph")
            if row.get(name) is None
        ]
        if missing:
            report.add(Conflict(
                level=ConflictLevel.BLOCK,
                code="PRX-V05",
                message=f".out 物流 {tag} 缺 {','.join(missing)}",
                stream_name=tag,
                unit_id=_unique_unit_producing(ctx, tag),
                field="streams",
            ))


def _rule_prx_v06(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V06：零流量物流被标记出来（INFO）。"""
    for tag in ctx.out("zero_flow") or ctx.parsed.zero_flow_streams:
        report.add(Conflict(
            level=ConflictLevel.INFO,
            code="PRX-V06",
            message=f"物流 {tag} 已标记 zero_flow=True",
            stream_name=tag,
            unit_id=_unique_unit_producing(ctx, tag),
            field="zero_flow",
        ))


def _rule_prx_v07(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V07：`.inp` 里的单元类型与 `.out` UNIT SUMMARY 的类型一致。

    ⚠️ 只比「两边都有这个 uid」的单元（uid 缺失是 PRX-V03 的事）⇒
    类型映射已在 parser 侧归一（`HEAT EXCHANGER`→`HX` · `FLASH DRUM`→`FLASH` ·
    `STREAM CALCULATOR`→`STCA` · `HEATING/COOLING CURVE`→`HCURVE`）。
    """
    out_units = ctx.out("unit_summary_index") or {}
    if not out_units:
        return
    for uid, unit in _inp_units(ctx.inp_text).items():
        out_type = out_units.get(uid)
        if out_type is not None and out_type != unit.type:
            report.add(Conflict(
                level=ConflictLevel.WARN,
                code="PRX-V07",
                message=(
                    f"单元 {uid} 在 .inp 是 {unit.type}，在 .out 是 {out_type}"
                ),
                unit_id=uid,
                field="unit_ops",
            ))


def _rule_prx_v08(ctx: ProiiRuleContext, report: ConflictReport) -> None:
    """PRX-V08：反应器进料/产品物流与 `.out` 物料平衡一致（容差 1%）。"""
    out_streams = ctx.out("stream_summary") or {}
    mass_balance = {
        mb.get("unit_uid"): mb for mb in (ctx.out("mass_balance") or [])
    }
    if not mass_balance:
        return
    for uid, unit in _inp_units(ctx.inp_text).items():
        if unit.type != "REACTOR":
            continue
        mb = mass_balance.get(uid)
        if not mb:
            continue
        for kind, ids, key in (
            ("进料", unit.feeds, "feed_kg_h"),
            ("产品", unit.products, "product_kg_h"),
        ):
            rates = [
                out_streams[s]["rate_kgph"]
                for s in ids
                if s in out_streams and out_streams[s].get("rate_kgph")
            ]
            if not rates or mb.get(key) is None:
                continue
            total = sum(rates)
            reference = mb[key]
            if abs(reference) < 1e-9:
                continue
            if abs(total - reference) / abs(reference) > 0.01:
                report.add(Conflict(
                    level=ConflictLevel.WARN,
                    code="PRX-V08",
                    message=(
                        f"反应器 {uid} 的{kind}流量 {total:g} 与 .out 物料平衡 "
                        f"{reference:g} 偏差超过 1%"
                    ),
                    unit_id=uid,
                    stream_name=ids[0] if ids else None,
                    field="mass_balance",
                ))


# ---------------------------------------------------------------------------
# 规则元组（22 条）
# ---------------------------------------------------------------------------

PROII_RULES: tuple[ProiiRule, ...] = (
    ProiiRule("PR-V01", ConflictLevel.BLOCK, _rule_pr_v01),
    ProiiRule("PR-V02", ConflictLevel.BLOCK, _rule_pr_v02),
    ProiiRule("PR-V03", ConflictLevel.BLOCK, _rule_pr_v03),
    ProiiRule("PR-V04", ConflictLevel.BLOCK, _rule_pr_v04),
    ProiiRule("PR-V05", ConflictLevel.BLOCK, _rule_pr_v05),
    ProiiRule("PR-V06", ConflictLevel.BLOCK, _rule_pr_v06),
    ProiiRule("PR-V07", ConflictLevel.WARN, _rule_pr_v07),
    ProiiRule("PR-V08", ConflictLevel.INFO, _rule_pr_v08),
    ProiiRule("PR-V09", ConflictLevel.BLOCK, _rule_pr_v09),
    ProiiRule("PR-V10", ConflictLevel.WARN, _rule_pr_v10),
    ProiiRule("PR-V11", ConflictLevel.WARN, _rule_pr_v11),
    ProiiRule("PR-V12", ConflictLevel.BLOCK, _rule_pr_v12),
    ProiiRule("PR-V13", ConflictLevel.BLOCK, _rule_pr_v13),
    ProiiRule("PR-V14", ConflictLevel.BLOCK, _rule_pr_v14),
    ProiiRule("PRX-V01", ConflictLevel.BLOCK, _rule_prx_v01),
    ProiiRule("PRX-V02", ConflictLevel.WARN, _rule_prx_v02),
    ProiiRule("PRX-V03", ConflictLevel.WARN, _rule_prx_v03),
    ProiiRule("PRX-V04", ConflictLevel.BLOCK, _rule_prx_v04),
    ProiiRule("PRX-V05", ConflictLevel.BLOCK, _rule_prx_v05),
    ProiiRule("PRX-V06", ConflictLevel.INFO, _rule_prx_v06),
    ProiiRule("PRX-V07", ConflictLevel.WARN, _rule_prx_v07),
    ProiiRule("PRX-V08", ConflictLevel.WARN, _rule_prx_v08),
)
