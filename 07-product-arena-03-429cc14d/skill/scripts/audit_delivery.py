#!/usr/bin/env python3
"""Non-Blocking Delivery Auditor for Challenge 07 (product-arena-03-429cc14d).

By default, ONLY real contract failures cause exit(1) (valid=False):
  - Missing or invalid JSON file
  - case_id mismatch with /input/case.json
  - Missing explicit output_contract required fields
  - Invalid status value

Quality, numbering, dangling-citation, paragraph-dump, and DOCX/Markdown deliverable
checks are emitted as helpful warnings/diagnostics with exit(0) unless --strict is passed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
CITE_CMD_RE = re.compile(r"\\cite[tp]?\*?(?:\[[^\]]*\])?\{([^}]+)\}|\\citeauthor\{([^}]+)\}")
BRACKET_CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
PARA_END_DUMP_RE = re.compile(r"((?:\[\d+\]\s*){3,}|\[(?:\d+\s*,\s*){2,}\d+\]|\[\d+\s*[-–]\s*\d+\])\s*[.。!?]?\s*(?:\n|$)")


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_print_json(obj: Any) -> None:
    configure_utf8_stdio()
    try:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True, indent=2) + "\n")


def _extract_contract_keys(case_data: Dict[str, Any]) -> List[str]:
    oc = case_data.get("output_contract")
    if isinstance(oc, dict):
        for k in ("required", "required_fields", "fields"):
            if isinstance(oc.get(k), list):
                return [str(x) for x in oc[k]]
        if isinstance(oc.get("properties"), dict):
            return [str(x) for x in oc["properties"].keys()]
        return [str(x) for x in oc.keys() if str(x) not in {"type", "format", "description", "title"}]
    if isinstance(oc, list):
        return [str(x) for x in oc]
    return []


def _parse_bracket_nums(inner: str, max_ref_num: int) -> List[int]:
    parts = [p.strip() for p in re.split(r"\s*,\s*", inner) if p.strip()]
    nums: List[int] = []
    for part in parts:
        if "-" in part or "–" in part:
            bounds = [x.strip() for x in re.split(r"[-–]", part)]
            if len(bounds) != 2 or not bounds[0].isdigit() or not bounds[1].isdigit():
                return []
            a, b = int(bounds[0]), int(bounds[1])
            if a <= 0 or b < a or b - a > 50 or b > max(500, max_ref_num + 50):
                return []
            nums.extend(range(a, b + 1))
        elif part.isdigit():
            v = int(part)
            if v <= 0 or (1900 <= v <= 2100 and max_ref_num < 1900):
                return []
            nums.append(v)
        else:
            return []
    return nums


def audit_delivery(
    result_path: Path,
    case_path: Optional[Path] = None,
    manifest_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []
    diagnostics: Dict[str, Any] = {}

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": [], "diagnostics": {}}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": [], "diagnostics": {}}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root JSON value must be an object."], "warnings": [], "diagnostics": {}}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        try:
            cdata = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception:
            cdata = {}
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: expected {cdata['case_id']!r}, got {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    status = res.get("status")
    if status is not None and status not in VALID_STATUSES:
        errors.append(f"Invalid status: {status!r}")
    elif status is None and (not req_keys or "status" in req_keys):
        errors.append("Missing required 'status' field.")

    # Quality & traceability diagnostics (warnings by default, errors only if --strict)
    target_bucket = errors if strict else warnings

    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "author_confirmation_needed")):
        target_bucket.append("Missing explicit 'uncertainty' or 'author_confirmation_needed' record.")

    manuscript = ""
    for k in ("synced_manuscript", "manuscript", "edited_manuscript", "revised_text", "output_text", "text"):
        val = res.get(k)
        if isinstance(val, str) and val.strip():
            manuscript = val.strip()
            break

    refs = res.get("references") or res.get("bibliography") or []
    if isinstance(refs, list):
        ref_nums = [int(r["number"]) for r in refs if isinstance(r, dict) and isinstance(r.get("number"), int)]
    else:
        ref_nums = []
    max_ref = max(ref_nums) if ref_nums else 0
    style_val = str(res.get("style") or "").lower()
    is_author_year = style_val in ("apa", "chicago", "harvard")

    if not is_author_year and ref_nums:
        expected = list(range(1, len(ref_nums) + 1))
        if ref_nums != expected:
            target_bucket.append(f"Reference numbers are not contiguous 1..{len(ref_nums)}: {ref_nums}")

    cited_order: List[int] = []
    if manuscript:
        for m in BRACKET_CITE_RE.finditer(manuscript):
            for num in _parse_bracket_nums(m.group(1), max_ref):
                if ref_nums and num not in ref_nums:
                    target_bucket.append(f"Dangling in-text citation [{num}] missing from reference list.")
                if num not in cited_order:
                    if not is_author_year and cited_order and num < max(cited_order):
                        target_bucket.append(f"Out-of-order first citation [{num}] appeared after [{max(cited_order)}].")
                    cited_order.append(num)

        if CITE_CMD_RE.search(manuscript):
            target_bucket.append("Unresolved LaTeX \\cite{...} command remains in manuscript text.")

        dump_hits = PARA_END_DUMP_RE.findall(manuscript)
        if dump_hits:
            warnings.append(f"Potential paragraph-end citation cluster detected ({dump_hits[:3]}); verify citations sit on specific claim sentences.")

    if ref_nums:
        orphan_refs = [n for n in ref_nums if n not in cited_order]
        if orphan_refs:
            warnings.append(f"Uncited reference list entries: {orphan_refs}")

    # Check if manifest requested DOCX branch and whether editable output exists under same dir
    if manifest_path and manifest_path.is_file():
        try:
            mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
            diagnostics["manifest_branch"] = mdata.get("branch")
            if mdata.get("branch") == "docx_targeted_edit":
                out_dir = result_path.parent
                has_docx = any(out_dir.glob("*.docx"))
                if not has_docx:
                    warnings.append("Input was a DOCX file, but no edited .docx deliverable was found alongside result.json.")
        except Exception:
            pass

    diagnostics.update({
        "cited_count": len(cited_order),
        "reference_count": len(refs) if isinstance(refs, list) else 0,
        "has_claim_links": bool(res.get("claim_source_links") or res.get("claim_mappings")),
        "has_merge_log": "merge_decisions" in res or "dedup" in res,
    })

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "diagnostics": diagnostics,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Non-blocking delivery auditor for Challenge 07.")
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--case", type=Path, default=None)
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="Escalate quality warnings to exit(1) errors.")
    args = parser.parse_args()

    rep = audit_delivery(args.result, case_path=args.case, manifest_path=args.manifest, strict=args.strict)
    safe_print_json(rep)
    if not rep["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
