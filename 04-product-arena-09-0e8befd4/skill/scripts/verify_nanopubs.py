#!/usr/bin/env python3
"""Controlled vocabulary, atomicity, whitespace-tolerant evidence reconciliation,
schema-consistency, and 4-graph TriG exporter for Nanopublications.

Non-blocking contract gate: exits 1 ONLY on real contract/JSON failures
(missing/invalid JSON, case_id mismatch/missing, missing explicit output_contract
required fields, invalid status). All heuristic/quality checks emit warnings
with exit 0 unless --strict is passed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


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
LIGATURE_TRANS = str.maketrans({
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u00a0": " ", "\u2009": " ", "\u200a": " ",
    "\u200b": "", "\ufeff": "", "\u00ad": "",
})
TYPE_MAP = {"string": str, "array": list, "object": dict, "boolean": bool, "integer": int, "number": (int, float)}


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


def _preclean(s: str) -> str:
    txt = unicodedata.normalize("NFKC", s.translate(LIGATURE_TRANS))
    txt = re.sub(r"([A-Za-z])-\s+([A-Za-z])", r"\1\2", txt)
    return re.sub(r"[\^_]\{([^}]*)\}", r"\1", txt)


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\u4e00-\u9fff.%±≤≥≈≠<>=\-]+", " ", _preclean(s))).strip().lower()


def _norm_compact(s: str) -> str:
    """Whitespace-agnostic normalization so JATS/PDF spacing differences never trigger false rejections."""
    return re.sub(r"[^\w\u4e00-\u9fff.%±≤≥≈≠<>=]+", "", _preclean(s)).lower()


def _reconcile_quote(quote: str, source_text: str) -> Tuple[bool, str]:
    nq_ws = _norm_ws(quote)
    if nq_ws and nq_ws in _norm_ws(source_text):
        return True, "exact_ws"
    nq_cmp = _norm_compact(quote)
    min_cmp = 4 if re.search(r"[\u4e00-\u9fff]", nq_cmp) else 6
    if len(nq_cmp) >= min_cmp and nq_cmp in _norm_compact(source_text):
        return True, "whitespace_tolerant"
    return False, "unmatched"


def _extract_contract_spec(case_data: Dict[str, Any]) -> Tuple[List[str], Dict[str, str]]:
    oc = case_data.get("output_contract")
    req_keys: List[str] = []
    prop_types: Dict[str, str] = {}
    if isinstance(oc, dict):
        props = oc.get("properties")
        if isinstance(props, dict):
            prop_types = {str(k): v["type"].lower() for k, v in props.items() if isinstance(v, dict) and isinstance(v.get("type"), str)}
        for k in ("required", "required_fields", "fields"):
            if isinstance(oc.get(k), list):
                req_keys = [str(x) for x in oc[k]]
                break
        if not req_keys:
            req_keys = [str(x) for x in props.keys()] if isinstance(props, dict) else [str(k) for k in oc.keys() if str(k) not in {"type", "format", "description", "title", "$schema", "additionalProperties"}]
    elif isinstance(oc, list):
        req_keys = [str(x) for x in oc]
    return req_keys, prop_types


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
    """Serialize nanopublications to valid TriG-style 4-graph RDF (Head/Assertion/Provenance/Pubinfo)."""
    blocks = [
        "@prefix : <http://example.org/nanopub/> .",
        "@prefix np: <http://www.nanopub.org/nschema#> .",
        "@prefix prov: <http://www.w3.org/ns/prov#> .",
        "@prefix sio: <http://semanticscience.org/resource/> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for idx, np in enumerate(nanopubs, 1):
        if not isinstance(np, dict):
            continue
        np_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(np.get("nanopub_id", f"np_{idx}")))
        assertion = np.get("assertion") if isinstance(np.get("assertion"), dict) else {}
        prov = np.get("provenance") if isinstance(np.get("provenance"), dict) else {}
        pub = np.get("pubinfo") if isinstance(np.get("pubinfo"), dict) else {}
        subj = _trig_escape(str(assertion.get("subject", "")))
        rel = _trig_escape(str(assertion.get("relation", "")))
        obj = _trig_escape(str(assertion.get("object", "")))
        stmt = _trig_escape(str(assertion.get("statement", "")))
        quote = _trig_escape(str(prov.get("evidence_quote", "")))
        src_id = _trig_escape(str(pub.get("paper_id") or pub.get("doi") or "unreported"))
        yr = _trig_escape(str(pub.get("year", "unreported")))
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
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}

    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root must be JSON object."], "warnings": []}

    # --- Hard contract/JSON gates (exit 1 in default mode) ---
    req_keys: List[str] = []
    prop_types: Dict[str, str] = {}
    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: expected {cdata['case_id']!r}, got {res.get('case_id')!r}")
        req_keys, prop_types = _extract_contract_spec(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if not res.get("case_id"):
        errors.append("Missing 'case_id'.")
    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")

    # --- Quality & heuristic checks (warnings in default mode, errors under --strict) ---
    diag_target = errors if strict else warnings

    for pk, ptype in prop_types.items():
        if pk in res and ptype in TYPE_MAP:
            val = res[pk]
            if (ptype in ("integer", "number") and isinstance(val, bool)) or not isinstance(val, TYPE_MAP[ptype]):
                diag_target.append(f"schema-consistency: field {pk!r} has type {type(val).__name__}, expected {ptype!r}.")

    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        diag_target.append("Missing honesty/uncertainty field ('uncertainty', 'uncertainties', or 'limitations').")

    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & {"nanopublications", "nanopubs", "assertions"})

    para_map: Dict[str, str] = {}
    if source_index_path and source_index_path.is_file():
        sidx = json.loads(source_index_path.read_text(encoding="utf-8"))
        for p in sidx.get("paragraphs", []):
            para_map[p["para_id"]] = p["text"]

    nanopubs_raw = res.get("nanopublications")
    if nanopubs_raw is None:
        nanopubs_raw = res.get("nanopubs") if res.get("nanopubs") is not None else res.get("assertions")
    if nanopubs_raw is None:
        nanopubs: List[Any] = []
    elif not isinstance(nanopubs_raw, list):
        diag_target.append("'nanopublications' must be a list.")
        nanopubs = []
    else:
        nanopubs = nanopubs_raw

    if res.get("status") == "success" and not nanopubs and enforce_default_schema:
        diag_target.append("status='success' but 'nanopublications' is empty.")

    all_corpus = " ".join(para_map.values()) if para_map else ""
    seen_signatures: Dict[str, str] = {}
    duplicate_pairs: List[Dict[str, str]] = []
    overbroad_ids: List[str] = []
    reconcile_stats = {"exact_ws": 0, "whitespace_tolerant": 0, "unmatched": 0}

    for idx, np in enumerate(nanopubs):
        if not isinstance(np, dict):
            diag_target.append(f"nanopublications[{idx}] is not an object.")
            continue
        np_id = str(np.get("nanopub_id") or f"idx_{idx}")
        asrt, prov, pub = np.get("assertion"), np.get("provenance"), np.get("pubinfo")
        if not isinstance(asrt, dict) or not isinstance(prov, dict) or not isinstance(pub, dict):
            diag_target.append(f"{np_id}: must separate 'assertion', 'provenance', and 'pubinfo' objects.")
        asrt = asrt if isinstance(asrt, dict) else {}
        prov = prov if isinstance(prov, dict) else {}
        pub = pub if isinstance(pub, dict) else {}

        subj = str(asrt.get("subject", "")).strip()
        rel = str(asrt.get("relation", "")).strip()
        obj = str(asrt.get("object", "")).strip()
        stmt = str(asrt.get("statement", "")).strip()

        if not subj or not rel or not obj or not stmt:
            diag_target.append(f"{np_id}: assertion missing subject/relation/object/statement.")
        elif rel not in CONTROLLED_RELATIONS:
            diag_target.append(f"{np_id}: relation {rel!r} not in controlled vocabulary {sorted(CONTROLLED_RELATIONS)}")

        if len(stmt.split()) > 45 or OVERBROAD_CONJ_RE.search(stmt):
            overbroad_ids.append(np_id)
            warnings.append(f"{np_id}: statement may bundle multiple atomic claims ({len(stmt.split())} words).")

        pid = prov.get("para_id")
        quote = str(prov.get("evidence_quote", "")).strip()
        ev_type = prov.get("evidence_type")
        has_cjk = bool(re.search(r"[\u4e00-\u9fff]", quote))
        min_qlen = 5 if has_cjk else 12
        if not quote or len(quote) < min_qlen:
            diag_target.append(f"{np_id}: missing minimal evidence_quote.")
        if ev_type and ev_type not in VALID_EVIDENCE_TYPES:
            warnings.append(f"{np_id}: unknown evidence_type={ev_type!r}.")
        if not (pid or prov.get("page") is not None or prov.get("section")):
            diag_target.append(f"{np_id}: provenance missing location (para_id/page/section).")

        if para_map and pid:
            if pid not in para_map:
                diag_target.append(f"{np_id}: provenance para_id={pid!r} not found in source index.")
            elif quote:
                ok, mode = _reconcile_quote(quote, para_map[pid])
                if not ok and all_corpus:
                    ok, mode = _reconcile_quote(quote, all_corpus)
                reconcile_stats[mode] += 1
                if not ok:
                    diag_target.append(f"{np_id}: evidence_quote does not reconcile with {pid}.")
        elif all_corpus and quote:
            ok, mode = _reconcile_quote(quote, all_corpus)
            reconcile_stats[mode] += 1
            if not ok:
                diag_target.append(f"{np_id}: evidence_quote does not appear anywhere in indexed source text.")

        if not (pub.get("paper_id") or pub.get("title") or pub.get("doi")):
            diag_target.append(f"{np_id}: pubinfo missing source paper identifier (paper_id/title/doi).")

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
        "reconciliation_summary": reconcile_stats,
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
    parser.add_argument("--strict", action="store_true", help="Promote heuristic/quality checks to blocking errors.")
    args = parser.parse_args()

    rep = verify_nanopubs(args.result, source_index_path=args.source_index, case_path=args.case, strict=args.strict)
    if args.export_trig and args.result.is_file():
        data = json.loads(args.result.read_text(encoding="utf-8"))
        nps = data.get("nanopublications") or data.get("nanopubs") or data.get("assertions") or []
        args.export_trig.parent.mkdir(parents=True, exist_ok=True)
        args.export_trig.write_text(export_trig(nps), encoding="utf-8")
    safe_print_json(rep)
    if not rep["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
