#!/usr/bin/env python3
"""Table extraction, cross-page continuation linking, and targeted PNG crop / OCR fallback.

Supports pdfplumber, PyMuPDF Page.find_tables(), and a zero-external-dep geometric
word-grid detector for borderless / three-line academic tables (handling both top-
and bottom-captioned tables). Renders table crops and scanned/garbled page PNGs.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_backends import (  # noqa: E402
    WordBox,
    analyze_text_health,
    extract_pages_auto,
    has_module,
    has_pymupdf,
    import_pymupdf,
    render_page_region,
    run_ocr_on_image,
    safe_print_json,
)

TAB_CAP_RE = re.compile(r"^(?:Table|TABLE|表)\s*([IVXLCDM]+|[A-Za-z]?\d+(?:\.\d+)?)\s*(?:\([^)]+\))?\s*(?:[:.\-—–]|$)", re.IGNORECASE)
TAB_PROSE_VERB_RE = re.compile(r"^(?:Table|表)\s*[A-Za-z0-9.]+\s+(?:shows?|illustrates?|presents?|summarizes?|compares?|lists?|reports?|demonstrates?)\b", re.IGNORECASE)
CONT_RE = re.compile(r"(?:\bcont(?:inued|\.)\b|续表)", re.IGNORECASE)
TABLE_NOTE_RE = re.compile(r"^(?:Notes?|Source|Abbreviations?|\*|†|‡)\s*[:.]?", re.IGNORECASE)


def _cluster_rows_from_words(words: List[WordBox]) -> List[List[WordBox]]:
    if not words:
        return []
    sorted_w = sorted(words, key=lambda w: ((w.y0 + w.y1) / 2.0, w.x0))
    rows: List[List[WordBox]] = [[sorted_w[0]]]
    cur_cy = (sorted_w[0].y0 + sorted_w[0].y1) / 2.0
    for w in sorted_w[1:]:
        cy = (w.y0 + w.y1) / 2.0
        lh = max(6.0, w.y1 - w.y0)
        if abs(cy - cur_cy) <= 0.45 * lh:
            rows[-1].append(w)
            cur_cy = sum((x.y0 + x.y1) / 2.0 for x in rows[-1]) / len(rows[-1])
        else:
            rows.append([w])
            cur_cy = cy
    return [sorted(r, key=lambda w: w.x0) for r in rows]


def _group_row_cells(row: List[WordBox], gap_thresh: float = 9.0) -> List[Dict[str, Any]]:
    if not row:
        return []
    cells: List[List[WordBox]] = [[row[0]]]
    for w in row[1:]:
        prev = cells[-1][-1]
        if w.x0 - prev.x1 <= gap_thresh:
            cells[-1].append(w)
        else:
            cells.append([w])
    return [
        {
            "text": " ".join(x.text for x in c),
            "x0": min(x.x0 for x in c),
            "x1": max(x.x1 for x in c),
            "y0": min(x.y0 for x in c),
            "y1": max(x.y1 for x in c),
            "word_count": len(c),
        }
        for c in cells
    ]


def _infer_column_intervals(row_cells_list: List[List[Dict[str, Any]]]) -> List[Tuple[float, float]]:
    all_spans = sorted((c["x0"], c["x1"]) for rc in row_cells_list for c in rc)
    if not all_spans:
        return []
    cols: List[List[float]] = [[all_spans[0][0], all_spans[0][1]]]
    for s, e in all_spans[1:]:
        c0, c1 = cols[-1]
        ov = min(c1, e) - max(c0, s)
        min_w = max(1.0, min(c1 - c0, e - s))
        if ov > 0.25 * min_w:
            cols[-1][0] = min(c0, s)
            cols[-1][1] = max(c1, e)
        else:
            cols.append([s, e])
    return [(round(c[0], 2), round(c[1], 2)) for c in cols]


def _build_matrix_from_rows(row_cells_list: List[List[Dict[str, Any]]], col_intervals: List[Tuple[float, float]]) -> List[List[str]]:
    ncols = len(col_intervals)
    matrix: List[List[str]] = []
    for rc in row_cells_list:
        row_arr = [""] * ncols
        for cell in rc:
            cc = (cell["x0"] + cell["x1"]) / 2.0
            best_idx = 0
            best_score = -1e9
            for idx, (cx0, cx1) in enumerate(col_intervals):
                ov = min(cx1, cell["x1"]) - max(cx0, cell["x0"])
                dist = abs(cc - (cx0 + cx1) / 2.0)
                score = ov * 10.0 - dist * 0.1
                if score > best_score:
                    best_score = score
                    best_idx = idx
            row_arr[best_idx] = (row_arr[best_idx] + " " + cell["text"]).strip()
        matrix.append(row_arr)
    return matrix


def _matrix_to_markdown(headers: List[str], rows: List[List[str]]) -> str:
    if not headers and not rows:
        return ""
    hdr = headers if headers else [f"Col_{i+1}" for i in range(len(rows[0]))]
    sep = ["---"] * len(hdr)
    lines = [
        "| " + " | ".join(c.replace("|", "\\|") for c in hdr) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for r in rows:
        padded = r + [""] * (len(hdr) - len(r))
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in padded[: len(hdr)]) + " |")
    return "\n".join(lines)


def _looks_like_two_col_prose(rcells: List[Dict[str, Any]], rwords: List[WordBox]) -> bool:
    """Reject parallel 2-column body prose lines that happen to fall near a table."""
    if len(rcells) != 2:
        return False
    w0, w1 = rcells[0]["word_count"], rcells[1]["word_count"]
    rtxt = " ".join(w.text for w in rwords)
    if w0 >= 5 and w1 >= 5 and not re.search(r"\d", rtxt):
        return True
    return False


def _scan_table_region(
    cand_lines: List[Any],
    anchor_y: float,
    direction: str,
    x_lim0: float,
    x_lim1: float,
) -> Tuple[List[List[Dict[str, Any]]], List[str]]:
    """Scan lines either 'below' or 'above' a caption for contiguous multi-column rows."""
    cand_words: List[WordBox] = []
    for ln2 in cand_lines:
        if ln2.x1 < x_lim0 or ln2.x0 > x_lim1:
            continue
        if direction == "below":
            if ln2.y0 < anchor_y:
                continue
            if ln2.y0 - anchor_y > 320.0 and not cand_words:
                break
        else:
            if ln2.y1 > anchor_y:
                continue
            if anchor_y - ln2.y1 > 320.0:
                continue
        if TAB_CAP_RE.match(ln2.text.strip()) and not TAB_PROSE_VERB_RE.match(ln2.text.strip()):
            if direction == "below":
                break
            continue
        cand_words.extend(ln2.words)

    rows_words = _cluster_rows_from_words(cand_words)
    if direction == "above":
        rows_words = list(reversed(rows_words))

    table_row_cells: List[List[Dict[str, Any]]] = []
    notes: List[str] = []
    started = False
    notes_started = False
    prev_edge = anchor_y

    for rwords in rows_words:
        rcells = _group_row_cells(rwords, gap_thresh=10.0)
        rtxt = " ".join(w.text for w in rwords)
        ry0 = min(w.y0 for w in rwords)
        ry1 = max(w.y1 for w in rwords)
        gap = (ry0 - prev_edge) if direction == "below" else (prev_edge - ry1)

        if not started:
            if gap > 55.0:
                break
            if direction == "below" and TABLE_NOTE_RE.match(rtxt) and len(rcells) == 1:
                # Possible note directly above? No, stop on prose
                break
            if len(rcells) >= 2 and not _looks_like_two_col_prose(rcells, rwords):
                started = True
                table_row_cells.append(rcells)
                prev_edge = ry1 if direction == "below" else ry0
            elif len(rwords) <= 6 and gap < 25.0:
                table_row_cells.append(rcells)
                prev_edge = ry1 if direction == "below" else ry0
        else:
            if gap > 24.0:
                break
            if direction == "below" and TABLE_NOTE_RE.match(rtxt) and len(rcells) == 1:
                notes.append(rtxt)
                notes_started = True
                prev_edge = ry1
                continue
            if notes_started:
                if len(rcells) == 1 and gap <= 6.0 and not re.match(r"^(?:Section|\d+(?:\.\d+)*\s+[A-Z]|Fig)", rtxt, re.I):
                    notes[-1] += " " + rtxt
                    prev_edge = ry1
                    continue
                break
            if _looks_like_two_col_prose(rcells, rwords):
                break
            if len(rcells) == 1 and (
                re.match(r"^(?:Section|\d+(?:\.\d+)*\s+[A-Z]|Fig(?:ure)?\.?\s*\d)", rtxt, re.I)
                or (len(rwords) >= 6 and rtxt.endswith("."))
            ):
                break
            table_row_cells.append(rcells)
            prev_edge = ry1 if direction == "below" else ry0

    if direction == "above":
        table_row_cells.reverse()
    return table_row_cells, notes


def _extract_tables_geometric(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Detect academic tables around Table captions (scanning below, falling back to above)."""
    results: List[Dict[str, Any]] = []
    for p in pages:
        pno = int(p["page"])
        lines = sorted(p["lines"], key=lambda l: (l.y0, l.x0))
        pw = float(p["width"])

        for idx, ln in enumerate(lines):
            t_strip = ln.text.strip()
            if TAB_PROSE_VERB_RE.match(t_strip):
                continue
            m = TAB_CAP_RE.match(t_strip)
            if not m:
                continue
            tab_num = m.group(1)
            caption_lines = [ln]
            k = idx + 1
            while k < len(lines) and 0 <= (lines[k].y0 - caption_lines[-1].y1) <= 9.0 and abs(lines[k].x0 - ln.x0) <= 45.0:
                cells_test = _group_row_cells(lines[k].words, gap_thresh=13.0)
                if len(cells_test) >= 3 or TAB_CAP_RE.match(lines[k].text.strip()):
                    break
                caption_lines.append(lines[k])
                k += 1

            cap_y0 = min(c.y0 for c in caption_lines)
            cap_y1 = max(c.y1 for c in caption_lines)
            cap_text = " ".join(c.text.strip() for c in caption_lines)
            cap_x0 = min(c.x0 for c in caption_lines)
            cap_x1 = max(c.x1 for c in caption_lines)

            is_full_span = (cap_x1 - cap_x0) > 0.45 * pw or (cap_x0 < 0.35 * pw and cap_x1 > 0.65 * pw)
            if is_full_span:
                x_lim0, x_lim1 = 0.0, pw
            elif (cap_x0 + cap_x1) / 2.0 < 0.5 * pw:
                x_lim0, x_lim1 = 0.0, 0.53 * pw
            else:
                x_lim0, x_lim1 = 0.47 * pw, pw

            table_row_cells, notes = _scan_table_region(lines[k:], cap_y1, "below", x_lim0, x_lim1)
            multi_cnt = sum(1 for rc in table_row_cells if len(rc) >= 2)
            if multi_cnt < 2:
                # Try bottom-captioned table layout (scan upward above caption)
                above_cells, above_notes = _scan_table_region(lines[:idx], cap_y0, "above", x_lim0, x_lim1)
                if sum(1 for rc in above_cells if len(rc) >= 2) >= 2:
                    table_row_cells, notes = above_cells, above_notes

            multi_cell_rows = [rc for rc in table_row_cells if len(rc) >= 2]
            if len(multi_cell_rows) < 2:
                continue

            col_intervals = _infer_column_intervals(multi_cell_rows)
            if len(col_intervals) < 2:
                continue
            matrix = _build_matrix_from_rows(table_row_cells, col_intervals)
            headers = matrix[0]
            data_rows = matrix[1:]
            tbbox = [
                round(min(c["x0"] for rc in table_row_cells for c in rc), 2),
                round(min(c["y0"] for rc in table_row_cells for c in rc), 2),
                round(max(c["x1"] for rc in table_row_cells for c in rc), 2),
                round(max(c["y1"] for rc in table_row_cells for c in rc), 2),
            ]
            results.append(
                {
                    "table_id": f"p{pno}_t{len(results)+1}",
                    "table_number": tab_num,
                    "caption": cap_text,
                    "page": pno,
                    "bbox": tbbox,
                    "caption_bbox": [round(cap_x0, 2), round(cap_y0, 2), round(cap_x1, 2), round(cap_y1, 2)],
                    "is_continuation": bool(CONT_RE.search(cap_text)),
                    "num_columns": len(col_intervals),
                    "num_rows": len(data_rows),
                    "headers": headers,
                    "rows": data_rows,
                    "table_footnotes": notes,
                    "markdown": _matrix_to_markdown(headers, data_rows),
                    "extraction_method": "geometric_word_grid",
                }
            )
    return results


