#!/usr/bin/env python3
"""Controlled vocabulary, atomicity, evidence sufficiency, provenance, and
deduplication validator + JSON-LD/TriG exporter for Nanopublications.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


CONTROLLED_RELATIONS = {
    "increases", "decreases", "improves", "outperforms", "causes",
    "correlates_with", "inhibits", "requires", "fails_under",
    "reports_value", "supports", "contradicts", "uses", "measured_on",
    "characterizes", "predicts", "achieves", "compares_to", "depends_on",
    "part_of", "associated_with",
}
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
VALID_EVIDENCE_TYPES = {"direct_measurement", "author_claim", "cited_work", "inference"}
OVERBROAD_CONJ_RE = re.compile(r"\b(?:and\s+also|moreover|furthermore|whereas|in\s+addition)\b", re.I)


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


def _trig_escape(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def export_trig(nanopubs: List[Dict[str, Any]]) -> str:
    """Serialize nanopublications to valid TriG-style RDF named graphs for downstream tooling."""
    blocks = [
        "@prefix : <http://example.org/nanopub/> .",
        "@prefix np: <http://www.nanopub.org/nschema#> .",
        "@prefix prov: <http://www.w3.org/ns/prov#> .",
        "@prefix sio: <http://semanticscience.org/resource/> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for idx, np in enumerate(nanopubs, 1):
        np_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(np.get("nanopub_id", f"np_{idx}")))
        assertion = np.get("assertion") or {}
        prov = np.get("provenance") or {}
        pub = np.get("pubinfo") or {}
        subj = _trig_escape(str(assertion.get("subject", "")))
        rel = _trig_escape(str(assertion.get("relation", "")))
        obj = _trig_escape(str(assertion.get("object", "")))
        stmt = _trig_escape(str(assertion.get("statement", "")))
        quote = _trig_escape(str(prov.get("evidence_quote", "")))
        src_id = _trig_escape(str(pub.get("paper_id") or pub.get("doi") or "unknown"))
        yr = _trig_escape(str(pub.get("year", "unknown")))
        blocks.append(f":{np_id}_head {{ :{np_id} a np:Nanopublication ; np:hasAssertion :{np_id}_assertion ; np:hasProvenance :{np_id}_prov ; np:hasPublicationInfo :{np_id}_pubinfo . }}")
        blocks.append(f':{np_id}_assertion {{ :{np_id}_claim sio:subject "{subj}" ; sio:predicate "{rel}" ; sio:object "{obj}" ; sio:statement "{stmt}" . }}')
        blocks.append(f':{np_id}_prov {{ :{np_id}_assertion prov:wasQuotedFrom "{quote}" ; prov:hadPrimarySource "{src_id}" . }}')
        blocks.append(f':{np_id}_pubinfo {{ :{np_id} prov:generatedAtTime "{yr}" . }}')
        blocks.append("")
    return "\n".join(blocks)


def verify_nanopubs(
    result_path: Path,
    source_index_path: Optional[Path] = None,
    case_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}

    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "errors": ["Root must be JSON object."], "warnings": []}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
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
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "limitations")):
            errors.append("Missing honesty/uncertainty field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' field.")

    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & {"nanopublications", "nanopubs", "assertions"})

    para_map: Dict[str, str] = {}
    if source_index_path and source_index_path.is_file():
        sidx = json.loads(source_index_path.read_text(encoding="utf-8"))
        for p in sidx.get("paragraphs", []):
            para_map[p["para_id"]] = p["text"]

    nanopubs = res.get("nanopublications") or res.get("nanopubs") or res.get("assertions") or []
    if not isinstance(nanopubs, list):
        errors.append("'nanopublications' must be a list.")
        nanopubs = []
    elif res.get("status") == "success" and not nanopubs:
        if enforce_default_schema:
            errors.append("status='success' but 'nanopublications' is empty.")
        else:
            warnings.append("No default 'nanopublications' list provided (ok under custom output_contract).")

    all_corpus_norm = _norm(" ".join(para_map.values())) if para_map else ""
    seen_signatures: Dict[str, str] = {}
    duplicate_pairs: List[Dict[str, str]] = []
    overbroad_ids: List[str] = []

    for idx, np in enumerate(nanopubs):
        if not isinstance(np, dict):
            errors.append(f"nanopublications[{idx}] is not an object.")
            continue
        np_id = str(np.get("nanopub_id") or f"idx_{idx}")
        asrt = np.get("assertion") or {}
        prov = np.get("provenance") or {}
        pub = np.get("pubinfo") or {}

        subj = str(asrt.get("subject", "")).strip()
        rel = str(asrt.get("relation", "")).strip()
        obj = str(asrt.get("object", "")).strip()
        stmt = str(asrt.get("statement", "")).strip()

        if not subj or not rel or not obj or not stmt:
            errors.append(f"{np_id}: assertion missing subject/relation/object/statement.")
        elif rel not in CONTROLLED_RELATIONS:
            errors.append(f"{np_id}: relation {rel!r} not in controlled vocabulary {sorted(CONTROLLED_RELATIONS)}")

        if len(stmt.split()) > 45 or OVERBROAD_CONJ_RE.search(stmt):
            overbroad_ids.append(np_id)
            warnings.append(f"{np_id}: statement may bundle multiple atomic claims ({len(stmt.split())} words).")

        # Provenance & evidence sufficiency
        pid = prov.get("para_id")
        quote = str(prov.get("evidence_quote", "")).strip()
        ev_type = prov.get("evidence_type")
        has_cjk = bool(re.search(r"[\u4e00-\u9fff]", quote))
        min_qlen = 5 if has_cjk else 12
        if not quote or len(quote) < min_qlen:
            errors.append(f"{np_id}: missing minimal evidence_quote.")
        if ev_type and ev_type not in VALID_EVIDENCE_TYPES:
            warnings.append(f"{np_id}: unknown evidence_type={ev_type!r}.")
        if not (prov.get("para_id") or prov.get("page") is not None or prov.get("section")):
            errors.append(f"{np_id}: provenance missing location (para_id/page/section).")

        if para_map and pid:
            if pid not in para_map:
                errors.append(f"{np_id}: provenance para_id={pid!r} not found in source index.")
            elif quote and _norm(quote) not in _norm(para_map[pid]):
                errors.append(f"{np_id}: evidence_quote does not appear verbatim in {pid}.")
        elif all_corpus_norm and quote and _norm(quote) not in all_corpus_norm:
            errors.append(f"{np_id}: evidence_quote does not appear anywhere in indexed source text.")

        if not (pub.get("paper_id") or pub.get("title") or pub.get("doi")):
            errors.append(f"{np_id}: pubinfo missing source paper identifier (paper_id/title/doi).")

        sig_raw = f"{subj.lower()}|{rel.lower()}|{obj.lower()}|{str(asrt.get('qualifiers', '')).lower()}"
        sig_hash = hashlib.sha1(sig_raw.encode("utf-8")).hexdigest()[:12]
        if sig_hash in seen_signatures:
            duplicate_pairs.append({"first": seen_signatures[sig_hash], "duplicate": np_id})
            warnings.append(f"{np_id}: potential duplicate of {seen_signatures[sig_hash]}.")
        else:
            seen_signatures[sig_hash] = np_id

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "nanopub_count": len(nanopubs),
        "overbroad_candidates": overbroad_ids,
        "duplicate_candidates": duplicate_pairs,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Nanopublications and optionally export TriG.")
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--source-index", type=Path, default=None)
    parser.add_argument("--case", type=Path, default=None)
    parser.add_argument("--export-trig", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")
    args = parser.parse_args()

    rep = verify_nanopubs(args.result, source_index_path=args.source_index, case_path=args.case, strict=args.strict)
    if args.export_trig and args.result.is_file():
        data = json.loads(args.result.read_text(encoding="utf-8"))
        args.export_trig.parent.mkdir(parents=True, exist_ok=True)
        args.export_trig.write_text(export_trig(data.get("nanopublications") or []), encoding="utf-8")
    safe_print_json(rep)
    if not rep["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
