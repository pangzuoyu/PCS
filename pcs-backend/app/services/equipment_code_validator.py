"""设备编号格式验证规则（EQP-V01..V08）与编号校验。

设备编号不自动取号，模板只描述「固定分段 + 枚举/正则」；
计算/保存时按有效模板校验手填设备编号。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any


class Severity(str, Enum):
    ERROR = "ERROR"
    WARN = "WARN"


@dataclass
class EquipmentCodeValidationResult:
    rule_id: str
    severity: Severity
    message: str
    field: str | None = None


@dataclass
class EquipmentCodeCheckOutcome:
    valid: bool
    errors: list[str]
    segments: dict[str, str]


_VALID_SEGMENT_TYPES = {"enum", "free_text", "constant", "delimiter"}


class EquipmentCodeValidator:
    """设备编号模板格式校验（EQP-V01..V08）。"""

    @classmethod
    def validate_format_definition(
        cls, fmt: dict[str, Any] | None,
    ) -> list[EquipmentCodeValidationResult]:
        issues: list[EquipmentCodeValidationResult] = []
        if not isinstance(fmt, dict) or not isinstance(fmt.get("segments"), list):
            return [
                EquipmentCodeValidationResult(
                    "EQP-V01", Severity.ERROR, "format_definition_json 缺少 segments 列表",
                )
            ]
        raw_segments = [s for s in fmt["segments"] if isinstance(s, dict)]
        if not raw_segments:
            issues.append(
                EquipmentCodeValidationResult(
                    "EQP-V01", Severity.ERROR, "模板至少需要一个分段",
                )
            )

        keys = [str(s.get("key") or "").strip() for s in raw_segments]
        if any(not k for k in keys):
            issues.append(
                EquipmentCodeValidationResult(
                    "EQP-V02", Severity.ERROR, "分段 key 不能为空",
                )
            )
        non_empty_keys = [k for k in keys if k]
        dups = sorted({
            k for k in non_empty_keys if non_empty_keys.count(k) > 1
        })
        if dups:
            issues.append(
                EquipmentCodeValidationResult(
                    "EQP-V02", Severity.ERROR, f"分段 key 重复 {dups}",
                )
            )

        total = 0
        seen_optional = False
        for idx, seg in enumerate(raw_segments):
            key = str(seg.get("key") or f"seg{idx + 1}")
            seg_type = str(seg.get("type") or "").strip().lower()
            if seg_type not in _VALID_SEGMENT_TYPES:
                issues.append(
                    EquipmentCodeValidationResult(
                        "EQP-V03", Severity.ERROR,
                        f"分段 {key} 类型 {seg_type!r} 不受支持"
                        "（支持 enum / free_text / constant / delimiter）",
                    )
                )
            try:
                length = int(seg.get("length") or 0)
            except (TypeError, ValueError):
                length = 0
            if seg_type == "delimiter":
                sep = str(seg.get("separator") or fmt.get("separator") or "")
                if not sep:
                    issues.append(
                        EquipmentCodeValidationResult(
                            "EQP-V04", Severity.ERROR,
                            f"分隔符段 {key} 缺少 separator",
                        )
                    )
                total += len(sep)
            else:
                if length <= 0:
                    issues.append(
                        EquipmentCodeValidationResult(
                            "EQP-V04", Severity.ERROR,
                            f"分段 {key} 长度必须为正整数",
                        )
                    )
                total += max(0, length)
                if seg_type == "enum":
                    values = [
                        str(v).strip() for v in (seg.get("values") or [])
                        if str(v).strip()
                    ]
                    if not values:
                        issues.append(
                            EquipmentCodeValidationResult(
                                "EQP-V05", Severity.ERROR,
                                f"枚举段 {key} values 不能为空",
                            )
                        )
                elif seg_type == "free_text":
                    pattern = seg.get("regex")
                    if pattern:
                        try:
                            re.compile(str(pattern))
                        except re.error as exc:
                            issues.append(
                                EquipmentCodeValidationResult(
                                    "EQP-V06", Severity.ERROR,
                                    f"分段 {key} 正则无效：{exc}",
                                )
                            )
                required = seg.get("required", True) is not False
                if not required:
                    seen_optional = True
            if seg_type != "delimiter":
                required = seg.get("required", True) is not False
                if seen_optional and required:
                    issues.append(
                        EquipmentCodeValidationResult(
                            "EQP-V07", Severity.ERROR,
                            f"必填段 {key} 不能位于可选段之后",
                        )
                    )

        if total > 50:
            issues.append(
                EquipmentCodeValidationResult(
                    "EQP-V08", Severity.ERROR,
                    f"格式总长度 {total} > 50",
                )
            )
        return issues

    @classmethod
    def has_errors(cls, results: list[EquipmentCodeValidationResult]) -> bool:
        return any(r.severity == Severity.ERROR for r in results)

    @classmethod
    def validate_code(
        cls, fmt: dict[str, Any], code: str,
    ) -> EquipmentCodeCheckOutcome:
        """按模板校验设备编号，返回 valid/errors/已解析分段。"""
        errors: list[str] = []
        segments_parsed: dict[str, str] = {}
        raw = (code or "").strip()
        if not raw:
            return EquipmentCodeCheckOutcome(False, ["设备编号不能为空"], {})
        fmt_issues = [
            i for i in cls.validate_format_definition(fmt)
            if i.severity == Severity.ERROR
        ]
        if fmt_issues:
            return EquipmentCodeCheckOutcome(
                False, [i.message for i in fmt_issues], {},
            )

        segs = sorted(
            [s for s in fmt["segments"] if isinstance(s, dict)],
            key=lambda s: int(s.get("position") or 0),
        )
        separator = str(fmt.get("separator") or "")
        pos = 0
        for idx, seg in enumerate(segs):
            key = str(seg.get("key") or f"seg{idx + 1}")
            seg_type = str(seg.get("type") or "").lower()
            required = seg.get("required", True) is not False
            if seg_type == "delimiter":
                expected_sep = str(seg.get("separator") or separator)
                if expected_sep:
                    if raw[pos:pos + len(expected_sep)] != expected_sep:
                        errors.append(
                            f"第 {idx + 1} 段分隔符应为 {expected_sep!r}"
                        )
                        break
                    pos += len(expected_sep)
                continue
            length = int(seg.get("length") or 1)
            chunk = raw[pos:pos + length]
            if len(chunk) < length:
                if required:
                    errors.append(
                        f"段 {key} 需要 {length} 位，实际不足"
                    )
                    break
                continue
            pos += length
            if seg_type == "enum":
                values = [str(v) for v in (seg.get("values") or [])]
                if chunk not in values:
                    errors.append(
                        f"段 {key} 值 {chunk!r} 不在允许值 {values!r}"
                    )
            elif seg_type == "constant":
                expected = str(seg.get("value") or "")
                if chunk != expected:
                    errors.append(
                        f"段 {key} 应为常量 {expected!r}，实际 {chunk!r}"
                    )
            elif seg_type == "free_text":
                pattern = seg.get("regex")
                if pattern and not re.fullmatch(str(pattern), chunk):
                    errors.append(
                        f"段 {key} 值 {chunk!r} 不匹配规则 {pattern!r}"
                    )
            segments_parsed[key] = chunk
            # 段间默认分隔符
            if separator and idx < len(segs) - 1:
                next_seg = segs[idx + 1]
                if next_seg.get("type") != "delimiter":
                    if raw[pos:pos + len(separator)] != separator:
                        errors.append(
                            f"段 {key} 后缺少分隔符 {separator!r}"
                        )
                        break
                    pos += len(separator)
        if pos < len(raw) and not errors:
            errors.append(f"设备编号存在多余字符 {raw[pos:]!r}")
        if not errors:
            # 校验 required 段均已覆盖
            for seg in segs:
                key = str(seg.get("key") or "")
                if seg.get("required", True) is not False and \
                        seg.get("type") != "delimiter" and \
                        key and key not in segments_parsed:
                    errors.append(f"缺少必填段 {key}")
        return EquipmentCodeCheckOutcome(
            valid=not errors, errors=errors, segments=segments_parsed,
        )


__all__ = [
    "EquipmentCodeCheckOutcome",
    "EquipmentCodeValidationResult",
    "EquipmentCodeValidator",
    "Severity",
]
