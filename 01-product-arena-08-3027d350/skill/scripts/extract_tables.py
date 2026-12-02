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


def _find_spanning_cell_keys(row_cells_list: List[List[Dict[str, Any]]]) -> set[Tuple[int, int]]:
    """Identify cells spanning >=2 atomic columns in other rows so they do not collapse column intervals."""
    spanning: set[Tuple[int, int]] = set()
    for r_idx, rc in enumerate(row_cells_list):
        for c_idx, cell in enumerate(rc):
            cx0, cx1 = cell["x0"], cell["x1"]
            for r2_idx, rc2 in enumerate(row_cells_list):
                if r2_idx == r_idx or len(rc2) < 2:
                    continue
                hits = sum(
                    1
                    for c2 in rc2
                    if (min(cx1, c2["x1"]) - max(cx0, c2["x0"]) > 2.0)
                    or (cx0 - 2.0 <= (c2["x0"] + c2["x1"]) / 2.0 <= cx1 + 2.0)
                )
                if hits >= 2:
                    spanning.add((r_idx, c_idx))
                    break
    return spanning


def _infer_column_intervals(row_cells_list: List[List[Dict[str, Any]]]) -> List[Tuple[float, float]]:
    spanning_keys = _find_spanning_cell_keys(row_cells_list)
    atomic_spans = sorted(
        (c["x0"], c["x1"])
        for r_idx, rc in enumerate(row_cells_list)
        for c_idx, c in enumerate(rc)
        if (r_idx, c_idx) not in spanning_keys
    )
    all_spans = atomic_spans or sorted((c["x0"], c["x1"]) for rc in row_cells_list for c in rc)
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


def _build_matrix_from_rows(
    row_cells_list: List[List[Dict[str, Any]]],
    col_intervals: List[Tuple[float, float]],
) -> Tuple[List[List[str]], List[Dict[str, Any]]]:
    """Place cells into column intervals and record colspan > 1 spanning entries."""
    ncols = len(col_intervals)
    matrix: List[List[str]] = []
    colspan_entries: List[Dict[str, Any]] = []
    for r_idx, rc in enumerate(row_cells_list):
        row_arr = [""] * ncols
        for cell in rc:
            hits = [
                idx
                for idx, (cx0, cx1) in enumerate(col_intervals)
                if (min(cx1, cell["x1"]) - max(cx0, cell["x0"]) > 2.0)
                or (cell["x0"] - 2.0 <= (cx0 + cx1) / 2.0 <= cell["x1"] + 2.0)
            ]
            if not hits:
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
                hits = [best_idx]
            c_start, c_end = hits[0], hits[-1]
            span = c_end - c_start + 1
            row_arr[c_start] = (row_arr[c_start] + " " + cell["text"]).strip()
            if span >= 2:
                colspan_entries.append(
                    {"row": r_idx, "col": c_start, "colspan": span, "rowspan": 1, "text": cell["text"]}
                )
        matrix.append(row_arr)
    return matrix, colspan_entries


_DATA_ROW_RE = re.compile(r"(?:\d+\.\d+|\d+%|\[\d+\]|\b\d+[KkMmBb]\b|\bO\s*\()")


def _looks_like_data_row(row: List[str]) -> bool:
    non_empty = [c.strip() for c in row if c.strip()]
    if not non_empty:
        return False
    if any(_DATA_ROW_RE.search(c) for c in non_empty):
        return True
    pure_num = sum(1 for c in non_empty if re.fullmatch(r"[-+]?\d+(?:,\d{3})*", c))
    return pure_num >= 2


