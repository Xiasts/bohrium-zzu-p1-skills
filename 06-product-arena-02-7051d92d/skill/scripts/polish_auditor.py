#!/usr/bin/env python3
"""Multi-format manuscript indexer (txt/md/tex/docx/pdf/json/dir), 3-way route
detector, recomputable document-level conservation checker (verify_claim),
non-blocking contract auditor, and clean Markdown/diff exporter for Challenge 06.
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
from typing import Any, Dict, List, Optional, Set, Tuple


SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z0-9\u4e00-\u9fff\[\\])")
ABBREV_DOT_RE = re.compile(r"\b(Fig|Eq|Ref|Sec|Vol|No|Dr|Prof|al|e\.g|i\.e|vs|ca)\.\s+", re.I)
NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_\[])([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?)(?![A-Za-z0-9_\]])")
NUM_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_\[])([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*"
    r"(%|kg|g|mg|ug|µg|km|m|cm|mm|um|µm|nm|s|ms|us|µs|ns|min|h|hr|hrs|Hz|kHz|MHz|GHz|K|°C|C|F|eV|keV|MeV|GeV|V|mV|A|mA|W|kW|MW|Pa|kPa|MPa|GPa|mol|mmol|M|mM|KB|MB|GB|TB|bps|kbps|Mbps|Gbps|fps|dpi|ppm|ppb)\b"
)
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
REBUTTAL_HINT_RE = re.compile(
    r"(?:^|\n)\s*(?:#{1,4}\s*)?(?:Reviewer\s*#?\d*|Referee\s*#?\d*|Comment\s*\d*|Response\s*to\s*Reviewer|审稿人|审稿意见|回复)\b",
    re.I,
)
IN_BODY_COMPARISON_RE = re.compile(
    r"(?im)^(?:#{1,4}\s*|\*\*)?(?:before\s*(?:vs\.?|and|&)\s*after|original\s*(?:vs\.?|and)\s*(?:revised|polished)|"
    r"key\s*improvements|improvement\s*summary|meta\s*gain|polishing\s*summary|"
    r"润色前后对比|修改前后对比|改动说明|增益总结)\b"
)

BLACKLIST_FILENAMES = {"case.json", "task.md", "resources.yaml", "prompt.md", "instructions.md", "instruction.md"}
PROMPT_FINGERPRINT_RE = re.compile(
    r"(?:output_contract|required_fields|/app/output/result\.json|/input/case\.json|##\s*Output\s*Requirements|##\s*Deliverables|##\s*Task\s*Instructions)",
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
    ("analyze", "analyse"), ("analyzing", "analysing"), ("behavior", "behaviour"),
    ("center", "centre"), ("color", "colour"), ("favorite", "favourite"),
    ("labor", "labour"), ("modeling", "modelling"), ("optimize", "optimise"),
    ("optimization", "optimisation"), ("parameterize", "parameterise"),
    ("summarize", "summarise"), ("utilize", "utilise"),
]
HYPHEN_PAIRS: List[Tuple[str, str]] = [
    ("real-time", "real time"), ("end-to-end", "end to end"), ("large-scale", "large scale"),
    ("high-resolution", "high resolution"), ("well-known", "well known"),
    ("state-of-the-art", "state of the art"), ("long-term", "long term"),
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


def _looks_like_prompt_boilerplate(text: str) -> bool:
    return len(PROMPT_FINGERPRINT_RE.findall(text[:4000])) >= 2


def _strip_boilerplate_lines(text: str) -> str:
    kept: List[str] = []
    for para in re.split(r"\r?\n\s*\r?\n", text.strip()):
        if not PROMPT_FINGERPRINT_RE.search(para):
            kept.append(para)
    return "\n\n".join(kept)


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
    normed = re.sub(r"(\d)\s+%", r"\1%", text)
    normed = re.sub(r"(\d)\s*\\%", r"\1%", normed)
    return Counter(NUM_TOKEN_RE.findall(normed))


def _norm_num_units(text: str) -> Counter:
    normed = re.sub(r"(\d)\s*\\%", r"\1%", text)
    pairs = [f"{m.group(1)}{m.group(2)}" if m.group(2) == "%" else f"{m.group(1)} {m.group(2)}" for m in NUM_UNIT_RE.finditer(normed)]
    return Counter(pairs)


def _extract_citation_tokens(text: str) -> Counter:
    tokens: List[str] = []
    for raw in CITE_RE.findall(text):
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1]
            for part in re.split(r"\s*,\s*", inner):
                p = part.strip()
                m_rng = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", p)
                if m_rng:
                    a, b = int(m_rng.group(1)), int(m_rng.group(2))
                    if 0 < a <= b and b - a <= 50:
                        tokens.extend(f"[{n}]" for n in range(a, b + 1))
                        continue
                if p.isdigit():
                    tokens.append(f"[{p}]")
                elif p:
                    tokens.append(f"[{p}]")
        else:
            m_cmd = re.search(r"\{([^}]+)\}", raw)
            if m_cmd:
                for k in m_cmd.group(1).split(","):
                    if k.strip():
                        tokens.append(f"cite:{k.strip()}")
            else:
                tokens.append(raw)
    return Counter(tokens)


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
        root = ET.fromstring(zf.read("word/document.xml"))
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
            cleaned = _strip_boilerplate_lines(obj) if _looks_like_prompt_boilerplate(obj) else obj.strip()
            for p in re.split(r"\r?\n\s*\r?\n", cleaned.strip()):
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
            for k in ("manuscript", "draft", "source_text", "original_text", "text", "content", "paragraphs", "sections", "sentences", "body"):
                if k in obj and obj[k]:
                    pull(obj[k])

    if isinstance(data, dict) and any(k in data for k in ("manuscript", "draft", "source_text", "original_text", "text", "paragraphs", "sections", "sentences", "body")):
        pull(data)
    elif isinstance(data, list):
        pull(data)
    return paras


def _collect_paragraphs_from_source(input_path: Path) -> Tuple[List[str], List[str], List[str], Optional[str]]:
    if not input_path.exists():
        return [], [], [], "missing_file"
    excluded: List[str] = []
    files: List[Path] = []
    if input_path.is_dir():
        for p in sorted(input_path.rglob("*")):
            if not p.is_file():
                continue
            if p.name.lower() in BLACKLIST_FILENAMES:
                excluded.append(p.name)
                continue
            if p.suffix.lower() not in (".md", ".txt", ".tex", ".docx", ".pdf", ".json"):
                continue
            if p.suffix.lower() in (".md", ".txt"):
                head = p.read_text(encoding="utf-8", errors="replace")
                if _looks_like_prompt_boilerplate(head):
                    excluded.append(f"{p.name}(boilerplate)")
                    continue
            files.append(p)
        if not files:
            # Explicit fallback only when zero material files exist
            for fb in ("case.json", "task.md"):
                fp = input_path / fb
                if fp.is_file():
                    files.append(fp)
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
                if fp.name.lower() in BLACKLIST_FILENAMES and _looks_like_prompt_boilerplate(raw):
                    raw = _strip_boilerplate_lines(raw)
                pts = [re.sub(r"\s*\r?\n\s*", " ", p).strip() for p in re.split(r"\r?\n\s*\r?\n", raw.strip()) if p.strip()]
            if pts:
                used_files.append(fp.name)
                paras.extend(pts)
        except Exception as exc:
            return [], used_files, excluded, f"parse_failed ({fp.name}: {exc})"
    return paras, used_files, excluded, None


def _detect_route(paras: List[str], sentences: List[Dict[str, Any]], input_path: Path) -> str:
    full = "\n".join(paras)
    if REBUTTAL_HINT_RE.search(full):
        return "rebuttal_or_mixed"
    if input_path.is_dir() and (input_path / "case.json").is_file():
        try:
            cd = json.loads((input_path / "case.json").read_text(encoding="utf-8", errors="replace"))
            reg = str(cd.get("target_register") or cd.get("genre") or "").lower()
            if "rebuttal" in reg or "review" in reg:
                return "rebuttal_or_mixed"
        except Exception:
            pass
    if len(sentences) <= 8 and len(paras) <= 3:
        return "short_excerpt"
    return "full_section"


def index_manuscript(input_path: Path) -> Dict[str, Any]:
    paras, used_files, excluded, err_flag = _collect_paragraphs_from_source(input_path)
    if err_flag == "missing_file":
        return {"status": "missing_file", "error": f"Path not found: {input_path}"}
    if err_flag:
        return {"status": "parse_failed", "error": err_flag}

    sentences: List[Dict[str, Any]] = []
    defined_acronyms: Set[str] = set(COMMON_KNOWN_ACRONYMS)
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

    full_text = "\n\n".join(paras)
    style_inconsistencies: List[Dict[str, Any]] = []
    for us, uk in US_UK_PAIRS:
        if re.search(r"\b" + us + r"\b", full_text, re.I) and re.search(r"\b" + uk + r"\b", full_text, re.I):
            style_inconsistencies.append({"type": "us_uk_mix", "us": us, "uk": uk})
    for hy, sp in HYPHEN_PAIRS:
        if re.search(r"\b" + re.escape(hy) + r"\b", full_text, re.I) and re.search(r"\b" + re.escape(sp) + r"\b", full_text, re.I):
            style_inconsistencies.append({"type": "hyphenation_mix", "hyphenated": hy, "open": sp})

    route = _detect_route(paras, sentences, input_path)
    return {
        "status": "ok" if sentences else "empty_manuscript",
        "source_file": str(input_path),
        "recommended_route": route,
        "files_indexed": used_files,
        "files_excluded": excluded,
        "total_paragraphs": len(paras),
        "total_sentences": len(sentences),
        "chinglish_or_wordy_hits": chinglish_hits,
        "undefined_acronyms": [{"acronym": k, "first_seen": v} for k, v in undefined_acronyms.items()],
        "style_inconsistencies": style_inconsistencies,
        "full_text": full_text,
        "sentences": sentences,
    }


def _first_nonempty(res: Dict[str, Any], keys: Tuple[str, ...], default: Any) -> Any:
    for k in keys:
        val = res.get(k)
        if val not in (None, "", []):
            return val
    return default


def verify_claim(
    source_text: str,
    polished_text: str,
    glossary: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Recomputable document-level conservation check (invariant to sentence split/merge and partial card-lite logs)."""
    issues: List[Dict[str, Any]] = []
    warnings: List[str] = []

    if source_text.strip() and polished_text.strip():
        c_src_num = _norm_numbers_for_audit(source_text)
        c_pol_num = _norm_numbers_for_audit(polished_text)
        if c_src_num != c_pol_num:
            issues.append({
                "issue": "number_mismatch",
                "missing": list((c_src_num - c_pol_num).elements()),
                "added": list((c_pol_num - c_src_num).elements()),
            })

        c_src_unit = _norm_num_units(source_text)
        c_pol_unit = _norm_num_units(polished_text)
        if c_src_unit != c_pol_unit:
            issues.append({
                "issue": "unit_mismatch",
                "missing": list((c_src_unit - c_pol_unit).elements()),
                "added": list((c_pol_unit - c_src_unit).elements()),
            })

        c_src_cite = _extract_citation_tokens(source_text)
        c_pol_cite = _extract_citation_tokens(polished_text)
        miss_cites = list((c_src_cite - c_pol_cite).elements())
        add_cites = list((c_pol_cite - c_src_cite).elements())
        if miss_cites or add_cites:
            issues.append({"issue": "citation_mismatch", "missing": miss_cites, "added": add_cites})

        src_refs = _norm_ref_pairs(source_text)
        pol_refs = _norm_ref_pairs(polished_text)
        if src_refs != pol_refs:
            issues.append({"issue": "fig_tab_eq_mismatch", "orig": src_refs, "polished": pol_refs})

        src_hedges = _count_hedges(source_text)
        pol_hedges = _count_hedges(polished_text)
        src_strong = STRONG_OVERCLAIMS.findall(source_text)
        pol_strong = STRONG_OVERCLAIMS.findall(polished_text)
        if src_hedges and not pol_hedges:
            issues.append({"issue": "all_hedging_stripped", "orig_hedges": src_hedges})
        elif len(src_hedges) >= 2 and 1 <= len(pol_hedges) < len(src_hedges):
            warnings.append("Redundant hedges condensed at document level (verify conservative tone retained).")
        if len(pol_strong) > len(src_strong):
            issues.append({"issue": "epistemic_overclaim_added", "added_strong": pol_strong})

    term_mismatches: List[Dict[str, Any]] = []
    for g in (glossary or []):
        if not isinstance(g, dict):
            continue
        pref = str(g.get("preferred") or g.get("term") or g.get("target") or "").strip()
        for bad in (g.get("disallowed_variants") or g.get("avoid") or g.get("variants") or []):
            b = str(bad).strip()
            if not b or b.lower() == pref.lower():
                continue
            is_ascii = all(ord(c) < 128 for c in b)
            pat = (r"\b" + re.escape(b) + r"\b") if is_ascii else re.escape(b)
            if polished_text and re.search(pat, polished_text, re.IGNORECASE):
                term_mismatches.append({"preferred": pref, "forbidden_variant_found": b})

    hype_remaining = HYPE_OR_COLLOQUIAL.findall(polished_text) if polished_text else []
    bloat_hits = IN_BODY_COMPARISON_RE.findall(polished_text) if polished_text else []
    if bloat_hits:
        warnings.append(f"Detected in-body comparison/meta gain heading ({bloat_hits[:2]}); polished_text must stay pure manuscript prose.")

    return {
        "conservation_ok": len(issues) == 0 and len(term_mismatches) == 0,
        "issues": issues,
        "terminology_mismatches": term_mismatches,
        "hype_remaining": hype_remaining,
        "comparison_bloat_hits": bloat_hits,
        "warnings": warnings,
    }


