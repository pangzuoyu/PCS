"""AACE Class 4 全投资估算 + 风险概率分析（参考 cost_risk_workbook_v3 口径）。

四类费用（A Direct / B Indirect / C Tax / D Owner's Cost）汇总为基础估算；
A 类按 10 个专业 × 4 费用要素（main/labor/consu/equip）输入，B/D 按费用组输入，
C 税金为确定性项。

风险模型：
- 每个风险因子用三角分布 Triangular(Min, Mode, Max)（Mode 通常 1.0）。
- A 类每个费用要素金额乘以该要素命中的风险因子乘积；
- B 组金额乘以组费率因子 × 间接工期因子；D 组金额乘以组费率因子；
- C 税金不打风险因子。
- 确定性 P50 参考：各因子取 Mode 计算乘法调整后的总成本。
- 蒙特卡洛：固定随机种子，按上述映射对每个样本独立抽样（numpy RandomState
  与参考脚本 np.random.seed + np.random.triangular 同序列），输出
  P10/P20/P50/P80/P85/P90/P95、均值、标准差、变异系数、Min/Max；
  不可预见费建议取 P80(激进) / P85(推荐) / P90(保守) − 基础估算。
"""
from __future__ import annotations

from typing import Any

import numpy as np

from app.services.exceptions import PcsError


class AaceClass4InputError(PcsError):
    """AACE Class 4 输入不合法（422）。"""

    code = "AACE_CLASS4_INPUT_ERROR"
    status = 422


# 风险因子库（Min, Mode, Max, 说明）—— 与参考工作簿 Risk Factors 表一致。
_DEFAULT_RISK_FACTORS: dict[str, tuple[float, float, float, str]] = {
    "qty_site": (0.90, 1.00, 1.30, "土方/场地工程量"),
    "qty_equipment": (1.00, 1.00, 1.15, "设备数量"),
    "qty_piping": (1.00, 1.00, 1.25, "管道工程量"),
    "qty_arch": (0.90, 1.00, 1.20, "建筑工程量"),
    "qty_structure": (0.95, 1.00, 1.20, "结构工程量"),
    "qty_elec": (0.90, 1.00, 1.15, "电气工程量"),
    "qty_instrument": (0.95, 1.00, 1.15, "仪表工程量"),
    "qty_fire": (0.90, 1.00, 1.20, "消防工程量"),
    "qty_telecom": (0.90, 1.00, 1.15, "通讯工程量"),
    "qty_hvac": (0.90, 1.00, 1.20, "暖通工程量"),
    "mat_site": (0.95, 1.00, 1.30, "土方/铺装材料单价"),
    "mat_equipment": (0.90, 1.00, 1.15, "设备供应商报价"),
    "mat_piping": (0.98, 1.00, 1.30, "管道材料单价"),
    "mat_arch": (0.95, 1.00, 1.20, "建筑材料单价"),
    "mat_structure": (0.95, 1.00, 1.25, "结构材料单价"),
    "mat_elec": (0.95, 1.00, 1.15, "电气材料单价"),
    "mat_instrument": (0.85, 1.00, 1.10, "仪表设备单价"),
    "mat_fire": (0.95, 1.00, 1.25, "消防材料单价"),
    "mat_telecom": (0.95, 1.00, 1.15, "通讯设备单价"),
    "mat_hvac": (0.90, 1.00, 1.20, "暖通设备单价"),
    "labor_rate": (0.95, 1.00, 1.05, "人工费率"),
    "labor_prod": (0.95, 1.00, 1.10, "人工效率/生产率"),
    "dur_site": (0.95, 1.00, 1.15, "施工工期-土方/场地"),
    "dur_equipment": (0.95, 1.00, 1.10, "施工工期-设备安装"),
    "dur_piping": (0.90, 1.00, 1.25, "施工工期-管道安装"),
    "dur_arch": (0.95, 1.00, 1.15, "施工工期-建筑工程"),
    "dur_structure": (0.95, 1.00, 1.15, "施工工期-结构工程"),
    "dur_elec": (0.95, 1.00, 1.12, "施工工期-电气安装"),
    "dur_instrument": (0.90, 1.00, 1.20, "施工工期-仪表安装/调试"),
    "dur_fire": (0.95, 1.00, 1.15, "施工工期-消防/给排水"),
    "dur_telecom": (0.95, 1.00, 1.10, "施工工期-通讯"),
    "dur_hvac": (0.95, 1.00, 1.15, "施工工期-暖通"),
    "consu_rate": (0.90, 1.00, 1.20, "辅助材料单价"),
    "contr_distrib": (0.95, 1.00, 1.10, "分包商管理费"),
    "equip_rate": (0.90, 1.00, 1.20, "施工机械费率"),
    "freight": (0.95, 1.00, 1.30, "运输费用"),
    "rate_epcm": (0.95, 1.00, 1.15, "EPCM 管理费率"),
    "rate_eng_design": (0.95, 1.00, 1.15, "设计费/详细设计范围"),
    "rate_supervision": (0.95, 1.00, 1.10, "监理费"),
    "rate_insurance": (0.95, 1.00, 1.15, "保险费"),
    "rate_commission": (0.95, 1.00, 1.20, "调试/临设/其他间接费"),
    "indirect_dur": (0.95, 1.00, 1.15, "项目工期延长→间接费增加"),
    "rate_owner_permits": (0.95, 1.00, 1.10, "报批/许可费"),
    "rate_owner_purchase": (0.90, 1.00, 1.20, "业主采购"),
    "rate_owner_connect": (0.95, 1.00, 1.15, "接驳费（水/电/气）"),
}

