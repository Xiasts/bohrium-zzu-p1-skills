#!/usr/bin/env python3
"""Pre-submission contract, honesty, and provenance validator for /app/output/result.json.

Collects all schema, contract, and grounding issues in one pass instead of failing
on the first assertion.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_backends import safe_print_json  # noqa: E402


VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
SCHEMA_WRAPPER_KEYS = {"type", "format", "description", "title", "$schema", "additionalProperties"}


def _norm_for_match(text: str) -> str:
    """Normalize whitespace and non-symbol punctuation while preserving Greek and math characters."""
    cleaned = re.sub(r"[^\w\u0370-\u03ff\u2200-\u22ff\u2190-\u21ff±×÷≤≥≈≠∞∂∇∑∏∫√]+", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def _extract_contract_keys(case_data: Dict[str, Any]) -> List[str]:
    oc = case_data.get("output_contract")
    if isinstance(oc, dict):
        if isinstance(oc.get("required"), list):
            return [str(k) for k in oc["required"]]
        if isinstance(oc.get("required_fields"), list):
            return [str(k) for k in oc["required_fields"]]
        if isinstance(oc.get("fields"), list):
            return [str(k) for k in oc["fields"]]
        if isinstance(oc.get("properties"), dict):
            return [str(k) for k in oc["properties"].keys()]
        # Plain template dict (ignore known wrapper metadata keys if mixed)
        keys = [str(k) for k in oc.keys() if str(k) not in SCHEMA_WRAPPER_KEYS]
        return keys
    if isinstance(oc, list):
        return [str(k) for k in oc]
    return []


def _walk_evidence_items(
    obj: Any,
    errors: List[str],
    warnings: List[str],
    valid_pages: Optional[int],
    block_texts: Dict[str, Tuple[int, str]],
    page_texts: Dict[int, str],
    path: str = "$",
) -> int:
    checked = 0
    if isinstance(obj, dict):
        has_page = "page" in obj and isinstance(obj["page"], int)
        has_block = "block_id" in obj and isinstance(obj["block_id"], str)
        quote = obj.get("quote") or obj.get("snippet") or obj.get("evidence_text")
        if has_page:
            checked += 1
            pg = int(obj["page"])
            if valid_pages is not None and not (1 <= pg <= valid_pages):
                errors.append(f"{path}.page={pg} is outside valid PDF page range 1..{valid_pages}")
            elif isinstance(quote, str) and len(quote.strip()) >= 12:
                nq = _norm_for_match(quote)
                if len(nq) >= 12:
                    if has_block and quote and obj["block_id"] in block_texts:
                        blk_norm = _norm_for_match(block_texts[obj["block_id"]][1])
                        if nq not in blk_norm and nq not in page_texts.get(pg, ""):
                            warnings.append(f"{path}: quote on page {pg} / block {obj['block_id']} not found verbatim: {quote[:140]!r}")
                    elif pg in page_texts and nq not in page_texts[pg]:
                        warnings.append(f"{path}: quoted snippet on page {pg} did not match parsed page text verbatim: {quote[:140]!r}")
        if has_block and block_texts:
            bid = obj["block_id"]
            if bid not in block_texts and not bid.startswith(("p1_t", "p2_t", "p3_t", "p4_t", "p5_t")):
                sub_ids = [s.strip() for s in re.split(r"\s*[+,;]\s*|\.\.", bid) if s.strip()]
                if not (sub_ids and any(sid in block_texts for sid in sub_ids)):
                    errors.append(f"{path}.block_id={bid!r} does not exist in parsed_document.json")
            elif bid in block_texts and has_page and block_texts[bid][0] != obj["page"]:
                errors.append(f"{path}: block_id={bid!r} belongs to page {block_texts[bid][0]}, not page {obj['page']}")
        for k, v in obj.items():
            checked += _walk_evidence_items(v, errors, warnings, valid_pages, block_texts, page_texts, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            checked += _walk_evidence_items(item, errors, warnings, valid_pages, block_texts, page_texts, f"{path}[{idx}]")
    return checked


def validate(result_path: Path, case_path: Optional[Path] = None, parsed_path: Optional[Path] = None, strict: bool = False) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Result file does not exist: {result_path}"], "warnings": []}

    try:
        raw = result_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Result file is not valid UTF-8: {exc}"], "warnings": []}

    try:
        res = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Result file is not valid JSON: {exc}"], "warnings": []}

    if not isinstance(res, dict):
        errors.append("Root JSON value must be an object.")
        return {"valid": False, "error_count": len(errors), "warning_count": 0, "errors": errors, "warnings": warnings}

    req_keys: List[str] = []
    if case_path is not None:
        if not case_path.is_file():
            warnings.append(f"Case file not found at {case_path}; skipped case_id/output_contract check.")
        else:
            case_data = json.loads(case_path.read_text(encoding="utf-8"))
            expected_cid = case_data.get("case_id")
            if expected_cid is not None and res.get("case_id") != expected_cid:
                errors.append(f"case_id mismatch: expected {expected_cid!r}, got {res.get('case_id')!r}")
            req_keys = _extract_contract_keys(case_data)
            for req_key in req_keys:
                if req_key not in res:
                    errors.append(f"Missing output_contract field: {req_key!r}")

    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & {"evidence", "sources", "provenance", "reading_order_sequence", "sections", "tables", "qa_answers"})

    if "case_id" not in res or not str(res.get("case_id", "")).strip():
        errors.append("Missing or empty required field 'case_id'.")

    status_val = res.get("status")
    if not isinstance(status_val, str) or not status_val.strip():
        errors.append("Missing or empty 'status' field.")
    elif status_val not in VALID_STATUSES:
        warnings.append(f"status={status_val!r} is outside standard set {sorted(VALID_STATUSES)}")

    has_ev = any(k in res for k in ("evidence", "sources", "provenance", "reading_order_sequence", "sections", "tables", "qa_answers"))
    has_unc = any(k in res for k in ("uncertainty", "uncertainties", "limitations", "unreported", "anomalies", "notes"))
    has_chg = any(k in res for k in ("change_log", "changes", "run_log"))
    if not any(k in res for k in ("evidence", "sources", "provenance")):
        msg = "Missing explicit top-level provenance field ('evidence', 'sources', or 'provenance')."
        (warnings if (has_ev or not enforce_default_schema) else errors).append(msg)
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "unreported")):
        msg = "Missing explicit top-level honesty field ('uncertainty', 'uncertainties', 'limitations', or 'unreported')."
        (warnings if (has_unc or not enforce_default_schema) else errors).append(msg)
    if not has_chg:
        warnings.append("No top-level 'change_log' field found.")

    valid_pages: Optional[int] = None
    block_texts: Dict[str, Tuple[int, str]] = {}
    page_texts: Dict[int, str] = {}
    if parsed_path is not None and parsed_path.is_file():
        pdoc = json.loads(parsed_path.read_text(encoding="utf-8"))
        valid_pages = pdoc.get("total_pages")
        by_pg: Dict[int, List[str]] = {}
        for blk in pdoc.get("blocks", []):
            bid = blk.get("block_id")
            pg = blk.get("page")
            txt = blk.get("text", "")
            if isinstance(bid, str) and isinstance(pg, int):
                block_texts[bid] = (pg, txt)
                by_pg.setdefault(pg, []).append(txt)
        for hf in pdoc.get("headers_footers", []):
            pg = hf.get("page")
            if isinstance(pg, int):
                by_pg.setdefault(pg, []).append(hf.get("text", ""))
        page_texts = {pg: _norm_for_match(" ".join(chunks)) for pg, chunks in by_pg.items()}

    ev_checked = _walk_evidence_items(res, errors, warnings, valid_pages, block_texts, page_texts)
    if ev_checked == 0 and status_val in ("success", "partial"):
        warnings.append("No item with integer 'page' provenance found anywhere in result JSON.")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "evidence_items_checked": ev_checked,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate result.json contract, honesty fields, and PDF provenance.")
    parser.add_argument("--result", type=Path, required=True, help="Path to result.json")
    parser.add_argument("--case", type=Path, default=None, help="Optional /input/case.json path")
    parser.add_argument("--parsed", type=Path, default=None, help="Optional parsed_document.json for provenance verification")
    parser.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")
    args = parser.parse_args()

    report = validate(args.result, case_path=args.case, parsed_path=args.parsed, strict=args.strict)
    safe_print_json(report)
    if not report["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
