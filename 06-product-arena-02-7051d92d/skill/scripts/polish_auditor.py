#!/usr/bin/env python3
"""Sentence-level academic manuscript indexer and post-polishing conservation auditor
for Challenge 06 (Academic Language Polishing / product-arena-02-7051d92d).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional


SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z0-9\u4e00-\u9fff\[\\])")
ABBREV_DOT_RE = re.compile(r"\b(Fig|Eq|Ref|Sec|Vol|No|Dr|Prof|al|e\.g|i\.e|vs|ca)\.\s+", re.I)
NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_\[])([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?)(?![A-Za-z0-9_\]])")
CITE_RE = re.compile(r"(?:\[\d+(?:\s*[-–,]\s*\d+)*\]|\\cite\{[^}]+\})")
FIG_TAB_EQ_RE = re.compile(r"\b(Fig(?:ure)?\.?|Table|Eq(?:uation)?\.?)\s*\(?([A-Za-z]?\d+(?:\.\d+)?)\)?", re.I)

WEAK_HEDGES = re.compile(r"\b(may|might|could|suggests?|indicates?|appears?\s+to|likely|potentially|partially|under\s+these\s+conditions)\b", re.I)
STRONG_OVERCLAIMS = re.compile(r"\b(proves?|definitively|conclusively|undoubtedly|always|never|guaranteed|completely\s+eliminates?|dramatically|revolutionary|groundbreaking|game-changing)\b", re.I)
HYPE_OR_COLLOQUIAL = re.compile(r"\b(a\s+lot\s+of|very\s+good|super|huge|amazing|revolutionary|groundbreaking|obviously|needless\s+to\s+say)\b", re.I)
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


def _split_academic_sentences(text: str) -> List[str]:
    masked = ABBREV_DOT_RE.sub(lambda m: m.group(1) + "\u0001 ", text)
    return [s.replace("\u0001", ".").strip() for s in SENT_SPLIT_RE.split(masked) if s.strip()]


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


def _norm_ref_pairs(text: str) -> List[str]:
    pairs = []
    for kw, num in FIG_TAB_EQ_RE.findall(text):
        k = kw.lower().rstrip(".")
        norm_k = "fig" if k.startswith("fig") else ("table" if k.startswith("tab") else "eq")
        pairs.append(f"{norm_k}:{num}")
    return sorted(pairs)


def index_manuscript(input_path: Path) -> Dict[str, Any]:
    if not input_path.is_file():
        return {"status": "missing_file", "error": f"File not found: {input_path}"}
    raw = input_path.read_text(encoding="utf-8", errors="replace")
    paras = [re.sub(r"\s*\r?\n\s*", " ", p).strip() for p in re.split(r"\r?\n\s*\r?\n", raw.strip()) if p.strip()]
    sentences: List[Dict[str, Any]] = []
    s_idx = 0
    for p_idx, p in enumerate(paras, 1):
        for s in _split_academic_sentences(p):
            st = s.strip()
            if not st:
                continue
            s_idx += 1
            sentences.append({
                "sent_id": f"S{s_idx:03d}",
                "para_index": p_idx,
                "text": st,
                "numbers": NUM_TOKEN_RE.findall(st),
                "citations": CITE_RE.findall(st),
                "hedges": WEAK_HEDGES.findall(st),
                "hype_hits": HYPE_OR_COLLOQUIAL.findall(st),
            })
    return {
        "status": "ok" if sentences else "empty_manuscript",
        "source_file": str(input_path),
        "total_paragraphs": len(paras),
        "total_sentences": len(sentences),
        "sentences": sentences,
    }


def audit_polishing(result_path: Path, index_path: Optional[Path] = None, case_path: Optional[Path] = None) -> Dict[str, Any]:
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

    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: expected {cdata['case_id']!r}, got {res.get('case_id')!r}")
        for k in _extract_contract_keys(cdata):
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if not res.get("case_id"):
        errors.append("Missing 'case_id'.")
    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "human_review_list", "limitations")):
        errors.append("Missing honesty/uncertainty or human_review_list field.")

    edits = res.get("edits") or res.get("sentence_edits") or []
    polished_text = str(res.get("polished_text", "")).strip()
    if res.get("status") == "success":
        if not polished_text:
            errors.append("Missing 'polished_text' for status='success'.")
        if not isinstance(edits, list) or not edits:
            errors.append("Missing non-empty sentence-level 'edits' list for status='success'.")

    sent_map: Dict[str, str] = {}
    if index_path and index_path.is_file():
        idx_data = json.loads(index_path.read_text(encoding="utf-8"))
        sent_map = {s["sent_id"]: s["text"] for s in idx_data.get("sentences", [])}

    conservation_issues: List[Dict[str, Any]] = []
    hype_remaining: List[Dict[str, Any]] = []
    similarity_ratios: List[float] = []

    for ed in edits:
        if not isinstance(ed, dict):
            continue
        sid = str(ed.get("sent_id") or "")
        orig = str(ed.get("original") or "").strip()
        rev = str(ed.get("revised") or "").strip()
        if not orig or not rev:
            errors.append(f"{sid or 'edit'}: missing original or revised text.")
            continue
        if sent_map and sid and sid in sent_map and orig != sent_map[sid]:
            warnings.append(f"{sid}: 'original' does not match indexed manuscript sentence verbatim.")
        if orig != rev and (not ed.get("edit_type") or not ed.get("rationale")):
            errors.append(f"{sid}: modified sentence missing 'edit_type' or 'rationale'.")

        # Multiset number/unit conservation (catches duplicate drops & % drops!)
        c_orig = Counter(NUM_TOKEN_RE.findall(orig))
        c_rev = Counter(NUM_TOKEN_RE.findall(rev))
        if c_orig != c_rev:
            miss_num = list((c_orig - c_rev).elements())
            add_num = list((c_rev - c_orig).elements())
            conservation_issues.append({"sent_id": sid, "issue": "number_mismatch", "missing": miss_num, "added": add_num})

        miss_cite = [c for c in CITE_RE.findall(orig) if c not in CITE_RE.findall(rev)]
        if miss_cite:
            conservation_issues.append({"sent_id": sid, "issue": "citation_dropped", "missing": miss_cite})

        orig_refs = _norm_ref_pairs(orig)
        rev_refs = _norm_ref_pairs(rev)
        if orig_refs != rev_refs:
            conservation_issues.append({"sent_id": sid, "issue": "fig_tab_eq_mismatch", "orig": orig_refs, "revised": rev_refs})

        orig_hedges = WEAK_HEDGES.findall(orig)
        rev_hedges = WEAK_HEDGES.findall(rev)
        orig_strong = STRONG_OVERCLAIMS.findall(orig)
        rev_strong = STRONG_OVERCLAIMS.findall(rev)
        if len(rev_hedges) < len(orig_hedges):
            conservation_issues.append({"sent_id": sid, "issue": "hedging_weakened_or_removed", "orig_hedges": orig_hedges, "rev_hedges": rev_hedges})
        if len(rev_strong) > len(orig_strong):
            conservation_issues.append({"sent_id": sid, "issue": "epistemic_overclaim_added", "added_strong": rev_strong})

        hype = HYPE_OR_COLLOQUIAL.findall(rev)
        if hype:
            hype_remaining.append({"sent_id": sid, "phrases": hype})

        similarity_ratios.append(round(difflib.SequenceMatcher(None, orig, rev).ratio(), 3))

    glossary = res.get("glossary") or []
    term_mismatches: List[Dict[str, Any]] = []
    for g in glossary:
        if not isinstance(g, dict):
            continue
        pref = str(g.get("preferred") or g.get("term") or "").strip()
        for bad in (g.get("disallowed_variants") or g.get("avoid") or []):
            b = str(bad).strip()
            if not b:
                continue
            is_ascii = all(ord(c) < 128 for c in b)
            pat = (r"\b" + re.escape(b) + r"\b") if is_ascii else re.escape(b)
            if re.search(pat, polished_text, re.IGNORECASE):
                term_mismatches.append({"preferred": pref, "forbidden_variant_found": b})

    if conservation_issues:
        errors.append(f"{len(conservation_issues)} meaning/fact conservation violations detected.")
    if term_mismatches:
        errors.append(f"{len(term_mismatches)} inconsistent terminology variants found in polished_text.")
    if hype_remaining:
        warnings.append(f"{len(hype_remaining)} colloquial/hype phrases remain in revised sentences.")

    mean_sim = round(sum(similarity_ratios) / len(similarity_ratios), 4) if similarity_ratios else 1.0
    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "edits_checked": len(edits),
        "mean_minimal_edit_similarity": mean_sim,
        "conservation_issues": conservation_issues,
        "terminology_mismatches": term_mismatches,
        "hype_remaining": hype_remaining,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Index manuscript sentences or audit academic language polishing.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_idx = sub.add_parser("index")
    p_idx.add_argument("input_file", type=Path)
    p_idx.add_argument("--out", type=Path, required=True)

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--result", type=Path, required=True)
    p_aud.add_argument("--index", type=Path, default=None)
    p_aud.add_argument("--case", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_manuscript(args.input_file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": res.get("status"), "total_sentences": res.get("total_sentences", 0)})
    else:
        rep = audit_polishing(args.result, index_path=args.index, case_path=args.case)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
