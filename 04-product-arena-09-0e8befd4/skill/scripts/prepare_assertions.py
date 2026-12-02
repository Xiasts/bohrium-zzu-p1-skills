#!/usr/bin/env python3
"""Prepare coverage-first claim candidates & provenance index from scientific docs
while excluding task.md/case.json prompt boilerplate via blacklist & fingerprint.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z0-9\u4e00-\u9fff\[])")
ABBREV_DOT_RE = re.compile(r"\b(Fig|Eq|Ref|Sec|Vol|No|Dr|Prof|al|e\.g|i\.e|vs|ca)\.\s+", re.I)
PROMPT_BLACKLIST_NAMES = {
    "case.json", "task.md", "prompt.md", "prompt.txt", "instruction.md",
    "instructions.md", "resources.yaml", "ground_truth.json", "eval_summary.json",
}
EMBEDDED_PAPER_KEYS = ("paper", "manuscript", "paper_text", "article_text", "source_text", "document_text", "text", "content", "document", "body", "abstract")
PROMPT_BOILERPLATE_PATTERNS = (
    re.compile(r"(?:/input/case\.json|/app/output/result\.json|/app/work/|nanopublications\.trig)", re.I),
    re.compile(r"\b(?:output_contract|required_fields|json\s+schema)\b", re.I),
    re.compile(r"^(?:your\s+task\s+is|you\s+are\s+(?:an?|the)\s+|please\s+(?:extract|read|output|return|follow|generate|produce)|read\s+/input|write\s+(?:to\s+)?/app/output|return\s+(?:only\s+)?(?:a\s+)?valid\s+json|output\s+only\b|do\s+not\s+(?:fabricate|invent|hallucinate)|follow\s+the\s+(?:schema|output_contract))", re.I),
    re.compile(r'"(?:case_id|output_contract|required_fields|nanopublications)"\s*:', re.I),
)
RELATION_HINTS = {
    "outperforms": re.compile(r"\b(outperforms?|surpass(?:es|ed)?|exceeds?|beats?)\b", re.I),
    "improves": re.compile(r"\b(improves?|enhances?|boosts?|gains?)\b", re.I),
    "decreases": re.compile(r"\b(reduces?|decreases?|lowers?|drops?|minimizes?)\b", re.I),
    "increases": re.compile(r"\b(increases?|raises?|elevates?|grows?|amplifies?)\b", re.I),
    "causes": re.compile(r"\b(causes?|induces?|triggers?|leads?\s+to)\b", re.I),
    "inhibits": re.compile(r"\b(inhibits?|suppresses?|prevents?|blocks?)\b", re.I),
    "correlates_with": re.compile(r"\b(correlates?\s+with|correlated)\b", re.I),
    "associated_with": re.compile(r"\b(associated\s+with|linked\s+to)\b", re.I),
    "requires": re.compile(r"\b(requires?|needs?|necessitates?)\b", re.I),
    "depends_on": re.compile(r"\b(depends?\s+on|reliant\s+on)\b", re.I),
    "fails_under": re.compile(r"\b(degrades?|fails?(?:\s+to|\s+under)?|breaks?\s+down|underperforms?|limited\s+by)\b", re.I),
    "contradicts": re.compile(r"\b(contradicts?|refutes?|disagrees?\s+with|inconsistent\s+with|did\s+not\s+(?:improve|outperform|differ)|no\s+significant)\b", re.I),
    "supports": re.compile(r"\b(supports?|confirms?|validates?|corroborates?)\b", re.I),
    "reports_value": re.compile(r"\b(achieves?|reaches?|measures?|yields?|equals?|reports?|reported|averaged?|ranged)\b", re.I),
    "achieves": re.compile(r"\b(achieves?|attains?|obtains?)\b", re.I),
    "uses": re.compile(r"\b(uses?|employs?|utilizes?|adopts?|applies?|trained\s+(?:with|on))\b", re.I),
    "measured_on": re.compile(r"\b(measured\s+(?:on|at|with)|evaluated\s+on|tested\s+(?:on|at)|benchmarked\s+on)\b", re.I),
    "characterizes": re.compile(r"\b(characterizes?|models?|parameterizes?|formulates?|defines?)\b", re.I),
    "predicts": re.compile(r"\b(predicts?|forecasts?|estimates?)\b", re.I),
    "compares_to": re.compile(r"\b(compares?\s+(?:to|with)|compared\s+(?:to|with)|versus|vs\.?)\b", re.I),
    "part_of": re.compile(r"\b(part\s+of|component\s+of|consists?\s+of|comprises?)\b", re.I),
}
QUANT_METRIC_RE = re.compile(r"(?:\d+(?:\.\d+)?\s*(?:%|eV|keV|MeV|GeV|K|°C|ms|µs|ns|s|Hz|kHz|MHz|nm|µm|um|mm|cm|mg|kg|mol|mM|µM|M|V|mV|W|GB|MB|BLEU|F1|AUC|RMSE|MAE|R\^?2|fold|×|x)\b|\bp\s*[<>=]\s*0?\.\d+|\bn\s*=\s*\d+|±\s*\d)", re.I)
METHOD_CUE_RE = re.compile(r"\b(method|methodology|protocol|pipeline|architecture|algorithm|ablation|baseline|benchmark|dataset|corpus|setup|hyperparameter|trained\s+on|evaluated\s+on|employs?|applies?|consists?\s+of)\b", re.I)
LIMITATION_CUE_RE = re.compile(r"\b(limitation|limitations|drawback|caveat|constraint|shortcoming|cannot|unable\s+to|fails?\s+to|fails?\s+under|did\s+not\s+(?:improve|outperform|differ|converge)|no\s+significant|not\s+(?:statistically\s+)?significant|null\s+effect|sensitive\s+to|degrades?|bottleneck|overhead|underperforms?|negative\s+result|remains?\s+challenging)\b", re.I)
COMPOUND_CLAUSE_RE = re.compile(r"(?:\band\s+(?:also|improves?|reduces?|increases?|achieves?|yields?|outperforms?)\b|;\s+|\b(?:whereas|moreover|furthermore|in\s+addition)\b)", re.I)
INDIRECT_CUE_RE = re.compile(r"(?:\[\d+(?:\s*[-–,]\s*\d+)*\]|\b(?:previous\s+work|et\s+al\.|prior\s+studies|reported\s+by|may|might|could|suggests?)\b)", re.I)
CONDITION_CUE_RE = re.compile(r"\b(under|at|on|when|for|with|without|using|in\s+the\s+presence\s+of|if)\b[^.,;]{2,60}", re.I)


def configure_utf8_stdio() -> None:
    for s in (sys.stdout, sys.stderr):
        rc = getattr(s, "reconfigure", None)
        if callable(rc):
            try:
                rc(encoding="utf-8", errors="replace")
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


def is_prompt_boilerplate(text: str) -> bool:
    t = text.strip()
    if not t:
        return True
    if any(pat.search(t) for pat in PROMPT_BOILERPLATE_PATTERNS):
        if len(QUANT_METRIC_RE.findall(t)) >= 2 and not re.search(r"(/input/|/app/output/|output_contract|required_fields)", t, re.I):
            return False
        return True
    return False


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _extract_jats_xml(path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    root = ET.fromstring(ILLEGAL_XML_RE.sub("", path.read_text(encoding="utf-8", errors="replace")))
    out: List[Dict[str, Any]] = []
    hints: Dict[str, Any] = {"doi": "unreported", "year": "unreported", "title": "unreported", "authors": []}
    for el in root.iter():
        tn = _strip_ns(el.tag)
        if tn == "article-title" and hints["title"] == "unreported":
            tt = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
            if tt:
                hints["title"] = tt
                out.append({"page": None, "section": "Title", "text": tt})
        elif tn == "article-id" and el.attrib.get("pub-id-type") == "doi" and hints["doi"] == "unreported":
            dv = "".join(el.itertext()).strip()
            if dv:
                hints["doi"] = dv
        elif tn == "pub-date" and hints["year"] == "unreported":
            for ch in el:
                if _strip_ns(ch.tag) == "year" and (ch.text or "").strip().isdigit():
                    hints["year"] = int(ch.text.strip())
                    break
        elif tn == "contrib" and el.attrib.get("contrib-type") == "author":
            sn = "".join(ch.text or "" for ch in el.iter() if _strip_ns(ch.tag) == "surname").strip()
            gn = "".join(ch.text or "" for ch in el.iter() if _strip_ns(ch.tag) == "given-names").strip()
            if (gn or sn):
                hints["authors"].append(f"{gn} {sn}".strip())

    def _walk(node: ET.Element, sec: str) -> None:
        cur = sec
        for ch in node:
            cn = _strip_ns(ch.tag)
            if cn == "title":
                tt = re.sub(r"\s+", " ", "".join(ch.itertext())).strip()
                if tt:
                    cur = tt
            elif cn == "abstract":
                _walk(ch, "Abstract")
            elif cn in ("body", "sec", "back", "table-wrap", "fig"):
                _walk(ch, cur)
            elif cn in ("p", "caption"):
                pt = re.sub(r"\s+", " ", "".join(ch.itertext())).strip()
                if pt:
                    out.append({"page": None, "section": cur, "text": pt})

    _walk(root, "Front Matter")
    if not out:
        for p_el in root.iter():
            if _strip_ns(p_el.tag) == "p":
                pt = re.sub(r"\s+", " ", "".join(p_el.itertext())).strip()
                if pt:
                    out.append({"page": None, "section": "Body", "text": pt})
    return out, hints


def _extract_paragraphs(path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    suf = path.suffix.lower()
    hints: Dict[str, Any] = {"doi": "unreported", "year": "unreported", "title": "unreported", "authors": []}
    if suf == ".pdf":
        if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
            try:
                import pymupdf as fitz  # type: ignore
            except ImportError:
                import fitz  # type: ignore
            doc = fitz.open(str(path))
            if doc.is_encrypted and not doc.authenticate(""):
                raise PermissionError("PDF is password-encrypted.")
            out = []
            for pno in range(len(doc)):
                page = doc[pno]
                w_pg = float(page.rect.width)
                rot_mat = page.rotation_matrix if page.rotation % 360 != 0 else None
                for b in page.get_text("blocks", sort=True):
                    if len(b) >= 7 and b[6] == 0:
                        r = fitz.Rect(b[:4])
                        if rot_mat is not None:
                            r = r * rot_mat
                        if (r.y1 - r.y0) > 2.5 * max(1.0, r.x1 - r.x0) and (r.x1 <= 0.09 * w_pg or r.x0 >= 0.91 * w_pg):
                            continue
                        t = re.sub(r"\s+", " ", (b[4] or "").replace("-\n", "").replace("\n", " ")).strip()
                        if t:
                            out.append({"page": pno + 1, "text": t})
            if (doc.metadata or {}).get("title"):
                hints["title"] = str(doc.metadata["title"]).strip()
            doc.close()
            return out, hints
        if shutil.which("pdftotext"):
            proc = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
            if proc.returncode != 0:
                if "encrypted" in (proc.stderr or "").lower():
                    raise PermissionError(proc.stderr)
                raise RuntimeError(proc.stderr)
            root = ET.fromstring(ILLEGAL_XML_RE.sub("", proc.stdout))
            out = []
            for pno, pg in enumerate((e for e in root.iter() if _strip_ns(e.tag) == "page"), 1):
                for blk in pg.iter():
                    if _strip_ns(blk.tag) != "block":
                        continue
                    ws_lines = [" ".join("".join(w.itertext()).strip() for w in ln if _strip_ns(w.tag) == "word") for ln in blk if _strip_ns(ln.tag) == "line"]
                    txt = re.sub(r"\s+", " ", " ".join(ws_lines)).strip()
                    if txt:
                        out.append({"page": pno, "text": txt})
            return out, hints
        raise RuntimeError("No PDF backend available.")

    if suf in (".xml", ".nxml", ".jats"):
        return _extract_jats_xml(path)
    if suf == ".docx":
        with zipfile.ZipFile(path) as zf:
            if "word/document.xml" not in zf.namelist():
                return [], hints
            root = ET.fromstring(zf.read("word/document.xml"))
        return [{"page": None, "text": txt} for p in root.iter() if _strip_ns(p.tag) == "p" for txt in ["".join(x.text or "" for x in p.iter() if _strip_ns(x.tag) == "t").strip()] if txt], hints

    raw = path.read_text(encoding="utf-8", errors="replace")
    if suf == ".json":
        obj = json.loads(raw)
        if isinstance(obj, dict) and not (obj.get("paragraphs") or obj.get("blocks")):
            out = []
            for k in EMBEDDED_PAPER_KEYS:
                v = obj.get(k)
                if isinstance(v, str) and v.strip():
                    for c in re.split(r"\r?\n\s*\r?\n", v.strip()):
                        cl = re.sub(r"\s*\r?\n\s*", " ", c).strip()
                        if cl and not is_prompt_boilerplate(cl):
                            out.append({"page": None, "section": k, "text": cl})
            if out:
                return out, hints
        items = obj if isinstance(obj, list) else obj.get("paragraphs") or obj.get("blocks") or []
        out = []
        for it in items:
            t = str(it.get("text") or "").strip() if isinstance(it, dict) else str(it).strip()
            if t and not is_prompt_boilerplate(t):
                out.append({"page": it.get("page") if isinstance(it, dict) else None, "section": it.get("section") if isinstance(it, dict) else None, "text": t})
        return out, hints

    paras = [{"page": None, "text": re.sub(r"\s*\r?\n\s*", " ", c).strip()} for c in re.split(r"\r?\n\s*\r?\n", raw.strip()) if c.strip()]
    if paras and paras[0]["text"].startswith("# "):
        hints["title"] = paras[0]["text"].lstrip("# ").strip()
    return paras, hints


def _resolve_input_source(input_path: Path) -> Tuple[Optional[Path], List[str]]:
    excluded: List[str] = []
    if input_path.is_file():
        if input_path.name.lower() in PROMPT_BLACKLIST_NAMES:
            excluded.append(input_path.name)
            if input_path.suffix.lower() == ".json":
                try:
                    cdata = json.loads(input_path.read_text(encoding="utf-8", errors="replace"))
                    for key in ("input_file", "paper_path", "pdf_path", "file", "document"):
                        val = cdata.get(key)
                        if isinstance(val, str) and Path(val).is_file() and Path(val).name.lower() not in PROMPT_BLACKLIST_NAMES:
                            return Path(val), excluded
                except Exception:
                    pass
        return input_path, excluded

    if input_path.is_dir():
        cj = input_path / "case.json"
        if cj.is_file():
            excluded.append("case.json")
            try:
                cdata = json.loads(cj.read_text(encoding="utf-8", errors="replace"))
                for key in ("input_file", "paper_path", "pdf_path", "file", "document"):
                    val = cdata.get(key)
                    if isinstance(val, str):
                        cand = Path(val) if Path(val).is_absolute() else (input_path / val)
                        if cand.is_file() and cand.name.lower() not in PROMPT_BLACKLIST_NAMES:
                            return cand, excluded
            except Exception:
                pass
        if (input_path / "task.md").is_file():
            excluded.append("task.md")
        for ext in (".xml", ".nxml", ".jats", ".pdf", ".docx", ".md", ".txt", ".tex", ".json"):
            cands = sorted(p for p in input_path.rglob(f"*{ext}") if p.is_file() and p.name.lower() not in PROMPT_BLACKLIST_NAMES and not any(part in ("work", "output", "__pycache__") for part in p.relative_to(input_path).parts[:-1]))
            if cands:
                return cands[0], excluded
        if cj.is_file() and _extract_paragraphs(cj)[0]:
            return cj, excluded
        if (input_path / "task.md").is_file():
            return input_path / "task.md", excluded
    return None, excluded


def _classify_claim_categories(sentence: str, section: str, rels: List[str]) -> List[str]:
    cats: List[str] = []
    sec_l = section.lower()
    if QUANT_METRIC_RE.search(sentence) or (any(r in rels for r in ("reports_value", "achieves", "increases", "decreases", "improves", "outperforms")) and bool(re.search(r"\d", sentence))):
        cats.append("quantitative")
    if any(r in rels for r in ("uses", "measured_on", "compares_to", "depends_on", "part_of", "characterizes")) or METHOD_CUE_RE.search(sentence) or any(k in sec_l for k in ("method", "experiment", "material", "protocol", "setup", "implementation")):
        cats.append("methodological")
    if any(r in rels for r in ("fails_under", "contradicts")) or LIMITATION_CUE_RE.search(sentence) or (any(k in sec_l for k in ("limitation", "discussion", "threat", "failure")) and bool(re.search(r"\b(however|although|yet|remain|limit|fail|cannot|not)\b", sentence, re.I))):
        cats.append("limitation_or_negative")
    return cats


def prepare_assertion_candidates(input_path: Path) -> Dict[str, Any]:
    resolved, excluded_files = _resolve_input_source(input_path)
    if resolved is None:
        return {"status": "missing_file", "error": f"File not found: {input_path}", "excluded_prompt_files": excluded_files}
    input_path = resolved
    is_fallback = input_path.name.lower() in PROMPT_BLACKLIST_NAMES
    try:
        raw_paras, pubinfo_hints = _extract_paragraphs(input_path)
    except PermissionError as exc:
        return {"status": "encrypted", "error": str(exc), "excluded_prompt_files": excluded_files}
    except Exception as exc:
        return {"status": "parse_failed", "error": str(exc), "excluded_prompt_files": excluded_files}

    paragraphs, candidates = [], []
    cur_sec = "Front Matter"
    boilerplate_filtered = 0
    cov = {"quantitative": 0, "methodological": 0, "limitation_or_negative": 0}
    sections_seen: List[str] = []

    for rp in raw_paras:
        txt = rp["text"]
        if (is_fallback or is_prompt_boilerplate(txt)) and is_prompt_boilerplate(txt):
            boilerplate_filtered += 1
            continue
        pid = f"P{len(paragraphs) + 1:03d}"
        if len(txt.split()) <= 14 and re.match(r"^(?:#{1,4}\s+|(?:\d+\.)+\s+|\d+\.\s+[A-Z]|Abstract\b|Limitations?\b|Methods?\b|Results?\b)", txt):
            cur_sec = txt.lstrip("# ").strip()
        sec_label = rp.get("section") or cur_sec
        if sec_label not in sections_seen:
            sections_seen.append(sec_label)
        if pubinfo_hints.get("doi") == "unreported":
            m_doi = re.search(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b", txt)
            if m_doi:
                pubinfo_hints["doi"] = m_doi.group(1).rstrip(".")
        paragraphs.append({"para_id": pid, "page": rp.get("page"), "section": sec_label, "text": txt})

        for s_idx, sent in enumerate(_split_academic_sentences(txt), 1):
            st = sent.strip()
            if len(st.split()) < 5 or is_prompt_boilerplate(st):
                continue
            rels = [r for r, pat in RELATION_HINTS.items() if pat.search(st)]
            cats = _classify_claim_categories(st, sec_label, rels)
            if not rels and not cats:
                continue
            for c in cats:
                cov[c] += 1
            candidates.append({
                "candidate_id": f"{pid}_S{s_idx}", "para_id": pid, "page": rp.get("page"), "section": sec_label,
                "sentence": st, "claim_categories": cats or ["general_finding"],
                "suggested_relations": rels or ["reports_value"],
                "detected_conditions": [m.group(0).strip() for m in CONDITION_CUE_RE.finditer(st)],
                "has_compound_clauses": bool(COMPOUND_CLAUSE_RE.search(st)),
                "evidence_type_hint": "cited_or_tentative" if INDIRECT_CUE_RE.search(st) else "direct_statement",
            })

    return {
        "status": "ok" if paragraphs else "empty_input",
        "source_file": str(input_path),
        "excluded_prompt_files": excluded_files,
        "prompt_boilerplate_filtered": boilerplate_filtered,
        "pubinfo_hints": pubinfo_hints,
        "total_paragraphs": len(paragraphs),
        "candidate_count": len(candidates),
        "coverage_summary": {**cov, "sections_covered": sections_seen},
        "paragraphs": paragraphs,
        "candidates": candidates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract coverage-first candidate scientific assertions & provenance index.")
    parser.add_argument("input_file", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    res = prepare_assertion_candidates(args.input_file)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    safe_print_json({"status": res.get("status"), "total_paragraphs": res.get("total_paragraphs", 0), "candidates": res.get("candidate_count", 0), "coverage_summary": res.get("coverage_summary", {})})


if __name__ == "__main__":
    main()
