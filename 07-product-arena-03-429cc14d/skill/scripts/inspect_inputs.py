#!/usr/bin/env python3
"""Input Inspector & Deterministic Paragraph Anchor Extractor for Challenge 07
(product-arena-03-429cc14d, Reference & Citation Management).

Scans /input (or a specified directory) to inventory case.json contracts, task.md
instructions, manuscript files (.docx/.md/.tex/.txt/.pdf), bibliography sources
(.bib/.ris/.enw/.json/.csv/RefWorks .txt), and immutable reference excerpts.
Extracts deterministic P001..Pnnn paragraph anchors and recommends an execution branch.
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
from typing import Any, Dict, List, Tuple


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REFWORKS_HINT_RE = re.compile(r"^(?:RT|A1|T1|JF|YR|DO)\s+", re.M)
ENDNOTE_HINT_RE = re.compile(r"^%(?:0|A|T|J|D)\s+", re.M)
STYLE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("gbt7714", re.compile(r"GB/?T\s*7714|顺序编码", re.I)),
    ("ieee", re.compile(r"\bIEEE\b", re.I)),
    ("apa", re.compile(r"\bAPA(?:\s*7(?:th)?)?\b|著者[-—]出版年|作者[-—]年份", re.I)),
    ("chicago", re.compile(r"\bChicago\b", re.I)),
    ("harvard", re.compile(r"\bHarvard\b", re.I)),
    ("vancouver", re.compile(r"\bVancouver\b", re.I)),
    ("bibtex", re.compile(r"\bBibTeX\b", re.I)),
]
CITE_MARKER_RE = re.compile(
    r"\\cite[tp]?\*?(?:\[[^\]]*\])?\{[^}]+\}|\\citeauthor\{[^}]+\}|\[\d+(?:\s*[-–,]\s*\d+)*\]|\([A-Z][A-Za-z'-]+(?:\s+et\s+al\.)?(?:\s*(?:&|and)\s*[A-Z][A-Za-z'-]+)?,\s*(?:19|20)\d{2}[a-z]?\)"
)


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


def _extract_docx_paragraphs(docx_path: Path) -> List[Dict[str, Any]]:
    paras: List[Dict[str, Any]] = []
    with zipfile.ZipFile(docx_path) as zf:
        if "word/document.xml" not in zf.namelist():
            return paras
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{{{W_NS}}}body")
    container = body if body is not None else root
    idx = 0
    for child in container:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in child.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
            pstyle = ""
            ppr = child.find(f"{{{W_NS}}}pPr")
            if ppr is not None:
                ps = ppr.find(f"{{{W_NS}}}pStyle")
                if ps is not None:
                    pstyle = ps.attrib.get(f"{{{W_NS}}}val") or ps.attrib.get("val") or ""
            idx += 1
            paras.append({
                "para_id": f"P{idx:03d}",
                "style": pstyle,
                "text": txt,
                "citations_detected": CITE_MARKER_RE.findall(txt) if txt else [],
            })
        elif tag == "tbl":
            for p_el in child.iter(f"{{{W_NS}}}p"):
                txt = "".join(t.text or "" for t in p_el.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                if txt:
                    idx += 1
                    paras.append({
                        "para_id": f"P{idx:03d}",
                        "style": "TableCell",
                        "text": txt,
                        "citations_detected": CITE_MARKER_RE.findall(txt),
                    })
    return [p for p in paras if p["text"]]


def _extract_pdf_paragraphs(pdf_path: Path) -> List[Dict[str, Any]]:
    text = ""
    if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
        try:
            try:
                import pymupdf as fitz  # type: ignore
            except ImportError:
                import fitz  # type: ignore
            doc = fitz.open(str(pdf_path))
            if not doc.is_encrypted or doc.authenticate(""):
                text = "\n\n".join(doc[i].get_text("text") for i in range(len(doc)))
            doc.close()
        except Exception:
            text = ""
    if not text and shutil.which("pdftotext"):
        try:
            proc = subprocess.run(
                ["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
            )
            if proc.returncode == 0:
                text = proc.stdout
        except Exception:
            text = ""
    paras: List[Dict[str, Any]] = []
    for idx, chunk in enumerate(re.split(r"\r?\n\s*\r?\n", text.strip()), 1):
        clean = re.sub(r"\s*\r?\n\s*", " ", chunk).strip()
        if clean:
            paras.append({
                "para_id": f"P{idx:03d}",
                "style": "pdf",
                "text": clean,
                "citations_detected": CITE_MARKER_RE.findall(clean),
            })
    return paras


def _extract_text_paragraphs(txt: str) -> List[Dict[str, Any]]:
    paras: List[Dict[str, Any]] = []
    for idx, chunk in enumerate(re.split(r"\r?\n\s*\r?\n", txt.strip()), 1):
        clean = re.sub(r"\s*\r?\n\s*", " ", chunk).strip()
        if clean:
            paras.append({
                "para_id": f"P{idx:03d}",
                "style": "text",
                "text": clean,
                "citations_detected": CITE_MARKER_RE.findall(clean),
            })
    return paras


def _detect_requested_style(case_data: Dict[str, Any], task_text: str) -> str:
    for k in ("citation_style", "style", "target_style", "format"):
        val = case_data.get(k)
        if isinstance(val, str) and val.strip():
            low = val.lower()
            for name, pat in STYLE_PATTERNS:
                if pat.search(low) or name in low:
                    return name
    combined = f"{json.dumps(case_data, ensure_ascii=False)}\n{task_text}"
    for name, pat in STYLE_PATTERNS:
        if pat.search(combined):
            return name
    return "gbt7714"


def inspect_input_dir(input_dir: Path) -> Dict[str, Any]:
    if not input_dir.exists():
        return {"status": "missing_dir", "error": f"Input directory not found: {input_dir}"}

    case_path = input_dir / "case.json"
    task_path = input_dir / "task.md"
    case_data: Dict[str, Any] = {}
    if case_path.is_file():
        try:
            loaded = json.loads(case_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(loaded, dict):
                case_data = loaded
        except Exception as exc:
            case_data = {"_parse_error": str(exc)}
    task_text = task_path.read_text(encoding="utf-8", errors="replace") if task_path.is_file() else ""

    manuscripts: List[str] = []
    bibliographies: List[str] = []
    source_excerpts: List[str] = []
    other_files: List[str] = []

    for fp in sorted(input_dir.rglob("*")):
        if not fp.is_file():
            continue
        rel = str(fp.relative_to(input_dir)).replace("\\", "/")
        if rel in ("case.json", "task.md", "resources.yaml") or fp.name == "resources.yaml":
            continue
        suf = fp.suffix.lower()
        name_low = fp.name.lower()

        if suf in (".bib", ".ris", ".enw", ".csv"):
            bibliographies.append(rel)
            continue
        if suf == ".json":
            if any(h in name_low for h in ("bib", "ref", "lit", "library", "citation")):
                bibliographies.append(rel)
            elif any(h in name_low for h in ("source", "excerpt", "paper", "ground", "evidence")):
                source_excerpts.append(rel)
            else:
                # Peek to classify JSON
                try:
                    jdata = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                    if isinstance(jdata, list) or (isinstance(jdata, dict) and any(k in jdata for k in ("entries", "references", "bibliography"))):
                        bibliographies.append(rel)
                    elif isinstance(jdata, dict) and any(k in jdata for k in ("manuscript", "draft", "paragraphs", "text")):
                        manuscripts.append(rel)
                    else:
                        source_excerpts.append(rel)
                except Exception:
                    other_files.append(rel)
            continue

        if suf == ".txt":
            head = fp.read_text(encoding="utf-8", errors="replace")[:2000]
            if REFWORKS_HINT_RE.search(head) or ENDNOTE_HINT_RE.search(head) or "@" in head[:400]:
                bibliographies.append(rel)
                continue
        if any(h in name_low for h in ("source", "excerpt", "evidence", "paper_", "refs_text")) and suf in (".md", ".txt", ".pdf"):
            source_excerpts.append(rel)
            continue
        if suf in (".docx", ".tex", ".md", ".txt", ".pdf"):
            manuscripts.append(rel)
        else:
            other_files.append(rel)

    # Sort manuscripts so .docx / .tex / explicit manuscript names take priority
    def _ms_rank(rel: str) -> Tuple[int, str]:
        rl = rel.lower()
        is_ms = 0 if any(k in rl for k in ("manuscript", "draft", "paper", "article", "section")) else 1
        ext_prio = {".docx": 0, ".tex": 1, ".md": 2, ".txt": 3, ".pdf": 4}.get(Path(rl).suffix, 5)
        return (is_ms, ext_prio, rl)

    manuscripts.sort(key=_ms_rank)
    primary_ms = manuscripts[0] if manuscripts else None

    paragraphs: List[Dict[str, Any]] = []
    if primary_ms:
        p = input_dir / primary_ms
        suf = p.suffix.lower()
        try:
            if suf == ".docx":
                paragraphs = _extract_docx_paragraphs(p)
            elif suf == ".pdf":
                paragraphs = _extract_pdf_paragraphs(p)
            else:
                paragraphs = _extract_text_paragraphs(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            paragraphs = []
    else:
        # Embedded fallback
        for k in ("manuscript", "draft", "text", "manuscript_text", "body"):
            if isinstance(case_data.get(k), str) and case_data[k].strip():
                paragraphs = _extract_text_paragraphs(case_data[k])
                break
        if not paragraphs and task_text.strip():
            paragraphs = _extract_text_paragraphs(task_text)

    if primary_ms and primary_ms.lower().endswith(".docx"):
        branch = "docx_targeted_edit"
    elif primary_ms:
        branch = "text_manuscript_sync"
    else:
        branch = "lightweight_or_embedded"

    req_keys = _extract_contract_keys(case_data)
    requested_style = _detect_requested_style(case_data, task_text)

    tools_available = {
        "soffice": bool(shutil.which("soffice") or shutil.which("libreoffice")),
        "pdftoppm": bool(shutil.which("pdftoppm")),
        "pdftotext": bool(shutil.which("pdftotext")),
        "pymupdf": importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None,
    }

    return {
        "status": "ok",
        "input_dir": str(input_dir),
        "case_id": case_data.get("case_id", ""),
        "required_fields": req_keys,
        "requested_style": requested_style,
        "branch": branch,
        "primary_manuscript": primary_ms,
        "manuscripts": manuscripts,
        "bibliographies": bibliographies,
        "source_excerpts": source_excerpts,
        "other_files": other_files,
        "paragraph_count": len(paragraphs),
        "paragraphs": paragraphs,
        "tools_available": tools_available,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Challenge 07 inputs, contracts, and paragraph anchors.")
    parser.add_argument("input_dir", nargs="?", type=Path, default=Path("/input"))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    manifest = inspect_input_dir(args.input_dir)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    safe_print_json({
        "status": manifest.get("status"),
        "case_id": manifest.get("case_id", ""),
        "branch": manifest.get("branch"),
        "requested_style": manifest.get("requested_style"),
        "required_fields": manifest.get("required_fields", []),
        "primary_manuscript": manifest.get("primary_manuscript"),
        "bibliographies": manifest.get("bibliographies", []),
        "source_excerpts": manifest.get("source_excerpts", []),
        "paragraph_count": manifest.get("paragraph_count", 0),
    })
    if manifest.get("status") != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
