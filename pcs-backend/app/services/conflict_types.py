"""冲突检测的**公共类型**（Conflict / ConflictLevel / ConflictReport）。

⚠️ **为什么单独一个模块**（2026-12-06 · TODO-035 批 C）：
`app/services/proii_rules.py`（PRO/II 的 22 条规则）要用这三个类型，
而 `conflict_resolver.py` 又要用 `PROII_RULES` ⇒ ⇒ ⇒ 若类型留在 resolver 里
⇒ ⇒ ⇒ 两个模块**互相 import** ⇒ ⇒ ⇒ **循环依赖**。

⇒ ⇒ ⇒ 把**类型**抽到这里 ⇒ ⇒ ⇒
`conflict_types` ← `conflict_resolver` ← `proii_rules` ⇒ ⇒ ⇒ **单向**。

⚠️ `conflict_resolver` **原样再导出**这三个名字 ⇒ ⇒ ⇒
既有调用方（`stream_service` / `import_service` / `api/v1/streams` + 5 个测试文件）
**不用改 import** ⇒ ⇒ ⇒ 类对象**同一个**（不是复制）⇒ ⇒ ⇒ `isinstance` 判定照旧成立。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ConflictLevel(str, Enum):
    """冲突三级。"""

    BLOCK = "BLOCK"
    WARN = "WARN"
    INFO = "INFO"


@dataclass(frozen=True)
class Conflict:
    """单条冲突。code 前缀：SIM-V / SIM-E / PR-V / PRX-V。"""

    level: ConflictLevel
    code: str
    message: str
    stream_name: str | None = None
    unit_id: str | None = None
    field: str | None = None


@dataclass
class ConflictReport:
    """冲突报告：分三级聚合 + 统计。"""

    blocks: list[Conflict] = field(default_factory=list)
    warnings: list[Conflict] = field(default_factory=list)
    infos: list[Conflict] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # 自动统计（避免调用方手工维护）
        self.stats = {
            "BLOCK": len(self.blocks),
            "WARN": len(self.warnings),
            "INFO": len(self.infos),
            "TOTAL": len(self.blocks) + len(self.warnings) + len(self.infos),
        }

    @property
    def has_blocks(self) -> bool:
        return bool(self.blocks)

    @property
    def has_warnings(self) -> bool:
        return bool(self.warnings)

    def add(self, c: Conflict) -> None:
        """添加一条 Conflict 到 Report（按 level 分桶）。

        步骤：
        1. 按 c.level 分发到 blocks/warnings/infos 三个桶
           - BLOCK：阻断级（必须解决才能继续）
           - WARN：警告级（不阻断，UI 提示）
           - 其他（INFO）：信息级
        2. stats 计数：对应 level 自增 + TOTAL 自增

        调用方应保证 c 已通过 Conflict 构造校验；add 不做 schema 二次校验。
        """
        if c.level == ConflictLevel.BLOCK:
            self.blocks.append(c)
        elif c.level == ConflictLevel.WARN:
            self.warnings.append(c)
        else:
            self.infos.append(c)
        # 维护 stats
        self.stats[c.level.value] += 1
        self.stats["TOTAL"] += 1