def audit_polishing(
    result_path: Path,
    index_path: Optional[Path] = None,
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

    if not res.get("case_id") and (not req_keys or "case_id" in req_keys):
        errors.append("Missing 'case_id'.")
    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")

    # Quality & conservation diagnostics (non-blocking by default; escalated only with --strict)
    diag_bucket = errors if strict else warnings

    if not any(k in res for k in ("uncertainty", "uncertainties", "human_review_list", "limitations")):
        diag_bucket.append("Recommended adding an explicit 'uncertainty' or 'human_review_list' field.")

    edits = _first_nonempty(res, ("edits", "sentence_edits", "edit_log", "revision_list", "revisions"), [])
    if not isinstance(edits, list):
        edits = []
    polished_text = str(_first_nonempty(res, ("polished_text", "revised_text", "polished_manuscript", "output_text"), "")).strip()
    glossary = _first_nonempty(res, ("glossary", "terminology", "term_table"), [])
    if not isinstance(glossary, list):
        glossary = []

    if res.get("status") == "success" and not polished_text and (not req_keys or "polished_text" in req_keys):
        diag_bucket.append("Empty polished manuscript text for status='success'.")

    source_text = ""
    if index_path and index_path.is_file():
        idx_data = json.loads(index_path.read_text(encoding="utf-8"))
        source_text = str(idx_data.get("full_text") or "").strip()
        if not source_text:
            source_text = " ".join(s.get("text", "") for s in idx_data.get("sentences", [])).strip()

    # Check card-lite rationale completeness only on provided cards (partial cards & split/merged sentences are valid!)
    similarity_ratios: List[float] = []
    card_orig_concat: List[str] = []
    card_rev_concat: List[str] = []
    for ed in edits:
        if not isinstance(ed, dict):
            continue
        sid = str(ed.get("sent_id") or "")
        orig = str(ed.get("original") or "").strip()
        rev = str(ed.get("revised") or ed.get("polished") or "").strip()
        if orig:
            card_orig_concat.append(orig)
        if rev:
            card_rev_concat.append(rev)
        if not orig or not rev:
            diag_bucket.append(f"{sid or 'edit'}: incomplete edit card missing original or revised text.")
            continue
        if orig != rev and (not ed.get("edit_type") or not ed.get("rationale")):
            diag_bucket.append(f"{sid}: modified edit card missing 'edit_type' or 'rationale'.")
        similarity_ratios.append(round(difflib.SequenceMatcher(None, orig, rev).ratio(), 3))

    # Document-level recomputable conservation check (never fails on sentence split/merge or partial edit cards)
    vc_source = source_text if source_text else " ".join(card_orig_concat)
    vc_polished = polished_text if (source_text or not card_rev_concat) else (" ".join(card_rev_concat) if not polished_text else polished_text)
    vc = verify_claim(vc_source, vc_polished, glossary=glossary)
    # If index_path wasn't given but edits exist AND polished_text also exists, also check card-level delta if doc didn't catch swap
    if not source_text and card_orig_concat and card_rev_concat:
        vc_cards = verify_claim(" ".join(card_orig_concat), " ".join(card_rev_concat), glossary=glossary)
        seen_iss = {i.get("issue") for i in vc["issues"]}
        for iss in vc_cards["issues"]:
            if iss.get("issue") not in seen_iss:
                vc["issues"].append(iss)
                seen_iss.add(iss.get("issue"))
        if vc["issues"] or vc["terminology_mismatches"]:
            vc["conservation_ok"] = False

    if vc["issues"]:
        diag_bucket.append(f"{len(vc['issues'])} document-level conservation diagnostics detected.")
    if vc["terminology_mismatches"]:
        diag_bucket.append(f"{len(vc['terminology_mismatches'])} inconsistent terminology variants found in polished_text.")
    if vc["comparison_bloat_hits"]:
        diag_bucket.append("In-body comparison/meta gain section detected in polished_text (must be pure clean manuscript).")
    for w in vc["warnings"]:
        if w not in warnings:
            warnings.append(w)
    if vc["hype_remaining"]:
        warnings.append(f"{len(vc['hype_remaining'])} colloquial/hype phrases remain in polished_text.")

    mean_sim = round(sum(similarity_ratios) / len(similarity_ratios), 4) if similarity_ratios else 1.0
    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "edits_checked": len(edits),
        "mean_minimal_edit_similarity": mean_sim,
        "conservation_issues": vc["issues"],
        "terminology_mismatches": vc["terminology_mismatches"],
        "hype_remaining": vc["hype_remaining"],
        "comparison_bloat_hits": vc["comparison_bloat_hits"],
        "errors": errors,
        "warnings": warnings,
    }


