#!/usr/bin/env python3
"""Strict provenance, cross-paper contamination (DOI/title/authors), entity-merge audit,
and query verification gate for Challenge 05 (product-arena-10-760d1a0b).

Strict errors (always exit 1):
- Missing/invalid JSON, case_id mismatch/missing, missing output_contract required fields, invalid status
- Paper-1 root DOI/title/authors leaked onto secondary source evidence
- Fabricated PDF page 1 reference over JATS paragraph_id
Heuristic checks emit warnings (exit 0) by default and errors (exit 1) when --strict is passed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
PAGE_FABRICATION_RE = re.compile(r"(?:(?:^|\b)(?:page|p\.)\s*1\b|第\s*1\s*页)", re.IGNORECASE)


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


def _norm(s: str) -> str:
    """Whitespace- and punctuation-tolerant normalization for verbatim quote matching."""
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    s = re.sub(r"(\d)\s*\.\s*(\d)", r"\1.\2", s)
    s = re.sub(r"(\d)\s*%", r"\1%", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\u4e00-\u9fff.%±≤≥≈≠]+", " ", s)).strip().lower()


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


def verify_kg_result(
    result_path: Path,
    corpus_index_path: Optional[Path] = None,
    case_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    def _heuristic(msg: str) -> None:
        if strict:
            errors.append(msg)
        else:
            warnings.append(msg)

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}

    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root must be JSON object."], "warnings": []}

    root_case_meta: Dict[str, Any] = {}
    req_keys: List[str] = []
    if case_path and case_path.is_file():
        try:
            cdata = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid case JSON: {exc}"], "warnings": []}
        root_case_meta = cdata
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: expected {cdata['case_id']!r}, got {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if not res.get("case_id"):
        errors.append("Missing 'case_id'.")
    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        _heuristic("Missing honesty/uncertainty field.")

    para_lookup: Dict[Tuple[str, str], str] = {}
    paper_meta: Dict[str, Dict[str, Any]] = {}
    primary_sid: Optional[str] = None
    if corpus_index_path and corpus_index_path.is_file():
        try:
            cidx = json.loads(corpus_index_path.read_text(encoding="utf-8"))
        except Exception:
            cidx = {}
        for p in cidx.get("paragraphs", []):
            para_lookup[(str(p["source_id"]), str(p["paragraph_id"]))] = p["text"]
        for idx, pm in enumerate(cidx.get("papers", [])):
            sid = str(pm.get("source_id") or "")
            if sid:
                paper_meta[sid] = pm
                if primary_sid is None and (pm.get("role") == "primary" or idx == 0):
                    primary_sid = sid

    if primary_sid is None and paper_meta:
        primary_sid = next(iter(paper_meta))

    primary_meta = paper_meta.get(primary_sid or "", {})
    primary_doi = primary_meta.get("doi") or root_case_meta.get("doi")
    primary_title = primary_meta.get("title") or root_case_meta.get("title")
    primary_authors = primary_meta.get("authors") or root_case_meta.get("authors")

    kg = res.get("knowledge_graph") or res.get("graph") or res.get("kg") or {}
    nodes = kg.get("nodes") or []
    edges = kg.get("edges") or []
    node_ids = {n.get("node_id") for n in nodes if isinstance(n, dict) and n.get("node_id")}

    sources_represented = set()
    ev_checked = 0

    def check_ev_list(ev_list: Any, owner_label: str) -> None:
        nonlocal ev_checked
        if not isinstance(ev_list, list) or not ev_list:
            _heuristic(f"{owner_label}: missing non-empty evidence list.")
            return
        for idx_e, ev in enumerate(ev_list):
            if not isinstance(ev, dict):
                continue
            ev_checked += 1
            sid = str(ev.get("source_id") or "").strip()
            pid = str(ev.get("paragraph_id") or "").strip()
            quote = str(ev.get("quote") or "").strip()
            if not sid or not pid or not quote:
                _heuristic(f"{owner_label}.evidence[{idx_e}]: must specify source_id, paragraph_id, and quote.")
                continue
            sources_represented.add(sid)

            # Strict: fabricated PDF page 1 reference over JATS paragraph_id
            if ev.get("pdf_page") == 1 or ev.get("page") == 1 or PAGE_FABRICATION_RE.search(str(ev.get("location_note", ""))):
                errors.append(f"{owner_label}.evidence[{idx_e}]: fabricated PDF page 1 reference over JATS paragraph_id {pid!r}.")

            # Strict: Paper-1 root DOI/title/authors leakage onto any secondary source
            is_secondary = (primary_sid is not None and sid != primary_sid) or (primary_sid is None and sid not in ("primary", "paper_1"))
            if is_secondary:
                if primary_doi and ev.get("doi") == primary_doi:
                    errors.append(f"{owner_label}.evidence[{idx_e}]: Paper 1 root DOI {primary_doi!r} leaked onto source {sid!r}!")
                if primary_title and ev.get("title") == primary_title:
                    errors.append(f"{owner_label}.evidence[{idx_e}]: Paper 1 root title leaked onto source {sid!r}!")
                if primary_authors and ev.get("authors") == primary_authors:
                    errors.append(f"{owner_label}.evidence[{idx_e}]: Paper 1 root authors leaked onto source {sid!r}!")

            if para_lookup:
                if (sid, pid) not in para_lookup:
                    _heuristic(f"{owner_label}.evidence[{idx_e}]: ({sid}, {pid}) not found in indexed corpus.")
                elif _norm(quote) not in _norm(para_lookup[(sid, pid)]):
                    _heuristic(f"{owner_label}.evidence[{idx_e}]: quote not found verbatim in ({sid}, {pid}).")

    for nd in nodes:
        if isinstance(nd, dict):
            check_ev_list(nd.get("evidence"), f"node:{nd.get('node_id')}")
    for ed in edges:
        if not isinstance(ed, dict):
            continue
        eid = ed.get("edge_id") or f"{ed.get('source')}->{ed.get('target')}"
        if ed.get("source") not in node_ids or ed.get("target") not in node_ids:
            _heuristic(f"edge:{eid}: endpoint missing from knowledge_graph.nodes.")
        if not str(ed.get("relation", "")).strip():
            _heuristic(f"edge:{eid}: missing relation.")
        check_ev_list(ed.get("evidence"), f"edge:{eid}")

    if len(paper_meta) >= 2 and len(sources_represented) < 2 and res.get("status") == "success":
        _heuristic(f"Multi-paper corpus has {len(paper_meta)} sources, but graph evidence only cites {sorted(sources_represented)}.")

    if not isinstance(res.get("non_merge_conflicts"), list) or not res.get("non_merge_conflicts"):
        _heuristic("Missing non-empty 'non_merge_conflicts' documenting cross-paper distinct objects not merged.")
    if not isinstance(res.get("merge_decisions"), list):
        _heuristic("Missing 'merge_decisions' list.")

    queries = res.get("executed_queries") or []
    if not isinstance(queries, list) or len(queries) < 3:
        _heuristic(
            f"At least 3 executed queries required in 'executed_queries'; found {len(queries) if isinstance(queries, list) else 0}."
        )

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "nodes": len(nodes),
        "edges": len(edges),
        "sources_represented": sorted(sources_represented),
        "evidence_checked": ev_checked,
        "executed_queries": len(queries) if isinstance(queries, list) else 0,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify multi-paper Knowledge Graph provenance, isolation, and queries.")
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--corpus-index", type=Path, default=None)
    parser.add_argument("--case", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="Promote heuristic checks to exit-1 errors.")
    args = parser.parse_args()

    rep = verify_kg_result(args.result, corpus_index_path=args.corpus_index, case_path=args.case, strict=args.strict)
    safe_print_json(rep)
    if not rep["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
