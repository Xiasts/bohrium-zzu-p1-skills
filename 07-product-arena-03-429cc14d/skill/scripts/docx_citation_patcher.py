#!/usr/bin/env python3
"""Targeted OOXML DOCX Citation Patcher & Optional Preview Renderer for Challenge 07
(product-arena-03-429cc14d).

Preserves OOXML paragraphs, <w:pPr>, run formatting <w:rPr>, tables, styles,
headers/footers, and relationships when patching specific P001..Pnnn paragraphs or
replacing a bibliography section cleanly using Python stdlib zipfile + xml.etree.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_NS = "http://www.w3.org/XML/1998/namespace"
OOXML_NAMESPACES = {
    "w": W_NS,
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
}
for _prefix, _uri in OOXML_NAMESPACES.items():
    ET.register_namespace(_prefix, _uri)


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


def _para_text(p_el: ET.Element) -> str:
    return "".join(t.text or "" for t in p_el.iter() if t.tag.rsplit("}", 1)[-1] == "t")


def _iter_anchored_paragraphs(root: ET.Element) -> List[tuple[str, ET.Element, str]]:
    """Return deterministic [(para_id, element, style)] matching inspect_inputs.py."""
    body = root.find(f"{{{W_NS}}}body")
    container = body if body is not None else root
    raw_list: List[tuple[ET.Element, str]] = []
    for child in container:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            pstyle = ""
            ppr = child.find(f"{{{W_NS}}}pPr")
            if ppr is not None:
                ps = ppr.find(f"{{{W_NS}}}pStyle")
                if ps is not None:
                    pstyle = ps.attrib.get(f"{{{W_NS}}}val") or ps.attrib.get("val") or ""
            raw_list.append((child, pstyle))
        elif tag == "tbl":
            for p_el in child.iter(f"{{{W_NS}}}p"):
                if _para_text(p_el).strip():
                    raw_list.append((p_el, "TableCell"))
    anchored: List[tuple[str, ET.Element, str]] = []
    idx = 0
    for el, style in raw_list:
        if _para_text(el).strip():
            idx += 1
            anchored.append((f"P{idx:03d}", el, style))
    return anchored


def _has_superscript_rpr(rpr: Optional[ET.Element]) -> bool:
    if rpr is None:
        return False
    va = rpr.find(f"{{{W_NS}}}vertAlign")
    if va is None:
        return False
    val = va.attrib.get(f"{{{W_NS}}}val") or va.attrib.get("val") or ""
    return val.lower() == "superscript"


def _replace_substring_in_runs(p_el: ET.Element, find_str: str, replace_str: str) -> bool:
    """Replace find_str across minimal overlapping <w:t> nodes, preserving surrounding runs/superscripts/styles."""
    if not find_str:
        return False
    spans: List[tuple[int, int, ET.Element, str]] = []
    cursor = 0
    for el in p_el.iter():
        if el.tag.rsplit("}", 1)[-1] == "t":
            txt = el.text or ""
            spans.append((cursor, cursor + len(txt), el, txt))
            cursor += len(txt)
    full_text = "".join(item[3] for item in spans)
    pos = full_text.find(find_str)
    if pos < 0:
        return False
    match_end = pos + len(find_str)

    wrote_replacement = False
    for start, end, t_el, txt in spans:
        if end <= pos or start >= match_end:
            continue
        rel_s = max(0, pos - start)
        rel_e = min(len(txt), match_end - start)
        prefix = txt[:rel_s]
        suffix = txt[rel_e:]
        if not wrote_replacement:
            t_el.text = prefix + replace_str + suffix
            t_el.set(f"{{{XML_NS}}}space", "preserve")
            wrote_replacement = True
        else:
            t_el.text = prefix + suffix
            if t_el.text:
                t_el.set(f"{{{XML_NS}}}space", "preserve")
    return wrote_replacement


def _set_paragraph_text_preserving_style(p_el: ET.Element, new_text: str) -> None:
    """Replace runs inside p_el while keeping <w:pPr>, normal <w:rPr>, and any citation superscript <w:rPr>."""
    ppr = p_el.find(f"{{{W_NS}}}pPr")
    normal_rpr: Optional[ET.Element] = None
    super_rpr: Optional[ET.Element] = None
    for r_el in p_el.findall(f"{{{W_NS}}}r"):
        rpr = r_el.find(f"{{{W_NS}}}rPr")
        rtxt = "".join(t.text or "" for t in r_el.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
        if _has_superscript_rpr(rpr):
            if super_rpr is None and re.search(r"^\[\d+(?:\s*[-–,]\s*\d+)*\]$|^\d+$", rtxt):
                super_rpr = copy.deepcopy(rpr)
        elif normal_rpr is None and rpr is not None:
            normal_rpr = copy.deepcopy(rpr)
    if normal_rpr is None:
        first_r = p_el.find(f"{{{W_NS}}}r")
        if first_r is not None:
            rpr = first_r.find(f"{{{W_NS}}}rPr")
            if rpr is not None and not _has_superscript_rpr(rpr):
                normal_rpr = copy.deepcopy(rpr)

    for child in list(p_el):
        if ppr is not None and child is ppr:
            continue
        p_el.remove(child)

    def _append_run(text_seg: str, rpr_tpl: Optional[ET.Element]) -> None:
        if not text_seg:
            return
        run = ET.Element(f"{{{W_NS}}}r")
        if rpr_tpl is not None:
            run.append(copy.deepcopy(rpr_tpl))
        t = ET.SubElement(run, f"{{{W_NS}}}t")
        t.set(f"{{{XML_NS}}}space", "preserve")
        t.text = text_seg
        p_el.append(run)

    if super_rpr is not None:
        parts = re.split(r"(\[\d+(?:\s*[-–,]\s*\d+)*\])", new_text)
        for seg in parts:
            if not seg:
                continue
            if re.fullmatch(r"\[\d+(?:\s*[-–,]\s*\d+)*\]", seg):
                _append_run(seg, super_rpr)
            else:
                _append_run(seg, normal_rpr)
    else:
        _append_run(new_text, normal_rpr)


def inspect_docx(docx_path: Path) -> Dict[str, Any]:
    if not docx_path.is_file():
        return {"status": "missing_file", "error": f"DOCX not found: {docx_path}"}
    with zipfile.ZipFile(docx_path) as zf:
        if "word/document.xml" not in zf.namelist():
            return {"status": "invalid_docx", "error": "Missing word/document.xml"}
        root = ET.fromstring(zf.read("word/document.xml"))
    paras = []
    for pid, el, style in _iter_anchored_paragraphs(root):
        paras.append({"para_id": pid, "style": style, "text": _para_text(el).strip()})
    return {"status": "ok", "docx": str(docx_path), "paragraph_count": len(paras), "paragraphs": paras}


def _render_preview(docx_path: Path, render_dir: Path) -> Dict[str, Any]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice:
        return {"preview_status": "skipped_tool_unavailable", "reason": "soffice/libreoffice not found in PATH", "images": []}
    render_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(render_dir), str(docx_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    pdf_path = render_dir / (docx_path.stem + ".pdf")
    if proc.returncode != 0 or not pdf_path.is_file():
        return {"preview_status": "render_failed", "reason": proc.stderr[:300], "images": []}
    images: List[str] = []
    if pdftoppm:
        prefix = render_dir / "page"
        subprocess.run(
            [pdftoppm, "-png", "-r", "150", str(pdf_path), str(prefix)],
            capture_output=True, text=True, timeout=120,
        )
        images = [str(p) for p in sorted(render_dir.glob("page-*.png"))]
    return {"preview_status": "rendered" if images else "pdf_only", "pdf": str(pdf_path), "images": images}


def patch_docx(
    in_docx: Path,
    patches_data: Any,
    out_docx: Path,
    render_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    if not in_docx.is_file():
        return {"status": "missing_file", "error": f"Input DOCX not found: {in_docx}"}

    if isinstance(patches_data, dict):
        ops = patches_data.get("patches") or patches_data.get("edits") or []
        ref_replace = patches_data.get("references_section")
    elif isinstance(patches_data, list):
        ops = patches_data
        ref_replace = None
    else:
        return {"status": "invalid_patches", "error": "Patches JSON must be a list or object with 'patches'."}

    with zipfile.ZipFile(in_docx, "r") as zin:
        if "word/document.xml" not in zin.namelist():
            return {"status": "invalid_docx", "error": "Missing word/document.xml"}
        doc_xml_bytes = zin.read("word/document.xml")
        other_entries = {name: zin.read(name) for name in zin.namelist() if name != "word/document.xml"}

    root = ET.fromstring(doc_xml_bytes)
    anchored = _iter_anchored_paragraphs(root)
    by_id = {pid: el for pid, el, _ in anchored}

    applied: List[Dict[str, str]] = []
    unmatched: List[Any] = []

    for op in ops:
        if not isinstance(op, dict):
            continue
        pid = str(op.get("para_id") or op.get("id") or "").strip()
        target_el = by_id.get(pid)
        if target_el is None:
            unmatched.append({"para_id": pid, "reason": "para_id not found"})
            continue
        cur_txt = _para_text(target_el)
        if "new_text" in op and op["new_text"] is not None:
            new_txt = str(op["new_text"])
            _set_paragraph_text_preserving_style(target_el, new_txt)
        elif "find" in op and op.get("replace") is not None:
            fstr = str(op["find"])
            rstr = str(op["replace"])
            if fstr not in cur_txt:
                unmatched.append({"para_id": pid, "reason": f"substring not found: {fstr[:60]}"})
                continue
            if not _replace_substring_in_runs(target_el, fstr, rstr):
                new_txt = cur_txt.replace(fstr, rstr, 1)
                _set_paragraph_text_preserving_style(target_el, new_txt)
            new_txt = _para_text(target_el)
        else:
            unmatched.append({"para_id": pid, "reason": "missing new_text or find/replace"})
            continue
        applied.append({"para_id": pid, "old_len": str(len(cur_txt)), "new_len": str(len(new_txt))})

    # Optional clean replacement of References / 参考文献 section paragraphs
    if isinstance(ref_replace, dict) and isinstance(ref_replace.get("items"), list):
        heading_re = re.compile(str(ref_replace.get("heading_regex") or r"^(?:references|参考文献|bibliography)\b"), re.I)
        body = root.find(f"{{{W_NS}}}body")
        if body is not None:
            children = list(body)
            ref_start: Optional[int] = None
            for idx, ch in enumerate(children):
                if ch.tag.rsplit("}", 1)[-1] == "p" and heading_re.match(_para_text(ch).strip()):
                    ref_start = idx
                    break
            if ref_start is not None:
                # Find where existing reference paragraphs stop (before next Heading or sectPr)
                ref_end = ref_start + 1
                template_p: Optional[ET.Element] = None
                while ref_end < len(children):
                    ch = children[ref_end]
                    tag = ch.tag.rsplit("}", 1)[-1]
                    if tag == "sectPr":
                        break
                    if tag == "p":
                        ppr = ch.find(f"{{{W_NS}}}pPr")
                        pstyle = ""
                        if ppr is not None:
                            ps = ppr.find(f"{{{W_NS}}}pStyle")
                            if ps is not None:
                                pstyle = (ps.attrib.get(f"{{{W_NS}}}val") or ps.attrib.get("val") or "").lower()
                        if "heading" in pstyle or pstyle.startswith("h1") or pstyle.startswith("h2"):
                            break
                        if template_p is None and _para_text(ch).strip():
                            template_p = copy.deepcopy(ch)
                    ref_end += 1
                for old_p in children[ref_start + 1 : ref_end]:
                    body.remove(old_p)
                insert_pos = ref_start + 1
                for item_txt in ref_replace["items"]:
                    new_p = copy.deepcopy(template_p) if template_p is not None else ET.Element(f"{{{W_NS}}}p")
                    _set_paragraph_text_preserving_style(new_p, str(item_txt))
                    body.insert(insert_pos, new_p)
                    insert_pos += 1
                applied.append({"para_id": "REFERENCES_SECTION", "count": str(len(ref_replace["items"]))})

    new_xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("word/document.xml", new_xml_bytes)
        for name, data in other_entries.items():
            zout.writestr(name, data)

    preview = _render_preview(out_docx, render_dir) if render_dir else {"preview_status": "not_requested"}
    return {
        "status": "ok",
        "out_docx": str(out_docx),
        "applied_count": len(applied),
        "applied": applied,
        "unmatched": unmatched,
        "preview": preview,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect and patch OOXML DOCX files cleanly for citations.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("inspect")
    p_in.add_argument("docx_path", type=Path)
    p_in.add_argument("--out", type=Path, default=None)

    p_pa = sub.add_parser("patch")
    p_pa.add_argument("--docx", type=Path, required=True)
    p_pa.add_argument("--patches", type=Path, required=True)
    p_pa.add_argument("--out", type=Path, required=True)
    p_pa.add_argument("--render-dir", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "inspect":
        rep = inspect_docx(args.docx_path)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({k: v for k, v in rep.items() if k != "paragraphs"})
        if rep.get("status") != "ok":
            sys.exit(1)
    else:
        pdata = json.loads(args.patches.read_text(encoding="utf-8"))
        rep = patch_docx(args.docx, pdata, args.out, render_dir=args.render_dir)
        safe_print_json(rep)
        if rep.get("status") != "ok":
            sys.exit(1)


if __name__ == "__main__":
    main()