def _extract_tables_pdfplumber(pdf_path: Path) -> List[Dict[str, Any]]:
    import pdfplumber  # type: ignore

    out: List[Dict[str, Any]] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            for t in page.find_tables():
                raw = t.extract() or []
                cleaned = [[(c or "").replace("\n", " ").strip() for c in row] for row in raw if any(c for c in row)]
                if len(cleaned) < 2:
                    continue
                bbox = [round(float(x), 2) for x in t.bbox]
                out.append(
                    {
                        "table_id": f"p{pno}_plumber_{len(out)+1}",
                        "table_number": None,
                        "caption": None,
                        "page": pno,
                        "bbox": bbox,
                        "is_continuation": False,
                        "num_columns": len(cleaned[0]),
                        "num_rows": len(cleaned) - 1,
                        "headers": cleaned[0],
                        "rows": cleaned[1:],
                        "table_footnotes": [],
                        "markdown": _matrix_to_markdown(cleaned[0], cleaned[1:]),
                        "extraction_method": "pdfplumber_lines",
                    }
                )
    return out


def _extract_tables_fitz(pdf_path: Path) -> List[Dict[str, Any]]:
    fitz = import_pymupdf()

    out: List[Dict[str, Any]] = []
    doc = fitz.open(str(pdf_path))
    if doc.is_encrypted and not doc.authenticate(""):
        doc.close()
        return out
    for pno in range(len(doc)):
        page = doc[pno]
        if not hasattr(page, "find_tables"):
            break
        rot_mat = page.rotation_matrix if page.rotation % 360 != 0 else None
        for idx, t in enumerate(page.find_tables(), 1):
            raw = t.extract() or []
            cleaned = [[(c or "").replace("\n", " ").strip() for c in row] for row in raw if any(c for c in row)]
            if len(cleaned) < 2:
                continue
            r = fitz.Rect(t.bbox)
            if rot_mat is not None:
                r = r * rot_mat
            bbox = [round(float(r.x0), 2), round(float(r.y0), 2), round(float(r.x1), 2), round(float(r.y1), 2)]
            hdr_obj = getattr(t, "header", None)
            if hdr_obj and getattr(hdr_obj, "external", False) and getattr(hdr_obj, "names", None):
                headers = [str(n or "").strip() for n in hdr_obj.names]
                rows = cleaned
            else:
                headers = cleaned[0]
                rows = cleaned[1:]
            out.append(
                {
                    "table_id": f"p{pno+1}_fitz_{idx}",
                    "table_number": None,
                    "caption": None,
                    "page": pno + 1,
                    "bbox": bbox,
                    "is_continuation": False,
                    "num_columns": len(headers),
                    "num_rows": len(rows),
                    "headers": headers,
                    "rows": rows,
                    "table_footnotes": [],
                    "markdown": _matrix_to_markdown(headers, rows),
                    "extraction_method": "fitz_find_tables",
                }
            )
    doc.close()
    return out


