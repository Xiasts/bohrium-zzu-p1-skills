#!/usr/bin/env python3
"""Shared PDF backend probing, Unicode/math normalization, and text-layer diagnostics.

Uses Python standard library at import time and probes optional Python/CLI tools
at runtime so scripts never fail with ImportError in restricted containers.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


LIGATURE_MAP = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "ft",
    "\ufb06": "st",
}

CID_PATTERN = re.compile(r"\(cid:\d+\)")
ILLEGAL_XML_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass
class WordBox:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    font: str = ""
    size: float = 0.0
    flags: int = 0
    is_super: bool = False
    is_sub: bool = False
    is_bold: bool = False
    is_italic: bool = False


@dataclass
class LineBox:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    words: List[WordBox]
    avg_size: float = 0.0
    is_bold: bool = False
    is_italic: bool = False


def configure_utf8_stdio() -> None:
    """Reconfigure stdout/stderr to UTF-8 when supported so JSON/Markdown output never crashes."""
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_print_json(obj: Any) -> None:
    configure_utf8_stdio()
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    try:
        sys.stdout.write(text + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True, indent=2) + "\n")


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def has_pymupdf() -> bool:
    return has_module("pymupdf") or has_module("fitz")


def import_pymupdf() -> Any:
    """Import PyMuPDF without FutureWarning on modern >=1.24 releases, falling back to fitz."""
    try:
        import pymupdf  # type: ignore

        return pymupdf
    except ImportError:
        import fitz  # type: ignore

        return fitz


def _parse_resources_yaml_paths(yaml_text: str) -> List[str]:
    """Extract declared file/dir path entries from conservative environment/resources.yaml."""
    extra_dirs: List[str] = []
    for raw in yaml_text.splitlines():
        m = re.match(r"^\s*(?:-\s*)?(?:path|bin|executable|tool_path)\s*:\s*[\"']?([^\"'#\r\n]+?)[\"']?\s*(?:#.*)?$", raw)
        if not m:
            continue
        p = Path(m.group(1).strip())
        for cand in (p, Path("/environment") / p, Path("environment") / p):
            if cand.is_dir():
                extra_dirs.append(str(cand))
            elif cand.is_file():
                extra_dirs.append(str(cand.parent))
    return extra_dirs


def probe_capabilities(extra_resource_paths: Optional[List[str]] = None) -> Dict[str, Any]:
    """Probe available Python PDF libraries, CLI tools, and optional environment/resources.yaml."""
    env_resources: List[Dict[str, str]] = []
    candidate_yaml_paths = [
        Path("/environment/resources.yaml"),
        Path("environment/resources.yaml"),
    ]
    if extra_resource_paths:
        candidate_yaml_paths.extend(Path(p) for p in extra_resource_paths)

    seen_yaml = set()
    extra_tool_dirs: List[str] = []
    for yp in candidate_yaml_paths:
        try:
            rp = str(yp.resolve())
        except OSError:
            rp = str(yp)
        if rp in seen_yaml or not yp.is_file():
            continue
        seen_yaml.add(rp)
        content = yp.read_text(encoding="utf-8", errors="replace")[:8000]
        env_resources.append({"file": str(yp), "content": content})
        extra_tool_dirs.extend(_parse_resources_yaml_paths(content))

    search_path = os.pathsep.join(extra_tool_dirs + [os.environ.get("PATH", "")]) if extra_tool_dirs else None

    py_mods = {
        mod: (has_pymupdf() if mod == "fitz" else has_module(mod))
        for mod in ("fitz", "pdfplumber", "pypdf", "PyPDF2", "pdfminer", "pypdfium2", "pytesseract", "PIL", "lxml", "yaml")
    }
    cli_tools = {
        tool: shutil.which(tool, path=search_path)
        for tool in ("pdftotext", "pdftoppm", "pdfimages", "pdfinfo", "mutool", "tesseract", "fc-list", "gs")
    }

    recommended_text_backend = (
        "fitz" if py_mods["fitz"]
        else "pdftotext_bbox" if cli_tools["pdftotext"]
        else "pypdf" if py_mods["pypdf"]
        else "none"
    )
    recommended_render_backend = (
        "fitz" if py_mods["fitz"]
        else "pdftoppm" if cli_tools["pdftoppm"]
        else "none"
    )
    recommended_ocr_backend = (
        "pytesseract" if (py_mods["pytesseract"] and cli_tools["tesseract"])
        else "tesseract_cli" if cli_tools["tesseract"]
        else "none"
    )
    return {
        "python_modules": py_mods,
        "cli_tools": cli_tools,
        "discovered_tool_dirs": sorted(set(extra_tool_dirs)),
        "recommended_backends": {
            "text_layout": recommended_text_backend,
            "render": recommended_render_backend,
            "ocr": recommended_ocr_backend,
        },
        "environment_resources": env_resources,
    }


def normalize_text(text: str, preserve_math_symbols: bool = True) -> str:
    """Repair PDF ligatures and invisible spaces while preserving Greek/math semantics."""
    if not text:
        return ""
    for k, v in LIGATURE_MAP.items():
        if k in text:
            text = text.replace(k, v)
    text = text.replace("\u00a0", " ").replace("\u2009", " ").replace("\u200a", " ")
    text = text.replace("\u200b", "").replace("\ufeff", "")
    if not preserve_math_symbols:
        text = text.replace("\u2212", "-")
    out_chars: List[str] = []
    for ch in text:
        if "\uff01" <= ch <= "\uff5e":
            out_chars.append(unicodedata.normalize("NFKC", ch))
        else:
            out_chars.append(ch)
    return "".join(out_chars)


def analyze_text_health(text: str) -> Dict[str, Any]:
    """Detect replacement characters, cid tags, PUA glyphs, and control characters."""
    if not text:
        return {"char_count": 0, "garbled_count": 0, "garbled_ratio": 0.0, "cid_hits": 0, "pua_hits": 0, "replacement_hits": 0, "ctrl_hits": 0}
    replacement_hits = text.count("\ufffd")
    cid_hits = len(CID_PATTERN.findall(text))
    pua_hits = sum(1 for c in text if 0xE000 <= ord(c) <= 0xF8FF)
    ctrl_hits = sum(1 for c in text if ord(c) < 32 and c not in "\n\r\t")
    garbled = replacement_hits + cid_hits * 5 + pua_hits + ctrl_hits
    ratio = garbled / max(1, len(text))
    return {
        "char_count": len(text),
        "garbled_count": garbled,
        "garbled_ratio": round(ratio, 4),
        "cid_hits": cid_hits,
        "pua_hits": pua_hits,
        "replacement_hits": replacement_hits,
        "ctrl_hits": ctrl_hits,
    }


def is_cjk(ch: str) -> bool:
    code = ord(ch)
    return (
        0x4E00 <= code <= 0x9FFF
        or 0x3400 <= code <= 0x4DBF
        or 0x3000 <= code <= 0x303F
        or 0xFF00 <= code <= 0xFFEF
    )


def smart_join_tokens(parts: List[str]) -> str:
    """Join words/fragments cleanly across English and CJK text."""
    out = ""
    for part in parts:
        p = part.strip()
        if not p:
            continue
        if not out:
            out = p
            continue
        if is_cjk(out[-1]) and is_cjk(p[0]):
            out += p
        elif p[0] in ",.;:!?)]}%" or out[-1] in "([{" or p.startswith("^{") or p.startswith("_{"):
            out += p
        else:
            out += " " + p
    return out


def _get_pdfinfo_metadata(pdf_path: Path) -> Dict[str, Any]:
    info: Dict[str, Any] = {"page_rotations": {}}
    if not shutil.which("pdfinfo"):
        return info
    try:
        proc = subprocess.run(
            ["pdfinfo", "-f", "1", "-l", "9999", str(pdf_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if proc.returncode != 0:
            err = (proc.stderr or "").strip()
            info["pdfinfo_error"] = err
            return info
        for ln in proc.stdout.splitlines():
            m_rot = re.match(r"^\s*Page\s+(\d+)\s+rot:\s+(-?\d+)\s*$", ln)
            if m_rot:
                info["page_rotations"][int(m_rot.group(1))] = int(m_rot.group(2))
                continue
            if ":" in ln:
                k, v = ln.split(":", 1)
                info[k.strip()] = v.strip()
    except (subprocess.SubprocessError, OSError) as exc:
        info["pdfinfo_error"] = str(exc)
    return info


def _split_span_to_word_boxes(
    text: str,
    sb: Tuple[float, float, float, float],
    font: str,
    size: float,
    flags: int,
    is_super: bool,
    is_sub: bool,
    is_bold: bool,
    is_italic: bool,
) -> List[WordBox]:
    """Split a multi-word span proportionally into word-level WordBox entries so table clustering works."""
    tokens = text.split()
    if not tokens:
        return []
    if len(tokens) == 1:
        return [WordBox(tokens[0], round(sb[0], 2), round(sb[1], 2), round(sb[2], 2), round(sb[3], 2), font, round(size, 2), flags, is_super, is_sub, is_bold, is_italic)]

    total_chars = max(1, len(text))
    span_w = max(1.0, sb[2] - sb[0])
    out: List[WordBox] = []
    cursor = 0
    for tok in tokens:
        idx = text.find(tok, cursor)
        if idx < 0:
            idx = cursor
        wx0 = sb[0] + (idx / total_chars) * span_w
        wx1 = sb[0] + ((idx + len(tok)) / total_chars) * span_w
        cursor = idx + len(tok)
        out.append(
            WordBox(
                text=tok,
                x0=round(wx0, 2),
                y0=round(sb[1], 2),
                x1=round(wx1, 2),
                y1=round(sb[3], 2),
                font=font,
                size=round(size, 2),
                flags=flags,
                is_super=is_super,
                is_sub=is_sub,
                is_bold=is_bold,
                is_italic=is_italic,
            )
        )
    return out


def _format_super_sub_tokens(words: List[WordBox]) -> List[str]:
    """Group consecutive superscript/subscript runs into compact ^{...} / _{...} expressions."""
    tokens: List[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if w.is_super or w.is_sub:
            kind_super = w.is_super
            grp = [w.text]
            j = i + 1
            while j < len(words) and (words[j].is_super == kind_super and words[j].is_sub == (not kind_super)):
                grp.append(words[j].text)
                j += 1
            joined = "".join(grp) if all(len(x) <= 2 for x in grp) else " ".join(grp)
            if len(joined) <= 18 and not joined.startswith(("^", "_")):
                tokens.append(f"^{{{joined}}}" if kind_super else f"_{{{joined}}}")
            else:
                tokens.extend(grp)
            i = j
        else:
            tokens.append(w.text)
            i += 1
    return tokens


def extract_pages_with_fitz(pdf_path: Path) -> Tuple[List[Dict[str, Any]], str]:
    """Extract page dimensions and rotation-normalized span/word lines using PyMuPDF (fitz)."""
    fitz = import_pymupdf()

    doc = fitz.open(str(pdf_path))
    if doc.is_encrypted and not doc.authenticate(""):
        raise PermissionError("PDF is password-encrypted and cannot be opened without credentials.")

    default_flags = getattr(fitz, "TEXTFLAGS_DICT", fitz.TEXT_PRESERVE_LIGATURES | fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_PRESERVE_IMAGES)
    cid_flag = getattr(fitz, "TEXT_USE_CID_FOR_UNKNOWN_UNICODE", 0)
    flags_val = default_flags & ~cid_flag

    pages: List[Dict[str, Any]] = []
    for pno in range(len(doc)):
        page = doc[pno]
        rect = page.rect
        rot = int(page.rotation)
        rot_mat = page.rotation_matrix if rot % 360 != 0 else None

        def to_visual_bbox(raw_b: Any) -> Tuple[float, float, float, float]:
            r = fitz.Rect(raw_b)
            if rot_mat is not None:
                r = r * rot_mat
            return (float(r.x0), float(r.y0), float(r.x1), float(r.y1))

        raw_dict = page.get_text("dict", flags=flags_val)
        lines: List[LineBox] = []
        margin_lines: List[LineBox] = []
        image_boxes: List[List[float]] = []
        pw = float(rect.width)

        # Collect image boxes via get_image_info() and block type 1
        try:
            for im_info in page.get_image_info():
                ib = im_info.get("bbox")
                if ib:
                    vb = to_visual_bbox(ib)
                    image_boxes.append([round(x, 2) for x in vb])
        except Exception:
            pass

        for blk in raw_dict.get("blocks", []):
            btype = blk.get("type", 0)
            if btype == 1:
                if not image_boxes:
                    vb = to_visual_bbox(blk.get("bbox", [0, 0, 0, 0]))
                    image_boxes.append([round(x, 2) for x in vb])
                continue
            if btype != 0:
                continue
            for ln in blk.get("lines", []):
                spans = ln.get("spans", [])
                if not spans:
                    continue
                weighted_sizes: List[float] = []
                parsed_spans: List[Tuple[str, Tuple[float, float, float, float], int, float, str]] = []
                for sp in spans:
                    raw_t = normalize_text(sp.get("text", "")).strip()
                    if not raw_t:
                        continue
                    sb = to_visual_bbox(sp.get("bbox", ln.get("bbox", [0, 0, 0, 0])))
                    sp_flags = int(sp.get("flags", 0))
                    sz = float(sp.get("size", 10.0))
                    font = str(sp.get("font", ""))
                    parsed_spans.append((raw_t, sb, sp_flags, sz, font))
                    weighted_sizes.extend([sz] * min(len(raw_t), 20))
                if not parsed_spans:
                    continue
                weighted_sizes.sort()
                med_size = weighted_sizes[len(weighted_sizes) // 2]
                ln_bbox = to_visual_bbox(ln.get("bbox", [0, 0, 0, 0]))
                main_cys = [(sb[1] + sb[3]) / 2.0 for _, sb, _, sz, _ in parsed_spans if sz >= 0.85 * med_size]
                main_hs = [max(1.0, sb[3] - sb[1]) for _, sb, _, sz, _ in parsed_spans if sz >= 0.85 * med_size]
                ln_cy = sorted(main_cys)[len(main_cys) // 2] if main_cys else (ln_bbox[1] + ln_bbox[3]) / 2.0
                ln_h = max(4.0, sorted(main_hs)[len(main_hs) // 2] if main_hs else (ln_bbox[3] - ln_bbox[1]))

                words: List[WordBox] = []
                bold_chars = 0
                italic_chars = 0
                total_chars = 0

                for t_clean, sb, sp_flags, sz, font in parsed_spans:
                    is_bold = bool(sp_flags & 16) or ("Bold" in font) or ("Black" in font)
                    is_italic = bool(sp_flags & 2) or ("Italic" in font) or ("Oblique" in font)
                    cy = (sb[1] + sb[3]) / 2.0
                    # Strict size + baseline guard: prevents normal words after subscripts from being tagged superscript
                    small_script = sz <= 0.82 * med_size and len(t_clean) <= 14 and not re.fullmatch(r"[A-Za-z]{4,}", t_clean)
                    is_super = small_script and cy < ln_cy - 0.14 * ln_h
                    is_sub = small_script and (not is_super) and cy > ln_cy + 0.14 * ln_h

                    n_ch = len(t_clean)
                    total_chars += n_ch
                    if is_bold:
                        bold_chars += n_ch
                    if is_italic:
                        italic_chars += n_ch

                    words.extend(_split_span_to_word_boxes(t_clean, sb, font, sz, sp_flags, is_super, is_sub, is_bold, is_italic))

                if not words:
                    continue
                line_text = smart_join_tokens(_format_super_sub_tokens(words))
                lb = LineBox(
                    text=line_text,
                    x0=round(ln_bbox[0], 2),
                    y0=round(ln_bbox[1], 2),
                    x1=round(ln_bbox[2], 2),
                    y1=round(ln_bbox[3], 2),
                    words=words,
                    avg_size=round(med_size, 2),
                    is_bold=(bold_chars > 0.6 * max(1, total_chars)),
                    is_italic=(italic_chars > 0.6 * max(1, total_chars)),
                )
                is_vert_margin = (lb.y1 - lb.y0) > 2.5 * max(1.0, lb.x1 - lb.x0) and (lb.x1 <= 0.09 * pw or lb.x0 >= 0.91 * pw) and len(lb.text) >= 10
                if is_vert_margin:
                    margin_lines.append(lb)
                else:
                    lines.append(lb)

        pages.append(
            {
                "page": pno + 1,
                "width": round(pw, 2),
                "height": round(float(rect.height), 2),
                "rotation": rot,
                "lines": lines,
                "margin_lines": margin_lines,
                "image_boxes": image_boxes,
            }
        )
    meta = {k: str(v) for k, v in (doc.metadata or {}).items() if v}
    doc.close()
    return pages, json.dumps({"backend": "fitz", "metadata": meta}, ensure_ascii=False)


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def extract_pages_with_pdftotext_bbox(pdf_path: Path) -> Tuple[List[Dict[str, Any]], str]:
    """Extract page dimensions and word/line bboxes using Poppler pdftotext -bbox-layout."""
    proc = subprocess.run(
        ["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if proc.returncode != 0:
        err = (proc.stderr or "").strip()
        if "Incorrect password" in err or "encrypted" in err.lower():
            raise PermissionError(f"PDF is encrypted: {err}")
        raise RuntimeError(f"pdftotext -bbox-layout failed ({proc.returncode}): {err}")

    pdfinfo_meta = _get_pdfinfo_metadata(pdf_path)
    page_rots: Dict[int, int] = pdfinfo_meta.get("page_rotations", {})

    xml_text = ILLEGAL_XML_CHARS_RE.sub("", proc.stdout)
    root = ET.fromstring(xml_text)
    pages: List[Dict[str, Any]] = []

    for page_el in root.iter():
        if _strip_ns(page_el.tag) != "page":
            continue
        pno = len(pages) + 1
        w = float(page_el.attrib.get("width", "612"))
        h = float(page_el.attrib.get("height", "792"))
        lines: List[LineBox] = []

        for line_el in page_el.iter():
            if _strip_ns(line_el.tag) != "line":
                continue
            words: List[WordBox] = []
            parts: List[str] = []
            for word_el in line_el:
                if _strip_ns(word_el.tag) != "word":
                    continue
                wt = normalize_text("".join(word_el.itertext()).strip())
                if not wt:
                    continue
                wx0 = float(word_el.attrib.get("xMin", "0"))
                wy0 = float(word_el.attrib.get("yMin", "0"))
                wx1 = float(word_el.attrib.get("xMax", "0"))
                wy1 = float(word_el.attrib.get("yMax", "0"))
                words.append(WordBox(text=wt, x0=round(wx0, 2), y0=round(wy0, 2), x1=round(wx1, 2), y1=round(wy1, 2), size=round(max(1.0, wy1 - wy0), 2)))
                parts.append(wt)
            if not words:
                continue
            lx0 = min(wd.x0 for wd in words)
            ly0 = min(wd.y0 for wd in words)
            lx1 = max(wd.x1 for wd in words)
            ly1 = max(wd.y1 for wd in words)
            avg_sz = sum(wd.size for wd in words) / len(words)
            lines.append(
                LineBox(
                    text=smart_join_tokens(parts),
                    x0=round(lx0, 2),
                    y0=round(ly0, 2),
                    x1=round(lx1, 2),
                    y1=round(ly1, 2),
                    words=words,
                    avg_size=round(avg_sz, 2),
                )
            )

        pages.append(
            {
                "page": pno,
                "width": round(w, 2),
                "height": round(h, 2),
                "rotation": page_rots.get(pno, 0),
                "lines": lines,
                "image_boxes": [],
            }
        )
    return pages, json.dumps({"backend": "pdftotext_bbox"}, ensure_ascii=False)


def extract_pages_fallback_plain(pdf_path: Path) -> Tuple[List[Dict[str, Any]], str]:
    """Fallback text extraction using pypdf or plain pdftotext when bbox backends are unavailable."""
    if has_module("pypdf"):
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise PermissionError("PDF is password-encrypted.")
            except Exception as exc:
                raise PermissionError(f"PDF is encrypted or requires missing crypto backend: {exc}") from exc
        pages = []
        for i, pg in enumerate(reader.pages):
            mb = pg.mediabox
            w, h = float(mb.width), float(mb.height)
            rot = int(getattr(pg, "rotation", 0) or 0)
            txt = normalize_text(pg.extract_text() or "")
            lines = []
            y = 50.0
            for raw_ln in txt.splitlines():
                s = raw_ln.strip()
                if not s:
                    y += 14.0
                    continue
                lines.append(LineBox(text=s, x0=50.0, y0=y, x1=w - 50.0, y1=y + 11.0, words=[WordBox(s, 50.0, y, w - 50.0, y + 11.0)]))
                y += 14.0
            pages.append({"page": i + 1, "width": w, "height": h, "rotation": rot, "lines": lines, "image_boxes": []})
        return pages, json.dumps({"backend": "pypdf_plain"}, ensure_ascii=False)

    if shutil.which("pdftotext"):
        proc = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode != 0:
            err = (proc.stderr or "").strip()
            if "Incorrect password" in err or "encrypted" in err.lower():
                raise PermissionError(f"PDF is encrypted: {err}")
            raise RuntimeError(f"pdftotext failed: {err}")
        raw_pages = proc.stdout.split("\f")
        if raw_pages and not raw_pages[-1].strip():
            raw_pages = raw_pages[:-1]
        pages = []
        for i, ptxt in enumerate(raw_pages):
            lines = []
            y = 50.0
            for raw_ln in normalize_text(ptxt).splitlines():
                s = raw_ln.strip()
                if not s:
                    y += 14.0
                    continue
                lines.append(LineBox(text=s, x0=50.0, y0=y, x1=562.0, y1=y + 11.0, words=[WordBox(s, 50.0, y, 562.0, y + 11.0)]))
                y += 14.0
            pages.append({"page": i + 1, "width": 612.0, "height": 792.0, "rotation": 0, "lines": lines, "image_boxes": []})
        return pages, json.dumps({"backend": "pdftotext_plain"}, ensure_ascii=False)

    raise RuntimeError("No PDF text extraction backend available (checked fitz, pdftotext, pypdf).")


def extract_pages_auto(pdf_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Select the highest-fidelity available backend and return extracted page geometry."""
    errors: List[str] = []
    if has_pymupdf():
        try:
            pages, info = extract_pages_with_fitz(pdf_path)
            return pages, json.loads(info)
        except PermissionError:
            raise
        except Exception as exc:
            errors.append(f"fitz: {exc}")

    if shutil.which("pdftotext"):
        try:
            pages, info = extract_pages_with_pdftotext_bbox(pdf_path)
            info_obj = json.loads(info)
            if errors:
                info_obj["prior_errors"] = errors
            return pages, info_obj
        except PermissionError:
            raise
        except Exception as exc:
            errors.append(f"pdftotext_bbox: {exc}")

    pages, info = extract_pages_fallback_plain(pdf_path)
    info_obj = json.loads(info)
    if errors:
        info_obj["prior_errors"] = errors
    return pages, info_obj


