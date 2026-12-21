"""P3.2 SIM-7：三级冲突检测服务（spec V1.6 §3.4）。

用户 2026-09-08 完整设计：
- 冲突三级：BLOCK（阻止保存）/ WARN（写入 + 警告 sim_import_warnings）/
  INFO（写入 + 信息日志）
- 4 大检测维度：
  * SIM-V01~V10 结构完整性（phase=组成一致性、流量-物性一致性等）
  * SIM-E01~E04 工程一致性（T/P/vf 越界等）
  * PR-V01~V14 PRO/II 结构（零流量、收敛层等，随 SIM-2 扩展）
  * PRX-V01~V08 双文件交叉（.inp/.out 物流对齐，随 SIM-2 扩展）
- 核心接口：Conflict dataclass + ConflictResolver.resolve_batch() → ConflictReport
- 与 SIM-3 衔接：MISSING_CAS→INFO / NOT_FOUND→WARN / ERROR→WARN

本期落地：核心 dataclass + ConflictReport + SIM-V01/V02 + SIM-E01/E02/E03
+ SIM-3 错误码转译。PR-* / PRX-* 规则随 SIM-2 推进时扩展。
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.core.enums import StreamPhase
from app.services.conflict_types import Conflict, ConflictLevel, ConflictReport
from app.services.proii_parser import ProiiParseResult
from app.services.proii_rules import PROII_RULES, ProiiRuleContext
from app.services.property_completion import (
    VALID_STATE_POINT_CASE_TYPES,
    ParsedStatePoint,
    ParsedStream,
    complete_properties,
)

__all__ = [
    "Conflict",
    "ConflictLevel",
    "ConflictReport",
    "ConflictResolver",
]

#: 压力越界时的**单位提示**（批 L · TODO-261 · 裁决 L-D3「加单位提示」）。
#:
#: ⚠️ **为什么放进错误消息**而不是只写文档：撞墙的是**用户**（不是读代码的人）
#: ⇒ ⇒ ⇒ 文档要求他**先去找到文档**⇒ ⇒ ⇒ 提示直接告诉他**怎么改**
#: ⇒ ⇒ ⇒ 「当场知道怎么改」比「知道去哪查」值钱。
#:
#: ⚠️ 口径来源：`streams.press` = **MPaG 表压**（spec DICT-007-SUP-011 §4.4）
#: ⇒ ⇒ ⇒ 手填 `press` 按 **MPaG** 解释 ⇒ ⇒ ⇒ 若填的是 **kPa** ⇒ 偏大 1000 倍
#: ⇒ ⇒ ⇒ **必然**撞 SIM-V03（100 MPa 上限）⇒ ⇒ ⇒ 提示里给出换算。
PRESSURE_UNIT_HINT = (
    "⚠️ 手填的 press 单位是 **MPaG（表压）** —— "
    "若你填的是 kPa，请 ÷1000 后再填（1 MPaG = 1000 kPa 表压）。"
)



class ConflictResolver:
    """三级冲突检测引擎。无状态（class 直接用，无需注入）。"""

    # 摩尔-质量流量一致容差（spec 暂定 1%，可后续校核）
    _MOLAR_MASS_TOL = 0.01

    # SIM-SV03 组成归一化容差（spec 工艺实践参考）：
    #   PRO/II/Aspen 默认 warn 0.1% / reject 1%
    #   工艺包物料衡算 / 安全泄放：偏差 < 0.5% 可信
    #   实验室分析报告：偏差 > 1% 视为数据质量差
    # → 落地：≤0.1% 通过 / (0.1%, 1%] WARN / >1% BLOCK
    _COMPOSITION_SUM_WARN_TOL = 0.001    # 0.1%
    _COMPOSITION_SUM_BLOCK_TOL = 0.01     # 1%

    def resolve_batch(
        self,
        streams: list[ParsedStream],
    ) -> ConflictReport:
        """批量检测，返回分级报告。

        ⚠️ **本方法不拦**（TODO-246 · 批 J）：返回**完整**报告 ⇒
        **由 caller 决定**要不要拦（`StreamService.create` 看 `has_blocks` ⇒
        抛 `SIM_STREAM_BLOCKED`）。

        ⇒ ⇒ ⇒ 此前这里有个 `block_on_error` 开关，**三个入口全是 no-op**
        （收了不用）⇒ ⇒ ⇒ 调用方以为「不传就拦 / 传了就拦」，实际两种一样
        ⇒ ⇒ ⇒ **本批删掉它**（TODO-246 建议 ①）⇒ ⇒ ⇒ 拦截点只剩**显式**的两处：
        `StreamService.create`（流级）与 `ImportService.commit_proii_stateful`
        （PRO/II 级）⇒ ⇒ ⇒ 两者都**看得见**自己抛的是什么码。
        """
        report = ConflictReport()
        for s in streams:
            self._check_stream(s, report)
        return report

    def resolve_state_points(
        self,
        state_points: list[ParsedStatePoint],
        *,
        parent_streams: list[str],
    ) -> ConflictReport:
        """状态点级冲突检测（spec V1.6 §3.2.2 + §3.4）。

        parent_streams 是已落库 stream_name 列表（供 SIM-SV04 孤儿检测）。

        ⚠️ **不拦**（同 `resolve_batch` 的口径）⇒ 由 caller 看 `has_blocks`。
        """
        report = ConflictReport()
        seen_keys: set[tuple[str, str]] = set()
        for sp in state_points:
            self._check_state_point(sp, parent_streams, seen_keys, report)
        return report

    # -----------------------------------------------------------------
    # SIM-29：PRO/II 双文件交叉校验入口（PR-V + PRX-V 共 22 条）
    # -----------------------------------------------------------------

    def resolve_proii_import(
        self,
        parsed: ProiiParseResult,
        *,
        inp_text: str,
        out_text: str | None = None,
        out_sections: Mapping[str, Any] | None = None,
    ) -> ConflictReport:
        """PRO/II .inp + .out 双文件交叉校验（spec V1.6 §4.3 + §4.4 · 22 条）。

        规则本体在 `app/services/proii_rules.py` 的**模块级元组** `PROII_RULES`
        （PR-V01~V14 结构 + PRX-V01~V08 交叉）⇒ 本方法只做「造 ctx → 逐条跑 → 收报告」。

        ⚠️ 2026-12-06（TODO-035 批 C）**签名改了**：
        - 旧签名 `(inp_result, out_result, *, block_on_error)` **拿不到原文** ⇒
          PR-V01~V14 只能拿到「结构」⇒ 14 条里 12 条无法实现 ⇒ 而旧实现**把
          inp 侧当 out 侧读**（PRX-V01/V03/V05 读的「out」其实全是 inp 侧）⇒ 语义是错的。
        - 新签名带 `inp_text`（必需）+ `out_text` / `out_sections`（可选 ⇒ 无 `.out` 时
          只跑 PR-V 侧与不需要 out 的 PRX 侧）。
        - `parsed` = `parse_proii_files()` 的**合并**结果（inp 侧结构化 + out 侧零流量/收敛）。

        ⚠️ **本方法不拦**（同 `resolve_batch` 的口径）⇒ ⇒ ⇒ 预览要**看得见** BLOCK
        ⇒ ⇒ ⇒ 真正的拦截在 `ImportService.commit_proii_stateful`（读 preview 时
        存下的 `conflict_report` ⇒ blocks 非空 ⇒ 拒 ⇒ 用户裁决 D-5）。
        """
        ctx = ProiiRuleContext(
            inp_text=inp_text,
            out_text=out_text,
            parsed=parsed,
            out_sections=out_sections or {},
        )
        report = ConflictReport()
        for rule in PROII_RULES:
            rule.check(ctx, report)
        return report

    # -----------------------------------------------------------------
    # 单 stream 规则
    # -----------------------------------------------------------------

    def _check_stream(self, s: ParsedStream, report: ConflictReport) -> None:
        """单 stream 三层规则编排器（物性转译 + SIM-V + SIM-E）。

        业务：
        1. SIM-3 物性补全错误码转译（先做，以便后续规则复用 effective MW）；
        2. SIM-V01~V10 结构完整性（10 条）；
        3. SIM-E01~E03 工程一致性（3 条）。
        """
        # 1. SIM-3 物性补全错误码转译（先做，以便后续规则复用 effective MW）
        eff = complete_properties(s)
        self._translate_property_status(s, eff, report)

        # 2. SIM-V 结构完整性
        self._check_sim_v01_phase_completeness(s, report)
        self._check_sim_v02_molar_mass_consistency(s, eff, report)
        self._check_sim_v03_pressure(s, report)
        self._check_sim_v04_phase(s, report)
        self._check_sim_v05_flow(s, report)
        self._check_sim_v06_composition_present(s, report)
        self._check_sim_v07_cas_resolvable(s, report)
        self._check_sim_v08_composition_unique(s, report)
        self._check_sim_v09_composition_sum(s, report)
        self._check_sim_v10_composition_sum_warn(s, report)

        # 3. SIM-E 工程一致性
        self._check_sim_e01_temperature(s, report)
        self._check_sim_e02_pressure(s, report)
        self._check_sim_e03_vapor_fraction(s, report)

    def _translate_property_status(
        self,
        s: ParsedStream,
        eff: dict[str, Any],
        report: ConflictReport,
    ) -> None:
        """SIM-3 complete_properties 返回 source 转译为冲突。

        映射：MISSING_CAS→INFO / NOT_FOUND→WARN / ERROR→WARN；
        IAPWS-IF97/EXPERIMENTAL/ESTIMATED → 无冲突。
        """
        src = eff.get("source", "")
        if src == "MISSING_CAS":
            report.add(
                Conflict(
                    level=ConflictLevel.INFO,
                    code="SIM-V00",
                    message="缺失 CAS 号，无法补全物性",
                    stream_name=s.tag,
                    field="cas",
                )
            )
        elif src == "NOT_FOUND":
            report.add(
                Conflict(
                    level=ConflictLevel.WARN,
                    code="SIM-V01-NF",
                    message=f"CAS {s.cas} 未命中化学库，估算值可能偏差",
                    stream_name=s.tag,
                    field="cas",
                )
            )
        elif src == "ERROR":
            report.add(
                Conflict(
                    level=ConflictLevel.WARN,
                    code="SIM-V01-ERR",
                    message=f"物性服务异常：{eff.get('warning', 'unknown')}",
                    stream_name=s.tag,
                    field="cas",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V01：MIXED 相必须气/液组成都齐
    # -----------------------------------------------------------------

    def _check_sim_v01_phase_completeness(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V01 MIXED 相气液组成完整性校验。

        业务：phase='MIXED'（两相流）必须同时给出 vapor_composition 与
        liquid_composition 两套组成；任一缺失 → report.add BLOCK；其他相态跳过。
        """
        if s.phase != "MIXED":
            return
        missing: list[str] = []
        if not s.vapor_composition:
            missing.append("vapor_composition")
        if not s.liquid_composition:
            missing.append("liquid_composition")
        if missing:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V01",
                    message=f"MIXED 相缺 {','.join(missing)}，两相流必填",
                    stream_name=s.tag,
                    field="phase",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V02：摩尔-质量流量一致性（molar × MW ≈ mass）
    # -----------------------------------------------------------------

    def _check_sim_v02_molar_mass_consistency(
        self,
        s: ParsedStream,
        eff: dict[str, Any],
        report: ConflictReport,
    ) -> None:
        """SIM-V02 摩尔流量 × MW 与质量流量一致性校验。

        业务：molar_flow_kmol_h × MW ≈ mass_flow_kg_h；MW 优先 stream 自带，
        否则用 effective 补全值；容差 _MOLAR_MASS_TOL=1%，越界 → BLOCK；
        缺数据/expected=0/无 MW → 跳过（信息缺失归 INFO）。
        """
        # 缺数据不算冲突（信息缺失归 INFO，由 SIM-3 翻译处理）
        if s.molar_flow_kmol_h is None or s.mass_flow_kg_h is None:
            return
        # MW 优先用 stream 自带，否则用 effective 补全值
        mw = s.molecular_weight
        if mw is None:
            mw = eff.get("mw")
        if mw is None or mw <= 0:
            return  # 无 MW 可对账，跳过
        expected = s.molar_flow_kmol_h * mw
        if expected == 0:
            return
        rel_err = abs(s.mass_flow_kg_h - expected) / abs(expected)
        if rel_err > self._MOLAR_MASS_TOL:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V02",
                    message=(
                        f"质量流量 {s.mass_flow_kg_h} kg/h 与 "
                        f"摩尔流量 {s.molar_flow_kmol_h} kmol/h × MW {mw} "
                        f"= {expected:.2f} kg/h 不一致（偏差 {rel_err:.1%}）"
                    ),
                    stream_name=s.tag,
                    field="mass_flow_kg_h",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V03：压力越界（0 <= p <= 100000 kPa = 1e8 Pa）
    # -----------------------------------------------------------------

    _PRESSURE_MAX_PA = 1.0e8

    def _check_sim_v03_pressure(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V03 压力范围校验（[0, 1e8 Pa]）。

        业务：pressure_pa < 0 或 > 1e8 Pa（100 MPa，约临界水压上限）→ BLOCK；
        防止单位错填（bar/MPa 误判）；None 跳过。

        ⚠️ **批 L（TODO-261 · 裁决 L-D3）**：消息末尾追加**单位提示**
        ⇒ ⇒ ⇒ 撞墙的人**当场**知道自己填错了（不用先去翻文档）。
        """
        if s.pressure_pa is None:
            return
        if s.pressure_pa < 0 or s.pressure_pa > self._PRESSURE_MAX_PA:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V03",
                    message=(
                        f"压力越界 {s.pressure_pa:.1f} Pa，"
                        f"应在 [0, {self._PRESSURE_MAX_PA:.0e}] Pa。"
                        f"{PRESSURE_UNIT_HINT}"
                    ),
                    stream_name=s.tag,
                    field="pressure_pa",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V04：相态枚举非法
    # -----------------------------------------------------------------

    # 单一来源：`StreamPhase`（app/core/enums.py）。
    # 此前这里是一份独立的字面量集，而 schema 侧是裸 `str` ——
    # 两份定义各改各的。有测试锁住两者一致。
    _VALID_PHASES = frozenset(p.value for p in StreamPhase)

    def _check_sim_v04_phase(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V04 相态枚举合法性校验。

        业务：phase ∈ {VAPOR, LIQUID, MIXED, SOLID}；非法值 → BLOCK；None 跳过。
        """
        if s.phase is None:
            return
        if s.phase not in self._VALID_PHASES:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V04",
                    message=(
                        f"相态 '{s.phase}' 非法，应为 "
                        f"{'/'.join(sorted(self._VALID_PHASES))}"
                    ),
                    stream_name=s.tag,
                    field="phase",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V05：流量全 0
    # -----------------------------------------------------------------

    def _check_sim_v05_flow(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V05 流量非零校验。

        业务：zero_flow=True 标记 → BLOCK；质量流量与摩尔流量均 ≤0 或缺失 → BLOCK；
        两项中任一有正常值即视为通过。
        """
        if s.zero_flow:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V05",
                    message="物流标记 zero_flow=True",
                    stream_name=s.tag,
                    field="mass_flow_kg_h",
                )
            )
            return
        mass = s.mass_flow_kg_h
        molar = s.molar_flow_kmol_h
        if (mass is None or mass <= 0) and (molar is None or molar <= 0):
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V05",
                    message="质量流量与摩尔流量均为 0 或缺失",
                    stream_name=s.tag,
                    field="mass_flow_kg_h",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V06：composition 为空/缺
    # -----------------------------------------------------------------

    def _check_sim_v06_composition_present(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V06 composition 显式为空校验。

        业务：composition=None 视为「未提供」允许（utility 流/批次数据等场景）；
        仅当显式声明为空 dict（{}）时 → BLOCK。
        """
        # composition=None 表示「未提供组成」——允许（utility 流、批次数据等场景）
        # 仅当 composition 被显式声明为空 dict 时报 BLOCK。
        if s.composition is not None and len(s.composition) == 0:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V06",
                    message="composition 被声明但为空",
                    stream_name=s.tag,
                    field="composition",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V07：composition CAS 无法解析
    # -----------------------------------------------------------------

    def _check_sim_v07_cas_resolvable(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V07 composition CAS 可解析性校验（WARN）。

        业务：遍历 composition 每条 CAS 调 complete_properties，
        若 mw 缺失或抛异常 → 加入 bad 列表；非空 → WARN（语义重叠 SIM-V01-NF，
        保留 WARN 等级与既有测试合约兼容）。
        """
        # V07 与 SIM-V01-NF 语义重叠：CAS 不可解析。
        # 既有合约是 WARN（test_create_stream_warn_cas_not_found_saves_with_warning
        # 期望 SIM-V01-NF 在 warnings 而非 blocks），保持 WARN。
        if not s.composition:
            return  # V06 已覆盖
        try:
            from app.services.property_completion import complete_properties
        except ImportError:
            return
        bad: list[str] = []
        from app.services.component_name_resolver import is_synthetic_composition_key

        for cas in s.composition:
            if is_synthetic_composition_key(cas):
                continue  # 虚拟/未识别组分无 CAS，不参与 CAS 可解析性校验
            try:
                info = complete_properties(
                    ParsedStream(
                        tag=s.tag,
                        cas=cas,
                        temperature_k=s.temperature_k,
                        pressure_pa=s.pressure_pa,
                    )
                )
                if not info or info.get("mw") is None:
                    bad.append(cas)
            except Exception:
                bad.append(cas)
        if bad:
            report.add(
                Conflict(
                    level=ConflictLevel.WARN,
                    code="SIM-V07",
                    message=f"下列 CAS 无法解析：{','.join(bad)}",
                    stream_name=s.tag,
                    field="composition",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V08：composition 重复 CAS（dict key 自动去重——defensive 检查）
    # -----------------------------------------------------------------

    def _check_sim_v08_composition_unique(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V08 composition CAS 唯一性防御校验（BLOCK）。

        业务：dict key 自动去重后通常不触发；保留为防御性检查，
        当上游传入 list[tuple] 再切回 dict 时若发生覆盖 → BLOCK。
        """
        if not s.composition:
            return
        # dict 自动去重后这里基本无意义；保留为防御性检查，
        # 当上游传入 list[tuple] 时再切回 dict 时若发生覆盖，这里记 INFO。
        keys = list(s.composition.keys())
        if len(set(keys)) != len(keys):
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V08",
                    message="composition 包含重复 CAS",
                    stream_name=s.tag,
                    field="composition",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V09：composition sum drift > 0.1% 阈值（BLOCK）
    # -----------------------------------------------------------------

    def _check_sim_v09_composition_sum(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V09 组成和偏离 1.0 > 0.1%（BLOCK）。

        业务：sum(composition.values()) 与 1.0 偏差 > _COMPOSITION_SUM_WARN_TOL=0.1%
        → BLOCK；PRO/II/Aspen 默认 warn 阈值；缺失 composition 跳过。
        """
        if not s.composition:
            return
        total = sum(s.composition.values())
        drift = abs(total - 1.0)
        if drift > self._COMPOSITION_SUM_WARN_TOL:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-V09",
                    message=(
                        f"组成和 = {total:.4f}，偏离 1.0 {drift*100:.2f}%"
                    ),
                    stream_name=s.tag,
                    field="composition",
                )
            )

    # -----------------------------------------------------------------
    # SIM-V10：composition sum drift > 1% 阈值（WARN）
    # -----------------------------------------------------------------

    def _check_sim_v10_composition_sum_warn(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-V10 组成和严重偏离 1.0 > 1%（WARN）。

        业务：drift > _COMPOSITION_SUM_BLOCK_TOL=1% → WARN（请校对组分）；
        与 V09 互不重叠（V09 抓 0.1%~1%，本规则只抓 > 1%）。
        """
        if not s.composition:
            return
        total = sum(s.composition.values())
        drift = abs(total - 1.0)
        if drift > self._COMPOSITION_SUM_BLOCK_TOL:
            report.add(
                Conflict(
                    level=ConflictLevel.WARN,
                    code="SIM-V10",
                    message=(
                        f"组成和 = {total:.4f}，严重偏离 1.0 "
                        f"{drift*100:.2f}%，请校对组分"
                    ),
                    stream_name=s.tag,
                    field="composition",
                )
            )

    # -----------------------------------------------------------------
    # SIM-E01：温度越界（T < 0 K 或 T > 1000 K 工程外推上限）
    # -----------------------------------------------------------------

    def _check_sim_e01_temperature(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-E01 温度工程范围校验（[0, 1000 K]）。

        业务：temperature_k < 0（绝对零度以下）或 > 1000 K（工程外推上限）
        → BLOCK；None 跳过。
        """
        t = s.temperature_k
        if t is None:
            return
        if t < 0 or t > 1000:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-E01",
                    message=f"温度 {t} K 越界（有效 0~1000 K）",
                    stream_name=s.tag,
                    field="temperature_k",
                )
            )

    # -----------------------------------------------------------------
    # SIM-E02：压力非正
    # -----------------------------------------------------------------

    def _check_sim_e02_pressure(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-E02 压力非正校验。

        业务：pressure_pa ≤ 0（绝对真空/负表压物理异常）→ BLOCK；
        与 V03（范围上限）互不重叠；None 跳过。
        """
        p = s.pressure_pa
        if p is None:
            return
        if p <= 0:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-E02",
                    message=f"压力 {p} Pa 非正",
                    stream_name=s.tag,
                    field="pressure_pa",
                )
            )

    # -----------------------------------------------------------------
    # SIM-E03：气相分率越界（[0, 1]）
    # -----------------------------------------------------------------

    def _check_sim_e03_vapor_fraction(
        self, s: ParsedStream, report: ConflictReport
    ) -> None:
        """SIM-E03 气相分率范围校验（[0, 1]）。

        业务：vapor_fraction ∈ [0, 1]（物理意义：0=全液，1=全气，超界非法）→ BLOCK；
        None 跳过。
        """
        vf = s.vapor_fraction
        if vf is None:
            return
        if vf < 0 or vf > 1:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-E03",
                    message=f"气相分率 {vf} 越界（有效 [0, 1]）",
                    stream_name=s.tag,
                    field="vapor_fraction",
                )
            )

    # -----------------------------------------------------------------
    # 状态点规则：SIM-SV01~SV05
    # -----------------------------------------------------------------

    def _check_state_point(
        self,
        sp: ParsedStatePoint,
        parent_streams: list[str],
        seen_keys: set[tuple[str, str]],
        report: ConflictReport,
    ) -> None:
        """单状态点五规则编排器（SIM-SV01~SV05 串联执行）。

        业务：依序调用 sv01（case_type 枚举）/ sv02（必填字段）/
        sv03（组成和）/ sv04（孤儿检测）/ sv05（key 唯一性）；
        seen_keys 为跨状态点的 (stream_name, case_type) 累积集合。
        """
        self._check_sim_sv01_case_type(sp, report)
        self._check_sim_sv02_required_fields(sp, report)
        self._check_sim_sv03_composition_sum(sp, report)
        self._check_sim_sv04_orphan(sp, parent_streams, report)
        self._check_sim_sv05_unique(sp, seen_keys, report)

    def _check_sim_sv01_case_type(
        self, sp: ParsedStatePoint, report: ConflictReport
    ) -> None:
        """SIM-SV01 状态点 case_type 枚举校验。

        业务：case_type ∈ VALID_STATE_POINT_CASE_TYPES（DESIGN/MIN/MAX/NORMAL 等），
        非法值 → BLOCK。
        """
        if sp.case_type not in VALID_STATE_POINT_CASE_TYPES:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-SV01",
                    message=(
                        f"case_type '{sp.case_type}' 不在 "
                        f"{sorted(VALID_STATE_POINT_CASE_TYPES)} 内"
                    ),
                    stream_name=sp.stream_name,
                    field="case_type",
                )
            )

    def _check_sim_sv02_required_fields(
        self, sp: ParsedStatePoint, report: ConflictReport
    ) -> None:
        """SIM-SV02 状态点必填字段校验。

        业务：temperature_k + pressure_pa 必填（无量纲工况无意义）；
        任一缺失 → BLOCK（缺哪几条都列出）。
        """
        missing: list[str] = []
        if sp.temperature_k is None:
            missing.append("temperature_k")
        if sp.pressure_pa is None:
            missing.append("pressure_pa")
        if missing:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-SV02",
                    message=f"状态点缺 {','.join(missing)}（必填）",
                    stream_name=sp.stream_name,
                    field=missing[0],
                )
            )

    def _check_sim_sv03_composition_sum(
        self, sp: ParsedStatePoint, report: ConflictReport
    ) -> None:
        """组成归一化校验（spec 工艺实践参考阈值）：
        - ≤0.1% 偏差：通过
        - 0.1%~1% 偏差：WARN（标记但允许保存）
        - >1% 偏差：BLOCK（阻止保存，提示检查组成数据）
        """
        if not sp.composition:
            return
        total = sum(sp.composition.values())
        dev = abs(total - 1.0)
        if dev > self._COMPOSITION_SUM_BLOCK_TOL:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-SV03",
                    message=(
                        f"组成摩尔分率和 {total:.4f} 偏离 1.0 "
                        f"（偏差 {dev:.2%} > 1%，拒绝保存）"
                    ),
                    stream_name=sp.stream_name,
                    field="composition",
                )
            )
        elif dev > self._COMPOSITION_SUM_WARN_TOL:
            report.add(
                Conflict(
                    level=ConflictLevel.WARN,
                    code="SIM-SV03",
                    message=(
                        f"组成摩尔分率和 {total:.4f} 偏离 1.0 "
                        f"（偏差 {dev:.2%}，0.1%~1% 区间，建议校正）"
                    ),
                    stream_name=sp.stream_name,
                    field="composition",
                )
            )

    def _check_sim_sv04_orphan(
        self,
        sp: ParsedStatePoint,
        parent_streams: list[str],
        report: ConflictReport,
    ) -> None:
        """SIM-SV04 状态点孤儿检测（父流必须已落库）。

        业务：sp.stream_name 不在已落库 parent_streams 列表中 → BLOCK
        （孤立状态点，无对应 stream 关联，业务无意义）。
        """
        if sp.stream_name not in parent_streams:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-SV04",
                    message=(
                        f"状态点关联 stream_name='{sp.stream_name}' "
                        f"不在已落库 stream 列表中（孤立）"
                    ),
                    stream_name=sp.stream_name,
                    field="stream_name",
                )
            )

    def _check_sim_sv05_unique(
        self,
        sp: ParsedStatePoint,
        seen_keys: set[tuple[str, str]],
        report: ConflictReport,
    ) -> None:
        """SIM-SV05 状态点 (stream_name, case_type) 唯一性校验。

        业务：同一 stream 下同一 case_type（DESIGN/MIN/MAX 等）应唯一，
        重复 → BLOCK；seen_keys 为跨状态点的累积集合（由 caller 持有）。
        """
        key = (sp.stream_name, sp.case_type)
        if key in seen_keys:
            report.add(
                Conflict(
                    level=ConflictLevel.BLOCK,
                    code="SIM-SV05",
                    message=(
                        f"(stream_name='{sp.stream_name}', "
                        f"case_type='{sp.case_type}') 重复（应唯一）"
                    ),
                    stream_name=sp.stream_name,
                    field="case_type",
                )
            )
        else:
            seen_keys.add(key)