# A 类专业 → 五要素命中风险因子（与参考工作簿一致）。
DISCIPLINE_RISK_FACTORS: dict[str, dict[str, list[str]]] = {
    "A1": {
        "main": ["mat_site", "qty_site", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_site"],
        "consu": ["consu_rate", "qty_site"],
        "equip": ["equip_rate", "dur_site"],
    },
    "A2": {
        "main": ["mat_equipment", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_equipment"],
        "consu": ["consu_rate"],
        "equip": ["equip_rate"],
    },
    "A3": {
        "main": ["mat_piping", "qty_piping", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_piping", "contr_distrib"],
        "consu": ["consu_rate", "qty_piping"],
        "equip": ["equip_rate", "dur_piping"],
    },
    "A4": {
        "main": ["mat_arch", "qty_arch"],
        "labor": ["labor_rate", "labor_prod", "dur_arch", "contr_distrib"],
        "consu": ["consu_rate", "qty_arch"],
        "equip": ["equip_rate"],
    },
    "A5": {
        "main": ["mat_structure", "qty_structure"],
        "labor": ["labor_rate", "labor_prod", "dur_structure", "contr_distrib"],
        "consu": ["consu_rate", "qty_structure"],
        "equip": ["equip_rate", "dur_structure"],
    },
    "A6": {
        "main": ["mat_elec", "qty_elec", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_elec"],
        "consu": ["consu_rate", "qty_elec"],
        "equip": ["equip_rate"],
    },
    "A7": {
        "main": ["mat_instrument", "qty_instrument", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_instrument", "contr_distrib"],
        "consu": ["consu_rate", "qty_instrument"],
        "equip": ["equip_rate"],
    },
    "A8": {
        "main": ["mat_fire", "qty_fire", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_fire", "contr_distrib"],
        "consu": ["consu_rate", "qty_fire"],
        "equip": ["equip_rate"],
    },
    "A9": {
        "main": ["mat_telecom", "qty_telecom", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_telecom"],
        "consu": ["consu_rate", "qty_telecom"],
        "equip": ["equip_rate"],
    },
    "A10": {
        "main": ["mat_hvac", "qty_hvac", "freight"],
        "labor": ["labor_rate", "labor_prod", "dur_hvac"],
        "consu": ["consu_rate", "qty_hvac"],
        "equip": ["equip_rate"],
    },
}

ELEMENTS: tuple[str, ...] = ("main", "labor", "consu", "equip")

_DEFAULT_DISCIPLINES: list[tuple[str, str]] = [
    ("A1", "General Plot Plan 总图/场地"),
    ("A2", "Equipment 设备"),
    ("A3", "Piping 管道"),
    ("A4", "Architecture 建筑"),
    ("A5", "Structure 结构"),
    ("A6", "Electrical 电气"),
    ("A7", "Instrument 仪表"),
    ("A8", "Fire Fighting & Plumbing 消防/给排水"),
    ("A9", "Telecom 通讯"),
    ("A10", "HVAC 暖通"),
]

_DEFAULT_INDIRECT_GROUPS: list[dict[str, Any]] = [
    {"key": "epcm", "name": "EPCM 管理", "risk_factors": ["rate_epcm", "indirect_dur"]},
    {
        "key": "eng_design",
        "name": "设计与详细设计",
        "risk_factors": ["rate_eng_design", "indirect_dur"],
    },
    {
        "key": "supervision",
        "name": "监理/第三方检验",
        "risk_factors": ["rate_supervision", "indirect_dur"],
    },
    {
        "key": "insurance",
        "name": "保险",
        "risk_factors": ["rate_insurance", "indirect_dur"],
    },
    {
        "key": "commission",
        "name": "调试/临设/其他间接费",
        "risk_factors": ["rate_commission", "indirect_dur"],
    },
]

_DEFAULT_OWNER_GROUPS: list[dict[str, Any]] = [
    {"key": "permits", "name": "报批/许可", "risk_factors": ["rate_owner_permits"]},
    {"key": "purchase", "name": "业主采购", "risk_factors": ["rate_owner_purchase"]},
    {"key": "connect", "name": "接驳（水/电/气）", "risk_factors": ["rate_owner_connect"]},
]


def get_defaults() -> dict[str, Any]:
    """返回前端表单初始化默认值（风险因子库 + 专业/费用组模板）。"""
    return {
        "currency": "RMB",
        "exchange_rate": 7.514,
        "direct_disciplines": [
            {
                "code": code,
                "name": name,
                "risk_factors": DISCIPLINE_RISK_FACTORS.get(code, {}),
            }
            for code, name in _DEFAULT_DISCIPLINES
        ],
        "indirect_groups": [dict(g) for g in _DEFAULT_INDIRECT_GROUPS],
        "owner_groups": [dict(g) for g in _DEFAULT_OWNER_GROUPS],
        "risk_factors": [
            {"name": n, "min": mn, "mode": md, "max": mx, "description": desc}
            for n, (mn, md, mx, desc) in _DEFAULT_RISK_FACTORS.items()
        ],
    }


def _merge_risk_factors(overrides: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    """默认因子库 + 用户覆盖（按 name），并校验三角分布参数。"""
    merged: dict[str, dict[str, Any]] = {
        n: {"name": n, "min": mn, "mode": md, "max": mx, "description": desc}
        for n, (mn, md, mx, desc) in _DEFAULT_RISK_FACTORS.items()
    }
    for item in overrides or []:
        name = str(item["name"]).strip()
        if not name:
            raise AaceClass4InputError("风险因子 name 不能为空")
        mn, md, mx = float(item["min"]), float(item["mode"]), float(item["max"])
        if mn <= 0 or md <= 0 or mx <= 0:
            raise AaceClass4InputError(f"风险因子 {name} 的 Min/Mode/Max 必须 > 0")
        if not (mn <= md <= mx):
            raise AaceClass4InputError(f"风险因子 {name} 必须满足 Min ≤ Mode ≤ Max")
        if name not in merged:
            raise AaceClass4InputError(f"未知风险因子：{name}")
        prev = merged[name]
        merged[name] = {
            "name": name,
            "min": mn,
            "mode": md,
            "max": mx,
            "description": str(item.get("description") or prev.get("description", "")),
        }
    return merged


def _factor_names_valid(
    names: list[str], rf_map: dict[str, dict[str, Any]], owner: str
) -> list[str]:
    for name in names:
        if name not in rf_map:
            raise AaceClass4InputError(f"{owner} 引用了未知风险因子：{name}")
    return list(names)


def _prod_mode(names: list[str], rf_map: dict[str, dict[str, Any]]) -> float:
    result = 1.0
    for n in names:
        result *= float(rf_map[n]["mode"])
    return result


def calculate_aace_class4(payload: dict[str, Any]) -> dict[str, Any]:
    """执行 AACE Class 4 汇总 + 确定性 Mode 模型 + 蒙特卡洛分析。"""
    exchange_rate = float(payload.get("exchange_rate") or 1.0)
    if exchange_rate <= 0:
        raise AaceClass4InputError("exchange_rate 必须 > 0")
    currency = str(payload.get("currency") or "RMB")
    project_name = str(payload.get("project_name") or "")
    samples = int(payload.get("monte_carlo_samples") or 10000)
    seed = int(payload.get("random_seed") if payload.get("random_seed") is not None else 42)
    if samples < 100:
        raise AaceClass4InputError("monte_carlo_samples 必须 ≥ 100")

    rf_map = _merge_risk_factors(payload.get("risk_factors"))

    # 预生成样本（仅抽实际引用的因子，全部使用同一随机序列）。
    rng = np.random.RandomState(seed)
    rf_samples: dict[str, np.ndarray] = {}

    def samples_for(name: str) -> np.ndarray:
        if name not in rf_samples:
            spec = rf_map[name]
            if spec["min"] == spec["max"]:
                rf_samples[name] = np.full(samples, spec["min"], dtype=float)
            else:
                rf_samples[name] = rng.triangular(
                    spec["min"], spec["mode"], spec["max"], samples
                )
        return rf_samples[name]

    # 按因子库固定顺序预生成全部样本（与参考脚本同一随机序列）。
    for _name in rf_map:
        samples_for(_name)

    simulated = np.zeros(samples, dtype=float)

    # ── A. Direct cost ────────────────────────────────────────────────
    direct_rows: list[dict[str, Any]] = []
    direct_base = 0.0
    direct_mode = 0.0
    for disc in payload.get("direct") or []:
        code = str(disc["code"]).strip()
        if not code:
            raise AaceClass4InputError("direct[].code 不能为空")
        name = str(disc.get("name") or code)
        mapping = DISCIPLINE_RISK_FACTORS.get(code, {})
        elements_out: list[dict[str, Any]] = []
        row_total = 0.0
        row_mode = 0.0
        for elem in ELEMENTS:
            amount = float(disc.get(elem) or 0.0)
            if amount < 0:
                raise AaceClass4InputError(f"{code}.{elem} 不能为负")
            factor_names = _factor_names_valid(
                mapping.get(elem, []), rf_map, f"{code}.{elem}"
            )
            mult = _prod_mode(factor_names, rf_map)
            mode_cost = amount * mult
            row_total += amount
            row_mode += mode_cost
            if amount and factor_names:
                elem_mult = np.ones(samples, dtype=float)
                for fn in factor_names:
                    elem_mult = elem_mult * samples_for(fn)
                simulated += amount * elem_mult
            elements_out.append(
                {
                    "element": elem,
                    "amount": amount,
                    "risk_factors": factor_names,
                    "mode_multiplier": mult,
                    "mode_cost": mode_cost,
                }
            )
        direct_base += row_total
        direct_mode += row_mode
        direct_rows.append(
            {
                "code": code,
                "name": name,
                "main": float(disc.get("main") or 0.0),
                "labor": float(disc.get("labor") or 0.0),
                "consu": float(disc.get("consu") or 0.0),
                "equip": float(disc.get("equip") or 0.0),
                "total": row_total,
                "mode_cost": row_mode,
                "elements": elements_out,
            }
        )

    # ── B. Indirect cost ──────────────────────────────────────────────
    indirect_rows = _group_rows(
        payload.get("indirect"), rf_map, samples_for, simulated, "indirect"
    )
    indirect_base = sum(r["amount"] for r in indirect_rows)
    indirect_mode = sum(r["mode_cost"] for r in indirect_rows)

    # ── C. Tax (确定性) ───────────────────────────────────────────────
    tax_rows: list[dict[str, Any]] = []
    tax_base = 0.0
    for item in payload.get("tax_items") or []:
        amount = float(item.get("amount") or 0.0)
        if amount < 0:
            raise AaceClass4InputError("tax_items[].amount 不能为负")
        tax_base += amount
        tax_rows.append(
            {
                "code": str(item.get("code") or ""),
                "description": str(item.get("description") or ""),
                "amount": amount,
            }
        )
    simulated += tax_base

    # ── D. Owner's cost ───────────────────────────────────────────────
    owner_rows = _group_rows(
        payload.get("owner_groups"), rf_map, samples_for, simulated, "owner_groups"
    )
    owner_base = sum(r["amount"] for r in owner_rows)
    owner_mode = sum(r["mode_cost"] for r in owner_rows)

    base_total = direct_base + indirect_base + tax_base + owner_base
    mode_total = direct_mode + indirect_mode + tax_base + owner_mode

    percentiles = {
        f"p{p}": float(np.percentile(simulated, p))
        for p in (10, 20, 50, 80, 85, 90, 95)
    }
    mean = float(np.mean(simulated))
    std_dev = float(np.std(simulated))
    mc = {
        "samples": samples,
        "seed": seed,
        **percentiles,
        "mean": mean,
        "std_dev": std_dev,
        "coefficient_of_variation": (std_dev / mean) if mean else 0.0,
        "min": float(np.min(simulated)),
        "max": float(np.max(simulated)),
    }

    contingency = [
        {
            "scheme": "基础估算",
            "confidence": None,
            "total": base_total,
            "total_usd": base_total / exchange_rate,
            "contingency": 0.0,
            "contingency_usd": 0.0,
            "ratio": 0.0,
            "recommended": False,
        }
    ]
    for scheme, p, recommended in (
        ("激进", 80, False),
        ("推荐", 85, True),
        ("保守", 90, False),
    ):
        total = percentiles[f"p{p}"]
        cont = total - base_total
        contingency.append(
            {
                "scheme": scheme,
                "confidence": f"P{p}",
                "total": total,
                "total_usd": total / exchange_rate,
                "contingency": cont,
                "contingency_usd": cont / exchange_rate,
                "ratio": (cont / base_total) if base_total else 0.0,
                "recommended": recommended,
            }
        )

    mode_eq_one = sum(1 for v in rf_map.values() if abs(float(v["mode"]) - 1.0) < 1e-9)
    checks = [
        {
            "name": "MC P85 > MC P50",
            "passed": percentiles["p85"] > percentiles["p50"],
            "detail": f"P85={percentiles['p85']:.2f}, P50={percentiles['p50']:.2f}",
        },
        {
            "name": "MC P90 > MC P85",
            "passed": percentiles["p90"] > percentiles["p85"],
            "detail": f"P90={percentiles['p90']:.2f}, P85={percentiles['p85']:.2f}",
        },
        {
            "name": "风险因子 Mode=1.0 数量",
            "passed": mode_eq_one > 0,
            "detail": f"{mode_eq_one} 个",
        },
        {
            "name": "基础估算 > 0",
            "passed": base_total > 0,
            "detail": f"{base_total:.2f}",
        },
    ]

    used_names = {
        fn
        for row in direct_rows
        for e in row["elements"]
        for fn in e["risk_factors"]
    } | {fn for row in indirect_rows + owner_rows for fn in row["risk_factors"]}
    risk_factors_out = [
        rf_map[n] for n in rf_map if n in used_names
    ]

    return {
        "project_name": project_name,
        "currency": currency,
        "exchange_rate": exchange_rate,
        "direct_total": direct_base,
        "indirect_total": indirect_base,
        "tax_total": tax_base,
        "owner_total": owner_base,
        "base_total": base_total,
        "base_total_usd": base_total / exchange_rate,
        "mode_total": mode_total,
        "mode_total_usd": mode_total / exchange_rate,
        "direct": direct_rows,
        "indirect": indirect_rows,
        "tax": tax_rows,
        "owner": owner_rows,
        "risk_factors": risk_factors_out,
        "monte_carlo": mc,
        "contingency": contingency,
        "checks": checks,
    }


def _group_rows(
    groups: list[dict[str, Any]] | None,
    rf_map: dict[str, dict[str, Any]],
    samples_for,
    simulated: np.ndarray,
    owner: str,
) -> list[dict[str, Any]]:
    """B/D 组汇总：金额 × 命中风险因子乘积。"""
    rows: list[dict[str, Any]] = []
    for group in groups or []:
        key = str(group.get("key") or "").strip()
        if not key:
            raise AaceClass4InputError(f"{owner}[].key 不能为空")
        name = str(group.get("name") or key)
        amount = float(group.get("amount") or 0.0)
        if amount < 0:
            raise AaceClass4InputError(f"{owner}.{key}.amount 不能为负")
        factor_names = _factor_names_valid(
            list(group.get("risk_factors") or []), rf_map, f"{owner}.{key}"
        )
        mult = _prod_mode(factor_names, rf_map)
        if amount and factor_names:
            group_mult = np.ones_like(simulated)
            for fn in factor_names:
                group_mult = group_mult * samples_for(fn)
            simulated += amount * group_mult
        rows.append(
            {
                "key": key,
                "name": name,
                "amount": amount,
                "risk_factors": factor_names,
                "mode_multiplier": mult,
                "mode_cost": amount * mult,
            }
        )
    return rows
