#!/usr/bin/env python3
"""Prepare atomic claim decomposition candidates & source provenance index from
scientific documents for Nanopublication authoring.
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
from typing import Any, Dict, List, Optional


ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z0-9\u4e00-\u9fff\[])")
ABBREV_DOT_RE = re.compile(r"\b(Fig|Eq|Ref|Sec|Vol|No|Dr|Prof|al|e\.g|i\.e|vs|ca)\.\s+", re.I)


def _split_academic_sentences(text: str) -> List[str]:
    masked = ABBREV_DOT_RE.sub(lambda m: m.group(1) + "\u0001 ", text)
    return [s.replace("\u0001", ".").strip() for s in SENT_SPLIT_RE.split(masked) if s.strip()]
RELATION_HINTS = {
    "outperforms": re.compile(r"\b(outperforms?|surpass(?:es|ed)?|exceeds?|beats?)\b", re.I),
    "improves": re.compile(r"\b(improves?|enhances?|boosts?|increases?\s+accuracy)\b", re.I),
    "decreases": re.compile(r"\b(reduces?|decreases?|lowers?|drops?|minimizes?)\b", re.I),
    "increases": re.compile(r"\b(increases?|raises?|elevates?|grows?)\b", re.I),
    "causes": re.compile(r"\b(causes?|induces?|triggers?|leads?\s+to)\b", re.I),
    "inhibits": re.compile(r"\b(inhibits?|suppresses?|prevents?|blocks?)\b", re.I),
    "correlates_with": re.compile(r"\b(correlates?\s+with|associated\s+with)\b", re.I),
    "requires": re.compile(r"\b(requires?|depends?\s+on|needs?)\b", re.I),
    "fails_under": re.compile(r"\b(degrades?|fails?|breaks?\s+down)\b", re.I),
    "reports_value": re.compile(r"\b(achieves?|reaches?|measures?|yields?|equals?|reports?|reported)\b", re.I),
}
INDIRECT_CUE_RE = re.compile(r"(?:\[\d+(?:\s*[-–,]\s*\d+)*\]|\b(?:previous\s+work|et\s+al\.|prior\s+studies|reported\s+by|may|might|could|suggests?)\b)", re.I)
CONDITION_CUE_RE = re.compile(r"\b(under|at|on|when|for|with|without|using|in\s+the\s+presence\s+of|if)\b[^.,;]{2,60}", re.I)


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


def _extract_paragraphs(path: Path) -> List[Dict[str, Any]]:
    suf = path.suffix.lower()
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
            doc.close()
            return out
        if shutil.which("pdftotext"):
            proc = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
            if proc.returncode != 0:
                if "encrypted" in (proc.stderr or "").lower():
                    raise PermissionError(proc.stderr)
                raise RuntimeError(proc.stderr)
            root = ET.fromstring(ILLEGAL_XML_RE.sub("", proc.stdout))
            out = []
            for pno, pg in enumerate((e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "page"), 1):
                for blk in pg.iter():
                    if blk.tag.rsplit("}", 1)[-1] != "block":
                        continue
                    ws_lines = [" ".join("".join(w.itertext()).strip() for w in ln if w.tag.rsplit("}", 1)[-1] == "word") for ln in blk if ln.tag.rsplit("}", 1)[-1] == "line"]
                    txt = re.sub(r"\s+", " ", " ".join(ws_lines)).strip()
                    if txt:
                        out.append({"page": pno, "text": txt})
            return out
        raise RuntimeError("No PDF backend available.")

    if suf == ".docx":
        with zipfile.ZipFile(path) as zf:
            if "word/document.xml" not in zf.namelist():
                return []
            root = ET.fromstring(zf.read("word/document.xml"))
        out = []
        for p_el in root.iter():
            if p_el.tag.rsplit("}", 1)[-1] == "p":
                t = "".join(x.text or "" for x in p_el.iter() if x.tag.rsplit("}", 1)[-1] == "t").strip()
                if t:
                    out.append({"page": None, "text": t})
        return out

    raw = path.read_text(encoding="utf-8", errors="replace")
    if suf == ".json":
        obj = json.loads(raw)
        if isinstance(obj, dict) and not (obj.get("paragraphs") or obj.get("blocks")):
            out = []
            for k in ("paper", "manuscript", "text", "content", "document", "body", "abstract", "prompt"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip():
                    for c in re.split(r"\r?\n\s*\r?\n", v.strip()):
                        if c.strip():
                            out.append({"page": None, "section": k, "text": re.sub(r"\s*\r?\n\s*", " ", c).strip()})
            if out:
                return out
        items = obj if isinstance(obj, list) else obj.get("paragraphs") or obj.get("blocks") or []
        out = []
        for it in items:
            if isinstance(it, dict):
                t = str(it.get("text") or "").strip()
                if t:
                    out.append({"page": it.get("page"), "section": it.get("section"), "text": t})
            elif str(it).strip():
                out.append({"page": None, "section": None, "text": str(it).strip()})
        return out
    return [{"page": None, "text": re.sub(r"\s*\r?\n\s*", " ", c).strip()} for c in re.split(r"\r?\n\s*\r?\n", raw.strip()) if c.strip()]


def _resolve_input_source(input_path: Path) -> Optional[Path]:
    if input_path.is_file():
        return input_path
    if input_path.is_dir():
        for ext in (".pdf", ".docx", ".md", ".txt", ".tex", ".json"):
            cands = sorted(p for p in input_path.rglob(f"*{ext}") if p.is_file() and p.name not in ("case.json", "task.md", "resources.yaml"))
            if cands:
                return cands[0]
        if (input_path / "case.json").is_file():
            cj = input_path / "case.json"
            if _extract_paragraphs(cj):
                return cj
        if (input_path / "task.md").is_file():
            return input_path / "task.md"
    return None


def prepare_assertion_candidates(input_path: Path) -> Dict[str, Any]:
    resolved = _resolve_input_source(input_path)
    if resolved is None:
        return {"status": "missing_file", "error": f"File not found: {input_path}"}
    input_path = resolved
    try:
        raw_paras = _extract_paragraphs(input_path)
    except PermissionError as exc:
        return {"status": "encrypted", "error": str(exc)}
    except Exception as exc:
        return {"status": "parse_failed", "error": str(exc)}

    paragraphs: List[Dict[str, Any]] = []
    candidates: List[Dict[str, Any]] = []
    cur_sec = "Front Matter"
    for idx, rp in enumerate(raw_paras, 1):
        txt = rp["text"]
        pid = f"P{idx:03d}"
        if len(txt.split()) <= 14 and re.match(r"^(?:#{1,4}\s+|(?:\d+\.)+\s+|\d+\.\s+[A-Z]|Abstract\b)", txt):
            cur_sec = txt.lstrip("# ").strip()
        paragraphs.append({"para_id": pid, "page": rp.get("page"), "section": rp.get("section") or cur_sec, "text": txt})

        for s_idx, sent in enumerate(_split_academic_sentences(txt), 1):
            st = sent.strip()
            if len(st.split()) < 5:
                continue
            rels = [r for r, pat in RELATION_HINTS.items() if pat.search(st)]
            if not rels:
                continue
            conds = [m.group(0).strip() for m in CONDITION_CUE_RE.finditer(st)]
            is_indirect = bool(INDIRECT_CUE_RE.search(st))
            candidates.append({
                "candidate_id": f"{pid}_S{s_idx}",
                "para_id": pid,
                "page": rp.get("page"),
                "section": rp.get("section") or cur_sec,
                "sentence": st,
                "suggested_relations": rels,
                "detected_conditions": conds,
                "evidence_type_hint": "cited_or_tentative" if is_indirect else "direct_statement",
            })

    return {
        "status": "ok" if paragraphs else "empty_input",
        "source_file": str(input_path),
        "total_paragraphs": len(paragraphs),
        "candidate_count": len(candidates),
        "paragraphs": paragraphs,
        "candidates": candidates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract candidate scientific assertion sentences and provenance index.")
    parser.add_argument("input_file", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    res = prepare_assertion_candidates(args.input_file)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    safe_print_json({"status": res.get("status"), "total_paragraphs": res.get("total_paragraphs", 0), "candidates": res.get("candidate_count", 0)})


if __name__ == "__main__":
    main()
