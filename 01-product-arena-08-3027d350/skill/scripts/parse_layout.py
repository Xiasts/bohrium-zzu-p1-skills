#!/usr/bin/env python3
"""Deterministic layout-aware PDF parser for scientific literature.

Reconstructs reading order via recursive XY-cut with spanning-band splitting,
strips running headers/footers (keeping them indexed), builds multi-level section
hierarchies, classifies structural elements (title, authors, abstract, section
headings, body, captions, equations, footnotes, references), links cross-column
and cross-page continuations (English + CJK), and attaches page + bbox + block_id
provenance to every block.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_backends import (  # noqa: E402
    LineBox,
    analyze_text_health,
    extract_pages_auto,
    is_cjk,
    normalize_text,
    safe_print_json,
)


FIG_CAP_RE = re.compile(r"^(?:Fig(?:ure|\.)?|Scheme|Chart|图)\s*[A-Za-z]?\d+(?:\.\d+)?[a-zA-Z]?\s*(?:[:.\-—–]|$)", re.IGNORECASE)
TAB_CAP_RE = re.compile(r"^(?:Table|TABLE|表)\s*(?:[IVXLCDM]+|[A-Za-z]?\d+(?:\.\d+)?)\s*(?:\([^)]+\))?\s*(?:[:.\-—–]|$)", re.IGNORECASE)
CAPTION_PROSE_VERB_RE = re.compile(r"^(?:Fig(?:ure|\.)?|Table|图|表)\s*[A-Za-z0-9.]+\s+(?:shows?|illustrates?|presents?|summarizes?|compares?|lists?|reports?|demonstrates?|indicates?|depicts?|gives?|displays?)\b", re.IGNORECASE)
PAGE_NUM_RE = re.compile(r"^(?:-?\s*\d{1,4}\s*-?|page\s+\d+(?:\s+of\s+\d+)?|\d+\s*/\s*\d+)$", re.IGNORECASE)
ABSTRACT_RE = re.compile(r"^(?:Abstract|ABSTRACT|摘要|Summary)\b[:.\s—–-]*", re.IGNORECASE)
REFS_HEAD_RE = re.compile(r"^(?:(?:\d+\.?|[IVX]+\.?)\s+)?(?:References|Bibliography|Literature\s+Cited|参考文献)\s*$", re.IGNORECASE)
HEADING_NUM_RE = re.compile(r"^(?:(?:[1-9]\d?(?:\.\d+){1,4})|(?:[1-9]\d?\.)|(?:[IVXLCDM]{1,6}\.)|(?:Appendix\s+[A-Z0-9]+)|(?:[A-Z]\.))\s+[A-Za-z\u4e00-\u9fff]")
FRONT_BANNER_RE = re.compile(
    r"^(?:Preprint|Published\s+(?:as|online)|Under\s+review|arXiv:|DOI:|https?://|Copyright|Proceedings\s+of|Journal\s+of|Accepted\s+(?:at|manuscript)|Vol\.\s*\d+|Provided\s+proper\s+attribution|Permission\s+to|All\s+rights\s+reserved|Open\s+Access|Creative\s+Commons)\b",
    re.IGNORECASE,
)
FOOTNOTE_RE = re.compile(r"^(?:\*+|†|‡|§|\[\d+\]|\d{1,2}\s+[A-Z][a-z]|(?:Corresponding\s+author|Email|E-mail|Preprint|Received|Accepted)\b)")
EQ_NUM_RE = re.compile(r"(?:\(([A-Za-z]?\d{1,3}(?:\.\d+)?)\)|Eq\.?\s*\((\d{1,3})\))\s*$")
YEAR_END_RE = re.compile(r"\((?:19|20)\d{2}[a-z]?\)\s*$")
REF_ITEM_RE = re.compile(r"^(?:\[\d+\]|\d{1,3}\.\s+\S)")


def _digits_masked(text: str) -> str:
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", text.strip()))


def detect_running_headers_footers(pages: List[Dict[str, Any]]) -> Tuple[Dict[int, List[LineBox]], Dict[int, List[LineBox]], Dict[int, List[LineBox]]]:
    """Identify running headers and footers across multi-page documents without losing them."""
    n_pages = len(pages)
    top_sigs: Counter[str] = Counter()
    bot_sigs: Counter[str] = Counter()

    for p in pages:
        h = float(p["height"])
        seen_top = set()
        seen_bot = set()
        for ln in p["lines"]:
            t = ln.text.strip()
            if not t or len(t) > 160:
                continue
            sig = _digits_masked(t)
            if ln.y0 <= 0.10 * h:
                seen_top.add(sig)
            elif ln.y1 >= 0.90 * h:
                seen_bot.add(sig)
        for s in seen_top:
            top_sigs[s] += 1
        for s in seen_bot:
            bot_sigs[s] += 1

    # Use >=2 for 2-6 pages so alternating odd/even running headers are still caught
    min_repeat = 2 if n_pages <= 6 else max(3, int(0.35 * n_pages))
    headers_by_page: Dict[int, List[LineBox]] = {}
    footers_by_page: Dict[int, List[LineBox]] = {}
    body_lines_by_page: Dict[int, List[LineBox]] = {}

    for p in pages:
        pno = int(p["page"])
        h = float(p["height"])
        hdrs: List[LineBox] = []
        ftrs: List[LineBox] = []
        keep: List[LineBox] = []
        for ln in p["lines"]:
            t = ln.text.strip()
            sig = _digits_masked(t)
            in_top = ln.y0 <= 0.095 * h
            in_bot = ln.y1 >= 0.905 * h
            is_pgno = bool(PAGE_NUM_RE.match(t)) and (ln.y0 <= 0.065 * h or ln.y1 >= 0.935 * h)
            if in_top and ((n_pages >= 2 and top_sigs[sig] >= min_repeat) or is_pgno):
                hdrs.append(ln)
            elif in_bot and ((n_pages >= 2 and bot_sigs[sig] >= min_repeat) or is_pgno):
                ftrs.append(ln)
            else:
                keep.append(ln)
        headers_by_page[pno] = hdrs
        footers_by_page[pno] = ftrs
        body_lines_by_page[pno] = keep

    return headers_by_page, footers_by_page, body_lines_by_page


def _split_horizontal_bands(lines: List[LineBox], min_gap: float) -> List[List[LineBox]]:
    if not lines:
        return []
    ordered = sorted(lines, key=lambda l: (l.y0, l.x0))
    bands: List[List[LineBox]] = [[ordered[0]]]
    cur_ymax = ordered[0].y1
    for ln in ordered[1:]:
        if ln.y0 - cur_ymax >= min_gap:
            bands.append([ln])
            cur_ymax = ln.y1
        else:
            bands[-1].append(ln)
            cur_ymax = max(cur_ymax, ln.y1)
    return bands


def _find_vertical_gutters(lines: List[LineBox], page_width: float) -> List[float]:
    """Find strong vertical gutter x-positions separating multi-column text, tolerating tiny stray overlaps."""
    if len(lines) < 4:
        return []
    bx0 = min(l.x0 for l in lines)
    bx1 = max(l.x1 for l in lines)
    bw = bx1 - bx0
    if bw < 0.45 * page_width:
        return []

    min_gutter_w = max(8.0, 0.015 * page_width)
    # Candidate gutters from strict interval projection first; if blocked by 1 stray wide line, retry excluding <=1 widest outlier
    for allow_outliers in (0, 1):
        subset = lines if allow_outliers == 0 else sorted(lines, key=lambda l: l.x1 - l.x0)[:-1]
        if len(subset) < 4:
            continue
        intervals = sorted((l.x0, l.x1) for l in subset)
        merged: List[List[float]] = []
        for s, e in intervals:
            if not merged or s > merged[-1][1]:
                merged.append([s, e])
            else:
                merged[-1][1] = max(merged[-1][1], e)

        gutters: List[float] = []
        for i in range(len(merged) - 1):
            g0, g1 = merged[i][1], merged[i + 1][0]
            if g1 - g0 >= min_gutter_w:
                gx = (g0 + g1) / 2.0
                if bx0 + 0.16 * bw <= gx <= bx1 - 0.16 * bw:
                    left_cnt = sum(1 for l in lines if l.x1 <= gx + 4.0)
                    right_cnt = sum(1 for l in lines if l.x0 >= gx - 4.0)
                    cross_cnt = sum(1 for l in lines if l.x0 < gx - 4.0 and l.x1 > gx + 4.0)
                    if left_cnt >= 2 and right_cnt >= 2 and cross_cnt <= max(allow_outliers, int(0.04 * len(lines))):
                        gutters.append(gx)
        if gutters:
            return gutters
    return []


def _split_around_spanning_lines(lines: List[LineBox], page_width: float) -> List[Tuple[bool, List[LineBox]]]:
    """Split a vertical band wherever spanning blocks cross the center of multi-column text."""
    if len(lines) < 4:
        return [(False, lines)]

    mid = page_width * 0.5
    left_narrow = sum(1 for l in lines if l.x1 < mid + 8 and (l.x1 - l.x0) < 0.52 * page_width)
    right_narrow = sum(1 for l in lines if l.x0 > mid - 8 and (l.x1 - l.x0) < 0.52 * page_width)
    if left_narrow < 2 or right_narrow < 2:
        return [(False, lines)]

    ordered = sorted(lines, key=lambda l: (l.y0, l.x0))
    span_flags: List[bool] = []
    for ln in ordered:
        # Either wide spanning line OR centered block clearly straddling the page midline
        straddles_center = (ln.x0 < mid - 12.0) and (ln.x1 > mid + 12.0)
        wide_span = (ln.x1 - ln.x0) > 0.50 * page_width
        is_centered_narrow = straddles_center and abs(((ln.x0 + ln.x1) / 2.0) - mid) < 0.12 * page_width
        span_flags.append(straddles_center and (wide_span or is_centered_narrow))

    # Propagate span flag to short trailing line immediately following a spanning caption/title line
    for i in range(1, len(ordered)):
        if span_flags[i - 1] and not span_flags[i]:
            dy = ordered[i].y0 - ordered[i - 1].y1
            if 0 <= dy <= 10.0 and ordered[i].x0 >= ordered[i - 1].x0 - 12.0 and ordered[i].x1 <= ordered[i - 1].x1 + 12.0:
                span_flags[i] = True

    groups: List[Tuple[bool, List[LineBox]]] = []
    for ln, is_span in zip(ordered, span_flags):
        if not groups or groups[-1][0] != is_span:
            groups.append((is_span, [ln]))
        else:
            groups[-1][1].append(ln)
    return groups


def _coalesce_same_row_lines(lines: List[LineBox], page_width: float) -> List[LineBox]:
    """Filter vertical side-margin banners and merge split same-baseline fragments (e.g., '1' + 'Introduction', Eq + '(1)')."""
    filtered = [
        ln for ln in lines
        if not ((ln.y1 - ln.y0) > 2.5 * max(1.0, ln.x1 - ln.x0) and (ln.x1 <= 0.09 * page_width or ln.x0 >= 0.91 * page_width) and len(ln.text.strip()) >= 10)
    ]
    if len(filtered) <= 1:
        return filtered
    ordered = sorted(filtered, key=lambda l: (round(l.y0, 1), l.x0))
    merged: List[LineBox] = [ordered[0]]
    for cur in ordered[1:]:
        prev = merged[-1]
        cy_p = (prev.y0 + prev.y1) / 2.0
        cy_c = (cur.y0 + cur.y1) / 2.0
        min_h = max(4.0, min(prev.y1 - prev.y0, cur.y1 - cur.y0))
        same_y = abs(cy_p - cy_c) <= max(4.0, 0.50 * min_h)
        gap = cur.x0 - prev.x1
        pt = prev.text.strip()
        ct = cur.text.strip()
        is_sec_join = bool(re.fullmatch(r"(?:\d+(?:\.\d+)*\.?|[IVXLCDM]{1,5}\.?|[A-Z]\.)", pt)) and 1 <= len(ct) <= 95 and -3.0 <= gap <= 60.0 and abs(prev.avg_size - cur.avg_size) <= 2.5
        is_eq_num = bool(re.fullmatch(r"\(\s*[A-Za-z]?\d+(?:\.\d+)?\s*\)", ct)) and cur.x0 >= 0.65 * page_width and prev.x0 >= 0.14 * page_width and gap >= 4.0 and not CAPTION_PROSE_VERB_RE.match(pt)
        is_tight_span = -3.0 <= gap <= 9.5 and abs(prev.avg_size - cur.avg_size) <= 2.0 and not REFS_HEAD_RE.match(pt)
        if same_y and (is_sec_join or is_eq_num or is_tight_span):
            merged[-1] = LineBox(
                text=normalize_text(pt + " " + ct),
                x0=round(min(prev.x0, cur.x0), 2),
                y0=round(min(prev.y0, cur.y0), 2),
                x1=round(max(prev.x1, cur.x1), 2),
                y1=round(max(prev.y1, cur.y1), 2),
                words=prev.words + cur.words,
                avg_size=round(max(prev.avg_size, cur.avg_size) if is_sec_join else (prev.avg_size + cur.avg_size) / 2.0, 2),
                is_bold=(prev.is_bold or cur.is_bold) if is_sec_join else (prev.is_bold and cur.is_bold),
                is_italic=prev.is_italic and cur.is_italic,
            )
        else:
            merged.append(cur)
    return merged


def order_lines_xy_cut(lines: List[LineBox], page_width: float, median_lh: float, depth: int = 0) -> List[Tuple[int, LineBox]]:
    """Order page lines using recursive XY-cut with spanning-element preservation."""
    if depth == 0:
        lines = _coalesce_same_row_lines(lines, page_width)
    if not lines:
        return []
    if len(lines) == 1 or depth > 6:
        return [(0, ln) for ln in sorted(lines, key=lambda l: (l.y0, l.x0))]

    band_gap = max(12.0, 1.35 * median_lh)
    bands = _split_horizontal_bands(lines, band_gap)
    if len(bands) > 1:
        out: List[Tuple[int, LineBox]] = []
        for b in bands:
            out.extend(order_lines_xy_cut(b, page_width, median_lh, depth + 1))
        return out

    span_groups = _split_around_spanning_lines(lines, page_width)
    if len(span_groups) > 1:
        out = []
        for is_span, grp in span_groups:
            if is_span:
                for ln in sorted(grp, key=lambda l: (l.y0, l.x0)):
                    out.append((0, ln))
            else:
                out.extend(order_lines_xy_cut(grp, page_width, median_lh, depth + 1))
        return out

    gutters = _find_vertical_gutters(lines, page_width)
    if gutters:
        bounds = [-1e9] + gutters + [1e9]
        out = []
        for col_idx in range(len(bounds) - 1):
            c_left, c_right = bounds[col_idx], bounds[col_idx + 1]
            col_lines = [l for l in lines if c_left <= ((l.x0 + l.x1) / 2.0) < c_right]
            if not col_lines:
                continue
            sub_ordered = order_lines_xy_cut(col_lines, page_width, median_lh, depth + 1)
            for _, ln in sub_ordered:
                out.append((col_idx + 1, ln))
        return out

    return [(0, ln) for ln in sorted(lines, key=lambda l: (l.y0, l.x0))]


def join_lines_smart(lines: List[LineBox]) -> Tuple[str, bool]:
    """Merge lines within a paragraph, repairing line-end hyphenation cleanly."""
    if not lines:
        return "", False
    repaired_hyphen = False
    acc = lines[0].text.strip()
    for ln in lines[1:]:
        nxt = ln.text.strip()
        if not nxt:
            continue
        if acc.endswith("-") and len(acc) >= 2 and acc[-2].isalpha() and nxt[0].islower():
            acc = acc[:-1] + nxt
            repaired_hyphen = True
        elif acc and is_cjk(acc[-1]) and is_cjk(nxt[0]):
            acc += nxt
        else:
            acc += " " + nxt
    return normalize_text(acc), repaired_hyphen


def _is_special_start(text: str) -> bool:
    t = text.strip()
    if CAPTION_PROSE_VERB_RE.match(t):
        return False
    return bool(
        FIG_CAP_RE.match(t)
        or TAB_CAP_RE.match(t)
        or ABSTRACT_RE.match(t)
        or REFS_HEAD_RE.match(t)
        or HEADING_NUM_RE.match(t)
        or REF_ITEM_RE.match(t)
        or FOOTNOTE_RE.match(t)
    )


def _is_display_equation_line(text: str) -> bool:
    t = text.strip()
    has_math_op = bool(re.search(r"[=≈≤≥≠∑∫∂∇]", t))
    if not has_math_op or len(t) > 180:
        return False
    return bool(EQ_NUM_RE.search(t) and not YEAR_END_RE.search(t))


def group_column_paragraphs(
    ordered_lines: List[Tuple[int, LineBox]],
    page_width: float,
    median_lh: float,
    median_body_size: float,
) -> List[Tuple[int, List[LineBox]]]:
    """Group ordered lines into coherent paragraph/structural blocks."""
    if not ordered_lines:
        return []

    # Estimate column bounds only for actual split columns (>0) to avoid mixing full-width & narrow col0
    col_bounds: Dict[int, Tuple[float, float]] = {}
    for col, ln in ordered_lines:
        if col == 0:
            continue
        if col not in col_bounds:
            col_bounds[col] = (ln.x0, ln.x1)
        else:
            x0, x1 = col_bounds[col]
            col_bounds[col] = (min(x0, ln.x0), max(x1, ln.x1))

    # Use 25th percentile of tight gaps so sparse pages with wide paragraph breaks don't inflate threshold
    pos_gaps = sorted(
        ordered_lines[i][1].y0 - ordered_lines[i - 1][1].y1
        for i in range(1, len(ordered_lines))
        if ordered_lines[i][0] == ordered_lines[i - 1][0] and 0 <= (ordered_lines[i][1].y0 - ordered_lines[i - 1][1].y1) <= 2.2 * median_lh
    )
    base_vgap = pos_gaps[len(pos_gaps) // 4] if pos_gaps else 4.0
    para_vgap_thresh = max(7.5, min(14.5, max(base_vgap * 1.75, median_lh * 0.85)))

    blocks: List[Tuple[int, List[LineBox]]] = []
    cur_col, first_ln = ordered_lines[0]
    cur_group: List[LineBox] = [first_ln]

    for col, ln in ordered_lines[1:]:
        prev = cur_group[-1]
        vgap = ln.y0 - prev.y1
        c_left, c_right = col_bounds.get(col, (min(prev.x0, ln.x0), max(prev.x1, ln.x1)))
        col_w = max(40.0, c_right - c_left)
        prev_w = prev.x1 - prev.x0
        prev_txt = prev.text.strip()
        cur_txt = ln.text.strip()

        new_block = False
        if col != cur_col:
            new_block = True
        elif vgap > para_vgap_thresh or vgap < -0.5 * median_lh:
            new_block = True
        elif _is_display_equation_line(cur_txt) or _is_display_equation_line(prev_txt):
            new_block = True
        elif _is_special_start(cur_txt) or (
            len(cur_group) == 1
            and (
                HEADING_NUM_RE.match(prev_txt)
                or REFS_HEAD_RE.match(prev_txt)
                or (ABSTRACT_RE.match(prev_txt) and len(prev_txt.split()) <= 2)
            )
        ):
            new_block = True
        elif abs(ln.avg_size - prev.avg_size) > 1.4 and max(ln.avg_size, prev.avg_size) > median_body_size * 1.15:
            new_block = True
        elif col > 0 and (ln.x0 - c_left) >= max(8.0, 0.014 * page_width) and (prev.x0 - c_left) < 0.010 * page_width:
            new_block = True
        elif prev_w < 0.72 * col_w and prev_txt.endswith((".", "!", "?", ":", "。", "！", "？")):
            new_block = True

        if new_block:
            blocks.append((cur_col, cur_group))
            cur_col = col
            cur_group = [ln]
        else:
            cur_group.append(ln)

    if cur_group:
        blocks.append((cur_col, cur_group))
    return blocks


def _heading_level(text: str) -> int:
    t = text.strip()
    m = re.match(r"^(\d+(?:\.\d+)*)\b", t)
    if m:
        return len(m.group(1).split("."))
    return 1


def classify_block(
    lines: List[LineBox],
    text: str,
    page_num: int,
    block_idx_on_page: int,
    seen_title: bool,
    page_width: float,
    page_height: float,
    median_body_size: float,
    in_references: bool,
    in_front_matter: bool = False,
) -> str:
    t = text.strip()
    avg_sz = sum(l.avg_size for l in lines) / max(1, len(lines))
    y0 = min(l.y0 for l in lines)
    x0 = min(l.x0 for l in lines)
    x1 = max(l.x1 for l in lines)
    is_bold = sum(1 for l in lines if l.is_bold) > len(lines) / 2.0

    if REFS_HEAD_RE.match(t):
        return "section_heading"
    if page_num == 1 and not seen_title and block_idx_on_page <= 5 and not FRONT_BANNER_RE.match(t) and not ABSTRACT_RE.match(t) and not HEADING_NUM_RE.match(t):
        if (avg_sz >= median_body_size * 1.20 or (is_bold and avg_sz >= median_body_size * 1.05 and len(t.split()) >= 2)) and len(lines) <= 4 and y0 < 0.42 * page_height and len(t) <= 220:
            return "title"
    if page_num == 1 and seen_title and in_front_matter and y0 < 0.46 * page_height and not ABSTRACT_RE.match(t) and len(t) < 600:
        if "@" in t or re.search(r"\b(?:University|Institute|Department|Lab|College|School|Center|Centre|大学|学院|研究所)\b", t, re.I) or (
            not HEADING_NUM_RE.match(t) and avg_sz <= median_body_size * 1.15
        ):
            return "authors_affiliations"
    if page_num == 1 and FRONT_BANNER_RE.match(t) and y0 < 0.25 * page_height:
        return "footnote"
    if ABSTRACT_RE.match(t):
        return "abstract"
    if not CAPTION_PROSE_VERB_RE.match(t):
        if FIG_CAP_RE.match(t):
            return "figure_caption"
        if TAB_CAP_RE.match(t):
            return "table_caption"
    if y0 >= 0.72 * page_height and FOOTNOTE_RE.match(t) and (avg_sz <= median_body_size * 0.96 or len(t) < 320):
        return "footnote"

    # Equation check: reject trailing publication years like (2024)
    has_math_op = bool(re.search(r"[=≈≤≥≠∑∫∂∇]", t))
    if len(lines) <= 3 and len(t) <= 220 and has_math_op:
        if (EQ_NUM_RE.search(t) and not YEAR_END_RE.search(t)) or (len(lines) == 1 and x0 > 0.14 * page_width and len(t.split()) <= 14):
            return "equation"

    word_cnt = len(t.split())
    is_bracket_ref = bool(re.match(r"^\[\d+\]\s*", t))
    is_page1_front = (page_num == 1 and not seen_title and y0 < 0.45 * page_height)
    no_space = re.sub(r"\s+", "", t)
    alpha_cjk = len(re.findall(r"[A-Za-z\u4e00-\u9fff]", no_space))
    has_meaningful_alpha = alpha_cjk >= max(3, int(0.45 * max(1, len(no_space))))
    if len(lines) <= 2 and word_cnt <= 14 and has_meaningful_alpha and not re.search(r"(?:10\^\{|·\s*10\^)", t) and not t.endswith((".", "。", ";", ",", ":", "：")) and not is_bracket_ref and not (in_references and REF_ITEM_RE.match(t)) and not FRONT_BANNER_RE.match(t):
        if HEADING_NUM_RE.match(t) and (is_bold or avg_sz >= median_body_size * 1.02 or word_cnt <= 9):
            return "section_heading"
        if not is_page1_front and (avg_sz >= median_body_size * 1.14 or (is_bold and word_cnt <= 8 and re.match(r"^[A-Z\u4e00-\u9fff]", t))) and (x1 - x0) < 0.85 * page_width:
            if not re.match(r"^(?:Note|Source|Keywords?|Index Terms|Equal contribution|Best|Table|Fig)\b", t, re.I) and not re.search(r"\b(?:University|Institute|Google|Microsoft|Meta)\b", t):
                return "section_heading"

    if in_references:
        if REF_ITEM_RE.match(t) or len(t) >= 25:
            return "reference_entry"

    return "body_paragraph"


def parse_document(
    pdf_path: Path,
    preextracted: Optional[Tuple[List[Dict[str, Any]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    if preextracted is not None:
        pages, backend_meta = preextracted
    else:
        pages, backend_meta = extract_pages_auto(pdf_path)

    headers_map, footers_map, body_map = detect_running_headers_footers(pages)

    all_sizes: List[float] = []
    all_lhs: List[float] = []
    for p in pages:
        for ln in body_map[int(p["page"])]:
            if ln.avg_size > 0:
                all_sizes.append(ln.avg_size)
            lh = ln.y1 - ln.y0
            if 3.0 <= lh <= 40.0:
                all_lhs.append(lh)
    median_body_size = statistics.median(all_sizes) if all_sizes else 10.0
    median_lh = statistics.median(all_lhs) if all_lhs else 12.0

    blocks_out: List[Dict[str, Any]] = []
    headers_footers_out: List[Dict[str, Any]] = []
    figures_out: List[Dict[str, Any]] = []
    tables_captions_out: List[Dict[str, Any]] = []
    equations_out: List[Dict[str, Any]] = []
    footnotes_out: List[Dict[str, Any]] = []
    references_out: List[Dict[str, Any]] = []
    sections_tree: List[Dict[str, Any]] = []

    current_section = "Front Matter"
    in_references = False
    seen_title = False
    global_order = 0
    level_stack: List[Tuple[int, str]] = []  # (level, block_id)

    for p in pages:
        pno = int(p["page"])
        pw, ph = float(p["width"]), float(p["height"])

        for kind, lst in (("header", headers_map[pno]), ("footer", footers_map[pno])):
            for ln in lst:
                headers_footers_out.append(
                    {
                        "page": pno,
                        "kind": kind,
                        "bbox": [ln.x0, ln.y0, ln.x1, ln.y1],
                        "text": ln.text,
                    }
                )

        ordered_lines = order_lines_xy_cut(body_map[pno], pw, median_lh)
        grouped = group_column_paragraphs(ordered_lines, pw, median_lh, median_body_size)

        for b_idx, (col_idx, grp) in enumerate(grouped):
            text, repaired_hyphen = join_lines_smart(grp)
            if not text.strip():
                continue
            bx0 = round(min(l.x0 for l in grp), 2)
            by0 = round(min(l.y0 for l in grp), 2)
            bx1 = round(max(l.x1 for l in grp), 2)
            by1 = round(max(l.y1 for l in grp), 2)
            bbox = [bx0, by0, bx1, by1]

            btype = classify_block(grp, text, pno, b_idx, seen_title, pw, ph, median_body_size, in_references, in_front_matter=(current_section == "Front Matter"))
            if btype == "title":
                seen_title = True

            block_id = f"p{pno}_b{b_idx:03d}"
            if btype == "section_heading":
                current_section = text
                in_references = bool(REFS_HEAD_RE.match(text))
                lvl = _heading_level(text)
                while level_stack and level_stack[-1][0] >= lvl:
                    level_stack.pop()
                parent_id = level_stack[-1][1] if level_stack else None
                level_stack.append((lvl, block_id))
                sections_tree.append(
                    {
                        "heading": text,
                        "level": lvl,
                        "parent_block_id": parent_id,
                        "page": pno,
                        "bbox": bbox,
                        "block_id": block_id,
                    }
                )
            elif btype == "abstract":
                current_section = "Abstract"

            global_order += 1
            health = analyze_text_health(text)
            blk_obj: Dict[str, Any] = {
                "block_id": block_id,
                "reading_order": global_order,
                "page": pno,
                "column": col_idx,
                "bbox": bbox,
                "type": btype,
                "section": current_section,
                "text": text,
                "line_count": len(grp),
                "avg_font_size": round(sum(l.avg_size for l in grp) / len(grp), 2),
                "hyphenation_repaired": repaired_hyphen,
                "garbled_ratio": health["garbled_ratio"],
            }
            blocks_out.append(blk_obj)

            if btype == "figure_caption":
                figures_out.append({"block_id": block_id, "page": pno, "bbox": bbox, "caption": text})
            elif btype == "table_caption":
                tables_captions_out.append({"block_id": block_id, "page": pno, "bbox": bbox, "caption": text})
            elif btype == "equation":
                m = EQ_NUM_RE.search(text) if not YEAR_END_RE.search(text) else None
                eq_num = (m.group(1) or m.group(2)) if m else None
                equations_out.append({"block_id": block_id, "page": pno, "bbox": bbox, "equation_number": eq_num, "text": text})
            elif btype == "footnote":
                footnotes_out.append({"block_id": block_id, "page": pno, "bbox": bbox, "text": text})
            elif btype == "reference_entry":
                references_out.append({"block_id": block_id, "page": pno, "bbox": bbox, "text": text})

    # Link cross-column and cross-page sentence continuations (English lowercase + CJK) with same-section guard
    body_indices = [i for i, b in enumerate(blocks_out) if b["type"] == "body_paragraph"]
    continuations: List[Dict[str, str]] = []
    for pos in range(len(body_indices) - 1):
        i1, i2 = body_indices[pos], body_indices[pos + 1]
        b1, b2 = blocks_out[i1], blocks_out[i2]
        if (b1["page"], b1["column"]) == (b2["page"], b2["column"]):
            continue
        if b1["section"] != b2["section"]:
            continue
        t1, t2 = b1["text"].rstrip(), b2["text"].lstrip()
        if not t1 or not t2:
            continue
        ends_open = not t1.endswith((".", "!", "?", ":", "。", "！", "？"))
        starts_cont = t2[0].islower() or t2[0] in "(,[" or (is_cjk(t1[-1]) and is_cjk(t2[0]))
        if ends_open and starts_cont:
            b1["continues_to"] = b2["block_id"]
            b2["continued_from"] = b1["block_id"]
            continuations.append({"from": b1["block_id"], "to": b2["block_id"]})

    title_blocks = [b["text"] for b in blocks_out if b["type"] == "title"]
    author_blocks = [b["text"] for b in blocks_out if b["type"] == "authors_affiliations"]
    abstract_blocks = [b["text"] for b in blocks_out if b["type"] == "abstract"]

    return {
        "pdf_path": str(pdf_path),
        "backend": backend_meta,
        "total_pages": len(pages),
        "statistics": {
            "total_blocks": len(blocks_out),
            "body_paragraphs": len(body_indices),
            "sections": len(sections_tree),
            "figure_captions": len(figures_out),
            "table_captions": len(tables_captions_out),
            "equations": len(equations_out),
            "footnotes": len(footnotes_out),
            "references": len(references_out),
            "headers_footers_stripped": len(headers_footers_out),
            "cross_column_or_page_continuations": len(continuations),
        },
        "metadata_extracted": {
            "title": " ".join(title_blocks) if title_blocks else None,
            "authors_affiliations": author_blocks,
            "abstract": "\n".join(abstract_blocks) if abstract_blocks else None,
        },
        "sections": sections_tree,
        "blocks": blocks_out,
        "figure_captions": figures_out,
        "table_captions": tables_captions_out,
        "equations": equations_out,
        "footnotes": footnotes_out,
        "references": references_out,
        "headers_footers": headers_footers_out,
        "continuations": continuations,
    }


def render_document_summary_markdown(doc: Dict[str, Any], tables: Optional[List[Dict[str, Any]]] = None) -> str:
    """Compact high-density outline (usually < 8 KB) so LLM agents can navigate long papers cleanly."""
    meta = doc.get("metadata_extracted", {})
    st = doc.get("statistics", {})
    lines = [
        f"# Document Summary: {Path(doc['pdf_path']).name}",
        f"- **Title**: {meta.get('title') or 'unreported'}",
        f"- **Backend**: `{doc.get('backend', {}).get('backend', 'unknown')}` | **Pages**: {doc['total_pages']} | **Blocks**: {st.get('total_blocks', 0)} | **Tables**: {len(tables or [])} | **Equations**: {st.get('equations', 0)}",
        "",
    ]
    if meta.get("abstract"):
        lines.extend(["## Abstract", str(meta["abstract"])[:1500], ""])
    secs = doc.get("sections", [])
    if secs:
        lines.append("## Section Outline")
        for s in secs[:60]:
            indent = "  " * max(0, int(s.get("level", 1)) - 1)
            lines.append(f"{indent}- [p.{s['page']} | {s['block_id']}] {s['heading']}")
        lines.append("")
    eqs = doc.get("equations", [])
    if eqs:
        lines.append("## Equations")
        for eq in eqs[:30]:
            lines.append(f"- [p.{eq['page']} | {eq['block_id']} | Eq.{eq.get('equation_number') or '-'}] `{eq['text'][:160]}`")
        lines.append("")
    if tables:
        lines.append("## Tables")
        for t in tables[:25]:
            lines.append(f"- [{t['table_id']} | p.{t['page']} | {t['num_columns']}x{t['num_rows']}] {t.get('caption') or '(no caption)'}")
        lines.append("")
    return "\n".join(lines)


def render_reading_order_markdown(doc: Dict[str, Any]) -> str:
    lines: List[str] = [
        f"# Parsed Document: {Path(doc['pdf_path']).name}",
        f"- Backend: `{doc.get('backend', {}).get('backend', 'unknown')}` | Total pages: {doc['total_pages']}",
        "",
    ]
    for b in doc["blocks"]:
        tag = f"[p.{b['page']} | col{b['column']} | {b['block_id']} | {b['type']}]"
        if b["type"] == "title":
            lines.append(f"# {b['text']}  \n`{tag}`\n")
        elif b["type"] == "section_heading":
            lines.append(f"## {b['text']}  \n`{tag}`\n")
        else:
            cont = f" _(continues -> {b['continues_to']})_" if "continues_to" in b else ""
            lines.append(f"{tag}{cont}\n{b['text']}\n")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Layout-aware reading-order PDF parser with page/bbox provenance.")
    parser.add_argument("pdf", type=Path, help="Input PDF path")
    parser.add_argument("--out-json", type=Path, required=True, help="Output structured JSON path")
    parser.add_argument("--out-md", type=Path, default=None, help="Optional tagged reading-order Markdown path")
    args = parser.parse_args()

    doc = parse_document(args.pdf)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out_md:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(render_reading_order_markdown(doc), encoding="utf-8")
    safe_print_json({"status": "ok", "out_json": str(args.out_json), "statistics": doc["statistics"]})


if __name__ == "__main__":
    main()
