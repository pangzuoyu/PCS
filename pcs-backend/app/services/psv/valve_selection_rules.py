"""安全阀选型规则校验 / 选型建议（HG/T 20570.2 资料 3.1–3.8）。

规则来源：
  3.1 排放气体或蒸汽时，选用全启式安全阀；
  3.2 排放液体时，选用全启式或微启式安全阀；
  3.3 排放水蒸气或空气时，可选用带扳手的安全阀；
  3.4 对设定压力大于 3MPa，温度超过 235°C 的气体，选用带散热片的安全阀；
  3.5 介质允许泄漏至大气 → 开式阀帽；不允许 → 闭式阀帽；
  3.6 剧毒 / 强腐蚀 / 极度危险介质 → 波纹管安全阀；
  3.7 高背压场合 → 背压平衡式或导阀控制式安全阀；
  3.8 重要场合 → 互为备用的两个安全阀；特殊场合 → 安全阀与爆破片串联。

输出统一的 recommendation dict（与 PsvSelectionRecommendationPayload 对齐）：
  rule_id / title / applicable / required / satisfied / message + suggested_*
satisfied:
  True  = 用户提供的选型属性满足规则
  False = 用户提供的选型属性与规则冲突（required 规则会追加 warning）
  None  = 规则适用但尚未提供对应属性（仅建议，不视为错误）
"""
from __future__ import annotations

from typing import Any

HIGH_SET_PRESSURE_PA = 3_000_000.0
HIGH_TEMP_C = 235.0
HIGH_BACK_PRESSURE_PCT = 10.0

_HAZARD_KEYWORDS = (
    "剧毒",
    "强腐蚀",
    "极度危险",
    "极度危害",
    "有毒",
    "高毒",
    "toxic",
    "corrosive",
)
_AIR_KEYWORDS = ("空气", "air")


def _attr(req: Any, name: str, default: Any = None) -> Any:
    if req is None:
        return default
    if isinstance(req, dict):
        return req.get(name, default)
    return getattr(req, name, default)


def _has_keyword(text: str | None, keywords: tuple[str, ...]) -> bool:
    if not text:
        return False
    lowered = text.lower()
    return any(k in lowered for k in keywords)


def _rec(
    *,
    rule_id: str,
    title: str,
    requirement: str,
    applicable: bool,
    required: bool,
    satisfied: bool | None,
    detail: str = "",
    suggested_lift_type: str | None = None,
    suggested_has_lever: bool | None = None,
    suggested_has_radiator: bool | None = None,
    suggested_bonnet_type: str | None = None,
    suggested_valve_type: str | None = None,
    suggested_backup_valve: bool | None = None,
    suggested_rupture_disc_position: str | None = None,
) -> dict[str, Any]:
    if not applicable:
        suffix = "（当前工况不适用）"
    elif satisfied is True:
        suffix = "（已满足）"
    elif satisfied is False:
        suffix = f"（不满足：{detail}）" if detail else "（不满足）"
    else:
        suffix = f"（建议：{detail}）" if detail else "（建议按规则选型）"
    return {
        "rule_id": rule_id,
        "title": title,
        "applicable": applicable,
        "required": required,
        "satisfied": satisfied,
        "message": f"{rule_id} {requirement}{suffix}",
        "suggested_lift_type": suggested_lift_type,
        "suggested_has_lever": suggested_has_lever,
        "suggested_has_radiator": suggested_has_radiator,
        "suggested_bonnet_type": suggested_bonnet_type,
        "suggested_valve_type": suggested_valve_type,
        "suggested_backup_valve": suggested_backup_valve,
        "suggested_rupture_disc_position": suggested_rupture_disc_position,
    }


