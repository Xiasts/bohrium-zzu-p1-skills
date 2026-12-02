#!/usr/bin/env python3
"""Explicit-path OOXML DOCX Citation Patcher & Optional Preview Renderer for Ch07.

Preserves OOXML paragraphs, <w:pPr>, run formatting <w:rPr> (superscript, bold,
italic), tables, styles, and relationships when patching specific P001..Pnnn
paragraphs or replacing a bibliography section via stdlib zipfile + xml.etree.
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
for _p, _u in {
    "w": W_NS,
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
}.items():
    ET.register_namespace(_p, _u)


def safe_print_json(obj: Any) -> None:
    for s in (sys.stdout, sys.stderr):
        reconf = getattr(s, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass
    try:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True, indent=2) + "\n")


def _para_text(p_el: ET.Element) -> str:
    return "".join(t.text or "" for t in p_el.iter() if t.tag.rsplit("}", 1)[-1] == "t")


def _iter_anchored_paragraphs(root: ET.Element) -> List[tuple[str, ET.Element, str]]:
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
    return (va.attrib.get(f"{{{W_NS}}}val") or va.attrib.get("val") or "").lower() == "superscript"


def _replace_substring_in_runs(p_el: ET.Element, find_str: str, replace_str: str) -> bool:
    if not find_str:
        return False
    spans: List[tuple[int, int, ET.Element, str]] = []
    cursor = 0
    for el in p_el.iter():
        if el.tag.rsplit("}", 1)[-1] == "t":
            txt = el.text or ""
            spans.append((cursor, cursor + len(txt), el, txt))
            cursor += len(txt)
    pos = "".join(item[3] for item in spans).find(find_str)
    if pos < 0:
        return False
    match_end = pos + len(find_str)
    wrote = False
    for start, end, t_el, txt in spans:
        if end <= pos or start >= match_end:
            continue
        prefix, suffix = txt[: max(0, pos - start)], txt[min(len(txt), match_end - start) :]
        if not wrote:
            t_el.text = prefix + replace_str + suffix
            t_el.set(f"{{{XML_NS}}}space", "preserve")
            wrote = True
        else:
            t_el.text = prefix + suffix
            if t_el.text:
                t_el.set(f"{{{XML_NS}}}space", "preserve")
    return wrote


def _set_paragraph_text_preserving_style(p_el: ET.Element, new_text: str) -> None:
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

    for child in list(p_el):
        if ppr is not None and child is ppr:
            continue
        p_el.remove(child)

    def _append_run(seg: str, rpr_tpl: Optional[ET.Element]) -> None:
        if not seg:
            return
        run = ET.Element(f"{{{W_NS}}}r")
        if rpr_tpl is not None:
            run.append(copy.deepcopy(rpr_tpl))
        t = ET.SubElement(run, f"{{{W_NS}}}t")
        t.set(f"{{{XML_NS}}}space", "preserve")
        t.text = seg
        p_el.append(run)

    if super_rpr is not None:
        for seg in re.split(r"(\[\d+(?:\s*[-–,]\s*\d+)*\])", new_text):
            if seg:
                _append_run(seg, super_rpr if re.fullmatch(r"\[\d+(?:\s*[-–,]\s*\d+)*\]", seg) else normal_rpr)
    else:
        _append_run(new_text, normal_rpr)


def inspect_docx(docx_path: Path) -> Dict[str, Any]:
    if not docx_path.is_file():
        return {"status": "missing_file", "error": f"DOCX not found: {docx_path}"}
    with zipfile.ZipFile(docx_path) as zf:
        if "word/document.xml" not in zf.namelist():
            return {"status": "invalid_docx", "error": "Missing word/document.xml"}
        root = ET.fromstring(zf.read("word/document.xml"))
    paras = [{"para_id": pid, "style": st, "text": _para_text(el).strip()} for pid, el, st in _iter_anchored_paragraphs(root)]
    return {"status": "ok", "docx": str(docx_path), "paragraph_count": len(paras), "paragraphs": paras}


def _render_preview(docx_path: Path, render_dir: Path) -> Dict[str, Any]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return {"preview_status": "skipped_tool_unavailable", "reason": "soffice/libreoffice not found", "images": []}
    render_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(render_dir), str(docx_path)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    pdf_path = render_dir / (docx_path.stem + ".pdf")
    if proc.returncode != 0 or not pdf_path.is_file():
        return {"preview_status": "render_failed", "reason": proc.stderr[:300], "images": []}
    images: List[str] = []
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-png", "-r", "150", str(pdf_path), str(render_dir / "page")], capture_output=True, text=True, timeout=120)
        images = [str(p) for p in sorted(render_dir.glob("page-*.png"))]
    return {"preview_status": "rendered" if images else "pdf_only", "pdf": str(pdf_path), "images": images}


def patch_docx(in_docx: Path, patches_data: Any, out_docx: Path, render_dir: Optional[Path] = None) -> Dict[str, Any]:
    if not in_docx.is_file():
        return {"status": "missing_file", "error": f"Input DOCX not found: {in_docx}"}
    if isinstance(patches_data, dict):
        ops, ref_replace = patches_data.get("patches") or patches_data.get("edits") or [], patches_data.get("references_section")
    elif isinstance(patches_data, list):
        ops, ref_replace = patches_data, None
    else:
        return {"status": "invalid_patches", "error": "Patches JSON must be list or object."}

    with zipfile.ZipFile(in_docx, "r") as zin:
        if "word/document.xml" not in zin.namelist():
            return {"status": "invalid_docx", "error": "Missing word/document.xml"}
        root = ET.fromstring(zin.read("word/document.xml"))
        other_entries = {name: zin.read(name) for name in zin.namelist() if name != "word/document.xml"}

    by_id = {pid: el for pid, el, _ in _iter_anchored_paragraphs(root)}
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
        if op.get("new_text") is not None:
            _set_paragraph_text_preserving_style(target_el, str(op["new_text"]))
        elif "find" in op and op.get("replace") is not None:
            fstr, rstr = str(op["find"]), str(op["replace"])
            if fstr not in cur_txt:
                unmatched.append({"para_id": pid, "reason": f"substring not found: {fstr[:60]}"})
                continue
            if not _replace_substring_in_runs(target_el, fstr, rstr):
                _set_paragraph_text_preserving_style(target_el, cur_txt.replace(fstr, rstr, 1))
        else:
            unmatched.append({"para_id": pid, "reason": "missing new_text or find/replace"})
            continue
        applied.append({"para_id": pid, "old_len": str(len(cur_txt)), "new_len": str(len(_para_text(target_el)))})

    if isinstance(ref_replace, dict) and isinstance(ref_replace.get("items"), list):
        heading_re = re.compile(str(ref_replace.get("heading_regex") or r"^(?:references|参考文献|bibliography)\b"), re.I)
        body = root.find(f"{{{W_NS}}}body")
        if body is not None:
            children = list(body)
            ref_start = next((i for i, ch in enumerate(children) if ch.tag.rsplit("}", 1)[-1] == "p" and heading_re.match(_para_text(ch).strip())), None)
            if ref_start is not None:
                ref_end, template_p = ref_start + 1, None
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
                        if "heading" in pstyle or pstyle.startswith(("h1", "h2")):
                            break
                        if template_p is None and _para_text(ch).strip():
                            template_p = copy.deepcopy(ch)
                    ref_end += 1
                for old_p in children[ref_start + 1 : ref_end]:
                    body.remove(old_p)
                for offset, item_txt in enumerate(ref_replace["items"]):
                    new_p = copy.deepcopy(template_p) if template_p is not None else ET.Element(f"{{{W_NS}}}p")
                    _set_paragraph_text_preserving_style(new_p, str(item_txt))
                    body.insert(ref_start + 1 + offset, new_p)
                applied.append({"para_id": "REFERENCES_SECTION", "count": str(len(ref_replace["items"]))})

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("word/document.xml", ET.tostring(root, encoding="utf-8", xml_declaration=True))
        for name, data in other_entries.items():
            zout.writestr(name, data)

    return {
        "status": "ok",
        "out_docx": str(out_docx),
        "applied_count": len(applied),
        "applied": applied,
        "unmatched": unmatched,
        "preview": _render_preview(out_docx, render_dir) if render_dir else {"preview_status": "not_requested"},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Explicit-path OOXML DOCX citation inspector and patcher.")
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
        rep = patch_docx(args.docx, json.loads(args.patches.read_text(encoding="utf-8")), args.out, render_dir=args.render_dir)
        safe_print_json(rep)
        if rep.get("status") != "ok":
            sys.exit(1)


if __name__ == "__main__":
    main()
