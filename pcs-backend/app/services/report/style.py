"""报表样式的**行为**部分 —— ADR-P8-001：样式驱动生成，替代 .dotx/.xltx 模板。

**优先级顺序是 默认 → 报表类型 → 项目 → 运行时**（用户 2026-10-08 裁决）。
ADR-P8-001 原文写的「默认 → 项目 → 报表类型 → 运行时」作废：报表类型级是公司
标准（默认值），项目级是更具体的上下文，应当覆盖它。反过来会让「项目级样式」
这一层失去存在意义。

## 哪些住这里、哪些住 `schemas`（批 A3-2 · T2-a）

| 住这里（**带行为**） | 住 `app/schemas/report_style.py`（**纯数据**） |
|---|---|
| `heat_detail_styles()` —— 造预设 | `Margins`·`HeaderFooterConfig`·`TableStyle`·`ReportStyle` |

⇒ ⇒ ⇒ 判据：**带行为的类/函数留 services，纯数据下沉 `schemas`**
⇒ ⇒ ⇒ 拆开之后 `app/schemas/report.py` 不必再引服务层 ⇒ ⇒ ⇒
`schemas → services` 归零。

⚠️ 本模块**再导出**那四个模型（`from app.schemas.report_style import …`）
⇒ ⇒ ⇒ 旧路径 `from app.services.report.style import ReportStyle` 仍然可用
⇒ ⇒ ⇒ 但**真相源在 `schemas`** ⇒ ⇒ ⇒ 改模型只改一处。
"""
from __future__ import annotations

from app.schemas.report_style import (
    HeaderFooterConfig,
    Margins,
    ReportStyle,
    TableStyle,
)

__all__ = [
    "HeaderFooterConfig",
    "Margins",
    "ReportStyle",
    "TableStyle",
    "heat_detail_styles",
    "resolve",
]


def heat_detail_styles(level: str = "BASIC",
                       exchanger_type: str | None = None) -> ReportStyle:
    """BASIC / DETAIL 两套预设（ADR-0028「模板源与输出样式」）。

    ADR 的「双模板」= 双套 ReportStyle + 字段映射配置，**不是** .dotx/.xltx
    文件（ADR-P8-001 已裁决全直接生成）。

    | 预设 | 版式 | 场景 |
    |---|---|---|
    | BASIC（A） | 纵向 A4、10pt 正文、斑马纹 | 快速预览、设备一览汇总、即席查询 |
    | DETAIL（B） | **横向 A4**、9pt 正文、无斑马纹 | 正式计算书、规格书、交付物 |

    DETAIL 横向：39+ 字段在纵向 A4 上会被挤成每字一行（PDF 侧已实测过
    `tag_numb\ner` 那种把单词劈两半的输出）。缩字号不如转横向 —— 横向能多
    放约 1.4 倍列宽，且 9pt 在纸面上仍可读。

    ⚠️ `locked_fields` 只作用于 `resolve()` 的**层级合并**，不约束本函数：
    公司强制标准（纸张规格、强制页眉页脚）由默认值锁，`orientation` 由
    **报表类型/明细级**决定 —— 否则「DETAIL 必须横向」这条 ADR 要求
    永远落不了地。两套预设的 `page_size` 一致（A4）。
    """
    from app.services.report.detail_level import check_level

    level = check_level(level)
    if exchanger_type is not None and exchanger_type not in ("AIR_COOLER", "SHELL_TUBE"):
        raise ValueError(
            f"heat_exchanger_type 只支持 AIR_COOLER / SHELL_TUBE，实得 {exchanger_type!r}")
    if level == "BASIC":
        return ReportStyle(
            orientation="portrait", font_size_body=10, font_size_heading=14,
            table=TableStyle(zebra_stripe=True),
            **_exchanger(exchanger_type),
        )
    # DETAIL：横向 + 更紧的字号 + 不斑马纹（列多时斑马纹会串行）
    landscape = not (exchanger_type == "SHELL_TUBE")
    return ReportStyle(
        orientation="landscape" if landscape else "portrait",
        font_size_body=9, font_size_heading=13,
        table=TableStyle(zebra_stripe=False, max_cell_chars=120),
        **_exchanger(exchanger_type),
    )


def _exchanger(exchanger_type: str | None) -> dict:
    """把 exchanger_type 挂到 ReportStyle 上（ADR 要求渲染器据此分支）。"""
    if exchanger_type is None:
        return {}
    return {"heat_exchanger_type": exchanger_type}


def resolve(*, defaults: ReportStyle, by_type: ReportStyle | None = None,
            project: ReportStyle | None = None,
            runtime: ReportStyle | None = None) -> ReportStyle:
    """四级优先级合并：**默认 → 报表类型 → 项目 → 运行时**。

    三个层都是**可选**的 —— 调用方常常只有一两层，给了默认值比逼着传
    `project=None` 更不容易漏。

    只用**显式设置过**的字段覆盖（exclude_unset）—— 否则上层一个空
    `ReportStyle()` 会把下层全部字段清成默认值（Review Focus #2）。
    pydantic v2 的 `ReportStyle()` 不会把「取了默认值」算作已设置，
    所以 `exclude_unset` 对空层是安全的。

    `defaults.locked_fields` 里的字段任何层都改不了。
    """
    merged = defaults.model_dump()
    for layer in (by_type, project, runtime):
        if layer is None:
            continue
        for k, v in layer.model_dump(exclude_unset=True).items():
            if v is not None and k not in defaults.locked_fields:
                merged[k] = v
    # ⚠️ 上一行是**必需**的，不是重复：locked_fields 本身也是一个可被
    # exclude_unset 命中的**键名**。循环里的 `k not in defaults.locked_fields`
    # 检查的是「值」不是「键名」，拦不住对 locked_fields 自身的覆盖 ——
    # 上层传 locked_fields={"font_size_body"} 就能给自己解锁。合并后必须还原。
    merged["locked_fields"] = defaults.locked_fields
    return ReportStyle.model_validate(merged)