def evaluate_selection_rules(req: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """按 3.1–3.8 生成结构化选型建议与不匹配告警（不抛异常）。"""
    medium = str(_attr(req, "medium", "") or "")
    valve_type = str(_attr(req, "valve_type", "") or "")
    set_pressure_pa = float(_attr(req, "set_pressure_pa", 0.0) or 0.0)
    fluid_temperature_c = _attr(req, "fluid_temperature_c")
    back_pressure_pct = float(_attr(req, "back_pressure_pct", 0.0) or 0.0)
    service_note = _attr(req, "service_note")
    lift_type = _attr(req, "lift_type")
    has_lever = _attr(req, "has_lever")
    has_radiator = _attr(req, "has_radiator")
    bonnet_type = _attr(req, "bonnet_type")
    leak_allowed = _attr(req, "leak_to_atmosphere_allowed")
    media_hazardous = bool(_attr(req, "media_hazardous", False))
    important_service = bool(_attr(req, "important_service", False))
    backup_valve_installed = _attr(req, "backup_valve_installed")
    rupture_disc_position = str(_attr(req, "rupture_disc_position", "NONE") or "NONE")

    hazardous = media_hazardous or _has_keyword(service_note, _HAZARD_KEYWORDS)
    recs: list[dict[str, Any]] = []
    warnings: list[str] = []

    # 3.1 气体 / 蒸汽 → 全启式
    app_31 = medium in {"GAS", "VAPOR"}
    sat_31 = None if lift_type is None else lift_type == "FULL_LIFT"
    recs.append(
        _rec(
            rule_id="3.1",
            title="气体/蒸汽选用全启式",
            requirement="排放气体或蒸汽时，选用全启式安全阀",
            applicable=app_31,
            required=True,
            satisfied=sat_31 if app_31 else None,
            detail=(
                f"当前 lift_type={lift_type}，应选 FULL_LIFT"
                if sat_31 is False
                else "lift_type=FULL_LIFT"
            ),
            suggested_lift_type="FULL_LIFT",
        )
    )
    if app_31 and sat_31 is False:
        warnings.append(
            f"选型规则 3.1：排放气体/蒸汽应选用全启式安全阀（当前 lift_type={lift_type}）"
        )

    # 3.2 液体 → 全启式或微启式
    app_32 = medium == "LIQUID"
    sat_32 = None if lift_type is None else lift_type in {"FULL_LIFT", "MICRO_LIFT"}
    recs.append(
        _rec(
            rule_id="3.2",
            title="液体选用全启式/微启式",
            requirement="排放液体时，选用全启式或微启式安全阀",
            applicable=app_32,
            required=False,
            satisfied=sat_32 if app_32 else None,
            detail=f"当前 lift_type={lift_type}",
            suggested_lift_type="FULL_LIFT",
        )
    )

    # 3.3 水蒸气 / 空气 → 可选带扳手
    app_33 = medium == "VAPOR" or _has_keyword(service_note, _AIR_KEYWORDS)
    sat_33 = None if has_lever is None else bool(has_lever)
    recs.append(
        _rec(
            rule_id="3.3",
            title="水蒸气/空气可选带扳手",
            requirement="排放水蒸气或空气时，可选用带扳手的安全阀",
            applicable=app_33,
            required=False,
            satisfied=sat_33 if app_33 else None,
            detail="has_lever=true",
            suggested_has_lever=True,
        )
    )

    # 3.4 设定压力 > 3MPa 且温度 > 235°C 的气体 → 带散热片
    temp_value = (
        float(fluid_temperature_c) if fluid_temperature_c is not None else None
    )
    app_34 = (
        medium in {"GAS", "VAPOR"}
        and set_pressure_pa > HIGH_SET_PRESSURE_PA
        and temp_value is not None
        and temp_value > HIGH_TEMP_C
    )
    sat_34 = None if has_radiator is None else bool(has_radiator)
    recs.append(
        _rec(
            rule_id="3.4",
            title="高温高压气体选用带散热片",
            requirement="设定压力 > 3MPa 且温度 > 235°C 的气体，选用带散热片的安全阀",
            applicable=app_34,
            required=True,
            satisfied=sat_34 if app_34 else None,
            detail=(
                f"has_radiator={has_radiator}，应选 true"
                if sat_34 is False
                else "has_radiator=true"
            ),
            suggested_has_radiator=True,
        )
    )
    if app_34 and sat_34 is False:
        warnings.append(
            f"选型规则 3.4：设定压力 {set_pressure_pa / 1e6:.2f} MPa、温度 {temp_value}°C "
            f"的介质应选用带散热片的安全阀（当前 has_radiator=false）"
        )

    # 3.5 是否允许泄漏至大气 → 开式/闭式阀帽
    app_35 = True
    expected_bonnet = None
    if leak_allowed is not None:
        expected_bonnet = "OPEN" if bool(leak_allowed) else "CLOSED"
    if bonnet_type is None or expected_bonnet is None:
        sat_35 = None
    else:
        sat_35 = bonnet_type == expected_bonnet
    recs.append(
        _rec(
            rule_id="3.5",
            title="开式/闭式阀帽",
            requirement="介质允许泄漏至大气选开式阀帽，不允许选闭式阀帽",
            applicable=app_35,
            required=True,
            satisfied=sat_35,
            detail=(
                f"当前 bonnet_type={bonnet_type}，应选 {expected_bonnet}"
                if sat_35 is False
                else (
                    f"bonnet_type={expected_bonnet}"
                    if expected_bonnet
                    else "请填写是否允许泄漏至大气及阀帽型式"
                )
            ),
            suggested_bonnet_type=expected_bonnet,
        )
    )
    if sat_35 is False:
        warnings.append(
            f"选型规则 3.5：泄漏至大气允许={bool(leak_allowed)}，"
            f"应选用 {expected_bonnet} 阀帽（当前 bonnet_type={bonnet_type}）"
        )

    # 3.6 剧毒 / 强腐蚀 / 极度危险 → 波纹管安全阀
    app_36 = hazardous
    sat_36 = None if not app_36 else valve_type == "BALANCED_BELLOWS"
    recs.append(
        _rec(
            rule_id="3.6",
            title="危险介质选用波纹管安全阀",
            requirement="排放剧毒、强腐蚀或极度危险介质，应选用波纹管安全阀",
            applicable=app_36,
            required=True,
            satisfied=sat_36,
            detail=(
                f"当前 valve_type={valve_type}，应选 BALANCED_BELLOWS"
                if sat_36 is False
                else "valve_type=BALANCED_BELLOWS"
            ),
            suggested_valve_type="BALANCED_BELLOWS",
        )
    )
    if app_36 and sat_36 is False:
        warnings.append(
            f"选型规则 3.6：剧毒/强腐蚀/极度危险介质应选用波纹管安全阀"
            f"（当前 valve_type={valve_type}）"
        )

    # 3.7 高背压 → 背压平衡式或导阀控制式
    app_37 = back_pressure_pct > HIGH_BACK_PRESSURE_PCT
    sat_37 = None if not app_37 else valve_type in {"BALANCED_BELLOWS", "PILOT_OPERATED"}
    recs.append(
        _rec(
            rule_id="3.7",
            title="高背压选用背压平衡式/导阀控制式",
            requirement="高背压场合选用背压平衡式安全阀或导阀控制式安全阀",
            applicable=app_37,
            required=True,
            satisfied=sat_37,
            detail=(
                f"背压 {back_pressure_pct:.1f}% > 10%，当前 valve_type={valve_type}，"
                f"应选 BALANCED_BELLOWS（或导阀控制式）"
                if sat_37 is False
                else f"背压 {back_pressure_pct:.1f}% > 10%，建议 BALANCED_BELLOWS"
            ),
            suggested_valve_type="BALANCED_BELLOWS",
        )
    )
    if app_37 and sat_37 is False:
        warnings.append(
            f"选型规则 3.7：背压 {back_pressure_pct:.1f}% 属于高背压场合，"
            f"应选用背压平衡式或导阀控制式安全阀（当前 valve_type={valve_type}）"
        )

    # 3.8 重要场合备用双阀 / 特殊场合串联爆破片
    app_38 = important_service or hazardous
    suggested_backup = True if important_service else None
    suggested_disc = "UPSTREAM" if hazardous else None
    sat_38: bool | None = None
    detail_38_parts: list[str] = []
    if important_service:
        detail_38_parts.append("important_service=true，建议设置互为备用的两个安全阀")
        if backup_valve_installed is not None:
            sat_38 = bool(backup_valve_installed)
            if not sat_38:
                detail_38_parts.append("backup_valve_installed=false")
    if hazardous:
        detail_38_parts.append("危险介质，特殊场合可采用安全阀与爆破片串联")
        if suggested_disc and rupture_disc_position == "NONE":
            detail_38_parts.append("当前 rupture_disc_position=NONE")
    recs.append(
        _rec(
            rule_id="3.8",
            title="备用双阀/串联爆破片",
            requirement="重要场合宜设置互为备用的两个安全阀；特殊场合可采用安全阀与爆破片串联",
            applicable=app_38,
            required=False,
            satisfied=sat_38 if app_38 else None,
            detail="；".join(detail_38_parts),
            suggested_backup_valve=suggested_backup,
            suggested_rupture_disc_position=suggested_disc,
        )
    )
    if app_38 and sat_38 is False:
        warnings.append(
            "选型规则 3.8：重要场合建议设置互为备用的两个安全阀"
            "（当前 backup_valve_installed=false）"
        )

    return recs, warnings


__all__ = [
    "evaluate_selection_rules",
    "HIGH_SET_PRESSURE_PA",
    "HIGH_TEMP_C",
    "HIGH_BACK_PRESSURE_PCT",
]
