#!/usr/bin/env python3
"""Multi-format manuscript indexer (txt/md/tex/docx/pdf/json/dir), pre-polish diagnostic
(Chinglish, hype, undefined acronyms, US/UK & hyphenation drift), post-polishing
conservation auditor, and editable Markdown/diff exporter for Challenge 06
(product-arena-02-7051d92d).
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z0-9\u4e00-\u9fff\[\\])")
ABBREV_DOT_RE = re.compile(r"\b(Fig|Eq|Ref|Sec|Vol|No|Dr|Prof|al|e\.g|i\.e|vs|ca)\.\s+", re.I)
NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_\[])([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?)(?![A-Za-z0-9_\]])")
CITE_RE = re.compile(r"(?:\[\d+(?:\s*[-–,]\s*\d+)*\]|\\cite[tp]?\*?(?:\[[^\]]*\])?\{[^}]+\})")
FIG_TAB_EQ_RE = re.compile(r"\b(Fig(?:ure)?\.?|Table|Eq(?:uation)?\.?)\s*\(?([A-Za-z]?\d+(?:\.\d+)?)\)?", re.I)

WEAK_HEDGES_EN = re.compile(
    r"\b(may|might|could|suggests?|indicates?|appears?\s+to|seems?\s+to|likely|potentially|partially|tentatively|tends?\s+to|under\s+these\s+conditions|in\s+part)\b",
    re.I,
)
WEAK_HEDGES_ZH = re.compile(r"(可能|或许|提示|倾向于|在一定程度上|尚需|有待进一步|初步表明|看似)")
STRONG_OVERCLAIMS = re.compile(
    r"(?:\b(?:proves?|definitively|conclusively|undoubtedly|always|never|guaranteed|completely\s+eliminates?|dramatically|revolutionary|groundbreaking|game-changing)\b"
    r"|绝对|毫无保留地证明|彻底消除|颠覆性|开创性先河|永远|从不)",
    re.I,
)
HYPE_OR_COLLOQUIAL = re.compile(
    r"\b(a\s+lot\s+of|very\s+good|super|huge|amazing|revolutionary|groundbreaking|obviously|needless\s+to\s+say|kind\s+of|sort\s+of|very\s+much)\b",
    re.I,
)
CHINGLISH_RE = re.compile(
    r"\b(with\s+the\s+rapid\s+development\s+of|in\s+recent\s+years,?\s+more\s+and\s+more|play\s+an\s+important\s+role\s+in|make\s+a\s+great\s+contribution\s+to|"
    r"according\s+to\s+the\s+above\s+analysis|at\s+the\s+present\s+stage|in\s+order\s+to\s+achieve\s+the\s+purpose\s+of|can\s+be\s+able\s+to|draw\s+a\s+conclusion\s+that|"
    r"has\s+attracted\s+wide(?:spread)?\s+attention|how\s+to\s+solve\s+this\s+problem\s+is)\b",
    re.I,
)

ACRONYM_RE = re.compile(r"\b([A-Z]{2,}[A-Z0-9-]*)\b")
COMMON_KNOWN_ACRONYMS = {
    "MAE", "RMSE", "MSE", "AUC", "ROC", "CPU", "GPU", "TPU", "RAM", "API", "URL", "URI",
    "PDF", "XML", "HTML", "JSON", "CSV", "TSV", "LLM", "NLP", "DNA", "RNA", "PCR", "NMR",
    "MRI", "CT", "XRD", "SEM", "TEM", "XPS", "FTIR", "DFT", "MD", "MC", "AI", "ML", "DL",
    "USA", "UK", "EU", "UN", "IEEE", "ACM", "SI", "SD", "SE", "CI", "ANOVA", "PH", "UV",
}

US_UK_PAIRS: List[Tuple[str, str]] = [
    ("analyze", "analyse"),
    ("analyzing", "analysing"),
    ("behavior", "behaviour"),
    ("center", "centre"),
    ("color", "colour"),
    ("favorite", "favourite"),
    ("labor", "labour"),
    ("modeling", "modelling"),
    ("optimize", "optimise"),
    ("optimization", "optimisation"),
    ("parameterize", "parameterise"),
    ("summarize", "summarise"),
    ("utilize", "utilise"),
]
HYPHEN_PAIRS: List[Tuple[str, str]] = [
    ("real-time", "real time"),
    ("end-to-end", "end to end"),
    ("large-scale", "large scale"),
    ("high-resolution", "high resolution"),
    ("well-known", "well known"),
    ("state-of-the-art", "state of the art"),
    ("long-term", "long term"),
]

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


def _norm_numbers_for_audit(text: str) -> Counter:
    # Normalize "12.5 %" or "12.5\%" -> "12.5%" so fixing whitespace/LaTeX typos never falsely fails number conservation
    normed = re.sub(r"(\d)\s+%", r"\1%", text)
    normed = re.sub(r"(\d)\s*\\%", r"\1%", normed)
    return Counter(NUM_TOKEN_RE.findall(normed))


def _norm_ref_pairs(text: str) -> List[str]:
    pairs = []
    for kw, num in FIG_TAB_EQ_RE.findall(text):
        k = kw.lower().rstrip(".")
        norm_k = "fig" if k.startswith("fig") else ("table" if k.startswith("tab") else "eq")
        pairs.append(f"{norm_k}:{num}")
    return sorted(pairs)


def _count_hedges(text: str) -> List[str]:
    return WEAK_HEDGES_EN.findall(text) + WEAK_HEDGES_ZH.findall(text)


def _extract_docx_paragraphs(docx_path: Path) -> List[str]:
    paras: List[str] = []
    with zipfile.ZipFile(docx_path) as zf:
        if "word/document.xml" not in zf.namelist():
            return paras
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    for p_el in root.iter():
        if p_el.tag.rsplit("}", 1)[-1] == "p":
            txt = "".join(t.text or "" for t in p_el.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
            if txt:
                paras.append(txt)
    return paras


def _extract_pdf_paragraphs(pdf_path: Path) -> List[str]:
    if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
        try:
            import pymupdf as fitz  # type: ignore
        except ImportError:
            import fitz  # type: ignore
        doc = fitz.open(str(pdf_path))
        if doc.is_encrypted and not doc.authenticate(""):
            doc.close()
            raise PermissionError("PDF is password-encrypted.")
        paras: List[str] = []
        for pno in range(len(doc)):
            for b in doc[pno].get_text("blocks", sort=True):
                if len(b) >= 7 and b[6] == 0:
                    t = re.sub(r"\s+", " ", (b[4] or "").replace("-\n", "").replace("\n", " ")).strip()
                    if t:
                        paras.append(t)
        doc.close()
        return paras
    if shutil.which("pdftotext"):
        proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr)
        return [re.sub(r"\s*\r?\n\s*", " ", p).strip() for p in re.split(r"\r?\n\s*\r?\n", proc.stdout.strip()) if p.strip()]
    raise RuntimeError("No PDF text backend available.")


def _extract_json_paragraphs(json_path: Path) -> List[str]:
    data = json.loads(json_path.read_text(encoding="utf-8", errors="replace"))
    paras: List[str] = []

    def pull(obj: Any) -> None:
        if isinstance(obj, str) and obj.strip():
            for p in re.split(r"\r?\n\s*\r?\n", obj.strip()):
                c = re.sub(r"\s*\r?\n\s*", " ", p).strip()
                if c:
                    paras.append(c)
        elif isinstance(obj, list):
            for it in obj:
                if isinstance(it, dict):
                    for k in ("text", "original", "content", "paragraph", "sentence", "manuscript"):
                        if isinstance(it.get(k), str) and it[k].strip():
                            pull(it[k])
                            break
                elif isinstance(it, str):
                    pull(it)
        elif isinstance(obj, dict):
            for k in ("manuscript", "draft", "source_text", "text", "original_text", "content", "paragraphs", "sections", "sentences"):
                if k in obj and obj[k]:
                    pull(obj[k])

    if isinstance(data, dict) and any(k in data for k in ("manuscript", "draft", "source_text", "original_text", "text", "paragraphs", "sections", "sentences", "body", "prompt")):
        pull(data)
    elif isinstance(data, list):
        pull(data)
    return paras


def _collect_paragraphs_from_source(input_path: Path) -> Tuple[List[str], List[str], Optional[str]]:
    if not input_path.exists():
        return [], [], "missing_file"
    files: List[Path] = []
    if input_path.is_dir():
        candidates = sorted(
            p for p in input_path.rglob("*")
            if p.is_file()
            and p.name not in ("case.json", "task.md", "resources.yaml")
            and p.suffix.lower() in (".md", ".txt", ".tex", ".docx", ".pdf", ".json")
        )
        if not candidates:
            for fb in ("case.json", "task.md"):
                if (input_path / fb).is_file():
                    candidates.append(input_path / fb)
        files = candidates
    else:
        files = [input_path]

    paras: List[str] = []
    used_files: List[str] = []
    for fp in files:
        suf = fp.suffix.lower()
        try:
            if suf == ".docx":
                pts = _extract_docx_paragraphs(fp)
            elif suf == ".pdf":
                pts = _extract_pdf_paragraphs(fp)
            elif suf == ".json":
                pts = _extract_json_paragraphs(fp)
            else:
                raw = fp.read_text(encoding="utf-8", errors="replace")
                pts = [re.sub(r"\s*\r?\n\s*", " ", p).strip() for p in re.split(r"\r?\n\s*\r?\n", raw.strip()) if p.strip()]
            if pts:
                used_files.append(fp.name)
                paras.extend(pts)
        except Exception as exc:
            return [], used_files, f"parse_failed ({fp.name}: {exc})"
    return paras, used_files, None


def index_manuscript(input_path: Path) -> Dict[str, Any]:
    paras, used_files, err_flag = _collect_paragraphs_from_source(input_path)
    if err_flag == "missing_file":
        return {"status": "missing_file", "error": f"Path not found: {input_path}"}
    if err_flag:
        return {"status": "parse_failed", "error": err_flag}

    sentences: List[Dict[str, Any]] = []
    defined_acronyms = set(COMMON_KNOWN_ACRONYMS)
    undefined_acronyms: Dict[str, str] = {}
    chinglish_hits: List[Dict[str, Any]] = []

    s_idx = 0
    for p_idx, p in enumerate(paras, 1):
        for s in _split_academic_sentences(p):
            st = s.strip()
            if not st:
                continue
            s_idx += 1
            sid = f"S{s_idx:03d}"

            for m_def in re.finditer(r"\b[A-Za-z][A-Za-z\s-]{3,60}\(([A-Z]{2,}[A-Z0-9-]*)\)", st):
                defined_acronyms.add(m_def.group(1))
            for m_acr in ACRONYM_RE.finditer(st):
                ac = m_acr.group(1)
                if ac not in defined_acronyms and ac not in undefined_acronyms and len(ac) <= 8:
                    undefined_acronyms[ac] = sid

            ch_hits = CHINGLISH_RE.findall(st)
            if ch_hits:
                chinglish_hits.append({"sent_id": sid, "phrases": ch_hits})

            sentences.append({
                "sent_id": sid,
                "para_index": p_idx,
                "text": st,
                "numbers": list(_norm_numbers_for_audit(st).elements()),
                "citations": CITE_RE.findall(st),
                "fig_tab_eq": _norm_ref_pairs(st),
                "hedges": _count_hedges(st),
                "hype_hits": HYPE_OR_COLLOQUIAL.findall(st),
                "chinglish_hits": ch_hits,
            })

    full_text = "\n".join(paras)
    style_inconsistencies: List[Dict[str, Any]] = []
    for us, uk in US_UK_PAIRS:
        has_us = bool(re.search(r"\b" + us + r"\b", full_text, re.I))
        has_uk = bool(re.search(r"\b" + uk + r"\b", full_text, re.I))
        if has_us and has_uk:
            style_inconsistencies.append({"type": "us_uk_mix", "us": us, "uk": uk})
    for hy, sp in HYPHEN_PAIRS:
        has_hy = bool(re.search(r"\b" + re.escape(hy) + r"\b", full_text, re.I))
        has_sp = bool(re.search(r"\b" + re.escape(sp) + r"\b", full_text, re.I))
        if has_hy and has_sp:
            style_inconsistencies.append({"type": "hyphenation_mix", "hyphenated": hy, "open": sp})

    return {
        "status": "ok" if sentences else "empty_manuscript",
        "source_file": str(input_path),
        "files_indexed": used_files,
        "total_paragraphs": len(paras),
        "total_sentences": len(sentences),
        "chinglish_or_wordy_hits": chinglish_hits,
        "undefined_acronyms": [{"acronym": k, "first_seen": v} for k, v in undefined_acronyms.items()],
        "style_inconsistencies": style_inconsistencies,
        "sentences": sentences,
    }


def _first_nonempty(res: Dict[str, Any], keys: Tuple[str, ...], default: Any) -> Any:
    for k in keys:
        val = res.get(k)
        if val not in (None, "", []):
            return val
    return default


def audit_polishing(
    result_path: Path,
    index_path: Optional[Path] = None,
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
    if not any(k in res for k in ("uncertainty", "uncertainties", "human_review_list", "limitations")):
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "human_review_list", "limitations")):
            errors.append("Missing honesty/uncertainty or human_review_list field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' or 'human_review_list' field.")

    default_struct_keys = {"edits", "polished_text", "glossary"}
    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & default_struct_keys)

    edits = _first_nonempty(res, ("edits", "sentence_edits", "edit_log", "revision_list", "revisions"), [])
    if not isinstance(edits, list):
        edits = []
    polished_text = str(_first_nonempty(res, ("polished_text", "revised_text", "polished_manuscript", "output_text"), "")).strip()
    if res.get("status") == "success":
        if not polished_text:
            if enforce_default_schema:
                errors.append("Missing non-empty polished manuscript text for status='success'.")
            else:
                warnings.append("No default 'polished_text' key provided (ok under custom output_contract).")
        if not edits:
            if enforce_default_schema:
                errors.append("Missing non-empty sentence-level 'edits' list for status='success'.")
            else:
                warnings.append("No default 'edits' list provided (ok under custom output_contract).")

    sent_map: Dict[str, str] = {}
    if index_path and index_path.is_file():
        idx_data = json.loads(index_path.read_text(encoding="utf-8"))
        sent_map = {s["sent_id"]: s["text"] for s in idx_data.get("sentences", [])}

    conservation_issues: List[Dict[str, Any]] = []
    hedge_warnings: List[Dict[str, Any]] = []
    hype_remaining: List[Dict[str, Any]] = []
    similarity_ratios: List[float] = []

    for ed in edits:
        if not isinstance(ed, dict):
            continue
        sid = str(ed.get("sent_id") or "")
        orig = str(ed.get("original") or "").strip()
        rev = str(ed.get("revised") or ed.get("polished") or "").strip()
        if not orig or not rev:
            errors.append(f"{sid or 'edit'}: missing original or revised text.")
            continue
        if sent_map and sid and sid in sent_map and orig != sent_map[sid]:
            warnings.append(f"{sid}: 'original' does not match indexed manuscript sentence verbatim.")
        if orig != rev and (not ed.get("edit_type") or not ed.get("rationale")):
            errors.append(f"{sid}: modified sentence missing 'edit_type' or 'rationale'.")

        c_orig = _norm_numbers_for_audit(orig)
        c_rev = _norm_numbers_for_audit(rev)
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

        orig_hedges = _count_hedges(orig)
        rev_hedges = _count_hedges(rev)
        orig_strong = STRONG_OVERCLAIMS.findall(orig)
        rev_strong = STRONG_OVERCLAIMS.findall(rev)
        if orig_hedges and not rev_hedges:
            conservation_issues.append({"sent_id": sid, "issue": "all_hedging_stripped", "orig_hedges": orig_hedges})
        elif len(orig_hedges) >= 2 and 1 <= len(rev_hedges) < len(orig_hedges):
            hedge_warnings.append({"sent_id": sid, "note": "redundant_hedges_condensed", "orig_hedges": orig_hedges, "rev_hedges": rev_hedges})
        if len(rev_strong) > len(orig_strong):
            conservation_issues.append({"sent_id": sid, "issue": "epistemic_overclaim_added", "added_strong": rev_strong})

        hype = HYPE_OR_COLLOQUIAL.findall(rev)
        if hype:
            hype_remaining.append({"sent_id": sid, "phrases": hype})

        similarity_ratios.append(round(difflib.SequenceMatcher(None, orig, rev).ratio(), 3))

    glossary = _first_nonempty(res, ("glossary", "terminology", "term_table"), [])
    term_mismatches: List[Dict[str, Any]] = []
    for g in glossary:
        if not isinstance(g, dict):
            continue
        pref = str(g.get("preferred") or g.get("term") or g.get("target") or "").strip()
        for bad in (g.get("disallowed_variants") or g.get("avoid") or g.get("variants") or []):
            b = str(bad).strip()
            if not b or b.lower() == pref.lower():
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
    if hedge_warnings:
        warnings.append(f"{len(hedge_warnings)} sentences condensed multiple hedges into fewer qualifiers (review clarity).")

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


def export_diff_artifacts(result_path: Path, out_dir: Path) -> Dict[str, Any]:
    """Write human-editable polished_manuscript.md and sentence-by-sentence revision_diff.md."""
    res = json.loads(result_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    polished = str(_first_nonempty(res, ("polished_text", "revised_text", "polished_manuscript", "output_text"), "")).strip()
    edits = _first_nonempty(res, ("edits", "sentence_edits", "edit_log", "revision_list", "revisions"), []) or []
    glossary = _first_nonempty(res, ("glossary", "terminology", "term_table"), []) or []

    ms_path = out_dir / "polished_manuscript.md"
    ms_path.write_text((polished + "\n") if polished else "", encoding="utf-8")

    lines = ["# Academic Polishing Diff & Rationale Report", ""]
    if glossary:
        lines.extend(["## Locked Terminology Glossary", "", "| Preferred Term | Unified/Avoided Variants | Note |", "|---|---|---|"])
        for g in glossary:
            if isinstance(g, dict):
                pref = str(g.get("preferred") or g.get("term") or "")
                bad = ", ".join(str(x) for x in (g.get("disallowed_variants") or g.get("avoid") or []))
                note = str(g.get("note") or "")
                lines.append(f"| {pref} | {bad} | {note} |")
        lines.append("")

    lines.extend(["## Sentence-Level Revisions", "", "| ID | Edit Type | Original | Revised | Rationale | Risk |", "|---|---|---|---|---|---|"])
    for ed in edits:
        if isinstance(ed, dict):
            sid = str(ed.get("sent_id") or "-")
            et = str(ed.get("edit_type") or "-")
            orig = str(ed.get("original") or "").replace("|", "\\|").replace("\n", " ")
            rev = str(ed.get("revised") or ed.get("polished") or "").replace("|", "\\|").replace("\n", " ")
            rat = str(ed.get("rationale") or "").replace("|", "\\|").replace("\n", " ")
            rf = str(ed.get("risk_flag") or "none")
            lines.append(f"| {sid} | {et} | {orig} | {rev} | {rat} | {rf} |")

    diff_path = out_dir / "revision_diff.md"
    diff_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"polished_manuscript": str(ms_path), "revision_diff": str(diff_path), "edits_exported": len(edits)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-format manuscript indexer, academic polishing auditor, and Markdown diff exporter.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_idx = sub.add_parser("index")
    p_idx.add_argument("input_path", type=Path)
    p_idx.add_argument("--out", type=Path, required=True)

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--result", type=Path, required=True)
    p_aud.add_argument("--index", type=Path, default=None)
    p_aud.add_argument("--case", type=Path, default=None)
    p_aud.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    p_exp = sub.add_parser("export-diff")
    p_exp.add_argument("--result", type=Path, required=True)
    p_exp.add_argument("--out-dir", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_manuscript(args.input_path)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({
            "status": res.get("status"),
            "total_sentences": res.get("total_sentences", 0),
            "chinglish_hits": len(res.get("chinglish_or_wordy_hits", [])),
            "undefined_acronyms": len(res.get("undefined_acronyms", [])),
            "style_inconsistencies": len(res.get("style_inconsistencies", [])),
        })
    elif args.cmd == "audit":
        rep = audit_polishing(args.result, index_path=args.index, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)
    else:
        safe_print_json(export_diff_artifacts(args.result, args.out_dir))


if __name__ == "__main__":
    main()
