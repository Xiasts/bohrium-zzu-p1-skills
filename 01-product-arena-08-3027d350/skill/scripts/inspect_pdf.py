#!/usr/bin/env python3
"""PDF structural triage and anomaly detector.

Probes environment capabilities, checks encryption, extracts per-page text density,
image coverage, font/CMap garbling rate, suspected scanned pages, and column layout.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_backends import (  # noqa: E402
    _get_pdfinfo_metadata,
    analyze_text_health,
    extract_pages_auto,
    probe_capabilities,
    safe_print_json,
)


def _get_pdfimages_counts(pdf_path: Path) -> Dict[int, int]:
    counts: Dict[int, int] = {}
    if not shutil.which("pdfimages"):
        return counts
    try:
        proc = subprocess.run(
            ["pdfimages", "-list", str(pdf_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
        if proc.returncode != 0:
            return counts
        for ln in proc.stdout.splitlines()[2:]:
            parts = ln.split()
            if parts and parts[0].isdigit():
                pno = int(parts[0])
                counts[pno] = counts.get(pno, 0) + 1
    except (subprocess.SubprocessError, OSError):
        pass
    return counts


def _estimate_columns(lines: List[Any], page_width: float) -> int:
    """Rough gutter scan over mid-page lines to flag single vs multi-column layout."""
    if len(lines) < 6 or page_width <= 0:
        return 1
    best_gutter_hits = None
    best_left = 0
    best_right = 0
    for frac in (0.48, 0.50, 0.52):
        gx = page_width * frac
        cross = sum(1 for ln in lines if ln.x0 < gx - 4 and ln.x1 > gx + 4)
        left = sum(1 for ln in lines if ln.x1 <= gx + 4)
        right = sum(1 for ln in lines if ln.x0 >= gx - 4)
        if best_gutter_hits is None or cross < best_gutter_hits:
            best_gutter_hits = cross
            best_left = left
            best_right = right
    if best_gutter_hits is not None and best_gutter_hits <= max(1, int(0.12 * len(lines))) and best_left >= 3 and best_right >= 3:
        return 2
    return 1


def inspect_pdf(
    pdf_path: Path,
    preextracted: Optional[Tuple[List[Dict[str, Any]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    caps = probe_capabilities()
    report: Dict[str, Any] = {
        "pdf_path": str(pdf_path),
        "file_exists": pdf_path.is_file(),
        "file_size_bytes": pdf_path.stat().st_size if pdf_path.is_file() else 0,
        "capabilities": caps,
        "status": "ok",
        "anomalies": [],
        "pages": [],
    }
    if not pdf_path.is_file():
        report["status"] = "missing_file"
        report["anomalies"].append({"type": "missing_file", "severity": "critical", "detail": f"File not found: {pdf_path}"})
        return report

    pdfinfo_meta = _get_pdfinfo_metadata(pdf_path)
    if pdfinfo_meta:
        report["pdfinfo"] = pdfinfo_meta
        err_msg = pdfinfo_meta.get("pdfinfo_error", "")
        if "Incorrect password" in err_msg or "encrypted" in err_msg.lower():
            report["status"] = "encrypted"
            report["anomalies"].append({"type": "encrypted_pdf", "severity": "critical", "detail": err_msg})
            return report

    img_counts = _get_pdfimages_counts(pdf_path)

    if preextracted is not None:
        pages, backend_meta = preextracted
    else:
        try:
            pages, backend_meta = extract_pages_auto(pdf_path)
        except PermissionError as exc:
            report["status"] = "encrypted"
            report["anomalies"].append({"type": "encrypted_pdf", "severity": "critical", "detail": str(exc)})
            return report
        except Exception as exc:
            report["status"] = "parse_failed"
            report["anomalies"].append({"type": "extraction_error", "severity": "critical", "detail": str(exc)})
            return report

    report["backend_used"] = backend_meta
    report["total_pages"] = len(pages)

    scanned_pages: List[int] = []
    blank_pages: List[int] = []
    garbled_pages: List[int] = []
    rotated_pages: List[int] = []
    multi_col_pages: List[int] = []

    for p in pages:
        pno = int(p["page"])
        lines = p["lines"]
        page_text = "\n".join(ln.text for ln in lines)
        health = analyze_text_health(page_text)
        n_images = len(p.get("image_boxes", [])) or img_counts.get(pno, 0)
        est_cols = _estimate_columns(lines, p["width"])

        page_flags: List[str] = []
        if health["char_count"] < 40 and n_images > 0:
            page_flags.append("low_text_or_scanned")
            scanned_pages.append(pno)
        elif health["char_count"] == 0 and n_images == 0:
            page_flags.append("blank_or_vector_only_page")
            blank_pages.append(pno)
        if health["garbled_ratio"] > 0.03 or health["cid_hits"] >= 3 or health["replacement_hits"] >= 3:
            page_flags.append("garbled_font_or_cmap")
            garbled_pages.append(pno)
        if int(p.get("rotation", 0)) % 360 != 0:
            page_flags.append(f"rotated_{p['rotation']}")
            rotated_pages.append(pno)
        if est_cols >= 2:
            multi_col_pages.append(pno)

        report["pages"].append(
            {
                "page": pno,
                "width": p["width"],
                "height": p["height"],
                "rotation": p.get("rotation", 0),
                "line_count": len(lines),
                "char_count": health["char_count"],
                "image_count": n_images,
                "estimated_columns": est_cols,
                "text_health": health,
                "flags": page_flags,
            }
        )

    if scanned_pages:
        report["anomalies"].append(
            {
                "type": "scanned_or_empty_text_layer",
                "severity": "high" if len(scanned_pages) == len(pages) else "medium",
                "pages": scanned_pages,
                "action": "Render flagged pages to PNG and run OCR / visual inspection instead of fabricating missing text.",
            }
        )
    if blank_pages:
        report["anomalies"].append(
            {
                "type": "blank_or_vector_only_pages",
                "severity": "medium",
                "pages": blank_pages,
                "action": "Pages have zero text and zero raster images (could be blank or pure vector drawings); verify via PNG render.",
            }
        )
    if garbled_pages:
        report["anomalies"].append(
            {
                "type": "garbled_font_or_missing_cmap",
                "severity": "high",
                "pages": garbled_pages,
                "action": "Do not trust corrupted text spans; crop and inspect visually or run OCR.",
            }
        )
    if rotated_pages:
        report["anomalies"].append(
            {
                "type": "rotated_pages",
                "severity": "low",
                "pages": rotated_pages,
                "action": "Verify reading orientation on rotated pages.",
            }
        )
    if len(pages) == 0:
        report["status"] = "empty_pdf"
        report["anomalies"].append({"type": "zero_pages", "severity": "critical", "detail": "PDF contains 0 pages."})
    elif scanned_pages and len(scanned_pages) == len(pages):
        report["status"] = "scanned_needs_ocr"
    elif report["anomalies"]:
        report["status"] = "ok_with_anomalies"

    report["summary"] = {
        "total_pages": len(pages),
        "multi_column_pages": multi_col_pages,
        "scanned_pages": scanned_pages,
        "blank_or_vector_pages": blank_pages,
        "garbled_pages": garbled_pages,
        "rotated_pages": rotated_pages,
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect PDF health, layout complexity, and runtime backend capabilities.")
    parser.add_argument("pdf", type=Path, help="Input PDF file path")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Optional output JSON path")
    args = parser.parse_args()

    res = inspect_pdf(args.pdf)
    if args.out:
        import json
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        safe_print_json(res)


if __name__ == "__main__":
    main()
