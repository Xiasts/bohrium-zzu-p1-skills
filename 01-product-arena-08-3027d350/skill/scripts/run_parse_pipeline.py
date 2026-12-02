#!/usr/bin/env python3
"""Unified 1-shot PDF parsing pipeline: inspect -> layout/reading-order -> tables/crops.

Extracts PDF page geometry once and passes it through all three stages to minimize
runtime and agent requests under tight execution budgets (64 requests / 900s).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_backends import extract_pages_auto, safe_print_json  # noqa: E402
from inspect_pdf import inspect_pdf  # noqa: E402
from parse_layout import parse_document, render_document_summary_markdown, render_reading_order_markdown  # noqa: E402
from extract_tables import extract_tables_and_crops  # noqa: E402


PROMPT_BLACKLIST_NAMES = {
    "case.json",
    "task.md",
    "prompt.md",
    "prompt.txt",
    "instruction.md",
    "instructions.md",
    "resources.yaml",
    "ground_truth.json",
    "eval_summary.json",
}


def _resolve_pdf_input(raw_path: Path) -> Path:
    if raw_path.is_dir():
        pdfs = sorted(
            p for p in raw_path.rglob("*.pdf")
            if p.is_file()
            and p.name.lower() not in PROMPT_BLACKLIST_NAMES
            and not any(part in ("work", "output", "__pycache__") for part in p.relative_to(raw_path).parts[:-1])
        )
        if pdfs:
            return pdfs[0]
    elif raw_path.is_file() and raw_path.suffix.lower() == ".json":
        try:
            cdata = json.loads(raw_path.read_text(encoding="utf-8", errors="replace"))
            for key in ("pdf_path", "input_file", "file", "paper_pdf", "document"):
                val = cdata.get(key)
                if isinstance(val, str) and Path(val).is_file() and Path(val).suffix.lower() == ".pdf":
                    return Path(val)
            pdfs = sorted(p for p in raw_path.parent.rglob("*.pdf") if p.is_file() and p.name.lower() not in PROMPT_BLACKLIST_NAMES)
            if pdfs:
                return pdfs[0]
        except Exception:
            pass
    return raw_path


def run_pipeline(
    pdf_path: Path,
    work_dir: Path,
    dpi: int = 220,
    ocr_scanned: bool = False,
    ocr_lang: str = "auto",
    render_crops: bool = True,
) -> Dict[str, Any]:
    pdf_path = _resolve_pdf_input(pdf_path)
    work_dir.mkdir(parents=True, exist_ok=True)
    preextracted: Optional[Tuple[Any, Any]] = None
    if pdf_path.is_file():
        try:
            preextracted = extract_pages_auto(pdf_path)
        except Exception:
            preextracted = None  # Let inspect_pdf classify encrypted/parse_failed cleanly

    health = inspect_pdf(pdf_path, preextracted=preextracted)
    health_path = work_dir / "pdf_health.json"
    health_path.write_text(json.dumps(health, ensure_ascii=False, indent=2), encoding="utf-8")

    summary: Dict[str, Any] = {
        "pdf_path": str(pdf_path),
        "health_status": health["status"],
        "total_pages": health.get("total_pages", 0),
        "anomalies": health.get("anomalies", []),
        "artifacts": {"pdf_health": str(health_path)},
    }

    if health["status"] in ("missing_file", "encrypted", "parse_failed", "empty_pdf"):
        summary["next_action"] = "Cannot extract text layer normally; inspect pdf_health.json, omit --parsed during validation, and follow FALLBACK_PLAYBOOK.md."
        return summary

    doc = parse_document(pdf_path, preextracted=preextracted)
    parsed_json_path = work_dir / "parsed_document.json"
    reading_md_path = work_dir / "reading_order.md"
    parsed_json_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    reading_md_path.write_text(render_reading_order_markdown(doc), encoding="utf-8")
    summary["artifacts"]["parsed_document"] = str(parsed_json_path)
    summary["artifacts"]["reading_order_md"] = str(reading_md_path)
    summary["layout_statistics"] = doc["statistics"]

    crops_dir = (work_dir / "crops") if render_crops else None
    tables_res = extract_tables_and_crops(
        pdf_path,
        crops_dir=crops_dir,
        dpi=dpi,
        ocr_scanned=ocr_scanned,
        ocr_lang=ocr_lang,
        preextracted=preextracted,
    )
    tables_json_path = work_dir / "tables.json"
    tables_json_path.write_text(json.dumps(tables_res, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_md_path = work_dir / "document_summary.md"
    summary_md_path.write_text(render_document_summary_markdown(doc, tables_res.get("tables")), encoding="utf-8")
    summary["artifacts"]["tables_json"] = str(tables_json_path)
    summary["artifacts"]["document_summary_md"] = str(summary_md_path)
    if crops_dir and crops_dir.exists():
        summary["artifacts"]["crops_dir"] = str(crops_dir)
    summary["table_count"] = tables_res["table_count"]
    summary["ocr_pages_processed"] = len(tables_res["ocr_pages"])
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full PDF inspection, layout reading-order extraction, and table/crop extraction.")
    parser.add_argument("pdf", type=Path, help="Input PDF path")
    parser.add_argument("--work-dir", type=Path, default=Path("/app/work"), help="Intermediate working directory")
    parser.add_argument("--dpi", type=int, default=220, help="PNG crop DPI")
    parser.add_argument("--ocr-scanned", action="store_true", help="Run OCR on flagged scanned/garbled pages when tesseract is available")
    parser.add_argument("--ocr-lang", type=str, default="auto", help="Tesseract OCR language (default: auto -> eng+chi_sim if available)")
    parser.add_argument("--no-crops", action="store_true", help="Disable PNG crop rendering")
    args = parser.parse_args()

    summary = run_pipeline(
        args.pdf,
        work_dir=args.work_dir,
        dpi=args.dpi,
        ocr_scanned=args.ocr_scanned,
        ocr_lang=args.ocr_lang,
        render_crops=not args.no_crops,
    )
    safe_print_json(summary)


if __name__ == "__main__":
    main()