def _boxes_overlap_2d(b1: List[float], b2: List[float]) -> bool:
    ov_x = min(b1[2], b2[2]) - max(b1[0], b2[0])
    ov_y = min(b1[3], b2[3]) - max(b1[1], b2[1])
    if ov_x <= 0 or ov_y <= 0:
        return False
    min_w = max(1.0, min(b1[2] - b1[0], b2[2] - b2[0]))
    min_h = max(1.0, min(b1[3] - b1[1], b2[3] - b2[1]))
    return (ov_x / min_w) >= 0.35 and (ov_y / min_h) >= 0.35


def extract_tables_and_crops(
    pdf_path: Path,
    crops_dir: Optional[Path] = None,
    dpi: int = 220,
    ocr_scanned: bool = False,
    ocr_lang: str = "eng",
    preextracted: Optional[Tuple[List[Dict[str, Any]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    if preextracted is not None:
        pages, backend_meta = preextracted
    else:
        pages, backend_meta = extract_pages_auto(pdf_path)

    geo_tables = _extract_tables_geometric(pages)

    line_tables: List[Dict[str, Any]] = []
    if has_module("pdfplumber"):
        try:
            line_tables = _extract_tables_pdfplumber(pdf_path)
        except Exception:
            line_tables = []
    if not line_tables and has_pymupdf():
        try:
            line_tables = _extract_tables_fitz(pdf_path)
        except Exception:
            line_tables = []

    final_tables: List[Dict[str, Any]] = []
    used_lt = set()
    for gt in geo_tables:
        matched = None
        for idx, lt in enumerate(line_tables):
            if idx in used_lt or lt["page"] != gt["page"]:
                continue
            if _boxes_overlap_2d(lt["bbox"], gt["bbox"]):
                matched = (idx, lt)
                break
        if matched:
            idx, lt = matched
            used_lt.add(idx)
            # Only let line-finder replace geometric grid if it captured at least as many rows (prevents partial boxed headers overwriting 3-line body)
            if lt["num_rows"] >= gt["num_rows"] and lt["num_columns"] >= gt["num_columns"]:
                merged = dict(gt)
                merged["headers"] = lt["headers"]
                merged["rows"] = lt["rows"]
                merged["num_columns"] = lt["num_columns"]
                merged["num_rows"] = lt["num_rows"]
                merged["markdown"] = lt["markdown"]
                merged["extraction_method"] = f"{lt['extraction_method']}+geometric_caption"
                final_tables.append(merged)
            else:
                final_tables.append(gt)
        else:
            final_tables.append(gt)

    for idx, lt in enumerate(line_tables):
        if idx in used_lt:
            continue
        # Reject spurious 1-col boxes and dense heatmap/plot grids (many cols with mostly empty/2-char flipped text)
        if lt["num_columns"] < 2 or lt["num_rows"] < 2:
            continue
        all_cells = [str(c).strip() for c in (lt["headers"] + [cell for r in lt["rows"] for cell in r])]
        non_empty = [c for c in all_cells if c]
        empty_ratio = 1.0 - (len(non_empty) / max(1, len(all_cells)))
        med_cell_len = sorted(len(c) for c in non_empty)[len(non_empty) // 2] if non_empty else 0
        if lt["num_columns"] >= 12 and not lt.get("caption") and (empty_ratio > 0.20 or med_cell_len <= 4):
            continue
        if empty_ratio > 0.65 and not lt.get("caption"):
            continue
        final_tables.append(lt)

    final_tables.sort(key=lambda t: (int(t["page"]), float(t["bbox"][1]), float(t["bbox"][0])))

    # Link cross-page continuation tables (searching previous page tables for matching table_number)
    for i, cur_t in enumerate(final_tables):
        for j in range(i - 1, -1, -1):
            prev_t = final_tables[j]
            if prev_t["page"] < cur_t["page"] - 1:
                break
            if prev_t["page"] == cur_t["page"] - 1 and (
                cur_t.get("is_continuation")
                or (cur_t.get("table_number") and cur_t.get("table_number") == prev_t.get("table_number"))
            ):
                cur_t["continuation_of"] = prev_t["table_id"]
                break

    if crops_dir:
        crops_dir.mkdir(parents=True, exist_ok=True)
        for tbl in final_tables:
            b = list(tbl["bbox"])
            if tbl.get("caption_bbox"):
                cb = tbl["caption_bbox"]
                b = [min(b[0], cb[0]), min(b[1], cb[1]), max(b[2], cb[2]), max(b[3], cb[3])]
            crop_file = crops_dir / f"{tbl['table_id']}.png"
            rendered = render_page_region(pdf_path, int(tbl["page"]), crop_file, bbox=b, dpi=dpi)
            if rendered:
                tbl["crop_path"] = rendered

    # Render and optionally OCR both low-text scanned pages AND garbled/missing-CMap pages
    ocr_pages: List[Dict[str, Any]] = []
    if crops_dir:
        for p in pages:
            pno = int(p["page"])
            ptxt = "\n".join(ln.text for ln in p["lines"])
            health = analyze_text_health(ptxt)
            needs_visual = health["char_count"] < 40 or health["garbled_ratio"] > 0.03 or health["cid_hits"] >= 3 or health["replacement_hits"] >= 3
            if needs_visual:
                reason = "scanned_or_low_text" if health["char_count"] < 40 else "garbled_font_or_cmap"
                pg_png = crops_dir / f"flagged_p{pno}.png"
                rendered = render_page_region(pdf_path, pno, pg_png, bbox=None, dpi=dpi)
                if rendered:
                    entry: Dict[str, Any] = {"page": pno, "reason": reason, "image_path": rendered}
                    if ocr_scanned:
                        entry["ocr"] = run_ocr_on_image(Path(rendered), lang=ocr_lang)
                    ocr_pages.append(entry)

    return {
        "pdf_path": str(pdf_path),
        "backend": backend_meta,
        "table_count": len(final_tables),
        "tables": final_tables,
        "ocr_pages": ocr_pages,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract structured tables and render visual crops/OCR fallback.")
    parser.add_argument("pdf", type=Path, help="Input PDF file")
    parser.add_argument("--out-json", type=Path, required=True, help="Output tables JSON path")
    parser.add_argument("--crops-dir", type=Path, default=None, help="Directory to save cropped table/flagged PNGs")
    parser.add_argument("--dpi", type=int, default=220, help="Rendering DPI for crops")
    parser.add_argument("--ocr-scanned", action="store_true", help="Run OCR on flagged scanned/garbled pages if tesseract is installed")
    parser.add_argument("--ocr-lang", type=str, default="auto", help="Tesseract OCR language (default: auto -> eng+chi_sim if available)")
    args = parser.parse_args()

    res = extract_tables_and_crops(
        args.pdf,
        crops_dir=args.crops_dir,
        dpi=args.dpi,
        ocr_scanned=args.ocr_scanned,
        ocr_lang=args.ocr_lang,
    )
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    import json
    args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    safe_print_json({"status": "ok", "table_count": res["table_count"], "ocr_pages": len(res["ocr_pages"])})


if __name__ == "__main__":
    main()