def _reconstruct_merged_headers(
    matrix: List[List[str]],
    colspan_entries: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[str], List[List[str]], List[List[str]], List[Dict[str, Any]]]:
    """Reconstruct multi-row (colspan/rowspan) headers into clean hierarchical leaf headers."""
    if not matrix:
        return [], [], [], []
    ncols = len(matrix[0])
    colspan_map: Dict[Tuple[int, int], int] = {
        (e["row"], e["col"]): int(e["colspan"]) for e in (colspan_entries or [])
    }

    hdr_count = 1
    row0_filled = sum(1 for c in matrix[0] if c.strip())
    has_row0_colspan = any(r == 0 and span >= 2 for (r, _), span in colspan_map.items())
    has_open_hdr = has_row0_colspan or row0_filled < ncols

    max_hdr = min(4, len(matrix) - 1)
    for r in range(1, max_hdr):
        cur = matrix[r]
        if len(matrix) <= 2 and row0_filled == ncols and not has_row0_colspan:
            break
        if _looks_like_data_row(cur):
            break
        cur_filled = sum(1 for c in cur if c.strip())
        if cur_filled == 0:
            break
        is_sparse_wrap = cur_filled <= max(1, ncols // 2) and cur_filled < row0_filled
        has_r_colspan = any(rr == r and span >= 2 for (rr, _), span in colspan_map.items())
        if has_open_hdr or is_sparse_wrap or has_r_colspan:
            hdr_count = r + 1
            if cur_filled < ncols or has_r_colspan:
                has_open_hdr = True
        else:
            break

    header_rows = [list(r) for r in matrix[:hdr_count]]
    data_rows = [list(r) for r in matrix[hdr_count:]]

    merged_cells: List[Dict[str, Any]] = []
    # Propagate colspan superheaders across leaf columns for hierarchical header flattening
    expanded_grid = [[c.strip() for c in r] for r in header_rows]
    is_super_cell: List[List[bool]] = [[False] * ncols for _ in range(hdr_count)]
    for r in range(hdr_count):
        for c in range(ncols):
            span = colspan_map.get((r, c), 1)
            txt = expanded_grid[r][c]
            if span >= 2 and txt:
                merged_cells.append({"row": r, "col": c, "colspan": span, "rowspan": 1, "text": txt, "zone": "header"})
                for cc in range(c, min(ncols, c + span)):
                    expanded_grid[r][cc] = txt
                    is_super_cell[r][cc] = True

    # Detect rowspan cells in header_rows (a non-empty cell followed by empty cells below in the same column)
    if hdr_count > 1:
        for c in range(ncols):
            r = 0
            while r < hdr_count:
                txt = header_rows[r][c].strip()
                if txt and colspan_map.get((r, c), 1) == 1:
                    rs = 1
                    while r + rs < hdr_count and not expanded_grid[r + rs][c]:
                        rs += 1
                    if rs >= 2:
                        merged_cells.append({"row": r, "col": c, "colspan": 1, "rowspan": rs, "text": txt, "zone": "header"})
                    r += rs
                else:
                    r += 1

    # Add body colspan entries (adjusted relative to data_rows)
    for e in (colspan_entries or []):
        if e["row"] >= hdr_count:
            merged_cells.append(
                {
                    "row": e["row"] - hdr_count,
                    "col": e["col"],
                    "colspan": e["colspan"],
                    "rowspan": 1,
                    "text": e["text"],
                    "zone": "body",
                }
            )

    # Flatten hierarchical headers: join distinct parent superheader + child with " / ", same-col wrap with " "
    flat_headers: List[str] = []
    for c in range(ncols):
        parts: List[str] = []
        last_was_super = False
        for r in range(hdr_count):
            val = expanded_grid[r][c]
            if not val:
                continue
            cur_super = is_super_cell[r][c]
            if not parts:
                parts.append(val)
            elif last_was_super and not cur_super:
                parts[-1] = f"{parts[-1]} / {val}"
            elif val != parts[-1]:
                parts.append(val)
            last_was_super = cur_super
        flat_headers.append(" ".join(parts).strip())

    return flat_headers, header_rows, data_rows, merged_cells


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
            matrix, colspan_entries = _build_matrix_from_rows(table_row_cells, col_intervals)
            headers, header_rows, data_rows, merged_cells = _reconstruct_merged_headers(matrix, colspan_entries)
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
                    "header_rows": header_rows,
                    "merged_cells": merged_cells,
                    "rows": data_rows,
                    "table_footnotes": notes,
                    "markdown": _matrix_to_markdown(headers, data_rows),
                    "extraction_method": "geometric_word_grid",
                }
            )
    return results


def _extract_line_table_spans(raw_rows: List[List[Optional[str]]]) -> Tuple[List[List[str]], List[Dict[str, Any]]]:
    """Normalize pdfplumber/fitz raw cell grids and extract colspan entries from None-padded spans."""
    cleaned: List[List[str]] = []
    colspans: List[Dict[str, Any]] = []
    for raw_r in raw_rows:
        if not any(c for c in raw_r):
            continue
        r_idx = len(cleaned)
        row_strs = [(c or "").replace("\n", " ").strip() for c in raw_r]
        c = 0
        while c < len(raw_r):
            if raw_r[c] is not None and row_strs[c]:
                span = 1
                while c + span < len(raw_r) and raw_r[c + span] is None:
                    span += 1
                if span >= 2:
                    colspans.append({"row": r_idx, "col": c, "colspan": span, "rowspan": 1, "text": row_strs[c]})
                c += span
            else:
                c += 1
        cleaned.append(row_strs)
    return cleaned, colspans


def _extract_tables_pdfplumber(pdf_path: Path) -> List[Dict[str, Any]]:
    import pdfplumber  # type: ignore

    out: List[Dict[str, Any]] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            for t in page.find_tables():
                raw = t.extract() or []
                cleaned, colspans = _extract_line_table_spans(raw)
                if len(cleaned) < 2:
                    continue
                headers, header_rows, data_rows, merged_cells = _reconstruct_merged_headers(cleaned, colspans)
                bbox = [round(float(x), 2) for x in t.bbox]
                out.append(
                    {
                        "table_id": f"p{pno}_plumber_{len(out)+1}",
                        "table_number": None,
                        "caption": None,
                        "page": pno,
                        "bbox": bbox,
                        "is_continuation": False,
                        "num_columns": len(headers),
                        "num_rows": len(data_rows),
                        "headers": headers,
                        "header_rows": header_rows,
                        "merged_cells": merged_cells,
                        "rows": data_rows,
                        "table_footnotes": [],
                        "markdown": _matrix_to_markdown(headers, data_rows),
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
            cleaned, colspans = _extract_line_table_spans(raw)
            if len(cleaned) < 2:
                continue
            r = fitz.Rect(t.bbox)
            if rot_mat is not None:
                r = r * rot_mat
            bbox = [round(float(r.x0), 2), round(float(r.y0), 2), round(float(r.x1), 2), round(float(r.y1), 2)]
            hdr_obj = getattr(t, "header", None)
            if hdr_obj and getattr(hdr_obj, "external", False) and getattr(hdr_obj, "names", None):
                headers = [str(n or "").strip() for n in hdr_obj.names]
                header_rows = [headers]
                rows = cleaned
                merged_cells = []
            else:
                headers, header_rows, rows, merged_cells = _reconstruct_merged_headers(cleaned, colspans)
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
                    "header_rows": header_rows,
                    "merged_cells": merged_cells,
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
                merged["header_rows"] = lt.get("header_rows", [lt["headers"]])
                merged["merged_cells"] = lt.get("merged_cells", [])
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