def render_page_region(
    pdf_path: Path,
    page_num: int,
    out_png: Path,
    bbox: Optional[List[float]] = None,
    dpi: int = 200,
) -> Optional[str]:
    """Render a full PDF page or cropped bounding box [x0, y0, x1, y1] in visual PDF points to PNG."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    if has_pymupdf():
        try:
            fitz = import_pymupdf()

            doc = fitz.open(str(pdf_path))
            page = doc[page_num - 1]
            clip = fitz.Rect(*bbox) if bbox else None
            mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
            pix = page.get_pixmap(matrix=mat, clip=clip, alpha=False)
            pix.save(str(out_png))
            doc.close()
            return str(out_png)
        except Exception:
            pass

    if shutil.which("pdftoppm"):
        prefix = out_png.with_suffix("")
        cmd = ["pdftoppm", "-png", "-r", str(dpi), "-f", str(page_num), "-l", str(page_num), "-singlefile"]
        try:
            if bbox and has_module("PIL"):
                tmp_full = out_png.parent / f"_full_p{page_num}"
                subprocess.run(cmd + [str(pdf_path), str(tmp_full)], check=True, capture_output=True, timeout=60)
                full_png = tmp_full.with_suffix(".png")
                if full_png.is_file():
                    from PIL import Image  # type: ignore

                    with Image.open(full_png) as im:
                        scale = dpi / 72.0
                        pad = 8
                        crop_box = (
                            max(0, int(bbox[0] * scale) - pad),
                            max(0, int(bbox[1] * scale) - pad),
                            min(im.width, int(bbox[2] * scale) + pad),
                            min(im.height, int(bbox[3] * scale) + pad),
                        )
                        if crop_box[2] > crop_box[0] and crop_box[3] > crop_box[1]:
                            im.crop(crop_box).save(out_png)
                        else:
                            im.save(out_png)
                    full_png.unlink(missing_ok=True)
                    return str(out_png)
            else:
                subprocess.run(cmd + [str(pdf_path), str(prefix)], check=True, capture_output=True, timeout=60)
                if out_png.is_file():
                    return str(out_png)
        except (subprocess.SubprocessError, OSError):
            return None
    return None


def resolve_ocr_lang(requested: str = "auto") -> str:
    """Resolve Tesseract OCR language, preferring eng+chi_sim when both traineddata exist."""
    if requested and requested.lower() != "auto":
        return requested
    tess = shutil.which("tesseract")
    if tess:
        try:
            proc = subprocess.run([tess, "--list-langs"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
            avail = {ln.strip() for ln in (proc.stdout or "").splitlines()[1:] if ln.strip()}
            if "eng" in avail and "chi_sim" in avail:
                return "eng+chi_sim"
            if "chi_sim" in avail:
                return "chi_sim"
            if "eng" in avail:
                return "eng"
        except Exception:
            pass
    return "eng"


def run_ocr_on_image(png_path: Path, lang: str = "auto") -> Dict[str, Any]:
    """Run Tesseract OCR if installed; preserve lines and return honest status on failure/absence."""
    lang = resolve_ocr_lang(lang)
    if has_module("pytesseract") and has_module("PIL") and shutil.which("tesseract"):
        try:
            import pytesseract  # type: ignore
            from PIL import Image, ImageOps  # type: ignore

            with Image.open(png_path) as im:
                gray = ImageOps.autocontrast(im.convert("L"))
                data = pytesseract.image_to_data(gray, lang=lang, timeout=60, output_type=pytesseract.Output.DICT)
                lines_map: Dict[Tuple[int, int, int], List[str]] = {}
                confs: List[float] = []
                n = len(data.get("text", []))
                for i in range(n):
                    t = (data["text"][i] or "").strip()
                    if not t:
                        continue
                    key = (
                        int(data.get("block_num", [0] * n)[i]),
                        int(data.get("par_num", [0] * n)[i]),
                        int(data.get("line_num", [0] * n)[i]),
                    )
                    lines_map.setdefault(key, []).append(t)
                    try:
                        c = float(data["conf"][i])
                        if c >= 0:
                            confs.append(c)
                    except (ValueError, TypeError):
                        pass
                text_out = "\n".join(" ".join(ws) for _, ws in sorted(lines_map.items()))
                mean_conf = round(sum(confs) / len(confs), 2) if confs else None
                return {"status": "ok", "text": text_out, "mean_confidence": mean_conf, "backend": "pytesseract"}
        except Exception as exc:
            return {"status": "error", "error": str(exc), "text": "", "backend": "pytesseract"}

    if shutil.which("tesseract"):
        try:
            proc = subprocess.run(
                ["tesseract", str(png_path), "stdout", "-l", lang],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            if proc.returncode == 0:
                return {"status": "ok", "text": proc.stdout.strip(), "mean_confidence": None, "backend": "tesseract_cli"}
            return {"status": "error", "error": proc.stderr.strip(), "text": "", "backend": "tesseract_cli"}
        except (subprocess.SubprocessError, OSError) as exc:
            return {"status": "error", "error": str(exc), "text": "", "backend": "tesseract_cli"}

    return {"status": "unavailable", "error": "tesseract binary not found", "text": ""}
