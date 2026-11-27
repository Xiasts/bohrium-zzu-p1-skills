#!/usr/bin/env python3
"""Literature grouping index builder & Introduction / Related Work groundedness auditor
for Challenge 08 (Writing the Introduction and Related Work / product-arena-04-4b82ad21).

Checks:
1. Input corpus indexing (literature entries + internal method/experiment evidence items)
2. Four-part completeness (background, grouped_related_work, research_gaps, contributions)
3. Citation grounding: every [N] or cite_key used in prose must exist in provided corpus
4. Contribution grounding: every contribution item must link to internal method/experiment evidence
5. Empty-filler / buzzword guard ('in recent years' / 'widely studied' without specific problem context)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


CITE_KEY_RE = re.compile(r"(?:\[([A-Za-z0-9_.:-]+(?:\s*,\s*[A-Za-z0-9_.:-]+)*)\]|\\cite\{([^}]+)\})")
EMPTY_CLICHE_RE = re.compile(r"\b(in\s+recent\s+years|has\s+attracted\s+wide(?:spread)?\s+attention|with\s+the\s+rapid\s+development|plays?\s+an?\s+important\s+role)\b|(近年来|引起了广泛关注|随着.*快速发展)", re.I)
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}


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


def _load_material_payload(input_path: Path) -> Dict[str, Any]:
    papers: List[Any] = []
    own_work: List[Any] = []
    if input_path.is_dir():
        for jf in sorted(input_path.rglob("*.json")):
            if jf.name in ("case.json",):
                continue
            try:
                d = json.loads(jf.read_text(encoding="utf-8", errors="replace"))
                if isinstance(d, list):
                    papers.extend(d)
                elif isinstance(d, dict):
                    papers.extend(d.get("literature") or d.get("references") or d.get("papers") or [])
                    own_work.extend(d.get("own_work") or d.get("manuscript_evidence") or d.get("results") or [])
            except Exception:
                pass
        for bf in sorted(input_path.rglob("*.bib")):
            txt = bf.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", txt):
                papers.append({"ref_id": m.group(1), "title": m.group(1)})
        if not papers and (input_path / "case.json").is_file():
            input_path = input_path / "case.json"
        else:
            return {"literature": papers, "own_work": own_work}

    data = json.loads(input_path.read_text(encoding="utf-8", errors="replace"))
    if isinstance(data, list):
        return {"literature": data, "own_work": []}
    if isinstance(data, dict):
        return {
            "literature": data.get("literature") or data.get("references") or data.get("papers") or [],
            "own_work": data.get("own_work") or data.get("manuscript_evidence") or data.get("results") or [],
        }
    return {"literature": [], "own_work": []}


def index_materials(input_path: Path) -> Dict[str, Any]:
    if not input_path.exists():
        return {"status": "missing_file", "error": f"Path not found: {input_path}"}
    payload = _load_material_payload(input_path)
    papers = payload["literature"]
    own_work = payload["own_work"]

    lit_index: Dict[str, Dict[str, Any]] = {}
    for idx, p in enumerate(papers, 1):
        if isinstance(p, dict):
            pid = str(p.get("ref_id") or p.get("key") or p.get("id") or f"R{idx}")
            lit_index[pid] = {
                "ref_id": pid,
                "authors": p.get("authors", "unreported"),
                "year": p.get("year", "unreported"),
                "title": p.get("title", ""),
                "route_hint": p.get("method_route") or p.get("category") or "",
                "limitation": p.get("limitation") or "",
            }

    own_ids = []
    for idx, item in enumerate(own_work, 1):
        if isinstance(item, dict):
            oid = str(item.get("evidence_id") or item.get("id") or f"E{idx}")
            own_ids.append(oid)

    return {
        "status": "ok" if lit_index else "empty_literature",
        "source_file": str(input_path),
        "literature_count": len(lit_index),
        "own_evidence_count": len(own_ids),
        "literature_ids": sorted(lit_index.keys()),
        "own_evidence_ids": own_ids,
        "literature": lit_index,
        "own_work": own_work,
    }


def audit_intro_related(result_path: Path, material_index_path: Optional[Path] = None, case_path: Optional[Path] = None) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []
    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "errors": [f"Missing result file: {result_path}"], "warnings": []}

    res = json.loads(result_path.read_text(encoding="utf-8"))
    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: {res.get('case_id')!r}")
        for k in _extract_contract_keys(cdata):
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        errors.append("Missing honesty/uncertainty field.")

    # Load material index
    valid_refs = set()
    valid_own = set()
    if material_index_path and material_index_path.is_file():
        midx = json.loads(material_index_path.read_text(encoding="utf-8"))
        valid_refs = set(midx.get("literature_ids", []))
        valid_own = set(midx.get("own_evidence_ids", []))

    # Four-component check (with contract-alias support)
    intro_text = str(res.get("introduction_text") or res.get("introduction") or "").strip()
    related_text = str(res.get("related_work_text") or res.get("related_work") or "").strip()
    groups = res.get("related_work_groups") or res.get("literature_groups") or res.get("method_groups") or []
    gaps = res.get("research_gaps") or res.get("gaps") or []
    contribs = res.get("contributions") or res.get("claimed_contributions") or []

    if res.get("status") == "success":
        if not intro_text or not related_text:
            errors.append("Missing non-empty 'introduction_text' or 'related_work_text'.")
        if not isinstance(groups, list) or len(groups) < 2:
            errors.append("Related work must organize literature into >=2 thematic/methodological comparison groups ('related_work_groups').")
        if not isinstance(gaps, list) or not gaps:
            errors.append("Missing 'research_gaps' derived from literature limitations.")
        if not isinstance(contribs, list) or not contribs:
            errors.append("Missing 'contributions' mapped to internal evidence.")

    # Verify citations inside text & groups
    combined_prose = intro_text + "\n" + related_text
    cliches = EMPTY_CLICHE_RE.findall(combined_prose)
    if cliches:
        warnings.append(f"Found {len(cliches)} generic cliché opening phrase(s); replace with concrete domain problem framing.")

    cited_ids = set()
    for m in CITE_KEY_RE.finditer(combined_prose):
        raw = m.group(1) or m.group(2) or ""
        for tok in re.split(r"\s*,\s*", raw):
            tok = tok.strip()
            if not tok:
                continue
            if tok.isdigit() and (int(tok) <= 0 or (1900 <= int(tok) <= 2100 and tok not in valid_refs)):
                continue
            cited_ids.add(tok)
            if valid_refs and tok not in valid_refs:
                errors.append(f"Fabricated or unknown citation {tok!r} not in provided literature index.")

    for grp in groups:
        if not isinstance(grp, dict):
            continue
        if not grp.get("comparison_dimensions") or not grp.get("shared_limitations"):
            warnings.append(f"Group {grp.get('group_name')!r} missing 'comparison_dimensions' or 'shared_limitations'.")
        for rid in (grp.get("ref_ids") or []):
            cited_ids.add(str(rid))
            if valid_refs and str(rid) not in valid_refs:
                errors.append(f"Group {grp.get('group_name')!r} references unknown ref_id {rid!r}.")

    for g in gaps:
        if isinstance(g, dict) and not (g.get("derived_from_refs") or g.get("evidence_refs")):
            errors.append(f"Research gap {g.get('gap_id') or g.get('description', '')[:30]!r} lacks 'derived_from_refs'.")

    for c in contribs:
        if not isinstance(c, dict):
            continue
        ev_refs = c.get("evidence_ids") or c.get("backed_by") or []
        if not ev_refs:
            errors.append(f"Contribution {c.get('claim', '')[:40]!r} lacks internal 'evidence_ids' mapping.")
        elif valid_own:
            for e in ev_refs:
                if str(e) not in valid_own:
                    errors.append(f"Contribution references unknown internal evidence_id {e!r}.")

    uncovered = sorted(valid_refs - cited_ids) if valid_refs else []
    if uncovered:
        warnings.append(f"Provided literature refs not cited in draft: {uncovered}")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "cited_refs": sorted(cited_ids),
        "literature_coverage_ratio": round(len(cited_ids & valid_refs) / len(valid_refs), 4) if valid_refs else 1.0,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Index literature/evidence and audit Introduction & Related Work drafts.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_i = sub.add_parser("index")
    p_i.add_argument("input_file", type=Path)
    p_i.add_argument("--out", type=Path, required=True)

    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--index", type=Path, default=None)
    p_a.add_argument("--case", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_materials(args.input_file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": res["status"], "literature_count": res["literature_count"], "own_evidence_count": res["own_evidence_count"]})
    else:
        rep = audit_intro_related(args.result, material_index_path=args.index, case_path=args.case)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
