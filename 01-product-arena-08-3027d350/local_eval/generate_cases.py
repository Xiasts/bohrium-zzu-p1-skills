#!/usr/bin/env python3
"""Generate 3 realistic simulated cases (/input/case.json, task.md, PDF, ground_truth.json)
using pure Python + Pillow (no reportlab required).

Cases cover:
1. sim-case-01: Two-column scientific paper with full-width title/authors/abstract,
   spanning mid-page Figure caption, running headers/footers, hyphenated line wrap,
   cross-column & cross-page sentence continuation, footnote, equation (1), references.
2. sim-case-02: Three-line academic table + cross-page continuation table with footnotes.
3. sim-case-03: Degraded PDF mixing a text page with garbled replacement characters and
   an image-only scanned page (zero text layer, embedded raster PNG/JPEG stream).
"""

from __future__ import annotations

import json
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw


def _pdf_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class SimplePdfBuilder:
    """Minimal valid PDF 1.4 writer supporting Helvetica, Helvetica-Bold, Times-Roman, and raster images."""

    def __init__(self, width: float = 612.0, height: float = 792.0) -> None:
        self.width = width
        self.height = height
        self.pages_ops: List[List[str]] = []
        self.page_rotations: List[int] = []
        self.images: List[Tuple[int, int, bytes]] = []  # (w, h, rgb_zlib_bytes)

    def new_page(self, rotation: int = 0) -> int:
        self.pages_ops.append([])
        self.page_rotations.append(rotation)
        return len(self.pages_ops) - 1

    def add_text(self, page_idx: int, x: float, y_top: float, text: str, font: str = "F1", size: float = 10.0) -> None:
        """Place text using top-down y coordinates (converted to PDF bottom-up y)."""
        y_pdf = self.height - y_top - size * 0.8
        op = f"BT /{font} {size:.2f} Tf {x:.2f} {y_pdf:.2f} Td ({_pdf_escape(text)}) Tj ET"
        self.pages_ops[page_idx].append(op)

    def add_line(self, page_idx: int, x0: float, y0_top: float, x1: float, y1_top: float, lw: float = 0.75) -> None:
        y0_pdf = self.height - y0_top
        y1_pdf = self.height - y1_top
        self.pages_ops[page_idx].append(f"{lw:.2f} w {x0:.2f} {y0_pdf:.2f} m {x1:.2f} {y1_pdf:.2f} l S")

    def add_rgb_image(self, page_idx: int, img: Image.Image, x: float, y_top: float, w_pt: float, h_pt: float) -> None:
        rgb = img.convert("RGB")
        raw = zlib.compress(rgb.tobytes())
        img_id = len(self.images) + 1
        self.images.append((rgb.width, rgb.height, raw))
        y_pdf = self.height - y_top - h_pt
        self.pages_ops[page_idx].append(f"q {w_pt:.2f} 0 0 {h_pt:.2f} {x:.2f} {y_pdf:.2f} cm /Im{img_id} Do Q")

    def write(self, out_path: Path) -> None:
        objects: List[bytes] = []

        def add_obj(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        # Reserve catalog (1) and pages (2)
        add_obj(b"")  # 1
        add_obj(b"")  # 2

        # Fonts: F1=Helvetica, F2=Helvetica-Bold, F3=Times-Roman
        f1 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        f3 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>")

        img_obj_ids: List[int] = []
        for iw, ih, raw in self.images:
            hdr = f"<< /Type /XObject /Subtype /Image /Width {iw} /Height {ih} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length {len(raw)} >>\nstream\n".encode("ascii")
            img_obj_ids.append(add_obj(hdr + raw + b"\nendstream"))

        xobj_dict = ""
        if img_obj_ids:
            entries = " ".join(f"/Im{i+1} {oid} 0 R" for i, oid in enumerate(img_obj_ids))
            xobj_dict = f" /XObject << {entries} >>"

        res_id = add_obj(
            f"<< /Font << /F1 {f1} 0 R /F2 {f2} 0 R /F3 {f3} 0 R >>{xobj_dict} >>".encode("ascii")
        )

        page_ids: List[int] = []
        for idx_p, ops in enumerate(self.pages_ops):
            stream_data = ("\n".join(ops) + "\n").encode("cp1252", errors="replace")
            content_id = add_obj(
                f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii") + stream_data + b"endstream"
            )
            rot = self.page_rotations[idx_p]
            rot_entry = f" /Rotate {rot}" if rot else ""
            pid = add_obj(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.width:.1f} {self.height:.1f}]{rot_entry} /Resources {res_id} 0 R /Contents {content_id} 0 R >>".encode("ascii")
            )
            page_ids.append(pid)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objects[1] = f"<< /Type /Pages /Kids [ {kids} ] /Count {len(page_ids)} >>".encode("ascii")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: List[int] = [0]
        for idx, body in enumerate(objects, 1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(body)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(bytes(out))


def build_case_01(base_dir: Path) -> None:
    case_dir = base_dir / "sim_case_01"
    pdf_path = case_dir / "input" / "paper_two_col.pdf"
    b = SimplePdfBuilder()

    # Page 1
    p1 = b.new_page()
    b.add_text(p1, 54, 28, "Journal of Layout Parsing Benchmarks, Vol. 12 (2026)", "F1", 8.5)
    b.add_text(p1, 520, 28, "Page 1", "F1", 8.5)
    b.add_text(p1, 54, 46, "Preprint: Submitted to ZZU Arena Track 2026", "F1", 9.0)
    b.add_text(p1, 54, 66, "Layout-Aware Reading Order Reconstruction for Scientific Papers", "F2", 16.0)
    b.add_text(p1, 54, 94, "Alice Zhang1, Bob Li2 — 1School of Computer Science, ZZU; 2AI Lab", "F1", 10.0)
    b.add_text(p1, 54, 120, "Abstract: Scientific PDFs frequently place multi-column text alongside full-width banners and", "F1", 10.0)
    b.add_text(p1, 54, 134, "running headers. Naive text dumpers interleave left and right columns, breaking semantic coherence.", "F1", 10.0)
    b.add_line(p1, 54, 152, 558, 152, 0.7)

    # Left column Page 1 (x=54..288)
    left_p1 = [
        ("1. Introduction", "F2", 12.0, 170),
        ("Modern literature pipelines require accurate", "F1", 10.0, 192),
        ("extraction of multi-column prose without inter-", "F1", 10.0, 206),
        ("leaving lines across column gutters.", "F1", 10.0, 220),
        ("In particular, left-column sentences often wrap", "F1", 10.0, 244),
        ("directly into the top of the right column on the", "F1", 10.0, 258),
    ]
    for txt, font, sz, y in left_p1:
        b.add_text(p1, 54, y, txt, font, sz)

    # Footnote at bottom left of page 1
    b.add_line(p1, 54, 686, 200, 686, 0.5)
    b.add_text(p1, 54, 694, "* Corresponding author: alice.zhang@zzu.edu.cn", "F1", 8.0)

    # Right column Page 1 (x=324..558) - includes subsection 2.1, false-eq year trap, and open cross-page sentence
    right_p1 = [
        ("same page before continuing across pages.", "F1", 10.0, 192),
        ("2. Mathematical Formulation", "F2", 12.0, 224),
        ("2.1 Loss Decomposition", "F2", 11.0, 246),
        ("We define the reading-order loss over blocks:", "F1", 10.0, 266),
        ("L_order = alpha * D_col + beta * D_gap   (1)", "F3", 10.5, 290),
        ("Here alpha = 0.75 and beta = 0.25 balance", "F1", 10.0, 316),
        ("column fidelity against cross-page flow (2024).", "F1", 10.0, 330),
        ("Furthermore, cross-page paragraphs begin here and", "F1", 10.0, 354),
    ]
    for txt, font, sz, y in right_p1:
        b.add_text(p1, 324, y, txt, font, sz)
    b.add_text(p1, 54, 750, "Copyright 2026 ZZU Demo Press", "F1", 8.0)

    # Page 2: Cross-page continuation first -> Section 3 -> Middle spanning Figure caption -> Bottom 2-col -> References
    p2 = b.new_page()
    b.add_text(p2, 54, 28, "Journal of Layout Parsing Benchmarks, Vol. 12 (2026)", "F1", 8.5)
    b.add_text(p2, 520, 28, "Page 2", "F1", 8.5)
    b.add_text(p2, 54, 72, "continue seamlessly onto the top of page two.", "F1", 10.0)
    b.add_text(p2, 54, 98, "3. Experimental Protocol", "F2", 12.0)
    b.add_text(p2, 54, 120, "Figure 1 illustrates our layout benchmark.", "F1", 10.0)
    b.add_text(p2, 324, 98, "Right top block verifies zero column mixing", "F1", 10.0)
    b.add_text(p2, 324, 112, "above the spanning figure boundary.", "F1", 10.0)

    # Spanning figure box + caption across full width
    b.add_line(p2, 54, 145, 558, 145, 0.8)
    b.add_line(p2, 54, 215, 558, 215, 0.8)
    b.add_text(p2, 54, 224, "Figure 1: Spanning workflow diagram comparing raw column interleaving versus XY-cut ordering across pages.", "F2", 9.5)

    # Bottom 2-col below figure
    b.add_text(p2, 54, 260, "4. Conclusion", "F2", 12.0)
    b.add_text(p2, 54, 282, "XY-cut preserves exact column boundaries and", "F1", 10.0)
    b.add_text(p2, 54, 296, "isolates spanning figures from prose.", "F1", 10.0)

    b.add_text(p2, 324, 260, "References", "F2", 12.0)
    b.add_text(p2, 324, 282, "[1] Smith et al. Layout Analysis. 2024.", "F1", 9.5)
    b.add_text(p2, 324, 298, "[2] Wang et al. Academic PDF Benchmark. 2025.", "F1", 9.5)
    b.add_text(p2, 54, 750, "Copyright 2026 ZZU Demo Press", "F1", 8.0)

    # Page 3 (needed so running header/footer repeats >= 3 times!)
    p3 = b.new_page()
    b.add_text(p3, 54, 28, "Journal of Layout Parsing Benchmarks, Vol. 12 (2026)", "F1", 8.5)
    b.add_text(p3, 520, 28, "Page 3", "F1", 8.5)
    b.add_text(p3, 54, 72, "Appendix A: Additional Notes", "F2", 12.0)
    b.add_text(p3, 54, 94, "No external pre-extracted layer is provided at evaluation time.", "F1", 10.0)
    b.add_text(p3, 54, 750, "Copyright 2026 ZZU Demo Press", "F1", 8.0)

    b.write(pdf_path)

    case_json = {
        "case_id": "sim-case-01",
        "pdf_path": str(pdf_path),
        "output_contract": {
            "required_fields": [
                "case_id",
                "status",
                "title",
                "sections",
                "reading_order_sequence",
                "equations",
                "figure_captions",
                "footnotes",
                "references",
                "qa_answers",
                "evidence",
                "uncertainty",
                "change_log",
            ]
        },
    }
    (case_dir / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (case_dir / "input" / "task.md").write_text(
        "Parse the attached two-column PDF in strict reading order, strip repeated headers/footers, "
        "extract title, sections, equation (1), Figure 1 caption, footnote, references, and verify "
        "what alpha and beta equal in Eq. (1). Report page and block provenance.",
        encoding="utf-8",
    )
    gt = {
        "ordered_markers": [
            "Layout-Aware Reading Order Reconstruction for Scientific Papers",
            "1. Introduction",
            "interleaving",  # de-hyphenated!
            "In particular, left-column sentences often wrap",
            "same page before continuing across pages.",
            "2. Mathematical Formulation",
            "2.1 Loss Decomposition",
            "L_order = alpha * D_col + beta * D_gap",
            "Furthermore, cross-page paragraphs begin here and",
            "continue seamlessly onto the top of page two.",
            "3. Experimental Protocol",
            "Figure 1 illustrates our layout benchmark.",
            "Right top block verifies zero column mixing",
            "Figure 1: Spanning workflow diagram",
            "4. Conclusion",
            "References",
            "[1] Smith et al.",
            "Appendix A: Additional Notes",
        ],
        "stripped_headers_footers": [
            "Journal of Layout Parsing Benchmarks, Vol. 12 (2026)",
            "Copyright 2026 ZZU Demo Press",
        ],
        "equation_1": "alpha = 0.75, beta = 0.25",
    }
    (case_dir / "ground_truth.json").write_text(json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")


def build_case_02(base_dir: Path) -> None:
    case_dir = base_dir / "sim_case_02"
    pdf_path = case_dir / "input" / "paper_tables.pdf"
    b = SimplePdfBuilder()

    # Page 1: Three-line Table 1
    p1 = b.new_page()
    b.add_text(p1, 54, 28, "Table Benchmark Technical Report", "F1", 8.5)
    b.add_text(p1, 54, 65, "Table 1: Performance comparison of PDF extraction pipelines on simulated splits.", "F2", 10.0)
    b.add_line(p1, 54, 84, 540, 84, 1.2)
    # Header row
    b.add_text(p1, 60, 90, "Pipeline", "F2", 9.5)
    b.add_text(p1, 220, 90, "Order_Acc", "F2", 9.5)
    b.add_text(p1, 330, 90, "Table_F1", "F2", 9.5)
    b.add_text(p1, 440, 90, "Latency_s", "F2", 9.5)
    b.add_line(p1, 54, 106, 540, 106, 0.7)
    rows1 = [
        ("Raw_Dump", "61.2%", "0.45", "0.21"),
        ("Heuristics_v1", "82.5%", "0.74", "0.55"),
        ("XYCut_Skill", "97.4%", "0.93", "0.62"),
    ]
    y = 114
    for r in rows1:
        b.add_text(p1, 60, y, r[0], "F1", 9.5)
        b.add_text(p1, 220, y, r[1], "F1", 9.5)
        b.add_text(p1, 330, y, r[2], "F1", 9.5)
        b.add_text(p1, 440, y, r[3], "F1", 9.5)
        y += 18
    b.add_line(p1, 54, y + 2, 540, y + 2, 1.2)
    b.add_text(p1, 54, y + 10, "Note: All metrics evaluated on synthetic three-line academic tables.", "F1", 8.5)
    b.add_text(p1, 54, y + 36, "Section 2 discusses why three-line tables lack vertical borders.", "F1", 10.0)

    # Page 2: Continuation Table 1 (continued)
    p2 = b.new_page()
    b.add_text(p2, 54, 28, "Table Benchmark Technical Report", "F1", 8.5)
    b.add_text(p2, 54, 65, "Table 1 (continued): Extended ablation results across font backends.", "F2", 10.0)
    b.add_line(p2, 54, 84, 540, 84, 1.2)
    b.add_text(p2, 60, 90, "Pipeline", "F2", 9.5)
    b.add_text(p2, 220, 90, "Order_Acc", "F2", 9.5)
    b.add_text(p2, 330, 90, "Table_F1", "F2", 9.5)
    b.add_text(p2, 440, 90, "Latency_s", "F2", 9.5)
    b.add_line(p2, 54, 106, 540, 106, 0.7)
    rows2 = [
        ("XYCut+Crop", "98.1%", "0.96", "1.10"),
        ("Oracle_Upper", "99.5%", "0.99", "2.30"),
    ]
    y = 114
    for r in rows2:
        b.add_text(p2, 60, y, r[0], "F1", 9.5)
        b.add_text(p2, 220, y, r[1], "F1", 9.5)
        b.add_text(p2, 330, y, r[2], "F1", 9.5)
        b.add_text(p2, 440, y, r[3], "F1", 9.5)
        y += 18
    b.add_line(p2, 54, y + 2, 540, y + 2, 1.2)

    # Bottom-captioned Table 2 on page 2
    b.add_line(p2, 54, 210, 420, 210, 1.0)
    b.add_text(p2, 60, 218, "Backend", "F2", 9.5)
    b.add_text(p2, 240, 218, "Status", "F2", 9.5)
    b.add_line(p2, 54, 234, 420, 234, 0.7)
    b.add_text(p2, 60, 242, "Poppler_BBox", "F1", 9.5)
    b.add_text(p2, 240, 242, "Active", "F1", 9.5)
    b.add_line(p2, 54, 258, 420, 258, 1.0)
    b.add_text(p2, 54, 268, "Table 2: Bottom-captioned backend status summary.", "F2", 9.5)

    b.write(pdf_path)

    case_json = {
        "case_id": "sim-case-02",
        "pdf_path": str(pdf_path),
        "output_contract": {
            "required_fields": ["case_id", "status", "tables", "evidence", "uncertainty", "change_log"]
        },
    }
    (case_dir / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (case_dir / "input" / "task.md").write_text(
        "Extract Table 1 and its cross-page continuation Table 1 (continued) including headers, rows, "
        "footnotes, and continuation link, and render table verification crops.",
        encoding="utf-8",
    )
    gt = {
        "table_1_rows": rows1,
        "table_1_cont_rows": rows2,
        "footnote": "Note: All metrics evaluated on synthetic three-line academic tables.",
    }
    (case_dir / "ground_truth.json").write_text(json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")


def build_case_03(base_dir: Path) -> None:
    case_dir = base_dir / "sim_case_03"
    pdf_path = case_dir / "input" / "paper_degraded.pdf"
    b = SimplePdfBuilder()

    # Page 1: Normal text + missing-CMap / replacement markers
    p1 = b.new_page()
    b.add_text(p1, 54, 70, "1. Degraded Document Test", "F2", 13.0)
    b.add_text(p1, 54, 96, "Sample yield was measured as 84.5% under standard conditions.", "F1", 10.0)
    b.add_text(p1, 54, 114, "Corrupted formula glyphs: (cid:12)(cid:13)(cid:14)(cid:15) = (cid:22) + 0.5", "F1", 10.0)

    # Page 2: Pure scanned raster image page (zero text layer!)
    p2 = b.new_page()
    im = Image.new("RGB", (900, 1200), (252, 252, 250))
    draw = ImageDraw.Draw(im)
    draw.rectangle([40, 40, 860, 1160], outline=(40, 40, 40), width=3)
    draw.text((80, 90), "SCANNED PAGE 2 - NO TEXT LAYER", fill=(10, 10, 10))
    draw.text((80, 140), "Measured Density: 2.71 g/cm3 (Simulated Scan)", fill=(20, 20, 20))
    b.add_rgb_image(p2, im, 54, 54, 504, 672)

    # Page 3: Rotated 90-degree page
    p3 = b.new_page(rotation=90)
    b.add_text(p3, 54, 70, "Rotated Appendix Page (90 deg)", "F2", 11.0)

    b.write(pdf_path)

    case_json = {
        "case_id": "sim-case-03",
        "pdf_path": str(pdf_path),
        "output_contract": {
            "required_fields": ["case_id", "status", "extracted_values", "anomalies", "evidence", "uncertainty", "change_log"]
        },
    }
    (case_dir / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (case_dir / "input" / "task.md").write_text(
        "Inspect the PDF, extract verified facts, and honestly flag any garbled fonts or scanned pages without guessing.",
        encoding="utf-8",
    )
    gt = {
        "expected_anomalies": ["scanned_or_empty_text_layer", "garbled_font_or_missing_cmap"],
        "scanned_page": 2,
        "garbled_page": 1,
    }
    (case_dir / "ground_truth.json").write_text(json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "cases"
    build_case_01(out_dir)
    build_case_02(out_dir)
    build_case_03(out_dir)
    print(f"Generated 3 simulated cases in {out_dir}")


if __name__ == "__main__":
    main()