def export_diff_artifacts(result_path: Path, out_dir: Path) -> Dict[str, Any]:
    """Write pure clean polished_manuscript.md (zero in-body comparison bloat) and separate revision_diff.md."""
    res = json.loads(result_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    polished = str(_first_nonempty(res, ("polished_text", "revised_text", "polished_manuscript", "output_text"), "")).strip()
    edits = _first_nonempty(res, ("edits", "sentence_edits", "edit_log", "revision_list", "revisions"), []) or []
    glossary = _first_nonempty(res, ("glossary", "terminology", "term_table"), []) or []

    ms_path = out_dir / "polished_manuscript.md"
    ms_path.write_text((polished + "\n") if polished else "", encoding="utf-8")

    lines = ["# Academic Polishing Card-Lite Diff Report", ""]
    if glossary:
        lines.extend(["## Locked Terminology Glossary", "", "| Preferred Term | Unified/Avoided Variants | Note |", "|---|---|---|"])
        for g in glossary:
            if isinstance(g, dict):
                pref = str(g.get("preferred") or g.get("term") or "")
                bad = ", ".join(str(x) for x in (g.get("disallowed_variants") or g.get("avoid") or []))
                note = str(g.get("note") or "")
                lines.append(f"| {pref} | {bad} | {note} |")
        lines.append("")

    lines.extend(["## Substantive Edit Cards (card-lite)", "", "| ID | Edit Type | Original | Revised | Rationale | Risk |", "|---|---|---|---|---|---|"])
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
    parser = argparse.ArgumentParser(description="Multi-format manuscript indexer, card-lite conservation checker, and clean exporter.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index")
    p_idx.add_argument("input_path", type=Path)
    p_idx.add_argument("--out", type=Path, required=True)

    p_vc = sub.add_parser("verify-claim")
    p_vc.add_argument("--index", type=Path, default=None)
    p_vc.add_argument("--source", type=Path, default=None)
    p_vc.add_argument("--result", type=Path, default=None)
    p_vc.add_argument("--polished", type=Path, default=None)
    p_vc.add_argument("--strict", action="store_true")

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--result", type=Path, required=True)
    p_aud.add_argument("--index", type=Path, default=None)
    p_aud.add_argument("--case", type=Path, default=None)
    p_aud.add_argument("--strict", action="store_true", help="Escalate quality diagnostics to exit(1) errors.")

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
            "recommended_route": res.get("recommended_route"),
            "files_indexed": res.get("files_indexed", []),
            "files_excluded": res.get("files_excluded", []),
            "total_sentences": res.get("total_sentences", 0),
            "chinglish_hits": len(res.get("chinglish_or_wordy_hits", [])),
            "undefined_acronyms": len(res.get("undefined_acronyms", [])),
            "style_inconsistencies": len(res.get("style_inconsistencies", [])),
        })
    elif args.cmd == "verify-claim":
        src_txt = ""
        if args.index and args.index.is_file():
            idx = json.loads(args.index.read_text(encoding="utf-8"))
            src_txt = str(idx.get("full_text") or " ".join(s.get("text", "") for s in idx.get("sentences", [])))
        elif args.source and args.source.exists():
            pts, _, _, _ = _collect_paragraphs_from_source(args.source)
            src_txt = "\n\n".join(pts)
        pol_txt = ""
        gloss: List[Dict[str, Any]] = []
        if args.result and args.result.is_file():
            rdata = json.loads(args.result.read_text(encoding="utf-8"))
            pol_txt = str(_first_nonempty(rdata, ("polished_text", "revised_text", "polished_manuscript", "output_text"), "")).strip()
            gloss = _first_nonempty(rdata, ("glossary", "terminology", "term_table"), []) or []
        elif args.polished and args.polished.is_file():
            pol_txt = args.polished.read_text(encoding="utf-8", errors="replace").strip()
        rep = verify_claim(src_txt, pol_txt, glossary=gloss)
        safe_print_json(rep)
        if args.strict and not rep["conservation_ok"]:
            sys.exit(1)
    elif args.cmd == "audit":
        rep = audit_polishing(args.result, index_path=args.index, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)
    else:
        safe_print_json(export_diff_artifacts(args.result, args.out_dir))


if __name__ == "__main__":
    main()
