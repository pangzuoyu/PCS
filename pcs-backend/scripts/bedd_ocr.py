#!/usr/bin/env python3
"""Local PaddleOCR helper for BEDD scanned PDF import.

Usage: python bedd_ocr.py <image-dir>
Outputs JSON to stdout: {"pages": [{"file": "...", "lines": ["...", ...]}]}.

Runs outside the backend venv (selected by BEDD_OCR_PYTHON); no network access.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def _extract(result: Any) -> tuple[list[str], list[Any]]:
    if isinstance(result, dict):
        data = result.get("res", result)
        return list(data.get("rec_texts") or []), list(data.get("rec_polys") or [])
    data = getattr(result, "json", None)
    if isinstance(data, dict):
        inner = data.get("res", data)
        return list(inner.get("rec_texts") or []), list(inner.get("rec_polys") or [])
    texts = getattr(result, "rec_texts", None) or []
    polys = getattr(result, "rec_polys", None) or []
    return list(texts), list(polys)


def _box_xy(poly: Any) -> tuple[float, float, float, float, float, float]:
    points = [(float(p[0]), float(p[1])) for p in poly]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys), sum(xs) / len(xs), sum(ys) / len(ys)


def _reconstruct_lines(texts: list[str], polys: list[Any]) -> list[str]:
    items: list[dict[str, Any]] = []
    for idx, text in enumerate(texts):
        text = " ".join(str(text).split())
        if not text:
            continue
        if idx < len(polys) and polys[idx] is not None and len(polys[idx]) > 0:
            x1, y1, x2, y2, cx, cy = _box_xy(polys[idx])
            items.append(
                {"text": text, "x1": x1, "x2": x2, "cy": cy, "h": max(y2 - y1, 1.0)}
            )
        else:
            items.append({"text": text, "x1": 0.0, "x2": 0.0, "cy": float(idx * 30), "h": 12.0})
    if not items:
        return []
    items.sort(key=lambda it: (it["cy"], it["x1"]))
    rows: list[list[dict[str, Any]]] = []
    for item in items:
        if not rows:
            rows.append([item])
            continue
        row = rows[-1]
        row_cy = sum(it["cy"] for it in row) / len(row)
        tol = max(item["h"], max(it["h"] for it in row)) * 0.6
        if abs(item["cy"] - row_cy) <= tol:
            row.append(item)
        else:
            rows.append([item])
    lines: list[str] = []
    for row in rows:
        row.sort(key=lambda it: it["x1"])
        parts: list[str] = []
        prev_x2: float | None = None
        for item in row:
            if prev_x2 is not None and item["x1"] - prev_x2 > 35:
                parts.append("|")
            parts.append(item["text"])
            prev_x2 = item["x2"] if prev_x2 is None else max(prev_x2, item["x2"])
        lines.append(" ".join(parts))
    return lines


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: bedd_ocr.py <image-dir>", file=sys.stderr)
        return 2
    image_dir = Path(sys.argv[1])
    images = sorted(
        p for p in image_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if not images:
        print("no images found", file=sys.stderr)
        return 2
    from paddleocr import PaddleOCR

    # disable mkldnn: Paddle 3.x PIR runtime on some CPUs throws
    # ConvertPirAttribute2RuntimeAttribute not support without this.
    ocr = PaddleOCR(
        lang="ch",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
    )
    pages: list[dict[str, Any]] = []
    for image in images:
        results = ocr.predict(str(image))
        texts: list[str] = []
        polys: list[Any] = []
        for result in results or []:
            part_texts, part_polys = _extract(result)
            texts.extend(part_texts)
            polys.extend(part_polys)
        pages.append({"file": image.name, "lines": _reconstruct_lines(texts, polys)})
    print(json.dumps({"pages": pages}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
