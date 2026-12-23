"""测试用迷你 PMS Word 模板生成器（不使用 sample/ 下的真实文档）。"""

from __future__ import annotations

import io

from docx import Document

_DEFAULT_PT = (
    ("-29/38", "1.96"),
    ("50", "1.92"),
    ("100", "1.77"),
    ("150", "1.58"),
    ("200", "1.38"),
    ("250", "1.21"),
)


def build_pms_docx(
    class_codes: tuple[str, ...] = ("U6", "U7"),
    *,
    service: str = "Steam, Condensate",
    pt_pairs: tuple[tuple[str, str], ...] = _DEFAULT_PT,
) -> bytes:
    """生成含等级头表 + 三类组件表 + NOTE 的 `.docx` 字节。"""
    doc = Document()
    for code in class_codes:
        doc.add_paragraph(f"CLASS No.: {code}")
        _add_table(
            doc,
            [
                ["SERVICE", service, "BRANCH TABLE", "1"],
                ["C.A.", "1.6", "P.-T. RATING", "TEMP.°C", *[t for t, _ in pt_pairs]],
                ["PWHT", "No", "P.-T. RATING", "PRESS. MPa", *[p for _, p in pt_pairs]],
            ],
        )
        _add_table(
            doc,
            [
                ["名 称", "公称直径", "材料", "制 造", "端 部", "壁 厚", "标 准 号", "备 注"],
                ["ITEM", "NOM. SIZE", "MATERIAL", "PRODUCE", "END", "THK", "REF. NO", "NOTE"],
                ["管 子 PIPE", "1/2 – 2", "A106 Gr.B", "SMLS", "BE", "STD", "ASME B36.10", ""],
                ["90°弯头 90 ELBOW", "1/2 – 2", "A105", "", "SW", "CL.3000", "ASME B16.11", ""],
                ["", "2 – 6", "A234 WPB", "SMLS", "BW", "STD", "ASME B16.9", "1"],
                ["", "", "", "", "", "", "", ""],
            ],
        )
        _add_table(
            doc,
            [
                ["名 称", "公称直径", "材 料", "等 级", "类 型", "密封面", "标 准 号", "备 注"],
                ["ITEM", "NOM. SIZE", "MATERIAL", "CLASS", "TYPE", "FACE", "REF. NO", "NOTE"],
                ["法 兰 FLANGE", "1/2 – 6", "A105", "150LB", "WN", "RF", "ASME B16.5", ""],
                ["法 兰 盖 BLIND FLANGE", "", "", "", "", "", "", ""],
                [
                    "垫 片 GASKET",
                    "1/2 – 6",
                    "316/GRAPHITE",
                    "150LB",
                    "Spiral wound",
                    "RF",
                    "ASME B16.20",
                    "",
                ],
                [
                    "螺栓/螺母 S.BOLT /NUT x 2",
                    "1/2 – 6",
                    "A193 B7",
                    "150LB",
                    "",
                    "",
                    "ASME B18.2.2",
                    "",
                ],
            ],
        )
        _add_table(
            doc,
            [
                [
                    "名 称",
                    "公称直径",
                    "阀体 / 阀芯",
                    "等 级",
                    "端 部",
                    "类 型",
                    "阀 号",
                    "标 准号",
                    "备 注",
                ],
                [
                    "ITEM",
                    "NOM. SIZE",
                    "BODY/TRIM",
                    "CLASS",
                    "END",
                    "TYPE",
                    "VAL. NO",
                    "REF. NO",
                    "NOTE",
                ],
                [
                    "球 阀 BALL",
                    "1/2 – 2",
                    "WCB/316",
                    "150LB",
                    "RF",
                    "Floating ball",
                    "BAF1C01",
                    "BS 5351",
                    "",
                ],
                [
                    "闸 阀 GATE",
                    "1/2 – 2",
                    "A105/13%Cr",
                    "800LB",
                    "FNPT",
                    "BB, OS&Y",
                    "GAT8C01",
                    "API 602",
                    "",
                ],
            ],
        )
        doc.add_paragraph("NOTE:")
        doc.add_paragraph("1. 焊后接头应补涂锌粉漆")
    doc.add_paragraph("BRANCH CONNECTION TABLE 支管表 1")
    doc.add_paragraph("1/2 S")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _add_table(doc: Document, rows: list[list[str]]) -> None:
    width = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=width)
    for r_idx, row in enumerate(rows):
        for c_idx, value in enumerate(row):
            table.cell(r_idx, c_idx).text = value
