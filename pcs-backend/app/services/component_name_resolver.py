"""组分名 → 规范名 + CAS（Excel / .out 导入共用）。

先走组分别名表（``resolve_alias("COMPONENT_NAME", ...)``），再查
``CAS_BY_COMPONENT``；两者之间补一次空白/连字符 → 下划线归一，使
``n-Butane`` / ``Hydrogen Sulfide`` 这类自然写法也能解析。

查不到 ⇒ ``(None, None)``：调用方保留原名并告警，**不编 CAS**。
"""
from __future__ import annotations

import re

from app.services.alias_registry import resolve_alias
from app.services.component_cas import cas_for_component

_PSEUDO_HINTS = (
    "NBP ",
    "NBP",
    "C5+",
    "PSEUDO",
    "虚拟组分",
)


def resolve_component_name(raw: str) -> tuple[str | None, str | None]:
    """返回 ``(canonical_name, cas)``；无法识别时两者均为 ``None``。"""
    name = (raw or "").strip()
    if not name:
        return None, None

    canonical = resolve_alias("COMPONENT_NAME", name)
    cas = cas_for_component(canonical)
    if cas is not None:
        return canonical, cas

    # 自然写法（空格/连字符）→ 规范名常见形式（下划线）
    normalized = re.sub(r"[\s\-]+", "_", name).upper()
    cas = cas_for_component(normalized)
    if cas is not None:
        return normalized, cas

    # 再试一次别名表（例如下划线形式在 registry 中有别名）
    canonical2 = resolve_alias("COMPONENT_NAME", normalized)
    cas = cas_for_component(canonical2)
    if cas is not None:
        return canonical2, cas

    return None, None


def is_pseudo_component_name(raw: str) -> bool:
    """石油虚拟组分（NBP 馏程 / C5+ 等）启发式判别。"""
    upper = (raw or "").strip().upper()
    if not upper:
        return False
    return any(h in upper for h in _PSEUDO_HINTS)


PSEUDO_KEY_PREFIX = "PSEUDO:"
UNRESOLVED_KEY_PREFIX = "UNRESOLVED:"


def composition_key_for(kind: str, cas: str | None, name: str) -> str:
    """组分条目 → composition_json 键：已知组分用 CAS，其余用合成键。"""
    if kind == "KNOWN" and cas:
        return cas
    prefix = PSEUDO_KEY_PREFIX if kind == "PSEUDO" else UNRESOLVED_KEY_PREFIX
    return f"{prefix}{name.strip()}"


def is_synthetic_composition_key(key: str) -> bool:
    """是否为虚拟/未识别组分的合成组成键（非 CAS）。"""
    return key.startswith((PSEUDO_KEY_PREFIX, UNRESOLVED_KEY_PREFIX))


__all__ = [
    "PSEUDO_KEY_PREFIX",
    "UNRESOLVED_KEY_PREFIX",
    "composition_key_for",
    "is_pseudo_component_name",
    "is_synthetic_composition_key",
    "resolve_component_name",
]
